# The whole way after aiming step 3

**`INFERENCE`, 2026-12-27, post hoc, UNSCORED, offline. Version 2, corrected after the second reading (`docs/REVIEW_RESULTS_2026-12-27.md`, `30384ac5` on `g4-decision-audit`): version 1 was too kind in all three rows.** The question: how likely is it that neither known danger (twist above 2.0 deg in a half turn, false drop alarm) strikes, ten fault tours included? It is not the chance to pass G4; unknown failures are not in it.

| | Version 1 (too kind) | **Now** (the second reader's reckoning) | 8 of 10 cases lie between |
|---|---|---|---|
| today's robot | 1 in 4 to 1 in 3 | **about 1 in 5** | 1 in 11 and 1 in 2 |
| aiming, drop check left | about 1 in 2 | **about 2 in 5** | 1 in 8 and 3 in 5 |
| aiming and way 4, in one practice round | 1 in 2 to 4 in 5 | **about 1 in 2** | 1 in 5 and 4 in 5 |

In the two lower rows the practice round and the scored run both have to go well. **The practice round itself fails in about 1 of 6 cases by the curve, in 1 of 2 by count alone.**

**What was wrong in version 1:**
1. It took a twist risk of 0.5 to 0.6 for today's robot, although its own fit says 0.64 (range 0.31 to 0.84).
2. It let today's robot fly the scored run after a failed practice round. `DROP_CHECK_PLAN_V2.md` calls that too kind.
3. It did not say that the practice round may fail.
4. The gain from way 4 is an assumption that was never tested; the ten tours could not test it (P-272). If their quiet releases are counted in, way 4 gains less.

**What stands:** the direction. In the second reader's draws both changes together beat today's robot in about 19 of 20 cases, aiming alone in about 17 of 20. Beside it belong the costs: about 34 to 38 machine-hours, a new base round instead of PR3, a changed claim; and in the new tours the angle brought no half turn from above the limit to below it.

Version 1's program and output stay as they are (`whole_way_after_step3.py`, `results/whole_way_after_step3_2026-12-27.txt`); the version 1 text is in `becf00fb`.
