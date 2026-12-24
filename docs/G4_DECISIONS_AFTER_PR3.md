# G4 after round 3: what you are asked

**Fifth version, 2026-12-24, 10:35Z. Please answer only questions 1 and 3; question 2 is on hold.** Questions 1 and 3 have the same words as in the fourth version (`5495fa56`). All other earlier questions are withdrawn. **A "yes" to an earlier wording covers nothing new:** in particular, a "yes" to C5 and X4 does not cover the test that replaces them. No answer is recorded here and nothing was changed.

**What we know.** Round 3 passed 10 of 10, under exception V8. For the scored run two dangers are known:
- **The cube twists in arm A's hand during a turn.** The limit is 2.0 degrees; the largest values so far were 1.82 and 1.75. The chance that at least one turn of the 20 clean tours goes over it is **about one in two; anything from about 15 to 80 % fits the data.**
- **The drop check can stop a good tour by mistake:** about 23 % (range 0 to 53 %).

So the chance that neither happens is roughly **4 in 10**. **This is not worse than what you were told before round 3:** the sheet of 2026-12-20 gave the scored run "about 0.33-0.35". My third version called the risk new. That was wrong. New are its cause, partly, and its name; not its size.

**What I got wrong as well.** (1) I offered "a half turn as two quarter turns" as a repair, with "38 % would become 3 %". It is none: the two parts together twist the cube as much as one half turn; the 3 % judged each part alone. (2) The crooked cube alone explains only about 24 % of the twisting on new data, not 43 %.

**So only one repair is left, and nobody has tried it:** pressing the cube straight before a turn. It helps only if the crooked cube is really the cause. A short test is to ask exactly that; it is still being prepared. **My recommendation: first this test, then the choice between way I (go on with the present robot) and way II (repair first).** Until then I recommend neither.

| | Question (yes or no) | I recommend | Without an answer |
|---|---|---|---|
| **1** | Do you accept round 3 as a passed practice round, under exception V8? | Yes | Its records stay uncommitted, on this laptop only |
| **2** | **On hold. Please do not answer yet.** An independent reader found that the fixed readings of the test could give a wrong answer; they are being repaired, and the turns may still change. You will be asked about a test of 2.5 to 4.5 hours, or a little more, that sets the simulated cube straight by hand before some recorded turns. This is allowed only for finding a cause, never in a run that counts | - | Nothing runs. The choice between the ways waits |
| **3** | May two test files be run once each, on a quiet machine? One holds the full test of the G5 loop, the other starts and stops real processes of its own (G6) | Yes | They stay untested; G5's scored tours and G6 wait |

*Later, after the test:* way I or way II; the order and the rules of the drop test D45; time limit and crash rules; reinforcement learning in version 1; one more limitation for the G1 report.

---

## Annex 1. Preview: the two ways (to be chosen after the test)

| | **Way I: go on with the present robot** | **Way II: repair first** |
|---|---|---|
| What | Round 3 stays the base; state the risks; freeze; scored run | Joint ranges and joint speed as once approved, then **one** repair on top: pressing the cube straight. Tried on old development seeds. Then **exactly one** new practice round, which lifts "no fourth round" (P-209, P-210 (2)) |
| Time until the scored result | about 1 to 2 weeks *(guess)* | about 3 to 5 weeks *(guess)* |
| Extra machine time before the freeze | 6 to 14 h (D45) | about 115 to 135 h |
| Chance that neither known danger strikes in the scored run | about 4 in 10 (15 to 65 %) | if pressing works as the records suggest: about 7 in 10, after a new round that must be passed first. If it does nothing: 4 in 10, weeks later |
| **Strongest objection** | "You start a run that you expect to fail more often than not. If it fails, you will repair and try again anyway." | "You change the robot until it passes, after promising that round 3 would be the last. And everything rests on one repair that nobody has tried." |

A higher limit is not proposed: it would come after seeing the values (P-208 (4) already left it out).

**What if pressing fails in development?** Nothing of the present robot is changed for the trials, so round 3 would still be valid and way I still open. The question would then be: way I with the risk written down, or end G4 here for now. A failure in the new practice round itself would be worse: then the changed robot has failed, and going back to the old one would look like
choosing the better result.

### 1.1 The only candidate: P, press the cube straight before a turn

