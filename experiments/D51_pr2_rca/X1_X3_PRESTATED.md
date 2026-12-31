# D51 checks X1-X3: predictions stated before running

Status: UNSCORED, exploratory. Written 2026-12-19 on branch `g4-rca-review`, after the independent review
(`REVIEW_RCA_INDEPENDENT.md`, commit `0f71be6`) and **before** `x_checks.py` was run. This file and `x_checks.py`
are committed together, before any output of `x_checks.py` exists.

Data: the committed tables `tables/turn_pose.csv` and `tables/turns.csv` only (56 turns: PR2 s28151-s28156, 32 turns;
D10 s28145-s28150, 24 turns). No record is opened, nothing under `pilot_r2/` is read, no simulation runs.
Tours 7-10 are not part of this data.

## What is not blind (`FACT`, disclosed)

The review already computed several of these numbers on the same 56 turns, so they are not new predictions:
- X1: R² 0.007 (|z0|), 0.31 (class), 0.43 (class + |r0|), |r0| coefficient 0.49° per degree; corr(core rotation,
  |r0|) within half turns 0.10; within +x prime turns corr(core rotation, |y0|) 0.96.
- X2: slope of z1 on z0 0.75; sd ratio 0.81 (pooled).
- X3: cosines 0.46-0.92 for large turns; t18 |r0| 1.58° → |r1| 1.55°.

What is new here: the breakdown **per move type** (side × quarter type), X2 per component and per move type, and the
per-turn X3 table with an explicit category for each turn. Their outcome was not computed before this commit.
Every result remains exploratory and post hoc with respect to PR2; it cannot confirm a cause, only fail to
contradict one.

## Definitions

- r0 = `resA_TA_{x,y,z}`: the core's residual rotation from the nearest cube symmetry, in A's gripper axes
  (x; y = pad axis, "pad normal"; z = approach axis), at the end of TA (before move()). r1 = `resA_TURN_*`, at the end
  of TURN. Degrees.
- Move type (class) = side (+x, +y, -y) × quarter type (q = 1 quarter, q = 2 half, q = 3 prime), from `turns.csv`.
  Classes with n < 5 are listed but get no correlation.
- Rotation axis: `axisA_TA_TURN` from `turns.csv` (axis of the core's rotation in A's axes, TA end to TURN end). As a
  cross-check the script also uses the small-angle axis (r1 - r0)/|r1 - r0|.
- "Direction back to square" = -r0 / |r0|.

## Predictions (copied from the review's table §3; thresholds for "about" added here, before running)

Hypotheses: H1 = cause 1 (inherited offsets re-seated during the turn); Hmc = a move-class-specific rotation about
A's pad normal, largely independent of the offset (the review's new candidate); exact persistence and no relation are
the two null shapes for X2.

### X1: core rotation vs offset size, within each move type

| Quantity | Under H1 | Under Hmc |
|---|---|---|
| OLS core rotation ~ class dummies + \|r0\|: coefficient of \|r0\| | ≥ 0.3° per degree | about 0: \|coef\| < 0.15° per degree |
| corr(core rotation, \|r0\|) within half turns (all sides) | ≥ 0.3 | about 0: \|corr\| < 0.2 |
| **New:** corr(core rotation, \|r0\|) within each class with n ≥ 5 | ≥ 0.3 in every such class | \|corr\| < 0.3 in the ±y half-turn classes |

Outcome rule: "H1 supported" if all H1 rows hold; "Hmc supported" if all Hmc rows hold; otherwise "mixed", with
the classes named. The per-class |y0| and |z0| correlations are reported descriptively (no threshold).

### X2: persistence of the offset through a turn

| Quantity | Under H1 (partial re-seat) | Exact persistence | No relation |
|---|---|---|---|
| OLS slope of z1 on z0, and sd(z1)/sd(z0), all 56 turns | slope ≤ 0.8 and ratio < 1 | slope 0.9-1.1 and ratio 0.9-1.1 | \|slope\| < 0.2 and ratio ≥ 0.8 |
| **New:** the same per class (n ≥ 5) and per component x, y, z | the re-seated component (z at ±y, y at +x) has slope ≤ 0.8 and ratio < 1 in every class | slope 0.9-1.1 | \|slope\| < 0.2 |

A slope ≤ 0.8 with a ratio < 1 is also what a one-sided drag toward a fixed stop gives (review F3 caveat), so X2
can contradict H1 (slope near 1, or near 0 with a ratio near 1) but cannot single it out.

### X3: rotation axis vs direction back to square, turns with core rotation > 1.5°

For each such turn: |r0|, |r1|, ratio |r1|/|r0|, cos(axis, -r0/|r0|), and the rotation component perpendicular to
-r0 (core rotation × sin of the angle between them).

| Per turn | Under H1 | Under Hmc |
|---|---|---|
| ratio \|r1\|/\|r0\| | ≤ 0.5 | about 1: 0.75-1.25 |
| cos(axis, -r0) | ≥ 0.8 | about 0.5: 0.3-0.7 |

Each turn is classed "H1" (both H1 rows), "Hmc" (both Hmc rows) or "neither". Outcome rule: H1 is supported if most
(≥ 5 of the 7 expected) large turns are "H1"; Hmc if most are "Hmc"; otherwise mixed. Expected n = 7 (turns > 1.5°
in `turns.csv`: s28151 t10, t18; s28153 t2; s28155 t8; s28156 t10; D10 s28145 t12, s28146 t16; this count was read
before running, from the `core_rot_deg` column only).

## Run

```
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- bash -c 'cd /mnt/c/dev/Rubiknetic_wt_rca_review/experiments/D51_pr2_rca && OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B x_checks.py'
```

Outputs: `results/x1_x3.json`, `tables/x3_large_turns.csv`, `tables/x_class_stats.csv`. Results go in
`X1_X3_RESULTS.md` (written after the run).
