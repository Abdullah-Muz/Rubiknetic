# Aiming instead of pressing: the smallest experiment (design, version 2)

**2026-12-24. On paper only; UNSCORED. Changed after the review "READY WITH CHANGES" (`docs/REVIEW_DESIGN_AIM_2026-12-24.md`, `e043fcd7`); this version is not reviewed. The user has not answered; P-234 covers pressing only.** Unmarked statements are `PROPOSAL`. No program for a run is written.
Base: `docs/G4_SOURCE_OF_THE_CROOKED_CUBE_2026-12-24.md` (`a4d190a4`). Numbers: `aim_numbers.py`, `aim_numbers_v2.py`, `results/aim_numbers_*2026-12-24.json`. Replaces version 1 (`fa775faa`); section 11 answers the review.

**Sentence for every text about this:**
> "Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs, not measured by a robot. It makes the twist during a half turn smaller; it does not make the cube lie straighter."

## 1. In short

1. **The idea.** A half turn brings the cube to a fixed place per side, about 0.7 degrees beside straight, almost wherever it starts. If the cube already lies near that place, it twists less. So arm A receives it with its hand turned by a calculated angle of at most 1.0 degree.
2. **What it could bring** (chance of a turn above 2.0 degrees in the scored run; today 38 / 58 %): 4 / 11 % as on paper, 8 / 21 % half as strong, 10 / 25 % without PR3's three largest turns. **For new tours I expect about 16 / 34 %.** Section 2.
3. **What a success would cost:** a new practice round, which P-209 does not allow today, a changed controller and a changed claim, weeks. Section 3. **If the user does not want that, the experiment is not worth its hours.**
4. **Hours:** step 1 with its trial 2.9 (slow 4.2); then a stop and a report. Step 2 only on a separate word: 6.3 more (slow 9.3). Together 9.2 (13.6).
5. **My forecast:** the cube follows the hand 80 %; "less twist in seen tours" by the stricter rule **45 %**; a new round confirms at least 0.25: 35 % (the reviewer says 45 %).

## 2. The missing number: the risk above 2.0 degrees

Two curves as before (Rayleigh / Weibull), 32 half turns and 88 quarter turns in 20 clean scored tours, quarter turns as today. "Gone" = part of the mean square of **all** half turns of the group, aimed or not, not of picked ones (P-238). Ranges: whole tours drawn, 95 %.

| Case | Gone | Risk, % | Risk at the ends of the range, % |
|---|---|---|---|
| today | 0 | 38 / 58 | |
| **as on paper,** PR3 with numbers from the tours before it (20 half turns) | 0.44 (0.07 to 0.59) | **4 / 11** | 2 / 4 to 30 / 50 |
| **the twist answers half as strongly,** PR3 | 0.31 (0.14 to 0.40) | **8 / 21** | 4 / 14 to 22 / 41 |
| **PR3 without its three largest half turns** | 0.28 (-0.16 to 0.55) | **10 / 25** | 2 / 6 to 58 / 74 |
| as on paper, all 37 half turns, each with numbers from the other part | 0.54 (0.37 to 0.63) | 2 / 6 | 2 / 4 to 5 / 16 |
| exactly the 0.25 that is asked for | 0.25 | 12 / 28 | |
| **my own expectation for new tours** | 0.20 (-0.10 to 0.45) | **16 / 34** | 3 / 10 to 50 / 68 |

- Curves fitted anew to the 37 aimed turns, instead of shrinking today's curves, give 2 / 3 % where the table has 2 / 6. The shape of the tail is a guess either way.
- **Leaving out the largest turns is picking too,** only the other way round. The true value for new tours lies most likely between these rows.
- These are chances **about the twist only.** The false drop stop (P-227, about 23 %) is not touched. With my expectation the chance that neither strikes is about 50 to 65 %, today about 32 to 48 %.

## 3. What follows if it works

The user should know this **before** the first run:

1. **A new practice round.** The controller would no longer be the one that passed round 3. Ten fresh tours are needed, about 24 to 28 machine-hours, and P-209 allows no fourth round: he would have to decide that anew. Only that round would test the numbers on tours nobody has seen.
2. **Another claim.** G4 would have to say, wherever it is named, the sentence at the top of this page. P-211 (a), "the controller code is unchanged", would have to be amended. A strict outside reader will say that the controller was tuned with the simulator's truth to the very number that is scored.
3. **Less support from G2.** The turn itself stays G2's, but it starts from a cube laid crooked on purpose.
4. **Weeks,** not days: programs, reviews, the round, the texts, then the freeze.
5. **Round 3 stays valid as a record,** and the way without aiming stays open until such a round is started.

## 4. The experiment

