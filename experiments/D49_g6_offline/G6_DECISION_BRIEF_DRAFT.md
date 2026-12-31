# G6 decision brief (DRAFT; UNSCORED; NOT IN FORCE)

**Status: DRAFT for the user. Six G6 design rules are DECIDED by the user (P-202, 2026-12-19; `main` commit 085334c):
G-24 (iii), G-26, G-28, G-29, G-30, G-31 (marked DECIDED below, §8). Everything else is undecided; nothing is registered
or in force (the decided rules apply to the pre-registration draft, which is not frozen).** Written 2026-12-19 on branch
`g6-offline-tools` (D49, worktree `C:\dev\Rubiknetic_wt_g6_offline_tools`). It merges into one deduplicated list the
open G6 questions from five places:

- D48 `experiments/D48_g6_groundwork/G6_GROUNDWORK_2026-12-18.md` decisions **D-1..D-9** (written "D48 D-n");
- the G6 pre-registration outline `G6_PREREG_OUTLINE_DRAFT.md` §10 **Q-1..Q-21** ("Q-n");
- the earlier G6 brief `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md` decisions D-1..D-10 ("brief D-n"), where the
  outline did not already carry them;
- this session's audit, recolouring adapter and S0 dry run (README §15).
- the pre-registration draft v0 placeholders **PH-1..PH-26** and its review `REVIEW_DRAFT_v0.md` (findings R-n), added
  in the sixth session as **G-22..G-27**.
- the independent review of draft v1 `REVIEW_DRAFT_v1_INDEPENDENT.md` (findings IR-n), added in the tenth session as
  **G-29..G-31** and as new sub-items of G-4, G-5, G-12, G-22, G-24, G-26, G-28 (§7).

**This brief is the single list of open G6 decisions** (G-1..G-33; G-28 added in the seventh session, G-29..G-31 in the tenth, G-32 / G-33 in the eleventh from `REAL_EXECUTOR_INTEGRATION.md`). Every other D49 document refers to a decision by its G-id;
the table in §6 maps every Q-, D48 D-, 2026-12-12 brief D-, PH- and review R-id to one G-id, so each question appears
once.

`DECISION_LOG.md` (`main`) has **one G6 decision row, P-202** (approved 2026-12-19: the six design rules of §8; not on
this branch); gate table: G6 NOT STARTED; G4 not signed off; PR2 running. Labels:
`FACT` (source given), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

