# Independent review of the scored-run crash rules (2026-12-23; `PROPOSAL`; UNSCORED; nothing applied)

Reviewed: `g4-freeze-r3` `063e74aa..28ed6a96` (RW7, RW8, `FREEZE_COMMIT_EDITS.md` 2.10, rows C1-C9, the recorder) and
`g4-post-pr3-plan` `8a616fc9..c1b61af4` (runbook P14a). The reviewer is an AI assistant that did not write them. PR3's start 3
was taken as running; nothing under `pilot_r3/run/` or `logs/` was read. **By instruction no Python ran** (laptop on battery): this is
a reading review with git-only patch checks and two short read-only looks at the WSL kernel messages. The untested points are listed at the end.
Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## Verdict: READY WITH CHANGES

The idea is right, the patches apply, and an ordinary outside crash cannot ruin a clean run. But the inside/outside test does not
work on this machine as written (findings 1 and 2). RW7 and the recorder must change before the user is asked to approve C1-C4.

## Findings

| # | Severity | Where | Finding | Fix (`PROPOSAL`) |
|---|---|---|---|---|
| 1 | High | RW7 "python crash line (segfault, traps:, general protection)"; recorder `KERNEL_RE` | **A crash of our own code would not be seen.** `FACT`: the newest four crash messages on this machine read `WSL (7045 - CaptureCrash): Capturing crash for pid: 3002866, executable: !usr!bin!python3.12, signal: 11`. Signal 11 is a segfault, yet no `segfault` line stands beside them. The recorder copies none of these, and RW7 does not name them. So rule 2 would not fire: the crash would be "not shown" and get a resume | Add `CaptureCrash` to RW7 and to `KERNEL_RE`. It is better evidence than the old patterns: it gives the signal and a process id as seen inside WSL |
| 2 | High | recorder `new_kernel_lines`, `Chain.last_stamp` | **After a restart of WSL or the laptop, new kill lines are dropped.** Lines with a stamp at or below the highest one recorded are skipped, and a restart sets the kernel's clock back to zero. With the same `--out`, as the runbook says, every kill is lost until the new uptime passes the old one, possibly days. A restart is one of the outside causes the rules rely on (`INFERENCE` from the code) | Record the boot id (`/proc/sys/kernel/random/boot_id`) and start the stamps again when it changes |
| 3 | Medium | RW7 rule 3 | "The run is resumed once" can mean once per run or once per tour; the next sentence points to per tour. Then a fault of our own that comes and goes could hit five different tours and still end in PASS | Say which. I suggest: a second "not shown" interruption anywhere in the run goes to rule 2 or to the user |
| 4 | Medium | RW7 classes | Likely cases have no clear class: Ctrl-C or a closed terminal; an out-of-memory kill of the **runner** (the text names only the worker); a `MemoryError` or full disk without a kill; a `MEMWAIT` stop, where no tour is lost. All fall to "not shown", so the same tour lost twice to a real memory shortage without a kill line ends in NOT PASSED | Name each case. Treat a kill of the runner, and a `MemoryError` with low memory in the recorder's file, as outside. Exempt `MEMWAIT` stops. Say that Ctrl-C is never "outside" |
| 5 | Medium | RW7 memory bullet: "a tour lost this way is re-run, never scored as failed" | Not always true. `FACT` (`run.py`): after the first control step, an error that is neither `MemoryError` nor `OSError` becomes a failing record. The crash-prep document names this case; RW7 does not | State the exception, and that broken `STARTS.txt` / `LEDGER.txt` lines stay INVALID |
| 6 | Medium | rule 4 and the tools | `FACT`: neither `verdict.py` nor `verify_g4.py` notices a missing re-run of a lost tour. If one is forgotten, the first verdict is already final and of record. Only the order of work protects this | A small non-frozen check, run before the verdict: lost tours from `STARTS.txt` against results in `SELFCHECK_RUNS.txt` |
| 7 | Medium | crash-prep 3.1 against RW7, 2.10, P14a | Three parts of the evidence plan were dropped without saying so: the checksums of `STARTS.txt` and `LEDGER.txt` pushed after each tour (the only guard against deleting the last record and trying again); the ten largest other processes; the Windows-side log | Restore the push, from a separate worktree. For the others, restore them or say why not |
| 8 | Medium | recorder `sample`, `KERNEL_RE` | The outside class needs "other processes holding most of the memory", but neither those processes, nor the kernel's process table, nor even `MemTotal` is recorded | Record `MemTotal` and the names and sizes of the largest other processes |
| 9 | Medium | recorder docstring; test `KILL` | The process id of an out-of-memory line is not the one seen in WSL. `FACT`: PR3's killed worker was 2679074 in WSL and 4980 in the kernel log. The test uses 4980 for both, so it shows a match that cannot happen. The stated use of `uptime_s`, "to place the kernel's stamps", fails too: the last kernel stamp was 372,996 s while `/proc/uptime` showed 355,893 s | Match by name, size and the time the line was seen, and say so. Mark lines already in the buffer at start as old: they get the start time |
| 10 | Medium | P14a, C6: `grep -v '^RECORD'` | It leaves the `COMPUTE` lines, which give the hours used after each record. A clean tour that stopped early (about 0.5 h instead of 2.4 h) shows there, so the person classing the crash can see an outcome | Remove `COMPUTE` lines as well |
| 11 | Medium | recorder `Chain`, `record` | It can die or refuse in the situation it is for. A `MemoryError`, a write error or an undecodable `dmesg` byte is not caught. A half-written last line, for example after a power loss, makes the restart with the same `--out` refuse, and the runbook has no step for that | Catch and record these; on a half line, start a second file that names the first and its last good hash |
| 12 | Medium | recorder `--run-done` | It stops when the 30 tours are done, before the re-runs of P15 (5-24 h). A re-run lost to a crash would have no evidence | Keep it running until the last re-run |
| 13 | Low | recorder docstring | "A removed line breaks the chain" is not true for the last lines: cutting the end leaves a valid shorter chain. A gap shows only as a jump in the times; nothing reports it. If `oom_kill` rises without a kill line, that is not marked either | Say so; write the gap length into the `restart` line |
| 14 | Low | RW7 rule 2 "(NOT PASSED by F2, §6)" | F2 stands in §5.6; §6 is sample size and compute | §5.6 |
| 15 | Low | `FREEZE_COMMIT_EDITS.md` 2.10 | "Applied before S they would make S refuse": `FACT`, RW7 applies before S and all nine series patches still apply after it; RW8 itself does not apply before S | Correct the sentence |
| 16 | Low | 2.10, C9, P14a | The recorder is said to reach `main` "in its own commit" after merge 2. `FACT`: it is committed on `g4-freeze-r3`, so merge 2 already brings it | Say so; the `⟦FILL: recorder commit⟧` is that commit |
| 17 | Low | recorder `out_problem` | It refuses the runner's folder only. A file under another frozen folder of the repository is accepted and would block the next start | Refuse any path inside the repository |

