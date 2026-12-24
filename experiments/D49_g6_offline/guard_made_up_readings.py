"""Made-up readings for the test of the real planner inside the guard, with the hash of the reply that the same program gives OUTSIDE it (UNSCORED; 2026-12-24).

  PYTHONPATH=<worktree with D59, D61>/src python -B guard_made_up_readings.py G5_WORKTREE        writes results/guard_made_up_readings_2026-12-24.json

Twelve states of 1 to 20 turns, development seeds 886000 to 886099, made-up letters, no picture. No MuJoCo."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

HERE, G5 = Path(__file__).resolve().parent, Path(sys.argv[1])
sys.path.insert(0, str(G5 / "experiments/D61_g6_long_plans"))
import g6_wrapper as W  # noqa: E402
import made_up as M  # noqa: E402
import reading_log as RL  # noqa: E402

import rubiknetic  # noqa: E402

rubiknetic.__path__.append(str(HERE.parents[1] / "src/rubiknetic"))
from rubiknetic.g6.reading_solver import solve_reading  # noqa: E402

# six numbers of turns as in the first version and the review (1 to 20), and six new ones; the seeds are the author's
STATES = [(n, 886000 + n) for n in (1, 4, 8, 11, 14)] + [(20, 886000)] + [(n, 886040 + n) for n in (2, 6, 9, 13, 17, 19)]
side, rows = W.ReadingToPlan(solve_reading, 10_000_000, 12_000_000), []
for turns, seed in STATES:
    d = M.reading(M.state_of(M.case(turns, seed)[0]))
    raw = RL.canonical({"schema": W.G6_SCHEMA, "pictures": ["ab" * 32], "fields": RL.choose(d).gate.record_fields(), "raw": d})
    r = side.plan_from_reading(raw)
    rows.append({"turns": turns, "seed": seed, "record": raw.decode(), "action": r["action"], "solution_turns": len(r["solver"]["solution"].split()),
                 "reply_outside_sha256": hashlib.sha256(json.dumps(r, sort_keys=True, separators=(",", ":")).encode()).hexdigest()})
(HERE / "results/guard_made_up_readings_2026-12-24.json").write_text(json.dumps({"note": "made-up readings; DEVELOPMENT; UNSCORED", "readings": rows}, indent=1) + "\n", newline="\n")
print([(r["turns"], r["action"], r["solution_turns"]) for r in rows])
