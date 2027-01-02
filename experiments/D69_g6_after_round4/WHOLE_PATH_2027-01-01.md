# G6: the test of the whole path was broken; why, and what else was

2027-01-01. DEVELOPMENT; UNSCORED. Branch `g6-whole-path-repair` from `g6-robot-update` (`2bc50e9b`). No simulation, no planner, MuJoCo blocked; patch 0005 not applied. Labels: `FACT` unless marked. Nobody but the author has read this yet.

## In short

1. **The path itself has no fault that the walk shows.** `test_d53_whole_path.py` (8 of 9 failed) and `test_review_d53_probes.py` (1 of 13) failed because of old stand-ins in the tests. Both are repaired and pass.
2. **One real fault was found beside it: since 2026-12-31 G6's guarded compiler would have refused every start.** Repaired (section 2).
3. **A third test file was broken, too:** the pose log (18 of 29), again an old stand-in.
4. Nobody noticed because no complete run of the tests exists since G6 was put onto today's `main`. The script runs the two files; it had been asked for two others only.
5. After the repairs all 89 files that may be run pass: **1823 passed, 0 failed**, 203 skipped (nearly all because the planner is blocked), 31 expected failures.

## 1. The two files

Found by running both at single commits.

| Commit (2026-12-31) | Whole path | Probes | Why |
|---|---|---|---|
| `679dfc3c` (26 December) | 9 passed | 13 passed | |
| `9b6441c6`, merge onto today's `main` | **6 failed** | 13 passed | `INFERENCE`: the replayed tours were of D10; today's judge asks every record for the aiming, which they lack |
| `c243e622`, part 1 for the robot of round 4 | **8 failed** | 13 passed | the walk puts a function of its own in the place of G4's `thresholds_in_force`; it took one value, the program now gives three |
| `f8d237d4`, part 2 | 8 failed | **1 failed** | the replayed tours are of round 4 now: their draws are 28 higher, and their records do have the D42 fields |

**"The list builder refuses the draw rule" is no fault.** The builder compares each plan with the rule of its stage. In the walk that rule is made up (`rule_of`), and the made-up rule still said offset 500000 while the tours have 500028. The refusal was right. The real rule (draw = seed + 700000 + 1000 r) is not touched, and its own tests pass.

| Repaired in the tests | How |
|---|---|
| draw rule of the walk | offset 500000 + `SHIFT`, the constant of the fixture, so that it follows the tours |
| `thresholds_in_force` | **the stand-in is gone.** It was there because the old records lacked settings. The walk now asks G4's real check; it is stricter than before |
| probe M2 ("records without the D42 fields do not pass") | asks for records as the robot of D10 wrote them (`"robot": "D10"`). Its question and its checks are the same. A switch without effect was taken out |
| pose log | its made-up tour writes the fields that the adapter asks for since `079798a4` |

No check was made weaker. No program of the path was changed.

## 2. The real fault: the guarded compiler could not start

The compiler of G6 runs in a closed process that gets only the files of a list, each with its checksum (`results/g6_compiler_files_2026-12-25.json`). `c243e622` changed one of them, `d49_readonly.py`, and the list kept the old checksum. Since then every start ended with "is missing or not the pinned file". **It fails closed: nothing wrong could have been compiled, but nothing at all either.** Five test files said so: `compiler_start` (3), `compiler_reach` (1), `compile_one` (1), `compile_long` (1), `mujoco_tiny` (8); nobody had run them.

Repair: the new checksum in the list, as the test itself asks ("make its hash new, and look whether it loads other files"). Looked at: the change adds one path and one function, `aim_check()`, which loads G4's `aim_check.py` only when it is called; the compiler's programs do not call it. So no further file belongs on the list. All other checksums on it are right.

**Undone again on the same day** (`g6-integration`, after the second reading): `aim_check()` now lives in `g6_verdict.py`, which the compiler never loads; `d49_readonly.py` and the list are byte for byte those of run A, so run A counts again. Two tests in `test_d49_compile_one.py` say so. What follows was true before that.

**To be known before the next real start:** the list has another checksum of its own now than in the results of run A. A start stays a question for the user, as before.

## 3. Why nobody noticed

- `run_open_tests.sh` runs both files. Its only log is of 2026-12-31 on an uncommitted state and has three lines: two small files. It then said "done" and ended with 0.
- The status pages name the test files that were run after each change; the whole path, the pose log and the compiler's tests are not among those of 2026-12-31.
- Two files in `review_tests/` (`test_review_go3`, `test_review_go4`) were on no list of the script at all. They pass.

Changed in the script: the whole path comes first; `review_tests/` is included; at the end it names every file that has not ended with 0 on this commit ("NOT ALL OF IT"). Its exit code is as before.

## 4. Tests, each file by itself

| File | Before | After |
|---|---|---|
| `test_d53_whole_path` | 8 failed, 1 passed | 9 passed |
| `test_review_d53_probes` | 1 failed, 12 passed | 13 passed |
| `test_d49_pose_log` | 18 failed, 11 passed | 29 passed |
| `test_d49_compiler_start` | 3 failed, 16 passed | 19 passed (1 left out, as in the script: it would load the planner) |
| `test_d49_compiler_reach` | 1 failed, 14 passed | 15 passed |
| `test_d49_compile_one` | 1 failed, 48 passed | 49 passed |
| `test_d49_compile_long` | 1 failed, 54 passed | 55 passed |
| `test_d49_mujoco_tiny` | 8 failed, 3 passed | 11 passed |
| the other 81 | 0 failed | not changed |

`test_d49_ledger` failed once, because my copy lacked D10's recordings; with them 6 passed. The other files ran once, with the repairs of section 1 in place.

## 5. What is still not shown

1. **Never run here, by order:** `test_d49_camera_processes`, `test_d49_review_v31_code`, `test_d49_one_window`.
2. 203 cases are skipped, among them nearly everything that asks the planner. They need a run that the user allows.
3. **The walk is made up in many places:** the executor replays tours; the questions about gaps, the pose check, the stage of a solve, the code checksums and the approval gate have stand-ins; two solves for each stage instead of thirty. It shows that the commands fit together, not that a real run works.
4. The walk uses the sign-off row of 2026-12-24. Patch 0005 changes that line.
5. `PROPOSAL`: no branch of G6 is merged before this script has run to its end on exactly that commit.
