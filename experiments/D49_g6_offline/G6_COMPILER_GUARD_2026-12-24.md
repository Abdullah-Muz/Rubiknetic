# G6: the guarded process for the compiler

2026-12-24. UNSCORED; `PROPOSAL`; NOT IN FORCE; **not reviewed.** It extends the guard for reader, solver and planner (`G6_GUARDED_PROCESS_2026-12-24.md`), whose section 6 was the first sketch.

| | |
|---|---|
| **Built** | stage 1: the two phases, the compile step cut in two halves, tests |
| **Has run** | the guard with a **stand-in** for the compiler; the real planner; two real plans of round 3 and the largest of round 2, handed out by the stand-in |
| **Has never run** | **the real compiler and MuJoCo inside the guard.** Whether they live with the allowed calls is not known |
| **Connected** | no. `READING_COMPILE_ENABLED` is off, `g6_camera_g5` still lists the part as missing |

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
| 2. from "ready" on: compiling | the 18 calls only, the same list as for the reader. Opening any file, even a pinned one, ends the process | yes |

Before it sends the input, the caller looks from outside whether the second filter is really on (the kernel counts the filters of a process).

## 3. What it cannot prove

1. **That MuJoCo lives with these calls.** Never tried. Likely trouble: MuJoCo uses several threads when it reads meshes, and a new thread is not allowed. Then loading ends with a reason; the list must be widened openly, call by call.
2. That the plan is right. It shows only where the answer cannot come from.
3. While loading, a program that means harm could spoil the second filter; the count from outside shows that one is there, not what it says. The guard is built against mistakes. The compiler's files are frozen and pinned.
4. MuJoCo, numpy and scipy are trusted, not compared by hash. The kernel is trusted.
5. **When memory gets short, the runner halts its worker, not this process.** It goes on computing within its own limit (proposal 1,500 MB; compiling alone needs about 660 MB). To halt it as well, `g6_interruptions.py` would have to know it: stage 2.
6. That a compile inside gives the same bytes as outside. That is the test of stage 2: the ten plans of round 3. It compiles, so it needs the user's yes.

## 4. What was tried

### Ways to learn the true state, the scramble or its solution

`test_d49_compiler_guard_leaks.py`: a caller holds a secret in all the places below; a hostile stand-in looks for it while loading and after the input came, and reports what it finds. Two callers with different secrets get the same report to the last letter. A secret put into the input on purpose is found, so the search works.

| Way | Tried | Result |
|---|---|---|
| arguments, also those the kernel keeps on the stack | yes | only the guard's own two words |
| environment | yes | empty; at the start two settings of the guard |
| working folder | yes | `/work`, empty |
| files: run folder, list, manifest, other plans, start record, log, timing file, `/proc`, `/tmp`, shared memory | yes | not there. The whole tree was listed: the program's own files and the Python installation |
| open handles, also one the caller hands on | yes | three pipes; nothing waits in the input while the program loads |
| all readable memory of the process, all Python objects | yes, both phases | nothing |
| everything handed over, recorded on the caller's side | yes | the same for every solve but for the planning result |
| 31 calls to the kernel (caller's memory, sockets, shared memory, key store, name of the machine, threads, ...) | yes, both phases | each ends the process |
| error text, exit code, words on the error output | yes | go outwards only, at most 400 letters; never a plan |
| something left behind for the next call | yes | not possible |
| program files that name a draw or list of G6, or make scrambles | yes | none among the stand-in's files; **to be repeated for the real compiler's longer list of files** |
| what MuJoCo or the real compiler could do | **no** | they were not started |
| a helper outside that signals on purpose (load, locks on shared files, timing) | **no** | the guard is built against mistakes, not against two programs that work together |
| a fault of the kernel, or a changed Python, numpy or scipy | **no** | trusted |

**What the process does know, and must:** the solver's own solution. Turned round it is the state **that was read** (`read_state` in the same input adds nothing). If the camera read rightly, that is the true state. It cannot know whether the reading was right, or how the cube was scrambled.

**Two things found, left open** (each has a test that states it; neither says anything about the cube):
1. While loading, the time of day can be learned from the date of a file. To close it, asking for file dates must be forbidden; whether MuJoCo needs that is a question for stage 2.
2. A pinned file that the program left open while loading can still be read afterwards.

### Saving and reading back

`test_d49_compiler_guard_data.py`: three stored plans in numpy's number types go out of the process, through the real gate, into `plan.json` by the real session, and back. Every field equals the stored plan, 1 and 1.0 told apart; the real check of the files and the gap check accept the result. 95 and more operations pass by size (put together from a real plan). Taking the conversion line out makes a test fail. `FACT`: none of the 285 stored plans holds NaN or infinity; if one ever came, the solve fails with the reason named, before an arm moves.

**Still covered by stand-ins only**
- the search for a plan, and the types it returns: taken from reading the frozen source, not seen
- loading MuJoCo and the robot model in the guard; calls, threads, memory, time
- a plan of 20 turns: none has ever been compiled
- camera and reader

## 5. Files
## 5. Files

| File | Change |
|---|---|
| `g6_guard.py`, `g6_guard_child.py` | the two phases, for a program that says it needs files (`disk=True`). For reader, solver and planner nothing changes |
| `g6_compile.py` | `compile_from_reading` in two halves: inside (plan again, compile) and outside (the check that reads other plans). Its switch stays False |
| `g6_compile_inside.py` (new) | what is loaded inside |
| `g6_integrity.py` | the new file on the pinned list |
| later, for the connection: `g6_camera_g5.py`, `g6_interruptions.py` | not changed now |

**No frozen, planner or controller file changes.** They are read, pinned by hash, and copied into the process.

## 6. Stages

| Stage | Content | Needs | State |
|---|---|---|---|
| 1 | this page, the two phases, stand-in compiler with the real planner, no process without an owner, attempts to break it, real plans saved and read back | nothing | **done, not reviewed** |
| 2 | the real compiler loads inside (no plan compiled): which calls, how long, how much memory; halting it when memory is short | a free machine; loads MuJoCo | open |
| 3 | round 3's plans inside against the stored ones, byte for byte | the user's yes; 11 to 21 minutes for each plan of six turns | open |
| 4 | connection, then a review | G5's parts | open |

**A short real start (stage 2, not run).** `G.call("loaded", [], program, Limits(300, 1500))` with the real compiler's files loads compiler, robot model and tables, answers "loaded", and ends. No plan goes in and none is compiled. Expected: one to three minutes for each try (*guess*; it has not been timed), below 1 GB. Several tries are likely, because each forbidden call ends one try. Needs first: the list of the real compiler's files with their hashes, robot model and meshes included. It loads MuJoCo, so it needs a free machine and a yes.

**For the reviewer:** is the count of filters from outside enough? Are the two open points acceptable? Is the list of ways complete?