## 1. Rules 1-4

- **Complete?** The three classes cover everything, because "not shown" takes the rest, but see findings 3 and 4.
- **Consistent?** With the start cap, the resume code, F2 and the §7.6 tool: yes, apart from findings 5 and 14. The rules are stricter than today's
  text, never looser.
- **Can a crash still buy an unmarked second try?** Not unmarked: `STARTS.txt` counts every start. But a crash of our own code would be marked wrongly
  (finding 1), and deleting the last record stays invisible (finding 7). Rule 4 compares the new record with a third run; it cannot show how the lost
  attempt was going.
- **Can an honest outside crash still ruin a clean run?** One ordinary kill: no. Still possible: six starts used up; the cases in findings 4 and 5; a
  power loss that breaks a log line (INVALID); a crash in the short moment when a re-run writes its result and its log line (INVALID). Rule 4 adds
  re-runs, so it makes that last case a little more likely.
- **Can the operator follow them?** Mostly. Missing: who classes the crash is only in C6, not in RW7; and where to commit the class. It should be a
  separate worktree, not the main checkout.

## 2. Rule 4: cost and lost re-runs

`INFERENCE` from PR2's walls (mean 2.4 h, longest 3.5 h): six starts allow at most five lost tours in a run that completes. The extra re-runs then take
about 12 h, at most about 17 h, besides 5-7 h for 33000 and 33001. The lost attempts cost up to the same again. One lost tour: about 2.4 h.

