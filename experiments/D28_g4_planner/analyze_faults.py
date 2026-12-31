"""G4 step 4 (P-181, P-182; UNSCORED): independent offline checker for the injected-fault tours written by seq_tour.py.

Read-only: reads tour_<seed>_<tag>.json (+ signals_<seed>_<tag>.npz beside it, for detection timing); runs no
simulation and imports nothing from the executor. Each record is judged against the pass signals stated BEFORE any
fault tour ran (STEP4_FAULT_BLOCK_PROPOSAL.md §4; expected decisions §3; A7d in place of A7e online, §7 / P-182).
Every number printed is computed from the records (FACT). The verdicts are the stated rules applied mechanically;
they are not a scored result. Exception, disclosed: TF5's judged latency reference (last contact, P-185 (2)) was chosen
after seeing TF5 records 28134, 28143 and 28144.

Per fault record:
  S1 decision     the expected decision of §3 for the record's fault, made by the named robot-signal rule, at the
                  faulted operation; the audit confirms it; no missed detection anywhere in the record. TF5 (draft
                  §4.1 restated, P-184 (2), (3); P-187 #10 a): (i) A7d (window or watch) or (ii), if (i) has not fired
                  at the faulted handoff, "A2/I1 failed (A separated)" with a failing A2/I1 decision at H2_k
  S2 bounded      <= 1 retry per handoff and <= 3 per tour (retries counted from the H1_k phase names, cross-checked
                  against handoff_logs[k].attempts and rec.retries); after a SAFE_STOP nothing runs except the
                  stopped operation's own remaining phases and the SAFE_STOP settle phase
  S3 no reset     audit_violations empty (record part only; the control-flow independence test, indep_check.py, is a
                  separate artefact and is NOT evaluated here)
  S4 holding      after a SAFE_STOP: zero unsupported steps in the phases after the decision phase and in SAFE_STOP;
                  TF5 exempt (drop by design)
  S5 state label  KNOWN only for an A2/I1 stop (TF2 type) or the D42 start-guard stop ("carry/transit start
                  discontinuity", P-195), and then state_matches_expected is True; UNKNOWN for every other stop
                  ("A2/I1 failed (A separated)", "A2/I1 failed (A empty)", "carry loss suspected", jam_stop, R2, A7d)
                  and whenever jam_stop, R2, A7d or the carry-loss rule fired
  S6 (TF1 only)   exactly one retry, at the faulted handoff, and none elsewhere; then the rest of the run is clean:
                  later turns ok_all and ok_oracle, no SAFE_STOP, handoffs_completed == min(stop_after, plan
                  handoffs) (and ops_completed == plan length if the plan was not cut by stop_after),
                  state_matches_expected True, integer contact counts zero in every phase, no unsupported steps,
                  no missed detections
  Timing          TF3: jam_stop t - TURN phase's first signal sample; TF4: R2 t - start of B's opening (from apB)
                  (both reported only). TF5 (P-185 (2)): JUDGED against HD's 0.2 s as the stopping rule's decision
                  time (A7d t_decision; for branch (ii) the failing A2/I1 decision's t, P-187 #10 a) - last-contact
                  time (the first trace time after first_unsupported_t from which all four fingertip forces stay
                  below 0.05 N for 0.1 s): within if the decision is no later than last contact + 0.2 s (a decision
                  before last contact is within). A7d t_decision - first_unsupported_t is reported only. No trace,
                  no first_unsupported_t, no A7d decision or no last-contact time -> NOT_CHECKABLE, with one
                  exception, P-295 (made after D45 A11 was seen): no last contact, but in a whole recording the cube still
                  touches a fingertip at the end, at or after the decision -> within, without a latency.
                  The TF5 timing status is not one of S1-S6 (the signals stated before the fault tours ran); it is
                  a separate judged item of the record verdict (P-185 (2)).

Statuses per signal: PASS, FAIL, N/A (does not apply), EXEMPT (TF5 for S4), NOT_CHECKABLE (field missing).
Record verdict: FAIL if any S-signal or the TF5 timing status is FAIL; else NOT_CHECKABLE if any is; else PASS.

Usage: python analyze_faults.py [tour_*.json or glob ...] [--json OUT]
       (default: seq_dev/faults/tour_*.json; default OUT results/faults/analyze_faults.json)
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
LABEL = ("FACT (computed from records); UNSCORED development tours; judged against the pass signals stated before "
         "running (STEP4_FAULT_BLOCK_PROPOSAL.md sec. 3-4, P-181; A7d online, P-182)")

COUNT_KEYS = ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")
PEN_CUBIE_MM = 0.5                       # scored.THRESHOLDS["penetration_mm"] (reported only, as analyze_c3.py)
RETRY_MAX_HANDOFF, RETRY_MAX_TOUR = 1, 3  # HD §3, proposal §4 signal 2
UNKNOWN_RULES = ("jam_stop", "R2", "A7d", "carry_loss")   # carry_loss: D42 P4 carry-loss rule (P-195)
TF5_MAX_LATENCY_S = 0.2                  # HD §6.4 / proposal §3 TF5; judged from the last-contact time (P-185 (2))
TRACE_STEP_MAX_S = 0.01                  # P-295: a whole recording has a row every 0.005 s; at most one may be missing
CONTACT_N, CONTACT_GONE_S = 0.05, 0.1     # TF5 last-contact time (P-185 (2); draft §10 item 10)
TIME_EPS_S = 1e-9                        # float rounding tolerance of time comparisons (not a margin)
# TF4 opening start from apB (as asked; closed threshold and grasp-ringing trim as r2_calib.py / analyze_c3.py)
OPEN_CLOSED_MM, OPEN_TRIM_START_S, OPEN_RISE_MM = 60.0, 1.0, 0.5

# Proposal §3 (TF5 rule per P-182: A7d replaces A7e online)
EXPECTED = {
    "TF1": {"op_kind": "b_receive", "decision": "RETRY_THEN_CONTINUE", "rule": "A2/I1", "state": None,
            "text": "A2/I1 fails -> one retry from H1 succeeds -> tour continues to the end"},
    "TF2": {"op_kind": "b_receive", "decision": "SAFE_STOP", "rule": "A2/I1", "state": "KNOWN",
            "text": "A2/I1 fails twice -> SAFE_STOP; A keeps the cube; state KNOWN"},
    "TF3": {"op_kind": "turn", "decision": "SAFE_STOP", "rule": "jam_stop", "state": "UNKNOWN",
            "text": "jam_stop (tau_z or stall) -> freeze, open -> SAFE_STOP, UNKNOWN"},
    "TF4": {"op_kind": "turn", "decision": "SAFE_STOP", "rule": "R2", "state": "UNKNOWN",
            "text": "R2 fires -> SAFE_STOP, UNKNOWN"},
    # restated per draft §4.1 / §10 item 9 (P-184 (2), (3)); branch (ii) accepted, P-187 #10 a
    "TF5": {"op_kind": "b_receive", "decision": "SAFE_STOP", "rule": "A7d | A2/I1 (A separated)", "state": "UNKNOWN",
            "text": "(i) A7d flags the drop (0.15 s window after A's separation, or its watch) or (ii), if (i) has not "
                    "fired, A2/I1 fails while A is separated -> SAFE_STOP, UNKNOWN, no retry"},
}
A_SEPARATED = "(A separated)"            # P-184 (2): seq_tour's stop reason "A2/I1 failed (A separated)"
# D42 stops (P-193 / P-195; seq_tour START_STOP, CARRY_STOP, "A2/I1 failed (A empty)"). None of them is an expected
# decision of any fault (EXPECTED): "(A empty)" is its own rule (A closed on nothing: A did not keep the cube, so it is
# neither TF2's "A keeps the cube; KNOWN" nor TF5's branch (ii) "(A separated)"); the start-discontinuity stop is
# labelled KNOWN (P-195: no motion, A holds the cube), the carry-loss stop UNKNOWN.
A_EMPTY = "(A empty)"
A_EMPTY_RULE = "A2/I1 (A empty)"
START_STOP_REASON = "carry/transit start discontinuity"
CARRY_STOP_REASON = "carry loss suspected"


def tf5_branch(ss: dict | None) -> str | None:
    """TF5's stopping branch from safe_stop.reason: "i" (A7d), "ii" (A2/I1 failed (A separated)) or None."""
    rules = stop_rules(ss)
    if rules == ["A7d"]:
        return "i"
    if rules == ["A2/I1"] and A_SEPARATED in str((ss or {}).get("reason") or ""):
        return "ii"
    return None


