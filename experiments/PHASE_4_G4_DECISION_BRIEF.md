# Phase 4 (G4) decision brief: handing the cube between the two xArm7 arms

**Status: DECISION BRIEF, 2026-11-28. Documents only.** Nothing has been simulated and no handoff code exists. The
user makes these choices. Each one becomes a decision only when the user approves it and it is recorded in
`docs/DECISION_LOG.md`. This brief condenses and checks decisions D-1 to D-9 of the design draft
[`PHASE_4_G4_HANDOFF_DESIGN.md`](PHASE_4_G4_HANDOFF_DESIGN.md) §7.2 ("HD" below). It does not replace the draft.

**Labels:**
- `FACT`: read from a cited file, or plain arithmetic on cited values.
- `INFERENCE`: this brief's reasoning.
- `ASSUMPTION`: taken without evidence.
- `RECOMMENDATION`: a suggestion for the user, not a decision.

**Sources (short names):**
- HD: the design draft.
- D22: `experiments/D22_face_reach/README.md`.
- L: `docs/research/G4_BIMANUAL_REGRASP_LITERATURE_2026-11-28.md`.
- P4: `phases/PHASE_4_BIMANUAL_AUTONOMY.md`.
- VP: `docs/VALIDATION_PLAN.md`.
- DL: `docs/DECISION_LOG.md`.
- G2R: `experiments/E8_scored_g2/G2_REPORT.md`.
- D23: `experiments/D23_admittance_q2/README.md`.
- D27: `experiments/D27_colour_reader/README.md`.
- RA: `experiments/G3_env/residual/residual_arm.py`.
- MS: `RUBIKNETIC_MASTER_SPEC.md`.

---

## 0. At a glance

| ID | Question | Recommendation | Needed before the first pilot? |
|---|---|---|---|
| D-1 | Tooling | FIXED (G2 tooling); SYM-P97 kept in reserve with stated triggers | **yes** |
| D-2 | Arm B's grasp while it holds the whole cube | test both C1 one-layer and C1 straddle (25 mm); prefer C1 if margins are similar | **yes** |
| D-3 | Second wrist F/T sensor on arm A | not now | no (follows from D-1) |
| D-4 | How the giver releases | position-target ramp | **yes** |
| D-5 | Return handoff (B→A) in the first pilot | keep it, judged separately | **yes** |
| D-6 | Does FIXED's holder swap count as G4's "role swap"? | yes, with the narrower meaning stated openly; rule before the G4 pre-registration | no (before the pre-registration) |
| D-7 | G4 pilot before G3 is evaluated? | design and unscored pilots in parallel; no G4 pre-registration, scored run or sign-off before G3 | **yes, first** |
| D-8 | Runtime alignment step | none unless the pilot shows more than about 1° | no (the pilot answers it) |
| D-9 | Experiment number and seeds | `D26_handoff_pilot`; seeds **29810–29899** (29800–29809 are already used) | **yes** |

## 1. Three points the design draft does not reflect (found while preparing this brief)

1. **Seeds 29800–29809 are already used** (`FACT`). HD §6 assumes the block 29800–29899 is unused and will never be
   used elsewhere. However:
   - D27 rendered G2 start draws on seeds 29800–29809. It developed on 29800–29801 and held out 29802–29809. D27 was
     committed after HD (58c1d4f; HD is 558c209).
   - The G3 residual README reports a G2 U trial on seed 29800. That trial was run during development, before RA moved
     G3's development block to 29900–29999.
   - RA's `SEED_BLOCKS` comment and `tests/test_g3_residual.py` say "G4 keeps 29800–29899". The G3 seed guard rejects
     29800–29899.
2. **G3 is past design** (`FACT`, DL). The environment is built and the dependencies are pinned (P-149). B0's failure
   rate is measured (P-150). A 50k-step SAC pilot was approved before the budget choice (P-151), and the training
   script is committed (6b0cdb3). HD's D-7 still says "G3 is still in design".
