"""G4 per-handoff cube pose change relative to the receiver, and holding-segment totals (P-183 D8; DRAFT, NOT IN FORCE).

Offline, records only: no simulation, no MuJoCo. Written from the text of HD (experiments/PHASE_4_G4_HANDOFF_DESIGN.md)
and the draft (experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md §5.3, §7.5, §11 item 5) and the RECORD FORMAT, not from
the executor's logic. It imports nothing from the executor (seq_tour, handoff, signals, two_arm, tour, or anything
importing them); tests/test_g4_handoff_pose.py checks that in a subprocess.

Definition (HD):
  HD §6.4 metrics (line 380): "core and clamped-cubie pose change relative to the receiver from both-closed to the end".
  HD §6.4 pass signal 1 (line 400): "cube pose change relative to the receiver <= 1 mm and <= 2° per handoff (G2
  per-move limits)". HD §2.2 H4 row (line 128): "cube pose relative to the receiver <= 1 mm / 2°".
  Implemented as: the pose of the core body in the RECEIVER's gripper-base frame (A: xarm_gripper_base_link,
  B: B_xarm_gripper_base_link) at the end of the receiver's close (H2_k, B receives; R2_k, A receives; for a retried
  close the last attempt, e.g. H2_k#2) and at the end of the handoff's settle (H6_k / R6_k).
    translation_mm = |p1 - p0|,  rotation_deg = angle of R1 R0^T.
  This is the instant pair of the D26 precedent (handoff.py cube_rel_B_H2_to_H6 / cube_rel_A_R2_to_R6, analyze_tour.py).
  HD also names the clamped cubies; no record holds their pose, so only the core is computed (as D26 did).
  Judgement per handoff: FAIL if any available component exceeds its limit; PASS only if BOTH components are available
  and within (<=) their limits; otherwise NOT_CHECKABLE. Missing data is never a pass.

What the records hold (FACT, from the trace-writing code D26_handoff_pilot/handoff.py Handoff.step, used by tour.py and
D28 seq_tour.py): trace_*.npz "tr" has 28 columns sampled every 10 physics steps (5 ms):
  0 t | 1 phase index into "phases" | 2 supporting grippers | 3-6 fingertip-cubie normal forces (A1 A2 B1 B2)
  7-9 core position in A's gripper-base frame (mm) | 10-12 core position in B's gripper-base frame (mm)
  13 core world z (mm) | 14-16 B's wrist F/T force, world | 17 A gripper angle | 18 B gripper angle
  19-21 A gripper-base world position (mm) | 22-24 B gripper-base world position (mm) | 25-27 core world position (mm)
No orientation of the core or of either gripper is in the trace (handoff.py rel() computes R_g^T R_core but the trace
keeps only the position). signals_*.npz hold robot-side signals (F/T, apertures, tracking) only. So from the trace alone:
  translation: computable from columns 7-12 at the last trace sample of each phase (<= 5 ms before the phase end);
  rotation:    NOT computable  ->  a record without POSE_FIELD has every handoff NOT_CHECKABLE unless its translation
               already fails.
Rotation comes from the record field POSE_FIELD (P-185 audit field, seq_tour `ecdc647`, merged in `de6b231`; records
written before it lack it), read when present; translation then comes from the same field (the phase end itself):
  rec["phase_end_core_pose"][<phase name as in the trace's phase list, incl. "#n" retry suffix>] =
      {"t": <sim time, s>, "A": {"p_mm": [3], "R": [[3], [3], [3]]}, "B": {"p_mm": [3], "R": [[3], [3], [3]]}}
  with p_mm = R_g^T (x_core - x_g) * 1e3 and R = R_g^T R_core (g = that arm's gripper-base body), taken right after the
  last physics step of every phase (as handoff.py mark()), floats unrounded.

Segment totals (reported only, D8): net change of the core position in the HOLDER's frame over each holding segment:
from the first trace sample (initial holder A) or from the end of the close at which the holder received, to the last
trace sample before the holder's own release phase starts (H4_k: A releases; R4_k: B releases), or to the record end.
(`PROPOSAL`: G2's trial totals were relative to arm A over the whole trial; draft §5.4 reports them per holding segment.)

Handoff selection (records with an `ops` list): exactly the handoffs criteria.py judges for D8
(criteria.handoffs_judged_for_pose; own implementation here, tests/test_g4_handoff_pose.py asserts identical selection
and values). A handoff is completed if its op index < ops_completed (every op if ops_completed is not an integer).
  no fault (fault is None): every completed handoff.
  TF1: every completed handoff, the faulted handoff included: judged on its last close attempt (H2_k#n), so the failed
       attempt is outside the window (P-187 N-R3-1 b, extending P-186 (4)). Segments: all.
  TF2-TF5 (P-188 D-2 a): the completed handoffs whose op index is below fault.op (the tour stops at the fault op);
       segments ending in them only (the next one runs into the fault op).
  any other fault (unknown id, TF2-TF5 without an integer op): no handoff.
  A selected handoff absent from the trace is listed as NOT_CHECKABLE (never skipped).
D26 records without an `ops` list (outside criteria.py's domain): every handoff found in the trace when the record has
no fault; none for a D26 single-handoff fault record (the fault acts in the handoff itself).

Files: a record <name>.json with its trace either in the scored runner's naming (E9_scored_g4/run.py: <tid>.json,
<tid>.trace.npz) or in seq_tour's / D26's CLI naming (tour_<tag>.json / handoff_<tag>.json, trace_<tag>.npz); the
runner's name is used when that file exists.

Usage:  python handoff_pose.py [record.json | dir ...] [--json OUT]
        (no paths: the default set of committed records, DEFAULT_SETS; arrays are loaded one file at a time)
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

# ---- own copies of the limits (HD §6.4 pass signal 1, §2.2 H4; draft §5.3; G2 per-move limits) -----------------------
LIMIT_TRANSLATION_MM = 1.0
LIMIT_ROTATION_DEG = 2.0

PASS, FAIL, NOT_CHECKABLE = "PASS", "FAIL", "NOT_CHECKABLE"

# ---- record format (trace columns written by D26 handoff.py Handoff.step) ---------------------------------------------
TRACE_NCOLS = 28
COL_T, COL_PHASE = 0, 1
COLS_CORE_IN = {"A": slice(7, 10), "B": slice(10, 13)}
POSE_FIELD = "phase_end_core_pose"
HANDOFF_OPS = ("b_receive", "a_receive")
OP_RECEIVER = {"b_receive": "B", "a_receive": "A"}
FAULT_ALL_COMPLETED = ("TF1",)                       # P-187 N-R3-1 b: every completed handoff, the faulted one included
FAULT_BEFORE_OP = ("TF2", "TF3", "TF4", "TF5")       # P-188 D-2 a: the completed handoffs before the fault op

EXECUTOR_MODULES = ("seq_tour", "handoff", "signals", "two_arm", "tour", "transit", "fresh_run", "trials", "mujoco",
                    "turn_plan", "tour_plan", "compile", "planner", "scored", "run_arm")

REPO = Path(__file__).resolve().parents[2]
DEFAULT_SETS = (                       # (directory relative to the repo, record glob)
    ("experiments/D28_g4_planner/seq_dev/c3", "tour_*.json"),
    ("experiments/D28_g4_planner/seq_dev/regress", "tour_*.json"),
    ("experiments/D28_g4_planner/seq_dev/s4_regress", "tour_*.json"),
    ("experiments/D28_g4_planner/seq_dev/p184/regress", "tour_*.json"),
    ("experiments/D28_g4_planner/seq_dev/faults", "tour_*.json"),
    ("experiments/D28_g4_planner/seq_dev/faultpilot", "tour_*.json"),
    ("experiments/D28_g4_planner/seq_dev/p184/faults", "tour_*.json"),
    ("experiments/D28_g4_planner/seq_dev/p184_v1", "tour_*.json"),
    ("experiments/D26_handoff_pilot/pilot_tour", "tour_*.json"),
    ("experiments/D26_handoff_pilot/turn_pilot", "tour_*.json"),
    ("experiments/D26_handoff_pilot/pilot_runs", "handoff_*.json"),
    ("experiments/D26_handoff_pilot/pilot_next", "handoff_*.json"),
)

_PHASE_RE = re.compile(r"^(H|R)([1-6])(?:_(\d+))?(?:#(\d+))?$")


# ---------------------------------------------------------------------------------------------------------------------
# geometry and judgement
# ---------------------------------------------------------------------------------------------------------------------
def _finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _as_rot(R) -> np.ndarray:
    R = np.asarray(R, dtype=float)
    if R.shape != (3, 3) or not np.all(np.isfinite(R)):
        raise ValueError("rotation is not a finite 3x3 matrix")
    if np.max(np.abs(R @ R.T - np.eye(3))) > 1e-6 or np.linalg.det(R) <= 0:
        raise ValueError("rotation matrix is not orthonormal with det +1")
    return R


def _as_vec3(p) -> np.ndarray:
    p = np.asarray(p, dtype=float)
    if p.shape != (3,) or not np.all(np.isfinite(p)):
        raise ValueError("position is not a finite 3-vector")
    return p


def rotation_angle_deg(R0, R1) -> float:
    """Angle (deg) of the relative rotation R1 R0^T (= angle of R0^T R1), atan2 form, accurate at small angles."""
    D = _as_rot(R1) @ _as_rot(R0).T
    s = 0.5 * math.sqrt((D[2, 1] - D[1, 2]) ** 2 + (D[0, 2] - D[2, 0]) ** 2 + (D[1, 0] - D[0, 1]) ** 2)
    c = 0.5 * (float(np.trace(D)) - 1.0)
    return math.degrees(math.atan2(s, c))


def translation_mm(p0_mm, p1_mm) -> float:
    return float(np.linalg.norm(_as_vec3(p1_mm) - _as_vec3(p0_mm)))


def pose_change(p0_mm, R0, p1_mm, R1) -> dict:
    """Pose change of a body expressed in one frame between two instants (positions in mm)."""
    return {"translation_mm": translation_mm(p0_mm, p1_mm), "rotation_deg": rotation_angle_deg(R0, R1),
            "delta_mm": (_as_vec3(p1_mm) - _as_vec3(p0_mm)).tolist()}


def judge(translation, rotation) -> dict:
    """FAIL if an available component exceeds its limit; PASS only if both are available and within; else
    NOT_CHECKABLE. Limits are inclusive (<= 1.0 mm, <= 2.0 deg)."""
    reasons, missing = [], []
    for name, v, lim, unit in (("translation", translation, LIMIT_TRANSLATION_MM, "mm"),
                               ("rotation", rotation, LIMIT_ROTATION_DEG, "deg")):
        if not _finite(v) or v < 0:
            missing.append(f"{name} not available")
        elif v > lim:
            reasons.append(f"{name} {v:.6g} {unit} > {lim} {unit}")
    if reasons:
        return {"status": FAIL, "reasons": reasons + missing}
    if missing:
        return {"status": NOT_CHECKABLE, "reasons": missing}
    return {"status": PASS, "reasons": []}


# ---------------------------------------------------------------------------------------------------------------------
# trace parsing
# ---------------------------------------------------------------------------------------------------------------------
def phase_runs(tr: np.ndarray, names: list[str]) -> list[tuple[str, int, int]]:
    """Contiguous runs of the phase column: (phase name, first row, last row), in time order."""
    if tr.ndim != 2 or tr.shape[1] != TRACE_NCOLS or len(tr) == 0:
        raise ValueError(f"trace shape {tr.shape} is not (n, {TRACE_NCOLS})")
    ph = tr[:, COL_PHASE]
    if not np.all(ph == np.round(ph)) or ph.min() < 0 or ph.max() >= len(names):
        raise ValueError("phase column is not a valid index into the phase list")
    ph = ph.astype(int)
    if np.any(np.diff(tr[:, COL_T]) <= 0):
        raise ValueError("trace time is not strictly increasing")
    cut = np.flatnonzero(np.diff(ph) != 0)
    starts = np.concatenate(([0], cut + 1))
    ends = np.concatenate((cut, [len(ph) - 1]))
    return [(names[ph[a]], int(a), int(b)) for a, b in zip(starts, ends)]


def find_handoffs(runs: list[tuple[str, int, int]]) -> list[dict]:
    """Handoffs from the phase names: H<n>_k (B receives) / R<n>_k (A receives); unsuffixed H<n> / R<n> (D26 single
    handoff records) are handoffs 1 and 2. For a retried phase ("#m") the last run in time is used."""
    hs: dict[tuple[str, int], dict] = {}
    for name, a, b in runs:
        m = _PHASE_RE.match(name)
        if not m:
            continue
        kind, n = m.group(1), int(m.group(2))
        k = int(m.group(3)) if m.group(3) is not None else (1 if kind == "H" else 2)
        h = hs.setdefault((kind, k), {"k": k, "receiver": "B" if kind == "H" else "A",
                                      "giver": "A" if kind == "H" else "B", "phases": {}})
        h["phases"].setdefault(n, []).append((name, a, b))
    out = []
    for h in hs.values():
        ph = h.pop("phases")
        close = ph.get(2, [None])[-1]
        settle = ph.get(6, [None])[-1]
        release = ph.get(4, [None])[0]
        dwell_after = close is not None and any(a > close[2] for _, a, _ in ph.get(3, []))
        h.update({"close": close, "settle": settle, "release": release, "dwell_after_close": dwell_after,
                  "n_close_attempts": len(ph.get(2, []))})
        out.append(h)
    out.sort(key=lambda h: (h["close"][1] if h["close"] else (h["release"][1] if h["release"] else 1 << 62), h["k"]))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# one record
# ---------------------------------------------------------------------------------------------------------------------
def _is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def handoff_selection(rec: dict) -> dict:
    """{"handoffs": [(k, receiver), ...] in k order, or None (= every handoff found in the trace: a D26 record without
    an ops list and without a fault), "to_record_end": whether the last holding segment runs to the record end,
    "rule": text}. See the module docstring (the same handoffs as criteria.handoffs_judged_for_pose)."""
    fault, ops = rec.get("fault"), rec.get("ops")
    if not isinstance(ops, list):                    # D26 records (no plan): outside criteria.py's domain
        if not fault:
            return {"handoffs": None, "to_record_end": True, "rule": "no fault, no ops list: every handoff in the trace"}
        return {"handoffs": [], "to_record_end": False,
                "rule": f"fault {fault!r:.80} without an ops list: the fault acts in the handoff itself; no handoff"}
    kinds = [str(o).split(":")[0] for o in ops]
    oc = rec.get("ops_completed")
    n_done = oc if _is_int(oc) else len(kinds)
    hidx = [i for i, kd in enumerate(kinds) if kd in HANDOFF_OPS]            # handoff k = position in hidx + 1
    fd = fault if isinstance(fault, dict) else {}
    fid, fop = fd.get("id"), fd.get("op")
    to_end = True
    if fault is None:
        limit, rule = n_done, "no fault: every completed handoff"
    elif fid in FAULT_ALL_COMPLETED:
        limit = n_done
        k_f = hidx.index(fop) + 1 if _is_int(fop) and fop in hidx else None
        rule = (f"fault TF1 at op {fop}: every completed handoff, the faulted handoff k={k_f} included, judged on its "
                f"last close attempt (P-187 N-R3-1 b)" if k_f is not None else
                f"fault TF1 at op {fop}: every completed handoff")
    elif fid in FAULT_BEFORE_OP and _is_int(fop):
        limit, to_end = min(n_done, fop), False
        rule = f"fault {fid} at op {fop}: the completed handoffs before the fault op (P-188 D-2 a)"
    else:
        limit, to_end = 0, False
        rule = f"fault {fault!r:.80}: no handoff (not a registered fault with an integer op index)"
    sel = [(j + 1, OP_RECEIVER[kinds[i]]) for j, i in enumerate(hidx) if i < limit]
    return {"handoffs": sel, "to_record_end": to_end, "rule": rule}


def _pose_entry(rec: dict, phase: str, arm: str):
    """(p_mm, R) from the record's phase-end pose field, or None."""
    f = rec.get(POSE_FIELD)
    if not isinstance(f, dict) or not isinstance(f.get(phase), dict) or not isinstance(f[phase].get(arm), dict):
        return None
    e = f[phase][arm]
    try:
        return _as_vec3(e.get("p_mm")), _as_rot(e.get("R"))
    except (ValueError, TypeError):
        return None


