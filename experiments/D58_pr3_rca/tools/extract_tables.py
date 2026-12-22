"""D58 copy of D51's extract_tables.py (records only, NO simulation): per-turn and per-handoff tables for a chosen
pilot (gap G-8). Source: experiments/D51_pr2_rca/extract_tables.py on g4-pr2-rca (blob b4cc96a, last changed 515dda3);
D51's copy is not edited. Changes: the pilot label, record folder, trial list and output folder come from
pilot_cfg.py (D58_PILOT, D58_TRIALS, D58_RESULTS, D58_OUT; PR2 and D51's six records by default, so D51's tables
reproduce byte for byte; PR3 only after pilot_r3/logs/PILOT_DONE exists); `--results` replaces `--pr2` (kept as an
alias). The rest is D51's text:

Reads finished pilot records read-only (json via open(..., "r"); nothing is written next to them) and their compiled
plans, and writes small derived tables to <D58_OUT>/tables/.

Inputs (read only):
  pilot records  <record folder>/<trial>.json  (PR2 default: pilot_r2/run/results/PR2/s28151..s28156.json, P-203)
  D10 records    experiments/E9_scored_g4/pilot_d10/run/results/D10/s28145..s28150.json
  plans          the path in each record's `plan` field (compiled plans; read only)

Per turn (one row per turn log, matched to the plan's turn ops in order):
  move metrics from turn_logs[tag]["move"] (two_arm.py move(): core_rot_deg = |rotvec(R1 R0^T)| of the core in A's
  gripper-base frame from move() start to the end of the roll-back; nontarget_drift_deg = max |rotation about the
  turned face axis| of the non-target corner/edge cubies between move() start and the open before the roll-back);
  A's and B's grasps, the edge key (A_gid, B turn grasp, quarter turns), A's posture for +-y turns (plan qA);
  the core's rotation in A's frame between phase ends (phase_end_core_pose, P-185) Z_t -> TP -> TA -> TURN -> TR,
  and the rotation axis of TA -> TURN (about move()'s window) in A's gripper axes (x, y = pad axis, z = approach).
Per handoff (online_decisions A2/I1, handoff_logs attempts): receiver, closure aperture vs band, margins.

Usage (WSL):  D58_PILOT=PR3 D58_OUT=DIR python -B extract_tables.py [--results DIR] [--d10 DIR]   (or run_offline.sh)
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pilot_cfg  # noqa: E402

CFG = pilot_cfg.resolve()                     # refuses (exit 2) before any record is opened
OUT = CFG.tables

CORE_ROT_MAX, DRIFT_MAX, TURN_ERR_MAX = 2.0, 1.0, 2.0   # criteria.py §5.2 (frozen; copied for margins only)


def load_json(p: Path) -> dict:
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def rotvec(R: np.ndarray) -> np.ndarray:
    """Rotation vector (rad) of a rotation matrix (axis * angle), numpy only."""
    c = np.clip((np.trace(R) - 1) / 2, -1.0, 1.0)
    a = float(np.arccos(c))
    if a < 1e-12:
        return np.zeros(3)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a > np.pi - 1e-6:                      # not reached here (rotations of a few degrees)
        raise ValueError("near-pi rotation")
    return w / (2 * np.sin(a)) * a


def quarter(face: str) -> int:
    return 2 if face.endswith("2") else (3 if face.endswith("'") else 1)


def wrap(q):
    return [float((x + np.pi) % (2 * np.pi) - np.pi) for x in q]


def posture_label(q) -> str:
    """Coarse posture label: J1..J4 wrapped and rounded to 0.5 rad (distinguishes IK/redundancy branches)."""
    if q is None:
        return ""
    return "/".join(f"{round(x * 2) / 2:+.1f}" for x in wrap(q)[:4])


def rel_rot(pose: dict, a: str, b: str, frame: str = "A"):
    """Core rotation in `frame`'s gripper frame from phase end a to phase end b: (deg, axis in that frame)."""
    if a not in pose or b not in pose:
        return None, None
    R0 = np.array(pose[a][frame]["R"])
    R1 = np.array(pose[b][frame]["R"])
    # R maps core -> gripper frame; the change expressed in the gripper frame is R1 R0^T
    v = rotvec(R1 @ R0.T)
    ang = float(np.degrees(np.linalg.norm(v)))
    ax = (v / np.linalg.norm(v)).tolist() if ang > 1e-9 else [0.0, 0.0, 0.0]
    return ang, ax


