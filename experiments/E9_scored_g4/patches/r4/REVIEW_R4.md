# The second reading of the freeze preparation after round 4

2026-12-30. **All readings were made by a model, not by a person and not by the user. They approve nothing**; every yes in `../../FREEZE_READINESS_R4.md` is still open. The reader worked in copies of his own and did not write any of the files he read; his findings reached the author through the coordinator, and this page sums them up from there.

| Reading | State | Result |
|---|---|---|
| first | `312ca64a` | **"must change first"**, points 1 to 9; three more came with it from the coordinator (10 to 12) |
| closing check | `4a48b8a5` | **"may be merged as preparation"; the gap programs "may be pinned as they are"** (`ebe5449afab9fa8666f9ffb78af1149e3696cac8f432fd0e1b02efde121ed961`); eight last points |
| final read | `e8182cae` | **"may be merged as preparation"**, after four small points |
| `Y7` to `Y10` | `3ef29b93` | **"must change first"**, R1 to R11 below |

## First reading: found, and what became of it

| # | Finding | Repair (state of the closing check) |
|---|---|---|
| 1 | two tests fail as soon as the scored list and the gap result exist, one of them frozen | `A1R4`, `A2R4`; trials run with stand-ins for both |
| 2 | the freeze tests' process REST could never reach "0 failed, 0 skipped" | `B5R4`, six processes |
| 3 | after an aimed receive cube and arm B stand up to 3 mm beside the plan; the gap programs moved arm A only | repaired and measured against round 4's records |
| 4, 5, 6 | the fill list was too kind about what raises the chance to pass; missed eleven commits and several places | rewritten; the commit list now comes from git (`frozen_commits.py`) |
| 7 | the rule for the scored list let a NaN and a missing path through | `A1R4`, `C1R4`; exit 0 of `plan_provenance.py` is a condition |
| 8 | the first scored start took any MuJoCo version and robot model | `E1R4` |
| 9 | no procedure for round 4, no way back described | `FREEZE_PROCEDURE_R4.md` |
| 10 to 12 | the second judge's repair, and what waits for the user | `after_yes/` |

## Closing check: eight last points

All worked in after `4a48b8a5`; **read once more at `e8182cae`, see below.** 1 the way back would have deleted the 30 plans; 2 missing steps and commands in the procedure, and this page; 3 six tests of D-3's kit could not run on frozen code; 4 the questions to the user understated objections; 5 a no to questions 5 and 6 could not be tried; 6 two more places in the text that put D-3 before the freeze; 7 D-3 measured its gaps with old programs; 8 the 28 development plans measured by the reader, now on record.

No patch file and no gap program has changed since the closing check (`SHA256SUMS` and the checksum above are the same). Changed were `apply_r4.sh` (switches for a no), D-3's kit, pages and results.

## Final read: four small points

1 `ready.py` took a gap file of other programs or of an older freeze, and `gaps_aimed.py` a result from another scene, with other shapes, with unknown words or with paths "of no trial" that touch: all refused now, each with a test. 2 the way back when a commit fails after `git add`. 3 a wrong reason for committing the plans early. 4 where the report of the seed search lies. Worked in after `e8182cae`; **these last changes nobody has read.**

## Reading of `Y7` to `Y10` (rule 6 of P-300)

2026-12-30. Read: `3ef29b93` on `main` `a2016a36`, by the same reader (a model). Standard: the user's words in P-300 (6). Nothing was simulated, nothing applied outside throwaway copies.

**Word: must change first.** The patches close the holes they name. But a crash of our own can still print PASS, and short memory can still print NOT PASSED. R1 to R9 before the merge; R10 to R12 belong to the user or to other files.

**To reproduce.** `apply_r4.sh SOURCE STATE` (every step fits, 97 paths, tree `a9bf3daa`), then copy a file of `review_rule6/` into `STATE/tests/` and run there, `PYTHONPATH=src`: `python -B -m pytest -s -q -p no:cacheprovider -o addopts= tests/<file>`. Every line that begins with `@@` is one attack and what the program said. The letters below are those of the output. All RAN unless marked READ.

### A. A crash of our own, or a second unexplained stop, still prints PASS