def _executor_stored(rec: dict, h: dict) -> dict | None:
    """D26 single-handoff records store the executor's own pose change (reported beside, never judged)."""
    key = "cube_rel_B_H2_to_H6" if h["receiver"] == "B" else "cube_rel_A_R2_to_R6"
    v = rec.get(key)
    if h["close"] and "_" in h["close"][0]:
        return None                                  # tour records: no stored per-handoff pose change
    if not isinstance(v, dict):
        return None
    return {"field": key, "translation_mm": v.get("slip_mm"), "rotation_deg": v.get("rot_deg")}


def analyse(rec: dict, tr: np.ndarray | None, names: list[str] | None) -> dict:
    """Per-handoff pose change (the selected handoffs, handoff_selection) and holding-segment totals for one record."""
    out = {"seed": rec.get("seed"), "hold": rec.get("hold"), "fault": rec.get("fault"), "errors": [],
           "pose_field_present": isinstance(rec.get(POSE_FIELD), dict), "handoffs": [], "segments": []}
    sel = handoff_selection(rec)
    out["clean_rule"] = sel["rule"]
    out["selected_handoffs"] = None if sel["handoffs"] is None else [k for k, _ in sel["handoffs"]]
    if tr is None or names is None:
        out["errors"].append("no trace array: per-handoff translation and segments NOT_CHECKABLE")
        out["record_status"] = NOT_CHECKABLE
        return out
    try:
        runs = phase_runs(np.asarray(tr, dtype=float), [str(x) for x in names])
    except ValueError as e:
        out["errors"].append(f"trace invalid: {e}")
        out["record_status"] = NOT_CHECKABLE
        return out
    hs = find_handoffs(runs)
    # consistency with the recorded operation list (seq_tour records)
    if isinstance(rec.get("ops"), list):
        recv_ops = [OP_RECEIVER[str(o).split(":")[0]] for o in rec["ops"] if str(o).split(":")[0] in HANDOFF_OPS]
        for h in hs:
            if h["k"] > len(recv_ops) or recv_ops[h["k"] - 1] != h["receiver"]:
                out["errors"].append(f"handoff {h['k']} (receiver {h['receiver']}) does not match the ops list")
    ks = [h["k"] for h in hs]
    if len(set(ks)) != len(ks):
        out["errors"].append(f"handoff numbers repeat across H and R phases: {ks}")
    out["n_handoffs_in_trace"] = len(hs)
    if sel["handoffs"] is None:
        chosen = [(h["k"], h["receiver"], h) for h in hs]
    else:
        by_k = {}
        for h in hs:
            by_k.setdefault(h["k"], h)
        chosen = [(k, recv, by_k.get(k)) for k, recv in sel["handoffs"]]
    picked = {k for k, _, h in chosen if h is not None}
    out["n_trace_handoffs_not_selected"] = sum(h["k"] not in picked for h in hs)
    t = tr[:, COL_T]
    for k, recv, h in chosen:
        if h is None:                                # selected but not in the trace: never skipped, never a pass
            out["handoffs"].append({"k": k, "receiver": recv, "giver": "A" if recv == "B" else "B",
                                    "close_phase": None, "settle_phase": None, "n_close_attempts": 0,
                                    "translation_mm": None, "rotation_deg": None, "delta_mm_in_receiver": None,
                                    "translation_source": None, "rotation_source": None, "status": NOT_CHECKABLE,
                                    "reasons": [f"handoff {k} selected but not found in the trace"]})
            continue
        r = {"k": h["k"], "receiver": h["receiver"], "giver": h["giver"],
             "close_phase": h["close"][0] if h["close"] else None,
             "settle_phase": h["settle"][0] if h["settle"] else None, "n_close_attempts": h["n_close_attempts"],
             "translation_mm": None, "rotation_deg": None, "delta_mm_in_receiver": None,
             "translation_source": None, "rotation_source": None}
        why = []                                     # (a receiver that disagrees with the ops list is an error above)
        if not h["close"] or not h["settle"]:
            why.append("handoff incomplete in the trace (close or settle phase missing)")
        elif not h["dwell_after_close"]:
            why.append("no both-grip dwell after the last close attempt")
        elif h["settle"][2] <= h["close"][2]:
            why.append("settle ends before the close")
        else:
            i0, i1 = h["close"][2], h["settle"][2]
            c = COLS_CORE_IN[h["receiver"]]
            p0, p1 = tr[i0, c], tr[i1, c]
            r.update({"t_close_end_s": float(t[i0]), "t_settle_end_s": float(t[i1]),
                      "translation_mm_trace": translation_mm(p0, p1)})
            e0, e1 = _pose_entry(rec, r["close_phase"], h["receiver"]), _pose_entry(rec, r["settle_phase"],
                                                                                     h["receiver"])
            if e0 is not None and e1 is not None:
                pc = pose_change(e0[0], e0[1], e1[0], e1[1])
                r.update({"translation_mm": pc["translation_mm"], "rotation_deg": pc["rotation_deg"],
                          "delta_mm_in_receiver": [round(x, 6) for x in pc["delta_mm"]],
                          "translation_source": f"{POSE_FIELD} (phase end)",
                          "rotation_source": f"{POSE_FIELD} (phase end)"})
            else:
                r.update({"translation_mm": r["translation_mm_trace"],
                          "delta_mm_in_receiver": [round(float(x), 6) for x in (p1 - p0)],
                          "translation_source": "trace cols 7-12, last sample of each phase (<= 5 ms before its end)"})
                why.append(f"rotation: no core orientation in the record ({POSE_FIELD} absent or incomplete for "
                           f"{r['close_phase']}/{r['settle_phase']}); the trace holds positions only")
        j = judge(r["translation_mm"], r["rotation_deg"])
        r["status"], r["reasons"] = j["status"], why + [x for x in j["reasons"] if x not in why]
        st = _executor_stored(rec, h)
        if st is not None:
            r["executor_stored_not_judged"] = st
        out["handoffs"].append(r)
    out["segments"] = _segments(tr, hs, None if sel["handoffs"] is None else picked, sel["to_record_end"])
    st = [h["status"] for h in out["handoffs"]]
    out["counts"] = {s: st.count(s) for s in (PASS, FAIL, NOT_CHECKABLE)}
    if out["errors"]:
        out["record_status"] = NOT_CHECKABLE if FAIL not in st else FAIL
    elif FAIL in st:
        out["record_status"] = FAIL
    elif st and all(s == PASS for s in st):
        out["record_status"] = PASS
    else:
        out["record_status"] = NOT_CHECKABLE
    return out


