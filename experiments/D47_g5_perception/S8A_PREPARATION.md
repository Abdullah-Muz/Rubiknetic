# S8a with checker d5: what is missing, hours, cap, and the question to the user (2026-12-30)

**Paper only. `PROPOSAL`, not in force. S8a, its cap, new renders, new seeds and new simulations are not approved.** The plan (v2.1) is closed and is not changed here. S8a is the scored test of reading still pictures under settings nobody has seen; it runs **once**.
Part A is the state of 2026-12-30, corrected the same day after a fresh reader did not agree with its first version (`9e6560c6`), and counts. Part B is the page of 2026-12-25, kept; where the two differ, part A counts.
Labels: `FACT` (measured or in a file), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`, **OPEN** (for the user).

# Part A. State of 2026-12-30

> **Corrected on 2026-12-31, while draft v3 of the plan was written. Where the text below says otherwise, this counts:**
> 1. **"Tilt before a turn" (A2, and point 2 of A3) was a mistake of this page.** The ±1 degree of plan 3.4 is G2's start draw: how far each **layer** is off square (`experiments/E8_scored_g2/trials.py` on `main`, `MISALIGN_DEG`), not the tilt of the cube in the hand. The 16 of 60 turns are right as numbers, but they break no rule, and nothing has to be settled.
> 2. **Rows 6a and 8 of A3 name as missing what exists as a draft** on the branch `g5-d59-rev7`: the belief from the first reading, the rule for a pending slip warning, monitors that always stop or never stop (`loop_monitor.py`), white balance error and dark corners (`DESIGN_W9_SENSOR.md`). All tried on made-up data only.
> 3. A5's question is still a draft; draft v3 and its questions stand in `PHASE_5_G5_PREREGISTRATION_DRAFT_v3.md` and `PHASE_5_G5_V3_QUESTIONS.md`.

## A1. What is new since 2026-12-25

- `FACT` **R6** (P-273): three slightly moved camera setups accepted and good, by one program that runs alone. No rate follows. Read by a second reader: agreed (P-275).
- **The cube comes out 0.25 % too small:** very probably most of it comes from the side walls of the stickers; not formally proved (`STEP25_SIZE_RESULT.md`). With four cameras it costs about 0.01 mm. Nothing is repaired, nothing has to be waited for.
- `FACT` **The robot on `main` is another one** (P-289): arm A receives the cube with a small angle, **at most 1 degree in all** (`aim.py`, `LIMIT_DEG`; the first version of this page said "for each axis", which was wrong), and looks a second time at a release. What that means for G5 is in A2.

## A2. What the new robot changes for G5

| | |
|---|---|
| R1, R5, R6, d5, the calibration | **nothing.** They use still poses of arm A that a program of ours chose, not tours. Scene, cube, stickers and cameras are the same files on `main` and on this branch (compared) |
| Pictures of standing cubes (S2, S8a) | **the hand turns, and the cube goes with it** (P-245). The cube does **not** lie more crooked in the hand: round 4, tilt in arm A's hand after a receive, middle / largest: aimed 0.72 / 1.30 degrees (27), not aimed 0.71 / 1.40 (56) (`FACT`, calculated from the ten records). The plan's range for a displaced cube (0.5 to 2 degrees; unseen group 2 to 4) needs no change. The belief about the cube's place has to come from the hand as it really stands, from the joint angles |
| Slip test | measured inside one grasp, against the hand. `slip.py` takes the **commanded** pose of the hand. If it is given the planned hand without the angle at one check point and the real one at another, it sees a change of up to 1 degree that is none (flag at 3, allowed up to 2). `PROPOSAL`: always the hand from the joint angles, and one test for it |
| **Tilt before a turn (plan 3.4: start offset within 1 degree)** | **the assumption does not fit the robot,** old or new: in round 4 the cube is tilted by more than 1 degree in the hand before **16 of 60 turns** (largest 1.46), 7 of them aimed, 9 not (`FACT`, from the records). It concerns the closed loop (S8b), not S8a, and has to be settled in the new version of the plan |
| **Recorded tour for arm postures (W-10, S3): s28158** | **out of date.** It is a tour of round 2, with the old robot. `PROPOSAL`: use a tour of round 4 instead. **The postures cannot simply be taken from files we have:** the plans of round 4 hold planned joint angles, for arm A without the small angle (it is added in flight) and for both arms before the last correction at the cube; the records hold the places of the hands, not joint angles; and the plan asks for postures from **recorded** tours and allows S8a no substitute. What S8a needs are postures of **arm B,** which does not aim, so its planned angles would be near the flown ones. Using them would be a **change of the plan** (**OPEN**), not only a saving of about 3 hours |
| Seeds | round 4 used 28173 to 28182. The G5 plan excludes 28151 to 28199 already: no change |
| Drafts for the closed loop (S7, S8b: a tour that pauses, a plan from the camera; own branches) | written for the old robot. They have to be brought to `main` before anything is asked. The claim must say "the G4 robot with aiming" |
| Words | the angle of arm A "was not measured by a robot" (P-282). G5's cameras might measure the cube's place in the hand one day; **that is not part of G5 and nothing here shows it** |

## A3. What is missing before S8a can be asked for, in order

Hours are machine hours of ours on a quiet laptop. Work is programs, tests and reading by somebody else, in days of the assistant's working time; `ASSUMPTION`.

| | What | Machine | Work | Needs the user? |
|---|---|---|---|---|
| 1 | **G4 signed off:** freeze, planned-fault tours, scored run. No scored stage of G5 starts before (plan 3.1) | not G5's | not G5's | yes, G4's own questions |
| 2 | **A new version of the plan, brought into force before S2.** Changed since v2.1: lines and poses of S1 (P-247, d5), the cap, the rule for refused and accepted setups, the source of the postures, the robot (aiming), the tilt before a turn, tours of round 4. Read by somebody else | 0 | 2 to 3 | **yes** |
| 3 | **S1 registered** by that version: 80 + 8 poses, d5, lines at the cube instead of 1 mm for each camera. Then one run | 0.2 to 0.5 | 1 | **yes** (wording and run) |
| 4 | Final check of the reader at the nominal sensor (step 15b), then the test for look-alike shifts (step 16). At today's rate its line fails almost surely | 2.7 to 3.2 | 1 to 2 | **yes** (runs) |
| 5 | Test after a turn, layer test, second view with its own exposure (W-5) | below 1 | 1 | **yes** |
| 6 | **Pose reader for the cube without a standing error (W-3), needed for H10:** a program for it exists from step 17 (`edge_pose.fit_pose`), never judged on states with a displaced cube. Slip: 40 pairs of pictures. **A slip that can be caused on purpose (W-4), way unknown** | 0.2; a few hours | 3 or more | **yes** |
| 6a | **The part that decides "stop or go on" (W-7), tested in S8a as H11:** a draft exists on a branch of its own; missing are the belief from the first reading, the rule for a pending slip warning, and the stand-ins that always stop or never stop | 0 | 2 to 3 | no |
| 7 | List, runner, judge and second judge for standing pictures brought to plan 2.1; first run with real pictures (W-8) | 0.5 | 3 to 4 | **yes** (first run) |
| 8 | Render tools for turned, slipped and displaced cubes (W-16); white balance error and dark corners in the sensor (W-9) | 0 | 2 to 3 | no |
| 9 | Arm postures from a recorded tour of today's robot (W-10); or, if the new plan allows it, arm B's planned ones | 3, or 0 | 0.5 | **yes** (tour, or change of the plan) |
| 10 | **S2,** the large development gate: 460 states | 2.9 to 4.3 | 1 | **yes** |
| 11 | S4 (turns) and S5 (place and slip), on S2's states | 1 to 2 (`ASSUMPTION`) | 1 | **yes** |
| 12 | For S8a itself: 60 moved setups and their pose lists (the program of R6 with a new list), rehearsal, second reader, freeze | below 1 | 2 to 3 | |
| | **Sum before S8a, without G4** | **about 9 to 19** | **about 20 to 26 days** | |

Any of 4, 6, 10 and 11 can stop G5. If 4 fails, S8a is not asked for.
**Rows 2 to 11 need not wait for G4's sign-off;** only scored stages do (plan 3.1). They need the user's yes row by row, and none of them runs beside a scored run of G4.
**A risk that no row removes:** R6 moved the cameras by at most 1.5 degrees and 1.5 %. S8a moves them by 2 to 5, and nobody may try that before. So calibration at these places happens **for the first time in the one run of S8a.** If d5 refuses many setups there, or the pose lists show the cube too little, the camera group fails and with it G5. `PROPOSAL` (**OPEN**): a development trial at
2 to 3 degrees, with S8a's range moved up accordingly in the new plan.

## A4. Hours and cap, with R6's times

| Part | Hours | |
|---|---|---|
| 60 moved setups, pictures, verdict, score **and the time between the steps:** R6 took 25.5 minutes by the clock for three (journal; 22.8 without the time between) | **8.5** | `FACT` for three setups, `INFERENCE` for 60 |
| S8a itself, 660 states | 6.2 to 9.0 | `INFERENCE` of the plan, never measured; **S2 measures it** |
| **Sum** | **14.7 to 17.5** | cap today 16 |
| A slower laptop (the same step once took 28 % longer) | 18.9 to 22.4 | |

**No number for the cap is proposed now.** The larger part has never been measured, and the 22 hours of the first version of this page did not even cover its own upper end. The 24 of part B stays as a placeholder. The cap is worked out **after S2**, whose times replace the 6.2 to 9.0: upper end, a quarter for a slower laptop, one hour for lost steps. S8a must run alone.

**Rules to be fixed before S8a (`PROPOSAL`, all OPEN):**
1. A setup that d5 refuses counts as "not read"; no second try.
2. At least 54 of the 60 setups accepted (chance 0.97 if d5 refuses 5 % of good ones, 0.61 if 10 %; part B's 0.58 belongs to 10.3 %).
3. An accepted setup that is wrong by the labels: G5 is not passed.
4. Accepted setups that break the old 1 mm line are counted in the summary and decide nothing.
5. d5's alarm for the size of the cube stays at 0.5 %. In five sets it stood at -0.23 to -0.26, so half of it is used up beforehand on one side, while on the other side +0.75 would pass. In our simulation the arms are exact; for a real robot it is a gap (`STEP25_SIZE_RESULT.md` section 6). If S8a's calibrations are made in unusual light, the walls count more or less; `PROPOSAL`: calibrate in the normal light, as in R6.

## A5. The question to the user (exact draft; **to be asked only when points 1 to 12 are done**; nothing is asked now)

> **May I run the big camera test (S8a) once, with a limit of [number, worked out after S2] hours of computing?**
>
> - **What it is:** the system reads the cube from still pictures of the simulation in situations it has never seen: other light, a shifted cube, moved cameras, a worse camera. 660 situations. For 60 of them the cameras are moved, and the system first has to work out again where the cube is.
> - **How long:** by today's estimate about 15 to 18 hours, on a slow day up to 22 [replaced by S2's times]. It has to run alone, not beside your other projects.
> - **Only once.** Passed: in the simulation the cameras read the cube reliably in new situations; the last test, with moving robots, is still missing. Failed: the camera part (G5) is not passed, and a new try needs a new plan. Time used up before the end: not finished, and the one try is gone.
> - **Strict rules, fixed beforehand:** if the system says "not sure" about moved cameras, that case counts as "not read", without a second try; at least 54 of the 60 must be accepted; if it accepts one that is wrong, the test is failed.
> - **You should know:** the cameras stand 2 to 5 degrees and per cent off their usual place in this test; we have tried only up to 1.5 before [or: the result of a trial in between]. The first camera test (R1) was not passed; the check used now was made after it, and you dropped the 1 mm rule for it. [S2: ... of 420 read, 0 wrong.] [S1: ...] A pass is about simulated pictures only.

**What the user has to decide now: nothing.** The next questions of G5 would be the new version of the plan (point 2) and then points 3 and 4, about 3 hours of computing together. They need not wait for G4's sign-off, but nothing is lost if they do.

# Part B. Page of 2026-12-25 (kept; out of date where part A says otherwise)

**Paper only. `PROPOSAL`, not in force. The plan (v2.1) is closed and is not changed here. The user has answered nothing of this page.** S8a is the scored test of reading still pictures under settings nobody has seen; it runs **once**.
Labels: `FACT` (measured or in a file), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`, **OPEN** (for the user).

