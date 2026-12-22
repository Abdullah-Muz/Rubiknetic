# G5 recommendations, version 2 (2026-12-22; G5 NOT STARTED; NOT IN FORCE)

Branch `g5-perception-kickoff`. This file replaces `G5_RECOMMENDATIONS_2026-12-22.md` (kept unchanged) after
`REVIEW_G5_DRAFT_V1.md`. The rules are written into `PHASE_5_G5_PREREGISTRATION_DRAFT_v2.md` ("v2").

- **Use only the rows of this file.** The rows of the first version should not be recorded.
- **Approval (`FACT`):** P-214 (`docs/DECISION_LOG.md:293` on `main`). The coordinator records the rows; `P-2xx` is a number
  placeholder.
- Each row stands alone: it names its source file, branch and commit, says if it amends an approved row, and says if it
  replaces an earlier line after results were seen.
- Options and evidence for G5-1 to G5-15 are in the first version unless they changed here.
- Rows G5-16 to G5-18 are new. They answer the high findings and are my wording, not yet reviewed.
- Nothing was rendered or simulated for this file.

## 1. The 15 reviewed rows

### G5-1: Camera noise model

- **Recommendation:** unchanged, with the reviewer's addition.

```text
| P-2xx | **G5-1: camera noise model (draft v2, not in force)** The G5 design camera is the EMVA 1288 "nominal" colour sensor of `sensor_noise.py` (RGGB, bilinear demosaic, 0 dB, 0.5 px blur), used in development, S2 and the main cells of S8a. 0 confident-wrong at this level is part of H1. The pessimistic level is reported as a known failure (development: 0/78 single view, 0/66 two views). Blur 0.5 px and offset 1 DN are assumptions, not data-sheet values. Estimator constants match this simulated sensor. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-1, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-2: Estimator version and camera faults

- **Recommendation:** the rule for step 15b or 14 stays. The camera-fault line of 0 is replaced by a rate limit, and one
  development step on the alias test is added.
- **Difference from the reviewer's 2 % of images:** the limit is 6.2 % of states, about 0.8 % of images. It comes from a
  need (at most about one lost camera per tour), it counts independent units, and it is stricter. At the development rate
  it would be missed more often than not, so the alias problem must be fixed first.

```text
| P-2xx | **G5-2: estimator selection and camera-fault line (draft v2, not in force)** Fixed before the step-15b final check: the base configuration is `evaluate_noise.CFG15B` if that check reads SUCCESS exactly as `STEP15B_PROTOCOL.md` B4 (pushed in `3f7b8ff`) defines it, otherwise `CFG14`. One further development step (16) may change the alias test only, under a protocol pushed before any run and without more missed bumps; nothing else about the reading changes before S2. Camera faults on unperturbed cameras are reported by kind. Line for alias faults: one-sided 95 % upper bound <= 6.2 % of states (at most 17 of 420), from the need to lose at most about one camera image in 124, i.e. one per tour. This replaces the draft-v0 line of 0 faults and was set after 3 alias faults in 528 development images at nominal (2 of 22 states) were seen. With CFG15B the line covers all fault kinds; with CFG14 `poor_alignment` faults are reported as a missed target. Original step-13 targets still missed: T4 (pessimistic 0/78 vs >= 15/78), T5 (2, 2, 3 faults per seed vs <= 2), T3 single view (25/78 vs >= 29/78). Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-2, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-3: Rule for "never confidently wrong"

- **Recommendation:** unchanged, with the reviewer's additions and corrected figures.

