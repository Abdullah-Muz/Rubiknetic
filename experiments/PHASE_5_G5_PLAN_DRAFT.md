# Phase 5 (G5) Plan DRAFT: camera-derived cube state, verification and recovery

**Status: DRAFT PROPOSAL — NOT APPROVED, NOT IN FORCE.** Nothing in this file is decided, scored, frozen or validated.
- Written 2026-12-10 at `main` `ff6148d`. Documents only: no code was written, no simulation or render was run, no
  package was installed, and no seed is assigned by this file.
- Gate: `docs/VALIDATION_PLAN.md` G5 (lines 84-92). DECISION_LOG gate table: **G5 NOT STARTED**. Phase plan:
  `phases/PHASE_5_PERCEPTION.md` (prerequisite: G4 multi-move autonomy and documented camera/robot conventions).
  `FACT`: G4 is AUTHORISED for design and unscored pilots (P-168) and its pre-registration is a draft not in force
  (`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` revision 2). So G5 cannot be gated before G4 is signed off;
  everything here before §13's last stage is proposed as **unscored G5 preparation**, like D21 and D27, and needs the
  user's authorisation (§18 Q1).
- Every item marked `PROPOSAL` needs the user's decision. Numerical thresholds are **not** set here; under
  VALIDATION_PLAN's threshold policy they go into a versioned pre-registration before any scored data.
- **Labels:** `FACT` (from a record, code, approved decision or the literature note at its stated verification
  level; source given), `INFERENCE` (this draft's reading), `ASSUMPTION` (taken as true for planning, to be checked),
  `PROPOSAL` (a suggestion for the user). No number below is a validated G5 result.
- Literature: only `docs/research/G5_CUBE_STATE_VISION_LITERATURE_2026-11-28.md` (cited "LIT §n", with that note's
  verification levels). No new source was added.

---

## 1. Question and scope

**Question (`PROPOSAL`):** with the G4 classical executor unchanged in its controllers, can a fixed set of simulated RGB
cameras, read by a CPU-only classical estimator, (a) supply the cube state used for planning and verification in
place of simulator cube truth, (b) say UNKNOWN instead of guessing when the views do not determine the state, and (c)
detect injected manipulation failures (missed rotation, slip, pose ambiguity) and select a bounded recovery or a safe
stop — under camera, lighting and pose conditions held out from development?

### 1.1 What G5 would claim (if passed)
- A calibrated camera model whose projections match the rendered images (§5).
- Per-facelet colour and cube/face pose estimates with an explicit confidence and an explicit UNKNOWN (§6).
- Full-state reconstruction from several views (and, if approved, several instants), checked by an independent
  legality validator (§7).
- A runtime decision path that receives no simulator cube truth, shown by static and dynamic tests (§8).
- Detection or safe stop on a registered set of injected failures (§9), on held-out variations (§10).

### 1.2 What G5 does NOT claim (`PROPOSAL`, to be stated with any result)
- No sim-to-real transfer. LIT §5: real/sim error ratios of 1.2-2.5x with domain randomisation and about 30x without
  (OpenAI, full text). Held-out *rendering* conditions are the simulation-only substitute, not evidence of real-camera
  performance.
- No photorealism: MuJoCo's OpenGL renderer, idealised lens unless distortion is added, no motion blur unless added.
- No full solve (G6), no solver choice (DECISION_LOG P-148 open), no turner/stabiliser role swap (as G4 §12 item 2).
- No learned perception model is required or claimed (LIT §7 item 6: no source showed a learned colour classifier
  clearly beating calibrated classical classification plus constraints).
- Detection on n injected instances is not a detection rate (as G4 §4).
- Physical correction of a misaligned layer after a fault is not claimed unless the user adds it to scope (§9.3 tier 3).
- An abstention (UNKNOWN) is a safe outcome, not a correct reading; the abstention rate is reported, not hidden.

## 2. Starting point (`FACT` unless marked)

| Source | What it establishes |
|---|---|
| D21 `experiments/D21_camera_placement/README.md` (UNSCORED, seed 29001) | Visibility from segmentation renders over a grasp and one U move: three cameras see all six faces; the bottom face needs a camera below the cube's height (about 0.15 m above the table); the gripped side faces are about 60 % visible at best. One seed, one U move, 160 x 120, visibility is not recognisability. |
| D27 `experiments/D27_colour_reader/README.md` (UNSCORED; dev 29800-29801, held out 29802-29809) | RGB-only reader (numpy/scipy; no MuJoCo import in `estimator.py`), D21's second camera set at 640 x 480, legality-constrained exact resolution (`legality.py`, in-house, self-tested against `cube_logic` on 200 scrambles), margin-based abstention. Frozen held-out: 10/24 states reported, 10 correct, **0 confident-wrong** (95 % upper bound 0.26), 58 % abstention. Post-hoc pose refinement: 15/24, 0 wrong (bound 0.18), reaching the placement bound. **9/24 held-out states are not identifiable from the visible facelets even with perfect colours** (edges near arm A's grip). Estimator 0.6 s per snapshot (2.1 s with pose refinement). One fixed lighting, no noise or blur, sticker colours equal to the design colours, cube physically solved with re-coloured stickers. |
| D27 camera finding | Projected sticker centres 0.4-0.6 px from segmentation centroids near the nominal pose; 1.3-1.6 px when the cube sat about 1.5 mm off nominal in x; the renderer's `scene.camera` position is the stereo left eye (offset ipd/2 = 34 mm), so the model must use the centre camera. |
| LIT §1, §7 | Proposed two-tier estimator: colour-state acquisition at rest with legality-constrained resolution; tracking of pose/layer angle; a post-turn hypothesis test over {expected, none, ±90°, wrong layer}. Face angle is not readable from one frame of a standard cube (rotational symmetry); OpenAI's full-scramble success fell from 20 % (instrumented Giiker face angles) to 0 % (vision face angles), 10 trials (full text). |
| LIT §1, §7 item 4 | Segmentation renders, geom IDs and `qpos` are simulator truth and must not feed the estimator; usable for audit labels only. |
| `src/rubiknetic/cube_logic/` | Independent oracle: `CubieCube.invariant_violations()` (permutations, twist sum mod 3, flip sum mod 2, parity), `GeometricCube.check_legal_assembly()`, `geometric_to_cubie()`, `observe()` (from cubie poses), `infer_move()`. **There is no facelet-colour to cubie converter in `src/`**; D27's lives in `experiments/D27_colour_reader/legality.py`. |
| G4 executor `experiments/D28_g4_planner/seq_tour.py` | Control flow from robot signals only (`stop_mode`: "robot signals (P-181 R1); oracle audit only"). The oracle reads `ro.observe(d)` (simulator cubie poses) at t0, before each turn, and at the end; `expect["state"]` is initialised from the t0 oracle reading and is used only in `turn_audit` and `state_matches_expected` (audit). Robot-state cube estimates exist: `cube_from_A`, `cube_from_B`, `fuse` (FK + in-grip estimate). |
| G4 isolation evidence | `indep_check.py` (P-181 R1): same tour prefix with every audit reader poisoned; `d.ctrl` hash identical on 193,262 steps and 7 online decisions equal at `2b07614` (G4 draft §7.7). Static controller-blindness test `tests/test_d28_seq_tour_static.py`. |
| G4 records | Per P-185 (1) (branch `p185-seqtour`, `c8f1eaa`, not on `main` at the time of writing): `t0_observed_state`, per-turn `move.observed_state`, `final_observed_state` — **all oracle (audit) readings**. The handoff trace rows (`D26_handoff_pilot/handoff.py` lines 134-142) hold time, phase, support, fingertip forces, gripper-relative positions, gripper angles and core position; **no full `qpos` or cubie poses**. |
| DECISION_LOG P-168 (brief §5) | "keep state to re-render camera views offline after each handoff". `INFERENCE` (code reading above): not implemented in the D26/D28 records, so committed tours cannot be re-rendered from their records alone (§17 item 2). Precedent for a re-render path: `docs/media/make_gif.py` has a `frames` mode that re-renders saved poses. |
| DECISION_LOG P-168 R-3 | If no skill qualifies for RL when the classical G4 pilots end, RL is reported neutral for v1 and "the user decides on (c) or G5 recovery". |
| `pyproject.toml` | Pinned: `mujoco==4.0.1`, `numpy==2.5.4`, `scipy==1.18.1`, Python 3.12; `rl` group (SB3, gymnasium, CPU torch) not installed by default. No OpenCV. |

