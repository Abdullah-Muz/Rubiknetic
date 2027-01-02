# Independent review of the v3.1 code: memory and restart rule (UNSCORED; REVIEW DRAFT)

2026-12-23. Reviewed: `da0a8b1b..1c3ebe7c` (draft v3.1, `V31_CODE_STATUS.md`, code). Same reviewer as the v2 review and the v3 closure check. MuJoCo
blocked, one Python process at a time, at least 9650 MB available. Nothing under `pilot_r3/run` or `pilot_r3/logs` was read or listed.
Labels: `FACT` (test or code read), `INFERENCE`, `PROPOSAL`.

Attack tests: `review_tests/test_review_v31_code.py`, not part of the suite: 3 pass, 14 are strict expected failures. Each states the behaviour I ask for
and names its finding. Memory values and `/proc` are made up; two tests use the runner's real process pool and real signals.

## Verdict: READY WITH CHANGES. `RESUME_ENABLED` stays off

- **An honest run with one outside crash passes** (`FACT`), also through the real pool: once ended by the runner at low memory, once killed by a signal while paused.
- Two crashes of one solve, an altered or missing evidence file and a dropped attempt are caught.
- **But an inside crash can still be called "outside"** (A1, A2), and the readings that decide can be added by hand (B1).

## 1. Earlier findings

| Id | Status | Evidence |
|---|---|---|
| D1 | CLOSED | the re-run keeps the log; `--neutral` compares a separate run and cannot void anything |
| D2 | CLOSED | `g6_runner.py` leaves before every check that uses X; `start_outcome` has no X as input. Camera lists cannot start yet |
| D3 | CLOSED | v3.1 §3.1: item 5 only after all registered solves |
| D4 | **PARTLY** | the new rule is better and its figures are right (§5), but it has no minimum number of operations (G1) and no program applies it |
| D5 | CLOSED | missing or incomplete log: not solved, and the run can become final |
| D6 | **PARTLY** | the memory watch works; the restart rule has the gaps below |
| D7 | CLOSED | 43.1 h under 60 h and 18.5 h under 20 h recompute; the draws are named |
| N1 | **PARTLY** | one simulation, leaks closed on paper; the executor does not exist and depends on G5 |
| N2 | CLOSED | log applied, second path through `qpos`, trace comparisons counted. Both scorers receive the *same* pose result, so this one check is not made twice. No real run yet |

## 2. Attacks on the crash rule

### High

- **A1. A crash of our own program reads "external".** `FACT` (real pool): the worker ended itself with a segmentation fault. During the same solve another project's
  process had been killed for memory, and free memory had dipped once below 2 GB. Result: external, restart. The rule never looks at **how** the worker ended.
  The runner is the worker's parent and can read the exit signal: 9 for a memory kill, 11 or 6 for a crash.
- **A2. The proof is not tied to the time of the crash.** `FACT`: one low reading, four normal ones up to 10 GB, then a crash: external. The counter of memory kills is
  compared with the *beginning* of the solve, up to 12 hours earlier. On this machine nine kills were counted since one boot, so it will often have risen.
- **B1. Readings can be made up.** `FACT`: the runner had died with no proof. One line "0.9 GB" added by hand to `memory.jsonl` before `g6_exec.py interruption` gave external. The log is not
  chained, and its hash is stored nowhere.

### Medium

- **B2. A later restart of WSL proves an earlier crash.** `FACT`: see §3.
- **A3. The real error can be lost.** `FACT`: the solve ended with its own `MemoryError`, writing the evidence failed (disk full), and WSL was restarted later: external. The command always
  assumes "killed" and "no error". Write the error to the registry first.
- **A4. Our own leak is not seen if it is in swap.** `FACT`: `own_memory_gb` counts `VmRSS` only. 0.3 GB resident with 5 GB in swap reads 0.3. Add `VmSwap`. The PR3 tool review met the same trap.
- **B3. The mark "a verdict was run" can be deleted**, and a verdict on a copy of the folder leaves no mark. `FACT` for the deletion. Put the mark into the registry.
- **B6. Other tools open the records without a mark.** `FACT`: `g6_rescore.rescore` returns the pass or fail of every recorded solve for a run without evidence. As read, `g6_pose_rescore.py` opens them too.
- **C1. An honest kill can void the run.** `FACT`: if the runner dies after the registry line and before the BEGUN line, nothing was simulated, but every resume is refused and the run is INVALID
  for good. The window is short; the damage is 8 to 16 days of results. Allow exactly this case: a last registry line without a BEGUN line, and no trace of the solve.
