# First look at R6, three slightly moved camera setups, before its rehearsal

2026-12-25. Independent. Subject: `g5-perception-kickoff` at `65008682` (base `f12fb914`): `STEP24_R6_PROTOCOL.md`, the programs of step 24, both lists, the tests. DEVELOPMENT; UNSCORED.
**This is not the second reader's word on R6; that is given after the rehearsal, in another file.** The user has not been asked.
Own tests: `docs/review_g5_r6_2026-12-25/test_review_r6.py`, 18, all pass (a name with `OPEN`: passes while the gap exists). No MuJoCo, no picture, no verdict, `run_rigs.sh` not started, the movements of the trial's cameras not calculated.

## Result

**The plan is sound, and nothing I found lets a bad setup pass or gives a second verdict.** Before the rehearsal **three things in the program and three in the page** should be repaired. All program changes belong before the rehearsal, because it counts only for one unchanged code.

## To be repaired before the rehearsal

**A1. A power failure can block the trial for good** (`step24_run.py`, `begin` and `sign`). `FACT`, tested. The sign of life `alive.json` is written over in place every ten seconds. If the machine dies in that moment, the file is empty or half. The next start then ends with a reading error that is none of the program's own stops, and so does every later one. Repair: write it beside and exchange it, and take an unreadable file as "time unknown" (count the full limit of the step).

**A2. A crash counts as "stopped from outside"** (`killed = rc < 0`). `FACT`, tested with a segmentation fault and `abort()`: both are started again until the six starts are used up. By the page, a step that fails by itself stops the trial. The drawing library can crash in just this way. Repair: only SIGKILL, SIGTERM, SIGINT and SIGHUP are "from outside"; every other signal is a failure.

**A3. Two checks of R5 are missing, so R6 is softer there:**
- R5's scoring stopped if the cameras were not the same in all parts (`step23_score.py:57`). R6 only writes the distance down (`cameras_moved_during_the_rig_mm`). It must be 0 in R6, otherwise no reading. The rehearsal needs an exception for its setup 1, where a camera moves on purpose.
- R5 said in words if the poses shown again were **not** the same pictures although nothing had moved. R6 gives only the count. One sentence in the summary is enough.

**B1. A trial that does not reach its end has no outcome.** `FACT`, tested. The summary is written only after the last step. After a limit, or a second failure, there is none, although the page's table already decides some cases (two refusals: NOT THIS WAY, whatever the third; an accepted bad one: SERIOUS). The page must say who calculates it then and how; best is a small command that writes the summary from the finished setups and closes the trial.

**B2. A setup with a verdict whose scoring never ends.** R5's page had this case: a refusal stays a FAIL. R6 says "as in R5", but the case is not in its text, and by the program that setup has no outcome. To be fixed now: refused and never scored: **FAIL**. Accepted and never scored: NO READING, and in every report the sentence "it is not known whether this accepted calibration was good".

**B3. "No valid pictures" cannot be repaired as the page says.** `FACT`, tested with stand-ins. The part stands as finished with its checksums, so a repaired program gets the same pictures and refuses again; if somebody removes them, the program refuses for that reason. Either the page says that such a trial ends as NOT FINISHED, or a rule for drawing that part again is written now. I prefer the first: simpler, and nothing to choose later.

## Smaller

1. **Rehearsal and today's code.** The gate asks that the rehearsal passed, not that it was made with the present programs, although the file names its commit. The reader can check it by hand; one line in the gate is safer.
2. **A commit during the run** is not noticed. Each step asks whether the code is committed, not whether it is the commit of the start. Every step's file names its commit, so it can be seen afterwards. `PROPOSAL`: compare before every step.
3. **If the 2 hours run out inside a step,** it is noted as a failure of that step (exit 1), not as a limit (exit 5). Tested.
4. **"Nobody has calculated the movements."** The test `test_seeds_and_movements` does calculate them for all seeds of the block, and would print them if it failed. Take the three seeds out of it. I left that test out.
5. **"Seeds never used before"** is right for poses and pictures. The old plans for R3 and R4 name the whole block 34722 to 34739 with other random streams; they were never run. Say so, and take the three seeds out if those tests ever come.
6. **After exit 1 the run card has everything committed,** verdicts and scores of finished setups included. That is needed, but it must say: committed, **not opened**, until the trial is closed. Whoever repairs may read only the log of the failed step.
7. The comment at `OWN_GUARD` in the leak test says that all of them block MuJoCo themselves. `step24_render` does not, and must not. Add it to the comment.

