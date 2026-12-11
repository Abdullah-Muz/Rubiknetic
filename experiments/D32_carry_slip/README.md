# D32: the core's displacement in arm A's grip during carries (offline, records only; UNSCORED; no gate)

**Question** (from D31 finding 5): during every carry (reorient: C1_park / C2_carry / C3_unpark, A moves the cube while
B is parked) the core moves 1.00-1.83 mm in A's gripper frame. What is it, is it gravity acting on compliant pads, does
it matter downstream, and what should the G4 pre-registration do with it?

- `carry_slip.py`: reads committed records only (tour JSON, `trace_*.npz` opened one at a time, compiled plans) and the
  robot MJCF **as text** (numpy forward kinematics of arm A to `xarm_gripper_base_link`). No MuJoCo import, no model
  build, no physics step. The only repository code it runs is `D31_rl_qualification/ledger.py`, imported read-only to
  obtain D31's deduplicated rate set and its values. Peak RSS 90 MB; about 3.5 min (WSL, 1 thread).
- `results/carry_slip_2026-12-10.json`: every number below, per carry (`carries`), with the summaries.
- Reproduce (WSL, repo root): `python -B experiments/D32_carry_slip/carry_slip.py --out experiments/D32_carry_slip/results/carry_slip_2026-12-10.json`

Records: all D26 tour folders with a carry (roles as D31's catalog: rate, defect), D28 `seq_dev` (`c3` rate; `regress`,
`s4_regress`, `p184/regress` reruns; `faults`, `faultpilot`, `p184_v1`, `p184/faults` fault) and **`seq_dev/p185`**
(not read by D31; the only records with `phase_end_core_pose`). 81 carries in all; the "all" set below is the 68
complete carries before any injected fault in non-defect records (40 after dropping reruns of the same seed, hold and
plan carry).

## 1. Method

- **Displacement.** `p_A(t)` = trace columns 7-9 (core in A's gripper-base frame, mm, every 5 ms). D31 metric = max over
  the carry's phases of `|p_A(t) - p_A(first sample of C1_park)|`, as `ledger.py` `Trace.max_disp_mm`. Also: the vector
  at the end of the carry, per phase, during the 6 s motion and the 1 s hold of C2, and afterwards.
- **Gravity in A's frame.** `seq_tour.carry` / `tour.carry` command A's joints along the plan's waypoints
  (`move_A`: CARRY_T = 6 s split evenly over the segments, cosine profile per segment, then 1.0 s hold). The commanded
  path is rebuilt from the plan (`ops[].plan.chosen.waypoints`; D26: `results/tour_plan.json` `carry[0]`). `R_g(t)` =
  numpy FK of the commanded joints, delayed by a fitted constant tracking lag; `g_A = R_g^T (0,0,-1)`.
- **Checks of that reconstruction** (`FACT`, rate set n = 23):
  - FK of the first waypoint vs the trace's gripper position at the end of C1: 0.23-2.26 mm.
  - Fitted lag: 0.10-0.11 s. Worst position error during the motion: 2.1-3.5 mm with the lag, 6.4-9.6 mm without.
    End of the hold: 0.59-1.27 mm.
  - **Independent check of the orientation.** While A holds alone, the fingertip normal-force difference must balance
    gravity along the pad normal: `F_A1 - F_A2 = s * g_A,y`, with `|s|` the cube's weight. Fitted `s` = 0.87-0.94 N
    (median 0.915 N; all 68: 0.76-0.94 N), r >= 0.993. The model's weight is 0.884 N (`ASSUMPTION`: 26 x 3.4 g cubies
    (`M1Params.cubie_mass`) + 1.7 g core (`two_arm.build`)). The sign is the same in every carry, including carries
    whose grasp is rolled 180°, so the reconstructed frame resolves the roll correctly.
- **Rotation.** `phase_end_core_pose[...]["A"]["R"]` (P-185 records only, 4 carries): rotation of the core in A's frame
  from the end of the phase before C1 to the end of the carry.
- **Consequences.** Read from the same records: `handoff_logs` (B target offset, fuse update), `online_decisions` (A2
  aperture vs band), the next handoff's pose change in B's frame (trace, H2 end to H6 end), the stage log's estimate
  error, and `turn_logs` raw values of the next turn.

## 2. Results (`FACT`, `results/carry_slip_2026-12-10.json`)