# ---------------------------------------------------------------------------------------------------------------
# record helpers
# ---------------------------------------------------------------------------------------------------------------
def op_kinds(rec: dict) -> list[str]:
    return [str(o).split(":")[0] for o in (rec.get("ops") or [])]


def handoff_k_of_op(rec: dict) -> dict[int, int]:
    """Operation index -> handoff number k (1-based count of b_receive/a_receive ops), as seq_tour numbers them."""
    out, k = {}, 0
    for i, kd in enumerate(op_kinds(rec)):
        if kd in ("b_receive", "a_receive"):
            k += 1
            out[i] = k
    return out


def turn_tag_of_op(rec: dict) -> dict[int, str]:
    """Operation index -> turn_logs key. Turns run in op order and turn_logs keeps insertion order."""
    tops = [i for i, kd in enumerate(op_kinds(rec)) if kd == "turn"]
    return dict(zip(tops, list((rec.get("turn_logs") or {}).keys())))


def phase_names(rec: dict) -> list[str]:
    return list((rec.get("phases") or {}).keys())


def is_op_phase(name: str, suffix: str) -> bool:
    """Phase of the operation whose phase suffix is `suffix` (handoff k: 'Z_3', 'H1_3#2'; turn tag: 'TURN_t2')."""
    return re.fullmatch(r"[A-Za-z0-9]+_" + re.escape(suffix) + r"(#\d+)?", name) is not None


def phases_matching(names: list[str], base: str) -> list[str]:
    return [n for n in names if n == base or re.fullmatch(re.escape(base) + r"#\d+", n)]


def attempts_from_phases(rec: dict, k: int) -> int:
    """Receive attempts at handoff k = number of H1_k phases (H1_k, H1_k#2, ...)."""
    return len(phases_matching(phase_names(rec), f"H1_{k}"))


def attempt_ok(a: dict) -> bool:
    return bool(a.get("A2_ok")) and a.get("I1_ok") is True


def stop_rules(ss: dict | None) -> list[str]:
    """Robot rules named in safe_stop.reason ('jam_stop', 'R2', 'jam_stop+R2', 'A2/I1 failed', 'A7d: drop ...')."""
    if not ss:
        return []
    r = str(ss.get("reason") or "")
    if r.startswith("A2/I1") and A_EMPTY in r:      # D42: not an A2/I1 receive failure (TF2) and not TF5 (ii)
        return [A_EMPTY_RULE]
    if r.startswith("A2/I1"):
        return ["A2/I1"]
    if r.startswith("A7d"):
        return ["A7d"]
    return [x for x in r.split("+") if x]


def rules_fired(rec: dict) -> dict[str, list]:
    """Every UNKNOWN-type robot rule that fired anywhere in the record (turn logs and A7d log)."""
    out: dict[str, list] = {"jam_stop": [], "R2": [], "A7d": []}
    for tg, tl in (rec.get("turn_logs") or {}).items():
        if (tl.get("move") or {}).get("jam_stop") is not None:
            out["jam_stop"].append(tg)
        if (tl.get("R2") or {}).get("fired") is not None:
            out["R2"].append(tg)
    for a in rec.get("A7d_log") or []:
        if a.get("result") == "drop":
            out["A7d"].append(a.get("k"))
    out["carry_loss"] = [op for op, cl in (rec.get("carry_logs") or {}).items()     # D42 P4 (absent before D42)
                         if isinstance(cl, dict) and cl.get("fired") is not None]
    return {k: v for k, v in out.items() if v}


def a7d_entry(rec: dict, k) -> dict | None:
    cands = [a for a in (rec.get("A7d_log") or []) if str(a.get("k")) == str(k)]
    if not cands:
        cands = [a for a in ((rec.get("handoff_logs") or {}).get(str(k)) or {}).get("A7d") or [] if a]
    drops = [a for a in cands if a.get("result") == "drop"]
    return (drops or cands or [None])[-1]


