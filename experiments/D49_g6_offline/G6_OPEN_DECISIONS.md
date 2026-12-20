# G6 open decisions register (2026-12-20; DRAFT; nothing here is decided)

One list of every G6 decision that is still open: the brief's G-items (`G6_DECISION_BRIEF_DRAFT.md`, G-1..G-33,
condensed in `G6_DECISIONS_SHEET.md`), the open follow-ups of the user decisions P-202, P-204 and P-205, and the new
items raised by the final PR2 numbers (`RELIABILITY_UPDATE_PR2_FINAL.md`, `S1_PILOT_PLAN.md` §7) and the option-B
patch set (`OPTION_B_PATCHES/README.md`). Sorted by **when the answer is first needed**. Every recommendation is a
`PROPOSAL` from the G6 offline work; the user decides. Ids `U-`, `S1-` and `PF-` are local to this register (they are
not brief G-ids). Gate status (`FACT`): G4 **not signed off** (PR2 FAIL 7/10, P-207); G6 NOT STARTED; draft v1 NOT IN
FORCE.

Decided and not repeated below (`FACT`, DECISION_LOG on `main`): G-24 (iii), G-26 c, G-28 c, G-29 b (m = 1), G-30 a,
G-31 b (P-202); their clarifications P-204 (4)(a)-(c) (applied in code); P-205 (1) in-house two-phase solver (the
"solver" half of G-3); P-205 (2) G6 starts with short random-walk scrambles solved at target = scramble length (the
stage list itself stays open as G-2).

## 0. Now: the G4 scope decision and what G6 needs alongside it

| # | Decision | Options | Recommendation (`PROPOSAL`) | Why it is needed now |
|---|---|---|---|---|
| U-1 **[G4]** | G4 scope after PR2 (the user's pending decision; brief `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md` on `g4-pr2-rca`) | A fix + new pilot; B c1-only; E revised check in a new pre-registration; D stop | G6 has no planning preference between A and B (`C1_ONLY_PLANNING_STUDY.md`: c1-only removes 0 of 17 edges, 110/110 solutions plannable unchanged). Whatever is chosen, state in the decision row which hold rule G6 inherits (U-2) and which rate G6 may quote (U-3). Under D, G6 stays offline (no solve can run under draft v1). | every later G6 step depends on it |
| U-2 | G6 hold rule under the chosen scope | keep seed parity (A, E); one declared hold c1 (B) | if B: apply `OPTION_B_PATCHES` (0001-0005) only after the B decision row exists, citing it in draft v1 §3.2 (`⟦P-NNN⟧`); if A or E: keep seed parity unless the fix changes the hold set | the runner, integrity check, trial-list builder and draft v1 §3.2 all hard-code the rule |
| U-3 | Which per-op rate G6 documents quote as the planning basis | PR2 any-failure 1.51 %; pooled 2.62 %; c1 one-sided upper 2.10 % (B); tour-ending 0.38 % (E); the option-A pilot's own rate | quote PR2 1.51 % with its interval as the point, and the option's own figure beside it, always labelled projection (`INFERENCE`, independence `ASSUMPTION`) | S1 plan §6 / §7, draft v1 §6 and any report use it |
| P-204 (1) **[G4]** | E4A / E7A in the G4 freeze set | in / out | decided with U-1 as P-204 (1) says; G6 needs only that the resulting freeze commit is recorded (G-33) | the freeze commit is what G6 pins |

## 1. Before the S1 compile (Part 1; earliest after G4 sign-off and P-201's queue)

| # | Decision | Options | Recommendation (`PROPOSAL`) |
|---|---|---|---|
| G-12 | When S1 compiles | a) after P-201's queue; b) later | a, with an approval row |
| G-25 | S1 pass / RCA line | a) all 10; b) ≥ 8/10; c) stage-R rule only | a (code today; b only if the user prefers tolerance for a first compile) |
| G-2 | Stages, L_s, "nontrivial" | a) random only; b) short only; c) short then random | c with L_s = 10 for stage S; "nontrivial" is the user's call (S1-1 may pick 8 for the pilot only) |
| G-4 | Solver settings per stage | as `policy_for_stage` | as coded; accept 21 |
| G-19 | Edge set | a) round-2 set; b) D30 edges; c) carry tolerance | a; under option A re-check after the fix (a fix that changes an edge changes every plan) |
| G-20 | Build offline before sign-off | a) yes (done); b) wait | a, confirm |
| G-11 (S1) | S1 compile cap | value | ≤ 9 CPU-h |

## 2. Before Part 2 specs are drawn (needs G-7) and before the first G6 start (needs G4 sign-off)

