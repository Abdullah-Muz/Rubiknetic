# G4 scored run: what an outside crash would do, and what to write down first (2026-12-23)

**Status: `PROPOSAL`.** Reading only; nothing was run or changed. No PR3 result was known. The scored run happens only after a
PR3 pass and the freeze. It has 30 tours and would take about 57 to 60 hours (the readiness note says 55 to 74 without
interruptions). PR3 lost a worker process when another job used up the memory (branch `g4-post-pr3-plan`,
`experiments/D58_pr3_rca/PR3_CRASH_EXCEPTION_BEFORE_READING.md`). The scored run would face the same risk for longer.

Lines are at `main` `49cac47`. Short names: **CAND** = `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` (the same on
`g4-freeze-r3`); **run**, **integrity**, **verdict**, **selfcheck** = the files of that name in `experiments/E9_scored_g4/`; **series S** =
`patches/01R_appendix_B_recommended_set_variant_b.patch` and **launcher** = `run_scored.sh`, both there on branch `g4-freeze-r3`
(`063e74a`). Series S adds lines to `run.py` and `verdict.py`, so their numbers will shift at the freeze.

## Short answer

- One outside crash does **not** spoil the scored run. The rules already allow up to five resumes. Unlike PR3, no exception
  would be needed.
- The rules never ask **why** a run stopped. A crash of our own simulation is treated like a power cut.
- Some rarer events can still end in NOT PASSED or INVALID (section 2).
- A second try should give the same result, because a tour is deterministic. This is checked on two tours chosen in advance, not
  on the tours that were lost.
- Seven rules should be written down before the freeze. **None needs a change to a controller file or to the runner.** Rules 1 to
  4 need text in the pre-registration. It must go in before the freeze, because the file is frozen after it. Rule 2 also relies
  on a change to `verdict.py` that series S already contains.

## 1. What the rules say today (`FACT`)

| Topic | Today | Where |
|---|---|---|
| Resumes | "At most 5 resumes (6 starts); still INCOMPLETE after that is NOT PASSED." | CAND:1119; run:202, 1074-1076 |
| What counts as an interruption | After the first control step: "MemoryError, OSError, a broken pool are interruptions (exit 3); any other exception is a failing record." | CAND:1117-1118; run:22-23, 1178-1181 |
| Memory pressure | "handled by the rules above (resume, at most 6 starts); a tour lost this way is re-run, never scored as failed." | CAND:1170-1171 |
| Tour lost in flight | It has no record and runs again from its beginning. Files are written only after a tour ends; half-written ones move to `_interrupted/` and are logged. | run:684-706, 864-889 |
| Memory check | Before each start (refusal, no start used) and before each tour: below 2.0 GB it waits, for at most 6 hours, then stops. That stop **uses up a start**. | CAND:1128-1136, 1157-1162; run:204-205, 36-38 |
| Memory during a tour | Not checked. This is how PR3's worker was lost. | run:1134-1137 |
| Resume checks | Same trial list, settings, MuJoCo, NumPy, SciPy, Python, CPU and frozen files; every earlier record must match its checksum. | run:24-28, 105, 800-820 |
| Integrity | Numbered starts in a checksum chain; every earlier record still there; no file that the procedure does not produce. | integrity:139-179, 288-342 |
| Missing tours | INCOMPLETE, or NOT PASSED after six starts. | integrity:531-535 |
| Stopping early | Series S: a run that is stopped with tours missing is NOT PASSED, **also when no tour failed**. | series S:119-122 |
| Who resumes | The launcher never restarts by itself. The user gives `--resume` "after reading the last start log". | launcher:23-26, 149 |
| Logs | Series S: every start's log is committed with the records. | series S:161-165 |

## 2. Can a crash change the verdict?

### 2.1 Can an outside crash turn a clean run into NOT PASSED or INVALID?

One ordinary crash: no. These cases can:

| Case | Result | How likely (`INFERENCE`) |
|---|---|---|
| Six starts used up, for example by repeated memory shortages. A six-hour memory wait that ends in a stop counts too | NOT PASSED | possible on a shared machine |
| The run cannot be resumed: Python, a package or an input file changed in between, for example through an update | resume refused; in the end NOT PASSED | unlikely |
| The memory shortage makes a library fail with an error that is neither MemoryError nor OSError. The tour then gets a **failing record** (run:564-575) | NOT PASSED | unlikely; Linux usually kills the process instead |
| Power loss or a full disk while a line is written to `STARTS.txt` or `LEDGER.txt`. A broken line makes the run INVALID (integrity:76-87), and no rule says how to repair it | INVALID | rare |
| A crash during the two re-runs after the scored run, in the short moment between creating a file and logging it (selfcheck:403-406, 426-430). The folder then no longer matches its log | INVALID, and final (verdict:86-90, 272-274) | very rare |
| Someone tidies up by hand, or saves notes or logs inside `results/` | INVALID (integrity:296-304) | avoidable |

### 2.2 Can a crash give a second try at a tour that was going badly?

- **During a tour, the operator normally sees nothing.** `FACT`: the runner prints a tour's line only after its record is saved
  (run:1123). The tour code prints results only in its command-line mode (`seq_tour.py:1308`, `handoff.py:790`).
- **After a tour, it is too late.** The record exists and a resume does not repeat it.
- **A second try should give the same result.** CAND:1173-1174: "the physics is single-process and deterministic per seed, which
  §7.6's bitwise re-run tests." That test covers trials 33000 and 33001 only (CAND:1262).
- **A real gap: crashes of our own code.** `FACT`: if the simulation itself crashes, or uses up the memory, the runner also calls it an
  interruption. The tour gets up to five more tries, and nothing marks it. `INFERENCE`: a deterministic fault would
  come back each time and end in NOT PASSED. A fault that comes and goes could slip through.
- **Deliberate cheating is possible, as with any run on one's own machine.** Someone could delete the last record and its log line before
  the next start. The checksum chain does not show a cut end (integrity:144). With unchanged code the tour would fail again, so
  the gain is small.

### 2.3 What would a reader see?

- `STARTS.txt`: how many starts, when, with how much free memory, and which records existed at each.
- From this, the lost tour can be worked out: tours run in list order, one at a time, so it is the first one without a record.
- The start logs, if committed: the line "INTERRUPTED after … s" and the exit code.
- **Not visible today:** why the process ended, how far the lost tour had come, and who decided to go on. The verdict report
  shows only the number of starts (verdict:489).

## 3. What to write down before the freeze (`PROPOSAL`, one recommendation each)

| # | Rule | Who decides | Needs a frozen file? |
|---|---|---|---|
| 1 | **Outside crash: always resume.** If the evidence shows an outside cause, the run is resumed, whatever the results so far. There is no choice, so no result can influence it | rule, not a person | **text** in CAND §7.3 before the freeze; no code |
| 2 | **Inside crash: stop.** A python crash line in the kernel log, a worker that used more than 1.5 GB, or the same tour lost twice without proof of an outside cause: the run is stopped with `--run-stopped abandoned`, which gives NOT PASSED under series S | rule; the user confirms | **text** in CAND §7.3; the code comes with series S |
| 3 | **Cause unclear: one resume.** The tour is marked "cause not shown". If it is lost again, rule 2 applies | rule | **text**, as rule 1 |
| 4 | **Every lost tour is run once more after the scored run** and compared bit by bit with its record, besides 33000 and 33001. This is the best answer to "you got a second try". Cost: at most about 3.5 hours each | rule | no code: `selfcheck.py rerun` accepts any trial of the run, and the verdict reads every such re-run. Put the rule beside rule 1 |
| 5 | **Evidence is collected all the time, not afterwards** (section 3.1) | assistant sets it up, user starts it | no; a separate script outside the frozen list |
| 6 | **Judge the cause before resuming, without the results.** The assistant judges from the evidence alone and commits the finding. The tour lines of the log are filtered out for this step. A second reviewer checks it later | assistant; the user starts the resume | no |
| 7 | **Always disclosed:** number of starts, each lost tour, cause with evidence, time lost, our own jobs running then, who decided, and whether results had been seen | – | no; goes into the G4 report |

Also recommended: **leave the memory limit of 2.0 GB as it is.** It follows from a decided rule. Use a stricter limit as an operator's
rule instead (section 4).

**No repair of broken log lines.** If a power cut breaks `STARTS.txt` or `LEDGER.txt`, the run is INVALID and is reported so. A rule that
allows repairs would be easier to abuse than the event is likely.

