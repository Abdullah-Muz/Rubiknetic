# G3: where RL can still be compared honestly if B1 is near-perfect (DECISION BRIEF, DRAFT, 2026-11-30)

**Status (2026-12-01):** updated with the P-159 and P-162 results; see "Update 2026-12-01" below. Still a draft:
nothing in it is decided.

**Original status (2026-11-30):** decision brief only. No simulation was run and no code, specification, pre-registration or decision record
was changed. The P-159 fresh-seed check of the cage start is **still running**; its partial records were deliberately
**not read** for this brief (see §3). Every option here is conditional on that check and on the user's approval.
Labels: `FACT` (repository record or verified source), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. Nothing is a
`VALIDATED_RESULT`.

**Inputs:** `docs/research/G3_ROOT_CAUSE_SYNTHESIS_2026-11-30.md` [RCS]; `docs/research/G3_PILOT_DECISION_MATRIX_2026-11-29.md`
[PDM]; `docs/research/G3_PLATEAU_FAILURE_FOCUSED_RESEARCH_2026-11-30.md` [PFR, source IDs P01–P41];
`experiments/PHASE_3_G3_DESIGN.md` [DS]; `experiments/PHASE_3_G3_ENV_SPEC.md` [ES]; `experiments/D24_b0_stress_map/README.md`
[D24]; `experiments/G3_env/b0_rate/README.md`; `experiments/G3_env/diagnostics/squaring/SQUARING_REPORT.md` and
`fresh_check/FROZEN.md`; `docs/DECISION_LOG.md` P-145–P-159; `docs/VALIDATION_PLAN.md` G3; `docs/RL_EXPERIMENT_SPEC.md` [RS];
`RUBIKNETIC_MASTER_SPEC.md` [MS] §2, §8, §11.

**Naming note (`FACT`, needs a decision):** P-146 D5 already defines **B1 = classical + random residual** (negative
control). RCS/P-158/P-159 use "B1" for the cage-start controller. This brief writes **B1c** for the cage controller and
keeps B1 for the random-residual control. See question Q7.

## Update 2026-12-01 (after P-159, P-160, P-162). Sections 0–6 below are left as written on 2026-11-30

**What has changed (`FACT`, records cited).**
- P-159 (`54ca848`): the cage start passed its fresh-seed check, 36/36 against B0's 32/36.
- P-160 approved the name **B1c** for the cage controller. B1 keeps its P-146 D5 meaning (random-residual control),
  so **Q7 is settled.**
- P-160 also asked for the cage's axial offset to be reduced. That fix is **B1c = pre1**: the cage start plus a
  re-centre of arm A before the stand drop (`85735ec`).
- P-162 (`d53ddc5`) checked pre1 on fresh seeds: **HOLDS**, 38/38 against B0's 33/38 (5 fixed, 0 broken). It voids
  the same 12/140 starts as B0, and its t0 offset matches B0's to 0.06 mm.
- B1c per-move maximum core rotation on the 38 paired episodes: p95 0.64°, max 0.72°, against G2's 2° limit.
  B0's: p95 2.28°, max 4.22°.

**B1c's failure rate on S is now known, and it is below D1's band.**
- `FACT`: on S, pre1 has 0 failures in 58 valid full episodes (20 dev, 38 fresh). Adding the P-159 cage (a different
  start, without the re-centre) gives 0 in 94.
- `INFERENCE`, exact Clopper–Pearson upper bounds on the failure rate (two-sided 95 %):
  - 9.3 % from the 38 fresh episodes alone;
  - 6.2 % from all 58 pre1 episodes;
  - 3.9 % if the 36 cage episodes are pooled in.
- For comparison, B0 fails 21 of 127 valid episodes over the same kind of seeds (P-150 9/33, P-159 4/36, P-162 5/38,
  dev 3/20): ≈ 17 %.
- So, by §1.3, **an RL vs B1c comparison on S cannot show a gain at any affordable size.** Expected failures in a
  100-start bank are ≤ 6, and RL would have to fix every one of them with no breaks.
- Direction (d), core-rotation margin, has little room left too. B1c's worst move uses 0.72° of a 2° limit. Peak
  F/T and slip under B1c have not yet been summarised; they are in the records.

**Integrity note on §3 item 3 (`FACT`).**
- §3 item 3 asked for the framing rule ("does B1c leave room on S?") to be fixed **before** B1c's rate was known.
  That did not happen: Q1 was never answered, and the rate is now known.
