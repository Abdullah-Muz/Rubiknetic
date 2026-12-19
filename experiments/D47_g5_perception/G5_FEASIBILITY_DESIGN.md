# G5 feasibility design: camera-derived cube state, UNKNOWN output, failure detection (D47; DRAFT PROPOSAL)

**Status: DRAFT PROPOSAL — NOT APPROVED, NOT IN FORCE, UNSCORED.** Written 2026-12-18 on branch
`g5-perception-kickoff` (from `main` `b585661`). DECISION_LOG gate table: G5 NOT STARTED. Nothing here changes a locked
decision, the master spec, the decision log or a frozen path. Every threshold below is a `PROPOSAL` for a future
versioned pre-registration; none is set by this file.

Labels: `FACT` (from a committed record, code, approved decision, or a source verified as stated in §13),
`INFERENCE` (this document's reading), `ASSUMPTION` (taken as true for planning, to be checked), `PROPOSAL` (for the
user to decide), `DEV` (an unscored development measurement from D47; not validated).

*Updated 2026-12-19 (D47 steps 4-5): §1 rows, §4.1 item 10, §4.3 and §4.4 "implemented" notes, §10 rows 16-19, §11
risks 6-7. Each change is marked with the date. Pre-registration outline: `G5_PREREG_OUTLINE_DRAFT.md`.*
*Updated 2026-12-19 (D47 step 6, marked "step 6"): §1 rows, §4.1 items 9 and 11, §5 (robot FK as a runtime input),
*Updated 2026-12-19 (D47 step 7, marked "step 7"): §1 rows, §3 note (S3 design note), §4.1 item 12, §8 S2/S4 notes,
§10 row 20 updated and rows 24-28 added, §11 risk 9. S3 timing and false-alarm analysis: `S3_DYNAMIC_READING_DESIGN.md`.*
§8 S2 requirements and pass lines, §10 rows 16 and 19 updated and rows 20-23 added, §11 risks 6-8.*
*Updated 2026-12-19 (D47 step 8, marked "step 8"): §1 rows, §4.1 item 12(c) and item 13, §10 rows 20, 24, 26
updated and rows 29-30 added, §11 risk 10. Consolidated decision list: `G5_DECISION_BRIEF_DRAFT.md`.*
*Updated 2026-12-19 (D47 step 9, marked "step 9"): §1 rows, §8 S1/S2 notes, §10 rows 31-35 added, §11 risk 11.
Development battery, failure analysis and calibration robustness: README "Step 9", `results_step9.json`.*

**Relation to existing material.** `experiments/PHASE_5_G5_PLAN_DRAFT.md` (2026-12-10) is the full gate-mapping draft
(architecture, isolation tests, fault set CF1-CF7, recovery tiers, 16 open questions). This document does not replace
it. It makes it concrete with the first measurements (D47: render cost, a camera comparison, a working numpy
estimator with legality completion through `cube_logic`), picks recommended options, and adds the observation
schedule, a staged validation ladder with numbers, the injected-failure test designs, and the decision list. Where the
two disagree, the user decides; differences are flagged "(differs from plan draft)".

---

## 1. What D47 established (`FACT` unless marked `DEV`)

