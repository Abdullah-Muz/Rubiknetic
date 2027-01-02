# G6 run A: one stored plan compiled in the guard. May the user be asked?

2026-12-26. Independent. Subject: `g6-offline-tools` at `56e35b7a`: `G6_COMPILE_ONE_PLAN_2026-12-26.md`, `g6_compile_one.py`, `g6_compile_one_inside.py`, the change in `g6_guard.py`, `test_d49_compile_one.py`. UNSCORED.
Nothing was compiled; MuJoCo, planner and compiler were not loaded. The author's toy stood in for the compiler.

## Result: CHANGES NEEDED FIRST

The question is well put, the comparison is complete, and the guard is as tight as before. **Two things must change before the run,** both small (C1, C2). The user can be asked now if the question names C3; the run waits for the changes and a short look at them.

## Findings by weight

**C1 (must). The run card does not say how the run is kept alive.** It says only that somebody must. A command in a session here moves to the background after about three minutes and ends with the session or its low-memory protection; aiming step 2 was lost in that way (P-255). Run A takes a quarter of an hour, may take an hour, and has one try.
Change: start it separated from the session, with its output in a file, and only look from outside:
```
cd /mnt/c/dev/Rubiknetic_wt_g6_offline_tools
setsid nohup nice -n 15 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_one.py --model /mnt/c/dev/Rubiknetic --run --approval P-NNN > ~/g6_run_a.log 2>&1 < /dev/null &
```
as a script file started through `wsl`. `FACT`: I tried this with a shell that only slept: it went on after the starting `wsl` command had ended, and nothing was left behind. The guarded process still belongs to its caller, so nothing can stay without an owner. Write down the caller's process number; to stop it, end that process. At most it lasts two hours (one of work, one halted).

**C2 (must). If nobody reads its output any more, the compile is ended and the try is used.** `FACT`, tested: the line of every minute goes to standard output; if that is closed, the error goes up through `call`, the process is killed, and the outcome is PROGRAM ERROR.
Change: an `OSError` while telling is ignored, in `tell` of `g6_compile_one.py`, better also where `g6_guard` calls it. The two prints at the end come after the result file is written and do no harm. With C1 this case is unlikely, but one line removes it.

**C3 (for the question to the user). His other projects.** The page forbids only another simulation of this project. Say in the question whether it may run beside his other projects. Two facts for it: it needs 5,000 MB free at the start and halts below 2,500 MB; and the guard binds its process to **processor 0** (`g6_guard_child.py`), with nice 15. I measured 92 % of that processor over 11 seconds at a load of 2.6. If something else keeps processor 0 busy, it can become much slower, and the hour counts waiting as well. Then the try ends as NOT FINISHED.

**C4 (small, do it with C2). SIGTERM is called PROGRAM ERROR.** `FACT`, tested. The page says "ended from outside: NOT FINISHED". That holds for SIGKILL only.

**C5 (small). The dry run ends with 0, the code of SAME,** also when it says "a run would be refused now". Tested. Give it another code, or write in the run card: read the file, never the code alone.

**C6 (wording). If the planner inside plans other steps, the outcome is 44, not 41.** The compiler then refuses its input ("the frozen planner plans other steps"). That would be a real difference between inside and outside, called a program error. One line in section 3: 44 with these words is to be read as DIFFERENT, planner's part.

## 1. The guard

**As tight as before.** The inside is unchanged (same hash). `pause` and `tell` exist only on the caller's side and are off unless asked for; the way of real solves (`RunGuarded`) does not pass them. 106 earlier tests of the guard pass.

**The halt works:** by reading and by the author's tests, which halt a real process and see its state.
- Halted time is not counted twice: short looks are added by `_Halt`, longer gaps by the clock.
- Never before "ready"; the reason (P-229) is right.
- **Nothing is left behind:** a halted process ends with its caller and at the caller's word, because both use SIGKILL, which also ends a halted process. Tested by the author for the caller's death.
- Not counted toward the longest halt: a time in which the caller itself stood still. Harmless.

## 2. What can reach the process

- **The stored plan: no.** Not among the files, by name or hash; no file can be opened after "ready".
- **Its numbers: not in the input.** The input holds only three different decimal numbers, -1, 0 and 1. The author searches 2,525 long numbers of the operations; only 15 different ones are shorter.
- I also searched the **files that are handed in,** which the program does not do. Five of the 2,525 numbers stand in `reach.json`. That is the table of grasps, and the ordinary compile used it too. No concern; worth a sentence on the page.
- **The state of the cube and the turns: yes, openly.** `read_state` is the true start state of this stored plan, and turned round the solution is its scramble. For run A that is acceptable, because its question is whether the same input gives the same plan, not whether the process is kept from the truth.
- **The planner's steps: acceptable.** They name grasps and order, no joint and no waypoint. The planner inside has to find the same steps itself, otherwise nothing is compiled.

**What this takes away from the result:** SAME will not show anything about reading, solver or the camera route, nor that nothing leaks in a real solve. And the equality of `steps`, `plan_cost` and `unrun_edges` is no separate finding: a plan with other steps would not come out at all. The finding lies in the operations.

## 3. Does SAME mean the same plan?

**Yes.** `FACT`, tested: I changed each of the 4,803 values of the stored plan once, by the smallest step or the kind of number, and every change was seen. A new or a missing field is seen as well. No field holds a time or a date, so nothing must differ by itself.
- Left out: `seed` and `note` in `meta`, and whatever else stands in the new `meta`. There it now says `hold`, which the stored plan does not have. The hold is fixed to one layer in the program and does not change the compile. No relevant difference can hide there.
- SAME also needs the static check outside. An error in the comparison cannot become SAME or DIFFERENT; the plan is kept, so the comparison can be repeated.

## 4. Outcomes, tries, refusals

Complete, with C4 to C6. "To the last digit" is right: a tolerance chosen afterwards would be worth nothing, and the short start gave no reason for one.
- **One try:** a result without an end counts as a try, a torn file too. A second yes gives a second try, as intended.
- **The yes:** asked from `main` on the server. With the real log P-258 is not taken for a yes, although it names the plan, and P-253 does not name it.
- Two starts within the first half minute would both pass the check for an earlier try. Start it once.

## 5. The tests

They notice what matters: one last digit, a missing operation, a changed search, a kind of number, no plan, a failed check outside, halting, the caller's death. They did not notice C2, C4 and C5. The start file `g6_compile_one_inside.py` itself runs in no test; it has two lines, and the second real start went the same way without them.

## What I tried, and what not

- **Own:** 9 tests with toys, all pass: every value compared; fields left out; closed output; SIGKILL and SIGTERM; code of the dry run; the yes from the real log; private names (34 names in three sentences, cleaned twice); the share of the processor. Beside that the search in 49 handed-in files, and the separated start. As only this page was to be written, they are not in the repository.
- **Author's:** `test_d49_compile_one.py` 25 passed; `test_d49_guard_review.py` and `test_d49_compiler_guard.py` 106 passed, 4 left out because they load a planner.
- **Not checked:** the real compile; its time and memory in the guard; what the timer's callback costs; the plan's static check on a newly made plan.
- One command of mine ran longer than three minutes and moved to the background; it ended by itself, and I shortened that test. No command was refused.