- **C4. Pauses use up the time cap** (`INFERENCE`, code read). `wall_s` contains the pause, up to 6 hours each. On a slow machine the 71 h block cap for stage S leaves only 9 h over the solves (meant for
  compiling), so two long pauses can leave solves unstarted, and these count as failures. This contradicts v3.1 §6.2. Subtract logged pauses.

### Low

- **B4.** `FACT`: deleting `memory.jsonl` after the run changes nothing: still REPORTED. A run whose watch never worked looks the same.
- **B5.** `FACT`: evidence written *after* the restart is accepted if the refusal was bypassed. The order of the registry lines shows it; check it.
- **B7** (read): the combined verdict does not show interruptions of the reproducibility re-run, although "every attempt in every report" is the rule.
- **C2.** `FACT`: one unreadable value among the last ten turns an honest stop after a 6-hour pause into "unproven", which ends the run.
- **C5** (read): if the runner dies while the worker is paused, the worker stays halted and keeps its memory. The command refuses ("still alive") and does not tell the operator what to do. Name the
  process and the command that ends it.
- **C6** (`INFERENCE`): `wsl --terminate` restarts the distribution but not the kernel, so `boot_id` stays the same and an honest case reads "unproven".

### Do the fixtures match what the runner writes?

**Mostly yes** (`FACT`). STARTS, BEGUN, ledger, registry and evidence come from the runner itself, not from made-up text, so the PR3 mistake is not repeated. Two gaps:
- The made-up memory lines have no `time`, and log 0.34 GB as "run". The real watch would write "pause", then "stop", and end the solve itself.
- No interruption test used the real pool. All ran in one process, where the watch is never called. My two pool tests close this gap; put them into the suite.

## 3. What should count as proof of an outside crash?

**A deliberate `wsl --shutdown`: not acceptable as "proven outside".** The program cannot tell it from a reboot, and today it even covers a crash that happened hours before (B2). The
gain from cheating is small: if solves repeat exactly, the restart gives the same result, and a restart never counts for k₁ or item 4. The honest wording matters more.
`PROPOSAL`, fixed before the first run:
1. A restart counts only if the last 30-second line is at most 60 seconds older than the end of the old kernel's life, so that crash and restart are one event.
2. The operator states in the evidence file whether the restart was deliberate. A deliberate one during a solve is an own interruption: **failed solve**.
3. The report says "the machine was restarted; reason as stated by the operator", not "proven".

**Should the runner write its own state every 30 seconds? Yes.** Half of it exists. Add to each line: the kill counter, `boot_id`, the worker's process number, its `VmSize`, `VmRSS` and
`VmSwap`, whether it is paused, and the hash of the line before. Store the last hash in the registry when a solve begins and ends. Then, without administrator rights, "outside" needs all of:
- exit signal 9, **not** sent by the runner;
- the kill counter rose between the last two readings, not since the beginning;
- the last reading before the crash is below 2 GB;
- the worker's size, swap included, was normal in that reading.

What is still missing against PR3's standard is the kernel's own line naming the victim. `INFERENCE`, not tested here: if the runner is started in its own control group, the file
`memory.events` of that group counts memory kills of **its own** processes and can be read without administrator rights. That would be nearly direct proof. Otherwise the
report must say: "that our worker was the victim is an inference from signal, time and size".

## 4. Can a pause change the physics?

**I found nothing that depends on real time in the stepping code** (`FACT`, search over the frozen executor files and the folders they load): `perf_counter` and `sleep` fill
`wall_s` fields, print progress or serve a viewer. There are no timers, threads or time-outs, and I saw no random generator without a seed. Not covered: MuJoCo's compiled code.
- The author's test proves less than it says: it allows clock calls in any function named `run`, and `seq_tour.run` **is** the whole tour. My search covered that function by hand. Forbid them there.
- The bitwise comparison of a paused and an unpaused tour stays necessary, after PR3.

## 5. The go rule, recomputed

My own simulation of the arithmetic (60,000 draws per cell, real spread of solve lengths):

