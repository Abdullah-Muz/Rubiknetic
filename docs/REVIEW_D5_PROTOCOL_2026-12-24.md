# Review of the calibration checker d5 (`STEP22_D5_PROTOCOL.md`, `a1e1fd0c`), 2026-12-24

DEVELOPMENT; UNSCORED. Second reader. Made-up distances and R1's spent pictures only; no counted or tuning seed, no render, no MuJoCo. Labels: `FACT` (calculated or read), `INFERENCE`, `PROPOSAL`.

**Verdict: READY WITH CHANGES. No counted rig before A, B and C of section 7 are settled.** The parts of d5 fit together and the page is open about its origin. But the test would judge a moved camera against the wrong place, the plate does not do what it is chosen for, and a camera that moves near the end gets through.

## 0. Extra question: the wrong picture size in step 21, and P-240

- `FACT` **The size changed nothing.** I counted the expected edges at 960 x 720 and at 640 x 480 for all 160 poses and all four cameras: no edge is added in any picture, and none that can be found lies outside the real picture. The cube never comes near the border. The edge errors are drawn in pixels and the lens values are those of the real picture. **No rerun is needed.**
- `FACT` **Something else matters more.** The one accepted "bad" camera rig (camera 1 moves 1.01 mm after a fifth of the poses) was judged against the place of the camera **before** it moved:

| Accepted camera rig | Worst value over its line: place before | Place after | Cube at 120 mm, before / after |
|---|---|---|---|
| seed 2011, moves 1.01 mm at 0.20 | **1.89** | **0.92** | 0.34 / 0.06 mm |
| seed 2008, moves 0.97 mm at 0.77 | 0.31 | 0.90 | 0.04 / 0.17 mm |

- The file is used **after** the calibration, when the camera stands at its new place. Judged so, both accepted rigs are good, and **the stop rule would not have been met.** The page of the rule did not say which place counts; the program chose the first.
- So P-240 stands as a record: rule, program and number are as written. Its **reason** gets weaker. What stays: d3 has no test per camera, and it accepts wrong arm lengths (9 of 12), which had been named as not deciding. Whether R1b is looked at again is not mine to say.

**Sentence for a correction row** (`PROPOSAL`):
> "Correction to P-240: the wrong picture size (960 x 720 instead of 640 x 480) changed no number, because no edge lies outside the real picture; but the one accepted camera rig that met the stop rule was judged against the camera's place before it moved (1.89 times a line), and against its place after the movement, where the calibration is used, it is good (0.92), so by that measure the stop rule would not have been met."

## 1. Easier or harder?

| Change | Acceptance becomes |
|---|---|
| camera-by-camera uncertainty refuses nothing any more | **much easier**; it was the only reason for R1's refusal |
| 1 mm line for the cameras dropped from "bad" | **easier** |
| uncertainty at the cube 0.15 mm, out to 120 mm (d3: 0.35 mm, out to about 70 mm) | harder |
| quarters of each camera; plate as a precondition | harder |

- `FACT` **R1 would be accepted by d5:** two s.d. at the cube 0.05 mm at 120 mm (limit 0.15), quarters at most 0.04 px, single pose 0.115 mm, step 0.028 mm.
- **The page does not say so.** It names R1 as the origin, not this result. `PROPOSAL`, one sentence in the head: "R1's joint set, already seen, would be accepted by d5. This is no evidence for d5: d5 was made after it."

## 2. A camera that moves

80 poses, one camera, my own seeds; "end" = cube error against the cameras as they stand after the last pose:

| Movement | d5 | Error at the end |
|---|---|---|
| slow drift 0.3 / 0.5 / 1 mm | accepts (0.17 px) / refuses / refuses | 0.08 / 0.14 / 0.28 mm |
| step 0.2 / 0.4 / 0.6 mm in the middle | accepts / refuses / refuses | 0.07 / 0.16 / 0.28 |
| swings to and fro 0.3 / 0.6 / 1 mm | accepts / refuses / refuses | 0.07 / 0.12 / 0.25 |
| 1 mm away and back within a tenth of the list | accepts | 0.05 |
| roll 0.3 to 1 degree; focal length 0.5 to 2 %; 2 and 4 mm along the line of sight; pan 0.06 degrees | refuses, often by the single-pose test | 0.12 to 1.6 |
| 2 mm in the first tenth | accepts | 0.05 |
| **1 mm, or a pan of 0.1 degree, in the last 8 % of the list** | **accepts** | **0.41 / 0.38 mm: above the 0.35 line** |
| **4 mm along the line of sight in the last 8 %** | **accepts** | **0.46 mm** |

- Between 0.2 and 0.6 px the test does its work. What it misses in the middle is harmless.
- **The hole is the end of the list.** The page says "then few poses are wrong". True for the fit, but the file is then wrong for **everything after it**.
- `PROPOSAL`: after the last pose the first poses are shown again (about 8, 32 renders per rig), only for the comparison before against after.

## 3. Arm lengths and the plate

- `FACT` The numbers are right: 6.4 mm per 1 % from the seen rigs, 0.35 mm at 0.055 %. S.d. of the length by the plate 0.0115 %. Harmless for reading: agreed.
- **But the plate measures one overall length at one place, not "the lengths of each arm".** `FACT`, 300 made-up arms per row, limits of the page; cube error in the frame that the plate gives:

| Error of the arm | Passes the plate | Of those above 0.35 mm |
|---|---|---|
| all lengths by one factor (s.d. 0.1 %) | 35 % | 0 % |
| every length for itself (s.d. 0.1 %) | 32 % | **25 %** (up to 1.1 mm) |
| joint zeros (s.d. 0.05 degrees) | 29 % | **95 %** (up to 1.8 mm) |

