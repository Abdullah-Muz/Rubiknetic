# D49 G6: where it stands (2026-12-24; UNSCORED; NOT IN FORCE)

**In one sentence:** the plan and the programs for complete cube solves are ready to wait for G4 and G5; no G6 solve has ever run, and nothing can start by mistake.

**Ready to wait** (written, tested on replayed records, reviewed; nothing on a real solve):
- the plan, draft v3.1 (revision r12, `PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md`)
- the runner, the memory and interruption rule, the go rule, both scorers, the re-run, the verdicts, the hand-over from stage S to stage R
- the compile launcher for the first twelve plans; the list builder for the preparation seeds and the machine checks
- the builder of the registered lists with an independent check; the compile launcher for all other seeds (nothing was compiled)
- one walk through all commands, from preparation to the last verdict (`README.md`, last section)

**Newest state (2027-01-01, branch `g6-integration`):** [the state page of 2027-01-01](../D69_g6_after_round4/G6_STATE_2027-01-01.md): all branches of G6 in one, joined with G4's freeze, every permitted test run.

**Today's robot (since 2026-12-31):** both scorers check the aiming angles from each solve's plan, the adapter refuses records of older robots, and the tests replay tours of round 4. Read twice (`REVIEW_PROGRAMS_2026-12-31.md`, `REVIEW_WHOLE_PATH_2027-01-01.md` in D69).

**Still missing**
| What | Waits for |
|---|---|
| the second half of the camera route: the guarded separate process (built and reviewed, not connected; the one for the compiler is built, and the real compiler loaded in it on 2026-12-26 with the same numbers as outside and compiled one stored plan the same to the last digit: `G6_COMPILER_GUARD_2026-12-24.md`), the pausing tour, the reader, the planner for up to 20 turns, the compiler. The first half (lists without plans, order, binding, both checks, repeat run) is built: `G6_CAMERA_ROUTE_RUNNER_DESIGN.md`, section 6 | G5 |
| the G4 scope words and thresholds in every verdict | the end of G4 (rounds 3 and 4 passed, P-223 and P-289; the words of the scored test are fixed, P-303; frozen on 2027-01-01, P-312; not signed off) |
| rows for G-32 (mark only) and G-9 (3 retries); the texts are in `V31_CODE_STATUS.md` | `main`, which must not change while round 3 runs |
| every open decision, on one page: `G6_DECISIONS_FOR_USER_2026-12-24.md` (details of the registered lists: `G6_OPEN_CHOICES_LISTS_2026-12-24.md`) | the user |
| the switch for restarts (`RESUME_ENABLED`) | a paused tour that gives the same result as one without a pause |
| the other open decisions of draft §9 | the user |

