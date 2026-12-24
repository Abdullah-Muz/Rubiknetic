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
