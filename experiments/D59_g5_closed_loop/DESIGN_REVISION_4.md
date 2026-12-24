# D59 revision 4: what a tour was registered with is compared with what was recorded

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. Answers the closure check of revision 3 (`REVIEW_D59_STEP18_INDEPENDENT.md`, findings E1 to E7). No MuJoCo, render or simulation. The rules of G5 (thresholds, limit of 6 turns, numbers of tours) are unchanged, and the plan (v2.1) is not edited.
**All tours are made up. Nothing here is evidence that G5 works. S8b can be scored only after the open points below.**

## 1. The findings

| Finding | Answer |
|---|---|
| **E5** held-out sensor cannot be saved; level not checked | A frame can carry white-balance error, corner darkening and offset. The list names the sensor setting of every tour. Verdict and re-scorer compare it with **every** frame, metering frames included, and make the picture again with it. A tour without noise, or with another level, is refused by both. Noise used twice, or a fixed pattern that changes or is shared by two cameras, is refused as well |
| **E7** one calibration for the whole run | The list names a file and its SHA-256 for every tour. The runner compares it before a start is used, copies it beside the run and writes it into the manifest. The runtime gets the path of its own tour's copy and logs the hash of what it loaded. Both scorers open the same copy, compare the hash themselves and build a reader for each file (`FrozenReaders`). One fixed reader for such a list is refused |
| **E1** frozen cameras in a clean tour | Reported as `old_pictures`, with check and camera; both scorers must agree on the number. **Not changed:** the letters of such a camera still count for the reading, because the reader itself is what the plan freezes. For evidence it did not count before either |
| **E2** a failed run can be repaired afterwards | A line with the hash of each finished record goes into a file beside the attempt registry (`witness.py`); a changed record is INVALID. **This alone is no protection:** whoever can reach that file can change it too (tested, and named there as a known limit). It counts only if it is pushed after every tour. Registered data therefore need the pushed copy, otherwise INCOMPLETE |
| **E3** no time per check | Every check has its time in the record. It must be the time of the frames, and a turn must take at least 1 s (`FACT`: D18 `two_arm.move`, one second for a quarter turn) |
| **E4** an error of the shared reader passes both scorers | For slip: the simulator writes its own slip into the frame file at every check. A clean tour in which it is harmful (plan §2.4: 2 mm or 4 degrees) without a flag does not count as completed. The largest difference between measured and true slip is reported. For letters H1 already does this. An error in the evidence class stays only partly visible |
| **E6** code hashes left out modules | All modules of the reader and of the cube logic are listed. A test follows every import from the listed files |
| Texts | the re-scorer's text names what it shares with the verdict; "the runtime never gets the store" is now called a duty of the executor (W-6); the noise readings without the robot mask have a result file (`results/noise_reading_without_mask.json`: 12 of 12 UNKNOWN, always one wrong letter, "white") |

## 2. What changes in the format

| File | New |
|---|---|
| List, `d59-g5-loop-list-v2` | per tour `sensor`: {level, wb_error [r, g, b], corner_darkening, dark_offset_dn}, all four written out; `calibration`: {file, sha256}. Null is allowed for made-up data only |
| Manifest, `v4` | `calibrations`: {file: SHA-256} |
| Record, `v4` | the two fields of the list; `runtime.calibration`: SHA-256 of the file the runtime loaded; `sim_time` in every check point |
| Frames | `sensor` may also hold wb_error, corner_darkening, dark_offset_dn; `truth`: {"slip": [mm, degrees]} in every scene line, since the first check of the grasp. The reader never gets it (tested) |
| Beside the run folder | `<run>_calibrations/`; `<registry>_witness.jsonl` |

Older records are not read. None exists outside tests.

**Rules for a registered list** (`loop_trials.condition_problems`; `PROPOSAL`, from plan §3.3, §3.4, §3.6):
- noise level nominal in all tours;
- sensor group: white-balance error 10 to 15 % with red and blue in opposite directions and green right, corners 20 to 30 % darker, offset 5 DN. All other tours: the values of the level itself;
- one common calibration; every rig of the camera-placement group one of its own. A replacement tour may use the rig of the tour it replaces.

The held-out sensor values were used in this rule only, as numbers. No picture was made with them.

## 3. Stricter than the plan's text (`PROPOSAL`)

- A clean tour with a harmful slip that no camera flagged is not completed. No number of the plan changes, but fewer tours can pass H8.
- Registered data without the pushed witness: INCOMPLETE.
- A frame with a wrong sensor setting is refused by the store itself; the tour becomes void.

## 4. Tests

| File | Result (WSL, one process, MuJoCo blocked, in parts) |
|---|---|
| `tests/test_d59_revision4.py` (new) | 27 passed |
| `test_review_attacks.py` | 31 passed, 4 expected failures as before (C4, C5 twice, B1) |
| `test_review_attacks_2.py`, `test_review_attacks_3.py` | 8 and 16 passed. The six marks E1 to E6 are gone; no test of the third file was changed. One attack of the second file writes the new field `sim_time` |
| `tests/test_d59_sensor.py`, `test_d59_frozen_reader.py` (saved pictures), `test_d59_monitor.py` | 45 passed |
| `tests/test_d59_offline_planner.py`, `tests/test_d59_offline_run.py` | 62 and 36 passed |
| **`tests/test_d59_loop.py`** | **NOT RUN on revision 4**; it waits for the user's word |

Two made-up aids are new: pictures drawn as grey blocks, on which the real sensor model acts, and readers that can read only the tours of their own rig.

**The gap: what only `test_d59_loop.py` would exercise.** The file was not edited. By reading, no test in it should fail, but that is `INFERENCE`. It imports as a module, because the attack files use its helpers.

| Change in revision 4 | Covered elsewhere | Only there |
|---|---|---|
| Witness written and read by the runner | killed at three points of a 12-tour run, changed record, missing line | runs stopped after 1, 12 and 22 of 36 tours; six starts in a row; resume with other code |
| Record format v4 | new fields, one mixed run | 17 changes to one record that both scorers must put into the same class; 13 contradicting records; 5 false plans; 13 kinds of damaged run folder |
| Frame format, `truth`, times | reviewer's attacks | six kinds of damaged frame files; all cameras frozen for a whole tour |
| Fake executor rewritten in places | attack files, new tests | monitors that always stop, never stop or are blind to one fault; faults below their limit; replacement tours that fail again; 10 of 12 against 9 of 12 completed |
| New lines in the comparison of the scorers | new tests | a planted disagreement; a re-scorer that crashes |
| Longer code list | import test | its length |

## 5. Still open before S8b can be scored

1. `test_d59_loop.py` on this version, best in one run together with all others.
2. The real executor (W-6): it must log time, true slip, sensor keys and the loaded calibration, keep the frame store away from the runtime, and push the witness after every tour.
3. **Poses of the robot parts per look.** Without them the scorers cannot make the robot mask without MuJoCo (review, section 5). Not built; the scene data can hold them.
4. C4 and C5 / P1: slip across gripper moves and carries; needs a change of the plan.
5. A real reader on a whole tour, with mask, second view and turned layers.
6. An independent look at this revision.