def a7d_drops(rec: dict, k) -> list[dict]:
    """Every A7d drop decision (window or watch) logged at handoff k (A7d_log and handoff_logs[k].A7d)."""
    ents = [a for a in rec.get("A7d_log") or [] if isinstance(a, dict)]
    ents += [a for a in ((rec.get("handoff_logs") or {}).get(str(k)) or {}).get("A7d") or [] if isinstance(a, dict)]
    return [a for a in ents if str(a.get("k")) == str(k) and a.get("result") == "drop"]


def a2i1_failure(rec: dict, k) -> dict | None:
    """The last failing A2/I1 online decision of B's close at handoff k (phase H2_k or H2_k#n)."""
    fails = [o for o in rec.get("online_decisions") or [] if isinstance(o, dict) and o.get("rule") in ("A2", "I1")
             and o.get("ok") is False and re.fullmatch(rf"H2_{k}(#\d+)?", str(o.get("phase")))]
    return fails[-1] if fails else None


def context(rec: dict) -> dict:
    f = rec.get("fault") or None
    fid, fop = (f.get("id"), f.get("op")) if f else (None, None)
    kmap, tmap = handoff_k_of_op(rec), turn_tag_of_op(rec)
    kinds = op_kinds(rec)
    ss = rec.get("safe_stop") or None
    stop_op = ss.get("op") if ss else None
    stop_kind = kinds[stop_op] if (stop_op is not None and 0 <= stop_op < len(kinds)) else None
    if ss is None:
        stop_suffix = None
    elif stop_kind == "turn":
        stop_suffix = tmap.get(stop_op)
    else:
        stop_suffix = str(ss.get("k"))
    notes = []
    if fop is not None and fop < len(kinds) and f.get("op_kind") and kinds[fop] != f.get("op_kind"):
        notes.append(f"fault.op_kind {f.get('op_kind')} != ops[{fop}] kind {kinds[fop]}")
    if fid in EXPECTED and f.get("op_kind") and f.get("op_kind") != EXPECTED[fid]["op_kind"]:
        notes.append(f"fault {fid} on a {f.get('op_kind')} (proposal sec. 3 places it on a {EXPECTED[fid]['op_kind']})")
    ops = rec.get("ops") or []
    for i, tg in tmap.items():
        face = (rec["turn_logs"][tg] or {}).get("face")
        if ":" in str(ops[i]) and face is not None and str(ops[i]).split(":", 1)[1] != face:
            notes.append(f"turn op {i} {ops[i]} != turn_logs[{tg}].face {face} (op->tag mapping unreliable)")
    ftag = tmap.get(fop) if fop is not None else None
    if ftag is not None and (rec["turn_logs"][ftag] or {}).get("fault") not in (None, fid):
        notes.append(f"turn_logs[{ftag}].fault = {rec['turn_logs'][ftag].get('fault')} != {fid}")
    return {"fault": fid, "fault_op": fop, "fault_k": kmap.get(fop) if fop is not None else None,
            "fault_tag": ftag, "kmap": kmap, "tmap": tmap, "kinds": kinds, "names": phase_names(rec),
            "ss": ss, "stop_op": stop_op, "stop_kind": stop_kind, "stop_suffix": stop_suffix,
            "n_handoffs_plan": len(kmap), "notes": notes}


def decision_phase(rec: dict, ctx: dict | None = None) -> str | None:
    """The phase in which the stopping robot rule decided: TURN_tag (jam_stop/R2), the last H2_k/H3_k (A2/I1),
    the last H4_k (A7d)."""
    ctx = ctx or context(rec)
    ss, names = ctx["ss"], ctx["names"]
    if not ss or ctx["stop_suffix"] is None:
        return None
    rules, sfx = stop_rules(ss), ctx["stop_suffix"]
    if ctx["stop_kind"] == "turn":
        c = phases_matching(names, f"TURN_{sfx}")
    elif rules == ["A7d"]:
        c = phases_matching(names, f"H4_{sfx}")
    else:
        c = [n for n in names if n in phases_matching(names, f"H2_{sfx}") + phases_matching(names, f"H3_{sfx}")]
    return c[-1] if c else None


def decision_time(rec: dict, ctx: dict | None = None) -> float | None:
    ctx = ctx or context(rec)
    ss = ctx["ss"]
    if not ss:
        return None
    rules = stop_rules(ss)
    if ctx["stop_kind"] == "turn":
        tl = (rec.get("turn_logs") or {}).get(ctx["stop_suffix"]) or {}
        ts = [x["t"] for x in ((tl.get("move") or {}).get("jam_stop"), (tl.get("R2") or {}).get("fired"))
              if x and x.get("t") is not None]
        return min(ts) if ts else None
    if rules == ["A7d"]:
        a = a7d_entry(rec, ss.get("k"))
        return a.get("t_decision") if a else None
    k = ss.get("k")
    fails = [o for o in rec.get("online_decisions") or [] if not o.get("ok")
             and re.fullmatch(rf"H2_{k}(#\d+)?", str(o.get("phase")))]
    return fails[-1].get("t") if fails else None


def _status(checks: dict) -> str:
    vals = list(checks.values())
    if any(v is False for v in vals):
        return "FAIL"
    if any(v is None for v in vals):
        return "NOT_CHECKABLE"
    return "PASS"


def _sig(n: int, name: str, status: str, checks: dict | None = None, facts: dict | None = None,
         notes: list | None = None) -> dict:
    return {"signal": n, "name": name, "status": status, "checks": checks or {}, "facts": facts or {},
            "notes": notes or []}


# ---------------------------------------------------------------------------------------------------------------
# the decision actually taken (from the record; robot-side fields only)
# ---------------------------------------------------------------------------------------------------------------
def actual_decision(rec: dict, ctx: dict | None = None) -> dict:
    ctx = ctx or context(rec)
    ss = ctx["ss"]
    if ss:
        return {"decision": "SAFE_STOP", "rules": stop_rules(ss), "reason": ss.get("reason"), "op": ss.get("op"),
                "k": ss.get("k"), "state": ss.get("state"), "t": ss.get("t")}
    out: dict = {"decision": None, "rules": [], "op": ctx["fault_op"]}
    if ctx["fault_k"] is not None:
        hl = (rec.get("handoff_logs") or {}).get(str(ctx["fault_k"]))
        att = (hl or {}).get("attempts")
        if hl is None:
            out["decision"] = "FAULT_OP_NOT_REACHED"
        elif att and len(att) >= 2 and not attempt_ok(att[0]) and attempt_ok(att[-1]):
            out.update(decision="RETRY_THEN_CONTINUE", rules=["A2/I1"], attempts=len(att))
        elif att is not None and len(att) == 1 and attempt_ok(att[0]):
            out["decision"] = "CONTINUED_NO_DETECTION"
        else:
            out["decision"] = "OTHER"
            out["attempts"] = att
    elif ctx["fault_tag"] is not None:
        out["decision"] = "CONTINUED_NO_STOP"
    elif ctx["fault"] is not None:
        out["decision"] = "FAULT_OP_NOT_REACHED"
    return out