def _segments(tr: np.ndarray, hs: list[dict], selected: set | None, to_end: bool) -> list[dict]:
    """Holding segments (reported only): net change of the core position in the holder's frame, one ending at each
    selected handoff (selected None: every handoff in the trace); the chain stops at the first handoff that is not
    selected; the last segment runs to the record end only if to_end (not in a tour stopped at its fault op)."""
    segs, holder, start, start_label = [], (hs[0]["giver"] if hs else "A"), 0, "record start"
    t = tr[:, COL_T]

    def seg(end, end_label, k_end):
        c = COLS_CORE_IN[holder]
        d = tr[end, c] - tr[start, c]
        return {"holder": holder, "from": start_label, "to": end_label, "t_start_s": float(t[start]),
                "t_end_s": float(t[end]), "translation_mm": float(np.linalg.norm(d)),
                "delta_mm_in_holder": [round(float(x), 6) for x in d], "rotation_deg": None,
                "rotation_note": "no core orientation in the record", "ends_at_handoff": k_end}

    for h in hs:
        if h["giver"] != holder or h["release"] is None or h["close"] is None:
            return segs                      # incomplete or inconsistent chain: no further segment is reported
        if selected is not None and h["k"] not in selected:
            return segs                      # this segment runs into the fault operation (or an unselected handoff)
        end = h["release"][1] - 1
        if end > start:
            segs.append(seg(end, f"before {h['release'][0]} (holder's release)", h["k"]))
        holder, start, start_label = h["receiver"], h["close"][2], f"end of {h['close'][0]} (both closed)"
    if to_end and len(tr) - 1 > start:
        segs.append(seg(len(tr) - 1, "record end", None))
    return segs


