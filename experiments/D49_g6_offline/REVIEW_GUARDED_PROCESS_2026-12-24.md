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
