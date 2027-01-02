"""G4 independent per-record criteria (experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md §5, §7.5, §8; DRAFT, NOT IN FORCE).

Written from the draft text, the decisions P-183 / P-184 (docs/DECISION_LOG.md) and the seq_tour RECORD FORMAT (as seen in
committed records), not from the executor's logic (§7.5). It imports nothing from the executor (seq_tour, handoff,
signals, two_arm, or anything importing them) and keeps its OWN copy of every limit of §5 and §8 as named constants
below (tests/test_g4_criteria.py checks each copy against the executor's value, or lists it as documented-only).

Every criterion is recomputed from raw record values. Stored `ok_*` flags are never read. Each function returns a list
of failure strings "[<criterion id>] <detail>"; an empty list is a pass. A required raw field that is missing is a
failure (it cannot be confirmed), never a silent pass.

Criterion ids:
  5.1 integrity      harness / numerical / edit-audit / model-audit / magnets / magnet-validity / t0-solved (flag and
                     t0_observed_state == solved) / pre-t0 (void, stand-drop shift, t0 offset, start contacts) /
                     ops-recorded
  5.2 per turn       oracle, turn-error, drift, penetration, causality, drive, rollback, contacts, core-slip,
                     core-rot, guard (jam_stop / R2 in a clean tour), state (the turn's observed_state equals solved
                     + the observed moves of all turns so far, recomputed with cube_logic)
  5.3 per handoff    support, contacts, penetration, retries (D4 (a): a successful retry is allowed and reported),
                     A7d-drop (clean), handoff-pose (D8: core pose change relative to the receiver <= 1 mm / 2 deg per
                     handoff, computed by handoff_pose_changes() from the record field phase_end_core_pose; judged
                     in clean tours and in every completed handoff of a TF1 tour, P-186 (4), the faulted handoff
                     included on its successful retry (window from the last close attempt), P-187 N-R3-1 b; and in
                     the completed handoffs before the fault op of a TF2-TF5 tour, P-188 D-2 a; JUDGE_HANDOFF_POSE)
  5.3 pre-fault      TF2-TF5 (P-188 D-2 a, FAULT_PREFAULT_HANDOFFS_JUDGED): the operations whose op index is below
                     the fault op (handoffs, reorients, carries, and the turn phases) are judged under §5.3 as in a
                     clean tour: support, contacts and penetration in every phase recorded before the fault op's first
                     phase; retries (D4 (a)) and A7d-drop at the handoffs before the fault op; handoff-pose. The faulted
                     op stays with S1-S6; later ops are not judged under §5.3 (prefault_handoff_failures())
  5.3 carries        reported only (P-187 N-R3-2 A; D32): per carry the D31 displacement in A's frame, the end vector,
                     the rotation from phase_end_core_pose and the holding-segment totals; pre-registered RCA trigger:
                     a post-carry static drift (end of the carry to B's first fingertip contact) > 0.10 mm requires a
                     trace RCA reported with the result (carry_report(); never part of pass/fail)
  5.4 tour (clean)   ops-completed, safe-stop, missed-detections, sequence (draw recomputed with cube_logic), final-state
                     (expected state recomputed from the move string with cube_logic; final_observed_state == solved +
                     drawn sequence), residual-end
  5.5 fault tours    fault-definition, S1-S6 (analyze_faults.py's signals; its two ok_*-based checks are replaced by raw
                     recomputation), penetration, TF5-latency (P-185 (2), P-187 #10 a: the decision of whichever TF5
                     rule stopped the tour, A7d or "A2/I1 failed (A separated)", no later than last contact + 0.2 s,
                     or, P-295, the cube still touches a fingertip at the end of the recording,
                     recomputed here from the trace with this module's own constants; no trace -> failure); the
                     turns before the fault are judged under §5.2 (P-187 #9 a, FAULT_PREFAULT_TURNS_JUDGED); in
                     TF2-TF5 the operations before the fault under §5.3 (P-188 D-2 a, "5.3 pre-fault" above)
  8   thresholds     the recorded online settings and every recorded online decision agree with the registered
                     thresholds of §8 (none retuned). §5.1 (R3-67, review 1 NB2 item 1): an absent `online_decisions`,
                     or no A7d entry (A7d_log, handoff_logs[*].A7d) in a record with a completed handoff, is
                     NOT_CHECKABLE here and in the clean-tour 5.3 A7d-drop check (both fail; never a silent pass).
                     D42 records (d42_record; P-195): the P2 start guard and P4 carry-loss settings are recorded, every
                     executed carry / A receive has its guard (and carry-rule) entry, each decision agrees with its
                     values, and a D42 stop has its registered label (missing fails); records without D42 fields (the
                     D10 pilot and earlier) are judged as before
  5.6 verdict        aggregate(): INVALID / INCOMPLETE / PASS / NOT PASSED, Clopper-Pearson bound for G4-1, maxima;
                     a failing judged scored record while trials still lack a record (review 1 NR1) is reported as
                     failed_while_incomplete; its status follows FAILED_WHILE_INCOMPLETE_RULE (None: undecided, the
                     status stays INCOMPLETE and the situation is listed as unresolved);
                     block-kind (a registered block whose record carries another fault: INVALID, pre-review B2);
                     stored-pass (a record carrying a `pass` key is INVALID, P-187 #7 a, STORED_PASS_RULE); failure
                     reasons, report only (P-187 #8 a: the first failing criterion id, in section order 5.1 -> 5.2 ->
                     5.3 -> 5.4 -> 5.5 -> 8, mapped by FAILURE_REASON_TABLE, FRP Q2)

Values the draft leaves TBD or to a decision not yet taken are explicit constants set to None (TBD) and are reported by
aggregate() as unresolved; they are never guessed.

Record fields added by P-185 (1) (seq_tour branch p185-seqtour; FACT: absent from records written before it):
`sim_time_s` (§5.1 magnets: steps == round(sim_time / dt)), `model_audit` (§5.1), `t0_solved` and `t0_observed_state`
(§5.1), `numerical_failures` (§5.1), per turn `move.observed_state` (§5.2), `final_observed_state` (§5.4). Cube states
are {cp, co, ep, eo} int lists (cube_logic.CubieCube rebuilt here), None when the oracle reading was invalid. A field
that is absent, or a state that is None, cannot be confirmed (NOT_CHECKABLE) and is a failure, never a silent pass.
TF5 records also need their trace array (passed beside the record, not read from disk here): without it TF5's judged
latency is NOT_CHECKABLE, which is a failure. Clean and TF1 records use their trace (with its phase-name list) for the
reported carry values only; without it the carry values are NOT_COMPUTABLE (reported; the verdict is unchanged).
`phase_end_core_pose` (P-185, seq_tour `ecdc647`, audit only): {phase name: {"t", "A": {"p_mm", "R"}, "B": {...}}}, the
core pose in each gripper-base frame at the end of every phase. The D8 per-handoff pose change is computed from it
alone (no trace needed), with this module's own geometry; it does not import E9_scored_g4/handoff_pose.py (which
computes the same quantity from the trace's phase runs; tests/test_g4_handoff_pose.py checks that the two agree).
"""
from __future__ import annotations

import ast
import math
import re
import sys
import types
from pathlib import Path

from rubiknetic.cube_logic import SOLVED, CubieCube, parse, random_scramble, to_string

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ANALYZE_FAULTS_PATH = REPO / "experiments" / "D28_g4_planner" / "analyze_faults.py"
EXECUTOR_MODULES = ("seq_tour", "handoff", "signals", "two_arm")

# =====================================================================================================================
# Own copy of every limit (draft §5, §8; decisions P-183, P-184). Source given per constant.
# =====================================================================================================================
# ---- §5.1 integrity (as G2 §4.1) -------------------------------------------------------------------------------------
SIM_DT_S = 0.0005                      # magnets.steps == round(sim_time / 0.0005)
MAGNET_TILT_MAX_DEG = 5.0              # largest near-pair tilt <= 5 deg
STAND_DROP_SHIFT_MAX_MM = 1.0          # G2's stand-drop shift <= 1 mm
T0_OFFSET_MAX_MM = 3.0                 # t0 offset <= 3 mm
PEN_CUBIE_MAX_MM = 0.5                 # cubie-cubie penetration <= 0.5 mm (§5.2, §5.3, §5.5)
CONTACT_KEYS = ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")
START_CONTACT_KEYS = CONTACT_KEYS[:-1]  # at the start the cube sits on the stand: cube_stand not judged (as G2)
MODEL_AUDIT_KEYS = ("actuators_on_cube", "equalities_on_cube", "tendons_on_cube", "gravcomp_on_cube")
VOID_START_FAILS = True                # P-183 D5 (a): a failed pre-t0 check fails the trial (as G2)

# ---- §5.2 every turn (G2 §4.1 per-move table) -------------------------------------------------------------------------
TURN_ERROR_MAX_DEG = 2.0
NONTARGET_DRIFT_MAX_DEG = 1.0
ROLLBACK_ROT_MAX_DEG = 1.0
CORE_SLIP_MOVE_MAX_MM = 1.0            # G2; recorded by seq_tour but not in its ok_all (draft §11 item 3)
CORE_ROT_MOVE_MAX_DEG = 2.0            # CORE_ROT_MOVE_DEG; unchanged by P-183 D1
TURN_CONTACT_KEYS = tuple(k + "_max" for k in CONTACT_KEYS)

# ---- §5.3 every handoff and reorient ---------------------------------------------------------------------------------
RETRY_MAX_HANDOFF = 1
RETRY_MAX_TOUR = 3
CLEAN_RETRY_ALLOWED = True             # P-183 D4 (a): a successful A2/I1 retry is allowed in a clean tour, reported
HANDOFF_POSE_MAX_MM = 1.0              # HD §6.4 signal 1, pose change relative to the receiver per handoff
HANDOFF_POSE_MAX_DEG = 2.0
POSE_FIELD = "phase_end_core_pose"     # P-185 audit record field read by handoff_pose_changes() (D8)
POSE_ORTHO_TOL = 1e-6                  # a stored rotation must satisfy max|R R^T - I| <= this and det R > 0 (validity
                                       # of the reading, not a margin; same value as handoff_pose.py's check)

# ---- §5.4 tour level ------------------------------------------------------------------------------------------------
RESIDUAL_END_MAX_DEG = 4.0
MOVES_PER_TOUR = 6

# ---- §3.3 / §3.4 sequence draws (P-183 D3) ---------------------------------------------------------------------------
SCORED_SEED_RANGE = (33000, 33999)
DRAW_OFFSET = 500000                   # random_scramble(6, s_i + 500000)
DRAW_REPLACEMENT_STEP = 1000           # replacement draws s_i + 500000 + 1000 r
HOLDS = ("c1", "straddle")

# ---- §5.6 / §6 verdict ----------------------------------------------------------------------------------------------
N_CLEAN = 20                           # P-183 D2
SCORED_HOLDS = ("c1",)                 # P-NEW-B (round-3 variant B): one-layer receives only; amends P-183 D9
N_CLEAN_PER_HOLD = 20                  # P-183 D2 as amended by P-NEW-B: N_CLEAN / len(SCORED_HOLDS)
CP_CONFIDENCE = 0.95                   # one-sided Clopper-Pearson upper bound (G2's form)
MAX_STARTS = 6                         # §7.3: at most 5 resumes (6 starts)
EXCLUSION_STOP_FRACTION = 0.05         # P-183 D6: stop before freeze above 5 % excluded + compile failures
N_FAULT_MIN = 2                        # §4 sizing rule floor (n_TFk >= 2)

# ---- §8 monitor thresholds in force -----------------------------------------------------------------------------------
SIGNALS_ACTIVE = "dev3"
A2_BAND_APB_MM = (54.68, 56.18)
A2_BAND_APA_MM = (55.01, 56.51)
I1_WITNESS_N = 0.3
JAM_FT_STOP_NM = 1.0                   # |tau_z| > 1.0 N m on 2 consecutive 200 Hz samples
JAM_FT_N = 2
JAM_STALL_LAG_DEG = 2.0                # J7 lag > 2 deg for 0.02 s
JAM_STALL_HOLD_S = 0.02
R2_AP_MM = 58.5                        # apB > 58.5 mm on 2 consecutive samples while the roll is commanded
R2_N = 2
A7D_WIN_S = 0.15                       # B's mean tared vertical load over 0.15 s after A's pad separation
A7D_MIN_N = 0.11                       # < 0.11 N -> drop
A7D_SEP_MM = 57.0                      # A's pad separation aperture
A7D_SEP_VERT_MM = 58.5                 # ... when A's pad axis is vertical
A7D_SLOPE_N_S = 2.5                    # P-198 C2c: rising window (least-squares slope above this) -> re-check
A7D_HORIZON_S = 0.6                    # P-198 C2c: still unresolved this long after t_sep -> drop (fail-safe)
A7D_C2C = [A7D_SLOPE_N_S, A7D_HORIZON_S]   # seq_tour online_rules["A7d_c2c"]
# P-277 (way 4, D65): before a stop the robot asks B's own fingers. Every record must name the rule with exactly this value;
# the finished rounds below flew the rule of P-198 and must not name it.
A7D_FINGERS = True
A7D_FINGERS_BEFORE = ("D10", "PR2", "PR3")
# P-319 (D81): while B's fingers stand at a cube's width the robot may look until this long after t_sep. Every record names it
# with exactly this value; the finished rounds below flew with A7D_HORIZON_S alone and must not name it.
A7D_FINGER_HORIZON_S = 1.2
A7D_FINGER_HORIZON_BEFORE = (*A7D_FINGERS_BEFORE, "PR4", "D3F")
# P-277 (aiming, D62): every record names the fixed numbers its angles come from by exactly this SHA-256
# (experiments/D28_g4_planner/aim_numbers.json, registered beside it in aim_numbers.sha256, both frozen); the finished
# rounds above flew without angles.
AIM_NUMBERS_SHA256 = (REPO / "experiments/D28_g4_planner/aim_numbers.sha256").read_text().split()[0]
AIM_LIMIT_DEG = 1.0
ONLINE_RULES_KNOWN = ("A2/I1", "jam_stop", "R2", "A7d", "A7d_c2c", "A7d_fingers", "A7d_finger_horizon_s", "aim", "retry_max_tour",
                      "carry_loss", "start_guard_rad", "a_empty_mm")
TF5_MAX_LATENCY_S = 0.2                # HD's 0.2 s; judged from the last-contact time (P-185 (2); §5.5 TF5-latency)
TF5_CONTACT_N = 0.05                   # last contact: every fingertip force < 0.05 N ...
TF5_TRACE_STEP_MAX_S = 0.01            # P-295: a whole recording has a row every 0.005 s; at most one may be missing
TF5_CONTACT_GONE_S = 0.1               # ... for 0.1 s (P-185 (2); analyze_faults CONTACT_N, CONTACT_GONE_S)
TIME_EPS_S = 1e-9                      # float rounding tolerance of time comparisons (not a margin)
TRACE_T_COL = 0                        # trace row (D26 handoff.Handoff.step): t, phase, sup, f A1, A2, B1, B2, ...
TRACE_TIP_FORCE_COLS = (3, 4, 5, 6)    # the four fingertip forces
TF5_A7D_REASON = "A7d"                 # TF5 branch (i): safe_stop.reason starts with this (seq_tour "A7d: drop ...")
TF5_A_SEPARATED_REASON = ("A2/I1", "(A separated)")   # TF5 branch (ii), P-184 (2): reason starts with [0], contains [1]
# ---- D42 online stops and carry-loss rule (D40 carry RCA; P1/P2/P4 approved P-193, settings and labels P-195) ----------
# seq_tour's three new SAFE_STOP reasons and their state labels. In a clean tour every SAFE_STOP already fails (5.1
# ops-recorded, 5.4 safe-stop). None is an expected decision of a fault (analyze_faults EXPECTED): a carry or a transit
# is never a fault op (FAULT_OP_KIND), so the first two always fail 5.1 ops-recorded and S1 in a fault tour; "(A empty)"
# is its own rule in analyze_faults.stop_rules (not TF2's A2/I1 with A keeping the cube, not TF5 branch (ii)).
START_STOP_REASON = "carry/transit start discontinuity"    # P2 start guard, before any motion: KNOWN (P-195)
CARRY_STOP_REASON = "carry loss suspected"                 # P4 carry-loss rule: UNKNOWN
A_EMPTY_REASON = "A2/I1 failed (A empty)"                  # P4: A closed on nothing at the A2/I1 stop: UNKNOWN
D42_STOP_STATES = {START_STOP_REASON: "KNOWN", CARRY_STOP_REASON: "UNKNOWN", A_EMPTY_REASON: "UNKNOWN"}
CARRY_RULE = [2, 5.0, 10.0, 20]        # online_rules["carry_loss"]: A aperture out of its A2 band on 2 consecutive
                                       # samples, |B F/T - reference| > 5 N, B tracking error > 10 mm; reference = mean
                                       # of the carry's first 20 samples
CARRY_AP_N, CARRY_FT_N, CARRY_TRACK_MM, CARRY_FT_REF_N = CARRY_RULE
START_GUARD_RAD = 0.2                  # online_rules["start_guard_rad"]: P2 start guard (whole 2 pi turns shifted)
A_EMPTY_MM = 45.0                      # online_rules["a_empty_mm"]: A's aperture below it = A empty (A2/I1 stop)
D42_ONLINE_RULES = {"carry_loss": CARRY_RULE, "start_guard_rad": START_GUARD_RAD, "a_empty_mm": A_EMPTY_MM}
CARRY_RULE_WHY = ("A aperture out of band", "B F/T change", "B tracking error")

