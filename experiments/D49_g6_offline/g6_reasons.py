"""D49 item 2: G6 failure-reason mapping layer (UNSCORED; DRAFT PROPOSAL; brief G-6 open; not in force).

FINDING (README §5 item 3, D48 / D49): the G4 failure-reason table (``criteria.py:235-256``, rule ``:1795-1815``) labels
every clean tour that ends in an online SAFE_STOP ``OTHER``, because its first failing criterion id in section order
is ``5.1 ops-recorded`` (``criteria.py:493-537``), and a cube lost in a carry maps through ``5.3 support``
(``criteria.py:972-988``) to ``HANDOFF_FAILURE`` without saying it was a drop. This module derives a G6 PRIMARY reason
from record fields without touching any frozen G4 file (the proposed G6 rule, draft v0 §5.3 / outline §5.2): the
reason of the first failed op, where a SAFE_STOP is labelled by the robot rule that triggered it and a cube lost in a
carry gets the sub-label ``carry_drop``. The G4-table reason stays the SECONDARY reason, unchanged. Labels are from
the VALIDATION_PLAN taxonomy (line 117); no new label is introduced (a ``CUBE_DROPPED`` label would be a taxonomy
change, brief G-6).

Rule table (first match wins; every rule names the record field it reads and where that field is written / judged;
file:line read-only, ``FACT`` at commit 4cb22ed):
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import d49_readonly as RO  # noqa: E402
import g6_camera_start as CS, g6_verdict as V  # noqa: E401,E402

C = RO.criteria()
SEQ_TOUR = "experiments/D28_g4_planner/seq_tour.py"
CRITERIA = "experiments/E9_scored_g4/criteria.py"
RUN = "experiments/E9_scored_g4/run.py"

# (id, condition, reason, sub-label, record fields, sources [(file, line, token that line contains)])
RULES = (
    ("M0", "trial begun (BEGUN.txt) or registered but no record", "OTHER", "no_record / not_started",
     "(no record; BEGUN.txt)", [("experiments/D49_g6_offline/g6_verdict.py", 0, "NO_RECORD_REASON")]),
    ("M1", "harness_exception / harness_error / aborted set", "OTHER", "harness",
     "harness_exception, harness_error, aborted", [(RUN, 569, "harness_exception"), (CRITERIA, 414, "harness_exception")]),
    ("M9", "camera route: the start failed (no reading, impossible state, no solution, no plan)", "OTHER", "start failed", "start_failed",
     [("experiments/D49_g6_offline/g6_verdict.py", 0, "def start_failure")]),
    ("M2", "fault is not None in a G6 record", "OTHER", "fault_in_g6_record", "fault",
     [("experiments/D49_g6_offline/g6_verdict.py", 0, "fault injection")]),
    ("M3", "void start", "OTHER", "void_start", "void", [(CRITERIA, 477, 'rec.get("void") is not False')]),
    ("M4", "numerical_failures non-empty", "SIM_NUMERICAL_ERROR", "numerical", "numerical_failures",
     [(CRITERIA, 250, "SIM_NUMERICAL_ERROR")]),
    ("M5", "first failed op is a carry and one of its carry phases has unsupported_steps > 0 (cube not held)",
     "HANDOFF_FAILURE", "carry_drop", "phases[C1_park|C2_carry|C3_unpark(#n)].unsupported_steps",
     [(CRITERIA, 203, "CARRY_PHASES"), (CRITERIA, 1089, "unsupported_steps"), (SEQ_TOUR, 1050, "CARRY_STOP")]),
    ("M6a", "first failed op = safe_stop.op, reason 'A7d: drop suspected'", "HANDOFF_FAILURE", "a7d_drop",
     "safe_stop.op, safe_stop.reason", [(SEQ_TOUR, 672, '"A7d: drop suspected"'), (SEQ_TOUR, 1171, "safe_stop")]),
    ("M6b", "first failed op = safe_stop.op, reason 'A2/I1 failed' (incl. '(A separated)', '(A empty)')",
     "HANDOFF_FAILURE", "a2i1_failed", "safe_stop.op, safe_stop.reason",
     [(SEQ_TOUR, 669, '"A2/I1 failed"'), (SEQ_TOUR, 661, "A2/I1 failed (A separated)")]),
    ("M6c", "first failed op = safe_stop.op, reason 'carry loss suspected' (P4)", "HANDOFF_FAILURE", "carry_drop",
     "safe_stop.op, safe_stop.reason", [(SEQ_TOUR, 138, 'CARRY_STOP = "carry loss suspected"')]),
    ("M6d", "first failed op = safe_stop.op, reason 'carry/transit start discontinuity' (P2)", "HANDOFF_FAILURE",
     "start_guard", "safe_stop.op, safe_stop.reason",
     [(SEQ_TOUR, 132, 'START_STOP = "carry/transit start discontinuity"')]),
    ("M6e", "first failed op = safe_stop.op, reason starts with 'jam_stop' (turn: wrist F/T or J7 stall)",
     "EXCESS_FORCE", "jam_stop", "safe_stop.op, safe_stop.reason ('+'-joined robot rules)",
     [(SEQ_TOUR, 1155, '"jam_stop"'), (SEQ_TOUR, 1157, '"+".join(robot)')]),
    ("M6f", "first failed op = safe_stop.op, reason 'R2' (turn grasp: B's aperture opened during the roll)",
     "HANDOFF_FAILURE", "r2", "safe_stop.op, safe_stop.reason", [(SEQ_TOUR, 1155, '("R2", turns[tag]["R2"]["fired"])')]),
    ("M6z", "first failed op = safe_stop.op, any other reason", "OTHER", "unknown_stop_reason",
     "safe_stop.reason", [(SEQ_TOUR, 1157, "safe_stop")]),
    ("M7", "otherwise: a failed op exists", "G4 table on that op's own failures", "first failing criterion id of the op",
     "phases, turn_logs, handoff_logs, A7d_log (per-op attribution g6_verdict.op_failures)",
     [(CRITERIA, 249, "FAILURE_REASON_TABLE"), ("experiments/D49_g6_offline/g6_verdict.py", 0, "def op_failures")]),
    ("M8", "otherwise (tour-level failure only, no failed op)", "the solve's G4-table reason", "tour_level",
     "the solve's failures", [(CRITERIA, 1946, "def failure_reason")]),
)
STOP_RULES = (                                      # (rule id, matcher on the first '+'-component of safe_stop.reason)
    ("M6a", lambda s: s == "A7d: drop suspected"),
    ("M6b", lambda s: s.startswith("A2/I1 failed")),
    ("M6c", lambda s: s == "carry loss suspected"),
    ("M6d", lambda s: s == "carry/transit start discontinuity"),
    ("M6e", lambda s: s == "jam_stop"),
    ("M6f", lambda s: s == "R2"),
)
_RULE = {r[0]: r for r in RULES}
_CARRY_PHASE = re.compile(r"^(C1_park|C2_carry|C3_unpark)(#\d+)?$")
__doc__ += "\n".join(f"  {r[0]:<4} {r[1]} -> {r[2]} / {r[3]}   [field: {r[4]}]" for r in RULES) + "\n"


def _out(rule: str, ev: dict, op=None, kind=None, reason=None, sub=None, also=None) -> dict:
    r = _RULE[rule]
    return {"rule": rule, "reason": reason or r[2], "sub_label": sub or r[3], "op": op, "op_kind": kind,
            "secondary_g4_table": ev.get("reason_g4_table"), "also": sorted(set(also or [])),
            "record_fields": r[4]}


def g6_reason(rec, ev: dict | None = None) -> dict:
    """The G6 primary reason of a solve (None for a pass) with the rule that produced it, the op it refers to and the
    secondary (G4-table) reason. ``ev``: g6_verdict.evaluate_solve(rec) if already computed."""
    ev = ev if ev is not None else V.evaluate_solve(rec)
    if ev.get("pass"):
        return {"rule": None, "reason": None, "sub_label": None, "op": None, "op_kind": None,
                "secondary_g4_table": None, "also": [], "record_fields": None}
    if not isinstance(rec, dict):
        return _out("M1", ev, sub="record_unparsable")
    if any(rec.get(k) for k in ("harness_exception", "harness_error", "aborted")):
        kind = CS.guard_failure(rec)                        # camera route: the guarded process ended the solve; its own reason, still a program error of ours
        return _out("M1", ev, sub=f"guard_{kind}" if kind else None)
    if rec.get("start_failed"):
        return _out("M9", ev, sub=str(rec["start_failed"]))
    if rec.get("fault") is not None:
        return _out("M2", ev)
    if rec.get("void"):
        return _out("M3", ev)
    if rec.get("numerical_failures"):
        return _out("M4", ev)
    first = ev.get("first_failed_op")
    if first is None:
        return _out("M8", ev, reason=ev.get("reason_g4_table"))
    i, kind = first["index"], first["kind"]
    op_rec = next((o for o in ev.get("ops") or [] if o["index"] == i), {"failures": []})
    op_reasons = [C.failure_reason([f], V.G6_FAILURE_REASON_TABLE) for f in op_rec["failures"]]
    if kind == "carry":
        pmap, _bad = V.phase_ops(rec)
        P = rec.get("phases") or {}
        dropped = [n for n, j in pmap.items() if j == i and _CARRY_PHASE.match(str(n))
                   and isinstance(P.get(n), dict) and P[n].get("unsupported_steps") not in (0, None)]
        if dropped:
            return _out("M5", ev, op=i, kind=kind, also=[r for r in op_reasons if r != "HANDOFF_FAILURE"])
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    if ss is not None and ss.get("op") == i:
        head = str(ss.get("reason", "")).split("+")[0]
        rid = next((rid for rid, m in STOP_RULES if m(head)), "M6z")
        return _out(rid, ev, op=i, kind=kind, also=[r for r in op_reasons if r != _RULE[rid][2]])
    sub = C.first_failing_criterion(op_rec["failures"])
    return _out("M7", ev, op=i, kind=kind, reason=first.get("reason"), sub=sub,
                also=[r for r in op_reasons if r != first.get("reason")])


def summary(per_trial: dict) -> dict:
    """Counts of (reason, sub-label) over failed solves; per_trial: {tid: g6_reason(...) or {"status": NO_RECORD}}."""
    c = Counter()
    for v in per_trial.values():
        if v.get("reason") is not None:
            c[f"{v['reason']} / {v['sub_label']}"] += 1
    return dict(sorted(c.items()))