## 0. The most important point first

**S8a cannot start soon, whatever the cap is** (`FACT`, plan sections 3.1 and 10). It needs before it: S1, S2, S4 and S5 passed, the G4 sign-off, recorded arm postures, and several programs that do not exist (section 4). None of S2, S4 and S5 has run. A cap asked for now is a budget, not a start.
**S1 itself is open too:** R5 was a development test and does not pass S1. The plan's S1 has 20 poses and the 1 mm line; with d5 and P-247 it needs a new wording (80 + 8 poses, the lines at the cube) and a registered run of its own. **OPEN.**

## 1. Hours

| Part | Hours | Kind |
|---|---|---|
| One rig with d5, first picture to verdict: 142 + 142 + 35 + 160 = 479 s | 0.133 | `FACT`, R5, one rig, quiet machine |
| **60 rigs** (21,120 pictures) | **8.0** | `INFERENCE` |
| S8a itself: 660 states with turned, slipped and displaced cubes | 6.2 to 9.0 | `INFERENCE` of the plan, **never measured** |
| **Sum** | **14.2 to 17.0** | cap today: 16 |

The coordinator's numbers are right. **Not in them:**

| What | Hours | |
|---|---|---|
| Time between the steps (checks, starts of programs): 8.6 instead of 8.0 minutes a rig in R5 | + 0.6 | `FACT` for one rig; commits by hand would not exist in a program that runs alone |
| Score of 60 calibrations against the labels, 78 s each | + 1.3 | `FACT` for one rig; needs no MuJoCo and could run outside the cap |
| **Sum with both** | **16.1 to 18.9** | |
| A slower machine: the same verdict took 204 s in the rehearsal, 160 s in the run (+ 28 %) | up to + 4.5 to 5.3 | `FACT` for this one step, `INFERENCE` for the rest |
| Beside other projects of the user: steps took two to three times as long before | not covered by any sensible cap | S8a then has to wait |
| Parts lost by interruptions: at most one part (2.4 min) or one verdict (2.7 min) each | small | |
| Moved cameras: other pictures, perhaps more replaced poses, perhaps slower fits | unknown | **no moved rig has ever been calibrated on pictures** |
| A second try for refused rigs, if allowed (section 2): 3 to 6 rigs | + 0.4 to 0.8 | |

