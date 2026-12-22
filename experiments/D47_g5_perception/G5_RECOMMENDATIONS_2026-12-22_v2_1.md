# G5 recommendations, version 2.1 (2026-12-22; G5 NOT STARTED; NOT IN FORCE)

Branch `g5-perception-kickoff`. This file replaces `G5_RECOMMENDATIONS_2026-12-22_v2.md` (kept unchanged) after
`REVIEW2_G5_DRAFT_V2.md`. The rules are in `PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md`.

- **Use only the rows of this file.** Seven rows are unchanged and keep their source pointer to version 2. Eleven are changed,
  with the reviewer's wording; they point to this file.
- **Approval (`FACT`):** P-214 (`docs/DECISION_LOG.md:293` on `main`). The coordinator records the rows; `P-2xx` is a number
  placeholder.
- The coordinator's answers of 2026-12-22 are used: (a) hours accepted in principle, fresh estimate before S7; (b) a failed slip
  detection leaves G5 open; (c) gate item 4 needs a planner that uses the camera reading. If one is withdrawn, G5-11, G5-13,
  G5-16 and G5-17 must be reworded.
- Nothing was rendered or simulated for this file.

## G5-1: Camera noise model

Unchanged ("as written" in review 2).

```text
| P-2xx | **G5-1: camera noise model (draft v2, not in force)** The G5 design camera is the EMVA 1288 "nominal" colour sensor of `sensor_noise.py` (RGGB, bilinear demosaic, 0 dB, 0.5 px blur), used in development, S2 and the main cells of S8a. 0 confident-wrong at this level is part of H1. The pessimistic level is reported as a known failure (development: 0/78 single view, 0/66 two views). Blur 0.5 px and offset 1 DN are assumptions, not data-sheet values. Estimator constants match this simulated sensor. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-1, branch `g5-perception-kickoff`, commit `a61a8ac9`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-2: Estimator version and camera faults

Changed (N2). The limit now counts only states where the fault can occur.

```text
| P-2xx | **G5-2: estimator selection and camera-fault line (draft v2.1, not in force)** Fixed before the step-15b final check: the base configuration is `evaluate_noise.CFG15B` if that check reads SUCCESS exactly as `STEP15B_PROTOCOL.md` B4 (pushed in `3f7b8ff`) defines it, otherwise `CFG14`. One further development step (16) may change the alias test only, under a protocol pushed before any run and without more missed bumps; nothing else about the reading changes before S2. Camera faults on unperturbed cameras are reported by kind. Line for alias faults: one-sided 95 % upper bound <= 6.2 % of states with a cube pose offset: at most 2 of 105 in S2 and 4 of 165 in S8a; the rate on all states is reported. The limit comes from the need to lose at most about one camera image in 124, i.e. one per tour. All 3 development faults were in offset states (3 of 15 readings), so the line fails today and step 16 must work first. This replaces the draft-v0 line of 0 faults and was set after those faults were seen. With CFG15B the line covers all fault kinds; with CFG14 `poor_alignment` faults are reported as a missed target. Original step-13 targets still missed: T4 (pessimistic 0/78 vs >= 15/78), T5 (2, 2, 3 faults per seed vs <= 2), T3 single view (25/78 vs >= 29/78). Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-2, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-3: Rule for "never confidently wrong"

Changed (N9). The minimum of 300 made H1 impossible in S8b.

```text
| P-2xx | **G5-3: H1 rule and list size (gate reading; draft v2.1, not in force)** The unit is a distinct posed state; noise seeds, views and controls are not extra units. S2 and S8a pass H1 only with 0 confident-wrong states and >= 300 reported states (exact one-sided 95 % bound <= 1.0 % for the registered mixture). The 300 are counted on the 420 main states; a wrong state in any cell fails H1. No pooling across stages; per-condition bounds are reported. This is easier than the D52 rule of 300 per cell, and allows 120 of 420 UNKNOWN (the register's plan allowed 60 of 360). The size 420 uses the lower bound 0.77 of 21/22 development states, which were used for tuning; with 360 states P(>= 300 reported) would be 0.002 at 0.77. Fewer than 300 reported = UNDERPOWERED, not passed. S8b needs 0 wrong KNOWN readings; no minimum number applies. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-3, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-4: Bright light

Unchanged ("as written" in review 2).

```text
| P-2xx | **G5-4: light conditions (draft v2, not in force)** Clean, light_shade, pose_jitter and bright have equal numbers of states (105 each). The first three form the non-bright cell (315), on which H2 is judged. Bright is its own cell: it counts in H1, is reported with an exact interval and has no H2 line. Two-view development evidence for bright light is 5 of 5 states; single view 0 of 24 readings at nominal; the split was kept after these results were seen. A claim names bright light only with >= 59 reported bright states. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-4, branch `g5-perception-kickoff`, commit `a61a8ac9`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-5: Usefulness line

