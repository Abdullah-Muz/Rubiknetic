# Independent review: T5-T7 checker, scope-brief filler, T1-T4 checker (D51, UNSCORED)

Reviewer: independent of the author. Written 2026-12-20 (UTC), on branch `g4-pr2-rca` at head `6480c20`.
Tours 7-10 had not been opened when this was written. The review used only the code, the README and the committed
six-tour tables (`tables/turn_pose.csv`, `tables/turns.csv`), plus synthetic tables and reports. It read no PR2
record and nothing under `experiments/E9_scored_g4/pilot_r2/`, and ran no MuJoCo. The reviewed code was not changed.

Under review:
- `check_predictions_t5_t7.py` with its test (`99e5617`);
- `fill_brief.py` with its test (`6480c20`);
- `check_predictions.py`, the T1-T4 checker (no diff).

## Verdict

| Item | Verdict |
|---|---|
| `check_predictions_t5_t7.py` | **Use with the stated readings recorded** (section 3) before the new tables are opened. M2 should be closed first, either by a report-only change or by the manual rule in section 3. |
| `fill_brief.py` | **OK to use as is.** L2 and L3 are recorded. |
| `check_predictions.py` (T1-T4) | **Unchanged.** Nothing to do. |

No finding is High. No finding changes a threshold or a rule. The 35 existing tests pass. The four probes in
`probes/test_probes_t5t7_filler.py` are expected to fail (4 xfailed, strict, `raises=AssertionError`).

## 1. Provenance and timing (`FACT`, git)

| Commit | UTC | What |
|---|---|---|
| `515dda3` | 2026-12-19 21:58:33Z | T1-T4 text (README §7) |
| `a1973d4` | 2026-12-19 22:58:34Z | `check_predictions.py` added; its only commit |
| `c770783` | 2026-12-19 23:42:06Z | T5-T7 text added (branch `g4-rca-review`) |
| `4c98491` | 2026-12-19 23:46:01Z | the T5-T7 provenance line changed from "about 23:45Z" to "23:42Z (commit `c770783`)". This is the only change to the T5-T7 subsection since `c770783`; the table and the outcome paragraph are byte-identical. |
| `99e5617` | 2026-12-20 02:17:19Z | `check_predictions_t5_t7.py` |
| `6480c20` | 2026-12-20 02:26:11Z | `fill_brief.py` |

- The T5-T7 text predates `99e5617` by 2 h 35 min.
- The T1-T4 table is identical at `515dda3` and at HEAD.
- `git diff a1973d4 HEAD -- check_predictions.py` is empty. Note: the file did not exist at `515dda3`, so it is
  "unchanged since its only commit", not "unchanged since `515dda3`".
- Nit: the checker's docstring (line 3) says "about 02:30Z"; the commit is at 02:17Z.

## 2. Findings

### Medium

**M1. T5c can be read as one pooled correlation or as one correlation per side; the text does not fix which**
(`check_predictions_t5_t7.py:110-121`, pooled at line 118).

- Text: "Within the new ±y half turns, corr(core rotation, |r0|) < 0.3 … six-tour 0.02 / -0.02 … not testable if
  fewer than 5 such turns".
