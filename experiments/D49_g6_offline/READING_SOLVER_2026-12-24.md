# A solver for the camera route that is limited by search steps, not by time (choice K)

**Status: PROPOSAL, development, UNSCORED, not connected to the runner.** Choice K goes ahead under the standing approval P-214. It is not an answer of the user. The two limits below are proposed, not registered.

Files: `src/rubiknetic/g6/reading_solver.py`, `reading_solver_study.py`, `test_d49_reading_solver.py`, `results/reading_solver_study_2026-12-24.json`, `results/reading_solver_seed_audit_2026-12-24.json`.

## 1. What it does

- `FACT`: `solve_reading(state, short_limit, long_limit)` takes the cube state that was read and the two limits, nothing else. There are no default limits. It returns a solution or `NO_SOLUTION_WITHIN_LIMIT`, and the steps used. A state that cannot exist is refused.
- `FACT`: the rule is the one of draft v3.1 §4.2: first a solution of at most 10 turns within the first limit, then one of at most 20 turns within the second. The first solution found is taken, not the shortest.
- `FACT`: **one search step** is one visit of one position of the search tree, in phase 1 or phase 2 of the search. This is one count of `counter["nodes"]` in `cube_solve/solver.py`. The step after the last allowed one is refused before it does anything. The full text is in the module.
- `FACT`: tables and search are imported from `cube_solve/solver.py`. That file was not changed and nothing was copied.
- `FACT`: that search still looks at the clock at every 1024th step, but the deadline it compares with is infinite. A test replaces the clock by senseless values; the answers stay the same.
- **Added to the rule (`PROPOSAL`):** the second search is made in six directions, one after the other, each with one sixth of the limit: the cube as it is, turned once and twice about a corner, and the same for the inverse state. The reason is the negative result in section 3.

## 2. Proposed limits

| Limit | `PROPOSAL` | Evidence |
|---|---|---|
| first search, at most 10 turns | **3,000,000 steps** | 200 states made by ten random turns: all solved, most steps 308,478. About ten times that. States that have no such solution use few of them: the search had looked everywhere after at most 34,827 steps (200 uniform states), and after at most 134,146 (50 states made by 11 to 20 turns) |
| second search, at most 20 turns | **6,000,000 steps** (1,000,000 per direction) | chosen on 60 uniform states, all solved within 500,000 steps per direction. Then tested on 200 other uniform states: all solved |

## 3. The study

`FACT`: 560 states of the development block 885000-885999, symbolic only. Every solution was checked with the geometric cube model, which shares no table with the solver.

| Part | States | Without a solution | Lengths | Steps, median / 95 % / most | Seconds, median / most (information only) |
|---|---|---|---|---|---|
| uniform states, proposed limits | 200 | **0** | 37 of 19 turns, 163 of 20; mean 19.8 | 288,875 / 2,802,024 / 5,006,919 | 3.5 / 69 |
| ten random turns, proposed limits | 200 | **0** | 199 of 10 turns, 1 of 8 | 1,212 / 25,223 / 308,478 | 0.02 / 6.7 |
| 1 to 20 random turns, proposed limits | 100 | **0** | 1 to 20 | 10,057 / 1,056,935 / 5,024,905 | 0.1 / 62 |
| 60 uniform states, all six directions, 500,000 steps each | 60 | **0** | not evaluated | best direction: 8,428 / 125,933 / 399,485 | - |

- `FACT`: 0 of 200 uniform states without a solution gives an upper limit of 1.5 % (95 %, one-sided) for the share of such states. The study cannot show less.
- `FACT`: the speed was about 76,000 steps per second at low priority, beside the running simulation. `INFERENCE`: the most that both limits allow, 9,000,000 steps, takes about two minutes here, and about six on a machine three times slower. The time never changes the answer.
- **Compared with the turn limit of the draft:** no solution was longer than 20 turns, because the rule does not allow it. But full scrambles use the limit almost entirely.

**Negative results**

1. **One direction is not enough.** Within 500,000 steps one direction found no solution for 28 of 60 uniform states; six directions found one for all 60. With the proposed limits, 61 of 200 uniform states needed a second or later direction, and two needed the fifth or sixth. So the margin of the second limit is not large.
2. **A state it cannot solve is known:** all twelve edges flipped, every piece in place. Result: no solution within 6,034,218 steps. The state looks the same in all six directions, so they do not help. In a scored run this would be a failed solve. `INFERENCE`: such symmetric states are extremely rare among random ones.
3. **Not the shortest.** Of 50 states made by at most ten turns, 10 got more turns than they were made with, for example 9 instead of 2. For the ten-turn scrambles of stage S this did not happen.
4. **First set of uniform states set aside:** 15 states (885000-885014) were run with a second limit of 3,000,000 before the limits were chosen; all were solved. They belong to the 60 states used for choosing and are not counted twice. Draws 885800-885806 and 885820-885849 were used for first trials by hand; no figure above comes from them.

## 4. Seeds

- `FACT`: the block 885000-885999 is in no row of the seed registry. It was found in no file name and in none of the 7,136 file versions below 3 MB on 34 branch heads, read with the functions of `seed_audit.py`.
- `FACT`: the tool's own complete `check` did not finish within the 3 minutes allowed here. The checkout had no uncommitted file, so the branch scan read the same files. Uncommitted files in other worktrees were not read.
- **To do:** `seed_audit.py` is pinned and was not changed, so the block has no registry row yet. No list may use these numbers.

## 5. Tests

`FACT`: 17 tests, all passed. They cover: the same answer in repeated calls, with newly built tables, and in two processes with different `PYTHONHASHSEED`; every solution in the geometric model; impossible states and bad limits; the exact stop at the limit, with the steps counted from outside; no time or random module in the source; stored study rows give the same answer again.

`INFERENCE`: the number of threads cannot matter, because the search is plain Python and the tables are whole numbers. Not tested, and neither was another machine, Python or numpy version.

## 6. What the connection will need (not done)

1. `reading_solver.py` on the pinned list in `g6_integrity.py`. The cube model `cube_logic`, which it uses, is not named on G6's two lists either; whether another freeze covers it for G6 was not checked.
2. The two limits as fixed numbers in draft §4.2 and in one pinned place, before the first practice solve. The six directions belong in the same text.
3. A call from `plan_from_reading` (`g6_camera_g5.py`): `cubie_from_record(reading["fields"]["camera_observed_state"])`, then `solve_reading` with the pinned limits; `to_record()` becomes the `solver` block. The steps used should be kept, so that the repeat run can compare them.
4. The reason `no_solution` for `NO_SOLUTION_WITHIN_LIMIT`. A cube that is read as solved gives the empty solution `""`; `g6_camera_run.outcome` treats that as no solution. Decide whether this is wanted.
5. The guarded process must allow Python, numpy and these source files. It needs no table file: the tables are built in about 1.3 s and need about 100 MB in all.
6. Room for several minutes of planning in the time limits of the runner. A time limit that ends a search must end the solve as a failure, never change the solution.
7. A registry row for the development block 885000-885999.
