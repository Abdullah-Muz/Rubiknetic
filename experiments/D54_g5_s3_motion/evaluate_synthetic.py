"""D54 (UNSCORED; SYNTHETIC; no simulation, no render): the S3 monitor rules under synthetic perception error models.

For each compiled fixture plan (D28 results/compiled: d22_tour, dev/*, pilot_d10/*) and each error model, clean tours
(``N_CLEAN`` seeds) and belief-side faulted tours (wrong_start, skipped_turn, over_rotation, wrong_layer; ``N_FAULT``
seeds, the faulted turn drawn per seed) are replayed through ``SyntheticPerception`` -> ``RuntimeMonitor`` and scored
(``evaluate.aggregate``). Writes ``results_synthetic.json``.

What this measures: how the DECISION RULES (M1-M6) turn per-check errors of a given synthetic kind into tour stops,
detections and latencies. What it does NOT measure: the D47 estimator's error process (independent per-facelet
errors with a fixed confident margin are not D47 behaviour; D47 never produced a confident misread on clean
development states, README steps 4-12), or any real-render false-alarm rate.

Run (WSL, one process, ~15 min): OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D54_g5_s3_motion/evaluate_synthetic.py
"""
from __future__ import annotations

import json
import resource
import time
from pathlib import Path

from rubiknetic.g5_motion import evaluate as E

HERE = Path(__file__).resolve().parent
COMPILED = HERE.parents[0] / "D28_g4_planner" / "results" / "compiled"
PLANS = sorted([COMPILED / "d22_tour.json", *(COMPILED / "dev").glob("seq_*.json"),
                *(COMPILED / "pilot_d10").glob("seq_*.json")])
N_CLEAN, N_FAULT = 20, 3
MODELS = {
    "unread15": E.SyntheticErrorModel(p_unread=0.15),
    "unread15_misread1e-3": E.SyntheticErrorModel(p_unread=0.15, p_misread=1e-3),
    "unread15_misread1e-2": E.SyntheticErrorModel(p_unread=0.15, p_misread=1e-2),
    "unread15_burst1e-2": E.SyntheticErrorModel(p_unread=0.15, p_burst=1e-2, burst_size=3),
    "unread15_camfault5e-2": E.SyntheticErrorModel(p_unread=0.15, p_camera_fault=0.05),
    "unread40": E.SyntheticErrorModel(p_unread=0.40),
}


def main() -> None:
    t0 = time.perf_counter()
    plans = {(p.stem if p.parent.name == "compiled" else f"{p.parent.name}/{p.stem}"): json.loads(p.read_text())
             for p in PLANS}
    out = {"status": "UNSCORED SYNTHETIC (D54): decision rules under synthetic error models; not estimator "
                     "evidence, not a real-render rate", "n_plans": len(plans), "n_clean_seeds": N_CLEAN,
           "n_fault_seeds": N_FAULT, "monitor_config": "MonitorConfig() defaults", "models": {}}
    for mname, model in MODELS.items():
        rows = []
        for tag, plan in plans.items():
            rows += E.evaluate_plan(plan, model, seeds=range(N_CLEAN), faults=(None,), tour_tag=tag)
            rows += E.evaluate_plan(plan, model, seeds=range(1000, 1000 + N_FAULT), faults=E.FAULTS, tour_tag=tag)
        agg = E.aggregate(rows)
        agg["error_model"] = model.__dict__
        out["models"][mname] = agg
        c = agg["clean_tours"]["false_stop"]
        g = agg["gating_checks_false_contradiction"]
        print(f"{mname}: clean tours {c['k']}/{c['n']} stopped; gating false contradictions {g['k']}/{g['n']}; "
              + "; ".join(f"{f} {v['detected']['k']}/{v['detected']['n']}" for f, v in agg["faults"].items()),
              f"[{time.perf_counter() - t0:.0f}s]", flush=True)
    out["runtime_s"] = round(time.perf_counter() - t0, 1)
    out["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    (HERE / "results_synthetic.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