- **Branch:** in the last receive by arm A before the half turn, after A's transit (`T1`), before A moves in (`R1`). A's hand is empty, B holds the cube. Record and branch start from the same state.
- **The only change:** the target of A's hand in `R1` (`seq_tour.py` 728-730) is turned by the angle about the point where the controller believes the cube's centre to be; the hand's base moves by at most 3 mm. Before the turn the program brings the hand back to its planned direction anyway (`recentre`, line 811), and the cube turns with it.
- **End:** after the next handoff; at the end of a tour after the turn.
- **Before the trial, without a step:** can A's hand reach every turned target, and what are the real gaps with it (method of P-239)? A target that cannot be reached or a gap below 10 mm ends the plan for that turn before the run.

| Step | What | Hours, usual | Slow |
|---|---|---|---|
| trial | s28171 t2, one branch; only "complete: yes or no" | 0.4 | 0.5 |
| **step 1** | s28164 t2, t6; s28163 t4, t8: all three sides | 2.5 | 3.7 |
| **stop: reading and report; step 2 needs a new word from the user or from the main session on his behalf** | | | |
| step 2 | s28167 t2; s28166 t4; s28171 t2, t10, t14; s28169 t2, t6, t16, t18 | 6.3 | 9.3 |

The half turns were taken by cost only (version 1, section 4): 13 of PR3's 20, 7 at +x, 4 at +y, 2 at -y.

**What may be looked at after step 1** (question: does the cube follow, does the rest bear it?):

| Shown | Not shown before step 2 is done |
|---|---|
| the cube's direction in A's hand after B has left and before the turn, record against branch, **about the pad normal and across the pads apart** | the twist of the turn |
| both grip widths, smallest pad force, contacts, how far the cube moves in both handoffs | the cube's direction after the turn and after the next handoff: from them the twist could be worked out |
| the checks for receive and release, and what they decided | G, the slope, anything compared with the forecast of the twist |
| hard stops, hours | |

After step 1 there are only two ways: go on unchanged, or stop. No angle, number, turn or limit changes.

## 5. The rule for the angle

As in version 1, section 3: worked out **before the run from the plan alone** (kept part and added part per handoff, push per side, slope 1.18, from D10 and PR2), across A's approach only, at most 1.0 degree. During the run nothing is measured for it. It must never read the cube's pose, contact lists, the oracle, earlier twists or the replayed record.

**The rules.** By the letter it is allowed: no force in the model knows a target (P-16), no value of the running simulation enters, only contact moves the cube. The reviewer sees it the same way and names a precedent (P-146). **The spirit is touched twice:** the numbers come from the true cube pose, and the aim is made for the very quantity that is scored. So the user's own word is needed; the standing approval is not enough.

## 6. Words and rules

G = the part of the 13 half turns' mean square twist that goes away. **Slope** = change of the twist against the **measured** change of the start, both axes, all 13 branches, one line through zero.

| After | Word | Rule |
|---|---|---|
| step 1 | **THE HAND DOES NOT CARRY THE CUBE: end** | the cube turned by less than half of the commanded angle (four branches, weighted by the angle), or against it in two of four |
| step 1 | **REPORT** | otherwise. An axis that follows by less than a quarter is named |
| step 2 | **LESS TWIST IN SEEN TOURS** | all four: G at least 0.25; G above 0 whichever tour is left out; **slope below -0.4 with its whole 95 % range; G without the three largest recorded turns (s28169 t18, t2, s28164 t6) above 0** |
| step 2 | **DOES NOT HELP** | G at or below 0.10 |
| step 2 | **NOT DECIDED** | everything between |
| any time | **STOP** | a hard stop |

**Why the slope.** Version 1 compared sizes only. If the angle did nothing and every twist simply came out 20 % smaller, it would have said "less twist" in 75 to 100 % of cases. The slope asks whether the twist answers the **direction** of the aim.
What it does not show: that the goal is right. A turn that ended anywhere at random would have a slope near -1 as well. That is what G is for.

| Made-up case, per cent | "Less twist", version 1 | "Less twist", now | Not decided, now |
|---|---|---|---|
| as on paper, what I do not know drawn at random | 84 | **66** | 29 |
| half the slope | 58 | 38 | 60 |
| a quarter of the slope | 6 | 0 | 61 |
| no answer to the aim | 0 | 0 | 5 |
| the angle does nothing, twists 20 % smaller | 75 to 100 | **0 to 1** | 99 to 100 |
| the angle does nothing, twists 40 % smaller | 100 | 5 | 95 |

**The price:** a right idea ends "NOT DECIDED" in about 3 of 10 cases. Nearly all of that comes from the condition on the three turns: 28 % fail it even as on paper, 4 % fail the slope.

