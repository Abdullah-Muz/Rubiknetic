# Independent review of D59 revision 4 (`e9c6f253..69524514`)

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. The reviewer did not write this code. No MuJoCo, render or simulation; made-up tours only, and no picture with a held-out sensor value.
Cases: `test_review_revision4.py`. Nothing was repaired. "Both" means verdict and re-scorer.

**Verdict: E5 and E7 are closed; the format can hold S8b. Not ready for a scored run.** The pushed witness is written down, not enforced (N2), and data in the registered form are judged with any reader, executor and code hash (N8). No such run is possible today: `G5_FROZEN` is False and no registered list can be built.

| Finding | State |
|---|---|
| E5 sensor | **closed.** Left over: N1 |
| E7 calibration | **closed** |
| E1 old pictures | closed: reported by both |
| E2 witness | **open**: N2, N3, N4 |
| E3 times | closed for the check, not for the pictures: N5 |
| E4 shared reader | closed for slip if the simulator's log is honest: N6 |
| E6 code list | closed for reader and scorers, not for the monitor: N7 |

## Findings

| No. | Severity | Finding (`FACT` unless marked) | Repair (`PROPOSAL`) |
|---|---|---|---|
| **N2** | High before a scored run | "Registered data need the pushed copy" is only written. `judge(outside=…)` takes any file, also the one beside the registry; the author's own test passes exactly that file | read the witness from a named remote branch by git; refuse a path. Store the commit |
| **N8** | High before a scored run | A list in the registered form, run with the made-up executor and judged with the made-up reader and a code hash given by the caller, gives REPORTED with evidence "closed loop" | for registered data: `FrozenReaders` with the named settings only, no `code=`, a named executor |
| **N3** | Medium | (a) After a kill between record and witness line, the record can be changed; the next start then writes its line. `late` is reported and has no effect. (b) A tour stopped before its record begins again without a line in the witness. Only `begun_more_than_once` shows it, from files in the run folder | a line at the beginning of each tour as well; a late line is no witness |
| **N6** | Medium | The simulator's slip is not checked. A log that always says zero passes both, although the audit of the CF4 tour names 3 mm; so do NaN and negative numbers. E4's protection then does nothing, silently | numbers from 0 up; in CF4 the log must show the injected slip |
| **N7** | Medium | `loop_monitor.py` and `slip_interface.py`, which are to decide at runtime, are not in the code list. The import test starts from the list and cannot see it. `INFERENCE`: a monitor changed and committed between two starts would go unnoticed, because the commit may differ at a resume | add the monitor, and later the executor |
| **N1** | Medium | Noise keys are compared as text. `[7]` and `[7, 0]` give the same noise; a whole tour with one noise passes both. Two tours may share all noise and patterns; the made-up executor does this. The keys are not compared with the streams of plan §3.5 | expect the key that follows from seed, camera, view and check |
| **N5** | Low | Only the scene line is compared with the time of the check. Pictures 9 s younger pass both | compare every frame |
| **N4** | Low, no false pass | A kill in the middle of a witness line makes the whole run INVALID for good | cut half a line at the next start, and say so |

## The questions