Unchanged ("as written" in review 2).

```text
| P-2xx | **G5-5: usefulness line H2 (draft v2, not in force)** H2 is judged on the fused reading of two views separated by one commanded reorientation, on non-bright states: exact two-sided 95 % lower bound >= 0.80 (267 of 315). The claim says "two views". This replaces the single-view line of draft v0. The line was set after seeing the development results at nominal: single view 25/78, two views 63/66 (21 of 22 states; 16 of 17 non-bright), with view 2 at view 1's exposure. The earlier single-view line (lower bound >= 0.50) is still reported as met or missed. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-5, branch `g5-perception-kickoff`, commit `a61a8ac9`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-6: First reading UNKNOWN

Unchanged ("as written" in review 2).

```text
| P-2xx | **G5-6: state acquisition in a camera-gated tour (control rule; draft v2, not in force)** If the first camera reading is not KNOWN, the robot performs one commanded reorientation from the G4 allowed set before the first planned turn and uses the fused reading; if that is not KNOWN, SAFE_STOP with state UNKNOWN. The declared start state is never used in place of a reading. The declared start state is also not an input to the monitor's expected belief; D54 uses it today and must be changed and tested with a wrong declared start. This is the only robot motion added for perception. The specific reorientation is fixed after the G4 sign-off. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-6, branch `g5-perception-kickoff`, commit `a61a8ac9`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-7: Seed blocks

Unchanged ("as written" in review 2).

```text
| P-2xx | **G5-7: G5 seed blocks (draft v2, not in force)** 54000-55999 is reserved for G5 static stages, draw = seed: 54000-54499 S2; 54500-54999 S2 second attempt (only after a failed S2 and an RCA); 55000-55699 S8a held-out; 55700-55899 S4; 55900-55999 G5 reserve. Checked 2026-12-22 with the D49 registry (0 overlaps) and all branch heads (9 number matches, none a seed); re-checked at the freeze. 34700-34739 is recorded as used G5 development (D47 step 9), never scored. Tour seeds for S7/S8b are assigned after the G4 sign-off. The D49 seed-audit registry gets matching rows. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-7, branch `g5-perception-kickoff`, commit `a61a8ac9`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-8: Tour recording and arm-B postures

Changed (N14). Names the PR3 report. Amends P-202 (1).

```text
| P-2xx | **G5-8: G5 development recording (amends P-202 (1); draft v2.1, not in force)** The G5 recorded-tour work uses the c1 tour s28158 (D50 recorder, `e67d2a63`) instead of the straddle tour 28146 that P-202 (1) names. s28158 is a PR2 tour that passed, starts from a solved cube and is used development data. It is recorded after PR3 has ended and its D36 report (`pr3_pilot_final`) is written, as one MuJoCo job. Arm-B postures for posed states come from recorded c1 tours, and reports state from how many; S2 may use the three development postures as a labelled fallback, S8a may not. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-8, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-9: Rig and reading settings

Unchanged ("as written" in review 2).

```text
| P-2xx | **G5-9: rig and reading settings (draft v2, not in force)** Four fixed 640 x 480 cameras (three rig cameras and low_az30_el15); wrist cameras only as an ablation; auto-exposure metered at every observation; edge alias check (ALIAS10, subject to G5-2); `fusion.fuse` with min_overlap 9 and min_support 2; numpy only (OpenCV needs its own decision); calibration tolerance for reading, per camera: 0.25 deg across the optical axis, 0.5 deg roll, 1 mm, 2 px principal point, 0.5 % focal length; in bump cells wrong facelets are counted over the whole reading; the scored run uses a WSL-git clone at the freeze commit. Metering at view 2 has not been tested at nominal; step 10 reused view 1's exposure. That test is required before S2. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-9, branch `g5-perception-kickoff`, commit `a61a8ac9`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-10: Gating, recovery and clean tours

Changed (N4). A handoff can no longer clear a slip flag.

```text
| P-2xx | **G5-10: camera gating and recovery (control rule; draft v2.1, not in force)** The runtime monitor uses D54 rules M1-M6: a contradiction needs a second view with different images, abstentions defer to the next check point, no turn starts on an unconfirmed belief, REOBSERVE never means a re-render. D54's exception (a contradiction first seen at the pre-turn point lets that turn run) is switched off: `evidence_only_contradiction_blocks_turn=True`. A pending slip flag forbids a handoff or regrasp; it is confirmed within the same grasp or ends in SAFE_STOP. Recovery is tier 1 (SAFE_STOP); "recovery/stop behavior" in the G5 gate is read as stop, and reports say so. A camera safe stop or a final label UNCONFIRMED fails a clean tour; an UNCONFIRMED end without a stop is a missed fault. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-10, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-11: Runtime inputs and fault attribution