3. **MS D-09** reads "Initial stabilizer classical, turning arm RL-assisted; **eventual role swapping** and bimanual
   coordination" (`FACT`). HD does not cite it, and it bears on D-6.

---

## 2. The nine decisions

### D-1 Tooling for G4
**Context (`FACT`, D22 §2–§3; G2R §5–§6).** From G2's grasp only U can be turned, because arm A's pads clamp D, R
and L. Making all six faces turnable takes the following numbers of handoffs (h) and reorientations (r):
- **FIXED** (G2 tooling: A only holds, B only turns): 10 h + 1 r. Each face change costs exactly 2 handoffs.
- **SYM** (either arm can turn): 5 h + 1 r. Each face change costs exactly 1 handoff.

G2 validated the FIXED hardware (128/128 scored trials) but no regrasp.

| Option | Consequences |
|---|---|
| **FIXED** | **Risk:** arm B holds the whole cube by one layer (HD R1), and A's position-controlled closure pushes the cube through the mechanism (R2). **Extra validation:** the hold mechanics only, by the pilot. **Compute:** pilot about 1.0–1.5 h on 8 workers (HD §6.5). About 95 s of simulated time per tour; about 38 handoffs per 20-move solve. **Schedule:** no hardware change, and G2's turner, guard and controllers are reused. |
| **SYM-P97** (P-97 pads on both arms; role chosen by insertion depth) | Halves the handoffs (about 19 per solve; about 48 s per tour). **Needs:** a second F/T sensor on A (about 0.6 kg, +35 mm tool), a compliant controller and jam guard on A, a P-106-style turner pilot (P-97 shallow against C1), a D22 rerun, and G2-like turn re-validation for arm A. That is close to a partial G2 re-run, with its own pre-registration and review cycle (G2 needed 7 review rounds, P-121 to P-141). |
| SYM by tool changer, or regrasp on a stand | Unmodelled mechanisms, not evaluated (D22 Limitations). Not recommended now. |

**`RECOMMENDATION`:** FIXED, with SYM-P97 in reserve. FIXED starts G4 from a passed gate instead of a re-validation.
Its one specific risk can be tested in about 1–1.5 h. G4's pass criterion is "multiple varied face turns and role
transitions" (P4), not a handoff count. SYM's benefit appears mainly at G6: at p = 0.99 per handoff, a 20-move solve
succeeds 0.68 of the time under FIXED and 0.83 under SYM (HD §5.2, `p^n`). That comparison is better made with a
measured p.

**What would change it:**
- both FIXED hold variants fail the pilot for a mechanical reason (drop, layer separation, a layer turned by A's
  push);
- chained-handoff pilots give a per-handoff failure rate that 2 handoffs per face change makes untenable;
- D-6 is ruled to require a turner/stabiliser swap;
- the G6 compute budget cannot afford twice the handoffs (§5).