| # | Decision | Options | Recommendation (`PROPOSAL`) |
|---|---|---|---|
| G-7 | Seed block, draw rule, first-run seeds | 52000-52999, draw = seed + 700000 + 1000 r; first runs (i)-(iv) | as stated; first runs (iii) via `runner_seeds`; then apply D53 patch 0004 (registry rows, still reserved) |
| S1-1 (new) | Scramble length of the first pilot (`S1_PILOT_PLAN.md` §7.2) | L_s = 8 (56.8 % cost-chosen / 55.3 % first at PR2; ≈ 2.5 h quiet per solve) or L_s = 10 (47.9 % / 46.5 %; ≈ 3.3 h quiet) | L_s = 10: the pilot then measures the stage-S length Part 1 compiles and G-2 recommends; the 9-point gain at 8 is far inside both intervals and a pilot of 3 cannot see it |
| S1-2 (new) | Number of Part-2 solves (§7.3) | 3 (as §1); 5; 10 | 3, as planned: P(≥ 1 pass) ≈ 86 % at the PR2 point at L_s = 10, ≈ 13 / 19 h quiet / busy with the R10 re-run; 5 only if the user wants a second likely PASS for the verdict chain (≈ 20 / 29 h) |
| P-205 (3) follow-up | Cost-aware solution choice in plans | first solution (built, tested); cost-chosen (DEVELOPMENT, +1.4-3.5 points) | first solution for S1 and any preparation run; decide G-3's "solution choice" half before the freeze, pre-registering the layer only if it is reviewed and tested by then |
| G-9 **[G4]** | Seed guard C6, retry budget C7 | `runner_seeds` / widen; C7 route | C6 `runner_seeds`; C7 from S2 / S3 counts |
| G-33 **[G4]** | Pin the G4 freeze | a) record and refuse otherwise; b) dirty-tree only | a (D53 tool exists, unwired until `REAL_EXECUTION_ENABLED`) |
| G-32 **[G4]** | Per-solve wall cap inside a tour | a) flag; b) watchdog; c) `seq_tour` limit | a for the first runs |
| G-13 | S2 partial-solve path | command line / runner | command line |
| G-14 | First solves before G5 | yes "G6 preparation" / no | yes |
| G-10 | Parallelism, C13 probe | a) probe; b) c = 1; c) c = 4 | c = 1 for S1-S3; probe only before a block |
| G-11 (S2-S3) | Cap and semantics | values; self-stop / operator | ≤ 60 machine-h; runner self-stop |
| S1-3 (new) | Reference rate of the S1 plan §6 "do not continue" line | 3 × D10 5.17 % (as written); 3 × PR2 1.51 % = 4.5 %; the option-A pilot's rate | restate against the rate chosen in U-3, before the Part-2 approval row |

## 3. Before the freeze of the G6 pre-registration

| # | Decision | Options | Recommendation (`PROPOSAL`) |
|---|---|---|---|
| G-1 | Recolouring and wording | a / b / c | a, `REPORT_WORDING` verbatim |
| G-3 (solution choice) | Shortest-first vs re-ranked | a) first; b) cost-aware (P-205 (3)) | a unless the layer is reviewed in time (see P-205 (3) above) |
| G-5 | Result shape, N | a) ≥ 1 solve + k/N, exact CI; b) 0 failures; c) threshold | a; N from the cap. At PR2 rates 14/14 clean solves (the shortest "≥ 80 %" run) has chance 3 × 10⁻⁵ at L_s = 10, so no rate claim should be planned |
| G-6 | Failure-reason rule | G4 / G6 table / new | G6 table primary, `carry_drop` |
| G-8 | Compile fallback, stop | r + 1; r ≤ 5; 5 % | as coded |
| G-11 (block) | Block cap, watchdog | after S3 | set from S3 wall times |
| G-15 | Multi-solve pilot before the block | a / b | a |
| G-18 | Storage | a / b | a + off-machine copy |
| G-22 | Second verdict | a / b | b (combined; code-independent, not author-independent) |
| G-23 | `MAX_STARTS` | 6 / other | 6 |
| G-24 (i), (ii), (iv) | R10 subset rule, k, no-record case | fixed rule / hand list; k; next-ranked | fixed rule; k = 1 per stage; (iv) next trial in the stage's ranking |
| G-27 | Begun trials without a record | a) failures; b) exclude | a |
| PF-1 (new, descriptive) | G-29 m = 1 at PR2 rates (`S1_PILOT_PLAN.md` §7.4) | keep (decided); revisit | keep: decided by P-202. Record in draft v1 that at the PR2 rate the rule stops stage R with < 0.1 % chance at N_S ≥ 10, i.e. it guards against a broken executor only |

## 4. Later (only when evidence arrives)

| # | Decision | Recommendation (`PROPOSAL`) |
|---|---|---|
| G-16 | In-tour checkpoint (C9) | a, not now; reconsider at ≥ 1 interruption per 10 solves |
| G-17 | Recovery / replanning | a, none beyond the A2 / I1 retry |
| G-21 | RL placement | not a G6-v1 decision |

## 5. Top of the queue (`INFERENCE`)

1. U-1 (with U-2, U-3 and P-204 (1) in the same row): nothing in G6 can run before it.
2. G-12, G-25 and the S1 approval row (Part 1 can follow G4 sign-off directly).
3. G-7 with S1-1, S1-2 and the P-205 (3) follow-up: they fix the Part-2 specs, which stay undrawn until then.
4. G-9, G-33, G-32 at G4 sign-off; then G-13, G-14, G-10, G-11 for Part 2.