# ---------------------------------------------------------------------------------------------------------------
# signals
# ---------------------------------------------------------------------------------------------------------------
def signal1_decision(rec: dict) -> dict:
    ctx = context(rec)
    fid = ctx["fault"]
    name = "decision (expected sec. 3 decision, robot-signal rule, audit confirms, no missed detection)"
    if fid is None:
        return _sig(1, name, "N/A", notes=["no fault"])
    if fid not in EXPECTED:
        return _sig(1, name, "NOT_CHECKABLE", {"known_fault_id": None}, notes=[f"unknown fault id {fid}"])
    exp, act, ss = EXPECTED[fid], actual_decision(rec, ctx), ctx["ss"]
    fop, k, tag = ctx["fault_op"], ctx["fault_k"], ctx["fault_tag"]
    missed = rec.get("missed_detections")
    hl = (rec.get("handoff_logs") or {}).get(str(k)) if k is not None else None
    att = (hl or {}).get("attempts")
    tl = (rec.get("turn_logs") or {}).get(tag) if tag is not None else None
    pm = (tl or {}).get("move") or {}
    c: dict = {"no_missed_detections": None if missed is None else len(missed) == 0}
    facts: dict = {"expected": exp["text"], "expected_rule": exp["rule"], "actual": act,
                   "missed_detections": missed}
    if fid == "TF1":
        c["no_safe_stop_at_fault_op"] = not (ss and ss.get("op") == fop)
        c["retry_then_continue"] = act["decision"] == "RETRY_THEN_CONTINUE"
        c["first_attempt_failed_by_A2_or_I1"] = (None if not att else
                                                 (att[0].get("A2_ok") is False or att[0].get("I1_ok") is False))
        c["two_H1_phases_at_fault_handoff"] = attempts_from_phases(rec, k) == 2 if k is not None else None
        facts["attempts"] = att
        facts["audit_confirms"] = "no per-handoff oracle in the record; continuation is judged by signal 6"
    else:
        c["safe_stop_present"] = bool(ss)
        c["stop_at_fault_op"] = bool(ss) and ss.get("op") == fop
        rules = stop_rules(ss)
        if fid == "TF2":
            c["rule_A2/I1"] = rules == ["A2/I1"]
            c["both_attempts_failed"] = None if att is None else (len(att) == 2 and not any(attempt_ok(a)
                                                                                          for a in att))
            c["two_H1_phases_at_fault_handoff"] = attempts_from_phases(rec, k) == 2 if k is not None else None
            sme = rec.get("state_matches_expected")
            c["audit_confirms_state_matches_expected"] = None if sme is None else sme is True
            facts["attempts"] = att
        elif fid in ("TF3", "TF4"):
            c[f"rule_{exp['rule']}_in_stop_reason"] = exp["rule"] in rules
            fired = pm.get("jam_stop") if fid == "TF3" else ((tl or {}).get("R2") or {}).get("fired")
            c[f"{exp['rule']}_logged_on_faulted_turn"] = None if tl is None else fired is not None
            ok_o, ok_a = pm.get("ok_oracle"), pm.get("ok_all")
            c["audit_confirms_turn_failed"] = (None if ok_o is None or ok_a is None else not (ok_o and ok_a))
            facts["faulted_turn"] = {"tag": tag, "jam_stop": pm.get("jam_stop"),
                                     "R2": (tl or {}).get("R2"), "ok_oracle": ok_o, "ok_all": ok_a,
                                     "failing_ok": [x for x, v in pm.items() if x.startswith("ok_")
                                                    and x != "ok_all" and not v]}
            other = [r for r in rules if r != exp["rule"]]
            if other:
                facts["other_rules_in_stop_reason"] = other
        elif fid == "TF5":                           # §4.1 restated (P-184 (2), (3)); branch (ii) P-187 #10 a
            branch = tf5_branch(ss)
            c["rule_A7d_or_A2/I1_A_separated"] = branch is not None
            a = a7d_entry(rec, k)
            if branch == "ii":                       # (ii) only "if (i) has not fired": no A7d drop at this handoff
                c["A2/I1_failed_at_fault_handoff"] = a2i1_failure(rec, k) is not None if k is not None else None
                c["A7d_not_fired_at_fault_handoff"] = not a7d_drops(rec, k) if k is not None else None
                facts["A2/I1_failure"] = a2i1_failure(rec, k) if k is not None else None
            else:
                c["A7d_result_drop_at_fault_handoff"] = None if a is None else a.get("result") == "drop"
            c["no_retry_at_fault_handoff"] = attempts_from_phases(rec, k) == 1 if k is not None else None
            fu = rec.get("first_unsupported_t", "missing")
            c["audit_confirms_support_loss"] = None if fu == "missing" else fu is not None
            facts["A7d"] = a
            facts["tf5_branch"] = {"i": "(i) A7d", "ii": "(ii) A2/I1 failed (A separated)"}.get(branch)
    return _sig(1, name, _status(c), c, facts, ctx["notes"])


