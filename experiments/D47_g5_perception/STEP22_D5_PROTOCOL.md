# D47 step 22: checker d5 for the camera calibration S1. Design and test plan (stage 1)

**DEVELOPMENT; UNSCORED; no picture, no render. 2026-12-24. `PROPOSAL` until a second reader has looked at it; no counted rig exists.**

**Said openly:** d5 is made **after** R1 (P-237, not passed), after its labels were seen, and after the blindness test (P-240) had been seen. Every limit below was chosen with these results in view. They
stay what they are; d5 can only be judged on rigs drawn later. The numbers in sections 1 to 3 come from the **seen** rigs of step 21 (`step22_explore.py`, `step22_explore2.py`) and from R1's spent pictures.

## 1. A camera that moves

**Test.** After the joint fit the pose list is cut into four quarters in the order of time. For every camera and quarter: the common shift of its pictures against the joint fit, by a robust fit that also
looks beyond the usual cut of 0.4 px (a camera moved by 1 mm shifts its picture by about 1 px, and the fit then throws those edges away). **Refused if two quarters of one camera differ by more than 0.20 px.**
One extra pass over the pictures; no second fit.

| Seen rigs | Largest difference between quarters |
|---|---|
| 73 cameras that stood still, in 20 rigs (ok, narrow, camera; 80 or 160 poses) | at most 0.08 px |
| 7 moved cameras (0.68 to 2.80 mm) | 0.62 to 2.02 px; **the one that d3 accepted: 0.67 px** |
| R1's 80 rendered poses (cameras stand still) | 0.01 to 0.04 px |

- A slow movement of D shows as about 0.75 D between the first and last quarter: seen from about 0.3 mm on.
- **Not seen:** a movement along the line of sight (1 mm changes the picture by less than 0.1 px; at the cube it does little), a movement in the first or last eighth of the list (then few poses are wrong), a movement
  before the first or after the last pose. After S1 the bump test of the monitor is responsible (plan section 3).

## 2. Wrong arm lengths

**How much do they matter?** The 12 seen rigs, uniform error of all lengths, largest value over 20 poses:

| Lengths wrong by | Cube against the real world | Cube against the hand of arm A | Between two places, against the hand |
|---|---|---|---|
| 0.07 to 0.10 % (3 rigs) | 0.42 to 0.63 mm | 0.11 to 0.19 mm | 0.12 to 0.20 mm |
| 0.16 to 0.17 % (2) | 1.07 to 1.13 | 0.30 to 0.31 | 0.27 to 0.29 |
| 0.24 to 0.34 % (7) | 1.54 to 2.21 | 0.46 to 0.61 | 0.44 to 0.59 |

`INFERENCE`, by use:
- **Reading the colours: they do not matter.** The cameras are calibrated in the arm's own (slightly wrong) measure, and the cube is expected in the same measure. The stickers are at most about 0.6 px off; the line is 3 px.
- **Guiding arm A: hardly.** What the arm believes and what the cameras say agree except for the length of the hand (0.17 m). The line of 0.35 mm is reached at about 0.19 %.
- **Everything that arm A did not measure, above all arm B: yes.** The cube is then off by about 6.4 mm per 1 %. The line of 0.35 mm is reached at **0.055 %**. Arm B's own error comes on top.
- A wrong joint zero is worse for the hand than for the world (12 seen rigs, 0.05 to 0.20 degrees: hand 0.34 to 1.06 mm, world 0.33 to 1.48 mm).

**Can S1's own pictures show it? With perfect edges yes, with rendered ones not well enough.** The size of the cube is known, so one more unknown "size of the cube against the arm" can be fitted. On synthetic
rigs it finds every wrong arm (0.12 to 0.48 % shown for 0.07 to 0.34 %; good rigs at most 0.05 %). **On R1's rendered pictures, where the arm is exact, it shows -0.25 %** (-0.20 to -0.28 with other treatments of the rims). The cause is
not known. My sentence in step 21, "no test on S1's own pictures sees them well enough", stands for rendered pictures and was wrong for synthetic ones.

