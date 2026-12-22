# G4 round 3: two variants the user could approve (PROPOSAL, NOT IN FORCE, revision 2, 2026-12-20)

> **Status note (2026-12-22, docs-status-sync):** decided. Variant B (revision 2) was confirmed by P-209 to P-212 (`cf6f6ad`); the draft rows below became P-NEW-R → P-209 (round cap 3; P-210 applies P-199's rules to PR3), P-NEW-B → P-211 (c1-only amendment), P-NEW-S and P-NEW-P → P-212 (1) and (2) (seeds, pilot); variant A (P-NEW-A) was not adopted; the label is PR3, not R3. The P-208 (1) replays were deferred until after PR3 (P-209). Kept as written.

## Revision 2 (2026-12-20): what changed and why

Revision 1 is `g4-pr2-rca` `8838b3e`. The independent review (`experiments/D56_g4_round3/REVIEW_ROUND3_INDEPENDENT.md`,
`4b0270a`) returned **SOUND WITH CHANGES** (M1-M4, m1-m7). Since revision 1, P-208 (main, 2026-12-20) approved
variant B **in principle**: 10 tours on seeds 28163-28172, pass rule 10 of 10, c1 disclosed as post hoc. The round-cap
amendments, the pre-registration amendment, patch B01 and the trial list are recorded only after this review, the
replays and the user's confirmation. This revision answers the review. It is still a `PROPOSAL`: nothing in it is
in force.

| Review item | What revision 2 does | Where |
|---|---|---|
| M1 (c1 evidence not significant, confounded; no c1-anchored row) | States the non-significance (Fisher one-sided p = 0.083, two-sided 0.167, tour level; the op-level p = 0.047 ignores clustering) and the confound with seed parity and the plan draw (P-196). Adds a c1-data predictive row (`INFERENCE`, uniform prior): P(R3 10/10) 0.33-0.38; P(R3 10/10 **and** scored 30/30) 0.11-0.13 | §0, §(c) table and "Reading" |
| M2 (the scope must travel with the claim) | Every statement of a G4 pass must carry **"(c1 one-layer receives only, narrowed after PR2)"**. §0's headline becomes "yes as written, but only through a post-data narrowing of the pre-registration" | §0, P-NEW-B, row draft 3 |
| M3 (forking paths disclosed but not controlled) | Pre-registration text: no further subsetting, no exclusion or re-judging by subset, no pooling of PR2's c1 tours with R3. Cites P-168 D-2 (2026-12-02, a pre-data preference for C1) as a partial mitigation | P-NEW-P, row draft 3 |
| M4 (freeze-patch rework understated) | Lists what must be regenerated and reviewed: `apply_freeze_patches.sh` key format and its tests, patch 01 (item 17 and the PREREG hold text), patch 03 (selfcheck key), the PREREG §3.2/§3.4/§4 hold text, APPLY_ORDER / SERIES_REAL hashes, with the ordering rule. The tooling itself is the round-3 execution kit lane's (`g4-round3-kit`) and is not drafted here | §(e), §(d) |
| m1 (`SCORED_HOLDS` unused in `criteria.py`) | Patch **B01 v2**: the report's `per_hold` iterates `SCORED_HOLDS` and lists any other hold seen, so a V-B verdict prints `{"c1": 20}`, and a stray straddle record shows rather than hiding | §B(b) |
| m2 (seed guard too wide) | B01 v2's `pilot_r3/make_trials.py` refuses any seed outside 28163-28172 (P-208 (2)) and, unless `--partial` is given, any list that is not the whole block | §B(b), §(c) |
| m3 (double rounding; one- vs two-sided) | Table regenerated with every cell rounded once (20/20 at 0.80 = 0.012; ≥18/20 at 0.95 = 0.925, at 0.972 = 0.982). 0.478 is labelled two-sided, and a one-sided 0.549 column is added. The P(30/30) assumption for the fault tours is stated | §(c) |
| m4 (1/265 vs 1/255) | Neither is a typo. 1/265 counts the 10 t0 operations (addendum §4, brief §1.1a); D36's 1/255 leaves them out. 0.899 = (1 - 1/265)^28.3. The D36 figure goes with 27.3 operations per tour, which gives 0.898. The review's 0.895 mixes the two exposures | §(c) |
| m5 ("all 71 local branches") | Reworded: 41 local branches plus the remote-tracking refs (31), and the one remote-only tip | §(c) |
| m6 (calendar omits replays and reviews) | The P-208 (1) replays come first. Review-until-ACCEPTABLE cycles for this revision, B01 v2, the trial list and the M4 regenerated patches are added | §(d) |
| New in revision 2 (not in the review) | v1 leaves 14 of the 55 tests in `tests/test_g4_verdict.py` (G4-frozen) failing, because its scored fixture uses both holds. It also leaves one D-3 test failing (`fault_smoke_d3/test_fault_smoke_d3.py`, which asserts the old parity rule). Neither v1's validation nor the review ran these files. v2 fixes both | §B(b) |
| m7 (G6 v1 withdraws 28151-28199) | One allocation that matches G6 v1 as written: **the whole 28151-28199 block stays G4's.** R3 = 28163-28172. 28173-28199 is an unassigned G4 reserve, and G6 uses none of it. Revision 1's "28187-28199 left for G6" is withdrawn. No G6 file needs to change for consistency. Stale option text on the G6 branch is listed for that lane | §(c) |

Validation of revision 2 (`FACT`, 2026-12-20): B01 v2 applies cleanly to `g4-pr2-rca` `4b0270a` in a throwaway WSL
git clone (deleted afterwards). Over 15 G4 scoring test files, the base gives 1223 passed and 0 failed; v2 gives 1229
passed and 0 failed (§B(b)). Freeze patches 04/05/07/09 apply before and after v2. D56's own tests: 22 passed. No
MuJoCo simulation, replay, compile or rendering ran.

---

**Status: `PROPOSAL`. Nothing here is in force or applied.** PR2 failed 7 of 10 (P-207). P-193 (e) caps pre-freeze
pilots at two rounds, and P-199 (2) says no third round follows automatically. A round 3 exists only if the user
amends those rows. P-208 approved variant **V-B** (c1 holds only, PR2 controller) in principle, pending this
review, the replays and the user's confirmation. It also approved developing option A's fix in parallel, on
development seeds, as a possible later extension to straddle (P-208 (3)). **V-A** (a controller/planner fix, both
holds) is kept below for reference, as the shape a later straddle extension would take. It is not round 3. This
note recommends nothing beyond P-208.

No MuJoCo simulation, replay, compile or rendering was run for this note. `docs/DECISION_LOG.md`, the master
specification, `VALIDATION_PLAN.md`, frozen files and anything under `pilot_r2/` were not edited. The variant-B code
change is a patch file. Revision 2 uses `experiments/D56_g4_round3/patches/B01_c1_only_scoring_v2.patch`; v1 is kept
unchanged for the record. Neither is applied. They were applied only in throwaway copies to run the affected tests
(§B(b)).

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

**How strong the evidence for V-B is (revision 2, review M1).** `FACT` (T10 addendum §3): in PR2, c1 passed 5/5 tours
and 0/141 operations failed; straddle passed 2/5 tours. The hold difference is **not statistically significant**:
Fisher exact one-sided p = 0.083, two-sided 0.167, at tour level. The op-level p = 0.047 ignores that operations are
clustered within tours. The split is post hoc. It is also fully **confounded** with seed parity (P-187 #12 a: even
seeds c1, odd seeds straddle), and through the parity with the plan draw (P-196: draw = seed + 500000). So PR2 cannot
separate a hold effect from a plan effect. `INFERENCE` (c1-data predictive, uniform prior, PR2's c1 data only, §(c)):
P(R3 passes 10 of 10) = 0.33-0.38. P(R3 passes **and** the scored run then passes 30 of 30) = 0.11-0.13. R3 on fresh
seeds is a valid test of "c1 tours pass". It is not a likely pass.

**Variant V-A (fix, then a new pilot, both holds).** Round 3 runs a controller and/or planner change chosen after
the prepared replays (Q1, Q2, Q4, C5, C5b, X4, X6), keeping both holds balanced as registered (P-183 D9). The fix
family is left open here: the candidates are D51's A1 (cage receive), A2 (receiver roll matched from encoders), A3p (D51's A3, renamed here so it is not confused with variant labels)
(planner: orthogonal pad axes), A4 (pre-turn squaring grip) and A5 (planner exclusion of the worst edges). Code:
files under the G4 controller paths (P-199 (2): a controller change would void any earlier pilot of record; PR2
failed anyway), with development runs on development seeds only and a bit-identical regression where the fix is
switched off. The claim, if it passes, is G4 as registered for both holds, with the fix disclosed as designed from
PR2's failures.

**Does c1-only still meet the G4 gate as written?** `INFERENCE`: **yes as written, but only through a post-data
narrowing of the pre-registration.** The gate (`docs/VALIDATION_PLAN.md`, "G4 — Multi-move bimanual autonomy
(Phase 4)") never mentions the receive depth (quoted in §1). P-183 D9 ("both holds, balanced") and D2 ("10 per
hold") were the operational definition of the gate test. Narrowing them after the PR2 data were seen is a material
deviation from the pre-registration, and a limitations list is not enough to disclose it. **`PROPOSAL` (review M2):
every statement of a G4 pass carries the phrase "(c1 one-layer receives only, narrowed after PR2)"**. That covers
the VALIDATION_PLAN sign-off line, the decision-log row that records the pass, README and status files, the scored
report's title and summary, and any paper or slide text. A pass statement without the phrase is wrong and is
corrected. The amendment is recorded as a decision-log row (row draft 3, "Exact text to record").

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
- `INFERENCE`: what c1-only cannot claim is that two-layer receives work. G4's report would state: "G4 passed (c1
  one-layer receives only, narrowed after PR2): pre-registered six-move bimanual tours pass every G4 check with
  one-layer (c1) receiving grips; the receive depth was restricted to c1 after the PR2 pilot was read (post hoc; the
  PR2 hold difference was not significant, Fisher one-sided p = 0.083); two-layer (straddle) receives were tried in
  two pre-freeze pilots (D10, PR2) and are not covered", with D51's evidence (A2 band calibrated on one-layer
  closures, +0.56 mm straddle shift; 3 straddle core-rotation excesses).
