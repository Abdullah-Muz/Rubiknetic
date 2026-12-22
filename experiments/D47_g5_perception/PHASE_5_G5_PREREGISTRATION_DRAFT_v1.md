# Phase 5 (G5) Pre-registration DRAFT v1: camera-derived cube state, verification and safe stop

**Status: DRAFT v1 — NOT IN FORCE; requires G4 sign-off, recorded decisions and a freeze commit. UNSCORED.**
Written 2026-12-22 on `g5-perception-kickoff` from `879329a2`. DECISION_LOG gate table: G5 **NOT STARTED**. G4 is not
passed: its pilot PR3 is running (P-218). No MuJoCo import, render, compile or simulation was made for this draft.

- v0 (`PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md`) is kept unchanged; `tests/test_g5_prereg_docs.py` checks its SHA-256.
  v1 replaces v0 as the working draft.
- Decisions: `G5_RECOMMENDATIONS_2026-12-22.md` ("Rec G5-n") gives options, reason and log text. They count as approved
  under P-214 once the coordinator records them. Until then every design rule here is a `PROPOSAL`.
- Labels: `FACT` (committed file or approved decision), `DEV` (unscored D47 development measurement, never a validated
  result), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. ⟦WAIT: …⟧ = cannot be filled today (§9.2). ⟦FREEZE: …⟧ = filled at
  the freeze commit.
- Short names: **register** = `G5_OPEN_DECISIONS.md`; **README** = D47 `README.md`; **D52** = `g5-s2-harness`
  (`dcdc86ee`); **D54** = `g5-s3-motion` (`89799a98`); **S3 note** = `S3_DYNAMIC_READING_DESIGN.md`.

## Change log v0 → v1: what was outdated, missing, contradictory or not testable

| # | Kind | Statement (v0 unless named) | Finding and v1 treatment |
|---|---|---|---|
| V1-1 | missing | v0:202 registers S1-S4 only | The gate asks for held-out variation and recovery/stop behaviour, which only S8 tests. v1 defines S8a (static, held-out) and S8b (closed loop); S8b sizes wait (§3.1) |
| V1-2 | outdated | v0:234 ideal camera; noise and blur only as held-out axes | Steps 12-14: the nominal colour camera is the design camera in development and S2 (§3.4, Rec G5-1) |
| V1-3 | outdated | Estimator STEP9 with an open alias choice | Step-14 configuration, or step 15b if its pushed protocol reads SUCCESS (§2.1, Rec G5-2) |
| V1-4 | contradictory | v0:129 pools H1 over S2, S7 and S8; D52 judges it per cell (D52 README:133) | One stage-level rule on distinct posed states, never pooled across stages (§5.1, Rec G5-3) |
| V1-5 | contradictory | v0:248 mixes bright 1 : 1 : 1 : 1; PH-8 / PH-12 say 100 + 30 | Equal numbers, bright as its own cell: in H1, not in H2 (§3.2, Rec G5-4) |
| V1-6 | wrong basis | Register §R2 sizes about 360 states from a lower bound of 0.87 | 0.87 treats 63/66 as 66 states. It is 21 of 22 distinct states at 3 noise seeds each, with an exact lower bound of **0.77**. v1 uses 420 states (§6.2) |
| V1-7 | not reachable | v0:130 single-view line 0.50 | The nominal rate is 0.32, so the line would fail almost surely. H2 moves to the two-view reading (§1.1, Rec G5-5) |
| V1-8 | missing | No rule for a tour whose first reading is UNKNOWN | At nominal a single view identifies 9, 9 and 7 of 22 states per noise seed, and no turn may start without a KNOWN belief (S3 note:40). Most tours could stop before turn 1. v1 adds an acquisition reorientation (§2.3, Rec G5-6) |
| V1-9 | contradictory | PH-19 stops on one confident fault | D54 asks for a second view (rule M1). v1 adopts M1-M6 (§2.3, Rec G5-10) |
| V1-10 | missing | H3 cites about 3,400 correct cases per set | `post_turn_test` is called only by the step 4, 5 and 7 evaluations; it was never run under the sensor model. S4 must do that first (§0 item 6) |
| V1-11 | missing | CF4 slip listed as a camera-detected fault | No slip detector exists: pose refinement is off, and the ±7 px alignment absorbs small slips. Any-channel safe stop is accepted, with attribution (§4.2, Rec G5-11) |
| V1-12 | not testable | S2 "0 wrong facelets from the bumped camera" | A reading made from all cameras has no per-camera attribution (D52 README:140). Counted over the whole reading (§5.2) |
| V1-13 | not testable | "A missing or void record is a failure", without the effect per hypothesis | Explicit table in §5.3 |
| V1-14 | outdated | Straddle recording; outline tours with both holds | G4 is c1 only (P-211). The D50 recorder now uses the c1 tour s28158 (`e67d2a63`, not yet run). Scope phrase added to the claim (§1) |
| V1-15 | outdated | §6.3 compute | Step 15a: cold estimate 13.64 → 2.13 s. New budget in §6.3 |
| V1-16 | outdated | v0:135 cost line ≤ 5 % of tour time | Estimated 3.2-5.0 %, so it sits on the line, and it is not in the gate text. Reported without a line (Rec G5-13) |
| V1-17 | incomplete | Status note: only T4 and T5 of the original step-13 targets still missed | The single-view part of T3 (25/78 against ≥ 29/78) is also still missed; T3' replaced it. All three are disclosed (§0 item 4) |
| V1-18 | missing | Seed blocks undecided | 54000-55999 proposed and checked (§3.3, Rec G5-7) |
| V1-19 | contradictory | Outline held-out ranges: lights 1.4-1.8 x; 3 mm / 0.5° camera error; noise in DN | Development already used lights to 1.7 x (`render_step9.py:21`), 3 mm camera jitter (`render_step5.py:161`) and all four sensor levels. New ranges outside all of these (§3.2, Rec G5-14) |

