# D47 step 20 protocol: R1, the first real test of the S1 calibration (DEVELOPMENT; UNSCORED)

Written, committed and pushed on 2026-12-23 **before any step-20 code and before any R1 picture exists**. Reason: `REVIEW_STEP19_2026-12-23.md`
(`d3faf9d3`, READY WITH CHANGES) and the coordinator's decision on a refusal. The plan v2.1 is not edited.

**What is known:** the synthetic results of steps 18 and 19, and the reviewer's probe with edges as sparse and noisy as on rendered images: d3 refused 4 of 5 good
rigs, all for uncertainty. **A refusal of the first set is therefore the likely outcome.** It would not be a program error.

## 1. The two sets, fixed now

| | Seed | Poses | Renders |
|---|---|---|---|
| **Set A** | 34722 | 40, ±120 mm, tilts to 35° | 160 |
| **Set B** | 34726 | 40 other draws from the same ranges | 160, **only if A is refused** |

- Same four cameras (design rig), same exposure (0.4), same light. **The same grasp:** the cube sits in the gripper as in set A, so both sets have one unknown place.
- Unreachable draws are replaced by the next draw of the same stream. This happens before any picture exists or at render time for contact, never because of a fit.
- Settings: d3 as committed in `58ec9a63`. **d3 is not changed after an R1 picture has been seen.**
- The nominal sensor decides. The run without sensor noise (`none`) is a description and changes nothing.

## 2. Decision tree

1. Render A. Fit A once with d3, nominal sensor.
2. **A accepted:** B is not rendered. Go to scoring.
3. **A refused,** for any reason, a missing start value included: render B. Fit **A and B together, once,** 80 poses, d3. B is never fitted alone.
4. That verdict is final, whatever it is. There is no third set, no subset, no second noise draw and no other setting.

A crash is not a verdict. A programming error may be repaired while the labels are closed; the repair and its reason are committed before the fit is
repeated, and it may not touch d3.

## 3. What each result means

| d3 says | Scoring says | Meaning | Next |
|---|---|---|---|
| accepted | good on every line | S1 worked **once**, on the design rig, in simulation. No rate follows from one case | R2, then R3 and R4 with this file |
| accepted | not good | **d3 is not safe on rendered images.** The file is not used | R2-R4 stop. A new rule needs new protocol and new pictures |
| refused | the fit was good | S1 not passed. The fit works, the rule or the data are too weak for it | S1 stays open. More or better edges need a new step |
| refused | the fit was not good | S1 not passed, and the refusal was right | the same; the cause is looked for in the scoring report |
| refused, no start value | nothing to score | S1 not passed. The colour detector fails on full pictures | the start needs work |

- In all refused cases R3 and R4 cannot start, because they need an accepted file.
- "S1 passed" is said only if d3 accepts **and** every line of §4 is met. R1 becomes development data after scoring in any case.

## 4. "Good": every line of the plan (v2.1 §2.2)

| Line | Limit | Measured how |
|---|---|---|
| across the axis, roll, position, principal point, focal length | 0.25°, 0.5°, 1 mm, 2 px, 0.5 % | each camera against the label camera |
| cube | 0.35 mm | largest corner displacement at the 9 places of step 18 |
| edge residual | 0.5 px | from the fit |
| **mean sticker shift** | **3 px** | centres of the stickers that face the camera (step-9 definition), true cube poses, projected with fitted and label camera. The mean shift vector per camera and pose; the worst counts |
| **sticker residual** | **0.5 px** | largest distance left after the mean shift is removed; the worst counts |
| **robot silhouette** | **2 px, 99th percentile, near the cube** | see below |

**Silhouette without MuJoCo at scoring.** The render script saves, on the label side, the visible robot shapes (vertices, triangles) once and their world poses for every state. The
scoring script finds the outline edges of every shape as seen by the label camera (one neighbouring triangle faces the camera, the other does not). It projects their middle points with both
cameras and takes the shift across the edge. "Near the cube" = within 1.5 times the cube's largest projected corner distance from its projected centre. Percentile per camera over all
poses; the worst camera counts. Outline edges hidden behind other parts are included. This measures the calibration. It does **not** check the shapes against the picture; that would need extra
segmentation renders, which are not planned.

## 5. What is opened when

| Moment | Opened |
|---|---|
| fit | pictures, inputs file (gripper poses, exposure), nominal grasp, cube sizes, colours. The guard blocks labels, design calibration, render scripts and MuJoCo |
| after every fit | its result file is committed before anything else happens |
| labels and robot shapes | **only after the final verdict** (A accepted, or A and B fitted together). The scoring script refuses earlier |
| scoring | reads the finished result file, never writes to it, and has no way back into the fit. Also a refused fit is scored |

If A is refused, only d3's own report is looked at before B is rendered. It cannot change B.

## 6. Also reported by the scoring, without a line

Errors in units of the reported s.d. (honest would be about 5 % beyond two and none beyond three); the fitted place of the cube in the gripper against the label; the edge distances at the true cameras: spread, mean, share, and
how much of them repeats from pose to pose. The last one tests the assumption behind the reviewer's probe.

## 7. What R1 cannot show

- **A wrong arm scale.** The reviewer made the arm positions 0.2 % too long: 3 of 4 bad calibrations were accepted. The pictures cannot show such an error, because the arm is the only ruler for the camera positions. In R1 the
  simulated arm is exact, so the case does not occur. **Whatever R1 gives, it rules out the claim that S1 would notice an arm whose scale is slightly wrong,** and every claim about camera positions on a real robot without an outside length
  reference. This is not solved here.
- Likewise exact in R1, so not tested: cube size, lens distortion, a cube that slips during the calibration.
- An acceptance rate on rendered images. R1 is one rig.

## 8. Limits

At most 320 renders for R1 (160 if A is accepted), so at most 1,728 for R1-R4 instead of 1,568. One process, at least 6 GB available. Rendering only when the guard of step 19 allows it.
