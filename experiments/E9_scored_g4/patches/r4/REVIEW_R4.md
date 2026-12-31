# The second reading of the freeze preparation after round 4

2026-12-30. **All readings were made by a model, not by a person and not by the user. They approve nothing**; every yes in `../../FREEZE_READINESS_R4.md` is still open. The reader worked in copies of his own and did not write any of the files he read; his findings reached the author through the coordinator, and this page sums them up from there.

| Reading | State | Result |
|---|---|---|
| first | `312ca64a` | **"must change first"**, points 1 to 9; three more came with it from the coordinator (10 to 12) |
| closing check | `4a48b8a5` | **"may be merged as preparation"; the gap programs "may be pinned as they are"** (`ebe5449afab9fa8666f9ffb78af1149e3696cac8f432fd0e1b02efde121ed961`); eight last points |
| final read | `e8182cae` | **"may be merged as preparation"**, after four small points |
| `Y7` to `Y10` | `3ef29b93` | **"must change first"**, R1 to R11 below |
| `Y7` to `Y11` | `0a09f9af` | **"must change first"**, S1 to S3 below, exact lines given; R1 to R11 closed |
| steps 2 and 3, run card, closed places | `c017fcf7`, `b499486e` | `g4-freeze-steps23` **"may be merged"**; `g4-freeze-text2-r4` **"must change first"**, block 2 of the run card (P1 to P3, the block is given) |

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

## Second reading of `Y7` to `Y9`, first reading of `Y11` (rule 6 of P-300)

2026-12-30, state `0a09f9af` (the patches are the same in `33c9760b` and `ca49dae2`), built with `apply_r4.sh` on main `c4e6cc49`: every step fits. A model's reading. No simulation. Reproduce: copy `review_rule6/attack_*.py` into `tests/` of the finished state, then `pytest -s -p no:cacheprovider -o addopts= tests/<file>`; each line with `@@` is one attack. New: `attack_second_reading.py` (N1 to N10), `attack_launcher_walk.py` (one power cut through the real launcher). `review_rule6/second_reading_repairs.diff` holds the exact lines of every repair below that has some, tried in a throwaway copy.

**R1 to R9 and R11 are closed.** All my old attacks give the right word now, in the verdict and in the launcher; R10 is closed too: the real second judge, asked through `second_judge()` on round 4's records, says PASS and agrees on 10 of 10, and one tour judged otherwise, left out, or invented gives a disagreement each time. R12 and the six starts are the user's, as before.

### Must change first (small, exact lines in the diff)

| # | Input | Result | Repair |
|---|---|---|---|
| **S1** (N3), `Y11` | A re-run ends with a Python error of our own **after** the tour, while the arrays are compared. The `try` stands around `execute_job` only | the log has the start line and nothing else, against the text ("an attempt that ends with a Python error leaves it in the log"). With the word "outside": **PASS, final** | the three lines `comps`, `old_rec`, `rdiff` go inside the `try`. Then NOT PASSED, whatever the line says |
| **S2** (N2), `Y7`, `log_end()` | It reads the **last** traceback of the log. Python prints one more, "Exception ignored in: ...", for errors while closing down | both ways wrong: our own `KeyError` followed by an ignored `BrokenPipeError`, word "outside": **PASS, final**. Disk full, followed by an ignored `AttributeError`, word "outside": **NOT PASSED, final** | a traceback right behind "Exception ignored" does not count |
| **S2** (N2c), `own_error()` | the program is ended from outside while it is starting a worker. The half-started worker then prints `EOFError: Ran out of input` or `UnpicklingError: pickle data was truncated`, and there is no exit line | **NOT PASSED, final**, against a proven outside cause. The window is short, once per tour | both names into `EITHER`: the written cause decides |
| **S3**, `Y8` | **Hand work that nobody will think of:** a power cut ends the recorder too. Nothing asks for it before the resume; the procedure says so itself ("nothing checks that it runs"). Without its file the next kill for lack of memory is "not shown" | the second one is NOT PASSED, final, for an end that came from outside | the launcher refuses every start while no `scored_run_recorder.py` runs. The launcher is not a frozen file. If P-300's text says that no program checks it, that half sentence goes |

