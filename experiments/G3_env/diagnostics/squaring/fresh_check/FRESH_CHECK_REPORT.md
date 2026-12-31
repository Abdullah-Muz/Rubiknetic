# Fresh-seed check of the cage start (UNSCORED; P-159; 2026-11-30)

## Verdict (mechanical, rule frozen in `FROZEN.md` before any fresh seed): **HOLDS**

| Condition (verbatim rule, §5 of FROZEN.md) | Result | Met |
|---|---|---|
| (i) cage breaks 0 B0 passes | broken = 0 (of 32 B0 passes) | yes |
| (ii) cage fixes at least half of the B0 failures among the paired seeds | fixed 4 of 4 | yes |
| (iii) cage void rate over all 140 starts (A+B) no more than 5 pp above B0's | 11.43 % vs 10.00 % (+1.43 pp) | yes |
| (iv) no guard stops or new failure modes in cage episodes | 0 guard stops; 0 cage failures; 0 harness or integrity errors | yes |

**Evidence strength (`INFERENCE`).** The rule holds, but the paired comparison is weak.
- Only 4 of the 36 paired fresh starts are B0 failures (11 %, against 27 % on the pilot seeds 50000–50039).
- The exact McNemar p is **0.125** (4 discordant pairs, all favouring the cage). That is not significant at 0.05.
- The stronger fresh evidence is the start-only result: δ0 > 1.5° in 17/100 B0 starts against 1/100 cage starts (and
  that one is void).

**Integrity (`FACT`).**
- All 280 jobs ran (`missing_jobs` = []).
- After the run, `sha256sum -c sha256_frozen.txt` reports every frozen file unchanged.
- No code or parameter was changed after FROZEN.md was written. No bug was found.

## 1. What ran (`FACT`)

- **Arms** (exact definitions in FROZEN.md §2):
  - **B0**: B0's own start, then B0 with zero residual through `residual_arm.run_trial`.
  - **Cage**: the same, except for arm A's commands before t0 (cage 0.30 rad, +6 mm world-y push via joint targets
    over 0.5 s, 0.2 s hold, exact return over 0.5 s, 0.2 s hold, close at 0.5 rad/s, 0.3 s hold).
- **Set A**: seeds 50100–50139, full P-148 episodes (the seed's 3 U-family moves and misalignment draw), both arms.
- **Set B**: seeds 50200–50299, start sequence only, both arms.
- **Void screening**: G3's P-148 rule for both arms (`_contact_reasons` + `_pre_t0_reasons` on the start record, or a
  harness exception). A void full episode is stopped at t0.
- **Compute**: 7 processes, 15:56–18:09 PST.
- **Outputs**:
  - `starts.csv`: 280 rows (140 starts × 2 arms): δ0, pad split, offsets, void status and reasons.
  - `paired_A.csv`: the 36 paired episodes.
  - `verdict.json`: every number below.
  - Raw records are in `runs/` (committed since 2026-12-24, `e4db7f8f`; they were git-ignored before) and logs in `logs/` (git-ignored).
    With them `fresh_analyze.py` gives the same `verdict.json` in a new clone, without simulation.

## 2. Void starts per arm (`FACT`)

| | B0 | Cage |
|---|---|---|
| Set A (40) | 3 | 4 |
| Set B (100) | 11 | 12 |
| All 140 | 14 (10.00 %) | 16 (11.43 %) |

- **Shared voids.** 14 starts are void in both arms, for the same kinds of reason: start cubie penetration > 0.5 mm,
  or the cube > 3 mm from nominal at t0. These arise during the stand settle, before either start differs.
- **Cage-only voids: 2, both from the t0 offset limit.**
  - 50127 (A): 3.07 mm.
  - 50262 (B): 3.33 mm.
  - This is the risk the squaring report predicted (§5.1 there). The cage adds about 0.8 mm of axial offset.
- **No B0-only voids.**

## 3. Paired episodes, set A (`FACT`)

36 seeds are valid in both arms.

| Seed | Moves | B0 δ0 | Cage δ0 | B0 per-move core rot | Cage per-move core rot | B0 result |
|---|---|---|---|---|---|---|
| 50103 | U2 U U | 1.08 | 0.24 | 2.01, 1.18, 0.88 | 0.13, 0.18, 0.17 | fail: move 1 U2 `ok_core_rot` |
| 50110 | U U U2 | 1.80 | 0.68 | 1.25, 1.06, 1.58 | 0.60, 0.35, 0.55 | fail: total core rotation 2.44° |
| 50112 | U' U2 U' | 2.85 | 0.61 | 2.51, 2.89, 0.91 | 0.67, 1.05, 0.59 | fail: moves 1 and 2 `ok_core_rot` |
| 50133 | U' U2 U | 1.14 | 0.29 | 1.40, 2.50, 1.11 | 0.15, 0.34, 0.32 | fail: move 2 U2 `ok_core_rot` |

