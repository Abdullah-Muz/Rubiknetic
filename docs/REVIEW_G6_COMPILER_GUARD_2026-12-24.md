# Review: the guarded process for G6's compiler (stage 1) and the two registration conditions

2026-12-24. Independent; the reviewer wrote none of it. Subject: `g6-offline-tools` at `92176716`, changes since `8f69310e` (`b075546c`, `d6b1604f`, `92176716`). UNSCORED.
Own tests: `docs/review_g6_compiler_guard_2026-12-24/test_review_compiler_guard.py` (30, all pass; a test named `OPEN` passes while the gap it describes exists).
The real compiler and MuJoCo were not started.

## Result

| Question | Answer |
|---|---|
| The guard, stage 1 | **READY** as it stands (not connected). Nothing found that lets the true state, scramble or another plan in |
| The short real start | **NOT READY yet.** Worth doing and safe, but four things come first (section 6) |
| Connection (stage 4) | **not before W1 is repaired** |
| Registration conditions | **READY WITH CHANGES** (G1 to G3). They stop every case that can happen by mistake with one honest gap file |

## Findings by weight

### Guard and connection

**W1 (medium; must be repaired before the connection). The static gate can be forgotten, and then nothing says so.** `FACT`, tested.
- The compile step is cut in two; the outer half is `g6_compile.checked_outside` (`g6_compile.py:628`). No program calls it on the guarded way: `g6_camera_run.py:200` calls `side.compile_plan`, `g6_camera_g5.Side.compile_plan` returns the reply of `run_guarded` as it is, and so does `RunGuarded.__call__` (`g6_guard.py:373`). Only the tests call it.
- The inner half already writes `g6.status = "COMPILED"` (`g6_compile.py:623`).
- Tried: a real plan of round 3, but compiled without the stand's limit. Through `g6_camera_g5.Side` it came out as `COMPILED`, and the start said `RUN`. The gate, when asked, refuses it.
- Not a danger today: the switch is off and nothing is connected. It is not on the page's list for stage 4.
- `PROPOSAL`: the inner half writes `NOT_CHECKED`; only `checked_outside` writes `COMPILED`; `start_outcome` accepts only `COMPILED`.

**W2 (medium, for stage 4). The guard's start check does not know the compiler.** `FACT`, read.
- `RunGuarded` holds one program and one set of limits (`g6_guard.py:370`); the compiler needs its own (`disk=True`, more time and memory).
- `start_problems` (`g6_guard.py:378`) tries the planner only. A compiler that cannot be loaded would be noticed in the middle of a solve and cost that solve. The part "loaded" exists for this and is asked by nobody.
- The text in `g6_camera_g5.py` ("needs a second one, which is not built") is out of date.

**W3 (low). A program that means harm can meet the count of filters.** `FACT`, tested: it installs a filter of its own while loading and leaves the guard's second one out; the caller counts three and sends the input. **Gain: only its own listed files stay open.** The caller's files, `/proc` and `/etc` were not there. The page says this openly (section 3, item 3). Acceptable, because the compiler's files are frozen and compared by hash.

**W4 (low). `checked_outside` compares a plan with the plan's own words** (`out["meta"]["moves"]`), not with the solver's solution. A plan for other turns passes it. `start_outcome` then refuses it (`plan_does_not_match_solution`, tested), so nothing is lost. Nobody compares `g6.plan_result_sha256`, which the inner half writes, with the bytes that were sent; one line would do it.

### Registration

**G1 (medium). The registered list does not say which gap result it rests on.** `FACT`, read: `build` writes neither the name nor the SHA-256 of the `--gaps` file, and places below a limit are only printed. Later nobody can show that the question was asked. The runner does not ask it either. `PROPOSAL`: name and SHA-256 of the file and the word of each plan go into the list, under its own hash.

**G2 (medium). "Other program versions" is checked for two programs only.** `FACT`, tested: `tools` holds D62's two programs. Not in the result: the version of `gap_check.py` itself, commit or hashes of `--code` (robot model, D28, D22), MuJoCo's version. A result with another folder as `code` passes. Partly covered: the compiler's own values are worked out again and must agree to 0.01 mm, so another **robot model** should be noticed; another **`gap_check.py`** is not. The robot model lies in `third_party_cad`, which git does not follow, so a commit alone would not name it.

**G3 (low). The gap file is believed in three more points,** although the text says it is not. All three need a file changed by hand; none arises from the program itself. Tested:
1. The rows are compared with the copy of the plan's values that they carry (`stored`), not with the plan. A plan with one point moved and other stored values passed, when the file named its hash.
2. Two entries for one plan: the last one wins, also when the first says `TOUCHES` (`by = {...}`, `g6_registered_list.py:125`).
3. A name given twice in the file: the last one wins. `read_plan` refuses that for plans; the gap file is read with plain `json.loads` (line 119).

