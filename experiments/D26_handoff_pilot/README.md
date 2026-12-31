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

## Development slice 3: faults, online A2/I1, threshold calibration, round-trip drift (reserve seeds; 2026-12-03)

**Records and tools:**
- Records: `dev_runs3/` (`handoff_*.json`, `trace_*.npz`, `signals_*.npz`).
- `analyze_dev.py dev_runs3` re-evaluates every rule offline from the exported signals and writes
  `dev_runs3/dev_summary.json`.
- Seeds used: 29878–29888, all reserve.
- Tests: `tests/test_d26_handoff.py`, 14 fast tests (signal rules on synthetic logs, calibration and export round trips,
  static controller-blindness checks).

**Changes:**
- **Fault injections** F1–F5 (`--fault`; HD §6.3), all on controller targets or parameters.
  - F4 adaptation: HD writes "cube offset 3 mm along B's closing direction".
  - Arms A and B close along the same world axis (y), and arm A's centring grasp at the start would remove a cube
    setup offset along it.
  - So the same relative offset is put on B's grasp and pre-grasp targets. Its direction comes from B's fingertip
    positions at t0 (robot kinematics).
- **A2 and I1 act online** (A→B direction):
  - a failed A2 or I1 sends B back (it opens and returns to its pre-grasp) for one retry from H1;
  - a second failure is SAFE_STOP, with arm A still holding.
  - Every other rule stays log-only.
- **Thresholds versioned** in `signals.THRESHOLDS`: "hd" (HD §3 as written) and "dev1" (active).
  - A2 band: HD's shape (−0.5/+1.0 mm) about each gripper's **loaded** closure: B [54.68, 56.18] mm, A
    [55.01, 56.51] mm.
  - A1 tracking is judged after the 1 s approach motion.
  - A3's 8 N peak is judged over the dwell; the close is reported.
  - A5 rate is taken on 0.1 s means (20 samples). On 20 ms means the 0.1 N noise alone gives about 6 N/s.
- **New rule A7e** (`PROPOSAL`, not in HD): HD's A7 drop check, moved to the moment the giver's pads separate.
  - When arm A's aperture passes the calibrated unloaded closure (57.0 mm), B's F/T must already carry the weight. It
    fires if the load step is below 0.88 − 0.3 N (one-sided).
  - Reason: HD §6.4 asks for F5 to be flagged within 0.2 s, and HD's A7 at the end of H5 comes about 6 s after the
    loss.
  - A first version (separation = +0.5 mm from the release start) fired on every clean trial. Under 20 N the pads are
    compressed to 55.6–55.8 mm; they open about 1.2 mm before they leave the cube, at 56.9 mm (from the audit's
    fingertip forces). Corrected before any use.
- **Giver stiffness** now follows HD §2.2: K_P 1000 N/m **normal to B's axis only**, 4000 N/m along it.
  - Slice 2 lowered it in all directions, a deviation from HD. The iso runs below are marked.
- **Arm A's re-grasp** (R1) defaults to `clff`, robot state only (see the drift section).

### Faults (`FACT`, one reserve seed each, iso giver stiffness)

| Fault | Seed | Online | Offline (dev1) | Mechanics |
|---|---|---|---|---|
| F1 receiver miss (70 mm) | 29883 | **A2 failed twice (69.99, 70.02 mm) → SAFE_STOP; A never released** | — | state unchanged, 0 unsupported steps |
| F2 B 8 mm short | 29884 | A2/I1 pass (55.12 mm) | none fire; A4 0.24 mm (limit 0.3), A5 18.5 N/s (limit 20) | clean round trip |
| F3 B grip 10 N | 29885 | A2/I1 pass (55.79 mm: less pad compression) | none fire | clean round trip |
| F4 B 3 mm off-centre | 29886 | A2/I1 pass; witness 10.6 N | **A3-end 3.79 N > 3 N** (dwell peak 4.95 N) | clean; cube vs A 0.95 mm / 0.59° over the round trip |
| F5 A opens before B closes | 29887 | (I1 bypassed by design) | **A7e at 11.271 s, 0.053 s after support was lost (11.218 s; load 0.04 N)**; A7 at 17.04 s; A2/I1 at B's close | cube dropped 30 mm (onto the stand); 5,442 unsupported steps; state unchanged |

- **HD §6.4 fault signals:**
  - F1 is met: blocked before H4.
  - F5 is met with A7e: the offline support check plus an online robot-signal flag within 0.2 s. HD's own A7 alone
    would not meet the 0.2 s.
- F2 and F3 are tolerated mechanically. F2 brings A4 and A5 near their limits.
- F4 is seen by A3 (internal force).

### Clean trials under dev1 (`FACT`; 18 clean runs = 6 reserve seeds × variants, so not independent samples)

**No rule fires on any clean run.** Ranges (dev1 statistics):

| Signal | Range | Limit | Note |
|---|---|---|---|
| A1 tracking after the approach | 2.18 mm | 3 mm | |
| A1 \|F − tare\| in H1 | 0.45–0.64 N | 2 N | |
| A2 aperture, B / A | 55.17–55.25 / 55.50–55.62 mm | bands above | |
| I1 witness | 6.5–9.0 N | 0.3 N | |
| A3 dwell peak / end, A→B | 2.30–3.75 / 1.69–**2.76** N | 8 / 3 N | end margin 0.24 N; F4 3.79 N |
| A3 dwell peak / end, B→A | 2.05–3.41 / 1.04–2.48 N | 8 / 3 N | |
| A3 close peak (reported) | 6.5–9.0 N | — | |
| A4 | 0.13–0.16 mm | 0.3 mm | |
| A5 rate (0.1 s) / \|τ_z\| | 11.8–**17.2** N/s / 0.054–0.074 N·m | 20 N/s / 0.1 N·m | rate margin 2.8 N/s |
| A7e load at separation | 1.18–1.38 N | ≥ 0.58 N | F5: 0.04 N |
| A7 B holds alone / B free | 0.86–0.90 / −0.06–0.00 N | 0.88 ± 0.3 / 0 ± 0.3 N | |

`INFERENCE`: A3-end and A5-rate have thin margins: 0.24 N and 2.8 N/s on 6 seeds. The pilot's 0-false-alarm signal
(HD §6.4) may fail on them. They should be watched, not tuned further on these few seeds.

### Round-trip axial drift: root cause and classical remedy

**Decomposition** (`FACT`, 29878 aniso, from world positions now in the trace). The quantity is the cube centre minus
arm A's gripper base, along A's approach axis (world x): 173.70 mm at t0, 174.39 mm at the end.

| Step | Change | Mechanism |
|---|---|---|
| H4, A releases | −0.27 mm | A's arm springs back 0.17 mm as its load goes; the cube moves −0.10 mm with B |
| R1, A returns to the same commanded joints | **+0.45 mm** | A's position servo settles 0.45 mm short of its pre-release pose: a path-dependent steady-state error |
| R2, A closes | **+0.55 mm** | A's closing pads drag the B-held cube +0.59 mm along A's axis (B is pulled +0.53 mm) |
| R3–R4 | −0.07 mm | |

**Variants** (`FACT`). Each cell is the cube's shift relative to arm A, from t0 to the end of the return, in mm: the
total, with its axial component in brackets.

