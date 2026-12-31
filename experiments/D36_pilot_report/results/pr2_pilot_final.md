# D36 pilot report (runner; UNSCORED)

**Run state: COMPLETE** (10 of 10 records, all ledgered; PILOT_DONE present)

**Pilot closure (P-188 O-2): CLOSED** (run state COMPLETE (every trial has a record and a ledger line); closing condition: run state COMPLETE; PILOT_DONE alone is not)

- source: `/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results`; logs: `/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/logs`; trials: `/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/trials.json`
- generated 2026-12-20T06:20:19+00:00; runtime 61.63 s; peak RSS 140 MB
- trials 10, records 10, ledgered 10; without record: none
- run code commit (manifest): 2276c247782d8b2cc96298f9b75b7ba79af4352c+smoke
- pilot (from the manifest): label **PR2**, 10 trials, seeds [28151, 28152, 28153, 28154, 28155, 28156, 28157, 28158, 28159, 28160]; fixed D10 wording is replaced by this label (section h holds the round-2 summaries)

Labels follow the recorded decisions (docs/DECISION_LOG.md): d8_handoff_pose = JUDGED (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191); carry_rca_trigger = pre-registered RCA trigger (P-187 N-R3-2 A); rank8_carry = excluded; pilot contacts are disclosure only (P-188 G-1 c); pilot_closure = closed only at run state COMPLETE (P-188 O-2); min_free_mem_gb = scored value = c_resources.memory_rule_candidates_gb.a (P-186 (2); P-188 MEM a); min_free_disk_gb = scored value 5.0 GB (P-189)

## a. Verdict and per-trial criteria (verdict.py / criteria.py)

- verdict.verdict(): **NOT PASSED** (UNSCORED smoke verdict, run code 2276c247782d; final False; smoke run: not a G4 verdict (unscored)); integrity: holds; starts 2
- per-turn maxima (clean records): `{"n_turns": 56, "turn_error_deg": 0.35428158268205934, "nontarget_drift_deg": 1.3910911078499097, "pen_cubie_mm": 0.17902899128992378, "pen_pad_mm": 1.937112671526387, "core_slip_mm": 0.3653905791582465, "core_rot_deg": 2.262743250849294, "rollback_rot_deg": 0.06398665331333155, "ft_tau_z_max_Nm": 0.6041802868115381, "max_tool_torque_on_layer_Nm": 0.6148048146831545, "grasp_err_mm": 1.5386647964319207, "armB_track_err_mm": 2.6009976703813407, "j7_lag_max_deg": 0.07151357899120071}`
- throughput: `{"n": 10, "rtf_median": 0.06257286966708113}`
- verdict.verdict() (integrity run twice, then criteria.aggregate); nothing kept under verdict_runs/ (run_and_keep not called). Smoke mode: never a G4 verdict. UNSCORED smoke verdict of a run made at 2276c247782d8b2cc96298f9b75b7ba79af4352c+smoke (pilot PR2; judged here by the loaded verdict and criteria code; the pilot records are re-judged at the freeze commit, P-187 N-R3-6 a).
- TBD in criteria.py: 0 (JUDGE_HANDOFF_POSE = True in the loaded criteria code)
- D8 per-handoff pose: **JUDGED** (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191): per-handoff pose change <= 1 mm / 2 deg, judged in clean tours on every completed handoff; in TF1 on the non-faulted handoffs and on the faulted handoff after its successful retry (N-R3-1 b); in TF2-TF5 on the completed handoffs before the fault op (D-2 a, P-191). The loaded criteria.py judges D8 (JUDGE_HANDOFF_POSE = True): the verdict below includes it; d8_judged_summary is the same reading.

