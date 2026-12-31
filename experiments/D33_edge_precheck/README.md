# D33 — static pre-check of the D30 candidate edges (UNSCORED; kinematics only)

Written 2026-12-10. Code: `precheck.py` (single process; `mj_kinematics` / `mj_collision` / `mj_geomDistance`; **no
`mj_step`**, no tours, no `compile_batch`), `summ.py` (prints `results/summary_2026-12-10.txt` from `results/precheck.json`).
The script was written by a subagent that stalled before its run; the full run and this README are the main session's.
Run: WSL, `OMP_NUM_THREADS=1 python experiments/D33_edge_precheck/precheck.py --out experiments/D33_edge_precheck/results/precheck.json`
— 866 s wall, peak RSS 680 MB, exit 0. Inputs read-only: D28 compiled plans (109 files; 553 carry paths) and D28 tour
records; D28 `compile.Compiler` imported read-only.

What it checks: the D28 compiler's own per-step checks (transit ≥ 15 mm, receive line ≥ 0, carry ≥ 10 mm and step
< 0.5 rad, IK branch continuity, BRANCH_TOL 0.2 rad) for D30 ranks 1–4 from every distinct A posture the compiler has
actually reached at the start grasp; plus two checks the compiler does not make: handoff completion (approach, both
closed, giver retreat) and **robot/cube–stand distance** along each carry, with a copy of D22's static scene plus the
33 × 40 mm stand box from D18 `two_arm.build` (equal to D22's scene on all 46 shared cases, max diff 0.0 m).

## Results (FACT)

| Edge (D30 rank) | Compiler checks | Extra checks | vs validated counterpart | Verdict |
|---|---|---|---|---|
| 1 handoff B `c1:n+x:y+y` → A `p97:n-x:y+y` | transit OK from 6/8 start postures (score 17.3 mm, clear 12.3 mm); **2/8 postures: no transit path** | completion min 1.9 mm (arm–arm, straddle, both closed) | same as the run G2-start receive (completion 1.9 mm, transit 17.3 mm over 204 records) | PASS, posture-dependent |
| 2 handoff A `p97:n-y:y+z` → B `c1:n+x:y+y` | B receive line min 9.1 mm from 8/8 postures | completion min 14.0 mm | identical to the run mirror edge (9.1 mm, 119 records) | PASS |
| 3 reorient A `n-x:y+y` → `n-y:y+z` (120°) | carry clear 14.7 mm, max step 0.11 rad, 8/8 | stand: arm 35.2 mm, cube 11.1 mm | same as its run reverse (14.7 / 35.2 mm, 185 records) | PASS; **downstream MARGINAL**: from 3 of 4 postures it lands in, the next carries (`→ n+z:y-y`, `→ n-x:y+y`) fail the compiler's strict branch check ("carry does not end at the plan's grasp"; pass relaxed) |
| 4 reorient A `n+y:y+z` → `n-y:y+z` (180°) | clear 14.7 mm, 7/8 postures (1 no IK) | **stand: arm 22.0–22.1 mm**, cube 30.1 mm | edge 6 from the same postures: arm–stand **−4.4 mm (hull) / 1.2 mm (no hull)** | PASS; stand clearance ≈ 18× edge 6's |

> **Erratum 2026-12-11:** row 3's "strict branch check" is not an IK-branch check. The message "carry does not end at
> the plan's grasp" comes from the compiler's end-grasp match at `atol=1e-6` (`experiments/D28_g4_planner/compile.py:265-270`);
> the failing landing postures have IK residuals of 1.06e-6 to 1.43e-6 (D37 README, `3b0fbfa`), and at atol 1e-5 to
> 1e-3 all 10 such gate failures are gone (nine pass, one then fails on clearance; D38 README, `2a115b4`). Proposal 3
> below was corrected in `e8b3907`.

Calibration of the stand measure against simulation (every carry the D26/D28 tours executed):

| Carry edge | Static arm–stand (no hull) | Tour carries | Stand contact in sim |
|---|---|---|---|
| `n+y:y+z → n-x:y+y` (edge 6, excluded P-184) | 1.2 mm | 8 | **6** |
| `n-x:y+y → n+y:y+z` (greedy rank 8, **allowed**) | 1.2 mm (0.9 mm on one compiled path) | 11 | 0 |
| `n-y:y+z → n-x:y+y` | 35.2 mm | 18 | 0 |
| `n-y:y+z → n+z:y-y` | 31.8 mm | 7 | 0 |
| `n-x:y+y → n+z:y-y` | 53.4–53.8 mm | 5 | 0 |

A's gripper deviates up to 1.99 mm from its planned path during the carry (p95 ≤ 1.10 mm).

## Interpretation (INFERENCE)

- The static stand check separates the edges into ≥ 22 mm (no contact in any run) and ≈ 1 mm (edge 6 and its
  reverse). At ≈ 1 mm, the 1–2 mm tracking deviation decides contact, so static clearance alone does not predict which
  of the two touches (edge 6: 6/8; its reverse: 0/11). The contact side is the inner knuckle/finger for both.
- **The allowed set contains a carry with the same 1.2 mm stand margin as excluded edge 6**: `n-x:y+y → n+y:y+z`
  (greedy rank 8, P-184 (1)). It has not touched in 11 runs (Wilson 95 % upper bound ≈ 26 %), but its margin is below
  the arm's measured tracking deviation. **The D10 pilot plans use it 3 times** (`seq_528146` ×2, `seq_528147` ×1).
  - *Erratum 2026-12-11:* "1.2 mm" is this check's figure. D35 (`7528df2`, README §2), over all 264 compiled plans
    including `pilot_d10`, gives **0.9-1.2 mm** over the edge's 13 compiled paths. The pilot's three rank-8 carries
    are on left-knuckle paths never simulated before: 0.87 mm (`seq_528146` op 12, `seq_528147` op 4) and 1.22 mm
    (`seq_528146` op 4). The 0/11 above was observed on one right-knuckle path only.
- Rank 4 is not edge 6's problem: 22 mm vs 1.2 mm from the same start postures.

## PROPOSAL (not approved)

1. **Before the D10 pilot (user decision):** either (a) run the pilot as compiled and watch the 3 rank-8 carries'
   `robot_stand` counts (they are recorded), or (b) exclude rank 8 like edge 6 and recompile `seq_528146/528147`
   — which changes the pilot's frozen plans and needs a new trials commit. Recommended: (a) — the pilot is unscored
   and is the cheapest way to get 3 more observations; decide the G4 allowed set after it.
   *Erratum 2026-12-11:* no rank-8 decision was made before the pilot. The first D10 start (`4c8a818`) and its
   restart from scratch (`b93cef0`) run the plans as compiled, i.e. option (a) by default, not by decision
   (`experiments/E9_scored_g4/pilot_d10/trials.json` unchanged since `734e6ad`). P-186 (`5f61d85`) leaves the
   rank-8 carry open, and D35 (`7528df2`) treats it as a post-pilot decision.
2. Add a static stand-clearance gate (e.g. ≥ 10 mm, no hull) to carry compilation for G4/G6, which would exclude
   rank 8 and edge 6 and keep everything else run so far.
3. D30 validation order: rank 2 (identical margins to a run edge) → rank 3 (its downstream failures are the
   compiler's 1e-6 end-grasp tolerance, not IK branches — corrected 2026-12-11 by D37/D38; an end atol of 1e-4
   removes them) → rank 1 (restrict to the 6 start postures with a transit) → rank 4.
   Seeds to be assigned by the user.

## Limits

**Correction, 2026-12-24:** this page calls the compiled plans "committed". That was wrong when it was written. Of the 109 plans used here only 9 were in the repository then; the 100 of `batch` were git-ignored.
All of them are committed since 2026-12-24 (`31e0c94c`, `19031bcd`, branch `g7-repro-guide`). The results did not change. See `docs/REPRODUCE.md` §7.3.

Static geometry only: no dynamics, contact or controller tracking; hull vs mesh distances differ by up to 5.6 mm
(edge 6); start postures limited to those in committed compiled plans; the stand box comes from `two_arm.build`
dimensions; the downstream check covers one step.
