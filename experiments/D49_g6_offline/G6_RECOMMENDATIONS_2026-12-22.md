# G6 recommendations for the "answerable now" decisions (2026-12-22; G6 still NOT STARTED; draft NOT IN FORCE)

Written 2026-12-22 (twenty-second D49 session) on branch `g6-offline-tools` (worktree
`C:\dev\Rubiknetic_wt_g6_offline_tools`, from `314f4e92`). Covers **every** item of `G6_OPEN_DECISIONS.md` §1
("answerable now": §1.1 U-2, U-3, U-4, S1-1, S1-2, S1-3, PF-2; §1.2 the brief G-items that do not depend on PR3). The
"waiting on PR3" items (register §2) are not answered here; the last section says why each waits.

- **Standing approval (`FACT`, DECISION_LOG on `main`, P-214):** a recommendation the assistant states counts as
  approved unless the user objects; each is recorded in the decision log, with the status "APPROVED (USER STANDING
  APPROVAL, P-214)", by the coordinator, not by this file or this branch. Each block below ends with a ready-to-paste
  row; `P-2xx` is a numbering placeholder. The coordinator may merge the rows into one row with sub-items.
- **What changes in the draft:** `PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md` revision **v2.1** (change log "v2 → v2.1",
  §9.3 table, placeholders `⟦G-n v2.1: …⟧`). v0 and v1 stay hash-frozen (`test_d49_prereg_draft.py`). Still a draft:
  nothing is registered, frozen or in force until G4 is signed off after a PR3 pass and the G6 freeze commit exists.
- **Choice principle (`PROPOSAL`):** pre-registration-friendly and conservative: the option fixed before any G6
  data, chosen for what the run should measure rather than for the best chance of a PASS; interval ends rather than
  point estimates where there are 0 failures; no post hoc selection; the strict code default kept wherever it is
  already a candidate.
- Labels: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. No MuJoCo, compile, simulation or rendering was run for this
  file; the only computation was the S1-3 threshold arithmetic with `rubiknetic.g6.stats` (exact Clopper-Pearson).

## 1. Consequences of P-211 for G6 (register §1.1)

### U-2 — G6 hold rule

