# Start sheet: the scored run of 30 tours

2027-01-01. **Nothing here is approved and nobody has been asked.** It needs the user's own yes, asked after D-3. Freeze commit `caa08d32bbc847d142f4116644d160e6597dde91`. Rules: `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` (**REG**), sections 5.6, 7.3 to 7.6; steps 16 and 17 of `../E9_scored_g4/patches/r4/FREEZE_PROCEDURE_R4.md`. RAN = tried, with stand-ins or in a clone; READ = from the text or the program.

**Read beside it:** `../D74_registration_errata/ERRATA.md`, what is wrong in the frozen text (E1 to E15). Three of its points are rules for the hand and stand below where they are needed: **E1** (section 3), **E2** and **E3** (section 2, steps 7 to 10). No frozen file was changed for them.

**Gaps, first:**
1. **The launcher checks and then starts at once.** It has no "only look", and it asks for no row, no step 13 and no D-3 (READ). `scored_ready.py` in this folder is that look; it starts nothing (RAN in a clone).
2. **Not on `main` yet, and nothing can be brought there during the run:** this folder, the repaired D-3 kit, D-3's records, and page and program for the result (`g4-result-texts-review2`, `4ea7eb1f`). The user has to approve that page **before** the first start; afterwards it would be written with the result in view.
3. **P-309:** the row is in the freeze's history (`9922fb29`, RAN). Its tool commit `0ca55ca9` is **not**, and no text and no program asks for that (READ): the row and the branch on GitHub have to be there before the first start, and they are. Whoever wants the tool in the run's history merges `g5-slide-blind-test` before the start; it touches no frozen file (RAN: file names).
4. **The run's window shows outcomes.** `RECORD ... safe_stop=... exception=...` appears after every tour and cannot be switched off (frozen). Whoever writes down the cause of a break uses the line of section 2, step 5.
5. Branch and worktree `g4-scored-evidence` do not exist.
6. About 0.7 GB of records go into the public repository (`INFERENCE`: 28 MB for a whole round 4 tour). The second judge asks for the commit, not for the push.

# 1. Conditions, in this order

One command shows all that a program can see; in PowerShell, `P-NNN` is the row of section 4:
```
wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic -- /home/fwdev/.venvs/rubiknetic/bin/python -B experiments/D70_before_d3/scored_ready.py --row P-NNN
```
It must end with `all in order; nothing was started`. It takes some minutes (git on drive C), and only reads.

| # | Condition | Shown by |
|---|---|---|
| 1 | Step 13 passed in full, row on `main` | `step 13`. By hand, Git Bash: `grep -E '^\| P-[0-9]+ \|' docs/DECISION_LOG.md \| grep -F 'STEP 13: PASS' \| grep -F caa08d32` |
| 2 | D-3: `ALL FIVE PASSED`; its records are merged, its result is a row; every start that broke off was told to the user. With any other word: the user has decided, and their row names the word. **After `NOT ALL PASSED` the run does not start; the cause is found first, then the user chooses** (P-300 (5)) | `D-3`; `experiments/D36_pilot_report/results/d3_fault_smoke_reading.json` |
| 3 | The user's yes to **this** run | `the user's yes` (form only; whether the user was asked no program sees) |
| 4 | P-309 is in the history, branch `g5-slide-blind-test` still at `0ca55ca9` | `G5's slide test` |
| 5 | The page for the result is approved and on `main` | `texts for the result` (only that it is there) |
| 6 | `C:\dev\Rubiknetic` is on `main` and equal to GitHub, no changed file | `folder`, `equal to GitHub`, `no changed file` |
| 7 | No frozen file changed since the freeze, none changed or new in the folder | `freeze`, `frozen files clean` |
| 8 | No results and no logs of an earlier start | `first start` |
| 9 | Branch `g4-scored-evidence` is there (section 2, step 1) | `evidence branch` |
| 10 | No other job of this project | `no other job` |
| 11 | **Exactly one recorder, the one for this run.** The launcher takes any, also one left over from D-3 | `recorder`, `recorder's stop file` |
| 12 | 2 GB of memory free (4 or more is better), 5 GB of disk | `memory and disk` |
| 13 | Robot files and versions are round 4's | `robot files`, `versions` |
| 14 | Two PowerShell windows that stay open 54 hours and more, power cable in, Windows updates paused | by hand |