**Next steps, in this order** (one line each with who, how long and what blocks it: [`G6_PATH_TO_FIRST_SOLVE_2026-12-26.md`](G6_PATH_TO_FIRST_SOLVE_2026-12-26.md))
1. G4: planned-fault tours, the scored run and the sign-off (frozen on 2027-01-01, P-312). If G4 fails, G6 waits and its scope is decided again. V3-12 is recorded (G4's cube states are labels: P-305, limitation 18).
2. Rows on `main` for the decisions taken so far (V3-1 to V3-20, G-32, G-9).
3. Open: `test_d49_camera_processes.py` (real processes; first run P-229: one of six cases failed, repaired since). Its repeat was refused. Connect the six parts (`g6_camera_g5.py`) and finish the last items of `PLANNED`.
4. Compile the twelve plans. Machine checks with seed 52010. Then the switch for restarts.
5. One review of the final code. Seven preparation solves. The go rule.
6. Freeze. Stage S, its re-run, its verdict. Stage R, its re-run, the last verdict.

Every run needs the user's own yes to exactly that list. Everything below this line is the older session log.

---

# D49 G6 offline tooling — STATUS (2026-12-22, twenty-fifth session; UNSCORED; DRAFT)

Branch `g6-offline-tools`, worktree `C:\dev\Rubiknetic_wt_g6_offline_tools`. G6 gate: **NOT STARTED** (DECISION_LOG
line 292 on this branch, 293 on `main`); G4 authorised for design and unscored pilots, **not signed off** (line 290;
`main` 291); PR2 ended 2026-12-20 (run state COMPLETE, 7 of 10 tours passed: FAIL under its 10/10 rule, confirmed
by the user); its records are used only in `RELIABILITY_UPDATE_PR2_INTERIM.md` (six tours, seen early, P-203) and
`RELIABILITY_UPDATE_PR2_FINAL.md` (all ten), nowhere in the tooling or tests. **No MuJoCo simulation, compile or rendering has ever run through any file here.** Details: `README.md` (§ in
brackets below).

**G6 gate statement (decision G-31, P-202):** this design (recoloured start, simulator-truth input) does **NOT** meet
the VALIDATION_PLAN G6 gate as written; G6 cannot be signed off on it alone; the gate text is amended only if the user
later asks.

**Twenty-fifth session, 2026-12-22 (code + tests; no simulation; README §37):** the second independent review of
G-24 (iv) b (`REVIEW2_G24_IVB.md`, APPROVE WITH CHANGES) answered in `RESPONSE_REVIEW2_G24_IVB.md`. C1: every G6 run
logs each record in the attempt registry (`run_record` lines; a record left unlogged by a crash is logged at the next
start, `late`), and the verdict (`check_reproduced`, both rules), a resume and rule b's selection check them, so the
consistent deletion of R2-1 is REFUSED / INVALID. C2: `combined_verdict` uses one registry of record; a second one is
INVALID. C3: a stated stop is written only after every check, immediately before the declaration
(`execute(before_declare=...)`); `g6_rerun.py stop` records one without a re-run. R2-6: a resume checks the registry
chain and heads. R2-9: under b an R10 folder must carry `r10_of` / `r10_selection`. The registry-rewrite limit is
stated (`g6_integrity.LIMIT`, draft v2.1 §7.6 / §12, V2.1-13) with an external anchor proposed, not built. The review's
21 tests are in the suite as 21 tests in `test_d49_review2_g24_ivb.py` (moved from `review_tests/`; markers only:
R2-1, R2-3 x2, R2-7 ordinary; R2-1 facts, R2-1 control, R2-6, R2-9 strict xfails, since they assert the behaviour
before the changes); 20 tests in `test_d49_review2_changes.py` (6 crash points between record, LEDGER line and registry
line, each resumed honestly). Tests that emulate an executor-written record by editing a record and its LEDGER line now
also re-log it (`d49_relog_testsupport.py`, test support only), and tests whose re-run used a second registry now use
the original's. `NO_RECORD_RERUN_RULE` stays `"rerun_required"`. Measured full runs: D49 below; D53 101 passed (61 s, max RSS 125 MiB).

**Twenty-fourth session, 2026-12-22 (code + tests; no simulation; README §36):** the independent review of G-24 (iv) b
(`REVIEW_G24_IVB.md`, APPROVE WITH CHANGES) answered finding by finding in `RESPONSE_REVIEW_G24_IVB.md`. F1 (HIGH):
R10 attempts counted per ORIGINAL run (`g6_rerun.r10_guard_problems`); each R10 declaration names its original and
records its selection and rule, checked at comparison; under b "has a record" must agree with the original's ledger,
STARTS chain and record hashes (`original_record_problems`, else refused); a stated stop of the original is recorded
in the attempt registry (`g6_integrity.declare_stop`), after which `g6_exec.execute` refuses every resume and the
verdicts use the recorded stop. F2: b refused unless both G-27 rules are `count_as_failure` (`g27_problems`; also a
docs-consistency test). F3: a short stage lists, states and guards what it passes over. F4: wording; draft v2.1
§7.6 / V2.1-12. The review's 15 tests are in the suite as 15 tests in `test_d49_review_g24_ivb.py` (moved from
`review_tests/`): F2 x2 and F3 now pass as ordinary tests; F1a and F1b, and F1c (which passed before), are strict
xfails with `raises=Refusal` because their set-up step is now refused (companion tests show the refusals and that the
per-original accounting alone gives INVALID). 20 tests in `test_d49_rerun_no_record_b.py`; 15 tests in
`test_d49_docs_consistency.py`. `NO_RECORD_RERUN_RULE` stays `"rerun_required"` until a second independent review. Measured full runs after this session: D49 below; D53 101 passed (61 s, max RSS 125 MiB).

**Twenty-third session, 2026-12-22 (code + tests; no simulation; README §35):** the recommendations are now decision-log
row **P-215** on `main`. (1) **Measured full runs** replace the arithmetic count: at `5275f9b` the whole D49 directory
gave 528 passed, 4 skipped (394 s, max RSS 237 MiB; the arithmetic 525 + 3 was right) and D53 100 passed, 1 skipped;
after this session's changes, measured again: D49 541 passed, 4 skipped (below) and D53 101 passed, 0 skipped (62 s, max RSS 126 MiB; its patch-0004 test now runs). (2) **D53 patch 0004 applied** (G-7, P-215): seeds
52000-52099 and their draw images 752000-752099 + 1000 r (r = 0..5) are `seed_audit.REGISTRY` rows with block tag
`G6-dev-52000`, status **reserved** as P-215's G-7 row states, use / source citing P-215; checked against P-215's
values (block 52000-52999, offset 700000, r ≤ 5, development sub-block 52000-52099), no conflict in the numbers.
One stated difference: D53's plan (README T-5, `s1_trial_list.registry_problems`, D53-L5) expected the G-7 row to flip
the status to `approved-unused`; P-215 says reserved, so the S1 trial-list builder still refuses 52000-52002 until a
later row (e.g. the S1 approval row) flips it. (3) **G-24 (iv) b built** (`g6_rerun.select_for_rerun`, rule
`"next_in_stage_ranking"`): a selected trial without an original record is replaced by the next trial in the same
stage's SHA-256 ranking that has one (record presence only, content never read); the skipped trial stays a failure in
k/N; a stage with no recorded trial keeps rule a there; a substitution is refused while the original run can still
resume; the re-run, the comparison, the re-attempt and the D53 real re-run gate all select through it; the combined
verdict states the substitution (`rerun_substitution_statement`). As P-215 requires, the code default stays
`NO_RECORD_RERUN_RULE = "rerun_required"` until (iv) b is reviewed before the freeze. 13 tests then
in `test_d49_rerun_no_record_b.py` (synthetic folders, FAKE executor). (4) Draft v2.1 §9.3 cites P-215 (V2.1-11).

**Twenty-second session, 2026-12-22 (documents + tests; no simulation; README §34):** every "answerable now" G6
decision of `G6_OPEN_DECISIONS.md` §1 has one recommendation with evidence and a ready-to-paste decision-log row in
`G6_RECOMMENDATIONS_2026-12-22.md` (standing approval P-214 on `main`; the rows are recorded by the coordinator).
Applied to draft v2 as **revision v2.1** (change log V2.1-1..V2.1-10, §9.3; still NOT IN FORCE; v0 / v1 hash-frozen).
The "waiting on PR3" items are unchanged. 3 new tests in `test_d49_prereg_draft.py`; light set run only.

