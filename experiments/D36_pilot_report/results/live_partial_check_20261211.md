# D36 pilot report (runner; UNSCORED)

- source: `experiments/E9_scored_g4/pilot_d10/run/results`; logs: `experiments/E9_scored_g4/pilot_d10/logs`; trials: `experiments/E9_scored_g4/pilot_d10/trials.json`
- generated 2026-12-11T18:16:44+00:00; runtime 18.63 s; peak RSS 73 MB
- trials 6, records 0, ledgered 0; without record: ['D10/s28145', 'D10/s28146', 'D10/s28147', 'D10/s28148', 'D10/s28149', 'D10/s28150']

## a. Verdict and per-trial criteria (verdict.py / criteria.py)

- verdict.verdict(): **INCOMPLETE** (final False; smoke run: not a G4 verdict (unscored)); integrity: INCOMPLETE; starts 1
  - integrity problem: 6 trials without a record: ['D10/s28145', 'D10/s28146', 'D10/s28147', 'D10/s28148', 'D10/s28149', 'D10/s28150']
  - problem: 6 trials without a record: ['D10/s28145', 'D10/s28146', 'D10/s28147', 'D10/s28148', 'D10/s28149', 'D10/s28150']
- per-turn maxima (clean records): `{"n_turns": 0, "turn_error_deg": null, "nontarget_drift_deg": null, "pen_cubie_mm": null, "pen_pad_mm": null, "core_slip_mm": null, "core_rot_deg": null, "rollback_rot_deg": null, "ft_tau_z_max_Nm": null, "max_tool_torque_on_layer_Nm": null, "grasp_err_mm": null, "armB_track_err_mm": null, "j7_lag_max_deg": null}`
- throughput: `{"n": 0, "rtf_median": null}`
- verdict.verdict() (integrity run twice, then criteria.aggregate); nothing kept under verdict_runs/ (run_and_keep not called). Smoke mode: never a G4 verdict.
- TBD in criteria.py: 4 (JUDGE_HANDOFF_POSE = None)

| trial | present | ledgered | kind | pass | failures | failure ids | D8 max mm / deg (reported only) | D8 statuses |
|---|---|---|---|---|---|---|---|---|
| D10/s28145 | False | False | - | - | - | {} | - / - | - |
| D10/s28146 | False | False | - | - | - | {} | - / - | - |
| D10/s28147 | False | False | - | - | - | {} | - / - | - |
| D10/s28148 | False | False | - | - | - | {} | - / - | - |
| D10/s28149 | False | False | - | - | - | {} | - / - | - |
| D10/s28150 | False | False | - | - | - | {} | - / - | - |

- D8 (REPORTED ONLY): 0 handoffs, statuses {'PASS': 0, 'FAIL': 0, 'NOT_CHECKABLE': 0}, max - mm / - deg (limits {'translation_mm': 1.0, 'rotation_deg': 2.0})

## b. Kill and resume

- starts: 1; orphans moved 0; workers stopped 0; _interrupted/: []

| k | time | head | present | orphans | reconciled | stopped workers | free GB |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-11T17:58:48+00:00 | 4c8a818b4f | 0 | 0 | [] | 0 | 13.69 |
- no reconciled (interrupted) trial logged yet
- records without a ledger line now: none
- run.py ledger_problems: `[]`
- run.py ledger_hash_problems: `[]`
- run.py foreign_files: `[]`
- run.py orphan_arrays: `[]`
- run.py plan_resume_if_resumed_now: `{"orphans": [], "reconciled": [], "problems": []}`
- frozen paths: runner resume check no resume yet; refusals in logs none; git diff manifest commit -> start heads / HEAD now: {'4c8a818b4f': []}; integrity.code_problems now: []
- log start1.log: start lines [{'k': 1, 'commit': '4c8a818b4f7d3ab67d9473d2db4cd1ea248ac401+smoke', 'todo': 6, 'of': 6, 'orphans_moved': 0, 'reconciled': 0, 'workers_stopped': 0}]; RECORD 0; exit None; INTERRUPTED 0; REFUSED 0; tracebacks 0; complete []
- PILOT_DONE: False (None)