# ---------------------------------------------------------------------------------------------------------------------
# files
# ---------------------------------------------------------------------------------------------------------------------
RUNNER_TRACE_SUFFIX = ".trace.npz"     # E9_scored_g4/run.py array_path: <tid>.<array name>.npz beside <tid>.json


def trace_path(rec_path: Path) -> Path:
    """The record's trace file: the scored runner's <tid>.trace.npz if it exists, else the CLI's trace_<tag>.npz."""
    rec_path = Path(rec_path)
    stem = rec_path.stem
    runner = rec_path.with_name(stem + RUNNER_TRACE_SUFFIX)
    if runner.exists():
        return runner
    for pre in ("tour_", "handoff_"):
        if stem.startswith(pre):
            return rec_path.with_name("trace_" + stem[len(pre):] + ".npz")
    return rec_path.with_name("trace_" + stem + ".npz")


def analyse_file(rec_path: Path) -> dict:
    rec = json.loads(Path(rec_path).read_text(encoding="utf-8"))
    tp = trace_path(Path(rec_path))
    tr = names = None
    if tp.exists():
        with np.load(tp) as z:                       # one array file at a time
            tr, names = np.array(z["tr"]), [str(x) for x in z["phases"]]
    r = analyse(rec, tr, names)
    del tr
    r["record"] = _rel(Path(rec_path))
    r["trace"] = _rel(tp) if tp.exists() else None
    r["format"] = ("seq_tour" if isinstance(rec.get("ops"), list) else
                   "d26_single_handoff" if Path(rec_path).name.startswith("handoff_") else "d26_tour")
    return r


