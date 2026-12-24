# PR3 (third pilot of G4): result, disclosure and texts

**Accepted by the user on 2026-12-24 as a passed practice round under exception V8 (P-223; exception P-222; disclosures P-224 to P-227). This approves neither merge 2 nor the freeze nor the scored run.** Numbers come from
`experiments/D36_pilot_report/results/pr3_pilot_final_v8.{md,json}` and `pr3_pilot_final_v8_pr3_check.json` (`main`, `4b5c2d7d`).
UNSCORED: PR3 is a pilot, never a G4 verdict.

## 1. The result as the tools read it

**Mechanical reading: PASS, only under exception V8.** The D36 report's own kill-and-resume check says FAIL and stays that way.

| Item | Value |
|---|---|
| Tours passed | 10 of 10 (seeds 28163 to 28172, one-layer receives "c1" only) |
| Run state | COMPLETE: 10 records, all in the ledger; launch commit `49cac47f` |
| Independent re-judge (`verify_g4.py`) | AGREE, 10 of 10 tours; its git check was skipped before the commit and repeated after it: 45 files tracked and unchanged (P-223) |
| Turns, handoffs, carries | 60 of 60 turns match the oracle; 164 of 164 handoffs; 51 carries |
| Largest core rotation in a turn | 1.75° (limit 2.0°). Not the narrowest so far: D10 had 1.82° in a one-layer tour that passed, and PR2's two-layer tours were over the limit three times |
| Largest change of the cube in a handoff | 0.183 mm and 0.687° (limits 1 mm and 2°) |
| Carry slip above the review limit | 0 of 51 |
| Safe stops, void tours, exceptions in a tour | 0 |
| Kill-and-resume check, D36 report | **FAIL** in 2 of 10 items; both waived by V8, the other 8 pass |
| Largest memory | 751 MB; the memory threshold stays 2.0 GB by the recorded rule |
| Wall time | 23.41 h in all, measured beside another project (P-218) |
| Statements written before the run (`4c450fbf`, `g4-post-pr3-plan`) | no failure event; P1, P2, P5, P6 held; P3 not tested; **P4 and P7 falsified:** half turns on the sides ±y twist the core 0.285° more than quarter turns, not 0.3° or more; the line for half turns on +x has slope -0.77, not below -1.0. This weakens the reading that the half turn itself is the cause, and withdraws the line |

