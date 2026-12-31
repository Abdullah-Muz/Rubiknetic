"""Largest rotation (and slip) of the cube in arm A's hand during a turn, by pilot round and by arm B's hold, and a second way to
get both numbers: from the cube's pose in arm A's gripper that is stored at the end of the phase before the turn (TA_x) and of the
turn (TURN_x). Reads records only; no simulation; needs numpy.
Usage: python3 -B recount_core_rotation_2026-12-24.py PR3_REPO > recount_core_rotation_out_2026-12-24.json"""
import glob
import json
import math
import os
import sys

import numpy as np

E9 = os.path.join(os.path.abspath(sys.argv[1]), "experiments", "E9_scored_g4")
LIMIT = 2.0
out, worst, worst_slip, n = {}, 0.0, 0.0, 0
for folder, label in (("pilot_d10", "D10"), ("pilot_r2", "PR2"), ("pilot_r3", "PR3")):
    for f in sorted(glob.glob(f"{E9}/{folder}/run/results/{label}/s*.json")):
        r = json.load(open(f))
        g = out.setdefault(f"{label} {r['hold']}", {"tours": 0, "turns": 0, "over_the_limit": 0, "largest": []})
        g["tours"] += 1
        finished = r["safe_stop"] is None and r["ops_completed"] == len(r["ops"])
        for tag, log in r["turn_logs"].items():
            m, a, b = log["move"], r["phase_end_core_pose"][f"TA_{tag}"]["A"], r["phase_end_core_pose"][f"TURN_{tag}"]["A"]
            c = (np.trace(np.array(a["R"]).T @ np.array(b["R"])) - 1) / 2
            worst = max(worst, abs(math.degrees(math.acos(max(-1.0, min(1.0, float(c))))) - m["core_rot_deg"]))
            worst_slip = max(worst_slip, abs(float(np.linalg.norm(np.subtract(b["p_mm"], a["p_mm"]))) - m["core_slip_mm"]))
            n += 1
            g["turns"] += 1
            g["over_the_limit"] += m["core_rot_deg"] > LIMIT
            g["largest"].append([round(m["core_rot_deg"], 3), f"s{r['seed']}", tag, m["move"], "tour finished" if finished else "tour stopped"])
for g in out.values():
    g["largest"] = sorted(g["largest"], reverse=True)[:4]
json.dump({"limit_deg": LIMIT, "by_round_and_hold": out, "turns_compared": n, "largest_difference_rotation_deg": worst, "largest_difference_slip_mm": worst_slip}, sys.stdout, indent=1)
print()