### Nice to have

- **N1, a line of `STARTS.txt` without a log (`spare`): the author's own doubt is right.** `start2.log` is cut off right behind its launch line (cause written), and line 2 of `STARTS.txt` is another start, begun by hand with `run.py scored`. The two are paired, nobody asks how that start ended: PASS, final. It needs both accidents at once, and a tour lost there still needs its repeat; so not a must. Clean repair (in the diff): the launcher hands `run.py` its number and time, `run.py` writes them into its line, the verdict pairs by them and `spare` goes. One test has to change (`test_a_number_is_never_used_twice`: a second cause line).
- N5: `INTERRUPTIONS.txt` saved with a byte order mark cannot be read (INCOMPLETE, "line 1 cannot be read"). `utf-8-sig` instead of `utf-8`.
- After a power cut in the re-runs the program mends the log and then says "REFUSED ... already has a result" (N6a to N6c). It has done the right thing, but reads like a failure. One printed line: "mended after a power cut".
- N8: if the second judge cannot be started at all, `verdict.py` ends with a traceback and keeps no report. No PASS, so harmless.
- N2e: a thread of our own dies of a `ValueError`, the run goes on and ends with exit 0: clean end. The report could name every traceback in a log that ended well.
- Exit 135 (bus error) and `RuntimeError: can't start new thread` count as our own. On this kind of machine a bus error comes from a disk or file that can no longer be read, so from outside more often than from us. I had asked for it in R1; asking for a cause would be fairer. A choice, not a fault.
- N4: whoever judges between the power cut and the resume can read INVALID (an array without its record, a record without its line). It is not final and the resume mends it, but only a torn last line gets the sentence "resume once".
- N6e: a result "not identical" that is itself torn is set aside and may be drawn again. It takes a power cut within the writing of a few kilobytes; the piece stays in `set_aside/` and in the report.

### The two choices

- **An end by our own program before every INVALID: right.** P-300 makes it the end of the test, INVALID would leave a second try open, and the causes stay listed.
- **INCOMPLETE, never "PASS (provisional)": right.** `status_by_the_records` still says what the first judge found. Exit code 1 as before for INCOMPLETE.

### What the operator writes, and when

| Case | By hand | Who reminds |
|---|---|---|
| no interruption | nothing in `INTERRUPTIONS.txt`. Before: the recorder. After: re-runs of 33000 and 33001, commit records and logs, `verdict.py` | recorder: nobody (S3). The rest: `verdict.py` says INCOMPLETE and names it, also when the commit was forgotten |
| one power cut in the run | start the recorder again; `--resume` is refused and prints how the line begins; **one line**: `start1.log 2026-12-30T20:17:09Z: outside \| power cut, boot id changed`; `--resume` again. After the end also the re-run of the lost tour | the line: the launcher. The lost tour: `verdict.py`, by name. The recorder: nobody (S3) |
| a power cut in a re-run | the same command again. If the attempt has no result: one line `rerun 3 TIME: outside \| ...` | `verdict.py` prints its beginning |
| waited for memory in vain (exit 3) | nothing | |

Tried with stand-ins, pasting only what the programs print: both ways through end with PASS. Between two starts nothing may be committed (a changed tracked file stops the launcher); the procedure commits only at the end, so this fits.

### `Y11`: does it change what a repeat computes?

No. The job, the seeds, the comparison and the list of fields left out of it are unchanged. Round 4's record of s28175, handed back by a stand-in, is identical with the old and the new program (0 differences), and one changed last bit is not identical in both. New is only: the worker always gets one thread, also when the shell says 7 (tried with a real worker; the old one got 7). Round 4 was flown with 1, so the repeat is now closer to the record, not further from it. A real repeat was not flown.

### Checked and found right

