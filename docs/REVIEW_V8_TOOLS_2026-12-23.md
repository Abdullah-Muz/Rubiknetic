# Independent review of the V8 tools (commits `e21d6b90`..`9e4db9b9`, branch `g4-post-pr3-plan`)

Written 2026-12-23 while PR3's start 3 was running. No file under the main checkout's `pilot_r3/run/` or `pilot_r3/logs/`
was listed or read. All cases use fabricated folders. MuJoCo was blocked. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## Verdict: READY WITH CHANGES

`FACT`: with an honest cause file and untouched logs, the code waives exactly the two named items. A failing tour, a
fourth start, a missing or repeated tour, a scorer disagreement, a changed manifest commit, a running start 3 and a
start 3 with a nonzero exit code never read PASS.
`FACT`: a PASS that is no longer justified can still be reached (H1), and one realistic end of start 3 has no way
forward (H2). Changes 1-6 in section 9 should be made before the walk is used.

## 1. Findings

### High

- **H1. A PASS survives a cause that is later found internal.** `tools/post_pr3.sh:334` keeps an existing check file, and
  line 218 trusts its `mechanical_outcome`. `FACT` (my walk test): after a WAIVED PASS I changed the cause file to
  `internal`. The same call still printed PASS / WAIVED, and `--from merge2 --outcome PASS` reached the merge STOP. With
  the cause file deleted, `--from commit` and `--from merge2` also went on, and the commit STOP no longer asked for the
  cause file or the V8 row. V8 item 4 says that V8 lapses in this case. Only `fill_brief.py` re-derives the decision, and
  it compares the decision, not the evidence. The check file stores no hash of the cause file.
- **H2. If start 3 dies without an exit line, no tool can go on.** This covers a killed terminal, a reboot or a WSL
  shutdown. `FACT` (my walk test): the plain call refuses ("start 3 is still running ... Wait"), `--declare-ended` refuses
  ("PILOT_DONE exists: the run ended normally", `post_pr3.sh:181`), and `--run-ended` refuses (line 196). Both messages are
  wrong for this case. List F step 1 names no next action. It is safe (no PASS), but PR3 could not even be reported as
  failed or incomplete (P-193 (e)), and it invites writing the exit line by hand.

### Medium

- **M1. V8 item 1 ("unchanged code at the launch commit") is not checked for start 3.** `v8.py:96-98` looks only at the
  start numbers. `FACT`: fabricated reports in which start 3 ran at another HEAD, or listed a changed frozen path, read
  PASS. V4 checks only the manifest commit, which start 1 wrote. `verify_g4.py` only prints a note for another HEAD. The
  runner refuses changed frozen paths, artifacts and trials at a resume (`run.py:800-817`), so this is a missing second
  check, not a known fault of this run.
- **M2. "The two recorded tours stay as they are" is not checked.** `FACT`: a report with s28164 recorded by start 3
  read PASS. The runner is again the only guard.
- **M3. The cause file proves little.** `FACT`: all of these read PASS with status "external confirmed": evidence
  "segfault in libmujoco.so; no out-of-memory kill at that time"; evidence "not checked yet"; an event text naming PR2's
  start 2 on the same day; no `written_utc`; a `written_utc` before the crash; the key `status` given twice (first
  "internal"). A program cannot judge free text, but it can ask for fixed fields (section 6).
- **M4. The cause may be judged after the result is known.** List F step 3 lets U confirm the cause later and repeat the
  walk, when 10 of 10 may already be known. Nothing requires the cause to be settled first, although it does not depend
  on any record. `PROPOSAL`: read the kernel log and commit the cause file on this branch now, before start 3 ends.
- **M5. List F step 4 fails as written.** `FACT` (run): `$W/tools/compute_cap_projection.py --pilot PR3` takes the
  worktree as its repository (line 133), finds no `PILOT_DONE` there and exits 2 with "PR3 has not ended". It needs
  `--repo /mnt/c/dev/Rubiknetic`.
