# Oracle dist57, Phase A: gate FAILED (low side), the run stops (FROZEN.md, via ../oracle_dist80/FROZEN.md §3)

Run 2026-12-02 on seeds 50792–50831: B1c and B0 at dist57, 80 episodes, frozen stress harness. `sha256sum -c` passes
for all 28 files. There were no harness errors. `oracle_driver.py --phase A` writes `phaseA.json`.

| Arm | Valid | Void | Fail | Reachable fail | reach_rate |
|---|---|---|---|---|---|
| **B1c** | 32 | 8 (20 %) | 3 | 3 | **0.094** |
| B0 | 33 | 7 | 6 | 6 | 0.18 |

- **The gate fails.** The gate requires 0.10 ≤ reach_rate ≤ 0.50, and B1c's reach_rate is 3/32 = 0.094. Wilson 95 %
  is 0.03–0.24.
- **Consequence:** Phases B and C do not run, no oracle evaluation was made, and 50832–50871 stay unused.
- **Paired B0 vs B1c (report only):** B1c passes where B0 fails on 3 seeds, the reverse on 0. Exact McNemar
  p = 0.25.

**B1c's failures (`FACT`):** all three are core rotation only, just over G2's 2° limit, with no slip failure.

| Seed | Peak core rotation | Peak slip |
|---|---|---|
| 50793 | 2.44° | 0.75 mm |
| 50806 | 2.09° | 0.34 mm |
| 50824 | 2.18° | 0.61 mm |

**Voids:** 8 of 40, the same seeds in both arms except one. 7 are start cubie penetration and 1 is "cube 3.12 mm
from nominal at t0". All are decided before t0, so the force does not affect them. The void rate is within the 25 %
limit.

## What the two gates together show (`FACT` / `INFERENCE`)

B1c failure rate by force:

| Force | B1c failures | Rate | Source |
|---|---|---|---|
| 40 N | 0/12 | 0 % | stress map |
| 57 N | 3/32 | 9 % | this run |
| 80 N | 29/49 | 59 % | map + oracle_dist80 Phase A |

- `INFERENCE`: the transition is steep. The 10–50 % band lies somewhere around 60–75 N, which is narrow.
- Both gates missed narrowly, on opposite sides: 0.094 against 0.10 here, and 0.62 against 0.50 at 80 N.
- Hunting for the band with a third level on new seeds is possible, but each try costs about 2 h and 40–80 seeds,
  and adds another post-data choice.

## Options (for the user)

1. **Run the oracle at 80 N** on the already-measured Phase A failures (seeds 50712–50751; 23 failures, the first 8
   searched), with the frozen oracle_dist80 design and code unchanged. This amends that file's upper gate, after the
   data, as a recorded deviation.
   - Rationale (`INFERENCE`): the band's upper limit exists to keep failures within arm B's reach. The oracle tests
     exactly that.
   - A 59 % baseline failure rate leaves more room for an RL gain, not less.
   - The 80 N failures are mostly marginal (median 2.24° and 1.25 mm).
   - No new seeds are needed for Phase B. The 80 N held-out seeds 50752–50791 remain for Phase C.
2. **A third level (about 67 N)** on new seeds, with the same gate. It keeps D1 strict, but it may miss again.
3. **Stop G3 as a neutral comparison:** B1c is robust on S and up to about 57 N, and fails mostly marginally above
   that.
