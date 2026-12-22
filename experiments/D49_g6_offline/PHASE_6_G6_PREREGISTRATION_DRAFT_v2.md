# Phase 6 (G6) Pre-registration DRAFT v2: integrated full-cube solves (recoloured start), c1 receives

**Status: DRAFT v2 — NOT IN FORCE. UNSCORED. Requires G4 sign-off and user decisions.** G4 sign-off now means: round 3
(PR3, c1 receives only) passes and the G4 freeze follows (P-209..P-212). Nothing here is registered, approved, frozen
or validated: no seed block, scramble distribution, threshold, cap, sample size or tool hash is in force. Written
2026-12-22 (twenty-first D49 session) on branch `g6-offline-tools`, worktree `C:\dev\Rubiknetic_wt_g6_offline_tools`,
from `PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md` ("v1", 2026-12-19, kept unchanged and hash-frozen by
`test_d49_prereg_draft.py`). It supersedes v1 as the working draft; v0 also stays unchanged. Sources: v1 and its
sources; `G6_DECISION_BRIEF_DRAFT.md` ("the brief", decisions **G-1..G-33**, the single decision list);
`G6_OPEN_DECISIONS.md` (the register, revised with this draft); `RELIABILITY_UPDATE_PR2_FINAL.md`;
`C1_ONLY_PLANNING_STUDY.md`; `OPTION_B_PATCHES/README.md`; the D49 `README.md`; D48
`experiments/D48_g6_groundwork/G6_GROUNDWORK_2026-12-18.md` ("D48"); the G4 decisions P-207..P-213 on `main` (read
only). **Revision v2.1 (2026-12-22, twenty-second session):** the "answerable now" decisions are applied as
recommended in `G6_RECOMMENDATIONS_2026-12-22.md` (standing approval P-214; change log v2 → v2.1, §9.3); still
not in force.

- **Citation rule.** Every number is cited as `file:line` or is a placeholder. D49 code and README lines refer to the
  branch commit that adds this file (`test_d49_prereg_draft.py` checks the code anchors of §13 still hold; the
  citation checker covers this file too); text carried from v0 unchanged cites v0's line (`v0:NN`), which stays valid
  because v0 is frozen as a file; v1 is frozen the same way. Frozen G4 files are cited as in v0 (`main` `da155ab`)
  unless stated. Decision rows on `main` are cited by id (P-NNN), not by line.
- **Placeholders.** ⟦G-n: proposal⟧ = an open decision of the brief (G-n), with the recommended option in the
  bracket; ⟦G-n DECIDED (P-202): …⟧ = decided by the user on 2026-12-19 (P-202, `main` commit 085334c) for this draft,
  still not in force until the freeze; ⟦FREEZE: …⟧ = filled only at the freeze commit. v0's PH-n placeholders are
  replaced (map in §9.2). **Revision v2.1:** ⟦G-n v2.1: …⟧ = recommended on 2026-12-22 in
  `G6_RECOMMENDATIONS_2026-12-22.md` and approved under the user's standing approval (P-214) unless the user objects;
  the decision-log row is **P-215** on `main` (adopted 2026-12-22, recorded by the coordinator); still not in force
  until the freeze. A placeholder without "v2.1" or "DECIDED" is still open (it waits on PR3, the G4 freeze, S3 or block P).
- **Labels:** `FACT` (committed record, code, test result or approved decision; source given), `INFERENCE`,
  `ASSUMPTION`, `PROPOSAL`, `DEV` (unscored offline measurement, never a validated result).
- Gate table (`FACT`, `docs/DECISION_LOG.md:290-292` on this branch; on `main` the G4 rows P-207..P-212): G4
  AUTHORISED for design and unscored pilots, not signed off; PR2 FAILED 7/10 (P-207); round 3 (PR3) approved as the
  last pre-freeze round, c1 receives only (P-209..P-212), and was being prepared when this text was written (no PR3
  result exists or is used); G5 NOT STARTED; G6 NOT STARTED. PR2 numbers come from the committed
  `RELIABILITY_UPDATE_PR2_FINAL.md` and its result JSON only; no `pilot_r2/` or `pilot_r3/` file was read for this
  text. No MuJoCo simulation, compile or rendering was run for this text.

## Change log v2 → v2.1

Revision v2.1 (twenty-second session, 2026-12-22, same file; v0 and v1 stay hash-frozen): the recommendations of
`G6_RECOMMENDATIONS_2026-12-22.md` for every "answerable now" item of `G6_OPEN_DECISIONS.md` §1 are applied, under
the standing approval P-214 (`FACT`, DECISION_LOG on `main`: a stated recommendation counts as approved unless the
user objects; the coordinator records each row). Still DRAFT, NOT IN FORCE; G6 NOT STARTED; no PR3 result is used.
The "waiting on PR3" items (register §2: U-5, G-9, G-33, the memory gate, the block cap, W-1..W-3, the S1 approval
row) are unchanged. The effective values are listed in §9.3.

| # | Change | Where | Item |
|---|---|---|---|
| V2.1-1 | Placeholders of the answered items relabelled ⟦G-n v2.1: …⟧ with the recommended option unchanged in substance; U-2 (hold c1) and U-4 (G6 claim form, still outside `REPORT_WORDING` until PR3 passes) marked recommended | all, §3.2, §3.5, §9 | G-1, G-4, G-6, G-8, G-14..G-19, G-22, G-23, G-25, G-27, U-2, U-4 |
| V2.1-2 | **Quotation rule** for reliability figures: the exact one-sided 95 % bound first, then the Bayesian ranges under both priors; never a single c1 success figure | §6.4 | U-3 |
| V2.1-3 | S1 pilot fixed: L_s = 10, N = 3, no extension; new "do not continue" line: observed per-op failure rate above 4.53 % (3 × 4/265), fixed whatever PR3 shows | §3.1 | S1-1, S1-2, S1-3 |
| V2.1-4 | G6 item 4 ("nontrivial scramble") is claimed from stage R only; stage S stays a stepping stone | §1.2, §3.1 | G-2 |
| V2.1-5 | Solution choice a for every run under this draft; b only through a later revision before the freeze | §3.3 | G-3 |
| V2.1-6 | First G6-runner runs on 52000-52099 via `runner_seeds` after sign-off; S2 partial solve on the `seq_tour.py` command line with one spent dev seed from 28100-28150 (recorded re-use), before S1 Part 2 | §3.4, §4 | G-7, G-13 |
| V2.1-7 | c = 1 for every run; no C13 probe (scored mode already requires one worker); per-solve wall cap flag-only for S2, S3 and block P; S1 / S2-S3 caps and runner self-stop | §6.3 | G-10, G-11, G-32 |
| V2.1-8 | R10: fixed rule and k = 1 per stage; no-record case (iv) b, the next trial in the stage's ranking (code pending, reviewed before the freeze; until then RERUN_REQUIRED) | §5.4, §7.6 | G-24 (i), (ii), (iv) |
| V2.1-9 | Arrays: every array kept; off-machine copy before any verdict is reported; locations named by the user in the first block's run-approval row | §7.8 | G-18 |
| V2.1-10 | Confirmations without a text change: G-5 a (N still from the cap), G-12 a, G-20 a, G-21 (not in G6 v1), PF-1 / PF-2 (G-29 kept) | §9.3 | G-5, G-12, G-20, G-21, PF-1, PF-2 |
| V2.1-11 | The recommendations are adopted as decision-log row **P-215** (`main`, 2026-12-22): §9.3 cites it instead of "pending"; G-24 (iv) b code built 2026-12-22 as `g6_rerun.select_for_rerun` (rule `"next_in_stage_ranking"`, tested on synthetic folders and the FAKE executor); active once reviewed before the freeze; until then the code default stays RERUN_REQUIRED; D53 patch 0004 applied (52000-52099 and its draw images registered, status reserved, citing P-215) | header, §5.4, §7.6, §9, §9.3 | G-7, G-24 (iv) |
| V2.1-12 | G-24 (iv) b as built, after the independent review `REVIEW_G24_IVB.md` (findings F1-F4 fixed): substitute = next trial in the stage's ranking that has an original record; a stage with too few records keeps rule a there (stated, run non-final for R10); ledger-checked presence; durable stop of the original; R10 attempts counted per original run; selection and rule recorded at declaration; b refused unless both G-27 rules count as failure. The rule stays off (`NO_RECORD_RERUN_RULE = "rerun_required"`) until a second independent review | §7.6 | G-24 (iv) |
| V2.1-13 | Second independent review `REVIEW2_G24_IVB.md` (APPROVE WITH CHANGES), answered in `RESPONSE_REVIEW2_G24_IVB.md`: C1 every G6 run logs its records in the attempt registry (`run_record` lines), checked by the verdict, a resume and rule b's selection; C2 one attempt registry per combined verdict (a second one: INVALID); C3 a stated stop written only after every check, just before the declaration, and `g6_rerun stop`; R2-6 a resume checks the registry chain and heads; R2-9 under b an R10 folder must carry `r10_of` / `r10_selection`; the registry-rewrite limit stated with an external anchor proposed (not built). The rule stays off until a decision-log row switches it on | §7.6, §12 | G-24 (iv) |

## Change log v1 → v2

v1's own change logs (v0 → v1, the independent review, P-202, P-204 (4); `v1:26-77`) follow this table unchanged, for
reference; every decided item they record is carried into the sections below unchanged. Changes in v2 (twenty-first
session, 2026-12-22; `FACT` = DECISION_LOG on `main`, read only):

