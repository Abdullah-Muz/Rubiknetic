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
import math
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


AIMCHK = _load("g4_aim_check", E9 / "aim_check.py")
_HANDS = ([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]], [[0.0, 0.0, -1.0], [1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])


def plan_ops(rec_ops) -> list[dict]:
    """The compiled-plan operations of a record's ops, with a made-up side, grasp name, hand and carry wherever a real
    plan has them (what the reckoning of the aiming angles reads)."""
    out, n = [], 0
    for o in rec_ops:
        kind, _, mv = str(o).partition(":")
        if kind == "turn":
            out.append({"op": "turn", "move": mv, "side": "+y"})
        elif kind == "carry":
            out.append({"op": "carry", "plan": {"Qc": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]}})
        else:
            n += 1
            out.append({"op": kind, "A_gid": f"g{n}:c1:U", "plan": {"chosen": {"R_grasp": _HANDS[n % 4 // 2]}}})
    return out


def _angles(rec) -> dict | None:
    """The record's own angles, handed to the judge as if worked out from its plan: these synthetic records have no plan
    file. That the judge refuses other angles, or none, is tested in test_aim_*."""
    a = rec.get("aim") if isinstance(rec, dict) else None
    return copy.deepcopy(a["angles_deg"]) if isinstance(a, dict) else None


def _judge(rec, *a, **kw):
    return C.evaluate_record(rec, *a, **{"aim_angles": _angles(rec), **kw})


def _agg(entries, *a, **kw):
    return C.aggregate([{"aim_angles": _angles(e.get("record")), **e} for e in entries], *a, **kw)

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
                         "A7d": [0.15, 0.11], "retry_max_tour": 3, "A7d_fingers": True, "A7d_finger_horizon_s": 1.2,
                         "aim": C.AIM_NUMBERS_SHA256},
        "aim": {"angles_deg": AIMCHK.expected({"ops": plan_ops(ops)}),
                "not_aimed": {t_: "no receive of arm A directly before it" for t_ in C.aim_places(ops)[1]}},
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
    return _judge(rec, trace=trace)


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


def _ends_in_a_gap():
    """The cube touches until 0.05 s before the end: too short a gap for a last contact, and no contact at the last sample."""
    return tf5_trace(t_last=40.95)


# P-295 (user, 2026-12-30): no last contact, the cube still touches a fingertip at the end of the recording -> in time
def test_tf5_still_touching_at_the_end_of_the_recording_passes():
    res = _assert_pass_with(tf5_record(), tf5_trace(t_last=99.0))
    lat = res["info"]["tf5_latency"]
    assert lat["status"] == "PASS" and lat["in_contact_at_end"] is True and lat["problems"] == []
    assert lat["t_last_contact"] is None and lat["latency_last_contact_s"] is None
    assert _assert_pass_with(tf5_record(), tf5_trace(t_last=99.0).tolist())


def _assert_pass_with(rec, trace):
    res = _ev(rec, trace)
    assert res["pass"], res["failures"]
    return res


def _late_then_touching():
    """The cube leaves the fingers at 39.90 s and touches again from 40.30 s to the end: the first last contact decides."""
    tr = tf5_trace(t_last=39.90)
    tr[tr[:, 0] >= 40.30, 6] = 0.9
    return tr


def _damaged(how):
    """_late_then_touching with its gap hidden: a stop 0.25 s too late must not pass because the recording is damaged."""
    tr = _late_then_touching()
    gap = (tr[:, 0] >= 39.90 - 1e-9) & (tr[:, 0] < 40.30 - 1e-9)
    if how == "nan":
        tr[gap, 3:7] = np.nan
        return tr
    return tr[~gap] if how == "rows" else tr[tr[:, 0] >= 40.30 - 1e-9]


def _touching(change=None, **kw):
    tr = tf5_trace(t_last=99.0, **kw)
    if change:
        change(tr)
    return tr


@pytest.mark.parametrize("name, trace, status", [
    ("left the fingers, stopped 0.25 s later, touched again", _late_then_touching(), "FAIL"),
    ("last sample just below 0.05 N", _touching(lambda tr: tr.__setitem__((-1, slice(3, 7)), 0.0499)), "NOT_CHECKABLE"),
    ("last force missing", _touching(lambda tr: tr.__setitem__((-1, 4), np.nan)), "NOT_CHECKABLE"),
    ("left, stopped too late, touched again; the gap is NaN", _damaged("nan"), "NOT_CHECKABLE"),
    ("the same; the rows of the gap are missing", _damaged("rows"), "NOT_CHECKABLE"),
    ("the same; the recording starts after the gap", _damaged("start"), "NOT_CHECKABLE"),
    ("one row missing", np.delete(_touching(), 100, axis=0), "PASS"),
    ("two rows missing", np.delete(_touching(), [100, 101], axis=0), "NOT_CHECKABLE"),
    ("recording ends before the decision", _touching(t_end=40.10), "NOT_CHECKABLE"),
    ("last sample exactly 0.05 N", _touching(lambda tr: tr.__setitem__((-1, 4), 0.05)), "PASS"),
])
def test_tf5_the_rule_p295_is_no_wider_than_its_words(name, trace, status):
    rec = tf5_record()
    rec["first_unsupported_t"] = 39.80
    res = _ev(rec, trace)
    assert res["info"]["tf5_latency"]["status"] == status, name
    assert res["pass"] is (status == "PASS") and ("[5.5 TF5-latency]" in _ids(res)) is (status != "PASS")


def test_tf5_p295_needs_the_robots_own_stop():
    for change in ({"safe_stop": None}, {"safe_stop": {"k": 3, "op": 4, "reason": "carry loss suspected", "t": 40.2, "state": "UNKNOWN"}},
                   {"first_unsupported_t": None}, {"first_unsupported_t": 99.0}):
        res = _ev({**tf5_record(), **change}, tf5_trace(t_last=99.0))
        assert not res["pass"] and res["info"]["tf5_latency"]["status"] == "NOT_CHECKABLE", change


def test_tf5_latency_missing_trace_or_last_contact_is_not_checkable_and_fails():
    for res in (_judge(tf5_record()), _ev(tf5_record(), None), _ev(tf5_record(), np.zeros((0, 13))),
                _ev(tf5_record(), _ends_in_a_gap())):
        assert not res["pass"]
        assert any(f.startswith("[5.5 TF5-latency] NOT_CHECKABLE") for f in res["failures"]), res["failures"]
        assert res["info"]["tf5_latency"]["status"] == "NOT_CHECKABLE"
    assert "trace missing" in " ".join(_judge(tf5_record())["failures"])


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


# ---- TF5 branch (ii) "A2/I1 failed (A separated)" (P-184 (2); P-187 #10 a) ------------------------------------------
def tf5_branch2_record(t_fail: float = 40.6) -> dict:
    """TF5 stopped by branch (ii): A's early release (H4_3) reads A7d "ok", B closes (H2_3), A2 fails while A is
    separated -> SAFE_STOP "A2/I1 failed (A separated)", UNKNOWN, no retry (seq_tour b_receive order)."""
    rec = _truncate(clean_record(33503), 4, "H1_3", ["t0", "t2"], [1, 2, 3])
    rec["fault"] = {"id": "TF5", "op": 4, "op_kind": "b_receive"}
    for n in ("H4_3", "H2_3", "BACK_3", "SAFE_STOP"):
        rec["phases"][n] = _ph()
    rec["phases"]["H4_3"] = _ph(unsupported_steps=300, min_support=0)
    ok = {"k": 3, "result": "ok", "sep_mm": 57.0, "t_sep": 40.0, "mean_N": 0.3, "t_decision": 40.15}
    rec["A7d_log"] = [a for a in rec["A7d_log"] if a["k"] != 3] + [ok]
    miss = {"attempt": 1, "A2_ok": False, "I1_ok": None, "aperture_end_mm": 70.0}
    rec["handoff_logs"]["3"] = {"attempts": [miss], "A7d": [dict(ok)]}
    rec["online_decisions"] = [o for o in rec["online_decisions"] if not o["phase"].startswith("H2_3")]
    rec["online_decisions"].append(dict(_fail_decision(3), t=t_fail))
    rec["first_unsupported_t"] = 39.95
    rec["unsupported_steps_total"] = 300
    rec["safe_stop"] = {"k": 3, "op": 4, "reason": "A2/I1 failed (A separated)", "t": t_fail + 0.5, "state": "UNKNOWN"}
    rec["state_label"] = "UNKNOWN"
    rec["state_matches_expected"] = False
    return rec


def test_tf5_expected_restated_as_decided():
    """§4.1 / §10 item 9 (P-187 #10 a): TF5 = (i) A7d or (ii) "A2/I1 failed (A separated)", SAFE_STOP, UNKNOWN, no
    retry; the reason strings are seq_tour's; analyze_faults.EXPECTED says the same."""
    x = C.TF5_EXPECTED_RESTATED
    assert x == {"decision": "SAFE_STOP", "state": "UNKNOWN", "retries": 0,
                 "rules": ("A7d", "A2/I1 failed (A separated)")}
    assert not any(u.startswith("TF5_EXPECTED_RESTATED") for u in C.unresolved())
    seq = (D28 / "seq_tour.py").read_text(encoding="utf-8")
    assert 'return out, "A2/I1 failed (A separated)"' in seq and 'return out, "A7d: drop suspected"' in seq
    assert C.tf5_stop_rule({"safe_stop": {"reason": "A7d: drop suspected"}}) == "A7d"
    assert C.tf5_stop_rule({"safe_stop": {"reason": "A2/I1 failed (A separated)"}}) == x["rules"][1]
    for reason in ("A2/I1 failed", "jam_stop", None):
        assert C.tf5_stop_rule({"safe_stop": {"reason": reason}}) is None
    assert C.tf5_stop_rule({"safe_stop": None}) is None
    AFE = AFC["EXPECTED"]["TF5"]
    assert (AFE["decision"], AFE["state"], AFE["op_kind"]) == (x["decision"], x["state"], "b_receive")
    assert "A7d" in AFE["rule"] and "A separated" in AFE["rule"]


def test_tf5_branch2_passes_s1_and_latency_judged_on_the_failing_a2i1_decision():
    rec = tf5_branch2_record()
    res = _ev(rec, tf5_trace(t_last=40.5))
    assert res["pass"], res["failures"]
    lat = res["info"]["tf5_latency"]
    assert lat["stop_rule"] == "A2/I1 failed (A separated)" and lat["t_decision"] == pytest.approx(40.6)
    assert lat["status"] == "PASS" and lat["latency_last_contact_s"] == pytest.approx(0.1, abs=1e-6)
    assert lat["latency_first_unsupported_s (reported)"] == pytest.approx(0.65)
    sigs, _ = C.fault_signals(rec)
    assert sigs[0]["status"] == "PASS" and sigs[0]["checks"]["A2/I1_failed_at_fault_handoff"] is True
    assert sigs[0]["facts"]["tf5_branch"] == "(ii) A2/I1 failed (A separated)"


@pytest.mark.parametrize("t_fail, ok", [(40.7, True), (40.705, False)])
def test_tf5_branch2_latency_boundary_exactly_0_2_s(t_fail, ok):
    res = _ev(tf5_branch2_record(t_fail), tf5_trace(t_last=40.5))
    assert res["info"]["tf5_latency"]["latency_last_contact_s"] == pytest.approx(t_fail - 40.5, abs=1e-6)
    assert res["pass"] is ok, res["failures"]
    assert ("[5.5 TF5-latency]" in _ids(res)) is (not ok)
    if not ok:
        assert "A2/I1 failed (A separated) decision" in " ".join(res["failures"])


def test_tf5_branch2_needs_the_failing_decision_and_no_a7d_drop():
    rec = tf5_branch2_record()
    rec["online_decisions"] = [o for o in rec["online_decisions"] if o.get("ok") is not False]
    res = _ev(rec, tf5_trace(t_last=40.5))
    assert "[5.5 TF5-latency]" in _ids(res) and "[5.5 S1]" in _ids(res)
    assert "no failing A2/I1 online decision" in " ".join(res["failures"])
    rec = tf5_branch2_record()                                      # (ii) only "if (i) has not fired"
    drop = {"k": 3, "result": "drop", "sep_mm": 57.0, "t_sep": 40.0, "mean_N": 0.05, "t_decision": 40.15}
    rec["A7d_log"][-1] = drop
    rec["handoff_logs"]["3"]["A7d"] = [dict(drop)]
    res = _ev(rec, tf5_trace(t_last=40.5))
    assert "[5.5 S1]" in _ids(res) and "A7d_not_fired_at_fault_handoff" in " ".join(res["failures"])


def test_tf5_other_stops_are_not_tf5_decisions():
    rec = tf5_branch2_record()
    rec["safe_stop"]["reason"] = "A2/I1 failed"                     # A not separated: the TF2 rule, not TF5's
    res = _ev(rec, tf5_trace(t_last=40.5))
    assert not res["pass"] and res["info"]["tf5_latency"]["stop_rule"] is None
    assert "[5.5 S1]" in _ids(res) and "not stopped by a TF5 rule" in " ".join(res["failures"])
    rec = tf5_branch2_record()
    rec["safe_stop"]["state"] = rec["state_label"] = "KNOWN"        # branch (ii) is UNKNOWN (P-184 (2))
    assert "[5.5 S5]" in _ids(_ev(rec, tf5_trace(t_last=40.5)))


@pytest.mark.parametrize("build", [tf1_record, tf2_record, tf3_record, tf4_record, tf5_record])
def test_prefault_turn_failure_fails_the_fault_trial(build):
    """P-187 #9 a: §5.2 applies to the turns before the fault in every fault tour; a failure there fails the trial."""
    assert C.FAULT_PREFAULT_TURNS_JUDGED is True
    assert not any(u.startswith("FAULT_PREFAULT_TURNS_JUDGED") for u in C.unresolved())
    assert _ev(build())["pass"]
    rec = build()
    rec["turn_logs"]["t0"]["move"]["core_rot_deg"] = 2.5                    # t0 = op 0, before every fault op
    res = _ev(rec)
    assert not res["pass"] and "[5.2 core-rot]" in _ids(res), res["failures"]
    assert not any(k.startswith("prefault_turn") for k in res["info"])
    rec = build()
    rec["turn_logs"]["t0"]["move"]["jam_stop"] = {"t": 5.0, "by": "ft", "tau_z_Nm": 1.2}   # clean-tour guard applies
    assert "[5.2 guard]" in _ids(_ev(rec))


def test_prefault_turns_exclude_the_faulted_turn_and_later_turns():
    """TF3/TF4 fault op 3 is turn t2: it is judged by S1 only (its failure is the expected fault), not by §5.2; the
    TF1 turns after the fault stay S6's ([5.5 S6] ids)."""
    assert [x for x in C.prefault_turn_failures(tf3_record())] == []        # t2's jam / missing observed move skipped
    rec = tf3_record()
    rec["turn_logs"]["t0"]["move"]["core_rot_deg"] = 2.5
    got = C.prefault_turn_failures(rec)
    assert got and all(x.startswith("[5.2 core-rot] t0 ") for x in got), got
    rec = tf1_record()
    tags = _tags(rec)
    rec["turn_logs"][tags[-1]]["move"]["core_rot_deg"] = 2.5                # after the fault: S6
    ids = _ids(_ev(rec))
    assert "[5.5 S6]" in ids and "[5.2 core-rot]" not in ids
    rec = tf3_record()
    rec["fault"]["op"] = "3"                                                # not an integer: no turn judged here
    assert C.prefault_turn_failures(rec) == [] and "[5.5 fault-definition]" in _ids(_ev(rec))


def test_prefault_turns_reported_only_when_switched_off(monkeypatch):
    monkeypatch.setattr(C, "FAULT_PREFAULT_TURNS_JUDGED", False)
    rec = tf3_record()
    rec["turn_logs"]["t0"]["move"]["core_rot_deg"] = 2.5
    res = _ev(rec)
    assert res["pass"]
    key = [k for k in res["info"] if k.startswith("prefault_turn")][0]
    assert any("[5.2 core-rot]" in x for x in res["info"][key])


# ---- P-188 D-2 a: §5.3 on the operations before the fault op of a TF2-TF5 tour ---------------------------------------
# tf2/tf5: fault op 4 = b_receive k3 (first phase Z_3); tf3/tf4: fault op 3 = turn t2 (first phase Z_t2). Before the
# fault op in every one: H0, turn t0 (op 0), handoff 1 (op 1, B receives), handoff 2 (op 2, A receives).
PREFAULT_BUILDS = [tf2_record, tf3_record, tf4_record, tf5_record]


def _a7d_watch_drop(rec, k):
    rec["A7d_log"].append({"k": k, "mode": "watch", "result": "drop", "min_mean_N": 0.05, "mean_N": 0.05})


@pytest.mark.parametrize("build", PREFAULT_BUILDS)
@pytest.mark.parametrize("what,mut,cid", [
    ("contact in B's close", lambda r: r["phases"]["H3_1"].update(robot_stand=1), "5.3 contacts"),
    ("arm-arm contact in A's receive", lambda r: r["phases"]["R4_2"].update(arm_arm=2), "5.3 contacts"),
    ("contact in a pre-fault turn's phase", lambda r: r["phases"]["TP_t0"].update(robot_table=1), "5.3 contacts"),
    ("unsupported steps", lambda r: r["phases"]["H5_1"].update(unsupported_steps=3), "5.3 support"),
    ("support field missing", lambda r: r["phases"]["R2_2"].pop("unsupported_steps"), "5.3 support"),
    ("penetration", lambda r: r["phases"]["H4_1"].update(pen_cubie=0.51), "5.3 penetration"),
    ("pose change", lambda r: _with_pose(r, {2: ((0.0, 0.8, 0.8), 0.0)}), "5.3 handoff-pose"),
    ("pose rotation", lambda r: _with_pose(r, {1: ((0.0, 0.0, 0.0), 2.5)}), "5.3 handoff-pose"),
    ("pose field missing", lambda r: _no_pose(r), "5.3 handoff-pose"),
    ("A7d drop", lambda r: _a7d_watch_drop(r, 1), "5.3 A7d-drop"),
])
def test_prefault_handoff_failure_fails_the_fault_trial(build, what, mut, cid):
    """P-188 D-2 a: §5.3 applies to the operations before the fault op in TF2-TF5; a failure there fails the trial
    with the plain §5.3 id (as P-187 #9 a's pre-fault turns keep their §5.2 ids)."""
    assert C.FAULT_PREFAULT_HANDOFFS_JUDGED is True and C.PREFAULT_FAULTS == ("TF2", "TF3", "TF4", "TF5")
    assert _ev(build())["pass"]
    rec = build()
    mut(rec)
    res = _ev(rec)
    assert not res["pass"] and f"[{cid}]" in _ids(res), res["failures"]
    assert any(f.startswith(f"[{cid}]") for f in C.prefault_handoff_failures(rec))
    if cid in ("5.3 contacts", "5.3 support", "5.3 penetration"):
        assert all("pre-fault phase" in f for f in res["failures"] if f.startswith(f"[{cid}]"))


@pytest.mark.parametrize("build", PREFAULT_BUILDS)
def test_prefault_retries_judged_as_in_a_clean_tour(build):
    """D4 (a) in the pre-fault part: a successful retry at handoff 1 is allowed; a retry that does not end in a passing
    attempt, or an attempts log that disagrees with the H1 phases, fails [5.3 retries]."""
    def with_retry(last_ok=True):
        rec = build()
        _receive_fail_phases(rec, 1, second_ok=True, upto_back=False)
        hl = rec["handoff_logs"]["1"]
        hl["attempts"] = [{"attempt": 1, "A2_ok": False, "I1_ok": None, "aperture_end_mm": 70.0},
                          dict(hl["attempts"][0], attempt=2) if last_ok else
                          {"attempt": 2, "A2_ok": False, "I1_ok": None, "aperture_end_mm": 70.0}]
        rec["online_decisions"].insert(0, _fail_decision(1))
        rec["retries"] += 1
        return rec
    res = _ev(with_retry())
    assert res["pass"], res["failures"]
    res = _ev(with_retry(last_ok=False))
    assert [f for f in res["failures"] if f.startswith("[5.3 retries]")] == [
        "[5.3 retries] pre-fault handoff 1: retry in the pre-fault part of a fault tour not followed by a passing "
        "attempt"]
    rec = with_retry()
    rec["handoff_logs"]["1"]["attempts"] = rec["handoff_logs"]["1"]["attempts"][1:]
    assert "[5.3 retries]" in _ids(_ev(rec))


@pytest.mark.parametrize("build", PREFAULT_BUILDS)
def test_faulted_op_and_later_ops_not_judged_under_5_3(build):
    """The faulted op stays with S1-S6 and the ops after it are not judged under §5.3: contacts, support and
    penetration in the faulted op's phases or in SAFE_STOP, an A7d drop or a pose change at the faulted handoff or a
    later one give no [5.3 ...] failure (penetration stays judged by [5.5 penetration] in every phase)."""
    rec = build()
    fsfx = "t2" if build in (tf3_record, tf4_record) else "3"
    pre, why = C.prefault_phase_names(rec)
    assert why is None and pre == list(rec["phases"])[:list(rec["phases"]).index(f"Z_{fsfx}")]
    assert pre[0] == "H0" and pre[-1] == ("R6_2" if fsfx == "t2" else "TR_t2")
    for n in list(rec["phases"])[len(pre):]:                    # the faulted op's phases and SAFE_STOP
        rec["phases"][n].update(robot_stand=1, robot_block=1)
    _a7d_watch_drop(rec, 3)
    _a7d_watch_drop(rec, 4)
    _with_pose(rec, {3: ((0.0, 0.0, 3.0), 0.0), 4: ((0.0, 0.0, 3.0), 0.0)})
    res = _ev(rec)
    assert not any(f.startswith("[5.3 ") for f in res["failures"]), res["failures"]
    assert [k for k, _ in C.handoffs_judged_for_pose(rec)[0]] == [1, 2]
    assert "P-188 D-2 a" in C.handoffs_judged_for_pose(rec)[1]
    rec = build()
    rec["phases"][f"Z_{fsfx}"]["pen_cubie"] = 0.6
    ids = _ids(_ev(rec))
    assert "[5.5 penetration]" in ids and "[5.3 penetration]" not in ids


def test_prefault_boundary_not_delimitable_fails_not_checkable():
    """Without a phase of the fault op the pre-fault phases cannot be delimited: a failure, never a silent pass."""
    rec = tf3_record()
    rec["phases"] = {n: p for n, p in rec["phases"].items() if not n.endswith("_t2")}
    got = C.prefault_handoff_failures(rec)
    assert any(f.startswith("[5.3 support] pre-fault ops NOT_CHECKABLE: no phase of the fault op (suffix _t2)")
               for f in got), got
    rec = tf2_record()
    del rec["turn_logs"]["t2"]                                  # irrelevant to a handoff fault op: still delimited
    assert C.prefault_phase_names(rec)[1] is None
    rec = tf3_record()
    rec["turn_logs"] = {"t0": rec["turn_logs"]["t0"]}           # the faulted turn's log missing: suffix unknown
    assert C.fault_op_phase_suffix(rec) is None
    assert any("NOT_CHECKABLE" in f for f in C.prefault_handoff_failures(rec))
    rec = tf3_record()
    rec["fault"]["op"] = "3"                                    # not an integer: fault-definition fails the record
    assert C.prefault_handoff_failures(rec) == [] and C.handoffs_judged_for_pose(rec)[0] == []


def test_tf1_and_clean_unchanged_by_d2():
    """TF1 keeps §5.3 on the whole tour through S6 ([5.5 S6 / 5.3 ...] ids, no plain pre-fault ids); a clean tour keeps
    the plain §5.3 on every phase."""
    rec = tf1_record()
    rec["phases"]["H3_1"]["robot_stand"] = 1                     # before TF1's fault op 4
    ids = _ids(_ev(rec))
    assert "[5.5 S6 / 5.3 contacts]" in ids and "[5.3 contacts]" not in ids
    rec = clean_record()
    rec["phases"]["H3_1"]["robot_stand"] = 1
    assert "[5.3 contacts]" in _ids(_ev(rec))
    assert [k for k, _ in C.handoffs_judged_for_pose(tf1_record())[0]] == list(range(1, 11))
    assert [k for k, _ in C.handoffs_judged_for_pose(clean_record())[0]] == list(range(1, 11))
    for fault in ({"id": "TF9", "op": 4}, "TF2"):               # not a registered fault: no handoff selected
        assert C.handoffs_judged_for_pose(dict(clean_record(), fault=fault))[0] == []


def test_prefault_handoffs_reported_only_when_switched_off(monkeypatch):
    monkeypatch.setattr(C, "FAULT_PREFAULT_HANDOFFS_JUDGED", False)
    rec = tf2_record()
    rec["phases"]["H3_1"]["robot_stand"] = 1
    res = _ev(rec)
    assert res["pass"] and res["info"]["handoff_pose"]["judged"] is False
    key = [k for k in res["info"] if k.startswith("prefault_handoff")][0]
    assert any(x.startswith("[5.3 contacts] pre-fault phase H3_1") for x in res["info"][key])


def test_prefault_handoff_failure_reason():
    """FRP Q2 order: a pre-fault contact in a TF2 tour is 5.3 (before 5.5) -> ROBOT_COLLISION."""
    rec = tf2_record()
    rec["phases"]["H3_1"]["robot_stand"] = 1
    res = _agg(_entries([rec]))
    assert res["failure_reasons"]["T0"]["reason"] == "ROBOT_COLLISION"
    assert res["failure_reasons"]["T0"]["first_failing"] == "5.3 contacts"


def test_prefault_phases_delimited_on_committed_fault_records():
    """Real seq_tour fault records (read only): the fault op's first phase is found, and every phase before it belongs
    to the start (H0), a carry or an op whose index is below the fault op."""
    paths = sorted(glob.glob(str(D28 / "seq_dev" / "p184" / "faults" / "tour_*.json")) +
                   glob.glob(str(D28 / "seq_dev" / "faultpilot" / "tour_*.json")))
    n = 0
    for p in paths:
        rec = json.loads(Path(p).read_text(encoding="utf-8"))
        if (rec.get("fault") or {}).get("id") not in C.PREFAULT_FAULTS:
            continue
        pre, why = C.prefault_phase_names(rec)
        assert why is None, (p, why)
        fop = rec["fault"]["op"]
        later = {str(k) for i, k in C.handoff_numbers(rec).items() if i >= fop}
        later |= {tag for i, _, tag, _ in C.turn_entries(rec) if i is not None and i >= fop}
        for name in pre:
            sfx = name.split("_", 1)[1].split("#")[0] if "_" in name else None
            assert name == "H0" or name.startswith(("C1_park", "C2_carry", "C3_unpark")) or sfx not in later, (p, name)
        n += 1
    if not n:
        pytest.skip("no committed TF2-TF5 records")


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
    """P-186 (4) (brief #4 a): judged in clean tours and in TF1's non-faulted handoffs; P-188 D-2 a: in TF2-TF5 the
    handoffs before the fault op only."""
    assert C.JUDGE_HANDOFF_POSE is True and "JUDGE_HANDOFF_POSE" not in C.TBD
    assert not any(u.startswith("JUDGE_HANDOFF_POSE") for u in C.unresolved())
    res = _ev(_no_pose(clean_record()))                    # no pose field: NOT_CHECKABLE, the record fails
    assert not res["pass"] and res["info"]["handoff_pose"]["judged"] is True
    assert sum(f.startswith("[5.3 handoff-pose]") for f in res["failures"]) == 10
    res = _ev(_with_pose(clean_record(), {3: ((0.0, 0.0, 1.5), 0.0)}))
    assert not res["pass"] and [f for f in res["failures"] if "handoff-pose" in f][0].startswith(
        "[5.3 handoff-pose] handoff 3 ")
    agg = _agg(_entries([clean_record()]))["per_handoff (G4-1)"]["pose_change"]
    assert agg["n"] == 10 and agg["statuses"]["PASS"] == 10 and agg["judged"] is True
    for build in (tf2_record, tf3_record, tf4_record, tf5_record):  # TF2-TF5: only the handoffs before the fault op
        rec = _with_pose(build(), {3: ((0.0, 0.0, 3.0), 0.0), 4: ((0.0, 0.0, 3.0), 0.0)})   # (P-188 D-2 a)
        assert not any("handoff-pose" in f for f in _ev(rec)["failures"]), build.__name__
        rec = _with_pose(build(), {1: ((0.0, 0.0, 3.0), 0.0)})
        assert [f for f in _ev(rec)["failures"] if "handoff-pose" in f][0].startswith(
            "[5.3 handoff-pose] handoff 1 "), build.__name__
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


def _tf1_with_retry_pose(change_after_retry=(0.0, 0.0, 0.0), failed_attempt_off=5.0):
    """tf1_record with the pose field of the faulted handoff k=3 carrying both close attempts: H2_3 (the failed first
    attempt, `failed_attempt_off` mm away along x) and H2_3#2 (the successful retry); the settle H6_3 differs from the
    retry's close end by `change_after_retry` (mm)."""
    rec = _with_pose(tf1_record())
    f = rec[C.POSE_FIELD]
    f["H2_3#2"] = copy.deepcopy(f["H2_3"])
    f["H2_3"]["B"]["p_mm"][0] += failed_attempt_off
    f["H2_3"]["t"] = f["H2_3#2"]["t"] - 0.5
    f["H6_3"]["B"]["p_mm"] = [a + b for a, b in zip(f["H2_3#2"]["B"]["p_mm"], change_after_retry)]
    return rec


def test_handoff_pose_in_tf1_judges_every_handoff_incl_the_faulted_one():
    """P-187 N-R3-1 b (extends P-186 (4); R3-20): in a TF1 tour every completed handoff is pose-judged, the faulted
    handoff included, on its successful retry (window from the last close attempt). 8cf86da skipped it."""
    assert _ev(_with_pose(tf1_record()))["pass"]
    rec = _with_pose(tf1_record(), {3: ((0.0, 0.0, 3.0), 0.0)})            # the faulted handoff (op 4 = k 3)
    hs, rule = C.handoffs_judged_for_pose(rec)
    assert [k for k, _ in hs] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] and "k=3 included" in rule and "N-R3-1 b" in rule
    res = _ev(rec)
    assert not res["pass"]
    assert [f for f in res["failures"] if "handoff-pose" in f][0].startswith("[5.5 S6 / 5.3 handoff-pose] handoff 3 ")
    rec = _with_pose(tf1_record(), {4: ((0.0, 0.0, 3.0), 0.0)})            # the next handoff: judged via S6
    res = _ev(rec)
    assert not res["pass"]
    assert [f for f in res["failures"] if "handoff-pose" in f][0].startswith("[5.5 S6 / 5.3 handoff-pose] handoff 4 ")
    rec = _with_pose(tf1_record(), {1: ((0.0, 0.0, 3.0), 0.0)})            # a handoff before the fault: judged
    assert not _ev(rec)["pass"]
    assert C.handoffs_judged_for_pose(dict(rec, fault=None))[0][2] == (3, "B")


def test_tf1_faulted_handoff_judged_on_the_post_retry_window():
    """N-R3-1 b: the window starts at the end of the LAST close attempt (H2_3#2); the failed first attempt (H2_3, 5 mm
    away) is outside it, so a retry that settles within 1 mm passes and one that moves > 1 mm fails."""
    rec = _tf1_with_retry_pose()
    h = [x for x in C.handoff_pose_changes(rec)["handoffs"] if x["k"] == 3][0]
    assert h["close_phase"] == "H2_3#2" and h["settle_phase"] == "H6_3"
    assert h["status"] == "PASS" and h["translation_mm"] == pytest.approx(0.0)
    res = _ev(rec)
    assert res["pass"], res["failures"]
    assert {x["k"]: x["status"] for x in res["info"]["handoff_pose"]["handoffs"]}[3] == "PASS"
    rec = _tf1_with_retry_pose(change_after_retry=(0.0, 1.2, 0.0))
    h = [x for x in C.handoff_pose_changes(rec)["handoffs"] if x["k"] == 3][0]
    assert h["status"] == "FAIL" and h["translation_mm"] == pytest.approx(1.2)
    assert any(f.startswith("[5.5 S6 / 5.3 handoff-pose] handoff 3 (receiver B, H2_3#2 -> H6_3): FAIL")
               for f in _ev(rec)["failures"])
    rec = _tf1_with_retry_pose(change_after_retry=(0.0, 0.0, 1.0))         # exactly the limit: inclusive
    assert _ev(rec)["pass"]
    rec = _tf1_with_retry_pose()
    del rec[C.POSE_FIELD]["H2_3#2"]                                         # only the failed attempt: 5 mm -> FAIL
    assert [x for x in C.handoff_pose_changes(rec)["handoffs"] if x["k"] == 3][0]["status"] == "FAIL"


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
    res = _agg(_entries(recs))
    assert res["status"] == "PASS" and res["clean"]["n"] == 4 and res["clean"]["failures"] == 0
    assert res["unresolved"] == C.unresolved() and res["final"] is (not C.unresolved())
    assert res["clean"]["failure_rate_upper95"] == pytest.approx(1 - 0.05 ** 0.25)
    assert res["blocks"] == {"G4-1": {"n": 4, "pass": 4}, "G4-4": {"n": 1, "pass": 1}}
    bad = copy.deepcopy(recs)
    bad[1]["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
    res = _agg(_entries(bad))
    assert res["status"] == "NOT PASSED" and list(res["failed"]) == ["T1"]
    ent = _entries(recs) + [{"id": "T9", "record": None}]
    assert _agg(ent)["status"] == "INCOMPLETE"
    assert _agg(ent, n_starts=6)["status"] == "NOT PASSED"
    assert _agg(_entries(recs), integrity_problems=["ledger SHA-256 mismatch"])["status"] == "INVALID"
    assert _agg(_entries(recs) + [{"id": "T9", "record": "{not json"}])["status"] == "INVALID"
    stored = copy.deepcopy(recs)
    stored[0]["pass"] = False                       # a stored pass (here differing from the recomputation)
    assert _agg(_entries(stored))["status"] == "INVALID"
    stored[0]["pass"] = True                        # P-187 #7 a: even an agreeing stored pass is INVALID
    assert _agg(_entries(stored))["status"] == "INVALID"


# ---- review 1 NR1: a failing judged scored record while trials still lack a record ----------------------------------
def _failed_and_missing():
    recs = [clean_record(33000 + i, "c1" if i % 2 == 0 else "straddle") for i in range(3)]
    recs[1]["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
    return _entries(recs) + [{"id": "T9", "record": None}]


def test_failed_record_while_incomplete_decided_value_is_not_passed():
    assert C.FAILED_WHILE_INCOMPLETE_RULE == "not_passed"             # P-192 NR1 a


def test_failed_record_while_incomplete_undecided_stays_incomplete_and_is_reported(monkeypatch):
    monkeypatch.setattr(C, "FAILED_WHILE_INCOMPLETE_RULE", None)      # the undecided mechanism is kept and tested
    res = _agg(_failed_and_missing())
    assert res["status"] == "INCOMPLETE" and res["final"] is False
    fwi = res["failed_while_incomplete"]
    assert fwi["failed"] == ["T1"] and fwi["missing"] == ["T9"] and fwi["rule"] is None
    assert list(res["failed"]) == ["T1"] and "T1" in res["failure_reasons"]
    assert any(u.startswith("FAILED_WHILE_INCOMPLETE_RULE: 1 judged scored record") for u in res["unresolved"])
    assert _agg(_failed_and_missing(), n_starts=C.MAX_STARTS)["status"] == "NOT PASSED"   # §7.3 cap unchanged


def test_failed_record_while_incomplete_rule_options(monkeypatch):
    monkeypatch.setattr(C, "FAILED_WHILE_INCOMPLETE_RULE", "not_passed")
    res = _agg(_failed_and_missing())
    assert res["status"] == "NOT PASSED" and res["final"] is (not C.unresolved())
    assert any("still without a record" in p for p in res["problems"]) and "T9" in res["problems"][0]
    assert not any(u.startswith("FAILED_WHILE_INCOMPLETE_RULE") for u in res["unresolved"])
    monkeypatch.setattr(C, "FAILED_WHILE_INCOMPLETE_RULE", "incomplete")
    res = _agg(_failed_and_missing())
    assert res["status"] == "INCOMPLETE" and res["failed_while_incomplete"]["rule"] == "incomplete"
    assert not any(u.startswith("FAILED_WHILE_INCOMPLETE_RULE") for u in res["unresolved"])
    monkeypatch.setattr(C, "FAILED_WHILE_INCOMPLETE_RULE", "pass")
    with pytest.raises(ValueError):
        _agg(_failed_and_missing())


def test_missing_record_without_a_failure_is_plain_incomplete(monkeypatch):
    recs = [clean_record(33000 + i, "c1" if i % 2 == 0 else "straddle") for i in range(2)]
    for rule in (None, "not_passed"):
        monkeypatch.setattr(C, "FAILED_WHILE_INCOMPLETE_RULE", rule)
        res = _agg(_entries(recs) + [{"id": "T9", "record": None}])
        assert res["status"] == "INCOMPLETE" and "failed_while_incomplete" not in res
        assert res["unresolved"] == C.unresolved()
    bad = _failed_and_missing()                      # an unscored failing record does not count
    bad[1]["scored"] = False
    monkeypatch.setattr(C, "FAILED_WHILE_INCOMPLETE_RULE", "not_passed")
    assert _agg(bad)["status"] == "INCOMPLETE"
    assert _agg(bad, integrity_problems=["x"])["status"] == "INVALID"   # INVALID still first


# ---- review 1 NB2 item 1: §5.1 "an absent online_decisions, or no A7d entry in a record with a completed handoff, is
# NOT_CHECKABLE for the §8 consistency checks and the clean-tour A7d check" ------------------------------------------
def _no_a7d(rec):
    rec["A7d_log"] = []
    for h in rec["handoff_logs"].values():
        h.pop("A7d", None)
    return rec


@pytest.mark.parametrize("build", [clean_record, tf1_record], ids=["clean", "TF1"])
@pytest.mark.parametrize("what", ["online_decisions absent", "online_decisions None", "no A7d entry"])
def test_missing_online_decisions_or_a7d_entries_fail_not_checkable(build, what):
    rec = build()
    if what == "online_decisions absent":
        del rec["online_decisions"]
    elif what == "online_decisions None":
        rec["online_decisions"] = None
    else:
        _no_a7d(rec)
    res = _ev(rec)
    assert not res["pass"]
    th = [f for f in res["failures"] if f.startswith("[8 thresholds]")]
    a7 = [f for f in res["failures"] if "A7d-drop] NOT_CHECKABLE" in f]       # clean: 5.3; TF1: via S6
    assert th and all("NOT_CHECKABLE" in f for f in th), res["failures"]
    assert a7, res["failures"]


def test_a7d_entries_in_either_place_and_valid_records_pass():
    rec = clean_record()
    assert C.online_decisions_missing(rec) is None and C.a7d_entries_missing(rec) is None
    assert not any("NOT_CHECKABLE" in f for f in _assert_pass(rec)["failures"])
    rec = clean_record()
    rec["A7d_log"] = []                              # entries still in handoff_logs[*].A7d
    _assert_pass(rec)
    rec = clean_record()
    del rec["A7d_log"]
    _assert_pass(rec)
    rec = clean_record()
    for h in rec["handoff_logs"].values():           # entries still in A7d_log
        h.pop("A7d", None)
    _assert_pass(rec)
    for build in (tf2_record, tf3_record, tf4_record, tf5_record):
        _assert_pass(build())


def test_a7d_entry_needed_only_with_a_completed_handoff():
    rec = _no_a7d(clean_record())
    rec["handoffs_completed"] = 0
    assert C.a7d_entries_missing(rec) is None
    rec["handoffs_completed"] = None
    assert "cannot be decided" in C.a7d_entries_missing(rec)
    rec["handoffs_completed"] = 1
    assert "no A7d entry" in C.a7d_entries_missing(rec)


def test_online_decision_that_is_not_an_object_fails_without_raising():
    rec = clean_record()
    rec["online_decisions"].append("A2 ok")
    res = _ev(rec)
    assert not res["pass"] and any(f.startswith("[8 thresholds] NOT_CHECKABLE: online decision") for f in
                                   res["failures"])
    rec = clean_record()
    rec["handoff_logs"]["1"] = None                  # a non-object handoff log: no exception in the A7d reader
    assert isinstance(_ev(rec)["failures"], list)


@pytest.mark.parametrize("value", [True, False, None, "PASS", 1])
def test_stored_pass_key_makes_the_run_invalid(value):
    """P-187 #7 a (§5.6 stored-pass clause removed; R3-24): a record carrying a `pass` key is INVALID, whatever its
    value and whether or not it agrees with the recomputation."""
    assert C.STORED_PASS_RULE == "invalid_if_present"
    assert not any(u.startswith("STORED_PASS_RULE") for u in C.unresolved())
    res = _agg(_entries([clean_record(), dict(clean_record(33001, "straddle"), **{"pass": value})]))
    assert res["status"] == "INVALID" and len(res["problems"]) == 1
    assert res["problems"][0].startswith("record T1: carries a stored pass") and "P-187 #7 a" in res["problems"][0]
    assert _agg(_entries([clean_record()]))["status"] == "PASS"
    bad = clean_record()
    bad["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
    assert _agg(_entries([dict(bad, **{"pass": False})]))["status"] == "INVALID"   # not NOT PASSED


def test_stored_pass_rule_options(monkeypatch):
    """The rejected option b (compare) and an unknown value, kept testable."""
    agree = dict(clean_record(), **{"pass": True})
    monkeypatch.setattr(C, "STORED_PASS_RULE", "compare")
    assert _agg(_entries([agree]))["status"] == "PASS"
    assert _agg(_entries([dict(agree, **{"pass": False})]))["status"] == "INVALID"
    monkeypatch.setattr(C, "STORED_PASS_RULE", "drop")
    with pytest.raises(ValueError, match="STORED_PASS_RULE"):
        _agg(_entries([clean_record()]))


def test_failure_reason_criterion_order_decides_not_table_row_order(monkeypatch):
    """P-187 #8 a / FRP Q2: the FIRST FAILING CRITERION in section order (5.1 -> 5.2 -> 5.3 -> 5.4 -> 5.5 -> 8) decides,
    then the table maps it. Here the table lists the 5.3 row before the 5.2 row: a row-order rule (8cf86da) would give
    ROBOT_COLLISION; the criterion-order rule gives CONTACT_SLIP. Report only: the status is unchanged."""
    bad = clean_record()
    bad["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
    bad["phases"]["C2_carry"]["robot_stand"] = 1
    table = [[r"5\.1 .*", "OTHER"], [r"(5\.5 S6 / )?5\.3 contacts", "ROBOT_COLLISION"],
             [r"5\.2 core-(slip|rot)", "CONTACT_SLIP"]]
    monkeypatch.setattr(C, "FAILURE_REASON_TABLE", table)
    res = _agg(_entries([bad]))
    assert res["status"] == "NOT PASSED"
    assert res["failure_reasons"]["T0"] == {"reason": "CONTACT_SLIP", "first_failing": "5.2 core-slip",
                                            "criteria": ["5.2 core-slip", "5.3 contacts"]}
    # the failure list order is not the section order either: §8 failures are listed before §5.2 in a record
    assert C.first_failing_criterion(["[8 thresholds] x", "[5.4 sequence] y", "[5.2 drift] z"]) == "5.2 drift"
    assert C.first_failing_criterion(["[5.5 S6 / 5.3 contacts] x", "[5.4 residual-end] y"]) == "5.4 residual-end"
    assert C.first_failing_criterion(["[5.2 drift] t2", "[5.2 core-rot] t0"]) == "5.2 drift"   # §5.x order within
    assert C.first_failing_criterion([]) is None and C.failure_reason([]) is None
    monkeypatch.setattr(C, "FAILURE_REASON_TABLE", [])
    assert _agg(_entries([bad]))["failure_reasons"]["T0"]["reason"] is None
    monkeypatch.setattr(C, "FAILURE_REASON_TABLE", None)
    res = _agg(_entries([bad]))
    assert res["status"] == "NOT PASSED" and "undecided" in res["failure_reasons"]
    with pytest.raises(ValueError, match="brief #8"):
        C.failure_reason(res["failed"]["T0"])


# every criterion id this module can emit (literal ids of _f(...) calls, plus the generated S1-S6 ids and TF1's S6
# re-statements of §5.3 / §5.4) -> the reason of FRP Q2's table
FRP_Q2 = {
    "5.1 numerical": "SIM_NUMERICAL_ERROR",
    **{f"5.1 {x}": "OTHER" for x in ("harness", "edit-audit", "model-audit", "magnets", "magnet-validity", "t0-solved",
                                     "pre-t0", "start-contacts", "ops-recorded")},
    "5.2 oracle": "WRONG_LAYER_TURN", "5.2 drift": "WRONG_LAYER_TURN",
    "5.2 state": "ILLEGAL_CUBE_STATE", "5.4 final-state": "ILLEGAL_CUBE_STATE",
    "5.2 turn-error": "INCOMPLETE_FACE_TURN", "5.2 rollback": "INCOMPLETE_FACE_TURN",
    "5.4 residual-end": "INCOMPLETE_FACE_TURN",
    "5.2 penetration": "CUBIE_PENETRATION", "5.3 penetration": "CUBIE_PENETRATION",
    "5.5 penetration": "CUBIE_PENETRATION", "5.5 S6 / 5.3 penetration": "CUBIE_PENETRATION",
    "5.2 causality": "CONSTRAINT_IMPULSE", "5.2 drive": "CONSTRAINT_IMPULSE",
    "5.2 contacts": "ROBOT_COLLISION", "5.3 contacts": "ROBOT_COLLISION", "5.5 S6 / 5.3 contacts": "ROBOT_COLLISION",
    "5.2 core-slip": "CONTACT_SLIP", "5.2 core-rot": "CONTACT_SLIP",
    "5.2 guard": "EXCESS_FORCE",
    **{f"5.3 {x}": "HANDOFF_FAILURE" for x in ("support", "retries", "A7d-drop", "handoff-pose")},
    "5.4 ops-completed": "HANDOFF_FAILURE", "5.4 safe-stop": "HANDOFF_FAILURE",
    "5.4 sequence": "OTHER", "8 thresholds": "OTHER",
    **{f"5.5 {x}": "OTHER" for x in ("fault-definition", "TF5-latency", "S1", "S2", "S3", "S4", "S5", "S6")},
    **{f"5.5 S6 / 5.3 {x}": "OTHER" for x in ("support", "retries", "A7d-drop", "handoff-pose")},
    **{f"5.5 S6 / 5.4 {x}": "OTHER" for x in ("ops-completed", "safe-stop", "missed-detections", "sequence",
                                              "final-state", "residual-end")},
    # not named by FRP Q2 (judgement calls, listed in the FAILURE_REASON_TABLE comment)
    "5.2 fields": "OTHER", "5.4 missed-detections": "OTHER", "5.6 parse": "OTHER",
}


def test_failure_reason_table_is_frp_q2():
    """P-187 #8 a: FAILURE_REASON_TABLE maps every criterion id to FRP Q2's taxonomy reason; every reason is a
    docs/VALIDATION_PLAN.md taxonomy entry; the table covers every id the module emits."""
    assert C.FAILURE_REASON_TABLE is not None
    assert not any(u.startswith("FAILURE_REASON_TABLE") for u in C.unresolved())
    assert C.FAILURE_REASON_SECTIONS == ("5.1", "5.2", "5.3", "5.4", "5.5", "8")
    for cid, want in FRP_Q2.items():
        assert C.failure_reason([f"[{cid}] x"]) == want, cid
    plan = (REPO / "docs" / "VALIDATION_PLAN.md").read_text(encoding="utf-8")
    tax = set(re.findall(r"`([A-Z_]+)`", plan.split("## Failure taxonomy", 1)[1].split("##", 1)[0]))
    assert {r for _, r in C.FAILURE_REASON_TABLE} <= tax, {r for _, r in C.FAILURE_REASON_TABLE} - tax
    src = (E9 / "criteria.py").read_text(encoding="utf-8")
    emitted = set(re.findall(r'_f\("([0-9.]+ [A-Za-z0-9-]+)"', src))
    assert emitted and emitted <= set(FRP_Q2), emitted - set(FRP_Q2)


def test_failure_reasons_on_records():
    """End to end on synthetic records: a pre-fault turn failure in a fault tour is 5.2 (first in section order)
    even though fault criteria (5.5) fail too; a TF1 contact after the retry is ROBOT_COLLISION; status unchanged."""
    rec = tf3_record()
    rec["turn_logs"]["t0"]["move"]["nontarget_drift_deg"] = 1.5
    rec["phases"]["SAFE_STOP"]["unsupported_steps"] = 5                     # S4 fails as well
    tf1 = tf1_record()
    tf1["phases"]["C2_carry"]["robot_stand"] = 1
    res = _agg(_entries([rec, tf1, clean_record()]))
    assert res["status"] == "NOT PASSED" and sorted(res["failed"]) == ["T0", "T1"]
    assert res["failure_reasons"]["T0"]["reason"] == "WRONG_LAYER_TURN"
    assert res["failure_reasons"]["T0"]["first_failing"] == "5.2 drift" and "5.5 S4" in \
        res["failure_reasons"]["T0"]["criteria"]
    # TF1: analyze_faults' own S6 check (no_judged_contact) is listed before S6's §5.3 re-statement, so the first
    # failing id is "5.5 S6" -> OTHER (FRP "5.5 any"), although "5.5 S6 / 5.3 contacts" alone would be ROBOT_COLLISION
    assert res["failure_reasons"]["T1"] == {"reason": "OTHER", "first_failing": "5.5 S6",
                                            "criteria": ["5.5 S6", "5.5 S6 / 5.3 contacts"]}
    assert C.failure_reason(["[5.5 S6 / 5.3 contacts] x"]) == "ROBOT_COLLISION"
    assert "report only" in res["failure_reasons_note"]


# ---------------------------------------------------------------------------------------------------------------------
# §5.3 carries: reported only, RCA trigger at 0.10 mm post-carry static drift (P-187 N-R3-2 A; D32 definitions)
# ---------------------------------------------------------------------------------------------------------------------
CARRY_SEQ = [  # (phase, samples, B tip force N, core-in-A displacement added over the phase, mm)
    ("R2_1", 20, 0.0, (0.0, 0.0, 0.0)), ("R6_1", 20, 0.0, (0.0, 0.0, 0.0)),
    ("C1_park", 30, 0.0, (0.0, 0.0, 0.0)), ("C2_carry", 200, 0.0, (1.1, 0.25, -0.6)),
    ("Z_2", 40, 0.0, "post1"), ("H1_2", 30, 0.0, (0.0, 0.0, 0.0)), ("H2_2", 30, 2.0, (0.05, 0.0, 0.0)),
    ("H4_2", 20, 2.0, (0.0, 0.0, 0.0)), ("H6_2", 20, 2.0, (0.0, 0.0, 0.0)),
    ("R2_3", 20, 0.0, (-0.9, 0.1, 0.4)), ("C1_park#2", 30, 0.0, (0.0, 0.0, 0.0)),
    ("C2_carry#2", 200, 0.0, (-0.4, 0.8, 0.3)), ("C3_unpark#2", 20, 0.0, (0.0, 0.001, 0.0)),
    ("Z_4", 40, 0.0, "post2"), ("H2_4", 30, 3.0, (0.0, 0.0, 0.0)),
]


def carry_trace(post1=(0.02, 0.01, 0.0), post2=(0.0, 0.0, 0.03), dt=0.005):
    """Trace rows (22 columns, D26 layout) and phase names for two carries in two holding segments of A: the core
    moves in A's frame (columns 7-9) linearly within each phase; B's tip forces (columns 5, 6) are > 0.5 N from H2_k."""
    names, rows, p, t = [], [], np.zeros(3), 0.0
    for ph, n, fB, d in CARRY_SEQ:
        d = np.asarray(post1 if d == "post1" else post2 if d == "post2" else d, float)
        names.append(ph)
        for j in range(n):
            r = np.zeros(22)
            r[0], r[1] = round(t, 6), len(names) - 1
            r[5], r[6] = fB, -fB
            r[7:10] = p + d * (j + 1) / n
            rows.append(r)
            t += dt
        p = p + d
    return np.array(rows), names


def carry_record():
    R0 = _rot((0.1, 0.9, 0.2), 30.0)
    pose = {"R6_1": {"t": 0.1, "A": {"p_mm": [0.0, 0.0, 200.0], "R": R0.tolist()}},
            "C2_carry": {"t": 1.4, "A": {"p_mm": [1.1, 0.25, 199.4], "R": (_rot((1, 0, 0), 0.7) @ R0).tolist()}},
            "R2_3": {"t": 2.0, "A": {"p_mm": [0.3, 0.4, 199.8], "R": R0.tolist()}},
            "C3_unpark#2": {"t": 3.4, "A": {"p_mm": [0.0, 1.2, 200.1], "R": (_rot((0, 0, 1), 1.3) @ R0).tolist()}}}
    return {"seed": 1, "hold": "c1", "fault": None, "plan": "no_such_plan.json", "ops": ["carry", "b_receive"],
            "phase_end_core_pose": pose, "handoff_logs": {}, "online_decisions": [], "stages": [], "turn_logs": {}}


def test_carry_report_values():
    tr, names = carry_trace()
    c = C.carry_report(carry_record(), tr, names)
    assert c["status"] == "OK" and len(c["carries"]) == 2 and c["rca_required"] is False
    c1, c2 = c["carries"]
    assert c1["phases"] == ["C1_park", "C2_carry"] and c2["phases"] == ["C1_park#2", "C2_carry#2", "C3_unpark#2"]
    assert c1["end_vec_mm"] == pytest.approx([1.1, 0.25, -0.6])
    assert c1["post_carry_static_drift_mm"] == pytest.approx(math.hypot(0.02, 0.01))
    assert c1["post_window_ended_by"] == "B touch" and c1["rca_required"] is False
    assert c1["post_window_s"] == pytest.approx(70 * 0.005)                # Z_2 + H1_2 samples after the carry
    assert c2["post_carry_static_drift_mm"] == pytest.approx(0.03) and c2["rotation_deg"] == pytest.approx(1.3)
    assert c1["rotation_deg"] == pytest.approx(0.7) and c1["d31_mm"] >= c1["end_mm"]
    assert [s["carries"] for s in c["segments"]] == [[1], [1], [2]]         # D32's segment rule, incl. trace start


def test_carry_report_not_computable_when_the_trace_lacks_completed_carries():
    """Scored-run rehearsal 2026-12-19 SR-5: a trace with fewer carry phase groups than the record's completed carry
    ops is NOT_COMPUTABLE (listed), never "0 carries" with the RCA trigger reported as not tripped."""
    tr, names = carry_trace()
    rec = dict(carry_record(), ops=["carry", "b_receive", "carry", "carry"], ops_completed=4)
    c = C.carry_report(rec, tr, names)
    assert c["status"] == "NOT_COMPUTABLE" and "2 carry phase group(s) for 3 completed carry op(s)" in c["problems"][0]
    assert C.carry_report(dict(rec, ops_completed=3), tr, names)["status"] == "OK"     # 2 completed: computed
    assert C.carry_report(carry_record(), tr, names)["status"] == "OK"                # no ops_completed: as before
    s = C.carry_summary({"X/t": {"info": {"carries": c}}})
    assert s["n_carries"] == 0 and s["not_computable"] == [{"trial": "X/t", "problems": c["problems"]}]


@pytest.mark.parametrize("post, trips", [((0.0999, 0.0, 0.0), False), ((0.0, 0.08, 0.07), True)])
def test_carry_rca_trigger_is_reported_and_never_changes_the_verdict(post, trips):
    """> 0.10 mm trips the pre-registered RCA trigger (0.0999 mm does not); the record's pass/fail is unchanged."""
    tr, names = carry_trace(post1=post)
    c = C.carry_report(carry_record(), tr, names)
    assert c["carries"][0]["rca_required"] is trips and c["rca_required"] is trips
    rec = clean_record()
    r = _judge(rec, carries=c)
    assert r["pass"] and r["info"]["carries"] is c
    res = _agg([{"id": "T0", "record": rec, "carries": c}, {"id": "T1", "record": clean_record(33001)}])
    assert res["status"] == "PASS"
    cs = res["carries (reported, N-R3-2 A)"]
    assert cs["reported_only"] is True and cs["rca_trigger_mm"] == 0.10 and cs["n_carries"] == 2
    assert [x["trial"] for x in cs["rca_required"]] == (["T0"] if trips else [])
    assert cs["not_computable"] == [{"trial": "T1", "problems": ["trace missing"]}]
    assert cs["per_record"]["T0"][0]["rca_required"] is trips


def test_carry_report_from_trace_and_phase_names_in_aggregate():
    tr, names = carry_trace(post2=(0.2, 0.0, 0.0))
    tf1 = tf1_record()
    res = _agg([{"id": "T0", "record": tf1, "trace": tr, "trace_phases": names},
                       {"id": "T1", "record": tf3_record(), "trace": tr, "trace_phases": names}])
    cs = res["carries (reported, N-R3-2 A)"]
    assert res["status"] == "PASS" and cs["n_records"] == 1                 # clean and TF1 only (R3-21), not TF3
    assert cs["rca_required"] == [{"trial": "T0", "carry": 2, "post_carry_static_drift_mm": pytest.approx(0.2),
                                   "window_ended_by": "B touch"}]


@pytest.mark.parametrize("bad", ["no_trace", "no_names", "narrow", "index", "nan"])
def test_carry_report_not_computable_never_raises(bad):
    tr, names = carry_trace()
    if bad == "no_trace":
        tr = None
    elif bad == "no_names":
        names = None
    elif bad == "narrow":
        tr = tr[:, :8]
    elif bad == "index":
        names = names[:3]
    else:
        tr[5, 8] = np.nan
    c = C.carry_report(carry_record(), tr, names)
    assert c["status"] == "NOT_COMPUTABLE" and c["problems"] and c["carries"] == [] and c["rca_required"] is False


def test_carry_report_without_carries_or_post_window():
    tr, names = carry_trace()
    keep = [i for i, n in enumerate(names) if not n.startswith("C")]
    rows = [r for r in tr if int(r[1]) in keep]
    c = C.carry_report(carry_record(), rows, names)                        # plain row lists work too
    assert c["status"] == "OK" and c["carries"] == [] and c["segments"] == []
    cut = tr[: sum(n for _, n, _, _ in CARRY_SEQ[:4])]                      # the record ends with the first carry
    c = C.carry_report(carry_record(), cut, names)
    assert c["carries"][0]["rca_required"] is None and c["carries"][0]["problems"]


def _carry_slip_module():
    return _load("d32_carry_slip", REPO / "experiments" / "D32_carry_slip" / "carry_slip.py")


@pytest.mark.parametrize("post1, post2", [((0.02, 0.01, 0.0), (0.0, 0.0, 0.03)), ((0.15, -0.02, 0.0), (0.3, 0, 0))])
def test_carry_values_agree_with_d32_carry_slip(tmp_path, monkeypatch, post1, post2):
    """The criteria's pure-Python carry values equal D32's carry_slip.analyse_record (numpy) on the same record and
    trace: D31 metric, end vector, post-carry static drift (window, what ended it), rotation, segment totals."""
    CS = _carry_slip_module()
    monkeypatch.setattr(CS, "REPO", tmp_path)                               # its rows name files relative to REPO
    tr, names = carry_trace(post1, post2)
    rec = carry_record()
    f = tmp_path / "tour_1_c1.json"
    f.write_text(json.dumps(rec), encoding="utf-8")
    np.savez_compressed(tmp_path / "trace_1_c1.npz", tr=tr, phases=np.array(names))
    d32 = CS.analyse_record(None, tmp_path, "rate", "test", f)
    c = C.carry_report(rec, tr, names)
    assert len(d32) == len(c["carries"]) == 2
    for a, b in zip(d32, c["carries"]):
        assert b["phases"] == a["phases"]
        assert b["d31_mm"] == pytest.approx(a["d31_mm"], abs=1e-12)
        assert b["end_vec_mm"] == pytest.approx(a["end_vec_mm"], abs=1e-12)
        assert b["end_mm"] == pytest.approx(a["end_mm"], abs=1e-12)
        v = a["after"]["before_B_touch_or_next_carry_vec_mm"]
        assert b["post_carry_static_drift_mm"] == pytest.approx(float(np.linalg.norm(v)), abs=1e-12)
        assert b["post_window_s"] == pytest.approx(a["after"]["window_s"], abs=1e-12)
        assert b["post_window_ended_by"] == a["after"]["ended_by"]
        assert b["rotation_deg"] == pytest.approx(a["p185"]["rot_deg"], abs=1e-7)
        assert b["translation_mm"] == pytest.approx(a["p185"]["trans_mm"], abs=1e-12)
    segs = d32[0]["_segments"]
    assert [(s["carries"], s["net_mm"], s["max_mm"]) for s in c["segments"]] == \
        [(s["carries"], pytest.approx(s["net_mm"], abs=1e-12), pytest.approx(s["max_mm"], abs=1e-12)) for s in segs]


def test_registered_block_must_match_the_records_fault():
    """Pre-review B2: a scored entry is never judged as another kind (G4-4 entry, record without its fault)."""
    ent = [{"id": "G4-4/t1", "record": clean_record(), "block": "G4-4"}]
    res = _agg(ent)
    assert res["status"] == "INVALID" and "registered block G4-4" in res["problems"][0]
    assert _agg([{"id": "G4-4/t1", "record": tf3_record(), "block": "G4-4"}])["status"] == "PASS"
    assert _agg([{"id": "G4-5/t1", "record": tf3_record(), "block": "G4-5"}])["status"] == "INVALID"
    assert _agg([{"id": "G4-1/t1", "record": clean_record(), "block": "G4-1"}])["status"] == "PASS"


def test_verdict_reports_plans_and_maxima():
    res = _agg(_entries([clean_record()]), excluded=3, compile_failures=3, n_draws=100)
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


def test_hold_counts_lists_scored_holds_then_any_other_hold():
    """P-NEW-B, round-3 review m1 (report only): per_hold iterates SCORED_HOLDS; any other hold is shown, never hidden."""
    assert C.SCORED_HOLDS == ("c1",) and set(C.SCORED_HOLDS) <= set(C.HOLDS)
    assert C.hold_counts(["c1"] * 20) == {"c1": 20}                       # a V-B verdict: no "straddle": 0 entry
    assert C.hold_counts([]) == {"c1": 0}
    got = C.hold_counts(["c1", "straddle", None, "c1"])
    assert got == {"c1": 2, "None": 1, "straddle": 1} and list(got)[0] == "c1"


def test_unresolved_lists_every_tbd():
    assert set(C.TBD) == {"N_FAULT_PER_TF", "TF5_EXPECTED_RESTATED", "FAULT_PREFAULT_TURNS_JUDGED",
                          "STORED_PASS_RULE", "FAILURE_REASON_TABLE"}
    decided_p187 = ("TF5_EXPECTED_RESTATED", "FAULT_PREFAULT_TURNS_JUDGED", "STORED_PASS_RULE", "FAILURE_REASON_TABLE")
    assert all(getattr(C, k) is not None for k in decided_p187)                # P-187 #7 a, #8 a, #9 a, #10 a
    assert C.unresolved() == [f"{k}: {v}" for k, v in C.TBD.items() if getattr(C, k) is None]
    assert not any(u.split(":")[0] in decided_p187 for u in C.unresolved())
    assert C.N_FAULT_PER_TF in (None, 2)            # None, or P-187 #11 a's value (set on the scored-list branch)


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
AIM_SRC = _consts(D28 / "aim.py")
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
    "START_STOP_REASON": (SEQ["START_STOP"], "seq_tour.py (D42 P2; P-195)"),
    "CARRY_STOP_REASON": (SEQ["CARRY_STOP"], "seq_tour.py (D42 P4; P-195)"),
    "START_GUARD_RAD": (SEQ["START_TOL_RAD"], "seq_tour.py (D42 P2; P-195)"),
    "A_EMPTY_MM": (SEQ["A_EMPTY_MM"], "seq_tour.py (D42 P4; P-195)"),
    "CARRY_AP_N": (SEQ["CARRY_AP_N"], "seq_tour.py (D42 P4; P-195)"),
    "CARRY_FT_N": (SEQ["CARRY_FT_N"], "seq_tour.py (D42 P4; P-195)"),
    "CARRY_TRACK_MM": (SEQ["CARRY_TRACK_MM"], "seq_tour.py (D42 P4; P-195)"),
    "CARRY_FT_REF_N": (SEQ["CARRY_FT_REF_N"], "seq_tour.py (D42 P4; P-195)"),
    "CARRY_RULE": ([SEQ["CARRY_AP_N"], SEQ["CARRY_FT_N"], SEQ["CARRY_TRACK_MM"], SEQ["CARRY_FT_REF_N"]],
                   "seq_tour.py online_rules['carry_loss'] (D42 P4; P-195)"),
    "A7D_MIN_N": (SEQ["A7D_MIN_N"], "seq_tour.py"),
    "A7D_SLOPE_N_S": (SEQ["A7D_SLOPE_N_S"], "seq_tour.py (C2c; P-198)"),
    "A7D_HORIZON_S": (SEQ["A7D_HORIZON_S"], "seq_tour.py (C2c; P-198)"),
    "A7D_C2C": ([SEQ["A7D_SLOPE_N_S"], SEQ["A7D_HORIZON_S"]], "seq_tour.py online_rules['A7d_c2c'] (P-198)"),
    "A7D_FINGERS": (SEQ["A7D_FINGERS"], "seq_tour.py (way 4; P-277)"),
    "A7D_FINGER_HORIZON_S": (SEQ["A7D_FINGER_HORIZON_S"], "seq_tour.py (longer last look; P-319)"),
    "AIM_LIMIT_DEG": (AIM_SRC["LIMIT_DEG"], "D28 aim.py (P-277)"),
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
    "TF5_TRACE_STEP_MAX_S": (AFC["TRACE_STEP_MAX_S"], "analyze_faults.py TRACE_STEP_MAX_S (P-295, whole recording)"),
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
    "N_CLEAN_PER_HOLD": "P-183 D2 as amended by P-NEW-B",
    "SCORED_HOLDS": "P-NEW-B (round-3 variant B, amending P-183 D9)",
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
    "JUDGE_HANDOFF_POSE": "P-186 (4) (brief #4 a): judged in clean tours and TF1's non-faulted handoffs; TF1's faulted "
                          "handoff (P-187 N-R3-1 b); TF2-TF5's handoffs before the fault op (P-188 D-2 a)",
    "FAULT_PREFAULT_HANDOFFS_JUDGED": "P-188 D-2 a (test_prefault_handoff_failure_fails_the_fault_trial)",
    "PREFAULT_FAULTS": "P-188 D-2 a: TF2-TF5 (derived from FAULT_OP_KIND without TF1)",
    "STORED_PASS_RULES": "brief #7 options a / b (the decided value is the TBD STORED_PASS_RULE)",
    "FAILURE_REASON_SECTIONS": "FRP Q2 / P-187 #8 a section order (test_failure_reason_table_is_frp_q2)",
    "CRITERION_ORDER": "P-188 F-order a within-section order, §5.x text (test_first_failing_criterion_within_a_..."
                       "section_follows_the_section_text_order)",
    "STOP_CONSEQUENCES": "reason of a stopped clean tour, P-202 (2) (test_reason_of_a_stopped_clean_tour_is_the_first_...)",
    "STOP_REASON_TABLE": "seq_tour's stop reasons -> reason / sub-label, as G6 g6_reasons M6a-M6f, P-202 (2) "
                         "(test_reason_of_a_stop_with_nothing_else_failing_is_the_stop_rule)",
    "STOP_RULES_NAMED_FIRST": "stop rules that name the reason even when other failures remain, P-204 (3) part D "
                              "(test_part_d_jam_stop_names_excess_force_even_when_other_failures_remain)",
    "TF5_A7D_REASON": "seq_tour's 'A7d: drop suspected' stop reason (test_tf5_expected_restated_as_decided)",
    "TF5_A_SEPARATED_REASON": "seq_tour's 'A2/I1 failed (A separated)' stop reason, P-184 (2) (same test)",
    "CARRY_RCA_TRIGGER_MM": "P-187 N-R3-2 A; D32 README §3 (0.10 mm; reported trigger, not a limit)",
    "CARRY_B_TOUCH_N": "D32 carry_slip.py B-touch threshold (agreement test against carry_slip.analyse_record)",
    "CARRY_PHASES": "seq_tour carry phase names (D32 carry_slip.py)",
    "TRACE_PHASE_COL": "D26 handoff.Handoff.step trace row layout (carry_slip.load_trace reads column 1)",
    "TRACE_B_TIP_FORCE_COLS": "D26 trace layout (carry_slip.py F[:, 2:4] of columns 3:7)",
    "TRACE_CORE_IN_A_COLS": "D26 trace layout (carry_slip.py / D31 ledger.py columns 7-9)",
    "FAILED_WHILE_INCOMPLETE_RULE": "review 1 NR1, decided by P-192 NR1 a: 'not_passed' (a scored run that stops "
                                    "after a failed scored record is NOT PASSED; test_failed_record_while_incomplete_*)",
    "FAILED_WHILE_INCOMPLETE_RULES": "review 1 NR1 options (review (a) 'not_passed' / 'incomplete')",
    "A_EMPTY_REASON": "seq_tour's 'A2/I1 failed (A empty)' stop reason, D42 P4 / P-195 (test_d42_stop_reasons_*)",
    "D42_STOP_STATES": "P-195 state labels of the D42 stops (test_d42_stop_reasons_and_labels_match_the_executor)",
    "D42_ONLINE_RULES": "seq_tour online_rules keys of D42 (test_d42_online_rules_match_the_executor)",
    "A7D_FINGERS_BEFORE": "P-277: the finished rounds D10, PR2, PR3 flew without way 4 and without aiming",
    "A7D_FINGER_HORIZON_BEFORE": "P-319: the finished rounds D10, PR2, PR3, PR4 and the tours D3F flew with the 0.6 s limit alone",
    "AIM_NUMBERS_SHA256": "P-277: read from D28 aim_numbers.sha256, as the robot does (tests/test_g4_round4.py)",
    "ONLINE_RULES_KNOWN": "P-277: every setting that seq_tour records (test_online_rules_known_is_what_the_executor_writes)",
    "CARRY_RULE_WHY": "seq_tour.carry_loss_update's reason texts (test_d42_stop_reasons_and_labels_match_the_executor)",
}
NOT_LIMITS = {"HERE", "REPO", "ANALYZE_FAULTS_PATH", "EXECUTOR_MODULES", "TBD", "TURN_CONTACT_KEYS", "TURN_MAX_KEYS",
              "CARRY_ROW_KEYS",              # output keys of carry_summary()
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
        res = _judge(rec, trace=np.load(tp, allow_pickle=True)["tr"] if tp.exists() else None)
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
    agg = _agg(entries)
    lines.append(f"aggregate: status={agg['status']} final={agg['final']} blocks={agg['blocks']}")
    warnings.warn("G4 criteria on committed development records (UNSCORED; reported, not asserted):\n  "
                  + "\n  ".join(lines))


# ---------------------------------------------------------------------------------------------------------------------
# D42 online stops and carry-loss rule (P1/P2/P4 approved P-193; settings and labels P-195)
# ---------------------------------------------------------------------------------------------------------------------
SEQ_SRC = (D28 / "seq_tour.py").read_text(encoding="utf-8")


def test_d42_stop_reasons_and_labels_match_the_executor():
    assert C.START_STOP_REASON == SEQ["START_STOP"] == AFC["START_STOP_REASON"]
    assert C.CARRY_STOP_REASON == SEQ["CARRY_STOP"] == AFC["CARRY_STOP_REASON"]
    assert f'"A2/I1 failed (A separated)" if sep else "{C.A_EMPTY_REASON}"' in SEQ_SRC
    assert AFC["A_EMPTY"] in C.A_EMPTY_REASON and C.A_EMPTY_REASON.startswith("A2/I1")
    # seq_tour labels KNOWN exactly the stops in KNOWN_STOPS ("A2/I1 failed" and the start guard)
    assert 'KNOWN_STOPS = ("A2/I1 failed", START_STOP)' in SEQ_SRC
    assert C.D42_STOP_STATES == {C.START_STOP_REASON: "KNOWN", C.CARRY_STOP_REASON: "UNKNOWN",
                                 C.A_EMPTY_REASON: "UNKNOWN"}
    for why in C.CARRY_RULE_WHY:
        assert f'why.append("{why}")' in SEQ_SRC


def test_d42_online_rules_match_the_executor():
    assert ('"carry_loss": [CARRY_AP_N, CARRY_FT_N, CARRY_TRACK_MM, CARRY_FT_REF_N],' in SEQ_SRC
            and '"start_guard_rad": START_TOL_RAD, "a_empty_mm": A_EMPTY_MM' in SEQ_SRC)
    assert C.D42_ONLINE_RULES == {"carry_loss": C.CARRY_RULE, "start_guard_rad": C.START_GUARD_RAD,
                                  "a_empty_mm": C.A_EMPTY_MM}


def _c2c_win(t0, mean, slope, dec):
    return {"t0": t0, "t1": round(t0 + 0.15, 6), "n": 30, "mean_N": mean, "slope_N_s": slope, "decision": dec,
            "apB_mm": 55.5, "apB_in_band": True, "A_act_force": 0.0, "A_ctrl": 0.0}


def _fingers(a: dict) -> dict:
    """What the executor adds to a release decision since P-277 (way 4): the answer of P-198 alone, and the number of
    looks that waited because B's fingers stand at a cube's width. Works on the windows as given."""
    for w in a["windows"]:
        old = C.a7d_c2c_window_decision(w["mean_N"], w["slope_N_s"])
        if old != "recheck" and "present_rule" not in a:
            a["present_rule"] = {"result": old, "t": w["t1"]}
        if old == "drop" and w["apB_in_band"]:
            a["fingers_waited"] = a.get("fingers_waited", 0) + 1
    return a


def _c2c_rec(windows, result, failsafe=None):
    """d42_record with release k=1's A7d decision replaced by a C2c chain (in A7d_log and handoff_logs)."""
    rec = d42_record()
    a = {"k": 1, "result": result, "sep_mm": 57.0, "t_sep": windows[0]["t0"], "windows": windows,
         "mean_N": windows[-1]["mean_N"], "slope_N_s": windows[-1]["slope_N_s"], "t_decision": windows[-1]["t1"]}
    if failsafe is not None:
        a["failsafe"] = failsafe
    _fingers(a)
    rec["A7d_log"] = [a if x.get("k") == 1 and x.get("mode") != "watch" else x for x in rec["A7d_log"]]
    rec["handoff_logs"]["1"]["A7d"] = [dict(a)]
    return rec


def _c2c_8(rec):
    return [f for f in C.thresholds_in_force(rec, _angles(rec)) if "A7d" in f]


def test_c2c_window_rule_matches_the_executor():
    """P-198: criteria's window rule equals seq_tour.a7d_window_decision on a grid of means and slopes."""
    ns = {"np": np}
    tree = ast.parse(SEQ_SRC)
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "a7d_window_decision"
            or isinstance(n, ast.Assign) and any(isinstance(t, ast.Tuple) and any(getattr(e, "id", "").startswith(
                "A7D_") for e in t.elts) for t in n.targets)]
    exec(compile(ast.Module(body=keep, type_ignores=[]), "seq_tour", "exec"), ns)
    ts = [0.005 * i for i in range(30)]
    for mean in (-0.65, -0.12, -0.11, -0.05, 0.0, 0.064, 0.109, 0.11, 0.5):
        for slope in (-3.0, 0.0, 2.4, 2.6, 10.6):
            fz = [mean + slope * (t - 0.0725) for t in ts]
            got, m, sl = ns["a7d_window_decision"](ts, fz)
            assert got == C.a7d_c2c_window_decision(m, sl), (mean, slope, got)


def test_c2c_chains_pass_and_inconsistent_chains_fail():
    t = 10.0
    ok2 = [_c2c_win(t, -0.64, 10.6, "recheck"), _c2c_win(t + 0.15, 0.4, 0.2, "ok")]     # the D10 false-alarm shape
    assert _c2c_8(_c2c_rec(ok2, "ok")) == []
    drop1 = [dict(_c2c_win(t, 0.01, 0.0, "drop"), apB_mm=49.0, apB_in_band=False)]       # nothing between B's fingers
    assert _c2c_8(_c2c_rec(drop1, "drop")) == []
    fs = [_c2c_win(t + 0.15 * i, -0.5, 5.0, "recheck") for i in range(4)]             # unresolved at 0.6 s
    assert _c2c_8(_c2c_rec(fs, "drop", failsafe=True)) == []
    longer = [_c2c_win(t + 0.15 * i, -0.5, 5.0, "recheck") for i in range(8)]             # P-319: until 1.2 s with B's fingers in the band
    assert _c2c_8(_c2c_rec(longer, "drop", failsafe=True)) == []
    assert _c2c_8(_c2c_rec(longer[:-1] + [_c2c_win(t + 1.05, 0.9, 0.2, "ok")], "ok")) == []
    bad = [
        (_c2c_rec([dict(drop1[0], decision="recheck")], "drop", failsafe=True), "decision recheck"),  # wrong decision
        (_c2c_rec(ok2, "drop"), "result drop"),                                                     # result != last
        (_c2c_rec(fs, "drop"), "last window re-check"),                                             # no failsafe flag
        (_c2c_rec([_c2c_win(t, -0.64, 10.6, "recheck"), _c2c_win(t + 0.2, 0.4, 0.2, "ok")], "ok"), "starts at"),
        (_c2c_rec([_c2c_win(t, 0.4, 0.2, "ok"), _c2c_win(t + 0.15, 0.4, 0.2, "ok")], "ok"), "a later window"),
        (_c2c_rec([_c2c_win(t + 0.15 * i, -0.5, 5.0, "recheck") for i in range(10)], "drop", failsafe=True), "horizon"),
        (_c2c_rec([dict(_c2c_win(t + 0.15 * i, -0.5, 5.0, "recheck"), apB_mm=60.0, apB_in_band=False) for i in range(5)],
                  "drop", failsafe=True), "0.6 s horizon"),                                          # P-319: fingers not at a cube's width
    ]
    for rec, needle in bad:
        f = _c2c_8(rec)
        assert any(needle in x for x in f), (needle, f)
    rec = _c2c_rec(ok2, "ok")
    del rec["handoff_logs"]["1"]["A7d"][0]["windows"]
    rec["A7d_log"] = [x for x in rec["A7d_log"] if x.get("k") != 1]
    assert any("C2c windows not recorded" in x for x in _c2c_8(rec))


def test_c2c_settings_required_in_scored_records_only():
    rec = d42_record()
    rec["scored"] = True
    _assert_pass(rec)
    del rec["online_rules"]["A7d_c2c"]
    for a in rec["A7d_log"] + [x for h in rec["handoff_logs"].values() for x in h.get("A7d", [])]:
        for key in ("windows", "present_rule", "fingers_waited"):
            a.pop(key, None)
    assert any("A7d_c2c" in x for x in C.thresholds_in_force(rec, _angles(rec)))
    rec["scored"] = False                                   # smoke (the D10 pilot): V0 records judged as before
    assert not any("A7d" in x for x in C.thresholds_in_force(rec, _angles(rec)))
    rec = d42_record()
    rec["online_rules"]["A7d_c2c"] = [2.0, 0.6]
    assert any("online_rules[A7d_c2c]" in x for x in C.thresholds_in_force(rec, _angles(rec)))


def _guard(dev=0.05, shift=None):
    sh = shift or [0.0] * 7
    return {"shift_rad": sh, "shifted": any(x != 0 for x in sh), "start_dev_rad": dev, "joint": 3,
            "ok": dev <= 0.2}


def _crule(fired=None, dmax=0.5, tmax=3.0):
    return {"fired": fired, "samples": 1600, "apA_min_mm": 55.6, "apA_max_mm": 55.9, "dF_max_N": dmax,
            "track_max_mm": tmax, "f_ref_N": [0.0, 0.0, 20.0]}


def d42_record(seed: int = 33000, hold: str = "c1", r: int = 0) -> dict:
    """clean_record as the D42 executor writes it: online_rules with the D42 settings, carry_logs with the start
    guard per carry, the carry rule in the C2_carry phase entry, the start guard in every A receive's handoff log."""
    rec = clean_record(seed, hold, r)
    rec["online_rules"].update({"carry_loss": [2, 5.0, 10.0, 20], "start_guard_rad": 0.2, "a_empty_mm": 45.0})
    kinds = [o.split(":")[0] for o in rec["ops"]]
    cl, n = {}, 0
    for i, kd in enumerate(kinds):
        if kd == "carry":
            n += 1
            sfx = "" if n == 1 else f"#{n}"
            cl[str(i)] = {"start_guard": _guard(), "phases": [f"C1_park{sfx}", f"C2_carry{sfx}"], "fired": None}
            rec["phases"][f"C2_carry{sfx}"]["carry_rule"] = _crule()
            rec["phases"][f"C2_carry{sfx}"]["slowed_segments"] = []
    rec["carry_logs"] = cl
    rec["online_rules"]["A7d_c2c"] = [2.5, 0.6]             # P-198: the executor records the C2c settings
    for a in rec["A7d_log"] + [x for h in rec["handoff_logs"].values() for x in h.get("A7d", [])]:
        if a.get("mode") != "watch" and a.get("t_sep") is not None:
            a["windows"] = [_c2c_win(a["t_sep"], a["mean_N"], 0.1, "ok" if a["mean_N"] >= 0.11 else "drop")]
            _fingers(a)
    hn = C.handoff_numbers(rec)
    for i, kd in enumerate(kinds):
        if kd == "a_receive":
            rec["handoff_logs"][str(hn[i])]["start_guard"] = _guard()
    return rec


def _d42_8(rec):
    return [f for f in C.thresholds_in_force(rec, _angles(rec)) if "online_rules[carry" in f or "start guard" in f
            or "carry" in f or "SAFE_STOP" in f or "start_guard" in f]


def test_d42_clean_record_passes_and_pre_d42_records_are_judged_as_before():
    _assert_pass(d42_record())
    rec = clean_record()
    assert not C.d42_record(rec) and C.d42_online_failures(rec) == []
    _assert_pass(rec)
    rec["scored"] = False                                  # a smoke record (D10 pilot) without the D42 fields: as before
    assert C.d42_online_failures(rec) == []


def test_d42_fields_are_required_in_scored_records():
    """P-197 (1): a scored record without the D42 fields fails (NOT_CHECKABLE under "8 thresholds"); with them it
    passes; smoke records are unaffected."""
    rec = clean_record()
    rec["scored"] = True
    fails = C.d42_online_failures(rec)
    assert len(fails) == 1 and "NOT_CHECKABLE" in fails[0] and "P-197" in fails[0], fails
    res = _ev(rec)
    assert not res["pass"] and any("P-197" in str(f) for f in res["failures"]), res["failures"]
    rec = d42_record()
    rec["scored"] = True
    assert C.d42_online_failures(rec) == []
    _assert_pass(rec)
    # a pre-D42 record with a carry and no D42 field: nothing new is asked of it
    assert "carry" in [o.split(":")[0] for o in rec["ops"]]


def test_d42_missing_settings_or_entries_fail():
    rec = d42_record()
    del rec["online_rules"]["carry_loss"]
    res = _ev(rec)
    assert not res["pass"] and any("online_rules[carry_loss] = None" in f for f in res["failures"])
    rec = d42_record()
    rec["carry_logs"] = {}
    res = _ev(rec)
    assert any("NOT_CHECKABLE: carry_logs has no entry for carry op 6" in f for f in res["failures"])
    rec = d42_record()
    del rec["phases"]["C2_carry"]["carry_rule"]
    assert any("NOT_CHECKABLE: carry_rule of carry op 6" in f for f in _ev(rec)["failures"])
    rec = d42_record()
    del rec["handoff_logs"]["2"]["start_guard"]
    assert any("start_guard of A receive op 2 not recorded" in f for f in _ev(rec)["failures"])
    rec = d42_record()
    del rec["carry_logs"]
    rec["online_rules"]["carry_loss"] = [2, 5.0, 10.0, 20]          # still a D42 record (online_rules key)
    assert any("NOT_CHECKABLE: carry_logs not recorded" in f for f in _ev(rec)["failures"])


def test_d42_guard_and_rule_decisions_must_agree_with_their_values():
    rec = d42_record()
    rec["carry_logs"]["6"]["start_guard"] = dict(_guard(), start_dev_rad=0.3)        # ok True but 0.3 rad
    assert any("start guard at carry op 6: ok=True" in f for f in _ev(rec)["failures"])
    rec = d42_record()
    rec["handoff_logs"]["4"]["start_guard"] = _guard(shift=[0, 0, 3.0, 0, 0, 0, 0])
    assert any("not whole turns" in f for f in _ev(rec)["failures"])
    rec = d42_record()
    rec["handoff_logs"]["4"]["start_guard"] = _guard(shift=[0, 0, 2 * math.pi, 0, 0, 0, 0])   # a legal shift
    _assert_pass(rec)
    rec = d42_record()
    rec["phases"]["C2_carry"]["carry_rule"] = _crule(tmax=12.0)                     # should have fired
    assert any("rule not fired with" in f for f in _ev(rec)["failures"])
    rec = d42_record()
    fired = {"t": 80.0, "sample": 30, "why": ["A aperture out of band"], "apA_mm": 55.5, "dF_N": 0.1,
             "track_mm": 2.0}                                                         # 55.5 mm is inside the band
    rec["phases"]["C2_carry"]["carry_rule"] = _crule(fired=fired)
    rec["carry_logs"]["6"]["fired"] = fired
    fs = _ev(rec)["failures"]
    assert any("fired 'A aperture out of band' but apA 55.5" in f for f in fs)
    assert any("carry rule fired but the tour was not stopped there" in f for f in fs)


def _d42_stopped_at_carry(reason: str, state: str) -> dict:
    """d42_record stopped at carry op 6 (k = 4)."""
    rec = d42_record(33504)
    rec = _truncate(rec, 6, "C2_carry", ["t0", "t2"], [1, 2, 3, 4])
    rec["carry_logs"] = {"6": rec["carry_logs"]["6"]}
    if reason == C.CARRY_STOP_REASON:
        fired = {"t": 60.0, "sample": 30, "why": ["A aperture out of band"], "apA_mm": 4.4, "dF_N": None,
                 "track_mm": 2.4}
        rec["phases"]["C2_carry"]["carry_rule"] = _crule(fired=fired)
        rec["carry_logs"]["6"]["fired"] = fired
    else:
        rec["carry_logs"]["6"] = {"start_guard": _guard(dev=6.0), "phases": [], "fired": None}
        del rec["phases"]["C1_park"], rec["phases"]["C2_carry"]
    rec["phases"]["SAFE_STOP"] = _ph()
    rec["safe_stop"] = {"k": 4, "op": 6, "reason": reason, "t": 60.1, "state": state}
    rec["state_label"] = state
    return rec


@pytest.mark.parametrize("reason,state", [("carry loss suspected", "UNKNOWN"),
                                          ("carry/transit start discontinuity", "KNOWN")])
def test_d42_stops_fail_a_clean_tour_with_consistent_section_8(reason, state):
    rec = _d42_stopped_at_carry(reason, state)
    res = _ev(rec)
    assert not res["pass"]
    ids = _ids(res)
    assert "[5.1 ops-recorded]" in ids and "[5.4 safe-stop]" in ids
    assert not [f for f in res["failures"] if f.startswith("[8 ")], res["failures"]     # decision and label agree
    assert C.failure_reason(res["failures"]) == C.failure_reason(_ev(_d42_stopped_at_carry(reason, state))["failures"])
    # the wrong label, or the stop without its decision, is a §8 inconsistency
    bad = _d42_stopped_at_carry(reason, "UNKNOWN" if state == "KNOWN" else "KNOWN")
    assert any(f.startswith("[8 thresholds] SAFE_STOP") and "registered" in f for f in _ev(bad)["failures"])


def test_d42_stop_reason_without_its_decision_is_inconsistent():
    rec = _d42_stopped_at_carry("carry loss suspected", "UNKNOWN")
    rec["carry_logs"]["6"]["fired"] = None
    rec["phases"]["C2_carry"]["carry_rule"] = _crule()
    assert any("without a fired carry rule there" in f for f in _ev(rec)["failures"])
    rec = _d42_stopped_at_carry("carry/transit start discontinuity", "KNOWN")
    rec["carry_logs"]["6"]["start_guard"] = _guard()
    assert any("without a failed start guard there" in f for f in _ev(rec)["failures"])


def test_d42_failure_reason_of_a_stopped_clean_tour_names_the_stop_rule():
    """No new criterion id: a D42 stop in a clean tour still fails 5.1 ops-recorded first (as every SAFE_STOP); the
    reason (report only; G4_REASON_MAPPING_PROPOSAL, P-202 (2)) skips the stop's consequences and, as nothing else
    fails, names the stop rule (G6 g6_reasons M6c / M6d)."""
    for (reason, state), sub in zip((("carry loss suspected", "UNKNOWN"), ("carry/transit start discontinuity", "KNOWN")),
                                    ("carry_drop", "start_guard")):
        res = _ev(_d42_stopped_at_carry(reason, state))
        assert C.first_failing_criterion(res["failures"]) == "5.1 ops-recorded"
        assert C.failure_reason(res["failures"]) == "HANDOFF_FAILURE"
        d = C.reason_detail(res["failures"])
        assert d["from"] == "stop rule" and d["stop_reason"] == reason and d["sub_label"] == sub, d


# ---- fault tours: no D42 stop is an allowed decision of any fault --------------------------------------------------
def test_d42_a_empty_is_not_tf2():
    rec = tf2_record()
    _assert_pass(copy.deepcopy(rec))
    rec["safe_stop"] = dict(rec["safe_stop"], reason=C.A_EMPTY_REASON, state="UNKNOWN")
    rec["state_label"] = "UNKNOWN"
    res = _ev(rec)
    assert not res["pass"] and "[5.5 S1]" in _ids(res)
    s1 = [f for f in res["failures"] if f.startswith("[5.5 S1]")]
    assert any("rule_A2/I1" in f for f in s1)
    # labelled KNOWN instead (as TF2 expects): S1 still fails, and §8 flags the label
    rec["safe_stop"]["state"] = rec["state_label"] = "KNOWN"
    res = _ev(rec)
    assert "[5.5 S1]" in _ids(res) and any("registered UNKNOWN" in f for f in res["failures"])


def test_d42_a_empty_is_not_tf5_branch_ii():
    rec = tf5_record()
    rec["safe_stop"] = dict(rec["safe_stop"], reason=C.A_EMPTY_REASON)
    res = _ev(rec)
    assert not res["pass"]
    assert C.tf5_stop_rule(rec) is None
    assert any(f.startswith("[5.5 TF5-latency] NOT_CHECKABLE") for f in res["failures"])
    assert "[5.5 S1]" in _ids(res)


@pytest.mark.parametrize("make", [tf3_record, tf4_record, tf2_record, tf5_record])
@pytest.mark.parametrize("reason,state", [("carry loss suspected", "UNKNOWN"),
                                          ("carry/transit start discontinuity", "KNOWN")])
def test_d42_carry_and_transit_stops_are_no_fault_decision(make, reason, state):
    rec = make()
    rec["safe_stop"] = dict(rec["safe_stop"], reason=reason, state=state)
    rec["state_label"] = state
    res = _ev(rec)
    assert not res["pass"] and "[5.5 S1]" in _ids(res)
    # the stop sits on a turn / B receive, where no carry or transit runs: §8 finds no decision for it
    assert any(f.startswith("[8 thresholds] SAFE_STOP") for f in res["failures"])


def test_d42_tf1_any_stop_fails():
    rec = tf1_record()
    rec["safe_stop"] = {"k": 4, "op": 6, "reason": C.CARRY_STOP_REASON, "t": 60.0, "state": "UNKNOWN"}
    res = _ev(rec)
    assert not res["pass"] and "[5.1 ops-recorded]" in _ids(res)


def test_d42_analyze_faults_rules():
    AF = C.analyze_faults()
    assert AF.stop_rules({"reason": C.A_EMPTY_REASON}) == [AF.A_EMPTY_RULE]
    assert AF.stop_rules({"reason": "A2/I1 failed"}) == ["A2/I1"]
    assert AF.stop_rules({"reason": "A2/I1 failed (A separated)"}) == ["A2/I1"]
    assert AF.tf5_branch({"reason": C.A_EMPTY_REASON}) is None
    assert AF.stop_rules({"reason": C.START_STOP_REASON}) == [C.START_STOP_REASON]
    assert "carry_loss" in AF.UNKNOWN_RULES
    rec = _d42_stopped_at_carry("carry loss suspected", "UNKNOWN")
    assert AF.rules_fired(rec) == {"carry_loss": ["6"]}
    rec["fault"] = {"id": "TF3", "op": 3, "op_kind": "turn"}
    s5 = AF.signal5_state_label(rec)
    assert s5["checks"].get("label_UNKNOWN") is True and s5["checks"].get("UNKNOWN_since_rule_fired") is True
    rec = _d42_stopped_at_carry("carry/transit start discontinuity", "KNOWN")
    rec["fault"] = {"id": "TF3", "op": 3, "op_kind": "turn"}
    assert AF.signal5_state_label(rec)["checks"].get("label_KNOWN") is True
    assert AF.rules_fired(clean_record()) == {}


# ---------------------------------------------------------------------------------------------------------------------
# P-277: aiming and the more patient drop check (way 4), both named by every record
# ---------------------------------------------------------------------------------------------------------------------

def _section8(rec, **kw):
    return [f for f in _judge(rec, **kw)["failures"] if f.startswith("[8 ")]


def test_online_rules_known_is_what_the_executor_writes():
    tree = ast.parse((D28 / "seq_tour.py").read_text(encoding="utf-8"))
    keys = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value == "online_rules":
                    keys |= {x.value for x in v.keys}
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Subscript) and isinstance(n.value.slice, ast.Constant) \
                and n.value.slice.value == "online_rules" and isinstance(n.slice, ast.Constant):
            keys.add(n.slice.value)
    assert keys == set(C.ONLINE_RULES_KNOWN)


@pytest.mark.parametrize("change", [
    lambda r: r["online_rules"].pop("A7d_fingers"), lambda r: r["online_rules"].update(A7d_fingers=False),
    lambda r: r["online_rules"].update(A7d_fingers=1), lambda r: r["online_rules"].update(A7d_fingers="True"),
    lambda r: r["online_rules"].pop("aim"), lambda r: r["online_rules"].update(aim=True),
    lambda r: r["online_rules"].update(aim="0" * 64), lambda r: r["online_rules"].update(new_rule=1),
    lambda r: r.pop("aim"), lambda r: r.update(aim={"angles_deg": r["aim"]["angles_deg"]}),
    lambda r: r.update(experiment="PR3")])
def test_switches_must_be_named_exactly_and_nothing_else(change):
    rec = clean_record()
    assert _section8(rec) == []
    kept = _angles(rec)
    change(rec)
    assert _section8(rec, aim_angles=kept)


def _record_with_half_turns():
    rec = next(r for r in (clean_record(s) for s in range(33000, 33100)) if len(r["aim"]["angles_deg"]) >= 2 and r["aim"]["not_aimed"])
    _assert_pass(rec)
    return rec


@pytest.mark.parametrize("change", [
    lambda a: a["angles_deg"].update({next(iter(a["angles_deg"])): [0.3, -0.4001, 0.0]}),        # not the plan's angle
    lambda a: a["angles_deg"].pop(next(iter(a["angles_deg"]))),                                  # a half turn without its angle
    lambda a: a["angles_deg"].update({"99": [0.1, 0.1, 0.0]}),                                   # an angle where none belongs
    lambda a: a["not_aimed"].clear(),                                                            # a half turn not named
    lambda a: a["angles_deg"].update({next(iter(a["angles_deg"])): None})])
def test_aim_places_and_angles_must_be_the_plans(change):
    rec = _record_with_half_turns()
    kept = _angles(rec)
    change(rec["aim"])
    assert _section8(rec, aim_angles=kept)


def test_aim_angles_above_the_limit_or_about_the_approach_fail_even_if_the_plan_says_so():
    for bad in ([0.9, 0.9, 0.0], [0.1, 0.0, 0.2]):
        rec = _record_with_half_turns()
        rec["aim"]["angles_deg"][next(iter(rec["aim"]["angles_deg"]))] = bad
        assert any("breaks the limit" in f for f in _section8(rec))


def test_aim_never_passes_uncompared():
    rec = _record_with_half_turns()
    assert not C.evaluate_record(rec)["pass"] and any("not compared" in f for f in C.evaluate_record(rec)["failures"])
    assert C.aggregate([{"id": "T0", "record": rec}])["status"] == "NOT PASSED"


def test_aim_places():
    ops = ["turn:U2", "b_receive", "a_receive", "turn:R2", "b_receive", "a_receive", "carry", "turn:F2", "b_receive",
           "a_receive", "turn:L", "turn:D2", "b_receive", "a_receive", "turn:B2", "turn:B2"]
    assert C.aim_places(ops) == ({"2", "8"}, {"t0", "t4", "t6+", "t8+"})


def _c2c_entry(**kw):
    w = {"t0": 10.0, "t1": 10.15, "n": 30, "mean_N": 0.03, "slope_N_s": 0.1, "decision": "recheck", "apB_mm": 55.2, "apB_in_band": True}
    v = {"t0": 10.15, "t1": 10.3, "n": 30, "mean_N": 0.8, "slope_N_s": 0.1, "decision": "ok", "apB_mm": 55.2, "apB_in_band": True}
    return {"k": 3, "result": "ok", "sep_mm": 57.0, "t_sep": 10.0, "t_decision": 10.3, "mean_N": 0.8, "slope_N_s": 0.1,
            "windows": [w, v], "present_rule": {"result": "drop", "t": 10.15}, "fingers_waited": 1, **kw}


def test_a_look_that_waited_for_the_fingers():
    f = C._a7d_c2c_failures
    assert f(_c2c_entry(), "x", True) == [] and f(_c2c_entry(), "x")            # only with the switch named
    for bad in ({"fingers_waited": 0}, {"fingers_waited": 2}, {"fingers_waited": True}, {"present_rule": None},
                {"present_rule": {"result": "ok", "t": 10.3}}, {"present_rule": {"result": "drop", "t": 10.3}}, {"result": "drop"}):
        assert f(_c2c_entry(**bad), "x", True), bad
    for key, v in (("apB_mm", 60.0), ("apB_in_band", False), ("mean_N", 0.5), ("slope_N_s", 9.0), ("decision", "drop")):
        e = copy.deepcopy(_c2c_entry())
        e["windows"][0][key] = v
        assert f(e, "x", True), key


# ---- reason mapping of clean-tour SAFE_STOPs (docs/G4_REASON_MAPPING_PROPOSAL.md; P-202 (2); report only) -----------
_SS = "{'k': 13, 'op': 22, 'reason': %r, 't': 80.0, 'state': 'UNKNOWN'}"
_STOP = ["[5.1 ops-recorded] SAFE_STOP %s is not a stop the fault rules allow (fault None)" % _SS,
         "[5.4 ops-completed] 22 of 30 planned operations", "[5.4 safe-stop] safe_stop = %s" % _SS,
         "[5.4 final-state] observed moves ['L', 'R2'] != drawn moves"]


def _stopped(reason, *extra):
    return [x % reason for x in _STOP[:1]] + list(extra) + [_STOP[1], _STOP[2] % reason, _STOP[3]]


def test_reason_of_a_stopped_clean_tour_is_the_first_criterion_after_the_stop_consequences():
    f = _stopped("A7d: drop suspected", "[5.3 contacts] phase C2_carry#2: robot_stand = 1",
                 "[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 13}]")
    assert C.first_failing_criterion(f) == "5.1 ops-recorded"              # unchanged (section order, P-188 F-order a)
    assert C.failure_reason(f) == "ROBOT_COLLISION"
    d = C.reason_detail(f)
    assert d["criterion"] == "5.3 contacts" and d["sub_label"] == "robot_stand" and d["stop_reason"] == "A7d: drop suspected"
    f = _stopped("A7d: drop suspected", "[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 7}]")
    assert C.failure_reason(f) == "HANDOFF_FAILURE" and C.reason_detail(f)["sub_label"] == "a7d_drop"
    f = _stopped("A2/I1 failed", "[5.3 support] unsupported_steps_total = 13445",
                 "[5.3 support] phase C2_carry#3: unsupported_steps = 13445", "[5.3 contacts] phase C2_carry#3: arm_arm = 2",
                 "[5.3 retries] handoff 9: 2 attempts")
    d = C.reason_detail(f)
    assert d["reason"] == "HANDOFF_FAILURE" and d["criterion"] == "5.3 support" and d["sub_label"] == "carry_drop", d
    f = _stopped("A2/I1 failed", "[5.3 support] unsupported_steps_total = 40", "[5.3 support] phase H3_5: unsupported_steps = 40")
    assert C.reason_detail(f)["sub_label"] == "support"
    f = _stopped("jam_stop", "[5.2 guard] t3: jam_stop fired in a clean tour: {'ft': 31.0}")
    assert C.failure_reason(f) == "EXCESS_FORCE"                            # part D (P-204 (3)): the stop rule names it
    assert C.reason_detail(f)["from"] == "stop rule" and C.reason_detail(f)["sub_label"] == "jam_stop"


def test_reason_of_a_stop_with_nothing_else_failing_is_the_stop_rule():
    for stop, want, sub in (("A7d: drop suspected", "HANDOFF_FAILURE", "a7d_drop"),
                            ("A2/I1 failed (A empty)", "HANDOFF_FAILURE", "a2i1_failed"),
                            ("carry loss suspected", "HANDOFF_FAILURE", "carry_drop"),
                            ("carry/transit start discontinuity", "HANDOFF_FAILURE", "start_guard"),
                            ("jam_stop+R2", "EXCESS_FORCE", "jam_stop"), ("R2", "HANDOFF_FAILURE", "r2")):
        d = C.reason_detail(_stopped(stop))
        assert (d["reason"], d["from"], d["sub_label"]) == (want, "stop rule", sub), (stop, d)
    d = C.reason_detail(_stopped("some new rule"))                         # unknown rule: the table, as before
    assert d["reason"] == "OTHER" and d["criterion"] == "5.1 ops-recorded" and d["from"] == "first failing criterion"


def test_reason_rule_leaves_other_records_unchanged():
    # another 5.1 ops-recorded failure (not the stop's own) stays first: OTHER
    f = _stopped("A7d: drop suspected", "[5.1 ops-recorded] 3 turn logs for 4 executed turn ops",
                 "[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 7}]")
    assert C.failure_reason(f) == "OTHER"
    # no SAFE_STOP (no '5.4 safe-stop'): unchanged; a missing safe_stop key is not a stop
    assert C.failure_reason(["[5.4 ops-completed] 3 of 30", "[5.4 final-state] x"]) == "HANDOFF_FAILURE"
    assert C.failure_reason(["[5.1 ops-recorded] ops_completed 3 of 30 planned, no SAFE_STOP",
                             "[5.4 safe-stop] safe_stop = not recorded"]) == "OTHER"
    # fault tours: a stop there has no plain '5.4 safe-stop' (TF1 re-states it under 5.5 S6): unchanged
    f = ["[5.1 ops-recorded] SAFE_STOP {'op': 9, 'reason': 'carry loss suspected'} is not a stop the fault rules allow",
         "[5.5 S1] expected A2/I1", "[5.5 S6 / 5.4 safe-stop] safe_stop = {'op': 9, 'reason': 'carry loss suspected'}"]
    assert C.failure_reason(f) == "OTHER" and C.reason_detail(f)["from"] == "first failing criterion"
    # every single-id reason of FRP Q2 stays as registered (the rule needs a parsed stop reason)
    for cid, want in FRP_Q2.items():
        assert C.failure_reason([f"[{cid}] x"]) == want, cid


def test_aggregate_reports_reason_details_beside_the_unchanged_reasons():
    rec = clean_record()
    rec["phases"]["C2_carry"]["robot_stand"] = 1
    res = _agg(_entries([rec]))
    assert res["failure_reasons"]["T0"] == {"reason": "ROBOT_COLLISION", "first_failing": "5.3 contacts",
                                            "criteria": ["5.3 contacts"]}
    assert res["failure_reason_details"]["T0"]["criterion"] == "5.3 contacts"
    assert res["failure_reason_details"]["T0"]["sub_label"] == "robot_stand"


D10_RES = E9 / "pilot_d10" / "run" / "results"


@pytest.mark.skipif(not (D10_RES / "MANIFEST.json").is_file(), reason="D10 records absent")
def test_d10_reasons_after_the_mapping_change_and_pass_fail_unchanged():
    """P-202 (2) condition: no D10 pass/fail outcome changes; the four stopped tours now report their causes, as G6's
    hand-written expectations (experiments/D49_g6_offline/results/d10_g6_reason_expectations.json, g6-offline-tools)."""
    man = json.loads((D10_RES / "MANIFEST.json").read_text(encoding="utf-8"))
    got = {}
    for t in man["trials"]:
        rec = json.loads((D10_RES / t["exp"] / f"{t['tid']}.json").read_text(encoding="utf-8"))
        ev = C.evaluate_record(rec, draw_seed=t.get("draw_seed"), expected_moves=t.get("sequence"), trace=None)
        d = C.reason_detail(ev["failures"])
        got[t["tid"]] = (ev["pass"], C.first_failing_criterion(ev["failures"]), d and (d["reason"], d["sub_label"]))
    assert got == {"s28145": (True, None, None), "s28146": (True, None, None),
                   "s28147": (False, "5.1 ops-recorded", ("ROBOT_COLLISION", "robot_stand")),
                   "s28148": (False, "5.1 ops-recorded", ("HANDOFF_FAILURE", "a7d_drop")),
                   "s28149": (False, "5.1 ops-recorded", ("HANDOFF_FAILURE", "carry_drop")),
                   "s28150": (False, "5.1 ops-recorded", ("HANDOFF_FAILURE", "a7d_drop"))}, got


def test_first_failing_criterion_within_a_section_follows_the_section_text_order():
    """P-188 F-order a / Appendix A: "within a section, in the order the criteria appear in §5.x" (CRITERION_ORDER; the
    same order as tools/verify_g4.py CRITERIA_ORDER), not the record's failure-list order (G4_REASON_MAPPING_PROPOSAL B)."""
    assert C.first_failing_criterion(["[5.2 core-rot] t0", "[5.2 drift] t2"]) == "5.2 drift"
    assert C.first_failing_criterion(["[5.3 penetration] phase H1_1", "[5.3 contacts] phase H3_2: arm_arm = 1"]) \
        == "5.3 contacts"
    assert C.first_failing_criterion(["[5.3 A7d-drop] x", "[5.3 retries] y", "[5.3 support] z"]) == "5.3 support"
    assert C.first_failing_criterion(["[5.4 final-state] x", "[5.4 ops-completed] y"]) == "5.4 ops-completed"
    assert C.first_failing_criterion(["[5.5 TF5-latency] x", "[5.5 S1] y"]) == "5.5 S1"
    assert C.first_failing_criterion(["[5.5 S6 / 5.3 contacts] x", "[5.5 S2] y"]) == "5.5 S2"   # S6 re-statement = S6
    assert C.first_failing_criterion(["[5.5 S6] x", "[5.5 S6 / 5.3 contacts] y"]) == "5.5 S6"   # equal rank: list
    assert C.first_failing_criterion(["[5.2 brand-new] x", "[5.2 guard] y"]) == "5.2 brand-new"  # unlisted: list order
    assert C.first_failing_criterion(["[5.4 scramble] x", "[5.4 final-state] y"]) == "5.4 scramble"   # G6's id
    assert C.first_failing_criterion(["[5.4 final-state] y", "[5.4 scramble] x", "[5.3 support] z"]) == "5.3 support"
    src = (E9 / "criteria.py").read_text(encoding="utf-8")
    emitted = set(re.findall(r'_f\("([0-9.]+ [A-Za-z0-9-]+)"', src)) | {"5.1 ops-recorded", "5.5 fault-definition",
                                                                       "8 thresholds"}
    emitted |= {f"5.5 S{i}" for i in range(1, 7)}
    assert emitted <= set(C.CRITERION_ORDER), emitted - set(C.CRITERION_ORDER)
    assert [c.split(" ", 1)[0] for c in C.CRITERION_ORDER] == sorted(
        (c.split(" ", 1)[0] for c in C.CRITERION_ORDER), key=lambda x: (C.FAILURE_REASON_SECTIONS + ("5.6",)).index(x))


# ---- part D (P-204 (3), docs/G4_REASON_MAPPING_PROPOSAL.md RM-5): jam stops name EXCESS_FORCE, unregistered stops OTHER
def test_part_d_jam_stop_names_excess_force_even_when_other_failures_remain():
    for stop in ("jam_stop", "jam_stop+R2"):
        for extra in (["[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 7}]"],
                      ["[5.3 contacts] phase H2_7: robot_stand = 1", "[5.3 retries] handoff 7: 2 attempts"],
                      ["[5.2 core-rot] t2: 2.155 > 2.0", "[5.4 missed-detections] t2 audit"]):
            d = C.reason_detail(_stopped(stop, *extra))
            assert (d["reason"], d["from"], d["criterion"], d["sub_label"], d["stop_reason"]) == (
                "EXCESS_FORCE", "stop rule", None, "jam_stop", stop), (stop, extra, d)
            assert C.first_failing_criterion(_stopped(stop, *extra)) == "5.1 ops-recorded"     # unchanged
    # a 5.1 failure other than the stop's own still comes first (as part A for every stop rule)
    f = _stopped("jam_stop", "[5.1 ops-recorded] 3 turn logs for 4 executed turn ops", "[5.2 guard] t3: jam_stop fired")
    d = C.reason_detail(f)
    assert (d["reason"], d["criterion"], d["from"]) == ("OTHER", "5.1 ops-recorded",
                                                        "first failing criterion after the stop's consequences"), d
    f = _stopped("jam_stop", "[5.1 numerical] qacc warning at step 5", "[5.2 guard] t3: jam_stop fired")
    assert C.failure_reason(f) == "SIM_NUMERICAL_ERROR"
    # the other registered stop rules keep part A (first remaining failure, else the stop rule)
    f = _stopped("R2", "[5.2 guard] t3: R2 fired in a clean tour")
    assert C.reason_detail(f)["criterion"] == "5.2 guard" and C.failure_reason(f) == "EXCESS_FORCE"
    f = _stopped("A2/I1 failed", "[5.3 A7d-drop] x")
    assert C.reason_detail(f)["criterion"] == "5.3 A7d-drop"


def test_part_d_unregistered_stop_keeps_other_even_when_other_failures_remain():
    for extra in ([], ["[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 7}]"],
                  ["[5.2 guard] t3: something fired", "[5.3 contacts] phase H2_7: arm_arm = 1"]):
        d = C.reason_detail(_stopped("something new", *extra))
        assert (d["reason"], d["criterion"], d["from"], d["stop_reason"]) == (
            "OTHER", "5.1 ops-recorded", "first failing criterion", "something new"), (extra, d)
    # an earlier 5.1 failure is still the first failing criterion (old rule on the whole list)
    assert C.failure_reason(_stopped("something new", "[5.1 numerical] nan")) == "SIM_NUMERICAL_ERROR"


# G6's stop-rule cases (experiments/D49_g6_offline/test_d49_reasons.py test_stop_rule_labels, g6-offline-tools 7fdc198):
# D10 s28148 (A7d drop decision at op 10, SAFE_STOP at op 10) with its safe_stop.reason replaced; G6's primary reason
# (g6_reasons.py M6a-M6f, M6z) per case. Part D makes G4's reason equal it in all ten.
G6_STOP_CASES = (("A7d: drop suspected", "HANDOFF_FAILURE"), ("A2/I1 failed", "HANDOFF_FAILURE"),
                 ("A2/I1 failed (A separated)", "HANDOFF_FAILURE"), ("A2/I1 failed (A empty)", "HANDOFF_FAILURE"),
                 ("carry loss suspected", "HANDOFF_FAILURE"), ("carry/transit start discontinuity", "HANDOFF_FAILURE"),
                 ("jam_stop", "EXCESS_FORCE"), ("jam_stop+R2", "EXCESS_FORCE"), ("R2", "HANDOFF_FAILURE"),
                 ("something new", "OTHER"))


@pytest.mark.skipif(not (D10_RES / "MANIFEST.json").is_file(), reason="D10 records absent")
def test_part_d_g6_stop_rule_cases_on_d10_s28148_agree_with_g6():
    man = json.loads((D10_RES / "MANIFEST.json").read_text(encoding="utf-8"))
    t = next(t for t in man["trials"] if t["tid"] == "s28148")
    base = json.loads((D10_RES / t["exp"] / "s28148.json").read_text(encoding="utf-8"))
    assert base["safe_stop"]["op"] == 10 and base["safe_stop"]["reason"] == "A7d: drop suspected"
    got = {}
    for stop, _want in G6_STOP_CASES:
        rec = copy.deepcopy(base)
        rec["safe_stop"]["reason"] = stop
        ev = C.evaluate_record(rec, draw_seed=t.get("draw_seed"), expected_moves=t.get("sequence"), trace=None)
        got[stop] = (ev["pass"], C.first_failing_criterion(ev["failures"]), C.failure_reason(ev["failures"]))
    assert got == {stop: (False, "5.1 ops-recorded", want) for stop, want in G6_STOP_CASES}, got