def turn_rows(set_name: str, rec: dict, plan: dict) -> list[dict]:
    ops = plan["ops"]
    turn_ops = [(i, o) for i, o in enumerate(ops) if o["op"] == "turn"]
    tl = rec.get("turn_logs") or {}
    stages = {str(s["k"]): s for s in rec.get("stages", [])}
    pose = rec.get("phase_end_core_pose") or {}
    md = {m.get("turn"): m for m in rec.get("missed_detections", []) if "turn" in m}
    rows = []
    for j, (tag, t) in enumerate(tl.items()):
        i_op, o = turn_ops[j]
        assert o["move"] == t["face"], (rec["trial_id"], tag, o["move"], t["face"])
        mv = t["move"]
        k = re.sub(r"\D", "", tag)
        side = o["side"]
        B_grasp = o["plan"]["turn_grasp"]
        qA = o["plan"].get("qA")
        if qA is None:                       # +x turn: A's posture = the preceding carry's nomA fk, if any
            prev = ops[i_op - 1]
            qA = prev["nomA"]["q"] if prev["nomA"].get("kind") == "fk" else None
        prev_ops = [ops[x]["op"] for x in range(max(0, i_op - 3), i_op)]
        st = stages.get(f"zt{k}", {})
        r_z_tp = rel_rot(pose, f"Z_t{k}", f"TP_{tag}")[0]
        r_tp_ta = rel_rot(pose, f"TP_{tag}", f"TA_{tag}")[0]
        r_ta_turn, ax = rel_rot(pose, f"TA_{tag}", f"TURN_{tag}")
        r_turn_tr = rel_rot(pose, f"TURN_{tag}", f"TR_{tag}")[0]
        rB_ta_turn, axB = rel_rot(pose, f"TA_{tag}", f"TURN_{tag}", "B")
        off = t.get("B_target_offset_mm")
        row = {
            "set": set_name, "trial": rec["trial_id"], "hold": rec["hold"], "tag": tag, "op": i_op,
            "face": t["face"], "q": quarter(t["face"]), "side": side, "A_gid": o["A_gid"], "B_grasp": B_grasp,
            "edge": f"{o['A_gid']}|{B_grasp}|{quarter(t['face'])}",
            "A_posture": posture_label(qA), "prev_ops": ">".join(prev_ops),
            "core_rot_deg": mv["core_rot_deg"], "drift_deg": mv["nontarget_drift_deg"],
            "turn_error_deg": mv["turn_error_deg"], "core_slip_mm": mv["core_slip_mm"],
            "drive_impulse_Nms": mv["drive_impulse_Nms"],
            "drive_per_quarter": mv["drive_impulse_Nms"] / {1: 1, 2: 2, 3: 1}[quarter(t["face"])],
            "ft_tau_z_max_Nm": mv.get("ft_tau_z_max_Nm"), "tool_torque_layer_Nm": mv["max_tool_torque_on_layer_Nm"],
            "max_roll_torque_Nm": mv["max_roll_torque_Nm"], "j7_budget_Nm": mv["j7_budget_used_Nm"],
            "pen_pad_mm": mv["pen_pad_mm"], "pen_cubie_mm": mv["pen_cubie_mm"], "grasp_err_mm": mv["grasp_err_mm"],
            "armB_track_err_mm": mv["armB_track_err_mm"], "rollback_rot_deg": mv["rollback_rot_deg"],
            "R2_roll_apB_max_mm": (t.get("R2") or {}).get("roll_apB_max_mm"),
            "B_target_offset_mm": float(np.linalg.norm(off)) if off else None,
            "pre_residual_deg": st.get("residual_max_deg"),
            "pre_core_in_A_minus_nom_mm": st.get("core_in_holder_minus_nominal_mm"),
            "rotA_Zt_TP": r_z_tp, "rotA_TP_TA": r_tp_ta, "rotA_TA_TURN": r_ta_turn, "rotA_TURN_TR": r_turn_tr,
            "axisA_TA_TURN": [round(x, 3) for x in ax] if ax else None,
            "rotB_TA_TURN": rB_ta_turn,
            "ok_oracle": mv.get("ok_oracle"), "ok_all": mv.get("ok_all"),
            "missed": md.get(tag, {}).get("failed"),
            "margin_core_rot_frac": 1 - mv["core_rot_deg"] / CORE_ROT_MAX,
            "margin_drift_frac": 1 - mv["nontarget_drift_deg"] / DRIFT_MAX,
        }
        rows.append(row)
    return rows