## 3. Mapping to VALIDATION_PLAN G5 (`PROPOSAL` measurements; thresholds TBD)

| G5 item (lines 86-90) | Proposed measurement / criterion | Evidence today (`FACT`) | Stage (§13) |
|---|---|---|---|
| 1. Calibrated RGB camera extrinsics and image reproduction | Calibration file per camera from an RGB-only procedure, compared with the MJCF/design values; reprojection error of known 3D points vs audit label centroids (px); render determinism (same state, same backend → identical arrays) | D27: design-value pinhole model, 0.4-0.6 px near nominal; no calibration procedure; determinism not measured | S0, S1 |
| 2. Sticker colour / face pose estimation; confidence / unknown | Per-facelet colour with abstention; cube pose (6D) and turned-layer angle with uncertainty; UNKNOWN explicit in every output | D27: colours with abstention (one lighting); translation-only pose refinement; no layer angle | S2, S4, S5 |
| 3. Multi-view reconstruction of necessary facelets; independent legality validation | Fusion across 3 (or 4) cameras and, if approved, across regrasps; every reported state passes a validator built on `cube_logic` and written separately from the estimator; correctness vs audit in scoring only | D27: 3-camera fusion, 9/24 states not identifiable at one instant; legality inside the estimator only | S3 |
| 4. No simulator cubie truth to the final perception-based planner | Architecture rule + static import/name test + dynamic poison test (as `indep_check.py`) **plus a positive control** (decisions must change when only the images change) | G4: control flow independent of the oracle (`indep_check.py`); no camera path exists | S6 |
| 5. Injected failures detected or safe-stopped | Registered failure set CF1-CF7 (§9.2) with expected decision per fault; missed detections zero-tolerance; false corrective actions on clean operations reported | G4 TF1-TF5 detected by robot signals (G4 draft §4.1); none by camera | S4, S5, S7 |
| Pass: correct classification and recovery/stop selection under held-out camera/lighting/pose | Offline classification battery + closed-loop tours, both on held-out variation ranges (§10); confident-wrong zero tolerance with exact binomial bound; abstention reported | none | S8 (scored) |