**`PROPOSAL`: cap 24 machine-hours for S8a with its calibrations** (today 16). Reasons:
1. S8a runs once. A run that hits the cap is INCOMPLETE and cannot pass (plan 5.3). A cap that is too low would waste the only try; a cap that is not used costs nothing.
2. 24 is the upper end with everything counted (18.9) and a quarter more for a slower machine.
3. The larger half, the 6.2 to 9.0 hours, was never measured. If S2, which works the same way, takes more than 1.2 times its estimate, the cap is looked at again **before** S8a, not during it.
4. Sensible lower limit: 20. Below it the upper end is reached without any trouble at all. The second reader had named about 22.

What the cap does not buy: more states, a second run, or a run beside other projects. The cap for S1 to S5 together (48 h) stays.

## 2. What a refused rig means

The camera group has 60 states, each with its own moved rig. The group passes with at least 37 of 60 states identified and none wrong.

- `FACT` d5 refused 2 of 59 good made-up rigs (at most 10.3 %, one-sided 95 %), and 3 of 60 undisturbed ones gave no calibration. For moved rigs on pictures nothing is known.
- **`PROPOSAL` A (strict, recommended): a refused rig is not repeated. Its state counts as not identified and stays among the 60.** No calibration, no reading, no exception. This follows the plan's rule for UNKNOWN (5.3), needs no choice during the run, and cannot be used to fish for a pass.
- `PROPOSAL` B: one new pose list per refused rig, once, all lists fixed beforehand; both verdicts are reported. Costs 0.4 to 0.8 h and makes the result look better than one try.
- Not allowed in either: replacing the rig, changing d5, or leaving the state out.

