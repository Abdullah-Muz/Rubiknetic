"""D59 W-12: record of one closed-loop tour (DEVELOPMENT; UNSCORED; revision 5, 2026-12-24). PROPOSAL for the executor of W-6.

The record has two parts that never mix. No field of the runtime part takes free text: every word comes from a closed list.

runtime   what the camera software, monitor, solver and planner had and decided
  inputs      names of the inputs they were given; only ``ALLOWED_INPUTS``
  calibration SHA-256 of the calibration file that the runtime loaded for this tour; null for made-up tours without one
  readings    one logged reading (``reading_log``) per check point; reading k has the id "r<k>"
  points      one entry per check point, in order:
                k          0, 1, 2, ...
                sim_time   the runtime's clock at this check, in seconds of the tour; must be the time of the saved frames
                kind       start / unchanged (after a handoff or a reorientation) / pre_turn / post_turn / final, or
                           extra (a point used only to settle a slip flag; only directly after the point with the flag)
                step       index of the plan step the point belongs to; null for start, final and extra
                expected   54 letters: the start reading with the planned turns so far; null while no state was read
                evidence   D54's class of this check: CONFIRM / CONTRADICT / SUSPECT / ABSTAIN
                slip       OK / SLIP / UNKNOWN, null if not asked. ``whole_mm``, ``whole_deg``: the whole change since the reference, usual slide included. ``slip_mm``, ``slip_deg``: the measured change of the cube pose in the
                           holding gripper since the first check of this grasp; null without a measurement
                decision   CONTINUE / RECHECK / SAFE_STOP of the CAMERA monitor. After a stop by the robot signals the monitor is
                           evaluated once more, at the next needed point, on the images of the stopped scene (plan section 4.2)
                state      KNOWN / UNKNOWN, at SAFE_STOP only
                named      a code of ``NAMES`` if the monitor names the fault, else null
  plan        the planning result of W-11 (``camera_planner``), or null if none was asked for
  commanded   turns commanded from the plan, in order
  robot_stop  null, or {before_point, reason}: stop by the G4 robot signals; ``reason`` from ``ROBOT_STOPS``
  end         {how: PLAN_END / SAFE_STOP, channel: camera / robot / null, final_label: CONFIRMED / UNCONFIRMED / UNKNOWN}

frames    written by the runner: file, SHA-256 and size of the frames that the simulation side saved for this tour (``frame_store``)

robot     written by the runner (v6): null for made-up tours without a robot, otherwise {files: {name: SHA-256}} of what the robot's program left in ``<run>_tours/<tid>`` (``robot_tour.py``)
kept      written by the runner (v6): null, or what a tour that broke had done so far: {folder in ``<run>_kept``, files: {name: SHA-256}, not_saved: {name: reason}}. Only in a VOID record

audit     simulator truth, written by the part that nothing at runtime can read
  hidden         the hidden turns as executed
  states         54 letters per check point (after a partial turn: the nearest full state)
  layer_off_deg  per check point: the largest angle between a layer and its nearest quarter-turn position
  injection      null, or {fault, before_point, measures}; before_point = first check point after it (0 for a set-up fault such as CF6)
  final_solved, g4_clean_ok

``required_points`` gives the check points that a plan needs. They are D54's O-points: start, after each handoff and reorientation, before and
after each turn, final.
"""
from __future__ import annotations

import expected_slide as X
import reading_log as RL

RECORD_SCHEMA = "d59-g5-loop-record-v6"          # v6: the robot's own record and what a broken tour leaves (D63, 2027-01-01)
RUNTIME = ("inputs", "calibration", "readings", "points", "plan", "commanded", "robot_stop", "end")
AUDIT = ("hidden", "states", "layer_off_deg", "injection", "final_solved", "g4_clean_ok")
POINT = ("k", "sim_time", "kind", "step", "expected", "evidence", "slip", "slip_mm", "slip_deg", "whole_mm", "whole_deg", "decision", "state", "named")
KINDS = ("start", "unchanged", "pre_turn", "post_turn", "final", "extra")
CONFIRM, CONTRADICT, SUSPECT, ABSTAIN = "CONFIRM", "CONTRADICT", "SUSPECT", "ABSTAIN"
CONTINUE, RECHECK, SAFE_STOP = "CONTINUE", "RECHECK", "SAFE_STOP"
NAMES = {"missed_turn": "CF1", "over_rotation": "CF2", "partial_turn": "CF3", "slip": "CF4", "wrong_layer": "CF5",
         "pose_mismatch": "CF6", "camera_fault": "CF7", "drop": "CF8", "other_state": None}
