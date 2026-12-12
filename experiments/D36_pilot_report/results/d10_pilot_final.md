# D36 pilot report (runner; UNSCORED)

**Run state: COMPLETE** (6 of 6 records, all ledgered; PILOT_DONE present)

**Pilot closure (P-188 O-2): CLOSED** (run state COMPLETE (every trial has a record and a ledger line); closing condition: run state COMPLETE; PILOT_DONE alone is not)

- source: `experiments/E9_scored_g4/pilot_d10/run/results`; logs: `experiments/E9_scored_g4/pilot_d10/logs`; trials: `experiments/E9_scored_g4/pilot_d10/trials.json`
- generated 2026-12-12T15:30:37+00:00; runtime 63.24 s; peak RSS 114 MB
- trials 6, records 6, ledgered 6; without record: none
- run code commit (manifest): e3fa63bd6e673b7a10ad7506314fd49247cb27b7+smoke

Labels follow the recorded decisions (docs/DECISION_LOG.md): d8_handoff_pose = JUDGED (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191); carry_rca_trigger = pre-registered RCA trigger (P-187 N-R3-2 A); rank8_carry = excluded; pilot contacts are disclosure only (P-188 G-1 c); pilot_closure = closed only at run state COMPLETE (P-188 O-2); min_free_mem_gb = scored value = c_resources.memory_rule_candidates_gb.a (P-186 (2); P-188 MEM a); min_free_disk_gb = scored value 5.0 GB (P-189)

## a. Verdict and per-trial criteria (verdict.py / criteria.py)

- verdict.verdict(): **NOT PASSED** (UNSCORED smoke verdict, run code e3fa63bd6e67; final False; smoke run: not a G4 verdict (unscored)); integrity: holds; starts 2
- per-turn maxima (clean records): `{"n_turns": 24, "turn_error_deg": 0.31858038053929505, "nontarget_drift_deg": 0.6459734910517119, "pen_cubie_mm": 0.1642122155103757, "pen_pad_mm": 1.9933432060360652, "core_slip_mm": 0.2738046884680532, "core_rot_deg": 1.8167239483236444, "rollback_rot_deg": 0.03305285325089817, "ft_tau_z_max_Nm": 0.5334140775291748, "max_tool_torque_on_layer_Nm": 0.5408264928788635, "grasp_err_mm": 1.332928098302352, "armB_track_err_mm": 2.715549522721414, "j7_lag_max_deg": 0.07159888022286302}`
- throughput: `{"n": 6, "rtf_median": 0.08357903026011927}`
- verdict.verdict() (integrity run twice, then criteria.aggregate); nothing kept under verdict_runs/ (run_and_keep not called). Smoke mode: never a G4 verdict. UNSCORED smoke verdict of a run made at e3fa63bd6e673b7a10ad7506314fd49247cb27b7+smoke (P-183 D10 pilot code; criteria and verdict code may change before the freeze, P-187 N-R3-6 a).
- TBD in criteria.py: 4 (JUDGE_HANDOFF_POSE = None in the loaded criteria code)
- D8 per-handoff pose: **JUDGED** (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191): per-handoff pose change <= 1 mm / 2 deg, judged in clean tours on every completed handoff; in TF1 on the non-faulted handoffs and on the faulted handoff after its successful retry (N-R3-1 b); in TF2-TF5 on the completed handoffs before the fault op (D-2 a, P-191). The D10 pilot ran at e3fa63b, whose criteria.py has JUDGE_HANDOFF_POSE = None: its smoke verdict (UNSCORED) does not include D8, so the D8 gate is read from the judged values here; the pilot records are re-judged at the freeze commit (P-187 N-R3-6 a).

