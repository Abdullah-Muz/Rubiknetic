# G6: the guarded process for reader, solver and planner

2026-12-24, **second version, reviewed twice, merged into `g6-offline-tools`**. UNSCORED; `PROPOSAL`; NOT IN FORCE. **Built and tested, but not connected.** `g6_camera_g5.run_guarded` still refuses, `PLANNED` for the camera route and `RESUME_ENABLED` stay False. Its four program files are on the pinned list. It fills the first gap of `G6_CAMERA_ROUTE_RUNNER_DESIGN.md` section 6 (review H1; draft v3.1 §3.4).

The first version (`f7c05357`) was reviewed (`REVIEW_GUARDED_PROCESS_2026-12-24.md`): no way to the scramble, seed, length, trial id or run folder was found, but this page promised more than was true while a program is being loaded. The second version closes that; section 7 lists each finding. **The same reviewer checked it again** (closing check in the review); his three low points R1 to R3 are repaired since then (section 7). The reviewer then checked the merged state and found four more points, W1 to W4, repaired as well (section 7). The repairs of W1 to W4 were not reviewed.

**What it is for:** nobody who reads the cube or plans may see the scramble. It is built against **mistakes**, not against an attacker. Some parts would stop an attacker as well; section 2 says which.

| File | Job |
|---|---|
| `g6_guard.py` | the caller: starts one process for each call, checks input and reply, measures time and memory |
| `g6_guard_child.py` | the inside: sets the barriers, loads the program, answers once, ends |
| `g6_guard_probe.py` | smallest program; `barriers_missing()` uses it to ask before a start whether this machine gives every barrier |
| `g6_guard_no_generator.py` | stands inside in the place of the generator of scrambles |
| `test_d49_guard.py`, `test_d49_guard_review.py` | 65 and 80 tests, among them a hostile reader; the second file is the reviewer's |
| `guard_made_up_readings.py` | made-up readings for the test with the real planner |

## 1. What goes in and out

- **In:** through a pipe, only bytes: the request, the pictures, the views or the reading. The caller sends them only after the child has said that its barriers are up and the program is loaded. `g6_guard` refuses an input with a field name that contains words such as scramble, seed, draw, trial, stage, attempt or registry, or that is called length, run, path or tid, and any text that holds a path. That is a check
  of names only; the values are searched by `g6_camera_start.leaks` before, as until now.
- **The calibration is not wired yet.** It would be one of the program's pinned files, like D59's `reader_settings.json`, and not part of the input.
- **Program:** a list of files with SHA-256. Each is read once, compared, and kept in memory; the program gets its modules and data from there. A changed or missing file, or a missing library or package, ends the process before anything of the program runs. Asking for something that is not on the list ends it as well, also a mere "does it exist?": there is no "without it".
- **Out:** one JSON object with length and SHA-256, in the form that `g6_camera_run` reads. Anything else is a failure.
- **Every failure is a failed solve** (`GuardFailed`): refused access, limit, crash, error of the program, broken reply. Nothing else ever comes out of `call`. For the runner it is an error of our own program: a failing record, no second reading (tested).
- One process per call. Nothing is carried over.

## 2. Barrier or check, and from when on?

**Barrier** = the Linux kernel enforces it, also against a C library or code that means harm. **Check** = Python code inside the same process; a program can switch it off (tested: it can, and the barriers hold without it). All barriers work without administrator rights and without installing anything. `FACT`, tested on this machine only (WSL2, kernel 6.18, Ubuntu 24.04, Python 3.12.3).

**From when on:** all barriers are up **before the first line of the program is run**, and stay to the end. "Program" means everything on the list of files: reader, solver, planner. **Before that, without the filter, run:** the guard itself, the Python library, numpy and, if asked for, scipy. They are trusted; the input is not there yet.

| What | How | Kind |
|---|---|---|
| Any file: run folder, home, main tree, `/proc`, `/etc` | filter for system calls (seccomp): only 18 calls are allowed (reading and writing what is open, memory, ending); 7 more, about time and processors, fail without effect; everything else ends the process. Opening, listing or asking about a file is not on it | **barrier** |
| The same, a second time | own mount namespace: the new root holds only the libraries, read-only, and an empty folder | **barrier** behind the first one (tested with the filter off) |
| Signals to the caller, its memory, its limits, tracing | not on the list | **barrier** |
| Other programs, forks, threads | not on the list | **barrier** |
| Network | not on the list; behind it an own network namespace without a connection | **barrier**, twice |
| Leaving something behind | not on the list; behind it a read-only root | **barrier**, twice |
| Clock | empty pages in the place of the kernel's clock pages; the calls for the time fail: every clock shows 0. The processor's time instruction ends the process and cannot be switched on again | **barrier** |
| New machine code | memory cannot be made executable | **barrier** |
| Random numbers from the kernel, process numbers, name and state of the machine | not on the list | **barrier**; the caller's process number is also removed from the guard's module |
| Environment, arguments, open files of the caller | never handed over; three constants of the guard, removed before the program | **barrier** |
| Rights | no capabilities, no way to gain new ones | **barrier** |
| One request for more memory than the limit | the filter looks at the size and ends the process; for the older way (`brk`) it looks at the address | **barrier** |
| Number of the processor | the process stays on one processor, the lowest one it may use, and the C library's own note of the number is switched off | setting, read back. The number itself can still be asked for; it is the same in every call as long as the machine allows the same processors |
| End together with the caller | the kernel ends the child | setting, read back |
| Fixed memory addresses, fixed hash seed, fixed seeds | same order and same numbers in every call | settings, the first two read back |
| Time and memory limit | the caller measures (clock without its own halts, and the program's processor time; the kernel's high-water mark of memory) and ends the process. The program is told no limit and finds none in the guard's module; it can still find out how much memory it gets by trying | enforced from outside |
| MuJoCo and every other package that is not named | not in the new root; a look for it ends the process | **barrier** for the files, check for the words |
| Which file or module was asked for, in words | audit hook, own `open`, `os.stat` and importer | check |
| Input and reply | `g6_guard.py`, outside the process | check, out of the program's reach |

