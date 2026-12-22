# G5 recommendations for the decisions that do not need G4's result (2026-12-22; G5 NOT STARTED; NOT IN FORCE)

Branch `g5-perception-kickoff`. These recommendations are written into `PHASE_5_G5_PREREGISTRATION_DRAFT_v1.md` ("v1").

- **Approval (`FACT`):** under P-214 (`docs/DECISION_LOG.md:293` on `main`) a stated recommendation counts as approved
  unless the user objects. The coordinator records it; this file and this branch do not. `P-2xx` is a number
  placeholder. The rows may be merged into one.
- **Choice rule (`PROPOSAL`):** fix the option before any scored data, count distinct states rather than repeats, use
  interval ends rather than point estimates, and keep code defaults where they are candidates.
- Paths without a folder are in `experiments/D47_g5_perception/`. "R05" etc. are rows of `G5_OPEN_DECISIONS.md`. D52 =
  `experiments/D52_g5_scored/README.md` on `g5-s2-harness`. D54 = `experiments/D54_g5_s3_motion/README.md` on
  `g5-s3-motion`.
- Nothing was rendered or simulated for this file. Numbers marked `INFERENCE` are exact binomial arithmetic.

## 1. Decisions that can be made now

### G5-1: Camera noise model (R02, R16; PH-1)

- **Options:** a) ideal camera, noise only in held-out tests; b) nominal colour (Bayer) sensor model in development and
  S2; c) assume a 3-channel camera.
- **Recommendation: b.** The pessimistic level stays a reported failure.
- **Reason (`DEV`):** with a), the first noisy images would be the scored ones. The step-12 estimator identified 0/78
  single views at nominal (`README.md:786`). c) would assume better hardware because it scores better.

```text
| P-2xx | **G5-1: camera noise model (draft v1, not in force)** The G5 design camera is the EMVA 1288 "nominal" colour sensor of `sensor_noise.py` (RGGB, bilinear demosaic, 0 dB, 0.5 px blur), used in development, S2 and S8a interpolation. 0 confident-wrong at this level is part of H1. The pessimistic level is reported as a known failure (0/78 single view, 0/66 two views, development). Source: G5_RECOMMENDATIONS_2026-12-22.md G5-1. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-2: Estimator version and the camera-fault line (R03, R10; PH-3)

- **Options:** a) step 14 now; b) step 15b now; c) a rule fixed before the 15b check: 15b if its protocol reads
  SUCCESS, else step 14.
- **Recommendation: c.** With 15b the S2 line is 0 camera faults. With step 14 it is 0 alias faults, and
  `poor_alignment` faults are reported as a missed target. No third configuration before S2.
- **Reason:** 15b has only tuning-set numbers (`STEP15B_STATUS_PARTIAL.md:52`) and its targets are not judged
  (`STEP15B_STATUS_PARTIAL.md:79`). Fixing the rule first removes the choice after the result. The fallback is the one
  the protocol already names (`STEP15B_PROTOCOL.md:114`).

```text
| P-2xx | **G5-2: estimator selection rule, fixed before the step-15b final check (draft v1, not in force)** S2 uses `evaluate_noise.CFG15B` if the step-15b final check reads SUCCESS exactly as STEP15B_PROTOCOL.md B4 (pushed in `3f7b8ff`) defines it; otherwise `CFG14`. Camera-fault line on unperturbed cameras: 0 of any kind with CFG15B; with CFG14, 0 alias faults, and `poor_alignment` faults are reported as a missed target. No third configuration is tuned before S2. Still missed from the original step-13 targets and disclosed: T4 (pessimistic 0/78 vs >= 15/78), T5 (2, 2, 3 faults per seed vs <= 2), T3 single view (25/78 vs >= 29/78). Source: G5_RECOMMENDATIONS_2026-12-22.md G5-2. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-3: Rule for "never confidently wrong" (R05, R07; PH-6, PH-UNK)

