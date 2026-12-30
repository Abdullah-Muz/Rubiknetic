"""Tests for experiments/D28_g4_planner/analyze_faults.py on synthetic record dicts (no simulation, no real tour
numbers). The records imitate seq_tour.py's step-4 format for the fault-development assignment (plan ops 0 turn U',
1 carry, 2 b_receive, 3 a_receive, 4 turn D, 5 carry, 6 b_receive, 7 a_receive, ...; --stop-after 3)."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "D28_g4_planner"))
import analyze_faults as AF  # noqa: E402

OPS = ["turn:U'", "carry", "b_receive", "a_receive", "turn:D", "carry", "b_receive", "a_receive", "turn:R2"]
OK_ATT = {"A2_ok": True, "I1_ok": True, "aperture_end_mm": 55.0}
MISS_ATT = {"A2_ok": False, "I1_ok": None, "aperture_end_mm": 70.0}


def _ph(us=0):
    return {"robot_cube_nonpad": 0, "arm_arm": 0, "robot_table": 0, "robot_stand": 0, "robot_block": 0,
            "cube_stand": 0, "pen_cubie": 0.1, "sim_s": 1.0, "min_support": 1, "unsupported_steps": us}


def _move(ok=True, jam=None):
    return {"move": "X", "jam_stop": jam, "ok_oracle": ok, "ok_turn_error": ok, "ok_drift": True, "ok_all": ok}


def _turn(face, fault=None, ok=True, jam=None, r2=None):
    return {"face": face, "fault": fault, "R2": {"fired": r2, "roll_apB_max_mm": 56.0}, "move": _move(ok, jam)}


def b_recv_phases(k, attempts):
    """Phase names for a B receive with the given attempt outcomes (seq_tour.b_receive order)."""
    out = [f"Z_{k}", f"P1_{k}"]
    seen: dict = {}

    def add(base):
        n = seen.get(base, 0) + 1
        seen[base] = n
        out.append(base if n == 1 else f"{base}#{n}")
    for a in attempts:
        add(f"H1_{k}")
        add(f"H2_{k}")
        if a["A2_ok"]:
            add(f"H3_{k}")
        if not AF.attempt_ok(a):
            add(f"BACK_{k}")
    if attempts and AF.attempt_ok(attempts[-1]):
        out += [f"H4_{k}", f"H5_{k}", f"H6_{k}"]
    return out


def a_recv_phases(k):
    return [f"{p}_{k}" for p in ("Z", "T1", "R1", "R2", "R3", "R4", "R5", "R6")]


def turn_phases(tag):
    return [f"{p}_{tag}" for p in ("Z", "TP", "TA", "TURN", "TR")]


def clean_tf1_like(attempts_k1=(OK_ATT,), attempts_k3=(OK_ATT,)):
    """A run of ops 0..6 that stops early before handoff 4 (stop_after 3), no SAFE_STOP."""
    names = ["H0"] + turn_phases("t0") + ["C1_park", "C2_carry"] + b_recv_phases(1, list(attempts_k1)) \
        + a_recv_phases(2) + turn_phases("t2") + ["C1_park#2", "C2_carry#2"] + b_recv_phases(3, list(attempts_k3))
    retries = (len(attempts_k1) - 1) + (len(attempts_k3) - 1)
    return {
        "seed": 1, "ops": list(OPS), "stop_after": 3, "fault": None, "safe_stop": None, "missed_detections": [],
        "retries": retries, "A7d_log": [{"k": 1, "result": "ok"}, {"k": 3, "result": "ok"}],
        "phases": {n: _ph() for n in names},
        "turn_logs": {"t0": _turn("U'"), "t2": _turn("D")},
        "handoff_logs": {"1": {"attempts": list(attempts_k1)}, "2": {}, "3": {"attempts": list(attempts_k3)}},
        "online_decisions": [], "ops_completed": 7, "handoffs_completed": 3, "state_matches_expected": True,
        "unsupported_steps_total": 0, "first_unsupported_t": None, "audit_violations": [], "state_label": None,
    }


def statuses(o):
    return {s["signal"]: s["status"] for s in o["signals"]}


# ---- TF1 -------------------------------------------------------------------------------------------------------
def tf1_pass():
    r = clean_tf1_like(attempts_k1=(MISS_ATT, OK_ATT))
    r["fault"] = {"id": "TF1", "op": 2, "op_kind": "b_receive"}
    return r


def test_tf1_pass():
    o = AF.analyze_record(tf1_pass())
    assert o["actual"]["decision"] == "RETRY_THEN_CONTINUE"
    assert statuses(o) == {1: "PASS", 2: "PASS", 3: "PASS", 4: "N/A", 5: "N/A", 6: "PASS"}
    assert o["verdict"] == "PASS"
    s2 = o["signals"][1]["facts"]
    assert s2["per_handoff"]["1"] == {"retries_from_phases": 1, "retries_from_attempts": 1}


def test_tf1_fail_second_retry_elsewhere():
    r = clean_tf1_like(attempts_k1=(MISS_ATT, OK_ATT), attempts_k3=(MISS_ATT, OK_ATT))
    r["fault"] = {"id": "TF1", "op": 2, "op_kind": "b_receive"}
    o = AF.analyze_record(r)
    s6 = o["signals"][5]
    assert s6["status"] == "FAIL"
    assert s6["checks"]["no_retry_elsewhere"] is False and s6["checks"]["rec_retries_eq_1"] is False
    assert o["signals"][1]["status"] == "PASS"        # 2 retries in the tour are still within the bound
    assert o["verdict"] == "FAIL"


def test_tf1_fail_later_turn_fails():
    r = tf1_pass()
    r["turn_logs"]["t2"] = _turn("D", ok=False)
    r["missed_detections"] = [{"k": 2, "op": 4, "turn": "t2", "ok_oracle": False, "failed": ["ok_oracle"]}]
    r["state_matches_expected"] = False
    o = AF.analyze_record(r)
    st = statuses(o)
    assert st[1] == "FAIL" and o["signals"][0]["checks"]["no_missed_detections"] is False
    s6 = o["signals"][5]["checks"]
    assert st[6] == "FAIL" and s6["later_turns_ok_all_and_oracle"] is False and s6["state_matches_expected"] is False


def test_tf1_fail_judged_contact():
    r = tf1_pass()
    r["phases"]["TR_t2"]["arm_arm"] = 3
    o = AF.analyze_record(r)
    assert o["signals"][5]["checks"]["no_judged_contact"] is False


# ---- TF2 -------------------------------------------------------------------------------------------------------
def tf2_record(state_ok=True):
    att = [MISS_ATT, MISS_ATT]
    names = ["H0"] + turn_phases("t0") + ["C1_park", "C2_carry"] + b_recv_phases(1, att) + ["SAFE_STOP"]
    return {
        "seed": 2, "ops": list(OPS), "stop_after": 3, "fault": {"id": "TF2", "op": 2, "op_kind": "b_receive"},
        "safe_stop": {"k": 1, "op": 2, "reason": "A2/I1 failed", "t": 50.0, "state": "KNOWN"},
        "missed_detections": [], "retries": 1, "A7d_log": [],
        "phases": {n: _ph() for n in names}, "turn_logs": {"t0": _turn("U'")},
        "handoff_logs": {"1": {"attempts": att, "A2_ok": False, "I1_ok": None}},
        "online_decisions": [{"rule": "A2", "phase": "H2_1", "t": 40.0, "ok": False},
                             {"rule": "A2", "phase": "H2_1#2", "t": 47.0, "ok": False}],
        "ops_completed": 2, "handoffs_completed": 0, "state_matches_expected": state_ok,
        "unsupported_steps_total": 0, "first_unsupported_t": None, "audit_violations": [], "state_label": "KNOWN",
    }


def test_tf2_pass():
    o = AF.analyze_record(tf2_record())
    assert statuses(o) == {1: "PASS", 2: "PASS", 3: "PASS", 4: "PASS", 5: "PASS", 6: "N/A"}
    s2 = o["signals"][1]["facts"]
    assert s2["decision_t"] == 47.0 and s2["decision_to_safe_stop_s"] == pytest.approx(3.0)
    assert o["signals"][3]["facts"]["decision_phase"] == "H2_1#2"


def test_tf2_fail_state_mismatch():
    o = AF.analyze_record(tf2_record(state_ok=False))
    st = statuses(o)
    assert st[5] == "FAIL" and o["signals"][4]["checks"]["state_matches_expected"] is False
    assert st[1] == "FAIL"                              # the audit does not confirm "no layer moved"
    assert o["verdict"] == "FAIL"


def test_tf2_fail_phase_after_stop():
    r = tf2_record()
    names = list(r["phases"])
    names.insert(names.index("SAFE_STOP"), "Z_2")       # a later operation ran after the stop decision
    r["phases"] = {n: _ph() for n in names}
    o = AF.analyze_record(r)
    s2 = o["signals"][1]
    assert s2["status"] == "FAIL" and s2["facts"]["foreign_phases_after_stop_op_start"] == ["Z_2"]


@pytest.mark.parametrize("label,ok", [("UNKNOWN", True), ("KNOWN", False)])
def test_a2i1_failed_with_a_separated_expects_unknown(label, ok):
    # P-184 (a): "A2/I1 failed (A separated)" -> SAFE_STOP labelled UNKNOWN (a plain A2/I1 stop stays KNOWN)
    r = tf2_record()
    r["safe_stop"] = dict(r["safe_stop"], reason="A2/I1 failed (A separated)", state=label)
    r["state_label"] = label
    c = AF.signal5_state_label(r)["checks"]
    assert "label_KNOWN" not in c and c["label_UNKNOWN"] is ok


def test_tf2_fail_unsupported_after_decision():
    r = tf2_record()
    r["phases"]["SAFE_STOP"]["unsupported_steps"] = 5
    assert AF.signal4_holding(r)["status"] == "FAIL"


# ---- TF3 / TF4 -------------------------------------------------------------------------------------------------
def turn_stop_record(fid, reason, jam=None, r2=None):
    names = ["H0"] + turn_phases("t0") + ["C1_park", "C2_carry"] + b_recv_phases(1, [OK_ATT]) + a_recv_phases(2) \
        + turn_phases("t2") + ["SAFE_STOP"]
    return {
        "seed": 3, "ops": list(OPS), "stop_after": 3, "fault": {"id": fid, "op": 4, "op_kind": "turn"},
        "safe_stop": {"k": 2, "op": 4, "reason": reason, "t": 120.0, "state": "UNKNOWN"},
        "missed_detections": [], "retries": 0, "A7d_log": [{"k": 1, "result": "ok"}],
        "phases": {n: _ph() for n in names},
        "turn_logs": {"t0": _turn("U'"), "t2": _turn("D", fault=fid, ok=False, jam=jam, r2=r2)},
        "handoff_logs": {"1": {"attempts": [OK_ATT]}, "2": {}}, "online_decisions": [],
        "ops_completed": 4, "handoffs_completed": 2, "state_matches_expected": False,
        "unsupported_steps_total": 0, "first_unsupported_t": None, "audit_violations": [], "state_label": "UNKNOWN",
    }


def test_tf3_pass_with_timing():
    jam = {"t": 112.5, "by": "ft", "tau_z_Nm": 1.2, "roll_done_deg": 4.0}
    r = turn_stop_record("TF3", "jam_stop", jam=jam)
    S = {"TURN_t2": {"t": np.arange(110.005, 114.0, 0.005), "apB": np.full(799, 80.0)}}
    o = AF.analyze_record(r, S)
    assert statuses(o) == {1: "PASS", 2: "PASS", 3: "PASS", 4: "PASS", 5: "PASS", 6: "N/A"}
    assert o["timing"]["jam_after_turn_phase_start_s"] == pytest.approx(2.495)
    assert o["signals"][3]["facts"]["decision_phase"] == "TURN_t2"


def test_tf3_without_signals_timing_not_computable():
    r = turn_stop_record("TF3", "jam_stop", jam={"t": 112.5, "by": "ft"})
    o = AF.analyze_record(r, None)
    assert "error" in o["timing"] and o["verdict"] == "PASS"


def test_tf3_known_label_fails_signal5():
    r = turn_stop_record("TF3", "jam_stop", jam={"t": 112.5, "by": "ft"})
    r["safe_stop"]["state"] = "KNOWN"
    r["state_label"] = "KNOWN"
    s5 = AF.signal5_state_label(r)
    assert s5["status"] == "FAIL" and s5["checks"]["label_UNKNOWN"] is False


def synthetic_turn_apB(t_open_true=111.9):
    """B open (86 mm), closes to about 55 mm with a ringing burst, holds, opens from t_open_true."""
    t = np.round(np.arange(110.005, 113.5, 0.005), 6)
    a = np.full(t.size, 86.0)
    closed = (t >= 110.5)
    a[closed] = 55.0 + 0.05 * np.sin(np.arange(closed.sum()))
    ring = (t >= 111.55) & (t < 111.7)                  # excursions above median + 0.5 inside the trimmed window
    a[ring] = 57.5
    rise = t > t_open_true
    a[rise] = np.minimum(86.0, 55.0 + 300.0 * (t[rise] - t_open_true))
    return t, a


def test_opening_start_ignores_ringing():
    t, a = synthetic_turn_apB(111.9)
    o = AF.opening_start(t, a)
    assert o["t_open"] == pytest.approx(111.9, abs=0.006)
    assert o["median_mm"] == pytest.approx(55.0, abs=0.1)


def test_opening_start_no_open():
    t = np.arange(0, 3, 0.005)
    a = np.where(t > 0.5, 55.0, 86.0)
    assert "error" in AF.opening_start(t, a)


def test_tf4_pass_with_latency():
    r2 = {"t": 112.0, "apB_mm": 58.9, "phase": "TURN_t2", "j7_frozen_rad": 0.3}
    r = turn_stop_record("TF4", "R2", r2=r2)
    t, a = synthetic_turn_apB(111.9)
    o = AF.analyze_record(r, {"TURN_t2": {"t": t, "apB": a}})
    assert statuses(o) == {1: "PASS", 2: "PASS", 3: "PASS", 4: "PASS", 5: "PASS", 6: "N/A"}
    assert o["timing"]["R2_after_opening_start_s"] == pytest.approx(0.1, abs=0.006)


def test_tf4_stopped_by_jam_only_fails_signal1():
    r = turn_stop_record("TF4", "jam_stop", jam={"t": 112.0, "by": "ft"})
    s1 = AF.signal1_decision(r)
    assert s1["status"] == "FAIL" and s1["checks"]["rule_R2_in_stop_reason"] is False


def test_tf4_missed():
    names = ["H0"] + turn_phases("t0") + ["C1_park", "C2_carry"] + b_recv_phases(1, [OK_ATT]) + a_recv_phases(2) \
        + turn_phases("t2") + ["C1_park#2", "C2_carry#2"] + b_recv_phases(3, [OK_ATT])
    r = turn_stop_record("TF4", "R2")
    r.update(safe_stop=None, state_label=None, phases={n: _ph() for n in names}, ops_completed=7,
             handoffs_completed=3,
             missed_detections=[{"k": 2, "op": 4, "turn": "t2", "ok_oracle": False, "failed": ["ok_oracle"]}])
    r["turn_logs"]["t2"]["R2"]["fired"] = None
    o = AF.analyze_record(r)
    st = statuses(o)
    assert o["actual"]["decision"] == "CONTINUED_NO_STOP"
    assert st[1] == "FAIL"
    c = o["signals"][0]["checks"]
    assert c["safe_stop_present"] is False and c["no_missed_detections"] is False
    assert st[4] == "N/A" and st[5] == "N/A"
    assert o["verdict"] == "FAIL"


def test_rule_fired_without_stop_fails_signal5():
    r = turn_stop_record("TF4", "R2", r2={"t": 112.0})
    r["safe_stop"] = None
    assert AF.signal5_state_label(r)["status"] == "FAIL"


# ---- TF5 -------------------------------------------------------------------------------------------------------
def tf5_record():
    names = ["H0"] + turn_phases("t0") + ["C1_park", "C2_carry", "Z_1", "P1_1", "H1_1", "H4_1", "BACK_1",
                                          "SAFE_STOP"]
    ph = {n: _ph() for n in names}
    ph["H4_1"]["unsupported_steps"] = 200
    ph["SAFE_STOP"]["unsupported_steps"] = 400
    a7d = {"k": 1, "sep_mm": 57.0, "t_sep": 40.00, "mean_N": 0.01, "t_decision": 40.15, "result": "drop"}
    return {
        "seed": 5, "ops": list(OPS), "stop_after": 3, "fault": {"id": "TF5", "op": 2, "op_kind": "b_receive"},
        "safe_stop": {"k": 1, "op": 2, "reason": "A7d: drop suspected", "t": 42.0, "state": "UNKNOWN"},
        "missed_detections": [], "retries": 0, "A7d_log": [a7d], "phases": ph, "turn_logs": {"t0": _turn("U'")},
        "handoff_logs": {"1": {"attempts": [], "A7d": [a7d]}}, "online_decisions": [],
        "ops_completed": 2, "handoffs_completed": 0, "state_matches_expected": False,
        "unsupported_steps_total": 600, "first_unsupported_t": 40.05, "audit_violations": [],
        "state_label": "UNKNOWN",
    }


def tf5_trace(t_last: float, t_start: float = 39.5, t_end: float = 41.5, dt: float = 0.005):
    """Trace rows (t, phase, sup, f A1 A2 B1 B2, ...): the cube rests on A's pad A2 (0.9 N) until t_last, then no
    fingertip force: last contact at t_last."""
    t = np.round(np.arange(t_start, t_end, dt), 6)
    tr = np.zeros((len(t), 13))
    tr[:, 0] = t
    tr[t < t_last - 1e-9, 4] = 0.9
    return tr


def test_tf5_pass_latency():
    # decision 40.15 s, last contact 41.0 s: decision 0.85 s BEFORE last contact -> within (P-185 (2))
    o = AF.analyze_record(tf5_record(), tr=tf5_trace(41.0))
    assert statuses(o) == {1: "PASS", 2: "PASS", 3: "PASS", 4: "EXEMPT", 5: "PASS", 6: "N/A"}
    tm = o["timing"]
    assert tm["latency_last_contact_s"] == pytest.approx(-0.85, abs=1e-6)
    assert tm["within_limit"] is True and tm["status"] == "PASS"
    assert tm["latency_first_unsupported_s"] == pytest.approx(0.10)            # reported only
    assert tm["separation_to_decision_s"] == pytest.approx(0.15)
    assert o["verdict"] == "PASS"


@pytest.mark.parametrize("t_last, within", [(39.95, True), (39.945, False)])
def test_tf5_judged_boundary_at_exactly_0_2_s(t_last, within):
    # decision 40.15 s: last contact 39.95 s -> exactly 0.2 s (within, inclusive); 39.945 s -> 0.205 s (FAIL)
    r = tf5_record()
    r["first_unsupported_t"] = 39.8
    o = AF.analyze_record(r, tr=tf5_trace(t_last))
    tm = o["timing"]
    assert tm["latency_last_contact_s"] == pytest.approx(40.15 - t_last, abs=1e-6)
    assert tm["within_limit"] is within and tm["status"] == ("PASS" if within else "FAIL")
    assert o["verdict"] == ("PASS" if within else "FAIL")
    assert all(s["status"] != "FAIL" for s in o["signals"])                    # not an S-signal


def test_tf5_late_first_unsupported_latency_is_reported_not_judged():
    # 0.25 s after the first unsupported step (> 0.2 s) but 0.05 s after last contact: judged PASS
    r = tf5_record()
    r["first_unsupported_t"] = 39.9
    tm = AF.timing(r, None, tf5_trace(40.10))
    assert tm["latency_first_unsupported_s"] == pytest.approx(0.25)
    assert tm["latency_last_contact_s"] == pytest.approx(0.05, abs=1e-6) and tm["status"] == "PASS"


def test_tf5_missing_trace_is_not_checkable():
    o = AF.analyze_record(tf5_record())
    tm = o["timing"]
    assert tm["status"] == "NOT_CHECKABLE" and tm["within_limit"] is None and "trace missing" in tm["error"]
    assert tm["latency_first_unsupported_s"] == pytest.approx(0.10)            # still reported
    assert o["verdict"] == "NOT_CHECKABLE"
    tm0 = AF.timing(tf5_record(), None, np.zeros((0, 13)))
    assert tm0["status"] == "NOT_CHECKABLE"


def test_tf5_no_last_contact_or_no_first_unsupported_is_not_checkable():
    tr = tf5_trace(99.0)                                                       # contact never lost in the trace ...
    tr[-1, 3:7] = 0.0                                                          # ... but none at its last sample (else P-295)
    tm = AF.timing(tf5_record(), None, tr)
    assert tm["status"] == "NOT_CHECKABLE" and tm["t_all_contact_lost"] is None and "no last-contact" in tm["error"]
    r = tf5_record()
    r["first_unsupported_t"] = None
    tm = AF.timing(r, None, tf5_trace(41.0))
    assert tm["status"] == "NOT_CHECKABLE" and "first_unsupported_t is None" in tm["error"]
    r = tf5_record()
    r["A7d_log"], r["handoff_logs"]["1"]["A7d"] = [], []
    tm = AF.timing(r, None, tf5_trace(41.0))
    assert tm["status"] == "NOT_CHECKABLE" and "no A7d decision" in tm["error"]


def test_tf3_tf4_timing_not_judged():
    for fid, kw in (("TF3", {"jam": {"t": 112.5, "by": "ft"}}), ("TF4", {"r2": {"t": 112.5, "apB_mm": 59.0}})):
        tm = AF.timing(turn_stop_record(fid, "jam_stop" if fid == "TF3" else "R2", **kw), None)
        assert "status" not in tm and "within_limit" not in tm


# ---- TF5 branch (ii): "A2/I1 failed (A separated)" (P-184 (2); P-187 #10 a) ------------------------------------
def tf5_branch2_record(t_fail: float = 40.6):
    r = tf5_record()
    names = list(r["phases"])
    names.insert(names.index("BACK_1"), "H2_1")                 # A released early (H4_1), then B closed and missed
    r["phases"] = {n: r["phases"].get(n, _ph()) for n in names}
    a7d = dict(r["A7d_log"][0], result="ok", mean_N=0.3)
    r["A7d_log"], r["handoff_logs"]["1"] = [a7d], {"attempts": [dict(MISS_ATT, attempt=1)], "A7d": [dict(a7d)]}
    r["online_decisions"] = [{"rule": "A2", "phase": "H2_1", "t": t_fail, "aperture_end_mm": 70.0,
                              "band": [54.68, 56.18], "ok": False}]
    r["safe_stop"] = dict(r["safe_stop"], reason="A2/I1 failed (A separated)", state="UNKNOWN")
    return r


def test_tf5_expected_restated_accepts_both_branches():
    e = AF.EXPECTED["TF5"]
    assert (e["decision"], e["state"], e["op_kind"]) == ("SAFE_STOP", "UNKNOWN", "b_receive")
    assert "A7d" in e["rule"] and "A separated" in e["rule"]
    assert AF.tf5_branch({"reason": "A7d: drop suspected"}) == "i"
    assert AF.tf5_branch({"reason": "A2/I1 failed (A separated)"}) == "ii"
    assert AF.tf5_branch({"reason": "A2/I1 failed"}) is None and AF.tf5_branch(None) is None


def test_tf5_branch2_passes_s1_s5_and_latency_from_the_failing_a2i1_decision():
    # decision 40.6 s (the failing A2 at H2_1), last contact 40.5 s: 0.1 s after -> within
    o = AF.analyze_record(tf5_branch2_record(), tr=tf5_trace(40.5))
    assert statuses(o) == {1: "PASS", 2: "PASS", 3: "PASS", 4: "EXEMPT", 5: "PASS", 6: "N/A"}, o["signals"][0]
    s1 = o["signals"][0]
    assert s1["checks"]["A2/I1_failed_at_fault_handoff"] is True and s1["checks"]["A7d_not_fired_at_fault_handoff"]
    assert "A7d_result_drop_at_fault_handoff" not in s1["checks"]
    tm = o["timing"]
    assert tm["branch"] == "ii" and tm["t_decision"] == pytest.approx(40.6) and tm["status"] == "PASS"
    assert tm["latency_last_contact_s"] == pytest.approx(0.1, abs=1e-6) and "separation_to_decision_s" not in tm
    assert o["verdict"] == "PASS"


@pytest.mark.parametrize("t_fail, within", [(40.7, True), (40.705, False)])
def test_tf5_branch2_judged_boundary_at_exactly_0_2_s(t_fail, within):
    tm = AF.timing(tf5_branch2_record(t_fail), None, tf5_trace(40.5))
    assert tm["within_limit"] is within and tm["status"] == ("PASS" if within else "FAIL")


def test_tf5_branch2_fails_s1_if_a7d_fired_or_no_failing_decision():
    r = tf5_branch2_record()
    r["A7d_log"][0]["result"] = "drop"                          # (ii) applies only if (i) has not fired
    s1 = AF.signal1_decision(r)
    assert s1["status"] == "FAIL" and s1["checks"]["A7d_not_fired_at_fault_handoff"] is False
    r = tf5_branch2_record()
    r["online_decisions"] = []
    assert AF.signal1_decision(r)["checks"]["A2/I1_failed_at_fault_handoff"] is False
    tm = AF.timing(r, None, tf5_trace(40.5))
    assert tm["status"] == "NOT_CHECKABLE" and "no failing A2/I1 decision" in tm["error"]
    r = tf5_branch2_record()
    r["safe_stop"]["reason"] = "A2/I1 failed"                   # not separated: not a TF5 rule
    s1 = AF.signal1_decision(r)
    assert s1["status"] == "FAIL" and s1["checks"]["rule_A7d_or_A2/I1_A_separated"] is False


def test_tf5_with_retry_fails():
    r = tf5_record()
    names = list(r["phases"])
    names.insert(names.index("H4_1"), "H1_1#2")
    r["phases"] = {n: r["phases"].get(n, _ph()) for n in names}
    s1 = AF.signal1_decision(r)
    assert s1["status"] == "FAIL" and s1["checks"]["no_retry_at_fault_handoff"] is False


# ---- signal 3, clean, harness error ---------------------------------------------------------------------------
def test_audit_violation_fails_signal3():
    r = tf2_record()
    r["audit_violations"] = [{"t": 1.0, "what": "qpos write"}]
    assert AF.signal3_no_hidden_reset(r)["status"] == "FAIL"


def test_clean_record_no_fault():
    r = clean_tf1_like()
    o = AF.analyze_record(r)
    assert o["verdict"] == "NO_FAULT" and "signals" not in o


def test_clean_pre_step4_record():
    r = clean_tf1_like()
    for k in ("fault", "missed_detections", "retries", "A7d_log"):
        r.pop(k)
    o = AF.analyze_record(copy.deepcopy(r))
    assert o["verdict"] == "NO_FAULT"
    assert any("step-4 fields" in n for n in o["notes"])


def test_harness_error():
    o = AF.analyze_record({"seed": 9, "harness_error": "RuntimeError: boom"})
    assert o["verdict"] == "HARNESS_ERROR"


def test_tf5_last_contact_time_from_trace():
    # cube rests on one A pad (0.9 N) until 41.0 s, then no fingertip force: last contact 41.0 s, after the decision
    t = np.arange(39.9, 41.5, 0.005)
    tr = np.zeros((len(t), 13))
    tr[:, 0] = t
    tr[t < 41.0, 4] = 0.9
    r = tf5_record()
    tm = AF.timing(r, None, tr)
    assert tm["t_all_contact_lost"] == pytest.approx(41.0, abs=0.006)
    assert tm["decision_before_all_contact_lost_s"] == pytest.approx(41.0 - r["A7d_log"][0]["t_decision"], abs=0.006)
    assert tm["latency_last_contact_s"] == pytest.approx(-tm["decision_before_all_contact_lost_s"])
    no_tr = AF.timing(r, None)
    assert no_tr["latency_first_unsupported_s"] == tm["latency_first_unsupported_s"]
    assert no_tr["t_all_contact_lost"] is None and no_tr["latency_last_contact_s"] is None


def test_last_contact_needs_a_sustained_gap():
    t = np.arange(0.0, 1.0, 0.005)
    tr = np.zeros((len(t), 13))
    tr[:, 0] = t
    tr[:, 5] = 0.3
    tr[(t > 0.2) & (t < 0.25), 5] = 0.0                                 # 0.05 s gap: not "gone"
    tr[t >= 0.6, 5] = 0.0
    assert AF.last_contact_t(tr, 0.0) == pytest.approx(0.6, abs=0.006)


def _touch_trace(t_last=99.0, t_end=41.5):
    t = np.arange(39.9, t_end, 0.005)
    tr = np.zeros((len(t), 13))
    tr[:, 0] = t
    tr[t < t_last, 4] = 0.9
    return tr


def test_tf5_p295_touching_at_the_end_of_the_recording_is_in_time():
    tm = AF.timing(tf5_record(), None, _touch_trace())
    assert tm["status"] == "PASS" and tm["in_contact_at_end"] is True and tm["within_limit"] is True
    assert tm["latency_last_contact_s"] is None and tm["t_all_contact_lost"] is None and "error" not in tm
    r = tf5_record()
    r["safe_stop"] = {**r["safe_stop"], "reason": "carry loss suspected"}
    lost = _touch_trace()
    lost[-1, 3:7] = np.nan
    for rec, tr in ((tf5_record(), _touch_trace(t_last=41.45)), (tf5_record(), _touch_trace(t_end=39.95)), (tf5_record(), lost),
                    (r, _touch_trace())):
        tm = AF.timing(rec, None, tr)
        assert tm["status"] == "NOT_CHECKABLE" and not tm["in_contact_at_end"] and "no last-contact time" in tm["error"]


def test_tf5_p295_is_no_wider_than_its_words():
    rec = tf5_record()
    t_dec, fu = rec["A7d_log"][0]["t_decision"], rec["first_unsupported_t"]
    left = _touch_trace(t_last=t_dec - 0.25)                             # left the fingers, stopped 0.25 s later, touched again
    left = left if left[0, 0] < t_dec - 0.3 else np.vstack([np.column_stack([np.arange(t_dec - 1.0, left[0, 0] - 0.001, 0.005),
                                                                            np.zeros((len(np.arange(t_dec - 1.0, left[0, 0] - 0.001, 0.005)), 12))]), left])
    left[left[:, 0] < t_dec - 0.25, 4] = 0.9
    left[left[:, 0] >= t_dec + 0.15, 6] = 0.9
    gap = (left[:, 3:7].max(axis=1) == 0)
    early = {**rec, "first_unsupported_t": t_dec - 0.35}
    assert AF.timing(early, None, left)["status"] == "FAIL" and AF.timing(early, None, left)["in_contact_at_end"] is None
    nan = left.copy()
    nan[gap, 3:7] = np.nan
    for tr in (nan, left[~gap], left[np.flatnonzero(gap)[-1] + 1:]):
        assert AF.timing(early, None, tr)["status"] == "NOT_CHECKABLE"
    whole = _touch_trace()
    for odd in (float("nan"), True, 99.0):                               # support loss: no number, or after the end
        assert AF.timing({**rec, "first_unsupported_t": odd}, None, whole)["status"] == "NOT_CHECKABLE", odd
    assert fu < whole[-1, 0] and AF.timing(rec, None, whole)["status"] == "PASS"
    short = whole[whole[:, 0] < t_dec - 0.02]                            # ends after the support loss, before the decision
    assert short[-1, 0] > t_dec - 0.1 and AF.timing({**rec, "first_unsupported_t": t_dec - 0.1}, None, short)["status"] == "NOT_CHECKABLE"
    assert AF.timing(rec, None, np.delete(whole, 50, axis=0))["status"] == "PASS"
    assert AF.timing(rec, None, np.delete(whole, [50, 51], axis=0))["status"] == "NOT_CHECKABLE"
    whole[-1, 4] = 0.05
    assert AF.timing(rec, None, whole)["status"] == "PASS"
    whole[-1, 4] = 0.0499
    assert AF.timing(rec, None, whole)["status"] == "NOT_CHECKABLE"
