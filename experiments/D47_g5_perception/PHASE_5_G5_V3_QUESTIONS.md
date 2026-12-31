# G5 plan v3: five questions for the user (draft of 2026-12-31, not asked yet, no answer exists)

For whoever asks them: v3 is a draft and not in force. These five decide the rules marked Q1 to Q5 in `PHASE_5_G5_PREREGISTRATION_DRAFT_v3.md`. A yes to them starts no run. When the answers are worked in and somebody else has read v3, one last question follows: may v3 come into force? Everything marked OPEN without a question (its §9.2) stays open; the cap of the big test is asked after S2.
Numbers and sources stand at the end. The text between the lines is what the user reads.

---

> **What this is about.** The camera part of the project (G5) needs new written rules before its larger tests. Five rules are your choice. **Nothing starts with your answers.** All of it is simulation.
>
> **1. May the first camera test be judged by where the cube is, and run once?**
> The system finds out where its cameras stand by looking at the cube in the robot's hand: 88 positions, 352 pictures. Our newer check then says "good" or "not sure". It counts as passed if the cube is right to 0.35 mm and the pictures fit. You have already dropped the 1 mm rule for each camera's place. Four smaller rules for each camera (two angles, picture centre, zoom) would also only be reported. If the test is not passed, there is no second try without you.
> - **I recommend yes.** The robot needs the place of the cube, not of the cameras.
> - **Strongest objection:** the check was changed three times after the first test (R1) had failed, and these rules fit what we have seen since. A pass is then expected, and it proves little that is new.
>
> **2. In the big test the cameras are moved 60 times. May the rules for this be strict?**
> If the check says "not sure", that case counts as "not read", without a second try. At least 54 of the 60 must be accepted. If one is accepted that is wrong, the whole camera part is not passed.
> - **I recommend yes.** Nobody can then say that we picked the good cases.
> - **Strongest objection:** we have tried only three moved setups. If the check is unsure in 1 of 10 good cases, we fail with a chance of about 4 in 10, although the cube may be read well. And one single wrong case ends everything.
>
> **3. May I try three setups with larger movements first (2 to 3 degrees), and let the big test then use only 3 to 5?**
> So far we moved the cameras by at most 1.5 degrees. The big test moves them by 2 to 5, and it can run only once. The trial takes about half an hour; I would ask again before it starts.
> - **I recommend yes.** Otherwise the first attempt at such movements is the only one.
> - **Strongest objection:** we look at a part of what was meant to stay unseen. The big test then covers less new ground, and its smallest movements lie right beside what we have tried.
>
> **4. For the big test we need real positions of the second robot arm. May I plan to record one new tour of today's robot for that?**
> The tour we had chosen is from the old robot. A new recording takes about 3 hours of computing. The other way: take the planned positions from ten tours we already have, which costs nothing.
> - **I recommend the recording.** The plan promises positions that were really flown, and one more test (S3) needs a recorded tour anyway. I would ask again before it starts.
> - **Strongest objection:** one tour shows few arm positions, ten planned ones show many more. The second arm does not aim, so its planned positions should be close to the flown ones. We have not measured how close.
>
> **5. May the test "has the cube slipped in the hand?" become harder?**
> When the hand turns the whole cube, a small camera error can look like slipping, or hide it. Our old rules did not see this. New: the first camera test must also show that this error stays small (0.2 mm), and a third of the slip cases contain such a turn, with their own pass mark: 38 of 40 bad slips found, none of 40 harmless ones reported.
> - **I recommend yes.** These turns are where the cube is moved most.
> - **Strongest objection:** it is one more way to fail. If the test finds 95 of 100 bad slips, it still misses this mark in about 3 of 10 cases. And we do not yet know how to make a cube slip on purpose, so nobody has tried any of this on pictures.

---

## Where the numbers come from

| Question | Source |
|---|---|
| 1 | v3 §2.2; P-237, P-247, P-252; `STEP22_D5_RESULTS.md`; "changed three times": d5 is the third development after R1 (P-252) |
| 2 | S8A_PREPARATION.md A4: chance of at least 54 of 60 accepted 0.61 at 10 % refusals, 0.97 at 5 %; so not reached in 39 of 100 cases. R6: `results_step24_r6.json` |
| 3 | R6 25.5 minutes for three setups (P-273); S8A_PREPARATION.md A3 |
| 4 | v2.1 §10 W-10 (3 hours); S8A_PREPARATION.md A2; "ten tours": the compiled plans of round 4 |
| 5 | D59 `SLIP_ACROSS_CARRIES.md`; at least 38 of 40 at 95 % found: 0.68 (exact binomial), so missed in 32 of 100. In R5 and R6 the cube was right to 0.032 to 0.043 mm, which would look like at most 0.09 mm of slip after a half turn (`INFERENCE`), so the 0.2 mm is probably met |

**If an answer is no:** Q1 no: S1 needs other lines, for example 160 poses, which was costed at about 16 hours for the 60 setups (`STEP23_R5_PROTOCOL.md`). Q2 no: at least a rule for "not sure" must be written before S8a. Q3 no: S8a stays at 2-5 and is the first attempt. Q4 no: the plan changes to planned positions, S3 stays open. Q5 no: slips during a carry are not claimed; that narrows the claim.

**A question that fell away.** The S8a page said that the tilt of the cube before a turn breaks a 1 degree rule of the plan (16 of 60 turns in round 4). Checked at the source: the 1 degree is how far each **layer** of the cube is off square at the start (`experiments/E8_scored_g2/trials.py`, `MISALIGN_DEG`), not how straight the cube sits in the hand. No rule is broken, nothing has to be decided; v3 §3.4 says it exactly and reports the tilt.
