# Second reading of the G4 root cause analysis (D66), and the choice A, B or C

2026-12-27. Independent reading of `experiments/D66_deep_rca/RCA_G4.md` (`69345292`, branch g4-deep-rca). Offline, stored records only, UNSCORED. No simulation, no planner.
All numbers here come from my own programs in `docs/review_rca_g4_2026-12-27/` (first `tab.py`, which writes `tab.pkl`; then the others, run from that folder). Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
I had seen the same records before, in earlier readings. "Explained" means the share of the summed squared twist that a rule takes away, measured from zero.

## Answers

| Part | Word |
|---|---|
| 1a. The swinging axis | **AGREED WITH POINTS** |
| 1b. The table is wrong for quarter turns, and this led to 887114 t16 | **AGREED WITH POINTS** |
| 1c. The odds of section 9 | **AGREED WITH POINTS** (values fit, ranges too narrow) |
| 1d. The cube that turned by itself | **AGREED WITH POINTS** (real in the simulation, cause open) |
| 2. Decision | **Fly round 4 with today's table (A).** The data cannot separate A from B, nor A from C. All the gain comes from one turn |

## 1a. The swinging axis

**My table of turns equals the author's** (`FACT`): 240 turns, 205 with one layer (104 half, 101 quarter), built from the records with other code; largest difference 0.000005 degrees.

Each tour foretold from the other 27, all rules fitted on the same 205 turns:

| Rule | Numbers | Half | Quarter | All | D10+PR2 numbers on all later turns |
|---|---|---|---|---|---|
| crookedness alone | 1 | 0.32 | 0.30 | 0.31 | 0.31 |
| fixed push, half and quarter turns together | 7 | 0.64 | 0.28 | 0.52 | 0.45 |
| **the aiming table's real rule** (half and quarter apart) | 14 | 0.77 | 0.43 | **0.65** | 0.59 |
| push for each side and direction | 18 | 0.77 | 0.67 | 0.73 | 0.67 |
| swinging axis, full swing | 7 | 0.76 | 0.75 | 0.75 | 0.70 |
| swinging axis, swing free | 9 | 0.84 | 0.73 | 0.80 | 0.77 |
| **my rival: answer in any direction, own push for each side and direction** | 20 | **0.86** | **0.85** | **0.85** | **0.82** |

**What holds**
- The author's numbers come out again: 0.77/0.43, 0.77/0.80 (each kind fitted alone), 0.75, 0.80, 0.77 from old numbers, 0.80 on the 35 two-layer turns, 0.2 of 0.82 with the places swapped.
- **The twist does not answer straight against the crookedness, but at an angle.** This is the core, and it is solid. In P-233's copies the *change* against the control is explained to 0.89 by the swinging axis and to 0.66 by the table's rule (tour itself left out of the fit).
- Better than the table's rule for quarter turns: gain 0.31 (95 %, tours resampled: 0.16 to 0.45).

**Points, by weight**
1. **The column "All" is not a fair comparison** (`RCA_G4.md:48`). 0.52 belongs to a rule with one set of numbers for half and quarter turns. The aiming table has two sets (`aim_table.py`, `twist(True)`, `twist(False)`). Its value is **0.65**. The gain over all turns is 0.15, not 0.28.
2. **The special form is not the best one.** My rival was the first I tried and beats it everywhere, also from old numbers on later tours. So the records support "the answer is turned", not "exactly one axis per side". When the axis may differ by direction, it does: side -y, quarter turn clockwise, at (-0.48, -0.16) degrees; half turn at (-0.14, 0.33), with errors of 0.03 to 0.08. One axis per side would need them equal.
3. **The copies are quoted by their best case** (`:54`). 138 against 126 is right, but it is **one** quarter turn. The four half turns answered at 206 to 218 degrees where the rule says 198. The author's own result file also holds "0.63 explained of the 20 states"; the page does not mention it. **The table's rule reaches 0.66 on the same 20 states**, so there the new rule is not better: it has the answer right and the fixed part wrong.
4. **144 and 73 degrees are not measured swings.** The copies give 103 to 127 for half turns and 96 for the quarter turn; the freer fit 139 and 104. Read them as fitted numbers.
5. **Arm B's axis** (`:57`) is measured after the hand has opened **and rolled back** (`two_arm.py`, `move`), not during the grip. Distance to the fit 0.18, 0.36 and 0.23 degrees, with axes only 0.35 to 0.56 long. Before the turn, side +x is off by 0.59. With the axis taken as measured afterwards, nothing fitted but share and swings, 0.74 is still explained: that is the better argument, and it is not on the page.
6. **Leaving out a tour is done correctly** (copies go with their tour). The choice of the form after looking is disclosed, but the 0.80 does not contain its cost. The old rule got no second try; mine shows it matters.

