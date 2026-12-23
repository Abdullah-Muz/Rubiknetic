# D47 step 19 results: R1 changed, render guard, uncertainty and acceptance of stage S1 (DEVELOPMENT; UNSCORED; 2026-12-23)

Protocol `STEP19_PROTOCOL.md` (`e6d5be01`; addendum `ae0594bc`, pushed before any final seed). Settings d3 were fixed in `58ec9a63`, before the final
rigs. No render, no MuJoCo. **Sections 4, 5 and 6 are synthetic**; sections 2 and 7 use saved rendered images.

| Part | State |
|---|---|
| 1 render guard | done, tested |
| 2 exposure | done; one line missed |
| 3 render lists, arm reach | done, tested without MuJoCo |
| 4 cause of the low uncertainty | **found** by the protocol's rule, on 8 tuning rigs |
| 5, 6 acceptance test | **both lines met on 150 final rigs** (synthetic) |
| 7 new edge finder on saved images | **one of three lines missed** |

## 1. Render guard

`PILOT_DONE` is gone from the code. Rendering needs a row on `main` that records the PR3 result (form of P-207), with the run state COMPLETE or
the pilot closed, and the status APPROVED (USER ...). It also needs no live runner or launcher of this project, and 6 GB. This is checked before every state. If
it fails half way, nothing of that part is saved. A row approved under the standing approval (P-214) counts as approved.

## 2. Exposure (saved step-8 images, nominal sensor)

| | Full exposure, same 10 frames | 0.4 |
|---|---|---|
| orange read as yellow | 2 of 114 regions | **0 of 101** |
| regions right (line 95 %) | 91.2 % | **94.1 %, missed** |
| edge points found | 54 % | 47 %; **54 % if the contrast limit is scaled too** |
| spread of the edge distance | 0.29 px | 0.26-0.27 px |

- Over all 16 frames, full exposure reads 18 orange stickers as yellow. At 0.6, 0.5, 0.4, 0.3 and 0.2 there is none.
- No level passed all lines, so the protocol's fallback holds: **0.4, with the failure stated.** No colour is wrong at 0.4; the missing regions
  lie more than 3 px from a sticker centre.
- The edge finder's contrast limit must be scaled with the exposure (0.12 x 0.4). With the old limit the darker edges are found half as often (15 %
  against 29 %). The settings d3 do this.
- Only 6 to 10 frames could be scaled to 0.6-0.4, in light of 1.1-1.7 times nominal.

## 3. Render lists and reach

- R1 160, R2 480, R3 ≤ 288, R4 ≤ 640 renders. R4 has 24 of 40 pairs across a carry of 120° or 180°.
- **Arm A reaches all 160 poses of R1 and R2 and the three carry grasps** (`FACT` for the kinematics; both stored grasps are reproduced within 0.01 mm).
  Smallest distance to a joint limit: 7.3°.
- 12, 23, 11 and 12 draws were replaced (joint limits, or too close to the stand). The spread stays wide: at least 53 mm and 10.6° (s.d.) on the
  weakest axis.
- Contact is checked only coarsely. The step-18 render script did not look at contact of the cube with the stand; it does now, untested.

## 4. Why was the uncertainty too low?

**On 8 tuning rigs** (`step19_cause2.py`; 160 camera errors per row; s.d. from leaving out one pose):

| Edges | Beyond 3 s.d., plain formula | Beyond 3 s.d., corrected | Position error, mm: median, largest |
|---|---|---|---|
| step 17 finder, colour mosaic | **25.6 %** | **1.2 %** | 0.43, 1.76 |
| **native colour samples** | 0 % | 0 % | **0.08, 0.24** |
| step 17 finder, no mosaic | 6.2 % | 3.8 % | 0.18, 0.51 |
| no pictures: exact distances with 0.27 px scatter | 5.6 % | 0 % | 0.34, 1.46 |

1. **The formula is wrong when the edges scatter.** Many points then lie near the robust cut, and the edge finder partly follows the prediction. The
   data hold the cameras only 0.40 times as firmly as assumed, so the s.d. was about 2.5 times too small. With the measured response 1.2 %
   remain (line 2 %). Put back alone, without any picture, the plain formula gives 5.6 %.
