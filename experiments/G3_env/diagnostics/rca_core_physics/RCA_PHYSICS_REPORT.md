# RCA: what physically rotates the M7 core in B0 episodes (UNSCORED diagnostic, 2026-11-30)

**Question.** B0 fails 9 of 33 scored pilot starts (seeds 50000–50039), every one by core rotation > 2°. The residual
RL (±3 mm, ±2° tilt, J7 ±1.5°) did not remove it. What physically drives the rotation, and can a setpoint residual
plausibly prevent it?
**Labels.** `FACT` = measured in the runs listed here; `INFERENCE` = derived from facts, not directly tested;
`PROPOSAL` = a suggestion that has not been tested. Nothing here is a `VALIDATED_RESULT`. Seeds used: pilot seeds 50000–50039
only (no scored G2 seeds). No frozen file and nothing under `experiments/G3_env/**` outside this folder was edited.

## 1. Answer in brief

`FACT` + `INFERENCE` (strong evidence):

- **What rotates.** The core is not spinning inside the cube. The **whole held block** turns as one rigid body
  relative to arm A's gripper: the core and all 17 D- and E-layer cubies agree to within about ±0.5°. The rotation is
  almost entirely **about the two axes perpendicular to the U axis** (a tilt). About U itself it is ≤ 0.15° per move.
  G2 measures `core_rot_deg` as the norm, so the tilt is what fails the check.
- **When.** Only while the U layer is turning (P5). The rate follows layer speed (r = 0.76–0.84 within a move).
  There is essentially no rotation during closing, holds, opening or roll-back (≤ 0.33° in those phases in the B0
  runs). The rotation does not spring back when arm B lets go, so it is a permanent slip. Later turns add to it or
  partly undo it, depending on direction (e.g. 50030: U2, then U, then U).
- **Why.** At t0 the cube sits in arm A's grip with its U axis tilted by δ₀ (0.03–3.34° across the 33 seeds) from
  the nominal axis. Arm B rolls about that nominal axis. Turning the layer by θ about an axis that is not the cube's
  own forces the layer, and through the U/E interface and the U-centre hinge the core and held block, to rotate by
  about 2·sin(θ/2)·δ₀. Arm B's roll axis is much stiffer in tilt than arm A's grip, so the held block slips in arm A's
  pads.
  - Across all 33 scored B0 starts, move-1 core rotation ≈ **0.67 × 2·sin(θ/2)·δ₀**, with r = 0.97 and R² = 0.94.
  - A threshold δ₀ > 1.5° flags all 9 failures, with 2 false alarms (`t0_axis_vs_b0_summary.txt`).
- **Where δ₀ comes from.** It is set **during the start sequence, before arm B acts**: the cube rotates while
  settling on the stand (r = 0.89 with `settle_rot_deg`). Arm A's parallel pads cannot correct that tilt.
  - Failing starts show a "diagonal" grip: one pad touches only the E row and the other only the D row (load
    asymmetry r = 0.92 with δ₀).
  - No single face misalignment predicts δ₀ (|r| ≤ 0.38).
- **What it is not.**
  - Not drag about the U axis. Friction and magnet torques about U are tens of mN·m, but core rotation about U is
    ≤ 0.15°.
  - Not magnet coupling. Magnet torque about the tilt axes is ≤ 8 mN·m; the bending moment is about 150–260 mN·m.
  - Not soft-contact creep in arm A's pads. Pads 5× stiffer: 2.83° vs 2.80°.
  - Not creep over time. There is no rotation during the 0.3 s holds, even under a 0.15 N·m moment.
  - Speed sets the *rate*, but the amount per move is set by θ and δ₀, i.e. by kinematics. *(Slower turns were not
    tested.)*
