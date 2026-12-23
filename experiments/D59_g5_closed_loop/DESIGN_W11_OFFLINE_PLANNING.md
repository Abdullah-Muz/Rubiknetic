# D59, item W-11: offline planning test (design note, written before the code)

2026-12-22. DEVELOPMENT; UNSCORED. No simulation, render or compile. Plan: `experiments/D47_g5_perception/
PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md` §2.3 (offline planning test, stage S6), §3.2, §5.1, §5.3, §7.1, §7.2.
D59 was checked as unused on all branches on 2026-12-22 (highest used number: D58).

## What will be built

| Part | Side | Job |
|---|---|---|
| `reading_log.py` | shared | strict format of one logged reading: view 1, view 2, fused. Any extra field is refused. The id carries no seed |
| `planner_adapter.py` | runtime | loads the G4-frozen planner read-only, with the G4 round-2 edge set (run edges + greedy ranks 1-4 and 7) |
| `camera_planner.py` | runtime | reading -> solver (length cap 0 to 6) -> planner; result PLAN or SAFE_STOP. No clock value in the result |
| `plan_worker.py` | runtime | the same in its own process. After loading, a guard refuses every file outside the readings and output folders |
| `offline_list.py` | scoring | the near-solved list (60 states, 15 per condition) and the label file. The registered block is refused until the freeze |
| `offline_run.py` | scoring | starts the worker for the main pass and for three controls: repeat, damaged label file, exchanged readings |
| `offline_verdict.py` | scoring | judges the lines below, recomputes every plan from its reading |

## Lines judged (plan §2.3)

1. 60 registered states, 15 per condition, one reading and one planning result each. Otherwise INCOMPLETE or INVALID.
2. At least 37 of 60 KNOWN (view 1, or the fused reading if view 1 is not KNOWN).
3. For every KNOWN state the solution solves the label state, checked in both cube models of `cube_logic`.
4. No KNOWN reading (view 1, view 2 or fused) differs from the label (H1).
5. The images of another state give that state's plan.
6. A damaged label file changes no byte of any planning result.
7. An UNKNOWN reading gives no plan.
8. Every result is reproduced from the logged reading alone.
9. More than 1 % void states cannot pass (§5.3). With 60 states one void state is already too many.

## Tests that decide whether it is done

- **Wrong label planted:** planning results stay byte-identical, the verdict fails.
- **Wrong reading planted:** the plan follows the reading, does not solve the label, the verdict fails.
- UNKNOWN, partly read, impossible (twisted corner, flipped edge, swapped pair, wrong counts, wrong centre) and malformed
  readings give SAFE_STOP. A state that needs more than 6 turns gives SAFE_STOP.
- The worker cannot open the label file: a planted read attempt is refused. A static test refuses a planted forbidden name.
- 36 of 60 KNOWN fails, 37 passes. A missing, doubled or altered reading or result never reads PASS.
- An always-stop planner and a planner that ignores the reading both fail.

## Already known

- `FACT` (plan §2.3): a raised cap found a three-turn solution on 60 three-turn states; at cap 6 it solved 0 of 5 states of 25
  turns.
- `FACT`: `planner.py` and D22 `graph.py` import no MuJoCo; `compile.py` does. So this test ends at the planner. The compiler
  sits behind an interface (`NOT_COMPILED` in every record).
- `FACT`: planner.py is identical on this branch and on `main` (`git diff`).
- `ASSUMPTION`: the G4 round-2 edge set is the one G5 will use. It is recorded in every plan.
- `INFERENCE`: a seed in the reading file would let the planner side rebuild the label, so ids are plain numbers.
- Development and tests use made-up move sequences (listed, no random seed) and the development seeds 34722-34739 only.

## Outcome (2026-12-23)

- `INFERENCE` from the tests on made-up readings: the lines and controls behave as listed above.
- **An error in the first verdict, found by its own test:** a planner that always returns the same plan passed the "exchanged" line, because
  the other state's plan was the same constant plan. The line now also needs the exchanged plan to solve the OTHER state's label. The
  constant planner already failed the "solves" line before the change.