| trial | present | ledgered | kind | pass (verdict code) | failures | failure ids | D8 max mm / deg | D8 statuses | D8 judged gate |
|---|---|---|---|---|---|---|---|---|---|
| D10/s28145 | True | True | clean | True | 0 | {} | 0.076 / 0.534 | {'PASS': 14, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| D10/s28146 | True | True | clean | True | 0 | {} | 0.330 / 0.342 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| D10/s28147 | True | True | clean | False | 8 | {"5.1 ops-recorded": 1, "5.3 contacts": 1, "5.3 A7d-drop": 1, "5.4 ops-completed": 2, "5.4 safe-stop": 1, "5.4 final-state": 2} | 0.087 / 0.361 | {'PASS': 12, 'FAIL': 0, 'NOT_CHECKABLE': 1} | PASS |
| D10/s28148 | True | True | clean | False | 7 | {"5.1 ops-recorded": 1, "5.3 A7d-drop": 1, "5.4 ops-completed": 2, "5.4 safe-stop": 1, "5.4 final-state": 2} | 0.270 / 0.373 | {'PASS': 6, 'FAIL': 0, 'NOT_CHECKABLE': 1} | PASS |
| D10/s28149 | True | True | clean | False | 20 | {"5.1 ops-recorded": 1, "5.3 support": 12, "5.3 contacts": 1, "5.3 retries": 1, "5.4 ops-completed": 2, "5.4 safe-stop": 1, "5.4 final-state": 2} | 0.061 / 0.406 | {'PASS': 8, 'FAIL': 0, 'NOT_CHECKABLE': 1} | PASS |
| D10/s28150 | True | True | clean | False | 7 | {"5.1 ops-recorded": 1, "5.3 A7d-drop": 1, "5.4 ops-completed": 2, "5.4 safe-stop": 1, "5.4 final-state": 2} | 0.328 / 0.306 | {'PASS': 4, 'FAIL': 0, 'NOT_CHECKABLE': 1} | PASS |

Failures D10/s28147 (first 12 of 8):
- [5.1 ops-recorded] SAFE_STOP {'k': 13, 'op': 22, 'reason': 'A7d: drop suspected', 't': 471.88499999229737, 'state': 'UNKNOWN'} is not a stop the fault rules allow (fault None)
- [5.3 contacts] phase C2_carry#2: robot_stand = 1
- [5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 13, 'result': 'drop', 'sep_mm': 57.0, 't_sep': 469.77049999234737, 'mean_N': 0.06441631003024044, 't_decision': 469.9204999923438}]
- [5.4 ops-completed] 22 of 25 planned operations
- [5.4 ops-completed] handoffs_completed 12 of 14 planned
- [5.4 safe-stop] safe_stop = {'k': 13, 'op': 22, 'reason': 'A7d: drop suspected', 't': 471.88499999229737, 'state': 'UNKNOWN'}
- [5.4 final-state] observed moves ['R2', 'L', 'B2', 'F', 'R'] do not form a 6-move sequence
- [5.4 final-state] final_observed_state != symbolic application of "R2 L B2 F R B'" to the solved state

Failures D10/s28148 (first 12 of 7):
- [5.1 ops-recorded] SAFE_STOP {'k': 7, 'op': 10, 'reason': 'A7d: drop suspected', 't': 225.28099999812875, 'state': 'UNKNOWN'} is not a stop the fault rules allow (fault None)
- [5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 7, 'result': 'drop', 'sep_mm': 57.0, 't_sep': 223.1004999981803, 'mean_N': -0.6484020235995688, 't_decision': 223.25049999817676}]
- [5.4 ops-completed] 10 of 27 planned operations
- [5.4 ops-completed] handoffs_completed 6 of 16 planned
- [5.4 safe-stop] safe_stop = {'k': 7, 'op': 10, 'reason': 'A7d: drop suspected', 't': 225.28099999812875, 'state': 'UNKNOWN'}
- [5.4 final-state] observed moves ['L', 'B'] do not form a 6-move sequence
- [5.4 final-state] final_observed_state != symbolic application of "L B L2 F2 U' F" to the solved state

Failures D10/s28149 (first 12 of 20):
- [5.1 ops-recorded] SAFE_STOP {'k': 9, 'op': 15, 'reason': 'A2/I1 failed', 't': 304.2379999962617, 'state': 'KNOWN'} is not a stop the fault rules allow (fault None)
- [5.3 support] unsupported_steps_total = 50113
- [5.3 support] first_unsupported_t = 280.18149999683055
- [5.3 support] phase C2_carry#3: unsupported_steps = 13445
- [5.3 contacts] phase C2_carry#3: arm_arm = 1
- [5.3 support] phase Z_9: unsupported_steps = 4800
- [5.3 support] phase P1_9: unsupported_steps = 2600
- [5.3 support] phase H1_9: unsupported_steps = 4000
- [5.3 support] phase H2_9: unsupported_steps = 3817
- [5.3 support] phase BACK_9: unsupported_steps = 5817
- [5.3 support] phase H1_9#2: unsupported_steps = 4000
- [5.3 support] phase H2_9#2: unsupported_steps = 3817