## 4. Architecture and channels (`PROPOSAL`)

Three channels, as `docs/SYSTEM_ARCHITECTURE.md` lines 76-80 (runtime observation / training privileged / evaluation
audit):

1. **Camera service** (in the simulator process): given the current `mjData`, renders RGB arrays for the registered
   cameras with the trial's visual variation, then applies image-level noise. It returns **only** `uint8` RGB arrays and
   a frame time. No segmentation, no depth (unless the user approves depth, §18 Q7), no geom IDs.
2. **Perception + supervisor** (runtime): reads only RGB arrays, the calibration file, the cube's design constants
   (dimensions, sticker colours as nominal *priors*), robot encoder-derived poses (FK and the in-grip estimates already
   used by `seq_tour`), and its own previous outputs and commanded moves. It outputs a belief and a decision.
3. **Audit** (unchanged from G4): oracle `ro.observe(d)`, G2 per-move checks, support, magnets, edit audit; plus, for
   G5, label renders (segmentation) and the harness's hidden scramble. Read by the verdict script only.

### 4.1 Plug-in points in the G4 executor (`INFERENCE` from `seq_tour.py`; not modified)
| Point in `seq_tour.run` | Today (audit) | G5 addition (runtime) |
|---|---|---|
| t0, after `H0` (`obs0 = ro.observe(d)`; `expect` from it) | oracle state, audit only | full-state acquisition from cameras → belief `B0` (state, margin, unsure facelets, label); planner/sequence check reads `B0`, never `expect` |
| before each turn (`prev = ro.observe(d)` in `do_turn`) | oracle, audit | optional pre-turn view: confirm belief and cube pose before B grasps |
| after each turn (`turn_audit`) | oracle observed move vs commanded | post-turn hypothesis test (§6.3) → continue / REOBSERVE / RETRY / SAFE_STOP |
| after each handoff and reorient (`mark_stage`) | stage record, core position (audit) | state-unchanged check and camera cube pose vs robot-state estimate (`cube_from_A/B`) → slip / pose ambiguity detection |
| SAFE_STOP settle and end (`obs1`) | `state_matches_expected`, label by rule (KNOWN/UNKNOWN) | camera re-observation; label from camera evidence (KNOWN only with a confident legal reading) |

- `INFERENCE`: the G4 record fields `t0_observed_state`, `move.observed_state`, `final_observed_state` should **not be
  replaced**. They are the oracle (audit) readings and remain the ground truth for scoring. G5 adds parallel runtime
  fields (proposed names `t0_camera`, `move.camera`, `stage.camera`, `final_camera`, each holding state or null,
  margin, unsure facelets, label, image hashes, latency). Only these may feed decisions; the verdict compares them
  with the audit fields.
- `INFERENCE`: G4's rule P-181 R1 ("robot signals only") would have to become "robot signals and camera images only".
  That is a change to an approved rule and needs the user's decision (§18 Q5).
- `INFERENCE`: in G4 the executed sequence is drawn by the harness from a seed and the start is solved, so the
  "planner" never needs the cube state. For G5 item 4 to be meaningful, some planning decision must depend on the
  camera state (§9.4 and §18 Q4).

## 5. Item 1: camera model, calibration, image reproduction (`PROPOSAL`)

### 5.1 Camera definition
- Start from D21/D27's second set: (azimuth, elevation) = (60, −30), (270, +15), (240, −60) at 0.6 m from
  (0.5, 0, 0.30) m, 640 x 480. Option: a fourth camera aimed at arm A's side and the D face (D27 remedy 1), decided
  after S3 (§18 Q3).
- Options for the definition: (a) free cameras as in D27 (no model change); (b) fixed MJCF `<camera>` elements in the
  scene (visual only). (b) puts intrinsics and extrinsics in the model file and its hash. Either way a
  **physics-invariance check** is required (as the sticker check of P-110): `d.ctrl` and state trajectories bitwise
  equal with and without the cameras.
- `ASSUMPTION`: cameras have no mounts or cables in the scene (D21 limitation); stated with any result.

### 5.2 Calibration (two levels)
- **L0 design calibration:** intrinsics (fovy, resolution → focal length, principal point) and extrinsics read from
  the model by a calibration script and written to a versioned calibration file. Perception reads only that file.
  D27's left-eye pitfall is a test case: the file must hold the centre camera.
- **L1 RGB-only calibration:** a visual-only calibration target (options: a fixed fiducial board in the scene that is
  visible only in calibration renders; or a target carried by an arm to FK-known poses, hand-eye style) imaged from
  each camera; extrinsics solved from RGB only (PnP from detected corners); compared with L0. The target must not be
  present in task renders, or it must be shown physics-invariant.
- `PROPOSAL` acceptance quantities (thresholds TBD): L1 vs L0 rotation (deg) and translation (mm) per camera;
  reprojection RMS (px) of the target corners.
