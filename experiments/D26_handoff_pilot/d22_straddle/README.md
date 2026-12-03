# D22 straddle recheck (P-168 D-2, P-169 (4); UNSCORED, kinematics only; 2026-12-03)

**Question.** In FIXED, arm B holds the whole cube during handoffs by a C1 grasp. The B blocks test the **straddle**
hold: B's C1 pads 25 mm inside the U face (G2-7 `two_layer` depth, `insertion_u` 0.025), not 14 mm (one layer).
Does that deeper grasp still clear arm A's next grasps on the D22 tours?

**Method.**
- `straddle_recheck.py` reruns D22's `reach.py`, `graph.py`, `matrix.py` and `clearance.py` (imported read-only;
  D22's code, seeds and layout unchanged; outputs in `results/`, D22's results untouched).
- It changes one thing: `reach.TIP["c1"]["depth"]` from 14 to 25 mm.
- Log: `straddle_recheck.log`, about 10 min.

**The full rerun's graph is not the answer** (`FACT`). The depth applies to every C1 grasp, including B's turning grasp.
- At 25 mm every turn check fails (0/256; D22 at 14 mm: all its tours turn). That is G2-7's negative case: a straddling
  turner clamps two layers.
- So the rerun graph has no turn edges and no tours (`results/graph.json`, `matrix.json`).
- In the straddle scheme, B turns at 14 mm and holds by the straddle only during handoffs.

**The relevant check.** `tour_pairs.py` takes every handoff of D22's FIXED tours (baseline `graph.json`). It looks each
one up in the straddle rerun's handoff checks, where B's holding and receiving grasp is at 25 mm (static IK +
collision at the receiver's approach pose and with both grippers closed). Output: `results/tour_pairs.json`.

## Result (`FACT`)

| | 14 mm (D22) | 25 mm (straddle) |
|---|---|---|
| FIXED handoff pairs passing (all) | 2144 / 3952 | 1904 / 3952 (deeper pads overlap more of A's footprints) |
| Handoffs of the FIXED-coax tour (10) | 10 / 10 | **10 / 10** |
| Handoffs of the FIXED-all tour (10) | 10 / 10 | **10 / 10** |
| Clearance at the receiver's approach | ≥ 10 mm | 9.8–19.1 mm |
| Clearance with both grippers closed | ≥ 10 mm | 14.7 mm, except **2.0 mm** on two pairs |
| Arm joint margins (holder / receiver) | 19.7–82.4° | 25.0–82.4° (B's margins rise by 5–6°) |

The baseline shows "≥ 10 mm" because D22's search stops at the first posture with 10 mm.

**The two 2.0 mm pairs:**
1. A `COAX-p97:n-x:y+y` → B `COAX-c1:n+x:y+y`. This is the G2 grasp pair, the handoff of the D26 pilot.
2. B `COAX-c1:n+x:y+y` → A `SIDE-p97:n-x:x+z:e-z` (FIXED-all tour only).

`INFERENCE` (geometry):
- In pair 1, both grippers' pads sit on the same two cube faces, coaxially. A's P-97 pads reach 30 mm in from D, and
  B's straddle pads 25 mm in from U.
- That leaves 56.95 − 30 − 25 = 1.95 mm between the pad tips, the 2.0 mm found.
- G2 ran exactly this pair at 25 mm in its `two_layer` cases (P3/P4, dynamics) without a reported pad–pad contact. G2's
  `collision` case needed 34 mm.

## Conclusion
- The straddle does not collide with arm A's next grasps on the D22 tours, so the B blocks stay in the pilot (P-169 (4)).
- **Watch item for the B blocks:** 2 mm axial gap between A's and B's pad tips at the pilot's grasp pair.
  - Comparable to B's axial tracking error and to the drift found in slice 3.
  - Any pad–pad contact in the pilot is a judged contact (audit), and the A4/A5 signals may see it.
- Kinematics only: no forces, no hold quality. The B blocks test those.