| True rate | No failure ends a solve | Every failure ends it | Rate differs from solve to solve |
|---|---|---|---|
| **1 % (good), stopped** | **5.9 %** | **7.9 %** | 8.9 % |
| 1.51 %, passes | 71 % | 74 % | 76 % |
| 2 %, passes | 42 % | 52 % | 57 % |
| 3 %, passes | 8 % | 18 % | 24 % |
| **4 % (poor), passes** | **0.7 %** | **4.7 %** | 8.2 % |

- **The claims of 5-8 % and 1-5 % are confirmed** under independence. If failures cluster by solve, a poor robot passes in about 8 %. Together with the S1 line a good robot is stopped in up to 9.3 %.
- **G1, Medium: no minimum.** `FACT`: `go(1, 0)` and `go(50, 0)` say "go". Solves that crash without a record add no operations and no failures, so six crashes and one clean short solve pass.
  Require all 7 solves to have a record and at least 300 operations, and count a failed solve without a failing operation as one failure.

## 6. May `RESUME_ENABLED` be switched on?

**Not now.** Conditions:

| For | Needed |
|---|---|
| preparation solves | A1, A2, A3, A4, B1, B2 and C1 fixed; my tests for them pass as ordinary tests; the two pool tests are in the suite; one bitwise pause test on a real tour after PR3; a decision-log row |
| registered solves | also B3, B5, B6, B7, C4, and the 30-second log of §3 |

No third full review is needed for the first line: a check that the tests flip and that the honest cases still pass is enough. Until then a run without a resume is safe: it stops, and nothing is counted wrongly.

## 7. Decisions for the user

1. Is a deliberate restart of WSL during a solve a failed solve? I recommend yes.
2. Is the proof of §3 without the kernel's own line good enough for registered solves? I recommend yes, with the stated wording.

## 8. Not checked

The author's 764 tests; the S1 launcher beyond reading; a real tour, pause or memory kill; a real restart of WSL; whether `memory.events` works here; the camera module beyond reading.

## Closure check (of `362df4f7`, added 2026-12-23, about 05:50Z)

The text above is unchanged. Same limits; at least 9430 MB available before each run. **Result: READY. All findings are closed. For preparation solves `RESUME_ENABLED` may be switched on after the
bitwise pause test and a decision-log row.**

### Findings

| Finding | State | My evidence |
|---|---|---|
| A1 own crash read as outside | CLOSED | eight kinds of ending tried with real processes in the worst minute; none reads "external" (below) |
| A2 proof not tied to the time | CLOSED | with the runner's *own* readings: recovered memory, or a counter that rose two minutes earlier: "unproven"; the honest case: "external" |
| A3, A4, B2, B3, B5, C2 | CLOSED | code read; my tests pass |
| B1 made-up readings | CLOSED | also when the line is added while the runner is alive |
| B4 | CLOSED | a changed or deleted log voids the run; the report shows the longest gap |
| B6, B7, C4, C5, C6 | CLOSED | code read; the author's tests |
| C1 | CLOSED | only the last begin, and only without any trace |
| G1 | CLOSED | seven records and 200 operations; the rule is still applied by no program |
| Clock test, pool tests | CLOSED | `seq_tour.run` may contain no clock call; both pool tests are in the suite |

**Were my attacks weakened? No.** The file differs from mine only in the 13 marks, their helper, the introduction and one import path. Shared helpers changed: `outside()` now feeds the runner's own watch, as in a real
run. Because hand-written log lines no longer count, two of my tests (A2, B1) now pass without reaching the new time rule, so I tested that rule separately. The old copy in `review_tests/` should be
deleted: its strict marks now make it fail.

### The seven files

| File | Result | | File | Result |
|---|---|---|---|---|
| runner | 9 passed | | c13_probe | 11 passed |
| docs_consistency | 14 passed, 1 skipped | | s1p2_compile | 19 passed |
| d53_findings | 9 passed | | compile | 13 passed, 2 skipped |
| seed_audit | 17 passed, 1 skipped | | **together** | **92 passed, 4 skipped, 0 failed** |

My attack file: 17 passed. The skips are the known ones (they read PR2 files or need the whole folder).

### G1: 200 or 300 operations?

**The author is right.** Own simulation, 60,000 draws, real spread of solve lengths:

| Share of failures that end a solve | Good robot stopped: 200 / 300 | Poor robot passes: 200 / 300 |
|---|---|---|
| none | 6.0 / 6.0 % | 0.8 / 0.8 % |
| one in four (as in PR2) | 7.1 / 10.4 % | 1.3 / 1.0 % |
| all | **8.6 / 47.1 %** | **4.2 / 0.2 %** |

