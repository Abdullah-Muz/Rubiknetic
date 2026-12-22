# D47 step 17 protocol: calibration from images and cube pose from edges (DEVELOPMENT; UNSCORED)

Written, committed and pushed on 2026-12-22 **before any step-17 code or estimate**. Work items W-2 and W-3 (pose part) of
`PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md`. Only images already saved in `out/` are used. No render, no MuJoCo import: every
process blocks it. No existing estimator file is edited.

## 0. Seen before this protocol

- The committed step results, the label file layout, the label pose offsets of a few states, and two of the saved PNGs
  (the low camera of a clean step-9 state, and `rig_az270` of step-2 state 0).
- The earlier refinement: translation to about 0.3 mm, rotation biased by −1.25° and +1.0° (README:127-130).
- No step-17 quantity has been computed.

## 1. What saved images exist, and are they enough?

| Set | Scenes with the four fixed cameras unmoved | With a cube pose offset | Labels |
|---|---|---|---|
| step 2 | 8 (index 0-7) | 2 (4, 5) | offset, rotation angle |
| step 5 A | 7 (0-4, 8, 9) | 4 (0, 1, 2, 8) | same |
| step 6 F | 7 (0-5, 7) | 3 (0, 4, 7) | same |
| step 7 F | 5 (0-4) | 1 (4) | same |
| step 8 N | 4 | 0 | none written; the condition implies zero offset |
| step 9 B | 22 | 5 | offset, rotation angle |
| step 10 R (view 2) | 22 | 5 | same |

- The labels hold the rotation angle, not its axis. The scoring side rebuilds the full rotation from the committed random
  streams (`[47, s]`, `[47, s, 5]`, `6`, `8`, `11`, `12`) and must reproduce the recorded offset and angle, or the scene is
  void.
- **Enough for the pose output:** yes, for a first development measurement, with 20 offset scenes.
- **Enough for calibration as stage S1 defines it:** **no.** Every scene has the cube at one place, held in one grasp. One
  target place cannot separate focal length from distance, or principal point from rotation, and there is no gripper motion
  from which to fit the target's position. The saved images allow only a partial test: the cube itself as the target.
- What must be rendered after PR3 is in §7.

## 2. Method (fixed in outline; parameters §4)

1. **Edge measurement.** For each sticker that faces a camera, points along its four edges are projected. Along the edge normal,
   the image is searched for the step from bright sticker to dark border. The result is one signed distance per point.
2. **Pose.** The six pose parameters are fitted to all distances of all cameras (robust least squares). Occluded edges must be
   rejected by contrast, polarity and the robust loss, since the robot mask needs MuJoCo and is not available here.
3. **Calibration.** Cameras are fitted to the edges of many scenes together with one pose correction per scene (weak prior
   around the commanded pose, 1.5 mm and 1.5°). Free per camera: position, rotation, focal length. Principal point: image centre
   (`ASSUMPTION`).
4. **Start values from images only.** Sticker blobs are detected in each image. A coarse search over azimuth, elevation and
   distance finds the camera whose projected cube lattice matches them. The face-centre colours pick one of the equivalent
   solutions. Assumed as installer's knowledge: the camera is upright within 10° and 0.3-1.2 m from the cube. Focal length
   starts from three generic values, 450, 600 and 800 px.

## 3. Isolation: the simulator's camera definition is a label only

- **Two processes.** The estimation process writes `results_step17_estimates.json`. The scoring process reads it and opens the
  labels.
- **Runtime guard.** The estimation process installs a Python audit hook that raises an error if a file is opened whose name
  contains `calibration`, `labels`, `manifest` or `render_`, and it blocks the import of `mujoco`, `render_*` and `robot_fk`.
- **Input list.** The loader passes on only: image arrays, the commanded cube pose, and the cube's design sizes (typed into the
  loader; they are product data). Camera names contain the design angles, so cameras become `cam0`-`cam3`.
- **Static test:** the calibration and pose modules name no simulator camera function (`free_camera`, `look_at`), file or
  constant. A planted name must fail the test.
- **Scene choice** uses the index lists of §1, not the labels.