What A costs (`INFERENCE`, chance that the camera group reaches 37 of 60):

| Refused rigs | if 80 % of the readable states are identified | 70 % | 60 % |
|---|---|---|---|
| 0 | 1.00 | 0.94 | 0.45 |
| 3 | 1.00 | 0.84 | 0.27 |
| 6 | 0.99 | 0.66 | 0.13 |
| 10 | 0.89 | 0.33 | 0.03 |
| 24 or more | 0: fewer than 37 states are left | 0 | 0 |

So a few refusals hurt only if reading is weak anyway. With 5 % refused, 3 or fewer rigs are expected in 65 of 100 cases, 6 or fewer in 97.

- **An accepted rig that is bad** (cube more than 0.35 mm off by the labels): the plan does not say what follows. `PROPOSAL`: it is reported as such and **S1 has failed for this rig**; because gate item 1 has no fallback, one such rig means that G5 is not passed. **OPEN.**
- **A minimum of accepted rigs:** without one, S8a could pass with 37 accepted and 23 refused rigs, and "calibration works for moved cameras" would be a weak claim. `PROPOSAL`: at least 54 of 60 accepted, otherwise the camera group is not passed. Chance to reach it (`INFERENCE`): 0.97 if d5 refuses 5 % of good rigs, but only 0.58 if it refuses 10 %. **OPEN,** because it makes the test harder; the trial with moved rigs (section 6) should come before it is fixed.

