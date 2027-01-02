"""D28 step 3b (P-179; UNSCORED): the D26 tour executor (D26 tour.py at 0d06de0 + P-177's signals dev3), generalised to
run a compiled plan (compile.py: a planner plan over D22's grasp graph with every arm motion planned offline) instead of
the fixed D22 FIXED-coax tour. Controller, monitor and audit are D26 tour.py's, unchanged; only the order of operations
and the offline paths come from the compiled plan:

    b_receive  A -> B: B receives at +x (pads rolled to the plan's axis), A releases and retreats   (tour.b_receive)
    a_receive  B -> A: A follows its compiled transit, receives, B releases and retreats            (tour.a_receive)
    turn       B turns a face while A holds: +x at B's handoff pose (G2's turn), ±y along the compiled B path
               (tour.turn / turn_y); before a ±y turn B's pads are set to y (no-op when they are)
    carry      B parks 100 mm up, A carries the cube along the compiled path (tour.carry); if the next operation is
               not a B receive, B then returns to its +x pre-grasp ("unpark", new)

The audit (G2 per-move checks, independent oracle, stages, support, magnets) is unchanged. For D22's own tour the
compiled plan reproduces tour_plan.json / turn_plan.json, and this executor runs the same operations as tour.py.

G4 step 4 (P-181, P-182; UNSCORED): robot-signal stops and injected faults.
- R1: the controller stops on robot signals only. After a turn: G2's `jam_stop` (wrist F/T tau_z or J7 stall) or R2.
  At a handoff: A2/I1 (one retry from H1 per handoff, at most RETRY_MAX_TOUR per tour; a second failure is SAFE_STOP
  with the state KNOWN) and A7d. The turn oracle and G2's per-move checks are audit only. A failed audit that no robot
  rule saw is recorded in `missed_detections`, and the tour goes on as the controller would.
- R2 (online, P-181): during the commanded roll (G2's `acc["rolling"]`), B's measured aperture > R2_AP_MM on R2_N
  consecutive 200 Hz monitor samples: the roll is frozen where it is (J7 held at its measured angle for the rest of the
  roll profile); G2's move then holds, opens and rolls back as usual. SAFE_STOP, state UNKNOWN.
- A7d (online, P-182): B's mean tared vertical F/T load over the A7D_WIN_S after A's pad separation (dev3 separation
  points) below A7D_MIN_N: drop suspected, SAFE_STOP, state UNKNOWN, no retry.
- P-184 (after fault pilot 28143): (b) if A separates before B's A2/I1 check has passed, A7d stays armed ("watch")
  until that check passes and fires on any A7D_WIN_S window mean below A7D_MIN_N (B stops closing; SAFE_STOP, UNKNOWN);
  (a) an A2/I1 failure while A's pads are apart (A7d's separation test) -> SAFE_STOP "A2/I1 failed (A separated)",
  state UNKNOWN, no retry. Neither changes the clean path (no A2/I1 failure there; A closed at every H2 end).
- Both rules read only the monitor's samples (no extra noise draws), so clean tours run bit-identically to 19abe86.
- Faults (`--fault TFn --fault-op I`, I = index into the plan's ops; P-181: after at least one turn):
    TF1  b_receive: B's close target stops at the 70 mm aperture on the first attempt only (A2/I1 retry succeeds)
    TF2  b_receive: as TF1 on both attempts (D26 F1): SAFE_STOP, KNOWN
    TF3  turn: B's turn grasp at the G2 two_layer depth (insertion 0.025 m, pads across the layer boundary by 6 mm)
    TF4  turn: B opens halfway through the roll (G2's OPEN_MIDTURN)
    TF5  b_receive: A's ramped release runs after H1, before B closes (D26 F5)

P-185 (UNSCORED; record/runner interface, controller unchanged):
- `scored_tour` returns (record, arrays) to the E9 runner (experiments/E9_scored_g4/run.py) instead of writing files;
  `main` writes the same three files as before (tour_<tag>.json, trace_<tag>.npz, signals_<tag>.npz). The seed guard
  admits the manifest's scored seeds (SCORED_SEEDS) only inside a runner worker (RUNNER_ENV set); the command line
  keeps SEEDS_OK. `reset_phase` / `simulation_started` give the runner two_arm's first-control-step flag.
- Audit-only record fields for the independent criteria (E9_scored_g4/criteria.py §5.1, §5.4): `model_audit` (two_arm's
  model audit, computed when the arm was built), `t0_solved` and `t0_observed_state` (from the t0 oracle reading obs0),
  per turn `move.observed_state` (from the oracle reading turn_audit already uses), `final_observed_state` (from obs1),
  `sim_time_s` (d.time, read next to the magnet counters) and `numerical_failures`. They are computed from readings
  the code already takes, after them, in non-controller code (audit_t0_fields, audit_end_fields, cubie_state): no
  extra step, no mj_forward, no RNG draw. Cube states are CubieCube lists {cp, co, ep, eo}; cube_logic rebuilds them
  with CubieCube(**{k: tuple(v)}).

D40 carry RCA fixes (s28149 carry 3: a 2 pi wrap between an A receive's q_app and q_grasp made the first carry segment
command a full J3 turn in 0.167 s; approved P2 and P4; UNSCORED until registered):
- P2 start guard (align_start): at the start of every carry and every A transit, A's commanded joints are compared with
  the path's waypoint 0. A whole-turn difference on a +-2 pi joint shifts the path by those turns (the same postures;
  for a transit q_app too); any joint still more than START_TOL_RAD off is SAFE_STOP START_STOP before any motion,
  state KNOWN (an arm holds the cube, nothing moved). Carry segments get a joint-speed cap (carry_segment_T):
  TRANSIT_RATE on the first segment (from A's commanded joints), CARRY_RATE_MAX (compile.py's 0.5 rad per segment
  acceptance) on the planned segments; a segment under its cap keeps CARRY_T / 36, so a continuous path is unchanged.
- P4 carry-loss rule (carry_loss_update), online during C2_carry on the monitor's 200 Hz samples (robot signals only):
  A's aperture outside its A2 band on CARRY_AP_N consecutive samples, B's wrist-force change from its mean over the
  carry's first CARRY_FT_REF_N samples > CARRY_FT_N, or B's tracking error > CARRY_TRACK_MM: A's command stops where
  it is, SAFE_STOP CARRY_STOP, state UNKNOWN. A carry's audit (carry_audit: support, contacts, cubie penetration over
  its phases) that fails without the rule firing is recorded in `missed_detections`, as a turn's. An A2/I1 failure
  with A's aperture below A_EMPTY_MM (A closed on nothing) is SAFE_STOP "A2/I1 failed (A empty)", state UNKNOWN,
  no retry (as P-184 (a)).
- None of these draws a random number or steps the simulation: a tour whose paths are continuous and whose carry rule
  stays silent runs the same commands as before.

Usage (WSL): python seq_tour.py --seed S [--hold c1|straddle] --plan results/compiled/X.json --out DIR [--stop-after K]
             [--fault TF1..TF5 --fault-op I]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "D26_handoff_pilot"))
import handoff as HO  # noqa: E402
sys.path.append(str(Path(__file__).resolve().parent))
import aim as AM  # noqa: E402
import turn_log as TL  # noqa: E402

H, LY, TA, TR, FR, RA, SQR, bm, SG = HO.H, HO.LY, HO.TA, HO.TR, HO.FR, HO.RA, HO.SQR, HO.bm, HO.SG
HERE = Path(__file__).resolve().parent
SIM_QB_PRE = np.array([0.2074, -0.2843, -0.2552, 0.0065, 3.1021, 1.2863, -0.0598])   # turn_plan.py (B's +x pre-grasp)
SEEDS_OK = ((29875, 29899), (28100, 28199))          # used reserve (P-173), fresh block (P-174); 28128-28199 for G4 3c (P-180)
SCORED_SEEDS: frozenset = frozenset()               # G4 scored seeds: set only by scored_tour (E9 runner worker; P-185)
RUNNER_ENV = "E9_SCORED_G4_RESULTS"                # set by experiments/E9_scored_g4/run.py in its workers only
TRANSIT_RATE = 0.8
CARRY_T = 6.0                                        # s, A's carry (joint path from the plan)
APPROACH = TA.APPROACH
REZERO = True                                        # B's impedance target re-zeroed after its close (step 2 dev)
RECENTRE = True                                      # holder re-centres its cube estimate on C before each handoff
RECENTRE_MAX = 0.005                                 # m; a larger re-centre error is not acted on (recorded)
FUSE = True                                          # shared in-grip estimate passed at each handoff (P-176)
B_RATE = 0.6                                         # rad/s, B's joint-path speed (max joint) in the ±y transits
# G4 step 4 (P-181, P-182)
FAULTS = {"TF1": "b_receive", "TF2": "b_receive", "TF3": "turn", "TF4": "turn", "TF5": "b_receive"}
FAULT, FAULT_OP = None, None
R2_AP_MM, R2_N = 58.5, 2                             # P-181 R2 calibration (aa70b8c): clean roll window 54.62-56.92 mm
A7D_WIN_S, A7D_MIN_N = 0.15, 0.11                    # P-182: clean min 0.216 N (n = 87), F5 max 0.013 N (n = 3)
# P-198 (C2c, D43): a window that is reversed (mean < -A7D_MIN_N) or rising (least-squares slope > A7D_SLOPE_N_S) is
# not a drop decision: the next A7D_WIN_S window is evaluated instead; still unresolved A7D_HORIZON_S after the
# separation point -> drop (fail-safe). Window start and threshold unchanged (P-182 basis).
A7D_SLOPE_N_S, A7D_HORIZON_S = 2.5, 0.6
A7D_FINGERS = True                                   # P-277 (way 4, D65): before a stop, ask B's own fingers; False = the rule of P-198
A7D_FINGER_HORIZON_S = 1.2                           # P-319 (D81): last look while B's fingers stand at a cube's width; else A7D_HORIZON_S
AIM = True                                           # P-277 (D62): arm A's hand is turned by a fixed small angle at the receive before a half turn


def a7d_window_decision(ts, fz):
    """C2c decision of one closed A7d window (P-198): ("ok" | "drop" | "recheck", mean_N, slope_N_s)."""
    m = float(np.mean(fz))
    slope = float(np.polyfit(np.asarray(ts) - ts[0], fz, 1)[0]) if len(ts) >= 2 and ts[-1] > ts[0] else 0.0
    if m >= A7D_MIN_N:
        return "ok", m, slope
    if m < -A7D_MIN_N or slope > A7D_SLOPE_N_S:
        return "recheck", m, slope
    return "drop", m, slope
RETRY_MAX_TOUR = 3                                   # HD §3 recovery limits
TF3_INSERTION = 0.025                                # G2-7 two_layer (trials.py: insertion_u 0.025)
# D40 carry RCA (s28149 carry 3), P2 and P4 (approved; UNSCORED until registered)
WRAP_JOINTS = (0, 2, 4, 6)                           # xArm7 +-2 pi joints (J1, J3, J5, J7)
JLIM = 2 * np.pi - 0.01                              # their limits, as compile.py
START_TOL_RAD = 0.2                                  # P2: A's commanded joints vs a carry / transit's waypoint 0
START_STOP = "carry/transit start discontinuity"     # P2 SAFE_STOP reason (before any motion; state KNOWN)
CARRY_N_WP = 37                                      # compile.py: 37 carry waypoints (36 segments of CARRY_T / 36)
CARRY_SEG_MAX_RAD = 0.5                              # compile.select_carry: every planned carry segment < 0.5 rad
CARRY_RATE_MAX = CARRY_SEG_MAX_RAD / (CARRY_T / (CARRY_N_WP - 1))   # 3.0 rad/s: never limits a compiled segment
CARRY_AP_N, CARRY_FT_N, CARRY_TRACK_MM = 2, 5.0, 10.0   # P4 carry-loss rule (D40 detection_check, clean 21 carries)
CARRY_FT_REF_N = 20                                  # P4: B's F/T reference = mean of the carry's first 20 samples
CARRY_STOP = "carry loss suspected"                  # P4 SAFE_STOP reason (state UNKNOWN)
A_EMPTY_MM = 45.0                                    # P4: A's aperture below this = A closed on nothing (A2/I1 stop)
KNOWN_STOPS = ("A2/I1 failed", START_STOP)           # SAFE_STOP reasons whose state is KNOWN (an arm holds, no motion)


# ---- P2 / P4 pure helpers (robot signals and plan joints only; unit-tested without MuJoCo) ----------------------------
def rca_log_off(arm) -> None:
    """P-194 F1 (D44): stop the G3 RCA diagnostic log in a tour. rca_run.RCAArm sets _rca_on = True at the end of its
    __init__ (after the start sequence, which runs inside two_arm.TwoArm.__init__) and then samples contacts, magnet
    torques and joint torques into arm.log every 10 control steps; no tour code reads arm.log. _sample only reads
    MuJoCo data (no RNG, no writes to d, ctrl or controller state), so switching it off changes nothing but memory and
    time. rca_run.py and fresh_run.py are hashed in the G3 fresh_check_b1c FROZEN.md (sha256_frozen.txt) and listed in
    the G4 FROZEN_PATHS, so the switch is set here, on the instance, and the class default (on) is untouched."""
    arm._rca_on = False


def align_start(q_cmd, waypoints, tol: float = START_TOL_RAD) -> dict:
    """P2: a joint path's waypoints against A's commanded joints q_cmd at its start. On each +-2 pi joint whose
    difference q_cmd - waypoint 0 is a whole number of turns (within tol) the waypoints are shifted by those turns (the
    same postures; only if the whole shifted column stays inside the joint limits). ok: every joint of the (shifted)
    waypoint 0 within tol of q_cmd. A path that needs no shift is returned with its values unchanged."""
    q = np.asarray(q_cmd, float)
    W = np.array(waypoints, float)
    shift = np.zeros(W.shape[1])
    for j in WRAP_JOINTS:
        n = np.round((q[j] - W[0, j]) / (2 * np.pi))
        if n != 0 and abs(q[j] - W[0, j] - 2 * np.pi * n) <= tol and np.all(np.abs(W[:, j] + 2 * np.pi * n) < JLIM):
            shift[j] = 2 * np.pi * n
    if np.any(shift):
        W = W + shift
    dev = np.abs(W[0] - q)
    return {"waypoints": W, "shift_rad": shift.tolist(), "shifted": bool(np.any(shift)),
            "start_dev_rad": float(dev.max()), "joint": int(np.argmax(dev)) + 1, "ok": bool(dev.max() <= tol)}


def carry_segment_T(q_from, q_to, first: bool, n_wp: int = CARRY_N_WP) -> float:
    """P2: duration of one carry segment: the plan's CARRY_T / (n_wp - 1), longer only if the commanded step would
    exceed the joint-speed cap (mean rate over the segment, as the transits): TRANSIT_RATE on the first segment (from
    A's commanded joints, where an unplanned start offset shows), CARRY_RATE_MAX on the planned segments after it."""
    T = CARRY_T / (n_wp - 1)
    step = float(np.max(np.abs(np.asarray(q_to, float) - np.asarray(q_from, float))))
    return max(T, step / (TRANSIT_RATE if first else CARRY_RATE_MAX))


def carry_rule_state() -> dict:
    return {"n": 0, "ap_out": 0, "f_ref": [], "f0": None, "fired": None,
            "apA_min": None, "apA_max": None, "dF_max_N": 0.0, "track_max_mm": 0.0}


def carry_loss_update(st: dict, s: dict, band) -> dict | None:
    """P4 carry-loss rule, one 200 Hz monitor sample s (robot signals only: A's aperture, B's wrist force, B's
    tracking error) during a carry. Fires (st["fired"], returned) on the first sample with: A's aperture outside its
    A2 band on CARRY_AP_N consecutive samples, or |B's force - its mean over the carry's first CARRY_FT_REF_N samples|
    > CARRY_FT_N, or B's tracking error > CARRY_TRACK_MM. Keeps the per-carry extremes (margins) in st."""
    st["n"] += 1
    ap, f, tr = float(s["apA"]), np.asarray(s["f"], float), float(s["track_mm"])
    st["apA_min"] = ap if st["apA_min"] is None else min(st["apA_min"], ap)
    st["apA_max"] = ap if st["apA_max"] is None else max(st["apA_max"], ap)
    st["track_max_mm"] = max(st["track_max_mm"], tr)
    st["ap_out"] = st["ap_out"] + 1 if (ap < band[0] or ap > band[1]) else 0
    why = []
    if st["ap_out"] >= CARRY_AP_N:
        why.append("A aperture out of band")
    dF = None
    if st["f0"] is None:
        st["f_ref"].append(f)
        if len(st["f_ref"]) >= CARRY_FT_REF_N:
            st["f0"] = np.mean(st["f_ref"], axis=0)
    else:
        dF = float(np.linalg.norm(f - st["f0"]))
        st["dF_max_N"] = max(st["dF_max_N"], dF)
        if dF > CARRY_FT_N:
            why.append("B F/T change")
    if tr > CARRY_TRACK_MM:
        why.append("B tracking error")
    if why and st["fired"] is None:
        st["fired"] = {"t": float(s["t"]), "sample": st["n"], "why": why, "apA_mm": ap, "dF_N": dF, "track_mm": tr}
    return st["fired"]


def carry_rule_log(st: dict) -> dict:
    """The carry rule's record entry (JSON): decision and per-carry extremes."""
    return {"fired": st["fired"], "samples": st["n"], "apA_min_mm": st["apA_min"], "apA_max_mm": st["apA_max"],
            "dF_max_N": st["dF_max_N"], "track_max_mm": st["track_max_mm"],
            "f_ref_N": None if st["f0"] is None else [float(x) for x in st["f0"]]}


CARRY_AUDIT = (("ok_support", "unsupported_steps"), ("ok_no_nonpad_cube_contact", "robot_cube_nonpad"),
               ("ok_no_arm_arm", "arm_arm"), ("ok_no_table", "robot_table"), ("ok_no_stand_block", "robot_stand"),
               ("ok_no_stand_block", "robot_block"), ("ok_no_stand_block", "cube_stand"))


def carry_audit(entries: list, pen_limit_mm: float) -> list[str]:
    """P4, audit only (never called by controller code): the failed checks of one carry from its recorded phase entries
    (C1_park, C2_carry, C3_unpark): support kept, no non-pad / arm-arm / table / stand / block contact, cubie
    penetration within the G2 limit; the turn audit's ok_* names. Missing values fail."""
    failed = []
    for ok, key in CARRY_AUDIT:
        if any(e.get(key) != 0 for e in entries) and ok not in failed:
            failed.append(ok)
    if not all(isinstance(e.get("pen_cubie"), (int, float)) and e["pen_cubie"] <= pen_limit_mm for e in entries):
        failed.append("ok_penetration_cubie")
    return failed


# ---- audit-only record fields (P-185; E9_scored_g4/criteria.py). Never called by controller code: they take readings
# the tour has already made (oracle observations, the arm's model audit, d.time) and only format them. --------------
def phase_end_core_pose(poses: dict, pose_t: dict) -> dict:
    """P-185 / D8: the core pose in A's and B's gripper-base frames at the end of every phase, exactly the h.rel
    readings run_phase already takes (unrounded floats): {phase: {"t", "A": {"p_mm", "R"}, "B": {"p_mm", "R"}}}."""
    out = {}
    for name, v in poses.items():
        e = {"t": pose_t.get(name)}
        for side in ("A", "B"):
            p, R = v[side]
            e[side] = {"p_mm": [float(x) * 1e3 for x in p], "R": [[float(x) for x in row] for row in R]}
        out[name] = e
    return out


def cubie_state(state) -> dict | None:
    """A cube_logic CubieCube as plain lists (JSON); None when the oracle reading is invalid (state unknown).
    cube_logic.CubieCube(**{k: tuple(v) for k, v in x.items()}) rebuilds it."""
    if state is None:
        return None
    return {"cp": [int(v) for v in state.cp], "co": [int(v) for v in state.co],
            "ep": [int(v) for v in state.ep], "eo": [int(v) for v in state.eo]}


def audit_t0_fields(arm, obs0) -> dict:
    """§5.1: model audit (two_arm.model_audit, computed once when the arm was built) and the cube solved at t0 (the
    t0 oracle reading obs0, as G2's run: obs.valid and obs.state == SOLVED)."""
    st = obs0.state if obs0.valid else None
    return {"model_audit": arm.model_audit, "t0_solved": bool(obs0.valid and obs0.state == TA.SOLVED),
            "t0_observed_state": cubie_state(st)}


def audit_end_fields(arm, obs1) -> dict:
    """§5.1 / §5.4: simulated time (read where the magnet counters are read: magnets.steps == round(sim_time_s / dt)),
    the simulator's numerical-failure log, and the observed final state (the end oracle reading obs1)."""
    return {"sim_time_s": float(arm.d.time),
            "numerical_failures": list(getattr(arm.sim, "numerical_failures", []) or []),
            "final_observed_state": cubie_state(obs1.state if obs1.valid else None)}


def run(seed: int, hold: str, plan_path: str, stop_after: int = 10 ** 6) -> dict:
    assert any(lo <= seed <= hi for lo, hi in SEEDS_OK) or seed in SCORED_SEEDS, seed
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    assert plan.get("fail") is None and plan.get("ops"), ("compiled plan failed or empty", plan.get("fail"))
    ops = plan["ops"]
    assert all(o["plan"]["chosen"] is not None for o in ops if o["op"] != "b_receive"), "compiled plan incomplete"
    SQR.SQ.clear()
    SQR.SQ.update(FR.FROZEN_ARMS["b1c"])
    start = TR.start_draw(seed)
    TR.configure({"insertion_u": HO.HOLDS[hold]}, start)
    cfg = RA.RunConfig(policy=RA.ZeroResidual(), seed=seed, trace=False)
    FR.FreshArm.ABORT_IF_VOID = False
    arm = FR.FreshArm(TR.L, TR.HC, TR.DEFAULTS["grip"], config=cfg)
    rca_log_off(arm)                                 # P-194 F1: the RCA diagnostic log is not used in tours
    t0rec = FR.FreshArm.T0
    rec = {"seed": seed, "hold": hold, "t0": t0rec, "void": bool(t0rec["void_reasons"]), "stop_after": stop_after,
           "signals_thresholds": SG.ACTIVE, "plan_meta": plan["meta"], "rezero": REZERO,
           "recentre": RECENTRE, "fuse": FUSE, "plan": str(plan_path), "plan_meta": plan["meta"],
           "moves": plan["meta"]["moves"], "ops": [o["op"] + (":" + o["move"] if o["op"] == "turn" else "") for o in ops]}
    if FAULT is not None:                            # P-181: the fault's operation kind, after at least one turn
        assert FAULT in FAULTS and FAULT_OP is not None and 0 <= FAULT_OP < len(ops), (FAULT, FAULT_OP)
        assert ops[FAULT_OP]["op"] == FAULTS[FAULT], (FAULT, FAULT_OP, ops[FAULT_OP]["op"])
        assert any(o["op"] == "turn" for o in ops[:FAULT_OP]), "P-181: the fault must follow at least one turn"
        if FAULT == "TF4":
            assert hasattr(TA, "OPEN_MIDTURN")
    rec.update({"stop_mode": "robot signals (P-181 R1); oracle audit only",
                "fault": None if FAULT is None else {"id": FAULT, "op": FAULT_OP, "op_kind": FAULTS[FAULT]},
                "online_rules": {"A2/I1": SG.ACTIVE, "jam_stop": "two_arm FT_STOP / stall", "R2": [R2_AP_MM, R2_N],
                                 "A7d": [A7D_WIN_S, A7D_MIN_N],
                                 "A7d_c2c": [A7D_SLOPE_N_S, A7D_HORIZON_S], "retry_max_tour": RETRY_MAX_TOUR,
                                 "carry_loss": [CARRY_AP_N, CARRY_FT_N, CARRY_TRACK_MM, CARRY_FT_REF_N],
                                 "start_guard_rad": START_TOL_RAD, "a_empty_mm": A_EMPTY_MM}})
    aim = {}                                         # number of the receive -> angle; from the plan and fixed numbers alone (aim.py)
    if A7D_FINGERS:
        rec["online_rules"]["A7d_fingers"] = True
        rec["online_rules"]["A7d_finger_horizon_s"] = A7D_FINGER_HORIZON_S
    if AIM:
        aim, rec["aim"] = AM.angles(ops)
        rec["online_rules"]["aim"] = AM.NUMBERS_SHA256
    if rec["void"]:                                  # P-185 audit fields of a void start (no step follows)
        obs_v = arm.ro.observe(arm.d)
        rec.update(audit_t0_fields(arm, obs_v))
        rec.update(audit_end_fields(arm, obs_v))
        rec.update({"magnets": arm.magnet_stats(), "audit_violations": list(getattr(arm.sim, "violations", []) or [])})
        return rec
    h = HO.Handoff(arm)
    h.mon = SG.Monitor(h, seed, LY.calib(), TA.FT_NOISE)
    d, ro = arm.d, arm.ro

    # ---- online robot-signal rules R2 and A7d (P-181, P-182): checked on each new monitor sample ------------------
    ctl = {"r2": None, "r2_n": 0, "r2_frozen": None, "r2_ap_max": None, "r2_log": {},
           "a7d": None, "a7d_log": [], "a7d_watch": None, "chain_watch": False, "retries": 0, "seen": (None, 0),
           "carry": None}
    step_raw = h.step

    def on_sample(s):
        ph = h.phase
        if ph.startswith("TURN_") and arm.acc.get("rolling"):            # R2: only while the roll is commanded
            ap = s["apB"]
            ctl["r2_ap_max"] = ap if ctl["r2_ap_max"] is None else max(ctl["r2_ap_max"], ap)
            ctl["r2_n"] = ctl["r2_n"] + 1 if ap > R2_AP_MM else 0
            if ctl["r2"] is None and ctl["r2_n"] >= R2_N:
                ctl["r2_frozen"] = float(d.qpos[arm.qB[6]])                # B's own J7 encoder
                ctl["r2"] = {"t": s["t"], "apB_mm": ap, "phase": ph, "j7_frozen_rad": ctl["r2_frozen"]}
        a = ctl["a7d"]
        if a is not None and a.get("result") is None:                    # A7d: armed for one release
            if a.get("t_sep") is None:
                if a.get("sep_mm") is None:
                    a["sep_mm"] = (SG.THRESHOLDS[SG.ACTIVE]["a7e_sep_ap_vert_mm"] if s["padA_z"] > 0.7
                                   else SG.THRESHOLDS[SG.ACTIVE]["a7e_sep_ap_mm"])
                if s["apA"] > a["sep_mm"]:
                    a["t_sep"], a["fz"], a["ts"], a["win_t0"], a["windows"] = s["t"], [], [], s["t"], []
            if a.get("t_sep") is not None:
                if s["t"] < a["win_t0"] + A7D_WIN_S - 1e-9:
                    a["fz"].append(float(s["f"][2] - h.mon.tare[2]))
                    a["ts"].append(float(s["t"]))
                else:                                                    # a window closed: C2c (P-198)
                    dec, m, slope = a7d_window_decision(a["ts"], a["fz"])
                    lo, hi = SG.THRESHOLDS[SG.ACTIVE]["band"]["apB"]
                    if A7D_FINGERS:                                      # P-277: robot signals only (B's aperture encoder)
                        if dec != "recheck" and "present_rule" not in a:  # logged, not acted on: where P-198 alone would decide
                            a["present_rule"] = {"result": dec, "t": s["t"]}
                        if dec == "drop" and lo <= s["apB"] <= hi:       # no load, but B's fingers stand at a cube's width:
                            dec, a["fingers_waited"] = "recheck", a.get("fingers_waited", 0) + 1   # look again, at most to the horizon
                    a["windows"].append({"t0": a["win_t0"], "t1": s["t"], "n": len(a["fz"]), "mean_N": m,
                                         "slope_N_s": slope, "decision": dec,
                                         "apB_mm": float(s["apB"]), "apB_in_band": bool(lo <= s["apB"] <= hi),
                                         "A_act_force": float(d.actuator_force[arm.gA]),
                                         "A_ctrl": float(d.ctrl[arm.gA])})        # logged, not acted on
                    if dec == "recheck" and s["t"] >= a["t_sep"] + A7D_HORIZON_S - 1e-9:
                        dec, a["failsafe"] = "drop", True                  # unresolved at the horizon
                    if A7D_FINGERS:                                      # P-319: arm A stands still until the release phase ends, so
                        if "failsafe" in a and lo <= s["apB"] <= hi and s["t"] < a["t_sep"] + A7D_FINGER_HORIZON_S - 1e-9:
                            dec = "recheck"                              # with B's fingers at a cube's width a later look delays no stop
                            del a["failsafe"]
                    if dec == "recheck":
                        a["win_t0"], a["fz"], a["ts"] = s["t"], [], []
                    else:
                        a["mean_N"], a["slope_N_s"] = m, slope
                        a["t_decision"] = s["t"]
                        a["result"] = dec
                        a.pop("fz"), a.pop("ts")
                        if a["result"] == "ok" and ctl["chain_watch"]:   # P-184 (b): A let go before B's check:
                            watch_arm(a["k"], s["t"])                     # watch from this sample on, no gap
        w = ctl["a7d_watch"]
        if w is not None and w.get("result") is None:                    # A7d watch (P-184 (b)): every 0.15 s window
            w["buf"].append((s["t"], float(s["f"][2] - h.mon.tare[2])))  # until B's A2/I1 check has passed
            while w["buf"] and w["buf"][0][0] < s["t"] - A7D_WIN_S + 1e-9:
                w["buf"].pop(0)
            if s["t"] - w["t0"] >= A7D_WIN_S - 1e-9:
                m = float(np.mean([v for _, v in w["buf"]]))
                w["min_mean_N"] = m if w.get("min_mean_N") is None else min(w["min_mean_N"], m)
                if m < A7D_MIN_N:
                    w.update({"result": "drop", "mean_N": m, "t_decision": s["t"], "phase": ph})
        c = ctl["carry"]
        if c is not None and c["fired"] is None:                         # P4 carry-loss rule: armed in C2_carry only
            carry_loss_update(c, s, SG.THRESHOLDS[SG.ACTIVE]["band"]["apA"])

    def step_hooked(n: int = 1) -> None:
        for _ in range(n):
            if ctl["r2_frozen"] is not None and arm.acc.get("rolling"):
                arm.set_roll(ctl["r2_frozen"])                             # R2: hold the roll where it was frozen
            step_raw(1)
            S = h.mon.samples.get(h.phase)
            if S and (h.phase, len(S)) != ctl["seen"]:
                ctl["seen"] = (h.phase, len(S))
                on_sample(S[-1])

    h.step = step_hooked
    turn_places = {}                                  # audit (P-277): read by nothing below, only stored
    h.step = TL.with_log(h, arm, step_hooked, turn_places)

    def a7d_arm(k):
        ctl["a7d"] = {"k": k, "result": None}

    def a7d_finish():
        """End of the release (and its settle): the A7d decision, if the window has closed."""
        a = ctl["a7d"]
        ctl["a7d"] = None
        if a is not None:
            if a.get("result") is None and a.get("windows"):          # P-198: still re-checking when the release
                a.update({"result": "drop", "failsafe": True,          # ends: unresolved -> drop (fail-safe)
                          "mean_N": a["windows"][-1]["mean_N"], "slope_N_s": a["windows"][-1]["slope_N_s"],
                          "t_decision": a["windows"][-1]["t1"]})
            a.pop("fz", None)
            a.pop("ts", None)
            ctl["a7d_log"].append(a)
        return a

    def watch_arm(k, t0=None):
        ctl["a7d_watch"] = {"k": k, "mode": "watch", "result": None, "t0": float(d.time) if t0 is None else float(t0),
                            "buf": [], "min_mean_N": None}

    def watch_fired():
        w = ctl["a7d_watch"]
        return w is not None and w.get("result") == "drop"

    def watch_finish():
        w = ctl["a7d_watch"]
        ctl["a7d_watch"] = None
        if w is not None:
            w.pop("buf", None)
            w["result"] = w["result"] or "ok"
            ctl["a7d_log"].append(w)
        return w

    def a_separated():
        """P-184 (a): A's pads apart (A7d's separation test) on the latest monitor sample; robot signals only."""
        S = h.mon.samples.get(h.phase)
        if not S:
            return None
        s = S[-1]
        sep = (SG.THRESHOLDS[SG.ACTIVE]["a7e_sep_ap_vert_mm"] if s["padA_z"] > 0.7
               else SG.THRESHOLDS[SG.ACTIVE]["a7e_sep_ap_mm"])
        return bool(s["apA"] > sep)

    def a_empty():
        """P4: A's gripper closed on nothing (aperture far below its A2 band) on the latest monitor sample."""
        S = h.mon.samples.get(h.phase)
        if not S:
            return None
        return bool(S[-1]["apA"] < A_EMPTY_MM)
    obs0 = ro.observe(d)
    rec.update(audit_t0_fields(arm, obs0))           # P-185, audit: formats obs0 and the build-time model audit
    C = np.array([TR.L / 2, 0.0, TR.HC])
    phases, poses, stages = {}, {}, []
    pose_t = {}                                       # P-185 audit: sim time of each phase-end pose

    def nominal_A(nom):                              # A's nominal grasp pose from the compiled plan
        if nom["kind"] == "fk":                      # G2 start, after a carry: FK of the planned joints (as tour.py)
            return h.a_fk(np.array(nom["q"]))
        return np.array(nom["p"]), np.array(nom["R"])

    pBn = arm.pB_grasp.copy()                        # B's nominal grasp position (sim's G2 target, hold depth)

    cin = {"B": arm.RB.T @ (C - pBn)}                # each arm's estimate of the cube centre in its gripper frame

    def cube_from_A(nomA):                           # robot state: A's FK + A's in-grip estimate (nominal: no fuse)
        if not FUSE:
            pn, Rn = nomA
            cin["A"] = Rn.T @ (C - pn)
        return d.xpos[arm.baseA] + d.xmat[arm.baseA].reshape(3, 3) @ cin["A"]

    def cube_from_B():                               # robot state: B's FK + B's in-grip estimate
        return d.xpos[arm.bodyB] + d.xmat[arm.bodyB].reshape(3, 3) @ cin["B"]

    def fuse(giver, receiver, pad_nom):
        """Both arms hold the cube: the receiver's in-grip estimate becomes the giver's estimate (giver FK + giver
        in-grip estimate) in the receiver's measured frame, its pad-axis component set to the nominal (the receiver's
        pads centre the cube there). Robot state only (both arms' encoders and their estimates)."""
        if not FUSE:
            return None
        c = cube_from_A(None) if giver == "A" else cube_from_B()
        b = arm.baseA if receiver == "A" else arm.bodyB
        v = d.xmat[b].reshape(3, 3).T @ (c - d.xpos[b])
        old = cin[receiver].copy()
        log = {"pad_nominal_minus_giver_mm": float((pad_nom - v[1]) * 1e3)}
        v[1] = pad_nom
        cin[receiver] = v
        log["new_minus_old_mm"] = ((v - old) * 1e3).round(3).tolist()
        return log

    def add_phase(name):
        if name not in HO.PHASES:
            HO.PHASES.append(name)

    def run_phase(name, fn):
        if name in phases:                           # a name used before (e.g. a second carry): suffix
            name = f"{name}#{sum(1 for x in phases if x == name or x.startswith(name + '#')) + 1}"
        add_phase(name)
        h.phase = name
        arm.new_acc()
        t = float(d.time)
        out = fn() or {}
        out.update({k: v for k, v in arm.acc.items() if k in TA.CONTACT_KEYS or k in ("pen_pad", "track_err_mm")})
        out["sim_s"] = float(d.time) - t
        out["min_support"] = h.min_support.get(name)
        out["unsupported_steps"] = h.unsupported_steps.get(name, 0)
        phases[name] = out
        pA, RA_ = h.rel(arm.baseA)                   # audit
        pB, RB_ = h.rel(arm.bodyB)
        poses[name] = {"A": (pA, RA_), "B": (pB, RB_), "res": float(np.max(np.abs(TA.lattice_residual_deg(
            ro.poses(d)[1]))))}
        pose_t[name] = float(d.time)                 # audit (P-185, D8)
        return name

    # ---- B receives (A->B) -------------------------------------------------------------------------------------
    def b_receive(k, nomA, pad_axis, fault=None):
        """Returns (log, stop): stop None = handoff done; otherwise the SAFE_STOP reason (robot signals only)."""
        tgt = pBn + (cube_from_A(nomA) - C)
        pre = tgt + APPROACH * np.array([1.0, 0, 0])
        out = {"B_target_offset_mm": ((tgt - pBn) * 1e3).round(3).tolist()}
        miss = h.mon.angle_for_aperture(HO.F1_APERTURE_M)       # TF1/TF2: B's close target at the 70 mm aperture

        def p1():                                   # to the pre-grasp (its own phase: A1's tracking judgement
            p0 = arm.p_d.copy()                      # starts 1 s into H1, after the 1 s approach, as in the pilot)
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (pre - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {"pads": set_B_pads(pad_axis)}

        def h1():
            p0 = arm.p_d.copy()
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (tgt - p0)
                h.step(1)
            h.step(arm.secs(1.0))
            return {}

        def h2_to(target):
            def h2():
                arm.integ = False
                g0 = float(d.ctrl[arm.gB])
                n = arm.secs(abs(target - g0) / H.CLOSE_RATE)
                for i in range(1, n + 1):
                    if watch_fired():                # P-184 (b): A7d watch fired, stop closing where B is
                        return {"close_target_rad": float(target), "stopped_by_A7d_watch": True}
                    d.ctrl[arm.gB] = g0 + (target - g0) * i / n
                    h.step(1)
                h.step(arm.secs(0.3))
                return {"close_target_rad": float(target)}
            return h2

        def back():                                  # HD A2 path (handoff.back): B opens, returns to its pre-grasp
            c0 = float(d.ctrl[arm.gB])
            n = arm.secs(abs(c0 - arm.th_open) / H.CLOSE_RATE)
            for i in range(1, n + 1):
                d.ctrl[arm.gB] = c0 + (arm.th_open - c0) * i / n
                h.step(1)
            arm.integ = True
            p0 = arm.p_d.copy()
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (pre - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        def h3():
            # re-zero B's impedance target to its measured gripper position (B's own encoders): after closing on a cube
            # that A holds stiffly, B has complied onto the cube, off its target; without this, B's spring moves B and
            # the cube back to the target when A releases (dev tour 29899/29889: world drift +1.2..+2.9 mm per B grasp)
            off = (d.xpos[arm.bodyB] - arm.p_d).copy()
            if REZERO:
                arm.p_d = d.xpos[arm.bodyB].copy()
            h.step(arm.secs(0.5))
            out = {"B_comply_offset_mm": (off * 1e3).round(3).tolist(), "rezero": REZERO}
            if HO.NULL_TAU:
                out["null_tau"] = null_tau(h.phase)  # the phase's own name (H3_k, or H3_k#2 on a retry)
            return out

        def h4():
            r = h.release_A()
            h.step(arm.secs(0.3))
            return r

        def h5():
            h.move_A(h.a_retreat_targets(), 1.0)
            h.step(arm.secs(0.3))
            return {}

        def release_checked():                       # H4 with A7d armed (P-182); robot signals only
            a7d_arm(k)
            run_phase(f"H4_{k}", h4)
            a = a7d_finish()
            out.setdefault("A7d", []).append(a)
            return a is not None and a.get("result") == "drop"

        run_phase(f"P1_{k}", p1)
        attempts, released_early = [], False
        for attempt in (1, 2):
            run_phase(f"H1_{k}", h1)
            if fault == "TF5" and attempt == 1:      # deliberate unsupported release before B closes (D26 F5)
                released_early = True
                ctl["chain_watch"] = True            # P-184 (b): an A7d "ok" here starts the watch at once
                dropped = release_checked()
                ctl["chain_watch"] = False
                if dropped:
                    run_phase(f"BACK_{k}", back)     # B is open beside the cube: retreat to its pre-grasp
                    out["attempts"] = attempts
                    return out, "A7d: drop suspected"
                if ctl["a7d_watch"] is None:         # no separation seen in H4: watch from here
                    watch_arm(k)
                if watch_fired():                    # fired during the rest of the release phase
                    out["attempts"] = attempts
                    out.setdefault("A7d", []).append(watch_finish())
                    run_phase(f"BACK_{k}", back)
                    return out, "A7d: drop suspected"
            target = miss if (fault == "TF2" or (fault == "TF1" and attempt == 1)) else bm.DRIVE_RANGE[1]
            n2 = run_phase(f"H2_{k}", h2_to(target))
            if watch_fired():
                out["attempts"] = attempts
                out.setdefault("A7d", []).append(watch_finish())
                run_phase(f"BACK_{k}", back)
                return out, "A7d: drop suspected"
            a2 = h.mon.a2_now(n2, "apB")
            ok, i1 = a2["ok"], None
            if ok:
                run_phase(f"H3_{k}", h3)
                i1 = h.mon.i1_now(n2, "apB")
                ok = i1["ok"]
                if watch_fired():
                    attempts.append({"attempt": attempt, "A2_ok": a2["ok"], "I1_ok": i1["ok"],
                                     "aperture_end_mm": a2["aperture_end_mm"]})
                    out["attempts"] = attempts
                    out.setdefault("A7d", []).append(watch_finish())
                    run_phase(f"BACK_{k}", back)
                    return out, "A7d: drop suspected"
            attempts.append({"attempt": attempt, "A2_ok": a2["ok"], "I1_ok": None if i1 is None else i1["ok"],
                             "aperture_end_mm": a2["aperture_end_mm"]})
            if ok:
                if ctl["a7d_watch"] is not None:
                    out.setdefault("A7d", []).append(watch_finish())
                break
            sep = a_separated()
            if sep or a_empty():                     # P-184 (a) / P4: nothing holds the cube; no retry, state UNKNOWN
                out["attempts"] = attempts
                if ctl["a7d_watch"] is not None:
                    out.setdefault("A7d", []).append(watch_finish())
                run_phase(f"BACK_{k}", back)
                return out, "A2/I1 failed (A separated)" if sep else "A2/I1 failed (A empty)"
            run_phase(f"BACK_{k}", back)             # receiver opens, retreats; one retry per handoff, RETRY_MAX_TOUR
            if attempt == 2 or ctl["retries"] >= RETRY_MAX_TOUR:
                break
            ctl["retries"] += 1
        out["attempts"] = attempts
        out["A2_ok"], out["I1_ok"] = attempts[-1]["A2_ok"], attempts[-1]["I1_ok"]
        if not ok:
            return out, "A2/I1 failed"               # SAFE_STOP: A still holds, B has retreated; state KNOWN
        out["fuse"] = fuse("A", "B", float((arm.RB.T @ (C - pBn))[1]))
        if not released_early and release_checked():
            return out, "A7d: drop suspected"        # SAFE_STOP: B keeps its grip, no retry; state UNKNOWN
        run_phase(f"H5_{k}", h5)
        run_phase(f"H6_{k}", lambda: (h.step(arm.secs(1.0)), {})[1])
        return out, None

    def set_B_pads(axis):
        """D22 tour: B's pad normal along world y (n+x:y+y) or world z (n+x:y+z, tour step 6). B rolls J7 by 90 deg at
        its pre-grasp if its pad normal (its own FK) is not along the axis; the sense is checked on its own FK."""
        ax = np.array({"y": [0, 1.0, 0], "z": [0, 0, 1.0]}[axis])
        n0 = d.xmat[arm.bodyB].reshape(3, 3)[:, 1].copy()
        if abs(n0 @ ax) > 0.99:
            return {"rolled_deg": 0.0, "pad_normal": n0.round(4).tolist()}
        roll_B(90.0, 1.5)
        h.step(arm.secs(0.5))
        n1 = d.xmat[arm.bodyB].reshape(3, 3)[:, 1]
        rolled = 90.0
        if abs(n1 @ ax) < 0.99:
            roll_B(-180.0, 2.0)
            h.step(arm.secs(0.5))
            rolled = -90.0
            n1 = d.xmat[arm.bodyB].reshape(3, 3)[:, 1]
        return {"rolled_deg": rolled, "pad_normal": n1.round(4).tolist(), "ok": bool(abs(n1 @ ax) > 0.99)}

    def roll_B(deg, T):
        dl = np.radians(deg)
        s0 = arm.roll_cmd()
        n = arm.secs(T)
        for i in range(1, n + 1):
            arm.set_roll(s0 + dl * (0.5 - 0.5 * np.cos(np.pi * i / n)))
            h.step(1)

    def tau_now(ph, n=20):
        return float(np.mean([x["tau"][2] for x in h.mon.samples[ph][-n:]]))

    def null_tau(ph):                                # P-170, as handoff.null_tau, on the phase's samples
        log = {"tau0": tau_now(ph), "steps_deg": [], "tau": []}
        tau = log["tau0"]
        if abs(tau) < HO.NULL_TOL:
            return log
        step = HO.NULL_PROBE_DEG * np.sign(tau)
        for _ in range(HO.NULL_ITERS):
            roll_B(arm.roll_sign * step, 0.1)
            h.step(arm.secs(0.15))
            t1 = tau_now(ph)
            slope = (t1 - tau) / step
            log["steps_deg"].append(float(step))
            log["tau"].append(t1)
            tau = t1
            if abs(tau) < HO.NULL_TOL or slope >= 0:
                break
            step = float(np.clip(-tau / slope, -HO.NULL_MAX_STEP_DEG, HO.NULL_MAX_STEP_DEG))
        return log

    # ---- A receives (B->A) at tour transit j ------------------------------------------------------------------
    def a_receive(k, tp_):
        """Returns (log, stop): stop None = handoff done; START_STOP = P2 refused the transit before any motion."""
        c = tp_["chosen"]
        out = {}
        g = align_start(np.array(d.ctrl[arm.aA], float), c["waypoints"])     # P2: A's commanded joints vs the path
        out["start_guard"] = {key: g[key] for key in ("shift_rad", "shifted", "start_dev_rad", "joint", "ok")}
        if not g["ok"]:
            return out, START_STOP
        if g["shifted"]:                             # the same postures a whole turn round: shift the path and q_app
            c = {**c, "waypoints": g["waypoints"].tolist(),
                 "q_app": (np.array(c["q_app"], float) + np.array(g["shift_rad"])).tolist()}

        def t1():
            q = np.array(d.ctrl[arm.aA], float)
            for w in [np.array(x) for x in c["waypoints"]]:
                h.move_A(w, max(0.3, float(np.max(np.abs(w - q))) / TRANSIT_RATE))
                q = w
            h.step(arm.secs(0.5))
            return {"start_dev_rad": float(np.max(np.abs(np.array(c["waypoints"][0]) - np.array(tp_["qA_retreat"]))))}

        def r1():
            off = cube_from_B() - C
            p1, R1 = np.array(c["p_grasp"]) + off, np.array(c["R_grasp"])
            if k in aim:                             # P-277: about the believed cube centre
                p1, R1 = AM.turned(p1, R1, C + off, aim[k])
            pa, Ra = h.a_fk(np.array(c["q_app"]))
            q = h.a_ik_local(np.array(c["q_app"]), Ra.T @ (p1 - APPROACH * R1[:, 2] - pa), Ra.T @ R1)
            h.move_A(q, 1.0)
            h.step(arm.secs(0.3))
            for s_ in np.linspace(0, 1, 6)[1:]:
                pq, Rq = h.a_fk(q)
                q = h.a_ik_local(q, Rq.T @ (p1 - (1 - s_) * APPROACH * R1[:, 2] - pq), Rq.T @ R1)
                h.move_A(q, 0.2)
            h.step(arm.secs(1.0))
            errs = []
            for _ in range(HO.CL_ITERS):
                pm, Rm_ = d.xpos[arm.baseA].copy(), d.xmat[arm.baseA].reshape(3, 3).copy()
                e_loc = Rm_.T @ (p1 - pm)
                errs.append((e_loc * 1e3).round(4).tolist())
                q = h.a_ik_local(np.array(d.ctrl[arm.aA], float), e_loc, Rm_.T @ R1)
                h.move_A(q, 0.3)
                h.step(arm.secs(0.5))
            return {"target_offset_mm": (off * 1e3).round(3).tolist(), "cl_err_local_mm": errs}

        def r2():
            TA.K_P = np.array([TR.DEFAULTS["kp"], HO.K_P_GIVER, HO.K_P_GIVER])
            g0 = float(d.ctrl[arm.gA])
            n = arm.secs(abs(bm.DRIVE_RANGE[1] - g0) / H.CLOSE_RATE)
            for i in range(1, n + 1):
                d.ctrl[arm.gA] = g0 + (bm.DRIVE_RANGE[1] - g0) * i / n
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        def r4():
            r = h.release(arm.gB, h.qgB)
            h.step(arm.secs(0.3))
            arm.integ = True
            TA.K_P = TR.DEFAULTS["kp"]
            return r

        def r5():
            p0 = arm.p_d.copy()
            pre = p0 + APPROACH * np.array([1.0, 0, 0])
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (pre - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        run_phase(f"T1_{k}", t1)
        run_phase(f"R1_{k}", r1)
        run_phase(f"R2_{k}", r2)
        run_phase(f"R3_{k}", lambda: (h.step(arm.secs(0.5)), {})[1])
        pg, Rg = np.array(c["p_grasp"]), np.array(c["R_grasp"])
        if FUSE:
            cin["A"] = Rg.T @ (C - pg)                   # placeholder; replaced by the fused estimate below
        out["fuse"] = fuse("B", "A", float((Rg.T @ (C - pg))[1]))
        run_phase(f"R4_{k}", r4)
        run_phase(f"R5_{k}", r5)
        run_phase(f"R6_{k}", lambda: (h.step(arm.secs(1.0)), {})[1])
        return out, None

    # ---- holder re-centre (after step 2 dev: world drift) ----------------------------------------------------------
    def recentre(k, holder, nom, skip_x=False):
        """Before handoff k, the arm holding the cube (alone; the other arm has retreated) moves its gripper to its
        nominal grasp pose, closed loop on its own encoders, so that its cube estimate (own FK + own nominal grasp
        geometry) is at C. Receivers aim at the giver's estimate, so without this each handoff's grip error is added
        to the next target and the cube's world offset accumulates (tour_dev3: 3.3-3.6 mm by the end). Robot state
        only. With FUSE the target uses the holder's in-grip estimate; skip_x leaves out world x (A before B
        receives: B approaches along x; tour_dev5 29889 straddle arm-arm contact after A moved 0.8 mm toward B)."""
        def z():
            errs = []
            if holder == "A":
                pn, Rn = nom
                for _ in range(HO.CL_ITERS + 1):
                    pm, Rm_ = d.xpos[arm.baseA].copy(), d.xmat[arm.baseA].reshape(3, 3).copy()
                    ew = (C - Rn @ cin["A"] if FUSE else pn) - pm
                    if skip_x:
                        ew[0] = 0.0
                    e = Rm_.T @ ew
                    errs.append((e * 1e3).round(3).tolist())
                    if np.linalg.norm(e) > RECENTRE_MAX:
                        return {"err_mm": errs, "skipped": "error above RECENTRE_MAX"}
                    q = h.a_ik_local(np.array(d.ctrl[arm.aA], float), e, Rm_.T @ Rn)
                    h.move_A(q, 0.5)
                    h.step(arm.secs(0.3))
            else:
                for _ in range(3):
                    e = C - cube_from_B()
                    errs.append((e * 1e3).round(3).tolist())
                    if np.linalg.norm(e) > RECENTRE_MAX:
                        return {"err_mm": errs, "skipped": "error above RECENTRE_MAX"}
                    p0 = arm.p_d.copy()
                    n = arm.secs(0.5)
                    for i in range(1, n + 1):
                        arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * e
                        h.step(1)
                    h.step(arm.secs(0.3))
            return {"err_mm": errs, "skip_x": skip_x}

        run_phase(f"Z_{k}", z)

    # ---- a turn by B while A holds (D22 FIXED-coax tour; +x faces: B's handoff pose, G2's U turn pose) ---------
    if any(o["op"] == "turn" and o["side"] != "+x" for o in ops):
        q_sim = np.array(arm.q0B, float)
        q_plan = SIM_QB_PRE
        # same IK branch as the plan (the other elbow branch differs by ~0.4 rad in joints 1, 3); the straddle hold's
        # pre-grasp is 11 mm deeper than the plan's one-layer start (0.044 rad), which the first path segment covers
        assert np.max(np.abs(q_sim - q_plan)) < 0.1, ("B's start posture is not in the plan's IK branch", q_sim, q_plan)
        rec["B_start_posture_minus_plan_rad"] = (q_sim - q_plan).round(4).tolist()
    d2 = HO.mujoco.MjData(arm.m)

    def b_fk(q):                                     # robot kinematics of B at joints q (the sim's model, a copy)
        d2.qpos[:] = d.qpos
        for i_, a_ in enumerate(arm.qB):
            d2.qpos[a_] = q[i_]
        HO.mujoco.mj_kinematics(arm.m, d2)
        return d2.xpos[arm.bodyB].copy(), d2.xmat[arm.bodyB].reshape(3, 3)[:, 2].copy()

    def b_follow(path):
        """B along joint waypoints: per step, impedance target = FK of the interpolated joints, posture reference =
        the joints, J7 = their roll (cosine profile per segment, B_RATE on the largest joint)."""
        for qa, qb in zip(path[:-1], path[1:]):
            n = arm.secs(max(0.3, float(np.max(np.abs(qb - qa))) / B_RATE))
            for i in range(1, n + 1):
                q = qa + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (qb - qa)
                arm.p_d, arm.a_d = b_fk(q)
                arm.q0B[:6] = q[:6]
                arm.set_roll(float(q[6]))
                h.step(1)

    def b_line(p1, T):
        p0 = arm.p_d.copy()
        n = arm.secs(T)
        for i in range(1, n + 1):
            arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (p1 - p0)
            h.step(1)

    def tt_move(face, fault):
        """G2's move, stepped through the handoff wrapper (support, trace, monitor, R2); TF4 = G2's OPEN_MIDTURN."""
        if fault == "TF4":
            TA.OPEN_MIDTURN = True
        try:
            return arm.move(TA.parse(face)[0])
        finally:
            if fault == "TF4":
                TA.OPEN_MIDTURN = False

    def turn(tag, op, nomA, fault=None):
        face = op["move"]
        if op["side"] != "+x":
            return turn_y(tag, op, nomA, fault)
        # one-layer (C1) depth whatever the handoff hold: a straddle-depth grip spans two layers and cannot turn one.
        # TF3: the G2 two_layer depth on purpose
        depth = TF3_INSERTION if fault == "TF3" else HO.HOLDS["c1"]
        tgt = pBn + (HO.HOLDS[hold] - depth) * np.array([1.0, 0, 0]) + (cube_from_A(nomA) - C)
        pre = tgt + APPROACH * np.array([1.0, 0, 0])
        out = {"face": face, "B_target_offset_mm": ((tgt - pBn) * 1e3).round(3).tolist()}

        def tp():
            p0 = arm.p_d.copy()
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (pre - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {"pads": set_B_pads("y")}

        def ta():
            p0 = arm.p_d.copy()
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (tgt - p0)
                h.step(1)
            h.step(arm.secs(1.0))
            return {}

        def tt():
            arm.step = h.step                        # G2's move, stepped through the handoff wrapper (support, trace,
            try:                                     # monitor); h keeps the original arm.step
                out["move"] = tt_move(face, fault)
            finally:
                del arm.step
            return {}

        def tr_():
            p0 = arm.p_d.copy()
            n = arm.secs(1.0)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (pre - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        run_phase(f"TP_{tag}", tp)
        run_phase(f"TA_{tag}", ta)
        run_phase(f"TURN_{tag}", tt)
        run_phase(f"TR_{tag}", tr_)
        return out

    def turn_y(tag, op, nomA, fault=None):
        face = op["move"]
        ch = op["plan"]["chosen"]
        path = [np.array(q) for q in ch["waypoints"]]
        pg, Rg = np.array(ch["p_grasp"]), np.array(ch["R_grasp"])
        off = cube_from_A(nomA) - C
        tgt = pg + off
        if fault == "TF3":                           # deeper along B's approach axis (the plan's grasp is one-layer)
            tgt = tgt + (TF3_INSERTION - HO.HOLDS["c1"]) * Rg[:, 2]
        app = tgt - APPROACH * Rg[:, 2]
        out = {"face": face, "side": op["side"], "B_target_offset_mm": (off * 1e3).round(3).tolist()}
        saved = {"q0B": np.array(arm.q0B, float).copy(), "a_d": np.array(arm.a_d, float).copy(), "roll0": arm.roll0}

        def tp():                                    # to the path start (B's +x pre-grasp, plan posture), then along it
            out["pads"] = set_B_pads("y")            # no-op (no step) when B's pads are on y, as in every D22-tour turn
            b_follow([np.array([d.qpos[a_] for a_ in arm.qB]), path[0]])
            b_follow(path)
            h.step(arm.secs(0.5))
            arm.Ip[:] = 0.0
            arm.Ir[:] = 0.0
            return {"end_err_mm": ((d.xpos[arm.bodyB] - arm.p_d) * 1e3).round(3).tolist()}

        def ta():                                    # to the approach pose at the estimated cube, then in to the grasp
            b_line(app, 0.5)
            b_line(tgt, 1.0)
            h.step(arm.secs(1.0))
            return {}

        def tt():
            arm.roll0 = arm.roll_cmd()               # G2's move rolls J7 back to roll0: here, to its value now
            arm.step = h.step
            try:
                out["move"] = tt_move(face, fault)
            finally:
                del arm.step
                arm.roll0 = saved["roll0"]
            return {}

        def tr_():                                   # back out to the approach pose, then the path reversed
            b_line(app, 1.0)
            b_line(pg - APPROACH * Rg[:, 2], 0.5)
            b_follow([np.array([d.qpos[a_] for a_ in arm.qB])] + path[::-1])
            arm.q0B[:] = saved["q0B"]
            arm.a_d = saved["a_d"]
            h.step(arm.secs(0.5))
            return {"end_err_mm": ((d.xpos[arm.bodyB] - arm.p_d) * 1e3).round(3).tolist()}

        run_phase(f"TP_{tag}", tp)
        run_phase(f"TA_{tag}", ta)
        run_phase(f"TURN_{tag}", tt)
        run_phase(f"TR_{tag}", tr_)
        return out

    expect = {"state": obs0.state if obs0.valid else None}

    def turn_audit(prev, out):
        """G2's per-move checks (two_arm.run) and the independent oracle; audit only."""
        pm = out["move"]
        obs = pm.pop("obs")
        mv = TA.parse(out["face"])[0]
        observed = None
        if prev.valid and obs.valid:
            try:
                observed = TA.infer_move(prev.cube, obs.cube)
            except TA.InconsistentTransition as e:
                pm["inference_error"] = str(e)
        if expect["state"] is not None:
            expect["state"] = expect["state"].apply(mv)
        T_ = TA.T
        pm["observed_move"] = str(observed) if observed else None
        pm["observed_state"] = cubie_state(obs.state if obs.valid else None)   # P-185: the same reading, as lists
        pm["ok_oracle"] = bool(obs.valid and observed == mv and obs.state == expect["state"])
        pm["ok_turn_error"] = abs(pm["turn_error_deg"]) <= T_["turn_error_deg"]
        pm["ok_drift"] = pm["nontarget_drift_deg"] <= T_["nontarget_drift_deg"]
        pm["ok_penetration_cubie"] = pm["pen_cubie_mm"] <= T_["penetration_mm"]
        pm["ok_no_nonpad_cube_contact"] = pm["robot_cube_nonpad_max"] == 0
        pm["ok_no_arm_arm"] = pm["arm_arm_max"] == 0
        pm["ok_no_table"] = pm["robot_table_max"] == 0
        pm["ok_no_stand_block"] = (pm["robot_stand_max"] == 0 and pm["robot_block_max"] == 0
                                   and pm["cube_stand_max"] == 0)
        pm["ok_drive"] = pm["drive_impulse_Nms"] > 0.0 or pm["jam_stop"] is not None
        pm["ok_rollback"] = pm["rollback_rot_deg"] <= T_["nontarget_drift_deg"] and pm["rollback_state_unchanged"]
        pm["ok_core_rot"] = pm["core_rot_deg"] <= TA.CORE_ROT_MOVE_DEG
        pm["ok_all"] = all(v for k_, v in pm.items() if k_.startswith("ok_"))
        return pm

    def do_turn(tag, op, nomA, fault=None):
        recentre(tag, "A", nomA, skip_x=FUSE)
        mark_stage(f"z{tag}", "A", nomA)
        prev = ro.observe(d)                         # audit
        ctl.update({"r2": None, "r2_n": 0, "r2_frozen": None, "r2_ap_max": None})
        out = turn(tag, op, nomA, fault)
        out["fault"] = fault
        out["R2"] = {"fired": ctl["r2"], "roll_apB_max_mm": ctl["r2_ap_max"]}
        ctl["r2_frozen"] = None
        turn_audit(prev, out)
        mark_stage(f"turn{tag[1:]}", "A", nomA)
        return out

    # ---- the carry (tour step 5; any compiled carry) -----------------------------------------------------------
    def carry(op, unpark):
        """Returns (log, stop): stop None = carry done; START_STOP = P2 refused the path before any motion (B not
        parked); CARRY_STOP = the P4 carry-loss rule fired (A stops where it is, no unpark)."""
        g = align_start(np.array(d.ctrl[arm.aA], float), op["plan"]["chosen"]["waypoints"])   # P2
        log = {"start_guard": {key: g[key] for key in ("shift_rad", "shifted", "start_dev_rad", "joint", "ok")},
               "phases": []}
        if not g["ok"]:
            return log, START_STOP

        def park():
            p0 = arm.p_d.copy()
            up = p0 + np.array([0, 0, 0.10])
            n = arm.secs(1.5)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (up - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        def move_A_watched(q1, T):
            """h.move_A (same commands, step for step) that stops commanding when the carry rule has fired: A's
            command then stays where it is. Returns True if it stopped."""
            q0 = np.array(d.ctrl[arm.aA], float)
            n = h.secs(T)
            for i in range(1, n + 1):
                if ctl["carry"]["fired"] is not None:
                    return True
                s_ = 0.5 - 0.5 * np.cos(np.pi * i / n)
                d.ctrl[arm.aA] = q0 + s_ * (q1 - q0)
                h.step(1)
            return ctl["carry"]["fired"] is not None

        def turn():
            wps = [np.array(w) for w in g["waypoints"]]
            ctl["carry"] = carry_rule_state()        # P4: armed for this phase's monitor samples
            q, stopped, slowed = np.array(d.ctrl[arm.aA], float), False, []
            for i, w in enumerate(wps[1:]):
                T = carry_segment_T(q, w, first=i == 0, n_wp=len(wps))      # P2 speed cap (CARRY_T / 36 if under it)
                if T != CARRY_T / (len(wps) - 1):
                    slowed.append([i + 1, T])
                stopped = move_A_watched(w, T)
                if stopped:
                    break
                q = w
            if not stopped:
                h.step(arm.secs(1.0))
            st, ctl["carry"] = ctl["carry"], None
            log["fired"] = st["fired"]
            return {"carry_rule": carry_rule_log(st), "slowed_segments": slowed}

        def back():                                  # B down to its pre-grasp again (the reverse of park)
            p0 = arm.p_d.copy()
            dn = p0 - np.array([0, 0, 0.10])
            n = arm.secs(1.5)
            for i in range(1, n + 1):
                arm.p_d = p0 + (0.5 - 0.5 * np.cos(np.pi * i / n)) * (dn - p0)
                h.step(1)
            h.step(arm.secs(0.3))
            return {}

        log["phases"].append(run_phase("C1_park", park))
        log["phases"].append(run_phase("C2_carry", turn))
        if log["fired"] is not None:
            return log, CARRY_STOP
        if unpark:
            log["phases"].append(run_phase("C3_unpark", back))
        return log, None

    def mark_stage(k, holder, nom):
        pn, Rn = nom
        body = arm.baseA if holder == "A" else arm.bodyB
        p, R = d.xpos[body], d.xmat[body].reshape(3, 3)
        core = d.xpos[arm.core]                      # audit
        nom_in = Rn.T @ (C - pn)
        est = cube_from_A(nom) if holder == "A" else cube_from_B()
        stages.append({"k": k, "holder": holder, "t": float(d.time),
                       "estimate_minus_core_mm": ((est - core) * 1e3).round(3).tolist(),
                       "core_in_holder_minus_nominal_mm": ((R.T @ (core - p) - nom_in) * 1e3).round(3).tolist(),
                       "core_world_minus_C_mm": ((core - C) * 1e3).round(3).tolist(),
                       "residual_max_deg": float(np.max(np.abs(TA.lattice_residual_deg(ro.poses(d)[1]))))})

    RBn = arm.RB
    completed, k = 0, 0
    rec["safe_stop"] = None
    rec["missed_detections"] = []
    logs, carry_logs = {}, {}
    rec["carry_logs"] = carry_logs                   # P2 start guard and P4 rule per carry op (index as a string)
    try:
        run_phase("H0", lambda: (h.step(arm.secs(0.5)), h.mon.take_tare("H0"), {})[2])
        pS, RS = nominal_A(ops[0]["nomA"])
        if FUSE:                                     # prior: the cube at its nominal centre C, in A's measured frame
            RA0 = d.xmat[arm.baseA].reshape(3, 3)
            cin["A"] = RA0.T @ (C - d.xpos[arm.baseA])
            rec["cinA_t0_minus_plan_nominal_mm"] = ((cin["A"] - RS.T @ (C - pS)) * 1e3).round(3).tolist()
        mark_stage(0, "A", nominal_A(ops[0]["nomA"]))
        turns = {}
        nomA = nominal_A(ops[0]["nomA"])
        n_ops_done, stopped_early = 0, False
        for i_op, op in enumerate(ops):
            if rec["safe_stop"]:
                break
            if op["op"] == "turn":
                tag = f"t{k}"
                while tag in turns:                  # several turns after the same handoff
                    tag += "+"
                turns[tag] = do_turn(tag, op, nomA, FAULT if i_op == FAULT_OP else None)
                pm = turns[tag]["move"]
                robot = [r for r, v in (("jam_stop", pm["jam_stop"]), ("R2", turns[tag]["R2"]["fired"])) if v]
                if robot:                            # R1: robot signals decide; B has retreated (TR phase), A holds
                    rec["safe_stop"] = {"k": k, "op": i_op, "reason": "+".join(robot), "t": float(d.time),
                                        "state": "UNKNOWN"}
                    break
                if not pm["ok_oracle"] or not pm["ok_all"]:   # audit only: what the controller did not see
                    rec["missed_detections"].append({"k": k, "op": i_op, "turn": tag, "ok_oracle": pm["ok_oracle"],
                                                     "failed": [x for x, v in pm.items()
                                                                if x.startswith("ok_") and not v]})
                n_ops_done += 1
                continue
            if op["op"] == "carry":
                nxt = ops[i_op + 1]["op"] if i_op + 1 < len(ops) else None
                clog, stop = carry(op, unpark=nxt not in ("b_receive", None))
                carry_logs[str(i_op)] = clog
                if stop:                             # P2 (before any motion) or P4 (robot signals only)
                    rec["safe_stop"] = {"k": k, "op": i_op, "reason": stop, "t": float(d.time),
                                        "state": "KNOWN" if stop in KNOWN_STOPS else "UNKNOWN"}
                    break
                failed = carry_audit([phases[x] for x in clog["phases"]], TA.T["penetration_mm"])   # audit only
                if failed:                           # what the controller did not see (as a turn's audit)
                    rec["missed_detections"].append({"k": k, "op": i_op, "carry": clog["phases"][1],
                                                     "failed": failed})
                nomA = nominal_A(op["nomA"])
                mark_stage("carry", "A", nomA)
                n_ops_done += 1
                continue
            k += 1
            if k > stop_after:
                stopped_early = True
                break
            item = "B" if op["op"] == "b_receive" else "A"
            if RECENTRE:
                recentre(k, "A" if item == "B" else "B", nomA, skip_x=FUSE and item == "B")
                mark_stage(f"z{k}", "A" if item == "B" else "B", nomA if item == "B" else (pBn, RBn))
            if item == "B":
                out, stop = b_receive(k, nomA, op["pad_axis"], FAULT if i_op == FAULT_OP else None)
                logs[k] = out
                if stop:
                    rec["safe_stop"] = {"k": k, "op": i_op, "reason": stop, "t": float(d.time),
                                        "state": "KNOWN" if stop in KNOWN_STOPS else "UNKNOWN"}
                    break
                mark_stage(k, "B", (pBn, RBn))
            else:
                logs[k], stop = a_receive(k, op["plan"])
                if stop:                             # P2: transit refused before any motion; B holds, state KNOWN
                    rec["safe_stop"] = {"k": k, "op": i_op, "reason": stop, "t": float(d.time),
                                        "state": "KNOWN" if stop in KNOWN_STOPS else "UNKNOWN"}
                    break
                nomA = nominal_A(op["nomA"])
                mark_stage(k, "A", nomA)
            completed = k
            n_ops_done += 1
        rec["ops_completed"] = n_ops_done
        if n_ops_done == len(ops) and not stopped_early:
            run_phase("HOLD_end", lambda: (h.step(arm.secs(HO.HOLD_S)), {})[1])
            mark_stage("hold", "A", nomA)
    finally:
        TA.K_P = TR.DEFAULTS["kp"]
        TA.OPEN_MIDTURN = False
        h.step = step_raw
    if rec["safe_stop"]:                             # SAFE_STOP: no further commands; settle 1 s for the audit
        run_phase("SAFE_STOP", lambda: (h.step(arm.secs(1.0)), {})[1])
    obs1 = ro.observe(d)
    rec.update({"retries": ctl["retries"], "A7d_log": ctl["a7d_log"],
                # audit: the expected state at the stop (turns applied so far) vs the observed one
                "state_label": None if not rec["safe_stop"] else rec["safe_stop"]["state"]})
    rec.update({
        "handoffs_completed": completed, "handoff_logs": logs, "stages": stages, "phases": phases,
        "phase_end_core_pose": phase_end_core_pose(poses, pose_t),   # P-185 audit (D8), from the readings above
        "turn_places": turn_places,                   # P-277 audit: cube and arm B's axis in arm A's hand during every turn
        "turn_logs": {str(k): v for k, v in turns.items()},
        "state_matches_expected": bool(obs1.valid and expect["state"] is not None and obs1.state == expect["state"]),
        "online_decisions": h.mon.online, "first_unsupported_t": h.first_unsupported_t,
        "unsupported_steps_total": int(sum(h.unsupported_steps.values())),
        "state_valid_after": bool(obs1.valid), "state_unchanged": bool(obs0.valid and obs1.valid and
                                                                     obs0.state == obs1.state),
        "magnets": arm.magnet_stats(), "audit_violations": list(getattr(arm.sim, "violations", []) or []),
        "residual_end_max_deg": float(np.max(np.abs(TA.lattice_residual_deg(ro.poses(d)[1])))),
    })
    rec.update(audit_end_fields(arm, obs1))          # P-185, audit: d.time read beside the magnet counters, obs1
    rec["_trace"] = np.array(h.trace)
    rec["_signals"] = h.mon.export()
    return rec


# ---- E9 runner interface (P-185; experiments/E9_scored_g4/SEQ_TOUR_PATCH_PROPOSAL.md) --------------------------------
def reset_phase() -> None:
    """E9 runner: clears two_arm's first-control-step flag before each attempt (load-error rule, draft §7.3)."""
    TA.SIM_STARTED = False


def simulation_started() -> bool:
    """E9 runner: True once the first control step ran (set by two_arm's ctrl_step)."""
    return bool(TA.SIM_STARTED)


def split_arrays(rec: dict) -> dict:
    """Pops `_trace` / `_signals` from a run record: {"trace": {"tr", "phases"}, "signals": {...}}, the arrays main
    stores in trace_<tag>.npz and signals_<tag>.npz (absent entries are left out)."""
    tr, sig = rec.pop("_trace", None), rec.pop("_signals", None)
    arrays = {}
    if tr is not None:
        arrays["trace"] = {"tr": tr, "phases": np.array(HO.PHASES)}
    if sig is not None:
        arrays["signals"] = dict(sig)
    return arrays


def write_outputs(out: Path, tag: str, rec: dict, arrays: dict) -> None:
    """Command-line output (development runs): trace_<tag>.npz, signals_<tag>.npz, tour_<tag>.json."""
    for name in ("trace", "signals"):
        if name in arrays:
            np.savez_compressed(out / f"{name}_{tag}.npz", **arrays[name])
    (out / f"tour_{tag}.json").write_text(json.dumps(rec, indent=1, default=float), encoding="utf-8")


def scored_tour(seed: int, hold: str, plan_path: str, fault: str | None = None, fault_op: int | None = None,
                scored_seeds=None) -> tuple[dict, dict]:
    """E9 runner entry, called in the runner's spawned worker (one tour per process). Runs `run` with the module
    defaults (REZERO, RECENTRE, FUSE as main's defaults) and returns (record, arrays) without writing any file: the
    runner writes the record and the .npz files (temporary file, fsync, os.link) and ledgers them.
    `scored_seeds` (the manifest's scored seeds) widens the seed guard only inside a runner worker (RUNNER_ENV set);
    without it the guard is SEEDS_OK alone. `main` never sets it, so the command line keeps the development guard."""
    global FAULT, FAULT_OP, SCORED_SEEDS
    if scored_seeds is not None:
        if not os.environ.get(RUNNER_ENV):
            raise RuntimeError("scored seeds are accepted only in an E9 runner worker")
        SCORED_SEEDS = frozenset(int(s) for s in scored_seeds)
    else:
        SCORED_SEEDS = frozenset()
    if (fault is None) != (fault_op is None):
        raise ValueError("fault and fault_op go together")
    FAULT, FAULT_OP = fault, fault_op
    rec = run(seed, hold, plan_path)
    return rec, split_arrays(rec)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--hold", default="c1", choices=list(HO.HOLDS))
    ap.add_argument("--plan", required=True, help="compiled plan (compile.py)")
    ap.add_argument("--stop-after", type=int, default=10 ** 6, help="stop before handoff K+1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--no-rezero", action="store_true")
    ap.add_argument("--no-recentre", action="store_true")
    ap.add_argument("--no-fuse", action="store_true")
    ap.add_argument("--fault", default=None, choices=list(FAULTS), help="G4 step 4 injected fault (P-181)")
    ap.add_argument("--fault-op", type=int, default=None, help="index into the plan's ops for --fault")
    a = ap.parse_args()
    global REZERO, RECENTRE, FUSE, FAULT, FAULT_OP
    REZERO = not a.no_rezero
    RECENTRE = not a.no_recentre
    FUSE = not a.no_fuse
    FAULT, FAULT_OP = a.fault, a.fault_op
    if (FAULT is None) != (FAULT_OP is None):
        ap.error("--fault and --fault-op go together")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t = time.perf_counter()
    try:
        rec = run(a.seed, a.hold, a.plan, a.stop_after)
    except Exception as e:  # noqa: BLE001
        rec = {"seed": a.seed, "harness_error": f"{type(e).__name__}: {e}\n{traceback.format_exc()[-2500:]}"}
    finally:
        TR.MagnetSystem.uninstall()
    rec["wall_s"] = time.perf_counter() - t
    tag = f"{a.seed}" + (f"_{a.tag}" if a.tag else "")
    write_outputs(out, tag, rec, split_arrays(rec))
    keys = ("fault", "ops_completed", "handoffs_completed", "safe_stop", "retries", "missed_detections",
            "state_unchanged", "state_matches_expected", "unsupported_steps_total", "residual_end_max_deg",
            "harness_error")
    print("TOUR_DONE", json.dumps({k: rec.get(k) for k in keys}, default=float)[:2500])
    for s in rec.get("stages", []):
        print("  stage", s)


if __name__ == "__main__":
    main()
