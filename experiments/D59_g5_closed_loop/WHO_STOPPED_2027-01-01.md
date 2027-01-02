# Who stopped the robot? (R7 closed; 2027-01-01)

DEVELOPMENT; UNSCORED; switched off; stand-ins only. Branch `g5-integration-2`, on top of `g5-integration-review` (`d09d28be`). No file of G4, no threshold and no rule of the draft changed. Written by an AI assistant; read by nobody else yet.

## 1. The gap

The tour's record says which channel ended it (`end.channel`). The robot's own record says why it stopped (`safe_stop.reason`). Nobody compared the two: a stop by the robot's drop check could count as "caught by the camera" (R7 of `REVIEW_INTEGRATION_2027-01-01.md`).

## 2. Now

| The robot's reason | Channel | Name in the tour's record (`robot_stop.reason`) |
|---|---|---|
| G4's own words, one by one (`A7d: drop suspected`, `A2/I1 failed` and its two forms, `carry loss suspected`, `carry/transit start discontinuity`, `jam_stop`, `R2`, both) | robot | `drop`, `handoff_failed`, `carry_loss`, `start_discontinuity`, `jam`, `other` for R2 (`PROPOSAL`) |
| `the camera's monitor` | camera | none; the last look asked for the stop, and the state is the monitor's |
| `no plan after the pause`, and the last look asked for a stop | camera | none |
| the same without such a look; every other refusal of the pause (does not fit, failed, too late, too many, not here) | robot | `other`: our own program gave up; no camera and no signal noticed anything |
| anything else, or nothing | nobody | refused |

**Both at once:** the robot's own signal counts as the first, as the draft says (§4.2, "Every record names the channel that acted first") and the verdict already did at the same look. Then the robot's record has to hold the robot's reason; the camera may have asked for a stop too.

| Where | What happens if it does not fit |
|---|---|
| runner (`loop_runner.stop_problems`) | the tour is void at once, with the sentence in its record. So it is seen on the day, not at the verdict |
| first judge (`robot_tour.stop_problems`) | the run is INVALID |
| second judge (`rescore_robot._who`, written again) | the same |

**Duty of the executor (W-6):** when the monitor ends the tour, the robot's stop gets exactly the reason `the camera's monitor` and the monitor's word KNOWN or UNKNOWN as its state; also behind the last operation. Until the monitor sits in the robot's tour (I3) all this is shown with stand-ins only.

Also changed: no path of a computer in the reason of a void record (the records are published, too); paths in double quotes are cut as well.

## 3. The reader's repairs (R2 to R6), read

**Right, all of them.** Of the 20 tests that fail on the programs of `cde47f4a`, 13 fail by what the program does. Seven fail only because a function of the new name is not there yet (`no_paths`, `nobody_flies`, `lock`); that alone proves nothing. So each repair was taken away from the new programs: the wait at a start, the worker's lock, the question whether the runner still lives, the cut paths, the grip in each judge, the end of the sealed process. Every one makes its test fail by what the program does. One did not: the cutting of paths in the witness itself was hidden behind that of the broken tour; it has a test of its own now.

R1 was my mistake: five commits of `g5-perception-kickoff` were missing and my page said the opposite. The list of containments that I had printed did not name that branch, and I did not notice.

*Limit that stays:* a path without quotes and with a space in it is not cut whole (`no_paths`).

## 4. Tests

**The whole offline set of D59 and D63 once, from start to end** (commit `2f8305b2`; Linux copy, `nice -n 19`, MuJoCo blocked, stand-in planner, in pieces under nine minutes; the practice tours of G4 were flying beside it): 29 files, **729 passed, 2 failed, 6 skipped, 2 expected failures** (C5).

| Failed | Why | Now |
|---|---|---|
| `test_d59_monitor.py`, one case of `test_monitors_in_a_made_up_s8b_run` | it counts at which operation of a **real** plan a slip is seen; the stand-in planner makes other plans. The same before any of these changes | needs the real planner |
| `test_blind_slide_tours.py`, one case | it stood on the tour program before aiming, as seven tests of revision 9 did; the branch has today's program since the joining. Nobody had run this file after the joining | the test takes the renewed table's list of programs. The tool and both tables are unchanged. The file run again: 43 passed |

**Not run:** `test_d63_fit.py`, `test_d63_return_home.py`, `test_review_d63_2.py`, `test_d59_offline_planner.py`, `test_d59_offline_run.py` (G4's planner, not approved) and `test_d59_loop.py` (its approved run is used up; a repeat may not run beside another run of the project, and one was flying).

**W-6 itself:** `test_who_stopped.py`, 26. Each comparison taken away makes at least one of them fail; for the last look's decision that holds since its case changes nothing else. Trial merge with `main` (`a758e829`): no conflict, no frozen, controller or record file touched.