The 47 % is the extreme case, but 300 misses the 10 % target already at one in four. My number was a mistake.

### Is it honest to go on after a crash of our own?

**Yes.** N is fixed, the solve is a failure and never begins again, the code hash is checked at every start, and every attempt is in the report. `FACT` (my test): two own crashes in three solves give 3 in N and both as failed.
Two additions (`PROPOSAL`):
- the report's first line gives the number of own and unproven crashes; two or more flag the run for review;
- if the solve chosen for the reproducibility re-run is the one that crashed, the run can never become final while G-24 (iv) b is off. Decide that rule before the registered runs.

### Does the G6 code see an own crash in every form?

**Yes, because it does not read the kernel log.** The runner reads from the operating system how its worker ended. `FACT`, real processes, with low memory and a rising kill counter:

| Ending | Result | | Ending | Result |
|---|---|---|---|---|
| segmentation fault, sent or real (null pointer) | internal, 11 | | program calls `exit(1)` (as I expect of a fatal MuJoCo error) | internal |
| abort, sent or real | internal, 6 | | exit code 0 without a result | unproven |
| signal 15 | unproven | | signal 24 (time limit) | unproven |

All eight fail the solve. WSL's `CaptureCrash` wrote its dump and the runner still saw the right signal. **Low:** "unproven" endings other than signal 9 are also our own program's. For the go rule they should count as a failure, not be
replaced by another solve. **Limit:** a `kill -9` by hand in the same minute as another project's memory kill still reads "external". State it.

### `RESUME_ENABLED`

For preparation solves: **yes**, after (1) the bitwise pause test on a real tour, after PR3, and (2) a decision-log row. The seven tests named in §6 now pass. For registered solves: also G-24 (iv) b decided and the go rule applied by a program.

### Side effect of my tests: please read

`FACT`: WSL writes a crash dump for every real crash signal to `C:\Users\<user>\AppData\Local\Temp\wsl-crashes`. The file name holds the time, the process number and the signal, and no administrator rights are needed. My tests made **six** of
the ten files there (05:44:28Z to 05:45:46Z) and `INFERENCE`, by time, the three from 04:38Z to 04:42Z. The one at 04:58Z probably comes from the author's run of the same test.
- **These are not crashes of PR3 or of other projects.** `docs/REVIEW_CRASH_RULES_2026-12-23.md` (branch `g4-post-pr3-plan`) calls such python crashes "other work"; at least part of them came from these tests.
- `INFERENCE`: the folder seems to keep ten files, so my crashes may have pushed out older dumps. The oldest is now from 04:38Z. A dump from PR3's crash at 00:57Z, if there ever was one, would be gone; that none is there now proves nothing.
- `PROPOSAL`: do not run `test_d49_review_v31_code.py` while PR3 runs (test A1 crashes a real process), or replace its segmentation fault by a made-up signal. Copy the folder's file list into the PR3 evidence now.

**Not checked:** a real tour, pause or memory kill; the author's other 22 files; the kernel log.

## Review of `g6_go.py` and the crash counts (`2f13f5b3..2ef2ce41`, added 2026-12-23)

**Result: NOT READY.** Same limits. No test that crashes a process was run. Attack tests: `review_tests/test_review_go.py` (13: 6 pass, 7 strict expected failures, one per open point).

### Can "go" be reached wrongly?

