# D59 and D63 together: judge and runner of G5 use the pausing tour (2027-01-01)

DEVELOPMENT; UNSCORED; NOT IN FORCE; **switched off** (`pausing_source.ENABLED = False`; the world "real" of `tour_worker.py` is refused before MuJoCo is imported). Branch `g5-integration`. No simulation, **not G4's planner and not its compiler**, no picture. No frozen file, no controller file, no rule or threshold of the G5 draft was changed. Written by an AI assistant; read by another one on the same day (`REVIEW_INTEGRATION_2027-01-01.md`: seven faults, six repaired on `g5-integration-review`; where the two pages differ, the review counts). Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## 1. What is connected

| Part | What it does | File |
|---|---|---|
| the tour in its own process | calls D63's `keep.tour` with a new `Pause`; questions and answers go over two pipes | `tour_worker.py` |
| the runner's side | starts it, answers its pauses, ends it gently, keeps and names what it leaves | `robot_tour.py`, `loop_runner.py` |
| reader, solver, planner | one sealed process that gets the pictures and nothing else | `sealed.py` |
| witness | new line `pause`; `kept` in the lines `record` and `stopped` | `witness.py`, `pushed.py` |
| first judge | calls D63's `paused_aim_check.problems`; compares the robot's record with the tour's own, the list and the witness | `robot_check.py`, `loop_verdict.py` |
| second judge | the same questions written again; the angles with the robot's `aim.py` instead of the judge's `aim_check.py` | `rescore_robot.py`, `loop_rescore.py`, `rescore_form.py` |
| list | every tour names the plan file of its hidden part with its SHA-256 (schema v3); registered lists must | `loop_trials.py` |

Formats: list v3, record v6 (`robot`, `kept`), manifest v6. Beside the run folder: `_plans`, `_tours`, `_kept`. All three hold the hidden turns.