2. **The scatter comes from the colour mosaic.** Three of four red and blue values and half of the green ones are interpolated, and the finder reads
   them as measured: 0.27 px. On pixels that really carry the colour it is 0.06 px. Random noise hardly matters.

- The wrong formula alone explains only a part of the 25.6 %. The rest needs the pictures.
- Not fully explained: without mosaic, the step-17 finder still has 3.8 % beyond three corrected s.d. This finder is no longer used for S1.
- Single checks on rig 0 (`step19_cause.py`): the fingers, the shading and the start are not the cause.

**New:** `step19_native.py` fits one blurred edge per sticker side to native samples only. It needs the declared pixel format, which the plan
allows. **It has seen synthetic images only.**

## 5. Acceptance: tuning

**Configurations (3 of at most 6):** d1 = step-17 finder with the corrected s.d.: refuses good rigs too, because three honest s.d. are about 1.6 mm against
the 1 mm line. d2 = native samples with the step-18 limits: 4 of 10 good rigs accepted. **d3 (chosen)** = d2 with new limits:

- new: cube of a single pose at most 0.25 mm off its place in the gripper (one exception allowed), and no step above 0.10 mm between earlier and later poses;
- two s.d. inside the lines instead of three. The s.d. is honest now: the largest of 160 errors was 1.7 s.d.;
- disagreeing images up to 20 % instead of 10 %, explained edges from 15 % instead of 25 %.

| Tuning rigs, d3 | Accepted | |
|---|---|---|
| ordinary, used to set the limits | 10 of 10 | all good |
| **ordinary, new to d3** | **6 of 6** | all good; largest camera error 0.41 mm, cube 0.022 mm |
| bad, used to set the limits | 0 of 13 | |
| **bad, new to d3** | **0 of 6** | |
| disturbed, but the fit is good all the same | 0 of 9 | refused without need |
| no start value or too little tilt | 0 of 5 | no evidence |

- The rows "used to set the limits" were judged from the stored d2 fits; d3 changes only the limits.
- 0 of 19 bad rigs only says: below 15 % (one-sided 95 %). 13 of them were known when the limits were set.
- Undisturbed rigs show at most 0.11 mm for a single pose and 0.03 mm for a step. A slip of 0.51 mm showed 0.62 mm in both. Slips below 0.5 mm were not
  tried.
- 19 of 33 disturbed tuning rigs were bad with a result. The addendum therefore adds 30 disturbed rigs to the final set.

**Aborted, not results:** d2 on rigs 2, 20, 21, 22 and 23 on 2026-12-22 (time limit, battery); all were run again. One crash was repaired: a pose without
any fitting edge now counts as unknown. The d2 results from before that repair were discarded and repeated.

## 6. Acceptance: final rigs, run once with d3 (synthetic)

| Final rigs | Accepted | One-sided 95 % bound | Line |
|---|---|---|---|
| **good, undisturbed** | **28 of 30** (93 %) | at least 80 % | ≥ 80 %: met |
| **bad, with a result** | **0 of 78** | at most 3.8 % | 0, with ≥ 59 bad rigs: met |
| of these: cube slipped / wrong gripper poses / narrow set | 0 of 31 / 17 / 30 | at most 9 / 16 / 10 % | |
| disturbed, but the fit is good all the same | 0 of 32 | | cost, see below |
| no start value | 0 of 10 | | no evidence |

- All 30 undisturbed rigs were good: camera position within 0.48 mm (median 0.11), cube within 0.03 mm. That also meets the 0.10 mm proposed for the
  slip test across carries. No error was above 3 s.d. (largest 2.9).
- The two refusals: one for uncertainty (just above the limit), one because the low camera saw too few edges (6 %).
- **What the 0 of 78 does not show:** all 78 were also refused for their uncertainty, at 1.5 times the limit or more (74 of them at twice or more).
  No bad rig lay close to the limit, so the behaviour there is not tested. Errors that every pose shares (cube size, arm scale, lens distortion) are not in the test.
