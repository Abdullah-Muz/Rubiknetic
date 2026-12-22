# Independent re-review: G-24 (iv) b after the author's fixes (b092a2c1)

- Reviewed: branch `g6-offline-tools` at `b092a2c1` against my first review `REVIEW_G24_IVB.md` (`a8212855`), with
  `RESPONSE_REVIEW_G24_IVB.md`, draft v2.1 §7.6 / V2.1-12, and the diff to `g6_rerun.py`, `g6_exec.py`,
  `g6_integrity.py`, `g6_combined.py`, `D53_g6_s1_tools/real_start.py` and the tests. Every claim in the response was
  treated as unproven and checked by code reading or a test.
- Date: 2026-12-22 (UTC). Reviewer: independent; worked alone. No implementation file changed, my first review not
  edited, and the rule not switched on.
- Evidence:
  - The author's files `test_d49_rerun_no_record_b.py` and `test_d49_review_g24_ivb.py`: 35 tests, 32 passed and
    3 strict xfails.
  - My new adversarial tests, `review_tests/test_review2_g24_ivb.py` (NOT part of the suite): 21 tests, **17 passed
    and 4 strict xfails**. Each xfail was also run with `--runxfail` to check that it fails at its final assertion,
    not during set-up.
  - Conditions: FAKE executor only, `mujoco` blocked in `sys.modules`, WSL, one process.
- Labels: `FACT` = shown by a test or read in the code; `INFERENCE` = argued, not tested.

## Verdict: **APPROVE WITH CHANGES**

**`NO_RECORD_RERUN_RULE` may NOT be switched on at `b092a2c1`.** It may be switched on once changes C1-C3 below land,
my three strict xfails R2-1, R2-3 and R2-7 pass as ordinary tests, and the decision-log row uses the corrected wording
(section 4). No third full review is needed for that; a check that those tests flip is enough.

F1-F4 of the first review are closed as I asked: the two old routes are now refused, and the per-original count
catches them even with the new refusals switched off. On the new design, one route specific to b remains (R2-1):
deleting the selected trial's record and its ledger line consistently. Nothing in the files shows it, and under b it
moves the R10 re-run to another trial and makes the run final. The other new findings are small or apply to both
rules.

## 1. Are F1-F4 closed?

| Finding | Status | Evidence |
|---|---|---|
| F1 part 1, per-original count | closed | `test_F1a/b_per_original_accounting_alone_*` (author); R2-4 (copy / rename: INVALID) |
| F1 part 2, selection and rule recorded and checked | closed | `test_F1_recorded_selection_and_rule_are_checked_at_compare`; R2-8 (a->b and b->a: INVALID) |
| F1 part 3, presence checked against the ledger | closed for a temporary withholding; **open for a consistent deletion (R2-1)** | `test_F1b_withheld_record_refuses_the_selection`; R2-1 |
| F1 part 4, durable stop | closed | `test_F1a_stated_stop_is_recorded_*`; R2-6 / R2-6b (an edited or blanked stop line makes the run INVALID) |
| F2, G-27 coupling | closed | `g27_problems`; my F2 tests now pass as ordinary tests |
| F3, short stage | closed | my F3 test passes as an ordinary test |
| F4, wording | closed in the code and the draft; the decision-log wording needs changes (section 4) | |

### Attacks on the new design

"Both rules" in the last column means an outcome that is not detected also defeats rule a, so it is a general limit,
not specific to b.

