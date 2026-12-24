# G4 after round 3: what you are asked

**Third version, 2026-12-24, 09:59Z. The recommendation has changed.** A few hours ago this page recommended way I (old version: commit `6d34abd9`). **The questions are new as well: please answer these four, not the old six.** No answer is recorded here and nothing was changed.

**What is new.** Before most turns arm A holds the cube slightly crooked. The turn then twists the whole cube in its hand. The limit is 2.0 degrees; the largest values so far were 1.82 and 1.75 with the present grip. A study finished today gives **a chance of about 38 to 58 % that at least one turn of the 20 clean scored tours goes over the limit** and fails the run;
the honest range is about 1 to 78 %. The drop check, which can stop a good tour by mistake, adds its 23 %. **Together about 52 to 68 %** (if the two are independent). Two approved decisions, joint ranges and joint speed, were also not carried out.

| | **Way I: go on with the present robot** | **Way II: repair first** |
|---|---|---|
| What | Round 3 stays the base; state the risks; freeze; scored run | Correct joint ranges, joint speed and drop check, and repair the crooked cube. Try all of it on old development seeds. Then **one** new practice round, with its rule written beforehand |
| Time until the scored result | about 1 to 2 weeks *(guess)* | about 2 to 4 weeks *(guess)*, up to 5 if a second repair is needed |
| Extra machine time before the freeze | 6 to 14 h | about 60 to 100 h for one repair that works |
| Chance | about 32 to 48 % that neither of the two known problems strikes; other failures come on top | not known. It depends on a repair that nobody has tried |
| **Strongest objection** | "You start a run that you expect to fail about every second time. If it fails, you will repair and try again anyway." | "You change the robot until it passes, after promising that round 3 would be the last. And you do not know that the repair works." |

**Way II can fail too.** If the repair does nothing, the new round goes over the limit with a chance of 21 to 35 %. The crooked grip explains only 43 % of what was seen on new data. And ten good tours would not prove the repair. I do not recommend a higher limit: it would come after seeing the values, and P-208 (4) already left it out.

**My recommendation now: way II.** A failure in practice costs days; a failed scored run stays in the record as "G4 not passed". If a quick answer matters more to you than the chance to pass, way I is honest too, with the risks written down before.

| | Question (yes or no) | I recommend | Without an answer |
|---|---|---|---|
| **1** | Do you accept round 3 as a recorded practice result, passed under exception V8, although it will no longer be the base for the freeze? | Yes. (With a "no" to question 2 it stays the base) | Its records stay uncommitted on this laptop only |
| **2** | Way II: may the robot be repaired, and may there be **exactly one** more practice round? This lifts "no fourth round" (P-209, P-210 (2)) once. "No" means way I | Yes | Nothing is built, nothing is frozen |
| **3** | May our runs go on beside your other project, one of ours at a time? | Yes | They wait until it is not running |
| **4** | May two test files be run once each, on a quiet machine? One holds the full test of the G5 loop, the other starts and stops real processes of its own (G6) | Yes | They stay untested; G5's scored tours and G6 wait |

*If you had already answered the old page: its question 2 was asked the other way round. A "no" there is a "yes" here.* **Later:** the two questions about the drop test D45. It should test the changed robot, because results from the old one would not count for a new drop check. Also later: time limit, crash rules, reinforcement learning in version 1, one more limitation for the G1 report.

---

## Annex 1. A first plan for way II (`PROPOSAL`; nothing decided, nothing built)

### 1.1 Candidate repairs for the crooked cube

