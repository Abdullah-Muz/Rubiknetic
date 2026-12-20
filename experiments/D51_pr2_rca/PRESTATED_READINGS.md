# T5-T7: readings stated before tours 7-10 are opened (D51, UNSCORED)

- Written 2026-12-20 from about 03:05Z (UTC) on branch `g4-pr2-rca`, after `f008d6f` (the independent review
  `REVIEW_T5T7_FILLER.md`). Commit time: see the commit line below, filled in by the follow-up commit; the
  authoritative time is `git log -1 --format=%cI -- experiments/D51_pr2_rca/PRESTATED_READINGS.md` at the commit that
  added this file.
- **When this file and the revised checker were written and committed, no tour 7-10 data had been opened**: no PR2
  record for s28157-s28160 (or s28161/s28162), nothing under `experiments/E9_scored_g4/pilot_r2/`, and no new
  `turn_pose.csv` / `turns.csv` / `predictions_T5_T7.json`. Only the code, README §7, the review and the committed
  six-tour tables (`tables/turn_pose.csv`, `tables/turns.csv`) were used. No MuJoCo was run.
- No prediction rule, threshold or not-testable count was changed. README §7 (T5-T7 text, `c770783`) is unchanged.
  `check_predictions.py` (T1-T4) is unchanged.
- The readings are those of the review's section 3 ("Reading the text supports"), copied nearly verbatim. Each is tied
  to the line of `check_predictions_t5_t7.py` (revision 1) that implements it; the code carries the marker `R<n>` on
  or next to that line. `test_check_predictions_t5_t7.py::test_every_prestated_reading_is_marked_in_code` checks that
  every marker is present.
- `check_predictions_t5_t7.py` revision 1 SHA-256: written into every T5-T7 output as `checker_sha256` (review L4);
  `fill_brief.py` copies it into the brief and says whether it equals the file in the worktree at fill time.

Commit: `658833e` (`658833e4adfa510dcb8551cdcd25e576c0e6668f`), committed **2026-12-20T03:13:11Z** (UTC); checker revision 1 in that commit has SHA-256 `4027d1573d6f9017e33a620fe88149f2b5441d4908072d5d5aee8c0c84e23501`. This line was added by the follow-up commit, which changes nothing else; still no tour 7-10 data opened.

## Readings

Line numbers are those of `check_predictions_t5_t7.py` in the commit that added this file (`cp` = that file, `fb` =
`fill_brief.py`).