| Variant | 29878 | 29879 | 29880 | 29881 | 29882 | 29888 |
|---|---|---|---|---|---|---|
| iso giver (slice 2 / pre-flag) | 0.76 (0.72) | 0.69 (0.65) | 0.68 (0.64) | 0.72 (0.69) | 0.87 (0.84) | — |
| aniso giver (HD §2.2) | 0.73 (0.68) | 0.64 (0.59) | 0.64 (0.59) | | | |
| + `kin` (A's target follows B's measured motion) | 0.78 (0.78) | 0.74 (0.73) | 0.74 (0.72) | | | |
| + `cl` (closed loop on A's encoders) | 0.49 (0.49) | 0.48 (0.47) | 0.48 (0.47) | | | |
| + `clff` (cl + 0.55 mm feed-forward) | **0.08** (−0.07) | **0.10** (−0.08) | **0.10** (−0.08) | **0.12** (−0.07) | **0.10** (0.05) | **0.10** (−0.04) |

- **`kin`** removes only the vertical component. B's encoders show B moved only −0.12 mm axially while A was away, so
  the cube does not drift with B: the drift is arm A's.
- **`cl`** converges to ≤ 0.005 mm on A's measured pose in 2 iterations and removes the servo term.
- **`clff`** adds a 0.55 mm feed-forward along A's axis for the closing drag.
  - It was calibrated on 29878–29880.
  - It holds **out of sample** on 29881, 29882 and 29888: 0.10–0.12 mm, against 0.72–0.87 mm without it.
- Every variant run: logical state unchanged, 0 unsupported steps, magnets valid, no rule fires.
- `INFERENCE`:
  - The drift is a classical, robot-side effect: servo steady-state error plus gripper closing kinematics. It is
    removed classically, so it is **not** an RL candidate under R-3.
  - The feed-forward is a calibrated constant for this gripper, grip force and grasp. It should be re-checked if any of
    them changes (e.g. the straddle grasp, D-2).
  - The chained-handoff pilot (HD §6.6 step 2) remains the test of accumulation.

**Pilot configuration from slice 3:** giver stiffness `aniso`, re-grasp `clff`, thresholds `dev1`, A2/I1 online.

### Next
1. Block structure still missing for the pilot:
   - the straddle grasp for the B blocks (D-2), after the D22 straddle recheck;
   - extended starts (A2/B2);
   - the contact-made offset δ (A3).
2. Online action for A3–A7 (HD's abort responses) instead of log-only, or a decision to keep them log-only in the
   pilot.
3. Then the 65-trial pilot on 29810–29874, after the user has seen this slice.

## Development slice 4: pilot blocks (reserve seeds 29889–29895; 2026-12-03)

**Straddle recheck first** (P-169 (4); `d22_straddle/README.md`): all 20 handoffs of D22's FIXED tours pass with B's
grasp at 25 mm. There is a 2.0 mm pad-tip gap at the pilot's grasp pair (watch item).

**New options in `handoff.py`** (pilot blocks, HD §6.3):
- `--hold straddle`: G2-7's `insertion_u` 0.025.
- `--start extended`: ±2 mm offset and ±2° whole-cube rotation, from RNG [seed, 2602].
  - A logged setup write before t0, through a wrapper of G2's setup hook: the core's free-joint quaternion is rotated,
    and the cubies follow on their ball joints.
- `--delta D`: after the dwell, B rolls U by D degrees with G2's roll profile and holds 0.5 s. No return stage.
- New audit metric: the U-minus-D layer offset about U at each phase end.

Records: `dev_runs4/`; `analyze_dev.py dev_runs4`.

### Results (`FACT`; configuration P-169: aniso, clff, dev1, A2/I1 online)

All 9 runs: handoff completed; logical state unchanged; 0 unsupported steps; magnets valid; no void start; A2 and I1
passed.

| Run | Cube vs B, handoff | Solo hold | Round trip vs A (`clff`) | Rules (dev1) |
|---|---|---|---|---|
| straddle 29889 / 29890 | 0.05 mm, 0.23° | 0.004 mm | 0.35 / 0.34 mm (axial 0.03 / 0.07; vertical 0.33–0.35) | **A5-tau** |
| straddle with `cl` 29889 / 29890 | same | same | 0.67 / 0.71 mm (axial 0.59 / 0.62) | **A5-tau** |
| extended 29891 / 29892 | 0.06 / 0.04 mm, 0.26 / 0.42° | ≤ 0.003 mm | **0.10 / 0.09 mm** | none |
| extended + straddle 29893 | 0.06 mm, 0.23° | 0.006 mm | 0.44 mm (vertical 0.43) | **A5-tau** |
| δ = +6° 29894 | 0.04 mm, 0.46° | 0.001 mm | (no return stage) | none |
| δ = −4° 29895 | 0.04 mm, 0.68° | 0.000 mm | (no return stage) | none |

**Straddle feed-forward.**
- With `cl` the straddle's axial drift is 0.59–0.62 mm, the same as the one-layer hold's 0.47 + ~0.1 mm.
- The 0.55 mm feed-forward leaves 0.03–0.07 mm axially, so the frozen value fits the straddle as well.
- A different component remains: 0.33–0.35 mm along A's x axis (vertical).
  - It already appears from t0 to the end of H3 (0.15–0.18 mm), while A still holds. B's straddle close moves the
    cube vertically in A's grip.
  - It stays within the per-handoff limit (1 mm). Reported, not corrected.

**Contact-made offset δ** (HD §6.4 signal 3: D + E realign with U to ≤ 0.5° within the 1 s settle):

| δ | U − D offset after the roll (end of H3) | After A's release (end of H4) | End of H6 / solo hold |
|---|---|---|---|
| +6° | 6.44° | −0.001° | −0.004° / −0.005° |
| −4° | −3.72° | −0.44° | −0.44° / −0.44° |

Both meet ≤ 0.5°. The −4° case keeps a stable −0.44° residual, close to the limit.

**A5-tau fires on every straddle run** (`FACT`: |τ_z| 0.23–0.245 N·m against the 0.1 N·m limit; one-layer runs
0.04–0.10 N·m).
- Time course (29889, 29893):
  - τ_z about B's axis builds while B closes the straddle (H2: 0 → −0.20 N·m);
  - it stays through the dwell (−0.20 to −0.22 N·m);
  - it decays to 0 during A's release (H4).
- Nothing turns while it decays: the U − D offset changes by ≤ 0.04° in H4, and the cube moves ≤ 0.23° relative to B.
- `INFERENCE`: this is a twist preload in E, which both grippers clamp (A's pads 11 mm into E, B's straddle 6 mm). It
  is not a hanging layer twisting, so the rule as specified (absolute |τ_z| in H4) gives a false alarm with a known
  cause on every B-block trial.
- HD §2.2 H3 already specifies **internal-force nulling** before the release. That has not been implemented. Nulling
  τ_z by B's roll in H3 would remove the preload and keep A5-tau meaningful.
- Any change here touches P-169 (3)'s frozen set, so it needs the user's decision.

Other signals were within dev1 on all 9 runs:
- A3 dwell ≤ 3.61 N, end ≤ 2.53 N;
- A5 rate ≤ 17.7 N/s;
- A4 ≤ 0.17 mm;
- A7 0.867–0.911 N;
- A7e load at separation 0.65–1.64 N (δ = −4°: 0.65 N, close to the 0.58 N limit).

## Development slice 5: H3 torque nulling (P-170; reserve seeds 29896–29898; 2026-12-03)

**Change:** after the H3 dwell, B nulls its wrist torque about its own axis by rolling J7 (`null_tau` in `handoff.py`;
robot signals only).
- Order: before the δ roll and before I1.
- Method: probe and secant.
  - The sign comes from slice 4's δ runs: the torque falls as U turns positive, at −0.006 to −0.024 N·m/deg.
  - A 0.25° probe, then secant steps clipped to 2°, up to 3 iterations.
  - It stops below 0.05 N·m and aborts on an unexpected slope sign.
- `--no-null` restores slice 4's behaviour.

Records: `dev_runs5/`.

| Run | τ_z before → after nulling | Roll | A5-tau peak in H4 (raw / 0.1 s mean) | Round trip vs A | Rules (dev1) |
|---|---|---|---|---|---|
| straddle 29896 | −0.145 → −0.033 N·m (2 steps) | −0.41° | **0.110** / 0.085 N·m | 0.51 mm | A5-tau |
| straddle 29897 | −0.152 → −0.040 N·m (2 steps) | −0.44° | 0.099 / 0.080 N·m | 0.60 mm | none |
| one-layer 29898 | −0.033 N·m (below tolerance; no roll) | 0 | 0.062 / 0.043 N·m | 0.10 mm | none |

All three: handoff completed, state unchanged, 0 unsupported steps, magnets valid.

The straddle's slope at the null is −0.13 to −0.36 N·m/deg, 15–60× stiffer than the one-layer hold: E is clamped by
both grippers.

**What remains** (`FACT`, 0.1 s means of τ_z through H4 on 29896):
- −0.02 N·m at the start of the release;
- −0.08 to −0.09 N·m at 0.6–0.9 s, while A's aperture opens from 56.0 to 56.5 mm and its grip on E decays;
- back to −0.01 N·m by 1.8 s.

Without nulling (29889) the same curve starts at −0.11 and peaks at −0.20 N·m.

`INFERENCE`: nulling removes the static preload. A smaller release transient remains, and single-sample noise
(σ 0.01 N·m) adds up to about 0.03 N·m to the raw peak.

**A5-tau peak across all development runs** (raw single samples / 0.1 s means):

| Condition | n | Raw | 0.1 s mean |
|---|---|---|---|
| one-layer, clean | 20 | 0.054–0.074 | 0.029–0.049 |
| one-layer, δ = −4° / +6° | 2 | 0.092 / 0.098 | 0.065 / 0.075 |
| one-layer, faults F2–F5 | 4 | 0.040–0.068 | 0.014–0.047 |
| straddle, no nulling | 5 | 0.230–0.245 | 0.205–0.227 |
| straddle, nulled | 2 | 0.099–0.110 | 0.076–0.085 |

Open question, for the user (P-170 "Open"): should A5-tau be judged on 0.1 s means, as A5's rate already is under
dev1? As frozen (raw samples), the straddle and δ blocks sit at the 0.1 N·m limit.

## P-171: A5-tau on 0.1 s means; pilot configuration final (2026-12-03)

- `signals.py` gains the threshold set `dev2`: dev1 with A5's torque judged on non-overlapping 0.1 s means (20 samples,
  A5's rate windows) instead of single samples. The 0.1 N·m limit is unchanged. `dev2` is ACTIVE; dev1 is kept.
- Re-check on all 32 development runs with signal exports (`analyze_dev.py dev_runs3|4|5`, `FACT`): dev2 changes one
  result, 29896 (nulled straddle, raw 0.110 → mean 0.085 N·m; no longer fires). Unnulled straddle runs still fire
  (0.205–0.227 N·m). (`analyze_dev.py dev_runs` fails on slice 1–2 records, which predate the pose-delta fields.)
- Pilot: `pilot.sh` (65 trials, 8 workers, `pilot_runs/`); `bash pilot.sh --list` prints the seed → block table.
  Configuration: P-169 + P-170 + P-171. Margin crossings are reported, not tuned.

## Pilot results (65 trials, 29810–29874; configuration P-169 + P-170 + P-171; 2026-12-03)

Records: `pilot_runs/` (`handoff_*`, `signals_*`, `trace_*`); summary `pilot_runs/pilot_summary.json` from
`analyze_pilot.py`. All runs used thresholds `dev2`.
- The run was interrupted once by the host (Windows memory pressure) after 45 trials, with no records written by the
  in-flight trials. It was resumed on the same seeds; `pilot.sh` skips seeds that already have a record.
- Wall time: about 700 s per trial (one-layer and straddle), 300–420 s for F1, F5 and A3 (no return stage).

### Per block (`FACT`; max / median)

| Block | n | Mechanics pass (HD §6.4 (1)) | Handoff vs B, mm / ° | Solo hold, mm | Return vs A, mm | Round trip vs A, mm | Cubie end, ° (growth) | Rules fired (log-only) |
|---|---|---|---|---|---|---|---|---|
| A1 | 15 | 15/15 | 0.067 / 0.359 | 0.011 | 0.088 | 0.124 / 0.080 | 1.074 (0.464) | A5-rate ×2 (20.2, 21.3 N/s) |
| A2 | 10 | 10/10 | 0.059 / 0.425 | 0.014 | 0.089 | 0.151 / 0.115 | 1.065 (0.546) | A5-rate ×1 (21.4 N/s) |
| A3 | 5 | 5/5 | 0.047 / 0.913 | 0.007 | — | — | 1.122 (0.346) | none |
| B1 | 15 | 15/15 | 0.097 / 0.336 | 0.007 | 0.242 | 0.725 / 0.558 | 1.190 (0.342) | none |
| B2 | 10 | 10/10 | 0.076 / 0.377 | 0.008 | 0.233 | 0.812 / 0.584 | 1.382 (0.674) | A5-tau ×1 (0.111 N·m mean) |

Mechanics on all 55 A/B trials:
- handoff completed; logical state unchanged; 0 unsupported steps; 0 judged contacts; magnets valid (0 steps without
  force, near-pair tilt ≤ 1.80°, no perpendicular pair); no void start; no audit violations;
- online A2 and I1 passed on every trial; no trial was blocked;
- cube pose limits met everywhere: handoff and return ≤ 0.10 mm and ≤ 0.91° (limit 1 mm / 2°); solo hold ≤ 0.014 mm
  and ≤ 0.12° (limit 1 mm / 1°); every cubie ≤ 1.38° at the end (limit 4°); largest growth 0.674° (G2's 1.064°).

### Pass signals (HD §6.4, `PROPOSAL`s)

1. **A1 + B1:** all mechanical checks pass, 30/30. **"0 aborts fired" is not met: 2/30.** A5-rate fired, log-only, on
   A1 29815 (20.2 N/s) and 29822 (21.3 N/s) against the 20 N/s limit. B1 had none.
   - A5-rate on the one-layer hold sits at the limit across the pilot: median 17.2 N/s in A1 and 18.7 in A2, against
     8.5 in B1. Development had shown a maximum of 17.7 N/s (thin margin, slice 3).
2. **A2 + B2 (reported):** mechanics 20/20. One A5-rate (A2 29826, 21.4 N/s) and one A5-tau (B2 29855, 0.111 N·m on
   the 0.1 s mean; raw 0.133).
3. **A3:** 3/5 realign to ≤ 0.5° within the settle. **δ = −2° (29836) leaves −0.542° and δ = −4° (29838) leaves
   −0.532°**; +2°, +4° and +6° leave 0.265°, 0.205° and −0.030°. Reported as a finding: negative offsets keep a stable
   residual of about 0.5° (development, δ = −4°: −0.44°).
4. **Faults:**
   - F1: 2/2 blocked by A2/I1 before H4, then SAFE_STOP. ✔
   - F5: 2/2 flagged offline (5402 and 5387 unsupported steps; drop 30 mm) and online by A7e 0.057 s and 0.044 s after
     the loss (≤ 0.2 s ✔). HD's A7 at the end of H5 comes 6.0 s after the loss.
   - F2 (reported): handoff completed on both trials; A5-rate fired once (20.8 N/s).
   - F3 (reported): handoff completed on both trials; no rule fired.
   - F4 (reported): both offsets were seen by A3-end (4.12 and 3.08 N against 3 N). 3.08 N is a thin margin.
5. **Load step:** 55/55 A/B trials within 0.88 ± 0.3 N (0.829–0.915 N). ✔

`INFERENCE`: the handoff mechanics passed on every A and B trial. The signals side has two open items:
- A5-rate on the one-layer hold runs at about 86–93 % of its limit at the median, so false alarms there are expected;
- negative contact-made offsets leave about 0.53° against the 0.5° realignment signal.

Neither was tuned. Both are for the user to decide on.

## Step 1 (P-173; HD §6.6 (1)): B→A at FIXED's next grasp

**Target:** the D22 FIXED-coax tour, step 2. B holds the cube by its C1 grasp entering U, and A takes `COAX-p97:n+y:y+z`
(entering R, pads on the B and F faces; after this, L is turnable by B).

### Transit plan (`transit.py`; static kinematics, D22's scene and code imported read-only; `results/transit_plan.json`)

- Candidates:
  - the direct joint-space line from A's retreat pose to the new approach pose;
  - "via" paths: a Cartesian move away from the retreat pose (−x, +z or −x+z, 80 mm), a joint-space swing to 80 mm
    outside the new approach pose, then a Cartesian move in.
  - Both 180° roll variants of the grasp, up to 3 IK postures each.
- Clearances are measured to 60 mm (as D22 `clearance.py`), against B at its grasp for both holds (one-layer 14 mm,
  straddle 25 mm).
- **Blocking classes** as D22: arm–arm, robot–table, self, robot–cube. B's finger-mesh hulls touching the cube are
  reported, not blocking, as in D22.

Results (`FACT`):
- The direct paths collide (A sweeps through the cube, −6 to −16 mm).
- Pulling back along −x folds arm A into itself (self −14 mm); −x+z leaves 9.9 mm of self clearance.
- **Chosen: lift 80 mm (+z), swing, then in along A's new axis.** Grasp variant `y+z`, joint margin 72.0°.
  - Minimum clearance on the transit: 19.1 mm (robot–cube with the straddle; 29.3 mm with the one-layer hold).
    Arm–arm ≥ 60 mm, self ≥ 26.9 mm. *Correction (P-239):* arm–arm is not ≥ 60 mm. The contact list that was read here leaves out near parts. In the compiled G4 plans the same transit has 29.0 mm (one layer) and 28.4 mm (two layers).
  - The swing segment moves J5 by 4.0 rad (wrist re-orientation); total joint travel 0.5–4.1 rad per joint.
- Checks at the new grasp:

| Check | One-layer hold | Straddle |
|---|---|---|
| A's approach (open), arm–arm / robot–cube | ≥ 23.4 / 14.0 mm | ≥ 19.8 / 14.0 mm |
| Both closed, arm–arm | 23.4 mm | 19.8 mm |
| B open, then retreating 40 mm along +x, arm–arm | 13.3 mm | **9.1 mm** |
| B open / retreating, self–B | 15.8 mm | 19.3 mm |

### Simulation (`handoff.py --next R`)

After the pilot's handoff and solo hold, the return stage becomes:
- **T1:** A's transit along the planned waypoints (joint space, fastest joint at 0.8 rad/s, A open).
- **R1:** A's approach.
  - The target comes from robot state only: A's H3 gripper pose composed with the nominal transform from the G2 grasp
    to the next grasp (D22 geometry), and carried by B's measured gripper motion since H3.
  - A moves to the approach pose (IK warm-started from the plan), then in along its axis in 5 Cartesian steps, then
    two closed-loop corrections on its own encoders (as `cl`). No feed-forward at the new grasp.
- **R2–R6:** as the pilot's return. B is soft normal to its axis, A closes, dwell, B's ramped release, B back to its
  pre-grasp.
- **HOLD2:** A holds the cube alone for 5 s.
- **Audit:** the core's offset in A's gripper frame against the nominal geometry (`grasp_offset_mm`), and the cube
  relative to A from R2 to R6 and over HOLD2.
- Development runs reuse the used reserve 29875–29899 only (`dev_next.sh`, `dev_runs6/`).

### Development results (`FACT`; used reserve 29878, 29881, 29899 one-layer and 29889, 29890 straddle; `dev_runs6/`)

All 5 trials:
- both handoffs completed; logical state unchanged; 0 unsupported steps; no rule fired (dev2); load step 0.881–0.908 N;
- the transit started exactly on the plan (A's commanded retreat joints equal the plan's, 0.0 rad); no judged contact;
- A's closed loop on its encoders reached the target within 0.04 mm (first error 0.46 / 0.71 / 0.86 mm).

| | One-layer (3) | Straddle (2) |
|---|---|---|
| A→B handoff, cube vs B | ≤ 0.055 mm / 0.25° | ≤ 0.040 mm / 0.28° |
| B→A at the next grasp, cube vs A (R2→R6) | ≤ 0.021 mm / 0.085° | 0.227 / 0.239 mm, ≤ 0.13° |
| A alone at the next grasp, 5 s (HOLD2) | ≤ 0.010 mm | ≤ 0.012 mm |
| Cubie end max | 0.90–1.14° | 1.00 / 1.37° |

**Cube offset in A's new grip vs D22's nominal geometry** (`grasp_offset_mm`, A's new frame: x = world +x, y = pad
normal, z = A's approach axis):
- x 1.06–2.30 mm, y ≤ 0.18 mm, z 0.71–0.90 mm.
- x matches, trial by trial, the cube's offset along A's G2 axis at t0 (2.21 / 2.40 / 0.99 / 0.72 / 1.79 mm in A's G2
  frame; 2.30 / 2.24 / 1.44 / 1.06 / 1.86 mm at the new grasp).

`INFERENCE`:
- The axial offset in A's first grip (the start draw, plus a constant ~0.8 mm by which the P-97 grip seats the cube
  deeper than D22's nominal geometry) is not observable by A, and it is carried to the next grasp. This is HD's R3.
- The same ~0.8 mm seat offset appears along A's new axis.
- For step 2: B's next C1 grasp on U would sit up to ~2.3 mm deeper than nominal, against C1's ±2 mm axial tolerance
  (P-107). HD's R3 mitigation, a guarded touch with B's F/T, is the candidate.

### Step 1 pilot (fresh block, P-174; seeds assigned before use)

`pilot_next.sh`: N1 one-layer 28100–28109, N2 straddle 28110–28119; outputs in `pilot_next/`. UNSCORED.

**Result** (`FACT`; 20/20 run; `pilot_next/pilot_summary.json` from `analyze_pilot.py pilot_next`; max / median):

| Block | n | Mechanics | A→B, cube vs B | B→A at R, cube vs A | A alone at R, 5 s | Offset in A's new grip (norm) | Cubie end (growth) | Rules (dev2, log-only) |
|---|---|---|---|---|---|---|---|---|
| N1 one-layer | 10 | 10/10 | 0.059 / 0.037 mm, ≤ 0.42° | 0.048 / 0.020 mm, ≤ 0.13° | ≤ 0.013 mm, ≤ 0.025° | 2.64 / 1.82 mm | ≤ 1.17° (≤ 0.46°) | A5-rate ×2 (24.2, 20.9 N/s) |
| N2 straddle | 10 | 10/10 | 0.096 / 0.057 mm, ≤ 0.39° | 0.250 / 0.198 mm, ≤ 0.12° | ≤ 0.013 mm, ≤ 0.038° | 3.64 / 2.15 mm | ≤ 1.30° (≤ 0.69°) | none |

All 20 trials:
- both handoffs completed; logical state unchanged; 0 unsupported steps; 0 judged contacts; magnets valid;
- load step within 0.88 ± 0.3 N; online A2/I1 passed.

The offset in A's new grip lies mainly along world x: 0.7–3.5 mm in x; 0.03–0.21 mm along the pad normal; 0.50–1.03 mm
along A's axis. This is the R3 carry-over found in development. The straddle trials carry more (up to 3.54 mm).

A5-rate on the one-layer hold again reaches its limit: median 17.9 N/s, and 2/10 above 20 (P-172: 2/30 in A1).

## Step 2 (P-173; HD §6.6 (2)): the chained FIXED-coax tour without turns

### Plan (`tour_plan.py`; static kinematics; `results/tour_plan.json`)

World-level tour (D22 FIXED coax):
- B always holds by C1 entering +x. Arm A takes G2 (−x), then +y, then −y.
- **Carry:** A rotates the cube 180° about (0, 1, −1)/√2 (U+x/B+z → U−x/B−y), and its grasp becomes +z.
- Then A takes −x, +y and −y again; after the carry, B's pads face the world-z faces.

Every A transit starts from the posture the previous one ended in. The transit candidates are as `transit.py`, plus an
"over the top" variant. B's IK is seeded from its G2 joints, as in the simulation.
- A first version that took B's best-margin posture instead found 5.5 mm (B against itself).
- Acceptance: 15 mm for arm–arm, table and cube; 10 mm for A against itself (D22's margin). Self-clearance depends only
  on A's own joint tracking, which is sub-millimetre for a stiff servo.
- The carry is accepted at 10 mm: while A holds the cube, its knuckles sit a constant 14.7 mm from it (D22).

| Transit (A) | B holds | Path | Minimum clearance (`FACT`) |
|---|---|---|---|
| −x → +y | n+x:y+y | lift, swing, in | 19.1 mm (robot–cube) |
| +y → −y | n+x:y+y | back and up, swing, in | 19.1 mm |
| carry, 180° | parked 40 mm out and 100 mm up | joint path, 36 steps | 14.7 mm (the constant knuckle gap); arm–arm ≥ 60 mm |
| +z → −x | n+x:y+z | back and up | 12.3 mm (A against itself); 19.1 mm to the cube |
| −x → +y | n+x:y+y | back and up | 18.6 mm (A against itself) |
| +y → −y | n+x:y+y | back and up | 19.1 mm |

*Correction (P-239, P-261):* these values come from the planner's contact list, which can be too large. In the 28 pilot plans
the carry of this table (A from `n-y` to `n+z`) brings the arms as near as 22.8 mm, not 60 or more. The paths of
this very tour were not measured again.

Further findings from the planning:
- Pulling A straight back along −x folds it into itself (−14 mm).
- Walking B out along +x beyond its 40 mm pre-grasp folds B into itself, so B parks by lifting.

### Simulation (`tour.py`; robot state only; the pilot's configuration P-169 to P-171)

- **Receiver targets:** each receiver's target is the cube centre estimated from the giver's encoders and the giver's
  nominal grasp geometry (D22).
- **A receives:** it closes the loop on its own encoders.
- **B receives:** with the pilot's H1–H3, including the torque nulling, and the online A2/I1 checks.
- **Carry:** B lifts away; A follows the planned joint path over 6 s; B rolls 90° on J7 (checked on its own kinematics).
- **No guarded touch:** step 2 measures the drift.
- **Audit:** the core's offset in the holder's frame against the nominal geometry, and its world offset from C, at
  every stage.

### Development: first half, 5 handoffs plus the carry (used reserve 29899 one-layer, 29889 straddle; `tour_dev/`; `FACT`)

Both runs:
- 5/5 handoffs and the carry completed; state unchanged; 0 unsupported steps; no judged contact; magnets valid;
- every online A2/I1 passed;
- every cubie ≤ 1.2° at every stage.

| Stage | Holder | Core in holder frame vs nominal, mm (29899 / 29889) | Core vs C in the world, mm (29899 / 29889) |
|---|---|---|---|
| t0 | A −x | (−0.45, −0.06, 1.78) / (−0.66, −0.04, 0.98) | (0.97, 0.01, 0.47) / (0.18, 0.03, 0.68) |
| 1 | B | (−0.77, −0.11, −1.61) / (−2.12, −0.09, −1.57) | (0.73, **1.22**, 0.73) / (0.08, 1.01, 0.60) |
| 2 | A +y | (1.68, −0.06, 0.77) / (2.19, 0.13, 1.31) | (1.18, 0.01, 0.21) / (1.02, −0.74, −0.84) |
| 3 | B | (−0.04, −0.33, −1.27) / (−0.09, −0.15, −1.56) | (0.94, **2.93**, 0.68) / (0.66, 2.00, −0.29) |
| 4 | A −y | (−1.30, 0.06, 1.28) / (−1.99, −0.18, 0.98) | (1.18, **4.21**, 0.62) / (1.04, 3.30, −0.65) |
| carry | A +z | (−0.77, −0.09, 1.83) / (−1.48, −0.31, 1.55) | (−1.14, 0.12, −2.36) / (−1.84, 0.33, −2.08) |
| 5 | B | (0.75, 0.15, 1.24) / (0.55, 0.20, 1.90) | (−1.37, 0.21, −0.18) / (−1.88, 0.47, 0.05) |

- Relative to its holder, the cube stays within 2.2 mm of nominal.
- In the world it walks along +y, by 1.0–1.7 mm at each B grasp. The carry moves the world offset because it rotates
  the cube about C, not about the core.

`INFERENCE` (mechanism): when B closes on a cube that A holds stiffly, B complies onto the cube, away from its impedance
target. When A releases, B's spring (K_P, integral off) returns B and the cube to that target, so each B grasp moves the
cube in the world by B's target error.

Remedy (classical, robot state only): after closing, re-zero B's impedance target to B's measured gripper position
(`REZERO`, on in `tour.py`; `--no-rezero` restores the first-half behaviour). Full 10-handoff tours with it:
`dev_tour_full.sh`, `tour_dev2/`.

### Development: full tours with the re-zero (29899 one-layer, 29889 straddle; `tour_dev2/`; `analyze_tour.py`; `FACT`)

- Runs 29878 (one-layer) and 29890 (straddle) were added: the same pattern on all 4.
- **Handoffs 1–7 and the carry: clean on all 4.** Cube slip relative to the receiver:
  - B receiving: 0.03–0.13 mm;
  - A receiving: 0.02–0.07 mm (one-layer), 0.18–0.27 mm (straddle).
- Online A2/I1 passed at every B grasp; load step 0.85–0.90 N whenever B held.
- **Handoff 8 (A takes +y again) failed on all 4** (29878: slip 10.6 mm; 29890: 30.5 mm; same contact pattern).
  - Arm–arm contact from A's close (R2_8) onwards.
  - The cube was pushed 10.9 / 28.6 mm in A's grip; 126 / 405 unsupported steps; cubies up to 5.3°.
  - Handoff 9: B's online A2/I1 failed on both attempts, so the run ended in a **safety stop** (no hidden reset; state
    unchanged).
- **Root cause (bug in `tour.py`):** after the carry, B rolls 90° so that its pads face the world-z faces (D22 tour step
  6). D22's step 8 has them back on the world-y faces, but the code never rolled B back. At handoff 8, A's pads (on the
  world-z faces) came down onto B's.
- **Fix:** before each grasp, B sets its pad axis for that stage (y, y, z, y, y), on its own kinematics, at its pre-grasp
  (`set_B_pads`). Rerun: `tour_dev3/`.
- **Re-zero effect on the world drift:** after handoff 1, the world offset in y is 0.54 / 0.50 mm (1.22 / 1.01 mm
  without). A's receive at −y still moves the cube about +1.5 mm along A's axis, and the core sits 1.4–1.5 mm deeper in
  A's grip (the closing-pad drag seen in slice 3).
- **A7e (log-only)** fired at handoffs 3, 5 and 7 (B receiving, while A's pads are horizontal, on the world-z faces).
  - A7e's separation point (A's aperture > 57 mm) was calibrated with A's pads vertical.
  - With horizontal pads, A's lower pad still supports the cube from below as it opens.
  - `INFERENCE`: A7e needs a grasp-dependent separation point; it is not a load loss (the A7 load step at H5 is
    0.85–0.90 N).
- **A1-track** fired at every B grasp in these runs: the move to the pre-grasp was inside H1. Since `17fd04d` it is a
  separate phase.

### Development: full tours after the pad-axis fix (29899 one-layer, 29889 straddle; `tour_dev3/`; `FACT`)

- **Both tours completed all 10 handoffs and the final hold.**
  - No judged contact (arm–arm, non-pad, table or stand) in any phase; no unsupported steps; no aborts.
  - Logical state unchanged; magnets present (max near tilt 1.9°).
  - Cubie residual at the end: 0.96° (one-layer), 0.82° (straddle); every stage ≤1.35°.
- **Cube slip relative to the receiver:**
  - B receiving: 0.02–0.08 mm;
  - A receiving: 0.02–0.06 mm (one-layer), 0.04–0.30 mm (straddle).
- Online A2/I1 passed at every grasp; A7 load step whenever B received: 0.86–0.93 N (target 0.88 N).
- **World drift over the tour:** the core ends 3.3–3.6 mm from C in world y and z (one-layer [0.40, 3.35, −3.57] mm;
  straddle [0.77, 3.22, −3.35] mm). This is the R3 axial offset building up across A's ±y receives and the carry;
  no stage lost the grasp. `INFERENCE`: a guarded touch (or a stage-wise target correction from A's own encoders)
  is needed before turns (step 3) are added.
- **Robot-signal rules (log-only), on clean handoffs:**
  - A7e at handoffs 3 and 9 (B receiving while A's pads are on the world-z faces; see `tour_dev2/` above).
  - A1-track at handoffs 3 and 9 in the one-layer tour (inside H1 after the separate P1 phase; same handoffs as A7e).
  - A6 at handoff 6 in both tours, and A3-end at handoff 6 in the straddle tour. Handoff 6 is the first A receive
    after the carry, where B gives from the world-z faces (B rolled 90°). A6 tests B's F/T z with B's aperture over
    59 mm, calibrated with B's pads on the world-y faces. `INFERENCE` (not verified): grasp-dependent, like A7e; the
    slip at handoff 6 is 0.04–0.06 mm.
  - No A5 fires (rate up to 18.5 N/s; tau ≤0.08 N·m on 0.1 s means).
- The fix is confirmed on these two reserve seeds; the first pilot batch below ran with the same code.

### Step 2 pilot, first batch (fresh block, P-174; assigned before use)

`pilot_tour.sh`: T1 one-layer 28120–28121, T2 straddle 28122–28123; outputs in `pilot_tour/`. These start before the
`tour_dev3/` check of the fix completes (time). If that check fails, these runs are reported as failed, not rerun on the
same seeds.

Results (`FACT`; 28120 one-layer, 28122 straddle; `analyze_tour.py pilot_tour`; the tour_dev3 check passed first):

- **Both tours completed all 10 handoffs and the final hold.**
  - No judged contact, no unsupported steps, no aborts; logical state unchanged; magnets present (max near tilt 1.8°).
  - Cubie residual at the end: 0.86° / 0.78°.
- **Cube slip relative to the receiver:**
  - B receiving: 0.02–0.07 mm;
  - A receiving: 0.02–0.05 mm (one-layer), 0.12–0.31 mm (straddle).
- Online A2/I1 passed at every grasp; A7 load step whenever B received: 0.87–0.92 N.
- World offset of the core at the final hold: [0.94, 3.15, −3.61] mm / [0.67, 3.27, −3.31] mm (as in `tour_dev3/`).
- **Robot-signal rules (log-only), all on clean handoffs:**
  - A5-rate at handoff 1 of 28120 (20.1 N/s): the same false-alarm class as the pilot's A1 block.
  - A7e at handoffs 3 and 9 (both tours), A1-track at 3 and 9 (one-layer), A6 and A3-end at handoff 6 (straddle).
  - Same pattern as `tour_dev3/`.
- **28121 (one-layer) and 28123 (straddle), run 2026-12-04 with the same code (no re-centre; P-175 (1)):** both
  completed all 10 handoffs and the final hold.
  - No judged contact, no unsupported steps, state unchanged; cubie residual at the end 0.95° / 0.74°.
  - Slip relative to the receiver: B 0.01–0.06 mm; A 0.03–0.05 mm (one-layer), 0.11–0.29 mm (straddle).
  - A7 load step 0.87–0.91 N; world offset at the final hold [0.62, 3.30, −3.63] / [−0.26, 3.15, −3.34] mm.
  - Robot-signal rules: A5-rate at handoff 1 of 28121 (21.6 N/s, the A1-block class); A5-tau at handoff 3 of 28123
    (0.108 N·m on 0.1 s means, limit 0.1); otherwise the same pattern as 28120/28122.
- **Step 2 pilot block, all four tours (`FACT`):** 40/40 handoffs and 4/4 carries completed, with no judged contact,
  no unsupported steps, no safety stop, and the state unchanged.
  - The world drift by the end of the tour is the same on all four (3.2–3.6 mm), which the drift slice addresses.
  - Monitor (log-only), 40 handoffs: dev2 fires A7e 8, A1-track 4, A3-end 2, A5-rate 2, A6 2, A5-tau 1.
  - Under the dev3 proposal: A3-end 2, A5-rate 2, A5-tau 1 (`reeval_thresholds.py`).


### Drift slice (P-175 (2); reserve seeds 29899 one-layer, 29889 straddle)

**Cause of the world drift (`FACT`, from the stage offsets in `tour_dev3/`):**
- Every receiver aims at the cube estimated from the giver's encoders and nominal grasp geometry. No arm ever moves the
  cube back toward C, so each handoff's grip error enters the next target.
- B's receives shift the cube +0.5 to +1.9 mm in world y; A's receives push it ~1.5 mm deeper along A's approach axis.

**Remedy under test (robot state only):** before each handoff the holder, alone, moves closed loop on its own encoders
so that its cube estimate is at C (`recentre`, phase `Z_k`; `--no-recentre` restores the earlier behaviour). The
unobservable in-grip offset (HD R3) is not corrected, so the expected world error is bounded by the current grip offset
(about 2 mm), not accumulated.

**First run, `tour_dev4/`: FAILED (negative result, kept); two bugs in the new code:**
- A's re-centre target came from `nominal_A(0)`, which returned A's START pose (G2) and not transit 0's grasp (`k == 0`
  was overloaded). Before handoff 3, A drove the cube toward the G2 pose: first error 243 mm.
- The cube was displaced 13–14 mm in A's grip. Handoff 4 had arm–arm and non-pad contact (cube dropped on 29889, slip
  288 mm); handoff 5 ended in a safety stop on both seeds; state changed.
- Earlier runs are not affected by this: they used only the nominal cube-in-gripper vector, which is the same for both
  grasps.
- B's re-centre moved B's gripper position to nominal, not its cube estimate to C, so the cube moved further from C.

**Fixes:**
- `nominal_A("start")` is now distinct from transit 0.
- B's re-centre drives its cube estimate to C (3 iterations).
- A re-centre whose first error is above 5 mm is not acted on, only recorded (`RECENTRE_MAX`).
- Rerun: `tour_dev5/`.

**Rerun, `tour_dev5/` (`FACT`):** both tours completed all 10 handoffs and the final hold; state unchanged; no
unsupported steps; no re-centre was skipped (first errors ≤2.1 mm; final errors ≤0.8 mm).

| | dev3, no re-centre: end | dev3: max over stages | dev5, re-centre: end | dev5: max over stages |
|---|---|---|---|---|
| 29899 one-layer, world offset | 4.91 mm | 4.91 mm | 2.80 mm | 3.33 mm |
| 29889 straddle, world offset | 4.71 mm | 4.71 mm | 1.64 mm | 3.68 mm |
| max in-grip offset (both) | 2.27 / 2.59 mm | | 2.70 / 3.32 mm | |

- The accumulation is gone: world z ends at about 0 mm (was −3.4 to −3.6 mm).
- The <1 mm target is **not met**. What remains is the in-grip offset (HD R3), which the holder cannot observe: the
  last A receive (n−y) leaves the cube 1.1–2.1 mm deeper along A's approach (world y).
  - The in-grip offsets lie in the grip plane: depth along the approach and lateral along the pad faces, up to 3.3 mm.
  - Along the pad axis the pads centre the cube (≤0.4 mm).
  - Each receiver aims at the giver's estimate, so the giver's in-grip offset becomes the receiver's.
- **New: arm–arm contact on 29889 (straddle), 2 steps in H2_1** (B's close at handoff 1; penetration 0.72 mm on the
  pads). It is absent without the re-centre.
  - A's re-centre before handoff 1 moved A 0.8 mm along its approach, toward B (A's servo sag under load).
  - B's target followed it (B target offset −0.05 mm, was −0.81 mm).
  - `INFERENCE`: the straddle hold's finger clearance is tight enough that this shift brings the fingertips into
    contact. Not verified.
- Monitor (dev2, log-only): A7e at handoffs 3/9 and 5/9, A3-end at handoff 6 (straddle), A5-tau 0.127 N·m at handoff 9
  (straddle). A6 and A1-track did not fire.

`INFERENCE`: a re-centre on the holder's own encoders cannot reach <1 mm. The remaining error is the in-grip offset,
which needs a measurement of the cube: a guarded touch (HD R3), or the receiver's pad-axis centring reported back to
the giver before release. Decision for the user before step 3 (turns), where B's depth along x decides which layer it
grips.

### Monitor recalibration (P-175 (3); `PROPOSAL`: threshold set `dev3` in `signals.py`, NOT active)

Set on reserve-seed data only; the pilot rows are a check. Reproduce with `python reeval_thresholds.py` (every logged
export, dev2 vs dev3). Exports recorded before the new sample key `padA_z` (A's pad axis, from A's own FK) are evaluated
with A's nominal pad axis at that grasp.

- **A7e:** the separation point depends on A's pad orientation.
  - With A's pad axis vertical (pads on the cube's top and bottom faces: handoffs 3 and 9), A's lower pad supports the
    cube until B's grip has sagged. B carries the weight only at A apertures 57.3–58.0 mm (reserve seeds, 9 cases).
  - Separation point 58.5 mm for a vertical pad axis; 57.0 mm otherwise (unchanged).
- **A6:** aperture gate 60.0 mm (was 59.0).
  - At handoff 6 (A enters n−x; the first A grasp after the carry, B's pads on the world-z faces), B starts its
    release carrying 1.8–2.3 N vertically (world z; the cube weighs 0.88 N).
  - The decaying transient exceeds 0.5 N up to B aperture 59.25 mm (reserve), after B's pads have left the cube.
  - At every other handoff, |dFz| stays ≤0.36 N once B has opened.
- **A1-track:** judged from 1.5 s into H1 (was 1.0 s, the end of the approach motion).
  - B's tracking lag peaks about 0.2 s after the motion ends and then decays (handoffs 3 and 9, one-layer: 3.05 mm at
    1.2 s, 2.2 mm at 1.5 s, 1.2 mm at 2.0 s).
  - A blocked approach leaves a persistent error, which the later window still sees.
- **A5-rate:** unchanged, because reserve data does not support a change. Clean B receives (`FACT`):

  | Seeds | Clean B receives | Max | Above 20 N/s |
  |---|---|---|---|
  | Reserve (dev) | 61 | 18.9 N/s | 0 |
  | Pilot | 85 | 24.2 N/s | 6 (1 above 22) |

  It caught no fault in the pilot: its one fault-trial fire (F2, 20.8 N/s) is within the clean spread. Decision for the
  user.

Re-evaluation (`FACT`; rule fires by group):

| Group | dev2 | dev3 |
|---|---|---|
| tour_dev3 handoffs (20, current code) | A1-track 2, A3-end 1, A6 2, A7e 4 | A3-end 1 |
| pilot_tour handoffs (40; check) | A1-track 4, A3-end 2, A5-rate 2, A5-tau 1, A6 2, A7e 8 | A3-end 2, A5-rate 2, A5-tau 1 |
| single handoffs, clean (35 reserve, 75 pilot) | unchanged | unchanged |
| faults F1–F5 (5 reserve, 10 pilot) | — | same fires as dev2 (no detection lost) |

tour_dev2 handoffs (code before the pad-axis fix) keep A1-track and A7e fires. There the approach was inside H1, and B's
pads were wrong at handoffs 5 and 7.

**Not a threshold matter:** A3-end at handoff 6 in the straddle tours (end internal force >3 N; dev 29889, pilot 28122).
B starts its release there with 2.2–3.3 N horizontal (mostly along B's axis) and 1.8–2.3 N vertical force. At A's
other receives, the horizontal force is 0.2–2.3 N and the vertical force is under 1.7 N. `INFERENCE`: A's close at that
grasp clamps the cube off where B holds it (A's target error at the first grasp after the carry); to be checked on
reserve seeds before any control change.

**P-176:** dev3 approved with the A5-rate limit at 25 N/s, effective from step 3 and not retroactive. Step-2
development runs stay on dev2 (`ACTIVE`). The 25 N/s limit is to be confirmed on the first fresh seeds before any scored
use.

### Receiver feedback (P-176 (1)-(2); reserve 29899, 29878 one-layer, 29889, 29890 straddle; `tour_dev6/`)

**Cause found in the tour_dev5 traces (`FACT`):** each receiver's close moves the cube about 1 mm along the receiver's
approach axis relative to the receiver. The trace columns are the core in each gripper frame.
- B's close (H1→H2): +0.85 to +2.0 mm along B's approach. A holds the cube still; B is compliant and moves.
- A's close (R1→R2): +0.5 to +1.6 mm along A's approach. B is compliant and moves with the cube (the core in B's frame
  is unchanged).
- The giver's encoders see this; the receiver's nominal grasp geometry does not, so it became the "unobservable"
  in-grip offset of the drift slice.
- During the giver's release, the cube does not move in the receiver's grip (≤0.06 mm).

A second cause, of the tour_dev5 straddle contact (`FACT`): A's re-centre before handoff 1 moved the cube +0.76 mm
in world x (toward B) on both seeds. A's estimate at t0 used the plan's start pose (FK of `qA_start`), which differs
from A's measured start pose by 0.81 mm along A's approach (`cinA_t0_minus_plan_nominal_mm`).

**Change (`tour.py`, `FUSE`; robot state only; `--no-fuse` gives tour_dev5's behaviour):**
- Each arm keeps an estimate of the cube centre in its own gripper frame.
- `fuse`: while both arms hold the cube (after the receiver's close and dwell, before the giver's release), the
  receiver's estimate becomes the giver's estimate (giver's FK plus the giver's in-grip estimate) in the receiver's
  measured frame. The component along the receiver's pad axis is set to its nominal, because its pads centre the cube
  there.
- A's estimate at t0: the nominal cube centre C in A's measured gripper frame.
- A's re-centre before a receive by B leaves out world x (B's approach axis). B's own re-centre corrects x.
- The holder's re-centre uses its estimate. A new audit per stage: the estimate minus the true core (not used by the
  controller).

**Results (`FACT`):** all four tours completed 10/10 handoffs and the hold. State unchanged; no unsupported steps; no
judged contact (the 29889 straddle arm–arm contact is gone); no re-centre skipped; cubie residual at the end ≤0.82 deg.

| Seed | End world offset, dev5 → dev6 | Estimate error at the end | Max estimate error over the stages | After the last re-centre (z10) |
|---|---|---|---|---|
| 29899 one-layer | 2.80 → 1.27 mm | 0.40 mm | 1.15 mm | 0.12 mm |
| 29889 straddle | 1.64 → 1.49 mm | 0.67 mm | 0.79 mm | 0.50 mm |
| 29878 one-layer | — → 1.36 mm | 0.85 mm | 1.60 mm | 0.67 mm |
| 29890 straddle | — → 1.70 mm | 1.13 mm | 1.13 mm | 0.92 mm |

- The estimate now follows the cube: its error along y and z is ≤0.4 mm at every stage.
- What remains is mostly along world x, the cube's offset at t0 from the start draw (0.1–1.4 mm). No pad axis in this
  tour is along world x (A's pads: z, z, y, z, z; B's: y, y, z, y, y), so it is never measured. It does not grow.
- The end offset (the hold, with no re-centre after handoff 10) adds A's last close: ~1.1 mm along world y. A's estimate
  holds that shift, so a re-centre before the next action (a turn in step 3) would remove it. Not run yet: the expected
  end offset is the estimate error, 0.4–1.1 mm (`INFERENCE`).
- After the last re-centre (z10) the world offset is under 1 mm on 4/4 seeds. Before the carry it is not: the start
  offset along x keeps the post-re-centre offset at up to 2.0 mm (29878, z3). The carry turns the cube 180 deg, after
  which the post-re-centre offsets are 0.12-1.40 mm.

**Monitor under dev3 (log-only, `FACT`):**
- A3-end at handoff 6 is gone (it fired in tour_dev5 29889). This supports the `INFERENCE` that it came from A's
  target error at the first grasp after the carry.
- **New:** A5-tau at handoff 3 on 3/4 tours (0.114, 0.138, 0.212 N·m against 0.1; same seeds in tour_dev5: 0.042, 0.083).
  - On 29899 the torque nulling at H3 (P-170) overshot: −0.055 → −0.172 N·m on its third step.
  - On 29889 and 29890 the torque was small before the release (−0.015, −0.023 N·m; no nulling steps). Cause not found.
  - The cube did not move in B's grip at that handoff (≤0.01 mm).
- A7e at handoffs 5 and 7 on 4/4 tours (also on tour_dev5 29889 handoff 5). dev3 was calibrated on tour_dev3, which had
  no re-centre.
- A5-rate up to 21.7 N/s (handoff 7, one-layer), below the 25 N/s limit.

## Step 3 (P-173/P-176; HD §6.6 (3)): turns in the tour

D22's FIXED-coax tour has one turn per face. A always stabilises and B always turns:

| After | A holds (tour grasp) | B turns | Side | B's pose |
|---|---|---|---|---|
| t0 | G2 (n−x) | U | +x | B's handoff pose (G2's U turn) |
| handoff 2 | n+y (transit 0) | L | −y | planned transit |
| handoff 4 | n−y (transit 1) | R | +y | planned transit |
| handoff 6 | n−x (transit 2) | D | +x | B's handoff pose |
| handoff 8 | n+y (transit 3) | B | −y | planned transit |
| handoff 10 | n−y (transit 4) | F | +y | planned transit |

### Turn controller (`tour.py --turns K:MOVE,...`; robot state only)
- Before the turn, A re-centres (as before a receive by B; world x left out).
- B's grasp target is its nominal one-layer (C1, 14 mm) turn grasp at the cube estimated from A's encoders and A's
  in-grip estimate, whatever the handoff hold.
- The turn is G2's move (`two_arm.move`, imported unchanged): settle, grip ramp, roll profile, F/T stop at 1.0 N·m,
  open, roll back. It is stepped through the handoff wrapper (support count, trace, monitor; `handoff.Handoff` keeps
  the original `arm.step`). J7 rolls back to its value at the start of the turn.
- ±y turns: B follows the joint path from `turn_plan.py`. Per step, the impedance target is the sim's FK of the
  interpolated joints (a copy of the model data), the posture reference is the joints, and J7 is the joints' roll. B
  then approaches the turn grasp at the estimated cube, turns, backs out and follows the path reversed.
- Audit only: G2's per-move checks (two_arm.run) and the independent oracle (`cube_logic.infer_move`: the observed
  move equals the commanded one, and the state equals the expected state). A failed oracle stops the tour.

### B's transits for the ±y turns (`turn_plan.py`; static kinematics; `results/turn_plan.json`; `FACT`)
- Two plans cover the four ±y turns (L and B from −y; R and F from +y: the same world grasps).
- Start: B's handoff pre-grasp at +x in the sim's posture (`SIM_QB_PRE`, TwoArm.q0B at t0, layout only). The
  planner's own IK lands in the other elbow branch for the same pose; `tour.py` asserts the sim's posture is in the
  plan's IK branch (within 0.1 rad; the straddle hold's pre-grasp, 11 mm deeper, differs by 0.044 rad) before
  following a plan. A first check at 2e-3 rad stopped both straddle tours of `turn_dev2/` at the start (harness error,
  no simulation step).
