# Root cause of the G3 core-rotation failures, from existing records only (UNSCORED; 2026-11-30)

**Scope.** Records-only root-cause analysis of G2's `ok_core_rot` failures in the G3 3-move format (P-148). No
simulation was run and MuJoCo was not imported. No file outside this folder was changed. This is not a G3 result:
33 scored pilot starts (seeds 50000–50039, 7 void), one deterministic pilot-2 model, unscored.

**Labels.** `FACT` = counted from the records or read in the code; `INFERENCE` = a reading of those counts;
`PROPOSAL` = a suggested next step that needs the user's approval. n is small throughout (9 B0 failures). The
p-values are descriptive, not corrected for the many comparisons made here.

**Reproduce** (WSL, repo root; prints every number below and rewrites the CSV/SVG files in this folder):
`bash experiments/G3_env/diagnostics/rca_core_rotation/run_rca.sh`
(runs `~/.venvs/rubiknetic/bin/python .../rca_records.py`; full printout ≈ 420 lines).

**Inputs (read-only):**

| Source | What it gives |
|---|---|
| `diagnostics/b0_merged_recheck/ep_*.json` | B0 (zero residual) with G2's full `g2_per_move` block and trial totals |
| `b0_rate/results/ep_*.json` | the P-150 B0 run: pass/fail, final qpos hash, the t0 offset (`critic_first[19]`) |
| `train/pilot2/eval_final/ep_*.json` | pilot 2's final SAC model: actions, `g2_per_move`, trial totals |
| `train/pilot2/episodes.csv` | the training log; its pre-fill is B0 + a σ = 0.05 residual |
| `diagnostics/x2_x3/x2_g*` | B0 + Gaussian residual noise; pass/fail and reasons only |
| `E8_scored_g2/results/G2-1` to `G2-4` | G2's scored holds and the 100 turn trials (360 moves) |
| `D24_b0_stress_map/{results,followup/results}` | B0 on "U U′ U2" with misalignment from ±1° to ±6° (44 trials) |

**Data check (`FACT`).** The B0 recheck reproduces P-150: 33/33 identical final-qpos hashes and pass/fail.
22/33 reward series differ, which is expected: P-156's U2 circular-mean fix changes U2 rewards only. Every B0 action
is exactly 0. In both arms every per-move failure is `ok_core_rot` (B0 16 moves, P2 20 moves), with no guard stop,
no slip over 1 mm and no other `ok_*` failure. The trial-level reasons are core-rotation totals only.

## 0. How core rotation is measured (`FACT`, `two_arm.py`, frozen; read only)

- `rel()` gives the core pose in arm A's base frame. Arm A is fixed, so this is the core's world rotation. It
  includes **any rotation of the whole cube in arm A's grip** as well as rotation of the core inside the cubies.