- **Question:** which receive hold do G6 solves use?
- **Options:** a) one declared hold, c1 (B's 14 mm receive depth), for every solve (code today, draft v2 §3.2); b)
  back to seed parity (even c1, odd straddle).
- **Recommendation:** **a.** Revisit only if a later G4 extension covers straddle receives (P-208 (3)), as a new
  decision.
- **Rationale:** P-211 (a) makes c1 the only hold any PR3 tour or scored G4 trial uses, so b would put straddle
  receives into G6 that the G4 claim excludes (P-211 (b)). The code already enforces a (`g6_integrity.py:121`
  DECLARED_HOLD, `g6_runner.py:51`; option-B patches applied at `314f4e92`), and c1-only receives change no plan: the
  planner has no hold dimension and the current 17-edge set is the c1-only set (`C1_ONLY_PLANNING_STUDY.md:16`,
  commit `fcff3161`).
- **Draft change (v2.1):** none in substance; §3.2 and §9.1 now say the rule is recommended under P-214 (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 U-2: hold rule (recommendation; draft v2.1, not in force)** Every G6 solve uses one declared hold, c1 (gripper B's 14 mm receive), following P-211 (a); the seed-parity rule of draft v1 is withdrawn. Code: `DECLARED_HOLD = "c1"` in g6_runner.py and g6_integrity.py (option-B patches, g6-offline-tools 314f4e92). Revisit only if a later G4 extension covers straddle receives (P-208 (3)). Source: experiments/D49_g6_offline/G6_RECOMMENDATIONS_2026-12-22.md U-2. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### U-3 — Which per-operation rate G6 documents quote

- **Question:** what reliability figure may G6 documents state for the c1 controller?
- **Options:** a) the c1 ranges of draft v2 §6.4 (PR2 c1 tours, 0/141 operations: frequentist ends and Bayesian
  ranges under two priors), the all-hold PR2 rate 1.51 % as cross-check; b) the all-hold PR2 rate 1.51 % as the point.
- **Recommendation:** **a, with a fixed quotation rule:** lead with the exact one-sided 95 % upper bound of the per-op
  rate (2.10 % at 0/141) and the solve success it implies (34.4 % at L_s = 10, 12.2 % for uniform random states), then
  the Bayesian 90 % ranges under both the uniform and the Jeffreys prior; never a posterior mean or any other single
  c1 success figure on its own; the all-hold 1.51 % only as a labelled cross-check; every figure labelled projection
  (`INFERENCE`, independence `ASSUMPTION`).
- **Rationale:** with 0 failures the data fix only the pessimistic end; the point estimate would project 100 % and the
  two reference priors differ by 12-18 points in the predictive mean (draft v2 §6.4; `reliability_c1.py`,
  `results/reliability_c1_2026-12-22.json`, both at `314f4e92`). The all-hold point mixes in straddle tours that G6
  will not run (b). Leading with the bound is the conservative reading; after a PR3 pass the same rule applies to the
  PR3-alone scenario (its exposure is W-3, waiting).
- **Draft change (v2.1):** §6.4 gains the quotation rule (V2.1-2).
- **Decision-log row:**

```text
| P-2xx | **G6 U-3: reliability figures in G6 documents (recommendation; draft v2.1)** G6 documents quote the c1 basis of draft v2 §6.4 (PR2 c1 tours, 0/141 operations): first the exact one-sided 95 % upper bound of the per-op rate (2.10 %) and the solve success it implies (34.4 % at L_s = 10; 12.2 % for uniform random states), then the Bayesian 90 % ranges under the uniform and the Jeffreys prior; never a posterior mean or any single c1 success figure alone; the all-hold PR2 rate 4/265 = 1.51 % only as a labelled cross-check; all labelled projections (independence ASSUMPTION). After a PR3 pass the same rule applies with PR3's own exposure (W-3). Source: G6_RECOMMENDATIONS_2026-12-22.md U-3. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### U-4 — G6 claim wording with the G4 scope

- **Question:** how does a G6 claim name the narrowed G4 executor?
- **Options:** a) the draft v2 §3.5 form: "executed by the G4 controller signed off for one-layer receives (c1
  one-layer receives only, narrowed after PR2)", beside the recolouring wording; b) another form.
- **Recommendation:** **a**, verbatim, in every claim, verdict summary, report title and status line that names a G6
  result. It enters `REPORT_WORDING` and the verdict code only after PR3 passes (W-1, waiting).
- **Rationale:** P-211 (b) requires the phrase in every statement of a G4 pass; the G6 form contains it verbatim and
  adds that straddle receives were not used, which is true by U-2. The phrase exists only if G4 passes with it, so
  coding it now would anticipate the PR3 result (draft v2 §3.5, §10 item 9).
- **Draft change (v2.1):** §3.5 marks the G6 form as recommended under P-214, still outside `REPORT_WORDING` (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 U-4: G6 claim wording with the G4 scope (recommendation; draft v2.1)** Every G6 claim, verdict summary, report title and status line that names a G6 result carries, verbatim and beside the mandatory recolouring wording: "executed by the G4 controller signed off for one-layer receives (c1 one-layer receives only, narrowed after PR2)"; claim sentence as draft v2 §3.5. Added to REPORT_WORDING and the verdicts only after PR3 passes (register W-1). Source: G6_RECOMMENDATIONS_2026-12-22.md U-4. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### S1-1 — Scramble length of the first pilot

- **Question:** Part 2 of the S1 pilot: L_s = 8 or L_s = 10?
- **Options:** L_s = 8; L_s = 10.
- **Recommendation:** **L_s = 10.**
- **Rationale:** 10 is the stage-S length G-2 names and the length Part 1 compiles (the 10 S0 specs, 46-55 ops,
  `README.md:454`), so the pilot measures the planned stage, with no 8 → 10 extrapolation, and its R10 check runs on
  the longer sequence. Choosing 8 would choose a length for a better chance of a first PASS, which three solves cannot
  even detect: P(≥ 1 PASS in 3) is 94.4 % at 10 against 96.6 % at 8 (uniform prior; 97.9 / 98.7 % Jeffreys; draft v2
  §6.4; `S1_PILOT_PLAN.md` §7.2).
- **Draft change (v2.1):** §3.1 item 2 fixed at L_s = 10 (L_s = 8 no longer offered for the pilot) (V2.1-3).
- **Decision-log row:**

```text
| P-2xx | **G6 S1-1: S1 pilot scramble length (recommendation; draft v2.1)** Part 2 of the S1 pilot uses L_s = 10, the stage-S length that Part 1 compiles and G-2 names; L_s = 8 is not used. Basis: the c1 planning chances do not separate 8 from 10 in 3 solves (P(>= 1 PASS) 94.4 % vs 96.6 %, uniform prior; draft v2 §6.4). Source: G6_RECOMMENDATIONS_2026-12-22.md S1-1. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### S1-2 — Number of Part-2 pilot solves

- **Question:** how many stage-S solves does Part 2 run?
- **Options:** 3; 5; 10.
- **Recommendation:** **3**, fixed before the start, with no outcome-dependent extension or stop (S-7).
- **Rationale:** the pilot's purposes (first records, R10 determinism, measured cost) need no more than 3
  (`S1_PILOT_PLAN.md` §7.3); 3 solves + 1 R10 re-run at L_s = 10 cost about 13.0 / 19.1 h quiet / busy
  (`S1_PILOT_PLAN.md:168`), and N = 3 is already fixed against outcome-dependent stopping (`S1_PILOT_PLAN.md:87`).
  Expected passes 2.21-2.58, P(0 PASS) 5.6 % / 2.1 % (draft v2 §6.4). N = 10 is a small stage S, not a pilot.
- **Draft change (v2.1):** §3.1 item 2 fixed at N = 3 (V2.1-3).
- **Decision-log row:**

```text
| P-2xx | **G6 S1-2: number of S1 Part-2 solves (recommendation; draft v2.1)** Part 2 runs N = 3 stage-S solves (development sub-block 52000-52002, G-7), fixed before the start; no extension and no outcome-dependent stop (S1 plan S-7). Estimated 13.0 / 19.1 h quiet / busy with the one R10 re-run. Source: G6_RECOMMENDATIONS_2026-12-22.md S1-2. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### S1-3 — Reference of the S1 plan's "do not continue" line

- **Question:** above which observed per-op failure rate does the S1 pilot say "do not continue to a larger stage"?
- **Options:** a) 3 × D10's 5.17 % = 15.5 % (as written in `S1_PILOT_PLAN.md:106-108`); b) 3 × PR2 all-hold
  4/265 = 4.53 %; c) data incompatible with the c1 basis: the observed rate's exact one-sided 95 % lower bound above
  2.10 %.
- **Recommendation:** **b**: do not continue if the pilot's observed per-op failure rate (all operation failures over
  all exposed operations, every Part-2 solve) is above **4.53 %**; the reference stays fixed whatever PR3 shows.
- **Rationale:** a is a pre-fix reference (D10) three times worse than any recent data. b and c are both strict, and
  at pilot exposures b is the stricter or equal one: computed with `rubiknetic.g6.stats` (this session), the smallest
  failure count that triggers is b 3 / c 4 at 60 operations, 5 / 6 at 100, 7 / 7 at 147-150 (3 × 49 ops), 8 / 8 at
  165; c becomes stricter only beyond about 200 operations, more than a 3-solve pilot exposes. b is also a fixed
  number that needs no interval arithmetic at reading time and no prior.
- **Draft change (v2.1):** §3.1 gains the line as item 5 (V2.1-3). `S1_PILOT_PLAN.md` §6 is not edited (its §8 points
  to the register; the draft carries the rule).
- **Decision-log row:**

```text
| P-2xx | **G6 S1-3: S1 pilot "do not continue" reference (recommendation; draft v2.1)** The S1 pilot does not continue to any larger stage if its observed per-op failure rate (all operation failures / all exposed operations over the Part-2 solves) is above 4.53 % = 3 x the PR2 all-hold rate 4/265; this replaces the 3 x D10 (15.5 %) reference of S1_PILOT_PLAN.md §6 and stays fixed whatever PR3 shows. At pilot exposures it is at least as strict as a c1-incompatibility test (exact one-sided 95 % lower bound above 2.10 %). Source: G6_RECOMMENDATIONS_2026-12-22.md S1-3. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### PF-2 — G-29 (m = 1) under the c1 basis (descriptive)

- **Question:** does the decided futility rule G-29 (stage R only after ≥ 1 stage-S PASS; P-202) need a change under
  the c1 basis?
- **Options:** keep (decided); change.
- **Recommendation:** **keep**, unchanged; record only the description.
- **Rationale:** P(stage S of 10 at L_s = 10 gives 0 PASS) is 0.4 % now (uniform prior) and < 0.1 % after a PR3 pass
  (draft v2 §6.4): the rule guards against a broken executor only, which is its purpose (`S1_PILOT_PLAN.md` §7.4).
  Changing a decided rule because of a reliability projection would be a post hoc change.
- **Draft change (v2.1):** none (already described in §6.4).
- **Decision-log row:**

```text
| P-2xx | **G6 PF-1 / PF-2: futility rule G-29 kept (note; no change)** G-29 (P-202: b, m = 1; scored lists only, P-204 (4)(a)) is kept unchanged under the c1 basis: P(a 10-solve stage S at L_s = 10 gives 0 PASS) 0.4 % now (uniform prior), < 0.1 % after a PR3 pass (draft v2 §6.4). Descriptive only. Source: G6_RECOMMENDATIONS_2026-12-22.md PF-2. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

## 2. Brief G-items that do not depend on PR3 (register §1.2)

### G-1 — Recolouring and report wording

- **Question:** how is the scramble realised, and what must a report say?
- **Options:** a) recolouring (cube physically home, X applied logically); b) a physically scrambled assembly; c)
  robots execute the scramble first.
- **Recommendation:** **a**, with `REPORT_WORDING` verbatim (`recolour.py:41-71`) plus the G4 scope phrase (U-4).
- **Rationale:** a is what every D49 tool implements and tests; b needs new model work and validation, c doubles
  tour time against a controller whose reliability is the binding constraint (draft v2 §0 item 3). The wording
  states openly what a recoloured solve does not show, and G-31 (P-202) already records that the design does not meet
  the gate as written.
- **Draft change (v2.1):** placeholders relabelled `⟦G-1 v2.1: a⟧` (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-1: scramble realisation and wording (recommendation; draft v2.1)** Option a: recolouring (the cube starts physically home; the registered X is applied logically); every report uses rubiknetic.g6.recolour REPORT_WORDING verbatim (claim term "colour-solved (recoloured start)", method sentence, what it shows / does not show, forbidden phrases), plus the G4 scope phrase (U-4) and the G-31 gate statement (P-202). Source: G6_RECOMMENDATIONS_2026-12-22.md G-1. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-2 — Stages, L_s and "nontrivial"

- **Question:** short scramble first or straight to random states; and does L_s = 10 count as a "nontrivial scramble"
  for G6 item 4?
- **Options:** a) random states only; b) short only; c) short (L_s = 10) first, then random states; for
  "nontrivial": count stage S, or count stage R only.
- **Recommendation:** **c with L_s = 10**, and **only stage R (uniform random states) is claimed as the nontrivial
  scramble of G6 item 4**; stage S is reported as a stepping stone, never as a random cube.
- **Rationale:** stage S exercises every component at about half the operations (46-55 against 88-108,
  `README.md:454`, `README.md:229`) and the futility rule G-29 needs it. A 10-move scramble is far from a uniform
  random state, so calling it nontrivial would be the claim most open to challenge; restricting item 4 to stage R is
  the conservative reading and costs nothing before data. This was marked "the user's call"; the user may object.
- **Draft change (v2.1):** §1.2 row 4 and §3.1 state the item-4 rule (V2.1-4).
- **Decision-log row:**

```text
| P-2xx | **G6 G-2: stages and "nontrivial" (recommendation; draft v2.1)** Option c: stage S (random-move scrambles, L_s = 10, solved at target L_s) first, reported as a stepping stone and never as a random cube, then stage R (uniform random states). For VALIDATION_PLAN G6 item 4 ("nontrivial scramble") only stage R is claimed; a stage-S PASS is not claimed as item 4. Source: G6_RECOMMENDATIONS_2026-12-22.md G-2. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-3 — Which solution is executed

- **Question:** shortest-first solution or a re-ranked (cost-aware) one?
- **Options:** a) the first solution meeting the stage target; b) cost-aware re-ranking (P-205 (3) layer).
- **Recommendation:** **a** for every G6 run under this draft. b may enter only through a later draft revision with
  its own review and tests before the G6 freeze, never after any G6 record exists.
