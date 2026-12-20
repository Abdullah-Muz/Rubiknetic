# G4 round 3: two variants the user could approve (PROPOSAL, NOT IN FORCE, 2026-12-20)

**Status: `PROPOSAL`. Nothing here is decided or applied.** PR2 failed 7 of 10 (P-207). P-193 (e) caps pre-freeze
pilots at two rounds and P-199 (2) says no third round follows automatically. A round 3 exists only if the user
amends those rows. The scope choice between options A, B, C, D and E (`docs/G4_SCOPE_DECISION_BRIEF_FILLED.md`, with
`docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md`) is the user's. This note sets out two concrete round-3 variants, **V-B** (c1
holds only, PR2 controller) and **V-A** (a controller/planner fix, both holds), with what each would need. **It
recommends neither, and it does not recommend a round 3 over options C, D or E.**

No MuJoCo simulation, replay, compile or rendering was run for this note. `docs/DECISION_LOG.md`, the master
specification, `VALIDATION_PLAN.md`, frozen files and anything under `pilot_r2/` were not edited. The variant-B code
change is a patch file (`experiments/D56_g4_round3/patches/B01_c1_only_scoring.patch`), not applied; it was applied
only in a throwaway copy on the WSL disk to run the affected tests (§B(b)).

Labels: `FACT` (read in code, a decision row, a record or a committed result; source given), `INFERENCE` (reasoned
or computed from facts), `ASSUMPTION` (taken as given, not checked), `PROPOSAL` (text the user could approve).

Sources: `docs/DECISION_LOG.md` on `main` (`28386d2`, rows P-183, P-187, P-193, P-196, P-199 to P-207, read only);
`docs/VALIDATION_PLAN.md`; `experiments/D51_pr2_rca/OPTION_DESIGNS.md` and `OPTION_TESTS_READY.md`; the D36 PR2 report
`experiments/D36_pilot_report/results/pr2_pilot_final.json` (`main`); the G6 lane's
`experiments/D49_g6_offline/C1_ONLY_PLANNING_STUDY.md` (branch `g6-offline-tools` `fcff316`, read only, not
duplicated); the freeze patch series on `g4-postpilot-prep` (`experiments/E9_scored_g4/patches/`).

---

## 0. One paragraph each

**Variant V-B (c1 holds only, no controller change).** Round 3 runs PR2's controller code unchanged (`2276c24`
controller paths) with every B receive at the one-layer depth (14 mm, `handoff.HOLDS["c1"]`), on fresh seeds
28163-…, under an amended round cap. The scored run then becomes 30 c1 trials (20 clean, 10 fault). Code: scoring
and trial-list files only (`scored_list.py`, `criteria.py`, a new `pilot_r3/make_trials.py`, their tests); no
planner, compiler or controller file changes, and every plan compiled today is valid for a c1 tour as it is (§B(b),
D56 check). G4's claim narrows to one-layer receives; straddle becomes a documented limitation. It does not remove
the core-rotation mechanism (causes 1 and 5): c1 turns reached 78 % of the 2.0° limit in PR2 and 91 % in D10.

**Variant V-A (fix, then a new pilot, both holds).** Round 3 runs a controller and/or planner change chosen after
the prepared replays (Q1, Q2, Q4, C5, C5b, X4, X6), keeping both holds balanced as registered (P-183 D9). The fix
family is left open here: the candidates are D51's A1 (cage receive), A2 (receiver roll matched from encoders), A3p (D51's A3, renamed here so it is not confused with variant labels)
(planner: orthogonal pad axes), A4 (pre-turn squaring grip) and A5 (planner exclusion of the worst edges). Code:
files under the G4 controller paths (P-199 (2): a controller change would void any earlier pilot of record; PR2
failed anyway), with development runs on development seeds only and a bit-identical regression where the fix is
switched off. The claim, if it passes, is G4 as registered for both holds, with the fix disclosed as designed from
PR2's failures.

**Does c1-only still meet the G4 gate as written?** `INFERENCE`: **yes, as written.** The gate
(`docs/VALIDATION_PLAN.md`, "G4 — Multi-move bimanual autonomy (Phase 4)") never mentions the receive depth (quoted in
§1). What c1-only narrows is the **pre-registration** (P-183 D9 "both holds, balanced"; D2 "10 per hold"), not the
gate. The narrowing must still be disclosed as a limitation and recorded as a decision-log amendment.