| # | Input | Result | Repair (proposal) |
|---|---|---|---|
| **R1** (A1) | the start log ends with exit 139, 134, 136, 135 or 132 (segfault, abort and the like), the line says "outside" | **PASS, final**; the launcher resumes | these signals come from the program itself: "inside" whatever the line says. 137 (SIGKILL) and 143 keep needing a word |
| **R2** (A2) | `INTERRUPTED after 5 s: ImportError: ...`, the line says "outside". The real runner writes exactly this: `run_job` calls `executor.reset_phase()` outside its `try` (`run.py` l. 582), and l. 1260 turns every exception into `Interrupted` | **PASS, final**; the launcher resumes. `own_error()` asks for a traceback and exit 1, here there is neither | read the name behind `INTERRUPTED after N s:`, too: ours, unless it is a kind of `MemoryError` or `OSError`, `BrokenProcessPool`, or the wait for memory |
| **R3** (A3, I1) | a later start ends by a segfault, an abort or a kill **before its line in `STARTS.txt`**, nothing written down | **PASS, final**; the launcher resumes. Also as the second unexplained stop after one "not shown". Whoever wants to write it down cannot: only `start` and `rerun` are allowed words | once the run has begun, every log that does not end with exit 0 or 2 needs a line, under a name of its own (`log 3: ...`) |
| **R4** (A4) | the start waited for memory in vain, then died with exit 139 | **PASS, final**, nothing asked | the exception for the wait only with exit 3 |
| **R5** (E1, E2) | start 2 loses its line in `STARTS.txt` by a power cut, "start 2: outside, power cut" is written down, `Y9` cuts the piece. The next start is number 2 again and ends by a segfault | the old line covers the new crash: **PASS, final**, nothing asked. If the new start ends well, the old line blocks a good run (INCOMPLETE) until somebody edits the file | name the **log** (`start3.log`), which is never used twice, not the number in `STARTS.txt` |

R1 and R2 need a wrong word of the operator, R3 to R5 need none.

### B. A stop from outside prints NOT PASSED

| # | Input | Result | Repair (proposal) |
|---|---|---|---|
| **R6** (K0, B2) | **the text reader's A4: confirmed.** The real runner meets errno 12 (no memory) or errno 28 (disk filled by another program) three times before the first step | **NOT PASSED, final**, against the word "outside"; the launcher never resumes. A `MemoryError` at the same place may be resumed (K1), so the result depends on which error the same shortage raises | not one word for all: look at the listed attempts. Errno 12 and 28: like any other end, a stated cause. Anything else (`KeyError`, ...): ours |
| **R7** (B1) | **the text reader's C8: confirmed.** The runner ends by `BlockingIOError` (no new process possible), `BrokenPipeError` or `TimeoutError`, all kinds of `OSError`, or by numpy's `_ArrayMemoryError`, a kind of `MemoryError` | **NOT PASSED, final**, against the word "outside" | these names need a stated cause like their parents. Not automatically "outside": a `FileNotFoundError` can be our bug |

On R6: P-132 is real, but milder. In G2's pilot 4 each of the three trials met errno 12 **once** and began at the second attempt (`load_retries` in `rand10_s29660`, `s29663`, `s29665`). Three in a row have not happened. The attempts are only 2 seconds apart, so a longer shortage would do it.

### C. The wrong word, or a word too early

| # | Input | Result | Repair (proposal) |
|---|---|---|---|
| **R8** (C1) | "inside" is written down, or `--failed-by-rule` given, and the last line of `LEDGER.txt` is cut, as a crash or a power cut can leave it. After "inside" nothing is resumed, so `Y9` never cuts it | **INVALID, final**, not NOT PASSED. P-300: one crash "ends the test as not passed". INVALID is the word that leaves a second try open | an unfinished last line is no damage of its own for the verdict; or rule 6 goes before INVALID when that is the only cause |
| **R9** (P1, P2, P3) | `Y9`: the last line is **complete**, only its line end is missing | It is cut off and forgotten. The old program counted it. So one missing byte now does this: a finished tour whose record is gone is **flown again**, a changed record is accepted although the cut line names another checksum, and a seventh start is allowed. Integrity says nothing | if the piece is a whole JSON object, finish the line; cut only what does not parse. A cut ledger piece that names a tour goes into the verdict's report |

On R9: no accident known to me leads there, because the record is on the disk before the ledger line. It is also no new power: whoever deletes the record and the *whole* line gets the same with and without `Y9` (P7). And `Y9` leaves a trace: the piece stands in `set_aside/` and in the `STARTS` line. But the verdict's report does not mention it (E3), and a second power cut between the cutting and the new `STARTS` line loses even that (P4).

### D. For the user, or outside these patches

