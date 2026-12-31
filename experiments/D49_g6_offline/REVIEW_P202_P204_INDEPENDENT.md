# Independent review: G6 judging changes for P-202 (3) and P-204 (4) (2026-12-19; UNSCORED; review only)

Scope: branch `g6-offline-tools`, head `7089363`, commits `60d4497..7089363` (G-28 / G-26 option c, G-24 (iii), the
P-204 (4)(b) R10 re-attempt, G-29 scope, G-30 registry, G-31 wording, `g4_reason_mode.py`, docs-consistency test).
The reviewer did not write this code and read it cold. Method: code reading plus fake-executor probes only (no MuJoCo, no
compile, no rendering, nothing under `pilot_r2/` read). The code was **not** changed. Every finding with code behind it
has a strict-xfail probe in `probes/test_review_p202_p204_probes.py`. The probe ids match the finding ids, and each probe
fails at its stated assertion (checked with `--runxfail`).

Counts: **High 1, Medium 4, Low 4** (5 code findings with 7 probes; 4 document findings).

## Status of the findings (added by the G6 worker after the fix, 2026-12-19; the review text below is unchanged)

`FACT` (fake-executor tests only; no MuJoCo). The 7 strict-xfail probes are now ordinary passing tests in
`probes/test_review_p202_p204_probes.py` (no xfail marker left), with 10 more tests of the same attacks and their
variants (17 in all).

