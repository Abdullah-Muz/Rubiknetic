"""D49: G6 reliability update from D10 + the PR2 INTERIM records (UNSCORED; offline arithmetic, no simulation).

Counts per-operation exposure and failures in the six D10 records (committed) and the six finished PR2 records
s28151-s28156 (the round-2 pilot, still running; the user chose to see these interim records early, P-203), then
gives exact intervals, projected solve success for short scrambles and full solves, the improvement still needed for
80 % full-solve success and the chance of passing the 14-clean-solves rule. Report:
``RELIABILITY_UPDATE_PR2_INTERIM.md``; output: ``results/reliability_update_pr2_interim_2026-12-19.json``.

Per-op attribution is ``g6_verdict.op_failures`` (G4 criteria.py, read-only, clean rules), the same code that
reproduces the D10 ledger 6/116 (README §3). Definitions (also in the report):
  * exposure n  = executed ops (t0, A->B, B->A, carry, turn), the op a SAFE_STOP ended at included;
  * k_any       = ops with >= 1 failure under the G4 per-op criteria (the G6 solve criterion: any failure fails the
                  solve);
  * k_end       = tour-ending failures: the op the tour's SAFE_STOP ended at;
  * k_limit     = k_any - k_end: a limit excess (or contact / support failure) on an op that completed.
Reading is restricted: PR2 only the six named JSON files (never a trace / signals array, another tour or ``logs/``);
SHA-256 of every input file is taken before and after and must agree.

Run (WSL, worktree root): PYTHONPATH=src OMP_NUM_THREADS=1 python -B experiments/D49_g6_offline/reliability_update.py
    --pr2-dir /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2 [--out FILE]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import d49_readonly as RO  # noqa: E402
import g6_verdict as V  # noqa: E402

from rubiknetic.g6 import stats  # noqa: E402

D10_DIR = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
D10_TIDS = ("s28145", "s28146", "s28147", "s28148", "s28149", "s28150")
PR2_TIDS = ("s28151", "s28152", "s28153", "s28154", "s28155", "s28156")   # the 6 finished at P-203; never 7-10
KINDS = V.KINDS                                                           # t0, a_to_b, b_to_a, carry, turn
# FACT (D35 gate_cost.json via the G6 brief §1.1 / D48 calc.py): full-solve op mix, current G4 set, t20 solutions
MIX = {"t0": 1.0, "a_to_b": 29.45, "b_to_a": 29.45, "carry": 18.5, "turn": 20.0}
N_FULL = sum(MIX.values())                                                # 98.4
OPS_PER_MOVE = (N_FULL - 1.0) / MIX["turn"]                               # 4.87 (INFERENCE: linear in moves, D48)
LENGTHS = {"6-move scramble": 6 * OPS_PER_MOVE + 1, "10-move scramble (stage S, L_s = 10)": 10 * OPS_PER_MOVE + 1,
           "full solve (about 20 moves)": N_FULL}
S_TARGET = 0.80
CONF = 0.95
MC_DRAWS, MC_SEED = 200_000, 20261219


# ----------------------------------------------------------------------------------------------------------- reading
def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record_paths(folder: Path, tids: tuple[str, ...], allowed: tuple[str, ...]) -> list[Path]:
    """Only <folder>/<tid>.json for tids in ``allowed``; refuses anything else (another tour, logs, arrays)."""
    if "logs" in Path(folder).parts:
        raise ValueError(f"refused: {folder} is a logs folder")
    out = []
    for t in tids:
        if t not in allowed:
            raise ValueError(f"refused: {t} is not one of {allowed}")
        out.append(Path(folder) / f"{t}.json")
    return out


def load(paths: list[Path]) -> tuple[dict, dict]:
    recs, hashes = {}, {}
    for p in paths:
        hashes[p.name] = sha256(p)
        recs[p.stem] = json.loads(p.read_text(encoding="utf-8"))
    return recs, hashes


# ------------------------------------------------------------------------------------------------------- counting
def tour_ops(rec: dict) -> dict:
    """Per-op attribution of one record (G6 fixture adaptation, physically unchanged) + tour-level facts."""
    per = V.op_failures(V.adapt_g4_record(rec))
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    stop_op = ss.get("op") if ss else None
    ops = []
    for o in per["ops"]:
        ops.append({"index": o["index"], "op": o["op"], "kind": o["kind"], "failed": bool(o["failures"]),
                    "tour_ending": bool(o["failures"]) and o["index"] == stop_op,
                    "failures": o["failures"], "reason": o["reason"]})
    g4 = RO.criteria().evaluate_record(rec, carries={})
    a7d_drops = sum(1 for a in RO.criteria()._a7d_entries(rec) if a.get("result") == "drop")
    return {"hold": rec.get("hold"), "moves": rec.get("moves"), "planned_ops": len(rec.get("ops") or []) + 1,
            "ops_completed": rec.get("ops_completed"), "safe_stop": ss, "g4_pass": bool(g4["pass"]),
            "state_matches_expected": rec.get("state_matches_expected"), "a7d_drop_decisions": a7d_drops,
            "unattributed_phases": per["unattributed_phases"], "ops": ops}


def tally(tours: dict, hold: str | None = None) -> dict:
    """Exposure and the three failure counts per kind and overall (optionally one hold only)."""
    out = {k: {"n": 0, "k_any": 0, "k_end": 0, "k_limit": 0} for k in KINDS + ("all",)}
    for t in tours.values():
        if hold is not None and t["hold"] != hold:
            continue
        for o in t["ops"]:
            for key in (o["kind"], "all"):
                c = out[key]
                c["n"] += 1
                c["k_any"] += o["failed"]
                c["k_end"] += o["tour_ending"]
                c["k_limit"] += o["failed"] and not o["tour_ending"]
    return out


def first_failure_exposure(tours: dict) -> tuple[int, int]:
    """Sensitivity estimator 'ops until the first failure': (tours with a failure, ops exposed up to and including
    each tour's first failed op, or all its executed ops)."""
    k = n = 0
    for t in tours.values():
        for j, o in enumerate(t["ops"]):
            if o["failed"]:
                k += 1
                n += j + 1
                break
        else:
            n += len(t["ops"])
    return k, n


# ------------------------------------------------------------------------------------------------------ statistics
def jeffreys(k: int, n: int, conf: float = CONF) -> tuple[float, float]:
    from scipy.stats import beta                                # noqa: PLC0415
    a = 1 - conf
    lo = 0.0 if k == 0 else float(beta.ppf(a / 2, k + 0.5, n - k + 0.5))
    hi = 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 0.5, n - k + 0.5))
    return lo, hi