| trial | present | ledgered | kind | pass (verdict code) | failures | failure ids | D8 max mm / deg | D8 statuses | D8 judged gate |
|---|---|---|---|---|---|---|---|---|---|
| PR2/s28151 | True | True | clean | False | 3 | {"5.2 drift": 1, "5.2 core-rot": 1, "5.4 missed-detections": 1} | 0.343 / 0.314 | {'PASS': 20, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR2/s28152 | True | True | clean | True | 0 | {} | 0.070 / 0.481 | {'PASS': 14, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR2/s28153 | True | True | clean | False | 9 | {"5.1 ops-recorded": 1, "5.2 core-rot": 1, "5.3 retries": 1, "5.4 ops-completed": 2, "5.4 safe-stop": 1, "5.4 missed-detections": 1, "5.4 final-state": 2} | 0.326 / 0.211 | {'PASS': 6, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR2/s28154 | True | True | clean | True | 0 | {} | 0.279 / 0.596 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR2/s28155 | True | True | clean | True | 0 | {} | 0.320 / 0.503 | {'PASS': 12, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR2/s28156 | True | True | clean | True | 0 | {} | 0.072 / 0.566 | {'PASS': 14, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR2/s28157 | True | True | clean | False | 2 | {"5.2 core-rot": 1, "5.4 missed-detections": 1} | 0.286 / 0.194 | {'PASS': 14, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR2/s28158 | True | True | clean | True | 0 | {} | 0.121 / 0.592 | {'PASS': 18, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR2/s28159 | True | True | clean | True | 0 | {} | 0.264 / 0.236 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR2/s28160 | True | True | clean | True | 0 | {} | 0.080 / 0.452 | {'PASS': 18, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |

Failures PR2/s28151 (first 12 of 3):
- [5.2 drift] t18 D2: 1.391 deg > 1.0
- [5.2 core-rot] t18 D2: 2.195 deg > 2.0
- [5.4 missed-detections] missed_detections = [{'k': 18, 'op': 27, 'turn': 't18', 'ok_oracle': True, 'failed': ['ok_drift', 'ok_core_rot', 'ok_all']}]

Failures PR2/s28153 (first 12 of 9):
- [5.1 ops-recorded] SAFE_STOP {'k': 7, 'op': 11, 'reason': 'A2/I1 failed', 't': 214.23199999839002, 'state': 'KNOWN'} is not a stop the fault rules allow (fault None)
- [5.2 core-rot] t2 R': 2.155 deg > 2.0
- [5.3 retries] handoff 7: retry in a clean tour not followed by a passing attempt
- [5.4 ops-completed] 11 of 30 planned operations
- [5.4 ops-completed] handoffs_completed 6 of 18 planned
- [5.4 safe-stop] safe_stop = {'k': 7, 'op': 11, 'reason': 'A2/I1 failed', 't': 214.23199999839002, 'state': 'KNOWN'}
- [5.4 missed-detections] missed_detections = [{'k': 2, 'op': 3, 'turn': 't2', 'ok_oracle': True, 'failed': ['ok_core_rot', 'ok_all']}]
- [5.4 final-state] observed moves ["R'", 'U2'] do not form a 6-move sequence
- [5.4 final-state] final_observed_state != symbolic application of "R' U2 R' F' L2 R'" to the solved state

Failures PR2/s28157 (first 12 of 2):
- [5.2 core-rot] t8 L2: 2.263 deg > 2.0
- [5.4 missed-detections] missed_detections = [{'k': 8, 'op': 15, 'turn': 't8', 'ok_oracle': True, 'failed': ['ok_core_rot', 'ok_all']}]

- **D8 gate (JUDGED, P-186 (4)): PASS** over 148 judged handoffs in 10 records (not completed, not judged: 0); max 0.343 mm / 0.596 deg (limits {'translation_mm': 1.0, 'rotation_deg': 2.0}); statuses {'PASS': 148, 'FAIL': 0, 'NOT_CHECKABLE': 0}
- D8 consequence: NOT_CHECKABLE means a mechanical fix and a pilot rerun; FAIL goes back to the user (P-186 (4), stated for D10; INFERENCE for the pilot of record, candidate §9.2)

## b. Kill and resume

- starts: 2; orphans moved 1; workers stopped 0; _interrupted/: ['k2__PR2__.s28151.json.tmp']

| k | time | head | present | orphans | reconciled | stopped workers | free GB | frozen paths at start (P-188 D-4 a) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-18T20:33:25+00:00 | 2276c24778 | 0 | 0 | [] | 0 | 10.71 | clean |
| 2 | 2026-12-19T01:33:51+00:00 | da155abd6e | 1 | 1 | [['PR2', 's28151']] | 0 | 12.17 | clean |
- integrity.starts_tree_notes (report only, P-188 D-4 a): none (every logged start clean)
- interrupted trial **PR2/s28151**: record written at start 1, ledger line reconciled at start 2 ({'start': 2, 'reconciled': True}); SHA equal True; in resume's present list True; re-run on resume **False** (RECORD log lines: []); resume line {'k': 2, 'commit': '2276c247782d8b2cc96298f9b75b7ba79af4352c+smoke', 'todo': 9, 'of': 10, 'orphans_moved': 1, 'reconciled': 1, 'workers_stopped': 0}; orphans [('_interrupted/k2__PR2__.s28151.json.tmp', True)]
- records without a ledger line now: none
- run.py ledger_problems: `[]`
- run.py ledger_hash_problems: `[]`
- run.py foreign_files: `[]`
- run.py orphan_arrays: `[]`
- run.py plan_resume_if_resumed_now: `{"orphans": [], "reconciled": [], "problems": []}`
- frozen paths: runner resume check passed at starts [2]; refusals in logs none; git diff manifest commit -> start heads / HEAD now: {'2276c24778': [], '33994962b3': [], 'da155abd6e': []}; integrity.code_problems now: []
- log start1.log: start lines [{'k': 1, 'commit': '2276c247782d8b2cc96298f9b75b7ba79af4352c+smoke', 'todo': 10, 'of': 10, 'orphans_moved': 0, 'reconciled': 0, 'workers_stopped': 0}]; RECORD 0; exit 3; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete []
- log start2.log: start lines [{'k': 2, 'commit': '2276c247782d8b2cc96298f9b75b7ba79af4352c+smoke', 'todo': 9, 'of': 10, 'orphans_moved': 1, 'reconciled': 1, 'workers_stopped': 0}]; RECORD 9; exit 0; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete ['complete: 9 records written this start in 72785 s']
- PILOT_DONE: True (2026-12-20T06:18:48+00:00); PILOT_DONE alone does not close the pilot (P-188 O-2): see the run state at the top

## c. Resources

| trial | peak RSS MB | wall s | sim s | RTF | wall model s | free GB at start | load start | start k | mem wait s |
|---|---|---|---|---|---|---|---|---|---|
| PR2/s28151 | 727 | 8985 | 642.7 | 0.0715 | 12570 | 10.71 | 1.54 | 1 | none |
| PR2/s28152 | 680 | 6572 | 484.1 | 0.0737 | 10320 | 12.15 | 1.18 | 2 | none |
| PR2/s28153 | 599 | 3440 | 215.2 | 0.0626 | 11820 | 9.92 | 7.86 | 2 | none |
| PR2/s28154 | 704 | 10547 | 582.3 | 0.0552 | 10695 | 9.19 | 8.22 | 2 | none |
| PR2/s28155 | 663 | 7461 | 442.5 | 0.0593 | 8820 | 9.21 | 7.03 | 2 | none |
| PR2/s28156 | 674 | 6520 | 469.2 | 0.0720 | 9945 | 11.23 | 2.95 | 2 | none |
| PR2/s28157 | 670 | 9207 | 485.3 | 0.0527 | 10320 | 10.85 | 3.16 | 2 | none |
| PR2/s28158 | 693 | 12473 | 598.2 | 0.0480 | 11820 | 10.82 | 6.89 | 2 | none |
| PR2/s28159 | 687 | 8455 | 496.7 | 0.0588 | 10695 | 8.77 | 6.60 | 2 | none |
| PR2/s28160 | 696 | 8059 | 571.5 | 0.0709 | 11070 | 11.29 | 3.07 | 2 | none |

- max peak RSS 727 MB (P = 0.710 GB); total wall 22.70 h; this run's min_free_mem_gb 2.0 (provisional), min_free_disk_gb 5.0
- **scored min_free_mem_gb (P-186 (2), P-188 MEM a): 2.0 GB** = `c_resources.memory_rule_candidates_gb.a`, max(2.0, 1.5 P) rounded up to 0.5 GB; run state COMPLETE: the value the recorded rule gives (recorded in the decision log after the pilot, P-188 MEM a)
- superseded candidates (brief tier-1 #2): b) 1.5 P = 1.06 GB; c) 4.0 GB
- scored min_free_disk_gb (P-189): 5.0 GB (reference)

- memory waits (runner g4-lowmem-wait; sources: mem_wait field in 10 of 10 records, 0 MEMWAIT poll lines, 0 deferred lines): records: 0 tours waited, total 0 s, max - s; logs: 0 waits (recovered 0, interrupted 0, no outcome yet 0), total 0 s, lowest free - GB; deferred submissions 0; low-memory INTERRUPTED lines 0

## d. Stand contact per carry

- **rank-8 carry A COAX-p97:n-x:y+y COAX-p97:n+y:y+z (DISCLOSURE ONLY, not a decision input: excluded from G4 by P-188 G-1 c, a 10 mm carry-only stand gate decided before any D10 record)**: executed 0, with robot_stand contact 0; D33 static {'robot_stand_A_no_hull_min_mm': 0.8653901710362899, 'robot_stand_A_hull_min_mm': -4.4477589559972355, 'cube_stand_min_mm': 11.116671331848488, 'distinct_paths': 11}; D33 prior sim {'n': 11, 'n_robot_stand_contact': 0}; planned uses (D33) {}

| trial | k | op | edge | executed | robot_stand | any contact | D33 static arm-stand (no hull) mm |
|---|---|---|---|---|---|---|---|
| PR2/s28151 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR2/s28151 | 2 | 8 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28151 | 3 | 10 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28151 | 4 | 15 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28151 | 5 | 22 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR2/s28151 | 6 | 28 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28152 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28152 | 2 | 7 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28152 | 3 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28152 | 4 | 14 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28152 | 5 | 19 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28152 | 6 | 22 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28153 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28153 | 2 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28153 | 3 | 10 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28153 | 4 | 13 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| PR2/s28153 | 5 | 20 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |
| PR2/s28153 | 6 | 26 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |
| PR2/s28154 | 1 | 0 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28154 | 2 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28154 | 3 | 16 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28154 | 4 | 20 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28154 | 5 | 23 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28155 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28155 | 2 | 7 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28155 | 3 | 14 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28155 | 4 | 18 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR2/s28156 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28156 | 2 | 10 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28156 | 3 | 14 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28156 | 4 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28156 | 5 | 21 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28157 | 1 | 0 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28157 | 2 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28157 | 3 | 8 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28157 | 4 | 12 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28157 | 5 | 16 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28157 | 6 | 22 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28158 | 1 | 0 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28158 | 2 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28158 | 3 | 13 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28158 | 4 | 16 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28158 | 5 | 19 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28158 | 6 | 26 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR2/s28159 | 1 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR2/s28159 | 2 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR2/s28159 | 3 | 15 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28159 | 4 | 19 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28159 | 5 | 23 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28160 | 1 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR2/s28160 | 2 | 9 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR2/s28160 | 3 | 18 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR2/s28160 | 4 | 24 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |

- by edge: `{"A COAX-p97:n-y:y+z COAX-p97:n+z:y-y": {"n_executed": 8, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-y:y+z COAX-p97:n-x:y+y": {"n_executed": 31, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-x:y+y COAX-p97:n+z:y-y": {"n_executed": 11, "n_robot_stand_contact": 0, "n_any_contact": 0}}`
- stand contact outside carry phases: none

## e. Carry slip (D32 carry_slip.analyse_record)

- post-carry static drift: pre-registered RCA trigger > 0.1 mm (P-187 N-R3-2 A; reported per carry; a trip requires a trace RCA reported with the result before any G4 claim; the verdict is unchanged): **RCA required for 0 of 0 carries**
- summary: `{"n_carries": 0, "d31_max_mm": null, "end_max_mm": null, "static_after_carry_max_mm": null, "n_static_over_trigger": 0, "n_rca_required": 0, "rca_required_carries": [], "n_static_not_computed": 0, "segment_max_mm": null}`
- D32 reference: `{"source": "experiments/D32_carry_slip/results/carry_slip_2026-12-10.json", "limit_inputs": {"rate_allowed_max_d31_mm": 1.8262311540569987, "rate_all_max_d31_mm": 1.8262311540569987, "all_complete_prefault_max_d31_mm": 1.8486565931958647, "all_complete_prefault_n": 68, "rate_allowed_max_segment_mm": 2.707071083384114, "per_axis_max_abs_end_mm": {"x": 1.3496773072036021, "y": 0.18817926198435278, "`

| trial | carry | edge | complete | D31 metric mm | end mm | static after carry mm | RCA required (> 0.10 mm) | P-185 rot deg |
|---|---|---|---|---|---|---|---|---|
- criteria.carry_report(): RCA required 0; trigger 0.1 mm; max |drift - D32 static| - mm over 0 carries
- errors: [{'id': 'PR2/s28151', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28151.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28151.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}, {'id': 'PR2/s28152', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28152.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28152.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}, {'id': 'PR2/s28153', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28153.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28153.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}, {'id': 'PR2/s28154', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28154.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28154.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}, {'id': 'PR2/s28155', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28155.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28155.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}, {'id': 'PR2/s28156', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28156.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28156.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}, {'id': 'PR2/s28157', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28157.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28157.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}, {'id': 'PR2/s28158', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28158.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28158.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}, {'id': 'PR2/s28159', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28159.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28159.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}, {'id': 'PR2/s28160', 'error': "ValueError: '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28160.json' is not in the subpath of '/mnt/c/dev/Rubiknetic_wt_g4_pr2_report'", 'tb': 'Traceback (most recent call last):\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/report.py", line 1061, in section_e\n    cr = CS.analyse_record(chain, folder, "D36", ctx["kind"], it["rec_path"])\n         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D32_carry_slip/carry_slip.py", line 290, in analyse_record\n    row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),\n                       ^^^^^^^^^^^^^^^^^^^\n  File "/usr/lib/python3.12/pathlib.py", line 682, in relative_to\n    raise ValueError(f"{str(self)!r} is not in the subpath of {str(other)!r}")\nValueError: \'/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28160.json\' is not in the subpath of \'/mnt/c/dev/Rubiknetic_wt_g4_pr2_report\'\n'}]

## f. D31 RL ledger rerun

- output `experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final_d31_ledger.json` (19.4 s); runners [{"source": "PR2_pilot", "folder": "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results", "ledger_lines": 10, "skipped": [], "records": 10}]

| skill | sub | source | scope | n | k | rate | Wilson 95 % | R-3 flag |
|---|---|---|---|---|---|---|---|---|
| t0 | all | PR2_pilot | all recorded edges | 10 | 0 | 0.000 | [0.000, 0.278] | False |
| t0 | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 78 | 0 | 0.000 | [0.000, 0.047] | False |
| t0 | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 198 | 0 | 0.000 | [0.000, 0.019] | False |
| turn | all | PR2_pilot | all recorded edges | 56 | 3 | 0.054 | [0.018, 0.146] | False |
| turn | all | PR2_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 56 | 3 | 0.054 | [0.018, 0.146] | False |
| turn | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 107 | 3 | 0.028 | [0.010, 0.079] | False |
| turn | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 467 | 3 | 0.006 | [0.002, 0.019] | False |
| handoff | A->B | PR2_pilot | all recorded edges | 75 | 1 | 0.013 | [0.002, 0.072] | False |
| handoff | A->B | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 217 | 1 | 0.005 | [0.001, 0.026] | False |
| handoff | A->B | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 217 | 1 | 0.005 | [0.001, 0.026] | False |
| handoff | B->A | PR2_pilot | all recorded edges | 74 | 0 | 0.000 | [0.000, 0.049] | False |
| handoff | B->A | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 216 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | B->A | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 216 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | all | PR2_pilot | all recorded edges | 149 | 1 | 0.007 | [0.001, 0.037] | False |
| handoff | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 433 | 1 | 0.002 | [0.000, 0.013] | False |
| handoff | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 433 | 1 | 0.002 | [0.000, 0.013] | False |
| reorient | all | PR2_pilot | all recorded edges | 50 | 0 | 0.000 | [0.000, 0.071] | False |
| reorient | all | PR2_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 50 | 0 | 0.000 | [0.000, 0.071] | False |
| reorient | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 73 | 0 | 0.000 | [0.000, 0.050] | False |
| reorient | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 73 | 0 | 0.000 | [0.000, 0.050] | False |
| carry | all | PR2_pilot | all recorded edges | 50 | 0 | 0.000 | [0.000, 0.071] | False |
| carry | all | PR2_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 50 | 0 | 0.000 | [0.000, 0.071] | False |
| carry | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 73 | 0 | 0.000 | [0.000, 0.050] | False |
| carry | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 73 | 0 | 0.000 | [0.000, 0.050] | False |
| hold | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR2_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 20 | 0 | 0.000 | [0.000, 0.161] | False |
- sequence rows: [{'skill': 'sequence', 'source': 'PR2_pilot', 'n': 10, 'k': 3, 'rate': 0.3, 'wilson95': [0.10779126740630099, 0.6032218525388546], 'failures': [{'file': '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28151.json', 'reasons': ['turn tour turn: drift; core rotation']}, {'file': '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28153.json', 'reasons': ['turn tour turn: core rotation', 'handoff A->B: not completed: A2/I1 failed', 'safe stop: A2/I1 failed']}, {'file': '/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28157.json', 'reasons': ['turn tour turn: core rotation']}]}]

## g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle

- summary: `{"n_records": 10, "n_safe_stop": 1, "n_fault_records": 0, "n_harness_exception": 0, "n_void": 0, "turns": 56, "turns_state_match": 56}`

| trial | fault | safe_stop | failure_reason | void | exception | ops | turns state match | final = full seq / executed | state_matches_expected |
|---|---|---|---|---|---|---|---|---|---|
| PR2/s28151 | None | None | None | False | False | 32/32 | 6/6 | True / True | True |
| PR2/s28152 | None | None | None | False | False | 26/26 | 6/6 | True / True | True |
| PR2/s28153 | None | {'k': 7, 'op': 11, 'reason': 'A2/I1 failed', 't': 214.23199999839002, 'state': 'KNOWN'} | None | False | False | 11/30 | 2/2 | False / True | True |
| PR2/s28154 | None | None | None | False | False | 27/27 | 6/6 | True / True | True |
| PR2/s28155 | None | None | None | False | False | 22/22 | 6/6 | True / True | True |
| PR2/s28156 | None | None | None | False | False | 25/25 | 6/6 | True / True | True |
| PR2/s28157 | None | None | None | False | False | 26/26 | 6/6 | True / True | True |
| PR2/s28158 | None | None | None | False | False | 30/30 | 6/6 | True / True | True |
| PR2/s28159 | None | None | None | False | False | 27/27 | 6/6 | True / True | True |
| PR2/s28160 | None | None | None | False | False | 28/28 | 6/6 | True / True | True |
- PR2/s28151 turn t18 D2: state match True; ['[5.2 drift] t18 D2: 1.391 deg > 1.0', '[5.2 core-rot] t18 D2: 2.195 deg > 2.0']
- PR2/s28153 turn t2 R': state match True; ["[5.2 core-rot] t2 R': 2.155 deg > 2.0"]
- PR2/s28157 turn t8 L2: state match True; ['[5.2 core-rot] t8 L2: 2.263 deg > 2.0']

## h. Round-2 tour summaries (PR2; UNSCORED; not D10)

- pilot (from the run's manifest): label PR2, 10 trials, seeds [28151, 28152, 28153, 28154, 28155, 28156, 28157, 28158, 28159, 28160], holds ['straddle', 'c1', 'straddle', 'c1', 'straddle', 'c1', 'straddle', 'c1', 'straddle', 'c1'], mode smoke, run code 2276c247782d8b2cc96298f9b75b7ba79af4352c+smoke, min_free_mem_gb 2.0
- counting (P-199 (1)): "every round-2 tour that runs counts for the pilot's pass/fail and its PILOT values, including 28161/28162 if the P-196 E_z top-up adds them (the top-up is decided from plan content only, before any tour runs); the 10-seed core (28151-28160) figures are reported alongside"; top-up seeds in the trial list: none; core figures equal all figures: True
- all: 10 tours, passed 7 (criteria), complete 9, SAFE_STOP 1 {'A2/I1 failed': 1}; tour failure exact 95 % CP [0.067, 0.652]; handoffs 148 / 160; per-op failures (k/n [CP95]): b_receive 1/75 [0.000, 0.072], a_receive 0/74 [0.000, 0.049], turn 0/56 [0.000, 0.064], carry 0/50 [0.000, 0.071], handoff 1/149 [0.000, 0.037], all 1/255 [0.000, 0.022]; E_z executed 19 of 21 planned; C2c {'releases': 74, 'decided': 74, 'recheck': 3, 'drop': 0, 'failsafe': 0, 'latency_s_max': 0.29999999999290594, 'e_z_recheck': 3, 'other_recheck': 0, 'watch': 0, 'records_with_window_log': 10}; carry {'records_with_carry_logs': 10, 'carries_executed': 50, 'start_guard_shifts': 0, 'start_guard_stops': 0, 'carry_rule_fires': 0, 'a_empty_stops': 0, 'slowed_segments': 0}; missed detections 3; peak RSS max 727 MB, tours over the 2.0 GB rule none
- core: 10 tours, passed 7 (criteria), complete 9, SAFE_STOP 1 {'A2/I1 failed': 1}; tour failure exact 95 % CP [0.067, 0.652]; handoffs 148 / 160; per-op failures (k/n [CP95]): b_receive 1/75 [0.000, 0.072], a_receive 0/74 [0.000, 0.049], turn 0/56 [0.000, 0.064], carry 0/50 [0.000, 0.071], handoff 1/149 [0.000, 0.037], all 1/255 [0.000, 0.022]; E_z executed 19 of 21 planned; C2c {'releases': 74, 'decided': 74, 'recheck': 3, 'drop': 0, 'failsafe': 0, 'latency_s_max': 0.29999999999290594, 'e_z_recheck': 3, 'other_recheck': 0, 'watch': 0, 'records_with_window_log': 10}; carry {'records_with_carry_logs': 10, 'carries_executed': 50, 'start_guard_shifts': 0, 'start_guard_stops': 0, 'carry_rule_fires': 0, 'a_empty_stops': 0, 'slowed_segments': 0}; missed detections 3; peak RSS max 727 MB, tours over the 2.0 GB rule none

| tour | seed | hold | ops | handoffs | stop (op kind) | pass | C2c releases / re-check / max latency s | E_z exec / planned | carry shifts / fires / A empty | missed det. | peak RSS MB (rule a GB) | wall s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PR2/s28151 | 28151 | straddle | 32/32 | 20/20 | - | False | 10 / 0 / 0.15 | 3 / 3 | 0 / 0 / False | 1 | 727 (2.0) | 8985 |
| PR2/s28152 | 28152 | c1 | 26/26 | 14/14 | - | True | 7 / 0 / 0.15 | 0 / 0 | 0 / 0 / False | 0 | 680 (2.0) | 6572 |
| PR2/s28153 | 28153 | straddle | 11/30 | 6/18 | A2/I1 failed (op 11 b_receive, KNOWN) | False | 3 / 0 / 0.15 | 0 / 2 | 0 / 0 / False | 1 | 599 (2.0) | 3440 |
| PR2/s28154 | 28154 | c1 | 27/27 | 16/16 | - | True | 8 / 0 / 0.15 | 1 / 1 | 0 / 0 / False | 0 | 704 (2.0) | 10547 |
| PR2/s28155 | 28155 | straddle | 22/22 | 12/12 | - | True | 6 / 1 / 0.30 | 1 / 1 | 0 / 0 / False | 0 | 663 (2.0) | 7461 |
| PR2/s28156 | 28156 | c1 | 25/25 | 14/14 | - | True | 7 / 0 / 0.15 | 0 / 0 | 0 / 0 / False | 0 | 674 (2.0) | 6520 |
| PR2/s28157 | 28157 | straddle | 26/26 | 14/14 | - | False | 7 / 0 / 0.15 | 4 / 4 | 0 / 0 / False | 1 | 670 (2.0) | 9207 |
| PR2/s28158 | 28158 | c1 | 30/30 | 18/18 | - | True | 9 / 0 / 0.15 | 2 / 2 | 0 / 0 / False | 0 | 693 (2.0) | 12473 |
| PR2/s28159 | 28159 | straddle | 27/27 | 16/16 | - | True | 8 / 2 / 0.30 | 5 / 5 | 0 / 0 / False | 0 | 687 (2.0) | 8455 |
| PR2/s28160 | 28160 | c1 | 28/28 | 18/18 | - | True | 9 / 0 / 0.15 | 3 / 3 | 0 / 0 / False | 0 | 696 (2.0) | 8059 |
- C2c re-check PR2/s28155 k11 (E_z): ok after 2 windows, 0.30 s from separation to decision
- C2c re-check PR2/s28159 k5 (E_z): ok after 2 windows, 0.30 s from separation to decision
- C2c re-check PR2/s28159 k15 (E_z): ok after 2 windows, 0.30 s from separation to decision

- kill-and-resume check (P-196 (kill-and-resume repeated)): **PASS**
  - PASS: start 1 stopped by --stop-after 1 (exit 3) (start1 exit 3)
  - PASS: start 1 wrote exactly one record (records with start_k 1: ['PR2/s28151'])
  - PASS: no RECORD line in start 1 (os._exit inside write_trial_files; D36 finding 2) (RECORD lines: [])
  - PASS: start 2 reconciled the interrupted record (reconciled [['PR2', 's28151']])
  - PASS: interrupted record not re-run on resume (re_run_on_resume False, RECORD lines [], record start_k 1)
  - PASS: ledger SHA equals the reconciled SHA ({'start': 2, 'reconciled': True})
  - PASS: orphan (temporary hard link) SHA equals the record (orphans [('_interrupted/k2__PR2__.s28151.json.tmp', True)])
  - PASS: resume todo line 'N-1 of N trials to run' (9 of 10)
  - PASS: one scripted resume only (no start k >= 3) (starts [1, 2])
  - PASS: start 2 ended with exit 0 (start2 exit 0)

Side by side with D10 (D10 from `experiments/E9_scored_g4/pilot_d10/run/results`; D10 smoke verdict as recorded: NOT PASSED):

| item | D10 | PR2 |
|---|---|---|
| tours (records) | 6 | 10 |
| tours passed (criteria; D10 as recorded) | 2 | 7 |
| tours completing every planned op | 2 | 9 |
| SAFE_STOP tours | 4 | 1 |
| handoffs completed / planned | 60 / 86 | 148 / 160 |
| per-op failure b_receive (k/n, exact 95 % CP) | 4/34 [0.033, 0.275] | 1/75 [0.000, 0.072] |
| per-op failure a_receive (k/n, exact 95 % CP) | 0/30 [0.000, 0.116] | 0/74 [0.000, 0.049] |
| per-op failure handoff (k/n, exact 95 % CP) | 4/64 [0.017, 0.152] | 1/149 [0.000, 0.037] |
| per-op failure turn (k/n, exact 95 % CP) | 0/24 [0.000, 0.142] | 0/56 [0.000, 0.064] |
| per-op failure carry (k/n, exact 95 % CP) | 0/22 [0.000, 0.154] | 0/50 [0.000, 0.071] |
| per-op failure all (k/n, exact 95 % CP) | 4/110 [0.010, 0.090] | 1/255 [0.000, 0.022] |
| E_z releases executed / planned | 8 / 11 | 19 / 21 |
| stop reasons | {'A7d: drop suspected': 3, 'A2/I1 failed': 1} | {'A2/I1 failed': 1} |
| peak RSS max MB | 1138.05 | 726.59 |
| wall total h | 8.95 | 22.70 |
- per-op failure = the op a tour stopped at (SAFE_STOP op index), divided by the ops attempted (completed + the stopping op); a report definition (INFERENCE), not a pre-registered metric. D10's carry loss (s28149 carry 3) stopped at the next handoff ('A2/I1 failed', no carry rule then), so it is attributed to that b_receive. Ops within a tour are correlated, so the bounds are optimistic.
- suggested text for the candidate's hand-filled `FILL: c2c_d42_fires` (§8): over 10 records: A7d releases 74 (74 decided; E_z 19); re-checked (windows > 1) 3: PR2/s28155 k11 (E_z) ok after 2 windows, 0.30 s; PR2/s28159 k5 (E_z) ok after 2 windows, 0.30 s; PR2/s28159 k15 (E_z) ok after 2 windows, 0.30 s; drops 0 (fail-safe 0); max time from separation to decision 0.30 s; P2 start-guard shifts 0, stops 0; P4 carry-rule fires 0; "A empty" stops 0; carry audits in missed_detections 0

Section runtimes (s): a_verdict_criteria 21.76, b_kill_resume 6.38, c_resources 0.19, d_stand_contact 1.59, e_carry_slip 10.75, f_d31_ledger 19.54, g_labels_turns_oracle 0.01, h_round2 0.93