- **Can a residual fix it?** Within the current residual, probably not (`INFERENCE`, §5).
  - B's tilt *setpoint* moved B's actual axis by only about 15–20 % of the command (commanded 3.3°, achieved
    0.5–0.7°). The ±2° bound therefore buys roughly 0.3–0.4° of real axis change, against δ₀ up to 3.3°.
  - An oracle that drove B's measured axis onto the cube's axis (privileged state, 15° bound) halved the roll-phase
    rotation. But tilting arm B against the weakly held cube pushed it 2.0° during closing, so the move still failed
    (3.25°).
  - The actor never observes δ₀. The wrist F/T only shows a bending moment once B is gripping, by which time the
    error is mostly locked in.

## 2. Method

`rca_run.py` runs B0 through `residual_arm.run_trial` with a zero residual, so it follows the same path as the
`b0_rate` records. It uses a read-only subclass of `G3TwoArm` that samples the simulator every 10 physics steps
(200 Hz) after each control step.

Validation (`FACT`): every instrumented B0 run reproduces the recorded G2 per-move core rotation to the third
decimal:

| Seed | This run | B0 record |
|---|---|---|
| 50033 m1 | 2.802 | 2.80 |
| 50030 | 3.795 / 2.133 / 0.968 | 3.79 / 2.13 / 0.97 |
| 50011 | 0.131 / 0.140 / 0.219 | 0.13 / 0.14 / 0.22 |

Logged quantities:
- The rotation vector of the core and of every cubie relative to arm A's gripper base since t0, expressed in the
  core-at-t0 axes (z = U; arm A's pads are on the ±x faces, so x is the pad normal and y lies in the pad plane,
  perpendicular to U).
- Arm A pad pose relative to its gripper base.
- The torque about the core centre on the held block H (core plus all non-U cubies), by source:
  - arm A pads;
  - arm B pads;
  - U↔H contacts, normal and tangential parts;
  - U↔H magnet pairs (the force law re-evaluated on that pair subset);
  - U-layer joint frictionloss and damping (constraint rows and `qfrc_damper`).
- The torque on the whole cube from each arm.

The torque balance on H about U closes to a median of 2e-7 N·m when the joint friction + damping terms are used.
The `cfrc_int`-based joint total (`jU_tot`) closes poorly (median 2–6 mN·m), so it is only indicative.

`t0_probe.py` builds the same B0 start (the episode's misalignment and `trials.configure`) for all 33 scored pilot
seeds. It stops at t0 and records the cube-U vs arm-B-axis angle δ₀, the arm A contact pattern by layer, and the
start-sequence rotations.

Runs:
- 3 full B0 episodes: 50030 (fail) and 50011 (pass), plus the first move of 50033 (fail).
- 33 t0-only probes.
- 6 single-move counterfactuals on 50033.

Process count was ≤ 3 at a time, with OMP_NUM_THREADS=1.

## 3. Evidence

### 3.1 Phase and axis (`FACT`; `phase_table.csv`, `runs_summary.csv`, `plots/s50030_full.png`, `plots/s50033_m1.png`)

| Run, move | G2 core_rot | P5 (roll) Δcore x / y / z (deg) | P3+P4 |Δ| | Other phases |
|---|---|---|---|---|
| 50033 U | 2.80 | +2.58 / −1.33 / −0.15 | 0.25 | P7 −0.32 in x (partial spring-back), else ≈ 0 |
| 50030 U2 | 3.79 | −3.19 / +2.16 / +0.13 | 0.10 | ≈ 0 |
| 50030 U | 2.13 | +1.95 / +0.84 / −0.08 | 0.06 | ≈ 0 (undoes part of move 1) |
| 50030 U | 0.97 | +1.19 / +0.21 / +0.01 | 0.22 | ≈ 0 |
| 50011 U, U, U' (pass) | 0.13 / 0.14 / 0.22 | ≤ 0.12 per component | ≤ 0.11 | ≈ 0 |

- In 50033's roll, the D- and E-layer cubies rotate with the core: 1.4–2.6° in x and −1.0 to −2.4° in y (e.g. the
  D-centre +2.57 / −1.36 vs the core +2.58 / −1.33).
- Arm A's pads move ≤ 0.2° and ≤ 0.4 mm relative to the gripper base, so the cube moves relative to the pads.

### 3.2 Loads during the roll (`FACT`, 50033 m1; mean torque on H, mN·m, core axes x / y / z)