**Which length from outside?** (`INFERENCE`; times are `ASSUMPTION`)

| Way | Cost on a real robot | What it sees | |
|---|---|---|---|
| Known edge of the cube | nothing, it is in the pictures | only errors above about 0.5 % safely | kept as a coarse alarm |
| Distance between two gripper positions | a ruler or gauge block; minutes | the length in one direction | too little alone |
| Marked plate seen by the cameras | a precise plate and new pictures for every rig | all lengths, through the edge finder's own bias | dearer |
| Both arms on one point | nothing but the arms | only the disagreement at that point | not the lengths |
| **Plate with four marks, about 0.3 m square, touched by the hand of arm A and then of arm B, each mark four times** | a plate measured to 0.05 mm; about a quarter of an hour, **once per arm, not per rig** | the lengths of each arm **and** where arm B stands in arm A's measure | **chosen** |

With 0.1 mm repeatability per touch the length error is known to about 0.01 % (s.d.; to be computed exactly in the code). **S1 demands this measurement as a precondition:** without it d5 refuses with "arms not measured". Refused if
the length error is above **0.04 %** or one of the six distances is off by more than 0.3 mm. It is asked for each arm that takes the cube by camera values.

**In our simulation this is empty:** both arms have exact lengths, and a "measured" plate would only repeat the model. For R1's successor and S8a the precondition is written down as met by construction and **not tested**. It must be
named among the limits of any claim about real robots.

## 3. Uncertainty judged at the cube

- **Rule.** For the middle and 14 directions at 60 and 120 mm, two s.d. of the place of the cube (largest corner, one pose left out at a time, response included). **Refused above 0.15 mm.** The plan's line for the true error is 0.35 mm; the
  rest is for errors that this s.d. cannot see (edges that repeat, section 1, section 2). The camera-by-camera uncertainty refuses nothing any more; it is printed.
- Seen rigs, 80 poses: undisturbed 0.07 to 0.08 mm at 120 mm (true error 0.03 to 0.05); narrow sets 0.12 to 0.14 (true 0.07 to 0.14), one of 0.54 (true 0.34), refused. A moved camera: 0.08 to 0.25 with true errors to 1.08 mm. **So this number alone is not enough;** it
  needs section 1.
- **Where it does not hold.** Beyond 120 mm from the middle of the poses: at 250 mm two s.d. are 0.13 to 0.19 mm for good rigs, 0.35 and more for narrow ones. d5 writes the middle and the radius into the calibration file, and whoever uses the file
  for a cube outside must get an error, not a number. For the place of a **camera** itself d5 says nothing.
- **Slip across carries.** The slip test compares the cube with the hand at two places. For this, d5 gives a second stamp: two s.d. of the **difference** between any two places within 120 mm at most 0.10 mm. The stamp refuses nothing.
  0.10 mm is 1/5 of the distance between the flag (1.5 mm) and the limits 1 and 2 mm. Without the stamp, slips are judged only at one place. A wrong joint zero alone gives 0.3 to 1.4 mm here; the stamp does not cover it.
- **This changes the plan.** Section 2.2 asks for every camera's position within 1 mm. With 80 poses 3 of 12 undisturbed seen rigs miss that in truth (1.10, 1.17, 1.50 mm) while the cube is right to 0.05 mm. With d5 they would be accepted. **The plan is closed; the change needs the user's own
  decision before any new render is judged by d5.** Until then the score keeps both: the plan's ten lines and the lines of section 5.

## 4. How they act together

| Error | Seen by |
|---|---|
| Too few or too similar poses | uncertainty at the cube; smallest movement and tilt (d3) |
| Slip or drift in the hand, wrong gripper poses, wrong joint zero | single pose 0.25 mm, step 0.10 mm, bad pictures (d3, unchanged) |
| Camera moves, sudden or slow | **quarters of each camera** |
| Lengths of an arm | **plate** (precondition); above 0.5 % also the size of the cube |
| Edge errors that repeat | nobody. Covered by the distance between 0.15 and 0.35 mm |

