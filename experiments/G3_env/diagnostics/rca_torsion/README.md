# Pad torsional-friction sensitivity (P-166 (2); UNSCORED; no new seeds; 2026-12-02)

**Question.** The P-97 fingertip pads use friction (0.8, **0.005**, 0.0001). 0.005 m is MuJoCo's default torsional
coefficient and was never calibrated. The G3 RCA said the cube pivots about arm A's pad normal. Do outcomes move if
this value is raised to the patch estimate of 0.009 m?

**Method.**
- `torsion_run.py` wraps `hold.robot_spec` (read-only; nothing frozen is edited). It sets `friction[1]` on all 4
  fingertip geoms (2 per arm). The fingertips have priority 1, so their friction governs pad–cube contacts.
- Each run logs the patch it applied (`*.patch.json`).
- **Runs at 0.009 m (14):**
  - the 4 RCA probe runs (`../rca_dist/`; B1c under arm-A pushes);
  - B0's 5 failures on S: 50502, 50513, 50515, 50518, 50534;
  - B1c on the same 5 seeds (`fresh_run.py --mode full`).
- **Runs at 0.005 m (2):** an unchanged-value check on one probe run and one B0 run.
- `analyze_torsion.py` compares each run with its committed record and writes `torsion_summary.json`.

## Result (`FACT`)

- **Unchanged-value check:** both runs at 0.005 m are identical to their records in every per-move field.
- **At 0.009 m, no verdict changes (0 of 14):**
  - All 5 B0 failures still fail, and all 5 B1c passes still pass.
  - The 2 failing probes still fail, and the 2 passing probes still pass.

| Run | Verdict | Max per-move core rotation, 0.005 → 0.009 m |
|---|---|---|
| B0 50502 / 50513 / 50515 / 50518 / 50534 | fail → fail | 2.35→2.17, 2.27→2.18, 4.22→3.79, 1.49→1.54\*, 2.01→2.05 |
| B1c same seeds | pass → pass | 0.63→0.64, 0.25→0.29, 0.30→0.31, 0.29→0.31, 0.65→0.61 |
| probe dist80 50701 / 50712 | fail → fail | 3.13→2.79, 2.80→2.39 |
| probe dist40 50701 / dist80 50715 | pass → pass | 0.89→0.96, 0.66→0.74 |

\* 50518 fails on total core rotation, not on a single move.

- In the failing runs, the largest core rotation falls by up to 15 % (one rises 2 %). In the passing runs it
  changes by −6 % to +16 %.

## Contact geometry (`FACT`, `count_contacts.py`, `contacts_dist40_50701.json`)

- During the pinch, each arm-A pad touches **6 cubies at 24 contact points** (condim 4). The points span the pad's
  full 30 mm width and about 26 mm of height.
- The force-weighted lever arm about the contact centre is **12.6–14.0 mm**, with about 18 N of normal force per pad.

## What this means (`INFERENCE`)

**Correction to the RCA.** The G3 RCA (`../../G3_RCA_AND_PRACTICE_REVIEW.md` §2) and P-166 say that rotation about
the pad normal is resisted "only by torsional friction". **That is wrong for this model.** The main resistance is
in-plane friction at 24 spread-out contact points.

Rough capacity per pad, for rotation about its normal:

| Part | Calculation | Capacity |
|---|---|---|
| In-plane friction at the spread points | μ·N·r̄ ≈ 0.8 × 18 N × 13.5 mm | ≈ 0.19 N·m |
| Per-point torsional term at 0.005 m | 0.005 m × 18 N | ≈ 0.09 N·m |
| **Total** | | **≈ 0.28 N·m** |
| Total at 0.009 m | | ≈ 0.36 N·m (+29 %) |

- That fits the modest rotation changes measured above.
- **The pivoting mechanism is unchanged:** closed-chain internal force rotates the cube about arm A's pad normal.
  What changes is what resists it.

**Direction of model error.**
- A real flat pad on a flat face resists twisting only through in-plane friction spread over the patch, about
  μ·N·r̄ with r̄ ≈ 11.5 mm, or about 0.17 N·m.
- The model represents that already through its spread contact points, then adds the per-point torsional term on top.
- So the model probably **over-states** the pinch's twist resistance, by up to about 1.5×. It does not under-state it.
- Raising the value to 0.009 m was therefore the less physical direction. A torsion of 0 is the physically motivated
  bracket.

**For G4.**
- The parameter's effect looks smooth and modest. It made no verdict change on these 14 runs.
- But G2's limits sit at 2°, and many failures are only a few tenths over. A 10–15 % shift in rotation is enough to
  move failure rates near the limit: for example, the 57 N failures at 2.09° and 2.18°.
- Twist resistance in the arm-A pinch is therefore a sensitivity to bracket. This is not a hard calibration blocker.
- The likely error direction is that the model is optimistic about the grip's twist resistance.