**Always reported with the result,** record against branch (paper values for the 13, mean square across the approach, degrees squared):

| | Record | Aimed |
|---|---|---|
| crookedness before the turn | 0.37 | 0.39 |
| **twist in the turn** | **0.82** | **0.41** |
| crookedness after the turn | 0.57 | 0.50 |
| crookedness after the next handoff | measured | measured |

So the cube does **not** lie better in the hand. A part of the movement is shifted from the turn into the handoff before it. That is a gain for G4's limit, which counts the twist in the turn, and for nothing else.

**Hard stops** as in version 1, and: **the re-centring gives up** (it does so above 5 mm; then the hand would stay turned). In the 13 at most 3.4 mm are expected; in new tours up to 5.6 mm would be possible (reviewer's figures).
Always with the third word: the sentence at the top, and "Same tours, seen before. New tours have not been tried, and drops are not settled."

## 7. Forecast before any run

| | Mine | Reviewer |
|---|---|---|
| the cube follows the hand | 80 % | 80 % |
| "less twist in seen tours", new rule | **45 %** (version 1: 55 %, old rule) | 55 to 60 % |
| a new round confirms at least 0.25 | 35 % | 45 % |

**Strongest reason against:** the paper gain hangs on three turns, and all data had been seen when the rule was made.
**What is known and what is not** (version 1 said "no known cause"; that was too short): a half turn ends at a fixed place per side. That place, learnt on D10 and PR2, explains 0.63 of the crookedness after PR3's half turns, survives the reviewer's shuffles and predicts P-233's copies (0.65). **Why** the turn ends there is unknown.

## 8. Draft of one question to the user

*No answer exists.*

> We could try to let arm A receive the cube with a small calculated angle, so that the next half turn twists it less. The numbers for the angle come from the simulation's true cube position, not from a robot, and every text would have to say so. If it works, the risk of a failed turn might fall from about 4 to 6 in 10 to about 2 to 3 in 10. But then you would have to allow a new practice round and a changed claim, and it would take weeks. Would you accept that? If yes: may I spend about 3 to 4 hours on the first question, whether the cube follows the hand at all, and ask you again after it?

## 9. Draft of the decision row

*No user has said this. Open places are filled only with the user's own words and date.*

> | P-NNN | **G4: aiming instead of pressing, step 1 only (UNSCORED; development; apart from P-234, which covers pressing only).** User, <date>: "<words>", to the question "<question>". Page: `experiments/D62_g4_repairs/DESIGN_AIM_V2.md` at `<commit>`, reviewed in `<review>`. (1) Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs, not measured by a robot. It makes the twist during a half turn smaller; it does not make the cube lie straighter. (2) Now only the trial and step 1: five branches in three replayed tours of round 3, at most <5> machine-hours; their records and judgements do not change. (3) Then the work stops and is reported: does the cube follow the hand, and do the handoffs bear it? The twist is not looked at. (4) Step 2 (nine branches, at most <10> more hours) needs <the user's own word>. (5) Angle, numbers, turns, limits, words and hard stops as on the page; nothing is changed after a value is known. New files on a branch, no frozen path. (6) <It may run beside the user's other project: exception to P-201 (3) for this work only.> (7) The user has been told what a success would require: a new practice round against P-209, an amended P-211, a changed claim, weeks. This row grants none of it. **Not covered:** pressing, aiming in any round or scored run, merge 2, the freeze, D45 | <status> |

## 10. Programs, and what is not checked

Programs: as in version 1, section 9. Added to the missing ones: the slope with its range, the reader that shows after step 1 only what section 4 allows, the reach and gap check with turned targets.
Not checked: nothing was simulated; reach and gaps with the aim; quarter turns (0.04 on paper, not aimed); two-layer grips; one aim after another in a whole tour. The scored risk assumes that the aim changes only half turns and that the tails keep their shape.

## 11. Answers to the review

| | Answer |
|---|---|
| A, the word | Agreed, both conditions. My own numbers: 66 % and 38 % where the review has 78 % and 41 %, because I draw more uncertainty. **One remark:** the slope catches the false case almost alone; the condition on the three turns costs a right idea about 2 of 10 successes. I keep it, because without it three turns could carry the word |
| B, what is reported | Agreed. My table gives the same values |
| C, the user first | Agreed, sections 3 and 8 |
| Step 1 apart | Agreed. Not even the crookedness after the turn is shown then, because it gives the twist away |
| Re-centring | Agreed, hard stop |
| "No known cause" | Agreed, corrected in section 7 |
| Gaps with the aim | Agreed, before the trial |
| 45 % for a new round | I stay at 35 %: PR3 alone gives 0.28 (-0.16 to 0.55) without its three largest turns, and one aim after another has not been thought through |
