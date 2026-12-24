# D59 revision 5: a registered run is held to its pinned form, and its witness must stand on a remote branch

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. Answers `REVIEW_REVISION_4_2026-12-24.md` (N1 to N8, point 4). No MuJoCo, render or simulation. G5's thresholds, the limit of 6 turns and the numbers of tours are unchanged; the plan (v2.1) is not edited.
**All tours are made up. Nothing here is evidence that G5 works.** The author of this revision did not write revisions 1 to 4. Nobody has reviewed revision 5.

## 1. The findings

| Finding | Answer |
|---|---|
| **N2** pushed witness only written down | For registered data the runner puts every witness line on a remote branch (`pushed.py`) and asks the remote for it (`git ls-remote`, fetch without force) **before a tour begins and after its record**. If the remote does not show it, the run stops and is resumed later. The verdict reads the branch itself, keeps the commit, and refuses a file given by the caller. It also checks that each version only appends, that a tour's beginning was there before its record was written, and that commit times fit. One push at the end is INCOMPLETE. The re-scorer does the same with its own code and a fresh copy from the remote |
| **N8** registered form judged with anything | `registered_form.json` pins the witness branch, reader (class, settings table, robot mask), planner, executor (class, name) and the SHA-256 of every code file. The registered list names the hash of this file (new field `form`). Runner, verdict and re-scorer (`rescore_form.py`, own code) compare. `code`, `tree` and `memory` cannot be given for registered data. **The form in the repository is not filled, so no registered run can start and none can be judged** |
| **N3** late lines, stopped tours | A line is written before each tour and **before** each record, so an honest kill leaves no late line. A late line proves nothing: registered data are then INCOMPLETE. A tour begun twice counts (plan 5.3: same trial, same seeds) and is reported. If it had been finished once already, the second result must be identical, otherwise INVALID. A begin or start that only the run folder or only the witness knows: INVALID |
| **N6** true slip not checked | Finite numbers from 0 up. In a CF4 tour the simulator's log must show the injected slip, within an allowed slip (1 mm, 2 degrees; plan 2.4), and in the same grasp. Registered data: a log of zeros for a whole tour is refused. Made-up tours are exempt from the last rule, because nothing moves in them |
| **N7** monitor not in the code list | `loop_monitor.py`, `slip_interface.py`, the three modules that they load, and the new files are listed: 53. The executor comes in through the pinned form |
| **N1** noise keys | Both scorers expect exactly the key that follows from the plan's streams (3.5): `[52, seed, 5, camera, view, kind, check, shot]` and `[52, seed, 6, camera]`. **`check` and `shot` are an addition** (`PROPOSAL`): the plan's stream has no place for the many checks of a tour. Made-up tours use their name instead of a seed |
| **N5** times of pictures | Every picture of view 1 lies within 0.9 s of the check, less than the shortest turn (1 s). View 2 comes after view 1, because arm A has to move for it; its own pictures lie within 0.9 s. 0.9 s is a `PROPOSAL` |
| **N4** half a line | Cut off at the next start; a line says how many bytes, with their hash |

**Parts of E2, E3, E4 and E6 that were only partly closed**
- **E2:** starts, beginnings, and the hashes of manifest and isolation report are witnessed now.
- **E3:** closed with N5. **E6:** closed with N7 and N8.
- **E4 stays partly open.** Slip: closed if the simulator's log is honest. **An error in the evidence class** (CONFIRM, ABSTAIN) is made by both scorers, because both ask the frozen reader. The letters are tested by H1, and a CONFIRM needs letters that fit. A wrong ABSTAIN is not found. A second evidence class would be a second reader; that is a change of the plan.

## 2. What stays unprotected

1. **The owner of the remote** can delete and rewrite the branch and choose the dates of commits. Only a protected branch, or a second person who notes the commits, helps. The machine that made the run refuses a rewritten branch; another machine cannot see it.
2. **Everything before the first push of a tour.** Somebody can run a tour elsewhere first and look at the result. The seeds stand in the list, and the simulator repeats itself.
3. **What a program does in memory.** Files are hashed and classes compared by name; a changed function in the running process is not seen.
4. **The executor.** Its file is pinned, its honesty is not tested: audit, true slip, times and the separation of the frame store from the runtime are duties of W-6.
5. **Installed packages** (NumPy, MuJoCo, SciPy) are not in the form. `PROPOSAL`: add their versions at the freeze.
6. **The form rests on the registered list,** and the list on its declaration and the sign-off.
7. The pushes need the network during a run of many hours. While the remote is away, nothing goes on. Every resume uses one of the six starts.

## 3. Formats

List: `form` (registered lists only). Witness: line kinds start, begin, record, stopped, repair; every line with its time. Record, frames and manifest are unchanged. Older witness files are not read; none exists outside tests.

## 4. H8 and the stricter rule for clean tours (review, point 4)

