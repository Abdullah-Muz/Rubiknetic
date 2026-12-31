# Independent review: G4 round-3 proposal (V-B) and D56 (2026-12-20)

Reviewed: `docs/G4_ROUND3_PROPOSAL_DRAFT.md` and `experiments/D56_g4_round3/` at `g4-pr2-rca` `8838b3e`.
The reviewer is an AI assistant working alone, and did not write the proposal or the patch. No MuJoCo simulation,
compile or rendering was run. The proposal, the patch, the decision log, the frozen files and `pilot_r2/` were not
edited. The checks ran in a throwaway clone in the session scratchpad, which was deleted afterwards. Line numbers
refer to `8838b3e` unless a branch is named.

**Verdict: SOUND WITH CHANGES.** The mechanical claims hold. B01 touches no controller path, and P-199 (2)'s voiding
clause does not apply. The seed audit holds up. The arithmetic is right apart from rounding. Machine time matches
the PR2 records. Four presentation and process gaps (M1-M4) should be fixed before the user is asked to choose. No
serious finding.

## What was checked and holds

- **B01 and FROZEN_PATHS / controller paths.** B01 changes `criteria.py`, `scored_list.py`, `tests/test_g4_criteria.py`
  and `tests/test_g4_scored_list.py`, and all four are in `run.py` FROZEN_PATHS (`run.py:123`, `:146`, `:149-150`). It
  also adds two new files. None of the six is a controller path: neither `tools/post_pilot_check.py` CONTROLLER_PATHS
  nor the 41-entry list on `g4-launcher-fix` (`tools/post_pilot_check.py:49`) names a scoring file. P-199 (2) voids
  the pilot of record only for "any change under the frozen controller paths". P-187 N-R3-6 a explicitly allows
  "runner, criteria and verdict code may change", and P-201 (1) chose option B (controller paths only) so that scoring
  fixes would not refuse. So changing these frozen-but-not-yet-frozen scoring files voids nothing. They must simply
  be committed before any run that checks the porcelain (`run.py:13`).
