# G6 open decisions register (revised 2026-12-22; DRAFT; nothing here is decided by this file)

One list of every G6 decision that is still open: the brief's G-items (`G6_DECISION_BRIEF_DRAFT.md`, G-1..G-33,
condensed in `G6_DECISIONS_SHEET.md`), the open follow-ups of the user decisions P-202, P-204 and P-205, the items
raised by the final PR2 numbers, and (new) the consequences of the G4 round-3 decisions P-209..P-212. **Split by what
the answer waits for:** §1 can be answered now (no PR3 result needed); §2 waits on PR3 or the G4 freeze. Every
recommendation is a `PROPOSAL` from the G6 offline work; the user decides. Ids `U-`, `S1-`, `PF-`, `W-` are local to
this register (not brief G-ids). Gate status (`FACT`): G4 **not signed off**; PR2 FAIL 7/10 (P-207); PR3 (c1 receives
only, seeds 28163-28172, 10/10 rule) approved and being prepared (P-209..P-212); G6 NOT STARTED; drafts v1 and v2 NOT
IN FORCE (v2 = `PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md`, the working draft since 2026-12-22).

Decided and not repeated below (`FACT`, DECISION_LOG on `main`): G-24 (iii), G-26 c, G-28 c, G-29 b (m = 1), G-30 a,
G-31 b (P-202); their clarifications P-204 (4)(a)-(c) (applied in code); P-205 (1) in-house two-phase solver (the
"solver" half of G-3); P-205 (2) G6 starts with short random-walk scrambles solved at target = scramble length (the
stage list itself stays open as G-2).

## 0. Answered since the 2026-12-20 register (`FACT`)

| # (old register) | Was | Answer |
|---|---|---|
| U-1 **[G4]** | G4 scope after PR2 | Option B: round 3 with c1 receives only, PR2's controller unchanged, 10 tours on 28163-28172, 10/10 rule, post hoc disclosed, G4 claim narrowed to "(c1 one-layer receives only, narrowed after PR2)" (P-208 (2), P-209..P-212). A fix for straddle continues on development seeds as a possible later extension (P-208 (3)). If PR3 fails, no fourth round; the scope returns to the user (P-210 (2)) |
| P-204 (1) **[G4]** | E4A / E7A in the G4 freeze set | in (P-209, P-212 (6), user Q2 = yes) |
| U-2, code part | which hold rule the G6 code enforces | follows P-211 (a): option-B patches 0001-0003 and 0005 applied on `g6-offline-tools` on 2026-12-22; 0004 superseded by draft v2 §3.2 (`OPTION_B_PATCHES/README.md`). The user's confirmation of the G6 rule is U-2 below |

## 1. Answerable now (no PR3 result needed)

**Update 2026-12-22 (twenty-second session):** every item of this section has one recommendation, with evidence and
a ready-to-paste decision-log row, in `G6_RECOMMENDATIONS_2026-12-22.md`; under the standing approval P-214 (`main`)
they count as approved unless the user objects, and the coordinator records the rows. They are applied in draft v2
revision v2.1 (§9.3). Where a recommendation there differs from the column below, it supersedes it: G-2 (item 4 from
stage R only), G-10 (c = 1, no probe), G-13 (S2 on a spent dev seed), S1-3 (b, 4.53 %), U-3 (quotation rule). The
tables below are kept as written.

Each of these is independent of whether PR3 passes: if PR3 fails, G6 does not run at all, so an answer given now is
simply not used; if it passes, it is needed before the first G6 step it names.

### 1.1 Consequences of P-211 for G6 (new or restated)

