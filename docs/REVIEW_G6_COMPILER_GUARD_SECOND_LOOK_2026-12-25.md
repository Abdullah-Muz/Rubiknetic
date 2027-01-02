# Second look: repairs of the G6 compiler guard, and the short real start

2026-12-25. Independent. Subject: `g6-offline-tools` at `c9887999` (base `92176716`); first look: `REVIEW_G6_COMPILER_GUARD_2026-12-24.md` (`27331c66`). UNSCORED.
Own tests: `docs/review_g6_compiler_guard_2026-12-24/test_second_look.py`, 33, all pass.
Not started: the real start, MuJoCo, any model.

## Result

| | |
|---|---|
| **Short real start** | **NOT READY.** One cause, S1: MuJoCo will ask for the time, the guard refuses, and the process will end at the first model |
| W1, W2, W4, G1, G3 | **closed** |
| G2 | **closed for its purpose;** one small gap remains (below) |
| W3 | **accepted** as a written limit; the page states it rightly |

## S1. The clock (stops the start)

**`FACT`** (MuJoCo's installed library, 4.0.1, read with `objdump`, not loaded):
- `mjCModel::TryCompile`, the function that builds every model, calls `std::chrono::steady_clock::now()` near its beginning, without a condition. `CompileTree` and `mjCMesh::Process` call it too.
- That function calls `clock_gettime(1, ...)`. If the answer is not 0, it throws "clock_gettime(CLOCK_MONOTONIC) failed" and, in the same function, ends the program (`terminate`).

**`FACT`** (own test with a toy program): in the guard this call answers -1, "not permitted", already while loading.

**`INFERENCE`, close to certain:** the start ends at the first of the nine models. `usethread` does not change that. The load outside could not show it, because the clock is there.

**The message would mislead.** A toy program that ends itself with `abort()` is reported as "call 186 (gettid)", not as a clock. Somebody might then allow `gettid` and lose the next try. What the library writes on standard error is read but not shown (`_words` in `g6_guard.py` keeps only the guard's own lines).

**`PROPOSAL`:**
1. For a program with `disk=True` only, the clock answers while it loads and is refused from "ready" on. No input exists while it loads, and the time of day can be learned then anyway (the page's open point 1). By the library's list of callers, only building models, batches and thread pools ask this clock, so the second phase should not need it. The number of filters that the caller expects must follow.
2. **Not** a mere "0" as the answer without a time: MuJoCo would then read whatever lies in memory.
3. The start program prints the first lines of standard error when the process ends by a signal.
4. A test: `clock_gettime(1)` answers 0 while loading and is refused afterwards.

After that, a short look at this one change is enough. My first look missed this point: it listed threads and the log file, not the clock.

**Checked, and no obstacle:** MuJoCo asks for the number of processors in every model, also with `usethread` off. That works while loading; after "ready" it would end the process.

## The author's claims

**1. W1, W4: closed.** `FACT`, tested through the real `g6_camera_g5.Side` with a stored plan of round 3 and the real gate. The good plan comes out as `COMPILED` and may start; the one without the stand's limit does not. Eleven further tries (the process says `COMPILED` itself, no word, another word, other hashes, a step less, other turns, odd values of `fail`, no operations) all fail. By reading:
- The re-scorer has the same condition (`g6_rescore.py:1478`).
- `COMPILED` is also written in `g6_compile.py:230` and `g6_pipeline.py:405`, for plans compiled beforehand, before their gate. That way is guarded elsewhere: `s1_trial_list.py:178` refuses a draw whose gate failed. So "only `checked_outside` writes `COMPILED`" holds for the camera route only.
- The re-scorer trusts the word; it does not ask the gate again. `PROPOSAL`, low.

**2. W2: closed.** Own program and limits; once connected, "loaded" is asked before every start (`g6_guard.py`, `start_problems`).

**3. G1, G3: closed.** The gap file, its hash and each word stand under the list's own hash, in both programs that compute it. My three `OPEN` tests for G3 now fail, as they should.

**G2 and the deviation: sound.** The commit of `--code` need not be that of the plans: every program written down is compared with the registration's checkout, and robot model and MuJoCo with the compile summary. The compiler's own values are worked out again as well. **Small gap (`FACT`, tested):** only five programs must be on the list. One that is left out, for instance because it was loaded from another checkout, is not missed (`transit.py`, `src/rubiknetic`). `PROPOSAL`, low: ask for all geometry programs that the new file list names.

**4. My fifth `OPEN` test:** the author is right, it passes for a formal reason. It asked for other names and changed only the folder's path. With the real names and changed contents, 15 of 15 changes are refused; the same files in another folder pass, rightly.

**5. `usethread`: sound for the models.** The stored result says 9 of 9 models are the same byte for byte, with threads and without, from an empty cache; without threads each takes about three times as long, so the switch works. The plans are not shown, as the author says. The page's "about 7 s more" should be about 5.4 s (7.8 against 2.4 s).

**6. The start program**
- **Limits, refusals, one try:** right by reading. It cannot make a plan: nothing is handed in, and the switch is off.
- **Files:** by reading the source I find the same three tables and the calibration, no others. A missing file read by Python is named and ends the start (tested). For a missing mesh, MuJoCo must say it itself. A file wanted after "ready" ends it as "call 2 (open)" or 257 (tested). Each costs one try and does no harm.
- **What was observed:** the program does record what **Python** opens during the load outside; only MuJoCo's own C code is not seen. That record was not kept in the list. If it still exists, it settles the tables without a new load.
- **Private names:** the list has none, only neutral names, hashes and sizes. **The output can hold one:** an error text of up to 400 letters may name a mesh with its path. Look at it before it is committed.
- **Exit code 21** means two things: did not load, or loaded with other numbers. The text tells them apart. The numbers must be equal to the last digit; if they differ slightly, that is no failed load.
- The result is only printed. `PROPOSAL`: write it to a file as well, since there is one try.

## Tests, limits, deviations

- **Author's tests:** 301 passed in 8 files, 0 failed, 7 not run (they load the planner, which this task forbids; I blocked it in the test process).
  `test_d49_compiler_start`, `_compiler_guard_handover`, `_compiler_guard`, `_camera_run`, `_gap_check`, `_guard_review`, `test_d53_registration_gaps`, `_whole_path`.
- **Own:** 33 passed. My file of the first look: 25 passed, 3 `OPEN` tests fail because the gaps are closed, 2 not run for the same reason as above.
- **Deviation:** my block did not reach child processes. At least two of the author's tests loaded the planner there, with a stand-in for the compiler and without MuJoCo: the one for W2 and the one for the list program. No plan was made in them. Noticed afterwards, not repeated.
- **Deviation:** one command of mine contained an empty call of Windows Python and hung; it went to the background after 3 minutes and I stopped it. Nothing had run in it.
- **Not checked:** the real start; whether anything else stops MuJoCo after the clock; the load outside (only its stored result was read); `gap_check.py` with MuJoCo since the change; whether plans stay the same; the other test files of the branch.