| # | Point | Reading (review §3, nearly verbatim) | Implemented at |
|---|---|---|---|
| R1 | T5a "quarter turns" | q = 1 on every side (+x quarter included). The six-tour 0.49° pins it: q = 1 on every side gives 0.487°; ±y only gives 0.503°; q ∈ {1, 3} gives 0.686°. | `cp:139` (`t5a`, `r["q"] == 1`, no side filter) |
| R2 | "±y half turns" (T5a, T5c, T7) | Union of +y and -y, q = 2 (T5a's 1.10° is the pooled mean). | `cp:134` (`is_y_half`) |
| R3 | T5c pooled or per side | Pooled, as primary. Per-side values reported descriptively, without a threshold. If the per-side value of a side with n ≥ 5 lies on the other side of 0.3 from the pooled value, the output (and so the brief) says "T5c reading-dependent", and T5c counts for neither cause; the pooled outcome is still reported. | `cp:180` (pooled corr), `cp:184-193` (`reading_dependent`, `outcome_note`); brief: `fb:473` |
| R4 | T5c sign | One-sided: corr < 0.3 holds, so a strongly negative corr holds; falsified if corr ≥ 0.3. (X1's \|corr\| is not used.) | `cp:188` |
| R5 | Correlation type | Pearson (`np.corrcoef`), as X1-X3. | `cp:125-130` (`corr`) |
| R6 | Zero variance | corr undefined: UNDECIDABLE ("no spread"). | `cp:128-129` (`corr` returns None), `cp:159`, `cp:181` |
| R7 | T6 regression | OLS of z1 on z0 with intercept (as `x_checks.slope_ratio`); slope in [0.5, 0.95], both bounds inclusive; sd ratio strictly < 1 (ddof cancels in the ratio). | `cp:207-210` |
| R8 | T6 "all new turns" | Every scorable new turn, including +x turns; the "fewer than 8" count uses scorable rows. | `cp:199` |
| R9 | T7 bounds | core > 1.5° strict; ratio ≤ 0.5 and cos ≥ 0.8 inclusive; perpendicular ≥ 1.0° inclusive. | `cp:244`, `cp:223`, `cp:227` |
| R10 | T7 geometry | axis = `axisA_TA_TURN` (rounded to 3 decimals in the table); perpendicular = core rotation × sin∠(axis, -r0), as `x_checks` X3. | `cp:86`, `cp:222` |
| R11 | T7 with \|r0\| = 0 | cos = 0 and ratio = ∞: not a re-seat; all rotation counts as perpendicular. | `cp:218-219` |
| R12 | T7 part (ii) with no ±y half turn > 1.5° | True (vacuous); T7 is still tested on part (i). | `cp:250` |
| R13 | Rounding | Thresholds compared to unrounded values; the inputs are table values rounded to 4 decimals (axis to 3); no further rounding. | `cp:77-86` (values used as read) |
| R14 | Inclusion | `set == "PR2"` and trial in `--new`; D10 rows excluded; core rotation = the record's `core_rot_deg` (not `rotA_TA_TURN`). | `cp:91` (`new_rows`), `cp:83` |
| R15 | Which tours | s28157-s28160, plus s28161/s28162 only if present. `--new` refuses the in-sample tours s28151-s28156 (review L1). Under the filler a top-up refuses the whole fill, so the user decides. | `cp:62` (`NEW_TRIAL_RE`); `fb:76`, `fb:226` |
| R16 | Missing data | After the run, compare the new trials' (trial, tag) sets in `turns.csv` and `turn_pose.csv`. List every turn found only in `turns.csv`, with its `core_rot_deg`, in the disclosure. If one exceeds 1.5°, report T7 as "⟨outcome⟩ on scorable turns; N unscorable turn(s) > 1.5°". Do not recompute T5a by hand. Empty cells raise. A non-finite value gives UNDECIDABLE with a reason, never FALSIFIED (review L5). | `cp:103-113` (`unscored_new_turns`), `cp:253-257` (T7 `outcome_note`), `cp:294-302` (output lists them); L5: `cp:120-122` and its callers; brief: `fb:242-262` |

Implementation details of R16 (`PROPOSAL` choices within the reading, stated now):
- The output always carries `unscored_new_turns`, `n_unscored_new_turns` and the flag `unscored_new_turns_present`;
  T7 always carries `scope` = scorable turns, the count of unscored new turns and the flag.
- T7's `outcome_note` ("⟨outcome⟩ on scorable turns; N unscored new turn(s) …, M of them > 1.5 deg or with unknown core
  rotation") is written whenever any unscored new turn exists, not only when one exceeds 1.5°. A turn whose
  `core_rot_deg` in `turns.csv` is empty or non-finite is counted as possibly > 1.5°.
- The `outcome` field itself keeps one of HELD / FALSIFIED / UNDECIDABLE / NOT_TESTED.
- The filler names any new tour with no scorable turn (review L3) and every unscored new turn next to T5-T7 in §1.2
  (`fb:242-262`).

## Six-tour check (committed 56 turns, unchanged by revision 1)

On `tables/turn_pose.csv` + `tables/turns.csv`, `evaluate()` of revision 1 gives exactly the field values of
`99e5617` / `f008d6f`; the only additions are the new fields (`reading_dependent`, `reading_dependent_sides`, T7
`scope` and unscored counts):

- T5a 1.101° vs 0.487° (README 1.10 vs 0.49);
- T5b 0.961 (README 0.96);
- T5c per side 0.020 / -0.021 (README 0.02 / -0.02); pooled -0.026; not reading-dependent;
- T6 slope 0.748, sd ratio 0.811 (README 0.75 / 0.81);
- T7: 7 large turns, 0 pure re-seats (README 0 of 7).

All five read HELD on the old data.
