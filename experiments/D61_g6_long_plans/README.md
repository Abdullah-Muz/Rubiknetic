# D61: robot plans for a complete solve (up to 20 turns) from a camera reading

**DEVELOPMENT; UNSCORED; NOT IN FORCE.** 2026-12-24. No simulation, compile or picture; MuJoCo was blocked in every process. All readings are made up:
nothing here is evidence that a camera reads the cube or that a robot can follow a plan. No D59 file and no planner file was changed.

## 1. Is the 6-turn limit real?

**No. It is a rule of G5, not a limit of the planner.**

- `FACT`: the limit is `MAX_CAP = 6` in D59 `camera_planner.py`, taken from G5 plan draft v2.1 §2.3 (3): the solver's length cap goes from 0 to 6. The G4 planner
  (D28 `planner.py`) has no limit; it searches (robot state, number of turns done).
- `FACT`: planning grows in proportion to the number of turns (table).
- `FACT`: what becomes expensive is G5's **solver** rule, which looks for a short solution by raising the cap: about 3,000 to 15,000 search steps at 10 turns, but
  1.0 and 1.4 million (15 and 20 s) for two states of 12 turns. `INFERENCE`: raising `MAX_CAP` to 20 is therefore no way to solve whole cubes. The solver of choice K
  (`READING_SOLVER_2026-12-24.md`, branch `g6-offline-tools`) avoids this.
- `FACT`: **G6's existing planning can be used unchanged.** It is the same planner with the same edge set (`k8-x568`; the files are identical on both branches). For all 12 plans
  stored in `D49_g6_offline/s0_dryrun/specs` (10, 19 and 20 turns) the planner here gave the same steps and cost from a made-up reading of the same cube.

20 made-up solutions per row, mean (smallest to largest), standard start (`results/measure_2026-12-24.json`):

| Turns | Handoffs | Carries | Operations with start | Planning time | Peak memory | Simulated time |
|---|---|---|---|---|---|---|
| 6 | 16.6 (12-22) | 5.0 (3-6) | 28.6 (22-34) | 0.07 s | 46 MB | 556 s (445-665) |
| 10 | 29.4 (26-34) | 8.8 (7-12) | 49.2 (44-55) | 0.11 s | 46 MB | 961 s (876-1,065) |
| 15 | 43.4 (36-50) | 14.1 (11-18) | 73.5 (66-84) | 0.20 s | 46 MB | 1,432 s (1,281-1,600) |
| 20 | 57.9 (52-62) | 16.7 (14-21) | 95.6 (89-100) | 0.21 s | 46 MB | 1,888 s (1,763-1,974) |

Handoffs, carries, operations: `FACT`, planner only. Planning time: `FACT`, on a busy machine, after 1.7 s of loading. Simulated time: `INFERENCE` from the mean time per
operation in six D10 tours (D49 README §3); `ASSUMPTION`: these times also hold late in a long solve. Pictures and the second view are not included.

## 2. What was built

| File | Job |
|---|---|
| `long_planner.py` | `LongPlanner().plan(raw reading, solution)` gives `PLAN` or `SAFE_STOP` with a reason. It runs `plan_check.py` on every plan before returning it, plans for hold c1 only (P-211) and names the planner's files with their SHA-256 |
| `plan_check.py` | independent check, no code shared with planner or D59: follows holding arm, grasp and cube orientation without rounding, works out the turned face from the geometry, compares hold, counts, cost and names with the steps, and finds the least cost by a search of its own |
| `g6_wrapper.py` | from G6's reading record to what `g6_camera_g5.plan_from_reading` has to return. The solver is handed over as an argument. **Not connected** |
| `pinned_files.py` | fixed SHA-256 of the planner's five files (as at commit 49cac47f) and the name of the approved edge set, taken from the edges themselves |
| `arm_moves.py` | which arm moves of a compiled long plan PR3 never made, and which in one tour only (section 5) |
| `made_up.py`, `measure.py` | made-up readings; the measurements |
| `test_d61_*.py`, `test_review_d61.py`, `check_two_processes.sh` | tests; the second is the reviewer's |

