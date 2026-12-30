# G6 (complete solves) after G4's practice round 4

2026-12-30. UNSCORED; offline: stored plans and records only, nothing was simulated or compiled. Written on `main` `af23834f`; the G6 tools are read at `679dfc3c` (branch `g6-offline-tools`) and not touched. Labels: `FACT`, `INFERENCE`, `PROPOSAL`. **Not reviewed.**
Programs, results and 22 tests lie beside this page. "Half turn" = a face by 180 degrees. "Twist" = how far the cube turns in arm A's hand during a turn; G4's limit is 2.0 degrees.

## In short

1. **Run B and the two long plans stay as they are, and are still worth running** (`FACT`). They only plan; no arm moves. None of the planner, compiler or robot files they use has changed on `main`. What they do not show is the path with the new aiming.
2. **G6's own programs do not know today's robot. As they are, G6's verdict would fail every solve** (`FACT`, tried on a tour that passed). To repair without any run: about 5 to 9 hours of my work, and a review.
3. **The angle table covers every half turn of both long plans** (`FACT`: 8 of 8 and 11 of 11).
4. **New, and the main worry: the twist is larger late in a tour.** After at most five handoff pairs, 0 of 39 half turns twisted more than 1.5 degrees. After six or more, 5 of 35 did, and one was above the limit. **In a long solve nearly all half turns are late, and nobody has flown more than 10 pairs; a long solve has about 30.**
5. **A long solve passes with roughly 1 in 3 to 1 in 2** by today's records (`INFERENCE`; it could also be far worse or better, section 3). My older estimates were too good, because they used one failure rate for everything.
6. **A cube lost while it is carried stops the robot today.** Two gaps are left. One is closed here offline, not connected. The other needs a controller file, so it is only described.

## 1. What still assumes the old robot

### Run B and the long plans

| Question | Answer |
|---|---|
| Do they fly the old or the new robot? | **Neither.** They compute joint paths; no arm moves, no simulation step |
| Would the new `main` give another plan? | No (`FACT`, compared by git, `679dfc3c` against `af23834f`): of the pinned program files only G6's own three differ, because they are not on `main`. The robot's shapes are not in git; the program compares their checksums at the start |
| Is run A still valid? | Yes, for the same reason. The freeze patches of G4 touch none of these files either |
| Is it still what we want to learn? | **Long plans: yes,** nothing has answered whether a plan of 20 turns can be made. **Run B: yes, but it matters less:** it only shows that more kinds of plans come out the same in the closed-off process |
| **What is out of date?** | **The gap check of the long plans.** It measures the planned path. Since P-289 arm A turns its hand by up to 1 degree before every half turn, and cube and arm B then lie up to 3 mm beside the place the old check assumes (P-298). `gap_check.py` on G6's branch knows nothing of that |
| What would have to change first? | **Nothing, if the gap result is called "path without the angle".** Afterwards G4's own gap programs (P-299, checksum `ebe5449a...`), which know the angle, measure the kept plans. They want a list of G4 plans; to make them take these two: 1 to 2 hours |

`PROPOSAL`: run them unchanged from `679dfc3c`. A change would need a new reading for no gain.

### G6's programs (branch `g6-offline-tools`, files under `experiments/D49_g6_offline` unless named)

| Place | What it assumes | What is needed | My hours |
|---|---|---|---|
| **`g6_verdict.py:366`** | the judge is asked without the plan's angles | hand over `aim_check.expected(plan)`; for a camera solve from the plan made during the run. **Until then: "NOT_CHECKABLE: the angles were not compared", every solve fails** | 1 |
| **Up to 28 test and helper files** that replay round D10 as a "good solve" | a record without aiming and without the finger rule is fine | today's judge accepts that only for the rounds D10, PR2 and PR3 by name. The made-up good solve must come from round 4 | 2 to 3 |
| `g6_rescore.py` | knows none of the new fields | a second, separate check of the angles, or an open word that only the first judge looks at them | 0.5 to 1 |
| `src/rubiknetic/g6/seq_tour_adapter.py:53` | three online rules must stand in the record | add `A7d_fingers` and `aim`, so that an old robot is noticed at once | 0.5 |
| `g6_adapter_contract.py:50-64`, `experiments/D53_g6_s1_tools/s1_contract_check.py` | list of fields | add `aim`, `turn_places` | 0.5 |
| `g6_reasons.py`, 19 references into G4's files | line numbers | all 19 have moved | 0.5 |
| `src/rubiknetic/g6/g4_freeze.py:50` | the words of G4's sign-off: "(c1 one-layer receives only, narrowed after PR2)" | the words of P-282, once they are final. Otherwise a real sign-off is refused | 0.5, **after** the sign-off text |
| `gap_check.py` | planned path only | G4's gap programs instead, see above | 1 to 2 |
| **Pausing tour** (`g5-pausing-tour`, `experiments/D63_pausing_tour/pausing_source.py:26`) | round 3's `seq_tour.py` by checksum | it refuses today's file, which is right. Its eight edits still fit (`FACT`). **One is missing: the angles are worked out once, at the start. After a pause the plan is another one, so they must be worked out again.** Without that the new half turns are not aimed | 2 to 3, a review, and its proof tour again (2.3 machine hours, needs a yes) |

