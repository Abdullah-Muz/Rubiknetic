# D47 step 22: checker d5 for the camera calibration S1. Design and test plan, version 2

**DEVELOPMENT; UNSCORED; no picture, no render. 2026-12-24. Version 2 after the second reader (`docs/REVIEW_D5_PROTOCOL_2026-12-24.md`, `1785849a`: READY WITH CHANGES; all of A to F taken over). No counted rig and no tuning rig exists yet. Version 1: `a1e1fd0c`.**

**Said openly:** d5 is made **after** R1 (P-237, not passed), after its labels were seen, and after the blindness test (P-240) had been seen. Every limit below was chosen with these results in view. They
stay what they are; d5 can only be judged on rigs drawn later. The numbers in sections 1 to 3 come from the **seen** rigs of step 21 (`step22_explore.py`, `step22_explore2.py`) and from R1's spent pictures.

**R1's joint set, already seen, would be accepted by d5** (at the cube 0.05 mm, quarters 0.04 px, single pose 0.115 mm, step 0.028 mm). **This is no evidence for d5: d5 was made after it. R1 stays failed.** Against d3 the camera-by-camera uncertainty is
dropped as a reason to refuse, which makes acceptance much easier; the tests of sections 1 and 3 make it harder.

## 1. A camera that moves

**Test.** After the joint fit the pose list is cut into four quarters in the order of time. For every camera and quarter: the common shift of its pictures against the joint fit, by a robust fit that also
looks beyond the usual cut of 0.4 px (a camera moved by 1 mm shifts its picture by about 1 px, and the fit then throws those edges away). **Refused if two quarters of one camera differ by more than 0.20 px.**
One extra pass over the pictures; no second fit.

**The end of the list (added in version 2).** The file is used after the last pose, so a camera that moves late is the dangerous case; quarters do not see it (reader: 1 mm in the last 8 % is accepted with 0.41 mm at the cube). Therefore **the first 8 poses are shown again after the last one.** These
pictures do not enter the fit. The same sticker edges of the same pose are compared, first against last, so that repeating errors fall out. From the differences the movement of each camera (turn and shift) is fitted. **Refused if it would shift any corner of a cube within 120 mm by more than 0.25 px,**
or if less than half of the edges agree with one movement. Cost: 32 renders per rig, 10 % more.

| Seen rigs | Largest difference between quarters |
|---|---|
| 73 cameras that stood still, in 20 rigs (ok, narrow, camera; 80 or 160 poses) | at most 0.08 px |
| 7 moved cameras (0.68 to 2.80 mm) | 0.62 to 2.02 px; **the one that d3 accepted: 0.67 px** |
| R1's 80 rendered poses (cameras stand still) | 0.01 to 0.04 px |

- A slow movement of D shows as about 0.75 D between the first and last quarter: seen from about 0.3 mm on.
- **Not seen:** a small movement along the line of sight (1 mm changes the picture by less than 0.1 px); a movement there and back; a movement during or after the 8 last pictures. After S1 the bump test of the monitor is responsible (plan section 3).
- **Truth of a moved camera is its place after the last picture,** because there the file is used. (Step 21 took the place before; that was wrong, P-241.)

## 2. Wrong arm lengths

**How much do they matter?** The 12 seen rigs, uniform error of all lengths, largest value over 20 poses:

| Lengths wrong by | Cube against the real world (no line) | Cube against the hand of arm A | Between two places, against the hand |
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
| **Plate with four marks, about 0.3 m square, touched by the hand of arm A and then of arm B, each mark four times** | a plate measured to 0.05 mm; about a quarter of an hour, **once per arm, not per rig** | **one common factor** of all lengths of each arm, and where arm B stands in arm A's measure. **Not single links, not joint zeros** | **chosen** |