# ---- §5.3 carries: reported only, with a pre-registered RCA trigger (P-187 N-R3-2 A; D32 carry_slip.py definitions) ----
CARRY_RCA_TRIGGER_MM = 0.10            # post-carry static drift > 0.10 mm requires a trace RCA (D32 §3; never pass/fail)
CARRY_B_TOUCH_N = 0.5                  # B's first fingertip contact: |B1| or |B2| tip force > 0.5 N (carry_slip.py)
CARRY_PHASES = ("C1_park", "C2_carry", "C3_unpark")   # one carry: C1_park, then C2_carry / C3_unpark (seq_tour.carry)
TRACE_PHASE_COL = 1                    # trace row: index into the trace's phase-name list
TRACE_B_TIP_FORCE_COLS = (5, 6)        # B1, B2 fingertip forces
TRACE_CORE_IN_A_COLS = (7, 8, 9)       # core position in A's gripper-base frame, mm (D31 / D32 p_A(t))

# ---- §4 / §5.5 faults --------------------------------------------------------------------------------------------------
FAULT_OP_KIND = {"TF1": "b_receive", "TF2": "b_receive", "TF3": "turn", "TF4": "turn", "TF5": "b_receive"}
FAULT_BLOCK = {"TF1": "G4-2", "TF2": "G4-3", "TF3": "G4-4", "TF4": "G4-5", "TF5": "G4-6"}

# ---- TBD: left open by the draft or not yet decided (never guessed; aggregate() reports them as unresolved) ----------
N_FAULT_PER_TF = 2                     # §4 fault block sizes: n = 2 per fault, one per hold (P-187 #11 a)
JUDGE_HANDOFF_POSE = True              # D8, decided P-186 (4) (brief #4 a): judged in clean tours and in TF1's
                                       # non-faulted handoffs (handoffs_judged_for_pose; handoff_criteria is applied to
                                       # clean records and, via S6, to TF1 records). TF1's faulted handoff is judged
                                       # too, on its successful retry (P-187 N-R3-1 b). TF2-TF5: the completed handoffs
                                       # before the fault op (P-188 D-2 a, via prefault_handoff_failures)
TF5_EXPECTED_RESTATED = {              # §4.1 / §10 item 9, decided P-187 #10 a (P-184 (2), (3)): TF5 is stopped by
    "decision": "SAFE_STOP",           # (i) A7d (its 0.15 s window or its watch) or (ii), if (i) has not fired,
    "state": "UNKNOWN",                # "A2/I1 failed (A separated)"; both UNKNOWN, no retry. S1 accepts either
    "retries": 0,                      # (analyze_faults.py); tf5_latency() judges the 0.2 s against the decision of
    "rules": ("A7d", "A2/I1 failed (A separated)"),   # whichever rule stopped the tour
}
FAULT_PREFAULT_TURNS_JUDGED = True     # decided P-187 #9 a: §5.2 applies to the turns BEFORE the fault in every fault
                                       # tour; a failure there fails the fault trial (fault_criteria)
FAULT_PREFAULT_HANDOFFS_JUDGED = True  # decided P-188 D-2 a: §5.3 applies to the operations BEFORE the fault op in TF2-
                                       # TF5 tours (handoffs, reorients, carries; as P-187 #9 a for turns); a failure
                                       # there fails the fault trial (fault_criteria -> prefault_handoff_failures). TF1
                                       # is unchanged (§5.3 on the whole tour via S6)
STORED_PASS_RULE = "invalid_if_present"  # decided P-187 #7 a (§5.6 stored-pass clause removed; Rev3 R3-24): a record
                                       # carrying a `pass` key is INVALID (guard against a second verdict path; the
                                       # runner stores no pass). "compare" (#7 b) is the rejected option
STORED_PASS_RULES = ("invalid_if_present", "compare")
# Review 1 NR1, DECIDED by P-192 NR1 a ("not_passed"): the status of a run that has a manifest trial without a record
# AND at least one judged scored record that already fails (integrity intact) is NOT PASSED, with the missing records
# reported. The rejected option "incomplete" kept the status INCOMPLETE until every record exists or the start cap is
# reached; None (undecided) keeps it INCOMPLETE, never final, and aggregate() lists it as unresolved (the mechanism
# stays for tests). P-192 makes the NOT PASSED final only once the run has stopped: verdict.py holds "final" until the
# start cap is used or --run-stopped is given (rev3 candidate DISCREPANCIES D-4).
FAILED_WHILE_INCOMPLETE_RULE = "not_passed"  # P-192 NR1 a
FAILED_WHILE_INCOMPLETE_RULES = ("not_passed", "incomplete")
# §7.1 failure reason, decided P-187 #8 a (FRP Q2's fixed table; Rev3 R3-29). Report only, never part of pass/fail. The
# reason of a failing record is that of its FIRST failing criterion id in section order (FAILURE_REASON_SECTIONS;
# within a section, the order of the record's failure list), mapped by the first row below whose regex fully matches
# that id. "any penetration" / "any contacts" (FRP) are read as every non-5.1 id ending in "penetration" / "contacts",
# TF1's S6 re-statements ("5.5 S6 / 5.3 contacts") included; every other 5.5 id is OTHER (FRP "5.5 any"). Ids FRP does
# not name: 5.2 fields (a required turn field not recorded), 5.4 missed-detections and 5.6 parse -> OTHER.
FAILURE_REASON_TABLE = [
    [r"5\.1 numerical", "SIM_NUMERICAL_ERROR"],
    [r"5\.1 .*", "OTHER"],                         # harness, edit/model audit, magnets, t0, pre-t0 (incl. start
                                                   # contacts), ops-recorded
    [r"(5\.5 S6 / )?5\.[2-5] penetration", "CUBIE_PENETRATION"],
    [r"(5\.5 S6 / )?5\.[2-4] contacts", "ROBOT_COLLISION"],
    [r"5\.2 (oracle|drift)", "WRONG_LAYER_TURN"],
    [r"5\.2 state", "ILLEGAL_CUBE_STATE"],
    [r"5\.4 final-state", "ILLEGAL_CUBE_STATE"],
    [r"5\.2 (turn-error|rollback)", "INCOMPLETE_FACE_TURN"],
    [r"5\.4 residual-end", "INCOMPLETE_FACE_TURN"],
    [r"5\.2 (causality|drive)", "CONSTRAINT_IMPULSE"],
    [r"5\.2 core-(slip|rot)", "CONTACT_SLIP"],
    [r"5\.2 guard", "EXCESS_FORCE"],
    [r"5\.2 fields", "OTHER"],
    [r"5\.3 (support|retries|A7d-drop|handoff-pose)", "HANDOFF_FAILURE"],
    [r"5\.4 (ops-completed|safe-stop)", "HANDOFF_FAILURE"],
    [r"5\.4 (sequence|missed-detections)", "OTHER"],
    [r"5\.5 .*", "OTHER"],
    [r"8 .*", "OTHER"],
    [r"5\.6 .*", "OTHER"],
]
FAILURE_REASON_SECTIONS = ("5.1", "5.2", "5.3", "5.4", "5.5", "8")   # FRP Q2: "first failing criterion id in the order
                                                                      # 5.1 -> 5.2 -> 5.3 -> 5.4 -> 5.5 -> 8"
# Within a section (P-188 F-order a; Appendix A: "in the order the criteria appear in §5.x"): criterion ids in the order
# of the §5.x text, as tools/verify_g4.py CRITERIA_ORDER (G4_REASON_MAPPING_PROPOSAL B; before it, the record's
# failure-list order decided within a section). Ids of equal rank keep their list order; if any failing id is not in
# the list (another gate's id, e.g. G6's "5.4 scramble"), list order decides within every section, as before; TF1's "5.5 S6 / ..." re-statements rank as "5.5 S6".
CRITERION_ORDER = (
    "5.1 harness", "5.1 numerical", "5.1 edit-audit", "5.1 model-audit", "5.1 magnets", "5.1 magnet-validity",
    "5.1 t0-solved", "5.1 pre-t0", "5.1 start-contacts", "5.1 ops-recorded",
    "5.2 oracle", "5.2 state", "5.2 turn-error", "5.2 drift", "5.2 penetration", "5.2 causality", "5.2 drive",
    "5.2 rollback", "5.2 contacts", "5.2 core-slip", "5.2 core-rot", "5.2 guard", "5.2 fields",
    "5.3 support", "5.3 contacts", "5.3 penetration", "5.3 retries", "5.3 A7d-drop", "5.3 handoff-pose",
    "5.4 ops-completed", "5.4 safe-stop", "5.4 missed-detections", "5.4 sequence", "5.4 final-state",
    "5.4 residual-end",
    "5.5 fault-definition", "5.5 S1", "5.5 S2", "5.5 S3", "5.5 S4", "5.5 S5", "5.5 S6", "5.5 penetration",
    "5.5 TF5-latency",
    "8 thresholds",
    "5.6 parse",
)
_CRITERION_RANK = {c: i for i, c in enumerate(CRITERION_ORDER)}
# Reason of a clean tour that ended in an online SAFE_STOP (docs/G4_REASON_MAPPING_PROPOSAL.md, approved on condition by
# P-202 (2); Appendix A; report only, never part of pass/fail). Such a tour fails "5.1 ops-recorded" first, which maps
# to OTHER whatever caused the stop. For the REASON only, the failures that restate the stop are skipped and the first
# remaining failing criterion (same section order) is mapped by FAILURE_REASON_TABLE; if nothing else fails, the stop
# rule names the reason (STOP_REASON_TABLE, the rules of experiments/D49_g6_offline/g6_reasons.py M6a-M6f). The rule
# applies only when a plain "5.4 safe-stop" failure (clean tours) shows a recorded safe_stop.reason; fault tours (5.5,
# TF1's "5.5 S6 / 5.4 ..." re-statements) and the first failing criterion itself are unchanged. No criterion id and no
# taxonomy label is added; the sub-label is a finer report-only name (as G6's).
STOP_CONSEQUENCES = ("[5.1 ops-recorded] SAFE_STOP ", "[5.4 ops-completed]", "[5.4 safe-stop]", "[5.4 final-state]")
STOP_REASON_TABLE = [                  # first '+'-component of safe_stop.reason -> reason, sub-label
    [r"A7d: drop suspected", "HANDOFF_FAILURE", "a7d_drop"],
    [r"A2/I1 failed.*", "HANDOFF_FAILURE", "a2i1_failed"],
    [r"carry loss suspected", "HANDOFF_FAILURE", "carry_drop"],
    [r"carry/transit start discontinuity", "HANDOFF_FAILURE", "start_guard"],
    [r"jam_stop", "EXCESS_FORCE", "jam_stop"],
    [r"R2", "HANDOFF_FAILURE", "r2"],
]
_SAFE_STOP_REASON = re.compile(r"""'reason': (?:'([^']*)'|"([^"]*)")""")
_CARRY_PHASE_FAILURE = re.compile(r"phase (C1_park|C2_carry|C3_unpark)(#\d+)?:")
_CONTACT_KEY = re.compile(r": ([a-z_]+) = ")

TBD = {
    "N_FAULT_PER_TF": "fault block sizes n_TFk (draft §4: [pending: §9.2 Q6]; brief #11)",
    "TF5_EXPECTED_RESTATED": "§10 item 9: TF5 expected decision restated for P-184 rules (2)/(3) (brief #10)",
    "FAULT_PREFAULT_TURNS_JUDGED": "whether §5.2 applies to pre-fault turns of fault tours (draft silent; brief #9)",
    "STORED_PASS_RULE": "§5.6 stored-pass clause removed (a record with a pass key is INVALID) or compared (§9.2 Q1; "
                        "brief #7)",
    "FAILURE_REASON_TABLE": "criterion id -> taxonomy table for failing records' reasons (§9.2 Q2; brief #8)",
}


def unresolved() -> list[str]:
    """Every TBD constant still None, with what it stands for."""
    return [f"{k}: {v}" for k, v in TBD.items() if globals()[k] is None]


# =====================================================================================================================
# analyze_faults.py (§5.5 is defined as its signals). Loaded from source without writing bytecode next to it, after
# checking that it imports nothing from the executor.
# =====================================================================================================================
_AF_ALLOWED_IMPORTS = {"__future__", "argparse", "glob", "json", "re", "pathlib", "numpy"}
_AF = None


def module_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            out.add((node.module or "").split(".")[0] if node.level == 0 else "." * node.level)
    return out


def analyze_faults():
    global _AF
    if _AF is None:
        bad = module_imports(ANALYZE_FAULTS_PATH) - _AF_ALLOWED_IMPORTS
        if bad:
            raise ImportError(f"analyze_faults.py imports {sorted(bad)}: not allowed in the independent verdict")
        mod = types.ModuleType("g4crit_analyze_faults")
        mod.__file__ = str(ANALYZE_FAULTS_PATH)
        sys.modules[mod.__name__] = mod          # dataclass / typing resolution needs the module registered
        exec(compile(ANALYZE_FAULTS_PATH.read_text(encoding="utf-8"), str(ANALYZE_FAULTS_PATH), "exec"), mod.__dict__)
        _AF = mod
    return _AF


# =====================================================================================================================
# helpers (record format only)
# =====================================================================================================================
def _f(cid: str, msg: str) -> str:
    return f"[{cid}] {msg}"


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def op_kinds(rec: dict) -> list[str]:
    return [str(o).split(":")[0] for o in (rec.get("ops") or [])]


def turn_op_moves(rec: dict) -> list[tuple[int, str]]:
    """(op index, commanded move) for every 'turn:<move>' op of the plan, in order."""
    return [(i, str(o).split(":", 1)[1] if ":" in str(o) else "") for i, o in enumerate(rec.get("ops") or [])
            if str(o).split(":")[0] == "turn"]


def n_handoffs_in(kinds: list[str]) -> int:
    return sum(k in ("b_receive", "a_receive") for k in kinds)


def handoff_numbers(rec: dict) -> dict[int, int]:
    """Op index -> handoff number k (1-based count of b_receive/a_receive ops), the record's handoff_logs keys."""
    out, k = {}, 0
    for i, kd in enumerate(op_kinds(rec)):
        if kd in ("b_receive", "a_receive"):
            k += 1
            out[i] = k
    return out


def turn_entries(rec: dict) -> list[tuple[int | None, str | None, str, dict]]:
    """(op index, commanded move, tag, turn log) for every recorded turn: turn logs are matched to the plan's turn ops
    in order (the record keeps them in execution order)."""
    tops = turn_op_moves(rec)
    out = []
    for j, (tag, tl) in enumerate((rec.get("turn_logs") or {}).items()):
        i, mv = tops[j] if j < len(tops) else (None, None)
        out.append((i, mv, tag, tl if isinstance(tl, dict) else {}))
    return out


def _phase_matches(name: str, base: str) -> bool:
    return name == base or re.fullmatch(re.escape(base) + r"#\d+", name) is not None


def _norm_move(s) -> str | None:
    try:
        m = parse(str(s))
    except (ValueError, IndexError):
        return None
    return to_string(m) if len(m) == 1 else None


def _attempt_ok(a: dict) -> bool:
    return a.get("A2_ok") is True and a.get("I1_ok") is True


_MISSING = object()


def observed_cube(d: dict, key: str):
    """(CubieCube, None) from a recorded {cp, co, ep, eo} state d[key], or (None, reason) when the field is absent
    (NOT_CHECKABLE), None (oracle reading invalid) or not a valid cubie state."""
    if not isinstance(d, dict) or key not in d:
        return None, f"NOT_CHECKABLE: {key} not recorded"
    x = d[key]
    if x is None:
        return None, f"{key} is None (oracle reading invalid: state unknown)"
    try:
        c = CubieCube(**{k: tuple(int(v) for v in x[k]) for k in ("cp", "co", "ep", "eo")})
    except (TypeError, ValueError, KeyError, IndexError) as e:
        return None, f"{key} is not a cubie state ({type(e).__name__}: {e}): {str(x)[:120]}"
    bad = c.invariant_violations()
    if bad:
        return None, f"{key} is not in the cube group: {bad}"
    return c, None


# =====================================================================================================================
# §5.1 integrity
# =====================================================================================================================
def integrity(rec: dict) -> list[str]:
    out = []
    for k in ("harness_exception", "harness_error", "aborted"):
        if rec.get(k):
            out.append(_f("5.1 harness", f"{k}: {str(rec[k])[:200]}"))
    nf = rec.get("numerical_failures", _MISSING)
    if nf is _MISSING:
        out.append(_f("5.1 numerical", "NOT_CHECKABLE: numerical_failures not recorded"))
    elif nf:
        out.append(_f("5.1 numerical", f"numerical_failures: {str(nf)[:200]}"))
    av = rec.get("audit_violations")
    if not isinstance(av, list):
        out.append(_f("5.1 edit-audit", "audit_violations not recorded"))
    elif av:
        out.append(_f("5.1 edit-audit", f"{len(av)} violation(s): {str(av)[:200]}"))
    ma = rec.get("model_audit")
    if not isinstance(ma, dict):
        out.append(_f("5.1 model-audit", "model_audit not recorded"))
    else:
        for k in MODEL_AUDIT_KEYS:
            if k not in ma:
                out.append(_f("5.1 model-audit", f"{k} not recorded"))
            elif ma[k]:
                out.append(_f("5.1 model-audit", f"{k}: {ma[k]}"))
    out += _magnets(rec)
    if rec.get("t0_solved") is not True:
        out.append(_f("5.1 t0-solved", "t0_solved not recorded" if "t0_solved" not in rec else
                      f"cube not solved at t0 ({rec['t0_solved']})"))
    st0, why = observed_cube(rec, "t0_observed_state")
    if st0 is None:
        out.append(_f("5.1 t0-solved", why))
    elif st0 != SOLVED:
        out.append(_f("5.1 t0-solved", f"t0_observed_state is not the solved state: {rec['t0_observed_state']}"))
    out += _pre_t0(rec)
    out += _ops_recorded(rec)
    return out