| Load | P4 hold | P5 roll | P6 hold |
|---|---|---|---|
| Arm B on the cube | −10 / −72 / +17 | +117 / −155 / −78 | +88 / −128 / −11 |
| U↔H contact friction about U | — | −67 | — |
| U↔H normal contacts | — | +24 / −65 / −1 | — |
| Magnets | — | ≤ 2 | — |
| U-joint friction + damping about U | — | −11 | — |

- The bending moment that arm B applies is about 0.2 N·m during the roll. A similar 0.15 N·m in P6 produces **no**
  rotation, so the moment is not the cause by itself. It is the reaction to the turn being forced about the wrong
  axis.

### 3.3 Across seeds (`FACT`; `t0_axis_vs_b0.csv`, `plots/axis_error_vs_core_rotation.png`)

| | Failing starts | Passing starts |
|---|---|---|
| δ₀, mean | 2.30° | 0.60° |
| δ₀, range | min 1.58° | max 2.19° (50018, which reached 1.68°) |

- Correlation of move-1 core rotation with δ₀: r = 0.90; with 2·sin(θ/2)·δ₀: r = 0.97.
- The least-squares gain is 0.67 (the cube takes about two thirds of the rigid-limit rotation).
- U2 starts get twice the lever of U/U', which matches U2 dominating the failures.
- δ₀ vs stand-settle rotation: r = 0.89.
- Pass example: 50011 δ₀ = 0.03° and pads load D and E evenly (11.0/9.2 N, 10.9/9.3 N).
- Fail example: 50033 δ₀ = 3.34° and pads load one row each (19.9/0.0 N, 0.0/20.0 N).

### 3.4 Counterfactuals on 50033 move 1 (`runs_summary.csv`)

These are counterfactuals, not fixes; the model was changed only in memory.

| Change | Core rot (2.80 baseline) | P5 x / y | Reading |
|---|---|---|---|
| Arm A pads solref 0.010 → 0.002 | 2.83 | +2.72 / −1.24 | Pad compliance is not the path |
| Arm A pad μ 0.8 → 2.0 | 2.01 | +2.35 / −0.50 | The in-plane (y) part is friction-limited slip; the pad-normal (x) part is not |
| Arm B K_R 50 → 5 N·m/rad while gripping | 2.65 | +2.45 / −1.10 | B's axis still did not follow the cube (axis error stayed 3.0–3.6°) |
| Oracle moment-nulling tilt residual, ±2° | 3.02 | +2.64 / −1.46 | The bending moment was not reduced, so tilt setpoints have little authority |
| Oracle one-shot alignment of B's setpoint, 5° bound | 2.93 | +2.55 / −1.56 | Commanded 3.31°; B's actual axis moved only 3.43 → 2.74° |
| Oracle closed-loop alignment on the measured axes, 15° bound | 3.25 | −1.11 / −1.14 (P5 \|Δ\| ≈ 1.6) | Axis error reached 0.2–1.0°; roll-phase rotation about halved, but closing pushed the cube 2.0° |

- The two alignment oracles held the residual through roll-back (tail "spec"), which also broke the roll-back
  (a cubie was dragged).

## 4. Mechanism

`INFERENCE`, supported by §3.

1. **Start sequence (before arm B).** The misaligned cube rocks while settling on the stand (up to 3.7°). Arm A's
   flat parallel pads then clamp it as it lies. They touch only the protruding rows (E on one side, D on the other)
   and cannot square a tilt about the pad normal. Result: the cube's U axis is δ₀ off the nominal axis.
2. **The roll.** Arm B grips the U layer and rolls about the nominal axis. Arm B's tilt is effectively rigid at this
   load scale. Lowering K_R tenfold did not let it follow: the held integral term (≤ 3 N·m) and joint friction are
   *candidate* reasons, not tested. A quarter turn about an axis δ₀ off the cube axis kinematically requires a
   relative rotation of up to 2·sin(θ/2)·δ₀.
