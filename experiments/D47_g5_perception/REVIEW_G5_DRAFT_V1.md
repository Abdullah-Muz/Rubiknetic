# Independent review of the G5 pre-registration draft v1 and recommendations G5-1 to G5-15

Date: 2026-12-22 (UTC). Reviewed commit: `9a27e360` on `g5-perception-kickoff`. The reviewer is an AI assistant that did not
write the draft. Nothing was rendered, simulated or compiled, and MuJoCo was not imported.

Files: **v1** = `PHASE_5_G5_PREREGISTRATION_DRAFT_v1.md`; **REC** = `G5_RECOMMENDATIONS_2026-12-22.md`; **v0** =
`PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md`; **D54** = `experiments/D54_g5_s3_motion/README.md` on `g5-s3-motion`
(`89799a98`). "File:12" means line 12. Other names are files in this folder.

## Verdict: ACCEPT WITH CHANGES

The structure is sound: distinct states as the unit, one run of S8a and S8b, missed targets listed, seed block clean.
But a pass as written would not establish the gate text, and one pass line can hardly be met. Findings 1-8 should be
fixed before the affected rows are recorded. Rows G5-7 and G5-13 can be recorded now, with the source pointer of
finding 17.

## 1. Would a pass establish the gate text?

| Gate item (`docs/VALIDATION_PLAN.md:86-92`) | Answer | Why |
|---|---|---|
| Calibrated extrinsics, image reproduction | **No** | `calibration.json` is the design calibration, i.e. the simulator's own camera definition. If S1 fails, v1:165 falls back to it, and the moved S8a cameras get an "updated" file of unstated origin (finding 4) |
| Sticker colour estimate, UNKNOWN output | **Yes**, for static poses and the registered mixture | H1, H2, contract |
| Face pose estimate | **No** | The pose is an input (commanded pose or robot belief), `refine_pose` is false, and no stage has a pose-accuracy line (finding 5) |
| Multi-view reconstruction, independent legality check | **Yes** | D27 `legality.py` on the verdict side. The check cannot catch a wrong but legal state; only the labels do |
| No simulator truth to the final planner | **Partly** | H5 covers the monitor. No planner in the design uses the camera state (finding 3) |
| Missed rotation, slip, pose ambiguity detected or safe-stopped | **Partly** | Missed rotation and ambiguity must be seen by camera. Slip has no camera detector and no tested robot-signal detector (finding 2) |
| Pass line: classification under held-out variation | **Weakly** | 59 of 160 answers are enough, and one axis setting can have none (finding 7) |
| Pass line: stop behaviour under held-out variation | **No** | S8b has no held-out camera, lighting or pose condition (finding 1) |

A pass would **not** show: stop behaviour under held-out conditions; camera detection of slip; pose accuracy; reading
with a self-made calibration; planning from a camera reading; usefulness outside the development ranges or from one
view; a rate for bright light or for any single condition; robustness to calibration error, sticker colour change or
a pessimistic sensor; a start from a scrambled cube in a tour; anything about real cameras.

## 2. Findings

### High

1. **S8b does not test held-out conditions, and always stopping would pass H4.** v1:173 gives S8b only counts and seeds
   to wait for; §3.2 defines held-out ranges for S8a only. H4 (v1:107) counts missed faults only. H7 (v1:110) says a
   stopped clean tour "fails its clean tour", but its pass line is "none", while v1:173 lists the "clean-tour rule" as
   an S8b pass line. H1 is also not an S8b line, so a wrong KNOWN reading in the loop need not fail G5.
   *Fix:* run every S8b tour under registered held-out camera, lighting and pose draws. Add to S8b: 0 wrong KNOWN readings
   at any check point, and a minimum number of clean tours completed without a camera stop, fixed after S7 and before
   any S8b tour.
2. **CF4 slip: "either channel" has no evidence for either channel.** v1:31 and v1:488 say no camera slip detector
   exists. The online G4 rules are jam stop, B aperture band (R2), A2/I1 and A7d (P-181, P-182, P-198). None is a rule for
   slip in arm A's grip; core slip is an audit value (`criteria.py:110` on `main`). The G4 fault set TF1-TF5 (P-181) has no
   such slip. `INFERENCE`: CF4 may be missed by both channels. *Fix:* see the G5-11 wording in §6.