---

## 1. The G4 gate text and what each variant claims

`FACT`, `docs/VALIDATION_PLAN.md`, verbatim:

> ### G4 — Multi-move bimanual autonomy (Phase 4)
>
> - [ ] Unique cube/orientation/arm frames validated; no ambiguous move notation.
> - [ ] Planner generates only kinematically feasible, collision-checked candidate actions.
> - [ ] Regrasp, support transfer and role swap performed without cube teleportation.
> - [ ] Physical/logical state continuity across multiple nonparallel moves verified.
> - [ ] Failed manipulations trigger bounded retry/replan/stop, not a hidden reset.
>
> **Pass:** independent multi-move autonomous demonstrations with reproducible state traces.

- `FACT`: neither the gate nor `RUBIKNETIC_MASTER_SPEC.md` mentions c1, straddle, one-layer or two-layer receives
  (text search, both files). The two holds enter at P-183 D9 / D2 and P-187 #12 a (pre-registration decisions).
- `FACT` (code, and the G6 lane's study §1): the hold is B's insertion depth when B receives the cube; it matters only
  while B holds (from an A→B handoff to the next B→A handoff). Turns are always held by A; B turns at the one-layer
  depth under either hold (`seq_tour.py` l. 880-883). Regrasp, support transfer and role swap (A→B and B→A handoffs,
  carries) happen in a c1 tour exactly as in a straddle tour.
- `INFERENCE`: a c1-only scored run can check every gate item. The spec's later requirement "both arms must be able to
  stabilize/turn or an approved different strategy must make handoff feasible" (master spec l. 81) is not affected by
  the hold depth (in both holds only A stabilises during turns).
- `INFERENCE`: what c1-only cannot claim is that two-layer receives work. G4's report would state: "pre-registered
  six-move bimanual tours pass every G4 check with one-layer (c1) receiving grips; two-layer (straddle) receives were
  tried in two pre-freeze pilots (D10, PR2) and are a documented limitation" with D51's evidence (A2 band calibrated
  on one-layer closures, +0.56 mm straddle shift; 3 straddle core-rotation excesses).
- Whether the gate's "Pass" should be read more narrowly than written is the user's reading to record; this note
  proposes no gate amendment for either variant.

---

## Variant V-B: c1 holds only

### B(a) Decision-log amendment text (`PROPOSAL`; to be written as new rows, never by editing old rows)

"P-NEW" is a placeholder for the next row number. Each amended row keeps its text; the new row states the amendment.

1. **Round cap (amends P-193 (e) and P-199 (2)).**
   > P-NEW-R. G4 pre-freeze pilot round 3 authorised (user, <date>: "<words>"). P-193 (e) is amended from 2 to 3
   > rounds; round 3 is the last: if it fails, no fourth round follows and the next step returns to the user as a
   > scope decision, as P-199 (2) says for round 2. P-199 (1) (every tour that runs counts) and P-199 (3) (D-3 fault
   > smoke tours after the pilot, on the code to be frozen) apply to round 3 with "round 2" read as "round 3". PR2
   > (P-207) and D10 (P-193 (a)) stay recorded negative results and are not re-judged. The round-3 design was chosen
   > after all 10 PR2 records and the D51 root-cause analysis were read, and after the interim view at 6 of 10
   > (P-203); every round-3 report states this.
