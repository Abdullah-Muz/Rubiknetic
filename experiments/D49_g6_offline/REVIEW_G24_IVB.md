# Independent review: G-24 (iv) b, `g6_rerun.select_for_rerun` (rule `next_in_stage_ranking`)

- Reviewed: branch `g6-offline-tools` at `f04ce41c`. Code: `g6_rerun.py` (`select_for_rerun`, `has_original_record`,
  `original_ended`, `substitution_statement`, `run_rerun`, `compare_runs`, `run_reattempt`, CLI), `g6_combined.py`,
  the counting rules in `g6_verdict.py` / `g6_exec.run_verdict`, `D53_g6_s1_tools/real_start.py` (`rerun_real_start`).
  Text: DECISION_LOG P-215, `G6_RECOMMENDATIONS_2026-12-22.md` G-24, draft v2.1 V2.1-8 / V2.1-11.
- Date: 2026-12-22 (UTC). Reviewer: independent; worked alone; no implementation file changed, the rule NOT switched on.
- Evidence: the author's 13 tests pass (`test_d49_rerun_no_record_b.py`, 13 passed). The reviewer's adversarial tests
  are `review_tests/test_review_g24_ivb.py` (NOT part of the D49 suite unless the author adopts them): 15 tests,
  **10 passed, 5 xfailed** (strict xfail = finding confirmed; each was also run with `--runxfail` to check it fails
  at the asserted property, not in its set-up). FAKE executor only, `mujoco` blocked in `sys.modules`, WSL, one
  process.
- Labels: `FACT` = shown by a test or read in the code (file:line); `INFERENCE` = argued, not tested.

## Verdict: **APPROVE WITH CHANGES**

The selection step itself is sound: outcome-blind (presence only), deterministic, stage-local, stated, and the skipped
trial is never a success. But the **guard around it is not**: under (iv) b the R10 subset is no longer a constant of
the registered list, and nothing fixes it once chosen, so an analyst can obtain a second, unreported R10 attempt over
a different subset and keep the better one (F1, HIGH). That defeats the "no best-of" protection that rule a gets from
the per-list repeat check (G-30). Keep `NO_RECORD_RERUN_RULE = "rerun_required"` until F1 and F2 are fixed and the
F1a / F1b / F2 review tests pass (flip their `xfail` to plain tests); F3-F6 may follow.

## Findings

### F1 — HIGH (blocking): the subset of record is not fixed; a b-substitution re-run can be buried by a later attempt

`FACT` (tests F1a, F1b, control F1d):

- R10 attempt accounting is keyed by the SUBSET document's `registered_list_sha256` (`g6_rerun.py` `r10_attempt_lines`;
  the repeat check in `g6_integrity` behind "repeat attempt 2 of 2 over registered list ..."). Under rule a the subset
  never changes, so a second ordinary re-run over it makes the run INVALID (control **F1d**: combined `INVALID`,
  "a second run over the same list is not a registered result ... no best-of; G-30").
- Under b the subset depends on which original record files exist at call time, and `compare_runs` recomputes it.
  If presence changes between two re-runs, the second re-run is over a different list, is a *first* attempt there,
  and the verdict given that folder never sees the first.
- **F1a** (stated stop, then resume): original with the top-ranked trial NO_RECORD, 1-2 of 6 starts used;
  `run_rerun(..., original_stopped="abandoned")` substitutes the other trial; its comparison is a genuine mismatch
  and is recorded (`record_comparison`). The "abandoned" original then **resumes** (allowed: `g6_exec.execute`
  refuses a resume only at `MAX_STARTS`; `original_stopped` / `run_stopped` are bare arguments, recorded nowhere),
  the top trial gets a record, a new `run_rerun` (no substitution, so no refusal) re-runs it, and
  `combined_verdict(rerun_out=r2)` is **`REPORTED` / `REPRODUCED`**. The recorded mismatch vanished.
- **F1b** (withholding, no stated stop needed): original ended by the start cap with every record. The analyst moves
  the top trial's record out, runs `run_rerun` (selection substitutes the next trial: the analyst chose which trial is
  re-run), moves the record back, runs a second re-run over the top trial: **`REPORTED` / `REPRODUCED`**. Selection
  reads presence without the original's ledger / integrity check, so a temporary removal is invisible to it.
