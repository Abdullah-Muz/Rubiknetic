# A solver for the camera route that is limited by search steps, not by time (choice K)

**Status: PROPOSAL, development, UNSCORED, not connected to the runner.** Choice K goes ahead under the standing approval P-214. It is not an answer of the user. The two limits below are proposed, not registered.

Files: `src/rubiknetic/g6/reading_solver.py`, `reading_solver_study.py`, `test_d49_reading_solver.py`, `results/reading_solver_study_10M_12M_2026-12-24.json` (current), `results/reading_solver_study_2026-12-24_SUPERSEDED.json` (first study, older limits), `results/reading_solver_seed_audit_2026-12-24.json`.

## 1. What it does

- `FACT`: `solve_reading(state, short_limit, long_limit)` takes the cube state that was read and the two limits, nothing else. There are no default limits. It returns a solution or `NO_SOLUTION_WITHIN_LIMIT`, and the steps used. A state that cannot exist is refused.
- `FACT`: the rule is the one of draft v3.1 §4.2: first a solution of at most 10 turns within the first limit, then one of at most 20 turns within the second. The first solution found is taken, not the shortest.
- `FACT`: **one search step** is one visit of one position of the search tree, in phase 1 or phase 2 of the search. This is one count of `counter["nodes"]` in `cube_solve/solver.py`. The step after the last allowed one is refused before it does anything. The full text is in the module.
- `FACT`: tables and search are imported from `cube_solve/solver.py`. That file was not changed and nothing was copied.
- `FACT`: that search still looks at the clock at every 1024th step, but the deadline it compares with is infinite. A test replaces the clock by senseless values; the answers stay the same.
- **Added to the rule (`PROPOSAL`):** the second search is made in six directions, one after the other, each with one sixth of the limit: the cube as it is, turned once and twice about a corner, and the same for the inverse state. The reason is the negative result in section 3.

## 2. Proposed limits (corrected after the review)

| Limit | `PROPOSAL` | Evidence |
|---|---|---|
| first search, at most 10 turns | **10,000,000 steps** | 200 ten-turn states of the study: all solved, most steps 308,478. **723 fresh ten-turn states of the reviewer: all solved, most steps 815,109.** So the margin is about twelve. States that have no such solution cost nothing more: the search had looked everywhere after at most 60,687 steps (236 uniform states), and after at most 134,146 (50 states made by 11 to 20 turns) |
| second search, at most 20 turns | **12,000,000 steps** (2,000,000 per direction) | 200 uniform states of the study with this limit: all solved, most steps 8,576,375; nobody needed the sixth direction, one needed the fifth. With half of it they were all solved as well. **36 fresh long states of the reviewer (60 random turns), also with half of it: all solved, most steps 5,091,133**, one of them only in the last direction |

- **Correction:** before, 3,000,000 and 6,000,000 were proposed. The first of them had been read off the same 200 ten-turn states that were shown as its evidence; that is no test. The reviewer's 723 states are one, and they needed up to 2.6 times more steps than the study had shown.
- Both numbers stay proposals. They are fixed before the first practice solve.
- **What the larger second limit changes** (`FACT`, measured): all 500 states of the three parts were solved again with the new limits, and all were solved. 434 of them give exactly the same answer and the same number of steps (250 solved by the first search, 184 in the first
  direction). Of the 66 that had needed a later direction, **28 now have another solution**, found in an earlier direction, because the search stays twice as long in each direction (21 of them now in the first direction, 7 in the second). 24 of the 28 kept their length, three became one turn shorter
  (20 to 19), one a turn longer (19 to 20). Largest number of steps: 8,576,375 before the end, against 5,024,905 with the older limits.
- The change does no harm: the numbers are fixed before the first practice solve, and from then on the same reading always gives the same solution. **It shows why they must not be changed afterwards.**

## 3. The study

The table shows the second study, made with the limits of section 2. The first one, with 3,000,000 and 6,000,000 steps, is kept as superseded.

`FACT`: 560 states of the development block 885000-885999, symbolic only. Every solution was checked with the geometric cube model, which shares no table with the solver.