- `FACT` Nine arms of the second row that passed the plate, put through the rest of d5: **six accepted, all six with the cube 0.37 to 0.70 mm off against the world.** Against the hand of arm A all stay below 0.25 mm.
- So by the page's own lines d5 will probably **fail** its test in the kind "one link too long". Better to know that now.
- **"Against the real world" is the wrong line.** Nobody in G5 uses the world. What counts is the cube against the hand of the arm that takes it. For arm B that is: arm A's measure, joined to arm B's by the plate. With one common factor and the plate near the handoff place the error there is only 0.07 mm.

**Is an empty precondition honest?** Yes, if it is called what it is. Every result then says "arms: not measured, exact in the simulation", never "passed", and the kinds that the plate alone refuses are not counted among the 59 (section 6). Whether a real xArm7 stays within 0.04 % and 0.3 mm without a calibration of its own is not known.

**What G5's claim must say** (`PROPOSAL`):
> "In simulation, with arms whose lengths and joint zeros are exact. The calibration would not notice wrong arm lengths. A real robot needs a measurement of its arms first; we named one and did not test it."

## 4. The region of 120 mm

- `FACT` At rest G5 does not leave it. In four plans of PR3 the cube lies at the same place in all 111 planned holds, within 0.01 mm, at every handoff, before and after every carry and in both hands. The middle of the calibration poses lies 16 to 21 mm from it.
- During a carry the cube may leave the region; I did not calculate that. No reading there: say so.
- **The slip stamp is safe:** the two places it compares are the same place, and 0.10 mm is small against 1.0 and 2.0 mm. Only the direction of the cube differs. Name what the stamp does not cover (joint zeros), as the page does.

## 5. Dropping the 1 mm line for the cameras

- `FACT` I found no place in the plan or the gate text where the position of a camera is used as a number of its own. Colours, covering, movement of a camera and pose of the cube all work through the picture near the cube, and for that there are lines: 3 px, 0.5 px, **2 px for the robot's outline**, 0.35 mm.
- But gate item 1 says "calibrated camera **extrinsics**". An outside reader will ask for the camera's place. With d5, 3 of 12 undisturbed rigs would pass with 1.10 to 1.50 mm.
- **The outline line is missing from "bad" in section 5.** It is the one that stands for the arm covering stickers. Add it or say why not.
- G6 uses G5's reading; nothing further found.

**The question to the user must contain:**
1. What is dropped: a camera may be more than 1 mm off its stated place, although the plan promised 1 mm.
2. Why that seems harmless: the cube is still right to about 0.05 mm, and that is what the robot uses.
3. That the wish came **after** R1 had failed, that R1 would pass under it, and that R1 stays failed.
4. The other choice: keep the line and take 160 poses, twice the renders.
5. What is reported in any case: the true camera errors of every rig.
6. That a pass of gate item 1 then reads "places of the cube", not "places of the cameras".

## 6. The test

**Good:** separate seeds, repeating errors and errors shared within a picture, size bias, code fixed before the first counted rig, stop at the first gross error, adding rigs by number and not by verdict. The three limits of 7.8, 5.0 and 12.4 % are right.

1. **A (HIGH). Truth of a moved camera.** "Bad" must be measured against the cameras **after the last pose**. Today's program would call a late movement good and an early one bad, the wrong way round. This is the same fault as in section 0.
2. **B (HIGH). The 59 can be filled with easy kinds.** With 20 rigs per kind about 10 are near a line. One of 10 accepted is allowed; that still leaves up to 39 % for this kind. And rigs that the plate refuses by its construction say nothing about the pictures. `PROPOSAL`: count the 59 without kinds refused by the plate alone; and for the three camera kinds together (sudden, slow, late) at least 30 near rigs with at most 1 accepted (up to 15 %).
3. "0 accepted above 1.5 times a line, 0 of 59" holds only if there are 59 such rigs. Report the true number and its limit.
4. **Kinds missing:** camera moves **late**; camera turns (pan, roll) and not only shifts; two cameras on one mount move together; two disturbances at once, each small.
5. "Narrow" gave no bad rig at the cube in the six seen ones (largest 0.34 mm). Set its range so that it does, or do not count it as tested.

**Could d5 pass and still be blind to something likely?** Yes, to four things: a camera that moves near or after the end; single links and small joint zeros; an error of the edge finder that looks like a size of the cube (-0.25 % on R1, cause unknown); another camera placement, such as the moved rigs of S8a.

## 7. To change before the counted rigs

- **A.** Judge moved cameras against their place after the last pose; add a late movement to the kinds; show the first poses again at the end.
- **B.** Rates per group of kinds; plate kinds outside the 59; true numbers beside every limit.
- **C.** Arm lengths: replace "against the real world" by "against the arm that takes the cube"; write that the plate finds a common factor, not single links or joint zeros; decide beforehand whether single links are something d5 must find or a stated limit.
- **D.** Say that R1 would be accepted, and that this is no evidence.
- **E.** Put the outline line back into "bad" or give the reason.
- **F.** The user's answer on the 1 mm line comes before the first render judged by d5, as the page says. The synthetic test may run before; it reports both definitions.

## Not checked, and slips

- Not checked: the renders and hours for S8a, two cameras moving together, the size of the cube as an alarm, the code of stage 2 (not written). My movements were tried once each, with one set of edge errors.
- Slips: three calculations ran longer than three minutes and went on in the background; one ended at its own limit of 280 s. During one of them I started the next, so for less than a minute two of my processes ran at once, against the rule. Largest memory 376 MB. My scripts are only in my scratch folder.