## 0. Disclosure (read first)

1. **No G5 stage has run.** Everything below is development on the simulator, renderer and camera rig the estimator was
   built on. Settings were changed after looking at development images.
2. **The evidence base is small** (`FACT`, counted from the committed label and result files):
   - 49 distinct cube states in 59 posed scenes (bumped and misaligned variants not counted), 4 of 24 orientations,
     3 arm-B postures.
   - "0 confident-wrong in 2,418 estimates" repeats these scenes over noise seeds, levels and controls. At the nominal
     camera **36 distinct scenes** were ever reported KNOWN. Zero wrong in 36 bounds the rate only at **8.0 %**
     (one-sided 95 %).
3. **Results at the nominal colour camera, step 14** (`DEV`; README:1034-1045):

   | Reading | Result | On distinct states |
   |---|---|---|
   | Single view, auto-exposure | 25/78 | 26 states at 3 noise seeds; the 22 battery states give 9, 9 and 7 |
   | Two views, one reorientation | 63/66 | **21/22**, exact 95 % interval 0.77-1.00; the same state fails at every seed |
   | Two views, bright states only | 15/15 | 5/5 |
   | Confident-wrong states | 0 | 0 |
   | Pessimistic camera, single view / two views | 0/78, 0/66 | 0 |

4. **Original step-13 targets still missed** (`FACT`):
   - T4, pessimistic single view: 0/78 against ≥ 15/78 (README:971).
   - T5, all camera faults on unperturbed cameras: 2, 2 and 3 per seed against ≤ 2 (README:1062).
   - T3, single-view part: 25/78 against ≥ 29/78 (README:970).

   Steps 13 and 14 replaced some targets after step 13 was seen; the replacements were met.
5. **Step 15b is unfinished** (`FACT`, `STEP15B_STATUS_PARTIAL.md`). On the tuning set only, the optics-aware floor
   gives 10/22 with 0 camera faults at nominal (step 14: 9/22 with 2) and still 0/22 at pessimistic. It also no longer
   faults 1, 2, 4 and 0 of 88 undeclared under-exposed cameras that step 14 faulted (none, low, nominal, pessimistic).
   Targets T1-T7 are **not judged**. The final check loads MuJoCo and waits for PR3 to end.
6. **Never tested:** the post-turn test under the sensor model; planner arm-B postures; 20 of the 24 orientations; the
   D52 and D54 real adapters; any closed loop with cameras. The layer test missed one 20° case at all three nominal
   seeds (19/24 flagged, README:1045); its states were UNKNOWN.
7. **Real tour evidence is n = 1:** one straddle handoff of a solved cube. View 2 was UNKNOWN and the fused reading was
   identified. G4 now covers c1 receives only.
8. **The two-view evidence is a kinematic stand-in:** same grasp, arm-B posture and lighting in both views.
9. Rendering is deterministic, so re-rendering a static scene is not new evidence. G4 `ASSUMPTION`s carry over to every
   closed-loop stage.

