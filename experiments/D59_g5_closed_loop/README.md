# D59: planning from the camera, closed-loop scoring and monitor for G5

**DEVELOPMENT; UNSCORED; NOT IN FORCE.** 2026-12-22. Work items W-11, W-12, W-7 and W-9 of
`../D47_g5_perception/PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md`. No simulation, render, compile or replay was made.
**All readings and tours used here are made up. No result in this folder is evidence that G5 works.**

| Item | Design note | Files |
|---|---|---|
| W-11 offline planning test | `DESIGN_W11_OFFLINE_PLANNING.md` | `reading_log.py`, `planner_adapter.py`, `camera_planner.py`, `plan_worker.py`, `offline_list.py`, `offline_run.py`, `offline_verdict.py` |
| W-12 list, runner, verdict, re-scorer | `DESIGN_W12_CLOSED_LOOP.md` | `loop_trials.py`, `loop_records.py`, `loop_runner.py`, `injection_rule.py`, `record_rules.py`, `loop_verdict.py`, `loop_rescore.py`, `loop_combined.py`, `fake_loop_executor.py` |
| W-7 monitor | `DESIGN_W7_MONITOR.md` | `loop_monitor.py`, `slip_interface.py`; on paper: `SLIP_ACROSS_CARRIES.md`, `carry_counts.py` |
| W-9 sensor errors | `DESIGN_W9_SENSOR.md` | `../D47_g5_perception/sensor_noise.py` (three new fields, off), `sensor_fixture.py` |

**Revision 2 (2026-12-23)** answers the independent review `REVIEW_D59_STEP18_INDEPENDENT.md`; what changed is in `DESIGN_REVISION_2.md`. 18 of the
22 attacks of `test_review_attacks.py` are closed, 4 are open (end of this file). The earlier design notes describe revision 1 where they differ.

Run the tests in WSL, naming the files: `PYTHONPATH=src python -B -m pytest -p no:cacheprovider
experiments/D59_g5_closed_loop/tests/test_d59_*.py`. MuJoCo is blocked in every test process.

## How to use W-11 with real readings (after the renders of W-16)

1. Scoring side: `offline_list.build`, label file from the renderer, `reading_log.make` from the estimator's and `fusion.fuse`'s objects.
2. `offline_run.prepare(folder, list, labels, readings)`, then `python -B offline_run.py declare folder` and `... run folder`: main pass and three controls, each in a
   guarded process that gets only the readings folder.
3. `python -B offline_verdict.py folder`.

Before the freeze the best possible status is `LINES_PASS_NOT_A_RESULT`. The registered seeds are refused.

## Points found in the plan (it is closed; nothing was edited)

1. **View 2 and the start grasp (§2.3).** Step 2 may reorient the cube for view 2; step 3 plans "from the standard start grasp", in which arm A
   no longer is. *Decided (main session, P-214, not in force):* arm A does not go back; planning starts from the grasp it holds
   (`n+z:y-y`). Built and tested. A compiler must put the executed reorientation first (`already_done` in the plan).
2. **Every slip flag ends the tour (§2.3)**, confirmed or not. *Decided:* an OK never clears a flag. The option is removed.
3. **Slip check points (§2.3, §2.4).** `FACT`, eight committed compiled plans, `results/confirm_points.json`: of 141 check points in arm A's
   grasps where a flag can appear, 56 have no later D54 O-point in the same grasp. 8 of these are the last point of the tour. The other 48 have a
   possible "extra" point (for example the re-centring phase before the handoff), so `LoopMonitor` uses extra points while a flag is
   pending. In arm B's grasps there is one O-point each: it sets the reference, so slip there is never tested.
4. **Void (§5.3).** "More than 1 % void: cannot pass" means that one void state in S6 (60) or one void tour in S8b (36) already fails.
   The same table says a clean tour that ends for any reason only counts against H8.
