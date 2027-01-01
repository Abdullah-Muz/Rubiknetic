"""Scored G4 runner (experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md §7.1-§7.3; DRAFT, NOT IN FORCE: scored starts are
refused until the pre-registration is frozen, see FROZEN below). Modelled on the G2 runner (E8_scored_g2/run.py).

Run procedure (as G2 §6, with the G4 additions of draft §7):
  * the trial list comes from an input JSON file (see TRIALS FILE below); this module holds no seed values (draft §3.4:
    no seed is approved yet). A scored run reads only the registered file SCORED_TRIALS_FILE;
  * record key (exp, tid); one first start with an empty folder writes MANIFEST.json (trial list with each plan's
    SHA-256, config, environment, frozen paths, commit, artifact SHA-256s incl. every compiled plan), linked
    atomically; a manifest that exists means every later start is a resume;
  * STARTS.txt (append-only start log; each start's plan is logged before it is applied), LEDGER.txt (one line per
    record file with its SHA-256 and the SHA-256 of each of its .npz array files);
  * dirty frozen paths (P-188 D-4 a): every start, first or resume, scored or smoke, reads
    `git --no-optional-locks status --porcelain -- FROZEN_PATHS` (read-only: the index of the tree is never rewritten)
    and is refused (exit 2, no start used) if it lists anything, untracked files under a frozen path included; each
    STARTS line logs the lines read as `frozen_porcelain` (STARTS lines of earlier runners lack the key; a resume does
    not need it). A development run that needs a dirty tree uses the seq_tour command line, not this runner;
  * every file is written by the parent only: temporary file, fsync, os.link to the final name (never overwritten),
    unlink. Array files (<tid>.trace.npz, <tid>.signals.npz) are linked first, then the record (<tid>.json, which lists
    the arrays and their SHA-256), then the ledger line. A record's presence means the trial is done;
  * one tour per spawned worker process (spawn, max_tasks_per_child=1): module settings never carry over (§7.3);
  * exceptions before the tour's first control step are load errors: retried in the same worker at most LOAD_ATTEMPTS
    times, then an interruption, never a failing record. After it: MemoryError, OSError and a broken pool are
    interruptions (exit 3); any other exception is a failing record (§7.3);
  * resume: trial list, config, environment, artifact SHA-256s and frozen paths must equal the manifest's; leftover
    workers of an earlier start (marked by RUNNER_ENV in their environment) are stopped; in-flight temporary files of
    manifest trials and array files without their record move to _interrupted/ (logged); records without a ledger
    line are reconciled; anything else that a verdict would count as INVALID stops the resume; every start logs the
    records present. At most MAX_STARTS starts (the first and 5 resumes; §7.3);
  * a power cut in the middle of a line (P-300, rule 6: such an interruption is always resumed): a torn last line of STARTS.txt or
    LEDGER.txt is copied to RESULTS/../set_aside/, cut off and named in the next STARTS line ("set_aside"); the tour it belonged to is
    reconciled from its record. A last line that is whole and lacks only its line end is a line: it gets the line end and counts. A
    finished line that does not parse stops the resume, as before;
  * void starts (§7.2) go through the configured void policy (P-183 D5: "fail", the only policy implemented);
  * the runner refuses to start (first start and every resume; exit 2, no start used) with less free memory
    (MemAvailable) than the config's min_free_mem_gb (§7.3; a required value with no default here: the trial
    list's config carries it; scored value 2.0 GB, P-193, scored_list.SKELETON_CONFIG). Before each tour the parent
    checks again (P-186 (3), brief #3 a; tours are submitted to the pool one at a time, each after its check, never
    queued in advance): below the threshold it waits (only with no tour in flight; with more than one worker, a low
    reading while tours run defers the next submission until one ends), re-reading every MEM_POLL_S = 60 s and
    logging one MEMWAIT line per reading (time, free GB, threshold, time waited) through the run log, for at most
    MEM_WAIT_MAX_S = 6 h; if memory recovers the tour starts and its record carries the wait (mem_wait); if not,
    the run is interrupted (exit 3; the start is already logged, so it counts against MAX_STARTS), no record is
    written for that tour and no tour is in flight or queued;
  * location check: no path in a OneDrive folder; the rubiknetic package from this repository;
  * scored list rules (pre-review B4): a scored start (first and every resume) is refused unless the registered list
    SCORED_TRIALS_FILE exists and scored_list.py finds no undecided rule parameter and no broken rule (D3 range, block
    sizes, hold balance and parity, seed sub-blocks, D7 first eligible fault op, skipped draws and D6, §7.6 re-run
    keys). The list is a frozen path, so it must be committed (require_clean_commit) and cannot change between starts.
    `python experiments/E9_scored_g4/scored_list.py --skeleton` prints the list the rules expect (no plans);
  * failure reasons (P-187 #8 a): a harness exception and a void start are recorded with failure_reason "OTHER" (the
    config's failure_reason_map must say so); every other record's reason is assigned by the verdict;
  * scored concurrency 1 (P-187 #15 a, P-183 D11): a scored list with config workers != 1, or a scored start asked
    to use more workers, is refused (exit 2); smoke runs may use more;
  * compute cap (P-187 #18 a, amended by P-300, rule 6): a scored start logs the compute used (the D10 pilot's
    D10_COMPUTE_H plus the summed wall_s of the run's records over all starts; a lower bound) against
    COMPUTE_CAP_H = 120 h at the start and after each record; above the cap the line reads REPORT-AND-CONTINUE: the
    operator tells the user the hours used, never a per-tour result, and the run continues to 30 tours, without an exception
    (P-300, rule 6; a machine-time trigger, not a target and never a result; the runner does not stop itself);
  * thread pins (§7.3, addendum R3-64): OMP_NUM_THREADS, OPENBLAS_NUM_THREADS and MKL_NUM_THREADS are set to 1 at the
    start of main(), before any import of numpy and before any worker is spawned (execute() sets them again for its
    spawned workers); the values are recorded in the manifest's environment ("threads", in ENV_COMPARED: a resume
    with other values is refused) and in each STARTS line;
  * python -O (§7.3, addendum R3-74): both modes refuse to run when sys.flags.optimize is set (exit 2): it would strip
    seq_tour's seed guard and its plan / fault-op asserts;
  * STARTS hash chain (§7.3, addendum R3-69): each STARTS line carries `manifest_sha256` (SHA-256 of MANIFEST.json)
    and `prev_starts_sha256` (SHA-256 of the STARTS.txt bytes before the line; the first line: of the empty file);
    a resume refuses a broken chain (starts_chain_problems), and integrity.py checks it. STARTS lines of earlier
    runners lack both keys; they are accepted in smoke mode only, before the first chained line (a note).

TRIALS FILE (JSON):
  {"mode": "scored" | "smoke",
   "config": {"min_free_mem_gb": float > 0,           # §7.3, required, no default
              "min_free_disk_gb": float > 0,          # disk refusal (G2 used 2.0; required here, traces are larger)
              "void_policy": "fail",                  # §7.2 / P-183 D5
              "failure_reason_map": {"harness_exception": T, "void_start": T},   # T = "OTHER" (P-187 #8 a)
              "seed_ranges": [[lo, hi], ...],          # the approved range(s) of this mode's seeds (scored: D3)
              "workers": int >= 1 (optional, default 1; scored: must be 1, P-183 D11, P-187 #15 a)},
   "skipped_draws": [{...}, ...],                    # §3.3 (3): every excluded / compile-failed draw with its reason
   "trials": [{"exp", "tid", "seed", "hold", "sequence", "plan", "fault", "fault_op", "scored", "draw_seed", "r"}]}

Usage (WSL, repo root):
  python experiments/E9_scored_g4/run.py scored [--dry-run]
  python experiments/E9_scored_g4/run.py smoke --trials FILE --smoke-dir DIR [--stop-after N --stop-point P]
Exit codes: 0 complete, 2 refused, 3 interrupted.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import multiprocessing
import os
import re
import signal
import sys
import time
import traceback
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor
from concurrent.futures import wait as futures_wait
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]

OUT = HERE / "results"
SCORED_TRIALS_FILE = HERE / "scored_trials.json"     # the registered scored list; written at the freeze (not yet)
MANIFEST, STARTS, LEDGER, INTERRUPTED = "MANIFEST.json", "STARTS.txt", "LEDGER.txt", "_interrupted"
ARRAY_NAMES = ("trace", "signals")                   # §7.1: the trace and signal .npz files of each record
ENV_COMPARED = ("mujoco", "numpy", "scipy", "python", "cpu", "threads")
# The scored run is flown with what the pilot of record (PR4, P-288) was flown with: its manifest's versions, and one checksum
# over its files that git does not see (robot model, gripper calibration, meshes, magnet table, V3 check records; no plans).
# A resume is compared with the run's own manifest; without this the FIRST scored start accepted any version and any shape.
PILOT_ENVIRONMENT = {"mujoco": "4.0.1", "numpy": "2.5.4", "scipy": "1.18.1", "python": "3.12.3"}
PILOT_SHAPES = {"number": 41, "sha256": "e6b290b7f9c7d95f00fcbac1c44bbc4183ccb22b909c1944dec65d1dbdc8e1e2"}
THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")   # §7.3 (R3-64): pinned to THREAD_PIN
THREAD_PIN = "1"
CHAIN_KEYS = ("manifest_sha256", "prev_starts_sha256")   # §7.3 (R3-69): the STARTS hash chain of each STARTS line
RUNNER_ENV = "E9_SCORED_G4_RESULTS"                  # marks this runner's workers (leftover-worker stop, §7.3)
FROZEN = True                                       # set True only when the G4 pre-registration is frozen
# PROVISIONAL (draft §2, §10 item 3): the exact list is set by frozen-path coverage tests (every loaded module and every
# opened file frozen or a hashed artifact), as G2 §6. Module coverage is tested (tests/test_scored_g4_runner.py
# test_frozen_paths_cover_the_scored_path_static_closure: a static ast scan of everything run.py, criteria.py,
# integrity.py, verdict.py and selfcheck.py may load; conservative, it includes modules reached only inside functions;
# test_frozen_paths_cover_the_frozen_tests_and_compiler: the same scan from compile.py, planner.py, indep_check.py and
# every frozen test file). Opened files: tests/test_g4_opened_files.py runs the offline scored path (runner parent with a
# fake executor, load_trials, scored-list rules, integrity, criteria, verdict) under sys.addaudithook and requires every
# repository file it opens to be frozen, and every other data file to be a run file or a manifest-hashed artifact
# (artifacts()); the real-worker run of that hook rides on the pre-freeze smoke runs (P-188 D-3 a). The list stays
# provisional until the freeze review.
FROZEN_PATHS = [
    "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md",
    "experiments/E9_scored_g4/run.py", "experiments/E9_scored_g4/integrity.py", "experiments/E9_scored_g4/criteria.py",
    "experiments/E9_scored_g4/verdict.py",               # verdict driver (§7.4); a coverage-scan root (§2, R3-10)
    "experiments/E9_scored_g4/selfcheck.py",             # §7.6 re-run tool; a coverage-scan root (§2, R3-10)
    "tests/test_g4_verdict.py", "tests/test_g4_selfcheck.py",   # their tests (§2, R3-10)
    "tests/test_g4_opened_files.py",                     # opened-files audit-hook test (§2, R3-59)
    "tests/test_g4_frames.py",                           # §1 row 1 (§2, R3-58)
    "experiments/D28_g4_planner/indep_check.py",         # §7.7 control-flow independence check (§2, R3-58)
    "experiments/D28_g4_planner/compile.py",             # the compiler of the scored plans (§2, R3-58; the G-1 c stand
    "experiments/D28_g4_planner/planner.py",             # gate and the module it calls are added with its code, NB1)
    "experiments/E9_scored_g4/plan_provenance.py",       # freeze-time recompile of every scored / skipped draw (P-192 NR2 a)
    "experiments/E9_scored_g4/pilot_r2/check_plans.py",  # independent plan gate at the freeze step (O-4 A, D-9)
    "experiments/E9_scored_g4/pilot_r2/make_trials.py",  # imported by check_plans.py (parse_seeds, parse_replace)
    "tests/test_g4_check_plans.py",                      # its G6 tests (E1C), frozen with it (R-30 A)
    "tests/test_g4_plan_provenance.py",                  # its tests (P-192)
    "experiments/D64_scored_plan_checks/gap_check.py",   # real gaps of every scored plan (P-239); run by plan_provenance.py
    "experiments/D64_scored_plan_checks/gap_measure.py", # imported by gap_check.py
    "experiments/D64_scored_plan_checks/plan_table.py",  # imported by gap_check.py; the list of the plans
    "experiments/D64_scored_plan_checks/test_d64_plan_checks.py",   # their tests
    "experiments/D64_scored_plan_checks/results/scored_g4_gaps.json",   # the gap result of the scored plans; written at
                                                         # the freeze (WRITTEN_AT_FREEZE), named by the evidence of R10
    "experiments/D28_g4_planner/compile_batch.py",       # batch driver of the scored compile (allowed set, k / exclude-ranks)
    "experiments/D33_edge_precheck/precheck.py",         # stand_sweep / StandScene, called by the G-1 c carry stand gate
    "tests/test_d28_carry_stand_gate.py",                # tests of the G-1 c gate (P-188; D39 verification)
    "experiments/D22_face_reach/graph.py",               # imported by planner.py (and tests/test_g4_frames.py)
    "experiments/D22_face_reach/reach.py",               # imported by D26 transit.py
    "experiments/D26_handoff_pilot/tour_plan.py",        # imported by compile.py
    "experiments/D26_handoff_pilot/transit.py",          # imported by compile.py
    "experiments/D26_handoff_pilot/turn_plan.py",        # imported by compile.py
    "experiments/D28_g4_planner/cmp_prefix.py",          # executed by tests/test_g4_selfcheck.py (prefix-rule copy check)
    "experiments/D32_carry_slip/carry_slip.py",          # loaded by tests/test_g4_criteria.py (carry cross-check)
    "experiments/D31_rl_qualification/ledger.py",        # loaded from source by carry_slip.py
    "tools/verify_g4.py", "tools/verify_g1.py",          # the second judge, and the write guard it takes from G1's tool (user decision, Y3d)
    "experiments/E9_scored_g4/aim_check.py",             # P-277: the judge's own reckoning of the aiming angles (verdict.py)
    "experiments/E9_scored_g4/handoff_pose.py",          # D8 reference computation, cross-checked against criteria.py
    "experiments/E9_scored_g4/scored_list.py",           # rules of the registered scored list (pre-review B4)
    "experiments/E9_scored_g4/scored_trials.json",       # the registered scored list (pre-review B4); written at the
                                                         # freeze: until then it does not exist (WRITTEN_AT_FREEZE)
    "tests/test_scored_g4_runner.py", "tests/test_g4_criteria.py",
    "tests/test_g4_scored_list.py",                      # tests of scored_list.py (pre-review B4)
    "tests/test_g4_handoff_pose.py",                     # D8 tests incl. the criteria.py agreement check
    "tests/test_g4_fault_analysis.py",                   # tests of analyze_faults.py, which criteria.py executes
    "tests/test_d28_seq_tour_static.py",                 # draft §7.7: controller-blindness test rerun at the frozen code
    "tests/test_d42_carry_fixes.py",                     # D42 P1/P2/P4 tests (P-193, P-195)
    "tests/test_d42_memory_fixes.py",                    # D42 F1/F2 tests (P-194)
    "experiments/D42_carry_fixes/fixtures/carry_signals.npz",   # recorded carry signals read by test_d42_carry_fixes
    "experiments/D28_g4_planner/results/compiled/pilot_d10",   # D10 pilot plans, two read by test_d42_carry_fixes (P1;
                                                         # the folder, so that no draw seed is written in this file)
    "experiments/G3_env/diagnostics/squaring/fresh_check_b1c/sha256_frozen.txt",  # read by test_d42_memory_fixes (F1)
    "experiments/D28_g4_planner/seq_tour.py",
    "experiments/D28_g4_planner/aim.py",                 # P-277: aiming angles from the plan, imported by seq_tour.py
    "experiments/D28_g4_planner/aim_numbers.json",       # P-277: the fixed numbers they come from (its SHA-256 is in every record)
    "experiments/D28_g4_planner/aim_numbers.sha256",     # P-277: their registered SHA-256 (read by the robot and both judges)
    "experiments/D28_g4_planner/turn_log.py",            # P-277: written down during a turn (simulation truth, audit only)
    "experiments/D28_g4_planner/analyze_faults.py",      # executed from source by criteria.py (§5.5 signals)
    "experiments/D26_handoff_pilot/handoff.py", "experiments/D26_handoff_pilot/signals.py",
    "experiments/D26_handoff_pilot/tour.py",             # named by draft §2; not in the static import scan
    "experiments/D18_two_arm_m7/two_arm.py", "experiments/D18_two_arm_m7/layout.py",
    "experiments/D17_real_holder_m7/hold.py",            # imported by layout.py
    "experiments/D17_real_holder_m7/turn.py",            # imported by layout.py
    "experiments/D16_free_core_m7/grip_probe.py",        # imported by hold.py (load_e7)
    "experiments/P2_robot_model/build_model.py",         # imported by hold.py
    "experiments/E7_scored_m7/run.py",                   # loaded from source by grip_probe.load_e7 (hold.py import)
    "experiments/E7_scored_m7/analyze.py",               # loaded from source by E7 run.py
    "experiments/E5_scored_m5/run.py",                   # loaded from source by E7 run.py
    "experiments/E5_scored_m5/analyze.py",               # loaded from source by E7 analyze.py
    "experiments/E4_scored_m4/run.py",                   # loaded from source by E7 run.py
    "experiments/E1_scored/run.py",                      # loaded from source by E4 run.py
    "experiments/D8_alignment/d8_1b_stage1.py",          # imported by E4 run.py
    "experiments/D8_alignment/magnets.py",               # imported by d8_1b_stage1.py
    "experiments/D10_m5_rest_diagnostic/d10_rest.py",    # loaded from source by E7 run.py
    "experiments/D13_rest_slip_mechanism/d13_run.py",    # loaded from source by E7 run.py
    "experiments/D13_rest_slip_mechanism/d13_analyze.py",  # loaded from source by E7 run.py
    "experiments/D11_rest_slip_count/d11_analyze.py",    # loaded from source by d13_analyze.py
    "experiments/ER9_anchored_core_layouts/er9g_run.py",     # loaded from source in an E7 run.py function
    "experiments/ER9_anchored_core_layouts/er9g_layouts.py",  # loaded from source by d13_run.py / er9g_run.py
    "experiments/ER9_anchored_core_layouts/er9g_stats.py",   # loaded from source by d13_run.py / er9g_run.py
    "experiments/ER9_anchored_core_layouts/er9g_scan.py",    # loaded from source by er9g_stats.py (reviewed site)
    "experiments/ER9_anchored_core_layouts/er9g_replay.py",  # loaded from source by er9g_run.py
    "experiments/ER9_anchored_core_layouts/er9_probe.py",    # loaded from source by er9g_layouts.py
    "experiments/ER9_anchored_core_layouts/er9_layout.py",   # loaded from source by er9_probe.py
    "experiments/ER7_core_magnet_rehearsal/er7_run.py",      # loaded from source by er9_probe.py
    "experiments/ER7_core_magnet_rehearsal/er7_analyze.py",  # loaded from source by er9g_run.py
    "experiments/G3_env/diagnostics/squaring/fresh_check_b1c/fresh_run.py",
    "experiments/G3_env/diagnostics/squaring/sq_run.py",  # imported by fresh_run.py
    "experiments/G3_env/diagnostics/squaring/offset_fix/of_run.py",  # imported by fresh_run.py
    "experiments/G3_env/diagnostics/rca_core_physics/rca_run.py",  # imported by sq_run.py
    "experiments/G3_env/residual/residual_arm.py",       # imported by rca_run.py
    "experiments/G3_env/residual/g3_magnets.py",         # imported by residual_arm.py
    "experiments/E8_scored_g2/trials.py",                # imported by residual_arm.py (G2 trial helpers)
    "src/rubiknetic/__init__.py", "src/rubiknetic/cube_physics", "src/rubiknetic/cube_logic",
]
WRITTEN_AT_FREEZE = ("experiments/E9_scored_g4/scored_trials.json",
                     "experiments/D64_scored_plan_checks/results/scored_g4_gaps.json")   # do not exist before the
                                                     # freeze; a scored start is refused while one is missing
SCORED_LIST = HERE / "scored_list.py"                # loaded from source by scored_list_rules() (frozen path above)
MAX_STARTS = 6                                       # §7.3: the first start and at most 5 resumes
LOAD_ATTEMPTS = 3                                    # §7.3: load errors retried at most 3 times
MEM_POLL_S = 60.0                                    # P-186 (3): low memory before a tour: re-read every 60 s,
MEM_WAIT_MAX_S = 6 * 3600.0                          # for at most 6 h, then interrupt (exit 3)
TAXONOMY = ("ILLEGAL_CUBE_STATE", "WRONG_LAYER_TURN", "INCOMPLETE_FACE_TURN", "CUBIE_DETACHED", "CUBIE_PENETRATION",
            "CONSTRAINT_IMPULSE", "CONTACT_SLIP", "EXCESS_FORCE", "ROBOT_COLLISION", "UNREACHABLE_GRASP",
            "HANDOFF_FAILURE", "CAMERA_AMBIGUOUS", "STATE_ESTIMATION_ERROR", "PLANNER_FAILURE", "POLICY_FAILURE",
            "SIM_NUMERICAL_ERROR", "CPU_TIMEOUT", "OTHER")      # docs/VALIDATION_PLAN.md "Failure taxonomy"
HOLDS = ("c1", "straddle")                           # D26 handoff.py HOLDS (a test checks the copy)
FAULT_OP_KIND = {"TF1": "b_receive", "TF2": "b_receive", "TF3": "turn", "TF4": "turn", "TF5": "b_receive"}  # seq_tour
SCORED_EXP_FAULT = {"G4-1": None, "G4-2": "TF1", "G4-3": "TF2", "G4-4": "TF3", "G4-5": "TF4", "G4-6": "TF5"}  # §4
DRAW_OFFSET, DRAW_STEP, SEQ_LEN = 500000, 1000, 6    # §3.3 (1), (3): draw seed = s + 500000 + 1000 r, six moves
TRIAL_FIELDS = ("exp", "tid", "seed", "hold", "sequence", "plan", "fault", "fault_op", "scored", "draw_seed", "r")
CONFIG_REQUIRED = ("min_free_mem_gb", "min_free_disk_gb", "void_policy", "failure_reason_map", "seed_ranges")
RUNNER_FAILURES = ("harness_exception", "void_start")
RUNNER_FAILURE_REASON = "OTHER"                      # P-187 #8 a: the reason the runner records for both (the config
                                                     # map must give it; the verdict's report-only table is criteria's)
SCORED_WORKERS = 1                                   # P-187 #15 a (P-183 D11): scored tours run one at a time
COMPUTE_CAP_H = 120.0                                # P-187 #18 a, amended by P-300, rule 6: wall time of the D10
                                                     # pilot plus scored G4 incl. resumes; report and continue, not a target
D10_COMPUTE_H = 8.95                                 # the D10 pilot's compute (h; its records' wall_s summed), counted
                                                     # toward COMPUTE_CAP_H (D36 d10_pilot_final.md section c; O-5 A,
                                                     # P-202 (2): no other G4 run is counted)
STOP_POINTS = ("after_array_tmp", "after_array_link", "after_tmp", "after_link", "after_ledger")


class Interrupted(Exception):
    """The run stopped before completing; resume with the same command."""


class Refusal(SystemExit):
    """A refused start (exit code 2). str() gives the reason."""

    def __init__(self, msg: str):
        super().__init__(2)
        self.msg = msg

    def __str__(self) -> str:
        return self.msg


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _norm(x):
    return json.loads(json.dumps(x, sort_keys=True, default=list))


def _jd(x):
    """JSON default for tour records (numpy scalars and arrays)."""
    if hasattr(x, "tolist"):
        return x.tolist()
    if hasattr(x, "item"):
        return x.item()
    if isinstance(x, (set, tuple)):
        return list(x)
    return float(x)


# ---- trial list (input file) ---------------------------------------------------------------------------------------
def _in_ranges(s: int, ranges) -> bool:
    return any(int(lo) <= s <= int(hi) for lo, hi in ranges)


def scramble_string(draw_seed: int) -> str:
    """§3.3 (1): the independent symbolic generator (rubiknetic.cube_logic; not the executor)."""
    from rubiknetic.cube_logic.scramble import random_scramble
    return " ".join(map(str, random_scramble(SEQ_LEN, draw_seed)))


def config_problems(cfg: dict) -> list[str]:
    probs = [f"config: {k} is required and not set" for k in CONFIG_REQUIRED if cfg.get(k) is None]
    for k in ("min_free_mem_gb", "min_free_disk_gb"):
        v = cfg.get(k)
        if v is not None and (not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0):
            probs.append(f"config: {k} must be a number > 0, got {v!r}")
    vp = cfg.get("void_policy")
    if vp is not None and vp not in VOID_POLICIES:
        probs.append(f"config: void_policy {vp!r} is not implemented ({sorted(VOID_POLICIES)}; P-183 D5 chose 'fail')")
    fm = cfg.get("failure_reason_map")
    if fm is not None:
        if not isinstance(fm, dict) or set(fm) != set(RUNNER_FAILURES):
            probs.append(f"config: failure_reason_map must have exactly the keys {list(RUNNER_FAILURES)}")
        else:
            probs += [f"config: failure_reason_map[{k}] = {v!r} is not in the VALIDATION_PLAN taxonomy"
                      for k, v in fm.items() if v not in TAXONOMY]
            probs += [f"config: failure_reason_map[{k}] = {v!r}: the runner maps harness exceptions and void starts "
                      f"to {RUNNER_FAILURE_REASON!r} (P-187 #8 a)"
                      for k, v in fm.items() if v in TAXONOMY and v != RUNNER_FAILURE_REASON]
    sr = cfg.get("seed_ranges")
    if sr is not None and (not isinstance(sr, list) or not sr
                           or not all(isinstance(r, list) and len(r) == 2 and r[0] <= r[1] for r in sr)):
        probs.append("config: seed_ranges must be a non-empty list of [lo, hi]")
    w = cfg.get("workers", 1)
    if not isinstance(w, int) or isinstance(w, bool) or w < 1:
        probs.append(f"config: workers must be an integer >= 1, got {w!r}")
    return probs


def load_trials(src, plan_root: Path = REPO, check_scramble: bool = True) -> dict:
    """Reads and checks the input trial file (path or already-parsed dict). Returns the normalized document with each
    trial's plan SHA-256 added (`plan_sha256`) and `plan_hashes` {plan path: SHA-256}. Raises Refusal on any problem."""
    if isinstance(src, (str, Path)):
        doc = json.loads(Path(src).read_text(encoding="utf-8"))
    else:
        doc = json.loads(json.dumps(src))
    probs = []
    mode = doc.get("mode")
    if mode not in ("scored", "smoke"):
        raise Refusal(f"trials file: mode must be 'scored' or 'smoke', got {mode!r}")
    cfg = doc.get("config") or {}
    probs += config_problems(cfg)
    if mode == "scored" and cfg.get("workers", 1) != SCORED_WORKERS:
        probs.append(f"config: workers {cfg.get('workers')!r}: a scored run uses {SCORED_WORKERS} worker "
                     "(scored concurrency 1, P-187 #15 a, P-183 D11)")
    if not isinstance(doc.get("skipped_draws"), list):
        probs.append("trials file: skipped_draws (§3.3 (3)) must be a list (empty if none)")
    trials = doc.get("trials")
    if not isinstance(trials, list) or not trials:
        raise Refusal("trials file: no trials")
    keys, seeds, hashes = set(), set(), {}
    for i, t in enumerate(trials):
        tag = f"trial {i} ({t.get('exp')}/{t.get('tid')})"
        if set(t) != set(TRIAL_FIELDS):
            probs.append(f"{tag}: fields {sorted(t)} != {sorted(TRIAL_FIELDS)}")
            continue
        if not all(isinstance(t[k], str) and t[k] for k in ("exp", "tid", "hold", "sequence", "plan")):
            probs.append(f"{tag}: exp, tid, hold, sequence, plan must be non-empty strings")
            continue
        if not (re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+\-]*", t["exp"])
                and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_+\-]*", t["tid"])):
            probs.append(f"{tag}: exp / tid must start alphanumeric and use only [A-Za-z0-9_.+-] ([A-Za-z0-9_+-])")
        ints = ("seed", "draw_seed", "r")
        if not all(isinstance(t[k], int) and not isinstance(t[k], bool) for k in ints):
            probs.append(f"{tag}: seed, draw_seed, r must be integers")
            continue
        if (t["exp"], t["tid"]) in keys:
            probs.append(f"{tag}: duplicate key")
        keys.add((t["exp"], t["tid"]))
        if t["seed"] in seeds:
            probs.append(f"{tag}: seed {t['seed']} used twice")
        seeds.add(t["seed"])
        if t["scored"] is not (mode == "scored"):
            probs.append(f"{tag}: scored {t['scored']!r} does not match the file's mode {mode!r}")
        if cfg.get("seed_ranges") and not _in_ranges(t["seed"], cfg["seed_ranges"]):
            probs.append(f"{tag}: seed {t['seed']} outside the config's seed_ranges")
        if t["hold"] not in HOLDS:
            probs.append(f"{tag}: hold {t['hold']!r} not in {HOLDS}")
        if t["r"] < 0 or t["draw_seed"] != t["seed"] + DRAW_OFFSET + DRAW_STEP * t["r"]:
            probs.append(f"{tag}: draw_seed {t['draw_seed']} != seed + {DRAW_OFFSET} + {DRAW_STEP} r (§3.3)")
        if mode == "scored":
            if t["exp"] not in SCORED_EXP_FAULT:
                probs.append(f"{tag}: experiment {t['exp']} is not a scored G4 condition (§4)")
            elif SCORED_EXP_FAULT[t["exp"]] != t["fault"]:
                probs.append(f"{tag}: {t['exp']} requires fault {SCORED_EXP_FAULT[t['exp']]} (§4)")
        if t["fault"] is None:
            if t["fault_op"] is not None:
                probs.append(f"{tag}: fault_op without fault")
        elif t["fault"] not in FAULT_OP_KIND or not isinstance(t["fault_op"], int) or isinstance(t["fault_op"], bool):
            probs.append(f"{tag}: fault {t['fault']!r} / fault_op {t['fault_op']!r} invalid")
        if check_scramble and t["sequence"] != scramble_string(t["draw_seed"]):
            probs.append(f"{tag}: sequence differs from random_scramble({SEQ_LEN}, {t['draw_seed']}) (§3.3 (1))")
        pp = Path(t["plan"])
        full = (plan_root / pp).resolve()
        if pp.is_absolute() or not full.is_relative_to(plan_root.resolve()):
            probs.append(f"{tag}: plan path must be relative to {plan_root}")
            continue
        try:
            data = full.read_bytes()
            plan = json.loads(data)
        except (OSError, ValueError) as e:
            probs.append(f"{tag}: plan {t['plan']} unreadable: {type(e).__name__}: {e}")
            continue
        hashes[t["plan"]] = _sha(data)
        meta, ops = plan.get("meta") or {}, plan.get("ops") or []
        if plan.get("fail") is not None or not ops:
            probs.append(f"{tag}: plan {t['plan']} failed or empty")
            continue
        if meta.get("moves") != t["sequence"] or meta.get("seed") != t["draw_seed"]:
            probs.append(f"{tag}: plan meta (moves {meta.get('moves')!r}, seed {meta.get('seed')}) != trial")
        if t["fault"] in FAULT_OP_KIND and isinstance(t["fault_op"], int):
            fo = t["fault_op"]
            if not 0 <= fo < len(ops) or ops[fo].get("op") != FAULT_OP_KIND[t["fault"]]:
                probs.append(f"{tag}: fault_op {fo} is not a {FAULT_OP_KIND[t['fault']]} op of the plan")
            elif not any(o.get("op") == "turn" for o in ops[:fo]):
                probs.append(f"{tag}: the fault must follow at least one turn (P-181)")
    if probs:
        raise Refusal("trials file problems:\n  " + "\n  ".join(probs))
    for t in trials:
        t["plan_sha256"] = hashes[t["plan"]]
    doc["plan_hashes"] = dict(sorted(hashes.items()))
    return doc


