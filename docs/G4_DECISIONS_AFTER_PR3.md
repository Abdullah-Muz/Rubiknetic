# G4 after round 3: what you were asked, and your answers

**Seventh version, 2026-12-24. All three questions are answered: "Yes to all three"** (2026-12-24, 08:58 local time). **Nothing is asked of you now.**

| Question | Your answer | Row on `main` | What follows |
|---|---|---|---|
| **1** round 3 accepted under V8 | yes | **P-223**; exception P-222, rulings P-221, disclosures P-224 to P-227 | records, report and filled plan text are on `main` (`4b5c2d7d`, `a91ccb17`) |
| **2** straight-cube test | yes | **P-219** | read: **letter A,** a reason to try the repair (**P-233**), corrected in **P-238** |
| **3** two test files | yes | **P-220** | G5's file: 113 of 113 passed (**P-236**, with stand-ins only). G6's file: 5 of 6 cases passed, one failed (**P-229**); repaired since. **The repeat was refused, so the repair is not shown with real processes; open** |

**Not approved by these answers** (P-223 says so): merge 2, the freeze, the scored run.
**Since then:** you were asked way I or way II ([`G4_CHOICE_AFTER_THE_TEST.md`](G4_CHOICE_AFTER_THE_TEST.md)) and approved the first step of way II, pressing, up to 60 hours (**P-234**).
**CORRECTION, 2026-12-24 (P-238): the gain from a straight cube was overstated.** Over all half turns a perfectly straight cube takes away about 0.25 of the twist (risk of a turn above 2.0 degrees 12 / 28 % instead of 38 / 58 %, by two fitted curves; you were told "12 to 28" and "38 to 58" as if they were ranges, corrected in P-242; for today use: about one in two, 15 to 80 % fits the data), perfect pressing about 0.12, not three quarters of 0.53. **Every figure below on what pressing "can reach" is too good:** "about 2 in 3", "12 to 16 %", "three quarters", 53 to 56 %. They are left as you saw them.
The pressing has not been started. **A new question is open:** aim the hand instead of pressing, or go on with the present robot. No answer to it is recorded here.

*Below: the page as it was when you answered (sixth version, `696928c3`), with the words of the three questions unchanged.*

**What we know.** Round 3 passed 10 of 10, under exception V8. For the scored run two dangers are known:
- **The cube twists in arm A's hand during a turn.** The limit is 2.0 degrees; the largest values so far were 1.82 and 1.75. The chance that at least one turn of the 20 clean tours goes over it is **about one in two; anything from about 15 to 80 % fits the data.**
- **The drop check can stop a good tour by mistake:** about 23 % (range 0 to 53 %).

So the chance that neither happens is roughly **4 in 10**. **This is not worse than what you were told before round 3:** the sheet of 2026-12-20 gave the scored run "about 0.33-0.35". My third version called the risk new. That was wrong. New are its cause, partly, and its name; not its size.

**What I got wrong as well.** (1) I offered "a half turn as two quarter turns" as a repair, with "38 % would become 3 %". It is none: the two parts together twist the cube as much as one half turn; the 3 % judged each part alone. (2) The crooked cube alone explains only about 24 % of the twisting on new data, not 43 %.

**So only one repair is left, and nobody has tried it:** pressing the cube straight before a turn. It helps only if the crooked cube is really the cause. A short test asks exactly that (question 2); it is ready and has not been run. **My recommendation: first this test, then the choice between way I (go on with the present robot) and way II (repair first).** Until then I recommend neither.

| | Question (yes or no) | I recommend | Without an answer |
|---|---|---|---|
| **1** | Do you accept round 3 as a passed practice round, under exception V8? | Yes | Its records stay uncommitted, on this laptop only |
| **2** | May the **straight-cube test** run? It repeats five recorded turns of practice round 2: the half turns s28156 t4, s28160 t8, s28154 t4 and s28154 t6, and the quarter turn s28156 t2. Shortly before each turn the simulated cube is set **by hand** into other positions in arm A's grip: straight, half as crooked, and crooked the other way. This is only for finding a cause and never part of a run that counts. It takes 3.3 to 5.8 hours and would run beside your other project. | Yes | Nothing runs. The choice between the ways rests on what is known today |
| **3** | May two test files be run once each, on a quiet machine? One holds the full test of the G5 loop, the other starts and stops real processes of its own (G6) | Yes | They stay untested; G5's scored tours and G6 wait |

