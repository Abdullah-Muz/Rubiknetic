# G5 decision brief (DRAFT; UNSCORED; NOT IN FORCE)

Written 2026-12-19 on branch `g5-perception-kickoff` (D47 step 8; step-9 additions in §E2, steps 10-11 in §E3, step 12 in §E4, 2026-12-19). **Nothing here is decided.** This brief merges the
decision lists of `G5_FEASIBILITY_DESIGN.md` §10 (rows 1-28), `G5_PREREG_OUTLINE_DRAFT.md` §8 (Q-A to Q-Z) and
`S3_DYNAMIC_READING_DESIGN.md` §7 (S3-a to S3-f) into one deduplicated list in plain language. Each item gives the
options, the recommendation (`PROPOSAL`), what it blocks, when it must be decided, and whether it needs a
`docs/DECISION_LOG.md` entry. DECISION_LOG gate table: **G5 NOT STARTED**; G4 is authorised for design and unscored
pilots (P-168) and not signed off.

"When" uses three levels:
- **Before pre-registration (PR)**: needed to write the G5 pre-registration; can be decided while G4 is still open.
- **After G4 sign-off (G4)**: depends on G4's frozen executor or result, or would change a G4 rule.
- **Later (L)**: can wait until a stage result (S2-S7) is in.

"Log" = a DECISION_LOG entry is needed (it changes a rule, a frozen artifact, a seed block, or a gate reading); "note"
= recording it in the pre-registration is enough.

Labels: `FACT` (committed record, code, approved decision), `DEV` (unscored D47 measurement), `INFERENCE`,
`PROPOSAL`.

---

## A. Scope and rules (decide first)

| # | Decision (sources) | Options | Recommendation | Blocks | When | Log |
|---|---|---|---|---|---|---|
| A1 | Start G5 preparation now? (row 1, Q-A) | now, unscored S1-S5 only / wait for G4 sign-off | now, unscored, one MuJoCo process, memory rule (as D47 has done) | all S1-S5 work | PR (now) | log |
| A2 | Runtime inputs for G5 (rows 13, 22; Q-M, Q-U) | keep P-181 R1 "robot signals only" / add camera images / add images + robot FK geometry | amend P-181 R1 for G5 only: "robot signals and camera images"; FK of the robot's own joints and geometry allowed for the occlusion mask, never cube bodies | the runtime-input contract, the isolation tests, every closed-loop stage | PR (wording); takes effect for G5 tours only after G4 sign-off | **log** (amends P-181 R1) |
| A3 | What "pass" means (row 12, Q-G) | 0 confident-wrong + abstention cap + 0 missed injected faults / accuracy % | zero confident-wrong (exact bound), a registered abstention cap, 0 missed injected faults | H1-H4 pass lines | PR | log (gate reading) |
| A4 | Recovery tier (row 10, Q-F) | tier 1 (detect + SAFE_STOP) / tier 2 (retry, replan) | tier 1 for v1; tier 2 only after the G6 solver choice (P-148 open) | fault-block design | PR | log |
| A5 | Clean-tour rule (Q-E) | REOBSERVE allowed and reported; a camera-triggered SAFE_STOP fails the clean tour / softer | as written (G4 D4 analogue) | H7, the clean block | PR | note |
| A6 | Compute cap (row 8, Q-O) | cap per stage | about 2 compute days for S1-S5; closed loop sized after S7 | scheduling | PR | log (cap) |
| A7 | Seeds (row 15, Q-L) | which material is development; fresh blocks for S7/S8 | D27/D47 seeds 29800-29809 stay development (disclosed); fresh registered blocks for S7 and S8, disjoint from G4's | S7, S8 | PR (S8 block may wait until G4 sign-off) | **log** (seed blocks) |
| A8 | Scrambled starts (row 11, Q-K) | sticker recolouring (D27) / kinematically posed scramble at setup + physics settle check / robot-executed scramble | evaluate the posed scramble with a settle check (magnets on, no state edit after t0), disclosed as episode setup | closed-loop task distribution | G4 (needs the frozen G4 executor) | log |

## B. Camera model and rig

