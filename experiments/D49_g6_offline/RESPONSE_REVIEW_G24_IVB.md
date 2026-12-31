# Response to the independent review of G-24 (iv) b (`REVIEW_G24_IVB.md`)

- Author's response, 2026-12-22 (UTC), branch `g6-offline-tools` (review read at `a8212855`). The review file is not
  edited. No MuJoCo, compile, simulation or rendering; synthetic folders and the FAKE executor only.
- `NO_RECORD_RERUN_RULE` stays `"rerun_required"`: rule b is switched on only after a second independent review.
- Labels as in the review: `FACT` (test or code), `INFERENCE`.

## F1 — HIGH: fixed, all four required changes

1. **Attempts per original run** (`FACT`): every R10 declaration (ordinary or P-204 re-attempt) carries `r10_of`
   (original attempt id from its STARTS line 1, original registered-list SHA-256, original folder).
   `g6_rerun.r10_guard_problems` lists every R10 declaration over the same original (`r10_original_lines`: lines
   naming it, plus R10 lines over the same subset list, never the original's own) and, if the given folder is not the
   first ordinary one, reports "R10 attempts are counted per original run ... a further attempt over any subset is a
   repeat (no best-of; G-30)" as a mismatch, so the combined verdict is INVALID. Shown by
   `test_d49_rerun_no_record_b.test_F1a_per_original_accounting_alone_makes_a_later_attempt_invalid` and
   `test_F1b_per_original_accounting_alone_makes_a_later_attempt_invalid` (the reviewer's two scenarios with the part-4
   / part-3 guard switched off: INVALID).
2. **Selection recorded and checked** (`FACT`): `guarded_selection` returns `r10_selection` (rule, keys, tids,
   skipped, substitutions, stages without record, original starts used, stop) and `g6_exec.execute(..., r10_log=dict)`
   writes it into the declaration before the first start; `r10_guard_problems` compares the recorded rule and keys
   with the selection now; a difference (e.g. an in-process rule override) is a mismatch
   (`test_F1_recorded_selection_and_rule_are_checked_at_compare`). Under rule b a declaration without a recorded
   selection is a mismatch; under rule a (selection a constant of the list) it is not, so older R10 folders compare as
   before.
3. **Ledger decides** (`FACT`): under rule b `original_record_problems` checks the original's manifest, the STARTS hash
   chain (so F5's padding is caught here), every LEDGER line against its record file and SHA-256 (and arrays), and
   every record file of a manifest trial against a LEDGER line; any problem refuses the selection in `run_rerun` /
   `run_reattempt` (before anything is written) and is a mismatch at comparison
   (`test_F1b_withheld_record_refuses_the_selection`). `select_for_rerun` itself still reads presence only (your P2
   holds); after the check, presence equals the ledger.
4. **Durable stop** (`FACT`): a stop stated to `run_rerun` / `run_reattempt` / `g6_rerun.py run --original-stopped`
   is written first as a hash-chained `run_stop` line (`g6_integrity.declare_stop`, `of_attempt` = the original's
   attempt id; never counted as an attempt); `g6_exec.execute` refuses every resume of that run
   (`stop_problems`); `run_verdict` and `combined_verdict` use the recorded stop for both scorers
   (`g6_exec.effective_stop`); a contradicting statement is refused (`test_F1a_stated_stop_is_recorded_and_the_original_never_resumes`).

**Your tests F1a, F1b (and F1c).** Adopted unchanged in text, but they cannot become ordinary passing tests: their
set-up step is exactly what parts 4 and 3 now refuse (F1a's resume after the stated stop, line "the 'stopped'
original resumes: allowed"; F1b's and F1c's first `run_rerun` with a record withheld). They are kept as strict xfails
with `raises=Refusal`, so they fail the suite if that refusal ever disappears. F1c passed on `f04ce41c`; it is in the
same position. The companion tests above show the refusals and, with those guards switched off, that F1a's and F1b's
final assertion (INVALID) holds through part 1. I believe the assertions themselves are right; only their set-up is
now impossible.

## F2 — MEDIUM: fixed

`select_for_rerun` raises ValueError under rule b unless `g6_verdict.NO_RECORD_RULE` and `NEVER_STARTED_AT_END_RULE`
are both `"count_as_failure"` (`g27_problems`). Your F2 test (both parametrisations) now passes as an ordinary test;
`test_F2_rule_b_refused_unless_both_g27_rules_count_as_failure` covers every permitted alternative;
`test_d49_docs_consistency.test_rule_b_needs_both_g27_rules_count_as_failure` checks the constants and the draft
sentence.

## F3 — LOW: fixed

The passed-over trials of a stage with fewer than k recorded trials are now in `skipped_no_record` and
`substitutions`, `substitution_statement` states the short stage, and the can-still-resume refusal applies. Your F3
test passes as an ordinary test. The fill keeps the first-ranked trials without a record (as your test expects).

## F4 — LOW: fixed in text

The constant comment and the comparison message now read "(NO_RECORD / never started; counted as a failed solve)".
Draft v2.1 §7.6 states that the substitute is the next trial in the ranking that has an original record, that a stage
with too few recorded trials keeps rule a there (RERUN_REQUIRED; the run stays non-final for R10), and the F1 / F2
guards (V2.1-12). **Withdrawn 2026-12-22:** the wording below is replaced by the second review's corrected version
(`REVIEW2_G24_IVB.md` section 4, quoted in `RESPONSE_REVIEW2_G24_IVB.md` section 4). Original proposal (for the
coordinator; the decision log is not edited here):

> G-24 (iv) b clarified (P-215): "the next trial" means the next trial in the same stage's SHA-256 ranking that has
> an original record (every trial ranked ahead of it without one is skipped and listed, and stays a failure in k/N);
> a stage with fewer than k recorded trials keeps rule a for its remaining places (RERUN_REQUIRED, never INVALID; the
> run stays non-final for R10). Rule b applies only while both G-27 rules count a trial without a record as a
> failure; "has an original record" is decided with the original's ledger; a stop of the original used by a
> substitution is recorded before the re-run and ends the original for good; R10 attempts are counted per original
> run (G-30). Rule b is switched on only after a second independent review.

## F5 — INFO

Padding STARTS is now caught at selection time under rule b (chain check in `original_record_problems`); a zero-byte
file or a directory at a record path has no matching LEDGER line or SHA-256 and is refused there too. Your P4 and P6,
which call `select_for_rerun` directly on synthetic folders without bookkeeping, still pass: they describe the
presence step, which is unchanged.

## F6 — INFO

Not changed. PH-13 on an R10 subset and whether R10 compute counts against G-11 remain open questions for the
pre-registration before the freeze (agreed; a refusal is never REPRODUCED, so not a bias route).