- Whether the gate's "Pass" should be read more narrowly than written is the user's reading to record; this note
  proposes no gate amendment for either variant.

---

## Variant V-B: c1 holds only

### B(a) Decision-log amendment text (`PROPOSAL`; to be written as new rows, never by editing old rows)

"P-NEW" is a placeholder for the next row number. Each amended row keeps its text; the new row states the amendment.
The wording to record, in decision-log row form, is in "Exact text to record when the user confirms" at the end; the
items below are the content summary (revision 1 text, with the revision-2 changes marked).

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
   > the claim is "G4 for c1 receives". **(Revision 2, M2:)** every statement of a G4 pass carries "(c1 one-layer
   > receives only, narrowed after PR2)" (VALIDATION_PLAN sign-off line, the decision-log row recording the pass,
   > README/status, the report title and summary).
3. **Seeds (amends P-193 (b), extends P-196).** **(Revision 2: P-208 (2) block; G6 allocation, m7.)**
   > P-NEW-S. PR2's seeds 28151-28162 (run 28151-28160; compiled 28161-28162) and their draws 528151-528162 become
   > development data (as P-193 (b) did for D10). Round 3 uses seeds **28163-28172** (P-208 (2)), inside
   > `seq_tour.SEEDS_OK` (no controller-path change), re-audited before compile (method of `pilot_r2/README.md` "Seed
   > audit"). Plan draw = seed + 500000 (528163-528172). No E_z top-up (P-208 (2) fixes 10 tours; see §(c)).
   > 28173-28199 (draws 528173-528199) stay an unassigned G4 reserve: any use needs its own row; G6 uses none of
   > 28151-28199 (G6 draft v1 §3.4 as written).
4. **Pilot design and pass rule (as P-196 / P-200 for round 2).** **(Revision 2: M3 text.)**
   > P-NEW-P. Round 3 (label R3): 10 tours, seeds 28163-28172, all hold c1; pass rule 10 of 10 (P-208 (2), as
   > P-200 (1)), fixed before compile; run state COMPLETE; kill-and-resume check repeated; D8 PASS required; a carry
   > RCA trigger is a finding, not a failure (as P-200 (1)). Scored `min_free_mem_gb` re-derived by the P-186 (2) rule
   > from max(PR2, R3) peak RSS (the code is the same); selfcheck record = the lowest-seed R3 trial with a ledger line
   > (replaces P-200 (3)'s PR2 key). Zero-diff baseline (P-193 (d)) = the round-3 launch commit.
   > **Forking paths (M3):** "The c1 restriction was selected after inspecting PR2 by hold, turn type, edge and
   > pre-turn offset; the PR2 hold difference was not significant (Fisher one-sided p = 0.083) and is confounded with
   > seed parity and the plan draw. A pre-data preference for C1 existed (P-168 D-2, 2026-12-02: 'test C1 one-layer and
   > C1 straddle in one pilot ..., prefer C1 if margins are similar'), which partly mitigates the post hoc choice. R3
   > tests the hypothesis 'with c1 receives the PR2 controller passes every tour' on fresh seeds; PR2's c1 tours are not
   > pooled with R3 in any figure. The pass rule, seeds, size and the absence of a top-up are fixed before compile. No
   > R3 or scored tour is excluded, re-classified or re-judged by turn type, edge, hold, offset or any other subset
   > after its record exists; any further scope restriction requires a new round, which P-NEW-R forbids."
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
| `E9_scored_g4/criteria.py` `N_CLEAN_PER_HOLD`, aggregate `per_hold` | verdict report | G4 frozen, scoring | **20 c1; `SCORED_HOLDS`; v2: `per_hold` iterates `SCORED_HOLDS` (report only)** |
| tests `test_g4_scored_list.py`, `test_g4_criteria.py` (v2 also `test_g4_verdict.py` fixtures) | as above | G4 frozen, tests | updated |
| new `E9_scored_g4/pilot_r3/make_trials.py` + `tests/test_g4_pilot_r3_trials.py` | round-3 list: hold c1 for every seed; refuses PR2 seeds; **v2: refuses any seed outside 28163-28172** | new | **new** |

**Revision 2 patch (`PROPOSAL`): `experiments/D56_g4_round3/patches/B01_c1_only_scoring_v2.patch`** (v1's 6 files
plus `tests/test_g4_verdict.py` and `fault_smoke_d3/test_fault_smoke_d3.py`, 8 files, LF; v1 kept unchanged). Differences from v1:
- **Found in revision 2 (`FACT`): v1 breaks `tests/test_g4_verdict.py`.** That file is a G4-frozen test (`run.py`
  FROZEN_PATHS l. 126), and neither v1's validation nor the review ran it. Its scored-list fixture uses
  `hold_by_seed_parity {"odd": "c1", "even": "straddle"}` and alternating holds, which v1's R3/R4 rules refuse. With
  v1 applied, **14 of its 55 tests fail** (0 on the base `4b0270a`). v2 makes the scored fixtures c1-only: the rule
  dict `{"odd": "c1", "even": "c1"}`, and hold `c1` for every scored trial. Smoke fixtures keep alternating holds,
  since smoke lists are not checked against the scored rules. The `per_hold` expectation becomes `{"c1": 2}` with
  `unscored_hold_n == 0`. The verdict test that a wrong parity rule is INVALID is unchanged and still passes. Freeze
  patch 02 also edits this file, but at l. 283-354, and v2's hunks are at l. 50, 112 and 176. No overlap, judged by
  hunk position: 02 cannot be applied to this base without 01.
- **Also found (`FACT`):** `experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py` (not frozen, not a
  controller path) asserts that the scored parity rule gives the D-3 seeds `straddle`. Under P-NEW-B it gives `c1`, so
  the assertion fails with v2's rules. By inspection it fails with v1 too: it reads the same constant, which v1
  changes identically. v2 changes the assertion to "the scored rule and D-3 both give c1". This settles the D-3
  README's open question 2 (D-3 did not exercise the straddle fault path): under V-B, D-3's c1 tours run the
  scored fault blocks' hold. The README text is left for the freeze/D-3 lane.
- **m1:** `criteria.py` gains `hold_counts(holds)` (report only): it counts each hold in `SCORED_HOLDS` and then lists
  any other hold value seen, under its own key. The verdict's `clean.per_hold` uses it, and `clean.unscored_hold_n`
  counts clean records whose hold is not a scored hold. A V-B verdict prints `{"c1": 20}` next to
  `registered_per_hold: 20`. It no longer prints `{"c1": 20, "straddle": 0}`. A stray straddle record would show as
  `{"c1": 19, "straddle": 1}`, `unscored_hold_n: 1`. It cannot be dropped silently, and the scored-list rules R3/R4
  refuse such a list before any run. The pass/fail logic is unchanged. `tests/test_g4_verdict.py` (which expects
  `{"c1": 1, "straddle": 1}` on a two-hold fixture) passes unchanged. That is why the helper shows other holds
  instead of dropping them.
- **m2:** `pilot_r3/make_trials.py` adds `R3_SEEDS = 28163-28172` (P-208 (2)). `main()` refuses a seed outside the
  block, after the `SEEDS_OK` and used-seed checks. It also refuses a list that is not the whole block unless
  `--partial` is given (for an uncommitted draft only). 28173-28199 and the G6 numbers are therefore refused.
- Tests: `test_g4_criteria.py` +1 (`hold_counts`), `test_g4_pilot_r3_trials.py` +2 (block guard, whole-block rule),
  `test_g4_verdict.py` fixtures and the D-3 parity assertion as above (no test added or removed there).

Not touched by either version: any controller path, the planner, the compiler, `run.py`, `verdict.py`,
`PREREG_REV3_CANDIDATE.md`. Its §3.2/§3.4/§4 hold text contradicts `scored_list.py` while B01 is applied and the
PREREG is not yet rewritten. That is disclosed here and handled by the M4 ordering rule in §(e).

Validation of v2 (`FACT`, 2026-12-20, a throwaway WSL git clone of `g4-pr2-rca` `4b0270a` in the session scratchpad,
deleted afterwards): `git apply --check` clean. Then, over the same 15 test files on
the base and with v2 applied (all G4 scoring tests: `tests/test_g4_criteria.py`, `_fault_analysis`, `_handoff_pose`,
`_opened_files`, `_plan_provenance`, `_scored_list`, `_selfcheck`, `_verdict`, `tests/test_scored_g4_runner.py`;
D36 `test_report.py`; `fault_smoke_d3/test_fault_smoke_d3.py`; D51 `test_check_predictions*.py`, `test_fill_brief.py`,
`test_run_offline.py`), plus `tests/test_g4_pilot_r3_trials.py` with v2: **base 1223 passed, 5 skipped, 0 failed;
v2 1229 passed, 5 skipped, 0 failed** (+5 pilot_r3 tests, +1 `hold_counts` test). Tests that import MuJoCo
(`test_g4_frames.py`, `test_d28_seq_tour_static.py`) were left out, since B01 touches no file they read for holds.
Against the freeze series (`g4-postpilot-prep`, patches 04, 05, 07 and 09 restricted to `criteria.py` /
`test_g4_criteria.py`, as the review did): **all apply after v2, and v2 applies after all of them**. In the second
order, `test_g4_criteria.py`, `test_g4_verdict.py`, `test_g4_scored_list.py` and `test_g4_pilot_r3_trials.py` give
456 passed, 0 failed. Patch 01 is not checked: it needs the merged base, and it is regenerated anyway (§(e)).
`INFERENCE`: re-check v2 with `tools/apply_freeze_patches.sh --check` on the real merged base. D56's own tests: 22
passed (`test_d56.py`).

Validation of v1 (revision 1 text, `FACT`, 2026-12-20, a partial copy of this worktree on the WSL disk, not a git
worktree): `git apply`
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

**Revision 2:** V-A is not round 3. P-208 (3) develops option A's fix in parallel, on development seeds only, as a
possible later extension to straddle holds. This section is kept unchanged as the shape such an extension would take.
Its rows would need their own round and seed block. They could not use R3's seeds, and P-NEW-R makes R3 the last
pre-freeze round for the c1 claim.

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
- Audit of **28163-28199** and draws **528163-528199** (`FACT`): `git grep` of the main repository's 41 local
  branches, its remote-tracking refs (31) and the one remote-only tip (`.py .json .md .sh .conf .txt .csv`; the
  independent review repeated it with `.yaml .yml .toml` added) for those numbers as whole tokens: no seed use; hits are range text ("28151-28199" guards in
  D45 `inject.py`/DESIGN, D52/D47 exclusion lists), the D49 seed registry (`seed_audit.py`: "28163-28199 approved-unused,
  P-196 fresh range approved for the PR2 pilot only"; "528163-528199 approved-unused") and G3 training CSV numbers
  (times/steps, as in the round-2 audit). File-name search of the main tree, every `Rubiknetic_wt_*` worktree,
  `Rubiknetic_private_handoff` and `/home/fwdev` (depth 4): no file named with 28163-28199 or 528163-528199. D55's
  scaling bench uses 29899 only and forbids 28145-28162.
- **Contention (`FACT`, branch `g6-offline-tools` `fcff316`, read only):** the G6 lane's drafts disagree with each
  other about this block. `PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md` §3.4 (l. 215) lists 28151-28199 as "Withdrawn /
  never used by G6", and puts G6's own block at 52000-52999 (draws 752000-757999). Its first preparation runs are
  (iii) 52000-52099 after G4 sign-off, or else (ii) the spent dev seeds 28100-28150 with new plans. Older G6 text still
  offers (i) "unused dev seeds 28163-28199", with a new approval, as an option: `G6_DECISION_BRIEF_DRAFT.md` §3.2,
  `G6_PREREG_OUTLINE_DRAFT.md` l. 347, `README.md` l. 283 and 399, and the `g6_exec.py` docstring l. 42. The brief's
  own proposal there is (iii), else (ii), not (i). Revision 1's "28187-28199 left for G6" contradicted G6 v1.
- **Proposed allocation (`PROPOSAL`, revision 2, one consistent split; no G6 file edited):**

  | Block | Draws | Owner and use | Basis |
  |---|---|---|---|
  | 28151-28162 | 528151-528162 | G4 development data (PR2 run 28151-28160, compiled 28161-28162) | P-NEW-S (as P-193 (b)) |
  | **28163-28172** | **528163-528172** | **G4 R3, 10 tours, all c1; the only seeds `pilot_r3/make_trials.py` v2 accepts** | P-208 (2); P-NEW-S |
  | 28173-28199 | 528173-528199 | G4 reserve, unassigned. Not for R3: no top-up, since P-208 (2) fixes 10 tours. Not for G6. Any use (for example a later straddle round under P-208 (3)) needs its own row and a re-audit | P-NEW-S |
  | 52000-52999 | 752000-757999 | G6 (its own G-7 decision); unchanged | G6 draft v1 §3.4 |

  This matches G6 v1 as written ("28151-28199 withdrawn / never used by G6"), so G6 v1 needs no change. The stale
  option (i) text listed above should be dropped or marked "not available (G4 R3, P-NEW-S)" by the G6 lane when
  convenient. The `seed_audit.py` registry entries "28163-28199 / 528163-528199 approved-unused ... PR2 only" should be
  split into 28163-28172 "G4 R3" and 28173-28199 "G4 reserve" once P-NEW-S is recorded. Both are G6-lane edits, listed
  here and not made.
- **Top-up (`PROPOSAL`):** none. P-196's E_z top-up existed because the D10 A7d stops were E_z releases. P-208 (2)
  fixes 10 tours on 28163-28172, and P-NEW-P's forking-paths text fixes "no top-up" before compile. The number of E_z
  releases in the 10 R3 plans is reported from plan content before any tour runs (as P-199 (1) did for round 2). It is
  a disclosure, not a trigger. If the user wants a top-up after all, it must be decided before compile, from plan
  content only, on 28173-28174, with a one-line change to `R3_SEEDS` and its test (a B01 v3).
- Re-audit 28163-28172 / 528163-528172 before compile, as P-196. Under V-A (not round 3), holds would follow seed
  parity on its own block.

### Pass probability and evidence (`INFERENCE`; `experiments/D56_g4_round3/pass_probability.py`, tours independent at one per-tour rate p, an `ASSUMPTION`)

Per-tour pass rates p (sources: filled brief §1.1a / §3.0, T10 addendum). **0.478** is the c1 5/5 95 % lower bound,
**two-sided** (0.025^(1/5)); **0.549** is the same bound **one-sided** (0.05^(1/5)), on the same side as the "a pass
shows" column (revision 2, m3). 0.65 is PR2's per-op any-failure rate (4/265) over 28.3 ops. 0.70 is PR2's 7/10. 0.899
counts PR2's tour-ending failures only: 1/265 operations including the 10 t0 operations (T10 addendum §4), over 28.3
ops per tour. D36's and P-207's "1/255" is the same count without the t0 operations; over 27.3 ops per tour it gives
0.898, the same rate. Neither figure is a typo; the review's 0.895 applied 1/255 to 28.3 ops (m4). 0.972 is the
OPTION_DESIGNS S6 normal-tail sketch for c1 core rotation alone (P(10/10) = 0.75). 0.978 is the rate at which 10/10
passes 80 % of the time. The rest are round values. **Which p applies is not known.** For V-B the c1 data are 5/5
tours and 0/141 ops (post hoc; not significant against straddle, Fisher one-sided p = 0.083; confounded with seed
parity and the plan draw).

Revision 2 table (`pass_probability.py` revision 2, `results/pass_probability.json`). Every cell is rounded once from
the exact value, which corrects three revision-1 cells by 0.001 (20/20 at 0.80; ≥18/20 at 0.95 and 0.972). It agrees
with the independent review's recomputed table. P(30/30) gives the 10 fault trials the same per-tour rate as the
clean tours (`ASSUMPTION`).

| Pilot rule | p = 0.478 (2-sided LB) | 0.549 (1-sided LB) | 0.65 | 0.70 | 0.80 | 0.899 | 0.95 | 0.972 | 0.978 | 0.99 | A pass shows p ≥ (one-sided 95 %) | P(scored 30/30) at that bound |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **10 of 10 (P-208)** | 0.001 | 0.002 | 0.013 | 0.028 | 0.107 | 0.345 | 0.599 | 0.753 | 0.801 | 0.904 | 0.741 | 0.000125 |
| 20 of 20 | 0.000 | 0.000 | 0.000 | 0.001 | 0.012 | 0.119 | 0.358 | 0.567 | 0.641 | 0.818 | 0.861 | 0.011 |
| ≥ 19 of 20 | 0.000 | 0.000 | 0.002 | 0.008 | 0.069 | 0.386 | 0.736 | 0.893 | 0.929 | 0.983 | 0.784 | 0.0007 |
| ≥ 18 of 20 | 0.000 | 0.001 | 0.012 | 0.035 | 0.206 | 0.671 | 0.925 | 0.982 | 0.991 | 0.999 | 0.717 | 0.00005 |
| scored run 30 of 30 (for reference) | 0.000 | 0.000 | 0.000 | 0.000 | 0.001 | 0.041 | 0.215 | 0.427 | 0.513 | 0.740 | | |

**c1-data predictive (`INFERENCE`; revision 2, M1).** Only PR2's c1 data are used, with a uniform prior: at tour
level Beta(1, 1) on the per-tour pass rate, updated by 5/5; at op level Beta(1, 1) on the per-op failure rate,
updated by 0/141, with 28.3 ops per tour. The c1 subset was chosen post hoc, so if part of the hold split is chance
these numbers are optimistic. They are not pooled with R3.

| Event | tour level (6 / (6 + m)) | op level (142 / (142 + 28.3 m)) |
|---|---|---|
| R3 passes 10 of 10 | 0.375 | 0.334 |
| 20 of 20 (for reference) | 0.231 | 0.201 |
| R3 passes 10 of 10 **and** the scored run then passes 30 of 30 | 0.130 | 0.111 |
| scored 30 of 30, given R3 passed 10 of 10 | 0.348 | 0.334 |

Reading (`INFERENCE`):
- On the c1 data alone, R3 passes with probability about 1 in 3 (0.33-0.38). R3 and then the scored run both pass
  with probability about 1 in 8 (0.11-0.13). A pass of R3 raises the chance of a scored 30/30 only to about 1 in 3.
  The round-rate columns from 0.95 up describe outcomes the data do not support. They are kept as scenarios.
- At PR2's observed 0.70, every pilot rule above passes with probability ≤ 0.035. A round 3 is worth its machine
  time only if the true per-tour rate is well above PR2's (≥ about 0.95). For V-B that rests on 5 post hoc c1 tours
  whose difference from straddle is not significant (p = 0.083).
- No pilot outcome makes the scored run likely: even 20/20 only shows p ≥ 0.86, where 30/30 has probability 0.011.
  The pilot is a feasibility screen (pilot_r2 README, research brief §E), not a predictor of the scored result.
- 20 tours instead of 10 lower the chance of passing under the all-pass rule (0.60 → 0.36 at p = 0.95); they buy a
  tighter bound (0.86 vs 0.74) at twice the machine time. P-208 chose 10 tours.

### Proposed pass rules (`PROPOSAL`; one to be chosen and fixed before compile)

**Revision 2:** P-208 (2) chose **R-10/10** on 28163-28172 in principle. The alternatives below are kept as revision
1's record. They are not reopened.

- **R-10/10** (as P-200 (1)): 10 tours, every tour passes. Matches the scored run's zero tolerance. A pass shows
  p ≥ 0.74 (one-sided 95 %), which is far below what 30 of 30 needs.
- **R-20/20**: 20 tours, every tour passes; p ≥ 0.86. About twice the machine time; stricter than R-10/10 at every p.
- **R-19/20** or **R-18/20**: 20 tours, at most 1 or 2 failures. Easier to pass, but a pass says less (p ≥ 0.78 /
  0.72) and a pilot that passes with failures predicts a scored run (30 of 30, zero tolerance) that probably fails,
  unless option C (a statistical scored bar) is adopted too. A tolerant pilot rule paired with a zero-tolerance scored
  rule is internally inconsistent; it is listed because it was asked for, not proposed.

---

## (d) Machine time and calendar (`INFERENCE` from the `FACT`s cited; one MuJoCo job at a time)

**Revision 2 (review m6).** P-208 (1) puts the after-pilot replays before the scope is finalised, so for V-B they are
no longer optional. The project's review-until-ACCEPTABLE cycles are now counted as well. The V-B column below
replaces revision 1's "0 h replays (optional)" and "about 3 days". The time to a pilot verdict for V-B, counted from
now, is:

| V-B step (in order) | Time | Basis |
|---|---|---|
| Replays X6, X4, Q4/s28157, C5b (`tools/after_pilot_queue.sh --review-order`), one MuJoCo job at a time, and reading them | about 5 h machine time + 0.5 day analysis | `FACT` OPTION_DESIGNS §1.3 / D51 queue estimates; analysis `ASSUMPTION` |
| Independent review of this revision 2 + B01 v2, then fixes, until ACCEPTABLE | 0.5-1.5 days (1-3 cycles) | `ASSUMPTION` (earlier review-and-revise cycles in this project took hours to a day each) |
| The user's confirmation; the four rows recorded (row drafts 1-4 below) | user time | — |
| B01 v2 committed; R3 compile (10 plans, about 0.7 h) and plan-content checks (E_z count disclosed, D6 counts); trial list built (`--seeds 28163-28172`) and reviewed | 0.5-1 day | `FACT` PR2 compile 12 plans in 2872 s; review `ASSUMPTION` |
| R3 pilot, 10 tours | about 24.5 h (18-35 h) | `FACT` PR2 c1 tours, mean 8834 s |
| **Calendar to an R3 verdict** | **about 4-6 days** after this revision, if every review passes in one or two cycles | `INFERENCE` |
| M4 freeze-patch rework (regenerate 01 and 03, key format in `apply_freeze_patches.sh`, PREREG hold text, hashes) and its review | 1-2 days, **in parallel with the pilot** (needed only at the freeze; the round-3 kit lane) | `ASSUMPTION` |

The table below is the revision-1 comparison of the two variants, kept for V-A (not round 3). Its V-B development
and calendar rows are replaced by the table above.

| Step | V-B | V-A |
|---|---|---|
| Development | 1-2 days (`ASSUMPTION`, OPTION_DESIGNS §2.1: patch done, tests, pre-registration text) + revision 2: M4 rework 1-2 days in parallel | 5-8 working days (`ASSUMPTION`, OPTION_DESIGNS §0), after the replays |
| Replays / option tests before the pilot | about 5 h (required before the scope is final, P-208 (1)) | about 5 h replays + 5-8 h option tests (OPTION_DESIGNS §1.3: 10-13 h in all) |
| Compile | 12 plans 0.8 h, 24 plans about 1.6 h (`FACT`: PR2 compiled 12 plans in 2872 s with 3 workers) | the same, plus a recompile if the planner changes |
| Pilot, 10 tours | about 24.5 h (`FACT`: PR2 c1 tours 6520-12473 s, mean 8834 s = 2.45 h; range for 10 tours 18-35 h) | 24-36 h (PR2 complete tours mean 2.42 h; OPTION_DESIGNS: +5-35 min per tour for the fixes) |
| Pilot, 20 tours | about 49 h (36-69 h) | 50-72 h |
| After a pass: freeze path | 69-89 h + D-3 smoke 5-8 h + D45 stage 0 5.5-14 h (brief §3, P-201 (2)) | same, on the new code |
| Calendar to a pilot verdict | revision 1: about 3 days (10 tours) after the user's rows, without replays and reviews; revision 2: about 4-6 days from this revision (table above) | about 8-12 days (10 tours) or 9-13 days (20); the D10→PR2 cycle took 6 days (`FACT`: P-193 2026-12-12, PR2 launch 2026-12-18) |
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
| Freeze patches 02, 04-09 (P-202 (2), P-204 (2)-(3)) | carry over unchanged in content. B01 touches `scored_list.py` (01 also does, no overlapping hunk) and `criteria.py` (04, 05, 07 and 09 also do). 04/05/07/09 apply before or after B01 v1 (review), and v2 was checked the same way (§B(b)). Re-check the series with B01 v2 on the real merged base | carry over; untouched by a controller fix unless the fix changes criteria; re-run `tools/apply_freeze_patches.sh --check` |
| **Patch 01 (Appendix B) — must be regenerated (revision 2, M4 (b))** | Its PREREG hunk adds item 17, "the straddle fault path, which the scored fault blocks use for one tour each, was not run at the code to be frozen", which is untrue under V-B. Its context also keeps the §3.4 sub-block text "even seed c1, odd seed straddle" (P-187 #12 a). If the PREREG hold text is rewritten **before** 01, 01's hunk (context near PREREG l. 672) fails. If it is rewritten **after** 01, 01 still adds an untrue item 17. So 01 is regenerated with item 17 reworded (all scored fault tours are c1, the hold the D-3 smoke ran). Its SHA-256 is re-recorded in APPLY_ORDER.md and `SERIES_REAL`, and it is independently reviewed before it is applied | same if V-A keeps both holds: 01 unchanged |
| **Patch 03 (E3A) — must be regenerated (M4)** | Writes selfcheck key `PR2/s28151` (`FACT`, APPLY_ORDER.md). With R3 as pilot of record, the key becomes the lowest-seed R3 trial with a ledger line (`R3/s28163` if s28163 has one; P-NEW-P). Regenerate, re-hash, review | same |
| **`tools/apply_freeze_patches.sh` and `tests/test_apply_freeze_patches.py` (M4 (a))** | The script hard-codes the key format `PR2/s<N>` (`g4-postpilot-prep`, l. 77-79, 106), so it refuses an R3 key itself, not only through patch 03. It must accept `R3/s<N>` (tooling, not frozen). **Owned by the round-3 execution kit lane (`g4-round3-kit`); not drafted here** | same |
| **PREREG_REV3_CANDIDATE.md hold text, §3.2 / §3.4 / §4 (M4 (c))** | Contradicts `scored_list.py` from the moment B01 is applied until it is rewritten to "c1 for every trial (P-NEW-B)". **Ordering rule:** rewrite it **after** the freeze series has been applied, in the freeze commit with the other revision-3 fills. Regenerated 01 must therefore not depend on the new hold text. The rewrite is reviewed with the freeze commit. Until then the contradiction is disclosed (this note, the R3 report) | n/a |
| What the regenerated items need before the freeze (M4 summary) | (1) regenerated 01 and 03, with new SHA-256 in APPLY_ORDER.md and `SERIES_REAL`; (2) the key-format change to `apply_freeze_patches.sh` and its tests; (3) `bash tools/apply_freeze_patches.sh --check --selfcheck-key R3/s<N>` clean on the real merged base, with B01 v2 committed first; (4) an independent review of (1)-(3) until ACCEPTABLE; (5) the PREREG hold-text rewrite in the freeze commit. (1)-(4) can run in parallel with the R3 pilot. None of them touches a controller path | (3)-(4) only |
| `tools/post_pr2.sh` flow and APPLY_ORDER ("after the PR2 verdict PASS") | written for a PR2 pass; needs an R3 reading (documentation and launcher change, not frozen code) | same |
| P-206 (part D approved, report-only) | carries over; its conditions were met on D10 records and do not depend on the round | same |
| P-201 (1) 41-entry controller list | unchanged (no controller file changes) | re-derive if the fix adds modules |
| D-3 smoke tours (P-188 D-3 a, P-199 (3)) | after R3; already c1 only | after R3, on the new frozen code |
| D45 stage 0 (P-201 (2)) | after R3; trial list unchanged | after R3, on the new code |
| G6 / G5 merges (P-201 (3)) | wait for the freeze; G6 needs a c1 hold rule (G6 lane §4) | wait for the freeze; no G6 hold change |
| P-203 disclosure | carried into every R3 report, plus "R3 designed after all 10 PR2 records were read" | same |

---

## Exact text to record when the user confirms (`PROPOSAL`, revision 2; draft wording only, not recorded)

These are drafts of new decision-log rows, in the log's row format. Nothing here is recorded, and no existing row is
edited. Each amended row keeps its text, and the new row states the amendment. `P-NEW1`..`P-NEW4` stand for the
next free numbers. ⟦…⟧ marks a value to fill when recording: the date, the user's words, the commit of the
reviewed revision, the replay results, and the hash of B01 v2 as committed. The four rows can be recorded together
once the user confirms. They follow P-208's order: this review, then the replays, then the user's confirmation.
Mapping to the §B(a) summary: P-NEW-R → row drafts 1 and 2; P-NEW-B → row draft 3; P-NEW-S and P-NEW-P → row
draft 4 (P-NEW-P's forking-paths text sits in row draft 3 (d)); §B(a) item 5 → row draft 4 (6).

**Row draft 1 — round cap (amends P-193 (e)).**

> | P-NEW1 | **G4: pre-freeze pilot round cap raised from 2 to 3 (amends P-193 (e); UNSCORED; draft not in force)**
> (user, ⟦date⟧: "⟦words⟧", confirming P-208 (2) after the independent review of the round-3 proposal
> (`experiments/D56_g4_round3/REVIEW_ROUND3_INDEPENDENT.md`, SOUND WITH CHANGES), its revision 2 ⟦commit⟧ and the
> P-208 (1) replays ⟦result reference⟧). P-193 (e) ("a limit on fix-and-re-pilot rounds before the freeze: 2 rounds")
> is amended to **3 rounds**. Round 3 (R3) is the last: if it fails, no fourth round follows, and the next step
> returns to the user as a scope decision. Every pilot, passing or failing, is still reported. PR2 (P-207) and D10
> (P-193 (a)) stay recorded negative results. They are not re-judged, and they are not counted toward R3: selecting
> PR2's five passing c1 tours after the fact would be post hoc. P-193 (e) keeps its text. | **APPROVED (USER DECISION ⟦date⟧)** |

**Row draft 2 — failure path and counting for round 3 (amends P-199 (2)).**

> | P-NEW2 | **G4 round 3: P-199's counting rule, failure path and smoke-tour order applied to R3 (amends P-199 (2);
> UNSCORED; draft not in force)** (user, ⟦date⟧, with P-NEW1). P-199 (2)'s "no third pilot round follows
> automatically" stands as written for round 2: R3 exists because the user approved it (P-208, P-NEW1), not
> automatically. For R3: **(1)** every R3 tour that runs counts for R3's pass/fail and its PILOT values (P-199 (1)
> with "round 2" read as "round 3"); there is no top-up; **(2)** if R3 fails, no fourth round follows, a root-cause
> analysis is done and the next step returns to the user as a scope decision. If R3 passes, only scoring, report and
> documentation changes may follow without a new pilot. Any change under the frozen controller paths (the 41-entry
> list, P-201 (1)) voids R3 as the pilot of record. Patch B01 (scoring and trial-list files only; 0 controller
> paths, D56 `b_paths_check.py`, confirmed by the independent review) does not trigger this clause; **(3)** the D-3
> fault smoke tours (P-188 D-3 a) run after R3, on the code to be frozen, all c1. The R3 design was chosen after all
> 10 PR2 records, the D51 root-cause analysis and the interim view at 6 of 10 (P-203) had been read. Every R3 report
> states this. P-199 keeps its text. | **APPROVED (USER DECISION ⟦date⟧)** |

**Row draft 3 — pre-registration amendment (amends P-183 D9 and D2, P-187 #12 a, P-196 "Holds").**

> | P-NEW3 | **G4 pre-registration amended after PR2: scope narrowed to one-layer (c1) receives (amends P-183 D9 and
> D2, P-187 #12 a, P-196 "Holds"; post hoc, disclosed; UNSCORED; draft not in force)** (user, ⟦date⟧, with P-NEW1).
> **(a) Rule.** Every R3 tour and every scored trial uses hold c1 (B's insertion 14 mm, `handoff.HOLDS["c1"]`).
> P-183 D9 ("both holds, balanced") becomes "c1 only". P-183 D2 becomes 20 clean scored tours, all c1. P-187 #12 a's
> hold-by-parity rule becomes "c1 for every seed". The sub-blocks 33000-33019 / 33500-33509, the fault order TF1..TF5,
> the re-run seeds 33000/33001 and n = 2 per fault (P-187 #11 a) are unchanged, all c1. The controller code and the
> G4 gate text are unchanged. **(b) Scope phrase.** Every statement of a G4 pass carries "(c1 one-layer receives only,
> narrowed after PR2)": the VALIDATION_PLAN sign-off line, the decision-log row that records the pass, README and
> status files, and the scored report's title and summary. Two-layer (straddle) receives are not covered; the D10,
> PR2 and D51 evidence is cited. **(c) Evidence stated with the amendment.** PR2 c1 passed 5/5 tours with 0/141
> operations failing; straddle passed 2/5. The hold difference is not significant (Fisher exact one-sided
> p = 0.083, two-sided 0.167, tour level). The hold is confounded with seed parity and the plan draw.
> `INFERENCE` (uniform prior, c1 data only): P(R3 10/10) ≈ 0.33-0.38; P(R3 10/10 and scored 30/30) ≈ 0.11-0.13.
> **(d) Forking paths.** "The c1 restriction was selected after inspecting PR2 by hold, turn type, edge and pre-turn
> offset; the PR2 hold difference was not significant (Fisher one-sided p = 0.083). A pre-data preference for C1
> existed (P-168 D-2, 2026-12-02: 'prefer C1 if margins are similar'). R3 tests the hypothesis 'with c1 receives the
> PR2 controller passes every tour' on fresh seeds; PR2's c1 tours are not pooled with R3. The pass rule, seeds, size
> and the absence of a top-up are fixed before compile. No R3 or scored tour is excluded, re-classified or re-judged
> by turn type, edge, hold, offset or any other subset after its record exists; any further scope restriction
> requires a new round, which P-NEW1 forbids." **(e) Text.** `PREREG_REV3_CANDIDATE.md` §3.2/§3.4/§4 hold text is
> rewritten to this rule in the freeze commit, after the freeze patch series (ordering rule). Freeze patch 01 is
> regenerated so that its item 17 no longer says the straddle fault path went untested. P-183, P-187 and P-196 keep
> their text. | **APPROVED (USER DECISION ⟦date⟧)** |

**Row draft 4 — R3 design fixed before compile (seeds, pass rule, B01 v2, trial list; amends P-193 (b) for PR2's
seeds, replaces P-200 (3)'s key).**

> | P-NEW4 | **G4 round 3 (R3) design fixed before compile (UNSCORED; draft not in force)** (user, ⟦date⟧, with
> P-NEW1). **(1) Seeds.** R3 = 28163-28172, draws 528163-528172 (P-208 (2)), re-audited before compile by the
> `pilot_r2/README.md` method. PR2's 28151-28162 / 528151-528162 become development data (as P-193 (b)).
> 28173-28199 / 528173-528199 are an unassigned G4 reserve, and any use needs its own row. G6 uses none of
> 28151-28199 (G6 draft v1 §3.4; G6's block is its own G-7 decision). **(2) Pilot.** 10 tours, all c1. Pass rule:
> 10 of 10 (as P-200 (1)). Run state COMPLETE, kill-and-resume check, D8 PASS; a carry RCA trigger is a finding, not
> a failure. No E_z top-up; the E_z release count of the 10 plans is reported from plan content before any tour runs.
> **(3) Code.** `experiments/D56_g4_round3/patches/B01_c1_only_scoring_v2.patch` (SHA-256 ⟦hash as committed; the revision-2 file is `db30462e8e79514841e719493b0db8f6246d9c73ccc273cac189a27fd1ec241a`⟧) is committed before
> compile: `scored_list.py` and `criteria.py` c1-only (the `per_hold` report over `SCORED_HOLDS`, other holds shown),
> and `pilot_r3/make_trials.py`, which accepts only 28163-28172 and the whole block. 0 controller paths. **(4) Trial
> list.** `experiments/E9_scored_g4/pilot_r3/trials.json` from `--seeds 28163-28172`, reviewed before launch. **(5)
> Records and thresholds.** Scored `min_free_mem_gb` re-derived by P-186 (2) from max(PR2, R3) peak RSS. Selfcheck
> record = the lowest-seed R3 trial with a ledger line (replaces P-200 (3)'s PR2 key). Zero-diff baseline
> (P-193 (d)) = the R3 launch commit. **(6) Freeze path.** Patches 01 and 03 regenerated, `apply_freeze_patches.sh`
> accepts the R3 key, hashes re-recorded and independently reviewed before the freeze (review M4). If R3 passes,
> the P-201 (3) order applies with "PR2" read as "R3". **(7) Exposure note.** P-207's "tour-ending failures 1/255
> operations" is D36's count without the 10 t0 operations; with them it is 1/265 (T10 addendum §4). Both figures
> stand, and R3 reports name the exposure they use. | **APPROVED (USER DECISION ⟦date⟧)** |

---

## What this note does not do

It recommends nothing beyond P-208. It does not start a compile, a pilot or a replay. It does not edit the decision
log, the gate, any frozen file or any G6 file. Combining variants (for example V-A + V-B, or V-B + option C) is
possible; the amendments above would then be combined.