| # | Decision | Options | Recommendation (`PROPOSAL`) |
|---|---|---|---|
| U-2 | G6 hold rule | a) one declared hold c1 (as the code now does; draft v2 §3.2); b) back to seed parity | a: it is the only hold G4 will cover (P-211); b would put straddle receives into G6 that the G4 claim excludes. Revisit only if a later G4 extension covers straddle (P-208 (3)) |
| U-3 | Which per-op rate G6 documents quote | a) the c1 ranges of draft v2 §6.4 (0/141: frequentist ends and Bayesian ranges under two priors), all-hold PR2 1.51 % as cross-check; b) PR2 all-hold 1.51 % as the point (the 2026-12-20 proposal) | a: it is the data for the controller G6 would run; never quote a single c1 success figure, always the range, labelled projection (`INFERENCE`, independence `ASSUMPTION`) |
| U-4 | G6 claim wording with the G4 scope | a) the draft v2 §3.5 form: "executed by the G4 controller signed off for one-layer receives (c1 one-layer receives only, narrowed after PR2)" beside the recolouring wording; b) another form | a; the text enters `REPORT_WORDING` and the verdicts only after PR3 passes (W-1) |
| S1-1 | Scramble length of the first pilot | L_s = 8 or 10 | **L_s = 10.** Under the c1 basis, P(≥ 1 PASS in 3) is 94.4 % (L_s = 10) vs 96.6 % (L_s = 8), uniform prior (97.9 / 98.7 % Jeffreys); 3 solves cannot tell them apart, and 10 is the stage-S length Part 1 compiles (draft v2 §3.1, §6.4) |
| S1-2 | Number of Part-2 pilot solves | 3; 5; 10 | **3**, as planned: expected passes 2.21 (uniform prior) to 2.58 (Jeffreys) at L_s = 10; P(0 PASS) 5.6 % / 2.1 %; machine time ≈ 13 / 19 h quiet / busy with the R10 re-run (`S1_PILOT_PLAN.md` §7.3) |
| S1-3 | Reference of the S1 plan §6 "do not continue" line | a) 3 × D10 5.17 % (as written); b) 3 × PR2 all-hold 1.51 % = 4.5 %; c) data incompatible with the c1 basis: the observed rate's exact one-sided 95 % lower bound above 2.10 % | b (simple, non-zero reference); c is the stricter c1-specific form. Not a. Restate before the Part-2 approval row |
| PF-2 (new, descriptive) | G-29 (m = 1) under the c1 basis | keep (decided) | keep: P(stage S of 10 gives 0 PASS at L_s = 10) is 0.4 % (uniform prior) now and < 0.1 % after a PR3 pass; it guards against a broken executor only. Recorded in draft v2 §6.4 |

### 1.2 Brief G-items that do not depend on PR3

| # | Decision | Options | Recommendation (`PROPOSAL`) |
|---|---|---|---|
| G-1 | Recolouring and wording | a / b / c | a, `REPORT_WORDING` verbatim (plus the G4 scope phrase, U-4 / W-1) |
| G-2 | Stages, L_s, "nontrivial" | a) random only; b) short only; c) short then random | c with L_s = 10 for stage S; "nontrivial" is the user's call |
| G-3 (solution choice) | Shortest-first vs re-ranked | a) first; b) cost-aware (P-205 (3)) | a for S1 and preparation runs; b only if reviewed and tested before the freeze (+1.4-3.5 points at PR2 rates, `COST_AWARE_SOLVE_STUDY.md`) |
| G-4 | Solver settings per stage | as `policy_for_stage` | as coded; accept 21 |
| G-5 | Result shape, N | a) ≥ 1 solve + k/N, exact CI; b) 0 failures; c) threshold | a; N from the cap. A 14/14 clean run has a 9-53 % chance by stage, prior and PR3 (v2 §6.4): no rate claim should be planned |
| G-6 | Failure-reason rule | G4 / G6 table / new | G6 table primary, `carry_drop` |
| G-7 | Seed block, draw rule, first-run seeds | 52000-52999, draw = seed + 700000 + 1000 r; first runs (i)-(iv) | as stated (disjoint from 28151-28199, P-212 (1)); first runs (iii) via `runner_seeds`; then D53 patch 0004 (registry rows) |
| G-8 | Compile fallback, stop | r + 1; r ≤ 5; 5 % | as coded |
| G-10 | Parallelism, C13 probe | a) probe; b) c = 1; c) c = 4 | c = 1 for S1-S3; probe only before a block |
| G-11 (S1, S2-S3) | Caps and semantics | values; self-stop / operator | S1 compile ≤ 9 CPU-h; S2-S3 ≤ 60 machine-h; runner self-stop |
| G-12 | When S1 compiles | a) after P-201's queue (now: the P-201 (3) order with "PR2" read as "PR3", P-212 (6)); b) later | a, with an approval row; the decision can be taken now, the compile itself waits for the queue (§2) |
| G-13 | S2 partial-solve path | command line / runner | command line |
| G-14 | First solves before G5 | yes "G6 preparation" / no | yes |
| G-15 | Multi-solve pilot before the block | a / b | a |
| G-16 | In-tour checkpoint (C9) | a, not now | a; reconsider at ≥ 1 interruption per 10 solves |
| G-17 | Recovery / replanning | a, none beyond the A2 / I1 retry | a |
| G-18 | Storage | a / b | a + off-machine copy |
| G-19 | Edge set | a) round-2 set; b) D30 edges; c) carry tolerance | a: under option B the controller is unchanged and c1-only removes 0 of 17 edges (`C1_ONLY_PLANNING_STUDY.md`); revisit only with a later straddle fix (P-208 (3)) |
| G-20 | Build offline before sign-off | a) yes (done); b) wait | a, confirm |
| G-21 | RL placement | — | not a G6-v1 decision |
| G-22 | Second verdict | a / b | b (combined; code-independent, not author-independent) |
| G-23 | `MAX_STARTS` | 6 / other | 6 |
| G-24 (i), (ii), (iv) | R10 subset rule, k, no-record case | fixed rule / hand list; k; next-ranked | fixed rule; k = 1 per stage; (iv) next trial in the stage's ranking |
| G-25 | S1 pass / RCA line | a) all 10; b) ≥ 8/10; c) stage-R rule only | a |
| G-27 | Begun trials without a record | a) failures; b) exclude | a |
| G-32 **[G4]** | Per-solve wall cap inside a tour | a) flag; b) watchdog; c) `seq_tour` limit | a for the first runs; b / c before the freeze from S3 wall times |
| PF-1 (descriptive) | G-29 m = 1 at PR2 rates | keep (decided) | keep (P-202); see PF-2 for the c1 basis |

