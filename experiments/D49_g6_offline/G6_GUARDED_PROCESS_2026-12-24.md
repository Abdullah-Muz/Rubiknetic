# G6: the guarded process for reader, solver and planner

2026-12-24. UNSCORED; `PROPOSAL`; NOT IN FORCE. **Built and tested, but not connected and not independently reviewed.** `g6_camera_g5.run_guarded` still refuses, `PLANNED` for the camera route and `RESUME_ENABLED` stay False, no pinned file was changed. It fills the first gap of `G6_CAMERA_ROUTE_RUNNER_DESIGN.md` section 6 (review H1; draft v3.1 §3.4).

**What it is for:** nobody who reads the cube or plans may see the scramble. It is built against **mistakes**, not against an attacker. Some parts would stop an attacker as well; section 2 says which.

| File | Job |
|---|---|
| `g6_guard.py` | the caller: starts one process for each call, checks input and reply, measures time and memory |
| `g6_guard_child.py` | the inside: sets the barriers, loads the program, answers once, ends |
| `g6_guard_probe.py` | smallest program; `barriers_missing()` uses it to ask before a start whether this machine gives every barrier |
| `test_d49_guard.py` | 44 tests, among them a hostile reader |
| `guard_made_up_readings.py` | made-up readings for the test with the real planner |

## 1. What goes in and out