- **Rationale:** a is what the runner executes and every budget figure assumes; b is DEVELOPMENT and its gain is
  small next to the uncertainty (about 1.4-2 points for short scrambles and 2.9 for random states at p = 2.0 %,
  `COST_AWARE_SOLVE_STUDY.md:84`). Switching after seeing G6 results would be a post hoc choice.
- **Draft change (v2.1):** §3.3 item 2 relabelled; the "b only via a revision before the freeze" rule added (V2.1-5).
- **Decision-log row:**

```text
| P-2xx | **G6 G-3: solution choice (recommendation; draft v2.1)** Option a: the first solution meeting the stage target (the in-house two-phase solver, P-205 (1)) for every G6 run under this draft. The cost-aware layer (P-205 (3), option b) may enter only through a later draft revision, reviewed and tested before the G6 freeze, and never after any G6 record exists. Source: G6_RECOMMENDATIONS_2026-12-22.md G-3. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-4 — Solver settings per stage

- **Question:** solver target, time ladder and acceptance per stage.
- **Options:** as `policy_for_stage`; other settings.
- **Recommendation:** **as coded** (`stage_solve.py:79-107`): stage S target = L_s; stage R target 20, ladder 30 / 60 /
  120 s, accept a verified 21; minimise off; one solver run per draw in one logged batch (review IR-14); the recorded
  solution is authoritative.
- **Rationale:** the settings met the target 100/100 at L_s = 10 and are what S0 used; solver time-outs make 13/40
  random-state solutions non-reproducible (`README.md:223`), so the recorded solution, not a re-solve, must bind the
  trial, and a second solver run per draw would bypass the r + 1 rule.
- **Draft change (v2.1):** none in substance (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-4: solver settings (recommendation; draft v2.1)** As rubiknetic.g6.stage_solve.policy_for_stage: stage S target = L_s; stage R target 20, ladder 30 / 60 / 120 s, a verified 21 accepted; minimise off; one solver run per draw in one logged, hashed batch (review IR-14); the recorded solution is authoritative. Source: G6_RECOMMENDATIONS_2026-12-22.md G-4. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-5 — Result shape and N

- **Question:** what counts as a G6 result?
- **Options:** a) ≥ 1 verified solve per stage named in the claim + k/N per stage with exact 95 % intervals, no rate
  threshold; b) 0 failures in N; c) a lower-bound threshold.
- **Recommendation:** **a**, no rate threshold and no planned rate claim; N_S and N_R from the approved block cap (the
  values wait for S3, G-11 block).
- **Rationale:** even 14/14 clean solves (the shortest "S ≥ 80 %" rule, one-sided bound 80.7 %,
  `G6_PREREG_OUTLINE_DRAFT.md:143-145`) have a 9-53 % chance by stage, prior and PR3 (draft v2 §6.4), so b or c would
  plan on an outcome the data do not support; a reports exactly what was observed.
- **Draft change (v2.1):** H1/H2, §5.4, §6.1 relabelled; §6.2 N values stay open (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-5: result shape (recommendation; draft v2.1)** Option a: H1 = at least one verified PASS per stage named in the claim; k/N per stage with the exact two-sided 95 % interval and one-sided lower bound, stages never pooled; no rate threshold and no planned rate claim. N_S and N_R are set from the approved block cap after S3 (G-11, waiting). Source: G6_RECOMMENDATIONS_2026-12-22.md G-5. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-6 — Failure-reason rule

- **Question:** which rule labels a failed solve?
- **Options:** keep the G4 table; G6 rule table primary (first failed op, SAFE_STOP refined); a new `CUBE_DROPPED`
  label.
- **Recommendation:** **G6 rule table M0-M8 primary** (`g6_reasons.py:34-67`), G4 table reason as secondary,
  `carry_drop` as a `HANDOFF_FAILURE` sub-label; no new label.
- **Rationale:** under the G4 table every D10 failure reads `OTHER`; the G6 table labels them (2 × `a7d_drop`, 1 ×
  `carry_drop`, 1 × `ROBOT_COLLISION`, `README.md:770-802`) using only VALIDATION_PLAN labels. A new label would be a
  VALIDATION_PLAN change.
- **Draft change (v2.1):** §5.3 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-6: failure reasons (recommendation; draft v2.1)** The G6 rule table M0-M8 (g6_reasons.py RULES, first match) is the primary failure reason, the G4 table reason is reported as secondary, carry drops are HANDOFF_FAILURE / carry_drop; no new taxonomy label (a new label would need a VALIDATION_PLAN change). Source: G6_RECOMMENDATIONS_2026-12-22.md G-6. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-7 — Seed block, draw rule, first-run seeds

- **Question:** which seeds and draws does G6 use, and which seeds do the first preparation runs use?
- **Options:** block 52000-52999 with draw = seed + 700000 + 1000 r (r ≤ 5); first runs (ii) spent dev seeds
  28100-28150 with new plans, (iii) wait for sign-off and use 52000-52099 via `runner_seeds`, (iv) widen `SEEDS_OK`
  ((i) withdrawn: G6 uses none of 28151-28199).
- **Recommendation:** **block 52000-52999, draws 752000-757999**, sub-blocks 52000-52099 development, 52100-52199
  multi-solve pilot, 52200-52999 registered; **first G6-runner runs (iii)**: 52000-52099 via `runner_seeds` after the
  G4 sign-off. Exception, S2 only: one spent dev seed (ii), see G-13. Then D53 patch 0004 (registry rows, status
  reserved) is applied citing this row.
- **Rationale:** the block had no use in any branch or the registry when audited
  (`results/seed_audit_checks_2026-12-19_seed1.json`) and is disjoint from 28151-28199 (P-212 (1)), from G4 scored
  33000-33999 / 533000-538999 and from the S0 draws; (iii) keeps every G6-runner run inside the G6 block without a
  frozen-file edit (`G6_DECISION_BRIEF_DRAFT.md:119-120`); the runner refuses the G4 block under every guard
  (`g6_exec.py:790`).
- **Draft change (v2.1):** §3.3, §3.4 and §4 relabelled; §3.4 names the S2 exception (V2.1-6).
- **Decision-log row:**

```text
| P-2xx | **G6 G-7: seed block and draw rule (recommendation; draft v2.1)** G6 trial seeds 52000-52999, draw = seed + 700000 + 1000 r, r <= 5 (draws 752000-757999); sub-blocks 52000-52099 development, 52100-52199 multi-solve pilot (G-15), 52200-52999 registered (stages S and R disjoint, contiguous). G6 uses none of 28151-28199 (P-212 (1)). First G6-runner runs: option (iii), 52000-52099 via seed_guard = runner_seeds after the G4 sign-off; the only exception is the S2 partial solve (G-13). seed_audit.py check is re-run at the freeze; D53 patch 0004 (registry rows, status reserved) is applied citing this row. Source: G6_RECOMMENDATIONS_2026-12-22.md G-7. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-8 — Compile-failure fallback and stop rule

