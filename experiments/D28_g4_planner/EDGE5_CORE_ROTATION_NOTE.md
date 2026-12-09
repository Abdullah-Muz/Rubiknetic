# Edge 5: core rotation at 98.7 % of G2's per-move limit (G4 step 3c follow-up; records only; UNSCORED)

Date 2026-12-08. Input for pre-registration decision D1 (`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` §9).
No simulation was run for this note. No existing file was changed.
Script: `edge5_core_rot.py` (numpy only, about 1 min). Output: `results/edge5/edge5_core_rot.json`, which holds every
number below.

Edge 5 = `['turn', 'COAX-p97:n-y:y+z', 'COAX-c1:n+y:y+x', '3']`. Arm A holds, entering from -y with its pads on the
cube's top and bottom faces. Arm B turns the +y layer, and `3` means a prime turn. On 3c tour 28129 (straddle) its two
runs gave core rotation 1.973° (R', t2) and 1.975° (B', t4). The limit is `CORE_ROT_MOVE_DEG` = 2.0°.

## 1. Data and method (`FACT`)
- **Turns used: 50.**
  - 38 clean D26 turns: `turn_dev3` (only t6 is logged), `turn_dev4` and `turn_pilot`.
  - 12 turns from the 3c tours.
  - The `regress/` and `s4_regress/` reruns repeat 9 turns. Their move records are identical (`duplicates_excluded`),
    so they were dropped. The simulation is deterministic, so a rerun is not a second sample.
  - `turn_dev1` was left out: it used older code, and its two straddle D turns failed the oracle.
- **A's grasp and posture for each turn:**
  - D26: from `D26_handoff_pilot/results/tour_plan.json` transits, using the turn order in `turn_plan.py`'s docstring.
  - 3c: from the compiled plans (`results/compiled/dev/seq_178000.json` and `seq_178046.json`), taking the `q_grasp`
    of each turn's preceding `a_receive`.
  - Posture labels in the JSON: `n-y:y+z#1` is q = [-1.01, 0.87, 0.62, 1.46, 0.85, 1.63, 2.38], D26 transit 1.
    `#2` is D26's F posture. `#3` is #2 with J7 turned by π (28129 t8). `n-x:y+y#2` is G2's start posture.
    `n-x:y+y#1` is the posture after a carry.
- **What `core_rot_deg` measures** (`two_arm.py` `move()` and `rel()`):
  - It is |rotvec(R1·R0ᵀ)| of the core in arm A's **gripper-base** frame.
  - The window runs from the start of `move()`, before B's settle and grasp, to the end of B's roll-back.
  - Arm A's arm compliance is therefore excluded. Contact compliance and slip in A's pads are included.
- **What the records do not contain.** The trace (`handoff.py`, 28 columns every 5 ms) stores the core position in
  A's frame (columns 7-9) but **no core orientation**. So the rotation axis and the time course of the rotation cannot
  be recovered from the records.
- **Indirect evidence used instead:**
  - The core-centre displacement in A's frame over each part of `move()`: settle, grip, roll, hold/open, roll-back.
    The parts are found from B's aperture signal.
  - B's wrist F/T, tared at B's open approach pose: `f` in the world frame, `tau` in the sensor frame.
  - A's pad normal forces (trace columns 3-4) and `drive_impulse_Nms`.

## 2. Top 10 turns by core rotation (`FACT`; all 50 passed the oracle and every G2 per-move check)

