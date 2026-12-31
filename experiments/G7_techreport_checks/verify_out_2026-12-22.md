| Id | Number(s) | Computed | Expected | Result | Source |
|---|---|---|---|---|---|
| B1 | PR2 records: 10, seeds 28151-28160 | 10, 28151-28160 | 10, 28151-28160 | OK | PR2 records |
| B2 | Tours passed 7 of 10 (record proxy: no failed turn, no safe stop, final state matches; equals D36 per-tour pass) | 7; D36 blocks {'n': 10, 'pass': 7} | 7; pass 7 of n 10 | OK | PR2 records; D36 .json |
| B3 | By hold: c1 5 of 5, straddle 2 of 5 | {'straddle': [2, 5], 'c1': [5, 5]} | {'c1': [5, 5], 'straddle': [2, 5]} | OK | PR2 records (hold field) |
| B4 | s28151 t18 drift 1.391 deg | 1.391 | 1.391 | OK | s28151.json turn_logs.t18.move |
| B5 | s28151 t18 core rotation 2.195 deg | 2.195 | 2.195 | OK | s28151.json turn_logs.t18.move |
| B6 | s28153 t2 core rotation 2.155 deg | 2.155 | 2.155 | OK | s28153.json turn_logs.t2.move |
| B7 | s28157 t8 core rotation 2.263 deg | 2.263 | 2.263 | OK | s28157.json turn_logs.t8.move |
| B8 | s28153: SAFE_STOP 'A2/I1 failed' at k7, state KNOWN; 11 of 30 ops; A2 closures 56.255 / 56.222 mm | A2/I1 failed k7 KNOWN; 11 of 30; 56.255 / 56.222 | A2/I1 failed k7 KNOWN; 11 of 30; 56.255 / 56.222 | OK | s28153.json safe_stop, ops, handoff_logs.7 |
| B9 | 56 turns in PR2 (also D36 n_turns) | 56; D36 56 | 56 | OK | PR2 records; D36 .json |
| B10 | 3 turns over the 2.0 deg core-rotation limit (the three above), all straddle | [('s28151', 't18', 2.195), ('s28153', 't2', 2.155), ('s28157', 't8', 2.263)] | s28151 t18, s28153 t2, s28157 t8 | OK | PR2 records |
| B11 | Largest c1 core rotation 1.563 deg (s28160 t8) | 1.563 (s28160 t8) | 1.563 (s28160 t8) | OK | PR2 records |
| B12 | D8 gate PASS on 148 judged handoffs; max 0.343 mm / 0.596 deg | PASS 148; 0.343 / 0.596 | PASS 148; 0.343 / 0.596 | OK | D36 .json a_verdict_criteria |
| B13 | Run state COMPLETE, 10 of 10 ledgered; 2 starts; PILOT_DONE 2026-12-20T06:18:48Z | COMPLETE 10/10; 2; 2026-12-20T06:18:48+00:00 | COMPLETE 10/10; 2; 2026-12-20T06:18:48+00:00 | OK | D36 .json status, b_kill_resume |
| B14 | Tour-ending failures 1/255 ops (D36, without t0); 1/265 with the 10 t0 ops (P-212 (7)) | D36 all: {'attempted': 255, 'failed': 1, 'rate': 0.00392156862745098, 'cp95': [9.92805928627442e-05, 0.021654724805653107]}; records ops_completed+t0 = 265 | 1/255; 265 | OK | D36 .json h_round2; PR2 records; DECISION_LOG P-212 (7) |
| B15 | Any-failure ops 4/265 = 1.51 %; c1 0/141, straddle 4/124 | 4/265 = 1.51 %; c1 0/141, straddle 4/124 | 4/265 = 1.51 %; 0/141; 4/124 | OK | PR2 records (3 failing turns + 1 safe stop) |
| B16 | D36 .md SHA-256 b3ee138d...34ef (d36: line numbers hold) | b3ee138d...34ef | b3ee138d...34ef | OK | experiments/D36_pilot_report/results/pr2_pilot_final.md |
| B17 | s28157 t8: offset along rotation axis a_par 1.037 deg, cos to 'back to square' 0.968 | 1.037, 0.968 | 1.037, 0.968 | OK | D51_pr2_rca_t10/tables turn_pose.csv resA_TA, turns.csv axisA_TA_TURN (PR2) |
| B18 | s28151 t18: offset along rotation axis a_par 1.113 deg, cos to 'back to square' 0.706 | 1.114, 0.706 | 1.113, 0.706 | OK | D51_pr2_rca_t10/tables turn_pose.csv resA_TA, turns.csv axisA_TA_TURN (PR2) |
| B19 | s28153 t2: offset along rotation axis a_par 1.223 deg, cos to 'back to square' 0.867 | 1.223, 0.867 | 1.223, 0.867 | OK | D51_pr2_rca_t10/tables turn_pose.csv resA_TA, turns.csv axisA_TA_TURN (PR2) |
| B20 | Fisher exact one-sided p = 0.083 (c1 0/5 vs straddle 3/5 failing tours) | 0.0833 | 0.083 | OK | recomputed; P-211 (c) |
| B21 | Fisher exact two-sided p = 0.167 | 0.1667 | 0.167 | OK | recomputed; P-211 (c) |
| B22 | P(PR3 10/10) upper end 0.38 (uniform prior, c1 tours 5/5: E[p^10] = 6/16) | 0.375 | 0.33-0.38 | OK | recomputed; P-211 (c) text |
| B23 | P(PR3 10/10 and scored 30/30) upper end 0.13 (E[p^40] = 6/46) | 0.130 | 0.11-0.13 | OK | recomputed; P-211 (c) text |
| B24 | 0/10 tours: one-sided 95 % upper bound 25.9 % | 25.9 % | 25.9 % | OK | recomputed (Clopper-Pearson, x = 0) |
| B25 | s28153 k7: A2 56.255 mm, \|misB_z\| 3.398 deg (core about B's approach axis) | rows 1; \|resB_H1_z\|, \|misBA_H1_z\|, \|resA_H1_z\| = [3.398, 1.801, 1.599] | 3.398 in one column | OK | D51_pr2_rca_t10/tables/receive_pose_decomp.csv; d58 §5 |
| B26 | D58 §5 calibration values and set reading as quoted | present | present | OK | d58 §5 |
| B27 | D58 thresholds F2-F4, P1-P7, guard as summarised | present | present | OK | d58 §0-§4 |
| B28 | D58 committed 2026-12-22T09:19:30Z (b5c5f14; file's adding commit); 24 tests | ['2026-12-22T04:19:30-05:00', '2026-12-22T04:19:30-05:00']; def test_ = 24 | 04:19:30-05:00 = 09:19:30Z; 24 | OK | git show -s b5c5f14; test_check_pr3_readings.py |
| B29 | Runbook: G-9 closed b5c5f14 at 09:19:30Z before any PR3 record | True | True | OK | runbook 7ad1507 (text) |
| B30 | P-208 text: 28163-28172; 14 mm; 10 of 10; post hoc | present | present | OK | docs/DECISION_LOG.md:287 |
| B31 | P-209 text: from 2 to 3; **3 rounds**; five passing c1 tours | present | present | OK | docs/DECISION_LOG.md:288 |
| B32 | P-210 text: the 41-entry list; no top-up; Every PR3 report states this | present | present | OK | docs/DECISION_LOG.md:289 |
| B33 | P-211 text: 5/5 tours with 0/141; straddle passed 2/5; p = 0.083, two-sided 0.167; 33000-33019 / 33500-33509; 33000/33001; n = 2 per fault; (c1 one-layer receives only, narrowed after PR2); The c1 restriction was selected after inspecting PR2 by hold, turn type, edge and pre-turn offset | present | present | OK | docs/DECISION_LOG.md:290 |
| B34 | P-212 text: 528163-528172; 28173-28199 / 528173-528199; 28151-28199; 10 tours, all c1 | present | present | OK | docs/DECISION_LOG.md:291 |
| B35 | P-213 text: 35 git-ignored files; 34 UFACTORY; 1 magnet table; 242c6f9 | present | present | OK | docs/DECISION_LOG.md:292 |
| B36 | P-215 text: L_s = 10; N = 3; 4.53 % (3 × 4/265); 52000-52999; offset 700000; at most 5 redraws, stop above 5 %; 9 CPU-h / 60 machine-h; 5275f9b | present | present | OK | docs/DECISION_LOG.md:294 |
| B37 | P-216 text: PR3 plans compiling 2026-12-22; 28386d2 | present | present | OK | docs/DECISION_LOG.md:295 |
| B38 | P-207 text: 7 of 10; c1 5/5 tours, 0/141 ops failing; straddle 2/5, 4/124; 1/255; 1.037; c1a0584 | present | present | OK | docs/DECISION_LOG.md:286 |
| B39 | G6 stop line 3 x 4/265 = 4.53 % | 4.53 % | 4.53 % | OK | recomputed |
| B40 | P-213: 34 + 1 = 35 files | 35 | 35 | OK | arithmetic |
| B41 | G6 recommendations file holds the seed block and offset | present | present | OK | G6_RECOMMENDATIONS_2026-12-22.md at 5275f9b |
| B42 | Decision-log row lines P-207..P-216 = 286..295 | True | True | OK | docs/DECISION_LOG.md |
| B43 | T10 line over 9 +x half turns (PR2 + D10): dy = -0.55 - 1.53 y0, r = -0.96 (lines 43, 68, 77, 14 cited) | n 9; dy = -0.55 -1.53 y0, r = -0.96; lines ok True | n 9; -0.55 -1.53; -0.96; True | OK | D51_pr2_rca_t10/tables; T10 addendum |
| B44 | README lines cited (207; 216-222; 224-225) | True | True | OK | README.md |
| B45 | G7 plan decisions G7-1..G7-9 at lines 149-157 | True | True | OK | docs/G7_PLAN_DRAFT.md |
| B46 | D51 README revision-1 section at lines 23-49 on main | True | True | OK | experiments/D51_pr2_rca/README.md |
| B47 | PR3 plan gate: 10 plans, 0 failing; 33 E_z A-to-B releases of 82 A-to-B handoffs | 10 plans, 0 failing; 33 of 82 | 10, 0; 33 of 82 | OK | experiments/E9_scored_g4/pilot_r3/plan_check.json (612fa6c) |
| B48 | PR3 trial list: 10 tours s28163-s28172, all c1, label PR3, unscored, draws 528163-528172 | 10; 28163-28172; all c1/PR3/unscored True | 10; 28163-28172; True | OK | experiments/E9_scored_g4/pilot_r3/trials.json (612fa6c) |
| B49 | PR3 plans compiled at 12eb1ab | 12eb1ab | 12eb1ab | OK | experiments/E9_scored_g4/pilot_r3/compiler_commit.txt |
| B50 | P-217 text: SC1_01; SC1_02; nothing applied now; 4516bd3 | present | present | OK | docs/DECISION_LOG.md:296 |
| B51 | P-218 text: 612fa6c; 10/10 plans at compiler `12eb1ab`; 33 E_z A-to-B releases; contention; min_free_mem_gb 2.0 | present | present | OK | docs/DECISION_LOG.md:297 |

checks 51, mismatches 0 []
