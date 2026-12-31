# Second reading: the carries that the table of the aiming counts as zero (`2bc50e9b`)

2026-12-31. Read by a model, the same reader as for the other reviews in this folder. The program was run once; it reads records of D10, PR2 and PR3 and only the plans of round 4. The rest was read, and two cases were worked out by hand. UNSCORED.

## Verdict

**The numbers told to the user hold.** I found no wrong one. The program gives the stored results again; the copies of `aim_table.py` and `aim_data.py` are unchanged, and they give the registered table. **Three sentences should change** (section 5), one of them in the draft for G4. "At most" is true for round 4's ten plans only.

## 1. Axes and signs: right

- The crookedness is a turning vector in the hand's axes. A carry turns hand and cube together, so what it adds is taken in the hand's axes after minus before. `aim_data.py`, `aim_table.py`, `aim.py` and `aim_check.py` do the same, and they name the kinds alike (approach, then pads' normal; before > after).
- **Two cases by hand, from the plan and the means:**

| Plan, half turn | On the way | By hand | Program |
|---|---|---|---|
| 528180, `U2` (receive 16), the largest | carry `+x-y > -z+y`, two pairs | (+0.04, +0.20) degrees | (0.04, 0.20) |
| 528181, `F2` (receive 2) | carry `+x+y > -z-y`, one pair | (-0.04, -0.13) | (-0.04, -0.13) |

- The four carries of 887114 before its half turn t16 are all of the two known kinds, so "none of its angles would change" is right.

## 2. "At most 0.16 degrees": right, for these ten plans

- It is reckoned as the robot does it: every later handoff pair keeps its part in the room's axes, turns act in between, the limit of 1.0 comes last. Earlier aimed angles are not carried on; the robot does not do that either.
- For the largest case the limit helps: the place moves by 0.21, the capped angle by 0.16. Without the cap it would be 0.21.
- 17 of 27 counts every change above 0.0005 degrees; five of the 17 are 0.00 when rounded.
- **Another plan can go higher.** By hand: a half turn on side +x one pair after a carry `+x-y > -z+y` gives 0.24 degrees of place and about **0.29 degrees of twist**. None of the ten plans has that; a scored plan may.

## 3. "At most 0.24 degrees of twist": right by the slope (0.207 x 1.18)

It is the part that the zeros add, not the whole twist, and it uses the means. The page says that it assumes a cube which follows the hand fully, and that the scored plans are not covered. **Two things are not said plainly:**

- **The largest case comes from the part about the approach axis.** The page's table leaves that part out, and section 5 says that the aiming leaves it out by rule. But after the next pairs arm A holds the cube from another side, and then this part lies across the approach. In 528180 the 0.20 comes from the -0.29 about the approach, not from the -0.19 across the pads. The program has it right; the page does not show it:

| Kind | About the approach axis (mean, spread) |
|---|---|
| `+y+z > -z-y` | -0.08, 0.02 |
| `+x-y > -z+y` | **-0.29, 0.02** |
| `+x+y > -z-y` | +0.05, 0.02 |

- **The slope is not confirmed just where it is used.** In round 3's six half turns one pair after such a carry, the table explains nothing of the twist, even with the cube's true place: 0.43 degrees stay unexplained, the twist itself is 0.42 (root mean square). Over all 19 it explains well (0.42 of 0.88 stay). Six turns with little twist prove no error of the slope, but the page gives only the good number.

## 4. The draft sentence for G4: true, with one gap

True word for word: two kinds known, every other kind counts as zero, fewer than three cases when the table was made (1, 1, 2, 1, 1), three kinds with 0.14 to 0.50 degrees across the approach, 17 of 27, 0.16, 0.24, table unchanged. Missing are the part about the approach axis, that these are means, and that another plan can lie higher. Proposal:

> The table of the aiming knows two kinds of carry and counts every other kind as zero, because fewer than three cases had been seen when it was made, not because zero was measured. Records of D10, PR2 and PR3 show that three such kinds turn the cube on average by 0.14 to 0.50 degrees across arm A's approach and by up to 0.29 degrees about it. In the ten plans of round 4, the only ones reckoned, the measured means would have changed 17 of the 27 aiming angles, by at most 0.16 degrees (limit of an angle 1.0); by the table's own slope the zeros add at most 0.24 degrees of twist to a half turn there (limit 2.0). Other plans can lie somewhat higher. The table was not changed.

If the 30 scored plans exist before the text is frozen, their own numbers belong here (`--plan`, 3 seconds each).

## 5. To change on the page

1. **"almost the same each time"** (In short) does not fit `+x+y > -z-y`: mean -0.14, spread 0.08. Better: "two of them almost the same each time".
2. **Section 2, "what falls on the approach axis is not aimed at", and section 5, "the aiming leaves it out by rule":** add that it comes back at a later pair, and that the largest case is one of these. Add the third column to the table.
3. **Section 1, "The two kinds that the table does know come out in round 3 as the table has them":** the row shown is all rounds together, 24 of its 42 cases (and 5 of 16) being those the table was made from. For round 3 alone I reckon from the rounded means about -0.20 instead of -0.24 across the pads for `+y+z > +x+y`, and -0.70 instead of -0.71 for the other. Close, but the page should show round 3 alone.
4. Beside "0.42 of 0.88": the 0.43 of 0.42 of the six half turns right after such a carry.

## Not checked

- The records of round 4 (not opened), so also not whether a carry adds the same after an aimed receive.
- The means case by case; I trust the unchanged programs, which give the registered table.
- The other 15 changed angles by hand, and the reckoning "drawn within the error".
- Any scored plan or long plan. The 0.29 in section 2 is for one such carry; two in a row were not worked out.
