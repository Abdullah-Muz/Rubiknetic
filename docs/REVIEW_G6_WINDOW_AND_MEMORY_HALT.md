# G6: one window (042e39d0) and the memory halt in the runner's record (5ea8a3f8)

2026-12-26. Two separate looks. Nothing real was run: no MuJoCo, planner, compiler or simulation; stand-ins, and the real guard with a toy. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
Own tests: `docs/review_g6_window_and_memory_halt_2026-12-26/test_window_and_memory_halt.py` (10, all pass; "finding" means the weakness is there).

## 1. Verdict

| | Verdict |
|---|---|
| **A. One window** | **READY with `042e39d0`.** `5ea8a3f8` changes no file that these runs use, so it is equally good for them |
| **B. Memory halt** | **MAY STAY.** Two things before it is connected (B1, B2), one sentence in the draft (B3) |

**One warning for today:** do not run `test_d49_one_window.py` while the aiming launcher is open, and it is open now (A1).

## 2. A: one window

**N1 to N3 are closed** (`FACT`, tried).
- **N1.** The lock belongs to the living process. After a hard kill it is gone, even if a child lives on. Of several that begin together at most one gets through; it can happen that none does, and then one starts again.
- **A refused start is free.** The lock is asked for before anything is written: no file, no try.
- **N2.** NOT MEASURED (54) stands apart from GAPS BAD.
- **N3.** A signal during the writing no longer loses the plan. The two gaps that are left are named openly and are small enough.

**N4, "stop and report":** clear at the first time, for the four words it names. Not clear in three cases:

| Case | What the window says | What to do |
|---|---|---|
| The same command once more after NOT MEASURED | only REFUSED, "a try was made already" | report |
| NOT FINISHED because the time was used up; PROGRAM ERROR | STOPPED, no further step is begun | report |
| Run B, anything but SAME | the same | report |

**Rule for whoever sits at the window: anything but "EVERY STEP HAS ITS ANSWER" or "ALL SAME" is reported.** The only exceptions:
- the window was closed, or the run was cut off from outside: the same command goes on;
- REFUSED because something else is running or memory is short: wait, then the same command.

**The name `replay_g6_compile.py` is honest enough.** Its first line says that nothing is replayed, and why it has the name. It lives exactly as long as the run.

**Can the new detection block somebody for nothing?** Yes, in two ways. No try is lost by either.

- **A1. The author's own test can disturb the aiming runs.** `test_d49_one_window.py` starts small processes named `run.py`, `replay_aim_tours.py`, `aim3_launch.py` and so on, in a folder with the project's name. The aiming launcher takes them for real runs: before the first flight of a command it refuses, between flights it waits (`FACT`, by reading `73c70220`). I left these cases out. `PROPOSAL`: look the names up in a made-up list of processes, not in real ones.
- **A2. A command that only reads such a file stops our sequence.** Any program of the project whose command line holds "python" and, for example, `.../run.py` counts as a run while it lives (`FACT`, tried). If that is the second in which the next step begins, the sequence ends with REFUSED, and a night is lost. `PROPOSAL`: between steps ask again for some minutes before giving up. Until then: other agents stay quiet while a sequence runs.

**The two questions:** all my points are in, and they are plain enough to decide from. Two small things:
- Question 2 should also say that the laptop stays plugged in and awake.
- Question 1 says "the distances between the arms and the cube". The table, the stand and the arms to each other are checked too: "the distances along each plan" is enough.

## 3. B: the memory halt

**What is right** (`FACT`, tried with the real guard and by reading)

| Question | Answer |
|---|---|
| Is "bound" a safe sign? | **Yes.** The process asks to be ended with its worker, checks that twice, the second time after giving up its rights, and only then sets its first filter. I halted it in the first moment in which "bound" showed and killed the worker: it ended |
| A process in its first moment | It is not halted. While it starts it ends with its worker or notices that the worker is gone. When the worker is halted, it gets no input, so it can only finish loading |
| Halted, continued or ended separately? | Worker first, then the guarded process, always. One that is missed at the pause is caught at the next reading. One case is open: B2 |
| Can one stay behind? | Not while the runner lives, and not after the worker's end. If the **runner** is killed during a pause, both stay halted. That was so before for the worker. The next start names the worker, and ending it ends the other one too |
| Only our own processes? | Yes: child of our worker, and the name of the guard's program |

**The guard's own halt is left out: the reason is right.** With it, a shortage from outside would be written down as a failed start. **The record shows every halt:** the line "pause" shows it still running, the next line shows it halted, and one that could not be halted shows as not halted.

**Findings, by weight**

- **B1. If the system itself kills the compiler, the solve counts as our failure** (`FACT`, tried).
  - The worker lives on, writes a failed start and ends in good order. The rule accepts an outside crash only if the **worker** was killed.
  - `INFERENCE`: this will be the more frequent case during a compile, because the compiler (528 MB) is a little larger than the worker (513 MB), and the system takes the largest.
  - The page says that one rule now decides for the whole solve. For this case that is not so.
  - It is strict against us, so it is not unfair. But it must be said, in §5.4 and in the question to the user. The alternative, counting it as an outside crash under the same proofs, is a change of the rule and his decision.
