# D40 RCA — the three A7d "drop suspected" stops in the D10 pilot

UNSCORED, post-hoc root-cause analysis of the D10 pre-freeze pilot (run code e3fa63b; records at e522e44).
Read-only, numpy/json only, no simulation. Written 2026-12-12 from the analysing agent's report (the agent could not
write this file). Scripts and outputs in this folder: `a7d_timeline.py`, `a7d_table.py`, `summarise.py`,
`zdetail.py`, `grip_rot.py`, `stop_state.py`, `variants.py`, `explore1.py`, `explore2.py`, `pilot_d10_rows.json`,
`earlier_tour_rows.json`, `a7d_pilot_rows.json`, `aapp_minus_z_detail.json`, `variants_rows.json`,
`variants_out.txt`. Run with WSL `OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B <script>`.

Labels: FACT, INFERENCE, PROPOSAL.

## Answer in brief

- All three stops are false positives: B held the cube throughout; it was never lost.
- Cause: the 0.15 s A7d window opened while A's pads were still squeezing the cube (1.4-2.5 N per pad) and dragging
  it upward into B, so B's vertical load read negative or near zero during the window.
- Same geometry in all three: A grips from above (approach -z, pads on the side faces; A grasp
  `COAX-p97:n+z:y-y` after carry `n-y:y+z -> n+z:y-y`), B's pads on the top and bottom faces.
- Indicated: a detector / separation-point change, not a mechanical one. Every offline fix tested costs detection
  latency against the HD §6.4 0.2 s limit — a user decision.

## 1. What A7d measures (FACT)

Code: `D28_g4_planner/seq_tour.py:184-201` and line 87; `D26_handoff_pilot/signals.py:114-125`.

- Signal: B's wrist force sensor `B_ft_force` (noise 0.1 N, 200 Hz), rotated to the world frame with B's own
  kinematics; vertical component `f[2]`.
- Tare: once per tour at the end of phase H0 (`handoff.py:602`), B empty.
- Sign: about +0.88 N when B alone carries the cube; negative = net upward push on B's gripper.
- Separation time t_sep: first sample where A's aperture `apA` exceeds `sep_mm` = 57.0 mm (58.5 mm if A's pad axis
  is vertical, `padA_z > 0.7`) — an aperture proxy for "A's pads have left the cube"; contact itself is not measured.
- Decision: `mean_N` = mean over [t_sep, t_sep + 0.15 s); below 0.11 N -> SAFE_STOP, state UNKNOWN.
- Offline recomputation reproduces the logged values (0.064, -0.648, -0.617 N) and P-182's basis (clean minimum
  0.216 N, F5 maximum 0.013 N).

## 2. Per stop: cube still held? (FACT; "noise-free" = the trace's F/T column)

| | s28147 k13 | s28148 k7 | s28150 k5 |
|---|---|---|---|
| A pad normal forces at t_sep | 1.39 / 1.44 N | 2.51 / 1.96 N | 2.10 / 1.71 N |
| A contact ends | +0.245 s (apA 57.35 mm) | +0.495 s (57.82 mm) | +0.455 s (57.77 mm) |
| Noise-free tared Fz at t_sep | -0.24 N | -1.30 N | -1.31 N |
| Fz settles at +0.88 N by | +0.3 s | +0.5 s | +0.5 s |
| Lowest Fz before separation | -1.49 N | -2.42 N | -2.39 N |
| Lowest B pad force, H4 + SAFE_STOP | 18.99 N | 18.40 N | 18.52 N |
| Max cube shift in world since H3 end | 0.25 mm | 0.35 mm | 0.36 mm |
| Max cube shift in B's frame | 0.04 mm | 0.07 mm | 0.06 mm |