- Path: move up 80 mm, joint-space swing to 80 mm outside the turn approach pose, Cartesian move in to the approach
  pose (40 mm out). The return is the same path reversed.
- Clearance rule: per class, min(15 mm, A's holding grasp alone). A's holding grasp alone has robot–cube 14.7 mm (A's
  non-pad finger parts near the cube), whatever B does. The straight moves out of and into the pre-grasp poses are also
  judged against their end poses.

| Side | Turn grasp | Joint margin | Swing: arm–arm / self_B / robot–cube | Quarter-turn sweep (±90°) |
|---|---|---|---|---|
| −y | COAX-c1:n−y:y+x | 65.6° | 60 (cap) / 20.8 / 14.7 (A's grasp) mm | 14.7 mm (A's grasp); margin 65.6° |
| +y | COAX-c1:n+y:y+x | 66.8° | 60 (cap) / 20.8 / 14.7 (A's grasp) mm | 14.7 mm (A's grasp); margin 66.8° |

### First turns (reserve seed 29899 and `turn_dev1/`; `FACT`)
- **Smoke runs (`turn_smoke/`, 29899 one-layer):**
  - U at t0: the oracle observed U; all G2 per-move checks pass; turn error −0.06°.
  - L after handoff 2 (the first ±y transit): the oracle observed L; all checks pass; turn error −0.14°; core rotation
    in A's grip 0.58°; no judged contact; state matches the expected state.
- **D after handoff 6, four tours (`turn_dev1/`):**

  | Seed | Result | Turn error | Core rotation in A's grip | End world offset |
  |---|---|---|---|---|
  | 29899 one-layer | 10/10, state as expected | −0.06° | 0.40° | 1.96 mm |
  | 29878 one-layer | 10/10, state as expected | +0.02° | 0.42° | 1.99 mm |
  | 29889 straddle | **stopped at the turn** | — | 1.32° | — |
  | 29890 straddle | **stopped at the turn** | — | 1.57° | — |

  - Straddle (negative result, my error): B's turn grasp used the handoff hold depth (25 mm, across two layers).
    G2's F/T stop fired 2.6° into the turn (|τz| 1.10–1.11 N·m against 1.0). Safe stop; no judged contact; no
    unsupported steps.
  - Fix (in `tour.py` since this run): B's turn grasp is always at one-layer depth.
  - No judged contact on any tour; no unsupported steps.

### D after handoff 6 with the one-layer turn grasp (`turn_dev3/`, reserve seeds; `FACT`)
- `turn_dev2/`: both straddle tours stopped at B's posture check (harness error, no simulation step; check loosened to
  0.1 rad). Its one-layer tours were killed by host memory pressure and not saved.
