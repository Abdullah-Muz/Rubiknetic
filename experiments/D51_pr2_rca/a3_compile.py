"""D51 option A3 (UNSCORED, PROPOSAL; PREPARED 2026-12-19, NOT RUN: it uses MuJoCo through compile.py): compile the
orthogonal-receive plans of a3_coverage.py (variant and edge set as there) with D28 compile.py, exactly as
compile_batch.py does for the D28 planner's plans (same Compiler, same per-sequence plan file layout), so that the
edges outside the pilot set get their transits planned and collision-checked.

A plan that cannot be compiled is a PLANNER_FAILURE (recorded, not repaired), as compile_batch.py. One process, no
pool (the one-process memory rule); about 5 min per plan (INFERENCE: OPTION_DESIGNS.md §1.2 A3).

Usage (WSL, after the pilot, one MuJoCo job at a time; repo root of a checkout with third_party_cad/):
  OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D51_pr2_rca/a3_compile.py --seeds 528153 \
      --variant tie --set all --keep experiments/D51_pr2_rca/out/a3_compiled
Output: <keep>/seq_<seed>.json (compile_batch layout, meta["allowed"] = "a3-<set>-<variant>") and
<keep>/a3_compile_summary.json.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a3_coverage as A3  # noqa: E402  (puts D28 on sys.path)

import compile as CP  # noqa: E402  (D28 compile.py: MuJoCo)
from compile_batch import _min_pose  # noqa: E402
from rubiknetic.cube_logic.scramble import random_scramble  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seeds", required=True, help="comma-separated sequence draws (random_scramble seeds)")
    ap.add_argument("--length", type=int, default=6)
    ap.add_argument("--variant", default="tie", choices=sorted(A3.VARIANTS))
    ap.add_argument("--set", default="all", choices=["pilot", "d10", "all"])
    ap.add_argument("--keep", required=True)
    a = ap.parse_args()
    B, G, start = A3.PL.load("coax")
    RUN = A3.PL.run_edges()
    sets = {n: RUN | A3.greedy_ranks(r) for n, r in A3.SETS_RANKS.items()}
    sets["all"] = None
    H, P, N = A3.VARIANTS[a.variant]
    C = CP.Compiler()
    keep = Path(a.keep)
    keep.mkdir(parents=True, exist_ok=True)
    recs = []
    for seed in [int(x) for x in a.seeds.split(",") if x.strip()]:
        t = time.perf_counter()
        mv = random_scramble(a.length, seed)
        moves = " ".join(map(str, mv))
        p = A3.plan_cost(B, G, start, mv, H, P, sets[a.set], N, sets["pilot"])
        if p is None:
            recs.append({"seed": seed, "moves": moves, "fail": {"kind": "graph"}})
            continue
        c = C.compile(p["steps"])
        d = A3.describe(p, sets["pilot"])
        rec = {"seed": seed, "moves": moves, "cost": p["cost"], "fail": c["fail"], "n_ops": len(c["ops"]),
               "parallel": d["parallel"], "receives": d["receives"],
               "edges_outside_pilot_set": d["edges_outside_pilot_set"], "min_pose_clear_m": _min_pose(c["ops"]),
               "s": round(time.perf_counter() - t, 1)}
        recs.append(rec)
        out = {"meta": {"moves": moves, "allowed": f"a3-{a.set}-{a.variant}", "seed": seed,
                        "note": "D51 option A3 (UNSCORED, PROPOSAL): orthogonal-receive plan, a3_coverage.plan_cost"},
               "plan_cost": p["cost"], "steps": p["steps"], "unrun_edges": d["edges_outside_pilot_set"], **c}
        (keep / f"seq_{seed}.json").write_text(json.dumps(out, default=float), encoding="utf-8")
        print(seed, moves, "FAIL" if c["fail"] else "ok", c["fail"] or "", p["cost"], rec["s"], flush=True)
    (keep / "a3_compile_summary.json").write_text(json.dumps({"variant": a.variant, "set": a.set, "records": recs},
                                                             indent=1, default=float), encoding="utf-8")
    return 0 if all(not r["fail"] for r in recs) else 1


if __name__ == "__main__":
    sys.exit(main())