```text
| P-2xx | **G5-3: H1 rule and list size (gate reading; draft v2, not in force)** The unit is a distinct posed state; noise seeds, views and controls are not extra units. A stage passes H1 only with 0 confident-wrong states and >= 300 reported states (exact one-sided 95 % bound <= 1.0 % for the registered mixture). The 300 are counted on the 420 main states; a wrong state in any cell fails H1. No pooling across stages; per-condition bounds are reported. This is easier than the D52 rule of 300 per cell, and allows 120 of 420 UNKNOWN (the register's plan allowed 60 of 360). The size 420 uses the lower bound 0.77 of 21/22 development states, which were used for tuning; with 360 states P(>= 300 reported) would be 0.002 at 0.77. Fewer than 300 reported = UNDERPOWERED, not passed. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-3, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-4: Bright light

- **Recommendation:** unchanged, with the reviewer's addition.

```text
| P-2xx | **G5-4: light conditions (draft v2, not in force)** Clean, light_shade, pose_jitter and bright have equal numbers of states (105 each). The first three form the non-bright cell (315), on which H2 is judged. Bright is its own cell: it counts in H1, is reported with an exact interval and has no H2 line. Two-view development evidence for bright light is 5 of 5 states; single view 0 of 24 readings at nominal; the split was kept after these results were seen. A claim names bright light only with >= 59 reported bright states. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-4, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-5: Usefulness line

- **Recommendation:** unchanged line, with the reviewer's disclosure.

```text
| P-2xx | **G5-5: usefulness line H2 (draft v2, not in force)** H2 is judged on the fused reading of two views separated by one commanded reorientation, on non-bright states: exact two-sided 95 % lower bound >= 0.80 (267 of 315). The claim says "two views". This replaces the single-view line of draft v0. The line was set after seeing the development results at nominal: single view 25/78, two views 63/66 (21 of 22 states; 16 of 17 non-bright), with view 2 at view 1's exposure. The earlier single-view line (lower bound >= 0.50) is still reported as met or missed. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-5, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-6: First reading UNKNOWN

- **Recommendation:** unchanged, with the reviewer's addition.

```text
| P-2xx | **G5-6: state acquisition in a camera-gated tour (control rule; draft v2, not in force)** If the first camera reading is not KNOWN, the robot performs one commanded reorientation from the G4 allowed set before the first planned turn and uses the fused reading; if that is not KNOWN, SAFE_STOP with state UNKNOWN. The declared start state is never used in place of a reading. The declared start state is also not an input to the monitor's expected belief; D54 uses it today and must be changed and tested with a wrong declared start. This is the only robot motion added for perception. The specific reorientation is fixed after the G4 sign-off. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-6, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-7: Seed blocks

- **Recommendation:** as reviewed ("as written"); only the source pointer changes. S8a now needs 660 + 33 seeds, which
  still fits its sub-block.

```text
| P-2xx | **G5-7: G5 seed blocks (draft v2, not in force)** 54000-55999 is reserved for G5 static stages, draw = seed: 54000-54499 S2; 54500-54999 S2 second attempt (only after a failed S2 and an RCA); 55000-55699 S8a held-out; 55700-55899 S4; 55900-55999 G5 reserve. Checked 2026-12-22 with the D49 registry (0 overlaps) and all branch heads (9 number matches, none a seed); re-checked at the freeze. 34700-34739 is recorded as used G5 development (D47 step 9), never scored. Tour seeds for S7/S8b are assigned after the G4 sign-off. The D49 seed-audit registry gets matching rows. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-7, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-8: Tour recording and arm-B postures

- **Recommendation:** unchanged, with the reviewer's addition. The row amends P-202 (1).

```text
| P-2xx | **G5-8: G5 development recording (amends P-202 (1); draft v2, not in force)** The G5 recorded-tour work uses the c1 tour s28158 (D50 recorder, `e67d2a63`) instead of the straddle tour 28146 that P-202 (1) names. s28158 is a PR2 tour that passed, starts from a solved cube and is used development data. As in P-202 (1), it is recorded after the D36 report; it also waits for PR3 and runs as one MuJoCo job. Arm-B postures for posed states come from recorded c1 tours, and reports state from how many; S2 may use the three development postures as a labelled fallback, S8a may not. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-8, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-9: Rig and reading settings

- **Recommendation:** unchanged, with the reviewer's changes. My earlier reason, that every step 12-15 result used these
  settings, was wrong for view 2.