def _magnets(rec: dict) -> list[str]:
    out = []
    mag = rec.get("magnets")
    if not isinstance(mag, dict):
        return [_f("5.1 magnets", "magnets not recorded")]
    st, swf, ss = mag.get("steps"), mag.get("steps_without_magnet_force"), mag.get("sim_steps")
    if not (_int(st) and st > 0):
        out.append(_f("5.1 magnets", f"steps = {st} (must be > 0)"))
    if swf != 0:
        out.append(_f("5.1 magnets", f"steps_without_magnet_force = {swf} (must be 0)"))
    if ss != st:
        out.append(_f("5.1 magnets", f"steps {st} != sim_steps {ss}"))
    t = rec.get("sim_time_s")
    if not _num(t):
        out.append(_f("5.1 magnets", "sim_time_s not recorded: steps == round(sim_time / dt) not checkable"))
    elif _int(st) and st != round(t / SIM_DT_S):
        out.append(_f("5.1 magnets", f"steps {st} != round(sim_time_s / {SIM_DT_S}) = {round(t / SIM_DT_S)}"))
    tilt = mag.get("max_near_tilt_deg")
    if not _num(tilt) or tilt > MAGNET_TILT_MAX_DEG:
        out.append(_f("5.1 magnet-validity", f"max_near_tilt_deg {tilt} (limit {MAGNET_TILT_MAX_DEG})"))
    if mag.get("near_perpendicular") != 0:
        out.append(_f("5.1 magnet-validity", f"near_perpendicular = {mag.get('near_perpendicular')} (must be 0)"))
    return out


def _pre_t0(rec: dict) -> list[str]:
    out = []
    if rec.get("void") is not False:
        out.append(_f("5.1 pre-t0", f"void = {rec.get('void')} (D5 (a): a failed pre-t0 check fails the trial)"))
    t0 = rec.get("t0")
    if not isinstance(t0, dict):
        return out + [_f("5.1 pre-t0", "t0 block not recorded")]
    vr = t0.get("void_reasons")
    if not isinstance(vr, list):
        out.append(_f("5.1 pre-t0", "void_reasons not recorded"))
    elif vr:
        out.append(_f("5.1 pre-t0", f"void_reasons {vr}"))
    start = t0.get("start") if isinstance(t0.get("start"), dict) else {}
    drop = start.get("stand_drop_shift_mm")
    if not _num(drop) or drop > STAND_DROP_SHIFT_MAX_MM:
        out.append(_f("5.1 pre-t0", f"stand_drop_shift_mm {drop} (limit {STAND_DROP_SHIFT_MAX_MM})"))
    off = start.get("core_offset_from_nominal_mm")
    if not _num(off) or off > T0_OFFSET_MAX_MM:
        out.append(_f("5.1 pre-t0", f"t0 offset core_offset_from_nominal_mm {off} (limit {T0_OFFSET_MAX_MM})"))
    sc = t0.get("start_contacts")
    if not isinstance(sc, dict):
        out.append(_f("5.1 start-contacts", "start_contacts not recorded"))
    else:
        for k in START_CONTACT_KEYS:
            if sc.get(k) != 0:
                out.append(_f("5.1 start-contacts", f"{k} = {sc.get(k)}"))
        p = sc.get("pen_cubie")
        if not _num(p) or p > PEN_CUBIE_MAX_MM:
            out.append(_f("5.1 start-contacts", f"pen_cubie {p} mm (limit {PEN_CUBIE_MAX_MM})"))
    return out


def _ops_recorded(rec: dict) -> list[str]:
    """Every planned operation is recorded, or the record shows an online stop that the fault rules allow."""
    cid = "5.1 ops-recorded"
    ops = rec.get("ops")
    if not isinstance(ops, list) or not ops:
        return [_f(cid, "plan ops not recorded")]
    kinds = op_kinds(rec)
    out = []
    oc, ss, fault = rec.get("ops_completed"), rec.get("safe_stop"), rec.get("fault")
    sa = rec.get("stop_after")
    if sa is not None and (not _int(sa) or sa < n_handoffs_in(kinds)):
        out.append(_f(cid, f"stop_after = {sa} cuts the plan ({n_handoffs_in(kinds)} handoffs)"))
    if not _int(oc):
        return out + [_f(cid, f"ops_completed = {oc}")]
    stopped_turn = 0
    if ss:
        sop = ss.get("op") if isinstance(ss, dict) else None
        allowed = (isinstance(fault, dict) and fault.get("id") in FAULT_OP_KIND and fault.get("id") != "TF1"
                   and _int(sop) and sop == fault.get("op"))
        if not allowed:
            out.append(_f(cid, f"SAFE_STOP {ss} is not a stop the fault rules allow (fault {fault})"))
        if oc != sop:
            out.append(_f(cid, f"ops_completed {oc} != stopped op {sop}"))
        if _int(sop) and 0 <= sop < len(kinds) and kinds[sop] == "turn":
            stopped_turn = 1
    elif oc != len(ops):
        out.append(_f(cid, f"ops_completed {oc} of {len(ops)} planned, no SAFE_STOP"))
    n_exec_turns = kinds[:oc].count("turn") + stopped_turn
    tl = rec.get("turn_logs")
    if not isinstance(tl, dict):
        out.append(_f(cid, "turn_logs not recorded"))
    elif len(tl) != n_exec_turns:
        out.append(_f(cid, f"{len(tl)} turn logs for {n_exec_turns} executed turn ops"))
    else:
        for i, mv, tag, t in turn_entries(rec):
            if t.get("face") != mv:
                out.append(_f(cid, f"turn log {tag} face {t.get('face')} != op {i} 'turn:{mv}'"))
    hc = rec.get("handoffs_completed")
    if hc != n_handoffs_in(kinds[:oc]):
        out.append(_f(cid, f"handoffs_completed {hc} != {n_handoffs_in(kinds[:oc])} handoff ops completed"))
    return out


# =====================================================================================================================
# §8 thresholds in force (the recorded online settings and decisions agree with the registered values)
# =====================================================================================================================
def thresholds_in_force(rec: dict, aim_angles: dict | None = None, exp: str | None = None) -> list[str]:
    """`exp`: the round by the trial list (P-277); it decides whether the record flew before aiming and way 4. Without a
    list the record's own name is taken."""
    exp = rec.get("experiment") if exp is None else exp
    cid = "8 thresholds"
    out = []
    if rec.get("signals_thresholds") != SIGNALS_ACTIVE:
        out.append(_f(cid, f"signals_thresholds {rec.get('signals_thresholds')} != {SIGNALS_ACTIVE}"))
    orl = rec.get("online_rules")
    if not isinstance(orl, dict):
        out.append(_f(cid, "online_rules not recorded"))
    else:
        want = {"A2/I1": SIGNALS_ACTIVE, "R2": [R2_AP_MM, R2_N], "A7d": [A7D_WIN_S, A7D_MIN_N],
                "retry_max_tour": RETRY_MAX_TOUR}
        if "A7d_c2c" in orl:                                  # P-198: the C2c executor records its settings
            want["A7d_c2c"] = A7D_C2C
        elif rec.get("scored") is True:                       # P-198 (as P-197 (1)): a scored record without them fails
            out.append(_f(cid, f"NOT_CHECKABLE: scored record without online_rules[A7d_c2c] (P-198 C2c, {A7D_C2C})"))
        for k, v in want.items():
            got = orl.get(k)
            if (list(got) if isinstance(got, (list, tuple)) else got) != v:
                out.append(_f(cid, f"online_rules[{k}] = {got} != registered {v}"))
        unknown = sorted(str(k) for k in orl if k not in ONLINE_RULES_KNOWN)      # D65: a setting nobody registered
        if unknown:
            out.append(_f(cid, f"online_rules has unregistered entries {unknown}"))
        out += _a7d_fingers_entry(exp, orl, cid) + _a7d_finger_horizon_entry(exp, orl, cid)
        out += _aim_failures(rec, orl, aim_angles, cid, exp)
    bands = {tuple(A2_BAND_APB_MM), tuple(A2_BAND_APA_MM)}
    for why in (online_decisions_missing(rec), a7d_entries_missing(rec)):     # §5.1 (R3-67): missing is never a pass
        if why:
            out.append(_f(cid, "NOT_CHECKABLE: " + why))
    od = rec.get("online_decisions")
    for o in od if isinstance(od, list) else []:
        if not isinstance(o, dict):
            out.append(_f(cid, f"NOT_CHECKABLE: online decision {str(o)[:80]} is not an object"))
            continue
        rule, band, ap = o.get("rule"), o.get("band"), o.get("aperture_end_mm")
        if rule in ("A2", "I1"):
            if not isinstance(band, (list, tuple)) or tuple(band) not in bands:
                out.append(_f(cid, f"{rule} at {o.get('phase')}: band {band} not a registered band"))
            elif rule == "A2":
                inside = _num(ap) and band[0] <= ap <= band[1]
                if o.get("ok") is not inside:
                    out.append(_f(cid, f"A2 at {o.get('phase')}: ok={o.get('ok')} but aperture {ap} vs band {band}"))
    if isinstance(orl, dict) and "A7d_fingers" in orl:       # P-277: every release of a finished handoff to arm B is listed
        ks, seen = handoff_numbers(rec), {str(a.get("k")) for a in _a7d_entries(rec) if a.get("mode") != "watch"}
        done = rec.get("ops_completed") if isinstance(rec.get("ops_completed"), int) else 0
        for i, kd in enumerate(op_kinds(rec)[:done]):
            if kd == "b_receive" and str(ks[i]) not in seen:
                out.append(_f(cid, f"NOT_CHECKABLE: release {ks[i]} has no drop check entry"))
    for a in _a7d_entries(rec):
        res = a.get("result")
        if a.get("mode") == "watch":                         # P-184 (3): any window mean below A7D_MIN_N
            m = a.get("min_mean_N")
            if not _num(m) or (res == "drop") != (m < A7D_MIN_N):
                out.append(_f(cid, f"A7d watch k={a.get('k')}: result {res}, min_mean_N {m} vs {A7D_MIN_N}"))
            continue
        m, ts, td, sep = a.get("mean_N"), a.get("t_sep"), a.get("t_decision"), a.get("sep_mm")
        if sep not in (A7D_SEP_MM, A7D_SEP_VERT_MM):
            out.append(_f(cid, f"A7d k={a.get('k')}: separation aperture {sep} not {A7D_SEP_MM}/{A7D_SEP_VERT_MM}"))
        if "windows" in a or isinstance(orl, dict) and "A7d_c2c" in orl:   # P-198 C2c decision chain
            named = isinstance(orl, dict) and "A7d_finger_horizon_s" in orl
            out += _a7d_c2c_failures(a, cid, isinstance(orl, dict) and orl.get("A7d_fingers") is True, named)
            continue
        if not _num(m) or (res == "drop") != (m < A7D_MIN_N):
            out.append(_f(cid, f"A7d k={a.get('k')}: result {res}, mean_N {m} vs {A7D_MIN_N}"))
        if not (_num(ts) and _num(td)) or abs(td - ts - A7D_WIN_S) > SIM_DT_S:
            out.append(_f(cid, f"A7d k={a.get('k')}: window t_decision - t_sep = "
                               f"{(td - ts) if _num(ts) and _num(td) else None} != {A7D_WIN_S} s"))
    out += d42_online_failures(rec)
    for _, _, tag, tl in turn_entries(rec):
        fired = (tl.get("R2") or {}).get("fired") if isinstance(tl.get("R2"), dict) else None
        if fired is not None and not (_num(fired.get("apB_mm")) and fired["apB_mm"] > R2_AP_MM):
            out.append(_f(cid, f"R2 at {tag}: fired with apB {fired.get('apB_mm')} (threshold {R2_AP_MM})"))
        jam = (tl.get("move") or {}).get("jam_stop") if isinstance(tl.get("move"), dict) else None
        if jam is not None:
            tau, lag = jam.get("tau_z_Nm"), jam.get("lag_deg")
            if not ((_num(tau) and abs(tau) > JAM_FT_STOP_NM) or (_num(lag) and lag > JAM_STALL_LAG_DEG)):
                out.append(_f(cid, f"jam_stop at {tag}: tau_z {tau} / lag {lag} below {JAM_FT_STOP_NM} N m / "
                                   f"{JAM_STALL_LAG_DEG} deg"))
    return out


def aim_places(ops: list) -> tuple[set, set]:
    """From the record's plan operations alone: numbers of the receives of arm A that a half turn follows directly, and
    the names of the half turns without such a receive (P-277)."""
    aimed, not_aimed, k, seen = set(), set(), 0, set()
    for i, o in enumerate(ops):
        kind, _, mv = str(o).partition(":")
        if kind in ("a_receive", "b_receive"):
            k += 1
        elif kind == "turn":
            tag = f"t{k}"
            while tag in seen:
                tag += "+"
            seen.add(tag)
            if mv.endswith("2"):
                if i and str(ops[i - 1]) == "a_receive":
                    aimed.add(str(k))
                else:
                    not_aimed.add(tag)
    return aimed, not_aimed


def _aim_failures(rec: dict, orl: dict, expected: dict | None, cid: str, exp) -> list[str]:
    """P-277: the aiming switch, the places and the angles as recorded. `expected`: {receive number (str): angle}, worked
    out from the plan file by aim_check.py; None is a failure (nobody compared the angles), never a pass."""
    a = rec.get("aim")
    if exp in A7D_FINGERS_BEFORE:
        return [_f(cid, "aiming recorded in a round that was flown without it")] if "aim" in orl or a is not None else []
    if orl.get("aim") != AIM_NUMBERS_SHA256:
        return [_f(cid, f"online_rules[aim] = {orl.get('aim', 'missing')!r} is not the registered SHA-256 of the fixed numbers")]
    if not isinstance(a, dict) or set(a) != {"angles_deg", "not_aimed"} or not all(isinstance(v, dict) for v in a.values()):
        return [_f(cid, "NOT_CHECKABLE: aim (angles_deg, not_aimed) not recorded")]
    out, (places, others) = [], aim_places(rec.get("ops") or [])
    if set(a["angles_deg"]) != places or set(a["not_aimed"]) != others:
        out.append(_f(cid, f"aimed at receives {sorted(a['angles_deg'])}, not at {sorted(a['not_aimed'])}; the plan's half "
                           f"turns ask for {sorted(places)} and {sorted(others)}"))
    for k, v in a["angles_deg"].items():
        if not (isinstance(v, list) and len(v) == 3 and all(_num(x) for x in v)):
            out.append(_f(cid, f"aim at receive {k}: {v} is not an angle"))
        elif v[2] != 0 or math.sqrt(sum(x * x for x in v)) > AIM_LIMIT_DEG + 1e-3:
            out.append(_f(cid, f"aim at receive {k}: {v} deg breaks the limit of {AIM_LIMIT_DEG} deg across the approach"))
    if expected is None:
        out.append(_f(cid, "NOT_CHECKABLE: the angles were not compared with the plan and the fixed numbers"))
    elif a["angles_deg"] != expected:
        out.append(_f(cid, f"angles {a['angles_deg']} != {expected} from the plan and the fixed numbers"))
    return out


def _a7d_fingers_entry(exp, orl: dict, cid: str) -> list[str]:
    """D65: the switch as recorded. Missing, or any other value than the registered one (1 is not True), is a failure."""
    if exp in A7D_FINGERS_BEFORE:
        return [_f(cid, "online_rules[A7d_fingers] in a round that was flown without it")] if "A7d_fingers" in orl else []
    if orl.get("A7d_fingers", _MISSING) is not A7D_FINGERS:
        return [_f(cid, f"online_rules[A7d_fingers] = {orl.get('A7d_fingers', 'missing')!r} is not the registered {A7D_FINGERS}")]
    return []


def _a7d_finger_horizon_entry(exp, orl: dict, cid: str) -> list[str]:
    """P-319: the longer last look as recorded; missing or any other value is a failure, except in the rounds flown before it."""
    got = orl.get("A7d_finger_horizon_s", _MISSING)
    if exp in A7D_FINGER_HORIZON_BEFORE:
        return [] if got is _MISSING else [_f(cid, "online_rules[A7d_finger_horizon_s] in a round that was flown without it")]
    if not _num(got) or got != A7D_FINGER_HORIZON_S:
        return [_f(cid, f"online_rules[A7d_finger_horizon_s] = {'missing' if got is _MISSING else repr(got)} is not the registered {A7D_FINGER_HORIZON_S}")]
    return []


def a7d_last_look_s(width_mm, longer: bool) -> float:
    """How long after t_sep a look may end and still be followed by another one (P-198; P-319 with `longer`)."""
    at_cube = _num(width_mm) and A2_BAND_APB_MM[0] <= width_mm <= A2_BAND_APB_MM[1]
    return A7D_FINGER_HORIZON_S if longer and at_cube else A7D_HORIZON_S


def _a7d_fingers_failures(a: dict, cid: str, longer: bool = False) -> list[str]:
    """D65: what the release log says about the fingers, worked out again from load, slope and width of every look."""
    k, ws, out, waited, first = a.get("k"), a.get("windows"), [], 0, None
    lo, hi = A2_BAND_APB_MM
    for i, w in enumerate(ws):
        m, sl, ap = w.get("mean_N"), w.get("slope_N_s"), w.get("apB_mm")
        if not all(_num(x) for x in (m, sl, ap, w.get("t1"))):
            return [_f(cid, f"NOT_CHECKABLE: A7d k={k} window {i}: load, slope, width or time not recorded")]
        if w.get("apB_in_band") is not bool(lo <= ap <= hi):
            out.append(_f(cid, f"A7d k={k} window {i}: apB_in_band {w.get('apB_in_band')} but width {ap} mm"))
        old = a7d_c2c_window_decision(m, sl)
        if first is None and old != "recheck":
            first = {"result": old, "t": w["t1"]}
        waited += old == "drop" and lo <= ap <= hi
        end = a7d_last_look_s(ap, longer)
        if i < len(ws) - 1 and _num(a.get("t_sep")) and w["t1"] >= a["t_sep"] + end - 1e-9:
            out.append(_f(cid, f"A7d k={k} window {i}: ends at the {end} s horizon, but another look follows"))
    if a.get("fingers_waited", 0) != waited or isinstance(a.get("fingers_waited"), bool):
        out.append(_f(cid, f"A7d k={k}: fingers_waited {a.get('fingers_waited')} but {waited} look(s) waited for the fingers"))
    if a.get("present_rule") != first:
        out.append(_f(cid, f"A7d k={k}: present_rule {a.get('present_rule')} but P-198 alone gives {first}"))
    return out


