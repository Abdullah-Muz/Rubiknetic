# D59 revision 10: the upper line holds everywhere, the robot that was really loaded, a lost cube counts

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. Answers V1 to V7 of the review of revision 9 (`REVIEW_REVISION_4_2026-12-24.md`, last part). No MuJoCo, no simulation. The slides in the table are the same numbers.

| Finding | Repair |
|---|---|
| **V1** the 4 mm line was not asked without an answer of the table | the whole way of the cube is measured first and needs no table. Over the line: slip, also for an unknown carry or a gap in the way |
| **V2** an allowed slip after two carries is named slip | accepted, on the strict side; the row says so. The review's case had not been run: with the mean slides the cube is at 3.95 mm and passes; from the largest one seen it is over |
| **V3** nobody checked the line afterwards | the record has two numbers for each check: `slip_*` beyond the usual slide and `whole_*` (record format v5). The simulator's log has both as well. Both scorers compare both, and report a cube over the line without a flag as a missed harmful slip |
| **V4** the robot check read a fixed file name | the executor says which file it loads (`robot_model`); name and hash go into the manifest (format v5) and are compared at the start and by both scorers. `layout.py` must name the same file. New in the table: `layout.py`, `signals.py`, `hold.py`, `residual_arm.py`, `fresh_run.py` and the cube's own model |
| **V5** a lost cube was left out of the blind test | it is a FAIL and is named, also if the robot's loss rule stopped the carry |
| **V6** the tool trusted its caller | robot, versions and commit from the run's manifest, programs from git, hold and fault from the record. Tried on PR3's manifest: settings agree, PR3's tours are refused because they made the table |
| **V7** the table will probably be void first | `BLIND_TEST_SLIDE.md`: two ways, chosen before any new record is opened |

**For the real executor (W-6), new duties:** `robot_model` = path of the model file it loads; `whole` beside `slip` in the simulator's log.

## `tests/test_d59_loop.py`: read, not run, not changed

Gone through line by line against all changes since revision 6. I expect no failure for a wrong reason (`INFERENCE`):

| Place | Why it holds |
|---|---|
| list of code files (`+ 5`) | counts from `R.CODE` itself |
| imports of the re-scorer | `loop_rescore.py` has no new import. **`rescore_form.py` had two that its own test in `test_d59_revision5.py` forbids (since revision 9); repaired here in the program, not in the test** |
| changed records (slip not asked for, ignored flag, wrong numbers, extra point) | each still breaks the rule it is meant for; the new fields are carried along |
| slip needed at every check but the first of a grasp | counted per grasp again, in both scorers |
| damaged frame files | entries are longer now, so the changed byte lies elsewhere; tried with the same damage on a made-up tour: found by both |
| tours planned after view 2, lost and frozen cameras, CF4 | the made-up reader has both numbers |

## Three carries in one grasp

Asked by the review: they could pass 4 mm without a fault. In 600 made-up second parts (300 from the start grasp, 300 after a second view) none has three; 39 have two (`FACT`, planner only).

## Tests

WSL, one process, MuJoCo blocked, in small groups of single cases, because the straight-cube test was still running for most of the time. No run of everything on one version.

| File | Result on this revision |
|---|---|
| `tests/test_d59_revision9.py`, `test_review_revision9.py`, `test_review_revision8.py` | 24 passed |
| `tests/test_d59_revision7.py`, `tests/test_d59_monitor.py`, `tests/test_d59_revision4.py` | all run, all passed |
| `tests/test_d59_revision5.py` | 22 of 27 run and passed. Not run: a missing witness (four cases), the order on the remote |
| `tests/test_d59_revision6.py` | 13 of 15 run and passed. Not run: a setting that got through, a remote that contradicts |
| `tests/test_d59_frozen_reader.py` | passed; 5 skipped (saved pictures not at hand) |
| `test_review_attacks.py`, `_2`, `_3` | passed; 3 strict expected failures as before (B1, C5 twice) |
| `test_review_revision4.py` | 18 of 19 run and passed. Not run: N8 |
| `test_review_revision5.py` | 18 of 20 run and passed. Not run on this revision: S4 (two cases). N6 failed once, because the review's helper had no whole slide; the helper got the new field, the demand is unchanged |
| `tests/test_d59_loop.py` | **not run** (excluded); see above |

**Still to be run when Python may start again:** the ten cases named above, then `tests/test_d59_loop.py` once.