| # | Attack | Result | Under rule a too? |
|---|---|---|---|
| a | Second R10 attempt against a **copied** original folder | detected: INVALID (identity = the original's attempt id; R2-4) | yes, also INVALID |
| b | Second R10 attempt against a **renamed** original folder | detected: INVALID (R2-4) | yes |
| c | Second attempt in a **copied registry**, given to `combined_verdict` as `rerun_attempt_registry` while the original uses the real one | **undetected: REPORTED** (R2-3, xfail, both rules). The CLI passes one registry; the API accepts two | yes: general (API) |
| d | Registry **and** heads file **cut back** consistently to before the stop and the first R10 line | **undetected: REPORTED** (`test_LIMIT_*`, both rules). The code states this limit itself (`g6_integrity.py` "someone who rewrites the registry, the heads file AND ...") | yes: general |
| e | A line of the registry **edited** in place (stop reason changed) | detected: INVALID (R2-6b; the verdict checks the registry chain and heads) | yes |
| f | The stop line **blanked** in place | the original's **resume is NOT refused** (the resume path checks neither the chain nor the heads); the verdict is INVALID (R2-6). Detected, but late | yes (any chain break) |
| g | A stop that contradicts the recorded one | refused (author's test) | n/a |
| h | **Declaration written but never run** (crash between the declaration and the first start) | the declared P-204 re-attempt with cause `host_interruption_before_first_record` is allowed and is the R10 result (R2-5, both rules). Re-running the same command into the same empty folder declares a second attempt and is INVALID (R2-5b, both rules, as before the fix) | same under a |
| i | **Ledger, start chain and hashes all changed consistently** in the original: the record, arrays and LEDGER line of the trial recorded at the last start deleted (the LEDGER is not hash-chained, and no STARTS line lists that record) | **undetected** (R2-1). `original_record_problems` is empty, and the primary verdict equals that of an honest run whose top trial never wrote a record (`INCOMPLETE`, no problems, `NO_RECORD`). Under b the re-run moves to the next trial: **REPORTED, final**. Under a there is no payoff: RERUN_REQUIRED (control test) | the deletion is undetected under a too, but **only b pays for it** |
| j | Change of rule between declaration and compare | detected: INVALID (R2-8, both directions) | n/a |
| k | A re-run started with plain `g6_exec.execute`, so its declaration has no `r10_of` / `r10_selection` | not treated as an R10 line, so neither the count nor the selection check applies to it; it still compares REPRODUCED (R2-9). Harmless while presence is fixed, but the guard should require these fields under b | n/a |

## Findings

### R2-1 — MEDIUM (required, C1): under b, a consistent deletion in the original chooses the R10 trial

`FACT` (tests R2-1 xfail, `test_R2_1_facts_*`, `test_R2_1_control_rule_a_gives_no_payoff`):

- The original's records leave no trace outside its folder: `log_events` is set only for R10 runs.
- So deleting the first-ranked trial's record, its arrays and its LEDGER line leaves bookkeeping that is consistent
  and looks exactly like an honest crash.
- Cost to the analyst: nothing in k/N if that trial failed with a record. The reason label is falsified (OTHER /
  `no_record`).
- Payoff: under b, R10 re-runs the next trial and the run becomes final. Under rule a the same deletion gains nothing
  (RERUN_REQUIRED).

This is falsification of results, so it lies inside the general limit "a folder rewritten consistently is not
detected". But b turns it into a cheap way to choose the re-run trial, with a smaller footprint than forging a record.

**C1:** log every G6 run's records in the attempt registry (the existing R10_RECORD events, with record and array
SHA-256s, for every G6 attempt, not only R10). `original_record_problems` (and the verdict) must then check that every
record logged for the original's attempt still exists with its SHA-256. That reduces R2-1 to attack d (a registry
rewrite), which also affects rule a. As a side benefit, it also protects rule a against forged non-selected records.

### R2-3 — LOW (required, C2; both rules): `combined_verdict` accepts two registries

`FACT` (R2-3 xfail, both rules): `combined_verdict(..., attempt_registry=real, rerun_attempt_registry=copy)` reports a
second re-run that only the copy holds. The first re-run's recorded mismatch is in the real registry and is ignored.
The CLI passes one registry (D53 F-4), so this is reachable only through the API, but the API is what the tests and
any wrapper call.

**C2:** refuse when the two registries differ (or drop the second argument).

### R2-7 — LOW (required, C3): a refused re-run still ends the original for good

`FACT` (R2-7 xfail): `guarded_selection` calls `settle_original_stop`, which writes the `run_stop` line, before
`original_record_problems`, `g27_problems` and the selection. A stop stated to a re-run command that is then refused
is therefore recorded anyway, and the original can never resume.

R2-7b shows the honest case that matters: a crash between record and ledger on a start that is not the last. With a
stated stop, the resume that would reconcile the bookkeeping becomes impossible.

**C3:** check first and record the stop last, immediately before the declaration, and only if nothing refuses. A
stop stated with no re-run should be a separate, explicit command.