Reasons for a stop: **`planner_files_changed` (new, 2026-12-24)**, `hold_not_covered_by_g4`, `malformed_reading`, `state_unknown`, `malformed_solution`, `solution_longer_than_20_turns`, `solution_does_not_solve_reading`,
`cube_read_as_solved`, `no_plan`, `plan_turns_differ_from_solution`, `plan_check_failed`. The wrapper adds `malformed_g6_record`, `fields_differ_from_logged_reading`,
`start_after_second_view_not_supported`, `no_solution_within_limit`.

**After the review (`REVIEW_2026-12-24.md`):**

| Finding | State |
|---|---|
| R1 arm moves PR3 never made | tool built and tested on PR3; no long plan is compiled, so there is no answer for one yet |
| R2 check rounds, does not compare numbers | repaired; needless steps are found as well |
| R3 check not called, files not named | repaired; another module called `graph` is refused too |
| R4 hold not named | repaired |
| Gaps 1, 2, 3 and 7 of the interface | closed by the wrapper. Gap 4 (second view): refused. Gaps 5 and 6 (compiling, pinned list) are open |

**After the review of the repairs (`REVIEW_REPAIRS_2026-12-24.md`):**

| Finding | State |
|---|---|
| F1 a changed data file is not noticed | repaired: the five files are compared with fixed hashes before anything of them is loaded, and before the solver is asked. A changed or missing one is the stop `planner_files_changed`, with its name. The name of the edge set follows from the edges |
| F2 arm B's moves without joint angles counted as made | repaired: made before, never, cannot be compared (section 5) |
| F3 "once" counted occurrences | repaired: counts tours |
| F4 steps and operations were compared by kind only | repaired: turn, side and grasps must agree |
| F5 extra fields | repaired: plan and steps have exactly the known fields |
| F6 G6 accepts wrong values in some fields | **not repaired here:** the lists belong into G6's `read_reading_plan`, on G6's branch. The planner's own values come from closed lists already |
| F7 an error of the solver ends the process | **not repaired here:** only G6's guarded process, not built yet, can count MemoryError and OSError as a failed solve. Written down as a condition in `g6_wrapper.py` and section 6 |

The reviewer's 6 strict expected failures are normal tests now, with unchanged conditions. One other test of his counted 14 reasons; it now expects those 14 and the new one.

The 8 expected failures of the reviewer are normal tests now, with unchanged conditions. One case described the old behaviour (a needlessly long plan passes); it now asks for the opposite.
The reviewer's measurements, run again with the repaired check, gave the same file.

## 3. Tests

`FACT`, after the second round of repairs: **238 tests, all passed**, made-up readings, MuJoCo blocked: `test_d61_long_planner.py` 120, `test_review_d61.py` 16, `test_review_d61_repairs.py` 13, `test_d61_g6_wrapper.py` 35, `test_d61_arm_moves.py` 54
(some of the last and of the reviewer's need PR3's plans and records, which are not on this branch; elsewhere they are skipped).
- 40 plans, 1 to 20 turns, from both start grasps: the check finds nothing; the turns it worked out solve the cube in both models of `cube_logic`.
- The check notices every missing step and every exchange of two neighbouring steps of a 20-turn plan, changed matrices, numbers and names. A plan spoilt on purpose is never returned.
- Bad readings, solutions and G6 records are refused before the planner or the solver is asked. While planning, no file is opened.

`FACT`: `check_two_processes.sh`: 60 results (40 plans, 20 stops), the same bytes from two processes, one after the other, with `PYTHONHASHSEED` 1 and 4242.

`FACT`, done once by hand, not a test: the wrapper with the real solver of choice K and its proposed limits, on five made-up states of 4 to 20 turns: five plans, and G6's own
`g6_camera_run.outcome` (branch `g6-offline-tools`, `e3631163`) says `RUN` for each when it is given a made-up compiled plan with the same turns.

