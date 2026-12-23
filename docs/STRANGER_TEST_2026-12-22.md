# Stranger test for G7, 2026-12-22

**Status:** G7 groundwork on branch `g7-stranger-test`. This is **not** a G7 pass, not a release and not a sign-off.
G7 asks that "a reader can reproduce claims without privileged information omitted from docs"
([`VALIDATION_PLAN.md`](VALIDATION_PLAN.md) §G7). This document records how far that holds for the public repository
today. No simulation, rendering, plan compile or replay was run. MuJoCo was blocked in every Python process.

**Labels** (as in `CLAUDE.md`): `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. Results below are `FACT` (run or read on
2026-12-22/23) unless marked.

## 1. Continuous integration on `main`

**CI is green** at `main` `49cac47`: run 51116622272, conclusion `success`, 2026-12-22 16:59 to 17:05 UTC.

| Step | Result | Time |
|---|---|---|
| All tests except the G1, G2 and G3 files | 1,833 passed, 10 skipped, 1 warning | 150 s |
| `tests/test_scored_m7.py` (G1 runner) | 34 passed, 1 deselected (`test_counts`, needs the magnet tables) | 120 s |
| `tests/test_scored_g2.py` | 59 passed, 4 skipped (robot model absent) | 2 s |
| `tests/test_g3_residual.py`, `tests/test_g3_env.py` | 5 passed, 10 skipped (no `gymnasium`; robot model absent; long simulations) | 1 s |

What green does **not** show:
- The scene tests that need the robot model never run in CI, and `rl`-group tests are skipped. No G2 or G4 trial runs.
- The verdict re-checks (`tools/verify_g1.py`, `verify_g2.py`) are not CI steps on the committed records.
- The entries marked `cancelled` in the run list come from `cancel-in-progress: true`: a later push replaced them. They
  are not failures. The commit directly before the current head (`612fa6c`) has only a cancelled run; the head contains it.