**When columns.** *Before G6 pre-reg* = must be fixed in the G6 pre-registration (cannot change after it is frozen).
*After G4 sign-off* = needs the frozen, signed-off G4 executor, or edits a G4-frozen file, or uses G4 machine time
that must not overlap PR2 / the freeze; the earliest moment is noted (several only need "after PR2 ends").
*Later* = only when evidence arrives (S2/S3 results, interruptions, a reviewer's need). **Log** = whether the answer
needs a `DECISION_LOG.md` row (yes for anything that approves seeds, machine time, a frozen-file change, a taxonomy
change, a threshold or the pre-registration itself).

---

## 1. The five decisions that matter most now

| # | Decision | Recommendation (`PROPOSAL`) | Why now |
|---|---|---|---|
| G-7 | Seed block and draw rule for G6 (+ dev seeds for the first runs) | §2 G-7 | every G6 run, even S2, needs seeds; the first candidate 34000-34999 collided with G5 development 34700-34739 (SEED-1); proposed now 52000-52999 (§3) |
| G-1 | Recolouring as the scramble realisation, and its exact report wording | a, with `REPORT_WORDING` | it decides what a G6 claim may say; every record and report carries it |
| G-2 | Stages: short scramble (L_s = 10) first, then random state | c | S0 shows stage S at about half the ops of stage R (§4) |
| G-9 | Frozen-file changes after G4 sign-off: seed guard (C6) and retry budget (C7) | decide the route at sign-off | without them no G6 run can use non-dev seeds or a solve-sized retry budget |
| G-5 | Result shape: first verified solve + k/N with exact interval, zero-tolerance integrity | a | the pre-registration's pass lines rest on it |

---

## 2. Full list (deduplicated)

| ID | Decision (plain language) | Sources | Options | Recommendation (`PROPOSAL`) | Blocks | When | Log |
|---|---|---|---|---|---|---|---|
| G-1 | **How the scramble is realised, and what a report must say.** The simulated cube always starts solved. | D48 D-3, Q-13, README §6 #8 | a) recolouring: cube physically home, stickers logically relabelled to X; success = "colour-solved"; b) build a physically scrambled assembly (model work + validation); c) robots execute the scramble first (doubles tour time) | **a**, worded exactly as `rubiknetic.g6.recolour.REPORT_WORDING` (claim term "colour-solved (recoloured start)", method sentence, what it shows / does not show, forbidden phrases; README §15.2). Revisit b only if a reviewer-facing claim needs a physical scramble | S2-S5 claims; paper text | before G6 pre-reg (wording); a is already what the tools implement | yes |
| G-2 | **Short scramble first, or straight to a random cube?** | D48 D-4, Q-4 | a) random state only (~20-move solution, ~100 ops); b) short only; c) short (L_s = 10, ~49 ops in S0) first, reported as a stepping stone, then random state | **c**. A 10-move solve exercises every component at about half the ops; whether "10 moves" counts as "nontrivial" for G6 item 4 is the user's call | stage list in the pre-reg; S3a | before G6 pre-reg | yes |
| G-3 | **Solver and which solution is executed** | Q-1, Q-2, brief D-8, P-148 (b) | solver: in-house two-phase vs a robot-cost-aware search; solution: a) shortest under the stage policy; b) re-rank alternatives by planner cost / expected failure | in-house two-phase, every solution verified in both cube models; **a** as baseline, b only as a reported comparison; no GPL code | plan specs for S1+ | before G6 pre-reg | yes |
| G-4 | **Solver settings per stage** (the draft's "target 20" solves a 10-move scramble in ~20 moves) | Q-3, README finding 1 | stage S: target = L_s; stage R: target 20 with a time ladder; accept a verified 21 or skip the draw; minimise on/off | stage S target = L_s ≤ 10 (100/100 met in the probe); stage R target 20, ladder 30/60/120 s, accept 21 (3/40); recorded solution authoritative (13/40 random states not bit-reproducible); minimise off. **Review IR-14 (tenth session):** the pipeline runs once per draw in one logged, hashed batch whose compile summary binds the solution and its time-out flags; any second solver invocation for a draw is a deviation (otherwise re-solving until a plan compiles or a shorter solution appears would bypass the r + 1 rule) | plan specs; reproducibility statement | before G6 pre-reg | yes (in the pre-reg) |
| G-5 | **What counts as a G6 result** (pass shape and evidence route) | D48 D-2, Q-6, brief D-1, roadmap C11 | a) ≥ 1 verified solve + k/N with exact 95 % interval, zero-tolerance integrity / model agreement, no rate threshold; b) 0 failures in N; c) a lower-bound threshold (e.g. ≥ 50 %) | **a**. At plausible post-fix rates no feasible N certifies a high rate; per-op numbers are reported but carry no claim (independence is an assumption). **Review IR-12 (tenth session), wording:** H1 "uninterrupted" = the passing record's tour ran from t0 to its end in one worker process (always so for a record: no in-tour checkpoint); earlier attempts of the same trial that were interrupted without a record are listed beside it (code: `g6_exec.h1_report`, verdict field `h1`). **IR-3:** k/N, intervals and H1 per stage, never pooled (code: `per_stage`) | pre-reg §1, §5; verdict status | before G6 pre-reg | yes |
| G-6 | **Failure-reason rule** (G4's table maps every SAFE_STOP to `OTHER`) | Q-5, README finding 3 | keep the G4 table; primary = first-failed-op reason with SAFE_STOP refinement; carry drop as `HANDOFF_FAILURE`/`carry_drop` or a new `CUBE_DROPPED` label | primary = first-failed-op reason; G4-table reason as secondary; `carry_drop` sub-label (a new label is a VALIDATION_PLAN change). **Code (eighth session, `PROPOSAL`, not in force):** `g6_reasons.py` rule table M0-M8 (each rule cites its record field and source file:line); D10 as G6 solves: 2 × `HANDOFF_FAILURE`/`a7d_drop`, 1 × `HANDOFF_FAILURE`/`carry_drop`, 1 × `ROBOT_COLLISION`/`5.3 contacts` against 4 × `OTHER` under the G4 table (README §20.2) | verdict, taxonomy (H5) | before G6 pre-reg | yes (a new label also needs a VALIDATION_PLAN edit) |
| G-7 | **Seed block and draw rule for G6**, and which seeds the first preparation runs use | Q-8, Q-16, README finding 4, this audit (§3) | blocks: see §3; draw rule `draw = seed + offset + 1000 r`, r ≤ 5; first-run seeds: (i) withdrawn: G6 uses none of 28151-28199 (reserved for G4 PR2/PR3 and the G4 reserve; G4 round-3 proposal rev 2 on P-208; refused by `g6_exec.G4_RESERVED_SEEDS`); (ii) a fresh G6 sub-block through the `runner_seeds` path; (iii) re-use spent dev seeds (28100-28150) with new G6 plans; (iv) widen `SEEDS_OK` after sign-off | §3 block (trial seeds 52000-52999, draw + 700000) after the recorded audit; first runs: see §3.2 | every G6 run from S2 on | block: before G6 pre-reg; dev seeds: before S2 (after PR2) | yes (both) |
| G-8 | **Compile-failure fallback** | Q-7 | next draw r + 1 (listed, outside N); next solver alternative | **r + 1**, so plan selection never depends on compile outcome beyond a listed rule. **Code (`g6_draws.py`, review R4):** the r + 1 rule is checked against hashed compile summaries / plan specs; `MAX_R = 5`, `SKIP_STOP_FRACTION = 0.05` (the draft's proposals, still open); strict default: a compile harness exception is not a permitted skip reason | S1, trial lists | before G6 pre-reg | yes (in the pre-reg) |
| G-9 | **Frozen-file changes after G4 sign-off**: seed guard (C6) and retry budget (C7) | Q-11, Q-16, brief D-10, README §8 | C6: `runner_seeds` path (G4 scored-seed path reused for G6 seeds, no edit) or widen `SEEDS_OK` / add a G6 marker in `seq_tour.py`. C7: change `RETRY_MAX_TOUR` in `seq_tour.py` **and** `criteria.py` together, or keep them and give the G6 verdict its own thresholds check | C6: accept `runner_seeds` at G4 sign-off (no frozen edit). C7: per-solve budget ≈ 10 (1 per handoff), route chosen by the user; set from S2/S3 retry counts | any non-dev-seed G6 run; any solve with > 3 retries | after G4 sign-off | yes |
| G-10 | **Parallelism and the throughput probe** | D48 D-1, Q-10, Q-19, brief D-3 | a) one machine-day probe at c = 1, 2, 4 (8) after PR2; b) plan at c = 1 and never probe; c) run at c = 4 untested | **a**, on the post-PR2 commit, spent dev seed 28145 + D10 plan (identical tours; `c13_probe.sh`), c = 1 until it reports | block calendar (27 vs 7-19 machine-days per 100 solves) | after G4 sign-off (earliest: after PR2 and its report) | yes (machine day) |
| G-11 | **Compute caps and how they act** | Q-9, Q-17, Q-18, brief D-2 | values: S1 ≤ 9 CPU-h, S3 ≤ 60 machine-h, scored cap after S3; semantics: runner stops itself before a trial that would cross the cap (implemented) vs operator stop (G4); per-solve wall cap: flag only vs watchdog | as listed; runner self-stop; per-solve cap flag-only for S2-S3, decide watchdog before a registered block (how the cap acts inside a tour is G-32) | S1-S5 approvals | values per stage: before each stage; scored cap: before G6 pre-reg | yes |
| G-12 | **Full-solve compile (S1): when** | D48 D-8, Q-15, brief D-5, review IR-9 | a) after P-201's queue, 5-10 plans when no other MuJoCo job runs (`g6_compile.py --dry-run` then `--confirm-compile`); b) later | **a**, corrected in the tenth session (review IR-9): P-201 (3) (`main` `docs/DECISION_LOG.md:280`, approved 2026-12-19, not on this branch) orders after PR2: D36 report and P-200 verdict, then the merges, D-3 smoke tours, then D45 stage 0; **one MuJoCo job at a time**; `g6-offline-tools` is merged only after the G4 freeze. S1 therefore comes after that queue, not "after PR2 ends". S1's plans (S0 specs, draws 938000-938009) are feasibility-only and never simulated for G6; S0 gives the plan list template (§4) | S2, S3; budget inputs | after P-201's queue (and, for a merged launcher, after the G4 freeze); redo if the PR2 RCA changes the compiler | yes (machine time) |
| G-13 | **Partial solve (S2) path** | Q-20 | `seq_tour.py` command line with a dev seed and `--stop-after` (UNSCORED dev run); G6 runner (cannot stop early: `scored_tour` has no `stop_after`) | command line | S2 | after G4 sign-off (needs a dev seed, G-7) | yes (run approval) |
| G-14 | **First solves before G5** | Q-14, G6 draft Q9 | yes, labelled "G6 preparation", simulator-truth input; no | **yes**, labelled | S2-S3 | before S2 | yes |
| G-15 | **Gate the registered block on a small multi-solve pilot** | brief D-7 | a) S5 only after S3 succeeds and an unscored 3-5-solve pilot is compatible with the budget; b) S5 straight after S3/S4 | **a** | S5 | before G6 pre-reg | yes |
| G-16 | **In-tour checkpoint / resume (C9)** | D48 D-6, Q-21 | a) not for the first stages; count interruptions; b) build now (≈ 7-12 working days + 2-3 machine-days, touches a G4-frozen controller) | **a**; reconsider at ≥ 1 interruption per 10 solves | nothing now | later | no (yes if built) |
| G-17 | **Recovery scope** (replan from observed state) | D48 D-7 | a) none beyond the A2/I1 retry; b) build replan first (needs G5) | **a** | nothing now | later | no |
| G-18 | **Storage of G6 arrays** | D48 D-9, Q-12, README §6 #7 | a) arrays outside git with SHA-256 ledger for blocks > 10 solves; b) commit everything; git LFS | **a**, plus an off-machine copy; keep all arrays | S5 (and S3 if large) | before G6 pre-reg | yes (archive location) |
| G-19 | **Edge set and carry tolerance for G6** | brief D-9, P-188 G-4 a | a) the G4 round-2 set unchanged (ranks 5, 6, 8 out); b) validate D30's top edges after sign-off; c) carry end-grasp tolerance 1e-4 (D38) | **a** for the first G6 stages; b / c only as separate, pre-registered changes after G4 sign-off | plan length (~100 ops for stage R with the round-2 set) | after G4 sign-off | yes if changed |
| G-20 | **What to build before G4 sign-off** | D48 D-5 | a) offline tools only (done: D49); b) wait | **a** (D49 followed it; confirm) | nothing | now (confirmation) | optional |
| G-21 | **RL placement for G6** | brief D-6, roadmap #19 | RL comparison after the classical G6 baseline; or "RL neutral for v1" | not a G6-v1 decision; keep classical baseline first (P-148 (a)) | nothing in G6 v1 | later | yes when decided |
| G-22 | **Second, independently written G6 verdict?** | draft PH-22 | a) no: reuse G4 `criteria.py` read-only (independent of the executor); b) yes, as G4 had `criteria.py` beside `analyze_faults.py` | was **a**; **now b is built** (eighth session): `g6_rescore.py` (stdlib + numpy only; own cube model, draw rules, criteria over 36 families, bookkeeping, intervals) and `g6_combined.py` (field-by-field comparison; any disagreement → RERUN_REQUIRED). Recommendation now **b** (registered as the combined verdict), because it already found one primary gap (RS-1, scramble moves not bound) on its first run. **Review IR-7 (tenth session):** it is a *code-independent second implementation by the same author team*, not author-independent; every combined verdict now says so (`g6_combined.RESCORE_INDEPENDENCE`) and lists what it does not cover (`UNCOVERED_BY_RESCORE`). If G1/G2-style independence is wanted, someone who has not read the primary writes it from the registered text (option b'). Out of its scope: `8 thresholds`, `5.1 hidden-reset`, `5.3 handoff-pose`, per-op attribution, skipped-draw rule, code / artifact / frozen-path hashes (README §20.1) | verdict design | before G6 pre-reg | yes (in the pre-reg) |
| G-23 | **`MAX_STARTS` for a G6 run** | draft PH-25 | 6 as G4 (`run.py:202`); other | **6, as G4** | runner config | before G6 pre-reg | yes (in the pre-reg) |
| G-24 | **Reproducibility re-run subset** (draft §7.6) | draft PH-26, review R10 | a) 2 pre-listed trials, one per stage; b) more; c) none | **(iii) DECIDED (P-202, 2026-12-19): a non-identical re-run makes the run INVALID**; with G-30, **one declared re-attempt for pre-listed procedural causes only (P-204 (4)(b), §8.1 P202-Q2)** (as P-188 X-2 b; code `RERUN_MISMATCH_RULE = "invalid_run"`; (i), (ii), (iv) still open). Earlier text: **a** (≈ 3.0-5.1 h + 6.4-9.4 h); **code exists (ninth session, `PROPOSAL`):** `g6_rerun.py` implements the strictest simple placeholder: 1 trial per stage chosen by SHA-256 rank under a fixed key (`RERUN_SEED`), outcome-blind, pinned in the manifest; every record field except host / timing fields and every array compared bitwise, no tolerance; a selected trial without an original record = not reproduced; NOT_REPRODUCED -> combined RERUN_REQUIRED until P-202, now INVALID (v0 §7.6 said INVALID) (README §21.1). Open: (i) hand-listed vs fixed-rule subset, (ii) k, (iii) severity RERUN_REQUIRED vs INVALID (`g6_rerun.RERUN_MISMATCH_RULE`; the G4 precedent P-188 X-2 b, DECISION_LOG line 267, is INVALID), **(iv) (tenth session, review IR-10)** a selected trial that left no record (§7.4). Recommendation: (i) fixed rule, (ii) 1 per stage, (iii) **INVALID**, as G4, for genuine mismatches; (iv) see §7.4 | §7.6, §10 | before G6 pre-reg | yes (in the pre-reg) |
| G-25 | **S1 pass / RCA line for the 10 stage-S specs** | review R15; outline line 355 (stage-R rule only) | a) all 10 compile and pass the G6 gate, else RCA; b) ≥ 8/10; c) outline's ≥ 4/5 rule applied to stage R only, stage S report-only | none yet (`PROPOSAL` for the user: a or b). **Code (strict default):** `g6_compile.S1_PASS_RULE = "all"` = option a; each summary carries `s1_reading` (PASS / RCA) | reading of S1 | before S1 runs | yes (with the S1 approval row) |
| G-26 | **`PATHS_DISAGREE`: solve FAIL or run INVALID?** | review R5 (draft §3.5 vs §5.4); review IR-4 | a) solve FAIL (outline line 87); b) run INVALID (draft §5.4); c) (IR-4) `PATHS_DISAGREE` = cubie and facelet paths disagree only; "geometric cube ≠ final_observed_state" is the physical discontinuity of G-28, not a code fault | **DECIDED (P-202, 2026-12-19): c** (INVALID kept for a cubie / facelet path disagreement: confirmed P-204 (4)(c), §8.1 P202-Q3) (with b kept for a genuine cubie / facelet disagreement, as recommended in §7.1). **Code (thirteenth session):** `recolour_record` returns `STATE_DISCONTINUITY` for the geometric-path case (solve FAIL + review flag under G-28); `PATHS_DISAGREE` now means cubie / facelet paths disagree, `g6_integrity.PATHS_DISAGREE_RULE = "invalid_run"`: solve fails **and** run INVALID | verdict, §3.5, §5.4 | before G6 pre-reg | yes (in the pre-reg) |
| G-27 | **Started trials that never leave a record** | review R2 (draft H5, §7.3) | a) count as failed solves in the headline k/N (reason `OTHER`, `no_record`) once the run ends; b) exclude and report INCOMPLETE only (code today) | **a** (otherwise repeated crashes, likely the long solves, leave N). **Code (strict default):** `g6_verdict.NO_RECORD_RULE = "count_as_failure"` (a begun trial without a record is a failure in N at once; INCOMPLETE until the run ends) and `NEVER_STARTED_AT_END_RULE = "count_as_failure"` (after the start cap or a stated stop, never-started trials also count); option b = `"exclude"` / `"report_separately"` | verdict, H5 | before G6 pre-reg | yes (in the pre-reg) |
| G-28 | **Cube-state discontinuity: run INVALID or solve FAIL?** A turn's `observed_state` (or the final state) differing from home + every observed move | review R1 fix (seventh session); review IR-4 (tenth) | a) run INVALID (a hidden state edit cannot be told apart from an unobserved slip in a record); b) solve FAIL only, as G4 §5.2 "state"; c) solve FAIL + the run flagged (report-only; positive audit evidence alone voids a run) | **DECIDED (P-202, 2026-12-19): c** (consequences in §7.1). **Code (thirteenth session):** `g6_integrity.H3_DISCONTINUITY_RULE = "fail_solve_and_flag"`: the solve fails (5.2 state / 5.4 final-state), the run is scored and flagged for review (`state_discontinuities.flag_for_review`, combined `flagged_for_review`); the re-scorer has its own copy and both must list the same trials; probe IR-4 is an ordinary passing test | verdict, H3 | before G6 pre-reg | yes (in the pre-reg) |
| G-29 | **Futility rule for stage R** (review IR-5) | review IR-5; draft v1 §4 | a) none: R runs once S is complete, whatever its k (v1 before P-202, review R11); b) pre-registered: R runs only if S gives ≥ m passes, else R is a stated abandonment whose trials count as never-started failures (G-27), so the rule cannot inflate a rate; c) size N_R from the expected k | **Scope DECIDED (P-204 (4)(a)): scored lists only (§8.1 P202-Q1).** **DECIDED (P-202, 2026-12-19): b, m = 1**; print the expected k under the D10 rate next to each N (§7.2). **Code (thirteenth session):** `g6_exec.futility_problems` refuses a scored stage-R start without a REPORTED stage-S combined verdict with ≥ 1 PASS; `futility_abandonment` reports an abandoned R | §4, §6.2 | before G6 pre-reg | yes (P-202) |
| G-30 | **Repeat attempts over one registered list** (review IR-2) | review IR-2; G4 P-188 D-6 a | a) as G4 D-6 a: every attempt and its verdict reported, a second run folder over the same list INVALID, a re-attempt needs a new revision and a fresh registered sub-block; b) a) for scored lists, repeats of preparation (smoke) lists allowed but listed; c) one "technical" re-attempt after a non-outcome INVALID cause, both reported | **DECIDED (P-202, 2026-12-19): a** (§7.3; one exception, P-204 (4)(b): the one declared R10 re-attempt, §8.1 P202-Q2); the code already did exactly this. **Code (now the decided values):** `g6_integrity.REPEAT_ATTEMPT_RULE = "invalid_repeat"`, `SCORED_REPEAT_START_RULE = "refuse"`, registered list pinned by `registered_list_sha256` (`REGISTERED_LIST_SHA256` filled at the freeze), attempt registry `ATTEMPT_REGISTRY` (location to fix at the freeze) | runner, verdict | before G6 pre-reg | yes (in the pre-reg) |
| G-31 | **G6 gate text vs the recoloured, simulator-truth design** (review IR-1) | review IR-1; `docs/VALIDATION_PLAN.md:94-102` | a) amend the G6 gate text for v1 (user-approved, logged before the freeze; text in §7.5); b) state that v1 does not meet G6 item 2 and the Pass line as written, so G6 cannot be signed off on v1 alone (text in §7.5) | **DECIDED (P-202, 2026-12-19): b** — recoloured simulator-truth solves do NOT meet the G6 gate as written; the gate is amended (a) only if the user later asks. Stated in every D49 G6 document and every verdict (`REPORT_WORDING["gate_status"]`) | what a G6 pass may claim; G6 sign-off | before G6 pre-reg | yes (a: a VALIDATION_PLAN change row) |
| G-32 | **Per-solve wall cap: how it acts inside a tour** (`REAL_EXECUTOR_INTEGRATION.md` PFD-3) | eleventh session; `seq_tour.scored_tour` has no time limit (`seq_tour.py:1251-1269`) | a) flag only (code today: `over_per_solve_wall_cap` after the tour); b) runner watchdog kills the worker at the cap (no record: a NO_RECORD failure under G-27, no G4 change); c) a `seq_tour` time-limit parameter ending the tour with a recorded stop (a G4 frozen-file change after sign-off) | **a** for the first preparation runs; decide b / c before the G6 pre-reg with S3 wall times | what an over-long solve counts as | before G6 pre-reg | yes if c (frozen-file change) |
| G-33 | **Pin the G4 freeze for G6 runs** (`REAL_EXECUTOR_INTEGRATION.md` §2 rule 4, PFD-6) | eleventh session | a) record the G4 freeze commit in G6 code and refuse a start unless the G4 FROZEN_PATHS equal it (`git diff --quiet`), re-running the adapter contract test there; b) rely on the dirty-tree check only (code today) | **a** | that G6 runs the signed-off G4 executor | after G4 sign-off | yes (with the freeze) |