**Not possible (tested):** unmeasured, touching, near and NaN (author's tests); rows or hashes swapped between the two round 3 plans; one plan for two trials ("another cube"). A plan under another file name with the same bytes passes, rightly.

**Camera route:** gaps are measured after the run, and a touching plan is flown. The rule says so openly. But "before the verdict is opened" is only a sentence: neither verdict nor go rule reads a gap file.

## 1. Can the compiler learn more than it should?

`FACT` (author's tests repeated, and own tries): files of the caller, `/proc`, `/etc`, threads, a late import, writing, and a call of the C library after the input all end with a reason or find nothing.

**What the real compiler could change** (`FACT` from reading its source, consequences `INFERENCE`):
- It brings far more files: at least 28 programs, and D17 loads `E7_scored_m7/run.py`, which loads E4, E5, D10 and D13. None of them opens a plan or a list **when loaded**, as far as I followed them.
- `compile_batch.py`, `planner.py` and E5 import the generator of scrambles. The page's stand-in file must take its place there too; the test "no file names a draw" must be repeated on the real list.
- `D33_edge_precheck/precheck.py` names folders with other plans, but only in functions that the compiler does not call. These folders must stay off the list.

## 2. A wrong plan, or a failure taken for something else?

Ten damaged ends were tried (one letter changed, wrong hash, cut, one byte more, nothing, abort, crash, a good reply with a bad end, NaN, a huge length): each is a `GuardFailed`, none is a plan. A plan with a failed gate becomes `plan_not_compiled`. By reading, each of these gets a reason of its own and none is put on the robot. The one way for an unchecked plan is W1.

## 4. The stand-in in `test_d53_whole_path.py`

It hides one thing: that a gap problem really ends the **command** without a list. The new tests ask `gap_problems` directly, and `paper_trials` only without `--gaps`. I tested it with `main()`: a touching plan, no `--gaps`, a missing file, and a file about other plans all give code 2 and no list. **The program is right; the test should be taken over.** The reason for the stand-in is sound (plans of D10 were never measured).

## 5. Skipped tests and expected failures

- **The 7 skipped ones are:** four about the G4 sign-off row (git in WSL cannot read this worktree), one that needs the whole folder, and **two that are no longer justified:** `test_d49_compile.py:249` and `:340` wait for the end of G4's round 2, which ended on 2026-12-20. They test the very gate of W1. Switched on, both pass. The new data test reads the same file anyway. The same outdated reason stands in `test_d49_seed_audit.py:216`.
- **Expected failures:** I met 39 in my selection of files; the author names 20 for his. I cannot say which 20 he counted. Every reason was read: they are recorded old faults that are repaired now, one decision taken the other way (A1), and one test (L2) of a command that was replaced by another. **None hides a fault in this code.**

## 6. The short real start

**Worth doing:** it is the cheapest way to learn whether MuJoCo lives in the guard, and nothing else can show it. **Safe:** no plan, no input, no simulation step, no writing, limits of time and memory, ends with its caller.

**First:**
1. **The list of files with hashes.** Best made by one ordinary load outside the guard that writes down every file opened. G4's `run.py:artifacts` already names the robot model, the calibration and all meshes; the model is not in git.
2. **Decide about threads beforehand.** The installed library has the switch `usethread`, and a new thread ends the process. `PROPOSAL`: `g6_compile_inside.py` switches it off for each model before it is compiled, and stage 3 shows that the plans stay the same. That is better than allowing threads, and it changes no frozen file.
3. **Let the guard name the forbidden call.** Today it says only `SIGSYS`. `strace` is not installed here, so each failed try would leave us guessing. For this trial only: the number of the call in the message.
4. **Let "loaded" show the second phase too.** It answers after the files are closed, but does nothing in that phase. One harmless question to the loaded model there (collision check of a fixed posture, and the stand's check a second time) shows a late file or thread now, not in stage 3.

**Also to be named to the guard:** the package `mujoco` and, before the filter, `multiprocessing`, `concurrent.futures.process`, `importlib.util`, `gzip`, `glob`, `shutil`, `platform`, `xml.etree.ElementTree`. `glfw` is not needed (`mujoco` goes on without it).
**To know:** MuJoCo writes warnings into `MUJOCO_LOG.TXT`. In the guard this ends the process, so one warning is a failed solve. That is safe, but it belongs on the page.
It loads MuJoCo, so it needs the user's yes, and item 1 needs the same yes.

## 7. What was run, read, not checked

- **Run:** 26 test files of the author, in slices: 807 passed, 0 failed, 39 expected failures; 7 skipped, of which the two gate tests were then switched on and passed. Own tests: 30 passed.
- **Not confirmed:** the author's total of 938 over 27 files. `test_d49_guard.py` and `test_d49_go.py` did not finish within my time limit of about 3 minutes for a command; they were stopped, not failed.
- **Only read:** the compiler and what it loads, MuJoCo's Python files, `g6_camera_g5.py`, the gap rule.
- **Not checked:** the real compiler in the guard; calls, time and memory it needs; whether plans come out the same; a plan of 20 turns.
- **Deviations:** two commands went to the background by themselves after 3 minutes; both were mine, one ended, one (a waiting loop) I stopped. My first versions of five tests were wrong and were corrected before any conclusion.
- Small: the page has the heading "5. Files" twice.
