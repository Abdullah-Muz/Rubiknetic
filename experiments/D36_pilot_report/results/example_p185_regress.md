# D36 pilot report (cli; UNSCORED)

- source: `experiments/D28_g4_planner/seq_dev/p185/regress`; logs: `None`; trials: `None`
- generated 2026-12-11T18:16:29+00:00; runtime 9.1 s; peak RSS 62 MB
- trials 2, records 2, ledgered 0; without record: none

## a. Verdict and per-trial criteria (verdict.py / criteria.py)

- no runner manifest: the run-level verdict (integrity + aggregate) is not applicable; per-record criteria below
- TBD in criteria.py: 4 (JUDGE_HANDOFF_POSE = None)

| trial | present | ledgered | kind | pass | failures | failure ids | D8 max mm / deg (reported only) | D8 statuses |
|---|---|---|---|---|---|---|---|---|
| cli/28129_straddle | True | None | clean | False | 6 | {"5.1 ops-recorded": 2, "5.4 ops-completed": 2, "5.4 final-state": 2} | 0.262 / 0.208 | {'PASS': 5, 'FAIL': 0, 'NOT_CHECKABLE': 0} |
| cli/29899_c1 | True | None | clean | False | 7 | {"5.1 ops-recorded": 2, "5.4 ops-completed": 2, "5.4 sequence": 1, "5.4 final-state": 2} | 0.038 / 0.608 | {'PASS': 5, 'FAIL': 0, 'NOT_CHECKABLE': 0} |

Failures cli/28129_straddle (first 12 of 6):
- [5.1 ops-recorded] stop_after = 5 cuts the plan (10 handoffs)
- [5.1 ops-recorded] ops_completed 10 of 19 planned, no SAFE_STOP
- [5.4 ops-completed] 10 of 19 planned operations
- [5.4 ops-completed] handoffs_completed 5 of 10 planned
- [5.4 final-state] observed moves ['U', "R'", "B'"] do not form a 6-move sequence
- [5.4 final-state] final_observed_state != symbolic application of "U R' B' D2 U F" to the solved state

Failures cli/29899_c1 (first 12 of 7):
- [5.1 ops-recorded] stop_after = 5 cuts the plan (10 handoffs)
- [5.1 ops-recorded] ops_completed 9 of 17 planned, no SAFE_STOP
- [5.4 ops-completed] 9 of 17 planned operations
- [5.4 ops-completed] handoffs_completed 5 of 10 planned
- [5.4 sequence] no sequence draw seed: random_scramble draw not recomputable
- [5.4 final-state] observed moves ['U', 'L', 'R'] do not form a 6-move sequence
- [5.4 final-state] final_observed_state != symbolic application of 'U L R D B F' to the solved state

- D8 (REPORTED ONLY): 10 handoffs, statuses {'PASS': 10, 'FAIL': 0, 'NOT_CHECKABLE': 0}, max 0.262 mm / 0.608 deg (limits {'translation_mm': 1.0, 'rotation_deg': 2.0})

## b. Kill and resume

- not a runner folder: no starts, ledger or logs

## c. Resources

| trial | peak RSS MB | wall s | sim s | RTF | wall model s | free GB at start | load start | start k |
|---|---|---|---|---|---|---|---|---|
| cli/28129_straddle | - | 2754 | 191.1 | 0.0694 | 7695 | - | - | None |
| cli/29899_c1 | - | 3695 | 190.7 | 0.0516 | 6945 | - | - | None |

- max peak RSS - MB (P = - GB); total wall 1.79 h; provisional min_free_mem_gb None
- free-memory rule candidates (brief tier-1 #2): a) **- GB** (max(2.0, ceil(1.5 P) to 0.5 GB)); b) - GB; c) 4.0 GB

## d. Stand contact per carry

- **highlight A COAX-p97:n-x:y+y COAX-p97:n+y:y+z**: executed 0, with robot_stand contact 0; D33 static {'robot_stand_A_no_hull_min_mm': 0.8653901710362899, 'robot_stand_A_hull_min_mm': -4.4477589559972355, 'cube_stand_min_mm': 11.116671331848488, 'distinct_paths': 11}; D33 prior sim {'n': 11, 'n_robot_stand_contact': 0}; planned uses (D33) {'seq_528146': 2, 'seq_528147': 1}

| trial | k | op | edge | executed | robot_stand | any contact | D33 static arm-stand (no hull) mm |
|---|---|---|---|---|---|---|---|
| cli/28129_straddle | 1 | 4 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| cli/28129_straddle | 2 | 8 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 0 | 0 | 35.2 |
| cli/28129_straddle | 3 | 15 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | False | 0 | 0 | 31.8 |
| cli/29899_c1 | 1 | 7 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 0 | 0 | 31.8 |

- by edge: `{"A COAX-p97:n-y:y+z COAX-p97:n-x:y+y": {"n_executed": 2, "n_robot_stand_contact": 0, "n_any_contact": 0}, "A COAX-p97:n-y:y+z COAX-p97:n+z:y-y": {"n_executed": 1, "n_robot_stand_contact": 0, "n_any_contact": 0}}`
- stand contact outside carry phases: none

## e. Carry slip (D32 carry_slip.analyse_record)

- summary: `{"n_carries": 3, "d31_max_mm": 1.3115271375401767, "end_max_mm": 1.2359843514953484, "static_after_carry_max_mm": 0.01289548537093444, "n_static_over_trigger": 0, "segment_max_mm": 1.3915794245922073}`; RCA trigger 0.1 mm (D32 PROPOSAL)
- D32 reference: `{"source": "experiments/D32_carry_slip/results/carry_slip_2026-12-10.json", "limit_inputs": {"rate_allowed_max_d31_mm": 1.8262311540569987, "rate_all_max_d31_mm": 1.8262311540569987, "all_complete_prefault_max_d31_mm": 1.8486565931958647, "all_complete_prefault_n": 68, "rate_allowed_max_segment_mm": 2.707071083384114, "per_axis_max_abs_end_mm": {"x": 1.3496773072036021, "y": 0.18817926198435278, "`

| trial | carry | edge | complete | D31 metric mm | end mm | static after carry mm | over trigger | P-185 rot deg |
|---|---|---|---|---|---|---|---|---|
| cli/28129_straddle | 1 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.312 | 1.236 | 0.0055 | False | 0.354 |
| cli/28129_straddle | 2 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | True | 1.287 | 1.210 | 0.0011 | False | 0.339 |
| cli/29899_c1 | 1 | COAX-p97:n-y:y+z -> COAX-p97:n+z:y-y | True | 1.014 | 0.788 | 0.0129 | False | 0.526 |

## f. D31 RL ledger rerun

- ledger.py --runner reads the runner layout only

## g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle

- summary: `{"n_records": 2, "n_safe_stop": 0, "n_fault_records": 0, "n_harness_exception": 0, "n_void": 0, "turns": 6, "turns_state_match": 6}`

| trial | fault | safe_stop | failure_reason | void | exception | ops | turns state match | final = full seq / executed | state_matches_expected |
|---|---|---|---|---|---|---|---|---|---|
| cli/28129_straddle | None | None | None | False | False | 10/19 | 3/3 | False / True | True |
| cli/29899_c1 | None | None | None | False | False | 9/17 | 3/3 | False / True | True |

Section runtimes (s): a_verdict_criteria 0.84, b_kill_resume 0.0, c_resources 0.03, d_stand_contact 0.14, e_carry_slip 7.98, f_d31_ledger 0.0, g_labels_turns_oracle 0.0