Seeds: 886000-886099, symbolic only. `FACT`: not found on any branch, neither in names and seed fields nor inside a registered range. No registry row yet.

## 4. Negative results and limits

- **A wrong reading gives a wrong plan.** If the reader is sure of another possible cube, the plan solves that cube and leaves the real one unsolved (tested). Planning cannot notice it.
- **A plan here is not yet something the robots can do.** All 17 kinds of step were carried out in PR3 (review), but the ways between two poses depend on the arms' postures, which only the compiler chooses.
- The independent check reads the same reach data as the planner. An error in those data is not found by it.
- The made-up solutions are slightly cheaper than real ones: G6's study had 99.4 operations for uniform states (91 to 110), here 95.6.
- PR3 has no failure in 164 handoffs, 60 turns and 51 carries; nothing shows which kind of operation is the weakest. PR3 ended with a mechanical PASS under exception V8; the user has not accepted it yet.
- Core rotation in the grip, limit 2.0 degrees: the risk for G4 and G6 is in `CORE_ROTATION_RISK_2026-12-24.md` (7 tests in `test_d61_core_rotation.py`).
- A cube read as solved stops (`PROPOSAL`), as in G6's runner.
- Joint ranges: the model allows arm A more than the data sheet of its revision, and an approved choice about it was not carried out; see `JOINT_RANGE_DECISION_2026-12-24.md` (6 tests in `test_d61_joint_ranges.py`).
- Not tested: another machine, Python or numpy version.

## 5. Which arm moves are new? (finding R1)

```
python -B arm_moves.py --plans PR3_PLANS --records PR3_RECORDS LONG_PLAN.json ...
```

**The same move** (`PROPOSAL`) of arm A means: the same step (grasp before and after), and the planned joint angles, laid over each other from start to end, never differ by more than 0.2 rad in any
joint. 0.2 rad is the compiler's own limit for "the arm is where the plan says". A whole turn of joint 1, 3, 5 or 7 more counts as another posture. Steps in which arm A stands still while B turns or
receives are listed separately, with A's posture. A tour of PR3 counts only if its record shows that this very plan was carried out with c1, without retry, stop or shift; all ten do (`FACT`).

`FACT`, each PR3 tour compared with the other nine (`results/arm_moves_pr3_v2_2026-12-24.json`; the first file, without `_v2`, holds the counts before the corrections F2 and F3), moves never made in the other nine:

| Limit in rad | 0.02 | 0.05 | 0.1 | **0.2** | 0.3 | 0.5 | 1.0 |
|---|---|---|---|---|---|---|---|
| arm A, 133 moves, whole way | 14 | 14 | 10 | **10** | 10 | 10 | 10 |
| only the postures at both ends | 14 | 14 | 10 | 10 | 10 | 10 | 10 |
| whole turns ignored | 12 | 12 | 8 | 8 | 8 | 8 | 8 |
| made in exactly one of the other nine tours (whole way) | 33 | 33 | 31 | **29** | 29 | 26 | 26 |
| arm A standing still, 142 | 15 | 15 | 11 | **11** | 11 | 11 | 11 |

- **The count hardly depends on the limit:** from 0.1 to 1.0 rad it is the same. The new moves differ by much more than a little inaccuracy. 0.2 rad gives the reviewer's 10, found there by another method.
- "Made in one tour" depends on it more (26 to 33). **Corrected (F3):** the row said 30, 30, 28, 26, 26, 20, 20 before, because two moves in the same tour counted as twice.
- Moves that count as the same are at most 0.09 rad apart in PR3 (review), although 0.2 is allowed. The report for a long plan gives the largest distance that still counted.
- `INFERENCE`: 10 of 133 is 7.5 %; about 46 arm A moves in a long solve would give 3 to 4 new ones. Only a compiled long plan can tell.

