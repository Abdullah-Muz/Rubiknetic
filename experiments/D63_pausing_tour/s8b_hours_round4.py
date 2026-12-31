"""D63: the machine-hours of S7 and S8b once more, with the times of round 4's ten tours, the robot that aims (INFERENCE; UNSCORED; 2026-12-31). No MuJoCo, no planner; reads records, changes nothing.

  python -B s8b_hours_round4.py > results/s8b_hours_round4_2026-12-31.json

As ``s8b_hours.py``: simulated seconds of a turn, a handoff and a carry come from the phases of the ten tours. The operations of a G5 tour are not planned again: their means stand in
``results/return_home_2026-12-24.json``, and how much earlier a tour ends at its fault in ``results/s8b_hours_2026-12-24.json``. For round 3 this gives that file's hours to within one or two (rounding, and its wider
range of speeds). Wall time per simulated second: slowest, mean and fastest tour of the round itself, on this laptop as it was used then.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s8b_hours as H  # noqa: E402

ROUNDS = {"round 3": "pilot_r3/run/results/PR3", "round 4": "pilot_r4/run/results/PR4"}


def hours(folder: Path) -> dict:
    recs = [json.loads(f.read_bytes()) for f in sorted(folder.glob("s?????.json"))]
    s, err = H.seconds(recs)
    home, old = (json.loads((HERE / f"results/{n}_2026-12-24.json").read_bytes()) for n in ("return_home", "s8b_hours"))
    hidden, second = home["start grasp, arm B unrolled"], home["G4's goal (anywhere)"]
    clean = s["rest"] + sum((p["handoffs_mean"] * s["handoff"] + p["carries_mean"] * s["carry"] + 3 * s["turn"]) for p in (hidden, second))
    per = old["simulated_seconds_per_tour"]
    fault = clean * per["to_the_fault"] / per["to_the_end"]
    wall = sorted(r["wall_s"] / r["sim_time_s"] for r in recs)
    speeds = {"fastest tour": wall[0], "mean": sum(r["wall_s"] for r in recs) / sum(r["sim_time_s"] for r in recs), "slowest tour": wall[-1]}

    def of(n_clean: int, n_fault: int, w: float) -> list:
        """[every fault stops its tour, quick compiling; no tour stops early, slow compiling]"""
        beside = [old["operations"]["together"] * c / 3600 + H.CAMERA_H for c in H.COMPILE_S]
        return [round((n_clean * clean + n_fault * f) * w / 3600 + (n_clean + n_fault) * b) for f, b in zip((fault, clean), beside)]
    return {"records": len(recs), "simulated_seconds": {k: round(v, 1) for k, v in s.items()}, "error_of_this_model_per_tour_percent": [round(min(err), 1), round(max(err), 1)],
            "simulated_seconds_per_G5_tour": round(clean), "wall_seconds_per_simulated_second": {k: round(v, 1) for k, v in speeds.items()},
            "hours": {k: {"S7": of(4, 8, w), "S8b": of(12, 24, w), "S7 and S8b": of(16, 32, w), "24 replaced fault tours": of(0, 24, w), "all of it": of(16, 56, w)} for k, w in speeds.items()}}


if __name__ == "__main__":
    print(json.dumps({k: hours(H.HERE.parent / "E9_scored_g4" / f) for k, f in ROUNDS.items()}, indent=1))