def a7d_c2c_window_decision(mean_n: float, slope_n_s: float, width_mm: float | None = None) -> str:
    """P-198 C2c decision of one closed 0.15 s window: "ok" | "recheck" (reversed or rising) | "drop". D65: with B's
    `width_mm` inside its grasp band, "drop" becomes "recheck"."""
    if mean_n >= A7D_MIN_N:
        return "ok"
    if mean_n < -A7D_MIN_N or slope_n_s > A7D_SLOPE_N_S:
        return "recheck"
    if width_mm is not None and A2_BAND_APB_MM[0] <= width_mm <= A2_BAND_APB_MM[1]:
        return "recheck"
    return "drop"


def _a7d_c2c_failures(a: dict, cid: str, fingers: bool = False, longer: bool = False) -> list[str]:
    """§8 consistency of one C2c release decision (P-198; seq_tour `windows`): the first window starts at t_sep, windows
    are contiguous and A7D_WIN_S long; each window's decision follows its recorded mean and slope; every window before
    the last is a re-check; the result is the last window's decision, or drop by the fail-safe (re-check at or after
    t_sep + A7D_HORIZON_S, or at the end of the release); t_decision and mean_N are the last window's."""
    k, res, ts, td = a.get("k"), a.get("result"), a.get("t_sep"), a.get("t_decision")
    ws = a.get("windows")
    if res is None and ts is None:                         # user decision (Y3b): the release check never began, so nothing was
        return [_f(cid, f"NOT_CHECKABLE: A7d k={k}: arm A's parting was never seen, the release check decided nothing")]  # checked
    if not isinstance(ws, list) or not ws or not all(isinstance(w, dict) for w in ws):
        return [_f(cid, f"NOT_CHECKABLE: A7d k={k}: C2c windows not recorded")]
    out = _a7d_fingers_failures(a, cid, longer) if fingers else [
        _f(cid, f"A7d k={k}: {x} recorded, but the rule is not named in online_rules") for x in ("fingers_waited", "present_rule") if x in a]
    if not _num(ts) or not _num(ws[0].get("t0")) or abs(ws[0]["t0"] - ts) > SIM_DT_S:
        out.append(_f(cid, f"A7d k={k}: first window starts at {ws[0].get('t0')}, not t_sep {ts}"))
    for i, w in enumerate(ws):
        t0, t1, m, sl, dec = w.get("t0"), w.get("t1"), w.get("mean_N"), w.get("slope_N_s"), w.get("decision")
        if not all(_num(x) for x in (t0, t1, m, sl)):
            out.append(_f(cid, f"NOT_CHECKABLE: A7d k={k} window {i}: t0/t1/mean_N/slope_N_s not all recorded"))
            continue
        if abs(t1 - t0 - A7D_WIN_S) > SIM_DT_S:
            out.append(_f(cid, f"A7d k={k} window {i}: length {t1 - t0} != {A7D_WIN_S} s"))
        if i and _num(ws[i - 1].get("t1")) and abs(t0 - ws[i - 1]["t1"]) > SIM_DT_S:
            out.append(_f(cid, f"A7d k={k} window {i}: starts at {t0}, previous ended at {ws[i - 1]['t1']}"))
        if dec != a7d_c2c_window_decision(m, sl, w.get("apB_mm") if fingers and _num(w.get("apB_mm")) else None):
            out.append(_f(cid, f"A7d k={k} window {i}: decision {dec} but mean {m} N / slope {sl} N/s "
                               f"(C2c: ok >= {A7D_MIN_N}, re-check < -{A7D_MIN_N} or slope > {A7D_SLOPE_N_S})"))
        if i < len(ws) - 1 and dec != "recheck":
            out.append(_f(cid, f"A7d k={k} window {i}: decision {dec} but a later window follows"))
    last = ws[-1]
    if last.get("decision") == "recheck":
        if not (res == "drop" and a.get("failsafe") is True):
            out.append(_f(cid, f"A7d k={k}: last window re-check but result {res} (failsafe {a.get('failsafe')})"))
    elif res != last.get("decision") or a.get("failsafe"):
        out.append(_f(cid, f"A7d k={k}: result {res} but last window {last.get('decision')} "
                           f"(failsafe {a.get('failsafe')})"))
    end = A7D_FINGER_HORIZON_S if fingers and longer else A7D_HORIZON_S
    if _num(ts) and _num(last.get("t0")) and last["t0"] > ts + end + SIM_DT_S:
        out.append(_f(cid, f"A7d k={k}: a window starts after the {end} s horizon"))
    if not _num(td) or not _num(last.get("t1")) or abs(td - last["t1"]) > SIM_DT_S:
        out.append(_f(cid, f"A7d k={k}: t_decision {td} != last window end {last.get('t1')}"))
    if a.get("mean_N") != last.get("mean_N"):
        out.append(_f(cid, f"A7d k={k}: mean_N {a.get('mean_N')} != last window mean {last.get('mean_N')}"))
    return out


def d42_record(rec: dict) -> bool:
    """A record of the D42 executor (P2 start guard, P4 carry-loss rule): it carries `carry_logs`, a D42 online_rules
    key or a D42 stop reason. Records without any (the D10 pilot and earlier) are judged as before D42."""
    orl = rec.get("online_rules") if isinstance(rec.get("online_rules"), dict) else {}
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else {}
    return ("carry_logs" in rec or any(k in orl for k in D42_ONLINE_RULES)
            or str(ss.get("reason") or "") in D42_STOP_STATES)


def _guard_failures(g, where: str) -> list[str]:
    """One recorded P2 start guard {shift_rad, shifted, start_dev_rad, joint, ok}: ok iff the deviation left after the
    shift is <= START_GUARD_RAD; the shift is whole turns."""
    cid = "8 thresholds"
    if not isinstance(g, dict):
        return [_f(cid, f"NOT_CHECKABLE: start_guard of {where} not recorded")]
    dev, ok, sh = g.get("start_dev_rad"), g.get("ok"), g.get("shift_rad")
    out = []
    if not _num(dev) or not isinstance(ok, bool) or ok != (dev <= START_GUARD_RAD):
        out.append(_f(cid, f"start guard at {where}: ok={ok} but start_dev_rad {dev} vs {START_GUARD_RAD} rad"))
    if not isinstance(sh, list) or not all(_num(x) and abs(x / (2 * math.pi) - round(x / (2 * math.pi))) < 1e-9
                                            for x in sh):
        out.append(_f(cid, f"start guard at {where}: shift_rad {sh} is not whole turns"))
    elif g.get("shifted") is not any(x != 0 for x in sh):
        out.append(_f(cid, f"start guard at {where}: shifted={g.get('shifted')} but shift_rad {sh}"))
    return out


def _carry_rule_failures(cr, op: str, phase: str) -> list[str]:
    """One carry's recorded P4 rule entry (seq_tour.carry_rule_log): a decision consistent with the recorded values."""
    cid = "8 thresholds"
    if not isinstance(cr, dict):
        return [_f(cid, f"NOT_CHECKABLE: carry_rule of carry op {op} ({phase}) not recorded")]
    out = []
    fired = cr.get("fired")
    dmax, tmax = cr.get("dF_max_N"), cr.get("track_max_mm")
    if not (_num(dmax) and _num(tmax)):
        return [_f(cid, f"NOT_CHECKABLE: carry op {op}: dF_max_N {dmax} / track_max_mm {tmax}")]
    if fired is None:
        if dmax > CARRY_FT_N or tmax > CARRY_TRACK_MM:
            out.append(_f(cid, f"carry op {op}: rule not fired with dF_max {dmax} N / track_max {tmax} mm "
                               f"(limits {CARRY_FT_N} N / {CARRY_TRACK_MM} mm)"))
        return out
    if not isinstance(fired, dict) or not isinstance(fired.get("why"), list) or not fired["why"]:
        return [_f(cid, f"carry op {op}: fired entry {str(fired)[:120]} has no reason")]
    lo, hi = A2_BAND_APA_MM
    test = {"A aperture out of band": lambda f: _num(f.get("apA_mm")) and not lo <= f["apA_mm"] <= hi,
            "B F/T change": lambda f: _num(f.get("dF_N")) and f["dF_N"] > CARRY_FT_N,
            "B tracking error": lambda f: _num(f.get("track_mm")) and f["track_mm"] > CARRY_TRACK_MM}
    for why in fired["why"]:
        if why not in test:
            out.append(_f(cid, f"carry op {op}: unknown carry-rule reason {why!r}"))
        elif not test[why](fired):
            out.append(_f(cid, f"carry op {op}: fired '{why}' but apA {fired.get('apA_mm')} mm (band {lo}-{hi}) / "
                               f"dF {fired.get('dF_N')} N / track {fired.get('track_mm')} mm"))
    return out


def d42_online_failures(rec: dict) -> list[str]:
    """§8 consistency of the D42 online rules (P-195), D42 records only (d42_record): the registered settings are
    recorded (online_rules carry_loss / start_guard_rad / a_empty_mm; missing fails); every executed carry has a
    carry_logs entry with its start guard and, if the guard let it move, its carry-rule entry (missing is
    NOT_CHECKABLE); every executed A receive has its start guard; each decision agrees with its recorded values; a
    D42 stop reason has its registered state label and its decision in the record, and a fired carry rule stopped the
    tour at that carry."""
    cid = "8 thresholds"
    if not d42_record(rec):
        # P-197 (1): a scored record must carry the D42 fields (missing fails); smoke and earlier records are judged
        # as before D42 (the D10 pilot records were written without them).
        if rec.get("scored") is True:
            return [_f(cid, "NOT_CHECKABLE: scored record without the D42 fields (carry_logs, online_rules "
                            f"{'/'.join(D42_ONLINE_RULES)}); P-197 requires them")]
        return []
    out = []
    orl = rec.get("online_rules") if isinstance(rec.get("online_rules"), dict) else {}
    for k, v in D42_ONLINE_RULES.items():
        got = orl.get(k)
        if (list(got) if isinstance(got, (list, tuple)) else got) != v:
            out.append(_f(cid, f"online_rules[{k}] = {got} != registered {v}"))
    kinds = op_kinds(rec)
    oc = rec.get("ops_completed")
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    sop = ss.get("op") if ss else None
    last = (oc if _int(oc) else 0) + (1 if ss and _int(sop) and sop == oc else 0)   # + the stopped op
    cl = rec.get("carry_logs")
    phases = rec.get("phases") if isinstance(rec.get("phases"), dict) else {}
    if not isinstance(cl, dict):
        out.append(_f(cid, "NOT_CHECKABLE: carry_logs not recorded"))
        cl = {}
    for i in range(min(last, len(kinds))):
        if kinds[i] != "carry":
            continue
        e = cl.get(str(i))
        if not isinstance(e, dict):
            out.append(_f(cid, f"NOT_CHECKABLE: carry_logs has no entry for carry op {i}"))
            continue
        out += _guard_failures(e.get("start_guard"), f"carry op {i}")
        g = e.get("start_guard") if isinstance(e.get("start_guard"), dict) else {}
        if g.get("ok") is True:
            names = e.get("phases") if isinstance(e.get("phases"), list) else []
            c2 = [n for n in names if _phase_matches(str(n), CARRY_PHASES[1])]
            if not c2:
                out.append(_f(cid, f"NOT_CHECKABLE: carry op {i} has no {CARRY_PHASES[1]} phase in carry_logs"))
                continue
            cr = (phases.get(c2[0]) or {}).get("carry_rule") if isinstance(phases.get(c2[0]), dict) else None
            out += _carry_rule_failures(cr, str(i), c2[0])
            fired = cr.get("fired") if isinstance(cr, dict) else None
            if fired is not None and not (ss and sop == i and ss.get("reason") == CARRY_STOP_REASON):
                out.append(_f(cid, f"carry op {i}: carry rule fired but the tour was not stopped there with "
                                   f"'{CARRY_STOP_REASON}' (safe_stop {str(ss)[:100]})"))
            if e.get("fired", fired) != fired:
                out.append(_f(cid, f"carry op {i}: carry_logs fired {e.get('fired')} != phase entry {fired}"))
    hl = rec.get("handoff_logs") if isinstance(rec.get("handoff_logs"), dict) else {}
    hn = handoff_numbers(rec)
    for i in range(min(last, len(kinds))):
        if kinds[i] != "a_receive":
            continue
        h = hl.get(str(hn.get(i))) if hn.get(i) is not None else None
        out += _guard_failures(h.get("start_guard") if isinstance(h, dict) else None, f"A receive op {i}")
    if ss and str(ss.get("reason") or "") in D42_STOP_STATES:
        r = ss["reason"]
        if ss.get("state") != D42_STOP_STATES[r]:
            out.append(_f(cid, f"SAFE_STOP '{r}' labelled {ss.get('state')}, registered {D42_STOP_STATES[r]} (P-195)"))
        if r == START_STOP_REASON:
            g = None
            if _int(sop) and 0 <= sop < len(kinds) and kinds[sop] == "carry":
                g = (cl.get(str(sop)) or {}).get("start_guard") if isinstance(cl.get(str(sop)), dict) else None
            elif _int(sop) and 0 <= sop < len(kinds) and kinds[sop] == "a_receive":
                h = hl.get(str(hn.get(sop))) if hn.get(sop) is not None else None
                g = h.get("start_guard") if isinstance(h, dict) else None
            if not (isinstance(g, dict) and g.get("ok") is False):
                out.append(_f(cid, f"SAFE_STOP '{r}' at op {sop} without a failed start guard there"))
        elif r == CARRY_STOP_REASON:
            ok = (_int(sop) and 0 <= sop < len(kinds) and kinds[sop] == "carry"
                  and isinstance(cl.get(str(sop)), dict) and cl[str(sop)].get("fired") is not None)
            if not ok:
                out.append(_f(cid, f"SAFE_STOP '{r}' at op {sop} without a fired carry rule there"))
    return out


def _a7d_entries(rec: dict) -> list[dict]:
    log = rec.get("A7d_log")
    ents = [a for a in (log if isinstance(log, list) else []) if isinstance(a, dict)]
    hl = rec.get("handoff_logs")
    for h in (hl.values() if isinstance(hl, dict) else []):
        a7 = h.get("A7d") if isinstance(h, dict) else None
        for a in (a7 if isinstance(a7, list) else []):
            if isinstance(a, dict) and a not in ents:
                ents.append(a)
    return ents


# §5.1 (candidate L459-461, addendum R3-67, review 1 NB2 item 1): "An absent `online_decisions`, or no A7d entry
# (`A7d_log` and `handoff_logs[*].A7d`) in a record with a completed handoff, is NOT_CHECKABLE for the §8 consistency
# checks and the clean-tour A7d check" (a failure, never a silent pass). Each helper returns the reason, or None.
def online_decisions_missing(rec: dict) -> str | None:
    od = rec.get("online_decisions", _MISSING)
    if od is _MISSING:
        return "online_decisions not recorded"
    if not isinstance(od, list):
        return f"online_decisions is not a list ({type(od).__name__})"
    return None


def a7d_entries_missing(rec: dict) -> str | None:
    """No A7d entry in A7d_log or handoff_logs[*].A7d while the record has a completed handoff (seq_tour arms A7d at
    every b_receive release, and every plan starts with a b_receive). A handoffs_completed that is not an integer
    leaves "a completed handoff" undecidable: NOT_CHECKABLE too (5.1 ops-recorded fails it as well)."""
    hc = rec.get("handoffs_completed")
    if not _int(hc):
        return f"handoffs_completed = {hc}: whether an A7d entry is required cannot be decided"
    if hc >= 1 and not _a7d_entries(rec):
        return f"no A7d entry (A7d_log, handoff_logs[*].A7d) in a record with {hc} completed handoff(s)"
    return None


