# Independent review of G6's guarded process (`fa41113e..f7c05357`)

2026-12-24. UNSCORED; NOT IN FORCE. The reviewer did not write this code. No MuJoCo; the reader is a stand-in, solver and planner are the real ones with made-up readings; nothing was repaired.
Cases: `test_d49_guard_review.py`, small programs inside the guard. What could hurt a caller was tried on a throw-away caller only. `FACT` unless marked. Tested on this machine only (WSL2, kernel 6.18).

**Verdict: for its purpose it holds. I found no way for a reader, solver or planner to see the scramble, seed, length, trial id or run folder.**
**The page promises more than is true:** while the program is loaded, it can end or change the caller, read the clock, and already see the input. And three settings may be missing without a word.

## Findings

| No. | Severity | Finding | Repair (`PROPOSAL`) |
|---|---|---|---|
| **H1** | High before connection | "Signals to the caller: the filter ends the process" is not true while loading. `rt_sigqueueinfo` ended a throw-away caller with signal 15; `prlimit64` read and changed its limits. The caller is to be the process of the tour. An honest program does neither | while loading, too, a list of allowed calls instead of forbidden ones; at least add 129, 297, 302 and the calls that take a process number |
| **M1** | Medium | The clock does not stand still while loading: `adjtimex` gives the time, as often as wanted. `prctl` stays open, so the time instruction can be switched on again and then runs **after the input as well** | forbid 159; allow `prctl` for the second filter only |
| **M2** | Medium | "Before the input exists" is not true: the caller writes it at once, and a program being loaded can look at it in the pipe (`tee`) without taking it. The rule "no file once the input is there" then holds in time only, not for the program | the caller sends the input only after the child has set the second filter and said so |
| **M4** | Medium | "If a barrier cannot be set up, nothing runs" is not true for three settings whose result is not looked at: fixed addresses, the end together with the caller, rights that cannot come back. Without the first one the hash seed is lost as well, and the order of a set changed from call to call | check all three; read them back |
| **M5** | Medium | A missing thing is not always a refusal. `os.path.exists` on a forbidden path answers False; a missing package gives an `ImportError` that a program may catch. It then goes another way and answers. In the files of the solver and planner I found no such place. The real reader was not run | name the packages in the program and compare after loading; end the process at an import that is missing |
| **M3** | Low | Chance after the input remains: the processor's own instruction, and 16 random bytes that every process gets at its start. Neither is named | name them; the first cannot be forbidden |
| **L1** | Low | "The program never sees a limit": the time limit stands in the settings inside (`__main__.S`) and as a limit of processor time | remove the first; the second is constant for a run |
| **L2** | Low | One request for more memory than the machine has gives a `MemoryError` inside, and a program can go another way. The memory limit itself works | name it |
| **L3** | Low | After a whole reply the caller waits without a limit. With a limit of 2 s a reply was taken after about 4 s; a program that waits for ever would hold the tour | a limit for this wait as well |
| **L4** | Low | Two failures are no `GuardFailed`: words on standard error that are no JSON (`ValueError`), and no memory while the input is packed (`MemoryError`) | catch both |
| **L5** | Low | Only exact names are found in the input: `scramble_moves`, `seeds`, `trialid`, a path as a name or inside a text pass. The page says that this is a check of names only | the wider pattern of `g6_compile.py` |

## The questions

**1. What holds?**

| Barrier | Result |
|---|---|
| Files outside the list, `/proc`, run folder | holds, in both phases |
| Environment, open files, command line of the caller | holds |
| Memory of the caller, tracing, forks, programs, network | holds |
| Signals to the caller | **not while loading** (H1) |
| Clock | **not while loading, and not after a trick there** (M1) |
| Leftovers | holds; a killed caller takes the process with it |

What a program can still learn while loading, besides what the page names: the caller's process number, processors, priority and limits; the machine's name; the folder of `g6_guard_child.py`; the free space of the disk; the kernel's log (about 140 KB); the input itself (M2). **None of it names the solve.** I did not read the content of the log.

**2. One barrier taken away.** Ten of thirteen: nothing runs, at once and with a reason. The other three: M4.