- **Question:** what happens when a drawn solution cannot be planned or compiled?
- **Options:** next draw r + 1 (listed, outside N); next solver alternative.
- **Recommendation:** **r + 1**, `MAX_R = 5`, stop (no freeze) above 5 % skipped draws (`SKIP_STOP_FRACTION = 0.05`);
  a compile harness exception is not a permitted skip.
- **Rationale:** a mechanical rule checked against hashed evidence (`g6_draws.py:44-48`, `g6_draws.py:149`) keeps plan
  selection independent of anything but a listed reason; picking another solver alternative would let compile outcomes
  shape the executed solution.
- **Draft change (v2.1):** §3.3 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-8: compile fallback and stop rule (recommendation; draft v2.1)** An unplannable solution, compile failure or post-compile gate failure lists the draw in skipped_draws (outside N) and the trial takes r + 1; MAX_R = 5; more than 5 % skipped draws (SKIP_STOP_FRACTION = 0.05) or any trial needing r > 5 stops the freeze; a compile harness exception is not a permitted skip (strict). Checked by g6_draws.skipped_draw_problems. Source: G6_RECOMMENDATIONS_2026-12-22.md G-8. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-10 — Parallelism and the C13 probe

- **Question:** run G6 solves in parallel, and probe throughput first?
- **Options:** a) a machine-day probe at c = 1 / 2 / 4; b) c = 1, no probe; c) c = 4 untested.
- **Recommendation:** **b: c = 1 for every G6 run under this draft; no C13 probe now.** A probe is reconsidered only if
  the user later wants c > 1 for preparation runs (a new decision).
