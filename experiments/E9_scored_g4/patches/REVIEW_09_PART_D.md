# Review of patch 09: reason mapping part D (P-204 (3), RM-5)

Independent review, 2026-12-19. The reviewer did not write the patch and worked from the patch, the code and the
records, not from the author's validation record. Labels: `FACT` (reproduced here), `INFERENCE`, `PROPOSAL`.

Under review: `experiments/E9_scored_g4/patches/09_reason_mapping_D.patch`, SHA-256
`7423d6aaa6ab74e7f600a035b5e807a04ce033fd7e8a31cf83bfff39e8fc0e7d` (branch `g4-postpilot-prep` `3c04385`). P-204 (3)
condition: validated in a throwaway clone, every D10 pass/fail and first failing criterion unchanged, reviewed before it
is applied.

## Verdict: **APPROVE**

09 changes only the reported reason of a stopped clean tour, as P-204 (3) intends: a `jam_stop` (first `+`-component)
gives `EXCESS_FORCE` even when other failures remain, unless a §5.1 failure remains; an unregistered stop reason keeps
the first failing criterion of the whole list (`OTHER`). No check found a pass/fail, first failing criterion,
criterion-id set or fault-tour change. No check found a new disagreement between `criteria.py` and `tools/verify_g4.py`.
The findings below were already there before 09 (F1-F3) or are wording points (F4-F6). None blocks approval.

## Set-up (`FACT`)

Throwaway clone with WSL git (`--shared`, push URL `DISABLED`, `gc.auto 0`), deleted afterwards: `main` `3b9dfaf`,
then the merge-plan 9.6 merges in order: `g4-launcher-fix` `f8510f7` and `g4-pr2-report` `3399496`, then the P-200 (4)
patch (`git apply --check` clean, committed), then `g7-repro-guide` `58a70de`, `g4-freeze-prep` `0f0258a`,
`g4-d45-inject` `d086e72`, `g4-tour-gif` `a8fc89c` and `g4-postpilot-prep` `3c04385` (the author used `76de25b`;
`3c04385` adds only 09, its documents and the script line). Result: 0 conflicts (auto-merges only: two READMEs,
`docs/G4_POST_PILOT_RUNBOOK.md`). One transient `fatal: unable to read tree` on the first try of the `0f0258a` merge
(reading objects over `/mnt/c`). The tree was readable right after, and the retry merged cleanly. Python: WSL venv,
`-B`, `OMP_NUM_THREADS=1`, one process at a time, ≥ 5 GB available checked before each run, a MuJoCo model-build and
renderer guard (`sitecustomize`) on: 0 blocked attempts (no guard log written). Peak RSS ≤ 129 MB. No simulation.
`pilot_r2/` not read.

## Checks and results