### D-2 Arm B's grasp while it holds the whole cube
**Context (`FACT`, HD §1.4, §5.1; G2R §1.2 via HD).**
- **C1 one-layer** (14 mm, D22's grasp): two layers hang. The U/E shear is 0.58 N and the moment about
  0.011 N·m, which is 2× and 4× the hang G2 validated.
- **C1 straddle** (25 mm insertion, G2-7 `two_layer` depth): one layer hangs, at 0.30 N and about 0.003 N·m, the same
  as G2's hang. G2-7 exercised this insertion only as a fault case, with arm A holding: 2 scored and 6 pilot trials,
  with no arm–arm and no non-fingertip contact. It was never used as a hold. Its clearance from A's next grasps
  (from ±y) is unchecked.

| Option | Consequences |
|---|---|
| C1 only | Simplest: one grasp depth throughout. If it fails, a second pilot round is needed. |
| Straddle only | Closest to the validated condition. Needs a D22 recheck first (about 20 min). `INFERENCE`: the straddle clamps U and part of E, so B cannot turn from it (that is G2-7's negative case). Before each turn B must therefore open, withdraw 11 mm and re-close: **one extra B regrasp per face change**, with its own time and failure chance. |
| **Both** (HD) | +25 trials (blocks B1 and B2), about 22–34 min on 8 workers. The choice is made by HD §5.4. |

**`RECOMMENDATION`:** test both in the same pilot, and run the D22 straddle recheck first. If C1 one-layer passes with
margins similar to the straddle's, keep C1, because it avoids the extra B regrasp per face change.

**What would change it:**
- the D22 recheck finds that the straddle collides with A's next grasps: drop block B and run C1 only, with SYM or a
  stand as the fallback;
- compute or code time is tight: run C1 first, and run the straddle only if C1 fails.

### D-3 Second wrist F/T sensor on arm A
**Context (`FACT`, HD §1.3).** Only arm B has an F/T sensor (P-114). Joint-torque estimates are too coarse for this
task: the J7 lag guard and the torque budget both failed (P-111, P-113). In FIXED, arm A is never compliant and never
turns, and every handoff involves B, so B's sensor witnesses every handoff. The gap: while A holds alone, a slow loss
of its grip shows only once A's aperture leaves its band.

| Option | Consequences |
|---|---|
| **Not now** | No model change. The gap above stays, and is measured by HD's signal-versus-truth log. |
| Add now | Adds about 0.6 kg and +35 mm to arm A's tool. A's kinematics, margins and clearances change, so D22 must be rerun, and the G2-validated configuration of arm A no longer holds. Useful only if A turns or becomes compliant. |

**`RECOMMENDATION`:** not now.

**What would change it:**
- SYM is chosen;
- the pilot's signal-versus-truth log shows A-grip events that A's aperture misses;
- a hardware plan needs a compliant arm A (D23: the real arm needs force measurement for admittance).

### D-4 How the giver releases
**Context (`FACT`, HD §2.3).**
- The gripper actuator is a position servo whose force is clamped. 20 N corresponds to a 0.02 rad position error.
- `set_grip_force` is documented as a parameter set *between* episodes.
- The ramped release found in the literature (G4-16) uses 0.3 N/s. From 20 N that would take 67 s, and it relied on
  fingertip sensors that Rubiknetic does not have.

| Option | Consequences |
|---|---|
| **Position-target ramp** (about 0.02 rad/s through the contact zone, so the force decays over about 1 s) | Changes no parameter. Matches the real G2 gripper's position plus force-limit interface. Risk: the decay profile depends on friction and pad compliance, so the pilot must log it. |
| Mid-trial force-setting change (20 → 10 N) | A change to an actuator parameter during a trial. It departs from the code's documented use and needs an audit rule and the user's approval. 10 N is the minimum, so a final open is still needed. |

**`RECOMMENDATION`:** the position ramp, with its rate as a pilot parameter.

**What would change it:**
- the pilot shows the force collapsing abruptly (much faster than the intended about 1 s);
- slip aborts A4/A5 fire often during the release (H4);
- the real gripper's documentation shows a supported runtime force command as the natural hardware path. This was
  **not checked** here.

### D-5 First pilot scope: keep or drop the return handoff
**Context (`FACT`, HD §6.2 step 6, §6.5).** In the return stage, A re-closes on the cube that B holds, at the same
grasp. B acts as a compliant giver with lowered stiffness, then releases. With G2's stiffness, a position-controlled
closure pushes at about 4 N per mm of offset (HD §1.4, R2). This is the risk specific to FIXED.

| Option | Consequences |
|---|---|
| A→B only | About 18 s simulated per trial; 65 trials take about 1.0 h. B→A stays untested until HD §6.6 step 1, which also needs A's transit planning. |
| **A→B plus return** | About 28 s simulated per trial; about 1.5 h. Needs one more controller mode: B as a giver with lowered stiffness normal to its axis. Tests R2 early, with no transit planning. |

**`RECOMMENDATION`:** keep the return stage and judge it as a separate handoff. A failed return must not void the A→B
result.

**What would change it:** if B's lowered-stiffness mode is not ready when the rest is, run A→B first and the return as
a short second pilot.

### D-6 What counts as G4's "role swap"
**Context (`FACT`).**
- VP G4 requires "regrasp, support transfer and role swap". P4's exit criteria say "role transitions".
- MS D-09 places "eventual role swapping" after "initial stabilizer classical, turning arm RL-assisted", and ties it to
  no phase.
- In FIXED, both arms take the holding role and support passes in both directions. Arm A never turns, and arm B never
  stabilises a turn.

| Option | Consequences |
|---|---|
| (a) **The holder swap counts** | FIXED can meet the item. The G4 pre-registration and report must say that "role swap" means exchanging the holder, giver and receiver roles, and that a turner/stabiliser swap (MS D-09) is **not demonstrated**. Risk: a reader may see this as defining the item away, so it must be stated openly. |
| (b) A turner/stabiliser swap is required in G4 | Forces SYM under D-1, with all of SYM's costs and schedule. |
| (c) Defer the ruling | The FIXED pilots can run meanwhile. Their sequencer, abort rules and metrics carry over to SYM; their hold results (C1, straddle) do not. |

**`RECOMMENDATION`:** (a), ruled before the G4 pre-registration and recorded in DL as an interpretation of VP, with
the limitation stated wherever G4 is cited. It is not needed before the first pilot.

**What would change it:** the user reads MS D-09 as binding on G4; or the SYM trigger of D-1 fires for another reason,
in which case (b) costs nothing extra.

### D-7 Running G4 pilots before G3 is evaluated
**Context:** see §4. **`RECOMMENDATION`:** run design and unscored pilots in parallel with G3. Do not freeze a G4
pre-registration, run a scored G4 trial or sign G4 off until G3 is evaluated. Record this in DL as "G4 preparation,
gate not started".

### D-8 Runtime alignment step
**Context (`FACT`).**
- G2 turns are validated only from starts within ±1° per face. G2's end misalignment was at most 1.064° (G2R §5–§6).
- A free M7 layer started 3–8° off snaps back to ≤ 0.5° within 1 s (G1 E1-5s, via HD §4).
- Before G5, the runtime cannot read layer angles. A wedged layer widens the receiver's aperture by about 0.9 mm per
  degree (HD A2).
- In the G3 format (3 U-family moves per episode), B0 failed in 0/6 episodes with a 3–4° bound, 5/14 with 4–5° and
  4/13 with 5–6° (P-150).

| Option | Consequences |
|---|---|
| **None now** (1 s settle at the end of each handoff, aperture band, G2's jam guard, an offline check before each turn) | No extra code or grasp cycles. Risk: turns after handoffs may start outside the validated ±1° (HD R9). The pilot's A3 block measures this. |
| Explicit `align` primitive now | Extra regrasp cycles before turns, each adding a chance of failure, plus unvalidated code. Built before any evidence that it is needed. |

**`RECOMMENDATION`:** none now. The pilot decides, using HD §4's rule:
- every cubie within about 1° after a handoff: add nothing;
- 1–3°: run G2-style turn trials from those starts;
- more, or wedges seen on the audit channel that the aperture misses: add an `align` primitive.

**What would change it:** the pilot data, as above. `INFERENCE`: G3's outcome also bears on this. If the residual
policy repairs 3–6° starts, larger post-handoff misalignment becomes tolerable for turns.

### D-9 Experiment number and seeds
**Context (`FACT`).** No `D26` directory exists (D25 and D27 do). Seeds 29800–29809 are used (§1 item 1).

| Option | Consequences |
|---|---|
| 29800–29899, as drafted | Shares start draws with D27 and with G3's development trial. Harmless for an unscored pilot, but it contradicts HD's own "never used elsewhere". |
| **29810–29899** | 90 seeds: the 65 trials (29810–29874) plus 25 in reserve (29875–29899; the draft had 35). The block table in HD §6.3 shifts by 10. |
| A new block elsewhere | Needs a survey of seed use across the repository, which was not done here. |

**`RECOMMENDATION`:** `experiments/D26_handoff_pilot/`, seeds 29810–29899. Record in DL that 29800–29809 were used by
D27 and by G3 development. A scored G4 run gets its own fresh block at pre-registration.

---

## 3. What must be decided before the first handoff pilot, and what can wait

**Before the pilot, in this order:**
1. **D-7**: whether any G4 pilot may run now. Every other decision depends on it.
2. **D-1**: FIXED for the pilot. This sets what code is written.
3. **D-2**: test both holds. This sets the blocks and triggers the 20-minute D22 straddle recheck, which runs first.
4. **D-4**: the release method. This sets the handoff sequencer.
5. **D-5**: the return stage. This sets the scope and the extra controller mode.
6. **D-9**: the number and seeds, with the 29810 start.
7. Not one of D-1 to D-9: approve, or amend, HD §6.3's blocks and §6.4's pass signals. They are proposals, and they
   must be stated before the pilot runs.

**Can wait:**
- **D-6**: before the G4 pre-registration, and before tour code beyond this pilot is written. Cost of waiting: if it
  is later ruled (b), the hold results become reference data only.
- **D-3**: follows from D-1. Revisit it only if the SYM trigger fires.
- **D-8**: the pilot's own question.

## 4. Dependency on G3 (D-7)

**`FACT`:**
- P4 lists "G3 RL experiment evaluated (RL can be neutral or negative; hierarchy may choose classical skill where
  better)" as a prerequisite.
- CLAUDE.md: "No phase advancement without a signed-off gate in `docs/VALIDATION_PLAN.md` and an update to
  `docs/DECISION_LOG.md`".
- MS D-12: "dependent phases cannot be marked passed early".
- VP itself states no ordering beyond the gates.
- Precedents for unscored work on a later phase: D22 (G4 kinematics), D21 and D27 (G5 cameras and colour), and HD
  itself. Each counted toward no gate.
- G3's long runs: a 50k-step SAC pilot comes first (P-151). The full P-146 plan needs about 6 days of computing on
  8 environments (P-150).

**`INFERENCE`:**
- **What the plan allows in parallel:**
  - design documents;
  - handoff code with unit tests and controller-blindness tests;
  - unscored pilots that count toward no gate and edit no frozen file.
- **What it does not allow before G3 is evaluated:**
  - freezing a G4 pre-registration;
  - a scored G4 run;
  - ticking a G4 checklist item;
  - signing G4 off.

  Doing any of these early would need a change request amending P4's prerequisite.
- **Why G3 matters to G4:** the choice of turn skill (B0 alone or B0 + residual). A handoff-only pilot contains no
  turn, so its result does not depend on G3's outcome. Later tours with turns should use B0 and stay unscored until
  G3's verdict.
- **Compute conflict:** both run on one CPU (MS D-11). A pilot of 1–1.5 h on 8 workers alongside G3 training would
  slow both. It would also distort G3's wall-time figures, which VP G3 requires to be reported, and G2's scored run was
  timed with other work paused. Schedule the pilot in a gap, for example while the user reads the SAC pilot's learning
  curve to set the budget (P-151), or run it with fewer workers and log the contention.

| Option | Consequences |
|---|---|
| Wait for G3's evaluation | No conflict. G4 is idle for at least the SAC pilot, about 6 days of training, the evaluation and G3's pre-registration. |
| **Parallel design and unscored pilots** | G4's mechanical unknowns (R1, R2, R3) are found early, and the code is ready when G3 ends. Needs a DL entry and compute scheduling. |
| Amend the prerequisite | A formal change request. Not justified: the handoff pilot does not need G3 at all. |

## 5. Interactions with G5 and G6

**G5: views across regrasps.**
- `FACT` (D27): the three-camera rig could not determine the state in 9/24 held-out snapshots. 4–5 facelets on edges
  near arm A's grip (DL fully hidden, DF/FL partly hidden) stay ambiguous even with perfect colours. Fusing views across
  a U turn did not help, because U does not move those cubies.
- `FACT` (D27): its three listed remedies are a fourth camera, reading the state before A grasps, and accumulating
  evidence across regrasps.
- `INFERENCE`: in FIXED, the solo hold after every A→B handoff leaves the faces under A's pads uncovered, so regrasps
  naturally expose the hidden edges.
- `INFERENCE`: fusing views across a handoff assumes the handoff left the logical state unchanged. G4 checks that only
  offline; at runtime it is a G5 verification step. D27's temporal fusion likewise assumes the commanded move happened.
- `RECOMMENDATION` (cheap if decided before coding): make the pilot records keep enough state at the end of each
  settle (H6) and solo hold to re-render D27's camera views offline. The renders would be labels only, never a
  controller input. A later "views across regrasps" study could then run without new simulation. Add no cameras to the
  pilot.

**G6: a solver that prices the robot's cost.**
- `FACT` (DL P-148, pending): G6's order (classical solves first, then the RL variant on the same scrambles) and its
  solver choice are still open. The choice is between the own two-phase solver with post-processing and a robot-cost-
  aware search that prices handoffs, "with handoff costs from the G4 pilots".
- `FACT` (D22): face-to-face cost is always 2 handoffs in FIXED and always 1 in SYM with coaxial grasps.
- `INFERENCE`: under either tooling with coaxial grasps, the handoff cost per face change is constant. A solver never
  turns the same face twice in a row, so handoffs scale with move count, and a shorter solution (half turns counted as
  one move) is already cheaper. A cost-aware search could gain only from:
  - reorientations (D22's README does not report per-pair reorientation counts);
  - per-grasp differences in time or margin;
  - under the straddle grasp, the extra B regrasp (D-2).

  So G6's solver choice depends partly on D-1 and D-2.
- **What G6 needs measured** (`RECOMMENDATION`: log all of these from the first pilot):
  - per-handoff simulated and wall time, as median and maximum;
  - retries and their time cost;
  - alignment growth per handoff;
  - reorientation time and failures (from the chained pilots);
  - a per-handoff failure rate with an exact bound.

  The first pilot fixes the times but not the failure rate. With 0 failures in 30 nominal handoffs, the 95 % upper
  bound is 9.5 %. A 1 % bound needs at least 299 failure-free handoffs (HD §5.2).
- **Compute** (`INFERENCE`, arithmetic):
  - 100 G6 solves × about 38 FIXED handoffs × 9.5 s ≈ 36,100 s of simulated handoff time.
  - At G2's real-time factor of 0.043, that is about 233 process-hours, or about 29 h on 8 workers.
  - This covers handoffs only, before turns, transits and reorientations. SYM would take about half.

## 6. Recommendations in one line each
- **D-1:** FIXED tooling; SYM-P97 in reserve, triggered by mechanical failure of both holds, a too-low per-handoff
  rate, or a D-6 ruling for a turner/stabiliser swap.
- **D-2:** test C1 one-layer and C1 straddle in one pilot, after the 20-minute D22 straddle recheck; prefer C1 if
  margins are similar (the straddle adds one B regrasp per face change).
- **D-3:** no F/T sensor on arm A for now.
- **D-4:** release by a position-target ramp, never by a mid-trial force-setting change.
- **D-5:** keep the B→A return in the first pilot, judged separately.
- **D-6:** the holder swap counts as G4's role swap, with "turner/stabiliser swap not demonstrated" stated openly;
  rule before the G4 pre-registration.
- **D-7:** run G4 design and unscored pilots in parallel with G3, scheduled outside G3's timed runs; no G4
  pre-registration, scored run or sign-off before G3 is evaluated.
- **D-8:** no runtime alignment step unless the pilot shows more than about 1°.
- **D-9:** `D26_handoff_pilot`, seeds 29810–29899 (29800–29809 already used by D27 and G3 development).
- **G5:** keep enough state to re-render camera views offline after each handoff.
- **G6:** log per-handoff time, retries and alignment growth from the first pilot.
