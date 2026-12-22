# D47 step 17 results: calibration from images and cube pose from edges (DEVELOPMENT; UNSCORED; 2026-12-22)

Protocol `STEP17_PROTOCOL.md` (`5128bd2a`), pushed before any code. Code and tuning on set K: `afbdb215`, pushed before the test
set T was opened. T was run once. Saved images only; no render, no MuJoCo.

## Verdict

**The deciding case (C-off) fails.** The cube's position is wrong by a constant 0.8-0.9 mm, above the 0.7 mm limit. The cause
is the calibration reference, not the measurement: the edge measurement itself repeats to about 0.05 mm (noiseless) and 0.2 mm
(nominal sensor). The saved images cannot fix this. Stage S1 needs the renders of protocol §7.

## Targets on set T (44 scenes, 10 with an offset)

| Target | Line | C-off noiseless | C-off nominal | C-all noiseless | C-all nominal |
|---|---|---|---|---|---|
| U1 calibration at the cube | ≤ 0.35 mm | **0.81, missed** | **3.80, missed** | 0.36, missed | 0.37, missed |
| U3 offset scenes within 0.7 mm | ≥ 9 of 10 | **0, missed** | **0, missed** | 10 | 10 |
| U4 all scenes within 0.7 mm | ≥ 40 of 44 | **0, missed** | **0, missed** | 44 | 44 |
| U5 median error on offset scenes below half of the belief's 2.25 mm | < 1.13 mm | 0.81, met | 0.88, met | 0.31, met | 0.28, met |
| U6 bias per axis | ≤ 0.2 mm, ≤ 0.3° | **0.43 mm, 0.37°, missed** | **0.42 mm, 0.28°, missed** | 0.16 mm, 0.13°, met | 0.14 mm, 0.14°, met |

- **C-off decides** (protocol §5), so U1, U3, U4 and U6 are missed. C-all meets three of the four, but 17 of its 27 scenes sit exactly
  at the commanded pose, which no real set would.
- **U2, S1 reading lines: failed on all four cameras,** as predicted. Focal length is off by up to 35 % (C-off) and 58 % (C-all),
  camera position by up to 205 and 339 mm. Errors in focal length and distance cancel at the cube and nowhere else.
- **U7 isolation: met.** **U8: met,** no existing file under `src/rubiknetic/perception/` was edited.
- No scene failed to converge.

## Why C-off is wrong by a constant

The cameras are placed relative to the cube, and the cube's true place is known only as "the commanded pose". With one grasp,
the mean offset of the calibration scenes goes into the cameras. The mean label offset of the 10 scenes displaces the cube's
corners by 0.810 mm; the noiseless calibration error is 0.809 mm (computed after T was seen). More scenes in one
grasp would shrink this slowly. Moving the target with the gripper, and fitting its position, removes it: that is what S1 plans.

## Useful for the slip test (reported without a line)

Error of the **change** of pose between two scenes with the same commanded pose (230 pairs in T):

| | median | 95 % | largest |
|---|---|---|---|
| C-off, noiseless | 0.05 mm | 0.14 mm | 0.17 mm |
| C-off, nominal | 0.24 mm | 0.48 mm | 0.77 mm |
| C-all, nominal | 0.18 mm | 0.33 mm | 0.47 mm |

`INFERENCE`: the constant error cancels, so a slip flag at 1.5 mm looks reachable even with a poor calibration. No slip was
rendered; the scenes have no moving contact, and pairs share scenes.

## Tuning record (set K; at most six configurations allowed, two used)

| Config | What | Result |
|---|---|---|
| c1 | stickers found per image, colours judged per camera | wrong: several cameras landed on a mirror-like equivalent position 60-150° away; no start value at the nominal sensor |
| c2 (chosen) | stickers found by the spread of hue over the scenes; one joint decision among the 24 equivalent positions | all four cameras started correctly; C-off 0 of 27 and 2 of 27 within 0.7 mm, C-all 27 of 27 at both levels |

Between c1 and c2, start-value variants were looked at on K without labels. Edge settings were never changed. No c3 was tried,
because the remaining error is in the reference, not in a setting.

## What was built

- `src/rubiknetic/perception/edge_pose.py` (new; nothing imports it, so the estimator is unchanged):
  pose from sticker edges, joint camera fit, start values from images, and the S1 fit with an unknown target position.
- **S1 fit on synthetic points only:** 20 gripper poses, 0.1 px noise: cameras within 1 mm, 0.25° and 0.5 %, target position
  within 0.2 mm. With the gripper standing still the camera position error is more than five times larger.
- `step17_estimate.py`, `step17_score.py`, `tests/test_perception_step17.py` (12 tests pass).

## How the simulator's camera definition was kept out

- The estimation process raises an error on opening any file named `calibration`, `labels`, `manifest` or `render_`, and cannot
  import MuJoCo. A test tries all of these.
- Cameras are passed on without their names, which contain the design angles. Focal length starts from three generic values.
- Only `step17_score.py` opens `calibration.json` and the labels. A static test with a planted name covers the module.
- **Limits of this:** the author knows the rig. The upright camera, the centred principal point, and the scene lists of set K and
  C-off (chosen from the labels in the protocol) are outside knowledge.

## Not done, and limits

- Results per camera subset, promised in the protocol, were not computed.
- K and T share the rig, the grasp, arm postures and the simulator. Ten offset scenes cannot show a 90 % rate.
- The nominal sensor's blur and mosaic are symmetric, which favours edge measurement.
- Occluded edges are rejected without the robot mask. A pose took no failure here, but only one grasp was seen.
- Run time was 4.6 and 5.6 minutes per level for two calibrations and 88 poses; peak memory 1.1 GB.

## Next

After PR3: R1 of the protocol (at most 160 renders) with the S1 fit; then R3 and R4. The point fit still needs a detector that
turns edges into its input, or an edge version of the same fit.
