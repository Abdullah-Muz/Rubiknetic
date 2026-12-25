# G6: the guarded process for the compiler

2026-12-24. **UNFINISHED.** UNSCORED; `PROPOSAL`; NOT IN FORCE. **Stage 1: page, code and tests with a stand-in compiler. Not connected; the real compiler and MuJoCo were never started in it.** It extends the guard for reader, solver and planner (`G6_GUARDED_PROCESS_2026-12-24.md`), whose section 6 was the first sketch.

## 1. What it must stop

| Danger | Why it matters | How |
|---|---|---|
| **the true state of the cube** | the plan must follow from the reading alone | the process gets the planning result as bytes and nothing else: solution, steps, hash of the reading. The scramble, the list, seeds and the run folder are never handed over, and none of their files exists inside |
| **other plans' files** | a solve must not learn from another one | not inside. The check after compiling reads the plans of D10 and PR2 (for arm A's start posture) and calls the generator of scrambles (`FACT`, read): **so this check runs outside, in the caller,** on the finished plan |
| network, other programs, signals, the caller's memory and environment | as before | as before |
| writing outside its folder | leftovers for the next solve | it can write nowhere at all; the reply goes through the pipe |
| hours without an end, memory without a limit | 38 to 85 minutes for one long plan | the caller's limits of time, processor time and memory, as before |
| **a process that nobody owns** (P-229) | a helper held memory for good after its runner had died | the kernel ends it together with its caller, in every phase (tested, section 4) |

## 2. What the first guard already gives, and the one difference

**Reused without change:** the caller's side (one process for each call, input only after "ready", limits, halts of the caller not counted, own reason for every failure), the new root without files, no rights, no network, fixed addresses and clock, the end together with the caller, the list of 18 allowed calls.

**The difference: MuJoCo reads the robot model with its own C code,** so there must be files while it loads. Two phases instead of one:

| Phase | Allowed | Input there? |
|---|---|---|
| 1. loading: compiler, robot model, planner's tables, the stand's scene, which the compiler would otherwise open at its first carry | the 18 calls **and reading files,** but only the pinned ones: they are compared with their SHA-256, copied into the new root, and that root is made read-only. No other file exists there. Opening for writing ends the process | **no** |
| 2. from "ready" on: compiling | the 18 calls only, the same list as for the reader. Any file, even a pinned one, ends the process | yes |

Before it sends the input, the caller looks from outside whether the second filter is really on (the kernel counts the filters of a process).

## 3. What it cannot prove

1. **That MuJoCo lives with these calls.** Never tried. Likely trouble: MuJoCo uses several threads when it reads meshes, and a new thread is not allowed. Then loading ends with a reason; the list must be widened openly, call by call.
2. That the plan is right. It shows only where the answer cannot come from.
3. While loading, a program that means harm could spoil the second filter; the count from outside shows that one is there, not what it says. The guard is built against mistakes. The compiler's files are frozen and pinned.
4. MuJoCo, numpy and scipy are trusted, not compared by hash. The kernel is trusted.
5. **When memory gets short, the runner halts its worker, not this process.** It goes on computing within its own limit (proposal 1,500 MB; compiling alone needs about 660 MB). To halt it as well, `g6_interruptions.py` would have to know it: stage 2.
6. That a compile inside gives the same bytes as outside. That is the test of stage 2: the ten plans of round 3. It compiles, so it needs the user's yes.

## 4. Files

| File | Change |
|---|---|
| `g6_guard.py`, `g6_guard_child.py` | the two phases, for a program that says it needs files (`disk=True`). For reader, solver and planner nothing changes |
| `g6_compile.py` | `compile_from_reading` in two halves: inside (plan again, compile) and outside (the check that reads other plans). Its switch stays False |
| `g6_compile_inside.py` (new) | what is loaded inside |
| `g6_integrity.py` | the new file on the pinned list |
| later, for the connection: `g6_camera_g5.py`, `g6_interruptions.py` | not changed now |

**No frozen, planner or controller file changes.** They are read, pinned by hash, and copied into the process.

## 5. Stages

| Stage | Content | Needs | State |
|---|---|---|---|
| 1 | this page, the two phases, stand-in compiler with the real planner, no process without an owner | nothing | **UNFINISHED, paused:** page, code and 30 tests are there and pass; two older guard test files were not run again on the last state; not reviewed |
| 2 | the real compiler loads inside (no plan compiled): which calls, how long, how much memory; halting it when memory is short | a free machine; loads MuJoCo | open |
| 3 | round 3's plans inside against the stored ones, byte for byte | the user's yes; 11 to 21 minutes for each plan of six turns | open |
| 4 | connection, then a review | G5's parts | open |