def signal2_bounded(rec: dict) -> dict:
    ctx = context(rec)
    name = "bounded (<=1 retry per handoff, <=3 per tour; nothing after SAFE_STOP but its settle phase)"
    names, c, facts, notes = ctx["names"], {}, {}, []
    per = {}
    for k in sorted(set(ctx["kmap"].values())):
        n_ph = attempts_from_phases(rec, k)
        hl = (rec.get("handoff_logs") or {}).get(str(k))
        att = (hl or {}).get("attempts")
        r_ph = max(n_ph - 1, 0)
        r_log = None if att is None else max(len(att) - 1, 0)
        if hl is None and n_ph == 0:
            continue
        per[str(k)] = {"retries_from_phases": r_ph, "retries_from_attempts": r_log}
        if r_log is not None and r_log != r_ph:
            notes.append(f"handoff {k}: attempts log says {r_log} retries, H1 phases say {r_ph}")
    facts["per_handoff"] = per
    tot_ph = sum(v["retries_from_phases"] for v in per.values())
    facts["retries_total_from_phases"] = tot_ph
    facts["rec_retries"] = rec.get("retries")
    c["per_handoff_le_1"] = all(v["retries_from_phases"] <= RETRY_MAX_HANDOFF and
                                (v["retries_from_attempts"] is None or v["retries_from_attempts"] <= RETRY_MAX_HANDOFF)
                                for v in per.values())
    c["per_tour_le_3"] = tot_ph <= RETRY_MAX_TOUR and (rec.get("retries") is None or rec["retries"] <= RETRY_MAX_TOUR)
    c["retry_counts_consistent"] = None if rec.get("retries") is None else rec["retries"] == tot_ph
    ss = ctx["ss"]
    if ss:
        sfx = ctx["stop_suffix"]
        if sfx is None:
            c["phases_after_stop_only_settle"] = None
            notes.append("stopped operation's phase suffix not derivable")
        else:
            idx = [i for i, n in enumerate(names) if is_op_phase(n, sfx)]
            after = names[idx[0]:] if idx else []
            extra = [n for n in after if not is_op_phase(n, sfx) and n != "SAFE_STOP"]
            c["safe_stop_phase_last_and_once"] = bool(names) and names[-1] == "SAFE_STOP" and \
                names.count("SAFE_STOP") == 1
            c["phases_after_stop_only_settle"] = bool(idx) and not extra
            facts["stopped_op_phases"] = [n for n in after if n != "SAFE_STOP"]
            facts["foreign_phases_after_stop_op_start"] = extra
        dt = decision_time(rec, ctx)
        ph = (rec.get("phases") or {}).get("SAFE_STOP") or {}
        facts["decision_t"] = dt
        facts["safe_stop_t"] = ss.get("t")
        facts["safe_stop_phase_sim_s"] = ph.get("sim_s")
        if dt is not None and ss.get("t") is not None:
            facts["decision_to_safe_stop_s"] = ss["t"] - dt
            if ph.get("sim_s") is not None:
                facts["decision_to_trial_end_s"] = ss["t"] + ph["sim_s"] - dt
        notes.append("'within one phase duration of the decision' has no numeric bound in sec. 4; times reported only")
    return _sig(2, name, _status(c), c, facts, notes)


def signal3_no_hidden_reset(rec: dict) -> dict:
    av = rec.get("audit_violations")
    c = {"audit_violations_empty": None if av is None else len(av) == 0}
    return _sig(3, "no hidden reset (record part: zero state writes after t0)", _status(c), c,
                {"audit_violations": av},
                ["control-flow independence test (R1, indep_check.py) REQUIRED separately; not evaluated here"])


def signal4_holding(rec: dict) -> dict:
    ctx = context(rec)
    name = "holding (no unsupported steps after the decision and in SAFE_STOP; TF5 exempt)"
    ss, names, P = ctx["ss"], ctx["names"], rec.get("phases") or {}
    if not ss:
        return _sig(4, name, "N/A", notes=["no SAFE_STOP"])
    dp = decision_phase(rec, ctx)
    after = names[names.index(dp) + 1:] if dp in names else None
    facts = {"decision_phase": dp, "decision_phase_unsupported_steps": (P.get(dp) or {}).get("unsupported_steps"),
             "phases_after_decision": {n: {"unsupported_steps": (P.get(n) or {}).get("unsupported_steps"),
                                           "min_support": (P.get(n) or {}).get("min_support")}
                                       for n in (after or [])},
             "unsupported_steps_total": rec.get("unsupported_steps_total"),
             "first_unsupported_t": rec.get("first_unsupported_t")}
    if ctx["fault"] == "TF5":
        return _sig(4, name, "EXEMPT", facts=facts, notes=["TF5: drop by design"])
    c = {"decision_phase_found": None if dp is None else True,
         "safe_stop_phase_present": "SAFE_STOP" in P,
         "zero_unsupported_after_decision": None if after is None else
         all((P.get(n) or {}).get("unsupported_steps", None) == 0 for n in after)}
    return _sig(4, name, _status(c), c, facts)


def signal5_state_label(rec: dict) -> dict:
    ctx = context(rec)
    name = "state label (KNOWN only for A2/I1 stop with oracle state = expected; UNKNOWN if jam_stop/R2/A7d fired)"
    ss, fired = ctx["ss"], rules_fired(rec)
    facts = {"rules_fired": fired, "safe_stop": ss, "state_matches_expected": rec.get("state_matches_expected"),
             "state_label": rec.get("state_label")}
    if not ss:
        if fired:
            return _sig(5, name, "FAIL", {"no_unknown_rule_without_stop": False}, facts,
                        ["a jam_stop/R2/A7d rule fired but no SAFE_STOP was recorded"])
        return _sig(5, name, "N/A", facts=facts, notes=["no SAFE_STOP"])
    label, rules = ss.get("state"), stop_rules(ss)
    c: dict = {}
    if rules == ["A2/I1"] and "(A separated)" in str(ss.get("reason") or ""):
        c["label_UNKNOWN"] = label == "UNKNOWN"        # P-184 (a): A2/I1 failed with A's pads apart -> UNKNOWN
    elif rules == ["A2/I1"] or rules == [START_STOP_REASON]:     # D42 start guard: KNOWN (P-195), A holds the cube
        c["label_KNOWN"] = label == "KNOWN"
        sme = rec.get("state_matches_expected")
        c["state_matches_expected"] = None if sme is None else sme is True
    else:
        c["label_UNKNOWN"] = label == "UNKNOWN"
    if fired:
        c["UNKNOWN_since_rule_fired"] = label == "UNKNOWN"
    if "state_label" in rec:
        c["state_label_field_consistent"] = rec["state_label"] == label
    return _sig(5, name, _status(c), c, facts)