- For the pooled reading (the author's):
  - In the same table, "the new ±y half turns" means the union of +y and -y. T5a's six-tour value of 1.10° is the
    pooled mean over all 19 ±y half turns (1.101°, verified). T7's "every new ±y half turn" is also the union.
  - The text uses one "corr" and one count threshold ("fewer than 5 such turns").
- For the per-side reading:
  - The cited figure "0.02 / -0.02" is two per-class values (+y half n = 13, -y half n = 6).
  - X1's pre-stated row was per class, with n ≥ 5 per class.
- My reading is that the text supports the pooled reading somewhat better. The per-side figures were cited because
  X1 computed no pooled ±y value (X1's "all half turns" value, 0.11, includes +x).
- The two readings can disagree, because +y and -y half turns differ in mean (1.05° vs 1.22°). Six-tour values:
  - 56 turns: pooled -0.03, per side 0.02 / -0.02.
  - PR2 alone: pooled -0.27 (n 12), per side -0.16 (n 9) / -0.86 (n 3).
- In 4 new tours, -y half turns will probably number fewer than 5. Under the per-side reading, T5c would then rest
  on +y alone or be untestable.
- The filler states the pooled reading in the brief (`fill_brief.py:665-668`), which is the right disclosure.
- Action: record the reading (section 3) before the tables are opened.

**M2. A new turn without a `turn_pose.csv` row is dropped without trace** (`check_predictions_t5_t7.py:59-74`;
`turn_pose.py:39-40`). Probe: `test_turn_missing_from_turn_pose_is_reported`.

- `turn_pose.py` skips any turn whose `TA_<tag>` or `TURN_<tag>` pose is missing (`continue`).
- `extract_tables.py` still writes that turn to `turns.csv`, with its core rotation and an empty axis.
- The checker treats `turn_pose.csv` as the primary table, so such a turn is excluded from every prediction. Nothing
  in the output says so.
- T5a needs only core rotation and class, so it could have scored the turn.
- T7 can read HELD or NOT_TESTED while a new turn above 1.5° exists that could not be scored.
- On the six-tour tables no turn is missing (both tables have 56 rows with the same keys). In a failing new tour,
  however, the dropped turn may be exactly the interesting one.
- Whether a turn stopped mid-move gets a `turn_logs` entry at all cannot be settled without reading records.
- Action: before opening, either add a report-only listing of such turns (no rule change), or record the manual
  rule in section 3.

### Low

**L1. `--new` accepts the in-sample tours** (`check_predictions_t5_t7.py:188`). Probe:
`test_new_refuses_in_sample_trials`.
- The regex accepts s28151-s28156, but README §7 scores T5-T7 on new tours only.
- This is mitigated downstream: `fill_brief.py:222` refuses any `new_trials` other than exactly s28157-s28160.

**L2. A failing tour whose SAFE_STOP has no operation attached is counted nowhere** (`fill_brief.py:260-261`,
`286-288`). Probe: `test_unattributed_safe_stop_counted_or_flagged`.
- If the stop has no integer op, `round2.tour_summary` sets `op_kind` None and every `failed` to 0. This also
  happens if the op lies past the planned ops.
- `classify_ids` then skips the stop's `5.1 ops-recorded` and `5.4 ops-completed/safe-stop/final-state` ids, because
  a stop exists.
- The tour is listed as FAIL, but it adds 0 to `k_any`, and "any" is not marked as a lower bound.
- The cross-check against the report's `per_op` (lines 343-345) cannot catch this, because both sides use the same
  derivation. The case is unlikely but silent.

**L3. The filler does not check how many new turns the T5-T7 file actually scored** (`fill_brief.py:221-227`).
Probe: `test_new_trial_without_rows_is_disclosed`.
- It checks `new_trials`, but not `new_trials_with_rows` or `n_new_turns`.
- So a new tour that contributed no scorable turn is not mentioned in §1.2. The per-prediction n values are shown,
  but the missing tour is not named.

**L4. The T5-T7 output does not identify the code that produced it** (`check_predictions_t5_t7.py:199-202`;
`fill_brief.py:78`).
- The output carries no commit, file hash or code version.
- The brief hard-codes "commit `99e5617`". If the checker were changed before it is run, the brief would misstate
  which code scored T5-T7.
- Suggestion: at fill time, record `git log -1 --format=%H -- check_predictions_t5_t7.py` in the disclosure.

**L5. NaN values in the tables would give a silent FALSIFIED.**
- A literal `nan` in `turn_pose.csv` makes means and correlations NaN. Every comparison with a NaN is False, which
  yields FALSIFIED (T5a/b/c), or an exception in `lstsq` (T6).
- `turn_pose.py` writes finite residuals and empty cells raise, so this is unlikely. No probe was written.

**L6. `--tables-dir` is not checked against the prediction files' `tables_dir`** (`fill_brief.py:706-709`). It is used
for S6 only; the provenance banner states which folder was used.

Nits:
- `prob()` prints "1.00" for values from 0.995 up to 1.
- The README's "six-tour" values for T5-T7 are 12-tour values: 56 turns, PR2 s28151-56 plus D10 s28145-50, the
  X1-X3 data. The checker docstring says "56 six-tour turns". This affects only the descriptive references, not the
  scoring.

## 3. Choices the text does not fix, and the reading the text supports

Readings to record before the new tables are opened. "Code" means what `99e5617` does.

| # | Point | Code | Reading the text supports |
|---|---|---|---|
| 1 | T5a "quarter turns" | q = 1, every side (+x quarter included) | Same. The six-tour 0.49° pins it: q = 1 on every side gives 0.487°; ±y only gives 0.503° (it would be cited as 0.50); q ∈ {1, 3} gives 0.686°. |
| 2 | "±y half turns" (T5a, T5c, T7) | union of +y and -y, q = 2 | Same (T5a's 1.10° is the pooled mean). |
| 3 | T5c pooled or per side | one pooled correlation; per-side values reported descriptively, without a threshold | Pooled, as primary (M1). Record also: if the per-side value of a side with n ≥ 5 lies on the other side of 0.3 from the pooled value, the brief says "T5c reading-dependent" and counts it for neither cause. |
| 4 | T5c sign | one-sided: corr < 0.3 holds, so a strongly negative corr holds | Fixed by the text ("falsified if corr ≥ 0.3"); the code follows it. (X1's Hmc row used \|corr\|; T5c does not.) |
| 5 | Correlation type | Pearson (`np.corrcoef`), as X1-X3 | Same (X1-X3 definitions). |
| 6 | Zero variance | corr undefined: UNDECIDABLE ("no spread") | Not in the text; a reasonable reading. Record it. |
| 7 | T6 regression | OLS of z1 on z0 with intercept (as `x_checks.slope_ratio`); slope in [0.5, 0.95], both bounds inclusive; sd ratio strictly < 1 (ddof cancels in the ratio) | Inclusive is the natural reading of "0.5-0.95"; the rest is fixed by X2. |
| 8 | T6 "all new turns" | every scorable new turn, including +x turns, where X2's re-seated component is y; the "fewer than 8" count uses scorable rows | Same (X2 was pooled over all classes). |
| 9 | T7 bounds | core > 1.5° strict; ratio ≤ 0.5 and cos ≥ 0.8 inclusive; perpendicular ≥ 1.0° inclusive | Same as the text. |
| 10 | T7 geometry | axis = `axisA_TA_TURN` (rounded to 3 decimals in the table); perpendicular = core rotation × sin∠(axis, -r0), as `x_checks` X3 | Same (X1-X3 definitions). |
| 11 | T7 with \|r0\| = 0 | cos = 0 and ratio = ∞: not a re-seat; all rotation counts as perpendicular | Not in the text. With no direction back to square, a re-seat is undefined. Record it. |
| 12 | T7 part (ii) with no ±y half turn > 1.5° | true (vacuous) | Not in the text. "Every … has" is vacuously true; T7 is still tested on part (i). Record it. |
| 13 | Rounding | thresholds compared to unrounded values; the inputs are table values rounded to 4 decimals (axis to 3) | Not in the text. Record "no further rounding". |
| 14 | Inclusion | `set == "PR2"` and trial in `--new`; D10 rows excluded; core rotation = the record's `core_rot_deg` (not `rotA_TA_TURN`) | Same (X1-X3 definitions). |
| 15 | Which tours | any `--new` list; the filler requires exactly s28157-s28160 | s28157-s28160, plus s28161/s28162 only if present. Under the filler a top-up refuses the whole fill, so the user decides. |
| 16 | Missing data | turns without a pose row are dropped silently (M2); empty cells raise; NaN gives FALSIFIED (L5) | Not in the text. Proposed rule: after the run, compare the new trials' (trial, tag) sets in `turns.csv` and `turn_pose.csv`. List every turn found only in `turns.csv`, with its `core_rot_deg`, in the disclosure. If one exceeds 1.5°, report T7 as "<outcome> on scorable turns; N unscorable turn(s) > 1.5°". Do not recompute T5a by hand. |

The checker reproduces the README's six-tour values on the committed 56 turns (re-run here): T5a 1.101° vs 0.487°;
T5b 0.961 (n 11); T5c per side 0.020 / -0.021 (pooled -0.026); T6 slope 0.748, ratio 0.811; T7 7 large turns, none
a pure re-seat. All five read HELD on the old data.

## 4. `fill_brief.py`: checks requested

- **Refuses unless COMPLETE, with seeds exactly 28151-28160:**
  - `check_report` (lines 195-218) refuses unless `status.run_state.state == "COMPLETE"`.
  - It requires `pilot.seeds` and `h_round2.counting.trial_seeds` to equal the list 28151..28160 (order-sensitive,
    so it errs towards refusing).
  - The sorted tour seeds must equal the same list, so there are no duplicates and no extras. Sections a and g must
    list exactly s28151-s28160.
- **Clopper-Pearson:**
  - Checked against an independent exact computation: binomial sums with 60-digit `Decimal` and 180-step bisection,
    without scipy.
  - Cases: 3/150, 1/150, 0/81, 3/69, 5/266, 9/266, 2/32, 10/10, 4/6, 0/1, 1/1. Maximum difference 1.4 × 10^-14.
  - Results match the G6 note: 3/150 [0.41, 5.73] %, 1/150 [0.02, 3.66] %, 0/81 upper 4.45 % (closed form
    1 - 0.025^(1/81)), 3/69 [0.91, 12.18] %.
  - One-sided 95 % upper for 3/150: 5.088 %, equal to the independent value and the note's 5.09 %.
  - `upper_one_sided` uses the two-sided 90 % interval, which is correct.
- **Tour-level probabilities:**
  - P(10/10) = p^10 and P(30/30) = p^30.
  - P(≥16/20) = 1 - F(15; 20, p). At p = 4/6 it gives 0.1515, equal to the exact rational sum, so the interim
    "0.15" is reproduced; P(10/10) gives 0.017 ("0.02") and P(30/30) 5.2 × 10^-6.
  - From per-operation rates: (1 - 3/150)^28 = 0.568 and (1 - 1/150)^28 = 0.829. P(≥16/20) = 0.027 / 0.753. G6
    numbers: 36.6 % / 13.7 %; p* = 0.2265 %; 8.8×. All equal the draft's interim numbers.
- **Option B:**
  - Uses the c1 tours' per-operation k_any / n, the two-sided 95 % CP upper bound and the c1 mean ops per tour.
  - The interim check 0/81 gives upper 4.45 % and (1 - 0.0445)^28 = 0.279, so the draft's "28 %" is reproduced.
  - Each figure is labelled as at the point rate or at the bound.
- **No PASS reading:**
  - The P-200 (1) rows follow the rule in the decision log: D8 must be PASS (NOT_CHECKABLE fails) and kill-and-resume
    must be PASS.
  - A mechanical PASS is refused (lines 604-606).
  - The key `pass_` matches `round2.tour_summary` on `g4-pr2-report`, so row 3 is not stuck at False.
- **No tour dropped silently:** all 10 tours must be present in sections a, g and h. Two gaps remain: an operation
  failure from an unattributed stop (L2), and a T5-T7 tour without rows (L3).
- **The draft is never edited:**
  - The draft is only read.
  - The output is opened with mode `"x"`.
  - The output is refused if it exists, resolves to the draft, or lies under `pilot_r2/`.
  - Every slot must match exactly once, and no `⟦FILL` may be left.
- **Definitions:** k_any counts criteria failures. A successful retry in a clean tour is not a criteria failure
  (`criteria.CLEAN_RETRY_ALLOWED = True`), so it is not counted. This matches the G6 note's definition. Failure ids
  that cannot be attributed to an operation (for example a carry `5.3 contacts`) are listed, and "any" is then
  marked as a lower bound.

## 5. Probes (`probes/test_probes_t5t7_filler.py`)

| Probe | Finding | Fails today because |
|---|---|---|
| `test_turn_missing_from_turn_pose_is_reported` | M2 | the output JSON never names the dropped turn |
| `test_new_refuses_in_sample_trials` | L1 | `--new s28151,s28157` returns 0 |
| `test_unattributed_safe_stop_counted_or_flagged` | L2 | the tour adds 0 to `k_any` and `lower_bound` stays False |
| `test_new_trial_without_rows_is_disclosed` | L3 | the filled §1.2 lines do not name s28160 |

Run:

```
python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/probes/test_probes_t5t7_filler.py
```

Result: 4 xfailed. Under `--runxfail`, each fails at its own assertion, not at setup.