# 2. The steps

**Where it runs: in `C:\dev\Rubiknetic` itself, not in a clone.** REG 7.3 names `/mnt/c/dev/Rubiknetic` and the user's own window; the launcher has the path built in (READ).

**What nobody may do in that folder from the first start to the verdict: edit, commit, merge, pull, switch, stash, clean, run tests or other jobs.** Every tour is a new process that reads the programs from the disk again, so a changed file would fly in the next tour. Every start is refused when a file has changed. Also: no package is changed in `~/.venvs/rubiknetic`, no other simulation or plan of this project runs anywhere. **Allowed:** work, commits and pushes in other worktrees on other branches; reading. `main` stays still; what has to be written down goes to `g4-scored-evidence`.

| # | What | How |
|---|---|---|
| 1 | Evidence branch, beforehand | PowerShell: `git -C C:\dev\Rubiknetic_wt_scored_start fetch origin`, `git -C C:\dev\Rubiknetic_wt_scored_start worktree add -b g4-scored-evidence C:\dev\Rubiknetic_wt_scored_evidence origin/main`, `git -C C:\dev\Rubiknetic_wt_scored_evidence push -u origin g4-scored-evidence` |
| 2 | **Recorder, second window.** Stays on until the last re-run; ends by itself after ten days, then once more | `wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic -- /home/fwdev/.venvs/rubiknetic/bin/python -B tools/scored_run_recorder.py --out /mnt/c/dev/g4_scored_evidence/recorder.jsonl --results /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/results --stop-when /mnt/c/dev/g4_scored_evidence/STOP` |
| 3 | The look of section 1 | all in order |
| 4 | **The run, first window,** started by the user, no wrapper around it | `wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic -- env G4_FREEZE_COMMIT=caa08d32bbc847d142f4116644d160e6597dde91 bash experiments/E9_scored_g4/run_scored.sh` |
| 5 | Watching without an outcome | the lines below |
| 6 | The end is `complete.` and the file `scored_logs/RUN_DONE` | a stop: section 3 |
| 7 | **Every lost tour again, in the order they were lost,** then G4-1/s33000 and G4-1/s33001. If one of these two was lost, once is enough | `tools/check_lost_tour_reruns.py --results experiments/E9_scored_g4/results --logs experiments/E9_scored_g4/scored_logs` names them (`MISSING`); then the line below for each. Each must say `IDENTICAL`; about 2.3 hours for a clean tour |
| 8 | `check_lost_tour_reruns.py` again | exit 0. `UNUSABLE` if a start broke off before its first line in `STARTS.txt`: then the tours are paired by hand, and `verdict.py` works them out by itself |
| 9 | **Commit, before any verdict** (PowerShell, `C:\dev\Rubiknetic`) | `git add experiments/E9_scored_g4/results experiments/E9_scored_g4/scored_logs experiments/E9_scored_g4/selfcheck_runs` (and `experiments/E9_scored_g4/set_aside` if it is there), `git status --short`, `git commit -m "G4 scored run: records, logs, re-runs"`. The push can follow later |
| 10 | **The verdict, once, and never before steps 7 to 9 are done (E2); only after a crash of our own are there no re-runs (section 3).** If the judges disagree, the program gives a final NOT PASSED without waiting for the re-runs; a re-run that differs afterwards would give a second final word, INVALID. The first final one counts (REG 5.6). It asks the second judge itself. **If `verdict_runs` holds more than one file: compare them by hand (E3),** no program does it; the line below shows word and `final` of each. Same inputs and different words: the result goes to review as INVALID (REG 5.6) | the line below; it is kept in `verdict_runs`, which is committed afterwards |
| 11 | The second judge's own printout, then the numbers and the letter of the report | the lines below |
| 12 | Recorder off | `New-Item C:\dev\g4_scored_evidence\STOP` |