**Twenty-first session, 2026-12-22 (code + documents; no simulation; README §33):** the G4 round-3 decisions
P-209..P-212 (`main`; c1 receives only, PR3 on 28163-28172, 10/10 rule, claim "(c1 one-layer receives only, narrowed
after PR2)") applied to G6. (1) Draft **v2** `PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md` (NOT IN FORCE; v1 kept and now
hash-frozen like v0): hold c1, executor scope, G4 scope phrase beside the recolouring wording, reliability basis,
scramble-length plan, seeds, limitations (change log V2-1..V2-7). (2) Option-B patches **0001, 0002, 0003, 0005
applied** (`DECLARED_HOLD = "c1"`; none depends on the G4 freeze or touches a G4 frozen path); 0004 (it edited v1)
superseded by v2 §3.2. (3) `reliability_c1.py` (6 tests in `test_d49_reliability_c1.py`; output
`results/reliability_c1_2026-12-22.json`): projections from PR2's c1 operations only, 0/141, as ranges (frequentist
ends; Bayesian, uniform and Jeffreys priors), now and after a PR3 pass; e.g. L_s = 10 at the one-sided bound 34.4 %,
predictive 73.8 % [34.6, 98.2] (uniform) / 85.9 % [50.4, 99.9] (Jeffreys). (4) `G6_OPEN_DECISIONS.md` split into
"answerable now" and "waiting on PR3 / the G4 freeze". (5) `S1_PILOT_PLAN.md` §8.

