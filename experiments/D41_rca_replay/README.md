# D41 — audit-only replays of D10 pilot tours (UNSCORED, diagnostic)

Replays proposed by `experiments/D40_pilot_rca/a7d/REPORT.md` ("Minimal falsifiable checks" 2 and addendum) and
`experiments/D40_pilot_rca/carry_s28149/REPORT.md` (P3). Nothing here changes the controller, the plans or the pilot
records; no tracked file is modified. Labels: FACT (checked here), INFERENCE, PROPOSAL.

## Files

- `replay.py` — re-runs one pilot trial through the pilot runner's own adapter
  (`experiments/E9_scored_g4/run.py` `SeqTourExecutor.run_tour`, i.e. `seq_tour.scored_tour(seed, hold, plan,
  fault=None, fault_op=None, scored_seeds=None)`, as the pilot's spawned worker did), stops before a given step,
  logs audit-only data every simulation step inside a window, and checks bit-identity against the pilot record.
- `analyse.py` — read-only falsifiable checks on a replay's output (A7d mechanism, carry/J3 wrap).
- `run.sh` — WSL wrapper (thread env vars, PYTHONPATH, `/usr/bin/time -v` for wall time and peak RSS).
- `py_blobs_e3fa63b.tsv` — git blob SHA-1 of every `.py` under `src/` and `experiments/` at the pilot commit
  e3fa63b (from `git ls-tree -r e3fa63b`); `replay.py` checks every repository module it loaded against it.
- `out/<tag>/` — `summary.json` (provenance, bit-identity, cost, column map), `audit.npz` (per-step rows, contact
  table, cubie layer indices, geom/body names, the replay's trace), `analysis.json` (from `analyse.py`).

## Hook design (why the trajectory cannot change)

Two monkeypatches, in the replay process only:

1. `handoff.Handoff.__init__` is wrapped: the original runs, then the script keeps a reference to the Handoff
   object and the arm (to read `h.phase`, `h.mon`, `h.trace`).
2. `two_arm.TwoArm.ctrl_step` — the single function through which every control step reaches `AuditedSim.step` /
   `mj_step` (setup, `TwoArm.step`, `Handoff.step`; G3's `RCAArm.ctrl_step` override calls `super().ctrl_step(1)`
   per step) — becomes `for _ in range(n): before(); ORIGINAL(self, 1); after()`. The original is itself a loop of
   the same body, so the same body runs the same number of times in the same order.
   - `before()` reads `d.time` and `h.phase`; when the stop condition holds it raises `StopReplay` (a
     `BaseException`, so no `except Exception` in the tour swallows it) *before* the step, so every executed step is
     complete including its Handoff bookkeeping.
   - `after()` (inside the window) only reads `mjData`/`mjModel` arrays and Handoff/monitor attributes and calls
     `mj_contactForce` into its own buffer. It never writes `mjData`, `ctrl`, the model or any controller/monitor
     attribute, never calls `mj_forward`/`mj_kinematics`, and draws no random number (the tour's RNGs are private
     numpy Generators of the monitor, arm and start draw).
   - Independent guard: `AuditedSim` snapshots the state arrays after every `mj_step` and raises on any change before
     the next one; `summary.json` reports its violation list and whether every AuditedSim step was hooked.

Timing convention (same as the pilot's trace): after `mj_step`, `d.time` and `qpos` are the new state; positions,
contacts, constraint forces and sensors are those computed during the step.

Bit-identity: the replay's Handoff trace (every 10th step, 28 float64 columns) and monitor signals (200 Hz, including
the monitor's F/T noise draws) are compared **bitwise** (float64 bit patterns) with the pilot's `.trace.npz` /
`.signals.npz` over the replayed prefix; the first mismatch is printed and stored.

Code identity (FACT, 2026-12-12): `git diff e3fa63b HEAD` on `src/`, `third_party_cad/` and every controller path
(`D28_g4_planner`, `D26_handoff_pilot`, `D18_two_arm_m7`, `D17_real_holder_m7`, `D16_free_core_m7`, `G3_env`,
`E8_scored_g2`, `P2_robot_model`, `E7/E5/E4/E1` runners, `D8_alignment`, `D22_face_reach`, `E9_scored_g4/run.py`)
is empty; the commits after e3fa63b touch only docs, D36/D40 analysis, pilot records and new E9 helper scripts. The
working tree is clean. `replay.py` re-checks this at run time per loaded module (blob SHA-1 vs e3fa63b), the plan
and all hashed artifacts of the pilot manifest (SHA-256), and the mujoco/numpy/scipy/python versions.

## Audit data (every step in the window)

Per-step row (`summary.json` `columns` gives the slices): time, control-step and Handoff-step counters, phase;
A and B arm joint positions, commands (`ctrl`) and actuator forces; both gripper driver angles, commands and actuator
forces; noise-free apertures `apA`/`apB` (monitor calibration) and `padA_z`; A gripper-base, B gripper-base and core
pose; B's impedance target; the four pad geom positions; per pad (A0, A1, B0, B1), summed over its pad-cubie contacts,
the contact count, normal force, total and tangential force **on the cube** (world frame) and minimum contact
distance; B wrist F/T raw force and torque (sensor frame), world force and tared world z (the monitor's own H0 tare);
the core's residual rotation from the nearest axis-aligned orientation in A's and in B's gripper frame; per layer
along A's approach axis (-1, 0, +1) the mean yaw about that axis, cubie count, width across A's pad axis and along the
cube axis nearest to it; A's pad gap along its pad axis. Contact table: every arm-arm (A vs B), arm-cube and
cube-world contact (cubie-cubie and same-arm excluded) with geoms (names and bodies in the npz), distance
(penetration = -dist), normal and tangential force, world force on geom2 and position.

## Commands (WSL, repository root; run one at a time, single process)

Check memory first (`free -g`: >= 3 GB available). Each command prints progress every simulated second.

```
bash /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/run.sh replay.py --preset R1 2>&1 | tee /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/out/R1.log
bash /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/run.sh replay.py --preset R2 2>&1 | tee /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/out/R2.log
bash /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/run.sh replay.py --preset R2c 2>&1 | tee /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/out/R2c.log
bash /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/run.sh replay.py --preset R3 2>&1 | tee /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/out/R3.log
bash /mnt/c/dev/Rubiknetic/experiments/D41_rca_replay/run.sh analyse.py R1 R2 R2c R3
```

| Run | Trial | Stops before the first step after | Window (audit every step) | Sim time | Window steps |
|---|---|---|---|---|---|
| R1 | s28148 (straddle, A7d stop k7) | end of H4_7 (t 225.285 s) | H3_7 start (220.355 s) | 225.3 s | ~9 860 |
| R2 | s28150 (straddle, A7d stop k5) | end of H4_5 (t 148.135 s) | H3_5 start (143.456 s) | 148.1 s | ~9 360 |
| R2c | s28147 (c1, contrast: clean A-from-above release k5, mean_N 0.870) | end of H4_5 (t 189.155 s) | H3_5 start (184.225 s) | 189.2 s | ~9 860 |
| R3 | s28149 (c1, carry 3 lost) | end of C2_carry#3 (t 286.905 s) | C1_park#3 start = end of op 13 (278.11 s) | 286.9 s | ~17 590 |

R3 covers the whole carry (whip 279.91-280.7 s, A-B contact ~280.44 s, floor ~281.15 s, carry end 286.9 s); for the
shorter range only, add `--stop-time 281.3` (saves ~5.6 s of simulation).

Expected cost (single process, from the smoke below and the pilot's own wall times). Wall time is dominated by the
simulation before the window and depends strongly on machine load:
wall ~= 70 s + r x (sim time) + 7 s x (window sim seconds), with r = 12 s per simulated second when the machine is
otherwise quiet (the pilot: 11.7-12.1 s/s for all four tours) and ~32 s/s at load average 7-11 (the smoke).

| Run | Wall, quiet machine (r = 12) | Wall at load ~10 (r = 32) | Peak RSS (estimate) | audit.npz (estimate) |
|---|---|---|---|---|
| R1 | ~47 min | ~2.0 h | ~0.9 GB | ~50 MB |
| R2 | ~31 min | ~1.4 h | ~0.8 GB | ~50 MB |
| R2c | ~40 min | ~1.7 h | ~0.85 GB | ~50 MB |
| R3 | ~60 min | ~2.6 h | ~1.0 GB | <= 90 MB |

Peak RSS basis: smoke 0.61 GB at 18 s; the pilot's whole tours 0.68 GB (s28150), 0.78 GB (s28148), 0.87 GB
(s28149), 1.07 GB (s28147, to 473 s); audit buffers ~8 kB per window step. `analyse.py`: seconds, < 0.3 GB.

## Smoke validation (2026-12-12, WSL, single process; `--preset smoke`)

s28150 from the start, window H3_1 start (15.0085 s) to the stop at t = 18.0 s (A's release and pad separation at
17.55 s inside it; H4_1 itself runs to 19.69 s in the pilot).

- Bit-identity: Handoff trace 2 220 rows to t = 17.9955 s and 24 423 monitor signal values (incl. F/T noise draws)
  **bitwise identical** to `s28150.trace.npz` / `.signals.npz`; phase-name table identical; first mismatch: none.
- Hook coverage: 36 000 control steps hooked = 36 000 AuditedSim steps (every simulator step); AuditedSim violations
  0; G3's `RCAArm.ctrl_step` override calls `super().ctrl_step(1)` per step.
- Provenance: 37 loaded repository modules byte-identical to e3fa63b; 3 (`E7_scored_m7/run.py`, `rca_run.py`,
  `sq_run.py`) identical after CRLF->LF (working-tree checkout eol, index LF; same source); plan and all 47 manifest
  artifacts SHA-256 identical; mujoco 4.0.1 / numpy 2.5.4 / scipy 1.18.1 / Python 3.12.3 as the pilot.
- Audit populated: 5 983 per-step rows x 174 columns, 361 354 contact rows (pad-cubie only in this window: A ~37,
  B ~23 per step), cubie layer indices; `out/smoke/audit.npz` 31.5 MB.
- Cost: 11 min 32 s wall in total (simulation 624 s, of which window 141 s, audit hook 20.5 s = 3.4 ms per step;
  ~70 s imports, hashing and saving) at load average 7-11; peak RSS 621 MB.
- A first version of the audit (per-contact Python loop) gave the same rows to 7e-15 (summation order) at 6.9 ms per
  step; the vectorised version is the one in `replay.py`.
- `analyse.py smoke` (sanity, k = 1 is a clean A-from-+x release, not an A7d case): force balance on the cube
  (A pads + B pads + other contacts - weight) rms 1.4 mN; over the A7d window A's tangential z-force accounts for
  1.005 of the (here negative) dip, i.e. B's tared load is exactly W - A's vertical pad force; A's last pad contact
  0.315 s after t_sep at apA 57.58 mm.

Notes for reading R1-R3:
- The widening measure (layer width across A's pad axis minus width along the nearest cube axis, from cubie AABBs)
  has a floor of about +-0.3 mm from individual cubie misalignment (smoke: -0.28 to +0.16 mm); compare R1/R2 with the
  R2c contrast rather than reading the 0.05 mm threshold in isolation.
- B's tared Fz in the audit is noise-free (sensor value minus the monitor's own noisy H0 tare); A7d itself averaged
  the noisy samples (in `signals.npz`).

**Not in the repository (note, 2026-12-24):** `out/*/audit.npz`. Without them `analyse.py` cannot be repeated from a clone; the committed `summary.json` and `analysis.json` hold its results. New runs
take about 3 h (table above) and need the robot model. The files are kept on the record host:

| Run | Bytes | SHA-256 |
|---|---|---|
| R1 | 53,223,571 | `dd4208d8676b908924bf7a03a628e34c12a360befe92735618fe627a62abcdae` |
| R2 | 55,936,145 | `a5d5c704f98d73be3a23fd94b47eb004f14994e98785700876844264e34c7534` |
| R2c | 48,674,458 | `99223aff233d1c09e188c2758515b153e6525d76c38aec1bf5867a6a1f03f2e9` |
| R3 | 40,761,647 | `5da05b5000c0c1202a0b534f880f1f409e79f9419cae0ebe45ff25ea0a3af52f` |
