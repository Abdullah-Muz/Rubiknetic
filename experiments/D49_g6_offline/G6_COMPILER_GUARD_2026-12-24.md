# G6: the guarded process for the compiler

2026-12-24, state of 2026-12-26. UNSCORED; `PROPOSAL`; NOT IN FORCE. Reviewed five times on `g4-decision-audit` (`27331c66`, `65d31f8a`, `b338031c`, `2277faec`, `f9055a96`). **On 2026-12-26 the real compiler loaded in the guard, with the same numbers as outside** ([results](G6_COMPILER_START_RESULTS_2026-12-26.md)). It extends the guard for reader, solver and planner (`G6_GUARDED_PROCESS_2026-12-24.md`), whose section 6 was the first sketch.

| | |
|---|---|
| **Built** | stage 1: the two phases, the compile step cut in two halves, tests |
| **Has run** | the guard with a **stand-in** for the compiler; the real planner; two real plans of round 3 and the largest of round 2, handed out by the stand-in |
| **Has failed once** | **the short real start, 2026-12-25 (P-248, P-250):** ended after 2.5 s because one of our own files was missing on the list (section 8). MuJoCo had been imported, but no model was built, so it says nothing about models, clock or limits |
| **Has worked** | **2026-12-26 (P-253): MuJoCo with a tiny made-up model, and the second real start:** 6.6 s, 528 MB, same numbers as outside |
| **Has worked** | **2026-12-26 (P-262, P-263): run A,** one stored plan of round 3 compiled in the guard, the same to the last digit, 622 s, 528 MB ([results](G6_RUN_A_RESULTS_2026-12-26.md)) |
| **Has never run** | a plan whose search goes back, or a long plan, inside the guard |
| **Outside the guard** | compiler and robot model were loaded **once,** without a plan or a step, to learn what they need (section 6) |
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
| 1. loading, the import of MuJoCo included: compiler, robot model, planner's tables, the stand's scene, which the compiler would otherwise open at its first carry | the 18 calls, **the kernel's clock** (section 7) **and reading files,** but only the pinned ones: they are compared with their SHA-256, copied into the new root, and that root is made read-only. No other file exists there. Opening for writing ends the process | **no** |
| 2. from "ready" on: compiling | the 18 calls only, the same list as for the reader; the clock is refused. Opening any file, even a pinned one, ends the process | yes |

Before it sends the input, the caller looks from outside whether the second filter is really on (the kernel counts the filters of a process).

## 3. What it cannot prove