- `INFERENCE`: for S itself this no longer matters. 0/58 sits below any threshold X that §1.3 or D1 could justify
  (D1's band starts at 10 %), so every reasonable X gives the same answer: **S leaves no room for RL over B1c.**
- What can still be protected is the **next** choice. Selecting a stress region must be fixed before any B1c stress
  map is run, and no RL policy may be run on a candidate region (§3 items 2, 4).

**Revised recommendation (`PROPOSAL`; replaces the order in §4).**
1. **The user answers Q2–Q6 now, before any B1c stress data exists.** That means: the stress axes and their ranges,
   the comparator, the endpoints, the G3 compute cap, and whether the reduced scored comparison is enough for the gate.
   Q1 is replaced by the selection rule in step 2.
2. **Pre-register a B1c stress map** (UNSCORED, pilot seeds, about 2–3 h for 100–125 episodes). It runs B1c and B0
   only, over the pre-listed axes, with the selection rule written beforehand. The suggested rule re-uses D1: pick
   the region where B1c fails 10–50 % from causes arm B can reach. If no axis gets there within its listed range,
   apply (e).
   - Free pilot seeds: 50540–50599 and 50700–50999. 40000–43099 stay reserved.
   - Axis code still to write: a1 needs only an override range. a4 (disturbances) needs a P-16-audited force law and
     tests, about a day. a5 (faster roll) creates a new baseline variant.
3. **B1c G2-style re-validation**: propose it once B1c is confirmed as the G3 baseline, which is true in every path
   except a pure B0-only (e). The draft `PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md` still uses the old name "B1" and
   predates pre1. It needs updating before it is proposed.
4. Unchanged: continuous secondaries in every path (§4 item 3); the CMA-ES authority oracle before any training on a
   chosen region (§4 item 2); squaring-stage RL deferred (§4 item 5).
   - (b) has even less room now. B1c's δ0 is 0.30° median and 0.62° p95 over 140 fresh starts, against B0's 0.55° and
     2.51°.

## 0. Summary

1. `FACT`: G3's gate is "a scientifically honest reproducible comparison, not necessarily an RL win", but its
   checklist still requires a SAC residual trained with logging and **evaluated on held-out starts** next to B0 and a
   random-residual control. The two pilots are UNSCORED, so none of the checklist's evaluation items is ticked yet.
2. `INFERENCE`: if B1c fails only a few percent of the P-148 distribution S, a paired comparison on S **cannot**
   show an RL gain at any affordable size (§1.3), so "RL vs B1c on S" is a foregone null, not a test.
3. `INFERENCE`: the approved method already answers most of this: P-146 D1 defined G3's distribution as **where the
   baseline fails about 10–50 %**, chosen from an unscored stress map. Re-running D1 for B1c is the same procedure,
   not a new one. The integrity risk is in *how* and *when* the new region is chosen (§3), not in doing it.
4. `PROPOSAL` (ranking in §4): (1) fix the framing rule **now, before B1c's rate is known**; (2) a B1c stress map
   over pre-listed axes plus a residual-authority oracle, then RL on the region it finds; (3) continuous
   contact-quality endpoints as pre-registered secondaries in every case; (4) an honest neutral/negative G3 as the
   pre-registered fallback; (5) RL on the squaring stage deferred.

## 1. Context (`FACT` unless marked)

### 1.1 What is known
- B0 on S (misalignment U(±m), m ~ U(3°, 6°), 3 U-family moves, screened starts): 24/33 pass; all 9 failures core
  rotation; 0/6 fail at m 3–4°, 9/27 at 4–6° (P-150). Pilot 1 and pilot 2 fixed 0 of B0's 9 failures (P-154, P-158).
- Root cause (`INFERENCE`, strong, post hoc): a yaw δ0 of the cube at t0 that arm B's ±3 mm / ±2° / ±1.5° residual
  cannot reach; privileged oracles also failed [RCS §2].
- Cage start, post hoc seeds: 15/15 vs B0 6/15; δ0 1.58–3.34° → 0.19–0.66°; known risk: axial t0 offset up to
  2.85 mm against the 3 mm void limit (P-159). The fresh-seed check (rule fixed in P-159) is running.
- D24 (B0, 3-move "U U′ U2", 125 trials): robust to grip 10–50 N, insertion depth ±3 mm, friction ≥ 0.44,
  misalignment ≤ ±5°; offsets to 5 mm fail only G2's start rule. Failure edges: misalignment ±5.5–6° (partly start-
  sequence penetration before arm B acts) and friction 0.40–0.42 (causality timing at the U2 grasp, turns correct).