- **In:** through a pipe, only bytes: the request, the pictures, the views or the reading. `g6_guard` refuses an input with a field such as trial id, seed, scramble, length, run, path or registry, or with a text that looks like a path. That is a check of names only; the values are searched by `g6_camera_start.leaks` before, as until now.
- **The calibration is not wired yet.** It would be one of the program's pinned files, like D59's `reader_settings.json`, and not part of the input.
- **Program:** a list of files with SHA-256. Each is read once, compared, and **copied** into the process's own small file system. A changed or missing file ends the process before anything of it runs.
- **Out:** one JSON object with length and SHA-256, in the form that `g6_camera_run` reads. Anything else is a failure.
- **Every failure is a failed solve** (`GuardFailed`): refused access, limit, crash, error of the program, broken reply. It is on purpose neither `OSError` nor `MemoryError`: the runner would take those for an interruption and could begin the solve again (D61's review, F7). Tested with the runner: a failing record, no second reading.
- One process per call. Nothing is carried over: the file system disappears with the process.

## 2. Barrier or check?

**Barrier** = the Linux kernel enforces it, also against a C library or code that means harm. **Check** = Python code inside the same process; a program can switch it off (tested: it can, and the barriers then still hold). All barriers work without administrator rights and without installing anything. `FACT`, tested on this machine (WSL2, kernel 6.18, Ubuntu 24.04, Python 3.12.3).

| What | How | Kind |
|---|---|---|
| Files: run folder, home, main tree, other worktrees, `/proc`, `/etc` | own mount namespace with a new root. In it are only: the Python library, the system's libraries, numpy and scipy if asked for (read-only), the listed files, an empty folder. The rest does not exist | **barrier** |
| No file at all once the input is there | filter for system calls (seccomp): opening, listing, asking for file data ends the process | **barrier** |
| Which file was asked for, in words | audit hook; ends the process at the first refusal | check |
| Environment | the process starts with two constants of the guard (hash seed, time zone) and empties them; two more exist while loading (one thread for the numeric library) | **barrier** (it is never handed over) |
| Open files of the caller | not handed over; closed once more inside | **barrier** |
| Memory of the caller, signals to it, tracing | the filter ends the process; no `/proc` inside | **barrier** |
| Other programs, forks, threads | the filter ends the process | **barrier** |
| Network | own network namespace without any connection; sockets refused by the filter | **barrier** |
| Leaving something behind | read-only root, file size limit 0, own shared-memory namespace, shared memory refused | **barrier** |
| Clock | the kernel's clock pages are replaced by empty ones, the calls for the time fail, the processor's time instruction ends the process: every clock shows 0 | **barrier**, see limits |
| Chance | after loading, no new random numbers from the kernel; fixed seeds, fixed hash seed, fixed memory addresses | barrier for the kernel's numbers, the rest are settings |
| Rights | no capabilities, no way to gain new ones | **barrier** |
| Time and memory limit | the caller measures (clock; the kernel's own high-water mark of memory) and ends the process. The program never sees a limit, so it cannot take another way because of one | enforced from outside |
| MuJoCo | the package is not in the new root; its import is blocked too | **barrier** |
| Input and reply | `g6_guard.py`, outside the process | check, but out of the program's reach |

**If a barrier cannot be set up, nothing runs.** There is no weaker fallback. `INFERENCE`: a plain Ubuntu 24.04 (not WSL) forbids own user namespaces to normal programs by default; there `barriers_missing()` would say so and a start would have to be refused.

## 3. Known limits

1. **While loading, before the input exists, three things still differ from call to call:** the time at which the guard's files were made, real random numbers, the process number (tested as a known limit). A program could keep them and use them later. Honest programs do not; the kernel does not stop it.
2. Memory is looked at every 20 ms. A program can go over the limit for that long.
3. The Python library, system libraries, numpy and scipy are not compared by hash. A changed version is not noticed here; the runner's manifest names the versions.
4. An error in the kernel or in this code is not covered. The filter was written by hand for x86_64 and refuses to run elsewhere.
5. The program can still answer nonsense. The guard shows where an answer cannot come from, not that it is right.
6. The caller lives in the tour's process, which knows the scramble. That it hands over only the request and the pictures is the duty of `g6_camera_run`, not of the guard.

Landlock (version 7) is there too, but not used: the new root already does its work.

## 4. Tests

`FACT`: **44 passed**, in one run of about 50 seconds, one process and one guarded child at a time, MuJoCo blocked.

- **Hostile reader**, most attempts made while loading and while working, by Python and by direct C calls, with the check on and with it off: run folder with the scramble, `/proc` of the caller, home, main tree, password file; environment and arguments; inherited file; memory of the caller, tracing and ending it; subprocess, fork, other program; network; clocks and the time instruction; random numbers; files and shared memory for the next call; endless loop; endless memory (it would have answered "another way" on a `MemoryError`: it never gets there); error; writing into the reply; ending early; switching the check off.
- **Connected with stand-ins:** a made-up list of three solves runs through `g6_camera_run` with reader, solver and planner in the guard. Both scorers agree, the result is the same as with the stand-ins outside, and it is never final.
- **The real solver and D61's planner inside** (read from another worktree, not copied into this branch): two made-up readings with solutions of 4 and 20 turns. The reply has the same bytes as outside the guard. 3.3 to 3.7 s and 116 MB each, most of it for the solver's tables.
- A call costs 0.13 s; with 14 MB of pictures 0.19 s.

**Not tested:** the real reader of G5 (D59 `frozen_reader.py`), real pictures, long solves (one state needed 122 s of solver time in D61's review), another machine, a run beside a real tour.

**Found beside it, not mine:** `test_d49_camera_run.py::test_the_route_is_part_of_the_pinned_hash_and_an_unknown_route_is_refused` fails on this branch also without my files (`fa41113e`): the hash of an older list is no longer the one the test expects.

## 5. What the connection needs (`PROPOSAL`)

1. After the merges of section 7 of the design: a small program file with `prepare()` that builds D59's reader and D61's `ReadingToPlan(solve_reading, short, long)`; its file list from the pinned list, not from the files as they lie there.
2. `g6_camera_g5.run_guarded = make_run_guarded(program, Limits(...))`; `barriers_missing()` among the problems that refuse a start.
3. The guard's three files on the pinned list.
4. **Limits as fixed numbers.** Offered for discussion: 900 s and 1,500 MB. The time limit cannot change a plan, only turn a solve into a failure; a slow machine could therefore cost a solve.
5. An independent review of `g6_guard_child.py`. Only then the item in `PLANNED` can become True, together with the parts that G5 still owes.

## 6. The compiler: a second guarded process (design only, nothing built)

The compiler needs MuJoCo, the robot model and much more time, so it does not fit into this process. `compile_plan` is refused here.

| | First process | Second process |
|---|---|---|
| Input | request, pictures, views, reading | the planning result, bytes only |
| Packages | numpy, scipy | also MuJoCo and its libraries |
| Files | section 7 of the design, first two rows | `g6_compile.py` and G4's frozen planner files; three data files; model, meshes and gripper calibration (hashes from the manifest); the start posture that today is read from pilot plans |
| Time | seconds to minutes | 40 to 53 minutes for a long plan (D48's estimate) |

To be settled first:
1. **Everything must be loaded in `prepare()`.** After the input no file can be opened. `compile_from_reading` opens some of its files late (`INFERENCE` from reading).
2. **One process, no pool.** `compile_batch.py` starts helpers; inside only the single-plan function may be used.
3. **Which system calls MuJoCo needs** is unknown. The list has to be found by trying, with MuJoCo, after the machine is free. Every added call must be named.
4. MuJoCo's own time measurement would read 0. Whether the compiler decides anything by time must be read in the code first.
5. The robot files are private (`third_party_cad`): they may be copied into the process, never into a reply, a log or the repository.
6. The same reply inside and outside for the ten plans of round 3 would be the test.