## 1b. Quarter turns and 887114 t16

- `FACT`: I get the table's 27 angles to 0.00005 degrees. One quarter turn adds **0.287** deg² to the forecast's miss, with the new rule **0.089** (73 later turns). Both numbers confirmed. My rival gives 0.084, a push for each direction 0.182.
- `FACT`: the largest part is side -y counter-clockwise: 0.77 against 0.06 to 0.15. The table learnt that case from **2** turns.
- `FACT`: 887114 t14: the table told (-0.65, -0.44), the cube did (-0.55, 1.01). Miss 1.45, confirmed. **The turn is B', not F'** (`RCA_G4.md:76`).
- **Point: "1.52 needed" could never be asked for.** The limit is 1.0. A perfect forecast would have asked for 1.0.
- **Point: the new rule would still have missed the place by 0.83** at t16 (the table: 1.48). It would have asked for about 0.9. Reckoned twist 1.3 to 1.7 by my ways, 1.9 by the author's. So the quarter turn is the largest cause, not the only one: the cube also followed unusually fully.
- **Point, the most important one for the decision: a better step has not made a better forecast elsewhere.** On PR3, whose tours did not lead to this idea, 19 half turns could have been aimed:

| Numbers from D10 and PR2 | Miss of the forecast, PR3 (deg²) | Twist reckoned, PR3 | Miss, ten tours | Twist, ten tours | Ten tours without 887114 |
|---|---|---|---|---|---|
| today's table | **0.15** | **0.45** | 0.33 | 0.73 (flown) | 0.59 |
| swinging axis for quarter turns | **0.17** | **0.46** | 0.25 | 0.67 | 0.60 |
| my rival for quarter turns | 0.15 | 0.44 | 0.24 | 0.66 | 0.57 |

  Without tour 887114 nothing is left of the gain. In the ten tours the swinging axis is better in 15 turns and worse in 12.

## 1c. The odds of section 9

| At least one turn above 2.0 | 10 tours (16 half turns) | 24 full tours (38.4) |
|---|---|---|
| page, with the angle (95 %) | 11 % (0 to 28) | 25 % (0 to 55) |
| **mine, with the angle** (curve through the 27 flights) | **15 % (0 to 50)** | **32 % (0 to 81)** |
| my page `30384ac5` | 16 % | 34 % |
| by count, 1 of 27 | 45 % | 77 % |
| page, without the angle | 31 % | 59 % |
| mine, without the angle | 41 % | 71 % |

- **They fit.** The page says 0.0074 for one turn, I say 0.0100. One turn above 2.0 among 27 is no surprise under either (18 % and 24 %).
- **The ranges are too narrow** (`risk.py`): tours are drawn again, but the rule and its leftovers stay as fitted on all flights. When the curve is fitted again in every draw, the upper end goes from 28 to 50 % and from 55 to 81 %.
- The ten tours were chosen with more half turns than ordinary ones (2.7 against 1.6 per tour). Ordinary tours have more quarter turns between them. Not corrected by either of us.

## 1d. The cube that turned by itself (s28165, `TP_t18`)

- **Real, not an error of reading** (`FACT`). The trace holds the cube's *position* in arm A's hand every 5 ms, independent of the angles. It moves slowly and without a jump: 1.56 to 1.17 mm across the pads, 0.26 mm along the approach, almost all between 521 and 532 s, then it stands still. Arm B's fingers read exactly 0 N, arm A's pads steady at 19.3 and 20.2 N. The angles before (three phase ends) and after agree with each other.
- 1.18 degrees confirmed. Over all 1,961 phases in which arm A holds alone outside a carry, the next is 0.21 (page: 0.19 of 1,138, counted differently).
- **"Very crooked, therefore it slides" is not shown.** 277 phases without a carry began above 1.5 degrees, 5 moved more than 0.1. It is also not a plain straightening: one part went from 0.60 past zero to -0.38. Arm A's hand itself still crept by 0.5 mm in these seconds.
- Whether a real pad would do this, or only the simulation's soft contact, the records cannot tell. `PROPOSAL`: write it down for every wait; no change of the robot.