- **B2. A halted compiler that is missed when the pause ends stays halted** (`FACT`, with made-up readings). One failed look into the kernel's tables is enough. The worker goes on, its clock runs, and after the time limit it is a failed start. The record shows it, but nobody acts. Rare. `PROPOSAL`: at every reading "run", continue whatever is still halted.
- **B3. The added sentence changes no rule that the user has decided, because he has not decided this one yet** (V3-14 is still "the user answers", question 6). But it does more than it says:
  - §5.4 speaks of "our worker, swap included, not larger than 1.5 times its plan". Now worker and compiler together are measured. A stop at low memory can become our own fault by that: 0.6 GB alone is an outside crash, 0.6 and 0.9 together is not. This is right and strict, but it belongs in §5.4.
  - "Counted and paused" should be "counted, paused and ended".
  - **Question 6 should carry both points** when he is asked.
- **B4. Small.** "The next reading, 5 seconds later" holds only below 3 GB. Between 3 and 6 GB it is 30 seconds. Harmless, because a starting process takes little.

## 4. What I ran, and what not

- **Own:** 10 passed.
- **Author's:** `test_d49_guard_memory.py` 10, `test_d49_one_window.py` 17 of 28 (without those with launcher names, A1), `test_d49_compile_long.py` 55, `test_d49_run_b.py` 13, `test_d49_v31_rules.py` 47, `test_d49_interruptions.py` 36: all passed. That last file needs the project's `src` folder named in the path; my first call without it did not load.
- **Not run again:** `test_d49_compile_one.py`; the two forbidden files; the 11 cases of A1.
- **Not checked:** real windows; the aiming launcher beside a real run of ours; the memory halt in the whole runner with a camera solve; real shortage of memory; the system's choice of whom to kill.
- No command was refused, and no bare Python was started.

---

# Last short look at 679dfc3c, 2026-12-26

**READY with exactly `679dfc3c`,** for run B and for the long plans. **`test_d49_one_window.py` may be used again,** also while the aiming launcher works.
New tests: `test_last_look.py` in the same folder (9, all pass). Of my ten earlier ones, three fail now, as they should: those weaknesses are gone.

## 1. The barred test

Read first, then run once: 18 passed; the aiming launcher and its planning went on.
- **By name:** its small processes are called by `-c` or `step.py`. Neither these nor their texts hold a name of the launcher's list at `73c70220`. A check inside the file refuses every other start.
- **By memory map:** every small process shuts MuJoCo out in its first line, before anything else is loaded.
- `test_d49_seeing.py` starts nothing but git; all names stand in made-up lists.

## 2. The waiting of later steps

| Question | Answer (`FACT`, tried with stand-ins) |
|---|---|
| Can it use a try? | No. Nothing is written before the step begins. A window closed during the waiting leaves no trace |
| Can it hang? | No. It gives up after 10 minutes. It does not wait at all for something that does not pass by itself, such as a used try or a missing yes |
| Can it begin beside another run? | Only after a question that found nothing. A run that begins in the few seconds after that question is not seen; that was so before. The lock is held during the waiting, so no window of ours comes in between |
| Can it and the aiming launcher wait for each other for ever? | No. Ours gives up after 10 minutes, and then the launcher goes on |

The rule "report anything but the good end" now stands at the end of every window, once, with both exceptions. It is right and clear.

**The "run" branch in `tick`** is right. It continues only a guarded process that is halted, and only at a normal reading. In a solve nobody else halts it.

## 3. Points a and b in §5.4

**Both are stated fairly:** what happens today, what speaks for the other way, that the compiler is the more likely victim, and that nothing is decided. The numbers fit the runner's own estimate (1,003 and 1,484 MiB planned).
One word in `G6_DECISIONS_FOR_USER_2026-12-24.md`: point a says there only "it should be rare". `PROPOSAL`, before he is asked: add "if it happens while a plan is being made, the planning program is the more likely one to be ended". This does not concern run B or the long plans.

## 4. What is left, and may stay for these runs

1. **A window that vanishes without any signal during the 10 minutes of waiting is not noticed** (`FACT`, tried). The run would then begin and go on without a window. It would still hold the lock, be seen by the aiming launcher and end at its limits. A closed window normally sends a signal, and that ends the step. To repair it, ask for the window once more after the waiting.
2. **The commit in the result is the one from before the waiting.** Nobody should work in that folder during a run anyway.

## 5. When no further look is needed

- The runs start from `679dfc3c`, or from a later commit that changes only pages (`.md`) or tests.
- **A look is needed again** if one of these changes: `g6_compile_one.py`, `g6_compile_long.py`, `g6_run_b.py`, `replay_g6_compile.py`, the window scripts, the start files, the guard and its inside, `gap_check.py` and the two D62 programs it loads, or a file on the guard's list.
- Leave the two points of section 4 alone until after the runs. A repair now would cost another look and gain little.
- Before the start the dry run once more, when the aiming runs are over. It says whether a run could begin.

## 6. Ran, and not checked

- **Author's tests, all passed:** one window 18, seeing 23, guard memory 11, long plans 55, run B 13; `test_d49_compile_one.py` in two parts, because the whole file takes longer than one command may: the first 29, then 24 chosen ones, of 49 in all. I did not check that every case was in one of the two parts.
- **Not checked:** real windows; the real compiler and gap check with these programs; the aiming launcher beside a real run of ours; the memory halt in the whole runner.
- No command was refused, and no bare Python was started.
