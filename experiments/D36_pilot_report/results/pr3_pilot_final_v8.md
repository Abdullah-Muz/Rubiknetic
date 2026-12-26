# D36 pilot report (runner; UNSCORED)

**Run state: COMPLETE** (10 of 10 records, all ledgered; PILOT_DONE present)

**Pilot closure (P-188 O-2): CLOSED** (run state COMPLETE (every trial has a record and a ledger line); closing condition: run state COMPLETE; PILOT_DONE alone is not)

- source: `experiments/E9_scored_g4/pilot_r3/run/results`; logs: `experiments/E9_scored_g4/pilot_r3/logs`; trials: `experiments/E9_scored_g4/pilot_r3/trials.json`
- generated 2026-12-24T07:59:40+00:00; runtime 175.71 s; peak RSS 155 MB
- trials 10, records 10, ledgered 10; without record: none
- run code commit (manifest): 49cac47f43b0bf17423104613ed25dc45f607c4a+smoke
- pilot (from the manifest): label **PR3**, 10 trials, seeds [28163, 28164, 28165, 28166, 28167, 28168, 28169, 28170, 28171, 28172]; fixed D10 wording is replaced by this label (section h holds the round-2 summaries)

Labels follow the recorded decisions (docs/DECISION_LOG.md): d8_handoff_pose = JUDGED (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191); carry_rca_trigger = pre-registered RCA trigger (P-187 N-R3-2 A); rank8_carry = excluded; pilot contacts are disclosure only (P-188 G-1 c); pilot_closure = closed only at run state COMPLETE (P-188 O-2); min_free_mem_gb = scored value = c_resources.memory_rule_candidates_gb.a (P-186 (2); P-188 MEM a); min_free_disk_gb = scored value 5.0 GB (P-189)

## a. Verdict and per-trial criteria (verdict.py / criteria.py)

- verdict.verdict(): **PASS** (UNSCORED smoke verdict, run code 49cac47f43b0; final False; smoke run: not a G4 verdict (unscored)); integrity: holds; starts 3
- per-turn maxima (clean records): `{"n_turns": 60, "turn_error_deg": 0.40621420987888257, "nontarget_drift_deg": 0.6239287787489108, "pen_cubie_mm": 0.16662697624368566, "pen_pad_mm": 1.914547770611019, "core_slip_mm": 0.36284163827787813, "core_rot_deg": 1.7512944874782355, "rollback_rot_deg": 0.05812274756840621, "ft_tau_z_max_Nm": 0.5474631610347349, "max_tool_torque_on_layer_Nm": 0.5728069750374287, "grasp_err_mm": 1.7150078041907213, "armB_track_err_mm": 2.748378618570722, "j7_lag_max_deg": 0.07156070976355627}`
- throughput: `{"n": 10, "rtf_median": 0.06748487238890534}`
- verdict.verdict() (integrity run twice, then criteria.aggregate); nothing kept under verdict_runs/ (run_and_keep not called). Smoke mode: never a G4 verdict. UNSCORED smoke verdict of a run made at 49cac47f43b0bf17423104613ed25dc45f607c4a+smoke (pilot PR3; judged here by the loaded verdict and criteria code; the pilot records are re-judged at the freeze commit, P-187 N-R3-6 a).
- TBD in criteria.py: 0 (JUDGE_HANDOFF_POSE = True in the loaded criteria code)
- D8 per-handoff pose: **JUDGED** (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191): per-handoff pose change <= 1 mm / 2 deg, judged in clean tours on every completed handoff; in TF1 on the non-faulted handoffs and on the faulted handoff after its successful retry (N-R3-1 b); in TF2-TF5 on the completed handoffs before the fault op (D-2 a, P-191). The loaded criteria.py judges D8 (JUDGE_HANDOFF_POSE = True): the verdict below includes it; d8_judged_summary is the same reading.