- First `turn_dev3/` launch died at start-up (processes started from a `wsl ... &` call end when that call ends); rerun
  detached (`setsid nohup`). Records are from the rerun only.

| Seed | Result | Turn error | Core rotation in A's grip | Non-target drift | Cubie pen. | End world offset (x, y, z) |
|---|---|---|---|---|---|---|
| 29889 straddle | 10/10, state as expected, all G2 checks pass | +0.12° | 0.82° | 0.26° | 0.12 mm | 0.56, 1.81, −0.18 mm |
| 29899 one-layer | 10/10, state as expected, all G2 checks pass | −0.06° | 0.40° | 0.11° | 0.10 mm | 0.02, 1.96, −0.01 mm |

- Both: oracle observed D; peak |τz| at B's F/T 0.15–0.16 N·m (guard 1.0); no judged contact; no unsupported steps;
  no audit violations; online A2/I1 pass at every handoff; no safe stop. ~65–69 min wall each.
- The straddle fix holds on this seed: core rotation in A's grip 0.82° (turn_dev1 stopped at 1.32–1.57°).
- Log-only monitor fires, re-evaluated under dev3 (P-177; the run itself logged under dev2 because `signals.ACTIVE` was
  not switched at step 3; `turn_dev3/tour_summary.json` is the dev3 evaluation):
  | Handoff | 29889 straddle | 29899 one-layer |
  |---|---|---|
  | 3 (B receives) | A5-tau 0.114 N·m | A5-tau 0.212 N·m |
  | 5 | A7e | A7e |
  | 8 (after the turn) | A3-end @R3 | — |
  - Handoffs 1–5 come before the turn; the A5-tau values at 3 equal tour_dev6's for these seeds (same run up to then).
  - Under dev2 (as logged) there were also A7e at 3 and 9, A1-track at 7 (straddle) and A5-rate 20.8 N/s at 7
    (one-layer); dev3's A7e vertical-pad point, A1-track window and 25 N/s limit remove them.