- **Pass counts.** B0 32/36, cage 36/36. Fixed 4, broken 0; exact McNemar p = 0.125.
- **Failure modes.** Every B0 failure is core rotation; the cage has no failures.
- **Per-move maximum core rotation per episode** (36 episodes per arm):

  | | median | p95 | max |
  |---|---|---|---|
  | B0 | 0.46° | 2.13° | 2.89° |
  | Cage | 0.28° | 0.99° | 1.29° |

- **No new failure modes in the cage episodes:**
  - no guard (F/T or stall) stop;
  - no audit violation, numerical failure or abort;
  - every per-move `ok_*` flag passes in all 36 cage episodes.

## 4. δ0 and pad split at t0 (`FACT`)

- **Set B, fraction of starts with δ0 > 1.5°:**

  | | All 100 starts | Valid starts |
  |---|---|---|
  | B0 | 17 % | 15 of 89 (16.9 %) |
  | Cage | 1 % (one void start) | 0 of 88 |

- **All valid starts (A+B):**
  - B0 δ0 max 5.75°, with 18 of 126 above 1.5°.
  - Cage δ0 max 0.75°, with 0 of 124 above 1.5°.
  - Over all 140 starts, including voids, the median δ0 is 0.47° (B0) vs 0.29° (cage), and the p95 is 2.22° vs 0.66°.
- **Pad split** (largest single-row share per pad; 1.0 = diagonal grip). Over all 140 starts the p95 is 0.99 (B0) vs
  0.62 (cage).
- **The post-hoc δ0 > 1.5° predictor on the fresh paired set** (`FACT`; tests the RCA's post-hoc threshold):
  - It flags 2 of the 4 B0 failures (50110, 50112), with 1 false alarm (50138: δ0 1.83°, B0 passes with 1.44°).
  - It misses 2 failures with δ0 of 1.08° and 1.14° (50103, 50133). Both failures came on U2 moves, where the
    kinematic lever is 2δ0.
  - `INFERENCE`: on fresh seeds, a fixed 1.5° threshold is a weaker classifier than it looked post hoc (9/9 with 2
    false alarms). The underlying relation (rotation grows with δ0 and the turn angle) is consistent with these four
    cases, but it was not refitted here.

## 5. t0 offset and margin to G2's 3 mm limit (`FACT`)

G2's limit applies to the offset norm.

| | B0 | Cage |
|---|---|---|
| Valid starts, max norm | 2.48 mm (margin 0.52 mm) | 2.80 mm (margin 0.20 mm) |
| Valid starts above 2.5 mm | 0 / 126 | 8 / 124 |
| All 140 starts, norm median / p95 | 1.16 / 2.38 mm | 1.50 / 2.81 mm |
| All 140 starts, axial median / p95 | 0.02 / 1.67 mm | 0.81 / 2.50 mm |
| All 140 starts, axial max | 2.69 mm | 3.45 mm |
| Valid starts, axial median / p95 / max | 0.06 / 1.59 / 2.31 mm | 0.79 / 2.33 / 2.63 mm |

Axial = along the cube's U axis, toward arm B.

`INFERENCE`: the cage shifts the cube about 0.8 mm axially toward arm B. That turns 2 of 140 starts void and leaves 8
valid cage starts within 0.5 mm of the limit.

## 6. Reading and next steps

- **`INFERENCE`.** On fresh seeds the cage start:
  - removes the diagonal grip and the large-δ0 starts (0 of 124 valid starts above 1.5°);
  - fixed all 4 fresh B0 failures and broke no B0 pass, with lower per-move core rotation throughout;
  - costs +1.4 pp of void starts, all from the t0 offset limit.

  The frozen rule holds. With only 4 discordant pairs, this is consistent with the pilot result but is not, on its
  own, statistically conclusive.
- **`PROPOSAL`** (needs the user's decision; P-158 requires separate approval, G2-style re-validation and a fresh
  comparison before any B1):
  1. Reduce the axial offset before adopting the cage as a B1 start, e.g. a calibrated axial correction of arm A on
     the return, or a shallower push. This should be done on dev seeds, with a new freeze.
  2. If more statistical power is wanted, use a larger paired set: about 4 discordant pairs per 40 seeds at the fresh
     B0 failure rate.
  3. Refit or drop the fixed δ0 > 1.5° threshold as a failure predictor.