| Item | Result | Source |
|---|---|---|
| Render cost, 640 x 480 RGB, software EGL (Mesa llvmpipe) on this machine | median 1.01-1.08 s per image on one core; 0.38 s with default llvmpipe threading (~3.6 cores) | `out/timing.json`, README |
| Memory | scene build +340 MB, one RGB renderer +160 MB; whole probe peak RSS ~0.98 GB | same |
| Render determinism | two processes, same settings: identical 60-image arrays (same machine/driver) | same |
| Camera model | numpy pinhole = renderer camera to 3.5e-5 mm / 0.011°; projected sticker centres vs segmentation centroids mean 0.08-0.29 px, max 0.45 px | same |
| Physically scrambled cube poses without simulation | setting the 26 cubie joints (ball joints at the core centre, centre hinges) to a `cube_logic` state renders a real scrambled assembly; three label routes agree 10/10 | `render_probe.py` |
| Estimator (`src/rubiknetic/perception/`, numpy only) | 0 confident-wrong states in every camera set; reported states: rig3 0/10, rig3+low 6/10, all six 7/10, all by unique legality completion of 4-6 unread facelets | `results.json` — **DEV** |
| Hazard | 2 confident wrong facelets (yellow → white, margin 37) from the close wrist camera under 1.5 mm pose error; caught only by the state-level abstention | `results.json` — **DEV** |
| Pose refinement (RGB-only) | recovers injected translation to ~0.3 mm, but the 6-DoF version has a systematic ~1° bias on clean states; left off | `results_variants.json` — **DEV** |
| Views × world faces | see §2.2 | `view_faces.json` — **DEV** |
| *(2026-12-19)* Step-4 estimator (alignment ±7 px, cubie completion, cap 8) on the same 10 states (tuned on them) | option B 6 → 9/10 reported, all six 7 → 9/10; 0 wrong facelets; 0 confident-wrong | `results_step4.json` — **DEV** |
| *(2026-12-19)* Same, frozen, on 10 fresh renders (new nuisance stream) | option B 3/10 (step 3) → **5/10** (step 4); wrong facelets 25 → 2; 0 confident-wrong. The tuning-set 9/10 did not carry over | `results_step5.json` — **DEV** |
| *(2026-12-19)* Fresh confident wrong facelets | grey robot link read as white (low camera, margin 70); over-exposed orange read as yellow (margin 19); both states UNKNOWN by colour count | `results_step5.json`, README Step 5 — **DEV** |
| *(2026-12-19)* Post-turn hypothesis test | 0 confident-wrong over 3,420 cases per set (existing images) and 3,420 (fresh, option B); every wrong-belief case UNKNOWN | `results_step4.json`, `results_step5.json` — **DEV** |
| *(2026-12-19)* Misaligned layer check | 10°, 20°, 45° flagged; 5° not; 0/20 false flags; colour-only test would accept a 10° layer as a lattice state | `results_step5.json` — **DEV** |
| *(2026-12-19)* Bumped camera | 1° flagged and dropped; **2° not flagged** (≈ 20 px aliases onto the 18 px sticker grid), 4 wrong facelets, state still UNKNOWN | `results_step5.json` — **DEV** |
| *(step 6)* Step-6 estimator (FK occlusion mask, alias check, saturation rule), option B, existing images (dev; settings chosen on them) | tuned 9 → 7/10 identified; step-5 fresh-nuisance 5 → 7/10, wrong facelets 2 → 0; step-5 2° bump flagged (`alignment_alias`), 4 → 0 wrong facelets; 0 confident-wrong states throughout | `results_step6.json` (E), README Step 6 — **DEV** |
| *(step 6)* Same, frozen and pushed before rendering (`671d6ca`), 36 fresh renders: 8 new cube states + 4 bumped cameras (1.5-3°) | fresh states 5/8 (step 4) → **3/8** identified, wrong facelets 2 → **0** (an over-exposed orange read as yellow by step 4); bumped cameras flagged 2/4 → **4/4**, wrong facelets 11 → **0**; 0 confident-wrong states for both versions | `results_step6.json` (F), `step6_manifest.json` — **DEV** |
| *(step 6)* Cost of the saturation rule | on the fresh states it alone turned 2 identified states UNKNOWN (3 `saturated_pair` facelets each in 5 of 8 states); on the tuned set 9 → 7 | same — **DEV** |
| *(step 7)* Hypothesis battery with the step-6 estimator (option B; identical cases for step 4 and step 6) | 0 confident-wrong in every set; UNKNOWN step 4 → step 6: tuned 0 → 0, step-5 fresh 684 → 0, step-6 fresh 342 → 0, bumped 342 → 0 and 684 → 0, new step-7 fresh 684 → 0; every clean post-turn case ACCEPTED; all wrong-belief cases UNKNOWN | `results_step7.json` (H, E) — **DEV** |
| *(step 7)* Saturated-pair resolution by legality (`sat_resolve`), chosen on dev images only by a pre-written rule (`pair_domain_hue`), frozen and pushed (`55ddc5d`) before 28 new renders | dev: tuned 7 → 9/10, step-5 fresh 7/10 (unchanged); step-6 fresh (not used for the choice) 3 → 5/8; **new fresh 2/5 (step-6 rule 2/5, step 4 1/5 with 3 wrong facelets)**; 0 wrong facelets and 0 confident-wrong in every set | `results_step7.json` (S_dev, S_eval) — **DEV** |
| *(step 7)* Relative layer-offset test (`layer_offsets`), frozen before rendering | dev: 5° layer flagged (5.06°), 0/20 false flags (max 0.88°); synthetic: 4-8° 100 %, 3° 11/24, 0 false flags over 168 cases with 0.5-2° grip rotation error; **new: both 5° layers under grip pose error flagged (4.2°, 4.3°), 0/13 false flags (max 0.63°)**; the post-turn test with it returns MISALIGNED, without it FAULT_DETECTED (a confident lattice state while 5° off) | `results_step7.json` (L_dev, L_synthetic, L_eval) — **DEV** |
| *(step 8)* Per-camera auto-exposure emulation (`perception/exposure.py`; exposure-aware thresholds in `estimate`), frozen and pushed (`171f2dd`) before 30 new renders (4 fresh states: 3 bright, 1 light_shade; metering frame + exposed frame per camera) | same states, AE off (STEP7, fixed exposure) vs AE on (STEP8): **bright 0/3 → 2/3 identified**; light_shade 1/1 → 1/1 (coverage 0.889 → 0.833); 0 wrong facelets, 0 confident-wrong in every cell; `saturated_pair` facelets 2 → 0; 0 clipped sticker pixels in any exposed frame; exposure decisions re-computed from stored metering frames: identical | `results_step8.json` (E), `step8_manifest.json` — **DEV** |
| *(step 8)* Fixed design exposure on the existing images | 15-44 % of the sticker sample pixels of the two upper rig cameras clipped even in clean light (low camera 0-0.3 %); AE would set e ≈ 0.28-0.54 there | `results_step8.json` (D1) — **DEV** |
| *(step 8)* Layer-offset threshold vs recorded clean turns (G2 scored + D10, audit fields only) | physical bound right after a turn (|turn error| + non-target drift) max 0.83° over 419 clean turns; + 0.88° image error < 3° in every case; phase-end bounds (2 x per-cubie residual) too loose to decide | `results_layer_offset.json` — `FACT` for the record values, `INFERENCE` for the bound |
| *(step 9)* Development battery, full current pipeline (four fixed cameras, auto-exposure, STEP8), settings, seeds (G5-development block 34700-34739) and stopping rule frozen and pushed (`a0fad51`) before 155 renders; 22 fresh states, 4 conditions | **identified 16/22 = 0.73 (exact 95 % CI 0.50-0.89)**; not bright 14/17 (0.57-0.96); clean 6/6, light_shade 4/6, bright 2/5, pose_jitter 4/5; **0 confident-wrong** (one-sided 95 % upper 0.127), **0 wrong facelets among 996 read**; AE off on the same states 14/22 (bright 0/5) | `results_step9.json` (B), `step9_manifest.json` — **DEV, not held-out** |
| *(step 9)* Failure analysis of the 7 UNKNOWN states (6 battery + step-8 bright) | 4 completion cap (9-11 unread), 3 ambiguity (6-8 unread, ≥ 2 legal completions); 0 caused by clipping, alignment or a legality conflict; unread facelets: FK occlusion mask 23, no camera view 14, ring/uniformity gate 13, dim-white "other" 9 (17 of the 22 gate losses are white stickers); fusion proxy with one other orientation recovers 7/7; cap 10 recovers 1 | `results_step9.json` (F, F_counterfactual) — **DEV** |
| *(step 9)* Calibration robustness (synthetic: calibration perturbed, battery images unchanged; 32 configs x 22 states) | 704 perturbed estimates, **0 confident-wrong**, 2 wrong facelets (2° rotation, UNKNOWN states); principal point 2 px, translation 1-3 mm, roll 0.5° absorbed (13-18/22); pan/tilt 0.5° (5 px) 13-16/22 with at-bound faults; all axes at the bounds 5-6/22; ≥ 1° rotation 0/22 (all flagged); focal +1 % 9/22 from 13 false `alignment_alias` faults (alias margin on rig az270 median 0.09, min −0.28 at nominal; 1/88 false alias fault at nominal) | `results_step9.json` (C, C_alias_gaps) — **DEV** |

## 2. Camera setup options

### 2.1 Options (`PROPOSAL`; costs and evidence)