### 2.1 D31 reproduced
23 of 23 of the ledger's carries are matched exactly (identical floats). 0.998-1.826 mm, 22 above 1.0 mm. D26_pilot
0.998-1.024 (8), D26_dev 1.003-1.028 (6), D28_dev 1.051-1.826 (9). Every D26 carry is the **same** carry: one plan,
`COAX-p97:n-y:y+z -> n+z:y-y`, 180°. That is why D26 is so uniform. The D28 nine cover 5 distinct reorient edges (from -> to grasp; 120° and 180°); all 68 carries cover 5 edges.
The largest of all 68 is 1.849 mm (28143 TF5, carry 2, before its fault).

### 2.2 When it happens: only while A moves, and it stays
| Part of the carry (rate set, n = 23) | Displacement |
|---|---|
| C1_park (A static, B lifts away) | 0.0006-0.0068 mm |
| C2, the 6 s motion | 0.75-1.82 mm (median 0.77) |
| C2, the 1 s hold after it | 0.017-0.109 mm (the tail of a 0.1 s tracking lag) |
| C3_unpark (A static; 1 carry) | 0.001 mm |
| After the carry, A alone, until B's fingertip touches (22) | 0.001-0.043 mm |
| After the carry until A's release, incl. B's grasp and the re-centre (22, allowed edges) | 0.03-0.29 mm |

- End-of-carry displacement: 0.77-1.83 mm. The D31 maximum exceeds it by up to 0.26 mm. This happens in D26, where the
  path passes through a larger x excursion that partly comes back before the motion ends.
- **Permanent within the holding segment, not reversible.** Nothing comes back in static holds or at unpark. A carry
  that follows a carry adds to it: in 28128, carries 4 and 5 give 2.71 mm in one A-holding segment (net 2.69 mm), the
  only segment above G2's 2 mm trial total. Segment maxima are otherwise 0.98-1.43 mm (22 segments).
- The carry's displacement is gone only when the cube changes holder: A releases at the next handoff and re-grasps at
  the one after it.