## 4. Sets and tuning

- **Set K (calibration and tuning):** steps 2, 5 A, 6 F, 7 F: 27 scenes, 10 with an offset.
- **Set T (test):** steps 9 and 10: 44 scenes, 10 with an offset. Cube states, light draws and offsets differ from K; rig and
  arm postures are the same.
- Parameters may be chosen on K, with labels. At most six configurations; all are listed. T is run once with the chosen one. A
  second run on T is allowed only for a programming error, and both are reported.
- **Images:** noiseless, and the nominal sensor of `sensor_noise.py` (one noise draw per frame, list-entropy keys
  `[47, seed, 17, set, camera]`). For step 9 the exposed frame is used where it exists.
- **Two calibrations:** C-all from all 27 K scenes, and C-off from the 10 offset scenes only. C-all has an unrealistic help: 17
  of its scenes sit exactly at the commanded pose. C-off is the fairer figure.

## 5. Targets (judged once, on T unless stated; not changed later)

"Displacement" = the largest distance of any of the cube's 8 corners between estimate and label.

| Target | Line |
|---|---|
| U1 calibration at the cube | cube corners seen by the label cameras and located with the estimated cameras are displaced by ≤ 0.35 mm |
| U2 S1 reading lines per camera | ≤ 0.25° across the axis, ≤ 0.5° roll, ≤ 1 mm, focal length ≤ 0.5 %. **Expected to fail** (§1) |
| U3 pose on offset scenes | displacement ≤ 0.7 mm in at least 9 of 10, noiseless and nominal |
| U4 pose on all scenes | displacement ≤ 0.7 mm in at least 40 of 44, noiseless and nominal |
| U5 better than the robot belief | on offset scenes the median displacement is below half of that of the commanded pose |
| U6 bias | mean error over the 34 zero-offset scenes ≤ 0.2 mm and ≤ 0.3° on every axis |
| U7 isolation | the guard, the static test and its planted-name control pass |
| U8 nothing else changes | no existing file under `src/rubiknetic/perception/` is edited |

- U1, U3 to U6 are judged with C-off and C-all, both reported; **C-off decides.**
- A scene without a converged pose counts as outside. Scenes are few and tuned on the same rig, so a pass is a development
  result and says nothing about S8a.
- Reported without a line: run time, the number of edge points used, the error of the relative pose between scenes of the same
  orientation (a stand-in for the slip measure), and results per camera set.

## 6. Reporting

Results go to `STEP17_RESULTS.md` and `results_step17_*.json`, with every configuration tried and every missed target.

## 7. To be rendered after PR3 (one MuJoCo job at a time, `mj_forward` only)

| R | Content | Renders |
|---|---|---|
| R1 | **S1 target set, design rig.** The solved cube held by arm A is the target, so the scene does not change. 20 arm poses: cube centre within ±60 mm of (0.5, 0, 0.3) on every axis, tilts up to ±25°, arm B away. Cube offset in the gripper: one unknown draw of ±1.5 mm and 0.5-2°, the same for all 20 poses | 20 x 4 cameras x (metering + exposed) = at most 160 |
| R2 | The same for three moved rigs. Moves of **at most 1.5°** and 1.5 %, because 2-5° is reserved for S8a | at most 480 |
| R3 | **Pose test,** development seeds 34722-34739, two views, every state with an offset (±1.5 mm, 0.5-2°), all 24 orientations drawn from | 18 x 2 x at most 8 = at most 288 |
| R4 | **Slip pairs:** 40 scenes, before and after a move in the grip: 20 allowed (≤ 1 mm, ≤ 2°), 20 harmful (2-4 mm or 4-8°) | 40 x at most 16 = at most 640 |

- Total at most 1,568 renders, about 25-32 minutes at 0.94-1.21 s, in processes of at most 160.
- **Inputs to save:** images, exposure factor, commanded cube pose, robot joint state, gripper pose from joint angles.
- **Labels to save, in a separate file:** the full cube pose matrix (not only the angle), the pose of every camera, the
  intrinsics, the cube-in-gripper transform.