**Arm B:** the records hold no joint angles of arm B, and the plans hold them only for turns on the sides +y and -y. So the tool compares the step, the roll of B's last joint since the last turn, and for +-y turns
the planned way. (The plans also hold B's angles while it gives the cube; they are the same for each grasp in all ten plans, so nothing follows from them.)

| Arm B, 142 moves, each tour against the other nine | |
|---|---|
| made before, joint angles compared | **24** |
| never made | **3** |
| cannot be compared: the step is known, but there are no joint angles | **115** |

**Corrected (F2):** this section said "never made: 3 of 142". For 117 moves only the names were compared; 2 of them have a step that no other tour has and count as never made, 115 stay open.

**Two things about arm B's last joint** (`results/arm_b_rolls_2026-12-24.json`):
1. `FACT`: B changes the direction of its pads always by +90 degrees, never back; only a turn undoes it. The rolls worked out from the plans are those in all ten records. In 400 real solutions the sum
   between two turns never exceeds 180 degrees, as in PR3. **But 345 of 3,963 turns (9 %, about 1.7 for each solve of a random state) begin after a roll with which PR3 never began such a turn:** every turn on side +y
   after 180 degrees (280) and half turns on side -y after 180 degrees (65). `INFERENCE`: B unrolls before it moves to the cube, as in PR3's five quarter turns on -y, so the risk looks small.
2. `INFERENCE` (from the code and the recorded corrections; the angle itself is not recorded): a half turn on side +x after 180 degrees commands this joint to at most 357.3 degrees in PR3. If its limit is
   360 degrees, 2.7 degrees are left. PR3 did 9 such turns without a failure; a solve of a random state has about 2.3. The small correction before each handoff (at most 0.7 degrees in PR3) uses the same room.
   **Followed up in `ARM_B_LAST_JOINT_2026-12-24.md`** (limit, worst case, records, scored draws, the other joints; 8 more tests in `test_d61_last_joint.py`).

## 6. What the connection to G6 needs (`PROPOSAL`)

1. In `g6_camera_g5.py`: `plan_from_reading = ReadingToPlan(solve_reading, short, long).plan_from_reading`, inside the guarded process. The two limits must be fixed numbers first.
   **Any error after the reading, MemoryError and OSError too, must count as a failed solve; the reading must not be read or planned again (F7).**
2. **Reasons:** if the wrapper stops before the solver has answered, `solver.solution` is empty and G6's `outcome` says `no_solution`. The true reason stands in `reason`; G6 should pass it on.
   **One reason is new: `planner_files_changed`.** G6's table (`PLANNER_STOPS` in `g6_camera_start.py`, and its copy in `g6_rescore.py`) does not know it yet; until then it becomes `planner_stop_not_known`, which is a failed solve as well.
3. **Pinned list:** `pinned_files.py`, `g6_wrapper.py`, `long_planner.py`, `plan_check.py`, `reading_log.py`, `planner_adapter.py`, `camera_planner.py` (only `solution_solves` is used), the solver and the planner's data files. The guarded
   process must allow the same files, and D59 and D61 must be on G6's branch.
4. **Hold:** the runner should compare `plan["hold"]` with the hold of its list.
5. **Pictures:** G6 and D59 both keep hashes of the pictures, made in different ways. The wrapper does not compare them.
6. **Compiler:** `compile.py` takes the list `plan["steps"]` as it is (read in the code, not run). `g6_compile.py` takes a plan file made from a known draw, so it needs a way in without draw and scramble.
7. **Second view (W-14):** the wrapper refuses it. `LongPlanner` itself still plans such a start and names the carry already made (`already_done`).
8. A registry row for the seed block.

## 7. What still needs the simulator

- Compiling plans of about 95 operations: never done so far. D48 estimates 40 to 53 minutes of computing each; the compiler gives up after 400 search steps, a limit so far used only with short plans.
- Whether the arms' joint angles stay continuous over the whole solve.
- The tour that pauses for pictures and then takes its plan (W-6), and a complete solve with it.
- Arm B's last joint near its limit (section 5).
- Real simulated time, slip that adds up over about 58 handoffs, and the success rate.