### The pages

| Page | Out of date |
|---|---|
| draft v3.1 (`PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md`), section 2 | round 3 as "the third and last" round, "no fourth round". Now: round 4 is the round of record (P-277, P-289), then freeze, planned-fault tours, scored run |
| the same, section 7 | the chances: see section 3 here |
| the same, section 3.5 and every claim | the scope words are those of P-211. **The sentence on aiming belongs into every claim of G6 too:** the angles come from the simulation's true cube pose in earlier runs and are not measured by a robot. That stands beside "planned only from the cameras" and must not be hidden by it |
| `G6_PATH_TO_FIRST_SOLVE_2026-12-26.md`, step 7; `STATUS.md:16-23` | "round 3, then the scored run" |
| `G6_QUESTIONS_DRAFT_2026-12-26.md` | "after the aiming runs"; new wording in section 5 |
| on `main`: `experiments/PHASE_6_G6_PLAN_DRAFT.md:66-71`, `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md` | estimates from D10, a robot that no longer exists |

## 2. The angles in a solve of 20 turns

**Is every receive before a half turn covered? Yes, in the plans we have** (`FACT`, `coverage.py`, with the robot's own rule):

| Plans | Half turns | Aimed | Steps the table does not know |
|---|---|---|---|
| round 4, ten plans | 27 | 27 | none |
| rounds 2 to 4, 32 plans | 74 | 73 | none |
| all 207 compiled plans | 392 | 383 | none |
| **long plan 880021 (19 turns)** | 8 | **8** | none |
| **long plan 880020 (20 turns)** | 11 | **11** | none |

The long plans are not compiled. Their steps were rebuilt from the planner's; on all 207 compiled plans the same rebuilding names exactly the right receives (the size of the angle comes out right in 167).

**Where the rule is silent:**
- **A half turn right after a carry, or as the first step, is not aimed.** 9 of 392, always `U2` in the list above. The record says so ("no receive of arm A directly before it").
- **A handoff pair or a carry that is not in the table counts as zero, without a word** (tested). The table knows four pairs and two kinds of carry. No other one occurs in the one-layer plans, but another grip or another list of allowed edges would bring some.
- **A turn on a side without a number ends the program with an error,** before anything moves. The three sides in use have numbers.
- **Quarter turns are never aimed,** and neither is the crookedness about arm A's approach axis.

**Does the forecast get worse with the number of handoffs?** (`forecast.py`; 180 turns of round 3, aiming step 3 and round 4, one layer; the table learnt from none of them)

| Handoff pairs before the turn | Turns | Forecast misses the cube's place by (mean square, deg²) | By its own numbers it should miss by |
|---|---|---|---|
| 0 to 1 | 22 | 0.06 | 0.04 |
| 2 to 3 | 38 | 0.20 | 0.14 |
| 4 to 5 | 41 | 0.27 | 0.18 |
| 6 to 7 | 42 | 0.24 | 0.18 |
| 8 to 12 | 37 | **0.32** | 0.16 |

- **Yes, within six turns** (`FACT`): 0.024 deg² more for each pair (95 % range 0.010 to 0.040, whole tours drawn by lot).
- **By its own numbers it should then level off** (`INFERENCE`): each handoff keeps only a part of the old error, and each turn takes most of it away. For the long plans that gives 0.2 to 0.5 deg² at every half turn, no rise from the third turn to the twentieth.
- **But the records are about twice as bad as those numbers, and the last group still rises.** Nobody knows where it ends: **no tour has had more than 10 pairs; the long plans have 29 and 31.**

**The twist itself is larger late in a tour.** I asked this only after seeing it in the table, so it is weaker than a planned test.

| Half turns | At most 5 pairs before | 6 or more pairs before |
|---|---|---|
| all three rounds | 39; mean square 0.58; above 1.5 degrees: **0** | 35; mean square 0.91; above 1.5: **5**; above 2.0: 1 |
| with the angle | 27; 0.59; 0 | 27; 0.87; 4; 1 |
| round 3, without | 12; 0.58; 0 | 8; 1.05; 1; 0 |
| the copies of step 3 without the angle | 12; 0.65; 0 | 15; 1.59; 3; 1 |

- If each tour's twists are dealt out again among its own half turns, a trend this strong comes by chance in 2 % of the draws (with the angle only: 6 %).
- **Aiming does not remove it.** The cause is open. The cube lies more crooked about the approach axis late in a tour (0.37 against 0.21 deg²), and aiming cannot reach that axis.
- Quarter turns grow as well (0.31 to 0.51), but stay smaller: the largest is 1.49 degrees.

**`PROPOSAL`, G6's own and no change of the robot:** among several solutions of the same cube, take the one with fewer late half turns. G6 may choose its solution freely. How much that gives can be worked out offline (4 to 6 hours of my work).

## 3. The chance of a whole solve

`FACT`: one-layer tours flown to G4's own rules since round 2 (`chance.py`). One failure in 35 tours: 887114 of aiming step 3, a late half turn.

| Kind | Round 4 alone | Aimed tours (step 3 and round 4, 20) | All 35 tours |
|---|---|---|---|
| handoffs | 0 of 166, at most 1.8 % | 0 of 338, at most 0.9 % | 0 of 582, at most 0.5 % |
| carries | 0 of 47, at most 6.2 % | 0 of 91, at most 3.2 % | 0 of 168, at most 1.8 % |
| quarter turns | 0 of 33, at most 8.7 % | 0 of 66, at most 4.4 % | 0 of 127, at most 2.3 % |
| early half turns | 0 of 15, at most 18 % | 0 of 27, at most 11 % | 0 of 46, at most 6.3 % |
| **late half turns** | 0 of 12, at most 22 % | **1 of 27, at most 16 %** | **1 of 37, at most 12 %** |
| any turn | 0 of 60, at most 4.9 % | 1 of 120, at most 3.9 % | 1 of 210, at most 2.2 % |

"At most": one-sided, 95 %, exact. The ten aimed tours of step 3 were picked for half turns and flew the older drop check; the 35 tours are of three versions of the robot.

**What follows for a solve** (`INFERENCE`; basis: the 20 aimed tours; operations of one kind fail alike and independently)

| | Short solve (10 turns, 48 operations) | Long, 19 turns (95) | Long, 20 turns (104) |
|---|---|---|---|
| late half turns in it | 2 | 7 | 9 |
| **passes with at least** (one rate for all, one-sided 95 %) | 66 % | 44 % | 41 % |
| **mean, each kind with its own rate** (two usual priors) | 64 to 77 % | **38 to 54 %** | **32 to 48 %** |
| the late half turns alone, at the seen rate | 93 % | 77 % | 71 % |
| the same, at both ends of the 95 % range | 66 to 100 % | **23 to 99 %** | **15 to 99 %** |

**How to read it:**
- The third line is the one I would use: **a long solve about 1 in 3 to 1 in 2, a short one about 2 in 3 to 3 in 4.**
- **The last line is what we really know,** and only if a turn after 25 pairs is no worse than one after 8. That is an `ASSUMPTION` nobody has tested. If the twist goes on growing, all numbers are too good.
- Counting is coarse: a curve through the late twists gives 0.3 to 1 % above 2 degrees instead of 1 in 27, and then 91 to 98 % for the half turns of a long solve. The largest values (1.60, 1.71, 1.78, 2.12) lie further out than such a curve expects, so I do not rely on it.
- **After G4's scored run,** with 20 more clean tours and no failure: about 68 to 73 % for a long solve (mean, one prior), at least 45 to 54 % from the late half turns.
- Not in here: reading the cube, making the plan, crashes, the planned faults.

**Corrections to what I wrote before**

| Where | Said | Now |
|---|---|---|
| draft v3.1, section 7, "after a PR3 pass" | long solve passes with at least 34.9 %, "when G6 may start" at least 70.4 % | **The method was too good:** one rate for all operations hides that the danger sits in the half turns, and a long solve has more of them, later. The first number may stand for its moment; **the second must not be quoted** |
| `RELIABILITY_UPDATE_*`, `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md` | 2 to 4 % per operation, 3 to 22 % for a full solve | an older robot, partly with two-layer grips. History only |
| the same pages: "80 % needs 0.23 % per operation" | – | right as arithmetic, but no single rate can say it: 80 % over nine late half turns alone needs at most 2.4 % for each |
| **guesses, not measured** | – | anything beyond 10 handoff pairs; independence; that a camera solve flies like a planned one |

## 4. A failed carry

**What the robot does today** (`FACT`, `experiments/D28_g4_planner/seq_tour.py`)
- It checks arm A's joints before a carry and refuses a jump, before anything moves (line 1052).
- **While arm A carries,** it watches the width of A's fingers, arm B's wrist force and arm B's position, 200 times a second. If one is off, arm A stops where it is and the tour ends: "carry loss suspected" (lines 187 and 1082).
- `FACT`: replayed on the one cube ever lost in a carry (D10, s28149) this rule fires **0.13 seconds before** the loss. The robot of that round did not have it and stopped 24 seconds later. On all 148 carries of rounds 2 to 4 it never fires. Whether stopping would have saved the cube is not shown.

**So the safe stop is there. Two gaps are left:**

| Gap | Closed how |
|---|---|
| **(a) After such a tour G6 simply begins the next solve,** also if the cube was lost without the robot noticing | **outside the robot: built here,** `carry_stop.py`, tested, **not connected** |
| **(b) The watch is on only during the carrying movement.** Before it (arm B moves up), after it (arm B comes down) and until arm B grips, nobody looks, although only arm A holds the cube | **needs `seq_tour.py`: only described.** A change would void G4's round of record |

**(a), the design** (`PROPOSAL`)
- After each solve every carry gets one word: clean; stopped before the cube was lost; refused before any movement; **stopped after the loss; lost, not noticed; touched something, not noticed; cannot be judged.**
- After one of the last four **the run ends and a person looks.** Nothing is repeated, the solve keeps its failure, and no failed solve becomes a passed one. What is missing in a record never counts as clean.
- It uses the simulation's true contacts, as every audit does. The robot never sees them.
- `FACT`, tried on the 36 stored tours: it lets every tour of rounds 2 to 4 go on, and stops after exactly two of round D10: the lost cube, and a carry that touched the stand unnoticed.
- Place for it: `g6_exec.py:497`, right after a record is written. 1 to 2 hours of my work. **It ends a run in a new way, so it belongs into the plan's stop rules (draft v3.1, section 5.3), and that is the user's word.** Until then the solves not flown would count as failures.

**(b), only described, for G4 after its scored run:** keep the check of A's finger width on from the end of A's receive until B's fingers close. `FACT`: on the stored signals of rounds 2 to 4 that is 610 phases; the width stays between 55.59 and 55.91 mm, the band is 55.01 to 56.51, and it would never have raised a false alarm. In D10 it would have seen the empty hand.

## 5. The next three steps

All are questions to the user; **none was asked, none is approved.** The hours for runs are for this laptop beside other work.

**Step 1. The two long plans.** 2 to 4.5 machine hours, 20 by the limits; my part under an hour. Not beside a run of G4.
> May I try whether our program can plan the arm movements for a whole cube at all? So far it has only planned cubes with six turns; a mixed cube needs up to 20. I'd use two made-up cubes. Nothing moves and nothing counts. It takes about 2 to 4.5 hours in its own window, at most 20 by its limits, plus the time lost if a step has to begin again. It needs 5 GB of free memory to begin. You can close the window at any time; the step that is running then starts over, and it has three tries. If a cube can't be planned, I come back with a proposal.

**Step 2. Teach G6's programs today's robot.** 5 to 9 hours of my work, 2 to 3 more for the pausing tour, then a review. No machine time. Best after step 1, because step 1 must run from the programs as they were read.
> May I bring the programs for complete solves up to date with the robot of the fourth practice round? They still expect the older robot and would count every solve as failed. I'd work on their own branch, start nothing, and leave the main branch and everything of G4 alone.

**Step 3. One long flight, for the twist.** One tour of 19 turns with today's robot, not counted: about 7 machine hours, up to 13 on a busy laptop. It needs the plan from step 1, a development seed that is free, and a rule written beforehand for what we read from it. No G6 program is needed: G4's own tour program can fly any plan.
> May I fly one made-up cube with 19 turns, as a trial that doesn't count? So far no tour was longer than six turns, and in those the cube twists more in the hand towards the end. One long flight would show whether that goes on. It may well fail; I'd guess about half the time. It takes 7 to 13 hours in its own window and doesn't change the robot.

**When step 3?** `PROPOSAL`: before G4's scored run, if the laptop is free for a night while G4 waits for answers anyway; it must not hold G4 up. Reason: if the twist keeps growing, whole cubes need another robot than the one G4 freezes, and it is better to know that before 60 hours of scored tours than after. It would not change G4's own question, which is six turns. **What one flight cannot show:** a rate. It shows how the cube's place and twist go over about 29 handoff pairs.

**Run B** can follow at any time (29 to 42 minutes). It is not among the three because its answer changes no plan.

## 6. Limits of this page

- Counts are small, above all for late half turns, and the split at six pairs was chosen after seeing the data.
- The long plans are planned, not compiled. A compiled plan has the same operations, but may turn the hand the other way round, which changes angles, not the count.
- The error numbers of the forecast come from `D66` (`g4-deep-rca`), the tours of step 3 from `g4-repair-design`; copies were read from git, checksums stand in `results/forecast.json`.
- Not looked at: heat of the machine, memory over a solve of 2,000 simulated seconds, the camera part.
- **For a reader, first:** `forecast.py` (`expected`, `rows`: is the place compared with the right forecast?), then the split into kinds in `chance.py`, then `carries` in `carry_stop.py`.