def scored_list_rules():
    """scored_list.py (the registered list's rules), loaded once per process under its package name (the module
    verdict.py imports), so both use the same module object."""
    name = "experiments.E9_scored_g4.scored_list"
    mod = sys.modules.get(name)
    if mod is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(name, SCORED_LIST)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return mod


def scored_list_problems(doc: dict, plan_root: Path = REPO) -> list[str]:
    """Pre-review B4: every undecided rule parameter and every broken rule of a scored list (empty: the list may
    start). Run before every scored start; verdict.py re-checks the registered list."""
    SL = scored_list_rules()
    return [f"undecided: {u}" for u in SL.undecided()] + SL.list_problems(doc, plan_root)


def key_of(t: dict) -> tuple[str, str]:
    return t["exp"], t["tid"]


def manifest_trial(t: dict) -> dict:
    return {k: t[k] for k in TRIAL_FIELDS + ("plan_sha256",)}


# ---- void starts (§7.2) ----------------------------------------------------------------------------------------------
def void_fail(rec: dict, cfg: dict) -> dict:
    """P-183 D5 (a): a failed pre-t0 check fails the trial (as G2). The record is kept as the tour returned it; the
    void is flagged and given the configured taxonomy reason. No replacement draw."""
    rec["void_start"] = True
    rec["failure_reason"] = cfg["failure_reason_map"]["void_start"]
    return rec


