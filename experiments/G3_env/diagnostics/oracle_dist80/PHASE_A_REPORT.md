# Oracle dist80, Phase A: gate FAILED, the run stops (FROZEN.md §3)

Run 2026-12-02 on seeds 50712–50751: B1c and B0 at dist80, 80 episodes, using only the frozen stress harness.
`sha256sum -c sha256_frozen.txt` passes for all 28 files. There were no harness errors. `oracle_driver.py --phase A`
writes `phaseA.json`.

## Result

| Arm | Valid | Void | Fail | Reachable fail | reach_rate |
|---|---|---|---|---|---|
| **B1c** | 37 | 3 (7.5 %) | 23 | 23 | **0.62** |
| B0 | 37 | 3 | 28 | 28 | 0.76 |

- **The gate fails.** The gate requires 0.10 ≤ reach_rate ≤ 0.50, and B1c's reach_rate is 23/37 = 0.62. Wilson 95 %
  is 0.46–0.76.
- **Per FROZEN.md §3:** Phases B and C do not run, no oracle evaluation was made, and the held-out seeds 50752–50791
  stay unused. The user decides the next step.
- **Voids:** 3, all from start cubie penetration (50717, 50719, 50739). They are the same seeds in both arms.
- **Paired B0 vs B1c (report only):** B1c passes where B0 fails on 5 seeds, and the reverse on 0. Exact McNemar
  p = 0.0625.

## What the failures look like (B1c, 23 failures; `FACT`)

- Every failure is "reachable" by the screening definition. None has a guard stop.
- **Maximum per-move core rotation:** median 2.24°, largest 4.61°. G2's limit is 2°.
- **Maximum per-move core slip:** median 1.25 mm, largest 5.63 mm. G2's limit is 1 mm. 3 of the 23 slip more than
  3 mm.
- **Map vs new seeds:** the map's 6/12 at 80 N was at the low end of what 80 N does. Pooled over map and new seeds,
  B1c fails 29 of 49 valid episodes at 80 N (59 %), against 0 of 12 at 40 N.

`INFERENCE`: most failures are marginal: just over G2's 2° and 1 mm limits, not gross. The region is harder than the
D1 band asks for, not different in kind.

## Options (for the user)

1. **Pre-register a lower force.** The candidate is the map's pre-listed bisection level, 57 N, between 0 % at 40 N
   and about 59 % at 80 N.
   - It needs a new baseline on new pilot seeds, with the same gate.
   - The oracle design (§4–§6) is reused unchanged.
   - Cost: about 1.5 h for the baseline before any oracle work.
   - This keeps D1 strict.
2. **Amend the gate and run the oracle at 80 N as frozen.** The oracle answers an authority question, and B1c
   failing more often does not remove the room for RL.
   - This would be a recorded deviation from a pre-registered stop rule, decided after seeing the data.
   - It needs explicit approval and a DECISION_LOG entry.
3. **Stop G3 here as a neutral comparison** (P-164 (1) spirit): B1c is robust on S and up to 40 N.