| # | Check | Result |
|---|---|---|
| 1 | SHA-256 of 01-09 equals `SERIES_REAL`; 09 equals the Appendix A block `reason_mapping_D` of `docs/G4_REASON_MAPPING_PROPOSAL.md` | equal; byte-identical (`cmp`) |
| 2 | `tools/apply_freeze_patches.sh --check --selfcheck-key PR2/s28151` on the merged head | 9 × "check OK", AWAITING REVIEW note, exit 0 |
| 3 | the same without `--check` | `REFUSED: awaiting review: 09_reason_mapping_D.patch`, exit 2; tree and index unchanged |
| 4 | 01-08 by `git apply --check --index` / `--index` in order (committed); then 09 the same way | all apply; 09 touches 5 files (+140 / −16): PREREG candidate, `criteria.py`, `tools/verify_g4.py`, both test files |
| 5 | D10, all six records on `main` (`pilot_d10/run/results`, manifest draw seed and sequence): `criteria.evaluate_record` before 09 (01-08) and after | **pass/fail, first failing criterion, criterion-id set, failure count and reason identical for 6 of 6** (table below) |
| 6 | D10: `verify_g4.judge_record` before and after; and against `criteria.py` | identical before/after; agrees with `criteria.py` on pass, first failing criterion, reason for 6 of 6 |
| 7 | `tools/g4_criteria_dump.py` (own process) and then `tools/verify_g4.py --skip-git-check --compare <dump>` (own process), after 09 | "6 of 6 tours agree (pass, reason, first failing criterion, criterion-id set)"; committed `d10_rejudge.json` 6 of 6 (pass, reason); `G4 re-judge: OK`, exit 0 |
| 8 | `tests/test_g4_criteria.py` with 09 | **366 passed**, 1 warning (report-only dev-record warning, as before), exit 0 |
| 9 | `tests/test_verify_g4.py tests/test_verify_g3.py` with 09 | **85 passed**, exit 0 |
| 10 | test-first: the six new or changed part-D tests on 01-08 code (09 tests only) | 6 failed without 09 (4 criteria, 2 verify_g4). All 6 pass with 09, none skipped: both D10-dependent tests ran |
| 11 | property-style search (below): 38,844 distinct stopped-clean-tour failure lists, `criteria.reason_detail` / `failure_reason` and `verify_g4.stopped_tour_reason` + `failure_reason`, before and after 09 | first failing criterion never changes (0 of 38,844, either implementation). **0 disagreements introduced by 09**. 268 removed. 108 remain, all F1 (pre-existing). Registered non-jam stops: 0 reason changes. Intended-rule violations: 0 |
| 12 | fault tours: the same stop reasons as TF1 S6 re-statements (114 lists), and D10 s28148 mutated to TF1 / TF2 | the stop rule never applies (`stop_reason` None in `criteria`; `None` from `stopped_tour_reason` for kind ≠ clean); mutated TF1/TF2 outcomes identical before and after 09 |
| 13 | D10 s28148 mutated: stop reason × {as recorded, `void`, `void` missing, `harness_exception`, `aborted`, TF1, TF2} (35 cases), before and after | only the three intended changes, all in un-mutated clean records: `jam_stop` and `jam_stop+R2` go from HANDOFF_FAILURE to EXCESS_FORCE, and "something new" goes from HANDOFF_FAILURE to OTHER, in both implementations. Pass and first failing are unchanged in all 35 |
| 14 | consumers of the reason | `verdict.py` report text, `aggregate()` `failure_reasons` / `failure_reason_details` (report only), `g4_criteria_dump.py`, `D42_carry_fixes/rejudge_d10.py` (report). No pass/fail, status, futility or stop decision reads the reason |
| 15 | code position | `criteria.failure_reason` stays at line 1849 before and after 09. 09's constant and `reason_detail` change come after it (lines 1878+) |

D10 (check 5, `criteria.py`; verify_g4 identical):

| Tour | Pass | First failing | Id set | Reason (sub-label) before → after |
|---|---|---|---|---|
| s28145, s28146 | PASS → PASS | – | ∅ | – |
| s28147 | FAIL → FAIL | 5.1 ops-recorded | same (6 ids) | ROBOT_COLLISION (`robot_stand`) → same |
| s28148 | FAIL → FAIL | 5.1 ops-recorded | same (5 ids) | HANDOFF_FAILURE (`a7d_drop`) → same |
| s28149 | FAIL → FAIL | 5.1 ops-recorded | same (7 ids) | HANDOFF_FAILURE (`carry_drop`) → same |
| s28150 | FAIL → FAIL | 5.1 ops-recorded | same (5 ids) | HANDOFF_FAILURE (`a7d_drop`) → same |

All four D10 stops are registered handoff stops (`A7d: drop suspected`, `A2/I1 failed`), which 09 does not touch, so
D10 does not test part D itself. Part D is tested by the synthetic lists (11, 13) and by the patch's own tests.

### Property-style search (check 11)

Script: for each of 38 stop reasons × 2 `safe_stop` dict shapes × with/without "5.4 final-state" × extra failures (none;
each of the 39 non-consequence ids shared by both implementations; 180 random 2-4-id sets; 40 sets with a second,
non-stop "5.1 ops-recorded" failure). Each list is built twice: as `criteria` strings (the stop's own
`[5.1 ops-recorded] SAFE_STOP {...}`, `[5.4 ops-completed]`, `[5.4 safe-stop] safe_stop = {...}` as `tour_clean`
writes them) and as a `verify_g4.Fails` with the same ids. Stop reasons include the six registered ones, `jam_stop+R2`,
`jam_stop+R2+A7d: drop suspected`, `jam_stop+`, `jam_stop+jam_stop`, `+jam_stop`, `R2+jam_stop`,
`A7d: drop suspected+jam_stop`, `A2/I1 failed+jam_stop`, `jam_stop ` / ` jam_stop` / `jam_stop +R2` / `jam_stop\t+R2`
(whitespace), `JAM_STOP` / `Jam_stop` (case), `jam_stopper`, `jam`, `jam_stop2`, `jam_stop.*`, `jam.stop` (regex
metacharacters), `jam_stop\n`, `jam_stop\n+R2`, `jam_stop's`, `jam_stop "x"`, `jam_stop+it's "x"` (quote handling of
`_SAFE_STOP_REASON`), an injection-shaped `x', 'reason': 'jam_stop`, `""`, `unknown`, `something new`, `R2 `, `r2`.