`INFERENCE` on dependencies: G-7 and G-9 together decide whether the first G6 preparation run (S2) needs any new
approval beyond machine time; G-2/G-4 decide the S1 plan list; G-5/G-6/G-11/G-18 are the pre-registration's core.

## 3. Seeds (G-7) — from the audit (`seed_audit.py`, README §15.1)

### 3.1 Registered block

- `FACT` (audit 2026-12-19, `results/seed_audit_inventory_2026-12-19.md`, `results/seed_audit_checks_2026-12-19.json`):
  every seed and draw use found in the repository is now in one registry (`seed_audit.REGISTRY`, outline §8) with
  status used / approved-unused / reserved; no record, plan or trial list uses a number outside it. Seeds and draws
  share one number space, so a G6 draw must avoid used seeds too.
- `FACT`: free 1000-blocks (draw offset 700000, r ≤ 5) in 30000-99999 start at 34000-39999, 51000-77999 and
  79000-85999. The first checked candidate **34000-34999 (draws 734000-739999)** (withdrawn, SEED-1 below) had no use in the worktree, any of the 32
  local branches or the file names of the 31 other checkouts; every hit was read by hand (G3 SAC `timesteps` values
  and the proposal text itself).
- **SEED-1 (`FACT`, 2026-12-19):** 34000-34999 is withdrawn: G5 development used 34700-34739
  (`g5-perception-kickoff` a0fad51), now in the registry; `seed_audit.py` now reads every branch and remote-tracking
  ref in `free` and `check` and requires the G5 branch (`REQUIRED_BRANCHES`).