| # | Decision (sources) | Options | Recommendation | Blocks | When | Log |
|---|---|---|---|---|---|---|
| B1 | Camera hardware model (row 2, Q-B) | ideal pinhole RGB / + noise, blur, distortion / + depth | RGB pinhole, noise and blur as held-out axes, no depth (**step 12: superseded by the proposal E4-1**, noise in development, sensor model `sensor_noise.py`) | held-out axes, S2 | PR | note |
| B2 | Exposure control (rows 20, 24; Q-T twice) | (i) fixed exposure (as D47 steps 1-7) / (ii) per-camera auto-exposure from a metering frame (D47 step 8) / (iii) HDR float rendering (not available without a model change) | (ii), as the G5 camera model: in step 8 it took fresh bright states from 0/3 to 2/3 identified with 0 wrong facelets (§E); costs one metering frame per camera and observation (or none with a lagging exposure taken from the previous observation point) | S2 bright condition, H2 under bright light | PR | note (camera model) |
| B3 | Fixed cameras (row 3, Q-C) | rig3 / rig3 + low camera (option B) / more | option B (four fixed cameras): rig3 alone identified 0 states at single instants in every D47 set | S1-S3 | PR | note |
| B4 | Wrist cameras (row 4, Q-D) | none / ablation only / baseline | ablation only (FK-dependent extrinsics; the only confident colour errors of D47 step 3 came from a wrist view) | ablation scope | PR | note |
| B5 | Resolution (row 5, Q-H) | 640 x 480 / 1280 x 960 | 640 x 480; larger only if S2 coverage falls short (about 4x render cost) | compute | PR | note |
| B6 | Camera definition (row 6, Q-I) | free cameras + versioned calibration file / MJCF cameras (model change) | free cameras, no frozen model change | S1 | PR | note |
| B7 | Tools (row 7, Q-J) | numpy only / OpenCV (pinned, licence checked) | numpy; OpenCV only if S1 calibration needs PnP, as a separately approved dependency | S1 | PR (or L if S1 needs it) | log if OpenCV is added |
| B8 | Occluder geometry for the FK mask (row 21, Q-V) | rendered geometry / physical incl. hidden pads / convex hulls | the geometry the camera can see (rendered geoms in simulation), stated in the registration | S2 occlusion | PR | note |

## C. Estimator settings to freeze before S2

| # | Decision (sources) | Options | Recommendation | Blocks | When | Log |
|---|---|---|---|---|---|---|
| C1 | Alignment search range (row 16, Q-P) | ±7 px / ±9 px / larger | ±7 px with the alias check (a larger shift is a camera fault, not a correction) | S2 | PR | note |
| C2 | Completion cap (row 17, Q-Q) | 6 / 8 / more | 8 unknown facelets | S2 | PR | note |
| C3 | Saturated orange/yellow handling (rows 19, 20, 25; Q-S, Q-W) | step-6 rule (abstain) / `pair_domain_hue` (legality resolves toward the hue reading; frozen in step 7) / `pair_domain` / off | `pair_domain_hue` (0 wrong facelets on every set; identical to `pair_domain` on all renders so far) | S2 | PR | note |
| C4 | Where the facelet validator lives (row 14, Q-N) | `perception` (new) / under `cube_logic` (G2-frozen) | keep in `perception`; the verdict side uses D27's separately written `legality.py` (1,800/1,800 agreement, DEV) | verdict tooling | PR | note |
| C5 | Abstention budget (row 23) | report by reason / cap per reason | report by reason in S2; caps only after S3 | S3 pass lines | L (after S3) | log (caps) |

## D. Turn verification and the observation schedule

| # | Decision (sources) | Options | Recommendation | Blocks | When | Log |
|---|---|---|---|---|---|---|
| D1 | Observation points (row 9, row 27, S3-a) | generic O0-O5 / G4 phase ends (`H0`, `TP`, `TR`, `H6_k`, `R6_k`, `C2_carry`, `HOLD_end`/`SAFE_STOP`) | the phase ends, no extra robot motion for perception | S3 | G4 (phase names come from the frozen G4 executor) | note |
| D2 | Gating policy and REOBSERVE (row 27, Q-Y, S3-b, S3-c) | stop on any abstention / stop only on confident faults, abstentions defer | stop only on confident faults; abstentions defer to the next point; SAFE_STOP if no KNOWN belief by the next turn's pre-turn point; REOBSERVE = defer (renders are deterministic) | S3, S7 | PR | log (control rule) |
| D3 | Misaligned-layer rules (rows 18, 26; Q-R, Q-X, S3-e) | absolute plateau test ≥ 6° (step 5) + relative layer-offset test ≥ 3° (step 7): evidence only / gating at the post-turn point / gating everywhere | see §E item 2: gating at the post-turn point at 3° is supported by the recorded clean turns; phase-end points stay evidence-only until per-layer angles there are measured | S4, CF3 | PR (post-turn point); L (other points, after S3) | log when made gating |
| D4 | False-alarm target for G6 (row 28, Q-Z, S3-d) | per gating check f | f ≤ 5e-4 per gating check (≤ 5 % solve loss over ~91 gating checks), claimed only with ~6,000 clean checks; otherwise report the bound achieved | G6 planning, H7 | L (after S3) | log (target) |
| D5 | G6 interface (S3-f) | perception outputs the colour (logical) state; verdict compares through a separate converter | as written | G6 | L (G6 design) | note |