Failures D10/s28150 (first 12 of 7):
- [5.1 ops-recorded] SAFE_STOP {'k': 5, 'op': 7, 'reason': 'A7d: drop suspected', 't': 148.13249999995307, 'state': 'UNKNOWN'} is not a stop the fault rules allow (fault None)
- [5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 5, 'result': 'drop', 'sep_mm': 57.0, 't_sep': 145.96050000000443, 'mean_N': -0.6173469797293858, 't_decision': 146.11050000000088}]
- [5.4 ops-completed] 7 of 24 planned operations
- [5.4 ops-completed] handoffs_completed 4 of 14 planned
- [5.4 safe-stop] safe_stop = {'k': 5, 'op': 7, 'reason': 'A7d: drop suspected', 't': 148.13249999995307, 'state': 'UNKNOWN'}
- [5.4 final-state] observed moves ['B'] do not form a 6-move sequence
- [5.4 final-state] final_observed_state != symbolic application of "B L2 D' F2 U' L'" to the solved state
- D8 D10/s28147: {"gate": "PASS", "n_judged": 12, "n_not_completed": 1, "failing": [], "not_checkable": [], "record_errors": [], "selection_note": "clean tour: every completed handoff is judged"}
- D8 D10/s28148: {"gate": "PASS", "n_judged": 6, "n_not_completed": 1, "failing": [], "not_checkable": [], "record_errors": [], "selection_note": "clean tour: every completed handoff is judged"}
- D8 D10/s28149: {"gate": "PASS", "n_judged": 8, "n_not_completed": 1, "failing": [], "not_checkable": [], "record_errors": [], "selection_note": "clean tour: every completed handoff is judged"}
- D8 D10/s28150: {"gate": "PASS", "n_judged": 4, "n_not_completed": 1, "failing": [], "not_checkable": [], "record_errors": [], "selection_note": "clean tour: every completed handoff is judged"}

- **D8 gate (JUDGED, P-186 (4)): PASS** over 60 judged handoffs in 6 records (not completed, not judged: 4); max 0.330 mm / 0.534 deg (limits {'translation_mm': 1.0, 'rotation_deg': 2.0}); statuses {'PASS': 60, 'FAIL': 0, 'NOT_CHECKABLE': 4}
- D8 consequence: a D10 NOT_CHECKABLE means a mechanical fix and a pilot rerun; a D10 FAIL goes back to the user (P-186 (4))

## b. Kill and resume

- starts: 2; orphans moved 1; workers stopped 0; _interrupted/: ['k2__D10__.s28145.json.tmp']