- What does hold (**F1c**): keeping the first re-run is caught (the recomputed subset differs -> "re-run trial list
  != ..." -> INVALID), and keeping the record withheld makes the ORIGINAL INVALID (ledger key without its record).
  So the hole is specifically "two attempts over two subsets, present the better one".

Required changes (any equivalent is fine):
1. Account R10 attempts per ORIGINAL run (original list SHA-256 and original attempt id), not per subset: every R10
   attempt over any subset of the same original is listed, and a second one (other than the one declared P-204
   re-attempt) is the G-30 repeat -> INVALID, as under rule a.
2. Record the selection in the R10 declaration line before the re-run starts (`no_record_rule`, the presence set or
   the skipped / taken lists, starts used, stop reason); `compare_runs` compares the recorded selection with the
   recomputed one and treats a difference as a mismatch (it also pins the rule actually used: today the rule is a
   module constant read at call time, so an in-process override is not visible in any file SHA-256).
3. Under b, decide "has an original record" from the original's bookkeeping (a LEDGER line whose record file exists
   and matches its SHA-256), and refuse selection if the original's integrity check is not clean.
4. Make a stated stop of the original durable: written (registry line or stop marker) by the step that states it,
   `g6_exec.execute` refuses a resume afterwards, and `run_verdict` / `combined_verdict` use that recorded stop
   instead of (or checked against) their own `run_stopped` argument.

### F2 — MEDIUM: "the skipped trial stays a failure in k/N" is not enforced by the rule

`FACT`: the verdict counts the skipped trial as a failure only because `g6_verdict.NO_RECORD_RULE = "count_as_failure"`
and (for a never-started trial, only once the run has ended) `NEVER_STARTED_AT_END_RULE = "count_as_failure"`
(`g6_verdict.py:392-395, 452-453`). Both have permitted alternatives (`"exclude"`, `"report_separately"`) under which
the skipped trial leaves N; `select_for_rerun` under b substitutes anyway (**F2** xfail, both parametrisations).
Under today's constants the property holds (**F2b**, passes): with consistent or inconsistent stop statements the
skipped trial is never a success (`INCOMPLETE` while not ended; a counted failure once ended).
Change: under b, refuse selection (ValueError / Refusal) unless both G-27 rules are `count_as_failure`; add the check
to the docs-consistency test.

### F3 — LOW (latent; k = 1 is decided by G-24 (ii)): k >= 2 short stage substitutes silently

`FACT` (**F3** xfail): with k = 2 and fewer than k recorded trials in a stage, `skip` is forced empty for that stage
(`g6_rerun.py`, `... if st not in short else []`), so a passed-over trial is not in `skipped_no_record`, no
`substitution_statement` is made, and `require_ended` does not refuse while the original can resume. The fill also
takes the first-ranked unrecorded trials, not the base positions. Unreachable at k = 1 (a short stage then has no
record and takes rank 0 = the base trial). Change: compute `skip` for short stages too, or refuse k != 1 under b.

### F4 — LOW: wording and fidelity to G-24 (iv) b