- Limits: two reserve seeds (used before), one turn per tour; not a pilot.

### Full tour with six turns (`turn_dev4/`, `--turns 0:U,2:L,4:R,6:D,8:B,10:F`, reserve seeds; `FACT`)
Both tours: 10/10 handoffs, 6/6 turns, oracle observed each commanded move, final state as expected, all G2 per-move
checks pass on every turn, no safe stop, no unsupported steps, no judged contact, no audit violations, no jam stop.

| Turn (after K) | Side | 29889 straddle: error / core rot. in A / non-target drift / peak \|τz\| | 29899 one-layer: same |
|---|---|---|---|
| U (0) | +x | −0.01° / 0.32° / 0.10° / 0.11 N·m | −0.06° / 0.21° / 0.12° / 0.18 N·m |
| L (2) | −y | −0.21° / 1.11° / 0.48° / 0.28 N·m | −0.09° / 0.80° / 0.21° / 0.22 N·m |
| R (4) | +y | −0.04° / 0.59° / 0.30° / 0.41 N·m | +0.28° / 0.86° / 0.40° / 0.43 N·m |
| D (6) | +x | −0.18° / 0.35° / 0.08° / 0.13 N·m | −0.02° / 0.15° / 0.10° / 0.12 N·m |
| B (8) | −y | −0.01° / 0.77° / 0.20° / 0.20 N·m | +0.08° / 0.66° / 0.19° / 0.16 N·m |
| F (10) | +y | +0.21° / 0.55° / 0.29° / 0.36 N·m | +0.21° / 0.37° / 0.14° / 0.36 N·m |

