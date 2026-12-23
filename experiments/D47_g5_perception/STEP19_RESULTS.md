# D47 step 19: INTERIM results, parts 1 to 4 and tuning (DEVELOPMENT; UNSCORED; 2026-12-23)

Protocol `STEP19_PROTOCOL.md` (`e6d5be01`). **Not finished:** the final seeds have not been used, and the new edge finder has not been tried on
rendered images. No render, no MuJoCo. Sections 4 and 5 are synthetic.

| Part | State |
|---|---|
| 1 render guard | done, tested |
| 2 exposure | done; one line missed |
| 3 render lists, arm reach | done, tested without MuJoCo |
| 4 cause of the low uncertainty | **found** by the protocol's rule, on 8 tuning rigs |
| 5 acceptance test | tuning done, settings d3 fixed; **final seeds open** |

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
  against 29 %). **`step18_s1_from_renders.py` does not do this yet.**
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

## 5. Acceptance (tuning seeds only)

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
- **The final test as planned would probably miss its own size.** 19 of 33 disturbed tuning rigs were bad with a result. That gives about 52 of 90, but
  59 are needed. `PROPOSAL`: 30 more disturbed rigs, seeds 390-419, decided before any final seed is run.

**Aborted, not results:** d2 on rigs 2, 20, 21, 22 and 23 on 2026-12-22 (time limit, battery); all were run again. One crash was repaired: a pose without
any fitting edge now counts as unknown. The d2 results from before that repair were discarded and repeated.

## Tests

All step-17, 18 and 19 test files passed on 2026-12-22, among them 11 for the native finder, the response and the pose shifts. After that only limits and an
upper bound for a reported number were changed.

## Next, once Python may run

1. Native finder on the saved step-8 images, with the contrast limit scaled to the exposure, and its use in `step18_s1_from_renders.py`.
2. The final rigs, once, with d3.

**Do not run R1 before both are done**, whatever the guard says.