- **Options:** a) 300 reported states per cell; b) pooled over S2, S7 and S8; c) per stage, over distinct states.
- **Recommendation: c,** with a list of **420** main states, not the register's 360. No separate UNKNOWN cap.
- **Reason (`INFERENCE`):**
  - The register sized 360 from a lower bound of 0.87 (`G5_OPEN_DECISIONS.md:214`). That bound treats 63/66 as 66
    independent states. The committed rows show 21 of 22 states identified at every noise seed and one never, so the
    exact lower bound is 0.77.
  - At 0.77, 360 states reach 300 reported with probability 0.003; 420 states with 0.997.
  - a) costs several times more. b) lets later stages repair an S2 that cannot carry the claim.

```text
| P-2xx | **G5-3: H1 rule and list size (gate reading; draft v1, not in force)** The unit is a distinct posed state; noise seeds, views and controls are not extra units. A stage passes H1 only with 0 confident-wrong states in all its cells and >= 300 reported states (exact one-sided 95 % bound <= 1.0 % for the registered mixture). No pooling across stages; per-condition bounds are reported. Main list 420 states in S2 and in S8a interpolation, sized at the exact lower bound 0.77 of 21/22 development states (the register's 360 used 0.87 from repeated noise seeds). Fewer than 300 reported = UNDERPOWERED, not passed; no separate UNKNOWN cap. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-3. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-4: Bright light (R06, R08; PH-8, PH-12, PH-15)

- **Options:** a) one mixed cell; b) 100 non-bright and 30 bright; c) equal numbers per condition, bright as its own cell.
- **Recommendation: c,** 105 states per condition: 315 non-bright, 105 bright. Bright counts for safety (H1) and has no
  usefulness line.
- **Reason:** v0 states both a) and b) (`PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md:248`). A wrong answer in bright light is
  as harmful as any other. The bright usefulness evidence is 5 states.

```text
| P-2xx | **G5-4: light conditions (draft v1, not in force)** Clean, light_shade, pose_jitter and bright have equal numbers of states (105 each). The first three form the non-bright cell (315), on which H2 is judged. Bright is its own cell: it counts in H1, is reported with an exact interval and has no H2 line. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-4. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-5: Usefulness line (R09, R15; PH-7)

- **Options:** a) single view, lower bound ≥ 0.50; b) lower the single-view line; c) two-view (fused) reading, lower
  bound ≥ 0.80.
- **Recommendation: c.** The single-view rate is always reported beside it, and the claim says "two views".
- **Reason:** single view is 25/78 at nominal (`README.md:1034`), so a) would fail almost surely, and b) would fit the
  line to the data. With 315 states c) needs 267 identified. It passes with probability 0.59 at a true rate of 0.85 and
  0.001 at 0.77 (`INFERENCE`), so it is a real test.

```text
| P-2xx | **G5-5: usefulness line H2 (draft v1, not in force)** H2 is judged on the fused reading of two views separated by one commanded reorientation, on non-bright states: exact two-sided 95 % lower bound >= 0.80 (267 of 315). The single-view rate is reported without a line; the claim says "two views". This replaces the single-view 0.50 line because of the development result 25/78 at the nominal colour camera (disclosed). Source: G5_RECOMMENDATIONS_2026-12-22.md G5-5. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-6: What happens when the first reading of a tour is UNKNOWN (new)

- **Options:** a) stop at once; b) start from the declared state; c) one commanded reorientation before the first turn,
  then the fused reading, else stop.
- **Recommendation: c.**
- **Reason:** no turn may start without a KNOWN belief (`S3_DYNAMIC_READING_DESIGN.md:40`), and a single view identifies
  only 7-9 of 22 states at nominal. a) would stop most tours. b) would hand the planner a state the cameras did not
  confirm, against gate item 4. c) adds one robot motion for perception, which the S3 note had excluded.
- **Waits:** the choice of the reorientation from the G4 allowed set needs the frozen executor.

```text
| P-2xx | **G5-6: state acquisition at the start of a camera-gated tour (control rule; draft v1, not in force)** If the first camera reading is not KNOWN, the robot performs one commanded reorientation from the G4 allowed set before the first turn and uses the fused reading; if that is not KNOWN, SAFE_STOP with state UNKNOWN. The declared start state is never used in place of a reading. This is the only robot motion added for perception. The specific reorientation is fixed after the G4 sign-off. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-6. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-7: Seed blocks (R23, R27, R36; PH-5)