- **Recommendation (`PROPOSAL`):** register trial seeds **52000-52999**, draw = seed + 700000 + 1000 r (r ≤ 5; draws
  752000-757999), split inside the one block: **52000-52099 development** (S2/S3 preparation once allowed), **52100-52199 multi-solve
  pilot** (G-15), **52200-52999 registered** (N chosen in the pre-reg). Checked with branches:
  `results/seed_audit_checks_2026-12-19_seed1.json`. Re-run `seed_audit.py check` at the freeze and record
  it. Alternatives with the same properties: any block in 51000-77999 (e.g. 52000-52999 with offset 700000).
- Needs: a DECISION_LOG row (block + draw rule) and, for running, the C6 route (G-9).

### 3.2 Seeds for the first preparation runs (S2, S3)

The G4 seed guard (`seq_tour.SEEDS_OK`, frozen) accepts only the dev ranges and the G4 scored block, so the block in
3.1 cannot run before the C6 route is chosen. Options (none is approved):

| Option | What it costs | Approval needed |
|---|---|---|
| (i) ~~unused dev seeds 28163-28199~~ **withdrawn (2026-12-20)** | not available: G6 uses none of 28151-28199 (reserved for G4 PR2/PR3 and the G4 reserve: round 3 = 28163-28172, G4 reserve = 28173-28199; G4 round-3 proposal rev 2, `G4_ROUND3_PROPOSAL_DRAFT.md` on `g4-pr2-rca` `d028661`, §(c), on P-208) | none: `g6_exec.G4_RESERVED_SEEDS` refuses these seeds under every `seed_guard` mode (`seq_tour.SEEDS_OK` would admit them) |
| (ii) re-use spent dev seeds 28100-28150 with new G6 plans | no fresh seed consumed; the executor's RNG streams repeat those of earlier dev tours (list entropy per seed), which is acceptable for unscored development runs only | user OK (a re-use, recorded) |
| (iii) wait for G4 sign-off, then **52000-52099** via `runner_seeds` | delays S2 until sign-off; keeps all G6 runs inside the G6 block | C6 acceptance at sign-off (G-9) + G-7 row |
| (iv) widen `SEEDS_OK` / add a G6 marker | an edit to a G4-frozen file | after sign-off, a frozen-file change row |

`PROPOSAL`: **(iii)** if the user is content to start S2 after sign-off; otherwise **(ii)** for the S2 partial solve
(development data, no new range consumed); (i) is withdrawn (G6 uses none of 28151-28199).

## 4. S0 numbers relevant to G-2, G-11, G-12

From the S0 offline dry run (README §15.3; planner only, nothing compiled or simulated; draws 938000-938009 are
registered as "offline planning only"). Planner output is `FACT`; times, memory and disk are `INFERENCE` from the
D48 budget model (D10 per-op sim times, RTF 0.0837 quiet / 0.057 busy).

