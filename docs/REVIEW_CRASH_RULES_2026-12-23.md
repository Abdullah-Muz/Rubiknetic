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
