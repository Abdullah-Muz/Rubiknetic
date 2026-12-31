# G5 plan v3: six questions for the user (draft of 2026-12-31, not asked yet, no answer exists)

For whoever asks them: v3 is a draft and not in force. These six decide the rules marked Q1 to Q6 in `PHASE_5_G5_PREREGISTRATION_DRAFT_v3.md`. A yes to them starts no run. When the answers are worked in and somebody else has read v3, one last question follows: may v3 come into force? Everything marked OPEN without a question (its §9.2) stays open; the cap of the big test is asked after S2. Changed on 2026-12-31 after a second reading (`REVIEW_V3_2026-12-31.md`). **One thing has a date and is not among the six:** how the table of the usual slide gets its blind test (`BLIND_TEST_SLIDE_CHOICE_DRAFT.md`), before the first scored tour of G4 flies.
Numbers and sources stand at the end. The text between the lines is what the user reads.

---

> **What this is about.** The camera part of the project (G5) needs new written rules before its larger tests. Six rules are your choice. **Nothing starts with your answers.** All of it is simulation. For each question I say whether a yes makes passing easier or harder.
>
> **1. May the first camera test be judged by where the cube is, and may you decide what happens if it is not passed?**
> The system finds out where its cameras stand by looking at the cube in the robot's hand: 80 positions, 8 of them shown twice, 352 pictures. Our newer check then says "good" or "not sure". It counts as passed if the cube is right to 0.35 mm and the pictures fit. You have already dropped the 1 mm rule for each camera's place. Four smaller rules for each camera (two angles, picture centre, zoom) would also only be reported. If the test is not passed, the old plan says that the camera part has failed. I would change this: we write down the cause, and you decide whether there is a second try.
> - **A yes makes passing easier.**
> - **I recommend yes.** The robot needs the place of the cube, not of the cameras.
> - **Strongest objection:** the check was changed three times after the first test (R1) had failed, and these rules fit what we have seen since. A pass is then expected and proves little that is new. And a second try makes a failure cost less.
>
> **2. In the big test the cameras are moved 60 times. May the rules for this be strict?**
> If the check says "not sure", that case counts as "not read", without a second try. At least 54 of the 60 must be accepted. If one is accepted that is wrong, the whole camera part is not passed. The last test, with moving robots, has 12 more such setups; the same strictness holds there.
> - **A yes makes passing harder.**
> - **I recommend yes.** Nobody can then say that we picked the good cases.
> - **Strongest objection:** we have tried only three moved setups. If the check is unsure in 1 of 10 good cases, we fail with a chance of about 4 in 10, although the cube may be read well. And one single wrong case ends everything.
>
> **3. May I try three setups with larger movements first (2 to 3 degrees), and let the big test then use only 3 to 5?**
> So far we moved the cameras by at most 1.5 degrees. The big test moves them by 2 to 5, and it can run only once. The trial takes about half an hour; I would ask again before it starts. If the check is unsure about one of the three, or accepts a wrong one, I stop, explain why and ask you again; the check is not changed quietly.
> - **A yes does both:** a fault can show up before the one real try (easier), but the big test loses its smallest movements (a little harder).
> - **I recommend yes.** Otherwise the first attempt at such movements is the only one.
> - **Strongest objection:** we look at a part of what was meant to stay unseen. The big test then covers less new ground, and its smallest movements lie right beside what we have tried.
>
> **4. For the big test we need real positions of the second robot arm. May I plan to record one new tour of today's robot for that?**
> The tour we had chosen is from the old robot. A new recording takes about 3 hours of computing. The other way: take the planned positions from ten tours we already have, which costs nothing.
> - **We do not know whether a yes makes passing easier or harder.**
> - **I recommend the recording.** The plan promises positions that were really flown, and one more test (S3) needs a recorded tour anyway. I would ask again before it starts.
> - **Strongest objection:** one tour shows few arm positions, ten planned ones show many more. The second arm does not aim, so its planned positions should be close to the flown ones. We have not measured how close.
>
> **5. The cameras also have to notice when the cube slips in the gripper. But whenever the arm turns the whole cube over, the cube slides 0.7 to 1.8 mm, each time in the same way. May the check treat this usual slide as normal and stop only for what goes beyond it?**
> There would also be a stop at 4 mm in all, whatever the cause.
> - **A yes makes passing much easier.** The check as planned would stop about 4 of 10 good tours, and the camera part could hardly pass.
> - **It also makes our claim narrower:** we would only say that we notice slipping beyond the usual slide.
> - **I recommend yes.**
> - **Strongest objection:** we would call normal what has only gone well so far. Nobody knows why the cube slides, and no test shows that 3 to 4 mm do no harm. The numbers for the usual slide come from the simulation's true positions, not from cameras, and have not yet passed a test on tours they were not made from. The first tours meant for that have been opened for other questions. If they do not pass such a test, the numbers are not used. Then we do not check for slipping while the cube is turned over, and say so.
>
> **6. May the slip test become harder in return?**
> "Bad" means the cube has slipped 2 mm or more beyond the usual slide, "harmless" 1 mm or less. A third of the test cases would contain such a turning over, with their own pass mark: 38 of 40 bad slips found, none of 40 harmless ones reported. Before that we measure whether the turning hand alone looks like slipping (at most 0.2 mm allowed; about 8 minutes each time). A tour with a bad slip that the cameras missed no longer counts as completed.
> This makes sense only with a yes to question 5. If the usual slide may not be used in the end, I come back to you with this rule.
> - **A yes makes passing harder.**
> - **I recommend yes.** These turns are where the cube moves most, and the old test left them out.
> - **Strongest objection:** more ways to fail. If the test finds 95 of 100 bad slips, it still misses the mark in about 3 of 10 cases. We have never tried the new measurement, so I would try it once before it counts. And we do not yet know how to make a cube slip on purpose.
>
> **To know, no answer needed now:** in the big reading test the cube lies at most 1.5 mm beside the place where the robot believes it. In a real tour it can be up to 1.8 mm after one such turn, and up to 3.3 after two. So that test would be a little easier than real life. I will ask you about this before its list of cases is made.