- **Drift:** a held-out condition perturbs a camera's extrinsics without updating the file (a "bumped camera"); the
  runtime must detect it from a reprojection residual on the cube's own geometry (sticker grid / border) and say
  UNKNOWN rather than read colours from wrong pixels (CF7, §9.2).

### 5.3 Image reproduction (two readings of the checklist wording; §18 Q2)
- **(a) geometric reproduction:** project known 3D points (sticker centres and corners in the audit cube pose, target
  corners) with the calibration file and compare with the audit label centroids from segmentation renders, px error
  by camera and by viewing angle. D27 did this at t0 only (0.4-0.6 px).
- **(b) render reproducibility:** the same saved `mjData` state rendered twice in one process, in two processes, and
  after a restart gives identical arrays (or a bounded difference, reported); renderer backend and GL strings
  (`MUJOCO_GL=egl` in D21/D27) recorded per run. `INFERENCE`: pixel identity across GL drivers or machines is not
  assumed; if it fails, scoring must use stored images, not re-renders.

## 6. Item 2: facelet colour and face pose, with UNKNOWN (`PROPOSAL`)

### 6.1 Colour
- Baseline: D27's estimator (RGB patch sampling inside projected stickers, ring test for the black border, per-(camera,
  face) albedo gain model with clipping, legality-constrained exact resolution, margin abstention).
- Changes to test before any freeze, each on development data only: pose refinement on by default (D27's post-hoc
  variant; must be re-validated on fresh held-out data because it was chosen after seeing held-out failures); a
  white-balance / light-colour term for lighting variation (D27 had one lighting); explicit occlusion gating.
- Output per facelet: colour or UNKNOWN, cost margin, number of accepted samples and cameras. Output per state:
  best legal state or ABSTAIN, state margin, unsure facelets, identifiability flag (are the visible facelets enough
  even with perfect colours?).

### 6.2 Pose and layer angle
- Cube pose: start from D27's RGB-only translation search; extend to rotation (core rotation in arm A's pinch is the
  G3 RCA mechanism, P-166, and G2's audit limit is 2.0°). Prior from the robot-state estimate (`cube_from_A/B`);
  camera minus robot-state difference is the slip signal (§9).
- Turned-layer angle: from the sticker-grid / cubie-edge geometry of the turned layer, modulo 90° (LIT §7 item 1(b)).
  The quarter-turn count comes from the belief plus the commanded move, never from an absolute face angle (LIT §7
  item 2: centre-sticker symmetry).
- Uncertainty: per estimate, a residual-based confidence; UNKNOWN when the fit is poor or the views are insufficient.

### 6.3 Post-turn hypothesis test
- Hypotheses for a commanded move X: {X, none, X2/over-rotation, X' , a wrong-layer move, misaligned (not at a lattice
  angle)}. Score each by the colour cost of the visible facelets plus the layer-angle estimate.
- Decision: accept X only if its margin over every alternative exceeds a registered threshold; otherwise REOBSERVE
  (bounded), then SAFE_STOP with label UNKNOWN. A confident non-X answer is a detected failure (§9).
- `INFERENCE` (LIT §4): a post-turn check needs only enough visible facelets to separate a small hypothesis set; it
  does not need all 54 facelets.

## 7. Item 3: multi-view reconstruction and independent legality validation (`PROPOSAL`)

### 7.1 Reconstruction
- Per instant: sum colour costs over cameras (D27).
- Across instants (only if approved, §18 Q3): carry evidence through moves the belief accepts. `FACT` (D27): carrying
  evidence through the *commanded* U move did not help, because U does not move the hidden edges, and it assumes the
  move happened. Carrying evidence through **handoffs** (the logical state should not change; the hidden faces change)
  is the remedy the G4 brief §5 proposed. It is valid only if each handoff was verified state-unchanged, so fusion must
  be conditioned on the §6.3-style check passing.

### 7.2 Independent legality validation
- `FACT`: D27's `legality.py` is *inside* the estimator (the estimator returns the cheapest legal state), so a legality
  check by the same code is not independent.
- Proposal: a separate validator that maps the 54 reported facelet colours to a `GeometricCube` (cubie positions and
  integer rotations), then calls the existing `cube_logic` checks: `check_legal_assembly()`, `geometric_to_cubie()`,
  `invariant_violations()`. The facelet-to-cubie mapping is written from `cube_logic`'s conventions (`FACE_NORMAL`,
  `HOME_POSITIONS`, `notation.py`), not from D27 code; tests: round trip on random reachable scrambles
  (`random_scramble`), rejection of twisted corners, flipped edges, parity swaps, mirrored corners, duplicated and
  missing cubies (as D27 `selftest.py`).
- Where it would live (`src/rubiknetic/cube_logic/facelets.py` or an experiment folder) is a code decision for later
  (§18 Q11); nothing is added now.
- Additional runtime consistency checks: centre colours consistent with the core orientation implied by the robot
  state; colour counts; agreement with the belief propagated by accepted moves.
- `INFERENCE`: legality is not correctness. A misread can be legal. Correctness is measured against the audit state in
  scoring; at runtime the only guards are margins, identifiability and agreement with the propagated belief.

## 8. Item 4: isolation of simulator truth (`PROPOSAL`)