| | |
|---|---|
| How | arm B holds the cube loosely, two layers deep, across arm A's pads; A loosens; B pushes the cube flat; A closes again; then the turn as today. Prepared program: candidate A4 in D57 (`g4-optionA-dev`), **never run** |
| What the records suggest | *inference, not a test:* about 11 % instead of about one in two for the twist; at best 2 %; another reading of the same records gives up to 21 % |
| Against it | In single turns the part that does **not** point towards "straight" was 1.57, 1.35 and 1.31 degrees. D57's "1.06 to 1.55 left" came from five turns picked because they were large, four of them with the two-layer grip: do not lean on it |
| New risks | arm A holds with little force for about 2 s: a drop is possible. The pressing twists the cube on purpose; that twist must be recorded and judged, or it hides the problem |
| The claim | unchanged, but the pressing uses a two-layer grip although the claim is about one-layer receives: every report must say so |
| Drop check | the present rule keeps deciding. The form "one more window before a stop" is only computed and logged. Straighter cubes may lower false stops too *(guess)* |

**Taken out:** "a half turn as two quarter turns" (named here until 10:13Z with 3 to 6 %). `FACT`, worked out again by me from the 105 one-layer turns: the mean square of the twist is 0.943 for half turns and 2 x 0.471 = 0.942 for two quarter turns. Judged as a whole the chance stays at 38 %.

### 1.2 Development runs and their numbers (from the design draft)

Order: old program unchanged with all switches off; then the new joint ranges and speed as the new base; then P alone on top.

| Step | Machine-hours *(estimate on 2.34 h per tour)* |
|---|---|
| Old program unchanged | 1.5 |
| New base, 6 tours | 15 |
| Settings of P, short runs | 18 to 28 |
| P, the same 6 tours | 16 |
| Base and P, 6 more seeds, 12 tours | 32 |
| **Together** | **83 to 93** |

- **Go on only if** in the 12 tours with P no turn is above **1.5** degrees **and** the mean square of the half turns is at most **0.55** (today 0.94). By luck, with no improvement, about 0.4 % would pass; the first condition alone about 4 %, and that figure is itself uncertain (up to 47 %).
- **Give up early** after 6 tours if the mean square is 0.80 or more, a turn is above 2.0, or the pressing causes a drop, a new contact or a new stop.
- The rule is strict on purpose: a repair that makes everything only 15 % smaller would pass in one case of ten.
- Even a full success proves little: 519 turns without a miss would be needed to show a chance below 50 %.

### 1.3 Against an endless loop

- **One attempt.** There is one candidate, so there is no second. Budget for development: **100 machine-hours** (before: 120 for two attempts). When it is used up or the numbers are missed, the work stops and comes back to you.
- Everything in writing before the first run, in one reviewed page with its own decision row: the changes, seeds, numbers, budget, the rule of the round **and the crash rule**, what replaces the comparison with old tours, the missing re-validation of the start sequence, whether G2 is run again.
- The program is locked between the last development run and the round. The round is the last. The limit of 2.0 stays. Every report names all rounds and attempts.

### 1.4 Calendar of way II

| Step | Days | How sure |
|---|---|---|
| Design page, programs, tests, reviews | 5 to 9 | *guess*; measured once: 6 days with three changes of the robot program |
| Development runs, D45 on the changed program (6 to 14 h) | 4 to 6 | hours from 1.2, about 20 h a day |
| The round, plans included (24 to 28 h) | 1.5 to 2 | measured: 1.6 days for round 3 |
| **Until the round is read** | **about 11 to 17** | |
| D-3, plan text, freeze, scored run | 7 to 14 | 74 to 100 machine-hours; the reviews are a *guess* |
| **Until the scored result** | **about 3 to 5 weeks** | |

## Annex 2. Is way II still right with one candidate? Critical points

1. **Not without the test.** I recommended way II when I believed there were two or three repairs, one of them cheap. One of them was an error of arithmetic, one more narrows the claim. What is left is a single untried idea.
2. **As a plain bet, way II is not clearly better.** If pressing works as the records suggest, the new round and the scored run together avoid both dangers in about 57 % of cases (65 % at best), against 38 % for way I. So pressing would have to work with a chance of about **60 to 70 %** to be worth it. Nobody can give that number today.
3. **What speaks for way II all the same:** if pressing fails already in development, way I is still open. Then only time is lost: about two weeks.
4. **What speaks for way I:** a result in one to two weeks, at odds that you accepted before round 3. A failed scored run may be followed by a new attempt with a new plan and new seeds (P-188 D-6); the failure stays in the record.
5. **The drop check stays a danger in both ways,** 23 % by itself, because the present rule keeps deciding.
6. **The two dangers are taken as independent.** The review found that acceptable.
7. **The test may leave the question open.** It looks at a few recorded turns, and its first version was found not ready (annex 3).
8. **I have changed the page five times in one day.** Each time a finding or a review was the reason. The review of the study says "usable with corrections".

## Annex 3. The test before the choice

### 3.1 The new test (in preparation)