| Quantity (10 stage-S solves, L_s = 10, G4 round-2 set) | Value |
|---|---|
| Solution length | 10 moves each, all target met, all reproducible |
| Ops per solve incl. t0 | 46-55, mean 49 (about half of stage R's ~100) |
| Compile (S1) | 18-29 CPU-min per plan; 3.2-4.3 CPU-h for 10; 1.3-1.7 h wall on 3 workers; ~2 GB RAM |
| Wall per solve, one process | 3.0-3.5 h quiet / 4.4-5.1 h busy |
| 10 solves at c = 1 | 32 h quiet / 47 h busy (fits a 60 machine-h S3 cap once, no second round) |
| Peak memory per tour | 754-1,034 MiB (0.74-1.01 GiB); memory gate (4.0 GB free) passes |
| Disk per solve | 42-49 MB |

`INFERENCE` for the decisions: G-2 c is cheap enough to try first; G-11's S1 cap of 9 CPU-h covers 10 short plans
twice; G-12's compile fits in one evening after PR2 ends.

## 5. What this brief does not do

- It decides nothing itself and registers nothing; every undecided recommendation is a `PROPOSAL`. The user's
  decisions are recorded in `DECISION_LOG.md` (P-202 on `main`) and marked DECIDED here.
- It reads no PR2 run file; no simulation, compile or rendering was run for it.
- It does not edit the decision log, the master spec, the validation plan or any frozen file.

## 6. One list: id map (sixth session)

Every open G6 question has one id, **G-n**. Other documents' ids map as follows (`FACT`: read from each document's
"Sources" / "Brief" columns; the 2026-12-12 brief D-4 mapping is `INFERENCE`). "—" = none.

| G | Topic | Outline Q | D48 D | 2026-12-12 brief D | Draft v0 PH | Review R |
|---|---|---|---|---|---|---|
| G-1 | recolouring, report wording | Q-13 | D-3 | — | PH-19 | — |
| G-2 | stages, L_s, "nontrivial" | Q-4 | D-4 | — | PH-1 | R13 |
| G-3 | solver, solution choice | Q-1, Q-2 | — | D-8 | PH-2 | R30 |
| G-4 | solver settings per stage | Q-3 | — | — | PH-3 | R12 |
| G-5 | result shape, rate threshold, headline interval | Q-6 | D-2 | D-1 | PH-14, PH-6 (N) | R25 |
| G-6 | failure-reason rule | Q-5 | — | — | PH-12 | — |
| G-7 | seed block, draw rule, first-run seeds | Q-8, Q-16 (seeds) | — | — | PH-4, PH-5, PH-24 (r ≤ 5) | R14, R26 |
| G-8 | compile-failure fallback, stop rule | Q-7 | — | — | PH-13, PH-24 | R4 |
| G-9 | frozen-file routes C6 / C7 | Q-11, Q-16 (route) | — | D-10 | PH-10, PH-11 | — |
| G-10 | parallelism, C13 probe | Q-10, Q-19 | D-1 | D-3 | PH-8 | — |
| G-11 | caps, cap semantics, wall cap, memory gate | Q-9, Q-17, Q-18 | — | D-2, D-4 (RSS growth; `INFERENCE`: mostly superseded by F1/F2, D48 §1.4) | PH-6 (N from cap), PH-7, PH-9, PH-16 | R16 |
| G-12 | S1 compile timing | Q-15 | D-8 | D-5 | — (draft §10 item 2) | — |
| G-13 | S2 partial-solve path | Q-20 | — | — | — | — |
| G-14 | first solves before G5 | Q-14 | — | — | PH-17 | — |
| G-15 | gate S5 on a multi-solve pilot; R after S | — | — | D-7 | PH-18 | R11 |
| G-16 | C9 in-tour checkpoint | Q-21 | D-6 | — | — | — |
| G-17 | recovery / replan scope | — | D-7 | — | — | — |
| G-18 | storage | Q-12 | D-9 | — | PH-15 | — |
| G-19 | edge set | — | — | D-9 | PH-20 | — |
| G-20 | build offline before G4 sign-off | — | D-5 | — | — | — |
| G-21 | RL placement | — | — | D-6 | PH-23 | — |
| G-22 | second G6 verdict | — | — | — | PH-22 | R8 |
| G-23 | `MAX_STARTS` | — | — | — | PH-25 | — |
| G-24 | reproducibility re-run subset | — | — | — | PH-26 | R10 |
| G-25 | S1 pass line (stage-S specs) | — | — | — | — | R15 |
| G-26 | `PATHS_DISAGREE` severity | — | — | — | — | R5 |
| G-27 | no-record trials in N | — | — | — | — | R2 |
| G-28 | cube-state discontinuity severity | — | — | — | — | R1 (fix); IR-4 |
| G-29 | stage-R futility rule | — | — | — | — | R11 (qualified); IR-5 |
| G-30 | repeat attempts, list pin, attempt registry | — | — | — | — | IR-2 |
| G-31 | G6 gate text vs recoloured design | — | — | — | — | R13 (part); IR-1 |
| G-32 | per-solve wall cap inside a tour | Q-9 / Q-17 (caps, part) | — | — | — | — (PFD-3) |
| G-33 | pin of the G4 freeze for G6 runs | — | — | — | PH-21 (freeze, part) | — (PFD-6) |

Not decisions (code or freeze to-dos, listed in `REVIEW_DRAFT_v0.md`): R1, R3, R4 (implementation of G-8's rule), R6,
R7, R9, R14 (freeze to-do under G-7). PH-21 is reserved for the freeze (hashes, commit), not a decision. Seventh
session: R1-R4, R5 (one behaviour), R6-R9, R15 (strict default) and R28 are fixed in code (review §4); the code
behaviour under each open decision is stated in its row (G-8, G-25, G-26, G-27, G-28).

## 7. Decisions from the independent review of draft v1 (tenth session, 2026-12-19)

Source: `REVIEW_DRAFT_v1_INDEPENDENT.md` (findings IR-1..IR-14; status per finding in its §5). Code fixes that needed
no decision (IR-2 code, IR-3, IR-6, IR-8, IR-10 code, IR-11 part, IR-13, IR-7 / IR-12 reporting) are listed there.
Every option below that the code does not implement yet is marked so. Labels as above.

### 7.1 IR-4: a cube-state discontinuity (G-28) and its `PATHS_DISAGREE` twin (G-26)

**DECIDED (P-202, 2026-12-19): option c for G-28 and G-26.** `FACT` (code, thirteenth session; probe
`test_ir4_unobserved_slip_fails_the_solve_not_the_run`, now an ordinary passing test, and
`test_unobserved_slip_is_one_event_a_failed_solve_and_a_review_flag`): in a clean two-trial folder, one extra quarter
turn after the last observed move (what an unobserved layer slip or a drop at the final release leaves) now gives no
run-level cause: the solve fails (5.4 final-state), the recolouring status is `STATE_DISCONTINUITY` (one event, not a
second `PATHS_DISAGREE`), the run is scored (REPORTED) and flagged for review, and both scorers agree, including on
the flagged trial. Before P-202 the same folder was INVALID with two causes (the H3 end discontinuity and a
`PATHS_DISAGREE`). The table below is kept as the record of what was decided.

| Option | What happens to the slip | Consequences (`INFERENCE` unless marked) |
|---|---|---|
| a) run INVALID (code before P-202) | the solve fails AND the whole run is INVALID; no rate is reported (v1:319) | one slip in any solve removes every other result of the block from the reported record: a 30-solve stage-R block is 8.0 / 11.8 machine-days at c = 1 (D48:35-36); slips and drops are the expected failure mode at D10's rates (D10: 3 A7d stops + 1 carry drop in 6 tours, P-193), so the scenario is likely, not exotic. Never counts a failure as a success. With G-30 a (now in code) the block cannot be re-run over the same list, so recovery needs a new revision and a fresh sub-block; before G-30 it invited an outcome-dependent re-run |
| b) solve FAIL only, as G4 | the solve fails (reason from G-6's table); the run is scored | matches G4 rev3 §5.2 (`g4-freeze-prep:experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md:854`, "state = symbolic expectation" is a per-turn trial criterion); a hidden state edit that leaves a discontinuity is then scored as a failed solve, not as an integrity fault, i.e. still never a success; positive evidence (edit audit, model audit, `hidden_reset`) still voids the run. An edit that leaves no discontinuity is undetectable by this check under every option |
| c) solve FAIL + run flagged (report-only) | as b), and the verdict lists the discontinuity with the statement already implemented | as b); the flag must not let anyone void the run after seeing results: it triggers an RCA, never a verdict change. Only positive audit evidence makes the run INVALID |