ALLOWED_INPUTS = ("camera_images", "exposure_factor", "pixel_format", "s1_calibration", "joint_encoders", "gripper_apertures",
                  "wrist_force_torque", "robot_kinematics", "cube_design_constants", "own_plan", "own_readings")
#: PROPOSAL; the executor maps the texts of G4's ``safe_stop.reason`` to these codes
ROBOT_STOPS = ("drop", "handoff_failed", "carry_loss", "start_discontinuity", "jam", "force_limit", "other")
FAULT_MEASURES = {"CF1": (), "CF2": (), "CF3": (), "CF4": ("slip_mm", "slip_deg"), "CF5": (), "CF6": ("setup_rotation_deg",),
                  "CF7": ("cameras", "way", "moved_deg"), "CF8": ("fall_mm", "arms_holding")}
FLAG_MM, FLAG_DEG = 1.5, 3.0                      # plan section 2.4
ALLOWED_MM, ALLOWED_DEG = 1.0, 2.0                # plan section 2.4: an allowed slip
HARM_MM, HARM_DEG = 2.0, 4.0                      # plan section 2.4: a slip from here on is harmful
TURN_S = 1.0                                      # FACT, D18 two_arm.move: a quarter turn alone takes 1 s, so the checks before and after a turn lie further apart


def required_points(steps: list[dict] | None) -> list[tuple[str, int | None]]:
    """[(kind, plan step)] of a complete tour; only the start if there is no plan."""
    if steps is None:
        return [("start", None)]
    out = [("start", None)]
    for i, s in enumerate(steps):
        out += [("pre_turn", i), ("post_turn", i)] if s["kind"] == "turn" else [("unchanged", i)]
    return out + [("final", None)]


def grasps(rt: dict) -> list[tuple[int, str]]:
    """(number of the grasp, holding arm) per check point, from the plan's handoffs. Slip is compared inside a grasp. With the fallback (``expected_slide.NEW_REFERENCE_AFTER_CARRY``, off) a carry
    begins a new number as well."""
    steps = ((rt["plan"] or {}).get("plan") or {}).get("steps") or []
    out, g, arm = [], 0, "A"
    for p in rt["points"]:
        i = p["step"]
        if p["kind"] == "unchanged" and i is not None and 0 <= i < len(steps) and (steps[i]["kind"] == "handoff" or (X.NEW_REFERENCE_AFTER_CARRY and steps[i]["kind"] == "reorient")):
            g, arm = g + 1, steps[i]["edge"][3] if steps[i]["kind"] == "handoff" else arm
        out.append((g, arm))
    return out


def slip_needed(rt: dict) -> list[bool]:
    """Plan section 2.4: slip is measured at every check point of a grasp of arm A except the first, which gives the reference."""
    w = grasps(rt)
    return [arm == "A" and k > 0 and w[k - 1][0] == g for k, (g, arm) in enumerate(w)]


def _is_state(s) -> bool:
    return isinstance(s, str) and len(s) == 54 and set(s) <= set("URFDLB")


def _number(x) -> bool:
    return type(x) in (int, float) and x == x and abs(x) < 1e6


def _measures_ok(i: dict) -> bool:
    m = i["measures"]
    if set(m) - set(FAULT_MEASURES.get(i["fault"], ())):
        return False
    return all((isinstance(v, list) and all(c in RL.CAMERAS for c in v)) if k == "cameras" else
               v in ("dead", "frozen", "moved") if k == "way" else _number(v) for k, v in m.items())


def _plan_ok(p) -> bool:
    """Shape only; the verdict compares every byte with a new planning run."""
    if p is None:
        return True
    q = p.get("plan") if isinstance(p, dict) else 0
    return isinstance(p, dict) and "read_state" in p and "action" in p and (q is None or (
        isinstance(q, dict) and isinstance(q.get("steps"), list) and isinstance(q.get("turns"), list)
        and all(isinstance(s, dict) and s.get("kind") in ("turn", "handoff", "reorient") for s in q["steps"])))


