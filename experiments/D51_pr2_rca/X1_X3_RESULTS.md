# D51 checks X1-X3: results

Status: UNSCORED, exploratory, post hoc with respect to PR2. Run 2026-12-19 on branch `g4-rca-review`, after the
predictions were committed (`X1_X3_PRESTATED.md`, commit `8bf24f6`). Script `x_checks.py` (unchanged since that
commit); inputs the committed tables `tables/turn_pose.csv` and `tables/turns.csv` only (56 turns: PR2 six tours 32,
D10 24). No record was opened, nothing under `pilot_r2/` was read, no simulation ran. One Python process, peak 31 MB.

Outputs: `results/x1_x3.json`, `tables/x3_large_turns.csv`, `tables/x_class_stats.csv`.

Part of X1 and X2 (pooled numbers) had already been computed by the review on the same data (see the pre-statement);
they reproduce exactly (R² 0.305 / 0.425 / 0.007, coefficient 0.488, half-turn corr 0.105, slope 0.748, sd ratio
0.811). The per-class and per-turn results below are new.

Small classes: correlation intervals are approximate Fisher-z 95 % intervals, computed after the run (not
pre-stated); they are wide, and turns are clustered within tours.

## X1: core rotation vs offset size |r0|, within each move type (`FACT`)

| Class (side, quarter type) | n | Mean core rotation | corr(core rot, \|r0\|) [95 % CI] | Strongest single component |
|---|---|---|---|---|
| +x prime | 11 | 1.03° | **0.94** [0.78, 0.98] | \|y0\| (pad normal) 0.96 [0.85, 0.99] |
| +x half | 5 | 0.95° | 0.72 [-0.44, 0.98] | \|z0\| 0.79 |
| +y quarter | 14 | 0.39° | 0.49 [-0.05, 0.81] | \|y0\| 0.55 |
| -y quarter | 5 | 0.81° | 0.74 [-0.40, 0.98] | \|x0\| 0.91 |
| **+y half** | 13 | 1.05° | **0.02** [-0.54, 0.56] | none above 0.24 |
| **-y half** | 6 | 1.22° | **-0.02** [-0.82, 0.80] | \|y0\| 0.85 (n = 6) |
| +x quarter, -y prime | 1 each | | | |

Pooled: class explains R² 0.31 of core rotation; class + |r0| 0.42 (coefficient 0.49° per degree); |r0| alone 0.11;
|z0| alone 0.007. Within all half turns corr 0.11 [-0.31, 0.49].

Against the pre-stated rows:
- H1 rows: coefficient ≥ 0.3 **holds** (0.49); half-turn corr ≥ 0.3 **fails** (0.11); corr ≥ 0.3 in every class
  **fails** (+y half 0.02, -y half -0.02).
- Hmc rows: coefficient about 0 **fails**; half-turn corr about 0 **holds**; ±y half-turn classes |corr| < 0.3
  **holds**.