**What the result of question 2 will say.** It is a share: how much of a large twist goes away when the cube lies straight.
- **A**, the whole range of the share at 0.15 or above: a reason to try the repair. Not a promise that it works.
- **B**, the whole range at 0.10 or below: no reason for the repair.
- **C**, everything else: open. **The test can rarely rule the repair out:** even if a straight cube changed nothing, B would come out in only about 10 % of cases if the copies scatter as the records do (0.4 degrees); in 90 % if they scatter little (0.1). So C does not mean "the repair does not help".

No letter chooses between the ways.

*Later, after the test:* way I or way II; the order and the rules of the drop test D45; time limit and crash rules; reinforcement learning in version 1; one more limitation for the G1 report.

---

## Annex 1. Preview: the two ways (to be chosen after the test)

*Added after the acceptance: of the statements written down before round 3, two did not hold (P4 and P7; `4c450fbf` on `g4-post-pr3-plan`). P4 weakens the reading that the half turn itself is the cause of the twist. It does not show that the crooked cube is the cause; that is what the test asks.*

*Changed 2026-12-24, 10:49Z, after the review of the repair draft (`docs/REVIEW_REPAIR_DESIGN_2026-12-24.md`, `g4-decision-audit`, `b207994f`): the repair is tried first on the present robot, and it is judged by comparing the same turns. **All percentages here are estimates** from 105 recorded turns; they are good for comparing, not for the second digit.*

| | **Way I: go on with the present robot** | **Way II: repair first** |
|---|---|---|
| What | Round 3 stays the base; state the risks; freeze; scored run | First **one** repair, pressing the cube straight, tried on the present robot in development. Only if it shows an effect: joint ranges and joint speed as once approved. Then **exactly one** new practice round, which lifts "no fourth round" (P-209, P-210 (2)) |
| Time until the scored result | about 1 to 2 weeks *(guess)* | about 3 to 5 weeks *(guess)*. Whether pressing helps is known after about 1 to 2 weeks |
| Extra machine time before the freeze | 6 to 14 h (D45) | about 100 to 130 h; 35 to 45 h until the first answer on pressing |
| Chance that neither known danger strikes in the scored run | about 4 in 10 (15 to 65 %) | if pressing does what it can reach: about 2 in 3 **[too good, see the correction at the top]**, after a new round that must be passed first. If it does nothing: 4 in 10, weeks later |
| **Strongest objection** | "You start a run that you expect to fail more often than not. If it fails, you will repair and try again anyway." | "You change the robot until it passes, after promising that round 3 would be the last. And everything rests on one repair that nobody has tried." |

A higher limit is not proposed: it would come after seeing the values (P-208 (4) already left it out).

**What if pressing fails in development?** Then the present robot was never changed, round 3 stays valid and way I stays open. Checked against P-210 (2), which voids round 3 after "any change under the frozen controller paths":
- `FACT`: development on a branch changes no frozen file on `main`. The tools compare `main` with round 3's launch commit (`post_pr3.sh`, step `postmerge`; P-212 (5)). The branch `g4-optionA-dev` has carried its 20 guarded lines in `seq_tour.py` since 2026-12-20, by P-208 (3), before and during round 3.
- `INFERENCE`: so round 3 loses its role only when the changed program goes to `main` for the new round. The words of P-210 (2) do not mention branches; the decision row should say it.

The question would then be: way I with the risk written down, or end G4 here for now. A failure in the new round itself would be worse: going back to the old robot would look like choosing the better result.

### 1.1 From the test's result to the choice