- ±y turns (B on a planned transit) have larger core rotation in A's grip (0.37–1.11°) and peak |τz| (0.16–0.43 N·m)
  than +x turns (0.15–0.35°, 0.11–0.18 N·m). Guard 1.0 N·m.
- End world offset (x, y, z): straddle 0.97, −0.13, −0.67 mm; one-layer 0.06, 0.14, −0.82 mm. Wall 121 / 109 min.
- Log-only fires under dev3 (P-177; logged under dev2; `turn_dev4/tour_summary.json` is the dev3 evaluation): A7e at
  handoff 5 (straddle) and 7 (one-layer); nothing else. Under dev2 there were also A1-track @H1 at 1 and 7 (straddle)
  and A7e at 3 and 9 on both. No A5-tau (the U turn at t0 changes the path, so handoff 3 differs from turn_dev3).
- Limits: two used reserve seeds, development only; not a pilot or a pre-registered result.

### Step-3 pilot on fresh seeds (P-177; UNSCORED; assignment recorded before use)
- Seeds (P-174 block, extended to step 3 for these four only): 28124 one-layer, 28125 straddle, 28126 one-layer,
  28127 straddle. Unused anywhere before this entry.
- Code: as turn_dev4 (`0d06de0`) with `signals.ACTIVE = "dev3"`; `--turns 0:U,2:L,4:R,6:D,8:B,10:F`; output
  `turn_pilot/`. Two tours at a time.
