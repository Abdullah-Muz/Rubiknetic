# PR3: exception for the unplanned stop of 2026-12-23 (ruling V8; written before any PR3 record was opened)

Status: approved by the user on 2026-12-22 (local time), after the options were put to them as (1) resume under a recorded
exception and still allow a pass, (2) resume without an exception, (3) stop and record INCOMPLETE. Option 1 was
recommended; the user answered: "It's fine, we will continue from where we left off". To be copied into
`docs/DECISION_LOG.md` as its own row when PR3 has ended (`main` stays unchanged while PR3 runs).

## What happened

- `FACT`: start 2 ended at 2026-12-23T00:57:19Z during tour 3. `start2.log`: "INTERRUPTED after 17170 s:
  BrokenProcessPool: A process in the process pool was terminated abruptly", then "start2 exit 3".
  `run_pilot.sh` then wrote `PILOT_DONE`, as it does for every exit code.
- `FACT`: the ledger has 2 lines (s28163, s28164). At 00:52:10Z WSL had 343 MB available and 2578 MB of swap free, both
  falling fast, with 561 self-spawning `python -c` helper processes of another project of the user
  (`polypanda_v43train`; 422 at 00:49Z).
- `INFERENCE`: the kernel's out-of-memory killer ended the worker. Not yet confirmed: WSL was not answering when this
  was written. The kernel log is to be checked and the result added below the line at the end of this file.
- `FACT`: this project's own agents were also running jobs in WSL in the hour before (about 0.6 GB resident when
  stopped at about 00:50Z).

## What has and has not been seen

Nobody has opened a PR3 record, trace, or the ledger's content, or read a tour's outcome. What was looked at: the ledger's
line count, file names under `run/results/`, `PILOT_DONE`, and those lines of `start2.log` that match a search for
exit, kill and interruption words. Those lines name no tour outcome.

## Ruling V8 (amends V2 for this one event only)

1. One manual resume (start 3) is allowed. It runs the unchanged trial list with the unchanged code at the launch
   commit. The two recorded tours stay as they are. Tour 3 (s28165) runs again from its beginning, and s28166-s28172 follow.
2. Exactly two items of the kill-and-resume check are waived, because this stop alone causes them: "one scripted resume
   only (no start k >= 3)" for k = 3, and "start 2 ended with exit 0" for the exit code 3 recorded above. Every other
   item must pass as written.
3. Everything else stands: 10 of 10 tours must pass with zero tolerance, run state COMPLETE, both scorers agreeing (V1),
   exactly s28163-s28172 (V3), launch commit (V4), V5-V7, R1-R7, A1-A5, and no fourth round.
4. The exception holds only if the cause is confirmed to lie outside the simulation (the kernel log shows an
   out-of-memory kill, or other evidence of an external cause). If the evidence points to the simulation or the runner itself, V8 lapses
   and V2 applies.
5. It covers no second event. Another unplanned process exit goes back to the user, and without a new decision V2 applies.
6. No record is opened until the resume has ended, whatever its exit code.
7. The tools still apply V2. Until a reviewed change implements item 2, a PASS on everything except the two waived items is
   reported as "UNDECIDABLE, V8 pending", never as PASS.
8. Every report of PR3 discloses the crash, this exception, that it loosens a rule after launch, and that it was decided
   before any result was seen.

## Conditions for start 3

WSL answers; the runaway processes are gone; at least 6 GB available, stable for 10 minutes; no other Rubiknetic
process running; the frozen paths unchanged since `49cac47f`.

---
Additions after this commit (cause, start 3 time):
- 2026-12-23 01:30Z (before start 3 and before any record was opened). `FACT`: WSL answered again at 01:24Z with 13.5 GB
  available and 0 runaway processes; `oom_kill` in `/proc/vmstat` is 9 since boot. The kernel's live log starts after the
  event (its clock runs about 21 minutes slow, estimated from process ids and start times), so the kill of the PR3 worker
  (pid 2679074) is not visible there. `/var/log/kern.log` covers the time but needs administrator rights; the user is asked
  to read it. Until then the cause rests on item 4's "other evidence": memory nearly exhausted by another project five minutes
  before, nine out-of-memory kills, and an abrupt end of the worker without a Python error. Start 3 is launched on that basis;
  V8 lapses if the log says otherwise.