- **A re-run that is lost too:** `selfcheck.py` allows another attempt, because only a key with a *result* is refused. The aborted attempt is listed
  as such. RW7 does not say this, sets no limit, and does not say whether such a loss is classed.
- **An incomplete re-run:** `verdict.py` reports it as aborted but does not hold the verdict for it. The author is right (finding 6).
- **To add to the text:** if the lost tour is 33000 or 33001, one re-run serves both rules, since a second is refused. After an inside stop the lost
  tour has no record, so it cannot be re-run.

## 3. Recorder

- **It does not touch the runner, the results or a frozen path** (`FACT`, source read): it reads `/proc`, runs `dmesg`, checks that `RUN_DONE` exists, and
  appends to `--out`. It sends no signal. Its command line matches none of the launchers' name patterns that I read.
- **Memory shortage:** small, so an unlikely victim (`INFERENCE`), but see finding 11.
- **Tests:** the kill line has the real format. The `/proc` files are simplified, the ids are wrong (finding 9), and there is no test for a restart of the
  machine, a cut end, or a WSL crash line. Finding 2 passed unnoticed for that reason.

## 4. RW8

**True and plain, with one correction.** `FACT`: the reading comes from the simulation's state oracle, used for the audit only, and piece poses are not
in the record or its arrays. The final reading's field is `final_observed_state`; `observed_state` is the reading after each turn. A plainer version:
"The final cube state of each scored tour is one reading stored by the simulation. The positions of the pieces are not saved, so a reader can check
it only by running the tour again."

## 5. Patches

`FACT`, rebuilt from git objects only: `49cac47f` + the six branches + T1-T3 + SC1_01 + series S + SC1_02 + FC1-FC3 gives candidate `17ff6ac8`, as stated.
RW7 gives `aa815224`, RW8 `a483e749`, both in either order `de86013b`, after RW4A `845dc399`. RW4B with its value unfilled also takes both. Each changes the
candidate only; every other file stays the same. The draft changes only through the copy of section 2.8. Both hashes match. One sentence is wrong
(finding 15).

## 6. Rows C1-C9

**The split is right:** C1-C4 and C6 change something the user approved; C5 and C7-C9 only add evidence or disclosure. To add:
- **C2** should say plainly what it costs: one segfault of our own code ends the scored run as NOT PASSED, where today it would be resumed.
- **C3** needs the per-run or per-tour choice (finding 3), and **C4** the hours and the case of a lost re-run.
- The dropped evidence items (finding 7) belong in **C5**.

## Also for the coordinator: PR3's own cause reading

Ruling V8 rests partly on "no python crash line in the log during the window". `FACT`: the pattern in
`experiments/D58_pr3_rca/tools/v8.py` (l. 98) is `segfault|traps:|general protection`, so it cannot find a `CaptureCrash` line. `INFERENCE`: the kill line at 00:57:11Z explains the stop well by itself, so I do not expect a change. Search the
saved copy of `kern.log` for `CaptureCrash` once, and record the answer. The four crashes I saw are of `/usr/bin/python3.12`, which several projects here
use; I did not look into whose they were.

## Untested (needs Python; not run)

1. The recorder's 17 tests, and the recorder against the real `/proc` (does it list the right worker, and not also Python's helper process?).
2. Findings 2, 11 and 13 as failing cases: a restart with a lower stamp; a half-written line; a cut end; a `MemoryError`.
3. `selfcheck.py` and `verdict.py` on a made-up run with a lost tour: missing, aborted and non-identical re-runs.
4. `fill_check.py` with the new fill markers left in.
5. Whether `dmesg` keeps all kill lines between two readings during a burst of kills.

---

## Closure check (added 2026-12-23, after the revision; the text above is unchanged)

Reviewed: `g4-freeze-r3` `28ed6a96..1c6555a4`, `g4-post-pr3-plan` `d4d4fe76..d075bb2d`. MuJoCo blocked, one Python process of mine at a time, `nice -n 10`,
at least 9,600 MB available, 63 MB used. Nothing under `pilot_r3/run/` or `logs/` read.

### Verdict: NOT READY. 13 findings closed, 4 partly.

N1 and N2 are gaps in text that will be frozen, so they come before the user is asked about C1-C4. The rest are small tool fixes.