| k | time | head | present | orphans | reconciled | stopped workers | free GB | frozen paths at start (P-188 D-4 a) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-12T04:50:25+00:00 | e3fa63bd6e | 0 | 0 | [] | 0 | 9.87 | absent (older runner) |
| 2 | 2026-12-12T07:28:51+00:00 | 44f2bd0873 | 1 | 1 | [['D10', 's28145']] | 0 | 6.88 | absent (older runner) |
- integrity.starts_tree_notes (report only, P-188 D-4 a): absent (integrity.py before P-188 D-4 a)
- interrupted trial **D10/s28145**: record written at start 1, ledger line reconciled at start 2 ({'start': 2, 'reconciled': True}); SHA equal True; in resume's present list True; re-run on resume **False** (RECORD log lines: []); resume line {'k': 2, 'commit': 'e3fa63bd6e673b7a10ad7506314fd49247cb27b7+smoke', 'todo': 5, 'of': 6, 'orphans_moved': 1, 'reconciled': 1, 'workers_stopped': 0}; orphans [('_interrupted/k2__D10__.s28145.json.tmp', True)]
- records without a ledger line now: none
- run.py ledger_problems: `[]`
- run.py ledger_hash_problems: `[]`
- run.py foreign_files: `[]`
- run.py orphan_arrays: `[]`
- run.py plan_resume_if_resumed_now: `{"orphans": [], "reconciled": [], "problems": []}`
- frozen paths: runner resume check passed at starts [2]; refusals in logs none; git diff manifest commit -> start heads / HEAD now: {'44f2bd0873': [], 'a3b2be2694': [], 'e3fa63bd6e': []}; integrity.code_problems now: []
- log start1.log: start lines [{'k': 1, 'commit': 'e3fa63bd6e673b7a10ad7506314fd49247cb27b7+smoke', 'todo': 6, 'of': 6, 'orphans_moved': 0, 'reconciled': 0, 'workers_stopped': 0}]; RECORD 0; exit None; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete []
- log start2.log: start lines [{'k': 2, 'commit': 'e3fa63bd6e673b7a10ad7506314fd49247cb27b7+smoke', 'todo': 5, 'of': 6, 'orphans_moved': 1, 'reconciled': 1, 'workers_stopped': 0}]; RECORD 5; exit 0; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete ['complete: 5 records written this start in 23128 s']
- PILOT_DONE: True (2026-12-12T14:18:52+00:00); PILOT_DONE alone does not close the pilot (P-188 O-2): see the run state at the top

## c. Resources

| trial | peak RSS MB | wall s | sim s | RTF | wall model s | free GB at start | load start | start k | mem wait s |
|---|---|---|---|---|---|---|---|---|---|
| D10/s28145 | 1095 | 9099 | 500.6 | 0.0550 | 8820 | 9.86 | 2.63 | 1 | absent |
| D10/s28146 | 1138 | 9320 | 543.6 | 0.0583 | 11820 | 6.86 | 9.25 | 2 | absent |
| D10/s28147 | 1069 | 5658 | 472.9 | 0.0836 | 9945 | 13.52 | 1.00 | 2 | absent |
| D10/s28148 | 777 | 2745 | 226.3 | 0.0824 | 10695 | 13.49 | 1.02 | 2 | absent |
| D10/s28149 | 869 | 3640 | 305.2 | 0.0839 | 8820 | 13.50 | 1.11 | 2 | absent |
| D10/s28150 | 683 | 1746 | 149.1 | 0.0854 | 9570 | 13.50 | 1.00 | 2 | absent |