Results (`FACT`):
- Changes of `criteria`'s reason, 01-08 → 09, by stop category: **jam** (first component exactly `jam_stop`): only
  `X → EXCESS_FORCE`, never when a §5.1 failure remains. **Unregistered**: only `X → OTHER`, where `X` is the reason of
  the first remaining failure. **Registered non-jam**: no change.
- Regex edge cases behave the same in both implementations. The head is the text before the first `+`, and it must
  match a registered rule in full and exactly. So `jam_stop+R2+...` counts as jam. Whitespace, case variants,
  `jam_stopper`, `jam`, `jam.stop`, `jam_stop.*`, `+jam_stop`, `R2+jam_stop` and a stop reason holding a newline are
  unregistered or non-jam on both sides. A stop starting with "jam" that is not exactly `jam_stop` gets `OTHER`, not
  `EXCESS_FORCE`. `seq_tour.py` writes only `jam_stop`, `R2` or `jam_stop+R2` (`"+".join(robot)` in that order),
  and G6's M6e matches the same head (`s == "jam_stop"`).
- Disagreements `criteria` vs `verify_g4` (reason or first failing): 380 before 09, 108 after. All of them, before and
  after, are F1. None was introduced by 09; 268 were removed (unregistered 196, jam 72).

## Findings

| # | Severity | Caused by 09? | Location | Finding and reproduction |
|---|---|---|---|---|
| F1 | Low | no (pre-existing in `verify_g4.py` since `g7-repro-guide`) | `tools/verify_g4.py` `REASON_ROWS` | "5.4 missed-detections" matches no row: `verify_g4` reports `UNMAPPED`, `criteria.FAILURE_REASON_TABLE` maps it to `OTHER` (`5\.4 (sequence\|missed-detections)`). Reproduction: a stopped clean tour with a registered non-jam stop (e.g. `A7d: drop suspected`) whose only remaining failure is "5.4 missed-detections": `criteria` OTHER, `verify_g4` UNMAPPED (108 of 38,844 lists after 09). By inspection, the same happens in an unstopped tour whose first failing id is "5.4 missed-detections". 09 removes this mismatch for jam and unregistered stops. `PROPOSAL`: add the id to `REASON_ROWS` (not a frozen file) in a separate reviewed change. The PREREG Appendix A table also omits "missed-detections" from its `OTHER` row, while `criteria.py` has it. |
| F2 | Low | no (pre-existing since 04/06; 09 changes the values, not whether they disagree) | `criteria._ops_recorded` vs `verify_g4.check_ops_recorded` | In a stopped clean tour with `ops_completed != safe_stop.op`, `criteria` adds a second "5.1 ops-recorded" failure ("ops_completed 9 != stopped op 10"). It is not a stop consequence, so it stays first in `rest` → OTHER. `verify_g4` does not run this check for clean tours, so its `rest` has no 5.1 id. Reproduction: D10 s28148 with `ops_completed` 9. With `safe_stop.reason` `jam_stop`: after 09, criteria OTHER vs verify EXCESS_FORCE (before 09: OTHER vs HANDOFF_FAILURE). With `A7d: drop suspected`: OTHER vs HANDOFF_FAILURE, before and after. With "something new": disagreed before 09, agrees after. Pass and first failing agree in all cases. None of the four D10 stops has this mismatch (`ops_completed == safe_stop.op`). `INFERENCE`: `--compare` would report a reason DISAGREE for such a record. |
| F3 | Info | no | `verify_g4` vs `criteria` fault checks | A synthetic TF2 record (s28148 + `fault {"id": "TF2", "op": 10}`) with an unregistered stop reason: first failing `5.5 fault-definition` (criteria) vs `5.1 ops-recorded` (verify_g4). Identical before and after 09; not a reason-mapping matter. |
| F4 | Nit | yes (wording) | PREREG Appendix A, second table header | "`jam_stop` also otherwise, part D" leaves out the §5.1 exception, which the paragraph above it does state. Optional: "`jam_stop` also when other failures remain, unless a 5.1 one does (part D)". |
| F5 | Info | yes (wording) | `criteria.py` comment / proposal 9.1 "G6 M6e; G6 also puts its record-level rules M1-M4 first" | G4's exception covers any remaining §5.1 failure (e.g. "5.1 magnets", a second "5.1 ops-recorded"), which is broader than G6's record-level rules. The ten G6 cases agree, but this reviewer did not compare G4 and G6 beyond them. The text should not be read as full G4/G6 equivalence. |
| F6 | Info | no | G6 `g4_reason_mode.CRITERIA_LINE_AFTER_P202_2` (`7fdc198`: `1802: 1843`) | On the 01-08 tree, `criteria.failure_reason` is at line 1849, the same before and after 09 (09 adds no line above it, as APPLY_ORDER note 5 says). The 1843 → 1849 offset comes from 05/07, not from 09. It belongs to the G6 follow-up: derive the map again on the final freeze tree. |

