# G4 freeze: open items decision brief (2026-12-18)

**Status:** `PROPOSAL` for the user; nothing here is decided. Written on branch `g4-freeze-prep` (based on `main`
`b585661`) while the round-2 pilot PR2 ran from the main tree (launched at `2276c24`, 2026-12-18T20:33:15Z). No MuJoCo
simulation was run for it; only static reading, read-only JSON reads of committed records and unit tests. No PR2 record,
log line or report was read (only `pilot_r2/logs/HEAD_at_launch.txt`). Labels as `CLAUDE.md`: `FACT` (file:line or
commit), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. Line numbers are at `g4-freeze-prep` `11eb92d`; controller files are
unchanged from `2276c24` on this branch (`git diff --name-only 2276c24 HEAD` lists only docs/paper and E9 non-controller
files and their tests).

**Frame (`FACT`, P-199 (2)):** if PR2 passes, only scoring, report and documentation changes may follow without a new
pilot; any change under the frozen controller paths voids PR2 as the pilot of record, and P-193 (e) allows no third
round. So for each item below, an option that changes a controller path is effectively a scope decision.

**Answer sheet (recommendations):** O-1 A · O-2 A · O-3 A · O-4 A · O-5 A · O-6 B · O-7 B · O-8 (1) a, (2) a, (3) a,
(4) a, (5) b, (6) a, (7) a, (8) a · O-9 A. All except O-6's record choice and O-7's value can be decided before the PR2
result; O-6 and O-7 can be decided now as **rules** whose inputs come from PR2 mechanically.

| Id | Item | Decidable before the PR2 result? |
|---|---|---|
| O-1 | A7d watch rule: V0 (as coded) or C2c | yes |
| O-2 | C2c release-end fail-safe (not named in P-198) | yes |
| O-3 | `online_rules["A7d_c2c"]` required in scored records | yes |
| O-4 | independent continuity gate for scored plans | yes |
| O-5 | compute / wall-time cap accounting for the scored run | yes |
| O-6 | which record the freeze's real-simulation selfcheck re-runs | yes, as a rule (the record is then fixed by it) |
| O-7 | scored `min_free_mem_gb`: 2.0 GB stands or re-derived from PR2 | yes, as a rule |
| O-8 | D-3 fault smoke decisions (`fault_smoke_d3/README.md`) | yes, except (8), which follows the PR2 outcome |
| O-9 | scope of P-199 (2) for non-controller, non-scoring code (runner, selfcheck, tools) | yes |

---

## O-1 A7d watch rule (V0 vs C2c) (candidate DISCREPANCIES D-3)

**What the code does now (`FACT`).**
- `experiments/D28_g4_planner/seq_tour.py:367-376`: the P-184 (3) watch, armed only when A's pads separate before B's
  A2/I1 check has passed (armed from A7d's own "ok" decision, `:364-365`, `watch_arm` `:409`), keeps a 0.15 s sliding
  window of B's tared vertical load and fires a drop on any window mean < `A7D_MIN_N` = 0.11 N (`:374`); no re-check, no
  slope test.
- `seq_tour.py:343-365`: C2c applies to A7d's own release windows only (re-check on mean < -0.11 N or slope > 2.5 N/s,
  fail-safe at 0.6 s; P-198).
- `experiments/E9_scored_g4/criteria.py:577-580`: the watch is checked for consistency with the V0 rule.
- Records (`FACT`, read-only scan of all 35 committed G4 tour records with `A7d_log`): the watch armed only in the
  two TF5 28143 reruns (`D28_g4_planner/seq_dev/p184/faults`, `seq_dev/p184_v1`; drop, min window mean 0.100 N). D10
  (6 records, 33 A7d release entries) and D46 (2 records, 7 entries): 0 watch entries.

**Options.**
- **A. Keep V0 in the watch for G4** (as coded); record it in a DECISION_LOG row; disclose in §12 that the watch has no
  re-check and that it has never armed in a recorded clean tour (count from PR2 added from its records, read-only).
- B. Give the watch the C2c re-check. A controller change: voids PR2 (P-199 (2)); with no third round allowed
  (P-193 (e)) this becomes a scope decision.

