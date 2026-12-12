# D40 RCA — D10 pilot s28149, carry 3 (op 14): cube lost

UNSCORED, post-hoc root-cause analysis of the D10 pre-freeze pilot (run code e3fa63b; records at e522e44).
Read-only: no tracked file changed, no simulation; one static model load (forward kinematics, no `mj_step`) in
`fk_check.py`. Written 2026-12-12 from the analysing agent's report (the agent could not write this file itself);
the key plan fact was re-checked independently (see "Independent check").

Labels: FACT (read from plan, code, trace or signals), INFERENCE, PROPOSAL.

## Root cause

A joint-wrap error on arm A's joint 3 made the first carry segment command a full 360° turn of that joint in
0.167 s. A whipped round and threw the cube. It was not a grip slip, and it was not the arm-arm collision.

- FACT (plan): in `experiments/D28_g4_planner/results/compiled/pilot_d10/seq_528149.json`, op 13 (the a_receive
  before the carry) has `q_app` J3 = +3.1377 rad and `q_grasp` J3 = −3.1272 rad — the same posture 2π apart
  (Δ = 6.2649 rad). The transit ends at `q_app`; carry op 14's waypoint 0 equals `q_grasp`.
- FACT (code), how the mismatch arises: `D22_face_reach/reach.py` `wrap()` maps J1/J3/J5/J7 to [−π, π)
  separately for `q_grasp` (`solve_all`) and `q_app` (`approach_ik`); near ±π they land on opposite sides. The
  unwinding in `compile.py` (about lines 197–203) shifts both by the same 2π multiple, so it cannot remove a
  mismatch between them. The compiler chains the next op from `q_grasp` (about line 491).
- INFERENCE (high confidence), runtime: `seq_tour.a_receive` reaches the grasp by local, unwrapped IK seeded at
  `q_app`, so A's J3 stays at about +3.156 rad.
- FACT (code), why it whipped: `seq_tour.carry` calls `h.move_A(w, 6.0/36)` from A's commanded joints straight to
  waypoint 1, with no start-continuity check and no speed limit (transits have `TRANSIT_RATE`; carries do not).
  The command was about −6.29 rad on J3 in 0.167 s.
- FK check (`fk_check.py`): with J3 wrapped, A's path is a loop 905 mm across; the recorded A positions in
  279.91–280.70 s (927 mm extent) lie a median 15.5 mm (max 65 mm) from it. Without the wrap A's path spans 8 mm
  and the trace is a median 305 mm away — rejected.

## Event sequence (FACT; trace every 5 ms, signals at 200 Hz)

| t (s) | event |
|---|---|
| 279.9105 | C2_carry#3 starts; A at 1 m/s by 279.95 |
| 279.99 / 280.04 | cube shifted > 1 mm / > 5 mm in A's grip |
| 280.0505 | A's aperture leaves its band (55.01–56.51 mm): first robot-side sign |
| 280.1815 | support lost (`first_unsupported_t`); A at about 5.9 m/s |
| 280.36 | A peak speed 7.03 m/s |
| 280.4355 | arm-arm contact: B F/T jump 352.6 N; B pushed up to 72.7 mm (peak 280.4955); B fingers forced from 86.8 to 57.5 mm while commanded open |
| ~281.15 | cube hits the floor about 4.4 m from the stand; rests near (−4509, 1274, 28) mm |
| 286.90 | carry ends; A gripper fully closed on nothing (4.37 mm) |
| 294.51 | first A2 failure at H2_9 (B closes on nothing, 4.37 mm); A's pads count as "not separated", so a retry follows |
| 301.33 | second A2 failure |
| 304.24 | SAFE_STOP "A2/I1 failed", state KNOWN |

## The arm-arm contact

- FACT: about 0.25 s after the cube left the grip; the cube was then > 1.9 m from both arms and
  `robot_cube_nonpad` = 0, so it was A hitting B — a consequence of the whip, not the cause of the loss.
- FACT: bodies and depth are not recorded (`arm_arm` is a per-phase count only).
- INFERENCE (moderate): A's gripper or wrist hit B's gripper and fingers (A moving −y, B pushed −y, B's fingers
  forced closed).

## Why this carry and not the other 10 on the same edge (FACT)

Of the 22 executed pilot carries, this is the only one whose preceding a_receive had the mismatch. The other 10
runs of this edge started from grasp postures with J3 at 0.62, 0.25 or 2.85 rad.

| | carry 3 | other 21 carries |
|---|---|---|
| first-segment command step | 6.29 rad | 0.05–0.10 rad |
| A peak speed | 7.03 m/s | ≤ 0.077 m/s |
| A path in the carry | 3141 mm | 293–381 mm |