| # | Change | Where | Source |
|---|---|---|---|
| V2-1 | **Hold rule:** one declared hold, c1 (B's 14 mm receive depth), for every solve; seed parity withdrawn. Code: `DECLARED_HOLD = "c1"` in `g6_runner.py` and `g6_integrity.py` (option-B patches 0001, 0002, 0003, 0005 applied on this branch; 0004, which edited v1, is superseded by this section) | §3.2, §5.4 | P-211 (a): every PR3 tour and every scored G4 trial uses c1 |
| V2-2 | **Executor scope:** the system under test is the G4 controller as frozen after a PR3 pass, i.e. signed off for c1 one-layer receives only; if PR3 fails, no G6 solve runs under this draft (the scope returns to the user) | §0, §1, §2, §10 | P-210 (2), P-211 (b) |
| V2-3 | **Claim wording:** every G6 claim carries the G4 scope phrase "(c1 one-layer receives only, narrowed after PR2)" beside the mandatory recolouring wording; proposed sentence in §3.5; not yet in `REPORT_WORDING` (deferred to after PR3, §10 item 9) | §3.5, §12 | P-211 (b) (`PROPOSAL` for the G6 form) |
| V2-4 | **Reliability basis:** projections recomputed from PR2's c1 operations only (0/141), with frequentist ends and Bayesian predictive ranges under two priors, now and after a PR3 pass (`reliability_c1.py`, `results/reliability_c1_2026-12-22.json`); the all-hold PR2 rate 1.51 % is history, not the basis | §0, §6.4 | P-211 (c), (d); `RELIABILITY_UPDATE_PR2_FINAL.md` §2.3 |
| V2-5 | **Scramble-length plan:** stage S at L_s = 10 kept as the proposal (G-2 c), S1 pilot length and size restated against the c1 ranges | §3.1, §6.4 | `S1_PILOT_PLAN.md` §7 |
| V2-6 | **Seeds:** PR3 uses 28163-28172, PR2's 28151-28162 development, 28173-28199 a G4 reserve; G6 uses none of 28151-28199 | §3.4 | P-212 (1) |
| V2-7 | Limitations: two-layer (straddle) receives are not exercised and not covered; the c1 restriction is post hoc | §11, §12 | P-211 (b), (d) |

## Change log v0 → v1 (as in v1)

| # | Change | Where | Source (`FACT` unless labelled) |
|---|---|---|---|
| 1 | Every decision is a G-id placeholder ⟦G-n⟧; PH-1..PH-26 mapped once (§9.2); review-added G-25..G-28 now have placeholders (v0 had none, v0:431) | all, §9.2 | brief §6 id map |
| 2 | **Run integrity:** the run-level INVALID that v0 promised (v0:297-304) is now computed: `g6_integrity.integrity` (`g6_integrity.py:677`), run twice by `check_reproduced` (`:867`) → RERUN_REQUIRED on disagreement; G4 `integrity.py` reused read-only (review R1, R8) | §5.4, §7.4 | README §19.1 (line 622) |
| 3 | **Denominator:** BEGUN.txt per attempt; a begun trial without a record is a failed solve in N (`NO_RECORD_RULE`, `g6_verdict.py:393`); never-started trials count once the run has ended (`NEVER_STARTED_AT_END_RULE`, `:395`); `aggregate` is INVALID unless the trial lists cover the registered list exactly once (C-1, `g6_verdict.py:431-451`) | §5.4, §6.2 | review R2; README §19.2 (line 651), §20.1 |
| 4 | **Record binding:** each record's runner metadata, tour seed / hold / fault / ops / plan path and `g6` block bound to its manifest trial (`binding_problems`, `g6_integrity.py:574`), including every registered scramble field (RS-1, `:589-592`) | §7.1 | review R3; README §19.3 (line 661), §20.1 |
| 5 | **Skipped draws:** the r + 1 rule checked against hashed evidence (`g6_draws.skipped_draw_problems`, `g6_draws.py:149`); reasons `g6_draws.py:44`; `MAX_R = 5` (`:47`), `SKIP_STOP_FRACTION = 0.05` (`:48`); runner refuses, verdict invalidates | §3.3 | review R4; README §19.4 (line 669) |
| 6 | **Independent re-scorer:** `g6_rescore.py` (stdlib + numpy only) + `g6_combined.py`; any disagreement → RERUN_REQUIRED. v0's proposal "not required" (v0:456) becomes ⟦G-22: b, the combined verdict⟧ | §7.5 | README §20.1 (line 729) |
| 7 | **G6 failure reasons:** rule table M0-M8 (`g6_reasons.py:34-67`), G4 table as secondary; D10 replay derived = expectations committed first (`4cb22ed`) | §5.3 | README §20.2 (line 770) |
| 8 | **Reproducibility re-run (R10):** `g6_rerun.py` built; §7.6 rewritten (fixed outcome-blind subset, record fields and arrays bitwise, no tolerance). Severity changed from v0's "INVALID" (v0:387) to the code default RERUN_REQUIRED, with the G4 precedent INVALID as option (⟦G-24 (iii)⟧) | §7.6 | README §21.1 (line 826) |
| 9 | **Seed block** 52000-52999 (draws 752000-757999) stated as the only candidate; 34000-34999 withdrawn (SEED-1) | §3.4 | README §19.6 (line 689); brief §3.1 |
| 10 | Medium fixes now stated as behaviour: `PATHS_DISAGREE` one behaviour (R5), PASS needs `COLOUR_SOLVED` (R6), hold = seed parity (R7), every verdict run kept (R9), `S1_PASS_RULE = "all"` (R15), solver time-out while re-deriving the scramble fails the solve (R28) | §3.5, §5, §7.4, §10 | README:682-687; review §4 |
| 11 | Draft-time SHA-256 values removed (they were stale at `34f12a9`, v0:118); §2.1 lists the pinned files of `g6_integrity.CODE_FILES` (18 then; 19 since IR-11 added `record_order.py`; 21 since D53 patch 0002) (`g6_integrity.py:104-108`) and the 3 not yet pinned; values ⟦FREEZE⟧ | §2.1 | — |
| 12 | The synthetic D10 dry verdict added as plumbing evidence (not a G6 result) | §1.2 | README §20.3 (line 804) |

**Revisions after the independent review (tenth session, 2026-12-19; `REVIEW_DRAFT_v1_INDEPENDENT.md`, status per
finding in its §5).** Still DRAFT v1, not in force.

| # | Change | Where | Finding |
|---|---|---|---|
| R-1 | G6 gate text vs this design: ⟦G-31⟧ added; H4 reworded ("three code paths over one oracle reading"); §1.2 row "pass-line interpretation" | §1.1, §1.2, §12 | IR-1 |
| R-2 | Registered list pinned by SHA-256 and a run-attempt registry; a repeat attempt over one list is INVALID, every attempt reported (⟦G-30⟧, mirrors G4 P-188 D-6 a) | §5.4, §7.1 | IR-2 |
| R-3 | k/N, intervals and per-op rates per stage in both scorers, never pooled | §5.4, §6.1 | IR-3 |
| R-4 | Slip scenario stated in every verdict (`state_discontinuities`); ⟦G-28⟧ / ⟦G-26⟧ options with consequences in brief §7.1; code default unchanged | §3.5, §5.4 | IR-4 |
| R-5 | Futility rule for stage R as ⟦G-29⟧ | §4 | IR-5 |
| R-6 | No solver at verdict time (replaces change 10's R28 rule) | §5.1 | IR-6 |
| R-7 | Re-scorer described as code-independent, not author-independent; uncovered families in every combined verdict | §7.5, §12 | IR-7 |
| R-8 | No rate while INCOMPLETE; R10 no-record cases RERUN_REQUIRED, never INVALID (⟦G-24 (iv)⟧); H3 for aborted records with tour data; R10 compares key order; H1 attempts reported | §5.4, §7.6 | IR-8, IR-10, IR-11 (part), IR-12, IR-13 |
| R-9 | S1 after P-201's queue; S1 plans feasibility-only | §3.4 | IR-9 |
| R-10 | Record format: the runner writes `g6.execution_order` (lists of the `phases`, `phase_end_core_pose`, `turn_logs`, `handoff_logs` keys in execution order; record block `d49-g6-record-block-v2`); every reader (both scorers, R10) orders by it, never by JSON key order; a record without it (old format) or with lists that are not exactly the keys fails the solve (`[5.1 record-format]`) and makes the run INVALID (`RECORD_FORMAT_RULE`) | §5.1, §7.6 | IR-11 |

**Revisions after the user's decisions P-202 (thirteenth session, 2026-12-19; `FACT`: P-202 on `main`, commit
085334c, "all approved").** Still DRAFT v1, not in force; the G6 gate stays NOT STARTED.

| # | Change | Where | Decision |
|---|---|---|---|
| D-1 | **Cube-state discontinuity** (e.g. an unobserved slip, probe IR-4): fails that solve and flags the run for review; it no longer voids the run. Only positive audit evidence (hidden reset, edit audit, model audit) voids a run. Code: `H3_DISCONTINUITY_RULE = "fail_solve_and_flag"`; recolouring reports the geometric-path case as `STATE_DISCONTINUITY`, so `PATHS_DISAGREE` now means only "cubie and facelet paths disagree" (still run INVALID); both scorers list the flagged trials and must agree; the review flag starts an RCA and never changes a verdict | §3.5, §5.4 | ⟦G-28 DECIDED (P-202): c⟧, ⟦G-26 DECIDED (P-202): c⟧ |
| D-2 | **Gate statement:** this design does NOT meet the VALIDATION_PLAN G6 gate as written; stated in §0, §1.2, §3.5, §12 and in every verdict (`REPORT_WORDING["gate_status"]`: primary and combined verdicts, R10 comparison, futility-abandonment report, combined CLI; the re-scorer's own result is reported only inside the combined verdict; review D3); VALIDATION_PLAN is not edited and is amended only if the user later asks | §0, §1.2, §3.5, §12 | ⟦G-31 DECIDED (P-202): b⟧ |
| D-3 | **Repeat attempts:** every run attempt over a registered list is declared and reported, never best-of; the attempt registry already did exactly this (G4 P-188 D-6 a); constants now final | §5.4 | ⟦G-30 DECIDED (P-202): a⟧ |
| D-4 | **Futility rule:** stage R runs only if stage S has at least one PASS; the runner refuses a scored stage-R start without a REPORTED, FINAL stage-S combined verdict (R10 REPRODUCED, nothing unresolved) of the same block and of the stage-S list the stage-R list names, showing ≥ 1 PASS (`g6_exec.futility_problems`; the admission is stored in the manifest and re-checked by `run_verdict`, `g6_exec.g29_recheck`; review F3); an abandoned stage R is reported with every registered trial a never-started failure (`g6_exec.futility_abandonment`) | §4 | ⟦G-29 DECIDED (P-202): b, m = 1⟧ |
| D-5 | **R10 severity:** a non-identical reproducibility re-run makes the run INVALID (`RERUN_MISMATCH_RULE = "invalid_run"`, as G4 P-188 X-2 b). Sub-items (i) subset rule, (ii) k and (iv) no-record case stay open with their code placeholders; a no-record case stays RERUN_REQUIRED, never INVALID | §1.1 H8, §5.4, §7.6 | ⟦G-24 (iii) DECIDED (P-202): INVALID⟧ |

**Revisions after the user's decisions P-204 (4) (sixteenth session, 2026-12-19; `FACT`: P-204 on `main`, commit
3b9dfaf, "all approved").** Still DRAFT v1, not in force; the G6 gate stays NOT STARTED.

| # | Change | Where | Decision |
|---|---|---|---|
| D-6 | **Futility scope:** the G-29 rule binds scored lists only; preparation runs may measure stage R without a stage-S pass (`FUTILITY_MODES = ("scored",)`, unchanged) | §4 | ⟦G-29 scope DECIDED (P-204 (4)(a)): scored lists only⟧ |
| D-7 | **One declared R10 re-attempt:** if the first R10 re-run failed only for pre-listed procedural causes (`g6_rerun.RERUN_REATTEMPT_CAUSES`: `stray_or_partial_file`, `wrong_launch_argument`, `host_interruption_before_first_record`) and no record, array or leftover of it ever differed from the original and no selected trial began there without a record compared equal (registry evidence and recorded comparisons, review F1; §7.6 lists every condition), one re-attempt into a fresh folder is allowed, declared in the attempt registry before it starts, reported in every R10 comparison and every combined verdict given a re-run folder; a second re-attempt is refused (`REATTEMPT_MAX = 1`); a real difference still makes the run INVALID | §5.4, §7.6 | ⟦G-24 + G-30 DECIDED (P-204 (4)(b))⟧ |
| D-8 | **Path disagreement:** a disagreement between the scorer's own cubie and facelet paths keeps making the run INVALID (a code fault, not a physical event; `PATHS_DISAGREE_RULE = "invalid_run"`, unchanged) | §3.5, §5.4 | ⟦G-26 confirmed (P-204 (4)(c))⟧ |

## 0. Disclosure (read first)

1. **Designed after unscored development on the same simulator** (`FACT`, v0:30-32): G4 development and pilots
   (P-168..P-200), D10 (P-193, a NEGATIVE feasibility result), D48/D49 offline work. Only the registered blocks of §4
   would be independent of the design.
2. **No G6 solve has ever been simulated and no G6 plan compiled** (`FACT`, STATUS "Untested against real
   simulation"). Every time, memory and size figure for a solve is an extrapolation from six-move tours (`INFERENCE`,
   D48:72).
3. **Executor evidence** (`FACT`): D10 (README:74): per op A→B 4/34, B→A 0/30, carry 2/22, turn 0/24, t0 0/6 =
   6/116 failed; 2/6 tours passed. PR2 (`RELIABILITY_UPDATE_PR2_FINAL.md` §2, P-207): 4/265 operations failed over
   all holds, 7/10 tours passed; by hold (post hoc) **c1 0/141 operations, 5/5 tours**; straddle 4/124, 2/5. The G4
   controller G6 would run is that of PR2, unchanged (P-208 (2)), restricted to c1 receives (P-211). `INFERENCE`
   (D48:38-39): at 98 ops a 50 / 80 / 95 % solve success needs a per-op failure rate ≤ 0.70 / 0.23 / 0.052 %. The c1
   data bound the rate only at ≤ 2.10 % (one-sided 95 %), 4.8× (L_s = 10) to 9.4× (random states) above the rate
   80 % solve success needs (§6.4).
   **Reliability, not tooling, is the binding constraint.**
4. **The scramble is realised by recolouring** (⟦G-1 v2.1: a⟧): the cube starts physically home; X is applied logically.
   A G6 solve is physically a long G4-style tour of X's solution from home. The wording of §3.5 is mandatory.
5. **Plans are long** (`DEV`): stage R 88-108 ops incl. t0, mean 100.2 (README:229, draws 880020-880024); stage S
   (L_s = 10) 46-55, mean 49.0 (README:454, draws 938000-938009).
6. **Solver time-outs make some solutions non-reproducible** (`DEV`, README:223): 13/40 random states; the recorded
   solution is authoritative (§3.3).
7. G2/G4 `ASSUMPTION`s apply (v0:49-51), plus identical simulated pieces apart from colour (`recolour.py:41-71`
   wording). Simulation only. A shared machine (v0:53-54).
8. **Every tool below is tested only with fakes** (`FACT`, STATUS table): the runner, compile driver, launchers and
   re-run tool have never driven MuJoCo.
9. **This design does NOT meet the VALIDATION_PLAN G6 gate as written** (⟦G-31 DECIDED (P-202): b⟧): nothing observes
   a scrambled cube (item 2), and the physical cube ends at X⁻¹, verified by the simulator's own oracle, not in an
   independently verified solved state (Pass line). A result under this design is evidence towards items 1, 3, 4 and
   5 only; G6 cannot be signed off on it alone. The gate text is amended only if the user later asks.
10. **G4 was narrowed after PR2, and G6 inherits the narrowing** (`FACT`, P-211; V2-1, V2-2): G4 covers one-layer
    (c1) receives only, "(c1 one-layer receives only, narrowed after PR2)"; the c1 choice was made after PR2 had been
    inspected by hold (Fisher one-sided p = 0.083 at tour level, not significant; P-211 (c), (d)). Every G6 solve
    uses c1 receives (§3.2), so no G6 result says anything about two-layer (straddle) receives. G6 runs only if PR3
    passes (P-210 (2)); this draft was written before any PR3 result existed.

## 1. Question, hypotheses and mapping to VALIDATION_PLAN G6

**Question (`PROPOSAL`, v0:58-61; scope per V2-2):** can the frozen G4 executor (signed off for c1 one-layer receives
only, narrowed after PR2), fed with a symbolic solver's solution of a registered
scramble X, take the cube from a recoloured start to an independently verified colour-solved state through robot
contacts only, without any hidden reset — once (G6 item 4), then on a pre-registered distribution with a declared
denominator (G6 item 5)? Gate text: `docs/VALIDATION_PLAN.md:94-102`; pass line `:102`.

### 1.1 Hypotheses (⟦G-5 v2.1: a⟧)

| ID | Hypothesis | Measurement | Pass line |
|---|---|---|---|
| H1 first verified solve | ≥ 1 uninterrupted solve passes every per-solve criterion (§5.1) | per-solve verdict | ≥ 1 PASS per stage named in the claim |
| H2 solve-level success | reported, not assumed | k/N, two-sided exact 95 % interval (`stats.py:21`), one-sided lower bound (`stats.py:30`) | ⟦G-5 v2.1: none in v1⟧ |
| H3 integrity | no hidden reset, state edit or unreported restart | §5.4, §7.7 | 0 violations found by positive audit evidence (hidden reset, edit audit, model audit): such a finding makes the run INVALID. A cube-state discontinuity is not one: solve FAIL + review flag, ⟦G-28 DECIDED (P-202): c⟧. `INFERENCE` (review D2): a hidden state edit that the edit audit does not catch leaves exactly the trace of an unobserved slip, a discontinuity, so under P-202 it fails that solve and flags the run but no longer voids it |
| H4 verification | colour-solved by three code paths over one oracle reading (not an observer independent of the simulator, ⟦G-31⟧); scramble ∘ solution = identity in both models; primary and the code-independent re-scorer agree | §3.5, §7.5 | 0 disagreements |
| H5 transparent denominator | every registered trial accounted for exactly once; every failure labelled | §5.3, §5.4 | 0 unlabelled failures, 0 dropped trials |
| H6 cost | within the cap | CPU-h, wall-h, peak RSS | ⟦G-11⟧; an exceeded cap stops the run (§6.3) |
| H7 per-op exposure | where solves fail | per-op counts with exact upper bounds (`stats.py:36`) | reported only (independence `ASSUMPTION`) |
| H8 reproducibility | a fixed subset re-runs bitwise | §7.6 | REPRODUCED, else INVALID (⟦G-24 (iii) DECIDED (P-202): INVALID⟧, as G4 P-188 X-2 b) |

### 1.2 Mapping to VALIDATION_PLAN G6 (`docs/VALIDATION_PLAN.md:96-100`)

| G6 item | Criterion (`PROPOSAL`) | Evidence today |
|---|---|---|
| 1 legal scrambles from an independent oracle | X from a registered draw rule (§3.4), recorded in both cube models | `g6_pipeline.make_scramble`; `test_d49_pipeline.py`, `test_d49_cube.py`; re-derived by the re-scorer's own model (`test_d49_rescore.py`) |
| 2 robot contacts only ("system **observes**, plans and executes") | planner → `g6_compile.py` → executor; simulator-truth t0 until G5 (⟦G-14 v2.1: preparation runs yes⟧) | none (no G6 run); **"observes" is not met by this design** (nothing observes a scrambled cube; ⟦G-31 DECIDED (P-202): b⟧) |
| 3 everything traced | one record per solve, every op, per-turn oracle chain; record bound to its trial (§7.1) | fake-executor replays of D10 only |
| 4 ≥ 1 verified full solve, nontrivial scramble | H1 per stage; ⟦G-2 v2.1: c; item 4 is claimed from stage R (uniform random states) only, a stage-S PASS (L_s = 10) is a stepping stone and never claimed as "nontrivial"⟧ | none |
| 5 pre-registered distribution (target 100) | stage-R block, N ⟦G-5 / G-11⟧ from the cap | none; 100 stage-R solves ≈ 26.7 / 39 machine-days at c = 1 (D48:36) |
| pass: verified, transparent, no hidden reset | H3, H4, H5, H8 | **plumbing only** (`FACT`, README:804-814; `results/d10_dry_verdict_2026-12-19.json`, regenerated in the thirteenth session, `"fields_compared": 40`): a SYNTHETIC folder of six replayed D10 tours gives 2/6, both scorers agree on 40 fields, combined REPORTED; not a G6 result |
| pass-line interpretation | "solved states" = "colour-solved (recoloured start)": the physical cube ends at X⁻¹; verified by the simulator's oracle | **does NOT meet the gate as written** (⟦G-31 DECIDED (P-202): b⟧): v1 does not meet item 2 and the Pass line as written and cannot sign G6 off alone; VALIDATION_PLAN is amended (option a, brief §7.5) only if the user later asks |

Out of scope (v0:89-91): sim-to-real; optimal solutions; RL (⟦G-21 v2.1: not in G6 v1⟧); replanning (⟦G-17 v2.1: a⟧); in-tour checkpoints
(⟦G-16 v2.1: a⟧).

## 2. System under test (to be frozen; `PROPOSAL`)

- **Executor:** the G4 executor as signed off (`seq_tour.py` and imports), unchanged except §2.2: PR2's controller,
  unchanged (P-208 (2)), frozen after a PR3 pass with the G4 freeze set (E4A and E7A included, P-212 (6)) and signed
  off for c1 receives only (P-211). ⟦FREEZE: G4 sign-off commit⟧. If PR3 fails there is no executor of record for
  G6 and this draft cannot run (P-210 (2)).
- **Planner / compiler:** D28 planner, round-2 set (ranks 5, 6, 8 excluded; tag `k8-x568-sg10`, `g6_compile.py:82`),
  ⟦G-19 v2.1: a, unchanged⟧; `compile.py` through `compile_batch.py`, driven by `g6_compile.py`; carry gate 10 mm and P1
  continuity 0.2 rad (`g6_compile.py:82`), `MAX_EXPANSIONS = 400` (v0:102, `compile.py:650`). No frozen compile file
  is edited. c1-only receives change no plan (`DEV`, `C1_ONLY_PLANNING_STUDY.md`: the planner has no hold
  dimension, the c1-only allowed set removes 0 of 17 edges, 110/110 development solutions plan identically; the
  hold is B's insertion depth, a run parameter).
- **Solver:** in-house two-phase `cube_solve/solver.py`, policy `rubiknetic.g6.stage_solve.policy_for_stage`
  (`stage_solve.py:79-107`), every solution verified in both cube models (⟦G-3 v2.1: in-house, option a⟧, ⟦G-4 v2.1⟧).
- **G6 runner:** `g6_exec.py`; refuses real starts (`g6_exec.py:92` `REAL_EXECUTION_ENABLED = False`) and scored
  starts (`g6_exec.py:91` `G6_FROZEN = False`); both flipped only in the freeze commit.
- **Verdict:** primary = `g6_integrity.py` + `g6_verdict.py` (G4 `criteria.py` read-only) + `g6_reasons.py`;
  independent = `g6_rescore.py`; combination and R10 = `g6_combined.py` + `g6_rerun.py` (§7.5, §7.6).
- **Storage:** `rubiknetic.g6.ledger` (§7.8).

### 2.1 Files pinned at the freeze

`FACT` (`g6_integrity.py:104-108`): `CODE_FILES` pins by SHA-256 in every manifest 12 D49 files (`g6_exec.py`,
`g6_runner.py`, `g6_pipeline.py`, `g6_verdict.py`, `g6_integrity.py`, `d49_readonly.py`, `seed_audit.py`,
`g6_draws.py`, `g6_rescore.py`, `g6_combined.py`, `g6_reasons.py`, `g6_rerun.py`) and 9 package files
(`src/rubiknetic/g6/__init__.py`, `cube.py`, `stats.py`, `ledger.py`, `stage_solve.py`, `recolour.py`,
`record_order.py`, `seq_tour_adapter.py`, `g4_freeze.py`; the last two from D53 T-1 / T-2). **Not pinned
yet** (to add at the freeze, `PROPOSAL`): `g6_compile.py`, `s1_compile.sh`, `run_logged.sh`. Frozen G4 inputs
(already frozen by G4): `compile_batch.py` (pinned in `g6_compile.py:80`), `compile.py`, `planner.py`, `seq_tour.py`,
`criteria.py`, `run.py`, `pilot_r2/check_plans.py`, `cube_solve/solver.py`. Plus every compiled plan and plan spec
(manifest artifacts), the trial list, the seed-registry snapshot and, if c > 1, the C13 probe result. ⟦FREEZE: full
64-hex values and commit⟧.

### 2.2 Frozen-file changes after G4 sign-off (⟦G-9⟧)

| # | G4-frozen file | Change | Options |
|---|---|---|---|
| C6 seed guard | `seq_tour.py:90` `SEEDS_OK` (v0:147) | admit G6 seeds | ⟦G-9: (a) no edit, `seed_guard = "runner_seeds"` accepted at sign-off⟧; (b) widen `SEEDS_OK` |
| C7 retry budget | `seq_tour.py:121` `RETRY_MAX_TOUR = 3` and `criteria.py:116` (v0:148) | ≈ 1 per handoff, ≈ 10 per solve | ⟦G-9: route by the user⟧; until then `g6_exec.py:97` `RETRY_MAX_TOUR_IN_FORCE = 3` is enforced per tour |

## 3. Task distribution

### 3.1 Stages (⟦G-2 v2.1: c⟧)

| Stage | X | Policy | Ops (`DEV`) | Wall per solve, one process (`INFERENCE`) |
|---|---|---|---|---|
| S — short (stepping stone, never a "random cube") | `random_scramble(L_s, draw)`, L_s ⟦G-2 v2.1: 10⟧ | target = L_s, max 30 (`stage_solve.py:79-107`) | 46-55, mean 49.0 (README:454) | 2.97-3.46 h quiet / 4.36-5.08 h busy (README:457) |
| R — random state (G6 items 4-5) | `uniform_random_state(draw)` | target 20, max 30, ladder 30 / 60 / 120 s (`stage_solve.py:79-107`); accept a verified 21 ⟦G-4 v2.1⟧ | 88-108, mean 100.2 (README:229) | 6.4 h quiet / 9.4 h busy at ≈ 98 ops (D48:78) |

**Scramble-length plan under c1 (V2-5; v2.1: G-2, S1-1, S1-2 and S1-3 as recommended, P-214; V2.1-3, V2.1-4):**
1. S1 Part 1 (compile only) at L_s = 10, the 10 S0 specs, unchanged.
2. S1 Part 2 pilot (preparation, smoke): **N = 3 solves at L_s = 10** (v2.1, S1-1 / S1-2), fixed before the start,
   with no extension and no outcome-dependent stop (`S1_PILOT_PLAN.md` S-7); the c1 ranges of §6.4 do not separate 8
   from 10, and 10 keeps Part 1 and Part 2 on the stage-S length. L_s = 8 is not used.
3. Registered stage S at L_s = 10 (⟦G-2 v2.1: c⟧), N_S from the cap (§6.2); stage R only after ≥ 1 stage-S PASS
   (⟦G-29 DECIDED (P-202): b, m = 1⟧). G6 item 4 ("nontrivial scramble") is claimed from stage R only (v2.1, G-2).
4. No length is chosen to make a rate claim, and no rate claim is planned at any length (§6.4: the chance of 14/14
   clean solves is 9-41 % now and 17-53 % after a PR3 pass, by stage and prior).
5. **"Do not continue" line of the S1 pilot** (v2.1, S1-3; replaces the 3 × D10 reference of `S1_PILOT_PLAN.md` §6):
   no larger stage follows if the pilot's observed per-op failure rate (all operation failures over all exposed
   operations of the Part-2 solves) is above **4.53 %** = 3 × the PR2 all-hold rate 4/265, a reference fixed now and
   not changed by any PR3 result. `INFERENCE` (exact Clopper-Pearson, `rubiknetic.g6.stats`): at pilot exposures
   (60-165 operations) it triggers at the same or a smaller failure count than a c1-incompatibility test (exact
   one-sided 95 % lower bound above 2.10 %), e.g. 7 failures at 147-150 operations under both.

### 3.2 Start state and holds

Start = G4 home assembly, recoloured to X (§3.5). Hold = one declared hold for every solve, **c1** (gripper B's 14 mm
receive depth; `DECLARED_HOLD = "c1"`, `g6_integrity.py:121`, the same constant in `g6_runner.py`), following the G4
scope narrowing after PR2 (P-211 (a): every PR3 tour and every scored G4 trial uses c1). Any other hold is a
scored-mode integrity cause and a smoke-mode warning (review R7). The v1 rule (seed parity: even c1, odd straddle, as
G4 P-187 #12 a, `v1:188-189`) is withdrawn with it. Planning is unchanged (§2). Roles as G4 (v0:168-169).
`FACT` (code at the commit that adds this file): option-B patches 0001-0003 and 0005 applied (`OPTION_B_PATCHES/README.md`).
Whether G6 keeps c1 if a later G4 extension covers straddle (P-208 (3)) is a new decision then (register U-2).
**v2.1 (U-2):** the c1 rule is the recommended G6 hold rule (standing approval P-214); no code change.

### 3.3 Solving, planning, compiling

1. Trial i with seed s_i takes draw d_i = s_i + ⟦G-7 v2.1: 700000⟧ + 1000·r, r = 0 first; X recorded in both models.
2. The stage policy solves X; the solution is verified in both models and recorded with every attempt and its
   time-out flag; **the recorded solution is authoritative** (⟦G-4 v2.1⟧). Solution choice ⟦G-3 v2.1: a, first solution meeting
   the target⟧, for every run under this draft; the cost-aware choice (P-205 (3), option b) may enter only through a
   later revision reviewed and tested before the freeze, never after any G6 record exists (V2.1-5).
3. Unplannable solution, compile failure or post-compile gate failure → the draw is listed in `skipped_draws`
   (outside N) and the trial takes r + 1 (⟦G-8 v2.1: r + 1⟧). Permitted reasons `g6_draws.py:44`; each listed draw carries
   hashed evidence (plan-spec status, or a registered compile summary's record / gate result); a harness compile
   exception is **not** a permitted skip (strict default, brief G-8). The runner refuses and the verdict invalidates a
   list that breaks the rule (`FACT`, `g6_draws.py:149`, 12 unit tests, README:669).
4. All registered plans compiled before the freeze with `g6_compile.py --confirm-compile`; gates as v0:183-184.
   S1 reading ⟦G-25 v2.1: a, all 10 stage-S specs⟧ = code default `S1_PASS_RULE = "all"` (`g6_compile.py:94`).
5. **Stop rule:** more than ⟦G-8 v2.1: 5 %⟧ skipped (`g6_draws.py:48`) or any trial needing r > ⟦G-8 v2.1: 5⟧ (`g6_draws.py:47`)
   → the pre-registration does not freeze; reported.
6. No registered plan is simulated before the registered run.

### 3.4 Seeds and draws (⟦G-7 v2.1⟧)

- **Registry:** `seed_audit.REGISTRY` is the source of truth; seeds and draws share one integer namespace (v0:197-199).
- **Block:** trial seeds ⟦G-7 v2.1: 52000-52999⟧, draws 752000-757999 (r ≤ 5). Sub-blocks ⟦G-7 v2.1: 52000-52099 development,
  52100-52199 multi-solve pilot (⟦G-15 v2.1: a⟧), 52200-52999 registered (stages S and R disjoint, contiguous)⟧. `FACT`
  (`results/seed_audit_checks_2026-12-19_seed1.json`, README §19.6 line 689): no use found in the worktree, every
  local branch and remote-tracking ref, or the registry; not a completeness guarantee.
- **Withdrawn / never used by G6:** 34000-34999 (contains G5 development 34700-34739, SEED-1); 28151-28199 (G4: PR2 28151-28160 and its spares, development data since P-212 (1); PR3 28163-28172 with draws 528163-528172; 28173-28199 an unassigned G4 reserve; P-212 (1): "G6 uses none of 28151-28199"; refused under every guard mode by `g6_exec.G4_RESERVED_SEEDS`);
  33000-33999 and 533000-538999 (G4 scored); S0 draws 938000-938009 and seeds 38000-38009 (v0:205-207) as G6
  trials: S1 compiles the S0 specs for feasibility only (`s1_compile.sh`), and those plans are never simulated for G6
  nor registered (review IR-9).
- **First preparation runs** ⟦G-7 v2.1: (iii) every G6-runner run waits for sign-off and uses 52000-52099 via
  `runner_seeds`⟧. **S2 exception** (⟦G-13 v2.1⟧, V2.1-6): the S2 partial solve runs before S1 Part 2 on the
  `seq_tour.py` command line with `--stop-after`, unscored, with one spent G4 development seed from 28100-28150 (a
  recorded re-use, G-7 option (ii) for S2 only, named in the S2 run-approval row) and one Part-2 development plan,
  because the command line admits only `SEEDS_OK` seeds (`seq_tour.py:90`) and 28151-28199 are G4's; no frozen-file
  edit. D53 patch 0004 (registry rows) is applied citing the G-7 row once it is logged.
- `seed_audit.py check` re-run at the freeze; output committed; registry exemption for the block (review R14, open).

### 3.5 Scramble realisation and mandatory wording (⟦G-1 v2.1: a⟧)

**Method (`FACT`, `recolour.py:122`):** physically home at t0; X applied logically; `recolour_record` returns
`COLOUR_SOLVED`, `NOT_COLOUR_SOLVED`, `START_NOT_HOME`, `NOT_CHECKABLE`, `STATE_DISCONTINUITY` or `PATHS_DISAGREE`
from three separately written paths. A PASS needs `COLOUR_SOLVED` (review R6). `PATHS_DISAGREE` (cubie and facelet
paths disagree: a code or oracle-model fault) fails the solve **and** makes the run INVALID (`PATHS_DISAGREE_RULE =
"invalid_run"`, `g6_integrity.py:114`; review R5). `STATE_DISCONTINUITY` (the geometric cube rebuilt from the observed
moves differs from `final_observed_state`, e.g. an unobserved slip) fails the solve only and flags the run for review
(⟦G-26 DECIDED (P-202): c⟧, the same event as ⟦G-28 DECIDED (P-202): c⟧, §5.4), provided the cube_logic replay of the same
observed moves also sees it; otherwise the geometric path disagrees with the replay, a code fault: the run is INVALID
(strict option, review F4; `g6_integrity.colour_problems`). On D10 read as solves of X = S⁻¹:
2/6 colour-solved (README:426-428).

**Mandatory wording** (`recolour.py:41-71` `REPORT_WORDING`, verbatim):

- Claim term: **"colour-solved (recoloured start)"**.
- Method sentence: "Each solve starts from the solved home assembly; the registered scramble X is applied logically
  by relabelling the stickers (recolouring), not by physically scrambling the cube. A solve counts as colour-solved
  when the oracle's final physical cubie state P satisfies X * P = identity (equivalently P = X^-1), checked by the
  cubie model, a facelet model and a geometric sticker model."
- What it shows: "The robots executed, through contact only, every face turn, handoff and regrasp of the registered
  solution of X, and the cube ended in the permutation P = X^-1, which would show one colour per face had its
  stickers been painted as X."
- What it does not show: "It is not a solve of a physically scrambled assembly: the physical pieces start at home and
  end at X^-1, not at home; the physical cube's own colours end scrambled. No perception of a scrambled cube is
  involved unless G5's camera checks are reported separately. Physical differences between a home start and a
  scrambled start (piece-specific friction, magnets, wear) are not modelled because the simulated pieces are
  identical apart from colour (ASSUMPTION; disclose it)."
- Forbidden in any claim: "solved a scrambled cube", "physically scrambled", "unscrambled the cube", "returned the
  cube to its solved state".
- Per-result fields as v0:242-244. Any change after the freeze is a deviation (§7.9).
- **Gate status** (⟦G-31 DECIDED (P-202): b⟧; `REPORT_WORDING["gate_status"]`, carried in every primary and combined
  verdict as `g6_gate_statement`): "This design does NOT meet the VALIDATION_PLAN G6 gate as written (decision G-31,
  P-202). Item 2 ("system observes") is not met: no scrambled cube is observed; the executor receives X and its
  solution with simulator-truth state. The Pass line ("independently verified solved states") is not met literally:
  the physical cube ends at X^-1 and is verified by the simulator's own oracle and a second scorer by the same team. A
  result is evidence towards items 1, 3, 4 and 5, reported as "colour-solved (recoloured start)"; G6 cannot be signed
  off on this design alone. The gate text is amended only if the user later asks."
- **G4 scope phrase** (V2-3; `FACT` for the phrase, P-211 (b): "Every statement of a G4 pass carries '(c1 one-layer
  receives only, narrowed after PR2)'"; `PROPOSAL` for its G6 form): every G6 claim, verdict summary, report title and
  status line that names a G6 result also names the executor's scope, verbatim: "executed by the G4 controller signed
  off for one-layer receives (c1 one-layer receives only, narrowed after PR2)". Proposed claim sentence: "k of N
  registered solves were colour-solved (recoloured start), executed by the G4 controller signed off for one-layer
  receives (c1 one-layer receives only, narrowed after PR2); two-layer (straddle) receives were not used." Not yet
  in `REPORT_WORDING` or the verdict code: added only after PR3 passes and the user approves the G6 form, because the
  phrase is the G4 pass statement and exists only if G4 passes with it (§10 item 9). **v2.1 (U-4):** this G6 form
  is the recommended one (standing approval P-214); the code change still waits for a PR3 pass (register W-1).

## 4. Conditions and blocks

| Block | Seeds | Content | Counts toward H1-H8 |
|---|---|---|---|
| D development | ⟦G-7 v2.1: 52000-52099⟧ | S2 partial solve (⟦G-13 v2.1: `seq_tour.py` command line, one spent dev seed from 28100-28150, §3.4⟧), S3a / S3b first solves | no |
| P multi-solve pilot | ⟦G-7 v2.1: 52100-52199⟧ | 3-5 solves through `g6_exec.py` (⟦G-15 v2.1: a⟧) | no |
| S registered, stage S | ⟦G-7 v2.1⟧ inside 52200-52999 | N_S ⟦G-5 / G-11⟧ | yes |
| R registered, stage R | ⟦G-7 v2.1⟧ inside 52200-52999 | N_R ⟦G-5 / G-11⟧ | yes; G6 item 5 |

No fault block in v1. S before R; R starts only if S gives ≥ 1 PASS (⟦G-29 DECIDED (P-202): b, m = 1⟧), not "once S
is complete, whatever its k" (review R11, superseded); otherwise R is a stated abandonment whose registered trials
count as never-started failures under G-27, so the rule cannot raise any rate. `FACT` (code, fake runs only): the
runner refuses a scored stage-R start unless it is given the stage-S combined verdict, REPORTED (complete, both
scorers agree) and FINAL (R10 REPRODUCED, nothing unresolved), stage S only, attempt 1 over a pinned registered list, of the same block (`block`) and with the registered-list SHA-256 the stage-R list names (`stage_s_registered_list_sha256`, hashed into the stage-R list's own pin), with ≥ 1 PASS (`g6_exec.futility_problems`; review F3; the admission is written to the manifest as `g29_admission` and `run_verdict` re-checks it, `g6_exec.g29_recheck`;
`test_d49_futility.py`); `g6_exec.futility_abandonment` gives the abandoned stage R's k/N. Scope (⟦G-29 scope DECIDED
(P-204 (4)(a)): scored lists only⟧, D-6): the rule governs the registered (scored) blocks; preparation (smoke) lists are
outside it, so preparation runs may measure stage R. One trial per spawned process.

## 5. Criteria (stated before any registered data; implemented as drafts)

### 5.1 Per-solve PASS

As v0:264-271, all of: G4 `integrity` and `thresholds_in_force` with the C7 budget (⟦G-9⟧); every turn passes
`all_turns`; every handoff and carry passes `handoff_criteria`; executed turns = registered solution; scramble ∘
solution = identity in both models; final physical state = X⁻¹ and `COLOUR_SOLVED` (§3.5); every op completed, no
SAFE_STOP, no missed detection, residual end ≤ 4°; `hidden_reset` clean (`g6_verdict.py:184`). Thresholds = G4 values
at sign-off (§8). The verdict recomputes X's state from the draw rule without the solver; no solver runs at
verdict time, so the verdict does not depend on the verdict host's load (review IR-6, replacing R28's rule).