def _rel(p: Path) -> str:
    try:
        return Path(p).resolve().relative_to(REPO).as_posix()
    except ValueError:
        return Path(p).as_posix()


def collect(paths: list[str]) -> list[Path]:
    out = []
    if not paths:
        for d, g in DEFAULT_SETS:
            out += sorted((REPO / d).glob(g))
    for p in paths:
        p = Path(p)
        if p.is_dir():
            out += sorted(set(list(p.glob("tour_*.json")) + list(p.glob("handoff_*.json"))
                              + [q for q in p.glob("*.json")                  # runner records: <tid>.json
                                 if q.with_name(q.stem + RUNNER_TRACE_SUFFIX).exists()]))
        else:
            out.append(p)
    return [p for p in out if "summary" not in p.name]


def _fingerprint(r: dict) -> dict:
    return {h["k"]: h.get("translation_mm_trace") for h in r["handoffs"]}


def mark_duplicates(results: list[dict]) -> None:
    """A record whose clean handoffs are a subset of an earlier record's (same seed and hold) with bitwise-equal
    values is a rerun of the same physics (e.g. the prefix regressions); it is listed but not counted twice."""
    for i, r in enumerate(results):
        r["duplicate_of"] = None
        fi = _fingerprint(r)
        for q in results[:i]:
            if q["duplicate_of"] is not None or (q["seed"], q["hold"]) != (r["seed"], r["hold"]):
                continue
            fq = _fingerprint(q)
            if fi and set(fi) <= set(fq) and all(fi[k] is not None and fi[k] == fq[k] for k in fi):
                r["duplicate_of"] = q["record"]
                break