**Decided: c** (P-202). Implemented: `H3_DISCONTINUITY_RULE = "fail_solve_and_flag"`; for G-26, `PATHS_DISAGREE` now
means "cubie and facelet paths disagree" (a code inconsistency, run INVALID, `PATHS_DISAGREE_RULE = "invalid_run"`),
and "geometric cube ≠ final_observed_state" is the recolouring status `STATE_DISCONTINUITY`, reported as the G-28
discontinuity (the `recolour.py` status change is made). Still open (`PROPOSAL`, under G-6): the failure-reason label,
recommended `CONTACT_SLIP` / sub-label `state_discontinuity` when the discontinuity follows a turn or release op and
`OTHER` / `state_discontinuity` otherwise (both labels exist in `docs/VALIDATION_PLAN.md:117`); today the reason comes
from the G6 rule table as for any failed solve.

### 7.2 IR-5: a futility rule for stage R (G-29)

`INFERENCE` (recomputed from v1:88-89, D10 per-op 6/116 = 5.17 %): P(solve) = 0.9483^49 = 7.4 % for a 49-op stage-S
solve and 0.9483^98 = 0.55 % for a 98-op stage-R solve; P(≥ 1 pass) = 79 % in 20 stage-S solves and 15 % in 30 stage-R
solves; expected k = 1.5 of 20 and 0.17 of 30. At that rate stage R is expected to give no pass for 8-12 machine-days.
**Recommendation: b, m = 1:** stage R starts only if stage S gives at least one PASS; otherwise R is a stated
abandonment (its trials count as never-started failures under G-27, so the rule cannot raise any rate), decided and
logged before S runs. Print the expected k under the D10 rate (and under any later measured rate) beside every N.
**DECIDED (P-202, 2026-12-19): b, m = 1.** Code (thirteenth session; fake runs only): `g6_exec.futility_problems`
refuses a scored stage-R start (and resume) unless given the stage-S combined verdict that is REPORTED, stage S only,
attempt 1 over a pinned registered list, with ≥ 1 PASS; a list mixing S and R trials is refused;
`g6_exec.futility_abandonment` reports an abandoned R with every trial a never-started failure (k = 0 of N_R).
Scope **DECIDED (P-204 (4)(a), 2026-12-19)**: preparation (smoke) lists are outside the rule (`FUTILITY_MODES = ("scored",)`); a
test starts a preparation stage-R list without a stage-S pass and refuses the same list as scored.

### 7.3 IR-2: repeat attempts (G-30)

`FACT` (code, this session): `g6_integrity.registered_list_sha256` hashes what a run is checked against (mode,
config, skipped draws, compile summaries, trial list); `REGISTERED_LIST_SHA256` (empty: nothing frozen) pins it at the
freeze, and a scored run over an unpinned list is INVALID. The runner declares every first start in a hash-chained
attempt registry (`ATTEMPT_REGISTRY`, an attempt id in STARTS line 1) and refuses a scored first start over a list that
already has an attempt; the verdict makes an undeclared folder, a broken registry or a repeat attempt INVALID and lists
every attempt over the list in `run_attempts` (attempt 1 names the later ones as INVALID repeats; the first stays the
result of record). This mirrors G4 P-188 D-6 a (`main` `docs/DECISION_LOG.md:267`; candidate text
`PREREG_REV3_CANDIDATE.md:1086-1091` on `g4-freeze-prep`, read-only). R10 re-run folders follow the same rule.
**DECIDED (P-202, 2026-12-19): a** — the code above already does exactly this (no code change; the constants are
now the decided values). Note (`FACT`): each verdict lists every attempt over the list (folder, sequence, time); each
attempt's own verdict is computed from its own folder, so "every attempt and its verdict reported" means reporting
those verdicts together. To fix at the freeze: the registry's location (now `experiments/D49_g6_offline/results/`), that
it is committed with every run, and the pin values. Known limit (`INFERENCE`): someone who deletes the whole registry
and re-declares only a later folder is not caught by the code; the committed registry's git history is the check.

### 7.4 IR-10: R10 trials without a record (G-24 (iv))

`FACT` (code, this session): a selected trial without an original record (a NO_RECORD / never-started trial, i.e. a
failed solve), or without a re-run record once the re-run has ended, is a `no_record_case`, kept apart from genuine
mismatches. Under `NO_RECORD_RERUN_RULE = "rerun_required"` it makes the combined verdict RERUN_REQUIRED and **never
INVALID**, also under `RERUN_MISMATCH_RULE = "invalid_run"` (decided for genuine mismatches by P-202, G-24 (iii)), and
the combined verdict says why (`rerun_statement`). (iv) itself is still open. So
the run's status no longer swings between INVALID (under G-24 (iii) = INVALID) and REPORTED on whether a selected
trial failed without a record. A harness-exception traceback is compared on its last line only
(`HARNESS_EXCEPTION_COMPARED`), because its frames carry host paths.

| Option | Consequence |
|---|---|
| a) RERUN_REQUIRED, stated (code today) | never INVALID on a no-record case; but RERUN_REQUIRED cannot be cured by re-running anything (the original has no record), so such a run never becomes final, and that status still depends on the selected trial's outcome (stated, not silent) |
| b) the next trial in the same stage's SHA-256 ranking is re-run instead, by a rule fixed before the run (reviewer's fix) | R10 still checks one recorded solve per stage; the substitution depends on an outcome (record present) but by a pre-registered mechanical rule, like the r + 1 skip rule; the no-record trial stays a failure in k/N. Not implemented (`select_subset` reads no records by design; b needs a second, record-aware step) |
| c) report "not reproducible (no record)" and leave R10 unresolved (`final` false) | as a), without the RERUN_REQUIRED label |

**Recommendation: b**, decided before the freeze; a stays the code default until then.

### 7.5 IR-1: what a G6 pass may claim (G-31)

`FACT`: `docs/VALIDATION_PLAN.md:97` "System **observes**, plans and executes"; `:99` "independently verified full
solve"; `:102` Pass: "independently verified **solved states**". Under v1 the physical cube ends at X⁻¹, not solved
(v1:246-247); the executor receives X and the plan from the registry with simulator-truth state at t0 (v1:131), so
nothing observes a scrambled cube; and "independently verified" rests on three code paths over one oracle reading plus
a code-independent second scorer (§2 G-22), not on an observer independent of the simulator. Two texts for the user
(`PROPOSAL`; neither is in force; VALIDATION_PLAN is not edited here):

**(a) Proposed VALIDATION_PLAN amendment** (to insert after line 102, only after user approval and a DECISION_LOG row,
before the G6 freeze):

