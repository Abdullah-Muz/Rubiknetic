# Squaring the cube in arm A's grip before arm B acts (UNSCORED diagnostic, P-158; 2026-11-30)

**Question.** Can a change to B0's *start sequence*, made before arm B acts, remove δ0 (the cube's U axis tilted
off arm B's roll axis at t0) and the diagonal grip, so that move-1 core rotation drops below 2° on B0's failing pilot
seeds without breaking the passing ones?

**Labels.**
- `FACT` = measured in the runs listed here.
- `INFERENCE` = derived from facts, not directly tested.
- `PROPOSAL` = a suggestion, not tested.

Nothing here is a `VALIDATED_RESULT`.

**Scope.**
- Pilot seeds only: the 9 B0 failures plus 6 passes.
- No frozen file and no `experiments/G3_env/{env,residual,train}` file was edited.
- Arm B, the B0 controller and every G2 check run unchanged after t0.

## 1. Result in brief

**The δ0 mechanism (`FACT`).**
- δ0 is a **yaw of the whole cube about the vertical axis**. It appears in the first ~0.07 s after gravity, while the
  misaligned cube settles on the stand (50033: 3.72°), before arm A moves.
  - In the core frame this is a rotation about core y (world vertical). The RCA report's "tilt" axes are the core x/y
    axes, consistent with this.
- Arm A's parallel pads then meet the yawed cube on diagonally opposite rows: the E row on one side, the D row on the
  other. Pad friction locks that grip.
  - The closing reduced the yaw by only 0.4° (3.72 → 3.34) before it locked.
  - `INFERENCE`: the diagonal normal forces give a squaring couple with about a 30 mm lever. The pad friction
    (μ 0.8) resists with about a 2·μ·h ≈ 46 mm lever. A closing parallel gripper therefore cannot square it.

**Candidate "cage" (best; robot commands only) (`FACT`).**
- Arm A first closes only to a cage about 2 mm per side wider than the cube.
- It then moves its gripper 6 mm sideways (commanded; 4.5 mm achieved on 50033) through its joint-position targets.
  One pad pushes the cube flush with a straight lateral push.
- Arm A returns to its original joint targets and then closes fully at B0's rate.

Move-1 screen with the cage start:

| Seeds | δ0 | Pad split | Move-1 core rotation | Move-1 G2 flags |
|---|---|---|---|---|
| 9 B0 failures | 1.58–3.34° → 0.19–0.66° | diagonal (0.89–1.00) → even (0.52–0.61) | 1.30–3.79° → 0.09–0.90° | all pass |
| 6 passes | max 0.58° | — | ≤ 0.47° (2 clean passes unchanged: 0.13 → 0.13, 0.24 → 0.19) | all pass |

Split = largest single-row share of a pad's load, averaged over the two pads (1.0 = diagonal grip, 0.5 = even).

**Candidate "regrip" (`FACT`).**
- Open arm A and re-close after the settle.
- It does not square the cube: on the 9 failing seeds δ0 only falls from 1.58–3.34° to 1.09–3.01°, and the grip
  stays diagonal (split 0.84–1.00).
- 6 of 9 still fail move 1 on core rotation. The other 3 pass narrowly, at 0.96°, 1.92° and 1.93°.

**Other candidates, t0 screen on 50033 (`FACT`).**

| Candidate | δ0 (from 3.34°) |
|---|---|
| Stand press from below with a light grip | 3.24° |
| Plain lateral shift during B0's close (no cage), +4 / −4 / +8 / −8 mm | 0.30 / 1.25 / 0.19 / 0.23° |

- The plain shift squares the cube, but it adds up to 2.4 mm of axial (U-direction) offset. That brings the t0
  offset to 2.9–3.2 mm, against G2's 3 mm void limit.

**Measurement note.** δ0 is taken at t0: from the t0 record of each run, or from a t0-only run of the identical,
deterministic start (`runs/t0c_*`; they agree to the third decimal where both exist). An early version of `sq_run.py`
reported the axis angle after the last move in the move-1 and full runs; that value is kept only as `axis_err_end`.