### 5.2 Per-op attribution (H7)

Each executed op is exposed; the first failed op is attributed (`g6_verdict.py:75` `phase_ops`). Per op type:
exposed, failed, one-sided 95 % upper bound. No claim rests on these numbers.

### 5.3 Failure reasons (⟦G-6 v2.1: primary = G6 rule table, G4 table secondary, `carry_drop` sub-label⟧)

`FACT` (`g6_reasons.py:34-67`, first match): M0 begun / registered without a record → `OTHER` / `no_record` or
`not_started`; M1 harness → `OTHER`; M2 fault in a G6 record → `OTHER`; M3 void → `OTHER`; M4 numerical →
`SIM_NUMERICAL_ERROR`; M5 first failed op a carry with an unsupported carry phase → `HANDOFF_FAILURE` / `carry_drop`;
M6a-f SAFE_STOP labelled by its rule (A7d → `HANDOFF_FAILURE` / `a7d_drop`; A2/I1 → `a2i1_failed`; P4 →
`carry_drop`; P2 → start guard; jam stop → `EXCESS_FORCE`; R2 → `HANDOFF_FAILURE` / `r2`); M7 G4 table on the first
failed op; M8 tour level. Each rule cites its record field and source line (citation test, `test_d49_reasons.py`).
On D10 replays: 2 × `HANDOFF_FAILURE`/`a7d_drop`, 1 × `HANDOFF_FAILURE`/`carry_drop`, 1 × `ROBOT_COLLISION`/`5.3
contacts`, against 4 × `OTHER` under the G4 table (README:770-802). Labels only from the VALIDATION_PLAN taxonomy; a
new `CUBE_DROPPED` label would be a VALIDATION_PLAN change (⟦G-6 v2.1⟧).