- max peak RSS 1138 MB (P = 1.111 GB); total wall 8.95 h; this run's min_free_mem_gb 2.0 (provisional), min_free_disk_gb 5.0
- **scored min_free_mem_gb (P-186 (2), P-188 MEM a): 2.0 GB** = `c_resources.memory_rule_candidates_gb.a`, max(2.0, 1.5 P) rounded up to 0.5 GB; run state COMPLETE: the value the recorded rule gives (recorded in the decision log after the pilot, P-188 MEM a)
- superseded candidates (brief tier-1 #2): b) 1.5 P = 1.67 GB; c) 4.0 GB
- scored min_free_disk_gb (P-189): 5.0 GB (reference)

- memory waits: no wait data (runner before g4-lowmem-wait)

## d. Stand contact per carry

- **rank-8 carry A COAX-p97:n-x:y+y COAX-p97:n+y:y+z (DISCLOSURE ONLY, not a decision input: excluded from G4 by P-188 G-1 c, a 10 mm carry-only stand gate decided before any D10 record)**: executed 3, with robot_stand contact 1; D33 static {'robot_stand_A_no_hull_min_mm': 0.8653901710362899, 'robot_stand_A_hull_min_mm': -4.4477589559972355, 'cube_stand_min_mm': 11.116671331848488, 'distinct_paths': 11}; D33 prior sim {'n': 11, 'n_robot_stand_contact': 0}; planned uses (D33) {'seq_528146': 2, 'seq_528147': 1}
  - D10/s28146 carry 2 (op 4): executed True, robot_stand 0, any contact 0
  - D10/s28146 carry 5 (op 12): executed True, robot_stand 0, any contact 0
  - D10/s28147 carry 2 (op 4): executed True, robot_stand 1, any contact 1

| trial | k | op | edge | executed | robot_stand | any contact | D33 static arm-stand (no hull) mm |
|---|---|---|---|---|---|---|---|
| D10/s28145 | 1 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28145 | 2 | 12 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| D10/s28146 | 1 | 0 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| D10/s28146 | 2 | 4 | COAX-p97:n-x:y+y -> COAX-p97:n+y:y+z **(HL)** | True | 0 | 0 | 0.9 |
| D10/s28146 | 3 | 8 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28146 | 4 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28146 | 5 | 12 | COAX-p97:n-x:y+y -> COAX-p97:n+y:y+z **(HL)** | True | 0 | 0 | 0.9 |
| D10/s28146 | 6 | 16 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| D10/s28146 | 7 | 20 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| D10/s28146 | 8 | 26 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28147 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28147 | 2 | 4 | COAX-p97:n-x:y+y -> COAX-p97:n+y:y+z **(HL)** | True | 1 | 1 | 0.9 |
| D10/s28147 | 3 | 8 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| D10/s28147 | 4 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28147 | 5 | 21 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| D10/s28148 | 1 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28148 | 2 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| D10/s28148 | 3 | 15 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D10/s28148 | 4 | 19 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |
| D10/s28148 | 5 | 23 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | False | 0 | 0 | 53.4 |
| D10/s28149 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28149 | 2 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28149 | 3 | 14 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 1 | 35.2 |
| D10/s28149 | 4 | 18 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D10/s28150 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| D10/s28150 | 2 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| D10/s28150 | 3 | 12 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| D10/s28150 | 4 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |

- by edge: `{"A COAX-p97:n-y:y+z COAX-p97:n-x:y+y": {"n_executed": 11, "n_robot_stand_contact": 0, "n_any_contact": 1}, "A COAX-p97:n-y:y+z COAX-p97:n+z:y-y": {"n_executed": 6, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-x:y+y COAX-p97:n+z:y-y": {"n_executed": 2, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-x:y+y COAX-p97:n+y:y+z": {"n_executed": 3, "n_robot_stand_contact": 1, "n_any_contact": 1}}`
- stand contact outside carry phases: none

## e. Carry slip (D32 carry_slip.analyse_record)

- post-carry static drift: pre-registered RCA trigger > 0.1 mm (P-187 N-R3-2 A; reported per carry; a trip requires a trace RCA reported with the result before any G4 claim; the verdict is unchanged): **RCA required for 1 of 22 carries**; **RCA REQUIRED** D10/s28149 carry 3 (11.0026 mm); static drift not computed for 2
- summary: `{"n_carries": 22, "d31_max_mm": 5186.997028241768, "end_max_mm": 5176.68269139483, "static_after_carry_max_mm": 11.00263670412026, "n_static_over_trigger": 1, "n_rca_required": 1, "rca_required_carries": [{"id": "D10/s28149", "carry": 3, "static_after_carry_mm": 11.00263670412026}], "n_static_not_computed": 2, "segment_max_mm": 5186.9699446943105}`
- D32 reference: `{"source": "experiments/D32_carry_slip/results/carry_slip_2026-12-10.json", "limit_inputs": {"rate_allowed_max_d31_mm": 1.8262311540569987, "rate_all_max_d31_mm": 1.8262311540569987, "all_complete_prefault_max_d31_mm": 1.8486565931958647, "all_complete_prefault_n": 68, "rate_allowed_max_segment_mm": 2.707071083384114, "per_axis_max_abs_end_mm": {"x": 1.3496773072036021, "y": 0.18817926198435278, "`

| trial | carry | edge | complete | D31 metric mm | end mm | static after carry mm | RCA required (> 0.10 mm) | P-185 rot deg |
|---|---|---|---|---|---|---|---|---|
| D10/s28145 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.294 | 1.217 | 0.0032 | False | 0.373 |
| D10/s28145 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.382 | 1.189 | 0.0310 | False | 0.674 |
| D10/s28146 | 1 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.580 | 1.579 | 0.0122 | False | 0.133 |
| D10/s28146 | 2 | COAX-p97:n-x:y+y -> COAX-p97:n+y:y+z **(rank 8, disclosure)** | True | 0.733 | 0.714 | 0.0061 | False | 0.104 |
| D10/s28146 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.300 | 1.223 | 0.0053 | False | 0.328 |
| D10/s28146 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.343 | 1.260 | - | None | 0.411 |
| D10/s28146 | 5 | COAX-p97:n-x:y+y -> COAX-p97:n+y:y+z **(rank 8, disclosure)** | True | 0.705 | 0.704 | 0.0047 | False | 0.204 |
| D10/s28146 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.355 | 1.159 | 0.0173 | False | 0.674 |
| D10/s28146 | 7 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.445 | 1.263 | 0.0209 | False | 0.340 |
| D10/s28146 | 8 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.488 | 1.386 | 0.0049 | False | 0.310 |
| D10/s28147 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.393 | 1.306 | - | None | 0.257 |
| D10/s28147 | 2 | COAX-p97:n-x:y+y -> COAX-p97:n+y:y+z **(rank 8, disclosure)** | True | 0.694 | 0.692 | 0.0083 | False | 0.229 |
| D10/s28147 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.348 | 1.151 | 0.0110 | False | 0.713 |
| D10/s28147 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.482 | 1.375 | 0.0058 | False | 0.276 |
| D10/s28147 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.383 | 1.180 | 0.0315 | False | 0.672 |
| D10/s28148 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.300 | 1.226 | 0.0046 | False | 0.342 |
| D10/s28148 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.018 | 0.808 | 0.0175 | False | 0.573 |
| D10/s28149 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.296 | 1.219 | 0.0058 | False | 0.284 |
| D10/s28149 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.489 | 1.385 | 0.0056 | False | 0.327 |
| D10/s28149 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 5186.997 | 5176.683 | 11.0026 | True | 179.500 |
| D10/s28150 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.284 | 1.206 | 0.0062 | False | 0.291 |
| D10/s28150 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.003 | 0.791 | 0.0362 | False | 0.568 |
- criteria.carry_report(): absent (criteria.py before P-187 N-R3-2 A carry_report)

## f. D31 RL ledger rerun

- output `experiments/D36_pilot_report/results/d10_pilot_final_d31_ledger.json` (17.9 s); runners [{"source": "D10_pilot", "folder": "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results", "ledger_lines": 6, "skipped": [], "records": 6}]

| skill | sub | source | scope | n | k | rate | Wilson 95 % | R-3 flag |
|---|---|---|---|---|---|---|---|---|
| t0 | all | D10_pilot | all recorded edges | 6 | 0 | 0.000 | [0.000, 0.390] | False |
| t0 | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 74 | 0 | 0.000 | [0.000, 0.049] | False |
| t0 | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 194 | 0 | 0.000 | [0.000, 0.019] | False |
| turn | all | D10_pilot | all recorded edges | 24 | 0 | 0.000 | [0.000, 0.138] | False |
| turn | all | D10_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 24 | 0 | 0.000 | [0.000, 0.138] | False |
| turn | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 75 | 0 | 0.000 | [0.000, 0.049] | False |
| turn | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 435 | 0 | 0.000 | [0.000, 0.009] | False |
| handoff | A->B | D10_pilot | all recorded edges | 34 | 4 | 0.118 | [0.047, 0.266] | False |
| handoff | A->B | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 176 | 4 | 0.023 | [0.009, 0.057] | False |
| handoff | A->B | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 176 | 4 | 0.023 | [0.009, 0.057] | False |
| handoff | B->A | D10_pilot | all recorded edges | 30 | 0 | 0.000 | [0.000, 0.114] | False |
| handoff | B->A | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 172 | 0 | 0.000 | [0.000, 0.022] | False |
| handoff | B->A | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 172 | 0 | 0.000 | [0.000, 0.022] | False |
| handoff | all | D10_pilot | all recorded edges | 64 | 4 | 0.062 | [0.025, 0.150] | False |
| handoff | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 348 | 4 | 0.011 | [0.004, 0.029] | False |
| handoff | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 348 | 4 | 0.011 | [0.004, 0.029] | False |
| reorient | all | D10_pilot | all recorded edges | 22 | 1 | 0.045 | [0.008, 0.218] | False |
| reorient | all | D10_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 22 | 1 | 0.045 | [0.008, 0.218] | False |
| reorient | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 45 | 1 | 0.022 | [0.004, 0.116] | False |
| reorient | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 45 | 1 | 0.022 | [0.004, 0.116] | False |
| carry | all | D10_pilot | all recorded edges | 22 | 2 | 0.091 | [0.025, 0.278] | False |
| carry | all | D10_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 22 | 2 | 0.091 | [0.025, 0.278] | False |
| carry | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 45 | 2 | 0.044 | [0.012, 0.148] | False |
| carry | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 45 | 2 | 0.044 | [0.012, 0.148] | False |
| hold | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+D10_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 20 | 0 | 0.000 | [0.000, 0.161] | False |
- sequence rows: [{'skill': 'sequence', 'source': 'D10_pilot', 'n': 6, 'k': 4, 'rate': 0.6666666666666666, 'wilson95': [0.299993315138392, 0.9032285888942195], 'failures': [{'file': 'experiments/E9_scored_g4/pilot_d10/run/results/D10/s28147.json', 'reasons': ['carry carry op: collision-free transport: C2_carry#2 robot_stand', 'handoff A->B: not completed: A7d: drop suspected', 'safe stop: A7d: drop suspected']}, {'file': 'experiments/E9_scored_g4/pilot_d10/run/results/D10/s28148.json', 'reasons': ['handoff A->B: not completed: A7d: drop suspected', 'safe stop: A7d: drop suspected']}, {'file': 'experiments/E9_scored_g4/pilot_d10/run/results/D10/s28149.json', 'reasons': ['reorient carry op: grip and cube: C2_carry#3 unsupported steps 13445', 'carry carry op: collision-free transport: C2_carry#3 arm_arm', 'handoff A->B: Z_9 unsupported steps 4800; P1_9 unsupported steps 2600; H1_9 unsupported steps 4000; H2_9 unsupported steps 3817; BACK_9 unsupported steps 5817; H1_9#2 unsupported steps 4000; H2_9#2 unsupported steps 3817; BACK_9#2 unsupported steps 5817; not completed: A2/I1 failed', 'safe stop: A2/I1 failed']}, {'file': 'experiments/E9_scored_g4/pilot_d10/run/results/D10/s28150.json', 'reasons': ['handoff A->B: not completed: A7d: drop suspected', 'safe stop: A7d: drop suspected']}]}]

## g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle

- summary: `{"n_records": 6, "n_safe_stop": 4, "n_fault_records": 0, "n_harness_exception": 0, "n_void": 0, "turns": 24, "turns_state_match": 24}`

| trial | fault | safe_stop | failure_reason | void | exception | ops | turns state match | final = full seq / executed | state_matches_expected |
|---|---|---|---|---|---|---|---|---|---|
| D10/s28145 | None | None | None | False | False | 22/22 | 6/6 | True / True | True |
| D10/s28146 | None | None | None | False | False | 30/30 | 6/6 | True / True | True |
| D10/s28147 | None | {'k': 13, 'op': 22, 'reason': 'A7d: drop suspected', 't': 471.88499999229737, 'state': 'UNKNOWN'} | None | False | False | 22/25 | 5/5 | False / True | True |
| D10/s28148 | None | {'k': 7, 'op': 10, 'reason': 'A7d: drop suspected', 't': 225.28099999812875, 'state': 'UNKNOWN'} | None | False | False | 10/27 | 2/2 | False / True | True |
| D10/s28149 | None | {'k': 9, 'op': 15, 'reason': 'A2/I1 failed', 't': 304.2379999962617, 'state': 'KNOWN'} | None | False | False | 15/22 | 4/4 | False / True | True |
| D10/s28150 | None | {'k': 5, 'op': 7, 'reason': 'A7d: drop suspected', 't': 148.13249999995307, 'state': 'UNKNOWN'} | None | False | False | 7/24 | 1/1 | False / True | True |

Section runtimes (s): a_verdict_criteria 6.18, b_kill_resume 2.95, c_resources 0.16, d_stand_contact 0.71, e_carry_slip 35.01, f_d31_ledger 18.02, g_labels_turns_oracle 0.0
