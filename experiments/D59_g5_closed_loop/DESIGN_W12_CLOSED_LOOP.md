# D59, item W-12: trial list, runner shell, verdict and re-scorer for S7 and S8b (design note, written before the code)

2026-12-22. DEVELOPMENT; UNSCORED. No simulation, render or compile: every tour here is made by a FAKE executor on cube logic.
Plan: v2.1 §1.1, §2.3, §3.4, §4.2, §5, §7.

## What will be built

| Part | Job |
|---|---|
| `loop_trials.py` | S7: 4 clean + 8 fault tours. S8b: 12 clean + 24 fault tours (CF1-CF8, three each) + one reserve tour per fault tour. Each group uses the three held-out settings in turn. Registered seeds are refused until the freeze |
| `loop_records.py` | the record format of one tour. Runtime part (what the robot saw and decided) and audit part (simulator truth) are separate |
| `loop_runner.py` | runs the list through an executor. File handling, hash chains and attempt registry are reused from D52. A reserve tour runs only if the audit says the fault was never injected |
| `fake_loop_executor.py` | made-up tours: hidden turns, reading, real solver and planner (W-11), check points, faults, monitor. For tests only |
| `loop_verdict.py` | lines H1, H4, H8, H9, record audit, status |
| `loop_rescore.py` | second scoring, written from the plan text. Imports no other scoring module and has its own solution check |
| `loop_combined.py` | both must agree, else INVALID |

## Lines of S8b

1. **H1:** 0 KNOWN readings that differ from the audited state, at any check point.
2. **H4:** every injected fault caught. CF1-CF6: on the camera record (named by the monitor, or a stop with state UNKNOWN). CF7 and
   CF8: any channel. A decision before the injection does not count. An UNCONFIRMED end without a stop is a miss.
3. **H8:** at least 10 of 12 clean tours completed (plan ran to its end, final camera label CONFIRMED, cube solved by the audit, G4
   clean-tour criteria met).
4. **H9:** every plan is recomputed from the logged reading by the W-11 process with the same bytes; the executed turns are the
   planned ones.
5. **H5:** the report of the isolation tests (S6, W-17) must be given and pass. The record audit checks that the hidden turns
   appear nowhere in the runtime part.
6. More than 1 % void tours cannot pass (§5.3): with 36 tours, one is too many.

Status order: INVALID; FAIL (a finished run with a failed line); INCOMPLETE (a tour missing, a fault with fewer than three injected
tours, no isolation report); PASS. PASS needs registered data and the freeze. S7 has no pass line: REPORTED.

## Rules for faults never injected

- Injection is judged from the audit measures, not from a flag alone: CF3 needs the layer at least 10° off a quarter-turn position
  at the check; CF4 needs at least 2 mm or 4°; CF1, CF2 and CF5 need an audited state that differs from the expected one.
- Each fault tour is replaced at most once. A stop before the injection is reported as a false stop.
- Clean tours are never replaced.

## Tests that decide whether it is done

- An always-stop and an always-continue monitor both FAIL. A monitor that stops only at the end, and one that names faults that are
  not there, FAIL.
- A missing, doubled, copied, altered or reordered record is INVALID or INCOMPLETE. No unfinished run reads PASS.
- 10 of 12 passes and 9 of 12 fails; one missed fault fails; one wrong KNOWN reading fails.
- A CF1-CF6 fault caught only by the robot signals is a miss.
- An altered plan, or hidden turns inside the runtime part, does not pass.
- Verdict and re-scorer agree on every built case; a planted disagreement is INVALID. A static test shows that the re-scorer
  imports no other scoring module.
- A run killed at any point of the record writing can be resumed and gives the same records.

## Already known

- `FACT`: D52 covers static stages only. Its `runio` and `attempts` are generic and are imported unchanged.
- `FACT` (plan §1): at a true completion rate of 70 % the line H8 passes with probability 0.25. The verdict prints this.
- `INFERENCE`: an always-stop monitor also prevents the injections, so its faults are never injected. It must read FAIL (H8), not
  only INCOMPLETE.
- `ASSUMPTION`: the executor of W-6 will write this record format. Nothing here has run with it.

## Outcome (2026-12-23)

- Added during the work: CONFIRMED is checked against the tour's own last reading; the same images in two tours make the run INVALID; CF6 is
  injected at set-up, so it has no start reading and no plan.
- The state of the tests is in `README.md`. The current version of `test_d59_loop.py` is UNTESTED as a whole.