| Part | States | Without a solution | Lengths | Steps, median / 95 % / most | Seconds, median / most (information only) |
|---|---|---|---|---|---|
| uniform states, proposed limits | 200 | **0** | 39 of 19 turns, 161 of 20; mean 19.8 | 288,875 / 4,042,294 / 8,576,375 | 3.9 / 110 |
| ten random turns, proposed limits | 200 | **0** | 199 of 10 turns, 1 of 8 | 1,212 / 25,223 / 308,478 | 0.03 / 7.4 |
| 1 to 20 random turns, proposed limits | 100 | **0** | 1 to 20 | 10,057 / 1,420,224 / 4,022,375 | 0.1 / 53 |
| 60 uniform states, all six directions, 500,000 steps each | 60 | **0** | not evaluated | best direction: 8,428 / 125,933 / 399,485 | - |

- `FACT`: 0 of 200 uniform states without a solution gives an upper limit of 1.5 % (95 %, one-sided) for the share of such states. The study cannot show less.
- `FACT`: the speed was about 76,000 steps per second at low priority, beside the running simulation. `INFERENCE`: the most that both limits allow, 22,000,000 steps, takes about five minutes here, and about 15 on a machine three times slower. In practice the first search ends early for full scrambles, so about 12,000,000 steps or less than three minutes. The time never changes the answer.
- **Compared with the turn limit of the draft:** no solution was longer than 20 turns, because the rule does not allow it. But full scrambles use the limit almost entirely.

**Negative results**

1. **One direction is not enough.** Within 500,000 steps one direction found no solution for 28 of 60 uniform states; six directions found one for all 60. With the proposed limits, 42 of 200 uniform states needed a second or later direction, and one the fifth. With the older limits it had been 61, and two the fifth or sixth.
2. **A state it cannot solve is known:** all twelve edges flipped, every piece in place. Result: no solution within 6,034,218 steps (older limits; not tried again with the new ones). The state looks the same in all six directions, so they do not help. In a scored run this would be a failed solve. `INFERENCE`: such symmetric states are extremely rare among random ones.
3. **Not the shortest.** Of 50 states made by at most ten turns, 10 got more turns than they were made with, for example 9 instead of 2. For the ten-turn scrambles of stage S this did not happen.
4. **First set of uniform states set aside:** 15 states (885000-885014) were run with a second limit of 3,000,000 before the limits were chosen; all were solved. They belong to the 60 states used for choosing and are not counted twice. Draws 885800-885806 and 885820-885849 were used for first trials by hand; no figure above comes from them.

## 4. Seeds

- `FACT`: the block 885000-885999 is in no row of the seed registry. It was found in no file name and in none of the 7,136 file versions below 3 MB on 34 branch heads, read with the functions of `seed_audit.py`.
- `FACT`: the tool's own complete `check` did not finish within the 3 minutes allowed here. The checkout had no uncommitted file, so the branch scan read the same files. Uncommitted files in other worktrees were not read.
- The block now has its row in `seed_audit.py` (2026-12-24), as have the draws 886000-886099 of the long robot plans (branch `g5-plan-from-camera`, `2dd6af97`). No list may use these numbers.

## 5. Tests

`FACT`: 17 tests, all passed. They cover: the same answer in repeated calls, with newly built tables, and in two processes with different `PYTHONHASHSEED`; every solution in the geometric model; impossible states and bad limits; the exact stop at the limit, with the steps counted from outside; no time or random module in the source; stored study rows give the same answer again.

`INFERENCE`: the number of threads cannot matter, because the search is plain Python and the tables are whole numbers. Not tested, and neither was another machine, Python or numpy version.

## 6. What the connection will need (not done)

1. Done: `reading_solver.py` is on the pinned list in `g6_integrity.py`. The cube model `cube_logic` is covered by the frozen list of G4 (review).
2. The two limits as fixed numbers in draft §4.2 and in one pinned place, before the first practice solve. The six directions belong in the same text.
3. A call from `plan_from_reading` (`g6_camera_g5.py`): `cubie_from_record(reading["fields"]["camera_observed_state"])`, then `solve_reading` with the pinned limits; `to_record()` becomes the `solver` block. The steps used should be kept, so that the repeat run can compare them.
4. The reason `no_solution` for `NO_SOLUTION_WITHIN_LIMIT`. Done: a start that is read as a solved cube is a failed solve with the reason `start_read_as_solved`, decided before the solver is asked, and only for the start.
5. The guarded process must allow Python, numpy and these source files. It needs no table file: the tables are built in about 1.3 s and need about 100 MB in all.
6. Room for several minutes of planning in the time limits of the runner. A time limit that ends a search must end the solve as a failure, never change the solution.
7. Done: a registry row for the development block 885000-885999.
