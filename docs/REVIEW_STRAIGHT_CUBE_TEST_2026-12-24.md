# Review of the straight-cube test before its first run (D62, `5a4ee1a2`)

2026-12-24. DEVELOPMENT; UNSCORED. Independent reader. Nothing was run in the simulator, no answer of the user recorded, no file of the author changed. Reviewed: `experiments/D62_g4_repairs/` on `g5-plan-from-camera` (`C5_X4_READINGS_BEFORE_RUN.md`, `straight_cube_rule.py`,
`straight_cube_tests.py`, `run_straight_cube_tests.sh`, `choose_turns.py`, tests), D51's `x_t18_variants.py`, the PR2 code it replays, and the decision page at `5495fa56`.
Labels: `FACT` (read or recomputed), `INFERENCE`, `PROPOSAL`.

## Verdict: NOT READY. The program and launcher are; the fixed readings are not.

The replay, the copies and the launcher look sound. But the readings can call a real effect of the crooked cube "in between" or even "the turn itself", and can call the test a success although the half turn did not improve. All of this can be repaired **on paper, before the run**: the needed numbers are already stored by every copy. No new
simulation code is needed for S1 to S3.

| | Severity | Finding |
|---|---|---|
| S1 | **HIGH** | **The mirrored copy is not a neutral control.** The twist has a direction. If it is a push plus a part from the crookedness, mirroring turns that part round and the two cancel. The reading then becomes C or B although the crooked cube is a cause |
| S2 | **HIGH** | **Reading A can come from the two quarter turns alone.** If both fall to 0.27 and the half turn stays at 1.44, the mean is 0.66: "A". Nearly all of the scored risk lies in half turns |
| S3 | **MEDIUM** | **The counter-check vetoes a true A in about one third of cases**, and the stated chances leave it out. The small turn was picked for being small, so it is expected to rise |
| S4 | **MEDIUM** | The pad-force check cannot fail: the gripper's force limit sets the force, not the cube |
| S5 | **MEDIUM** | One copy that crashes blocks everything: the launcher stops, and each new start repeats the same crash. The page's rule "the reserve turn takes its place" is then out of reach |
| S6 | **MEDIUM** | A better turn is missing from the table without a word: PR2 s28160 t8, half turn, 1.56 degrees, crooked 0.69. The table was cut at 0.70 |
| S7 | LOW | The launcher does not check the user's yes; it is only a comment. The decision page (question 2) still asks about C5 and X4. **A yes to that question does not cover this test** |
| S8 | LOW | The page does not say what holds if the counter-check itself does not count (the code then says "A, without the counter-check") |

## 1. Do the turns answer the question?

**What regression to the mean is here.** `FACT`: the same state always gives the same value, so repeating brings no fall. `INFERENCE`: a large value was picked because several things came together. An edit by a degree changes the state. Either the turn is then "drawn anew" (chaotic picture), or the other things stay and only the
crooked part changes (additive picture). Only the first gives regression to the mean.

**How much of a fall would it be?** With the average line of the records: the three turns now have 1.32 on average; their kind at the same crookedness has 0.81; straight cubes 0.38. So **0.51 of a fall of 0.94, a bit more than half, would only be the end of having picked large ones.** The page's row C ("control minus straight is the most P could gain")
must therefore say mirrored or line value minus straight, not control.

**Do the copies catch it?**
- Unchanged: proves the replay, nothing about this.
- Zero: the edit with angle zero changes the state only by rounding (about 1e-16). It finds program errors.
- 1e-9 m: shows whether the simulator is chaotic at tiny changes. It cannot show what a change of one degree does.
- Mirrored: catches it **in the chaotic picture only**.

**Why the mirrored copy misleads in the other picture (S1).** `FACT` (arithmetic): let the crookedness make a share s of the twist and a push in the same direction the rest. Straight leaves (1 - s), mirrored |1 - 2s|. With the three recorded values:

| True share of the crooked cube | Straight | Mirrored | Fixed reading |
|---|---|---|---|
| 30 % | 0.93 | 0.53 | **B**: "the turn itself" |
| 40 % | 0.79 | 0.26 | **B** |
| 50 % | 0.66 | 0.00 | C |
| 70 % | 0.40 | 0.53 | C |
| 77 % or more | 0.30 or less | 0.71 or more | A |

- `INFERENCE`: this is not far-fetched. It is the project's own rule (tilt, crookedness, constant offset; D57's "dy = -0.55 - 1.53 y0"). Fitted to the other one-layer turns, with each turn keeping its own remainder, it predicts for s28156 t2 0.6 straight and **0.05 to 0.2 mirrored**; for the three together 0.69 to 0.82 straight and 0.57 to 0.65 mirrored:
  C, C or B, depending on the terms used.
- Turns picked for large twist **and** large crookedness are exactly those where push and crookedness point the same way. The choice makes the cancelling worse.
- s28152 t8 is a doubtful choice for a second reason: "straight in arm A" is not "in line with arm B". By the tilt rule, straightening **raises** its forced twist from 0.51 to 1.04, and mirroring to 2.50. The page names this limit only for t4.

`PROPOSAL`, reading only. Each copy already stores the twist as a vector in arm A's axes (`turn_rotvec_A_deg`). Per turn:
1. **Crooked part** = half the difference of the vectors unchanged and mirrored. **Push** = half their sum.
2. **Check of the picture:** the straight copy must lie near the push. If yes, the turn is additive, there is no regression to the mean, and the fall is real. If no, the turn is drawn anew, and one turn proves nothing.
3. Compare the straight value with the root mean square of unchanged and mirrored, not with the mirrored value alone. In the additive picture this difference comes only from the crooked part, whatever its direction.

