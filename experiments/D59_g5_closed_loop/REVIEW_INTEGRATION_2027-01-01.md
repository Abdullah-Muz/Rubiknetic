# Independent reading of G5's joined state (`g5-integration`, `cde47f4a`)

2027-01-01. DEVELOPMENT; UNSCORED; nothing of G5 is in force or switched on. Read: the state page, the integration page, `sealed.py`, `robot_tour.py`, `tour_worker.py`, `loop_runner.py`, `witness.py`, `pushed.py`, both judges, D63's `keep.py`, `pause.py`, `paused_aim_check.py`. RAN = tried with the stand-ins in a Linux copy, MuJoCo blocked, no planner and no compiler of G4, no scored plan. READ = read only. The reader (an AI assistant) had written none of it. **No answer of the user is claimed.**

**Word: may stand as the joined state after the repairs of this branch.** Seven faults, six of them repaired here with tests, one is a duty for the executor. None lies in a file of G4, in a threshold or in a rule of the draft.

## 1. Faults, by weight

| | Fault | How found | Now |
|---|---|---|---|
| **R1** | **Five commits of `g5-perception-kickoff` were missing,** though the integration page said "in, merged" and "nothing of G5 is missing" (`f911a250` to `dc15de8f`). They hold the second look at plan v3: two points of the slip test in §2.4 (what a missed measurement means; what happens if the table of the usual slide may not be used), the new wording of questions 5 and 6, and the user's choice of way 1 for the blind test. **The user would have been asked the old questions 5 and 6.** | RAN: `git rev-list HEAD..origin/<branch>` for every `g5-*` branch | merged, no conflict. Left out now are only the eight commits that the page names and gives reasons for |
| **R2** | **Start again too soon, and the run is dead.** The runner is killed, its worker still saves what the tour had done (3 to 8 s), and the same command is given at once. The new start wrote half a folder into the witness; when the old worker was done, the folder no longer fitted the line. From then on every start was refused and the verdict was INVALID. In S8b there is no second run. | RAN | the worker holds a lock as long as it lives; a start waits for it up to 30 s and is then refused without using a start. A worker whose runner is gone before it begins flies nothing |
| **R3** | **Grip and seed of the flown tour were compared by nobody.** A record flown with the two-layer grip, or with another seed than the list names, passed both judges. | RAN: every field of a robot's record changed or taken away, about 400 changes | both judges compare them: INVALID |
| **R4** | **"The camera stopped the tour" was not compared with the robot's own record.** If all planned turns were done, a tour could count as caught although the robot had flown on to the end of its list. | RAN on a changed record | both judges: INVALID, except at the last look, where nothing is left to stop |
| **R5** | **A path of somebody's computer could go into the public witness.** The line of an interruption took over the text of the error, and a full disk names the file with its whole path. | RAN | paths are cut down to the last name, in the reason and in what could not be saved |
| **R6** | **`sealed.py` refused less than it promised:** cutting a file to nothing (`os.truncate`), changing rights and times, sending a UDP packet and asking for an address went through. After the death of the runner the sealed process went on working for nobody. | RAN | refused; it ends with the runner |
| **R7** | **Which channel stopped the robot is not checked.** The reason and the state in the robot's own stop can be changed freely, and both judges stay silent. So a stop by the robot's drop check could count as "caught by the camera". | RAN | **Closed the same evening** in runner and both judges (`WHO_STOPPED_2027-01-01.md`, `g5-integration-2`), as far as stand-ins can show it. Before: **open, for W-6:** the executor has to write a reason that the judges can compare with `end.channel`. It cannot be tested before the monitor is in the robot's tour (I3) |

Tests: `tests/test_review_integration.py` (22). Against the programs of `cde47f4a` they fail: see section 6.

## 2. Sealing: can reader or planner learn the hidden turns?

Tried from inside the sealed process (RAN): opening the plan, the record, the frames, the list and a broken try; listing the folders and `/proc`; the command line of the runner; the environment; its own arguments; the local variables of its callers; NumPy and SQLite; a folder opened as a number. **No content of a hidden file came out.** Process list and arguments show nothing: the job goes over a pipe. Error texts of the sealed process go to the runner only.