```text
| P-2xx | **G5-9: rig and reading settings (draft v2, not in force)** Four fixed 640 x 480 cameras (three rig cameras and low_az30_el15); wrist cameras only as an ablation; auto-exposure metered at every observation; edge alias check (ALIAS10, subject to G5-2); `fusion.fuse` with min_overlap 9 and min_support 2; numpy only (OpenCV needs its own decision); calibration tolerance for reading, per camera: 0.25 deg across the optical axis, 0.5 deg roll, 1 mm, 2 px principal point, 0.5 % focal length; in bump cells wrong facelets are counted over the whole reading; the scored run uses a WSL-git clone at the freeze commit. Metering at view 2 has not been tested at nominal; step 10 reused view 1's exposure. That test is required before S2. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-9, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-10: Gating, recovery and clean tours

- **Recommendation:** unchanged, with the reviewer's addition.

```text
| P-2xx | **G5-10: camera gating and recovery (control rule; draft v2, not in force)** The runtime monitor uses D54 rules M1-M6: a contradiction needs a second view with different images, abstentions defer to the next check point, no turn starts on an unconfirmed belief, REOBSERVE never means a re-render. D54's exception (a contradiction first seen at the pre-turn point lets that turn run) is switched off: `evidence_only_contradiction_blocks_turn=True`. Recovery is tier 1 (SAFE_STOP); "recovery/stop behavior" in the G5 gate is read as stop, and reports say so. A camera safe stop or a final label UNCONFIRMED fails a clean tour; an UNCONFIRMED end without a stop is a missed fault. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-10, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-11: Runtime inputs and fault attribution

- **Recommendation:** the reviewer's input list, with a stricter fault rule. The reviewer's wording lets slip and partial
  rotation be stopped by either channel. v2 plans a camera slip test (G5-17), so both must be caught on the camera record.
- **If that test fails:** the gate item is not met. Falling back to robot signals would need a new decision.

```text
| P-2xx | **G5-11: runtime inputs and fault attribution for G5 runs (amends P-181 R1, "robot signals only", for G5 tours only; draft v2, not in force)** G5 controllers may read robot signals, camera images with exposure factor and declared pixel format, the calibration file made from images, commanded actions planned from their own reading, and kinematics of the robot's own geometry; never cube poses, oracle readings, labels, the declared start state, hidden turns, the recolouring X, or the sensor level or noise seed of a frame (the estimator holds fixed design-camera constants). G4 robot-signal stops stay active and every record names the channel. Missed rotation, over-rotation, partial rotation, slip in arm A's grip, wrong layer and pose ambiguity must be caught on the camera record; camera fault and drop may be stopped by either channel. No channel has been tested on slip in arm A's grip, and G4 has no rule for it. If the camera slip test of G5-17 fails, the gate item is not met; a narrower G5 would need its own decision, and every statement would then say "slip not detected by camera". Camera-only outcomes are reported for all faults. Takes effect after the G4 sign-off. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-11, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-12: Post-turn verification

- **Recommendation:** unchanged, with the reviewer's additions and a limit on false contradictions.

```text
| P-2xx | **G5-12: post-turn verification (control rule; draft v2, not in force)** `layer_offsets` gates at the post-turn point at 3 degrees and is evidence only at other phase ends. H3: 0 wrong outcomes accepted; faulted turns detected with an exact one-sided 95 % lower bound >= 90 %, counted by state; layers >= 10 degrees off never KNOWN; on >= 105 correct turns the upper bound of false contradictions is <= 2.8 % (the rate at which half of clean tours would still finish at 24.1 checks). Pre-turn beliefs come from the estimator's own KNOWN readings; results with label-derived beliefs are reported separately. S8a has its own turned and misaligned states. At nominal the layer test flagged 19 of 24 development cases. `post_turn_test` has not been run under the sensor model and must be, on development states, before S2. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-12, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-13: Compute caps

- **Recommendation:** as reviewed ("as written"); only the source pointer changes. S8a with its calibrations is now about
  7-10 h, still inside its cap. S7 and S8b (about 105-139 h together) are not covered.

