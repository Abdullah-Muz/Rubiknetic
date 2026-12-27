# The whole way after aiming step 3

**`INFERENCE`, 2026-12-27, post hoc, UNSCORED, offline. Not read by a second reader.** The question: how likely is it that neither known danger (twist above 2.0 deg in a half turn, false drop alarm) strikes the scored run, ten fault tours included? It is not the chance to pass G4; unknown failures are not in it.

| | Before step 3 | Now, the model | Now, what I would say |
|---|---|---|---|
| today's robot | 0.32 | 0.24 to 0.32 | **about 1 in 4 to 1 in 3** |
| aiming, drop check left | 0.48 | 0.40 to 0.59 | about 1 in 2 |
| aiming and the drop check's repair (way 4) in one practice round | 0.60 | 0.53 to 0.79 | **about 1 in 2 to 4 in 5** |

- The row "before" still held a 45 % chance that aiming does not help. Now the word is known.
- "The model": `whole_way.py` with today's twist risk 0.5 or 0.6 and the part of the squared twist that the angle takes away 0.22 (without the three largest turns) or 0.38 (all).
- **Why not simply the best number:** one of 27 aimed half turns was above the limit (2.12 deg), and the same turn was above it without the angle (2.83). With a curve fitted to the 27 aimed turns the risk that at least one of 32 goes above the limit is about 0.3, 80 % range 0.01 to 0.57; for today's robot (64 half turns, one above) about 0.6, range 0.31 to 0.84. By count alone it is 0.7 and 0.4, which says only that one event is too few for a rate.
- The ten tours were picked for half turns. Way 4 was NOT TESTED on them (P-272): no release came near an alarm.
- If today's twist risk were 0.80, the three rows would be 0.11, 0.22 to 0.40 and 0.29 to 0.55; if it were 0.15: 0.60, 0.67 to 0.68 and 0.86 to 0.89. In all these cases the order is the same.

Program `whole_way_after_step3.py`, output `results/whole_way_after_step3_2026-12-27.txt`.