**Nineteenth session, 2026-12-20 (`INFERENCE`; PR2 final, offline arithmetic, no simulation):**
`RELIABILITY_UPDATE_PR2_FINAL.md` (script `reliability_update_final.py`, output
`results/reliability_update_pr2_final_2026-12-20.json`, 7 tests in `test_d49_reliability_update_final.py`) replaces the
interim numbers (the interim note is kept). Per-op failures, all ten PR2 tours: any failure 4/265 = 1.51 % (CP 95 %
0.41-3.82 %), tour-ending 1/265 (the D36 report's 1/255 leaves out the 10 t0 ops); c1 tours 0/141, straddle 4/124
(post hoc). Counts agree with the filled G4 scope brief §1.1a and the D36 report. Projected solve success at PR2 rate,
first / cost-chosen solution: L_s = 10 46.5 / 47.9 %, uniform 22.2 / 25.7 %; 80 % needs a rate of 0.46 % (L_s = 10)
or 0.25 % (uniform), 3.3-6.1× below PR2. Evidence plans under G4 options A, B, E, D in its §5 (no recommendation).

**Twentieth session, 2026-12-20 (offline only; nothing applied, nothing decided):** (1) `OPTION_B_PATCHES/` (README
and five patches, `PROPOSAL`): the diffs that would replace the seed-parity hold rule by one declared hold, c1, in the
runner, the integrity check, the D53 trial-list builder, draft v1 §3.2 / §5.4 and the c1 study's audit, with their
tests; validated in a throwaway clone (each patch applies alone and in order; suites with all five applied: D49 510
passed, 4 skipped; D53 99 passed, 1 skipped), not applied here; they wait for a user decision on G4 option B.
(2) `S1_PILOT_PLAN.md` §7 (new; §1-§6 kept): the final PR2 numbers, the L_s = 8 vs 10 trade-off for the first pilot,
N = 3 / 5 / 10 with machine time, and what G-29 (m = 1) does at these rates (`INFERENCE`; no decision). (3)
`G6_OPEN_DECISIONS.md`: one register of every open G6 decision (G-items, P-202 / P-204 / P-205 follow-ups, new items
from the PR2 numbers), sorted by when it is needed, each with a `PROPOSAL`.

**Twentieth session, part 2, 2026-12-20 (code + documents; no simulation):** G6 uses none of 28151-28199 (reserved
for G4 PR2/PR3 and the G4 reserve; G4 round-3 proposal rev 2, `g4-pr2-rca` `d028661`, on P-208). `g6_exec` refuses
such seeds under every `seed_guard` mode, at load and at execute (`G4_RESERVED_SEEDS`); the real adapter raises
before `scored_tour`; the registry splits 28163-28199 into round 3 (28163-28172) and the G4 reserve (28173-28199);
the old option (i) is withdrawn in the brief, sheet, outline, draft v1 and README (§32). v0 is frozen and keeps its
text; the dated inventory keeps its rows, with a superseding note next to it.

**Nineteenth session, part 2 (`FACT`; G4 option B follow-up, planner only, no compile):** `C1_ONLY_PLANNING_STUDY.md`
(script `c1_only_planning.py`, output `results/c1_only_planning_2026-12-20.json`, 8 tests in
`test_d49_c1_only_planning.py`): the D28 planner has no hold dimension (the hold is B's insertion depth, 14 / 25 mm,
a run parameter; turns are held by A and made at the one-layer depth under either hold; the compiler checks both
depths), so a c1-only allowed set removes 0 of 17 edges. On the 110 D49 development scrambles (880100-880419) every
first and cost-chosen solution is plannable with c1 only (110/110), with the same plans, ops and handoffs as now;
2,933/2,933 pool candidates plannable. Under option B G6 would change only its hold rule (seed parity -> c1).

**Eighteenth session, 2026-12-20 (`FACT`; DEVELOPMENT, not in force):** P-205 (3) robot-cost-aware solution choice prototyped offline (`src/rubiknetic/g6/candidates.py`, `cost_choice.py`, 11 tests in `test_d49_cost_choice.py`, `COST_AWARE_SOLVE_STUDY.md`): among the first solution, further `solve_many` solutions (<= first + 2 moves) and commuting-order variants, all verified in both cube models, the one with the fewest planned ops (planner-only, not compiled). Study on D49 development draws (110 scrambles): mean ops 99.4 -> 89.7 for uniform states, 2-3 fewer for L_s = 8-12; implied solve success (1 - p)^ops at p = 2.0 % 13.5 % -> 16.4 % (uniform). Not used by the runner or verdict; not in `CODE_FILES`. README §29.

**Eighteenth session, part 2 (`FACT`):** the D53 worker's findings fixed (README §30; 9 tests in `test_d49_d53_findings.py`): F-1 rows of a registered G6 block carry a block tag and are not collisions for that block's own trials (`seed_audit.own_block_tags`, `g6_pipeline.draw_collisions(draws, trial_seed)`, `seed_audit.check_block(..., own_block=...)`); F-2 `g6_runner.validate_trials` reports a malformed trial / spec / plan instead of raising; F-3 `g6_integrity.PIN_WHEN_PRESENT` (D53 parent-side files pinned whenever present, `g6_integrity.pinned_code_files`); F-4 the command-line tools use the repository's attempt registry whatever `--base` is (`--attempt-registry` to override) and the S1 Part-2 commands carry `--base OUT_P2`.

**Eighteenth session, part 3 (`FACT`; D53 integration):** branch `g6-s1-tools` (D53 G6 S1 tools at `4beb9ef`, independently reviewed, every finding fixed) merged into this branch with no conflict (README §31). D53 patches applied by hand on this head: 0002 (`seq_tour_adapter.py` and `g4_freeze.py` in `CODE_FILES`, now 12 D49 + 9 package files; they left `g6_integrity.PIN_WHEN_PRESENT`, which keeps the two D53 parent-side files), 0001 and 0003 (`g6_exec.py` smoke / scored and `g6_rerun.py run` take `--approval` and, past the unchanged `REAL_EXECUTION_ENABLED` refusal, call the D53 real-start gates, passing `--attempt-registry` on). `REAL_EXECUTION_ENABLED` stays False. Patch 0004 (T-5 registry rows for 52000-52099) is NOT applied (G-7 open); it was regenerated with the F-1 block tag, status still reserved. Three tests that read `experiments/E9_scored_g4/pilot_r2/` files are now skipped by default (README §31).

**Seventeenth session (`FACT`, fake executor only):** every finding of the independent review
`REVIEW_P202_P204_INDEPENDENT.md` fixed (table in that file): F1 the R10 re-attempt can no longer hide a mismatch
(registry evidence outside the folder, recorded comparisons, strict refusals); F2 attempt registry anchored by a heads
file and a STARTS-line anchor; F3 G-29 needs a FINAL stage-S verdict of the same block and list, re-checked at verdict
time; F4 a geometric colour-path fault is INVALID (strict option); F5 combined CLI prints the gate statement and review
flag; D1-D3 docs match the code; D4 third G4 reason mode A + B + D (`MAPPED_D`). Limit (`INFERENCE`): a consistent
rewrite of registry, heads file and STARTS files is not detected by files alone. README §28.

**Thirteenth session (`FACT`):** the user's decisions P-202 (2026-12-19, `main` commit 085334c) applied to the
pre-registration draft and the code: G-28 / G-26 c (a cube-state discontinuity fails that solve and flags the run
for review; only positive audit evidence voids a run), G-31 b (statement above, in the primary and combined verdicts, the R10 comparison, the abandonment report and the combined CLI), G-30 a (attempt
registry unchanged: it already did this), G-29 b, m = 1 (the runner refuses a scored stage-R start without a stage-S
pass), G-24 (iii) INVALID (a non-identical R10 re-run voids the run). README §25.

**Fourteenth session (`FACT`):** G6 now works under BOTH G4 Appendix A failure-reason mappings, the current one and
the one approved under P-202 (2) for the G4 freeze (`docs/G4_REASON_MAPPING_PROPOSAL.md`, `g4-postpilot-prep`
de3e15f): `g4_reason_mode.py` detects the mapping in use (markers and probes must agree) and holds explicit expected
values for each; the affected tests use them; `test_d49_g4_reason_mapping.py` applies the proposal's criteria.py diff
to a temporary copy and runs the affected checks under both; `g4_reason_mapping_copy_check.sh` runs the whole suite in
a patched copy of HEAD: 422 passed, 3 skipped at `2c533b3`, mapping `p202_2` detected
(`results/g4_reason_mapping_copy_check_2026-12-19.txt`; README §26.1). Three P-202 clarifications written for the user (brief §8.1, sheet), no code
change: P202-Q1 G-29 scope, P202-Q2 an unrecoverable re-run operator error, P202-Q3 G-26 "b + c" (README §26.2).

**Fifteenth session (`INFERENCE`; PR2 interim, 6 of 10 tours, seen early under P-203):**
`RELIABILITY_UPDATE_PR2_INTERIM.md` (script `reliability_update.py`, output
`results/reliability_update_pr2_interim_2026-12-19.json`, 7 tests in `test_d49_reliability_update.py`) updates the G6
reliability figures. Per-op failures (G4 criteria, any failure): PR2 3/150 = 2.0 % (CP 95 % 0.41-5.73 %; 1/150
tour-ending), pooled with D10 9/266 = 3.4 %, D10 6/116 = 5.2 %. Projected full-solve success: 13.7 % (PR2), 3.4 %
(pooled), 0.5 % (D10). 80 % still needs about 9× fewer failures at the PR2 rate. No decision is changed; read-only,
no simulation; SHA-256 of the six PR2 inputs unchanged.

**Sixteenth session (`FACT`):** the user's decisions P-204 (4) (2026-12-19, `main` commit 3b9dfaf; draft, not in
force) applied: (a) G-29 binds scored lists only (code unchanged, now marked DECIDED; a runner test starts a
preparation stage-R list without a stage-S pass and refuses it as scored); (b) one declared R10 re-attempt for the
pre-listed procedural causes `stray_or_partial_file`, `wrong_launch_argument`, `host_interruption_before_first_record`
(`g6_rerun.RERUN_REATTEMPT_CAUSES`), only if no record or array of the first re-run differed; declared in the attempt
registry before it starts; reported in every R10 comparison and combined verdict given a re-run folder; a second re-attempt refused; a real difference still INVALID
(`g6_rerun.run_reattempt`, `g6_rerun.reattempt_problems`, `g6_integrity.REATTEMPT_KIND`; 12 new tests); (c) a
cubie / facelet path disagreement keeps the run INVALID (code unchanged, marked DECIDED). README §27.