| Option | Cameras | Evidence (DEV, D47 10 states; D21/D27 earlier) | Pros | Cons |
|---|---|---|---|---|
| A. Fixed rig3 | D21/D27 (60, −30), (270, +15), (240, −60) at 0.6 m | D27: 9/24 held-out states not identifiable at one instant; D47: coverage 0.66, ≥ 11 unread facelets in every state, 0/10 reported | no robot change; fixed calibration | cannot determine the state at one instant near arm A's grip; must fuse over regrasps |
| B. rig3 + low fixed camera | + (30, +15) at 0.6 m, 0.145 m above the table (toward arm A's side and the bottom) | coverage 0.77, 6/10 reported, 0 wrong facelets | fixed calibration; reads the bottom and the arm-A side | camera near table level next to arm A's base (mount clearance unchecked); cube small (≈ 55 px) |
| C. rig3 + wrist cameras | + one camera on each gripper base (9 cm up, 7 cm sideways, aimed at the cube) | coverage 0.71, 0/10 reported; wristB useful only when B is at its pre-grasp (6/9 of the B-facing face, 0 when away) | large sticker images (≈ 60 px) of the face toward each arm | extrinsics from FK (joint error → pixel error); close range amplifies cube-pose error (the 2 wrong facelets); cables/mounts; moving occluders |
| D. Wrist only | wristA + wristB | coverage 0.29, 0/10 | cheapest hardware | insufficient alone |
| E. All six | A + low + wrist | coverage 0.82, 7/10, 0 wrong states | best single-instant coverage | most cameras, most render cost (6 s core time per observation) |

`INFERENCE`: the fourth fixed camera (B) buys most of the gain (0 → 6 reported states) at one extra fixed camera
and no new calibration problem; wrist cameras add coverage of the face toward the arm but bring FK-dependent
extrinsics and the only confident colour errors seen. **Recommendation (`PROPOSAL`): option B (four fixed cameras)
as the G5 baseline; wrist cameras as an ablation only, not in the baseline** (differs from plan draft, which kept
three cameras and deferred the fourth until S3).

### 2.2 Which view reads which face (DEV; accepted facelets of 9, mean over 10 states, range)

Faces are named by the world direction they point to (the cube face there depends on the reorientation).

| Camera | +x toward B | −x toward A | +y gripped | −y gripped | +z top | −z bottom |
|---|---|---|---|---|---|---|
| rig (60, −30) | 0 | 8.8 (8-9) | 0 | 8.6 (7-9) | 6.8 (3-9) | 0 |
| rig (270, +15) | 0 | 0 | 8.6 (7-9) | 0 | 0 | 7.1 (2-9) |
| rig (240, −60) | 5.3 (0-7) | 0 | 5.9 (2-7) | 0 | 6.7 (0-9) | 0 |
| low (30, +15) | 0 | 3.1 (3-4) | 0 | 7.9 (4-9) | 0 | 6.9 (2-9) |
| wristA | 0 | 4.2 (4-6) | 0 | 3.5 (2-4) | 6.5 (2-9) | 0 |
| wristB | 2.9 (0-6) | 0 | 1.2 (0-3) | 0 | 3.4 (0-9) | 0 |

- `INFERENCE`: every world face has a reader, but the face toward arm B is read by one fixed camera only (5.3/9) and
  the face toward arm A mostly by one; the remaining unknown facelets are edge stickers next to the fingertips.
- `INFERENCE`: in G4 the cube is reoriented (mean 5.87 reorients and 14.57 handoffs per allowed tour, G4 draft §0.3,
  via plan draft §14), so each cube face visits several world directions during a tour. Accumulating evidence over
  verified-unchanged stages (§3) covers the facelets that no single instant shows.
- Limits: kinematic poses, two arm-B postures (`B_away` is `qpos0`, not a planner posture), G2 grasp of arm A only.

## 3. Observation schedule within a tour (`PROPOSAL`)

Principle: observe only when the cube is already still and no extra robot motion is needed; renders are taken from
the current `mjData` by the camera service (plan draft §4), never by moving the robot for the camera.

| Point in the G4 executor (`seq_tour`) | Cube situation | What is read | Decision it feeds |
|---|---|---|---|
| O0: t0, after arm A's grasp and stand drop, B at pre-grasp | held by A, static | full-state acquisition (all fixed cameras) | belief B0 (KNOWN / UNKNOWN); planner start |
| O1: before each turn (B open at the grasp, before closing) | held by A, static | pose check (camera pose vs robot-state estimate) + facelets of the layer to turn | GO / REOBSERVE / SAFE_STOP |
| O2: after each turn (B opened and rolled back) | held by A, static | post-turn hypothesis test (§4.4) on the visible facelets | continue / RETRY / REPLAN / SAFE_STOP (tier per §9 Q6) |
| O3: after each handoff (receiver holds, giver retreated) | held by the receiver, static | state-unchanged check + newly exposed facelets; pose check | fuse evidence if unchanged; slip / drop detection |
| O4: after each carry / reorient (A holds at the new pose, B parked) | held by A, static | same as O3 | same as O3 |
| O5: end of tour or SAFE_STOP settle | static | full-state reading | final label from camera evidence |

- `INFERENCE` (count): 1 + 6 + 6 + 14.6 + 5.9 + 1 ≈ 35 observation points per six-move tour.
- No observation during a turn or carry (motion blur is not rendered; contact phases are where the robot signals of
  G4 already act).
- Evidence fusion rule (`PROPOSAL`): facelet evidence observed at an earlier point is carried to the current belief
  only through stages whose O2/O3/O4 check accepted "unchanged" (handoff, reorient) or "move X confirmed" (turn), and
  only by the known whole-cube rotation from robot kinematics. Evidence is never carried through a commanded but
  unconfirmed move (D27 showed carrying through a commanded U neither helps nor is safe).

## 4. Estimator design

### 4.1 Pipeline (implemented in the prototype unless marked "proposed")

1. **Inputs:** RGB arrays; calibration file (fixed cameras: intrinsics + extrinsics, L0 design values now, L1 RGB-only
   calibration proposed); cube design (pitch, gap, sticker size; design colours as priors); **assumed cube pose** from
   robot state (A's FK + the planned grasp; in G4 the in-grip estimate `cube_from_A/B`); its own previous belief.
2. **Sticker sampling:** project the 54 sticker frames at the assumed pose; per camera keep facelets with view cosine ≥
   0.2; 5 x 5 grid inside each sticker, 8 points on its black border ring (off the chamfered corners).
3. **RGB-only gates:** footprint ≥ 12 px², patch chromaticity / log-intensity uniformity, border ring darker than
   max(0.55 x patch, 0.28), not too dark. A robot part over a sticker also covers its border.
4. **Colour model:** per camera a light tint from white-labelled samples; per (camera, face plane) a gain with
   clipping (over-exposure pushes orange toward yellow; D27), gain limited to 2.5x the camera gain; cost =
   chromaticity + log-intensity distance; constant-cost "other" class; dim achromatic "white" → other.
5. **Fusion:** weighted sum of per-sample log-likelihoods per facelet; posterior; margin = top-1 minus top-2.
6. **Per-facelet output:** colour, posterior, margin, number of samples, or UNKNOWN with a reason (unseen / other /
   low margin, margin < 4).
7. **Pose consistency:** in the cube frame each centre shows its own face; a confident centre of another colour means
   the assumed pose is wrong → state UNKNOWN ("centre mismatch").
8. **State:** colour counts ≤ 9; if all 54 read → legality by `cube_logic`; if 1-6 unknown → enumerate the count-
   consistent completions, keep those `cube_logic` judges legal; exactly one → KNOWN ("completed"), several →
   UNKNOWN (ambiguous), none → UNKNOWN (inconsistent). Never a best guess.
9. **Proposed for G5 (not implemented):** temporal fusion per §3; an edge-based cube-pose estimator replacing the
   biased brightness score (§1). *(step 6: the robot occlusion mask listed here is now implemented, item 11.)*
10. **Added 2026-12-19 (D47 step 4; implemented, DEV):** (a) per-camera image-shift alignment (`align_cameras`:
    integer shifts in ±7 px of the projected sticker grid, plateau centroid, principal point moved by the shift; a
    plateau at the search bound → `alignment_at_bound`, a low best score → `poor_alignment`, a constant image →
    `blank_image`; a faulted camera is dropped). This is the per-camera residual for CF7 proposed above. It replaces
    the 6-DoF refinement (which stays off): on clean states it finds shifts ≤ 0.4 px (no bias of the 6-DoF kind).
    (b) exact cubie-level legality completion (`facelets.legal_completions`; equal to the brute force on 60 random
    masks, ≈ 17x faster), completion cap raised 6 → 8. (c) a layer-angle check for misaligned layers
    (`hypothesis.layer_alignment`). Results: §1 rows added 2026-12-19.
11. **Added 2026-12-19 (D47 step 6; implemented, DEV; `FACT` for the code):**
    (a) *Robot occlusion mask* (`perception/occlusion.py`, numpy only; robot geometry from
    `experiments/D47_g5_perception/robot_fk.py`). Input: the robot's joint state (arm and gripper encoders, stand
    command) → `mj_kinematics` on the robot joints only (cube joints left at qpos0 and never read) → every rendered
    robot geom as a world-frame triangle mesh (60 geoms, ≈ 127k triangles). Per camera, each sample / border-ring
    point of a sticker is dropped if a robot triangle covers it (triangle grown by 2 px) and the triangle's
    perspective-correct depth there is ≥ 0.5 mm nearer; a sticker with > 70 % of its sample points or < 3 ring
    points covered is unread ("robot_occluded"); otherwise it is read from its uncovered points. Exclusion from the
    alignment score was tried and left off (it left too few stickers for two cameras). Development history: per-geom
    convex hulls and "any point covered" masked ≈ 9 correctly read stickers per state; including the group-3 pad boxes
    (not drawn by the renderer) masked visible stickers; a "nearest vertex in front" depth test masked stickers next to
    the fingertips; all three were replaced before freezing.
    (b) *Alignment alias check* (`align_alias_check`): the shift score is also computed out to ±(7 px + the largest
    per-face projected sticker pitch + 2 px), at most ±32 px; gap = (best inside ±7 − best outside) / (best inside −
    median); gap < 0 → camera fault `alignment_alias` (dropped). On the existing images every camera not already
    faulted by step 4 had gap ≥ 0.011 (most 0.1-0.5); the 1° and 2° bumps gave −1.46 and −4.07 (DEV, development
    sweep before freezing). The threshold 0 is a definition (an out-of-range shift fits at least as well), not tuned.
    (c) *Saturated orange/yellow rule* (`sat_level` 0.97, `sat_profile` "full", `sat_gain_tol` 1.0): for a sample
    whose brightest channel is clipped, orange (L) and yellow (D) each get their best log-likelihood over every light
    gain its face-plane group cannot rule out (group robust cost within 1.0 of its best over all model gains, not only
    the per-face band). If the plausible gains include one at which orange clips to yellow, the pair's margin
    collapses and the facelet is unread ("saturated_pair") unless unsaturated samples or legality completion resolve
    it. RCA of the step-5 misread: the face's blue sticker implied gain ≈ 2.3, but the per-face band (≤ 2.5 x the
    camera gain, here ≤ 1.6) excluded it and the fit chose 1.15, so orange was predicted as (255, 132, 0) and the
    sample (255, 250, 18) read as yellow.

