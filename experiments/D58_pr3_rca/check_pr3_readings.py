"""D58 (UNSCORED; records only, NO simulation): mechanical scoring of the readings of PR3_PRESTATED_READINGS.md.

Written and committed on 2026-12-22 BEFORE any PR3 record existed (PR3's plans were still compiling; nothing under
experiments/E9_scored_g4/pilot_r3/run/ was read or listed). The thresholds below are copied from
PR3_PRESTATED_READINGS.md and are not to be changed after a PR3 record is read. Each implemented reading carries its
marker ("F1".."F6", "P1".."P7", "G1".."G4") on or next to the line that implements it;
test_check_pr3_readings.py::test_every_reading_is_marked_in_code checks that every marker is present.

What it reads (read only; json via open(..., "r"); nothing is written next to the records):
  <records>/s<seed>.json   pilot records in the format of PR2's (experiments/E9_scored_g4/pilot_r2/run/results/PR2)
  each record's compiled plan (the record's `plan` field; --plan-root remaps its /mnt/c/dev/Rubiknetic prefix), for
  the side of each turn (+x, +y, -y), which the record does not store.

Definitions (D51: extract_tables.py, turn_pose.py, check_predictions*.py; residual() is D51 closure_pose.residual's
algorithm with candidates of 90 deg or more skipped: D51's rotvec returns 0 for an exact half turn, which only exact
synthetic inputs reach; test_check_pr3_readings.py checks equality with D51's residual on the PR2 records. The
rotation axis is computed as extract_tables.rel_rot, but not rounded to 3 decimals):
  r0 = residual of the core orientation in A's gripper frame at the end of TA_<tag> (x; y = A's pad normal;
       z = A's approach axis = the turned face's axis), r1 = the same at the end of TURN_<tag> (degrees);
  axis = unit rotation axis of the core in A's frame from TA_<tag> to TURN_<tag>;
  core = turn_logs[tag].move.core_rot_deg; drift = turn_logs[tag].move.nontarget_drift_deg;
  a_par = |r0 . axis| (T4's "offset along the rotation axis"); cos = axis . (-r0/|r0|) (0 if |r0| = 0);
  perp = core * sqrt(1 - cos^2) (T7's perpendicular part); q = 1 quarter, 2 half, 3 prime (from the face string);
  misB_z = z component of the core residual in B's gripper frame at the end of H1_<k> (misalignment about B's
       approach axis before B closes; D51 T2's resB_H1_z).
Limits (criteria.py §5.2, frozen; copied, not imported): core rotation 2.0 deg, non-target drift 1.0 deg.

Guard (G1-G4): the checker refuses to run on PR3 records unless --pr3-results-exist is given, so that nobody runs it
early by accident. A PR3 set is recognised BEFORE any record is opened by its path (a component `pilot_r3` or `PR3`)
or its trial ids (s28163-s28172); and, as a last line, after a record is opened, by `experiment == "PR3"` or a seed
in 28163-28172 (then it stops with no output of the record's content). With the flag, a PR3 set also needs the PR3
PILOT_DONE marker (--pilot-done) to exist.

Outputs: a JSON report (stdout, or --out FILE; refuses an existing file and any path under pilot_r2/ or pilot_r3/)
with this file's SHA-256, per-event classifications (F1-F6), population readings (P1-P7) and the set-level reading.
Exit 0 on success, 2 on a refusal, 3 on an input error.

Usage (WSL, repo root):
  python -B experiments/D58_pr3_rca/check_pr3_readings.py --pr3-results-exist            # after PR3's PILOT_DONE
  python -B experiments/D58_pr3_rca/check_pr3_readings.py --records experiments/E9_scored_g4/pilot_r2/run/results/PR2 \
      --trials s28151,...,s28160 --expect-hold any --label PR2                           # calibration on PR2
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def _cube_rotations() -> list[np.ndarray]:
    """The 24 proper rotations of the cube (D51 closure_pose.cube_rotations)."""
    out = []
    for perm in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)):
        for signs in ((a, b, c) for a in (1, -1) for b in (1, -1) for c in (1, -1)):
            M = np.zeros((3, 3))
            for i, (p, s) in enumerate(zip(perm, signs)):
                M[i, p] = s
            if np.linalg.det(M) > 0:
                out.append(M)
    return out


ROTS = _cube_rotations()


def residual(R: np.ndarray) -> np.ndarray:
    """Residual rotation (deg, vector in the gripper frame) of core orientation R from the nearest cube symmetry
    (D51 closure_pose.residual; candidates with angle >= 90 deg skipped, which the nearest one never is)."""
    best = None
    for Q in ROTS:
        M = R @ Q.T
        if (np.trace(M) - 1) / 2 <= 0.0:                 # angle >= 90 deg: cannot be the nearest symmetry
            continue
        v = rotvec(M)
        if best is None or np.linalg.norm(v) < np.linalg.norm(best):
            best = v
    if best is None:
        raise ValueError("no cube symmetry within 90 deg")
    return np.degrees(best)


# ---- thresholds (PR3_PRESTATED_READINGS.md; not to be changed after a PR3 record is read) ----
CORE_MAX_DEG, DRIFT_MAX_DEG = 2.0, 1.0            # criteria.py §5.2 (frozen), copied
C1_APAR_MIN_DEG, C1_COS_MIN = 1.0, 0.5           # F2: cause-1 signature (T4 line; rotation within 60 deg of "back to square")
C5_PERP_MIN_DEG = 1.0                            # F2: cause-5 signature (T7 part ii)
OVERSHOOT_MIN_DEG = 0.5                          # F2: overshoot descriptor
T10_INTERCEPT, T10_SLOPE, T10_TOL_DEG = -0.55, -1.53, 0.5   # F2: addendum T10 +x half-turn line (descriptor)
DRIFT_CORE_MIN_DEG = 1.5                         # F3: drift failure "with core motion"
A2_EMPTY_MM = 50.0                               # F4: closure below this = closed on (nearly) nothing
A2_OFFSET_MIN_DEG = 2.5                          # F4: |misB_z| tail; PR2+D10 c1 max 2.19 (n 58), straddle k7 3.40
P1_MAX_MM, P1_MIN_N = 55.90, 10                  # P1: c1 first B closures
P4_MIN_DIFF_DEG, P4_MIN_N = 0.3, 3               # P4 (T5a)
P5_SLOPE, P5_MIN_N = (0.5, 0.95), 8              # P5 (T6)
P6_MIN_CORR, P6_MIN_N = 0.5, 4                   # P6 (T5b)
P7_SLOPE_MAX, P7_INTERCEPT_MAX, P7_MIN_N = -1.0, -0.2, 5    # P7 (T10 line, out of sample)

PR3_SEEDS = range(28163, 28173)
PR3_TRIALS = [f"s{s}" for s in PR3_SEEDS]
DEFAULT_RECORDS = "experiments/E9_scored_g4/pilot_r3/run/results/PR3"
DEFAULT_PILOT_DONE = "experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE"
MAIN_PREFIX = "/mnt/c/dev/Rubiknetic"

PR2_MECHANISMS = {"C1", "C1+C5", "C5", "DRIFT_WITH_CORE", "A2_WIDE_OFFSET"}     # F6


class Refused(Exception):
    pass


def checker_sha256() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


# ---------------------------------------------------------------- guard
def path_is_pr3(p: Path) -> bool:
    """G1: a PR3 record folder by its path alone (no file opened)."""
    parts = Path(str(p).replace("\\", "/")).parts
    return "pilot_r3" in parts or "PR3" in parts


def trials_are_pr3(trials: list[str]) -> bool:
    """G1: any trial id in the PR3 block (no file opened)."""
    return any(t in PR3_TRIALS for t in trials)


def record_is_pr3(rec: dict) -> bool:
    """G2: last line, after a record is opened."""
    return rec.get("experiment") == "PR3" or rec.get("seed") in PR3_SEEDS or "pilot_r3" in str(rec.get("plan", ""))


def guard_before_open(records: Path, trials: list[str], flag: bool, pilot_done: Path) -> bool:
    """G1/G3: refuse a PR3 set without --pr3-results-exist; with it, require PILOT_DONE. Returns is_pr3."""
    is_pr3 = path_is_pr3(records) or trials_are_pr3(trials)
    if is_pr3 and not flag:
        raise Refused("refused: this looks like the PR3 record set (path or trial ids). The PR3 readings are scored "
                      "only after PR3 has ended: re-run with --pr3-results-exist (G1).")
    if is_pr3 and not pilot_done.exists():
        raise Refused(f"refused: --pr3-results-exist given but {pilot_done} does not exist; PR3 has not ended (G3).")
    return is_pr3


# ---------------------------------------------------------------- geometry
def rotvec(R: np.ndarray) -> np.ndarray:
    c = np.clip((np.trace(R) - 1) / 2, -1.0, 1.0)
    a = float(np.arccos(c))
    if a < 1e-12:
        return np.zeros(3)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return w / (2 * np.sin(a)) * a


def rel_axis(pose: dict, a: str, b: str, frame: str = "A"):
    """extract_tables.rel_rot: core rotation in `frame` from phase end a to b -> (deg, unit axis) or (None, None)."""
    if a not in pose or b not in pose:
        return None, None
    v = rotvec(np.array(pose[b][frame]["R"]) @ np.array(pose[a][frame]["R"]).T)
    ang = float(np.degrees(np.linalg.norm(v)))
    return ang, (v / np.linalg.norm(v) if ang > 1e-9 else np.zeros(3))


def quarter(face: str) -> int:
    return 2 if face.endswith("2") else (3 if face.endswith("'") else 1)


def finite(*vals) -> bool:
    return all(np.all(np.isfinite(np.asarray(v, float))) for v in vals)


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or a.std() == 0 or b.std() == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def ols(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 2 or x.std() == 0:
        return None
    beta, *_ = np.linalg.lstsq(np.column_stack([np.ones_like(x), x]), y, rcond=None)
    return float(beta[0]), float(beta[1])


# ---------------------------------------------------------------- extraction
def load_plan(rec: dict, plan_root: Path | None) -> dict | None:
    p = str(rec.get("plan") or "")
    cands = []
    if plan_root is not None and p.startswith(MAIN_PREFIX):
        cands.append(plan_root / p[len(MAIN_PREFIX):].lstrip("/"))
    if p:
        cands.append(Path(p))
    spec_plan = (rec.get("spec") or {}).get("plan")
    if spec_plan:
        cands.append(REPO / spec_plan)
        if plan_root is not None:
            cands.append(plan_root / spec_plan)
    for c in cands:
        if c.exists():
            raw = c.read_bytes()
            plan = json.loads(raw)
            sha = rec.get("plan_sha256")
            plan["_sha_ok"] = (sha is None) or hashlib.sha256(raw).hexdigest() == sha
            plan["_path"] = str(c)
            return plan
    return None


def turn_rows(rec: dict, plan: dict | None) -> list[dict]:
    pose = rec.get("phase_end_core_pose") or {}
    turn_ops = [(i, o) for i, o in enumerate(plan["ops"]) if o["op"] == "turn"] if plan else []
    rows = []
    for j, (tag, t) in enumerate((rec.get("turn_logs") or {}).items()):
        mv = t.get("move") or {}
        side, op = None, None
        if j < len(turn_ops):
            op, o = turn_ops[j]
            if o.get("move") != t.get("face"):
                raise ValueError(f"{rec.get('trial_id')} {tag}: plan turn {o.get('move')} != record {t.get('face')}")
            side = o.get("side")
        row = {"trial": rec.get("trial_id"), "tag": tag, "op": op, "face": t.get("face"), "q": quarter(t["face"]),
               "side": side, "core": mv.get("core_rot_deg"), "drift": mv.get("nontarget_drift_deg"),
               "failed_flags": sorted(k for k, v in mv.items() if k.startswith("ok_") and k != "ok_all" and v is False),
               "scorable": False}
        ta, tu = f"TA_{tag}", f"TURN_{tag}"
        if ta in pose and tu in pose:
            r0 = residual(np.array(pose[ta]["A"]["R"]))
            r1 = residual(np.array(pose[tu]["A"]["R"]))
            _, ax = rel_axis(pose, ta, tu)
            if finite(r0, r1, ax) and np.linalg.norm(ax) > 0:
                row.update(scorable=True, r0=r0, r1=r1, axis=ax)
        rows.append(row)
    return rows


def describe_turn(r: dict) -> dict:
    """F2 descriptors of one turn (needs a scorable row)."""
    r0, r1, ax, core = r["r0"], r["r1"], r["axis"], float(r["core"])
    n0 = float(np.linalg.norm(r0))
    a0, a1 = float(r0 @ ax), float(r1 @ ax)
    cos = 0.0 if n0 == 0.0 else float(ax @ (-r0 / n0))
    perp = float(core * math.sqrt(max(0.0, 1.0 - cos ** 2)))
    y0, y1 = float(r0[1]), float(r1[1])
    d = {"r0_deg": [round(float(x), 4) for x in r0], "r1_deg": [round(float(x), 4) for x in r1],
         "axis_A": [round(float(x), 4) for x in ax], "abs_r0_deg": n0, "a_par_deg": abs(a0), "cos_axis_back": cos,
         "perp_deg": perp,
         "overshoot": bool(a0 * a1 < 0 and abs(a1) >= OVERSHOOT_MIN_DEG),                     # F2 overshoot
         "y0_deg": y0, "dy_deg": y1 - y0}
    c1 = abs(a0) >= C1_APAR_MIN_DEG and cos >= C1_COS_MIN                                     # F2 C1 signature
    c5 = r["side"] in ("+y", "-y") and r["q"] == 2 and perp >= C5_PERP_MIN_DEG                # F2 C5 signature
    d["c1_signature"], d["c5_signature"] = bool(c1), bool(c5)
    d["label"] = "C1+C5" if c1 and c5 else ("C1" if c1 else ("C5" if c5 else "NONE"))
    if r["side"] == "+x" and r["q"] == 2:                                                     # F2 T10 descriptor
        pred = T10_INTERCEPT + T10_SLOPE * y0
        d["t10_dy_pred_deg"] = pred
        d["t10_line_consistent"] = bool(abs((y1 - y0) - pred) <= T10_TOL_DEG)
    return d


def a2_rows(rec: dict) -> list[dict]:
    pose = rec.get("phase_end_core_pose") or {}
    out = []
    for x in rec.get("online_decisions") or []:
        if x.get("rule") != "A2" or not str(x.get("phase", "")).startswith("H2_"):
            continue
        k = re.sub(r"^H2_", "", x["phase"])
        first = "#" not in k
        h1 = "H1_" + k.split("#")[0]
        misz = float(residual(np.array(pose[h1]["B"]["R"]))[2]) if h1 in pose else None
        out.append({"trial": rec.get("trial_id"), "phase": x["phase"], "first_attempt": first,
                    "aperture_mm": x.get("aperture_end_mm"), "band": x.get("band"), "ok": x.get("ok"),
                    "misB_z_deg": misz, "k": k.split("#")[0]})
    return out


# ---------------------------------------------------------------- classification (F1-F5)
def classify_a2(a2: dict | None) -> str:
    """F4: an A2/I1 safe stop, from the first failing A2 decision of that receive."""
    if a2 is None:
        return "I1_ONLY"                                     # F4: A2 never failed; the I1 witness did
    ap, band = a2["aperture_mm"], a2["band"] or [None, None]
    if ap is None or not math.isfinite(ap):
        return "A2_UNKNOWN"
    if ap < A2_EMPTY_MM:
        return "A2_EMPTY"                                    # F4: closed on (nearly) nothing: cube lost (D10 s28149)
    if band[1] is not None and ap > band[1]:
        m = a2["misB_z_deg"]
        if m is None:
            return "A2_WIDE_UNKNOWN_POSE"
        return "A2_WIDE_OFFSET" if abs(m) >= A2_OFFSET_MIN_DEG else "A2_WIDE_BASELINE"   # F4
    if band[0] is not None and ap < band[0]:
        return "A2_NARROW"                                   # F4
    return "A2_IN_BAND"


def record_events(rec: dict, plan: dict | None) -> tuple[list[dict], list[dict], list[dict]]:
    """F1: every failure event the record shows, classified (F2-F5). Returns (events, turn rows, A2 rows)."""
    ev = []
    turns = turn_rows(rec, plan)
    a2 = a2_rows(rec)
    for r in turns:
        core, drift = r["core"], r["drift"]
        over_core = core is not None and (not math.isfinite(core) or core > CORE_MAX_DEG)         # F1
        over_drift = drift is not None and (not math.isfinite(drift) or drift > DRIFT_MAX_DEG)    # F1
        desc = describe_turn(r) if r["scorable"] and core is not None and math.isfinite(core) else None
        base = {"trial": r["trial"], "op": r["op"], "turn": r["tag"], "face": r["face"], "side": r["side"],
                "q": r["q"], "core_rot_deg": core, "drift_deg": drift}
        if over_core:
            ev.append(dict(base, kind="TURN_CORE", reading=desc["label"] if desc else "UNSCORABLE", detail=desc))
        if over_drift:                                                                               # F3
            rd = "DRIFT_UNSCORABLE" if core is None else (
                "DRIFT_WITH_CORE" if core >= DRIFT_CORE_MIN_DEG else "DRIFT_WITHOUT_CORE")
            ev.append(dict(base, kind="TURN_DRIFT", reading=rd, detail=desc))
        other = [f for f in r["failed_flags"] if f not in ("ok_core_rot", "ok_drift")]
        if other:                                                                                    # F5
            ev.append(dict(base, kind="TURN_OTHER", reading="OUTSIDE_PR2_MECHANISMS", flags=other, detail=desc))
        flagged = set(r["failed_flags"])
        if (("ok_core_rot" in flagged) != over_core) or (("ok_drift" in flagged) != over_drift):
            ev.append(dict(base, kind="FLAG_MISMATCH", reading="CHECK_BY_HAND",
                           flags=sorted(flagged & {"ok_core_rot", "ok_drift"})))
    ss = rec.get("safe_stop")
    if ss:
        reason = str(ss.get("reason", ""))
        if "A2" in reason or "I1" in reason:
            k = str(ss.get("k"))
            fails = [x for x in a2 if x["k"] == k and x["ok"] is False]
            ev.append({"trial": rec.get("trial_id"), "op": ss.get("op"), "kind": "SAFE_STOP_A2I1",
                       "reading": classify_a2(fails[0] if fails else None), "safe_stop": ss,
                       "a2_attempts": [x for x in a2 if x["k"] == k]})
        else:                                                                                        # F5
            ev.append({"trial": rec.get("trial_id"), "op": ss.get("op"), "kind": "SAFE_STOP_OTHER",
                       "reading": "OUTSIDE_PR2_MECHANISMS", "safe_stop": ss})
    n_ops = len(rec.get("ops") or [])
    simple = [("state_matches_expected", rec.get("state_matches_expected") is False, "STATE_MISMATCH"),
              ("state_valid_after", rec.get("state_valid_after") is False, "STATE_INVALID"),
              ("numerical_failures", bool(rec.get("numerical_failures")), "NUMERICAL"),
              ("audit_violations", bool(rec.get("audit_violations")), "AUDIT"),
              ("void", rec.get("void") is True, "VOID"),
              ("failure_reason", rec.get("failure_reason") is not None, "FAILURE_REASON"),
              ("ops_completed", not ss and rec.get("ops_completed") is not None
               and rec.get("ops_completed") < n_ops, "INCOMPLETE_WITHOUT_STOP")]
    for field, bad, kind in simple:                                                                  # F5
        if bad:
            ev.append({"trial": rec.get("trial_id"), "op": None, "kind": kind,
                       "reading": "OUTSIDE_PR2_MECHANISMS", "field": field, "value": rec.get(field)})
    return ev, turns, a2


# ---------------------------------------------------------------- population readings (P1-P7)
def outcome(ok: bool) -> str:
    return "HELD" if ok else "FALSIFIED"


def population(events: list[dict], turns: list[dict], a2: list[dict], hold_of: dict) -> dict:
    out = {}
    c1_first = [x for x in a2 if x["first_attempt"] and hold_of.get(x["trial"]) == "c1"
                and x["aperture_mm"] is not None and x["aperture_mm"] >= A2_EMPTY_MM]
    ap = [x["aperture_mm"] for x in c1_first]                                                         # P1
    p1 = {"n": len(ap), "max_mm": P1_MAX_MM, "min_n": P1_MIN_N}
    if any(not math.isfinite(v) for v in ap):
        p1.update(outcome="UNDECIDABLE", why="non-finite aperture")
    elif len(ap) < P1_MIN_N:
        p1.update(outcome="UNDECIDABLE", why=f"fewer than {P1_MIN_N} c1 first closures")
    else:
        p1.update(observed_max_mm=max(ap), mean_mm=float(np.mean(ap)), outcome=outcome(max(ap) <= P1_MAX_MM))
    out["P1_c1_closures_le_55p90"] = p1
    stops = [e for e in events if e["kind"] == "SAFE_STOP_A2I1"]                                     # P2
    out["P2_no_A2I1_safe_stop"] = {"n_A2I1_stops": len(stops), "outcome": outcome(not stops),
                                   "readings": [e["reading"] for e in stops]}
    tf = [e for e in events if e["kind"] in ("TURN_CORE", "TURN_DRIFT")]                             # P3
    p3 = {"min_a_par_deg": C1_APAR_MIN_DEG, "failures": [
        {"trial": e["trial"], "turn": e["turn"], "kind": e["kind"],
         "a_par_deg": e["detail"]["a_par_deg"] if e["detail"] else None} for e in tf]}
    if not tf:
        p3.update(outcome="NOT_TESTED", why="no core-rotation or drift failure")
    elif any(f["a_par_deg"] is None for f in p3["failures"]):
        p3.update(outcome="UNDECIDABLE", why="a failing turn is unscorable (no TA/TURN pose)")
    else:
        p3.update(outcome=outcome(all(f["a_par_deg"] >= C1_APAR_MIN_DEG for f in p3["failures"])))
    out["P3_T4_failures_have_offset"] = p3
    S = [r for r in turns if r["scorable"] and r["core"] is not None and math.isfinite(r["core"])]
    yh = [r["core"] for r in S if r["side"] in ("+y", "-y") and r["q"] == 2]                         # P4
    qt = [r["core"] for r in S if r["q"] == 1]
    p4 = {"n_y_half": len(yh), "n_quarter": len(qt), "min_diff_deg": P4_MIN_DIFF_DEG, "min_n": P4_MIN_N}
    if len(yh) < P4_MIN_N or len(qt) < P4_MIN_N:
        p4.update(outcome="UNDECIDABLE", why=f"fewer than {P4_MIN_N} turns in a group")
    else:
        d = float(np.mean(yh) - np.mean(qt))
        p4.update(mean_y_half_deg=float(np.mean(yh)), mean_quarter_deg=float(np.mean(qt)), diff_deg=d,
                  outcome=outcome(d >= P4_MIN_DIFF_DEG))
    out["P4_T5a_y_half_vs_quarter"] = p4
    p5 = {"n": len(S), "slope_range": list(P5_SLOPE), "sd_ratio_max_excl": 1.0, "min_n": P5_MIN_N}      # P5
    z0 = np.array([r["r0"][2] for r in S])
    z1 = np.array([r["r1"][2] for r in S])
    fit = ols(z0, z1) if len(S) >= 2 else None
    if len(S) < P5_MIN_N:
        p5.update(outcome="UNDECIDABLE", why=f"fewer than {P5_MIN_N} scorable turns")
    elif fit is None:
        p5.update(outcome="UNDECIDABLE", why="no spread in z0")
    else:
        ratio = float(z1.std(ddof=1) / z0.std(ddof=1))
        p5.update(slope=fit[1], sd_ratio=ratio,
                  outcome=outcome(P5_SLOPE[0] <= fit[1] <= P5_SLOPE[1] and ratio < 1.0))
    out["P5_T6_offset_persistence"] = p5
    xp = [r for r in S if r["side"] == "+x" and r["q"] == 3]                                          # P6
    p6 = {"n_plus_x_prime": len(xp), "min_corr": P6_MIN_CORR, "min_n": P6_MIN_N}
    c = corr([r["core"] for r in xp], [abs(r["r0"][1]) for r in xp]) if len(xp) >= P6_MIN_N else None
    if len(xp) < P6_MIN_N:
        p6.update(outcome="UNDECIDABLE", why=f"fewer than {P6_MIN_N} +x prime turns")
    elif c is None:
        p6.update(outcome="UNDECIDABLE", why="no spread")
    else:
        p6.update(corr_core_abs_y0=c, outcome=outcome(c >= P6_MIN_CORR))
    out["P6_T5b_plus_x_prime_offset"] = p6
    xh = [r for r in S if r["side"] == "+x" and r["q"] == 2]                                          # P7
    p7 = {"n_plus_x_half": len(xh), "slope_max_excl": P7_SLOPE_MAX, "intercept_max_excl": P7_INTERCEPT_MAX,
          "min_n": P7_MIN_N}
    fit7 = ols([r["r0"][1] for r in xh], [r["r1"][1] - r["r0"][1] for r in xh]) if len(xh) >= P7_MIN_N else None
    if len(xh) < P7_MIN_N:
        p7.update(outcome="UNDECIDABLE", why=f"fewer than {P7_MIN_N} +x half turns")
    elif fit7 is None:
        p7.update(outcome="UNDECIDABLE", why="no spread in y0")
    else:
        p7.update(intercept_deg=fit7[0], slope=fit7[1],
                  outcome=outcome(fit7[1] < P7_SLOPE_MAX and fit7[0] < P7_INTERCEPT_MAX))
    out["P7_T10_plus_x_half_line"] = p7
    return out


def set_reading(events: list[dict], missing: list[str], hold_issues: list[str]) -> dict:
    """F6: the set-level reading."""
    labels = sorted({e["reading"] for e in events if e["kind"] != "FLAG_MISMATCH"})
    unexplained = [e for e in events if e["kind"] != "FLAG_MISMATCH" and e["reading"] not in PR2_MECHANISMS]
    if missing or hold_issues:
        reading = "NOT_DECIDABLE_FROM_RECORDS"
    elif not events:
        reading = "NO_FAILURE_EVENT_IN_RECORDS"
    elif not unexplained:
        reading = "EXPLAINED_BY_PR2_MECHANISMS"
    elif len(unexplained) == len([e for e in events if e["kind"] != "FLAG_MISMATCH"]):
        reading = "NOT_EXPLAINED_BY_PR2_MECHANISMS"
    else:
        reading = "PARTLY_EXPLAINED"
    return {"reading": reading, "labels": labels, "n_events": len(events),
            "n_unexplained": len(unexplained), "missing_records": missing, "hold_issues": hold_issues,
            "flag_mismatches": sum(1 for e in events if e["kind"] == "FLAG_MISMATCH")}


# ---------------------------------------------------------------- driver
def evaluate(records: Path, trials: list[str], *, flag: bool, pilot_done: Path, plan_root: Path | None,
             expect_hold: str, label: str) -> dict:
    is_pr3 = guard_before_open(records, trials, flag, pilot_done)                                    # G1 G3
    events, turns, a2, missing, hold_issues, per_trial, plans = [], [], [], [], [], {}, {}
    hold_of = {}
    for tid in trials:
        p = records / f"{tid}.json"
        if not p.exists():
            missing.append(tid)
            continue
        with open(p, "r", encoding="utf-8") as f:
            rec = json.load(f)
        if record_is_pr3(rec) and not flag:                                                          # G2
            raise Refused(f"refused: {p.name} is a PR3 record; re-run with --pr3-results-exist (G2).")
        hold_of[tid] = rec.get("hold")
        if expect_hold != "any" and rec.get("hold") != expect_hold:                                  # G4
            hold_issues.append(f"{tid}: hold {rec.get('hold')!r}, expected {expect_hold!r}")
        plan = load_plan(rec, plan_root)
        plans[tid] = None if plan is None else {"path": plan["_path"], "sha256_matches_record": plan["_sha_ok"]}
        if plan is not None and not plan["_sha_ok"]:
            hold_issues.append(f"{tid}: plan SHA-256 differs from the record's plan_sha256")
        ev, tr, a = record_events(rec, plan)
        if plan is None:
            hold_issues.append(f"{tid}: plan not found; turn sides unknown")
        events += ev
        turns += tr
        a2 += a
        ev_sorted = sorted(ev, key=lambda e: (e["op"] is None, e["op"] if e["op"] is not None else 0))
        per_trial[tid] = {"hold": rec.get("hold"), "experiment": rec.get("experiment"),
                          "n_events": len(ev), "first_event": ev_sorted[0] if ev_sorted else None,
                          "n_turns": len(tr), "n_unscorable_turns": sum(1 for r in tr if not r["scorable"])}
    return {"label": f"UNSCORED; D58 readings stated before PR3 (PR3_PRESTATED_READINGS.md); set {label}",
            "checker_sha256": checker_sha256(), "records_dir": str(records), "trials": trials,
            "is_pr3_set": is_pr3, "expect_hold": expect_hold, "plans": plans,
            "per_trial": per_trial, "events": events,
            "population": population(events, turns, a2, hold_of),
            "set_reading": set_reading(events, missing, hold_issues)}


def jdefault(o):
    if isinstance(o, np.ndarray):
        return [float(x) for x in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    raise TypeError(type(o))


def parse_trials(s: str | None) -> list[str]:
    if not s:
        return list(PR3_TRIALS)
    out = [t.strip() for t in s.split(",") if t.strip()]
    for t in out:
        if not re.fullmatch(r"s\d{5}", t):
            raise ValueError(f"bad trial id {t!r}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--records", default=DEFAULT_RECORDS)
    ap.add_argument("--trials", default=None, help="comma list (default: the PR3 block s28163-s28172)")
    ap.add_argument("--pr3-results-exist", action="store_true",
                    help="required to run on PR3 records; only after PR3's PILOT_DONE")
    ap.add_argument("--pilot-done", default=DEFAULT_PILOT_DONE)
    ap.add_argument("--plan-root", default=None, help="repo root replacing /mnt/c/dev/Rubiknetic in record plan paths")
    ap.add_argument("--expect-hold", default="c1", help="c1 (PR3) or any (calibration on mixed sets)")
    ap.add_argument("--label", default="PR3")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    try:
        trials = parse_trials(a.trials)
        out = None
        if a.out:
            out = Path(a.out)
            parts = Path(str(out.resolve()).replace("\\", "/")).parts
            if "pilot_r2" in parts or "pilot_r3" in parts:
                raise Refused(f"refused: output {out} is under pilot_r2/ or pilot_r3/")
            if out.exists():
                raise Refused(f"refused: output {out} exists")
        res = evaluate(Path(a.records), trials, flag=a.pr3_results_exist, pilot_done=Path(a.pilot_done),
                       plan_root=Path(a.plan_root) if a.plan_root else None, expect_hold=a.expect_hold,
                       label=a.label)
    except Refused as e:
        print(str(e), file=sys.stderr)
        return 2
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"input error: {e!r}", file=sys.stderr)
        return 3
    text = json.dumps(res, indent=1, default=jdefault)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    sr = res["set_reading"]
    print(f"set reading: {sr['reading']}; events {sr['n_events']}, unexplained {sr['n_unexplained']}; "
          f"labels {sr['labels']}", file=sys.stderr)
    for k, v in res["population"].items():
        print(f"  {k}: {v['outcome']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