The test of question 2 measures which **share** of the twist goes away when the cube is straight about all axes. Pressing can reach about three quarters of that. **[P-238: the share must be that of all half turns, about 0.25; perfect pressing about 0.12.]**

| Measured share | What it means | Way I: no turn above 2.0 in the scored run | Way II: none in the new round **and** the scored run |
|---|---|---|---|
| **below 0.10** | **no reason for pressing.** Way II is worse, because the extra round is one more place to fail | 62 / 42 % | about 49 to 60 / 27 to 37 % |
| **0.10 to 0.20** | about equal; way II costs weeks for little | the same | about 60 to 71 / 37 to 48 % |
| **0.20 and more** | **a reason to try pressing** (from 0.35 a clear one) | the same | about 71 / 48 % and rising |

*Estimates.* The two figures belong to the two curves that fit best (Rayleigh / Weibull). They concern the twist only: the drop check's 23 % comes on top in both ways, and weeks, a further round and new parts in the program speak against way II in every row. If the result's own range covers several rows, the test has not decided between them. No row says that pressing works.

**The letters of the test have other borders:** A from 0.15, B up to 0.10. They only say whether there is a reason to *try* pressing. An A with a share between 0.15 and 0.20 is such a reason, but does not yet make way II the better way.

### 1.2 The only candidate: P, press the cube straight before a turn

| | |
|---|---|
| How | arm B holds the cube loosely, two layers deep, across arm A's pads; A loosens; B pushes the cube flat; A closes again; then the turn as today. Prepared program: candidate A4 in D57 (`g4-optionA-dev`), **never run** |
| **What it can reach** | **about three quarters of the possible gain** *(estimate)* **[too good, see the correction at the top]**. From its side B can straighten two of three axes. At turns on side +x, 48 of 105, the crookedness across A's pads stays; the largest turn of round 3 was one of them. Risk of a turn above 2.0 in 20 tours: about 12 to 16 % instead of about one in two |
| **It shifts the cube** | by about 0.5 to 1 mm in arm A's grip before every turn *(estimate)*. **No rule covers that yet,** and the controller does not correct for it. A limit must be named before the first run |
| Other new risks | arm A holds with little force for about 2 s: a drop is possible. The pressing twists the cube on purpose; that twist is outside today's rule, so it must be recorded and judged, or it hides the problem |
| Not checked | whether B has room for this grip at turns on the sides ±y, more than half of all turns |
| The claim | **needs a row of its own.** P-211 (a) says that the controller code is unchanged, and its phrase speaks of one-layer receives. Proposed addition: "with a two-layer pressing grip before each turn". P-168 D-8 (a straightening step only if a pilot shows more than about 1 degree) is met and must be named |
| Drop check | the present rule keeps deciding. The form "one more window before a stop" is only computed and logged |

**With the new speed and joint ranges G4 would no longer make the turn that G2 tested.** G2 stays passed, but it then supports G4 only by similarity. G4's text must say so in its first section, or G2's turn trials are run again on the new version (3.2 h). The new turn must be an openly named G4 function, not a silent replacement, and the fault test TF4 must be shown to work with it.

**Taken out:** "a half turn as two quarter turns" (named here until 10:13Z with 3 to 6 %). `FACT`, worked out again by me from the 105 one-layer turns: the mean square of the twist is 0.943 for half turns and 2 x 0.471 = 0.942 for two quarter turns. Judged as a whole the chance stays at 38 %.

### 1.3 Development runs

| Step | Machine-hours *(estimate, 2.34 h per tour)* |
|---|---|
| Program unchanged when pressing is switched off | 1.5 |
| Settings of the pressing, short runs | 18 to 28 |
| First six tours with pressing, on the present robot | 16 |
| **First answer** | **35 to 45** |
| Six more tours with pressing | 14 to 16 |
| **Decision on pressing** | **50 to 60** |
| Only then: joint ranges and speed, with new plans, identity checks and a few tours | 20 to 30 |
| **Together** | **70 to 90** |