- **Options:** a) 54000-55999; b) wait for the G4 sign-off; c) reuse 34700-34739.
- **Recommendation: a** for all static stages, split as in v1 §3.3. 34700-34739 is recorded as used development.
- **Reason (`FACT`):** the block overlaps no row of the D49 registry. A scan of 31 branch heads (6,847 text files below
  3 MB, plus file names) found 9 number matches, all counters or memory figures. v1 §3.3 gives the method and its gaps.

```text
| P-2xx | **G5-7: G5 seed blocks (draft v1, not in force)** 54000-55999 is reserved for G5 static stages, draw = seed: 54000-54499 S2; 54500-54999 S2 second attempt (only after a failed S2 and an RCA); 55000-55699 S8a held-out; 55700-55899 S4; 55900-55999 G5 reserve. Checked 2026-12-22 with the D49 registry (0 overlaps) and all branch heads (9 number matches, none a seed); re-checked at the freeze. 34700-34739 is recorded as used G5 development (D47 step 9), never scored. Tour seeds for S7/S8b are assigned after the G4 sign-off. The D49 seed-audit registry gets matching rows. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-7. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-8: Tour recording and arm-B postures (R01, R25, R35; PH-13)

- **Options:** a) straddle tour s28146; b) c1 tour s28158; c) both.
- **Recommendation: b.** S8a uses arm-B postures from recorded c1 tours. S2 may fall back to the three development
  postures, labelled.
- **Reason:** G4 is c1 only (P-211). The recorder already names s28158 (`make_tour_gif.py:45` on `g4-tour-gif`,
  `e67d2a63`), and that seed became development data with P-212 (1). The recording itself waits for PR3.

```text
| P-2xx | **G5-8: G5 development recording (draft v1, not in force)** The G5 recorded-tour work uses the c1 tour s28158 (D50 recorder, `e67d2a63`), replacing the straddle tour 28146 named in P-202 (1). It runs after PR3, as one MuJoCo job. Arm-B postures for posed states come from recorded c1 tours; S2 may use the three development postures as a labelled fallback, S8a may not. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-8. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-9: Rig and reading settings (R12-R15, R24, R28, R29, R31; PH-2, PH-4, PH-22)

- **Options:** cameras: three, four fixed, or with wrist cameras; exposure: meter each time or lag; alias check: gap or
  edge; fusion: none or `fusion.fuse`.
- **Recommendation:** four fixed cameras, wrist cameras only as an ablation; metering at every observation; edge alias
  check; `fusion.fuse` with 9 / 2; numpy only; bump errors counted over the whole reading; scored run from a WSL clone.
- **Reason:** these are the settings every step 12-15 result used. The only confident facelet errors of the first probe
  came from a wrist view (`G5_DECISION_BRIEF_DRAFT.md:43`).

```text
| P-2xx | **G5-9: rig and reading settings (draft v1, not in force)** Four fixed 640 x 480 cameras (three rig cameras and low_az30_el15); wrist cameras only as an ablation; auto-exposure metered at every observation; edge alias check (ALIAS10); `fusion.fuse` with min_overlap 9 and min_support 2; numpy only (OpenCV needs its own decision); calibration tolerance as v1 §3.4; in bump cells wrong facelets are counted over the whole reading; the scored run uses a WSL-git clone at the freeze commit. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-9. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-10: Gating, recovery and clean tours (R17, R18, R19; PH-18, PH-19)

- **Options:** a) stop on one confident fault; b) D54 rules M1-M6 (second view confirms, abstentions defer, no turn on an
  unconfirmed belief); recovery tier 1 or tier 2; an unconfirmed final label reported or counted.
- **Recommendation: b, tier 1.** A final label UNCONFIRMED fails a clean tour and is a miss in a fault tour.
- **Reason:** M1-M6 are built and tested on synthetic errors with 0 false confirmations (D54). Tier 2 would need a
  replanner that G4 does not have. "Not confirmed" is not evidence of success.

```text
| P-2xx | **G5-10: camera gating and recovery (control rule; draft v1, not in force)** The runtime monitor uses D54 rules M1-M6 with their defaults: a contradiction needs a second view with different images, abstentions defer to the next check point, no turn starts on an unconfirmed belief, REOBSERVE never means a re-render. Recovery is tier 1 (SAFE_STOP); "recovery/stop behavior" in the G5 gate is read as stop, and reports say so. A camera safe stop or a final label UNCONFIRMED fails a clean tour; an UNCONFIRMED end without a stop is a missed fault. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-10. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-11: Runtime inputs and fault attribution (R11, R20; PH-17; slip gap)

