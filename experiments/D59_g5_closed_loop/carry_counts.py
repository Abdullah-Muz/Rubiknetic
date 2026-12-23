"""D59: carries inside a grasp, counted in the eight committed compiled plans (static reading of files; 2026-12-23). Input for
``SLIP_ACROSS_CARRIES.md``.

  PYTHONPATH=src python -B experiments/D59_g5_closed_loop/carry_counts.py     writes results/carry_counts.json

FACT behind it: a carry turns the cube about its own centre, which stays at the hand-over point C (``D26 tour_plan.plan_carry``), so inside a
grasp the gripper pose changes only at a carry (and by the millimetres of a re-centring step). D54's O-points are the check points.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
COMPILED = HERE.parent / "D28_g4_planner/results/compiled"
PLANS = sorted([*(COMPILED / "dev").glob("seq_*.json"), *(COMPILED / "pilot_d10").glob("seq_*.json")])


def angle(step: dict) -> int:
    Q = np.array(step["R_after"], float) @ np.array(step["R_before"], float).T
    return round(float(np.degrees(np.arccos(np.clip((np.trace(Q) - 1) / 2, -1, 1)))))


def grasps_of_a(steps: list[dict]) -> list[dict]:
    """Arm A's grasps: the gripper poses in order, the check points at each pose, the angles of the carries between them."""
    new = lambda first: {"poses": [first], "checks": [0], "angles": []}  # noqa: E731
    out = [new(None)]
    out[0]["checks"][0] = 1                                                    # the start check
    holder = "A"
    for s in steps:
        g = out[-1]
        if s["kind"] == "handoff":
            holder = s["edge"][3]
            if holder == "A":
                out.append(new(s["edge"][4]))
                out[-1]["checks"][0] = 1                                       # after the handoff
        elif s["kind"] == "reorient":
            assert holder == "A"
            g["poses"][-1] = s["edge"][2]
            g["poses"].append(s["edge"][3])
            g["checks"].append(1)                                              # after the carry
            g["angles"].append(angle(s))
        else:
            g["poses"][-1] = s["edge"][1]
            g["checks"][-1] += 2                                               # before and after the turn
    out[-1]["checks"][-1] += 1                                                 # the final check
    return out


def count() -> dict:
    rows = [g for p in PLANS for g in grasps_of_a(json.loads(p.read_text())["steps"])]
    ang = Counter(a for g in rows for a in g["angles"])
    world = Counter()
    for p in PLANS:
        for s in json.loads(p.read_text())["steps"]:
            if s["kind"] == "reorient":
                world[f"{s['edge'][2]} -> {s['edge'][3]}"] += 1
    return {"plans": len(PLANS), "grasps_of_a": len(rows), "grasps_with_a_carry": sum(bool(g["angles"]) for g in rows),
            "grasps_with_two_or_more_carries": sum(len(g["angles"]) > 1 for g in rows), "carries": sum(ang.values()),
            "carries_by_angle_deg": {str(k): v for k, v in sorted(ang.items())}, "kinds_of_carry": dict(sorted(world.items())),
            "grasps_that_come_back_to_an_earlier_pose": sum(len(set(g["poses"])) < len(g["poses"]) for g in rows),
            "checks_in_a_grasps": sum(sum(g["checks"]) for g in rows),
            "checks_that_set_the_reference_of_a_grasp": len(rows),
            "checks_after_a_carry_compared_across_it": sum(sum(g["checks"][1:]) for g in rows),
            "poses_with_one_check_only": sum(c == 1 for g in rows for c in g["checks"]),
            "poses_of_all_grasps": sum(len(g["checks"]) for g in rows),
            "a_grasps_after_a_carry_that_end_in_a_handoff": sum(bool(g["angles"]) for g in rows) - sum(
                bool(grasps_of_a(json.loads(p.read_text())["steps"])[-1]["angles"]) for p in PLANS)}


if __name__ == "__main__":
    (HERE / "results/carry_counts.json").write_text(json.dumps(count(), indent=1) + "\n", newline="\n")
