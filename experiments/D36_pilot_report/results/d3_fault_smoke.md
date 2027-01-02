# D36 pilot report (runner; UNSCORED)

**Run state: COMPLETE** (5 of 5 records, all ledgered; PILOT_DONE present)

**Pilot closure (P-188 O-2): CLOSED** (run state COMPLETE (every trial has a record and a ledger line); closing condition: run state COMPLETE; PILOT_DONE alone is not)

- source: `experiments/E9_scored_g4/fault_smoke_d3/run/results`; logs: `experiments/E9_scored_g4/fault_smoke_d3/logs`; trials: `experiments/E9_scored_g4/fault_smoke_d3/trials.json`
- generated 2027-01-02T06:47:13+00:00; runtime 42.98 s; peak RSS 112 MB
- trials 5, records 5, ledgered 5; without record: none
- run code commit (manifest): 431a564165307d44b244b38208308e1b9efd048d+smoke
- pilot (from the manifest): label **D3F**, 5 trials, seeds [28135, 28137, 28139, 28141, 28143]; fixed D10 wording is replaced by this label (section h holds the round-2 summaries)

Labels follow the recorded decisions (docs/DECISION_LOG.md): d8_handoff_pose = JUDGED (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191); carry_rca_trigger = pre-registered RCA trigger (P-187 N-R3-2 A); rank8_carry = excluded; pilot contacts are disclosure only (P-188 G-1 c); pilot_closure = closed only at run state COMPLETE (P-188 O-2); min_free_mem_gb = scored value = c_resources.memory_rule_candidates_gb.a (P-186 (2); P-188 MEM a); min_free_disk_gb = scored value 5.0 GB (P-189)

## a. Verdict and per-trial criteria (verdict.py / criteria.py)

- verdict.verdict(): **NOT PASSED** (UNSCORED smoke verdict, run code 431a56416530; final False; smoke run: not a G4 verdict (unscored)); integrity: holds; starts 1
- per-turn maxima (clean records): `{"n_turns": 0, "turn_error_deg": null, "nontarget_drift_deg": null, "pen_cubie_mm": null, "pen_pad_mm": null, "core_slip_mm": null, "core_rot_deg": null, "rollback_rot_deg": null, "ft_tau_z_max_Nm": null, "max_tool_torque_on_layer_Nm": null, "grasp_err_mm": null, "armB_track_err_mm": null, "j7_lag_max_deg": null}`
- throughput: `{"n": 5, "rtf_median": 0.0847950664536873}`
- verdict.verdict() (integrity run twice, then criteria.aggregate); nothing kept under verdict_runs/ (run_and_keep not called). Smoke mode: never a G4 verdict. UNSCORED smoke verdict of a run made at 431a564165307d44b244b38208308e1b9efd048d+smoke (pilot D3F; judged here by the loaded verdict and criteria code; the pilot records are re-judged at the freeze commit, P-187 N-R3-6 a).
- TBD in criteria.py: 0 (JUDGE_HANDOFF_POSE = True in the loaded criteria code)
- D8 per-handoff pose: **JUDGED** (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191): per-handoff pose change <= 1 mm / 2 deg, judged in clean tours on every completed handoff; in TF1 on the non-faulted handoffs and on the faulted handoff after its successful retry (N-R3-1 b); in TF2-TF5 on the completed handoffs before the fault op (D-2 a, P-191). The loaded criteria.py judges D8 (JUDGE_HANDOFF_POSE = True): the verdict below includes it; d8_judged_summary is the same reading.