- **Per move** (`TwoArm.move`, l. 849): `core_rot_deg` = |rotvec(R1 R0ᵀ)|. R0 is taken at the move start (= the
  previous move's end) and R1 **after the P8 roll-back**. One number therefore covers P2 settle, P3 close, P4 hold,
  P5 roll, P6 hold, P7 open and P8 roll-back. `ok_core_rot`: ≤ 2° (`CORE_ROT_MOVE_DEG`, l. 105).
- **Per trial** (`run`, l. 903): `core_rot_total_deg` from t0 (the end of the start sequence, **before** the
  approach) to the end. `trials._trial_reasons`: ≤ 2° (`TOTAL_ROT_DEG`).
- Only the **magnitude** (norm) is stored, per move and per trial. Neither the axis nor the sign is recorded. The
  privileged `core_rot_vec_deg` feeds the pilot-2 critic but is not saved in any record.

So the per-phase location and the direction can only be **inferred**: from the per-step rewards (§1.4), from the
norms of composed rotations (§1.3), and from the slip, drift and lattice residuals recorded with each move (§1.2).

## 1. Where the core rotation accumulates

### 1.1 By move position and type (`FACT`; `per_move_all.csv`, `core_rot_per_move.svg`)

B0 per-move core rotation (deg), all 33 scored episodes:

| | U | U′ | U2 | all |
|---|---|---|---|---|
| move 1: median (max), n > 2° | 0.53 (2.80), 3/12 | 0.88 (2.67), 1/6 | 0.93 (3.79), 4/15 | 0.86, **8/33** |
| move 2 | 0.57 (2.52), 2/9 | 0.40 (2.71), 1/8 | 0.64 (3.10), 3/16 | 0.60, 6/33 |
| move 3 | 0.43 (1.99), 0/10 | 0.63 (1.39), 0/11 | 0.45 (2.57), 2/12 | 0.45, 2/33 |
| any position: n > 2° | 5/31 (16 %) | 2/25 (8 %) | 9/43 (21 %) | 16/99 |

Passing vs failing episodes:

| | move 1 | move 2 | move 3 |
|---|---|---|---|
| 24 passing: median (max) | 0.52 (1.68) | 0.49 (1.95) | 0.31 (1.39) |
| 9 failing: median (min–max) | **2.67** (1.30–3.79) | **2.28** (1.04–3.10) | 0.97 (0.59–2.57) |

G2 scored (±1°), 360 moves: U median 0.27 (max 1.04), U′ 0.23 (1.24), U2 0.41 (1.20). None over 1.24°.

**Findings:**
- `FACT`: the first failing move is move 1 in 8 of 9 B0 failures. Seed 50010 fails only the trial total (2.09°,
  every move ≤ 1.55°).
- `FACT`: rotation is large in **every** move of a failing episode. Within-episode Spearman correlations are 0.86–0.90
  (move 1 vs 2, 1 vs 3, 2 vs 3).
- `INFERENCE`: the size of the core rotation is a property of the **episode (its start)**, not of a particular move.
  The rotation also **decreases** with move position (medians 0.86, 0.60, 0.45).
- `INFERENCE`: U2 has the highest per-move rate (21 % vs 8–16 %), but its 95 % Wilson intervals overlap U's.

### 1.2 What rotates: the whole cube in arm A's grip, not the core inside the cube (`INFERENCE`, strong)

1. **Drift stays small.** Drift is the other layers' rotation relative to the core about U, at r1. In the 16 B0 moves
   over 2°, drift has median 0.33° and max 0.88° (`FACT`). The core is therefore not spinning 2–4° about U inside the
   held D+E layers.
2. **The lattice residual does not change.** The lattice residual is each cubie's angle to the nearest cube rotation
   **in the core frame**. Its episode mean changes from t0 to the end by a median of +0.04° in failing episodes and
   +0.03° in passing ones (`FACT`). A 2–4° rotation of the core relative to its cubies would raise every residual by
   about that much.
3. **Slip tracks rotation with a ~9 mm lever arm.** Core slip relative to arm A rises with core rotation (Spearman
   +0.76 in B0, +0.76 in P2). Over moves > 1°, slip ÷ rotation (rad) gives an implied lever arm of median **9.1 mm**
   (IQR 7.2–10.5) in B0 and 8.8 mm in P2. The slope through zero over all moves is 8.9 mm/rad (Pearson 0.86)
   (`FACT`; `lever_arm.csv`). A rotation about an axis through the core gives ≈ 0 mm. A rotation about an axis
   perpendicular to U through arm A's pad region gives 9.5–13.5 mm: the D+E block's centre is 9.5 mm below the core,
   and the 30 mm pad patch's centre is about 13.5 mm below it (layout docstring, pitch 19 mm).

Reading of 1–3 together (`INFERENCE`):
- The recorded "core rotation" is mostly the **whole cube (core and cubies together) turning in arm A's two-pad
  grasp**, about an axis roughly perpendicular to U near the pads.
- The records cannot tell which perpendicular axis it is, or its sign.
- Some U-axis component exists: drift and slip both grow with rotation, and translation inflates the ratio.

### 1.3 Direction across moves: it does not ratchet with the turn direction (`INFERENCE`; `direction_totals.csv`)

Only norms are recorded. The per-move norms c₁, c₂, c₃ were compared with the trial total, which also contains the
pre-move approach. That approach is small: G2 single-move trials show |total − move| ≤ 0.044°.

| B0 (33 episodes) | median total / Σcᵢ | total / √Σcᵢ² | total / max cᵢ |
|---|---|---|---|
| all | 0.44 | 0.75 | **1.00** |
| all three turns in the same direction (n = 13) | 0.52 | 0.84 | – |
| mixed directions (n = 20; total / \|Σ signᵢ cᵢ\| = 1.11) | 0.44 | 0.73 | – |

- `FACT`: the total is never more than the sum of the per-move norms (0/33 cases). Examples: 50030 (U2 U U, all the
  same turn sign): 3.79, 2.13, 0.97 → total 2.92. 50032 (U2 U2 U): 2.20, 2.28, 0.59 → total 1.79.
  50034 (U U U): 2.20, 1.62, 1.34 → total 3.50.
- `INFERENCE`: a core that rotates with each turn and stays rotated is **not supported**. Same-direction sequences add
  up to only about half the sum. The total is even below the random-direction expectation (√Σc²) and close to the
  single largest move.
- `INFERENCE`: later moves partly **undo** earlier ones. The cube behaves as if it moves back and forth, with a
  seed-dependent amplitude, inside a bounded compliant or frictional range of the grasp. It does not drift
  monotonically.
- Pilot 2 shows the same pattern (total / max 0.78, total / Σ 0.38).

### 1.4 Which phase: the roll (P5) (`INFERENCE` from B0 per-step rewards; `b0_reward_segments.csv`, `b0_deficit_profile.csv`)

How the rewards can show this:
- B0's per-decision reward is the change in Φ = P − 0.5·slip_mm − 0.25·core_rot° − 0.5·drift°, minus a small F/T
  penalty. Actions are 0, so there is no action penalty.
- Decisions run at 20 Hz in P3–P6: P3 = decisions 0–32, P4 = 33–38, P5 = 39 to n−7, P6 = the last 6. The step after
  the last decision covers the end of P6, then P7 and P8. For moves 1–2 it also includes the next move's P2.
- Φ mixes rotation, slip, drift and progress. But slip and drift co-vary with rotation (§1.2), so a Φ deficit marks
  where the core-rotation episode happens.

**Regression** of each segment's reward sum on the move's core rotation (slope per degree):

| type (n) | P3+P4 | P5 roll | P6 hold | release (P7+P8) |
|---|---|---|---|---|
| U (31) | −0.027 | **−0.394** (r −0.97) | −0.006 | +0.029 |
| U′ (25) | −0.039 | **−0.324** (r −0.96) | −0.003 | +0.008 |
| U2 (43) | −0.021 | **−0.341** (r −0.99) | +0.001 | +0.003 |

**Cumulative deficit** for moves over 2°, measured against the median per-step reward of clean moves (< 0.5°) of
the same type:

| type (n) | P4 end | 25 % of roll | 50 % | 75 % | roll end | after release |
|---|---|---|---|---|---|---|
| U (5) | 0.08 | 0.52 | 0.75 | 1.00 | 1.07 | 1.00 |
| U′ (2) | 0.09 | 0.30 | 0.52 | 0.85 | 1.01 | 1.00 |
| U2 (9) | 0.08 | 0.20 | 0.64 | 0.94 | 1.01 | 1.00 |

- `INFERENCE`: about 90 % or more of the deficit accrues **during the roll (P5)**, while torque is passed through
  the cube.
- `INFERENCE`: less than 10 % accrues during closing and the pre-roll hold, about 0 % in the P6 hold, and release
  (P7+P8) gives a small **recovery** (U: −7 %, positive release slope).
- For U, the single largest deficit step is j = 41: the first 0.1 s of the roll, where the cosine profile's
  acceleration is highest. For U′ and U2 it falls mid-roll (j = 50–51).
- Caveat: a 20 Hz composite potential, not a direct measurement. The X1 report's in-window drops (P5, j = 39–41)
  agree.

## 2. What predicts B0 failure (`FACT` statistics, `INFERENCE` readings; 24 pass / 9 fail)

### 2.1 Episode level (AUC = P(a failing episode's value > a passing one's); Mann–Whitney p)

| feature | fail median | pass median | AUC | p |
|---|---|---|---|---|
| misalignment bound m | 4.79 | 4.48 | 0.66 | 0.16 |
| \|U\| draw | 2.71 | 1.87 | 0.55 | 0.67 |
| \|F\|+\|B\| draw | 7.07 | 4.04 | 0.73 | 0.05 |
| \|R\|+\|L\| draw (the faces arm A's pads touch) | 4.67 | 4.44 | 0.58 | 0.48 |
| Σ\|all six\| | 15.3 | 12.7 | 0.74 | 0.04 |
| t0 offset (mm) | 1.06 | 0.83 | 0.58 | 0.51 |
| number of U2 moves | 1 | 1 | 0.48 | 0.88 |
| same-direction consecutive pairs | 2 | 1 | 0.63 | 0.23 |
| move-1 type (U / U′ / U2: fail–pass) | 4–8 / 1–5 / 4–11 | | | |
| lattice residual at t0, max over cubies | 0.97° | 0.74° | 0.90 | 0.001 |
| **lattice residual at t0, mean over 26 cubies (`res_t0_mean`)** | **0.39°** | **0.27°** | **0.98** | < 0.001 |

**`res_t0_mean` nearly separates the outcome (`FACT`):**
- failing: 0.35, 0.37, 0.37, 0.38, 0.39, 0.40, 0.41, 0.43, 0.46;
- passing: 0.21–0.29, plus one at 0.38 (seed 50018, B0's second-closest pass: per-move 1.68, 1.24, 1.39).
- In-sample, a 0.29–0.30° threshold classifies 32/33. A leave-one-out logistic fit on this one feature gives AUC
  0.97.
- It is measured at t0, after arm A's grasp and the stand drop and before arm B acts, so it is not a consequence of
  the outcome.
- By group:

  | cubie group | AUC |
  |---|---|
  | D layer (8) | 0.96 |
  | F/B/L/R centres (4) | 0.97 |
  | E-layer edges | 0.88 |
  | U/D centres | 0.77 |
  | U layer (8) | 0.60 |

  The groups held by arm A carry the signal.
- It correlates only weakly with the misalignment draw (Spearman +0.39 with Σ|draw|).

**Pooled B0 across sources** (G2 scored + D24 + G3 B0, n = 177; `pooled_res_t0_bins.csv`):

| res_t0_mean (deg) | n | episodes with a move over 2° | median max per-move rotation |
|---|---|---|---|
| < 0.30 | 149 | **0** | 0.40–0.73 |
| 0.30–0.35 | 13 | 2 | 0.33 |
| 0.35–0.40 | 11 | 7 | 2.28 |
| ≥ 0.40 | 4 | 4 | 2.91 |

- `INFERENCE`: a **threshold** effect, not a linear one (the pooled Spearman is only +0.15).
- `INFERENCE`: once the cube settles into arm A's grasp with a mean internal misalignment of about 0.35° or more,
  the turns make it rock in the grasp by more than 2°. Below about 0.30° they practically never do.
- What `res_t0_mean` physically represents is not settled by the records. It could be a strained seat of the D+E
  block against the side centres, or the pads squaring up misaligned side layers. Only a simulation probe can say.
- Pre-fill check (`FACT`, training seeds, B0 + σ 0.05 noise, n = 47; `res_t0` not logged there): 10 failed. Seven
  ended at move 1. The failure rate does not rise with m (3–4°: 5/21; 4–5°: 3/15; 5–6°: 2/11). That also says m
  itself is a weak predictor.

### 2.2 Move level (B0, 99 moves, 16 over 2°)

| per-move quantity | over 2°: median | ≤ 2°: median | AUC | Spearman with rotation |
|---|---|---|---|---|
| core slip (mm) | 0.37 | 0.10 | 0.95 | +0.76 |
| drift (deg) | 0.33 | 0.15 | 0.92 | +0.73 |
| pad penetration (mm) | 1.18 | 1.03 | 0.79 | +0.36 |
| tool torque on the layer (N·m) | 0.29 | 0.20 | 0.74 | +0.24 |
| F/T τ_z max (N·m) | 0.28 | 0.18 | 0.73 | +0.28 |
| drive impulse (N·m·s) | 0.13 | 0.07 | 0.70 | +0.33 |
| J7 lag max (deg) | 0.065 | 0.067 | 0.28 (lower) | −0.46 |
| turn error, grasp error, roll-back, arm-B tracking, causality gap, saturation | – | – | 0.43–0.62 | ≈ 0 |

- `INFERENCE`: slip and drift are **co-symptoms** of the same grasp motion, not causes. Larger turn loads (F/T,
  tool torque, drive impulse) go with larger rotation, consistent with the roll torque driving it (§1.4). The
  association is moderate and, by type, strong only for U (Spearman with τ_z: U +0.61, U′ −0.12, U2 +0.17).
- `FACT`: the previous move's direction does not matter much. Rate over 2°: first moves 8/33, after a same-direction
  move 6/39, after an opposite move 2/27. This is confounded with position.

## 3. Why G2 scored passes 128/128 while G3 B0 fails 27 %

| difference | G2 scored | G3 P-148 | does it explain the failures? |
|---|---|---|---|
| moves per trial | 1, 5 or 10 (U U′ U2 U′ U; random 10) | 3 | **No** (`FACT`). G2 passed 20 × 5-move and 20 × 10-move sequences. In G2's 10-move sequences per-move rotation is flat by position (median 0.21–0.42°). |
| per-move vs cumulative check | both, 2° each | both, 2° each (same code) | **1 of 9** (`FACT`). Only 50010 fails the total alone. 8 of 9 fail a per-move limit. |
| start misalignment | U(−1, 1)° per face (max 1.00°) | U(−m, m), m ~ U(3, 6)° (G3 max \|draw\| median 3.93°) | **Yes, through the t0 state** (`INFERENCE`). G2's draw never gave `res_t0_mean` above 0.305° (median 0.266), below the ~0.30–0.35° onset; G3 B0 failures are at 0.35–0.46°. |
| t0 offset | median 0.97 mm (max 1.89) | median 0.94 mm (max 2.39) | No (AUC 0.58). |
| seeds | 30000–30999 | 50000–50039 (offset draw from the same function) | No evidence of a seed effect beyond the start state. |

**Counterfactual verdicts on the same 33 B0 records (`FACT`):**

| rule | B0 passes |
|---|---|
| actual G2 rule | 24/33 |
| per-move only (drop the trial total) | 25/33 |
| total only (drop the per-move limit) | 26/33 |
| both limits at 2.5° | 26/33 |
| both limits at 3.0° | 27/33 |
| both limits at 3.5° | 31/33 |

- **"Would B0's G3 failures pass if judged per move?" No.** They already are judged per move, with the same 2° limit
  G2 uses. 8 of 9 fail it, often by 0.2–1.8°. If each move were scored as its own G2 single-move trial, the move's
  rotation would meet the same per-move and total limits, so it would still fail.
- G2's per-move maximum was 1.24°. The G3 B0 per-move median (0.60°) is twice G2's (0.29°).
- D24 (B0, G2 runner, "U U′ U2") gives the dose response. Per-move rotation stays ≤ 0.82° up to ±4° (20 trials). It
  rises at ±4.5–6°, where core-rotation failures appear: ±5° 2/9, ±6° 4/5.
- `INFERENCE`: the G2/G3 gap is a **start-distribution** effect (larger misalignment → more strained t0 grasps). It
  is not the format, the number of moves or a threshold technicality. G2's ±1° battery never sampled the failing
  region, so its 3.0 % bound says nothing about it. G2's report already states this (§6 item 5).

## 4. What pilot 2's residual did

### 4.1 Actions (`FACT`; `p2_actions_by_phase.csv`; 7,295 decisions, 33 episodes)

Units: dp in mm = 3a, tilt in deg = 2a, roll in deg = 1.5a.

| phase | mean a (dp_x, dp_y, dp_z, tilt₁, tilt₂, roll) | mean \|a\| per dimension | share \|a\| > 0.95 |
|---|---|---|---|
| P3 close | +0.06 −0.23 +0.11 −0.13 −0.23 +0.11 | 0.20–0.31 | ≤ 0.02 |
| P4 hold | +0.14 −0.34 +0.01 −0.27 −0.14 +0.01 | 0.14–0.34 | 0 |
| P5 roll | +0.25 −0.22 +0.11 −0.10 −0.01 +0.05 | 0.21–0.33 | 0 |
| P5, U2 only | +0.35 −0.21 +0.13 −0.15 −0.04 +0.05 | 0.18–0.37 | 0 |
| P6 hold | +0.21 −0.14 −0.03 −0.33 −0.07 −0.15 | 0.31–0.41 | ≤ 0.05 |

- **Not near zero and not saturated.** The median ‖a‖₂ is 0.73 (of a possible 2.45). 12 % of components are below
  0.05; under 1 % exceed 0.95 (dp_z in P6: 5 %). Physically that is about 0.6–1.2 mm, 0.4–0.8° tilt and 0.3–0.6° roll.
- **Smooth, with near-constant biases.** The step-to-step change has median 0.03–0.05. dp_y ≈ −0.2 to −0.34 (about
  −0.7 to −1 mm) in every phase; dp_x is positive in the roll.
- **Nearly the same on every seed.** Episode-mean actions vary across seeds by a standard deviation of only
  0.05–0.09. The within-episode standard deviation is 0.28–0.34, mostly from phase.
- `INFERENCE`: a smooth, phase-scheduled offset that barely adapts to the seed. Since the failure is set by the start
  state (§2.1), which the actor cannot observe, the actor has little to condition on.

### 4.2 Paired per-move core rotation, B0 vs pilot 2 (`FACT`; `paired_moves_b0_p2.csv`, `paired_b0_vs_p2.svg`)

| seed group (moves) | P2 − B0: median (mean) | moves where P2 is higher | Wilcoxon p | moves over 2°: B0 / P2 |
|---|---|---|---|---|
| both pass (66) | **+0.11° (+0.18)** | 46/66 | < 0.001 | 0 / 0 |
| both fail (27) | −0.01° (+0.16) | 12/27 | 0.35 | 16 / 18 |
| broken (6) | +0.29° (+0.30) | 5/6 | 0.22 | 0 / 2 |
| fixed | none | | | |

- Over all 99 paired moves, B0 and P2 per-move rotation have Spearman 0.76. The **start dominates** and the residual
  modulates it by tenths of a degree.
- **Both-fail seeds:** the residual did change individual moves, by up to about 1.4°: 50010 U2 1.55 → 2.93,
  50001 U′ 2.71 → 3.63, 50033 U 2.80 → 3.70, 50003 move 3 0.86 → 0.13, 50030 move 3 0.97 → 0.18. But the change has
  no consistent sign. Trial totals fell on 7 of 9 seeds (e.g. 50002 2.99 → 2.83), and every seed still failed.
- **On the passing seeds the residual slightly increases core rotation.** By type: U +0.21°, U′ +0.07°, U2 +0.07°
  (medians).

### 4.3 The two broken seeds (`FACT` per move; reading `INFERENCE`)

| seed | moves | B0 per-move | P2 per-move | failing move |
|---|---|---|---|---|
| 50007 | U′ U2 U′ | 1.39, **1.95**, 0.64 | 0.96, **2.47**, 0.99 | move 2 U2 |
| 50018 | U U U′ | 1.68, **1.24**, 1.39 | 1.92, **2.16**, 1.61 | move 2 U |

- These are **B0's two closest passes**. Their per-move maxima, 1.95° and 1.68°, are the highest among B0's 24
  passes. 50018 is the only B0 pass with `res_t0_mean` above 0.30 (0.38).
- P2's typical +0.1–0.3° shift pushed them over 2°.
- On these seeds the policy's dp_y bias was more negative than on the other 31 (P3 −0.40 vs −0.22; P5 −0.37 vs
  −0.21) and dp_z more positive in P3 (+0.26 vs +0.10). Both stay inside the others' range, and with n = 2 nothing
  can be attributed to them.
- Arm B's tracking error was higher under P2 (50007: 1.9 → 3.3 mm in move 1).
- `INFERENCE`: "broken" here means the residual's small average increase in rotation tipped two marginal starts. No
  distinct new failure mode appears.

### 4.4 Untargeted residuals around B0 (X2; pass/fail only, `FACT`)

| σ | pass |
|---|---|
| 0.05 | 24/33 |
| 0.135 | 23/33 |
| 0.368 | 10/33 (core-rotation reasons in nearly all failures; 2 causality) |

`INFERENCE`:
- The residual channel does have leverage on core rotation, and random use of it is harmful.
- Pilot 2 learned a smooth bias that was mildly harmful on easy seeds and ineffective on hard ones. On the
  information the actor has, no seed-specific correction is visible.

## 5. Physical plausibility vs simulation artefact (only what the records support)

**For a physical, load-driven mechanism (`FACT` → `INFERENCE`):**
- **No creep with time held.** G2-1 holds with arm A alone, 60 s at ±1°: core rotation median 0.26°, max 0.34°.
- **Rotation does not grow with episode time.** G3 B0 medians by position are 0.86 → 0.60 → 0.45. G2's 10-move
  sequences are flat (0.21–0.42).
- **It accrues while torque passes through the cube** (P5, §1.4), and partly recovers at release.
- **It scales with load, but less than proportionally with roll length.** It co-varies with F/T τ_z, tool torque and
  drive impulse. The U2 roll is 2 s and 180°, yet its mean rotation is only 1.28× (B0) or 1.65× (G2) that of U/U′.
- **The motion is a whole-cube rotation in arm A's grasp** with a lever arm of about 9 mm (§1.2), not the free 1.7 g
  core spinning inside the cubies. A two-pad parallel grasp yielding by a few degrees under a turning load is a
  physically ordinary mode.
- **It is bounded and partly reversing** (§1.3), as expected from a compliant or frictional grasp, not from
  integrating numerical drift.

**What could still be an artefact (`INFERENCE`; not decidable from the records):**
- The grasp's compliance comes from MuJoCo soft contacts. Pad penetration is about 1.0–1.2 mm and is higher in
  failing moves (AUC 0.79). So the size of the rocking (degrees per N·m) depends on contact solref/solimp and pad
  friction settings, which are ASSUMPTIONs of the rig. Real-pad compliance could be larger or smaller.
- What `res_t0_mean` stands for physically (a strained seat after grasping a misaligned cube) is a modelling-level
  quantity. It is measured in the core frame of a free core with an assumed inertia (D16: diaginertia 2e-8,
  `ASSUMPTION`).
- The records cannot separate rotation about the pinch axis (pad normal, resisted only by torsional friction) from
  rotation about the other perpendicular axis. Nor can they show whether the 2° limit (about 1 mm at the corner
  radius; pre-registration §8 item 8) is task-relevant for this mode.

## 6. Summary of the causal chain (`INFERENCE`)

1. A larger start misalignment sometimes leaves the cube **strained in arm A's grasp at t0**
   (`res_t0_mean` ≳ 0.35°). D-layer and side-centre residuals dominate, and G2's ±1° draw never reaches this.
2. During each roll, the torque arm B passes through the cube **rocks the whole cube in arm A's two-pad grasp** by
   2–4°, about an axis roughly perpendicular to U near the pads. Most of it accrues in P5; it is bounded and partly
   reversing.
3. The episode fails G2's per-move 2° check, usually at move 1. Move type, sequence and the cumulative check matter
   little.
4. Pilot 2's residual is a smooth, seed-agnostic bias. It does not see the deciding state and shifts rotation by tenths
   of a degree: slightly up on easy seeds (breaking the two marginal ones), with no consistent effect on hard ones.

## 7. Proposals (`PROPOSAL`; each needs the user's approval; nothing was run or changed)

1. **Store the core rotation vector per move and the full per-step critic vector** in future evaluation records
   (`core_rot_vec_deg` at each decision and at move end). That fixes the axis and sign and makes §1.2–1.4 measured
   rather than inferred.
2. **A small falsifiable probe (simulation; when the CPU is free):** re-run 3 failing and 3 passing B0 seeds with a
   per-step log of the cube's rotation in arm A's frame and of the pad contact forces and torques. It tests the
   pinch-axis rocking hypothesis (§1.2) and whether the rotation follows the roll torque (§1.4).
3. **Treat `res_t0_mean` as a candidate screening or stratification variable**, as a privileged t0 quantity:
   stratify G3 held-out starts by it, or report results above and below ~0.30°. Validate it on fresh seeds before
   relying on it: it was found post hoc here on 33 episodes.
4. **Before more RL on this failure mode**, check whether any setpoint residual can reduce the rocking, using a few
   hand-designed constant residuals on the 9 failing seeds. The case for leverage comes from X2's σ = 0.368 harm and
   P2's per-move swings. The alternative is a holding-side change (arm A grasp force or pad), which is outside the
   P-146 residual scope and would be the user's decision.

## Files in this folder

| File | Contents |
|---|---|
| `rca_records.py`, `run_rca.sh` | the analysis (records only) and its WSL launcher |
| `per_move_all.csv` | every per-move row: B0, P2, G2 scored, D24 |
| `episodes_b0_p2.csv` | episode-level features (draws, t0 residuals, per-move and total rotation) |
| `paired_moves_b0_p2.csv` | paired per-move B0 vs P2 |
| `direction_totals.csv` | totals vs sum, rss, signed sum and max |
| `lever_arm.csv` | slip ÷ rotation per move over 1° |
| `b0_reward_segments.csv`, `b0_deficit_profile.csv` | reward-based phase localisation |
| `pooled_res_t0_bins.csv` | `res_t0_mean` bins over all B0 sources |
| `p2_actions_by_phase.csv` | pilot-2 action statistics by phase and move type |
| `core_rot_per_move.svg`, `paired_b0_vs_p2.svg` | the two figures; the CSVs above are their table views |