## c. Resources

| trial | peak RSS MB | wall s | sim s | RTF | wall model s | free GB at start | load start | start k |
|---|---|---|---|---|---|---|---|---|
| D10/s28145 | - | - | - | - | 8820 | - | - | - |
| D10/s28146 | - | - | - | - | 11820 | - | - | - |
| D10/s28147 | - | - | - | - | 9945 | - | - | - |
| D10/s28148 | - | - | - | - | 10695 | - | - | - |
| D10/s28149 | - | - | - | - | 8820 | - | - | - |
| D10/s28150 | - | - | - | - | 9570 | - | - | - |

- max peak RSS - MB (P = - GB); total wall - h; provisional min_free_mem_gb 2.0
- free-memory rule candidates (brief tier-1 #2): a) **- GB** (max(2.0, ceil(1.5 P) to 0.5 GB)); b) - GB; c) 4.0 GB

## d. Stand contact per carry

- **highlight A COAX-p97:n-x:y+y COAX-p97:n+y:y+z**: executed 0, with robot_stand contact 0; D33 static {'robot_stand_A_no_hull_min_mm': 0.8653901710362899, 'robot_stand_A_hull_min_mm': -4.4477589559972355, 'cube_stand_min_mm': 11.116671331848488, 'distinct_paths': 11}; D33 prior sim {'n': 11, 'n_robot_stand_contact': 0}; planned uses (D33) {'seq_528146': 2, 'seq_528147': 1}

| trial | k | op | edge | executed | robot_stand | any contact | D33 static arm-stand (no hull) mm |
|---|---|---|---|---|---|---|---|

- by edge: `{}`
- stand contact outside carry phases: none

## e. Carry slip (D32 carry_slip.analyse_record)

- summary: `{"n_carries": 0, "d31_max_mm": null, "end_max_mm": null, "static_after_carry_max_mm": null, "n_static_over_trigger": 0, "segment_max_mm": null}`; RCA trigger 0.1 mm (D32 PROPOSAL)
- D32 reference: `{"source": "experiments/D32_carry_slip/results/carry_slip_2026-12-10.json", "limit_inputs": {"rate_allowed_max_d31_mm": 1.8262311540569987, "rate_all_max_d31_mm": 1.8262311540569987, "all_complete_prefault_max_d31_mm": 1.8486565931958647, "all_complete_prefault_n": 68, "rate_allowed_max_segment_mm": 2.707071083384114, "per_axis_max_abs_end_mm": {"x": 1.3496773072036021, "y": 0.18817926198435278, "`

| trial | carry | edge | complete | D31 metric mm | end mm | static after carry mm | over trigger | P-185 rot deg |
|---|---|---|---|---|---|---|---|---|

## f. D31 RL ledger rerun

- output `experiments/D36_pilot_report/results/live_partial_check_20261211_d31_ledger.json` (15.5 s); runners [{"source": "D10_pilot", "folder": "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results", "ledger_lines": 0, "skipped": [], "records": 0}]

| skill | sub | source | scope | n | k | rate | Wilson 95 % | R-3 flag |
|---|---|---|---|---|---|---|---|---|
- sequence rows: []

## g. SAFE_STOP / fault labels and turn outcomes vs the cube_logic oracle

- summary: `{"n_records": 0, "n_safe_stop": 0, "n_fault_records": 0, "n_harness_exception": 0, "n_void": 0, "turns": 0, "turns_state_match": 0}`

| trial | fault | safe_stop | failure_reason | void | exception | ops | turns state match | final = full seq / executed | state_matches_expected |
|---|---|---|---|---|---|---|---|---|---|

Section runtimes (s): a_verdict_criteria 1.96, b_kill_resume 0.89, c_resources 0.09, d_stand_contact 0.03, e_carry_slip 0.08, f_d31_ledger 15.54, g_labels_turns_oracle 0.0