- **Does the controller branch on hold?** Yes, but only through B's insertion depth: `seq_tour.py:287`
  (`TR.configure({"insertion_u": HO.HOLDS[hold]})`), `:883` (B's target), and `handoff.py:280`. The fault paths
  (`:882`, `:936`) use the c1 depth whatever the hold. V-B runs a code path that already ran in PR2 (5 c1 tours) and in
  D10, with no code change. The claim "no controller behaviour change" is correct in that sense.
- **Patch validity.** `git apply --check` is clean on `8838b3e`. After applying it, `tests/test_g4_scored_list.py`,
  `tests/test_g4_pilot_r3_trials.py` and `experiments/D56_g4_round3/test_d56.py` give 47 passed and 0 skipped (the
  pilot_r3 fixture test ran, because the PR2 plans are present).
- **Freeze patches.** Patches 04, 05, 07 and 09 (restricted to `criteria.py` / `test_g4_criteria.py`) apply in order
  both without B01 and with B01 applied first. B01 also applies after 04-09. Patch 01's `scored_list.py` and PREREG
  hunks do not apply to this base with or without B01, as §B(b) says. The content problems are in M4.
- **Seed audit (28163-28199, 528163-528199).** I re-ran `git grep -w` over all 41 local branches and the one
  remote-only tip (`.py .json .md .sh .conf .txt .csv .yaml .yml .toml`). After dropping decimal matches (`0.528191`),
  every hit is range text: guards such as "28151-28199" or SEEDS_OK, the D49 registry, docs, or G3 CSV times and steps.
  No hit is a seed use. File-name search found nothing in `C:\dev` (depth 12) or in `/home/fwdev` (unlimited depth,
  venv and cache pruned). Git-ignored files in the main tree hit only CAD binaries. The audit is credible.
- **Machine time.** The PR2 c1 tours' `wall_s` values (D36 `pr2_pilot_final.json`) are 6572, 10547, 6520, 12473 and
  8059 s, mean 8834 s. The 18-35 h range for 10 tours and the 12-plan compile figure follow from these.

## Medium findings

**M1. The V-B evidence base is weaker than §0 and §(c) imply, and the table has no column anchored on the c1 data.**
Evidence: proposal l. 32-34 and l. 246-247 say "post hoc, interval 0.48-1" but never say that the hold split is not
significant. The T10 addendum §3 does say so: Fisher one-sided p = 0.083 and two-sided 0.167 at tour level; the
op-level p = 0.047 ignores clustering. The hold is also fully confounded with seed parity, and through the parity with
the plan draw (P-196). c1 margins are thin: the largest c1 rotation is 1.563° in PR2 (78 %), and D10 c1 reached
1.82° (91 %). Under a uniform prior on the 5/5 c1 tours, the predictive P(R3 10/10) is 6/16 = 0.375. Using the
op-level data (0/141 ops failed, Beta(1,142), 28.3 ops per tour) it is 0.334. The probability of R3 10/10 **and** a
scored 30/30 is 6/46 = 0.13 (tour level) or 0.11 (op level). None of these appears in the proposal. The table's
round columns (0.95-0.99) suggest outcomes that the data do not support.
Fix:
- In §0 V-B and in the "Reading" bullets, state the non-significance (p = 0.083) and the parity/plan confound.
- Add a "c1-data predictive" row or column with the values above, labelled `INFERENCE` and noting the prior.

**M2. "Meets the gate as written" is technically true, but it has to travel with the claim, not sit in a limitations
list.** Evidence: proposal l. 45-48 ("yes, as written ... disclosed as a limitation") and P-NEW-B l. 103-105. The G4
text (`VALIDATION_PLAN.md:74-82`) and the master spec never name a receive depth, so the reading is honest as far as
it goes. However, P-183 D9 / D2 were the operational definition of the gate test, and narrowing them after the data
were seen is a material deviation from the pre-registration. Fix: P-NEW-B should require that every statement of a
G4 pass carries "(c1 one-layer receives only; scope narrowed after the PR2 result)". That covers the VALIDATION_PLAN
sign-off line, the decision-log row, README/status and the report title. "Documented limitation" alone is not
enough. Also change §0's headline to "yes as written, but only through a post-data narrowing of the
pre-registration".

**M3. The garden-of-forking-paths risk is disclosed but not controlled.** Evidence: P-NEW-R (l. 95-97) records only
that the design was chosen after the PR2 records were read. The hold was one of several post hoc splits examined
(turn type, +x edge, pre-turn offset, E_z; addendum §2.2-§3), and the one that separated cleanly was chosen. R3's fresh
seeds make R3 a valid test of "c1 tours pass". The risk is further narrowing when R3 or the scored run is read.
Suggested pre-registration text for P-NEW-B/P:
> "The c1 restriction was selected after inspecting PR2 by hold, turn type, edge and offset; the PR2 hold difference
> was not significant (Fisher one-sided p = 0.083). R3 tests the hypothesis 'with c1 receives the PR2 controller
> passes every tour' on fresh seeds; PR2's c1 tours are not pooled with R3. The pass rule, seeds, size and top-up are
> fixed before compile. No R3 or scored tour is excluded, re-classified, or re-judged by turn type, edge, hold or any
> other subset after its record exists; any further scope restriction requires a new round, which P-NEW-R forbids."
Also cite P-168 D-2 ("test C1 one-layer and C1 straddle ... prefer C1 if margins are similar", 2026-12-02). That is a
**pre-data** preference for c1 and partly mitigates the post hoc choice. The proposal omits it.

**M4. "Freeze patches carry over" understates the rework that V-B causes.** Evidence:
- (a) `tools/apply_freeze_patches.sh` on `g4-postpilot-prep` hard-codes the key format `PR2/s<N>` (l. 77-79, 106). An
  R3 selfcheck key is refused by the script itself, not only by patch 03, so the script and its
  `test_apply_freeze_patches.py` must change.
- (b) Patch 01 adds PREREG text that contradicts V-B: item 17, which says the straddle fault path was not
  smoke-tested, and the §3.4 sub-blocks "even seed c1, odd seed straddle" that remain as context. If the PREREG hold
  text is rewritten before 01, 01's hunk (l. 672 context) fails. If it is rewritten after 01, 01 still adds an untrue
  item 17. Either way 01 must be regenerated, its SHA-256 re-recorded in APPLY_ORDER / SERIES_REAL, and re-reviewed.
  Proposal l. 302 says only "carry over ... re-check".
- (c) B01 leaves the frozen PREREG §3.2/§3.4/§4 hold text contradicting `scored_list.py` until the freeze (l. 144-145).
Fix: in table (e), list (a)-(c) as required V-B work, with the ordering rule: rewrite the PREREG hold text **after**
the series, or regenerate 01. Add it to the V-B development estimate.

## Minor findings

- **m1.** `criteria.py`'s `SCORED_HOLDS` (B01) is never used. The report's `per_hold` still iterates `HOLDS`
  (`criteria.py:1926-1927`), so a V-B verdict prints `{"c1": 20, "straddle": 0}` next to `registered_per_hold: 20`.
  The proposal l. 138 claims that "aggregate `per_hold`" is changed. Fix: iterate `SCORED_HOLDS` there (report-only),
  or correct l. 138.
- **m2.** `pilot_r3/make_trials.py` accepts any seed in SEEDS_OK outside USED_SEEDS, including 28187-28199, which the
  proposal leaves for G6. Fix: refuse seeds outside the approved R3 block (28163-28186).
- **m3.** Probability table: three cells are double-rounded (4 dp, then 3 dp). 20/20 at p = 0.80 is 0.01153 (should
  be 0.012, not 0.011), ≥18/20 at 0.95 is 0.92452 (0.925, not 0.924), and at 0.972 it is 0.98248 (0.982, not 0.983).
  The p = 0.478 column is a **two-sided** lower bound, while the "a pass shows" column is one-sided (a one-sided 5/5
  bound is 0.549). Label it. P(30/30) applies the clean-tour p to the 10 fault tours too; state this as an assumption.
- **m4.** The 0.899 rate uses 1/265 tour-ending ops (addendum §4). P-207's row says "1/255", which gives 0.895. One of
  the two is a typo (265 = 141 + 124); cite the source used.
- **m5.** "All 71 local branches" (l. 226): the main repository has 41 local branches and 31 remote-tracking refs.
  Reword this.
- **m6.** V-B's "0 h replays (optional)" and "about 3 days" (l. 283, 288) leave out two things. P-207 already puts the
  replays before the scope decision, and the project's review-until-ACCEPTABLE cycles for the new rows, the B01
  commit and the R3 trial list are not counted. Add both, or state that they are excluded.
- **m7.** G6 draft v1 lists 28151-28199 as "withdrawn / never used by G6" (`g6-offline-tools`,
  `PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md:215`). "28187-28199 left for G6" needs that draft aligned.

## Recomputed probability table (independent code, exact binomial; CP bounds cross-checked with scipy)

| Rule | 0.478 | 0.65 | 0.70 | 0.80 | 0.899 | 0.95 | 0.972 | 0.978 | 0.99 | 1-sided 95 % LB | P(30/30) at LB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10/10 | 0.001 | 0.013 | 0.028 | 0.107 | 0.345 | 0.599 | 0.753 | 0.801 | 0.904 | 0.7411 | 0.00012 |
| 20/20 | 0.000 | 0.000 | 0.001 | **0.012** | 0.119 | 0.358 | 0.567 | 0.641 | 0.818 | 0.8609 | 0.0112 |
| ≥19/20 | 0.000 | 0.002 | 0.008 | 0.069 | 0.386 | 0.736 | 0.893 | 0.929 | 0.983 | 0.7839 | 0.00067 |
| ≥18/20 | 0.000 | 0.012 | 0.035 | 0.206 | 0.671 | **0.925** | **0.982** | 0.991 | 0.999 | 0.7174 | 0.00005 |
| 30/30 | 0.000 | 0.000 | 0.000 | 0.001 | 0.041 | 0.215 | 0.427 | 0.513 | 0.740 | | |

Bold cells differ from the proposal only by rounding. The source rates check out: 0.025^(1/5) = 0.478,
(1 - 4/265)^28.3 = 0.650, 0.75^0.1 = 0.972, 0.8^0.1 = 0.978. c1-anchored predictive (M1): P(10/10) = 0.33-0.38,
P(20/20) = 0.20-0.23, P(R3 10/10 and scored 30/30) = 0.11-0.13.
