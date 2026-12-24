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