## 3. The dropped 1 mm line

`FACT` The user has dropped it as a condition, and the true error of every camera is still reported (P-247). On made-up rigs 14 of 69 accepted ones broke the plan's camera lines. For 60 rigs that means about 12.
`PROPOSAL`: the report of S8a gives, for all 60 rigs: verdict of d5, verdict of d3, error at the cube, the five errors of each camera, **and the number of accepted rigs that break the old lines, in the summary and not only in a table.** Reading results are also given apart for these rigs. They decide nothing.
Sentence for gate item 1: "the camera system knows where the cube is", not "where the cameras are".

## 4. Programs

| Needed | State |
|---|---|
| S1 for one rig: poses, pictures, verdict d5, score | **exists** (step 23), for the unmoved rig and with a person starting ten steps |
| Pictures of a moved rig | exists in the render script (run R2, three rigs moved by at most 1.5 degrees), for 40 poses, **never run**; not for 80 + 8 |
| Pose lists for 60 rigs, checked beforehand | **missing.** `PROPOSAL`: one list for all rigs, or one per rig, made and committed before the run. Runtime may not know the true placement, so the check uses the planned one; how well it holds after 2 to 5 degrees is unknown |
| **A program that calibrates 60 rigs alone,** one verdict each, with limits, log and restart | **missing** |
| List, runner, verdict, re-scorer for S2 and S8a (D52, branch `g5-s2-harness`) | exists as a draft, tried only with a stand-in for the pictures; **the part with real pictures never ran; built for version 0 of the plan** (W-8) |
| Turned, slipped and displaced states (W-16) | missing as render tools for S8a |
| Sensor group: white balance error, darker corners (W-9) | missing |
| Arm postures from a recorded tour (W-10) | missing |
| Alias test (step 16) and post-turn test at the nominal sensor (W-1, W-5) | not finished |
| Slip test (W-3) and a slip that can be caused on purpose (W-4) | code for the test exists, made-up numbers only; the cause is unknown |

