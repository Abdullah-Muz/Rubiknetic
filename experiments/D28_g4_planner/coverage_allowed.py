"""D28 (P-184 (1); UNSCORED; static kinematics only, planner only, no compile): graph-plan coverage of a block of random
sequence draws under a fixed allowed edge set (run edges + greedy ranks 1..k of coverage_coax_L6.json, minus excluded
ranks). Reuses coverage.py's restricted-plan worker. A reference row with no exclusion is reported alongside.

Usage (WSL): python coverage_allowed.py [--seed0 533000] [--n 1000] [--k 8] [--exclude-ranks 5,6] [--workers 3]
                                        [--out results/coverage_x56_533000.json]
Draws 533000-533999 are the sequence draws of the approved scored block (P-183 D3); this is offline planning only.
"""
from __future__ import annotations

import argparse
import json
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import coverage as CV
import planner as PL
from compile_batch import _ints, greedy_edges

HERE = Path(__file__).resolve().parent


def _row(pool, allowed, a):
    r = pool.map(CV._restricted, [(j, a.length, a.seed0, allowed) for j in range(a.n)], chunksize=8)
    costs = [c for _, c in r if c is not None]
    return {"planned": len(costs), "n": a.n,
            "unplannable_draws": [a.seed0 + j for j, c in r if c is None],
            "handoffs_mean": round(float(np.mean([c[0] for c in costs])), 3) if costs else None,
            "reorients_mean": round(float(np.mean([c[1] for c in costs])), 3) if costs else None,
            "handoffs_max": int(max(c[0] for c in costs)) if costs else None,
            "reorients_max": int(max(c[1] for c in costs)) if costs else None}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed0", type=int, default=533000)
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--length", type=int, default=6)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--exclude-ranks", default="5,6")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=str(HERE / "results" / "coverage_x56_533000.json"))
    a = ap.parse_args()
    excl = _ints(a.exclude_ranks)
    t0 = time.time()
    RUN = PL.run_edges()
    allowed = RUN | greedy_edges(a.k, excl)
    ref = RUN | greedy_edges(a.k)
    with Pool(a.workers, initializer=CV._init, initargs=("coax",)) as pool:
        main_row = _row(pool, allowed, a)
        ref_row = _row(pool, ref, a)
    out = {"meta": {"seed0": a.seed0, "n": a.n, "draws": f"{a.seed0}-{a.seed0 + a.n - 1}", "length": a.length,
                    "k": a.k, "exclude_ranks": excl, "run_edges": len(RUN), "allowed_edges": len(allowed),
                    "allowed_non_run": sorted(map(list, (map(str, e) for e in allowed - RUN))),
                    "runtime_s": None, "workers": a.workers,
                    "note": "planner only (graph plan, no compile); static kinematics (D22); UNSCORED; P-184 (1)"},
           "allowed": main_row, "reference_no_exclusion": ref_row}
    out["meta"]["runtime_s"] = round(time.time() - t0, 1)
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({"allowed": {k: v for k, v in main_row.items() if k != "unplannable_draws"},
                      "reference": {k: v for k, v in ref_row.items() if k != "unplannable_draws"},
                      "runtime_s": out["meta"]["runtime_s"]}))


if __name__ == "__main__":
    main()