### R2-6 — LOW (recommended): the resume path does not check the registry chain

`FACT` (R2-6): with the stop line blanked, `execute` resumes the original. The verdict then marks it INVALID, so this
is detected, but only after compute is spent. Recommend that a resume run `read_registry(..., probs)` and
`heads_problems` as a first start does, and refuse on any problem.

### R2-9 — INFO (recommended): require the R10 declaration fields under b

A folder declared without `r10_of` / `r10_selection` should be a mismatch under b in `r10_guard_problems`. Today it
is only one when it is found among the R10 lines.

### General limits (both rules; state them, no change required for b)

- `INFERENCE` / `FACT` (`test_LIMIT_*`): rewriting the registry and its heads consistently (attack d) cannot be
  detected from files. The proposal already in `g6_integrity.py` (commit or push the registry after each declaration,
  a third anchor) is the remedy.
- `FACT` (R2-5b): repeating the same command after a crash before the first start is a repeat under G-30. The
  recovery is the declared re-attempt (R2-5). The operating notes should say so.

## 2. The adopted F1a / F1b / F1c strict xfails

- `FACT` (`git diff a8212855 b092a2c1`): only the module docstring and the xfail markers changed. No assertion,
  set-up line or helper was changed or weakened. F2 (x2) and F3 lost their markers and now pass as ordinary tests.
- `FACT` (`--runxfail`), each fails at the intended step:
  - F1a raises `Refusal` at the original's resume after the stated stop (line 106): "a stopped run never resumes".
  - F1b and F1c raise `Refusal` at the first `run_rerun` with the record withheld (lines 128 and 180): "original
    bookkeeping (review F1): ledger key ... has no record".
- Caveat: `raises=Refusal` accepts any Refusal anywhere in the test. The companion tests pin the messages with
  `match=`, so the coverage holds; nothing more is needed.
- F1c being caught does not block a legitimate path. Its set-up is the withholding attack; the honest path (an
  original whose ledger agrees, ended or stated stopped) passes in `test_F1_recorded_selection_*`, R2-5 and R2-7b.
  The second half of F1c (a record kept hidden makes the original INVALID) is no longer exercised; that is harmless,
  since the refusal comes first.

## 3. New refusals: can an honest run be blocked for good?

- **Crash between record and ledger on a start that is not the last**, with no stop stated: b refuses the re-run
  until the honest resume reconciles the bookkeeping; then the re-run proceeds and REPORTS (R2-7b, passes). Not
  blocked.
- **The same crash on the LAST start** (`FACT`, R2-7c): the primary verdict is already INVALID under both rules (an
  unreconciled record). b's refusal loses nothing that rule a keeps.
- **The same crash plus a stated stop**: blocked for good, because of R2-7 (C3). Under rule a the original is also
  INVALID, since the stop prevents the reconciling resume, so the loss comes from the order, not from b.
- **Crash between the declaration and the first start**: recoverable through the declared re-attempt (R2-5).
  Repeating the command is a G-30 repeat (R2-5b, both rules).
- `INFERENCE`: the stop is also recorded under rule a whenever `--original-stopped` is given (`guarded_selection`
  always settles it). Accepted, but it should be documented as irreversible.

## 4. The proposed decision-log wording

It is close, but not exact and not complete. The proposed text, the corrections, and the replacement wording follow.

### The proposed text

> G-24 (iv) b clarified (P-215): "the next trial" means the next trial in the same stage's SHA-256 ranking that has
> an original record (every trial ranked ahead of it without one is skipped and listed, and stays a failure in k/N);
> a stage with fewer than k recorded trials keeps rule a for its remaining places (RERUN_REQUIRED, never INVALID; the
> run stays non-final for R10). Rule b applies only while both G-27 rules count a trial without a record as a
> failure; "has an original record" is decided with the original's ledger; a stop of the original used by a
> substitution is recorded before the re-run and ends the original for good; R10 attempts are counted per original
> run (G-30). Rule b is switched on only after a second independent review.

### Corrections

1. **Inexact:** "a stop of the original used by a substitution is recorded before the re-run". The code records *any*
   stop stated to a re-run step, under either rule, whether or not a substitution happens, and before the checks
   (R2-7).
