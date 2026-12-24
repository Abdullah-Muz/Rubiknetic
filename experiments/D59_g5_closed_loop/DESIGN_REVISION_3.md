# D59 revision 3: readings recomputed from the images (design note, written before the code)

> Superseded in parts by `DESIGN_REVISION_4.md` (2026-12-24): conditions per tour, times, true slip, witness.

2026-12-23. DEVELOPMENT; UNSCORED. Answers the closure check in `REVIEW_D59_STEP18_INDEPENDENT.md` (D1-D6) and the 7 expected failures of
`test_review_attacks_2.py`. No MuJoCo, render or simulation. The plan (v2.1) is not edited.

## Frames (D1)

- **Who writes:** the simulation side (`frame_store.py`), never the robot's runtime. The runner opens one store per tour in a folder of its own beside
  the run folder and gives it to the simulation side. The runner writes the store's hash into the record.
- **What:** one append-only, hash-chained file per tour. For every check point, view and camera: check number (counted by the simulation side),
  simulated time, exposure, pixel format, the frame BEFORE sensor noise, the sensor level and noise keys, and the hash of the frame that was
  delivered. A camera without a picture gets an entry that says so. Joint state and the pose from the joint encoders are written per check.
- **Before noise**, because a frozen camera would get a new hash with every noise draw, and because clean frames compress better.
- **Who reads:** verdict and re-scorer, each with its own loading and comparison code. Both apply the noise again, compare the delivered hash, and
  run the frozen reader (`frozen_reader.py`: the plan's estimator with the settings of its §8). Every logged view, the fused reading, the
  evidence class and the slip measure must come out the same.
- A check point without frames, frames without a check point, a changed file, or a different reading: **INVALID**.
- In the tests the closed loop uses made-up frames and a made-up reader, because no pictures of whole tours exist. The real reader is tested on
  a few SAVED step-2 images as stand-ins, with sensor noise added again.

## Other findings

| Finding | Change |
|---|---|
| D2 | samples are counted as the estimator counts them: stickers per camera (0-27) and cameras per sticker (0-4). The sums must agree and every confident letter needs at least one |
| D3 | an `extra` point is allowed only directly after a slip flag, and its evidence is judged like any other |
| D4 | letters against the expected state can only be CONTRADICT or SUSPECT, never ABSTAIN or CONFIRM |
| D5 | the record holds the measured mm and degrees. At every check of arm A's grasps that is not the first one, slip must have been asked for, and the verdict must fit the numbers. A needed check that could not be measured (UNKNOWN) makes a clean tour "not completed" |
| D6 | CF7 with at least two cameras left, right readings and a completed tour: class `tolerated`. No miss, no duty to stop, reported on its own |
| CF8 | also needs "no arm holds the cube" |
| FAIL or INVALID | broken rule of the monitor: line `monitor`, FAIL. Missing or unsupported record: INVALID, and no re-run cures it |
| H5 | the isolation report is a file that is opened and hashed |

## Not closed

C4 and C5 / P1 (slip across gripper moves and carries) stay open until the next version of the plan.
A false AUDIT part looks like a good tour to every scorer. It must be tested where the executor is built (W-6).

## Outcome (2026-12-23)

- All 7 attacks of the closure check are closed, none made weaker. Invented check points were made as consistent as the format allows, and each test
  asserts the reason of the refusal. Open: C4, C5 / P1 (next version of the plan) and B1 (other branch).
- **Two errors of mine that the real pictures showed.** (1) The limit of 8 facelets without a letter was wrong: the plan has a second cap of 6 for
  saturated orange / yellow facelets, and one saved scene is read right with 10 open facelets (centres included). The limit is now 14. (2) D54 answers ABSTAIN also
  when confident letters speak against the expected state but do not single out another. That is now logged as SUSPECT and listed by the
  verdict (`suspect_checks`); the monitor's decision is unchanged.
- A slip in a turn that is followed by a handoff is stopped but not named, because no second check lies in that grasp (1 of 3 made-up CF4 tours).
- The offline test (S6) has the same line, `reread`. Without frames it says NOT_DONE, and registered data then read INCOMPLETE.