def rate(k: int, n: int) -> dict:
    lo, hi = stats.clopper_pearson(k, n, CONF)
    jl, jh = jeffreys(k, n)
    return {"k": k, "n": n, "p": k / n, "cp95": [lo, hi], "cp95_upper_one_sided": stats.upper_bound(k, n, CONF),
            "jeffreys95": [jl, jh]}


def solve_success(p: float, n_ops: float) -> float:
    """S = (1 - p)^n (ASSUMPTION: independent ops, one uniform rate)."""
    return (1.0 - p) ** n_ops


def binom_sf(k: int, n: int, p: float) -> float:
    """P(X >= k | n, p): how surprising k failures in n ops would be if the true rate were p (one-sided)."""
    return 1.0 - sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k))


def p_needed(s: float, n_ops: float) -> float:
    return 1.0 - s ** (1.0 / n_ops)


def clean_run_rule(s_target: float = S_TARGET, max_fail: int = 2, conf: float = CONF) -> list[dict]:
    """Smallest N with N - f successes whose one-sided exact lower bound is >= s_target, f = 0..max_fail."""
    out = []
    for f in range(max_fail + 1):
        n = f + 1
        while stats.lower_bound(n - f, n, conf) < s_target:
            n += 1
        out.append({"failures_allowed": f, "solves": n})
    return out


def p_rule_met(s: float, n: int, f: int) -> float:
    """P(at most f failures in n solves | per-solve success s)."""
    return sum(math.comb(n, i) * (1 - s) ** i * s ** (n - i) for i in range(f + 1))


def projections(r: dict) -> dict:
    """Solve success at each length for the point estimate and the CP interval ends (S is monotone in p)."""
    rows = {}
    for name, n_ops in LENGTHS.items():
        pt = solve_success(r["p"], n_ops)
        lo = solve_success(r["cp95"][1], n_ops)                 # worst p -> lowest S
        hi = solve_success(r["cp95"][0], n_ops)
        need = p_needed(S_TARGET, n_ops)
        rows[name] = {"ops": n_ops, "S": pt, "S_cp95": [lo, hi], "p_needed_for_80pct": need,
                      "p_value_if_S_80pct": binom_sf(r["k"], r["n"], need),
                      "improvement_needed_x": (r["p"] / need) if r["p"] > 0 else 0.0,
                      "improvement_needed_x_cp95": [r["cp95"][0] / need, r["cp95"][1] / need]}
    return rows


