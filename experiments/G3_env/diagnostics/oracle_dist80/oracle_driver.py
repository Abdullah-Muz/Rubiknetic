"""CMA-ES authority oracle on dist80 (UNSCORED; P-164 (2)): the FROZEN.md driver.

  --phase A          Phase A gate (§3) from baseline_runs/ (analysis only, no simulation); writes phaseA.json
  --phase B          Phase B (§4): per-seed CMA-ES on the first 8 reachable B1c failures of Phase A; writes oracle_B.json
  --phase C          Phase C (§5): only if Phase B is POSITIVE; first 4 reachable B1c failures in heldout_runs/
  --smoke SEED K G   validation only (§7): G generations of the §4 search on move K of dev seed SEED (no stop on pass)

Every evaluation is one subprocess `oracle_eval.py` (single-threaded, deterministic), at most NPAR at a time; its
record is kept in evals/<phase>/<seed>/ and reused if present, so a stopped run resumes to the same result.
Run in WSL: python oracle_driver.py --phase B
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cmaes import CMAES  # noqa: E402

EVAL = HERE / "oracle_eval.py"
NPAR, DIM, SIGMA0, LAM, MU, GENS = 10, 12, 0.3, 10, 5, 8
CAP_S = 36 * 3600
SEARCH = {"B": (HERE / "baseline_runs", range(50712, 50752), 8), "C": (HERE / "heldout_runs", range(50752, 50792), 4)}


def load(d: Path, arm: str, s: int):
    f = d / f"dist80_{arm}_{s}.json"
    return json.loads(f.read_text()) if f.exists() else None


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def phase_a() -> dict:
    d, seeds, _ = SEARCH["B"]
    out = {"missing": []}
    recs = {}
    for arm in ("b1c", "base"):
        rs = {}
        for s in seeds:
            r = load(d, arm, s)
            if r is None:
                out["missing"].append(f"{arm}_{s}")
            else:
                rs[s] = r
        recs[arm] = rs
        valid = [r for r in rs.values() if not r["void"]]
        nv = len(valid)
        reach = sum(bool(r.get("reachable_failure")) for r in valid)
        fail = sum(not r.get("g2_pass") for r in valid)
        out[arm] = {"n_run": len(rs), "n_void": len(rs) - nv, "n_valid": nv, "void_rate": (len(rs) - nv) / len(rs) if rs else None,
                    "fail": fail, "reachable_fail": reach, "reach_rate": reach / nv if nv else None,
                    "fail_seeds": sorted(r["seed"] for r in valid if not r.get("g2_pass")),
                    "reachable_seeds": sorted(r["seed"] for r in valid if r.get("reachable_failure"))}
    both = [s for s in seeds if s in recs["b1c"] and s in recs["base"]
            and not recs["b1c"][s]["void"] and not recs["base"][s]["void"]]
    b = sum(bool(recs["b1c"][s].get("g2_pass")) and not recs["base"][s].get("g2_pass") for s in both)   # B1c fixes
    c = sum(not recs["b1c"][s].get("g2_pass") and bool(recs["base"][s].get("g2_pass")) for s in both)   # B1c breaks
    out["paired"] = {"n": len(both), "b1c_pass_b0_fail": b, "b1c_fail_b0_pass": c, "mcnemar_exact_p": mcnemar_exact(b, c)}
    t = out["b1c"]
    out["gate_pass"] = (not out["missing"] and t["n_valid"] >= 30 and t["void_rate"] <= 0.25
                        and 0.10 <= t["reach_rate"] <= 0.50)
    out["verdict"] = ("INCOMPLETE" if out["missing"] else "GATE PASSED: Phase B runs" if out["gate_pass"]
                      else "GATE FAILED: STOP (FROZEN.md §3)")
    (HERE / "phaseA.json").write_text(json.dumps(out, indent=1))
    return out


class Runner:
    def __init__(self, phase: str):
        self.dir = HERE / "evals" / phase
        self.dir.mkdir(parents=True, exist_ok=True)
        st = HERE / "evals" / "started_at.json"
        if phase in ("B", "C"):
            if not st.exists():
                st.write_text(json.dumps({"t": time.time(), "iso": time.strftime("%Y-%m-%dT%H:%M:%S")}))
            self.t_start = json.loads(st.read_text())["t"]
        else:
            self.t_start = time.time()
        self.n_evals = 0

    def over_cap(self) -> bool:
        return time.time() - self.t_start > CAP_S

    def _one(self, seed: int, upto: int, theta, path: Path) -> dict:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
            log = path.with_suffix(".log")
            with open(log, "w") as lf:
                subprocess.run([sys.executable, str(EVAL), "--seed", str(seed), "--upto", str(upto),
                                "--theta", json.dumps(theta), "--out", str(path)], env=env, stdout=lf,
                               stderr=subprocess.STDOUT, cwd=str(HERE.parents[3]))
            self.n_evals += 1
        if not path.exists():
            raise RuntimeError(f"evaluation wrote no record: {path} (see {path.with_suffix('.log')}); FROZEN.md: stop")
        return json.loads(path.read_text())

    def run(self, jobs) -> list[dict]:
        with ThreadPoolExecutor(NPAR) as ex:
            return list(ex.map(lambda j: self._one(*j), jobs))


def k_star(rec: dict) -> int:
    ks = [int(m.group(1)) - 1 for r in (rec.get("fail_reasons") or []) if (m := re.match(r"^move (\d+) ", r))]
    return min(ks) if ks else 2


def search_seed(R: Runner, seed: int, ks: int, sdir: Path, gens: int = GENS, stop_on_pass: bool = True) -> dict:
    theta = [[0.0] * DIM for _ in range(3)]
    out = {"seed": seed, "k_star": ks, "moves": [], "fixed": False, "incomplete": False, "confirm": None}
    for k in range(ks, 3):
        if R.over_cap():
            out["incomplete"] = True
            return out
        if k > ks:
            r = R.run([(seed, k, theta[: k + 1], sdir / f"k{k}_zero.json")])[0]
            if r["passes"]:
                out["moves"].append({"k": k, "searched": False, "zero_fitness": r["fitness"]})
                continue
        es = CMAES(np.zeros(DIM), SIGMA0, LAM, MU, np.random.default_rng([11, seed, k]))
        mv = {"k": k, "searched": True, "generations": 0, "evals": 0, "f_min_per_gen": [], "found": False}
        for g in range(gens):
            if R.over_cap():
                out["incomplete"] = True
                break
            X = es.ask()
            res = R.run([(seed, k, theta[:k] + [X[i].tolist()], sdir / f"k{k}_g{g}_i{i}.json") for i in range(LAM)])
            f = [r["fitness"] for r in res]
            mv["generations"], mv["evals"] = g + 1, mv["evals"] + LAM
            mv["f_min_per_gen"].append(min(f))
            passing = [i for i in range(LAM) if res[i]["passes"]]
            if passing and stop_on_pass:
                i = min(passing, key=lambda i: (f[i], i))
                theta[k] = X[i].tolist()
                mv.update({"found": True, "gen": g, "index": i, "fitness": f[i], "theta": theta[k],
                           "norm_c": float(np.linalg.norm(X[i][:6])), "norm_p": float(np.linalg.norm(X[i][6:])),
                           "max_abs_c": float(np.max(np.abs(X[i][:6]))), "max_abs_p": float(np.max(np.abs(X[i][6:])))})
                break
            es.tell(X, f)
        out["moves"].append(mv)
        if not mv["found"]:
            return out                                    # NOT FIXED (or incomplete): the search of this seed stops
    if R.over_cap():
        out["incomplete"] = True
        return out
    c = R.run([(seed, 2, theta, sdir / "confirm.json")])[0]
    out["theta"] = theta
    out["confirm"] = {k: c.get(k) for k in ("g2_pass", "void", "audit_violations", "dist_ok", "fail_reasons",
                                            "fitness", "fixed_conditions")}
    out["confirm"]["per_move"] = [{"core_rot_deg": p["core_rot_deg"], "core_slip_mm": p["core_slip_mm"]}
                                  for p in c.get("per_move") or []]
    out["fixed"] = bool(c["fixed_conditions"])
    return out


def phase_bc(phase: str) -> dict:
    d, seeds, cap_n = SEARCH[phase]
    if phase == "B":
        a = phase_a()
        if not a["gate_pass"]:
            raise SystemExit(f"Phase A: {a['verdict']}")
    else:
        b = json.loads((HERE / "oracle_B.json").read_text())
        if b.get("verdict") != "POSITIVE":
            raise SystemExit(f"Phase C runs only if Phase B is POSITIVE (FROZEN.md §5); B: {b.get('verdict')}")
    base = {s: load(d, "b1c", s) for s in seeds}
    if any(r is None for r in base.values()):
        raise SystemExit("baseline incomplete")
    pick = [s for s in sorted(base) if not base[s]["void"] and base[s].get("reachable_failure")][:cap_n]
    R = Runner(phase)
    t = time.time()
    out = {"phase": phase, "searched_seeds": pick, "seeds": [], "verdict": None}
    for s in pick:
        out["seeds"].append(search_seed(R, s, k_star(base[s]), R.dir / str(s)))
        out["n_evals_run_now"], out["wall_s_now"] = R.n_evals, time.time() - t
        (HERE / f"oracle_{phase}.json").write_text(json.dumps(out, indent=1))
        print("SEED_DONE", s, json.dumps({k: out["seeds"][-1][k] for k in ("fixed", "incomplete", "k_star")}), flush=True)
    fixed = sum(x["fixed"] for x in out["seeds"])
    out["fixed"] = fixed
    out["n_evals_total"] = sum(1 for _ in R.dir.rglob("*.json"))
    if phase == "B":
        out["verdict"] = "POSITIVE" if fixed >= math.ceil(len(pick) / 2) else "NEGATIVE"
    else:
        out["verdict"] = "REPLICATED" if fixed >= 2 else "NOT REPLICATED"
    (HERE / f"oracle_{phase}.json").write_text(json.dumps(out, indent=1))
    print("PHASE_DONE", phase, out["verdict"], f"{fixed}/{len(pick)}", flush=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=("A", "B", "C"))
    ap.add_argument("--smoke", nargs=3, type=int, metavar=("SEED", "K", "GENS"))
    a = ap.parse_args()
    if a.smoke:
        seed, k, g = a.smoke
        assert seed == 50323, "validation uses dev seed 50323 only (FROZEN.md §6)"
        R = Runner("smoke")
        R.dir = HERE / "validation" / "smoke"
        res = search_seed(R, seed, k, R.dir / str(seed), gens=g, stop_on_pass=False)
        print(json.dumps(res, indent=1))
    elif a.phase == "A":
        print(json.dumps(phase_a(), indent=1))
    else:
        phase_bc(a.phase)


if __name__ == "__main__":
    main()
