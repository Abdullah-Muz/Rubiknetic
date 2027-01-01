# The carries that the table of the aiming counts as zero

2026-12-31. UNSCORED, by reading only: no simulation, no planner. **No record of round 4 was opened, only its ten plans.** Nothing in the table or the robot is changed; that would need a new practice round and is the user's decision.
**2027-01-01:** the three sentences that the second reading (`REVIEW_UNKNOWN_CARRIES_2026-12-31.md`) asked for are changed; no number of sections 2 and 3 is another. The program was run once more and gave the same.

**In short:** they are not zero. Three kinds of carry turn the cube by 0.14 to 0.50 degrees in arm A's hand, two of them almost the same each time. But little of it reaches the aiming: in round 4's plans no angle would change by more than 0.16 degrees, and most by 0.03 or less.

## 1. Do they really add nothing?

**No.** `FACT`: they are zero for lack of data. `aim_table.py` keeps a kind of carry only with at least 3 cases in D10 and round 2; the kinds below had one or two there. Round 3 has enough.

What a carry adds to the crookedness, in degrees, in the hand's axes (one-layer tours of D10, round 2 and round 3: 3, 5 and 10 tours):

| Kind (approach and pads' normal, before > after) | In the table | Cases (D10, round 2, round 3) | Across the pads | Pads' normal | About the approach axis | Size of the mean across the approach |
|---|---|---|---|---|---|---|
| `+y+z > -z-y` | **no, zero** | 9 (0, 1, 8) | **+0.48**, spread 0.02 | +0.13, spread 0.04 | -0.08, spread 0.02 | **0.50** |
| `+x-y > -z+y` | **no, zero** | 10 (0, 1, 9) | **-0.19**, spread 0.02 | +0.01, spread 0.08 | **-0.29**, spread 0.02 | **0.19** |
| `+x+y > -z-y` | **no, zero** | 7 (0, 2, 5) | +0.01, spread 0.03 | **-0.14**, spread 0.08 | +0.05, spread 0.02 | **0.14** |
| `+y-z > +x-y` | no, zero | 1 (1, 0, 0) | +0.24 | +0.09 | +0.04 | 0.25, one case only |
| `+x-y > -y-z` | no, zero | 1 (1, 0, 0) | -0.01 | -0.07 | +0.22 | 0.07, one case only |
| `+y-z > -z+y` | -0.71, +0.01 | 16 (3, 2, 11) | -0.70, spread 0.03 | +0.01, spread 0.06 | -0.09, spread 0.02 | 0.70 |
| `+y+z > +x+y` | -0.24, -0.18 | 42 (4, 20, 18) | -0.22, spread 0.05 | -0.18, spread 0.07 | +0.01, spread 0.02 | 0.29 |

"Spread": standard deviation from case to case. **The two kinds that the table does know come out close to it in round 3 alone** (the rows above hold all rounds, and 29 of their 58 cases are those the table was made from): `+y+z > +x+y` -0.20 and -0.18 (18 cases; table -0.24 and -0.18), `+y-z > -z+y` -0.70 and 0.00 (11 cases; table -0.71 and +0.01).

## 2. How far would round 4's angles change?

`FACT`, with all measured means in place of the zeros (the three kinds with 7 or more cases alone give the same):

| | |
|---|---|
| aimed half turns in the ten plans | 27 |
| angles that change at all | 17 |
| **largest change** | **0.16 degrees** (plan 528180, `U2`, its last turn but one), beside the limit of 1.0 for an angle |
| typical change | 0.03 of those that change; 0.03 on average over all 27 |
| changes above 0.3 degrees | none |
| angles at the limit of 1.0 | 5 now, 4 then |

The error of the means matters little: drawn within it, the largest change stays between 0.15 and 0.18 (95 %).

**Why so little of 0.5 degrees arrives:** the next handoff pair keeps only a part (46 to 89 %, by direction), a quarter turn takes away about 60 % of what is left across the approach, and what falls on the approach axis is not aimed at in that grip. **It can come back:** after the next pair arm A holds the cube from another side, and then that part lies across the approach. The largest case is one of these: in plan 528180 the 0.20 comes from the -0.29 about the approach axis, not from the -0.19 across the pads.

## 3. What follows for G4 (`INFERENCE`)

**The forecast is a little worse for these half turns, and hardly more.**
- Without the limit of 1.0, the forecast place of the cube is off by at most 0.21 degrees. By the table's own slope (1.18) that leaves at most **0.24 degrees of twist** in a half turn, typically 0.03. The limit is 2.0.
- **No clear direction.** Of the 17 half turns the aiming goes too far in 7, leaves a part of the twist in 2, and in 8 it makes no difference along the twist (below 0.02 degrees); on average -0.02.
- **Tour 887114, the one known failure, has nothing to do with it:** none of its three aimed angles would change (its plan only).

**Check on round 3, which flew without aiming and is not in the table** (19 half turns in 8 tours): how far did the cube lie from the forecast place, root mean square?

| Half turns of round 3 | Number | Forecast with zeros | With the means of D10 and round 2 only | With the means of all other tours |
|---|---|---|---|---|
| one handoff pair after such a carry | 6 | 0.34 | 0.32 | 0.31 |
| two or more pairs after it | 10 | 0.45 | 0.45 | 0.45 |
| no such carry before | 3 | 0.26 | 0.26 | 0.26 |

The measured means help a little right after such a carry. **The larger part of the error, 0.3 to 0.45 degrees, comes from elsewhere** and stays. So filling these gaps would not noticeably raise the chance to pass.

Control: given the true place of the cube, the table explains round 3's twists down to 0.42 of 0.88 degrees (root mean square). **Not so in the six half turns one pair after such a carry:** there 0.43 of 0.42 stay unexplained. Six turns with little twist prove no error of the slope, but it is not confirmed just where it is used here.

## 4. Draft sentence for the limitations of G4's text (`PROPOSAL` of 2026-12-31; replaced: G4's frozen text has a later one with the numbers of the 30 scored plans, limitation 33)

> The table of the aiming knows two kinds of carry and counts every other kind as zero, because fewer than three cases had been seen when it was made, not because zero was measured. Records of D10, PR2 and PR3 show that three such kinds turn the cube by 0.14 to 0.50 degrees across arm A's approach. In the ten plans of round 4 this would have changed 17 of the 27 aiming angles, by at most 0.16 degrees (limit of an angle 1.0); by the table's own slope it leaves at most 0.24 degrees of twist in a half turn (limit 2.0). The table was not changed.

## 5. Not checked

- **The scored plans.** They do not exist yet; the numbers of section 2 hold for round 4's ten plans.
- **The records of round 4.** So it is not shown that the carries add the same when the cube was received with an aimed angle. The three rounds used here flew without aiming.
- That a real turn of the hand moves the cube by the full angle is assumed in section 3.
- The two kinds with one case. They stand in the reckoning of section 2, but in none of round 4's plans.
- Why the carries add these amounts, and whether speed or path matter.
- **Long solves of G6:** more carries, but also more pairs between them; the long plans are not compiled and were not reckoned.
- The part about the approach axis: the aiming leaves it out by rule in the grip where it arises; where it comes back after a later pair, it is in the reckoning of section 2.
- **Other plans.** "At most" holds for round 4's ten. By the reader's hand reckoning a half turn on side +x one pair after a carry `+x-y > -z+y` gives 0.24 degrees of place and about 0.29 of twist; none of the ten plans has that.
- The means come from few tours, most cases from round 3. The check of round 3 with "all other tours" therefore uses round 3 itself, without the tour in question; only the column "D10 and round 2 only" is free of it, and it rests on one or two cases for each kind.
- The program was written and read by the same hand; nobody has reviewed it.

**To repeat:** `python -B experiments/D69_g6_after_round4/unknown_carries.py` (3 seconds; `--plan FILE` for another plan). `from_g4_repair_design/` holds unchanged copies of `aim_table.py` and `aim_data.py` from `g4-repair-design` (`5d75ae6a`); the program stops unless they give the registered table. All numbers: `results/unknown_carries.json`.