- **Outcome (pre-stated rule): mixed.** Offset size tracks core rotation at +x (t2's class, strongly) and in quarter
  turns (weakly, small n); it does not track it in ±y half turns (t18's class).

## X2: persistence of the offset through a turn (`FACT`)

Pooled, z (A's approach axis): slope of z1 on z0 0.75, sd ratio 0.81, corr 0.92: **"partial re-seat" shape**, as
the review found (the pre-stated H1 row holds; it cannot exclude a drag toward a stop).

Per class, the component named in advance as the re-seated one (z at ±y, y at +x):

| Class | Component | Slope | sd ratio | Shape (pre-stated rule) |
|---|---|---|---|---|
| +x prime | y | -0.11 | 0.42 | partial re-seat |
| +x half | y | -0.21 | 0.87 | partial re-seat |
| +y half | z | 0.55 | 0.61 | partial re-seat |
| +y quarter | z | 0.78 | 0.78 | partial re-seat |
| -y half | z | 0.75 | 0.76 | partial re-seat |
| -y quarter | z | 0.85 | 0.86 | other (between partial and exact persistence) |

- Pre-stated H1 row "partial re-seat in every class": **fails** in one class of six (-y quarter, n = 5); holds in
  five.
- Descriptive, not pre-stated (`FACT`): at +x prime the pad-normal offset is not shrunk but **reset**: y0 ranged
  -1.35° to +0.19° (mean -0.62°), y1 ranged -0.08° to +0.71° (mean +0.20°), slope about 0. Core rotation there is
  roughly |y0| plus a small overshoot. t2 had the largest overshoot of the class (y1 = +0.71°).
- At +y half turns z partly re-seats (slope 0.55), yet core rotation does not track |r0| (X1). So in that class the
  size of the rotation is set mostly by something other than the offset being undone.

## X3: rotation axis vs direction back to square, the 7 turns > 1.5° (`FACT`)

| Turn | Class | Core rot | \|r0\| → \|r1\| (ratio) | cos(axis, -r0) | Along "back to square" | Perpendicular | Category |
|---|---|---|---|---|---|---|---|
| s28151 t18 (fail) | +y half | 2.19° | 1.58 → 1.55 (0.99) | 0.71 | 1.55° | 1.55° | neither (cos 0.006 above the Hmc band) |
| s28153 t2 (fail) | +x prime | 2.16° | 1.41 → 1.17 (0.83) | 0.87 | 1.87° | 1.07° | neither |
| s28151 t10 | +x prime | 1.56° | 1.50 → 1.08 (0.72) | 0.75 | 1.18° | 1.03° | neither |
| s28156 t10 | +x prime | 1.52° | 1.39 → 1.18 (0.85) | 0.67 | 1.02° | 1.13° | Hmc |
| s28155 t8 | +y half | 1.67° | 1.00 → 1.42 (1.42) | 0.53 | 0.90° | 1.42° | neither |
| D10 s28145 t12 | -y half | 1.82° | 1.37 → 1.36 (0.99) | 0.67 | 1.22° | 1.35° | Hmc |
| D10 s28146 t16 | +y half | 1.52° | 1.36 → 1.42 (1.04) | 0.52 | 0.79° | 1.30° | Hmc |

The small-angle axis (r1 - r0) gives the same cosines to 3 decimals.

- H1 (ratio ≤ 0.5 and cos ≥ 0.8): **0 of 7**. Hmc (ratio 0.75-1.25 and cos 0.3-0.7): 3 of 7. Neither: 4.
- **Outcome (pre-stated rule): mixed; H1's per-turn signature is absent in all 7.** No large turn ended closer than
  0.72 × its starting offset; every large turn had at least 1.0° of rotation perpendicular to "back to square".
- The two failures sit at the two ends: t2 is the most re-seat-like turn (cos 0.87, 1.87° along "back to square")
  but overshoots; t18 is an equal mix (1.55° along, 1.55° across).

## What X1-X3 change (`INFERENCE`)

1. In **+x prime turns** (t2's class) the inherited pad-normal offset is reset during the turn and core rotation is
   about its size plus an overshoot (X1 0.94-0.96, X2 slope about 0). Cause 1 is the better-supported explanation for
   t2, as the review said, but the excess beyond 2° came from the overshoot past square (+0.71°) and a +0.62° change
   about A's x axis, not from undoing the offset alone.
2. In **±y half turns** (t18's class) offset size does not predict core rotation (X1 0.02 / -0.02), and every large
   half turn had 1.3-1.6° of rotation across "back to square" (X3). This supports a move-type-specific rotation
   (Hmc) as at least an equal contributor in t18's class. With n = 13 and n = 6, a moderate offset effect is not
   excluded (CIs reach 0.56 and 0.80).
3. No large turn is a pure re-seat (X3: 0 of 7). A fix that only squares the cube before the turn would, on these
   records, remove the "along" part (0.8-1.9°) but not the "perpendicular" part (1.0-1.6°). For t18 the
   perpendicular part alone is 1.55°, below 2° but above G2's maximum (1.24°). This is an arithmetic decomposition of
   a rotation vector, not a replay result; X4 tests it.
4. Limits: post hoc, 56 turns clustered in 12 tours, small classes. These results rank hypotheses for the replays;
   they confirm none.