## 5. Interruption and going on

`FACT`, what exists: the D52 runner goes on state by state, at most 6 starts, and never writes over a record. The render script saves nothing of a stopped part, and a repeated part must give the same pictures. The verdict program gives one verdict and keeps a list of starts. **Between rigs there is nothing.**
`PROPOSAL`:
1. The unit is a rig. A finished rig is never touched again; a rig stopped before its verdict starts its open part again. Same poses, same seeds, same pictures (checked). After a verdict: never.
2. The state of a rig is read only after its verdict is saved. Calibration first for all 60 rigs, then reading, or rig by rig: **rig by rig is not better, and "all first" shows early how long it takes.** Nobody looks at verdicts before the end.
3. At most 6 starts for the whole run, as in the plan. Lost time counts toward the cap. More: INCOMPLETE.
4. Files are saved on disk after every rig; commits in blocks, by the program or at the end of a start, never by hand between steps.
5. No other run beside it. Low memory stops before a new part, not in the middle.
6. Pictures are kept: one rig takes 22 MB (`FACT`, R5), 60 rigs about 1.3 GB.

## 6. What I recommend (done or replaced: the trial with three setups is R6, P-273; now A3)

1. **Do not start S8a, and do not ask for its start.** Ask for the cap as a budget.
2. **First a small development test with three moved rigs** (new page, own yes of the user): 80 + 8 poses each, cameras moved by at most 1.5 degrees and 1.5 %, so that the settings of S8a (2 to 5) stay unseen. 1,056 pictures, about 24 minutes, plus 4 minutes of scoring. It is the first look at d5 on another placement, and it runs with the program for many rigs, which it tests at the same time. Any accepted bad rig stops
   everything. If two of three are refused, S8a is not planned with d5 as it is.
3. Then the parts before S8a in the order of the plan: S2 first. S2's measured time replaces the 6.2 to 9.0.

## 7. Draft of 2026-12-25 (replaced by A5; question 2 was answered with P-254)

> **What is this about?** The big camera test (we call it S8a) checks whether the cameras still read the cube correctly in situations they have never seen: other light, a shifted cube, moved cameras, a worse camera sensor. It uses still pictures from the simulation, and we may run it only once. If it fails, the camera part of the project (G5) is not passed.
>
> **It cannot start yet.** Several smaller tests and some programs have to come first. I ask now because the time limit we set is too low.
>
> **Question 1: May the time limit for this test rise from 16 to 24 hours of computing?**
> - 60 times the cameras are moved, and each time the system has to work out again where the cube is. That takes 8 minutes each, 8 hours in all. The rest was estimated at 6 to 9 hours. With checks and a slower computer it can reach about 24.
> - If the time runs out in the middle, the test counts as not finished, and we have only one try. That is why I ask for room.
> - It has to run alone, not beside your other projects.
>
> **Question 2: May I first run a small trial with three moved camera setups?** About 1,060 pictures, about half an hour. So far the new check has worked once, with the cameras in one place. This trial shows whether it also works when they stand somewhere else.
> - **All three work:** we go on preparing. It is still no proof.
> - **It says "not sure" for two or three:** the big test is not planned this way; I come back with another idea.
> - **It accepts a wrong one:** the most important bad news. All tests that need the cameras stop until the cause is clear.
>
> **Question 3: What should count in the big test if the check says "not sure" about a camera setup?** I recommend the strict way: that case counts as "not read", and there is no second try. This makes the test harder, but nobody can say that we picked the good cases. How many of the 60 setups must be accepted at least, I would ask you after the small trial.
>
> **What the big test would mean:**
> - **Passed:** in the simulation the cameras read the cube reliably in new situations. The last test, with moving robots, would still be missing (more than 100 hours).
> - **Failed:** G5 is not passed. A new try needs a new plan and new cases.
> - **Not finished:** neither passed nor failed, and the one try is used.
>
> **I recommend yes to all three, in this order: the small trial first.**