```text
| P-2xx | **G5-13: G5 compute caps (draft v2, not in force)** Caps: S2 12 h, S8a 16 h, S1-S5 together 48 h, one MuJoCo process, start with >= 5 GB available, S3 in processes of at most 60 renders; S7/S8b sized after S7. Perception cost is reported without a pass line (the draft v0 line of 5 % is dropped: estimate 3.2-5.0 %, not part of the gate). No G5 render runs during PR3 (P-218 (2)) or beside a scored G4 run. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-13, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-14: Held-out test

- **Recommendation:** the reviewer's structure, made stricter. Each group needs 37 of 60 identified instead of 10 of 40
  reported. The sensor setting is replaced by effects development never simulated. Headlight and sticker colour return.

```text
| P-2xx | **G5-14: held-out test of G5 (gate reading; draft v2, not in force)** G5 passes only if S8a (static) and S8b (closed loop) both pass, each run once. S8a = 420 new states inside the development ranges + four held-out groups of 60: scene appearance (lights 0.4-0.6 or 1.7-2.0 x, headlight 0.4-0.6 or 1.6-1.8 x, tint 8-12 %, direction 20-35 degrees, sticker colour 8 %); cube pose (1.5-3 mm and 2-4 degrees); camera placement (every camera moved 2 to 5 degrees and 2 to 5 %, calibrated by the S1 routine); sensor (white-balance error 10-15 %, corner darkening 20-30 %, offset 5 DN; effects never simulated in development; values are assumptions to be source-checked before the freeze). Each group needs 0 confident-wrong and >= 37 of 60 states identified from two views (one-sided 95 % lower bound > 0.50), so UNKNOWN cannot pass. S8b runs under registered held-out appearance, placement and sensor draws; its cube start offset stays within G4's verified +-1 mm / +-1 degree. It needs 0 wrong KNOWN readings and the completion line of G5-16. 2 px blur is no longer a held-out axis; calibration error enters through the S1 routine. Nobody renders these settings before S8a. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-14, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-15: Colour interface

- **Recommendation:** the reviewer's wording, plus where X may exist in code.

```text
| P-2xx | **G5-15: G5 to G6 colour interface (control rule; draft v2, not in force)** Cameras read the physical colour state P. This supersedes `S3_DYNAMIC_READING_DESIGN.md` §5 items 1-6 where they assume painted stickers. Rules U1-U3 of `perception.g6_adapter` apply; UNKNOWN stops the solve. X comes from the harness, so a recoloured solve does not show that the scramble was read by camera (see P-202 (3), G-31), and X stays forbidden to G5 runtime code. X * P is computed on the verdict side only; `g6_adapter.recoloured_logical_state` is verdict-side code. G5's own tours use no recolouring. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-15, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## 2. New rows

### G5-16: A planner that uses the camera state, and a completion line

- **Options:** a) show gate item 4 for the monitor only; b) an offline planning test; c) b plus tours that scramble the cube
  by hidden robot turns, read it, and plan from the reading.
- **Recommendation: c.** Without the executor change, a) is a question for the user, not a pass.
- **Reason:** gate item 4 names a "final perception-based planner". The scramble is made by contact, so no posed or
  recoloured start is needed. The tour stays at six turns. A minimum of 10 of 12 completed clean tours makes an
  always-stopping system fail.
- **Waits:** the executor change needs the G4 sign-off.

```text
| P-2xx | **G5-16: camera-planned tours and completion line (gate reading; draft v2, not in force)** Each S7/S8b tour starts with three registered turns that the robot executes while the camera software is off and is not told them. The cube is then read; solver and planner work from the KNOWN reading only and the arms execute the solution. An offline test on 60 S2 readings checks that another state's images change the plan and that corrupted simulator truth does not. S8b has at least 12 clean and 24 fault tours (CF1-CF8, three each) under held-out conditions; at least 10 of 12 clean tours must be completed, whatever the cause of a non-completion (one-sided 95 % lower bound > 0.50); 0 missed faults; 0 wrong KNOWN readings. The verdict code must fail an always-stop and an always-continue dummy. This replaces the draft-v0 line "95 % KNOWN by tour end", which was never tested. The executor change (two plans in one run, camera hook) is a new revision of G4-frozen `seq_tour.py` after the G4 sign-off; without it gate item 4 is shown for the monitor only and goes to the user as a gate-reading question. This is not a G6 solve. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-16, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-17: Calibration from images, pose limit and slip test