VOID_POLICIES = {"fail": void_fail}   # D5 (b) "replace from a reserve" was not chosen (P-183) and is not implemented


def is_void(rec: dict) -> bool:
    return rec.get("void") is True


# ---- the executor adapter (worker side) ----------------------------------------------------------------------------
class SeqTourExecutor:
    """Adapter to experiments/D28_g4_planner/seq_tour.py, imported only in the worker process. It uses the interface
    of SEQ_TOUR_PATCH_PROPOSAL.md, applied by P-185 (reset_phase, simulation_started, scored_tour, RUNNER_ENV):
    scored_tour runs one tour and returns (record, {"trace": {...}, "signals": {...}}) without writing a file; it
    widens seq_tour's seed guard to the manifest's scored seeds only when this runner's worker marker RUNNER_ENV is
    in the environment (set by execute() for its spawned workers). The record carries the P-185 audit fields the
    criteria need (sim_time_s, model_audit, t0_solved, observed states). Without the interface, or with a different
    worker marker, every attempt fails before the first control step: a load error, so the run is interrupted (never
    recorded)."""

    @staticmethod
    def _mod():
        p = str(REPO / "experiments" / "D28_g4_planner")
        if p not in sys.path:
            sys.path.insert(0, p)
        import seq_tour
        missing = [f for f in ("reset_phase", "simulation_started", "scored_tour", "RUNNER_ENV")
                   if not hasattr(seq_tour, f)]
        if missing:
            raise RuntimeError(f"seq_tour lacks {missing}: SEQ_TOUR_PATCH_PROPOSAL.md is not applied")
        if seq_tour.RUNNER_ENV != RUNNER_ENV:
            raise RuntimeError(f"seq_tour.RUNNER_ENV {seq_tour.RUNNER_ENV!r} != runner's {RUNNER_ENV!r}")
        return seq_tour

    @staticmethod
    def reset_phase() -> None:
        try:
            SeqTourExecutor._mod().reset_phase()
        except Exception:  # noqa: BLE001  (an import failure surfaces again in run_tour, before the first step)
            pass

    @staticmethod
    def simulation_started() -> bool:
        try:
            return bool(SeqTourExecutor._mod().simulation_started())
        except Exception:  # noqa: BLE001
            return False

    @staticmethod
    def run_tour(trial: dict, scored_seeds: list[int] | None) -> tuple[dict, dict]:
        st = SeqTourExecutor._mod()
        return st.scored_tour(seed=trial["seed"], hold=trial["hold"], plan_path=str(REPO / trial["plan"]),
                              fault=trial["fault"], fault_op=trial["fault_op"], scored_seeds=scored_seeds)

    @staticmethod
    def teardown() -> None:
        try:
            SeqTourExecutor._mod().TR.MagnetSystem.uninstall()
        except Exception:  # noqa: BLE001
            pass

    @staticmethod
    def artifact_paths() -> list[str]:
        """Files the executor loads outside git (G2's choice: the magnet near-field table in use). To be completed by
        the opened-files coverage test (§2)."""
        st = SeqTourExecutor._mod()
        mp = st.TA.H.R.magnet_params_for({})
        return [str(st.TA.H.M4.table_path(mp))]


