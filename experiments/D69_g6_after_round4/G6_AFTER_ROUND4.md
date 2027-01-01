# G6 (complete solves) after G4's practice round 4

2026-12-30. UNSCORED; offline: stored plans and records only, nothing was simulated or compiled. Written on `main` `af23834f`; the rules of P-300 are read on `main` `a2016a36`; the G6 tools are read at `679dfc3c` (branch `g6-offline-tools`) and not touched. Labels: `FACT`, `INFERENCE`, `PROPOSAL`. **Third version:** a reader (a model) recomputed the first one (`1ed16d77`) and read the second (`9b2f5b23`, [REVIEW_2_2026-12-30.md](REVIEW_2_2026-12-30.md): "must change first"). The points were checked and are worked in; what changed stands in section 8. The third was read, too ([REVIEW_3_2026-12-30.md](REVIEW_3_2026-12-30.md): "may be merged as a study"); its small repairs of wording are worked in.
Programs, results and 46 tests lie beside this page. "Half turn" = a face by 180 degrees. "Twist" = how far the cube turns in arm A's hand during a turn; G4's limit is 2.0 degrees.

## In short

1. **Run B and the two long plans stay as they are, and are still worth running** (`FACT`). They only plan; no arm moves. None of the planner, compiler or robot files they use has changed on `main`. What they do not show is the path with the new aiming.
2. **G6's own programs do not know today's robot.** On its own branch G6 still uses the older judge, and that one **does not notice the aiming at all** (`FACT`: no complaint about any of round 4's ten tours). Joined with today's `main` it is the other way round: the verdict **fails every solve,** because it does not hand over the angles (`FACT`, ten of ten good tours). The first is worse, because nobody would see it. To repair without any run: about 5 to 9 hours of my work, and a review.
3. **The angle table covers every half turn of both long plans** (`FACT`: 8 of 8 and 11 of 11).
4. **A worry, not a finding:** in our six-turn tours, half turns after six or more handoff pairs twisted the cube somewhat more than earlier ones (mean square 0.91 against 0.58; five of 35 above 1.5 degrees against none of 39, one above the limit); we saw this only afterwards, it could still be chance, nearly all of it comes from half turns on one side with no carry before them, and nobody has flown a longer tour. **What is solid:** the cube lies more crooked in arm A's hand with every handoff pair, and a handoff does not straighten it. **How that goes on after 11 pairs, nobody knows:** in the tours with aiming it grows slowly after the fourth pair, and both a levelling off and a slow further growth fit.
5. **The chance of a long solve:** our best guess lies between 1 in 3 and 3 in 4, depending on how one counts; with so few turns flown, anything from about 1 in 10 to 19 in 20 still fits, and only if late turns get no worse (`INFERENCE`, section 3).
6. **Today's robot has a known tour that it fails: 887114.** One half turn twists by 2.12 degrees with the aiming, and the limit is 2.0. Round 4 passed 10 of 10, but that is not its whole record.
7. **A cube lost while it is carried stops the robot today.** Two gaps are left. One is closed here offline, not connected. The other needs a controller file, so it is only described.
8. **G4 has new rules since today (P-300), and G6's draft differs from them in eight places,** partly in the other direction. They are questions to the user (section 6).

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
| **`g6_verdict.py:366`** | the judge is asked without the plan's angles. The judge on G6's own branch (`679dfc3c`) knows neither aiming nor the finger rule and says nothing about them | join with `main`, and hand over `aim_check.expected(plan)`; for a camera solve from the plan made during the run. Joined but without that: "NOT_CHECKABLE: the angles were not compared", every solve fails | 1 |
| **Up to 28 test and helper files** that replay round D10 as a "good solve" | a record without aiming and without the finger rule is fine | today's judge accepts that only for the rounds D10, PR2 and PR3 by name. The made-up good solve must come from round 4 | 2 to 3 |
| `g6_rescore.py` | knows none of the new fields | a second, separate check of the angles. (The first versions left open whether one judge is enough. For G4 it is not, P-300; for G6 see section 6) | 0.5 to 1 |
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

| Plans | Half turns | Aimed | Steps the table does not know, since the last handoff pair |
|---|---|---|---|
| round 4, ten plans | 27 | 27 | none |
| rounds 2 to 4, 32 plans | 74 | 73 | none |
| all 207 compiled plans | 392 | 383 | none |
| **long plan 880021 (19 turns)** | 8 | **8** | none |
| **long plan 880020 (20 turns)** | 11 | **11** | none |

The long plans are not compiled. Their steps were rebuilt from the planner's; on all 207 compiled plans the same rebuilding names exactly the right receives (the size of the angle comes out right in 167).

**Where the rule is silent:**
- **A half turn right after a carry, or as the first step, is not aimed.** 9 of 392, always `U2` in the list above. The record says so ("no receive of arm A directly before it").
- **A handoff pair or a carry that is not in the table counts as zero, without a word** (tested). The table knows four pairs and two kinds of carry. **Corrected 2026-12-31: this page said that no other one occurs in the one-layer plans. That was wrong for carries.** The count above forgets a carry at the next handoff pair, but the rule keeps part of it. In 8 of round 4's 10 plans a carry is not in the table, and in 7 of them an angle depends on it (tried with 0.1 degrees instead of zero); of all 207 plans known then 195 and 167 (`FACT`, `unknown_steps.py`); in 27 of the 30 scored plans of G4 there is such a carry, too, and no pair is missing. The robot and both scorers use the same zero, so no result changes. **These carries do add something, but little of it reaches the angles:** at most 0.16 degrees in round 4's plans ([UNKNOWN_CARRIES_2026-12-31.md](UNKNOWN_CARRIES_2026-12-31.md)), 0.14 in the scored plans ([SCORED_CARRIES_2026-12-31.md](SCORED_CARRIES_2026-12-31.md)). The two long plans were not counted.
- **A turn on a side without a number ends the program with an error,** before anything moves. The three sides in use have numbers.
- **Quarter turns are never aimed,** and neither is the crookedness about arm A's approach axis.

**Does the forecast get worse with the number of handoffs?** (`forecast.py`; 180 turns of round 3, aiming step 3 and round 4, one layer; the table learnt from none of them)

| Handoff pairs before the turn | Turns | Forecast misses the cube's place by (mean square, deg²) | By its own numbers it should miss by |
|---|---|---|---|
| 0 to 1 | 22 | 0.06 | 0.06 |
| 2 to 3 | 38 | 0.20 | 0.17 |
| 4 to 5 | 41 | 0.27 | 0.21 |
| 6 to 7 | 42 | 0.24 | 0.22 |
| 8 to 12 | 37 | **0.32** | 0.20 |

- **Yes, within six turns** (`FACT`): 0.024 deg² more for each pair (95 % range 0.010 to 0.040, whole tours drawn by lot).
- **By its own numbers it should then level off** (`INFERENCE`): 0.2 to 0.5 deg² at every half turn of the long plans, no rise from the third turn to the twentieth.
- The records are 1.3 times as bad as those numbers (half turns 1.5 times). In the first version I wrote "about twice": I had spread the error of a handoff over three axes, but it was measured across two.

**The cube itself lies more crooked with every handoff** (`FACT`, `crooked.py`; rounds 3 and 4, 20 tours; mean square of the crookedness in arm A's hand, right after the receive)

| Handoff pair | 1st | 2 to 3 | 4 to 5 | 6 to 7 | 8 to 10 |
|---|---|---|---|---|---|
| records, deg² | 0.31 | 0.45 | 0.68 | 0.80 | **1.20** |
| the bookkeeping, same tours | 0.39 | 0.74 | 0.98 | 0.87 | 0.97 |

- **A handoff does not straighten the cube:** it keeps 61, 101 and 89 % of the crookedness in the room's three directions. In the worst direction nothing is lost (99 %, range 94 to 105). What takes crookedness away are the turns.

**Does it level off? The records of the robot that flies today do not say** (corrected after the second reading). A bookkeeping, step by step, carries the crookedness on: a handoff keeps most of it, a turn takes some away. Over the long plans it levels off at about 1.0 to 1.2 deg². But can it make the records it was fitted on? It made up the same tours 3,000 times:

| Tours | Records after pair 1; 2 to 3; 4 to 5; 6 to 7; 8 and more (deg²) | Made-up sets as steep as the records | Straight line at the end of a long solve |
|---|---|---|---|
| **round 3, without aiming** (ten) | 0.31; 0.35; 0.57; 0.87; **1.59** | **0.3 %** | 3.9 |
| round 4, with aiming (ten) | 0.31; 0.54; 0.80; 0.73; **0.84** | 28 % | 1.9 |
| **the 20 aimed tours** (round 4 and step 3) | 0.32; 0.53; 0.78; 0.75; **0.99** | **11 %** | **2.2** |
| rounds 3 and 4 together (what this page showed before) | 0.31; 0.45; 0.68; 0.80; 1.20 | 0.6 % | 2.9 |

The line of the 20 aimed tours is the second reader's; he worked it out twice, the author did not. The other three I worked out again (he has 0.4, 30 and 0.6 %).
- **The older tours contradict the bookkeeping.** So its range of 0.85 to 1.40 was too narrow: it held the chance of the draw, not the error of the method.
- **With aiming the records fit a levelling off, and they also fit a slow further growth.** That aiming makes the difference is not shown: ten tours each in rounds 3 and 4, and it was seen only afterwards.
- **"Roughly levels off", as this page said, is withdrawn.** The steep part came from a robot that no longer flies, and the levelling part from a method that did not fit it.

**And the twist? Weaker than I first wrote.** Everything here was asked after seeing the data.

| Half turns | At most 5 pairs before | 6 or more |
|---|---|---|
| round 3, step 3, round 4 | 39; mean square 0.58; above 1.5 degrees: 0 | 35; 0.91; 5, one of them above 2.0 |
| **D10 and round 2, left out of the first version without a word** | 14; 1.12; 1 | 3; 1.32; 1 |
| all five | 53; 0.72; **1** | 38; 0.94; **6** |
| **only side +y, no carry since the last turn** (three rounds) | 6; 0.62; 0 | **11; 1.62; 4** |
| **all others** (three rounds) | 33; 0.58; 0 | 24; **0.58**; 1 |

- **By chance?** If each tour's twists are dealt out again among its own half turns, a trend like this comes up in 2 % of the deals; without tour 887114 in 6 %. I had chosen the split at six pairs after looking. **If every possible split may be tried in every deal, it is 11 %.**
- **Nearly all of the excess sits in one kind:** half turns on side +y with no carry since the turn before. All others are the same early and late. **Only 3 of the 16 late half turns of the long plans are of this kind.**
- **Is there a mechanical cause?** (post hoc, from few turns) Partly, perhaps. After a carry the cube is just as crooked, but mostly about arm A's approach axis, and that part does not turn into twist. Without a carry more of it lies across the approach (0.57 against 0.27 deg²). By the bookkeeping this explains about half of the twist of these turns (0.83 of 1.57 in rounds 3 and 4). The other half has no cause that I can see in the records.
- Quarter turns: 0.31 early, 0.51 late; the largest 1.49.

**`PROPOSAL`, G6's own and no change of the robot:** among several solutions of the same cube, prefer one with fewer half turns, and above all fewer on side +y without a carry before. Whether that helps rests on the weak evidence above. How often there is a choice can be worked out offline (4 to 6 hours of my work).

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

**The one failure has a name: tour 887114** (P-271, aiming step 3).
- Its half turn t16 (F2) twisted the cube by **2.12 degrees with the angle,** and by 2.83 without; the limit is 2.0. Aiming helped and was not enough.
- **Today's robot fails it, too** (P-285): the program of round 4 flew the same tour again, and no difference was found. (For that proof its first release was told once "no load"; nothing else was changed.)
- So "round 4 alone", 0 of 60 turns, is not the whole record of today's robot. **The basis to use is the 20 aimed tours: 1 of 120 turns.**
- The cause is known in part (`D66`, section 4): at the quarter turn before it (B' on side -y) the forecast missed the cube's place by about 1.5 degrees, so the table asked for 0.2 degrees where it may ask for 1.0 at most. Long solves have 9 to 11 quarter turns.
- It is of the kind that carries the excess in section 2: side +y, no carry before, after 8 pairs.

**What follows for a solve** (`INFERENCE`; basis: the 20 aimed tours; operations of one kind fail alike and independently)

| | Short solve (10 turns, 48 operations) | Long, 19 turns (95) | Long, 20 turns (104) |
|---|---|---|---|
| late half turns in it | 2 | 7 | 9 |
| **passes with at least** (one rate for all, one-sided 95 %) | 66 % | 44 % | 41 % |
| **mean, each kind with its own rate** (two usual priors) | 64 to 77 % | **38 to 54 %** | **32 to 48 %** |
| the late half turns alone, at the seen rate | 93 % | 77 % | 71 % |
| the same, at both ends of the 95 % range | 66 to 100 % | **23 to 99 %** | **15 to 99 %** |

**How much is the way of counting, and how much the small counts?** Long solve of 20 turns, the same 20 tours (`chance.py`):

| Way | Mean (uniform; Jeffreys prior) | What still fits, 95 % |
|---|---|---|
| each of the five kinds with its own rate (above) | 32 %; 48 % | 7 to 65 %; 14 to 83 % |
| only two groups, turns and handling | 62 %; 73 % | 28 to 90 %; 38 to 96 % |

- **Our best guess lies between 1 in 3 and 3 in 4, depending on how one counts. With so few turns flown, anything from about 1 in 10 to 19 in 20 still fits, and only if late turns get no worse.** The one must not be quoted without the other. Both matter about equally. (For 19 turns 11 to 96 % still fit; for a short solve 39 to 98 %, with a best guess between 2 in 3 and 17 in 20.)
- Part of the pessimism is the prior and not the robot: the four kinds that never failed are still charged for what was not tried often (56 to 75 % for them alone).
- **"15 to 99 %" covers one thing only:** the late half turns alone, at a split that I chose after seeing the data. It is no range for a whole solve.
- All of it assumes that a turn after 25 pairs is no worse than one after 8. Nobody has tested that.
- A curve through the late twists gives 0.3 to 1 % above 2 degrees instead of 1 in 27. The largest values (1.60, 1.71, 1.78, 2.12) lie further out than such a curve expects, so I do not rely on it.
- **After G4's scored run,** with 20 more clean tours like round 4's and no failure (`chance.py`): 59 to 72 % for 19 turns, 54 to 67 % for 20 (lower end uniform, upper end Jeffreys prior); from the late half turns alone at least 52 and 43 %. The first version named only the better prior.
- Not in here: reading the cube, making the plan, crashes, the planned faults.

**Corrections to what I wrote before**

| Where | Said | Now |
|---|---|---|
| draft v3.1, section 7, "after a PR3 pass" | long solve passes with at least 34.9 %, "when G6 may start" at least 70.4 % | **The method was too good:** one rate for all operations hides that every failure and every near miss was a turn, above all half turns, and a long solve has more of them. The first number may stand for its moment; **the second must not be quoted** |
| `RELIABILITY_UPDATE_*`, `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md` | 2 to 4 % per operation, 3 to 22 % for a full solve | an older robot, partly with two-layer grips. History only |
| the same pages: "80 % needs 0.23 % per operation" | – | right as arithmetic, but no single rate can say it: 80 % over nine late half turns alone needs at most 2.4 % for each |
| **guesses, not measured** | – | anything beyond 11 handoff pairs; independence; that a camera solve flies like a planned one |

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
- After each solve every carry gets one word: clean; stopped before the cube was lost; refused before any movement; **stopped after the loss; lost, not noticed; touched something, not noticed; cannot be judged.** A carry is followed until arm B has closed its fingers again.
- After one of the last four, **or if the cube was without support at any other time, or if the record does not say it** (also after a program error of ours), **the run ends and a person looks.** Nothing is repeated, the solve keeps its failure, and no failed solve becomes a passed one. Only a solve in which the arms never moved needs no such record.
- **Three holes are closed** (found by the reader, each with a test): a cube lost in the phase right after a carry said "go on"; so did every record with a program error, a lost cube included; and so did a contact with stand, table or arm right after a carry.
- **One contradiction to settle:** the plan says that the run goes on after an error of our own (draft v3.1, section 5.4). This check stops it if the record does not show that the cube was held. It belongs to question 1 of section 6.
- It uses the simulation's true contacts, as every audit does. The robot never sees them.
- `FACT`, tried on the 36 stored tours: it lets every tour of rounds 2 to 4 go on, and stops after exactly two of round D10: the lost cube, and a carry that touched the stand unnoticed. That shows no false alarm there; it does not show that every kind of loss would be seen.
- Place for it: `g6_exec.py:497`, right after a record is written. 1 to 2 hours of my work. **It ends a run in a new way, so it belongs into the plan's stop rules (draft v3.1, section 5.3), and that is the user's word.** Until then the solves not flown would count as failures.

**(b), only described, for G4 after its scored run:** keep the check of A's finger width on from the end of A's receive until B's fingers close. `FACT`: on the stored signals of rounds 2 to 4 that is 610 phases; the width stays between 55.59 and 55.91 mm, the band is 55.01 to 56.51, and it would never have raised a false alarm. In D10 it would have seen the empty hand.

## 5. The next three steps

All are questions to the user; **none was asked, none is approved.** The hours for runs are for this laptop beside other work.

**Step 1. The two long plans.** 2 to 4.5 machine hours, 20 by the limits; my part under an hour. Not beside a run of G4.
> May I try whether our program can plan the arm movements for a whole cube at all? So far it has only planned cubes with six turns; a mixed cube needs up to 20. I'd use two made-up cubes. Nothing moves and nothing counts. It takes about 2 to 4.5 hours in its own window, at most 20 by its limits, plus the time lost if a step has to begin again. It needs 5 GB of free memory to begin. You can close the window at any time; the step that is running then starts over, and it has three tries. If a cube can't be planned, I come back with a proposal.

**Step 2. Teach G6's programs today's robot.** 5 to 9 hours of my work, 2 to 3 more for the pausing tour, then a review. No machine time. Best after step 1, because step 1 must run from the programs as they were read.
> May I bring the programs for complete solves up to date with the robot of the fourth practice round? They still expect the older robot and would count every solve as failed. I'd work on their own branch, start nothing, and leave the main branch and everything of G4 alone.

**Step 3, later. One long flight, for the crookedness.** The records first: that is done (section 2), and they do not decide. One tour of 19 turns with today's robot, not counted: about 7 machine hours, up to 13 on a busy laptop. **What is read from it is fixed beforehand:** [LONG_FLIGHT_PROTOCOL_DRAFT.md](LONG_FLIGHT_PROTOCOL_DRAFT.md). It needs the plan from step 1 and a free development seed. No G6 program is needed.
> May I fly one made-up cube with 19 turns, as a trial that doesn't count? So far no tour was longer than six turns, and the cube lies a little more crooked in the hand after every handover. One long flight would show whether it lies very crooked after 20 or more handovers. It can rule out a strong growth, but not a slow one: that it would miss about one time in four. What I read from it is written down beforehand. The flight itself may well fail, and then that counts as a failed long tour. It takes 7 to 13 hours in its own window and doesn't change the robot.

**When?** Not before G4's scored run (corrected; the first version proposed that). It must not take the laptop from G4, and its answer changes nothing in G4, whose question is six turns. Best when the laptop is free and before G6 commits to long solves. If the crookedness keeps growing, whole cubes need another robot or another way of planning, and G6 has to say so before it registers long solves.

**Run B** can follow at any time (29 to 42 minutes). It is not among the three because its answer changes no plan.

## 6. Where G6's draft rules differ from G4's since P-300

The user approved six rules for **G4's** scored test on 2026-12-30 (P-300). They say nothing about G6. **G6's draft (v3.1) was written before and differs in these places. Differences only; nothing is settled here. Each line is a question to the user; none was asked.** "Easier" and "harder": for a pass.

| # | | G4 since P-300 | G6, draft v3.1 | `PROPOSAL` for G6, a question to the user |
|---|---|---|---|---|
| 1 | **A crash or error of our own program** | one ends the whole test as not passed | that solve has failed, the others go on (section 5.4, point 5) | Keep G6's: it reports k of N, a crashed solve stays in N, and one crash would throw away up to 16 days. **But** hold the run if the record does not show that the cube was held (`carry_stop.py`), and say in the claim how many solves crashed. *Against:* it is easier than G4's rule |
| 2 | **The same during the repeat run** | not passed, even after 30 good tours | the run is final and says "not reproduced"; its count stands (section 5.5) | Keep G6's, with "not reproduced" in the first line of every report. *Against:* it is easier than G4's rule |
| 3 | **Power cut, restart of the laptop or of WSL** | always resumed; the lost tour is flown again and must come out identical | cannot be proven to come from outside, so the solve has failed (section 5.4, point 4) | Take over G4's: resumed, flown again once. *Against:* it is easier. And in G6 less can be compared: only the reading and the plan of the broken-off solve are saved, not its flight |
| 4 | **A second interruption without a provable cause** | ends the test as not passed | the solve has failed, the run goes on; at most six starts | Take over G4's idea, but as "no further start, the solves not flown count as failed" |
| 5 | **Too much memory** | a worker with more than 1.5 GB when it is ended counts as our own crash | more than 1.5 times its plan: 1.5 GB for a short solve, 2.2 GB for a long one (sections 5.4 and 6.3) | **A limit of G6's own.** The draft expects 1.0 to 1.5 GB for a long solve, so G4's number would call a healthy one a crash of ours. Keep "1.5 times the plan", and fix the plan after the first long solve was measured. Six turns took 0.7 GB (`FACT`, round 4) |
| 6 | **The two judges** | a pass only if both say so on every tour; the second one is frozen too | both must agree, but the second does not check everything the first does, the angles for one | Take over G4's: the second scorer checks the angles as well, and what it does not check is listed in the verdict |
| 7 | **Arm A cannot reach a turned place** | the next drawn tour takes its place, within 5 % | not mentioned; no redraw at all, a solve without a plan has failed (section 3.2) | **No replacement:** the cube is already there. Another plan for the same cube may be tried before the arms move, by a rule fixed beforehand; otherwise the solve has failed. *Against:* a second plan is easier than none. For the long plans the reach is not checked yet; G4's gap programs can do it |
| 8 | **The drop check never saw arm A's fingers open** | the tour fails | not mentioned | Take it over, as it stands |

**Beside these:** after 120 hours G4's run goes on and the user is told; G6's caps stop the run, and the solves not flown count as failed (section 6.2). `PROPOSAL`: decide it together with the caps (V3-5). And P-300 adds one more way in which G6 may never start: if a planned-fault tour fails after the freeze, G4's scored test does not begin.

P-300 approves neither the freeze, nor the planned-fault tours, nor the scored run.

## 7. Limits of this page

- Counts are small, above all for late half turns. The split at six pairs and the kind "side +y without a carry" were chosen after seeing the data.
- The ten aiming tours lie outside `main`. Their turns are in the tables of the twist (from `D66`), but not in `crooked.py`.
- The long plans are planned, not compiled. A compiled plan has the same operations, but may turn the hand the other way round, which changes angles, not the count.
- The error numbers of the forecast come from `D66` (`g4-deep-rca`), the tours of step 3 from `g4-repair-design`; copies were read from git, checksums stand in `results/forecast.json`.
- Not looked at: heat of the machine, memory over a solve of 2,000 simulated seconds, the camera part.
- **For a reader, first:** `forecast.py` (`expected`, `rows`: is the place compared with the right forecast?), then the split into kinds in `chance.py`, then `carries` in `carry_stop.py`.

## 8. What changed since the first version (`1ed16d77`)

| | First version | Now |
|---|---|---|
| late half turns | "the main worry", shown at a split of my choice | could still be chance (11 % over all splits); nearly all in one kind of half turn; rounds D10 and 2 added |
| the cube from handoff to handoff | not looked at | `crooked.py`; grows with every handoff. Second version: "roughly levels off". **Now: open,** shown robot by robot |
| error of the forecast | "about twice as bad" | 1.3 times, half turns 1.5 times; an error of mine in `forecast.py` |
| G6's verdict | "would fail every solve" | only once joined with today's `main`; on its own branch it notices nothing, which is worse |
| chances | "1 in 3 to 1 in 2"; "68 to 73 %" was in no program | best guess 1 in 3 to 3 in 4; about 1 in 10 to 19 in 20 still fits (missing in the second version) |
| most handoff pairs flown | 10 | 11 (887116, last turn) |
| `carry_stop.py` | three holes | closed, with tests |
| tour 887114 | "one failure in 35 tours" | named: today's robot fails it |
| P-300 | did not exist | section 6 |
| the long flight | before G4's scored run | later; every possible end has a word fixed beforehand, a failure always counts, and its weak power is stated |

**What I took over from the reader without working it out again:** all numbers of the ten tours of step 3 in `crooked.py`'s table and in the protocol. Everything else was checked.