- What it is: `experiments/D62_g4_repairs/` on `g5-plan-from-camera` (`5a4ee1a2`): recorded turns are replayed, the cube is set straight by hand, and the turn is made again beside unchanged and mirrored copies.
- Why C5 and X4 were replaced: C5's cube was hardly crooked, X4 comes from a tour with two-layer receives (3.2).
- **State: not ready.** The review (`docs/REVIEW_STRAIGHT_CUBE_TEST_2026-12-24.md`, `g4-decision-audit`, `0247a6b4`) found program and launcher sound, but the fixed readings not: they could call a real effect of the crooked cube "in between" or "the turn itself", and could call the test a success although the half turn, where nearly all of the
  risk lies, did not improve. All of this can be repaired on paper before the run.
- Its question will be put to you with the final turns, time and readings. It needs your own yes: it changes the cube's state by hand, and the log does not name it.

### 3.2 History: C5 and X4 (withdrawn as a question, 10:35Z)

These two were question 2 of the fourth version. They are **replaced,** not approved and not run.

| | **C5** | **X4** |
|---|---|---|
| What | replay of PR2 tour s28154 up to turn t4 (half turn, side −y, one-layer, measured 1.481 degrees); then the cube is set straight and the turn is made | the same with PR2 s28151, turn t18 (half turn, side +y, two-layer tour, 2.195 degrees) |
| Time | 27 to 40 minutes *(estimate)* | 1.8 to 2.7 h *(estimate)* |
| Fixed beforehand (D51, 2026-12-20) | 1.0 or more: the half turn ("cause 5"); 0.5 or less: the crooked cube ("cause 1"); otherwise mixed | 0.5 or less: crooked cube; 1.2 to 1.4, mostly about the normal of A's pads: the half turn; otherwise "neither as stated" |
| Valid only if | the replay is identical bit for bit, the unedited copy gives the old value, and the edit causes no overlap | the same |
| Approval | **not named in the log: needs your yes** | approved in P-208 (1), due after round 3 (P-209); beside the other project it needs your yes too |

Both are marked `DIAGNOSTIC_STATE_EDIT` and never enter a scored path. Sources: `OPTION_TESTS_READY.md` section 8 and `OPTION_DESIGNS.md` (`g4-pr2-rca`).

**What C5 would have meant** (as shown in the fourth version):

| If C5 shows after a turn with a straight cube | then | what it means for the choice |
|---|---|---|
| **0.5 degrees or less** (before: 1.48) | the crooked cube was the cause | **for way II:** pressing it straight has a reason |
| **1.0 or more** | the half turn itself is the cause | **for way I,** or for stopping: no repair on the list touches this cause without narrowing the claim |
| in between | both | nothing is decided; pressing would help only partly |

**One turn shows a direction, not a rate.** And C5 cannot answer equally well both ways: its cube was hardly crooked (0.48 degrees), so 1.0 or a little less is what one would expect anyway. A result of 0.5 or less would say much, 1.0 or more would say less.

## Annex 4. Where the figures come from

| Figure | Source |
|---|---|
| about one in two, 15 to 80 %; 24 %; the errors named above | `docs/REVIEW_CORE_ROTATION_RISK_2026-12-24.md` (`g4-decision-audit`, `09e8559f`), review of `CORE_ROTATION_RISK_2026-12-24.md` (`g5-plan-from-camera`). The two best curves, 38 and 58 %, worked out again by me |
| 0.33-0.35 | `docs/G4_ROUND3_CONFIRMATION_SHEET.md` (`g4-post-pr3-plan`), last part, "given a PR3 pass, P(scored 30/30)"; read again |
| 4 in 10; 15 to 65 %; 7 in 10; 57 and 65 % | (1 − twist)(1 − 0.23) with 50, 80, 15, 11 and 2 %; for the new round 10 instead of 20 tours; independence assumed |
| 11, 2 and 21 %; hours and numbers in 1.2 | `experiments/D62_g4_repairs/DESIGN_DRAFT.md` (`g5-plan-from-camera`, `dfad6d51`) and the review, section 4 |
| no undisturbed repeat with another seed exists for the second comparison | review, F4: those turns had an injected fault or followed one |
| 23 %, 0 to 53 % | `RELEASE_CHECK_RISK_2026-12-24.md` (`g4-pr3-independent-look`); worked out again |
| 2.34 h per tour, 1.6 days, 6 days; 74 to 100 h | records and launch times of rounds 1 to 3; runbook section 6 |

## Annex 5. The missed decisions, checked

| Step | Source (`FACT`) |
|---|---|
| Joint ranges approved: "narrow J2/J4 to the 1305 spec if the arms are 1305+" | P-17 |
| The model is revision 1305+ | P-96 (3) |
| "18 R2 requirements kept", accepted as the basis of the G2 plan | P-97 (4) |
| The kept ones include "R2-15 joint envelope (now 1305+)" and "R2-17 speed limits" | `docs/research/G2_STEP2_GRIPPER_FINGERTIP_PROPOSAL.md` line 104 |
| R2-17: "The controller enforces arm joint speed ≤ 3.14 rad/s"; "any violation fails the trial" | `docs/research/PHASE_2_REQUIREMENTS_FROM_PHASE_1.md` lines 308 to 315 |

