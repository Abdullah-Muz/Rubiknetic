# D26: handoff pilot (UNSCORED; G4 preparation, P-168; no gate)

**Design:** [`../PHASE_4_G4_HANDOFF_DESIGN.md`](../PHASE_4_G4_HANDOFF_DESIGN.md) ("HD") §2 and §6, with the user's
decisions D-1 to D-9 (P-168, following [`../PHASE_4_G4_DECISION_BRIEF.md`](../PHASE_4_G4_DECISION_BRIEF.md) §6).
Nothing frozen is edited: the G2 and G3 modules are imported.

## Adaptations of HD §6 (recorded before the pilot)

1. **Seeds:** 29810–29899 (D-9). HD's block table moves by +10:
   - A1 29810–29824, A2 29825–29834, A3 29835–29839;
   - B1 29840–29854, B2 29855–29864;
   - F1–F5 29865–29874;
   - reserve and development 29875–29899.
2. **Start:** B1c's start (P-163: the cage start plus arm A's pre-drop re-centre), not G2's.
   - G2's start leaves the cube tilted in arm A's grip in about 12 % of starts (P-163, delta0 > 1.5°). That is a known
     failure cause unrelated to handoffs, and it would confound them.
   - B1c removes it, and is the best classical controller available (R-3).

## Development slice 1 (`handoff.py`; reserve seed 29875; 2026-12-02)

**Sequence:** B1c start → H1 arm B approaches (G2) → H2 arm B closes (G2) → H3 both hold, 0.5 s → H4 arm A's ramped
release → H5 arm A retreats 40 mm → H6 settle, 1 s → arm B holds alone, 5 s.
- H4: arm A's gripper target goes to its measured angle + 0.02 rad, then down at 0.02 rad/s over 0.06 rad, then opens.
- H5: joint targets come from IK on an arm-A-only model, starting from A's commanded joints.

Not in this slice: internal-force nulling, the return stage, online abort rules, and controller-blindness tests.

**Bugs found in development and fixed** (`FACT`). Both were found by the harness's own checks before any result was
used.
1. Building arm A's IK model with `hold.robot_spec` uninstalls the magnet callback.
   - The first run had no magnet force from H1 on: 39,852 steps had no magnet force, caught by the P-130 counter.
   - That run is invalid and discarded.
   - Fix: reinstall the callback after the IK, as `TwoArm` does.
2. The gripper angle was read from the actuator's transmission id, which is a tendon, not a joint.
   - The release ramp started from a wrong angle, so arm A simply opened.
   - Fix: read `left_driver_joint` and `B_left_driver_joint`.

**Seed 29875 after the fixes** (`FACT`, `dev_runs/handoff_29875.json`, `dev_runs/trace_29875.npz`):

| Check | Value |
|---|---|
| Magnets | 45,077 steps, 0 without magnet force; near-pair tilt ≤ 1.36° |
| Support | never unsupported (0 steps); both grippers support during H3 |
| Arm A's release | grip force 39 → 0 N over about 2.1 s; arm B steady at about 40 N |
| Logical state | unchanged; no drop (core height −0.13 mm) |
| Cube vs arm B, end of B's close → end of settle | 0.057 mm, 0.074° |
| Cube vs arm B, over the 5 s solo hold | 0.005 mm, 0.007° |
| Cube vs arm A, t0 → end of H3 | 0.05 mm, 0.20° |
| Contacts | no judged contact classes; cubie penetration ≤ 0.10 mm; pad penetration ≤ 1.0 mm (H2) |
| Per-cubie lattice residual | 0.70° at t0 → 1.03° at the end |
| B's wrist F/T, vertical | free gripper 7.37 N → holding alone 8.26 N: a step of **+0.89 N**, against a cube weight of 0.88 N (HD A7 rule: 0.88 ± 0.3 N) |
| B's wrist F/T, horizontal (internal force) | mean 1.15 N in H3; rises to **3.4 N** during A's release, back to 0 after |

**Wall time:** about 4–5 min per trial, single process.

`INFERENCE`: on this seed the A→B handoff is mechanically clean. The only notable signal is the internal force during
the release, above HD's 3 N target for the both-grip phase but below the 8 N abort. Internal-force nulling (H3) and the
A3 rule should be checked against it.

## Next (development, reserve seeds)

1. Return stage (B → A, D-5).
2. Online robot-signal abort rules: HD §3 I1 and A1–A9, with a signal-versus-truth log.
3. Internal-force nulling (H3).
4. Unit tests and controller-blindness tests.
5. A few more reserve seeds.
6. The 65-trial pilot.