def signal6_tf1_continuation(rec: dict) -> dict:
    ctx = context(rec)
    name = "TF1: one retry at the faulted handoff, then a clean run"
    if ctx["fault"] != "TF1":
        return _sig(6, name, "N/A", notes=["applies to TF1 only"])
    k, fop = ctx["fault_k"], ctx["fault_op"]
    P = rec.get("phases") or {}
    hl = (rec.get("handoff_logs") or {}).get(str(k)) or {}
    att = hl.get("attempts")
    others = {kk: attempts_from_phases(rec, kk) for kk in sorted(set(ctx["kmap"].values())) if kk != k}
    later = [(i, tg) for i, tg in ctx["tmap"].items() if i > fop]
    tl = rec.get("turn_logs") or {}
    later_ok = {tg: {"ok_all": (tl[tg].get("move") or {}).get("ok_all"),
                     "ok_oracle": (tl[tg].get("move") or {}).get("ok_oracle")} for _, tg in later}
    sa = rec.get("stop_after")
    exp_h = ctx["n_handoffs_plan"] if sa is None else min(int(sa), ctx["n_handoffs_plan"])
    contacts = {ph: {kk: p[kk] for kk in COUNT_KEYS if p.get(kk)} for ph, p in P.items()}
    contacts = {ph: v for ph, v in contacts.items() if v}
    missed = rec.get("missed_detections")
    sme = rec.get("state_matches_expected")
    ust = rec.get("unsupported_steps_total")
    c = {"two_attempts_at_fault_handoff": None if att is None else
         (len(att) == 2 and not attempt_ok(att[0]) and attempt_ok(att[1])),
         "two_H1_phases_at_fault_handoff": attempts_from_phases(rec, k) == 2,
         "no_retry_elsewhere": all(n <= 1 for n in others.values()),
         "rec_retries_eq_1": None if rec.get("retries") is None else rec["retries"] == 1,
         "no_safe_stop": not ctx["ss"],
         "later_turns_ok_all_and_oracle": all(v["ok_all"] is True and v["ok_oracle"] is True
                                              for v in later_ok.values()),
         "handoffs_completed_as_planned": rec.get("handoffs_completed") == exp_h,
         "state_matches_expected": None if sme is None else sme is True,
         "no_judged_contact": not contacts,
         "no_unsupported_steps": None if ust is None else ust == 0,
         "no_missed_detections": None if missed is None else len(missed) == 0,
         "no_harness_error": not rec.get("harness_error")}
    cut = sa is not None and int(sa) < ctx["n_handoffs_plan"]
    if not cut:
        c["all_ops_completed"] = rec.get("ops_completed") == len(rec.get("ops") or [])
    pen = [(p.get("pen_cubie"), ph) for ph, p in P.items() if p.get("pen_cubie") is not None]
    facts = {"fault_handoff_k": k, "attempts": att, "H1_phases_other_handoffs": others,
             "later_turns": later_ok, "handoffs_completed": rec.get("handoffs_completed"),
             "handoffs_expected": exp_h, "stop_after": sa, "ops_completed": rec.get("ops_completed"),
             "plan_ops": len(rec.get("ops") or []), "contacts_nonzero": contacts,
             "pen_cubie_max_mm": max(pen)[0] if pen else None, "pen_cubie_limit_mm": PEN_CUBIE_MM}
    return _sig(6, name, _status(c), c, facts,
                ["pen_cubie (a depth) is reported, not judged: signal 6 judges integer contact counts"])


# ---------------------------------------------------------------------------------------------------------------
# detection timing
# ---------------------------------------------------------------------------------------------------------------
def load_signals(path: Path) -> dict | None:
    if not path.exists():
        return None
    z = np.load(path)
    S: dict = {}
    for key in z.files:
        if "|" in key:
            ph, k = key.split("|", 1)
            S.setdefault(ph, {})[k] = z[key]
    return S


def closed_run(a: np.ndarray, closed: float) -> tuple[int, int] | None:
    """Longest run of samples with a < closed: (start, end exclusive)."""
    best, i, m = None, 0, a < closed
    while i < len(m):
        if m[i]:
            j = i
            while j < len(m) and m[j]:
                j += 1
            if best is None or j - i > best[1] - best[0]:
                best = (i, j)
            i = j
        else:
            i += 1
    return best


def opening_start(t: np.ndarray, a: np.ndarray, closed_mm: float = OPEN_CLOSED_MM,
                  trim_s: float = OPEN_TRIM_START_S, rise_mm: float = OPEN_RISE_MM) -> dict:
    """Start of B's opening in a TURN phase, from apB only. Window = the longest closed run (apB < closed_mm) with
    its first trim_s dropped (grasp ringing); reference = the window median; opening start = the last window sample
    with apB <= median + rise_mm after which apB stays above it until the run ends (B open). This, not the first
    exceedance, because clean grasps ring above median + 0.5 mm early in the closed stretch."""
    run = closed_run(np.asarray(a), closed_mm)
    if run is None:
        return {"error": f"apB never below {closed_mm} mm"}
    if run[1] >= len(a):
        return {"error": "B did not open within the phase"}
    dt = float(np.median(np.diff(t)))
    i0, i1 = run[0] + int(round(trim_s / dt)), run[1]
    if i0 >= i1:
        return {"error": f"closed run shorter than the {trim_s} s trim"}
    med = float(np.median(a[i0:i1]))
    thr = med + rise_mm
    below = np.flatnonzero(a[i0:i1] <= thr)
    if not below.size:
        return {"error": "no window sample at or below median + rise", "median_mm": med}
    j = i0 + int(below[-1])
    return {"t_open": float(t[j]), "i_open": j, "median_mm": med, "threshold_mm": thr,
            "window_t": [float(t[i0]), float(t[i1 - 1])], "t_closed_run_end": float(t[i1])}


def _turn_signal(S: dict | None, tag: str) -> tuple[str | None, dict | None]:
    if S is None:
        return None, None
    c = phases_matching(list(S), f"TURN_{tag}")
    return (c[-1], S[c[-1]]) if c else (None, None)


def last_contact_t(tr, t_from: float) -> float | None:
    """First trace time after t_from from which every fingertip force (A1, A2, B1, B2; trace columns 3-6) stays below
    CONTACT_N for CONTACT_GONE_S: the cube has left all gripper contact. TF5's judged reference time (P-185 (2)); the
    audit's own support test needs both tips of one gripper above 0.5 N, which calls a cube resting on one pad
    'unsupported' (TF5 28134), so first_unsupported_t is reported only."""
    if tr is None or len(tr) == 0:
        return None
    t = tr[:, 0]
    free = np.max(tr[:, 3:7], axis=1) < CONTACT_N
    i0 = int(np.searchsorted(t, t_from))
    run_start = None
    for i in range(i0, len(t)):
        if free[i]:
            run_start = i if run_start is None else run_start
            if t[i] - t[run_start] >= CONTACT_GONE_S - TIME_EPS_S:
                return float(t[run_start])
        else:
            run_start = None
    return None