### 8.1 Enforcement
1. Module boundary: the perception and supervisor modules import no `mujoco`, no `rubiknetic.cube_physics` (readout,
   rig), no `cube_logic.observe`; they receive arrays and dicts, not `mjModel`/`mjData`. D27's `estimator.py` already
   imports no MuJoCo (`FACT`).
2. The camera service returns RGB only; a test asserts its output keys and dtypes.
3. The hidden scramble (if the start is scrambled, §9.4) is held by the harness/audit only; the planner's first state
   is the camera belief `B0`.
4. Option (cost to estimate in S6): run perception + supervisor in a separate process that receives image arrays over
   a pipe, so it cannot read simulator memory at all.

### 8.2 Tests (analogous to G4's `indep_check.py` and static test)
1. **Static test** (as `tests/test_d28_seq_tour_static.py`): AST scan of perception/supervisor code for forbidden
   imports and names (`qpos`, `xpos`, `geom_`, `CubeReadout`, `observe`, segmentation calls); mutation-checked (a
   planted forbidden read must make the test fail).
2. **Poison test** (as `indep_check.py`): same episode twice; in the second, every audit reader (oracle poses, lattice
   residual, label renders, hidden scramble object) returns corrupted values from its own RNG. Required: `d.ctrl` hash
   per step and all decisions (supervisor and robot-signal) identical.
3. **Positive control (new, `PROPOSAL`):** the poison test passes trivially if the supervisor ignores everything. So
   also run a variant that changes **only the images** (e.g. the sticker re-colouring of a different legal state, or a
   blacked-out camera) and require that the camera belief and the downstream decision change as predicted. Without this,
   item 4 is not demonstrated to be about a perception-based planner.
