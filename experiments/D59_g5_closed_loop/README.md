# D59: planning from the camera, closed-loop scoring and monitor for G5

**DEVELOPMENT; UNSCORED; NOT IN FORCE.** 2026-12-22. Work items W-11, W-12, W-7 and W-9 of
`../D47_g5_perception/PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md`. No simulation, render, compile or replay was made.
**All tours used here are made up, and all readings except those of four saved step-2 scenes. No result in this folder is evidence that G5 works.**

| Item | Design note | Files |
|---|---|---|
| W-11 offline planning test | `DESIGN_W11_OFFLINE_PLANNING.md` | `reading_log.py`, `planner_adapter.py`, `camera_planner.py`, `plan_worker.py`, `offline_list.py`, `offline_run.py`, `offline_verdict.py` |
| W-12 list, runner, verdict, re-scorer | `DESIGN_W12_CLOSED_LOOP.md` | `loop_trials.py`, `loop_records.py`, `loop_runner.py`, `injection_rule.py`, `record_rules.py`, `frame_store.py`, `frozen_reader.py`, `reader_settings.json`, `witness.py`, `pushed.py`, `registered_form.py`, `registered_form.json`, `rescore_form.py`, `reread.py`, `loop_verdict.py`, `loop_rescore.py`, `loop_combined.py`, `witness.py`; tests only: `fake_loop_executor.py`, `fake_frames.py` |
| W-7 monitor | `DESIGN_W7_MONITOR.md` | `loop_monitor.py`, `slip_interface.py`; on paper: `SLIP_ACROSS_CARRIES.md`, `carry_counts.py` |
| W-9 sensor errors | `DESIGN_W9_SENSOR.md` | `../D47_g5_perception/sensor_noise.py` (three new fields, off), `sensor_fixture.py` |

**2027-01-01: connected with D63's pausing tour,** switched off, stand-ins only: `INTEGRATION_2027-01-01.md` (new files `robot_tour.py`, `tour_worker.py`, `sealed.py`, `robot_check.py`, `rescore_robot.py`; list v3, record v6, manifest v6).
Without G4's planner the tests run with `-p without_the_planner` (folder `tests` on `PYTHONPATH`).

**Revision 6 (2026-12-24)** answers its closing check (S1 to S5): git's settings cannot redirect the witness, failures of the network are bridged and logged, a stop cannot be used to choose
as far as the frames show it. See `DESIGN_REVISION_6.md`. `tests/test_d59_loop.py` has **not** been run on revisions 4 to 6.

**Revision 5 (2026-12-24)** answers the review of revision 4 (N1 to N8): a registered run is held to a pinned form (not filled yet) and its witness must stand on a remote branch
during the run; H8 counts by the plan's wording again. See `DESIGN_REVISION_5.md`, also for what stays unprotected. `tests/test_d59_loop.py` has **not** been run on revisions 4 and 5.

**Revision 4 (2026-12-24)** answers the last closure check (E1 to E7): the sensor setting and the calibration of every tour are registered and compared, times and true slip are
logged, finished records are witnessed. See `DESIGN_REVISION_4.md`, also for the changed format and for the tests. `tests/test_d59_loop.py` has **not** been run on this version.

**Revision 3 (2026-12-23)** answers the independent review and its closure check (`REVIEW_D59_STEP18_INDEPENDENT.md`); see `DESIGN_REVISION_2.md` and
`DESIGN_REVISION_3.md`. Older design notes describe revision 1 where they differ. Of the 22 + 7 attacks 25 are closed, 4 are open (below).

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
- **Stricter than the plan's text** (`PROPOSAL`): one incomplete or unsupported record makes the run INVALID, and one broken monitor rule fails the
  line `monitor`. Two further conditions for a completed clean tour are switched off since revision 5 and wait for a change of the plan (`DESIGN_REVISION_6.md`, section 4).
- **The readings are made again from frames, but the frames of tours do not exist yet.** The closed-loop tests use made-up pictures. The real reader
  ran on 4 saved step-2 scenes only, without the robot mask.