- Start 3 uses the command of the runbook, section 3.0, after 10 minutes with at least 6 GB available. `PILOT_DONE` already
  exists from start 2, so it does NOT show that PR3 has ended while start 3 runs; `start3 exit N` in `start3.log` does.
- 2026-12-23 01:54Z. `FACT`: start 3 began at about 01:52Z at `49cac47f` ("8 of 10 trials to run; orphans moved 0; ledger lines
  reconciled 0; workers stopped 0"), with 10.5 GB available. A first attempt (window opened 01:26Z) started nothing: the
  assistant's own wrapper check matched a test file name of another project; `run.py` was not called and no start was used.
  No PR3 record has been opened.
- 2026-12-23 04:3xZ, written BEFORE anyone opened the copy of `/var/log/kern.log` that the user made at 04:29Z (its size,
  1,805,727 bytes, is all that was looked at). Rule for item 4, times within 5 minutes either side of 00:57:19Z:
  **external confirmed**: a "Killed process" line with name python, total-vm between 900,000 and 1,500,000 kB,
  oom_score_adj 0 if printed, anon-rss (plus known swap) not above 1.5 GB, other processes holding most of the memory, and
  no python crash line. **internal**: such a line with more than 1.5 GB, or a python crash line. **unconfirmed**: anything
  else, including kills of helper processes only. Basis, `FACT`: start 3's tour worker had VmSize 1,127,680 kB, VmPeak
  1,173,212 kB, RssAnon 603,308 kB and oom_score_adj 0 at 04:25:54Z; a runaway helper killed later had total-vm 128,788 kB and
  oom_score_adj 1000. PR3 ledger lines at this time: 2.
- 2026-12-23 04:3xZ, after opening the log copy (rule committed first, `39721c3b`, 04:29:58Z; log opened 04:30:10Z). PR3 is on
  tour 3, 2 ledger lines, no record opened. **Reading of item 4: external confirmed.** Evidence:
  1. `FACT`, kern.log, raw: `2026-12-22T16:57:11.642138-08:00 ... kernel: Out of memory: Killed process 4980 (python)
     total-vm:1153344kB, anon-rss:237008kB, file-rss:1104kB, shmem-rss:0kB, UID:1000 pgtables:1608kB oom_score_adj:0`, that is
     00:57:11Z, 8 s before "start 2 exit 3" (00:57:19Z). The event reports "Free swap = 0kB".
  2. `FACT`, the kernel's process table of that event: the victim held 231 MB in memory and 392 MB in swap, 623 MB of its own; 709
     python processes of helper size (total-vm below 160 MB) held 12,945 MB and 3,430 MB in swap, 88 % of the 18,580 MB listed;
     the victim about 3 %.
  3. `FACT`: no python crash line in the log during the window.
  4. Identity, `INFERENCE`: the kernel does not name the project. The main session measured PR3's worker at 00:49:04Z: 622 MB of
     its own memory. In the table the victim has 623 MB; the next largest python process has 407 MB. Name, size and time fit
     only this process. Other projects on this machine do run python processes with a similar total-vm.
  5. Two more large python processes were killed inside the window, at 00:58:40Z (total-vm 1,644,980 kB) and 01:00:15Z
     (1,165,072 kB), after PR3's start 2 had already ended.
  6. The helpers belong to `polypanda_v43train` by command line (561 counted at 00:52:10Z). This project's agents added load
     until about 00:50Z (about 0.6 GB).
- 2026-12-23 04:5xZ, correction to `PR3_V8_CAUSE.json` (`356b4a7b`; the file itself stays unchanged so that its commit time
  stands): its `command` text says that every "Killed process" line of 16h and 17h (-08:00) was kept. Three later ones, at
  01:03:03Z, 01:08:23Z and 01:11:05Z, are not in the file. They lie outside the window and change nothing. Found by the independent
  reviewer (closure check 3, `4a103e54`, READY), who compared all 727 lines with the log copy. The same check adds an
  `INFERENCE` on identity: two processes matching PR3's main process and its helper in size are in every table up to the
  kill at 00:57:11Z and gone from the next one.
- 2026-12-23 05:2xZ, second form of crash message (found by the independent reviewer of the scored-run crash rules,
  `f5c458b5`): on this system a program's own crash can also be logged as "WSL (... CaptureCrash) ... signal: 11", which the rule's
  search words do not cover. `FACT`: the log copy holds no "CaptureCrash" line at all; in the window, the only line that
  names a fatal signal is `systemd-journald` (signal 6) at 00:57:11Z, not python. The reading "external confirmed" is unchanged.
- 2026-12-23 05:4xZ, CORRECTION of the entry before this one (`d4d4fe76`). Its search was not a valid check. `FACT`: WSL writes
  its "CaptureCrash" lines with the facility "user", and rsyslog here sends only "kern" messages to `kern.log`; the log copy
  holds no line tagged "WSL (" at all, while the live kernel buffer shows such lines for a time that the copy covers. The
  absence of a CaptureCrash line in `kern.log` therefore shows nothing. `/var/log/syslog` holds both kinds; it needs
  administrator rights, and the user is asked for a copy.
  **How it will be read, fixed before anyone opens it:** a CaptureCrash line carries the distribution's own process id, and
  PR3's worker was 2679074 (main session, 00:47:34Z to 00:50:3xZ). A CaptureCrash line for pid 2679074, or for the runner
  2496291, means a crash of our own: the cause is internal, V8 lapses and V2 applies. If the copy covers 00:52:19Z to 01:02:19Z
  with "WSL (" lines and names neither pid, the reading "external confirmed" stands. Crash lines of other pids are reported and
  do not decide. If the copy does not cover the window, this point stays open and is disclosed.
  Until then "external confirmed" rests on the kill line, the 623 MB match, the time, and the process table.
- 2026-12-23 05:5xZ, a further source, lost through this project's own tests. `FACT`: WSL also writes a dump file for each program
  that crashes to a folder of the Windows user, with the distribution's process id, the program and the signal in its name. Looked at
  05:47Z: ten files, written between 04:38Z and 05:45Z, all python3.12, none from the time of PR3's crash and none for pid 2679074 or
  2496291. `INFERENCE`: the folder keeps only the newest ten, and these come from this project's own tests of the G6 crash code,
  which crash small python processes on purpose. A dump from 00:57Z, if there was one, would have been overwritten by them. The
  list therefore shows nothing about PR3, and `/var/log/syslog` is the remaining source for this point. The rule fixed at `0c645d44`
  is unchanged.
- 2026-12-23 16:5xZ, pause. `FACT` (Windows event log): the laptop lost mains power at 06:28:29Z and entered standby in the same
  second; it was awake again from 16:48:44Z, with short wake-ups at 07:41Z and 14:05Z. PR3's start 3 was not restarted: the same
  worker process (3015191, tour 4) computes again, the kernel's kill counter is unchanged (9), `start3.log` has no exit line, and the
  ledger has 3 lines. Under V2 a pause without a process exit is not a start and does not count. Tour 4's wall time (`wall_s`) will
  include up to about 10.3 h of standby, so it must not be used for time estimates or the compute-cap projection without
  correction. No PR3 record has been opened.
- 2026-12-23 17:2xZ, open point closed as OPEN. The user decided not to copy `/var/log/syslog` (it needs administrator rights). As
  fixed at `0c645d44`, the point therefore stays open and is disclosed in every report of PR3: **whether WSL logged a crash of
  PR3's own worker (pid 2679074) at 00:57Z was not checked, although a log that could show it existed.** The reading "external
  confirmed" is unchanged; it rests on the kernel's kill line 8 s before the stop, the match of 623 MB with 622 MB measured
  before, and the kernel's process table. PR3 is on tour 4 with 3 ledger lines; no record has been opened.