Watching (WSL, in `/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4`): the log without outcomes, the number of finished tours, the hours, the recorder.
```
grep -avE '^(RECORD|COMPUTE|STOP-AND-REPORT|REPORT-AND-CONTINUE) ' scored_logs/start1.log | tail -n 20
grep -c . results/LEDGER.txt
grep -aoE 'compute used [0-9.]+ h' scored_logs/start1.log | tail -n 1
tail -c 300 /mnt/c/dev/g4_scored_evidence/recorder.jsonl
```
After every restart the number of the log is one higher. Nobody opens a record before the verdict.

Steps 7, 10 and 11 (WSL, in `/mnt/c/dev/Rubiknetic`, a window of their own; recorder on for step 7):
```
P=/home/fwdev/.venvs/rubiknetic/bin/python; export PYTHONPATH=$PWD/src; E9=experiments/E9_scored_g4; W=$HOME/g4_scored_result; mkdir -p $W
$P -B $E9/selfcheck.py rerun $E9/results G4-1/s33000 --as-runner-worker
$P -B $E9/verdict.py $E9/results
grep -HE '^ "(status|final)":' $E9/verdict_runs/VERDICT_*.json
$P -B tools/g4_criteria_dump.py --results $E9/results > $W/crit.json
$P -B tools/verify_g4.py --results $E9/results --trials $E9/scored_trials.json --compare $W/crit.json > $W/second.txt 2>&1
$P -B experiments/D71_g4_result_texts/report_numbers.py --results $E9/results --trials $E9/scored_trials.json --verdict $E9/verdict_runs/VERDICT_<TIME>.json --second $W/second.txt --d3 experiments/D36_pilot_report/results/d3_fault_smoke_reading.json
```
If D-3 was not clear: `--d3-row P-NNN` as well, the row of section 4. If a cube slid more than 0.10 mm after a carry: no pass is claimed before the cause analysis (`--analysis FILE`). `TEMPLATE:` names the report; nobody chooses it.