## 2. Waiting on PR3 or the G4 freeze

| # | Decision / item | Waits for | Recommendation (`PROPOSAL`) |
|---|---|---|---|
| U-5 (new) | What G6 does if PR3 fails or ends INCOMPLETE | PR3's result; then the user's G4 scope decision (P-210 (2)) | nothing to propose before it: G6 has no executor of record and drafts v1 / v2 cannot run; offline tooling continues |
| G-9 **[G4]** | Seed guard C6, retry budget C7 | G4 sign-off | C6 `runner_seeds`; C7 from S2 / S3 counts |
| G-33 **[G4]** | Pin the G4 freeze | the freeze commit (P-212 (6)) | a: record it and refuse otherwise (D53 tool exists, unwired until `REAL_EXECUTION_ENABLED`) |
| G-11 (memory gate) | `min_free_mem_gb` for G6 | PR3 peak RSS (G4 re-derives its own from max(PR2, PR3), P-212 (5)) and block P | set after block P from measured solve RSS; until then the per-trial rule of `g6_exec.memory_threshold_gb` |
| G-11 (block) | Block cap, watchdog | S3 wall times (after G4 sign-off) | set from S3 |
| W-1 (new) | G4 scope phrase in `REPORT_WORDING` and every verdict | PR3 pass + U-4 | add with tests and the regenerated synthetic dry verdict (draft v2 §10 item 9) |
| W-2 (new) | §8 threshold table of the G6 draft | the signed-off G4 pre-registration (`PREREG_REV3_CANDIDATE.md` rewritten in the freeze commit, P-211 (e)) | copy verbatim at the G6 freeze |
| W-3 (new) | Replace the PR3 exposure `ASSUMPTION` (282 ops) in draft v2 §6.4 | `pr3_pilot_final` (P-212 (5)) | re-run `reliability_c1.py` with PR3's operation count |
| S1 approval row | Running S1 (Part 1 compile, Part 2 pilot) | G4 sign-off and the P-201 (3) / P-212 (6) queue | Part 1 directly after sign-off; Part 2 after G-7, S1-1, S1-2 |

## 3. Top of the queue (`INFERENCE`)

1. While PR3 runs: U-2, U-3, U-4 (one row could settle all three), then S1-1, S1-2, S1-3 and G-7; with G-12 and
   G-25 they complete the S1 approval row except for its timing.
2. At PR3's result: U-5 if it fails; otherwise W-3, then G-9, G-33 and W-1 with the G4 freeze.
3. Before Part 2: G-13, G-14, G-10, G-11; before the G6 freeze: the rest of §1.2 and W-2.
