# Way II, first step: pressing the cube straight before a turn (design, version 3)

**Replaced by `DESIGN_V4.md` (2026-12-24, after the review `89cd4157`).** The push described here would hardly have reached the cube. `press_rule.py`, `press_plan_numbers.py` and the tests now belong to version 4; the text below is unchanged and its numbers are in `results/press_plan_numbers_2026-12-24.json`.

**2026-12-24. UNSCORED. Not reviewed, not in force. No program for it is written and no development run is made.** `P-234` asks for this page: reviewed, and with its own row, before the first run. It replaces `DESIGN_DRAFT.md` (version 2) for this step. Unmarked statements are `PROPOSAL`.
The rules are code in `press_rule.py`; the numbers come from `press_plan_numbers.py`; tests in `test_d62_press_plan.py`.

## 1. In short

1. **Question:** does pressing (P) take enough twist out of the turns to be worth more work? At most 60 machine-hours, then the user decides again, whatever the result.
2. **Room:** arm B can press on all three sides (section 2).
3. **Cheaper than the draft: about 41 hours, 55 on a slow machine,** instead of 51 to 74. A recorded tour is replayed once, and before each turn a copy branches off that presses and turns.
4. **Corrected:** the draft said that all the gain comes from side -y. The straight-cube test does not support that (section 3).
5. **Go on** if P removes at least **0.25** of the half turns' mean square, the whole 95 % range is above 0 and nothing went wrong.
6. **What it cannot show:** that the cube never falls while pressed. A drop in up to about 4 % of pressings would stay possible even if none is seen.

## 2. Part 1: room for arm B

`FACT` (static geometry, `press_room.py`): all 132 turns in the plans of rounds 2 and 3 were checked, 28 at -y, 39 at +y, 65 at +x. They have only 16 different postures of arm A.