## The questions

**1. Outcomes.** Every mix of three outcomes has exactly one name (all 125 tried), and it follows the page's table. Missing are B1 to B3. **The author's open question: yes, right.** With one refusal, its cause is explained in writing and read before S8a is planned further, and the setup is not repeated. I would add two sentences: the explanation uses only R6's files and changes nothing in d5; and if the cause is **not** found, that is reported to the user, and S8a is planned further only with his word.

**2. Softer than R5?** Only A3 and B2. The files of d5 are those of `585c3edc`, the programs of R5 unchanged; both are compared by the gate and by a test. Lines and measuring functions are those of R5. Labels are opened after the verdict; before that the watcher only makes checksums of them.

**3. The setups.** The movements are drawn evenly within 1.5 degrees and 1.5 % from the seed; the 2 to 5 of S8a are nowhere used. The lists were checked with the planned places. **Before the verdict no program gets the true place:** the inputs file holds the gripper, the commanded cube, joint angles and exposure, no camera; labels, manifest and the drawing plan cannot be opened by the verdict program (tested); no program of step 24 asks for the movement. The start value of the fit is found by a search over directions and distances, so a moved camera is no special case for it.

**4. The runner.**
- **A second verdict: no.** Also not if the journal is lost or the program dies between writing and noting (tested).
- **A part from two starts: no.** All its files are written again, and the pictures are compared with those of the first start.
- **An accepted bad setup passed over: no,** in any place of the order, and also if the program dies right after its score (tested). The one hole is B2.
- A step that outlives its watcher is seen by the next start as a run of the project (tested).
- Known limit: whole lines cut off at the end of the journal by hand are not noticed. The program guards against mistakes, not against intent.
- "Not now" inside a drawing part uses up one of the six starts; the gate's "not now" does not. So keep other work with Python away.

**5. Drawing with moved cameras.** Read line by line; I found no error.
- New for MuJoCo are only two short ways: joint angles looked up by seed and draw, which R1 used, and the call that moves the cameras. Everything after that is what R5M ran, where a camera also stood off its place.
- All 240 poses of the lists are found in the form in which the drawing code looks them up. A camera and the view made from it agree within 1e-12 for 300 made-up movements of this size (tested).
- **Beforehand and without a picture** it can still be tried: the lines under `__main__` of `step24_render.py`, which neither a test nor the rehearsal runs. I did that with everything behind them replaced: "not now" gives 3, a differing picture 1. The rehearsal goes through the drawing step itself with stand-ins.
- What remains: MuJoCo's own answer to the poses (contacts, reach), as in R5. An error there comes in the first part of setup 0, before any verdict, and costs one start and the one repair.

**6. Gate.** Words, own decision of the user, reader's word, programs and lists since then, robot model: right, by reading and by the author's tests. The gate works only from the project's folder; the launcher goes there. **The status call:** documented, and it does stop a drawing part. That is acceptable, and the `grep` on the journal is the right way to look.

**7. The flag** is repaired: the judged cameras are always saved, and the comparison is right after a refusal by both, tested by the author on R5's own files. **The rehearsal does contain it:** in setup 1 d3 refuses the calibration of R5, and d5 refuses because of the moved camera. The comparison with setup 0 must then say "the same".

**8. `test_perception_no_leaks.py`: only an addition.** Step 24 is added to the list of scripts, and two programs to the exceptions. Both are justified: the verdict program has its own guard, and the drawing program needs MuJoCo. Nothing was taken out.

**Numbers:** 73, 24 and 3 %, and 63 % as upper limit: right. 1,056 pictures: right.

## Tests, limits

- Own: 18 passed. Author's: `test_perception_step24_rigs.py` 30 passed, 1 left out (point 4 above); `test_perception_no_leaks.py` 46 passed. In my first call one test failed because I had started it from another folder; from the project's folder it passes.
- **Not checked:** the rehearsal; the whole way with MuJoCo; the lists by an own calculation; the share of 0.21 to 0.22 for other movements; whether 15 minutes and 2 hours are enough beside another project.
- No command was refused.
