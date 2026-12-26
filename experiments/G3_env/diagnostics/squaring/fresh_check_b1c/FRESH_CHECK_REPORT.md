# Fresh-seed check of B1c = pre1 (UNSCORED; P-162; 2026-12-01)

## Verdict (mechanical, rule frozen in `FROZEN.md` before any fresh seed, `51a20a9`): **HOLDS**

| Condition (P-162, FROZEN.md §5) | Result | Met |
|---|---|---|
| (i) B1c breaks 0 B0 passes | broken = 0 (of 33 B0 passes) | yes |
| (ii) B1c fixes at least half of B0's failures on the paired seeds | fixed 5 of 5 | yes |
| (iii) B1c void rate over all 140 starts ≤ B0's + 5 pp | 8.57 % vs 8.57 % (+0.00 pp) | yes |
| (iv) no guard stops or new failure modes in B1c episodes | 0 guard stops; 0 B1c failures; 0 harness or integrity errors | yes |
| (v) B1c median axial (world x) t0 offset within ±0.3 mm of B0's | −0.048 vs −0.105 mm (diff +0.057 mm) | yes |

**Integrity (`FACT`).**
- All 380 jobs ran (`missing_jobs` = []).
- After the run, `sha256sum -c sha256_frozen.txt` reports all 18 frozen files OK.
- No code or parameter was changed after FROZEN.md. No bug was found.
- The run was paused once by the user before any job finished (0/380), then restarted from job 1 with the same command.
- Compute: 10 processes, 19:37–21:34 PST.

**Evidence strength (`INFERENCE`).**
- The paired result is 38/38 vs 33/38 (5 fixed, 0 broken). The exact McNemar p is **0.0625**, just above 0.05.
- Pooled with P-159 (cage, 4 fixed / 0 broken), the start change has now fixed every B0 failure seen on fresh seeds
  (9/9) and broken none. P-159 and P-162 used different arms (cage vs B1c), so pooling them is informal.
- The start-only result is stronger: δ0 > 1.5° in 12/100 B0 starts against 1/100 B1c starts, and that one is void.

## 1. What ran (`FACT`)

- **Arms** (FROZEN.md §2):
  - **B0**: B0's own start.
  - **B1c = pre1**: the P-159 cage start, then arm A's gripper base moved by −(0.69, 0.44, −0.44) mm before the stand
    drop.
  - **Cage (P-159)**: set B only; reported, not part of the rule.
- **Set A**: seeds 50500–50539, full P-148 episodes, B0 and B1c.
- **Set B**: seeds 50600–50699, start only, B0, B1c and cage.
- **Outputs**:
  - `starts.csv`: 380 rows.
  - `paired_A.csv`: 38 paired episodes.
  - `verdict.json`: every number below.
  - Raw records are in `runs/` (committed since 2026-12-24, `e4db7f8f`; they were git-ignored before).
    With them `fresh_analyze.py` gives the same `verdict.json` in a new clone, without simulation.

## 2. Void starts (`FACT`)

| | B0 | B1c | Cage (set B only) |
|---|---|---|---|
| Set A (40) | 2 | 2 | — |
| Set B (100) | 10 | 10 | 10 |
| All | 12/140 (8.57 %) | 12/140 (8.57 %) | 10/100 |
| from stand-drop shift | 0 | 0 | 0 |
| from t0 offset > 3 mm | 3 | 3 | 2 |

- **B1c's 12 voids are the same 12 seeds as B0's.** There is no B1c-only and no B0-only void.
  - 10 are start cubie penetration during the stand settle (0.51–1.46 mm), common to every arm.
  - 50629 and 50668 are penetration plus offset in B0 and B1c. In the cage, 50629 is void from penetration only.
  - 50675 is t0 offset in both B0 and B1c (3.39 and 3.53 mm). The cage is not void there.
  - The cage has one cage-only void: 50628, at 3.72 mm.
- **Stand-drop shift.** B1c median 0.09 mm (max 0.12) against B0's 0.10 mm (max 0.27). The pre-drop re-centre adds
  nothing to this check (compare rc3 in `../offset_fix/OFFSET_FIX_REPORT.md`).

## 3. Paired episodes, set A (`FACT`)

There are 38 seeds valid in both arms. B0 passes 33/38 and B1c 38/38: fixed 5, broken 0.

| Seed | Moves | B0 δ0 | B0 per-move core rot | B0 failure | B1c δ0 | B1c per-move core rot |
|---|---|---|---|---|---|---|
| 50502 | U2 U U2 | 1.71 | 2.35, 0.82, 0.64 | move 1 `ok_core_rot` | 0.25 | 0.63, 0.34, 0.16 |
| 50513 | U U2 U' | 2.30 | 2.27, 2.13, 0.71 | moves 1, 2; total 2.50° | 0.31 | 0.16, 0.25, 0.16 |
| 50515 | U2 U U' | 2.68 | 4.22, 2.04, 1.14 | moves 1, 2; total 2.58° | 0.28 | 0.16, 0.24, 0.30 |
| 50518 | U U2 U | 1.77 | 1.37, 1.49, 0.81 | total 2.54° | 0.27 | 0.17, 0.29, 0.15 |
| 50534 | U U U' | 2.50 | 2.01, 1.54, 1.11 | move 1; total 2.06° | 0.61 | 0.65, 0.57, 0.36 |

- **Per-move maximum core rotation per episode** (38 episodes per arm):

  | | median | p95 | max |
  |---|---|---|---|
  | B0 | 0.53° | 2.28° | 4.22° |
  | B1c | 0.30° | 0.64° | 0.72° |

- Every B0 failure is core rotation. B1c has no failures, guard stops, audit violations, numerical failures or
  aborts.
- **δ0 predictor (post hoc in P-158; tested here on fresh seeds).** On the paired seeds, B0's δ0 > 1.5° at t0 separates
  its failures exactly: all 5 failures are above 1.5° and all 33 passes are at or below it. In P-159 the same rule
  caught only 2 of 4 failures.

## 4. Start-only and offset distributions (all starts per arm, `FACT`)

| | B0 (140) | B1c (140) | Cage (100) |
|---|---|---|---|
| δ0 median / p95 | 0.55° / 2.51° | 0.30° / 0.62° | 0.28° / 0.62° |
| set B δ0 > 1.5°, all / valid | 12 % / 7.8 % | 1 % / 0 % | 1 % / 0 % |
| axial t0 offset median | −0.10 mm | −0.05 mm | **+0.67 mm** |
| distance from nominal median / p95 | 1.03 / 2.30 mm | 0.99 / 2.45 mm | 1.28 / 2.47 mm |
| distance from nominal > 2.5 mm | 5 | 6 | 5 |

- The δ0 maxima (26–31°) come from void start 50668 (penetration 1.46 mm) in every arm.
- On fresh seeds, the cage reproduces its P-159 axial shift (+0.67 mm vs +0.81 mm there). B1c removes it.

## 5. What this does and does not establish

- **Established (`VALIDATED_RESULT`, UNSCORED diagnostic, within the P-162 rule).** On fresh pilot seeds, B1c:
  - holds the P-162 rule;
  - matches B0's void rate and t0 position;
  - fixes all 5 of B0's core-rotation failures without breaking any pass.
- **Not established.**
  - B1c is not a scored G2/G3 result. A G2-style re-validation needs its own pre-registration and approval (P-159,
    P-162).
  - The moves are the U family only (P-148 episodes).
  - With 38/38 paired passes, the G3 task as currently defined may leave little room for a residual RL policy over
    B1c. See the RL-room decision brief draft (`1937bc8`).