## 2. The decision

**One method for all three.** Twist of the 27 aimed flights; for a new table the change of the angle is put through the twist rule, everything else stays as flown. A curve (Weibull) gives the chance above 2.0 for one half turn. Tours are resampled 1,500 times (range = 10 to 90 %).
Assumed: 16 half turns in the round and 38.4 in the scored run; quarter turns 3 % per 20 tours; way 4 leaves 5 % false alarms per 20 tours; all half turns aimed; every new rule uses numbers from D10 and PR2 only and changes only the forecast. B and C fly the same table, so their flight odds are the same by construction. The new rules are given as a span over four forms.

| | A: today's table | B: test first | C: straight in |
|---|---|---|---|
| Round 4 passes | **0.82** (0.61 to 0.95) | 0.90 to 0.93 (0.80 to 0.96) | as B |
| No turn above 2.0 in the scored run | **0.68** (0.34 to 0.97) | 0.85 to 0.93 (0.65 to 0.99) | as B |
| Both | **0.55** (0.20 to 0.92) | 0.77 to 0.86 (0.52 to 0.95) | as B |
| Both, **without tour 887114** | **0.82** | 0.88 to 0.92 | as B |
| Both, PR3's 19 turns added (reckoned for A too, not flown) | 0.83 (0.57 to 0.95) | 0.94 to 0.95 (0.88 to 0.96) | as B |
| Both, PR3 added, without 887114 | 0.93 (0.87 to 0.96) | 0.95 to 0.96 (0.90 to 0.96) | as B |
| Machine-hours to the end of round 4 | 27 (23 to 40) | 47 (43 to 60) | 27 (23 to 40) |

By count alone (1 of 27) option A has 0.55, 0.23 and 0.13. For B and C there is no count.

**What this says**
1. **B and C look better in every row, but from one turn.** 887114 t16 made the idea and is also its proof. Without this tour the difference shrinks from about 0.25 to between 0.06 and 0.10; with PR3 added, to 0.02 or 0.03. The true gain lies between "almost nothing" and "a lot"; I cannot name a winner from it.
2. **B does not answer its own question.** The expected change is 0.02 to 0.06 deg² per turn, the spread from tour to tour about 0.25. To show it would take **about 100 tours or more** (35 for the most hopeful form), not ten. Twenty hours would show only that the new table does no gross harm. If the idea is right, B costs 20 hours for a table that C has at once; if it is wrong, ten tours will hardly show it.
3. **C is not reckless** (same program, same 1.0 degree limit, other numbers), but the evidence of P-271 belongs to today's table, and on PR3 the new one forecasts no better.
4. **A loses nothing for later.** With the new angle written down beside it, a failure caused by the forecast shows whether the new table would have helped.
   But this helps **only if the round fails**: after a passed round the table is fixed.

**Recommendation (`PROPOSAL`): A**, for its evidence and its hours, not because its odds are better.

**What would change my mind**
- to **C**: the new rule also beats the table's *whole* forecast on tours that did not lead to it. Today PR3 says 0.17 against 0.15. Numbers learnt on all 28 tours would be a different table; I have not reckoned that one.
- to **B**: a test that can decide. For example a copy of 887114 t16 with the new angle, about 68 simulated seconds beside a flight of that tour. This would test the mechanism on the turn that matters (reckoned 1.3 to 1.7 against 2.12), not the average gain.
- away from A: a forecast miss above 1 degree after a quarter turn on side -y in proof run A or early in the round. The round would still have to be finished or failed by its own rules.

**Before the round, from this reading:** correct "All 0.52" to 0.65, name the 0.63 and 0.66 on the 20 states, correct F' to B', widen the ranges of section 9. None of this changes the program. The user decides between A, B and C; no answer is claimed here.

## Not checked

Sections 5 and 7 and the table "How close the others came"; the author's programs were read, not run. Handoff numbers were taken from `aim_table.json`, not learnt again. The hours of round 4 come from its design page. Whether the numbers of round 4's own tours contain more side -y turns than usual was not looked at.