3. **Accommodation.** The only weak link is arm A's grip about the tilt axes. It carries about 0.15–0.25 N·m, and
   about 0.24 N·m with μ = 2. So the held block, core included, slips in arm A's pads by about 2/3 of the kinematic
   requirement while the layer moves.
   - The slip has no restoring force, so it persists.
   - It reverses partially when a later turn goes the other way.
   - It roughly doubles for U2.
4. **What this means for the core.** In this model the core is tied to the centre pieces by hinges, so it is the
   orientation reference of the whole held block. G2's "core rotation relative to arm A" is therefore a
   held-cube-in-gripper slip measure, not an internal core-mechanism effect.

## 5. Can a controller or residual prevent it?

`INFERENCE` / `PROPOSAL`:

- **Current residual: unlikely.**
  - The cause δ₀ exists before the window opens and is not in the actor observation.
  - The F/T sees the resulting bending moment only once B is gripping.
  - The available tilt authority is about 0.3–0.4° of real axis change (§3.4), against δ₀ up to 3.3°.
  - Even with perfect privileged alignment, moving arm B against a weakly held cube rotated it during closing.
  - This is consistent with the RL result. It does not prove that no residual policy could work; the position
    residual was not tested as an eccentricity correction.
- **Fixes that act on the cause** (`PROPOSAL`, untested; each needs the user's decision, since several touch frozen
  G2 design choices):
  1. Remove or measure δ₀ at the start: square the cube in arm A's grip, for example a fingertip or holder geometry
     that registers both D and E rows or the cube's face planes; or a settle/regrasp step; or a stand that does not
     let the cube rock.
  2. Make arm B follow the cube's axis during the roll: passive tilt and lateral compliance (an RCC-style wrist with
     low breakaway), or B's integral and posture terms released while gripping; then re-test with the K_R
     counterfactual.
  3. Estimate δ₀ (vision, or a pre-turn F/T probe) and align B's roll axis *before* closing, while arm B is free.
     This needs more authority than ±2° on the setpoint: the integral was frozen and only about 15–20 % of the
     setpoint tilt was realised.
  4. Decide whether G2's `core_rot` criterion is meant to catch "cube slips in the holder" (it does) or internal
     core motion (it does not distinguish them).

## 6. Limits

- The mechanism is shown in detail on 3 seeds and statistically on 33. All seeds are B0 and zero-residual.
- Not tested:
  - turning speed;
  - grip force;
  - position-residual effects;
  - why arm B's axis stays stiff with low K_R.
- The constant 0.67 is an empirical fit.
- Counterfactuals were each run once, on one seed and one move.
- `runs/*.npz` (raw 200 Hz logs, about 17 MB) are large. Keep or delete them as preferred; the CSVs and plots hold
  the results used here.
- Matplotlib is not in the project venv, so plots were made with the `drake` venv's matplotlib 3.11.2, reading the
  npz files only (`plot.sh`).

## 7. Files

All in `experiments/G3_env/diagnostics/rca_core_physics/`:

- **Simulation scripts:**
  - `rca_run.py`: instrumented B0 run and counterfactual flags `--cf-*` and `--oracle-*`.
  - `t0_probe.py`: t0-only probe.
- **Analysis and plotting scripts:**
  - `rca_analyze.py`: per-phase table → `phase_table.csv`.
  - `insp*.py`: per-cubie, time-series and torque-source printouts used in §3.
  - `cf_summary.py` → `runs_summary.csv`.
  - `corr.py` → `t0_axis_vs_b0.csv` and `t0_axis_vs_b0_summary.txt`.
  - `rca_plot.py` and `plot_axis.py` → `plots/`.
- **Launchers:** `run_one.sh`, `ana.sh`, `plot.sh`, `batch1.sh`, `cf*.sh`, `probe_all.sh`.
- **Data:** `runs/` (json + npz per run), `t0_probe.csv`, and `log_*.txt`.
  *Note, 2026-12-24:* the `.json` files are committed (`e4db7f8f`); the nine `.npz` traces are git-ignored. What reads them (`plot.sh`)
  cannot be repeated from a clone; new runs need the robot model.
