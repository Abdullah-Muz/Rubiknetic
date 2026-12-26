# Aiming: does it pay to go on? (for the user, version 2)

**2026-12-26. DEVELOPMENT, UNSCORED, on paper. PROPOSAL; nothing is approved, no answer is recorded here.** Replaces `AIM_STEP2_EXPLAINED_AND_NEXT.md` after the review `82866a05`. The second look (`d68c97f8`) says: ready for your decision; its corrections are made here. Step 2 ended **NOT DECIDED** (P-256); you said that aiming goes on (P-257).

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

## 1. The first question

> **If a test on ten new tours shows that aiming helps: would you then allow a new practice round, although you said there would be no fourth one (P-209), and a changed claim for G4 (P-211)?** The claim would have to say, wherever G4 is named, that the robot aims with numbers taken from the simulation, and that its program was changed after round 3.

**If no, I advise against the test.** Its answer could not be used for G4. **If yes,** read on. A yes would not yet allow the round; it would be asked again, with the result on the table.

## 2. The whole way to the end of G4

Two known dangers can fail one of the 20 clean scored tours: **a turn that twists the cube too far** (today about one in two; 15 to 80 % fits) and **a false drop alarm** (about 23 %; 0 to 53 %).

| Way | Extra machine-hours before the scored run | What you would have to change | Chance that neither danger strikes |
|---|---|---|---|
| **1. Today's robot** | 0 | none | **about 0.4** |
| 2. Today's robot, one false alarm allowed | 0 | the rule that every stop fails a tour; weaker claim: "at least 19 of 20" | about 0.5 |
| 3. Only the drop check repaired | about 33 to 45: drop test D45, practice round | "no fourth practice round"; "the robot's program stays as in round 3"; the rule of the drop check | about 0.45 |
| **4. Aiming** | about 60: this test 32, practice round with plans 27 to 31 | "no fourth practice round"; "the program stays as in round 3"; the claim | **about 0.55** |
| **5. Aiming and the drop check, both tried in one practice round** | about 65 to 77 | as 4, and the rule of the drop check | **about 0.65** |
| 6. Aiming, one false alarm allowed | about 60 | as 4, and the rule that every stop fails a tour | about 0.7 |

- **Row 1 is not free.** If the scored run fails, 55 to 57 hours of tours are lost, G4 is reported as not passed, and another try needs a new revision of the plan, a review, a new freeze and new tours. The same holds for every row, only less often.
- The scored run comes on top and is the same in every row: about 80 to 100 machine-hours with its plans and the fault tours.
- **All chances are rough reckonings (INFERENCE), not measurements.** They take the two dangers as independent, my forecast of 55 % for this test, a repaired drop check with 5 % left (**ASSUMPTION**), and that you go back to today's robot when a step fails.
- **Aiming pays most if today's twist risk is high** (at 80 %: from about 0.15 to 0.35) **and hardly if it is low** (at 15 %: from about 0.65 to 0.70). Nobody knows which it is.
- **They are not the chance to pass G4.** That is lower: other failures and the ten fault tours are not in them.
- Rows 2, 3, 5 and 6 need the decision about the drop check, which you have not made (`docs/G4_DROP_CHECK_DECISION.md`).

**What I read from this:** aiming alone buys about 15 points for about 60 hours. Allowing one false alarm buys about 10 points for none, but weakens the claim. Both dangers have to be dealt with to get clearly above one half.

## 3. What happened in step 2, in short

- With the angle a half turn twists by about 0.6 degrees on average, whether it twisted a lot or a little before. Large twists fell (1.75 to 0.76), five small ones rose (0.35 to 0.87).
- **Most likely reason:** the fixed numbers miss the right angle by about 0.5 degrees per turn. That is good enough for a large twist and useless for a small one. It describes the data well; it is not a tested cause.
- Part of the miss: the cube follows the hand unevenly, by 0.77 of the angle across the pads and 1.23 about their normal.
- The 13 turns cannot tell whether the gain holds in new tours.

## 4. The test I would run

**The same numbers, unchanged, on ten new tours. The robot aims at every half turn, for the whole tour.** At each such turn a copy flies the same turn without the angle. New since version 1: before, the robot flew without the angle and the copy with it.

| | |
|---|---|
| Machine-hours | **about 32**; at step 1's speed 29, on a slow machine 46. Limit **48**; if it is clear after three tours that ten do not fit, it stops there |
| Longest piece that is lost if it is cut off | one tour, about 3 hours (slow 4.7) |
| My forecast | less twist 55 %, not decided 25 %, does not help 13 %, stopped by a hard fault 7 % |

| Result | What it means | What you decide then |
|---|---|---|
| less twist in new tours | the rule holds beyond the tours it was made on, and you have seen ten whole tours with aiming | practice round and claim: yes or no |
| does not help | aiming in this form is finished | today's robot, or the drop check |
| not decided | a gain, if any, is small, there were too few large twists, or the hours ran out | I would advise stopping |
| stop | something broke while aiming was on, for example a dropped cube. Only if the copy without the angle came through the same place is the angle the cause; elsewhere no copy flies and the cause may stay open | aiming is not used unless the cause is found |

**Directly under the result the report says: "x of 10 whole tours would have passed G4's own rules."** "Less twist" can stand beside tours that G4 would fail, for example by a false drop alarm or a twisted quarter turn.

**What ten clean whole tours would say about G4:** that aiming, handoffs and the drop check work together, and that nothing breaks often. **What they would not say:** that G4 passes. Ten clean out of ten still fits a failure in every fourth tour. The tours are picked to hold at least two half turns, so no rate for ordinary tours follows.

**Could the same ten tours count as the practice round?** That would save about 30 hours. I do not suggest it: you would have to change P-209 and P-211 before knowing whether aiming helps, the final program and all of G4's checks would have to be ready first, and the tours could no longer be picked for half turns.

## 5. If your first answer is yes

1. May the test run, about 32 hours, at most 48, over several days?
2. Beside your other projects, or not? Low memory stopped step 2 twice.
3. Do you agree that it is not a practice round?
4. Later, not now: what happens with the drop check.

Before any start: programs, then a second reader (section 9 of `DRAFT_AIM_V3_NEW_TOURS_V2.md`).
