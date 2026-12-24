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
| `long_planner.py` | `LongPlanner().plan(raw reading, solution)` gives `PLAN` or `SAFE_STOP` with a reason. Nothing else goes in. Only the schema name, `solver` and `counts` differ from D59's result |
| `plan_check.py` | independent check: follows holding arm, grasp and cube orientation, works out the turned face from the geometry. Shares no code with planner or D59 |
| `made_up.py`, `measure.py` | made-up readings; the table above |
| `test_d61_long_planner.py`, `check_two_processes.sh` | tests |

Reasons for a stop: `malformed_reading`, `state_unknown`, `malformed_solution`, `solution_longer_than_20_turns`, `solution_does_not_solve_reading`,
`cube_read_as_solved`, `no_plan`, `plan_turns_differ_from_solution`.

## 3. Tests

`FACT`: **80 tests, all passed** (11 s).
- 40 plans, 1 to 20 turns, from both start grasps: no problem found by `plan_check.py`; the turns it worked out solve the cube in both models of `cube_logic`.
- The check itself: it noticed every single missing step and every exchange of two neighbouring steps of a 20-turn plan, and 9 kinds of changed plan.
- 11 bad readings and 9 bad solutions are refused before the planner is called. While planning, no file is opened.

`FACT`: `check_two_processes.sh`: 60 results (40 plans, 20 stops), the same bytes from two processes, one after the other, with `PYTHONHASHSEED` 1 and 4242.

`FACT`, done once by hand, not a test: the solver of choice K with its proposed limits, followed by this planner, on six made-up states: 17 to 20 turns, 6 of 6 plans without a problem.

Seeds: 886000-886099, symbolic only. `FACT`: not found on any branch, neither in names and seed fields nor inside a registered range. No registry row yet.

## 4. Negative results and limits

- **A wrong reading gives a wrong plan.** If the reader is sure of another possible cube, the plan solves that cube and leaves the real one unsolved (tested). Planning cannot notice it.
- **A plan here is not yet something the robots can do.** It uses only grasps, handoffs and turns that passed the static check; the ways between them are not checked.
- The independent check reads the same reach data as the planner. An error in those data is not found.
- The made-up solutions are slightly cheaper than real ones: G6's study had 99.4 operations for uniform states (91 to 110), here 95.6.
- About 58 handoffs in one solve. `INFERENCE`: the reliability of a handoff decides a complete solve, not planning.
- A cube read as solved stops (`PROPOSAL`), because G6's runner also counts an empty solution as a failed start.
- Not tested: another machine, Python or numpy version.

## 5. What the connection to G6 needs (`PROPOSAL`)

1. **`plan_from_reading` in `g6_camera_g5.py`** gets G6's own record (`schema, pictures, fields, raw`), not D59's. It must take the logged reading from `raw`, write it in canonical form,
   check that it agrees with `fields`, call the solver of choice K, then `LongPlanner.plan`. `action`, `reason`, `solver.solution` and `plan` already have the names G6 reads;
   add the solver's step count to `solver`.
2. **Pinned list:** `long_planner.py`, `reading_log.py`, `planner_adapter.py`, `camera_planner.py` (only `solution_solves` is used), the solver and the planner's data files. The guarded process must allow the same files.
3. **Compiler:** `compile.py` takes the list `plan["steps"]` as it is (read in the code, not run). `g6_compile.py` takes a plan file made from a known draw, so it needs a way in without draw and scramble.
4. **Second view:** the plan then starts in another grasp and names the carry already made (`already_done`). The frozen compiler always starts at the standard grasp. This is W-14 and needs changes in
   frozen files after the G4 sign-off.
5. A registry row for the seed block; a decision about a cube read as solved.

## 6. What still needs the simulator

- Compiling plans of about 95 operations: never done so far. D48 estimates 40 to 53 minutes of computing each; the compiler gives up after 400 search steps, a limit so far used only with short plans.
- Whether the arms' joint angles stay continuous over the whole solve.
- The tour that pauses for pictures and then takes its plan (W-6), and a complete solve with it.
- Real simulated time, slip that adds up over about 58 handoffs, and the success rate.