| Finding | State | Own evidence |
|---|---|---|
| 1 crash lines | **PARTLY** | All 7 `CaptureCrash` lines now in `dmesg` are matched. But the text does not say how to tell whose crash it is (N1) |
| 2 restart | **CLOSED** | After a new boot id a kill line with stamp 50.5 is recorded although 86402.1 was seen before |
| 3, 4, 5 | **CLOSED** | one "not shown" per run; runner kill, `MemoryError`, full disk, Ctrl-C and `MEMWAIT` named; both exceptions stated |
| 6 missing re-run | **PARTLY** | Real `run.py`, `selfcheck.py` and `verdict.py` on a made-up run: with the lost tour not re-run, the verdict is PASS and final, and the new check exits 1. Aborted re-run: check 1; a new attempt is allowed: check 0. Non-identical: INVALID, check 1. But the check can miss a lost tour (N3) |
| 7, 8 | **CLOSED** | beacon, ten largest processes, `MemTotal`; see question 4 |
| 9, 10, 12 | **CLOSED** | text corrected; `COMPUTE` filtered; the recorder runs until the stop file |
| 11 errors | **PARTLY** | `MemoryError`: recorded, goes on. Half last line: a new part starts. A **partial write followed by recovery** (full disk) leaves the half line in the middle, and the next start refuses (exit 2) |
| 13 gaps | **PARTLY** | A cut end is accepted, with the line count and gap in the restart line, as stated. The new flag is wrong (N4) |
| 14-17 | **CLOSED** | §5.6; order sentence; tools come with the merge; repository paths refused |

`fill_check.py`: each of the three new markers, left alone in an otherwise filled draft, gives one problem line. RW7 and RW8 in either order give `0e66c184` and
change the candidate only; hashes as listed. The author's tests: 22, 8 and 4 passed, and the `v8.py` `CaptureCrash` test passed.

### New points

| # | Severity | Point | Fix (`PROPOSAL`) |
|---|---|---|---|
| N1 | High | **Whose crash?** RW7 says kernel process ids differ from those in WSL, so the link rests on name, size and time. For a `CaptureCrash` line that is wrong: it carries the WSL id, and the recorder stores the ids of the run's processes. Python crashes of other work are common here (7 lines now, none of them PR3's), and they all have the same name and no size. Read by RW7's text, one of them could end an honest scored run as NOT PASSED | RW7: a `CaptureCrash` line counts only if its pid is one the recorder listed for the runner or a worker of this run. Any other pid is reported and does not decide. (The coordinator's rule for PR3 already works this way.) Let the recorder mark the match |
| N2 | High | **A re-run that crashes from inside has no outcome.** The rules say "classed by the same rules and, unless inside, made again". But all 30 records exist then, so `--run-stopped abandoned` changes nothing: `FACT`, the verdict stays PASS, not final, for a registered tour; for a lost tour the check exits 1 for ever while the verdict says PASS, final. It is also not said whether a "not shown" loss in a re-run counts toward the one per run | State the outcome in RW7 now, for example: G4 is then not passed. State the counting |
| N3 | Medium | `check_lost_tour_reruns.py` reads `start<k>.log` for line k of `STARTS.txt`. A start that `run.py` refuses writes a log but no line, so the numbers shift. `FACT`: with one refused start, one `MEMWAIT` stop and one crash, the really lost tour was not listed and another was named | Pair logs and lines by order, leaving out logs with exit 2, and fail if the counts differ |
| N4 | Medium | `oom_kill_rose_without_line` is set one step too early. `FACT`: it is true for a kill whose line follows at once, and false for a kill without a line just after one with a line | Set it after `dmesg` was read in the same cycle |
| N5 | Medium | The recorder lists every process with the runner's marker, whatever its value. `FACT`: during this check it listed PR3's worker and two processes of another job of this project | Compare the marker's value with `--results` (and `selfcheck_runs`) |

### Question 2: where are the crash lines?

The recorder reads `dmesg`, which holds them: right. The rules say only "the kernel messages", and neither RW7 nor the runbook names `/var/log/syslog` or warns that
`kern.log` never has these lines. If the recorder was down, the operator would look in the wrong file. `FACT`: the WSL user is not in the group that may read
`syslog`, so this needs administrator rights. Exact matching by pid: not used (N1).

