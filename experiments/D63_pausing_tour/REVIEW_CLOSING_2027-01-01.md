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

**Before anybody asks the user: section 6 makes the count five times smaller and words the question anew.**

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

## 6. Read by somebody else (2027-01-01)

Read: `5fcba29d..50fa92e7` (`keep.py`, `paused_aim_check.py`, `test_closing_d63.py`) and section 3. The reader is an AI assistant who did not write these repairs, but the ones before them (`REVIEW_REPAIRS_2027-01-01.md`). No simulation, no MuJoCo, no planner. New cases: `test_closing2_d63.py`, 20. **Verdict: the order check holds. In `keep.py` two small faults were left and are repaired here; nobody else has read that. The planner count answers the question, but most of it is not needed and its time has no measured source.**

**Order check (`by_operations`), RAN.** No good tour was refused: the ten records of round 4 as they are, and as paused tours with one pause at each of the 283 places less 27 (before the first operation and behind the last one included, also while arm B holds the cube), with 1,329 pairs of pauses (two at one place included) and with a pause at every allowed place at once. The 27 refused places are those between a receive and its half turn; they are refused for the angle alone, and rightly. It is independent of `whereabouts.py`: it uses no name and no number of it, still works with that module's numbers deleted, and alone it refuses every one of several hundred wrong orders that the other one refuses. *Limits:* both know the same rules (start grasp, 180 degrees of roll), written down twice by assistants who knew each other's text. Its limit of 0.2 rad for arm A's joints is the compiler's own, measured from the same number (`qA_start`), so it is not stricter than the compiler.

**SIGTERM, RAN.** Right already: one or two signals while the parts are written (-15, all parts); a signal before the first pause (-15, only `broken.json`, as the page says); a runner with a handler of its own (its exit code, parts saved if its handler raises; with SIG_IGN the tour goes on as before); a closed or broken stderr; forty signals at moments around an error of the tour's own (always both parts). Found:

| | Found | Now |
|---|---|---|
| **C8** | **Without any stderr the worker lived on.** Started with `2>&-`, `sys.stderr` is `None` and not a closed file; the error from that took the place of the kill, and the process went on with exit code 0 | the kill comes in any case |
| **C9** | A second signal shortly after the first, while the tour was still clearing up (`finally`), ended the process at once and **all parts were lost** | noted only, if the first is still on its way out; any other second one and every third one during the tour ends it at once |

*Not tried:* a stderr that somebody holds open and does not read. Once the pipe is full, writing a message waits for ever; only a hard kill helps then. It needs a part that could not be saved as well.

**The planner count, READ.** It would answer both questions. R is the right number: in the start grasp only the upper face can be turned, so only U2 can come directly after such a receive. Three remarks:

1. **942 of the 1,116 plans are not needed.** R and E use only the 58 rows, and the other 942 first parts cannot be refused for this reason. 58 x 3 = **174 plans, at most 232**, give the same R, the same E and the same table. How the first part ends in all 1000 is good to know, but decides nothing.
2. **E from plan 4 is an upper limit.** Plan 4 asks for arm B's last joint to be back at 0 before U2 is added, but at most 180 degrees after the change of its pads is enough. So "E above 0" from plan 4 does not show that way 1 costs something. In plan 3 the joint has to be looked at in every operation, not only at the end.
3. **The time is not supported by its source.** 0.07 s per plan is measured, but with G4's own search and without the demand to end at the start. The factor of twenty is a guess, and "about 15 minutes" has no source at all: 1,116 plans are 1.3 minutes at 0.07 s and 26 at 1.4 s. The run of 2026-12-24 (300 plans of this kind, `results/return_home_2026-12-24.json`) did not write its time down. For 174 to 232 plans the same guess gives 4 to 6 minutes (`INFERENCE`). The stop after one hour is what protects the user; it should stay.

**The question to the user, in place of the one in section 3** (`PROPOSAL`, not asked):

> May I let the planner work out at most 232 movement plans on paper for the camera tours, to count how often a tour would have to stop because of a half turn, and whether that can be avoided without extra movements? No simulation and no robot tour. I expect a few minutes on this laptop, but nobody has measured it; after one hour I stop it. Afterwards I show you the numbers and you choose.

**Tests, RAN, in a copy of my own:** the six stand-in files 264, `test_closing_d63.py` 16, the new file 20: **300 passed, none failed.** With `keep.py` as it was, 2 of the 20 fail (C8, C9); the other 18 show what was right already. Not run, as ordered: the three planner files.

## 7. `keep.py` read once more, for G5's runner (2027-01-01)

Read: the repairs C8 and C9 (`4fcefe7e`), by an AI assistant who wrote nothing of D63. No simulation, no MuJoCo, no planner. C8 (no stderr at all) is right. C9 was right as far as it went, but two places were left where a normal kill cost **every** part (`FACT`, RAN):

| | Found | Now |
|---|---|---|
| **C10** | **Two signals within microseconds.** `timeout` sends SIGTERM to its child and then to the child's group, so the child gets it twice. If the second came while the handler was still dealing with the first, it was neither the first nor "on its way" and ended the process at once: **51 of 200** tours lost everything (gaps of 0 to 38 microseconds) | noted only; 0 of 200 lost |
| C11 | A signal between an error of the tour's own and the first line that saves its parts: the signal's exception left `tour` past the saving | the parts are saved then too |

Tests: `test_integration_d63_keep.py`, 3; all three fail with `keep.py` of `4fcefe7e`. `test_closing_d63.py` and `test_closing2_d63.py` pass as before (36). These two repairs have been read by nobody else yet.