Start conditions were inside the clean range: B parked at (729.5, 0.5, 398.7) mm as in clean carries; cube offset
in the grip −2.06 mm (clean −1.91 to +2.40 mm); fuse 1.73 mm (s28147 carry 5 was clean at −2.80 mm).

Earlier runs: neither the fixed D22 tour nor the two D28 dev plans contain a mismatched a_receive, so this posture
pair had never run in simulation.

Exposure (static scan, `wrap_scan.py` / `wrap_scan.json`):

| plan folder | plans with a mismatched a_receive | followed by a carry |
|---|---|---|
| batch | 13/100 | 8 |
| batch_greedy | 11/100 | 9 |
| pilot_d10 | 2/6 | 1 (`seq_528146` op 28 is followed only by a final turn) |

INFERENCE: roughly 8–9 % of tours compiled the same way would hit this.

## Was a detection missed?

- FACT: no carry rule exists. Only jam_stop and R2 (turns) and A2/I1 and A7d (handoffs) are checked.
- FACT: `missed_detections` is only filled for turns, so its empty list proves nothing for carries.
- FACT: robot signals separated the failure clearly. Across the 21 clean carries A's aperture stayed at
  55.60–55.86 mm, B's F/T changed at most 0.50 N and B's tracking error stayed ≤ 3.26 mm; carry 3 broke all three
  by a wide margin (`detection_check.py` / `.json`).
- INFERENCE: a rule on A's aperture leaving its band would have fired at about 280.05 s with no false fires on the
  clean carries. It would not have saved the cube (A was already at about 4 m/s) but would have stopped at the
  carry as UNKNOWN instead of continuing to a handoff and a retry.
- INFERENCE: continuing is a defect — a whole operation class runs with no loss or collision rule, and the A2/I1
  stop assumes "A still holds": `a_separated()` only checks for open pads (aperture > 57 mm), so an empty, fully
  closed A gripper (4.37 mm) counts as holding. The KNOWN label still passes the current S5 wording because the
  cube's cubie state is unchanged; whether KNOWN should also require the cube in A's grip is a user decision.

## PROPOSALS (not implemented; each needs user approval; P1 interacts with plan provenance R10 / P-192)

- P1 compiler fix: make `q_grasp` continuous with `q_app` (the posture actually reached) on J1/J3/J5/J7, and check
  that each op starts within 0.2 rad of where the previous op actually ends. Check (static): rerun `wrap_scan.py`
  on recompiled plans — expect 0 mismatches and every carry's first step < 0.2 rad.
- P2 executor guard: at the start of a carry or transit, shift waypoints by any 2π multiple between commanded
  joints and waypoint 0; if any joint still differs by > 0.2 rad, SAFE_STOP. Give carry segments the transit speed
  limit. Changes nothing on the 21 clean carries. Check: a unit test on the op-14 data expecting the J3 shift, then
  one replay expecting A peak speed < 0.1 m/s, support kept, no arm-arm contact, carry drift ≤ 1.83 mm (D32 ref).
- P3 replay: seed 28149, hold c1, plan `seq_528149.json`, code e3fa63b, through op 14, with audit-only logging of
  A's joint positions and commands and A-B contact pairs, depth and force. Expect J3 to run from +3.156 past −3.13,
  first A-B contact at about 280.43 s, and a bit-identical run up to 279.91 s. Then repeat with P1 or P2 applied.
- P4 detection: a carry rule — A's aperture outside its band for 2 samples, or B F/T change > 5 N, or B tracking
  error > 10 mm, gives SAFE_STOP UNKNOWN; treat an empty closed A gripper as "not holding" in the A2/I1 stop;
  record carry audit failures in `missed_detections`. Check (offline): replay the rule on recorded signals —
  expect 0 fires on clean carries and a fire by 280.06 s on carry 3.

## Limits

- A's joint angles are not in the trace; the runtime J3 value is inferred from code and supported by the FK fit.
- Arm-arm bodies and penetration depth are unrecorded.
- D26 dev folders were not re-read record by record.
- The D36 "post-carry static drift 11.0 mm" is most likely the cube moving on the floor, not grip slip (INFERENCE).

## Independent check (coordinator, read-only)

`seq_528149.json` op 13: `q_app` J3 = 3.13770, `q_grasp` J3 = −3.12720, difference 6.26490 rad; op 14 waypoint 0
J3 = −3.12720. Confirms the plan fact above.

## Files

`run.sh` (WSL wrapper), `carry_events.py`, `carry3_timeline.txt`, `trace_timeline.py`, `wrap_scan.py`,
`wrap_scan.json`, `fk_check.py`, `fk_check.json`, `compare_edge.py`, `compare_edge.json`, `detection_check.py`,
`detection_check.json`.
