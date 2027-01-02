# Drafts for step 14: the log row P-313, the G4 line of the gate table, line 3 of the validation plan

`PROPOSAL`, written 2027-01-01 before step 13 had ended. Nothing here is applied. `<...>` is to be filled in from the file named below it. Use either the three texts ending in PASSED or the three ending in FAILED, never a mixture.

**Where the row goes:** directly behind P-312, before P-15. The row that starts D-3 comes later and goes behind P-15, as the last row of the table. **If P-313 is taken by then, change the number in all three texts.**

**Why the gate line is worded so narrowly:** it stands behind every row of the log. `fault_smoke_d3/approval.py` ends an approval of D-3 when any later line names D-3, its tours or faults, or the freeze commit. So the line names none of them, and neither does the line of the validation plan. Keep it so when it is changed.

## All three checks have passed

Places: `<n G1>` to `<n OFFLINE>` from the lines `junit_...: N passed` in `evidence/step13/freeze_tests/freeze_tests.log`; `<END>` from the last line of `step13.log`. The numbers of the first two checks are `FACT`, read on 2027-01-01 from `step13.log`.

### ROW_PASSED

```text
| P-313 | **G4: the checks after the freeze. STEP 13: PASS, all three, at the freeze commit `caa08d32bbc847d142f4116644d160e6597dde91` (P-312).** `FACT` (`experiments/D72_g4_after_freeze/evidence/step13`, ended <END>): **(1) Independence: PASS.** One known tour (29899, c1) was flown twice up to its second handoff, once with the true state of the cube spoiled in the record that only the judges may read. Both runs are the same in all 193,262 steps and all 7 decisions. **(2) Regression: PASS.** The same tour, flown up to its fifth handoff, is bit for bit the record of P-185 (`seq_dev/p185`): 1 trace array and 407 signal arrays, 0 differences. **(3) Tests: PASS.** Six processes, 0 failed, 0 errors, 0 skipped: G1 <n G1>, G2 <n G2>, G3 <n G3>, REST <n REST>, PLANS <n PLANS>, OFFLINE <n OFFLINE> passed. How each outcome is read was written down before the checks started (`STEP13_READING_RULES.md`). **Limits:** the tour of (1) and (2) has quarter turns only, so arm A never aims in it. The two checks show that nothing else has changed and that no control reads the judges' record; they do not show that aiming is independent of it. That rests on reading the code and on the judges' own reckoning of the angles. The second old regression tour (28129, straddle) was not flown again: its fourth move is a half turn, for which today's robot aims, so it must differ from its old record. The last two regressions (P-194, D46) used 29899 alone as well. **Kept with this row** (same folder): the seed search of the freeze (sha256 `5a8964da`), the report of the recheck of the 30 plans (`94196cd8`) and the skeleton of the scored list (`91630a18`), all three packed, so that a later seed search does not take them for flown tours; the names of nine files in the private CAD folder are left out of the first. UNSCORED. This row approves nothing: no tour of any kind may start because of it | RECORDED (<DATE>) |
```

### GATE_PASSED

```text
| G4 Bimanual autonomy | **IN PROGRESS, NOT PASSED.** Rules and robot program frozen (P-312); the checks after the freeze passed (P-313); practice round 4 passed 10 of 10 (P-287, unscored); the scored run has not flown and needs an approval of its own. History: authorised P-168; practice rounds D10 and PR2 failed (P-193, P-207); PR3 passed under an exception (P-223); aiming and a more patient drop check were added before round 4 (P-277) (status <DATE>) |
```

### PLAN_PASSED

```text
**Status (<DATE>, from the `DECISION_LOG.md` gate table and rows cited; not a sign-off):** G1 PASSED for M7 (P-95) and G2 PASSED for M7 (P-144), signed off below; G3 closed as a neutral comparison (P-166), not a checklist pass; G4 in progress and NOT passed: practice rounds D10 and PR2 failed (P-193, P-207), PR3 passed under an exception (P-223), round 4 passed 10 of 10 (P-287, unscored), rules and robot program frozen (P-312), checks after the freeze passed (P-313), no scored run; G5, G6, G7: preparation only, no gate run. Unchecked boxes below are NOT RUN.  
```

## Something has failed

The row says what failed and nothing more. By the reading rules a new freeze is needed, and nothing may start. Cross out what does not apply; keep the numbers of the checks that did pass. Copy the evidence with `collect_step14.sh --failed`.

### ROW_FAILED

```text
| P-313 | **G4: a check after the freeze has NOT passed. The freeze of P-312 cannot be used; a new freeze is needed before any further tour.** Freeze commit `caa08d32bbc847d142f4116644d160e6597dde91`. `FACT` (`experiments/D72_g4_after_freeze/evidence/step13`, ended <END>): (1) Independence: <passed or failed>, <numbers from INDEP_COMPARE>. (2) Regression: <passed or failed>, <numbers from CMP_PREFIX>. (3) Tests: <passed or failed>; per process <passed, failed, errors, skipped>. **What failed:** <the check, its first difference or the names of the tests, in its own words>. **Cause:** <known, with its evidence, or: not known yet>. How each outcome is read was written down before the checks started (`STEP13_READING_RULES.md`); a failed check is not repeated until it passes. Kept with this row: seed search (`5a8964da`), recheck of the 30 plans (`94196cd8`), skeleton of the scored list (`91630a18`). No scored tour has flown, so none is lost. Next: find the cause, then ask the user. UNSCORED | RECORDED (<DATE>) |
```

### GATE_FAILED

```text
| G4 Bimanual autonomy | **IN PROGRESS, NOT PASSED.** The freeze of P-312 cannot be used: a check after it failed (P-313), and a new freeze is needed. Practice round 4 passed 10 of 10 (P-287, unscored); no scored run. History: authorised P-168; practice rounds D10 and PR2 failed (P-193, P-207); PR3 passed under an exception (P-223) (status <DATE>) |
```

### PLAN_FAILED

```text
**Status (<DATE>, from the `DECISION_LOG.md` gate table and rows cited; not a sign-off):** G1 PASSED for M7 (P-95) and G2 PASSED for M7 (P-144), signed off below; G3 closed as a neutral comparison (P-166), not a checklist pass; G4 in progress and NOT passed: practice rounds D10 and PR2 failed (P-193, P-207), PR3 passed under an exception (P-223), round 4 passed 10 of 10 (P-287, unscored), frozen (P-312), but a check after the freeze failed (P-313) and a new freeze is needed, no scored run; G5, G6, G7: preparation only, no gate run. Unchecked boxes below are NOT RUN.  
```

## To be decided by whoever applies them

- "G5, G6, G7: preparation only, no gate run" replaces "not started". The gate table still says NOT STARTED for all three. That is a change of wording beyond G4; leave the old words if it is not wanted.
- The old G4 line listed what P-168 to P-188 decided. The draft leaves that out, because the rows themselves say it.