- **Options:** a) keep P-181 R1 "robot signals only"; b) add camera images; c) b plus kinematics of the robot's own
  geometry. For faults: any channel counts, or the camera must detect.
- **Recommendation: c,** never cube bodies. Robot-signal stops stay active. CF1, CF2, CF5 and CF6 must be caught on the
  camera record. CF3, CF4 (slip), CF7 and CF8 may be stopped by either channel, with the channel reported.
- **Reason:** the occlusion mask and the pose belief need robot kinematics (`G5_DECISION_BRIEF_DRAFT.md:28`). No camera
  slip detector exists (`G5_PREREG_OUTLINE_DRAFT.md:160`), while the gate allows "detected or appropriately safe-stopped".

```text
| P-2xx | **G5-11: runtime inputs and fault attribution for G5 runs (amends P-181 R1 for G5 tours only; draft v1, not in force)** G5 controllers may read robot signals, camera images with exposure factor and declared pixel format, the calibration file, commanded actions, and kinematics of the robot's own geometry; never cube poses, oracle readings, labels or sensor-noise settings. G4 robot-signal stops stay active and every record names the detecting channel. Missed rotation, over-rotation, wrong layer and pose ambiguity must be caught on the camera record; partial rotation, slip, camera fault and drop may be stopped by either channel. If slips are caught only by robot signals, the report says so. Takes effect after the G4 sign-off. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-11. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-12: Post-turn verification (R26 part, R30; PH-10, PH-20)

- **Options:** layer-offset test as evidence only, gating after turns, or gating everywhere; detection line 90 % or none.
- **Recommendation:** gating after turns at 3°, evidence elsewhere; ≥ 90 % of faulted turns detected, 0 wrong accepted.
  Run the post-turn test under the nominal sensor before S4 is frozen.
- **Reason:** recorded clean turns end within 0.83° (419 turns, `G5_DECISION_BRIEF_DRAFT.md` §E item 2). At nominal the
  layer test flagged 19/24 cases (`README.md:1045`), and the post-turn test has no result under the sensor model.

```text
| P-2xx | **G5-12: post-turn verification (control rule; draft v1, not in force)** `layer_offsets` gates at the post-turn point at 3 degrees and is evidence only at other phase ends. H3: 0 wrong outcomes accepted, >= 90 % of faulted turns detected and the rest UNKNOWN, layers >= 10 degrees off never KNOWN. `post_turn_test` has not been run under the sensor model and must be, on development states, before the S4 list is frozen. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-12. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-13: Compute caps and the cost line (R22, R26 part; PH-11, PH-16)

- **Options:** keep the ≤ 5 % cost line or report only; one cap or a cap per stage.
- **Recommendation:** S2 12 h, S8a 16 h, S1-S5 together 48 h; cost reported without a line; S3 split into processes of at
  most 60 renders.
- **Reason (`INFERENCE`):** S2 needs about 2.7-3.9 h and S8a 3.7-5.4 h after the step-15a speed-up (`README.md:1133`).
  The per-tour cost is 3.2-5.0 %, so a 5 % line would test machine load, and the gate does not ask for it.

