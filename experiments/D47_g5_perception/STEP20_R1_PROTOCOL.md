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

## 9. Addendum of 2026-12-23, after the review `785bff29` (READY WITH CHANGES)

**No R1 picture exists, and none has existed.** Written and pushed before the code that carries it out. Where it differs from the text above, this addendum counts. d3, both sets and the ten lines of §4
stay as they are.

**9.1 No second fit (replaces the repair clause at the end of §2).** Once a result file says CALIBRATED or NOT_CALIBRATED, that fit is never made again, whatever the reason. Result files are never deleted, moved or
replaced. A programming error found later is reported as an error. The result then stands as it is, or is declared "no valid result". It is never a second try; a new test needs new seeds and its own protocol. A repair and
a new start are allowed only if the program stopped **without** a result. Every result records the git commit, the files that differ from it (R1 is not fitted if there are any) and the SHA-256 of the pictures. A ledger keeps every start
and every verdict, so that a missing result file does not open the way again.

**9.2 Trial render, before set A.** One state, 4 pictures, only to see that the simulator part works. It is **never fitted and never scored.**

- State: seed **34727**, pose 0 of the R1 stream, first draw that arm A reaches, solved cube, arm B away, exposure 0.4, its own grip offset. The seed belongs to neither set. Its labels may be opened.
- Checked by program: four different pictures, 640 x 480, none black (mean level at least 10, s.d. at least 5, of 255); at least five coloured sticker regions in at least three cameras; at the label cameras at least 20
  sticker edges found in at least three cameras, with a mean distance within 0.15 px in each of these (this fails for a flipped, shifted or wrongly scaled picture); all files can be read by the loaders of fit and score.
- Looked at by eye: picture upright, cube held by arm A and visible, arm and light plausible. The low camera may be partly covered.
- If it fails: stop, find the error, commit the repair, repeat the trial. The limit is now **1,732** renders for one trial; every further trial adds 4 and is reported.

**9.3 Pictures without a fit.** Before each fit the program checks, without labels: 160 different pictures per set, right size, none black. A failure means **"no valid pictures", not a verdict.** The files are then kept under a new name,
the cause is reported, and the part is rendered again after a committed repair.

**9.4 A lost part.** A part that stopped before its inputs file was written gave no data. It is started again from the beginning with the same command and the same code. Each stop is logged with its reason. Lost renders are reported and
do not count towards the 320. Nobody looks at leftover pictures. The poses are the same, and a repeat must give the same pictures: the script logs a checksum for every picture and stops if a repeat differs.

**9.5 R2 to R4 need a good score.** They refuse to render unless `results_step20_r1_score_nominal.json` says accepted and good. R3 and R4 also need the very file that was scored (same checksum).

**9.6 Known risk: the arm covers the cube for the low camera.** By the reviewer's ray test, arm A hides some stickers from the low camera in **37 of 40 poses of set A and 35 of 40 of set B**, half or more in 6 and 7, all in 2 and 5. Its
share of edges was already 0.153-0.167 on saved renders, against the limit 0.15. So R1 may be refused for "too few edges". **Set B cannot cure that,** because the share is a median over the poses. B is rendered all the same after any refusal; this keeps the rule simple.

- Poses, cameras and d3 are **not** changed for this reason now.
- If it happens, R1 is reported as **refused**. New poses or camera places are then a new step with its own protocol, written before any new picture.

**9.7 Comparison with the limits** uses unrounded values. Rounding is for display only.

**9.8 For the report.** d3 was never tried with 80 poses on a bad rig; this is said if the joint fit decides. The silhouette line is the calibration's part only, not a check against pictures.

## 10. Addendum 2 of 2026-12-24: gaps found by reading the protocol again

**Still no R1 picture and no trial picture exists.** Written and pushed before the code that carries it out. d3, both sets, the trial state, the ten lines and the decision tree stay as they are. Only what the text left open is settled here.

**10.1 What R1 is.** R1 is development, unscored. "S1 passed" in §3 means only: R1 met every line once. It does **not** meet gate item 1 of G5 and does not replace stage S1 of the plan, which is registered later with its own seeds.

**10.2 Three kinds of outcome.**

| Outcome | When |
|---|---|
| **pass** | d3 accepts (A, or A and B together) and the score says good on all ten lines |
| **fail** | d3 refuses the last fit; or d3 accepts and at least one line is missed |
| **no reading** | no verdict exists: "no valid pictures", a repeat that gives other pictures, a program stop that is not repaired; or d3 accepts and a line cannot be measured (score "good: null") although no other line is missed |

"No reading" is never reported as a fail or as a pass. If the pictures of a repeated part differ, the run stops there: no more renders until the cause is known.

**10.3 What may be looked at.** The four trial pictures and their labels: yes, by anyone. **Pictures of set A and B: by nobody before the final verdict;** only the program check of §9.3 sees them. Trial pictures count as R1 pictures for the rule on d3: nothing is changed because of them, also if the
low camera looks badly covered or finds few edges. They can only show that the render script is broken.

**10.4 The run without sensor noise** (`none`) is made, if at all, only after the nominal score is committed.

