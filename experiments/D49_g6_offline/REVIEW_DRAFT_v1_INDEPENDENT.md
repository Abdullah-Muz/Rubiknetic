# Independent review of the G6 pre-registration draft v1 and its D49 tools (UNSCORED; REVIEW DRAFT)

Reviewer: an independent referee who had not worked on G6/D49 before, reviewing cold on 2026-12-19. Material: branch
`g6-offline-tools`, head `3e8eb12`: `PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md` ("v1"), `G6_FOR_THE_USER.md` ("the
one-pager"), `G6_DECISION_BRIEF_DRAFT.md`, `STATUS.md`, README and the code it describes. Context (read-only):
`docs/VALIDATION_PLAN.md`, `CLAUDE.md`, `docs/DECISION_LOG.md` (this branch, plus P-201 from `main` `3a52572`),
the G4 revision-3 candidate (`g4-freeze-prep:experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`, "G4 rev3").
I wrote §1-§3 **before** reading `REVIEW_DRAFT_v0.md`; §4 compares afterwards.

Method and limits: code read; test suite run (`312 passed, 1 skipped`, 152 s, WSL); probes with the FAKE executor
only, in `probes/test_review_v1_probes.py` (6 probes, each `xfail(strict=True)` with its finding id; run with
`--runxfail` to see each fail at the asserted line). No MuJoCo simulation, compile or rendering; no code fixed; no
frozen path touched; no `pilot_r2/run/` or `logs/` file read. Labels: `FACT` (code, test or probe output),
`INFERENCE`, `PROPOSAL`.

## 1. Summary

| Severity | Count | Ids |
|---|---|---|
| High | 3 | IR-1, IR-2, IR-4 |
| Medium | 6 | IR-3, IR-5, IR-6, IR-7, IR-9, IR-10 |
| Low | 5 | IR-8, IR-11, IR-12, IR-13, IR-14 |

The bookkeeping (ledger, BEGUN log, binding, denominator cover check C-1) is careful, and in about two hours of trying I
could not make the verdict score a failed solve as a PASS. Probes on `aborted`, `harness_error`, `harness_exception` and
`void` records all fail the solve; every PASS needs the plan's turn ops = the solution = the observed moves, and the
final oracle state = X⁻¹. The serious problems sit one level up: what a G6 "pass" can honestly claim (IR-1), what happens
to runs that are voided or repeated (IR-2, IR-4), and how the reported rate is formed (IR-3, IR-5).

## 2. Findings

### IR-1 (High): the recoloured-start, simulator-truth G6 would meet the VALIDATION_PLAN G6 gate only by reinterpreting it, and the draft does not say a gate-text change is needed

- `docs/VALIDATION_PLAN.md:97` "System **observes**, plans and executes"; `:102` pass = "independently verified
  **solved states**". In v1 the cube's physical state ends at X⁻¹, not solved (v1:195-196, "the physical cube's own
  colours end scrambled"). The executor is given X from the registry and the plan offline: nothing observes a
  scrambled cube (v1:89, "simulator-truth t0 until G5"; ⟦G-14⟧ covers only *preparation* runs, brief line 60). The
  registered blocks (v1 §4) are not said to need G5.
- "Independently verified" rests on three code paths over the **same** oracle reading (`recolour.py:14-21`): the cubie
  path and the facelet path re-express one permutation, and the geometric path is built from the observed moves and is
  only used if it equals `final_observed_state` (`recolour.py:160-167`). They check the code against itself, not the
  physics against an independent observer. v1:78 (H4 "colour-solved by three paths") and the one-pager ("an independently
  written second scorer") read as stronger verification than this is.
- v1 §1.2 (lines 84-93) maps all five G6 items and the pass line to criteria as if G-1 a satisfies them. G-1 is listed as
  a wording decision (brief line 47), not as a change to the gate. `CLAUDE.md` requires scope changes to be proposed and
  recorded in DECISION_LOG, and also requires isolating privileged state at final evaluation.
- `INFERENCE` (reader risk): physically a stage-S solve is a G4-type tour of a 10-move random-walk sequence. With the
  target length equal to L_s, the solver usually returns the inverse of the scramble moves. A stage-R solve is a tour of
  about 20 moves. A reader could read "full-cube solve" as "solved a scrambled cube" despite the forbidden-phrase list.
- **Fix (`PROPOSAL`):** add a §1.2 row "pass-line interpretation". Either (a) a VALIDATION_PLAN G6 amendment approved by
  the user and logged before the freeze ("colour-solved (recoloured start)" counts as "solved state" for G6 v1; "observes"
  deferred to G5 integration), or (b) v1 states that items 2 ("observes") and the pass line are **not** met by v1 and G6
  cannot be signed off on v1 alone. Reword H4 to "three code paths over one oracle reading". Say in the one-pager that
  the physical task equals a long G4 tour.

### IR-2 (High): no rule for repeat attempts, and the registered list is not pinned in code, so best-of selection across run folders is undetectable

- G4 decided (P-188 D-6 a, G4 rev3 lines 1084-1091): every attempt and its verdict are reported, there is no best-of
  selection, scored seeds are not re-run after a fix, and a re-attempt needs a new revision and a fresh sub-block. v1
  has no counterpart. §5.4 (v1:245-254) says what makes a run INVALID / RERUN_REQUIRED but never what happens next.
  §7.9 only points to v0's deviation rules.
- `FACT` (code): `g6_integrity.integrity` compares the manifest with whatever `registered` document the operator passes
  (`g6_integrity.py:244-259`). No SHA-256 of the registered list from the freeze commit is checked, although v1 §2.1
  (v1:122-124) lists "the trial list" as pinned. Nothing links two run folders.
- **Probe IR-2** (`test_ir2_second_attempt_folder_is_not_detected`): a second run folder over the same registered list
  is REPORTED with no mention of the first.
- Combined with IR-4 and IR-10 (INVALID causes that track outcomes), "re-run after INVALID" is a selection on results.
- **Fix:** adopt P-188 D-6 a for G6: every run folder over a registered block is reported with its verdict, and an
  INVALID or abandoned run's seeds are spent. Pin the registered list's SHA-256 in the freeze commit and check it in
  `integrity()` (INVALID on mismatch). Make the runner refuse a first start when the block's seeds already appear in
  another run folder or in `seed_audit.REGISTRY` as used.

### IR-3 (Medium): k/N is pooled over all trials in a folder; v1 promises it per stage

- v1:261 "k/N per stage", v1:272 "stages never pooled", v1:75 "H1 … per stage". `FACT`: `g6_exec.run_verdict` calls
  `V.aggregate` once over every manifest trial (`g6_exec.py:571-595`). `aggregate` (`g6_verdict.py:379-461`) and
  `g6_rescore.rescore` (`g6_rescore.py:1004-1011`) have no notion of stage. Yet `g6_rerun` groups by stage inside one
  registered list (`g6_rerun.py:80`, `:116-142`), which assumes S and R can share a folder. v1 never says whether S and
  R are separate run folders.
- **Probe IR-3** (`test_ir3_verdict_reports_per_stage`): the aggregate has no per-stage entry.
- A pooled S+R rate would overstate the random-state rate (`INFERENCE`: at D10's per-op rate, P(success) is about 7.4 %
  for a 49-op solve and 0.55 % for a 98-op solve).
- **Fix:** either register one folder per stage (and say so in §4), or aggregate per `STAGE_KEY` in both scorers, with
  H1 per stage, and compare the per-stage fields in `compare`.

### IR-4 (High): a physical slip voids the whole run (twice), labelled as a hidden-reset or oracle-model fault; the "strict default" removes failures from the record instead of counting them

- `FACT` (probe IR-4, `test_ir4_unobserved_slip_fails_the_solve_not_the_run`): in a clean two-trial folder, a passing
  record's `final_observed_state` was changed to one extra quarter turn after the last observed move, which is what an
  unobserved layer slip or drop during a final release would leave. Ledger kept consistent. `integrity()` → **INVALID**
  with two causes: `H3 violation: cube-state discontinuity at the end` (`g6_integrity.py:131-151`, `:99`) **and**
  `recolouring PATHS_DISAGREE (oracle-model inconsistency …)` (`g6_integrity.py:185-193`). The second arises because
  `recolour_record` sets PATHS_DISAGREE whenever the geometric cube from the observed moves ≠ `final_observed_state`
  (`recolour.py:161-171`). That is exactly the slip case, not a model inconsistency.
- G4 judges "state = symbolic expectation" as a per-turn **trial** criterion (G4 rev3 line 854). G6 makes it a
  **run** cause. The comment at `g6_integrity.py:95` ("the STRICTEST option … never counts a failure as a success")
  misses the other effect: an INVALID run "reports no rate" (v1:251), so a genuine manipulation failure takes every
  other result of a 30-solve, 8-12 machine-day block out of the reported record. Together with IR-2 this invites a
  re-run. The one-pager ("any sign of a hidden reset or bookkeeping fault voids the run") does not tell the user that
  a physical slip does too.
- **Fix:** take G-26 and G-28 to the user with this probe. Recommend: a state discontinuity with clean edit / model
  audits **fails the solve** (reason e.g. `CONTACT_SLIP` / `ILLEGAL_CUBE_STATE`), and the run is INVALID only with
  positive audit evidence. Make PATHS_DISAGREE mean "cubie and facelet paths disagree" (code inconsistency), and report
  geometric ≠ final as a physical discontinuity, not as PATHS_DISAGREE.

### IR-5 (Medium): no futility or feasibility rule; at the D10 rate stage R is expected to give 0 successes over 8-12 machine-days

- v1:213 "R starts once S is complete, whatever its k"; v1 §6.2 sizes N_R = 30 from the cap. `INFERENCE`
  (computed from v1:50's numbers): per-op 6/116 → P(solve) = 0.55 % at 98 ops, so P(≥ 1 pass in 30) = 15 %. Stage S at
  49 ops: 7.4 % per solve, 79 % for ≥ 1 in 20. v1 discloses "reliability is the binding constraint" (v1:52) but makes
  no rule from it.
- **Fix:** pre-register a futility rule, decided before S: e.g. R is run only if S gives ≥ m passes, otherwise R
  becomes a stated abandonment. Never-started trials then count as failures under G-27, so the rule cannot inflate a
  rate. State the expected k under the D10 rate next to N.

### IR-6 (Medium): the verdict re-runs a wall-clock-limited solver; a verdict-host time-out fails a solve the robots completed

- `g6_verdict.g6_tour` recomputes the scramble through `PIPE.make_scramble` (`g6_verdict.py:252-260`). For
  `uniform_state` that calls `solve(x, max_length=30, timeout_s=30.0)` (`g6_pipeline.py:122-125`), whose time-out is
  wall time (`cube_solve/solver.py:19`, `:287`). Only the cubie state is compared afterwards (`g6_verdict.py:257`), and
  `uniform_random_state(draw)` alone fixes it, so the solver call adds nothing to the check. v1:224 (R28) turns a
  time-out into a failed solve. The verdict therefore depends on the load of the host that runs it: it is not
  deterministic, and it can disagree with the re-scorer, which does not solve (`g6_rescore.py:316-345`), giving
  RERUN_REQUIRED.
- **Probe IR-6** (`test_ir6_verdict_does_not_depend_on_a_wall_clock_solver`): a time-out turns a passing record into
  FAIL (`5.4 scramble`).
- **Fix:** compare `uniform_random_state(draw)` with the recorded cubie. Check the recorded `moves` against the cubie
  (already done at `g6_verdict.py:244-246`) without re-solving. Drop R28's "fails the solve" and make a time-out
  impossible at verdict time.

### IR-7 (Medium): the "independent" second scorer has the same author and shares design decisions, so its agreement is weaker evidence than claimed

- `g6_rescore.py` shares no code (static test), but it was written in the same D49 sessions from the same draft. It
  copies the primary's design choices: pooled k/N (IR-3), tid-keyed bookkeeping, the same denominator rules, and the
  same omission of out-of-scope families (`g6_rescore.py:85`, `:1063-1066`). A primary false PASS in `8 thresholds`,
  `5.1 hidden-reset` or `5.3 handoff-pose` cannot be caught (v1:327-329). One-pager: "an independently written second
  scorer"; v1 ⟦G-22: b⟧ registers the combined verdict.
- **Fix:** describe it as "a second implementation by the same team (code-independent, not author-independent)". List
  the uncovered families next to every combined verdict. If G-22 b is meant as G1/G2-style independence, have someone
  who has not read the primary write it from the registered text.

### IR-9 (Medium): S1 timing and draws conflict with P-201 and with v1 §3.4

- P-201 (3) (`main` DECISION_LOG line 280, approved 2026-12-19, not on this branch): after PR2 comes the D36 report,
  then merges, D-3 smoke tours, then D45 stage 0; **one MuJoCo job at a time**; `g6-offline-tools` is merged only after
  the G4 freeze. The one-pager's step (2) ("S1 compile … if not already done after PR2 ends") and brief G-12 ("after PR2
  ends") do not reflect that queue. v1 cites DECISION_LOG only up to line 292 of this branch, which lacks P-201.
- S1 compiles the S0 specs on draws 938000-938009 (`s1_compile.sh:4`, `:69-78`). v1:172 lists "S0 draws 938000-938009
  and seeds 38000-38009" as "never used by G6". v1:158-159 then reads S1's pass line next to "all registered plans",
  which mixes a feasibility compile with registered plans.
- **Fix:** rebase or cite P-201; make G-12 "after P-201's queue, one MuJoCo job at a time". Say explicitly that the S1
  plans are feasibility-only and never simulated for G6, or remove them from the "never used" list.

### IR-10 (Medium): R10 "missing original record" makes an honest failure void the run under the recommended severity

- `g6_rerun.py:81` `MISSING_ORIGINAL_RULE = "not_reproduced"`; `:301-306`; tested by
  `test_d49_rerun.py:252-265`. With ⟦G-24 (iii)⟧ = `invalid_run` (recommended at v1:346, the one-pager and brief), a
  selected trial that was begun but left no record (MemoryError / OSError interruptions until `MAX_STARTS`, which v1
  counts as a **failed solve**, v1:255) makes the run **INVALID**. That depends on the trial's outcome, while the subset
  is supposed to be outcome-blind (v1:334-337). A harness-exception record must also re-run bit for bit, including its
  traceback text, which contains paths.
- **Fix:** a selected trial without an original record is reported as "not reproducible (no record)", and the next
  trial in the SHA-256 ranking of that stage is re-run. Exclude traceback text from the bitwise comparison, or compare
  only exception type and op.

### IR-8 (Low): an INCOMPLETE aggregate still carries a rate and an exact interval

- `g6_verdict.py:422-431`: `solve_success` is computed whenever n > 0, unless the status is INVALID / RERUN_REQUIRED.
  **Probe IR-8:** after `stop_after=1`, status INCOMPLETE with `n_started` 1, `k_success` 1, point 1.0 and an
  interval. A partial-run rate could be quoted. **Fix:** omit `solve_success` and `per_op` rates while INCOMPLETE (as
  for INVALID).

### IR-11 (Low): execution order is read from JSON key order; R10's comparison ignores key order

- `hidden_reset` uses the order of `phases` keys (`g6_verdict.py:181-186`), and `recolour._observed_moves` and
  `state_discontinuities` use `turn_logs` order. **Probe IR-11:** a key-sorted (canonical) copy of the passing record
  FAILS and shows 10 H3 "violations". `g6_rerun.leaf_diffs` compares dict keys sorted (`g6_rerun.py:198-200`), so two
  records with different verdicts can be REPRODUCED. Not exploitable while the runner keeps insertion order, but fragile:
  RFC 8259 objects are unordered, and test helpers already re-serialise with `sort_keys=True`.
- **Fix:** record an explicit ordinal per phase / turn log, or a list. Compare key order in R10.

### IR-12 (Low): H1 "uninterrupted" is neither defined nor checked

- v1:75 and VALIDATION_PLAN:99 say "uninterrupted". A trial re-run from t0 after an interruption (BEGUN count > 1,
  `g6_integrity.attempts`) counts for H1 like any other. **Fix:** define it (e.g. "the record's tour ran from t0 to the
  end in one process; earlier attempts are listed") and report attempts beside each H1 solve.

### IR-13 (Low): H3 is skipped for any record that carries `aborted` / `harness_error`, even when it has tour data

- `g6_integrity.py:121-122`, `:186-187`. The solve fails (probe in my scratch work: `[5.1 harness]`), but a hidden-reset
  trace inside such a record is not a run cause. **Fix:** exempt only records without `phases` / `turn_logs`.

### IR-14 (Low): solution provenance is not pinned to a single logged solver invocation

- v1:150-152: "the recorded solution is authoritative", and 13/40 random states time out (v1:57), so re-running the
  pipeline can give another solution. Nothing forbids re-running the solver for a draw until a plan compiles, or a
  shorter one appears. That is a pre-freeze, outcome-blind but difficulty-shifting choice that would bypass the
  r + 1 skip rule. **Fix:** the pipeline runs once per draw in a logged, hashed batch, and the compile summary
  binds solution + time-out flags. A second invocation is a deviation.

### Checked and found sound (`FACT`)

Denominator cover check C-1 (`g6_verdict.py:396-409`); NO_RECORD counted as failure; tid uniqueness across exps
(`g6_runner.py:145-158`); record ↔ trial binding incl. every scramble field (RS-1); PASS requires `COLOUR_SOLVED`;
fault records fail; stored `pass` → INVALID; stats: 6/116 one-sided upper 9.95 %, 5/5 → 54.9 %, 14/14 → 80.7 %,
59/59 → 95.0 %, the 0.70 / 0.23 / 0.052 % per-op figures and "D10's 5.2 % gives about 0.5 %" all recompute correctly.

## 3. Proposed order

IR-1 and IR-2 before any freeze text. IR-4 (G-26 / G-28 with the probe) and IR-5 as user decisions. IR-3, IR-6, IR-8
and IR-10 as code changes with tests. The rest in the next revision.

## 4. Comparison with `REVIEW_DRAFT_v0.md` (written after §1-§3)

v0 reviewed draft v0 before the integrity, BEGUN, binding, skipped-draw, re-scorer and R10 code existed. Its four
High findings (R1-R4) are fixed in code, and I found no way round those fixes (§2 "Checked and found sound").

| This review | v0 | Relation |
|---|---|---|
| IR-1 gate reinterpretation (recolouring, "observes", "independently verified") | R13 ("nontrivial") only | **new** |
| IR-2 repeat attempts / registered list not pinned | — (R11 is a different post-hoc branch) | **new** |
| IR-3 stages pooled in k/N | — | **new** |
| IR-4 physical slip → run INVALID, mislabelled PATHS_DISAGREE | R5 asked for *one* behaviour; the fix chose `invalid_run` | **new**: the side effect of the R5 fix (failures leave the record) was not seen |
| IR-5 no futility rule | R11 (fix: "R runs whatever its k") | **new**, and qualifies R11: a pre-registered futility rule is not post hoc |
| IR-6 verdict re-runs a wall-clock solver | R28 (proposed comparing `uniform_random_state` directly) | **overlap**; the applied fix (time-out fails the solve) went the other way and leaves the verdict non-deterministic |
| IR-7 re-scorer not author-independent; scope gaps | R8 (integrity step independence) | **new** for the re-scorer (the gaps are disclosed at v1:327-329) |
| IR-8 INCOMPLETE still reports a rate | R24 (INCOMPLETE wording) | **new** |
| IR-9 S1 vs P-201 queue; S0 draws "never used" | R15 (S1 pass line) | **new** (P-201 is dated after v0) |
| IR-10 R10 missing original → INVALID under (iii) | R10 (no code then) | **new** |
| IR-11 JSON key order carries execution order | — | **new** |
| IR-12 "uninterrupted" undefined | R27 (interruptions as selection) | partly overlapping, **new** on H1 |
| IR-13 H3 skipped for `aborted` records with tour data | — | **new** |
| IR-14 solution provenance / regeneration | R12 | **overlap** (still open under G-4) |

v0 items I did not raise and still consider valid: R25 (headline interval), R26 (seeds checked only against
`seed_ranges`), R29 (k/N conditional on compilable draws; v1 §12 should say it in the result text, not only in the
limitations).

## 5. Status per finding (tenth session, 2026-12-19; added by the D49 worker, not by the reviewer)

Branch `g6-offline-tools`. Suite after the fixes: **337 passed, 1 skipped, 2 xfailed** (was 312 / 1 / 6). Probes: IR-2,
IR-3, IR-6 and IR-8 now pass for the stated reason and are ordinary tests (xfail removed); IR-4 and IR-11 stay
strict-xfail (a user decision and a record-format change). Fake executor only; no simulation, compile or rendering.

**Thirteenth session (2026-12-19), after the user's decisions P-202 (`main` commit 085334c):** IR-1, IR-2, IR-4, IR-5
and the severity part of the R10 rule are now **decided** and applied (rows below, "thirteenth session"); probe IR-4
passes as an ordinary test (no xfail left). Suite: **395 passed, 1 skipped, 0 xfailed**.

| Id | Status | Where |
|---|---|---|
| IR-1 (High) | **DECIDED: G-31 b (P-202)** — the design does NOT meet the G6 gate as written; stated in every D49 G6 document and every verdict (`REPORT_WORDING["gate_status"]`, `g6_gate_statement`); VALIDATION_PLAN unchanged, amended only if the user later asks. Earlier: amendment text and statement in brief §7.5; H4 reworded, §1.2 row added | `a81ff27`, `83565d8`; thirteenth session |
| IR-2 (High) | **fixed in code** (list SHA-256 pin, hash-chained attempt registry, repeat attempt INVALID and stated beside the first, scored repeat start refused; also for R10 folders); rule **DECIDED: G-30 a (P-202)**, which the code already implemented (constants now final, test `test_g30_decided_every_attempt_declared_and_reported_never_best_of`) | `ef3255b`; thirteenth session |
| IR-3 (Medium) | **fixed** (per-stage k/N, intervals, per-op rates in both scorers; never pooled; one stage key incl. R10) | `d667046` |
| IR-4 (High) | **DECIDED: G-28 / G-26 c (P-202), fixed in code** — a cube-state discontinuity fails that solve and flags the run for review (`H3_DISCONTINUITY_RULE = "fail_solve_and_flag"`, both scorers, compared field); the geometric-path case is recolouring status `STATE_DISCONTINUITY`, so `PATHS_DISAGREE` means only a cubie / facelet disagreement (still INVALID); only positive audit evidence voids a run; probe IR-4 is an ordinary passing test | `83565d8`, `a81ff27`; thirteenth session |
| IR-5 (Medium) | **DECIDED: G-29 b, m = 1 (P-202), enforced in code** — `g6_exec.futility_problems` refuses a scored stage-R start without a REPORTED stage-S combined verdict with ≥ 1 PASS; `futility_abandonment` reports an abandoned R (every trial a never-started failure); `test_d49_futility.py` | `a81ff27`; thirteenth session |
| IR-6 (Medium) | **fixed** (no solver at verdict time, `g6_pipeline.scramble_cubie`; R28 rule dropped); re-scorer never solved | `099b450` |
| IR-7 (Medium) | **fixed in wording** (combined verdict: `rescore_independence`, `uncovered_by_rescore`; v1 §7.5, §12; brief G-22); author-independent rewrite remains option b' of G-22 | `83565d8` |
| IR-8 (Low) | **fixed** (no rate / interval / per-op rate while INCOMPLETE, run or stage, both scorers) | `d667046` |
| IR-9 (Medium) | **fixed in documents** (G-12 after P-201's queue, one MuJoCo job at a time; S1 plans feasibility-only in v1 §3.4) | `a81ff27`, `83565d8` |
| IR-10 (Medium) | **fixed in code** (no-record cases apart from mismatches: RERUN_REQUIRED, never INVALID, stated; ended re-run without record; traceback compared on its last line); substitution rule **decision G-24 (iv)**, still open; the severity of a genuine mismatch is **DECIDED: G-24 (iii) INVALID (P-202)**, `RERUN_MISMATCH_RULE = "invalid_run"` | `fe53c08`; thirteenth session |
| IR-11 (Low) | **fixed in code** (eleventh session): record block `d49-g6-record-block-v2` carries `g6.execution_order` (lists of the `phases`, `phase_end_core_pose`, `turn_logs`, `handoff_logs` keys, written by `g6_exec.run_job` from the executor's insertion order; `src/rubiknetic/g6/record_order.py`); both scorers and R10 order by it, never by key order; an old-format record (or lists that are not exactly the keys) fails the solve `[5.1 record-format]` and makes the run INVALID (`RECORD_FORMAT_RULE`), with the reason; R10 still compares key order (`KEY_ORDER_COMPARED`, strict) and flags a format problem; probe IR-11 now an ordinary test with right-reason checks (permuted order list fails; no order list rejected) | `83565d8`, `bd7a699` |
| IR-12 (Low) | **fixed in reporting** (`h1`: each PASS with its attempts); definition is G-5 wording (brief) | `83565d8` |
| IR-13 (Low) | **fixed** (H3 exempts only records without tour data, both scorers) | `83565d8` |
| IR-14 (Low) | **open, in brief G-4** (one logged, hashed pipeline batch per draw; a second invocation is a deviation) | `a81ff27` |
