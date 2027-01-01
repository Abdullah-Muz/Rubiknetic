# D47 step 24, R6: checker d5 with three slightly moved camera setups

**DEVELOPMENT; UNSCORED. Written on 2026-12-25, before any picture of it. Approved by the user in P-254 (`main`, 2026-12-25): once, after the rehearsal works and the second reader agrees, not beside his other projects.** What he was told about the outcomes stands in that row; nothing here is softer.
Version 3, after the second reader's two looks (the second: `577f9485`, `docs/REVIEW_R6_SECOND_LOOK_2026-12-25.md`). Version 2 (`c698285b`), after his first look (`docs/REVIEW_R6_FIRST_LOOK_2026-12-25.md`, `fdb62b15`): all six points and the small ones taken over, section 10. Version 1: `65008682`.

## 1. Purpose, and what it cannot do

d5 has accepted one calibration from rendered pictures (R5, P-249) for **one** placement of the cameras. The large test S8a moves the cameras 60 times. R6 asks: **does the way from pictures to verdict also work when the cameras stand a little elsewhere, and does a program carry it through several setups by itself?**

**Three setups give no rate.** Three out of three is compatible with a true rate of refusals of up to 63 % (one-sided 95 %). R6 can stop a bad plan; it cannot prove a good one.

**Said openly, in every report:**
1. R1 was **not passed** (P-237). d5 is the **third development** after that result had been seen, and would accept R1.
2. R5: accepted and good **once**; one camera moved on purpose was noticed. A pass there was expected in about 9 of 10 cases.
3. In R1 and in R5 the **size of the cube came out 0.25 and 0.24 % too small** although the arm is exact. The cause is unknown. d5 refuses above 0.5 %.
4. The pose lists are **checked beforehand** (section 3); the result holds only for such lists.
5. Arms: not measured, exact in the simulation.
6. The first poses shown again have nothing to find: no camera moves during a setup.
7. The plan's 1 mm line for each camera no longer decides (P-247). Its true errors are reported, and accepted setups that break the old lines are **counted in the summary.**
8. The cameras are moved by at most **1.5 degrees and 1.5 %.** The 2 to 5 of S8a were not tried and not looked at.
9. No gate item is met; S1 of the plan is not passed by this.

## 2. The three setups

- Seeds **34736, 34737, 34738** of the development block, never used before for poses or pictures. The old plans for two other tests (R3, R4) name the whole block 34722 to 34739, with other random streams; they never ran. If they are ever taken up, these three seeds are left out there. From the seed of a setup come, by separate streams of run "R2" of the old render plan: its poses, the unknown grasp of the cube, and **the movement of its cameras.** Every camera is moved on its own, evenly drawn: azimuth and elevation up to +-1.5 degrees, distance up to +-1.5 %; it still looks at the same point.
- The movements are fixed by the seeds. Nobody has looked at them; they stand in the label files after the run. (A test of version 1 calculated them for the whole block, only to compare them with the limit, and showed nothing; now it leaves these three seeds out.)
- Per setup: **80 poses and the first 8 again, 352 pictures**, one grasp, one fit, one verdict. In all **1,056 pictures.** Exposure, light, picture size and sensor level as in R5; noise and the fixed pattern of the sensors are drawn anew for every setup.
- The drawing itself is the code that R5 used, unchanged (`step18_render._render`). A pose in which something touches is replaced by its next draw; the number is reported.

## 3. Pose lists: checked for the planned place, not for the true one

**Rule** (as in R5): the draws of the seed in order, the first 80 that arm A reaches. Taken if every camera is expected to find at least **0.18** of a picture's edges (median). Otherwise the next 80, at most three lists. Made by `step24_poses.py`, no picture:

| Setup | Draws | Planned share, cameras 0 to 3 |
|---|---|---|
| 0 | 1 to 106 | 0.51 / 0.43 / 0.70 / **0.20** |
| 1 | 0 to 108 | 0.48 / 0.43 / 0.64 / 0.23 |
| 2 | 0 to 94 | 0.55 / 0.43 / 0.64 / 0.24 |

**What the check does not know.** A real system knows where its cameras were meant to stand, not where they stand; that is what the calibration is for. So the check uses the planned places for all three setups. If a camera really stands elsewhere, two things can happen:
- The camera sees the cube less than planned. Then d3's old test ("too few edges explained", limit 0.15 of the edges really seen) refuses. **This costs a refusal, it does not make a wrong acceptance.** Such a refusal counts like any other (section 5).
- It sees the cube better. Nothing happens.