**If a setting is missing, nothing runs.** Each one is asked for its result; where the kernel can tell it, it is read back. The review's thirteen cases, each with one setting taken away, all end with a reason. The new root is compared too. The filter itself cannot be read back afterwards; its call must have succeeded.

`INFERENCE`: a plain Ubuntu 24.04 (not WSL) forbids own user namespaces to normal programs by default; there `barriers_missing()` would say so and a start would have to be refused.

## 3. Known limits

1. **Chance cannot be shut out completely.** The processor's own random instruction cannot be forbidden. A program cannot bring new machine code any more, but libraries that are already loaded contain it, and every process has a random number of its own in memory (the stack protection of the C library). An honest program uses neither.
2. **The libraries are trusted.** The Python library, the system's libraries, numpy and scipy are not compared by hash and run before the filter. A changed version is not noticed here; the runner's manifest names the versions.
3. Memory is looked at every 20 ms. Many small requests can go over the limit for that long.
   **Halts:** when memory is short the runner halts the worker, and so the caller of the guard. A gap of 1 s or more in the caller's own looking is taken for a halt and not counted. The program inside runs on meanwhile; if it uses more processor time than the limit, the solve has failed all the same, so a slow solve gains nothing. A caller that stood still for another reason, for example on a very busy machine, is treated in the same way.
4. "Ready" is said by the child. A program that wants to can say it itself while it is loaded and then gets the input earlier. It gains nothing: the same barriers hold before and after.
5. An error in the kernel or in this code is not covered. The filter was written by hand for x86_64 and refuses to run elsewhere.
6. The program can still answer nonsense, and it can put anything into `raw` of a reading or into extra fields of a planning result. The guard shows where an answer cannot come from, not that it is right.
7. The caller lives in the tour's process, which knows the scramble. That it hands over only the request and the pictures is the duty of `g6_camera_run`, not of the guard.
8. `coverage_coax_L6.json` names the range of 1,000 development draws. Without the generator nothing can be made of it.

## 4. Tests

