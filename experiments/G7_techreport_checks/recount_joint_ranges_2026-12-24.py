"""Counts planned joint angles outside the maker's current xArm7 ranges, in the plans of the G4 pilots D10, PR2 and PR3,
and the peak speed of the way back of arm B's last joint. Written separately from
experiments/D61_g6_long_plans/arm_b_last_joint.py (branch g5-plan-from-camera, 8bd29c74), whose counts it checks.
Standard library only; reads plans and records, no simulation. Ranges: docs/research/PHASE_0_SOURCE_REGISTER.md, S21.
Way back: experiments/D18_two_arm_m7/two_arm.py, move(): half a cosine over 1 s, so the peak is angle x pi / 2 per second.

Usage: python3 -I recount_joint_ranges_2026-12-24.py PR3_REPO > recount_joint_ranges_out_2026-12-24.json
"""
import glob
import json
import math
import os
import sys
from collections import Counter

ROOT = os.path.abspath(sys.argv[1])
E9 = ROOT + "/experiments/E9_scored_g4/"
RANGE = ((-360, 360), (-117, 116), (-360, 360), (-6, 225), (-360, 360), (-97, 180), (-360, 360))


def postures(o, where=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from postures(v, k)
    elif isinstance(o, list):
        if len(o) == 7 and all(isinstance(x, (int, float)) for x in o):
            yield [math.degrees(x) for x in o]
        else:
            for x in o:
                yield from postures(x, where)


out = {"tours": 0, "carries": 0, "carries_with_joint_2_above_116": 0, "tours_with_such_a_carry": 0, "largest_joint_2_deg": 0.0,
       "joints_outside_the_range": Counter(), "half_turns": Counter(), "turns": Counter(), "per_round": {}}
for folder, label in (("pilot_d10", "D10"), ("pilot_r2", "PR2"), ("pilot_r3", "PR3")):
    r = Counter()
    for f in sorted(glob.glob(f"{E9}{folder}/run/results/{label}/s*.json")):
        rec = json.load(open(f))
        plan = rec["plan"].replace("\\", "/")
        ops = json.load(open(plan if os.path.isabs(plan) else f"{ROOT}/{plan}"))["ops"]
        r["tours"] += 1
        here = 0
        for op in ops:
            qs = list(postures(op))
            for j in {j for q in qs for j in range(7) if not RANGE[j][0] - 0.01 <= q[j] <= RANGE[j][1] + 0.01}:
                out["joints_outside_the_range"][f"joint {j + 1}, in {op['op']}"] += 1
            if op["op"] == "carry":
                r["carries"] += 1
                top = max(q[1] for q in qs)
                here += top > 116
                out["largest_joint_2_deg"] = max(out["largest_joint_2_deg"], round(top, 2))
        r["carries_above"] += here
        r["tours_above"] += here > 0
        moves = [t["move"]["move"] for t in rec["turn_logs"].values()]
        out["turns"][label] += len(moves)
        out["half_turns"][label] += sum(m.endswith("2") for m in moves)
    out["per_round"][label] = dict(r)
    out["tours"] += r["tours"]
    out["carries"] += r["carries"]
    out["carries_with_joint_2_above_116"] += r["carries_above"]
    out["tours_with_such_a_carry"] += r["tours_above"]
out["peak_speed_way_back_deg_per_s"] = {a: round(a * math.pi / 2, 1) for a in (90, 180, 270, 360)}
json.dump(out, sys.stdout, indent=1)
print()