**Trade-off (`INFERENCE`).** The D10 false alarms were reversed or rising first windows of A7d's own decision, which
C2c now handles. The watch is a second line for the case where A lets go before B has the cube; it is also the path
that caught the 28143-type partial-load drop C2c's window misses (P-198 limit). A re-check in the watch would delay
exactly those detections and could push a TF5 decision past last contact + 0.2 s. The false-alarm risk of V0 in the
watch is real but has no recorded instance.

**Recommendation: A.** Decidable now; it changes no code.

## O-2 Release-end fail-safe not named in P-198 (D-1)

**What the code does now (`FACT`).** `seq_tour.py:355-356`: a re-check whose window closes at or after
`t_sep + 0.6 s` is a fail-safe drop (`t_sep` = A's separation point = first window start, `:342`). `seq_tour.py:395-406`
(`a7d_finish`): a release that ends (with its settle) while still re-checking is also a drop, `failsafe: True`,
`t_decision` = last window end. `criteria.py:616-655` (`_a7d_c2c_failures`) accepts "re-check at or after t_sep +
A7D_HORIZON_S, or at the end of the release" and checks that no window starts after the horizon (`:651-652`).

**Options.**
- **A. Confirm as coded** in a DECISION_LOG row ("the 0.6 s horizon counts from the separation point; a release that
  ends while re-checking is a drop, fail-safe").
- B. Remove the release-end drop (controller change; voids PR2).

**Trade-off (`INFERENCE`).** Both rules act only toward stopping: in a clean tour they can only fail a trial, never pass
a bad one; in a TF5 tour a fail-safe drop is the expected decision but may be late. Leaving a release undecided at its
end would let a tour continue with no A7d decision, which no criterion expects.

**Recommendation: A.** Decidable now.

## O-3 Scored `A7d_c2c` record requirement (D-2)

**What the code does now (`FACT`).** `criteria.py:550-553` (`thresholds_in_force`): a record with
`online_rules["A7d_c2c"]` must hold `[2.5, 0.6]`; a scored record (`scored: true`) without it fails NOT_CHECKABLE under
"8 thresholds". Smoke records without it are judged as before. `criteria.py:585` checks the C2c window chain of every
release of a C2c record. The merged executor writes the key (`seq_tour.py:307`). P-197 (1) makes the D42 fields
required in scored records; no row names `A7d_c2c`.

**Options.**
- **A. Confirm** (a row: "P-197 (1)'s rule also covers `online_rules["A7d_c2c"]`: a scored record without it fails").
- B. Drop the requirement (a `criteria.py` change, allowed under P-199 (2)); a scored record from a pre-C2c executor
  would then be judged without C2c consistency checks.

**Recommendation: A.** It closes the only path by which a scored record could have been produced by a detector other
than the registered one without failing. Decidable now.

## O-4 Independent continuity gate for scored plans (D-9)

**What the code does now (`FACT`).**
- `experiments/D28_g4_planner/compile.py:71` `CONTINUITY_TOL = 0.2`; `:92` `continuity_violations`, `:123`
  `continuity_fail`, applied on every compile at `:589` (violation = compile failure kind "continuity", P-195).
- `experiments/E9_scored_g4/pilot_r2/check_plans.py:10-11, :123-125`: G4 (no A receive with `q_app`/`q_grasp` more than
  π apart on any joint) and G5 (A's run-time chain continuous within 0.2 rad), written from D40/D42 definitions, not by
  importing `compile.py`; used as the PR2 plan gate (`plan_check.json`, 0 failing, `420fdef`).
- No scored-list rule (`scored_list.py`), `run.py` load check or `plan_provenance.py` step re-checks continuity (grep
  for "continu" finds none). R10's `COMPILE_ARGS` (`scored_list.py:132-137`) do not record the tolerance; it is a
  compiler constant covered by the compiler commit and `plan_provenance.py`'s unchanged-compiler-files check.
- Executor backstop: the P2 start guard (`seq_tour.py:126` `START_TOL_RAD`) stops a tour with a start discontinuity
  (KNOWN), which fails a scored trial rather than passing it.

**Options.**
- **A. Freeze step:** run `check_plans.py` (G1-G5) on every hashed scored plan and every compiled skipped draw at the
  compile step and again at the freeze; JSON report in the freeze log; any failure stops the freeze and returns to the
  user. Add `check_plans.py` to `FROZEN_PATHS` (or copy it into the freeze tools). Scoring-side; no controller change.
- B. As A, and also a scored-list rule checked by `run.py` at every start (needs the check copied into `scored_list.py`,
  stdlib only, and frozen).
- C. Rely on the compiler's own check (as now) and disclose.

**Trade-off (`INFERENCE`).** D40's carry loss came from a compiler-side miss, so a check that does not share the
compiler's code is the relevant guard. Cost: seconds of JSON reading. B adds a start-time refusal but duplicates code
in a frozen file.

**Recommendation: A.** Decidable now. Implementation is a small (b) change after the decision (not done here: it adds
a freeze step, which is the user's call).

## O-5 Compute / wall-time cap for the scored run

**What the code does now (`FACT`).** `experiments/E9_scored_g4/run.py:221` `COMPUTE_CAP_H = 120.0`; `:223`
`D10_COMPUTE_H = None` ("set at the freeze"); `:1016-1030` `compute_line`: "compute used" = `D10_COMPUTE_H` (None
counted as 0 and said so) + summed `wall_s` of this run's records over all starts; tours lost to an interruption and
time between tours are not counted (a lower bound); above the cap the line reads STOP-AND-REPORT; the runner does not
stop itself (`:50-53`, `:1112-1130`). Selfcheck re-runs (§7.6) are not counted. P-187 #18 a: "about 5 machine-days for
D10 plus scored G4, including resumes (a stop-and-report trigger, not a target)". D10 used 8.95 h wall (`FACT`,
`experiments/D36_pilot_report/results/d10_pilot_final.md` section c). P-192 NR1 a: a stop at the compute cap after a
failed scored record is NOT PASSED. The candidate's §6 models about 82 h for the scored run (clean ~62 h, faults
~14 h, re-runs ~6 h; `INFERENCE`).

**Options.**
- **A. Count D10 + the scored run only, as P-187 #18 a reads:** set `D10_COMPUTE_H = 8.95` at the freeze; the pilot of
  record, D41, D46, the P-194 regression, the D-3 smoke tours and D45 are reported with their wall time but not counted;
  state in §6 that the line is a lower bound (lost tours, waits and re-runs excluded) and add an elapsed-time report
  (first STARTS time to last record) beside it, reported only. Budget left for the scored run: about 111 h of record
  wall time against about 82 h modelled.
- B. Count every G4 machine run since D10 (PR2 about 20-35 h by `pilot_r2/README.md`, D45 about 42 h if approved,
  `INFERENCE`): the scored run would start with 70-85 h used and the trigger would likely fire mid-run.
- C. Replace the cap by an explicit elapsed wall-clock limit for the scored run (e.g. 7 days from the first start),
  with the same stop-and-report action.

**Trade-off (`INFERENCE`).** The cap guards the project's time budget; it is not a criterion. B makes a stop likely for
reasons unrelated to the system; C counts waits and interruptions caused by the shared machine (P-185 (3)). A matches
the recorded decision and needs one constant.

**Recommendation: A**, decidable now; `D10_COMPUTE_H` is a mechanical value. Also state what an abandoned run with no
failed record is (see the self-review, item about INCOMPLETE after a stop).

## O-6 Record of the freeze's real-simulation selfcheck (P-187 N-R3-4 a; candidate Appendix Z item 24, D-12)

**What the code does now (`FACT`).** `tests/test_g4_selfcheck.py:420-429`: skipped unless `G4_SELFCHECK_REAL_SIM=1`;
re-runs `G4_SELFCHECK_RESULTS` / `G4_SELFCHECK_KEY` (default `pilot_d10/run/results`, `D10/s28145`) with
`selfcheck.rerun` and requires `identical` (full-mode bitwise trace and signals). `tools/freeze_groups.py:53-60,
:135-137` and `tools/freeze_tests.sh:11-12` default to the same D10 record. P-187 N-R3-4 a names "a D10 pilot record".
Evidence on whether D10 s28145 still re-runs identically at the current executor: P2 shifts only s28149 op 14 among the
22 D10 carries (D42; `FACT`); every s28145 release that D43 lists resolves "ok after 1 win" under C2c
(`experiments/D43_a7d_options/evaluate_out.txt:21`; `FACT`); F1/F2 left the 29899 prefix and the on-disk trace
identical (P-194, `04365de`). `INFERENCE`: an identical re-run of s28145 is likely but not shown; a full D10 record has
not been re-run at the merged executor.

**Options.**
- A. Keep the D10 record (as decided); if it is not identical, the freeze test fails and returns to the user (a
  difference would mean the merged executor changed s28145's trajectory, which P-194/D46 did not show).
- **B. Use a PR2 record chosen by a rule fixed now:** the lowest-seed PR2 trial with a ledger line (PR2/s28151 if it has
  one), re-run in full mode at the freeze commit; it ran at the controller code of the freeze by construction
  (zero-diff, §10 item 5), so a difference can only come from non-determinism or from a runner/worker change. A
  DECISION_LOG row amends N-R3-4 a. Optionally also run D10/s28145 as a reported cross-check (about 2.5-3 h more).
- C. Run both as required tests (about 5-6 h).

**Trade-off (`INFERENCE`).** The test's purpose is to show the frozen code reproduces a recorded tour bit for bit. A PR2
record is the strongest form (same code, same compiler, a plan from the scored compiler); fixing the choice by rule now
avoids picking a record after seeing which tours passed.

**Recommendation: B** (rule decided now, record determined mechanically after PR2 closes).

## O-7 Scored `min_free_mem_gb` (P-193; P-199 lists the re-derivation as open)

**What the code does now (`FACT`).** `run.py:215` lists `min_free_mem_gb` in `CONFIG_REQUIRED` (no default);
`run.py:951-960` refuses a start below it; `run.py:963-995` waits before each tour below it (60 s polls, at most 6 h).
The value lives in the trial list's config: `pilot_r2/trials.json` 2.0; `fault_smoke_d3/make_trials.py` writes 2.0;
`scored_list.SKELETON_CONFIG` was None and is 2.0 since `c5edce0` (this branch; D-7). D36's
`memory_rule` (`experiments/D36_pilot_report/report.py:606-615`) computes max(2.0, ceil(1.5 P / 0.5) × 0.5), P = max
`peak_rss_mb` / 1024. D10: P = 1138 MB → 2.0 GB (P-193). The rule raises the value above 2.0 only if a tour peaks above
1.333 GiB.

**Options.**
- A. 2.0 GB stands (P-193); PR2's peak RSS is reported only.
- **B. Rule fixed now: scored value = the larger of 2.0 GB and D36's `memory_rule_candidates_gb.a` on the PR2 report**
  (mechanical, P-188 MEM a style); recorded in a row after PR2 closes; `SKELETON_CONFIG` updated only if it rises.
- C. Re-derive from PR2 alone (could in principle lower it; it cannot go below the 2.0 floor of the rule, so B = C).

**Trade-off (`INFERENCE`).** Scored tours average 17.3 handoffs (max 24) against D10's 16 at most, so a longer tour than
D10's is expected; PR2 runs the frozen code with F1/F2 (lower growth per simulated second, D44). The threshold only
decides when the runner refuses or waits; it cannot change a criterion. B uses the newest evidence and cannot lower
the floor.

**Recommendation: B.** Decidable now as a rule.

## O-8 D-3 fault smoke decisions (`experiments/E9_scored_g4/fault_smoke_d3/README.md` "Open questions")

**Facts (`FACT`).** P-188 D-3 a authorises one smoke tour per fault on 28135/28137/28139/28141/28143 (c1), plans
recompiled with the final allowed set, `verdict.py --mode smoke`; P-199 (3): after the round-2 pilot, on the code to be
frozen. Prepared in `f34b3b7`: `compile_plans.sh` (refuses while another MuJoCo job runs; runs `check_plans.py`),
`make_trials.py` (fault op from each compiled plan by `scored_list.first_eligible_fault_op`; refuses a plan without an
eligible op), `run_smoke.sh` (refuses until `pilot_r2/logs/PILOT_DONE` exists and while a frozen path differs from the
PR2 launch commit). No plan or `trials.json` exists. No hook for a real-worker opened-files audit exists in `run.py` or
`seq_tour.py` (`sys.addaudithook` appears only in `tests/test_g4_opened_files.py`).

| # | Question | Options | Recommendation |
|---|---|---|---|
| (1) | when to compile | a: after PR2 ends (one MuJoCo-model job at a time; P-196's "compile only when no other MuJoCo job runs"); b: now, during PR2 | **a** (b would break the one-job rule and could disturb PR2's memory) |
| (2) | hold | a: c1 as P-188 names (straddle fault path untested at the frozen code; disclosed); b: add five straddle tours (new authorisation, about 4-7 h more) | **a**, with the disclosure; the scored fault blocks are one c1 and one straddle each |
| (3) | 28143 vs P-193 (b) | a: confirm D-3 tours are smoke tours on used seeds, not a pre-freeze pilot (no conflict); b: replace 28143 | **a** (Appendix Z item 27) |
| (4) | failed compile or no eligible fault op | a: take the next draw r = 1 as the scored §3.3 rule, listed in the D-3 result; b: stop and return to the user | **a** (`make_trials.py --replace` exists; the skip is reported) |
| (5) | real-worker audit-hook run (addendum R3-59) | a: drop it from D-3 and disclose that the opened-files coverage is shown with a fake executor only; b: add an opt-in audit hook to the worker entry in `run.py` (env-gated, writes an open log beside the results; worker simulation untouched, checked by the 29899 bitwise regression or by the D-3 records themselves) and run it in D-3 | **b**, if O-9 A is chosen (a runner change outside the controller paths); otherwise **a** |
| (6) | trial order and label | a: as prepared, ascending seed (TF1 first), label `D3F`; b: TF2-TF5 first for faster feedback | **a** (nothing found can be fixed under P-199 (2) anyway) |
| (7) | commit of plans and trial list before launch | a: commit after compile and review (launcher requires it) | **a** |
| (8) | if PR2 fails | a: D-3 waits for the user's scope decision (P-199 (2)); b: run D-3 anyway for diagnosis | **a** |

Decidable before the PR2 result: (1)-(7); (8) is conditional by construction.

## O-9 Scope of P-199 (2) for runner / tool code (new; found while classifying)

**Fact (`FACT`, P-199 (2)).** "If round 2 passes, only scoring, report and documentation changes may follow without a
new pilot; any change under the frozen controller paths voids the round-2 pilot." The first clause allows less than
the second forbids: `run.py`, `selfcheck.py`, `integrity.py`, `tools/freeze_*`, `plan_provenance.py` are neither
controller paths nor plainly "scoring/report". P-187 N-R3-6 a already says "runner, criteria and verdict code may
change and the pilot records are re-judged at the freeze commit".

**Options.**
- **A. Clarify:** non-controller code (runner, integrity, selfcheck, verdict, criteria, scored list, freeze tools) may
  change after a passing PR2 if the controller-path zero-diff holds and the 29899 c1 bitwise regression (or an
  equivalent re-run) shows the worker's simulation unchanged; every such change is listed at the freeze review.
- B. Literal reading: only criteria/verdict/report and documentation; runner changes need a new pilot (none allowed).

**Recommendation: A** (it matches N-R3-6 a and is needed for O-4 and O-8 (5)). Decidable now.

## Other open items (not part of this brief's list; unchanged)
- D45 stage 0 (P-198): machine time and the `inject.py` wrapper need approval; what a missed or late injected drop
  changes is not stated, and under P-199 (2) any change to §8 after PR2 voids it.
- Review-1 code items still open on `main`: scored-mode plan checks of clearances and allowed edges (§3.3 (2)); the
  `AuditedSim` test (§7.7).