4. Limit stated (as `indep_check.py`'s docstring): corrupted readers prove the readers are not consumed; a direct read
   of simulator arrays inside runtime code is caught only by the static test or process separation.

## 9. Item 5: injected failures and expected behaviour (`PROPOSAL`)

### 9.1 Injection rules
- As G4: faults act on controller targets or parameters, never on cube state during execution. Camera-side faults act
  on rendering or image parameters only (no physics). Setup-time changes (before t0) are allowed only as declared
  episode setup, logged as `D26_handoff_pilot/handoff.py` does for its whole-cube setup rotation (`sim.log_setup`).
- Each fault is placed at a registered operation (G4 D7 analogue) and run on both holds.
- G4's robot-signal rules (jam_stop, R2, A2/I1, A7d) stay active. A G5 fault is chiefly of interest when robot signals
  do **not** catch it; the record shows which channel detected it first.

### 9.2 Candidate fault set
| ID | Fault (injection) | What the camera should see | Expected decision | Label |
|---|---|---|---|---|
| CF1 missed rotation | B's commanded roll set to 0° while the supervisor expects X (controller target) | hypothesis "none" | detect; RETRY once (tier 2) or SAFE_STOP (tier 1) | KNOWN if the reading is confident |
| CF2 over-rotation | roll to 180° for a quarter-turn command | hypothesis X2 | detect; REPLAN from camera state (tier 2) or SAFE_STOP | KNOWN |
| CF3 under-rotation | roll stopped at an intermediate angle (value set in development; `INFERENCE`: the magnets may pull the layer back or forward, so the outcome must be measured) | misaligned layer, or none / X after magnet settle | SAFE_STOP if misaligned; else as CF1 / accept | UNKNOWN if misaligned |
| CF4 slip in arm A's grip | A's grip force lowered during B's turn (controller parameter) | camera cube pose departs from the robot-state estimate beyond a threshold; state may be unchanged | REOBSERVE then SAFE_STOP (or continue if the pose change is below the registered limit and the state is confirmed) | KNOWN / UNKNOWN by reading |
| CF5 wrong layer | B's turn grasp at G2's two_layer depth (G4 TF3, jam_stop is expected first) or a target swap to the adjacent layer | wrong-layer hypothesis | SAFE_STOP (or REPLAN, tier 2) | by reading |
| CF6 pose ambiguity | setup-time whole-cube rotation by a multiple of 90° about the pad axis (declared setup), or arm postures that occlude the needed faces | centre colours inconsistent with the expected orientation / insufficient views | UNKNOWN → REOBSERVE (bounded) → SAFE_STOP; never a confident wrong state | UNKNOWN |
| CF7 camera faults | one camera blacked out; extreme lighting; bumped camera (extrinsics perturbed, file unchanged) | reprojection residual high, samples rejected | UNKNOWN for affected facelets; full state only if still identifiable | by reading |

- G4's TF1-TF5 are re-run with the camera path on, to show that camera checks do not change the robot-signal
  decisions on those faults (and to label the post-stop state from camera evidence).
- Clean operations: every camera-triggered REOBSERVE, RETRY, REPLAN or SAFE_STOP on a clean operation is a **false
  corrective action**, reported (Phase 5 task 6), and a SAFE_STOP in a clean tour fails it (G4 D4 analogue; §18 Q9).

### 9.3 Recovery scope tiers (user decision, §18 Q6)
- **Tier 1 (minimum):** detect, label, bounded REOBSERVE, SAFE_STOP. No physical correction.
- **Tier 2 (logical recovery):** when the camera confidently reads a lattice-aligned state different from the
  expected one (CF1, CF2, CF5), RETRY the missed move once or REPLAN a short corrective sequence from the camera state.
  Needs a planner that accepts an arbitrary state (§9.4). G4 has no replanning (P-181 Q3).
- **Tier 3 (physical correction):** realign a misaligned layer (CF3). A new manipulation skill; not proposed for G5
  v1. P-168 R-3 names "G5 recovery" as a possible place for RL if RL is otherwise neutral; this draft assumes no RL.

### 9.4 A planning decision that depends on the camera (§18 Q4)
- Option A: camera-gated G4 tours. The drawn sequence is executed as in G4, but the supervisor's belief starts from
  the camera at t0 and every continuation is gated on camera verification. Cheap; the "planner" decision is only
  continue/stop.
- Option B: short camera-driven solves. The harness sets up a hidden state a few moves from solved; the supervisor
  reads it from the cameras and plans the return to solved with an in-house bounded search (for a few moves a
  bidirectional search is small; `INFERENCE`, to be measured), then executes with the G4 planner/compiler. A misread
  produces wrong moves, caught by the audit. This makes item 4 concrete and prepares G6 without choosing G6's solver.
- How the hidden start state is produced: (i) visual-only sticker re-colouring of a physically solved cube (D27's
  method; physical turns then permute the re-coloured cubies, so the displayed state is scramble then executed moves;
  D27 checked this for one U move, 30/30); (ii) a physically scrambled assembly built at setup (`FACT`: the frozen
  scene always builds a solved cube; whether M7's magnets and pieces allow a non-home setup is unknown); (iii) the
  robot executes the hidden scramble physically first (expensive: about one G4 tour per trial). Decision §18 Q8.

## 10. Held-out camera / lighting / pose variations (`PROPOSAL`)
- Factors: light count, direction, intensity, colour; ambient level; sticker material hue/saturation/value and gloss
  within a stated tolerance of the design colours; camera extrinsic jitter (with and without recalibration) and fovy
  tolerance; image noise, gain, white-balance shift, blur; cube start offset and rotation in the grip (G2 start draw
  ranges and beyond); arm postures (naturally varied by the planner's grasps); background/table colour.
- `ASSUMPTION` (to verify against MuJoCo 4.0.1 documentation in S0): light, material and camera parameters can be
  changed per trial through visual model fields without affecting dynamics; the physics-invariance check of §5.1 is
  run for every visual factor regardless.
- Split: development ranges vs held-out ranges, registered before development starts. Held-out contains both
  interpolation (inside the development ranges, unseen draws) and extrapolation (outside them); results reported
  separately. The estimator and every threshold are frozen before held-out data are rendered (D27's rule).
- LIT §5 (`INFERENCE`): a result on one render setting says little about robustness; D27's single-lighting result is
  therefore a feasibility signal only.

## 11. Pass criterion and candidate metrics (`PROPOSAL`; thresholds TBD in a pre-registration)
- "Correctly classifies tested states" (VALIDATION_PLAN): proposed reading, for the user to confirm (§18 Q10): **zero
  confident-wrong states** (zero tolerance; one-sided exact 95 % bound reported, `INFERENCE`: about 3/n for 0/n, so
  bounding the rate near 1 % needs about 300 states), with abstention reported and capped by a registered maximum;
  plus zero missed detections on injected faults.
- Metrics (LIT §7 item 5): per-facelet accuracy on reported facelets and facelet abstention; state abstention;
  confident-wrong state rate; post-turn hypothesis confusion matrix; detection on CF1-CF7 and false corrective actions
  on clean operations; cube pose error and layer-angle error vs the audit; calibration error; CPU latency per
  observation; render time per image.
- `INFERENCE`: large-n classification is cheap offline (renders of saved states), closed-loop tours are expensive.
  Proposed split: an **offline classification battery** (many saved states × held-out variations) for the
  classification claim, and a **small closed-loop block** (clean camera-gated tours + fault tours) for decisions and
  isolation. Sizes are the user's decision after the pilots (§18 Q12).

## 12. Seeds: development vs scored handling (`PROPOSAL`; no ranges chosen here)
- **Seeds to be assigned by the user.** This draft picks no ranges.
- Proposed structure: (1) development on already-used development material where possible (precedent: P-173 let G4
  development reuse an already-used reserve; candidates here are D27's 29800-29809 renders and the recorded G4
  development tours 28128/28129, re-simulated; reuse needs the user's confirmation);
  (2) a fresh unscored pilot block; (3) a fresh scored block never used anywhere, confirmed by a recorded unused-seed
  search at the freeze (as G4 §3.4).
- Separate, registered derivation rules for each random stream from the trial seed (physics start draw, hidden
  scramble / sequence draw, visual variation draw, image noise), each with its own offset (as G4's sequence draws
  `s + 500000`), so that the visual draws are reproducible and disjoint between development and held-out.
- D27's held-out seeds 29802-29809 have been seen and are development material for G5 (`INFERENCE`).

## 13. Staged feasibility experiments (`PROPOSAL`; each unscored, small and falsifiable; stop and report on failure)
None runs before the user authorises it and before memory is available (a WSL experiment is running now; P-185 (3):
the other project's jobs are not paused).

| Stage | Question (falsifiable) | Method | Stop / report rule |
|---|---|---|---|
| S0 render cost and determinism | Is per-image render time small against a tour, and are renders reproducible? | One saved G2-scene state; 3-4 cameras at 640 x 480; time per render, peak RSS, repeat-render identity in and across processes; record GL backend strings | If renders are not reproducible, scoring uses stored images; if render time is large (threshold set with the user), reduce resolution/cameras before going on |
| S1 calibration | Does RGB-only L1 calibration recover the design extrinsics, and does reprojection match labels? | Visual-only target; PnP; reprojection vs segmentation centroids | Report errors; if L1 cannot match L0 within a small tolerance, use L0 and state it as a limitation |
| S2 lighting robustness of the D27 reader | Does the D27 reader keep 0 confident-wrong under development lighting/noise variation? | Re-render D27's development states under varied visuals; frozen D27 estimator, then the variant with a light-colour term | Any confident-wrong state → stop, RCA from images before any change |
| S3 state snapshots and views across regrasps | Do handoffs expose the 4-5 hidden facelets so the full state becomes identifiable? | Re-simulate recorded tours 28128/28129 with a state-dump hook at every stage (verified non-intrusive by `d.ctrl` hash equality, as `indep_check.py`); render each stage; placement bound and reader per stage and accumulated | Report the fraction of stages identifiable alone vs accumulated; if still not identifiable, the fourth-camera option goes to the user |
| S4 post-turn hypothesis test | Does the test separate expected / none / ±90 / X2 / wrong layer / misaligned on the visible facelets? | Offline: renders from S3 states plus controller-target fault runs on development seeds (CF1-CF3, CF5) | Report confusion matrix; any confident wrong hypothesis → stop |
| S5 pose and slip | Does camera pose minus robot-state pose detect CF4 slips that the audit sees, without false alarms on clean stages? | S3 clean stages + CF4 development runs | Report both distributions; threshold proposed only if they separate |
| S6 isolation harness | Do the static test, poison test and positive control behave as specified? | One development tour prefix with the camera path in the loop | Any decision change under poison, or no change under the positive control → stop |
| S7 closed-loop development | Do camera-gated tours run end to end, with CF1-CF7 and TF1-TF5? | Development seeds; tier 1 first | Report false corrective actions and detections; then a G5 pre-registration draft |
| S8 scored | Pre-registered, reviewed and frozen (as G2/G4) | Fresh scored block, held-out variations | Only after G4 sign-off and the user's approval |

## 14. Rough compute estimate (CPU-only, headless)
- `FACT` inputs: G4 six-move tour 134-135 min wall measured (two in parallel, 3c); wall model about 175 min for the
  allowed set's mean of 14.57 handoffs and 5.87 reorients (G4 draft §0.3, §6); D27 estimator 0.6 s per 3-camera
  snapshot (2.1 s with pose refinement); D27 render jobs 217-450 s per seed for three snapshots **including** the
  simulation, with other jobs on the CPU; D21 about 10 min for 97 cameras × 6 snapshots × 2 segmentation renders at
  160 × 120. **Render time per 640 × 480 image is not measured** (S0).
- `INFERENCE`: observation points per tour ≈ 1 (t0) + 2 × 6 (pre/post turn) + 14.6 (handoffs) + 5.9 (reorients) ≈ 33.
  Estimator time ≈ 33 × 0.6-2.1 s ≈ 20-70 s per tour, under 1 % of a tour. Rendering adds 33 × (number of cameras) ×
  (render time); with 3 cameras it is under about 5 % of a tour if a render takes under about 1.5 s. This depends
  entirely on S0.
- `INFERENCE`: S3 re-simulation costs about one tour's wall time per recorded tour (about 2.2-2.9 h each, two tours),
  plus renders. After states are saved, every visual variation sweep costs renders + estimation only.
- `ASSUMPTION` for scale only (not a proposed size): a closed-loop block of 20 clean + 10 fault tours run one at a
  time (G4 D11 analogue) would take about 30 × 2.2-2.9 h ≈ 65-90 h wall; Option B (§9.4) with physically executed
  scrambles would roughly double per-trial time.
- Memory: peak RSS per tour is being measured in G4's D10 pilot (P-185 (1)); rendering adds a GL context per process
  (to measure in S0). The free-memory refusal rule of G4 §7.3 would carry over.

## 15. Dependencies (`PROPOSAL`; nothing installed)
- S0-S6 need **no new package** (`INFERENCE`): D27 runs on numpy/scipy and MuJoCo's renderer; images can be kept as
  `.npz`; D27 has its own PNG writer.
- Possibly needed, each pinned only when introduced, with version and licence verified at that time (no version is
  proposed here):
  - OpenCV (e.g. a headless wheel) — only if the user keeps the master spec's "OpenCV baseline" (§9.2) literally, or
    for PnP/corner detection in S1 (§17 item 3; §18 Q7);
  - a video encoder (system ffmpeg or a Python wrapper) for the phase plan's "video examples with synchronized logs";
  - system GL/EGL libraries in WSL (not managed by `uv`): record driver and renderer strings per run.
- Not proposed: PyTorch or learned models (LIT §7 item 6); a GPL-licensed solver or verifier (Kociemba's `verify()`
  is GPL-3.0 and used as a reference only, LIT §2.1).

## 16. What G5 must feed G6 (`docs/VALIDATION_PLAN.md` G6; `PROPOSAL`)
- A frozen perception + supervisor interface whose t0 output is a full camera-derived state of an **arbitrary legal
  scramble** (G6: "legal scrambles generated from independent symbolic oracle"; "system observes, plans and executes").
- Verification of every turn, handoff and reorient with traced camera evidence (G6: "all ... state verifications
  traced").
- A measured false-corrective-action rate per check. `INFERENCE`: G6 solve tours are longer than six moves, so a small
  per-check false-alarm rate compounds over many checks per solve; G5 must report it per check type.
- The recovery state machine and its limits (tier reached), so G6 does not need a hidden mid-episode reset.
- Throughput (render + estimate per observation) for G6 compute planning; the isolation tests reusable at G6 scale.

## 17. Gaps and contradictions found in the sources (for the user)
1. Phase 5's prerequisite is G4 passed; G4 is not signed off. G5 preparation would run in parallel (as D21/D27 did
   during G2) only with an explicit authorisation.
2. P-168 asked to keep state to re-render camera views after each handoff; the D26/D28 records keep no full state
   (`handoff.py` trace rows). Re-rendering needs deterministic re-simulation with a state-dump hook (S3).
3. Master spec §9.2 says "OpenCV baseline"; the only reader so far (D27) uses numpy/scipy, not OpenCV.
4. VALIDATION_PLAN G5 item 1 "image reproduction" is undefined (geometric reprojection or render reproducibility?).
5. VALIDATION_PLAN G5's pass line does not say whether an abstention counts as a correct classification.
6. G4's records name oracle readings `observed_state`; for G5 they are audit truth, not runtime observations. The
   name invites confusion; G5's runtime fields need distinct names.
7. `cube_logic` has no facelet-colour converter; the independent validator needs one written separately from D27.
8. The frozen scene always builds a solved cube (D27); a physically scrambled start is not available today.
9. Phase 5 task 5 lists REPLAN; G4 has no replanning (P-181 Q3), and no state-input planner exists.
10. D27's pose-refinement result is post-hoc on its held-out seeds; it needs a fresh held-out check.

## 18. Open questions for the user
1. **Authorisation:** may G5 preparation (S0-S7, unscored) run in parallel with the G4 pre-registration, as D21/D27 did
   during G2, or must it wait for G4's sign-off? And when, given the shared machine (P-185 (3))?
2. **"Image reproduction":** geometric reprojection (§5.3 a), render reproducibility (§5.3 b), or both?
3. **Camera set:** keep D27's three cameras and rely on views across regrasps, or add a fourth camera toward arm A's
   side / the D face, or read the state before arm A's grasp? Decide after S3?
4. **Planning decision under test (item 4):** Option A (camera-gated G4 tours) or Option B (short camera-driven solves
   with an in-house bounded search), §9.4?
5. **Rule change:** may camera images become a runtime decision input beside robot signals (amending P-181 R1 for G5)?
6. **Recovery tier:** tier 1 only, or tier 2 (RETRY / REPLAN from a confident camera state)? Tier 3 out of scope? Is
   G5 recovery the place for RL if RL stays neutral (P-168 R-3), or is G5 classical only?
7. **Sensors and tools:** RGB only, or depth allowed (master spec: optional)? Is OpenCV required as "the baseline", or
   only where needed (S1 PnP)?
8. **Scrambled starts:** visual re-colouring of a solved physical cube (D27 method, disclosed), a physically
   scrambled setup (feasibility unknown with M7), or robot-executed hidden scrambles (expensive)?
9. **Clean-tour rule:** does a camera-triggered REOBSERVE count as allowed (reported) and a camera-triggered SAFE_STOP
   as a failure, as G4 D4 does for retries and stops?
10. **Pass reading:** zero confident-wrong states plus a registered maximum abstention rate — is that the intended
    meaning of "correctly classifies tested states"?
11. **Validator location:** a new module under `src/rubiknetic/cube_logic/` (shared with G6) or an experiment folder?
12. **Evaluation split and sizes:** offline classification battery plus a small closed-loop block (§11)? Sizes to be
    set from the pilots.
13. **Seeds:** which already-used development material may G5 reuse (D27 seeds, the 28128/28129 records), and which
    fresh blocks will the user assign for the pilot and the scored run?
14. **Variation ranges:** who sets the development vs held-out ranges of §10 (proposed: drafted from S2, approved by
    the user before any held-out render)?
15. **Camera definition:** free cameras (no model change) or fixed MJCF cameras (model change with a physics-invariance
    check)?
16. **Compute budget:** a cap for G5 like P-168 R-5's caps for G4?

## 19. Limitations of this draft
- Planning text only; every number cited is from an existing record or the literature note, none from new runs.
- The literature note is a first-pass search (its §10); no source covers robot-gripper occlusion or MuJoCo-based cube
  perception (its §9).
- The plug-in points in §4.1 come from reading `seq_tour.py` at `main` `ff6148d`; the P-185 (1) branch was not read in
  detail.
- Compute figures in §14 are scale estimates; render cost is unmeasured.
