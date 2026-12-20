"""Stand-in executor for the PR3 kit dry run (REHEARSAL ONLY; never a G4 result, never a simulation).

Implements run.py's executor interface (reset_phase, simulation_started, run_tour, teardown, artifact_paths) without
MuJoCo: run_tour reads the trial's (synthetic) plan and returns a criteria-passing seq_tour-format record built from
the plan's operation list with the synthetic-record helpers of tests/test_g4_criteria.py (the same helpers the
scored-run rehearsal of 2026-12-19 used). Every record carries "synthetic": true and its signals array the marker
`synthetic`. Selected seeds fail on purpose (PR3_STANDIN_FAIL="28167:core_rot,28170:safe_stop"), so the FAIL path of
the after-pilot walk can be rehearsed:
  core_rot   the second turn's core rotation is 2.263 deg (> 2.0; PR2 s28157 t8 had this value); all ops complete
  safe_stop  a SAFE_STOP at the third handoff (A2/I1 failed, as PR2 s28153 k7); later ops not completed
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
_T = None


def _tests():
    global _T
    if _T is None:
        spec = importlib.util.spec_from_file_location("g4_criteria_tests_for_standin", REPO / "tests" / "test_g4_criteria.py")
        _T = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = _T
        spec.loader.exec_module(_T)
    return _T


def plan_codes(plan: dict) -> list[str]:
    return [f"turn:{o['move']}" if o.get("op") == "turn" else str(o.get("op")) for o in plan["ops"]]


def record_for_plan(seed: int, hold: str, plan_path: str) -> dict:
    """tests/test_g4_criteria.clean_record's construction, over the plan's own operation list (so that the record's
    ops equal the hashed plan's ops, as verify_g4.py checks)."""
    T = _tests()
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    ops = plan_codes(plan)
    moves = plan["meta"]["moves"]
    phases, turn_logs, handoff_logs, a7d, decisions = {"H0": T._ph()}, {}, {}, [], []
    k, carries, cube = 0, 0, T.SOLVED
    for op in ops:
        kind = op.split(":")[0]
        if kind == "turn":
            tag = f"t{k}"
            while tag in turn_logs:
                tag += "+"
            for b in ("Z", "TP", "TA", "TURN", "TR"):
                phases[f"{b}_{tag}"] = T._ph()
            mv = op.split(":", 1)[1]
            cube = cube.apply_all(T.parse(mv))
            turn_logs[tag] = {"face": mv, "side": "+y", "B_target_offset_mm": [0.7, 0.0, 0.2],
                              "move": dict(T._pm(mv), observed_state=T._state(cube)),
                              "fault": None, "R2": {"fired": None, "roll_apB_max_mm": 55.4}}
        elif kind == "b_receive":
            k += 1
            for b in ("Z", "P1", "H1", "H2", "H3", "H4", "H5", "H6"):
                phases[f"{b}_{k}"] = T._ph()
            ent = {"k": k, "result": "ok", "sep_mm": 57.0, "t_sep": 10.0 * k, "mean_N": 0.5,
                   "t_decision": 10.0 * k + 0.15}
            a7d.append(ent)
            handoff_logs[str(k)] = {"B_target_offset_mm": [0.1, 0.0, 0.0],
                                    "attempts": [{"attempt": 1, "A2_ok": True, "I1_ok": True, "aperture_end_mm": 55.5}],
                                    "A2_ok": True, "I1_ok": True, "A7d": [dict(ent)]}
            decisions += [{"rule": "A2", "phase": f"H2_{k}", "t": 10.0 * k - 3, "aperture_end_mm": 55.5,
                           "band": list(T.BAND_B), "ok": True},
                          {"rule": "I1", "phase": f"H2_{k}", "t": 10.0 * k - 3, "aperture_end_mm": 55.5,
                           "band": list(T.BAND_B), "witness_max_dF_N": 5.0, "ok": True}]
        elif kind == "a_receive":
            k += 1
            for b in ("Z", "T1", "R1", "R2", "R3", "R4", "R5", "R6"):
                phases[f"{b}_{k}"] = T._ph()
            handoff_logs[str(k)] = {"fuse": {"pad_nominal_minus_giver_mm": 0.1, "new_minus_old_mm": [0.1, 0.0, 0.1]}}
        else:
            carries += 1
            sfx = "" if carries == 1 else f"#{carries}"
            phases[f"C1_park{sfx}"] = T._ph()
            phases[f"C2_carry{sfx}"] = T._ph()
    rec = T.clean_record(seed, hold)                  # every other field exactly as the tests' passing record
    rec.update({"plan": plan_path, "plan_meta": plan["meta"], "moves": moves, "ops": ops, "ops_completed": len(ops),
                "A7d_log": a7d, "handoffs_completed": k, "handoff_logs": handoff_logs, "phases": phases,
                "turn_logs": turn_logs, "online_decisions": decisions, "final_observed_state": T._state(cube),
                "synthetic": True, "synthetic_note": "PR3 kit dry run stand-in (pilot_r3/dryrun/standin.py); no simulation"})
    rec.pop(T.C.POSE_FIELD, None)
    return T._with_pose(rec)


def make_failing(rec: dict, how: str) -> dict:
    rec = copy.deepcopy(rec)
    if how == "core_rot":
        tags = list(rec["turn_logs"])
        mv = rec["turn_logs"][tags[1]]["move"]
        mv["core_rot_deg"], mv["ok_core_rot"], mv["ok_all"] = 2.263, False, False
    elif how == "safe_stop":
        ops = rec["ops"]
        idx = [i for i, o in enumerate(ops) if o in ("b_receive", "a_receive")][2]
        rec["safe_stop"] = {"k": 3, "op": idx, "reason": "A2/I1 failed (A empty)", "t": 30.0, "state": "stopped"}
        rec["ops_completed"] = idx
    else:
        raise ValueError(how)
    return rec


def fail_plan() -> dict:
    out = {}
    for part in os.environ.get("PR3_STANDIN_FAIL", "").split(","):
        if part.strip():
            s, how = part.split(":")
            out[int(s)] = how
    return out


class StandInExec:
    started = False

    @staticmethod
    def reset_phase() -> None:
        StandInExec.started = False

    @staticmethod
    def simulation_started() -> bool:
        return StandInExec.started

    @staticmethod
    def run_tour(trial: dict, scored_seeds) -> tuple[dict, dict]:
        import numpy as np
        StandInExec.started = True
        rec = record_for_plan(trial["seed"], trial["hold"], str(REPO / trial["plan"]))
        how = fail_plan().get(trial["seed"])
        if how:
            rec = make_failing(rec, how)
        sig = {"t": np.arange(4, dtype=float), "synthetic": np.ones(4)}
        return rec, {"trace": {"t": np.arange(4, dtype=float), "synthetic": np.ones(4)}, "signals": sig}

    @staticmethod
    def teardown() -> None:
        pass

    @staticmethod
    def artifact_paths() -> list[str]:
        return []