**What does come out, and cannot be refused:**
- **Size and time of a hidden file** (`os.stat` tells Python's guard nothing). The names of the hidden folders stand in the job that the process reads. The plan files of six made-up scrambles had six different sizes (25,064 to 39,888 bytes). Who knows the sizes of all plans could tell the scramble. That needs intent; the guard is against mistakes. It now stands in `sealed.py`.
- a C library that opens files itself (already named there).

## 3. Judges

- **Angles missing, wrong, from another table, known too late:** all refused by both (RAN, their tests and mine). A registered tour without a robot's record is never good.
- **Record of another tour:** hidden turns, plan, reading, solver, turns and steps are compared; grip and seed since today (R3).
- **A plan changed after its witness line:** refused, and in a registered run also if the local witness is changed with it (RAN).
- **Changed without a word from either judge, and without weight:** simulated and wall time of a pause, its ticket, the hash of the state at the pause, `steps_after`. That nothing moved during a pause rests on D63's own comparison inside the tour (`NotStill`); the judges do not repeat it. `PROPOSAL`: compare `steps_before` with `steps_after` in both judges when W-6 is built.
- The second judge looks at the name of the tour program only, not at its hash. The first one does; then the judges disagree, which is no pass.

## 4. Runner

Killed, killed twice, ended by Ctrl-C, no memory, full disk while parts are saved, a pause while arm B holds the cube, a used pause: as the page says (RAN, their tests). After R2 I found no way in which a tour is lost without a line. What stays:
- **If the disk is full, the line in the witness cannot be written either.** The next start adds it, marked late (READ). A late line proves nothing about its tour; the page says so.
- **Limit of a pause** (I6 of the page): no value set; it has to be longer than pictures, plan, compiling and five minutes of network. Without it a failure of the network counts as a tour that stopped by itself.

## 5. Joining, blind test, state page

- All `g5-*` branches: in, but for the eight commits named by the page (six on G4 and G6, two on the straight-cube test) (RAN).
- **Blind test of the slide: not run, and no scored record opened** (READ: the only stored run is the trial on round 4, as P-309 says). Nine files have the hashes of P-309 (RAN). **But one of the three program folders that P-309 pins differs here:** `src/rubiknetic/perception` is `137d9d23`, not `8f6315be`. Only comments in `slip.py` changed. So the test has to be run **from `0ca55ca9`**, as the row says, not from this branch. Said on the integration page now.
- **State page: fair, and its sum is right** (139 to 183 h, added again). Corrected or added there:
  - the trial of the measurement for carries (W-21: about 400 pictures, 8 minutes, program missing) was not in the list; it came back with R1;
  - **the exact words for the proof tour are out of date:** the run card says "it may run before G4 is frozen" and "if you choose way II for G4 later". G4 has been frozen since 2027-01-01. The words have to be renewed before anybody asks;
  - the hours for S7 and S8b rest on the computing time of round 4. By the clock round 4 took a fifth longer (23.7 instead of 19.7 h; the laptop slept).
- **One thing to settle before the questions are asked** (READ): on 2026-12-22 the coordinator, not the user, answered "if slip detection fails, G5 stays open and the claim is not narrowed" (v3, line 13 (b)). §2.4 point 5 and question 5 now say that the claim **is** narrowed if the table of the usual slide may not be used. These are two cases, but they meet when the blind test is missed; the draft should say which one counts then.

## 6. Tests

RAN in a Linux copy, `nice -n 19`, MuJoCo blocked, with the stand-in planner:

| Files | Result |
|---|---|
| `tests/test_review_integration.py` against the repaired programs | 22 passed |
| the same against the seven program files of `cde47f4a` | 20 failed; the two that pass are the good cases beside them |
| `tests/test_integration_g5.py` (65) with `tests/test_d59_revision4.py`, `7`, `9` (81) | all 146 passed, in three runs: in the first my copy lacked files of D18 and D22, and 12 tests could not start; they passed when the files were there |
| `test_d59_revision5.py`, `6`, `test_review_attacks_3.py`, `test_review_revision4.py`, in this order | 85 passed, 1 skipped, none failed; then my time limit of nine minutes cut the run off, so the last of them are not covered |
| `test_review_revision5.py`, `9`, D63's `test_integration_d63_keep.py` and `_pause.py` | 31 passed |
| `tests/test_g5_prereg_docs.py`, `test_perception_dev_seeds.py` (after R1) | 34 passed; one of them had waited for the words "Nobody has chosen", which the last of the missing commits had replaced. The test was changed, not the page |

Not run: whatever needs G4's planner (`test_d59_loop.py`, `test_d59_offline_*.py`, three files of D63), `test_review_attacks.py`, `_2`, `test_review_revision8.py`, D59's tests of monitor, sensor and reader, and the rest of D47's. No second reader has seen these repairs.