- **The robot mask matters.** With sensor noise and without the mask, each of the 4 scenes had one confident wrong letter (always white); every
  state then ended UNKNOWN. Without noise all 4 were read right. Saved in `results/noise_reading_without_mask.json`. That the missing mask is the cause was shown by
  the review (section 5): the same pictures with the mask have no wrong letter. The verdict needs the robot's geometry for each
  joint state, which today comes from MuJoCo kinematics.
- The reader itself is shared by verdict and re-scorer: it is what the plan freezes. An error in it is not found by reading again: a wrong letter only by H1, a wrong slip
  number only by the simulator's own slip in the frame file (revision 4).
- Which setting table is frozen (step-15b check), the S1 calibration and the pose reader behind the slip numbers are open.
- Only the drawn pictures of `tests/test_d59_revision4.py` carry sensor noise; the other made-up tours have none.
- A false AUDIT part (states not from the simulator) looks like a good tour. It must be tested where the executor is built (W-6).
- **The cube slides 0.7 to 1.8 mm in every carry of G4's tours.** The usual slide of each kind of carry is part of the slip reference (revision 8). The table belongs to today's model, grip and carry time and is refused for others (revision 9). The limits are then measured from another place: this needs the user's own answer (`SLIP_ACROSS_CARRIES.md`, section 10).
- The record format of W-12 is a proposal. The executor of W-6 does not exist, and no real executor has written such a record.
- `LoopMonitor` is not wired into D54's `PhaseEndHook`; `run_loop` shows the order of calls the executor must follow.
- S8a and H11 (static turn and slip decisions) are not covered here; they belong to D52 (W-8).

## Frames: storage and time (`INFERENCE` from `results/reread_measure.json`)

Measured on the stand-ins: 81 KB per clean frame (largest 92 KB; 533 KB after sensor noise), 0.21 s to add the noise to a frame, 1.4 s per reading,
1.8 s more after a turn, 1.0 s per pose for the slip number, 0.15 GB of memory. Assumed: 32 check points per tour, 8 frames each (metering and exposed).

| | Tours | Frames | Storage | Reading again, one scorer | Both scorers |
|---|---|---|---|---|---|
| S7 | 12 | 3,072 | 0.25 GB | 0.6 h | 1.1 h |
| S8b | 36 | 9,216 | 0.75 GB | 1.7 h | 3.3 h |
| S8b with all 24 replacement tours | 60 | 15,360 | 1.25-1.4 GB | 2.8 h | 5.5 h |

Times are from a loaded machine, one thread. The robot mask is not in them.

## Open attacks of the review

| Attack | Why it is open |
|---|---|
| B1 (1 case) | The render guard is a file of D47 step 18, on branch `g5-perception-kickoff` |

C4 was closed on 2026-12-24. **C5 (2 cases) is open:** it needs a stricter S1 line for carries (`SLIP_ACROSS_CARRIES.md`, section 9). `test_review_attacks_2.py` (closure check): all 7 closed.

## Test results of revision 3 (2026-12-23; WSL, `nice -n 10`, MuJoCo blocked, made-up data except the last row but one)

Run in parts of at most five minutes. Every test passed on revision 3, but some parts ran before the last small corrections (gap limit 8 -> 14,
class SUSPECT); there is no single run of everything on the final commit.

| File | Result |
|---|---|
| `test_review_attacks.py`, `test_review_attacks_2.py` | 31 passed + 4 expected failures (the open attacks above); 8 passed |
| `tests/test_d59_loop.py` | 113 passed |
| `tests/test_d59_offline_run.py` | 36 passed |
| `tests/test_d59_monitor.py` | 26 passed |
| `tests/test_d59_offline_planner.py`, `tests/test_d59_sensor.py` | 62 and 12 passed |
| `tests/test_d59_frozen_reader.py` (saved images; needs `D59_STAND_IN_IMAGES`) | 7 passed |