In all three: support never below 1 (`min_support` 1), 0 unsupported steps; `state_valid_after` and
`state_matches_expected` True; at SAFE_STOP end B's pads press about 19.4-20.4 N each, A's pads carry 0 N, tared
Fz is +0.88 N (the cube's weight). The core moved < 0.07 mm in B's frame (s28147: about 0.1 deg rotation H3_13 ->
H4_13). INFERENCE: nothing was dropped.

## 3. Mechanism behind the low mean_N

FACT, during A's ramped release before t_sep: tared Fz falls from about +0.6 N at the end of H3 to
-1.5 / -2.4 / -2.4 N; the core rises 0.06-0.10 mm in world and B's gripper 0.01-0.06 mm; A's pads are the only
other contact on the cube (`robot_cube_nonpad`, `cube_stand`, `arm_arm` all 0); Fz recovers to +0.88 N at the pace
of A's pad normal-force decay. Across 23 A-from-above releases with full signals, `mean_N` correlates with Fz at
t_sep at r = 0.96.

INFERENCE: A's opening fingertips move along A's approach axis, vertical when A grips from above; friction drags the
cube upward against B's top/bottom pads — the same axial pad drag the code already compensates on closing
(`handoff.py` `FF_AXIAL`, +0.53-0.59 mm). The drag is friction-limited and fades with A's normal force; if A still
presses at 57.0 mm, the window averages part of the transient. A real drop reads a flat value near 0 N (F5/TF5:
-0.03 to +0.01 N); these false positives rise through the window (e.g. -0.24 -> +0.45 N in s28147). Other
geometries do not show this: with A approaching horizontally the drag is horizontal (low values 0.28-0.32 N only
mean A still carries part of the weight); with A's pad axis vertical the 58.5 mm point is already past contact loss.

## 4. What separates the failing handoffs

The 8 A-from-above releases in D10 (`mean_N`, A force sum at t_sep, A contact time after t_sep, cube yaw about A's
approach axis at H3_k):

- s28148 k7: -0.648, 4.47 N, 0.495 s, 1.17 deg
- s28150 k5: -0.617, 3.81 N, 0.455 s, 0.98 deg
- s28147 k13: 0.064, 2.83 N, 0.245 s, 0.78 deg
- s28146 k11: 0.271, 1.05 N, 0.665 s, 0.19 deg
- s28145 k9: 0.340, 2.59 N, 0.63 s, 0.70 deg
- s28146 k9: 0.599, 1.30 N, 0.22 s, 0.27 deg
- s28147 k5: 0.870, 0.10 N, 0.025 s, 0.13 deg
- s28146 k1: 0.872, 0.34 N, 0.04 s, 0.01 deg

Yaw from `phase_end_core_pose` (`grip_rot.py`); that field exists only in D10 records.

Not separating (FACT, n = 8; failures vs passes): fuse `new_minus_old_mm` x 0.52-1.57 vs 0.02-3.04;
`pad_nominal_minus_giver_mm` -0.80 to -1.27 vs -1.05 to -2.72; `B_target_offset_mm` x -0.43 to -0.70 vs
-1.06 to +1.33; `aperture_end_mm` 55.15-55.68 vs 55.14-55.89; Fz at H3 end 0.56-0.73 vs 0.51-2.02; lattice
residual weak (r = -0.22).

INFERENCE (n = 8, unconfirmed): a ~1 deg yaw of the cube relative to A's pads widens its effective width across
them, so A keeps pressing past the 57.0 mm proxy point.

## 5. Did this geometry occur in the earlier 142? (FACT)

- D26 single handoffs (83 clean releases with signals): A always approaches along +x; this geometry never occurs.
- Earlier tours: only at D22's handoff k=5 and in D28 c3 — 21 releases (15 with `padA_z`: tour_dev5 x2,
  tour_dev6 x4, turn_dev4 x2, turn_pilot x4, c3 x3; 6 without: pilot_tour x4, tour_dev3 x2). 0 of 21 below
  0.11 N; minimum 0.216 N (tour_dev6 29890); four below 0.4 N; c3 already reached 0.258 and 0.279 N.
- P-182's 0.216 N minimum came from this geometry, with only about 12 distinct releases behind it (turn_dev1/3
  repeat tour_dev6 bit for bit).
- 3/8 fired in D10 vs 0/21 before (Fisher one-sided p ~ 0.015; descriptive only). D10 also exposes the geometry
  more: 8 of 33 releases vs 21 of about 170 earlier.
- Baseline shift (not traced to a cause): B's tared vertical load at H3 end in this geometry was +2.3 to +2.9 N in
  tour_dev3/5, pilot_tour and two of four tour_dev6 runs, but -0.2 to +1.5 N (one 2.02) in turn_dev4, turn_pilot, c3
  and D10. At the higher baseline the pre-separation dip stayed positive (min +0.05 to +0.83 N); at the lower it
  reaches -2.4 N.

## 6. What is indicated (PROPOSAL)