**3. The reply.**
- It can carry anything in two places: `raw` of a reading, and extra fields of a planning result. Later checks see part of that. The program has nothing secret to put there.
- I found no failure that is taken for an interruption, L4 included. The page's reason for `GuardFailed` is out of date: a `MemoryError` or `OSError` of our own program is a failed solve and is not started again (tested on `g6-review-2`; I had first said otherwise in D61's review, F7).
- A refused read ends the process and cannot be caught, with the exception of M5.

**4. Same bytes.** Six made-up states of 1 to 20 turns, real solver and planner: the same reply inside and outside each time, 3.2 to 5.9 s, 115 to 116 MB. Seven smaller limits (four of memory, three of time) gave a failure each time and never another reply; a limit of 120 MB gave the same reply.

**5. The list of files** (as the test builds it).
- **Complete** for solver and planner.
- **Not minimal:** 12 of the listed program files are never loaded, nearly all of them parts of the reader. scipy is not needed for planning.
- **No scramble of a solve in it.** `coverage_coax_L6.json` names the range of 1,000 development draws (from 178000, length 6), only as a sum. `reach.json` and `graph.json` name no draw.
- **But the generator of scrambles is inside:** `cube_logic/__init__.py` loads `scramble.py`. A program that knew the range of the draws could try them all and find draw and length from the reading (shown with 100 development draws). No honest program does this. `PROPOSAL`: leave it out, or say so.

**6. Nothing is connected.** The range only adds files. `run_guarded` still refuses, the item in `PLANNED` and `RESUME_ENABLED` are False, no pinned file changed.

## Tests, exact counts

Mine: 13 passed, 22 strict expected failures (H1 two, M1 two, M2 one, M3 two, M4 three, M5 two, L1 one, L2 one, L3 one, L4 two, L5 five). Each fails at its own assertion. The author's: 44 passed. No process was left over.

## Not checked

The real reader and real pictures; long solves; another machine or kernel; a call from a thread; the list of calls one by one (more than the ones above may be missing in the first filter); section 6 of the page (the compiler, design only).

---

# Closing check of the second version (`2d477d62..e6e5ceb2`), 2026-12-24

Same reviewer, same limits, nothing repaired. UNSCORED; NOT IN FORCE. `FACT` unless marked; tested on this machine only.

**Verdict: it may be merged into `g6-offline-tools`, still not connected.** The merge only adds files and has no conflict. `INFERENCE`: nothing in the old route can change by it. Before it is connected: R1 and the sentences of the page named under question 4 (`PROPOSAL`).

**1. Findings.** H1, M1, M2, M4, M5, L2 to L5: **closed.** M3: closed as far as it can be, and the page says so. L1: closed for time, **not for memory** (R1).
**The adapted cases are fair.** They ask for more than before: the process must end, where a harmless answer had been enough. The one for the processor's random instruction now shows only that new machine code is refused; the page says that too.

| No. | Severity | New finding | Repair (`PROPOSAL`) |
|---|---|---|---|
| **R1** | Low | The settings are gone, but the guard's own module keeps names of its own: `limit` (the memory limit), `caller` (the process number of the tour), the path of the last program file on this machine, user and group number. A program can read them. None of them names the solve | delete these names before the program is loaded |
| **R2** | Low | The number of the processor stands in the memory of the C library and is renewed by the kernel without a system call. It can differ from call to call | name it beside limit 1 |
| **R3** | Low | The limit for one request does not hold for `brk`: 3 GB were granted with a limit of 400 MB. The caller's limit still ends the process as soon as the memory is used. Python itself takes large pieces another way, which is limited | a sentence, or a test of the argument |

**2. The 18 allowed calls.** I found none that leads out.
- 17 calls that are not on the list were tried while loading; each ended the process.
- Allowed calls: memory cannot be made executable, nor library code changed. `mremap` keeps to the limit, `brk` does not (R3). `futex` can wait but shows no time. The old fixed page with the time ends the process.
- Descriptors: only the three pipes exist; asking about them, copying them or looking into them is not allowed.
- Words written before "ready" are refused. A program can say "ready" itself (limit 4 of the page); I found no gain in it.

**3. My six states** are now a test: 1 to 20 turns, real solver and planner. The reply outside is made in the same test by another process. **Six of six have the same bytes.**