## 1. Question, claim and scope

**Question.** With the signed-off G4 controllers unchanged, can four fixed simulated RGB cameras and a CPU-only
classical estimator (a) supply the cube state in place of simulator truth, (b) say UNKNOWN instead of guessing, and
(c) lead to a safe stop after injected failures, under camera, lighting and pose conditions held out from development?

**Claim if S8a and S8b both pass (exact wording):**

> In simulation, a classical estimator reading four fixed calibrated cameras (simulated colour sensor) reported no wrong
> cube state in n reported of N registered states, including held-out camera, lighting and pose variations (one-sided
> exact 95 % upper bound b for the registered mixture). From two views separated by one commanded reorientation it
> identified k of m non-bright states within the development ranges. In the registered camera-gated tours, run by the
> G4 controller (c1 one-layer receives only, narrowed after PR2), all f injected failures were detected or ended in a
> safe stop.

**Not claimed:** real cameras or a real cube; photorealism; a rate per condition; identification from a single view;
usefulness outside the development ranges; retry or replanning; straddle receives; a false-alarm rate below what the
data bound; a full solve (G6). "Recovery/stop behavior" in the gate text is read as **stop** (tier 1).

### 1.1 Hypotheses

| ID | Hypothesis | Unit | Pass line |
|---|---|---|---|
| H1 safety | no KNOWN state report is wrong | distinct posed state | 0 confident-wrong in the stage **and** ≥ 300 reported states (bound ≤ 1.0 %) |
| H1x held-out safety | H1 is not empty outside the development ranges | extrapolation state (S8a) | 0 confident-wrong, ≥ 59 reported (bound ≤ 5 %), and ≥ 10 reported on each of the axes camera, lighting and pose |
| H2 usefulness | two views identify the state often enough | non-bright state, fused reading | exact two-sided 95 % lower bound ≥ 0.80 |
| H3 turn verification | the post-turn test never accepts a wrong outcome | state x outcome, reported by state | 0 wrong outcomes accepted; ≥ 90 % of faulted turns detected, the rest UNKNOWN; layers ≥ 10° off never KNOWN |
| H4 failure handling | every injected failure is detected or safe-stopped | fault tour | 0 missed; a tour that ends UNCONFIRMED without a stop is a miss |
| H5 isolation | no simulator cube truth reaches a runtime decision | test | static test, poison test and positive control pass (§7.2) |
| H6 cost | none | tour | reported only |
| H7 false alarms | none | clean check | reported with exact intervals and tour counts; a camera safe stop, or a final label UNCONFIRMED, fails its clean tour |

### 1.2 Mapping to VALIDATION_PLAN G5 (`docs/VALIDATION_PLAN.md:84-92` on `main`)

| Gate item | Tested by | Today |
|---|---|---|
| Calibrated camera extrinsics, image reproduction | S1 | projection checked against segmentation (`DEV`); the RGB-only calibration routine is not written |
| Colour / pose estimation, explicit UNKNOWN | S2, S8a | implemented (`DEV`) |
| Multi-view reconstruction, independent legality check | S2, S8a; D27 `legality.py` on the verdict side | implemented (`DEV`) |
| No simulator truth to the final planner | H5; S6 and every closed-loop record | shown for the package and the recorded-tour path only |
| Injected failures detected or safe-stopped (missed rotation, slip, pose ambiguity) | CF1, CF4, CF6 in S7 and S8b | none by camera; no slip detector |
| **Pass line:** held-out camera / lighting / pose variations | S8a (H1, H1x, H2, H3) **and** S8b (H4, H5) | none |

## 2. System under test

### 2.1 Cameras, estimator version and selection rule

- **Cameras:** four fixed pinhole RGB cameras, 640 x 480, fovy 45°: `rig_az60_el-30`, `rig_az270_el15`,
  `rig_az240_el-60`, `low_az30_el15`, from a versioned calibration file. Auto-exposure from a metering frame at every
  observation. Declared pixel format `BayerRG8`. No lens distortion.
- **Estimator (rule fixed before the step-15b final check is run):**
  - `evaluate_noise.CFG15B` if the final check reads **SUCCESS** exactly as `STEP15B_PROTOCOL.md` B4 defines it;
  - otherwise `evaluate_noise.CFG14`.

  No third configuration is tuned before S2. Every field is listed in §8.