def summarise(results: list[dict]) -> dict:
    groups: dict[str, dict] = {}
    for r in results:
        if r["duplicate_of"] is not None:
            continue
        for h in r["handoffs"]:
            g = groups.setdefault(f"{r['format']}|hold={r['hold']}|receiver={h['receiver']}",
                                  {"n_handoffs": 0, "max_translation_mm": None, "at": None, "max_rotation_deg": None,
                                   "max_executor_stored_rotation_deg": None, "statuses": {}})
            g["n_handoffs"] += 1
            g["statuses"][h["status"]] = g["statuses"].get(h["status"], 0) + 1
            if _finite(h["translation_mm"]) and (g["max_translation_mm"] is None
                                                  or h["translation_mm"] > g["max_translation_mm"]):
                g["max_translation_mm"], g["at"] = h["translation_mm"], f"{r['record']} k={h['k']}"
            if _finite(h["rotation_deg"]):
                g["max_rotation_deg"] = max(g["max_rotation_deg"] or 0.0, h["rotation_deg"])
            st = (h.get("executor_stored_not_judged") or {}).get("rotation_deg")
            if _finite(st):
                g["max_executor_stored_rotation_deg"] = max(g["max_executor_stored_rotation_deg"] or 0.0, st)
    segs: dict[str, dict] = {}
    for r in results:
        if r["duplicate_of"] is not None:
            continue
        for s in r["segments"]:
            g = segs.setdefault(f"{r['format']}|hold={r['hold']}|holder={s['holder']}",
                                {"n_segments": 0, "max_translation_mm": None, "at": None})
            g["n_segments"] += 1
            if g["max_translation_mm"] is None or s["translation_mm"] > g["max_translation_mm"]:
                g["max_translation_mm"], g["at"] = s["translation_mm"], f"{r['record']} {s['from']} -> {s['to']}"
    all_h = [h for r in results for h in r["handoffs"]]
    seq = [h for r in results if r["format"] == "seq_tour" for h in r["handoffs"]]
    return {
        "per_handoff_by_group_distinct_records": groups,
        "segments_by_group_distinct_records_reported_only": segs,
        "over_limit": [f"{r['record']} k={h['k']} {h['reasons']}" for r in results for h in r["handoffs"]
                       if h["status"] == FAIL],
        "n_records": len(results), "n_records_duplicate": sum(r["duplicate_of"] is not None for r in results),
        "n_clean_handoffs_all_records": len(all_h),
        "n_not_checkable": sum(h["status"] == NOT_CHECKABLE for h in all_h),
        "d8_judgeable_on_seq_tour_records": bool(seq) and all(h["status"] in (PASS, FAIL) for h in seq)
        and not any(r["errors"] for r in results if r["format"] == "seq_tour"),
    }


