# Closing reading of the repairs R1 to R9 (2027-01-01)

Read: `c8e062e8..5fcba29d` on `g5-pausing-aim-review`, with `REVIEW_REPAIRS_2027-01-01.md` and sections 2 to 6 of `REPAIRS_2027-01-01.md`. The reader is an AI assistant who wrote neither the package nor the repairs. DEVELOPMENT; UNSCORED; the pausing tour stays switched off. No simulation, no MuJoCo, **no planner** was run. RAN = tried, in a clone of my own or with processes of my own; READ = from the text.

## Verdict

**The must-change points R1 to R3 are closed, with the additions below; R4 is now fair after one correction (C7). The count is described in section 3 and the user can be asked about it.** Seven small faults were found and repaired here, each with a test in `test_closing_d63.py`; somebody else has to look at these once. Nothing is urgent: nothing calls these programs yet.

## 1. The judge's check

Closed (RAN): pauses taken out, one of two taken out, plan parts in the wrong order, angles, an extra field. I got two wrong records past it:

| | Found | Now |
|---|---|---|
| **C1** | **With a fault in `whereabouts.py` all that guards the order is gone.** With `Where.follow` made to say yes to everything, two of the five wrong orders (28174, 28181) passed without a word; in the other three only an angle happened to differ. The pause asks the same program before the flight, so one fault would open both doors | `by_operations`: the same question answered from the compiled operations alone (grasps, rotation of each carry, side of each turn, arm A's joints), with neither program nor data of `whereabouts.py`. It finds all five. It agrees on all 20 plans of rounds 3 and 4 and refuses every exchange of neighbours that `whereabouts.py` refuses. In round 1's plans it finds the old fault of a whole turn of a joint, and nothing else |
| C2 | A whole tour called a stop at operation 2 passed: nobody compared the place of the stop with the operations done (G4 does, in another criterion) | compared |

**Still not seen, and rightly said on the page:** a path or grasp changed together with its hash, until the witness line exists. Also not this check's business: whether the turns are the solver's and the reading the right one. G5's judge has to ask that from the entry (`solver`, `reading_sha256`).

## 2. SIGTERM in `keep.py`

The exit code is the same as without the file (-15), a handler of the runner's own that is there before is left alone, and a good tour leaves nothing behind (RAN). But:

| | Found (RAN, except where it says READ) | Now |
|---|---|---|
| **C3** | **It could live on.** (a) If nobody reads stderr any more, writing to it failed, and that error took the place of the kill. (b) If the first signal's exception was swallowed somewhere, every later SIGTERM was ignored and the worker flew on to the end of the tour. Such a place may exist: most of the time is spent in MuJoCo, which calls our magnets back, and what becomes of an exception in there was not tried (READ) | a broken stderr is passed over; a second signal during the tour ends the process at once; `broken.json` says `ended_from_outside`, whatever the error is called by then |
| C4 | A kill while **another** error was being saved cost the part that was being written, for example the record | it is only noted until everything is saved |
| C5 | A handler that somebody installs during the tour was thrown away afterwards; a process forked during the tour did not die by the signal but unwound through `keep.tour` and saved a second folder | both left as they would be without the file |
| C6 | A hard kill in the middle left half a file under its whole name | every part is called `.incomplete` until it lies whole on the disk |

**Can it lose the record?** Only by a hard kill soon after. `FACT`: packing trace and signals of two round 4 tours took 2.9 and 3.3 seconds on a quiet laptop, without writing; the record is written before them, in well under a second. G4's `stop_workers` waits 5 seconds. Duty 8 now asks G5's runner for 30. **Can it hang?** Only as long as the disk does; then a hard kill helps, as today.

## 3. The page on M3, and the count

**Fair? Yes, after one change (C7).** For way 1 the page named two small values, 0.02 and 0.39 degrees. Both turns were the first operation of a tour, with a cube that nobody had moved. In way 1 the cube has been through about twelve hand-overs and four carries. The page now says so, and the question no longer says "as today's robot does at the start of a tour" without that difference. The withdrawn recommendation, the full price of way 2 and the limits are right.

**Does the count answer it? Yes, and with less than the page thought.** A turn is free in the planner and does not change how the cube is held. So the last turn of U can be taken out of a first part and made at the very end; no other operation changes. In 26 stored plans 19 turns could be moved so, all without an operation more (RAN). In all 58 rows the last turn of U is the U2, at most a turn of D comes after it, and the cube is the same with U2 last (RAN): **no rule for the solver is needed.** Open is only whether arm B's last joint then passes its 180 degrees, and how often a tour is refused at all.

### The count, exactly (not approved, not run)

| | |
|---|---|
| Rows | the 1000 hidden rows of `second_plans.py`: `random_scramble(3, 886000 + n)`, n = 0 to 999. Development draws; no scored seed |
| Plans | 1. for all 1000: the first part as today, `HomePlanner().plan(row, unrolled=True)`. 2. for the 58 rows whose answer begins with U2 (`their_numbers`): the second plan, `FrozenPlanner.plan(answer, start grasp)`. 3. for the same 58: the first part without its U2, `plan(rest, unrolled=False)`, with U2 added at the end. 4. where arm B's last joint passes 180 degrees in 3: once more with `unrolled=True`, U2 added. **1,116 plans, at most 1,174.** Steps only: no compiler, no collision check, no tour |
| Counted | **R**: rows of the 58 in which the first part of 1 ends with a receive of arm A and the second plan begins with the half turn. Also how the first part ends in all 1000 (receive, carry, turn). **E**: for each of the 58, operations of the first part with U2 at the end minus operations of 1 (from 3 if the joint stays within 180 degrees, otherwise from 4). Rows without a plan are named, never left out |
| Time | **about 15 minutes, at most one hour**, one process, about 0.1 GB (`INFERENCE`). Source: 0.07 s per plan of six turns and 1.4 s for loading (`D61_g6_long_plans/results/measure_2026-12-24.json`, 20 plans, busy laptop). A plan that must end at the start looks at up to six times as many states and cannot stop early; twenty times is allowed for here: 1.4 s each, 27 minutes. After one hour it is stopped and the user is told |

| Result | What it means |
|---|---|
| R = 0 | refused in fewer than 0.3 % of tours (one-sided 95 %), 0.15 of 48. Nothing has to be changed |
| R above 0 | 48 x R / 1000 refused tours are expected in S7 and S8b (at most 2.8, if R = 58). That is the number for "about 1 of 18 or fewer" in the question |
| E at most 0 in all 58 | way 1 costs nothing in operations. The choice is then between a half turn without the tilt at no cost (way 1), four hand-overs and two carries more with the tilt (way 2), and a safe stop (nothing) |
| E above 0 in some | the price of way 1 is 48 x (sum of E) / 1000 operations in 48 tours. Way 2 costs about 17 (58 x 6 x 48 / 1000). Way 1 is the cheaper one while the sum of E is below 348 |
| a row without a plan in 3 and 4 | way 1 does not work for that row; it stays a safe stop, or way 2 for it |

**What the count does not show:** whether the compiler finds the way, how much such a half turn twists the cube, and whether real readings are spread like these rows.

**The question to the user** (`PROPOSAL`, not asked):

> May I let the planner work out about 1,120 movement plans on paper for the camera tours, to count how often a tour would have to stop because of a half turn, and whether that can be avoided for free? No simulation and no robot tour; about 15 minutes on this laptop, at most one hour. Afterwards I show you the numbers and you choose.

## 4. Tests

RAN, clone of my own, MuJoCo blocked: the six stand-in files at `5fcba29d` 264 passed; with the changes here 264 and the new file 16, none failed. On the old programs 14 of the 16 fail; the other two are the facts of section 3. **Not run, as ordered:** `test_d63_fit.py`, `test_d63_return_home.py`, `test_review_d63_2.py` (the planner). They still have to run before anything is built on `pause.py`.

## 5. Not checked

MuJoCo's behaviour when a signal comes inside a callback; the real planner; D59's runner and judge, which do not call these parts yet; the sentences of section 3 of the page that the reading before had already counted.