---

## Where the numbers come from

| Question | Source |
|---|---|
| 1 | v3 §2.2; v2.1 §2.2 and §3.1 ("G5 cannot pass"); P-237, P-247, P-252; `STEP22_D5_RESULTS.md`; "changed three times": d5 is the third development after R1 (P-252) |
| 2 | S8A_PREPARATION.md A4: chance of at least 54 of 60 accepted 0.61 at 10 % refusals, 0.97 at 5 %; so not reached in 39 of 100 cases. R6: `results_step24_r6.json` |
| 3 | R6 25.5 minutes for three setups (P-273); S8A_PREPARATION.md A3 |
| 4 | v2.1 §10 W-10 (3 hours); S8A_PREPARATION.md A2; "ten tours": the compiled plans of round 4 |
| 5 | branch `g5-d59-rev7`, D59 `SLIP_ACROSS_CARRIES.md` sections 5, 9 and 10 (the question there is the model of this one; no row about it stands in the log): 122 carries in the records of 26 pilot tours, 0.69 to 1.84 mm; old check with perfect cameras: 10 of 25 good tours stopped, 41 % of made-up second halves |
| 6 | the same page, sections 3 and 10; at least 38 of 40 at 95 % found: 0.68 (exact binomial), so missed in 32 of 100. In R5 and R6 the cube was right to 0.032 to 0.043 mm, which would look like at most 0.09 mm of slip after a half turn (`INFERENCE`), so the 0.2 mm is probably met. The 60 moved setups do not need this measurement (v3 §2.4), so the big test does not get longer |
| to know | D59 `SLIP_ACROSS_CARRIES.md` section 5; v3 §3.2 and O-10 |

**If an answer is no:** Q1 no: the old rule stays (a failed S1 ends G5), and S1 needs other lines, for example 160 poses, which was costed at about 16 hours for the 60 setups (`STEP23_R5_PROTOCOL.md`). Q2 no: at least a rule for "not sure" must be written before S8a. Q3 no: S8a stays at 2-5 and is the first attempt. Q4 no: the plan changes to planned positions, S3 stays open. Q5 no: slip is compared only between looks at the same pose of the hand, already built; then slip during a carry is not tested, the claim says so, and Q6 falls away (v3 §2.4, point 5). Q6 no: the lines of v2.1 stay, and the report says that slips during a carry had no pass mark of their own.

**A question that fell away.** The S8a page said that the tilt of the cube before a turn breaks a 1 degree rule of the plan (16 of 60 turns in round 4). Checked at the source: the 1 degree is how far each **layer** of the cube is off square at the start (`experiments/E8_scored_g2/trials.py`, `MISALIGN_DEG`), not how straight the cube sits in the hand. No rule is broken, nothing has to be decided; v3 §3.4 says it exactly and reports the tilt.