def module_imports(path: Path) -> set[str]:
    """Top-level module names imported by a source file (for the independence test; nothing is imported)."""
    out = set()
    for node in ast.walk(ast.parse(Path(path).read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module.split(".")[0])
    return out


def _fmt(x, nd=3):
    return "-" if not _finite(x) else f"{x:.{nd}f}"


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="*", help="record JSON files or directories (default: DEFAULT_SETS)")
    ap.add_argument("--json", help="write the full result here")
    a = ap.parse_args(argv)
    results = [analyse_file(p) for p in collect(a.paths)]
    mark_duplicates(results)
    summ = summarise(results)
    print(f"limits: {LIMIT_TRANSLATION_MM} mm / {LIMIT_ROTATION_DEG} deg per handoff (relative to the receiver)")
    print(f"{'record':62s} {'hold':8s} {'fault':5s} {'nH':>3s} {'P/F/NC':>8s} {'max mm':>7s} {'max deg':>7s} "
          f"{'seg mm':>7s}  dup")
    for r in results:
        hm = [h["translation_mm"] for h in r["handoffs"] if _finite(h["translation_mm"])]
        hr = [h["rotation_deg"] for h in r["handoffs"] if _finite(h["rotation_deg"])]
        sm = [s["translation_mm"] for s in r["segments"]]
        c = r.get("counts", {})
        f = r["fault"]["id"] if isinstance(r["fault"], dict) else (r["fault"] or "")
        print(f"{r['record'][-62:]:62s} {str(r['hold']):8s} {str(f):5s} {len(r['handoffs']):3d} "
              f"{c.get(PASS, 0)}/{c.get(FAIL, 0)}/{c.get(NOT_CHECKABLE, 0):<4d} {_fmt(max(hm) if hm else None):>7s} "
              f"{_fmt(max(hr) if hr else None):>7s} {_fmt(max(sm) if sm else None):>7s}  "
              f"{'dup' if r['duplicate_of'] else ''}{' ERR ' + '; '.join(r['errors']) if r['errors'] else ''}")
    print("\nper group (distinct records):")
    for k, g in summ["per_handoff_by_group_distinct_records"].items():
        print(f"  {k:52s} n={g['n_handoffs']:3d} max {_fmt(g['max_translation_mm'])} mm "
              f"rot {_fmt(g['max_rotation_deg'])} (stored, not judged: {_fmt(g['max_executor_stored_rotation_deg'])}) "
              f"{g['statuses']}")
    print("segments (reported only):")
    for k, g in summ["segments_by_group_distinct_records_reported_only"].items():
        print(f"  {k:52s} n={g['n_segments']:3d} max {_fmt(g['max_translation_mm'])} mm")
    print(f"over limit: {summ['over_limit'] or 'none'}")
    print(f"D8 judgeable on seq_tour records: {summ['d8_judgeable_on_seq_tour_records']}")
    out = {"meta": {
        "what": "per-handoff core pose change relative to the receiver (HD §6.4) and holding-segment totals (D8)",
        "limits": {"translation_mm": LIMIT_TRANSLATION_MM, "rotation_deg": LIMIT_ROTATION_DEG, "inclusive": True},
        "instants": "end of the receiver's close (H2_k / R2_k, last attempt) -> end of the settle (H6_k / R6_k)",
        "frame": "receiver's gripper-base body (A: xarm_gripper_base_link, B: B_xarm_gripper_base_link)",
        "trace_columns": "0 t, 1 phase, 7-9 core in A (mm), 10-12 core in B (mm); no orientation recorded",
        "rotation_field_read_if_present": POSE_FIELD,
        "status_rule": "FAIL if an available component exceeds; PASS only if both available and within; "
                       "else NOT_CHECKABLE",
        "executor_stored_not_judged": "D26 single-handoff records' own cube_rel_* values, shown for comparison only",
        "unscored": True}, "summary": summ, "records": results}
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
