"""D54 (UNSCORED; no simulation, no render): run the S3 check-point scheduler on the compiled fixture plans already in
the repo (D28 results/compiled: d22_tour, dev/*, pilot_d10/*; read-only) and write ``results_schedule_fixtures.json``:
per plan the phase count, candidate / possible check points per O-point, why candidates are impossible, and the
visibility model's facelet counts at the O-points; plus the model's counts at the two situations of D47's only
real-pose run (A holds at the G2 pose with B at its pre-grasp = P1_1; B holds after A's retreat = H6_1).

Run (WSL): OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D54_g5_s3_motion/schedule_fixtures.py
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from rubiknetic.g5_motion import schedule as S

HERE = Path(__file__).resolve().parent
COMPILED = HERE.parents[0] / "D28_g4_planner" / "results" / "compiled"
PLANS = sorted([COMPILED / "d22_tour.json", *(COMPILED / "dev").glob("seq_*.json"),
                *(COMPILED / "pilot_d10").glob("seq_*.json")])


def main() -> None:
    out = {"status": "UNSCORED DEVELOPMENT (D54); scheduler on compiled fixture plans; pose-based visibility model "
                     "(optimistic, see visibility.py); no render", "plans": {}}
    t_all = time.perf_counter()
    totals = {"O0": 0, "O1": 0, "O2": 0, "O3": 0, "O4": 0, "O5": 0, "extra_possible": 0, "extra_candidates": 0}
    for p in PLANS:
        plan = json.loads(p.read_text())
        t0 = time.perf_counter()
        sch = S.build_schedule(plan)
        dt = time.perf_counter() - t0
        o = sch.o_points()
        vis = {}
        for c in o:
            vis.setdefault(c.o_point, []).append(c.n_visible)
        for k in ("O0", "O1", "O2", "O3", "O4", "O5"):
            totals[k] += sum(c.o_point == k for c in o)
        ex = [c for c in sch.candidates if c.o_point is None]
        totals["extra_candidates"] += len(ex)
        totals["extra_possible"] += sum(c.possible for c in ex)
        key = p.stem if p.parent.name == "compiled" else f"{p.parent.name}/{p.stem}"
        out["plans"][key] = {"moves": plan["meta"]["moves"], "digest": sch.digest()[:16], "build_s": round(dt, 3),
                             "summary": sch.summary(),
                             "o_point_visible": {k: {"min": min(v), "median": float(np.median(v)), "max": max(v)}
                                                 for k, v in sorted(vis.items())},
                             "o_point_min_discriminating": min(c.min_discriminating for c in o)}
        print(key, sch.summary()["n_o_points_possible"], "O-points,", sch.summary()["n_possible"], "possible of",
              sch.summary()["n_candidates"], f"{dt:.2f}s", flush=True)
    n = len(PLANS)
    out["totals"] = {**totals, "n_plans": n, "o_points_per_tour_mean": round(sum(totals[f"O{i}"] for i in range(6)) / n, 2),
                     "gating_per_tour_mean": round(sum(totals[k] for k in ("O0", "O2", "O3", "O4")) / n, 2)}
    first = json.loads((COMPILED / "pilot_d10" / "seq_528145.json").read_text())
    sch = S.build_schedule(first)
    by = {c.phase: c for c in sch.candidates}
    out["d47_step11_situations"] = {
        ph: {"n_visible": by[ph].n_visible, "n_unseen_by_model": 54 - by[ph].n_visible,
             "grips": by[ph].grips, "note": note}
        for ph, note in (("P1_1", "A holds at the G2 pose, B at its +x pre-grasp (D47 step 11 view 1: 7 unread)"),
                         ("H6_1", "B holds alone, A retreated (D47 step 11 view 2: 10 unread)"))}
    out["runtime_s"] = round(time.perf_counter() - t_all, 2)
    (HERE / "results_schedule_fixtures.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["totals"]), json.dumps({k: v["n_visible"] for k, v in out["d47_step11_situations"].items()}))


if __name__ == "__main__":
    main()