Docs against code (check 3 of the task) (`FACT`): the PREREG §7.1 sentence, the Appendix A **Part D** paragraph, the
DECISION_LOG-style bullet, the `criteria.py` comment above `STOP_RULES_NAMED_FIRST` and the `verify_g4.py` comment
describe the code exactly. "Unless another 5.1 failure remains" matches `first_failing_criterion(rest)`'s section ≠
"5.1" because §5.1 ranks first in `FAILURE_REASON_SECTIONS`. "An unregistered stop keeps OTHER even when other failures
remain" matches `use = failures` (`criteria`) and `return None` (`verify_g4`). The only exceptions are the wording
points F4 and F5. The two implementations are written independently but compute the same function on every list
tried. `criteria` uses regex row lookup plus an exact `head in STOP_RULES_NAMED_FIRST`; `verify_g4` uses its own
`STOP_REASON_ROWS` and `rest[0].startswith("5.1 ")`.

Structural argument (`INFERENCE`, consistent with every check above): 09 does not touch `first_failing_criterion`,
`evaluate_record`, `tour_clean`, `fault_criteria`, the failure lists, or `verify_g4`'s `judge_record` / `_result`
pass and first fields. Both stop rules are gated on a clean tour: in `criteria`, a plain `[5.4 safe-stop]` failure,
which fault tours never carry, since TF1 rewrites it to `[5.5 S6 / 5.4 ...]`; in `verify_g4`, `kind == "clean"`. So
09 cannot change pass/fail, the first failing criterion, the criterion-id set or any fault-tour outcome.

## What a recorded approval line should say (`PROPOSAL`, for the user)

> P-2xx: Review of patch 09 (G4 reason mapping part D, P-204 (3), RM-5) recorded: **APPROVE**
> (`experiments/E9_scored_g4/patches/REVIEW_09_PART_D.md`, branch `g4-partd-review`). The condition of P-204 (3) is
> met: validated independently in a throwaway clone (main `3b9dfaf` + merge-plan 9.6 merges incl. `g4-postpilot-prep`
> `3c04385` + patches 01-08). D10: 6 of 6 records unchanged in pass/fail, first failing criterion, criterion-id set
> and reason. `verify_g4 --compare` 6 of 6. 38,844 synthetic stopped-tour failure lists: first failing criterion never
> changes, no new criteria/verify_g4 disagreement, and only `jam_stop` and unregistered stops change reason. Fault tours
> unchanged. Tests: `test_g4_criteria.py` 366 passed, `test_verify_g4.py` + `test_verify_g3.py` 85 passed. 09
> (SHA-256 `7423d6aa…`) is removed from `AWAITING_REVIEW_REAL` in `tools/apply_freeze_patches.sh` in the same
> reviewed commit and stays in the series. The non-blocking findings are handled separately: F1 (`verify_g4`
> REASON_ROWS lacks "5.4 missed-detections") and F2 (`verify_g4` does not check `ops_completed != safe_stop.op` in
> clean tours) predate 09. F4/F5 are optional wording changes and would need a new SHA-256 and re-check if made.

This review changes neither the patch nor `AWAITING_REVIEW_REAL`; recording it is the user's step.