- No file of the patches is on the controller list (`run.py`, `verdict.py`, `selfcheck.py`, `run_scored.sh` and tests only). What was said above about P-210 (2) still holds.
- The 36 recorded tours: the same verdicts and failures with old and new programs in both judges, checksum `fa0061ab9b668a86` as in the first reading; the judges differ on none.
- Second judge: no word, a crash, another exit code, "INCOMPLETE": never PASS. "INVALID", "NOT PASSED" or one tour judged otherwise: NOT PASSED. It is asked afresh each time, so an old result cannot stand in.
- Logs: empty, all zeros, gone (seen through `HEAD_at_launch.txt`): a cause is asked for. A log deleted together with that list is not noticed; that is no accident.
- Re-run log: a result without its line, a torn line, a missing line end are mended and nothing is drawn twice; a result "not identical" survives the mending and gives INVALID; one with an error of our own gives NOT PASSED.
- Tests (verdict, runner, re-runs, launcher, lost tours) on the finished state: 391 pass, 1 fails (the flag `FROZEN`, as it must), 1 skipped. With all repairs of the diff the same tests pass, after the one change named in N1.

**Not checked:** a real run and a real repeat; the recorder; a real power cut; the frozen-path and freeze-test groups; the text and the page.

**Must change first: S1 (`Y11`), S2 (`Y7`), S3 (`Y8`). With the lines of the diff taken over as they are, `Y7` to `Y11` may be merged as preparation without a further reading.**

## Reading before the 30 plans: `g4-freeze-steps23`, the run card, the closed places

2026-12-31, a model's reading. States: `g4-freeze-steps23` `c017fcf7` (with `B2R4`), `g4-freeze-text2-r4` `b499486e`, main `fde20b54`. No planner, no simulation. The card's own commands were run in a throwaway repository with the real `compile_batch.py`, `fill_scored_trials.py`, `scored_list.py` and the real check behind `gap_check.py confirm`; planner, compiler, plan list and the measuring itself were stand-ins.

### A. `g4-freeze-steps23`: may be merged

- **Nothing unexpected comes in.** 88 files up to `f7d91315`, then one test (`B2R4`). `run.py` and `criteria.py`: the same program without comments and docstrings (compared as syntax trees). `verdict.py`: `--run-stopped` changes only "final" of a NOT PASSED with tours missing, never the word, and only in a scored run; two sentences more in the report. `scored_list.py`: 2.0 GB (P-193) is only the value that the fill program must be given; the rest is `R11` and the two new reasons.
- **The 36 recorded tours:** same verdicts and failures with the programs of main and of the branch, in both judges (checksum `fa0061ab9b668a86`).
- **Frozen lists:** no file of the controller list, none of the lists I could read as text (`E8_scored_g2/run.py`, `D12`). G1 and G3 keep theirs in another form; that is left to the freeze-test groups, not run here.
- **Nothing starts by mistake:** `FROZEN` is False, there is no `scored_trials.json`, `run.py scored` and its dry run refuse (tried). `post_pr2.sh` starts no simulation. `scored_ledger_beacon.sh` pushes to GitHub, but only started by hand with four paths.
- **Public repository:** no private data, no personal path, "the other project" without its name, no foreign file that needs a licence, no model named as author.
- Tests of verdict, scored list, provenance, fill program, seed search, launcher, memory value: 276 pass.
- *Nice to have:* `docs/G4_POST_PILOT_RUNBOOK.md` step 10 still has its own compile command: three processes, one piece, and **no `--note`**. Whoever takes it loses the hours, because the fill program refuses every such plan. One line above it: "Superseded: `experiments/E9_scored_g4/patches/r4/RUN_CARD_PLANS_R4.md`."

### B. `RUN_CARD_PLANS_R4.md`: must change first, block 2 only

| # | Input | Result | Repair |
|---|---|---|---|
| **P1** | the kernel ends the one worker for lack of memory (tried: killed in plan 3) | `compile_batch.py` **waits for ever**, without a word: `Pool` starts a new worker, but the lost plan never comes back. The night is lost | a limit of 3 hours per piece and one repeat; before each piece wait for 4 GB of free memory, as round 4's card did. The card has no memory check now |
| **P2** | Ctrl-C in piece 2, the block pasted as a whole (tried in a real terminal) | the loop ends, but `ALL` is still 1: the next line **commits the unfinished set** as "the scored plans, first draws" (9 files), possibly with half a plan. Nothing is lost for good, the next pass makes them again, but the message is false, and the card says Ctrl-C is safe | `ALL=0` at the start, 1 only after piece 6 |
| **P3** | an error of our own in one plan (tried: `MemoryError`) | the piece counts as done and is committed; it shows only in block 4. The table then says "remove that piece's summary, block 2 again", but blocks 3 and 4 would refuse: the old list, the old result and the old work folder are still there | seen at once: such a piece is not done, the same block makes it again |