## What exists and how it is tested

| Component | Files | Tested how (`FACT`) |
|---|---|---|
| Cube helpers, uniform sampler, recolouring model | `src/rubiknetic/g6/cube.py` | unit tests; two cube models + two independent sticker-paint builds agree (§1) |
| Exact intervals | `src/rubiknetic/g6/stats.py` | against bisection and G4 `criteria.cp_upper` (§1) |
| Scramble → solve → plan specs (C2) | `g6_pipeline.py`, `src/rubiknetic/g6/stage_solve.py` | re-plans the six D10 plans identically; stage solver on 290 symbolic draws, every solution verified in both models (§3, §10.2) |
| Compile driver (S1) | `g6_compile.py` | **fake compiler only**: byte-identical to the 12 committed PR2 plan files with their recorded compile output; `--dry-run` (planner only) end to end (§10.1) |
| S1 launcher | `s1_compile.sh` | **fake compile command only**: 47 tests in `test_d49_s1_compile.py`, every refusal (§16) |
| Verdict (C5) | `g6_verdict.py`, `src/rubiknetic/g6/recolour.py` | D10 records as fixtures: pass/fail = G4 `evaluate_record` (2/6), per-op ledger 6/116 reproduced, D10 2/6 colour-solved (§3, §15.2); a PASS needs `COLOUR_SOLVED`; begun trials without a record count in k/N (§19.2) |
| Record format (review IR-11) | `src/rubiknetic/g6/record_order.py`, `g6_exec.run_job` | `g6.execution_order` lists; key-sorted records and folders score the same in both scorers; old-format / inconsistent order -> solve `[5.1 record-format]` + run INVALID; R10 flags it; 9 tests in `test_d49_record_order.py`, 2 in `test_d49_integrity.py`, probe IR-11 (§23.1) |
| Real-executor adapter contract | `g6_adapter_contract.py`, `REAL_EXECUTOR_INTEGRATION.md` | over the six committed D10 records (read-only): 45 of 46 executor fields derivable (`carry_logs` missing: D10 predates D42), `mem_wait` the only absent runner field, g6 block runner-supplied, `execution_order` / `retry_budget` derivable; `run_job` writes every listed field and changes no executor value; every field the scorers read is listed; frozen `scored_tour` signature by static parse; 8 tests in `test_d49_adapter_contract.py` (§23.2) |
| Run integrity (review R1, R3, R8) | `g6_integrity.py` (reuses G4 `integrity.py` read-only) | mutated fake-run folders: every mapped G4 §5.6 cause, H3 audit evidence, `PATHS_DISAGREE`, record binding, BEGUN log → INVALID; a cube-state discontinuity → solve FAIL + review flag, run scored (G-28 c, P-202); RERUN_REQUIRED; a path disagreement stays INVALID (P-204 (4)(c)); 61 tests in `test_d49_integrity.py` (§19.1-19.3, §19.5, §25; count at HEAD) |
| Independent re-scorer (G-22) and combined verdict | `g6_rescore.py` (stdlib + numpy only), `g6_combined.py` | own facelet model = both oracle models on 300 sequences; draw rules, intervals and threshold copies cross-checked; every fixture run folder agrees; corrupted folders / primary verdicts → RERUN_REQUIRED; found and fixed RS-1 (scramble moves not bound); both scorers list the same discontinuity-flagged trials (compared field, G-28 c); 33 tests in `test_d49_rescore.py` (§20.1; count at HEAD) |
| G6 failure reasons (G-6, `PROPOSAL`) | `g6_reasons.py` | rule table M0-M8 citing record fields and file:line (citation test); D10 derived = expectations committed first (`4cb22ed`) on reason, sub-label, op, secondary; 23 tests in `test_d49_reasons.py` (§20.2) |
| Reproducibility re-run (review R10; G-24 (iii) decided, P-202) | `g6_rerun.py` | **fake executor only**: fixed outcome-blind subset (`sha256_rank_per_stage`, 1 per stage), re-run into a separate folder, every non-host record field and every array bitwise, no tolerance; a deliberately non-deterministic fake -> NOT_REPRODUCED -> combined INVALID (`RERUN_MISMATCH_RULE = "invalid_run"`, as G4 P-188 X-2 b); a selected trial without a record -> RERUN_REQUIRED, never INVALID (G-24 (iv) open); one declared re-attempt for pre-listed procedural causes only (P-204 (4)(b)); 39 tests in `test_d49_rerun.py` (§21.1; count at HEAD) |
| D10 dry verdict (SYNTHETIC) | `d10_dry_verdict.py`, `results/d10_dry_verdict_2026-12-19.json` | full stack on a synthetic six-record folder: 2/6, CP95 [0.043, 0.777], 40 fields compared (report of today's code: `results/d10_dry_verdict_2026-12-23.json`, 47 fields) (`"fields_compared": 40`, regenerated in the thirteenth session: + the G-28 review-flag field), 0 disagreements, combined REPORTED ; 1 test in `test_d49_dry_verdict.py` (§20.3) |
| Stage-R futility rule (G-29 b, m = 1, P-202) | `g6_exec.futility_problems`, `g6_exec.futility_abandonment` | synthetic stage-S verdicts and a fake stage-S run: a scored stage-R start is refused without a REPORTED stage-S combined verdict (stage S only, attempt 1, pinned list) with ≥ 1 PASS, and starts after one; mixed S/R list refused; abandoned R = every trial a never-started failure; a preparation stage-R list is not bound (P-204 (4)(a)); 21 tests in `test_d49_futility.py` (§25) |
| Skipped-draw rule (review R4) | `g6_draws.py` | synthetic summaries / specs: 12 tests in `test_d49_draws.py`; runner refusal and verdict INVALID (§19.4) |
| Runner (C4) | `g6_runner.py` (dry run), `g6_exec.py` (execution path) | **fake executor only** replaying D10 records: kill and two resumes, refusals, compute cap, memory gate, 2-worker pool (§11) |
| Storage ledger (C11) | `src/rubiknetic/g6/ledger.py`, `STORAGE_POLICY_PROPOSAL.md` | ledger from committed D10 arrays matches all 12 record hashes (§1, §3) |
| Seed / draw registry and audit | `seed_audit.py`, `results/seed_audit_*` | 18 tests in `test_d49_seed_audit.py`; inventory found no unregistered use; SEED-1: 34000-34999 withdrawn (G5 34700-34739), proposed block now 52000-52999, checked across every branch (§19.6) |
| Robot-cost-aware solution choice (P-205 (3), DEVELOPMENT, eighteenth session) | `src/rubiknetic/g6/candidates.py`, `cost_choice.py`, `COST_AWARE_SOLVE_STUDY.md` | symbolic only: pool deterministic and verified in both cube models when no time bound is hit, tie-breaks, cost model reproduces three committed S0 specs, never worse than the first solution, CLI refuses draws outside 880000-880999; study `results/cost_aware_solve_study_2026-12-20.json` (planner-only, not compiled) (README §29) |
| C13 throughput probe | `c13_probe.sh`, `c13_analyze.py`, `run_logged.sh` | synthetic logs and fake tours only; clean-tree check refuses when git cannot read the tree (git.exe fallback), tested in a fake checkout (§12, §18.1) |
| S0 offline dry run | `s0_dryrun.py`, `s0_dryrun/` | 10 stage-S specs (draws 938000-938009, offline planning only): 46-55 ops, mean 49 (§15.3) |
| Documents | outline, decision brief G-1..G-33 (the single open-decision list; id map brief §6), pre-registration draft v0 (unchanged) and **v1** (ninth session: change log, G-id placeholders, every number cited; README §21.3), the one-pager `G6_FOR_THE_USER.md` (README §21.4), its review `REVIEW_DRAFT_v0.md` (4 High, 12 Medium, 16 Low findings; status per finding in its §4: all 4 High fixed), C9 design, storage policy | wording test for the draft v0 (§17); review §18.3, fixes §19 |
| S1 pilot plan, fake-mode recorder (twelfth session) | `S1_PILOT_PLAN.md`, `s1_pilot_dryrun.sh`, `s1_pilot_dryrun/` | recorder run once on 2026-12-19 (about 50 s, no MuJoCo): launcher refusals R1 / R2, fake-checkout happy path, compile `--dry-run`, spec verify, runner dry runs, refused real start / re-run, FAKE-executor verdict chain; not part of the pytest suite (README §24.3) |
| G4 reason-mapping readiness (fourteenth session; P-202 (2)) | `g4_reason_mode.py`, `g4_p202_2/` (proposal parts A, B, SHA-256 pinned), `g4_reason_mapping_copy_check.sh` | mapping detection (part A alone refused); D10, stop-rule, part-B order, dry-verdict and citation checks with the patched copy swapped in and with the criteria in use; worktree criteria.py checked unchanged; 43 tests in `test_d49_g4_reason_mapping.py`; whole suite in a patched copy (README §26.1) |
| Docs-code consistency (twelfth session) | `test_d49_docs_consistency.py` | 15 tests in `test_d49_docs_consistency.py`: every `file:line` citation in draft v1, the brief, the one-pager, STATUS, README, `REAL_EXECUTOR_INTEGRATION.md` (and the decision sheet / S1 plan) registered with a token that must stand on the cited line; quoted `NAME = value` against the code; backticked `module.attr` and file names; one G-id list; per-file and suite test counts (whole-directory runs); pinned-file count; dry-verdict field count; two self-tests (README §24) |

**Tests:** `PYTHONPATH=<worktree>/src OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B -m pytest -q -p
no:cacheprovider -o addopts="" experiments/D49_g6_offline` → **598 passed, 4 skipped, 7 xfailed** measured (full directory run) in the twenty-fifth session, 2026-12-22, 401 s, max RSS 237 MiB (the xfails: the first G-24 (iv) b review's F1a, F1b, F1c, whose set-up steps the F1 fix refuses, and the second review's R2-1 facts, R2-1 control, R2-6 and R2-9, which assert the behaviour before C1 / R2-6 / R2-9; twenty-fourth session: 561 passed, 4 skipped, 3 xfailed, 323 s; the skips: the opt-in slow test and 3 tests that read pilot_r2 files, skipped unless `RUBIKNETIC_READ_PILOT_R2=1`: 1 in `test_d49_seed_audit.py`, 2 in `test_d49_compile.py`; twenty-third session: G-24 (iv) b, 13 new tests; D53 patch 0004 applied; 528 passed, 4 skipped measured at `5275f9b` before it; twenty-second session: revision v2.1 and the recommendations, 3 new tests in `test_d49_prereg_draft.py` (its quoted 528 was arithmetic, 525 + 3, and the twenty-third session's measured run confirmed it); twenty-third session: 541 passed, 4 skipped measured; twenty-fourth: the review's 15 tests adopted, 7 new author tests, 1 new docs-consistency test; c1 reliability: 6 tests in `test_d49_reliability_c1.py`; draft v2 and the v1 hash: 5 more in `test_d49_prereg_draft.py`; the pinned-file check now runs for v1 and v2; 513 passed, 4 skipped after twentieth session part 2; G4 block 28151-28199 refused: two new `test_d49_exec.py` tests and one new `test_d49_seed_audit.py` test; 510 passed, 4 skipped after nineteenth session part 2; PR2 final reliability: 7 tests in `test_d49_reliability_update_final.py`; c1-only planning: 8 tests in `test_d49_c1_only_planning.py`; 502 passed, 4 skipped after part 1; 495 passed, 4 skipped after the eighteenth session part 3; 498 passed, 1 skipped after part 2: P-205 (3) cost-aware choice: 11 tests in `test_d49_cost_choice.py`; D53 findings: 9 tests in `test_d49_d53_findings.py`) (489 after part 1; 478 in the seventeenth session: fixes for the independent review `REVIEW_P202_P204_INDEPENDENT.md`: its 7 strict-xfail probes F1-F5 now pass as ordinary tests, with 10 more, 17 tests in `probes/test_review_p202_p204_probes.py`) (445 + 7 xfailed in the sixteenth; 431 in the fifteenth; 424 in the fourteenth; 395 in the thirteenth; 369 + 1 xfailed in the twelfth; 356 in the eleventh; 349 after IR-11; 337 + 2 xfailed in the tenth, 312 + 6 xfailed in the ninth, 287 in the eighth, 234 at `8584df4`; review probe IR-4 now passes as an ordinary test under G-28 c (P-202); IR-11 fixed (README §23.1); the skip is the opt-in slow
test, `RUBIKNETIC_SLOW=1`), about 3-4 min in WSL.

## Untested against real simulation (needs MuJoCo; nothing here has run it)

- Whether a real G6 solve re-runs bit-identically (the R10 rule assumes it; G4 evidence covers 9-22-op prefixes).
- A real compile of any G6 plan (time per op, failure rate, whether `MAX_EXPANSIONS = 400` suffices at 50-100 ops,
  peak RSS, the fork pool with the real `compile.py`) — `g6_compile.py`'s `run_compile` real path, `s1_compile.sh`.
- `g6_exec.py`'s real adapter `SeqTourG6Executor`, artifact hashing, `environment()`, real record contents and sizes
  at solve length, a real out-of-memory kill, the per-solve wall cap inside a tour.
- The adapter contract against a record of the CURRENT executor: the only committed records readable here are D10
  (`e3fa63b`, before D42), so `carry_logs` and the D42 `online_rules` keys that a scored G6 record must carry (P-197)
  were never mapped; no record of a 50-100-op tour exists (size, memory: the executor holds the whole trace until the
  end). `REAL_EXECUTOR_INTEGRATION.md` §5.
- Every G6 time, memory and disk figure (extrapolated from six-move D10 tours, D48 model).
- The C13 probe (never run); C9 (design only).

## What may run after PR2 ends (each needs the user's approval; `PROPOSAL`)

1. **S1 compile** of the 10 S0 specs: `bash experiments/D49_g6_offline/s1_compile.sh --approval P-NNN
   --confirm-compile <OUTDIR>` (refuses before `PILOT_DONE` exists, while any G4 job runs, on a dirty tree, without a
   G6 approval row); ≈ 3.2-4.3 CPU-h, 1.3-1.7 h wall on 3 workers (`INFERENCE`). Re-plan and re-pin the specs first if
   the PR2 RCA changes the compiler. Decision brief G-12.
2. **C13 throughput probe** on one approved machine-day after the PR2 report (§12; brief G-10).

## What runs only after G4 sign-off

Proposed first real G6 activity: `S1_PILOT_PLAN.md` (twelfth session; `PROPOSAL`): Part 1 = the S1 compile below, Part 2 = three stage-S solves from dev seeds 52000-52002 at c = 1 + one R10 re-run; about 4.2-5.6 CPU-h of compile and 14-16 h quiet / 19-22 h busy wall (`INFERENCE`); gated on G4 sign-off, sheet sections A / B and six tool gaps (T-1..T-6); every command dry-run in fake mode by `s1_pilot_dryrun.sh` (transcript `s1_pilot_dryrun/transcript_2026-12-19.txt`).

1. C6 seed-guard and C7 retry-budget routes applied (brief G-9); the G4 freeze commit pinned for G6 starts and the
   adapter contract test re-run there (G-33); one current-executor record (approved dev-seed S2) through
   `contract_report`; then `REAL_EXECUTION_ENABLED` may be enabled for G6 preparation runs.
   Post-freeze decisions from the integration design (`REAL_EXECUTOR_INTEGRATION.md` §4; none needs a G4 change for a
   G6 *check*, each is operational): PFD-1 seed admission and PFD-2 retry budget (G-9), PFD-3 per-solve wall cap
   inside a tour (G-32, new), PFD-4 partial solve through the runner (G-13), PFD-5 in-tour checkpoint (G-16), PFD-6
   freeze pin (G-33, G6-side only).
2. S2 partial solve (seq_tour command line, dev seed), S3a stage-S and S3b stage-R first solves, the multi-solve pilot
   (brief G-13..G-15).
3. The open decisions of G-1..G-33 of the decision brief (P-202 decided G-24 (iii), G-26, G-28, G-29, G-30, G-31) (PH-1..PH-26 of `PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md` §9.2 map
   onto them, brief §6; the code implements the strictest option of G-8, G-25..G-28 as named constants until
   decided; G-22 option b, the independent re-scorer, is now built), the open review item R14
   (registry exemption; review §4; R10's re-run tool is built, its subset rule is G-24), reviews, DECISION_LOG row,
   freeze (`G6_FROZEN`), then the registered block.

## Tenth session: independent review of draft v1

`REVIEW_DRAFT_v1_INDEPENDENT.md` (3 High, 6 Medium, 5 Low) handled; status per finding in its §5 (README §22). Code:
registered-list pin + run-attempt registry (IR-2), per-stage k/N in both scorers (IR-3), no solver at verdict time
(IR-6), no rate while INCOMPLETE (IR-8), R10 no-record cases RERUN_REQUIRED never INVALID (IR-10), slip scenario stated
in every verdict (IR-4), H3 on aborted records with data (IR-13), re-scorer independence stated (IR-7). Decisions added:
G-29 (futility), G-30 (repeat attempts), G-31 (gate text), G-24 (iv); G-26 / G-28 written up (brief §7).

## Open decisions

One list: `G6_DECISION_BRIEF_DRAFT.md` G-1..G-33 (G-32, G-33 added in the eleventh session); condensed and sorted by when each answer is first needed (before S1 / before the first G6 start / before the freeze / later) in `G6_DECISIONS_SHEET.md` (twelfth session; G4-touching ones marked); §6 there maps every Q-, D48 D-, brief D-, PH- and review R-id
to it (README §18.4). **Decided (P-202, 2026-12-19), code now:** `H3_DISCONTINUITY_RULE = "fail_solve_and_flag"`
(G-28 c: solve FAIL + review flag), recolouring status `STATE_DISCONTINUITY` and `PATHS_DISAGREE_RULE = "invalid_run"`
for a cubie / facelet disagreement only (G-26 c), `RERUN_MISMATCH_RULE = "invalid_run"` (G-24 (iii)),
`FUTILITY_MIN_STAGE_S_PASSES = 1` (G-29), `REPEAT_ATTEMPT_RULE = "invalid_repeat"` (G-30, unchanged), the G-31
statement in every verdict. Code behaviour under the open ones (strict defaults): `NO_RECORD_RULE`,
`NEVER_STARTED_AT_END_RULE` = failure in N (G-27); `S1_PASS_RULE = "all"` (G-25); harness compile exception not a permitted skip (G-8); `aggregate` INVALID when
the trial lists do not cover the registered list exactly once (C-1); G6 primary reason = `g6_reasons` rule table, G4
table secondary (G-6); combined verdict RERUN_REQUIRED on any primary / re-scorer disagreement (G-22); R10 subset = 1 trial per stage by
SHA-256 rank under a fixed key, a missing original record = not reproduced (G-24 (i), (ii)). Tenth session: `SCORED_REPEAT_START_RULE = "refuse"`, `REGISTERED_LIST_SHA256 = ()` (G-30); `NO_RECORD_RERUN_RULE = "rerun_required"`
(never INVALID; G-24 (iv) open); k/N never pooled across stages. Eleventh session: `RECORD_FORMAT_RULE = "invalid_run"`,
`OLD_FORMAT_RULE = "reject"`, `KEY_ORDER_COMPARED = True` (IR-11, not a user decision); per-solve wall cap = flag only
(G-32 option a).

**P-202 clarifications for the user (fourteenth session; brief §8.1, sheet):** P202-Q1 confirm G-29 binds scored
lists only (code today); P202-Q2 a re-run folder that fails its own integrity check voids the run and G-30 forbids a
second re-run, so an operator slip is unrecoverable (recommended: one declared technical re-attempt for a closed list
of procedural causes when no record / array mismatch was found; not built); P202-Q3 G-26 code = STATE_DISCONTINUITY
(solve FAIL + flag) for the geometric case and run INVALID for a real path disagreement (recommended: keep).

## Not done / not claimed

No seed block, threshold, cap or stage is registered; nothing here is a validated result; no frozen path, main-tree
file, decision-log row, master-spec or validation-plan text was changed (P-202 was recorded on `main` by the user's
session, not here).
