# G5 plan v3: programs and tests that do not fit it (2026-12-31)

v3 is a draft and not in force. Read, not run, unless it says so. No simulation, no picture. Labels as in the plan.

**Hours** are the assistant's own working time with tests, without machine time of long runs and without the second reader: `INFERENCE` from the times of our commits (d5 with its counted test: two hours; the program for R6 with two readings: one and a quarter; D59's first version of W-11: under two). The "20 to 26 days" in `S8A_PREPARATION.md` were a guess without such a basis and are probably far too long; what takes long is the machine, the second reader and the user's answers.

## 1. Does not fit

| # | Program or test | Where | What does not fit | Decision needed first? | Hours |
|---|---|---|---|---|---|
| 1 | Pausing tour (`pausing_source.py`, `pause.py`) | D63 | with aiming it would have **stopped at the start** (section 2). **Repaired on branch `g5-pausing-aim`,** switched off, not read by anybody else. The proof tour is missing | the user's yes for the proof tour | done; then 2 to 2.3 of the machine |
| 2 | List, runner, judge, second judge for standing pictures | `g5-s2-harness`, D52 | built for draft v0: other lines (H2 0.50, now 0.80), sizes (100 + 30, now 315 + 105), no second view, no sensor noise, no S1 file, one postures stand-in, no rows for refused setups, no turned or slip cells, no H10 or H11. Never ran on a real picture | Q2 for the 60 setups, Q6 for the slip cells; the rest no | 3 to 5 |
| 3 | Calibration of many setups (`step24_plan.py`, `step24_gate.py`, `step24_run.py`) | here | seeds 34736 to 34738 only; movement at most 1.5 degrees; words of R6; the drawing takes run "R2" of the old render plan. Needed: S1 itself (seeds 55970 on), the trial at 2 to 3 degrees, 60 setups | Q1, Q3; none may be pointed at S8a's range before | 2 to 2.5 |
| 4 | Render plan of step 18 (`step18_render_plan.py`) | here | names the whole block 34722 to 34739 as fresh; twelve of the 18 seeds are used. **Repaired beside it:** `dev_seeds.py` names used and free ones and refuses a used one. Left: slip pairs (R4) have no carry | Q6 for the pairs | 0.75 |
| 5 | Turned and near-solved states (W-16) | missing | nothing draws them | no | 1.5 to 2 |
| 6 | Slip test `slip.py` | here | (a) text asked for the commanded hand: **repaired today, section 3**; (b) knows no usual slide, so it flags the larger ones; the table is in D59 | Q5 for (b) | 0.5 |
| 7 | Table of usual slides (`expected_slide.py`) and its blind test | `g5-d59-rev7` | refuses every robot program but round 3's, on purpose. The choice "new table or same table" had to be written before PR4's records were opened, and was not | **yes:** Q5, and the choice in `BLIND_TEST_SLIDE_CHOICE_DRAFT.md`, before G4's first scored tour | 0.5 to 2 |
| 8 | Closed loop: list, runner, judges (D59) | `g5-d59-rev7` | written for v2.1; code list of the registered form not filled; switch for "completed" is off; does not report the tilt before a turn; words of the claim | Q5, Q6 for the switch; the rest no | 1 to 2 |
| 9 | Monitor D54 itself | `g5-s3-motion` | start belief from the declared start, exception on, no slip rule. D59 wraps it without changing it | no: use D59's | 0 |
| 10 | Recorder for the tour of W-10 | D54 `recorded.py`, G4 side | planned for s28158 of round 2. For today's robot it must store joint angles at every check point | Q4 | 1, then 3 of the machine |
| 11 | Pose program `edge_pose.fit_pose` | here | fits v3; never judged on displaced cubes; needs pictures | user's yes for pictures | 1 to 2 |
| 12 | White balance and dark corners | `g5-d59-rev7` | fits v3, stands on another branch; sign rule is O-7c | O-7c | 0.25 |
| 13 | `test_g5_prereg_docs.py` | here | did not know v3, and did not hold v2.1 fixed: **repaired today** | no | done |
| 14 | Rows G5-8, G5-13, G5-14 and those on S1 and slip in `G5_RECOMMENDATIONS_2026-12-22_v2_1.md` | here | describe v2.1. None of the 18 rows was ever entered in the log | all answers | 0.5 |
| 15 | Measurement for carries (W-21): hand poses of each kind of carry, pairs of pictures, the two lines | missing | v3 §2.4, 0.20 mm and 0.25 degrees | Q6; the user's yes for pictures | 1 to 1.5 |
| | **Sum of what is left** | | | | **about 13 to 19** |