### 5.4 Verdict

- **INVALID** (`FACT`, `g6_integrity.py:677`, causes listed in its docstring): any mapped G4 §5.6 cause; manifest
  gate / mode, trial list, config, skipped draws or compile summaries differing from the registered list; D49 code
  differing from the manifest; artifact, plan or plan-spec SHA-256 mismatch; a record not bound to its manifest trial
  (§7.1); a stored `pass` key (`STORED_PASS_RULE`, `g6_integrity.py:118`); a broken skipped-draw rule; a broken
  BEGUN log; any H3 finding from positive audit evidence (hidden reset, edit audit, model audit); any `PATHS_DISAGREE`
  (cubie / facelet paths disagree, ⟦G-26 DECIDED (P-202): c⟧), and a geometric `STATE_DISCONTINUITY` that the
  cube_logic replay of the observed moves does not see (a code fault; strict option, review F4); scored mode: a hold other than the declared hold (c1), workers ≠ 1
  (`g6_integrity.py:102`); an undeclared run folder, a broken attempt registry, a repeat attempt over the same
  registered list, an attempt registry whose heads file or the folder's STARTS line 1 anchor no longer matches it (a dropped or edited line; review F2), a stage-R run whose G-29 admission does not re-check (review F3), or (scored) a registered list whose SHA-256 is not pinned (⟦G-30 DECIDED (P-202): a⟧, review IR-2);
  a genuine R10 mismatch (⟦G-24 (iii) DECIDED (P-202): INVALID⟧, §7.6). An INVALID run reports no rate.
