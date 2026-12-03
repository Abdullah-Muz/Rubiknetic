# Phase 4 (G4): where the RL component goes, and how it is chosen (PROPOSAL)

**Status: PROPOSAL, 2026-12-02 (P-166 (3)). Documents only.** Nothing here is decided until the user approves it and
it is recorded in `docs/DECISION_LOG.md`. This is an addendum to
[`PHASE_4_G4_DECISION_BRIEF.md`](PHASE_4_G4_DECISION_BRIEF.md) ("the brief", D-1 to D-9, still unapproved). It
does not replace the brief.

**Labels:** `FACT` (read from a cited file), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## 0. Why this exists

- `FACT` (MS §"done"): v1 needs "(c) a tested residual RL component with an honest classical comparison".
- `FACT` (P-166): G3's comparison closed as neutral. B1c removed G2's failure cause (0/58 on S). The stress regions
  then failed their gates at 80 N and 57 N. The VALIDATION_PLAN G3 checklist is not ticked: no SAC policy was trained
  and held-out evaluated on a qualifying region.
- `FACT` (G3 RCA, `G3_env/G3_RCA_AND_PRACTICE_REVIEW.md`):
  - The time went on manufacturing room for RL after the classical fix.
  - The remaining failures under arm-A pushes come from closed-chain internal force: the cube pivots in arm A's pinch
    about the pad normal.
  - The textbook remedy for that is classical.
- `INFERENCE`: (c) is still open. G4 is the next place where the task, not an added stress, can create failures.

## 1. Decisions asked of the user

### R-1 Does P-166 count as "G3 evaluated" for Phase 4?

- `FACT`: `phases/PHASE_4_BIMANUAL_AUTONOMY.md` lists "G3 RL experiment evaluated (RL can be neutral or negative;
  hierarchy may choose classical skill where better)" as its prerequisite.
- `FACT`: CLAUDE.md says "no phase advancement without a signed-off gate".

**`PROPOSAL`:**
- The user signs P-166 off as "G3 evaluated, neutral", which meets P4's prerequisite.
- The VALIDATION_PLAN G3 checklist stays as written and unticked, and (c) is carried into G4 (R-3).
- The brief's D-7 (G4 pilots in parallel with G3) becomes moot.

**Alternative:** keep G3 formally open. Then G4 can only run unscored pilots, with no pre-registration, no scored run
and no sign-off. Those are the same limits D-7 sets, until (c) is met in G4.

### R-2 Settle the brief's D-1 to D-9 before the first pilot

- These are unchanged from 2026-11-28, and the D-7 recommendation no longer applies (R-1).
- The ones needed before the first handoff pilot are D-1, D-2, D-4, D-5 and D-9.
- **`PROPOSAL`:** take the brief's one-line recommendations (§6) as the starting point. The user can approve them
  together or one at a time.

### R-3 Choose the RL skill by measurement, not by manufacturing room

This applies the process rules adopted in P-166 to G4. **`PROPOSAL`:**

1. **Classical first, on the task's natural distribution.**
   - The D26 handoff pilot (brief D-9) runs with no added stress.
   - Then chained tours (handoff → B1c turn → return) on pilot seeds.
   - Each skill's classical failure rate is logged with a Wilson interval: grasp, handoff closed-chain phase,
     release, turn after handoff, and reorientation.
2. **Root cause from traces, before any statistics.**
   - Each failure cluster gets a per-step trace probe, as in `G3_env/diagnostics/rca_dist/probe.py`.
   - The mechanism is named, and the probe must reproduce the record.
3. **Classical remedy next.**
   - For each mechanism, name the textbook classical remedy and its cost.
   - If it is cheap (under about 1 day), implement and pilot it; it becomes that skill's classical baseline (B4).
4. **An RL candidate qualifies only if** the skill's failure rate on the natural distribution, under the best classical
   controller available:
   - is still at least 10 % (Wilson lower bound above 5 %); and
   - its traced failures are within the residual's authority, shown by the CMA-ES oracle design of
     `G3_env/diagnostics/oracle_dist80/FROZEN.md`, reused unchanged except for the skill.
5. **If a skill qualifies:** a pre-registered SAC residual vs classical comparison on that skill.
   - It uses G3's machinery (residual hook, P-164 endpoints, McNemar, Wilson intervals, held-out bank).
   - It is reported against the VALIDATION_PLAN G3 checklist, so (c) and that checklist close together.
6. **If no skill qualifies once the classical G4 pilots end:** RL is reported as neutral for v1, with the G3 and G4
   evidence. Whether that satisfies (c), or whether to look at G5 recovery, is the user's call. This outcome is stated
   now, before any G4 data, so it cannot be chosen after the data.

### R-4 Prime candidate (a hypothesis to test, not a choice)

- `INFERENCE`: a handoff has a phase where **both arms hold the cube**. That is the same closed chain whose internal
  force caused G3's failures under pushes (the RCA's mechanism).
- Any position mismatch between the arms during transfer loads arm A's pinch in torsion. Here it comes from the task
  itself, not from an added stress.
- **Classical remedy first:** regulate the internal force with arm B's wrist F/T. The candidates are an admittance or
  object-impedance loop, tested for stability in D23.
- **RL second:** only for what that leaves behind.
- **Other candidates, in order:**
  1. Turns after handoffs, from post-handoff misalignment (brief D-8). `FACT`: B0 failed 9 of 27 episodes started
     4–6° off (P-150), while B1c failed 0 of 58 on S (≤ 6°). This is likely to be small with B1c.
  2. Recovery decisions under camera-derived state (G5). This is RL's classic regime, but it lies later.

### R-5 Budget and stop rules

**`PROPOSAL`:**
- **Classical G4 pilots and RCA (R-3 steps 1–3):** at most about 5 compute days.
- **RL comparison, if one qualifies:** P-164's cap of about 5 compute days.
- **Any target-rate level:** use a single pre-registered model-based design, such as a logistic dose–response fit,
  not serial fixed-level gates.
- **One question per change:** each pilot report ends in a one-line decision for the user.

## 2. Inputs still pending

- The **pad torsional-friction sensitivity** (P-166 (2), `G3_env/diagnostics/rca_torsion/`), currently running.
- If outcomes move substantially, a pad-torsion calibration decision comes before D26. The parameter governs the grasp
  mode that the handoff loads.