> **G6 version 1 interpretation (P-NNN).** For G6 v1 the registered scramble X is realised by recolouring: each solve
> starts from the solved home assembly and X is applied logically by relabelling the stickers. (i) In the Pass line,
> "solved state" is read as **"colour-solved (recoloured start)"**: the oracle's final physical cubie state P
> satisfies X·P = identity (P = X⁻¹), checked by three code paths over the one oracle reading; the physical cube ends
> at X⁻¹, not at home. (ii) Item 2's "observes" is **not** met by G6 v1: the executor receives X and its solution
> from the registry with simulator-truth state at t0, and no perception of a scrambled cube is involved; "observes" is
> deferred to a G5-integrated G6 revision. (iii) "Independently verified" means verified by the symbolic oracle, by a
> code-independent second scorer and by the reproducibility re-run, not by an observer independent of the simulator.
> (iv) A G6 v1 sign-off covers items 1, 3, 4 and 5 and the Pass line under readings (i) and (iii); every G6 v1 result
> uses the wording of `rubiknetic.g6.recolour.REPORT_WORDING` and states (ii).

**(b) Statement "gate not met by this design"** (for v1 §1.2 and every report, if the gate text is not amended):

> **G6 gate status under pre-registration v1.** The v1 design (recoloured start, simulator-truth input) does not meet
> VALIDATION_PLAN G6 as written. Item 2 ("system observes") is not met: no scrambled cube is observed. The Pass line
> ("independently verified solved states") is not met literally: the physical cube ends at X⁻¹ and is verified by the
> simulator's own oracle through three code paths and a second scorer by the same team. A v1 result is evidence
> towards items 1, 3, 4 and 5, reported as "colour-solved (recoloured start)". G6 cannot be signed off on v1 alone; a
> sign-off needs a revision that integrates G5 observation and, if a physically solved end state is required, a
> physically scrambled start (G-1 b or c).

**DECIDED (P-202, 2026-12-19): b** — statement (b) is stated in every D49 G6 document and carried in every verdict
(primary, combined, R10 comparison, futility abandonment, combined CLI; the re-scorer's own result is reported only
inside the combined verdict; review D3)
(`rubiknetic.g6.recolour.REPORT_WORDING["gate_status"]`, `g6_gate_statement`); VALIDATION_PLAN is not edited; a is
applied only if the user later asks. Either way: v1's H4 now reads "three code paths over one oracle reading" and the one-pager says the physical task is a long
G4 tour (tenth session).

## 8. Decisions recorded by the user (P-202, 2026-12-19)

`FACT`: `DECISION_LOG.md` row P-202 on `main` (commit 085334c), "all approved", item (3) "G6 design rules
(pre-registration draft, not in force)". What each one changed here (thirteenth session):

| G | Decided | Code | Documents |
|---|---|---|---|
| G-28 / G-26 | c: a state discontinuity fails that solve and flags the run for review; only positive audit evidence voids a run | `H3_DISCONTINUITY_RULE = "fail_solve_and_flag"` (both scorers); recolouring `STATE_DISCONTINUITY`; flag in primary, re-score and combined verdict, compared field | §2 rows, §7.1; v1 D-1 |
| G-31 | b: recoloured simulator-truth solves do NOT meet the G6 gate as written; amended only if the user later asks | `REPORT_WORDING["gate_status"]` in the primary and combined verdicts, the R10 comparison, the futility-abandonment report and the combined CLI (not in the re-scorer's own result, reported only inside the combined verdict; review D3) | §2 row, §7.5; v1 D-2, §0 item 9 |
| G-30 | a: every attempt declared and reported, never best-of (as P-188 D-6 a) | already so; constants final | §2 row, §7.3; v1 D-3 |
| G-29 | b, m = 1: stage R only if stage S has ≥ 1 pass | `g6_exec.futility_problems` refuses a scored stage-R start; `futility_abandonment` | §2 row, §7.2; v1 D-4 |
| G-24 (iii) | a non-identical re-run makes the run INVALID (as P-188 X-2 b) | `RERUN_MISMATCH_RULE = "invalid_run"`; no-record case unchanged (RERUN_REQUIRED, never INVALID; (iv) open) | §2 row, §7.4; v1 D-5 |
| G-29 scope (P-204 (4)(a)) | scored lists only | unchanged (`FUTILITY_MODES`); new runner test | §2 row, §7.2, §8.1; v1 D-6 |
| G-24 + G-30 (P-204 (4)(b)) | one declared R10 re-attempt for pre-listed procedural causes, refused if anything ever differed or a selected trial began without a record compared equal (review F1) | `g6_rerun.RERUN_REATTEMPT_CAUSES`, `g6_rerun.run_reattempt`, `g6_rerun.reattempt_problems`, `g6_integrity.REATTEMPT_KIND`; 12 tests | §2 rows, §8.1; v1 D-7, §7.6 |
| G-26 (P-204 (4)(c)) | INVALID kept for a cubie / facelet path disagreement | unchanged (`PATHS_DISAGREE_RULE`); new test | §2 row, §8.1; v1 D-8 |

### 8.1 Three clarifications of P-202 (fourteenth session) — DECIDED by P-204 (4), 2026-12-19

`FACT`: `DECISION_LOG.md` row P-204 on `main` (commit 3b9dfaf), item (4), "all approved": (a) G-29 binds scored lists
only; (b) one declared re-attempt of an R10 re-run for a fixed, pre-listed set of procedural causes, only when no
record or array differed; (c) keep run INVALID for a path disagreement. Each question below keeps its text and options
as the record of what was asked; the decision and the code (sixteenth session, README §27) follow each one; the three rows
added to the §8 table list where each landed. Labels as above.

**P202-Q1 (G-29 scope): does the futility rule apply to preparation runs?** `FACT`: `g6_exec.futility_problems` returns
no problem for a list whose mode is not in `g6_exec.FUTILITY_MODES` (`("scored",)`), so a preparation (smoke) list may
contain stage-R trials without any stage-S pass; only a scored stage-R start (and resume) needs the stage-S combined
verdict with ≥ 1 PASS. `PROPOSAL`: confirm that G-29 governs **scored lists only**. Reasons (`INFERENCE`): the S3b
first stage-R solves and the multi-solve pilot (G-13..G-15) exist to measure stage-R time, memory and failure modes
before the freeze, which the rule cannot judge; preparation results are never scored or pooled (G-14 label "G6
preparation"); each preparation run already needs its own approval row, so the machine time stays under the user's
control. Alternative: apply G-29 to preparation lists too (then no stage-R solve runs before a stage-S pass; stage-R
compile and run time stay unmeasured until then). Recommendation: **scored lists only** (code today). **DECIDED (P-204 (4)(a)): scored lists only** — no code change
(`FACT`); `test_p204_a_preparation_list_is_not_blocked_and_a_scored_list_is` in `test_d49_futility.py`.

**P202-Q2 (G-24 (iii) with G-30): an operator error in the R10 re-run folder cannot be recovered.** `FACT`:
`g6_rerun.compare_runs` runs `g6_integrity.check_reproduced` on the re-run folder; a status INVALID or RERUN_REQUIRED
there is added to the mismatches, so the comparison is NOT_REPRODUCED even when every compared record field and array
is equal; `g6_combined.combined_verdict` then makes the whole run INVALID (`g6_rerun.RERUN_MISMATCH_RULE =
"invalid_run"`, G-24 (iii)). A second re-run over the same subset is a repeat attempt over a declared list, refused in
scored mode (`g6_integrity.SCORED_REPEAT_START_RULE = "refuse"`, G-30; §7.3 "R10 re-run folders follow the same
rule"). So a procedural slip in the re-run folder alone (a stray or missing file, a hand edit, a re-run started from
another commit or with other code SHA-256s, a broken attempt-registry entry) voids the original block, and the only way
on is a new pre-registration revision and a fresh sub-block (8.0-11.8 machine-days for a 30-solve stage-R block at
c = 1, D48:35-36). `FACT`: the per-trial record and array comparison still runs when the re-run folder fails its
integrity check (`compare_runs` continues after the integrity step), and its findings are kept apart from the
integrity findings (per-trial `diffs`). Options:

| Option | What happens | Consequences (`INFERENCE`) |
|---|---|---|
| a) as today | any re-run-folder integrity failure → run INVALID; no second re-run | simplest, outcome-blind; one operator slip loses the block |
| b) one technical re-attempt for procedural causes only | if every re-run-folder problem is in a closed list of procedural causes fixed before the freeze (foreign / missing files, manifest commit or code SHA-256 not the original's, attempt-registry declaration) **and** the record / array comparison found no genuine mismatch, the combined verdict is RERUN_REQUIRED (not INVALID) and exactly one further re-run of the same subset into a fresh folder at the same commit is allowed, declared in the attempt registry with the cause; both attempts are reported; any genuine mismatch in either attempt, any other integrity cause, or a second integrity failure → INVALID | cannot hide a non-reproduction: the failed attempt's records are still compared and a mismatch there still voids the run; the subset is the same (SHA-256 rank, outcome-blind); with a deterministic executor a second attempt adds no chance of a "better" result; needs a cause classifier in `compare_runs` and a registry exemption for the one re-attempt (not built) |
| c) RERUN_REQUIRED without a re-attempt | the run is never final, never INVALID on this alone | as G-24 (iv) a: a status that nothing can cure |