## E. What D47 step 8 adds to these decisions (`DEV`, unscored)

1. **Exposure (B2).** Per-camera auto-exposure emulation (metering frame -> exposure factor from the clipped share and
   the colour model's brightest face; lights scaled by the factor; settings frozen and pushed before 30 fresh renders).
   Same 4 fresh states, AE off vs on: bright 0/3 vs **2/3** identified, light_shade 1/1 vs 1/1; 0 wrong facelets and 0
   confident-wrong in every cell; 0 clipped sticker pixels in any exposed frame. The fixed design exposure already
   clips 15-44 % of the sticker pixels of the two upper rig cameras in clean light, so an auto-exposure camera changes
   most frames of those cameras, not only bright ones. The estimator needs the frame's exposure factor as camera
   metadata (absolute brightness thresholds scale with it); without it darkened cameras were faulted
   (`poor_alignment`). n = 4 states: no rate is claimed. Combined fresh single-instant identification over steps 6-8
   for the current settings is not computed (the step-6/7 states were not re-rendered with exposure control).
2. **Layer-offset threshold (D3).** From 419 recorded clean turns (G2 scored + D10 pilot), the physical bound on the
   quantity the camera test thresholds is at most 0.83° right after a turn; with the largest image error seen on
   lattice renders (0.88°) the sum is 1.71°, below 3° in every case (exact 95 % upper bound of a false flag at the
   post-turn point: 0.71 % per check, limited by n). The phase-end residuals in D10 are per-cubie magnitudes; their
   loose bound (2 x residual) cannot exclude flags at 3° there (32/202 bounds ≥ 2.12°). `ASSUMPTION`: the
   post-turn camera observation is taken when the audit's `turn_error_deg` is measured (after arm B opens); later
   settling by the magnets is not covered. The upper bound 0.71 % is far above the f ≤ 5e-4 G6 target (D4), so
   gating would rest on the physical margin, not on a demonstrated false-alarm rate.

## E2. What D47 step 9 adds (`DEV`, unscored; updated 2026-12-19)

1. **First identification rate (B2, C2, S2 pass line).** Development battery of 22 fresh states (G5-development seed
   block 34700-34739; settings, sampling rule and stopping rule frozen and pushed before 155 renders), full current
   pipeline: **16/22 identified (exact 95 % CI 0.50-0.89)**, 14/17 without the bright condition (0.57-0.96), bright
   2/5; 0 confident-wrong states, 0 wrong facelets among 996 read. Auto-exposure off on the same states: 14/22, bright
   0/5. Development evidence, not held-out.
2. **Why the rest is UNKNOWN (C2, C5, D1).** 4 states exceed the completion cap (9-11 unread facelets) and 3 have
   ≥ 2 legal completions; none is caused by clipping, alignment or a legality conflict. The unread facelets are
   stickers no camera sees at that instant (FK occlusion mask 23, back faces 14) and white stickers rejected by the
   safety gates (22, 17 of them white). Fusion with one other whole-cube orientation recovers all 7 in a proxy;
   raising the cap to 10 recovers 1. Recommendation: fusion (S3) before any estimator change.
3. **Calibration tolerance (S1) and the alias check (C1).** The battery images read with a perturbed calibration
   (704 estimates: principal point ±2 px, translation ±1 mm, rotation ±0.5°, focal ±1 %, combined, and up to 3°):
   0 confident-wrong states. Shift-like errors up to about 3 px are absorbed; 0.5° pan/tilt (5 px) starts hitting the
   ±7 px alignment bound; all axes at their bounds halve identification (5-6/22); ≥ 1° flags every camera. A 1 % focal
   error costs 7 states through false `alignment_alias` faults: the alias check has almost no margin on rig az270 and
   the low camera (one false fault even with the exact calibration).

New decision items (`PROPOSAL`):

| # | Decision | Options | Recommendation | Blocks | When | Log |
|---|---|---|---|---|---|---|
| E2-1 | S2 single-instant pass line | keep "≥ 50 %" as a point estimate / exact lower bound / report only | exact 95 % lower bound ≥ 0.50 on ≥ 100 non-bright development states without camera jitter (k ≥ 61 of 100; power 0.997 at the measured 0.73, 0.46 at 0.60); bright condition ≥ 30 states reported separately, no pass line yet; fused identification is judged in S3 (≥ 95 %) | S2 | PR | note |
| E2-2 | Next estimator work | fusion (S3) first / white-sticker gate revision / higher cap | fusion first (no estimator change); the white-sticker gates only with new development renders and the step-5 grey-link hazard re-checked; no cap change | S3 scope | PR | note |
| E2-4 | Calibration acceptance tolerance (S1) | none / per-axis limits / image-shift budget | per camera: rotation ⊥ optical axis ≤ 0.25°, roll ≤ 0.5°, translation ≤ 1 mm, principal point ≤ 2 px, focal ≤ 0.5 %; predicted mean sticker shift ≤ 3 px, residual ≤ 0.5 px; alignment shift as a runtime recalibration monitor (evidence only) | S1 | PR | note |
| E2-5 | Alias-check margin (amends C1) | as frozen (g < 0) / margin δ / two-face confirmation | revise before S2, evaluated offline on the step-5/6 bumped-camera images and the battery (no new render) | S2 | PR | note |
| E2-3 | Seed block 34700-34739 | record as G5 development (used) | record it in the seed registry as used, G5 development (D47 step 9); never a scored block | A7, seed audit | PR | **log** (seed block) |

## E3. What D47 steps 10-11 add (`DEV`, unscored; added 2026-12-19)

Evidence (README step 10 and step 11):
- Step 10 item 1: edge alias check (`align_alias_mode="edge"`, `alias_margin.ALIAS10`): 0 false camera faults at
  exact calibration (old check 2), 0 missed bumps >= 0.5° (old 13); weakest camera rig az270, margin min 0.017.
- Step 10 item 2: fusion over one commanded reorientation (`fusion.fuse`) on the 22 battery states: 22/22 identified
  [0.85, 1.00], 0 confident-wrong; negative controls 66/66 UNKNOWN; kinematic stand-in for the regrip (same grasp,
  arm-B posture and lighting); lagged exposure in view 2 lost nothing (18/22 single view).
- Step 11 item 1 (`FACT` for this one run, n = 1, no rate): the real-pose harness (`real_pose_eval.py`, rule R1-R6
  pushed before rendering) on the first real A->B handoff of a recorded G4 development tour (seed 28146, short test
  recording, solved state): view 1 identified, view 2 UNKNOWN (10 unread, fingers of the real grasp), fused
  identified (VERIFIED, overlap 35), 0 wrong facelets, 12 renders. The runtime pose was the robot's FK belief
  (error 0.07-0.23°, 2.5 mm).
- Step 11 item 2: G5 -> G6 adapter (`perception.g6_adapter`) with an UNKNOWN contract (U1-U3), tested against a
  fixture made from the G6 worktree code.

| # | Decision | Options | Recommendation (`PROPOSAL`) | Blocks | When | Log |
|---|---|---|---|---|---|---|
| E3-1 | Alias check (amends C1, closes E2-5) | step-6 gap check (frozen in STEP9) / step-10 edge check with margin (ALIAS10) | edge check; report the az270 margin distribution in a held-out block before adoption | S2 | PR | note |
| E3-2 | Fusion rule (D1, E2-2) | none (single instants) / `fusion.fuse` (contradiction -> UNKNOWN, min_overlap 9, min_support 2; unverified -> view 2 alone) | `fusion.fuse` with these parameters; never a union without verification | S3, H3 | PR | note |
| E3-3 | Exposure at the second view (B2) | meter at every observation / lag the previous observation's factor | meter at every observation in S2 and in the real-pose harness (R3); lagged exposure as an S3 variant only (step 10: no loss, n = 22, same lighting) | S2, S3 renders | PR | note |
| E3-4 | Paired fused cell in S2 | S2 single instants only / plus one commanded reorientation per state | add it as a reported cell without a pass line until S3 | S2 size and compute | PR | note |
| E3-5 (new) | Runtime cube pose for real-pose evaluation and closed-loop G5 | commanded plan pose / robot belief (FK of the holding gripper + in-grip estimate, transferred at both-hold phases; seq_tour's `cube_from_A` convention) / vision pose refinement | robot belief (R2), with its error vs the simulated pose reported (scoring side only); vision refinement stays off | A2 wording, S3 | PR | note (part of A2's runtime-input table) |
| E3-6 (new) | G5 -> G6 interface and UNKNOWN contract (D5) | colour state with legality completion inside G6 / adapter with U1-U3 (only a legal KNOWN reading passes; no completion or guess in the adapter; UNKNOWN -> None -> NOT_CHECKABLE / solve STOP) | U1-U3 as in `g6_adapter.py`; the stop action (SAFE_STOP vs re-observe) follows D2 | G6 closed loop, H7 | PR (wording); G6 design | **log** (control rule, with D2) |
| E3-7 (new) | Real-pose evaluation rule as an S3 element | kinematic stand-ins only / recorded-tour re-rendering (R1 handoff pairs) / closed-loop tours only | recorded-tour re-rendering of every handoff of a development tour (R1), reported per handoff with the truth-change flag; no pass line until registered tours exist; scored use needs a registered recording and seed | S3 | after the full D50 recording (G4 pilot finished) | note |

## E4. What D47 step 12 adds (`DEV`, unscored; added 2026-12-19)

Evidence (README step 12; `results_noise.json`, `results_noise_rca.json`; rule N0-N6 pushed in `da8da56` before the
runs): an EMVA 1288 sensor model (`sensor_noise.py`; data-sheet parameters from FLIR BFS-U3-50S5 / BFS-U3-122S6 and
Matrix Vision BVS CA-BN4-0246ZC EMVA reports, read 2026-12-19) applied to every existing image set, 3 seeds x 4 levels,
2,418 estimates. `FACT`: **0 confident-wrong at every level** (single view, fused, N1-N3, bumped cameras); low level
(3-channel, 11 ke-) = noiseless outcome state for state; **nominal (colour Bayer, 9.5 ke-, 0 dB): single view 0/78
(AE sets) and 0/99 (fixed exposure), fused 35/66**; pessimistic and stress 0. Post-hoc RCA: temporal noise alone
costs 1 of 16 battery states; the Bayer mosaic with bilinear demosaicking alone costs all 16 (patch-uniformity gate
`max_chroma_mad` rejects ≈ 25 % of readable stickers); unperturbed cameras get alignment faults under nominal noise.

Step 13 (`DEV`, unscored; added 2026-12-19; README step 13): E4-2 carried out as a **development step only**
(protocol D0-D6 in `noise_dev.py`, pushed in `e32ff89` before any gate change; tuning set = 22 battery states, view 1,
noise seed 0; everything else only in the final check). Factor breakdown (tuning set, step-12 estimator): Bayer +
bilinear demosaic alone costs all 15 states temporal noise leaves, 0.5 px blur alone 8, 1 DN offset 2, PRNU and white
balance 0; both act through thin (2-4 px) grazing stickers. Revision (new `EstimatorConfig` fields, default off):
colour-filter-aware reading of measured photosite values, clean-interior sticker / ring subsets, uniformity thresholds
widened by the EMVA-predicted noise (one config for every level), alias check on the strict gates. Final check = rule
N0-N6 re-run unchanged (2,418 estimates), step 12 -> step 13: `FACT` **0 confident-wrong at every level** (unchanged);
**nominal: fused 35/66 -> 63/66, AE single view 0/78 -> 25/78, fixed exposure 0/99 -> 40/99, real-pose handoff
0/3 -> 3/3 (view 1 and fused); false alias faults on unperturbed battery cameras 17 -> 2** (poor_alignment 5 -> 5);
**but none / low single-view regress** (AE 19/26 -> 16/26 and 57/78 -> 48/78; step 8 loses 3 of 4 states) and
pessimistic stays 0. Targets: T1, T6, T7 met; T3 met for fused and fixed exposure, not for AE single view (25 < 29);
T2, T4 not met; T5 missed by one fault in one seed. `PROPOSAL` (not run): choose the reading from the camera's pixel
format (Bayer -> step-13 reading, 3-channel -> step-12 reading), which ties E4-2 to E4-1.

Step 14 (`DEV`, unscored; added 2026-12-20; README step 14): that proposal was run under a protocol pushed first
(`ba73030`, P0-P4 in `evaluate_noise.py`). The hypothesis was formed after seeing the step-13 results. The estimator
reading is chosen from the camera's **declared** pixel format only (`BayerRG8` -> step-13 reading, `RGB8` -> step-12
reading; unknown format refused). No free parameter and no tuning. Rule N0-N6 was re-run unchanged (2,418 estimates).
`FACT`:
- 0 confident-wrong at every level.
- none / low: the same outcome as step 12 in all 744 rows (AE single view 19/26 and 57/78, step 8 3/4, view 2 18/22,
  fused 66/66 at low, fixed exposure 69/99).