- **Not tested: slips below 0.5 mm.** The smallest slips tried, 0.53-0.68 mm, moved the measure by 0.61-0.90 mm against the limit of 0.10 mm.

**Cost of refusing good calibrations:**

- **Undisturbed:** 2 of 30 refused, so about 1 calibration in 15 is repeated (bound: 1 in 5). For the four rigs of R1 and R2 the chance that all pass at
  the first try is about 76 %. For the 60 moved rigs of S8a expect about 4 repeats, at most about 12 at the bound. A repeat needs new poses, because the
  same poses give the same pictures.
- **Disturbed:** every calibration in which the cube slipped by 0.5 mm or more, or gripper poses were wrong by 1 mm or more, has to be repeated. In 32 of
  110 such rigs with a result (29 %) the fit would have been usable. That is the price for not letting the others through. How often a real run is disturbed is unknown. In
  the simulated renders the cube is placed exactly, so this cost should not arise there.

## 7. The new edge finder on saved rendered images (step 8, nominal sensor, nothing tuned)

| | Step 17 finder | Native samples | Line |
|---|---|---|---|
| spread, metered frames / 0.4 | 0.27 / 0.27 px | 0.13 / 0.12 px | at most half: met |
| mean distance | 0.09 / 0.07 px | 0.08 / 0.05 px | within 0.1 px: met |
| edges found | 64 / 54 % | 47 / 37 % | at least 0.8 times: **missed** (0.74 / 0.67) |

- On rendered images the spread is **twice the synthetic 0.06 px**, and fewer edges are found. The figures of §6 may not carry over.
- The low camera finds only 17 % of its edges there. d3 refuses below 15 %. **A refusal of R1 for this reason is a real possibility.**

## Tests

All step-17, 18 and 19 test files passed on 2026-12-22, among them 11 for the native finder, the response and the pose shifts. After that only limits and an
upper bound for a reported number were changed.

`step18_s1_from_renders.py` now uses the native finder and d3. It loads without error, but it has never run on data, because no R1 images exist.

## Next

R1 can be rendered once PR3 is closed in the decision log. It is the first real test of S1. Expect a refusal more often than the synthetic 1 in 15, and name
a second set of poses beforehand.

## Note of 2026-12-23, after the independent review (`d3faf9d3`)

The text above is unchanged. It has to be read with these corrections.

1. **"0 of 78 bad rigs accepted" covers more than R1 can use.** 30 of the 78 are narrow sets of 20 poses, which R1 does not have. Without them it is **0 of 48, at most 6.1 %** (one-sided 95 %).
2. **d3 refused every disturbed rig that gave a result: 110 of 110,** good or bad. The test shows that d3 notices these disturbances. It does not show that d3 tells a fit just outside the lines from one just inside.
   "No bad rig lay close to the limit" is true for the uncertainty only. In error, six bad rigs were within 20 % of a line.
3. **No acceptance or refusal rate may be claimed for rendered images.** "28 of 30" and "1 in 15" hold for the synthetic pictures only. With edges as sparse and noisy as on the saved renders, the reviewer saw d3 refuse 4 of 5 good
   rigs. A refusal of R1 is the likely outcome. The sentence "The figures of §6 may not carry over" is too weak: they do not carry over.
4. **The start value was tested on easy pictures only:** cut-outs centred on the true place of the cube, with a flat background and plain fingers, without robot, table or shadows. R1 is the first test on full rendered pictures.
5. "Good" in section 6 means the six lines of the protocol. The plan also asks for the sticker shift and the robot silhouette. Those were not measured; `step20_score_r1.py` measures them for R1.
6. **An error that all poses share can pass.** With arm positions 0.2 % too long, 3 of 4 bad calibrations were accepted (reviewer). See `STEP20_R1_PROTOCOL.md` section 7.
7. Section 3 gives R1 160 renders. Since step 20, R1 is up to 320 (set A, and set B if A is refused) and one trial state has 4: `STEP20_R1_PROTOCOL.md`.
