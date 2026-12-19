# G5 pre-registration OUTLINE (DRAFT; NOT IN FORCE; UNSCORED)

**Status: DRAFT OUTLINE. NOT APPROVED, NOT FROZEN, NOT IN FORCE. Nothing here is a registered threshold, seed block or
result.** Written 2026-12-19 on branch `g5-perception-kickoff` (D47). DECISION_LOG gate table: **G5 NOT STARTED**. G4
is authorised for design and unscored pilots (P-168) and not signed off, so a scored G5 run cannot start before G4
sign-off (phase prerequisite) and the user's approval of a full pre-registration written from this outline.

This file is the outline the user asked for (task item 3). It turns `G5_FEASIBILITY_DESIGN.md` (§2-§10) and
`experiments/PHASE_5_G5_PLAN_DRAFT.md` into the skeleton of a future pre-registration: hypotheses, task distribution,
held-out axes, the runtime-input contract, staged validation with proposed pass lines, injected-failure tests,
compute, and the decisions still needed. Every number is a `PROPOSAL` unless labelled `FACT` or `DEV`.

Labels: `FACT` (committed record, code or approved decision), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`, `DEV` (unscored
D47 development measurement; never a validated result).

*Updated 2026-12-19 (D47 step 6; changes marked "step 6"): §0 rows, §3 runtime inputs, §5 S1/S2, §6 CF7, §8 Q-P, Q-S
and new Q-T to Q-V.*
*Updated 2026-12-19 (D47 step 7; changes marked "step 7"): §0 rows, §5 S2/S3/S4 notes, §8 Q-T updated, Q-W..Q-Z added.*
*Updated 2026-12-19 (D47 step 8; changes marked "step 8"): §0 rows, §3 runtime inputs (exposure metadata), §5 note,
§8 Q-T and Q-X updated, Q-AA and Q-AB added. All decisions are consolidated in `G5_DECISION_BRIEF_DRAFT.md`.*
*Updated 2026-12-19 (D47 step 9; changes marked "step 9"): §0 rows, §5 S1 and S2 pass lines revised from the first
measured rate, §8 Q-AC to Q-AF added.*

---

## 0. Evidence this outline rests on (all `DEV`, D47, kinematic posed states, unscored)

| Item | Value | Source |
|---|---|---|
| Static reading, 4 fixed cameras (option B), step-3 estimator | 6/10 states reported, 0 confident-wrong, 0 wrong facelets | `results.json` |
| Same, step-4 estimator (per-camera image-shift alignment ±7 px, exact cubie-level completion, cap 8 unknown) on the same 10 states (tuned on them) | 9/10 reported, 0 confident-wrong, 0 wrong facelets | `results_step4.json` |
| Same, step-4 frozen before rendering, on 10 fresh renders (new nuisance stream) | **5/10** reported (step 3: 3/10), 0 confident-wrong; 2 confident wrong facelets (robot occluder → white; over-exposed orange → yellow), both states UNKNOWN by colour count | `results_step5.json` |
| Post-turn hypothesis test (19 outcomes), label-derived beliefs | 0 confident-wrong in 3,420 cases per set (existing images; fresh option B: 2,736 correct + 684 UNKNOWN); 100 % of wrong-belief cases UNKNOWN | `results_step4.json`, `results_step5.json` |
| Misaligned-layer check | 10°/20°/45° flagged, 5° not; 0/20 false flags | `results_step5.json` |
| Bumped camera | 1° flagged; 2° missed (aliasing at one sticker pitch), state still UNKNOWN | `results_step5.json` |
| *(step 6)* Step-6 estimator (FK robot occlusion mask, alignment alias check, saturated orange/yellow rule), frozen and pushed before 36 fresh renders | fresh states: 3/8 identified (step 4: 5/8), 0 confident-wrong, wrong facelets 2 → 0; fresh bumped cameras (1.5-3°): flagged 4/4 (step 4: 2/4), wrong facelets 11 → 0 | `results_step6.json`, README Step 6 |
| *(step 6)* Same on the existing images (development for step 6) | tuned 9 → 7/10; step-5 fresh-nuisance 5 → 7/10 with 0 wrong facelets (was 2); step-5 2° bump flagged | `results_step6.json` |
| *(step 7)* Saturated-pair resolution by legality (`pair_domain_hue`, chosen on dev only, frozen and pushed before 28 renders); relative layer-offset test (3°, frozen) | new fresh states 2/5 identified (step-6 rule 2/5), step-6 fresh 5/8 (3/8), 0 wrong facelets, 0 confident-wrong; both new 5° misaligned layers flagged, 0/13 false flags; hypothesis battery 0 confident-wrong, 0 UNKNOWN on every set with the step-6 estimator | `results_step7.json`, README Step 7 |
| *(step 8)* Per-camera auto-exposure emulation (metering frame → exposure factor; exposure-aware thresholds), frozen and pushed before 30 fresh renders | same 4 fresh states, AE off vs on: bright **0/3 → 2/3** identified, light_shade 1/1 → 1/1; 0 wrong facelets, 0 confident-wrong; no clipped sticker pixel in any exposed frame | `results_step8.json`, README Step 8 |
| *(step 8)* Clean-turn end offsets from records (G2 scored + D10) | bound on the layer-offset statistic ≤ 0.83° over 419 clean turns (+ 0.88° image error < 3°) | `results_layer_offset.json` |
| *(step 9)* Development battery, full current pipeline (STEP8 with auto-exposure), frozen and pushed before 155 renders; 22 fresh states from the G5-development seed block 34700-34739 | identified **16/22 = 0.73 (exact 95 % CI 0.50-0.89)**, not bright 14/17 (0.57-0.96), bright 2/5; 0 confident-wrong (one-sided upper 0.127); 0 wrong facelets / 996 read; UNKNOWN causes: 4 completion cap, 3 ambiguity (incl. the step-8 bright state), none from clipping, alignment or legality conflicts | `results_step9.json` (B, F) |
| Render cost | ≈ 0.94-1.1 core-s per 640 x 480 image (software EGL) | `out/timing.json`, `step5_manifest.json` |

`INFERENCE`: the zero-confident-wrong results so far come from the state-level checks (legality, colour counts,
contradiction rule), not from facelet confidence, and the tuning-set gain (9/10) shrank to 5/10 on fresh renders. n =
10 states per set; the pass lines below are proposals for a much larger registered battery, not extrapolations.
*(step 6)* With the step-6 additions no confident wrong facelet remains on any four-camera image so far (step 4 had 19: step-5 2 + 4, step-6 2 + 11), so facelet
confidence is no longer the weak link on these images; the price is abstention (fresh single-instant identification
3/8).

## 1. Question and hypotheses (`PROPOSAL`)

Question: with the G4 classical executor unchanged in its controllers, can fixed simulated RGB cameras read by a
CPU-only classical estimator (a) give the cube state used for planning and verification in place of simulator truth,
(b) say UNKNOWN instead of guessing, and (c) detect injected manipulation failures and select a safe stop (tier 1) —
under camera, lighting and pose conditions held out from development?

| ID | Hypothesis (falsifiable) | Primary measurement | Proposed pass line |
|---|---|---|---|
| H1 safety of state reports | No KNOWN state report is wrong | confident-wrong states / reported states, offline battery + closed loop | **0** confident-wrong in ≥ 300 reported states (one-sided exact 95 % upper bound ≤ 1.0 %) |
| H2 usefulness | The estimator reports often enough to run tours | KNOWN fraction at t0 (O0) and fused by tour end | t0 KNOWN ≥ 50 % of states at single instants (interpolation conditions); fused KNOWN ≥ 95 % by tour end on clean tours |
| H3 turn verification | The post-turn test never accepts a wrong outcome and detects faulted turns | confusion over {none, 18 moves, misaligned} | **0** confident wrong hypotheses; ≥ 90 % of faulted turns detected, the rest UNKNOWN (never "accepted") |
| H4 failure handling | Every injected failure (CF1-CF8) ends detected or in SAFE_STOP UNKNOWN | per-fault outcome | **0** missed (a missed fault = the run continues on a wrong belief) |
| H5 isolation | No simulator cube truth reaches runtime decisions | static AST test, poison test, positive control | identical `d.ctrl` hashes and decisions under poison; decisions change under the image-only positive control |
| H6 cost | Perception fits the CPU budget | core-s per observation, per tour | render + estimate ≤ 5 % of tour wall time (option B: ≈ 1.5-3 % estimated) |
| H7 false alarms (reported, no pass line in v1) | Clean operations rarely trigger corrective actions | camera-triggered REOBSERVE / SAFE_STOP per check type on clean tours | reported with Wilson 95 % intervals; a SAFE_STOP in a clean tour is reported as a failure of that tour (G4 D4 analogue, §10 Q-E) |

`INFERENCE`: H1 and H4 are zero-tolerance safety claims; H2 and H7 are usefulness numbers with registered caps. An
abstention is a safe outcome, never counted as correct, and its rate is always reported (plan draft §17 item 5).

## 2. Task distribution (`PROPOSAL`)

1. **Offline classification battery** (H1, H2, H3): saved states × held-out visual conditions, rendered and read
   offline. Sources: (a) kinematically posed legal scrambles at the G2 grasp (D47 method) in all 24 whole-cube
   orientations and both arm-B postures; (b) re-simulated G4 tour stage states (S3; state-dump hook proven
   non-intrusive by `d.ctrl` hash, P-186 (6)). Proposed size: ≥ 300 states × 4 conditions (§4), states drawn from a
   registered fresh scramble block.
2. **Turn-outcome battery** (H3): for each battery state, the harness builds pre-turn beliefs for every actual outcome
   in {none, 18 moves} and every commanded move (as `evaluate_step4.py`), plus wrong-belief controls (two moves
   undone); plus rendered misaligned layers at registered angles (5-45°) on both arm postures.
3. **Closed-loop block** (H4, H5, H7): camera-gated G4 six-move tours (plan draft §9.4 option A): clean tours and
   fault tours CF1-CF8 on a fresh seed block, tier 1 recovery, both holds. Proposed size after the S7 pilot (scale:
   10 clean + 16 fault tours ≈ 26 × 2.2-2.9 h ≈ 60-75 h wall, one tour at a time).

Start state: solved physical cube (G4) for the closed loop; scrambled starts only if §10 Q-K approves a posed-scramble
setup with a physics settle check.

## 3. Runtime-input contract (what the final planner may read) (`PROPOSAL`; design §5)

| May read at runtime | Must NOT read (audit / labels only) |
|---|---|
| RGB `uint8` arrays from the camera service; *(step 8)* each frame's exposure factor (camera metadata from the camera's own metering) | `qpos`/`xpos`/`xmat` of the core or cubies; `cube_logic.observe` readings |
| the versioned calibration file (fixed cameras) | segmentation renders, geom ids, depth |
| cube design constants and design colours (priors) | the harness's hidden scramble, recolour map, nuisance draws |
| robot joint encoders, gripper apertures, wrist F/T; FK of them, including *(step 6)* the robot's own geometry posed by FK for the occlusion mask | G2 per-move audit checks, lattice residuals, magnet counters; *(step 6)* any cube body / joint / geom of the FK model |
| its own previous `CubeObservation`s and commanded moves | oracle fields `t0_observed_state`, `move.observed_state`, `final_observed_state` |
| the planned grasp and whole-cube rotation (commanded) | label files (`out/*labels*.json`) |

- Output contract (`FACT`, implemented D47 step 4, `perception/contract.py`): every observation is a
  `CubeObservation` with label KNOWN/UNKNOWN, a typed reason, a state only when KNOWN (reading the state of an UNKNOWN
  observation raises `UnknownStateError`), per-facelet margins/counts, per-camera alignment/fault codes, image
  SHA-256s, latency. Construction re-checks legality and agreement with every confident facelet.
- Turn verification (`FACT`, implemented, `perception/hypothesis.py`): decisions ACCEPT / FAULT_DETECTED / UNDECIDED
  / INCONSISTENT / POSE_MISMATCH / MISALIGNED / CAMERA_FAULT / NO_BELIEF.
- Record fields (`PROPOSAL`, plan draft §4.1): `t0_camera`, `move.camera`, `stage.camera`, `final_camera` hold the
  `CubeObservation.record()`; only these feed decisions; the verdict compares them with the oracle fields.
- Enforcement: perception imports no `mujoco` (`FACT` today); static AST test of the runtime modules (forbidden
  imports/names, mutation-checked); poison test (every audit reader corrupted) with a positive control (images of a
  different legal state must change the camera belief and the decision).
- Rule change needed: P-181 R1 "robot signals only" → "robot signals and camera images only" for G5 (§10 Q-M).

## 4. Held-out variation axes (`PROPOSAL`; design §6; ranges approved before any held-out render)

| Axis | Development (D47) | Held-out interpolation | Held-out extrapolation |
|---|---|---|---|
| Light intensity per light | 0.6-1.4x | unseen draws in 0.6-1.4x | 0.4-0.6x and 1.4-1.8x |
| Light colour tint | ±8 % / channel | unseen draws | ±12 % |
| Light direction | 5-20° change | unseen draws | 20-35° |
| Headlight | 0.6-1.4x | unseen draws | 0.4x, 1.8x |
| Sticker colour | 4 % relative s.d. | unseen draws | 8 % + orange/red hue shift |
| Cube pose in grip (unknown to estimator) | ±1.5 mm, 0.5-2° | unseen draws | ±3 mm, 2-4° |
| Fixed-camera extrinsic error | 3 mm, 0.5° all cameras | 1 mm, 0.2° | 3 mm, 0.5° on one camera ("bumped") |
| Image noise / blur | none | σ 2-4 DN; 1-px blur | σ 6 DN; 2-px blur |
| Postures / orientations | 2 arm-B postures, 4 orientations | planner postures from recorded tours, all 24 orientations | — |

Rules: estimator, thresholds and the alignment search range frozen before held-out renders; interpolation and
extrapolation reported separately; held-out visual draws from a registered stream disjoint from development.
`DEV` caution (step 4/5): a camera displaced beyond the ±7 px alignment range is flagged and dropped, not corrected,
so the extrapolation "bumped camera" axis measures abstention, not reading.

## 5. Staged validation with proposed pass lines (`PROPOSAL`; design §8)

| Stage | Question | Proposed pass line | On fail |
|---|---|---|---|
| S0 render (`FACT` met in D47) | cost, determinism | ≤ 2 core-s/image; bit-identical repeat on one machine | — |
| S1 calibration | RGB-only L1 calibration vs L0; *(step 6)* FK robot silhouettes register on the images | ≤ 1 mm, ≤ 0.1° per camera; reprojection RMS ≤ 0.5 px; *(step 6)* robot silhouette boundary error ≤ 2 px (mask margin) at the 99th percentile near the cube, audited with segmentation labels | use L0; limitation stated; *(step 6)* raise the margin |
| S2 static reading (dev) | *(step 6)* step-6 estimator (mask, alias check, saturation rule), ≥ 100 posed states × dev visuals, including near-cube arm-B planner postures, an over-exposure condition and ≥ 20 one-camera bumps of 1-3° | *(step 6, revised)* 0 confident-wrong states; 0 wrong facelets in reported states; ≤ 0.5 % confident wrong facelets among read facelets (each in an UNKNOWN state); 100 % of 1-3° bumps flagged with 0 wrong facelets from the bumped camera; 0 reads of robot pixels (audit); ≥ 50 % identified at single instants under interpolation visuals without camera jitter (DEV today: 3/8 fresh, so this line is at risk); abstention reported by reason | RCA from images first; if the 50 % line fails, decide exposure control (Q-T) or rely on fusion (S3) before changing thresholds |
| S3 tour states | readability at G4 stage poses; fusion over verified stages | ≥ 95 % KNOWN by tour end (fused); 0 confident-wrong | camera/ablation decision to the user |
| S4 post-turn test | separation of 19 outcomes + misaligned | 0 confident wrong hypotheses; ≥ 90 % of faulted turns detected; misaligned ≥ 10° always UNKNOWN | stop, RCA |
| *(step 7 note)* S2-S4 | estimator STEP7 (adds legality resolution of saturated pairs); O2 decision uses `layer_alignment` + `layer_offsets`; S3 schedule and gating per `S3_DYNAMIC_READING_DESIGN.md` | S2 must include ≥ 20 bright-condition states (step 7: bright fresh 0/3 identified); S4 must measure clean-turn end offsets against the 3° layer-offset threshold before it gates | — |
| *(step 8 note)* S2-S4 | if exposure control is adopted (Q-T): STEP8 = STEP7 + exposure metadata + extended gain grid; S2 compares fixed vs auto exposure on identical states | S2 reports the bright subset separately (step 8: 2/3 with AE, n = 3); the layer-offset test may gate at the post-turn point from the records (Q-X); phase-end points still need measured layer angles | — |
| *(step 9 revision)* S1 calibration | which calibration error the estimator tolerates (step 9: 704 perturbed estimates, 0 confident-wrong; 5 px shifts reach the ±7 px alignment bound; a 1 % focal error flips the fragile alias check) | accuracy target unchanged (≤ 1 mm, ≤ 0.1°, RMS ≤ 0.5 px); **acceptance tolerance per camera:** rotation ⊥ optical axis ≤ 0.25°, roll ≤ 0.5°, translation ≤ 1 mm, principal point ≤ 2 px, focal ≤ 0.5 %, predicted mean sticker shift ≤ 3 px and residual ≤ 0.5 px; the alias check gets a margin before S2 (Q-AE) | a camera outside the tolerance is recalibrated, never compensated by widening the alignment range |
| *(step 9 revision)* S2 static reading (dev) | single-instant identification rate of the full pipeline (STEP8 + auto-exposure), measured once on 22 development states: 16/22 (0.50-0.89) | **pass line revised:** exact 95 % lower bound ≥ 0.50 on ≥ 100 non-bright development states without camera jitter (k ≥ 61 of 100; at the measured 0.73 the pass probability is 0.997, at 0.60 it is 0.46, at 0.50 it is 0.02); the bright condition (≥ 30 states) is reported separately without a pass line (2/5 today); 0 confident-wrong states and 0 wrong facelets in reported states (unchanged); confident wrong facelets ≤ 0.5 % of read facelets (today 0/996, exact upper 0.37 %); camera faults on unperturbed cameras reported (today 1/88, a false `alignment_alias`); UNKNOWN reported by cause (cap / ambiguity / occlusion / gate) | if the lower bound is < 0.50: decide between fusion (S3; the step-9 proxy recovers every UNKNOWN state) and the white-sticker gate revision before changing thresholds |
| S5 pose / slip | camera pose − robot-state pose detects CF4 | clean 99th percentile < injected-slip 1st percentile (else no threshold) | report overlap |
| S6 isolation | static, poison, positive control | as H5 | stop |
| S7 closed loop (dev) | camera-gated tours with CF1-CF8 | 0 missed injected faults; false corrective actions reported | RCA; full pre-registration |
| S8 scored | frozen, reviewed | H1-H6 lines above | G5 NOT PASSED, reported in full |

## 6. Injected-failure tests (`PROPOSAL`; design §9)

Injection acts on controller targets/parameters or rendering parameters only, never on the cube state during
execution; placed at a registered operation; both holds; the G4 robot-signal rules stay active and the record shows
which channel detected first.

| ID | Failure | Injection | Expected camera outcome (implemented check) | Pass line |
|---|---|---|---|---|
| CF1 | missed rotation | B's commanded roll 0° | FAULT_DETECTED, winner "none" (`post_turn_test`) | detected or UNKNOWN; never ACCEPT |
| CF2 | over-rotation | roll 180° for a quarter turn | FAULT_DETECTED, winner X2 | as CF1 |
| CF3 | partial rotation | roll stopped at 30-60° | MISALIGNED (`layer_alignment`) or, after magnet settle, none/X | never a confident lattice state while misaligned |
| CF4 | slip in A's grip | A's grip force lowered | per-camera alignment shift pattern / POSE_MISMATCH (centre check); pose estimator still missing | ≥ S5 separability; 0 false accepts beyond limit |
| CF5 | wrong layer | B's grasp at the adjacent layer | FAULT_DETECTED wrong-layer move, or POSE_MISMATCH (two-layer turn moves the core) | detected or UNKNOWN |
| CF6 | pose ambiguity | undeclared 90° setup rotation; occluding postures | POSE_MISMATCH / too_many_unknown | never confident in the wrong frame |
| CF7 | camera faults | camera black; extreme light; bumped extrinsics | `blank_image`, `alignment_at_bound`, `poor_alignment`, *(step 6)* `alignment_alias` → camera dropped (DEV: all 6 bumped images of 1-3° flagged; bumps beyond ±32 px rely on the at-bound / poor codes) | 0 confident-wrong |
| CF8 | drop | A releases before B closes | G4 A7d first; camera: camera_fault / centre mismatch | camera agrees with robot signals |

Clean operations: every camera-triggered corrective action is a false corrective action, reported per check type.

## 7. Compute estimate (`INFERENCE` from D47 measurements)

- Rendering ≈ 1.0-1.1 core-s per image; option B (4 cameras) × ≈ 35 observation points ≈ 150 core-s per tour (1.5-3 %
  of a 2.2-2.9 h tour).
- Estimation (step 4, with alignment and cubie completion), four cameras, one core: median 0.17 s, max 0.21 s per
  observation (DEV, 10 step-2 states, timed 2026-12-19); post-turn test 0.06-0.08 s uncached. Per tour (≈ 35
  observations) < 10 s.
- Offline battery: 300 states × 4 conditions × 4 cameras ≈ 4,800 renders ≈ 1.5 core-h, plus estimation.
- Turn battery: no extra renders except misaligned layers (≈ 10 angles × 2 postures × 4 cameras per state sample).
- Closed loop: dominated by physics (≈ 60-75 h wall at the scale in §2.3, one tour at a time).
- Development stages S1-S5: ≈ 2 compute days (design §10 #8).

## 8. Decisions still needed from the user (from design §10, each with a recommendation; none decided here)

| # | Decision | Recommendation (`PROPOSAL`) |
|---|---|---|
| Q-A (§10 #1) | Authorise G5 preparation in parallel with G4 freeze | yes, unscored S1-S5 only, one MuJoCo process, memory rule |
| Q-B (#2) | Camera hardware model | RGB pinhole; noise and blur as held-out axes; no depth |
| Q-C (#3) | Number/placement of fixed cameras | option B (rig3 + low camera): D47 step 4 9/10 vs rig3 0/10 at single instants |
| Q-D (#4) | Wrist cameras | ablation only (FK extrinsics; the only confident wrong facelets in D47 step 3 came from wristA) |
| Q-E (#9, plan Q9) | Clean-tour rule | REOBSERVE allowed and reported; a camera-triggered SAFE_STOP in a clean tour counts as that tour's failure |
| Q-F (#10) | Recovery tier | tier 1 (detect + SAFE_STOP) for v1 |
| Q-G (#12) | Pass reading | 0 confident-wrong + registered abstention cap + 0 missed injected faults |
| Q-H (#5) | Image resolution | 640 x 480 |
| Q-I (#6) | Camera definition | free cameras + versioned calibration file (no model change) |
| Q-J (#7) | Tools | numpy only; OpenCV only if S1 needs PnP, as a separate approved dependency |
| Q-K (#11) | Scrambled starts | evaluate the D47 posed-scramble setup with a physics settle check; disclose as declared episode setup |
| Q-L (#15) | Seeds | D27/D47 scrambles 29800-29809 stay development; fresh registered blocks for S7 and S8 |
| Q-M (#13) | Runtime-input rule | amend P-181 R1 to "robot signals and camera images" for G5 only |
| Q-N (#14) | Validator location | keep in `perception`; verdict-side check by D27's separately written `legality.py` (1,800/1,800 agreement, DEV) |
| Q-O (#8) | Compute cap | ≈ 2 compute days for S1-S5; closed loop sized after S7 |
| Q-P (new) | Alignment search range | ±7 px (≈ 7 mm at 0.6 m); a larger shift is a camera fault, not a correction (step 4: ±9 px added a wrong facelet); **add an alias check before S2** (step 5: a 2° bump aliased undetected). *(step 6: built; gap threshold 0, search out to ±32 px)* |
| Q-Q (new) | Completion cap | 8 unknown facelets (tuning set 6 → 9/10; fresh 3 → 5/10; above 8 no further gain, fewer legality constraints) |
| Q-R (new) | Misaligned-layer threshold | flag at ≥ 6° plateau-centre offset with score gain ≥ 0.03; measure magnet re-centring of < 6° offsets in S4 before freezing |
| Q-S (new) | Facelet hazards before S2 | build the FK robot occlusion mask and a saturated-channel rule (orange/yellow), the causes of the two fresh misreads. *(step 6: both built and frozen; fresh wrong facelets 13 → 0, identification 5/8 → 3/8)* |
| Q-T (step 6) | Over-exposure | keep the saturation rule (abstain) / tighter tolerance / model camera exposure control | keep the rule for S2; decide whether the G5 camera model includes exposure control (a design-level choice, Q-B) |
| Q-U (step 6) | Robot FK and geometry as runtime input | allow FK of the robot's own joints and visible geometry; never cube bodies | allow (extends Q-M) |
| Q-V (step 6) | Occluder geometry | rendered geometry in simulation / physical incl. hidden pads | the geometry the camera can see; state it in the registration |
| Q-T (step 7 update) | Over-exposure | legality resolution added (STEP7); bright fresh states still UNKNOWN | evaluate auto-exposure emulation (metering render, lights scaled by 1/k; design §10 row 24) in S2 as a camera-model option |
| Q-W (step 7) | Saturated-pair resolution variant | `pair_domain_hue` / `pair_domain` | `pair_domain_hue` (frozen; identical on renders so far) |
| Q-X (step 7) | Layer-offset test role | evidence only / gating | evidence only until clean-turn offsets are measured (S4). *(step 8: measured from records: gating candidate at the post-turn point at 3°, needs a decision-log entry; other points evidence-only)* |
| Q-Y (step 7) | S3 gating policy and REOBSERVE meaning | per S3 note §2 | stop only on confident faults; abstentions defer to the next O-point |
| Q-Z (step 7) | Per-check false-alarm target for G6 | f per gating check | f ≤ 5e-4, claimed only with the data volume to bound it (S3 note §4) |
| Q-T (step 8 update) | Over-exposure | auto-exposure emulation implemented and evaluated | adopt per-camera auto-exposure as the G5 camera model (bright fresh 0/3 → 2/3, 0 wrong facelets; n = 4 states) |
| Q-AA (step 8) | Exposure metadata as runtime input | pass each frame's exposure factor / infer from the image | pass it (camera-side data; design §10 row 29) |
| Q-AB (step 8) | Metering cost | metering frame per observation / lagging exposure from the previous point | evaluate lagging in S2/S3 first (design §10 row 30) |
| Q-AC (step 9) | S2 single-instant pass line | exact 95 % lower bound ≥ 0.50 on ≥ 100 non-bright development states (k ≥ 61/100); bright reported separately; fused identification judged in S3 (design §10 row 31) |
| Q-AD (step 9) | Next work on UNKNOWN states | S3 fusion first; white-sticker gate revision only with new development renders; no cap change (design row 32) |
| Q-AE (step 9) | Calibration tolerance and alias-check margin | the S1 acceptance tolerance above; revise the alias check (margin or two-face confirmation) offline on existing images before S2 (design rows 33-34) |
| Q-AF (step 9) | Seed block 34700-34739 | record as used, G5 development (decision-log entry with the G5 seed blocks; design row 35) |

## 9. What this outline does not do

- It registers nothing: no seed block, no threshold, no held-out range is in force. *(step 9: block 34700-34739 was
  used for development renders and is proposed for the registry as used, Q-AF; it is not a scored block.)*
- It does not claim real-camera transfer, photorealism, or a full solve (plan draft §1.2).
- All evidence is from kinematic posed states with two arm-B postures; S3 (re-simulated tour states) is the real test.