| # | Source | Seed, hold | Tag | Move | Side | A grasp, posture | Core rot (°) | Slip (mm) | F/T τz max (N·m) | Tool torque on layer (N·m) | Turn error (°) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 3c | 28129 straddle | t4 | B' (**edge 5**) | +y | n-y:y+z #1 | **1.975** | 0.215 | 0.402 | 0.375 | +0.305 |
| 2 | 3c | 28129 straddle | t2 | R' (**edge 5**) | +y | n-y:y+z #1 | **1.973** | 0.247 | 0.339 | 0.379 | -0.107 |
| 3 | 3c | 28128 c1 | t10 | B2 | +x | n-x:y+y #1 | 1.389 | 0.258 | 0.120 | 0.210 | +0.136 |
| 4 | 3c | 28129 straddle | t6 | D2 | -y | n+y:y+z #2 | 1.152 | 0.085 | 0.137 | 0.141 | -0.135 |
| 5 | turn_dev4 | 29889 straddle | t2 | L | -y | n+y:y+z #1 | 1.115 | 0.111 | 0.280 | 0.264 | -0.210 |
| 6 | turn_dev4 | 29899 c1 | t4 | R | +y | n-y:y+z #1 | 0.859 | 0.165 | 0.434 | 0.435 | +0.275 |
| 7 | 3c | 28128 c1 | t8 | R2 | +x | n-x:y+y #1 | 0.846 | 0.130 | 0.116 | 0.109 | +0.323 |
| 8 | turn_pilot | 28126 c1 | t8 | B | -y | n+y:y+z #2 | 0.827 | 0.136 | 0.151 | 0.141 | +0.019 |
| 9 | turn_dev3 | 29889 straddle | t6 | D | +x | n-x:y+y #1 | 0.821 | 0.151 | 0.152 | 0.113 | +0.122 |
| 10 | turn_dev4 | 29899 c1 | t2 | L | -y | n+y:y+z #1 | 0.796 | 0.248 | 0.216 | 0.196 | -0.091 |

### Matched set: same A posture (n-y:y+z #1) and same B turn grasp and posture (c1:n+y:y+x, same `q_grasp`)

| Turns | q (direction) | n | Core rot (°) | Drive impulse per quarter (N·m·s) | Mean \|τz\| in roll (N·m) | Core displacement: total / grip window / roll window (mm) |
|---|---|---|---|---|---|---|
| D26 R (t4, 6 tours), 28128 D | 1 (non-prime) | 7 | 0.29-0.86 (mean 0.63) | 0.085-0.131 | 0.091-0.141 | 0.10-0.26 / 0.03-0.14 / 0.08-0.14 |
| 28128 R2 | 2 (non-prime direction, 180°) | 1 | 0.334 | 0.110 | 0.123 | 0.16 / 0.04 / 0.16 |
| **Edge 5** (28129 R', B') | **3 (prime)** | 2 | **1.973, 1.975** | **0.161, 0.174** | **0.158, 0.168** | 0.25, 0.22 / 0.21, 0.19 / 0.02, 0.09 |

- A's pad forces before B's grasp: 19.4-19.5 / 20.3-20.4 N in all 10 turns. Minimum during the roll: 15.7-18.2 N.
- B's world force during the roll:
  - The axial push into the cube (-y) is similar in all turns: 3.4-5.2 N.
  - The lateral force along x changes sign with direction: +1.2 and +1.9 N on edge 5, -1.2 to -6.5 N on non-prime
    turns.

## 3. Findings
1. `FACT`: edge 5's two values are 6.9 sd above the 8 matched non-prime turns (mean 0.59°, sd 0.20°, max 0.86°).
   Margin to 2.0°: 0.027° and 0.025°, which is 1.3 % of the limit.
2. `FACT`: the only plan-level difference between edge 5 and the matched set is the roll direction.
   - The A grasp and posture are the same.
   - B's grasp and posture are the same.
   - B's turn path is identical to D26's +y path (checked waypoint by waypoint).
   - The preceding A transit gives no clean split. B' starts it from the post-carry posture, as 28128 R2 (0.334°)
     does. R' starts from G2's start posture.
3. `FACT`: these factors do **not** separate the edge-5 turns:
   - A's starting pad loads: balanced, so no diagonal grip, which was the G3 mechanism (P-158).
   - Pre-turn core offset in A: x -1.0 / -1.7 mm, against -0.2 to -2.2 mm in D26 R.
   - Pre-turn lattice residual: 1.10 / 0.90°, against 0.84-1.31°.
   - B's target offset: 0.79 / 0.91 mm, against 0.34-0.89 mm.
   - Peak F/T τz: 0.34 / 0.40 N·m, against 0.30-0.51 N·m.
   - Peak tool torque on the layer.
   - Hold: D26's straddle R turns (0.57-0.67°) are no higher than its c1 R turns (0.68-0.86°).