Four branches (D52, D54, D59, D63) carry parts of G5 and were started from old versions of this one. Bringing them together is in no row above: 1 to 2 hours, and it touches no frozen file as far as read.

## 2. The pausing tour and aiming (`FACT`, checked today with the texts and stored plans, no simulation)

- All eight replacements of `pausing_source.py` still fit exactly once in today's `seq_tour.py` on `main` (blob `65a46f0d`), and taking them back gives the same file. The program refuses anyway, because its pin names round 3's file (`6d77ad2e`). That is right.
- **But a new pin alone would be wrong.** Today's tour works out all angles **once, at the start, from the whole plan** (`aim, rec["aim"] = AM.angles(ops)`):
  1. `aim.angles` does not know the operation "pause": tried on the ten plans of round 4 with a pause after the third turn, it ends every time with `KeyError: 'move'`.
  2. If a pause were only skipped, the operations that come later would get **no angle.** In the ten plans 15 of 27 aimed receives lie after the third turn.
- `PROPOSAL`: a ninth replacement that works out the angles again when a pause has given operations, over the whole list without the pauses. The angles of the operations already flown must come out the same: they do, for the plan cut after each of the 60 turns of the ten plans (tried today). `aim.py` itself needs no change.
- **G6 waits for the same tour** and had the same gap.
- **Done later on 2026-12-31** on `g5-pausing-aim`: as proposed, and a receive that is already flown stops the tour if the new rest wants another angle for it. What changed and what is not proven: `experiments/D63_pausing_tour/AIMING_2026-12-31.md` there.

## 3. Repaired today, because nothing had to be decided

| What | Where |
|---|---|
| `slip.py` asks for the pose of the hand from the joint angles, not the commanded one. Only the text changed, no line of code | `src/rubiknetic/perception/slip.py` |
| Tests: an aiming hand is no slip if its pose comes from the joint angles; the planned hand at one check point makes 1 degree that is none; the usual slide of a carry is not known to this module | `tests/test_perception_step18_slip.py` |
| Tests for v3: v2.1 unchanged, settings and hypotheses equal to v2.1, seeds, every open rule listed and either asked or marked, the numbers taken from result files | `tests/test_g5_prereg_docs.py` |
| Used and free development seeds in one place, with a test against the result files and v3 | `dev_seeds.py`, `tests/test_perception_dev_seeds.py` |

Not repaired: rows 2, 3, 5 and the rest of row 4 (more than the time left, or they wait for answers).

## 4. Tests that still have to run (2026-12-31; the laptop was on battery)

In WSL, one at a time, MuJoCo blocked. `PY=/home/fwdev/.venvs/rubiknetic/bin/python`; `BLOCK="import sys; sys.modules['mujoco'] = None; import pytest; sys.exit(pytest.main(sys.argv[1:]))"`.

| What | Command | Time |
|---|---|---|
| the pausing tour, one whole run of all 69 | `cd /mnt/c/dev/Rubiknetic_wt_pausing_aim; OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 $PY -B -c "$BLOCK" -p no:cacheprovider experiments/D63_pausing_tour/test_d63_pausing.py` | 7 to 20 minutes |
| the aiming tests in their last form, all 45 | the same with `test_d63_aim.py` | 3 to 6 minutes |
| the compiler cut out, made-up arm | the same with `test_d63_compile_ends.py` | not known |
| **with G4's planner, so only after a yes:** the strict form of the pause with planned parts | the same with `test_d63_fit.py`, then `test_review_d63_2.py`, then `test_d63_return_home.py` | not known, minutes each |
| slip test and isolation after today's text change (ran and passed at `37d64b1b`) | `cd /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff; OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 $PY -B -c "$BLOCK" -p no:cacheprovider tests/test_perception_step18_slip.py tests/test_perception_no_leaks.py` | below 1 minute |