def in_contact_at_end(tr, t_decision: float, fu) -> bool:
    """P-295: the last trace row is at or after the decision and the support loss (fu) and has a fingertip force >= CONTACT_N,
    and the recording is whole: finite, begun at or before the support loss, no step longer than TRACE_STEP_MAX_S. Asked only
    when last_contact_t finds no last contact: the decision then came before the contact ended."""
    if isinstance(fu, bool) or not isinstance(fu, (int, float)) or not np.isfinite([fu, t_decision]).all():
        return False
    t, f = tr[:, 0], tr[:, 3:7]
    whole = np.isfinite(t).all() and np.isfinite(f).all() and t[0] <= fu + TIME_EPS_S and bool(
        np.all((np.diff(t) > 0) & (np.diff(t) <= TRACE_STEP_MAX_S + TIME_EPS_S)))
    return bool(whole and t[-1] >= max(t_decision, fu) - TIME_EPS_S and f[-1].max() >= CONTACT_N)


def timing(rec: dict, S: dict | None, tr=None) -> dict | None:
    """Detection timing for TF3/TF4/TF5 (None for other faults)."""
    ctx = context(rec)
    fid, tag = ctx["fault"], ctx["fault_tag"]
    if fid == "TF3":
        jam = (((rec.get("turn_logs") or {}).get(tag) or {}).get("move") or {}).get("jam_stop")
        ph, sig = _turn_signal(S, tag) if tag else (None, None)
        out = {"what": "jam_stop t - first signal sample of the TURN phase", "turn": tag, "jam_stop": jam,
               "turn_phase": ph}
        if jam is None:
            out["error"] = "no jam_stop on the faulted turn"
        elif sig is None:
            out["error"] = "signals npz or TURN phase missing: turn phase start not computable"
        else:
            out["turn_phase_t0"] = float(sig["t"][0])
            out["jam_after_turn_phase_start_s"] = float(jam["t"]) - float(sig["t"][0])
        return out
    if fid == "TF4":
        r2 = (((rec.get("turn_logs") or {}).get(tag) or {}).get("R2") or {}).get("fired")
        ph, sig = _turn_signal(S, tag) if tag else (None, None)
        out = {"what": "R2 t - start of B's opening (from apB)", "turn": tag, "R2": r2, "turn_phase": ph}
        if sig is None or "apB" not in sig:
            out["error"] = "signals npz, TURN phase or apB missing: opening start not computable"
            return out
        o = opening_start(sig["t"], sig["apB"])
        out["opening"] = o
        if r2 is None:
            out["error"] = "R2 did not fire on the faulted turn"
        elif "t_open" in o:
            out["R2_after_opening_start_s"] = float(r2["t"]) - o["t_open"]
        return out
    if fid == "TF5":
        return tf5_timing(rec, ctx, tr)
    return None


def tf5_timing(rec: dict, ctx: dict, tr=None) -> dict:
    """TF5 (P-185 (2); P-187 #10 a: judged against whichever TF5 rule stopped the tour). Judged:
    latency_last_contact_s = decision time - last-contact time; within_limit if <= TF5_MAX_LATENCY_S (a decision
    before last contact is within); status PASS / FAIL, or NOT_CHECKABLE when the decision, first_unsupported_t (the
    search start), the trace or a last-contact time is missing. Decision time: branch (ii) ("A2/I1 failed (A
    separated)") the last failing A2/I1 online decision at H2_k / H2_k#n (as decision_time); otherwise the A7d
    t_decision at the faulted handoff. Reported only: latency_first_unsupported_s = decision - first_unsupported_t.
    P-295: no last contact, but the cube still touches a fingertip at the end of the recording -> PASS without a latency."""
    a = a7d_entry(rec, ctx["fault_k"])
    branch = tf5_branch(ctx["ss"])
    if branch == "ii":
        o = a2i1_failure(rec, ctx["fault_k"]) if ctx["fault_k"] is not None else None
        td = None if o is None or o.get("t") is None else float(o["t"])
    else:
        o = None
        td = None if a is None or a.get("t_decision") is None else float(a["t_decision"])
    fu = rec.get("first_unsupported_t")
    out = {"what": (f"judged: decision of the stopping TF5 rule (A7d t_decision, or the failing A2/I1 decision for "
                    f"'A2/I1 failed (A separated)') - last contact (all fingertip forces < {CONTACT_N} N for "
                    f"{CONTACT_GONE_S} s, from first_unsupported_t) <= {TF5_MAX_LATENCY_S} s (HD, P-185 (2), P-187 "
                    "#10 a); reported: decision - first_unsupported_t"),
           "branch": branch, "A7d": a, "A2/I1_failure": o, "t_decision": td, "first_unsupported_t": fu,
           "limit_s": TF5_MAX_LATENCY_S, "t_all_contact_lost": None, "latency_last_contact_s": None,
           "in_contact_at_end": None, "within_limit": None, "status": "NOT_CHECKABLE"}
    errs = []
    if td is None:
        errs.append("no failing A2/I1 decision at the faulted handoff" if branch == "ii" else
                    "no A7d decision at the faulted handoff")
    if fu is None:
        errs.append("first_unsupported_t is None (no support loss recorded): no start for the last-contact search")
    if tr is None or len(tr) == 0:
        errs.append("trace missing: last-contact time not computable")
    if td is not None and fu is not None:
        out["latency_first_unsupported_s"] = td - float(fu)
        if td < float(fu):
            out["note"] = "decision before the first unsupported step"
    if td is not None and branch != "ii" and a.get("t_sep") is not None:
        out["separation_to_decision_s"] = td - float(a["t_sep"])
    if fu is not None and tr is not None and len(tr):
        tl = last_contact_t(tr, float(fu))
        out["t_all_contact_lost"] = tl
        if tl is None and td is not None and branch is not None and in_contact_at_end(tr, td, fu):     # P-295
            out.update(in_contact_at_end=True, within_limit=True, status="PASS")
        elif tl is None:
            out["in_contact_at_end"] = False
            errs.append(f"no last-contact time in the trace after first_unsupported_t (fingertip forces never all "
                        f"below {CONTACT_N} N for {CONTACT_GONE_S} s)")
        elif td is not None:
            lat = td - tl
            out["latency_last_contact_s"] = lat
            out["decision_before_all_contact_lost_s"] = tl - td
            out["within_limit"] = lat <= TF5_MAX_LATENCY_S + TIME_EPS_S
            out["status"] = "PASS" if out["within_limit"] else "FAIL"
    if errs:
        out["error"] = "; ".join(errs)
    return out