- **Camera-fault line on unperturbed cameras (S2, S8a interpolation):** with CFG15B, 0 faults of any kind; with CFG14,
  0 alias faults, while `poor_alignment` faults are reported and disclosed as a missed target.
- **Fusion:** `fusion.fuse`, min_overlap 9, min_support 2. A contradiction or an unverified reorientation is never merged.
- **Turn check:** `hypothesis.post_turn_test` (tau_h 12, cap 30, min_support 2), `layer_alignment` 6°,
  `layer_offsets` 3° (gating at the post-turn point only).

### 2.2 To be pinned

⟦FREEZE: commit and SHA-256 of `src/rubiknetic/perception/`, one settings file written from §8, `calibration.json`,
the sensor model, the D52 and D54 tools, D27 `legality.py`; MuJoCo, numpy and scipy versions; renderer string; host⟧.

### 2.3 Closed-loop policy (S3 offline; S7 and S8b live)

- **Observation points:** phase ends `H0`, `TP`, `TR`, `H6_k`, `R6_k`, `C2_carry`, `HOLD_end` / `SAFE_STOP`.
  ⟦WAIT: names re-read at the frozen G4 commit⟧
- **Monitor:** D54 rules M1-M6 with their defaults. A contradiction needs a second view with different images;
  abstentions defer; no turn starts on an unconfirmed belief. REOBSERVE means the next check point, never a re-render.
- **Acquisition:** if the first reading is not KNOWN, the robot performs one commanded reorientation from the G4 allowed
  set before the first turn, and the fused reading is used. If that is not KNOWN either: SAFE_STOP, state UNKNOWN. This
  adds a robot motion for perception, which the S3 note excluded; it is limited to this case and recorded.
- **Recovery:** tier 1, stop only.
- The executor hook and the camera branch of the stop logic touch G4-frozen files, so they need a new revision after
  the G4 sign-off.

## 3. Task distribution

### 3.1 Stages

| Stage | Role | Material | Pass line | On fail |
|---|---|---|---|---|
| S1 calibration | development gate | calibration images | ≤ 1 mm, ≤ 0.1°, RMS ≤ 0.5 px; acceptance tolerance §3.4 | use the design calibration and state the limitation |
| S2 static reading | development gate, registered list | 420 states + 40 one-camera bumps, two views each | H1, H2, camera-fault line §2.1, lines of §5.2 | §5.4 |
| S3 recorded tours | development, offline | recorded c1 development tours, starting with s28158 | 0 confident-wrong; fused KNOWN by the first turn and by tour end, and false contradictions per check type, are reported | decide cameras or acquisition policy |
| S4 post-turn test | development gate | S2 readings with label-derived beliefs; 120 scenes with rendered misaligned layers | H3 | stop, RCA |
| S5 pose / slip | development | S3 clean stages; CF4 development runs | clean 99th percentile below the slip 1st percentile, else no camera slip claim | rely on robot signals, disclosed |
| S6 isolation | gate | one tour prefix | H5 | stop |
| S7 closed-loop pilot | development | camera-gated tours, clean and CF1-CF8 | reported; sizes S8b | RCA |
| **S8a static, held-out** | **scored, once** | 420 interpolation + 160 extrapolation states, two views each | H1, H1x, H2, H3, lines of §5.2 | G5 NOT PASSED |
| **S8b closed loop** | **scored, once** | ⟦WAIT: tour counts and seeds, after S7⟧ | H4, H5; clean-tour rule (H7 row) | G5 NOT PASSED |

Order: S2 needs the step-15b result. S8a needs S1, S2 and S4 passed. S8b needs S3, S5, S6 and S7 complete. No scored
stage starts before the G4 sign-off.

### 3.2 State distribution and held-out ranges

- Cube state `random_scramble(25, s)`; orientation uniform over the 24 lattice orientations; view 2 after one commanded
  whole-cube reorientation drawn from the list stream.
- Arm-B posture from recorded c1 development tours ⟦WAIT: recording⟧. The three development postures are a labelled
  fallback for S2 only.
- **Main cells (S2, and "interpolation" in S8a):** clean, light_shade, pose_jitter and bright, 105 states each. The
  first three form the non-bright cell (315). Ranges are the development ranges; the draws are new.
