# G6 decisions sheet (2026-12-19; DRAFT; six design rules decided by P-202, three clarifications by P-204, the rest open)

Condensed from `G6_DECISION_BRIEF_DRAFT.md` (the single list, G-1..G-33; details, sources and id map there). Sorted by
**when** the answer is first needed. Options are one line each; the recommendation is the brief's (`PROPOSAL`);
"code today" is what the D49 code does at HEAD until you decide (`FACT`, checked by `test_d49_docs_consistency.py`).
**[G4]** = the decision also touches G4 (a G4-frozen file, the G4 freeze, or a G4 precedent / shared gate text).
Gate status (`FACT`): G4 authorised for design and unscored pilots, **not signed off**; G6 NOT STARTED; PR2 running.

**Decided by the user on 2026-12-19 (P-202, `main` commit 085334c; for the pre-registration draft, not in force):**
G-28 / G-26 c (a state discontinuity fails that solve and flags the run; only positive audit evidence voids a run),
G-31 b (**recoloured simulator-truth solves do NOT meet the G6 gate as written**; amended only if you later ask),
G-30 a (every attempt declared and reported, never best-of), G-29 b with m = 1 (stage R only if stage S has ≥ 1 pass;
the runner refuses a scored stage-R start otherwise), G-24 (iii) INVALID (a non-identical re-run voids the run). The
rows below say **DECIDED** for these; the code column shows the decided behaviour.

## P-202 clarifications: DECIDED by P-204 (4) (2026-12-19, `main` commit 3b9dfaf; draft, not in force)

Asked in the fourteenth session (brief §8.1); the user approved every recommendation ("all approved"). Applied in the
sixteenth session (README §27). Labels: `FACT` for the code column.

| Id | Question | Decided (P-204 (4)) | Code now |
|---|---|---|---|
| P202-Q1 (G-29) | Does the futility rule bind preparation runs? | (a) **scored lists only**: preparation runs may measure stage R | unchanged: `g6_exec.FUTILITY_MODES` = scored only; a test starts a preparation stage-R list without a stage-S pass and refuses the same list as scored |
| P202-Q2 (G-24 (iii) + G-30) | A re-run folder failing its own check was unrecoverable | (b) **one declared re-attempt** of the R10 re-run, only for the pre-listed procedural causes `stray_or_partial_file`, `wrong_launch_argument`, `host_interruption_before_first_record` (`g6_rerun.RERUN_REATTEMPT_CAUSES`), refused if any record, array or leftover of the first re-run ever differed in a comparison (recorded in the registry before any re-attempt) or any selected trial began there without a record compared equal (registry R10 evidence, review F1); declared in the anchored attempt registry before it starts; both attempts reported in every R10 comparison and every combined verdict given a re-run folder; a second re-attempt refused; a real difference still INVALID | `g6_rerun.run_reattempt`, `g6_rerun.reattempt_problems`, `g6_integrity.REATTEMPT_KIND`, `REATTEMPT_MAX = 1`; 12 tests + 10 review-fix tests in `probes/` |
| P202-Q3 (G-26) | Keep INVALID for a real cubie / facelet disagreement? | (c) **keep INVALID** (a code fault, not a physical event) | unchanged: `PATHS_DISAGREE_RULE = "invalid_run"`; `STATE_DISCONTINUITY` → solve FAIL + flag |

## A. Before the S1 compile (earliest: after P-201's queue; one MuJoCo job at a time)