1. **That MuJoCo lives with these calls.** Never tried. Likely trouble: MuJoCo uses several threads when it reads meshes, and a new thread is not allowed. Then loading ends with a reason; the list must be widened openly, call by call.
2. That the plan is right. It shows only where the answer cannot come from.
3. While loading, a program that means harm could spoil the second filter; the count from outside shows that one is there, not what it says. The guard is built against mistakes. The compiler's files are frozen and pinned.
4. MuJoCo, numpy and scipy are trusted, not compared by hash. The kernel is trusted.
5. ~~When memory gets short, the runner halts its worker, not this process.~~ **Changed 2026-12-26 (section 7):** in a solve the runner halts, counts and ends this process together with its worker. Not halted is only its first moment, before its filter is on.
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
| the clock after "ready" | yes | refused; the process itself checks it before it says "ready" |
| 31 calls to the kernel (caller's memory, sockets, shared memory, key store, name of the machine, threads, ...) | yes, both phases | each ends the process |
| error text, exit code, words on the error output | yes | go outwards only, at most 400 letters; never a plan |
| something left behind for the next call | yes | not possible |
| program files that name a draw or list of G6, or make scrambles | yes | none among the stand-in's files; **to be repeated for the real compiler's longer list of files** |
| what MuJoCo or the real compiler could do | **no** | they were not started |
| a helper outside that signals on purpose (load, locks on shared files, timing) | **no** | the guard is built against mistakes, not against two programs that work together |
| a fault of the kernel, or a changed Python, numpy or scipy | **no** | trusted |

**What the process does know, and must:** the solver's own solution. Turned round it is the state **that was read** (`read_state` in the same input adds nothing). If the camera read rightly, that is the true state. It cannot know whether the reading was right, or how the cube was scrambled.

**Two things found, left open** (each has a test that states it; neither says anything about the cube):
1. While loading, C code can learn the time of day and how long the machine has been running: from the date of a file and, since 2026-12-25, from the clock itself. **No input exists then.** It tells when the process was started, nothing about the cube. Python's own clocks stand still in both phases.
2. A pinned file that the program left open while loading can still be read afterwards.

### Saving and reading back

`test_d49_compiler_guard_data.py`: three stored plans in numpy's number types go out of the process, through the real gate, into `plan.json` by the real session, and back. Every field equals the stored plan, 1 and 1.0 told apart; the real check of the files and the gap check accept the result. 95 and more operations pass by size (put together from a real plan). Taking the conversion line out makes a test fail. `FACT`: none of the 285 stored plans holds NaN or infinity; if one ever came, the solve fails with the reason named, before an arm moves.

**Still covered by stand-ins only**
- the search for a plan, and the types it returns: taken from reading the frozen source, not seen
- loading MuJoCo and the robot model in the guard; calls, threads, memory, time
- a plan of 20 turns: none has ever been compiled
- camera and reader

### After the review `27331c66`

| Point | What was done |
|---|---|
| **W1** static gate can be forgotten | **repaired.** The process says `NOT_CHECKED`. On the camera route only `checked_outside` writes `COMPILED`, only for a plan that passed the gate and only together with the planning result that was sent. `RunGuarded` calls it itself, so the only way in (`g6_camera_g5.Side`) cannot leave it out. The start and the re-scorer refuse any other word. (For plans compiled beforehand `g6_compile.py:230` and `g6_pipeline.py:405` write it before their gate; there `s1_trial_list.py:178` refuses a draw whose gate failed) |
| **W2** start check does not know the compiler | **repaired:** a program and limits of its own; once connected, it must load before every start |
| **W3** a program that means harm can meet the count of filters | **stays, known.** It installs a filter of its own and leaves the second one out. Gain: its own listed files stay open; nothing of the caller is there. Since the repair of the clock the reviewer's own example is caught, because the clock must be gone as well; a cleverer one would not be. Accepted, because the compiler's files are frozen and compared by hash |
| **W4** a plan was compared with its own words only | **repaired:** hash of the planning result, reading, turns and steps are compared with what was sent |

## 5. Files

| File | Change |
|---|---|
| `g6_guard.py`, `g6_guard_child.py` | the two phases, for a program that says it needs files (`disk=True`). For reader, solver and planner nothing changes |
| `g6_compile.py` | `compile_from_reading` in two halves: inside (plan again, compile) and outside (the check that reads other plans). Its switch stays False |
| `g6_compile_inside.py` (new) | what is loaded inside |
| `g6_camera_start.py`, `g6_rescore.py`, `g6_camera_run.py`, `g6_camera_g5.py` | the word `COMPILED`; the compiler's own program (W1, W2) |
| `g6_integrity.py` | the new file on the pinned list |
| `g6_compiler_start.py`, `results/g6_compiler_files_2026-12-25.json` (new) | the list of files and the short real start. Not on the pinned list yet: that belongs to the connection |
| `g6_interruptions.py` (2026-12-26) | the runner's memory rule knows the guarded process (section 7) |

**No frozen, planner or controller file changes.** They are read, pinned by hash, and copied into the process.

## 6. Stages

| Stage | Content | Needs | State |
|---|---|---|---|
| 1 | this page, the two phases, stand-in compiler with the real planner, no process without an owner, attempts to break it, real plans saved and read back | nothing | **done, reviewed, repaired;** second look open |
| 2 | the real compiler loads inside (no plan compiled): which calls, how long, how much memory; halting it when memory is short | a free machine; loads MuJoCo | **loading: done 2026-12-26.** Halting: the guard's own (`Pause`) is for runs without a runner (A, B, long plans); in a solve the runner does it (section 7), tested with a toy |
| 3 | round 3's plans inside against the stored ones, byte for byte | the program is written ([page](G6_COMPILE_ONE_PLAN_2026-12-26.md)); 15 to 28 minutes for each plan (`FACT`, round 3) | **one plan: SAME.** Two more recommended ([run B](G6_RUN_B_CARD_2026-12-26.md)): needs a yes |
| 4 | connection, then a review | G5's parts | open |

### The short real start (stage 2; the first try failed, the second worked; no further one is needed or allowed)

```
cd /mnt/c/dev/Rubiknetic_wt_g6_offline_tools
nice -n 15 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compiler_start.py --model /mnt/c/dev/Rubiknetic --start
```
Without `--start` it only compares all files with the list (83, all are the pinned ones). `--rehearse` also walks the source and goes through the start with stand-ins (section 8); **a start does both first and does not begin if a file is missing** (code 22, the try is not used up).

**What it does:** loads compiler, robot model and tables in the guard, closes the files, asks one question (collisions of one fixed posture, the stand's check once more), compares the numbers with those from outside, ends. No plan, no step, no picture.

**Stop rule:** one try for each command, never repeated by itself. It ends after 300 s, at 1,500 MB, or at the first forbidden call, which is named with its number. It does not begin beside another simulation of this project or with less than 5,000 MB free. After a failed try: stop, report the call, change nothing without a review. Codes: 0 loaded, same numbers as outside; 21 did not load; 22 refused before anything began; 23 loaded, but other numbers (how much is said).

**The result** is printed and written to `results/g6_compiler_start_<time>.json`: kind of failure, forbidden call, the first lines of the error output, seconds, memory. Names of private files and paths of this machine are replaced in both.

**Expected** (`INFERENCE` from the load outside): about half a minute, below 1 GB; the checks before it take about 15 s.

**The one load outside (2026-12-25), `FACT`:** 35 s and 1,202 MB in all, with every model built twice. Program files are the modules it loaded.
- **Threads:** all 9 models are the same byte for byte with and without them. In MuJoCo's source (4.0.1, `user_model.cc`) the switch only decides whether the same function runs for the meshes side by side or one after the other. So `usethread` is off in the guard. It costs about 5.4 s more for each start (7.8 against 2.4 s for the 9 models). The plans themselves are compared in stage 3.
- **What it did not show:** which files are opened, and whether one is wanted late. **A record of what Python opened does not exist:** the program writes one now, but the load was made with the version before it (its kept output has only the empty lists of the file watch). It was not repeated. The kernel's file watch reports nothing on a Windows disk, which I had tried on a Linux folder only. So tables were read in the source (a test compares them with what the real planner opens), model files from the model's own text. If one is missing, the start ends and names the program's file or the call.

**The list:** 49 files of ours and 34 private ones (robot model, calibration, 32 meshes; 8 MB), these under neutral names with hashes only. The generator of scrambles is replaced by the stand-in file. No file names a draw of G6; lists, plans and draws are refused by name. Library modules: those the programs import, tried in the guard without MuJoCo.

**To know:** MuJoCo writes warnings into `MUJOCO_LOG.TXT`. In the guard this is a forbidden call, so one warning is a failed solve. Safe, but a cost.

**Still open for stage 4:** halting the compiler's process when memory is short; the start program and its list on the pinned list; an error of MuJoCo in Python form can name a mesh in a solve's record (the short start replaces such names, a solve does not yet).

## 7. The clock, and what else MuJoCo asks for (second look, S1)

**The finding was right, and it was not the only one of its kind.** Read in the installed library (4.0.1) with `readelf` and `objdump` and in MuJoCo's source; nothing was loaded.

| What | When | In the guard before | Now, for programs with files only |
|---|---|---|---|
| **clock** (`clock_gettime`, call 228): the C++ library ends the process if there is no answer | building every model (S1) **and already at `import mujoco`,** where the Python part starts a timer | refused: the end, before the first model | answers until "ready", refused afterwards |
| **the same clock after "ready"**: `mj_collision` asks that timer several times in every call | the question of the short start, and every plan | the end | `g6_compile_inside.no_timer` puts in a timer that always says 0. It fills only MuJoCo's own statistics. `set_mjcb_time(None)` would bring the clock back |
| **number of the thread** (`gettid`, call 186): asked at the first use of a static variable, in the library and its Python parts | any time, both phases | a signal: the end, "call 186" | **refused without a signal,** as the number of the processor. The call is not carried out. The library compares the answer only with itself, and there is one thread |
| **files for reading a planning result** (`rubiknetic.cube_solve`) | when the first plan arrives | missing on the list, because a load without a plan does not want them: the end in stage 3 | on the list, loaded before "ready", tried with a stored plan's data |

**`gettid` is a choice to be looked at:** no further call is allowed, but one more is refused quietly.

**Looked at, no obstacle** (`FACT` from the library's full list of 164 system functions and their callers)
- number of processors: only while a model is built. No model is built after "ready" (read in the compiler's source; all are built in its beginning and by the warm-up)
- threads: only with `usethread` on, or in batches, which are not used
- files: opened for reading while loading only. Writing: only the log file, at a warning; that ends the process
- the library's mesh program (qhull) asks for time and processor time and goes on without an answer; no instruction for time or chance is used
- library modules: all that the programs import are there, compared with the load outside; numpy and scipy compute in both phases
- calls that no Python event shows (number of the process, name of the machine, chance without a seed): the programs use them only in functions the compiler does not call

**Reports.** If a process ends itself, the message says so and does not leave only a call number. Its own words come with the result, but not into a solve's record, because they can name a private file.

**Not checked:** that these are all. Only the real start can show it.

## 8. Why the first try failed, and what covers it now

**What happened.** `E4_scored_m4/run.py` loads `E1_scored/run.py` **by its path** and does not enter it among Python's modules. The list had been made from the modules. So this file was missing, and the start ended with its name.

**Why nobody saw it.** The load outside had all files at hand, so nothing failed there. The tests compared the list with itself: they showed that every listed file arrives, not that every needed file is listed. The one test with a stand-in used a short stand-in for the compiler, which does not have this chain of programs. The looks, as far as their pages say, compared data files with the source and took the list of programs as given.

**A second fault of mine, found by the rehearsal below:** private files were looked up by their hash, and the first file with that content was taken. Three of the 34 lie in two folders; they would have been put where the robot model does not look. That would have ended the next try inside MuJoCo.

| Now | What it does | Result |
|---|---|---|
| **Walk over the source** (`g6_compiler_reach.py`) | begins at the compiler's start, follows every import and every path to a program or data file, in code that runs and in every function whose name is used anywhere in it. Runs nothing | 57 programs reached because it is deliberately too broad; **after 23 explained places, exactly one file was missing: `E1_scored/run.py`** |
| **Questions it cannot answer** (a path made at run time, a search for files) | must be explained by hand, by place; a new one fails the test | all explained, each was read |
| **Rehearsal in the guard** (`--rehearse`) | the real files, with stand-ins for MuJoCo **and** the planner: every program is loaded as in the real start, tables and calibration are read, the model and its 32 meshes are opened by C code at the place where the model looks | all of it passes |
| **Before every start** | both, automatically | a missing file refuses the start |
| **Tests** (`test_d49_compiler_reach.py`) | each program and table is taken off the list in turn: every one is missed by the walk. Five are taken away in the rehearsal, one mesh too | |

No folder is let in as a whole, and the guard itself is unchanged.

**What only the real start can show**
- already shown by the failed try (`INFERENCE` from the order: MuJoCo is imported before the first program is loaded): the import of MuJoCo goes through in the guard, and with it the clock at that point. No model was begun
- everything after the imports: the compiler's constructor, nine models, the clock, the timer, `gettid`, memory, time, the question after "ready"
- the planner's tables in this chain: in the rehearsal the planner was replaced by a stand-in. Its program was imported in the failed try, before the missing file (fourth look), and it ran in the guard in earlier tests with a stand-in for the compiler
- names that a program makes at run time, and files that MuJoCo opens beyond the model's own text. The walk does not see them

## 9. The tiny test before the second try (run once on 2026-12-26: SAME, all pairs met)

Recommended in the fourth look (`2277faec`): it can answer most open questions without using up the real start.

```
cd /mnt/c/dev/Rubiknetic_wt_g6_offline_tools
nice -n 19 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_mujoco_tiny.py --run
```
**What the user was asked for:** MuJoCo is loaded **twice** with a small made-up model: once **outside** the guard, for the numbers to compare with, and once inside. No robot, compiler, planner or private file, no step, no picture. It does not begin beside another simulation of this project, and looks again before the second half. Expected (`INFERENCE`): 10 to 15 seconds in all, 150 to 350 MB (with the stand-in: 2 s and 99 MB). Limits: 60 s and 500 MB inside, 60 s and 2,000 MB outside.

**Outcomes, fixed beforehand** (result in a new file `results/g6_mujoco_tiny_<time>.json`)

| Code | Word | Meaning |
|---|---|---|
| 0 | SAME | same numbers inside as outside, to the last digit. The open questions about calls are answered for these ways |
| 31 | ENDED | the process ended; the result names the call or the error lines, and how far it came (four stages). The real start would very probably have ended there too |
| 33 | OTHER | it answered with other numbers; the result says where and how much |
| 34 | OUTSIDE | the made-up model does not work even outside. Says nothing about the guard |
| 32 | REFUSED | nothing was loaded inside the guard: another simulation, too little memory, a changed file |

**The model** (made in the program, 37 KB): the same kinds of elements as the robot's file, compared one by one: an L-shaped mesh as binary STL, an egg of 222 corners as OBJ, boxes, a cylinder, a table plane, joints, a tendon, equalities, actuators, a sensor. Two arms are read, changed and joined with the calls of the real scene. Overlaps are placed so that these pairs should meet: mesh and mesh, mesh and box, mesh and plane, box and box, cylinder and box. Which ones did stands in the result.

| | Real start | Tiny test |
|---|---|---|
| guard, library modules, packages, `one_thread`, `no_timer`, phases | | the same functions and files |
| models | 9, up to 64 meshes of real size | 2, up to 16 geometries and 4 small meshes |
| after "ready" | one posture, the stand's check | collisions and one distance |
| limits | 300 s, 1,500 MB | 60 s, 500 MB |
| the compiler, its constructor and its search for postures, the planner, the tables | yes | **no** |

**Calls** (`FACT`, from the machine code: all direct calls below the functions used): 98 of the library's 164 system functions can be reached by reading, changing, building and asking a model. The tiny test uses the same functions, so it can reach the same 98; which of them really happen depends on the model. It does bring about what was found by reading: the clock and the number of processors for every model, `gettid`, reading mesh files, the hull program with its own questions for the time, and the timer called from C into Python, before and after "ready". Not seen by this count: calls through a pointer; MuJoCo picks the function for a pair of shapes that way, so the pairs above matter.

**What it cannot show:** memory and time with the real meshes; the compiler's own code after the imports; whether the real numbers agree to the last digit; shapes and mesh faults that only the robot's files have. If it says SAME, the real start can still fail for these reasons.

**Tested beforehand with a stand-in for MuJoCo:** all outcomes, both processes, the real guard (`test_d49_mujoco_tiny.py`). **Then run once with real MuJoCo:** it accepted the model.

## 7. Memory in a solve: the runner's rule includes this process (2026-12-26; `PROPOSAL`; read independently in `267d8fa6`: may stay; its points B1 to B4 are worked in)

**What was wrong** (`FACT`, from the code): the runner looked only at its worker. The compiler is a process that the worker starts. So during a memory pause it went on, and its 530 MB (run A) stood in no reading.

**Now** (`g6_interruptions.py`, `guarded` and `MemoryWatch`):
- At every reading the runner looks for the guarded processes of its worker, in the kernel's own tables. It asks neither the worker nor the process.
- Their memory is counted with the worker's. Each line of `memory.jsonl` says what was seen: process, memory, halted or not.
- They are halted, continued and ended together with the worker. One that is still starting is not halted, because it could stay behind if the worker died (P-229); the next reading catches it: 5 seconds later below 3 GB of free memory, otherwise 30. A starting process takes little.
- If one is missed when the pause ends, the next normal reading continues it (at most 30 seconds later).
- Halted time does not count as time used, neither for the worker's clock nor for the compiler's limit.
- When the runner ends a solve, the worker goes first. Otherwise the worker could still write "the start failed", and a shortage from outside would count as our failure.

**The guard's own halt is not used in a solve, on purpose.** It ends the process by itself below 1,000 MB or after an hour. In a solve that would be a failed start, never repeated. The plan (draft v3.1, §5.4 and §6.3) calls the same shortage an outside crash with one restart. So the runner's rule decides. **One case is left in which it does not:** if the system itself kills the compiler and not the worker, the worker writes a failed start and the solve counts as our failure. That is strict against us. Whether it stays so is an open question to the user (draft §5.4, point a).

**Is the planned memory still right?** `INFERENCE`: yes. The worker needs about 513 MiB at the start, the compiler 528 (run A): 1,041 together. A short solve is planned with 1,003 at its end, and only more than 1.5 times that (1,504) counts as our own fault. A compiler that takes twice its usual memory reaches it. Whether both are measured together is the second open question (draft §5.4, point b).

**Not changed:** the guard, the scorers, the form of the evidence. **Not shown:** a real compile during a real solve; that comes with the connection.

**Tests:** `test_d49_guard_memory.py`, with the real guard and a toy: a halt longer than the process's own limit gives the same answer; nothing stays behind, whoever ends it; only processes of our own worker are taken.
**For the reader:** `guarded` (is `bound` a safe sign?), `_send`, `_halt_guarded`, `tick`, `release`. Read. **New since then:** the branch "run" in `tick`.