**So R2-17 is confirmed as kept, by the same chain as R2-15.** Two things soften it: P-97 names a number, not the single points, so you may not have seen them one by one; and the G2 plan, which you approved later, does not take them over and does not say that it drops them.
How far it reaches, and what a correction would change: `experiments/D61_g6_long_plans/JOINT_RANGE_DECISION_2026-12-24.md` (`g5-plan-from-camera`, `ca55ed3c`). In short: 17 of 132 carries in 10 of 26 practice tours, always arm A's joint 2 at 120 instead of 116 degrees; joint 4 is never outside. 
**Speed** (checked by another agent, same file, section 8, `515c8236`; added here 09:27Z): only one movement is too fast, the way back of arm B's last joint, always one second long: 283, 424 or 565 degrees/s for 180, 270 or 360 degrees. In round 3 these are 29 of 60 turns, in all ten tours: 20 half turns and 9 quarter turns.
The hand is open then but still around the cube, which arm A holds; no contact effect was found. Real speeds are not recorded. The recorded torque proves at least 334 degrees/s for the 360-degree cases, so the limit was really exceeded there. **The fingers never exceed their upper limit:** at most 139 mm/s in round 3 against 225.

## Annex 6. Result of the audit of all decision rows

`docs/DECISION_AUDIT_2026-12-24.md` (`g4-decision-audit`, `cd242e35`): all 218 rows were checked. **No recorded result changes, and the approved numbers of G4 and G2 equal the code.** The second reader's page: `docs/AUDIT_SECOND_OPINION_2026-12-24.md` (same branch, `ae985864`). For your information only; no question today:

| Point | State |
|---|---|
| **A1** Before the scored G1 run we had agreed to settle whether the magnets fit into a real cube piece with enough wall; this was left out: in the one CAD model we examined the wall over the corner magnets would be 0.175 mm instead of our own target of 0.4 mm, which changes no simulated result but should be added to the G1 limitations | **confirmed with corrections** by a second reader. The 0.175 mm is calculated from one CAD model, not measured in a cube; the 0.4 mm is the simulation's own target. Proposed: limitation 13 in the G1 report. It needs your yes; later |
| **A2** All G4 tours begin with an improved start sequence that has worked well in unscored tests, but the separate re-validation we had planned for it was never done, so G4's text must say so (P-160, P-163, P-164 (7)) | **confirmed.** The sentence is drafted as limit 27. Later: drop the re-validation with a reason, or do it |
| **A3** When the practice rounds end, you rule on reinforcement learning in version 1 (P-168 R-3) | later, not before the G4 freeze |
| **B1** The report files of PR2 and PR3 lack disclosures that P-210, P-211 (e) and P-203 ask for | to be added with the PR3 records; the technical report has them |
| **B2** The repeats that should explain PR2's failures (P-208, P-209) are due now | 8 to 17 machine-hours. X4 belongs to them. **Corrected:** I wrote that no gate depends on them; with C5 they bear on the choice between the ways |

A2 bears on way II: see 1.3.

## Annex 7. Draft rows and withdrawn questions

**No question is answered.** Rows and commands for each case are prepared as text only in [`G4_AFTER_THE_ANSWERS.md`](G4_AFTER_THE_ANSWERS.md).

| Withdrawn question | Where it is now |
|---|---|
| "accept round 3" (both versions) | question 1. Whether it stays the base depends on the choice after the test. **A "yes" to it binds you to neither way** |
| "keep joint ranges and speed" (first), "way II" (second) | asked after the test |
| "C5 and X4 first" (fourth) | replaced by the new test; question 2, on hold |
| "our runs beside the other project" | asked again: for the test together with question 2, for longer runs after the choice |
| D45: order, and what counts as a drop | wait for the choice. The row on the drop must stand in the log before D45 starts |
| "two test files" | question 3 |

**On question 3:** the first file (`test_d59_loop.py`) has 113 tests. Its author reported all passed; the reviewer's run was refused by the permission system, and nobody tried another way. The second (`test_d49_camera_processes.py`) was never run; it is switched off by default. Its duration is not known.

Other annexes: [the drop check](G4_DROP_CHECK_DECISION.md), [the limits](G4_LIMITS_FOUND_AFTER_PR3.md), [all other rows and later questions](ROWS_AFTER_PR3_G5_G6_G7.md). They were written for way I; their facts still hold.
