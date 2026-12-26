# B1c stress map: report (UNSCORED; P-164)

Run 2026-12-01/02 under `FROZEN.md` (commit `ecd6d88`). All 168 jobs finished, with no harness errors and no audit
violations. `sha256sum -c sha256_frozen.txt` passes for all 20 files after the run. The analysis is
`stress_analyze.py`, unchanged; its outputs are `cells.csv`, `episodes.csv` and `map.json`. The per-episode JSON in
`runs/` was not tracked when this was written, the same as for P-162; the records are committed since 2026-12-24 (`e4db7f8f`).

## Verdict (mechanical, FROZEN.md §4)

**`REGION SELECTED: dist80`.** It is the only qualifying cell, so rule 3 (bisection) does not apply.

The G3 region is therefore the P-148 distribution S with one 80 N, 0.2 s half-sine force pulse on arm A's gripper base
in every move, during arm B's roll. Direction and onset are as in FROZEN.md §3.

## Table (B1c decides; B0 reported)

| Cell | B1c valid | B1c fail | B1c reach_rate (Wilson 95 %) | B0 valid | B0 fail |
|---|---|---|---|---|---|
| dist10 | 12 | 0 | 0.00 (0.00–0.24) | 12 | 4 |
| dist20 | 12 | 0 | 0.00 (0.00–0.24) | 12 | 4 |
| dist40 | 12 | 0 | 0.00 (0.00–0.24) | 12 | 5 |
| **dist80** | 12 | **6** | **0.50 (0.25–0.75)** | 12 | 8 |
| dist160 | 12 | 12 | 0.83 (0.55–0.95) | 12 | 12 |
| mis7 | 4 (8 void) | 0 | 0.00 | 3 (9 void) | 3 |
| mis8 | 2 (10 void) | 0 | 0.00 | 1 (11 void) | 0 |

- At dist80, every B1c failure is "reachable" by the screening definition. Two of them include a per-move core slip
  above 3 mm.
- At dist160, 2 of 12 B1c failures are not reachable (an incomplete episode, a guard stop), and 6 of 10 reachable ones
  slip more than 3 mm.

## What the numbers say

`FACT` unless marked otherwise.

1. **The selection sits exactly on the band edge.** The reach_rate is 6/12 = 0.50, and FROZEN.md §4 includes 0.50.
   The Wilson interval (0.25–0.75) is wide, so on new seeds B1c's dist80 failure rate could be either inside or above
   the 10–50 % band. The authority-oracle pre-registration should measure B1c's failure rate on its own seeds first.
2. **B1c degrades with force; B0 does not depend on it below 80 N.**
   - B1c is 36/36 clean up to 40 N, then 6/12 at 80 N and 12/12 failing at 160 N.
   - B0 fails a flat 4–5 of 12 from 10 to 40 N. `INFERENCE`: this is its known t0 cube tilt, not the push.
3. **dist80 failures are marginal, not gross.**
   - Per-move core rotation is at most 1.3–3.1°, and per-move core slip at most 1.0–4.3 mm.
   - Every failing B1c seed (50701, 02, 03, 05, 08, 10) also fails under B0. B0 additionally fails 50700 and 50706.
   - `INFERENCE`: the push makes the cube shift and rotate in arm A's grip during the roll, just past G2's limits.
     Arm B could plausibly correct this by changing its roll (timing, force, or holding back during the pulse), but
     that is exactly what the CMA-ES authority oracle (P-164 (2)) must show before any training.
4. **The misalignment axis is closed.**
   - Above P-148's 6° bound, most starts are void from cubie penetration: B1c is void in 8/12 at 7° and 10/12 at 8°,
     with penetration from 0.56 to 2.0 mm.
   - The few valid B1c starts all pass.
   - Misalignment beyond 6° is therefore not a usable stress axis with this start sequence, and it is not bisected.
5. **dist160 is out of scope for G3.** It has gross slips of up to 15 mm, final-state mismatches and guard stops. It
   stays as a reported cell only.

## Next (P-164, needs approval)

- **CMA-ES authority oracle on dist80,** with its own pre-registration (FROZEN.md before any seed). It needs **new
  pilot seeds**. The free blocks are 50540–50599 and 50712–50999; the map seeds 50700–50711 are not reused.
- **Re-validation of B1c.** It stays drafted in parallel (`PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md`).
