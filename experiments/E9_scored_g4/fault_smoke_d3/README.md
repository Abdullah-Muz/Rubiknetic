# D-3: five planned-fault tours at the frozen code (round 4 version)

**Prepared 2026-12-30 on `g4-d3-round4`, from `main` `c1bdcc58`. NOT APPROVED, nothing has run: no plan is made, no tour flown.** UNSCORED. The version for rounds 2 and 3, with its long history, is in git: `git show c1bdcc58:experiments/E9_scored_g4/fault_smoke_d3/README.md`.

**What it is** (P-188 D-3 a): one tour per planned fault through the real runner, at the code to be frozen: 28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; moves of draw seed + 500000; one-layer grips (c1). The seeds were flown before on other plans (fault pilot, P-184), so these are development data. **Order** (P-290): D45 (done, P-294), freeze, D-3, scored run.

## Files

| File | What |
|---|---|
| `RUN_CARD.md` | how it is started, step by step; the row that is needed |
| `D3_READINGS_BEFORE_RUN.md` | how each result is read and what it means; six open questions for the user |
| `approval.py` | refuses every row that is not the user's plain yes to D-3 (a test tries every row of the log) |
| `frozen_check.py` | nothing frozen differs from the freeze commit; nothing that moves the robot differs from round 4's launch commit |
| `make_clone.sh`, `compile_plans.sh`, `measure_gaps.sh`, `run_smoke.sh`, `after_tours.sh`, `common.sh` | the steps. What is not named in `common.sh` is `pilot_r4/common.sh` |
| `make_trials.py`, `ready.py`, `gaps_aimed.py`, `reading.py` | list; readiness; gaps by round 4's programs; reading |
| `stand_in/` | made-up fault records for the tests; `tf5_drops.*` are cut from D45's A07 and A11 |

## What changed against the version for round 3

| Before | Now |
|---|---|
| base: round 2's launch commit; eight frozen files were allowed to differ | the freeze commit named in the row, nothing may differ; and round 4's launch commit `15f7ade0` for the robot |
| ran in `main`, after "PILOT_DONE" of round 2 | in a clone of its own; `main` is refused |
| no approval asked for | plans, gaps and tours each need the row |
| no gap check | round 4's: all paths, with the turned hand, 5 mm |
| `--resume` by hand | the same command; causes and limits by `pilot_r4/starts.py` |
| switches not looked at | `AIM` and `A7D_FINGERS` must be on in the source; both judges demand them in every record |

Taken over unchanged: seeds, faults, the rule for the faulted operation (P-183 D7), compiler settings, 2 GB before each tour.

**The gap programs come from round 4's launch commit, not from the checkout** (`gaps_aimed.py tools`): `gap_check.py` is being changed for the freeze (it learns the angle), and round 4's two halves only fit together in that version. If the freeze's own `gap_check.py` is to be used instead, `measure_gaps.sh` has to be changed.

## Hours

`FACT`, round 4 (`run/results`, `wall_s` of the records, beside other work): ten whole tours 19.7 hours of computing (1.8 to 2.1 each); from first start to end 23.7, because the laptop slept. `INFERENCE`, from where the faulted operation lies in those ten plans:

| | Mean | Range |
|---|---|---|
| TF1, whole tour and one more try | 2.0 | 1.8 to 2.2 |
| TF2, TF5: to the first handoff to arm B after the first turn | 0.4 each | 0.2 to 0.5 |
| TF3, TF4: to the second turn | 0.7 each | 0.5 to 1.0 |
| **Five tours** | **4.2** | **3.1 to 5.2; up to 8 on a busy laptop** (round 3's slowest tours took 3.6 instead of 2 hours) |
| Plans (round 4: 751 s each, one process), gaps | 1.0 + 0.3 | |

The old estimate was 5 to 8 hours. `plan_summary.json` gives the hours for the real plans.

## Tests

`python -B -m pytest -q -p no:cacheprovider experiments/E9_scored_g4/fault_smoke_d3` (WSL, `PYTHONPATH=src` of this copy). The five `test_whole_way*` need a git that works under Linux: a clone, not a worktree made by Windows.

## Not proved

- `measure_gaps.sh`, `make_clone.sh` and the real `compile_plans.sh` have not run; their programs are round 4's, which have.
- The made-up records show that everything can be **read**. How today's robot reacts to a fault is what the tours are for.
- In the faulted turn of TF3 arm B goes 11 mm deeper than planned; no gap was measured for that.
