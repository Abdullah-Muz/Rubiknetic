# D47 step 23: result of R5. PASS, and the camera moved on purpose was NOTICED

**DEVELOPMENT; UNSCORED; simulated pictures; one run, 2026-12-25, 11:51 to 12:07 local time.** Approved by the user in P-247; recorded in P-249 and P-252 (`main`); confirmed by the second reader (`docs/REVIEW_R5_RESULT_2026-12-25.md`, `2277faec`).
Rules: `STEP23_R5_PROTOCOL.md` (`495138f2`). Data, unchanged: `results_step23_r5_score.json` (`0bfb8831`), `results_step23_r5_moved.json` (`6fe90fc1`), verdicts and run log in `out/`. All numbers here are read from these files.

## 1. What may be said

> Once, in simulation, for the camera placement of R1 and a pose list checked beforehand, checker d5 accepted a calibration from rendered pictures, and it placed the cube correctly to within 0.35 mm. One bad setup was shown to it, with a camera moved on purpose: noticed. R1 before it was not passed.

**To be said with every report of R5** (protocol section 1; points 2, 4, 6 and 9 and the replaced poses were missing in P-249):

1. **R1 was not passed** (P-237).
2. d5 is the **third development** after R1's result had been seen: choice and number of poses, blindness test, checker d5. d5 would also accept R1; that is no evidence.
3. Before R5, d5 had been tried only on made-up numbers (P-244).
4. **The pose list was checked beforehand:** every camera must see the cube. The result holds only for such lists.
5. Arms: not measured, exact in the simulation. Wrong arm lengths would not be noticed.
6. **The first poses shown again had nothing to find in the PASS:** 32 of 32 pictures were the same bit for bit. This test of d5 was exercised only by the camera moved on purpose.
7. The plan's line of 1 mm for each camera's place no longer decides (P-247). Here every camera would have met it.
8. One run, one placement, one moved camera, simulation: no rate follows, no gate item is met, S1 of the plan is not passed by this.
9. **A pass was expected** in about 9 of 10 cases. It is a confirmation, not a strong test and not a discovery.

Also: **6 of the 80 poses were replaced** by their next draw because of contact. Nobody looked at pictures or labels before the verdict.

## 2. R5: accepted and good

| Line | Limit | Value |
|---|---|---|
| place of the cube, middle and 28 places within 120 mm | 0.35 mm | **0.042** |
| stickers, mean shift / rest | 3 px / 0.5 px | 0.10 / 0.02 |
| outline of the robot near the cube, 99 % | 2 px | 0.09 |

| d5's own values | Limit | Value |
|---|---|---|
| uncertainty at the cube (two s.d., within 120 mm) | 0.15 mm | 0.053 |
| quarters of each camera, cameras 0 to 3 | 0.20 px | 0.014 / 0.062 / 0.022 / 0.017 |
| first poses shown again | 0.55 px | 0.039 / 0.026 / 0.012 / 0.048 |
| size of the cube | 0.5 % | -0.24 |

- **Printed beside it, decides nothing:** the older checker d3 refused ("camera uncertainty above the S1 lines"). The plan's camera lines are all met: errors of the cameras' places 0.21 / 0.15 / 0.18 / 0.13 mm (line 1), angles at most 0.05 degrees, focal length 0.05 %. d3 refused a good calibration a second time, as in R1.
- None of the 20 camera errors is above two of its s.d.
- The size of the cube comes out 0.24 % too small, as in R1 (0.25 %), though the arm is exact. The cause is still unknown. It is now seen on two lists of poses, so it is no accident of one list.
- Edges at the true cameras scatter as in R1: middle 0.09 to 0.13 px, repeating part 0.08 to 0.16 px, found 36 to 73 %.

## 3. R5M: the camera moved on purpose

Camera 3 stood 1.2 mm to its own right for the 8 poses shown again. **d5 refused, for this reason alone:** 1.69 px for camera 3 (limit 0.55, before 0.048); the other three stay at 0.041, 0.025 and 0.015. The setup was really bad: cube 0.65 mm off against the moved camera (line 0.35).

One case, one camera, one direction, moved by us, after the last pose. It says nothing about movements during the poses, slip or wrong arms, and nothing about how often d5 would notice.

## 4. A fault of my program, and why NOTICED stands

The file says `same_calibration_as_R5: false`. **That is wrong; the calibration is the same.** The second reader compared both files: all 1,004 numbers of the diagnostics and all 68 numbers of the four judged cameras are equal.

- **Cause:** `step23_verdict.py` (line 82) saves the cameras under `cams` only if d5 or d3 accepted. In R5M both refused, so `cams` is empty, and line 91 compares this empty field with R5's cameras. After a refusal by both the flag can never be true.
- **Why the rehearsal did not show it:** its pictures held no moved camera, so d5 did not refuse there, and the check came out true. My test for the rehearsal could not reach the case that mattered.
- **Effect:** none on the outcome. The protocol (4.1) does not use the flag. No result file is changed, and the program of the finished test stays as it is.
- **Repair for later runs (`PROPOSAL`):** save the cameras that d5 judged in a field of their own, for example `cams_judged = cams or diagnostics.rejected_cams`, so that nobody takes refused cameras for accepted ones, and compare this field. With it a test in which d3 and d5 both refuse.

## 5. Time

| Step | Seconds |
|---|---|
| pictures, parts 0 / 1 / 2 (352) | 142 / 142 / 35 |
| verdict: loading and noise 60, fit 89, d5 10 | 160 |
| **one rig, first picture to verdict** | **479 = 8.0 minutes** |
| the same by the clock, with checks and commits between the steps | 516 = 8.6 minutes |
| score against the labels | 78 |

388 renders in all, no lost part, no repeated step. What follows from it for S8a: `S8A_PREPARATION.md`.
