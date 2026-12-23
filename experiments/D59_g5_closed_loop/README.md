# D59: planning from the camera, closed-loop scoring and monitor for G5

**DEVELOPMENT; UNSCORED; NOT IN FORCE.** 2026-12-22. Work items W-11, W-12, W-7 and W-9 of
`../D47_g5_perception/PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md`. No simulation, render, compile or replay was made.
**All readings and tours used here are made up. No result in this folder is evidence that G5 works.**

| Item | Design note | Files |
|---|---|---|
| W-11 offline planning test | `DESIGN_W11_OFFLINE_PLANNING.md` | `reading_log.py`, `planner_adapter.py`, `camera_planner.py`, `plan_worker.py`, `offline_list.py`, `offline_run.py`, `offline_verdict.py` |
| W-12 list, runner, verdict, re-scorer | `DESIGN_W12_CLOSED_LOOP.md` | `loop_trials.py`, `loop_records.py`, `loop_runner.py`, `injection_rule.py`, `loop_verdict.py`, `loop_rescore.py`, `loop_combined.py`, `fake_loop_executor.py` |
| W-7 monitor | `DESIGN_W7_MONITOR.md` | `loop_monitor.py`, `slip_interface.py` |
| W-9 sensor errors | `DESIGN_W9_SENSOR.md` | `../D47_g5_perception/sensor_noise.py` (three new fields, off), `sensor_fixture.py` |

Run the tests in WSL, naming the files: `PYTHONPATH=src python -B -m pytest -p no:cacheprovider
experiments/D59_g5_closed_loop/tests/test_d59_*.py`. MuJoCo is blocked in every test process.

## How to use W-11 with real readings (after the renders of W-16)

1. Scoring side: `offline_list.build`, label file from the renderer, `reading_log.make` from the estimator's and `fusion.fuse`'s objects.
2. `offline_run.prepare(folder, list, labels, readings)`, then `python -B offline_run.py folder`: main pass and three controls, each in a
   guarded process that gets only the readings folder.
3. `python -B offline_verdict.py folder`.

Before the freeze the best possible status is `LINES_PASS_NOT_A_RESULT`. The registered seeds are refused.

## Points found in the plan (it is closed; nothing was edited)

1. **View 2 and the start grasp (§2.3).** Step 2 may reorient the cube for view 2; step 3 plans "from the standard start grasp". After the
   reorientation arm A is not in that grasp. The plan does not say how it gets back.
   `INFERENCE` from the committed edge lists (not run through the planner): the only allowed reorientation from the start grasp
   `n-x:y+y` goes to `n+z:y-y` (rank 2), and no allowed reorientation leaves `n+z:y-y`. The way back needs handoffs, at least two. Every
   plan here starts from the standard grasp, also when the fused reading was used.
2. **Every slip flag ends the tour (§2.3).** "Confirmed ... or the tour ends in SAFE_STOP" gives a stop in both cases. One false flag costs a
   clean tour. Built that way; `ok_clears_flag` (off) is the alternative.
3. **Slip check points (§2.3, §2.4).** `FACT`, eight committed compiled plans, `results/confirm_points.json`: of 141 check points in arm A's
   grasps where a flag can appear, 56 have no later D54 O-point in the same grasp. 8 of these are the last point of the tour. The other 48 have a
   possible "extra" point (for example the re-centring phase before the handoff), so `LoopMonitor` uses extra points while a flag is
   pending. In arm B's grasps there is one O-point each: it sets the reference, so slip there is never tested.
4. **Void (§5.3).** "More than 1 % void: cannot pass" means that one void state in S6 (60) or one void tour in S8b (36) already fails.
   The same table says a clean tour that ends for any reason only counts against H8.
5. **Sign of the white-balance error (§3.3).** "10-15 % per channel" gives no sign. A real colour-temperature error moves red and blue in
   opposite directions (`DESIGN_W9_SENSOR.md`).
6. **"Named" (§4.2).** The plan does not say whether a wrong name counts as recognised. Any named stop counts as caught here; the verdict
   also reports `named_as_injected`.
7. **CF3 and H1.** While a layer stands between two positions the cube has no state. A KNOWN reading at that check point is counted as wrong
   (`PROPOSAL`, following "layers ≥ 10° off never KNOWN" in H3).

## Known weaknesses

- The start belief comes from the first reading, so D54's first check (O0) compares that reading with itself. A wrong KNOWN start reading
  is not found there; only H1 and later check points can show it.
- D54 counts a partly read state that fits no single wrong turn as an abstention (SUSPECT). On a confirmed belief the next turn goes on
  (`test_known_limit_...`). The D54 option `suspect_is_contradiction` changes this; the plan leaves it off.
- The planning guard sees Python-level file access only. It is a guard against mistakes, not against hostile code.
- The exchanged-reading control works on logged readings. That the reading follows from the images must be shown by the image-level test.
- The planner ends at grasp-graph level: `NOT_COMPILED`. Compiling needs MuJoCo and can still fail for a plan that passes here.
- The re-scorer checks the turns (they solve the read state, smallest number), not the robot plan. It has the same author as the verdict.
- The record format of W-12 is a proposal. The executor of W-6 does not exist, and no real executor has written such a record.
- `LoopMonitor` is not wired into D54's `PhaseEndHook`; `run_loop` shows the order of calls the executor must follow.
- S8a and H11 (static turn and slip decisions) are not covered here; they belong to D52 (W-8).

## Test results (2026-12-23; WSL, MuJoCo blocked, made-up data)

| File | Result | State |
|---|---|---|
| `test_d59_offline_planner.py` + `test_d59_offline_run.py` | first full run 76 passed, 1 failed (the commit message of `404eb3dc` says 77 passed; that is wrong) | after the fix of the "exchanged" line 16 selected tests of `test_d59_offline_run.py` passed. The other tests of that file were **not** run again with the fixed line |
| `test_d59_monitor.py` + `test_d59_sensor.py` + `tests/test_perception_noise.py` | 42 passed | current code |
| `test_d59_loop.py` | full run 64 passed, 3 failed; the 3 were wrong expectations in one test about the fake monitor | **the current version of the file is UNTESTED.** Changed since that run: those expectations, CF6 injected at set-up, the check of CONFIRMED against the last reading (with one new test). The re-run did not start: less than 4 GB of memory was free, then a stop for all new processes |

The current W-12 code did run in the three S8b tests of `test_d59_monitor.py`: the D54 monitor passes the lines, both dummies fail, and verdict and
re-scorer agree. The first command to run when the machine is free:
`PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider experiments/D59_g5_closed_loop/tests/test_d59_loop.py experiments/D59_g5_closed_loop/tests/test_d59_offline_run.py`
(about 15 minutes each on a quiet machine, 30 or more on a busy one).