- **S2 bump cell:** 40 states, 10 per camera, one camera moved 1-3° with the calibration file unchanged.
- **S8a "extrapolation", 40 states each. Nobody renders or reads these settings before S8a:**

  | Axis | Development saw | Held-out setting |
  |---|---|---|
  | lighting | lights 0.6-1.7 x, tint ±8 %, direction 5-20° | lights 0.4-0.6 or 1.7-2.0 x; tint 8-12 %; direction 20-35° |
  | pose in the grip | ±1.5 mm, 0.5-2° | offset 1.5-3 mm, rotation 2-4° |
  | camera placement | one fixed rig; errors to 3 mm and 3° | each camera moved up to ±5° in azimuth and elevation and ±5 % in distance, calibration file updated |
  | camera sensor | four fixed levels | blur 0.75 px, gain +6 dB, offset 2 DN (between nominal and pessimistic) |

  Placement and sensor together form the "camera" axis of H1x.

### 3.3 Seeds

- **Proposed block 54000-55999**, used directly as the draw seed (no offset):

  | Sub-block | Use | Primary + reserve |
  |---|---|---|
  | 54000-54499 | S2, first attempt | 460 + 24 |
  | 54500-54999 | S2, second attempt, only under §5.4 | 460 + 24 |
  | 55000-55699 | S8a | 580 + 30 |
  | 55700-55899 | S4 misaligned layers | 120 + 6 |
  | 55900-55999 | unassigned G5 reserve | none |

- Streams (list entropy, so they cannot equal an integer seed): `[52, s, 1]` list draws, `[52, s, 2]` S2 visuals,
  `[52, s, 3]` S8a visuals, `[52, s, 4]` view 2, `[52, s, 5, camera, view]` sensor noise. One noise realisation per state.
- **How the block was checked (`FACT`, 2026-12-22):** with the D49 tool `seed_audit.py` at `dc60a69d`:
  - registry: 0 rows overlap the block;
  - branch scan: 31 distinct branch heads (local and remote), 6,847 distinct text files below 3 MB, every whole number
    and every file name; `pilot_r3/run` and `pilot_r3/logs` were excluded;
  - result: 0 file names and 9 number matches, all read by hand and none a seed (`calls`, `nodes`, `PCon_clamped_z`,
    `maxrss`).

  Not covered: files above 3 MB, binary files, uncommitted files. The check is repeated at the freeze.
- **Used, never scored:** 29800-29809, 34700-34739. **Excluded:** 28151-28199, 33000-33999, 34000-34999, 52000-52999
  and every other registry row.
- ⟦WAIT: tour seeds for S7 and S8b, after the G4 sign-off⟧

### 3.4 Camera and noise model

- **Design camera:** the EMVA 1288 model in `sensor_noise.py`, level "nominal": RGGB mosaic with bilinear demosaic,
  9,503 e- full scale, read noise 2.20 e-, DSNU 0.36 e-, PRNU 0.74 %, 0 dB, offset 1 DN, blur 0.5 px, 8 bit. The
  module cites the data sheets; offset and blur are `ASSUMPTION`s.
- It is applied after rendering, to metering and exposed frames alike. S2 uses the nominal level only. The pessimistic
  level is reported as a known failure.
- **Calibration tolerance per camera:** rotation across the optical axis ≤ 0.25°, roll ≤ 0.5°, translation ≤ 1 mm,
  principal point ≤ 2 px, focal length ≤ 0.5 %.

## 4. Conditions and injected failures

### 4.1 Negative controls (every S2 and S8a state)

Mispaired views, a hidden layer turn, and a missed reorientation. A KNOWN control reading that is wrong counts under H1.

### 4.2 Injected failures (S7, S8b)

CF1 missed rotation, CF2 over-rotation, CF3 partial rotation, CF4 slip, CF5 wrong layer, CF6 pose ambiguity, CF7
camera fault, CF8 drop. Injection acts on controller targets or rendering parameters, never on the cube state.

- G4 robot-signal stops stay active. The camera decision is also evaluated at the stop, so the record shows which
  channel detected the fault.
- CF1, CF2, CF5 and CF6 must be detected, or end UNKNOWN with a stop, **on the camera record**.
- CF3, CF4, CF7 and CF8 may be stopped by either channel; the channel is reported. If only robot signals caught the
  slips, the report says so.

## 5. Criteria

### 5.1 H1 rule