With 0.1 mm repeatability per touch the common factor is known to 0.012 % (s.d., reader). **S1 demands this measurement as a precondition:** without it d5 refuses with "arms not measured". Refused if
the length error is above **0.04 %** or one of the six distances is off by more than 0.3 mm. It is asked for each arm that takes the cube by camera values.

**What the plate does not find** (reader, made-up arms): of arms in which every length is wrong for itself 32 % pass the plate, a quarter of those with more than 0.35 mm; of arms with wrong joint zeros 29 %, nearly all of those with more than 0.35 mm (against the frame of the plate).
**Fixed now: single links and joint zeros are a STATED LIMIT of d5,** not something it must find. They are run and reported with their numbers, outside the pass lines.

**In our simulation the precondition is empty:** both arms have exact lengths, and a "measured" plate would only repeat the model. Every result says **"arms: not measured, exact in the simulation"**, never "passed". Whether a real xArm7 keeps 0.04 % and 0.3 mm without a calibration of its own is not known.
Sentence for G5's claim (reader):
> In simulation, with arms whose lengths and joint zeros are exact. The calibration would not notice wrong arm lengths. A real robot needs a measurement of its arms first; we named one and did not test it.

## 3. Uncertainty judged at the cube

- **Rule.** For the middle and 14 directions at 60 and 120 mm, two s.d. of the place of the cube (largest corner, one pose left out at a time, response included). **Refused above 0.15 mm.** The plan's line for the true error is 0.35 mm; the
  rest is for errors that this s.d. cannot see (edges that repeat, section 1, section 2). The camera-by-camera uncertainty refuses nothing any more; it is printed.
- Seen rigs, 80 poses: undisturbed 0.07 to 0.08 mm at 120 mm (true error 0.03 to 0.05); narrow sets 0.12 to 0.14 (true 0.07 to 0.14), one of 0.54 (true 0.34), refused. A moved camera: 0.08 to 0.25 with true errors to 1.08 mm. **So this number alone is not enough;** it
  needs section 1.
- **Where it does not hold.** Beyond 120 mm from the middle of the poses: at 250 mm two s.d. are 0.13 to 0.19 mm for good rigs, 0.35 and more for narrow ones. d5 writes the middle and the radius into the calibration file, and whoever uses the file
  for a cube outside must get an error, not a number. At rest G5 stays inside (reader: all 111 planned holds of four plans at one place, 16 to 21 mm from the middle); during a carry nothing is read. For the place of a **camera** itself d5 says nothing.
- **Slip across carries.** The slip test compares the cube with the hand at two places. For this, d5 gives a second stamp: two s.d. of the **difference** between any two places within 120 mm at most 0.10 mm. The stamp refuses nothing.
  0.10 mm is 1/5 of the distance between the flag (1.5 mm) and the limits 1 and 2 mm. Without the stamp, slips are judged only at one place. A wrong joint zero alone gives 0.3 to 1.4 mm here; the stamp does not cover it.
- **This changes the plan.** Section 2.2 asks for every camera's position within 1 mm. With 80 poses 3 of 12 undisturbed seen rigs miss that in truth (1.10, 1.17, 1.50 mm) while the cube is right to 0.05 mm. With d5 they would be accepted. **The plan is closed; the change needs the user's own
  decision before any new render is judged by d5.** Until then the score keeps both: the plan's ten lines and the lines of section 5.

## 4. How they act together

| Error | Seen by |
|---|---|
| Too few or too similar poses | uncertainty at the cube; smallest movement and tilt (d3) |
| Slip or drift in the hand, wrong gripper poses, wrong joint zero | single pose 0.25 mm, step 0.10 mm, bad pictures (d3, unchanged) |
| Camera moves or turns, sudden or slow | **quarters of each camera** |
| Camera moves near the end | **first 8 poses shown again** |
| Common factor of an arm's lengths | **plate** (precondition); above 0.5 % also the size of the cube |
| Single links, small joint zeros | **not promised** (section 2) |
| Edge errors that repeat | nobody. Covered by the distance between 0.15 and 0.35 mm |