How much does it matter? `INFERENCE` from geometry only, with random movements of the same size that are **not** those of the trial: for the list with the least room (setup 0) five movements of camera 3 gave shares of 0.21 to 0.22 instead of 0.20; one movement for the other two lists changed them by 0.00 and +0.01. For 1.5 degrees the check
holds. For the 2 to 5 degrees of S8a this was not calculated, on purpose. In R5 the pictures showed camera 3 more edges (0.36) than planned (0.23).

## 4. Verdict and lines

As in R5, nothing changed: d5 exactly as in `585c3edc`; d3 beside it, decides nothing. **Good** = cube at most 0.35 mm off at 29 places within 120 mm, stickers at most 3 px (mean shift) and 0.5 px (rest), outline of the robot at most 2 px, each against the true cameras of the labels.

## 5. Outcomes, fixed now

**One setup:**

| | Outcome |
|---|---|
| accepted, all lines met | PASS |
| accepted, a line is missed | **FAIL, SERIOUS** |
| refused, whether good or bad, and also if a line cannot be measured **or the scoring never ends** | FAIL |
| accepted, a line cannot be measured | NO READING |
| **accepted, and the scoring itself fails** (twice, or it is not repaired) | NO READING, and in every report the sentence: **"it is not known whether this accepted calibration was good; until it is known, d5 is not used further"** |
| no verdict | NO READING |

The cameras have to be the same in all parts of a setup, as in R5; if the labels say otherwise, the scoring stops. If the poses shown again are not the same pictures although nothing moved, the result says so in words.

**The three together:**

| Outcomes | Name | What follows |
|---|---|---|
| any FAIL, SERIOUS | **SERIOUS** | the program ends at once, the remaining setups are not drawn. d5 is not used any more, all tests that need a calibration stop, cause first |
| 3 PASS | **ALL ACCEPTED AND GOOD** | planning of S8a goes on. No proof, no rate |
| 2 PASS, 1 FAIL | **MIXED** | the cause of the refusal is explained in writing, and read by the second reader, before S8a is planned further. If it was good and refused: how often would that happen in 60? If it was bad and refused: d5 was right, but why was the calibration bad? The explanation uses only the files of R6 and changes nothing in d5. **If the cause is not found, that is told to the user, and S8a is planned further only with his word** |
| 2 or 3 FAIL, whatever the third | **NOT THIS WAY** | S8a is not planned with d5 as it is. Another idea needs its own page |
| at least one NO READING, at most 1 FAIL, none serious | **NOT FINISHED** | section 6; if it stays so, reported as not finished, never as a pass |

- **No setup is repeated after its verdict,** no other poses, no other limit, no fourth setup to improve the count.
- `INFERENCE` If d5 accepts each with 9 in 10: all three 73 %, mixed 24 %, not this way 3 %. The true chance for moved cameras is not known.
- **An accepted setup never ends unseen.** If starts or hours are used up while a verdict is not scored, or if somebody closes by hand, the program first scores that verdict, whatever the limits say, and then ends the trial. Only a scoring that fails itself leaves it out.
- **Every end has an outcome.** The table is applied to whatever exists: two refusals are NOT THIS WAY and an accepted bad setup is SERIOUS, also if the rest never came. The program does this by itself when the trial can never go on (section 6).
- Nobody looks at pictures, labels, verdicts or scores before the trial is closed. The program shows only which steps are done. Files that are committed after a stop are **committed, not opened**. Whoever repairs reads only the log of the failed step.

## 6. The program, and what happens when it stops

`run_rigs.sh` starts `step24_run.py`. It takes the setups one after the other: pictures in three parts, verdict, score, then the next. Every step is a process of its own, never two at a time.

- **Journal** (`out/R6/journal.jsonl`): one line per event with the checksum of the line before; for every finished step the checksums of its files. A changed file or line is noticed, and the program refuses.
- **Going on:** the same command. Finished steps are never touched. A step that was cut off starts again; a repeated part must give the same pictures. A verdict that was written counts, even if the program died before noting it. **There is never a second verdict.**
- **Limits:** 15 / 15 / 5 / 15 / 10 minutes for the five steps (about five times the time of R5), 2 hours in all with lost time, 6 starts. **A "not now" and a commit during the run do not count as starts** and never close the trial; their time counts.
- **Ended from outside:** stopped by hand, power failure, "not now", or a step ended by SIGKILL, SIGTERM, SIGINT or SIGHUP. Same command later. No program sends itself a SIGKILL by a fault, so it always comes from somebody else. **But the system also sends it to a step that uses up all memory by a fault of its own; such a step is started again too,** at most six times; the journal notes the free memory, and names lack of memory if the system's own counter of processes ended for that reason has gone up. Who else sent it
  cannot be known. After a power failure the lost time counts up to the last sign of life; if that cannot be read, the full limit of the step. A sign of life that cannot be written for a moment is tried again and noted in the log of the step. If the watching program itself breaks, it ends its step first.