# =====================================================================================================================
# §5.2 every turn
# =====================================================================================================================
def turn_criteria(tl: dict, commanded: str | None, tag: str = "", clean: bool = True) -> list[str]:
    """One turn log; `commanded` is the plan op's move. `clean`: jam_stop / R2 firing fails the turn (§5.2 last row)."""
    pfx = f"{tag} {commanded}: "
    pm = tl.get("move")
    if not isinstance(pm, dict):
        return [_f("5.2 oracle", pfx + "turn record (move) missing")]
    out = []
    mv, obs = pm.get("move"), pm.get("observed_move")
    if commanded is None or _norm_move(commanded) is None:
        out.append(_f("5.2 oracle", pfx + "no commanded turn op for this turn log"))
    elif _norm_move(mv) != _norm_move(commanded):
        out.append(_f("5.2 oracle", pfx + f"executed move {mv} != commanded {commanded}"))
    if obs is None or _norm_move(obs) is None or _norm_move(obs) != _norm_move(mv):
        out.append(_f("5.2 oracle", pfx + f"observed move {obs} != commanded {mv}"))

    def need(key):
        v = pm.get(key)
        if not _num(v):
            out.append(_f("5.2 fields", pfx + f"{key} = {v} not recorded"))
            return None
        return v

    v = need("turn_error_deg")
    if v is not None and abs(v) > TURN_ERROR_MAX_DEG:
        out.append(_f("5.2 turn-error", pfx + f"|{v:.3f}| deg > {TURN_ERROR_MAX_DEG}"))
    v = need("nontarget_drift_deg")
    if v is not None and v > NONTARGET_DRIFT_MAX_DEG:
        out.append(_f("5.2 drift", pfx + f"{v:.3f} deg > {NONTARGET_DRIFT_MAX_DEG}"))
    v = need("pen_cubie_mm")
    if v is not None and v > PEN_CUBIE_MAX_MM:
        out.append(_f("5.2 penetration", pfx + f"{v:.3f} mm > {PEN_CUBIE_MAX_MM}"))
    if "t_tip_force_s" not in pm or "t_layer_motion_rel_core_s" not in pm:
        out.append(_f("5.2 causality", pfx + "t_tip_force_s / t_layer_motion_rel_core_s not recorded"))
    else:
        tf, tm = pm["t_tip_force_s"], pm["t_layer_motion_rel_core_s"]
        if not (tm is None or (_num(tf) and _num(tm) and tf <= tm)):
            out.append(_f("5.2 causality", pfx + f"layer moved at {tm} s before tip force at {tf} s"))
    if "jam_stop" not in pm:
        out.append(_f("5.2 fields", pfx + "jam_stop not recorded"))
    jam = pm.get("jam_stop")
    v = need("drive_impulse_Nms")
    if v is not None and not (v > 0.0 or jam is not None):
        out.append(_f("5.2 drive", pfx + f"drive impulse {v} N m s not positive"))
    v = need("rollback_rot_deg")
    if v is not None and v > ROLLBACK_ROT_MAX_DEG:
        out.append(_f("5.2 rollback", pfx + f"{v:.3f} deg > {ROLLBACK_ROT_MAX_DEG}"))
    if pm.get("rollback_state_unchanged") is not True:
        out.append(_f("5.2 rollback", pfx + f"rollback_state_unchanged = {pm.get('rollback_state_unchanged')}"))
    for k in TURN_CONTACT_KEYS:
        if pm.get(k) != 0:
            out.append(_f("5.2 contacts", pfx + f"{k} = {pm.get(k)}"))
    v = need("core_slip_mm")
    if v is not None and v > CORE_SLIP_MOVE_MAX_MM:
        out.append(_f("5.2 core-slip", pfx + f"{v:.3f} mm > {CORE_SLIP_MOVE_MAX_MM}"))
    v = need("core_rot_deg")
    if v is not None and v > CORE_ROT_MOVE_MAX_DEG:
        out.append(_f("5.2 core-rot", pfx + f"{v:.3f} deg > {CORE_ROT_MOVE_MAX_DEG}"))
    if clean:
        if jam is not None:
            out.append(_f("5.2 guard", pfx + f"jam_stop fired in a clean tour: {jam}"))
        r2 = tl.get("R2")
        if not isinstance(r2, dict) or "fired" not in r2:
            out.append(_f("5.2 guard", pfx + "R2 log not recorded"))
        elif r2["fired"] is not None:
            out.append(_f("5.2 guard", pfx + f"R2 fired in a clean tour: {r2['fired']}"))
    return out


def all_turns(rec: dict, clean: bool = True, after_op: int | None = None, before_op: int | None = None) -> list[str]:
    """§5.2 for the recorded turns with op index > after_op and < before_op (None: no bound), incl. the per-turn
    state check: move.observed_state == solved + the observed moves of every turn so far (cube_logic)."""
    out = []
    expected, chain_ok = SOLVED, True
    for i, mv, tag, tl in turn_entries(rec):
        pm = tl.get("move") if isinstance(tl.get("move"), dict) else {}
        obs = _norm_move(pm.get("observed_move"))
        if chain_ok and obs is not None:
            expected = expected.apply_all(parse(obs))
        else:
            chain_ok = False
        if (after_op is not None and (i is None or i <= after_op)) or \
                (before_op is not None and (i is None or i >= before_op)):
            continue
        out += turn_criteria(tl, mv, tag, clean)
        pfx = f"{tag} {mv}: "
        got, why = observed_cube(pm, "observed_state")
        if got is None:
            out.append(_f("5.2 state", pfx + why))
        elif not chain_ok:
            out.append(_f("5.2 state", pfx + "NOT_CHECKABLE: an observed move up to this turn is invalid, so the "
                                              "expected state is not computable"))
        elif got != expected:
            out.append(_f("5.2 state", pfx + "observed_state != solved + observed moves so far"))
    return out


def _audit_turn_failed(tl: dict, commanded: str | None) -> bool | None:
    """Raw-value audit of a faulted turn (replaces analyze_faults' ok_oracle/ok_all reading): the oracle-type checks
    (observed move, turn error, non-target drift) show that the commanded turn was not completed correctly."""
    pm = tl.get("move") if isinstance(tl.get("move"), dict) else None
    if pm is None:
        return None
    bad = [x for x in turn_criteria(tl, commanded, clean=False)
           if x.startswith(("[5.2 oracle]", "[5.2 turn-error]", "[5.2 drift]"))]
    return bool(bad)


# =====================================================================================================================
# §5.3 every handoff and reorient
# =====================================================================================================================
def handoff_criteria(rec: dict, clean: bool = True) -> list[str]:
    out = []
    ust, fu = rec.get("unsupported_steps_total"), rec.get("first_unsupported_t", "missing")
    if ust != 0:
        out.append(_f("5.3 support", f"unsupported_steps_total = {ust}"))
    if fu is not None:
        out.append(_f("5.3 support", f"first_unsupported_t = {fu}"))
    P = rec.get("phases")
    if not isinstance(P, dict) or not P:
        return out + [_f("5.3 support", "phases not recorded")]
    out += _phase_failures(P, list(P))
    out += _retries(rec, clean)
    if clean:                                        # clean tours, and TF1 via S6
        for why in (online_decisions_missing(rec), a7d_entries_missing(rec)):   # §5.1 (R3-67): never a silent pass
            if why:
                out.append(_f("5.3 A7d-drop", "NOT_CHECKABLE: " + why))
        drops = [a for a in _a7d_entries(rec) if a.get("result") == "drop"]
        if drops:
            out.append(_f("5.3 A7d-drop", f"A7d drop decision in a clean tour: {drops[:2]}"))
    if JUDGE_HANDOFF_POSE:
        out += handoff_pose_failures(rec)
    return out


def _phase_failures(P: dict, names: list, pfx: str = "") -> list[str]:
    """§5.3 support / contacts / penetration of the named phases of P (the record's phases)."""
    out = []
    for name in names:
        p = P.get(name)
        p = p if isinstance(p, dict) else {}
        if p.get("unsupported_steps") != 0:
            out.append(_f("5.3 support", f"{pfx}phase {name}: unsupported_steps = {p.get('unsupported_steps')}"))
        for k in CONTACT_KEYS:
            if p.get(k) != 0:
                out.append(_f("5.3 contacts", f"{pfx}phase {name}: {k} = {p.get(k)}"))
        pc = p.get("pen_cubie")
        if not _num(pc) or pc > PEN_CUBIE_MAX_MM:
            out.append(_f("5.3 penetration", f"{pfx}phase {name}: pen_cubie {pc} mm (limit {PEN_CUBIE_MAX_MM})"))
    return out


# ---- P-188 D-2 a: §5.3 on the operations before the fault op of a TF2-TF5 tour --------------------------------------
PREFAULT_FAULTS = tuple(k for k in FAULT_OP_KIND if k != "TF1")   # TF2-TF5 (TF1: §5.3 on the whole tour via S6)


def fault_op_phase_suffix(rec: dict) -> str | None:
    """The phase-name suffix of the fault op (seq_tour: handoff k -> "<k>" as in Z_k / H1_k#2; turn -> its turn-log tag
    as in Z_t2 / TURN_t2), or None (fault op not an integer plan index, not a handoff or turn, or no turn log)."""
    f = rec.get("fault") if isinstance(rec.get("fault"), dict) else {}
    fop, kinds = f.get("op"), op_kinds(rec)
    if not _int(fop) or not 0 <= fop < len(kinds):
        return None
    if kinds[fop] in ("b_receive", "a_receive"):
        return str(handoff_numbers(rec)[fop])
    if kinds[fop] == "turn":
        return next((tag for i, _, tag, _ in turn_entries(rec) if i == fop), None)
    return None


def prefault_phase_names(rec: dict) -> tuple[list[str] | None, str | None]:
    """(names, None): the phases recorded before the fault op's first phase (the record keeps phases in execution
    order, so these are the phases of the start (H0) and of the ops with an index below the fault op, carries
    included); or (None, why) when they cannot be delimited (never a silent pass)."""
    P = rec.get("phases")
    if not isinstance(P, dict) or not P:
        return None, "phases not recorded"
    sfx = fault_op_phase_suffix(rec)
    if sfx is None:
        return None, "the fault op's phase suffix is not derivable (op index, op kind or turn log)"
    names = list(P)
    pat = r"[A-Za-z0-9]+_" + re.escape(sfx) + r"(#\d+)?"
    first = next((j for j, n in enumerate(names) if re.fullmatch(pat, str(n))), None)
    if first is None:
        return None, f"no phase of the fault op (suffix _{sfx}) recorded: the pre-fault phases cannot be delimited"
    return names[:first], None


def prefault_handoff_failures(rec: dict) -> list[str]:
    """P-188 D-2 a: §5.3 (clean-tour rules) for the operations whose op index is below the fault op of a TF2-TF5 tour:
    support / contacts / penetration in every phase before the fault op's first phase (prefault_phase_names); per
    handoff before the fault op the retry checks (attempts log == H1 phases, <= RETRY_MAX_HANDOFF, D4 (a): a retry
    must end in a passing attempt) and no A7d drop decision (an A7d drop counts unless it is attributed to the fault
    op's or a later handoff); handoff-pose (handoffs_judged_for_pose: the completed handoffs before the fault op). The
    tour-level retry bound and rec.retries stay with S2 (whole tour). The faulted op itself stays with S1-S6; later ops
    are not judged here. A fault op that is not an integer judges nothing here (fault-definition fails the record)."""
    f = rec.get("fault") if isinstance(rec.get("fault"), dict) else {}
    fop = f.get("op")
    if not _int(fop):
        return []
    out = []
    names, why = prefault_phase_names(rec)
    if names is None:
        out.append(_f("5.3 support", f"pre-fault ops NOT_CHECKABLE: {why}"))
    else:
        out += _phase_failures(rec["phases"], names, "pre-fault ")
    hk = handoff_numbers(rec)
    pre_ks = {k for i, k in hk.items() if i < fop}
    out += _retries(rec, clean=True, ks=pre_ks, pfx="pre-fault ")
    at_or_after = {str(k) for i, k in hk.items() if i >= fop}
    drops = [a for a in _a7d_entries(rec) if a.get("result") == "drop" and str(a.get("k")) not in at_or_after]
    if drops:
        out.append(_f("5.3 A7d-drop", f"pre-fault A7d drop decision before the fault op {fop}: {drops[:2]}"))
    if JUDGE_HANDOFF_POSE:
        out += handoff_pose_failures(rec)
    return out


# ---- D8: per-handoff pose change relative to the receiver (HD §6.4 signal 1; own implementation, see docstring) ----
def _pose_vec(x) -> list[float] | None:
    if not isinstance(x, (list, tuple)) or len(x) != 3 or not all(_num(v) for v in x):
        return None
    return [float(v) for v in x]