| Id | Sev. | Status | How (code / docs) |
|---|---|---|---|
| F1 | High | FIXED | The runner logs R10 evidence in the attempt registry, outside the folder (`g6_integrity.R10_BEGUN`, `R10_RECORD` with record / array SHA-256s, `R10_SEAL` with the folder's file list at the end of every start); every comparison of a first re-run is recorded (`R10_COMPARISON`, `g6_rerun.record_comparison`, also by the `compare` command) before a re-attempt can be declared. The first re-run is compared as a finished attempt. `reattempt_problems` refuses on: a differing record / array / leftover in this or any recorded comparison; any selected trial with any begun evidence but no record compared equal (and still matching its logged SHA-256s); any file named for a selected trial anywhere in the folder that differs or cannot be compared (strict); for the interruption cause, any registry evidence that a trial began or a start ended; a missing folder (interruption with no evidence excepted); a folder that lost a sealed file or changed after its last recorded comparison; a first re-run not started by `g6_rerun`. F1a, F1b, F1c are passing tests asserting refusal and INVALID when the re-attempt is forced. |
| F2 | Medium | FIXED | Every registry line also goes into an append-only heads file (`<registry>.heads.jsonl`: line count, registry SHA-256, line SHA-256, previous head SHA-256; `g6_integrity.heads_problems`), and STARTS line 1 of each folder carries a `registry_anchor` (its declaration's position, SHA-256 and registry-prefix SHA-256). Dropping or editing a line breaks the heads file; rewriting the heads file too breaks every later folder's anchor. Every verdict states the registry head. Limit (`INFERENCE`): a consistent rewrite of registry, heads file and every affected STARTS file is not detected by files alone; committing the registry (or its head) to git at each declaration is a `PROPOSAL`. |
| F3 | Medium | FIXED | `futility_problems` accepts only a REPORTED and FINAL (R10 REPRODUCED, nothing unresolved) stage-S combined verdict of the same `block` whose registered-list SHA-256 equals the `stage_s_registered_list_sha256` the stage-R list names (both tie fields are hashed into the list's own pin). The admission is written to the manifest (`g29_admission`) and `run_verdict` re-checks it (`g6_exec.g29_recheck`); a failed re-check makes the run INVALID. |
| D1 | Medium | FIXED | Draft v1 §7.6 and D-7, brief §8.1 and its rows, sheet P202-Q2, one-pager (b) now state the conditions the code checks. |
| D2 | Medium | FIXED | Draft v1 H3 row and the one-pager: only positive audit evidence voids a run; an undetected hidden state edit leaves the trace of a slip and, under P-202, only fails that solve and flags the run. |
| F4 | Low | FIXED (strict option) | A recolouring `STATE_DISCONTINUITY` that the cube_logic replay of the same observed moves does not see is a code fault: `colour_problems` reports it as `PATHS_DISAGREE` (geometric path) and the run is INVALID. Chosen over "flag only" because it cannot fail a solve for a slip that did not happen. |
| F5 | Low | FIXED | The `g6_combined` CLI prints `g6_gate_statement`, `flagged_for_review`, `review_flags`, the R10 statements, `unresolved` and `final`. |
| D3 | Low | FIXED | The R10 comparison and the stage-R abandonment report now carry the G-31 statement; the docs list exactly where it appears (primary and combined verdicts, R10 comparison, abandonment report, combined CLI; not the re-scorer's own result, reported only inside the combined verdict, kept free of shared code). "Both attempts in every verdict" now reads "in every R10 comparison and every combined verdict given a re-run folder". |
| D4 | Low | FIXED | `g4_reason_mode` has a third mode `MAPPED_D` (`p204_3`, parts A + B + D), told apart by the marker `STOP_RULES_NAMED_FIRST` and a jam-stop probe; part D patch copied byte-identically from `g4-postpilot-prep` (`g4_p202_2/reason_mapping_D.patch`, SHA-256 checked); `STOP_CASE_G4_REASON` is per mode and per case (A+B+D: jam stops EXCESS_FORCE, unregistered OTHER); `test_stop_rule_labels` and the criteria-citation tests run under all three modes; the copy-check script takes `PARTS=ABD`. |

## High

### F1: a re-attempt cause is accepted even when the selected trial was never compared (P-204 (4)(b) bypass)
`FACT` (probes F1a, F1b and F1c; end-to-end check in the reviewer's scratch run: combined verdict **REPORTED**, R10
**REPRODUCED**, re-attempt `allowed: True`).
The first re-run here produced a **genuine record difference**. Under G-24 (iii), P-202, that run must be INVALID.
Each of the following edits made after seeing that comparison gets the one re-attempt accepted:
- **F1a.** Rename the trial directory (`G6fake` to `G6fake.old`) and empty `LEDGER.txt`, which has no hash chain
  (frozen G4 `integrity.py:346-356`). The only problem reported is `foreign directory: G6fake.old/`, so the cause is
  classified as `stray_or_partial_file`. The differing record still sits inside that folder and is never opened.
- **F1b.** Delete the whole first re-run folder (`shutil.rmtree`). `integrity` returns early with the single problem
  "no manifest" (`g6_integrity.py:528-535`). `trial_activity` of a missing folder is empty (`g6_rerun.py:429-436`), so
  the cause becomes `host_interruption_before_first_record`. A corrupted manifest gives the same result
  ("manifest does not parse"), and that early return also hides every other problem in the folder.
- **F1c.** Remove the trial's record and arrays, empty the ledger and drop any stray file. The trial still has a
  **BEGUN line**, yet `reattempt_problems` returns no problem.

Root cause:
- The first re-run is compared with `rerun_stopped=None` (`g6_rerun.py:358`). A missing record then counts as
  "incomplete" (`:560-566`), not as a no-record case.
- `reattempt_problems` (`:478-518`) blocks only on `no_record_cases` (`:500-502`) and on record differences it
  actually computed. It checks trial activity only for the interruption cause (`:515-517`).
- `begun_problems` never flags a BEGUN line that has no record (`g6_integrity.py:657-695`).
- The cause patterns (`g6_rerun.py:137-149`) do not look at content: a "foreign directory" can hold the trial's own
  records.
- An undecodable leftover is only a note (`:469-471`), so truncating a differing `.tid.json.tmp` by one byte also
  defeats the leftover comparison.

The module's own docstring contradicts itself. It says "none can follow from an outcome" (`:128`), yet it accepts a
cut-write leftover, which is an interruption during a trial (`:131`).

Proposed fix:
1. In the first re-run, every selected trial must either have a record that was compared and found equal, or
   (interruption cause only) show positive evidence that it never began. A BEGUN line, a ledger line or a leftover
   without an equal record blocks the re-attempt. So does an undecodable leftover.
2. Drop `foreign directory: ` from the allowed patterns, or open its contents and compare any record or array of a
   selected key inside it.
3. Do not accept "no manifest" or a missing folder as proof that nothing began. That needs evidence from outside the
   folder, for example the runner appending each R10 BEGUN event to the attempt registry, with the registry anchored
   as in F2.

## Medium

### F2: the attempt registry's hash chain has no external anchor (G-30, G-24 (iii))
`FACT` (probe F2). The setup: a first re-run with a genuine mismatch, then a plain second re-run (smoke lists are
allowed to repeat, with a warning). Delete the first re-run's registry line and recompute `prev_attempt_sha256` for the
remaining lines; anyone can do this (`g6_integrity.py:167-187`). The second re-run then becomes "attempt 1 of 1", and
the combined verdict is **REPORTED**. Nothing compares the registry with git, and nothing compares it with the
attempt ids recorded in each run folder's STARTS file.

Fix:
- Commit the registry after each declaration, and check at verdict time that every committed version is a prefix of
  the current file.
- Write the full registry line (`seq`, `prev_attempt_sha256`) into STARTS line 1 and compare it in `attempt_report`.

### F3: G-29 trusts a caller-supplied stage-S verdict that need not be final or belong to this block
`FACT` (probe F3). `futility_problems` (`g6_exec.py:771-805`) accepts a dict that is REPORTED but has `final: False`,
i.e. its R10 re-run is still unresolved. That stage-S run can still become INVALID under G-24 (iii) after stage R has
started.

`INFERENCE` from code reading:
- The verdict is a dict supplied by the caller. It is not re-derived from a run folder.
- Nothing ties it to the stage-R list's block: the docstring says "the stage-S run of the same block", but any pinned
  stage-S list will do.
- G-29 is checked only when execution starts (`:376`). Neither `integrity` nor `run_verdict` re-checks it, so the
  verdict of a stage-R run never shows that it was admitted correctly.

Fix:
- Require `final` and `rerun_status == "REPRODUCED"`.
- Name the stage-S registered-list SHA-256 in the stage-R list, and pin the two lists as a pair.
- Compute the stage-S verdict from its folder inside the check.
- Record what admitted stage R in the stage-R manifest, and re-check it in `integrity`.

### D1: the re-attempt documents promise a condition the code does not check
- Draft v1 §7.6 (`PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md:436-437`) says "no record or array of the first re-run
  differed **and no selected trial lacked a record**".
- The one-pager (`G6_FOR_THE_USER.md:73-77`) and the sheet (`G6_DECISIONS_SHEET.md:24`) say "only if no record or array
  of the first re-run differed".

A reader will take this to mean every selected trial was compared. The code compares only records that exist, and an
unfinished first re-run with a missing record passes (F1c). The one-pager also describes the third cause as "the host
stopping the re-run before any trial began". The code cannot establish that (F1b). Fix: change the code as in F1, or
state the real condition in the documents.

### D2: the documents still say a hidden state edit voids the run
- Draft v1 §1.1 (`PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md:119`): H3 = "no hidden reset, **state edit** or unreported
  restart ... a violation makes the run INVALID (a cube-state discontinuity is not one)".
- The one-pager (`G6_FOR_THE_USER.md:15-17`): "Any sign of a hidden reset or bookkeeping fault voids the run. A
  cube-state discontinuity (what an unobserved physical slip or drop leaves) ...".

A state edit that the edit audit does not catch shows up **only** as a discontinuity. Under G-28 (c) that fails the
solve and flags the run, but does not void it. The code says this plainly (`DISCONTINUITY_NOTE`,
`g6_integrity.py:460-462`); the documents leave a reader believing state edits still void a run. Fix: in both
documents, say that a hidden state edit leaves the same trace as a slip and, under P-202, no longer voids the run.

## Low

### F4: a fault in the geometric colour path is labelled a physical discontinuity
`FACT` (probe F4). I broke `geometric_to_cubie` with a monkeypatch. The integrity check's own replay through
`cube_logic` finds no discontinuity, yet `recolour_record` returns `STATE_DISCONTINUITY` for both records
(`recolour.py:179-183`). The run is neither INVALID nor flagged; a disagreement among the scorer's own paths is a code
fault under P-204 (4)(c). A pass that becomes a failure this way would still show up as a scorer disagreement
(RERUN_REQUIRED); a failing solve is relabelled with no sign at all.

Fix: in `colour_problems`, if the status is `STATE_DISCONTINUITY` while `state_discontinuities(rec)` is empty, report
it as `PATHS_DISAGREE` (the run is INVALID).

### F5: the combined-verdict command line drops the G-31 statement and the review flag
`FACT` (probe F5). `g6_combined.py:107-109` prints a fixed set of keys. That set has no `g6_gate_statement`,
`flagged_for_review`, `review_flags` or `rerun_statement`. Fix: print them.

### D3: "both attempts appear in every verdict" and "every verdict carries the statement" overstate
- Re-attempt reporting appears only in an R10 comparison and in a combined verdict given `rerun_out`. The primary
  verdict (`run_verdict`) has none (see `test_d49_rerun.py:535`). This affects `G6_FOR_THE_USER.md:76` and
  `G6_DECISIONS_SHEET.md:24`.
- The G-31 statement is missing from the re-scorer's result, from the R10 comparison and from the
  `futility_abandonment` report. Fix: reword the documents, or add the fields.

### D4: `g4_reason_mode` cannot tell the A+B mapping from A+B+D (`INFERENCE`)
P-204 (3) approved a part D (jam stops reported as EXCESS_FORCE). `mapping_of` (`g4_reason_mode.py:107-117`) has no
marker for part D, and its stop probe uses an A7d drop. A criteria file with part D applied would therefore still be
classed as `p202_2`, and the `STOP_CASE_G4_REASON` expectations would apply without anyone having checked them. Fix: add
a part-D marker and a jam-stop probe once that diff exists.

## Checked, no finding
- **Problem text controlled by an attacker (task item 2).** The patterns are applied with `re.match` to problem strings
  that the code builds with fixed prefixes. File names, attempt ids and trial keys appear only after those prefixes.
  STARTS-derived messages begin with "run attempt ...", which matches no pattern. No injection was found. The weakness
  is how broad the classes are (F1), not their text.
- **Registry.** Reordering lines without recomputing the chain breaks it, and every folder becomes INVALID. A second
  re-attempt, an undeclared second re-run, or a re-attempt line used outside R10 is INVALID (existing tests).
- **G-29 "preparation" label.** A smoke list is not pinned, so its results cannot be presented as a registered
  result.
- **G-28 (c).** A discontinuity in any turn fails the solve in both scorers ("5.2 state"). A difference between the two
  scorers' discontinuity lists is compared and gives RERUN_REQUIRED. `PATHS_DISAGREE` takes precedence over
  `STATE_DISCONTINUITY`.

## Probes (all `xfail(strict=True)` at review time; ordinary passing tests since the fix; they read no `pilot_r2` file)
`test_F1a_mismatch_hidden_in_a_foreign_directory_is_not_a_procedural_cause`,
`test_F1b_deleted_first_rerun_folder_is_not_a_host_interruption`,
`test_F1c_begun_trial_without_record_blocks_the_reattempt`,
`test_F2_rewritten_registry_cannot_turn_a_second_rerun_into_the_first`,
`test_F3_stage_r_needs_a_final_stage_s_verdict`, `test_F4_geometric_path_fault_is_not_a_physical_discontinuity`,
`test_F5_combined_cli_prints_the_gate_statement_and_the_review_flag`.