12. **Added 2026-12-19 (D47 step 7; implemented, DEV; `FACT` for the code):**
    (a) *Saturated-pair resolution by legality* (`EstimatorConfig.sat_resolve`; `facelets.legal_completions(domains=)`).
    A facelet left unread by the step-6 saturation rule (`saturated_pair`) enters the legality completion restricted
    to its two colours (orange, yellow), since the rule leaves the evidence against every other colour unchanged, and
    counts toward its own cap (`sat_pair_max_unknown` 6) instead of `max_unknown`. `pair_domain_hue` (frozen as
    STEP7) additionally requires the completed colour to be the one the samples favour; if legality forces the other
    colour the state is UNKNOWN (ambiguous). Synthetic note: with orange fully clipped to yellow (face gain 2.3) the
    hue variant abstains where `pair_domain` reports the correct state; on all D47 renders the two were identical.
    (b) *Relative layer-offset test* (`hypothesis.layer_offsets`): per cube axis, the two outer layers and the middle
    layer are aligned separately over ±12° (0.5° steps; sticker-minus-border score, plateau centroid). An outer layer
    is flagged when its offset against the middle layer AND against the opposite layer both reach 3° with the same
    sign and the image prefers the offset (score gain ≥ 0.01 against each reference). A whole-cube grip rotation
    moves all three layers together and cancels; a wrong reference moves both outer layers together and is not
    flagged. Unmeasurable layers are reported, never flagged. Complements `layer_alignment` (≥ 6°, absolute).
    (c) Exposure control (`PROPOSAL`, not implemented): see §10 row 24. *(step 8: implemented as item 13.)*
13. **Added 2026-12-19 (D47 step 8; implemented, DEV; `FACT` for the code):** *per-camera auto-exposure emulation*
    (`perception/exposure.py`). From one metering frame (image + calibration + commanded pose; the stickers' sample
    grid as the metering region): clipped share ≤ 1 % → exposure unchanged (never raised above the design exposure);
    otherwise e = 0.8 / peak, peak = the largest face-plane gain of the colour model fitted to the per-sticker medians
    (the top of the cost plateau, since clipped samples bound the gain only from below), floor 0.25. The renderer
    applies e by scaling every light (diffuse, ambient, specular; headlight too): MuJoCo's fixed-function lighting is
    linear in light colour before 8-bit clipping, so this equals a sensor exposure change for lit surfaces (checked:
    sticker pixels match round(e x metering) to mean ≤ 0.41 DN); the unlit skybox is not scaled. The estimator takes
    the frame's exposure factor as camera metadata and scales its absolute brightness thresholds (alignment score
    floor, ring floor, dark floor; `estimator.exposure_cfg`), and its colour gain grid continues down to 0.06
    (`exposure.extended_gains`). Without the scaled thresholds, darkened cameras were faulted `poor_alignment`
    (development log D0). Cost: 4 extra renders per observation (metering) or none with a lagging exposure taken
    from the previous observation point.

### 4.2 Legality check through the independent oracle

- `FACT`: `rubiknetic.perception.facelets.validate` builds a `GeometricCube` from the 54 letters using `cube_logic`'s
  public geometry (positions in {−1,0,1}³, integer rotations from sticker-normal pairs) and then calls only
  `cube_logic`'s own checks: `check_legal_assembly()`, `geometric_to_cubie()`, `CubieCube.invariant_violations()`.
  The G2-frozen package is used read-only. Tests: round trip on 40 random scrambles equal to `cube_logic`'s
  `geometric_to_cubie`; rejection of a twisted corner, flipped edge, single edge swap (parity), mirrored corner, bad
  centre, duplicated cubie, unknown facelet.
- `INFERENCE`: legality is used twice: inside the estimator (completion) and as the independent check of any reported
  state. The completion uses the same validator, so for G5 item 3 ("independent legality validation") the
  **verdict-side** check should be a second call by the audit/verdict code on the reported string, through a
  separately written converter. `FACT` (DEV): the new validator and D27's separately written `legality.py` agree on
  1,800 cases (300 reachable scrambles, each also twisted, flipped, edge-swapped, corner-mirrored and recoloured),
  0 disagreements (`crosscheck_legality.py`). Legality is not correctness: a legal misread is possible and only margins, identifiability and
  agreement with the propagated belief guard against it.

### 4.3 Confidence / UNKNOWN contract (`PROPOSAL`)

Every observation returns: `label` ∈ {KNOWN, UNKNOWN}; `state` (54-letter string) only if KNOWN; `reason`
(all_read_legal / completed_by_legality / ambiguous / no_legal_completion / illegal_reading / centre_mismatch /
colour_count_exceeded / too_many_unknown / camera_fault); per-facelet colour-or-UNKNOWN, margin, sample counts;
camera pose offset and per-camera residuals; image hashes; latency. UNKNOWN is a safe outcome, never converted to a
guess by any downstream code; the abstention rate is reported.