- **Not tested by D24 or anything else:** F/T or joint sensor noise beyond ES Q7's σ_F = 0.1 N `ASSUMPTION`, external
  disturbances, cube mass, magnet strength, faster rolls, combined factors, misalignment > 6°, and any of it under B1c.
- Core-rotation rate follows layer speed (r 0.76–0.84 within a move) [RCS §1.2]. Roll = cosine ramp, 1 s per quarter
  turn; phase timing is fixed by G2's schedule and "gripper force and timing are not learned" (P-146 D2) [ES §2.2].
- RS's research question (initial commit `2102707`, 2026-11-12, before any result) already names "physically verified
  face-turn success, **contact robustness, or execution cost** under held-out poses, **friction variation and
  disturbances**". MS §2: RL "can yield more robust contact-based cube turns ... Outcomes may be negative." MS §8:
  "Start one RL-assisted 90° face turn, while the stabilizer uses classical control."

### 1.2 Cost anchors (`FACT` from records; `INFERENCE` where derived)
- One 3-move episode ≈ 215 decisions; ≈ 8–10 worker-minutes with 8 in parallel; ≈ 2.5–2.65 decisions/s on 8 workers.
- D24: 80 three-move trials in 6,239 s, 45 in 3,410 s on 8 workers → **≈ 75–80 s wall per episode** (`INFERENCE`).
- 50k training steps ≈ 6 h environment time; pilot 2 took ≈ 13 h wall with the learner. 2e5 steps ≈ 21–25 h per seed;
  P-146's 3 SAC + 3 PPO seeds ≈ 6 days (P-150).
- A paired evaluation bank of n starts × k arms ≈ n·k × 78 s on 8 workers, e.g. 100 starts × 4 arms ≈ 8.7 h
  (`INFERENCE`).

### 1.3 Statistical room (`INFERENCE`, arithmetic)
- Exact two-sided McNemar: 6 fixed / 0 broken gives p = 0.031; 5/0 gives 0.063; 8/1 gives 0.039. So the bank must
  contain clearly more than 6 baseline failures that RL could fix.
- Expected baseline failures = f·n. At f = 3 % (≈ 1/33) n ≥ 200 gives ≈ 6 failures, and RL would have to fix all of
  them with no breaks: ≈ 4.3 h per arm just to evaluate, for a test that is almost certain to be null.
