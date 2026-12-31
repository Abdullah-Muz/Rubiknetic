# D36 pilot report (runner; UNSCORED)

**Run state: COMPLETE** (10 of 10 records, all ledgered; PILOT_DONE present)

**Pilot closure (P-188 O-2): CLOSED** (run state COMPLETE (every trial has a record and a ledger line); closing condition: run state COMPLETE; PILOT_DONE alone is not)

- source: `experiments/E9_scored_g4/pilot_r4/run/results`; logs: `experiments/E9_scored_g4/pilot_r4/logs`; trials: `experiments/E9_scored_g4/pilot_r4/trials.json`
- generated 2026-12-29T09:05:57+00:00; runtime 125.49 s; peak RSS 163 MB
- trials 10, records 10, ledgered 10; without record: none
- run code commit (manifest): 15f7ade005b271921b171b90ddaba53b8ac4451c+smoke
- pilot (from the manifest): label **PR4**, 10 trials, seeds [28173, 28174, 28175, 28176, 28177, 28178, 28179, 28180, 28181, 28182]; fixed D10 wording is replaced by this label (section h holds the round-2 summaries)

Labels follow the recorded decisions (docs/DECISION_LOG.md): d8_handoff_pose = JUDGED (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191); carry_rca_trigger = pre-registered RCA trigger (P-187 N-R3-2 A); rank8_carry = excluded; pilot contacts are disclosure only (P-188 G-1 c); pilot_closure = closed only at run state COMPLETE (P-188 O-2); min_free_mem_gb = scored value = c_resources.memory_rule_candidates_gb.a (P-186 (2); P-188 MEM a); min_free_disk_gb = scored value 5.0 GB (P-189)

## a. Verdict and per-trial criteria (verdict.py / criteria.py)

- verdict.verdict(): **PASS** (UNSCORED smoke verdict, run code 15f7ade005b2; final False; smoke run: not a G4 verdict (unscored)); integrity: holds; starts 2
- per-turn maxima (clean records): `{"n_turns": 60, "turn_error_deg": 0.4333570505643074, "nontarget_drift_deg": 0.9743366814389524, "pen_cubie_mm": 0.15765228052020053, "pen_pad_mm": 2.009108767820182, "core_slip_mm": 0.2511910853914527, "core_rot_deg": 1.7764077509150789, "rollback_rot_deg": 0.11343945204625974, "ft_tau_z_max_Nm": 0.6011519896196551, "max_tool_torque_on_layer_Nm": 0.6097475551010042, "grasp_err_mm": 1.6132368079154058, "armB_track_err_mm": 2.843506599329083, "j7_lag_max_deg": 0.07135575605101187}`
- throughput: `{"n": 10, "rtf_median": 0.07801768327945187}`
- verdict.verdict() (integrity run twice, then criteria.aggregate); nothing kept under verdict_runs/ (run_and_keep not called). Smoke mode: never a G4 verdict. UNSCORED smoke verdict of a run made at 15f7ade005b271921b171b90ddaba53b8ac4451c+smoke (pilot PR4; judged here by the loaded verdict and criteria code; the pilot records are re-judged at the freeze commit, P-187 N-R3-6 a).
- TBD in criteria.py: 0 (JUDGE_HANDOFF_POSE = True in the loaded criteria code)
- D8 per-handoff pose: **JUDGED** (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191): per-handoff pose change <= 1 mm / 2 deg, judged in clean tours on every completed handoff; in TF1 on the non-faulted handoffs and on the faulted handoff after its successful retry (N-R3-1 b); in TF2-TF5 on the completed handoffs before the fault op (D-2 a, P-191). The loaded criteria.py judges D8 (JUDGE_HANDOFF_POSE = True): the verdict below includes it; d8_judged_summary is the same reading.