**Full 3-move episodes with the cage start (15 seeds, paired with B0) (`FACT`).**
- Cage start **15/15 pass** vs **B0 6/15**: 9 B0 failures fixed, 0 B0 passes broken.
- Every per-move core rotation is ≤ 0.90° (B0: up to 3.79°), and trial totals are ≤ 0.73° (B0: up to 4.02°).
- No new failure mode: no guard stop, no contact or penetration flag. The only new risk is a smaller margin to the t0
  offset limit (§5).

## 2. Method

- **Start-sequence override.**
  - `sq_run.py` subclasses the read-only RCA-instrumented arm (`../rca_core_physics/rca_run.py`, a `G3TwoArm`). It
    overrides `step` and follows the frozen call pattern of `TwoArm.__init__`'s stand start sequence:
    1. 0.3 s settle on the stand;
    2. 2 s ramped close of arm A;
    3. 0.3 s hold;
    4. stand drop;
    5. 0.5 s settle.
  - Candidates act only at those points, and only through robot or stand actuator commands: arm A's gripper target,
    arm A's joint-position targets, and the stand servo target. "standfull" would instead edit the stand geometry in
    the in-memory model copy; it was implemented but not run.
- **P-16 compliance.** No state is written, nothing is snapped, and no command depends on the cube's state or a
  target. Squaring comes only from pad–cube and stand–cube contact forces.
- **After t0.** The episode is B0 unchanged: zero residual through `residual_arm.run_trial`, as in `b0_rate`.
  `--cand base` reproduces B0 exactly (50033: δ0 3.34°, the same as the RCA probe).