**Refused as it should be** (`FACT`, the author's tests or code read): six records; a left-out run; an edited, removed or relabelled record; removed crash evidence; a repeated list or seed; an eighth solve; fewer than 200 operations; an altered or missing
result file; a scored start without a result.

| Id | Severity | Still possible (`FACT`, my tests) | `PROPOSAL` |
|---|---|---|---|
| **W1** | **High** | After "stop", the same solves run again under a **second registry** give "go", and a scored start that names this registry accepts it. The author states the limit, but the start does not guard against it | Only the repository's own registry counts for the go rule and for a scored start |
| **W3** | **High** | After "stop", long solves can be registered as "short": the start looks only at the kind of draw. `random_moves` with length 25 is accepted | Short means `random_moves` with length 10. Everything else needs "go". Apply the same test to the seven solves |
| **W4** | Medium | The result does not name the commit, the code or the settings of the solves. Solves with the two-layer hold were accepted, and an old "go" stays valid for changed code | Refuse another hold; store commit, code hashes and settings; compare them at the start |
| **W2** | Medium | A solve that ended by signal 15 counts neither operations nor a failure and is replaced. I asked for this in the closure check | Count every ending except a proven outside crash as a failure |
| **W5** | Low | Preparation solves that fail after the "go" are not seen at the start | Show them there |

### Can an honest set be refused?

- **V1, High.** `FACT`: any change to the pinned code makes earlier preparation runs INVALID. They may not be left out either, so **no decision is ever possible again**. Repairs during preparation are normal, and v3.1 §10 itself plans code changes
  before the freeze. `PROPOSAL`: a repair ends the set. A new full set of seven starts under a decision-log row that names the reason, and both sets are reported. Apply the go rule before any other code change.
- **V2, Low.** `FACT`: if the program dies after writing the result file and before the registry line, every later call fails. Accept an existing file with the same decision and solves.
- An honest set with one outside crash and a restart gets its decision.

### Do the test records have the real format?

**Mostly.** The run files are written by the real runner, and the tour data come from committed D10 records. Three things are not real: the D10 records lack the later D42 fields, the pose check is switched off, and the planned numbers are lowered (two solves,
30 operations). Seven solves with 200 operations are tested on small made-up entries only. The first real set should be checked by hand.

### The crash counts

They stand first in the primary, the combined and the kept verdict, and two or more own or unproven crashes set a flag. Closed.

### G-24 (iv) b and the crash rules

**The author's statement is true, but only for a crash in the original run** (`FACT`, my tests):

| The selected solve crashed in | Rule off | Rule b on |
|---|---|---|
| the original run | never final | next solve is re-run: final |
| **the re-run itself** (own or unproven crash) | never final | **never final** |

The second row is a new gap, and rule b does not close it. A second re-run counts as a repeat and voids the run (G-30). In stage S this also blocks stage R. `PROPOSAL` for the user, together with rule b: allow one declared second re-run of the same solve if the first
left no record and nothing it did leave differs from the original.

**The wording in `RESPONSE_REVIEW2_G24_IVB.md` section 4 is still right, but incomplete.** Drop its brackets, because C1 to C3 are built, and add:

> "Without an original record" includes a solve that failed under the interruption rule (draft v3.1 §5.4: own or unproven crash, or a second interruption); its evidence file must exist. A solve whose record comes from the one allowed restart has a record and
> is not skipped. The program still treats such a run as resumable, so its stop must be stated before the re-run. This rule does not cover a crash of the re-run itself.

With this the user can decide it after PR3.

### The deleted copy

**Yes, my closure check asked for it, and nothing is lost.** The suite's version differs only in the marks, the introduction, one import path and the new switch for test A1. The original remains in the history (`4dbce03e`).

## Closure check of `g6_go.py` (`91b3183d..ec37f1e4`, added 2026-12-23)

**Result: NOT READY.** W1 to W5, V1 and V2 are closed as I tested them, but there is one new way to a wrong "go" (Y1) and there are two dead ends for an honest operator (Z1, Y2).
Same limits. No test that crashes a process was run. New tests: `review_tests/test_review_go2.py` (4 strict expected failures: Y1 to Y4).

**My 13 attacks were not weakened** (`FACT`, compared line by line): only the seven marks, their helper, the introduction and one path changed. Both files run here: `test_d49_review_go.py` and `test_d49_go.py`, 40 passed.

| Finding | State | Evidence |
|---|---|---|
| W1 second registry | CLOSED for another file; **see Y1** | my test; `real_start.registry_gate` |
| W2, W3, W5 | CLOSED | my tests; the length is read from the turns; later runs must be named |
| W4 | CLOSED for G6 code, settings and hold; **see Y4** | my tests |
| V1 | CLOSED by the second set; **see Y2** | author's tests |
| V2 | CLOSED | my test |

### New ways to "go"

- **Y1, High: a bad set that was never committed can be deleted.** `FACT`: a preparation start asks only that *committed* versions are kept (`history_problems(..., committed=False)`). Seven bad solves, no commit, registry file deleted, seven new solves:
  nothing notices. "Commit after every run" is only a sentence in the README. `PROPOSAL`: every preparation start except the very first needs the present registry committed; push it as well.
- **Y3, Medium: a comment counts as a repair** (`FACT`), also after a "stop". It is shown in the report and is possible once. But the published chance changes: with two tries a poor robot (4 %) passes in up to 8 % of cases instead of 4 %, and in about
  16 % if failures cluster (`INFERENCE`). `PROPOSAL`: ignore comments; after a "stop" ask for a decision-log row that says why the repair explains the failures; state the two-try figures.
- **Y4, Medium: a "go" survives a changed controller.** `FACT`: the comparison covers the G6 files, not `seq_tour.py` or the G4 freeze commit. After a new G4 freeze the old "go" would still open stage R. `PROPOSAL`: store the freeze commit and compare it.

A set abandoned after a bad start is limited to one, needs a code change, and is reported first with its crashes and failures. That is honest, apart from Y3.

### What would block a good run for good

- **Z1, High: the plan's own next steps.** `FACT`: a scored start needs exactly the code of the preparation solves, apart from five switches. But v3.1 §10 builds k₁, the 10-failure stop and the counts "before the freeze", and the camera route (item 4) changes the
  integrity check and the re-scorer after that. A correction in `recolour.py` is planned too. Each of these voids a good "go". The only way out is the second set, so the one repair is used up by planned work; the next change is a dead end.
  `PROPOSAL`: build everything planned **before** the first preparation solve. For the camera route, decide now that its final code gets its own set, which does not count as a repair.
- **Y2, High: a repair without `--new-set`.** `FACT`: run 1, a repair, run 2. Run 1 is INVALID, so no decision is possible; `--new-set` compares only with the *last* run and refuses, because "the code has not changed". The only way out today is an artificial
  code change. `PROPOSAL`: compare with every run of the set, and refuse a start whose code differs from the set's first run.
- **Low, with a way out:** a freeze switch flipped between two preparation runs also makes the earlier run INVALID. Setting it back restores it and hides nothing. This should be written down.

**A documented way out that hides nothing** exists for a repair (`--new-set`) and for a third set (a decision of the user). It is missing for Z1 and Y2.

## Last closure check of `g6_go.py` (`fdb4076c..09ed5730`, 2026-12-23)

By my own cases (`review_tests/test_review_go3.py`, with a small made-up git repository and server), and by reading. `FACT` = shown by a test or read in the code. No test that crashes a process was run; nothing
under `pilot_r3/run` or `logs` was read; `main` was not touched; `RESUME_ENABLED` is still `False`.

**The simplification is right and most of it holds.** Two gaps can still change a go / no-go answer (H1, H2), and the written order of work does not pass the program (P1).

### Findings, ranked

| Id | Severity | Finding (`FACT`) | Smallest repair (`PROPOSAL`) |
|---|---|---|---|
| **H1** | High | **A bad run can still be hidden.** The list is announced and pushed, the run goes badly, its registry lines are not yet committed. The operator restores the pushed registry (`git checkout`), withdraws the list as a "typo" and runs other seeds. Result: "go", no failure, no crash. Only the withdrawal is shown, with the made-up reason | Every solve that was ever announced must be run in the set, with the same seed, or the user's row says why not. The same seed gives the same solve, so nothing is gained by hiding it |
| **P1** | High | **The planned order is refused.** Draft §10 has first machine runs (step 2), *then* `RESUME_ENABLED`, then the review, then the preparation set. But the program counts every such run as a preparation solve ("more records than planned"), and after the switch it refuses further lists as "not the code of the first run". `--new-set` refuses too, because a switch is no repair. Only a row of the user helps, and it uses up the second set | An announcement may say "machine check": allowed only before the first preparation solve, shown in the report, never counted, its seeds never used again |
| **H2** | Medium | **The user's approval after a "stop" can be avoided.** The operator looks at a complete bad set, does not write the decision, and starts a "repair". The set is then called "abandoned" and no approval is asked. It is reported, with its failures | Simpler than today: *every* second set after a repair needs the user's row |
| **S1** | Medium | **One slip blocks for good.** If a damaged registry is committed once (a merge mark, a shortened file) and then put right, every later start is refused, because the bad version stays in the history. The README's way back (`git checkout`) works only before the commit | A row of the user that names the bad commit; the program skips that one version and prints the row |
| **P2** | Medium | **`PLANNED` is not complete.** These edits are still foreseen later and would void a good "go": more files on the pinned list (v2 §10, item 7), the G4 scope words in the report text (item 9), the status of the registered seeds in `seed_audit.py`, and, if chosen, a time limit inside a solve (G-32) or another retry budget (G-9) | Add them to `PLANNED` or decide them before the first preparation solve |
| **S2** | Low | If somebody else has pushed to the branch, the start says that the history "cannot be read". The README names the network. The way back is `git pull` | One line in the table |

### 1. Your first question: both directions

- **Deleted, hidden, relabelled:** a set that was committed can no longer be removed or shortened, a run without an announcement does not count, and an announcement made after the run is refused. **What is left is H1.**
- **Comment-only change:** closed. Comments and introductions buy nothing. An empty statement (`pass`) in the named function still does (`FACT`); it is shown with its function, and the program cannot judge it.
- **Honest order, starting at the preparation set:** passes. Announce, commit, push, run, twice; "go"; the freeze switches flipped; the scored list accepted; still set 1. **The order from draft §10, step 2, does not pass (P1).**
- Y1 to Y4 as I tested them, and Z1 in its main part: closed. My four tests were not weakened (only the marks, their helper, the introduction and one path changed).

### 2. Small honest mistakes

| Mistake | Blocks for good? | Way back |
|---|---|---|
| typo in an announced list | no | withdraw with a reason, announce again; disclosed |
| failed push, no network | no | start refused until the push works (tested) |
| laptop sleeps | no (read, not run) | the solve goes on; the gap is in the report. If WSL restarts, that solve fails and the run goes on |
| announced, never started | no | withdraw; disclosed |
| a run or its files damaged | no | the user's row; the whole set is reported |
| code edited between two runs of a set | no | set it back, or a new set |
| **damaged registry committed** | **yes** | **none (S1)** |
| **one test run too many in set 1** | the set, yes | only the user's row (P1) |

### 3. Draft and program

They agree on the numbers, the hold, the lengths, the announcement and push, the comparison at a scored start, the camera set, the two-set limit and the printed chances. They differ in four places:
1. Draft §10: machine runs are "not counted as preparation solves". The program counts them (P1).
2. Draft §5.3: a new set after a "stop" needs the user. The program asks only if the "stop" was written down (H2).
3. The README and the program let an undecided set end by the user's row without a repair, and let a list be withdrawn. Draft §5.3 mentions neither.
4. Draft §10 says that everything planned is in `PLANNED`. It is not (P2).

### 4. What it still trusts

None of these needs more machinery, except where a finding above says so.
- **`PLANNED`:** somebody writes `True`. Only the reviewer checks that the change is built and tested.
- **The user's row:** the program looks for the words "preparation set 2 approved" in a committed row. A row that ends in "REFUSED" passes (`FACT`), and so would one written by the assistant under P-214. **The rule should say that P-214 does not cover it.**
- **The reason** of a withdrawal, the named defect, record and function, and that a "camera" change concerns the camera.
- **Solves run with other software**, or by calling the program's functions directly without the real start.
- **The server:** nobody rewrites the pushed branch. The registry is compared; its heads file is not.
- The run folders' own files, as before: registry, heads and folders rewritten together are not found.
- The simulator's own poses, and that a solve with the same seed repeats exactly (untested at full length).

### Tests, exact counts

One process at a time, at least 10,040 MB available. `test_d49_go.py` 34 passed; `test_d49_review_go.py` and `test_d49_review_go2.py` 17 passed; `test_d49_prereg_draft_v31.py` 8 passed. Together **59 passed, 0 failed**.
Mine: `test_review_go3.py`, 10 tests: **5 passed, 5 strict expected failures** (P1 twice, H1, H2, S1), each failing at its stated point. The tests use two solves of six turns with lowered planned numbers and replayed D10 tours.

### Not checked

A real start; the real GitHub server from WSL; a real laptop sleep; seven real records; the planned code, because none of it exists; the author's other test files; `test_d49_review_v31_code.py`, by order; PR3.

### Verdict: **READY WITH CHANGES**

Nothing can start today: all five planned changes are missing, and the program refuses the first set. So these repairs are not urgent, but **H1, P1, H2 and S1 must be done before the first list is announced**. H1, H2 and S1 are one rule each; H2 makes the program
simpler. P2 and S2 are additions to a list and a table. A check that my five tests then pass is enough; no further full review is needed.

## Check of the go-rule repairs (`efe445e1..27cc059a`, 2026-12-23)

My own cases: `review_tests/test_review_go4.py` (new) and `test_review_go3.py`. `FACT` = tested or read in the code. No process was crashed, nothing under `pilot_r3/run` or `logs` was read, `main` and `RESUME_ENABLED` are unchanged.

**H1, P1, H2, S1, P2 and S2 are repaired.** H1 leaves one narrow gap (R1).

### The two cases that were left as expected failures: both honest

- **Machine check.** My first version never said which run was the machine check. A program that guesses would let a bad solve be dropped. The author was right to refuse it. I rewrote the case with the new flag; it passes.
- **Row marked REFUSED.** My case recorded the defect. Such a row is now refused, as it should be. I turned the case round; it passes.

### Gaps that could turn a no-go into a go

| Id | Severity | Gap (`FACT`) | Smallest repair (`PROPOSAL`) |
|---|---|---|---|
| **R1** | Medium | **"Same solve" means only same seed and same draw.** The announcement does not hold the solution or the plan. So a badly run solve can be taken back before its lines are committed, its list withdrawn, and the same seeds announced with **another solution**. The rule "the same seed gives the same solve" then no longer holds. It needs a deliberate step and a new approval row for the changed list, but nothing in the report shows it | Put the solution and the plan's SHA-256 into the announcement. If they differ later, refuse, or ask for the user's row |
| **R2** | Medium | **A machine check blocks its seed, not its scramble.** The same draw can be reached with another seed and another offset. So scrambles can be tried first and the ones that go well chosen for the preparation set | Block the draw as well. The announcement already stores it |

Both are one comparison each. No other way to a wrong "go" was found.

### The five questions

1. **Machine checks.** A bad practice run cannot be renamed afterwards, and a machine check cannot follow the first preparation list, even a withdrawn one. Their number is unlimited. That is acceptable: they are shown, never counted, and a repair before the first set is honest. With R2 closed they reveal nothing about the counted solves.
2. **The five switches.** None is read by the controller or by the code that runs inside a solve (`FACT`, read). They allow a start, a resume, a scored run, the list pins, and the choice of the re-run solve. `RESUME_ENABLED` can only decide whether a run goes on after a crash.
3. **What is unlimited now:** machine checks, withdrawals, and sets with the user's row for each. The camera set stays at one. None of these is hidden.
4. **Way back from a damaged registry.** No entry that was ever committed whole can be dropped, altered or moved (`FACT`). A line that was never committed whole can go; it is shown, and its solve must be run anyway.
5. **Draft v3.1 and the program agree** on every rule I compared. The sentence "the same seed gives the same solve" becomes true only with R1 closed.

### Can an honest run be blocked for good?

Not by a slip in one working copy. **One case remains, on purpose:** two working copies each add entries, and both are committed and pushed. This is refused for ever. Avoid it by running G6 from one folder and one branch only; write that into the README.

### The rest, one line each

- Forgetting `--machine-check` on the first list rules machine checks out for good; the way on is the user's row. A question "is this a machine check?" would help.
- The final camera code cannot get a machine check of its own; a test run on it spoils its set.
- The printed chance speaks of two sets; with more sets it is higher (`INFERENCE`: about 12 % for a poor robot after three).
- A bad set stopped after six records is not called "complete" in the user's row; the report shows its failures.
- A later "no" of the user counts only if it uses the same words about the set.
- A scored list may reuse seeds from the preparation set; the reviewer must check the registered list.

### Tests, exact counts

One process at a time, `nice -n 15`, at least 12,160 MB available, each command under three minutes. `test_d49_go.py` 39 passed. `test_d49_review_go.py`, `test_d49_review_go2.py` and `test_d49_prereg_draft_v31.py` together 25 passed. Mine: `test_review_go3.py` 10 passed;
`test_review_go4.py` 3 passed and 2 strict expected failures (R1, R2). **Together 77 passed, 2 expected failures, 0 failed.**

### Not checked

A real start; the real GitHub server from WSL; the ten planned changes, because none is built; that a solve with the same seed and plan repeats exactly; the author's other test files; `test_d49_review_v31_code.py`, by order; PR3.

### Verdict: **READY WITH CHANGES**

R1 and R2 before the first list is announced. When my two cases pass, no further review of the go rule is needed until the planned code is built.