Mechanical change: not indicated (B's grasp held at about 19 N per pad in every case).

Detector change: indicated. Offline re-evaluation (`variants.py`, `variants_out.txt`) on 193 clean releases (D10 33,
earlier tours with `padA_z` 77, D26 singles 83) and 6 recorded drops (F5 29887/29873/29874, TF5 28134/28143/28144):

| Variant | Clean min | Clean fires | Drops detected | Latency after first unsupported step |
|---|---|---|---|---|
| V0, current | -0.648 N | 3 (the D10 stops) | 5/6 | 0.175-0.20 s (28134: 0.98 s) |
| V1, sep 58.5 mm for all pad orientations | +0.537 N | 0 | 5/6 | about 0.93 s |
| V2, window starts 0.35 s after t_sep | +0.358 N | 0 | 5/6 | about 0.53 s |
| V3, every window in [t_sep, t_sep + 0.6 s] below threshold | n/a | 0 | 5/6 | about 0.63 s |

- 28143 (dropped cube resting on B's fingertip, P-184) is missed by every variant, as today.
- Every variant that removes the false positives breaks the HD §6.4 0.2 s latency TF5 is judged against.
- A separation point specific to this geometry would confine the extra latency to that class; no recorded drop in
  that class exists to test it on.
- Options that keep latency (untested): detect separation from A's gripper actuator effort instead of the aperture
  proxy (a robot signal, not logged; needs a replay); or, in this geometry, open A past contact faster (changes the
  clean path; needs a regression run).

## Minimal falsifiable checks

1. Offline (done): an adopted variant must keep min(clean) > 0.11 N > max(drop) on the set above. V1-V3 pass; all
   fail the 0.2 s latency.
2. Replay (needs user approval; MuJoCo): seed 28148 with its D10 plan at e3fa63b, bit-identical to the record up to
   H4_7 (t about 220-226 s); also s28150 H4_5 (t about 143-148 s) and s28147 H4_5 as contrast. Log every step: A pad
   contact wrenches (normal, tangential, world z), A pad world positions vs apA, A gripper actuator force, per-layer
   yaw relative to A's pads. The friction-drag mechanism is falsified if A's tangential z-force explains < 80 % of
   the Fz dip, or if A's contact persists past 57.0 mm without any widening of the cube.

## Caveats

- Records without `padA_z` (tour_dev, tour_dev2/3/4, pilot_tour) cannot fix the separation point for A-from-+x or
  -y releases, so those rows are excluded from the variant test.
- Duplicated reruns are counted once.

## Addendum: leads from the "changes" analysis checked (`lead3.py`)

Lead: the two hard stops read about -1.9 N on B before separation, matching tour_dev2 29890 k5, whose defect was B's
pad axis not restored after the carry.

- FACT: B's pad axis was set correctly at s28148 k7 and s28150 k5 (pad normal [0.0042, 0.0104, 0.9999], identical
  to four decimals to turn_pilot 28125/28127 and turn_dev4 29889 k5; other E_z cases within 0.06 of world z).
  tour_dev2 has no pads record, so its defect can be neither confirmed nor excluded from data. J7 roll is not
  recorded (needs a replay).
- FACT, mean over the last 0.2 s before t_sep:

| Case | B tared Fz | A pad forces (N) | B pad forces (N) | B pad imbalance |
|---|---|---|---|---|
| s28148 k7 (stop) | -2.03 N | 3.48, 2.99 | 20.73, 18.71 | 2.0 N |
| s28150 k5 (stop) | -2.08 N | 3.16, 2.74 | 20.88, 18.81 | 2.1 N |
| s28147 k13 (stop) | -0.91 N | 2.33, 2.43 | 20.14, 19.25 | 0.9 N |
| tour_dev2 29890 k5 (defect run) | -1.51 N | 2.23, 1.96 | 20.89, 19.25 | 1.6 N |
| tour_dev2 29889 k5 (defect run) | -1.27 N | - | - | - |
| turn_pilot 28127 k5 | -1.10 N | 1.67, 1.25 | 20.49, 19.47 | 1.0 N |

  Earlier clean E_z minimum: -1.10 N; other D10 E_z releases -0.90 to +0.76 N.
- FACT: earlier in H4 the dip is just as deep in clean runs (turn_pilot 28125/28127 -2.42/-2.37 N, turn_dev4
  29889 -2.38 N, c3 28129 -2.33 N). What differs is timing: in the two hard stops A's pads still press about 3 N
  each at the 57.0 mm separation point, so the dip has not recovered when the window opens. The B pad imbalance is
  the B-side view of A's upward push.
- INFERENCE: tour_dev2 29890 k5 shares the mechanism (A's pads still loading the cube at separation, 2.2/2.0 N);
  its offline mean of -0.016 N would also have fired. Its likely pad-axis defect is not needed to explain its signal.
- Lead (4) (new carry context, IK branch Q2) not checked directly; consistent with the finding that stops are
  separated by A's residual pad force at separation and, in D10, about 1 deg of cube yaw about A's approach axis.
  Whether context or branch causes it needs the replay proposed above.

Bottom line: the record supports a detector / separation-point issue on the A-from-above receive (E_z), not a wrong B
pad axis or a mechanical fault.