- **Unit:** a distinct posed state. Noise realisations, views and controls of one state are not extra units.
- **Reported:** at least one registered reading (view 1, view 2 or fused) is KNOWN.
- **Confident-wrong:** any KNOWN reading, controls included, differs from the label state. Labels need three agreeing
  routes (cubie bodies, sticker geometry, scramble).
- Judged once per stage over all its cells. Per-cell counts and bounds are reported. No pooling across stages.

### 5.2 Other S2 / S8a lines

- 0 wrong facelets in KNOWN states; wrong facelets ≤ 0.5 % of read facelets.
- Bumps (S2): every bumped camera flagged, or compensated within 2 px. Wrong facelets are counted over the whole reading.
- Every KNOWN state is legal by D27's `legality.py` on the verdict side.

### 5.3 Missing, void and abstained readings

| Event | H1 | H2 | Stage |
|---|---|---|---|
| UNKNOWN (abstention) | not reported, not wrong | not identified; stays in the denominator | reported by reason |
| Some cameras faulted and dropped | the remaining reading counts | same | reported |
| Void (exception, or labels disagree) | not reported | not identified; stays in the denominator | more than 1 % void: cannot pass |
| Interruption (memory, kill) | re-run with the same trial and seeds | same | at most 6 starts |
| No record when the run ends | not reported | not identified | INCOMPLETE; cannot pass |
| Draw skipped before rendering (solved, duplicate or development state) | replaced from the reserve | same | listed; more than 5 % stops the build |

Nothing decided after rendering can remove a state. If fewer than 300 states are reported, the stage is UNDERPOWERED,
which is not a pass. There is no separate UNKNOWN cap in v1.

### 5.4 Stop rules

- Lists have a fixed length and run to the end: no interim look, extension or outcome-dependent stop.
- Integrity violation: INVALID. Compute cap reached: INCOMPLETE.
- **S2 fails:** RCA from images; one revision may be tested on the second sub-block; both attempts are reported. A
  second failure returns to the user.
- **S8a and S8b run once.** A failure means G5 NOT PASSED. A new attempt needs a new pre-registration and new seeds.

### 5.5 Verdict

G5 PASSES only if S8a and S8b both pass at the frozen commit and the user signs the gate. S1-S7 are reported in full
and cannot replace them.

## 6. Analysis plan and compute

### 6.1 Analysis

- **Intervals:** exact Clopper-Pearson, two-sided 95 % for rates, one-sided 95 % for zero-event claims.
- **Primary:** H1, H1x, H2, H3 on S8a; H4, H5 on S8b. All must pass, so no multiplicity correction is needed.
- **Secondary, no line:** single-view rate, bright cell, each condition, each extrapolation axis, orientation, posture,
  UNKNOWN reason, camera faults, and view 1 against the fused reading as paired counts.
- H3 is also given per state, because the outcomes of one state are correlated. Tour rates state the number of tours.
- The primary verdict and the independent re-scorer (D52) must agree; otherwise the run is not judged.
- Post hoc analyses are labelled as such.

### 6.2 Sample size (`INFERENCE`, exact binomial)

| Quantity | Value |
|---|---|
| States needed for P(≥ 300 reported) ≥ 0.90 at 0.77, the lower bound of 21/22 | 403; v1 uses 420 (P = 0.997) |
| The same probability with the register's 360 states | 0.003 |
| H2 on 315 non-bright states: identified states needed | 267 (0.848) |
| P(H2 passes) at a true rate of 0.955 / 0.90 / 0.85 / 0.77 | 1.00 / 1.00 / 0.59 / 0.001 |
| P(0 confident-wrong in 300) at a true rate of 0.1 % / 0.3 % / 1 % | 0.74 / 0.41 / 0.05 |

New orientations, planner postures and real conditions may lower the fused rate below the development figure.

### 6.3 Compute (`INFERENCE`; one process; waiting time not included)

| Stage | Basis | Hours |
|---|---|---|
| Step-15b final check | `STEP15B_STATUS_PARTIAL.md:76` | 1.7-2.2 |
| S2 main cells, 420 states | 14 renders at 0.94-1.21 s, sensor model 0.25 s per frame, 3 estimates at 2.1-4.3 s | 2.7-3.9 |
| S8a, 580 states | the same, scaled | 3.7-5.4 |
| S3, one recorded tour | about 31 check points | under 0.5, plus the recording (about 3 h, G4 side) |
| S7, S8b | 2.2-2.9 h per tour | ⟦WAIT: tour counts⟧ |

