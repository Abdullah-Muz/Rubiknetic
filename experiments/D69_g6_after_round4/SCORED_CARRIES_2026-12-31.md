# The 30 scored plans: carries that the table of the aiming counts as zero

2026-12-31. UNSCORED, a calculation from stored plans; the means come from the records of D10, round 2 and round 3. No simulation, no planner, no record of round 4. Robot, table and plans stay as they are.

**In short (`INFERENCE`): no scored tour comes near a line that would matter.** Filling the gaps would move no angle by more than 0.14 degrees. The zeros add at most 0.16 degrees of twist to a half turn; the limit is 2.0. That is less than in round 4's plans (0.24).

Background: the table knows two kinds of carry and counts every other kind as zero (`UNKNOWN_CARRIES_2026-12-31.md`, `2bc50e9b` on `g6-robot-update`; second reading `68744f04` on `g6-robot-update-review`). A page on `main` had said that no other kind occurs in one-layer plans. That was wrong.

## The numbers

| `FACT`, worked out with the measured means | All 30 | 20 without a fault | 10 with a planned fault | Round 4 |
|---|---|---|---|---|
| tours with such a carry | **27** | 19 | 8 | 8 of 10 |
| such carries | **41 of 153** | 31 of 100 | 10 of 53 | 11 of 47 |
| angles of arm A | 50 | 31 | 19 | 27 |
| angles that would change | **34** | 23 | 11 | 17 |
| largest change of an angle (limit of an angle 1.0) | **0.14** | 0.14 | 0.14 | 0.16 |
| largest extra twist (limit 2.0) | **0.16** | 0.16 | 0.16 | 0.24 |
| largest twist that the table itself expects, zeros > means | 0.32 > 0.32 | 0.23 > 0.32 | 0.32 > 0.32 | 0.32 > 0.30 |

- Degrees. Three kinds occur: `+y+z > -z-y` (23 times), `+x+y > -z-y` (12), `+x-y > -z+y` (6). All three were measured, 9, 7 and 10 times. No pair is missing in the table.
- Extra twist = shift of the place times the table's slope, 1.18. With the means drawn within their error the largest lies between 0.15 and 0.21 (95 %).
- A half turn is counted as changed above 0.0005 degrees; half of the 34 gain less than 0.02 degrees of twist.
- **What would matter more:** the forecast itself. In round 4 it missed the twist by up to 1.28 degrees (P-287). Beside that, 0.16 is small.
- Quarter turns are never aimed at. There the zeros add at most 0.15, and the largest twist expected is 1.27 (round 4: 1.29).

## Tour by tour

Draw = seed + 500000. "Flown": with faults TF2 to TF5 the robot stops at the fault; what lies behind it is not flown. TF1 is flown to its end.