Changed (answer (b), N11). Amends P-181 R1.

```text
| P-2xx | **G5-11: runtime inputs and fault attribution for G5 runs (amends P-181 R1, "robot signals only", for G5 tours only; draft v2.1, not in force)** The G5 camera software, monitor, solver and planner may read robot signals, camera images with exposure factor and declared pixel format, the calibration file made from images, commanded actions planned from their own reading, and kinematics of the robot's own geometry; never cube poses, oracle readings, labels, the declared start state, hidden turns, the recolouring X, or the sensor level or noise seed of a frame (the estimator holds fixed design-camera constants). G4 robot-signal stops stay active and every record names the channel. Missed rotation, over-rotation, partial rotation, slip in arm A's grip, wrong layer and pose ambiguity must be caught on the camera record; camera fault and drop may be stopped by either channel. No channel has been tested on slip in arm A's grip, and G4 has no rule for it. If the camera slip test of G5-17 fails, the gate item is not met and G5 stays open; the claim is not narrowed. The turn oracle and per-move checks stay audit only, as in P-181. Camera-only outcomes are reported for all faults. Takes effect after the G4 sign-off. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-11, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-12: Post-turn verification

Changed (N8). A count instead of a rounded rate.

```text
| P-2xx | **G5-12: post-turn verification (control rule; draft v2.1, not in force)** `layer_offsets` gates at the post-turn point at 3 degrees and is evidence only at other phase ends. H3: 0 wrong outcomes accepted; faulted turns detected with an exact one-sided 95 % lower bound >= 90 %, counted by state; layers >= 10 degrees off never KNOWN; 0 false contradictions on at least 106 correct turns (bound <= 2.8 %). Pre-turn beliefs come from the estimator's own KNOWN readings; results with label-derived beliefs are reported separately. S8a has its own turned and misaligned states. At nominal the layer test flagged 19 of 24 development cases. `post_turn_test` has not been run under the sensor model and must be, on development states, before S2. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-12, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-13: Compute caps

Changed (answer (a)). Hours corrected.

```text
| P-2xx | **G5-13: G5 compute caps (draft v2.1, not in force)** Caps: S2 12 h, S8a 16 h, S1-S5 together 48 h, one MuJoCo process, start with >= 5 GB available, S3 in processes of at most 60 renders; S7 and S8b: about 105-139 machine-hours accepted in principle by the user on 2026-12-22, without replacement tours, second plans and camera time (with the last two about 115-151; up to 24 replacement tours add 53-70); a fresh estimate with these goes to the user before S7 starts. Perception cost is reported without a pass line (the draft v0 line of 5 % is dropped: estimate 3.2-5.0 %, not part of the gate). No G5 render runs during PR3 (P-218 (2)) or beside a scored G4 run. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-13, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-14: Held-out test

Changed (N5, N13).

```text
| P-2xx | **G5-14: held-out test of G5 (gate reading; draft v2.1, not in force)** G5 passes only if S1, S6, S8a (static) and S8b (closed loop) all pass; S8a and S8b run once. S8a = 420 new states inside the development ranges + four held-out groups of 60: scene appearance (lights 0.4-0.6 or 1.7-2.0 x, headlight 0.4-0.6 or 1.6-1.8 x, tint 8-12 %, direction 20-35 degrees, sticker colour 8 %); cube pose (1.5-3 mm and 2-4 degrees); camera placement (every camera moved 2 to 5 degrees and 2 to 5 %, calibrated by the S1 routine); sensor (white-balance error 10-15 %, corner darkening 20-30 %, offset 5 DN; effects never simulated in development; values are assumptions to be source-checked before the freeze). Each group needs 0 confident-wrong and >= 37 of 60 states identified from two views (one-sided 95 % lower bound > 0.50), so UNKNOWN cannot pass. S8b runs under registered held-out appearance, placement and sensor draws; its cube start offset stays within G4's verified +-1 mm / +-1 degree. S8b does not extend the cube pose; stopping under held-out pose is tested on turned and slipped states built on the held-out pose group of S8a (30 faulted and 30 correct turns, 30 harmful and 30 allowed slips; lines: 0 faulted accepted, >= 20 correct continued, >= 28 harmful flagged, >= 20 allowed continued). It needs 0 wrong KNOWN readings and the completion line of G5-16. 2 px blur is no longer a held-out axis; calibration error enters through the S1 routine. Nobody renders these settings before S8a. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-14, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-15: Colour interface

Unchanged ("as written" in review 2).

