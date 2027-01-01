# D47 step 21: does d3 become blind with 160 poses? Yes, by the rule written before the test. R1b is stopped.

**DEVELOPMENT; UNSCORED; SYNTHETIC distances with errors like R1's, no picture, no render. 2026-12-24.** Protocol: `STEP21_R1B_PROTOCOL.md` section 3. Data: `results_step21_blind.json`.

## 1. Result (12 rigs of every kind; d3 unchanged)

| Kind | 160 poses: good, accepted | 160 poses: bad, accepted | 80 poses: good, accepted | 80 poses: bad, accepted |
|---|---|---|---|---|
| ok (nothing wrong) | 12, **12** | 0 | 9, **1** | 3, 0 |
| slip | 0 | 12, 0 | | |
| wrong gripper poses | 0 | 12, 0 | | |
| narrow movements | 6, 0 | 6, 0 | | |
| drift | 1, 0 | 11, 0 | | |
| **one camera moves** | 4, 1 | **8, 1** | 5, 0 | 7, 0 |
| joint zero wrong | 0 | 12, 0 | | |
| **arm lengths wrong** | 0 | **12, 9** | 0 | 12, 0 |

Empty: not run with 80 poses.

- **The stop rule is met.** Camera 1 moves by 1.01 mm after a fifth of the poses; d3 accepts at 160 poses, with an error of 1.89 times a line (limit of the rule 1.5). In the four decisive kinds
  slip, poses, narrow and drift nothing bad was accepted (0 of 41).
- **Arm lengths wrong by 0.07 to 0.34 %:** d3 accepts 9 of 12, with errors of 1.1 to 5.7 times a line. This kind was named beforehand as one that decides nothing. Now its rate is known.
- **Why, arm lengths.** `FACT` At 80 poses d3 refused all 12 for its uncertainty alone, and it refused 8 of 9 good rigs for the same reason. At 160 poses the uncertainty falls inside the lines (3 of 12
  still refused, for it alone) and no other test sees this error. `INFERENCE` The uncertainty was never a detector of it; with few poses it only refused almost everything.
- **Why, camera.** `FACT` At 160 poses the test of single poses refuses 10 of the 12 rigs, good ones included. It misses small movements of about 1 mm: one good rig (0.97 mm) and the bad one (1.01 mm) passed.
- `FACT` In the accepted camera rig two values came close to a limit: single poses 0.23 mm (limit 0.25), 78 bad pictures of 640 (limit 128). No test of d3 looks at one camera before and after.

## 2. What this means and what not

- `FACT` In the simulation of R1b the cameras stand still and the arm's lengths are exact. Neither error can occur there, and the labels would show it. The stop is therefore about d3 as a judge, not
  about R1b's pictures. **The rule was written before the numbers and is kept; whether R1b goes on all the same is not mine to decide.**
- `FACT` The step-19 numbers (0 of 78 bad accepted) hold for 40 poses, for slip, wrong poses and narrow sets. They say nothing about a camera that moves or wrong arm lengths.
- One accepted rig in 8 is a thin basis for a rate (95 % interval 0.3 to 53 %). The rule asked for the size of the error, not for a rate.
- Weak points of the test: the edges are numbers, not pictures; the picture was taken as 960 x 720 instead of 640 x 480, so edges outside the real picture count as "expected, not found"; narrow sets keep
  the covering of the wide ones; the four cameras are always the trial's.

## 3. Forecast for R1b, for the record

- 160 chosen poses: worst value 0.81 of its line (camera 3 position); all cameras 0.38 / 0.47 / 0.31 / 0.81 mm two s.d. Without a choice 0.93, poses with most edges for camera 3 0.84.
- `INFERENCE` Chance that d3 accepts: about 85 to 90 % with the 15 to 20 % uncertainty of the formula. The synthetic rigs agree: 12 of 12, two s.d. 0.72 to 0.97 of the line. A chance, not a promise.

## 4. Ways on (`PROPOSAL`, nothing built)

1. **A test per camera, before against after,** like d3's test for a step of the cube: would see a camera that moves. New rule, own protocol, new rigs.
2. **Arm lengths:** no test on S1's own pictures sees them well enough here. They need a length from outside, for example a measured distance between two gripper positions.
3. R1b as it is, with the note that it tests neither. Possible only by a decision that overrules the stop rule openly.

## 5. State of the preparation

Written: list of poses, render, fit and score steps for R1b, launcher `run_r1b.sh`, gate, rehearsal. **Closed:** the gate refuses because of the stop rule and because the rehearsal is not complete
(render part with stand-ins and loading of 160 real poses passed: 36 s and 123 s, 577 MB; fit and score not run). Not written because of the stop: outcomes, run card, decision row. The rehearsal used
577 MB, above the 500 MB asked for.

Tuning before the counted rigs: three versions of the error model with seeds 0, 1 and 1000 (protocol section 3.1). Every counted rig is in the data file. The runs with 80 poses came after the stop rule was met.

## 6. Correction, 2026-12-24 (P-241; second reader, `docs/REVIEW_D5_PROTOCOL_2026-12-24.md` section 0, `1785849a`)

- `FACT` **The deciding camera rig was judged against the wrong place.** My program took the camera's place **before** it moved as the truth (1.89 times a line). The calibration is used afterwards, when the camera stands at its new place;
  against that it is good (0.92, cube 0.06 mm). The rule of section 3 had not said which place counts, and I did not notice. **Judged so, the stop rule would not have been met,** and "1 of 8 bad rigs with a moved camera accepted" falls away.
- The other accepted camera rig (0.97 mm late, "good" at 0.31) is 0.90 against the place after: still good.
- `FACT` The wrong picture size (960 x 720) changed no number: no edge lies outside the real picture.
- What stays: 9 of 12 rigs with wrong arm lengths accepted, and no test in d3 that compares a camera before and after. R1b stays withdrawn: a stop rule is not read anew after its result because the new reading suits us.
- In all tables above, "good" and "bad" of the kind "camera" mean the place before the movement. They are not recalculated here.