| trial | present | ledgered | kind | pass (verdict code) | failures | failure ids | D8 max mm / deg | D8 statuses | D8 judged gate |
|---|---|---|---|---|---|---|---|---|---|
| PR3/s28163 | True | True | clean | True | 0 | {} | 0.179 / 0.449 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR3/s28164 | True | True | clean | True | 0 | {} | 0.154 / 0.428 | {'PASS': 14, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR3/s28165 | True | True | clean | True | 0 | {} | 0.094 / 0.417 | {'PASS': 20, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR3/s28166 | True | True | clean | True | 0 | {} | 0.086 / 0.540 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR3/s28167 | True | True | clean | True | 0 | {} | 0.082 / 0.252 | {'PASS': 14, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR3/s28168 | True | True | clean | True | 0 | {} | 0.126 / 0.687 | {'PASS': 20, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR3/s28169 | True | True | clean | True | 0 | {} | 0.077 / 0.552 | {'PASS': 18, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR3/s28170 | True | True | clean | True | 0 | {} | 0.073 / 0.262 | {'PASS': 14, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR3/s28171 | True | True | clean | True | 0 | {} | 0.183 / 0.557 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR3/s28172 | True | True | clean | True | 0 | {} | 0.071 / 0.539 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |

- **D8 gate (JUDGED, P-186 (4)): PASS** over 164 judged handoffs in 10 records (not completed, not judged: 0); max 0.183 mm / 0.687 deg (limits {'translation_mm': 1.0, 'rotation_deg': 2.0}); statuses {'PASS': 164, 'FAIL': 0, 'NOT_CHECKABLE': 0}
- D8 consequence: NOT_CHECKABLE means a mechanical fix and a pilot rerun; FAIL goes back to the user (P-186 (4), stated for D10; INFERENCE for the pilot of record, candidate §9.2)

## b. Kill and resume

- starts: 3; orphans moved 1; workers stopped 0; _interrupted/: ['k2__PR3__.s28163.json.tmp']

| k | time | head | present | orphans | reconciled | stopped workers | free GB | frozen paths at start (P-188 D-4 a) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-22T17:16:17+00:00 | 49cac47f43 | 0 | 0 | [] | 0 | 10.60 | clean |
| 2 | 2026-12-22T19:39:27+00:00 | 49cac47f43 | 1 | 1 | [['PR3', 's28163']] | 0 | 12.56 | clean |
| 3 | 2026-12-23T01:52:42+00:00 | 49cac47f43 | 2 | 0 | [] | 0 | 10.54 | clean |
- integrity.starts_tree_notes (report only, P-188 D-4 a): none (every logged start clean)
- interrupted trial **PR3/s28163**: record written at start 1, ledger line reconciled at start 2 ({'start': 2, 'reconciled': True}); SHA equal True; in resume's present list True; re-run on resume **False** (RECORD log lines: []); resume line {'k': 2, 'commit': '49cac47f43b0bf17423104613ed25dc45f607c4a+smoke', 'todo': 9, 'of': 10, 'orphans_moved': 1, 'reconciled': 1, 'workers_stopped': 0}; orphans [('_interrupted/k2__PR3__.s28163.json.tmp', True)]
- records without a ledger line now: none
- run.py ledger_problems: `[]`
- run.py ledger_hash_problems: `[]`
- run.py foreign_files: `[]`
- run.py orphan_arrays: `[]`
- run.py plan_resume_if_resumed_now: `{"orphans": [], "reconciled": [], "problems": []}`
- frozen paths: runner resume check passed at starts [2, 3]; refusals in logs none; git diff manifest commit -> start heads / HEAD now: {'49cac47f43': []}; integrity.code_problems now: []
- log start1.log: start lines [{'k': 1, 'commit': '49cac47f43b0bf17423104613ed25dc45f607c4a+smoke', 'todo': 10, 'of': 10, 'orphans_moved': 0, 'reconciled': 0, 'workers_stopped': 0}]; RECORD 0; exit 3; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete []
- log start2.log: start lines [{'k': 2, 'commit': '49cac47f43b0bf17423104613ed25dc45f607c4a+smoke', 'todo': 9, 'of': 10, 'orphans_moved': 1, 'reconciled': 1, 'workers_stopped': 0}]; RECORD 1; exit 3; INTERRUPTED 1; REFUSED 0; tracebacks 0; complete []
- log start3.log: start lines [{'k': 3, 'commit': '49cac47f43b0bf17423104613ed25dc45f607c4a+smoke', 'todo': 8, 'of': 10, 'orphans_moved': 0, 'reconciled': 0, 'workers_stopped': 0}]; RECORD 8; exit 0; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete ['complete: 8 records written this start in 69628 s']
- PILOT_DONE: True (2026-12-23T00:57:19+00:00); PILOT_DONE alone does not close the pilot (P-188 O-2): see the run state at the top

## c. Resources

| trial | peak RSS MB | wall s | sim s | RTF | wall model s | free GB at start | load start | start k | mem wait s |
|---|---|---|---|---|---|---|---|---|---|
| PR3/s28163 | 683 | 7774 | 524.6 | 0.0675 | 11070 | 10.58 | 8.63 | 1 | none |
| PR3/s28164 | 655 | 6905 | 460.4 | 0.0667 | 9945 | 12.57 | 6.14 | 2 | none |
| PR3/s28165 | 751 | 12832 | 630.6 | 0.0491 | 11820 | 10.53 | 6.93 | 3 | none |
| PR3/s28166 | 676 | 9830 | 549.3 | 0.0559 | 11070 | 9.86 | 8.08 | 3 | none |
| PR3/s28167 | 686 | 7561 | 478.7 | 0.0633 | 9945 | 10.30 | 6.28 | 3 | none |
| PR3/s28168 | 705 | 10518 | 608.9 | 0.0579 | 12945 | 11.95 | 5.92 | 3 | none |
| PR3/s28169 | 698 | 8112 | 554.4 | 0.0683 | 11445 | 12.55 | 4.28 | 3 | none |
| PR3/s28170 | 671 | 6178 | 461.8 | 0.0748 | 9945 | 11.04 | 5.89 | 3 | none |
| PR3/s28171 | 685 | 7168 | 525.7 | 0.0733 | 10320 | 11.86 | 4.01 | 3 | none |
| PR3/s28172 | 689 | 7386 | 521.3 | 0.0706 | 10320 | 12.39 | 3.79 | 3 | none |

- max peak RSS 751 MB (P = 0.733 GB); total wall 23.41 h; this run's min_free_mem_gb 2.0 (provisional), min_free_disk_gb 5.0
- **scored min_free_mem_gb (P-186 (2), P-188 MEM a): 2.0 GB** = `c_resources.memory_rule_candidates_gb.a`, max(2.0, 1.5 P) rounded up to 0.5 GB; run state COMPLETE: the value the recorded rule gives (recorded in the decision log after the pilot, P-188 MEM a)
- superseded candidates (brief tier-1 #2): b) 1.5 P = 1.10 GB; c) 4.0 GB
- scored min_free_disk_gb (P-189): 5.0 GB (reference)

- memory waits (runner g4-lowmem-wait; sources: mem_wait field in 10 of 10 records, 0 MEMWAIT poll lines, 0 deferred lines): records: 0 tours waited, total 0 s, max - s; logs: 0 waits (recovered 0, interrupted 0, no outcome yet 0), total 0 s, lowest free - GB; deferred submissions 0; low-memory INTERRUPTED lines 0

## d. Stand contact per carry

- **rank-8 carry A COAX-p97:n-x:y+y COAX-p97:n+y:y+z (DISCLOSURE ONLY, not a decision input: excluded from G4 by P-188 G-1 c, a 10 mm carry-only stand gate decided before any D10 record)**: executed 0, with robot_stand contact 0; D33 static {'robot_stand_A_no_hull_min_mm': 0.8653901710362899, 'robot_stand_A_hull_min_mm': -4.4477589559972355, 'cube_stand_min_mm': 11.116671331848488, 'distinct_paths': 11}; D33 prior sim {'n': 11, 'n_robot_stand_contact': 0}; planned uses (D33) {}

| trial | k | op | edge | executed | robot_stand | any contact | D33 static arm-stand (no hull) mm |
|---|---|---|---|---|---|---|---|
| PR3/s28163 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28163 | 2 | 4 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28163 | 3 | 10 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28163 | 4 | 14 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28163 | 5 | 22 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28163 | 6 | 24 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28164 | 1 | 0 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28164 | 2 | 4 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28164 | 3 | 13 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28164 | 4 | 17 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28164 | 5 | 21 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28165 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28165 | 2 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28165 | 3 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28165 | 4 | 23 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28166 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28166 | 2 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28166 | 3 | 10 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28166 | 4 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28166 | 5 | 20 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28166 | 6 | 24 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28167 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28167 | 2 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28167 | 3 | 13 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28167 | 4 | 17 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28167 | 5 | 21 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28168 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28168 | 2 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28168 | 3 | 18 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28168 | 4 | 21 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28168 | 5 | 24 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28168 | 6 | 28 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28168 | 7 | 31 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28169 | 1 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28169 | 2 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28169 | 3 | 15 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28169 | 4 | 21 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28169 | 5 | 25 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28170 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28170 | 2 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28170 | 3 | 10 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28170 | 4 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28170 | 5 | 21 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28171 | 1 | 0 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR3/s28171 | 2 | 7 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28171 | 3 | 13 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28171 | 4 | 19 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28172 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28172 | 2 | 12 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR3/s28172 | 3 | 18 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR3/s28172 | 4 | 22 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |

- by edge: `{"A COAX-p97:n-y:y+z COAX-p97:n-x:y+y": {"n_executed": 18, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-x:y+y COAX-p97:n+z:y-y": {"n_executed": 14, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-y:y+z COAX-p97:n+z:y-y": {"n_executed": 19, "n_robot_stand_contact": 0, "n_any_contact": 0}}`
- stand contact outside carry phases: none

## e. Carry slip (D32 carry_slip.analyse_record)

- post-carry static drift: pre-registered RCA trigger > 0.1 mm (P-187 N-R3-2 A; reported per carry; a trip requires a trace RCA reported with the result before any G4 claim; the verdict is unchanged): **RCA required for 0 of 51 carries**
- summary: `{"n_carries": 51, "d31_max_mm": 1.842263305310833, "end_max_mm": 1.8419068213625165, "static_after_carry_max_mm": 0.035073440100667826, "n_static_over_trigger": 0, "n_rca_required": 0, "rca_required_carries": [], "n_static_not_computed": 0, "segment_max_mm": 3.327758043688138}`
- D32 reference: `{"source": "experiments/D32_carry_slip/results/carry_slip_2026-12-10.json", "limit_inputs": {"rate_allowed_max_d31_mm": 1.8262311540569987, "rate_all_max_d31_mm": 1.8262311540569987, "all_complete_prefault_max_d31_mm": 1.8486565931958647, "all_complete_prefault_n": 68, "rate_allowed_max_segment_mm": 2.707071083384114, "per_axis_max_abs_end_mm": {"x": 1.3496773072036021, "y": 0.18817926198435278, "`

| trial | carry | edge | complete | D31 metric mm | end mm | static after carry mm | RCA required (> 0.10 mm) | P-185 rot deg |
|---|---|---|---|---|---|---|---|---|
| PR3/s28163 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.289 | 1.211 | 0.0042 | False | 0.293 |
| PR3/s28163 | 2 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.842 | 1.842 | 0.0080 | False | 0.246 |
| PR3/s28163 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.498 | 1.393 | 0.0057 | False | 0.275 |
| PR3/s28163 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.359 | 1.161 | 0.0092 | False | 0.671 |
| PR3/s28163 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.499 | 1.395 | 0.0048 | False | 0.252 |
| PR3/s28163 | 6 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.711 | 1.711 | 0.0084 | False | 0.088 |
| PR3/s28164 | 1 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.589 | 1.588 | 0.0109 | False | 0.084 |
| PR3/s28164 | 2 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.437 | 1.287 | 0.0133 | False | 0.412 |
| PR3/s28164 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.001 | 0.802 | 0.0086 | False | 0.520 |
| PR3/s28164 | 4 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.438 | 1.272 | 0.0116 | False | 0.366 |
| PR3/s28164 | 5 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.480 | 1.379 | 0.0119 | False | 0.305 |
| PR3/s28165 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0.995 | 0.787 | 0.0042 | False | 0.537 |
| PR3/s28165 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.374 | 1.178 | 0.0227 | False | 0.698 |
| PR3/s28165 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.365 | 1.165 | 0.0183 | False | 0.711 |
| PR3/s28165 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.487 | 1.380 | 0.0048 | False | 0.275 |
| PR3/s28166 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.291 | 1.214 | 0.0032 | False | 0.344 |
| PR3/s28166 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.017 | 0.765 | 0.0186 | False | 0.470 |
| PR3/s28166 | 3 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.421 | 1.253 | 0.0131 | False | 0.350 |
| PR3/s28166 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.482 | 1.375 | 0.0038 | False | 0.304 |
| PR3/s28166 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.440 | 1.351 | 0.0051 | False | 0.258 |
| PR3/s28166 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.488 | 1.385 | 0.0028 | False | 0.324 |
| PR3/s28167 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.010 | 0.789 | 0.0172 | False | 0.504 |
| PR3/s28167 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.483 | 1.378 | 0.0023 | False | 0.263 |
| PR3/s28167 | 3 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.717 | 1.716 | 0.0082 | False | 0.271 |
| PR3/s28167 | 4 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.430 | 1.260 | 0.0114 | False | 0.348 |
| PR3/s28167 | 5 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.485 | 1.374 | 0.0120 | False | 0.320 |
| PR3/s28168 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.007 | 0.782 | 0.0074 | False | 0.530 |
| PR3/s28168 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.387 | 1.215 | 0.0221 | False | 0.697 |
| PR3/s28168 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.459 | 1.352 | 0.0031 | False | 0.251 |
| PR3/s28168 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.451 | 1.359 | 0.0040 | False | 0.326 |
| PR3/s28168 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.465 | 1.362 | 0.0029 | False | 0.246 |
| PR3/s28168 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.416 | 1.323 | 0.0041 | False | 0.230 |
| PR3/s28168 | 7 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.481 | 1.383 | 0.0028 | False | 0.172 |
| PR3/s28169 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0.989 | 0.778 | 0.0054 | False | 0.486 |
| PR3/s28169 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.368 | 1.172 | 0.0105 | False | 0.704 |
| PR3/s28169 | 3 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.428 | 1.255 | 0.0083 | False | 0.372 |
| PR3/s28169 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.495 | 1.394 | 0.0053 | False | 0.321 |
| PR3/s28169 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.371 | 1.175 | 0.0351 | False | 0.694 |
| PR3/s28170 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.280 | 1.201 | 0.0064 | False | 0.260 |
| PR3/s28170 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.001 | 0.781 | 0.0091 | False | 0.514 |
| PR3/s28170 | 3 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.431 | 1.264 | 0.0171 | False | 0.343 |
| PR3/s28170 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.382 | 1.177 | 0.0292 | False | 0.698 |
| PR3/s28170 | 5 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.449 | 1.291 | 0.0191 | False | 0.363 |
| PR3/s28171 | 1 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.574 | 1.572 | 0.0145 | False | 0.137 |
| PR3/s28171 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.280 | 1.200 | 0.0061 | False | 0.328 |
| PR3/s28171 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.379 | 1.180 | 0.0311 | False | 0.714 |
| PR3/s28171 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.371 | 1.183 | 0.0196 | False | 0.716 |
| PR3/s28172 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.012 | 0.788 | 0.0092 | False | 0.531 |
| PR3/s28172 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.377 | 1.172 | 0.0284 | False | 0.715 |
| PR3/s28172 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.497 | 1.392 | 0.0070 | False | 0.198 |
| PR3/s28172 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.363 | 1.165 | 0.0157 | False | 0.685 |
- criteria.carry_report(): RCA required 0; trigger 0.1 mm; max |drift - D32 static| 0.000000 mm over 51 carries

## f. D31 RL ledger rerun

- output `experiments/D36_pilot_report/results/pr3_pilot_final_v8_d31_ledger.json` (13.9 s); runners [{"source": "PR3_pilot", "folder": "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run/results", "ledger_lines": 10, "skipped": [], "records": 10}]

| skill | sub | source | scope | n | k | rate | Wilson 95 % | R-3 flag |
|---|---|---|---|---|---|---|---|---|
| t0 | all | PR3_pilot | all recorded edges | 10 | 0 | 0.000 | [0.000, 0.278] | False |
| t0 | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 78 | 0 | 0.000 | [0.000, 0.047] | False |
| t0 | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 198 | 0 | 0.000 | [0.000, 0.019] | False |
| turn | all | PR3_pilot | all recorded edges | 60 | 0 | 0.000 | [0.000, 0.060] | False |
| turn | all | PR3_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 60 | 0 | 0.000 | [0.000, 0.060] | False |
| turn | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 111 | 0 | 0.000 | [0.000, 0.033] | False |
| turn | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 471 | 0 | 0.000 | [0.000, 0.008] | False |
| handoff | A->B | PR3_pilot | all recorded edges | 82 | 0 | 0.000 | [0.000, 0.045] | False |
| handoff | A->B | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 224 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | A->B | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 224 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | B->A | PR3_pilot | all recorded edges | 82 | 0 | 0.000 | [0.000, 0.045] | False |
| handoff | B->A | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 224 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | B->A | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 224 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | all | PR3_pilot | all recorded edges | 164 | 0 | 0.000 | [0.000, 0.023] | False |
| handoff | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 448 | 0 | 0.000 | [0.000, 0.009] | False |
| handoff | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 448 | 0 | 0.000 | [0.000, 0.009] | False |
| reorient | all | PR3_pilot | all recorded edges | 51 | 0 | 0.000 | [0.000, 0.070] | False |
| reorient | all | PR3_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 51 | 0 | 0.000 | [0.000, 0.070] | False |
| reorient | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 74 | 0 | 0.000 | [0.000, 0.049] | False |
| reorient | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 74 | 0 | 0.000 | [0.000, 0.049] | False |
| carry | all | PR3_pilot | all recorded edges | 51 | 0 | 0.000 | [0.000, 0.070] | False |
| carry | all | PR3_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 51 | 0 | 0.000 | [0.000, 0.070] | False |
| carry | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 74 | 0 | 0.000 | [0.000, 0.049] | False |
| carry | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 74 | 0 | 0.000 | [0.000, 0.049] | False |
| hold | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR3_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 20 | 0 | 0.000 | [0.000, 0.161] | False |
- sequence rows: [{'skill': 'sequence', 'source': 'PR3_pilot', 'n': 10, 'k': 0, 'rate': 0.0, 'wilson95': [0.0, 0.2775327998628892], 'failures': []}]

## g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle

- summary: `{"n_records": 10, "n_safe_stop": 0, "n_fault_records": 0, "n_harness_exception": 0, "n_void": 0, "turns": 60, "turns_state_match": 60}`

| trial | fault | safe_stop | failure_reason | void | exception | ops | turns state match | final = full seq / executed | state_matches_expected |
|---|---|---|---|---|---|---|---|---|---|
| PR3/s28163 | None | None | None | False | False | 28/28 | 6/6 | True / True | True |
| PR3/s28164 | None | None | None | False | False | 25/25 | 6/6 | True / True | True |
| PR3/s28165 | None | None | None | False | False | 30/30 | 6/6 | True / True | True |
| PR3/s28166 | None | None | None | False | False | 28/28 | 6/6 | True / True | True |
| PR3/s28167 | None | None | None | False | False | 25/25 | 6/6 | True / True | True |
| PR3/s28168 | None | None | None | False | False | 33/33 | 6/6 | True / True | True |
| PR3/s28169 | None | None | None | False | False | 29/29 | 6/6 | True / True | True |
| PR3/s28170 | None | None | None | False | False | 25/25 | 6/6 | True / True | True |
| PR3/s28171 | None | None | None | False | False | 26/26 | 6/6 | True / True | True |
| PR3/s28172 | None | None | None | False | False | 26/26 | 6/6 | True / True | True |

## h. Round-2 tour summaries (PR3; UNSCORED; not D10)

- pilot (from the run's manifest): label PR3, 10 trials, seeds [28163, 28164, 28165, 28166, 28167, 28168, 28169, 28170, 28171, 28172], holds ['c1', 'c1', 'c1', 'c1', 'c1', 'c1', 'c1', 'c1', 'c1', 'c1'], mode smoke, run code 49cac47f43b0bf17423104613ed25dc45f607c4a+smoke, min_free_mem_gb 2.0
- counting: no counting rule recorded for label 'PR3': all records are reported
- all: 10 tours, passed 10 (criteria), complete 10, SAFE_STOP 0 {}; tour failure exact 95 % CP [0.000, 0.308]; handoffs 164 / 164; per-op failures (k/n [CP95]): b_receive 0/82 [0.000, 0.044], a_receive 0/82 [0.000, 0.044], turn 0/60 [0.000, 0.060], carry 0/51 [0.000, 0.070], handoff 0/164 [0.000, 0.022], all 0/275 [0.000, 0.013]; E_z executed 33 of 33 planned; C2c {'releases': 82, 'decided': 82, 'recheck': 4, 'drop': 0, 'failsafe': 0, 'latency_s_max': 0.29999999999290594, 'e_z_recheck': 3, 'other_recheck': 1, 'watch': 0, 'records_with_window_log': 10}; carry {'records_with_carry_logs': 10, 'carries_executed': 51, 'start_guard_shifts': 0, 'start_guard_stops': 0, 'carry_rule_fires': 0, 'a_empty_stops': 0, 'slowed_segments': 0}; missed detections 0; peak RSS max 751 MB, tours over the 2.0 GB rule none

| tour | seed | hold | ops | handoffs | stop (op kind) | pass | C2c releases / re-check / max latency s | E_z exec / planned | carry shifts / fires / A empty | missed det. | peak RSS MB (rule a GB) | wall s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PR3/s28163 | 28163 | c1 | 28/28 | 16/16 | - | True | 8 / 0 / 0.15 | 3 / 3 | 0 / 0 / False | 0 | 683 (2.0) | 7774 |
| PR3/s28164 | 28164 | c1 | 25/25 | 14/14 | - | True | 7 / 0 / 0.15 | 5 / 5 | 0 / 0 / False | 0 | 655 (2.0) | 6905 |
| PR3/s28165 | 28165 | c1 | 30/30 | 20/20 | - | True | 10 / 0 / 0.15 | 3 / 3 | 0 / 0 / False | 0 | 751 (2.0) | 12832 |
| PR3/s28166 | 28166 | c1 | 28/28 | 16/16 | - | True | 8 / 2 / 0.30 | 2 / 2 | 0 / 0 / False | 0 | 676 (2.0) | 9830 |
| PR3/s28167 | 28167 | c1 | 25/25 | 14/14 | - | True | 7 / 0 / 0.15 | 4 / 4 | 0 / 0 / False | 0 | 686 (2.0) | 7561 |
| PR3/s28168 | 28168 | c1 | 33/33 | 20/20 | - | True | 10 / 0 / 0.15 | 2 / 2 | 0 / 0 / False | 0 | 705 (2.0) | 10518 |
| PR3/s28169 | 28169 | c1 | 29/29 | 18/18 | - | True | 9 / 1 / 0.30 | 4 / 4 | 0 / 0 / False | 0 | 698 (2.0) | 8112 |
| PR3/s28170 | 28170 | c1 | 25/25 | 14/14 | - | True | 7 / 0 / 0.15 | 4 / 4 | 0 / 0 / False | 0 | 671 (2.0) | 6178 |
| PR3/s28171 | 28171 | c1 | 26/26 | 16/16 | - | True | 8 / 0 / 0.15 | 3 / 3 | 0 / 0 / False | 0 | 685 (2.0) | 7168 |
| PR3/s28172 | 28172 | c1 | 26/26 | 16/16 | - | True | 8 / 1 / 0.30 | 3 / 3 | 0 / 0 / False | 0 | 689 (2.0) | 7386 |
- C2c re-check PR3/s28166 k5 (E_z): ok after 2 windows, 0.30 s from separation to decision
- C2c re-check PR3/s28166 k13 (other): ok after 2 windows, 0.30 s from separation to decision
- C2c re-check PR3/s28169 k17 (E_z): ok after 2 windows, 0.30 s from separation to decision
- C2c re-check PR3/s28172 k15 (E_z): ok after 2 windows, 0.30 s from separation to decision

- kill-and-resume check (P-196 (kill-and-resume repeated)): **FAIL**
  - PASS: start 1 stopped by --stop-after 1 (exit 3) (start1 exit 3)
  - PASS: start 1 wrote exactly one record (records with start_k 1: ['PR3/s28163'])
  - PASS: no RECORD line in start 1 (os._exit inside write_trial_files; D36 finding 2) (RECORD lines: [])
  - PASS: start 2 reconciled the interrupted record (reconciled [['PR3', 's28163']])
  - PASS: interrupted record not re-run on resume (re_run_on_resume False, RECORD lines [], record start_k 1)
  - PASS: ledger SHA equals the reconciled SHA ({'start': 2, 'reconciled': True})
  - PASS: orphan (temporary hard link) SHA equals the record (orphans [('_interrupted/k2__PR3__.s28163.json.tmp', True)])
  - PASS: resume todo line 'N-1 of N trials to run' (9 of 10)
  - FAIL: one scripted resume only (no start k >= 3) (starts [1, 2, 3])
  - FAIL: start 2 ended with exit 0 (start2 exit 3)

Side by side with D10 (D10 from `experiments/E9_scored_g4/pilot_d10/run/results`; D10 smoke verdict as recorded: NOT PASSED):

| item | D10 | PR3 |
|---|---|---|
| tours (records) | 6 | 10 |
| tours passed (criteria; D10 as recorded) | 2 | 10 |
| tours completing every planned op | 2 | 10 |
| SAFE_STOP tours | 4 | 0 |
| handoffs completed / planned | 60 / 86 | 164 / 164 |
| per-op failure b_receive (k/n, exact 95 % CP) | 4/34 [0.033, 0.275] | 0/82 [0.000, 0.044] |
| per-op failure a_receive (k/n, exact 95 % CP) | 0/30 [0.000, 0.116] | 0/82 [0.000, 0.044] |
| per-op failure handoff (k/n, exact 95 % CP) | 4/64 [0.017, 0.152] | 0/164 [0.000, 0.022] |
| per-op failure turn (k/n, exact 95 % CP) | 0/24 [0.000, 0.142] | 0/60 [0.000, 0.060] |
| per-op failure carry (k/n, exact 95 % CP) | 0/22 [0.000, 0.154] | 0/51 [0.000, 0.070] |
| per-op failure all (k/n, exact 95 % CP) | 4/110 [0.010, 0.090] | 0/275 [0.000, 0.013] |
| E_z releases executed / planned | 8 / 11 | 33 / 33 |
| stop reasons | {'A7d: drop suspected': 3, 'A2/I1 failed': 1} | {} |
| peak RSS max MB | 1138.05 | 750.96 |
| wall total h | 8.95 | 23.41 |
- per-op failure = the op a tour stopped at (SAFE_STOP op index), divided by the ops attempted (completed + the stopping op); a report definition (INFERENCE), not a pre-registered metric. D10's carry loss (s28149 carry 3) stopped at the next handoff ('A2/I1 failed', no carry rule then), so it is attributed to that b_receive. Ops within a tour are correlated, so the bounds are optimistic.
- suggested text for the candidate's hand-filled `FILL: c2c_d42_fires` (§8): over 10 records: A7d releases 82 (82 decided; E_z 33); re-checked (windows > 1) 4: PR3/s28166 k5 (E_z) ok after 2 windows, 0.30 s; PR3/s28166 k13 (other) ok after 2 windows, 0.30 s; PR3/s28169 k17 (E_z) ok after 2 windows, 0.30 s; PR3/s28172 k15 (E_z) ok after 2 windows, 0.30 s; drops 0 (fail-safe 0); max time from separation to decision 0.30 s; P2 start-guard shifts 0, stops 0; P4 carry-rule fires 0; "A empty" stops 0; carry audits in missed_detections 0

Section runtimes (s): a_verdict_criteria 24.79, b_kill_resume 5.34, c_resources 0.23, d_stand_contact 1.89, e_carry_slip 128.13, f_d31_ledger 13.98, g_labels_turns_oracle 0.01, h_round2 0.79
