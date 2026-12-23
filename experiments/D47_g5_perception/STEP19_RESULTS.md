# D47 step 19: INTERIM results (DEVELOPMENT; UNSCORED; 2026-12-23)

Protocol `STEP19_PROTOCOL.md` (`e6d5be01`). **Not finished:** runs were stopped because the laptop was on battery. No final seed was used. No
render, no MuJoCo. Sections 3 and 4 are synthetic.

| Part | State |
|---|---|
| 1 render guard | done, tested |
| 2 exposure | done; one line missed |
| 3 render lists, arm reach | done, tested without MuJoCo |
| 4 cause of the low uncertainty | **strong indication, not yet "found"** by the protocol: nearly all from one rig |
| 5 acceptance test | **open.** Two ordinary rigs accepted with the newest configuration, no bad rig finished |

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

`INFERENCE`, from tuning rig 0 (exact distances: rigs 0 and 1). "Beyond 3" counts camera errors above three estimated s.d., of 20.

| Change | Beyond 3 | Median error / s.d. |
|---|---|---|
| none | 4 | 2.3 |
| exact distances instead of pictures (2 rigs) | 1 of 40 | 0.8 |
| no sensor at all | 0 | 1.0 |
| no colour mosaic | 1 | 1.7 |
| no fingers / no shading | 6 / 3 | 2.4 / 1.6 |
| s.d. corrected for the real response of the edges | 0 | 1.1 |
| the same, robust cut 1.0 / 1.2 / 1.5 px instead of 0.7 | 2 / 2 / 1 | 1.0 / 1.0 / 0.8 |
| the same, without random noise but with the mosaic | 1 | 0.9 |
| **edges on native colour samples** | **0** | **0.6** |

Two things work together:

1. **The colour mosaic scatters the edges.** Three of four red and blue values and half of the green ones are interpolated. The edge finder reads
   them as measured. Its spread is 0.27 px; on pixels that really carry the colour it is **0.06 px**. Random noise hardly matters, so averaging
   pictures would not help.
2. **The fit believes its data too much.** With that scatter many points lie near the robust cut, and the finder partly follows the prediction. The
   data hold the cameras only 0.35-0.47 times as firmly as the formula assumes, so the s.d. was about 2.5 times too small.

Not the cause: the fingers, the shading, the start. My step-18 guess of a common edge shift is not supported either.

**New:** `step19_native.py` fits one blurred edge per sticker side to native samples only. It needs the declared pixel format, which the plan allows.
Camera position error on rig 0: 0.04-0.20 mm instead of 0.08-0.86 mm.

**Still needed for "found":** the same table on more rigs.

## 5. Acceptance (tuning seeds only)

| | Rig | Result |
|---|---|---|
| d1: old finder, corrected s.d. | 0, 1 (good) | both refused |
| | 3 (bad by itself: 1.27 mm) | refused |
| | 20 (slip 0.83 mm), 21 (18 poses 2.8 mm wrong) | both refused |
| d2: native samples | 0, 1 (good) | **both accepted**; worst camera 0.20 mm, cube 0.013 mm |

- With an honest s.d. the old finder can hardly accept a good rig: three s.d. are about 1.6 mm against the 1 mm line.
- New measure: the place of the cube in the gripper, pose by pose. The 0.83 mm slip shows as a step of 0.85 mm; good rigs show 0.01-0.04 mm. No limit
  is set yet.
- **No number for the share of bad rigs accepted exists yet.**

**Aborted, not results:** d2 on rigs 20 and 21 (time limit of the call) and on rigs 2, 22 and 23 (stopped for the battery).

## Tests

- 43 passed: arm kinematics 4, render lists and guard, and the step-17 file, which was not run again in step 18.
- 12 passed: step-18 rig fit 9 and step-19 pictures 3. **The rig fit was changed after that** (response, pose shifts) and not tested again.
- `step19_native.py` has no test file yet.

## Next, once Python may run

1. Repeat the tests; add tests for the native finder, the response and the pose shifts.
2. The cause table on more tuning rigs.
3. Tune d2 on tuning rigs, bad ones included, and set the limits for single poses and steps. Then the 120 final rigs, about 2 minutes each.
4. Check the native finder on the saved step-8 images, and use it with the scaled contrast limit in `step18_s1_from_renders.py`.

**Do not run R1 before 1 to 4 are done**, whatever the guard says.
