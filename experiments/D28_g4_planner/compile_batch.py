"""D28 step 3b (P-179; UNSCORED; static): compile many random 6-move sequences (planner over run edges + the first 8
unrun edges of coverage_coax_L6.json, then compile.py) to measure how often the motion compile fails after the graph
plan succeeds, and which operations fail.

Usage (WSL): python compile_batch.py [--n 100] [--seed0 178000] [--workers 12] [--keep DIR]
Sequence seeds as feasibility.json / coverage (offline planning draws, not simulation seeds).
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import compile as CP
import planner as PL
from rubiknetic.cube_logic.scramble import random_scramble

HERE = Path(__file__).resolve().parent
W = {}


def _init(k):
    W["B"], W["G"], W["start"] = PL.load("coax")
    W["RUN"] = PL.run_edges()
    cov = json.loads((HERE / "results" / "coverage_coax_L6.json").read_text(encoding="utf-8"))
    W["allow"] = W["RUN"] | {tuple(int(x) if x.isdigit() else x for x in e) for e, _ in cov["greedy_order"][:k]}
    W["C"] = CP.Compiler()


def _one(args):
    try:
        return _one_inner(args)
    except Exception as ex:                       # record, do not kill the batch
        import traceback
        return {"j": args[0], "moves": " ".join(map(str, random_scramble(args[1], args[2] + args[0]))),
                "fail": {"kind": "harness", "why": repr(ex), "tb": traceback.format_exc()[-800:]}, "s": 0.0}


def _one_inner(args):
    j, L, seed0, keep = args
    t = time.perf_counter()
    mv = random_scramble(L, seed0 + j)
    moves = " ".join(map(str, mv))
    p = PL.plan(W["B"], W["G"], W["start"], mv, allowed=W["allow"])
    if p is None:
        return {"j": j, "moves": moves, "fail": {"kind": "graph"}, "s": time.perf_counter() - t}
    c = W["C"].compile(p["steps"])
    rec = {"j": j, "moves": moves, "cost": p["cost"], "n_ops": len(c["ops"]), "fail": c["fail"],
           "unrun_edges": [list(map(str, s["edge"])) for s in p["steps"] if s["edge"] not in W["RUN"]],
           "min_pose_clear_m": _min_pose(c["ops"]), "search": c.get("search"),
           "branches": [o["plan"].get("branch") for o in c["ops"] if "branch" in o["plan"]],
           "s": round(time.perf_counter() - t, 1)}
    if keep:
        out = {"meta": {"moves": moves, "allowed": "k8", "seed": seed0 + j, "note": "compile_batch; static; P-179 3b"},
               "plan_cost": p["cost"], "steps": p["steps"], "unrun_edges": rec["unrun_edges"], **c}
        Path(keep).mkdir(parents=True, exist_ok=True)
        (Path(keep) / f"seq_{seed0 + j}.json").write_text(json.dumps(out, default=float), encoding="utf-8")
    return rec


def _min_pose(ops):
    """Smallest recorded clearance of the pose checks (B receive lines, +x turn lines, turn sweeps), per class."""
    vals = {}
    for o in ops:
        p = o["plan"]
        for d_ in (p.get("line_min") or {}).values():
            for c_, v in d_.items():
                vals[c_] = min(vals.get(c_, 1.0), v)
        for c_, v in (p.get("approach_line_min") or {}).items():
            vals[c_] = min(vals.get(c_, 1.0), v)
        tc = p.get("turn_check") or {}
        for v in (tc.get("sweep_min_clear_m") or {}).values():
            vals["sweep_any"] = min(vals.get("sweep_any", 1.0), v)
    return {k: round(v, 5) for k, v in vals.items()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--length", type=int, default=6)
    ap.add_argument("--seed0", type=int, default=178000)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--keep", default=str(HERE / "results" / "compiled" / "batch"))
    a = ap.parse_args()
    t0 = time.time()
    with Pool(a.workers, initializer=_init, initargs=(a.k,)) as pool:
        recs = []
        for r in pool.imap_unordered(_one, [(j, a.length, a.seed0, a.keep) for j in range(a.n)]):
            recs.append(r)
            print(r["j"], r["moves"], "FAIL" if r["fail"] else "ok", r["fail"] or "", r.get("cost"), r["s"], flush=True)
    recs.sort(key=lambda r: r["j"])
    fails = [r for r in recs if r["fail"]]
    out = {"meta": {"n": a.n, "length": a.length, "seed0": a.seed0, "k": a.k, "runtime_s": round(time.time() - t0, 1),
                    "note": "static kinematics; UNSCORED; P-179 3b"},
           "compiled_ok": a.n - len(fails),
           "fail_by_kind": dict(Counter((r["fail"]["kind"], r["fail"].get("why")) for r in fails).most_common()),
           "records": recs}
    out["fail_by_kind"] = {f"{k[0]}: {k[1]}": v for k, v in out["fail_by_kind"].items()}
    (HERE / "results" / f"compile_batch_k{a.k}_L{a.length}.json").write_text(json.dumps(out, indent=1, default=float),
                                                                           encoding="utf-8")
    print("COMPILED_OK", out["compiled_ok"], "/", a.n, out["fail_by_kind"], out["meta"]["runtime_s"], "s")


if __name__ == "__main__":
    main()
