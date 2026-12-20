# G5 open decisions: one register across the three G5 branches (DRAFT; PROPOSAL; NOT IN FORCE)

Written 2026-12-20 on `g5-perception-kickoff` (head before this file: `547b30b`). It covers this branch (D47,
perception), `g5-s2-harness` (D52, scored-test tools, head `dcdc86e`) and `g5-s3-motion` (D54, in-motion reading,
head `89799a9`). **Nothing here is decided.** DECISION_LOG gate table: G5 **NOT STARTED** (`docs/DECISION_LOG.md:299`
on `main`). No render, MuJoCo run or estimate was made for this file. The only computation is arithmetic in
`zero_cw_sample_size.py`, with results in `results_zero_cw_n.json`.

Labels: `FACT` (a committed file, record or approved decision; location given), `DEV` (an unscored D47 measurement on
kinematically posed states, never a validated result), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

Short names for evidence locations: **brief** = `G5_DECISION_BRIEF_DRAFT.md`, **prereg** =
`PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md`, **README** = D47 `README.md`, **budget** = `S2_BUDGET.md` (all in this
folder); **D52** = `experiments/D52_g5_scored/README.md` on `g5-s2-harness`; **D54** =
`experiments/D54_g5_s3_motion/README.md` on `g5-s3-motion`; **DL** = `docs/DECISION_LOG.md` on `main`.

---

## Summary for the user (one page, plain language)

**Where G5 stands.** The camera reader has never given a wrong answer with confidence. That holds over 14
development steps, including 3 × 2,418 estimates under simulated camera noise (steps 12-14). When it is unsure, it
says UNKNOWN. How often it gives an answer depends mainly on the camera model:
- **Ideal 3-channel camera:** a single view identifies about 3 in 4 states, and two views across one reorientation
  identify 22 of 22.
- **Ordinary colour (Bayer) camera at nominal noise:** a single view identifies about 1 in 3, and two views 63 of 66.

All of this is development evidence on posed states. No scored G5 test has run.

**What you need to decide first, and my recommendation for each:**
1. **Which hold the G5 tour recording uses (new, urgent).** G4 round 3 will use c1 holds only (P-208). The only
   real-tour G5 data so far, and the tour recording already approved (P-202), use a *straddle* hold. That recording
   is hard-coded to straddle (`make_tour_gif.py:41` on `g4-tour-gif`) and has not been made yet. *Recommendation:*
   record the development tour with a c1 hold, so that G5's real-pose and in-motion tests match the hold G4 will
   claim. This is one MuJoCo job and belongs to the G4 side.
2. **Camera model (E4-1).** *Recommendation:* model an ordinary colour (Bayer) camera at nominal noise, unless you
   prefer to assume a 3-channel camera as a hardware choice.
3. **Estimator candidate (E4-2).** *Recommendation:* use the step-14 setting. It reads the camera's declared pixel
   format and serves either camera choice, and it gave 0 confident-wrong at every noise level.
4. **Bright-light states (the two draft placeholders contradict each other).** *Recommendation:* give the four light
   conditions equal numbers of states, but keep bright light in its own cell. Bright states then count toward the
   safety check and never toward the "how often it answers" line (§R1).
5. **How to prove "never confidently wrong" (per condition or pooled).** Showing a rate below 1 % with 95 %
   confidence needs **299 answered states with 0 wrong**. The drafted S2 gives only about 95 answered states, which
   bounds the rate at about 3 %. Requiring 300 per condition would take about 10.5-21 machine-hours (×4 conditions).
   *Recommendation:* count each state once, using its single-view or two-view reading. Require 0 wrong anywhere and at
   least 300 answered states pooled over S2, and report each condition's own bound. About 360 states, roughly
   5.2-5.9 machine-hours at one process (§R2).
6. **The "0 camera faults on healthy cameras" line and the single-view usefulness line.** With a Bayer camera, both
   currently fail: there are 5 false `poor_alignment` faults in 264 images, and single view identifies 0.32 against a
   0.50 line. *Recommendation:* fix the alignment floor in development step 15, and judge usefulness on the two-view
   reading.