**What it shows, and what not.** With 0 failures in 10 tours, a true failure rate of up to 25.9 % per tour cannot be excluded (one-sided 95 %; the report's two-sided interval is 0 to 30.8 %). The choice of c1 was made after
all PR2 results were known, and PR3 is not pooled with PR2. PR3 says nothing about two-layer receives and does not explain PR2's failures.

**Wall times** (`FACT` for the numbers, `INFERENCE` for the reason): start 3 counted 69,628 s, but 107,977 s passed between its start and its end. The standby of the laptop on 2026-12-23 (06:28Z to 16:48Z, 37,215 s) explains most of it. So the recorded
times leave the standby out, against the expectation noted in the exception file. Start 2 counted 17,170 s in 19,072 s. Real time can therefore be longer than the recorded hours; the forecast for the time limit (A3) should say so.

## 1a. For question A3: how long the scored run would take

Projection from PR3's own wall times (`INFERENCE`; read-only run of `tools/compute_cap_projection.py --pilot PR3` on `g4-post-pr3-plan`, 2026-12-24; a machine-time figure, never a result):

| | Machine-hours |
|---|---|
| Mean of the ten PR3 tours | 2.34 (1.72 to 3.56) |
| Scored run (30 tours) | 54.8 to 57.0 |
| With D10's 8.95 hours, which the limit counts too | 63.7 to 66.0 |
| Limit today | 120 |

- **The limit would stay at 120 hours by the rule drafted for it** (row 4b, not decided yet): the total with D10 is below 100 hours. What A3 asks is what happens if the limit is reached.
- **Recorded hours leave standby out** (see "Wall times" above). If the laptop sleeps, the run takes longer in real time than these hours show, and the limit is reached later than the clock suggests. This was seen once, not tested.
- PR3 ran beside another project, so its hours already contain that load; a heavier load would make them longer. The time lost with the crashed attempt at the third tour is in no record and not counted.

## 2. README text for a PASS under V8 (done on `main`, `876bc59e`, in other words)

**Only after the user has accepted the reading and the row is in the decision log.** Runbook section 5, row "PR3 PASS under ruling V8", word for word. In line 9 of `README.md` it replaces
"G4 multi-move work in unscored development: second pilot failed (7 of 10 tours passed); third and final pre-freeze pilot (c1 receives only) being prepared":

> G4: third pre-freeze pilot passed 10 of 10 (unscored, c1 receives only, narrowed after PR2) under an exception decided after launch: the run was stopped once by an out-of-memory kill caused by another job and resumed, and two
> kill-and-resume checks were waived (ruling V8); freeze in preparation; no G4 result scored or claimed

*Two remarks.* "Caused by another job" is the project's reading of the kernel log, not a proven fact (section 3, point 4). `PROPOSAL`: "by an out-of-memory kill, by our reading caused by another job". And the old line also says that the second pilot failed;
that must stay visible in the Phase 4 section.

## 3. Disclosure that belongs to every report of PR3

1. **The crash.** On 2026-12-23 at 00:57:19Z, during the third tour, a worker process was ended from outside (`BrokenProcessPool`, exit code 3). Two tours were finished. The third one was lost and was run again from its beginning; the lost
   attempt left no record and counts nowhere.
2. **The exception (V8).** One resume by hand was allowed. Two items of the kill-and-resume check were waived: "one scripted resume only (no start k >= 3)" and "start 2 ended with exit 0". Everything else had to pass as written.
3. **It loosens a rule after launch.** Rule V2 said that a run resumed by hand cannot pass. V2 was written after the launch and before the crash; V8 changed it after the crash, for this one event. **Under V2 this run would not have passed.**
4. **The cause: "external confirmed" is a reading, with an inference in it.** The kernel log shows that a python process was killed for lack of memory at 00:57:11Z, 8 seconds before the stop. It held 623.7 MB; our worker had been measured at 622 MB before.
   Other processes held 96.6 % of the memory listed. The kernel does not name the project: that the process was ours follows from size, name and time.
5. **Decided before any result was seen.** The user chose V8 before a record was opened. This rests on the project's own statement and on commit times; lines of the start log were read to find the cause of the crash.
6. **The strongest objection:** "You wrote down that a manual resume can never pass. Hours later it happened to you, and you changed the rule for your own run. You decide yourselves whether the cause was external, your own jobs were using memory too,
   and only your word says that nobody had looked."
7. **Our own load.** PR3 ran beside another project of the user by choice (P-218). This project's own assistant agents also ran in the hour before and held about 0.6 GB when they were stopped at about 00:50Z. The cause lies outside the simulation, but it is not
   unrelated to this project.
8. **Not checked: the system log.** `/var/log/syslog` could have shown whether the system recorded a crash of our own worker. It needs administrator rights, and the user decided not to copy it. The kernel log cannot show this. **The point stays open.**
9. **Lost through our own tests.** Windows keeps a small dump file for each crashed program. When we looked, the folder held only the ten newest files, all from this project's own tests of the G6 crash code. A dump from the time of the crash, if there was
   one, would have been overwritten by them.
10. **Another own breach beside PR3.** On 2026-12-22, at about 19:05 to 19:14Z, an assistant session started the project's test suite beside PR3, against P-218 (2). By start time and duration, tour s28163 was running. It can have lengthened that tour's wall time, not
    changed its result (`INFERENCE`).
11. **The marker file** `pilot_r3/logs/PILOT_DONE` was written when the crashed start 2 ended, not at the end of the run.

Sources: `experiments/D58_pr3_rca/PR3_CRASH_EXCEPTION_BEFORE_READING.md` and `PR3_V8_CAUSE.json` (`g4-post-pr3-plan`), `docs/ROWS_AFTER_PR3_DRAFT.md` sections 2 and 6.

## 4. Files for the commit STOP (runbook S4): done in `4b5c2d7d` and `a91ccb17`; kept as prepared

**Still missing before it:** the user's answer A1; then the step `derive`, which makes the memory file and the filled candidate. `post_pr3.sh` prints the final list.

**Commit 1 on `main`, records and report** (47 files; 39 of the run, 8 of the report):

```bash
cd /c/dev/Rubiknetic
git add experiments/E9_scored_g4/pilot_r3/run/results                    # 34 files, 252.7 MB
git add -f experiments/E9_scored_g4/pilot_r3/logs/HEAD_at_launch.txt experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE \
  experiments/E9_scored_g4/pilot_r3/logs/start1.log experiments/E9_scored_g4/pilot_r3/logs/start2.log experiments/E9_scored_g4/pilot_r3/logs/start3.log
D=experiments/D36_pilot_report/results/pr3_pilot_final_v8
git add $D.json $D.md ${D}_d31_ledger.json ${D}_criteria_dump.json ${D}_rejudge.txt ${D}_rejudge.json ${D}_pr3_check.json \
  ${D}_mem_threshold.json                                                # the last one does not exist yet (step derive)
git diff --cached --stat                                                 # 47 files, nothing else
```

- `_d31_ledger.json` is not in the list that the STOP prints. It was committed for PR2, and the report names it: add it.
- **Commit 2:** `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr3_pilot_final_v8_filled.{md,json}` (step `derive`).
- **Decision log,** with the commit of the row, in this order: the rulings, the exception V8, the PR3 result, the disclosures (V8, the stray test run, the seed search). Texts: `docs/ROWS_AFTER_PR3_DRAFT.md`.
- **On `g4-post-pr3-plan`, before merge 2:** `experiments/D58_pr3_rca/results/pr3_pilot_final_v8_readings.json`, `…_readings_ruled.json`, `docs/G4_SCOPE_BRIEF_PR3.md`.
- **After commit 1:** run `verify_g4.py` once more **without** `--skip-git-check`, so that the re-judge also checks the committed files.

## 5. Size and privacy of the records (`FACT`, checked 2026-12-24)

| | D10 | PR2 | PR3 |
|---|---|---|---|
| Files under `run/` and `logs/` | 25 | 38 | 39 |
| Size | 103.5 MB | 236.6 MB | 252.7 MB |
| Largest file | 17.3 MB | 20.5 MB | 20.2 MB |
| Commit | `e522e443` | `c1a05847` | – |

- **The same kinds of files as before.** One more start log, nothing new in kind. No file is near GitHub's limit of 100 MB. The repository grows by about a quarter of a gigabyte for good.
- **No private name, e-mail address or computer name** in the records, logs and report files.
- **Local paths:** only of the form `/mnt/c/dev/Rubiknetic…` (and one of the worktree `Rubiknetic_wt_post_pr3`), in fewer places than in the PR2 files that are public already.
- **`third_party_cad`:** only 34 path names with checksums in `MANIFEST.json`, as in PR2 and D10. No content of these files.
- **The `.npz` files** (all 20 opened, structure and text fields read): numbers and one list of phase names each; no paths, no file times.
- **`_pr3_check.json`** quotes six kernel log lines with the computer name masked. The same lines are public on `g4-post-pr3-plan` already.

**Nothing found that must stay out of the public repository.** Not checked: the meaning of every number, and the files that do not exist yet.
