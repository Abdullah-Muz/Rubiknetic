"""Tests for experiments/E9_scored_g4/criteria.py (G4 independent per-record criteria; draft §5, §7.5, §8; NOT IN FORCE).

Synthetic records imitate the seq_tour record format (no simulation). Each criterion is shown to pass on a minimal
passing record, to fail when one raw value crosses its limit, and to ignore the stored ok_* flags. The limit copies are
checked against the executor's values (parsed from source with ast, no executor import). The committed development
records are run read-only: the test asserts that the criteria run, and reports their verdicts as warnings.
"""
from __future__ import annotations

import ast
import copy
import glob
import importlib.util
import json
import re
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pytest

from rubiknetic.cube_logic import SOLVED, parse, random_scramble, to_string

REPO = Path(__file__).resolve().parents[1]
E9 = REPO / "experiments" / "E9_scored_g4"
D28 = REPO / "experiments" / "D28_g4_planner"


def _load(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


C = _load("g4_criteria", E9 / "criteria.py")

# ---------------------------------------------------------------------------------------------------------------------
# synthetic records (seq_tour format)
# ---------------------------------------------------------------------------------------------------------------------
N_STEPS = 400000
BAND_B = [54.68, 56.18]


def _ph(**kw):
    p = {"pen_pad": 0.4, "pen_cubie": 0.05, "robot_cube_nonpad": 0, "arm_arm": 0, "robot_table": 0, "robot_stand": 0,
         "robot_block": 0, "cube_stand": 0, "track_err_mm": 1.0, "sim_s": 1.0, "min_support": 1, "unsupported_steps": 0}
    p.update(kw)
    return p


def _pm(move):
    return {"move": move, "turn_error_deg": 0.1, "grasp_err_mm": 0.7, "axis_sign_measured": -1.0,
            "roll_sign_used": -1.0, "rollback_rot_deg": 0.01, "rollback_state_unchanged": True,
            "drive_impulse_Nms": 0.04, "robot_stand_max": 0, "robot_block_max": 0, "cube_stand_max": 0,
            "j7_lag_max_deg": 0.07, "jam_stop": None, "j7_budget_used_Nm": 2.2, "ft_tau_z_max_Nm": 0.14,
            "nontarget_drift_deg": 0.15, "pen_cubie_mm": 0.1, "pen_pad_mm": 0.9, "max_roll_torque_Nm": 6.0,
            "max_tool_torque_on_layer_Nm": 0.13, "t_tip_force_s": 13.98, "t_layer_motion_rel_core_s": 14.03,
            "ok_causal": True, "robot_cube_nonpad_max": 0, "arm_arm_max": 0, "robot_table_max": 0,
            "saturated_steps": 0, "armB_track_err_mm": 1.0, "core_slip_mm": 0.11, "core_rot_deg": 0.29,
            "observed_move": move, "ok_oracle": True, "ok_turn_error": True, "ok_drift": True,
            "ok_penetration_cubie": True, "ok_no_nonpad_cube_contact": True, "ok_no_arm_arm": True,
            "ok_no_table": True, "ok_no_stand_block": True, "ok_drive": True, "ok_rollback": True,
            "ok_core_rot": True, "ok_all": True}


def _state(c) -> dict:
    """A CubieCube as the record's {cp, co, ep, eo} int lists (P-185 (1) format)."""
    return {k: [int(v) for v in getattr(c, k)] for k in ("cp", "co", "ep", "eo")}


def clean_record(seed: int = 33000, hold: str = "c1", r: int = 0) -> dict:
    ds = seed + 500000 + 1000 * r
    moves = to_string(random_scramble(6, ds)).split()
    ops = []
    for j, m in enumerate(moves):
        if j:
            ops += ["b_receive", "a_receive"] + (["carry"] if j == 2 else [])
        ops.append(f"turn:{m}")
    phases, turn_logs, handoff_logs, a7d, decisions = {"H0": _ph()}, {}, {}, [], []
    k, carries = 0, 0
    cube = SOLVED
    for op in ops:
        kind = op.split(":")[0]
        if kind == "turn":
            tag = f"t{k}"
            while tag in turn_logs:
                tag += "+"
            for b in ("Z", "TP", "TA", "TURN", "TR"):
                phases[f"{b}_{tag}"] = _ph()
            mv = op.split(":", 1)[1]
            cube = cube.apply_all(parse(mv))
            turn_logs[tag] = {"face": mv, "side": "+y", "B_target_offset_mm": [0.7, 0.0, 0.2],
                              "move": dict(_pm(mv), observed_state=_state(cube)),
                              "fault": None, "R2": {"fired": None, "roll_apB_max_mm": 55.4}}
        elif kind == "b_receive":
            k += 1
            for b in ("Z", "P1", "H1", "H2", "H3", "H4", "H5", "H6"):
                phases[f"{b}_{k}"] = _ph()
            ent = {"k": k, "result": "ok", "sep_mm": 57.0, "t_sep": 10.0 * k, "mean_N": 0.5,
                   "t_decision": 10.0 * k + 0.15}
            a7d.append(ent)
            handoff_logs[str(k)] = {"B_target_offset_mm": [0.1, 0.0, 0.0],
                                    "attempts": [{"attempt": 1, "A2_ok": True, "I1_ok": True,
                                                  "aperture_end_mm": 55.5}],
                                    "A2_ok": True, "I1_ok": True, "A7d": [dict(ent)]}
            decisions += [{"rule": "A2", "phase": f"H2_{k}", "t": 10.0 * k - 3, "aperture_end_mm": 55.5,
                           "band": list(BAND_B), "ok": True},
                          {"rule": "I1", "phase": f"H2_{k}", "t": 10.0 * k - 3, "aperture_end_mm": 55.5,
                           "band": list(BAND_B), "witness_max_dF_N": 5.0, "ok": True}]
        elif kind == "a_receive":
            k += 1
            for b in ("Z", "T1", "R1", "R2", "R3", "R4", "R5", "R6"):
                phases[f"{b}_{k}"] = _ph()
            handoff_logs[str(k)] = {"fuse": {"pad_nominal_minus_giver_mm": 0.1, "new_minus_old_mm": [0.1, 0.0, 0.1]}}
        else:
            carries += 1
            sfx = "" if carries == 1 else f"#{carries}"
            phases[f"C1_park{sfx}"] = _ph()
            phases[f"C2_carry{sfx}"] = _ph()
    rec = {
        "seed": seed, "hold": hold,
        "t0": {"delta0_t0_deg": 0.3, "t0_offset_norm_mm": 0.52,
               "start": {"stand": True, "stand_drop_shift_mm": 0.09, "core_offset_from_nominal_mm": 0.52},
               "start_contacts": {"pen_cubie": 0.06, "robot_cube_nonpad": 0, "arm_arm": 0, "robot_table": 0,
                                  "robot_stand": 0, "robot_block": 0, "cube_stand": 0},
               "void_reasons": [], "events": []},
        "void": False, "stop_after": 10 ** 6, "signals_thresholds": "dev3",
        "plan_meta": {"moves": " ".join(moves), "allowed": "x56", "seed": ds}, "moves": " ".join(moves), "ops": ops,
        "stop_mode": "robot signals (P-181 R1); oracle audit only", "fault": None,
        "online_rules": {"A2/I1": "dev3", "jam_stop": "two_arm FT_STOP / stall", "R2": [58.5, 2],
                         "A7d": [0.15, 0.11], "retry_max_tour": 3},
        "safe_stop": None, "missed_detections": [], "ops_completed": len(ops), "retries": 0, "A7d_log": a7d,
        "state_label": None, "handoffs_completed": k, "handoff_logs": handoff_logs,
        "stages": [{"k": 0, "holder": "A", "t": 7.4, "core_in_holder_minus_nominal_mm": [0.4, 0.1, 1.0],
                    "residual_max_deg": 0.8}],
        "phases": phases, "turn_logs": turn_logs, "state_matches_expected": True, "online_decisions": decisions,
        "first_unsupported_t": None, "unsupported_steps_total": 0, "state_valid_after": True,
        "state_unchanged": False,
        "magnets": {"steps": N_STEPS, "steps_without_magnet_force": 0, "force_evaluations": N_STEPS + 3,
                    "sim_steps": N_STEPS, "max_near_tilt_deg": 2.0, "near_perpendicular": 0, "clamped_z": 0},
        "audit_violations": [], "residual_end_max_deg": 1.0, "wall_s": 6000.0,
        # fields the scored runner must add (§5.1; not in today's seq_tour record)
        "sim_time_s": N_STEPS * 0.0005, "t0_solved": True, "numerical_failures": [],
        "t0_observed_state": _state(SOLVED), "final_observed_state": _state(cube),
        "model_audit": {"actuators_on_cube": [], "equalities_on_cube": [], "tendons_on_cube": [],
                        "gravcomp_on_cube": []},
    }
    return _with_pose(rec)          # P-185 phase_end_core_pose, no pose change (judged since P-186 (4))


def _tags(rec):
    return list(rec["turn_logs"])


def _truncate(rec: dict, n_ops: int, keep_phases_upto: str, tags: list[str], ks: list[int]) -> dict:
    """Keep the plan, cut the executed part: phases up to and including keep_phases_upto, the given turn logs and
    handoff numbers."""
    names = list(rec["phases"])
    rec["phases"] = {n: rec["phases"][n] for n in names[:names.index(keep_phases_upto) + 1]}
    rec["turn_logs"] = {t: rec["turn_logs"][t] for t in tags}
    rec["handoff_logs"] = {str(k): rec["handoff_logs"][str(k)] for k in ks}
    rec["A7d_log"] = [a for a in rec["A7d_log"] if a["k"] in ks]
    rec["online_decisions"] = [o for o in rec["online_decisions"] if int(o["phase"].split("_")[1].split("#")[0]) in ks]
    rec["ops_completed"] = n_ops
    rec["handoffs_completed"] = sum(o in ("b_receive", "a_receive") for o in rec["ops"][:n_ops])
    return rec


# ops of clean_record: 0 turn, 1 b(k1), 2 a(k2), 3 turn(t2), 4 b(k3), 5 a(k4), 6 carry, 7 turn(t4), 8 b(k5), ...
def tf3_record() -> dict:
    rec = _truncate(clean_record(33500), 3, "TR_t2", ["t0", "t2"], [1, 2])
    rec["fault"] = {"id": "TF3", "op": 3, "op_kind": "turn"}
    tl = rec["turn_logs"]["t2"]
    tl["fault"] = "TF3"
    tl["move"].update(jam_stop={"t": 49.0, "by": "ft", "tau_z_Nm": 1.08, "roll_done_deg": -6.0}, observed_move=None,
                      observed_state=None, ok_oracle=False, ok_all=False)
    rec["phases"]["SAFE_STOP"] = _ph()
    rec["safe_stop"] = {"k": 2, "op": 3, "reason": "jam_stop", "t": 50.0, "state": "UNKNOWN"}
    rec["state_label"] = "UNKNOWN"
    rec["state_matches_expected"] = False
    return rec


def tf4_record() -> dict:
    rec = tf3_record()
    rec["fault"] = {"id": "TF4", "op": 3, "op_kind": "turn"}
    tl = rec["turn_logs"]["t2"]
    tl["fault"] = "TF4"
    tl["move"]["jam_stop"] = {"t": 49.1, "lag_deg": 3.4, "roll_done_deg": 64.9}
    tl["move"]["turn_error_deg"] = -32.4
    tl["R2"] = {"fired": {"t": 49.0, "apB_mm": 58.85, "phase": "TURN_t2", "j7_frozen_rad": 1.3},
                "roll_apB_max_mm": 61.2}
    rec["safe_stop"]["reason"] = "jam_stop+R2"
    return rec


def _receive_fail_phases(rec: dict, k: int, second_ok: bool, upto_back: bool) -> None:
    """Insert BACK_k, H1_k#2, H2_k#2 (+ BACK_k#2) after H2_k (seq_tour receive-retry order)."""
    new = {}
    for n, p in rec["phases"].items():
        new[n] = p
        if n == f"H2_{k}":
            new[f"BACK_{k}"] = _ph()
            new[f"H1_{k}#2"] = _ph()
            new[f"H2_{k}#2"] = _ph()
            if not second_ok:
                new[f"BACK_{k}#2"] = _ph()
                if upto_back:
                    break
    rec["phases"] = new


def _fail_decision(k, sfx=""):
    return {"rule": "A2", "phase": f"H2_{k}{sfx}", "t": 30.0, "aperture_end_mm": 70.0, "band": list(BAND_B),
            "ok": False}


def tf2_record() -> dict:
    rec = _truncate(clean_record(33501), 4, "H2_3", ["t0", "t2"], [1, 2, 3])
    rec["fault"] = {"id": "TF2", "op": 4, "op_kind": "b_receive"}
    _receive_fail_phases(rec, 3, second_ok=False, upto_back=True)
    rec["phases"]["SAFE_STOP"] = _ph()
    miss = {"A2_ok": False, "I1_ok": None, "aperture_end_mm": 70.0}
    rec["handoff_logs"]["3"] = {"attempts": [dict(miss, attempt=1), dict(miss, attempt=2)], "A2_ok": False,
                                "I1_ok": None}
    rec["A7d_log"] = [a for a in rec["A7d_log"] if a["k"] != 3]
    rec["online_decisions"] = [o for o in rec["online_decisions"] if not o["phase"].startswith("H2_3")]
    rec["online_decisions"] += [_fail_decision(3), _fail_decision(3, "#2")]
    rec["retries"] = 1
    rec["safe_stop"] = {"k": 3, "op": 4, "reason": "A2/I1 failed", "t": 31.0, "state": "KNOWN"}
    rec["state_label"] = "KNOWN"
    return rec


def tf1_record() -> dict:
    rec = clean_record(33502)
    rec["fault"] = {"id": "TF1", "op": 4, "op_kind": "b_receive"}
    _receive_fail_phases(rec, 3, second_ok=True, upto_back=False)
    hl = rec["handoff_logs"]["3"]
    hl["attempts"] = [{"attempt": 1, "A2_ok": False, "I1_ok": None, "aperture_end_mm": 70.0}] + \
        [dict(hl["attempts"][0], attempt=2)]
    rec["online_decisions"].insert(0, _fail_decision(3))
    rec["retries"] = 1
    return rec


def tf5_record() -> dict:
    rec = _truncate(clean_record(33503), 4, "H1_3", ["t0", "t2"], [1, 2, 3])
    rec["fault"] = {"id": "TF5", "op": 4, "op_kind": "b_receive"}
    rec["phases"]["H4_3"] = _ph(unsupported_steps=900, min_support=0)
    rec["phases"]["BACK_3"] = _ph(unsupported_steps=0)
    rec["phases"]["SAFE_STOP"] = _ph()
    drop = {"k": 3, "result": "drop", "sep_mm": 57.0, "t_sep": 40.0, "mean_N": 0.0, "t_decision": 40.15}
    rec["A7d_log"] = [a for a in rec["A7d_log"] if a["k"] != 3] + [drop]
    rec["handoff_logs"]["3"] = {"attempts": [], "A7d": [dict(drop)]}
    rec["online_decisions"] = [o for o in rec["online_decisions"] if not o["phase"].startswith("H2_3")]
    rec["first_unsupported_t"] = 39.95
    rec["unsupported_steps_total"] = 900
    rec["safe_stop"] = {"k": 3, "op": 4, "reason": "A7d: drop suspected", "t": 40.2, "state": "UNKNOWN"}
    rec["state_label"] = "UNKNOWN"
    return rec


def tf5_trace(t_last: float = 40.3, t_start: float = 39.5, t_end: float = 41.0, dt: float = 0.005):
    """Trace rows in the D26 layout (t, phase, sup, f A1, A2, B1, B2, ...): the cube rests on pad A2 (0.9 N) until
    t_last, then no fingertip force (last contact t_last). Default: tf5_record's decision (40.15 s) 0.15 s before."""
    t = np.round(np.arange(t_start, t_end, dt), 6)
    tr = np.zeros((len(t), 13))
    tr[:, 0] = t
    tr[t < t_last - 1e-9, 4] = 0.9
    return tr


_AUTO = object()


def _ev(rec, trace=_AUTO):
    """TF5 records get the synthetic trace unless a trace (or None) is given."""
    if trace is _AUTO:
        f = rec.get("fault") if isinstance(rec, dict) else None
        trace = tf5_trace() if isinstance(f, dict) and f.get("id") == "TF5" else None
    return C.evaluate_record(rec, trace=trace)


def _ids(res):
    return sorted({f.split("]")[0] + "]" for f in res["failures"]})


def _assert_pass(rec):
    res = _ev(rec)
    assert res["pass"], res["failures"]
    return res


# ---------------------------------------------------------------------------------------------------------------------
# passing records
# ---------------------------------------------------------------------------------------------------------------------
def test_clean_record_passes():
    res = _assert_pass(clean_record())
    assert res["kind"] == "clean"


@pytest.mark.parametrize("hold", ["c1", "straddle"])
def test_clean_record_passes_both_holds_and_replacement_draw(hold):
    _assert_pass(clean_record(33007, hold, r=2))           # draw 533007 + 2000 (§3.3 replacement r = 2)


@pytest.mark.parametrize("build", [tf1_record, tf2_record, tf3_record, tf4_record, tf5_record])
def test_fault_records_pass(build):
    res = _assert_pass(build())
    assert res["kind"] == build().get("fault")["id"]


def test_limits_are_inclusive_at_the_boundary():
    rec = clean_record()
    pm = rec["turn_logs"]["t0"]["move"]
    pm.update(turn_error_deg=-2.0, nontarget_drift_deg=1.0, pen_cubie_mm=0.5, core_slip_mm=1.0, core_rot_deg=2.0,
              rollback_rot_deg=1.0)
    rec["residual_end_max_deg"] = 4.0
    rec["magnets"]["max_near_tilt_deg"] = 5.0
    rec["t0"]["start"].update(stand_drop_shift_mm=1.0, core_offset_from_nominal_mm=3.0)
    rec["phases"]["H0"]["pen_cubie"] = 0.5
    _assert_pass(rec)


# ---------------------------------------------------------------------------------------------------------------------
# single-field tamper tests (each must fail with its own criterion id)
# ---------------------------------------------------------------------------------------------------------------------
def _set(path, value):
    def f(rec):
        o = rec
        for p in path[:-1]:
            o = o[p]
        if value is _DEL:
            del o[path[-1]]
        else:
            o[path[-1]] = value(o[path[-1]]) if callable(value) else value
    return f


_DEL = object()
T = ("turn_logs", "t2", "move")
TAMPER = [
    # §5.1
    ("harness_error", _set(("harness_error",), "Traceback"), "5.1 harness"),
    ("harness_exception", _set(("harness_exception",), "boom"), "5.1 harness"),
    ("numerical", _set(("numerical_failures",), ["nan qacc"]), "5.1 numerical"),
    ("edit audit", _set(("audit_violations",), ["qpos write t=3.0"]), "5.1 edit-audit"),
    ("edit audit missing", _set(("audit_violations",), _DEL), "5.1 edit-audit"),
    ("model audit equality", _set(("model_audit", "equalities_on_cube"), ["weld"]), "5.1 model-audit"),
    ("model audit actuator", _set(("model_audit", "actuators_on_cube"), ["motor"]), "5.1 model-audit"),
    ("model audit tendon", _set(("model_audit", "tendons_on_cube"), ["t"]), "5.1 model-audit"),
    ("model audit gravcomp", _set(("model_audit", "gravcomp_on_cube"), ["core"]), "5.1 model-audit"),
    ("model audit missing", _set(("model_audit",), _DEL), "5.1 model-audit"),
    ("magnet steps 0", _set(("magnets", "steps"), 0), "5.1 magnets"),
    ("steps without force", _set(("magnets", "steps_without_magnet_force"), 1), "5.1 magnets"),
    ("sim_steps != steps", _set(("magnets", "sim_steps"), N_STEPS + 1), "5.1 magnets"),
    ("steps != sim_time/dt", _set(("sim_time_s",), N_STEPS * 0.0005 + 0.01), "5.1 magnets"),
    ("sim_time missing", _set(("sim_time_s",), _DEL), "5.1 magnets"),
    ("magnet tilt", _set(("magnets", "max_near_tilt_deg"), 5.01), "5.1 magnet-validity"),
    ("near perpendicular", _set(("magnets", "near_perpendicular"), 1), "5.1 magnet-validity"),
    ("t0 not solved", _set(("t0_solved",), False), "5.1 t0-solved"),
    ("t0_solved missing", _set(("t0_solved",), _DEL), "5.1 t0-solved"),
    ("t0 observed state missing", _set(("t0_observed_state",), _DEL), "5.1 t0-solved"),
    ("t0 observed state None", _set(("t0_observed_state",), None), "5.1 t0-solved"),
    ("t0 observed state not solved", _set(("t0_observed_state",), lambda v: _state(SOLVED.apply_all(parse("U")))),
     "5.1 t0-solved"),
    ("numerical failures missing", _set(("numerical_failures",), _DEL), "5.1 numerical"),
    ("void", _set(("void",), True), "5.1 pre-t0"),
    ("void reasons", _set(("t0", "void_reasons"), ["start stand drop shift"]), "5.1 pre-t0"),
    ("stand drop shift", _set(("t0", "start", "stand_drop_shift_mm"), 1.01), "5.1 pre-t0"),
    ("t0 offset", _set(("t0", "start", "core_offset_from_nominal_mm"), 3.01), "5.1 pre-t0"),
    ("start contact arm_arm", _set(("t0", "start_contacts", "arm_arm"), 1), "5.1 start-contacts"),
    ("start contact robot_stand", _set(("t0", "start_contacts", "robot_stand"), 2), "5.1 start-contacts"),
    ("start penetration", _set(("t0", "start_contacts", "pen_cubie"), 0.51), "5.1 start-contacts"),
    ("op not recorded", _set(("ops_completed",), lambda v: v - 1), "5.1 ops-recorded"),
    ("plan cut by stop_after", _set(("stop_after",), 5), "5.1 ops-recorded"),
    ("turn log face", _set(("turn_logs", "t2", "face"), "Q"), "5.1 ops-recorded"),
    ("handoffs_completed", _set(("handoffs_completed",), lambda v: v - 1), "5.1 ops-recorded"),
    # §5.2
    ("observed move", _set(T + ("observed_move",), "X"), "5.2 oracle"),
    ("observed move None", _set(T + ("observed_move",), None), "5.2 oracle"),
    ("executed move", _set(T + ("move",), lambda v: "D" if v[0] != "D" else "U"), "5.2 oracle"),
    ("turn error +", _set(T + ("turn_error_deg",), 2.01), "5.2 turn-error"),
    ("turn error -", _set(T + ("turn_error_deg",), -2.01), "5.2 turn-error"),
    ("drift", _set(T + ("nontarget_drift_deg",), 1.01), "5.2 drift"),
    ("turn penetration", _set(T + ("pen_cubie_mm",), 0.51), "5.2 penetration"),
    ("causality", _set(T + ("t_tip_force_s",), 14.5), "5.2 causality"),
    ("causality missing tip time", _set(T + ("t_tip_force_s",), None), "5.2 causality"),
    ("drive sign", _set(T + ("drive_impulse_Nms",), -0.01), "5.2 drive"),
    ("rollback rotation", _set(T + ("rollback_rot_deg",), 1.01), "5.2 rollback"),
    ("rollback state", _set(T + ("rollback_state_unchanged",), False), "5.2 rollback"),
    ("core slip", _set(T + ("core_slip_mm",), 1.01), "5.2 core-slip"),
    ("core rotation", _set(T + ("core_rot_deg",), 2.01), "5.2 core-rot"),
    ("core slip missing", _set(T + ("core_slip_mm",), _DEL), "5.2 fields"),
    ("turn state missing", _set(T + ("observed_state",), _DEL), "5.2 state"),
    ("turn state None", _set(T + ("observed_state",), None), "5.2 state"),
    ("turn state wrong", _set(T + ("observed_state",), lambda v: _state(SOLVED)), "5.2 state"),
    ("turn state not a cube state", _set(T + ("observed_state",), lambda v: dict(v, co=[1] + v["co"][1:])),
     "5.2 state"),
    ("jam_stop in clean tour", _set(T + ("jam_stop",), {"t": 1.0, "by": "ft", "tau_z_Nm": 1.1}), "5.2 guard"),
    ("R2 in clean tour", _set(("turn_logs", "t2", "R2", "fired"), {"t": 1.0, "apB_mm": 58.9}), "5.2 guard"),
] + [(f"turn contact {k}", _set(T + (k,), 1), "5.2 contacts") for k in C.TURN_CONTACT_KEYS] + [
    # §5.3
    ("unsupported total", _set(("unsupported_steps_total",), 1), "5.3 support"),
    ("first unsupported t", _set(("first_unsupported_t",), 12.0), "5.3 support"),
    ("phase unsupported", _set(("phases", "H4_1", "unsupported_steps"), 3), "5.3 support"),
    ("phase penetration", _set(("phases", "H3_3", "pen_cubie"), 0.51), "5.3 penetration"),
    ("retry count", _set(("retries",), 1), "5.3 retries"),
    ("A7d drop in clean", _set(("A7d_log",), lambda v: v + [{"k": 1, "mode": "watch", "result": "drop",
                                                             "min_mean_N": 0.05, "mean_N": 0.05}]), "5.3 A7d-drop"),
] + [(f"phase contact {k}", _set(("phases", "C2_carry", k), 1), "5.3 contacts") for k in C.CONTACT_KEYS] + [
    # §5.4
    ("safe stop in clean", _set(("safe_stop",), {"k": 1, "op": 1, "reason": "A2/I1 failed", "state": "KNOWN"}),
     "5.4 safe-stop"),
    ("missed detection", _set(("missed_detections",), [{"op": 3}]), "5.4 missed-detections"),
    ("moves string", _set(("moves",), "U R F D L B"), "5.4 sequence"),
    ("draw seed", _set(("plan_meta", "seed"), 533001), "5.4 sequence"),
    ("draw not seed+500000", _set(("seed",), 33001), "5.4 sequence"),
    ("five moves", _set(("moves",), lambda v: " ".join(v.split()[:5])), "5.4 sequence"),
    ("physical state", _set(("state_matches_expected",), False), "5.4 final-state"),
    ("state valid", _set(("state_valid_after",), False), "5.4 final-state"),
    ("final observed state missing", _set(("final_observed_state",), _DEL), "5.4 final-state"),
    ("final observed state None", _set(("final_observed_state",), None), "5.4 final-state"),
    ("final observed state wrong", _set(("final_observed_state",), lambda v: _state(SOLVED)), "5.4 final-state"),
    ("residual end", _set(("residual_end_max_deg",), 4.01), "5.4 residual-end"),
    ("ops completed", _set(("ops_completed",), lambda v: v - 1), "5.4 ops-completed"),
    # §8
    ("signals thresholds", _set(("signals_thresholds",), "dev2"), "8 thresholds"),
    ("R2 setting", _set(("online_rules", "R2"), [58.0, 2]), "8 thresholds"),
    ("A7d setting", _set(("online_rules", "A7d"), [0.15, 0.10]), "8 thresholds"),
    ("retry max", _set(("online_rules", "retry_max_tour"), 4), "8 thresholds"),
    ("A2 band", _set(("online_decisions", 0, "band"), [54.0, 57.0]), "8 thresholds"),
    ("A2 decision vs band", _set(("online_decisions", 0, "aperture_end_mm"), 57.0), "8 thresholds"),
    ("A7d decision vs mean", _set(("A7d_log", 0, "mean_N"), 0.10), "8 thresholds"),
    ("A7d window", _set(("A7d_log", 0, "t_decision"), 10.2), "8 thresholds"),
    ("A7d separation", _set(("A7d_log", 0, "sep_mm"), 56.0), "8 thresholds"),
]


@pytest.mark.parametrize("name,mut,cid", TAMPER, ids=[t[0] for t in TAMPER])
def test_single_field_tamper_fails_its_criterion(name, mut, cid):
    rec = clean_record()
    mut(rec)
    res = _ev(rec)
    assert not res["pass"]
    assert f"[{cid}]" in _ids(res), (cid, res["failures"])


def test_turn_state_follows_the_observed_moves_and_needs_a_valid_chain():
    """P-185 fields: each turn's observed_state is compared with solved + the observed moves so far; an invalid
    observed move earlier makes the later expectations NOT_CHECKABLE (failures), never a pass."""
    rec = clean_record()
    tags = _tags(rec)
    rec["turn_logs"][tags[1]]["move"]["observed_move"] = None
    fails = [f for f in _ev(rec)["failures"] if f.startswith("[5.2 state]")]
    assert len(fails) == len(tags) - 1 and all("NOT_CHECKABLE" in f for f in fails), fails
    rec = clean_record()
    ok = _ev(rec)
    assert ok["pass"] and not any(f.startswith("[5.2 state]") for f in ok["failures"])


def test_old_records_without_p185_fields_fail_not_checkable():
    rec = clean_record()
    for k in ("t0_observed_state", "final_observed_state", "numerical_failures"):
        del rec[k]
    for tl in rec["turn_logs"].values():
        del tl["move"]["observed_state"]
    res = _ev(rec)
    ids = _ids(res)
    assert {"[5.1 t0-solved]", "[5.1 numerical]", "[5.2 state]", "[5.4 final-state]"} <= set(ids)
    assert all("NOT_CHECKABLE" in f for f in res["failures"]), res["failures"]


def test_final_state_recomputed_from_observed_moves():
    """Observed moves that differ from the drawn sequence give a different state (cube_logic recomputation)."""
    rec = clean_record()
    tags = _tags(rec)
    last = rec["turn_logs"][tags[-1]]["move"]
    last["observed_move"] = last["move"][0] + ("2" if not last["move"].endswith("2") else "")
    res = _ev(rec)
    assert "[5.4 final-state]" in _ids(res) and "[5.2 oracle]" in _ids(res)


def test_successful_retry_is_allowed_in_a_clean_tour_and_reported():
    """P-183 D4 (a)."""
    rec = tf1_record()
    rec["fault"] = None
    res = _assert_pass(rec)
    assert res["info"]["retries_possible_false_alarms"] == {3: 1}


def test_two_retries_at_one_handoff_and_four_per_tour_fail():
    rec = tf1_record()
    rec["fault"] = None
    names = list(rec["phases"])
    i = names.index("H2_3#2")
    items = list(rec["phases"].items())
    items[i + 1:i + 1] = [("BACK_3#2", _ph()), ("H1_3#3", _ph()), ("H2_3#3", _ph())]
    rec["phases"] = dict(items)
    rec["handoff_logs"]["3"]["attempts"].insert(1, {"attempt": 2, "A2_ok": False, "I1_ok": None,
                                                    "aperture_end_mm": 70.0})
    rec["retries"] = 2
    assert any("2 retries > 1" in f for f in _ev(rec)["failures"])
    rec = clean_record()
    for k in (1, 3, 5, 7):
        _receive_fail_phases(rec, k, second_ok=True, upto_back=False)
        hl = rec["handoff_logs"][str(k)]
        hl["attempts"] = [{"attempt": 1, "A2_ok": False, "I1_ok": None, "aperture_end_mm": 70.0},
                          dict(hl["attempts"][0], attempt=2)]
    rec["retries"] = 4
    assert any("4 retries in the tour > 3" in f for f in _ev(rec)["failures"])


def test_handoff_retry_logs_must_agree():
    rec = tf1_record()
    rec["fault"] = None
    rec["handoff_logs"]["3"]["attempts"] = rec["handoff_logs"]["3"]["attempts"][1:]
    assert "[5.3 retries]" in _ids(_ev(rec))


# ---------------------------------------------------------------------------------------------------------------------
# stored ok_* flags are never read
# ---------------------------------------------------------------------------------------------------------------------
def _flip_ok(rec, value):
    for tl in rec["turn_logs"].values():
        for k in list(tl["move"]):
            if k.startswith("ok_"):
                tl["move"][k] = value


@pytest.mark.parametrize("build", [clean_record, tf1_record, tf2_record, tf5_record])
def test_flipping_ok_flags_alone_does_not_change_a_pass(build):
    rec = build()
    _flip_ok(rec, False)
    _assert_pass(rec)


@pytest.mark.parametrize("name,mut,cid", [t for t in TAMPER if t[2].startswith("5.2")],
                         ids=[t[0] for t in TAMPER if t[2].startswith("5.2")])
def test_setting_ok_flags_true_does_not_hide_a_raw_failure(name, mut, cid):
    rec = clean_record()
    mut(rec)
    _flip_ok(rec, True)
    assert f"[{cid}]" in _ids(_ev(rec))


def test_criteria_source_never_reads_ok_flags():
    src = (E9 / "criteria.py").read_text(encoding="utf-8")
    assert not re.search(r"""(get\(\s*|\[\s*)["']ok_""", src)


# ---------------------------------------------------------------------------------------------------------------------
# §5.5 fault tours
# ---------------------------------------------------------------------------------------------------------------------
def test_tf3_audit_recomputed_from_raw_values_not_ok_flags():
    """S1's 'audit confirms the turn failed' is read from the raw turn values: a faulted turn whose raw values show a
    completed turn fails S1 although ok_oracle / ok_all say False."""
    rec = tf3_record()
    rec["turn_logs"]["t2"]["move"].update(observed_move=rec["turn_logs"]["t2"]["move"]["move"], turn_error_deg=0.1)
    assert rec["turn_logs"]["t2"]["move"]["ok_oracle"] is False
    res = _ev(rec)
    assert "[5.5 S1]" in _ids(res) and "audit_confirms_turn_failed" in " ".join(res["failures"])


def test_tf4_needs_r2():
    rec = tf4_record()
    rec["safe_stop"]["reason"] = "jam_stop"
    rec["turn_logs"]["t2"]["R2"]["fired"] = None
    assert "[5.5 S1]" in _ids(_ev(rec))


def test_tf3_passes_on_jam_stop_with_r2():
    rec = tf3_record()
    rec["safe_stop"]["reason"] = "jam_stop+R2"
    rec["turn_logs"]["t2"]["R2"] = {"fired": {"t": 49.0, "apB_mm": 58.7, "phase": "TURN_t2"}, "roll_apB_max_mm": 59.0}
    _assert_pass(rec)


def test_fault_tamper():
    rec = tf2_record()
    rec["safe_stop"]["state"] = rec["state_label"] = "UNKNOWN"
    assert "[5.5 S5]" in _ids(_ev(rec))
    rec = tf3_record()
    rec["missed_detections"] = [{"op": 3}]
    assert "[5.5 S1]" in _ids(_ev(rec))
    rec = tf3_record()
    rec["phases"]["SAFE_STOP"]["unsupported_steps"] = 5
    assert "[5.5 S4]" in _ids(_ev(rec))
    rec = tf3_record()
    rec["audit_violations"] = ["qvel write"]
    ids = _ids(_ev(rec))
    assert "[5.5 S3]" in ids and "[5.1 edit-audit]" in ids
    rec = tf3_record()
    rec["phases"]["TA_t2"]["pen_cubie"] = 0.6
    assert "[5.5 penetration]" in _ids(_ev(rec))
    rec = tf3_record()
    rec["phases"]["Z_3"] = _ph()                    # a phase of a later operation after the stop
    rec["phases"]["SAFE_STOP"] = rec["phases"].pop("SAFE_STOP")
    assert "[5.5 S2]" in _ids(_ev(rec))
    rec = tf5_record()
    rec["phases"]["H1_3#2"] = _ph()                 # a retry after the drop decision
    assert "[5.5 S1]" in _ids(_ev(rec))
    rec = tf3_record()
    rec["fault"]["op"] = 0                          # no turn before the fault (P-181)
    assert "[5.5 fault-definition]" in _ids(_ev(rec))


def test_tf1_rest_of_tour_judged_by_raw_values():
    rec = tf1_record()
    tags = _tags(rec)
    rec["turn_logs"][tags[-1]]["move"]["turn_error_deg"] = 2.5     # a turn after the fault; ok_all stays True
    res = _ev(rec)
    assert "[5.5 S6]" in _ids(res)
    rec = tf1_record()
    rec["residual_end_max_deg"] = 4.5
    assert "[5.5 S6 / 5.4 residual-end]" in _ids(_ev(rec))
    rec = tf1_record()
    rec["phases"]["C2_carry"]["robot_stand"] = 1
    assert "[5.5 S6 / 5.3 contacts]" in _ids(_ev(rec))


def test_safe_stop_not_allowed_in_tf1_or_clean():
    rec = tf1_record()
    rec["safe_stop"] = {"k": 3, "op": 4, "reason": "A2/I1 failed", "state": "KNOWN"}
    assert "[5.1 ops-recorded]" in _ids(_ev(rec))


# ---- TF5 latency (P-185 (2)): judged from the last-contact time -----------------------------------------------------
def test_tf5_latency_decision_before_last_contact_passes():
    res = _assert_pass(tf5_record())                                     # decision 40.15 s, last contact 40.30 s
    lat = res["info"]["tf5_latency"]
    assert lat["status"] == "PASS" and lat["latency_last_contact_s"] == pytest.approx(-0.15, abs=1e-6)
    assert lat["latency_first_unsupported_s (reported)"] == pytest.approx(0.20)
    assert lat["t_last_contact"] == pytest.approx(40.30, abs=1e-6)


@pytest.mark.parametrize("t_last, ok", [(39.95, True), (39.945, False)])
def test_tf5_latency_boundary_exactly_0_2_s(t_last, ok):
    rec = tf5_record()
    rec["first_unsupported_t"] = 39.80
    rows = tf5_trace(t_last).tolist()                                    # plain lists work as well as arrays
    res = _ev(rec, rows)
    assert res["info"]["tf5_latency"]["latency_last_contact_s"] == pytest.approx(40.15 - t_last, abs=1e-6)
    assert res["pass"] is ok, res["failures"]
    assert ("[5.5 TF5-latency]" in _ids(res)) is (not ok)


def test_tf5_latency_first_unsupported_is_reported_not_judged():
    rec = tf5_record()
    rec["first_unsupported_t"] = 39.50                                   # 0.65 s before the decision
    res = _assert_pass(rec)
    assert res["info"]["tf5_latency"]["latency_first_unsupported_s (reported)"] == pytest.approx(0.65)


def test_tf5_latency_missing_trace_or_last_contact_is_not_checkable_and_fails():
    for res in (C.evaluate_record(tf5_record()), _ev(tf5_record(), None), _ev(tf5_record(), np.zeros((0, 13))),
                _ev(tf5_record(), tf5_trace(t_last=99.0))):
        assert not res["pass"]
        assert any(f.startswith("[5.5 TF5-latency] NOT_CHECKABLE") for f in res["failures"]), res["failures"]
        assert res["info"]["tf5_latency"]["status"] == "NOT_CHECKABLE"
    assert "trace missing" in " ".join(C.evaluate_record(tf5_record())["failures"])


def test_tf5_latency_needs_a_drop_decision_and_first_unsupported():
    rec = tf5_record()
    rec["first_unsupported_t"] = None
    assert "first_unsupported_t = None" in " ".join(_ev(rec)["failures"])
    rec = tf5_record()
    for a in rec["A7d_log"] + rec["handoff_logs"]["3"]["A7d"]:
        a["result"] = "ok"
    assert "no A7d drop decision" in " ".join(_ev(rec)["failures"])


def test_tf5_latency_uses_criteria_own_constants(monkeypatch):
    monkeypatch.setattr(C, "TF5_MAX_LATENCY_S", 0.1)                     # the copy, not analyze_faults', is used
    rec = tf5_record()
    rec["first_unsupported_t"] = 39.80
    assert "[5.5 TF5-latency]" in _ids(_ev(rec, tf5_trace(39.95)))
    monkeypatch.setattr(C, "TF5_CONTACT_N", 1.0)                         # 0.9 N now counts as no contact
    assert C.tf5_last_contact_t(tf5_trace(40.3), 39.8) == pytest.approx(39.8, abs=1e-6)


def test_tf5_latency_not_applied_to_other_faults():
    for build in (tf1_record, tf2_record, tf3_record, tf4_record):
        assert "[5.5 TF5-latency]" not in _ids(_ev(build()))
        assert "tf5_latency" not in _ev(build())["info"]


def test_prefault_turns_reported_not_judged_while_tbd():
    assert C.FAULT_PREFAULT_TURNS_JUDGED is None
    rec = tf3_record()
    rec["turn_logs"]["t0"]["move"]["core_rot_deg"] = 2.5
    res = _ev(rec)
    assert res["pass"]
    key = [k for k in res["info"] if k.startswith("prefault_turn")][0]
    assert any("[5.2 core-rot]" in x for x in res["info"][key])


# ---------------------------------------------------------------------------------------------------------------------
# §5.3 D8 per-handoff pose change (computed from phase_end_core_pose; judged only if JUDGE_HANDOFF_POSE is set)
# ---------------------------------------------------------------------------------------------------------------------
def _rot(axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    t = np.radians(deg)
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def _with_pose(rec, change=None):
    """Adds phase_end_core_pose (P-185 format) for every handoff of the plan; change: {k: (d_mm 3-vector, deg)} moves
    the core in the receiver's frame between the end of the close and the end of the settle."""
    f, t = {}, 0.0
    R0 = _rot((0.3, -0.2, 0.9), 25.0)
    for i, k in sorted(C.handoff_numbers(rec).items()):
        pre, recv = ("H", "B") if rec["ops"][i] == "b_receive" else ("R", "A")
        d, deg = (change or {}).get(k, ((0.0, 0.0, 0.0), 0.0))
        p0 = np.array([0.4, -0.1, 226.0 if recv == "B" else 173.0])
        for ph, p, R in ((f"{pre}2_{k}", p0, R0), (f"{pre}6_{k}", p0 + d, _rot((1, 2, -0.5), deg) @ R0)):
            t += 1.0
            other = "A" if recv == "B" else "B"
            f[ph] = {"t": t, recv: {"p_mm": list(map(float, p)), "R": R.tolist()},
                     other: {"p_mm": [9.0, 9.0, 9.0], "R": np.eye(3).tolist()}}
    rec[C.POSE_FIELD] = f
    return rec


def test_pose_field_name_and_content_pinned_to_writer_source():
    """The field read here is the one seq_tour writes, from handoff.py's rel() readings (source text, no import)."""
    seq = (D28 / "seq_tour.py").read_text(encoding="utf-8")
    assert f'"{C.POSE_FIELD}": phase_end_core_pose(poses, pose_t)' in seq
    assert 'e[side] = {"p_mm": [float(x) * 1e3 for x in p], "R": [[float(x) for x in row] for row in R]}' in seq
    hof = (EXP / "D26_handoff_pilot" / "handoff.py").read_text(encoding="utf-8")
    assert "return R.T @ (d.xpos[self.arm.core] - p), R.T @ d.xmat[self.arm.core].reshape(3, 3)" in hof


@pytest.mark.parametrize("deg", [0.0, 1e-4, 0.3, 1.999, 2.0, 45.0, 179.0])
def test_rotation_change_known_angle(deg):
    R0 = _rot((0.2, 0.9, -0.1), 33.0)
    R1 = _rot((0.3, -0.5, 0.8), deg) @ R0
    assert C._rot_change_deg(C._pose_rot(R0.tolist()), C._pose_rot(R1.tolist())) == pytest.approx(deg, abs=1e-7)


def _no_pose(rec):
    rec.pop(C.POSE_FIELD)
    return rec


def test_handoff_pose_judged_as_decided_p186():
    """P-186 (4) (brief #4 a): judged in clean tours and in TF1's non-faulted handoffs; no other fault tour."""
    assert C.JUDGE_HANDOFF_POSE is True and "JUDGE_HANDOFF_POSE" not in C.TBD
    assert not any(u.startswith("JUDGE_HANDOFF_POSE") for u in C.unresolved())
    res = _ev(_no_pose(clean_record()))                    # no pose field: NOT_CHECKABLE, the record fails
    assert not res["pass"] and res["info"]["handoff_pose"]["judged"] is True
    assert sum(f.startswith("[5.3 handoff-pose]") for f in res["failures"]) == 10
    res = _ev(_with_pose(clean_record(), {3: ((0.0, 0.0, 1.5), 0.0)}))
    assert not res["pass"] and [f for f in res["failures"] if "handoff-pose" in f][0].startswith(
        "[5.3 handoff-pose] handoff 3 ")
    agg = C.aggregate(_entries([clean_record()]))["per_handoff (G4-1)"]["pose_change"]
    assert agg["n"] == 10 and agg["statuses"]["PASS"] == 10 and agg["judged"] is True
    for build in (tf2_record, tf3_record, tf4_record, tf5_record):  # not judged in TF2-TF5, even with a 3 mm change
        rec = _with_pose(build(), {1: ((0.0, 0.0, 3.0), 0.0)})
        assert not any("handoff-pose" in f for f in _ev(rec)["failures"]), build.__name__
    rec = _no_pose(tf1_record())                           # TF1: the non-faulted handoffs are judged
    assert any(f.startswith("[5.5 S6 / 5.3 handoff-pose] handoff 1 ") for f in _ev(rec)["failures"])


def test_handoff_pose_reported_only_when_not_judged(monkeypatch):
    monkeypatch.setattr(C, "JUDGE_HANDOFF_POSE", None)
    res = _ev(_no_pose(clean_record()))                    # the pre-decision behaviour: reported, not judged
    assert res["pass"] and res["info"]["handoff_pose"]["judged"] is False
    assert {h["status"] for h in res["info"]["handoff_pose"]["handoffs"]} == {"NOT_CHECKABLE"}


@pytest.mark.parametrize("change,ok", [
    ({}, True),
    ({3: ((0.0, 0.0, 1.0), 0.0)}, True),                      # exactly 1.0 mm (226 -> 227, exact floats): inclusive
    ({3: ((0.0, 0.0, 1.0 + 1e-6), 0.0)}, False),
    ({2: ((0.0, 0.0, 0.0), 1.999)}, True),
    ({2: ((0.0, 0.0, 0.0), 2.001)}, False),
])
def test_handoff_pose_judged_when_set(monkeypatch, change, ok):
    monkeypatch.setattr(C, "JUDGE_HANDOFF_POSE", True)
    res = _ev(_with_pose(clean_record(), change))
    bad = [f for f in res["failures"] if f.startswith("[5.3 handoff-pose]")]
    assert (not bad) is ok and res["pass"] is ok, bad
    if not ok:
        assert len(bad) == 1 and "FAIL" in bad[0] and f"handoff {next(iter(change))} " in bad[0]


def test_handoff_pose_missing_or_invalid_never_passes(monkeypatch):
    monkeypatch.setattr(C, "JUDGE_HANDOFF_POSE", True)
    bad = [f for f in _ev(_no_pose(clean_record()))["failures"] if f.startswith("[5.3 handoff-pose]")]
    assert len(bad) == 10 and all("NOT_CHECKABLE" in f for f in bad)
    for mutate in (lambda f: f.pop("H6_1"),
                   lambda f: f["H2_1"]["B"].update(R=(np.eye(3) * 1.01).tolist()),
                   lambda f: f["H2_1"]["B"].update(R=np.diag([1.0, 1.0, -1.0]).tolist()),
                   lambda f: f["H2_1"]["B"].update(p_mm=[0.0, float("nan"), 0.0]),
                   lambda f: f["H2_1"].pop("B"),
                   lambda f: f["H6_1"].update(t=f["H2_1"]["t"])):
        rec = _with_pose(clean_record())
        mutate(rec[C.POSE_FIELD])
        bad = [f for f in _ev(rec)["failures"] if f.startswith("[5.3 handoff-pose]")]
        assert len(bad) == 1 and "handoff 1 " in bad[0] and "NOT_CHECKABLE" in bad[0], bad
    rec = _with_pose(clean_record())                         # translation over the limit fails even without rotation
    rec[C.POSE_FIELD]["H6_1"]["B"]["p_mm"][2] += 2.0
    rec[C.POSE_FIELD]["H6_1"]["B"]["R"] = None
    bad = [f for f in _ev(rec)["failures"] if f.startswith("[5.3 handoff-pose]")]
    assert len(bad) == 1 and ": FAIL:" in bad[0]


def test_handoff_pose_uses_the_last_close_attempt(monkeypatch):
    monkeypatch.setattr(C, "JUDGE_HANDOFF_POSE", True)
    rec = _with_pose(clean_record())
    f = rec[C.POSE_FIELD]
    f["H2_1#2"] = copy.deepcopy(f["H2_1"])                 # the retry's close end equals the settle's pose
    f["H2_1"]["B"]["p_mm"][0] += 5.0                         # the failed first attempt is 5 mm away
    f["H2_1#2"]["t"] = f["H2_1"]["t"] + 0.5
    h = C.handoff_pose_changes(rec)["handoffs"][0]
    assert h["close_phase"] == "H2_1#2" and h["status"] == "PASS" and h["translation_mm"] == pytest.approx(0.0)


def test_handoff_pose_in_tf1_excludes_only_the_faulted_handoff(monkeypatch):
    """Draft §5.5 S6: the faulted handoff is judged by S1/S2; every other handoff of a TF1 tour under §5.3."""
    monkeypatch.setattr(C, "JUDGE_HANDOFF_POSE", True)
    assert _ev(_with_pose(tf1_record()))["pass"]
    rec = _with_pose(tf1_record(), {3: ((0.0, 0.0, 3.0), 0.0)})            # the faulted handoff (op 4 = k 3)
    hs, rule = C.handoffs_judged_for_pose(rec)
    assert [k for k, _ in hs] == [1, 2, 4, 5, 6, 7, 8, 9, 10] and "k=3" in rule
    assert C.handoff_pose_failures(rec) == [] and _ev(rec)["pass"]
    rec = _with_pose(tf1_record(), {4: ((0.0, 0.0, 3.0), 0.0)})            # the next handoff: judged via S6
    res = _ev(rec)
    assert not res["pass"]
    assert [f for f in res["failures"] if "handoff-pose" in f][0].startswith("[5.5 S6 / 5.3 handoff-pose] handoff 4 ")
    rec = _with_pose(tf1_record(), {1: ((0.0, 0.0, 3.0), 0.0)})            # a handoff before the fault: judged
    assert not _ev(rec)["pass"]
    assert C.handoffs_judged_for_pose(dict(rec, fault=None))[0][2] == (3, "B")


def test_handoff_pose_only_completed_handoffs():
    rec = _truncate(_with_pose(clean_record()), 5, "H6_3", ["t0", "t2"], [1, 2, 3])
    assert [k for k, _ in C.handoffs_judged_for_pose(rec)[0]] == [1, 2, 3]


# ---------------------------------------------------------------------------------------------------------------------
# §5.6 aggregate verdict
# ---------------------------------------------------------------------------------------------------------------------
def _entries(recs):
    return [{"id": f"T{i}", "record": r} for i, r in enumerate(recs)]


def test_verdict_pass_not_passed_incomplete_invalid():
    recs = [clean_record(33000 + i, "c1" if i % 2 == 0 else "straddle") for i in range(4)] + [tf3_record()]
    res = C.aggregate(_entries(recs))
    assert res["status"] == "PASS" and res["clean"]["n"] == 4 and res["clean"]["failures"] == 0
    assert res["final"] is False and len(res["unresolved"]) == len(C.TBD) == 5
    assert res["clean"]["failure_rate_upper95"] == pytest.approx(1 - 0.05 ** 0.25)
    assert res["blocks"] == {"G4-1": {"n": 4, "pass": 4}, "G4-4": {"n": 1, "pass": 1}}
    bad = copy.deepcopy(recs)
    bad[1]["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
    res = C.aggregate(_entries(bad))
    assert res["status"] == "NOT PASSED" and list(res["failed"]) == ["T1"]
    ent = _entries(recs) + [{"id": "T9", "record": None}]
    assert C.aggregate(ent)["status"] == "INCOMPLETE"
    assert C.aggregate(ent, n_starts=6)["status"] == "NOT PASSED"
    assert C.aggregate(_entries(recs), integrity_problems=["ledger SHA-256 mismatch"])["status"] == "INVALID"
    assert C.aggregate(_entries(recs) + [{"id": "T9", "record": "{not json"}])["status"] == "INVALID"
    stored = copy.deepcopy(recs)
    stored[0]["pass"] = False                       # stored pass differs from the recomputation
    assert C.aggregate(_entries(stored))["status"] == "INVALID"
    stored[0]["pass"] = True
    assert C.aggregate(_entries(stored))["status"] == "PASS"


def test_stored_pass_rule(monkeypatch):
    """Brief #7: until decided a stored pass is compared; a) any stored pass is INVALID; b) compared."""
    assert C.STORED_PASS_RULE is None and any(u.startswith("STORED_PASS_RULE") for u in C.unresolved())
    agree = dict(clean_record(), **{"pass": True})
    monkeypatch.setattr(C, "STORED_PASS_RULE", "invalid_if_present")
    res = C.aggregate(_entries([agree]))
    assert res["status"] == "INVALID" and "carries a stored pass" in res["problems"][0]
    assert C.aggregate(_entries([clean_record()]))["status"] == "PASS"
    assert not any(u.startswith("STORED_PASS_RULE") for u in C.unresolved())
    monkeypatch.setattr(C, "STORED_PASS_RULE", "compare")
    assert C.aggregate(_entries([agree]))["status"] == "PASS"
    assert C.aggregate(_entries([dict(agree, **{"pass": False})]))["status"] == "INVALID"
    monkeypatch.setattr(C, "STORED_PASS_RULE", "drop")
    with pytest.raises(ValueError, match="STORED_PASS_RULE"):
        C.aggregate(_entries([clean_record()]))


def test_failure_reason_table(monkeypatch):
    """Brief #8: reasons are not assigned while the table is undecided; once registered, the first matching row (in
    registered order) gives the reason; [] means no reason. Report only: the status is unchanged."""
    bad = clean_record()
    bad["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
    bad["phases"]["C2_carry"]["robot_stand"] = 1
    res = C.aggregate(_entries([bad]))
    assert res["status"] == "NOT PASSED" and "undecided" in res["failure_reasons"]
    with pytest.raises(ValueError, match="brief #8"):
        C.failure_reason(res["failed"]["T0"])
    table = [[r"5\.1 .*", "OTHER"], [r"(5\.5 S6 / )?5\.3 contacts", "ROBOT_COLLISION"],
             [r"5\.2 core-(slip|rot)", "CONTACT_SLIP"]]
    monkeypatch.setattr(C, "FAILURE_REASON_TABLE", table)
    res = C.aggregate(_entries([bad]))
    assert res["status"] == "NOT PASSED"
    assert res["failure_reasons"]["T0"] == {"reason": "ROBOT_COLLISION",
                                            "criteria": ["5.2 core-slip", "5.3 contacts"]}
    assert C.failure_reason(res["failed"]["T0"], table[2:]) == "CONTACT_SLIP"
    monkeypatch.setattr(C, "FAILURE_REASON_TABLE", [])
    assert C.aggregate(_entries([bad]))["failure_reasons"]["T0"]["reason"] is None
    assert not any(u.startswith("FAILURE_REASON_TABLE") for u in C.unresolved())


def test_registered_block_must_match_the_records_fault():
    """Pre-review B2: a scored entry is never judged as another kind (G4-4 entry, record without its fault)."""
    ent = [{"id": "G4-4/t1", "record": clean_record(), "block": "G4-4"}]
    res = C.aggregate(ent)
    assert res["status"] == "INVALID" and "registered block G4-4" in res["problems"][0]
    assert C.aggregate([{"id": "G4-4/t1", "record": tf3_record(), "block": "G4-4"}])["status"] == "PASS"
    assert C.aggregate([{"id": "G4-5/t1", "record": tf3_record(), "block": "G4-5"}])["status"] == "INVALID"
    assert C.aggregate([{"id": "G4-1/t1", "record": clean_record(), "block": "G4-1"}])["status"] == "PASS"


def test_verdict_reports_plans_and_maxima():
    res = C.aggregate(_entries([clean_record()]), excluded=3, compile_failures=3, n_draws=100)
    assert res["plans"]["fraction"] == 0.06 and res["plans"]["above_stop_fraction"] is True
    assert res["per_turn_max (G4-1)"]["n_turns"] == 6
    assert res["per_turn_max (G4-1)"]["core_rot_deg"] == pytest.approx(0.29)
    assert res["per_handoff (G4-1)"]["n_handoffs"] == 10


def test_cp_upper():
    assert C.cp_upper(0, 20) == pytest.approx(1 - 0.05 ** (1 / 20))
    assert C.cp_upper(0, 100) == pytest.approx(0.0295, abs=5e-4)          # G2_REPORT: 0/100 -> 3.0 %
    assert C.cp_upper(5, 5) == 1.0
    from scipy.stats import beta
    for k, n in ((1, 20), (3, 20), (2, 10), (7, 30)):
        assert C.cp_upper(k, n) == pytest.approx(float(beta.ppf(0.95, k + 1, n - k)), abs=1e-9)


def test_unresolved_lists_every_tbd():
    assert set(C.TBD) == {"N_FAULT_PER_TF", "TF5_EXPECTED_RESTATED", "FAULT_PREFAULT_TURNS_JUDGED",
                          "STORED_PASS_RULE", "FAILURE_REASON_TABLE"}
    assert all(getattr(C, k) is None for k in C.TBD)
    assert len(C.unresolved()) == 5


# ---------------------------------------------------------------------------------------------------------------------
# independence (§7.5)
# ---------------------------------------------------------------------------------------------------------------------
def test_criteria_imports_nothing_from_the_executor():
    imps = C.module_imports(E9 / "criteria.py")
    assert not imps & set(C.EXECUTOR_MODULES)
    assert imps <= {"__future__", "ast", "math", "re", "sys", "types", "pathlib", "rubiknetic"}, imps
    assert C.module_imports(C.ANALYZE_FAULTS_PATH) <= C._AF_ALLOWED_IMPORTS
    code = ("import sys, importlib.util as u; s = u.spec_from_file_location('c', sys.argv[1]); m = u.module_from_spec(s);"
            " s.loader.exec_module(m); m.analyze_faults(); bad = [x for x in sys.modules if x.split('.')[0] in "
            "('seq_tour', 'handoff', 'signals', 'two_arm', 'mujoco', 'trials', 'tour', 'fresh_run', "
            "'scored') or x.startswith('rubiknetic.cube_physics')]; print(bad); sys.exit(1 if bad else 0)")
    r = subprocess.run([sys.executable, "-c", code, str(E9 / "criteria.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


# ---------------------------------------------------------------------------------------------------------------------
# the limit copies agree with the executor (parsed from source; no executor import, no MuJoCo model)
# ---------------------------------------------------------------------------------------------------------------------
_NOLIT = object()


def _lit(node):
    """literal_eval, or for a dict the literal part of it (non-literal values dropped)."""
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError):
        if isinstance(node, ast.Dict):
            out = {}
            for k, v in zip(node.keys, node.values):
                kk, vv = (_lit(k) if k is not None else _NOLIT), _lit(v)
                if kk is not _NOLIT and vv is not _NOLIT:
                    out[kk] = vv
            return out
        return _NOLIT


def _consts(path: Path) -> dict:
    """Top-level NAME = literal and A, B = lit, lit assignments of a module, from source (nothing imported)."""
    out = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if not isinstance(node, ast.Assign):
            continue
        for tgt in node.targets:
            pairs = [(tgt, node.value)] if isinstance(tgt, ast.Name) else (
                list(zip(tgt.elts, node.value.elts)) if isinstance(tgt, ast.Tuple) and isinstance(node.value, ast.Tuple)
                else [])
            for t, v in pairs:
                if isinstance(t, ast.Name) and (val := _lit(v)) is not _NOLIT:
                    out[t.id] = val
    return out


EXP = REPO / "experiments"
SEQ = _consts(D28 / "seq_tour.py")
TWO = _consts(EXP / "D18_two_arm_m7" / "two_arm.py")
SCO = _consts(REPO / "src" / "rubiknetic" / "cube_physics" / "scored.py")["THRESHOLDS"]
SIG = _consts(EXP / "D26_handoff_pilot" / "signals.py")
HOF = _consts(EXP / "D26_handoff_pilot" / "handoff.py")
G2T = _consts(EXP / "E8_scored_g2" / "trials.py")
AFC = _consts(D28 / "analyze_faults.py")

# criteria constant -> (executor value, where)
CHECKED = {
    "TURN_ERROR_MAX_DEG": (SCO["turn_error_deg"], "scored.THRESHOLDS via two_arm.T"),
    "NONTARGET_DRIFT_MAX_DEG": (SCO["nontarget_drift_deg"], "scored.THRESHOLDS via two_arm.T"),
    "ROLLBACK_ROT_MAX_DEG": (SCO["nontarget_drift_deg"], "G2 rollback uses the drift threshold"),
    "PEN_CUBIE_MAX_MM": (SCO["penetration_mm"], "scored.THRESHOLDS"),
    "CORE_ROT_MOVE_MAX_DEG": (TWO["CORE_ROT_MOVE_DEG"], "two_arm.py"),
    "JAM_FT_STOP_NM": (TWO["FT_STOP"], "two_arm.py"),
    "JAM_FT_N": (TWO["FT_N"], "two_arm.py"),
    "JAM_STALL_LAG_DEG": (TWO["STALL_LAG_DEG"], "two_arm.py"),
    "JAM_STALL_HOLD_S": (TWO["STALL_HOLD_S"], "two_arm.py"),
    "R2_AP_MM": (SEQ["R2_AP_MM"], "seq_tour.py"),
    "R2_N": (SEQ["R2_N"], "seq_tour.py"),
    "A7D_WIN_S": (SEQ["A7D_WIN_S"], "seq_tour.py"),
    "A7D_MIN_N": (SEQ["A7D_MIN_N"], "seq_tour.py"),
    "RETRY_MAX_TOUR": (SEQ["RETRY_MAX_TOUR"], "seq_tour.py"),
    "FAULT_OP_KIND": (SEQ["FAULTS"], "seq_tour.py"),
    "SIGNALS_ACTIVE": (SIG["ACTIVE"], "signals.py"),
    "A2_BAND_APB_MM": (tuple(SIG["THRESHOLDS"]["dev3"]["band"]["apB"]), "signals.py dev3"),
    "A2_BAND_APA_MM": (tuple(SIG["THRESHOLDS"]["dev3"]["band"]["apA"]), "signals.py dev3"),
    "I1_WITNESS_N": (SIG["THRESHOLDS"]["dev3"]["witness"], "signals.py dev3"),
    "A7D_SEP_MM": (SIG["THRESHOLDS"]["dev3"]["a7e_sep_ap_mm"], "signals.py dev3 (A7d uses A7e's separation)"),
    "A7D_SEP_VERT_MM": (SIG["THRESHOLDS"]["dev3"]["a7e_sep_ap_vert_mm"], "signals.py dev3"),
    "HOLDS": (tuple(HOF["HOLDS"]), "handoff.py HOLDS keys"),
    # G2 trial constants used by the G4 start code (fresh_run.void_reasons -> trials._pre_t0_reasons) and G2 limits
    "STAND_DROP_SHIFT_MAX_MM": (G2T["DROP_SHIFT_MM"], "E8_scored_g2/trials.py (fresh_run void_reasons)"),
    "T0_OFFSET_MAX_MM": (G2T["T0_OFFSET_MM"], "E8_scored_g2/trials.py (fresh_run void_reasons)"),
    "START_CONTACT_KEYS": (tuple(G2T["CONTACT_ZERO"]), "E8_scored_g2/trials.py (fresh_run void_reasons)"),
    "SIM_DT_S": (G2T["SIM_DT"], "E8_scored_g2/trials.py"),
    "MAGNET_TILT_MAX_DEG": (G2T["MAGNET_TILT_MAX_DEG"], "E8_scored_g2/trials.py"),
    "RESIDUAL_END_MAX_DEG": (G2T["RESIDUAL_END_MAX_DEG"], "E8_scored_g2/trials.py"),
    "CORE_SLIP_MOVE_MAX_MM": (G2T["MOVE_SLIP_MM"], "E8_scored_g2/trials.py (seq_tour does not judge it, §11.3)"),
    # analyze_faults.py (§5.5 is defined as its signals)
    "RETRY_MAX_HANDOFF": (AFC["RETRY_MAX_HANDOFF"], "analyze_faults.py (no named executor constant)"),
    "TF5_MAX_LATENCY_S": (AFC["TF5_MAX_LATENCY_S"], "analyze_faults.py (judged from last contact, P-185 (2))"),
    "TF5_CONTACT_N": (AFC["CONTACT_N"], "analyze_faults.py CONTACT_N (TF5 last contact, P-185 (2))"),
    "TF5_CONTACT_GONE_S": (AFC["CONTACT_GONE_S"], "analyze_faults.py CONTACT_GONE_S (TF5 last contact, P-185 (2))"),
    "TIME_EPS_S": (AFC["TIME_EPS_S"], "analyze_faults.py (float tolerance of time comparisons)"),
    "CONTACT_KEYS": (tuple(AFC["COUNT_KEYS"]), "analyze_faults.py COUNT_KEYS"),
}
# no executor counterpart: the value comes from the draft text / decision log only
DOCUMENTED_ONLY = {
    "HANDOFF_POSE_MAX_MM": "HD §6.4, draft §5.3 (not computed by the executor; D8)",
    "HANDOFF_POSE_MAX_DEG": "HD §6.4, draft §5.3",
    "MOVES_PER_TOUR": "draft §1/§3 (six-move sequences)",
    "SCORED_SEED_RANGE": "P-183 D3 (seq_tour SEEDS_OK is a development guard to be changed, §7.1)",
    "DRAW_OFFSET": "draft §3.3",
    "DRAW_REPLACEMENT_STEP": "draft §3.3",
    "N_CLEAN": "P-183 D2",
    "N_CLEAN_PER_HOLD": "P-183 D2",
    "CP_CONFIDENCE": "draft §5.6 (G2's form)",
    "MAX_STARTS": "draft §7.3 (runner)",
    "EXCLUSION_STOP_FRACTION": "P-183 D6",
    "N_FAULT_MIN": "draft §4 sizing rule",
    "MODEL_AUDIT_KEYS": "draft §5.1 (G2 analyze.py keys; not in the seq_tour record today)",
    "VOID_START_FAILS": "P-183 D5 (a)",
    "CLEAN_RETRY_ALLOWED": "P-183 D4 (a)",
    "FAULT_BLOCK": "draft §4 table",
    "TRACE_T_COL": "D26 handoff.Handoff.step trace row layout (no named constant; analyze_faults reads column 0)",
    "TRACE_TIP_FORCE_COLS": "D26 handoff.Handoff.step trace row layout (analyze_faults slices columns 3:7)",
    "POSE_ORTHO_TOL": "validity tolerance of a stored rotation (not a margin; handoff_pose.py uses the same 1e-6)",
    "JUDGE_HANDOFF_POSE": "P-186 (4) (brief #4 a): judged in clean tours and TF1's non-faulted handoffs",
    "STORED_PASS_RULES": "brief #7 options a / b (the decided value is the TBD STORED_PASS_RULE)",
}
NOT_LIMITS = {"HERE", "REPO", "ANALYZE_FAULTS_PATH", "EXECUTOR_MODULES", "TBD", "TURN_CONTACT_KEYS", "TURN_MAX_KEYS",
              "SOLVED",                      # SOLVED: cube_logic's solved state, imported
              "POSE_FIELD"}                  # record field name (seq_tour.phase_end_core_pose, P-185)


@pytest.mark.parametrize("name", sorted(CHECKED))
def test_limit_copy_equals_executor_value(name):
    ours, (theirs, where) = getattr(C, name), CHECKED[name]
    if isinstance(ours, tuple):
        theirs = tuple(theirs)
    assert ours == theirs, (name, ours, theirs, where)


def test_every_constant_is_checked_documented_or_tbd():
    names = {n for n in vars(C) if n.isupper() and not n.startswith("_")}
    unaccounted = names - set(CHECKED) - set(DOCUMENTED_ONLY) - set(C.TBD) - NOT_LIMITS
    assert not unaccounted, unaccounted
    assert not set(CHECKED) & set(DOCUMENTED_ONLY)
    assert C.FAULT_OP_KIND == {k: v["op_kind"] for k, v in AFC["EXPECTED"].items()}
    assert C.PEN_CUBIE_MAX_MM == AFC["PEN_CUBIE_MM"] == G2T["PEN_MM"]


# ---------------------------------------------------------------------------------------------------------------------
# committed development records (read-only): the criteria run; verdicts reported, not asserted
# ---------------------------------------------------------------------------------------------------------------------
REAL = sorted(glob.glob(str(D28 / "seq_dev" / "s4_regress" / "tour_*.json")) +
              glob.glob(str(D28 / "seq_dev" / "faultpilot" / "tour_*.json")))


def test_real_records_run_without_exceptions():
    assert REAL, "no committed records found"
    lines, entries = [], []
    for p in REAL:
        rec = json.loads(Path(p).read_text(encoding="utf-8"))
        tp = Path(p).with_name("trace_" + Path(p).stem[len("tour_"):] + ".npz")
        res = C.evaluate_record(rec, trace=np.load(tp, allow_pickle=True)["tr"] if tp.exists() else None)
        assert isinstance(res["failures"], list) and isinstance(res["pass"], bool)
        ids = {}
        for f in res["failures"]:
            i = f.split("]")[0] + "]"
            ids[i] = ids.get(i, 0) + 1
        lines.append(f"{Path(p).parent.name}/{Path(p).name}: kind={res['kind']} pass={res['pass']} "
                     f"failures={len(res['failures'])} {ids}")
        common = ("model_audit not recorded", "sim_time_s not recorded", "t0_solved not recorded",
                  "numerical_failures not recorded", "observed_state not recorded")
        lines += [f"    {f[:170]}" for f in res["failures"] if not any(c in f for c in common)]
        entries.append({"id": Path(p).name, "record": rec})
    agg = C.aggregate(entries)
    lines.append(f"aggregate: status={agg['status']} final={agg['final']} blocks={agg['blocks']}")
    warnings.warn("G4 criteria on committed development records (UNSCORED; reported, not asserted):\n  "
                  + "\n  ".join(lines))
