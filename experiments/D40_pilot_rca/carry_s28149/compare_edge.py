"""D40 carry RCA: every executed D10 pilot carry (numpy only): start conditions and carry-phase robot/audit signals.

Per carry: edge, previous A op's q_app - q_grasp wrap mismatch (wrap_scan.json), A gripper-base peak speed and path
length, cube shift in A's frame, support, A aperture min (monitor apA), B tracking error max (monitor track_mm) and the
record's track_err_mm, B F/T change, B body position at the carry start, the preceding a_receive's fuse log, and the
cube offset in A's grasp at the stage before the carry (record `stages`).
"""
import json
from pathlib import Path

import numpy as np

from carry_events import analyse

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "experiments/E9_scored_g4/pilot_d10/run/results/D10"
HERE = Path(__file__).parent


def main():
    ws = json.loads((HERE / "wrap_scan.json").read_text(encoding="utf-8"))
    rows = []
    for c in ws["pilot_carries"]:
        if not c["executed"]:
            continue
        r = json.loads((RES / f"{c['trial']}.json").read_text(encoding="utf-8"))
        ph = "C2_carry" if c["carry"] == 1 else f"C2_carry#{c['carry']}"
        if ph not in r["phases"]:
            continue
        ev, (t, vA, dcin, T, st, apA, trk, fB, sg) = analyse(int(c["trial"][1:]), ph)
        rp = r["phases"][ph]
        # the stage recorded just before the carry (the preceding handoff k, a turn, or its recentre)
        prev_stage = [s for s in r["stages"] if s["t"] <= ev["t_start"] + 1e-6][-1]
        # the preceding a_receive's handoff log (fuse): the largest k with a fuse entry before the carry
        hk = [int(k) for k, v in r["handoff_logs"].items() if "fuse" in v and "B_target_offset_mm" not in v]
        st_k = {s["k"]: s["t"] for s in r["stages"] if isinstance(s["k"], int)}
        hk = [k for k in hk if st_k.get(k, 1e9) <= ev["t_start"]]
        fuse = r["handoff_logs"][str(max(hk))]["fuse"] if hk else None
        rows.append({
            "trial": c["trial"], "carry": c["carry"], "op": c["op"], "edge": c["edge"],
            "wrap_mismatch_rad": c.get("q_app_minus_q_grasp_maxabs_rad"),
            "seg1_cmd_step_rad": c.get("first_segment_cmd_step_maxabs_rad"),
            "A_speed_max_mps": ev["A_speed_max_mps"], "A_path_mm": ev["A_path_len_mm"],
            "A_start_end_mm": ev["A_start_end_mm"], "cin_shift_max_mm": ev["cin_shift_max_mm"],
            "support_min": ev["support_min"], "apA_min": round(float(apA.min()), 2),
            "trkB_max_200Hz": ev["trkB_max_mm_200Hz"], "rec_track_err_mm": round(rp["track_err_mm"], 2),
            "fB_change_max_N": ev["fB_change_max_N"], "arm_arm": rp["arm_arm"], "robot_stand": rp["robot_stand"],
            "pen_pad_mm": round(rp["pen_pad"], 3), "B_body_at_start_mm": np.round(T[0, 22:25], 1).tolist(),
            "prev_stage": {"k": prev_stage["k"], "core_in_holder_minus_nominal_mm":
                           prev_stage["core_in_holder_minus_nominal_mm"]},
            "prev_a_receive_fuse": fuse,
        })
    (HERE / "compare_edge.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    keys = ("trial", "carry", "op", "wrap_mismatch_rad", "seg1_cmd_step_rad", "A_speed_max_mps", "A_path_mm",
            "cin_shift_max_mm", "support_min", "apA_min", "trkB_max_200Hz", "rec_track_err_mm", "fB_change_max_N",
            "arm_arm", "pen_pad_mm")
    print(" | ".join(keys) + " | edge | B_body_start | prev_stage cinA-nom | fuse pad_nom-giver")
    for x in rows:
        f = x["prev_a_receive_fuse"]
        print(" | ".join(str(x[k]) for k in keys), "|", x["edge"].replace("COAX-p97:", ""), "|", x["B_body_at_start_mm"],
              "|", x["prev_stage"]["k"], x["prev_stage"]["core_in_holder_minus_nominal_mm"], "|",
              None if f is None else round(f["pad_nominal_minus_giver_mm"], 3))


if __name__ == "__main__":
    main()
