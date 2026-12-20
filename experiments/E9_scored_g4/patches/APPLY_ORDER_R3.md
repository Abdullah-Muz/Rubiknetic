# Freeze-time patch series with PR3 as the pilot of record (PROPOSAL, round 3; not reviewed, not in force)

**Status: `PROPOSAL`, prepared 2026-12-20 on branch `g4-round3-kit` for P-208 (2) (round 3 = variant B, c1 holds only).
Nothing here is applied on any branch.** It changes the P-202 (2) series of `APPLY_ORDER.md` (branch
`g4-postpilot-prep`) only where round 3 makes it necessary, and only by new files: no existing patch file is edited.
Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## What changes and why

| Item | Change | Why (`FACT` unless marked) |
|---|---|---|
| 03 (E3A) | **replaced by `03R_selfcheck_defaults_ledger.patch`**; 03 stays in the folder as superseded, never applied | 03 writes the PR2 key `PR2/s28151` into `tools/freeze_groups.py` and `tools/freeze_tests.sh`. With PR3 as the pilot of record (proposal P-NEW-P) the selfcheck record is the lowest-seed PR3 trial with a ledger line. 03R writes **no** pilot label and no seed: `G4_SELFCHECK_RESULTS` (the pilot of record's results folder) is required for a full freeze run, and the key is derived from that folder's `LEDGER.txt` by the P-200 (3) rule (`freeze_groups.py selfcheck-key`) and exported, so the precondition check and the frozen test `tests/test_g4_selfcheck.py` see the same record; a key given by hand must equal the derived key. A dry run without the folder reports the selfcheck precondition MISSING (exit 1), as for any missing precondition. Neither file is frozen. |
| `tools/apply_freeze_patches.sh` | **`R3_apply_freeze_patches.patch`** (applied after merge 2, in its own reviewed commit) | The script accepts only `PR2/s<N>` keys (independent review of the round-3 proposal, M4 (a); `g4-postpilot-prep` l. 77-79, 106) and compares the key with the one E3A writes. The patch accepts `PR3/s<N>` (and `PR2/s<N>`), lists 03R in `SERIES_REAL` with its SHA-256, adds `SUPERSEDED_REAL` (03 may stay in the folder), and for a selfcheck patch that writes no key checks the key's form and records it. It also updates `tools/test_apply_freeze_patches.py` (real-series checks; 5 new tests) and row 03 of `APPLY_ORDER.md`. |
| 01 (Appendix B) | **must be regenerated, re-hashed and re-reviewed before the freeze (not done here)** | Independent review M4 (b): 01 adds PREREG text that contradicts variant B (item 17, the straddle fault path not smoke-tested, and the §3.4 sub-block text "even seed c1, odd seed straddle" kept as context). If the PREREG hold text is rewritten before 01, 01's hunk (context near l. 672) fails; if after, 01 still adds an untrue item 17. The regenerated 01 gets a new SHA-256 in `SERIES_REAL` and in `APPLY_ORDER.md`. |
| B01 (variant B scoring) | **not in this series**: committed before the PR3 launch (pilot_r3/README.md "Before launch" step 3) | B01 changes frozen scoring files (`scored_list.py`, `criteria.py`, two tests); the runner refuses a dirty frozen path and the launch commit is the zero-diff base, so it cannot wait for the freeze. `FACT` (2026-12-20, dry run): the series 01-09 with 03R applies after B01 on the merged base (`pilot_r3/dryrun/`). Review minor m1: `criteria.py`'s `SCORED_HOLDS` is unused and the verdict report's `per_hold` still iterates `HOLDS` (`criteria.py:1926-1927`), printing `straddle: 0`: a B01 revision item. |
| 02, 04-09 | unchanged (same files, same SHA-256) | `FACT` (throwaway clone, 2026-12-20): on main `8a6273c` + merge-plan 9.6 merges, 01, 02, 03R, 04, 05, 06, 07, 08, 09 apply in this order with `git apply --index`; 09 stays AWAITING REVIEW until the P-206 condition is recorded in the script (unchanged). |

## Order at the freeze (`PROPOSAL`; the post_pr3.sh freeze STOP prints it with the derived key)

1. After merge 2: `git apply --check experiments/E9_scored_g4/patches/R3_apply_freeze_patches.patch`, then
   `git apply --index` it and commit (reviewed).
2. Regenerate 01 for variant B; record its SHA-256 in `SERIES_REAL` and `APPLY_ORDER.md`; review.
3. `bash tools/apply_freeze_patches.sh --check --selfcheck-key PR3/s<N>`, then without `--check` (stages, never commits).
4. Per-patch tests of `APPLY_ORDER.md`; for 03R: `tools/freeze_groups.py list` (exit 0), `tests/test_freeze_groups.py`,
   `tools/test_freeze_tests_dry_run.py`, `tools/test_freeze_patch_03r.py`, `bash -n tools/freeze_tests.sh`.
5. Freeze commit (U), then `G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r3/run/results bash tools/freeze_tests.sh --dry-run`
   and the full run with the same variable.

## Validation (`FACT`, 2026-12-20, throwaway clones in the session scratchpad, deleted afterwards)

- 03R: `tests/test_freeze_groups.py` + `tools/test_freeze_tests_dry_run.py` 11 passed with 01, 02, 03R-09 applied;
  `freeze_groups.py selfcheck-key` on a two-line PR3 ledger gives the lower seed; a full `freeze_tests.sh` run without
  `G4_SELFCHECK_RESULTS` exits 2 before any test, and with a mismatching key exits 2. `tools/test_freeze_patch_03r.py`
  6 passed on `g4-round3-kit` (03R also applies to the unmerged tools).
- R3 apply-script patch: `tools/test_apply_freeze_patches.py` 22 passed (17 before + 5 new) on the merged base.
- End to end: `pilot_r3/dryrun/dryrun.sh` (see `pilot_r3/README.md` "Dry run").

| # | File | SHA-256 |
|---|---|---|
| 03R | `03R_selfcheck_defaults_ledger.patch` | `7c749b7ca529a0274faa9d62157c83f468a7bf021de7f6b77a38ef6378a2858c` |