| Side | Smallest gap between the arms | With the cube 3 mm beside |
|---|---|---|
| -y, +y | 9.1 mm (B's open finger to A's palm) | 6.3 mm |
| +x | 16.2 mm (14.0 mm from B's hand to the cube) | 14.0 mm |

- The check finds the collisions that must be there (11 mm overlap with the pads the wrong way round) and a gap known from the sizes (1.95 mm).
- Arm B's joints stay at least 11 degrees from their limits. The arms' bending under load is not included.
- **Found on the way:** the near-miss distances of `D22 reach.py` are not reliable, because MuJoCo's contact list leaves pairs out. Collisions are found. The numbers above were also asked for directly.

## 3. What P-233 says about the sides

P-233 measured how much of a turn's twist comes from a crooked cube (the share). *P reaches* counts only the axes about which B can straighten on that side; it assumes that crookedness about one axis twists the cube about the same axis (`ASSUMPTION`).

| Turn | Move | Side | Recorded, degrees | Straight cube | Share | Share P reaches | Expected with P |
|---|---|---|---|---|---|---|---|
| s28156 t4 | F2 | -y | 1.44 | 0.63 | 0.83 | 0.83 | 0.54 |
| s28160 t8 | R2 | +x | 1.56 | 0.72 | 0.64 | 0.44 | 1.18 |
| s28154 t4 | R2 | -y | 1.48 | 0.99 | 0.5 | 0.5 | 0.95 |
| s28154 t6 | L2 | +y | 1.47 | 1.13 | 0.17 | 0.15 | 1.22 |
| s28156 t2 | R' | +x | 1.29 | 0.55 | 0.55 | 0.06 | 1.15 |

(s28156 t2 is a quarter turn and does not count in the means.)

**Correction.** The draft said: "the whole gain for half turns comes from side -y", and none from +x. **That is withdrawn.**
- -y does give the largest shares, about 0.7 of what P reaches in these four half turns. But the +x half turn has a share of 0.64, and P should reach 0.44 of it. Its crooked cube acted mostly about A's pad normal, an axis P does reach.
- +y fits the draft: hardly any gain.
- The +x quarter turn shows the limit: half of its twist comes from the crooked cube, but about the axis P does not reach.
- The draft's fitted rule expected **larger** twists for straight cubes than were measured, in all five turns (0.60 to 1.38 degrees against 0.55 to 1.13). It underestimates the gain.

**What to expect:** P reaches 0.48 of the mean square in these four half turns if it presses perfectly; the fitted rule said 0.18 for all half turns. Four turns, all picked for being large, cannot settle this. Two of them are on -y, one each on +x and +y.

## 4. How P works, and what is fixed about it

P is D57's pressing (`opta_hooks.py`, phases SQ1 to SQ6): B grips loosely two layers deep, A loosens to a holding force, B pushes past contact and back, A closes, B leaves. The turn follows unchanged.

- **Contact forces only.** Every motion is a robot command. The controller reads no position of the cube; the audit reads it afterwards. A test replaces the cube's data by objects that raise an error when the controller touches them.
- **New files only.** `FACT`: D57's version changes `D28_g4_planner/seq_tour.py`, and that is on G4's frozen list. P-234 does not allow it. So D57's change is not taken over. A new file `D62_g4_repairs/seq_tour_press.py` holds the frozen text plus the inserted lines for the pressing; a test compares them line by line. `opta_hooks.py` is copied, not changed.
- **Shift of the cube:** at most **1.0 mm** in A's grip per pressing, the limit the handoffs have.
- **The controller's estimate is not corrected by the commanded push.** Reasons: the commanded push is not the real shift, because pads and arms give way; today's estimate is already wrong by 1.1 mm in the middle case (95 %: 2.3 mm); and there is normally one pressing between two handoffs, so the error does not add up. Whether the next handoff bears it is seen in the whole tours. If it does not, that is a hard stop and not a reason to change the rule.
- **D57's check A4-1 is replaced.** It asked for at most 0.5 degrees about the pad normal and the approach axis on every side. Now only the axes count that P reaches: on +x pad normal and approach axis, on +y and -y pad normal and the axis across the pads (`press_rule.left`).

## 5. The steps

| Step | Hours, usual | Hours, slow machine | What is done | Ends the work if |
|---|---|---|---|---|
| 0. rehearsal | - | - | section 8; no simulated run | anything fails |
| 1. settings | 5.4 | 7.2 | two tours replayed; at 7 turns (all sides) six settings press, without the turn | no setting is good enough |
| 2. first whole tour with P | 2.3 | 3.0 | s28164, pressing before all six turns | hard stop |
| 3. twist, first six tours | 8.9 | 11.9 | a branch before every turn up to the last half turn: press and turn | hard stop, or "give up" |
| 4. twist, the other six | 16.7 | 22.2 | the same | hard stop |
| 5. three more whole tours with P | 8.1 | 10.8 | s28169, s28166, s28154 | hard stop |
| **Together** | 41.4 | 55.1 | part 1 used less than 0.1 | |

Usual = 15 s of computing per simulated second, slow = 20 (rounds 2 and 3 had 13.4 to 20.9). One pressing is reckoned with 14 s (*guess* from D57's phases).

**Why this is cheaper and still honest**
- With and without P start from **the same moment of the same tour**. Nothing differs but the pressing.
- The replay without P must repeat its record bit for bit. So the check "P switched off changes nothing" costs no extra hours.
- For choosing a setting it is enough to see how straight the cube lies after pressing.
- **What branches do not show:** pressing before every turn of a tour, the shift before the next handoff, the end of a tour. The four whole tours are there for that.
- The fault test TF4 is not needed now, because the turn's function does not change. It is needed before any new round.

**Turns and seeds.** Hold: one layer. Settings: s28158 (t4, t6, t8, t12) and s28165 (t6, t8, t10); they have turns on all sides and only one half turn each. They are not used for the twist.
Twist, in this order: s28168, s28164, s28160, s28169, s28152, s28171, s28163, s28166, s28154, s28156, s28167, s28172. That is every other one-layer tour of rounds 2 and 3 with a half turn (s28170 has none): 27 half turns (12 at +x, 10 at +y, 5 at -y) and 28 quarter turns. The order goes by half turns per hour of computing, not by any twist.
These runs do not judge the tours of rounds 2 and 3 again and change no record. The four half turns of P-233 are among the 27 and their shares are known; G is also reported without them.

**Settings.** Holding force 4, 8 or 16 N, push 0.5 or 1.0 mm beyond contact; opening 0.30, mass 0.10 kg and safety factor 3 as in D57. A setting is out after any fault (section 7), and if more than half of the crookedness stays. The straightest wins. Within 0.05 degrees the **larger holding force** wins, then the smaller push. D57 took the smaller force; a drop is worse than a slightly crooked cube.

## 6. Go on, give up, not decided

**G** = the part of the half turns' mean square twist that goes away with P. The range comes from drawing whole tours.

| Word | Rule |
|---|---|
| **STOP** | any hard stop (section 7) |
| **GIVE UP** | after six tours: the whole range is below g. After twelve: the same, or G at or below 0 |
| **HELPS ENOUGH** | after twelve tours: G at least g, the whole range above 0, and the quarter turns' mean square at most 1.25 times the one without P |
| **NOT DECIDED** | everything else |

**Recommended: g = 0.25.** At 0.25 the estimated risk of a turn above 2.0 degrees in 20 scored tours falls from 38 to 12 % (or 58 to 28 %, other assumption): at least halved. A smaller gain would hardly pay for what follows, a new round and weeks. A larger g would throw away a repair that halves the risk.
Whether that is worth it is a question of value, so g stands in the row.

What the rule would do (1,000 made-up developments per line, in per cent):

| Case | Helps enough | Not decided | Give up | Stop |
|---|---|---|---|---|
| P removes 0 | 0 | 0 | 100 | 0 |
| P removes 0.1 | 2 | 32 | 66 | 1 |
| P removes 0.18 | 22 | 51 | 26 | 1 |
| P removes 0.25 | 50 | 40 | 10 | 1 |
| P removes 0.3 | 62 | 30 | 6 | 1 |
| P removes 0.4 | 85 | 13 | 1 | 0 |
| P removes 0.5 | 93 | 7 | 1 | 0 |
| P only shuffles | 4 | 38 | 37 | 20 |

"P only shuffles" = every turn comes out differently, but not smaller. The cases assume that push and crooked cube are independent. With that, single shares should scatter by about 0.22; P-233's scatter by 0.28.

"HELPS ENOUGH" allows nothing by itself. It is what the user is told before deciding.

## 7. Hard stops, hours, crashes, who looks when

**Hard stops** (steps 2 to 5; in step 1 the setting is out instead):
- the cube is unsupported or dropped, an arm touches the other arm, the table or the cube with another part than its fingertips, or the cube's pieces press more than 0.5 mm into each other;
- a turn above 2.0 degrees with P, or a turn that fails another G4 limit which it met without P;
- a pressing that twists the cube by more than 2.0 degrees or moves it more than 1.0 mm;
- in a whole tour: a safe stop, or a handoff or an end state outside G4's limits, that the record does not have.

G4's limits stay as they are, 2.0 degrees included. A missing value counts as a fault.

**Hours.** Every MuJoCo process of this step counts, failed ones too. The launcher keeps the sum and starts no job that could end above 60, reckoned at 20 s per simulated second.
**If the cap comes first:** nothing is extended. After step 3 there are 13 paired half turns, after step 4 all 27; G and its range are reported with the word that the rule gives, "NOT DECIDED" if the twelve tours are not complete. If only whole tours are missing, the report says how many of four were made.

**Crashes and restarts**
| What happens | What follows |
|---|---|
| computer or process stopped from outside | the same tour once more from its start. Old files are renamed, not read. The hours count |
| the simulation itself fails in a branch | a fault of P (hard stop); it would repeat exactly |
| the replay without P differs from its record, a program error, or a file that cannot be saved | everything stops at once. Repair in the open, with a new commit and a look by somebody else. Values that are touched are made again. The hours count |

A tour is stopped from outside at most twice; then the work pauses for a report. No tour, turn or setting is left out or added after a value is known.

**Who looks, and when.** While running, the launcher prints only names, times, "complete" and "hard stop: yes or no". Values are read only by the program with the fixed rules, after steps 1, 3, 4 and 5; the main session starts it and commits its output unchanged. Nobody opens a result file before that. Step 2 gives only "hard stop: yes or no".

## 8. Before the first run

1. This page is reviewed by somebody who did not write it, and its row is in the log.
2. Written and tested: `seq_tour_press.py`, the replay with branches, the launcher with the sum of hours. **None of these exists yet.** Copies are made as in D51's program (`os.fork`), which repeated five turns bit for bit in P-233's test.
3. **Rehearsal with real object types.** The straight-cube test failed at its first start because its saving had been tested only with simple stand-ins. So before step 1, without a simulation step:
   - a complete result of a real turn and of a real tour, with the program's own classes (`Observation`, trace blocks, logs of the pressing), is saved by a real branch and read back;
   - G4's own `criteria.py` judges that saved tour with the six new phases in it, once without a fault and once with each hard stop put in;
   - the program with the fixed rules turns saved made-up files into each of the words, `INCOMPLETE` included;
   - the launcher is stopped from outside in the middle and started again, and refuses a job that would pass 60 hours.
4. Dry run on the machine: files as in the rounds' commits, 5000 MB available, no other run of this project.

## 9. Draft of the decision row

*A draft. No user has said this. The open places are filled only with the user's own words and date.*

> | P-NNN | **G4, way II, first step: rules for developing the pressing (UNSCORED; carries out P-234 (4)).** User, <date>: "<words>", to the question "<question>". Page: `experiments/D62_g4_repairs/DESIGN_V3.md` at `<commit>`, reviewed in `<review>`. (1) Pressing as in section 4: two-layer grip of arm B before each turn, contact forces only, new files on a branch, no frozen path. (2) The one-layer tours of rounds 2 and 3 (seeds s28152 to s28172 as listed) are replayed in development; no record and no judgement of a round changes. (3) Six settings, choice by the fixed rule. (4) Wanted effect g = <0.25>, words and hard stops as in sections 6 and 7; at most 1.0 mm shift; the controller's estimate is not corrected. (5) At most 60 machine-hours in all, part 1 included; no second attempt with other settings, turns or limits. (6) Then the work stops and the user decides again, whatever the word is. **Not covered, as in P-234:** joint ranges and joint speed (P-17, R2-17), a fourth round or a change of the cap of 3 rounds (P-209), merge 2, the freeze, the scored run, D45. Also not covered: the claim of G4 (P-211) and P-168 D-8, which would have to be amended before the pressing is used in any round | <status> |

## 10. Not checked

- Everything about the pressing itself: whether it straightens, drops or shifts the cube; its time; whether six settings are the right ones.
- **Drops:** step 3 to 5 have 79 pressings with the chosen setting (55 in branches, 24 in whole tours). Even without a single drop, a rate up to about 4 % per pressing stays possible. 20 scored tours would need 120.
- The hours rest on the times of rounds 2 and 3.
- The made-up developments use the same 27 half turns as the plan, and assume a P that presses perfectly on its axes.
- Replays of round 3's tours: only round 2's turns have been repeated bit for bit so far. The controller files are the same in both commits.
- The settings are found in two tours; one half turn is among their seven places.