- Bayer levels: identical to step 13 row for row (nominal fused 63/66, AE 25/78, fixed 40/99).

Targets T1, T2', T3', T5', T6, T7 were met. T5' was set after step 13. The original T4 (pessimistic) stays missed,
and so does the original T5 (all faults, 2 / 2 / 3; the extra faults are `poor_alignment`). The format declaration is
trusted camera metadata (`ASSUMPTION`).

| # | Decision | Options | Recommendation (`PROPOSAL`) | Blocks | When | Log |
|---|---|---|---|---|---|---|
| E4-1 (amends B1 / PH-1) | Camera noise model | (a) ideal pinhole RGB, noise as held-out axis only (v0) / (b) EMVA sensor model in development and in S2, levels as `sensor_noise.LEVELS` / (c) choose a 3-channel or binned camera model (= low level) as the design camera | **(b)**: the v0 plan (a) would put the first noise exposure in a held-out block, where the step-12 result predicts ≈ 0 identifications; noise belongs in development. Model the camera as a colour Bayer camera (nominal) unless the user decides on (c) as a hardware choice (stated as an assumption about the real rig). Keep pessimistic as a reported cell and stress as a diagnostic | S2 freeze, H2 | PR (wording); hardware choice (c) is the user's | note; (c) would be a log entry (camera hardware) |
| E4-2 (new; development candidate exists, step 13) | Estimator revision for colour-camera images (before S2) | none / step-13 reading for every camera (as run) / step-13 reading only for Bayer cameras, step-12 reading for 3-channel ones (camera pixel format as metadata) / further work for pessimistic (the `poor_alignment` floor under blur and gain) | **still the user's decision.** If E4-1 = (b) (Bayer design camera): adopt the step-13 config as the S2 candidate (nominal fused 63/66, 0 confident-wrong); the pixel-format switch has had its pre-stated re-check (step 14: 3-channel levels = step 12, Bayer = step 13, 0 confident-wrong), so the step-14 config is the development candidate that serves either camera choice; if E4-1 = (c): keep the step-12 reading, the step-13 revision brings nothing for 3-channel images (it costs 3-9 single-view states). Pessimistic needs a separate step (poor_alignment floor was frozen here) | S2 | before S2 | note |
| E4-3 (new) | Safety claim under noise | report only / pass line | keep "0 confident-wrong under the adopted noise level" as part of H1 in S2 (step 12 and step 13: 0 in 2,418 estimates each, development) | H1 | PR | note |