3. **Gate item 4 names a "final perception-based planner", and there is none.** G4 plans are compiled offline from a given
   move list (`compile.py:24,667` on `main`), and the start audit expects a solved cube (`seq_tour.py:266` on
   `main`). H5 can pass because nothing plans from the state. *Fix:* add an S6 test in which the camera reading is
   the only state input to the solver and planner and another legal image changes the plan; or state that item 4 is shown
   for the runtime monitor only, and put that to the user as a gate-reading question.
4. **Calibration can carry simulator truth.** See item 1 of the table. v1:175 ("S8a needs S1 passed") also contradicts
   v1:165 (S1 may fail and the design calibration be used). *Fix:* S8a and S8b use calibration files produced by the
   RGB-only S1 routine, for the moved cameras too. If S1 fails, gate item 1 is not met.
5. **Pose estimation is mapped to S2 and S8a (v1:117) but not measured there.** *Fix:* report the error of the pose the
   system implies (belief plus alignment shift) against the label, with a line fixed before S8a; or state that pose is
   an input and gate item 2 is met for colour only.
6. **The camera-fault line of 0 will almost surely fail S2 and S8a** (v1:135-136; REC G5-2). The committed step-14 rows
   have alias faults in 3 of 528 unperturbed nominal images (2 of 264 in view 1, 1 of 264 in view 2). Step 15b does not
   change the alias test (`STEP15B_PROTOCOL.md:55`), and its SUCCESS rule allows up to 2 faults per seed
   (`STEP15B_PROTOCOL.md:95-96`). With 420 states and 4 cameras, P(0 alias faults) is about 3e-6 for view 1 alone. v1
   removed the single-view line for this very reason (v1:27). *Fix:* alias faults as a rate, for example one-sided 95 %
   upper bound <= 2 % of unperturbed images, clustered by state, disclosed as set after 3/528; or report only. Safety
   stays with H1.
7. **The held-out part is weaker than the text says.**
   - The sensor setting (0.75 px, +6 dB, 2 DN) lies between two development levels (0.5 / 1.0 px, 0 / +12 dB, 1 / 3 DN,
     `sensor_noise.py`). v1:39 and the G5-14 row call it "outside". It is interpolation.
   - Placement and sensor share the "camera" axis, so all 40 sensor states may be UNKNOWN and H1x still passes.
   - 10 reported states with 0 wrong bound the error rate only at 26 %.
   - "Moved up to 5 degrees" allows almost no move.
   - Against the outline (`G5_PREREG_OUTLINE_DRAFT.md:119-123`), held-out headlight, sticker colour, calibration error
     and 2 px blur are gone. V1-19 does not say so.

   *Fix:* a minimum move (for example 2 degrees or 2 %); a sensor setting beyond a development level, or the label
   "between"; >= 10 reported in each of the four groups; list the dropped axes; name in the claim only groups that met
   the minimum.
8. **G5-15 contradicts v1 §7.1.** The runtime must not read the "recolouring map" (v1:340), but the row lets G6 compute
   X * P, which needs X. At the start P is the identity, so the camera would confirm a solved cube and the scramble
   would come from the harness. *Fix:* see §6.

### Medium

9. **The declared start state can still enter the monitor.** G5-6 says it is never used in place of a reading. G5-10
   adopts the D54 rules, whose expected belief comes from "the commanded plan and the declared start" (D54:120-121).
   v1 §7.1 lists the declared start in neither column. *Fix:* list it as forbidden; the belief starts from the first KNOWN
   reading; add a test with a wrong declared start.
10. **H3 is not defined for S8a and uses label truth.** S4 uses "label-derived beliefs" (v1:168), so the turn test gets
    the true pre-turn state. S8a (v1:172) must pass H3 but has no turned or misaligned states. The 90 % line is a point
    estimate, against REC's own rule to use interval ends (REC:9). *Fix:* a registered S8a turn cell; beliefs from the
    estimator's KNOWN readings, label-derived results reported separately; a lower-bound line, counted by state.
11. **The evidence for two views used another exposure rule.** REC:126 says the G5-9 settings are "the settings every step
    12-15 result used". Step-10 view 2, the basis of 21/22, reused view 1's exposure (`README.md:648`,
    `evaluate_noise.py:31-32`). Metering at every observation is untested for view 2 at nominal. v1 §0 item 8 omits this.