def rule_chances(r: dict, rule: list[dict]) -> dict:
    out = {}
    for name, n_ops in LENGTHS.items():
        cases = {"point": r["p"], "cp95_low_p": r["cp95"][0], "cp95_high_p": r["cp95"][1]}
        out[name] = {c: {f"{x['solves']} solves, <= {x['failures_allowed']} failures":
                         p_rule_met(solve_success(p, n_ops), x["solves"], x["failures_allowed"]) for x in rule}
                     for c, p in cases.items()}
    return out


def futility(r: dict, n_s_list=(3, 10, 20), n_r_list=(30,)) -> dict:
    """G-29 (b, m = 1) arithmetic: P(>= 1 pass) and expected passes in N stage-S (10-move) / stage-R (full) solves."""
    s_s = solve_success(r["p"], LENGTHS["10-move scramble (stage S, L_s = 10)"])
    s_r = solve_success(r["p"], N_FULL)
    return {"S_stage_S": s_s, "S_stage_R": s_r,
            "stage_S": {n: {"expected_passes": n * s_s, "P_at_least_one": 1 - (1 - s_s) ** n} for n in n_s_list},
            "stage_R": {n: {"expected_passes": n * s_r, "P_at_least_one": 1 - (1 - s_r) ** n} for n in n_r_list}}


def per_skill_mc(t: dict, n_ops_mix: dict = MIX, draws: int = MC_DRAWS, seed: int = MC_SEED) -> dict:
    """Per-skill product S = prod (1 - p_s)^(n_s) at the G6 mix: point value and a seeded Jeffreys Monte Carlo
    interval (each p_s ~ Beta(k + 1/2, n - k + 1/2), independent)."""
    import numpy as np                                          # noqa: PLC0415
    rng = np.random.default_rng(seed)
    point, logs = 1.0, np.zeros(draws)
    for kind, m in n_ops_mix.items():
        k, n = t[kind]["k_any"], t[kind]["n"]
        point *= (1 - k / n) ** m
        logs += m * np.log1p(-rng.beta(k + 0.5, n - k + 0.5, size=draws))
    s = np.exp(logs)
    return {"S_point": point, "S_median": float(np.median(s)),
            "S_jeffreys_mc95": [float(np.quantile(s, 0.025)), float(np.quantile(s, 0.975))],
            "draws": draws, "seed": seed}


def fisher_one_sided(k1: int, n1: int, k2: int, n2: int) -> float:
    """P(X >= k1) for X ~ hypergeometric (first group's failures given the total): one-sided Fisher exact test that
    group 1 fails more often than group 2."""
    from scipy.stats import hypergeom                           # noqa: PLC0415
    return float(hypergeom.sf(k1 - 1, n1 + n2, k1 + k2, n1))


# ----------------------------------------------------------------------------------------------------------- report
def estimates(tallies: dict) -> dict:
    out = {}
    for name, t in tallies.items():
        a = t["all"]
        out[name] = {"any": rate(a["k_any"], a["n"]), "end_only": rate(a["k_end"], a["n"])}
    return out