Every test can refuse alone; none can outvote another. Everything else of d3 stays: finder, fit, start values, residual, shares, usable poses, target. d3's own verdict is always printed beside d5's.

**Number of poses: 80 and the first 8 again, all from one set, one fit, one verdict.** 40 would leave 10 poses per quarter; 160 costs twice as much and is needed only for the camera lines. The same version, unchanged, for R1's successor (352 renders, about 6 minutes) and for S8a: 60 rigs, 21,120
renders, 5.5 to 7.1 hours (0.94 to 1.21 s each) instead of the 1.3 to 1.6 of the plan. With the 6.2 to 9.0 hours of S8a itself: 11.7 to 16.1. **The upper end touches the cap of 16;** the cap or the number of poses has to be looked at before S8a. The moved rigs of S8a see the cube from other places; d5 is tested here on one placement only.

## 5. The test (stage 2)

**Rigs.** Errors as in `step21_blind.py`, with these changes: picture size 640 x 480; 80 poses drawn anew for every rig from the 240 reached candidates, the first 8 again at the end; edges as if the cube were a little small, so that the fitted size comes out near the -0.25 % of R1; the plate
with 0.1 mm per touch. 20 rigs of each kind, 60 undisturbed.

| Group | Kinds | Counts toward the lines |
|---|---|---|
| undisturbed | ok | wrong refusal |
| hand and poses | slip; wrong gripper poses; narrow; drift | yes |
| camera A | moves suddenly (10 to 90 % of the list); moves slowly; **moves late** (last 10 %, or during the first half of the repeated poses) | yes, and as a group |
| camera B | **turns** (pan, tilt or roll, at any time); **two cameras move together** (one mount) | yes |
| two at once | **two small disturbances** out of slip, drift, wrong poses, camera | yes |
| arms | one common factor; one link too long; joint zero | **no, reported only** |

**What is bad.** The calibration against the cameras **after the last picture**, at the middle and 14 directions at 60 and 120 mm; worst of: place of the cube 0.35 mm; mean sticker shift 3 px and rest 0.5 px; **outline of the robot near the cube 2 px** (99 % of the points of its shapes; the whole shift, not only the part across the
outline, so it is a little too strict). The place of the cube is judged **against the arm that takes it**: where the cube is in arm A's own measure. For exact arms that is the real place. **Near** the line: worst value 1.0 to 2.0 times its line. The plan's camera lines (1 mm and the others) are
reported for every rig as a second definition; they decide nothing here (section 3).

**Sizes** of the disturbances are drawn evenly on a logarithmic scale; the ranges are set on tuning rigs so that about half of the disturbed rigs come out near. After 20 rounds whole rounds (one rig of every counted kind) are added until **59 rigs of the counted kinds and 30 of group camera A are near**, at most 40 rounds. Adding depends only on the
number of near rigs, never on verdicts. A kind with fewer than 3 bad rigs is reported as **not tested**.

**Good enough** (all of them):

| | Line | What it shows (95 %, one-sided) |
|---|---|---|
| near rigs of all counted kinds, at least 59 | **at most 1 accepted** | 1 of 59: wrong acceptance at most 7.8 % |
| near rigs of group camera A, at least 30 | **at most 1 accepted** | 1 of 30: at most 15 % |
| counted rigs above 1.5 times a line | **0 accepted** | depends on their number; 0 of 59 would be 5.0 % |
| undisturbed good rigs, 60 | **at most 3 refused** | 3 of 60: wrong refusal at most 12.4 % |

Beside every line the report gives the true number of rigs and the limit that follows from it. Disturbed rigs that are good are listed without a line; refusing them is allowed.

**Stop rule.** One accepted rig of a counted kind above 1.5 times a line, or a second accepted bad one anywhere in the counted kinds, or a fourth refused undisturbed good rig: d5 has failed, the run ends there, and the coordinator is told. No setting is changed afterwards on these rigs, and there is no third version on them.

