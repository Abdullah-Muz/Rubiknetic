# D47 step 21, R1b: a second calibration test with 160 new poses

**DEVELOPMENT; UNSCORED; no picture of R1b exists. 2026-12-24.** The coordinator chose the way (one new test, 160 poses, d3 unchanged); **the user has not been asked yet**. The other
way, judging the uncertainty at the cube, is kept apart in `S8A_CUBE_LINE_PROPOSAL.md` and plays no part here.

## 1. What is known, and what this test can no longer claim

- `FACT` R1 (P-237) was NOT PASSED: d3 refused set A and the joint fit of 80 poses, for the uncertainty of camera 3 alone (two s.d. of its position 1.23 mm, line 1.0).
- `FACT` R1b is a **second try after a fail**. The number of poses (160) and the kind of poses were chosen **after** R1's result, its labels and its errors were seen. Finder, d3, fit,
  the ten checks, the lines, cameras, light and exposure are the ones of R1.
- Therefore a pass of R1b is always reported together with R1's fail, as "d3 passed with 160 chosen poses after failing with 80 random ones".

## 2. The poses: rule, written before any number for 160 poses was computed

1. Candidates: draws k = 0 to 79 (attempt 0) of the R1 stream of the development seeds 34728 to 34731, not used before as seeds of R1 (not in R2 either). Draws that arm A does not
   reach are left out.
2. For every candidate: the sticker edges each camera is expected to see, with arm, fingers and stand covering, from planned joint angles, the trial's camera list and the trial's robot
   shapes (`step20_forecast.one_pose`). No picture of R1 enters; R1's **factor** (d3's own s.d. over the forecast, per camera and value) does.
3. Choice of 160: the candidate that lowers the worst value over its line, over all cameras and all five values, is added, 160 times; then single exchanges while they help. The aim is all
   cameras, not camera 3, because camera 1 got worse with poses chosen for camera 3.
4. Compared with it, for the record: the first 160 reached (no choice), and the 160 in which camera 3 sees most. **The rule's set is taken whatever the table shows.**

## 3. Does d3 become blind at 160 poses? (synthetic; written before its code)

Reason: d3's uncertainty gets smaller with more poses, and in R1 it was the only check that refused. An error that all poses share does not get smaller.

- **Rigs.** The trial's four cameras, the poses of section 2, a random grip offset, the edges that section 2 expects to be free. Distances instead of pictures. Errors like R1's: a part that
  repeats at the same sticker edge of the same camera (s.d. 0.15 / 0.11 / 0.11 / 0.09 px), a mean of 0.08 px outwards, a shift common to a picture (4 / 9 / 4 / 15 % of the variance), and the
  rest as scatter with some large values, so that the total s.d. is 0.21 px at most; edges found at the trial's rates; the finder follows the prediction so that the measured response is
  about R1's 0.5 to 0.62.
- **The real decision code** (`step18_rig_fit.calibrate`, settings d3) runs; only colour regions, camera start and point fit, which need pictures, are replaced by a start 2 mm and 0.2
  degrees off the truth. A rig is bad if the fit is outside any S1 line.
- **Kinds.** ok; slip (0.5 to 2 mm at one pose); poses (1/8 to 1/2 of them 1 to 5 mm wrong); narrow (all movements shrunk to 0.2 to 0.5); drift (cube slides 0.5 to 3 mm over the set);
  camera (one camera moves 0.5 to 3 mm at one pose); arm (all lengths 0.05 to 0.4 % wrong); joint (one of joints 2 to 6 has a zero error of 0.02 to 0.2 degrees).
- Every rig with 80 poses (every second one) and with 160.
- **Stop rule.** The kinds slip, poses, narrow, drift and camera: if at 160 poses **two or more** bad rigs are accepted, or one bad rig is accepted that is outside a line by more than
  half of the line, d3 counts as blind; then R1b is not prepared further and the coordinator is told. The kinds arm and joint are known to pass d3 at 40 poses already (review probes);
  they are reported with sizes, at 80 and 160, and decide nothing here, because in R1b the arm's lengths are exact and the labels show such an error.

Order, stated openly: the program for section 2 (`step21_poses.py`) was written before this page was pushed and had computed the reach and the visible edges of the candidates; no
uncertainty for any choice of 160 poses had been computed.

### 3.1 Settings of the synthetic test, fixed after two tuning rigs (seeds 0 and 1000, not counted) and before the counted ones (2026-12-24)

- The first version of the errors (one bell curve) held the cameras far too loosely: response 0.2 where R1 had 0.50 to 0.62. R1's errors have a narrow middle (0.10 to 0.12 px) and a
  few large values (s.d. 0.14 to 0.21 px). Now a tenth of the errors, repeating or not, comes from a wide part. Result at the true cameras: middle 0.08 to 0.12 px, s.d. 0.13 to 0.21 px,
  found 40 / 41 / 67 / 42 %, response 0.44 to 0.64. That is close to R1.
- "narrow" with movements shrunk to less than 0.36 is refused at once because the tilts are too small; that tests nothing. The range is now 0.36 to 0.65.
- Counted rigs: seeds 2001 onwards, every kind, 160 poses first, at least 12 seeds; then the same seeds with 80 poses as far as time allows. The poses are the ones the rule of section 2 chose
  (`results_step21_poses.json`: worst forecast value 0.81 of its line, position of cameras 0 to 3 two s.d. 0.38 / 0.47 / 0.31 / 0.81 mm; without a choice 0.93; most edges for camera 3 0.84).

## 4. Stopped, 2026-12-24

The stop rule of section 3 is met (`STEP21_BLIND_RESULTS.md`): one rig with a camera that moved was accepted at 160 poses with an error of 1.89 times a line. **R1b is not prepared further.** Outcomes, run card
and decision row are not written. The launcher exists, but its gate stays closed.