| trial | present | ledgered | kind | pass (verdict code) | failures | failure ids | D8 max mm / deg | D8 statuses | D8 judged gate |
|---|---|---|---|---|---|---|---|---|---|
| PR4/s28173 | True | True | clean | True | 0 | {} | 0.080 / 0.400 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR4/s28174 | True | True | clean | True | 0 | {} | 0.136 / 0.662 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR4/s28175 | True | True | clean | True | 0 | {} | 0.081 / 0.731 | {'PASS': 18, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR4/s28176 | True | True | clean | True | 0 | {} | 0.094 / 0.544 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR4/s28177 | True | True | clean | True | 0 | {} | 0.069 / 0.302 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR4/s28178 | True | True | clean | True | 0 | {} | 0.239 / 0.401 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR4/s28179 | True | True | clean | True | 0 | {} | 0.066 / 0.694 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR4/s28180 | True | True | clean | True | 0 | {} | 0.092 / 0.422 | {'PASS': 18, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR4/s28181 | True | True | clean | True | 0 | {} | 0.141 / 0.540 | {'PASS': 18, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |
| PR4/s28182 | True | True | clean | True | 0 | {} | 0.100 / 0.472 | {'PASS': 16, 'FAIL': 0, 'NOT_CHECKABLE': 0} | PASS |

- **D8 gate (JUDGED, P-186 (4)): PASS** over 166 judged handoffs in 10 records (not completed, not judged: 0); max 0.239 mm / 0.731 deg (limits {'translation_mm': 1.0, 'rotation_deg': 2.0}); statuses {'PASS': 166, 'FAIL': 0, 'NOT_CHECKABLE': 0}
- D8 consequence: NOT_CHECKABLE means a mechanical fix and a pilot rerun; FAIL goes back to the user (P-186 (4), stated for D10; INFERENCE for the pilot of record, candidate §9.2)

## b. Kill and resume

- starts: 2; orphans moved 1; workers stopped 0; _interrupted/: ['k2__PR4__.s28173.json.tmp']

| k | time | head | present | orphans | reconciled | stopped workers | free GB | frozen paths at start (P-188 D-4 a) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-28T09:07:44+00:00 | 15f7ade005 | 0 | 0 | [] | 0 | 12.59 | clean |
| 2 | 2026-12-28T11:09:43+00:00 | 15f7ade005 | 1 | 1 | [['PR4', 's28173']] | 0 | 11.35 | clean |
- integrity.starts_tree_notes (report only, P-188 D-4 a): none (every logged start clean)
- interrupted trial **PR4/s28173**: record written at start 1, ledger line reconciled at start 2 ({'start': 2, 'reconciled': True}); SHA equal True; in resume's present list True; re-run on resume **False** (RECORD log lines: []); resume line {'k': 2, 'commit': '15f7ade005b271921b171b90ddaba53b8ac4451c+smoke', 'todo': 9, 'of': 10, 'orphans_moved': 1, 'reconciled': 1, 'workers_stopped': 0}; orphans [('_interrupted/k2__PR4__.s28173.json.tmp', True)]
- records without a ledger line now: none
- run.py ledger_problems: `[]`
- run.py ledger_hash_problems: `[]`
- run.py foreign_files: `[]`
- run.py orphan_arrays: `[]`
- run.py plan_resume_if_resumed_now: `{"orphans": [], "reconciled": [], "problems": []}`
- frozen paths: runner resume check passed at starts [2]; refusals in logs none; git diff manifest commit -> start heads / HEAD now: {'15f7ade005': []}; integrity.code_problems now: []
- log start1.log: start lines [{'k': 1, 'commit': '15f7ade005b271921b171b90ddaba53b8ac4451c+smoke', 'todo': 10, 'of': 10, 'orphans_moved': 0, 'reconciled': 0, 'workers_stopped': 0}]; RECORD 0; exit 3; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete []
- log start2.log: start lines [{'k': 2, 'commit': '15f7ade005b271921b171b90ddaba53b8ac4451c+smoke', 'todo': 9, 'of': 10, 'orphans_moved': 1, 'reconciled': 1, 'workers_stopped': 0}]; RECORD 9; exit 0; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete ['complete: 9 records written this start in 63596 s']
- PILOT_DONE: True (2026-12-29T08:50:06+00:00); PILOT_DONE alone does not close the pilot (P-188 O-2): see the run state at the top

## c. Resources

| trial | peak RSS MB | wall s | sim s | RTF | wall model s | free GB at start | load start | start k | mem wait s |
|---|---|---|---|---|---|---|---|---|---|
| PR4/s28173 | 693 | 7496 | 554.9 | 0.0740 | 9945 | 12.58 | 4.36 | 1 | none |
| PR4/s28174 | 679 | 6569 | 505.6 | 0.0770 | 11070 | 11.31 | 3.34 | 2 | none |
| PR4/s28175 | 702 | 7037 | 582.0 | 0.0827 | 11820 | 11.51 | 2.68 | 2 | none |
| PR4/s28176 | 681 | 6461 | 540.9 | 0.0837 | 10320 | 11.50 | 2.56 | 2 | none |
| PR4/s28177 | 693 | 7085 | 555.2 | 0.0784 | 10695 | 13.66 | 1.00 | 2 | none |
| PR4/s28178 | 695 | 7575 | 541.4 | 0.0715 | 10320 | 8.85 | 5.83 | 2 | none |
| PR4/s28179 | 689 | 6611 | 510.8 | 0.0773 | 10695 | 9.39 | 4.24 | 2 | none |
| PR4/s28180 | 709 | 7671 | 593.7 | 0.0774 | 11070 | 9.38 | 4.77 | 2 | none |
| PR4/s28181 | 708 | 7416 | 579.2 | 0.0781 | 11820 | 12.11 | 5.20 | 2 | none |
| PR4/s28182 | 693 | 7130 | 556.3 | 0.0780 | 10320 | 13.66 | 1.00 | 2 | none |

- max peak RSS 709 MB (P = 0.692 GB); total wall 19.74 h; this run's min_free_mem_gb 2.0 (provisional), min_free_disk_gb 5.0
- **scored min_free_mem_gb (P-186 (2), P-188 MEM a): 2.0 GB** = `c_resources.memory_rule_candidates_gb.a`, max(2.0, 1.5 P) rounded up to 0.5 GB; run state COMPLETE: the value the recorded rule gives (recorded in the decision log after the pilot, P-188 MEM a)
- superseded candidates (brief tier-1 #2): b) 1.5 P = 1.04 GB; c) 4.0 GB
- scored min_free_disk_gb (P-189): 5.0 GB (reference)

- memory waits (runner g4-lowmem-wait; sources: mem_wait field in 10 of 10 records, 0 MEMWAIT poll lines, 0 deferred lines): records: 0 tours waited, total 0 s, max - s; logs: 0 waits (recovered 0, interrupted 0, no outcome yet 0), total 0 s, lowest free - GB; deferred submissions 0; low-memory INTERRUPTED lines 0

## d. Stand contact per carry

- **rank-8 carry A COAX-p97:n-x:y+y COAX-p97:n+y:y+z (DISCLOSURE ONLY, not a decision input: excluded from G4 by P-188 G-1 c, a 10 mm carry-only stand gate decided before any D10 record)**: executed 0, with robot_stand contact 0; D33 static {'robot_stand_A_no_hull_min_mm': 0.8653901710362899, 'robot_stand_A_hull_min_mm': -4.4477589559972355, 'cube_stand_min_mm': 11.116671331848488, 'distinct_paths': 11}; D33 prior sim {'n': 11, 'n_robot_stand_contact': 0}; planned uses (D33) {}

| trial | k | op | edge | executed | robot_stand | any contact | D33 static arm-stand (no hull) mm |
|---|---|---|---|---|---|---|---|
| PR4/s28173 | 1 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28173 | 2 | 14 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28173 | 3 | 21 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28174 | 1 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28174 | 2 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28174 | 3 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28174 | 4 | 14 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28174 | 5 | 18 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28174 | 6 | 24 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28175 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28175 | 2 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28175 | 3 | 15 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28175 | 4 | 19 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28175 | 5 | 23 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28175 | 6 | 26 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28176 | 1 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28176 | 2 | 11 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28176 | 3 | 18 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28176 | 4 | 24 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28177 | 1 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28177 | 2 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28177 | 3 | 12 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28177 | 4 | 16 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28177 | 5 | 23 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28178 | 1 | 0 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR4/s28178 | 2 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28178 | 3 | 13 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28178 | 4 | 19 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28179 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28179 | 2 | 8 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28179 | 3 | 12 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28179 | 4 | 16 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR4/s28179 | 5 | 25 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28180 | 1 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28180 | 2 | 8 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28180 | 3 | 15 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28180 | 4 | 19 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR4/s28181 | 1 | 0 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR4/s28181 | 2 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28181 | 3 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28181 | 4 | 11 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 0 | 0 | 53.4 |
| PR4/s28181 | 5 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28181 | 6 | 21 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |
| PR4/s28182 | 1 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28182 | 2 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28182 | 3 | 13 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| PR4/s28182 | 4 | 17 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |

- by edge: `{"A COAX-p97:n-y:y+z COAX-p97:n+z:y-y": {"n_executed": 15, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-y:y+z COAX-p97:n-x:y+y": {"n_executed": 27, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-x:y+y COAX-p97:n+z:y-y": {"n_executed": 5, "n_robot_stand_contact": 0, "n_any_contact": 0}}`
- stand contact outside carry phases: none

## e. Carry slip (D32 carry_slip.analyse_record)

- post-carry static drift: pre-registered RCA trigger > 0.1 mm (P-187 N-R3-2 A; reported per carry; a trip requires a trace RCA reported with the result before any G4 claim; the verdict is unchanged): **RCA required for 0 of 47 carries**
- summary: `{"n_carries": 47, "d31_max_mm": 1.8467435112187123, "end_max_mm": 1.8460858384523124, "static_after_carry_max_mm": 0.04749927954475923, "n_static_over_trigger": 0, "n_rca_required": 0, "rca_required_carries": [], "n_static_not_computed": 0, "segment_max_mm": 3.1189166325834066}`
- D32 reference: `{"source": "experiments/D32_carry_slip/results/carry_slip_2026-12-10.json", "limit_inputs": {"rate_allowed_max_d31_mm": 1.8262311540569987, "rate_all_max_d31_mm": 1.8262311540569987, "all_complete_prefault_max_d31_mm": 1.8486565931958647, "all_complete_prefault_n": 68, "rate_allowed_max_segment_mm": 2.707071083384114, "per_axis_max_abs_end_mm": {"x": 1.3496773072036021, "y": 0.18817926198435278, "`

| trial | carry | edge | complete | D31 metric mm | end mm | static after carry mm | RCA required (> 0.10 mm) | P-185 rot deg |
|---|---|---|---|---|---|---|---|---|
| PR4/s28173 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.016 | 0.794 | 0.0031 | False | 0.524 |
| PR4/s28173 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.357 | 1.172 | 0.0475 | False | 0.683 |
| PR4/s28173 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.484 | 1.380 | 0.0058 | False | 0.267 |
| PR4/s28174 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.295 | 1.216 | 0.0047 | False | 0.301 |
| PR4/s28174 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.309 | 1.235 | 0.0061 | False | 0.300 |
| PR4/s28174 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.299 | 1.222 | 0.0037 | False | 0.314 |
| PR4/s28174 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.312 | 1.239 | 0.0052 | False | 0.323 |
| PR4/s28174 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.008 | 0.772 | 0.0079 | False | 0.511 |
| PR4/s28174 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.383 | 1.198 | 0.0201 | False | 0.728 |
| PR4/s28175 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.013 | 0.791 | 0.0059 | False | 0.553 |
| PR4/s28175 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.374 | 1.162 | 0.0271 | False | 0.716 |
| PR4/s28175 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.480 | 1.375 | 0.0044 | False | 0.325 |
| PR4/s28175 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.448 | 1.355 | 0.0026 | False | 0.335 |
| PR4/s28175 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.504 | 1.399 | 0.0040 | False | 0.303 |
| PR4/s28175 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.454 | 1.363 | 0.0045 | False | 0.230 |
| PR4/s28176 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.282 | 1.203 | 0.0063 | False | 0.325 |
| PR4/s28176 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.471 | 1.366 | 0.0038 | False | 0.300 |
| PR4/s28176 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.365 | 1.154 | 0.0201 | False | 0.696 |
| PR4/s28176 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.479 | 1.373 | 0.0030 | False | 0.216 |
| PR4/s28177 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.260 | 1.181 | 0.0040 | False | 0.298 |
| PR4/s28177 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.289 | 1.214 | 0.0025 | False | 0.308 |
| PR4/s28177 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.318 | 1.246 | 0.0041 | False | 0.309 |
| PR4/s28177 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.288 | 1.211 | 0.0037 | False | 0.278 |
| PR4/s28177 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.371 | 1.161 | 0.0196 | False | 0.673 |
| PR4/s28178 | 1 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.582 | 1.581 | 0.0171 | False | 0.134 |
| PR4/s28178 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.279 | 1.202 | 0.0062 | False | 0.239 |
| PR4/s28178 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.295 | 1.221 | 0.0056 | False | 0.343 |
| PR4/s28178 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.355 | 1.151 | 0.0173 | False | 0.680 |
| PR4/s28179 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.004 | 0.776 | 0.0033 | False | 0.518 |
| PR4/s28179 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.494 | 1.389 | 0.0052 | False | 0.289 |
| PR4/s28179 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.362 | 1.148 | 0.0417 | False | 0.697 |
| PR4/s28179 | 4 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.427 | 1.259 | 0.0168 | False | 0.376 |
| PR4/s28179 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.478 | 1.373 | 0.0023 | False | 0.274 |
| PR4/s28180 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.004 | 0.780 | 0.0065 | False | 0.535 |
| PR4/s28180 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.482 | 1.377 | 0.0041 | False | 0.279 |
| PR4/s28180 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.369 | 1.173 | 0.0217 | False | 0.701 |
| PR4/s28180 | 4 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.434 | 1.272 | 0.0099 | False | 0.356 |
| PR4/s28181 | 1 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.576 | 1.573 | 0.0161 | False | 0.106 |
| PR4/s28181 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.296 | 1.218 | 0.0065 | False | 0.289 |
| PR4/s28181 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.321 | 1.249 | 0.0059 | False | 0.243 |
| PR4/s28181 | 4 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | True | 1.847 | 1.846 | 0.0140 | False | 0.220 |
| PR4/s28181 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.495 | 1.390 | 0.0062 | False | 0.244 |
| PR4/s28181 | 6 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.354 | 1.141 | 0.0346 | False | 0.738 |
| PR4/s28182 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.269 | 1.193 | 0.0056 | False | 0.331 |
| PR4/s28182 | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.293 | 1.217 | 0.0079 | False | 0.299 |
| PR4/s28182 | 3 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.309 | 1.234 | 0.0038 | False | 0.336 |
| PR4/s28182 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.019 | 0.801 | 0.0119 | False | 0.494 |
- criteria.carry_report(): RCA required 0; trigger 0.1 mm; max |drift - D32 static| 0.000000 mm over 47 carries

## f. D31 RL ledger rerun

- output `experiments/D36_pilot_report/results/pr4_pilot_final_d31_ledger.json` (11.6 s); runners [{"source": "PR4_pilot", "folder": "/mnt/c/dev/Rubiknetic_pr4_run/experiments/E9_scored_g4/pilot_r4/run/results", "ledger_lines": 10, "skipped": [], "records": 10}]

| skill | sub | source | scope | n | k | rate | Wilson 95 % | R-3 flag |
|---|---|---|---|---|---|---|---|---|
| t0 | all | PR4_pilot | all recorded edges | 10 | 0 | 0.000 | [0.000, 0.278] | False |
| t0 | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 78 | 0 | 0.000 | [0.000, 0.047] | False |
| t0 | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 198 | 0 | 0.000 | [0.000, 0.019] | False |
| turn | all | PR4_pilot | all recorded edges | 60 | 0 | 0.000 | [0.000, 0.060] | False |
| turn | all | PR4_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 60 | 0 | 0.000 | [0.000, 0.060] | False |
| turn | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 111 | 0 | 0.000 | [0.000, 0.033] | False |
| turn | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 471 | 0 | 0.000 | [0.000, 0.008] | False |
| handoff | A->B | PR4_pilot | all recorded edges | 83 | 0 | 0.000 | [0.000, 0.044] | False |
| handoff | A->B | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 225 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | A->B | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 225 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | B->A | PR4_pilot | all recorded edges | 83 | 0 | 0.000 | [0.000, 0.044] | False |
| handoff | B->A | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 225 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | B->A | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 225 | 0 | 0.000 | [0.000, 0.017] | False |
| handoff | all | PR4_pilot | all recorded edges | 166 | 0 | 0.000 | [0.000, 0.023] | False |
| handoff | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 450 | 0 | 0.000 | [0.000, 0.008] | False |
| handoff | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 450 | 0 | 0.000 | [0.000, 0.008] | False |
| reorient | all | PR4_pilot | all recorded edges | 47 | 0 | 0.000 | [0.000, 0.076] | False |
| reorient | all | PR4_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 47 | 0 | 0.000 | [0.000, 0.076] | False |
| reorient | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 70 | 0 | 0.000 | [0.000, 0.052] | False |
| reorient | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 70 | 0 | 0.000 | [0.000, 0.052] | False |
| carry | all | PR4_pilot | all recorded edges | 47 | 0 | 0.000 | [0.000, 0.076] | False |
| carry | all | PR4_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 47 | 0 | 0.000 | [0.000, 0.076] | False |
| carry | all | POOLED_UNSCORED(D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: unscored pilots and development; not a pre-registered estimate | 70 | 0 | 0.000 | [0.000, 0.052] | False |
| carry | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 70 | 0 | 0.000 | [0.000, 0.052] | False |
| hold | all | POOLED_ALL(G2_scored+D26_pilot+D26_dev+D28_dev+PR4_pilot) | POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate | 20 | 0 | 0.000 | [0.000, 0.161] | False |
- sequence rows: [{'skill': 'sequence', 'source': 'PR4_pilot', 'n': 10, 'k': 0, 'rate': 0.0, 'wilson95': [0.0, 0.2775327998628892], 'failures': []}]

## g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle

- summary: `{"n_records": 10, "n_safe_stop": 0, "n_fault_records": 0, "n_harness_exception": 0, "n_void": 0, "turns": 60, "turns_state_match": 60}`

| trial | fault | safe_stop | failure_reason | void | exception | ops | turns state match | final = full seq / executed | state_matches_expected |
|---|---|---|---|---|---|---|---|---|---|
| PR4/s28173 | None | None | None | False | False | 25/25 | 6/6 | True / True | True |
| PR4/s28174 | None | None | None | False | False | 28/28 | 6/6 | True / True | True |
| PR4/s28175 | None | None | None | False | False | 30/30 | 6/6 | True / True | True |
| PR4/s28176 | None | None | None | False | False | 26/26 | 6/6 | True / True | True |
| PR4/s28177 | None | None | None | False | False | 27/27 | 6/6 | True / True | True |
| PR4/s28178 | None | None | None | False | False | 26/26 | 6/6 | True / True | True |
| PR4/s28179 | None | None | None | False | False | 27/27 | 6/6 | True / True | True |
| PR4/s28180 | None | None | None | False | False | 28/28 | 6/6 | True / True | True |
| PR4/s28181 | None | None | None | False | False | 30/30 | 6/6 | True / True | True |
| PR4/s28182 | None | None | None | False | False | 26/26 | 6/6 | True / True | True |

## h. Round-2 tour summaries (PR4; UNSCORED; not D10)

- pilot (from the run's manifest): label PR4, 10 trials, seeds [28173, 28174, 28175, 28176, 28177, 28178, 28179, 28180, 28181, 28182], holds ['c1', 'c1', 'c1', 'c1', 'c1', 'c1', 'c1', 'c1', 'c1', 'c1'], mode smoke, run code 15f7ade005b271921b171b90ddaba53b8ac4451c+smoke, min_free_mem_gb 2.0
- counting: no counting rule recorded for label 'PR4': all records are reported
- all: 10 tours, passed 10 (criteria), complete 10, SAFE_STOP 0 {}; tour failure exact 95 % CP [0.000, 0.308]; handoffs 166 / 166; per-op failures (k/n [CP95]): b_receive 0/83 [0.000, 0.043], a_receive 0/83 [0.000, 0.043], turn 0/60 [0.000, 0.060], carry 0/47 [0.000, 0.075], handoff 0/166 [0.000, 0.022], all 0/273 [0.000, 0.013]; E_z executed 20 of 20 planned; C2c {'releases': 83, 'decided': 83, 'recheck': 2, 'drop': 0, 'failsafe': 0, 'latency_s_max': 0.29999999999290594, 'fingers_waited': 0, 'false_alarms_prevented': 0, 'e_z_recheck': 2, 'other_recheck': 0, 'watch': 0, 'records_with_window_log': 10}; carry {'records_with_carry_logs': 10, 'carries_executed': 47, 'start_guard_shifts': 0, 'start_guard_stops': 0, 'carry_rule_fires': 0, 'a_empty_stops': 0, 'slowed_segments': 0}; missed detections 0; peak RSS max 709 MB, tours over the 2.0 GB rule none

| tour | seed | hold | ops | handoffs | stop (op kind) | pass | C2c releases / re-check / max latency s | E_z exec / planned | carry shifts / fires / A empty | missed det. | peak RSS MB (rule a GB) | wall s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PR4/s28173 | 28173 | c1 | 25/25 | 16/16 | - | True | 8 / 0 / 0.15 | 2 / 2 | 0 / 0 / False | 0 | 693 (2.0) | 7496 |
| PR4/s28174 | 28174 | c1 | 28/28 | 16/16 | - | True | 8 / 0 / 0.15 | 2 / 2 | 0 / 0 / False | 0 | 679 (2.0) | 6569 |
| PR4/s28175 | 28175 | c1 | 30/30 | 18/18 | - | True | 9 / 0 / 0.15 | 2 / 2 | 0 / 0 / False | 0 | 702 (2.0) | 7037 |
| PR4/s28176 | 28176 | c1 | 26/26 | 16/16 | - | True | 8 / 1 / 0.30 | 1 / 1 | 0 / 0 / False | 0 | 681 (2.0) | 6461 |
| PR4/s28177 | 28177 | c1 | 27/27 | 16/16 | - | True | 8 / 0 / 0.15 | 1 / 1 | 0 / 0 / False | 0 | 693 (2.0) | 7085 |
| PR4/s28178 | 28178 | c1 | 26/26 | 16/16 | - | True | 8 / 0 / 0.15 | 2 / 2 | 0 / 0 / False | 0 | 695 (2.0) | 7575 |
| PR4/s28179 | 28179 | c1 | 27/27 | 16/16 | - | True | 8 / 1 / 0.30 | 3 / 3 | 0 / 0 / False | 0 | 689 (2.0) | 6611 |
| PR4/s28180 | 28180 | c1 | 28/28 | 18/18 | - | True | 9 / 0 / 0.15 | 3 / 3 | 0 / 0 / False | 0 | 709 (2.0) | 7671 |
| PR4/s28181 | 28181 | c1 | 30/30 | 18/18 | - | True | 9 / 0 / 0.15 | 3 / 3 | 0 / 0 / False | 0 | 708 (2.0) | 7416 |
| PR4/s28182 | 28182 | c1 | 26/26 | 16/16 | - | True | 8 / 0 / 0.15 | 1 / 1 | 0 / 0 / False | 0 | 693 (2.0) | 7130 |
- C2c re-check PR4/s28176 k13 (E_z): ok after 2 windows, 0.30 s from separation to decision
- C2c re-check PR4/s28179 k9 (E_z): ok after 2 windows, 0.30 s from separation to decision

- kill-and-resume check (P-196 with the start rule of PR4 (DESIGN_ROUND4.md, section 4)): **PASS**
  - PASS: start 1 stopped by --stop-after 1 (exit 3) (start1 exit 3)
  - PASS: start 1 wrote exactly one record (records with start_k 1: ['PR4/s28173'])
  - PASS: no RECORD line in start 1 (os._exit inside write_trial_files; D36 finding 2) (RECORD lines: [])
  - PASS: start 2 reconciled the interrupted record (reconciled [['PR4', 's28173']])
  - PASS: interrupted record not re-run on resume (re_run_on_resume False, RECORD lines [], record start_k 1)
  - PASS: ledger SHA equals the reconciled SHA ({'start': 2, 'reconciled': True})
  - PASS: orphan (temporary hard link) SHA equals the record (orphans [('_interrupted/k2__PR4__.s28173.json.tmp', True)])
  - PASS: resume todo line 'N-1 of N trials to run' (9 of 10)
  - PASS: no more than six starts (starts [1, 2])
  - PASS: the last start ended with exit 0 (start2.log exit 0)

Side by side with D10 (D10 from `experiments/E9_scored_g4/pilot_d10/run/results`; D10 smoke verdict as recorded: NOT PASSED):

| item | D10 | PR4 |
|---|---|---|
| tours (records) | 6 | 10 |
| tours passed (criteria; D10 as recorded) | 2 | 10 |
| tours completing every planned op | 2 | 10 |
| SAFE_STOP tours | 4 | 0 |
| handoffs completed / planned | 60 / 86 | 166 / 166 |
| per-op failure b_receive (k/n, exact 95 % CP) | 4/34 [0.033, 0.275] | 0/83 [0.000, 0.043] |
| per-op failure a_receive (k/n, exact 95 % CP) | 0/30 [0.000, 0.116] | 0/83 [0.000, 0.043] |
| per-op failure handoff (k/n, exact 95 % CP) | 4/64 [0.017, 0.152] | 0/166 [0.000, 0.022] |
| per-op failure turn (k/n, exact 95 % CP) | 0/24 [0.000, 0.142] | 0/60 [0.000, 0.060] |
| per-op failure carry (k/n, exact 95 % CP) | 0/22 [0.000, 0.154] | 0/47 [0.000, 0.075] |
| per-op failure all (k/n, exact 95 % CP) | 4/110 [0.010, 0.090] | 0/273 [0.000, 0.013] |
| E_z releases executed / planned | 8 / 11 | 20 / 20 |
| stop reasons | {'A7d: drop suspected': 3, 'A2/I1 failed': 1} | {} |
| peak RSS max MB | 1138.05 | 708.70 |
| wall total h | 8.95 | 19.74 |
- per-op failure = the op a tour stopped at (SAFE_STOP op index), divided by the ops attempted (completed + the stopping op); a report definition (INFERENCE), not a pre-registered metric. D10's carry loss (s28149 carry 3) stopped at the next handoff ('A2/I1 failed', no carry rule then), so it is attributed to that b_receive. Ops within a tour are correlated, so the bounds are optimistic.
- suggested text for the candidate's hand-filled `FILL: c2c_d42_fires` (§8): over 10 records: A7d releases 83 (83 decided; E_z 20); re-checked (windows > 1) 2: PR4/s28176 k13 (E_z) ok after 2 windows, 0.30 s; PR4/s28179 k9 (E_z) ok after 2 windows, 0.30 s; drops 0 (fail-safe 0); max time from separation to decision 0.30 s; finger rule (way 4) acted in 0 release(s); P-198 alone would have stopped 0 release(s) that ended ok; P2 start-guard shifts 0, stops 0; P4 carry-rule fires 0; "A empty" stops 0; carry audits in missed_detections 0

Section runtimes (s): a_verdict_criteria 20.95, b_kill_resume 3.99, c_resources 0.17, d_stand_contact 1.1, e_carry_slip 86.65, f_d31_ledger 11.62, g_labels_turns_oracle 0.01, h_round2 0.62
