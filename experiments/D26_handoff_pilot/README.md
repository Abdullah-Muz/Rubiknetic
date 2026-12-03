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

## Development slice 2: return stage and robot-signal monitor (reserve seeds 29875–29880; 2026-12-02)

**Changes:**
- Return stage R1–R6 (D-5):
  - arm A re-approaches its commanded grasp joints and force-closes at the G2 rate;
  - arm B is the compliant giver, with K_P lowered to 1000 N/m (HD §2.2);
  - arm B's ramped release, then its integral back on and K_P back to 4000;
  - arm B returns to its pre-grasp pose;
  - settle.
- H0 pre-check, 0.5 s: B's F/T tare.
- `signals.py`, **log-only**, evaluates HD §3's rules on robot signals:
  - B's wrist F/T, force rotated to the world frame by B's kinematics, at 200 Hz with noise (0.1 N, 0.01 N·m);
  - finger openings from the driver angle and the gripper calibration;
  - B's tracking error.

**Mechanics** (`FACT`): all 6 seeds are clean round trips A→B→A.

| Check | Value |
|---|---|
| Logical state | unchanged |
| Support | 0 unsupported steps |
| Magnets | 0 steps without magnet force |
| Contacts | no judged classes; cubie penetration ≤ 0.07 mm |
| Cube vs the receiver during each handoff | ≤ 0.07 mm and ≤ 0.26° |
| Cube vs arm B over the 5 s solo hold | ≤ 0.006 mm |
| Cube vs arm A, A→B→A round trip | **0.68–0.85 mm, ≤ 0.30°** |

- The round-trip shift has a consistent direction in arm A's gripper frame: about (−0.23, +0.04, +0.65…+0.72) mm,
  mostly along A's approach axis, the cube's axial direction.
- `INFERENCE`: arm A re-grasps at its nominal joints, but the cube is where arm B's impedance carried it.
- This is HD risk R3 (axial drift over a tour) seen in the first round trip. Over 10 handoffs it would exceed G2's
  limits unless corrected.
- The classical remedies are already allowed by HD §2.1 principle 3:
  - an offset estimate from B's F/T at A's pad landing; or
  - nulling the axial internal force before the release.

**Signal-versus-truth on clean trials** (`FACT`, 3 seeds, 29878–29880; the HD thresholds are starting values):

| Rule | HD threshold | Measured on clean trials | Would fire |
|---|---|---|---|
| A1 tracking error in H1 | 3 mm | 7.47 mm (impedance lag during B's 1 s approach; deterministic) | 3/3 |
| A1 \|F − tare\| in H1 | 2 N | 0.53–0.55 N | 0/3 |
| A2 receiver aperture after closing | 56.5–58.0 mm | B 55.17–55.18 mm; A 55.50–55.52 mm | 3/3 (and so I1) |
| I1 contact witness | 0.3 N | 7.0–9.0 N | ok |
| A3 peak horizontal internal force, close + dwell | 8 N | H2–H3 8.4–9.0 N (closing transient); R2–R3 6.9–7.4 N | 3/3 |
| A3 internal force at the end of the dwell | 3 N | 1.0–1.8 N | 0/3 |
| A4 receiver aperture change during the release | 0.3 mm | 0.125–0.138 mm | 0/3 |
| A5 \|dF/dt\| during the release | 20 N/s | 26–36 N/s | 3/3 |
| A5 \|τ_z\| | 0.1 N·m | 0.054–0.068 N·m | 0/3 |
| A6 | — | 0 steps | 0/3 |
| A7 load step, B holds alone | 0.88 ± 0.3 N | **0.879–0.882 N** | 0/3 |
| A7 load step, B free after return | 0 ± 0.3 N | −0.034…−0.005 N | 0/3 |

`INFERENCE`:
- The aperture band uses the unloaded calibration (57 mm). Under 20 N, the pads press in about 1.5 mm, and the loaded
  aperture is very repeatable (±0.01 mm). The band should be centred on the loaded value, keeping its ±0.75 mm width
  (a wedged layer adds about 0.9 mm per degree).
- A1's tracking limit and A3's peak limit should apply after the motion or closing transient, not during it.
- A5's rate limit must sit above the normal release's 26–36 N/s. It must be checked against the F5 fault
  (unsupported release) before it is fixed.
- The load-transfer signal (A7) is excellent.