**How pressing is judged: the same turns with and without it.**
- The turns without pressing exist already: one-layer tours of round 2 (5) and round 3 (10), with plans, seeds and records. Round 2's are development data (P-212 (1)). **If round 3's tours are used, the row must say so;** round 3's own result does not change by that. D57's program accepts only its own seeds and must be adapted.
- Judged is the difference per pair, with its range, and the wanted size of help, both fixed beforehand. **How much help is enough** is a question of value for you, for example "the risk at least halved".
- *Estimate, rough:* twelve pairs would show a real share of 0.3 in about 64 % of cases, 0.5 in about 93 %.
- **Hard stops stay:** a turn above 2.0, a drop, a new contact, a shift or a twist of the pressing above its limit.
- **Why not the rule named here before** ("no turn above 1.5 in 12 tours, mean square at most 0.55"): it would throw away a repair that cuts the risk to a third in about 85 to 88 % of cases, and more tours make that worse. The 1.5 is still reported.
- Even a full success proves little: 519 turns without a miss would be needed to show a chance below 50 %.

### 1.4 Against an endless loop

- **One attempt.** One candidate, one set of numbers fixed beforehand. Budget: **60 machine-hours until the decision on pressing, 90 for all development.** If pressing fails, or the hours are used up, the work stops and comes back to you, and joint ranges and speed are not built for G4 without a new decision.
- Everything in writing before the first run, in one reviewed page with its own decision row: the changes, the pairs, the numbers, the limit for the shift, budget, the rule of the round **and the crash rule**, what replaces the comparison with old tours, the missing re-validation of the start sequence, whether G2 is run again.
- The program is locked between the last development run and the round. The round is the last. The limit of 2.0 stays. Every report names all rounds and attempts.

### 1.5 Calendar of way II

| Step | Days | How sure |
|---|---|---|
| Design page, pressing program, tests, reviews | 4 to 7 | *guess* |
| Development runs until the decision on pressing (50 to 60 h) | 2.5 to 4 | about 20 h a day |
| **Until it is known whether pressing helps** | **about 7 to 11** | |
| Joint ranges and speed: program, plans, tests, runs (20 to 30 h); D45 on the changed program (6 to 14 h) | 3 to 5 | *guess*; measured once: 6 days for three changes of the robot program |
| The round, plans included (24 to 28 h) | 1.5 to 2 | measured: 1.6 days for round 3 |
| **Until the round is read** | **about 11 to 18** | |
| D-3, plan text, freeze, scored run | 7 to 14 | 74 to 100 machine-hours; the reviews are a *guess* |
| **Until the scored result** | **about 3 to 5 weeks** | |

## Annex 2. Is way II still right with one candidate? Critical points

1. **Not without the test.** I recommended way II when I believed there were two or three repairs, one of them cheap. One of them was an error of arithmetic, one more narrows the claim. What is left is a single untried idea.
2. **As a plain bet** **[too good, see the correction at the top]**: if pressing does what it can reach, the new round and the scored run together avoid both dangers in about 53 to 56 % of cases, against 38 % for way I *(estimates)*. **Corrected 2026-12-24** (`b95db089`, K1): I had written that pressing must therefore work with a chance of about 70 % to be worth it. That holds only if a failed repair would also close way I. It does not (point 3). So trying pressing first costs 7 to 11 days and up to 60 machine-hours, not chance; what remains is the risk of taking a useless repair for a good one.
3. **What speaks for way II all the same:** pressing is tried on the present robot. If it fails, way I is still open, and about 7 to 11 days are lost, not the base.
4. **What speaks for way I:** a result in one to two weeks, at odds that you accepted before round 3. A failed scored run may be followed by a new attempt with a new plan and new seeds (P-188 D-6); the failure stays in the record.
5. **The drop check stays a danger in both ways,** 23 % by itself, because the present rule keeps deciding.
6. **The two dangers are taken as independent.** The review found that acceptable.
7. **The test may leave the question open.** It looks at five recorded turns, and it can rarely rule pressing out (annex 3).
8. **I have changed the page six times in one day.** Each time a finding or a review was the reason. The review of the study says "usable with corrections".