- **Not a run-level cause: a cube-state discontinuity** (⟦G-28 DECIDED (P-202): c⟧, `H3_DISCONTINUITY_RULE =
  "fail_solve_and_flag"`, `g6_integrity.py:116`): that solve fails (5.2 state or 5.4 final-state) and the run is
  scored and **flagged for review** (`state_discontinuities.flag_for_review`, combined `flagged_for_review`; both
  scorers must list the same trials). The flag starts a root-cause analysis and never changes the verdict (review
  IR-4; probe IR-4 is now an ordinary passing test).
- **RERUN_REQUIRED:** the integrity checks do not reproduce (`check_reproduced`, `g6_integrity.py:867`); the primary
  verdict and the independent re-scorer disagree on any compared field (§7.5); a selected R10 trial without a record
  (never INVALID, stated; review IR-10). ⟦G-24 (iv) v2.1: b, the next trial in the same stage's SHA-256 ranking is
  re-run instead, by a rule fixed before the run; the no-record trial stays a failure in k/N⟧ (V2.1-8): the
  record-aware step is built and tested (`g6_rerun.select_for_rerun`, P-215) and is reviewed before the freeze; until
  then the code keeps RERUN_REQUIRED.
- **Denominator (C-1, ⟦G-27 v2.1: a⟧):** N = every registered trial that began, plus — once the run has ended (last of
  `MAX_STARTS` = 6 starts used, `g6_integrity.py:101`, or a stated compute-cap / abandonment stop,
  `g6_exec.py:105`) — every registered trial never begun (`g6_verdict.py:393-396`, reason `OTHER`). `aggregate`
  is INVALID unless results + no-record + never-started cover the registered list exactly once
  (`g6_verdict.py:431-451`).
- **INCOMPLETE:** a registered trial without a record while the run can still resume; no rate, interval or per-op
  rate is given (run or stage; review IR-8).
- **REPORTED:** k/N per stage with both intervals (`per_stage`; with more than one stage nothing is pooled, review
  IR-3); H1 per stage with each passing solve's attempts (`h1`, review IR-12); H5-H8; every declared attempt over the
  registered list (`run_attempts`). No PASS / NOT PASSED on a rate (⟦G-5⟧).
- **Final** only when nothing is unresolved: today `g6_exec.py:106-108` (R10 item until a REPRODUCED re-run is
  combined) and `G6_FROZEN = False` keep every verdict non-final.

## 6. Sample size, statistics and compute

### 6.1 Statistics (`FACT`, `rubiknetic.g6.stats`)

Exact Clopper-Pearson two-sided 95 % (`stats.py:21`), one-sided bounds (`stats.py:30`, `:36`), checked against
bisection and G4 `criteria.cp_upper` (`test_d49_stats.py`); the re-scorer recomputes them independently by bisection
(agreement to 1e-10, `test_d49_rescore.py`). All-clean one-sided lower bounds (`G6_PREREG_OUTLINE_DRAFT.md:143-145`):
5/5 → 54.9 %, 14/14 → 80.7 %, 59/59 → 95.0 %. No success threshold (⟦G-5 v2.1: none⟧); stages never pooled.

### 6.2 Sample size (⟦G-5⟧, ⟦G-11⟧)

N_S, N_R from the approved cap, not from a target. `INFERENCE` (D48:35-36): 30 stage-R solves ≈ 8.0 / 11.8
machine-days at c = 1 (quiet / busy); 100 ≈ 26.7 / 39. Proposed shape: N_S ⟦G-5: 10-20⟧, N_R ⟦G-5: 30; "100" stays a
target (`docs/VALIDATION_PLAN.md:100`)⟧.

### 6.3 Caps and memory gate (⟦G-10⟧, ⟦G-11⟧)

| Item | Value | Source |
|---|---|---|
| Compile per plan, one core | stage S 18.1-29.0 CPU-min (README:455); stage R 40-53 CPU-min (D48:81) | `INFERENCE` |
| S1 compile (10 stage-S specs) | 3.23-4.29 CPU-h, 1.26-1.68 h wall on 3 workers (README:455) | `INFERENCE` |
| S1 cap / S3 cap | ⟦G-11 v2.1: ≤ 9 CPU-h⟧ / ⟦G-11 v2.1: ≤ 60 machine-h⟧ | brief G-11 |
| Block cap `compute_cap_h` | ⟦G-11: from N and c after S3⟧ | — |
| Cap semantics | the runner stops before a trial whose busy-host estimate would cross the cap (STOP-AND-REPORT, exit 4) | `FACT`, `g6_exec.py:25-27` |
| Per-solve wall cap | ⟦G-11 v2.1 (G-32 a): flag-only for S2, S3 and block P; an over-cap solve finishes, then the run stops and re-budgets⟧; watchdog or time limit ⟦G-32: decided before the freeze from S3 wall times⟧ | — |
| Parallelism c | ⟦G-10 v2.1: c = 1 for every run under this draft; no C13 probe (scored mode already requires one worker, `g6_integrity.py:102`); reconsidered only if c > 1 is later wanted for preparation runs⟧ | — |
| Memory gate | ⟦G-11: `min_free_mem_gb` after block P⟧; per-trial threshold = max(config, peak-RSS estimate + in-flight growth + 2.0 GB floor) | `FACT`, `g6_exec.py:245-251`, `g6_runner.py:63` |
| Peak RSS per tour | stage S 754-1,034 MiB (README:458); stage R ≈ 1.0-1.5 GB, planning value 1.3 GB (D48:79) | `INFERENCE` |
| Disk per solve | stage S 42-49 MB (README:459); stage R ≈ 90 MB (D48:80) | `INFERENCE` |

### 6.4 Reliability basis under c1 receives (V2-4; `INFERENCE`; no claim rests on it)