**1. E5 and E7.** Refused by both: another level, no noise, one frame with another setting (author's tests, run again). My cases:
- A frame without `level`, `frame_key` or `pattern_key`: the store or the noise model refuses it, and the tour is void.
- Two calibration files swapped before the start: no start. Swapped afterwards: INVALID.
- A calibration changed for one tour only and put back: both refuse that tour, because the runtime logs what it loaded.
- I found no case in which runtime and scorers use different settings and both scorers accept it.

**2. What can still be changed unseen?**
- **Until the line is pushed:** everything, by whoever can write to the folder: record, frames, ledger and witness together.
- **After a real push:** record and frames are safe. `INFERENCE`, by reading: not covered are the lines about begun tours and starts, and the isolation report.
- **When it was pushed** is not checked, so one push at the end would look the same.
- **The verdict cannot tell** a pushed file from a local one (N2).

**4. "A clean tour with an unflagged harmful slip does not count as completed."** `FACT`: plan §2.3 (5) defines completed as: plan ran to its end, final label CONFIRMED, cube solved, G4's clean-tour criteria met. The new condition is not among them. H8 counts completed tours, so **this changes what H8 measures, though not its number.** It can only make a pass harder.
`INFERENCE`: it needs a new version of the plan and a row in the decision log before the freeze, as an open point that the user is told about. Under P-214 a recommendation may count as approved, but the row must exist. The same holds for the older conditions in the same line of the code (record, monitor rules, slip not measured) and for "no witness: INCOMPLETE". The other way would be to report such tours beside H8.

**5. The list of what only `test_d59_loop.py` exercises.** Read, not run. Nearly complete. Missing:
- `reread` called without a trial row on a whole tour;
- the refusal of changed lists with the two new fields present;
- the void line of S8b as a FAIL, and a missing or bad isolation report.

One thing it does **not** exercise, against the impression of the table: its helper `copied` leaves the witness file behind, so all its damaged and altered runs are judged without any witness.
By reading I also expect no failure. Two points could be checked without running it: the code list has the 50 entries it expects, and the re-scorer imports nothing outside its allowed set.

**6. New ways to a false pass.** N8, N2, N6 and N3, in this order. All need a wrong or careless operator or executor; I found none that a correct executor would hit by itself, except the shared noise of N1.

## Tests, exact counts

Mine: 7 passed, 12 strict expected failures (N1 two, N2 one, N3 two, N4 one, N5 one, N6 three, N7 one, N8 one). For each I looked at the cause of the failure. The author's `test_d59_revision4.py`: 26 of 27 passed; the one for the registered form was not run again (N2 and N8 use the same kind of run). One process at a time, `nice -n 15`.

## Not checked

`tests/test_d59_loop.py` (not run), the older attack files, `test_d59_offline_*`, sensor and monitor tests; the held-out sensor values; the real reader on a whole tour; the noise result file; the real executor, which does not exist.

---

# Closing check of revision 5 (`314fc22d..2831b573`), 2026-12-24

Same reviewer, same limits, nothing repaired. DEVELOPMENT; UNSCORED; NOT IN FORCE. New cases: `test_review_revision5.py`. `FACT` unless marked.

**Verdict: it may go into the G5 branch as development code. It is not ready for a registered run,** and none can start. What is missing stands at the end.

## 1. N1 to N8

**All eight are closed as they were reported.** My twelve cases pass. New cases, one or more for each: the noise of another tour, check or view (N1); one picture 1.2 s late (N5); a line damaged in the middle, which is not repaired (N4); every module that the monitor loads
(N7). For N2, N3 and N8 see below. N6: any number above zero satisfies the rule against a log of zeros; the page says that honesty is the executor's duty.
**The changed set-ups are fair.** They are marked, the demands were kept or made stronger, and the old set-ups cannot be made any more. One is weaker on purpose and says so: the hidden slip needs the switch of H8.

## 2. New findings

| No. | Severity | Finding | Repair (`PROPOSAL`) |
|---|---|---|---|
| **S1** | High before a registered run | The pinned address can be sent elsewhere by git's own settings (`insteadOf`). The program then takes a folder on this disk for the remote. The second scorer calls git with the same settings (`INFERENCE`, read) | call git without the user's and the system's settings, or compare the address that git really uses |
| **S4** | Medium | A stop can be used to choose, if the simulator does not repeat itself. (a) Stopped by hand after the tour was seen: it runs again; a different result is accepted. The plan allows the repeat (§5.3). (b) With the network cut after a tour, its record and its last local line can be taken away. The tour runs again with another result, and both scorers accept it. Only `restarted` shows either | a repeat must give the same result, checked by one more run at the end; or count a tour begun twice as not completed. The second needs the user |
| **S2** | Medium | One failed push stops the run at once and uses one of the six starts. Nothing is tried again. About 73 pushes are needed for 36 tours; if each fails with 5 %, the sixth failure comes in about one run of six (`INFERENCE`) | try again for some minutes before stopping |
| **S3** | Medium, no false pass | If the clock goes back by one second between two commits, the run stays INCOMPLETE for good. `INFERENCE`: possible after the laptop slept | allow the same 5 s as elsewhere |
| **S5** | Low | An ABSTAIN beside a KNOWN reading that equals the expected state is accepted, and no report counts it | report it |

## 3. The questions

**N2, the remote.** Down, too slow (120 s for each git command) or behind: the run **stops**. It does not wait and does not go on. Before a tour nothing is lost; after a tour the record is there and is pushed at the next start. A branch that was written again is refused. Choosing by a stop: S4.

**N8, the empty form.** True for S7 and S8b on every path that I found: runner, verdict and re-scorer refuse. **The offline test S6 does not use the form at all** (`offline_run.py`, `offline_verdict.py`; read, not run): it takes any reader. A pass is impossible there too while `G5_FROZEN` is False, but not because of the form.

**E4, a wrong ABSTAIN.** Not bad. If letters speak against the expected state, both scorers refuse it already. After a turn it cannot confirm anything, so the tour stops or checks again. Between turns an older belief stays; a fault hidden there ends as a missed fault or an unsolved cube, and the simulator's truth counts both. So it costs completed tours rather than giving a false pass (`INFERENCE`).
**Part of it can be found without a second reader** (S5): the reading is known and right, and the class still says ABSTAIN.

**H8.**
- The sentence is **true**: 12 clean tours with 2.5 mm of unflagged slip pass every line of S8b, 12 of 12 completed (tested). They are named as `completed_but`.
- **The draft is right in its aim, but not exact:**
  - It says "that no camera check flagged". The code asks for a flag at **every** check with a harmful slip; a slip flagged once and missed at the next check still counts against the tour.
  - The code looks only at checks inside a grasp of arm A, after the first one. Slip in arm B's hand or across a handoff is not covered; the draft does not say so.
- **It is not complete:** H8's row in §1.1 and its chances in the plan's table rest on the old meaning; the two stricter lines `record` and `monitor` need a row too, as the author says; nobody knows how often slip cannot be measured, so the cost of the second condition should be measured before it is fixed.
- `PROPOSAL`, wording: "… if, at any check inside a grasp of arm A after the first, the simulator's log shows a harmful slip (section 2.4) that this check did not flag, or if a slip check that section 2.4 asks for could not be measured."
- The decision is open. It belongs to the user, before S7.

**`test_d59_loop.py`.** Both edits read: right, and by reading I expect no failure (`INFERENCE`). The code list has the 58 entries that it asks for, and the re-scorer's imports are inside its list. Not run.

## 4. Still missing before a registered run

1. S1 and S2; a decision on S4; S3.
2. The form: protected branch, reader settings, robot mask, executor, versions of the packages. S6 under the same form, or a reason why not.
3. The user's decision on H8 and on the two stricter lines, and the plan's words for `check` and `shot` in the noise keys.
4. The real executor (W-6), with the proof that a repeated tour gives the same result.
5. `test_d59_loop.py` on this version, and a real reader on a whole tour.

**Tests:** mine, new: 10 passed, 5 strict expected failures (S1 to S5). My earlier file: 17 of 19 run again and passed; the two in the registered form were not repeated. The author's new file: 17 of 27 run again and passed; the ten slow ones in the registered form were not.

**Not checked:** a real remote server, a real network failure, the other test files of the folder, the real reader and executor.

---

# Last short check: revision 6 (`1d41c1a2..70740637`), 2026-12-24

Same reviewer, same limits, nothing repaired. DEVELOPMENT; UNSCORED; NOT IN FORCE. `FACT` unless marked. Cases: end of `test_review_revision5.py`.

**S1 to S5 are closed; my five cases pass.** The changes in my files are fair: they are marked, and each demand was kept or made stronger. **It may stay in the G5 branch as development code.**

**S1.** The pinned address is really the one that is asked. No way around with settings in the bare folder itself, a proxy, an ssh configuration, another program for ssh or for passwords, or git variables.
**T1 (low):** the bare folder may hold replacements (`refs/replace`). The address is then right, but the first scorer reads other lines than the remote holds. The second scorer makes a fresh copy and does not see them (read in the code), so the two would disagree. `PROPOSAL`: `--no-replace-objects`.

**S4.** The present state is sound: a tour with other pictures is INVALID, a tour seen to its end leaves the run INCOMPLETE, and nobody profits. It needs the counting rule **before** S7.

**The author's objection is right, and the case is simpler than he says. T2 (medium):** a frame file cut to **nothing** is a true beginning of every other one, also in a line that was added late. The second run may then be quite another tour, and it counts. It takes a deliberate act on the laptop, never a mistake, and it gains something only if the simulator does not repeat itself.

**The counting rule that I would propose** (`PROPOSAL`; for the user, not decided):

> "A tour that was begun more than once counts only if, after the last stop, it is run to its end twice with the same frames and the same result, byte for byte; if the two differ, the run is INVALID."

It trusts no file on the laptop, and a power failure costs one more tour, not G5.
**Strongest objection:** two equal repeats show that the simulator repeats itself now; they cannot show that the lost first run was the same, so a rare difference could still be used.

## The one list: what is left before a registered run

**Decisions of the user, each with a row and a new version of the plan, before S7**
1. How a restarted tour counts (above, or the rule in `DESIGN_REVISION_6.md`, section 3).
2. H8: the two conditions in the corrected words of `DESIGN_REVISION_6.md`, section 4. First measure how often slip cannot be measured.
3. The two stricter lines `record` and `monitor`.
4. The plan's words for `check` and `shot` in the noise keys, and the 0.9 s for the pictures of a check.

**Work**

5. T1 and T2 of this section.
6. The pinned form: protected remote branch, reader settings, robot mask, planner, executor, versions of the packages. S6 under the same form, or a reason why not.
7. The real executor (W-6): true slip, times, noise keys, calibration; the frame store kept away from the runtime; proof that a tour repeats itself bit for bit, also with a pause and cameras, and beside another program.
8. Poses of the robot parts for each look; slip across gripper moves and carries (C4, C5 / P1).
9. A real reader on a whole tour, with mask, second view and turned layers.
10. The witness against a real server, with a real failure of the network.

**Tests**

11. `tests/test_d59_loop.py` on the final version, best in one run together with all others. **No further review of D59 before it may run.**

**Tests of this check:** 14 of my 20 cases passed, 2 are strict expected failures (T1, T2); the four slow ones of N1 and N5 were not run again. The author's files were not run again.

# Revisions 7 and 8: the usual slide in the slip check (2026-12-24, `366ee4ea..243c041e`)

Same reviewer, nothing repaired. DEVELOPMENT; UNSCORED; NOT IN FORCE. `FACT` unless marked. Own code: `review_slide_check.py` (numpy, records read-only). Cases: `test_review_revision8.py`. No test suite was run, because the straight-cube test was running.

**In short:** the table is much better than a new reference after every carry, and its numbers are right. It is not a blind test, and it does change what the plan calls slip. That needs the user's own answer. Three gaps are open (U1 to U3).

## 1. Is the table tested on data that did not make it?

**The numbers: yes. The rule: no.** The table from D10 and PR2 holds no number of PR3. But PR3 was read before the rule was made: revision 7 (09:49) already used all 26 tours, and its section 7 rejected an expected slide. The split by roll, which makes the table work, came at 10:17, after that. The least counts (5 carries, 3 tours) are proposals from the same time.
Without the roll the same test is 1.41 mm off instead of 0.27 mm. The roll has a good physical reason (the sideways slide changes its sign with it), so I do not think that it was fitted to PR3 (`INFERENCE`).
The saved table is made from all three parts. **No unseen data is left:** the first blind test will be the next tours of G4. They should be compared with the table frozen today.

**Own numbers, 122 carries, all outward, 0.69 to 1.84 mm:**

| Kind | D10 / PR2 / PR3 | Slide x, y, z in PR3 (mm) | x from ... to, all parts |
|---|---|---|---|
| +y +z to +x +y | 8 / 31 / 18 | -1.02, 0.09, 0.85 | -1.12 ... -0.82 |
| +y -z to -z +y | 4 / 5 / 11 | 0.14, 0.21, 1.15 | 0.11 ... 0.21 |
| +x -y to -z +y | 1 / 6 / 9 | 1.00, 0.05, 0.83 | 0.97 ... 1.04 |
| +y +z to -z -y | 2 / 3 / 8 | 0.54, -0.14, 0.55 | 0.52 ... 0.64 |
| +x +y to -z -y | 1 / 5 / 5 | -1.13, 0.00, 1.24 | -1.35 ... -0.99 |

- D10 and PR2 on PR3: 51 of 51 known, beside the table 0.06 / 0.18 / **0.27 mm** (middle / 95 % / most), 0.16 degrees. The author's numbers hold.
- **False flags:** none in 51 carries x 400 draws at E = 0, 0.10 and 0.35 mm. The old check stops 2 of 6, 4 of 10 and 4 of 10 tours (D10, PR2, PR3).

| Slip in a carry (along an axis) | Found, E = 0.10 mm | Found, E = 0.35 mm | Worst direction reads, without noise, E = 0.35 mm |
|---|---|---|---|
| 1.8 mm | 98 to 100 % | 79 to 88 % | 1.03 mm |
| 2.0 mm | 100 % | **93 to 99.6 %** | 1.23 mm |
| 2.5 mm | 100 % | 100 % | 1.73 mm |
| 3.0 mm | 100 % | 100 % | 2.23 mm |

"2.5 mm always" is right along the axes. In the worst direction, with noise, it is certain only from about 2.9 mm, as the author's page says.

## 2. "Limits and claim unchanged"?

**The numbers are unchanged; what they are measured from is not.** Plan section 2.4 measures the change of the cube in the gripper since the first look of the grasp. Now it is the change *beyond the usual slide*. A cube may therefore sit up to about 3.3 mm (one carry) or 4.6 mm (two carries) from where it was gripped without a flag. Before, it was 1.5 mm.

- **Yes, a constant harmful slide counts as normal.** Two carries in one grasp add up to 3.0 to 3.1 mm in 5 of 7 cases. That is above "harmful" (2 mm) by the plan's old measure.
- **U3 (medium):** the table has no upper line. A usual slide of 6 mm is accepted.
- The simulator's own log and both scorers use the same table. **If the table is wrong, all three are wrong together and none reports it.**
- Slip against the usual slide is judged more strictly than its place in the gripper deserves. That is on the safe side.

**Are 0.7 to 1.8 mm harmless?** The evidence is indirect: PR3 passed 10 of 10 with them, and no stop in the pilots is known to come from them. s28149, the only cube lost in a carry, had usual slides before; a jump in the joint path is the recorded cause (P-195). The turner grasp was verified with a start error of 2 mm along its axis and 1 mm sideways (P-106).
The largest offset across the pads at the end of a carry was 3.17 mm, and that tour went on. **So: harmless in this simulator as far as seen, not shown by a test made for it.** `INFERENCE`.

`PROPOSAL`: (a) log the whole slide as well, not only the rest; (b) an upper line on the whole slide in one grasp, for example 4 mm, fixed before S7; (c) words for the claim: "slip beyond the slide of 0.7 to 1.8 mm that every carry makes in this model".

## 3. What makes the table old, and does the code notice?

To be measured again after any change of: the turner or the grip of way II, joint ranges or joint paths, carry time or speed limits, grip force, pads, friction, solver or time step, mass or size of the cube, the set of grasps (new kinds or rolls), re-centring before a carry.

**U1 (high for a later run, harmless today): the code does not refuse an old table.** The hash in the code list proves that the *file* is the committed one. The file does not say for which model, force and carry time it was made, and nothing compares that. After way II the old table would be pinned and used. False flags or, worse, hidden slip would follow.
`PROPOSAL`: write the SHA-256 of model and carry settings into the table; the runner refuses at a difference.

**U2 (low to medium):** a look without a gripper pose is left out of the way. Two carries are then taken for one: +y+z to +x+y to -z-y becomes the known kind +y+z to -z-y, which is **3.05 mm beside**. A clean tour gets a slip flag. It should be UNKNOWN. The scorers' reader does the same (read in the code). The joint encoders are always there in the simulator, so it should not occur.

## 4. C5 and the stricter line for S1

C5 stays open rightly: at the plan's limit of 0.35 mm an *allowed* slip of 1 mm in the worst direction can read 1.7 mm. In clean tours this does no harm (no false flag above). H10 and H11 are not touched as long as their pairs show one pose of the gripper (`ASSUMPTION`: the plan does not say so).
**For the plan:** without the line, a harmful slip of 2 mm in a carry is found in about 94 of 100 cases; with it, in nearly all. No row of the plan tests slip in a carry on its own; only CF4 could.
**The user should be told, but need not decide it alone:** it is an extra hurdle for us, about 8 minutes per calibration, and S1 has no fallback, so missing it would stop G5. That is the reason to try it in a development run first.

## 5. H8 now

**My 45 % is withdrawn.** It left out the carries from the start grasp. In 300 made-up second parts (own seeds, the frozen planner) 70 begin with such a carry and 18 have two carries in one grasp, 87 have one or both; each of these is above 1.5 mm in every record. That alone gives 28 % for 10 of 12. Other carries of the same kind come on top; the author's 7 % counts them and is the better number.

| With the table (`INFERENCE`; independent, equal chances) | 10 of 12 |
|---|---|
| usual slide | no stop |
| carries of an unknown kind (2 of 122, 2.4 per tour) | 99 % |
| the same, and 0.4 % missing poses (12 per tour) | **93 %** |
| ... 1 % missing poses | 74 % |
| ... 4.1 % (all that is excluded today) | 7 % |

Slip no longer decides H8. **The share of missing poses does.** These are chances of this condition alone, not of H8.

## 6. Do the two rows need the user's own answer?

- **Row 1 (usual slide in the reference): yes.** It changes a measure of the plan and what gate item 5 says, it was made after the data were seen, and it allows more than before. It also touches answer (b), "the claim is not narrowed". The standing approval (P-214) should not carry that alone. Its sentence "No limit and no claim changes" should be replaced by the words of point 2.
- **Row 2 (stricter S1 line): no.** It only makes passing harder; the standing approval is enough, and the user is told.

## My earlier points on revision 7

| Point | Now |
|---|---|
| a new reference after each carry is a loosening, against answer (b) | settled: switched off |
| C5 and CF4 rewritten for that rule | settled: both in their first form |
| no test asked for a harmful slip in a carry | settled: the author's tests do (read, not run) |
| T1, T2 | closed in the code (read); a file cut to its first whole picture is still a true beginning, so the counting rule is still needed |
| smallest slide not saved | settled: 0.69 mm |

## Still to be run later, when the machine is free

1. `tests/test_d59_revision7.py`, `tests/test_d59_monitor.py`, `tests/test_d59_frozen_reader.py`, `tests/test_d59_revision4.py` to `6.py`.
2. `test_review_attacks.py`, `_2`, `_3` (C4 closed, C5 open), `test_review_revision4.py`, `test_review_revision5.py` (T1, T2), `test_review_revision8.py` under pytest.
3. `tests/test_d59_loop.py`, once, on the final version, not beside other work.
4. The saved table, unchanged, against the next tours of G4: the only blind test.
5. Slip in a carry with real pictures. So far the camera's error is only added to true poses.

**Checked by calling the cases directly:** U1, U2 and U3 fail as described; two usual carries with all looks are no slip, as they should be. I did not run `carry_slide_study.py` again.

# Revision 9: U1 to U3, the upper line, the question, the blind test (2026-12-24, `f89acc37..06c297ba`)

Same reviewer, nothing repaired. DEVELOPMENT; UNSCORED; NOT IN FORCE. `FACT` unless marked. **Phase 1: read only.** The straight-cube test was still running, so no test was run. The cases in `test_review_revision9.py` are written but **not yet run**.

**In short:** U1 to U3 are closed as I had put them. The upper line has two gaps. The question for the user is fair but leaves out one way and his own earlier answer. The blind test is fixed in time, but its tool leaves out a lost cube, and the table will probably be void before the test comes.

## 1. U1 to U3

| | Closed? | Checked |
|---|---|---|
| U1 | **yes, one gap (V4)** | the SHA-256 of all 26 records, robot model and gripper calibration, and the versions of the five programs at the commits of D10, PR2 and PR3 are the ones in the table. Runner, verdict and re-scorer ask; a missing file is refused |
| U2 | **yes** | a gap gives UNKNOWN in detector and reader until the grasp ends |
| U3 | **yes as asked, two gaps (V1, V2)** | 2 mm for one usual slide; 4 mm and 4 degrees for the whole way |

**V4 (medium): the robot check reads a file with a fixed name.** `layout.py` decides which robot the tour loads, and the table does not name `layout.py`. If way II comes as a new file beside the old one, the old file still has its old hash. Then only the changed text of `seq_tour.py` refuses the table. Whoever "adds the version openly" removes that last guard, and the robot check still says "same robot".
Not named either: the programs that hold and move the arms (`fresh_run.py`, `residual_arm.py`), `signals.py`, the cube's own model (`src/rubiknetic/cube_physics`). A change there is accepted. `PROPOSAL`: name the file that `layout.robot_path()` gives, and add these.

## 2. The upper line of 4 mm and 4 degrees

**It is fitted, and the page says so nearly.** Most seen 3.29 mm + camera error at the plan's limit 0.70 mm = 3.99 mm. The line is the smallest round number that stops no good tour we have seen. It says nothing about harm.
- **4 degrees** is the plan's own "harmful", so it has a reason of its own. **2 mm** for one usual slide too.
- **4 mm** has none. As a stop against something quite unusual it is reasonable, and much better than no line. It must not be called a safety limit. A reason would come from one short development test: handoff and turn with a cube placed 4 mm beside, in the direction of the slide (`PROPOSAL`; needs the simulator).

**V1 (medium): the line is not asked where it is needed most.** The page says that it alone does not depend on the table. But the code asks the table first; if the kind is unknown or the way has a gap, the answer is UNKNOWN, also with a cube 8 mm beside.

**V2 (low): after two carries an *allowed* slip is named slip.** Two usual carries give 3.0 to 3.3 mm. With 1 mm more, which the plan allows, the cube is at 4.0 to 4.3 mm. So the sentence "the limits keep their numbers" is not quite true there. It errs on the safe side. The row should say it.

**V3 (medium): nobody checks the line afterwards.** The simulator's log knows only the slip beyond the usual one, with the same table. If the cube sits 4.5 mm beside and the camera misses it, neither scorer reports a miss. If the camera sees it, it logs 4.5 mm against 1.4 mm in the log, and "largest slip error" shows 3 mm that is no error. The whole slide belongs in the record (the author says that it is not built). The made-up reader of the tests does not know the line either.
*No case of its own:* the record has no field for the whole slide, so the test comes with the field.

## 3. The question for the user (section 10)

**Clear: yes. Fair: yes.** The strongest objection is there, and it is honest. **Not complete:**

1. **A third way is missing.** "If no" says that G5 can hardly pass and that G4 must find the cause first. But the fallback is built: no comparison across a carry, and the claim says that slip during carries is not tested. He should see it, also if it is not recommended.
2. **It changes his own earlier answer**, "the claim is not narrowed" (answer (b)). Only the draft row says so. It belongs in the question.
3. **"A hard stop at 4 mm"** sounds like a known safe limit. Add: "4 mm is a little more than the most we have seen, not a tested limit".
4. "Stops about 4 of 10 good tours": right for the pilots and for the author's made-up parts (my count: at least 3 of 10).

`PROPOSAL`, two sentences to add: "This softens your earlier answer that the claim is not narrowed. The other way: we do not check slip while the cube is turned over, and say so."

**Row 2:** right as a row under the standing approval. The text for the user says 0.10 mm, the row 0.20 mm. Both are right (an error counts twice across a carry), but the row should say it.

## 4. Is the blind test blind?

**Yes in its rule:** the hash of the table is right (`59f55e3d...`, checked), the first ten tours of the next regular run count, no choice remains, and the records are opened only after G4 is judged. Failure is defined, with no second try on the same tours. The line of 0.5 mm tells something: a wrong roll would be 1.4 mm beside.

**V5 (medium): a lost cube is left out.** The study stops reading a grasp when the cube is lost, and skips a carry that was not finished. The tool uses the same reading. The worst possible carry does not count and is not mentioned. The page says that all carries count up to the stop. `PROPOSAL`: a lost cube or a carry stopped by the loss rule is a FAIL, or at least a named line.

**V6 (low):** the tool trusts its caller. The checkout is given by hand and not compared with the commit in the record. Hold and fault are not looked at. It reads only the first ten files, so the "next ten" of the rule cannot be counted.

**V7 (medium, planning; no case): this table will probably never be tested** (`INFERENCE`). The repairs drafted for G4 (`D62_g4_repairs/DESIGN_DRAFT.md`) all touch `seq_tour.py` or the robot. Then the table is void, and a new one is made from ten tours and tested on ten more. That costs no simulation only if G4's run has 20 tours.
If instead a version is "added openly", this must be decided **before** the new records are opened, with the reason written down. The page does not say so.

## 5. For phase 2

1. `test_review_revision9.py` (V1, V2, V4 to V6; strict expected failures), `test_review_revision8.py`, `tests/test_d59_revision9.py`.
2. The list in `DESIGN_REVISION_9.md`, points 1, 2 and 4. Not `tests/test_d59_loop.py`.
3. How often three carries in one grasp occur in made-up plans: their usual slides alone could pass 4 mm.

**Is this the final version for `test_d59_loop.py`? Not yet** (`PROPOSAL`, before the tests of phase 2). V1 and V3 change the detector, the scorers and the record format, which that test runs through. They should be repaired first, or the run would have to be repeated.

# Revision 10, and all tests but one (2026-12-24, `86640df6..dedadccf`)

Same reviewer, nothing repaired. DEVELOPMENT; UNSCORED; NOT IN FORCE. `FACT` unless marked. This is phase 2.

**In short:** V1 to V7 are closed. All tests except `tests/test_d59_loop.py` pass on this version. **It is good enough to be the final version for the one approved run of that file.**

## V1 to V7

| | State |
|---|---|
| V1 | closed: the whole way is measured first and needs no table |
| V2 | accepted and written into the row. **My case was wrong as a case:** with the mean slides the cube is at 3.95 mm and passes. The finding holds only from the largest slides seen |
| V3 | closed: `whole_mm`, `whole_deg` in the record and in the simulator's log; both scorers compare them and report a missed cube over the line |
| V4 | closed: file and hash of the robot come from the executor, stand in the manifest and are compared by runner, verdict and re-scorer; five more programs and the cube's model are named |
| V5 | closed: a lost cube, or a carry stopped by the loss rule, is a FAIL and is named |
| V6 | closed: commit, versions and robot from the run's manifest, programs from git, hold and fault from the record; the "next ten" can be counted. Not tried by me on real records |
| V7 | closed as a rule: two ways, chosen before the records are opened; without a passed test the table is not used in S7 |

The new hash of the table (`25680295...`) is the one in the tool and on the page. The question for the user now names the other way, his earlier answer, and that 4 mm is not a tested limit.

**What still rests on trust:** the executor says itself which robot it loads. That is a duty of W-6 and must be tested there.

## Tests

WSL, MuJoCo blocked, one process of mine at a time, at most 160 s each, about 0.2 GB. For a part of the time another test of the machine ran beside it; it was not mine. All on the code of `dedadccf`.

| Files | Result |
|---|---|
| `tests/test_d59_revision9.py`, `test_review_revision8.py`, `test_review_revision9.py` | 24 passed |
| `tests/test_d59_revision4.py` to `7.py`, `tests/test_d59_monitor.py`, `tests/test_d59_frozen_reader.py`, `test_review_attacks.py`, `_2`, `_3`, `test_review_revision4.py`, `test_review_revision5.py`: 239 cases | **230 passed, 3 strict expected failures (B1, C5 twice), 6 skipped (saved pictures not at hand), 0 failed** |

The ten cases that `DESIGN_REVISION_10.md` names as not yet run (missing witness, order on the remote, a setting that got through, a remote that contradicts, N8, S4) are among them and passed.

## The run of `tests/test_d59_loop.py`

It loads: 113 cases collected in 2 s, with the command below. **It was not run.**

Worktree `C:\dev\Rubiknetic_wt_d59_rev7`, at `dedadccf`, clean. In WSL:

```
cd /mnt/c/dev/Rubiknetic_wt_d59_rev7
set -o pipefail
PYTHONPATH=src OMP_NUM_THREADS=1 nice -n 15 /home/fwdev/.venvs/rubiknetic/bin/python -B -m pytest -p no:cacheprovider -o addopts= -v \
  experiments/D59_g5_closed_loop/tests/test_d59_loop.py 2>&1 | tee ~/test_d59_loop_dedadccf.log
```

- Without `PYTHONPATH=src` it ends with an import error and no case is run. No `-x`: one failure must not hide the others.
- **Time (`INFERENCE`):** 5 to 15 minutes. Whole made-up runs in the attack files take 2 to 15 s each. Allow 30 minutes. Memory: 0.2 GB in the other files; expect well under 1 GB.
- **PASS:** 113 passed, none skipped.

**What a failure would mean:** the file was not run on revisions 4 to 10, but was edited unseen in revision 5. First look which of three it is:

1. **A test that describes the old rule or record form:** the test is wrong, no result of G5 is touched.
2. **A scorer or the runner breaks its own rule** (a damaged run passes, the two scorers differ, a stopped run does not go on to the same records): a real error. No registered run before it is repaired.
3. **An import error, no memory, a stop from outside:** no reading of the test.

It says nothing about G4, the cameras or the physics: all tours in it are made up. The approval is for one run. After a failure a second run needs a new word of the user; single cases of the kind may be repeated only if that word covers them.

## Still open before a registered run

C5 and the line for S1; the two rows; the blind test; the counting rule for a restarted tour; W-6 with a real robot, real pictures and both slides in its log; the list "what is left" above.