The block below takes the place of block 2. Tried with the same stand-ins: killed worker, 30 plans without a hand; Ctrl-C, no commit; own error, "STOPPED in piece 1", the same block again finishes.

```bash
# 2. (step 4) the plans, in six pieces of five; the same block goes on after any break
free4() { until awk '/^MemAvailable:/ {exit !($2 >= 4194304)}' /proc/meminfo; do echo "$(date +%T) waiting for 4 GB of free memory"; sleep 60; done; }
whole() { $P -B -c "import json, sys; sys.exit(any((r['fail'] or {}).get('kind') == 'harness' for r in json.load(open(sys.argv[1]))['records']))" $1 2> /dev/null; }        # there, readable, no error of our own
compile() { local out=$D28/results/compile_scored_g4_k8x568sg10_$1.json
  whole $out && { echo "piece $1 is done"; return 0; }; free4
  (cd $D28 && timeout --foreground 3h $P -B compile_batch.py --seeds $2 --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 1 --keep results/compiled/scored_g4 --note "$NOTE" --out results/compile_scored_g4_k8x568sg10_$1.json) 2>&1 | tee -a $KEEP/compile.log; local rc=${PIPESTATUS[0]}
  [ $rc = 0 ] && ! whole $out && { echo "piece $1: an error of our own, see above"; rc=1; }; return $rc; }
ALL=0; for x in 1:533000,533001,533002,533003,533004 2:533005,533006,533007,533008,533009 3:533010,533011,533012,533013,533014 4:533015,533016,533017,533018,533019 5:533500,533501,533502,533503,533504 6:533505,533506,533507,533508,533509; do
  compile ${x%%:*} ${x#*:}; rc=$?; [ $rc = 124 ] && { echo "piece ${x%%:*}: no end within 3 hours (a killed worker hangs for ever); once more"; compile ${x%%:*} ${x#*:}; rc=$?; }
  [ $rc = 0 ] || { echo "STOPPED in piece ${x%%:*}"; break; }; [ ${x%%:*} = 6 ] && ALL=1; done; ls $PLANS | wc -l
[ $ALL = 1 ] && git add $PLANS $D28/results/compile_scored_g4_k8x568sg10_*.json && git commit -m "G4: the scored plans, first draws" && git log -1 --stat | tail -3        # at once; if it fails: commit again, NEVER git reset
```

**Nice to have on the card:**

- Row 3: also `git add` the renamed `..._1` files (they stay untracked now). They show why the draw was replaced.
- Row 4: after `fill --decision-row P-NNN` come the last lines of block 4 (from `scored_list.py` on), not the whole block: its `fill` without the row ends with 4 again.
- In a new window `compile` and `fill` do not exist yet: "block 0, block 2 (all pieces are done), then ..." for the replaced draws.
- `cp -n` keeps an older `scored_trials.json` without stopping. Behind it: `&& cmp $KEEP/scored_trials.json $E9/scored_trials.json`.
- The first `git status` in WSL took 5 minutes and more here (the index is written by Windows). One word, so that nobody breaks it off.
- One sentence: until step 7 is done nobody merges, switches or edits in this folder. A later piece would load the changed program; step 10 would find it, but only after the hours.

**Answers to the questions**