## Annex 3. The test before the choice

### 3.1 The straight-cube test (question 2)

- What it is: five recorded turns of round 2 are replayed. Shortly before each turn the simulated cube is set by hand to straight, half as crooked, and crooked the other way (half and full), and the turn is made again. The four half turns count, the quarter turn stands beside them.
- Page with turns, readings and limits, fixed before any run: `experiments/D62_g4_repairs/C5_X4_READINGS_BEFORE_RUN.md` (`g5-plan-from-camera`, `8260e6e2`, one wording corrected in `e9c6f253`).
- **State: ready to run after your yes, not run.** The first version was reviewed as not ready (`0247a6b4`), the second needed two corrections (`f2a0d70d`), the third is confirmed (`732ae2b1`; all in `docs/REVIEW_STRAIGHT_CUBE_TEST_2026-12-24.md`, `g4-decision-audit`).
- **What a share could bring at best** *(estimate; perfectly straight cube)*: at 0.15 the risk of a turn above 2.0 degrees falls from 38 to 21 or from 58 to 40 %, at 0.30 to 9 or 23 %. Pressing reaches about three quarters of the share. **[P-238: valid for a share over all half turns, not for the four that were picked.]**
- **How often each letter comes out** *(made-up results)*: share 0: B in 90, 38 or 10 % at a scatter of 0.1, 0.2 or 0.4 degrees, otherwise C. Share 0.30: A in 100, 64 or 19 %. Share 0.50: A in at least 77 %.
- The four turns come from three tours of round 2. The test says nothing about the program of round 1 or 3, and does not show that pressing makes the cube straight.
- Not tried yet: a real replay with this program, stopping it during a real run, its time beside your other project.
- Without it: way I or way II is chosen on today's knowledge (annex 2, points 2 to 4).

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
| 4 in 10; 15 to 65 %; 2 in 3; 53 to 56 % | (1 − twist)(1 − 0.23) with 50, 80, 15, 12 and 16 %; for the new round 10 instead of 20 tours; independence assumed |
| three quarters; 12 to 16 %; the shift; the table in 1.1; 64 and 93 %; order and hours in 1.3 | `docs/REVIEW_REPAIR_DESIGN_2026-12-24.md` (`g4-decision-audit`, `b207994f`), a review on paper of `experiments/D62_g4_repairs/DESIGN_DRAFT.md`; its calculation is not committed, and I did not repeat it, except the 12 % |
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

A2 bears on way II: see 1.4.

## Annex 7. Draft rows and withdrawn questions

**The three questions are answered (P-219, P-220, P-223).** Rows and commands for each case are prepared as text only in [`G4_AFTER_THE_ANSWERS.md`](G4_AFTER_THE_ANSWERS.md).

| Withdrawn question | Where it is now |
|---|---|
| "accept round 3" (both versions) | question 1. Whether it stays the base depends on the choice after the test. **A "yes" to it binds you to neither way** |
| "keep joint ranges and speed" (first), "way II" (second) | asked after the test |
| "C5 and X4 first" (fourth) | replaced by the straight-cube test; question 2 |
| "our runs beside the other project" | question 2 asks it for the test only; for longer runs after the choice |
| D45: order, and what counts as a drop | wait for the choice. The row on the drop must stand in the log before D45 starts |
| "two test files" | question 3 |

**On question 3:** the first file (`test_d59_loop.py`) has 113 tests. Its author reported all passed; the reviewer's run was refused by the permission system, and nobody tried another way. The second (`test_d49_camera_processes.py`) was never run; it is switched off by default. Its duration is not known.

Other annexes: [the drop check](G4_DROP_CHECK_DECISION.md), [the limits](G4_LIMITS_FOUND_AFTER_PR3.md), [all other rows and later questions](ROWS_AFTER_PR3_G5_G6_G7.md). They were written for way I; their facts still hold.