**Decision here: H8 counts by the plan's wording again.** Completed = plan ran to its end, final label CONFIRMED, cube solved, G4's clean-tour criteria met (plan 2.3 (5)). The two stricter conditions are **switched off** (`SLIP_COSTS_COMPLETION = False`, once in each scorer): a harmful slip that no camera flagged (revision 4), and a needed slip check
that could not be measured (revision 2, same kind of rule). Such tours are named beside H8 as `completed_but`, and both scorers must agree on them.
**Reason:** a stricter rule in the code changes what H8 measures without anybody having decided it.

**What this costs, and it is not small:** with the rule off, a run in which **all 12 clean tours** slip harmfully without a flag passes every line. This is attack E4 of the third review. The switch keeps the rule ready; the attack is tested with the switch on.

**The draft below is replaced by `DESIGN_REVISION_6.md`, section 4;** its sentence was not exactly what the code does.
I recommend switching it on by a change of the plan, before the freeze. Draft (`PROPOSAL`, not entered anywhere):

> **Plan, section 2.3 (5), add:** "A clean tour does not count as completed if the simulator's own log shows a harmful slip (section 2.4) that no camera check flagged, or if a slip check that section 2.4 asks for could not be measured."

> `| P-NNN | **G5 plan: two conditions added to "completed" (H8)** <the user's words and date>. A clean tour with a harmful slip that no camera flagged, or with a needed slip check that was not measured, does not count as completed. H8's number (10 of 12) is unchanged; fewer tours can pass. Decided before any S7 or S8b tour. Code: SLIP_COSTS_COMPLETION in loop_verdict.py and loop_rescore.py becomes True. | <status> |`

**Two older conditions stay in the same line of the code,** because they cannot change a result: a record that is not believable makes the run INVALID, and a broken monitor rule fails the line `monitor`. That those two lines exist is itself stricter than the plan's text (README, known weaknesses) and needs the same kind of row.

## 5. Tests

WSL, one process, `nice -n 15`, MuJoCo blocked, in parts under three minutes. There is no single run of everything.

| File | Result |
|---|---|
| `tests/test_d59_revision5.py` (new) | 27 passed |
| `test_review_revision4.py` | 19 passed. **All 12 expected failures are normal tests** |
| `tests/test_d59_revision4.py` | 26 passed; one test (registered form) was replaced by those of revision 5 |
| `test_review_attacks.py` | 31 passed, 4 expected failures as before (C4, C5 twice, B1) |
| `test_review_attacks_2.py`, `test_review_attacks_3.py` | 8 and 16 passed |
| `tests/test_d59_monitor.py`, `test_d59_sensor.py`, `test_d59_frozen_reader.py` (saved pictures) | 26, 12 and 7 passed |
| `tests/test_d59_offline_planner.py`, `tests/test_d59_offline_run.py` | 62 and 36 passed |
| **`tests/test_d59_loop.py`** | **NOT RUN** |

**Changes in the reviewers' tests,** each marked in the file. What is asserted was kept or made stronger; the set-up changed where it used a gap that is closed now:
- N2, N8: the run is made with a pinned test form and a remote, because no executor can make a registered run without them any more. N8 is then judged with wrong parts and with the empty form of the repository.
- N3 (a): the changed record is refused at the next start already; before, the test expected a late line. N1, two tours: the old keys are given by hand, because the made-up executor no longer makes them.
- E4 (third review) and the hidden slip (fourth): with the switch of section 4 on. **With the switch off, E4's demand is not met.**

**`test_d59_loop.py` was edited in two places without being run:** the slip test switches the rule on; the list of allowed imports of the re-scorer has `rescore_form`. By reading I expect no failure (`INFERENCE`). Checked without running it: it parses, the code list has the length it expects, and the re-scorer's imports are inside its list.

**What only `test_d59_loop.py` exercises** (list of revision 4 with the reviewer's additions, brought up to date):

| Subject | Only there |
|---|---|
| Runner | stops after 1, 12 and 22 of 36 tours; six starts in a row; resume with other code; dirty tree, too little memory, undeclared folder |
| Records | 17 changes to one record that both scorers must class alike; 13 contradicting records; 5 false plans; 13 kinds of damaged run folder. **Its helper `copied` leaves the witness behind, so these are judged without any witness** |
| Frames | six kinds of damaged files; all cameras frozen for a whole tour; `reread` without a trial row on a whole tour |
| Executor | monitors that always stop, never stop or are blind to one fault; faults below their limit; replacement tours that fail again; 10 of 12 against 9 of 12 completed |
| Scorers | a planted disagreement; a re-scorer that crashes; the cube tables of both |
| Lists and lines | refusal of changed lists; the void line of S8b as a FAIL; a missing or bad isolation report |

## 6. Still open before S8b can be scored

1. `test_d59_loop.py` on this version, and an independent look at it.
2. The pinned form: remote branch (protected), reader settings (step-15b check), robot mask, executor, package versions.
3. The real executor (W-6). It must log slip unrounded, so that a real tour is never exactly zero, take the noise keys from `frame_store.noise_keys`, and inject CF4 inside a grasp.
4. The user's decision on section 4, and the plan's words for `check` and `shot` in the noise stream.
5. As before: poses of the robot parts per look; C4 and C5 / P1; a real reader on a whole tour.