**Alternative, not recommended:** let the runner itself tell outside from inside crashes. That changes `run.py`, a frozen file,
and needs a new review.

### 3.1 Evidence without administrator rights

`FACT`, checked on this machine on 2026-12-23: a normal user can read the kernel messages with `dmesg` and the counter `oom_kill` in
`/proc/vmstat`. The file `/var/log/kern.log` needs administrator rights. `dmesg` keeps only the newest messages: after PR3's crash the
important ones were already gone. So they must be saved **while** the run goes on.

A small script in a second terminal, started before the run, writes to a folder **outside** `results/`:
1. new kernel messages as they appear (`dmesg --follow`), each with the real time beside it, because the kernel's clock ran about
   21 minutes slow;
2. every 30 seconds: time, free memory, free swap, `oom_kill`, and process id, memory and swap of the workers of this run;
3. the names and sizes of the ten largest other processes. Names only, no command lines: the file will be public;
4. on the Windows side, once a minute: time and free memory. If all of WSL stops, only this one goes on. `INFERENCE`: Windows' own
   event log then shows restarts, sleep and power loss, and a normal user can usually read it. **Not tested.**

After each finished tour, and before every resume, the checksums and line counts of `STARTS.txt` and `LEDGER.txt` are pushed to GitHub from
a **separate** worktree. That proves later that no record was removed. It shows how many tours are done, not how they went.

**Limits:** the kernel log names no project, so the link to our worker rests on process id, size and time. Process ids in the
log may differ from those seen inside WSL. The script itself can be killed. All of it is still our own evidence.

### 3.2 Text ready to paste into CAND §7.3

> **Cause of an interruption.** Each interruption is classed before the resume, from the evidence log only. *Outside*: the log shows that
> the worker, the runner or the machine was ended from outside (out-of-memory kill with the worker below 1.5 GB of its own memory, restart,
> power loss), and shows no python crash line. *Inside*: a python crash line, or a worker above 1.5 GB. *Not shown*: anything else.
> After an outside interruption the run is always resumed, within the six starts. After an inside interruption, or when the same
> tour is lost twice without an outside cause being shown, the run is stopped and stated with `--run-stopped abandoned`. Every tour lost in
> flight is re-run once after the scored run by the procedure of §7.6. The report lists each interruption with its class, its
> evidence and the tour lost.

Points to settle in review: the 1.5 GB line (about twice PR2's largest tour, 727 MB); and that the planned re-run of a lost tour makes the
run INVALID if it is not identical, as §7.6 already says for the two planned ones.

## 4. Checklist for the operator before launch

**Other jobs**
- [ ] No other heavy job in WSL for about three days. This is the most important point: it is what ended PR3's start 2.
- [ ] If that is impossible, agree in advance which job is stopped first, and who watches the memory. Do not rely on Linux to choose the
      right process.
- [ ] No jobs of our own: no agents running tests, no renders, no large git operations.

**Memory**
- [ ] At least 6 GB available, stable for 10 minutes, before the start and before every resume (as for PR3's start 3).
- [ ] Swap almost empty. Close browsers and other large Windows programs.

**Updates**
- [ ] Pause Windows updates for at least a week, and restart once **before** the launch.
- [ ] No updates inside Ubuntu, of WSL, or of the Python environment. Automatic updates in Ubuntu are switched off for the run
      (needs administrator rights once).

**Power**
- [ ] Mains power, battery full, sleep and hibernation off, also with the lid closed.
- [ ] Enough cooling; the machine runs for days.

**Disk**
- [ ] At least 20 GB free on the disk with the results (`PROPOSAL`; the runner asks for 5 GB, and only at a start; the run writes about 1 GB).

**Repository**
- [ ] Nothing is committed on the main checkout during the run, and nothing is saved inside `results/`.
- [ ] The evidence script runs, and its files grow. Test it once with a short dummy job.
- [ ] The rules of section 3 are in the frozen text and in the decision log.

**If it stops anyway**
1. Do not start anything. Do not tidy up.
2. Copy the evidence files, then class the cause (rule 6).
3. Commit the finding, then resume with `run_scored.sh --resume`, or stop.

## 5. What was not checked

- No crash was staged. The rare cases in 2.1 come from reading the code.
- The evidence script does not exist yet. The Windows part and `dmesg --follow` over several days are untested.
- Whether all of series S will be applied as it stands is open until the freeze.