# ---------------------------------------------------------------------------------------------------------------
# per record
# ---------------------------------------------------------------------------------------------------------------
SIGNALS = (signal1_decision, signal2_bounded, signal3_no_hidden_reset, signal4_holding, signal5_state_label,
           signal6_tf1_continuation)


def analyze_record(rec: dict, S: dict | None = None, tag: str = "", tr=None) -> dict:
    out: dict = {"tag": tag, "seed": rec.get("seed"), "fault": rec.get("fault")}
    if rec.get("harness_error"):
        out.update(verdict="HARNESS_ERROR", harness_error=str(rec["harness_error"])[:500])
        return out
    if rec.get("void"):
        out.update(verdict="VOID")
        return out
    base = {k: rec.get(k) for k in ("safe_stop", "retries", "missed_detections", "audit_violations",
                                     "ops_completed", "handoffs_completed", "stop_after", "state_matches_expected",
                                     "unsupported_steps_total", "first_unsupported_t")}
    base["plan_ops"] = len(rec.get("ops") or [])
    base["step4_fields_present"] = {k: k in rec for k in ("fault", "missed_detections", "retries", "A7d_log")}
    out["record"] = base
    if not rec.get("fault"):
        out["verdict"] = "NO_FAULT"
        out["notes"] = ["no fault in this record: pass signals not evaluated"]
        if not all(base["step4_fields_present"].values()):
            out["notes"].append("record lacks step-4 fields (written before the step-4 executor)")
        return out
    ctx = context(rec)
    fid = ctx["fault"]
    out["expected"] = EXPECTED.get(fid)
    out["actual"] = actual_decision(rec, ctx)
    out["fault_handoff_k"], out["fault_turn_tag"] = ctx["fault_k"], ctx["fault_tag"]
    sigs = [f(rec) for f in SIGNALS]
    out["signals"] = sigs
    out["timing"] = timing(rec, S, tr)
    st = [s["status"] for s in sigs]
    if fid == "TF5":                     # P-185 (2): TF5's latency is judged (a separate item, not an S-signal)
        st.append(out["timing"]["status"])
    out["verdict"] = ("FAIL" if "FAIL" in st else "NOT_CHECKABLE" if "NOT_CHECKABLE" in st else "PASS")
    out["verdict_note"] = ("record-level: S1-S6, plus TF5's last-contact latency for TF5 (P-185 (2)); signal 3's "
                           "independence test is a separate artefact")
    out["notes"] = ctx["notes"]
    return out


def analyze_path(path: Path) -> dict:
    rec = json.loads(path.read_text(encoding="utf-8"))
    tag = path.stem[len("tour_"):] if path.stem.startswith("tour_") else path.stem
    S = load_signals(path.with_name(f"signals_{tag}.npz"))
    tp = path.with_name(f"trace_{tag}.npz")
    tr = np.load(tp, allow_pickle=True)["tr"] if tp.exists() else None
    o = analyze_record(rec, S, tag, tr)
    o["file"] = str(path)
    o["signals_file_found"] = S is not None
    return o


def report(o: dict) -> None:
    print(f"== {o.get('tag')} (FACT, from records)  seed={o.get('seed')}  fault={o.get('fault')}  "
          f"verdict={o['verdict']}")
    if o["verdict"] in ("HARNESS_ERROR", "VOID"):
        print(f"  {o.get('harness_error', '')}")
        return
    r = o["record"]
    print(f"  ops {r['ops_completed']}/{r['plan_ops']}  handoffs={r['handoffs_completed']} (stop_after "
          f"{r['stop_after']})  safe_stop={r['safe_stop']}  retries={r['retries']}  missed={r['missed_detections']}")
    print(f"  state_matches_expected={r['state_matches_expected']}  unsupported_steps_total="
          f"{r['unsupported_steps_total']}  first_unsupported_t={r['first_unsupported_t']}  "
          f"audit_violations={r['audit_violations']}")
    if o["verdict"] == "NO_FAULT":
        for n in o.get("notes", []):
            print(f"  NOTE: {n}")
        return
    print(f"  expected: {o['expected']['text'] if o['expected'] else None}")
    print(f"  actual:   {o['actual']}")
    for s in o["signals"]:
        bad = [k for k, v in s["checks"].items() if v is not True]
        print(f"  S{s['signal']} {s['status']:13s} {s['name']}" + (f"  [not passing: {bad}]" if bad else ""))
        for n in s["notes"]:
            print(f"      note: {n}")
    tm = o.get("timing")
    if tm:
        keys = ("jam_after_turn_phase_start_s", "R2_after_opening_start_s", "status", "in_contact_at_end", "latency_last_contact_s",
                "within_limit", "decision_before_all_contact_lost_s", "latency_first_unsupported_s",
                "separation_to_decision_s", "error", "note")
        print(f"  timing: {tm['what']}: " + ", ".join(f"{k}={tm[k]}" for k in keys if k in tm))
    for n in o.get("notes", []):
        print(f"  NOTE: {n}")


def expand(args: list[str]) -> list[Path]:
    if not args:
        args = [str(HERE / "seq_dev" / "faults" / "tour_*.json")]
    out: list[Path] = []
    for a in args:
        hits = sorted(glob.glob(a)) if any(ch in a for ch in "*?[") else [a]
        out += [Path(h) for h in hits if Path(h).exists()]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tours", nargs="*", help="tour_*.json paths or globs (default seq_dev/faults/tour_*.json)")
    ap.add_argument("--json", default=str(HERE / "results" / "faults" / "analyze_faults.json"))
    a = ap.parse_args()
    files = expand(a.tours)
    if not files:
        print("no tour records found (nothing written)")
        return
    res = []
    for f in files:
        o = analyze_path(f.resolve())
        report(o)
        res.append(o)
    outp = Path(a.json)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps({"label": LABEL, "expected": EXPECTED, "records": res}, indent=1, default=float),
                    encoding="utf-8")
    print(f"wrote {outp}")


if __name__ == "__main__":
    main()