- Reported per tour: handoffs, turns (oracle, G2 per-move checks), final state, safe stop, judged contact, unsupported
  steps, core rotation in A's grip, end world offset, dev3 log-only fires (incl. A5-rate max: P-176's first-fresh-seed
  check of 25 N/s).
- Any oracle failure, safe stop, harness error or judged contact is reported to the user before more fresh seeds are used.

#### Result (`turn_pilot/`, all four tours; `FACT`)
Every tour: 10/10 handoffs, 6/6 turns, oracle observed each commanded move (U L R D B F), final state as expected and
valid, all G2 per-move checks pass on every turn, no safe stop, no jam stop, no unsupported steps, no judged contact,
no audit violations, no harness error, online A2/I1 pass at every handoff. The stop rule did not trigger.

| Seed | Turn errors (U, L, R, D, B, F) | Max core rot. in A's grip | Max non-target drift | Max peak \|τz\| | Max cubie pen. | End world offset (x, y, z) | Wall |
|---|---|---|---|---|---|---|---|
| 28124 one-layer | −0.15, +0.12, +0.31, +0.08, +0.07, +0.16° | 0.77° | 0.34° | 0.45 N·m | 0.15 mm | 0.34, 0.05, −0.68 mm | 95 min |
| 28125 straddle | −0.01, −0.05, +0.02, −0.13, +0.08, +0.09° | 0.67° | 0.50° | 0.39 N·m | 0.14 mm | 0.39, −0.26, −0.78 mm | 99 min |
| 28126 one-layer | +0.05, +0.10, +0.17, +0.12, +0.02, +0.09° | 0.83° | 0.22° | 0.37 N·m | 0.14 mm | −1.09, 0.17, −0.67 mm | 98 min |
| 28127 straddle | −0.08, −0.12, −0.11, −0.25, −0.07, −0.02° | 0.72° | 0.47° | 0.42 N·m | 0.15 mm | 1.33, −0.19, −0.70 mm | 102 min |

