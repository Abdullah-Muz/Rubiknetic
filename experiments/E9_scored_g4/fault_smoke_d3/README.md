# D-3: five planned-fault tours at the frozen code (round 4 version)

**Prepared 2026-12-30 on `g4-d3-round4`, from `main` `c1bdcc58`. NOT APPROVED, nothing has run: no plan is made, no tour flown.** UNSCORED. The version for rounds 2 and 3, with its long history, is in git: `git show c1bdcc58:experiments/E9_scored_g4/fault_smoke_d3/README.md`.

**What it is** (P-188 D-3 a): one tour per planned fault through the real runner, at the code to be frozen: 28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; moves of draw seed + 500000; one-layer grips (c1). The seeds were flown before on other plans (fault pilot, P-184), so these are development data. **Order** (P-290): D45 (done, P-294), freeze, D-3, scored run. **If a tour of D-3 fails, the scored test does not start; the cause is found, then the user chooses** (P-300 (5)). P-300 allows neither the freeze nor D-3.

## Files

| File | What |
|---|---|
| `RUN_CARD.md` | how it is started, step by step; the row that is needed |
| `D3_READINGS_BEFORE_RUN.md` | how each result is read and what it means; which questions are answered (1 and 6, P-300; 4 and 5, the frozen text) and which are open (2, 3, 7, 8) |
| `stand_in/compile_here.py` | made-up compiler for the dry run of `compile_plans.sh` (2027-01-01: limit for a silent compiler, own error told apart from the plan gate) |
| `LOG_ROW_DRAFT.md` | the question to the user and the two rows, ready but for freeze commit, date and answer |
| `approval.py` | the two rows that can let D-3 fly: the draft letter by letter, one of a short list of answers, and no later line about the same matter (a test tries every row of the log) |
| `frozen_check.py` | nothing frozen, no judge and no report program differs from the freeze commit; nothing that moves the robot differs from round 4's launch commit; Python, MuJoCo, NumPy and SciPy are round 4's. **Stricter than decided** (P-201 (1): the robot's paths only): question 7 of the readings page |
| `make_clone.sh`, `compile_plans.sh`, `measure_gaps.sh`, `run_smoke.sh`, `after_tours.sh`, `common.sh` | the steps. What is not named in `common.sh` is `pilot_r4/common.sh` |
| `make_trials.py`, `ready.py`, `gaps_aimed.py`, `reading.py` | list; readiness; gaps by round 4's rule; reading |
| `stand_in/` | made-up fault records for the tests; `tf5_drops.*` are cut from D45's A07 and A11 |

## What changed against the version for round 3

| Before | Now |
|---|---|
| option B (P-201 (1)): base round 2's launch commit; eight frozen files were allowed to differ | option B with round 4's launch commit `15f7ade0`, and beyond it: nothing may differ from the freeze commit named in the row |
| ran in `main`, after "PILOT_DONE" of round 2 | in a clone of its own; `main` is refused |
| no approval asked for | plans, gaps and tours each need the row |
| no gap check | round 4's: all paths, with the turned hand, 5 mm; a row of the user can accept exactly what was measured |
| `--resume` by hand | the same command; causes and limits by `pilot_r4/starts.py` |
| switches not looked at | `AIM` and `A7D_FINGERS` must be on in the source; both judges demand them in every record |

Taken over unchanged: seeds, faults, the rule for the faulted operation (P-183 D7), compiler settings, 2 GB before each tour.

**The gap programs are those of the freeze** (`experiments/D64_scored_plan_checks/gap_check.py`, which knows the turned hand and what follows it), because D-3 flies after the freeze and the same programs measure the scored plans. `gaps_aimed.py programs` compares them with the freeze commit; `gaps_aimed.py together` reads their result by round 4's rule and refuses one that is not complete or rests on another scene, other shapes, versions or planner files than those that lie there (it loads the scene once; so it runs in the folder of the measurement). `ready.py` takes `gaps.json` only if it was made by the programs that lie there and for the freeze commit of the approval row. `FACT` (test): for round 4's ten plans they give the same smallest gap at each of the 27 turned targets as round 4's two programs, to 0.005 mm.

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

`python -B -m pytest -q -p no:cacheprovider experiments/E9_scored_g4/fault_smoke_d3` (WSL, `PYTHONPATH=src` of this copy). The six `test_whole_way*` need a git that works under Linux: a clone, not a worktree made by Windows.

## What the report says that must not be misread

`FACT`, dry run: `D36_pilot_report/report.py` reads the records, but it was written for clean rounds. (1) Its kill-and-resume check says **FAIL**, because D-3 has no planned stop. (2) Its "per-op failure" rates count a planned fault stop as a failure. (3) It says "no counting rule recorded for label D3F". `reading.py` uses none of the three.

## Not proved

- `measure_gaps.sh`, `make_clone.sh` and the real `compile_plans.sh` have not run on D-3's plans, which do not exist yet. The gap programs have measured round 4's ten plans (`D64_scored_plan_checks/results/round4_gaps_2026-12-30.md`).
- Two more things no program sees: whether the user was really asked, and whether a later repair of a judge has made section 5 of the readings page wrong (its tests then fail). The two changes that P-300 brings (`Y3a`, `Y3b`) are foreseen: the kit's tests hold on `main` and, with the lines these patches change in them, on the frozen state.
- The made-up records show that everything can be **read**. How today's robot reacts to a fault is what the tours are for.
- In the faulted turn of TF3 arm B goes 11 mm deeper than planned; no gap was measured for that.

## What still names earlier rounds (list for whoever changes it; nothing here was changed)

`PROPOSAL`: write no new version of `tools/post_pr3.sh`. Its steps up to "derive" are done for round 4 by `pilot_r4/after_round.sh`, and its order (D-3, D45, freeze) is no longer the one of P-290. Mark it as finished with round 3 and use the run cards.

| Where | What is out of date | Change |
|---|---|---|
| `tools/post_pr3.sh` | `PILOT`, `LABEL`, `NAME`, `PR2_REPORT`, 70 lines in all; step `d3` calls this kit "for round 2"; step `d45` names the approval P-201, which `run_stage0.sh` refuses; the order of the steps | one line at the top: "round 3 only; after round 4 see `pilot_r4/RUN_CARD.md`, `fault_smoke_d3/RUN_CARD.md`" |
| the same, step `freeze` | base and self-check record `PR3/s28163`, patches 01, 03R, `R3_apply_freeze_patches.patch` | round of record is PR4 (P-289): launch commit `15f7ade0`, lowest tour `PR4/s28173`, results `pilot_r4/run/results`. Belongs to the branch `g4-freeze-r4` |
| `tools/post_pr3_lib.py` | `LABEL = "PR3"`; `rejudge-compare` has no label and is used here and in round 4 unchanged | stays; its name is misleading, no more |
| `docs/G4_POST_PILOT_RUNBOOK.md`, step 9 and the table before it | D-3 before the freeze, folder `smoke_d3`, `--resume`, 3 workers, 5 to 8 hours, "a finding before the freeze" | point to `RUN_CARD.md`; replace the last sentence by the rule of P-300 (5) |
| `PREREG_REV3_CANDIDATE.md` §0.15, §10 item 11; lines 521 (§2), 1470 (§9.1) and 1883 (§12 item 14) | "before the freeze", "pre-freeze"; two places to fill with D-3's result (§0.15, §10 item 11); "the same run carries the audit-hook worker" | questions 4 and 5 of the readings page; **must be settled before the freeze commit** |
| `experiments/D64_scored_plan_checks/patch_drafts/B4_d3_pin_new.patch` | sets the number of frozen paths in this kit's test | **not needed any more, leave it out:** the test names no number. The same holds for the text edit P16. The new order on `g4-freeze-r4` (`apply_r4.sh`) finds that out by itself |
| the same folder, `README.md` (order, step 3) and `NEXT_STEPS.md` | "A1 to A4 only after the D-3 tours, because D-3's start check refuses them" | no longer true: the freeze comes first, and whatever it contains is the base of the check |
| `experiments/D67_g4_round4/DESIGN_ROUND4.md` section 6 | "its early release (28143) also shows way 4 at a real drop" | it does not: way 4 waits only while arm B's fingers stand at a cube's width, and there arm B is open |
| `experiments/D28_g4_planner/analyze_faults.py`, command line | looks for `signals_<tag>.npz` and `trace_<tag>.npz`; the runner writes `<tid>.signals.npz`: called on a runner record it finds no times, and TF5 becomes "not checkable" | no change needed (frozen file): `reading.py` hands the arrays over |
| `tests/test_g4_opened_files.py` line 26 | "rides on the pre-freeze smoke runs" | question 5 |