4. `FACT`: edge-5 turns needed more drive than any matched non-prime turn: impulse per quarter 0.161 / 0.174 against
   at most 0.131 N·m·s, and mean |τz| 0.16-0.17 against at most 0.14 N·m. Peak τz is not higher.
5. `INFERENCE` (n = 8, extrapolated): the extra drive explains only part of the extra rotation. Within the non-prime
   set, rotation rises with drive impulse (r = 0.73). A linear fit predicts 1.11 / 1.24° at edge 5's impulse. The
   observed value is 1.97°.
6. `FACT`: the extra rotation of about 1.3° comes with **no extra core-centre translation**.
   - Total 0.22-0.25 mm, against 0.10-0.26 mm in the matched set.
   - During the roll window, 0.02 / 0.09 mm on edge 5 against 0.08-0.16 mm in the matched set.
7. `INFERENCE`, weak: G3's mode (P-166/P-167) is a pivot about A's pad normal through the pad-contact centre, with a
   12.6-14.0 mm lever. That pivot would move the core centre by about 0.3 mm for 1.3°, and no such move is seen. The
   extra rotation is therefore more consistent with an axis close to the core centre, most plausibly A's approach axis,
   which is also the turned-face axis. Translations could also cancel, so only orientation logging can settle this.
8. `FACT`: most of each turn's core translation happens in the **grip window**, while B closes, before the roll starts.
   On edge 5 this was 0.19-0.21 mm, against 0.03-0.14 mm for matched turns (0.12-0.14 mm in the straddle tours).
   Because it comes before the roll, the roll direction cannot cause it. **When the rotation itself happens, during the
   roll or at grasp/release, cannot be told from the records.**
