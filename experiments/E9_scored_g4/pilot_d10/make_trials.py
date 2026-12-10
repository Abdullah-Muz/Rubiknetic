"""Writes the D10 pre-freeze pilot trial list (P-183 D10, P-185 (1); UNSCORED, smoke mode of run.py).
Seeds 28145-28150 (decided), clean tours, holds alternated by trial index (draft §3.2: even c1, odd straddle),
sequence = random_scramble(6, seed + 500000), plans compiled in a01ce92 (D28 results/compiled/pilot_d10).
Config values are PROVISIONAL for this pilot only (FREEZE_READINESS_PROPOSAL Q3; not the frozen values)."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run as R  # noqa: E402

trials = []
for i, s in enumerate(range(28145, 28151)):
    d = s + R.DRAW_OFFSET
    trials.append({"exp": "D10", "tid": f"s{s}", "seed": s, "hold": R.HOLDS[i % 2],
                   "sequence": R.scramble_string(d),
                   "plan": f"experiments/D28_g4_planner/results/compiled/pilot_d10/seq_{d}.json",
                   "fault": None, "fault_op": None, "scored": False, "draw_seed": d, "r": 0})
doc = {"mode": "smoke",
       "config": {"min_free_mem_gb": 2.0, "min_free_disk_gb": 5.0, "void_policy": "fail",
                  "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},
                  "seed_ranges": [[28145, 28150]], "workers": 1},
       "skipped_draws": [], "trials": trials}
R.load_trials(doc)                                   # raises Refusal on any problem
(HERE / "trials.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
print("ok", [(t["tid"], t["hold"], t["sequence"]) for t in trials])