Recommendation: **b**, decided before the freeze; code stays a until then.

**DECIDED (P-204 (4)(b)): b, with a fixed, pre-listed set of causes.** Code (`FACT`, sixteenth session; fake executor
only): `g6_rerun.RERUN_REATTEMPT_CAUSES` names three procedural causes, each matched by fixed patterns on the
integrity / manifest problem text (anything unmatched is not allowed):

| Cause | What it covers (`FACT`: the patterns in code) |
|---|---|
| `stray_or_partial_file` | a foreign file or directory in the re-run folder, an unlogged file in `_interrupted/`, a temporary file at verdict time, an array file without its record; any file named for a selected trial anywhere in the folder (also inside a foreign or renamed directory) is decoded and compared with the original: a difference, or a file that cannot be decoded or compared, blocks the re-attempt (strict, review F1) |
| `wrong_launch_argument` | the re-run was launched from another checkout or environment: manifest D49 code SHA-256s or compared environment keys differ. A launch with another trials file, subset or mode is declared over another registered list and is not covered |
| `host_interruption_before_first_record` | no manifest, an unparsable manifest or STARTS line, or no attempt id in STARTS line 1, AND no trial began: the attempt registry holds no `R10_BEGUN`, `R10_RECORD` or `R10_SEAL` line of the attempt (evidence outside the folder, review F1), and the folder shows no record, BEGUN or LEDGER line or trial file |

A re-attempt is allowed only if (`g6_rerun.reattempt_problems`): the first re-run is NOT_REPRODUCED because it failed
its own folder integrity check or the manifest comparison; every such problem matches a listed cause; the declared
causes are exactly the causes found. `FACT` (code after the independent review F1, 2026-12-19): the first re-run is
compared as a finished attempt, and the re-attempt is refused if any record, array or decodable leftover of it differed
from the original in that comparison or in any comparison recorded in the registry (`R10_COMPARISON`; `run_reattempt`
and the `compare` command record each comparison before a re-attempt can be declared); if any selected trial shows any
sign of having begun (registry `R10_BEGUN` / `R10_RECORD` lines written by the runner, BEGUN / LEDGER lines, a file named
for it anywhere in the folder) without a record compared equal that still has its logged SHA-256s; if a leftover of a
selected trial cannot be compared (strict); if, for the interruption cause, any trial began or start ended; otherwise if
any selected trial lacks a record; if the folder is missing (interruption with no evidence excepted), lost a file of
its last `R10_SEAL`, or changed since its last recorded comparison; if the first re-run was not started by
`g6_rerun` (no `r10_log`). `g6_rerun.run_reattempt` refuses otherwise (nothing declared), and refuses unless the first re-run is the only
attempt declared over the subset list; it then appends a hash-chained `g6_integrity.REATTEMPT_KIND` line (naming the
first attempt, the causes and the first folder) to the attempt registry **before** `g6_exec.execute` starts the
re-attempt with that declaration. `g6_rerun.compare_runs` takes the folders from the registry (not from the caller),
re-checks the first re-run, uses the re-attempt as the comparison of record and reports both in `reattempt`; the
combined verdict carries `rerun_reattempt` and `rerun_reattempt_statement`. A re-attempt that was not allowed, a
second re-attempt (`REATTEMPT_MAX = 1`) or an undeclared second re-run is a mismatch: the run is INVALID. Outside the
R10 comparison a re-attempt line is a repeat attempt (G-30). Deliberately not listed (`INFERENCE`: each could hide a
difference or follow from an outcome): a missing or hand-edited record, ledger or array; a broken registry chain; a
folder whose integrity checks do not reproduce; a no-record case (G-24 (iv), still open); an interruption after a
trial began. Tests: 12 `test_p204_*` tests in `test_d49_rerun.py` (every allowed cause,
disallowed causes, a differing record still INVALID, an undeclared re-attempt INVALID, a second re-attempt refused,
both scorers agreeing) and the review-fix tests in `probes/test_review_p202_p204_probes.py` (a renamed trial folder,
a deleted first re-run, a begun trial without a record, the original copied over a differing record, a recorded
difference, an undecodable leftover, a first re-run not started by `g6_rerun`, a folder changed after its recorded
comparison: each refused, and INVALID when forced).

**P202-Q3 (G-26): the code keeps "run INVALID" for a real cubie / facelet disagreement; P-202 said "option c".**
`FACT` (`rubiknetic.g6.recolour.recolour_record`; `g6_integrity.colour_problems`; `g6_verdict.evaluate_solve`): two
different events are told apart. (1) The geometric cube rebuilt from the observed moves differs from
`final_observed_state` while the cubie and facelet paths agree: status `STATE_DISCONTINUITY`, the solve fails and the
run is flagged for review and scored (option c, the G-28 c rule). (2) The colour-solved paths disagree with each other
(cubie vs facelets, or the geometric path where it matches the final state): status `PATHS_DISAGREE`, the solve fails
**and** the run is INVALID (`g6_integrity.PATHS_DISAGREE_RULE = "invalid_run"`, option b's effect). So the code is
"c for the geometric case + b for a path disagreement". Why (`FACT` for the first sentence, `INFERENCE` after): both
the cubie and the facelet path are computed from the same `final_observed_state` and the same scramble, so no physical
event can make them disagree; a disagreement means the oracle model or the scoring code is wrong, and then no verdict
of that run can be trusted. Option c as written in the sheet ("geometric case follows G-28") names only case (1); §7.1
already recorded "`PATHS_DISAGREE` now means cubie and facelet paths disagree (a code inconsistency, run INVALID)".
Question: **does P-202's "c" include keeping INVALID for case (2)** (code today), or should case (2) also only fail the
solve (option a for that case)? Recommendation: **keep INVALID for case (2)**: it is triggered by a code fault, not by a
robot outcome, so voiding cannot depend on how a solve went, and a scorer that contradicts itself must stop the run,
not score it. **DECIDED (P-204 (4)(c)): keep INVALID for case (2)** — no code change (`FACT`); the constant's comment
says decided and `test_p204_c_paths_disagree_stays_run_invalid_decided` in `test_d49_integrity.py` checks it.
