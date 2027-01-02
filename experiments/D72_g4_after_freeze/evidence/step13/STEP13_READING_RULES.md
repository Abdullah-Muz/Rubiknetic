# Step 13: how the three checks are read. Written on 2027-01-01 before any of them started.

1. **Independence** (`indep_check.py`, seed 29899, hold c1, plan `d22_tour.json`, to handoff 2, clean and poison): PASS if `INDEP_COMPARE` says `"pass": true` and neither run has a `harness_error` or ends before handoff 2.
2. **Bitwise regression** (`seq_tour.py`, seed 29899, hold c1, `d22_tour.json`, `--stop-after 5`; `cmp_prefix.py` against `seq_dev/p185/regress`, tag 29899_c1): PASS if trace and signals are prefix-equal, 0 differences, and no `harness_error`.
3. **Freeze tests** (`tools/freeze_tests.sh`): PASS if it says so itself: six processes, 0 failed, 0 errors, 0 skipped.

All three must pass; only then does row P-313 carry the words of step 14. Otherwise a new freeze is needed.

**Limits, known beforehand:** the tour of 1 and 2 has quarter turns only, so arm A never aims in it; the checks show that nothing else changed and that no control reads the audit, not that aiming is independent of it (that is shown by reading the code and by the judges' own reckoning of the angles). The second old regression tour, 28129 (straddle grip), is not repeated: its fourth move is a half turn, and today's robot aims for it at a receive within the first five handoffs, so it must differ from its old record. The last two regressions (P-194, D46) used 29899 alone as well.
