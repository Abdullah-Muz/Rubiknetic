"""D40 carry RCA: would a robot-signal carry rule have fired, and when? (numpy only; offline on recorded monitor samples)

Candidate signals during a carry (all in the monitor export, robot side): A's aperture apA (A's own gripper encoder),
B's tracking error track_mm and B's wrist F/T (B is parked, so a change means something touched B).
Bands: apA dev3 A2 band (signals.py THRESHOLDS dev3 'band' apA = 55.01..56.51 mm), read here from the monitor's
calibration is not needed: the numbers are copied and labelled. Clean reference = the 21 other executed D10 carries.
"""
import json
from pathlib import Path

import numpy as np

from carry_events import analyse

HERE = Path(__file__).parent
APA_BAND = (55.01, 56.51)          # signals.py dev3 band apA (A's A2 band) - copied, see signals.py line ~42


def main():
    rows = json.loads((HERE / "compare_edge.json").read_text(encoding="utf-8"))
    clean = {"apA_min": [], "apA_max": [], "trkB_max": [], "fB_max": []}
    out = {"apA_band_mm": APA_BAND}
    for x in rows:
        ph = "C2_carry" if x["carry"] == 1 else f"C2_carry#{x['carry']}"
        ev, (t, vA, dcin, T, st, apA, trk, fB, sg) = analyse(int(x["trial"][1:]), ph)
        if x["trial"] == "s28149" and x["carry"] == 3:
            out_band = (apA < APA_BAND[0]) | (apA > APA_BAND[1])
            out["s28149_c3"] = {
                "t_carry_start": ev["t_start"],
                "t_apA_out_of_band": float(st[np.argmax(out_band)]) if out_band.any() else None,
                "t_apA_lt_50": ev["t_apA_lt_50"], "t_apA_lt_10": ev["t_apA_lt_10"],
                "t_support_lost_trace": ev["t_support0"], "t_trkB_gt_5mm": ev["t_trkB_gt_5"],
                "t_fB_change_gt_2N": ev["t_fB_change_gt_2"], "fB_change_max_N": ev["fB_change_max_N"],
                "t_fB_change_max": ev["t_fB_change_max"], "trkB_max_mm": ev["trkB_max_mm_200Hz"],
                "t_trkB_max": ev["t_trkB_max"]}
        else:
            clean["apA_min"].append(float(apA.min()))
            clean["apA_max"].append(float(apA.max()))
            clean["trkB_max"].append(float(trk.max()))
            clean["fB_max"].append(float(fB.max()))
    out["clean_21"] = {k: {"min": round(min(v), 3), "max": round(max(v), 3), "n": len(v)} for k, v in clean.items()}
    (HERE / "detection_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