def _pose_rot(x) -> list[list[float]] | None:
    """A 3x3 rotation (nested lists) or None if not finite, not orthonormal within POSE_ORTHO_TOL or det <= 0."""
    if not isinstance(x, (list, tuple)) or len(x) != 3:
        return None
    rows = [_pose_vec(r) for r in x]
    if any(r is None for r in rows):
        return None
    for i in range(3):
        for j in range(3):
            if abs(sum(rows[i][m] * rows[j][m] for m in range(3)) - (1.0 if i == j else 0.0)) > POSE_ORTHO_TOL:
                return None
    a, b, c = rows
    det = (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
           + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return rows if det > 0 else None


def _rot_change_deg(R0, R1) -> float:
    """Angle of the relative rotation between two rotation matrices from the chordal distance:
    ||R1 - R0||_F = ||R1 R0^T - I||_F = 2 sqrt(2) sin(theta / 2)."""
    fro = math.sqrt(sum((R1[i][j] - R0[i][j]) ** 2 for i in range(3) for j in range(3)))
    return math.degrees(2.0 * math.asin(min(1.0, fro / (2.0 * math.sqrt(2.0)))))


def _phase_attempts(field: dict, base: str) -> list[tuple[int, str]]:
    """(attempt number, phase name) of base and base#n (seq_tour's retry suffix) present in the pose field."""
    out = []
    for name in field:
        m = re.fullmatch(re.escape(base) + r"(?:#(\d+))?", str(name))
        if m:
            out.append((int(m.group(1)) if m.group(1) else 1, str(name)))
    return sorted(out)


def handoffs_judged_for_pose(rec: dict) -> tuple[list[tuple[int, str]], str]:
    """(handoff number k, receiver) of every completed handoff op the D8 pose criterion applies to, and the rule used.
    Completed: op index < ops_completed. In a TF1 record every completed handoff, the pre-fault handoffs and the
    faulted one included (P-187 N-R3-1 b, extending P-186 (4); draft §5.3 / §5.5 S6 as revision 3 R3-20): the faulted
    handoff's retry count is judged by S1/S2 and its pose change on the successful retry, because
    handoff_pose_changes() starts the window at the end of the LAST close attempt (H2_k#n), so the failed attempt is
    outside it. In a TF2-TF5 record the completed handoffs whose op index is below the fault op (P-188 D-2 a): the
    faulted op is S1's, later ops are not judged under §5.3. Any other fault (an unknown id, or TF2-TF5 without an
    integer op index) selects no handoff (its record fails fault-definition)."""
    kinds = op_kinds(rec)
    oc = rec.get("ops_completed")
    n_done = oc if _int(oc) else len(kinds)
    hk = handoff_numbers(rec)
    fr = rec.get("fault")
    f = fr if isinstance(fr, dict) else {}
    fid, fop = f.get("id"), f.get("op")
    limit, rule = n_done, "every completed handoff"
    if fr is None:
        pass
    elif fid == "TF1":
        if _int(fop) and fop in hk:
            rule = (f"TF1 at op {fop}: every completed handoff, the faulted handoff k={hk[fop]} included, judged on "
                    "its last close attempt (N-R3-1 b)")
    elif fid in PREFAULT_FAULTS and _int(fop):
        limit = min(n_done, fop)
        rule = (f"{fid} at op {fop}: the completed handoffs before the fault op (P-188 D-2 a); the faulted op is "
                "judged by S1, later ops not under §5.3")
    else:
        limit, rule = 0, f"fault {fr!r:.80}: no handoff judged (not a registered fault with an integer op index)"
    out = [(k, "B" if kinds[i] == "b_receive" else "A") for i, k in sorted(hk.items()) if i < limit]
    return out, rule


def handoff_pose_changes(rec: dict) -> dict:
    """Per handoff: the core pose in the RECEIVER's gripper-base frame at the end of the receiver's last close attempt
    (B receives: H2_k / H2_k#n; A receives: R2_k / R2_k#n) and at the end of the settle (H6_k / R6_k), from the record
    field phase_end_core_pose. translation_mm = |p1 - p0|; rotation_deg = angle of R1 R0^T (chordal form). status:
    FAIL if an available component exceeds its limit; PASS only if both are available and within (<=); otherwise
    NOT_CHECKABLE (a missing or invalid entry is never a pass)."""
    field = rec.get(POSE_FIELD)
    hs, rule = handoffs_judged_for_pose(rec)
    out = {"rule": rule, "field_present": isinstance(field, dict), "handoffs": []}
    for k, recv in hs:
        pre = "H" if recv == "B" else "R"
        r = {"k": k, "receiver": recv, "close_phase": None, "settle_phase": None, "translation_mm": None,
             "rotation_deg": None, "problems": []}
        if not isinstance(field, dict):
            r["problems"].append(f"{POSE_FIELD} not recorded")
        else:
            close, settle = _phase_attempts(field, f"{pre}2_{k}"), _phase_attempts(field, f"{pre}6_{k}")
            if not close or not settle:
                r["problems"].append(f"no {pre}2_{k} / {pre}6_{k} entry in {POSE_FIELD}")
            else:
                r["close_phase"], r["settle_phase"] = close[-1][1], settle[-1][1]
                e0, e1 = field[r["close_phase"]], field[r["settle_phase"]]
                e0, e1 = (e0 if isinstance(e0, dict) else {}), (e1 if isinstance(e1, dict) else {})
                t0, t1 = e0.get("t"), e1.get("t")
                if not (_num(t0) and _num(t1) and t1 > t0):
                    r["problems"].append(f"phase-end times {t0} -> {t1} not increasing")
                s0 = e0.get(recv) if isinstance(e0.get(recv), dict) else {}
                s1 = e1.get(recv) if isinstance(e1.get(recv), dict) else {}
                p0, p1 = _pose_vec(s0.get("p_mm")), _pose_vec(s1.get("p_mm"))
                R0, R1 = _pose_rot(s0.get("R")), _pose_rot(s1.get("R"))
                if p0 is None or p1 is None:
                    r["problems"].append("core position in the receiver frame missing or not finite")
                else:
                    r["translation_mm"] = math.sqrt(sum((p1[i] - p0[i]) ** 2 for i in range(3)))
                if R0 is None or R1 is None:
                    r["problems"].append("core orientation in the receiver frame missing or not a rotation")
                else:
                    r["rotation_deg"] = _rot_change_deg(R0, R1)
        over = []
        if r["translation_mm"] is not None and r["translation_mm"] > HANDOFF_POSE_MAX_MM:
            over.append(f"translation {r['translation_mm']:.6g} mm > {HANDOFF_POSE_MAX_MM}")
        if r["rotation_deg"] is not None and r["rotation_deg"] > HANDOFF_POSE_MAX_DEG:
            over.append(f"rotation {r['rotation_deg']:.6g} deg > {HANDOFF_POSE_MAX_DEG}")
        r["status"] = "FAIL" if over else ("NOT_CHECKABLE" if r["problems"] else "PASS")
        r["problems"] = over + r["problems"]
        out["handoffs"].append(r)
    return out


def handoff_pose_failures(rec: dict) -> list[str]:
    """[5.3 handoff-pose] failures of every judged handoff (FAIL or NOT_CHECKABLE)."""
    out = []
    for h in handoff_pose_changes(rec)["handoffs"]:
        if h["status"] != "PASS":
            out.append(_f("5.3 handoff-pose", f"handoff {h['k']} (receiver {h['receiver']}, {h['close_phase']} -> "
                                              f"{h['settle_phase']}): {h['status']}: {'; '.join(h['problems'])}"))
    return out


def retry_counts(rec: dict) -> dict:
    """Per handoff k: retries from the H1_k phase names and from handoff_logs[k].attempts."""
    names = list((rec.get("phases") or {}).keys())
    HL = rec.get("handoff_logs") or {}
    per = {}
    for k in sorted(set(handoff_numbers(rec).values())):
        n_ph = sum(_phase_matches(n, f"H1_{k}") for n in names)
        hl = HL.get(str(k))
        att = (hl or {}).get("attempts") if isinstance(hl, dict) else None
        if hl is None and n_ph == 0:
            continue
        per[k] = {"from_phases": max(n_ph - 1, 0), "from_attempts": None if att is None else max(len(att) - 1, 0),
                  "last_attempt_ok": None if not att else _attempt_ok(att[-1])}
    return per


def _retries(rec: dict, clean: bool, ks: set | None = None, pfx: str = "") -> list[str]:
    """§5.3 retries. ks: only these handoff numbers, and no tour-level check (the pre-fault part of a TF2-TF5 tour,
    whose tour-level bound is S2's); None: every handoff and the tour-level checks."""
    out = []
    per = retry_counts(rec)
    tot = 0
    for k, v in per.items():
        if ks is not None and k not in ks:
            continue
        r = v["from_phases"]
        tot += r
        if v["from_attempts"] is not None and v["from_attempts"] != r:
            out.append(_f("5.3 retries", f"{pfx}handoff {k}: attempts log {v['from_attempts']} retries, H1 phases {r}"))
        if r > RETRY_MAX_HANDOFF:
            out.append(_f("5.3 retries", f"{pfx}handoff {k}: {r} retries > {RETRY_MAX_HANDOFF}"))
        if clean and r and (not CLEAN_RETRY_ALLOWED or v["last_attempt_ok"] is not True):
            out.append(_f("5.3 retries", f"{pfx}handoff {k}: retry in {'a clean tour' if ks is None else 'the pre-fault '
                                         'part of a fault tour'} not followed by a passing attempt"))
    if ks is not None:
        return out
    if tot > RETRY_MAX_TOUR:
        out.append(_f("5.3 retries", f"{tot} retries in the tour > {RETRY_MAX_TOUR}"))
    if rec.get("retries") != tot:
        out.append(_f("5.3 retries", f"rec.retries = {rec.get('retries')} != {tot} counted from H1 phases"))
    return out


# =====================================================================================================================
# §5.4 tour level (clean tours)
# =====================================================================================================================
def tour_clean(rec: dict, draw_seed: int | None = None, expected_moves: str | None = None) -> list[str]:
    """`draw_seed` / `expected_moves`: from the manifest when available; otherwise the record's plan_meta.seed."""
    out = []
    ops = rec.get("ops") or []
    kinds = op_kinds(rec)
    if rec.get("ops_completed") != len(ops) or not ops:
        out.append(_f("5.4 ops-completed", f"{rec.get('ops_completed')} of {len(ops)} planned operations"))
    if rec.get("handoffs_completed") != n_handoffs_in(kinds):
        out.append(_f("5.4 ops-completed", f"handoffs_completed {rec.get('handoffs_completed')} of "
                                           f"{n_handoffs_in(kinds)} planned"))
    if rec.get("safe_stop", "missing") is not None:
        out.append(_f("5.4 safe-stop", f"safe_stop = {rec.get('safe_stop', 'not recorded')}"))
    md = rec.get("missed_detections")
    if not isinstance(md, list) or md:
        out.append(_f("5.4 missed-detections", f"missed_detections = {md}"))
    out += sequence_and_final_state(rec, draw_seed, expected_moves)
    r = rec.get("residual_end_max_deg")
    if not _num(r) or r > RESIDUAL_END_MAX_DEG:
        out.append(_f("5.4 residual-end", f"residual_end_max_deg {r} (limit {RESIDUAL_END_MAX_DEG})"))
    return out


def expected_state(moves: str):
    return SOLVED.apply_all(parse(moves))


def sequence_and_final_state(rec: dict, draw_seed: int | None = None, expected_moves: str | None = None) -> list[str]:
    out = []
    moves = rec.get("moves")
    try:
        seq = parse(str(moves)) if moves is not None else None
    except (ValueError, IndexError):
        seq = None
    if not seq or len(seq) != MOVES_PER_TOUR:
        return [_f("5.4 sequence", f"moves {moves!r} is not a {MOVES_PER_TOUR}-move sequence")]
    s = to_string(seq)
    pm = rec.get("plan_meta") if isinstance(rec.get("plan_meta"), dict) else {}
    if "moves" in pm and _norm_seq(pm["moves"]) != s:
        out.append(_f("5.4 sequence", f"plan_meta.moves {pm['moves']!r} != moves {moves!r}"))
    if expected_moves is not None and _norm_seq(expected_moves) != s:
        out.append(_f("5.4 sequence", f"moves {moves!r} != manifest sequence {expected_moves!r}"))
    ds = draw_seed if draw_seed is not None else pm.get("seed")
    if not _int(ds):
        out.append(_f("5.4 sequence", "no sequence draw seed: random_scramble draw not recomputable"))
    else:
        drawn = to_string(random_scramble(MOVES_PER_TOUR, ds))
        if drawn != s:
            out.append(_f("5.4 sequence", f"random_scramble({MOVES_PER_TOUR}, {ds}) = {drawn!r} != moves {moves!r}"))
        seed = rec.get("seed")
        if _int(seed) and SCORED_SEED_RANGE[0] <= seed <= SCORED_SEED_RANGE[1]:
            d = ds - seed - DRAW_OFFSET
            if d < 0 or d % DRAW_REPLACEMENT_STEP:
                out.append(_f("5.4 sequence", f"draw seed {ds} != seed {seed} + {DRAW_OFFSET} + "
                                              f"{DRAW_REPLACEMENT_STEP} r"))
    planned = [_norm_move(m) for _, m in turn_op_moves(rec)]
    if planned != [str(m) for m in seq]:
        out.append(_f("5.4 sequence", f"plan turn ops {planned} != drawn sequence {s!r}"))
    # final state recomputed with cube_logic from the move string, and from the moves the oracle observed
    exp = expected_state(s)
    obs_moves = [((tl.get("move") or {}) if isinstance(tl.get("move"), dict) else {}).get("observed_move")
                 for _, _, _, tl in turn_entries(rec)]
    obs_norm = [_norm_move(m) for m in obs_moves]
    if any(m is None for m in obs_norm) or len(obs_norm) != len(seq):
        out.append(_f("5.4 final-state", f"observed moves {obs_moves} do not form a {MOVES_PER_TOUR}-move sequence"))
    else:
        got = SOLVED.apply_all(parse(" ".join(obs_norm)))
        if got.invariant_violations():
            out.append(_f("5.4 final-state", f"observed state not in the cube group: {got.invariant_violations()}"))
        if got != exp:
            out.append(_f("5.4 final-state", f"state from observed moves {' '.join(obs_norm)!r} != symbolic "
                                             f"application of {s!r}"))
    fin, why = observed_cube(rec, "final_observed_state")
    if fin is None:
        out.append(_f("5.4 final-state", why))
    elif fin != exp:
        out.append(_f("5.4 final-state", f"final_observed_state != symbolic application of {s!r} to the solved state"))
    if rec.get("state_valid_after") is not True:
        out.append(_f("5.4 final-state", f"state_valid_after = {rec.get('state_valid_after')}"))
    if rec.get("state_matches_expected") is not True:
        out.append(_f("5.4 final-state", f"physical state_matches_expected = {rec.get('state_matches_expected')}"))
    return out


def _norm_seq(s) -> str | None:
    try:
        return to_string(parse(str(s)))
    except (ValueError, IndexError):
        return None


# =====================================================================================================================
# §5.5 fault tours
# =====================================================================================================================
def fault_definition(rec: dict) -> list[str]:
    f = rec.get("fault")
    cid = "5.5 fault-definition"
    if not isinstance(f, dict) or f.get("id") not in FAULT_OP_KIND:
        return [_f(cid, f"unknown fault {f}")]
    kinds, op = op_kinds(rec), f.get("op")
    out = []
    if not _int(op) or not 0 <= op < len(kinds):
        return [_f(cid, f"fault op {op} outside the plan")]
    if kinds[op] != FAULT_OP_KIND[f["id"]] or f.get("op_kind") != FAULT_OP_KIND[f["id"]]:
        out.append(_f(cid, f"{f['id']} on op {op} kind {kinds[op]} (op_kind {f.get('op_kind')}), registered "
                           f"{FAULT_OP_KIND[f['id']]}"))
    if "turn" not in kinds[:op]:
        out.append(_f(cid, f"fault op {op} does not follow a turn (P-181)"))
    return out


def first_eligible_fault_op(rec: dict, fid: str) -> int | None:
    """P-183 D7: the first operation of the fault's kind after the first turn (reported; the trial list fixes it)."""
    kinds = op_kinds(rec)
    if "turn" not in kinds:
        return None
    t0 = kinds.index("turn")
    return next((i for i in range(t0 + 1, len(kinds)) if kinds[i] == FAULT_OP_KIND.get(fid)), None)


def fault_signals(rec: dict) -> tuple[list[dict], list[str]]:
    """analyze_faults' S1-S6 with its two ok_*-based checks replaced by raw recomputation."""
    AF = analyze_faults()
    sigs = [dict(s, checks=dict(s["checks"])) for s in (fn(rec) for fn in AF.SIGNALS)]
    ctx = AF.context(rec)
    tmap_moves = {i: mv for i, mv, _, _ in turn_entries(rec)}
    notes = []
    s1 = sigs[0]
    if "audit_confirms_turn_failed" in s1["checks"]:
        tag = ctx["fault_tag"]
        tl = (rec.get("turn_logs") or {}).get(tag) if tag is not None else None
        s1["checks"]["audit_confirms_turn_failed"] = (None if tl is None else
                                                     _audit_turn_failed(tl, tmap_moves.get(ctx["fault_op"])))
        s1["status"] = AF._status(s1["checks"])
        notes.append("S1 audit_confirms_turn_failed recomputed from raw values (observed move, turn error, drift)")
    s6 = sigs[5]
    if "later_turns_ok_all_and_oracle" in s6["checks"]:
        later = all_turns(rec, clean=True, after_op=ctx["fault_op"])
        del s6["checks"]["later_turns_ok_all_and_oracle"]
        s6["checks"]["later_turns_pass_5.2_raw"] = not later
        s6["raw_failures"] = later
        s6["status"] = AF._status(s6["checks"])
        notes.append("S6 later turns judged by §5.2 raw recomputation, not ok_all/ok_oracle")
    return sigs, notes


def tf5_last_contact_t(trace, t_from: float) -> float | None:
    """First trace time at or after t_from from which every fingertip force stays below TF5_CONTACT_N for
    TF5_CONTACT_GONE_S (P-185 (2)). `trace`: rows (sequence or 2-D array) in the D26 trace layout. Pure Python."""
    run_start = None
    for row in trace:
        t = float(row[TRACE_T_COL])
        if t < t_from:
            continue
        if max(float(row[c]) for c in TRACE_TIP_FORCE_COLS) < TF5_CONTACT_N:
            run_start = t if run_start is None else run_start
            if t - run_start >= TF5_CONTACT_GONE_S - TIME_EPS_S:
                return run_start
        else:
            run_start = None
    return None


def tf5_in_contact_at_end(trace, t_decision: float, t_loss: float) -> bool:
    """P-295: the cube still touches a fingertip at the end of the recording. True only if the last trace row is at or after
    the decision and the support loss and has a fingertip force >= TF5_CONTACT_N, and the recording is whole: every time
    and force is finite, it starts at or before the support loss, and no step is longer than TF5_TRACE_STEP_MAX_S (a hole
    could hide that the cube left the fingers). Used only when tf5_last_contact_t finds no last contact. Pure Python."""
    rows = [[float(r[c]) for c in (TRACE_T_COL, *TRACE_TIP_FORCE_COLS)] for r in trace]
    if not all(math.isfinite(x) for r in rows for x in r) or rows[0][0] > t_loss + TIME_EPS_S:
        return False
    if any(not 0 < b[0] - a[0] <= TF5_TRACE_STEP_MAX_S + TIME_EPS_S for a, b in zip(rows, rows[1:])):
        return False
    return rows[-1][0] >= max(t_decision, t_loss) - TIME_EPS_S and max(rows[-1][1:]) >= TF5_CONTACT_N


def _a7d_decision_at(rec: dict, k) -> dict | None:
    """The A7d drop decision (incl. P-184 (3) watch) at handoff k, the last if several."""
    drops = [a for a in _a7d_entries(rec) if str(a.get("k")) == str(k) and a.get("result") == "drop"]
    return drops[-1] if drops else None


def tf5_stop_rule(rec: dict) -> str | None:
    """The TF5 rule (TF5_EXPECTED_RESTATED["rules"]) named by the record's safe_stop reason, or None: "A7d" (branch
    (i), window or watch) or "A2/I1 failed (A separated)" (branch (ii), P-184 (2))."""
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    reason = str((ss or {}).get("reason") or "")
    if reason.startswith(TF5_A7D_REASON):
        return TF5_EXPECTED_RESTATED["rules"][0]
    if reason.startswith(TF5_A_SEPARATED_REASON[0]) and TF5_A_SEPARATED_REASON[1] in reason:
        return TF5_EXPECTED_RESTATED["rules"][1]
    return None


def _a2i1_failure_at(rec: dict, k) -> dict | None:
    """The last failing A2/I1 online decision of B's close at handoff k (phase H2_k or H2_k#n): branch (ii)'s
    decision (as analyze_faults.decision_time)."""
    fails = [o for o in rec.get("online_decisions") or [] if isinstance(o, dict) and o.get("rule") in ("A2", "I1")
             and o.get("ok") is False and _phase_matches(str(o.get("phase")), f"H2_{k}")]
    return fails[-1] if fails else None


def tf5_latency(rec: dict, trace=None) -> dict:
    """P-185 (2), P-187 #10 a: judged latency = t_decision of whichever TF5 rule stopped the tour - last-contact time
    (searched from first_unsupported_t); pass if <= TF5_MAX_LATENCY_S (a decision before last contact passes). The
    decision: branch (i) the A7d drop decision's t_decision at the faulted handoff; branch (ii) the last failing A2/I1
    online decision at H2_k / H2_k#n (its t). Reported: t_decision - first_unsupported_t. status PASS / FAIL /
    NOT_CHECKABLE (tour not stopped by a TF5 rule, missing decision, first_unsupported_t, trace or last contact).
    P-295 (user, 2026-12-30, made after D45 trial A11 was seen): no last contact, but the cube still touches a fingertip
    at the end of the recording (tf5_in_contact_at_end) -> PASS without a latency, "in_contact_at_end" true: the decision
    came before the contact ended. Wherever a last contact exists, the 0.2 s decide as before."""
    f = rec.get("fault") if isinstance(rec.get("fault"), dict) else {}
    k = handoff_numbers(rec).get(f.get("op")) if _int(f.get("op")) else None
    rule = tf5_stop_rule(rec)
    if rule == TF5_EXPECTED_RESTATED["rules"][1]:
        a = _a2i1_failure_at(rec, k) if k is not None else None
        td = a.get("t") if a else None
    else:
        a = _a7d_decision_at(rec, k) if k is not None else None
        td = a.get("t_decision") if a else None
    fu = rec.get("first_unsupported_t")
    out = {"status": "NOT_CHECKABLE", "stop_rule": rule, "fault_handoff_k": k, "t_decision": td,
           "first_unsupported_t": fu, "t_last_contact": None, "latency_last_contact_s": None, "in_contact_at_end": None,
           "limit_s": TF5_MAX_LATENCY_S, "problems": []}
    if rule is None:
        ss = rec.get("safe_stop")
        out["problems"].append(f"the tour was not stopped by a TF5 rule {list(TF5_EXPECTED_RESTATED['rules'])} "
                               f"(safe_stop {ss!r:.120}): no decision to judge")
        td = out["t_decision"] = None
    elif not _num(td):
        out["problems"].append(f"no A7d drop decision with t_decision at the faulted handoff k={k}"
                               if rule == TF5_EXPECTED_RESTATED["rules"][0] else
                               f"no failing A2/I1 online decision with t at H2_{k} (branch (ii))")
    if not _num(fu):
        out["problems"].append(f"first_unsupported_t = {fu}: no start for the last-contact search")
    if trace is None or len(trace) == 0:
        out["problems"].append("trace missing: last-contact time not computable")
    if _num(td) and _num(fu):
        out["latency_first_unsupported_s (reported)"] = td - fu
    if _num(fu) and trace is not None and len(trace):
        tl = tf5_last_contact_t(trace, fu)
        out["t_last_contact"] = tl
        if tl is None:
            out["in_contact_at_end"] = _num(td) and tf5_in_contact_at_end(trace, td, fu)
            if out["in_contact_at_end"]:                    # P-295
                out["status"] = "PASS"
            else:
                out["problems"].append(f"no last-contact time after first_unsupported_t (fingertip forces never all < "
                                       f"{TF5_CONTACT_N} N for {TF5_CONTACT_GONE_S} s), and not P-295 (whole recording, "
                                       "decision inside it, a fingertip force at its last sample)")
        elif _num(td):
            lat = td - tl
            out["latency_last_contact_s"] = lat
            out["status"] = "PASS" if lat <= TF5_MAX_LATENCY_S + TIME_EPS_S else "FAIL"
    return out


def fault_criteria(rec: dict, draw_seed: int | None = None, expected_moves: str | None = None,
                   trace=None) -> list[str]:
    """`trace`: the record's trace rows (needed for TF5's judged latency; its absence fails a TF5 record)."""
    out = fault_definition(rec)
    fid = (rec.get("fault") or {}).get("id") if isinstance(rec.get("fault"), dict) else None
    if out and fid not in FAULT_OP_KIND:
        return out
    if not _int(rec["fault"].get("op")):       # fault-definition has failed the record; analyze_faults' signals
        return out                             # need an integer op index (a string op raised there)
    if fid == "TF5":
        lat = tf5_latency(rec, trace)
        if lat["status"] == "FAIL":
            out.append(_f("5.5 TF5-latency", f"{lat['stop_rule']} decision {lat['latency_last_contact_s']:.4f} s "
                                             f"after last contact > {TF5_MAX_LATENCY_S} s"))
        elif lat["status"] != "PASS":
            out.append(_f("5.5 TF5-latency", "NOT_CHECKABLE: " + "; ".join(lat["problems"])))
    sigs, _ = fault_signals(rec)
    for s in sigs:
        if s["status"] in ("FAIL", "NOT_CHECKABLE"):
            bad = [k for k, v in s["checks"].items() if v is not True]
            out.append(_f(f"5.5 S{s['signal']}", f"{s['status']}: {bad}"))
        for x in s.get("raw_failures", []):
            out.append(_f(f"5.5 S{s['signal']}", x))
    # penetration judged in fault tours (draft §5.5; analyze_faults reports it only)
    for name, p in (rec.get("phases") or {}).items():
        pc = (p or {}).get("pen_cubie")
        if not _num(pc) or pc > PEN_CUBIE_MAX_MM:
            out.append(_f("5.5 penetration", f"phase {name}: pen_cubie {pc} mm (limit {PEN_CUBIE_MAX_MM})"))
    for _, mv, tag, tl in turn_entries(rec):
        pc = (tl.get("move") or {}).get("pen_cubie_mm") if isinstance(tl.get("move"), dict) else None
        if not _num(pc) or pc > PEN_CUBIE_MAX_MM:
            out.append(_f("5.5 penetration", f"{tag} {mv}: pen_cubie_mm {pc} (limit {PEN_CUBIE_MAX_MM})"))
    if fid == "TF1":            # S6: the rest of the tour passes every §5.3 and §5.4 criterion
        out += [x.replace("[5.", "[5.5 S6 / 5.", 1) for x in handoff_criteria(rec, clean=True)]
        out += [x.replace("[5.", "[5.5 S6 / 5.", 1) for x in tour_clean(rec, draw_seed, expected_moves)]
    if FAULT_PREFAULT_TURNS_JUDGED:    # P-187 #9 a: the turns before the fault op, as in a clean tour (§5.2)
        out += prefault_turn_failures(rec)
    if FAULT_PREFAULT_HANDOFFS_JUDGED and fid in PREFAULT_FAULTS:   # P-188 D-2 a: the ops before the fault op (§5.3)
        out += prefault_handoff_failures(rec)
    return out


def prefault_turn_failures(rec: dict) -> list[str]:
    """§5.2 (clean-tour rules, incl. the guard and the per-turn state) for the turns whose op index is below the fault
    op. A fault op that is not an integer judges no turn here (fault-definition already fails the record)."""
    f = rec.get("fault") if isinstance(rec.get("fault"), dict) else {}
    fop = f.get("op") if _int(f.get("op")) else 0
    return all_turns(rec, clean=True, before_op=fop)


# =====================================================================================================================
# one record
# =====================================================================================================================
def evaluate_record(rec, draw_seed: int | None = None, expected_moves: str | None = None, trace=None,
                    trace_phases=None, carries: dict | None = None, aim_angles: dict | None = None,
                    exp: str | None = None) -> dict:
    """{'kind', 'pass', 'failures', 'info'}. kind: 'clean' or the fault id. `trace`: the record's trace rows (the
    ledgered trace array; required for TF5's judged latency, §5.5); `trace_phases`: its phase-name list (the npz
    "phases"), for the reported carry values of clean and TF1 records; `carries`: carry_report() already computed
    (the verdict driver computes it while loading the trace and does not keep clean traces in memory)."""
    if not isinstance(rec, dict):
        return {"kind": None, "pass": False, "failures": [_f("5.6 parse", "record is not a JSON object")], "info": {}}
    f = rec.get("fault")
    fid = f.get("id") if isinstance(f, dict) else None
    kind = "clean" if f is None else (fid or "unknown-fault")
    failures = integrity(rec) + thresholds_in_force(rec, aim_angles, exp)
    info: dict = {"seed": rec.get("seed"), "hold": rec.get("hold"), "moves": rec.get("moves")}
    if rec.get("void") or any(rec.get(k) for k in ("harness_exception", "harness_error", "aborted")):
        return {"kind": kind, "pass": False, "failures": failures, "info": info}
    if kind == "clean":
        failures += all_turns(rec, clean=True) + handoff_criteria(rec, clean=True)
        failures += tour_clean(rec, draw_seed, expected_moves)
        info["retries_possible_false_alarms"] = {k: v["from_phases"] for k, v in retry_counts(rec).items()
                                                 if v["from_phases"]}
    else:
        failures += fault_criteria(rec, draw_seed, expected_moves, trace)
        if fid == "TF5":
            info["tf5_latency"] = tf5_latency(rec, trace)
        if fid in FAULT_OP_KIND:
            info["d7_first_eligible_op"] = first_eligible_fault_op(rec, fid)
            info["fault_op"] = f.get("op")
            if not FAULT_PREFAULT_TURNS_JUDGED:
                info["prefault_turn_5.2_failures (reported only; FAULT_PREFAULT_TURNS_JUDGED off)"] = \
                    prefault_turn_failures(rec)
            if fid in PREFAULT_FAULTS and not FAULT_PREFAULT_HANDOFFS_JUDGED:
                info["prefault_handoff_5.3_failures (reported only; FAULT_PREFAULT_HANDOFFS_JUDGED off)"] = \
                    prefault_handoff_failures(rec)
    if kind == "clean" or fid in FAULT_OP_KIND:          # the records §5.3 applies to (clean; TF1 via S6; TF2-TF5
        hp = handoff_pose_changes(rec)                   # before the fault op, P-188 D-2 a)
        judged = bool(JUDGE_HANDOFF_POSE) and (fid not in PREFAULT_FAULTS or bool(FAULT_PREFAULT_HANDOFFS_JUDGED))
        info["handoff_pose"] = {"judged": judged, "rule": hp["rule"],
                                "handoffs": [{x: h[x] for x in ("k", "receiver", "translation_mm", "rotation_deg",
                                                                "status")} for h in hp["handoffs"]]}
    if kind == "clean" or fid == "TF1":                  # carries reported for clean and TF1 records (N-R3-2 A)
        info["carries"] = carries if carries is not None else carry_report(rec, trace, trace_phases)
    info["stages"] = _stage_summary(rec)
    return {"kind": kind, "pass": not failures, "failures": failures, "info": info}


def _stage_summary(rec: dict) -> dict:
    """D8: segment totals are reported only."""
    out: dict = {}
    for s in rec.get("stages") or []:
        v = s.get("core_in_holder_minus_nominal_mm")
        if isinstance(v, list) and all(_num(x) for x in v):
            h = str(s.get("holder"))
            out[h] = max(out.get(h, 0.0), math.sqrt(sum(x * x for x in v)))
    return {"core_in_holder_minus_nominal_max_mm (reported)": out}


# =====================================================================================================================
# §5.3 carries: reported only, with a pre-registered RCA trigger (P-187 N-R3-2 A; revision 3 R3-21, R3-22, R3-42).
# The definitions are D32's (experiments/D32_carry_slip/carry_slip.py analyse_record; D31 ledger.py finding 5), re-
# implemented here in pure Python so that the verdict loads no D32 code (tests/test_g4_criteria.py runs carry_slip.py
# on the same synthetic record and trace and checks that both give the same values). Never part of pass/fail.
# =====================================================================================================================
def _base_phase(name) -> str:
    return str(name).split("#", 1)[0]


def _dist3(p, q) -> float:
    return math.sqrt(sum((p[i] - q[i]) ** 2 for i in range(3)))


def carry_trace_columns(trace, phase_names) -> tuple[dict | None, list[str]]:
    """({"t", "fB" (max |B1|, |B2| tip force), "P" (core in A's frame, mm), "order", "span"}, []) or (None, problems).
    order / span: the trace's phase runs, phase order by first sample and {name: (first row, last row)}; a name that
    is re-entered extends its span (as carry_slip.load_trace)."""
    if trace is None or len(trace) == 0:
        return None, ["trace missing"]
    if phase_names is None:
        return None, ["trace phase-name list missing"]
    names = [str(x) for x in phase_names]
    need = max(TRACE_T_COL, TRACE_PHASE_COL, *TRACE_B_TIP_FORCE_COLS, *TRACE_CORE_IN_A_COLS) + 1
    t, idx, fb, P = [], [], [], []
    try:
        for row in trace:
            if len(row) < need:
                return None, [f"trace rows have {len(row)} columns; the carry values need {need}"]
            t.append(float(row[TRACE_T_COL]))
            idx.append(int(float(row[TRACE_PHASE_COL])))
            fb.append(max(abs(float(row[c])) for c in TRACE_B_TIP_FORCE_COLS))
            P.append(tuple(float(row[c]) for c in TRACE_CORE_IN_A_COLS))
    except (TypeError, ValueError, OverflowError) as e:
        return None, [f"trace not readable as numbers ({type(e).__name__}: {e})"]
    if not all(0 <= i < len(names) for i in idx):
        return None, [f"trace phase index outside the {len(names)} phase names"]
    if not all(math.isfinite(x) for x in t) or not all(math.isfinite(x) for p in P for x in p):
        return None, ["trace time or core position not finite"]
    order, span, a, n = [], {}, 0, len(t)
    for j in range(1, n + 1):
        if j == n or idx[j] != idx[a]:
            nm = names[idx[a]]
            if nm in span:
                span[nm] = (span[nm][0], j - 1)
            else:
                span[nm] = (a, j - 1)
                order.append(nm)
            a = j
    return {"t": t, "fB": fb, "P": P, "order": order, "span": span}, []


def carry_report(rec: dict, trace=None, phase_names=None) -> dict:
    """Per carry (C1_park, then C2_carry / C3_unpark): d31_mm = max over the carry's samples of |p_A(t) - p_A(first
    sample of C1_park)|; end_vec_mm / end_mm at its last sample; rotation_deg / translation_mm of the core in A's frame
    from phase_end_core_pose (end of the phase before C1_park to the end of the carry's last phase);
    post_carry_static_drift_mm = |p_A(last sample before B's first fingertip contact, |B1| or |B2| > 0.5 N, or before
    the next carry) - p_A(last sample of the carry)|, with the window's length and what ended it; rca_required = that
    drift > CARRY_RCA_TRIGGER_MM (None when there is no sample in the window). Holding segments of A that contain
    carries (from the start or the end of A's close R2_k / R2_k#n to the last sample before A's release H4_k): net_mm,
    max_mm. status OK, or NOT_COMPUTABLE (trace, phase names or columns missing). Reported only."""
    out = {"status": "NOT_COMPUTABLE", "rca_trigger_mm": CARRY_RCA_TRIGGER_MM, "rca_required": False, "carries": [],
           "segments": [], "problems": []}
    tc, probs = carry_trace_columns(trace, phase_names)
    if tc is None:
        out["problems"] = probs
        return out
    t, fb, P, order, span = tc["t"], tc["fB"], tc["P"], tc["order"], tc["span"]
    n = len(t)
    groups, cur = [], None
    for nm in order:
        b = _base_phase(nm)
        if b == CARRY_PHASES[0]:
            cur = [nm]
            groups.append(cur)
        elif b in CARRY_PHASES[1:] and cur is not None:
            cur.append(nm)
        else:
            cur = None
    done = rec.get("ops_completed")
    if isinstance(done, int) and not isinstance(done, bool) and isinstance(rec.get("ops"), list):
        n_done = sum(1 for o in rec["ops"][:done] if str(o).split(":")[0] == "carry")
        if len(groups) < n_done:                     # scored-run rehearsal SR-5: never "0 carries" for executed carries
            out["problems"] = [f"the trace has {len(groups)} carry phase group(s) for {n_done} completed carry op(s)"]
            return out
    pose = rec.get(POSE_FIELD) if isinstance(rec.get(POSE_FIELD), dict) else {}
    for n_c, phs in enumerate(groups, start=1):
        c1 = phs[0]
        a0, last = span[c1][0], span[phs[-1]][1]
        p0 = P[a0]
        dn = [_dist3(P[i], p0) for p in phs for i in range(span[p][0], span[p][1] + 1)]
        row = {"carry": n_c, "phases": list(phs), "has_C2_carry": any(_base_phase(p) == CARRY_PHASES[1] for p in phs),
               "d31_mm": max(dn), "end_vec_mm": [P[last][i] - p0[i] for i in range(3)], "end_mm": _dist3(P[last], p0),
               "rotation_deg": None, "translation_mm": None, "post_carry_static_drift_mm": None,
               "post_window_s": None, "post_window_ended_by": None, "rca_required": None, "problems": []}
        nxt = order[order.index(phs[-1]) + 1:]
        bt = next((i for i in range(last + 1, n) if fb[i] > CARRY_B_TOUCH_N), None)
        nc = [span[p][0] for p in nxt if _base_phase(p) == CARRY_PHASES[0]]
        stop = min([bt if bt is not None else n] + nc)
        if stop > last + 1:
            v = _dist3(P[stop - 1], P[last])
            row.update(post_carry_static_drift_mm=v, post_window_s=t[stop - 1] - t[last],
                       post_window_ended_by=("next carry" if nc and stop == nc[0] else
                                             "B touch" if bt is not None else "record end"),
                       rca_required=v > CARRY_RCA_TRIGGER_MM)
        else:
            row["problems"].append("no trace sample between the end of the carry and B's first fingertip contact")
        k0 = order.index(c1)
        prev = order[k0 - 1] if k0 > 0 else None
        e0 = pose.get(prev) if prev is not None and isinstance(pose.get(prev), dict) else None
        e1 = pose.get(phs[-1]) if isinstance(pose.get(phs[-1]), dict) else None
        sA0 = (e0 or {}).get("A") if isinstance((e0 or {}).get("A"), dict) else {}
        sA1 = (e1 or {}).get("A") if isinstance((e1 or {}).get("A"), dict) else {}
        R0, R1 = _pose_rot(sA0.get("R")), _pose_rot(sA1.get("R"))
        q0, q1 = _pose_vec(sA0.get("p_mm")), _pose_vec(sA1.get("p_mm"))
        if R0 is not None and R1 is not None:
            row["rotation_deg"] = _rot_change_deg(R0, R1)
        if q0 is not None and q1 is not None:
            row["translation_mm"] = _dist3(q1, q0)
        out["carries"].append(row)
    bounds = [0] + [span[p][1] for p in order if re.fullmatch(r"R2_\d+(#\d+)?", p)]
    rel = [span[p][0] for p in order if re.fullmatch(r"H4_\d+", _base_phase(p))]
    for s0 in sorted(set(bounds)):
        ends = [r for r in rel if r > s0]
        e = (ends[0] - 1) if ends else n - 1
        cs = [r["carry"] for r in out["carries"] if s0 <= span[r["phases"][0]][0] <= e]
        if not cs:
            continue
        d = [_dist3(P[i], P[s0]) for i in range(s0, e + 1)]
        out["segments"].append({"start_t": t[s0], "end_t": t[e], "carries": cs, "net_mm": d[-1], "max_mm": max(d)})
    out["status"] = "OK"
    out["rca_required"] = any(r["rca_required"] for r in out["carries"])
    return out


CARRY_ROW_KEYS = ("carry", "d31_mm", "end_mm", "rotation_deg", "post_carry_static_drift_mm", "post_window_s",
                  "post_window_ended_by", "rca_required")


def carry_summary(results: dict) -> dict:
    """Over evaluate_record results ({trial id: result}) that carry info["carries"] (clean and TF1 records): every
    carry's values, the maxima, the RCA trips (post-carry static drift > CARRY_RCA_TRIGGER_MM; each requires a trace RCA
    reported with the result before any G4 claim) and what could not be computed. Reported only: the status of the
    verdict does not depend on it."""
    per, trips, nc, segs = {}, [], [], []
    for tid, r in results.items():
        c = (r.get("info") or {}).get("carries")
        if c is None:
            continue
        if c.get("status") != "OK":
            nc.append({"trial": tid, "problems": c.get("problems")})
            continue
        per[tid] = [{k: row[k] for k in CARRY_ROW_KEYS} for row in c["carries"]]
        segs += [dict(s, trial=tid) for s in c["segments"]]
        for row in c["carries"]:
            if row["rca_required"]:
                trips.append({"trial": tid, "carry": row["carry"],
                              "post_carry_static_drift_mm": row["post_carry_static_drift_mm"],
                              "window_ended_by": row["post_window_ended_by"]})
            elif row["rca_required"] is None:
                nc.append({"trial": tid, "carry": row["carry"], "problems": row["problems"]})
    rows = [row for v in per.values() for row in v]

    def mx(vals):
        vals = [v for v in vals if v is not None]
        return max(vals) if vals else None
    return {"reported_only": True,
            "rule": (f"P-187 N-R3-2 A: carry displacement reported only; a post-carry static drift > "
                     f"{CARRY_RCA_TRIGGER_MM} mm (end of the carry to B's first fingertip contact) requires a trace "
                     "RCA reported with the result before any G4 claim; the verdict does not change"),
            "rca_trigger_mm": CARRY_RCA_TRIGGER_MM, "n_records": len(per), "n_carries": len(rows),
            "max_d31_mm": mx(r["d31_mm"] for r in rows), "max_end_mm": mx(r["end_mm"] for r in rows),
            "max_rotation_deg": mx(r["rotation_deg"] for r in rows),
            "max_post_carry_static_drift_mm": mx(r["post_carry_static_drift_mm"] for r in rows),
            "max_segment_net_mm": mx(s["net_mm"] for s in segs), "max_segment_max_mm": mx(s["max_mm"] for s in segs),
            "rca_required": trips, "not_computable": nc, "per_record": per}


# =====================================================================================================================
# §5.6 verdict over a list of records
# =====================================================================================================================
def cp_upper(k: int, n: int, conf: float = CP_CONFIDENCE) -> float:
    """One-sided exact (Clopper-Pearson) upper bound on a binomial rate: the p with P(X <= k | n, p) = 1 - conf."""
    if n <= 0:
        raise ValueError("n must be positive")
    if k >= n:
        return 1.0
    alpha = 1.0 - conf
    if k == 0:
        return 1.0 - alpha ** (1.0 / n)

    def cdf(p):
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if cdf(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def hold_counts(holds) -> dict:
    """Report only (P-NEW-B; round-3 review m1): the count of each hold in SCORED_HOLDS, then of every other hold value
    seen (under its own key, sorted), so a record whose hold is not a scored hold is shown, never dropped or folded into
    a scored hold. Never part of pass/fail (the scored-list rules R3/R4 refuse such a list before the run)."""
    holds = list(holds)
    out = {h: holds.count(h) for h in SCORED_HOLDS}
    for h in sorted({h for h in holds if h not in SCORED_HOLDS}, key=str):
        out[str(h)] = holds.count(h)
    return out


def record_block(rec) -> str | None:
    """The block the record's own `fault` belongs to (clean -> G4-1)."""
    if not isinstance(rec, dict):
        return None
    f = rec.get("fault")
    if f is None:
        return "G4-1"
    return FAULT_BLOCK.get(f.get("id")) if isinstance(f, dict) else None


def criterion_id(failure: str) -> str:
    return failure.split("]", 1)[0].lstrip("[")


def _section_rank(cid: str) -> int:
    """Position of a criterion id's section in FAILURE_REASON_SECTIONS (5.1 ... 5.5, 8); other sections (5.6) last."""
    sec = cid.split(" ", 1)[0]
    return FAILURE_REASON_SECTIONS.index(sec) if sec in FAILURE_REASON_SECTIONS else len(FAILURE_REASON_SECTIONS)


def first_failing_criterion(failures: list[str]) -> str | None:
    """P-187 #8 a / FRP Q2: the first failing criterion id in section order 5.1 -> 5.2 -> 5.3 -> 5.4 -> 5.5 -> 8;
    within a section, in the order of the §5.x text (CRITERION_ORDER; P-188 F-order a); equal ranks in list order;
    list order within a section if any failing id is not in CRITERION_ORDER (an id another gate adds)."""
    ids = [criterion_id(f) for f in failures]
    known = all(c.split(" / ")[0] in _CRITERION_RANK for c in ids)
    rank = lambda c: (_section_rank(c), _CRITERION_RANK[c.split(" / ")[0]] if known else 0)  # noqa: E731
    return min(ids, key=rank) if ids else None      # min() keeps the first of equal rank


def failure_reason(failures: list[str], table=None):
    """§7.1 (P-187 #8 a): the reason of a failing record from FAILURE_REASON_TABLE (or `table`): the first failing
    criterion id (first_failing_criterion) mapped by the first row, in registered order, whose regex fully matches it;
    for a clean tour that ended in an online SAFE_STOP, the first failing criterion after the stop's consequences, or the
    stop rule (reason_detail; G4_REASON_MAPPING_PROPOSAL); None if no row matches it or nothing failed. Report only.
    Raises ValueError while the table is undecided."""
    d = reason_detail(failures, table)
    return None if d is None else d["reason"]


def stop_reason_of(failures: list[str]) -> str | None:
    """safe_stop.reason of a clean tour that stopped online, read from its plain "5.4 safe-stop" failure (the record's
    safe_stop dict as written by tour_clean); None if there is none or it shows no reason."""
    for f in failures:
        if f.startswith("[5.4 safe-stop]"):
            m = _SAFE_STOP_REASON.search(f)
            if m:
                return m.group(1) if m.group(1) is not None else m.group(2)
    return None


def _sub_label(cid: str, failures: list[str]) -> str | None:
    """Report-only finer name of the reason (G6 g6_reasons sub-labels; no taxonomy label is added)."""
    same = [f for f in failures if criterion_id(f) == cid]
    if cid == "5.3 support":
        return "carry_drop" if any(_CARRY_PHASE_FAILURE.search(f) for f in same) else "support"
    if cid.endswith("contacts"):
        m = next((m for m in (_CONTACT_KEY.search(f) for f in same) if m), None)
        return m.group(1) if m else "contacts"
    return {"5.3 A7d-drop": "a7d_drop", "5.3 retries": "retries", "5.3 handoff-pose": "handoff_pose"}.get(cid)


# Part D of the stopped-clean-tour reason (P-204 (3); docs/G4_REASON_MAPPING_PROPOSAL.md RM-5; report only): these stop
# rules name the reason (STOP_REASON_TABLE) even when other failures remain, unless a 5.1 failure other than the stop's
# own remains (it stays first, as for every stop rule); G6 g6_reasons.py M6e. An unregistered stop rule keeps the first
# failing criterion of the whole list (OTHER for the stop's own "5.1 ops-recorded"), even when other failures remain;
# G6 M6z. Placed here, below every criteria.py line that G6 cites (g4_reason_mode.CRITERIA_LINE_AFTER_P202_2).
STOP_RULES_NAMED_FIRST = ("jam_stop",)


def reason_detail(failures: list[str], table=None) -> dict | None:
    """How the reason of a failing record is chosen (report only): {"reason", "criterion" (the id mapped, None for a
    stop rule), "from", "stop_reason", "sub_label"}; None if nothing failed. Raises ValueError while the table is
    undecided. The first failing criterion (first_failing_criterion) is not changed by the SAFE_STOP rule."""
    rows = FAILURE_REASON_TABLE if table is None else table
    if rows is None:
        raise ValueError("FAILURE_REASON_TABLE is undecided (brief #8)")
    if first_failing_criterion(failures) is None:
        return None
    stop = stop_reason_of(failures)
    use, src = failures, "first failing criterion"
    if stop is not None:
        head = stop.split("+")[0]
        row = next((r for r in STOP_REASON_TABLE if re.fullmatch(r[0], head)), None)
        rest = [f for f in failures if not f.startswith(STOP_CONSEQUENCES)]
        if row is not None and (not rest or (head in STOP_RULES_NAMED_FIRST
                                             and first_failing_criterion(rest).split(" ", 1)[0] != "5.1")):
            return {"reason": row[1], "criterion": None, "from": "stop rule", "stop_reason": stop, "sub_label": row[2]}
        if row is not None:                 # registered: part A; unregistered: the whole list (part D, G6 M6z)
            use, src = rest, "first failing criterion after the stop's consequences"
    cid = first_failing_criterion(use)
    reason = next((r for pattern, r in rows if re.fullmatch(pattern, cid)), None)
    return {"reason": reason, "criterion": cid, "from": src, "stop_reason": stop, "sub_label": _sub_label(cid, use)}


def block_of(entry: dict) -> str | None:
    if entry.get("block"):
        return entry["block"]
    rec = entry.get("record")
    if not isinstance(rec, dict):
        return None
    f = rec.get("fault")
    if f is None:
        return "G4-1"
    return FAULT_BLOCK.get(f.get("id")) if isinstance(f, dict) else None


TURN_MAX_KEYS = ("turn_error_deg", "nontarget_drift_deg", "pen_cubie_mm", "pen_pad_mm", "core_slip_mm", "core_rot_deg",
                 "rollback_rot_deg", "ft_tau_z_max_Nm", "max_tool_torque_on_layer_Nm", "grasp_err_mm",
                 "armB_track_err_mm", "j7_lag_max_deg")


def aggregate(entries: list[dict], integrity_problems: list[str] | None = None, n_starts: int | None = None,
              excluded: int | None = None, compile_failures: int | None = None, n_draws: int | None = None) -> dict:
    """entries: one dict per manifest trial: {'id', 'record' (dict, or None if no record, or a non-dict if it did not
    parse), optional 'block' (G4-1..G4-6), 'scored' (default True), 'draw_seed', 'moves', 'trace' (the record's
    trace rows; required for TF5), 'trace_phases' (the trace's phase names) or 'carries' (carry_report() already
    computed; clean and TF1 records, reported only)}.
    integrity_problems: the run-integrity findings of §5.6 / §7.4 (manifest, ledger, files, hashes, metadata), computed
    elsewhere; any makes the run INVALID."""
    problems = list(integrity_problems or [])
    results, missing = {}, []
    for e in entries:
        tid = str(e.get("id"))
        rec = e.get("record")
        if rec is None:
            missing.append(tid)
            continue
        if not isinstance(rec, dict):
            problems.append(f"record {tid} does not parse")
            continue
        r = evaluate_record(rec, e.get("draw_seed"), e.get("moves"), e.get("trace"), e.get("trace_phases"),
                            e.get("carries"), e.get("aim_angles"), e.get("exp"))
        r["block"] = block_of(e)
        r["scored"] = e.get("scored", True)
        # §7.3 against §5.6: a program error after the first step is a failing record, not a broken run. The tour returned
        # nothing, so the record has no fault field to compare; it is counted in its registered block and can never pass
        # (5.1 harness). A record that does carry a fault field is compared as before (user decision, Y3a).
        crashed = isinstance(rec.get("harness_exception"), str) and rec["harness_exception"] != "" and "fault" not in rec
        if e.get("block") and record_block(rec) != e["block"] and not crashed:       # pre-review B2: never judged as another kind
            problems.append(f"record {tid}: registered block {e['block']} but the record's fault "
                            f"{rec.get('fault')!r} belongs to {record_block(rec)}")
        if STORED_PASS_RULE not in (None,) + STORED_PASS_RULES:
            raise ValueError(f"STORED_PASS_RULE {STORED_PASS_RULE!r} not in {STORED_PASS_RULES}")
        if "pass" in rec and STORED_PASS_RULE == "invalid_if_present":
            problems.append(f"record {tid}: carries a stored pass ({rec['pass']!r}); the runner stores none (P-187 "
                            "#7 a: a record carrying a pass key is INVALID)")
        elif "pass" in rec and bool(rec["pass"]) != r["pass"]:
            problems.append(f"record {tid}: stored pass {rec['pass']} != independent recomputation {r['pass']}")
        results[tid] = r
    if FAILED_WHILE_INCOMPLETE_RULE not in (None,) + FAILED_WHILE_INCOMPLETE_RULES:
        raise ValueError(f"FAILED_WHILE_INCOMPLETE_RULE {FAILED_WHILE_INCOMPLETE_RULE!r} not in "
                         f"{FAILED_WHILE_INCOMPLETE_RULES}")
    res: dict = {"unresolved": unresolved()}
    scored = {k: r for k, r in results.items() if r["scored"]}
    failed = {k: r["failures"] for k, r in scored.items() if not r["pass"]}
    if problems:
        res.update(status="INVALID", problems=problems)
    elif missing:
        res.update(status="INCOMPLETE", problems=[f"{len(missing)} trials without a record: {missing[:10]}"],
                   failed=failed)
        if failed:                                   # review 1 NR1: a judged scored record has already failed
            rule = FAILED_WHILE_INCOMPLETE_RULE
            res["failed_while_incomplete"] = {
                "failed": sorted(failed), "missing": missing, "rule": rule,
                "note": ("FAILED_WHILE_INCOMPLETE_RULE undecided (review 1 NR1; a user decision): the status stays "
                         "INCOMPLETE and is never final" if rule is None else
                         "FAILED_WHILE_INCOMPLETE_RULE = 'not_passed': NOT PASSED with the missing records reported"
                         if rule == "not_passed" else
                         "FAILED_WHILE_INCOMPLETE_RULE = 'incomplete': INCOMPLETE until every record exists or the "
                         "start cap is reached")}
            if rule is None:
                res["unresolved"].append(
                    f"FAILED_WHILE_INCOMPLETE_RULE: {len(failed)} judged scored record(s) already fail "
                    f"({sorted(failed)[:5]}) while {len(missing)} trial(s) have no record; whether this is NOT PASSED "
                    "or INCOMPLETE is undecided (review 1 NR1)")
            elif rule == "not_passed":
                res["status"] = "NOT PASSED"
                res["problems"].append(f"NOT PASSED with {len(missing)} trial(s) still without a record: judged "
                                       f"scored record(s) {sorted(failed)[:10]} fail (FAILED_WHILE_INCOMPLETE_RULE)")
        if n_starts is not None and n_starts >= MAX_STARTS:
            res["status"] = "NOT PASSED"
            res["problems"].append(f"incomplete after {MAX_STARTS} starts")
    else:
        res.update(status="PASS" if scored and not failed else "NOT PASSED", problems=[], failed=failed)
    res["final"] = not res["unresolved"]
    if not problems:
        if FAILURE_REASON_TABLE is None:
            res["failure_reasons"] = "not assigned: FAILURE_REASON_TABLE undecided (brief #8)"
        else:
            res["failure_reasons"] = {k: {"reason": failure_reason(v), "first_failing": first_failing_criterion(v),
                                          "criteria": sorted({criterion_id(f) for f in v})}
                                      for k, v in failed.items()}
            res["failure_reasons_note"] = ("report only (P-187 #8 a, FRP Q2): the first failing criterion id in "
                                           "section order 5.1 -> 5.2 -> 5.3 -> 5.4 -> 5.5 -> 8, mapped by "
                                           "FAILURE_REASON_TABLE; never part of pass/fail; for a clean tour that "
                                           "ended in a SAFE_STOP the first failing criterion after the stop's "
                                           "consequences, or the stop rule (failure_reason_details)")
            res["failure_reason_details"] = {k: reason_detail(v) for k, v in failed.items()}
    res["records"] = {k: {"block": r["block"], "kind": r["kind"], "pass": r["pass"], "n_failures": len(r["failures"])}
                      for k, r in results.items()}
    blocks: dict = {}
    for r in results.values():
        b = blocks.setdefault(str(r["block"]), {"n": 0, "pass": 0})
        b["n"] += 1
        b["pass"] += bool(r["pass"])
    res["blocks"] = blocks
    clean = [r for r in results.values() if r["block"] == "G4-1" and r["scored"]]
    k_fail = sum(not r["pass"] for r in clean)
    res["clean"] = {"n": len(clean), "failures": k_fail,
                    "per_hold": hold_counts(r["info"].get("hold") for r in clean),
                    "unscored_hold_n": sum(r["info"].get("hold") not in SCORED_HOLDS for r in clean),
                    "registered_n": N_CLEAN, "registered_per_hold": N_CLEAN_PER_HOLD,
                    "failure_rate_upper95": cp_upper(k_fail, len(clean)) if clean else None}
    res["fault_blocks_note"] = (f"sizes TBD (N_FAULT_PER_TF); floor n >= {N_FAULT_MIN} per fault" if
                                N_FAULT_PER_TF is None else f"registered n = {N_FAULT_PER_TF} per fault")
    recs = [e["record"] for e in entries if isinstance(e.get("record"), dict)]
    clean_recs = [e["record"] for e in entries if isinstance(e.get("record"), dict) and block_of(e) == "G4-1"]
    pms = [tl["move"] for rec in clean_recs for _, _, _, tl in turn_entries(rec) if isinstance(tl.get("move"), dict)]

    def mx(key):
        v = [abs(pm[key]) for pm in pms if _num(pm.get(key))]
        return max(v) if v else None
    res["per_turn_max (G4-1)"] = {"n_turns": len(pms), **{k: mx(k) for k in TURN_MAX_KEYS}}
    a7 = [a["mean_N"] for rec in clean_recs for a in _a7d_entries(rec)
          if a.get("mode") != "watch" and _num(a.get("mean_N"))]
    ret = [v["from_phases"] for rec in clean_recs for v in retry_counts(rec).values()]
    hps = [h for rec in clean_recs for h in handoff_pose_changes(rec)["handoffs"]]
    res["per_handoff (G4-1)"] = {"n_handoffs": len(ret), "retries_max": max(ret, default=None),
                                 "retries_total": sum(ret), "A7d_mean_N_min": min(a7, default=None),
                                 "pose_change": {
                                     "judged": bool(JUDGE_HANDOFF_POSE) if JUDGE_HANDOFF_POSE is not None else
                                     "reported only (JUDGE_HANDOFF_POSE TBD)", "n": len(hps),
                                     "statuses": {s: sum(h["status"] == s for h in hps)
                                                  for s in ("PASS", "FAIL", "NOT_CHECKABLE")},
                                     "max_translation_mm": max((h["translation_mm"] for h in hps
                                                                if h["translation_mm"] is not None), default=None),
                                     "max_rotation_deg": max((h["rotation_deg"] for h in hps
                                                              if h["rotation_deg"] is not None), default=None)}}
    res["carries (reported, N-R3-2 A)"] = carry_summary(results)
    res["plans"] = {"excluded": excluded, "compile_failures": compile_failures, "draws": n_draws}
    if n_draws and excluded is not None and compile_failures is not None:
        fr = (excluded + compile_failures) / n_draws
        res["plans"]["fraction"] = fr
        res["plans"]["above_stop_fraction"] = fr > EXCLUSION_STOP_FRACTION
    rtf = sorted(r["sim_time_s"] / r["wall_s"] for r in recs if _num(r.get("sim_time_s")) and _num(r.get("wall_s"))
                 and r["wall_s"] > 0)
    res["throughput (G4-7, reported)"] = {"n": len(rtf), "rtf_median": rtf[len(rtf) // 2] if rtf else None,
                                          "wall_s": [r.get("wall_s") for r in recs]}
    return res
