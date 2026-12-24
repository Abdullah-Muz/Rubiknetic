# Independent review of D61's repairs and of the wrapper for G6 (`5851b6bc..fcccb9a3`)

2026-12-24. DEVELOPMENT; UNSCORED. The reviewer did not write D61. No simulation, no real compile, MuJoCo blocked in every process; nothing was repaired.
Tests: `test_review_d61_repairs.py`, joint run with G6: `review_g6_fit.py`. G6's code was read from its worktree, not copied. PR3's plans and records were only read.
PR3 is unscored; its mechanical PASS rests on the crash exception V8.

**Verdict: R2 to R4 are closed. The wrapper fits G6's code. No wrong plan got through, and no good plan was refused.**
One medium finding should be settled before the wrapper is connected (F1), and one before the arm-move count is quoted for arm B (F2).

## Findings

| No. | Severity | Finding | Reproduce | Repair (`PROPOSAL`) |
|---|---|---|---|---|
| **F1** | Medium, before connection | `FACT`: a changed data file is not noticed. Planner and check read the same file, and both only write its SHA-256 into the result; nobody compares it with a fixed value. With ranks 1 and 5 exchanged in `coverage_coax_L6.json`, 8 of 12 plans used the turn of rank 5, which is excluded from the approved set, and still said `k8-x568`. `FACT`: G4's frozen list names `planner.py` and `graph.py`, but not the three data files. `FACT`: G6's `read_reading_plan` accepts any hashes in `files`. R3 is closed as it was worded (write the hashes) | `test_f1_…` | fixed hashes of the five files in G6's pinned list, compared at the start |
| **F2** | Medium for arm B, none for arm A | `FACT`: 117 of arm B's 142 moves in PR3 have no joint angles to compare. The tool gives them the distance 0.0 as soon as the step and the roll agree, so they count as made. The README says which turns are compared, but neither it nor the output says how many are not. "3 of 142 never made" is a count of names for 82 % of the moves | `test_f2_…` | a third number beside "never" and "once": "not comparable" |
| **F3** | Low | "Once" counts occurrences, not tours. In PR3, 26 arm A moves have one match in the other nine tours, but 29 have matches in one tour only | `test_f3_…` | count tours |
| **F4** | Low | `arm_moves.moves` compares only the kinds of steps and operations. A plan whose operations name other turns is accepted | `test_f4_…` | compare `move` and the grasps |
| **F5** | Low | `plan_check.py` does not look for extra fields in the plan or in a step. G6 refuses both later | `test_f5_…` | compare the set of fields |
| **F6** | Low, on G6's side | `read_reading_plan` checks the names of fields, not all values. A text in `solver.status` or `solver.direction`, a number in `used`, wrong `cost` and `counts`, and the `read_state` of another cube are accepted. The wrapper passes on whatever fields the solver gives; an extra one is refused by G6. The real solver writes none of this | `review_g6_fit.py` | closed lists for these values |
| **F7** | Low, `INFERENCE` | An error of the solver ends the process. In G6's `run_job` most errors become a failed solve, but `MemoryError` and `OSError` count as an interruption, after which the solve may be read and planned again. The guarded process is not built, so this is open | read in the code | say in the design that any error after the reading is a failed solve |

## The questions

**1. R2 to R4.** Closed.
- `FACT`: 470 changes of one value each in a 5-turn plan (every number, matrix entry, name and count): all found.
- `FACT`: a way there and back with right counts and cost: found at all 4 places where the allowed set has one, only by the search for the least cost.
- `FACT`: any other hold (`straddle`, `C1`, `None`, …) stops with `hold_not_covered_by_g4`; a plan without the field is found too.
- Numbers written as text, `1.0` or `true` pass. They mean the same, so I do not count this as a finding.

**2. The planner's own check.** `FACT`: 696 free random solutions of 1 to 20 turns, both start grasps, repeated faces allowed: 696 plans, none refused, none returned with a problem, and each solves its cube. The slowest took 1.4 s. A plan the check cannot follow is refused. The only way past it that I found is F1.

**3. "The same move".** For arm A it is meaningful and not too kind in practice.
- `FACT`: of 133 moves in PR3, 123 have a match in another tour. 119 matches are identical; 4 differ by 0.088 rad, at most 27 mm at a joint or the flange. The 10 new ones differ by more than 1 rad.
- `FACT`: the limit itself is wide. Two ways 0.2 rad apart in all joints can be 281 mm apart. `PROPOSAL`: the report for a long plan should also give the largest distance that was still counted as the same.
- For arm B the count says little (F2). One sentence of the README is not exact: the plans also hold B's angles while it **gives** the cube. They are the same for each grasp in all ten plans, so nothing new follows from them.
- The count says nothing about slip, time or errors that add up.

**4. The wrapper against G6 (`9c640298`).** Names, hashes and formats fit.
- `FACT`: with the real solver and the proposed limits, six made-up states of 1 to 20 turns gave six plans. `compile_from_reading` took each one with a made-up compiler, planned the same steps, and `outcome` said `RUN`. No field is missing or too many.
- `FACT`: one state (seed 886007) needed 122 s, nearly all of it the solver.
- `FACT`: solver and planner cannot get the scramble or a seed from the record. Its only free place is the list of pictures; a scramble written there changes only the hash. The id holds three digits. The length in the result is the solver's own.
- The list of pictures is not compared with the pictures named in the reading; the README says so.
- Not tested: G6's static gate, which needs real postures.

**5. The stop reasons.** `FACT`: the code can give 14, all 14 are in G6's table, and G6's two tables agree. Every one becomes `FAILED`; only `no_solution_within_limit` becomes "no solution". None is mapped to a kinder result. Five reasons share the name `planner_refused_reading`, among them two that point to a fault of the program (`malformed_g6_record`, `fields_differ_from_logged_reading`); the planner's own words stay visible in `detail`.

## Tests, exact counts

Mine: 7 passed, 6 strict expected failures (F1 to F5; F5 twice). The author's: 201 passed. One process at a time, `nice -n 15`.

## Not checked

Compiled long plans, the guarded process, a second view (refused on purpose), real readings, the other files of D61 (joint ranges, speeds, core rotation), another machine.