| | **Q: a half turn as two quarter turns** | **P: press the cube straight before a turn** | **L: leave out the worst kind of half turn** |
|---|---|---|---|
| How | B turns 90°, opens, goes back, grips again, turns 90° | B holds the cube loosely across A's pads and pushes it flat (candidate A4 in D57, branch `g4-optionA-dev`; a prepared program exists, never run) | the planner takes another side for half turns on side −y (candidate A5) |
| What the records suggest | 38 % would become 3 %, 58 % would become 6 %; with another shape of the tail nothing improves (63 to 72 %) | It removes the crooked part only. D57 expects **1.06 to 1.55°** to remain on half turns on the sides ±y, so it may not be enough there | −y half turns have the highest mean (1.32°), but only 8 were seen. The largest one-layer values came from −y (1.82°) **and** +x (1.75°) |
| The claim | "half turns are made as two quarter turns" | unchanged | "without half turns on one side": another narrowing |
| Plans | more turn steps, all plans new; the moves of the scramble stay | the same steps, 13 to 20 minutes more per tour (D57's estimate) | more handoffs |
| Drop check | no effect expected | could also help: the false stops came after carries with a crooked cube *(guess)* | no effect |
| Other gain | the wrist never comes near its end stop; the way back is at most 270° | - | - |
| **Danger** | **It can hide the problem instead of solving it:** two small twists instead of one large one, each under the limit. So the twist over the whole half turn must be measured and judged as well | the pushing itself may twist or drop the cube | selecting after seeing the data |

`PROPOSAL`: Q first (cheapest, no new contact), P second. L only as a fallback. A higher limit is not among them.

### 1.2 Fixed in writing before the first development run

One design page with its own decision row, reviewed by somebody who did not write it:
1. the exact change for joint ranges, joint speed, drop check, and each repair, with its order;
2. the seeds: old development seeds only (29875 to 29898, all used before); the ten seeds of the round from the reserve 28173 to 28199;
3. what is measured: the twist per turn, **and for a half turn made in two parts the twist over both**, the drop check's margins, handoff shifts;
4. the numbers that mean "go on" and "give up" (1.3), and the limit of 2.0°, unchanged;
5. the budget and the number of attempts (1.4);
6. the rule of the round: ten tours, ten must pass, no top-up, one planned stop and restart, what happens after a crash that comes from outside. **This time the crash rule is written before the launch;**
7. what replaces the bit-for-bit comparison with old tours, which a new start posture breaks;
8. whether the start sequence B1c gets its missing re-validation in the same go, and whether G2 is run again on the changed program (3.2 h).

### 1.3 What the development runs must show before the round

| Check | Wanted | Why this number |
|---|---|---|
| Largest twist in 12 tours, 72 turns | **no turn above 1.5°**, for half turns also over both parts | so far 4 of 105 one-layer turns were above 1.5°. Without any improvement 72 turns would pass this by luck in only about 6 % of cases |
| Mean twist of half turns | clearly below today's 0.83° | the whole shape must move, not only the tail |
| Pressing or splitting itself | no new contact, no drop, no safe stop | rules S1 to S5 of D57 |
| Drop check | no stop in a good tour; all six old drops still found offline as today | the change must not cost real drops |
| D45 on the changed program | read against its page, fixed before | its first comparison run needs a new reference tour |

**What they cannot show:** that the risk is small. To show a chance below 50 % for 20 tours by counting alone, 519 turns without a miss are needed (87 tours), for below 10 % 3,412.

### 1.4 Against an endless loop

- At most **two** repair attempts. Each has its label and its numbers before it runs; every result is kept, also the bad ones.
- A total budget for development, `PROPOSAL`: 120 machine-hours. When it is used up, or both attempts miss 1.3, **the work stops and comes back to you.** No third repair, no round.
- The robot program is locked between the last development run and the round. The round is the last one, whatever it shows.
- The limit of 2.0° is not touched on the way.
- Every G4 report names all rounds and all attempts.

### 1.5 Machine time and calendar

| Step | Machine-hours | Rests on |
|---|---|---|
| Old program unchanged when the new parts are switched off | 1.5 | two runs of 46 minutes (measured once, D46) |
| Settings for the repair, short runs | 0 (Q) to 28 (P) | D57's estimate; *guess* |
| 12 development tours with everything, plans included | 29 to 31 | 2.34 h per tour (round 3, beside another project); plans 1 to 1.5 h for ten |
| D45 on the changed program | 6 to 14 | estimate of its own page |
| The round, plans included | 24 to 28 | round 3; a little more with pressing |
| **Together, if the first repair works** | **about 60 to 100** | a second attempt adds about 30 to 60 |

| Calendar | Days | How sure |
|---|---|---|
| Design page, programs, tests, reviews | 5 to 9 | *guess.* Measured once: 6 days from one round's end to the next launch, with three changes of the robot program. Now it is four changes and one of them is untried |
| Development runs and D45 | 2 to 4 | from the hours above, running most of the day |
| The round | 1.5 to 2 | measured: 1.6 days for round 3 |
| **Until the round is read** | **about 9 to 15** | |
| Second attempt, if needed | + 3 to 6 | *guess* |
| D-3, plan text, freeze, scored run | 7 to 14 | 74 to 100 machine-hours are measured or estimated in the runbook; the reviews are a *guess* (G2's plan took 7 rounds) |
| **Until the scored result** | **about 2 to 4 weeks; up to 5 with a second attempt** | |

## Annex 2. Where this recommendation is weak

1. **The new figure is young.** The study was finished today and has had no second review. I worked out its two main values again (38 and 58 %) and they are right, **but only if half and quarter turns are treated apart.** That fits better; if all turns are put together, the same two shapes give 20 and 49 %. At the lower end of its range (1 %) way II would cost weeks for nothing.
2. **The two risks are taken as independent.** Both come from a crooked cube in arm A's hand, so they may strike together. Then the sum is smaller than 52 to 68 %.
3. **Nobody knows that a repair works.** On data that the rule had not seen, the crooked grip explains 43 % at best. Nearly straight cubes were twisted a lot as well (PR2 s28160: 1.56°).
4. **Repair Q changes what is measured.** If the whole half turn were not judged too, it would come close to a changed limit.
5. **The round is a weak test.** Even with no improvement, ten tours would stay under the limit in 65 to 79 % of cases. The development runs carry the proof, not the round.
6. **Four changes at once** can bring new faults, and everything that was tested with the old start posture is lost. Counting round 3 alone, the chance that ten new tours all pass is about one half.
7. **It is a fourth round after "no fourth round".** The more rounds, the more a pass can be luck. This must stand in every report.
8. **Way I has one good argument that should not be hidden:** its chance of about one third to one half comes much sooner, and after a failed scored run a new attempt is allowed (P-188 D-6), with a new plan and new seeds. The failure would stay in the record.
9. **I changed my mind within hours,** because new findings came in. More may come. An independent look at the study before the first development run is part of the plan (1.2).

## Annex 3. Where the figures come from

| Figure | Source |
|---|---|
| 38 to 58 %, 1 to 78 %; 21 to 35 % for ten tours; 43 %; 519 and 3,412 turns; Q's 3 and 6 % | `experiments/D61_g6_long_plans/CORE_ROTATION_RISK_2026-12-24.md` (`g5-plan-from-camera`, `7af21f45`). 38, 58, 21 and 35 worked out again by me from the records |
| 23 %, 0 to 53 % | `RELEASE_CHECK_RISK_2026-12-24.md` (`g4-pr3-independent-look`); worked out again |
| 52 to 68 % | 1 − (1 − 0.38)(1 − 0.23) and the same with 0.58; independence assumed |
| 6 % in 1.3 | (101/105) to the power of 72 |
| 1.82°, 1.75°, mean 0.83° for half turns | records of the 18 one-layer tours |
| 1.06 to 1.55° left after pressing | `OPTION_A_PLAN_AFTER_PR3.md` section 6 (`g4-optionA-dev`), an inference from records |
| 23.4 h, 2.34 h per tour, 1.6 days, 6 days | records and launch times of rounds 1 to 3 |
| 74 to 100 h after the round | runbook section 6, without D45 |

## Annex 4. The missed decisions, checked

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

## Annex 5. Result of the audit of all decision rows

`docs/DECISION_AUDIT_2026-12-24.md` (`g4-decision-audit`, `cd242e35`): all 218 rows were checked. **No recorded result changes, and the approved numbers of G4 and G2 equal the code.** The second reader's page: `docs/AUDIT_SECOND_OPINION_2026-12-24.md` (same branch, `ae985864`). For your information only; no question today:

| Point | State |
|---|---|
| **A1** Before the scored G1 run we had agreed to settle whether the magnets fit into a real cube piece with enough wall; this was left out: in the one CAD model we examined the wall over the corner magnets would be 0.175 mm instead of our own target of 0.4 mm, which changes no simulated result but should be added to the G1 limitations | **confirmed with corrections** by a second reader. The 0.175 mm is calculated from one CAD model, not measured in a cube; the 0.4 mm is the simulation's own target. Proposed: limitation 13 in the G1 report. It needs your yes; later |
| **A2** All G4 tours begin with an improved start sequence that has worked well in unscored tests, but the separate re-validation we had planned for it was never done, so G4's text must say so (P-160, P-163, P-164 (7)) | **confirmed.** The sentence is drafted as limit 27. Later: drop the re-validation with a reason, or do it |
| **A3** When the practice rounds end, you rule on reinforcement learning in version 1 (P-168 R-3) | later, not before the G4 freeze |
| **B1** The report files of PR2 and PR3 lack disclosures that P-210, P-211 (e) and P-203 ask for | to be added with the PR3 records; the technical report has them |
| **B2** The repeats that should explain PR2's failures (P-208, P-209) are due now | 8 to 17 machine-hours; no gate depends on them |

A2 bears on way II: see 1.2, point 8.

## Annex 6. Draft rows and older questions

**No question is answered.** The rows for "yes" to all four, and the rows and commands for way I, are prepared as text only in [`G4_AFTER_THE_ANSWERS.md`](G4_AFTER_THE_ANSWERS.md).

| Old question (`6d34abd9`) | Now |
|---|---|
| 1, accept round 3 | question 1, with the addition that it is no longer the base |
| 2, keep joint ranges and speed | question 2, **the other way round** |
| 3, D45 before D-3; 4, what counts as a drop in D45 | **wait.** D45 should test the changed program. The row for question 4 must stand in the log before D45 starts, so it will be asked again in time |
| 5, beside the other project | question 3 |
| 6, two test files | question 4 |

**On question 4:** the first file (`test_d59_loop.py`) has 113 tests. Its author reported all passed; the reviewer's run was refused by the permission system, and nobody tried another way. The second (`test_d49_camera_processes.py`) was never run; it is switched off by default. Its duration is not known.

Other annexes: [the drop check](G4_DROP_CHECK_DECISION.md), [the limits](G4_LIMITS_FOUND_AFTER_PR3.md), [all other rows and later questions](ROWS_AFTER_PR3_G5_G6_G7.md). They were written for way I; their facts still hold.
