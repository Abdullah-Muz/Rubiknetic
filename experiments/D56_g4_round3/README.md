# D56: helpers for the G4 round-3 proposal (UNSCORED; PROPOSAL support; nothing applied)

> **Status note (2026-12-22, docs-status-sync):** "nothing applied" is out of date: P-212 (3) applied `patches/B01_c1_only_scoring_v2.patch` on `main` (`1c72db6`) with the two kit excludes. Kept as written.

Feeds `docs/G4_ROUND3_PROPOSAL_DRAFT.md`. No MuJoCo simulation, replay, compile, planner search or rendering ran.
No frozen file, decision-log row or file under `pilot_r2/` was edited.

| File | What it is |
|---|---|
| `patches/B01_c1_only_scoring.patch` | variant B3 (c1 holds only): `scored_list.py`, `criteria.py`, their tests, a new `pilot_r3/make_trials.py` and its test. **Not applied.** LF. Validated only in a throwaway copy on the WSL disk (proposal §B(b)) |
| `patches/B01_c1_only_scoring_v2.patch` | **revision 2** of B01 (review m1, m2, and the verdict-test fixture): the same 6 files plus `tests/test_g4_verdict.py` and `fault_smoke_d3/test_fault_smoke_d3.py` (8 files, see the proposal §B(b)); `criteria.hold_counts` makes the `per_hold` report iterate `SCORED_HOLDS` (other holds shown, never hidden); `pilot_r3/make_trials.py` accepts only the P-208 (2) block 28163-28172, whole block unless `--partial`; `tests/test_g4_verdict.py` fixtures made c1-only for scored lists and the D-3 test's assertion about the old parity rule (with v1, 14 of the verdict file's 55 tests fail, run; the D-3 assertion reads the constant v1 changes, so it fails under v1 too, by inspection; v1's validation ran neither file). **Not applied.** v1 is kept unchanged |
| `b_paths_check.py` | static check of what B3 changes: patch paths against `run.py` FROZEN_PATHS and the controller list; no hold vocabulary in the planner; seq_tour's uses of `hold`; every committed compiled plan (dev, D10, PR2) stores its depth-dependent compile results for both depths and has no hold field. Writes `results/b_paths_check.json` |
| `pass_probability.py` | pilot pass probabilities (10 / 20 tours, at most 0-2 failures) at per-tour rates from PR2, the one-sided 95 % Clopper-Pearson lower bound a pass gives, and P(30 of 30). Revision 2: each cell rounded once; the c1 5/5 bound labelled two-sided (0.478) with the one-sided 0.549 added; c1-data predictive probabilities (review M1). Writes `results/pass_probability.json` |
| `test_d56.py` | tests of both scripts (synthetic inputs plus the static repository checks) |

The planner dry run first asked for (c1-only receives) was replaced by `b_paths_check.py`: the D28 planner has no hold
input, so a c1-only planner is the current planner (FACT, code; the G6 lane found the same on its development draws,
branch `g6-offline-tools` `fcff316`, `experiments/D49_g6_offline/C1_ONLY_PLANNING_STUDY.md`, not duplicated here).

Commands (WSL, worktree root; one process each, standard library only):

```
OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B experiments/D56_g4_round3/b_paths_check.py
OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B experiments/D56_g4_round3/pass_probability.py
OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B -m pytest -p no:cacheprovider experiments/D56_g4_round3/test_d56.py
```