## F. Items that need a DECISION_LOG entry (summary)

A1 (G5 preparation authorised), E2-3 (seed block 34700-34739 recorded as G5 development), **A2 (amend P-181 R1 for runtime cameras and FK)**, A3 (pass reading), A4 (tier 1),
A6 (compute cap), A7 (seed blocks), A8 (scrambled-start setup), B7 (only if OpenCV is added), C5 (abstention caps,
later), D2 (gating/control rule), D3 (when the layer-offset test becomes gating), D4 (false-alarm target), E3-6
(UNKNOWN contract at the G6 interface, with D2).
Everything else can be recorded in the pre-registration text.

## G. Suggested order

1. Now (no G4 dependency): A1, A3, A4, A5, A6, B1, B3-B8, C1-C4, D2; A2's wording; B2 after reading step 8;
   E3-1..E3-6.
2. After G4 sign-off: A2 takes effect for G5 tours; A7's scored block; A8; D1 (phase names from the frozen executor);
   E3-7 once the full D50 recording has been evaluated.
   E4-1 and E4-2 before the S2 freeze (E4-1 option (c) is a hardware choice for the user).
3. After S3: C5, D3 for the phase-end points, D4.

## H. Limits of this brief

- All evidence is from kinematic posed states and recorded audit fields; no closed-loop G5 tour exists.
- The recommendations are the D47 author's proposals; none is approved. The deduplication merged rows that ask the
  same question (e.g. row 13 + row 22 + Q-M + Q-U into A2; row 18 + row 26 + Q-R + Q-X + S3-e into D3).
