"""D59 W-12: record of one closed-loop tour (DEVELOPMENT; UNSCORED; 2026-12-22). PROPOSAL for the executor of W-6.

The record has two parts that never mix:

runtime   what the camera software, monitor, solver and planner had and decided
  inputs      names of the inputs they were given; only ``ALLOWED_INPUTS``
  readings    one logged reading (``reading_log``) per check point, in order
  points      one entry per check point:
                k          0, 1, 2, ... ; reading k belongs to point k
                kind       start / pre_turn / post_turn / final
                turn       index of the planned turn (pre_turn, post_turn), else null
                expected   54 letters: the start reading with the planned turns so far; null while no state was read
                slip       OK / SLIP / UNKNOWN, null if not asked
                decision   CONTINUE / RECHECK / SAFE_STOP of the CAMERA monitor. After a stop by the robot signals the monitor is
                           still evaluated on the images of the stopped scene (plan section 4.2)
                state      KNOWN / UNKNOWN, at SAFE_STOP only
                named      a code of ``NAMES`` if the monitor names the fault, else null
  plan        the planning result of W-11 (``camera_planner``), or null if none was asked for
  commanded   turns commanded from the plan, in order
  robot_stop  null, or {before_point, reason}: stop by the G4 robot signals
  end         {how: PLAN_END / SAFE_STOP, channel: camera / robot / null, final_label: CONFIRMED / UNCONFIRMED / UNKNOWN}

audit     simulator truth, written by the part that nothing at runtime can read
  hidden      the hidden turns as executed
  states      54 letters per check point (after a partial turn: the nearest full state)
  injection   null, or {fault, before_point, measures}; before_point = first check point after it (0 for a set-up fault such as CF6)
  final_solved, g4_clean_ok
"""
from __future__ import annotations

import reading_log as RL

RECORD_SCHEMA = "d59-g5-loop-record-v1"
RUNTIME = ("inputs", "readings", "points", "plan", "commanded", "robot_stop", "end")
AUDIT = ("hidden", "states", "injection", "final_solved", "g4_clean_ok")
POINT = ("k", "kind", "turn", "expected", "slip", "decision", "state", "named")
KINDS = ("start", "pre_turn", "post_turn", "final")
CONTINUE, RECHECK, SAFE_STOP = "CONTINUE", "RECHECK", "SAFE_STOP"
NAMES = {"missed_turn": "CF1", "over_rotation": "CF2", "partial_turn": "CF3", "slip": "CF4", "wrong_layer": "CF5",
         "pose_mismatch": "CF6", "camera_fault": "CF7", "drop": "CF8", "other_state": None}
ALLOWED_INPUTS = ("camera_images", "exposure_factor", "pixel_format", "s1_calibration", "joint_encoders", "gripper_apertures",
                  "wrist_force_torque", "robot_kinematics", "cube_design_constants", "own_plan", "own_readings")
MEASURES = {"CF3": ("layer_off_deg",), "CF4": ("slip_mm", "slip_deg")}


def _is_state(s) -> bool:
    return isinstance(s, str) and len(s) == 54 and set(s) <= set("URFDLB")


def problems(body) -> list[str]:
    """Format problems of the two parts. An executor body with any of them becomes a void record."""
    if not isinstance(body, dict) or set(body) != {"runtime", "audit"}:
        return ["a tour body has exactly the parts runtime and audit"]
    r, a = body["runtime"], body["audit"]
    if not isinstance(r, dict) or set(r) != set(RUNTIME) or not isinstance(a, dict) or set(a) != set(AUDIT):
        return ["runtime or audit part has missing or extra fields"]
    out = []
    if not isinstance(r["inputs"], list) or [x for x in r["inputs"] if x not in ALLOWED_INPUTS]:
        out.append("runtime inputs outside the allowed list")
    pts, rd = r["points"], r["readings"]
    if not isinstance(pts, list) or not pts or not isinstance(rd, list) or len(rd) != len(pts) or len(a["states"] or []) != len(pts):
        return out + ["points, readings and audited states must have the same length, at least 1"]
    for k, p in enumerate(pts):
        if not isinstance(p, dict) or set(p) != set(POINT) or p["k"] != k or p["kind"] not in KINDS or (p["kind"] == "start") != (k == 0):
            out.append(f"point {k}: wrong fields, number or kind")
            continue
        if p["decision"] not in (CONTINUE, RECHECK, SAFE_STOP) or p["slip"] not in ("OK", "SLIP", "UNKNOWN", None):
            out.append(f"point {k}: decision or slip value")
        if (p["decision"] == SAFE_STOP) != (p["state"] in ("KNOWN", "UNKNOWN")) or (p["state"] is None) != (p["decision"] != SAFE_STOP):
            out.append(f"point {k}: a stop, and only a stop, has a state label")
        if p["named"] is not None and (p["named"] not in NAMES or p["decision"] != SAFE_STOP):
            out.append(f"point {k}: named fault")
        if p["expected"] is not None and not _is_state(p["expected"]):
            out.append(f"point {k}: expected state")
        try:
            RL.check(rd[k])
        except RL.ReadingError as e:
            out.append(f"reading {k}: {e}")
    if not all(_is_state(s) for s in a["states"]):
        out.append("audited states")
    if r["robot_stop"] is not None and (not isinstance(r["robot_stop"], dict) or set(r["robot_stop"]) != {"before_point", "reason"}
                                        or not isinstance(r["robot_stop"]["before_point"], int)):
        out.append("robot_stop")
    e = r["end"]
    if not isinstance(e, dict) or set(e) != {"how", "channel", "final_label"} or e["how"] not in ("PLAN_END", "SAFE_STOP") \
            or e["final_label"] not in ("CONFIRMED", "UNCONFIRMED", "UNKNOWN") or (e["how"] == "SAFE_STOP") != (e["channel"] in ("camera", "robot")):
        out.append("end")
    if not isinstance(r["commanded"], list) or not (r["plan"] is None or isinstance(r["plan"], dict)):
        out.append("commanded or plan")
    i = a["injection"]
    if i is not None and (not isinstance(i, dict) or set(i) != {"fault", "before_point", "measures"} or not isinstance(i["before_point"], int)
                          or not isinstance(i["measures"], dict)):
        out.append("injection")
    elif i is not None and not 0 <= i["before_point"] < len(pts):
        out.append("no check point after the injection: the monitor must also be evaluated on the stopped scene")
    if not isinstance(a["hidden"], list) or not isinstance(a["final_solved"], bool) or not isinstance(a["g4_clean_ok"], bool):
        out.append("audit values")
    return out