**A tour without a passed check of its angles is not judged good:** a clean tour is then "not completed", a tour with a fault "missed". For the clean tour this follows from the draft (G4's criteria for a clean tour, §2.3 (5)). **For the tour with a fault it is a `PROPOSAL`:** the draft does not say it.

## 2. Every duty and the test that holds it

Tests: `tests/test_integration_g5.py`. "Taken away": the duty was removed from the program and the test run again; it has to fail. Result: section 4.

| Duty (D63 `REPAIRS_2027-01-01.md`, section 4) | How | Test (`test_...`) |
|---|---|---|
| 1 `keep.tour` in place of `scored_tour` | `tour_worker.fly` | `a_tour_that_breaks_leaves_its_parts_...` |
| 2 folder beside the run | `Place.kept`; the worker refuses one inside | `a_folder_inside_the_run_is_refused` |
| 3 only the small dictionary | `robot_tour.short`; the folder's name, no path | `a_tour_that_breaks_...` |
| 4 in record and witness line, compared before every start and verdict; an unnamed folder is a finding | `kept_problems` | `what_was_kept_is_compared_...` (4 cases) |
| 5 also for no memory and no disk; next number | line `stopped`; `_2` | `no_memory_or_no_disk_...` |
| 6 `not_saved` is a fault of its own | named in record, line and verdict, **and the run stops**: somebody has to look | `parts_that_could_not_be_saved_...` |
| 7 never a safe stop or a result, never repeated silently | void record | `a_tour_that_breaks_...` |
| 8 no handler of its own; 30 s before a hard kill | `robot_tour.end`. Also: the worker gets a SIGTERM if the runner dies, and the next start names its folder (line marked late) | `ctrl_c_...`, `a_worker_that_somebody_ends_...`, `if_the_runner_dies_...` |
| 9 hidden turns | `sealed.py`; one refused access makes the tour void, also if the reader says nothing | `reader_and_planner_cannot_open_...` (8 cases), `the_guard_wins_...` |
| 10 a new pause for every tour | made in `tour_worker.fly` | `every_tour_gets_a_new_pause` |
| hash of every plan out of a pause in the witness **before** the tour goes on; the judge compares | `announce`, `pause_problems`, `pushed.order` | `the_robot_hears_of_its_plan_only_after_the_witness`, `..._contradicts_...`, `registered_form_...` |
| plan file of the hidden part against the list | before the first start, at every start, at the verdict | `the_plan_of_the_hidden_part_is_the_one_of_the_list` |
| solver's turns and reading of the plan that was flown (`REVIEW_CLOSING`, section 1) | `robot_check.against` | `both_judges_compare_...` (6 cases) |

## 3. Faults found

| | Found (`FACT`) | Now |
|---|---|---|
| I1 | `keep.py`: two SIGTERM within microseconds, as `timeout` sends them, cost every part in 51 of 200 tries; a signal between an error and its saving too | repaired, D63 `REVIEW_CLOSING_2027-01-01.md` section 7 |
| I2 | `pause.py`: the limit "three pauses in a row" also counted pauses with operations between them, if they brought pictures only. The fourth such pause ended the tour. G5's tour needs at most three today, a monitor that looks at every check point about thirty | repaired: in a row = at the same place. `test_integration_d63_pause.py` |
| I3 | **D59's monitor and D63's pause do not fit yet.** D59 wants a look after every hand-over, also while arm B holds the cube; D63 refuses a pause there, on purpose. So these looks need D54's hook at the end of a phase, which is connected to nothing | open, part of W-6 |
| I5 | **The table of the usual slide that is in use refuses today's robot** (it names the tour program before aiming). That is right, but no registered run can start before the renewed table has passed its blind test; 7 older tests stood on the old program | named in a test; the 7 tests use the renewed table's list of programs |
| I6 | While a pause waits, the runner may try the remote for about five minutes (`pushed.py`), and the time limit of the pause goes on. If it is too short, a failure of the network looks like a tour that stopped by itself and counts as not completed | open: the limit has to be longer than pictures, plan, compiling **and** these five minutes. `PROPOSAL`, no value set |
| I4 | D59's runner answered every kind of stop but Ctrl-C with a line in the witness | Ctrl-C has one too |

## 4. Tests

RAN in a clone of my own under WSL, `nice -n 19`, MuJoCo blocked, one test run at a time (a run starts up to two processes of its own, which wait for each other). **With the stand-in planner** (`-p without_the_planner`).

| Files | Result |
|---|---|
| `tests/test_integration_g5.py` (65) with `tests/test_d59_revision4.py`, `7`, `9` (81) | 146 passed |
| `tests/test_d59_revision5.py`, `6` | 42 passed (two of them after their count of witness lines was corrected: the pauses came in) |
| seven review files, `test_d59_monitor.py`, `test_d59_sensor.py`, `test_d59_frozen_reader.py` | 144 passed, 6 skipped (saved pictures not at hand), 2 expected failures (C5), **1 failed: the stand-in's fault, not the program's.** `test_monitors_in_a_made_up_s8b_run[d54]` counts at which operation of a real plan a slip is seen; it fails in the same way on `ec04f7a1`, before these changes. It has to run with the real planner |
| D63: all but the three planner files | 305 passed (300 before, 5 new) |
| D47: plan pages, seeds, slip, isolation | the seeds, the plan's pages and the slip test 53, isolation 50, all passed |
| D63's comparison with G4's `criteria.py`, with the frozen file of `main` | 12 passed |

**Every duty taken away once:** 31 changes, one at a time, each of which removes one duty or one comparison; all 31 make the test named above fail. On the first try two did not: the tests of the sealed process had been refused for another reason than the one they were about (an import of their own), so they would have passed without the guard. They now ask for the exact refusal. One more change (the ticket of a late answer) makes nothing fail, because a tour whose pause ran out of time never asks again.

**Not run:** `test_d63_fit.py`, `test_d63_return_home.py`, `test_review_d63_2.py` and the planner tests of D59 (`test_d59_offline_*.py`): the planner. `test_d59_loop.py`: its one approved run is used up (P-220, P-236); a repeat needs a written reason. **Here it is:** the formats of list, record and manifest have changed. Read against all changes, one line had to be changed (the re-scorer's list of allowed imports); I expect it to pass (`INFERENCE`). `test_blind_slide_tours.py`: nothing of it changed; its tables and programs have the hashes of P-309.

## 5. Which branch is where

Checked with `git merge-base --is-ancestor` and by file (`FACT`). "In": every commit is part of `g5-integration`.

| Branch | State | Evidence |
|---|---|---|
| `g5-s2-harness` (`dcdc86ee`), `g5-s3-motion` (`89799a98`) | in | ancestors |
| `g5-d59-rev4`, `-rev5` | in, superseded by rev7 | ancestors of `dedadccf` |
| `g5-d59-rev7` (`dedadccf`) | in | merged |
| `g5-d59-review2` (`c76195b1`) | in up to `e596f539` (the reading of revision 10). **Left out on purpose:** six later commits; they are pages on G4's crooked cube, the pressing design and G6's gap check, nothing of G5 | file list of the six commits: `docs/` only |
| `g5-slide-blind-test` (`0ca55ca9`) | in, unchanged, **not run**. Its two tables and programs have the hashes of P-309; the folder `src/rubiknetic/perception` that P-309 pins as well differs here (comments in `slip.py`), **so the test is run from `0ca55ca9`, not from this branch** | merged; section 4 |
| `g5-perception-kickoff` (`dc15de8f`) | in **since the review** | the first joining had taken it only up to `b38bea7d` (through `g5-v3-review`); the last five commits were missing |
| `g5-v3-review` (`54691fc2`) | in | merged; contains the kickoff branch |
| `g5-pausing-tour`, `-aim`, `-aim-review`, `-aim-closing`, `-aim-closing2` (`4fcefe7e`) | in | ancestors |
| `g5-pausing-review` (`b89c9796`) | in; one page that no later branch had taken over | merged |
| `g5-plan-from-camera` (`25e26a93`) | in up to `e9c6f253`. **Left out:** two commits on G4's straight-cube test. Its reading has been on `main` since P-276 | file list: `D62_g4_repairs` only |

No file was changed on two of these sides, but for `NOTICE`, which git put together by itself. Nothing of G5 is missing.

**Trial merge with `main`** (`git merge-tree`, `f0bbad11` of the same evening; nothing was merged): no conflict. No file of `main` is deleted; one is modified (`NOTICE`, lines added). No path of the frozen lists of E7 (with E1, E4 and E5, which it uses), E8 and E9, none of the 45 controller paths of `tools/post_pilot_check.py`, and neither log nor validation plan nor specification is touched (`FACT`). The pins of the pausing tour are the frozen files.

## 6. Limits

1. Everything ran with stand-ins: toy without physics, pictures that are rows of letters, a planner of 60 lines, no compiler. Nothing here says how G5 will do.
2. The stand-in plays D59's letters first and tells the robot afterwards where the monitor ended the tour. Nobody has tried the monitor inside the robot's tour (I3).
3. `sealed.py` sees Python's own file accesses only. It is a guard against mistakes, not against hostile code. The simulation side, which makes the pictures, knows the hidden state and has to.
4. Somebody who can change the robot's record, the tour's record, the ledger **and** the local witness is found in registered runs only, by the copy on the remote branch.
5. `g4_clean_ok` is still a word of the executor. Nobody works it out from the robot's record with G4's criteria yet; `paused_aim_check.expected_of_record` gives the angles for it.
6. G4's seed guard lets G5's seeds fly only inside a runner's worker of G4's kind (D63 `DESIGN.md`, section 7 (4)); `tour_worker.py` does not set that yet.
7. `WAIT_BEFORE_KILL_S` = 30 s is D63's number, from 3 s on a quiet laptop.