| G | Question | Options | Recommendation | Code today |
|---|---|---|---|---|
| G-12 | When does S1 compile | a) after P-201's queue, 10 S0 plans; b) later | a, with an approval row | `s1_compile.sh` refuses without a G6 approval row, before `PILOT_DONE`, while a G4 job runs, on a dirty tree |
| G-25 | S1 pass / RCA line | a) all 10 pass; b) ≥ 8/10; c) stage-R rule only | a or b (your call) | `S1_PASS_RULE = "all"` (a) |
| G-2 | Stages | a) random state only; b) short only; c) short (L_s = 10) first, then random | c ("nontrivial" is your call) | the S0 specs are stage S, L_s = 10 |
| G-4 | Solver settings per stage | target / ladder / accept 21 / minimise | S: target = L_s; R: 20, 30/60/120 s, accept 21; one solver run per draw | `policy_for_stage` as recommended |
| G-19 | Edge set | a) G4 round-2 set; b) D30 edges after sign-off; c) carry tolerance 1e-4 | a | `G4_R2` (k 8, ranks 5/6/8 out, 10 mm gate) |
| G-20 | Build offline before G4 sign-off | a) yes (done); b) wait | a (confirm) | D49 exists |
| G-11 (S1 part) | S1 cap | value | ≤ 9 CPU-h (10 plans ≈ 3.2-4.3 CPU-h) | none for S1 (the launcher has no cap) |

## B. Before the first G6 start (S2 partial solve; needs G4 sign-off)

| G | Question | Options | Recommendation | Code today |
|---|---|---|---|---|
| G-9 **[G4]** | Seed guard (C6), retry budget (C7) | C6: reuse `runner_seeds` / widen `SEEDS_OK`; C7: edit `RETRY_MAX_TOUR` in `seq_tour.py` + `criteria.py` / own G6 check | C6 `runner_seeds` (no edit); C7 your route, ≈ 10 per solve, from S2/S3 counts | both seed guards supported; `RETRY_MAX_TOUR_IN_FORCE = 3` enforced |
| G-33 **[G4]** | Pin the G4 freeze for G6 runs | a) record the freeze commit, refuse unless G4 FROZEN_PATHS equal it, re-run the contract test; b) dirty-tree check only | a | b (dirty-tree check) |
| G-32 **[G4]** | Per-solve wall cap inside a tour | a) flag only; b) runner watchdog (no record, G-27); c) `seq_tour` time limit (G4 frozen-file change) | a for the first runs; b / c before the freeze | a: `over_per_solve_wall_cap` flag |
| G-7 | Seed block + first-run seeds | block 52000-52999, draw = seed + 700000 + 1000 r; first runs (ii)-(iv) ((i) 28163-28199 withdrawn: G6 uses none of 28151-28199, reserved for G4 PR2/PR3 and the G4 reserve) | block as stated; first runs (iii) 52000-52099 via `runner_seeds` after sign-off, else (ii) | nothing registered |
| G-13 | S2 partial-solve path | `seq_tour.py` command line (dev seed, `--stop-after`) / G6 runner | command line | the runner cannot stop early |
| G-14 | First solves before G5 | yes, labelled "G6 preparation" / no | yes | — |
| G-10 | Parallelism, C13 probe | a) one machine-day probe at c = 1/2/4; b) c = 1, no probe; c) c = 4 untested | a, c = 1 until it reports | `c13_probe.sh` prepared, never run |
| G-11 (S3 part) | S2-S3 cap; cap semantics | values; self-stop vs operator stop | ≤ 60 machine-h; runner self-stop | self-stop before a trial that would cross `compute_cap_h` |

## C. Before the freeze of the G6 pre-registration