12. **"No turn starts on an unconfirmed belief" hides an exception.** With D54 defaults, a contradiction first seen at the
    pre-turn point lets that turn run (D54:104-106). *Fix:* set `evidence_only_contradiction_blocks_turn=True`, or
    state it in the row.
13. **Noise streams are incomplete** (v1:211). `[52, s, 5, camera, view]` does not separate the metering frame from the
    exposed frame, and the fixed pattern per camera has no stream. The development keys have both
    (`evaluate_noise.py:23-25`). *Fix:* add `kind`, and register whether the pattern is one per camera or one per state.
14. **The runtime rule and the settings disagree.** G5-11 forbids "sensor-noise settings", but the frozen estimator
    contains the nominal sensor's gain, read noise, white balance and blur (v1:426-431). *Fix:* forbid the level and
    seed of a frame, and disclose the fixed design-camera constants.
15. **v0 criteria dropped without a change-log row:** the S1 silhouette line of 2 px at the 99th percentile (v0:196); the
    sticker-shift part of the calibration tolerance (v0:236-238); the 95 % fused line by tour end (v0:131), listed only as
    "wait" at v1:450.

### Low

16. v1:220 excludes seeds 28151-28199, but S3 uses s28158 (v1:167). Say "except s28158, used development data".
17. Rows cite "G5_RECOMMENDATIONS_2026-12-22.md" without folder, branch or commit, and G5-9 points to "v1 §3.4".
    Rows must stand alone, as P-215 does. *Fix:* end each with "Source: `experiments/D47_g5_perception/
    G5_RECOMMENDATIONS_2026-12-22.md` G5-n, branch `g5-perception-kickoff`, commit `9a27e360`".
18. If S8a H1 is judged "over all its cells" (v1:259), extrapolation states help reach 300, and so may S2 bump states.
    Count the 300 on the 420 main states only; count wrong states everywhere.

## 3. Thresholds: fitted, or easier than before?

| Item | Finding | Required disclosure or better rule |
|---|---|---|
| G5-3 | The 1 % bound is not fitted: 299 is the minimum for 0 events. It is stricter than v0 (no pooling over stages) but easier than the D52 rule of 300 per cell. The longer list also relaxes the implied UNKNOWN cap from 60/360 (17 %) to 120/420 (29 %); "no separate UNKNOWN cap" hides this | State both. The 420 comes from tuned states |
| G5-5 | The line was chosen after both results were seen: 25/78 single view and 63/66 fused. The row names only the first. Two views are an easier task than one. The line itself is a real test: non-bright development evidence is 16/17, lower bound 0.71, below 0.80 | Name both results; report the old single-view line (lower bound >= 0.50) as missed or met |
| G5-4 | Not easier: v0:130 already judged H2 on non-bright states. But bright was 5/5 states with two views, so the weak evidence is about single view (0/15 battery and 0/9 step-8 readings at nominal). H1 can pass with almost no bright answers | Say so; require >= 59 reported bright states before "bright" appears in a claim |
| G5-11 | Easier than v0:133 for CF3, CF4, CF7 and CF8. For slip it can turn a G5 item into a repeat of a G4 stop | Record as a reduction of what G5 shows; verdict line "slip: not detected by camera" |
| G5-2 | The CFG14 branch is easier than v0 (0 faults); this is disclosed. Both branches are unreachable (finding 6) | Finding 6 |
| G5-12 | Same 90 % as v0:132. At nominal the layer test flags 19/24 (79 %) | Quote 19/24 in the row |
| G5-13 | The 5 % cost line is dropped; disclosed; not a gate item | None |
| G5-14 | New minimum numbers, not fitted, but low | Finding 7 |

## 4. Statistics, recomputed (exact sums with fractions; second check with scipy)

| Quantity | Draft | Recomputed | Match |
|---|---|---|---|
| 21/22, two-sided 95 % | 0.77-1.00 | 0.7716-0.9988 | yes |
| 63/66 lower bound | 0.87 | 0.873 | yes |
| 0 wrong in 300 | <= 1.0 % | 0.99 % | yes |
| P(>= 300 of 420) at 0.77 | 0.997 | 0.9966 | yes |
| P(>= 300 of 360) at 0.77 | **0.003** (v1:311, REC:51) | **0.0020** (0.0024 at 0.7716) | **no** |
| Smallest list for P >= 0.90 "at 0.77" | 403 | 404 at 0.77; 403 at 0.7716 | wording |
| H2 needs k of 315 | 267 | 267 (bound 0.8031; 266 gives 0.7996) | yes |
| P(H2) at 0.955 / 0.90 / 0.85 | 1.00 / 1.00 / 0.59 | 1.000 / 0.999 / 0.585 | yes |
| P(H2) at 0.77 | **0.001** (v1:313, REC:77) | **0.0004** (0.0005 at 0.7716) | **no** |
| 36 scenes; 0 of 36 | 36; 8.0 % | 36; 7.98 % | yes, see below |
| 49 states, 59 scenes, 4 orientations | same | same | yes |
| 1 % error in a quarter of 300; 16 fault tours | 0.47; 17 % | 0.471; 17.1 % | yes |

The two mismatches change no decision. If the true rate is 0.72 or 0.70, P(>= 300 of 420) is 0.63 or 0.28.

**Are the units independent?**
- 21/22: the 22 scrambles are distinct, but settings were tuned on them, so 0.77 is not a safe lower bound.
- 36 scenes: four scrambles (seeds 29801-29804) appear twice, so there are 32 distinct cube states (bound 8.9 %). They are
  development states, so neither figure is a valid error bound. The real handoff of a solved cube, also read KNOWN, is
  not in the 36; the draft should say so.
- 420 states: independent draws of scramble, orientation, pose, light and noise, so the binomial holds for the registered
  mixture. They share one rig, one renderer, possibly one fixed-pattern draw, and either three arm-B postures or postures
  from a few tours. The bound does not cover variation in these; reports must give the number of tours.
- H3 outcomes of one state are not independent. v1:302 says so.

## 5. Leakage and seeds

**Leakage.** No route found for the exposure factor (chosen from the metering image, calibration and commanded pose) or
the declared pixel format (a constant; a wrong declaration is not detectable, `README.md:1075`). Open routes: calibration
(finding 4), declared start and plan (findings 3, 9), recolouring map (finding 8), label-derived beliefs (finding 10).
Kinematics are exact in simulation: joint angles without encoder error place the occlusion mask perfectly. Disclose it.

**Seeds 54000-55999: free.** I scanned all 12,379 blobs reachable from every local and remote branch, history included and
with no size limit (8,422 text, 3,957 binary by name only). Outside the G5 documents and their test there are 9 number
matches, the same count as the draft, all counters, a memory figure or a contact figure. No file name matches. No registry row of
`seed_audit.py` (`g6-offline-tools`) overlaps. G6 uses 52000-52999 with draws 752000-757999 (P-215): no overlap. That
registry lists only 52000-52099, so the rest of the G6 block is protected by P-215, not by the tool. The list streams
`[52, s, k]` with k >= 1 differ from every plain integer seed below 2^32. Not checked: uncommitted files in the main tree
and `pilot_r3/`, and the contents of binary files.

## 6. Decision-log rows

No row contradicts a row on `main` without saying so, except where noted. Append the finding-17 source to every row.

| Row | Result | Change (wording to use) |
|---|---|---|
| G5-1 | changes | Add: "Blur 0.5 px and offset 1 DN are assumptions, not data-sheet values. Estimator constants match this simulated sensor." |
| G5-2 | changes | Replace the camera-fault sentence: "Camera faults on unperturbed cameras are reported by kind. Line for alias faults: one-sided 95 % upper bound <= 2 % of images, set after 3 alias faults in 528 development images at nominal; `poor_alignment` faults are reported, as a missed target if CFG14 is used." |
| G5-3 | changes | Add: "The 300 are counted on the 420 main states; a wrong state in any cell fails H1. This is easier than the D52 rule of 300 per cell, and allows 120 of 420 UNKNOWN (the register's plan allowed 60 of 360). The 22 development states were used for tuning." Use 0.002 for 360 states |
| G5-4 | changes | Add: "Two-view development evidence for bright light is 5 of 5 states; single view 0 of 24 readings at nominal. A claim names bright light only with >= 59 reported bright states." |
| G5-5 | changes | Replace the last sentence: "The line was set after seeing the development results at nominal: single view 25/78, two views 63/66 (21 of 22 states; 16 of 17 non-bright), with view 2 at view 1's exposure. The earlier single-view line (lower bound >= 0.50) is still reported as met or missed." |
| G5-6 | changes | Add: "The declared start state is also not an input to the monitor's expected belief; D54 uses it today and must be changed and tested with a wrong declared start." |
| G5-7 | **as written** | |
| G5-8 | changes | Add: "s28158 is a PR2 tour that passed, starts from a solved cube and is used development data. As in P-202 (1), it is recorded after the D36 report." |
| G5-9 | changes | Replace "calibration tolerance as v1 §3.4" by "calibration tolerance per camera: 0.25 deg across the optical axis, 0.5 deg roll, 1 mm, 2 px principal point, 0.5 % focal length". Add: "Metering at view 2 has not been tested at nominal; step 10 reused view 1's exposure." |
| G5-10 | changes | Add: "D54's exception (a contradiction first seen at the pre-turn point lets that turn run) is switched off: `evidence_only_contradiction_blocks_turn=True`." |
| G5-11 | changes | Replace from "never cube poses" on: "never cube poses, oracle readings, labels, the declared start state, or the sensor level or noise seed of a frame (the estimator holds fixed design-camera constants). G4 robot-signal stops stay active and every record names the channel. Missed rotation, over-rotation, wrong layer and pose ambiguity must be caught on the camera record. Partial rotation, slip, camera fault and drop may be stopped by either channel; this shows less than camera detection. No channel has been tested on slip in arm A's grip. CF4 development runs must first show which channel stops it; if none does, the gate item is not met. If only robot signals do, every G5 statement says 'slip not detected by camera'. Camera-only outcomes are reported for all faults. Takes effect after the G4 sign-off." |
| G5-12 | changes | Add: "Pre-turn beliefs come from the estimator's own KNOWN readings; results with label-derived beliefs are reported separately. S8a needs its own turned and misaligned states. The 90 % is a lower-bound line counted by state. At nominal the layer test flagged 19 of 24 development cases." |
| G5-13 | **as written** | |
| G5-14 | changes | Add: "S8b runs under registered held-out camera, lighting and pose draws; it also needs 0 wrong KNOWN readings and a minimum number of completed clean tours fixed after S7." Replace ">= 10 reported on each of camera, lighting and pose" by ">= 10 reported in each of the four groups". Replace "160 outside them" by "160 in four held-out groups; the sensor setting lies between two development levels". Camera moves: "2 to 5 degrees or 2 to 5 %, calibrated by the S1 routine". Add: "Sticker colour, headlight, calibration error and 2 px blur are no longer held-out axes." |
| G5-15 | changes | Replace by: "Cameras read the physical colour state P. This supersedes S3_DYNAMIC_READING_DESIGN.md §5 items 1-6 where they assume painted stickers. Rules U1-U3 of `perception.g6_adapter` apply; UNKNOWN stops the solve. X comes from the harness, so a recoloured solve does not show that the scramble was read by camera (see P-202 (3), G-31), and X stays forbidden to G5 runtime code." |

## 7. Errors of fact

| Place | Error | Correct |
|---|---|---|
| v1:311, REC:51 | 0.003 | 0.002 |
| v1:313, REC:77 | 0.001 at 0.77 | 0.0004 |
| v1:310 | 403 "at 0.77" | 403 at 0.7716; 404 at 0.77 |
| v1:39, G5-14 row | new ranges "outside" all development ranges | the sensor setting is between two development levels |
| REC:126 | settings used by "every step 12-15 result" | view 2 used view 1's exposure |
| v1:117 | S2 and S8a test pose estimation | neither has a pose measure |
| v1:175 against v1:165 | S8a needs S1 passed; S1 failure uses the design calibration | choose one |
| v1:173 against v1:110 | clean-tour rule is a pass line; H7 has no pass line | choose one |
| v1:220 against v1:167 | s28158 excluded and used | add the exception |
| G5-15 row against v1:340 | X needed and forbidden | finding 8 |

Checked and correct: the cited README, protocol, D52 and decision-log lines I opened (including P-214 at line 293); 9, 9
and 7 single-view states per seed; 15/15 bright; the 20 degree layer case missed at all three seeds; the compute table.

## 8. Limits of this review

No image was opened and no estimator was run. The draft's test file was read, not run. Whether robot signals stop a slip
is inferred from the rule list, not tested. D54 was read as a document; its code was not checked.