- **Rationale:** scored mode already requires one worker (`g6_integrity.py:102` SCORED_WORKERS; draft v2 §5.4: workers
  ≠ 1 is INVALID), so a probe cannot change the registered blocks; it would spend a machine day for preparation runs
  only, on a shared machine where one MuJoCo job runs at a time (P-201). The cost of c = 1 (100 stage-R solves ≈ 26.7
  / 39 machine-days, `D48:36`) is handled by N from the cap (G-5).
- **Draft change (v2.1):** §6.3 parallelism row (V2.1-7).
- **Decision-log row:**

```text
| P-2xx | **G6 G-10: parallelism (recommendation; draft v2.1)** c = 1 for every G6 run under this draft (scored mode already requires one worker, g6_integrity SCORED_WORKERS = 1); the C13 throughput probe is not run; it is reconsidered only if c > 1 is later wanted for preparation runs (new decision). Source: G6_RECOMMENDATIONS_2026-12-22.md G-10. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-11 (S1, S2-S3) — Caps and how they act

- **Question:** compute caps for S1 and S2-S3, and their semantics.
- **Options:** values; runner self-stop vs operator stop.
- **Recommendation:** **S1 compile ≤ 9 CPU-h; S2-S3 ≤ 60 machine-h; the runner stops itself** before a trial whose
  busy-host estimate would cross `compute_cap_h` (STOP-AND-REPORT). The block cap and the memory gate wait (§3).
- **Rationale:** 10 S1 plans are estimated at 3.23-4.29 CPU-h (`README.md:455`), so 9 CPU-h is about 2× the upper
  estimate and the S1 plan stops at it (S-3); the Part-2 pilot is about 13.0 / 19.1 h (`S1_PILOT_PLAN.md:168`), well
  inside 60 h. Self-stop is implemented and tested (`g6_exec.py:25-27`) and removes operator judgment from the stop.
- **Draft change (v2.1):** §6.3 cap rows relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-11 (S1, S2-S3): caps (recommendation; draft v2.1)** S1 compile cap 9 CPU-h; S2-S3 cap 60 machine-h; caps act by runner self-stop before a trial whose busy-host estimate would cross compute_cap_h (STOP-AND-REPORT, exit 4). The block cap and min_free_mem_gb are set later (S3 wall times; block P and PR3 peak RSS). Source: G6_RECOMMENDATIONS_2026-12-22.md G-11. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-12 — When S1 compiles

- **Question:** when may the S1 compile run?
- **Options:** a) after the P-201 (3) queue, read with "PR2" as "PR3" (P-212 (6)), with an approval row; b) later.
- **Recommendation:** **a**, behind its own machine-time approval row; the compile itself waits for the queue and for
  one MuJoCo job at a time.
- **Rationale:** P-212 (6) fixes the post-PR3 order (merge 2, the freeze, the D-3 smoke tours, D45 stage 0); the
  launcher already refuses without an approval row, before `PILOT_DONE` and while a G4 job runs (draft v2 §9.2 G-12
  row). Deciding the slot now loses nothing if PR3 fails (nothing runs).
- **Draft change (v2.1):** §9.2 row (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-12: S1 compile timing (recommendation; draft v2.1)** The S1 compile (10 S0 stage-S specs, feasibility only) runs after the P-201 (3) queue read with "PR2" as "PR3" (P-212 (6)): merge 2, the G4 freeze, the D-3 smoke tours, D45 stage 0; one MuJoCo job at a time; only with its own machine-time approval row (s1_compile.sh --approval). Source: G6_RECOMMENDATIONS_2026-12-22.md G-12. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-13 — S2 partial-solve path

- **Question:** how is the S2 partial solve (first ~12 ops) run?
- **Options:** `seq_tour.py` command line with a dev seed and `--stop-after`; the G6 runner (cannot stop early).
- **Recommendation:** **command line, before Part 2**, unscored, with one spent dev seed from 28100-28150 (a recorded
  re-use, G-7 option (ii) for S2 only, named in the S2 run-approval row) and one Part-2 development plan; no
  frozen-file edit.
- **Rationale:** the G6 runner cannot stop early, and the command line needs a seed inside `SEEDS_OK`
  (`seq_tour.py:90`; `S1_PILOT_PLAN.md:24`, `README.md:290`): 52000-52099 is outside it and 28151-28199 is G4's
  (P-212 (1)), so a spent dev seed is the only no-edit route. About 12/49 of a solve (under 1.3 h busy, from
  `README.md:457`) checks plan, adapter and record before 13-19 h of Part 2.
- **Draft change (v2.1):** §3.4 and §4 block D state the S2 seed rule (V2.1-6).
- **Decision-log row:**

```text
| P-2xx | **G6 G-13: S2 partial-solve path (recommendation; draft v2.1)** The S2 partial solve runs before S1 Part 2 through the seq_tour.py command line with --stop-after, unscored, with one spent G4 development seed from 28100-28150 (a recorded re-use, G-7 option (ii) for S2 only, named in the S2 run-approval row) and one Part-2 development plan; no G4 frozen-file edit; never seeds 28151-28199. Source: G6_RECOMMENDATIONS_2026-12-22.md G-13. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-14 — First solves before G5