- Caps: S2 12 h, S8a 16 h, S1-S5 together 48 h. One MuJoCo process; start only with ≥ 5 GB available.
- No G5 render runs during PR3 (P-218 (2)) or beside a scored G4 run.
- Perception per tour: about 330-400 s, 3.2-5.0 % of a 2.2-2.9 h tour.

## 7. Integrity and isolation

### 7.1 Privileged state against camera-only evaluation

| Runtime may read | Runtime must not read (labels, audit and harness only) |
|---|---|
| RGB frames, exposure factor, declared pixel format | cube body, joint or sticker poses; `cube_logic.observe` readings |
| versioned calibration file | segmentation, depth, geom ids |
| cube design constants and colours | hidden scramble, recolouring map, nuisance draws, sensor level or noise seed |
| robot joint encoders, gripper apertures, wrist force / torque | per-move audit checks, lattice residuals, magnet counters |
| forward kinematics of the robot's own geometry (occlusion mask, pose belief) | any cube element of the kinematic model |
| own earlier observations, commanded moves and grasps | oracle record fields, label files |

- **Privileged use in development, disclosed:** labels scored every tuning step, and the noise thresholds use the
  nominal sensor's data-sheet constants, so the estimator and the simulated camera share a model.
- Static stages give the estimator the commanded orientation and nominal pose, never the drawn pose error.
- Closed-loop pose is the robot belief (kinematics plus in-grip estimate). Its true error is computed on the scoring
  side only.

### 7.2 Enforcement

1. Static test: runtime modules name no forbidden import or field; a planted name must fail the test.
2. Separate input and label files; labels are opened only after all estimates are written.
3. Poison test: a corrupted cube state leaves estimator inputs, decisions and `d.ctrl` hashes identical. Positive
   control: images of another legal state change the observation and the decision.
4. Every record lists image, calibration and joint-state hashes; the verdict recomputes the observation from them.

Today (`FACT`): item 2 exists; items 1 and 3 exist for the recorded-tour path only; item 4 is not written.

### 7.3 Records and deviations

D52 rules: list pinned by SHA-256, clean tree, declared attempts, chained ledgers, at most 6 starts, independent
re-scorer. A change to a pinned item after the freeze is a deviation and needs a new revision and a fresh run. Negative
results are kept.

## 8. Settings (checked against the committed result files by test)

CFG14 = this table without the three `align_floor_*` rows. CFG15B = the whole table. ⟦FREEZE: which one, by §2.1⟧.

| Field | Value |
|---|---|
| cos_min | 0.2 |
| grid | 5 |
| grid_extent | 0.55 |
| min_area_px | 12.0 |
| max_chroma_mad | 0.04 |
| max_logi_mad | 0.35 |
| ring_ratio | 0.55 |
| ring_abs | 0.28 |
| min_intensity | 0.04 |
| tau_facelet | 4.0 |
| max_unknown | 8 |
| refine_pose | false |
| refine_max_mm | 4.0 |
| refine_max_deg | 4.0 |
| refine_prior | 0.003 |
| tint_iters | 2 |
| white_min_rel | 0.6 |
| white_min_rel_cam | 0.3 |
| gain_band | 2.5 |
| align_px | 7 |
| align_plateau | 0.15 |
| align_min_score | 0.08 |
| align_min_stickers | 6 |
| drop_faulty_cameras | true |
| completion | "cubie" |
| occlusion_margin_px | 2.0 |
| occlusion_max_frac | 0.7 |
| occlusion_min_ring | 3 |
| occlusion_in_alignment | false |
| align_alias_check | true |
| align_alias_gap | 0.0 |
| align_alias_max_px | 40 |
| align_alias_mode | "edge" |
| align_alias_lambda | 0.5 |
| align_alias_margin | 0.0 |
| align_alias_ncand | 8 |
| align_alias_min_rel | 0.25 |
| align_alias_pitches | 2.0 |
| sat_level | 0.97 |
| sat_gain_tol | 1.0 |
| sat_profile | "full" |
| sat_pairs | [["L", "D"]] |
| sat_resolve | "pair_domain_hue" |
| sat_pair_max_unknown | 6 |
| cfa | "RGGB" |
| cfa_margin_px | 1.5 |
| cfa_rule | "own" |
| cfa_ring_both | true |
| cfa_clean_px | 1.0 |
| cfa_min_clean | 3 |
| align_alias_strict_gates | true |
| cfa_ring_clean_px | 1.0 |
| noise_nsig | 2.0 |
| noise_k_dn_per_e | 0.026833631484794274 |
| noise_read_e | 2.2 |
| noise_wb | [1.3006, 1.0, 1.2176] |
| cfa_by_pixel_format | true |
| align_floor_model | "white" |
| align_floor_psf_px | 0.5 |
| align_floor_kmin | 0.5 |

