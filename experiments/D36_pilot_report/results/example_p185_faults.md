# D36 pilot report (cli; UNSCORED)

- source: `experiments/D28_g4_planner/seq_dev/p185/faults`; logs: `None`; trials: `None`
- generated 2026-12-11T18:16:40+00:00; runtime 3.81 s; peak RSS 44 MB
- trials 1, records 1, ledgered 0; without record: none

## a. Verdict and per-trial criteria (verdict.py / criteria.py)

- no runner manifest: the run-level verdict (integrity + aggregate) is not applicable; per-record criteria below
- TBD in criteria.py: 4 (JUDGE_HANDOFF_POSE = None)

| trial | present | ledgered | kind | pass | failures | failure ids | D8 max mm / deg (reported only) | D8 statuses |
|---|---|---|---|---|---|---|---|---|
| cli/28131_c1_TF2 | True | None | TF2 | False | 1 | {"5.1 ops-recorded": 1} | - / - | {'PASS': 0, 'FAIL': 0, 'NOT_CHECKABLE': 0} |

Failures cli/28131_c1_TF2 (first 12 of 1):
- [5.1 ops-recorded] stop_after = 3 cuts the plan (10 handoffs)

- D8 (REPORTED ONLY): 0 handoffs, statuses {'PASS': 0, 'FAIL': 0, 'NOT_CHECKABLE': 0}, max - mm / - deg (limits {'translation_mm': 1.0, 'rotation_deg': 2.0})

## b. Kill and resume

- not a runner folder: no starts, ledger or logs

## c. Resources

| trial | peak RSS MB | wall s | sim s | RTF | wall model s | free GB at start | load start | start k |
|---|---|---|---|---|---|---|---|---|
| cli/28131_c1_TF2 | - | 608 | 41.2 | 0.0678 | 8820 | - | - | None |

- max peak RSS - MB (P = - GB); total wall 0.17 h; provisional min_free_mem_gb None
- free-memory rule candidates (brief tier-1 #2): a) **- GB** (max(2.0, ceil(1.5 P) to 0.5 GB)); b) - GB; c) 4.0 GB

## d. Stand contact per carry

- **highlight A COAX-p97:n-x:y+y COAX-p97:n+y:y+z**: executed 1, with robot_stand contact 0; D33 static {'robot_stand_A_no_hull_min_mm': 0.8653901710362899, 'robot_stand_A_hull_min_mm': -4.4477589559972355, 'cube_stand_min_mm': 11.116671331848488, 'distinct_paths': 11}; D33 prior sim {'n': 11, 'n_robot_stand_contact': 0}; planned uses (D33) {'seq_528146': 2, 'seq_528147': 1}
  - cli/28131_c1_TF2 carry 1 (op 1): executed True, robot_stand 0, any contact 0

| trial | k | op | edge | executed | robot_stand | any contact | D33 static arm-stand (no hull) mm |
|---|---|---|---|---|---|---|---|
| cli/28131_c1_TF2 | 1 | 1 | COAX-p97:n-x:y+y -> COAX-p97:n+y:y+z **(HL)** | True | 0 | 0 | 0.9 |
| cli/28131_c1_TF2 | 2 | 5 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| cli/28131_c1_TF2 | 3 | 9 | COAX-p97:n-y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 35.2 |
| cli/28131_c1_TF2 | 4 | 13 | COAX-p97:n+y:y+z -> COAX-p97:n-x:y+y | False | 0 | 0 | 1.2 |
| cli/28131_c1_TF2 | 5 | 14 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | False | 0 | 0 | 53.4 |
| cli/28131_c1_TF2 | 6 | 18 | COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y | False | 0 | 0 | 53.4 |

- by edge: `{"A COAX-p97:n-x:y+y COAX-p97:n+y:y+z": {"n_executed": 1, "n_robot_stand_contact": 0, "n_any_contact": 0}}`
- stand contact outside carry phases: none

## e. Carry slip (D32 carry_slip.analyse_record)

- summary: `{"n_carries": 1, "d31_max_mm": 1.0394324778511848, "end_max_mm": 1.0394324778511845, "static_after_carry_max_mm": 0.05383316087839799, "n_static_over_trigger": 0, "segment_max_mm": 1.1012100019740654}`; RCA trigger 0.1 mm (D32 PROPOSAL)
- D32 reference: `{"source": "experiments/D32_carry_slip/results/carry_slip_2026-12-10.json", "limit_inputs": {"rate_allowed_max_d31_mm": 1.8262311540569987, "rate_all_max_d31_mm": 1.8262311540569987, "all_complete_prefault_max_d31_mm": 1.8486565931958647, "all_complete_prefault_n": 68, "rate_allowed_max_segment_mm": 2.707071083384114, "per_axis_max_abs_end_mm": {"x": 1.3496773072036021, "y": 0.18817926198435278, "`

| trial | carry | edge | complete | D31 metric mm | end mm | static after carry mm | over trigger | P-185 rot deg |
|---|---|---|---|---|---|---|---|---|
| cli/28131_c1_TF2 | 1 | COAX-p97:n-x:y+y -> COAX-p97:n+y:y+z **(HL)** | True | 1.039 | 1.039 | 0.0538 | False | 0.123 |

## f. D31 RL ledger rerun

- ledger.py --runner reads the runner layout only

## g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle

- summary: `{"n_records": 1, "n_safe_stop": 1, "n_fault_records": 1, "n_harness_exception": 0, "n_void": 0, "turns": 1, "turns_state_match": 1}`

| trial | fault | safe_stop | failure_reason | void | exception | ops | turns state match | final = full seq / executed | state_matches_expected |
|---|---|---|---|---|---|---|---|---|---|
| cli/28131_c1_TF2 | {'id': 'TF2', 'op': 2, 'op_kind': 'b_receive'} | {'k': 1, 'op': 2, 'reason': 'A2/I1 failed', 't': 40.23050000001007, 'state': 'KNOWN'} | None | False | False | 2/22 | 1/1 | False / True | True |
- cli/28131_c1_TF2 fault signals: [('decision (expected sec. 3 decision, robot-signal rule, audit confirms, no missed detection)', 'PASS'), ('bounded (<=1 retry per handoff, <=3 per tour; nothing after SAFE_STOP but its settle phase)', 'PASS'), ('no hidden reset (record part: zero state writes after t0)', 'PASS'), ('holding (no unsupported steps after the decision and in SAFE_STOP; TF5 exempt)', 'PASS'), ('state label (KNOWN only for A2/I1 stop with oracle state = expected; UNKNOWN if jam_stop/R2/A7d fired)', 'PASS'), ('TF1: one retry at the faulted handoff, then a clean run', 'N/A')]

Section runtimes (s): a_verdict_criteria 0.61, b_kill_resume 0.0, c_resources 0.02, d_stand_contact 0.19, e_carry_slip 2.9, f_d31_ledger 0.0, g_labels_turns_oracle 0.0