5. **Sign of the white-balance error (§3.3).** "10-15 % per channel" gives no sign. A real colour-temperature error moves red and blue in
   opposite directions (`DESIGN_W9_SENSOR.md`). *Decided:* opposite directions, green fixed (`sensor_noise.colour_temperature_error`).
6. **"Named" (§4.2).** *Decided:* a wrong name counts as caught, not as recognised. The verdict gives three counts: named correctly, named
   otherwise, stopped with UNKNOWN.
7. **CF3 and H1.** While a layer stands 10° or more off, the cube has no state. A KNOWN reading at any such check point is counted as wrong
   (`PROPOSAL`, following "layers ≥ 10° off never KNOWN" in H3).
8. **No limits for CF6, CF7 and CF8 (§4.2).** Set here (`PROPOSAL`): a multiple of 90°; at least one named camera that is dead, frozen or moved by at
   least 1°; a fall of at least 20 mm.
9. **Slip across carries (§2.4):** `SLIP_ACROSS_CARRIES.md`.

## Known weaknesses

- The start belief comes from the first reading, so D54's first check (O0) compares that reading with itself. A wrong KNOWN start reading
  is not found there; only H1 and later check points can show it.
- D54 counts a partly read state that fits no single wrong turn as an abstention (SUSPECT). On a confirmed belief the next turn goes on
  (`test_known_limit_...`). The D54 option `suspect_is_contradiction` changes this; the plan leaves it off.
- The planning guard sees Python-level file access only. It is a guard against mistakes, not against hostile code.
- The exchanged-reading control works on logged readings. That the reading follows from the images must be shown by the image-level test.
- The planner ends at grasp-graph level: `NOT_COMPILED`. Compiling needs MuJoCo and can still fail for a plan that passes here.
- The re-scorer checks the turns (they solve the read state, smallest number) and the first grasp, not the whole robot plan. It has the same
  author as the verdict and reads the same record: what the record does not hold, neither can see.
- **The line `record` is stricter than the plan's text** (`PROPOSAL`): one tour with a missing check point, a used-up image, or a CONFIRM without
  letters that support it fails the stage. If D54 confirms for a reason that the logged letters do not show, the line would fail wrongly.
- The record cannot show a check point that saw something else than it logs. An executor that writes false hashes and letters is not caught.
- The slip measure is wrong after a carry (attacks C4 and C5). This needs a change of the plan.
- The record format of W-12 is a proposal. The executor of W-6 does not exist, and no real executor has written such a record.
- `LoopMonitor` is not wired into D54's `PhaseEndHook`; `run_loop` shows the order of calls the executor must follow.
- S8a and H11 (static turn and slip decisions) are not covered here; they belong to D52 (W-8).

## Open attacks of the review

| Attack | Why it is open |
|---|---|
| C4 (1 case) | A calibration error is the same in both images, so a second image confirms it. The test uses a calibration that fails S1. Only a rule for gripper moves helps |
| C5 (2 cases) | The slip measure itself is wrong after a carry, also at the plan's own calibration limit. No code in D59 can repair that; see `SLIP_ACROSS_CARRIES.md` |
| B1 (1 case) | The render guard is a file of D47 step 18, on branch `g5-perception-kickoff` |

## Test results of revision 2 (2026-12-23; WSL, `nice -n 10`, MuJoCo blocked, made-up data)

Run in parts of at most about five minutes, so there is no single run of everything.

| File | Result |
|---|---|
| `test_review_attacks.py` | 31 passed, 4 expected failures (the open attacks above) |
| `tests/test_d59_loop.py` | 90 passed |
| `tests/test_d59_offline_run.py` | 35 passed |
| `tests/test_d59_monitor.py` | 26 passed |
| `tests/test_d59_offline_planner.py`, `tests/test_d59_sensor.py`, repository `tests/test_perception_noise.py` | 60, 12 and 9 passed |

On a slow disk the offline-run tests take about 15 minutes, the others about 15 minutes together. The worker tests start one small child process.