**Seeds.** Tuning 3001 to 3040, counted 4001 onwards; streams `[47, seed, 22, kind]`. On the tuning rigs only these may be changed: 0.20 px, 0.25 px, 0.15 mm, 0.04 %, the 0.10 mm of the stamp, and the ranges of the sizes. All tried values are listed. Then settings, code and size ranges are
committed and pushed; **only then the first counted rig.** The program refuses to count while its own files differ from the last commit.

### 5.1 Fixed after 133 tuning rigs and before the first counted one, 2026-12-24

- **Limit for the poses shown again: 0.55 px** (0.25 and 0.45 were tried). 26 undisturbed tuning rigs reach 0.11 to 0.52 px; the page had set 0.25 without data. The other limits stay: 0.20 px, 0.15 mm, 0.04 %, 0.10 mm.
- **The list of poses has to show the cube to every camera (new, not in version 2, not seen by the second reader).** 2 of 20 undisturbed tuning rigs were refused by d3's own old test "too few edges explained" (limit 0.15): random lists of 80 can show camera 3 too little. That is known from the geometry before any
  picture. So a list is drawn anew while the planned median share of any camera is below **0.18** (about one list in six). The same holds for a real use of d5: the list is checked before it is rendered. The list chosen in step 21 has 0.28. d3's test itself is unchanged.
- **Sizes:** see `SIZES` in `step22_test.py`; the first ranges gave too few rigs near the line. "Narrow" cannot be made bad at the cube: below 0.36 the tilts are too small and there is no fit, above it the largest error on tuning rigs was 0.46 of a line. It will be reported as not tested.
- A slip, drift or late movement is refused by several tests at once; the late movement by the repeated poses alone.

**What a pass would show.** That d5 refuses these made-up errors on made-up edges for one camera placement. Not that it works on pictures: for that the successor of R1 is needed, with the user's yes. Not covered: the moved rigs of S8a, a camera that moves after S1, single links and joint zeros, an error of the edge finder that looks like a size of the cube (cause of R1's -0.25 % unknown).

**The question below is out of date** (numbers and three missing points, second reader `59e26862` section 6). The current draft is `STEP23_R5_PROTOCOL.md` section 8.

## 6. Question to the user (draft; **no answer exists**; to be asked before any new render is judged by d5)

> **May a camera be more than 1 mm off its stated place, if the cube is still seen in the right place?**
>
> 1. **What would be dropped:** our plan promises that every camera's place is known to 1 mm. The new check would no longer ask for that.
> 2. **Why it seems harmless:** in made-up tests a camera was off by up to 1.5 mm, and the cube was still right to about 0.05 mm. The robot uses the place of the cube, not the place of the camera.
> 3. **You should know:** the wish came after our first camera test (R1) had failed for this reason. Under the new check R1 would pass. R1 stays "not passed".
> 4. **The other choice:** keep the 1 mm and show the cube in 160 poses instead of 80. That is twice as many pictures, also for the 60 camera setups of the final test.
> 5. **In both cases** we report the true error of every camera.
> 6. **What a pass would then mean:** "the camera system knows where the cube is", not "it knows where the cameras are". A reader of the paper may ask about this.

Found on the way in the closed plan (not changed): section 2.2 says "plus the arm's plus the arm's joint angles".

**Note of 2026-12-30 to section 2, table "Which length from outside?":** the row "known edge of the cube: only errors above about 0.5 % safely" does not hold in both directions. On rendered pictures the size of the cube always comes out about 0.25 % too small although the arm is exact (R1, R5, R6; `STEP25_SIZE_RESULT.md`). With the limit of 0.5 % d5 refuses a further -0.25 % but lets +0.75 % through (its own value; about -0.17 and +0.5 % of the arm's length).
For our simulation nothing changes; for a real robot this alarm is no protection against arms that are recorded too long. The plate stays the precondition. The page above is unchanged.