*Implemented 2026-12-19 (D47 step 4; `src/rubiknetic/perception/contract.py`, `FACT` for the code, behaviour DEV):*
`CubeObservation` carries exactly these fields (camera pose offset = per-camera alignment shift). Reading `.state`
of an UNKNOWN observation raises `UnknownStateError`; construction raises `ContractViolation` if a KNOWN state is
illegal (cube_logic via `facelets.validate`), contradicts a confident facelet, or carries an UNKNOWN reason, or if an
UNKNOWN observation carries a state. `abstention_summary` counts labels and reasons. Limits: the contract makes
abstention explicit and typed; it cannot make a legal misread correct, and its legality re-check uses the same
validator as the completion (the verdict-side check should still use D27's separate `legality.py`, §4.2).

### 4.4 Post-turn hypothesis test (proposed)

For commanded move X: hypotheses {X, none, X2, X′, wrong layer (adjacent parallel layer or other axis), misaligned}.
Each lattice hypothesis predicts all 54 facelets from the belief; score = summed per-facelet log-likelihood over the
facelets read at O2. Accept X if its score beats every alternative by ≥ τ_h; a confident alternative is a detected
fault; otherwise REOBSERVE (bounded) then SAFE_STOP. "Misaligned" is detected geometrically (stickers of the turned
layer off the lattice grid: brightness-alignment score at the lattice pose lower than at ±k° layer rotation).

*Implemented 2026-12-19 (D47 step 4; `src/rubiknetic/perception/hypothesis.py`):* hypothesis set = {none} + all 18
outer-face moves (covers X, X2, X′ and every wrong outer layer, including the parallel opposite face). Predictions
go through the oracle (`to_geometric` → `GeometricCube.apply` → `from_geometric`); a separately derived facelet
permutation cross-checks them in the tests. Score = sum over read facelets of the per-facelet log-likelihood deficit
of the predicted colour, capped at 30 per facelet. Accept the winner only if (i) no confident facelet contradicts it,
(ii) it beats every other distinct prediction by τ_h = 12 and (iii) ≥ 2 confident facelets favour it against each
alternative; else UNDECIDED (UNKNOWN). A middle-slice or two-layer turn moves the core relative to the assumed pose
and appears as POSE_MISMATCH (centre check), not as a lattice hypothesis. Misaligned: `layer_alignment` scores each
layer's stickers over ±45° (1.5° steps) and flags a plateau-centre offset ≥ 6° with score gain ≥ 0.03; given that
flag the test returns MISALIGNED (UNKNOWN). τ_h, the cap, min_support and the misalignment thresholds were set from
scale arguments and synthetic images, not tuned on renders. Limits: needs a KNOWN pre-turn belief (else NO_BELIEF);
outcomes outside the set (two wrong moves) can only give INCONSISTENT/UNDECIDED, never a correct identification;
results in §1 (rows dated 2026-12-19).

## 5. What the final planner may and may not read (`PROPOSAL`; extends plan draft §4/§8)

| May read (runtime) | May NOT read (audit / labels only) |
|---|---|
| RGB arrays from the camera service; *(step 8)* each frame's exposure factor (camera metadata, set by the camera's own metering of its images) | `qpos`/`xpos`/`xmat` of the core or cubies; `cube_logic.observe` readings |
| calibration file (fixed cameras), wrist-camera extrinsics computed from joint encoders by FK | segmentation renders, geom ids, depth (unless approved) |
| cube design constants and design colours (priors) | the harness's hidden scramble / recolour map |
| robot joint encoders, gripper apertures, wrist F/T (G4 robot signals); *(step 6)* FK of them on the robot's own geometry (occlusion mask) | G2 per-move audit checks, lattice residuals, magnet counters; *(step 6)* any cube body / geom / joint in the FK model |
| its own previous beliefs and commanded moves | `t0_observed_state`, `move.observed_state`, `final_observed_state` (oracle fields) |
| the planned grasp and whole-cube rotation (commanded, not measured) | label files (`out/labels.json` here) |

Enforcement: module boundary (perception imports no `mujoco`; `estimator.py` already does not), static AST test,
poison test with a positive control (plan draft §8.2). The D47 split of `out/inputs.json` (runtime) from
`out/labels.json` (labels) is the file-level version of this rule.

## 6. Held-out variation axes (`PROPOSAL`; ranges to be approved before any held-out render)

| Axis | Development range (D47 used) | Proposed held-out: interpolation / extrapolation |
|---|---|---|
| Light intensity per light | 0.6-1.4x | unseen draws in 0.6-1.4x / 0.4-0.6x and 1.4-1.8x |
| Light colour tint | ±8 % per channel | unseen / ±12 % |
| Light direction | 5-20° change | unseen / 20-35° |
| Headlight (ambient fill) | 0.6-1.4x | unseen / 0.4x, 1.8x |
| Sticker colour | 4 % relative s.d. per channel | unseen / 8 %, plus a hue shift of the orange/red pair |
| Cube pose in grip (unknown to estimator) | ±1.5 mm, 0.5-2° | unseen / ±3 mm (G2 t0 limit), 2-4° |
| Fixed-camera extrinsics error | 3 mm, 0.5° (all cameras) | 1 mm, 0.2° / 3 mm, 0.5° on one camera ("bumped") |
| Image noise / blur / gain | none | Gaussian noise σ 2-4 DN; 1-px blur / σ 6 DN; 2-px blur |
| Arm postures, grasps, orientations | 2 arm-B postures, G2 grasp, 4 orientations | planner postures from recorded tours (S3), all 24 orientations |

Rule: estimator and thresholds frozen before held-out renders; interpolation and extrapolation reported separately;
held-out visual draws from a registered stream disjoint from development (plan draft §12).

## 7. Compute estimate (`INFERENCE` from D47 measurements)

- Rendering: ≈ 1.0-1.1 core-s per 640 x 480 image (software EGL). Option B (4 cameras) x 35 observation points ≈
  150 core-s per tour; option E (6 cameras) ≈ 230 core-s. Against a 2.2-2.9 h six-move tour: 1.5-3 %.
- Estimation: 0.05-0.2 s per observation (prototype, legality completion included) → < 10 s per tour. Temporal fusion
  and hypothesis tests add little (hypothesis set ≤ 20 per turn).
- Memory: +160 MB per RGB renderer per process (one renderer can serve all cameras); fits the G4 free-memory rule.
- Offline classification battery: after state dumps exist, each held-out visual condition costs 4 renders + 1
  estimate ≈ 4.5 core-s per state; 300 states x 4 conditions ≈ 1.5 core-h. Cheap; closed-loop tours dominate.
- `ASSUMPTION`: a machine with GPU EGL would render much faster; not assumed for the budget (CPU-only rule).

## 8. Staged validation plan (`PROPOSAL`; every stage unscored except S8; numbers are proposed pass/fail lines)