| trial | present | ledgered | kind | pass (verdict code) | failures | failure ids | D8 max mm / deg | D8 statuses | D8 judged gate |
|---|---|---|---|---|---|---|---|---|---|
| D3F/s28135 | True | True | TF1 | False | 9 | {"5.1 ops-recorded": 1, "5.5 S1": 1, "5.5 S6": 1, "5.5 S6 / 5.3 A7d-drop": 1, "5.5 S6 / 5.4 ops-completed": 2, "5.5 S6 / 5.4 safe-stop": 1, "5.5 S6 / 5.4 final-state": 2} | 0.209 / 0.391 | {'PASS': 14, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| D3F/s28137 | True | True | TF2 | True | 0 | {} | - / - | {'PASS': 0, 'FAIL': 0, 'NOT_CHECKABLE': 0} | NO_HANDOFF |
| D3F/s28139 | True | True | TF3 | True | 0 | {} | 0.069 / 0.339 | {'PASS': 6, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| D3F/s28141 | True | True | TF4 | True | 0 | {} | 0.044 / 0.214 | {'PASS': 6, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| D3F/s28143 | True | True | TF5 | True | 0 | {} | 0.058 / 0.192 | {'PASS': 4, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |

Failures D3F/s28135 (first 12 of 9):
- [5.1 ops-recorded] SAFE_STOP {'k': 15, 'op': 27, 'reason': 'A7d: drop suspected', 't': 458.113499992623, 'state': 'UNKNOWN'} is not a stop the fault rules allow (fault {'id': 'TF1', 'op': 7, 'op_kind': 'b_receive'})
- [5.5 S1] FAIL: ['retry_then_continue']
- [5.5 S6] FAIL: ['no_safe_stop', 'handoffs_completed_as_planned', 'all_ops_completed']
- [5.5 S6 / 5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 15, 'result': 'drop', 'sep_mm': 57.0, 't_sep': 456.04049999267204, 'win_t0': 456.4904999926614, 'windows': [{'t0': 456.04049999267204, 't1': 456.1904999926685, 'n': 30, 'mean_N': -0.5725837797011756, 'slope_N_s': 6.256924277989128, 'd
- [5.5 S6 / 5.4 ops-completed] 27 of 30 planned operations
- [5.5 S6 / 5.4 ops-completed] handoffs_completed 14 of 16 planned
- [5.5 S6 / 5.4 safe-stop] safe_stop = {'k': 15, 'op': 27, 'reason': 'A7d: drop suspected', 't': 458.113499992623, 'state': 'UNKNOWN'}
- [5.5 S6 / 5.4 final-state] observed moves ['B2', "U'", "R'", "U'", "F'"] do not form a 6-move sequence
- [5.5 S6 / 5.4 final-state] final_observed_state != symbolic application of "B2 U' R' U' F' U" to the solved state
- D8 D3F/s28135: {"gate": "PASS", "n_judged": 14, "n_not_completed": 0, "failing": [], "not_checkable": [], "record_errors": [], "selection_note": "TF1: the faulted handoff after its successful retry is judged too (P-187 N-R3-1 b); the loaded handoff_pose selection excludes it unless updated: re-judge at the freeze commit (P-187 N-R3-6 a)"}
- D8 D3F/s28137: {"gate": "NO_HANDOFF", "n_judged": 0, "n_not_completed": 0, "failing": [], "not_checkable": [], "record_errors": [], "selection_note": "TF2: the completed handoffs before the fault op are judged (P-188 D-2 a, P-191)"}
- D8 D3F/s28139: {"gate": "PASS", "n_judged": 6, "n_not_completed": 0, "failing": [], "not_checkable": [], "record_errors": [], "selection_note": "TF3: the completed handoffs before the fault op are judged (P-188 D-2 a, P-191)"}
- D8 D3F/s28141: {"gate": "PASS", "n_judged": 6, "n_not_completed": 0, "failing": [], "not_checkable": [], "record_errors": [], "selection_note": "TF4: the completed handoffs before the fault op are judged (P-188 D-2 a, P-191)"}
- D8 D3F/s28143: {"gate": "PASS", "n_judged": 4, "n_not_completed": 0, "failing": [], "not_checkable": [], "record_errors": [], "selection_note": "TF5: the completed handoffs before the fault op are judged (P-188 D-2 a, P-191)"}

- **D8 gate (JUDGED, P-186 (4)): PASS** over 30 judged handoffs in 5 records (not completed, not judged: 0); max 0.209 mm / 0.391 deg (limits {'translation_mm': 1.0, 'rotation_deg': 2.0}); statuses {'PASS': 30, 'FAIL': 0, 'NOT_CHECKABLE': 0}
- D8 consequence: NOT_CHECKABLE means a mechanical fix and a pilot rerun; FAIL goes back to the user (P-186 (4), stated for D10; INFERENCE for the pilot of record, candidate §9.2)

## b. Kill and resume

- starts: 1; orphans moved 0; workers stopped 0; _interrupted/: []

| k | time | head | present | orphans | reconciled | stopped workers | free GB | frozen paths at start (P-188 D-4 a) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2027-01-02T02:35:41+00:00 | 431a564165 | 0 | 0 | [] | 0 | 13.45 | clean |
- integrity.starts_tree_notes (report only, P-188 D-4 a): none (every logged start clean)
- no reconciled (interrupted) trial logged yet
- records without a ledger line now: none
- run.py ledger_problems: `[]`
- run.py ledger_hash_problems: `[]`
- run.py foreign_files: `[]`
- run.py orphan_arrays: `[]`
- run.py plan_resume_if_resumed_now: `{"orphans": [], "reconciled": [], "problems": []}`
- frozen paths: runner resume check no resume yet; refusals in logs none; git diff manifest commit -> start heads / HEAD now: {'431a564165': []}; integrity.code_problems now: []
- log start1.log: start lines [{'k': 1, 'commit': '431a564165307d44b244b38208308e1b9efd048d+smoke', 'todo': 5, 'of': 5, 'orphans_moved': 0, 'reconciled': 0, 'workers_stopped': 0}]; RECORD 5; exit 0; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete ['complete: 5 records written this start in 13309 s']
- PILOT_DONE: True (2027-01-02T06:22:33+00:00); PILOT_DONE alone does not close the pilot (P-188 O-2): see the run state at the top

## c. Resources

| trial | peak RSS MB | wall s | sim s | RTF | wall model s | free GB at start | load start | start k | mem wait s |
|---|---|---|---|---|---|---|---|---|---|
| D3F/s28135 | 675 | 5505 | 459.1 | 0.0834 | 11820 | 13.41 | 1.69 | 1 | none |
| D3F/s28137 | 530 | 346 | 32.4 | 0.0938 | 11070 | 13.69 | 1.00 | 1 | none |
| D3F/s28139 | 609 | 2265 | 196.0 | 0.0866 | 11445 | 13.77 | 1.01 | 1 | none |
| D3F/s28141 | 563 | 3505 | 204.1 | 0.0582 | 10695 | 13.55 | 11.45 | 1 | none |
| D3F/s28143 | 584 | 1666 | 141.2 | 0.0848 | 12570 | 12.98 | 7.32 | 1 | none |

- max peak RSS 675 MB (P = 0.660 GB); total wall 3.69 h; this run's min_free_mem_gb 2.0 (provisional), min_free_disk_gb 5.0
- **scored min_free_mem_gb (P-186 (2), P-188 MEM a): 2.0 GB** = `c_resources.memory_rule_candidates_gb.a`, max(2.0, 1.5 P) rounded up to 0.5 GB; run state COMPLETE: the value the recorded rule gives (recorded in the decision log after the pilot, P-188 MEM a)
- superseded candidates (brief tier-1 #2): b) 1.5 P = 0.99 GB; c) 4.0 GB
- scored min_free_disk_gb (P-189): 5.0 GB (reference)

- memory waits (runner g4-lowmem-wait; sources: mem_wait field in 5 of 5 records, 0 MEMWAIT poll lines, 0 deferred lines): records: 0 tours waited, total 0 s, max - s; logs: 0 waits (recovered 0, interrupted 0, no outcome yet 0), total 0 s, lowest free - GB; deferred submissions 0; low-memory INTERRUPTED lines 0

## d. Stand contact per carry

- **rank-8 carry A COAX-p97:n-x:y+y COAX-p97:n+y:y+z (DISCLOSURE ONLY, not a decision input: excluded from G4 by P-188 G-1 c, a 10 mm carry-only stand gate decided before any D10 record)**: executed 0, with robot_stand contact 0; D33 static {'robot_stand_A_no_hull_min_mm': 0.8653901710362899, 'robot_stand_A_hull_min_mm': -4.4477589559972355, 'cube_stand_min_mm': 11.116671331848488, 'distinct_paths': 11}; D33 prior sim {'n': 11, 'n_robot_stand_contact': 0}; planned uses (D33) {}

| trial | k | op | edge | executed | robot_stand | any contact | D33 static arm-stand (no hull) mm |
|---|---|---|---|---|---|---|---|
| D3F/s28135 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D3F/s28135 | 2 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D3F/s28135 | 3 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D3F/s28135 | 4 | 13 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D3F/s28135 | 5 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D3F/s28135 | 6 | 20 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D3F/s28135 | 7 | 22 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| D3F/s28135 | 8 | 26 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| D3F/s28137 | 1 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28137 | 2 | 10 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28137 | 3 | 13 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28137 | 4 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28137 | 5 | 20 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28137 | 6 | 24 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28139 | 1 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| D3F/s28139 | 2 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |
| D3F/s28139 | 3 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28139 | 4 | 21 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28139 | 5 | 25 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28141 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D3F/s28141 | 2 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D3F/s28141 | 3 | 10 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |
| D3F/s28141 | 4 | 16 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28141 | 5 | 23 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |
| D3F/s28143 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| D3F/s28143 | 2 | 6 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| D3F/s28143 | 3 | 12 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28143 | 4 | 18 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |
| D3F/s28143 | 5 | 25 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D3F/s28143 | 6 | 28 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |

- by edge: `{"A COAX-p97:n-y:y+z COAX-p97:n-x:y+y": {"n_executed": 8, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-x:y+y COAX-p97:n+z:y-y": {"n_executed": 3, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-y:y+z COAX-p97:n+z:y-y": {"n_executed": 2, "n_robot_stand_contact": 0, "n_any_contact": 0}}`
- stand contact outside carry phases: [{'id': 'D3F/s28143', 'phase': 'H4_5', 'robot_stand': 0, 'cube_stand': 12}, {'id': 'D3F/s28143', 'phase': 'H2_5', 'robot_stand': 0, 'cube_stand': 9}, {'id': 'D3F/s28143', 'phase': 'BACK_5', 'robot_stand': 0, 'cube_stand': 24}, {'id': 'D3F/s28143', 'phase': 'SAFE_STOP', 'robot_stand': 0, 'cube_stand': 12}]

## e. Carry slip (D32 carry_slip.analyse_record)

- post-carry static drift: pre-registered RCA trigger > 0.1 mm (P-187 N-R3-2 A; reported per carry; a trip requires a trace RCA reported with the result before any G4 claim; the verdict is unchanged): **RCA required for 1 of 13 carries**; **RCA REQUIRED** D3F/s28143 carry 2 (12.7357 mm)
- summary: `{"n_carries": 13, "d31_max_mm": 1.86298918752588, "end_max_mm": 1.862658748859686, "static_after_carry_max_mm": 12.73569398067841, "n_static_over_trigger": 1, "n_rca_required": 1, "rca_required_carries": [{"id": "D3F/s28143", "carry": 2, "static_after_carry_mm": 12.73569398067841}], "n_static_not_computed": 0, "segment_max_mm": 3.184871651194035}`
- D32 reference: `{"source": "experiments/D32_carry_slip/results/carry_slip_2026-12-10.json", "limit_inputs": {"rate_allowed_max_d31_mm": 1.8262311540569987, "rate_all_max_d31_mm": 1.8262311540569987, "all_complete_prefault_max_d31_mm": 1.8486565931958647, "all_complete_prefault_n": 68, "rate_allowed_max_segment_mm": 2.707071083384114, "per_axis_max_abs_end_mm": {"x": 1.3496773072036021, "y": 0.18817926198435278, "`

| trial | carry | edge | complete | D31 metric mm | end mm | static after carry mm | RCA required (> 0.10 mm) | P-185 rot deg |
|---|---|---|---|---|---|---|---|---|
| D3F/s28135 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.294 | 1.215 | 0.0041 | False | 0.312 |
| D3F/s28135 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.299 | 1.222 | 0.0044 | False | 0.370 |
| D3F/s28135 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.312 | 1.238 | 0.0039 | False | 0.347 |
| D3F/s28135 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.311 | 1.237 | 0.0032 | False | 0.325 |
| D3F/s28135 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.312 | 1.240 | 0.0040 | False | 0.337 |
| D3F/s28135 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.352 | 1.283 | 0.0070 | False | 0.322 |
| D3F/s28135 | 7 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.863 | 1.863 | 0.0060 | False | 0.271 |
| D3F/s28135 | 8 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.425 | 1.246 | 0.0076 | False | 0.368 |
| D3F/s28139 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.032 | 0.809 | 0.0107 | False | 0.518 |
| D3F/s28141 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.286 | 1.210 | 0.0034 | False | 0.273 |
| D3F/s28141 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.322 | 1.249 | 0.0034 | False | 0.313 |
| D3F/s28143 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.002 | 0.757 | 0.0104 | False | 0.483 |
| D3F/s28143 | 2 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.432 | 1.262 | 12.7357 | True | 0.386 |
- criteria.carry_report(): RCA required 1; trigger 0.1 mm; max |drift - D32 static| 0.000000 mm over 13 carries

## f. D31 RL ledger rerun

- output `experiments/D36_pilot_report/results/d3_fault_smoke_d31_ledger.json` (10.3 s); runners [{"source": "D3F_pilot", "folder": "/mnt/c/dev/Rubiknetic_d3_run/experiments/E9_scored_g4/fault_smoke_d3/run/results", "ledger_lines": 5, "skipped": [], "records": 5}]

| skill | sub | source | scope | n | k | rate | Wilson 95 % | R-3 flag |
|---|---|---|---|---|---|---|---|---|
| t0 | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 68 | 0 | 0.000 | [0.000, 0.053] | False |
| t0 | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 188 | 0 | 0.000 | [0.000, 0.020] | False |
| turn | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 51 | 0 | 0.000 | [0.000, 0.070] | False |
| turn | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 411 | 0 | 0.000 | [0.000, 0.009] | False |
| handoff | A->B | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 142 | 0 | 0.000 | [0.000, 0.026] | False |
| handoff | A->B | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 142 | 0 | 0.000 | [0.000, 0.026] | False |
| handoff | B->A | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 142 | 0 | 0.000 | [0.000, 0.026] | False |
| handoff | B->A | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 142 | 0 | 0.000 | [0.000, 0.026] | False |
| handoff | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 284 | 0 | 0.000 | [0.000, 0.013] | False |
| handoff | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 284 | 0 | 0.000 | [0.000, 0.013] | False |
| reorient | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 23 | 0 | 0.000 | [0.000, 0.143] | False |
| reorient | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 23 | 0 | 0.000 | [0.000, 0.143] | False |
| carry | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 23 | 0 | 0.000 | [0.000, 0.143] | False |
| carry | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 23 | 0 | 0.000 | [0.000, 0.143] | False |
| hold | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D3F_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 20 | 0 | 0.000 | [0.000, 0.161] | False |
- sequence rows: []

## g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle

- summary: `{"n_records": 5, "n_safe_stop": 5, "n_fault_records": 5, "n_harness_exception": 0, "n_void": 0, "turns": 11, "turns_state_match": 9}`

| trial | fault | safe_stop | failure_reason | void | exception | ops | turns state match | final = full seq / executed | state_matches_expected |
|---|---|---|---|---|---|---|---|---|---|
| D3F/s28135 | {'id': 'TF1', 'op': 7, 'op_kind': 'b_receive'} | {'k': 15, 'op': 27, 'reason': 'A7d: drop suspected', 't': 458.113499992623, 'state': 'UNKNOWN'} | None | False | False | 27/30 | 5/5 | False / True | True |
| D3F/s28137 | {'id': 'TF2', 'op': 1, 'op_kind': 'b_receive'} | {'k': 1, 'op': 1, 'reason': 'A2/I1 failed', 't': 31.436499999972085, 'state': 'KNOWN'} | None | False | False | 1/28 | 1/1 | False / True | True |
| D3F/s28139 | {'id': 'TF3', 'op': 8, 'op_kind': 'turn'} | {'k': 6, 'op': 8, 'reason': 'jam_stop', 't': 195.03099999884407, 'state': 'UNKNOWN'} | None | False | False | 8/29 | 1/2 | False / False | False |
| D3F/s28141 | {'id': 'TF4', 'op': 9, 'op_kind': 'turn'} | {'k': 6, 'op': 9, 'reason': 'jam_stop+R2', 't': 203.09049999865348, 'state': 'UNKNOWN'} | None | False | False | 9/27 | 1/2 | None / None | False |
| D3F/s28143 | {'id': 'TF5', 'op': 7, 'op_kind': 'b_receive'} | {'k': 5, 'op': 7, 'reason': 'A7d: drop suspected', 't': 140.24250000013964, 'state': 'UNKNOWN'} | None | False | False | 7/32 | 1/1 | False / True | True |
- D3F/s28135 fault signals: [('decision (expected sec. 3 decision, robot-signal rule, audit confirms, no missed detection)', 'FAIL'), ('bounded (<=1 retry per handoff, <=3 per tour; nothing after SAFE_STOP but its settle phase)', 'PASS'), ('no hidden reset (record part: zero state writes after t0)', 'PASS'), ('holding (no unsupported steps after the decision and in SAFE_STOP; TF5 exempt)', 'PASS'), ('state label (KNOWN only for A2/I1 stop with oracle state = expected; UNKNOWN if jam_stop/R2/A7d fired)', 'PASS'), ('TF1: one retry at the faulted handoff, then a clean run', 'FAIL')]
- D3F/s28137 fault signals: [('decision (expected sec. 3 decision, robot-signal rule, audit confirms, no missed detection)', 'PASS'), ('bounded (<=1 retry per handoff, <=3 per tour; nothing after SAFE_STOP but its settle phase)', 'PASS'), ('no hidden reset (record part: zero state writes after t0)', 'PASS'), ('holding (no unsupported steps after the decision and in SAFE_STOP; TF5 exempt)', 'PASS'), ('state label (KNOWN only for A2/I1 stop with oracle state = expected; UNKNOWN if jam_stop/R2/A7d fired)', 'PASS'), ('TF1: one retry at the faulted handoff, then a clean run', 'N/A')]
- D3F/s28139 turn t6 D: state match False; ['[5.2 oracle] t6 D: observed move None != commanded D', '[5.2 turn-error] t6 D: |89.951| deg > 2.0', '[5.2 state] t6 D: NOT_CHECKABLE: an observed move up to this turn is invalid, so the expected state is not computable']
- D3F/s28139 fault signals: [('decision (expected sec. 3 decision, robot-signal rule, audit confirms, no missed detection)', 'PASS'), ('bounded (<=1 retry per handoff, <=3 per tour; nothing after SAFE_STOP but its settle phase)', 'PASS'), ('no hidden reset (record part: zero state writes after t0)', 'PASS'), ('holding (no unsupported steps after the decision and in SAFE_STOP; TF5 exempt)', 'PASS'), ('state label (KNOWN only for A2/I1 stop with oracle state = expected; UNKNOWN if jam_stop/R2/A7d fired)', 'PASS'), ('TF1: one retry at the faulted handoff, then a clean run', 'N/A')]
- D3F/s28141 turn t6 U2: state match None; ['[5.2 oracle] t6 U2: observed move None != commanded U2', '[5.2 turn-error] t6 U2: |73.351| deg > 2.0', '[5.2 rollback] t6 U2: rollback_state_unchanged = False']
- D3F/s28141 fault signals: [('decision (expected sec. 3 decision, robot-signal rule, audit confirms, no missed detection)', 'PASS'), ('bounded (<=1 retry per handoff, <=3 per tour; nothing after SAFE_STOP but its settle phase)', 'PASS'), ('no hidden reset (record part: zero state writes after t0)', 'PASS'), ('holding (no unsupported steps after the decision and in SAFE_STOP; TF5 exempt)', 'PASS'), ('state label (KNOWN only for A2/I1 stop with oracle state = expected; UNKNOWN if jam_stop/R2/A7d fired)', 'PASS'), ('TF1: one retry at the faulted handoff, then a clean run', 'N/A')]
- D3F/s28143 fault signals: [('decision (expected sec. 3 decision, robot-signal rule, audit confirms, no missed detection)', 'PASS'), ('bounded (<=1 retry per handoff, <=3 per tour; nothing after SAFE_STOP but its settle phase)', 'PASS'), ('no hidden reset (record part: zero state writes after t0)', 'PASS'), ('holding (no unsupported steps after the decision and in SAFE_STOP; TF5 exempt)', 'EXEMPT'), ('state label (KNOWN only for A2/I1 stop with oracle state = expected; UNKNOWN if jam_stop/R2/A7d fired)', 'PASS'), ('TF1: one retry at the faulted handoff, then a clean run', 'N/A')]

## h. Round-2 tour summaries (D3F; UNSCORED; not D10)

- pilot (from the run's manifest): label D3F, 5 trials, seeds [28135, 28137, 28139, 28141, 28143], holds ['c1', 'c1', 'c1', 'c1', 'c1'], mode smoke, run code 431a564165307d44b244b38208308e1b9efd048d+smoke, min_free_mem_gb 2.0
- counting: no counting rule recorded for label 'D3F': all records are reported
- all: 5 tours, passed 4 (criteria), complete 0, SAFE_STOP 5 {'A7d: drop suspected': 2, 'A2/I1 failed': 1, 'jam_stop': 1, 'jam_stop+R2': 1}; tour failure exact 95 % CP [0.005, 0.716]; handoffs 30 / 86; per-op failures (k/n [CP95]): b_receive 3/18 [0.036, 0.414], a_receive 0/15 [0.000, 0.218], turn 2/11 [0.023, 0.518], carry 0/13 [0.000, 0.247], handoff 3/33 [0.019, 0.243], all 5/57 [0.029, 0.193]; E_z executed 5 of 10 planned; C2c {'releases': 17, 'decided': 17, 'recheck': 2, 'drop': 1, 'failsafe': 1, 'latency_s_max': 0.5999999999858119, 'fingers_waited': 1, 'false_alarms_prevented': 0, 'e_z_recheck': 2, 'other_recheck': 0, 'watch': 1, 'records_with_window_log': 4}; carry {'records_with_carry_logs': 5, 'carries_executed': 13, 'start_guard_shifts': 0, 'start_guard_stops': 0, 'carry_rule_fires': 0, 'a_empty_stops': 0, 'slowed_segments': 0}; missed detections 0; peak RSS max 675 MB, tours over the 2.0 GB rule none

| tour | seed | hold | ops | handoffs | stop (op kind) | pass | C2c releases / re-check / max latency s | E_z exec / planned | carry shifts / fires / A empty | missed det. | peak RSS MB (rule a GB) | wall s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D3F/s28135 | 28135 | c1 | 27/30 | 14/16 | A7d: drop suspected (op 27 b_receive, UNKNOWN) | False | 8 / 2 / 0.60 | 2 / 2 | 0 / 0 / False | 0 | 675 (2.0) | 5505 |
| D3F/s28137 | 28137 | c1 | 1/28 | 0/16 | A2/I1 failed (op 1 b_receive, KNOWN) | True | 0 / 0 / - | 0 / 0 | 0 / 0 / False | 0 | 530 (2.0) | 346 |
| D3F/s28139 | 28139 | c1 | 8/29 | 6/18 | jam_stop (op 8 turn, UNKNOWN) | True | 3 / 0 / 0.15 | 1 / 2 | 0 / 0 / False | 0 | 609 (2.0) | 2265 |
| D3F/s28141 | 28141 | c1 | 9/27 | 6/16 | jam_stop+R2 (op 9 turn, UNKNOWN) | True | 3 / 0 / 0.15 | 0 / 2 | 0 / 0 / False | 0 | 563 (2.0) | 3505 |
| D3F/s28143 | 28143 | c1 | 7/32 | 4/20 | A7d: drop suspected (op 7 b_receive, UNKNOWN) | True | 3 / 0 / 0.15 | 2 / 4 | 0 / 0 / False | 0 | 584 (2.0) | 1666 |
- C2c re-check D3F/s28135 k13 (E_z): ok after 4 windows, 0.60 s from separation to decision
- C2c re-check D3F/s28135 k15 (E_z): fail-safe drop, 0.60 s from separation to decision

- kill-and-resume check (P-196 (kill-and-resume repeated)): **FAIL**
  - FAIL: start 1 stopped by --stop-after 1 (exit 3) (start1 exit 0)
  - FAIL: start 1 wrote exactly one record (records with start_k 1: ['D3F/s28135', 'D3F/s28137', 'D3F/s28139', 'D3F/s28141', 'D3F/s28143'])
  - FAIL: no RECORD line in start 1 (os._exit inside write_trial_files; D36 finding 2) (RECORD lines: ['D3F/s28135', 'D3F/s28137', 'D3F/s28139', 'D3F/s28141', 'D3F/s28143'])
  - PENDING: start 2 reconciled the interrupted record (no start 2 in STARTS.txt yet)
  - PASS: one scripted resume only (no start k >= 3) (starts [1])
  - PENDING: start 2 ended with exit 0 (start2.log has no 'start2 exit N' line yet)

Side by side with D10 (D10 from `experiments/E9_scored_g4/pilot_d10/run/results`; D10 smoke verdict as recorded: NOT PASSED):

| item | D10 | D3F |
|---|---|---|
| tours (records) | 6 | 5 |
| tours passed (criteria; D10 as recorded) | 2 | 4 |
| tours completing every planned op | 2 | 0 |
| SAFE_STOP tours | 4 | 5 |
| handoffs completed / planned | 60 / 86 | 30 / 86 |
| per-op failure b_receive (k/n, exact 95 % CP) | 4/34 [0.033, 0.275] | 3/18 [0.036, 0.414] |
| per-op failure a_receive (k/n, exact 95 % CP) | 0/30 [0.000, 0.116] | 0/15 [0.000, 0.218] |
| per-op failure handoff (k/n, exact 95 % CP) | 4/64 [0.017, 0.152] | 3/33 [0.019, 0.243] |
| per-op failure turn (k/n, exact 95 % CP) | 0/24 [0.000, 0.142] | 2/11 [0.023, 0.518] |
| per-op failure carry (k/n, exact 95 % CP) | 0/22 [0.000, 0.154] | 0/13 [0.000, 0.247] |
| per-op failure all (k/n, exact 95 % CP) | 4/110 [0.010, 0.090] | 5/57 [0.029, 0.193] |
| E_z releases executed / planned | 8 / 11 | 5 / 10 |
| stop reasons | {'A7d: drop suspected': 3, 'A2/I1 failed': 1} | {'A7d: drop suspected': 2, 'A2/I1 failed': 1, 'jam_stop': 1, 'jam_stop+R2': 1} |
| peak RSS max MB | 1138.05 | 675.47 |
| wall total h | 8.95 | 3.69 |
- per-op failure = the op a tour stopped at (SAFE_STOP op index), divided by the ops attempted (completed + the stopping op); a report definition (INFERENCE), not a pre-registered metric. D10's carry loss (s28149 carry 3) stopped at the next handoff ('A2/I1 failed', no carry rule then), so it is attributed to that b_receive. Ops within a tour are correlated, so the bounds are optimistic.
- suggested text for the candidate's hand-filled `FILL: c2c_d42_fires` (§8): over 5 records: A7d releases 17 (17 decided; E_z 5); re-checked (windows > 1) 2: D3F/s28135 k13 (E_z) ok after 4 windows, 0.60 s; D3F/s28135 k15 (E_z) fail-safe drop, 0.60 s; drops 1 (fail-safe 1); max time from separation to decision 0.60 s; finger rule (way 4) acted in 1 release(s); P-198 alone would have stopped 0 release(s) that ended ok; P2 start-guard shifts 0, stops 0; P4 carry-rule fires 0; "A empty" stops 0; carry audits in missed_detections 0

Section runtimes (s): a_verdict_criteria 5.02, b_kill_resume 2.2, c_resources 0.08, d_stand_contact 0.6, e_carry_slip 24.19, f_d31_ledger 10.34, g_labels_turns_oracle 0.02, h_round2 0.4