### 2.3 Direction
- Components at the end of the carry (in A's frame):
  - z (approach axis, out towards the fingertips): 0.55-1.28 mm;
  - x (in the pad plane): 0.08-1.30 mm;
  - y (pad normal): <= 0.19 mm.
- **z is positive in every carry: 23/23, and 68/68 in all records.** It grows roughly linearly in time during the motion:
  0.08-0.21 mm/s, linear-in-time R² median 0.80.
- **Gravity turns by exactly 90° in A's frame in every recorded carry.** The start and end directions are always grasp
  axes: ±x, -y, ±y, +z.

### 2.4 The gravity-compliance hypothesis: not supported by these records
1. **Sign against gravity.**
   - The work of gravity on the in-frame displacement, `W = Σ Δp · g_A`, is **negative in 22 of 23** rate carries and
     in 67 of 68 overall (median -0.13 mm, minimum -0.92 mm). Net over each carry, the core moves *against* gravity in
     A's frame.
   - A passive quasi-static response to a turning gravity vector gives W ≈ 0 (elastic tracking) or W > 0 (dissipative
     settling), never a consistent W < 0. Examples:
     - 28128 carry 6: x grows +1.27 mm while gravity points along -x.
     - 28128 carries 1 and 4: z grows +1.05 / +1.06 mm while `g_A,z` is <= 0 throughout (gravity presses the cube
       towards the palm).
2. **Fits across carries.**
   - Elastic model `Δp_xz = c Δg_xz`: R² 0.18 on the rate set, 0.03 on D28 alone, 0.03 on the 40 unique carries.
   - End-load model: R² 0.12.
   - Creep model (`Δp ∝ ∫ g dt`): R² 0.00.
   - The D26 carries fit better only because they are 14 repeats of one motion.
   - Within carries, the time-resolved correlation of x with `g - g0` is +0.76 on the rate set (D26-dominated) but
     **-0.77 on D28**.
3. **Magnitude.** The weight is 0.88 N. The grip is 39.5-41.2 N summed over the two fingertips during C2 (A's driver angle changes <= 0.0008 rad), so
   the Coulomb capacity is about 32 N at mu = 0.8. Gross Coulomb slip under gravity alone is not possible.
   - Pad-normal compliance (`ASSUMPTION`): about 50 N/mm per finger, from `pen_pad` 0.37-0.42 mm at about 20 N per
     finger in these phases, taken as linear. This predicts only about 0.01 mm of y shift per unit change of `g_A,y`.
     Observed |y| is up to 0.19 mm.
   - In the model there is no tangential spring at a contact to load. MuJoCo documentation (`FACT`, accessed
     2026-12-10, https://mujoco.readthedocs.io/en/stable/modeling.html): friction dimensions have `r ≡ 0`; "the
     stiffness k is always 0"; the dynamics are "first-order (exponential decay of constraint velocity, no spring)".
   - The model uses elliptic cones, impratio 10, noslip_iterations 10 (`two_arm.build`, `E7.NOSLIP`, P-73), and
     fingertip solref (0.01, 1) (`E8_scored_g2/trials.DEFAULTS` `tip_solref`; P-105).
   - `ASSUMPTION`: the tour harnesses inherit these defaults. Not traced line by line.

### 2.5 What the motion is, mechanically (`FACT` from the model structure, `INFERENCE` where marked)
- **Not core-cubie play.** Every non-centre cubie hangs on a ball joint at the core centre (`m1_model.py` docstring;
  M7: `radial_preload = 0`, so no radial slide). The core's position therefore *is* the shell's position, with no
  translational freedom. Internal clearance (0.05 mm gaps) allows at most hundredths of a millimetre through cubie
  rotation. Millimetre core translation is a motion of the whole cube relative to the gripper base.
- **x happens at the pad-cubie contact.**
  - Every finger joint of the gripper (driver, follower, inner knuckle) is a hinge about the gripper x axis, with body
    offsets in y and z only (MJCF). A fingertip therefore cannot move along x relative to the gripper base.
  - The P-185 records show the cube *translating*, not pivoting: 0.79-1.24 mm with 0.12-0.53° of rotation. Turning
    0.25° about the pad normal at the roughly 13 mm offset between pad centre and core (`ASSUMPTION` from P-04's
    placement) moves the core about 0.06 mm. Observed |x| is 0.10-0.85 mm in those carries.
  - So the x component is the cube sliding on the pads (`INFERENCE`, strong).
- **z: undetermined between pad sliding and finger-linkage deflection.** The four-bar closure is a soft equality
  (solref 0.005), and follower angles are not in the records. The steady, outward z growth in every carry is more
  consistent with one sliding mechanism than with an elastic linkage under a load that changes sign. That is
  `INFERENCE`, not shown.
- **Driver: not identified.** The work sign rules out gravity as the sole driver. The energy has to come from the
  actuated system: the moving arm, or the 40 N squeeze on a pad/cube geometry that is not exactly parallel, released
  by soft-contact creep or ratcheting while the stop-go waypoint motion moves the cube. The commanded speed varies
  between waypoints (36 cosine segments in 6 s). These are **hypotheses, not tested here**. The records cannot separate
  them: contact positions, tangential contact forces, finger joint angles and solver slip are not recorded.
- `PROPOSAL`, a small falsifiable simulation for the user to authorise (not run here): one recorded carry pose, replayed
  - with A static and the gravity vector rotated along the same path (gravity alone);
  - with the arm moving and gravity zero (motion alone);
  - with CARRY_T doubled;
  - with rigid pads (G2-6's `rigid_pads`, tip_solref 0.001).

### 2.6 Consequences downstream
- **Turns: no carry displacement reaches a turn grasp directly.** In every recorded tour a carry is followed by
  b_receive then a_receive (2 handoffs) before the next turn (17 of 17 turns that follow a carry), so A re-grasps the
  cube between the carry and the turn.
- **The robot's estimate.** The stage log's estimate error after the carry follows the displacement (Spearman 0.51,
  n = 19). The estimate is A's nominal in-grip point, so this is expected. B's receive absorbs it:
  - B target offsets are <= 0.64 mm (norm);
  - the fuse updates A's in-grip estimate at the next handoffs (up to 2.34 mm, 28126; 2.02 mm at 28128 handoff 7 after carries 4+5);
  - A2 first-attempt success in 23/23, margin to the aperture band 0.42-0.68 mm;
  - the handoff's pose change relative to B is 0.010-0.116 mm.
  - Within D28 (n = 9) and within D26 (n = 14), carry size is not related to the A2 margin (Spearman -0.22 / +0.03) or
    to the fuse update (0.00).
- **The largest turn core rotations.**
  - The allowed-set maximum, 1.389° (28128 t10, B2), follows carry 6 (1.29 mm).
  - The edge-5 turns (1.975° on 28129 t4, after carry 1 at 1.24 mm; **1.973° on 28129 t2, after no carry**) show that
    large rotations occur without a preceding carry.
  - Within D28, carry size vs next-turn core rotation: Spearman 0.58 on n = 9, with 2 handoffs in between and one record
    contributing 6 points. D28 turns after a carry: 0.26-1.98° (median 0.60, n = 8). Not after a carry: 0.17-1.97°
    (median 0.33, n = 4).
  - The data do **not** establish a link. The sample is too small to exclude one.

### 2.7 What the data establish and do not
- Established:
  - the D31 numbers;
  - accrual only during A's motion, at a near-constant rate;
  - persistence until A releases, and accumulation over consecutive carries;
  - z (outward) positive in every carry; y small;
  - net motion against gravity in 67/68 carries;
  - x is contact sliding, not linkage, and not core play;
  - no failure or retry downstream in any recorded rate tour.
- Not established:
  - the physical driver;
  - whether z is pad sliding or linkage deflection;
  - whether it scales with carry duration, speed or angle (every carry is 6 s; gravity always turns 90°);
  - behaviour on carries outside the 5 recorded reorient edges;
  - any link to turn core rotation.
- Rotation data exist for 4 carries only (P-185).

## 3. G4 pre-registration (`PROPOSAL`; the draft is not edited)

Evidence basis for any number: 23 rate carries (D31 set; 14 are repeats of one D26 carry), 40 unique complete carries
with fault-free prefixes. Maxima:
- 1.826 mm D31 metric (rate), 1.849 mm (all);
- end-of-carry per axis: |x| 1.35, |y| 0.19, |z| 1.28 mm;
- holding segment 2.71 mm (two consecutive carries).

The D10 pilot's compiled plans hold 28 carries on edges partly not yet run (D31 §6).

**Option A: report only (keep the 3c rule as the reorient criterion).**
- Report per carry: the D31 metric, the end vector in A's frame, rotation (P-185 field), and the holding-segment total
  (D8 already reports segment totals).
- Pros:
  - no criterion without a consequence;
  - no threshold fitted to 9 distinct D28 carries;
  - downstream checks already catch the outcomes that matter: handoff pose vs receiver, A2/I1, per-move turn checks,
    final state.
- Cons:
  - a grasp that is actually losing the cube during a carry is judged only indirectly: by the next handoff's checks,
    or by an unsupported step or drop.

**Option B: carry-specific limit = observed maximum x (1 + margin).**
- For example 1.85 mm x 1.35 ≈ 2.5 mm per carry, and 2.71 x 1.35 ≈ 3.7 mm per holding segment.
- Pros: a judged bound; it would flag a carry far outside what has been seen.
- Cons:
  - the basis is thin (5 reorient edges) and the mechanism is unexplained;
  - G4's 117 or so reorients include edges never run, so false failures are plausible;
  - the margin is arbitrary;
  - it judges a quantity with no shown consequence;
  - per segment, it would also fail the 2.69 mm net segment of a clean tour unless the segment limit is set above it.

**Option C: stability (no-ongoing-slip) criterion plus report.**
- Judge only what would indicate a grasp that keeps slipping: displacement while A holds still after the carry, from
  the end of C2_carry to the first fingertip contact by B. FAIL if > 0.10 mm.
  - Observed: 0.001-0.043 mm in all 22 rate carries with that window, and in all 40 non-fault complete carries
    (`decomposition.all_complete_prefault`). Fault records are excluded: TF5's injected fault acts right after the carry.
  - Also the C1_park static window: observed <= 0.008 mm.
- Everything else as Option A.
- Pros:
  - targets the failure mode (a cube that is sliding out);
  - the bound sits about 2x above the largest static value and far below the motion values;
  - independent of the carry's path, so new edges do not change it.
- Cons:
  - new code in `criteria.py` and the independent scripts, to be checked on all clean records before the freeze
    (D8's rule);
  - it does not bound the displacement during the motion itself.

**Recommendation: Option A, with Option C's static-window value reported as a pre-registered RCA trigger (not a
pass/fail criterion) at > 0.10 mm.**
- Judge C only if the user wants a judged carry-grip criterion and the code is in place and checked before the freeze.
- Reject B: it fits a limit to a mechanism not yet explained, on too few distinct carries.
- Before the scored run, it is worth running the four-arm replay in §2.5 (user authorisation needed) to identify the
  driver.
- State in §12 (limitations) that the cube slides about 1-2 mm in A's grip per carry, accumulating over consecutive
  carries, in this simulation's contact model.

## 4. Limits
- The orientation is reconstructed from commanded joints with a fitted constant lag. The worst position mismatch during
  the motion is 3.5 mm at a radius of about 175 mm (about 1°). End states are exact to the plan.
- Correlations are on small, dependent samples: D26 is one carry repeated; D28's nine come from 2 records.
- No contact-level data (positions, tangential forces, solver slip) exist in the records. The mechanism statements
  marked `INFERENCE` cannot be checked offline.
- P-185 records were being written by the running chain on 2026-12-10. They were read as found; files in flight could
  change.
- Unscored throughout. No gate, no decision.