- **Question:** may G6 preparation solves run before G5 perception exists?
- **Options:** yes, labelled "G6 preparation" with simulator-truth input; no.
- **Recommendation:** **yes, labelled "G6 preparation"**, simulator-truth input stated.
- **Rationale:** preparation runs measure executor, determinism and cost, none of which needs perception; the design
  already states that G6 item 2 ("observes", `VALIDATION_PLAN.md:97`) is not met (G-31, P-202), so labelling keeps
  the claim honest.
- **Draft change (v2.1):** §1.2 row 2 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-14: first solves before G5 (recommendation; draft v2.1)** Yes: G6 preparation solves (S2, S3, block P) may run before G5, labelled "G6 preparation", with simulator-truth input stated; they never count toward H1-H8. Source: G6_RECOMMENDATIONS_2026-12-22.md G-14. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-15 — Multi-solve pilot before the block

- **Question:** gate the registered block on a small multi-solve pilot?
- **Options:** a) yes: block P (3-5 unscored solves through `g6_exec.py`) after S3; b) straight to the block.
- **Recommendation:** **a.**
- **Rationale:** no full solve has ever been simulated (draft v2 §0 item 2); block P is the first multi-solve run
  through the runner and gives the measured RSS and wall times the memory gate and block cap need (register §2).
- **Draft change (v2.1):** §3.4 and §4 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-15: multi-solve pilot (recommendation; draft v2.1)** Option a: the registered block starts only after S3 succeeds and an unscored multi-solve pilot (block P, 3-5 solves through g6_exec.py, seeds 52100-52199) is compatible with the budget. Source: G6_RECOMMENDATIONS_2026-12-22.md G-15. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-16 — In-tour checkpoint (C9)

- **Question:** build an in-tour checkpoint / resume now?
- **Options:** a) not now; count interruptions; b) build now (touches a G4-frozen controller).
- **Recommendation:** **a**; reconsider at ≥ 1 interruption per 10 solves.
- **Rationale:** trial granularity with `MAX_STARTS = 6` (`g6_integrity.py:101`) and "a begun trial without a record
  is a failed solve" already bound the cost of an interruption without changing a frozen file; b would edit the
  executor G4 signs off.
- **Draft change (v2.1):** §1.2 and §7.3 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-16: in-tour checkpoint (recommendation; draft v2.1)** Option a: no in-tour checkpoint (C9) for the first G6 stages; interruptions per 10 solves are reported; at >= 1 interruption per 10 solves C9 is reconsidered as a new decision. Source: G6_RECOMMENDATIONS_2026-12-22.md G-16. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-17 — Recovery / replanning

- **Question:** replan from an observed state after a failure?
- **Options:** a) none beyond the A2/I1 retry; b) build replanning first (needs G5).
- **Recommendation:** **a.**
- **Rationale:** replanning needs perception (G5) and would add an untested layer between the solver and the frozen
  executor; G6 v1 measures the executor as signed off.
- **Draft change (v2.1):** §1.2 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-17: recovery (recommendation; draft v2.1)** Option a: no recovery or replanning beyond the executor's own A2/I1 retry in G6 v1. Source: G6_RECOMMENDATIONS_2026-12-22.md G-17. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-18 — Storage of arrays

- **Question:** where do G6 arrays live?
- **Options:** a) outside git with a SHA-256 ledger for blocks above 10 solves; b) commit everything / git LFS.
- **Recommendation:** **a**, keep every array (no deletion), plus an off-machine copy before any verdict is reported;
  the archive and copy locations are named by the user in the first block's run-approval row (it needs the user's
  own storage).
- **Rationale:** about 90 MB per stage-R record (`D48:80`) makes b impractical for a block; records, manifests and the
  array ledger stay in git, so integrity is checked from git alone (draft v2 §7.8).