- Same pattern as turn_dev4: ±y turns (B on a planned transit) have core rotation in A's grip 0.30–0.83° and peak
  |τz| 0.15–0.45 N·m; +x turns 0.10–0.58° and 0.09–0.24 N·m. Guard 1.0 N·m.
- End offsets: |x| 1.09–1.33 mm on 28126/28127, 0.34–0.39 mm on 28124/28125; within the range of tour_dev6 and
  turn_dev4 (|x| up to 1.15 mm, |y| up to 1.27 mm). No criterion is registered for it.
- Log-only fires (dev3, as logged):
  | Handoff | 28124 one-layer | 28125 straddle | 28126 one-layer | 28127 straddle |
  |---|---|---|---|---|
  | 1 | — | A7e | — | A7e |
  | 3 | — | — | — | A5-tau 0.103 N·m |
  | 5 | — | A7e | — | A7e |
  | 7 | — | — | A7e | — |
  | 8 | — | — | — | A3-end @R3 |
  | 9 | — | A5-tau 0.104 N·m | — | — |
- A5-rate maximum over the 40 handoffs: 20.9 N/s (28126; next 18.7, 17.1, 15.7). Under dev3's 25 N/s no fire; under
  dev2's 20 N/s it would have fired once. This is P-176's first-fresh-seed check: it agrees with 25 N/s.
- A5-tau fires only on straddle tours, at 0.103–0.104 N·m against 0.1 (turn_dev3: 0.114–0.212 at handoff 3).
- Limits: four seeds, one fixed tour (D22 FIXED-coax, one turn per face, quarter turns only); unscored pilot, not a
  pre-registered result.
