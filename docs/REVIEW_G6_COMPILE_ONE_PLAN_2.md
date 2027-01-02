# G6 run A, second look: may the one try be made?

2026-12-26. Independent. Subject: `g6-offline-tools` at `cd592e40` (first look: `56e35b7a`, `REVIEW_G6_COMPILE_ONE_PLAN.md`, `3108b781`). UNSCORED.
Nothing was compiled; MuJoCo, planner and compiler were not loaded, and no window was opened.

## Result: READY for the one try with exactly `cd592e40`

No change of the program is needed. **One step before it** (section 6): try the window with a sleeping command first. It answers the only question about the way of starting that no test here can answer, and it costs nothing.

`FACT`, by git: the guard (`g6_guard.py`, `g6_guard_child.py`), `g6_compile.py`, `g6_compile_inside.py`, `g6_compile_one_inside.py`, the start program, the stored results and plans are unchanged since `56e35b7a`. In `g6_compile_one.py` the input, the search in it, the comparison and the approval check are unchanged. The commit is on the server.

## 1. My points

| Point | State |
|---|---|
| C1 how the run is kept alive | settled in another way: a visible window of its own instead of a hidden, separated start. That is better: the user sees it and can end it |
| C2 closed output | settled: tested with a real closed pipe; the run went on to SAME and the log was complete |
| C3 other projects, processor 0 | settled: the user was asked (P-262); the idlest processor is taken |
| C4 SIGTERM | settled: NOT FINISHED |
| C5 code of a dry run | settled: 45 |
| C6 planner plans something else | settled: 44, with `read_as` |

It is so that two of my nine tests now fail, exactly the two for C4 and C5. The one for the closed output still passes, because it hands its own broken function to the guard, which was not changed; that is formal.

## 2. Unread output and a window that is gone

**They cannot be mixed up.** The question for the window goes to the terminal of the session (`/dev/tty`), not to the output. With all three handles led elsewhere the answer is still "there is a window"; without a terminal it is "none" (both tested).
Known and small: one single failed question ends the run at the next minute. That needs a fault of the system; I found no ordinary way to it.

## 3. Is the result always written, and is anything left?

- **During the compile and the comparison: yes.** A signal gives NOT FINISHED, the guarded process is ended first, and a second signal is ignored while the result is written. The author's tests with a real terminal show it for a closed window, Ctrl-C and a signal.
- **Two gaps, both tiny; they may stand:**
  1. A signal in the last fraction of a second, while the result is put together, still ends the program (tested). The file then says BEGUN, NO END, **but the plan has been kept** in `runs/compile_one/`. The comparison can be made again from it; that is no new try.
  2. If the disk refuses the file for the finished plan, the program ends with 44 and the plan is lost, because the comparison comes after the writing (tested). It is a new file, so this is unlikely. Before run B the order should be turned round, or the writing repeated for some seconds.
- **Nothing is left behind:** the guarded process ends with its caller in every case.

## 4. The processor

**The guard is not loosened.** It still takes the lowest processor that its caller may use; the caller only gives up those below the chosen one. No barrier changes. With the highest processor, which watcher and process then share, the process still got practically all of it.
**One sentence on the page is wrong:** "the number of the processor stays hidden from the process as before". `FACT`, tested: a program can read it without a call to the kernel, before and after "ready". The guard's own page says so too, and relies on the number being the same in every call. Now it says which processor was idle. For run A that is harmless: it tells nothing about plan or cube. `give_processor` should not be taken over for real solves without a thought about this.

## 5. The start

- `g6_run_a_window.sh`, run with a stand-in for Python: it starts exactly the command of the run card, once, in the right folder, with nice 15, one thread, the row and plan 528164, and it has a terminal. It has no Windows line ends. (The author's test for that reads the file as text and could not see any.)
- Without a terminal a run is refused with 43, and the try is not used.
- **P-262 is taken for the user's yes to `seq_528164`,** and for no other plan. **The try is unused.** Dry run at 03:41 local: "A run could begin.", code 45; 84 files pinned, 8.9 GB free in Windows.

## 6. What could still waste the one try

1. **The window belongs to whoever opened it.** `INFERENCE`: a window opened from a session might be ended together with the call that opened it. So first open the same window with `wsl -d Ubuntu-24.04 -- sleep 300`, let the call end, and look after two or three minutes whether the sleep is still there. Then close the window and look whether it is gone. Only then the run. If the first part fails, the user opens the window himself.
2. **Keys and clicks.** Ctrl-C in the window ends the run. Marking text with the mouse holds the output; the run does not suffer from that for a long time. Best: do not touch it.
3. **Sleep.** Mains power, lid open, no sleep, no restart for updates.
4. **Memory.** Halted below 2,500 MB, ended below 1,000 MB. Do not start anything large.
5. **Our own work.** No simulation of this project during the run (P-262: before the aiming tours, not beside them). The program looks for one only before it begins.
6. **Two starts.** Open the window once.

**Afterwards** read `results/g6_compile_one_528164_<time>.json`, not the code. With BEGUN, NO END look into `runs/compile_one/` first: if a plan is there, the comparison is still possible. Do not start again on your own in any case.

## What I tried, and what not

- **Own:** `docs/review_g6_compile_one_2026-12-26/test_second_look.py`, 9 tests, all pass (`OPEN`: passes while the gap exists); `test_first_look.py`, 7 pass and 2 fail as described. One dry run with P-262.
- **Author's:** `test_d49_compile_one.py`, 38 passed.
- **Not checked:** the real compile, its time and memory; a real PowerShell window, its closing, and whether it outlives the call that opens it; the other nine plans.
- Three of my tests were wrong at first (one ended itself by its own signal, two expected the processor's number to be hidden); corrected. No command was refused.