- *Lost or doubled?* Nothing for good. Between pieces, inside a piece, between plans and commit, during the gaps (every plan is written whole), during the fill program (writes nothing before it is done): the same block again finishes. A torn summary does not count as done. After a failed `fill` nothing is committed (tried for exits 1, 2, 3, 4).
- *Chosen by its result?* No. The draws come from the seeds, the fill program takes them in order, a second replacement is refused (tried: exit 2), and a plan made again is the same plan. All output stays in `compile.log`; it lies outside the repository and should be kept.
- *Accepted later?* Same tag, `--note`, ranks, length and one compiler commit in every piece: accepted by the fill program and rule `R10`. Step 10 compiles with the note of the list and measures with the list of the last pass, whose name the card keeps. Not run: step 10 itself.
- *Stops for the user?* Yes: gaps below 5 mm (exit 4), more than one replaced tour (2), after his stop (5). One replaced tour goes on without a question, as P-300 rule 1 and P-303 say.
- *Time:* 30 x 751 s are 6.3 hours; 751 s holds the start of the program, which now happens six times, so about 6.5 to 7 hours alone. Beside heavy work plan for up to twice that: in round 3, with three processes, single plans took up to 1,650 s. Step 10 takes the same again.
- *Memory:* 0.7 GB for one process. Beside another heavy job only the 4 GB wait and P1 keep the night.

### C. The text: may be merged; one check must exist before the freeze

- **The closed places say what P-303 says, no more:** six starts, 1.5 GB when it is ended, the exception to P-210 (2), both numbers in every report, the words approved, the four things not approved. The page is the one that he read (checksum as in P-303).
- **`page_problems()`** finds every changed word **inside** an approved passage and every change of a closing. It does **not** find what is put before or behind one (tried: "No longer valid:" before the pass sentence; "One failed tour is allowed." behind rule 5; a second pass sentence with other numbers; "Seven if needed." behind the six starts). As long as the text comes only from `make`, that is no way in, because the test compares the whole text.
- **C1, before the freeze (step 12), not before this merge:** after `make` the open places are filled in **by hand**, and nothing looks at the text again; `check` can then only say DIFFERENT. So a slip in an approved passage would be frozen. A third word, `final`, closes both holes: the finished text must be what `make` gives, with something else only in the places of the marks. Tried: it finds all of the above and a changed "2.0 degrees".

```python
def only_filled(made: str, final: str) -> list[str]:
    """[] if `final` is `made` with every open place filled in and nothing changed outside them."""
    parts = re.split(r"\u27e6.*?\u27e7", made, flags=re.S)
    if not final.startswith(parts[0]):
        return ["changed before the first open place"]
    i = len(parts[0])
    for n, p in enumerate(parts[1:], 1):
        j = final.find(p, i) if n < len(parts) - 1 else (len(final) - len(p) if final.endswith(p) else -1)
        if j < i:
            return [f"changed behind open place {n}: {' '.join(p.split())[:80]!r}"]
        i = j + len(p)
    return [] if "\u27e6" not in final else ["an open place is left"]
# main(): choices=["make", "check", "final"]; after page_problems():
    if a.what == "final":
        bad = only_filled(text, a.text.read_bytes().replace(b"\r\n", b"\n").decode("utf-8"))
        print("\n".join(bad) or "The finished text is what the state gives, with the open places filled in.")
        return 1 if bad else 0
```

and in step 12 of the procedure: "`make_prereg_text.py final ...` exit 0".

**Not checked:** a real plan or gap, step 10, the frozen-path and freeze-test groups, a real power cut, the words of the text beyond the places closed by P-303.

**`g4-freeze-steps23`: may be merged. `g4-freeze-text2-r4`: must change first, block 2 of the card (P1 to P3, block given); with it as it stands, may be merged without a further reading. C1 before the freeze.**

## The four remade patches

`tools/apply_freeze_patches.sh` refuses them until a commit empties its list `AWAITING_REVIEW_REAL` and names a review. This is that review; it holds for exactly these files:

| Patch | SHA-256 |
|---|---|
| `04R4_reason_mapping_A_criteria.patch` | `54936f9ef22dd2bd013728f4982fd9a69182c2468f2bb0f63126daecc135ca08` |
| `05R4_reason_mapping_B_section_order.patch` | `458b949c73c0435c55095875289f0a2ff14b6f164f9b6de0d8b9bd8586743a0d` |
| `06R4_reason_mapping_C_verify_g4.patch` | `42e185a7a57f703f7451b03f9c5de8ff8a478f4c4b101d28cec94489d2115ea6` |
| `09R4_reason_mapping_D.patch` | `393637b97f8e4dd9d038673c7e6b866d1a252c71cadded8c0c73000a991ee5a1` |