| G | Question | Options | Recommendation | Code today |
|---|---|---|---|---|
| G-31 **[G4]** | Does a recoloured, simulator-truth G6 meet the G6 gate text | a) amend VALIDATION_PLAN for v1; b) state "not met as written" | **DECIDED (P-202): b** — it does NOT meet the gate as written; a only if you later ask | every verdict carries `REPORT_WORDING["gate_status"]` |
| G-28 **[G4]** | Cube-state discontinuity (unobserved slip) | a) run INVALID; b) solve FAIL (as G4 §5.2); c) solve FAIL + report-only flag | **DECIDED (P-202): c** | `H3_DISCONTINUITY_RULE = "fail_solve_and_flag"` (c; both scorers) |
| G-1 | Recolouring and report wording | a) recolouring; b) physical scramble; c) robots scramble first | a, wording of `REPORT_WORDING` | a implemented |
| G-3 | Solver, solution choice | in-house / cost-aware; a) shortest; b) re-rank | in-house, a | in-house two-phase, first solution meeting the target |
| G-5 | Result shape | a) ≥ 1 solve + k/N per stage, exact CI; b) 0 failures; c) rate threshold | a | k/N per stage, never pooled |
| G-6 | Failure-reason rule | G4 table / G6 rule table / new label | G6 table primary, G4 secondary, `carry_drop` | `g6_reasons.RULES` (M0-M8) |
| G-8 | Compile-failure fallback | r + 1 / next alternative | r + 1; r ≤ 5; stop at 5 % | `MAX_R = 5`, `SKIP_STOP_FRACTION = 0.05`; harness exception not a skip |
| G-11 (block) | Block cap, watchdog | from N and c after S3 | set after S3 | — |
| G-15 | Gate the block on a multi-solve pilot | a) 3-5-solve pilot first; b) straight after S3 | a | — |
| G-18 | Storage of arrays | a) outside git + SHA-256 ledger; b) commit all / LFS | a + off-machine copy | `rubiknetic.g6.ledger` |
| G-22 | Second verdict | a) primary only; b) combined with the re-scorer | b (code-independent, not author-independent) | `g6_combined` built |
| G-23 | `MAX_STARTS` | 6 as G4 / other | 6 | `MAX_STARTS = 6` |
| G-24 | R10 re-run subset | (i) rule; (ii) k; (iii) severity; (iv) no-record case | **(iii) DECIDED (P-202): INVALID**; with G-30: one declared re-attempt for pre-listed procedural causes only (**P-204 (4)(b)**); open: fixed rule; 1 per stage; next-ranked trial | `RERUN_K_PER_STAGE = 1`, `RERUN_MISMATCH_RULE = "invalid_run"`, `NO_RECORD_RERUN_RULE = "rerun_required"`, `g6_rerun.RERUN_REATTEMPT_CAUSES` |
| G-26 | `PATHS_DISAGREE` severity | a) solve FAIL; b) run INVALID; c) geometric case follows G-28 | **DECIDED (P-202): c** (b kept for a cubie / facelet disagreement: confirmed **P-204 (4)(c)**) | `PATHS_DISAGREE_RULE = "invalid_run"`; geometric case = status `STATE_DISCONTINUITY` |
| G-27 | Begun trials without a record | a) failures in k/N; b) exclude | a | `NO_RECORD_RULE = "count_as_failure"`, `NEVER_STARTED_AT_END_RULE = "count_as_failure"` |
| G-29 | Futility rule for stage R | a) none; b) R only if S has ≥ m passes; c) size N_R from expected k | **DECIDED (P-202): b, m = 1**; scored lists only (**P-204 (4)(a)**) | `FUTILITY_MIN_STAGE_S_PASSES = 1`; `g6_exec.futility_problems` refuses a scored stage-R start; preparation lists not bound |
| G-30 | Repeat attempts over one list | a) as G4 P-188 D-6 a; b) repeats of smoke lists allowed; c) one technical re-attempt | **DECIDED (P-202): a**; exception: one declared R10 re-attempt (**P-204 (4)(b)**, see above) | `REPEAT_ATTEMPT_RULE = "invalid_repeat"`, `SCORED_REPEAT_START_RULE = "refuse"`; `g6_integrity.REATTEMPT_KIND` line accepted only by the R10 comparison |

## D. Later / at report time (only when evidence arrives)

| G | Question | Options | Recommendation | Code today |
|---|---|---|---|---|
| G-16 | In-tour checkpoint (C9) | a) not now, count interruptions; b) build (touches a G4-frozen controller) | a; reconsider at ≥ 1 interruption per 10 solves | none (trial granularity) |
| G-17 | Recovery / replan | a) none beyond A2/I1 retry; b) replan (needs G5) | a | none |
| G-21 | RL placement | after the classical baseline / "RL neutral for v1" | not a G6-v1 decision | — |

At report time nothing new is decided: every report applies G-1's wording, G-31's statement (decided, P-202) and
G-5's shape as fixed before the freeze.

**First needed** (`INFERENCE`): G-12 and G-25 (with the S1 approval row), then G-9 and G-33 at G4 sign-off, then G-7's
first-run seeds and G-13 for S2. G-2 / G-4 / G-19 are already embodied in the S0 specs S1 would compile.