- **Draft change (v2.1):** §7.8 relabelled; retention "keep all" and the copy timing stated (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-18: array storage (recommendation; draft v2.1)** Option a: records, MANIFEST / STARTS / LEDGER / BEGUN and ARRAY_LEDGER.json in git; *.npz outside git in a write-once archive with SHA-256 (rubiknetic.g6.ledger) for blocks above 10 solves; every array kept; an off-machine copy made before any verdict is reported; archive and copy locations named by the user in the first block's run-approval row. Source: G6_RECOMMENDATIONS_2026-12-22.md G-18. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-19 — Edge set

- **Question:** which planner edge set and carry tolerance does G6 use?
- **Options:** a) the G4 round-2 set unchanged; b) D30's edges after sign-off; c) carry tolerance 1e-4.
- **Recommendation:** **a** (`g6_compile.py:82`).
- **Rationale:** under P-208 (2) the controller is unchanged and c1-only removes 0 of the 17 edges
  (`C1_ONLY_PLANNING_STUDY.md:16`); b or c would be unvalidated changes to what G4 signs off.
- **Draft change (v2.1):** §2 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-19: edge set (recommendation; draft v2.1)** Option a: the G4 round-2 edge set unchanged (ranks 5, 6, 8 excluded; tag k8-x568-sg10; carry gate 10 mm); revisit only with a later, separately pre-registered straddle fix (P-208 (3)). Source: G6_RECOMMENDATIONS_2026-12-22.md G-19. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-20 — Build offline before sign-off

- **Question:** build G6 tooling before G4 sign-off?
- **Options:** a) yes, offline only (done: D49); b) wait.
- **Recommendation:** **a, confirmed**, offline only: no G6 compile or simulation before sign-off.
- **Rationale:** the tooling exists and is tested only with fakes; real starts stay refused by
  `REAL_EXECUTION_ENABLED = False` and scored starts by `G6_FROZEN = False` until the freeze commit.
- **Draft change (v2.1):** §9.2 row (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-20: offline build before G4 sign-off (recommendation; confirmation)** Option a confirmed: G6 tooling is built and tested offline only (fakes, no compile, no simulation) before the G4 sign-off; real and scored starts stay refused (REAL_EXECUTION_ENABLED = False, G6_FROZEN = False) until the G6 freeze commit. Source: G6_RECOMMENDATIONS_2026-12-22.md G-20. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-21 — RL placement

- **Question:** does RL appear in G6 v1?
- **Options:** RL comparison after the classical G6 baseline; "RL neutral for v1".
- **Recommendation:** **not in G6 v1**: the classical executor is the baseline (P-148 (a)); any RL comparison is a
  later, separately pre-registered study.
- **Rationale:** CLAUDE.md's order (classical controller first) and the reliability gap (draft v2 §0 item 3) make an RL
  arm in G6 v1 untestable at feasible N.
- **Draft change (v2.1):** none (already "out of scope", §1.2).
- **Decision-log row:**

```text
| P-2xx | **G6 G-21: RL placement (recommendation; draft v2.1)** No RL in G6 v1: the classical G4 executor is the baseline (P-148 (a)); an RL comparison is a later, separately pre-registered study. Source: G6_RECOMMENDATIONS_2026-12-22.md G-21. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-22 — Second verdict

- **Question:** register a second, separately written verdict?
- **Options:** a) primary only (G4 `criteria.py` read-only); b) the combined verdict with the code-independent
  re-scorer.
- **Recommendation:** **b**, described as code-independent, not author-independent.
- **Rationale:** the re-scorer found a primary gap (RS-1) on its first run; any disagreement gives RERUN_REQUIRED, so
  it can only make a verdict stricter; its out-of-scope families are listed in every combined verdict
  (`g6_rescore.py:89`).
- **Draft change (v2.1):** §7.5 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-22: second verdict (recommendation; draft v2.1)** Option b: the registered verdict is the combined verdict (primary g6_verdict + code-independent re-scorer g6_rescore, field-by-field; any disagreement RERUN_REQUIRED; a primary INVALID stands), stated as code-independent, not author-independent, with its uncovered families listed. Source: G6_RECOMMENDATIONS_2026-12-22.md G-22. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-23 — `MAX_STARTS`

- **Question:** how many starts may a G6 run use?
- **Options:** 6 as G4; other.
- **Recommendation:** **6, as G4** (`run.py:202`; `g6_integrity.py:101`).
- **Rationale:** the G4 precedent; after the last start never-started trials count as failures (G-27), so the cap
  cannot hide failures.
- **Draft change (v2.1):** §7.3 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-23: start cap (recommendation; draft v2.1)** MAX_STARTS = 6 per G6 run, as G4; after the last start never-started registered trials count as failures (G-27). Source: G6_RECOMMENDATIONS_2026-12-22.md G-23. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-24 (i), (ii), (iv) — R10 subset rule, k, no-record case

- **Question:** which trials does the reproducibility re-run take, how many, and what if a selected trial has no
  record? ((iii) severity decided by P-202: INVALID.)
- **Options:** (i) fixed rule / hand list; (ii) k per stage; (iv) a) RERUN_REQUIRED stated (code today), b) the next
  trial in the stage's SHA-256 ranking, c) unresolved, no label.
- **Recommendation:** **(i) the fixed rule `sha256_rank_per_stage`, key `"g6-r10-subset-v1"`; (ii) k = 1 per stage;
  (iv) b**, the next-ranked trial of the same stage, by a rule fixed before the run; until (iv) b is built and
  reviewed before the freeze, the code keeps a (`NO_RECORD_RERUN_RULE = "rerun_required"`).
- **Rationale:** (i) is outcome-blind and reads no record (`g6_rerun.py:88-98`); (ii) matches the cost (one stage-S +
  one stage-R re-run ≈ 3.0-5.1 h + 6.4-9.4 h, draft v2 §7.6); (iv) b is the brief's recommendation
  (`G6_DECISION_BRIEF_DRAFT.md:278`): under a, a crash of the selected trial would keep the run non-final forever,
  while b still checks one recorded solve per stage by a mechanical rule, like r + 1, and the no-record trial stays a
  failure in k/N.
- **Draft change (v2.1):** §5.4 and §7.6 state (iv) b as recommended, code pending (V2.1-8).
- **Decision-log row:**

```text
| P-2xx | **G6 G-24 (i), (ii), (iv): R10 re-run subset (recommendation; draft v2.1)** (i) fixed outcome-blind rule sha256_rank_per_stage with key "g6-r10-subset-v1" (no record read); (ii) k = 1 trial per stage; (iv) option b: if a selected trial has no original record, the next trial in the same stage's SHA-256 ranking is re-run instead, by this rule fixed before the run; the no-record trial stays a failure in k/N. (iv) b needs a record-aware selection step, built, tested and reviewed before the G6 freeze; until then the code keeps NO_RECORD_RERUN_RULE = "rerun_required". (iii) stays as decided (P-202: INVALID). Source: G6_RECOMMENDATIONS_2026-12-22.md G-24. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-25 — S1 pass / RCA line

- **Question:** how is Part 1 (10 stage-S compiles) read?
- **Options:** a) all 10 compile and pass the G6 gate, else RCA; b) ≥ 8/10; c) stage-R rule only.
- **Recommendation:** **a** (`S1_PASS_RULE = "all"`, `g6_compile.py:94`).
- **Rationale:** the strictest option and the code default; a compile failure at solve length is new information that
  should be understood before Part 2, and r + 1 (G-8) handles failures in registered lists, not in this feasibility
  check.