def build(d10: dict, pr2: dict) -> dict:
    pooled = {**d10, **pr2}
    tal = {"D10": tally(d10), "PR2": tally(pr2), "pooled": tally(pooled)}
    for src, tours in (("D10", d10), ("PR2", pr2), ("pooled", pooled)):
        for h in ("c1", "straddle"):
            tal[f"{src}_{h}"] = tally(tours, h)
    est = estimates(tal)
    d10_once = tal["D10"]["all"]["k_any"] - 1                   # s28149 carry loss + its handoff = one event
    rule = clean_run_rule()
    out = {
        "meta": {"unscored": True, "interim": "PR2 = 6 finished tours of 10 (s28151-s28156), seen early (P-203)",
                 "simulation": "none", "mix": MIX, "n_full": N_FULL, "ops_per_move": OPS_PER_MOVE,
                 "lengths": LENGTHS, "conf": CONF},
        "tours": {"D10": d10, "PR2": pr2},
        "tallies": tal,
        "estimates": est,
        "sensitivity": {
            "D10_s28149_once": rate(d10_once, tal["D10"]["all"]["n"]),
            "pooled_s28149_once": rate(tal["pooled"]["all"]["k_any"] - 1, tal["pooled"]["all"]["n"]),
            "first_failure_D10": rate(*first_failure_exposure(d10)),
            "first_failure_PR2": rate(*first_failure_exposure(pr2)),
            "first_failure_pooled": rate(*first_failure_exposure(pooled))},
        "tour_level": {src: {"pass": sum(t["g4_pass"] for t in tours.values()), "n": len(tours),
                             "cp95": list(stats.clopper_pearson(sum(t["g4_pass"] for t in tours.values()),
                                                                len(tours))),
                             "mean_planned_ops": sum(t["planned_ops"] for t in tours.values()) / len(tours)}
                       for src, tours in (("D10", d10), ("PR2", pr2))},
        "heterogeneity": {
            "D10_vs_PR2_any_one_sided_fisher": fisher_one_sided(
                tal["D10"]["all"]["k_any"], tal["D10"]["all"]["n"], tal["PR2"]["all"]["k_any"],
                tal["PR2"]["all"]["n"]),
            "PR2_straddle_vs_c1_one_sided_fisher": fisher_one_sided(
                tal["PR2_straddle"]["all"]["k_any"], tal["PR2_straddle"]["all"]["n"],
                tal["PR2_c1"]["all"]["k_any"], tal["PR2_c1"]["all"]["n"]),
            "D10_c1_vs_straddle_one_sided_fisher": fisher_one_sided(
                tal["D10_c1"]["all"]["k_any"], tal["D10_c1"]["all"]["n"],
                tal["D10_straddle"]["all"]["k_any"], tal["D10_straddle"]["all"]["n"])},
        "clean_run_rule_80pct": rule,
        "projections": {}, "rule_chances": {}, "futility": {}, "per_skill_mc": {},
    }
    for name in ("PR2", "pooled", "D10", "PR2_c1", "PR2_straddle"):
        for defn in ("any", "end_only"):
            r = est[name][defn]
            key = f"{name}:{defn}"
            out["projections"][key] = projections(r)
            out["rule_chances"][key] = rule_chances(r, rule)
            out["futility"][key] = futility(r)
    for name in ("PR2", "pooled", "D10"):
        out["per_skill_mc"][name] = per_skill_mc(tal[name])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--pr2-dir", required=True, type=Path, help="folder holding s28151.json .. s28156.json")
    ap.add_argument("--out", type=Path, default=HERE / "results" / "reliability_update_pr2_interim_2026-12-19.json")
    a = ap.parse_args(argv)
    d10_paths = record_paths(D10_DIR, D10_TIDS, D10_TIDS)
    pr2_paths = record_paths(a.pr2_dir, PR2_TIDS, PR2_TIDS)
    d10_recs, d10_h = load(d10_paths)
    pr2_recs, pr2_h = load(pr2_paths)
    d10 = {t: tour_ops(r) for t, r in d10_recs.items()}
    pr2 = {t: tour_ops(r) for t, r in pr2_recs.items()}
    del d10_recs, pr2_recs
    out = build(d10, pr2)
    after = {p.name: sha256(p) for p in d10_paths + pr2_paths}
    before = {**d10_h, **pr2_h}
    if after != before:
        raise SystemExit("input file changed while reading: " + json.dumps({"before": before, "after": after}))
    out["meta"]["inputs_sha256"] = before
    out["meta"]["inputs_unchanged_after_read"] = True
    a.out.write_text(json.dumps(out, indent=1, sort_keys=False) + "\n", encoding="utf-8", newline="\n")
    for name in ("D10", "PR2", "pooled"):
        t = out["tallies"][name]
        print(name, {k: (v["k_any"], v["k_end"], v["k_limit"], v["n"]) for k, v in t.items()})
        for defn in ("any", "end_only"):
            r = out["estimates"][name][defn]
            pj = out["projections"][f"{name}:{defn}"]
            print(f"  {defn:8s} {r['k']}/{r['n']} p={100 * r['p']:.2f}% CP95 [{100 * r['cp95'][0]:.2f}, "
                  f"{100 * r['cp95'][1]:.2f}] J95 [{100 * r['jeffreys95'][0]:.2f}, {100 * r['jeffreys95'][1]:.2f}]  "
                  + "  ".join(f"S{v['ops']:.0f}={100 * v['S']:.1f}% [{100 * v['S_cp95'][0]:.1f}, "
                              f"{100 * v['S_cp95'][1]:.1f}] x{v['improvement_needed_x']:.1f}" for v in pj.values()))
    print("written", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