- `FACT`: the decision text says "the next trial in the same stage's SHA-256 ranking is re-run instead"; the code
  takes the next trial *that has an original record* (a chain), and keeps rule a for a stage with no record at all
  (`stages_without_record`). Both are reasonable readings of the rationale (G6_RECOMMENDATIONS G-24: "a crash of the
  selected trial would keep the run non-final forever") but neither is in the decision text; draft §7.6 should state
  both. Note the stage-without-record case still leaves the run non-final (RERUN_REQUIRED), which is the case the
  rationale was meant to avoid; that is acceptable (nothing to reproduce) but should be said.
- `FACT`: the docstrings and the comparison message list "a failed solve" among trials without a record
  (`g6_rerun.py` constant comment above `NO_RECORD_RERUN_RULES`; `_compare_one` message). A failed solve WITH a record
  is (correctly) never skipped (test P1 changes record bytes to a passing-looking record: same selection). Reword to
  "(counted as a failed solve)" so nobody reads it as "failed solves are skipped", which would be outcome-dependent.
- "by this rule fixed before the run": holds through the code SHA-256 pin (`g6_rerun.py` in `CODE_FILES`; re-run vs
  original `g6_code_sha256` compared) for a file edit, not for an in-process override (F1 change 2).

### F5 — INFO: presence semantics and `original_ended`

`FACT` (P4, P6): presence is `Path.exists()`, so a zero-byte file or a directory at the record path counts as a
record; `original_ended` counts STARTS.txt lines without the hash chain, so padding the file makes a resumable run
look ended; a garbled STARTS raises `JSONDecodeError`, not a Refusal. Each is caught later by the ORIGINAL's integrity
check (INVALID), so none is a bias route on its own; F1 change 3 removes them at selection time.

### F6 — INFO: interaction with the stop rule, compute cap and redraws (`INFERENCE` from code; not run)

- Redraws / PH-13 (G-8: at most 5 redraws, stop above 5 %): the subset document keeps only its trials' skipped draws,
  and `g6_draws.py:201-204` applies the 5 % skip fraction to that document (a problem in scored mode). With k = 1 per
  stage (2 trials), any selected trial with r >= 1 gives >= 1/3 > 5 %: a scored re-run is refused. Under b, *which*
  trial is selected depends on presence, so a substitution can turn a runnable R10 into a refused one (or the
  reverse). Not a bias route (a refusal is never REPRODUCED) and pre-existing (stated in the module docstring as a
  known limit); recommend evaluating PH-13 on the original list for an R10 subset before the freeze.
- Compute cap (G-11): the re-run folder's cap check (`g6_exec.py:421-428`) counts only that folder's records; a cap
  stop in a re-run leaves a no-record case (`INFERENCE`: RERUN_REQUIRED, never INVALID; the author's test shows this
  for an interruption, not for a cap stop). b tends to *reduce* cap risk
  (the substitute finished in the original). Whether R10 compute counts against the run's G-11 budget is not stated
  anywhere I found; the pre-registration should say.
- Stop rule / end of run: the primary k/N is identical under a and b (P7, passes); b changes only the R10 part.

## Answers to the brief's questions

1. Fidelity: matches the wording at k = 1, with the two unstated readings in F4.
2. Selection bias: the ranking, ties (SHA-256 then (exp, tid); list-order independent, P3), stage boundaries (one
   stage function with the verdict, P5) and chains (P1, P4) leave no choice. Deleting a record permanently or keeping
   the first re-run is caught (F1c). **Withholding a record temporarily, or a stated-then-resumed stop, lets the
   analyst choose the re-run trial and bury a failed attempt (F1).** Residual `INFERENCE` after F1 is fixed: an
   analyst can still stop the original while the top trial lacks a record (paying a k/N failure) instead of resuming
   it; acceptable once the stop is durable.
3. Skipped trials as success: never under the current constants (F2b); not enforced against the alternatives (F2).
4. "Can still resume": false negatives exist: a stated stop is not durable (F1a), STARTS padding (F5); and the check
   is skipped entirely in a k >= 2 short stage (F3).
5. Content never read before selection: holds (P2 guards `open` / `io.open` / `os.open` / `Path.read_*` under the
   original folder: only STARTS.txt is opened; P1 changes record bytes, selection unchanged).
6. Stop rule, G-11, G-8: F6.
7. Test adequacy: the 13 tests cover the happy paths and the refusal on a resumable original, but none uses one
   registry across several R10 attempts, none resumes an original after a stated stop (the refusal test accepts a
   bare `original_stopped`, enshrining F1a), none withholds a record, none couples to the G-27 counting rules, none
   is a property test over presence patterns, none covers a k >= 2 short stage. The review tests fill these.

## Review tests (`review_tests/test_review_g24_ivb.py`, not in the suite)

| Test | Result on f04ce41c | Shows |
|---|---|---|
| F1a stated stop then resume | XFAIL (combined REPORTED, wanted INVALID) | F1 |
| F1b withheld record, second attempt | XFAIL (combined REPORTED, wanted INVALID) | F1 |
| F1c withholding kept / record kept hidden | pass | what is caught today |
| F1d control, rule a, second attempt same subset | pass (INVALID, G-30 repeat) | F1 is specific to b |
| F2 x2 (G-27 alternatives) | XFAIL (no refusal) | F2 |
| F2b skipped never a success | pass | property 3 holds today |
| F3 k = 2 short stage | XFAIL (passed-over trial not listed) | F3 |
| P1 200 random presence patterns, 3 stages | pass | stage-local, chains, stated, presence-only |
| P2 no record file opened | pass | property 5 |
| P3 list order and forced ties | pass | no order / tie lever |
| P4 chain; zero-byte / directory presence | pass | F5 |
| P5 odd stage key | pass | stage boundaries = verdict's |
| P6 STARTS padding / garbled | pass | F5 |
| P7 k/N identical under a and b | pass | b touches R10 only |

Run (WSL, worktree root): `PYTHONPATH=src:experiments/D49_g6_offline python -B -m pytest -p no:cacheprovider -q -rxX
experiments/D49_g6_offline/review_tests/test_review_g24_ivb.py` (FAKE executor; no MuJoCo).