| Stage | Question | Method | Pass (proposed) | Fail → |
|---|---|---|---|---|
| S0 render (done in D47 for kinematic states) | cost and determinism | 60 renders, repeat process | ≤ 2 core-s / image; bit-identical repeat on the same machine | already met (1.0-1.1 s; identical) |
| S1 calibration | L1 RGB-only calibration recovers design extrinsics; *(step 6)* the FK occlusion mask registers on the image | visual-only target, PnP (OpenCV only if approved, §9 Q7); *(step 6)* robot silhouettes from FK + calibration vs segmentation renders of the robot (labels only, audit side) | ≤ 1 mm and ≤ 0.1° vs L0 per camera; reprojection RMS ≤ 0.5 px; *(step 6)* robot silhouette boundary error ≤ 2 px (the mask margin) at the 99th percentile of boundary pixels near the cube; *(step 9)* plus the tolerance of row 33 as the acceptance limit (accuracy target unchanged) | use L0, report as limitation; *(step 6)* silhouette error > 2 px → raise the margin before S2 |
| S2 static reading, development | four-camera step-6 estimator (mask, alias check, saturation rule) on ≥ 100 kinematic states x development visuals | D47 probe scaled (≤ 10 renders per batch run); *(step 6)* must include: arm-B postures near the cube (planner postures, not `qpos0`), an over-exposure condition, and ≥ 20 one-camera bumps of 1-3° | *(step 6, revised)* 0 confident-wrong states; 0 wrong facelets in reported states; ≤ 0.5 % confident wrong facelets among all read facelets, each in an UNKNOWN state; 100 % of 1-3° bumps flagged with 0 wrong facelets from the bumped camera; 0 reads of robot pixels (audit: segmentation labels); ≥ 50 % states identified at single instants under interpolation visuals without camera jitter; abstention reported by reason (`robot_occluded`, `saturated_pair`, camera fault codes). *(step 9: measured 16/22 (0.50-0.89) on development states; revised line: exact 95 % lower bound ≥ 0.50 on ≥ 100 non-bright states (k ≥ 61/100), bright reported separately; see row 31)* | RCA from images before any change |
| S3 tour states | readability at real G4 stage poses; fusion across verified stages | deterministic re-simulation of committed dev tours with a state-dump hook (P-186 (6)), proven non-intrusive by `d.ctrl` hash | ≥ 95 % of t0 + fused stage beliefs KNOWN by the end of tour; 0 confident-wrong | fourth/fifth camera or wrist ablation to the user |
| S4 post-turn test | separation of {X, none, X2, X′, wrong layer, misaligned} | offline from S3 states + controller-target fault runs (CF1-CF3, CF5) on dev seeds | 0 confident wrong hypotheses; ≥ 90 % of faulted turns detected (rest UNKNOWN) | stop, RCA |
| S5 pose / slip | camera pose − robot-state pose detects CF4 | S3 clean stages + CF4 dev runs | clean 99th percentile < injected-slip 1st percentile (separable); then threshold registered | report overlap; no threshold |
| S6 isolation | static test, poison test, positive control | one dev tour prefix | identical `d.ctrl` hashes and decisions under poison; decision changes under the image-only positive control | stop |
| S7 closed loop, dev | camera-gated tours with CF1-CF7 and TF1-TF5 | dev seeds, tier 1 first | 0 missed injected faults (detected or SAFE_STOP UNKNOWN); false corrective actions reported per check type | RCA; pre-registration draft |
| S8 scored | pre-registered, reviewed, frozen | fresh seed block; held-out visuals | e.g. 0 confident-wrong in ≥ 300 states (95 % upper bound ≈ 1 %); abstention ≤ registered cap; 0 missed detections | G5 NOT PASSED, reported in full |

## 9. Injected-failure tests (backlog item 4; `PROPOSAL`; extends plan draft §9.2)

Injection rules as G4: faults act on controller targets/parameters or on rendering, never on the cube state during
execution; placed at a registered operation; both holds; G4 robot-signal rules stay active and the record shows
which channel detected first.

| ID | Failure | Injection (no state edit) | Detected by | Expected decision | Pass line (proposed) |
|---|---|---|---|---|---|
| CF1 missed rotation | B's commanded roll set to 0° | controller target | O2 hypothesis test: "none" beats X by ≥ τ_h | tier 1: SAFE_STOP KNOWN (state = pre-turn); tier 2: one RETRY | 100 % detected or UNKNOWN; never "X accepted" |
| CF2 over-rotation | roll 180° for a quarter turn | controller target | O2: X2 | SAFE_STOP / REPLAN | as CF1 |
| CF3 partial rotation | roll stopped at 30-60° | controller target | O2: misaligned (lattice score) or none/X after magnet settle | SAFE_STOP UNKNOWN if misaligned | never a confident lattice state while misaligned |
| CF4 slip in A's grip | A's grip force lowered during B's turn / carry | controller parameter | O1/O3/O4 camera pose − robot-state pose > slip threshold; state check | REOBSERVE → continue if state confirmed and pose within the registered limit, else SAFE_STOP | detection ≥ the S5 separability; 0 false accepts beyond the limit |
| CF5 wrong layer | B's turn grasp at the two-layer depth / adjacent-layer target | controller target | O2: wrong-layer hypothesis (or G4 jam_stop first) | SAFE_STOP | detected or UNKNOWN |
| CF6 pose ambiguity | declared setup-time whole-cube rotation by 90° about the pad axis that the planner is not told; or arm postures hiding the needed faces | setup (logged) / posture | centre mismatch (implemented, unit-tested on a synthetic render); identifiability flag | UNKNOWN → REOBSERVE at the next O-point → SAFE_STOP | never a confident state in the wrong frame |
| CF7 camera faults | one camera black; extreme lighting; a camera's extrinsics perturbed (file unchanged) | render parameters only | per-camera alignment residual; zero accepted samples | drop the camera, UNKNOWN for affected facelets; state only if still identifiable | 0 confident-wrong; D47 cam-jitter states already abstained (DEV) |
| CF8 drop (G4 A7d) | A's release before B closes (G4 TF5) | controller target | G4 A7d first; O3 cube absent / pose far | SAFE_STOP UNKNOWN | camera agrees with robot signals |

Clean operations: every camera-triggered REOBSERVE, RETRY, REPLAN or SAFE_STOP in a clean tour is a false corrective
action, reported per check type; G6 compounds them over long solves (plan draft §16).

## 10. Decisions the user must make before a G5 pre-registration (backlog item 4; recommendations are `PROPOSAL`)