**10.5 Walk-through after the trial, before set A.** Another test of this project stopped at its very end while saving, because only stand-ins had been tried. So the trial files are taken through the whole chain, saving included. The one real state is copied 40 times into a separate
folder. The fit program has to refuse it for lack of motion and has to save that result. The scoring then gets a made-up calibration, the label cameras moved by a known 0.5 mm, and must return this number and write its report. **This is no fit and no score of the trial:** its input is one state and a known answer. If it fails,
the code is repaired and committed before set A exists.

**10.6 Approval.** R1 runs beside the user's other project only with the user's own yes for it (P-201 (3); P-218, P-219 and P-231 are exceptions for other runs). The launcher asks for the number of that row. The row covers the trial and R1, at most 324 renders. **R2 to R4 need their own yes.**

**10.7 Start and stop.** One launcher, `run_r1.sh`, one step per call, in the order of the run card. It refuses a step whose predecessor is missing or whose result file is not committed. A step that took longer than its time limit (render 40 minutes, others 20) is ended and counts as a program stop. Exit code 0
means "step finished"; a refusal by d3 is a finished step.

**10.8 Files outside git.** The robot model and its meshes are not in the repository. Their checksums are written down before the trial and checked before every render step. The render script also checks that all project files it has loaded are the committed ones.

**10.9 Added on 2026-12-24 after the second check** (`docs/REVIEW_R1_PREPARATION_2026-12-24.md`, `g4-decision-audit` `9db8e8e8`) and the user's yes (P-232). **No R1 picture and no trial picture exists yet.**

- **Set A refused and no joint verdict** (set B has no valid pictures, a fault, or nobody goes on): **no reading**, reported together with the refusal of A. B is always rendered after a refusal.
- **A finished score is final.** The scoring may be repaired only while no score file exists. After that the first score stays, and an error found later is reported beside it. The same sets are never scored a second time.
- **The walk-through (§10.5) also sends the trial's four real pictures through start values, edge fit and uncertainty,** as "runs to its end and can be saved" only. One state cannot give a calibration, so the numbers mean nothing. They are not printed and not kept, and nobody is told whether a start value was found.

## 11. Trial stopped, 2026-12-24

**The trial ran at 21:09Z (16:09 local) under P-232 and stopped by its own check, exit 1.** 4 pictures were rendered in 9.9 s by the committed code `2c140029`. **Set A was not rendered. No value of set A or B exists, and nothing was fitted.** Settings, sets and limits are unchanged.

- Rendering works: four different pictures, right size, none black, coloured stickers in all four cameras, 36 robot shapes readable.
- Two of five tests failed: "sticker edges found in at least three cameras" and "edges where the label cameras expect them" (the second one also asks for three cameras with 20 edges).

| Camera | Edges found | Mean distance |
|---|---|---|
| 0 | 19 of 54 | 0.019 px |
| 1 | 22 of 72 | 0.077 px |
| 2 | 36 of 36 | 0.029 px |
| 3 | 13 of 80 | 0.14 px |

- Looked at by eye (coordinator): upright, arm A holds the cube, nothing broken; the cube is small, the fingers cover a good part, and it is dark in cameras 1 and 3.
- By the run card this is a STOP. Set A stays closed until the cause is written down and the next step is decided. The analysis is in `STEP20_TRIAL_ANALYSIS.md`.

### 11.1 The second rule of the trial check, 2026-12-24 (P-235)

**The first check was wrong: it did not count covering. This rule was written after the trial had stopped and after its pictures were seen; its limits, too, were chosen after seeing them** (wording: second reader, `docs/REVIEW_R1_PREPARATION_2026-12-24.md`,
`g4-decision-audit` `7cacaac7`). Every report of R1 says so. Set A did not exist then. It replaces the tests of §9.2 by program; looking at the pictures stays.

An edge counts if it lies inside a face, nothing covers it, and the sticker is not seen too flat; this is worked out from labels and shapes only. Passed if, on the same four pictures:

1. in at least three cameras: 8 or more such edges, at least 75 % found;
2. in at least three cameras: common shift, scale and turn of the found free edges, fitted together, each at most 0.25 px (scale and turn at 40 px from the cube's middle; at least 8 found free edges are needed for the fit);
3. in **every** camera: at least 90 % of the free stickers show the colour that the labels name;
4. as before: four different pictures, right size, none black, shapes readable.

The check must stop every spoiled copy of the list in `tests/test_perception_step20_trial.py` and pass the unchanged pictures. **A pass shows that rendering, labels and cameras fit together, nothing about R1.**

- **It is applied once,** to the four stored pictures, without a new render. **If it fails: STOP. There is no third rule.**
- By design it lets pass: a shift of 0.2 px, a blur of 0.5 px. **It also does not notice one single camera that is 1 mm or 1 degree off,** because three cameras are enough for tests 1 and 2. The four cameras come from one list in one program, so a fault in only one is unlikely.
- A stopped trial can be passed over only this way: the gate and the render script ask for a pass of this rule, made by the committed check on the four stored pictures. The gate also asks for the user's rows P-232 and P-235, and before set A for the commit in which the second reader agrees with exactly this check.
- **How likely is a refusal?** The words "the likely outcome" at the top of this protocol are out of date. After the trial: **open. Set A alone about even or worse, both sets together better, start values unknown.**