- **Measured per run.**
  - δ0 at t0: the angle between the core U axis and arm B's nominal axis `a_d`.
  - Arm A pad load by layer row.
  - The t0 offset (G2's `core_offset_from_nominal_mm`; void above 3 mm).
  - The start-sequence trace at 100 Hz: core yaw, pad row forces, stand load, gripper command, core position.
  - The G2 per-move record and flags.
- **CPU.** At most 3 sims until 14:30 PST and at most 6 after, with OMP_NUM_THREADS=1.

## 3. Move-1 screen (`FACT`; `summary_m1.csv`, `plots/m1_screen.png`)

δ0 and move-1 core rotation, B0 → candidate. Moves are the episode's sequence; move 1 is the first.

| Seed | Moves | B0 | B0 δ0 | B0 split | B0 m1 rot | cage δ0 | cage split | cage m1 rot | cage m1 flags | regrip δ0 | regrip m1 rot | regrip m1 flags |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 50001 | U U' U | **FAIL** | 2.502 | 0.99 | 2.24 | 0.24 | 0.6 | 0.12 | all ok | 2.301 | 2.01 | m1:ok_core_rot |
| 50002 | U2 U2 U' | **FAIL** | 2.107 | 0.96 | 2.73 | 0.656 | 0.57 | 0.9 | all ok | 1.793 | 2.51 | m1:ok_core_rot |
| 50003 | U2 U' U' | **FAIL** | 1.832 | 0.94 | 3.07 | 0.646 | 0.52 | 0.86 | all ok | 1.548 | 2.48 | m1:ok_core_rot |
| 50010 | U U2 U2 | **FAIL** | 1.693 | 0.95 | 1.3 | 0.194 | 0.54 | 0.23 | all ok | 1.087 | 0.96 | all ok |
| 50027 | U' U U2 | **FAIL** | 2.665 | 1.0 | 2.67 | 0.248 | 0.61 | 0.09 | all ok | 2.395 | 2.4 | m1:ok_core_rot |
| 50030 | U2 U U | **FAIL** | 2.31 | 0.98 | 3.79 | 0.514 | 0.55 | 0.71 | all ok | 1.891 | 3.06 | m1:ok_core_rot |
| 50032 | U2 U2 U | **FAIL** | 1.576 | 0.89 | 2.2 | 0.28 | 0.54 | 0.41 | all ok | 1.222 | 1.93 | all ok |
| 50033 | U U2 U2 | **FAIL** | 3.34 | 1.0 | 2.8 | 0.277 | 0.61 | 0.09 | all ok | 3.013 | 2.48 | m1:ok_core_rot |
| 50034 | U U U | **FAIL** | 2.649 | 1.0 | 2.2 | 0.25 | 0.6 | 0.1 | all ok | 2.309 | 1.92 | all ok |
| 50007 | U' U2 U' | pass | 1.678 | 0.95 | 1.39 | 0.274 | 0.58 | 0.13 | all ok | 1.485 | 1.2 | all ok |
| 50018 | U U U' | pass | 2.193 | 0.98 | 1.68 | 0.346 | 0.62 | 0.29 | all ok | 1.868 | 1.51 | all ok |
| 50025 | U2 U2 U2 | pass | 1.059 | 0.58 | 1.12 | 0.479 | 0.59 | 0.47 | all ok | 0.421 | 0.44 | all ok |
| 50016 | U' U2 U' | pass | 1.128 | 0.62 | 0.89 | 0.577 | 0.53 | 0.37 | all ok | 0.622 | 0.43 | all ok |
| 50011 | U U U' | pass | 0.028 | 0.54 | 0.13 | 0.267 | 0.61 | 0.13 | all ok | 0.058 | 0.17 | all ok |
| 50008 | U2 U' U2 | pass | 0.162 | 0.54 | 0.24 | 0.271 | 0.62 | 0.19 | all ok | 0.119 | 0.26 | all ok |

- **t0 offset with the cage** (`FACT`): 0.80–2.85 mm, all under G2's 3 mm limit. B0's own offsets on these seeds are
  0.54–2.39 mm.
  - The cage adds about 1 mm along the cube axis (+x, toward arm B).
  - 50001 reaches 2.85 mm: only 0.15 mm of margin.
- **Where the offset comes from** (`FACT`, `plots/start_trace_50033.png`). The axial shift happens at the final
  close, while the far pad pushes the displaced cube back to centre. It does not happen during the lateral push.

## 4. Full 3-move episodes, cage start vs B0 (`FACT`; `summary_full.csv`)

Paired on 15 seeds: B0 6/15 pass, cage start 15/15 pass; B0 failures fixed 9, B0 passes broken 0.

| Seed | Moves | B0 per-move core rot | B0 total | B0 | cage per-move core rot | cage total | cage | cage failed flags / reasons |
|---|---|---|---|---|---|---|---|---|
| 50001 | U U' U | 2.24, 2.71, 1.99 | 2.05 | **FAIL** | 0.12, 0.17, 0.25 | 0.1 | pass | - |
| 50002 | U2 U2 U' | 2.73, 3.1, 0.93 | 2.99 | **FAIL** | 0.9, 0.54, 0.26 | 0.73 | pass | - |
| 50003 | U2 U' U' | 3.07, 1.04, 0.86 | 1.22 | **FAIL** | 0.86, 0.21, 0.08 | 0.62 | pass | - |
| 50010 | U U2 U2 | 1.3, 1.55, 0.86 | 2.09 | **FAIL** | 0.23, 0.27, 0.2 | 0.45 | pass | - |
| 50027 | U' U U2 | 2.67, 2.52, 2.1 | 3.17 | **FAIL** | 0.09, 0.16, 0.28 | 0.33 | pass | - |
| 50030 | U2 U U | 3.79, 2.13, 0.97 | 2.92 | **FAIL** | 0.71, 0.34, 0.24 | 0.7 | pass | - |
| 50032 | U2 U2 U | 2.2, 2.28, 0.59 | 1.79 | **FAIL** | 0.41, 0.35, 0.16 | 0.4 | pass | - |
| 50033 | U U2 U2 | 2.8, 2.43, 2.57 | 4.02 | **FAIL** | 0.09, 0.26, 0.23 | 0.34 | pass | - |
| 50034 | U U U | 2.2, 1.62, 1.34 | 3.5 | **FAIL** | 0.1, 0.15, 0.12 | 0.31 | pass | - |
| 50007 | U' U2 U' | 1.39, 1.95, 0.64 | 1.03 | pass | 0.13, 0.27, 0.23 | 0.12 | pass | - |
| 50018 | U U U' | 1.68, 1.24, 1.39 | 1.56 | pass | 0.29, 0.22, 0.18 | 0.44 | pass | - |
| 50025 | U2 U2 U2 | 1.12, 0.51, 0.27 | 1.06 | pass | 0.47, 0.31, 0.15 | 0.62 | pass | - |
| 50016 | U' U2 U' | 0.89, 1.06, 0.69 | 0.72 | pass | 0.37, 0.48, 0.16 | 0.48 | pass | - |
| 50011 | U U U' | 0.13, 0.14, 0.22 | 0.25 | pass | 0.13, 0.21, 0.16 | 0.33 | pass | - |
| 50008 | U2 U' U2 | 0.24, 0.18, 0.2 | 0.25 | pass | 0.19, 0.22, 0.37 | 0.23 | pass | - |

Secondary checks over all 45 cage moves (`FACT`):

| Metric | Worst case | Limit |
|---|---|---|
| Turn error | 0.32° | — |
| Non-target drift | 0.41° | — |
| Per-move core slip | 0.20 mm | 1 mm |
| End-of-trial cubie misalignment | 0.98° | 4° |

- There were no guard (F/T or stall) stops.
- Every G2 per-move `ok_*` flag is true in all 45 moves.
- Wall time was 449–583 s per episode, with 3–6 sims in parallel.
- **Run note.** The full episodes for 50007, 50018 and 50025 were killed by my own dispatcher restart and run again
  from the start. The runs are deterministic, and the results reported are those of the complete reruns.

## 5. Reading

- **Why it works** (`INFERENCE`, strong). The failure starts with a yaw that a closing parallel gripper cannot
  remove, because pad friction locks a diagonal grip. A single flat pusher moving sideways, with no finger-arc travel
  and on the low-friction stand (cube weight about 0.9 N), rotates the cube flush before the second pad touches.
  - The final close then meets a square face: the pad load split is even and δ0 is ≤ 0.66°.
  - This removes the cause identified in the RCA report (δ0 → forced tilt of the held block during the roll).
- **Why re-grip does not** (`INFERENCE`). Opening leaves the yawed cube on the stand, and re-closing pinches it
  diagonally again. Each cycle removes only about 0.3–0.5°.
- **New risks** (`FACT` plus `INFERENCE`).
  1. The cage adds about 1 mm of axial t0 offset. 50001 is within 0.15 mm of G2's void limit, so on a wider seed set
     some starts may become void. `PROPOSAL`: compensate axially (e.g. a calibrated arm A axial correction on the
     return), or push less deep.
  2. The push depth is open loop: the cube's lateral position and protrusion vary by ±1–2 mm. A shallow push could
     leave some yaw, and a deep one adds offset.
  3. The start takes about 2.4 s longer (cage hold, push, return, re-close).
  4. Only 15 seeds were tested, all from the pilot block, and the seeds were chosen post hoc from the B0 records.
     The cage parameters (QCAGE 0.30 rad, SHIFT 6 mm, +y push) were set on 50033, 50030 and 50011, which are among
     the 15. This is a screening result, not a held-out comparison.
- **What it would take** (`PROPOSAL`; needs the user's decision; P-158 says any controller variant B1 needs separate
  approval, G2-style re-validation and a fresh comparison on new seeds):
  - adopt the cage-and-push start as a B1 start sequence;
  - tune the push depth and the axial compensation on dev seeds;
  - re-run G2-style checks and the B0-vs-B1 comparison on fresh seeds.

## 6. Files

All in `experiments/G3_env/diagnostics/squaring/`; `logs/` is git-ignored. The records in `runs/` are committed since 2026-12-24, `e4db7f8f`; they were git-ignored before.

- **Scripts:**
  - `sq_run.py`: candidates and run modes `--t0only` / `--nmoves`.
  - `sq_summary.py` → `summary_m1.csv` and `summary_full.csv`.
  - `sq_plot.py`: plots, run with the drake venv's matplotlib.
  - `trace.py`: start-trace printout.
- **Report tables:** `fill_report.py` fills §3 and §4 from the summary CSVs.
- **Launchers:** `run_sq.sh`, `par.sh`, `screen_cage.sh`, `screen_regrip.sh`, `full_cage.sh`, `after_screen.sh`,
  `fill3.sh`, `t0_all.sh`, `chk.sh`.
- **Plots:** `plots/start_trace_50033.png`, `plots/m1_screen.png`.