def handoff_rows(set_name: str, rec: dict, plan: dict) -> list[dict]:
    ops = plan["ops"]
    ho_ops = [(i, o) for i, o in enumerate(ops) if o["op"] in ("b_receive", "a_receive")]
    hl = rec.get("handoff_logs") or {}
    dec = rec.get("online_decisions") or []
    rows = []
    for kk, (i_op, o) in enumerate(ho_ops, start=1):
        if str(kk) not in hl:
            continue
        h = hl[str(kk)]
        recv = "B" if o["op"] == "b_receive" else "A"
        close = "H2" if recv == "B" else "R2"
        ds = [x for x in dec if x["phase"] in (f"{close}_{kk}", f"{close}_{kk}#2")]
        a2 = [x for x in ds if x["rule"] in ("A2", "I1")]
        prev = ops[i_op - 1]["op"] if i_op > 0 else None
        prev_turn = None
        for x in range(i_op - 1, -1, -1):
            if ops[x]["op"] == "turn":
                prev_turn = (x, ops[x]["move"])
                break
        for x in a2:
            lo, hi = x["band"]
            ap = x["aperture_end_mm"]
            rows.append({
                "set": set_name, "trial": rec["trial_id"], "hold": rec["hold"], "k": kk, "op": i_op, "recv": recv,
                "phase": x["phase"], "rule": x["rule"], "A_gid": o.get("A_gid"), "B_gid": o.get("B_gid"),
                "pad_axis": o.get("pad_axis"), "prev_op": prev,
                "ops_since_turn": (i_op - prev_turn[0]) if prev_turn else None,
                "prev_turn": prev_turn[1] if prev_turn else None,
                "aperture_end_mm": ap, "band_lo": lo, "band_hi": hi, "margin_hi_mm": hi - ap, "margin_lo_mm": ap - lo,
                "witness_N": x.get("witness_max_dF_N"), "ok": x["ok"],
                "B_target_offset_mm": float(np.linalg.norm(h["B_target_offset_mm"])) if h.get(
                    "B_target_offset_mm") else None,
            })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", "--pr2", dest="results", default=str(CFG.results))
    ap.add_argument("--d10", default=str(CFG.d10))
    a = ap.parse_args()
    if Path(a.results) != CFG.results:        # a folder given here is guarded like D58_RESULTS (refuses, exit 2)
        pilot_cfg.resolve(dict(os.environ, D58_RESULTS=a.results))
    OUT.mkdir(parents=True, exist_ok=True)
    turns, hos, summ = [], [], []
    for set_name, d, trials in ((CFG.label, Path(a.results), CFG.trials), ("D10", Path(a.d10), CFG.d10_trials)):
        for tid in trials:
            rec = load_json(d / f"{tid}.json")
            plan_path = Path(rec["plan"])
            plan = load_json(plan_path)
            assert plan["meta"]["moves"] == rec["moves"], tid
            turns += turn_rows(set_name, rec, plan)
            hos += handoff_rows(set_name, rec, plan)
            summ.append({"set": set_name, "trial": tid, "hold": rec["hold"], "moves": rec["moves"],
                         "ops_completed": rec["ops_completed"], "n_ops": len(rec["ops"]),
                         "handoffs_completed": rec["handoffs_completed"], "retries": rec["retries"],
                         "safe_stop": rec["safe_stop"], "missed_detections": rec["missed_detections"],
                         "residual_end_max_deg": rec.get("residual_end_max_deg"),
                         "peak_rss_mb": rec.get("peak_rss_mb"), "sim_time_s": rec.get("sim_time_s"),
                         "manifest_commit": rec.get("manifest_commit"), "plan": str(plan_path)})
    for name, rows in (("turns", turns), ("handoff_decisions", hos)):
        with open(OUT / f"{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            for r in rows:
                w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    with open(OUT / "trials.json", "w") as f:
        json.dump(summ, f, indent=1)
    print(f"{len(turns)} turns, {len(hos)} handoff decisions, {len(summ)} trials -> {OUT}")


if __name__ == "__main__":
    main()