```text
| P-2xx | **G5-15: G5 to G6 colour interface (control rule; draft v2, not in force)** Cameras read the physical colour state P. This supersedes `S3_DYNAMIC_READING_DESIGN.md` §5 items 1-6 where they assume painted stickers. Rules U1-U3 of `perception.g6_adapter` apply; UNKNOWN stops the solve. X comes from the harness, so a recoloured solve does not show that the scramble was read by camera (see P-202 (3), G-31), and X stays forbidden to G5 runtime code. X * P is computed on the verdict side only; `g6_adapter.recoloured_logical_state` is verdict-side code. G5's own tours use no recolouring. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-15, branch `g5-perception-kickoff`, commit `a61a8ac9`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-16: A planner that uses the camera state, and a completion line

Changed (answer (c), N1, N6, N12).

```text
| P-2xx | **G5-16: camera-planned tours and completion line (gate reading; draft v2.1, not in force)** Each S7/S8b tour starts with three registered turns that the robot executes while the camera software is off and is not told them. The cube is then read; solver and planner work from the KNOWN reading only and the arms execute the solution. An offline test on 60 readings of posed states three turns from solved (seeds 55900-55969, from the G5 reserve; at least 37 KNOWN) checks that each solution solves the label state, that another state's images change the plan and that corrupted simulator truth does not. S8b has at least 12 clean and 24 fault tours (CF1-CF8, three each) under held-out conditions; at least 10 of 12 clean tours must be completed, whatever the cause of a non-completion (one-sided 95 % lower bound > 0.50); 0 missed faults; 0 wrong KNOWN readings. The verdict code must fail an always-stop and an always-continue dummy. This replaces the draft-v0 line "95 % KNOWN by tour end", which was never tested. The executor change (two plans in one run, camera hook) is a new revision of G4-frozen `seq_tour.py` after the G4 sign-off; without it gate item 4 is not met and G5 stays open; the monitor alone does not satisfy it. A fault without three injected tours makes S8b INCOMPLETE. The solver is called with a length cap raised from 0 to 6. A system that completes only 70 % of clean tours passes the completion line with probability 0.25; reports say so. This is not a G6 solve. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-16, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-17: Calibration from images, pose limit and slip test

Changed (N3, N8, N10, answer (b)).

```text
| P-2xx | **G5-17: image-based calibration, pose accuracy and slip test (draft v2.1, not in force)** Cameras are calibrated from their own images of a target held by arm A plus joint angles (stage S1), also for the moved cameras of S8a and S8b; the target's position in the gripper is estimated in the same fit. The simulator's camera definition is used for scoring only, and there is no fallback to it. Pose line (S8a, 165 states with a pose offset): largest displacement of any of the cube's 8 corners, position and rotation error together, <= 0.7 mm, one-sided 95 % lower bound >= 90 % of states (156 of 165); with arm B's 1.3 mm the worst case is 2.0 mm. Slip test: change of the cube pose relative to the holding gripper within one grasp, flagged above 1.5 mm or 3 degrees; harmful slips (>= 2 mm or >= 4 degrees) flagged with lower bound >= 90 % (114 of 120), 0 false flags on 120 allowed slips (<= 1 mm and <= 2 degrees). The limits come from the +-2 mm grasp tolerance (P-106), arm B's 1.3 mm grasp error and the G4 per-move limits; they were written after the development result "0.3 mm, bias -1.25 and +1.0 degrees about two axes" was known. None of this exists yet: S1 routine, unbiased pose, slip test and a CF4 injection that really slips (halving the grip to 10 N did not) are open work. If S1 fails, gate item 1 is not met. If the pose or slip line fails, G5 stays open. P-106 did not test rotation errors, and G5 aims no grasp with the camera pose. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-17, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## G5-18: Order of the open development work

Changed (review 2 §5): S1, pose, slip and the slip injection come before S2.

```text
| P-2xx | **G5-18: development order before S2 (draft v2.1, not in force)** Before S2 starts: S1 calibration, whose output S2 uses; the pose estimator; the slip test; a CF4 injection that slips; the step-15b final check; step 16 (alias test); metered view 2, the post-turn test and the layer test at the nominal sensor on development states. Development may render the registered development seeds 34722-34739. Work without MuJoCo may start now: D54 changes (belief from the first reading, exception off, dummy monitors), D52 changes (cells, lines, streams), white balance and vignetting in the sensor model, S1 fitting code. Everything that loads MuJoCo waits for the end of PR3 (P-218 (2)). Planner, compiler and executor changes follow the G4 sign-off, with proof that the controller output is unchanged when the camera hook is off. Each step pushes its protocol before its first run and reports negative results. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` G5-18, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## What waits

The order of the work and what each item needs are in v2.1 §10. In short: code without MuJoCo now; short runs that can stop the
project after PR3; S2 to S5 after them; executor work, S7 and S8b after the G4 sign-off. If PR3 fails, the G4 scope returns to
the user (P-210 (2)) and everything on tours waits.
