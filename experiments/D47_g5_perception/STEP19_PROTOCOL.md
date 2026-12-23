# D47 step 19 protocol: R1 changed, render guard, cause of the low uncertainty (DEVELOPMENT; UNSCORED)

Written, committed and pushed on 2026-12-23 **before any step-19 code or number**. Reason: `REVIEW_D59_STEP18_INDEPENDENT.md` (`7a00f027`) and
`SLIP_ACROSS_CARRIES.md` (`b6ff3d02`, branch `g5-plan-from-camera`). No render, no MuJoCo. The plan v2.1 is not edited.

**Already seen:** all step-18 results; the reviewer's counts on step-9 images (67 of 1,204 colour regions wrong at full exposure, 5 of 963 in the
metered frames; metered factors 0.38-0.72, low camera 1.0). Nothing of the parts below has been computed.

**Limits:** one Python process, under 500 MB, `nice -n 10`, under 10 minutes a run, at least 6,000 MB available in WSL.

## 1. Render guard

`PILOT_DONE` is no longer used. Rendering is refused unless all hold, checked at the start and before every state:

- `docs/DECISION_LOG.md` on `main` has a row whose title says that the PR3 result is recorded (the form of P-207), whose text says the run state is
  COMPLETE or the pilot is closed, and whose status is APPROVED (USER ...). Rows about launching or planning PR3 do not count.
- No Rubiknetic runner is alive: any Python process of this project, with or without MuJoCo, and any project launcher script. A process that
  cannot be inspected counts as alive. At least 6 GB is available; a wait for memory ends after 10 minutes with a stop.

Tests use made-up logs, git folders and process folders.

## 2. Exposure for R1 and R2 (saved step-8 images first)

- **Data:** the 4 step-8 states: 16 metering frames and 14 shorter frames of the same scenes (factors 0.25-0.86). They are in neither set K nor
  set T. Set T (steps 9, 10) is not opened. The shorter frames are scaled down in software to 0.6, 0.5, 0.4, 0.3 and 0.2, where the frame itself is not
  brighter-limited (factor ≤ that of the frame), then get the nominal sensor noise. Light in these states is 0.6-1.7 times nominal; the
  factor times the light is reported too, because R1 has nominal light.
- **Measured at the label pose with the design cameras (scoring side):** share of colour regions right; orange read as yellow; share of edge points
  found; s.d. and mean of the edge distance; the same for the darker half of the sticker edges.
- **Choice rule:** the largest factor of 0.6, 0.5, 0.4, 0.3 with no orange read as yellow, ≥ 95 % of regions right, and edge share and s.d. no worse than
  10 % against the full exposure. If none passes, 0.4 is taken and the failure is stated. The contrast limit of the edge finder (0.12) may be
  scaled with the exposure; both versions are reported.

## 3. Changed render lists

| | Content | Renders |
|---|---|---|
| R1 | 40 poses, ±120 mm, tilts to 35°, one exposure from §2 | 40 x 4 = 160 |
| R2 | the same for three moved rigs (≤ 1.5°, 1.5 %) | 480 |
| R3 | unchanged | ≤ 288 |
| R4 | 40 pairs: 16 inside one gripper pose (8 allowed, 8 harmful); 24 before and after a carry of 120° (12) or 180° (12): each 4 without slip, 4 allowed, 4 harmful | ≤ 640 |

- The gripper poses of the carries are the grasps of the compiled plans (`n-y:y+z` to `n-x:y+y`, 120°; `n-y:y+z` to `n+z:y-y`, 180°). The cube centre stays.
- **Reach without MuJoCo:** a small kinematics of arm A read from the robot's model file. It must reproduce the two stored grasp solutions
  (gripper pose within 0.01 mm and 0.001°). Then every R1, R2 and R4 pose is solved (error < 0.01 mm, ≥ 3° from every joint limit); a draw
  that cannot be reached is replaced by the next draw, and the spread really reached is reported. Contact is checked only coarsely (links as
  lines against table, stand and arm B). The exact check stays in the render script.

## 4. Why is the uncertainty too low?

Fact to explain: 47 of 140 (narrow) and 32 of 160 (wide) camera errors are beyond three leave-one-out s.d.

- **H1** the fit has not converged; **H2** it depends on the start; **H3** the formula or its linearisation is wrong; **H4** the edge finder has errors that
  repeat from pose to pose (geometry, light, sensor pattern), so poses are not independent; **H5** the choice of points (robust weights, search
  range) follows the current estimate and hides the error; **H6** the sensor's colour mosaic.
- **Method:** change one thing at a time on tuning rigs: start at the truth; more sweeps; exact edge distances with independent noise instead of
  images; images without noise; without mosaic; finer ray casting; no shading; no fingers; search always from the true projection.
- **Called found only if** taking the cause away brings the errors beyond 3 s.d. to ≤ 2 % and putting it back alone brings them back.
  Otherwise "not found".

## 5. Acceptance rule and its test

- The rule may change once the cause is known. Tuning seeds 0-19 (good) and 20-59 (bad); at most six configurations, all listed.
- **A rig is good if the fit lies inside every line of the plan (0.25°, 0.5°, 1 mm, 2 px, 0.5 %, 0.35 mm at the cube), bad if not.** What
  was done to the rig does not decide this.
- **Final seeds, once:** 200-229: 30 ordinary rigs of the new R1 kind. 300-389: 90 disturbed rigs, 30 each: the cube slips by 0.5-2 mm at a random pose;
  5-20 gripper poses are recorded 1-5 mm wrong; a narrow set (±30-60 mm, tilts to 15-25°, 20 poses).
- **Lines:** good rigs accepted ≥ 80 %. Bad rigs accepted 0, with at least 59 bad rigs that reached a result (one-sided 95 % bound ≤ 5 %).
  Rigs refused before any image is used, or without a start value, are counted apart and give no evidence.
- Reported without a line: how many accepted rigs meet the 0.10 mm at the cube proposed for the slip test across carries.
- Images are cut out around the cube to save memory and time. They stay **synthetic**: errors a disturbed rig hides in all poses alike
  (wrong cube size, wrong arm scale) are not in the test and cannot be seen by this fit.

## 6. Reporting

`STEP19_RESULTS.md`, small `results_step19_*.json`, tests in `tests/test_perception_step19_*.py`. Missed lines and aborted runs are listed.

## 7. Addendum of 2026-12-23, written before any final seed was run

**No final result was known.** `results_step19_accept_d3.json` holds tuning seeds only (10-15, 44-52). Approved by the coordinator.

- **30 more disturbed rigs, seeds 390-419** (same three kinds in turn). Reason: 19 of 33 disturbed tuning rigs were bad with a result, so the planned 90
  would give about 52, and §5 needs 59. The final set is now 30 ordinary and 120 disturbed rigs.
- If fewer than 59 bad rigs with a result still come out, that is reported and no more is claimed than the count supports. **There is no third batch.**
- Settings d3 (`58ec9a63`) are not changed by anything that follows, part 4 included.
- Also reported: refused rigs that were disturbed but good, as a cost.

**New finder on saved images (part 4, before the final rigs).** The four step-8 states of §2, nominal sensor, at the label pose; the metered frames and
the software-scaled 0.4 frames, contrast limit 0.12 x exposure. Compared with the step-17 finder on the same frames. Nothing is tuned on them.
Lines: spread (robust s.d.) at most half of the old finder's; mean distance within ±0.1 px; at least 0.8 times the share of edges that the old
finder finds. If a line is missed, the synthetic results of §5 may not carry over to rendered images, and the report says so.