2. **Scope (amends P-183 D9 and D2, P-187 #12 a, P-196 "Holds").**
   > P-NEW-B. G4 is narrowed to one-layer (c1) receives. Every pre-freeze round-3 tour and every scored trial uses
   > hold c1 (B insertion 14 mm, `handoff.HOLDS["c1"]`); P-183 D9 ("both holds, balanced") is replaced by "c1 only";
   > P-183 D2 becomes 20 clean scored tours, all c1; P-187 #12 a's hold-by-parity rule becomes "c1 for every seed"
   > (seed sub-blocks, fault order TF1..TF5 and re-run seeds 33000/33001 unchanged, all c1); fault blocks stay
   > n = 2 per TF (P-187 #11 a), both c1. Straddle receives are a documented limitation of G4, with the D51 evidence.
   > The controller code is unchanged (no file under the controller paths changes). The G4 gate text is unchanged;
   > the claim is "G4 for c1 receives".
3. **Seeds (amends P-193 (b), extends P-196).**
   > P-NEW-S. PR2's seeds 28151-28162 (run 28151-28160; compiled 28161-28162) and their draws 528151-528162 become
   > development data (as P-193 (b) did for D10). Round 3 uses fresh seeds from 28163-28186, inside `seq_tour.SEEDS_OK`
   > (no controller-path change), re-audited before compile (method of `pilot_r2/README.md` "Seed audit"). Plan draw =
   > seed + 500000 (528163-528186). See §(c) for the size and the top-up rule.
4. **Pilot design and pass rule (as P-196 / P-200 for round 2).**
   > P-NEW-P. Round 3 (label R3): <size from §(c)>; pass rule <from §(c)>, fixed before compile; run state COMPLETE;
   > kill-and-resume check repeated; D8 PASS required; a carry RCA trigger is a finding, not a failure (as P-200 (1)).
   > Scored `min_free_mem_gb` re-derived by the P-186 (2) rule from max(PR2, R3) peak RSS (the code is the same);
   > selfcheck record = the lowest-seed R3 trial with a ledger line (replaces P-200 (3)'s PR2 key). Zero-diff baseline
   > (P-193 (d)) = the round-3 launch commit.
5. **Order after round 3 (amends P-201 (3), P-202 (1)).**
   > If R3 passes: merges and freeze in the P-201 (3) order with "PR2" read as "R3"; D-3 smoke tours (already c1 only,
   > P-188 D-3 a) before D45 stage 0; E4A/E7A decided with this row (P-204 (1)).
6. **G6 (not a G4 row; for the G6 pre-registration draft).** G6 would need the same hold rule (c1 for every solve):
   the G6 lane's study §4 lists the places (`g6_runner` / `g6_integrity.HOLD_BY_SEED_PARITY`, draft v1 §3.2).

### B(b) Code changes (`FACT` for where the hold is set; the patch is a `PROPOSAL`)

**Where hold types are chosen.** Not in the planner: `experiments/D28_g4_planner/planner.py` has no hold input
(state = holding arm, grasp, cube orientation; `plan()` has no hold parameter) and `compile.py` checks B's receive
line, A's transits and the carry's stand clearance at **both** depths (`transit.DEPTHS`). The G6 lane found the same
(`C1_ONLY_PLANNING_STUDY.md` §1-§3: c1-only removes 0 of 17 allowed edges; 110/110 development solutions plannable
with identical plans). The hold is set in exactly these places:

| Place | What it does | Frozen? (`run.py` FROZEN_PATHS, pending G4; `post_pilot_check.CONTROLLER_PATHS`) | V-B change |
|---|---|---|---|
| `D26_handoff_pilot/handoff.py` `HOLDS = {"c1": 0.014, "straddle": 0.025}` | the two depths (vocabulary) | G4 frozen, controller | none |
| `D28_g4_planner/seq_tour.py` `run(seed, hold, plan)`, `--hold` (default c1) | uses `HO.HOLDS[hold]` for B's insertion (l. 287, 883) and records `hold` | G4 frozen, controller | none |
| `E9_scored_g4/run.py` `HOLDS` (l. 210), trial check l. 352 | refuses a hold not in HOLDS; passes the trial's hold to seq_tour | G4 frozen, runner | none (c1 is in HOLDS) |
| `E9_scored_g4/pilot_r2/make_trials.py` `hold_for` (`index` / `parity`) | round-2 trial list | not frozen | none (not edited; under `pilot_r2/`) |
| `E9_scored_g4/scored_list.py` R3 (balance), R4 `HOLD_BY_SEED_PARITY`, R9 comment | scored list rules | G4 frozen, scoring | **c1 only** |
| `E9_scored_g4/criteria.py` `N_CLEAN_PER_HOLD`, aggregate `per_hold` | verdict report | G4 frozen, scoring | **20 c1; `SCORED_HOLDS`** |
| tests `test_g4_scored_list.py`, `test_g4_criteria.py` | as above | G4 frozen, tests | updated |
| new `E9_scored_g4/pilot_r3/make_trials.py` + `tests/test_g4_pilot_r3_trials.py` | round-3 list: hold c1 for every seed; refuses PR2 seeds | new | **new** |

The patch `experiments/D56_g4_round3/patches/B01_c1_only_scoring.patch` (6 files, +150/−26, LF) does exactly the
bold rows. Not touched: any controller path, the planner, the compiler, `run.py`, `verdict.py`,
`PREREG_REV3_CANDIDATE.md` (its §3.2/§4 hold text would be rewritten at the freeze with the other revision-3 fills;
not drafted here).

Validation (`FACT`, 2026-12-20, a partial copy of this worktree on the WSL disk, not a git worktree): `git apply`
clean; `tests/test_g4_scored_list.py`, `tests/test_g4_criteria.py`, `tests/test_scored_g4_runner.py` (+ the new
`tests/test_g4_pilot_r3_trials.py`): **before 510 tests, 1 failure; after 513 tests, the same 1 failure**
(`test_frozen_paths_exist_and_keep_the_provisional_note`, which fails before and after because the partial copy
leaves out large frozen files; not caused by the patch). Against the freeze series (`g4-postpilot-prep`): patches 04,
05, 07 and 09 apply to `criteria.py` / `tests/test_g4_criteria.py` before or after B01; patch 01's `scored_list.py`
hunks do not apply to this base with or without B01 (01 expects the merged freeze-prep base; its hunks are at l. 60
and 508, B01's at l. 84-110, 185, 304, so no overlap). `INFERENCE`: B01 should be re-checked with
`tools/apply_freeze_patches.sh --check` on the real merged base.

Offline check of what B changes (`FACT`, `experiments/D56_g4_round3/b_paths_check.py`, static reads only,
`results/b_paths_check.json`, 22 MB peak RSS):
- Patch paths: 4 on the pending G4 FROZEN_PATHS (`scored_list.py`, `criteria.py`, two tests), 2 new; **0 controller
  paths** (`tools/post_pilot_check.py` CONTROLLER_PATHS). Class (`tools/sim_import_graph.py` rules, branch
  `g4-launcher-fix`): scoring and tests. So P-199 (2)'s voiding clause (a change under the frozen controller paths) is
  not triggered by V-B.
- Planner: `planner.py`, D22 `graph.py`, `compile_batch.py` contain no hold vocabulary; `compile.py` names the depths
  10 times, 8 of them iterating over both; the 2 single-depth uses are the B parking pose recorded for the carry and
  the +x turn line, both at the one-layer turn depth (hold-independent by design).
- Executor: `seq_tour.py` reads `hold` at 4 places: `HO.HOLDS[hold]` twice (B insertion), the record field, and the
  call `run(seed, hold, plan)`.
- Plans: 20 committed compiled plans (2 dev, 6 D10, 12 PR2) have no hold field and store every depth-dependent result
  for both depths (37 carries in dev/D10 plans predate the stand gate and store no per-depth stand clearance; their
  clearance loop ran at both depths). **Every plan compiled today is valid for a c1 tour as is; ops per tour are
  unchanged** (PR2 plans 27.3 ops, 22-32; with t0 28.3).
- The G6 lane's planner study (not repeated): c1-only removes 0 of 17 allowed edges; 110/110 development solutions
  plannable with identical plans (`C1_ONLY_PLANNING_STUDY.md`).

### B(c), B(d), B(e): see §(c), §(d), §(e) (shared with V-A).

---

## Variant V-A: fix, then a new pilot, both holds

### A(a) Decision-log amendment text (`PROPOSAL`)

1. **Round cap:** P-NEW-R as in V-B, item 1.
2. **Fix (new row, as P-195 for the carry fixes).**
   > P-NEW-A. Controller/planner fix ⟦FIX: chosen after the replays⟧ approved for round 3. Evidence ⟦replay and
   > option-test results⟧. Development runs on development seeds only (P-193 (b)); acceptance: a bitwise prefix
   > regression with the fix disabled (as P-194), the static guards `tests/test_d28_seq_tour_static.py` and
   > `indep_check.py` unchanged and passing, and the fix's own pre-stated test (OPTION_DESIGNS §1.2) passed. The fix is
   > disclosed as designed from PR2's failures. If the fix adds modules, the controller list (P-201 (1)) is re-derived
   > with `tools/sim_import_graph.py`.
   - plus, depending on the family: **A2** extends P-176 (receiver feedback, robot state only) from position to
     orientation; **A3p / A5** need P-183 D6 re-checked (plan exclusions and compile failures ≤ 5 % of draws) and a
     P-183 D1-type exclusion row for any excluded edge; **A1 / A4** need their squaring-step contacts judged by a
     criterion fixed in the pre-registration (OPTION_DESIGNS A4 "honesty condition").
3. **Seeds:** P-NEW-S as in V-B (same block; holds by seed parity as P-196).
4. **Pilot and pass rule:** P-NEW-P as in V-B, except `min_free_mem_gb` is re-derived from R3 only (the code changed).
5. **Order:** as V-B item 5, and D45 stage 0 must run on the new frozen code (OPTION_DESIGNS §1.4).

### A(b) Code changes: placeholder (`PROPOSAL`; the replays choose)

⟦FIX: left open. Candidates and what decides between them:⟧

| Candidate (D51 `OPTION_DESIGNS.md` §1.2) | Targets | Files (all under the G4 controller or compiler paths) | Decided by | Effort (`ASSUMPTION`) | Added time per tour |
|---|---|---|---|---|---|
| A1 cage receive (squaring by pad contact at every receive) | cause 1 (pad-plane part), cause 2 cube-in-A part | `seq_tour.py` receive phases | X4 / C5 / C5b (is the excess removable by squaring?), then the A1 mechanism test (dev seeds 29881-29886) | 2-3 days | +5-15 min |
| A2 receiver roll matched from both arms' encoders | cause 2 (A2 width), part of cause 1 | `seq_tour.py` `b_receive`, `a_receive` | Q2 P2b; prepared test 2 (`a2_check.py`, 1.3-2 h) | 1 day | +2-4 min |
| A3p planner: orthogonal pad axes at consecutive receives | cause 1 (pad-normal part); useful only with A1 | `planner.py`, `compile.py` + recompile | offline coverage RAN (OPTION_TESTS_READY §1); in-tour check after A1 | 1-2 days | +3-8 min |
| A4 pre-turn squaring grip | cause 1 (pad-normal part) | `seq_tour.py` turn | as A1; honesty condition | 2-3 days | +13-20 min |
| A5 planner exclusion of the worst edges (t18's +y half turn; t2/t8's +x edge) | cause 5 / the +x half-turn push | allowed set (`compile_batch.py` args), P-183 D1-type row | C5, C5b, Q4; still post hoc | < 1 day | 0 (may add handoffs) |

`INFERENCE` (T10 addendum §2.2, brief §2.1): two of three excesses (t2, t8) are cause-1 overshoots on the same +x
edge, t18 is cause 1 plus a turn-type rotation; squaring addresses part of every excess but not the turn-type part,
and the A2 stop (cause 2) is separate. No fix has been tested in MuJoCo.

### A(c), A(d), A(e): see §(c), §(d), §(e).

---

## (c) Seeds, pilot size and pass rule (both variants)

### Seeds (`FACT` audit, 2026-12-20; `PROPOSAL` range)

- `seq_tour.SEEDS_OK = ((29875, 29899), (28100, 28199))`; a seed outside it needs a controller-path change (`FACT`,
  `seq_tour.py` l. 90, 279). 29875-29899 are all used (P-180). 28100-28150 are used (pilot_r2 README audit). PR2
  compiled 28151-28162 and ran 28151-28160 (P-196, P-207).
- Audit of **28163-28199** and draws **528163-528199** (`FACT`): `git grep` of all 71 local branches (`.py .json .md
  .sh .conf .txt .csv`) for those numbers as whole tokens: no seed use; hits are range text ("28151-28199" guards in
  D45 `inject.py`/DESIGN, D52/D47 exclusion lists), the D49 seed registry (`seed_audit.py`: "28163-28199 approved-unused,
  P-196 fresh range approved for the PR2 pilot only"; "528163-528199 approved-unused") and G3 training CSV numbers
  (times/steps, as in the round-2 audit). File-name search of the main tree, every `Rubiknetic_wt_*` worktree,
  `Rubiknetic_private_handoff` and `/home/fwdev` (depth 4): no file named with 28163-28199 or 528163-528199. D55's
  scaling bench uses 29899 only and forbids 28145-28162.
- **Contention (`FACT`):** the G6 lane lists "unused dev seeds 28163-28199" as one option for its preparation runs,
  needing its own approval (`D49_g6_offline/G6_DECISION_BRIEF_DRAFT.md` §3.2 (i)). Both cannot use the whole block.
- **Proposed (`PROPOSAL`):** G4 round 3 takes **28163-28186** (24 seeds; draws 528163-528186), from the low end:
  10-tour pilot 28163-28172 (+ top-up 28173-28174); 20-tour pilot 28163-28182 (+ top-up 28183-28186). **28187-28199**
  (13 seeds) stay unassigned for the G6 decision. Re-audit before compile, as P-196. The P-196 E_z top-up rule is
  kept and scaled: add seeds until the plans hold ≥ 15 E_z releases (10 tours) or ≥ 30 (20 tours), at most 2 / 4
  seeds. Under V-B the holds are all c1; under V-A by seed parity (even c1, odd straddle).

### Pass probability and evidence (`INFERENCE`; `experiments/D56_g4_round3/pass_probability.py`, tours independent at one per-tour rate p, an `ASSUMPTION`)

Per-tour pass rates p (sources: filled brief §1.1a / §3.0, T10 addendum): 0.478 = c1 5/5 two-sided 95 % lower bound;
0.65 = PR2 per-op any-failure rate over 28.3 ops; 0.70 = PR2 7/10; 0.899 = PR2 tour-ending failures only; 0.972 =
OPTION_DESIGNS S6 normal-tail sketch for c1 core rotation alone (P(10/10) = 0.75); 0.978 = the rate at which 10/10
passes 80 % of the time; the rest round values. **Which p applies to which variant is not known**: for V-B the c1 data
are 5/5 tours and 0/141 ops (post hoc, interval 0.48-1); for V-A it depends on a fix not yet tested.

| Pilot rule | p = 0.478 | 0.65 | 0.70 | 0.80 | 0.899 | 0.95 | 0.972 | 0.978 | 0.99 | A pass shows p ≥ (one-sided 95 %) | P(scored 30/30) at that bound |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 of 10 | 0.001 | 0.013 | 0.028 | 0.107 | 0.345 | 0.599 | 0.753 | 0.801 | 0.904 | 0.741 | 0.0001 |
| 20 of 20 | 0.000 | 0.000 | 0.001 | 0.011 | 0.119 | 0.358 | 0.567 | 0.641 | 0.818 | 0.861 | 0.011 |
| ≥ 19 of 20 | 0.000 | 0.002 | 0.008 | 0.069 | 0.386 | 0.736 | 0.893 | 0.929 | 0.983 | 0.784 | 0.0007 |
| ≥ 18 of 20 | 0.000 | 0.012 | 0.035 | 0.206 | 0.671 | 0.924 | 0.983 | 0.991 | 0.999 | 0.717 | 0.00005 |
| scored run 30 of 30 (for reference) | 0.000 | 0.000 | 0.000 | 0.001 | 0.041 | 0.215 | 0.427 | 0.513 | 0.740 | | |

Reading (`INFERENCE`):
- At PR2's observed 0.70, every pilot rule above passes with probability ≤ 0.035. A round 3 is worth its machine
  time only if the true per-tour rate is well above PR2's (≥ about 0.95), which for V-B rests on 5 post hoc c1 tours
  and for V-A on an untested fix.
- No pilot outcome makes the scored run likely: even 20/20 only shows p ≥ 0.86, where 30/30 has probability 0.011.
  The pilot is a feasibility screen (pilot_r2 README, research brief §E), not a predictor of the scored result.
- 20 tours instead of 10 lower the chance of passing under the all-pass rule (0.60 → 0.36 at p = 0.95); they buy a tighter bound
  (0.86 vs 0.74) at twice the machine time.

### Proposed pass rules (`PROPOSAL`; one to be chosen and fixed before compile)

- **R-10/10** (as P-200 (1)): 10 tours, every tour passes. Matches the scored run's zero tolerance. A pass shows
  p ≥ 0.74 (one-sided 95 %), which is far below what 30 of 30 needs.
- **R-20/20**: 20 tours, every tour passes; p ≥ 0.86. About twice the machine time; stricter than R-10/10 at every p.
- **R-19/20** or **R-18/20**: 20 tours, at most 1 or 2 failures. Easier to pass, but a pass says less (p ≥ 0.78 /
  0.72) and a pilot that passes with failures predicts a scored run (30 of 30, zero tolerance) that probably fails,
  unless option C (a statistical scored bar) is adopted too. A tolerant pilot rule paired with a zero-tolerance scored
  rule is internally inconsistent; it is listed because it was asked for, not proposed.

---

## (d) Machine time and calendar (`INFERENCE` from the `FACT`s cited; one MuJoCo job at a time)

| Step | V-B | V-A |
|---|---|---|
| Development | 1-2 days (`ASSUMPTION`, OPTION_DESIGNS §2.1: patch done, tests, pre-registration text) | 5-8 working days (`ASSUMPTION`, OPTION_DESIGNS §0), after the replays |
| Replays / option tests before the pilot | 0 (the prepared replays about 5 h are optional for V-B) | about 5 h replays + 5-8 h option tests (OPTION_DESIGNS §1.3: 10-13 h in all) |
| Compile | 12 plans 0.8 h, 24 plans about 1.6 h (`FACT`: PR2 compiled 12 plans in 2872 s with 3 workers) | the same, plus a recompile if the planner changes |
| Pilot, 10 tours | about 24.5 h (`FACT`: PR2 c1 tours 6520-12473 s, mean 8834 s = 2.45 h; range for 10 tours 18-35 h) | 24-36 h (PR2 complete tours mean 2.42 h; OPTION_DESIGNS: +5-35 min per tour for the fixes) |
| Pilot, 20 tours | about 49 h (36-69 h) | 50-72 h |
| After a pass: freeze path | 69-89 h + D-3 smoke 5-8 h + D45 stage 0 5.5-14 h (brief §3, P-201 (2)) | same, on the new code |
| Calendar to a pilot verdict | about 3 days (10 tours) or 4 days (20 tours) after the user's rows | about 8-12 days (10 tours) or 9-13 days (20); the D10→PR2 cycle took 6 days (`FACT`: P-193 2026-12-12, PR2 launch 2026-12-18) |
| Calendar to a G4 verdict (pilot passes) | + about 4-5 days of machine time | + about 4-5 days |

---

## (e) What is voided and what carries over (both variants unless marked)

| Item | V-B | V-A |
|---|---|---|
| PR2 (P-207) and D10 (P-193 (a)) | stay recorded negative results; not re-judged; not counted toward round 3 (P-199 (1): selecting PR2's 5 passing c1 tours after the fact would be post hoc) | same |
| PR2 records, logs, D36 report (`c1a0584`), D51 tables and predictions T1-T7 | carry over as development evidence and disclosures (RCA, X9 timing note) | same; also the baseline for the fix's in-tour tests (OPTION_DESIGNS A1 (c), A2) |
| PR2 seeds 28151-28162 | become development data (P-NEW-S) | same |
| PR2 as "pilot of record" (P-196, P-199 (2), P-200 (2)-(3)) | replaced by R3 | replaced by R3; P-199 (2): the controller change alone would also void it |
| Scored `min_free_mem_gb` (P-200 (2), from PR2 peak 727 MB → 2.0 GB) | re-derived from max(PR2, R3) (same code) | re-derived from R3 only |
| Freeze patches 01-09 (P-202 (2), P-204 (2)-(3)) | carry over; B01 touches `scored_list.py` (01 also does, no overlapping hunk) and `criteria.py` (04, 05, 07, 09 also do): 04/05/07/09 apply before or after B01; 01 needs the merged base (§B(b)); re-check the series with B01 on the real base | carry over; untouched by a controller fix unless the fix changes criteria; re-run `tools/apply_freeze_patches.sh --check` |
| Patch 03 (E3A) | writes selfcheck key `PR2/s28151` (`FACT`, APPLY_ORDER.md); with R3 as pilot of record it must be changed to the R3 key and re-reviewed | same |
| `tools/post_pr2.sh` flow and APPLY_ORDER ("after the PR2 verdict PASS") | written for a PR2 pass; needs an R3 reading (documentation and launcher change, not frozen code) | same |
| P-206 (part D approved, report-only) | carries over; its conditions were met on D10 records and do not depend on the round | same |
| P-201 (1) 41-entry controller list | unchanged (no controller file changes) | re-derive if the fix adds modules |
| D-3 smoke tours (P-188 D-3 a, P-199 (3)) | after R3; already c1 only | after R3, on the new frozen code |
| D45 stage 0 (P-201 (2)) | after R3; trial list unchanged | after R3, on the new code |
| G6 / G5 merges (P-201 (3)) | wait for the freeze; G6 needs a c1 hold rule (G6 lane §4) | wait for the freeze; no G6 hold change |
| P-203 disclosure | carried into every R3 report, plus "R3 designed after all 10 PR2 records were read" | same |

---

## What this note does not do

It recommends no variant and no option. It does not start a compile, a pilot or a replay. It does not edit the
decision log, the gate or any frozen file. Combining variants (for example V-A + V-B, or V-B + option C) is possible; the
amendments above would then be combined.