# ---- one tour (worker side) ------------------------------------------------------------------------------------------
def mem_available_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 ** 2
    except OSError:
        pass
    return None


def peak_rss_mb() -> float | None:
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0      # Linux: kB
    except (ImportError, OSError):
        return None


def npz_bytes(arrays: dict) -> bytes:
    import numpy as np
    buf = io.BytesIO()
    np.savez_compressed(buf, **arrays)
    return buf.getvalue()


def metadata(j: dict) -> dict:
    """§7.1 record schema additions (failure_reason, load average, free memory, peak RSS are set by run_job)."""
    return {"experiment": j["exp"], "trial_id": j["tid"], "spec": manifest_trial(j), "scored": j["scored"],
            "smoke": not j["scored"], "manifest_commit": j["commit"], "start_head": j["head"], "start_k": j["start_k"],
            "draw_seed": j["draw_seed"], "replacement_r": j["r"], "plan_sha256": j["plan_sha256"],
            "runner": "experiments/E9_scored_g4/run.py"}


def exception_record(j: dict, exc: BaseException) -> dict:
    return {"harness_exception": "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)),
            "fail_reasons": [f"harness exception: {type(exc).__name__}: {exc}"],
            "failure_reason": j["failure_reason_map"]["harness_exception"]}


def run_job(j: dict, executor=SeqTourExecutor) -> tuple[tuple, dict, dict]:
    """Runs one tour in this (fresh) worker and returns (key, record, {array name: npz bytes}). See §7.3 above."""
    load0 = list(os.getloadavg()) if hasattr(os, "getloadavg") else None
    free0 = mem_available_gb()
    retries: list[str] = []
    arrays: dict = {}
    t0 = time.perf_counter()
    for attempt in range(1, LOAD_ATTEMPTS + 1):
        executor.reset_phase()
        try:
            t0 = time.perf_counter()
            rec, arr = executor.run_tour(manifest_trial(j), j.get("scored_seeds"))
            if not isinstance(rec, dict) or not isinstance(arr, dict) or set(arr) - set(ARRAY_NAMES):
                raise TypeError(f"executor returned {type(rec).__name__}/{sorted(arr) if isinstance(arr, dict) else arr}")
            rec = json.loads(json.dumps(rec, default=_jd))      # a record that cannot be saved is a failing record
            arrays = {k: npz_bytes(v) for k, v in sorted(arr.items()) if v is not None}
            rec.setdefault("failure_reason", None)              # assigned by the verdict from the criteria (§5)
            break
        except MemoryError:
            raise
        except Exception as e:  # noqa: BLE001
            if not executor.simulation_started():
                retries.append(f"{type(e).__name__}: {e}")
                if attempt < LOAD_ATTEMPTS:
                    time.sleep(2.0)
                    continue
                raise OSError(f"model load failed {LOAD_ATTEMPTS} times: {retries}") from e
            if isinstance(e, OSError):
                raise
            rec, arrays = exception_record(j, e), {}
            break
        finally:
            executor.teardown()
    meta = metadata(j)
    clash = sorted(set(meta) & set(rec))
    if clash:                                                   # the tour record may not carry runner fields
        rec = exception_record(j, ValueError(f"tour record carries runner fields {clash}"))
        arrays = {}
    rec.update(meta)
    rec.update({"loadavg_start": load0, "free_mem_gb_start": free0, "peak_rss_mb": peak_rss_mb(),
                "load_retries": retries, "wall_s": time.perf_counter() - t0,
                "mem_wait": j.get("mem_wait")})          # the parent's low-memory wait before this tour (None: none)
    return key_of(j), rec, arrays