- At f = 20–40 % (D1's band) n = 60–100 gives 12–40 failures: a real test (≈ 1.3–2.2 h per arm).

## 2. Candidate directions

Each item: **RL could improve** / **B0, B1c now** / **evidence** / **compute** / **touches**.

### (a) Harder or broader start/task distribution where B1c still fails
- **(a1) Larger misalignment (> 6°, or m ~ U(4°, 8°)).** *RL could improve:* if B1c's remaining failures move to a
  mechanism arm B can influence (roll alignment, grasp), a setpoint residual has room. *Now:* B0 fails from m ≥ 4°;
  B1c untested beyond the 15 post hoc seeds. *Evidence:* D24 shows start-sequence penetration of 0.71–0.97 mm at
  5.5–6° before arm B acts, so larger m raises the void rate whatever the controller does; the cage's 2.85 mm axial
  offset may add t0-offset voids (`INFERENCE`). *Risk:* the region may be "void-dominated", leaving no scored room.
  *Compute:* B1c stress slice 5 levels × 8 seeds ≈ 40 episodes ≈ 1 h. *Touches:* P-148 (1); start-screening rule (ES §2.1).
- **(a2) Friction, mass, magnet variation.** *RL could improve:* contact timing and grip under lower μ. *Now:* B0's
  friction edge is narrow (μ 0.40–0.42, 8/10 pass) and is a 1–2 ms causality-timing failure with correct turns [D24]:
  `INFERENCE` weak case for "RL improves the task". Mass and magnet strength never tested. *Evidence:* dynamics
  randomisation gives robust policies (Peng et al. 2018 [L3]); OpenAI's ADR [L4]. *Caveat:* magnet strength and NoSlip
  are part of the G1-validated M7 mechanism (P-16, P-95); varying them changes the validated physics and needs a stated
  validity argument (D19 already ruled NoSlip changes out). *Compute:* ≈ 1 h per 40-episode slice; magnet/mass need new
  override code and tests (M). *Touches:* P-148 (1); G1 model scope (P-95) for magnets.
- **(a3) Sensor noise.** *RL could improve:* little for B1c's own loop (B0 is an impedance law on joint state);
  `INFERENCE` noise mainly hurts a policy that reads F/T, so it is a robustness check *on* RL, not room *for* RL.
  *Now:* untested. *Touches:* ES Q7 (open), P-146 D3.
- **(a4) External disturbances (impulses or forces on the cube or arm A during the roll).** *RL could improve:* this
  is residual RL's best-documented use: correcting a nominal controller under perturbation (Silver et al. 2018 tested
  "sensor noise, model misspecification, and controller miscalibration" and report RPL "consistently and substantially
  improves on the initial controllers" [L1]; Johannink et al. on contacts and friction [L2]). *Now:* never tested for
  B0 or B1c. *Caveat:* a disturbance must be applied as an external force with a fixed, pre-registered law, never
  state edits (P-16, CLAUDE.md); it must be shown not to imitate a hidden turning force. *Compute:* new disturbance
  code + tests (M), then ≈ 1 h per slice. *Touches:* P-148 (1); P-16 audit design.
- **(a5) Faster rolls / tighter time limits.** *RL could improve:* core rotation rises with layer speed [RCS §1.2], so
  a faster roll is a plausible new failure edge where alignment corrections matter (`INFERENCE`, untested). *Caveat:*
  roll speed is a B0 schedule parameter; changing it makes a new baseline B0-fast, which must be validated G2-style
  like B1c, and the residual cannot change timing (P-146 D2). *Touches:* P-146 D2; frozen G2 controller (new variant).
- **(a6) Full face-turn set beyond U.** `FACT` DS D1: "the other faces need G4's regrasps." Out of G3 scope; do not
  pursue in G3.

### (b) RL on the start / squaring stage itself
- *RL could improve:* δ0 and pad-load balance before arm B acts — the quantity that actually caused B0's failures;
  it could adapt the push to each start rather than a fixed 6 mm open-loop shift. Pushing-to-enable-grasping is a
  known learned skill (Zeng et al. 2018: "pushing motions that enable future grasps" [L5]).
- *B1c now:* δ0 already 0.19–0.66° on the 9 failures (post hoc) and every move-1 flag passes, so the remaining room
  on S may be near zero; it could reappear at larger m (a1).
- *Evidence against easy gains:* δ0 is a cube yaw with no robot-side or camera measurement before G5 (P-146 D3:
  actor sees real-robot signals only); arm A's F/T during the cage push might carry it (`ASSUMPTION`, untested).
- *Compute:* start + move 1 episodes ≈ 1/3 of a 3-move episode (`INFERENCE`); new environment, observation and reward
  contract (L, several days) before any training.
- *Touches:* MS §8 ("the stabilizer uses classical control"), P-146 D2 (action on arm B only; gripper not learned),
  P-146 D3, ES whole contract. This is a new G3 design, not a variant.

### (c) Domain-randomised robustness as the RL target
- *RL could improve:* worst-case or average pass rate over a pre-registered mixture of factors (a2–a4), training on a
  wider distribution than evaluation (curriculum per MS §8: "fixed pose → pose variation → friction/geometry
  variation → contact disturbances").
- *B0/B1c now:* B0 robust on every single axis D24 tested except misalignment and μ 0.40–0.42; combinations untested.
- *Evidence:* [L1]–[L4] support robustness gains from randomisation and residuals in other tasks; ResiP's residual
  saturates where base trajectories "cannot be fixed locally" (PFR P11). No source covers a bimanual cube turn.
- *Compute:* same per-step cost; `ASSUMPTION` more steps to converge than on S (no measurement). Plus a B1c stress map
  over the mixture (≈ 2–3 h for 100–125 episodes).
- *Touches:* P-148 (1); P-151 budget; ES Q7; G1 model scope if magnets/mass vary. `INFERENCE`: (c) is (a) with
  several axes at once; it is the form RS §8 already names ("randomize ... friction, starting grasp offset and
  disturbances").

### (d) Efficiency targets instead of pass rate
- *RL could improve:* continuous contact quality on passing episodes: per-move core rotation (margin to 2°), peak
  F/T (B0 max 0.49–0.50 N·m), core slip, turn error, end misalignment. All are already in every record (`FACT`, ES §6,
  D24 worst values), so they cost nothing extra to evaluate.
- *Cannot improve as designed:* time per move — phase durations are fixed and timing is not learned (P-146 D2).
  A time target needs a new action dimension and a new baseline.
- *Evidence:* RS's question includes "execution cost"; RS §8 lists peak contact wrench, slip rate, completion angle
  error (pre-results text). No verified source on residual RL reducing contact wrench in a comparable task (searched
  in PFR, none found) — evidence gap.
- *Risk:* continuous endpoints invite many comparisons; they must be pre-registered with a multiplicity rule, and a
  residual can lower one metric by raising another (e.g. lower F/T by a slower effective roll).
- *Compute:* zero extra for evaluation; reward change (ES §5) if trained for it. *Touches:* ES §5 reward, P-146 D5
  endpoints, P-155-style rules.

### (e) Report G3 as an honest negative/neutral comparison and move to G4
- *What it shows:* RL (SAC residual on arm B setpoints) did not improve on B0/B1c because the failure lay outside its
  authority; root cause documented; P-155 Stop already applies to pilot 2.
- *Gate fit (`INFERENCE`):* the pass sentence allows it, but checklist item 3 needs a trained SAC policy **evaluated
  on held-out starts**. Pilots on pilot seeds are not that. Minimum honest version: a pre-registered scored
  comparison (B0, B1c, random residual, SAC at a stated budget) on S or a stress region, accepted as null. P-146 D5's
  PPO arm (B3) and 3 seeds at 2e5 would cost ≈ 6 days; dropping or shrinking them amends P-146 D4/D5.
- *Compute:* reduced version ≈ 1 SAC seed × 50k (≈ 13 h) + 3–4 arms × 60–100 starts (≈ 4–9 h); full P-146 plan ≈ 6+ days.
- *Touches:* P-146 D4/D5, P-151, P-155; MS §11 v1 criterion (c) "a tested residual RL component with an honest
  classical comparison" (`INFERENCE`: a negative comparison satisfies it as worded); MS hypothesis (outcomes may be negative).

### 2.1 Summary matrix (`INFERENCE`; effort S = hours, M ≈ a day, L = several days)

| Dir. | Room for RL if B1c ≈ perfect on S | Evidence quality | New code | Compute before a scored result | Locked items touched |
|---|---|---|---|---|---|
| a1 misalignment > 6° | unknown; void risk high | D24 (B0 only) | S | M | P-148 (1), screening |
| a2 friction/mass/magnet | low (μ edge is a timing check) | D24; [L3, L4] | M | M | P-148 (1), P-95 scope |
| a4 disturbances | plausible, untested | [L1, L2] | M | M | P-148 (1), P-16 audit |
| a5 faster rolls | plausible, untested | RCS rate correlation | M + new baseline | L | P-146 D2, G2 variant |
| b squaring RL | small on S | [L5]; cage result | L | L | MS §8, P-146 D2/D3 |
| c DR mixture | depends on a-items | [L1–L4] | M | L | P-148, P-151 |
| d contact quality | yes, continuous | RS text; no direct source | none (eval) | none extra | ES §5, P-146 D5 |
| e neutral report | none needed | P-155, gate text | S | M (reduced) – L (full) | P-146 D4/D5, P-151 |

## 3. Moving the goalposts, and how pre-registration handles it

**The risk (`INFERENCE`).** Choosing a new task, distribution or metric *after* seeing that RL did not win is a
forking path: if several regions/metrics are tried and the one where RL looks best is reported, the p-value and the
claim lose meaning. Nosek et al. 2018 [L6]: preregistration means to "define the research questions and analysis plan
before observing the research outcomes" and "distinguishes analyses and outcomes that result from predictions from
those that result from postdictions." Agarwal et al. 2021 [L7]: few-run deep-RL results "cannot ignore the
uncertainty in results". G3's history already has the ingredients of the risk: two failed pilots on S, a post hoc root
cause, a post hoc controller fix, and now a proposal to change S.

**What makes a change legitimate here (`PROPOSAL`):**
1. **The procedure was fixed before results.** P-146 D1 (2026-11-28) chose "the region where the baseline fails
   ≈ 10–50 %" from an unscored stress map. Applying D1 unchanged to the *new baseline* B1c is the pre-committed
   procedure; inventing a different selection criterion now would not be.
2. **Select the region from baseline-only data.** The B1c stress map uses B1c (and B0) only — no RL policy is run on a
   candidate region before the region is frozen. Pilot-1/2 policies must not be evaluated on candidates.
3. **Fix the framing rule before B1c's rate is known.** Write down now, while the P-159 check runs: "if B1c fails
   ≥ X % of S on pilot seeds, G3 stays on S; otherwise D1 is re-applied to B1c over the axes listed in Y; if no axis
   reaches 10 % within its pre-listed range, G3 is reported as (e)." (This is why the fresh-check records were not read
   for this brief.)
4. **Pre-list the axes and ranges** (from §2) and report **every** region examined, including those not chosen.
5. **Keep the old result.** RL on S vs B0 (two pilots, Stop under P-155, root cause) is reported as a finding, not
   replaced. The new comparison is framed as a second, separately pre-registered question.
6. **Confirmatory vs exploratory.** One primary endpoint (G2 pass, paired McNemar per seed, Wilson intervals, as
   P-146 D5); continuous metrics (d) as pre-registered secondaries with a stated multiplicity correction; anything
   else labelled exploratory.
7. **Untouched scored banks.** Pilot work on 50000–50999 and training blocks only; 40000–43099 stay unused until the
   freeze (P-159); the no-harm bank on G2's start draw stays (P-146 D5).
8. **Strongest fair baseline.** The comparison is B1c+residual vs B1c (B0 also reported), and ideally vs a tuned
   parametric classical baseline (PFR rank 3, "B4"), so a win is not just against an untuned controller.
9. **A stop budget.** A total compute cap for G3 after which (e) applies, fixed now (as P-155 did for pilot 2).

## 4. Recommendation ranking (`PROPOSAL`)

1. **Fix the framing rule now (S, no compute).** Record §3 item 3 with thresholds chosen by the user before the
   P-159 verdict is read. Rename the cage controller (Q7). If P-159 says HOLDS, B1c still needs its own approval and a
   pre-registered G2-style re-validation (P-158/P-159) before it can be a G3 baseline.
2. **B1c stress map over pre-listed axes, then a residual-authority oracle, then RL (a1 + a4 + a5 as a mixture, i.e.
   a focused (c)).** Rationale: it reuses the approved D1 procedure, keeps the locked action space (P-146 D2), stays
   U-family, and targets disturbances/alignment, where residual RL has its best published support [L1, L2]. Before any
   training on the chosen region, run the per-seed CMA-ES authority test inside D2 bounds (PFR rank 2, ≈ half a day):
   if no arm-B residual can fix B1c's failures there, skip training and go to item 4. Cost: stress map ≈ 2–3 h; code
   for disturbances/fast-roll variant M each; oracle ≈ 0.5 day; then pilot ≈ 13 h under a P-155-style rule.
3. **Pre-register the continuous contact-quality endpoints (d) as secondaries in every path** (zero extra
   simulation). They give an honest read on whether the residual does anything useful even if pass rates tie.
4. **Fallback (e), pre-registered:** if item 2 finds no region at 10–50 % B1c failure caused by something arm B can
   reach, or the oracle is negative, run the reduced scored comparison on S (or the best region) and report a neutral
   result; then G4. Decide now whether the reduced version (1 SAC seed, no PPO) is acceptable for the gate.
5. **RL on the squaring stage (b): defer.** Largest scope change (MS §8, P-146 D2/D3), little room on S after the cage,
   no observable for δ0 before G5. Revisit only if a1 shows B1c failures dominated by start squaring.
6. **Not recommended in G3:** a2 friction as the main axis (timing-check failure, turns correct), a3 noise as a source
   of room (it tests RL rather than B1c), a6 other faces (G4 scope), magnet/mass variation without a validity review.

### Questions for the user
- **Q1.** Approve fixing the framing rule before the P-159 verdict is read? Which threshold X for "B1c leaves room on
  S" (e.g. ≥ 10 % failures on ≥ 33 valid pilot seeds, matching D1's band)?
- **Q2.** Which stress axes may enter a B1c stress map: misalignment > 6°, external disturbances (force law and
  magnitude), faster roll (a new baseline variant), friction, sensor noise, mass/magnets (needs a validity review)?
- **Q3.** Comparator: B1c + residual vs B1c, with B0 also reported? Add a tuned parametric classical baseline (B4)?
- **Q4.** Primary endpoint stays G2 pass (paired McNemar)? Add pre-registered continuous secondaries (core rotation,
  peak F/T, slip) with a multiplicity rule?
- **Q5.** Total G3 compute cap (days) after which the neutral report (e) applies?
- **Q6.** For a neutral outcome, is a reduced scored comparison (1 SAC seed, no PPO) acceptable, amending P-146 D4/D5,
  or must the full 3 SAC + 3 PPO seed plan (≈ 6 days) run?
- **Q7.** Rename the cage controller (e.g. "B0c" or "C1") so that P-146 D5's "B1 = random residual" is unambiguous?
- **Q8.** Confirm that faces beyond U stay in G4 and that RL on arm A / the start stage is out of G3 unless re-opened.

## 5. Sources (verified 2026-11-30 via a summarising web fetch of the abstract/record page; numbers not re-checked
## in full text)

| ID | Source | URL / DOI | What it establishes (abstract level) |
|---|---|---|---|
| L1 | Silver, Allen, Tenenbaum, Kaelbling, "Residual Policy Learning", arXiv 2018 | https://arxiv.org/abs/1812.06298 | Residual on a given controller; tasks with partial observability, sensor noise, model misspecification, controller miscalibration; "consistently and substantially improves on the initial controllers" |
| L2 | Johannink, Bahl, Nair, Luo, Kumar, Loskyll, Aparicio Ojea, Solowjow, Levine, "Residual Reinforcement Learning for Robot Control", arXiv 2018 | https://arxiv.org/abs/1812.03201 | Conventional feedback control + learned residual for contact- and friction-rich assembly; abstract does not mention disturbances |
| L3 | Peng, Andrychowicz, Zaremba, Abbeel, "Sim-to-Real Transfer of Robotic Control with Dynamics Randomization", arXiv 2017 | https://arxiv.org/abs/1710.06537 | Randomised dynamics in training; policies "robust to significant calibration error" (pushing task) |
| L4 | OpenAI et al., "Solving Rubik's Cube with a Robot Hand", arXiv 2019 | https://arxiv.org/abs/1910.07113 | ADR "generates a distribution over randomized environments of ever-increasing difficulty"; improved sim2real; abstract makes no perturbation claim |
| L5 | Zeng, Song, Welker, Lee, Rodriguez, Funkhouser, "Learning Synergies between Pushing and Grasping ...", arXiv 2018 | https://arxiv.org/abs/1803.09956 | Learned "pushing motions that enable future grasps" (clutter, not squaring) |
| L6 | Nosek, Ebersole, DeHaven, Mellor, "The preregistration revolution", PNAS 115(11):2600–2606, 2018 | DOI 10.1073/pnas.1708274114 (record via Europe PMC; pnas.org returned 403) | Preregistration separates prediction from postdiction |
| L7 | Agarwal, Schwarzer, Castro, Courville, Bellemare, "Deep RL at the Edge of the Statistical Precipice", arXiv 2021 | https://arxiv.org/abs/2108.13264 | Few-run RL needs interval estimates; IQM, performance profiles |

Re-used from PFR without re-opening: P05 DemoStart, P08 IndustReal, P11 ResiP, P20/P21 random search / CMA-ES,
P37 TRI evaluation practice, P39 pre-registration workshop.

## 6. Limits of this brief
- All "RL could improve" statements are `INFERENCE`; no residual has yet fixed a single baseline failure in G3.
- B1c's behaviour beyond 15 post hoc seeds is unknown; every direction in §2 depends on the P-159 verdict and on a
  separate B1c approval and re-validation.
- Compute figures extrapolate B0 rates; a cage start adds ≈ 2.8 s of simulated start sequence per episode (push 0.7 s, return 0.7 s, re-close 1.1 s + 0.3 s hold)
  (`INFERENCE` from FROZEN.md §2) and disturbance/fast-roll variants have no measured cost.
- No verified source studies residual RL on one arm of a bimanual cube turn or a failure produced by the other arm.