- **Draft change (v2.1):** §3.3 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-25: S1 reading (recommendation; draft v2.1)** Option a: S1 Part 1 reads PASS only if all 10 stage-S specs compile and pass the G6 gate; otherwise RCA and Part 2 does not start (code S1_PASS_RULE = "all"). Source: G6_RECOMMENDATIONS_2026-12-22.md G-25. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-27 — Begun trials without a record

- **Question:** do begun trials that leave no record count in N?
- **Options:** a) yes, as failures; b) exclude, report INCOMPLETE only.
- **Recommendation:** **a** (`g6_verdict.py:393-395`).
- **Rationale:** the long solves are the likeliest to crash; excluding them would bias k/N upward. a is the code
  default and the transparent-denominator rule (H5).
- **Draft change (v2.1):** §5.4 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-27: trials without a record (recommendation; draft v2.1)** Option a: a begun registered trial without a record is a failed solve in N (reason OTHER / no_record), and after the run ends every never-started registered trial also counts as a failure (NO_RECORD_RULE = "count_as_failure", NEVER_STARTED_AT_END_RULE = "count_as_failure"). Source: G6_RECOMMENDATIONS_2026-12-22.md G-27. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### G-32 — Per-solve wall cap inside a tour (first runs)

- **Question:** how does the per-solve wall cap act during the first preparation runs?
- **Options:** a) flag only; b) runner watchdog kill (no record, a failure under G-27); c) a `seq_tour` time limit (G4
  frozen-file change).
- **Recommendation:** **a for S2, S3 and block P**; b or c is decided before the G6 freeze from S3 wall times (that
  part waits for S3).
- **Rationale:** with no measured full-solve wall time, a kill threshold would be a guess that could turn a slow but
  correct solve into a failure; the flag (`g6_exec.py:342`) records the event, and the S1 plan stops and re-budgets
  after a flagged solve (S-5). `seq_tour.scored_tour` has no time limit (`seq_tour.py:1251-1269`).
- **Draft change (v2.1):** §6.3 relabelled (V2.1-1).
- **Decision-log row:**

```text
| P-2xx | **G6 G-32: per-solve wall cap, first runs (recommendation; draft v2.1)** Option a: flag only (over_per_solve_wall_cap) for S2, S3 and block P; an over-cap solve finishes and the run then stops and re-budgets (S1 plan S-5). Watchdog (b) or a seq_tour time limit (c) is decided before the G6 freeze from S3 wall times. Source: G6_RECOMMENDATIONS_2026-12-22.md G-32. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

### PF-1 — G-29 (m = 1) at PR2 rates (descriptive)

- **Question:** does G-29 (m = 1) need a change at the PR2 all-hold rates?
- **Options:** keep (decided); change.
- **Recommendation:** **keep**, unchanged.
- **Rationale:** at the PR2 all-hold point the rule almost never stops stage R (`S1_PILOT_PLAN.md` §7.4): it guards
  against a broken executor, as intended; changing a decided rule on a projection would be post hoc.
- **Draft change (v2.1):** none.
- **Decision-log row:** covered by the PF-1 / PF-2 row under PF-2 above (one row for both).

## 3. Waiting on PR3 or the G4 freeze (register §2; not answered here)

| # | Why it waits |
|---|---|
| U-5 | Needs PR3's result: if PR3 fails or ends INCOMPLETE the scope returns to the user (P-210 (2)); G6 then has no executor of record and nothing to propose before that decision |
| G-9 (C6, C7) | Changes or acceptances concerning G4-frozen files (`seq_tour.py:90` SEEDS_OK, the retry budget) can be made only at or after the G4 sign-off; C7's value needs S2 / S3 retry counts |
| G-33 | The G4 freeze commit to pin does not exist yet (P-212 (6)) |
| G-11 (memory gate) | Needs PR3 peak RSS (G4 re-derives its own, P-212 (5)) and block P's measured solve RSS |
| G-11 (block cap, watchdog) | Needs S3 wall times, which need the G4 sign-off |
| W-1 | The scope phrase exists only if PR3 passes; U-4 fixes its G6 form now, the code change waits |
| W-2 | The §8 threshold table is copied from the signed-off G4 pre-registration, rewritten in the freeze commit (P-211 (e)) |
| W-3 | The PR3 exposure (282-operation `ASSUMPTION`) is replaced from `pr3_pilot_final` (P-212 (5)) |
| S1 approval row | The machine-time approval for S1 needs the G4 sign-off and the P-201 (3) / P-212 (6) queue; S1-1, S1-2, G-7, G-12, G-25 above complete its content |