# ---- files (parent only) ---------------------------------------------------------------------------------------------
def _append_line(path: Path, obj: dict) -> None:
    with open(path, "a") as f:
        f.write(json.dumps(obj, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def whole_lines(b: bytes) -> tuple[bytes, bytes]:
    """(the finished lines, a torn last one). A last line that is a whole JSON object lacks nothing but its line end and is finished (verdict.py
    has the same function; a test compares them)."""
    n = b.rfind(b"\n") + 1
    try:
        return (b + b"\n", b"") if b[n:] and isinstance(json.loads(b[n:]), dict) else (b[:n], b[n:])
    except ValueError:
        return b[:n], b[n:]


def _bytes(path: Path) -> bytes:
    return path.read_bytes() if path.exists() else b""


def read_lines(path: Path) -> list[dict]:
    """The finished lines; one that does not parse is a refusal."""
    out = []
    for i, x in enumerate(whole_lines(_bytes(path))[0].splitlines(), 1):
        if x.strip():
            try:
                out.append(json.loads(x))
            except ValueError as e:
                raise Refusal(f"refusing: {path.name} line {i} is finished and does not parse; the run is INVALID (§7.4)") from e
    return out


def set_aside(out: Path, start_k: int) -> list[dict]:
    """Mends the end of STARTS.txt and LEDGER.txt: a torn last line is copied to RESULTS/../set_aside/ and cut off, a whole one gets its line
    end. Returns what the STARTS line says of it, with what an earlier start put there and could not name any more."""
    d, said = out.parent / "set_aside", []
    for name in (STARTS, LEDGER):
        b = _bytes(out / name)
        head, tail = whole_lines(b)
        if tail:
            d.mkdir(exist_ok=True)
            with open(d / f"k{start_k}__{_sha(tail)[:12]}__{name}", "wb") as f:
                f.write(tail)
                f.flush()
                os.fsync(f.fileno())
            _fsync_dir(d)
        if head != b:
            with open(out / name, "r+b") as f:
                f.truncate(min(len(head), len(b)))
                f.seek(0, 2)
                f.write(head[len(b):])
                f.flush()
                os.fsync(f.fileno())
            if not tail:
                said.append({"file": name, "line_end_added": True})
    named = {x.get("kept") for s in read_lines(out / STARTS) for x in s.get("set_aside", [])}
    for p in sorted(d.iterdir()) if d.is_dir() else []:
        if p.name.endswith((STARTS, LEDGER)) and f"set_aside/{p.name}" not in named:
            said.append({"file": p.name.split("__")[-1], "bytes": p.stat().st_size, "sha256": _sha(p.read_bytes()), "kept": f"set_aside/{p.name}"})
    return said


def starts_chain_problems(starts_bytes: bytes, manifest_bytes: bytes | None, mode: str) -> tuple[list[str], list[str]]:
    """§7.3 (R3-69) STARTS hash chain: (problems, notes). A line with the chain must carry `manifest_sha256` = SHA-256
    of MANIFEST.json and `prev_starts_sha256` = SHA-256 of every STARTS.txt byte before it (the first line: of the
    empty file), so a changed, removed or inserted earlier line breaks every later line. A line without both keys
    (a runner before R3-69, e.g. the D10 pilot at e3fa63b) is a problem in scored mode, and in smoke mode once a
    chained line has appeared (a runner never drops the chain); otherwise it is accepted with a note. A cut tail
    (trailing lines deleted) is not visible here (review 1 NM1). integrity.py holds a copy (a test checks they agree)."""
    probs: list[str] = []
    notes: list[str] = []
    man_sha = None if manifest_bytes is None else _sha(manifest_bytes)
    prefix, n, chained = b"", 0, False
    for raw in starts_bytes.splitlines(keepends=True):
        if not raw.strip():
            prefix += raw
            continue
        n += 1
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        if not isinstance(obj, dict):
            probs.append(f"STARTS line {n}: not a JSON object (hash chain not checkable)")
            prefix += raw
            continue
        has = [k for k in CHAIN_KEYS if k in obj]
        if len(has) < len(CHAIN_KEYS):
            if has or mode == "scored" or chained:
                probs.append(f"STARTS line {n} (start {obj.get('k')}): hash chain keys missing "
                             f"({[k for k in CHAIN_KEYS if k not in obj]}; §7.3)")
            else:
                notes.append(f"start {obj.get('k')}: STARTS line without the hash chain (runner before §7.3 R3-69); "
                             "accepted in smoke mode")
        else:
            chained = True
            if obj["prev_starts_sha256"] != _sha(prefix):
                probs.append(f"STARTS line {n} (start {obj.get('k')}): prev_starts_sha256 is not the SHA-256 of the "
                             "STARTS content before it (an earlier line was changed, removed or inserted)")
            if obj["manifest_sha256"] != man_sha:
                probs.append(f"STARTS line {n} (start {obj.get('k')}): manifest_sha256 is not the SHA-256 of "
                             "MANIFEST.json")
        prefix += raw
    return probs, notes


def record_path(out: Path, key: tuple) -> Path:
    return out / key[0] / f"{key[1]}.json"


def array_path(out: Path, key: tuple, name: str) -> Path:
    return out / key[0] / f"{key[1]}.{name}.npz"


def _fsync_dir(d: Path) -> None:
    try:
        fd = os.open(d, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _link_new(final: Path, data: bytes, kill=None, at_tmp=None, at_link=None) -> None:
    """Temporary file (exclusive create), fsync, os.link to the final name (fails if it exists), unlink."""
    tmp = final.parent / f".{final.name}.tmp"
    with open(tmp, "xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if at_tmp:
        kill()
    os.link(tmp, final)
    if at_link:
        kill()
    os.unlink(tmp)
    _fsync_dir(final.parent)


def write_trial_files(out: Path, key: tuple, rec: dict, arrays: dict, start_k: int, stop_point: str | None = None,
                      kill=None) -> dict:
    """Arrays first, then the record (listing the arrays' SHA-256), then one ledger line. `kill` simulates a crash at
    `stop_point` (default: os._exit(3))."""
    kill = kill or (lambda: os._exit(3))
    d = out / key[0]
    d.mkdir(parents=True, exist_ok=True)
    if record_path(out, key).exists():
        raise FileExistsError(record_path(out, key))
    files = {}
    names = sorted(arrays)
    for i, name in enumerate(names):
        last = i == len(names) - 1
        p = array_path(out, key, name)
        _link_new(p, arrays[name], kill, at_tmp=stop_point == "after_array_tmp" and last,
                  at_link=stop_point == "after_array_link" and last)
        files[name] = {"file": p.name, "sha256": _sha(arrays[name])}
    rec = {**rec, "array_files": files}
    data = json.dumps(rec, indent=1, default=_jd).encode()
    _link_new(record_path(out, key), data, kill, at_tmp=stop_point == "after_tmp", at_link=stop_point == "after_link")
    line = {"start": start_k, "exp": key[0], "tid": key[1], "sha256": _sha(data),
            "arrays": {n: f["sha256"] for n, f in files.items()}, "reconciled": False}
    _append_line(out / LEDGER, line)
    if stop_point == "after_ledger":
        kill()
    return line


# ---- manifest, artifacts, resume -------------------------------------------------------------------------------------
def artifacts(executor=SeqTourExecutor, plan_hashes: dict | None = None) -> dict:
    """SHA-256 of the physics-defining files git cannot see (§7.1, as G2): the generated robot model, its gripper
    calibration, every mesh it references, the executor's magnet table, the V3 check records; plus every compiled
    plan. The executor's paths are found in a spawned process so the parent never loads the executor."""
    import glob
    gen = REPO / "third_party_cad" / "robot" / "generated"
    xml_p = gen / "xarm7_g2_1305+.xml"
    files = [xml_p, gen / "xarm7_g2_1305+_gripper_calibration.json"]
    txt = xml_p.read_text()
    m = re.search(r'meshdir="([^"]+)"', txt)
    meshdir = (xml_p.parent / m.group(1)).resolve() if m else xml_p.parent
    files += [(meshdir / f).resolve() for f in sorted(set(re.findall(r'<mesh[^>]*file="([^"]+)"', txt)))]
    with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"), max_tasks_per_child=1) as ex:
        files += [Path(x) for x in ex.submit(executor.artifact_paths).result()]
    files += [Path(x) for x in sorted(glob.glob(str(REPO / "experiments/D8_alignment/results/d8_1b_checks*.json")))]
    out = {}
    for f in files:
        f = Path(f).resolve()
        out[str(f.relative_to(REPO)) if f.is_relative_to(REPO) else str(f)] = _sha(f.read_bytes())
    for p, h in (plan_hashes or {}).items():
        out[p] = h
    return out


def pilot_differences(env: dict, arts: dict, plans) -> list[str]:
    """What differs from the pilot of record: versions, and the files that git does not see (names and SHA-256s together)."""
    probs = [f"{k} {env.get(k)!r}, the pilot of record had {v!r}" for k, v in PILOT_ENVIRONMENT.items() if env.get(k) != v]
    own = sorted([k, h] for k, h in arts.items() if k not in plans)
    if len(own) != PILOT_SHAPES["number"] or _sha(json.dumps(own, separators=(",", ":")).encode()) != PILOT_SHAPES["sha256"]:
        probs.append(f"robot model, meshes, magnet table or check records ({len(own)} files) are not the "
                     f"{PILOT_SHAPES['number']} files of the pilot of record; its manifest names them one by one")
    return probs


def manifest_body(doc: dict, commit: str, env: dict, arts: dict | None = None) -> dict:
    return {"gate": "G4", "mode": doc["mode"], "commit": commit, "environment": env,
            "environment_compared": list(ENV_COMPARED), "frozen_paths": FROZEN_PATHS, "artifacts": arts or {},
            "config": doc["config"], "skipped_draws": doc["skipped_draws"],
            "trials": [manifest_trial(t) for t in doc["trials"]]}


def write_manifest(out: Path, body: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    data = json.dumps({**body, "created": _now()}, indent=1, sort_keys=True, default=list).encode()
    tmp = out.parent / f".{out.name}.{MANIFEST}.tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.link(tmp, out / MANIFEST)                  # fails if a manifest exists: one first start only
    os.unlink(tmp)


def _git(*args: str) -> str:
    """Read-only git: --no-optional-locks, so `git status` never refreshes (rewrites) the index of the tree a run or a
    pilot works from (P-188 D-4 a). Trailing newlines are stripped, leading blanks kept (porcelain's status columns)."""
    import subprocess
    cmd = ["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(REPO), *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.rstrip("\n")


def frozen_status() -> list[str]:
    """`git status --porcelain -- FROZEN_PATHS`, one entry per line (untracked files under a frozen path included); an
    empty list means the frozen paths are clean (P-188 D-4 a)."""
    return [x for x in _git("status", "--porcelain", "--", *FROZEN_PATHS).splitlines() if x.strip()]


def ledger_problems(out: Path, manifest: dict) -> list[str]:
    seen: dict = {}
    for x in read_lines(out / LEDGER):
        k = (x["exp"], x["tid"])
        seen[k] = seen.get(k, 0) + 1
    keys = {key_of(t) for t in manifest["trials"]}
    probs = [f"ledger key {k} has {n} lines" for k, n in seen.items() if n > 1]
    probs += [f"ledger key {k} has no record" for k in seen if not record_path(out, k).exists()]
    probs += [f"ledger key {k} is not a manifest trial" for k in seen if k not in keys]
    return probs


def ledger_hash_problems(out: Path) -> list[str]:
    """A ledgered record or array file that is missing or differs from its ledger SHA-256 makes the run INVALID; the
    resume refuses it."""
    probs = []
    for x in read_lines(out / LEDGER):
        k = (x["exp"], x["tid"])
        p = record_path(out, k)
        if not p.exists():
            continue                                          # reported by ledger_problems
        if _sha(p.read_bytes()) != x["sha256"]:
            probs.append(f"record {k}: SHA-256 differs from the ledger")
        for n, h in (x.get("arrays") or {}).items():
            ap = array_path(out, k, n)
            if not ap.exists() or _sha(ap.read_bytes()) != h:
                probs.append(f"record {k}: array {n} missing or differs from the ledger")
    return probs


def resume_problems(manifest: dict, body: dict, head: str, check_git: bool = True) -> list[str]:
    probs = []
    for field in ("mode", "trials", "config", "skipped_draws"):
        if _norm(manifest.get(field)) != _norm(body[field]):
            probs.append(f"{field} differ from the manifest")
    ma, ba = manifest.get("artifacts", {}), body.get("artifacts", {})
    if _norm(ma) != _norm(ba):
        changed = sorted(k for k in set(ma) | set(ba) if ma.get(k) != ba.get(k))
        probs.append(f"artifact SHA-256s differ from the manifest: {changed}")
    for k in ENV_COMPARED:
        if manifest.get("environment", {}).get(k) != body["environment"].get(k):
            probs.append(f"environment field {k} differs from the manifest")
    base = manifest["commit"].split("+")[0]
    if check_git and base != head:
        diff = _git("diff", "--name-only", base, head, "--", *manifest["frozen_paths"])
        if diff:
            probs.append(f"frozen paths differ between the manifest commit and HEAD: {diff}")
    return probs


TMP_SUFFIXES = (".json.tmp",) + tuple(f".{n}.npz.tmp" for n in ARRAY_NAMES)


def is_inflight_tmp(rel: str, manifest: dict) -> bool:
    """The only temporary files the procedure leaves: <exp>/.<tid>.json.tmp and <exp>/.<tid>.<array>.npz.tmp of a
    manifest trial."""
    keys = {key_of(t) for t in manifest["trials"]}
    parts = Path(rel).parts
    if len(parts) != 2 or not parts[1].startswith("."):
        return False
    for suf in TMP_SUFFIXES:
        if parts[1].endswith(suf) and (parts[0], parts[1][1:-len(suf)]) in keys:
            return True
    return False


def orphan_arrays(out: Path, manifest: dict) -> list[Path]:
    """Array files linked before a crash whose record was never linked."""
    return [array_path(out, key_of(t), n) for t in manifest["trials"] for n in ARRAY_NAMES
            if array_path(out, key_of(t), n).exists() and not record_path(out, key_of(t)).exists()]


def foreign_files(out: Path, starts: list[dict], manifest: dict) -> list[str]:
    logged = {o["moved_to"] for s in starts for o in s.get("orphans", [])}
    keys = {key_of(t) for t in manifest["trials"]}
    allowed = {record_path(out, k) for k in keys} | {array_path(out, k, n) for k in keys for n in ARRAY_NAMES}
    exps = {t["exp"] for t in manifest["trials"]}
    bad = []
    for p in sorted(out.iterdir()):
        if p.is_file():
            if p.name not in (MANIFEST, STARTS, LEDGER):
                bad.append(p.name)
        elif p.name == INTERRUPTED:
            bad += [str(f.relative_to(out)) for f in sorted(p.iterdir()) if str(f.relative_to(out)) not in logged]
        elif p.name not in exps:
            bad.append(f"{p.name}/ (directory not in the manifest)")
        else:
            for f in sorted(p.iterdir()):
                rel = str(f.relative_to(out))
                if not (f in allowed or is_inflight_tmp(rel, manifest)):
                    bad.append(rel)
    return bad


def plan_resume(out: Path, manifest: dict, start_k: int) -> dict:
    orphans, reconciled, probs = [], [], []
    tmps = sorted(p for p in out.glob("*/.*.tmp") if is_inflight_tmp(str(p.relative_to(out)), manifest))
    for f in tmps + orphan_arrays(out, manifest):
        dest = out / INTERRUPTED / f"k{start_k}__{f.parent.name}__{f.name}"
        orphans.append({"path": str(f.relative_to(out)), "moved_to": str(dest.relative_to(out)),
                        "sha256": _sha(f.read_bytes())})
    ledger = {(x["exp"], x["tid"]) for x in read_lines(out / LEDGER)}
    for t in manifest["trials"]:
        key = key_of(t)
        p = record_path(out, key)
        if p.exists() and key not in ledger:
            data = p.read_bytes()
            try:
                rec = json.loads(data)
            except ValueError:
                probs.append(f"record {key} without a ledger line does not parse")
                continue
            arr = {}
            for n, f in (rec.get("array_files") or {}).items():
                ap = array_path(out, key, n)
                if f.get("file") != ap.name or not ap.exists() or _sha(ap.read_bytes()) != f.get("sha256"):
                    probs.append(f"record {key}: array {n} missing or differs from the record")
                arr[n] = f.get("sha256")
            reconciled.append({"key": list(key), "sha256": _sha(data), "arrays": arr})
    return {"orphans": orphans, "reconciled": reconciled, "problems": probs}


def apply_resume(out: Path, plan: dict, start_k: int) -> None:
    for o in plan["orphans"]:
        src, dest = out / o["path"], out / o["moved_to"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.link(src, dest)
        os.unlink(src)
    for r in plan["reconciled"]:
        _append_line(out / LEDGER, {"start": start_k, "exp": r["key"][0], "tid": r["key"][1], "sha256": r["sha256"],
                                    "arrays": r["arrays"], "reconciled": True})


def leftover_workers(out: Path) -> list[dict]:
    """Processes (other than this one) whose environment carries RUNNER_ENV=<this results folder>: workers left by an
    earlier start of this run (§7.3). Linux /proc only; elsewhere nothing is found."""
    mark = f"{RUNNER_ENV}={out.resolve()}".encode()
    found = []
    proc = Path("/proc")
    if not proc.is_dir():
        return found
    for p in proc.iterdir():
        if not p.name.isdigit() or int(p.name) == os.getpid():
            continue
        try:
            env = (p / "environ").read_bytes().split(b"\0")
            if mark in env:
                cmd = (p / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
                found.append({"pid": int(p.name), "cmdline": cmd[:300]})
        except OSError:
            continue
    return found


def stop_workers(found: list[dict], wait_s: float = 5.0) -> list[dict]:
    for w in found:
        try:
            os.kill(w["pid"], signal.SIGTERM)
        except OSError:
            pass
    t_end = time.time() + wait_s
    for w in found:
        while time.time() < t_end and Path(f"/proc/{w['pid']}").exists() and not _zombie(w["pid"]):
            time.sleep(0.05)
        if Path(f"/proc/{w['pid']}").exists() and not _zombie(w["pid"]):
            try:
                os.kill(w["pid"], signal.SIGKILL)
            except OSError:
                pass
        w["stopped"] = True
    return found


def _zombie(pid: int) -> bool:
    try:
        return Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] == "Z"
    except (OSError, IndexError):
        return True


def memory_problems(cfg: dict, free_gb: float | None) -> list[str]:
    need = cfg.get("min_free_mem_gb")
    if need is None:
        return ["config min_free_mem_gb is not set (§7.3: measured peak RSS per tour + margin; one worker, P-183 D11)"]
    if free_gb is None:
        return ["free memory cannot be read (/proc/meminfo MemAvailable)"]
    if free_gb < need:
        return [f"{free_gb:.2f} GB memory available < min_free_mem_gb {need} GB (§7.3; other WSL jobs may "
                f"be running, P-185 (3): start again when memory is free)"]
    return []


def wait_for_memory(cfg: dict, label: str, *, mem_available=mem_available_gb, log=print, poll_s: float = MEM_POLL_S,
                    max_s: float = MEM_WAIT_MAX_S, sleep=None, clock=None, now=None) -> dict | None:
    """P-186 (3) (brief #3 a), called by the parent before each tour. Free memory (the same reader and the same
    config min_free_mem_gb as the start check, memory_problems) at or above the threshold: returns None at once, no
    log line. Below it (or unreadable): waits, re-reading every `poll_s` s and logging one MEMWAIT line per reading,
    for at most `max_s` s in total; on recovery returns the wait {threshold_gb, waited_s, polls: [{time, free_gb,
    waited_s}]} (stored in the tour's record as mem_wait); otherwise raises Interrupted. `sleep`, `clock` (monotonic
    seconds) and `now` (UTC time string) are injectable for tests."""
    sleep = sleep or time.sleep
    clock = clock or time.monotonic
    now = now or _now
    need = cfg["min_free_mem_gb"]
    free = mem_available()
    if not memory_problems(cfg, free):
        return None
    t0 = clock()
    polls: list[dict] = []
    while True:
        waited = clock() - t0
        ok = not memory_problems(cfg, free)
        stamp = now()
        polls.append({"time": stamp, "free_gb": free, "waited_s": round(waited, 3)})
        act = "continue" if ok else ("interrupt" if waited >= max_s else f"wait {min(poll_s, max_s - waited):g} s")
        free_s = "unreadable" if free is None else f"{free:.2f} GB"
        log(f"MEMWAIT {label} poll {len(polls)}: {stamp} free {free_s}, min_free_mem_gb {need} GB, waited "
            f"{waited:.0f} s of max {max_s:.0f} s -> {act}")
        if ok:
            return {"threshold_gb": need, "waited_s": round(waited, 3), "poll_s": poll_s, "max_s": max_s,
                    "polls": polls}
        if waited >= max_s:
            raise Interrupted(f"low memory before tour {label}: free {free_s} < min_free_mem_gb {need} GB after "
                              f"waiting {waited:.0f} s ({len(polls)} readings, every {poll_s:g} s, max {max_s:.0f} s; "
                              "§7.3, P-186 (3)); no record written for this tour")
        sleep(min(poll_s, max_s - waited))
        free = mem_available()


def records_wall_s(out: Path, manifest: dict) -> tuple[float, int]:
    """(summed wall_s, number of records) over the run's records present in `out` (read-only)."""
    total, n = 0.0, 0
    for t in manifest["trials"]:
        p = record_path(out, key_of(t))
        if not p.exists():
            continue
        try:
            w = json.loads(p.read_bytes()).get("wall_s")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(w, (int, float)) and not isinstance(w, bool):
            total, n = total + float(w), n + 1
    return total, n


def compute_line(records_s: float, n_records: int, cap_h: float, d10_h: float | None) -> str:
    """P-187 #18 a as amended: one COMPUTE line, or a REPORT-AND-CONTINUE line once the compute used exceeds the cap.
    The compute used is the D10 pilot's (D10_COMPUTE_H) plus the summed wall_s of this run's records over all its
    starts. A tour lost to an interruption has no record and is not counted (nor is the time between tours): a lower
    bound. The runner does not stop itself: the line is the trigger for the operator to tell the user the hours used,
    never a per-tour result; the run continues to 30 tours, without an exception (P-300, rule 6)."""
    used = records_s / 3600.0 + (d10_h or 0.0)
    d10 = "D10 pilot not set (D10_COMPUTE_H; counted as 0)" if d10_h is None else f"D10 pilot {d10_h:.1f} h"
    msg = (f"compute used {used:.1f} h of the {cap_h:g} h cap: {d10} + {records_s / 3600.0:.1f} h in {n_records} "
           "records (wall_s; lost tours not counted)")
    if used > cap_h:
        return (f"REPORT-AND-CONTINUE {msg}. The cap is exceeded (P-187 #18 a as amended, a machine-time trigger, not a "
                "target): tell the user the hours used, never a per-tour result; the run continues to 30 tours "
                "(P-300, rule 6)")
    return f"COMPUTE {msg}"


def execute(out: Path, doc: dict, commit: str, env: dict, head: str, *, executor=SeqTourExecutor,
            n_workers: int | None = None, arts: dict | None = None, check_git: bool = True, log=print,
            stop_after: int | None = None, stop_point: str | None = None, kill=None, in_process: bool = False,
            mem_available=mem_available_gb, find_workers=leftover_workers, mem_poll_s: float = MEM_POLL_S,
            mem_wait_max_s: float = MEM_WAIT_MAX_S, sleep=None, clock=None, compute_cap_h: float | None = None,
            tree_status=None) -> int:
    """Runs (or resumes) the trial list `doc` (from load_trials) into `out`. Returns the number of records written by
    this start. `in_process` (unit tests only) calls the executor in this process; real tours always use spawned
    workers. Free memory is checked at the start (refusal) and before each tour (wait_for_memory; `mem_poll_s`,
    `mem_wait_max_s`, `sleep`, `clock` are for tests). A scored run refuses more than SCORED_WORKERS workers and logs
    the compute used against the cap (compute_line; `compute_cap_h` default COMPUTE_CAP_H) at the start and after each
    record. P-188 D-4 a: `git status --porcelain -- FROZEN_PATHS` is read once (`tree_status`, default frozen_status;
    not read when check_git is False and no `tree_status` is given: unit tests only); any line refuses the start (first
    start or resume, either mode) before a file is written, and the lines read are logged in the STARTS line
    (`frozen_porcelain`: [] when clean, None when not read; absent in STARTS lines of older runners)."""
    cfg = doc["config"]
    workers = max(1, n_workers or cfg.get("workers", 1))
    probs = config_problems(cfg) + memory_problems(cfg, mem_available())
    if doc["mode"] == "scored" and workers != SCORED_WORKERS:
        probs.append(f"{workers} workers: a scored run uses {SCORED_WORKERS} (scored concurrency 1, P-187 #15 a)")
    status_fn = tree_status if tree_status is not None else (frozen_status if check_git else None)
    porcelain = None
    if status_fn is not None:
        try:
            porcelain = [str(x) for x in status_fn()]
        except Exception as e:  # noqa: BLE001  (git missing, not a repository, ...)
            raise Refusal(f"refusing start: the git status of the frozen paths cannot be read: "
                          f"{type(e).__name__}: {e}") from e
        if porcelain:
            probs.append("uncommitted changes in frozen paths (P-188 D-4 a): " + "; ".join(porcelain))
    if probs:
        raise Refusal("refusing start: " + "; ".join(probs))
    body = manifest_body(doc, commit, env, arts)
    man = out / MANIFEST
    stopped: list[dict] = []
    if not man.exists():
        if out.exists() and any(out.iterdir()):
            raise Refusal(f"refusing first start: {out} is not empty and has no manifest")
        write_manifest(out, body)
        manifest = json.loads(man.read_text())
        start_k, plan, cut = 1, {"orphans": [], "reconciled": [], "problems": []}, []
    else:
        manifest = json.loads(man.read_text())
        starts = read_lines(out / STARTS)
        if len(starts) >= MAX_STARTS:
            raise Refusal(f"refusing resume: {len(starts)} starts used (the first and {MAX_STARTS - 1} resumes); "
                          "G4 is not passed by this pre-registration (§7.3)")
        probs = resume_problems(manifest, body, head, check_git)
        probs += [f"file that would make the run INVALID: {f}" for f in foreign_files(out, starts, manifest)
                  if not is_inflight_tmp(f, manifest)]
        probs += ledger_problems(out, manifest) + ledger_hash_problems(out)
        sp = out / STARTS
        probs += starts_chain_problems(whole_lines(_bytes(sp))[0], man.read_bytes(), doc["mode"])[0]
        if probs:
            raise Refusal("refusing resume:\n  " + "\n  ".join(probs))
        stopped = stop_workers(find_workers(out))                # before the plan: they may hold temporary files
        commit = manifest["commit"]
        start_k = len(starts) + 1
        plan = plan_resume(out, manifest, start_k)
        if plan["problems"]:
            raise Refusal("refusing resume:\n  " + "\n  ".join(plan["problems"]))
        cut = set_aside(out, start_k)
    present = sorted([t["exp"], t["tid"]] for t in manifest["trials"] if record_path(out, key_of(t)).exists())
    sp = out / STARTS
    _append_line(sp, {"k": start_k, "time": _now(), "head": head, "present": present,
                      "orphans": plan["orphans"], "reconciled": plan["reconciled"],
                      **({"set_aside": cut} if cut else {}), "launch": os.environ.get("G4_LAUNCH"), "stopped_workers": stopped, "free_mem_gb": mem_available(),
                      "loadavg": list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
                      "frozen_porcelain": porcelain, "threads": thread_env(),
                      "manifest_sha256": _sha(man.read_bytes()),                    # §7.3 (R3-69) hash chain
                      "prev_starts_sha256": _sha(sp.read_bytes() if sp.exists() else b"")})
    if start_k > 1:
        apply_resume(out, plan, start_k)
    scored_seeds = sorted(t["seed"] for t in doc["trials"]) if doc["mode"] == "scored" else None
    jobs = [{**t, "commit": commit, "head": head, "start_k": start_k, "scored_seeds": scored_seeds,
             "failure_reason_map": cfg["failure_reason_map"]} for t in doc["trials"]]
    todo = [j for j in jobs if not record_path(out, key_of(j)).exists()]
    log(f"start {start_k}: commit {commit}; {len(todo)} of {len(jobs)} trials to run; orphans moved "
        f"{len(plan['orphans'])}; ledger lines reconciled {len(plan['reconciled'])}; workers stopped {len(stopped)}")
    written = 0
    void_policy = VOID_POLICIES[cfg["void_policy"]]
    scored = doc["mode"] == "scored"
    cap_h = COMPUTE_CAP_H if compute_cap_h is None else compute_cap_h
    comp = list(records_wall_s(out, manifest)) if scored else None      # P-187 #18 a (scored only)
    if scored:
        log(compute_line(comp[0], comp[1], cap_h, D10_COMPUTE_H))

    def _write(key, rec, arrays):
        nonlocal written
        if is_void(rec):
            rec = void_policy(rec, cfg)
        sp = stop_point if (stop_after is not None and written + 1 == stop_after) else None
        write_trial_files(out, key, rec, arrays, start_k, sp, kill)
        written += 1
        log(f"RECORD {key[0]}/{key[1]} void={bool(rec.get('void'))} safe_stop={rec.get('safe_stop')} "
            f"exception={bool(rec.get('harness_exception'))}")
        if scored:
            w = rec.get("wall_s")
            if isinstance(w, (int, float)) and not isinstance(w, bool):
                comp[0], comp[1] = comp[0] + float(w), comp[1] + 1
            log(compute_line(comp[0], comp[1], cap_h, D10_COMPUTE_H))
        if stop_after is not None and written >= stop_after:
            raise Interrupted(f"stopped after {written} records (--stop-after)")

    def _mem_ready(j):
        """P-186 (3): waits (logged) while free memory is below the threshold; raises Interrupted after the cap."""
        mw = wait_for_memory(cfg, f"{j['exp']}/{j['tid']}", mem_available=mem_available, log=log, poll_s=mem_poll_s,
                             max_s=mem_wait_max_s, sleep=sleep, clock=clock)
        return {**j, "mem_wait": mw}

    if in_process:
        for j in todo:
            j = _mem_ready(j)
            try:
                key, rec, arrays = run_job(j, executor)
            except Exception as e:  # noqa: BLE001  (MemoryError, OSError incl. persistent load errors)
                raise Interrupted(f"{type(e).__name__}: {e}") from e
            _write(key, rec, arrays)
        return written
    old = os.environ.get(RUNNER_ENV)
    old_threads = thread_env()
    os.environ[RUNNER_ENV] = str(out.resolve())                   # inherited by the spawned workers only
    pin_threads()                                                 # §7.3 (R3-64): before any worker is spawned
    ex = ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn"),
                             max_tasks_per_child=1)               # §7.3: one tour per spawned process, always
    try:
        # P-186 (3): tours are submitted one at a time, at most `workers` in flight, each only after the memory check,
        # so the check is made when the tour starts (not once for a list queued in the pool). The blocking wait runs
        # only when no tour is in flight: with tours in flight and memory low, no tour is submitted and the parent
        # waits for a running tour to end (its record is written) and checks again. So a wait timeout never discards
        # a running or queued tour: nothing is queued in the pool at that point. With one worker (P-183 D11) every
        # check is made with no tour in flight.
        queue, pending = list(todo), set()
        while queue or pending:
            while queue and len(pending) < workers:
                if not pending:
                    j = _mem_ready(queue.pop(0))                  # may wait (logged); Interrupted after the cap
                elif memory_problems(cfg, mem_available()):       # one reading; never a blocking wait here
                    log(f"MEMWAIT {queue[0]['exp']}/{queue[0]['tid']} deferred: {_now()} free memory below "
                        f"min_free_mem_gb {cfg['min_free_mem_gb']} GB with {len(pending)} tour(s) in flight; "
                        "checked again when one ends")
                    break
                else:
                    j = {**queue.pop(0), "mem_wait": None}
                pending.add(ex.submit(run_job, j, executor))
            done, pending = futures_wait(pending, return_when=FIRST_COMPLETED)
            for fut in done:
                try:
                    key, rec, arrays = fut.result()
                except BaseException as e:  # noqa: BLE001  (BrokenProcessPool, MemoryError, OSError)
                    if isinstance(e, (KeyboardInterrupt, SystemExit)):
                        raise
                    raise Interrupted(f"{type(e).__name__}: {e}") from e
                _write(key, rec, arrays)
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
        if old is None:
            os.environ.pop(RUNNER_ENV, None)
        else:
            os.environ[RUNNER_ENV] = old
        for v, x in old_threads.items():                          # main() pinned them already: a no-op there
            if x is None:
                os.environ.pop(v, None)
            else:
                os.environ[v] = x
    return written


# ---- environment and location ----------------------------------------------------------------------------------------
ONEDRIVE_DIR = re.compile(r"(?i)^onedrive\b")


def location_problems(paths: dict) -> list[str]:
    probs = []
    for label, path in paths.items():
        real = Path(path).resolve()
        hits = [c for c in real.parts if ONEDRIVE_DIR.match(c)]
        if hits:
            probs.append(f"{label} {real} is inside a OneDrive folder ({hits[0]!r})")
    import rubiknetic
    if not Path(rubiknetic.__file__).resolve().is_relative_to((REPO / "src").resolve()):
        probs.append(f"the rubiknetic package is imported from {rubiknetic.__file__}, not from {REPO / 'src'}")
    return probs


def environment() -> dict:
    import platform

    import mujoco
    import numpy
    import scipy
    cpu = platform.processor() or platform.machine()
    try:
        cpu = next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                   if x.startswith("model name"))
    except (OSError, StopIteration):
        pass
    return {"mujoco": mujoco.__version__, "numpy": numpy.__version__, "scipy": scipy.__version__,
            "python": platform.python_version(), "cpu": cpu, "os": platform.platform(), "n_cpu": os.cpu_count(),
            "mem_total_gb": _mem_total_gb(), "threads": thread_env()}


def thread_env(environ=None) -> dict:
    """§7.3 (R3-64): the thread variables as set in this process (None: unset)."""
    environ = os.environ if environ is None else environ
    return {v: environ.get(v) for v in THREAD_VARS}


def pin_threads(environ=None) -> dict:
    """§7.3 (R3-64): sets OMP_NUM_THREADS, OPENBLAS_NUM_THREADS and MKL_NUM_THREADS to THREAD_PIN ("1"); spawned
    workers inherit them. Returns thread_env()."""
    environ = os.environ if environ is None else environ
    for v in THREAD_VARS:
        environ[v] = THREAD_PIN
    return thread_env(environ)


def optimize_problems(flags=None) -> list[str]:
    """§7.3 (R3-74): python -O / PYTHONOPTIMIZE would strip seq_tour's seed guard and its plan and fault-op asserts;
    both modes refuse it."""
    flags = sys.flags if flags is None else flags
    level = getattr(flags, "optimize", 0)
    if level:
        return [f"python runs optimised (sys.flags.optimize = {level}: -O or PYTHONOPTIMIZE), which strips seq_tour's "
                "seed guard and its plan and fault-op asserts (§7.3); run without -O and with PYTHONOPTIMIZE unset"]
    return []


def _mem_total_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) / 1024 ** 2
    except OSError:
        pass
    return None


def require_clean_commit() -> str:
    dirty = frozen_status()
    if dirty:
        raise Refusal("refusing to run scored trials: uncommitted changes in frozen paths:\n" + "\n".join(dirty))
    return _git("rev-parse", "HEAD")


def require_clean_frozen(what: str) -> list[str]:
    """P-188 D-4 a: a start (first or resume, either mode) is refused while a frozen path is dirty. Returns the (empty)
    status it read."""
    dirty = frozen_status()
    if dirty:
        raise Refusal(f"refusing {what}: uncommitted changes in frozen paths (P-188 D-4 a):\n" + "\n".join(dirty))
    return dirty


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment", choices=["scored", "smoke"])
    ap.add_argument("--trials", type=Path, help="trial list (smoke only; a scored run reads SCORED_TRIALS_FILE)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--smoke-dir", type=Path)
    ap.add_argument("--stop-after", type=int)
    ap.add_argument("--stop-point", choices=STOP_POINTS, default="after_ledger")
    a = ap.parse_args(argv)
    try:
        _main(a)
    except Refusal as e:
        print(f"REFUSED: {e}", file=sys.stderr, flush=True)
        raise


def _main(a) -> None:
    probs = optimize_problems()                  # §7.3 (R3-74): both modes, before anything else
    if probs:
        raise Refusal("refusing: " + "; ".join(probs))
    pin_threads()                                # §7.3 (R3-64): before numpy is imported and before any worker spawns
    smoke = a.experiment == "smoke"
    if smoke != (a.smoke_dir is not None) or smoke != (a.trials is not None):
        raise Refusal("'smoke' requires --trials and --smoke-dir; 'scored' takes neither (it reads "
                      f"{SCORED_TRIALS_FILE.relative_to(REPO)})")
    if a.stop_after is not None and not smoke:
        raise Refusal("--stop-after is for the smoke test only")
    if not smoke and not FROZEN:
        raise Refusal("refusing scored start: the G4 pre-registration is not frozen (FROZEN = False)")
    if smoke:
        sd = a.smoke_dir.resolve()
        if sd == OUT.resolve() or sd.is_relative_to(OUT.resolve()):
            raise Refusal(f"refusing: --smoke-dir {a.smoke_dir} would write into the scored folder")
    if not smoke and not SCORED_TRIALS_FILE.is_file():
        raise Refusal(f"refusing scored start: the registered list {SCORED_TRIALS_FILE} does not exist")
    doc = load_trials(a.trials if smoke else SCORED_TRIALS_FILE)
    if doc["mode"] != a.experiment:
        raise Refusal(f"the trials file is a {doc['mode']} list, not {a.experiment}")
    if not smoke:
        probs = scored_list_problems(doc, REPO)
        if probs:
            raise Refusal("refusing scored start: the registered list breaks or lacks its rules (scored_list.py):\n  "
                          + "\n  ".join(probs))
    if a.dry_run:
        by: dict = {}
        for t in doc["trials"]:
            by.setdefault(t["exp"], []).append(t)
        for e, ts in sorted(by.items()):
            print(f"{e}: {len(ts)} trials (holds {sorted({t['hold'] for t in ts})})")
        print(f"{len(doc['trials'])} trials; {len(doc['skipped_draws'])} skipped draws listed")
        return
    out = a.smoke_dir / "results" if smoke else OUT
    probs = location_problems({"repository": REPO, "results folder": out.parent})
    if probs:
        raise Refusal("refusing: " + "; ".join(probs))
    head = _git("rev-parse", "HEAD")
    if smoke:                                    # P-188 D-4 a: refused before any import or file read (execute checks
        require_clean_frozen("smoke start or resume")       # again and logs the status it read in the STARTS line)
        commit = head + "+smoke"
    else:
        commit = require_clean_commit()
    env = environment()
    import shutil
    free_disk = shutil.disk_usage(out.parent if out.parent.exists() else REPO).free / 1e9
    if free_disk < doc["config"]["min_free_disk_gb"]:
        raise Refusal(f"refusing: {free_disk:.1f} GB disk free < {doc['config']['min_free_disk_gb']} GB")
    try:
        arts = artifacts(plan_hashes=doc["plan_hashes"])
    except Exception as e:  # noqa: BLE001  (e.g. the seq_tour patch not applied, a model file unreadable)
        raise Refusal(f"refusing: artifact SHA-256s cannot be computed: {type(e).__name__}: {e}") from e
    if not smoke:
        probs = pilot_differences(env, arts, set(doc["plan_hashes"]))
        if probs:
            raise Refusal("refusing scored start: not what the pilot of record was flown with:\n  " + "\n  ".join(probs))
    t0 = time.perf_counter()
    try:
        n = execute(out, doc, commit, env, head, arts=arts, stop_after=a.stop_after,
                    stop_point=a.stop_point if a.stop_after else None, log=lambda s: print(s, flush=True))
    except Interrupted as e:
        print(f"INTERRUPTED after {time.perf_counter() - t0:.0f} s: {e}. Resume with the same command.", flush=True)
        sys.exit(3)
    print(f"complete: {n} records written this start in {time.perf_counter() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