2. **Inexact:** "decided with the original's ledger". Precisely: the record file exists and agrees with its LEDGER
   line, record SHA-256 and array SHA-256s; the STARTS chain is intact; and every record file of a manifest trial has
   a LEDGER line. Any disagreement refuses the re-run and is a mismatch at comparison (INVALID under P-202).
3. **Incomplete:** "R10 attempts are counted per original run". Say what follows: the original is identified by its
   attempt id, so copies and renames are the same original. Only the first ordinary R10 attempt over it (any subset)
   is the R10 result. Any other attempt, except the one declared P-204 re-attempt, makes the run INVALID.
4. **Missing:** part 2. Each R10 declaration records its selection and rule before the re-run starts. A difference
   from the selection or rule at comparison is a mismatch (INVALID).
5. **Missing:** the residual limits. A consistent rewrite of the attempt registry and its heads file is not
   detectable from files (both rules), and, until C1, neither is a consistent deletion in the original (R2-1).
6. **Out of date:** "switched on only after a second independent review". This is that review. Replace with the
   condition below.

### Replacement wording

> G-24 (iv) b clarified (P-215, review `REVIEW_G24_IVB.md` / `REVIEW2_G24_IVB.md`): "the next trial" is the next trial
> in the same stage's SHA-256 ranking (key g6-r10-subset-v1) that has an original record; every trial ranked ahead of
> it without one is skipped, listed and stated, and stays a failure in k/N; a stage with fewer than k recorded trials
> keeps rule a for its remaining places (RERUN_REQUIRED, never INVALID). b is refused unless both G-27 rules count a
> trial without a record as a failure. "Has an original record" = the record file exists and agrees with the
> original's LEDGER (record and array SHA-256s), the STARTS chain holds, and [after C1] the record logged for the
> original in the attempt registry; any disagreement refuses the re-run and is a mismatch at comparison. A stop of the
> original stated to a re-run is recorded in the attempt registry [after C3: only once every check has passed] and
> ends the original for good; the verdicts use it. Each R10 declaration names the original (attempt id) and records
> its selection and rule; a difference at comparison is a mismatch. Only the first ordinary R10 attempt over an
> original run, whatever its subset, is the R10 result; any other except the one declared P-204 re-attempt makes the
> run INVALID (G-30). Limit: a consistent rewrite of the attempt registry and its heads file is not detectable from
> files (both rules). Switched on once C1-C3 of REVIEW2 are in and its tests R2-1, R2-3, R2-7 pass.

## Review tests (`review_tests/test_review2_g24_ivb.py`, not in the suite)

| Test | Result on b092a2c1 | Shows |
|---|---|---|
| R2-1 fabricated no-record under b | XFAIL (REPORTED, other trial re-run) | R2-1 |
| R2-1 facts (honest-equivalent, no registry trace) | pass | R2-1 |
| R2-1 control, rule a | pass (RERUN_REQUIRED) | no payoff under a |
| LIMIT registry and heads tail cut (a, b) | pass (REPORTED: undetected) | general limit |
| R2-3 split registries (a, b) | XFAIL (REPORTED) | R2-3 |
| R2-4 copied / renamed original | pass (INVALID) | attacks a, b |
| R2-5 crash after declaration, declared re-attempt (a, b) | pass (REPORTED) | honest recovery |
| R2-5b same command repeated (a, b) | pass (INVALID) | G-30, both rules |
| R2-6 blanked stop line | pass (resume allowed, verdict INVALID) | R2-6 |
| R2-6b edited stop reason | pass (INVALID) | attack e |
| R2-7 refused re-run records no stop | XFAIL (stop recorded) | R2-7 |
| R2-7b crash between record and ledger, then resume | pass | not blocked |
| R2-7c the same crash on the last start (a, b) | pass (INVALID under both; b refuses) | no new loss |
| R2-8 rule change between declaration and compare (a->b, b->a) | pass (INVALID) | attack j |
| R2-9 re-run outside `run_rerun` | pass (REPRODUCED, no guard problem) | R2-9 |

Run (WSL, worktree root): `PYTHONPATH=src:experiments/D49_g6_offline python -B -m pytest -p no:cacheprovider -q -rxX
experiments/D49_g6_offline/review_tests/test_review2_g24_ivb.py` (FAKE executor; no MuJoCo).
