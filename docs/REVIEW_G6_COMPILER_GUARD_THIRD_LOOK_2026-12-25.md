# Third look: the clock repair, and the short real start

2026-12-25. Independent. Subject: `g6-offline-tools` at `00c915b4` (base `c9887999`), this change only. Before: `REVIEW_G6_COMPILER_GUARD_SECOND_LOOK_2026-12-25.md` (`65d31f8a`). UNSCORED.
Own tests: `docs/review_g6_compiler_guard_2026-12-24/test_third_look.py`, 95, all pass. Toy programs only; no planner, no MuJoCo, no real start.

## Result

**The short real start is READY to be run once.** S1 is closed. From "ready" on the guard is as strong as before; the one new quiet answer (`gettid`) gives nothing away.
"Ready" means: I know of no call that would stop it. Whether there is one, only the start can show; the user's yes for it is not given by this page.

## The six questions

**1. The clock: right.** `FACT`, tested.
- It answers while loading. After "ready", 15 clock numbers, `gettimeofday` and `time` are refused and nothing is written; 23 other calls that tell the time, wait, or set a timer end the process, `clock_getres`, `clock_nanosleep`, `timer_create`, `timerfd`, `poll`, `fstat`, `perf_event_open` and the x32 number among them.
- The library's own fast way (vDSO) finds the emptied pages and asks the kernel, which refuses. The time instruction stays switched off, and new machine code cannot be made.
- While loading only the three clock calls are new. No timer can be set up then that would go off later (9 calls tried).
- Two filters, asked from outside before the input goes. With one filter the caller refuses. My earlier trick (a filter of one's own in the place of the second) is caught now, because the process also checks that the clock is gone.
- `disk=False`: unchanged by reading (same filters, same order, `gettid` still ends it), and the author's test and 79 tests of the earlier guard pass.
- Small: "Python's own clocks stand still in both phases" is true for the module `time`. `datetime.now()` is C code and has the real time while loading; after "ready" it says 1970. No harm.

**2. `gettid`: acceptable.** The author asked for this look; I agree with the choice.
- *What a program gets:* always "not permitted", nothing written. Eight neighbours (`getpid`, `tgkill`, `set_tid_address` and others) still end the process.
- *Can the C++ library go on?* `FACT` from the machine code of `__cxa_guard_acquire`: the number is asked at the first use of a static variable, stored beside it, and compared only if that variable is just being set up. The lock itself is an ordinary mutex and does not use the number.
- *With two threads* both would have the same "number". The library would then take the second one for the first, report a recursion and **end the process.** That is a stop, not a wrong lock and not a hang. A second thread is impossible anyway (`clone`, `clone3`, `fork`, `vfork` tried in both phases).
- *`abort()`* asks for the same number. It still ends the process: the next call, `getpid`, is forbidden (tested in both phases).

**3. The timer that says 0: harmless.**
- `FACT`: no program of the compiler, of the gate or of `gap_check.py` reads `MjData.timer` or the timer function. The caller's time limit is measured outside.
- `FACT` from the machine code: 19 functions of the library use the timer, all of them simulation, collision and set-up functions. That they only fill the statistics is what MuJoCo's source says; I followed it in `mj_collision` only in part (`INFERENCE`).
- The Python function cannot raise an error and touches nothing. Python's lock can be given back and taken again after "ready" (tested without MuJoCo). It costs a little time in every collision check: about ten places call it. My estimate is a few per cent at most; not measured. The start cannot show that; stage 3 can.
- The same three lines are not used outside the guard, so plans from inside and outside are compared in stage 3 with that difference too.

**4. `rubiknetic.cube_solve`: acceptable.** It brings the solver (two-phase, own code) and the 54 letters. No scramble, no file, no chance, no network (imports listed by a test). The process could solve the cube **that was read**; it gets that solution anyway. The solver's tables are built only when it is called, and nobody calls it.

**5. Private names: replaced, with two small gaps.**
- Tried with five made-up names (capitals, a blank, an umlaut, two letters, two dots) in six sentences: all replaced. Paths of the machine and names inside the model too.
- A dying process's own words are in `GuardFailed.said` only: not in the text, the traceback or the arguments, so in no record.
- **Gap (low):** the guard cuts a message after 400 or 600 letters **before** names are replaced; a name that was cut in half stays. A folder's name alone stays as well.
- **Gap (known, open for stage 4):** an error in Python form still carries a name into a solve's record. The page says so.
- So: read the result file once before it is committed.

**6. Other calls of this kind: none found.** My way was the other one: all outside symbols of the library and its Python parts, then backwards from those that can lead to a refused call.

| Can lead to | Who | For the start |
|---|---|---|
| `sysconf` (number of processors) | building models, batches | while loading only; works (tested) |
| new threads | thread pools of model building and batches | off by `usethread`, batches not used |
| opening files | loading models and plugins; the log | while loading only; the log is a forbidden write |
| clock | model building, the default timer | answered while loading; timer replaced |
| time of day, local time | qhull's reports, the log | goes on without an answer |
| printing | warnings, qhull's errors | see below |

After "ready" the compiler uses `mj_kinematics`, `mj_comPos`, `mj_jacBody`, `mj_collision`, `mj_geomDistance` and small mathematics, and builds no model and no `MjData` (read).

**The log, looked at more closely,** because one warning ends the process: MuJoCo has written 4,092 warnings in this project's log files. 4,091 are "Attaching a spec with an empty prefix". `FACT` from the machine code: it comes only with an empty prefix. The nine models of the compiler are built without the cube, and both attachments use the prefix `B_`. So it does not come here. The last one is a numerical warning of a simulation step.

## Small things

- **The number of a forbidden call can be missing:** the kernel drops log lines after about ten such ends within a few seconds. That happened in my tests. A single start is not touched by it.
- A C function made by `ctypes` ends the process while loading. No program on the list makes one.

## Tests, limits, deviations

- **Own:** 95 passed. My file of the second look on the new state: 40 passed, 2 fail as they should (the clock is refused while loading; a program left out is not missed: both are repaired).
- **Author's tests:** 165 passed, 0 failed, in 5 files; 9 left out because they load a planner (8 in the three files about the compiler, 1 in `test_d49_guard_review`).
- **Not checked:** the real start; MuJoCo's callback itself; the time it costs; whether plans stay the same; the other test files.
- **Correction of my second look:** I wrote that at least two of the author's tests had loaded the planner in child processes and that no plan was made. That was not complete. `test_the_reviewers_six_states...` in `test_d49_guard_review` also ran then. It loads the planner for long solutions and makes plans for six made-up readings, without MuJoCo and without the compiler. That was against the rule of that task. This time it was left out.
- No command was refused.