`FACT`: **163 passed** (65, the reviewer's 80, and 18 for the whole way), in several runs, one process and one guarded child at a time, MuJoCo blocked.

- **Hostile reader**, while loading and after the input, with the Python checks, without them, and for some cases with the namespaces alone: run folder with the scramble, `/proc` of the caller, home, main tree, password file; environment and arguments; inherited file; memory of the caller, tracing, ending it; subprocess, fork, other program; network; clocks and the time instruction; random numbers; files and shared memory for the next call; endless loop; endless memory;
  error; writing into the reply; ending early; switching the checks off. A harmless program answers in every one of these settings. (**That control was missing at first:** in one setting everything ended for a wrong reason and looked like a success. Corrected before the results here.)
- **Connected with stand-ins:** a made-up list of three solves runs through `g6_camera_run` with reader, solver and planner in the guard. Both scorers agree, the result is the same as with the stand-ins outside, and it is never final.
- **The real solver and D61's planner inside** (read from another worktree, not copied into this branch): **twelve made-up readings of 1 to 20 turns. Each reply has the same bytes as outside the guard.** 3.0 to 27.6 s, 123 MB; most of the time is the solver's. Inside are 33 files of the project: not the part that reads pictures, no scipy, **no generator of scrambles**. The reviewer's own six states are not in his file; these twelve are the author's, two of them from the first version.
- **The whole way** (`test_d49_guard_whole_way.py`, 18 tests): request and pictures in; reading, solution and plan out of the guard in the full form of D61's wrapper; `compile_from_reading` with a made-up compiler; both checks and the verdict. The real planner's replies are taken by `compile_from_reading` as they are (three made-up readings).
- A call costs about 0.2 s; with 14 MB of pictures 0.3 s.

**Not tested:** the real reader of G5 (D59 `frozen_reader.py`) and which library modules it needs, real pictures, very long solves (one state needed 122 s in D61's review), another machine or kernel, a call from a thread, a run beside a real tour.

**Every kind of failure is a failed solve with its own reason:** `guard_refused`, `guard_barrier`, `guard_time`, `guard_memory`, `guard_program`, `guard_reply`, `guard_input`, `guard_not_available`. Both checks work it out from the stored error, each with its own code, and must agree.

## 5. What the connection needs (`PROPOSAL`)

1. After the merges of section 7 of the design: a small program file with `prepare()` that builds D59's reader and D61's `ReadingToPlan(solve_reading, short, long)`; its file list from the pinned list, not from the files as they lie there. Library modules that it needs beyond the standard list are named in the program; a missing one shows itself at once.
2. `g6_camera_g5.run_guarded = make_run_guarded(program, Limits(...))`. **Prepared:** before every start of a camera list a connected guard must be the one of `g6_guard.py`; it is asked for its barriers, and then **the real program runs once inside**, with the limits of a solve, on a pinned made-up reading whose reply is known. Once G5's reader is delivered, a start also needs made-up pictures that go through reader, solver and planner. If anything fails, the start is refused. This costs a few seconds.
3. The guard's files on the pinned list, `g6_guard_no_generator.py` included: **done.**
4. **Limits as fixed numbers.** Offered for discussion: 900 s and 1,500 MB. The time limit cannot change a plan, only turn a solve into a failure; a slow machine could therefore cost a solve.
5. A look by the reviewer at the repairs of R1 to R3 in `g6_guard_child.py`. Only then the item in `PLANNED` can become True, together with the parts that G5 still owes.

## 6. The compiler: a second guarded process (design only, nothing built)

The compiler needs MuJoCo, the robot model and much more time, so it does not fit into this process. `compile_plan` is refused here.

| | First process | Second process |
|---|---|---|
| Input | request, pictures, views, reading | the planning result, bytes only |
| Packages | numpy, scipy | also MuJoCo and its libraries |
| Files | section 7 of the design, first two rows | `g6_compile.py` and G4's frozen planner files; three data files; model, meshes and gripper calibration (hashes from the manifest); the start posture that today is read from pilot plans |
| Time | seconds to minutes | 40 to 53 minutes for a long plan (D48's estimate) |

To be settled first:
1. **There are no files for the program at all.** MuJoCo reads the model and its meshes with its own C code, so either they are handed over in memory, or that process needs a weaker filter while it loads. This must be said openly there. `compile_from_reading` opens some of its files late (`INFERENCE` from reading).
2. **One process, no pool.** `compile_batch.py` starts helpers; inside only the single-plan function may be used.
3. **Which system calls MuJoCo needs** is unknown. The list has to be found by trying, with MuJoCo, after the machine is free. Every added call must be named.
4. MuJoCo's own time measurement would read 0. Whether the compiler decides anything by time must be read in the code first.
5. The robot files are private (`third_party_cad`): they may be copied into the process, never into a reply, a log or the repository.
6. The same reply inside and outside for the ten plans of round 3 would be the test.

## 7. What changed after the review

| Finding | State |
|---|---|
| **H1** signal to the caller, its limits, while loading | closed: a list of allowed calls instead of forbidden ones, set before the program is loaded |
| **M1** clock while loading; time instruction switched on again | closed: neither call is on the list |
| **M2** input visible while loading | closed: it is sent only after "ready"; looking into a pipe is not on the list. See limit 4 |
| **M3** chance after the input | partly: the 16 random bytes are overwritten, new machine code is forbidden. The instruction itself remains (limit 1) |
| **M4** three settings not checked | closed: checked and read back, the others too |
| **M5** a missing thing is another way | closed: a question for a file, a missing module or package ends the process |
| **L1** the program sees its limit | closed |
| **L2** a `MemoryError` through one large request | closed by the filter. Many small ones reach the caller's limit |
| **L3** waiting without a limit after the reply | closed: the process must have ended within the time |
| **L4** two failures that are no `GuardFailed` | closed: everything is caught |
| **L5** only exact names in the input | closed: a wider pattern, as in `g6_compile.py`, and paths inside texts and names |
| **R1** names left in the guard's module | closed: every plain value is removed before the program is loaded, but for a few constants |
| **R2** number of the processor | closed as far as needed: it no longer differs from call to call (one processor; the note in the C library switched off) |
| **R3** `brk` and the limit for one request | closed: the filter looks at the address |
| **W1** the real program is not tried before a start | closed: section 5, point 2 |
| **W2** another function in the guard's place | closed: refused |
| **W3** the inside is not compared at each call | closed: `g6_guard_child.py` and the probe are compared with fixed hashes before each use. `g6_guard.py` itself is loaded once at the start and is covered by the pinned list. What remains is the instant between comparing and starting |
| **W4** a halt for memory counts against the time limit | closed: see limit 3 |
| Question 3: outdated reason for `GuardFailed` | text corrected |
| Question 5: generator of scrambles among the files | closed: solver and planner run without it |

The reviewer's 22 strict expected failures are normal tests. Four of them, and his list of what could be learned while loading, now ask for more than before: the process must **end** at the attempt. For the processor's random instruction the test shows only that new machine code is refused.