def _point_problems(k: int, p) -> list[str]:
    if not isinstance(p, dict) or set(p) != set(POINT) or p["k"] != k or p["kind"] not in KINDS or (p["kind"] == "start") != (k == 0):
        return [f"point {k}: wrong fields, number or kind"]
    out = [] if _number(p["sim_time"]) and p["sim_time"] >= 0 else [f"point {k}: time"]
    if p["step"] is not None and type(p["step"]) is not int:
        out.append(f"point {k}: step")
    if p["evidence"] not in (CONFIRM, CONTRADICT, SUSPECT, ABSTAIN):
        out.append(f"point {k}: evidence class")
    if p["decision"] not in (CONTINUE, RECHECK, SAFE_STOP) or p["slip"] not in ("OK", "SLIP", "UNKNOWN", None):
        out.append(f"point {k}: decision or slip value")
    pairs = [(p["slip_mm"], p["slip_deg"]), (p["whole_mm"], p["whole_deg"])]
    if any(x is not None and not (_number(x) and x >= 0) for q in pairs for x in q) or any((a is None) != (b is None) for a, b in pairs):
        out.append(f"point {k}: slip numbers")
    else:
        far = X.over_the_line(None if pairs[1][0] is None else pairs[1])            # over the upper line it is a slip, also without an answer of the table
        want = "SLIP" if far or (pairs[0][0] is not None and (pairs[0][0] > FLAG_MM or pairs[0][1] > FLAG_DEG)) else "OK" if pairs[0][0] is not None else "UNKNOWN"
        if p["slip"] != want and not (p["slip"] is None and want == "UNKNOWN"):
            out.append(f"point {k}: the slip verdict does not fit the measured numbers")
    if p["state"] not in ("KNOWN", "UNKNOWN", None) or (p["decision"] == SAFE_STOP) != (p["state"] is not None):
        out.append(f"point {k}: a stop, and only a stop, has a state label")
    if p["named"] is not None and (p["named"] not in NAMES or p["decision"] != SAFE_STOP):
        out.append(f"point {k}: named fault")
    if p["expected"] is not None and not _is_state(p["expected"]):
        out.append(f"point {k}: expected state")
    return out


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
    c = r["calibration"]
    if c is not None and not (isinstance(c, str) and len(c) == 64 and not set(c) - set("0123456789abcdef")):
        out.append("calibration")
    pts, rd = r["points"], r["readings"]
    if not all(isinstance(x, list) for x in (pts, rd, a["states"], a["layer_off_deg"])) or not pts or \
            len({len(pts), len(rd), len(a["states"]), len(a["layer_off_deg"])}) != 1:
        return out + ["points, readings, audited states and layer angles must have the same length, at least 1"]
    for k, p in enumerate(pts):
        out += _point_problems(k, p)
        try:
            RL.check(rd[k])
            if rd[k]["id"] != f"r{k}":
                out.append(f"reading {k}: its id is not its number")
        except RL.ReadingError as e:
            out.append(f"reading {k}: {e}")
    if not all(_is_state(s) for s in a["states"]) or not all(_number(x) and 0 <= x <= 45 for x in a["layer_off_deg"]):
        out.append("audited states or layer angles")
    s = r["robot_stop"]
    if s is not None and (not isinstance(s, dict) or set(s) != {"before_point", "reason"} or type(s["before_point"]) is not int
                          or s["reason"] not in ROBOT_STOPS):
        out.append("robot_stop")
    e = r["end"]
    if not isinstance(e, dict) or set(e) != {"how", "channel", "final_label"} or e["how"] not in ("PLAN_END", "SAFE_STOP") \
            or e["final_label"] not in ("CONFIRMED", "UNCONFIRMED", "UNKNOWN") or e["channel"] not in ("camera", "robot", None) \
            or (e["how"] == "SAFE_STOP") != (e["channel"] is not None):
        out.append("end")
    if not isinstance(r["commanded"], list) or not all(isinstance(m, str) and len(m) in (1, 2) and m[0] in "URFDLB" and m[1:] in ("", "2", "'")
                                                       for m in r["commanded"]) or not _plan_ok(r["plan"]):
        out.append("commanded or plan")
    i = a["injection"]
    if i is not None and (not isinstance(i, dict) or set(i) != {"fault", "before_point", "measures"} or type(i["before_point"]) is not int
                          or i["fault"] not in FAULT_MEASURES or not isinstance(i["measures"], dict) or not _measures_ok(i)):
        out.append("injection")
    elif i is not None and not 0 <= i["before_point"] < len(pts):
        out.append("no check point after the injection: the monitor must also be evaluated on the stopped scene")
    if not isinstance(a["hidden"], list) or not isinstance(a["final_solved"], bool) or not isinstance(a["g4_clean_ok"], bool):
        out.append("audit values")
    return out