| Draw | Planned fault, at operation | Carries not in the table | Aimed half turns (flown) | Angles that change | Largest change of an angle | Largest shift of the place | Largest extra twist | Largest twist expected with zeros > with the means |
|---|---|---|---|---|---|---|---|---|
| 533000 | none | 1 of 6 | 1 (1) | 1 | 0.01 | 0.01 | 0.01 | 0.00 > 0.01 |
| 533001 | none | 2 of 6 | 0 (0) | 0 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533002 | none | 2 of 5 | 1 (1) | 1 | 0.13 | 0.13 | 0.15 | 0.00 > 0.15 |
| 533003 | none | 1 of 4 | 4 (4) | 2 | 0.03 | 0.04 | 0.05 | 0.10 > 0.05 |
| 533004 | none | 1 of 5 | 1 (1) | 1 | 0.01 | 0.01 | 0.02 | 0.00 > 0.02 |
| 533005 | none | 1 of 4 | 1 (1) | 1 | 0.01 | 0.01 | 0.01 | 0.00 > 0.01 |
| 533006 | none | 1 of 5 | 1 (1) | 0 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533007 | none | 1 of 5 | 2 (2) | 1 | 0.00 | 0.00 | 0.00 | 0.06 > 0.06 |
| 533008 | none | 2 of 4 | 3 (3) | 2 | 0.08 | 0.13 | 0.15 | 0.17 > 0.12 |
| 533009 | none | 1 of 5 | 1 (1) | 1 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533010 | none | 3 of 5 | 1 (1) | 1 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533011 | none | 2 of 6 | 0 (0) | 0 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533012 | none | 0 of 7 | 2 (2) | 0 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533013 | none | 1 of 5 | 0 (0) | 0 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533014 | none | 3 of 7 | 1 (1) | 1 | 0.13 | 0.13 | 0.15 | 0.00 > 0.15 |
| 533015 | none | 2 of 4 | 4 (4) | 4 | 0.12 | 0.12 | 0.14 | 0.00 > 0.14 |
| 533016 | none | 3 of 5 | 2 (2) | 2 | 0.02 | 0.02 | 0.02 | 0.00 > 0.02 |
| 533017 | none | 2 of 4 | 1 (1) | 1 | 0.02 | 0.02 | 0.02 | 0.00 > 0.02 |
| 533018 | none | 1 of 4 | 4 (4) | 3 | 0.14 | 0.14 | 0.16 | 0.23 > 0.32 |
| 533019 | none | 1 of 4 | 1 (1) | 1 | 0.00 | 0.00 | 0.01 | 0.00 > 0.01 |
| 533500 | TF1, 6 | 1 of 4 | 1 (1) | 1 | 0.11 | 0.11 | 0.13 | 0.00 > 0.13 |
| 533501 | TF1, 7 | 1 of 7 | 1 (1) | 0 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533502 | TF2, 7 | 1 of 5 | 4 (1) | 2 | 0.12 | 0.14 | 0.16 | 0.32 > 0.32 |
| 533503 | TF2, 4 | 1 of 4 | 2 (0) | 1 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533504 | TF3, 6 | 2 of 5 | 2 (0) | 2 | 0.02 | 0.02 | 0.02 | 0.00 > 0.02 |
| 533505 | TF3, 3 | 0 of 4 | 0 (0) | 0 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533506 | TF4, 13 | 1 of 5 | 2 (0) | 1 | 0.01 | 0.05 | 0.05 | 0.10 > 0.05 |
| 533507 | TF4, 9 | 1 of 6 | 3 (0) | 3 | 0.10 | 0.14 | 0.16 | 0.00 > 0.16 |
| 533508 | TF5, 4 | 0 of 7 | 3 (0) | 0 | 0.00 | 0.00 | 0.00 | 0.00 > 0.00 |
| 533509 | TF5, 1 | 2 of 6 | 1 (0) | 1 | 0.14 | 0.14 | 0.16 | 0.00 > 0.16 |

The five largest that are flown: 533018 `L2` (operation 12) 0.16; 533002 `D2`, 533014 `F2` and 533008 `B2` 0.15; 533015 `D2` 0.14.

## Also seen in these plans

- **Three half turns are not aimed at** (draws 533002, 533505, 533509): `U2` is the first step, before any receive. All three are flown. The table expects 0.69 degrees of twist there. Two earlier tours began like that and twisted by 0.02 (D10, s28149) and 0.39 degrees (PR3, s28168); none did in round 4.
- **How many half turns are flown:** 37 without a fault of their own, 34 of them aimed at (31 in the tours without a fault). The approved page says "the test has about 38"; that fits.
- Two tours (533007, 533009) have 22 handoffs; no tour flown so far had more than 20. None has more than 33 operations.

## Checked by a second way

1. The angles by the judge's own program (`aim_check.py`) with the means in place of the zeros; the shift of the place by a walk of its own that carries only the difference along. For all 42 angles that stay below the limit of 1.0 both give the same change, to 0.0002 degrees.
2. The older program (`unknown_carries.py --plan`) for three tours: 533018 0.14 / 0.16, 533507 0.14 / 0.16, 533014 0.13 / 0.15 (place / twist). The same.
3. The program gives round 4's known numbers again (17 of 27, 0.16, 0.21, 0.24).
4. By hand, 533014, `F2`: the carry `+x+y > -z-y` adds (0.005, -0.140, 0.046) in the hand; one handoff pair keeps 46, 89 and 84 % along the room's x, y and z; in the new hand that is (-0.039, -0.125), size 0.13; times 1.18 is 0.15.

## Not known

- Whether such a carry adds the same after a receive with an aimed angle: the three rounds used flew without aiming.
- Whether the slope holds right after such a carry. In six half turns of round 3 it explained nothing of the twist (second reading, section 3).
- "At most" means: with the means. One single carry can add a little more; the spread is up to 0.08 degrees.

**To repeat** (a few seconds): `python -B experiments/D69_g6_after_round4/scored_carries.py --steps 533018`. It writes no file, because the names of the scored tours stand in no new JSON file before the freeze.