### Question 3: one "not shown" per run

**Right, but it must be said plainly.** With the evidence tools running, most honest causes are named, so two unexplained stops should be rare (`INFERENCE`). Letting
the user decide on the second one would be worse: the user has seen the tour lines in the terminal. The price is real, though: two harmless stops, for example a closed
terminal and an accidental Ctrl-C, end 60 hours of work as NOT PASSED. C3 says only "rule 2"; it should say this in words. The runbook should add: never close that window.

### Question 4: the beacon

- **It can show a result early.** It pushes at every change, so the time between pushes is the length of a tour. A clean tour that stops after half an hour instead of
  2.4 h is visible, on GitHub and in the same worktree where the crash class is written. That is the leak of finding 10 again. `PROPOSAL`: push every 10 minutes whether
  or not something changed, and push only a hash of the two files plus a secret number; publish the number and the counts after the run.
- **It does not touch the run:** it only reads two files. Two weak points: a push that waits for a login window also stops the Windows heartbeat, which runs in
  the same loop; and a commit can start git's automatic clean-up of a 2 GB repository. `PROPOSAL`: `GIT_TERMINAL_PROMPT=0`, a time limit, `gc.auto=0`, and the heartbeat on its own.
- Reading a file in the middle of a write would push a hash that later looks like tampering. Unlikely; say so in the script.

### Not checked

E4A/E7A, the beacon against GitHub, the recorder over hours, the other 97 V8 tests. Deviation: I listed WSL processes and their marker variable, PR3's worker included.
At that time another job of this project was running beside PR3 (parent pid 3013884, spawned workers); I did not look into it.

---

## Last look (added 2026-12-23; the text above is unchanged)

Only the open points: `g4-freeze-r3` `1c6555a4..e01518be`, `g4-post-pr3-plan` `69d70dce..8420ec1a`. MuJoCo blocked, one Python process, no real process was crashed (all
crash lines were made-up text), nothing under `pilot_r3/run/` or `logs/` read.

### Verdict: READY. Every open point is closed.

| Point | State | Own evidence (my earlier failing cases, run again) |
|---|---|---|
| 1 and N1 whose crash | **CLOSED** | RW7: a `CaptureCrash` line counts only if its pid was listed for this run. Made-up lines: the run's worker and its re-run worker are marked as the run's; another job's worker and an unknown pid are not |
| 6 and N3 missed lost tour | **CLOSED** | Refused start, `MEMWAIT` stop, crash: both lost tours are named, with the right logs. A log missing: exit 2. With the real `selfcheck.py`: missing 1, aborted 1, done 0 |
| 11 write errors | **CLOSED** | Partial write, then recovery: the next start works and counts one broken piece. Half last line: new part. An edited line is still refused |
| 13 and N4 gaps, kill flag | **CLOSED** | A kill with its line is not flagged; a kill without one is, also just after a kill with a line. A cut end shows in the line count, as stated |
| N2 re-run crash | **CLOSED** | RW7 states it: inside means G4 is not passed, said in the report beside the tool's output; "not shown" counts toward the same one per run |
| N5 other jobs' workers | **CLOSED** | only markers that name this run's results or `selfcheck_runs` are listed |
| Question 2, where to look | **CLOSED** | RW7 and the runbook name `dmesg` and the system log, and say that `kern.log` never has these lines |
| Question 3, plain words | **CLOSED** | C3 and the runbook say that two harmless stops end the run as NOT PASSED |
| Question 4, beacon | **CLOSED** | see below |

**Nothing reopened.** Finding 2 (restart) and finding 17 (paths) pass again. RW7 and RW8 in either order give `a65d45ed` and change the candidate only. The author's tests: 25, 10 and
6 passed. One small loss: if reading `dmesg` raises a `MemoryError`, that cycle's memory sample is no longer written, only the error. The next cycle has one again.

**Is anything about results still visible early?** Not through the beacon: it pushes every 3 hours whatever happened, always the same commit text, and a line that
nobody can read without the secret. One other place remains: the recorder's own file shows when each tour's worker starts and ends, so tour lengths can be read from
it. It stays outside the repository, and the class follows fixed rules, so it cannot change a verdict. When a class is committed during the run, push only the
lines around the stop, not the whole file.