```text
| P-2xx | **G5-13: G5 compute caps (draft v1, not in force)** Caps: S2 12 h, S8a 16 h, S1-S5 together 48 h, one MuJoCo process, start with >= 5 GB available, S3 in processes of at most 60 renders; S7/S8b sized after S7. Perception cost is reported without a pass line (the draft v0 line of 5 % is dropped: estimate 3.2-5.0 %, not part of the gate). No G5 render runs during PR3 (P-218 (2)) or beside a scored G4 run. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-13. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-14: Stages and held-out ranges (R27; PH-14)

- **Options:** a) the outline §4 ranges; b) ranges outside everything development used, with a minimum of answers.
- **Recommendation: b,** with v1 §3.2 values: 40 states each for lighting, pose, camera placement and camera sensor. S8a
  and S8b both must pass for G5.
- **Reason:** the outline's bright range 1.4-1.8 x (`G5_PREREG_OUTLINE_DRAFT.md:116`) overlaps the 1.3-1.7 x already used
  (`render_step9.py:21`), and its camera error was used in step 5. Without a minimum, a reader that always says UNKNOWN
  would pass the held-out part.

```text
| P-2xx | **G5-14: held-out test of G5 (gate reading; draft v1, not in force)** G5 passes only if S8a (static, held-out) and S8b (closed loop) both pass, each run once. S8a = 420 new states inside the development ranges + 160 outside them (40 each: lights 0.4-0.6 or 1.7-2.0 x with tint 8-12 % and direction 20-35 degrees; cube pose 1.5-3 mm and 2-4 degrees; cameras moved up to 5 degrees and 5 % with updated calibration; sensor blur 0.75 px, +6 dB, 2 DN). Outside the ranges: 0 confident-wrong, >= 59 reported, >= 10 reported on each of camera, lighting and pose. No usefulness is claimed there. Nobody renders these settings before S8a. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-14. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G5-15: Interface to G6 and the colour space (R21; PH-23 part)

- **Options:** the camera reads the physical state P (`g6_adapter.py`), or the logical state X·P (S3 note §5).
- **Recommendation:** P, with the UNKNOWN contract U1-U3. The S3 note §5 is superseded on this point.
- **Reason (`FACT`):** G6 relabels the cube and does not paint it (`recolour.py`, `REPORT_WORDING`, on
  `g6-offline-tools`), so cameras see the physical colours.

```text
| P-2xx | **G5-15: G5 to G6 interface (control rule; draft v1, not in force)** Cameras read the physical colour state P; G6 computes X * P (its recolouring is a relabelling, not paint). This supersedes S3_DYNAMIC_READING_DESIGN.md §5 items 1-4. `perception.g6_adapter` rules U1-U3 apply: only a legal KNOWN reading passes, nothing is completed or guessed, UNKNOWN stops the solve under the G5-10 policy. Source: G5_RECOMMENDATIONS_2026-12-22.md G5-15. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## 2. What must wait, and why

| Item | Waits for | Why |
|---|---|---|
| Which estimator is frozen (G5-2 outcome) | PR3 end, then about 1.7-2.2 h | the step-15b final check loads MuJoCo (P-218 (2)) |
| c1 recording, real c1 fused rate, planner postures (G5-8 data) | PR3 end | the recording is a MuJoCo job of about 3 h |
| First run of the D52 and D54 real adapters; post-turn test under noise | PR3 end | they load the MuJoCo scene |
| R32 phase names, R34 executor hook, choice of the acquisition reorientation | G4 sign-off | they depend on the frozen executor and change G4-frozen files |
| Tour seeds and size of S7 / S8b (R36 part) | G4 sign-off, then S7 | the seed guard is G4-frozen; tour time and fault behaviour are unmeasured with cameras |
| R33 scrambled starts | G4 sign-off | needs a physics settle check with the frozen executor |
| Any scored stage; the c1 claim wording taking effect | PR3 pass and G4 sign-off | if PR3 fails, the G4 scope returns to the user (P-210 (2)) |
| PH-9 line for fused KNOWN by tour end | S3 | no c1 tour has been read; a value now would be a guess |
| Slip threshold | S5 | clean and slip distributions are unmeasured |
| R37 abstention caps; R38 layer test at other phase ends | S3 | need measured abstentions and layer angles |
| R39 false-alarm target 5e-4 | about 6,000 clean checks | cannot be bounded with fewer |

If the user objects to one item, the others stand, except that G5-3, G5-4 and G5-5 share the 420-state list.