| # | Decision | Options | Recommendation |
|---|---|---|---|
| 1 | Authorise G5 preparation in parallel with the G4 freeze (unscored, one MuJoCo process, memory rule) | now / after G4 sign-off | now, as unscored S1-S5 (like D21/D27/D47) |
| 2 | Camera hardware model | ideal pinhole RGB only / + noise, blur, distortion / + depth | RGB pinhole + noise and blur as held-out axes; no depth (keeps the claim RGB-only) |
| 3 | Number and placement of fixed cameras | rig3 / rig3 + low (option B) / more | option B (four fixed cameras; D47: 0 → 6/10 states reported) |
| 4 | Wrist cameras allowed? | no / ablation only / baseline | ablation only (FK-dependent extrinsics, close-range pose sensitivity, the only confident colour errors in D47) |
| 5 | Image resolution | 640 x 480 / 1280 x 960 | 640 x 480 baseline; 1280 x 960 only if S2 coverage falls short (≈ 4x render cost) |
| 6 | Camera definition | free cameras (no model change) / MJCF `<camera>` (model change + physics-invariance check) | free cameras with a versioned calibration file (no frozen model change) |
| 7 | Tools | numpy only / OpenCV (pinned, licence checked) for PnP and corners | numpy for the estimator; OpenCV only if S1 calibration needs it, as a separate approved dependency |
| 8 | Compute budget | cap per stage | ≈ 2 compute days for S1-S5 (kinematic + re-simulated states, rendering at ≤ 10 images per batch while other jobs run); closed loop sized after S7 |
| 9 | Observation schedule | O0-O5 (§3) / fewer points | O0-O5, no extra robot motion for perception |
| 10 | Recovery tier | tier 1 (detect + SAFE_STOP) / tier 2 (RETRY / REPLAN) | tier 1 for v1; tier 2 only after G6 solver choice (P-148 open) |
| 11 | Scrambled starts for G5 | sticker re-colouring (D27) / kinematically posed scramble at setup (D47 method, needs a physics settle check) / robot-executed scramble | evaluate D47's posed-scramble setup for physics (settle with magnets, no state edit after t0) as a G5 setup option; disclose it as declared episode setup |
| 12 | Pass reading | 0 confident-wrong + abstention cap / accuracy % | 0 confident-wrong (zero tolerance, exact bound) + registered abstention cap + 0 missed injected faults |
| 13 | Rule change for runtime inputs | keep P-181 R1 / add camera images | add "camera images and FK" as runtime inputs for G5 only |
| 14 | Where the facelet converter/validator lives | `src/rubiknetic/perception` (new, this branch) / under `cube_logic` | keep it in `perception` (cube_logic is G2-frozen); add a second, independently written converter (or D27's) for the verdict-side check |
| 15 | Seeds | which dev material may be reused; fresh blocks for pilot and scored | D27 seeds 29800-29809 as dev scrambles (already done in D47, disclosed); fresh registered blocks for S7 and S8 |
| 16 *(added 2026-12-19)* | Alignment search range | ±7 px / ±9 px / larger with an alias check | ±7 px; a larger offset is a camera fault, not a correction. Needs an alias check first: step 5 showed a 2° bump (≈ one sticker pitch) passes undetected. *(step 6: alias check built; keep ±7 px with the check, gap threshold 0)* |
| 17 *(added 2026-12-19)* | Completion cap | 6 / 8 / more | 8 (no gain beyond 8 in D47; more unknowns mean fewer legality constraints to catch misreads) |
| 18 *(added 2026-12-19)* | Misaligned-layer rule | flag ≥ 6° (D47) / lower / combine with a magnet-settle wait | keep ≥ 6° as a starting point; measure in S4 whether the magnets re-centre offsets < 6° before deciding |
| 19 *(added 2026-12-19)* | Facelet-level hazards found in step 5 | FK robot occlusion mask; saturated-channel rule for orange/yellow | build both before S2 (they target the only two confident misreads on fresh images). *(step 6: both built; fresh confident wrong facelets 13 → 0)* |
| 20 *(step 6; step 7 update)* | Saturation rule strength | as frozen (tol 1.0, all model gains) / tighter (tol 0.5: tuned 8/10 instead of 7/10 in the dev sweep) / off and rely on state-level checks / prevent clipping at the source (exposure control in the camera model) | keep the rule for S2 (it removed the only fresh misreads), and decide the camera exposure model (#2): an auto-exposure or HDR-like camera would remove most clipping and its abstentions. *(step 8: with auto-exposure no sticker pixel clipped in any exposed frame and no `saturated_pair` facelet remained; keep the rule as a safety net)* |
| 21 *(step 6)* | Occluder model | rendered geometry only (as now) / physical geometry incl. hidden pads / convex hulls (more conservative) | the geometry the camera can actually see; in simulation the rendered geoms; record the robot joint state with every observation (runtime input, §5) |
| 22 *(step 6)* | Robot FK as a runtime input | allow (robot self-model + encoders) / forbid | allow, extending #13: FK of the robot's own joints and geometry only; the FK model must not expose cube bodies to the perception code (perception still imports no `mujoco`; FK runs in the robot-state service) |
| 23 *(step 6)* | Abstention budget | report only / cap per reason | report by reason in S2; set caps only after S3 (fusion over stages is expected to recover most `robot_occluded` / `saturated_pair` facelets) |
| 24 *(step 7)* | Exposure / clipping at the source (Q-T) | (i) fixed exposure (as now) / (ii) per-camera auto-exposure emulated by a metering render: measure the clipped fraction in the projected cube region (image + assumed pose only), scale every light (and headlight) by 1/k and render again; MuJoCo's fixed pipeline is linear in light colours before clipping, so this equals a sensor exposure change (2 renders per observation, or 1 using the previous O-point's exposure like a real camera's lagging AE) / (iii) render without clipping (float buffer / HDR) — not available in the current renderer path, would need a model change | (ii) as a held-out-free camera-model option to evaluate in S2 on the bright condition: step 7 shows the saturation rules are safe (0 wrong facelets) but the 3 bright fresh states stay UNKNOWN with 9-12 free unknowns, so legality resolution alone does not recover them. Needs the camera-model decision (#2) first. *(step 8: (ii) implemented and evaluated on 4 fresh states, AE off vs on: bright 0/3 → 2/3 identified, light_shade 1/1 → 1/1, 0 wrong facelets; recommend (ii) as the G5 camera model, with the exposure factor passed to the estimator as metadata; decide metering-per-observation vs lagging exposure)* |
| 25 *(step 7)* | Saturated-pair resolution | `pair_domain_hue` (frozen) / `pair_domain` (also accepts the legality-forced colour against the hue reading) | keep `pair_domain_hue` for S2 (pre-written rule; identical on all renders); revisit only if S2 shows hue-conflict abstentions, which are exactly the fully clipped orange cases `pair_domain` resolves correctly in synthetic tests |
| 26 *(step 7)* | Layer-offset test in the post-turn decision | evidence only / gating (MISALIGNED → SAFE_STOP) | combine with `layer_alignment` in the O2 decision but keep it non-gating until S3/S4 show clean G2 turns end < 3° (audit-side lattice residuals answer this without rendering); a 5° offset is otherwise a confident lattice state. *(step 8: audit records answer it for the post-turn point: 419 clean turns, bound ≤ 0.83° + image error 0.88° < 3°; recommend making it gating at the post-turn point at 3° (a decision-log entry), evidence-only at other phase ends until their per-layer angles are measured; a 0.71 % exact upper bound per check is not a demonstrated false-alarm rate)* |
| 27 *(step 7)* | S3 observation schedule and gating | `S3_DYNAMIC_READING_DESIGN.md` §2, §7 | phase-end O-points; stop only on confident faults; abstentions defer; REOBSERVE = defer (renders are deterministic) |
| 28 *(step 7)* | False-alarm budget for G6 | per gating check f | f ≤ 5e-4 for ≤ 5 % solve loss over ~91 gating checks; claimed only with ~6,000 clean checks (S3 note §4) |
| 29 *(step 8)* | Exposure metadata as a runtime input | the estimator receives each frame's exposure factor / it must infer exposure from the image | receive it (a real camera reports exposure with each frame; it is camera-side data, not cube state); include it in the §5 runtime-input list |
| 30 *(step 8)* | Metering cost | metering frame per camera and observation (4 extra renders, as evaluated) / lagging exposure from the previous observation point (no extra render; first point of a tour at the design exposure) | evaluate the lagging variant in S2/S3 before choosing; it matches real cameras and costs nothing, but the first observation of a tour and lighting changes are read at a stale exposure |
| 31 *(step 9)* | S2 single-instant pass line | "≥ 50 %" point estimate (as written) / exact lower bound / report only | exact 95 % lower bound ≥ 0.50 on ≥ 100 non-bright development states without camera jitter (k ≥ 61/100; pass probability 0.997 at the measured 0.73, 0.46 at 0.60); bright condition ≥ 30 states reported separately without a line (2/5 today); fused identification judged in S3 (≥ 95 %) |
| 32 *(step 9)* | Next work on UNKNOWN states | S3 fusion over verified reorients / handoffs / white-sticker gate revision (dim-white rule, ring gate) / completion cap 10 | fusion first (no estimator change, no tuning render; proxy recovers 7/7 UNKNOWN states); the white-sticker gates only with new development renders and the step-5 grey-link hazard re-checked (upper bound +5 battery states); no cap change (+1 state only) |
| 33 *(step 9)* | Calibration tolerance (S1 acceptance) | none / per-axis limits / image-shift budget | per camera: rotation ⊥ optical axis ≤ 0.25°, roll ≤ 0.5°, translation ≤ 1 mm, principal point ≤ 2 px, focal ≤ 0.5 %; controlling quantity: predicted mean sticker shift ≤ 3 px and residual ≤ 0.5 px (≥ 4 px of the ±7 px range left for cube-pose error); runtime monitor: median |alignment shift| over a tour > 3 px → recalibration flag (evidence only) |
| 34 *(step 9)* | Alias-check margin | as frozen (fault when g < 0) / margin δ / two-face confirmation | revise before S2 and evaluate offline on the step-5/6 bumped-camera images and the battery (no new render): at nominal rig az270 has median gap 0.09 (min −0.28) and gives false faults; +1 % focal error caused 13 false faults and cost 7 states |
| 35 *(step 9)* | Seed block 34700-34739 | record as used, G5 development (D47 step 9) | record in the seed registry (decision-log entry with the other G5 seed blocks, brief A7 / E2-3); never scored |

## 11. Risks seen so far (`INFERENCE`)

1. Single-instant identifiability is the bottleneck, not colour: even all six cameras leave 4-6 facelets unread.
   Fusion over verified stages is required, so the stage checks (O2-O4) become safety-critical.
2. Close cameras plus millimetre pose error produce confident wrong facelets (D47 wristA). Any close view needs a
   reliable pose estimate or must be gated out.
3. The brightness-based pose refinement is biased (~1°); an unbiased pose / layer-angle estimator is still missing and
   is needed for CF3 (misaligned) and CF4 (slip).
4. Software rendering makes camera cost CPU cost; resolution increases are expensive.
5. Kinematic probe states lack contact-settled poses; S3 (re-simulated tour states) is the real test.
6. *(added 2026-12-19)* Confident wrong facelets occur on fresh images (robot occluder read as white; over-exposed
   orange as yellow), so facelet margins are not a safety guard on their own; state-level checks (colour counts,
   legality, the hypothesis test's contradiction rule) caught both. Tuning on 10 states overstated the gain (9/10 →
   5/10 on fresh renders).
7. *(added 2026-12-19)* The periodic sticker grid makes per-camera alignment alias at about one pitch (≈ 18 px at
   0.6 m); a camera bumped by ≈ 2° is not detected by the alignment residual. Risk 3 is partly addressed (layer angle
   now checked by `layer_alignment`); a cube-pose / slip estimator is still missing. *(step 6: all 6 bumped-camera
   images (1-3°) are now flagged, 3 by the alias check and 3 by the at-bound / poor-alignment codes; step 4 flagged 3.)*
8. *(step 6)* Safety now costs coverage: the step-6 estimator identified 3/8 fresh states at single instants (step 4:
   5/8) because over-exposed yellow/orange and robot-covered stickers are left unread. Single-instant identification
   below 50 % makes temporal fusion (§3) and exposure control more important; the 5° misaligned layer is still read
   as a lattice state.

9. *(step 7)* The coverage cost of the saturation rule is partly recovered by legality (step-6 fresh 3 → 5/8) but
   not on the new bright states (2/5, the three bright ones UNKNOWN with 9-12 free unknowns): single-instant
   identification on fresh renders is 7/13 over steps 6-7 combined for STEP7, near the proposed S2 50 % line and below
   it under bright light. Over-exposure is the limiting nuisance; exposure control (row 24) or fusion (S3) is needed.

10. *(step 8)* Exposure control recovered 2 of 3 fresh bright states (0/3 → 2/3) at no facelet error, but n = 4
   states; the third bright state stays UNKNOWN with 9 unknowns (cap 8). The emulation scales lights, which equals a
   sensor exposure only for lit surfaces (verified on sticker pixels); a real camera's noise floor at low exposure
   (e down to 0.25) is not modelled (no noise yet), so darker frames are only as good as the noise model allows.

11. *(step 9)* The first rate estimate (16/22, CI 0.50-0.89) rests on 22 development states, 4 orientations and 3
   arm-B postures; the bright condition stays weak (2/5). Identifiability, not colour, limits it again (4-5 stickers
   per state unseeable at that instant plus white stickers lost to safety gates), so single-instant identification
   is near its ceiling without fusion. The alias check is fragile on two cameras: it produced one false camera fault
   on unperturbed images and 13 under a 1 % focal error, costing abstention (never a wrong state).

## 12. Limitations of this document

- Planning text plus one small kinematic probe; no simulated tour state was rendered; all estimator numbers are DEV.
- The view table is from 10 states with two arm-B postures; G4 planner postures differ.
- Thresholds in §8/§9 are proposals for discussion, chosen from scale arguments, not from data.

## 13. Literature on cube-state recognition from images (short; verified 2026-12-18 unless stated)

| Source | What was checked today | What it establishes for G5 |
|---|---|---|
| OpenAI et al., "Solving Rubik's Cube with a Robot Hand", arXiv:1910.07113 (submitted 2019-10-16). https://arxiv.org/abs/1910.07113 ; full text https://ar5iv.labs.arxiv.org/html/1910.07113 (first ~100k of ~198k characters read) | abstract + vision/state-estimation sections | `FACT` (source): three RGB Basler cameras into a ResNet50-based network predicting cube pose and face angles (active axis, active angles mod π/2, absolute top-face angle); a modified Giiker cube supplies face angles to ~5° in most experiments; full-scramble success with vision face angles 0 % vs 20 % with Giiker face angles (10 trials each; ADR XXL policy). `INFERENCE`: face-angle tracking from images is the hard part; G5 should verify discrete outcomes (hypothesis test) rather than track absolute face angles. |
| Amiet et al., "Solving a Giant Rubik's Cube with a Quadruped Robot", arXiv:2610.24610 (submitted 2026-10-17). https://arxiv.org/abs/2610.24610 ; full text https://arxiv.org/html/2610.24610 | abstract + perception section | `FACT` (source): SAM 3 segmentation, RANSAC/ICP pose with a silhouette IoU ≥ 0.90 gate; faces rectified to 3 x 3 grids, facelets eroded 10 %; mean CIE-Lab colour classified by k-NN (k = 5, 5,819 labelled patches); visibility, validity and centre-colour gates; gates abstain (unseen cells) and aggregation fills gaps across views; classification 100 % indoors, 98.7 % outdoors (errors from specular highlights, overexposure, shadows); complete correct nets 5/5 indoor, 3/5 outdoor; no incorrect labels in aggregated nets; 1.3 s per frame. `INFERENCE`: the same structure as this design (gates + abstention + centre check + multi-view aggregation); its error causes (specular, overexposure) match the D27/D47 observations. Giant cube, RGB-D, different scale: not directly comparable numbers. |
| dwalton76/rubiks-color-resolver. https://github.com/dwalton76/rubiks-color-resolver | repository page | `FACT`: resolves per-square RGB to six colours for 2x2x2-7x7x7, MIT licence. Use of legality constraints is **not stated on the page** (the 2026-11-28 literature note read the code and reports legal corner/edge sets; not re-verified today). |
| hkociemba/RubiksCube-TwophaseSolver. https://github.com/hkociemba/RubiksCube-TwophaseSolver | repository page | `FACT`: GPL-3.0; an experimental webcam computer-vision module requiring OpenCV (`vision2.py` in the listing). `INFERENCE`: GPL code must not be copied into this project; reference only (as the literature note says). |
| Ng, Stanford report, "Rubik's Cube Reconstruction from Images". https://stacks.stanford.edu/file/druid:yj296hj2790/Ng_Rubiks%20Cube_Reconstruction_from_Images.pdf | **not verified today** (the PDF text could not be extracted by the fetch tool) | Cited only through `docs/research/G5_CUBE_STATE_VISION_LITERATURE_2026-11-28.md` (full text read then): YUV normalisation, piece-constraint maximisation, 2 views, 94 % facelets, 69 % error-free. |

Wider bibliography (25 entries with verification levels): `docs/research/G5_CUBE_STATE_VISION_LITERATURE_2026-11-28.md`.
No source found covers recognition under robot-gripper occlusion with legality-based completion in simulation; that
gap is stated, not claimed as novelty without a dedicated search.