**Basis (`FACT`).** G6 runs on PR2's controller restricted to c1 receives (§2). The only executor data for exactly
that are PR2's five c1 tours: **0 failing operations in 141** (5/5 tours passed; `RELIABILITY_UPDATE_PR2_FINAL.md`
§2.3, a post hoc split). Zero events give no usable point estimate (the point would project 100 %). Arithmetic:
`reliability_c1.py`, output `results/reliability_c1_2026-12-22.json`, tests `test_d49_reliability_c1.py`; committed
inputs only, no record read, no simulation. `ASSUMPTION` throughout: independent operations with one common rate
(the RCA's carried-tilt cause is a dependence mechanism, so the ranges are too narrow, not too wide), planner op
counts of the cost-aware study (first solution, as the runner executes today), no retries.

**Scenarios.** *Now*: PR2 c1, 0/141. *After a PR3 pass*: 10/10 tours means every operation passed the G4 per-op
criteria (in PR2 a tour passed exactly when none of its operations failed, checked in the result), so 0 failures;
exposure `ASSUMPTION` 10 × 28.2 = 282 operations (PR2's mean c1 tour), to be replaced by PR3's own count (§10 item
9). *PR3 alone* follows P-211 (d) (PR2's c1 tours are not pooled with PR3 for the G4 test); *pooled* (0/423) is shown
only as the optimistic description, because its PR2 part is the post hoc selection. If PR3 fails, G6 does not run
and no scenario applies (P-210 (2)).

**Per-solve success S** (first solution; frequentist: S at the exact one-sided 95 % upper bound of the rate and at
the two-sided Clopper-Pearson upper end, the pessimistic ends, the optimistic end being 100 %; Bayesian: posterior
predictive mean, 90 % central credible interval and P(S ≥ 80 %) under a uniform Beta(1, 1) and a Jeffreys
Beta(0.5, 0.5) prior on the rate):

| Scenario | Stage (mean ops) | S at one-sided / CP upper p | Uniform prior: mean [90 %], P(S ≥ 80 %) | Jeffreys prior: mean [90 %], P(S ≥ 80 %) |
|---|---|---|---|---|
| now, 0/141 | L_s = 10 (50.4) | 34.4 % / 26.9 % | 73.8 % [34.6, 98.2], 46.7 % | 85.9 % [50.4, 99.9], 73.7 % |
| | uniform (99.35) | 12.2 % / 7.5 % | 58.9 % [12.4, 96.5], 27.3 % | 76.6 % [26.0, 99.9], 57.4 % |
| PR3 pass, PR3 alone, 0/282 | L_s = 10 | 58.6 % / 51.8 % | 84.9 % [58.7, 99.1], 71.4 % | 92.1 % [71.0, 100.0], 88.6 % |
| | uniform | 34.9 % / 27.3 % | 74.0 % [35.0, 98.2], 47.1 % | 86.0 % [50.9, 99.9], 74.0 % |
| PR3 pass, pooled, 0/423 (descriptive) | L_s = 10 | 70.0 % / 64.5 % | 89.4 % [70.1, 99.4], 84.7 % | 94.5 % [79.6, 100.0], 94.7 % |
| | uniform | 49.5 % / 42.1 % | 81.0 % [49.6, 98.8], 61.4 % | 90.0 % [63.7, 100.0], 83.2 % |
| cross-check: PR2 all holds 4/265 = 1.51 % (point; not the c1 basis) | L_s = 10 / uniform | 46.5 % / 22.2 % at the point (`RELIABILITY_UPDATE_PR2_FINAL.md` §4.1) | — | — |

Reading (`INFERENCE`):
- **The prior decides the middle.** With no failures the data fix only the pessimistic end; the two reference priors
  differ by 12-18 points in the predictive mean now. The interval ends, not the means, are what the data support;
  documents quote the range, never a single c1 success figure (U-3).
- **Quotation rule (v2.1, U-3, V2.1-2).** Any G6 document that states a reliability figure for the c1 controller
  gives, in this order: (1) the exact one-sided 95 % upper bound of the per-op rate (now 2.10 % at 0/141) and the
  per-solve success at that bound (now 34.4 % at L_s = 10, 12.2 % for uniform states); (2) the Bayesian 90 % ranges
  under both the uniform and the Jeffreys prior; never a posterior mean or any other single c1 success figure on its
  own; the all-hold PR2 rate 4/265 only as a labelled cross-check; every figure labelled projection (`INFERENCE`,
  independence `ASSUMPTION`). After a PR3 pass the same rule applies to the "PR3 alone" row, with PR3's own exposure
  (register W-3).
- **The pessimistic end is far from 80 %.** The one-sided bound 2.10 % is 4.8× (L_s = 10) to 9.4× (uniform) the rate
  80 % success needs (0.442 % / 0.224 %). A zero-failure exposure of 677 / 1,334 operations would bound the rate at
  that level: 536 / 1,193 more than now, 395 / 1,052 more than PR3 alone would give.
- **The all-hold PR2 point is a fair pessimistic cross-check:** the three PR2 core-rotation excesses were on straddle
  tours, but their RCA causes (carried tilt, turn type) are not known to be hold-specific
  (`RELIABILITY_UPDATE_PR2_FINAL.md` §2.3, §5 option B).
- **PR3 itself** passes 10/10 with predictive probability 33.5 % (uniform prior; P-211 (c) quotes 0.33-0.38) or 57.8 %
  (Jeffreys), on the 282-operation assumption.

**Planning chances** (Bayesian; expectations over the posterior, so solves sharing one unknown rate are not treated
as independent):

| Quantity | now, uniform / Jeffreys | PR3 alone, uniform / Jeffreys |
|---|---|---|
| S1 pilot, 3 solves at L_s = 10: P(≥ 1 PASS), P(all 3), expected passes | 94.4 / 97.9 %; 48.4 / 69.5 %; 2.21 / 2.58 | 98.6 / 99.5 %; 65.2 / 80.7 %; 2.55 / 2.76 |
| same at L_s = 8: P(≥ 1 PASS), P(all 3) | 96.6 / 98.7 %; 54.8 / 74.0 % | 99.2 / 99.7 %; 70.7 / 84.1 % |
| G-29 (m = 1): P(stage S of 10 / 14 / 20 at L_s = 10 gives 0 PASS) | 0.4 / 0.2 / 0.1 % (uniform) | < 0.1 % |
| 14/14 clean solves (the shortest "S ≥ 80 %" rule), L_s = 10 / uniform states | 16.7 / 40.8 %; 9.3 / 30.4 % | 28.6 / 53.4 %; 16.9 / 41.1 % |

- S1 pilot (S1-1, S1-2): L_s = 8 gains 2 points on P(≥ 1 PASS) and 6 on P(all 3) now (uniform prior); as at the PR2
  rates, 3 solves cannot tell 8 from 10, so the §3.1 plan keeps L_s = 10 and N = 3 (`PROPOSAL`).
- G-29 (decided) still guards against a broken executor only; under the c1 basis it stops stage R even less often
  than at the PR2 rates (`S1_PILOT_PLAN.md` §7.4).
- G-5: a 14/14 rate claim has a chance between 9 % and 53 % depending on stage, prior and PR3 (61 % pooled at
  L_s = 10, Jeffreys): too uncertain to plan on. The proposal stays G-5 a (≥ 1 PASS per stage named in the claim and
  k/N with exact intervals; no threshold).

## 7. Run integrity

### 7.1 Runner and records (`FACT`, code; fake executor only)

`g6_exec.py` calls the G4 runner's file primitives and resume helpers unchanged; MANIFEST (gate G6, code hashes §2.1,
seed-guard record, per-trial estimates), STARTS hash chain, BEGUN.txt per attempt (hash-chained), LEDGER (record and
array SHA-256). Record = executor record + runner metadata + `g6` block. **Binding** (`g6_integrity.py:574`): runner
metadata, the tour's own seed and hold (required, stricter than G4), fault (must be None), ops = the hashed plan's ops,
plan path, and the `g6` block (`G6_BLOCK_BOUND`, `g6_integrity.py:109`, plus every registered scramble field, RS-1)
must equal the manifest trial; otherwise INVALID.

### 7.2 Void starts — as G4 (`void_policy: "fail"`; v0:355-356).

### 7.3 Interruptions and resume

Trial granularity, no in-tour checkpoint (⟦G-16 v2.1: a⟧); at most `MAX_STARTS` = 6 starts (`g6_integrity.py:101`,
⟦G-23 v2.1: 6 as G4⟧); a begun trial without a record is a failed solve (§5.4). Interruptions per 10 solves reported; ≥ 1
per 10 reopens C9 (⟦G-16 v2.1⟧). `FACT` (`test_d49_exec.py`): kill-after-link, MemoryError and load-error resumes behave
as the G4 runner on the fake executor.

### 7.4 Integrity checks in the verdict

Read-only, deterministic, run twice (`check_reproduced`); every verdict run kept in exclusive-create mode
(`g6_exec.py verdict --keep`, review R9).

### 7.5 Independent re-scorer (⟦G-22 v2.1: b, registered as the combined verdict⟧)

`FACT` (`g6_rescore.py`, README:729-768): a code-independent second implementation written by the same author team
from the same draft, **not author-independent** (review IR-7; stated in every combined verdict with the uncovered
families, `g6_combined.RESCORE_INDEPENDENCE`, `UNCOVERED_BY_RESCORE`). It imports only the standard library and numpy
(static test); its own facelet
model (agrees with both oracle models on 300 sequences), re-implemented draw rules, per-solve criteria over 36
criterion families with its own threshold copies (static-parse test against `criteria.py`), run bookkeeping, the
denominator from the registered list, exact intervals by bisection. `g6_combined.combined_verdict` compares field by
field (`g6_rescore.py:1118`); any disagreement → RERUN_REQUIRED; a primary INVALID stands. On its first run it found
RS-1 (scramble moves not bound), since fixed. **Out of its scope** (`g6_rescore.py:89`): `8 thresholds`, `5.1
hidden-reset`, `5.3 handoff-pose`; also per-op attribution, the skipped-draw rule and code / artifact / frozen-path
hashes (README §20.1).

### 7.6 Reproducibility re-run (R10; ⟦G-24⟧)

`FACT` (code `g6_rerun.py`; fake executor only; README §21.1, line 826):
- **Subset, fixed before the run and outcome-blind:** per stage (draw-rule kind, `g6_rerun.py:92`), the
  ⟦G-24 (ii) v2.1: k = 1⟧ (`RERUN_K_PER_STAGE`, `:91`) trial(s) with the smallest SHA-256(`RERUN_SEED`|exp|tid), key
  ⟦G-24 (i) v2.1: `"g6-r10-subset-v1"` (`:90`), rule `sha256_rank_per_stage` (`:89`), instead of v0's hand-listed
  trials⟧. A pure function of the registered list; no record is read (test). Pinned by the manifest's code hash.
- **Re-run:** the subset through the same runner into a separate folder at the original manifest commit.
- **Comparison, no tolerance** (`TOLERANCES = {}`, `:92`): re-run folder integrity; manifests (commit, environment,
  frozen paths, artifacts, config, code hashes, seed guard, subset trial list); every record field except the host /
  timing fields (`HOST_FIELDS`, `:117-119`) in canonical JSON (bitwise on doubles); every array by file SHA-256 and
  decoded content; a key-order difference is a difference (review IR-11; `KEY_ORDER_COMPARED`, strict); a record
  without a usable `g6.execution_order` (old format) is a mismatch with the format reason. A selected trial without an original record
  (`MISSING_ORIGINAL_RULE`, `:93`), or without a re-run record once the re-run has ended, is a no-record case: combined
  verdict RERUN_REQUIRED, never INVALID, stated (`NO_RECORD_RERUN_RULE`; ⟦G-24 (iv) v2.1: b, the next trial in the
  stage's ranking (P-215); code built (`select_for_rerun`), reviewed before the freeze; until then RERUN_REQUIRED as
  stated⟧, review IR-10). A harness-exception traceback is compared on its last line.
  **Rule b as built (V2.1-12, independent review `REVIEW_G24_IVB.md`):** the substitute is the next trial in the same
  stage's SHA-256 ranking **that has an original record** (every trial ranked ahead of it without one is skipped and
  listed; a failed solve with a record is never skipped); a stage with fewer than k recorded trials keeps rule a for
  its remaining places (no-record cases: RERUN_REQUIRED, never INVALID, so the run stays non-final for R10; stated);
  "has an original record" = the record file exists and agrees with the original's LEDGER (record and array SHA-256s),
  the STARTS chain holds, every record file has a LEDGER line, and every record logged for the original in the attempt
  registry is still there unchanged (V2.1-13); a substitution is refused while the original can still resume; a stop
  stated for the original is recorded in the attempt registry only once every check has passed, immediately before the
  R10 declaration (irreversible: the original never resumes, and the verdicts use the recorded stop; `g6_rerun stop`
  records one without a re-run); R10 attempts are counted per original run (a second ordinary R10 attempt over any
  subset is a repeat, G-30) and each declaration names the original and records its selection and rule, checked at
  comparison (under b a re-run folder declared without them is a mismatch); rule b is refused unless both G-27 rules
  count a trial without a record as a failure, so the skipped trial stays a failure in k/N. Second independent review
  `REVIEW2_G24_IVB.md` (APPROVE WITH CHANGES): changes C1-C3 built (V2.1-13); the rule is switched on only by a
  decision-log row. **Limit (both rules):** a consistent rewrite of the attempt registry together with its heads file
  (for example both cut back to an earlier line) is not detectable from the files alone (§12). After a crash between an
  R10 declaration and its first start the recovery is the declared P-204 re-attempt (`host_interruption_before_first_record`);
  repeating the same command is a G-30 repeat (INVALID).
- **Severity** (⟦G-24 (iii) DECIDED (P-202): INVALID⟧): `RERUN_MISMATCH_RULE` (`:91`) = `"invalid_run"`: a genuine
  mismatch makes the combined verdict INVALID and says so (`rerun_statement`), as the G4 precedent (P-188 X-2 b,
  `docs/DECISION_LOG.md:267`: "a non-identical result is INVALID"). `INFERENCE`: a re-run folder that fails its own
  integrity check (e.g. a stray file) is also listed as a mismatch and therefore also voids the run; with G-30 a
  second R10 re-run is a repeat attempt, so such an operator error cannot be repaired by re-running, except by the one
  declared re-attempt below.
- **One declared re-attempt** (⟦G-24 + G-30 DECIDED (P-204 (4)(b))⟧; `g6_rerun.run_reattempt`,
  `g6_rerun.reattempt_problems`): allowed only if the first re-run failed its own folder integrity check or the
  manifest comparison, every such problem matches one of the pre-listed procedural causes of
  `g6_rerun.RERUN_REATTEMPT_CAUSES` (`stray_or_partial_file`: a foreign file or directory, an unlogged `_interrupted/`
  file, a temporary or orphaned file of a cut write; every file named for a selected trial, wherever it is, is compared with the original, and one that cannot be compared blocks;
  `wrong_launch_argument`: other D49 code SHA-256s or compared environment keys in the manifest;
  `host_interruption_before_first_record`: no or unparsable manifest / STARTS line or no attempt id, where the
  attempt registry shows that no trial began), and the declared causes are exactly those found. `FACT` (code after
  review F1, 2026-12-19; `reattempt_problems`): the first re-run is compared as a FINISHED attempt; it is refused if
  (i) any record, array or decodable leftover of the first re-run differed from the original, in that comparison or in
  ANY comparison of it recorded in the registry (`R10_COMPARISON` lines: `run_reattempt` and the `compare` command
  record every comparison before a re-attempt can be declared); (ii) any selected trial shows ANY sign of having begun
  (the registry's `R10_BEGUN` / `R10_RECORD` lines written by the runner outside the folder, a BEGUN or LEDGER line, a
  file named for it anywhere in the folder) without a record that was compared and found equal and that still has the
  SHA-256s logged when it was written; (iii) a leftover of a selected trial cannot be decoded or compared (strict);
  (iv) for the interruption cause, the registry shows that any trial began or any start ended; otherwise any selected
  trial lacks a record; (v) the folder is missing (except an interruption with no evidence at all), lost or changed a
  file of its last `R10_SEAL` (end-of-start file list), or differs from the file list of its last recorded comparison,
  which must precede the re-attempt; (vi) the first re-run was not started by `g6_rerun` (no `r10_log`). It is declared
  in the hash-chained, externally anchored (review F2) attempt registry before it starts (`g6_integrity.REATTEMPT_KIND`,
  attempt 2 of 2 over the subset list, naming attempt 1); the registry, not the operator, decides which folders are
  compared; both attempts are reported in every R10 comparison (`reattempt`) and in every combined verdict given a
  re-run folder (`rerun_reattempt` / `rerun_reattempt_statement`); the primary verdict has no R10 part. A re-attempt
  that was not allowed, a second re-attempt (`REATTEMPT_MAX = 1`) or an undeclared second re-run makes the run INVALID.
  `INFERENCE` (limit): a hard kill leaves no seal for its start, and someone who rewrites the registry, its heads file
  and every later STARTS chain consistently is not detected by files alone (committing the registry is a PROPOSAL).
- **Evidence for "no tolerance"** (`FACT`, read-only): G4 clean-path prefixes bit-identical under `cmp_prefix.py`
  (`experiments/D46_c2c_check/README.md:8`: trace 1 + signals 407 arrays, 0 diffs vs two references;
  `experiments/D28_g4_planner/README.md:83`, `:186`, `:314-331`; procedure `experiments/D42_carry_fixes/README.md:44-62`).
  `ASSUMPTION`: a 50-100-op solve is as deterministic as those 9-22-op prefixes; never shown.
- **Cost** (`INFERENCE`, §3.1): one stage-S + one stage-R solve ≈ 3.0-5.1 h + 6.4-9.4 h (README:457, D48:78).
- Known limit (`INFERENCE`): in scored mode the skip-fraction rule (`g6_draws.py:48`) is evaluated on the subset.

### 7.7 No hidden reset (evidence)

Edit / model audits, magnet step counting, `hidden_reset` (`g6_verdict.py:184`), which cannot detect a reset that
rewinds and replays bit-identically (`FACT`, README:94); §7.6 and the G4 controller-blindness evidence cover that gap
only partially (limitation).

### 7.8 Storage (⟦G-18 v2.1: a⟧)

Records, MANIFEST / STARTS / LEDGER / BEGUN and an `ARRAY_LEDGER.json` per run in git; `*.npz` outside git in a
write-once archive with SHA-256 (`python -m rubiknetic.g6.ledger`), for blocks above ⟦G-18 v2.1: 10⟧ solves; ≈ 90 MB per
stage-R record (D48:80). ⟦G-18 v2.1: every array kept (no deletion); an off-machine copy made before any verdict
is reported; archive and copy locations named by the user in the first block's run-approval row⟧ (V2.1-9).

### 7.9 Deviations — as v0:404-413.

## 8. Monitor thresholds in force

The G4 values in force at sign-off, unchanged, except the retry budget (§2.2 C7, ⟦G-9⟧). `g6_exec.py:97` enforces
`RETRY_MAX_TOUR = 3` until then. ⟦FREEZE: table copied from the signed-off G4 pre-registration⟧.

## 9. Decisions

### 9.1 Decided — G6 design rules G-24 (iii), G-26 (c), G-28 (c), G-29 (b, m = 1), G-30 (a), G-31 (b) by P-202 (`main` commit 085334c, 2026-12-19; for this draft, not in force until the freeze); their clarifications by P-204 (4) (`main` commit 3b9dfaf, 2026-12-19): G-29 scored lists only, one declared R10 re-attempt for pre-listed procedural causes (G-24 with G-30), G-26 path disagreement stays INVALID (D-6..D-8). The G6 gate stays NOT STARTED (`docs/DECISION_LOG.md:292` on this branch, `main` line 293). G4 decisions P-183..P-200 apply to the executor, as amended by P-209..P-212 (round 3, c1 receives only; v2). Not brief G-ids, kept in `G6_OPEN_DECISIONS.md`: U-2 (G6 hold rule; code now follows P-211) and U-3 (which rate G6 documents quote); both recommended in v2.1 (§9.3: c1; the quotation rule of §6.4).

### 9.2 Open decisions, and those decided by P-202 (brief ids; v0 PH map; code behaviour today)

"**v2.1**" in the recommendation column = recommended on 2026-12-22 and approved under P-214 unless the user objects
(§9.3); "waits" = still open, with what it waits for.

| G | Decision | v0 PH | Recommendation (`PROPOSAL`; v2.1 / waits) | Code today (strict default) |
|---|---|---|---|---|
| G-1 | recolouring, wording | PH-19 | **v2.1:** a, `REPORT_WORDING` verbatim (+ the U-4 scope phrase after PR3) | implemented (`recolour.py:41`) |
| G-2 | stages, L_s, "nontrivial" | PH-1 | **v2.1:** c: S (L_s = 10) then R; item 4 claimed from stage R only | — |
| G-3 | solver, solution choice | PH-2 | **v2.1:** in-house; a for every run under this draft; b only via a revision before the freeze | — |
| G-4 | solver settings; accept 21 | PH-3 | **v2.1:** as `policy_for_stage`; accept 21; one solver run per draw | `stage_solve.py:79` |
| G-5 | result shape, N, threshold | PH-14, PH-6 | **v2.1:** a; no threshold; N waits for the block cap (after S3) | — |
| G-6 | failure-reason rule | PH-12 | **v2.1:** G6 table primary, G4 secondary, `carry_drop` | `g6_reasons.py:34` |
| G-7 | seed block, draw rule, first-run seeds | PH-4, PH-5, PH-24 | **v2.1:** 52000-52999, +700000 + 1000 r; (iii); S2 exception under G-13 | — (D53 patch 0004 after the row) |
| G-8 | compile fallback, stop rule | PH-13, PH-24 | **v2.1:** r + 1; 5 %; r ≤ 5 | `g6_draws.py:44-48` |
| G-9 | C6 / C7 routes | PH-10, PH-11 | waits (G4 sign-off): C6 `runner_seeds`; C7 by user | `g6_exec.py:97` (3 enforced) |
| G-10 | parallelism, C13 probe | PH-8 | **v2.1:** c = 1 for every run; no probe | scored mode: one worker |
| G-11 | caps, wall cap, memory gate | PH-6, PH-7, PH-9, PH-16 | **v2.1:** 9 CPU-h; 60 machine-h; runner self-stop; flag-only. Waits: block cap (S3), memory gate (PR3 + block P) | `g6_exec.py:25-27` |
| G-12 | S1 compile timing | — | **v2.1:** a, after the P-201 (3) queue with "PR2" read as "PR3" (P-212 (6)), with an approval row | launcher refuses before `PILOT_DONE` and while a G4 job runs (`s1_compile.sh`) |
| G-13 | S2 partial-solve path | — | **v2.1:** `seq_tour.py` command line, before Part 2, one spent dev seed from 28100-28150 | — |
| G-14 | first solves before G5 | PH-17 | **v2.1:** yes, labelled preparation | — |
| G-15 | gate S5 on block P | PH-18 | **v2.1:** a (when R starts after S: G-29) | — |
| G-16 | C9 checkpoint | — | **v2.1:** a, not now | — |
| G-17 | replanning | — | **v2.1:** a, none | — |
| G-18 | storage | PH-15 | **v2.1:** a, outside git + ledger; keep all; off-machine copy before any verdict | `rubiknetic.g6.ledger` |
| G-19 | edge set | PH-20 | **v2.1:** a, round-2 unchanged | `g6_compile.py:82` |
| G-20 | build offline before sign-off | — | **v2.1:** a (done), confirmed | — |
| G-21 | RL placement | PH-23 | **v2.1:** out of G6 v1 | — |
| G-22 | second verdict | PH-22 | **v2.1:** **b** (was "not required" in v0) | `g6_combined.py` |
| G-23 | `MAX_STARTS` | PH-25 | **v2.1:** 6 | `g6_integrity.py:101` |
| G-24 | re-run subset (i), k (ii), severity (iii) | PH-26 | **(iii) DECIDED (P-202): INVALID**; one declared re-attempt for pre-listed procedural causes (**P-204 (4)(b)**, D-7); **v2.1:** (i) fixed rule; (ii) 1 per stage; (iv) b, next trial in the stage's ranking (P-215; code built, review pending) | `g6_rerun.py:88-98` ((iii) `"invalid_run"`; (iv) code default RERUN_REQUIRED until reviewed; b = `select_for_rerun`) |
| G-25 | S1 pass line | — | **v2.1:** a, all 10 | `g6_compile.py:94` |
| G-26 | `PATHS_DISAGREE` severity | — | **DECIDED (P-202): c** (geometric case = `STATE_DISCONTINUITY`, follows G-28, but only where the cube_logic replay of the observed moves also sees a discontinuity; a geometric discontinuity the replay does not see is a code fault and makes the run INVALID: strict option, review F4); a cubie / facelet disagreement stays run INVALID (confirmed **P-204 (4)(c)**, D-8) | `g6_integrity.py:114`, `recolour.recolour_record` |
| G-27 | no-record trials in N | — | **v2.1:** a, count as failure | `g6_verdict.py:393-395` |
| G-28 | cube-state discontinuity severity | — | **DECIDED (P-202): c**, solve FAIL + run flagged for review | `g6_integrity.py:116` (`"fail_solve_and_flag"`) |
| G-29 | stage-R futility rule | — | **DECIDED (P-202): b, m = 1**, R only if S gives ≥ 1 PASS; scored lists only (**P-204 (4)(a)**, D-6) | `g6_exec.futility_problems` (scored stage-R start refused otherwise) |
| G-30 | repeat attempts, list pin, attempt registry | — | **DECIDED (P-202): a**, as G4 P-188 D-6 a; exception: the one declared R10 re-attempt (P-204 (4)(b), D-7) | `g6_integrity.py:137` `REPEAT_ATTEMPT_RULE` |
| G-31 | G6 gate text vs recoloured design | — | **DECIDED (P-202): b**, state "not met as written"; amend only if the user later asks | `REPORT_WORDING["gate_status"]` in every verdict |
| G-32 | per-solve wall cap inside a tour (`REAL_EXECUTOR_INTEGRATION.md` PFD-3) | — | **v2.1:** a, flag only, for S2, S3 and block P; waits (S3 wall times): b / c decided before the freeze | flag only: `over_per_solve_wall_cap` (`g6_exec.py:342`) |
| G-33 | pin the G4 freeze for G6 runs (PFD-6; part of the freeze slot) | — | waits (the G4 freeze commit): a, record the freeze commit and refuse a start unless the G4 FROZEN_PATHS equal it | dirty-tree check only (`g6_exec.py:17`) |

PH-21 was reserved for the freeze (hashes, commit): now ⟦FREEZE⟧.

### 9.3 Revision v2.1: effective values of the "answerable now" decisions

Recommended 2026-12-22 in `G6_RECOMMENDATIONS_2026-12-22.md` (options, rationale with evidence, and a ready-to-paste
decision-log row for each); **adopted as decision-log row P-215** on `main` (2026-12-22, under the standing approval
P-214; branch `g6-offline-tools` commit `5275f9b`). Not in force until the freeze. Where §§0-8 show a
⟦G-n v2.1: …⟧ placeholder, this table is its value.

| Item | v2.1 value | Sections |
|---|---|---|
| **U-2** | one declared hold c1 for every solve; seed parity withdrawn; revisit only with a later G4 straddle extension | §3.2 |
| **U-3** | c1 basis; quotation rule: the one-sided 95 % bound first, then both priors' ranges; never a single c1 success figure | §6.4 |
| **U-4** | G6 claim form of §3.5, verbatim; enters `REPORT_WORDING` only after a PR3 pass (W-1) | §3.5 |
| **S1-1** | S1 Part 2 at L_s = 10 | §3.1 |
| **S1-2** | N = 3, fixed, no extension, no outcome-dependent stop | §3.1 |
| **S1-3** | do not continue above an observed per-op failure rate of 4.53 % (3 × 4/265) | §3.1 |
| **PF-1, PF-2** | G-29 kept unchanged (descriptive) | §6.4 |
| **G-1** | a, `REPORT_WORDING` verbatim | §3.5 |
| **G-2** | c, L_s = 10; G6 item 4 from stage R only | §1.2, §3.1 |
| **G-3** | a for every run under this draft; b only via a revision before the freeze | §3.3 |
| **G-4** | as `policy_for_stage`; accept a verified 21; one solver run per draw | §3.1, §3.3 |
| **G-5** | a; no threshold, no planned rate claim; N_S / N_R wait for the block cap | §1.1, §5.4, §6 |
| **G-6** | G6 rule table primary, G4 table secondary, `carry_drop`; no new label | §5.3 |
| **G-7** | 52000-52999, draw = seed + 700000 + 1000 r; sub-blocks as §3.4; first runs (iii); S2 exception (G-13); P-215 (D53 patch 0004 applied: 52000-52099 registered, status reserved) | §3.3, §3.4, §4 |
| **G-8** | r + 1; `MAX_R = 5`; stop above 5 %; harness exception not a skip | §3.3 |
| **G-10** | c = 1 for every run; no C13 probe | §6.3 |
| **G-11 (S1, S2-S3)** | 9 CPU-h; 60 machine-h; runner self-stop | §6.3 |
| **G-12** | a, after the P-201 (3) / P-212 (6) queue, with an approval row | §10 |
| **G-13** | `seq_tour.py` command line before Part 2; one spent dev seed from 28100-28150 | §3.4, §4 |
| **G-14** | yes, labelled "G6 preparation" | §1.2 |
| **G-15** | a, block P before the registered block | §3.4, §4 |
| **G-16** | a, no in-tour checkpoint; reconsider at ≥ 1 interruption per 10 solves | §7.3 |
| **G-17** | a, no replanning beyond the A2/I1 retry | §1.2 |
| **G-18** | a; every array kept; off-machine copy before any verdict; locations in the first block's approval row | §7.8 |
| **G-19** | a, round-2 edge set unchanged | §2 |
| **G-20** | a, offline only, confirmed | — |
| **G-21** | not in G6 v1 | §1.2 |
| **G-22** | b, the combined verdict | §7.5 |
| **G-23** | 6 | §7.3 |
| **G-24 (i), (ii), (iv)** | fixed rule; k = 1 per stage; (iv) b, next-ranked trial; P-215 (code built as `select_for_rerun`; the default stays RERUN_REQUIRED until reviewed before the freeze) | §5.4, §7.6 |
| **G-25** | a, all 10 | §3.3 |
| **G-27** | a, count as failure | §5.4 |
| **G-32** | a, flag only for S2, S3 and block P | §6.3 |

Still open (register §2, unchanged by v2.1): U-5, G-9, G-33, the G-11 memory gate and block cap, the G-32 b / c
choice, N_S / N_R, W-1..W-3, the S1 approval row.

## 10. To be finished before a freeze

1. PR3 passes 10/10 and G4 is signed off with the scope phrase (P-211 (b), P-212 (6)); if PR3 fails, this draft stops
   here (P-210 (2)). PR2 report (done, P-207); C6 / C7 routes (§2.2); the G4 freeze commit pinned for G6 starts
   (⟦G-33: a⟧).
2. S1 compile (launcher prepared, never run); S1 reading ⟦G-25⟧.
3. S2, S3a / S3b first solves; block P.
4. C13 probe if c > 1.
5. The real adapter `SeqTourG6Executor` run for the first time; record sizes and peak RSS measured; the first real
   R10 re-run of a preparation solve (does a full solve re-run bitwise? §7.6 `ASSUMPTION`).
6. Registered plans compiled and hashed; `seed_audit.py check` re-run; registry snapshot; R14 exemption.
7. `g6_compile.py`, `s1_compile.sh`, `run_logged.sh` added to the pinned list (§2.1).
8. All placeholders decided; reviews until "ACCEPTABLE AS IS"; DECISION_LOG row; freeze commit.
9. **Waiting on the G4 freeze (V2-3; `PROPOSAL`):** the G4 scope phrase added to `REPORT_WORDING` and carried in
   every primary and combined verdict (as `gate_status` is), with tests and the regenerated synthetic dry verdict;
   the §8 threshold table copied from the signed-off G4 pre-registration; the freeze commit recorded for ⟦G-33⟧;
   the PR3 exposure and peak RSS read from the PR3 report (`pr3_pilot_final`) to replace the §6.4 exposure
   `ASSUMPTION` (282 operations) and to restate the memory gate.

## 11. Gaps and contradictions (carried and new)

1. v0 items 1-6 (v0:476-485) still hold.
2. ~~v0 §7.6 said a re-run mismatch makes the run INVALID (v0:387); the R10 code defaulted to RERUN_REQUIRED~~:
   resolved by ⟦G-24 (iii) DECIDED (P-202): INVALID⟧ (as v0 and G4 P-188 X-2 b).
3. **New:** v0 cited `stage_solve.py:90-96 / 104-106`, README lines 225-230, 453-457 at an older commit; v1 re-cites
   the current lines.
4. ~~The committed synthetic dry-verdict report predates `g6_rerun.py`~~: regenerated in the tenth session and again
   in the thirteenth (now 40 fields compared: + the review-flag field; its `unresolved` text names `g6_rerun.py`).
5. **New (tenth session):** the independent review of this draft (`REVIEW_DRAFT_v1_INDEPENDENT.md`): 3 High, 6
   Medium, 5 Low; fixed in code or turned into decisions G-24 (iv), G-26, G-28, G-29, G-30, G-31 (its §5); G-24
   (iii), G-26, G-28, G-29, G-30 and G-31 decided by P-202 (thirteenth session).
6. **New (v2):** v1 §3.2 and §5.4 still state the seed-parity hold (`v1:188-189`) while the code now declares c1;
   v1 is frozen as a file and superseded by this draft, so the difference is recorded here, not edited. Historical
   inputs keep parity on purpose (`OPTION_B_PATCHES/README.md` §2: S0's trial list, the D10 fake-executor replays,
   the stored adapter-contract wording).
7. **New (v2):** until the G4 freeze commit rewrites `PREREG_REV3_CANDIDATE.md` (P-211 (e)), the G4 pre-registration
   text still says "both holds" while G4's scoring code is c1-only; G6 cites P-211, not that text.

## 12. Limitations (to be stated with any G6 result)

As v0:492-500, plus: **this design does not meet the G6 gate as written** — item 2 ("observes") is not met and the
Pass line is met only as "colour-solved (recoloured start)" (⟦G-31 DECIDED (P-202): b⟧); a cube-state discontinuity
is scored as a failed solve, so a hidden state edit that leaves one is also only a failed solve, never a success
(⟦G-28 DECIDED (P-202): c⟧); the R10 check covers a small subset (1 per stage) and assumes bitwise
determinism over a full solve; the re-scorer is code-independent but not author-independent, and does not re-score `8 thresholds`, `5.1 hidden-reset`, `5.3 handoff-pose`, per-op
attribution, the skipped-draw rule or hashes (§7.5). **G4 scope (v2):** every solve uses c1 (one-layer) receives;
nothing is shown for two-layer (straddle) receives; the executor's c1 restriction was chosen after PR2 had been
inspected by hold (post hoc, disclosed in P-211 (d)); the reliability basis (§6.4) is 5 PR2 c1 tours with no failure,
so every projection is a range set largely by the prior or by the interval end, not an estimate.
**Run bookkeeping (V2.1-13):** every check of a run folder and of the R10 re-run rests on files the analyst controls;
the attempt registry (hash-chained, with a heads file, now also logging every record) catches any change to one file
that the other does not repeat, but cutting back or rewriting the registry and its heads file together cannot be
detected from the files alone, under either R10 rule (`g6_integrity.LIMIT`). `PROPOSAL`, not built: the simplest
external anchor is to commit (and push) the registry's head SHA-256 at each start and end of a run and of the R10
re-run, so a later rewrite disagrees with the published history. A second narrow window: a record whose crash came
after its LEDGER line and before its registry line is logged only at the next start; deleted consistently inside that
window it leaves no registry trace.

## 13. Code anchors checked by test

`test_d49_prereg_draft.py` checks that each `file:line` below still holds its token (the D49 code citations of this
draft): `g6_exec.py:91` G6_FROZEN; `g6_exec.py:92` REAL_EXECUTION_ENABLED; `g6_exec.py:97` RETRY_MAX_TOUR_IN_FORCE;
`g6_exec.py:105` RUN_STOP_REASONS; `g6_exec.py:106` UNRESOLVED_R10; `g6_integrity.py:101` MAX_STARTS;
`g6_integrity.py:104` CODE_FILES; `g6_integrity.py:109` G6_BLOCK_BOUND; `g6_integrity.py:121` DECLARED_HOLD;
`g6_runner.py:51` DECLARED_HOLD; `g6_exec.py:790` G4_RESERVED_SEEDS; `g6_integrity.py:114` PATHS_DISAGREE_RULE;
`g6_integrity.py:116` H3_DISCONTINUITY_RULE; `g6_integrity.py:118` STORED_PASS_RULE; `g6_integrity.py:574`
binding_problems; `g6_integrity.py:677` def integrity; `g6_integrity.py:867` check_reproduced; `g6_verdict.py:184`
hidden_reset; `g6_verdict.py:393` NO_RECORD_RULE; `g6_verdict.py:395` NEVER_STARTED_AT_END_RULE; `g6_verdict.py:431`
C-1; `g6_draws.py:44` SKIP_REASONS; `g6_draws.py:47` MAX_R; `g6_draws.py:48` SKIP_STOP_FRACTION; `g6_draws.py:149`
skipped_draw_problems; `g6_compile.py:94` S1_PASS_RULE; `g6_runner.py:63` MEM_FLOOR_GB; `g6_rescore.py:89`
OUT_OF_SCOPE; `g6_rescore.py:1118` def compare; `g6_reasons.py:34` RULES; `g6_rerun.py:89` RERUN_SUBSET_RULE;
`g6_rerun.py:90` RERUN_SEED; `g6_rerun.py:91` RERUN_K_PER_STAGE; `g6_rerun.py:93` MISSING_ORIGINAL_RULE;
`g6_rerun.py:97` RERUN_MISMATCH_RULE; `g6_rerun.py:98` TOLERANCES.