Every test can refuse alone; none can outvote another. Everything else of d3 stays: finder, fit, start values, residual, shares, usable poses, target. d3's own verdict is always printed beside d5's.

**Number of poses: 80, all from one set, one fit, one verdict.** 40 would leave 10 poses per quarter; 160 costs twice as much and is needed only for the camera lines. The same version, unchanged, for R1's successor (320 renders, about 5 minutes) and for S8a: 60 rigs, 19,200
renders, 4.8 to 6.5 hours instead of the 1.3 to 1.6 of the plan. With the 6.2 to 9.0 hours of S8a itself: 11.0 to 15.5, under the cap of 16. The moved rigs of S8a see the cube from other places; d5 is tested here on one placement only.

## 5. The test (stage 2)

**Rigs.** `step21_blind.py` with these changes: picture size 640 x 480 (it was 960 x 720 by mistake); 80 poses drawn anew for every rig from the 240 reached candidates; errors of the edges like R1's as before, plus a bias of the size of the cube of -0.25 %, as
R1 showed; the plate for the arm with 0.1 mm per touch. Kinds, 20 rigs each, undisturbed 60:

ok; slip; wrong gripper poses; narrow; drift; camera sudden; **camera slow**; arm lengths uniform; **one link too long**; joint zero.

**What is bad.** The largest error at the middle and 14 directions at 60 and 120 mm, against its line: cube against the real world 0.35 mm; cube against the hand of arm A 0.35 mm (at the poses themselves); mean sticker shift 3 px and rest 0.5 px at the
place where the arm believes the cube to be. **Near** the line: worst value 1.0 to 2.0 times its line. The plan's camera lines are reported for every rig but do not decide what is bad (section 3).

**Sizes** of the disturbances are drawn evenly on a logarithmic scale; the ranges are set on tuning rigs so that about half of the disturbed rigs come out near. If fewer than 59 are near after 240 rigs, whole rounds of one rig per disturbed kind are added until 59 are reached,
at most 420 rigs. Whether to add depends only on the number of near rigs, never on verdicts.

**Good enough** (all of them):

| | Line | What it shows (95 %, one-sided) |
|---|---|---|
| bad rigs near the line, at least 59 | **at most 1 accepted** | 1 of 59: wrong acceptance at most 7.8 % |
| bad rigs above 1.5 times a line | **0 accepted** | 0 of 59: at most 5.0 % |
| any one kind | at most 1 bad rig accepted | |
| undisturbed good rigs, 60 | **at most 3 refused** | 3 of 60: wrong refusal at most 12.4 % |

Disturbed rigs that are good are listed without a line; refusing them is allowed.

**Stop rule.** One accepted bad rig above 1.5 times a line, or a second one anywhere: d5 has failed, the run ends there, and the coordinator is told. No setting is changed afterwards on these rigs. Another version would need a new name, a new page and new seeds, and names d5's failure.

**Seeds.** Tuning 3001 to 3040, counted 4001 onwards; streams `[47, seed, 22, kind]`. On the tuning rigs only these may be changed: 0.20 px, 0.15 mm, 0.04 %, the 0.10 mm of the stamp, and the ranges of the sizes. All tried values are listed. Then settings, code and size ranges are
committed and pushed; **only then the first counted rig.** A test compares the code on a tuning rig before and after.

**What a pass would show.** That d5 refuses these made-up errors on made-up edges for one camera placement. Not that it works on pictures: for that the successor of R1 is needed, with the user's yes. Time for stage 2: about 260 rigs of 80 poses, 8 to 10 s each: 35 to 45 minutes in calls under 10 minutes.

## 6. For the second reader

1. Is "bad" defined at the right place, and is the cube against the real world the right line for arm lengths?
2. Is a precondition that is empty in our simulation an honest answer to section 2?
3. Are 80 poses and the change of the plan's camera lines acceptable, or should the camera lines stay and cost 160 poses?
4. Can a disturbance be named that gets through all five rows of section 4?

Found on the way in the closed plan (not changed): section 2.2 says "plus the arm's plus the arm's joint angles".