**4. The page** now claims little more than the tests show. "The libraries are trusted, not compared by hash" is said openly, in section 2 and as limit 2. Not exact:
- "The program does not see the limits" and process numbers as a barrier (R1);
- "One request for more memory than the limit: barrier" (R3);
- "It has not been reviewed again" is out of date with this section.

**Tests:** my file 62 passed, 4 strict expected failures (R1 two, R2, R3); 27 of these cases are new. The author's file: 64 passed.

**Not checked:** the real reader and the library modules it needs, another machine or kernel, a call from a thread, numpy and scipy themselves, the other test files of the branch.

---

# Check of the merged state (`6db97909..2e53c2bb`), 2026-12-24

Same reviewer, same limits, nothing repaired. UNSCORED; NOT IN FORCE. `FACT` unless marked. Cases: end of `test_d49_guard_review.py`.

**Verdict: the merge is sound and everything is still off.** W1 and W4 should be settled before the guard is connected.

**1. R1 to R3 are repaired, nothing was weakened.** My four cases pass unchanged. New: `brk` around the limit and beyond 32 bits; a search through all names of the guard's module. The number of allowed calls is still 18. **The three sentences of the page are exact now.**
`INFERENCE`: the process always stays on the lowest processor that it may use. If another job keeps that one busy, the solver becomes slower, and the time limit counts.

**2. Failures.** No failure of the guard becomes an interruption, a kinder reason or a repeat: eight kinds, each a failed solve with its own reason, the same in both checks (author's tests, run again). Lines forged by the program do not change the kind (mine).
The other direction happens: **W4.** An end from outside, for example by the system when memory is short, is called `guard_barrier` and also costs the solve (read in the code). That is strict, not kinder.

**3. Start.** Today none is possible. Once the guard is connected:

| No. | Severity | Finding | Repair (`PROPOSAL`) |
|---|---|---|---|
| **W1** | Medium | The question before a start tries only the small probe program. A guard with no program, with a changed file or with a missing package is not named. The run would begin, and every solve would fail | load the real program once before the start, without an input |
| **W4** | Medium | When memory is short, the runner halts the worker; the time limit of the guard goes on. A caller halted for 5 s with a limit of 4 s failed with `time`, although the program had long been ready. Draft §6.2 says that logged pauses do not count against a cap | leave out the time in which the caller stood still |
| **W3** | Low | The file `g6_guard_child.py` is read from the disk at every call and not compared with its hash. One exchanged after the start is used. The pinned list finds it only if it is still exchanged when the hashes are compared (`INFERENCE`) | compare it at every call, as the program's files are |
| **W2** | Low | A connected function without `barriers_missing` is neither asked nor refused. It could get there only by a change of a pinned file | refuse a function that is not the guard's |

**4. Off.** `run_guarded` refuses ("built, not connected"), six parts are missing, four items of `PLANNED` are open, `RESUME_ENABLED`, `REAL_EXECUTION_ENABLED` and `READING_COMPILE_ENABLED` are False.

**Tests:** my file 74 passed, 6 strict expected failures (W1 three, W2, W3, W4). The author's: 13 passed for the whole way, 64 of 65 for the guard; the long one with twelve readings was not run again.

**Not checked:** the other tests of the branch, the real reader, a real memory pause.

---

# Last check: repairs of W1 to W4 (`2e53c2bb..0f461e54`), 2026-12-24

Same reviewer, same limits, nothing repaired. UNSCORED; NOT IN FORCE; still not connected. **W1 to W4 are closed. I found nothing new that is medium or worse.** No further review of the guard until it is connected.

- **W4.** `FACT`: a slow or hanging program gains no time. With the caller halted twice for 1.5 s, a program that only waits was ended after the limit of the caller's own running time, one that computes by its processor time. Many gaps below 1 s are counted. By reading: a program inside has no means of making the caller stand still.
- **W1.** Enough for its purpose: a program that cannot be loaded, or that gives another plan than outside, is named before a start; as soon as the reader exists, made-up pictures are required. `INFERENCE`, low: the trial has 4 turns, so it does not show whether the limits are wide enough for a long solve, and the compiler is not part of it.

**Tests:** my file 83 passed, no expected failure left (three cases are new). The author's tests of the whole way: 18 passed. `test_d49_guard.py` was not run again.
