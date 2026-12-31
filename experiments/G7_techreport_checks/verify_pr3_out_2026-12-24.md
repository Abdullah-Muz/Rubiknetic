# PR3 numbers in docs/G7_TECH_REPORT_DRAFT.md: check of 2026-12-24

**109 checks, 0 mismatches; 0 numbers of section 4.4.9 not covered.**

| # | Words or fact checked | Where | Result | Source |
|---|---|---|---|---|
| 1 | launched 2026-12-22T17:16:02Z at `main` `49cac47` and ended 2026-12-24T07:52:19Z | report | OK | HEAD_at_launch.txt; _pr3_check.json |
| 2 | Launched 2026-12-22T17:16:02Z at `main` `49cac47`; interrupted once, resumed by hand, ended 2026-12-24T07:52:19Z | report | OK | same |
| 3 | COMPLETE; 10 records, all 10 ledgered; start 3 ended 2026-12-24T07:52:19Z, exit 0 | 4.4.9 | OK | D36 .md; start3.log; _pr3_check.json |
| 4 | mechanical outcome PASS, V8 WAIVED, status not a decision; 10 of 10 pass | 4.4.9 | OK | _pr3_check.json; _criteria_dump.json; records |
| 5 | PASS, 10 of 10 tours, only under exception V8 | 4.4.9 | OK | _criteria_dump.json; _pr3_check.json |
| 6 | / Tours passed (10 of 10 needed) / 10 of 10 / | 4.4.9 | OK | _criteria_dump.json |
| 7 | cause 'external confirmed' | 4.4.9 | OK | _pr3_check.json |
| 8 | seeds 28163-28172, all c1, unscored | 4.4.9 | OK | records |
| 9 | re-judge AGREE, git check skipped | 4.4.9 | OK | _rejudge |
| 10 | 10 of 10 tours agree | 4.4.9 | OK | _rejudge.json |
| 11 | kill-and-resume **FAIL** in 2 of 10 items | 4.4.9 | OK | D36 .md section h |
| 12 | "one scripted resume only (no start k >= 3)" | 4.4.9 | OK | _pr3_check.json v8.waived |
| 13 | "start 2 ended with exit 0" | 4.4.9 | OK | _pr3_check.json v8.waived |
| 14 | exactly the two failed items are waived | 4.4.9 | OK | D36 .md; _pr3_check.json |
| 15 | D8 PASS, 164 handoffs judged, largest change 0.183 mm and 0.687° | 4.4.9 | OK | D36 .md |
| 16 | none; 0 safe stops, 0 void tours, 0 exceptions inside a tour | 4.4.9 | OK | D36 .md section g |
| 17 | 60 of 60; 1.75° (s28169, t18); 0 / | 4.4.9 | OK | records (recomputed) |
| 18 | D36 gives the same: 60 turns, 60 match | 4.4.9 | OK | D36 .md section g |
| 19 | 0 of 275: receives by B 0/82, receives by A 0/82, turns 0/60, carries 0/51. With the 10 t0 grasps: 0 of 285 | 4.4.9 | OK | D36 .md section h |
| 20 | operations in the records add up | 4.4.9 | OK | records; D36 .md |
| 21 | 0 of 51 over 0.10 mm; largest 0.035 mm | 4.4.9 | OK | D36 .md section e; criteria.py |
| 22 | 33 E_z A-to-B releases of 82 (known before the run); all 33 carried out | 4.4.9 | OK | D36 .md section h |
| 23 | PR3's largest memory was 751 MB, and the D36 report gives 2.0 GB for PR3 alone | 4.4.9 | OK | records; D36 .md section c |
| 24 | threshold rule | 4.4.9 | OK | max(2.0, 1.5 P up to 0.5), recomputed |
| 25 | 23.41 h for the ten tours, 1.72 to 3.56 h each | 4.4.9 | OK | records |
| 26 | Start 3 counted 69,628 s, but 107,977 s passed between its start and its end | 4.4.9 | OK | start3.log; D36 .md; _pr3_check.json |
| 27 | standby times stand in the exception file | 4.4.9 | OK | exception file |
| 28 | on 2026-12-23 (06:28:29Z to 16:48:44Z, 37,215 s) | 4.4.9 | OK | exception file; difference recomputed |
| 29 | On 2026-12-23 at 00:57:19Z a worker process ended abruptly during the third tour (exit code 3) | 4.4.9 | OK | exception file; start2.log |
| 30 | at 00:57:11Z, 8 seconds before the stop. It held 623.7 MB; our worker had been measured at 622 MB. Other processes held 96.6 % of the listed memory | 4.4.9 | OK | _pr3_check.json v8 |
| 31 | 622 MB, about 0.6 GB, about 00:50Z, ten files, PILOT_DONE | 4.4.9 | OK | exception file |
| 32 | held about 0.6 GB until about 00:50Z | 4.4.9 | OK | exception file |
| 33 | cause file SHA-256 as the tool read it | 4.4.9 | OK | PR3_V8_CAUSE.json |
| 34 | stray test suite 19:05 to 19:14Z in the draft rows | 4.4.9 | OK | ROWS_AFTER_PR3_DRAFT.md |
| 35 | On 2026-12-22, about 19:05 to 19:14Z, an assistant session ran the project's test suite beside PR3, against P-218 (2), during tour s28163 | 4.4.9 | OK | ROWS_AFTER_PR3_DRAFT.md |
| 36 | s28163 ran from start 1 (17:16:17Z) for more than 1 h 58 min | 4.4.9 | OK | records |
| 37 | the objection reads as in 4.4.9.1 | 4.4.9 | OK | report |
| 38 | / 0 of 10 tours / 25.9 % / 0 to 30.8 % / | 4.4.9 | OK | 1 - a^(1/n); n from records |
| 39 | / 0 of 164 handoffs / 1.8 % / 0 to 2.2 % / | 4.4.9 | OK | 1 - a^(1/n); n from D36 |
| 40 | / 0 of 60 turns / 4.9 % / 0 to 6.0 % / | 4.4.9 | OK | 1 - a^(1/n); n from D36 |
| 41 | A failure rate above 25.9 % per tour is unlikely | 4.4.9 | OK | 1 - 0.05^(1/10) |
| 42 | With a true failure rate of 5 % per tour, ten of ten would still happen in 60 % of cases, and twenty clean scored tours in a row in only 36 % | 4.4.9 | OK | 0.95^10, 0.95^20 |
| 43 | / Core rotation in a turn / **1.751°** (s28169, t18) / 2.0° / **88 %** / | 4.4.9 | OK | records or _rejudge.txt; limit from criteria.py |
| 44 | / Drift of the other layers in a turn / 0.624° (s28169, t2) / 1.0° / 62 % / | 4.4.9 | OK | records or _rejudge.txt; limit from criteria.py |
| 45 | / Core slip in a turn / 0.363 mm (s28169, t18) / 1.0 mm / 36 % / | 4.4.9 | OK | records or _rejudge.txt; limit from criteria.py |
| 46 | / Cubies pressed into each other in a turn / 0.167 mm (s28165, t20) / 0.5 mm / 33 % / | 4.4.9 | OK | records or _rejudge.txt; limit from criteria.py |
| 47 | / Error of the turn angle / 0.406° (s28166, t10) / 2.0° / 20 % / | 4.4.9 | OK | records or _rejudge.txt; limit from criteria.py |
| 48 | / Change of the cube's angle in a handoff / 0.687° (s28168) / 2.0° / 34 % / | 4.4.9 | OK | records or _rejudge.txt; limit from criteria.py |
| 49 | / Shift of the cube in a handoff / 0.183 mm (s28171) / 1.0 mm / 18 % / | 4.4.9 | OK | records or _rejudge.txt; limit from criteria.py |
| 50 | one turn within 0.25° of the limit | 4.4.9 | OK | records |
| 51 | One turn came within 0.25° of failing its tour | 4.4.9 | OK | records |
| 52 | the next largest is 1.398°, and 8 of 60 turns are above 1.0° | 4.4.9 | OK | records |
| 53 | PR2: the three turns over 2.0° are two-layer receives | 4.4.9 | OK | PR2 records |
| 54 | larger than any c1 turn of PR2 (1.563°, B11) | 4.4.9 | OK | PR2 records |
| 55 | PR2 failed on the same limit three times, at 2.155° to 2.263° | 4.4.9 | OK | PR2 records |
| 56 | accepted as "B holds the cube" / 0.144 N (s28165, handoff 17) / at least 0.11 N / | 4.4.9 | OK | records, A7d_log |
| 57 | allowed a second look / 3.16 N/s (s28166, handoff 13) / above 2.5 N/s / | 4.4.9 | OK | records, A7d_log |
| 58 | B's fingers closed / 54.969 mm (s28170, handoff 9) / 54.68 to 56.18 mm / | 4.4.9 | OK | records, online_decisions (limits: G4 plan, quoted in the look) |
| 59 | sink up to 1.915 mm into the cube (s28166, t10) | 4.4.9 | OK | records |
| 60 | the look gives the same four values | 4.4.9 | OK | PR3_INDEPENDENT_LOOK |
| 61 | at s28166, handoff 13, the first reading was 0.035 N, below the 0.11 N needed | 4.4.9 | OK | records, A7d_log |
| 62 | stopped in 17 % of cases. For the same ten tours with new noise, the chance of at least one false stop is 19 % | 4.4.9 | OK | recompute_false_stop_out |
| 63 | For **20 new clean tours**, as in the scored run: **about 23 %, with a range of 0 to 53 %** (bootstrap over the 15 c1 tours | 4.4.9 | OK | recompute_false_stop_out |
| 64 | Without that one release it would be 4 % | 4.4.9 | OK | recompute_false_stop_out (whole tour s28166 left out; its other releases are near 0) |
| 65 | the risk report gives the same: 23 %, 0 to 53 %, 16.5 %, 19.1 %, 4 %, one of six | 4.4.9 | OK | RELEASE_CHECK_RISK |
| 66 | missed 1 of 6 recorded ones (28143, the cube rested on B's open finger). A second watch, added because of that case (P-184), stopped the repeated tour 2.4 s after the check had said "ok" | 4.4.9 | OK | RELEASE_CHECK_RISK; record of 28143 |
| 67 | / Turns / 15 / 9 / 30 / 26 / 60 / | 4.4.9 | OK | recount_core_rotation_out |
| 68 | / Largest core rotation / 1.817° / 1.519° / 1.563° / 2.263° / 1.751° / | 4.4.9 | OK | recount_core_rotation_out |
| 69 | / Turns over 2.0° / 0 / 0 / 0 / 3 / 0 / | 4.4.9 | OK | recount_core_rotation_out |
| 70 | D10 had 1.817° in a c1 tour that passed (s28145, t12) | 4.4.9 | OK | recount_core_rotation_out; D10 report: s28145 passed (P-193) |
| 71 | s28145 finished, and PR3's largest is the one computed here | 4.4.9 | OK | recount_core_rotation_out; records |
| 72 | the same value in all 140 turns of the three pilots | 4.4.9 | OK | recount_core_rotation_out |
| 73 | largest difference between the two ways below 1e-6 | 4.4.9 | OK | recount_core_rotation_out |
| 74 | not visible: as in the look | 4.4.9 | OK | PR3_INDEPENDENT_LOOK |
| 75 | force peaks shorter than 5 ms | 4.4.9 | OK | PR3_INDEPENDENT_LOOK |
| 76 | no tour had more than 33 operations or 20 handoffs, while the planned scored tours can have up to 24 handoffs | report | OK | records of 26 tours; candidate section 0.3 |
| 77 | 17 of 132 carries in 10 of 26 pilot tours were planned with arm A's joint 2 exactly at 120.0°; in PR3 9 of 51 carries in 5 of 10 tours | report | OK | recount_joint_ranges_out |
| 78 | The commanded peak is 283, 424 or 565°/s for a way back of 180, 270 or 360° | report | OK | recount_joint_ranges_out |
| 79 | half turns in PR3 counted in the records equal the speed study's; the same three peaks | 6.5 | OK | records; joint_speed_study |
| 80 | In PR3 this concerns 29 of 60 turns (20 half turns and 9 quarter turns), in all ten tours | report | OK | joint_speed_study |
| 81 | in all ten tours | 6.5 | OK | joint_speed_study |
| 82 | in G2 59 of the 128 scored trials contain such a way back | report | OK | joint_speed_study |
| 83 | the recorded torque shows at least 334°/s for the 360° cases | report | OK | joint_speed_study |
| 84 | the wrong words are gone | report | OK | report |
| 85 | the wall over the corner magnets would be 0.175 mm, against the 0.4 mm of the simulated piece | report | OK | AUDIT_SECOND_OPINION 1.4 |
| 86 | the audit's second reading says the same | 2.1, 6.5 | OK | AUDIT_SECOND_OPINION |
| 87 | re-validation foreseen in P-160, P-163 and P-164 (7) was not carried out | report | OK | AUDIT_SECOND_OPINION 2 |
| 88 | readings: no failure event; P1, P2, P5, P6 held, P3 not tested, P4 and P7 falsified; rulings change nothing | 4.4.9 | OK | _readings_ruled.json |
| 89 | the readings used the committed D36 report | 4.4.9 | OK | _readings_ruled.json; D36 .json |
| 90 | at most 55.90 mm / largest 55.53 mm, 82 closings | 4.4.9 | OK | _readings_ruled.json |
| 91 | no stop by the check of B's grip / 0 / | 4.4.9 | OK | _readings_ruled.json |
| 92 | offset of the cube of at least 1.0° | 4.4.9 | OK | _readings_ruled.json |
| 93 | twist the core at least 0.3° more than quarter turns / **0.285° more** (0.873° on 10 against 0.588° on 22) | 4.4.9 | OK | _readings_ruled.json |
| 94 | (slope 0.5 to 0.95, spread below 1) / slope 0.866, spread 0.899 | 4.4.9 | OK | _readings_ruled.json |
| 95 | (correlation at least 0.5) / 0.55 on 15 | 4.4.9 | OK | _readings_ruled.json |
| 96 | slope below -1.0, intercept below -0.2° / **slope -0.77**, intercept -0.32°, 10 turns | 4.4.9 | OK | _readings_ruled.json |
| 97 | misses the line by 0.015° | 4.4.9 | OK | _readings_ruled.json |
| 98 | the derived memory value is the present one | 4.4.9 | OK | _mem_threshold.json |
| 99 | **2.0 GB, unchanged.** | 4.4.9 | OK | _mem_threshold.json |
| 100 | P-223: accepted by the user, not the freeze, not the scored run | report | OK | DECISION_LOG.md |
| 101 | P-222 is the exception V8, P-219 the straight-cube test, P-224 to P-227 disclosures | report | OK | DECISION_LOG.md |
| 102 | 45 input files tracked and unchanged, 0 frozen paths changed since `49cac47` | 4.4.9 | OK | P-223 (its own statement) |
| 103 | P-223 says the same | 4.4.9 | OK | DECISION_LOG.md |
| 104 | "Yes to all three", to "Do you accept round 3 as a passed practice round, with the crash exception stated in every report?" | 4.4.9 | OK | P-223 |
| 105 | P-223 has the question and the words | 4.4.9 | OK | DECISION_LOG.md |
| 106 | 9 of 10 whole tours would have passed G4's own rules; the size of the gain is uncertain (G 0.03 to 0.64) (P-271, P-275; 4.4.12) | 4.4.9 | OK | P-271, P-275; the ten tours are checked in verify_rows_p229_p275_2026-12-27.py |
| 107 | every place outside 4.4.9 says PASS only under the exception | report | OK | report |
| 108 | no '_v8'-less file name of the PR3 report left | report | OK | report (one: the note in A.1) |
| 109 | no open PR3 place and no mark NOT ACCEPTED left | report | OK | report (one: the note of 2026-12-22) |

## Numbers not covered

none

## Files read (SHA-256)

- `docs/DECISION_LOG.md` 83290089b07ccbe86a949e135412391c92cfa8e3e88a59be6338bcd4ee11af5a
- `experiments/D28_g4_planner/seq_dev/p184/faults/tour_28143_c1_TF5.json` 268783989d90d66f4d1de0b7c4b11d3af17d45893f34e59dd01efff72e1adb92
- `experiments/D36_pilot_report/results/pr3_pilot_final_v8.json` ec87e0e6285cc91e29cf5e1bc0610cff01db735c0b951398b2ff1e1b7edfeb3f
- `experiments/D36_pilot_report/results/pr3_pilot_final_v8.md` dea920fde3525662f8f583d285e695921f2dd5faffd8350997fe3402369357f2
- `experiments/D36_pilot_report/results/pr3_pilot_final_v8_criteria_dump.json` 5b683f37d91369ab29863689b9af32604238f5c2a2a0d9d3e6d96c441cdd5dd1
- `experiments/D36_pilot_report/results/pr3_pilot_final_v8_mem_threshold.json` 1f0051910a1eb9ef2c20868e4d556b66466483ee72eb0a78c7339493838e6076
- `experiments/D36_pilot_report/results/pr3_pilot_final_v8_pr3_check.json` 8e68c1dbc7c7325fef417ba8c98c13f7f827d721c719f8682f4dbeb61934db09
- `experiments/D36_pilot_report/results/pr3_pilot_final_v8_rejudge.json` 71d4572c6669d68276d411179f7e1f8606b6e7df17c9d6b94285256834ba01ad
- `experiments/D36_pilot_report/results/pr3_pilot_final_v8_rejudge.txt` 8db32f5682b6d0dea803c555c9867f1e02b6761a65705fdf31a1d3b952c484ac
- `experiments/E9_scored_g4/criteria.py` d8f31dca891979ed5b666f5c2a0d7d26a4790ad3d606a7a0b4e0c1c346a814d4
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28145.json` e4e3ea7eeb84cacf9398a533028a4aa31700bca32d7b41f5b45cec4c4ac7ee4c
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28146.json` 2f63e7a642147d80c5a89312e3c42bf78cf4581f6f488a9699c25b9ea3b9bfa7
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28147.json` 5e5ad72db722ff1515c559b77c9aece9df60cd4a5408861f5df4a88f5f0722b2
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28148.json` 44b66fbe755664b8dde79a66420bc0eaa9603612b3502ea3fd2c26c8d25d2df8
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28149.json` f38781650cdc48db00060f5d9ec0998e5affeef83efec815f6b42988b170d443
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28150.json` 1019e4babe3cd2f041a6247f45598f2e3875d2950bf295bff9410971e05b5f38
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28151.json` b082b6907efb577e41369891e4393e55af193eccdf59cb7ebe7e96275d076f31
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28152.json` 3773cc13160f787acb3be3ea0d6533ffbd90624796ab2e96da81000d7247bd29
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28153.json` 2ab4640877f4e59192ff5aa152fdb3367f18dc0297f7aa049021e4b3c1429e79
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28154.json` 1d7ac362f3752679221170f8a4757e8145fa17f6f0c0aaf71575f09fcdf82b71
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28155.json` 590b6623bf2be59a6b8cd55f04054fa36ce3b0b524e5e36b4a28bd2720ae4612
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28156.json` 577f7ee34d79b2d03e34922e513e36796ae24e7fe399ca4be157594328deeb66
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28157.json` ca8a24a66e0d5755fce8dc8c9f30469752912e3a372e40784ffffe8924445cf5
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28158.json` 3cf8a8975fa5386dfabe85e9f3ca97199bfeb6a4d6afc73efdcbd5932eca9a3c
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28159.json` 6c45e1e67bfebacbc2afdf5197be42b978a02ffd2b336fde0227c33f7df44dae
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28160.json` a2cc4b07bc2a8cf8b9b429c9429095e1d2d61ccaa07f3bac29c86f3dad78f86c
- `experiments/E9_scored_g4/pilot_r3/logs/HEAD_at_launch.txt` 7b90d9253d678a8cc7c9cc5a269e419789599856bc336586f1d791650a3c673a
- `experiments/E9_scored_g4/pilot_r3/logs/start2.log` f2708d64d70a88001e5219898dd5bf85c198128d9fb7600049f85f9ed6628b67
- `experiments/E9_scored_g4/pilot_r3/logs/start3.log` e20ae8e9e9b6c8ffff15d191f9975ae029249259be0242752e7b4c84ace52dc5
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28163.json` db531852cd6926975c08ad512987552170e0940e49855d6421f15033daabbe29
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28164.json` a6717030009a05c34776777f7e3134c4f27e77f8362edf821dd8aeaa98e08d0f
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28165.json` b6b248c861a829eef707e1c864d9ded18ab02a0d5d4c468c65cd129264b3065d
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28166.json` 6b29c1111972b7e82eda0af4ab91cb792c07bd02bec1d526794f74800cc06cdf
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28167.json` 6607ceacb2909ec53103506ebce3239d9379cfb43bda4e8dc0020b7f59d6fa11
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28168.json` 0b2e4b742b67667a94927623a26ebd552d37624872ae7253f5c9fa282451b1a4
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28169.json` a288e4f2712e97c49f809c126beec92a925120b457a4c3abd0c75fbda569c95c
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28170.json` 530bd526cb69826df8f1e25bcf7bb9c9bbbdefd93899ac58e69c0ad84f465164
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28171.json` e00d0f89460aee82f26fb6bfa9e0364ba21c1f2ac45667a83f41c49d57f9bea7
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28172.json` 98060a24f8cc9d04f3251bb40a69860d152fae19203d4e74b325b88fe8ebed0f
- `g4-decision-audit: docs/AUDIT_SECOND_OPINION_2026-12-24.md` 492a48f76bf52d8584f25cb89c287fb1d1c623825ae93e77079a3043ec1d9196
- `g5-plan-from-camera: experiments/D61_g6_long_plans/results/joint_speed_study_2026-12-24.json` 05937e10027d66d8f10b1db10a6e7960bb6361ed4cc8616e43a72626e120af9e
- `g4-post-pr3-plan: docs/ROWS_AFTER_PR3_DRAFT.md` f337029d50da603c620de2b4517f3190d2ede95187feff3aeab9ec7e5d63086d
- `g4-post-pr3-plan: experiments/D58_pr3_rca/PR3_CRASH_EXCEPTION_BEFORE_READING.md` b7d6da830ef60a157b94171c0c6cb20d98f50adfe556b75e16efb36f94bb140e
- `g4-post-pr3-plan: experiments/D58_pr3_rca/PR3_V8_CAUSE.json` 77ed83dd75f68a48c241f748f8751135bc9af5ce68eada75c375267a7b8c0c0e
- `g4-post-pr3-plan: experiments/D58_pr3_rca/results/pr3_pilot_final_v8_readings.json` f64a03251576b7ffd149cfda24f7c37fec741faa73f8595b09a361072cf87079
- `g4-post-pr3-plan: experiments/D58_pr3_rca/results/pr3_pilot_final_v8_readings_ruled.json` b91c9e7f5517a28a148047e9fd09548fa60baf62c713cac2bba607ee08abfcc4
- `g4-pr3-independent-look: experiments/D58_pr3_rca/PR3_INDEPENDENT_LOOK_2026-12-24.md` 3afecbd44377da5d2f8c55486a792f91e2280905e49960908bb22d9917acebf9
- `g4-pr3-independent-look: experiments/D58_pr3_rca/RELEASE_CHECK_RISK_2026-12-24.md` c403e1f4f6d0db4b9149228569249e252abd9aa24eb7c4b9308ea7beab6a0cfd