- **R10, the text reader's A6: confirmed.** `verdict.py` prints PASS, final, and never names the second judge (K2; no mention of `verify_g4` in the file). Rule 4 of P-300 says "only passes if both judges say so". The four patches do not cause it, but the same reason holds: the program should not print what the user's rule denies. `PROPOSAL`: PASS stays provisional until the second judge's result for this manifest is given and agrees. **Before the freeze**, because `verdict.py` is frozen.
- **R11 (H1 to H3): D6 is wider than the text says.** Not only a cut line in `SELFCHECK_RUNS.txt`: a power cut between the result file and its log line, or between the attempt folder and its start line, gives INVALID, final, and `selfcheck.py` refuses every further attempt. By P-300 this must be resumed. It should be repaired, not only told.
- **R12 (F1): "too much memory counts as a crash".** Every record holds the program's largest memory, but `verdict.py` does not read it. This is the open point D2 of the text, and the user's: only when the program is ended, or also when a tour finishes above 1.5 GB?

### E. Small

- A traceback without the exit line, because the window was closed (A7), or a `ValueError` whose message has a line `OSError: ...` (A6): "outside" is accepted.
- Two logs of the same start (A5): the Python error in one of them is forgotten. Only by hand.
- `start 1: outside` without a reason passes the verdict (D1); the text and the launcher ask for one. ` start 1: inside` with a blank before it, or `Inside`, is not seen by the launcher; the first the verdict finds, the second it calls unreadable.
- "inside" for a start with exit 0 gives INCOMPLETE, not NOT PASSED (D2). No PASS, so harmless.
- Three failed attempts in a **re-run** (G1) are not seen: re-runs leave no log. The same error counts in a start. The word of the operator decides.
- The launcher is passed by calling `run.py scored` directly (L1: `run.py` knows neither the file nor the logs). The verdict then lacks the log and asks for a cause, but a Python error seen only on the screen rests on the operator's word.

### F. Checked and found right

- **The four questions of `Y7`:** missing file, half a line, two different words, a start that does not exist: never PASS. "Inside" wins over every other word. Two "not shown" over starts and re-runs together: NOT PASSED. A lost tour without its repeat: INCOMPLETE. `--run-stopped` with every record there is refused; with `--failed-by-rule` it is NOT PASSED.
- **`Y8`** blocked no allowed resume, except by R6 and R7.
- **`Y9`:** the ordinary cut (part of a line, zeros) is resumed, the finished tour is kept and not flown again; both judges take the additional entry in `STARTS.txt` without a word. A finished line that does not parse still stops the run.
- **`run.py` is not on the controller list** (`tools/post_pilot_check.py`: no path of `E9_scored_g4`), so round 4 is not void by the second half of P-210 (2). Its first half says "only scoring, report and documentation changes may follow without a new pilot". A changed runner (`Y9`, `E1R4`) is none of the three by the letter. No robot code changes; the user should be told in one sentence.
- **`Y10`:** the exception is gone from the runner's words and from the text draft. Left over: the candidate (`PREREG_REV3_CANDIDATE.md`, l. 1108, not the frozen text), the runbook (l. 598, "stop-and-report"), and `compute_cap` as a choice of `--run-stopped`, for which no rule is left.
- **Tests:** on the finished state 322 pass, 1 fails (the flag `FROZEN`, as it must). On the old programs they fail. Many only because the old verdict lacks two new names; with these names added, 20 still fail.
- **The 36 recorded tours:** old and new programs give the same verdict and the same failures in both judges, byte for byte (checksum `fa0061ab9b668a86`), and the judges agree on all 36. The four patches touch neither judge's rules for a tour.

**Not checked:** a real run, `scored_run_recorder.py`, whether a real power cut on this disk leaves what the tests assume, the wording of the text (its own reader has done that).

**Must change first: R1 to R9 in `Y7`, `Y8` and `Y9`; R10 and R11 before the freeze; `Y10` may be merged as it is.**

## The four remade patches

`tools/apply_freeze_patches.sh` refuses them until a commit empties its list `AWAITING_REVIEW_REAL` and names a review. This is that review; it holds for exactly these files:

| Patch | SHA-256 |
|---|---|
| `04R4_reason_mapping_A_criteria.patch` | `54936f9ef22dd2bd013728f4982fd9a69182c2468f2bb0f63126daecc135ca08` |
| `05R4_reason_mapping_B_section_order.patch` | `458b949c73c0435c55095875289f0a2ff14b6f164f9b6de0d8b9bd8586743a0d` |
| `06R4_reason_mapping_C_verify_g4.patch` | `42e185a7a57f703f7451b03f9c5de8ff8a478f4c4b101d28cec94489d2115ea6` |
| `09R4_reason_mapping_D.patch` | `393637b97f8e4dd9d038673c7e6b866d1a252c71cadded8c0c73000a991ee5a1` |