- **Options:** a) keep the simulator's camera definition and pose as an input, and narrow the claim; b) estimate both from
  images, with limits from the grasp tolerance.
- **Recommendation: b,** with no fallback.
- **Reason:** the gate names calibration, pose and slip. The one-layer grasp was verified to ±2 mm (P-106) and arm B's own
  error reaches 1.3 mm, which leaves 0.7 mm for the camera pose. The slip limits use the G4 per-move limits (1 mm, 2°)
  and the ±2 mm band.
- **Known risk (`DEV`):** the existing 6-DoF refinement has a bias of about 1°. The limits do not change if it is missed.

```text
| P-2xx | **G5-17: image-based calibration, pose accuracy and slip test (draft v2, not in force)** Cameras are calibrated from their own images of a target held by arm A plus joint angles (stage S1), also for the moved cameras of S8a and S8b; the simulator's camera definition is used for scoring only, and there is no fallback to it. Pose line (S8a, 165 states with a pose offset): camera pose within 0.7 mm and 1.0 degree of the label, one-sided 95 % lower bound >= 90 % of states (156 of 165). Slip test: change of the cube pose relative to the holding gripper within one grasp, flagged above 1.5 mm or 3 degrees; harmful slips (>= 2 mm or >= 4 degrees) flagged with lower bound >= 90 % (114 of 120), false flags on allowed slips (<= 1 mm and <= 2 degrees) upper bound <= 2.8 %. The limits come from the +-2 mm grasp tolerance (P-106), arm B's 1.3 mm grasp error and the G4 per-move limits; they were written after the development result "0.3 mm, bias about 1 degree" was known. None of this exists yet: S1 routine, unbiased pose, slip test and a CF4 injection that really slips (halving the grip to 10 N did not) are open work. If S1 fails, gate item 1 is not met. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-17, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-18: Order of the open development work

- **Options:** a) start S2 after the step-15b check; b) do the open development first.
- **Recommendation: b.** Code-only work starts now. Work that loads MuJoCo waits for PR3.
- **Reason:** S2 would otherwise test settings that are known to have a problem (alias faults) or were never run (metered
  view 2, turn test under noise).

```text
| P-2xx | **G5-18: development order before S2 (draft v2, not in force)** Before S2 starts: the step-15b final check; step 16 (alias test); metered view 2, the post-turn test and the layer test at the nominal sensor on development states. Development may render the registered development seeds 34722-34739. Work without MuJoCo may start now: D54 changes (belief from the first reading, exception off, dummy monitors), D52 changes (cells, lines, streams), white balance and vignetting in the sensor model, S1 fitting code. Everything that loads MuJoCo waits for the end of PR3 (P-218 (2)). Each step pushes its protocol before its first run and reports negative results. Source: `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2.md` G5-18, branch `g5-perception-kickoff`, commit `@@COMMIT@@`. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## 3. What waits

| Waits for | Items |
|---|---|
| PR3 end | step-15b check, step 16, metered view 2 and turn test at nominal, S1 renders, pose and slip development, CF4 injection, first runs of the D52 and D54 adapters, c1 recording (also after the D36 report) |
| G4 sign-off | executor change, camera hook, choice of the reorientation, tour seeds, S7, S8a, S8b |
| S7 | caps for S7 / S8b, any increase of the S8b sizes |
| PR3 fails | everything on tours: the G4 scope returns to the user (P-210 (2)) |

Sizes, dependencies and the claim without each item: v2 §10.

## 4. Questions for the user

1. Is about 105-139 machine-hours for S7 and S8b acceptable? They cannot be made much smaller without losing the held-out
   fault test.
2. If the camera slip test cannot be made to work, should G5 stay open, or be narrowed to a claim without slip?
3. If the executor change is not wanted, may gate item 4 be read as "the monitor uses no simulator truth"?