Exposure: clip level 250, clip share 0.01, target peak 0.80, minimum factor 0.25. Fusion and turn-check values: §2.1.

## 9. Decisions

### 9.1 v0 placeholders

| PH | v1 value | Rec |
|---|---|---|
| PH-1 | nominal colour sensor in development and S2 | G5-1 |
| PH-2 | metering frame at every observation | G5-9 |
| PH-3 | edge alias check; fault line by §2.1 | G5-2 |
| PH-4 | `fusion.fuse`, 9 / 2 | G5-9 |
| PH-5 | 54000-55999; tour seeds wait | G5-7 |
| PH-6 | ≥ 300 reported states per stage | G5-3 |
| PH-7 | fused lower bound ≥ 0.80 | G5-5 |
| PH-8 | 315 non-bright | G5-4 |
| PH-9 | reported in S3; a line waits | wait |
| PH-10 | ≥ 90 % of faulted turns detected | G5-12 |
| PH-11 | reported, no line | G5-13 |
| PH-12 | 105 bright, no H2 line | G5-4 |
| PH-13 | recorded c1 postures; the data wait | G5-8 |
| PH-14 | §3.2 held-out ranges | G5-14 |
| PH-15 | 1 : 1 : 1 : 1, bright its own cell | G5-4 |
| PH-16 | 12 h, 16 h, 48 h | G5-13 |
| PH-17 | robot signals and camera images | G5-11 |
| PH-18 | tier 1, stop only | G5-10 |
| PH-19 | M1-M6 | G5-10 |
| PH-20 | gating at the post-turn point, 3° | G5-12 |
| PH-21 | scrambled starts wait | wait |
| PH-22 | wrist cameras as an ablation only | G5-9 |
| PH-23 | G6 contract U1-U3; the false-alarm target waits | G5-15 |

### 9.2 Waiting (reasons in the recommendations file, §2)

Step-15b verdict; c1 recording and postures; phase names, hook and tour seeds; S8b size; scrambled starts; line for
fused KNOWN by tour end; slip threshold; abstention caps; layer test at other phase ends; false-alarm target.

## 10. To finish before a freeze

1. Step-15b final check, then the §2.1 rule.
2. D52 changes: step-14 / 15b settings (its adapter uses STEP9 + ALIAS10), the sensor model (it supports only
   `noiseless_pinhole`), the fused cell, stage-level H1, H1x, S8a cells, the §5.3 table, seed block and streams.
3. First run of the D52 real adapter on development states, and of `post_turn_test` under the nominal sensor.
4. S1 routine; S4 list; static and poison tests for the live path; the slip measurement; the executor hook.
5. Block registered in the D49 seed audit; review rounds; G4 sign-off; decision-log row; freeze commit.

## 11. Known weaknesses of this design

1. **"Interpolation" is not a different condition.** It is new draws from the development ranges. Only the 160
   extrapolation states are held out, and there the design promises safety and a minimum of answers, not usefulness.
2. **H1x may fail through abstention.** Nothing is known about the reporting rate outside the ranges at this sensor.
3. **Usefulness rests on 22 states** and a kinematic second view. The rate for real c1 regrips is unknown.
4. **The sensor model helps the estimator:** its noise constants and demosaic assumption match the simulated camera.
5. **At the pessimistic camera the reader identifies nothing.** The claim holds for a good camera only.
6. **Slip has no camera detector,** although the gate names slip.
7. **S8b will be small.** Zero missed in 16 fault tours would bound the miss rate only at 17 %.
8. **A pooled bound can hide one bad condition:** a condition with a quarter of 300 states and a 1 % error rate passes
   with probability 0.47.
9. The verdict and the re-scorer share one author, and the labels come from the simulator that made the images.
10. The step-14 and step-15b choices followed looks at the same 22 battery states.

## 12. Limitations to state with any result

Simulation only; one software renderer, cube model, robot pair and camera family; no lens distortion, motion blur,
reflections or sticker wear; c1 receives only; tier-1 stop only; development and test share the simulator.