- **A step that fails by itself:** an error, a **crash** (SIGSEGV, SIGABRT and every other signal), a time limit, missing files, and also "no memory" reported by the program itself. The program refuses to go on with the same code. A repair needs a new word of the second reader. **One repair in all.** Verdicts that exist stay.
- **No valid pictures:** the trial ends. No repair, nothing is drawn again. (The part stands as finished; drawing it again would be a choice made afterwards.)
- **The trial ends for good, and the program works out its outcome by itself,** when the repaired code fails too, pictures are not valid, six starts or two hours are used up. If the two hours end inside a step, that is a limit and not a failure.
- **Closing by hand:** `run_rigs.sh R6 --close` does the same if a failure is not repaired. As long as the trial could go on, it asks for a reason (`--because TEXT`), which stands in the result. A closed trial never starts again. Files that no longer have their checksum are not used and are named.
- **A commit while it runs** stops it before the next step (exit 3); the next start looks at the programs again.
- **Quiet machine:** a step does not start while another run of this project is alive or less than 6 GB are free, and a render part stops if one starts. **Not beside other projects of the user (P-254).** The gate knows only one of them by name; so a person looks before and after (section 8), and the program shows busy other programs in WSL as a warning. The warning refuses nothing and is written nowhere.
- **Gate, at every start:** (1) the user's own row on `main`, APPROVED (USER DECISION date), with the words **`run_rigs.sh R6`** and **"three moved camera setups"**, ; the standing approval (P-214) is not enough. (2) In `docs/REVIEW_R6_PREPARATION.md` on the second reader's branch the line
  `agree: protocol <first 12 signs of this file's git name>, code <commit he has read>`; since then no program, no list and not this page has changed. (3) d5 as in `585c3edc`, the programs of R5 as in `36da2c94`, no uncommitted program, robot model with its recorded checksums. (4) Lists and a passed rehearsal are committed, and **no program has changed since that rehearsal.**

**For S8a later.** The program takes any list of setups; a new test brings its own entry in `step24_plan.py`, its own rules in the gate and its own page. Not built now: reading the cube after a calibration, stronger movements, seeds outside the development block (the old render plan refuses them), saving to git in between. **Repaired against R5's program:** the cameras that d5
has judged are always saved (`cams_judged`), so the comparison of two calibrations is right also after a refusal by d3 and d5. R5's own files stay as they are.

## 7. Rehearsal (`step24_rehearsal.py`), before the second reader's word

With the real watching, verdict and score programs; only pictures come from elsewhere:

| Setup | Pictures | Has to come out |
|---|---|---|
| 0 | R5 | accepted and good, **every number as in R5** |
| 1 | R5, the poses shown again from R5M | **refused and bad**, every number as in R5M; the calibration recognised as that of setup 0. R5's rehearsal had no refusal in it |
| 2 | stand-ins for MuJoCo through the real render step, moved cameras, a seed outside the trial (34739) | reaches its end; no answer is expected |

One command, about 15 minutes, no render: `MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff/experiments/D47_g5_perception/rehearse_r6.sh`; then commit `results_step24_rehearsal.json`.

The first start is cut off in the middle of setup 0's verdict; the second one goes on. R5's pictures are spent, and their answers are in committed files.

## 8. Run card

**Before the start a person looks what else runs,** and again right after the end. Mains power, no sleep, no agent with Python. In Git Bash, one line for WSL and one for Windows:

```bash
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- ps -eo pid,etimes,pcpu,rss,args --sort=-pcpu | head -20 | cut -c1-150
powershell.exe -NoProfile -Command "Get-CimInstance Win32_PerfFormattedData_PerfProc_Process | Where-Object { \$_.PercentProcessorTime -gt 25 -and \$_.Name -notmatch '^(_Total|Idle)\$' } | Sort-Object PercentProcessorTime -Descending | Select-Object -First 10 Name,IDProcess,PercentProcessorTime"
```

| Seen | Then |
|---|---|
| WSL: only `init`, `systemd`, shells, `ps` itself. Windows: `vmmem`, Claude, Explorer, browser, virus scan | start |
| any simulation, training, compiler or long calculation of another project, busy **or paused**, in WSL or Windows | **not now.** Wait until it has ended by itself; never stop it |
| any other run of this project | not now (the gate says so too) |
| not clear whose it is | not now, ask the user |

If something of another project starts while the trial runs: let the present step end or press Ctrl-C (that uses up one of the six starts), and go on later. **The report says what was seen before and after,** without the names of the user's other projects, for example "nothing else" or "one other program from the third setup on".

Start, in Git Bash:

```bash
cd /c/dev/Rubiknetic_wt_g5_perception_kickoff
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff/experiments/D47_g5_perception/run_rigs.sh R6 --approval P-NNN --reader-agreed COMMIT; echo "exit $?"
```

- One command for everything, about **30 minutes** on a quiet machine (per setup 5.3 minutes of pictures, 2.7 of verdict, about 1 of score, `FACT` R5), up to 45 on a slower one. About **1 GB** while drawing, 0.4 GB for the verdict; 6 GB must be free. **While it runs, start nothing of this project, not even `R6 --status`:** a render part takes that for another run and stops (exit 3, same command again). Looking is allowed without WSL: `grep -o '"done", "rig": ., "step": "[a-z0-9-]*"' $E/out/R6/journal.jsonl` with `E` as below. `R6 --status` is for afterwards.
- Exit 0: finished. 1: a step failed, **STOP**, report. 3: later, same command. 4: not allowed, read the lines. 5: a limit is reached, the trial is closed, report.
- Never commit while it runs. Afterwards, also after exit 1 or 5, commit everything small (pictures and robot shapes are ignored by git; about 1 MB in all). **After exit 1: committed, not opened.** Only `<step>.log` of the failed step may be read:

```bash
E=experiments/D47_g5_perception
git add $E/out/R6 $( [ -f $E/results_step24_r6.json ] && echo $E/results_step24_r6.json )
git commit -m "D47 R6: three moved camera setups, as the program left them" && git push origin g5-perception-kickoff
```

`results_step24_r6.json` exists only when the trial is closed; then it may be opened, and the rest too.

**The report of R6 has to name:** all points of section 1; every outcome and the number of accepted setups that break the old camera lines; replaced poses, lost and repeated steps, a repair; what else ran on the machine; and **the changes that the second reader asked for between the user's yes (P-254, page `65008682`) and the first picture** (section 10).

## 9. What the user was asked (draft of version 1; his answer is P-254)

> May I run a small trial with three moved camera setups?
> - So far the new camera check has worked once, with the cameras in one place. Now each of the four cameras is moved a little, three times, and each time the system has to find out again where the cube is.
> - About 1,060 simulated pictures, about 30 minutes, alone on the machine. It counts for no gate.
> - **All three work:** we go on planning the big camera test. Three cases are no proof. **One says "not sure":** we first find out why. **Two or three say "not sure":** the big test is not planned this way. **A wrong one is accepted:** the most important bad news; all tests that need the cameras stop.

## 10. State

**2026-12-25, version 3.** Lists: made, unchanged (section 3). **Not run yet: the rehearsal** (about 15 minutes of computing; it waits until the aiming run of G4 has ended). The render step with moved cameras has never run with MuJoCo itself; an error there would show in the first part of setup 0.

Tried so far: the new scoring gives every measured value of R5 again from R5's files. The verdict and score programs of version 1 ran to their end on a cut-down set of R5's and R5M's pictures (20 poses and 8 again): refused, because of the camera moved on purpose.

**What the second reader's first look changed:**

| Point | Now |
|---|---|
| A1 sign of life | written beside and exchanged; unreadable: the full limit of the step counts; it never blocks a start |
| A2 crash or stop | only four signals come from outside; every other one is a failure |
| A3 two checks of R5 | cameras that differ between the parts stop the scoring; other pictures of the poses shown again are said in words |
| B1 every end | the program works out the outcome and closes; `--close` by hand |
| B2 verdict without score | refused: FAIL; accepted: NO READING with the sentence of section 5 |
| B3 no valid pictures | the trial ends |
| small | rehearsal only with the present programs; commit during the run; two hours inside a step; the test that calculated the movements; committed, not opened; comment in the leak test; seeds of R3 and R4 |

**What his second look changed:**

| Point | Now |
|---|---|
| N1 other projects | a person looks before and after, with commands and a table; busy other programs in WSL are shown as a warning |
| N2 "not now", commit | count no start, close nothing |
| N3 unscored verdict | is scored before the trial ends, also when it is closed by hand |
| N4 sign of life | tried again, noted in the log; no step runs on without its watcher |
| N5 closing | sees a step without its watcher, however long the path |
| neighbours | the journal, the summary, checksums and the one writing of a verdict also try again if a file is held for a moment: before, a verdict could have been lost after it was made |

None of these changes touches d5, the lines, the setups, the lists or the table of outcomes. The changes of the first look made the outcomes stricter or complete, none softer.

**Left open, known:** (1) whole lines cut off at the end of the journal by hand are not noticed: the program guards against mistakes, not against intent; (2) who sent a SIGKILL is not known if it was not the system; (3) a program of the user in Windows, or one that pauses, is seen only by the person who looks; (4) whether two hours are enough beside heavy load is not tried.