**Hours:** 49 for the 30 tours and 4.5 for the two fixed re-runs, **about 54** (`INFERENCE`: the 30 real plans times round 4's seconds per step); more beside other work, about 2 hours for every lost tour and as much again for its repeat.

# 3. If something happens

**E1: Ctrl-C, a closed window and a kill by a person are always written down as "not shown", never as "outside".** REG 7.3 says so, and the user approved it (P-303 (1)). The program would accept "outside" and let the run go on after a second one; it does not check this. Whoever writes the line must, and the second reader of the causes looks at it.

**The launcher never goes on by itself. In this order:** (1) recorder on again, if it has ended; (2) the log with the line above, the recorder's file, `dmesg`, `/var/log/syslog`: say which were searched; (3) the class with its evidence as a file in `C:\dev\Rubiknetic_wt_scored_evidence\experiments\E9_scored_g4\scored_evidence`, commit, push. **The repository is public and the recorder names other programs in WSL: only the lines that are needed, other programs as "other";** (4) one line in `scored_logs/INTERRUPTIONS.txt` of the run's folder; its beginning is printed by the refused start and by `$P -B $E9/verdict.py $E9/results --may-resume`, which writes nothing; (5) the start line again with `--resume` at the end. (Without `--resume` if `results/MANIFEST.json` is not there yet.)

The forms (the times are examples):

<!-- interruption lines -->
```
start1.log 2027-01-31T12:00:00Z: outside | power cut; new boot id in the recorder's file at 14:02Z
start2.log 2027-02-01T08:00:00Z: not shown | window closed by hand
rerun 1 2027-02-02T09:00:00+00:00: outside | Windows restarted for an update; new boot id
STARTS 2 2027-02-01T08:00:05+00:00: outside | its log is gone after the power cut; new boot id
```

| What happened | What counts (REG 7.3) | What to do | When the user is told |
|---|---|---|---|
| **Power cut, battery empty** | outside. One of six starts used; the flying tour is lost | the five points; its repeat after the run | the same day: that it happened, starts used, hours. Never how a tour ended |
| **Windows or WSL restarted by itself** (update, crash of Windows) | outside, shown by the new boot id. If a person did it: a kill by a person is never "outside", so not shown (my reading; REG names the restart, not who caused it) | the same | the same day |
| **Window closed, Ctrl-C, killed by a person** | **not shown. Allowed once in the whole run,** starts and re-runs together. The second one ends the test: NOT PASSED | the same, once | **at once,** with the sentence that the next one ends the test |
| **Laptop slept, lid closed** | no interruption, if the run goes on afterwards (practice round 4: twice). Only the clock time grows | look whether both windows live and the recorder's file grows | with the result |
| **Too little memory before a tour** | the runner waits up to 6 hours. Then it stops, exit 3: a clean end, no tour lost, no line needed; one start used | close other programs, `--resume` | the same day, if it stopped |
| **Too little memory at a start** | `REFUSED`, no start used | free memory, same line again | no need |
| **The kernel killed our worker for memory** | our program at most 1.5 GB, others held most: outside. **Above 1.5 GB: inside.** Without the recorder's file: not shown | the five points | the same day; at once if inside or not shown |
| **Memory or disk error (`MemoryError`, `OSError`)** | outside only if the recorder shows under 2 GB of memory or under 1 GB of disk; otherwise not shown | the five points | the same day |
| **Crash of our own** (segmentation fault, a Python error that only our code raises; exit 132 to 136, 139, 159) | **inside, whatever anyone writes. NOT PASSED, final, also after 30 good tours** | no resume, no re-runs. Evidence, commit, verdict. If only the recorder shows it: `verdict.py ... --failed-by-rule "what happened and which rule"` | **at once** |
| **A program error inside a tour** | no interruption: that tour has failed, the run goes on | nothing | with the result |
| **The recorder ended, the run goes on** | no interruption. But a kill in that time cannot be shown | start it again at once | no need |
| **Another end without a proof** | not shown | as "window closed" | at once |
| **Six starts used, tours missing** | NOT PASSED; final only after the two fixed re-runs (READ) | steps 7 to 11 | at once |
| **A re-run says `DIFFERS`** | the run is INVALID; no second try | commit, verdict | at once |
| **A re-run broke off** | classed like a start | line `rerun N ...`, then the same re-run again | as for a start |
| **More than 120 hours of computing** | nothing stops | goes on | at once: the hours only |
| **The user wants to stop** | stopped with tours missing: NOT PASSED; final only after the re-runs of G4-1/s33000 and s33001. If these two have no record yet, no final word is possible (READ) | Ctrl-C, then steps 7 to 11 with `verdict.py ... --run-stopped abandoned` | |

`REFUSED: the work tree has tracked changes` or `... frozen paths`: somebody worked in the folder. Find out what; never reset blindly.

# 4. Question and row

No program of the run asks for a row (READ: launcher, `run.py` and both judges do not open the log). `scored_ready.py` and, if D-3 was not clear, `report_numbers.py` want it in this form: **its bold first words must say that the scored run may be started;** it names the freeze commit in full and the last word of D-3 (RAN: accepted by both for all four words; no row that exists today is). Place: behind P-15, as the last row.

**Beside the question, in the same message:**
- what came out of D-3, with every start that broke off; that one tour per fault shows that nothing breaks, not how often it works;
- **the statement at the top of `../D76_before_the_scored_choice/README.md`, word for word.** It holds the one set of numbers: a pass a little above 1 in 3 (1 in 4 to 1 in 2), a turn too far about 4 in 10, 45 to 67 hours for a repair first, 80 to 85 hours for a new attempt. What stands below explains it and names no other number;
- what was said before and is replaced by it: that no turn goes above its limit, about 1 in 2 by counting and 2 in 3 by an older reckoning, all in all about even at best (P-311). Today's robot still fails one tour that we know (887114, 2.12 instead of at most 2.0 degrees);
- **that these chances count one danger only, the twist (errata E4).** With the drift of the other layers, whose margin in round 4 was the narrowest (0.974 of 1.0 degrees), at least one turn beyond a limit: 38 % in the 20 tours without a fault, 43 % with the turns of the other ten (11 to 71 % fits the records; D73's first reckoning had about 1 in 3, 4 to 68 %). **Take back what was said about the start:** "about 1 in 20" for a cube too far off at the pick-up was wrong (E6); that danger is next to nothing;
- **the two tours in which arm A lets go too early (errata E5):** explained in `../D75_early_release_margin/README.md`, "For the user". In short: six comparable drops, in all of them the program decided in time, in one at 0.175 of 0.2 seconds, and only because the falling cube brushed a finger once more. What counts is the decision; in that drop the robot acted almost two seconds later. It can happen only if arm A holds the cube from above; whether it does in the two scored tours is not looked up, and the user is told why and can decide otherwise (then the sentence "was not looked up before the run" in D71's fixed block, number 6, is changed);
- **what the early-release tour of D-3 said:** if its decision came later than 0.15 seconds after the last touch, the recommendation to start as it is does not hold, and the user hears that first. In time is no all-clear;
- that the frozen text holds some wrong or missing sentences, found after the freeze (`../D74_registration_errata/ERRATA.md`). No limit, criterion, plan or program is touched. Whether one of them needs a new freeze is the user's decision; my proposal is no;
- the 30 tours were planned and their turns counted before the robot was changed for the last time; nobody can show that this played no part (P-312);
- "not passed" is the result of G4 and is published like a pass. A new attempt needs new rules, new seeds and a new freeze;
- it is a simulation: two limits of the real arm are not kept (120 instead of 116 degrees, 565 instead of 180 degrees per second);
- for about 54 hours, more if something breaks off, nobody works in the main folder and no other simulation runs; the laptop may be used lightly and may sleep, both windows stay open;
- the user can stop at any time; that counts as not passed;
- records, logs and verdict (about 0.7 GB) go to the public repository.

**The question** (`PROPOSAL`):

> May I start the scored G4 test in the Rubiknetic project, with the frozen program, on this laptop in two windows that stay open? It is 30 tours, about 54 hours of computing. All 30 must be good at both judges, and the result counts whatever it is. After the first start nothing is repaired or changed. An interruption from outside, such as a power cut, is resumed, with at most six starts in all. One crash of our own program ends the test as not passed, and so does a second interruption without a shown cause, for example a window closed by hand for the second time. During the test I tell you hours and interruptions, never how a tour ended. Afterwards I commit and push records and verdict to the public repository and report with the texts that you have approved.

**The row.** Places in `<...>`; the answer word for word:

```
| P-NNN | **The scored G4 run may be started**, once, at freeze commit `caa08d32bbc847d142f4116644d160e6597dde91`. Step 13 passed (<STEP 13 ROW>). The planned-fault tours (D-3, <D-3 ROW>) ended with: <D-3 WORD>. Question, <DATE>: "<QUESTION>" Answer: "<ANSWER>". Covered: one scored run with its resumes and re-runs (sections 7.3 and 7.6 of the registration), its verdict, commit and push. NOT covered: a second scored run, a change of any rule, the sign-off of G4 | APPROVED BY THE USER (<DATE>) |
```

If D-3 was not `ALL FIVE PASSED`, the first sentence of the question says so ("Although ... had no clear result, may I ...").

# 5. What was tried and what was only read

**RAN** (own Linux clone, no simulation, deleted afterwards; stand-ins for the robot): the tests of launcher, verdict and lost-tour check, and those of this folder, 249 passed: refusals, a power cut with only what the programs print, the second interruption without a cause, a crash of our own, waiting for memory in vain. `scored_ready.py` against the real repository: it names what is missing today (step 13's row, D-3, the yes, the result page, the evidence branch, the recorder, a running job) and finds the rest in order. Row against both programs. Watching line, and the forms of the interruption lines against the verdict's own pattern. Merging `g5-slide-blind-test` or `g4-result-texts-review2` touches no frozen file (file names only). The recorder for half a minute, earlier the same day.

**READ only:** the real launcher, a real start, resume and re-run; laptop sleep, Windows restart; the commit of 0.7 GB; the second judge and `report_numbers.py` on a real scored record (none exists).