- **M6. V8 is missing from some outputs, and some text contradicts it.** `FACT`: on a waived PASS, the `reading` STOP
  still says that PASS means "kill-and-resume PASS" and that a manual resume "cannot give PASS" (`post_pr3.sh:366`, `371`).
  The verify step expects "start2 exit 0, STARTS 2 lines" (line 256). The `merge2` STOP does not mention V8 or the D36
  FAIL; nor, as read, do the later STOPs, the ruled readings file or the drafted README line for a PASS ("passed 10 of
  10", runbook line 1021). V8 item 8 asks for the disclosure in every report.

### Low

- **L1.** `FACT`: an orphaned worker whose parent is a live process other than pid 1 (for example `systemd --user`) is
  not seen (`run_ended.py:316-324`). `INFERENCE`: unlikely here, since orphaned WSL relay processes were seen under pid 1.
- **L2.** `FACT`: with `start3.log` absent but three lines in `STARTS.txt`, the ended test says "ended". W2 then blocks
  PASS. Comparing the two would close it.
- **L3.** `FACT`: if `start3.log` holds "start3 exit 3" and then "start3 exit 0", or a second BrokenProcessPool line and
  exit 0, the result is PASS. The runner does not write such a log by itself.
- **L4.** The refusal for a live process prints only its pid. A viewer such as `less pilot_r3/trials.json` also counts.
  The operator is not told how to tell a runner, a leftover worker and a viewer apart, or what to do.
- **L5.** `experiments/D58_pr3_rca/` does not exist in the main checkout; step 2 must create it. A cause file saved by
  PowerShell 5.1 with a byte-order mark is refused (UNDECIDABLE), which is safe but should be stated.
- **L6.** List A step 3a names files without the `_v8` suffix; list F does not correct this.

## 2. Does the code implement V8? (question 1)

| V8 item | Code | Result |
|---|---|---|
| 1 one resume, same trials and code, two tours kept | W2 (starts exactly 1-3) | count exact; code and kept tours unchecked (M1, M2): looser |
| 2 exactly two items waived | W1, W3 | exact |
| 3 everything else stands | W5, V1, V3, V4 | exact |
| 4 cause confirmed external | W6 | status only (M3); not rechecked (H1) |
| 5 no second event | W2, W4 | exact (see below) |
| 6 nothing opened before the end | `pilot_ended` | exact, but no way out in H2 |
| 7 UNDECIDABLE until reviewed | none | the tool already gives PASS; only the label "PROPOSAL" holds it back |
| 8 disclosure in every report | brief, rows | incomplete (M6) |

- **Start 3 must exit 0: right.** `INFERENCE`: it follows from item 5 (another unplanned exit is a second event), not from
  item 2. `run.py` ends normally whatever the tours' results, so the condition does not punish a failing tour. The code
  labels it as an inference; the exception file and the V8 row should say it too.
- **Cause not confirmed reads UNDECIDABLE.** Item 4 says the exception "holds only if" the cause is confirmed, so a
  strict reader would say V2 applies (FAIL). The tool's choice is softer. It never gives PASS, but the row should name it
  as an interpretation and set a time limit.
- A `start4.log` from a start that was refused and ran nothing also ends V8. That is stricter than the text; the runbook
  states it ("start logs exactly 1-3").

## 3. Is the D36 FAIL visible, and is the disclosure right? (question 3)

`FACT`: the check file, the `reading` output and the brief show the D36 FAIL beside the waiver. The gaps are in M6.
The disclosure text matches the exception file, with these corrections (`PROPOSAL`):
- "added about 0.6 GB ... at the time": the source says about 0.6 GB when stopped at about 00:50Z, seven minutes before
  the kill, after running in the hour before. Say that.
- Add that V2, which rules out this exact case, was itself written after launch and before the crash; that the tools were
  changed after the crash; and that PR3 ran beside the other project by choice (P-218).
- Say what the claim "no record had been opened" rests on: the project's own statement and commit times. Lines of
  `start2.log` were read, and that log's `RECORD` lines can carry a tour's stop reason. The exception file says the lines
  that were read named no outcome; an outsider cannot check this.

## 4. The ended test (question 4)

| Case | Tool | Is the operator told what to do? |
|---|---|---|
| start 3 killed, no exit line | refuses, says "still running" | no (H2) |
| laptop reboots | the same | no (H2) |
| stale worker of PR3 | refuses, prints the pid | no (L4) |
| another project's worker or `run.py` | not counted by the ended test; `post_pr3.sh` refuses any `run.py` | yes, the line is printed |

## 5. List F as the operator (question 5)

Step 1: correct path and quoting; only the H2 and L4 gaps. Step 2: the folder is missing (L5); the file format is clear.
Step 3: works on a fabricated repository, with contradicting text (M6). Step 4: fails as written (M5). Step 5: the order is
right. `FACT`: no step writes under `pilot_r3/`, and `main` is committed to only after the ended test passes. The one
earlier write to the main checkout is the untracked cause file, also after step 1.

## 6. What counts as an external cause (question 6)

**Read this first.** `FACT`: the Ubuntu distribution runs in its own process-id namespace (`pid:[4026532216]`; the
kernel's first one is `4026531836`). `INFERENCE`: the kernel log prints process ids of the first namespace, so the
worker will probably **not** appear as 2679074. A missing 2679074 proves nothing. Match on the name (python), the user id,
the memory size and the time, and allow for the kernel clock, which the exception file says is about 21 minutes slow.

- **(a) The log names PR3's worker as killed for lack of memory.** This supports an external cause; it does not speak
  against one. `INFERENCE`: the kernel tends to kill the largest process, and one normal worker is larger than each of
  561 small helpers. The size decides. At about 0.6-0.7 GB, normal for a tour: "external confirmed". At several GB, the
  simulation itself was using too much: "internal".
- **(b) The log names only other processes.** The memory shortage is shown, the worker's death is not. Look for a
  crash line for python at that time. With one: "internal". Without one: "unconfirmed".
- **(c) Nothing at that time.** First check that the log covers the time and that all nine counted kills (`oom_kill` 9,
  still 9 at 03:00Z) are found. If they all lie elsewhere, the memory explanation has failed: "unconfirmed", or
  "internal" if there is a crash line. It is never "external confirmed".

The evidence already in the exception file (low memory five minutes before, nine kills since boot, an abrupt end) is
circumstantial. A crash inside the simulation library would give the same BrokenProcessPool line. `PROPOSAL`: that
evidence alone should stay "unconfirmed".

**Fairness.** `INFERENCE`: the project's agents (about 0.6 GB) and the worker (0.6-0.7 GB) together held about 7 % of
the 18.5 GB of memory and swap. They made the shortage come somewhat sooner. The growing number of helpers (422 to 561 in
about three minutes) drove it. "External to the simulation" is fair; "nothing to do with this project" is not.

The cause file does not capture this. `PROPOSAL`, required fields: the quoted log line, its time and the clock offset,
the victim's name and memory size, how it was matched to the worker, the number of kills found out of nine, the project's
own share, who read the log, and when.

## 7. The strongest objection (question 7)

"You wrote down that a manual resume can never pass. Hours later it happened to you, and you changed the rule for your
own run. You decide yourselves whether the cause was external, your own jobs were using memory too, and only your word
says that nobody had looked."

`INFERENCE`: the exception is defensible as an **unscored pilot** result if the cause is settled from the kernel log
before any record is opened and every statement of the pass carries the exception. The bar for the tours did not move:
all 10 must still pass. It is not defensible on the present circumstantial evidence, or if the cause is confirmed only
after a 10 of 10 is known. "Passed 10 of 10" without the exception would mislead.

## 8. What was run

One Python process at a time, `nice -n 10`, at least 9963 MB available before each run.
- My reading and ended cases (real `report.py` section b and `round2.py` on fabricated folders): 59 cases, 44 as I required, 15 DIFF
  (reading 49: 37 and 12; ended test 10: 7 and 3).
  Of the DIFF cases, 12 are a PASS that my requirement did not allow (M1-M3, L3; "s28165 recorded by start 2" belongs to
  M2). The other three are L1, L2 and L4.
- My walk cases (`post_pr3.sh` on the author's fabricated repository): 4 ran to the end; they record behaviour (H1, H2, M6).
- The author's seven test files with MuJoCo blocked: exit 0, no failure, 123 s, 66 MB.
- List F step 4's command, against the worktree only: exit 2 (M5).

Not checked: `/var/log/kern.log` (needs administrator rights); the real logs and records; the real `report.py` and
`verify_g4.py` on a complete three-start run; a real reboot; the brief on a waived report, beyond the author's tests.

## 9. Changes asked for (`PROPOSAL`)

1. H1: store the cause file's SHA-256 in the check file, and re-derive the V8 decision at every later step; refuse on any
   difference or if the file is missing.
2. H2: allow `--declare-ended` when `PILOT_DONE` exists but the highest start log has no exit line and no runner is alive.
   Such a run never reads PASS (V5). Correct both messages, and add the case to list F.
3. M1, M2: require start 3's HEAD to be the launch commit with a clean frozen tree, and s28163 / s28164 from starts 1 / 2.
4. M3, M4: the fields of section 6, no repeated keys, a time after the crash; commit the file before start 3 ends.
5. M5: add `--repo /mnt/c/dev/Rubiknetic` to list F step 4.
6. M6: V8 in the `reading`, `verify`, `merge2` and `freeze` texts, the ruled readings and the README line.

## Closure check (of `b73cf077`, added 2026-12-23 while start 3 was running)

Same rules and limits as above. The original text is unchanged. **Result: NOT READY. One new defect (N1) makes an honest
run read FAIL. N1-N4 should be fixed before start 3 ends**: the cause file cannot be corrected after that, and changing
the tools once results are visible would look like fitting them.

### Findings of the first review

| Finding | State | Evidence |
|---|---|---|
| H1 stale PASS | CLOSED | `FACT`: with the cause changed to "internal" or deleted, `reading`, `commit` and `merge2` now stop (exit 2). Restored, the walk goes on |
| H2 no way out | CLOSED | `FACT`: `--declare-ended` works for a dead start 3; the reading is FAIL with "back to the user" and reaches the commit STOP |
| M1 code of start 3 | CLOSED | `FACT`: another HEAD or a changed frozen path reads FAIL (W6) |
| M2 recorded tours | NOT CLOSED | the new check W7 is wrong (N1) |
| M3 cause file | PARTLY | repeated keys, wrong event, missing time and crash words are refused; the typed fields are not compared with the raw lines (N3) |
| M4 cause before result | PARTLY | written and committed before start 3 ends; tour outcomes show earlier (N5) |
| M5 cap command, M6 text | CLOSED | read; the V8 note appears in the `reading`, `commit` and `merge2` output |
| L1-L4 | CLOSED | `FACT`: my cases now give the required result, with advice for each process |
| L5, L6 | CLOSED | the cause file moved to this branch; a byte-order mark is accepted; the names are stated |

### New defects

- **N1, HIGH: every honest PR3 reads FAIL.** W7 (`v8.py`, `pattern`) wants the ledger line of s28163 to come from start
  1. `FACT`: the runner writes that line when start 2 reconciles the tour, with `start` 2 and `reconciled` true
  (`run.py:898-900`); the committed PR2 ledger shows this for s28151, whose record says start 1. With that real form
  and everything else right, my reading case and my walk case both gave FAIL, "W7: ... s28163 [2]". The author's tests
  pass because their made-up ledger says 1. `PROPOSAL`: expect start 2 and `reconciled` true for s28163, start 2 and
  false for s28164, start 3 and false for the rest; take the test ledger from PR2's form.
- **N2, HIGH: an honest kernel log can fail for a formal reason, and nobody would notice in time.** `FACT` (my cases, all
  refused):
  - *Size.* A worker with 330 MB `anon-rss`. The tool wants at least 450 MB (460800 kB). `INFERENCE`: `anon-rss` leaves
    out memory that was moved to swap. The live worker holds 552 MB now with none in swap; at 00:52Z about 1.5 GB of
    swap was in use and memory was nearly gone. A normal worker could therefore show less than 450 MB when killed.
  - *Words.* The sentence "no segfault or traps: line at that time". The word search does not see the "no".
  - *Time.* A corrected time 76 s after the crash line. The window closes 60 s after it, while the clock correction is
    itself only "about 21 minutes".
  - *Line ends.* A file saved with Windows line ends: git commits it with Unix ones, so it "differs from the
    committed one" and reads CAUSE_LATE. This one can still be repaired later.

  No command checks the file beforehand. A mistake shows only at the reading, when the deadline has passed.
- **N3, MEDIUM: the fields can be made to fit.** `FACT`, all read PASS: the raw line says 4.2 GB and the field 561 MB; the
  raw line names `node`; the raw line is from another hour; the only raw line is "nothing relevant"; the shares are 60 %
  and 86 % (over 100 together) or 49 % and 51 %. `PROPOSAL`: read name, size and time from the "Killed process" line
  itself, require the typed fields to match, and require the shares to add up to at most 100.
- **N4, MEDIUM: "other projects over 50 %" is not in the "Killed process" line.** `INFERENCE` (kernel format): that line
  gives only the victim's `total-vm`, `anon-rss`, `file-rss` and `shmem-rss`. The table of all processes, printed before
  it, has the rest (`oom_dump_tasks` is 1 here, `FACT`), but it lists names only, so most rows will say `python` and none
  names a project; parts of it may be missing from the log. The tool demands a number, and list F does not say how to get
  it. `PROPOSAL`: keep the table; add up `rss` plus `swapents` (4 kB pages) for the small python rows; state that
  the link to the other project rests on the count of 561 helpers at 00:52Z; accept "not in the log" with that reason.
- **N5, MEDIUM: the end of start 3 is a weak limit.** The runner prints one line per finished tour, with its stop reason,
  into `start3.log` and on the terminal. Most results are therefore visible hours before the end. The words "before the
  result can be known" say too much. `PROPOSAL`: commit and push the cause file now, and state who has looked at the
  terminal or the log.
- **N6, LOW: times.** The Windows and WSL clocks agreed to 3 s (`FACT`), and the file time and the commit time both come
  from Windows, so the comparison works. While the log is being written its time moves, but the reading runs only after
  the exit line, so the final time is used. Two weak points: anything that later touches `start3.log` changes its time and
  stops the walk (`FACT`, my walk case); and a commit date set back by hand is accepted (`FACT`). `PROPOSAL`: store the
  end time at the first reading and compare with that; use the push to GitHub as the outside proof of the commit time.
- **N7, LOW: step 1b.** `INFERENCE` (read, not run): `D58_RUN_ENDED=$R/pr3_run_ended.json` is a relative path, but
  `run_offline.sh:107` changes the folder before its analysis scripts check the file again. Use the full path.

### Is the cause file possible from list F step 2 alone?

`FACT`: yes in form. I wrote a sample from a made-up log (task table, `oom-kill:` line and "Killed process" line) using
only step 2. With the author's ledger form the walk read PASS / WAIVED; with the runner's real form it read FAIL (N1).
Not in the text: the command to search the log, how to get the shares (N4), whether the times printed in `kern.log` need
the 21-minute correction at all, and a way to test the file (N2). `PROPOSAL` for the first (administrator rights):
`sudo grep -nE 'oom-kill|Killed process|segfault|traps:|general protection' /var/log/kern.log`, then the table above
the matching kill. To find the clock correction, compare a line whose real time is known.

### List F and step 1b, line by line

Step 1, 1b (except N7), 3, 4 and 5: correct as read, and 1b works in my walk case. Step 2: the gaps above. No step writes
under `pilot_r3/`, and `main` changes only at step 5.

### What was run

- My 59 cases, moved to the new interface (40-digit commits, a small git repository, the author's ledger form so that N1
  does not hide the rest): 57 as required, 2 not. Both concern the free-text `evidence`, which no longer decides.
- 13 new cases: 1 as required, 12 not (N1; four in N2; six in N3; the commit date in N6).
- My walk cases, rewritten as 4 tests: all ran to the end; results above.
- The author's seven test files with MuJoCo blocked: exit 0, no failure, 257 s, 70 MB. They pass because of the ledger form (N1).

Not checked: the real kernel log and its time format, the real PR3 logs and ledger, a real reboot.

### Changes needed, in order

1. N1, with the real ledger form in the tests.
2. A command that checks a cause file on its own, before the deadline.
3. N2: no lower size limit on `anon-rss` alone (count swap, or keep only the upper limit); search crash words in the raw
   lines only; a wider time window; ignore line ends.
4. N3 and N4.
5. Then the cause file, committed and pushed before start 3 ends.

## Closure check 2 (of `5036759f`, added 2026-12-23 while start 3 was running)

Same rules and limits. **Result: NOT READY.** The reading itself is now right for an honest run. The open problems B1-B4
all lie in how the cause is read from the kernel log. Of the announced follow-up, only the written rule (`39721c3b`, the
exception file) was on the branch when I finished; it is reviewed below. The tool change (total-vm rule, whole
`kern.log`) was still an unfinished edit in the shared worktree, so I tested a separate copy of `5036759f` and did not
review that change.

### N1-N7

| Finding | State | Evidence |
|---|---|---|
| N1 ledger form | CLOSED | `FACT`: with the ledger as `run.py` writes it (`_append_line` in `write_trial_files` and `apply_resume`), honest runs read PASS; no cause file: UNDECIDABLE; a failing tour: FAIL, all through the whole walk |
| N2 honest log refused | PARTLY | size, "no segfault", 76 s and line ends are accepted; a command to check the file exists; B1, B2 and B4 remain |
| N3 fields made to fit | CLOSED | name, size and time come from the raw lines; typed values are refused |
| N4 other projects' share | CLOSED | taken from the process table, or from cited measurements |
| N5 weak limit | CLOSED | "as early as possible", with the number of finished tours recorded |
| N6 times | CLOSED | see "Commit date" below |
| N7 full path | CLOSED | read |

The fixtures match the runner's code for a third start: the `STARTS.txt` line, `present` list, empty `orphans` and
`reconciled`, ledger lines and log lines. As read, both scorers accept three starts. They were not run on a complete
three-start folder.

### What still makes a real reading wrong or blocks the operator

- **B1: the runbook's own command hides lines from the tool.** Step 2a uses `grep -n`, which puts a line number in front of
  each line. The tool then finds no time in it. `FACT`: an honest `kern.log` extract reads "unconfirmed". Worse, a python
  segfault line at the time of the crash, collected as step 2a says, is ignored: the result was "external confirmed"
  where "internal" is right. Fix: drop `-n`, and refuse a kill or crash line whose time cannot be read.
- **B2: another project's process can make the cause "internal".** `FACT`: if the worker and another project's 5 GB python
  are both killed in the window, the tool reads "internal", so FAIL. The same happens if another project's python
  crashes. Nine kills were counted, so this is likely enough. The worker held 662 MB eight minutes earlier. Fix: if a
  kill that fits the worker is in the window, a larger python or another python's crash line is reported, not decisive.
- **B3: a kill that is not the worker counts as the worker.** `FACT`: a 24 MB helper alone reads "external confirmed" (the
  hole the main session found). The planned rule closes that, but not the case below.
- **B4: the clock correction is explained for the wrong log.** The exception file says that the live log (`dmesg`) starts
  after the crash, so `kern.log` is the only source; the runbook calls `dmesg` the normal one. Step 2b measures the
  correction for `dmesg`. `FACT`: typed for a `kern.log` with a printed zone, that number moves the kill by 5 h 21 min and
  reads "unconfirmed". The check command shows this at once, so it can be corrected in time. Fix: state 0 for lines
  with a zone, and -18000 for local time without one.

### Which clock does the tool use?

`FACT`: only the time at the start of the line, minus the typed correction. It ignores the kernel's seconds in brackets.
For `kern.log` with the right prefix and correction 0 this works. The 5-minute window can still go wrong in two ways:
- `INFERENCE`: the prefix is the time at which the log service received the line. WSL did not answer from about 00:57Z to
  01:24Z, so that service may have been stalled and the prefix late. A prefix 10 minutes late reads "unconfirmed"
  (`FACT`). In that case the bracketed seconds of neighbouring lines have to decide, stated openly.
- A `dmesg` correction measured hours later may no longer fit. A shift of 6 minutes reads "unconfirmed" (`FACT`).

### Could another project's python match the planned rule by accident?

**Yes.** `FACT`, measured at about 04:29Z: a `polypanda_v43train` python, from the very project blamed for the crash, had
total-vm 1,170,032 kB, `oom_score_adj` 0 and 297 MB of anonymous memory. PR3's worker had 1,144,076 kB and 0. An AstraMesh
python was in the range too (1,417,656 kB). Four `polypanda_v44code` workers were just above it (1,593,912 kB). Whether
such processes ran at 00:57Z is not known.

`PROPOSAL`: keep the rule, and add
1. with the process table, `rss` plus `swapents` of about 500-900 MB, since the worker held 662 MB at 00:49Z; this separates
   it from the look-alike above;
2. a list of every kill that fits, not only the nearest; if several fit, say so;
3. this wording in the output, the row and the brief: "The kernel log shows that a python process of the worker's size
   was killed for lack of memory at the time of the crash. That it was PR3's worker is an inference from name, size and
   time. The process number cannot be matched, and other projects on this machine run python processes of the same
   size."

Without the table the doubt is larger, and the text should say that too.

### The written rule of `39721c3b`

It closes B3 for small helpers, and as written a 5 GB python of another project no longer reads "internal" (B2, first
half). Three points:
- `FACT` (arithmetic): its "internal" case for size cannot occur. "Such a line" has total-vm of at most 1,500,000 kB
  (1465 MB), and a process's memory plus swap cannot exceed its total-vm, so it can never be above 1.5 GB. A worker that
  had really grown to several GB would read "unconfirmed" (UNDECIDABLE), not "internal" (FAIL). It never gives PASS,
  but the text promises something else. Say which is meant.
- "a python crash line" still counts any project's python (B2, second half).
- The look-alike processes named above still match it.

The file says that the user's copy of the log had not been opened when the rule was written. I did not look at it. Any
further change of the rule, including my proposals, must be committed **before** anyone opens that copy; after that it
would be fitting the rule to the evidence.

### W6 for start 2

Safe. V8 item 1 is about start 3. The runner refuses a resume if a frozen path, an artifact or the trial list differs, and
W6 still requires a clean frozen tree for every start. `FACT`: start 2 at another HEAD reads PASS, as intended; D36 lists
each start's HEAD.

### Commit date

`FACT`: a commit date set back by hand, but after `written_utc`, still reads PASS. No local check can prevent that. Saying
so and recording GitHub's push time is enough, if the push time gets its own blank: the row now has one blank for
"committed and pushed". Record it on the day itself.

### What was run

On the copy of `5036759f`: my 59 cases, 59 as required. My 13 cases, 12 as required (the other is the commit date). 16
new cases with kernel lines, 7 as required and 9 not (B1 two, B2 two, B3 two, B4 one, the window two). 4 walk tests, all
as required. MuJoCo blocked, at least 9552 MB available. An earlier run was discarded because the shared worktree
changed under it. The author's tests were not re-run.

## Closure check 3 (of `13d14dc0` and the cause file `356b4a7b`, added 2026-12-23 while start 3 was running)

Same rules and limits. **Result: READY.** Only one sentence in the evidence needs a correction, and it does not change the
reading.

### B1-B4 and the whole walk

- **B1 CLOSED.** `FACT`: lines with a line number in front are read; a kill or crash line without a readable time is refused.
- **B2 CLOSED for a wrong PASS or FAIL.** `FACT`: a larger python, or a crash of another python, reads "unconfirmed", no longer
  "internal". The real log has neither.
- **B3 CLOSED** for helpers. A look-alike of the worker's size still matches, and the output says so.
- **B4 CLOSED.** The zone printed in `kern.log` is used; no correction is typed.

`FACT`, a fabricated three-start run with the **real** cause file through `post_pr3.sh`: honest run PASS, and on to the
freeze STOP; one failing tour FAIL, and on to the scope STOP; scorers disagree UNDECIDABLE, then only the commit STOP;
start 3 ended before the cause was committed UNDECIDABLE. From WSL, the tool reads the real commit time
(04:42:06Z) and finds the file unchanged.

### Is the cause file sound?

`FACT`, compared with the log copy:
- All 727 lines stand in the copy word for word (host name masked).
- All six kills in the window are in the file. No crash line stands in the window, for python or anything else.
- All 717 python rows of the 00:57:11Z table are there. The 81 rows left out hold 175 MB, about 1 %.
- The tool's own full extract of the copy (5226 lines) gives the same result, the same victim and 96.6 % held by others.

**One wrong sentence:** the field `command` says that every "Killed process" line of 16h and 17h (-08:00) was kept. Three
later ones (01:03:03Z, 01:08:23Z, 01:11:05Z) are missing. They lie outside the window and change nothing. Correct it in the
exception file and the row, not in the cause file, whose commit time should stay as it is.

### Is "external confirmed" fair?

Yes. The arguments against it, and what the log says:
1. *It may have been another project's python.* The log holds better evidence than the file claims. `FACT`: two processes
   (kernel numbers 15885 and 16400) have the sizes of a run's main process (297,704 kB; 309,284 kB for start 3 now) and of
   its helper (17,052 kB, exactly start 3's value). Both are in every table up to the kill at 00:57:11Z and gone from the
   next one at 00:58:40Z, as is the victim. The other two pythons in the size range are still there. `INFERENCE`: this is start 2
   ending because its worker was killed. The victim also held 624 MB, against 622 MB measured for the worker at
   00:49Z; the next largest python held 407 MB.
2. *The kill may have followed the crash.* No: it came 8 s before start 2's end.
3. *PR3 may have caused the shortage.* `FACT`: the victim held 3.4 % of the memory listed; 709 small helpers held 88 %; free swap was
   0. The worker was no larger than eight minutes earlier.
4. *The rule was written by the project itself.* True, but it was pushed before the log was opened. That stays a statement
   by the project, as does "no record opened".

What remains: the kernel names no project, so the link to PR3 and to the other project is an inference, though a strong one.

### Anything else for tomorrow

Nothing that blocks. Leave `start3.log` untouched after its exit line: a changed file time stops the walk.

### What was run

My 4 walk tests with the real file, all as required. My 59 cases: 57 as required; my 13: 11; my 16 kernel cases: 8. Of the 12
others, 10 read UNDECIDABLE or "unconfirmed" where I had asked for something else, none of them a wrong PASS. The other two
(a commit date set back, a look-alike) are known limits, already disclosed, and neither applies to the real file.
MuJoCo blocked, at least 9657 MB available. The author's tests were not re-run.