**Hold type, in short.** The estimator and the S2 tools do not depend on the hold. The real-pose data, the
recording, the arm-B postures for S2 and the in-motion visibility model do (§H).

---

## 1. Register (sorted by when the decision is needed)

Deadline levels:
- **T0 (now):** blocks the next development step or an imminent G4-side action.
- **T1 (before the pre-registration text):** no G4 dependency.
- **T2 (after G4 sign-off or the round-3 result):** needs the frozen executor.
- **T3 (after S3):** needs a stage result.

"Log" means the decision needs a DECISION_LOG entry. The brief's own ids are kept in brackets.

### T0: now

| # | Decision | Options | Evidence | PROPOSAL | Log |
|---|---|---|---|---|---|
| R01 (new) | **Hold type of the G5 development tour recording** (D50; used by E3-7 real-pose runs, the first S3 run and PH-13 arm-B postures) | straddle (as hard-coded) / c1 / both | `FACT`: `make_tour_gif.py:41` (`g4-tour-gif`): `SEED, HOLD = 28146, "straddle"`; DL:281 P-202 (1) approves recording seed 28146; DL:287 P-208 (2): round 3 = c1 holds only, and the G4 claim narrows to a c1 receive; step-11 real handoff (straddle) view 2 UNKNOWN, 10 unread (README:699-705); `/tmp/rubiknetic_tour_gif` absent in WSL (checked 2026-12-20) | **c1** (one c1 development tour; straddle only as an optional second recording). Must be settled before the D50 job is launched. The job is on the G4 side, so G5 asks for it and does not run it | note (G4 owner / user) |
| R02 [E4-1] | Camera noise model (PH-1) | (a) ideal pinhole RGB, noise held out / (b) EMVA model in development and S2, design camera = colour Bayer at nominal / (c) a 3-channel camera (= the low level) as a hardware choice | brief:186; README:1032-1045 (step 14: nominal fused 63/66, AE single view 25/78; low = noiseless); prereg note 8 (lines 58-65) | **(b)**; (c) only as your explicit hardware assumption | note; (c) = log |
| R03 [E4-2] | Estimator candidate for S2 | step-12 / step-13 / **step-14** (reading chosen by declared pixel format) / further work first | brief:187; README:1054-1066 (T1 T2' T3' T5' T6 T7 met; original T4, T5 missed); `547b30b` | step-14 config as the development candidate; the pixel format is frozen with the intrinsics | note |
| R04 (new) | Next development step | 15a vectorise the FK occlusion test (no behaviour change) / 15b revise the `poor_alignment` floor under a pushed protocol / white-sticker gates / wait for the c1 recording | budget:20, 55-57 (occlusion is 93 % of a cold estimate, estimation is ≈ 70 % of S2); README:1061-1062, 1074 (`poor_alignment` 5/264 at nominal, pessimistic 0/78) | **15a, then 15b**; see `G5_STATUS_2026-12-20.md` §4 | none (development) |

### T1: before the pre-registration text

| # | Decision | Options | Evidence | PROPOSAL | Log |
|---|---|---|---|---|---|
| R05 [A3, PH-6] | **Zero-confident-wrong rule: unit, pooling, n** | per cell, 300 each (D52 today) / per condition, 300 each / pooled S2 / pooled S2 + S7 + S8 (draft wording) | prereg:129, 289; D52:29, 133-135; D52 `verdict.py:11-14, 195-201`; budget:50-54 | **§R2**: state-level unit, pooled over S2, 0 confident-wrong anywhere, ≥ 300 reported, per-condition bounds reported | log (gate reading) |
| R06 [PH-15, PH-8, PH-12] | **Bright-light mixing** (contradicting placeholders) | 1 : 1 : 1 : 1 in one cell / 100 non-bright + 30 bright as separate cells / equal counts, separate cells | prereg:248-249, 359, 363, 366; D52:63, 131-132 | **§R1**: equal counts, bright a separate cell, counted in H1, never in H2 | note |
| R07 [PH-UNK; brief C5] | UNKNOWN cap | none (report by reason) / cap per cell / implicit cap from the H1 n requirement | D52:65, 138-139; brief:57 | the implicit cap of §R2 (a fixed list length plus ≥ 300 reported); explicit caps per reason after S3 (C5) | log (with R05) |
| R08 [PH-BRIGHT] | Usefulness line for bright light | none / exact lower bound line | D52:66; DEV bright 2/5 noiseless (README step 9), step-8 set 0/12 at nominal (README:1035) | none in v1; report with an exact interval | note |
| R09 (new) [PH-7, E2-1] | **Usefulness line under the chosen camera** | keep the single-view 0.50 line / lower it / judge on the fused unit and report single view | prereg:130; brief:112; `INFERENCE` (arithmetic, binomial): at nominal 25/78 = 0.32, P(k ≥ 61 of 100) ≈ 0 | if R02 = (b): put the H2 line on the fused unit (value fixed before S2, e.g. exact lower bound ≥ 0.80); single view reported only; if R02 = (c): keep 0.50 | note |
| R10 (new) [PH-3] | "0 camera faults on unperturbed cameras" in S2 | keep 0 (needs step 15b) / split alias (0) from `poor_alignment` (reported) / allowance | prereg:197; D52:54 (max 0); README:1062, 1074 (5 `poor_alignment` in 264 at nominal; alias 0, 1, 1 per seed) | keep 0 as the target and run 15b first; if 15b fails, split the criterion, disclosed | note |
| R11 [A2, PH-17] | Runtime inputs: amend P-181 R1 "robot signals only" | keep / + camera images / + images + robot FK geometry | brief:28; DL:260 (P-181); prereg:301-307; D54:113-121, 286 | "robot signals and camera images" for G5 runs; robot FK only for the occlusion mask and pose belief; never cube bodies | **log** |
| R12 [B3, B4, PH-22] | Camera layout: four fixed vs wrist | rig3 / four fixed (option B) / + wrist cameras | brief:42-43; README:102-108 (rig3 0/10, rig3 + low 6/10; wrist views gave the only confident wrong facelets), 150-155 | four fixed cameras; wrist cameras as an ablation only | note |
| R13 [E3-3, PH-2] | Exposure at the second view | meter at every observation / lag | brief:138; README step 10 (lagged exposure lost nothing, n = 22) | meter in S2; lagged exposure as an S3 variant | note |
| R14 [E3-1, PH-3] | Alias check | step-6 gap check / step-10 edge check (ALIAS10) | brief:136; prereg:240-242 | edge check; report the az270 margin | note |
| R15 [E3-2, E3-4, PH-4] | Fusion rule and the paired fused cell in S2 | none / `fusion.fuse` (min_overlap 9, min_support 2) | brief:137, 139; README step 10 (22/22, negative controls 66/66 UNKNOWN) | adopt it; the fused cell carries H1 (§R2) and H2 (R09) | note |
| R16 [E4-3] | Safety under noise as part of H1 | report only / part of H1 | brief:188 | part of H1 at the adopted level | note |
| R17 [A4, PH-18] | Recovery tier | tier 1 / tier 2 | brief:30; D54:287 | tier 1 | log |
| R18 [A5] + D54 | Clean-tour rule; does an UNCONFIRMED final label fail a tour? | fail / report only | brief:31; D54:160-163, 292 | report it, and count it as a failed clean tour in S7/S8 (no confirmation is not success) | note |
| R19 [D2, PH-19] + D54 options | Gating policy and the monitor's options | as M1-M6 with defaults / stop at once on chosen tests | brief:64; D54:83-111, 291 | M1-M6 with the defaults; `stop_immediately_on` empty | log |
| R20 [E3-5] | Runtime cube pose | plan pose / robot belief (FK + in-grip) / vision refinement | brief:140 | robot belief | note |
| R21 [E3-6] + D54 §6.5 | G6 UNKNOWN contract, and which colour space the camera reads (L = X·P vs P) | U1-U3 / completion inside G6; L vs P | brief:141; D54:198-202 | U1-U3; settle the colour-space wording once, in `g6_adapter.py` and the S3 note together | **log** (with R19) |
| R22 [A6, PH-16] + D54 | Compute cap and the per-process render cap for S3 | 48 h S1-S5 / other; 60 renders per process vs ≈ 300 | brief:32; D52:64; D54:318-320 | 48 h; shard S3 by check point at 60 renders (no new cap) | log (cap) |
| R23 [A7, PH-5, E2-3] | Seed blocks; record 34700-34739 as used | — | brief:33, 116; prereg:220-230 | fresh blocks outside every registered range. `FACT`: the G4 round-3 seeds 28163-28172 (DL:287) lie inside the already excluded 28151-28199 (prereg:225) | **log** |
| R24 [B5-B8, C1-C4, E2-4] | Rig and estimator settings to write into the pre-registration | as the brief | brief:44-56, 114 | as the brief | note (B7 log if OpenCV) |
| R25 [PH-13] | Arm-B postures for posed states | 3 development postures / planner postures from recorded tours | prereg:209; D52:61, 136-137 | planner postures from **c1** development tours (R01) | note |
| R26 [PH-9, PH-10, PH-11] | Fused line by tour end, faulted-turn detection, cost line | — | prereg:131-135 | ≥ 95 %, ≥ 90 %, ≤ 5 % | note |
| R27 [PH-14, PH-5c/d] | Held-out ranges and the S8 block | — | prereg:212-214, 227-230 | outline §4 table; S8 block after G4 sign-off | log (seed) |
| R28 (D52 G5) | Bump rule: "0 wrong facelets from the bumped camera" cannot be attributed per camera | count over the whole reading / per-camera attribution | D52:140-141 | count over the whole reading, plus flagged / compensated; reword the draft | note |
| R29 (D52 §5) | Proposed hooks: `render_posed_state` refactor of `render_step9.py`, sensor model in the real adapter, `testpaths`, seed audit | apply / not | D52:106-127 | the refactor on this branch when S2 code is frozen (D47 owner agrees); the sensor hook only after R02 | note |
| R30 [D3, PH-20] | Role of the layer-offset test | evidence only / gating post-turn / gating everywhere | brief:65; D54:285 | gating at post-turn at 3°, evidence elsewhere | log when gating |
| R31 (D52:103-104) | Where the scored run's git check runs (WSL git cannot read Windows-created worktrees) | WSL clone / Windows git | D52:103-104 | a WSL-git clone at the freeze commit | note |

### T2: after G4 sign-off or the round-3 result

| # | Decision | Options | Evidence | PROPOSAL | Log |
|---|---|---|---|---|---|
| R32 [D1] | Observation points: phase names from the frozen executor | — | brief:63; prereg:399; D54:189-190 | re-read `seq_tour` at the frozen commit, including any round-3 patch (B01, DL:287) | note |
| R33 [A8, PH-21] | Scrambled starts | recolour / posed scramble with a settle check / robot scramble | brief:34 | posed scramble with a settle check | log |
| R34 [prereg §2.2] | Executor hook revision and the A2 amendment taking effect | — | prereg:179-188; D54:207-255 | as D54 §7; non-intrusion shown by identical `d.ctrl` hashes | log |
| R35 [E3-7] | Real-pose evaluation of every handoff of a recorded tour as an S3 element | — | brief:142; README:715-721 | with the c1 recording of R01 | note |
| R36 [PH-5c] | S8 held-out block | — | prereg:227 | fresh block, audited | log |

### T3: after S3

| # | Decision | Evidence | PROPOSAL | Log |
|---|---|---|---|---|
| R37 [C5] | Abstention caps per reason | brief:57 | after S3 | log |
| R38 [D3] | Layer-offset test at phase-end points | brief:65, 80-87 | after measured per-layer angles | log |
| R39 [D4, PH-23] | False-alarm target f ≤ 5e-4 | brief:66; D54:164-170 | claimed only with ≈ 6,000 clean checks (5,990 by the exact bound; table A below) | log |

---

## R1. Bright-light mixing: resolution (`PROPOSAL`)

**The contradiction (`FACT`).** The prereg proposes, for S2:
- PH-15 (prereg:248-249, 366): clean / light_shade / pose_jitter / bright = 1 : 1 : 1 : 1, "bright reported
  separately".
- PH-8 / PH-12 (prereg:359, 363): ≥ 100 non-bright and ≥ 30 bright, with H2 judged on non-bright only (prereg:130).

The first reads as one mixed cell, the second as two cells of unequal size. D52's builder applies PH-15 inside the
non-bright cell only and flags the conflict (D52:63, 131-132).

**Why bright must stay out of the usefulness line (`DEV` plus arithmetic):**
- Bright identification is 2/5 noiseless (step 9), against 14/17 for non-bright.
- The step-8 bright set is 0/12 at nominal Bayer noise (README:1035).
- Mixing bright at 1 : 1 : 1 : 1 into H2 drops the expected noiseless rate from 0.82 to 0.72. The H2 pass
  probability (k ≥ 61 of 100) moves from ≈ 1.00 to 0.99.
- With a Bayer camera, bright would bring the rate to ≈ 0.24. So the H2 result would partly measure the mixing
  choice, not the reader.

**Why bright must count for safety:** a confident-wrong reading under bright light is as harmful as any other.

**Draft text** (replaces prereg §4.1 sentence 2 and the PH-15 row; PH-12 follows from PH-8):
> Conditions: four light conditions in equal numbers of states, clean : light_shade : pose_jitter : bright =
> 1 : 1 : 1 : 1. They form two cells. The **non-bright cell** has PH-8 states, with clean, light_shade and
> pose_jitter interleaved 1 : 1 : 1 by the builder's largest-deficit rule. The **bright cell** has PH-12 = ⌈PH-8 / 3⌉
> states. H2 is judged on the non-bright cell only (on its fused unit if R09 is adopted). The bright cell is reported
> with its exact interval and has no pass line in v1 (PH-BRIGHT = none). H1 counts every cell: a confident-wrong
> state in the bright cell fails H1. Bumps and misaligned layers are separate cells.

Effect on sizes:
- At the drafted PH-8 = 100, PH-12 becomes 34 (draft: 30). The extra cost is ≈ 4 × 20-22 s ≈ 1.5 min (budget:16, 20).
- Under §R2 (≈ 360 states), PH-8 = 270 and PH-12 = 90.
- D52 code change: none for the split. The builder already treats the two as separate cells; only the PH-12 value
  changes.

---

## R2. Zero confident-wrong: per condition or pooled (`PROPOSAL`, with exact N and cost)

**The problem (`FACT`).** Draft H1 asks for 0 confident-wrong in ≥ 300 reported states (prereg:129). D52 judges H1
per cell and never pooled (D52:29; `verdict.py:11-14`), so S2 as drafted is UNDERPOWERED by construction. The drafted
S2 (100 non-bright + 30 bright, single view) is expected to report ≈ 94 states noiseless, or ≈ 32 non-bright states at
nominal Bayer (`results_zero_cw_n.json`, `s2_as_drafted_expected_reported`). Zero confident-wrong in 95 bounds the
rate only at ≈ 3.1 %.

### Table A. n needed for a one-sided exact 95 % upper bound (`INFERENCE`, exact arithmetic)

| Bound on the confident-wrong rate | n with 0 events (Clopper-Pearson) | Rule of three 3/p | n if 1 event were allowed |
|---|---|---|---|
| 5 % | 59 | 60 | 93 |
| 3 % | 99 | 100 | 157 |
| 2 % | 149 | 150 | 236 |
| **1 %** | **299** | 300 | 473 |
| 0.5 % | 598 | 600 | 947 |
| 0.1 % | 2,995 | 3,000 | 4,742 |
| 5e-4 (G6 false-alarm target) | 5,990 | 6,000 | 9,486 |

Bound reached with 0 events: n = 22 → 12.7 %, 66 → 4.4 %, 95 → 3.10 %, 100 → 2.95 %, 130 → 2.28 %, 300 → 0.99 %,
1,200 → 0.25 %.

A zero-tolerance rule also fails good readers sometimes. P(0 events in 300) is 0.97 at a true rate of 1e-4, 0.86 at
5e-4, 0.74 at 1e-3, 0.41 at 3e-3 and 0.05 at 1e-2.

How well the pooled test catches one bad condition: let it be ¼ of the pool with rate q, and every other condition 0.
P(pass with 300 pooled) is 0.47 at q = 1 %, 0.10 at 3 %, 0.023 at 5 % and 0.0005 at 10 %. The same holds with the
bright share 30/130 (0.50, 0.12, 0.031, 0.001).

### Table B. Machine cost at one process (`INFERENCE`; inputs `FACT` from budget §1)

Inputs and method:
- Render 0.94-1.21 s per image; 6.94 renders per non-bright state and 7.5 per bright state; view 2 adds 7.0 renders.
- 13 s per cold estimate. The fused unit takes 3 estimates per state: view 1, view 2 and the N3 control.
- Bayer rows add 0.25 s of sensor model per frame.
- States are sized for a 90 % chance of reaching 300 reported states at the development identification rate.
- Memory-gate waiting is not included.

| Option | Camera | Id. rate used | States | Renders | Hours (wall = core) |
|---|---|---|---|---|---|
| O1 per condition × 4, 300 reported each, single view | noiseless | 0.82 non-bright, 0.40 bright | 1,921 (376 × 3 + 793) | ≈ 13,800 | **10.5-11.6** |
| O1 same | Bayer nominal | 0.32 (bright 0/12: cannot be sized) | ≥ 2,982 (3 non-bright only) | ≥ 20,700 | **≥ 17.6-19.2** |
| O1f per condition × 4, fused unit | noiseless | 1.00 (bright `ASSUMPTION`) | 1,200 | 16,700 | 17.4-18.6 |
| O1f same | Bayer nominal | 0.955 | 1,276 | 17,800 | 19.7-21.0 |
| O2 pooled S2, single view only | noiseless | 0.73 (lower bound 0.50) | 429 (635) | 2,977 (4,407) | 2.3-2.6 (3.4-3.8) |
| O2 same | Bayer nominal | 0.32 (lower bound 0.22) | 994 (1,458) | 6,898 (10,119) | 5.9-6.4 (8.6-9.4) |
| **O3 pooled S2, state unit incl. fused reading** | noiseless | 1.00 (lower bound 0.85) | 300 (365) | 4,182 (5,088) | **4.3-4.7 (5.3-5.7)**; 3.3-3.6 without N3 |
| **O3 same** | Bayer nominal | 0.955 (lower bound 0.87) | 319 (353) | 4,447 (4,921) | **4.9-5.3 (5.5-5.8)**; 3.8-4.1 without N3 |
| O4 pooled S2 + S7 + S8 (draft wording) | — | — | S2 as drafted ≈ 2.2-2.4 h | — | not a stage verdict: S2 alone stays at ≈ 3 % |

Numbers in brackets are sized at the exact 95 % lower bound of the development rate. The rates come from 22
states, so this sizing is the safer one. O1 is 2-4 times the cost of O3, and its bright part cannot be sized at nominal
noise. Pooling across stages (O4) lets later stages make up for an S2 that cannot carry the claim, and the stages differ
in material (posed, held-out, closed loop). `INFERENCE`: the cold FK occlusion test is about 60 % of a single-view state's time and 65-70 % of a fused
state's (12.1 of 13 s per estimate; budget:20, 55-57). Step 15a would cut it.

### Recommendation and draft text

**O3.** Its cost in both camera models is ≈ 360 states, ≈ 5.2-5.9 h at one process, sized at the lower bound and
including the N3 control estimates. It uses the fused cell that E3-4 already proposes, and it serves either answer to
R02.

Draft text (replaces the H1 row of prereg §1.1 and is added to §5.2):
> **H1 (stage verdict).** The unit is a distinct posed state: one cube state in one rendered scene, meaning one
> orientation, arm-B posture, light draw and camera condition. Noise realisations and repeated renders of the same
> state are not separate units. A state is *reported* if at least one of its registered readings (single view or
> fused) is KNOWN. It is *confident-wrong* if any KNOWN reading of it differs from the label state.
> H1 PASSES for a stage only if all three hold:
> (i) 0 confident-wrong states in the whole stage (every cell and condition, bright and bumps included);
> (ii) at least 300 reported states pooled over the stage's cells, so that the one-sided exact 95 % upper bound is
> ≤ 1.0 % for the registered condition mixture;
> (iii) the registered list was run to the end under its stopping rule.
> Each condition's reported count and exact bound are reported (≈ 3 % at ≈ 100 per condition). No per-condition
> minimum n applies, and the claim is worded as a rate under the registered mixture, not per condition. If fewer than
> 300 states are reported, H1 is UNDERPOWERED (not passed). The list is never extended after the start.
> **List length:** fixed before the freeze, so that P(reported ≥ 300) ≥ 0.9 at the exact 95 % lower bound of the
> development fused rate. This gives ≈ 360 states (PH-8 = 270, PH-12 = 90, §R1) plus the bump cell.
> **Implicit UNKNOWN cap:** at most N − 300 states may end UNKNOWN in every reading for H1 to be judged (≈ 60 of
> 360, 17 %). Caps per reason follow after S3 (C5).
> Each later stage (S7, S8) is judged on its own registered material by the same rule. Cross-stage totals are
> reported only.

What changes in D52 if this is adopted (not done here; another branch):
- `verdict.py` and `rescore.py` gain a stage-level H1 over state units, joining the single-view and fused records of
  the same draw.
- The per-cell H1 becomes a reported line.
- PH-6 changes meaning from "per cell" to "per stage, pooled".

---

## H. Does anything in G5 depend on the G4 hold type? (P-208: round 3 = c1 only)

Where G5 does not depend on the hold (`FACT`):
- The estimator, the contract, fusion and the S2 tools never read a hold. A search for `straddle` and `c1` in
  `src/rubiknetic/g5_scoring/` finds nothing.
- The D47 posed states use arm A at the G2 grasp and three development arm-B postures (README:51-54; prereg:107).
- Turns are always gripped at c1 depth, whatever the handoff hold (`seq_tour.py:880-882` on `main`).

Where it does depend on the hold:
1. **The real-pose evidence is straddle** (`FACT`). Step 11 used seed 28146, which the D50 recorder fixes to straddle
   (`make_tour_gif.py:41`). B inserts 25 mm for straddle and 14 mm for c1 (`D26_handoff_pilot/handoff.py:280`). The
   view-2 result (10 unread, 8 of them from the occlusion mask; README:699-705) describes a straddle receive.
   `INFERENCE`: a c1 receive covers less of the cube, so fewer unread facelets at `H6_k` / `R1_k` is likely. This is
   not measured.
2. **The D54 visibility model assumes a c1 receive** (`FACT`). Pad footprints come from the grasp id's tip,
   `PADS = {"p97": ..., "c1": (0.0125, 0.014)}` (`visibility.py:47`), and never from the executor's `hold`
   (`phases.py:219-229`). `INFERENCE`: on the straddle tour the model under-counts occlusion at `H6_1` by about 6
   facelets (D54:63-67), and the 25 vs 14 mm mismatch may explain part of that. A c1-only G4 makes the model consistent
   with the executor.
3. **The approved D50 recording is straddle** (DL:281 P-202 (1); not yet made). E3-7, the first S3 run (D54:306-322)
   and the PH-13 postures all need it, so R01 proposes a c1 recording.
4. **The G5 closed-loop claim inherits G4's.** S7/S8 tours run the G4 executor, so G5 tours would also be c1 receives
   only, and that must be disclosed. Straddle stays out of scope until G4's option-A extension (P-208 (3)).
5. **Seeds.** Round-3 seeds 28163-28172 lie inside G5's excluded range 28151-28199 (prereg:225), so no change is
   needed.
6. **Phase names.** If the round-3 patch B01 changes any phase name or settle time, D54 `phases.py` must be re-read
   against it (R32).