9. `FACT`: the world sense of the layer rotation, as a weak cross-check.
   - Turns that rotate the layer about world +y average 0.89°, or 0.72° without edge 5 (n = 13; -y side turns L, B,
     D2).
   - The opposite sense averages 0.51° (n = 16).
   - The one -y prime turn (edge 4, 28128 B') gave 0.357°.
   - `INFERENCE`: some world-direction dependence is possible, but these turns use other A postures, so this is
     confounded.
10. `FACT`, G2 (360 scored moves, all at +x with G2's A posture):
    - All moves: mean 0.334°, sd 0.199°, p95 0.70°, max 1.237°.
    - By direction: U' mean 0.26°, U 0.30°, U2 0.47°. There is no prime penalty at G2's configuration.
    - The 2.0° limit was justified from the task ("about 1 mm at the cube's corner radius", G2 pre-registration §8),
      plus "2° is beyond the observed tail" (pilot 4: mean 0.32°, sd 0.19°).
    - Edge 5 is about 8 G2 sd above G2's mean, outside the regime the limit was set in.
11. `FACT`: a second, smaller cluster: half turns at +x with the post-carry posture n-x:y+y #1.
    - 28128 B2 gave 1.389°, above G2's maximum of 1.237°. 28128 R2 gave 0.846°.
    - D26's quarter-turn D at that posture gave 0.14-0.82°.
12. `FACT`: the model is uncertain. The pad twist-resistance bracket (rca_torsion, P-167) shifted push-driven rotations
    near 2° by 10-17 %, and that README asks that "any G4 failure cluster near a 2° limit should be re-checked across
    this bracket". On 1.97° this is ±0.2-0.3° (`INFERENCE`).

## 4. What n = 2 can and cannot support
- **The two values are one tour, not two samples.** Both come from seed 28129 on the straddle hold. They are separated
  by a carry and two handoffs, at different cube orientations (U+x/B+z, then U+z/B+y). The rerun reproduced them
  bitwise.
- **The matched set:**
  - 8 other turns share A's grasp and posture: 6 D26 R turns, 28128 D and 28128 R2.
  - 3 more share A's grasp but not its posture: the 6 D26 F turns (#2) and 28129 t8 U (#3). These are 7 turns in
    total, 0.31-0.57°.
  - None of these 15 turns is prime, and none is in tour 28129 at posture #1. So "prime direction" and "something
    particular to 28129" cannot be separated. Edge 5 was also never run on the c1 hold.
- **Can be concluded:**
  - At this configuration, edge 5 can land within 0.03° of the limit on a clean tour.
  - It needed about 30-50 % more drive than its non-prime twin.
  - Every recorded alternative at the same poses sits at or below 0.86°.
- **Cannot be concluded:**
  - The rotation axis or timing.
  - The spread across seeds and holds.
  - Whether 1.97° is a typical or an unlucky value.
  - Whether a geometric stop caps the value. The two values differ by only 0.002°, which could suggest one, but they
    share a tour.
- **Rough risk** (`ASSUMPTION` + `INFERENCE`):
  - Suppose edge 5's spread across seeds is like its matched twin's (sd 0.11-0.20°, or 16 % relative) and centred
    near 1.97°. Then about 40-50 % of edge-5 turns would exceed 2.0°.
  - In the step-3b batch, 0.73 edge-5 turns per sequence (73 of 600 turns, in 58 of 100 sequences). A 20-tour scored
    block would then hold about 15 edge-5 turns.
  - P(no exceedance) would be about 0.2 at p = 0.10, 0.47 at p = 0.05, and about 0 at p = 0.45.
  - A small diagnostic cannot show that p is low: 0 exceedances in 6 runs still leaves a 95 % upper bound of 39 %
    (26 % for 10 runs).

## 5. Options (`PROPOSAL`)
- **(a) Keep edge 5 as is.**
  - Cost: none.
  - Risk: high under §4. One exceedance fails a scored trial at zero tolerance.
  - Raising the limit is excluded. VALIDATION_PLAN's threshold policy forbids retroactive loosening, and the draft
    already keeps 2.0°.
- **(b) Exclude edge 5 from the eligible sequence set.**
  - Sequences lost: **0/1000 on the 178000-178999 draw, by set inclusion**, computed from
    `results/coverage_coax_L6.json` and `planner.py`, not by a new planner run:
    - The 12 run edges plus greedy edges 1-2 (k = 2) already plan 1000/1000 (`exact["2"]`), and neither of those
      edges is edge 5.
    - `planner.plan` is a least-cost Dijkstra over the allowed set. A superset of allowed edges cannot lose a plan or
      raise its cost.
  - Cost:
    - 58 of the 100 step-3b compiled sequences use edge 5 (46 once, 9 twice, 3 three times). They must be replanned
      and recompiled. The planner is static and fast; compiling took a median of about 800 s per sequence on
      11 workers.
    - Their plans get longer. The mean per sequence lies between k = 8's and k = 2's: 13.4 to 24.5 handoffs, or about
      163 to 228 min in the README's wall model. The actual figure for the 19-edge set is not computed.
    - The new plans are not yet compiled. The 3b compiler reached 100/100 at k = 8, but rerouted plans may use other
      IK branches.
  - Remaining risk: if the cause is 28129 or the straddle hold rather than the direction, exclusion does not remove it.
    The exclusion must be disclosed in the pre-registration and report, because it hides a configuration rather than
    fixing it.
- **(c) Targeted diagnostic** (offline simulation, UNSCORED; described, not run):
  - When: after the fault tours finish.
  - Seeds: development seeds from the P-180 block, next unused ascending, recorded in the README first.
  - Design: short prefix plans (U at +x, 2 handoffs, then one +y turn at posture #1, stopped after that turn). Cells
    are prime (edge 5) against non-prime (run edge), on c1 and straddle. 3-4 seeds per cell gives 12-16 runs of about
    25-35 min each, roughly 6-9 h serial or about 2-3 h on 3-4 workers if memory allows.
  - Add audit-only trace columns for the core orientation and A's gripper orientation. Then decompose the rotation
    vector into A's axes (approach/turn axis, pad normal, pad width) over settle, grip, roll, hold/open and roll-back.
  - Prove control independence: `cmp_prefix.py` bitwise on the existing signals, plus P-181's independence check.
  - Re-run 2 edge-5 runs at pad torsion 0 and 0.009 m (P-167 bracket).
  - Optional: one -y mirror cell (n+y:y+z '1' against '3').
  - Decision rule, fixed before the runs (example): keep edge 5 only if every edge-5 run is ≤ 1.5° on both holds and
    the non-prime controls repeat ≤ 0.9°. Otherwise go to (b) or (d).
  - What it buys: the mechanism (P-166's "RCA with traces before statistics"). By §4 it cannot prove a low exceedance
    rate.
- **(d) Mitigation ideas** (described only):
  - **(d1) Planner substitution, no controller change.** Execute R' at +y as R2 then R: edge 1 and the run edge at the
    same grasp pair. The layer turns 270° in the non-prime direction, which reached 0.334° and ≤ 0.86° at this
    posture.
    - Cost: one extra move per use (seconds, against minutes per extra handoff in (b)).
    - Needs a compiler/oracle change: two physical moves for one logical move, each judged separately.
    - Relies on Finding 2, an `INFERENCE` from n = 2.
  - **(d2) Slower roll or stronger A grip for prime turns at the +y pose.**
    - This changes the frozen G2 controller or plant settings. P-158 says "No change to the frozen G2 controller; a
      resulting controller variant … would need separate approval, G2-style re-validation".
    - A grip-force change also touches D-4 (P-168: "never a mid-trial force-setting change"), if it is applied per
      turn.
  - **(d3) Lateral-force nulling by B during the roll** (internal-force regulation on B's F/T, like P-170's H3 torque
    nulling).
    - It fits P-181 (robot signals only) and R-4 (P-168: classical internal-force regulation first).
    - The evidence for it is weak: non-prime turns carried larger lateral force and bending yet rotated less.

**Recommendation: (b), exclude edge 5 for the G4 scored set, with disclosure. Uncertainty: moderate.**
- It costs no coverage on the existing draw (set inclusion).
- It needs no controller change, no new seeds and no simulation before the freeze, only an offline replan and
  recompile.
- Keeping edge 5 is a likely scored failure under any plausible spread.
- (c) is still worth running later as RCA, to learn whether prime ±y turns or the straddle hold are generally weak. On
  its own, (c) is unlikely to justify keeping edge 5.
- If the user prefers fewer handoffs, (d1) is the cheapest route that avoids the prime direction. It needs (c)'s
  direction check first.
- Main uncertainty: if the driver is tour- or hold-specific rather than the direction, (b) does not protect other
  straddle +y turns. Their recorded maximum is 0.86°.

## 6. Inconsistencies and caveats found in the records
- **`B_target_offset_mm` means different things by side.**
  - On +x turns it includes the hold-depth difference, so it is about 10.9-12 mm on straddle (`tour.py` `turn()`).
  - On ±y turns it is the cube-estimate offset, 0.3-1.1 mm.
  - The two cannot be compared across sides. The JSON column `B_target_offset_norm_mm` inherits this.
- **D26 and D28 records use different keys.** D26 `turn_logs` keys are bare numbers (`"4"`); D28's are `"t4"`. The
  D26 records also carry no `side` on +x turns.
- **`turn_dev3` logs only the D turn (t6) of each tour.** The README's "38 clean turns" counts these two. Its 29899 D
  value (0.399°) differs from `turn_dev4`'s 29899 D (0.146°), because the code version changed.
- **The draft's coverage note is out of date.** `PHASE_4_G4_PREREGISTRATION_DRAFT.md` §3.1 says the 19-edge coverage
  is "not computed today". Its sequence count follows from the existing `exact["2"]` result, as in (b); only the cost
  increase is still unknown.
- **28128 B2 (1.389°) is above every G2 scored move.** The 3c README notes it only as "next highest". It is a second
  posture/half-turn cluster to watch (Finding 11).
- **"In A's grip" excludes A's arm.** `core_rot_deg` is measured relative to A's gripper base link. It covers pad
  contact compliance and slip. The robot XML's wrist servos have kp 800 N·m/rad and ±20 N·m force limits, so arm
  deflection would be about 0.03° at these torques; in any case the frame excludes it.
- **`analyze_c3.json` stores absolute paths with `C:\Dev\...`.** This is harmless.

Reproduce: `python experiments/D28_g4_planner/edge5_core_rot.py`. It reads only the files listed in its docstring.