**Quarter and half turns (S2).** `FACT`: of the 38 % (Rayleigh), quarter turns alone give 2 %, half turns alone 37 %. Two of the three chosen turns are quarter turns of the same kind (R', side +x). `PROPOSAL`: read the half turn on its own; no A unless it falls as well. Add s28160 t8 (S6; ends at 259 s, about 0.9 to 1.6 h, same checkout) in place
of s28152 t8 or beside it. With the vector reading a turn needs less crookedness to be useful, so C5's own turn (133 s) is a third half turn at low cost.

## 2. The readings and their stated chances

- `FACT`: `straight_cube_rule.py` gives exactly one reading for every pair of values; `together` covers missing turns. No gap except S8. The numbers cannot be bent after the run, as long as page and code stay as they are.
- **A one-sided rule:** straight at 1.00 or more is B even if the mirrored value is far higher (1.05 against 2.0). "The twist stays" would be wrong there.
- `FACT`: 0.3, 9 and 0.4 % are reproduced under the page's own assumptions (mine: 0.3, 8.8, 0.4). They leave out two things:

| If this is true | A / B / C as stated | with the counter-check |
|---|---|---|
| crooked cube is the main cause, mirrored keeps the recorded value | 93 / 0.4 / 6 % | **62** / 0.4 / 38 % |
| crookedness as strong as in the average line | 51 / 3 / 46 % | **34** / 3 / 63 % |
| the turn itself, value stays | 0.3 / 94 / 6 % | the same |
| the turn itself, value falls to its mean | 9 / **34** / 57 % | 4 / 34 / 62 % |

- The page gives only "wrong 9 %" for the last row. B comes out in one third of cases there. In two of the four worlds the likeliest answer after 2.5 to 4.4 hours is "in between".
- **S3:** the small turn has 0.30; half turns with a straight cube have 0.59 with a scatter of 0.50. A rise by more than 0.5 is then expected in 34 % of cases without anything being wrong. `PROPOSAL`: compare its straight copy with its mirrored copy, or only report it.
- "0.4 %" for a wrong B holds only in the chaotic picture. In the additive one B is certain for shares from 30 to 40 % (S1).

## 3. The edit and the grip

- **S4.** `FACT`: arm A's fingers are pressed by an actuator with a force limit (`set_grip`, `turn.py`). Over all 105 turns the sum of both pads is 39.83 N with a spread of 0.06. During the whole phase before the five turns it does not change by 0.01 N. A limit of 1.0 N is 17 spreads: it will pass after any edit that does not lose the cube. It should stay as a
  test for a lost grip, but it does not show that the grip is **undisturbed**.
- **The waiting time is long enough** (`INFERENCE` from records): after arm A closes, the force is within 1 N of its end value about 0.4 s later. The wait is 2.0 to 2.5 s.
- "The friction history does not come back" does not worry me: the simulator keeps no friction memory beyond positions, speeds and the solver's start values.
- `PROPOSAL`: add two checks from stored data: the cube's crookedness changes by less than 0.02 degrees in the last 0.5 s before the turn (`core_R` is stored), and the unchanged copy's position of the fingers (`apA_mm`) is met within a stated limit. The place of the cube in the grip is **not** stored for the copies.
- The limit of 1.0 mm for the pads instead of D51's 0.5 is reasonable; the reason is stated and right (0.35 to 0.53 mm before any edit).

## 4. Will the unchanged turn repeat exactly?

`INFERENCE`: very probably. The replay does not start from a saved state. It repeats the tour **from its beginning** with its own seed, plan and code. `FACT`: 448 code files and 51 inputs equal PR2's, and so do the versions of Python, NumPy, SciPy and MuJoCo (dry run today). An earlier replay of a whole tour was bit-identical. The comparison
with the record is made before the first copy; if it fails, no copy is made. Not proven for s28156 and s28152 until they run, nor that `os.fork` leaves the original untouched; the control covers both.

## 5. Launcher

Read in full; the author's tests (stand-ins only) run by me: 11 passed. Dry run with `--straight`: **READY**; it wrote nothing.

| Point | Result |
|---|---|
| One job at a time | yes: lock file, foreground, one after another; while a copy computes the original waits |
| Our own runs | refused before **every** job. Not watched **during** a job: nobody may start another one by hand meanwhile |
| The user's other project | recognised today (5 processes), named, left alone |
| Memory | 5000 MB before every job, again in the program; no limit during a job. Up to 1.9 GB is an estimate |
| Main tree and records | only read. Outputs go to `out/` of the worktree `g4-pr2-rca`, not committed: copy or commit them after the run |
| Ctrl-C | right by reading: the background program would ignore Ctrl-C itself, but the script sends it and its copy a stop signal and waits. Not tried |
| Resume | finished jobs are skipped, an interrupted one starts again |
| **S5** | `finish` returns 1 if any copy failed; the launcher then stops without a mark. The simulator is deterministic, so the next start fails in the same place. `PROPOSAL`: if the unchanged copy was bit-identical, mark the job as done; the reading already rejects a broken copy. Stop only if the unchanged copy failed |
| **S7** | `PROPOSAL`: ask for the row number of the user's yes, as `run_stage0.sh --approval` does |

Time: 757 simulated seconds at 12 to 21 s each are 2.5 to 4.4 h. Right.

## 6. What would each result justify?

| Result | Really shown | Not shown |
|---|---|---|
| **A** | in these three turns a straight cube twists less. Mainly for quarter turns R' on side +x, unless the half turn falls too | that pressing makes a cube straight; that the risk falls; that way II is better. It gives way II's repair a **reason to be tried** |
| **B, as fixed now** | too little: it can also come from a crooked cube with a share of 30 to 40 % (S1). It must not be read as "way II loses its only repair" | that the half turn itself is the cause |
| **B, with the vector reading** and half turns read alone | pressing has no good reason in these turns. This speaks against way II as far as way II rests on pressing; its other parts (joint ranges, speed) are untouched | anything about way I's chance, still about one in two for the twist |
| **C** | nothing for or against. Likely (see section 2) | - |

- No result changes the odds of way I. The decision page (`5495fa56`) says "for way I, or for stopping" beside a high value; "against pressing" is all that a high value shows.
- One or two half turns from PR2 are a direction, not a rate.

## What I would want before the run

1. The vector reading, and the half turn read on its own (S1, S2). 2. The counter-check changed or only reported (S3), and the chances stated again. 3. The launcher's handling of a broken copy (S5). 4. A decision on s28160 t8 (S6). 5. A question to the user that names this test (S7).

Points 1 and 2 must be fixed in writing **before** any result exists. After that: ready after the user's yes.

## Not checked

A real replay, `os.fork` with the simulator, Ctrl-C on a real run, memory during a copy, time beside the other project. My two pictures (drawn anew, additive) are simplified; the truth may lie between. The predictions for the copies rest on a rule that explains less than half of the twist. My calculations for this page are not committed (only this file
was asked for); the additive table follows from the formula given.

---

# Closing check of the second version (`8195d7ae`), 2026-12-24

Read: the page, `straight_cube_rule.py`, `straight_cube_tests.py`, the launcher, `choose_turns.py`, the tests. Own calculation from the PR2 records, sharing no code with the author. Tests with stand-ins run by me: 20 passed. Dry run: READY. No simulation.

## Verdict: NOT YET. Two corrections on paper, then ready after the user's yes.

The program, the copies, the turns and the launcher are ready; everything needed is stored by the copies. Only the **reading** still has two faults (N1, N2). Both can be corrected in a few lines and must stand in writing before the first start. I see no need for another full review after that.

| | Severity | Finding |
|---|---|---|
| N1 | **HIGH** | **Letter B is given a meaning it does not have.** The page says for a share up to 0.30: "no good reason" for pressing, way II "loses the reason". But a share of 0.30 would lower the risk about as much as one could wish: from 38 to 9 %, or from 58 to 23 % |
| N2 | **MEDIUM** | **If the effect is not a straight line, B can come out although the straight cube does not twist at all.** The straight copy itself is never compared with the record |
| N3 | LOW | The approval row: an honest yes can be refused, and a "no" can be accepted (section 5) |
| N4 | LOW | After a killed copy the reading is printed **before** the second try. The page should say that only the reading after the last try counts |
| N5 | LOW | If the "zero" copy crashes, its check is silently skipped |

## 1. S1 to S8

| | State |
|---|---|
| S1 | **closed** for effects on a straight line; open for others (N2) |
| S2, S3, S4, S5, S6, S8 | **closed** |
| S7 | closed in the launcher, with N3 |

**The share.** `FACT`, own estimator: without bias for shares from 0 to 1. The 95 % range misses the true share in 4.7 to 5.3 %. It stays honest when something is missing:

| Missing | Mean at a true share of 0.50 | Range, each side | Misses |
|---|---|---|---|
| nothing | 0.50 | 0.24 | 5.0 % |
| one copy of one turn | 0.50 | 0.29 | 5.0 % |
| one copy in every turn | 0.50 | 0.37 | 5.0 % |
| one whole turn | 0.50 | 0.29 | 4.9 % |

**Leaving the unchanged turn out of the fit: I agree.** My proposal (half the difference of unchanged and mirrored) was wrong in the author's case: 0.53 instead of 0.33, recalculated. If the remainder of the picked turn stays after an edit, leaving it out costs only precision, no correctness.

**N2.** `FACT` (calculated, scatter 0.05 to 0.2): if the twist depends on the **size** of the crookedness and not on its direction, straightening removes 100 %, but the fitted share is -0.4 to -0.5 and the reading is **B in every try**. The range does become wider (0.2), as the page says, but it does not prevent the wrong letter. `INFERENCE`: this shape
is not far-fetched; the average line of the records is written in just that size. `PROPOSAL`: next to the share, always report the straight copy's own twist against the record; and give no B if the straight copy keeps less than half of the recorded size. Letter A already has the same kind of guard.

## 2. Can four half turns carry the decision?

`FACT`: they are all PR2 half turns above 1.2 degrees; the next one has 0.57. The limit of 1.2 therefore decided nothing. They come from three tours and one program version.

What a share is worth (`INFERENCE`; the mean square of all half turns falls by the share, pressing makes the cube perfectly straight and does no harm; 20 clean tours, one-layer turns):

| Share | Rayleigh | Weibull |
|---|---|---|
| 0 | 38 % | 58 % |
| 0.10 | 26 % | 46 % |
| 0.15 | 21 % | 40 % |
| 0.20 | 16 % | 34 % |
| 0.24 | 13 % | 29 % |
| **0.30** | **9 %** | **23 %** |
| 0.50 | 2 % | 7 % |
| 0.70 | 2 % | 3 % |

- **Smallest share that would justify trying repair P: about 0.15 to 0.25** (it halves the risk).
- **Largest share that would rule it out: about 0.10**, and only if the **upper end** of the range lies there.
- **The page does not say this.** Its border of 0.30 is right for the words "mostly the turn itself", but wrong for the decision. The tail is steep, so a small share is enough.
- **What the four turns can do:** they can give a reason to try P. They can hardly rule it out: with the worst scatter the upper end is 0.24 above the estimate, so not even a measured 0 would do. With a scatter of 0.1 (range 0.06) a share of 0.04 or less would.

`PROPOSAL`: keep the letters as words, but take the decision from the range: upper end at 0.10 or below: no reason for P. Lower end at 0.15 or above: a reason to try P. Otherwise: open. Change row B of the table in section 6 accordingly.

## 3. The stated chances

Reproduced with my own code (20,000 tries each; 200,000 for the first row):

| | Page | Mine |
|---|---|---|
| share 0 or 1, opposite letter | 0 in 1,500 | 0 in 200,000 at share 0; one in 200,000 at share 1 |
| range, scatter 0.4 / 0.1 | 0.24 / 0.06 | 0.24 / 0.06 |
| two letters at share 0 / 1 | 31 / 36 % | 34 / 33 % |
| share 0.5, scatter 0.4: B or C / C / all three / C or A | 48 / 22 / 18 / 12 | 47 / 24 / 17 / 12 |

All hold only for effects on a straight line.

## 4. "Has the cube come to rest"

`FACT`: it can fail; the limit is 0.02 degrees more than in the unchanged turn, over the last 0.5 s. In the records the cube is really at rest there: it moves by at most 0.0023 mm. Together with "at most 0.2 degrees from the position it was set to" it catches what matters most: a grip that turns the cube back.
Not caught: a cube that has **shifted** sideways in the grip. The place of the cube is not among the stored values of the copies. `PROPOSAL`: name this as a limit; `grip.npz` could also keep the three columns for it (columns 7 to 9 of the trace).

## 5. Restart and approval

- **Crash:** closed. By reading and by the tests: a crashed copy is left out, the job is done, the others go on. Only a failed unchanged turn stops the test.
- **The row.** The launcher reads the file `C:\dev\Rubiknetic\docs\DECISION_LOG.md` in the **main tree** as it lies there, committed or not. It wants one line that begins with `| P-NNN |` and contains "straight-cube test". `FACT`: no row contains these words today.
- **An honest yes is refused if** the row stands only on a branch, or if it says "straight cube test" without the hyphen. **A row that should not count is accepted** if it only contains the words, such as "the straight-cube test is not approved".
- `PROPOSAL`: write into the page: which file, main tree, and the exact text of a row to copy; and let the launcher also ask for "APPROVED" in the same row. The dry run should check the row as well: it says READY today without one.

## 6. The question for the user

Clear and nearly complete. It names the turns, says that the cube is set **by hand**, only to find a cause and never in a run that counts, and gives the hours. The time is right (999 simulated seconds, 3.3 to 5.8 h). Three additions would help:
1. **One yes or two?** The question includes "beside your other project", and the text below says that this needs its own yes. Say that this yes covers both (P-201 (3)), or ask twice.
2. **What it can bring:** a share, not a yes or no; it may stay open; it does not choose between the ways.
3. **What happens without an answer:** nothing runs, and the choice rests on what is known today.

## Not checked

As before: a real replay, `os.fork` with the simulator, Ctrl-C on a real run, memory, time beside the other project. The table in section 2 is an estimate with strong assumptions, good for the size of the border, not for its second digit. My calculation is not committed.

---

# Confirmation of the third version (`8260e6e2`), 2026-12-24: READY to run after the user's yes

1. **Ranges:** as I meant them. `FACT`, own calculation (20,000 tries): B at a true share of 0 in 89 / 35 / 10 % for a scatter of 0.1 / 0.2 / 0.4 (page: 90 / 38 / 10). A at a share of 0.10: at most 0.3 % (page: 0.1).
2. **Effect of size only:** if it makes up the whole twist, never B any more (0 %; before: always). At 0.30 of the twist: B in 0 / 1 / 4 %. On the border, 0.15: 47 / 32 / 10 %, as the page says. N2 is closed.
3. **The row:** checked on a copy of the log outside the main tree. The filled row is accepted. Refused: no row, the same row twice, "not approved" in the words, another status, an open date, a row for C5 and X4 only.
4. **The question:** right and complete.
5. **One sentence to correct, does not hold up the run:** letter A "the risk would fall **at least** from 38 to 21 or from 58 to 40 %" should say "**could at best**". The figure assumes a perfectly straight cube; pressing reaches about three quarters of that (`REVIEW_REPAIR_DESIGN_2026-12-24.md`, sections 3 and 6). A share of 0.15 is therefore the lowest border for "a reason to try", not a promise.

The author's 21 tests with stand-ins passed. Still not tried: a real replay, `os.fork` with the simulator, Ctrl-C on a real run.

---

# Check of the repair after the first start (`e9c6f253..96befe84`), 2026-12-24: READY

This is the second reader's check that P-231 asks for. I opened no output of the first start. No MuJoCo. Compared part by part, and D51's `finish` run in a folder of my own with the repaired wrapper and a made-up result that holds a real `Observation` of the PR2 program.

**1. Would every copy be saved now?** Yes, as far as it can be known without a run.
- All five turns, one edited copy and the unchanged turn each: saved, read back, complete. The new writer also took number keys, NaN, bytes, functions, arrays of objects and an object that contains itself.
- Line by line through `finish`: everything before the failing line 548 ran to its end in the first start for two real copies, because `rows.npz` is written after it (`INFERENCE` from P-230 and the page). After line 548 come only the pad forces (now inside the same guard), the reading back of the files, and the end of the copy.
- The unchanged turn has one step more, the comparison with the record. It runs **before** the saving and was used in earlier replays; it has not run here. If it fails: exit 7, nothing further starts. That is why the quarter turn first is right: about half an hour at stake instead of more.

**2. What changed?** Compared by structure: the turns, copies, factors, all limits, the edits, `grip`, `place`, `creep`, `read_turn`, `reading` and `analyse` are the same; `straight_cube_rule.py` and D51's file are the same to the byte. Changed: `extend` (writer, guard), `dry`, `outcome`, `main`; the rest is new code for saving and checking.
One small inaccuracy on the page: whole numbers from NumPy and truth values are now written as `5` and `true` instead of `5.0` and `1.0`. No limit and no reading uses them.

**3. Can the check show or use a value?** No. It prints names of files and fields and the type of an error, and throws the reading away. It also does not say whether a turn counts. A stop comes only from missing, unreadable or not finite data. The order is fixed in the launcher, the reading is printed once at the end. As before, somebody who opens the files by hand could look; nothing in the program prevents that.

**4. Stop, sleep, second start.** Right by reading: finished turns are skipped; what an unfinished try left is renamed before the turn starts, also its log. The reading knows only the exact folder names, so the old folder is never mixed in; until s28156 t4 begins, it lies there without a summary of the unchanged turn and counts as "not run". P-219 is refused, P-231 is accepted.

**Not checked:** a real copy saved to the end, memory at the end, Ctrl-C in a real run. The author's 51 tests were not run by me.
