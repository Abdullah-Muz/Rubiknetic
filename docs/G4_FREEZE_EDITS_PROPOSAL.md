# G4 freeze-time edits: options as exact diffs (2026-12-19)

**Status: `PROPOSAL`. Nothing here is applied or decided.** Every freeze-time edit listed in
`docs/G4_SCORED_RUN_READINESS.md` ("Decisions or freeze-time edits": G2, G5, G6, G7, G8; the tool questions under
"Tooling ready": `--skeleton` as the registered input, `G4_FREEZE_COMMIT`, `scored_logs/`, acknowledged seed-search
entries, the 5 % skip rule with 30 trials) and every "at G4 freeze" row of `docs/DECISION_REGISTER_2026-12-19.md`
(R-29..R-38) is given here with its options, the exact unified diff of each option, what the option changes in
behaviour, which tests would change, and a recommendation. Written on branch `g4-postpilot-prep` while PR2 ran from the
main tree. Labels as `CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. **U** = user, **A** = assistant.

**What was done (`FACT`).** Files were read with `git show` from `g4-freeze-prep` `0f0258a` (the versions to be
frozen), `g4-launcher-fix` `2a7e8ae` (runbook; its step-10/14 text is newer there and that branch merges first, POST_PR2
merge plan §7) and `g4-postpilot-prep` `21fde25` (`run_scored.sh`, `seed_search.py`, `fill_scored_trials.py`). Diffs were
written in a throwaway sparse clone in the session scratchpad (never in a worktree), each checked with
`git apply --check` on its base in a second clone with `core.autocrlf=false` (results: section 4), then both clones were
deleted. No frozen file was edited anywhere; no diff was applied to any branch; no MuJoCo model was built or simulated.
The only data read were committed compiled plan JSON files (`D28_g4_planner/results/compiled/pilot_d10/` and
`pilot_r2/`, 18 plans; not the sealed `pilot_r2/run` or `pilot_r2/logs`) for the G2 finding below; code checks were
`py_compile` / `ast.parse`, `bash -n` and a small JSON-only script calling the patched functions on those plans.
**No pytest was run** on any patched tree; the test lists below are from reading the tests (`git grep`), so a test
that also breaks and is not named is possible (`ASSUMPTION`: the named tests are the ones that assert the changed
text or constants).

**Where the diffs are.** Appendix A holds one fenced diff per option, each preceded by a line
`<!-- patch: NAME base: REF -->`. To extract one exactly (checked byte-identical, section 4):

```bash
awk -v n="E1C_plan_checks_freeze_step.patch" '$0 ~ "^<!-- patch: " n " " {f=1; next}
  f && /^````diff$/ {g=1; next}  g && /^````$/ {exit}  g' docs/G4_FREEZE_EDITS_PROPOSAL.md > /tmp/E1C.patch
git apply --check /tmp/E1C.patch     # on the base named in the marker
```

Appendix B is the recommended set as one patch against `0f0258a` (section 3). Appendix C is the test change that
goes with it (R33A's test rewritten, a new R33A test, G6 tests for `check_plans.py`), one patch against `0f0258a`
with Appendix B applied; B then C was run through the G4 test files in a throwaway clone (section 4.1).

---

## 1. Summary

`git apply --check`: every option diff applies cleanly to its base (30/30); the combined recommended patch applies
cleanly to `0f0258a`. "No diff" = the option changes no file at the freeze.

| Id | Edit | Options (diff) | Recommendation | Files | Tests that change |
|---|---|---|---|---|---|
| E1 | G2 / R-28: scored plan checks of §3.3 (2) and the `AuditedSim` test (§7.7) | A run-time check in `run.py load_trials` (E1A); B strike the claim, waive both (E1B); C check at the freeze step in `check_plans.py` G6, waive `AuditedSim` (E1C) | **C** (with R-30 A) | A: run.py, PREREG; B: PREREG; C: check_plans.py, PREREG | A: `tests/test_scored_g4_runner.py` OPS fixture (`:32`) and every scored-mode test using it, plus new tests; B: none; C: new G6 tests (none exist for `check_plans.py` on this base; written as `tests/test_g4_check_plans.py`, Appendix C) |
| E2 | G5 / R-31 (O-5): compute-cap accounting, `D10_COMPUTE_H` | A D10 + scored only, 8.95 (E2A); B every G4 run (E2B); C elapsed 7-day limit (E2C) | **A** | run.py, PREREG | A: none; B: `test_compute_line` (`:1436-1443`, text); C: `test_compute_line` (`COMPUTE_CAP_H == 120.0`) + new elapsed tests |
| E3 | G6: selfcheck defaults still D10 | A export PR2/s28151 defaults in `freeze_tests.sh`, `freeze_groups.py` (E3A); B pass the env vars by hand (no diff) | **B now; A once the P-200 (3) key is read** | tools (not frozen) | none (no test asserts these defaults) |
| E4 | G7: allowed-set tag of the scored compile | A `k8-x568-sg10` (E4A); B `k8-x568` + `--allowed-tag` on every gate run (E4B) | **A** | runbook (launcher-fix) | none |
| E5 | G8: stale `min_free_mem_gb` comment | A text to P-200 (2) (E5A); value change only if PR2 gives > 2.0 (no diff possible before PR2's value) | **A** | scored_list.py | A: none; value change: `tests/test_g4_scored_list.py:330` |
| E6 | `--skeleton` JSON as the registered seed-list input | A register the printed skeleton (E6A); B a committed, frozen `scored_seed_list.json` (E6B) | **A** | A: PREREG; B: run.py, PREREG | A: none; B: `tests/test_scored_g4_runner.py:518` (exact `WRITTEN_AT_FREEZE` tuple) |
| E7 | `G4_FREEZE_COMMIT` operator input | A launcher + input, runbook step 14 (E7A) and PREREG §7.3 (E78A); B bare command, hand zero-diff (E78B) | **A** | runbook (launcher-fix), PREREG | none (`test_run_scored.py` already covers the input) |
| E8 | log folder `scored_logs/` | A `scored_logs/start<k>.log` committed with the records (E78A); B `scored_run_log.txt` (E78B) | **A** (goes with E7 A) | PREREG | none |
| E9 | acknowledged seed-search entries | A pre-acknowledge D35 `gate_cost.json` (+ ack file) (E9A); B built-in list only, hand reading (E9B) | **A** | PREREG, new `seed_search_ack.json` | none |
| E10 | 5 % skip rule with 30 trials | A keep, state "at most one skip" (E10A); B raise to 7 % = two skips (E10B) | **A** | A: PREREG; B: scored_list.py, criteria.py, PREREG | A: none; B: `test_g4_scored_list.py:129` (`== 0.05`; `test_g4_verdict.py:53` uses its own test rules) |
| R-29 | O-3 `A7d_c2c` required in scored records | A confirm (E text, R29A); B drop (criteria.py, R29B) | **A** | A: PREREG; B: criteria.py, PREREG | A: none; B: `tests/test_g4_criteria.py:1937-1940` |
| R-30 | O-4 independent continuity gate | A freeze step, `check_plans.py` frozen (R30A); B A + start-time check in `run.py` (R30B); C compiler only, disclosed (R30C) | **A** | A: run.py `FROZEN_PATHS`, PREREG; B: + run.py code; C: PREREG | A: frozen-path coverage tests may need the two files (`INFERENCE`); B: + start tests that write synthetic plans; C: none |
| R-31 | = E2 | | | | |
| R-32 | F1: list every frozen-path commit `2276c24..FREEZE` | adopt (R32A) / not (R32B) | **adopt** | PREREG | none |
| R-33 | F2: stopped INCOMPLETE with no failed record | 1 NOT PASSED, final (verdict.py, R33A); 2 stays INCOMPLETE, never with a pass rate (R33B) | **1** | 1: verdict.py, PREREG; 2: PREREG | 1: `test_g4_verdict.py:286-298` (`test_run_stopped_never_changes_a_status...`) + a new test (both in Appendix C); 2: none |
| R-34 | F3: verdict of record = first run after the stop | adopt (R34A) / not (no diff) | **adopt** | PREREG | none |
| R-35 | retry budget for full solves (G6 Q-11) | change after sign-off / G6-own check | no diff at the G4 freeze (both act after sign-off, on G6 files) | – | – |
| R-36 | seed-guard path for registered G6 blocks | `runner_seeds` / edit `SEEDS_OK` | no diff at the G4 freeze (`SEEDS_OK` is in `seq_tour.py`, a controller path: editing it voids PR2) | – | – |
| R-37 | D45 stage-0 extras | approve if needed / no | no diff at the G4 freeze (controller-path changes, only after stage 0) | – | – |
| R-38 | D-3 hold: c1 only | keep c1 + disclose (R38A) / add straddle tours (no G4-freeze diff; new authorisation and seeds) | **keep c1** | PREREG §12 | none |

---

## 2. Edits, options and findings

Line numbers are at `0f0258a` unless another commit is named.

### E1 (G2, R-28): scored plan checks and the `AuditedSim` test

**Now (`FACT`).** `PREREG_REV3_CANDIDATE.md:620-629` (§3.3 (2)) says scored-mode `load_trials` checks "each op's
recorded clearance (`chosen.clear_m`, per class) against `compile.py`'s 15 mm transit / 10 mm carry thresholds" and each
op's edge against the allowed set; `:1689-1690` (§10 item 3) lists it as open; `run.py:306-398` has no such check. §7.7
(`:1339-1343`) claims an `AuditedSim` test that does not exist.

**Finding (`FACT`, committed plans read 2026-12-19 with a JSON-only script).** The claim as written does not match the
compiler. The transit criterion in `compile.py` is `score_m >= transit.MIN_CLEAR` (`compile.py:348`, `:544`), with
per-class thresholds `min(MIN_CLEAR, baseline)` (`:278`); `chosen.clear_m` at A receives and turns is 10.9-14.7 mm in
**every** D10 and PR2 plan (A's holding baseline), so a literal "`clear_m` >= 15 mm" check would refuse all 18
committed plans. Carries use `clear_m >= tour_plan.CARRY_MIN_CLEAR` = 10 mm (`compile.py:159`), which all pass. A check
written on the compiler's real quantities (carry `clear_m` >= 10 mm, transit `score_m` >= 15 mm, B receive `ok`, no
step on an excluded edge) passes all 12 PR2 plans and flags only the rank-8 steps of two D10 plans (528146 steps 4, 12;
528147 step 4; compiled before G-1 c, `meta.allowed = k8-x56`). `INFERENCE`: such a check re-reads values the compiler
recorded; it is an integrity check of the plan files, not an independent geometry check. The independent re-check of
the plans is `plan_provenance.py` (recompile, byte identity).

**Options.**
- **A (E1A):** `run.scored_plan_problems` with copied constants (`PLAN_CARRY_MIN_CLEAR_M`, `PLAN_TRANSIT_MIN_CLEAR_M`,
  `PLAN_EXCLUDED_EDGES` = greedy ranks 5, 6, 8 of `coverage_coax_L6.json`), called from `load_trials` in scored mode
  only; every scored start (and `--dry-run`) refuses a failing plan; §3.3 (2) text rewritten to the real rule. Behaviour:
  a new start-time refusal; smoke lists unaffected. Tests: the `OPS` fixture of `tests/test_scored_g4_runner.py:32`
  (`{"op": "carry"}`, `{"op": "b_receive"}` with no `plan`) would fail every scored-mode test that loads it, so the
  fixture needs recorded values; new tests for the copies (against `tour_plan.py:40`, `transit.py:37` and the coverage
  file) and for each refusal. All in frozen files: a runner change after PR2 (needs O-9 A).
- **B (E1B):** strike the claim from §3.3 (2) and §10 item 3 and disclose the missing `AuditedSim` test in §7.7.
  Behaviour: none (text). Tests: none.
- **C (E1C):** add gate G6 (same rule as A, constants copied) to `pilot_r2/check_plans.py`, which already has the
  excluded-edge gate G3; §3.3 (2) says the checks run at the freeze step (with R-30 A); `AuditedSim` waived and
  disclosed as in B. Behaviour: a freeze-step refusal, no runner change. Tests: none existing; G6 tests should be added
  with it. `FACT` (scratch run): the patched `check_plans.check_plan` gives PASS for all 12 PR2 plans (G1-G6).

**Recommendation: C**, together with R-30 A (one gate, one freeze-step report, no frozen runner change after PR2).
The `AuditedSim` test: waive and disclose (E1B/E1C text); writing it means a scored-worker test in frozen test files.

### E2 (G5, R-31 = O-5): compute cap

**Now (`FACT`).** `run.py:221` `COMPUTE_CAP_H = 120.0`; `:223` `D10_COMPUTE_H = None` (counted as 0, said in the line,
`:1016-1030`); PREREG §6 `:1061-1070` leaves the accounting open; D10 used 8.95 h wall (`d10_pilot_final.md` section c,
as cited there).
- **A (E2A):** `D10_COMPUTE_H = 8.95`; §6 states that only D10 + the scored run count, others reported, plus the
  elapsed time reported only. Behaviour: the line starts at 8.95 h instead of 0 (`FACT`: it prints "D10 pilot 8.9 h"
  because `f"{8.95:.1f}"` rounds the binary value down; cosmetic). Tests: none change (`test_compute_line` passes values
  explicitly; `test_scored_start_logs_compute_against_the_cap` monkeypatches the constant).
- **B (E2B):** as A plus `OTHER_G4_COMPUTE_H` (PR2, D41, D46, P-194, D-3, D45; placeholders 0.0 to be filled with each
  report's wall time at the freeze) added to the line. Behaviour: `INFERENCE` (O-5 brief) the run starts with 70-85 h
  used and the trigger likely fires mid-run. Tests: `test_compute_line` text assertion (`:1441`).
- **C (E2C):** `ELAPSED_CAP_H = 168` and `elapsed_line` (wall clock from the first STARTS line, logged with the compute
  line); `COMPUTE_CAP_H = inf` (compute line reported only). Behaviour: waits and interruptions now count. Tests:
  `test_compute_line` (`assert R.COMPUTE_CAP_H == 120.0`) and new elapsed tests; `run.py` docstring `:50-53` would need
  the same change (not in the diff).

**Recommendation: A** (matches P-187 #18 a's wording; one constant).

### E3 (G6): selfcheck defaults

**Now (`FACT`).** `tools/freeze_groups.py:54`, `:60`, `:136` and `tools/freeze_tests.sh:12`, `:61` default to
`D10/s28145` in the D10 results; the frozen test `tests/test_g4_selfcheck.py:427` has the same default. P-200 (3) names
the lowest-seed PR2 trial with a LEDGER line (expected `PR2/s28151`, not read).
- **A (E3A):** `freeze_tests.sh` **exports** the PR2 defaults when unset (so the frozen test receives them; changing
  only `freeze_groups.py` would make the precondition check and the test look at different records) and
  `freeze_groups.py` uses the same constants. Behaviour: the freeze run re-runs the PR2 record without env vars.
- **B (no diff):** pass `G4_SELFCHECK_RESULTS` / `G4_SELFCHECK_KEY` on the command line (readiness step 7.3).

**Recommendation: B until the key is read from `LEDGER.txt` after PR2; then A** with the key read (the diff carries a
FILL to confirm `s28151`). Not frozen files; no test asserts the defaults (`git grep`).

### E4 (G7): allowed-set tag

**Now (`FACT`, `2a7e8ae`).** Runbook `:495-496` compiles with `--allowed-tag k8-x568`; `:431`, `:499-502` and
`check_plans.py:141` use `k8-x568-sg10`.
- **A (E4A):** runbook step 10 uses `k8-x568-sg10` (and the summary file name); decided note. Behaviour: the scored
  plans carry the same tag as D-3 and PR2; `check_plans.py`'s default and the filler's one-tag R10 check agree.
- **B (E4B):** keep `k8-x568`; every gate run passes `--allowed-tag k8-x568`.

**Recommendation: A.** The tag is a free string recorded in each plan (`scored_list.py:137`); A avoids an override.

### E5 (G8): stale comment

**Now (`FACT`).** `scored_list.py:62-65` and `:511-512` say the re-derivation is "open (P-199)". **A (E5A):** text to
P-200 (2). If PR2's rule value exceeds 2.0, a one-line value change plus `tests/test_g4_scored_list.py:330` follows with
its DECISION_LOG row (no diff now: the value is unknown until PR2 ends). **Recommendation: A.**

### E6: the `--skeleton` JSON as the registered seed-list input

**Now (`FACT`).** `fill_scored_trials.py --seed-list` (this branch, `095256a`) requires the file to equal
`scored_list.skeleton()` field by field; the candidate does not say what the "registered seed list" is.
- **A (E6A):** §3.4 states that the input is the skeleton printed at the compile commit (a pure function of frozen
  constants), kept in the freeze log with its SHA-256. Behaviour: none in code.
- **B (E6B):** commit it as `scored_seed_list.json`, a frozen path written at the freeze (`FROZEN_PATHS`,
  `WRITTEN_AT_FREEZE`). Behaviour: a scored start also refuses without that file. Tests:
  `tests/test_scored_g4_runner.py:518` asserts the exact one-element `WRITTEN_AT_FREEZE`.

**Recommendation: A** (B adds a file whose content the frozen `scored_list.py` already fixes).

### E7 / E8: `G4_FREEZE_COMMIT` and `scored_logs/`

**Now (`FACT`).** `run_scored.sh` (this branch, `1cc966b`) needs `G4_FREEZE_COMMIT` and logs to
`scored_logs/start<k>.log`; runbook step 14 (`2a7e8ae:566-578`) still shows the bare command and
`scored_run_log.txt`.
- **A (E7A runbook + E78A PREREG §7.3):** starts only through the launcher with `G4_FREEZE_COMMIT` = the freeze commit
  of the freeze row; logs in `scored_logs/`, committed with the records. Behaviour: the launcher's refusals (frozen-path
  zero-diff against that commit, memory gate, one job, TTY) apply to every start.
- **B (E78B):** the bare command, one appended `scored_run_log.txt`, zero-diff checked by hand.

**Recommendation: A** for both (E7 and E8 are one choice in practice). Tests: none change.

### E9: acknowledged seed-search entries

**Now (`FACT`).** `seed_search.py` built-in acknowledged list: `coverage_x56_533000.json`, `tests/test_g4_criteria.py`
(`seed_search.py:72-79`); §3.1 cites the planner-only `D35_stand_gate/results/gate_cost.json` on draws 533000-533999
(`INFERENCE`, readiness: it may report as STRONG). The search was **not** run here (running it on the real block is
U's act).
- **A (E9A):** acknowledge `gate_cost.json` in advance, before the search runs (new `seed_search_ack.json` + §3.4 text).
- **B (E9B):** built-in list only; any other STRONG hit read by hand, FAIL stands beside the hand reading, U decides.

**Recommendation: A**: the entry is named from the candidate's own text before any search output is seen, which is
the stronger order; any other STRONG hit still fails.

### E10: the 5 % skip rule with 30 trials

**Now (`FACT`).** `scored_list.py:364-370`: fraction = D6-counted skips / (trials + skipped draws); with 30 trials one
skip (1/31 = 3.2 %) passes and two (2/32 = 6.25 %) stop the freeze. `criteria.py:139` has its own copy of the 5 %.
- **A (E10A):** keep; §3.3 (4) states "at most one skipped draw".
- **B (E10B):** raise both constants to 7 % (two skips allowed, three stop); amends P-183 D6 (a DECISION_LOG row).
  Tests: `tests/test_g4_scored_list.py:129` (`== 0.05`); `tests/test_g4_verdict.py:53` sets its own test rules and
  is unaffected.

**Recommendation: A** (a decided rule; changing it before the compile is allowed but has no evidence behind it:
`INFERENCE`, planner-only coverage 1000/1000 predicts few skips).

### R-29 (O-3): `A7d_c2c` required in scored records

**Now (`FACT`).** `criteria.py:550-553` fails a scored record without `online_rules["A7d_c2c"]`. **A (R29A):** confirm in
§5.1 and drop it from §9.2. **B (R29B):** remove the requirement (a scored record without the key is judged without the
C2c checks). Tests for B: `tests/test_g4_criteria.py:1937-1940`. **Recommendation: A** (no code change; closes the only
path by which a record from another detector would not fail).

### R-30 (O-4): independent continuity gate

**Now (`FACT`).** `check_plans.py` G1-G5 gated PR2's plans only; PREREG `:635-636` leaves scored plans open.
- **A (R30A):** run `check_plans.py` (defaults) on every hashed scored plan and compiled skipped draw after the compile
  and at the freeze; it and `make_trials.py` (which it imports) become frozen paths. Tests: `INFERENCE` the frozen-path
  coverage tests (`test_frozen_paths_cover_*`) may then scan them; both import only `run` and stdlib.
- **B (R30B):** A plus `run.plan_gate_problems` at every scored start (loads `check_plans.py` from source; tag
  `k8-x568-sg10` hard-coded, so it follows E4; `coverage_coax_L6.json` becomes frozen). `FACT` (scratch run): no
  problems on the 12 PR2 plans; on D10 plans it reports G2 (tag, no gate) and, for 528146, G3 rank 8 and the G4 wrap
  mismatch at op 28 (the D40 defect). Tests: start tests that write synthetic plans would need complete plans.
- **C (R30C):** compiler only; disclosed.

**Recommendation: A** (with E1 C: the same tool, one report).

### R-32 (F1), R-33 (F2), R-34 (F3)

- **R-32 adopt (R32A):** the §0.12 `PROPOSAL` paragraph becomes the rule, with a new hand FILL
  (`post_pilot_commits`; `fill_rev3_pilot.py` never touches FILL markers, and its test counts only the
  `field_presence` / `post_pilot_changes` markers, so no test changes). **Not (R32B):** the paragraph is removed.
  **Recommendation: adopt.**
- **R-33 option 1 (R33A):** `verdict.py`: a scored INCOMPLETE with no failed record becomes NOT PASSED when
  `--run-stopped compute_cap|abandoned` is given (`stopped_incomplete`), final if nothing else is pending; §5.6 text.
  Tests: `tests/test_g4_verdict.py:286-298` asserts the opposite and must change; a new test for the new case.
  **Option 2 (R33B):** text only (INCOMPLETE, never with a pass rate). **Recommendation: option 1** (register's
  recommendation; a stopped run then always has a final verdict).
- **R-34 adopt (R34A):** first verdict run after the stop with no pending input is of record; every `verdict_runs/`
  file listed; disagreeing runs with the same inputs make the result INVALID pending review. **Recommendation: adopt.**

### R-35, R-36, R-37: no G4 freeze-time diff

- R-35 (retry budget for full solves): both options act after G4 sign-off on `seq_tour.py` / `criteria.py` together or
  on G6-own code; nothing to change in the G4 freeze commit.
- R-36 (seed guard for registered G6 blocks): `SEEDS_OK` is in `experiments/D28_g4_planner/seq_tour.py` (`FACT`,
  `fault_smoke_d3/make_trials.py:71-75` reads it from there), a controller path: an edit before the scored run voids PR2
  (P-199 (2)). The `runner_seeds` option needs no frozen edit. Decide at sign-off.
- R-37 (D45 extras): controller-path changes, only if D45 stage 0 shows the need; nothing for the freeze.

### R-38: D-3 hold

**Keep c1 (R38A):** §12 item 17 discloses that the straddle fault path was not run at the frozen code before the
scored run. **Add straddle:** a new authorisation with new seeds (U's choice) and a change to
`fault_smoke_d3/make_trials.py` (`HOLD`, `FAULT_BY_SEED`), not a G4 freeze-time edit; not drafted.
**Recommendation: keep c1** (O-8 (2) a).

---

## 3. Recommended set and how the diffs interact

Recommended, against `0f0258a`: E1C, E2A, E5A, E6A, E78A, E9A, E10A, R29A, R30A, R32A, R33A, R34A, R38A; against
`g4-launcher-fix` `2a7e8ae`: E4A then E7A (both apply in sequence). E3: B now, E3A after the key is read.

`FACT` (sequential `git apply` in the throwaway clone): in that order every diff applies except two that touch
adjacent lines of a diff applied before them: **R30A after R29A** (both edit the §9.2 open-items list) and **R34A
after R33A** (both edit the INCOMPLETE paragraph of §5.6). Each applies cleanly on its own. Appendix B is the whole
recommended `0f0258a` set as one patch, with those two hunks merged by hand (R29A's bullet kept, the continuity bullet
removed; R34A's sentence after R33A's); `git apply --check` on `0f0258a`: clean. After applying it the five changed
Python files parse and the patched `check_plans.check_plan` passes all 12 PR2 plans.

Other interactions: E1A and E1C are alternatives (both rewrite §3.3 (2)); R30B contains R30A; E2A/B/C are alternatives;
E78A/E78B are alternatives. E7A assumes `tools/run_logged.sh` and `run_scored.sh` are merged (launcher-fix, then this
branch).

## 4. Validation record (`FACT`, 2026-12-19)

- `git apply --check` of each option diff on its base, clone with `core.autocrlf=false`: 27 on `0f0258a`, 3 on
  `2a7e8ae` (E4A, E4B, E7A): **30/30 clean**. Appendix B on `0f0258a`: clean. Patches contain no CR characters.
- Code diffs: `python -m py_compile` of every changed `.py` after applying E1A, E1C, E2A, E2B, E2C, E3A, E5A, E6B,
  E10B, R29B, R30B, R33A: all compile; `bash -n tools/freeze_tests.sh` after E3A: OK.
- JSON-only functional checks (WSL venv, `-B`, no MuJoCo; `rubiknetic` from this worktree's `src` for
  `scramble_string`): E1A `scored_plan_problems` and E1C `check_plan` on the 18 committed plans (results in E1); E2B /
  E2C lines printed as expected (STOP-AND-REPORT at 169 h of 168 h); R30B `plan_gate_problems` (results in R-30).
- Extraction: every Appendix A block, extracted with the awk line above, is byte-identical to the validated patch
  (SHA-256 compared).
- Not done at `1508b6c`: pytest on any patched tree; a review of the diffs by a second reader. Both were done later:
  `docs/G4_FREEZE_EDITS_REVIEW_2026-12-19.md` (second reader; Appendix B applies, one predicted test failure) and
  section 4.1 (pytest with Appendices B and C).

### 4.1 Appendix B then C: pytest in a throwaway clone (`FACT`, 2026-12-19)

Run by the G4/G7 preparation session on branch `g4-postpilot-prep` while PR2 ran; no worktree file other than this
document was changed, no frozen file was edited in any worktree, no MuJoCo model was built (a pytest plugin replaced
every MuJoCo model-building entry point by a raising function, as `tools/freeze_groups.py collect` does: 0 attempts
in every run). Commands (Git Bash for git, WSL venv for Python; `S` = the session scratchpad):

```bash
git -c core.autocrlf=false clone -q --shared --no-checkout /c/dev/Rubiknetic $S/fz && cd $S/fz
git config core.autocrlf false && git checkout -q --detach 0f0258a
for n in REC_freeze_prep_recommended_set REC_tests_appendix_C; do      # extraction as in the header
  awk -v n="$n.patch" '$0 ~ "^<!-- patch: " n " " {f=1; next}
    f && /^````diff$/ {g=1; next}  g && /^````$/ {exit}  g' "$P" > $S/$n.patch; done   # P = this document
git apply --check $S/REC_freeze_prep_recommended_set.patch && git apply $S/REC_freeze_prep_recommended_set.patch
# (WSL, clone root; one pytest process per file)
OMP_NUM_THREADS=1 PYTHONPATH=$PWD/src python -B -m pytest -p blockmj -p no:cacheprovider -o addopts= -q -rf tests/test_g4_verdict.py
git apply --check $S/REC_tests_appendix_C.patch && git apply $S/REC_tests_appendix_C.patch
OMP_NUM_THREADS=1 PYTHONPATH=$PWD/src python -B -m pytest -p blockmj -p no:cacheprovider -o addopts= -q -rf tests/<file>.py
PYTHONPATH=$PWD/src python -B tools/freeze_groups.py list
```

| Step | Result | Exit |
|---|---|---|
| `git apply --check` / `git apply` Appendix B on `0f0258a` | clean; 5 files changed, `seed_search_ack.json` added | 0 |
| `tests/test_g4_verdict.py`, B only | 1 failed, 55 passed: `test_run_stopped_never_changes_a_status_or_makes_an_incomplete_run_final` (as the second reader found) | 1 |
| `git apply --check` / `git apply` Appendix C on B | clean; 4 files (1 new) | 0 |
| `tests/test_g4_verdict.py` | 57 passed | 0 |
| `tests/test_g4_scored_list.py` | 29 passed | 0 |
| `tests/test_scored_g4_runner.py` (includes the frozen-path closure scans, which now also scan `tests/test_g4_check_plans.py` and `check_plans.py` / `make_trials.py`) | 125 passed | 0 |
| `tests/test_g4_criteria.py` | 356 passed, 1 warning | 0 |
| `tests/test_g4_check_plans.py` (new) | 22 passed | 0 |
| `tools/freeze_groups.py list` | `tests/test_g4_check_plans.py` in REST (34 files); `unknown_env` {}; `partition_problems` [] | 0 |

The extracted patches are byte-identical to the ones validated (SHA-256 compared: B `82e77234…`, C `6dc1b96c…`). Peak
RSS of any test process 149 MB. The clone was deleted afterwards. Not run: the other freeze groups (G1, G2, G3, the
rest of REST, the real-simulation selfcheck), which need MuJoCo runs or the git-ignored inputs.

Findings while writing the tests:
- `FACT`: `check_plans.py main()` on the six D10 plans reports, besides G2 on all six and G3 on 528146 / 528147, the
  D40 wrap mismatch (G4) on **528149** (ops 13, 20) as well as 528146 (op 28), and a G5 continuity violation on
  528149 (carry at op 14, J3, 2π). Section R-30's sentence on R30B's D10 output names only 528146; `INFERENCE`: it
  is incomplete rather than wrong about R30B's function (not re-run here). No D10 plan fails G6.
- `FACT`: 30 of the 72 PR2 turn ops record no transit (`chosen` holds only `q_grasp`); G6 does not check them (no
  recorded clearance exists). A test pins this.
- `FACT`: under R33A a stopped INCOMPLETE run's report still prints the judged-trial summary (`blocks` n / pass and
  the Clopper-Pearson upper bound over the judged tours, e.g. 3 of 4 trials judged) and has no line naming the F2
  reason (the reason is in `stopped_incomplete` in the JSON; the missing trial is under "Problems"). The §5.6 text of
  Appendix B says "no pass rate is reported for it". `PROPOSAL` (not in Appendix C; U decides): either a two-line
  `report()` change in `verdict.py` (print the F2 line, suppress the clean-tour summary when `stopped_incomplete` is
  set) with a test, or reword §5.6 to "the judged-trial counts are reported for information; the result is NOT
  PASSED whatever they show". Appendix C's tests assert neither.
- `INFERENCE` (minor): `clearance_problems` accepts a boolean as a number (`isinstance(True, int)`); compiled plans
  never hold booleans in `clear_m` / `score_m`, so no test was written for it.


---

## Appendix A. Option diffs (exact; base in each marker)

### E1A_plan_checks_run_py

<!-- patch: E1A_plan_checks_run_py.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..ac68372 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -620,13 +620,16 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
 2. **All scored plans are planned and compiled before the freeze** (static kinematics only; no simulation of a scored
    plan before the scored run). Each compiled plan becomes a hashed artifact in the manifest with its seed, sequence,
    cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4). In scored mode
-   `load_trials` checks every hashed plan: each op's recorded clearance (`chosen.clear_m`, per class) against
-   `compile.py`'s 15 mm transit / 10 mm carry thresholds (§2), and each op's edge (`plan.from`/`plan.to`) against the
-   allowed set of §3.1; one check id per claim. `FACT` (printed from `seq_528146.json`, addendum R3-65): carry and
-   receive ops in the pilot plans carry `chosen.clear_m`, `per_class` / `per_class_min`, `from` and `to`; `b_receive`
-   ops have `plan.chosen` = None. Code: not written at PF `27a0f2d` (`run.py` `load_trials`; review 1 NB2 item 7;
-   §10 item 3); `FACT` (grep of `experiments/E9_scored_g4/*.py` at `aea37cc`: no `clear_m` reader) still not written
-   on `main`. **Continuity (P1, P-195):** each scored plan comes from the P1 compiler, for which a continuity
+   `load_trials` checks every hashed plan with the compiler's own acceptance rules on the recorded values
+   (`run.scored_plan_problems`, ⟦FILL: commit⟧): each carry's chosen branch `clear_m` >= 10 mm
+   (`tour_plan.CARRY_MIN_CLEAR`), each A receive's and turn's chosen transit `score_m` >= 15 mm (`transit.MIN_CLEAR`),
+   each B receive's line check `ok`, and no planned step (`steps[].edge`) on an excluded edge of §3.1 (greedy ranks 5,
+   6, 8); any failure refuses the start. `FACT` (committed plans, read 2026-12-19): `chosen.clear_m` is not the
+   compiler's transit criterion (it is below 15 mm wherever A's holding baseline is: 10.9-14.7 mm in every D10 and
+   PR2 plan), so the earlier wording "`chosen.clear_m` against 15 mm" would have refused all 18 committed plans; the
+   check above passes the 12 PR2 plans and flags only the rank-8 steps of two D10 plans (compiled before G-1 c).
+   It re-checks recorded values and the excluded edges; it is not an independent geometry check. **Continuity (P1,
+   P-195):** each scored plan comes from the P1 compiler, for which a continuity
    violation is a compile failure (§2); such a draw is a counted `compile_failure` skip (§3.3 (3), (6); `INFERENCE`
    from P-195's "a violation is a compile failure" and P-183 D6). No scored-list rule, `run.py` check or
    `plan_provenance.py` step re-checks continuity on the hashed plans, and R10's compile arguments do not record the
@@ -1683,8 +1686,9 @@ any round-2 record; §0.12, §0.17):**
    (`f693bb7`, `eeef734`: NR2, decided by P-192); runner side (NB2 items 2-6: `FROZEN_PATHS` and coverage roots, the
    opened-files test `tests/test_g4_opened_files.py`, `mem_wait` in scored mode, thread pins, the `-O` refusal, the
    STARTS hash chain).
-   **Open** (review 1 NB1, NB2): scored-mode plan checks, clearances and allowed edges (§3.3 (2); `FACT`: not found on
-   `main`); the `AuditedSim` test (§7.7; `FACT`: not found on `main`); the
+   **Done** (review 1 NB1, NB2 item 7): scored-mode plan checks, clearances and excluded edges (§3.3 (2);
+   `run.scored_plan_problems`, ⟦FILL: commit⟧). **Open** (review 1 NB2): the `AuditedSim` test (§7.7; `FACT`: not
+   found on `main`); the
    final frozen-path list at the freeze review; tests per §7.8 (D-5 a); review of everything merged since PF
    `27a0f2d`.
    **Done on branch `g4-freeze-prep` (`c5edce0`, not merged; scoring/report code and docstrings only, allowed under
diff --git a/experiments/E9_scored_g4/run.py b/experiments/E9_scored_g4/run.py
index 31f9ef8..9b6fe19 100644
--- a/experiments/E9_scored_g4/run.py
+++ b/experiments/E9_scored_g4/run.py
@@ -303,6 +303,50 @@ def config_problems(cfg: dict) -> list[str]:
     return probs
 
 
+# §3.3 (2) scored-mode plan checks (review 1 NB1/NB2 item 7; readiness gap G2 option A). They re-read the values the
+# compiler recorded in each hashed plan and apply the compiler's own acceptance rules: a carry's chosen branch needs
+# clear_m >= CARRY_MIN_CLEAR (D26 tour_plan.py), an A receive's or turn's chosen transit needs score_m >= MIN_CLEAR
+# (D26 transit.py; score_m, not clear_m: clear_m is below 15 mm wherever A's own holding baseline is, e.g. 10.9 mm in
+# every committed D10 and PR2 plan set), every B receive line check ok, and no planned step on an excluded edge
+# (greedy ranks 5, 6, 8 of D28 coverage_coax_L6.json). Copies, not imports: run.py loads no compiler module and
+# opens no extra data file; tests check the copies against the source constants and the coverage file.
+PLAN_CARRY_MIN_CLEAR_M = 0.010                       # copy of D26 tour_plan.CARRY_MIN_CLEAR
+PLAN_TRANSIT_MIN_CLEAR_M = 0.015                     # copy of D26 transit.MIN_CLEAR
+PLAN_EXCLUDED_EDGES = (                              # greedy ranks 5, 6, 8 (P-183 D1, P-184 (1), P-188 G-1 c; §3.1)
+    ("turn", "COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", "3"),
+    ("reorient", "A", "COAX-p97:n+y:y+z", "COAX-p97:n-x:y+y"),
+    ("reorient", "A", "COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z"),
+)
+
+
+def _num(v) -> bool:
+    return isinstance(v, (int, float)) and not isinstance(v, bool)
+
+
+def scored_plan_problems(plan: dict) -> list[str]:
+    """§3.3 (2): the scored-mode checks of one hashed plan (see the constants above); [] when it passes."""
+    probs = []
+    for i, o in enumerate(plan.get("ops") or []):
+        pl, kind = o.get("plan") or {}, o.get("op")
+        c = pl.get("chosen")
+        if kind == "carry":
+            v = (c or {}).get("clear_m")
+            if not _num(v) or v < PLAN_CARRY_MIN_CLEAR_M:
+                probs.append(f"op {i} carry: chosen clear_m {v!r} < {PLAN_CARRY_MIN_CLEAR_M} m (§3.3 (2))")
+        elif kind in ("a_receive", "turn") and isinstance(c, dict) and "score_m" in c:
+            if not _num(c["score_m"]) or c["score_m"] < PLAN_TRANSIT_MIN_CLEAR_M:
+                probs.append(f"op {i} {kind}: chosen score_m {c['score_m']!r} < {PLAN_TRANSIT_MIN_CLEAR_M} m (§3.3 (2))")
+        elif kind == "a_receive":
+            probs.append(f"op {i} a_receive: no chosen transit with score_m (§3.3 (2))")
+        elif kind == "b_receive" and pl.get("ok") is not True:
+            probs.append(f"op {i} b_receive: line check ok = {pl.get('ok')!r} (§3.3 (2))")
+    for i, s in enumerate(plan.get("steps") or []):
+        e = s.get("edge")
+        if e is not None and tuple(str(x) for x in e) in PLAN_EXCLUDED_EDGES:
+            probs.append(f"step {i}: excluded edge {list(e)} (§3.1)")
+    return probs
+
+
 def load_trials(src, plan_root: Path = REPO, check_scramble: bool = True) -> dict:
     """Reads and checks the input trial file (path or already-parsed dict). Returns the normalized document with each
     trial's plan SHA-256 added (`plan_sha256`) and `plan_hashes` {plan path: SHA-256}. Raises Refusal on any problem."""
@@ -384,6 +428,8 @@ def load_trials(src, plan_root: Path = REPO, check_scramble: bool = True) -> dic
             continue
         if meta.get("moves") != t["sequence"] or meta.get("seed") != t["draw_seed"]:
             probs.append(f"{tag}: plan meta (moves {meta.get('moves')!r}, seed {meta.get('seed')}) != trial")
+        if mode == "scored":                     # §3.3 (2): smoke lists (D10, PR2, D-3) are not re-judged here
+            probs += [f"{tag}: plan {t['plan']}: {p}" for p in scored_plan_problems(plan)]
         if t["fault"] in FAULT_OP_KIND and isinstance(t["fault_op"], int):
             fo = t["fault_op"]
             if not 0 <= fo < len(ops) or ops[fo].get("op") != FAULT_OP_KIND[t["fault"]]:
````

### E1B_strike_plan_checks

<!-- patch: E1B_strike_plan_checks.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..c742535 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -620,13 +620,13 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
 2. **All scored plans are planned and compiled before the freeze** (static kinematics only; no simulation of a scored
    plan before the scored run). Each compiled plan becomes a hashed artifact in the manifest with its seed, sequence,
    cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4). In scored mode
-   `load_trials` checks every hashed plan: each op's recorded clearance (`chosen.clear_m`, per class) against
-   `compile.py`'s 15 mm transit / 10 mm carry thresholds (§2), and each op's edge (`plan.from`/`plan.to`) against the
-   allowed set of §3.1; one check id per claim. `FACT` (printed from `seq_528146.json`, addendum R3-65): carry and
-   receive ops in the pilot plans carry `chosen.clear_m`, `per_class` / `per_class_min`, `from` and `to`; `b_receive`
-   ops have `plan.chosen` = None. Code: not written at PF `27a0f2d` (`run.py` `load_trials`; review 1 NB2 item 7;
-   §10 item 3); `FACT` (grep of `experiments/E9_scored_g4/*.py` at `aea37cc`: no `clear_m` reader) still not written
-   on `main`. **Continuity (P1, P-195):** each scored plan comes from the P1 compiler, for which a continuity
+   `load_trials` checks each plan's binding (meta moves and seed, fault op kind; §7.1); it does **not** re-check
+   clearances or edges (struck by ⟦FILL: DECISION_LOG row⟧; review 1 NB2 item 7 waived). Clearances and edges rest
+   on the frozen compiler (each plan byte-identical to its freeze-time recompile, below) and on the compile-time
+   rules recorded in each plan (§2, §3.1). `FACT` (committed plans, read 2026-12-19): the earlier wording ("each op's
+   `chosen.clear_m` against 15 mm transit / 10 mm carry") did not match the compiler, whose transit rule is on
+   `score_m`; `chosen.clear_m` is 10.9-14.7 mm at A receives and turns in every D10 and PR2 plan, so that check would
+   have refused all 18 committed plans. **Continuity (P1, P-195):** each scored plan comes from the P1 compiler, for which a continuity
    violation is a compile failure (§2); such a draw is a counted `compile_failure` skip (§3.3 (3), (6); `INFERENCE`
    from P-195's "a violation is a compile failure" and P-183 D6). No scored-list rule, `run.py` check or
    `plan_provenance.py` step re-checks continuity on the hashed plans, and R10's compile arguments do not record the
@@ -1336,11 +1336,10 @@ Every run is kept as `verdict_runs/VERDICT_<UTC %Y%m%dT%H%M%S.%fZ>.md/.json` in
   F1/F2/P1/P2/P4 (`04365de`, P-194) and after C2c (`3d5f039`, D46).
 
 ### 7.7 No hidden reset (evidence)
-- edit audit and model audit per record (§5.1); magnet step counting (§5.1); a test checks that the scored worker's
-  `arm.sim` is `AuditedSim` with `violations` and `numerical_failures` (`FACT`: both are read with `getattr(…, [])`,
-  `seq_tour.py:128, 164`, so a missing audit would silently read as "none"; the test is not in PF `27a0f2d`, review 1
-  NB2 item 8; `FACT`: no `AuditedSim` test of the scored worker found in `tests/` on `main` `aea37cc` by grep; still
-  open);
+- edit audit and model audit per record (§5.1); magnet step counting (§5.1). **Disclosed (waived,
+  ⟦FILL: DECISION_LOG row⟧; review 1 NB2 item 8):** no test checks that the scored worker's `arm.sim` is
+  `AuditedSim` with `violations` and `numerical_failures`; both are read with `getattr(…, [])` (`seq_tour.py:128,
+  164`), so a missing audit would read as "none";
 - `indep_check.py` re-run at the frozen code (`FACT`: d.ctrl hash identical on 193,262 steps and 7 online decisions
   equal, with every audit reader corrupted, at `2b07614`, at the P-184 code (`ec99c3d`) and at the merged P-185 code,
   whose clean ctrl hashes equal the P-184 clean run (`460cec1`)); under the zero-diff rule (§10 item 5, P-187 #14 a)
@@ -1683,8 +1682,8 @@ any round-2 record; §0.12, §0.17):**
    (`f693bb7`, `eeef734`: NR2, decided by P-192); runner side (NB2 items 2-6: `FROZEN_PATHS` and coverage roots, the
    opened-files test `tests/test_g4_opened_files.py`, `mem_wait` in scored mode, thread pins, the `-O` refusal, the
    STARTS hash chain).
-   **Open** (review 1 NB1, NB2): scored-mode plan checks, clearances and allowed edges (§3.3 (2); `FACT`: not found on
-   `main`); the `AuditedSim` test (§7.7; `FACT`: not found on `main`); the
+   **Waived** (review 1 NB1, NB2 items 7 and 8; ⟦FILL: DECISION_LOG row⟧): scored-mode plan checks of clearances
+   and edges (§3.3 (2)) and the `AuditedSim` test (§7.7), each with its disclosure there. **Open:** the
    final frozen-path list at the freeze review; tests per §7.8 (D-5 a); review of everything merged since PF
    `27a0f2d`.
    **Done on branch `g4-freeze-prep` (`c5edce0`, not merged; scoring/report code and docstrings only, allowed under
````

### E1C_plan_checks_freeze_step

<!-- patch: E1C_plan_checks_freeze_step.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..9bd4402 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -619,14 +619,17 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
    The start offset and misalignment come from `TR.start_draw(s_i)` as in the development tours.
 2. **All scored plans are planned and compiled before the freeze** (static kinematics only; no simulation of a scored
    plan before the scored run). Each compiled plan becomes a hashed artifact in the manifest with its seed, sequence,
-   cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4). In scored mode
-   `load_trials` checks every hashed plan: each op's recorded clearance (`chosen.clear_m`, per class) against
-   `compile.py`'s 15 mm transit / 10 mm carry thresholds (§2), and each op's edge (`plan.from`/`plan.to`) against the
-   allowed set of §3.1; one check id per claim. `FACT` (printed from `seq_528146.json`, addendum R3-65): carry and
-   receive ops in the pilot plans carry `chosen.clear_m`, `per_class` / `per_class_min`, `from` and `to`; `b_receive`
-   ops have `plan.chosen` = None. Code: not written at PF `27a0f2d` (`run.py` `load_trials`; review 1 NB2 item 7;
-   §10 item 3); `FACT` (grep of `experiments/E9_scored_g4/*.py` at `aea37cc`: no `clear_m` reader) still not written
-   on `main`. **Continuity (P1, P-195):** each scored plan comes from the P1 compiler, for which a continuity
+   cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4). **Plan checks
+   at the freeze step (⟦FILL: DECISION_LOG row⟧; with the continuity gate below):** `pilot_r2/check_plans.py` (a
+   frozen path) runs on every hashed scored plan and every compiled skipped draw, after the compile and again at the
+   freeze; gate G3 refuses a step on an excluded edge of §3.1 (greedy ranks 5, 6, 8) and gate G6 re-applies the
+   compiler's acceptance rules to the recorded values (carry `chosen.clear_m` >= 10 mm, A receive and turn transit
+   `chosen.score_m` >= 15 mm, B receive line check `ok`); its JSON report goes in the freeze log and any failure stops
+   the freeze. `run.py load_trials` does not repeat these checks at a start. `FACT` (committed plans, read
+   2026-12-19): the earlier wording ("each op's `chosen.clear_m` against 15 mm transit / 10 mm carry") did not match
+   the compiler, whose transit rule is on `score_m`; `chosen.clear_m` is 10.9-14.7 mm at A receives and turns in
+   every D10 and PR2 plan, so that check would have refused all 18 committed plans; G6 passes the 12 PR2 plans.
+   **Continuity (P1, P-195):** each scored plan comes from the P1 compiler, for which a continuity
    violation is a compile failure (§2); such a draw is a counted `compile_failure` skip (§3.3 (3), (6); `INFERENCE`
    from P-195's "a violation is a compile failure" and P-183 D6). No scored-list rule, `run.py` check or
    `plan_provenance.py` step re-checks continuity on the hashed plans, and R10's compile arguments do not record the
@@ -1336,11 +1339,10 @@ Every run is kept as `verdict_runs/VERDICT_<UTC %Y%m%dT%H%M%S.%fZ>.md/.json` in
   F1/F2/P1/P2/P4 (`04365de`, P-194) and after C2c (`3d5f039`, D46).
 
 ### 7.7 No hidden reset (evidence)
-- edit audit and model audit per record (§5.1); magnet step counting (§5.1); a test checks that the scored worker's
-  `arm.sim` is `AuditedSim` with `violations` and `numerical_failures` (`FACT`: both are read with `getattr(…, [])`,
-  `seq_tour.py:128, 164`, so a missing audit would silently read as "none"; the test is not in PF `27a0f2d`, review 1
-  NB2 item 8; `FACT`: no `AuditedSim` test of the scored worker found in `tests/` on `main` `aea37cc` by grep; still
-  open);
+- edit audit and model audit per record (§5.1); magnet step counting (§5.1). **Disclosed (waived,
+  ⟦FILL: DECISION_LOG row⟧; review 1 NB2 item 8):** no test checks that the scored worker's `arm.sim` is
+  `AuditedSim` with `violations` and `numerical_failures`; both are read with `getattr(…, [])` (`seq_tour.py:128,
+  164`), so a missing audit would read as "none";
 - `indep_check.py` re-run at the frozen code (`FACT`: d.ctrl hash identical on 193,262 steps and 7 online decisions
   equal, with every audit reader corrupted, at `2b07614`, at the P-184 code (`ec99c3d`) and at the merged P-185 code,
   whose clean ctrl hashes equal the P-184 clean run (`460cec1`)); under the zero-diff rule (§10 item 5, P-187 #14 a)
@@ -1683,8 +1685,9 @@ any round-2 record; §0.12, §0.17):**
    (`f693bb7`, `eeef734`: NR2, decided by P-192); runner side (NB2 items 2-6: `FROZEN_PATHS` and coverage roots, the
    opened-files test `tests/test_g4_opened_files.py`, `mem_wait` in scored mode, thread pins, the `-O` refusal, the
    STARTS hash chain).
-   **Open** (review 1 NB1, NB2): scored-mode plan checks, clearances and allowed edges (§3.3 (2); `FACT`: not found on
-   `main`); the `AuditedSim` test (§7.7; `FACT`: not found on `main`); the
+   **Moved to the freeze step** (review 1 NB1, NB2 item 7; ⟦FILL: DECISION_LOG row⟧): plan checks of clearances and
+   excluded edges, `check_plans.py` G3 and G6 (§3.3 (2)). **Waived** (NB2 item 8): the `AuditedSim` test, disclosed
+   in §7.7. **Open:** the
    final frozen-path list at the freeze review; tests per §7.8 (D-5 a); review of everything merged since PF
    `27a0f2d`.
    **Done on branch `g4-freeze-prep` (`c5edce0`, not merged; scoring/report code and docstrings only, allowed under
diff --git a/experiments/E9_scored_g4/pilot_r2/check_plans.py b/experiments/E9_scored_g4/pilot_r2/check_plans.py
index 7c85c4f..a31b17a 100644
--- a/experiments/E9_scored_g4/pilot_r2/check_plans.py
+++ b/experiments/E9_scored_g4/pilot_r2/check_plans.py
@@ -12,6 +12,10 @@ the gate does not run the code it checks). Per seed (draw = seed + 500000, plan
      qA_start and a carry's first waypoint must equal A's posture; an A receive's last transit waypoint must equal its
      q_app; after an A receive A is at q_grasp unwound to q_app (whole turns on J1/J3/J5/J7), after a carry at its last
      waypoint
+  G6 recorded clearances meet the compiler's acceptance rules (scored-list §3.3 (2); readiness gap G2 option C):
+     every carry's chosen clear_m >= 10 mm (D26 tour_plan.CARRY_MIN_CLEAR), every A receive's and turn's chosen
+     transit score_m >= 15 mm (D26 transit.MIN_CLEAR; score_m, not clear_m, is the transit criterion), every B
+     receive's line check ok (constants copied, not imported)
 Also reported (not gates): handoffs, A->B handoffs (b_receive), E_z A->B handoffs (b_receive whose A grasp is n+z, i.e.
 A approaching from above; checked against D40's recorded A approach axis on all 34 D10 A->B rows), carries, turns,
 the D28 wall model (375 s per handoff or reorient + 470 s per turn; select_dev.py).
@@ -43,6 +47,27 @@ COVERAGE = REPO / "experiments" / "D28_g4_planner" / "results" / "coverage_coax_
 D10_PLANS = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "pilot_d10"
 WRAP_JOINTS = (0, 2, 4, 6)
 WALL_HANDOFF_S, WALL_TURN_S = 375, 470
+CARRY_MIN_CLEAR_M, TRANSIT_MIN_CLEAR_M = 0.010, 0.015   # G6: copies of tour_plan.CARRY_MIN_CLEAR, transit.MIN_CLEAR
+
+
+def clearance_problems(ops) -> list:
+    """G6: ops whose recorded chosen values fail the compiler's acceptance rules (op index, kind, value)."""
+    bad = []
+    for i, o in enumerate(ops):
+        pl = o.get("plan") or {}
+        c = pl.get("chosen")
+        if o["op"] == "carry":
+            v = (c or {}).get("clear_m")
+            if not isinstance(v, (int, float)) or v < CARRY_MIN_CLEAR_M:
+                bad.append({"op": i, "kind": "carry", "clear_m": v})
+        elif o["op"] in ("a_receive", "turn") and isinstance(c, dict) and "score_m" in c:
+            if not isinstance(c["score_m"], (int, float)) or c["score_m"] < TRANSIT_MIN_CLEAR_M:
+                bad.append({"op": i, "kind": o["op"], "score_m": c["score_m"]})
+        elif o["op"] == "a_receive":
+            bad.append({"op": i, "kind": "a_receive", "score_m": None})
+        elif o["op"] == "b_receive" and pl.get("ok") is not True:
+            bad.append({"op": i, "kind": "b_receive", "ok": pl.get("ok")})
+    return bad
 
 
 def _edge_key(e) -> tuple:
@@ -123,7 +148,10 @@ def check_plan(p: dict, draw: int, qA0, a, excl: dict) -> dict:
         fails.append(f"G4 wrap mismatch at A receives: {mism}")
     if viol:
         fails.append(f"G5 continuity violations: {viol}")
-    ho = [o for o in ops if o["op"] in ("b_receive", "a_receive")]
+    clr = clearance_problems(ops)
+    if clr:
+        fails.append(f"G6 recorded clearances below the compiler's rules: {clr}")
+    ho =[o for o in ops if o["op"] in ("b_receive", "a_receive")]
     ab = [o for o in ops if o["op"] == "b_receive"]
     ez = [i for i, o in enumerate(ops) if o["op"] == "b_receive" and ":n+z:" in o.get("A_gid", "")]
     n_turn = sum(o["op"] == "turn" for o in ops)
````

### E2A_compute_d10_only

<!-- patch: E2A_compute_d10_only.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..047d152 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1058,16 +1058,16 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   `INFERENCE` (brief §1, updated for G-1 c): about 99 h modelled (D10 about 16.6 h; clean block about 62 h with rank 8
   excluded, about 58 h with it kept; faults about 14 h; re-runs about 6 h). The P-188 D-3 fault smoke tours (about 5-8
   h, §0.15), the scored compile, the freeze selfcheck and the D-5 slow tests are outside the cap (open-decisions brief
-  §4). `FACT`: D10 used 8.95 h wall. **Not decided:** whether the pre-freeze pilot of record (round 2, P-193 (e);
-  about 20-35 h, above), the D41 replays, the D46 checks, the P-194 regression and the D45 injection tests (if
-  approved; D45 `DESIGN.md` estimates 130 trials, about 42 h on a quiet host, `INFERENCE`) count against this cap
-  (§9.2). `FACT` (`run.py` `COMPUTE_CAP_H` = 120.0, `D10_COMPUTE_H` = None, `compute_line`; `b5f5058`): a scored start
-  logs "compute used" = `D10_COMPUTE_H` (None counts as 0, and the line says so) plus the summed `wall_s` of the run's
-  records over all starts (tours lost to an interruption and time between tours are not counted, so a lower bound)
-  against 120 h, at the start and after each record; above the cap the line reads STOP-AND-REPORT and the operator
-  stops the run; the runner does not stop itself. The pilot of record is not in the sum. `D10_COMPUTE_H` is to be set
-  at the freeze (8.95 h by `d10_pilot_final.md` section c, `FACT`); how the other runs above are counted is open
-  (§9.2 O-5).
+  §4). `FACT`: D10 used 8.95 h wall. **Decided (O-5 A, ⟦FILL: DECISION_LOG row⟧, as P-187 #18 a reads):** only the
+  D10 pilot and the scored run count against the cap; the pre-freeze pilot of record (round 2), the D41 replays, the
+  D46 checks, the P-194 regression, the D-3 smoke tours and the D45 injection tests (if approved) are reported with
+  their wall time but not counted. `run.py` `COMPUTE_CAP_H` = 120.0, `D10_COMPUTE_H` = 8.95 (⟦FILL: freeze
+  commit⟧), `compute_line`: a scored start logs "compute used" = `D10_COMPUTE_H` plus the summed `wall_s` of the
+  run's records over all starts (tours lost to an interruption and time between tours are not counted, so a lower
+  bound) against 120 h, at the start and after each record; above the cap the line reads STOP-AND-REPORT and the
+  operator stops the run; the runner does not stop itself. With the result, the report also gives the elapsed time
+  from the first STARTS line to the last record (reported only). Budget left for the scored run: about 111 h of
+  record wall time against about 82 h modelled (`INFERENCE`).
 
 **Zero-failure design:** PASS requires 0 failures in N_clean tours. With 0/N the one-sided 95 % upper bound on the
 per-tour failure rate is 1 − 0.05^(1/N) (rule of three: 3/N). Per-turn and per-handoff bounds would assume
diff --git a/experiments/E9_scored_g4/run.py b/experiments/E9_scored_g4/run.py
index 31f9ef8..1fac558 100644
--- a/experiments/E9_scored_g4/run.py
+++ b/experiments/E9_scored_g4/run.py
@@ -220,8 +220,9 @@ RUNNER_FAILURE_REASON = "OTHER"                      # P-187 #8 a: the reason th
 SCORED_WORKERS = 1                                   # P-187 #15 a (P-183 D11): scored tours run one at a time
 COMPUTE_CAP_H = 120.0                                # P-187 #18 a: about 5 machine-days for the D10 pilot plus scored G4
                                                      # incl. resumes; a stop-and-report trigger, not a target
-D10_COMPUTE_H = None                                 # the D10 pilot's compute (h; its records' wall_s summed), counted
-                                                     # toward COMPUTE_CAP_H; set at the freeze (None: counted as 0, said)
+D10_COMPUTE_H = 8.95                                 # the D10 pilot's compute (h; its records' wall_s summed), counted
+                                                     # toward COMPUTE_CAP_H (D36 d10_pilot_final.md section c; O-5 A,
+                                                     # ⟦FILL: DECISION_LOG row⟧: no other G4 run is counted)
 STOP_POINTS = ("after_array_tmp", "after_array_link", "after_tmp", "after_link", "after_ledger")
 
 
````

### E2B_compute_every_g4_run

<!-- patch: E2B_compute_every_g4_run.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..2cd8dd5 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1058,16 +1058,16 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   `INFERENCE` (brief §1, updated for G-1 c): about 99 h modelled (D10 about 16.6 h; clean block about 62 h with rank 8
   excluded, about 58 h with it kept; faults about 14 h; re-runs about 6 h). The P-188 D-3 fault smoke tours (about 5-8
   h, §0.15), the scored compile, the freeze selfcheck and the D-5 slow tests are outside the cap (open-decisions brief
-  §4). `FACT`: D10 used 8.95 h wall. **Not decided:** whether the pre-freeze pilot of record (round 2, P-193 (e);
-  about 20-35 h, above), the D41 replays, the D46 checks, the P-194 regression and the D45 injection tests (if
-  approved; D45 `DESIGN.md` estimates 130 trials, about 42 h on a quiet host, `INFERENCE`) count against this cap
-  (§9.2). `FACT` (`run.py` `COMPUTE_CAP_H` = 120.0, `D10_COMPUTE_H` = None, `compute_line`; `b5f5058`): a scored start
-  logs "compute used" = `D10_COMPUTE_H` (None counts as 0, and the line says so) plus the summed `wall_s` of the run's
-  records over all starts (tours lost to an interruption and time between tours are not counted, so a lower bound)
-  against 120 h, at the start and after each record; above the cap the line reads STOP-AND-REPORT and the operator
-  stops the run; the runner does not stop itself. The pilot of record is not in the sum. `D10_COMPUTE_H` is to be set
-  at the freeze (8.95 h by `d10_pilot_final.md` section c, `FACT`); how the other runs above are counted is open
-  (§9.2 O-5).
+  §4). `FACT`: D10 used 8.95 h wall. **Decided (O-5 B, ⟦FILL: DECISION_LOG row⟧):** every G4 machine run since D10
+  counts against the cap: the pre-freeze pilot of record (round 2), the D41 replays, the D46 checks, the P-194
+  regression, the D-3 smoke tours and the D45 injection tests (if run), each with its records' summed wall time from
+  its report (`run.py` `OTHER_G4_COMPUTE_H`, ⟦FILL: values and freeze commit⟧). `run.py` `COMPUTE_CAP_H` = 120.0,
+  `D10_COMPUTE_H` = 8.95, `compute_line`: a scored start logs "compute used" = `D10_COMPUTE_H` plus the other G4
+  runs plus the summed `wall_s` of the run's records over all starts (tours lost to an interruption and time between
+  tours are not counted, so a lower bound) against 120 h, at the start and after each record; above the cap the line
+  reads STOP-AND-REPORT and the operator stops the run; the runner does not stop itself. `INFERENCE` (open-items
+  brief O-5): the scored run would start with about 70-85 h used against about 82 h modelled, so the trigger is
+  likely to fire during the run.
 
 **Zero-failure design:** PASS requires 0 failures in N_clean tours. With 0/N the one-sided 95 % upper bound on the
 per-tour failure rate is 1 − 0.05^(1/N) (rule of three: 3/N). Per-turn and per-handoff bounds would assume
diff --git a/experiments/E9_scored_g4/run.py b/experiments/E9_scored_g4/run.py
index 31f9ef8..b05bf14 100644
--- a/experiments/E9_scored_g4/run.py
+++ b/experiments/E9_scored_g4/run.py
@@ -220,8 +220,16 @@ RUNNER_FAILURE_REASON = "OTHER"                      # P-187 #8 a: the reason th
 SCORED_WORKERS = 1                                   # P-187 #15 a (P-183 D11): scored tours run one at a time
 COMPUTE_CAP_H = 120.0                                # P-187 #18 a: about 5 machine-days for the D10 pilot plus scored G4
                                                      # incl. resumes; a stop-and-report trigger, not a target
-D10_COMPUTE_H = None                                 # the D10 pilot's compute (h; its records' wall_s summed), counted
-                                                     # toward COMPUTE_CAP_H; set at the freeze (None: counted as 0, said)
+D10_COMPUTE_H = 8.95                                 # the D10 pilot's compute (h; its records' wall_s summed), counted
+                                                     # toward COMPUTE_CAP_H (D36 d10_pilot_final.md section c)
+OTHER_G4_COMPUTE_H = {                               # O-5 B (⟦FILL: DECISION_LOG row⟧): every other G4 machine run
+    "PR2 pilot of record": 0.0,                      # since D10, counted toward COMPUTE_CAP_H; each value = the run's
+    "D41 replays": 0.0,                              # records' wall_s summed, from its report, written in the freeze
+    "D46 checks": 0.0,                               # commit (0.0 here are placeholders, not values)
+    "P-194 regression": 0.0,
+    "D-3 fault smoke": 0.0,
+    "D45 injection": 0.0,
+}
 STOP_POINTS = ("after_array_tmp", "after_array_link", "after_tmp", "after_link", "after_ledger")
 
 
@@ -1015,13 +1023,15 @@ def records_wall_s(out: Path, manifest: dict) -> tuple[float, int]:
 
 def compute_line(records_s: float, n_records: int, cap_h: float, d10_h: float | None) -> str:
     """P-187 #18 a: one COMPUTE line, or a STOP-AND-REPORT line once the compute used exceeds the cap. The compute used
-    is the D10 pilot's (D10_COMPUTE_H) plus the summed wall_s of this run's records over all its starts. A tour lost to
-    an interruption has no record and is not counted (nor is the time between tours): a lower bound. The runner does
-    not stop itself: the line is the trigger for the operator to stop the run and report to the user."""
-    used = records_s / 3600.0 + (d10_h or 0.0)
+    is the D10 pilot's (D10_COMPUTE_H) plus every other G4 run's (OTHER_G4_COMPUTE_H, O-5 B) plus the summed wall_s of
+    this run's records over all its starts. A tour lost to an interruption has no record and is not counted (nor is
+    the time between tours): a lower bound. The runner does not stop itself: the line is the trigger for the operator
+    to stop the run and report to the user."""
+    other = float(sum(OTHER_G4_COMPUTE_H.values()))
+    used = records_s / 3600.0 + (d10_h or 0.0) + other
     d10 = "D10 pilot not set (D10_COMPUTE_H; counted as 0)" if d10_h is None else f"D10 pilot {d10_h:.1f} h"
-    msg = (f"compute used {used:.1f} h of the {cap_h:g} h cap: {d10} + {records_s / 3600.0:.1f} h in {n_records} "
-           "records (wall_s; lost tours not counted)")
+    msg = (f"compute used {used:.1f} h of the {cap_h:g} h cap: {d10} + other G4 runs {other:.1f} h + "
+           f"{records_s / 3600.0:.1f} h in {n_records} records (wall_s; lost tours not counted)")
     if used > cap_h:
         return (f"STOP-AND-REPORT {msg}. The cap is exceeded (P-187 #18 a, a stop-and-report trigger, not a target): "
                 "stop the run and report to the user before any further start")
````

### E2C_compute_elapsed_limit

<!-- patch: E2C_compute_elapsed_limit.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..3a8e96a 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1058,16 +1058,12 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   `INFERENCE` (brief §1, updated for G-1 c): about 99 h modelled (D10 about 16.6 h; clean block about 62 h with rank 8
   excluded, about 58 h with it kept; faults about 14 h; re-runs about 6 h). The P-188 D-3 fault smoke tours (about 5-8
   h, §0.15), the scored compile, the freeze selfcheck and the D-5 slow tests are outside the cap (open-decisions brief
-  §4). `FACT`: D10 used 8.95 h wall. **Not decided:** whether the pre-freeze pilot of record (round 2, P-193 (e);
-  about 20-35 h, above), the D41 replays, the D46 checks, the P-194 regression and the D45 injection tests (if
-  approved; D45 `DESIGN.md` estimates 130 trials, about 42 h on a quiet host, `INFERENCE`) count against this cap
-  (§9.2). `FACT` (`run.py` `COMPUTE_CAP_H` = 120.0, `D10_COMPUTE_H` = None, `compute_line`; `b5f5058`): a scored start
-  logs "compute used" = `D10_COMPUTE_H` (None counts as 0, and the line says so) plus the summed `wall_s` of the run's
-  records over all starts (tours lost to an interruption and time between tours are not counted, so a lower bound)
-  against 120 h, at the start and after each record; above the cap the line reads STOP-AND-REPORT and the operator
-  stops the run; the runner does not stop itself. The pilot of record is not in the sum. `D10_COMPUTE_H` is to be set
-  at the freeze (8.95 h by `d10_pilot_final.md` section c, `FACT`); how the other runs above are counted is open
-  (§9.2 O-5).
+  §4). `FACT`: D10 used 8.95 h wall. **Decided (O-5 C, ⟦FILL: DECISION_LOG row⟧; amends P-187 #18 a):** the
+  stop-and-report trigger for the scored run is an elapsed wall-clock limit of 7 days (168 h) from the first STARTS
+  line, waits, interruptions and lost tours included (`run.py` `ELAPSED_CAP_H`, `elapsed_line`, ⟦FILL: freeze
+  commit⟧), logged at each start and after each record; above it the line reads STOP-AND-REPORT and the operator stops
+  the run; the runner does not stop itself. The compute line (`D10_COMPUTE_H` = 8.95 plus the summed `wall_s` of the
+  run's records) is still logged and reported, with no cap (`COMPUTE_CAP_H` = inf). No other G4 run is counted.
 
 **Zero-failure design:** PASS requires 0 failures in N_clean tours. With 0/N the one-sided 95 % upper bound on the
 per-tour failure rate is 1 − 0.05^(1/N) (rule of three: 3/N). Per-turn and per-handoff bounds would assume
diff --git a/experiments/E9_scored_g4/run.py b/experiments/E9_scored_g4/run.py
index 31f9ef8..25dc89a 100644
--- a/experiments/E9_scored_g4/run.py
+++ b/experiments/E9_scored_g4/run.py
@@ -218,10 +218,12 @@ RUNNER_FAILURES = ("harness_exception", "void_start")
 RUNNER_FAILURE_REASON = "OTHER"                      # P-187 #8 a: the reason the runner records for both (the config
                                                      # map must give it; the verdict's report-only table is criteria's)
 SCORED_WORKERS = 1                                   # P-187 #15 a (P-183 D11): scored tours run one at a time
-COMPUTE_CAP_H = 120.0                                # P-187 #18 a: about 5 machine-days for the D10 pilot plus scored G4
-                                                     # incl. resumes; a stop-and-report trigger, not a target
-D10_COMPUTE_H = None                                 # the D10 pilot's compute (h; its records' wall_s summed), counted
-                                                     # toward COMPUTE_CAP_H; set at the freeze (None: counted as 0, said)
+COMPUTE_CAP_H = float("inf")                         # O-5 C (⟦FILL: DECISION_LOG row⟧): the compute line is reported
+                                                     # only; the stop-and-report trigger is ELAPSED_CAP_H below
+ELAPSED_CAP_H = 168.0                                # O-5 C: elapsed wall clock from the first STARTS line (7 days),
+                                                     # waits and interruptions included; a stop-and-report trigger
+D10_COMPUTE_H = 8.95                                 # the D10 pilot's compute (h; its records' wall_s summed), reported
+                                                     # in the compute line (D36 d10_pilot_final.md section c)
 STOP_POINTS = ("after_array_tmp", "after_array_link", "after_tmp", "after_link", "after_ledger")
 
 
@@ -1028,6 +1030,21 @@ def compute_line(records_s: float, n_records: int, cap_h: float, d10_h: float |
     return f"COMPUTE {msg}"
 
 
+def elapsed_line(starts_path: Path, cap_h: float, now: datetime | None = None) -> str:
+    """O-5 C: one ELAPSED line, or a STOP-AND-REPORT line once the wall clock since the first STARTS line exceeds
+    cap_h (time between starts, low-memory waits and lost tours included). The runner does not stop itself."""
+    lines = read_lines(starts_path)
+    if not lines:
+        return "ELAPSED no STARTS line yet"
+    t0 = datetime.fromisoformat(lines[0]["time"])
+    h = ((now or datetime.now(timezone.utc)) - t0).total_seconds() / 3600.0
+    msg = f"elapsed {h:.1f} h of the {cap_h:g} h limit since start 1 ({lines[0]['time']}; {len(lines)} starts)"
+    if h > cap_h:
+        return (f"STOP-AND-REPORT {msg}. The limit is exceeded (O-5 C, a stop-and-report trigger, not a target): "
+                "stop the run and report to the user before any further start")
+    return f"ELAPSED {msg}"
+
+
 def execute(out: Path, doc: dict, commit: str, env: dict, head: str, *, executor=SeqTourExecutor,
             n_workers: int | None = None, arts: dict | None = None, check_git: bool = True, log=print,
             stop_after: int | None = None, stop_point: str | None = None, kill=None, in_process: bool = False,
@@ -1113,6 +1130,7 @@ def execute(out: Path, doc: dict, commit: str, env: dict, head: str, *, executor
     comp = list(records_wall_s(out, manifest)) if scored else None      # P-187 #18 a (scored only)
     if scored:
         log(compute_line(comp[0], comp[1], cap_h, D10_COMPUTE_H))
+        log(elapsed_line(out / STARTS, ELAPSED_CAP_H))           # O-5 C
 
     def _write(key, rec, arrays):
         nonlocal written
@@ -1128,6 +1146,7 @@ def execute(out: Path, doc: dict, commit: str, env: dict, head: str, *, executor
             if isinstance(w, (int, float)) and not isinstance(w, bool):
                 comp[0], comp[1] = comp[0] + float(w), comp[1] + 1
             log(compute_line(comp[0], comp[1], cap_h, D10_COMPUTE_H))
+            log(elapsed_line(out / STARTS, ELAPSED_CAP_H))       # O-5 C
         if stop_after is not None and written >= stop_after:
             raise Interrupted(f"stopped after {written} records (--stop-after)")
 
````

### E3A_selfcheck_defaults_pr2

<!-- patch: E3A_selfcheck_defaults_pr2.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/tools/freeze_groups.py b/tools/freeze_groups.py
index fdc8b80..7a22a77 100644
--- a/tools/freeze_groups.py
+++ b/tools/freeze_groups.py
@@ -50,14 +50,15 @@ GATE_ENV = {
 }
 # Environment variables tests read that are not gates (inputs or synthetic names); scan hits outside both sets fail.
 NON_GATE_ENV = {
-    "G4_SELFCHECK_RESULTS": "input: results folder of the record the real selfcheck re-runs (default: the D10 pilot)",
-    "G4_SELFCHECK_KEY": "input: the record key (default D10/s28145)",
+    "G4_SELFCHECK_RESULTS": "input: results folder of the record the real selfcheck re-runs (default: the PR2 pilot)",
+    "G4_SELFCHECK_KEY": "input: the record key (default PR2/s28151, the P-200 (3) record)",
     "G3_RUN_DIR": "input: optional scratch folder of test_g3_residual",
     "X": "synthetic name inside a generated script (test_scored_g4_runner static-closure test)",
 }
 ENV_READ = re.compile(r"""os\.(?:environ(?:\.get)?\s*[\(\[]\s*|getenv\s*\(\s*)["']([A-Za-z_][A-Za-z0-9_]*)["']""")
 
-SELFCHECK_DEFAULT_RESULTS = "experiments/E9_scored_g4/pilot_d10/run/results"   # test_g4_selfcheck.py default
+SELFCHECK_DEFAULT_RESULTS = "experiments/E9_scored_g4/pilot_r2/run/results"   # P-200 (3); exported by freeze_tests.sh
+SELFCHECK_DEFAULT_KEY = "PR2/s28151"           # P-200 (3): lowest-seed PR2 trial with a LEDGER line (⟦FILL: confirm⟧)
 PRECONDITIONS = {           # git-ignored or optional inputs without which a test skips or fails (checked by `list`)
     "robot model (G2 scene tests; G2_REQUIRE_SCENE)": "third_party_cad/robot/generated/xarm7_g2_1305+.xml",
     "magnet near-field tables (test_scored_m7::test_counts, test_scored_m5)":
@@ -133,7 +134,7 @@ def preconditions(repo: Path = REPO, env: dict | None = None) -> dict[str, bool]
     for m in RL_MODULES:
         out[f"rl group module {m} (G3 group)"] = importlib.util.find_spec(m) is not None
     res = Path(env.get("G4_SELFCHECK_RESULTS") or repo / SELFCHECK_DEFAULT_RESULTS)
-    key = env.get("G4_SELFCHECK_KEY", "D10/s28145")
+    key = env.get("G4_SELFCHECK_KEY", SELFCHECK_DEFAULT_KEY)
     out[f"selfcheck record {res}/{key}.json (G4_SELFCHECK_REAL_SIM)"] = (res / f"{key}.json").is_file()
     return out
 
diff --git a/tools/freeze_tests.sh b/tools/freeze_tests.sh
index 45769b4..1b8ef98 100755
--- a/tools/freeze_tests.sh
+++ b/tools/freeze_tests.sh
@@ -9,7 +9,8 @@
 # Groups (tools/freeze_groups.py): G1 tests/test_scored_m7.py; G2 tests/test_scored_g2.py; G3 every tests/test_g3_*.py
 # (needs the `rl` group); REST every other tests/test_*.py. Every process gets every environment gate
 # (G2_REQUIRE_SCENE, G3_SLOW, RUBIKNETIC_SLOW, RUBIKNETIC_VERIFY_G2, G4_SELFCHECK_REAL_SIM = 1); G4_SELFCHECK_RESULTS and
-# G4_SELFCHECK_KEY pass through when set (default: the D10 pilot record D10/s28145). The run FAILS if any process has a
+# G4_SELFCHECK_KEY pass through when set; unset, they are exported as the P-200 (3) record PR2/s28151 in the PR2 results
+# folder (they used to default to the D10 pilot record D10/s28145). The run FAILS if any process has a
 # failed, errored or skipped test, collects nothing, or exits non-zero. Each process's output, JUnit XML, the commit and
 # `git status --porcelain` are written to the log folder (default outside the repository: tests scan the tree).
 #
@@ -36,6 +37,8 @@ cd "$REPO" || exit 2
 export OMP_NUM_THREADS=1
 export PYTHONPATH="$REPO/src${PYTHONPATH:+:$PYTHONPATH}"
 export G2_REQUIRE_SCENE=1 G3_SLOW=1 RUBIKNETIC_SLOW=1 RUBIKNETIC_VERIFY_G2=1 G4_SELFCHECK_REAL_SIM=1
+export G4_SELFCHECK_RESULTS="${G4_SELFCHECK_RESULTS:-experiments/E9_scored_g4/pilot_r2/run/results}"   # P-200 (3)
+export G4_SELFCHECK_KEY="${G4_SELFCHECK_KEY:-PR2/s28151}"   # P-200 (3) record (⟦FILL: confirm from LEDGER.txt⟧)
 GATES="G2_REQUIRE_SCENE=1 G3_SLOW=1 RUBIKNETIC_SLOW=1 RUBIKNETIC_VERIFY_G2=1 G4_SELFCHECK_REAL_SIM=1"
 GROUP_NAMES="G1 G2 G3 REST"
 
@@ -58,7 +61,7 @@ else
 fi
 say "python: $PY ($("$PY" -c 'import sys; print(sys.version.split()[0])'))"
 say "environment gates (every process): $GATES"
-say "G4_SELFCHECK_RESULTS=${G4_SELFCHECK_RESULTS:-<default: D10 pilot results>} G4_SELFCHECK_KEY=${G4_SELFCHECK_KEY:-<default D10/s28145>}"
+say "G4_SELFCHECK_RESULTS=$G4_SELFCHECK_RESULTS G4_SELFCHECK_KEY=$G4_SELFCHECK_KEY"
 say "free memory: $(awk '/MemAvailable/ {printf "%.1f GB", $2/1048576}' /proc/meminfo 2>/dev/null)"
 
 "$PY" -B "$GROUPS_PY" list > "$LOG_DIR/groups.json"
````

### E4A_allowed_tag_sg10_runbook_launcherfix

<!-- patch: E4A_allowed_tag_sg10_runbook_launcherfix.patch base: g4-launcher-fix 2a7e8ae -->
````diff
diff --git a/docs/G4_POST_PILOT_RUNBOOK.md b/docs/G4_POST_PILOT_RUNBOOK.md
index dfef3de..5fbd61f 100644
--- a/docs/G4_POST_PILOT_RUNBOOK.md
+++ b/docs/G4_POST_PILOT_RUNBOOK.md
@@ -492,15 +492,16 @@ SEEDS=$(python3 -c "print(','.join(map(str, [*range(533000, 533020), *range(5335
 cd experiments/D28_g4_planner && free -g && . /mnt/c/dev/Rubiknetic/tools/run_logged.sh
 export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
 RC=0; run_logged results/compile_scored_g4.log ~/.venvs/rubiknetic/bin/python -B compile_batch.py \
-    --seeds "$SEEDS" --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568 --workers 3 \
-    --keep results/compiled/scored_g4 --out results/compile_scored_g4_k8x568.json || RC=$?
+    --seeds "$SEEDS" --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 3 \
+    --keep results/compiled/scored_g4 --out results/compile_scored_g4_k8x568sg10.json || RC=$?
 echo "compile exit $RC" | tee -a results/compile_scored_g4.log
 ```
 
 (Changed 2026-12-19: `run_logged` instead of `2>&1 | tee -a`, Conventions; a `Pool` worker orphaned by a crash would
 otherwise hang the pipe. The allowed-set tag of the D-3 and round-2 compiles is `k8-x568-sg10`
 (`fault_smoke_d3/compile_plans.sh`); `PROPOSAL`: use the same tag here so `check_plans.py`'s default accepts the
-scored plans. **UNVERIFIED** which tag the scored list must carry: decide at step 10.)
+scored plans. **Decided (G7, ⟦FILL: DECISION_LOG row⟧):** `k8-x568-sg10`, the tag of the D-3 and round-2 compiles;
+`check_plans.py`'s default and the filler's one-tag check (R10) accept it.)
 
 - **Then (A):** fill the skeleton (sequence, plan, `fault_op` by D7, `min_free_mem_gb` from step 4; any skipped draw
   with its reason and r + 1 replacement) into `experiments/E9_scored_g4/scored_trials.json`. No filling script exists
````

### E4B_allowed_tag_k8x568_runbook_launcherfix

<!-- patch: E4B_allowed_tag_k8x568_runbook_launcherfix.patch base: g4-launcher-fix 2a7e8ae -->
````diff
diff --git a/docs/G4_POST_PILOT_RUNBOOK.md b/docs/G4_POST_PILOT_RUNBOOK.md
index dfef3de..9d4d330 100644
--- a/docs/G4_POST_PILOT_RUNBOOK.md
+++ b/docs/G4_POST_PILOT_RUNBOOK.md
@@ -500,7 +500,9 @@ echo "compile exit $RC" | tee -a results/compile_scored_g4.log
 (Changed 2026-12-19: `run_logged` instead of `2>&1 | tee -a`, Conventions; a `Pool` worker orphaned by a crash would
 otherwise hang the pipe. The allowed-set tag of the D-3 and round-2 compiles is `k8-x568-sg10`
 (`fault_smoke_d3/compile_plans.sh`); `PROPOSAL`: use the same tag here so `check_plans.py`'s default accepts the
-scored plans. **UNVERIFIED** which tag the scored list must carry: decide at step 10.)
+scored plans. **Decided (G7, ⟦FILL: DECISION_LOG row⟧):** `k8-x568` as written above; every `check_plans.py` run on
+the scored plans passes `--allowed-tag k8-x568` (its default `k8-x568-sg10` would fail gate G2), and the D-3 /
+round-2 plans keep their own tag.)
 
 - **Then (A):** fill the skeleton (sequence, plan, `fault_op` by D7, `min_free_mem_gb` from step 4; any skipped draw
   with its reason and r + 1 replacement) into `experiments/E9_scored_g4/scored_trials.json`. No filling script exists
````

### E5A_scored_list_p200_comment

<!-- patch: E5A_scored_list_p200_comment.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/scored_list.py b/experiments/E9_scored_g4/scored_list.py
index 6bf9603..ca6aff5 100644
--- a/experiments/E9_scored_g4/scored_list.py
+++ b/experiments/E9_scored_g4/scored_list.py
@@ -60,9 +60,9 @@ P-187 (2026-12-11/12) every rule parameter is decided; the mechanism stays for a
 the decided config values, R10's registered provenance). The fields the compile step (critical path step 7) fills in
 are None: each trial's sequence, plan and fault_op (and r / draw_seed change only for a skipped draw), each provenance
 entry's compiler_commit, args allowed_tag and note. The config carries the decided values: min_free_mem_gb 2.0
-(P-193: the P-186 (2) rule applied to the D10 pilot's peak RSS, read mechanically as P-188 MEM a; whether the round-2
-pilot of record re-derives it is still open, P-199, and a different value would be set here) and min_free_disk_gb 5.0
-(P-189). It writes no file and compiles nothing; scored_trials.json is written at the freeze.
+(P-200 (2): max(2.0, 1.5 P) rounded up to 0.5 GB, P = the round-2 pilot of record's peak RSS, read mechanically by
+pr2_mem_threshold.py; P-193 gave 2.0 from the D10 pilot; a value above 2.0 is set here only with its DECISION_LOG
+row) and min_free_disk_gb 5.0 (P-189). It writes no file and compiles nothing; scored_trials.json is written at the freeze.
 
 Usage (WSL, repo root): python experiments/E9_scored_g4/scored_list.py [FILE] [--plan-root DIR]
                         python experiments/E9_scored_g4/scored_list.py --skeleton     (prints the skeleton as JSON)
@@ -508,8 +508,8 @@ def provenance_problems(doc: dict, plan_root: Path, reg: dict) -> list[str]:
 
 # ---- the expected list (input of the compile step; no plan is compiled here) -----------------------------------------
 SKELETON_CONFIG = {            # the scored list's config as decided so far (run.py config_problems checks the list's)
-    "min_free_mem_gb": 2.0,    # P-193 (P-186 (2) rule on the D10 peak RSS 1138 MB; P-188 MEM a); re-derivation from
-                               # the round-2 pilot of record is open (P-199): change here only by a DECISION_LOG row
+    "min_free_mem_gb": 2.0,    # P-200 (2): the rule on the round-2 pilot of record's peak RSS (pr2_mem_threshold.py;
+                               # P-193 gave 2.0 on D10); a higher value only with its DECISION_LOG row
     "min_free_disk_gb": 5.0,   # P-189 (FRP recommendation; about 1.1 GB needed for 30 tours + 2 re-runs)
     "void_policy": "fail",     # P-183 D5
     "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},   # P-187 #8 a
````

### E6A_skeleton_registered_input

<!-- patch: E6A_skeleton_registered_input.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..079f24d 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -676,6 +676,12 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
   fault tours 33500-33509 in the order TF1 c1, TF1 straddle, TF2 c1, ..., TF5 straddle (so G4-2 33500-33501, G4-3
   33502-33503, G4-4 33504-33505, G4-5 33506-33507, G4-6 33508-33509); replacements only by §3.3's draw rule (the seed
   stays, the draw changes). §7.6 re-run trials: 33000 (c1) and 33001 (straddle).
+- **Registered seed list (⟦FILL: DECISION_LOG row⟧):** the input of the list writer is the JSON that
+  `scored_list.py --skeleton` prints at the list's compile commit: every seed, block, hold, fault and re-run key comes
+  from the frozen constants of `scored_list.py` (R1-R9), so it is not stored as a separate file; the filler
+  (`fill_scored_trials.py --seed-list`) refuses a seed list whose fixed fields differ from `scored_list.skeleton()` and
+  fills only `sequence`, `plan`, `fault_op` (and `r` / `draw_seed` for a skipped draw) from the compile. The skeleton
+  printed for the list is kept in the freeze log with its SHA-256.
 - **Registered list:** `E9_scored_g4/scored_trials.json` is a frozen path, written at the freeze. Its rules are
   `E9_scored_g4/scored_list.py` (frozen; rules R1-R9 at PF `27a0f2d`: written in `8cf86da`, parameters set by P-187
   in `b5f5058`, X-1 a in `d5db8b0`; R10 decided by P-192 NR2 a, on `main` since `6b520cf`): R1 every seed in 33000-33999 (P-183 D3); R2 the six blocks G4-1..G4-6,
````

### E6B_seed_list_file_frozen

<!-- patch: E6B_seed_list_file_frozen.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..4e1060f 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -676,6 +676,10 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
   fault tours 33500-33509 in the order TF1 c1, TF1 straddle, TF2 c1, ..., TF5 straddle (so G4-2 33500-33501, G4-3
   33502-33503, G4-4 33504-33505, G4-5 33506-33507, G4-6 33508-33509); replacements only by §3.3's draw rule (the seed
   stays, the draw changes). §7.6 re-run trials: 33000 (c1) and 33001 (straddle).
+- **Registered seed list (⟦FILL: DECISION_LOG row⟧):** `E9_scored_g4/scored_seed_list.json`, the JSON that
+  `scored_list.py --skeleton` prints at the list's compile commit, is committed before the compile and is a frozen
+  path (`run.py` `FROZEN_PATHS`, `WRITTEN_AT_FREEZE`); the filler (`fill_scored_trials.py --seed-list`) reads it and
+  refuses it if its fixed fields differ from `scored_list.skeleton()`.
 - **Registered list:** `E9_scored_g4/scored_trials.json` is a frozen path, written at the freeze. Its rules are
   `E9_scored_g4/scored_list.py` (frozen; rules R1-R9 at PF `27a0f2d`: written in `8cf86da`, parameters set by P-187
   in `b5f5058`, X-1 a in `d5db8b0`; R10 decided by P-192 NR2 a, on `main` since `6b520cf`): R1 every seed in 33000-33999 (P-183 D3); R2 the six blocks G4-1..G4-6,
diff --git a/experiments/E9_scored_g4/run.py b/experiments/E9_scored_g4/run.py
index 31f9ef8..1d3098d 100644
--- a/experiments/E9_scored_g4/run.py
+++ b/experiments/E9_scored_g4/run.py
@@ -147,6 +147,9 @@ FROZEN_PATHS = [
     "experiments/E9_scored_g4/scored_list.py",           # rules of the registered scored list (pre-review B4)
     "experiments/E9_scored_g4/scored_trials.json",       # the registered scored list (pre-review B4); written at the
                                                          # freeze: until then it does not exist (WRITTEN_AT_FREEZE)
+    "experiments/E9_scored_g4/scored_seed_list.json",    # the registered seed list (scored_list.py --skeleton output,
+                                                         # the filler's input; ⟦FILL: DECISION_LOG row⟧); written at the
+                                                         # freeze (WRITTEN_AT_FREEZE)
     "tests/test_scored_g4_runner.py", "tests/test_g4_criteria.py",
     "tests/test_g4_scored_list.py",                      # tests of scored_list.py (pre-review B4)
     "tests/test_g4_handoff_pose.py",                     # D8 tests incl. the criteria.py agreement check
@@ -197,8 +200,9 @@ FROZEN_PATHS = [
     "experiments/E8_scored_g2/trials.py",                # imported by residual_arm.py (G2 trial helpers)
     "src/rubiknetic/__init__.py", "src/rubiknetic/cube_physics", "src/rubiknetic/cube_logic",
 ]
-WRITTEN_AT_FREEZE = ("experiments/E9_scored_g4/scored_trials.json",)   # frozen paths that do not exist before the
-                                                     # freeze; a scored start is refused while one is missing
+WRITTEN_AT_FREEZE = ("experiments/E9_scored_g4/scored_trials.json",    # frozen paths that do not exist before the
+                     "experiments/E9_scored_g4/scored_seed_list.json")  # freeze; a scored start is refused while one
+                                                                        # is missing
 SCORED_LIST = HERE / "scored_list.py"                # loaded from source by scored_list_rules() (frozen path above)
 MAX_STARTS = 6                                       # §7.3: the first start and at most 5 resumes
 LOAD_ATTEMPTS = 3                                    # §7.3: load errors retried at most 3 times
````

### E7A_runbook_step14_launcher_launcherfix

<!-- patch: E7A_runbook_step14_launcher_launcherfix.patch base: g4-launcher-fix 2a7e8ae -->
````diff
diff --git a/docs/G4_POST_PILOT_RUNBOOK.md b/docs/G4_POST_PILOT_RUNBOOK.md
index dfef3de..a09ef20 100644
--- a/docs/G4_POST_PILOT_RUNBOOK.md
+++ b/docs/G4_POST_PILOT_RUNBOOK.md
@@ -563,18 +563,19 @@ cd /mnt/c/dev/Rubiknetic && free -g && bash tools/freeze_tests.sh --dry-run && b
 (concurrency 1).
 
 ```bash
-cd /mnt/c/dev/Rubiknetic && export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 && free -g
-. tools/run_logged.sh
-LOG=experiments/E9_scored_g4/scored_run_log.txt
-RC=0; run_logged "$LOG" ~/.venvs/rubiknetic/bin/python -u experiments/E9_scored_g4/run.py scored || RC=$?
-echo "run.py exit $RC" | tee -a "$LOG"     # 3 = interrupted: same command resumes (≤ 6 starts)
-[ "$RK_INTERRUPTED" = 1 ] && echo "Ctrl-C: read $LOG before any resume"
+cd /mnt/c/dev/Rubiknetic && free -g
+# G4_FREEZE_COMMIT = the freeze commit named in the step-13 DECISION_LOG row (the launcher refuses any other state)
+G4_FREEZE_COMMIT=<freeze sha> G4_MEM_THRESHOLD_JSON=/tmp/pr2_mem_threshold.json \
+    bash experiments/E9_scored_g4/run_scored.sh            # logs: experiments/E9_scored_g4/scored_logs/start<k>.log
+# exit 3 (interrupted): read the last start<k>.log; a resume is U's decision:
+# G4_FREEZE_COMMIT=<freeze sha> bash experiments/E9_scored_g4/run_scored.sh --resume     (≤ 6 starts)
 ```
 
 (Changed 2026-12-19: `run_logged` instead of `2>&1 | tee -a` + `PIPESTATUS`, Conventions. A scored start that ends
-by `os._exit` or an out-of-memory kill would otherwise leave the terminal hung on `tee`. `PROPOSAL`: a
-`run_scored.sh` launcher modelled on `fault_smoke_d3/run_smoke.sh` (refusals, `start<k>.log`, explicit `--resume`)
-before the freeze; not written.)
+by `os._exit` or an out-of-memory kill would otherwise leave the terminal hung on `tee`. **Decided (⟦FILL:
+DECISION_LOG row⟧):** starts are made by `experiments/E9_scored_g4/run_scored.sh` (refusals, `run_logged`,
+`scored_logs/start<k>.log`, explicit `--resume`) with the operator input `G4_FREEZE_COMMIT`; the bare command
+above it is no longer used.)
 
 - **Success:** `complete:` line; then `verdict.py experiments/E9_scored_g4/results --mode scored` plus the §7.6
   re-runs via `selfcheck.py rerun ... --as-runner-worker` (P-187 N-R3-3 a) for 33000 and 33001.
````

### E78A_launcher_freeze_commit_scored_logs_prereg

<!-- patch: E78A_launcher_freeze_commit_scored_logs_prereg.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..9e71a29 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1165,7 +1165,12 @@ implements only this policy (`void_policy: "fail"`). `FACT`: no void start in D2
 - Before a resume, leftover workers are stopped; in-flight temporary files of manifest trials move to `_interrupted/`;
   records without a ledger line are reconciled; every start logs the records present.
 - Each STARTS line carries the SHA-256 of `MANIFEST.json` and of the previous STARTS content. `STARTS.txt`,
-  `LEDGER.txt` and `MANIFEST.json` are committed after the run, as G2's results were. `FACT`: the two SHA-256 fields
+  `LEDGER.txt` and `MANIFEST.json` are committed after the run, as G2's results were. **Launch and logs
+  (⟦FILL: DECISION_LOG row⟧):** every start is made by `E9_scored_g4/run_scored.sh` with
+  `G4_FREEZE_COMMIT` = the freeze commit named in the freeze row (the launcher refuses a start whose frozen paths
+  differ from it); each start's output goes to `E9_scored_g4/scored_logs/start<k>.log` (last line `start<k> exit N`),
+  with `HEAD_at_launch.txt` and `RUN_DONE`; the folder is committed with the records and is part of the reported
+  run. `FACT`: the two SHA-256 fields
   were not in PF `27a0f2d` (`run.py` start logging, `integrity.starts_problems`; review 1 NB2 item 6); they are on
   `main` (`run.py`/`integrity.py` `CHAIN_KEYS` = `manifest_sha256`, `prev_starts_sha256`; merged `6b520cf`).
 - **Shared machine (P-185 (3); replaces "no other WSL jobs"):** the other project's WSL jobs keep running.
````

### E78B_bare_command_single_log_prereg

<!-- patch: E78B_bare_command_single_log_prereg.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..f8fe457 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1165,7 +1165,11 @@ implements only this policy (`void_policy: "fail"`). `FACT`: no void start in D2
 - Before a resume, leftover workers are stopped; in-flight temporary files of manifest trials move to `_interrupted/`;
   records without a ledger line are reconciled; every start logs the records present.
 - Each STARTS line carries the SHA-256 of `MANIFEST.json` and of the previous STARTS content. `STARTS.txt`,
-  `LEDGER.txt` and `MANIFEST.json` are committed after the run, as G2's results were. `FACT`: the two SHA-256 fields
+  `LEDGER.txt` and `MANIFEST.json` are committed after the run, as G2's results were. **Launch and logs
+  (⟦FILL: DECISION_LOG row⟧):** every start is the bare command of runbook step 14 (`run_logged` around `run.py
+  scored`; no launcher), appending to `E9_scored_g4/scored_run_log.txt` with a `run.py exit N` line per start; the
+  freeze commit is checked by hand before each start (runbook step 7 zero-diff with HEAD); the log is committed with
+  the records. `FACT`: the two SHA-256 fields
   were not in PF `27a0f2d` (`run.py` start logging, `integrity.starts_problems`; review 1 NB2 item 6); they are on
   `main` (`run.py`/`integrity.py` `CHAIN_KEYS` = `manifest_sha256`, `prev_starts_sha256`; merged `6b520cf`).
 - **Shared machine (P-185 (3); replaces "no other WSL jobs"):** the other project's WSL jobs keep running.
````

### E9A_seed_search_ack_gate_cost

<!-- patch: E9A_seed_search_ack_gate_cost.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..3affb02 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -672,6 +672,12 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
 ### 3.4 Seeds (block decided by P-183 D3; sub-blocks decided by P-187 #12 a)
 - **Scored block: 33000-33999** (sequence draws 533000-533999, +1000·r for replacements), decided by P-183 D3 after
   the unused-seed search below is **repeated and recorded** at the freeze (not yet done).
+  **Repeat at the freeze (⟦FILL: DECISION_LOG row⟧):** `E9_scored_g4/seed_search.py` over 33000-33999 (draw offset
+  500000, step 1000, `--rmax` ⟦FILL⟧), all branches, with `--ack E9_scored_g4/seed_search_ack.json` and `--own` for
+  the list's own artifacts; JSON record in the freeze log. Acknowledged in advance (before the search is run): the
+  two built-in uses named below (`coverage_x56_533000.json`, `tests/test_g4_criteria.py`) and the planner-only D35
+  cost file `D35_stand_gate/results/gate_cost.json` (draws 533000-533999, cited in §3.1; not a simulation start).
+  Any other STRONG hit fails the search and goes to the user; REVIEW hits are read by hand and listed in the record.
 - **Sub-blocks (decided, P-187 #12 a):** clean tours 33000-33019 in trial order, even seed c1, odd seed straddle;
   fault tours 33500-33509 in the order TF1 c1, TF1 straddle, TF2 c1, ..., TF5 straddle (so G4-2 33500-33501, G4-3
   33502-33503, G4-4 33504-33505, G4-5 33506-33507, G4-6 33508-33509); replacements only by §3.3's draw rule (the seed
diff --git a/experiments/E9_scored_g4/seed_search_ack.json b/experiments/E9_scored_g4/seed_search_ack.json
new file mode 100644
index 0000000..fe53489
--- /dev/null
+++ b/experiments/E9_scored_g4/seed_search_ack.json
@@ -0,0 +1,5 @@
+[
+ {"path": "experiments/D35_stand_gate/results/gate_cost.json",
+  "note": "planner-only draws 533000-533999 (D35 §4 (a) gate cost, rank 8 excluded vs kept); not a simulation start",
+  "source": "PREREG_REV3_CANDIDATE.md §3.1 'Eligible set'; acknowledged before the freeze search by FILL: DECISION_LOG row"}
+]
````

### E9B_seed_search_no_ack_hand_reading

<!-- patch: E9B_seed_search_no_ack_hand_reading.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..63e2440 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -672,6 +672,12 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
 ### 3.4 Seeds (block decided by P-183 D3; sub-blocks decided by P-187 #12 a)
 - **Scored block: 33000-33999** (sequence draws 533000-533999, +1000·r for replacements), decided by P-183 D3 after
   the unused-seed search below is **repeated and recorded** at the freeze (not yet done).
+  **Repeat at the freeze (⟦FILL: DECISION_LOG row⟧):** `E9_scored_g4/seed_search.py` over 33000-33999 (draw offset
+  500000, step 1000, `--rmax` ⟦FILL⟧), all branches, built-in acknowledged list only (the two uses named below) and
+  `--own` for the list's own artifacts; JSON record in the freeze log. Every other STRONG hit (`INFERENCE`: likely
+  the planner-only D35 file `D35_stand_gate/results/gate_cost.json`, cited in §3.1) is read by hand and listed in the
+  record with its file and reason; the search's FAIL verdict then stands in the record beside the hand reading, and
+  the user decides whether the block stands.
 - **Sub-blocks (decided, P-187 #12 a):** clean tours 33000-33019 in trial order, even seed c1, odd seed straddle;
   fault tours 33500-33509 in the order TF1 c1, TF1 straddle, TF2 c1, ..., TF5 straddle (so G4-2 33500-33501, G4-3
   33502-33503, G4-4 33504-33505, G4-5 33506-33507, G4-6 33508-33509); replacements only by §3.3's draw rule (the seed
````

### E10A_d6_disclose_one_skip

<!-- patch: E10A_d6_disclose_one_skip.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..d6bdf37 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -657,6 +657,10 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
 4. **Stop rule (P-183 D6):** if more than **5 %** of the draws needed for the scored list are excluded or fail to
    compile, the pre-registration does not freeze; the result is reported to the user. `INFERENCE`: the planner-only
    result above (0/1000 excluded) predicts few or none; compile failures are not yet known for the allowed set.
+   **What this means for 30 trials (`FACT`, `scored_list.py` R8):** the fraction is D6-counted skips (excluded +
+   compile failures + `no_eligible_fault_op`) over draws = trials + skipped draws; one skip gives 1/31 = 3.2 % (the
+   list can freeze), two give 2/32 = 6.25 % (it cannot). So the rule admits **at most one** skipped draw in the whole
+   list; stated before any scored draw is compiled (⟦FILL: DECISION_LOG row confirming the reading⟧).
 5. Compile cost (`FACT`, D28 README 3b): median 799 s per plan on 11 workers.
 6. **Skipped-draw reasons (registered, P-187 N-R3-8 a):** `not_plannable` (excluded), `compile_failure`
    (`PLANNER_FAILURE`), `no_eligible_fault_op` (P-187 #13 a; counted in D6's "excluded" count, its reason still listed
````

### E10B_d6_raise_to_7pct

<!-- patch: E10B_d6_raise_to_7pct.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..7fb84c7 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -654,9 +654,12 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
    draw has no operation of the fault's kind after the first completed turn (D7) is skipped in the same way: reason
    `no_eligible_fault_op`, next draw r + 1, listed, counted toward D6's 5 % (P-187 #13 a; how it is counted, (6)).
    `FACT`: all six D10 plans have an eligible operation for every fault (FRP §0).
-4. **Stop rule (P-183 D6):** if more than **5 %** of the draws needed for the scored list are excluded or fail to
-   compile, the pre-registration does not freeze; the result is reported to the user. `INFERENCE`: the planner-only
-   result above (0/1000 excluded) predicts few or none; compile failures are not yet known for the allowed set.
+4. **Stop rule (P-183 D6, amended by ⟦FILL: DECISION_LOG row⟧ before any scored draw was compiled):** if more than
+   **7 %** of the draws needed for the scored list are excluded, fail to compile or have no eligible fault op, the
+   pre-registration does not freeze; the result is reported to the user. With 30 trials (draws = trials + skipped
+   draws, `scored_list.py` R8) this admits two skipped draws (2/32 = 6.25 %) and stops at three (3/33 = 9.1 %); the
+   decided 5 % admitted one (1/31 = 3.2 %) and stopped at two. `INFERENCE`: the planner-only result above (0/1000
+   excluded) predicts few or none; compile failures are not yet known for the allowed set.
 5. Compile cost (`FACT`, D28 README 3b): median 799 s per plan on 11 workers.
 6. **Skipped-draw reasons (registered, P-187 N-R3-8 a):** `not_plannable` (excluded), `compile_failure`
    (`PLANNER_FAILURE`), `no_eligible_fault_op` (P-187 #13 a; counted in D6's "excluded" count, its reason still listed
diff --git a/experiments/E9_scored_g4/criteria.py b/experiments/E9_scored_g4/criteria.py
index 29a239c..e649964 100644
--- a/experiments/E9_scored_g4/criteria.py
+++ b/experiments/E9_scored_g4/criteria.py
@@ -136,7 +136,7 @@ N_CLEAN = 20                           # P-183 D2
 N_CLEAN_PER_HOLD = 10
 CP_CONFIDENCE = 0.95                   # one-sided Clopper-Pearson upper bound (G2's form)
 MAX_STARTS = 6                         # §7.3: at most 5 resumes (6 starts)
-EXCLUSION_STOP_FRACTION = 0.05         # P-183 D6: stop before freeze above 5 % excluded + compile failures
+EXCLUSION_STOP_FRACTION = 0.07         # P-183 D6 as amended (FILL: DECISION_LOG row): stop before freeze above 7 %
 N_FAULT_MIN = 2                        # §4 sizing rule floor (n_TFk >= 2)
 
 # ---- §8 monitor thresholds in force -----------------------------------------------------------------------------------
diff --git a/experiments/E9_scored_g4/scored_list.py b/experiments/E9_scored_g4/scored_list.py
index 6bf9603..01f471b 100644
--- a/experiments/E9_scored_g4/scored_list.py
+++ b/experiments/E9_scored_g4/scored_list.py
@@ -91,7 +91,8 @@ SCORED_SEED_RANGE = (33000, 33999)                   # R1: P-183 D3
 N_CLEAN = 20                                         # R2: P-183 D2 (10 c1 / 10 straddle, R3)
 N_FAULT_MIN = 2                                      # draft §4 sizing rule floor (n_TFk >= 2): a registered n below it
                                                      # is reported as a problem, not corrected
-EXCLUSION_STOP_FRACTION = 0.05                       # R8: P-183 D6
+EXCLUSION_STOP_FRACTION = 0.07                       # R8: P-183 D6 as amended (FILL: DECISION_LOG row): two skips
+                                                     # of 30 trials (2/32 = 6.25 %) allowed, three (3/33) stop
 
 # ---- decided by P-187 (2026-12-11/12). None would mean undecided (never guessed; see UNDECIDED) -----------------------
 N_FAULT_PER_TF = 2             # R2: fault tours per fault, one per hold (P-187 #11 a; b: 3 and c: 4 not chosen).
````

### R29A_a7d_c2c_required_confirm

<!-- patch: R29A_a7d_c2c_required_confirm.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..8635cf2 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -842,9 +842,10 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   D10 pilot records (written without them) are judged as before. A record that carries any D42 field must carry all
   three settings, a `carry_logs` entry with its start guard (and, if the guard let it move, its carry-rule entry) for
   every executed carry and a start guard for every executed A receive (P-195 registration; `FACT`,
-  `criteria.d42_record`, `d42_online_failures`). `FACT` (code, not in the P-197 or P-198 rows; DISCREPANCIES D-2): a
-  scored record without `online_rules["A7d_c2c"]` also fails NOT_CHECKABLE under "8 thresholds", and every A7d release
-  of a C2c record must carry its `windows` (`criteria.thresholds_in_force`, `_a7d_c2c_failures`).
+  `criteria.d42_record`, `d42_online_failures`). **Decided (O-3 A, ⟦FILL: DECISION_LOG row⟧; P-197 (1)'s rule
+  extended):** a scored record without `online_rules["A7d_c2c"]` = [2.5, 0.6] fails NOT_CHECKABLE under "8
+  thresholds", and every A7d release of a C2c record must carry its `windows` (`FACT`, code since P-198:
+  `criteria.thresholds_in_force`, `_a7d_c2c_failures`).
   `FACT` (D42 `d10_rejudge.json`): the six D10 records give the same verdict, failures and reasons with and without the
   D42 registration (no D10 record is a D42 record).
 
@@ -1607,8 +1608,8 @@ any round-2 record; §0.12, §0.17):**
     takes the C2c re-check. `FACT` (read-only scan of the committed records): the watch armed in no clean tour record
     (D10: 33 A7d releases, 0 watch entries; D46: 7, 0), only in the two TF5 28143 reruns (P-184). A change would be
     a controller change and would void the round-2 pilot (P-199 (2)).
-  - **The release-end fail-safe and the scored `A7d_c2c` requirement** (DISCREPANCIES D-1, D-2; O-2, O-3): code
-    behaviour not named in P-198; confirm, or record in a DECISION_LOG row.
+  - **The release-end fail-safe** (DISCREPANCIES D-1; O-2): code behaviour not named in P-198; confirm, or record in
+    a DECISION_LOG row. (The scored `A7d_c2c` requirement, D-2 / O-3, is decided: §5.1.)
   - **Independent continuity gate for scored plans** (DISCREPANCIES D-9; O-4): whether `pilot_r2/check_plans.py`'s
     wrap and continuity checks (or an equivalent) are applied to the scored list before the freeze, beside the
     compiler's own P1 check (a scoring-side check, allowed under P-199 (2)).
````

### R29B_a7d_c2c_not_required

<!-- patch: R29B_a7d_c2c_not_required.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..011d2a8 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -842,9 +842,11 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   D10 pilot records (written without them) are judged as before. A record that carries any D42 field must carry all
   three settings, a `carry_logs` entry with its start guard (and, if the guard let it move, its carry-rule entry) for
   every executed carry and a start guard for every executed A receive (P-195 registration; `FACT`,
-  `criteria.d42_record`, `d42_online_failures`). `FACT` (code, not in the P-197 or P-198 rows; DISCREPANCIES D-2): a
-  scored record without `online_rules["A7d_c2c"]` also fails NOT_CHECKABLE under "8 thresholds", and every A7d release
-  of a C2c record must carry its `windows` (`criteria.thresholds_in_force`, `_a7d_c2c_failures`).
+  `criteria.d42_record`, `d42_online_failures`). **Decided (O-3 B, ⟦FILL: DECISION_LOG row⟧):** a scored record
+  without `online_rules["A7d_c2c"]` is judged without the C2c consistency checks (as a smoke record); a record that
+  carries it must hold [2.5, 0.6] and every A7d release must carry its `windows` (`criteria.thresholds_in_force`,
+  `_a7d_c2c_failures`). Disclosed: a scored record written by an executor other than the registered C2c executor
+  would then not fail on that ground.
   `FACT` (D42 `d10_rejudge.json`): the six D10 records give the same verdict, failures and reasons with and without the
   D42 registration (no D10 record is a D42 record).
 
diff --git a/experiments/E9_scored_g4/criteria.py b/experiments/E9_scored_g4/criteria.py
index 29a239c..03f9081 100644
--- a/experiments/E9_scored_g4/criteria.py
+++ b/experiments/E9_scored_g4/criteria.py
@@ -548,9 +548,8 @@ def thresholds_in_force(rec: dict) -> list[str]:
         want = {"A2/I1": SIGNALS_ACTIVE, "R2": [R2_AP_MM, R2_N], "A7d": [A7D_WIN_S, A7D_MIN_N],
                 "retry_max_tour": RETRY_MAX_TOUR}
         if "A7d_c2c" in orl:                                  # P-198: the C2c executor records its settings
-            want["A7d_c2c"] = A7D_C2C
-        elif rec.get("scored") is True:                       # P-198 (as P-197 (1)): a scored record without them fails
-            out.append(_f(cid, f"NOT_CHECKABLE: scored record without online_rules[A7d_c2c] (P-198 C2c, {A7D_C2C})"))
+            want["A7d_c2c"] = A7D_C2C                         # O-3 B (FILL: DECISION_LOG row): a record without them
+                                                              # is judged without the C2c checks, scored or not
         for k, v in want.items():
             got = orl.get(k)
             if (list(got) if isinstance(got, (list, tuple)) else got) != v:
````

### R30A_continuity_gate_freeze_step

<!-- patch: R30A_continuity_gate_freeze_step.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..b330fca 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -630,10 +630,13 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
    violation is a compile failure (§2); such a draw is a counted `compile_failure` skip (§3.3 (3), (6); `INFERENCE`
    from P-195's "a violation is a compile failure" and P-183 D6). No scored-list rule, `run.py` check or
    `plan_provenance.py` step re-checks continuity on the hashed plans, and R10's compile arguments do not record the
-   tolerance (a compiler constant, covered by the compiler commit and the unchanged-compiler-files check); the
-   independent JSON gate `pilot_r2/check_plans.py` (G4 no 2π wrap at an A receive, G5 A-chain continuity <= 0.2 rad)
-   is used for the pilot of record only (P-196). Whether scored plans get the same independent gate is open (§9.2;
-   DISCREPANCIES D-9). **Plan provenance at the freeze (decided, P-192 NR2 a; code on `main`, merged in
+   tolerance (a compiler constant, covered by the compiler commit and the unchanged-compiler-files check).
+   **Independent gate at the freeze step (decided, O-4 A, ⟦FILL: DECISION_LOG row⟧; DISCREPANCIES D-9):** the JSON
+   gate `pilot_r2/check_plans.py` (G1-G5: plan binding, allowed tag and stand gate, excluded edges, no 2π wrap at an A
+   receive, A-chain continuity <= 0.2 rad; written from the D40/D42 definitions, not by importing the compiler), used
+   for the pilot of record (P-196), runs with its defaults on every hashed scored plan and every compiled skipped draw
+   after the compile and again at the freeze; its JSON report goes in the freeze log and any failing plan stops the
+   freeze and goes to the user. `check_plans.py` and the `make_trials.py` it imports are frozen paths. **Plan provenance at the freeze (decided, P-192 NR2 a; code on `main`, merged in
    `6b520cf`):** every scored draw and every skipped draw of the list is recompiled at the freeze commit
    with the frozen compiler, as `compile_batch` compiles one sequence, by
    `experiments/E9_scored_g4/plan_provenance.py`; each hashed plan must be byte-identical to the recompiled one
@@ -1609,9 +1612,6 @@ any round-2 record; §0.12, §0.17):**
     a controller change and would void the round-2 pilot (P-199 (2)).
   - **The release-end fail-safe and the scored `A7d_c2c` requirement** (DISCREPANCIES D-1, D-2; O-2, O-3): code
     behaviour not named in P-198; confirm, or record in a DECISION_LOG row.
-  - **Independent continuity gate for scored plans** (DISCREPANCIES D-9; O-4): whether `pilot_r2/check_plans.py`'s
-    wrap and continuity checks (or an equivalent) are applied to the scored list before the freeze, beside the
-    compiler's own P1 check (a scoring-side check, allowed under P-199 (2)).
   - **Compute and wall-time cap** (O-5): whether the pilot of record, the D41 replays, the D46 checks, the P-194
     regression and the D45 injection tests count against the P-187 #18 a cap, and how the scored run's wall time is
     accounted (§6).
diff --git a/experiments/E9_scored_g4/run.py b/experiments/E9_scored_g4/run.py
index 31f9ef8..1a2faae 100644
--- a/experiments/E9_scored_g4/run.py
+++ b/experiments/E9_scored_g4/run.py
@@ -131,6 +131,8 @@ FROZEN_PATHS = [
     "experiments/D28_g4_planner/compile.py",             # the compiler of the scored plans (§2, R3-58; the G-1 c stand
     "experiments/D28_g4_planner/planner.py",             # gate and the module it calls are added with its code, NB1)
     "experiments/E9_scored_g4/plan_provenance.py",       # freeze-time recompile of every scored / skipped draw (P-192 NR2 a)
+    "experiments/E9_scored_g4/pilot_r2/check_plans.py",  # independent plan gate at the freeze step (O-4 A, D-9)
+    "experiments/E9_scored_g4/pilot_r2/make_trials.py",  # imported by check_plans.py (parse_seeds, parse_replace)
     "tests/test_g4_plan_provenance.py",                  # its tests (P-192)
     "experiments/D28_g4_planner/compile_batch.py",       # batch driver of the scored compile (allowed set, k / exclude-ranks)
     "experiments/D33_edge_precheck/precheck.py",         # stand_sweep / StandScene, called by the G-1 c carry stand gate
````

### R30B_continuity_gate_plus_start_check

<!-- patch: R30B_continuity_gate_plus_start_check.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..feb36c5 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -630,10 +630,16 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
    violation is a compile failure (§2); such a draw is a counted `compile_failure` skip (§3.3 (3), (6); `INFERENCE`
    from P-195's "a violation is a compile failure" and P-183 D6). No scored-list rule, `run.py` check or
    `plan_provenance.py` step re-checks continuity on the hashed plans, and R10's compile arguments do not record the
-   tolerance (a compiler constant, covered by the compiler commit and the unchanged-compiler-files check); the
-   independent JSON gate `pilot_r2/check_plans.py` (G4 no 2π wrap at an A receive, G5 A-chain continuity <= 0.2 rad)
-   is used for the pilot of record only (P-196). Whether scored plans get the same independent gate is open (§9.2;
-   DISCREPANCIES D-9). **Plan provenance at the freeze (decided, P-192 NR2 a; code on `main`, merged in
+   tolerance (a compiler constant, covered by the compiler commit and the unchanged-compiler-files check).
+   **Independent gate at the freeze step (decided, O-4 A, ⟦FILL: DECISION_LOG row⟧; DISCREPANCIES D-9):** the JSON
+   gate `pilot_r2/check_plans.py` (G1-G5: plan binding, allowed tag and stand gate, excluded edges, no 2π wrap at an A
+   receive, A-chain continuity <= 0.2 rad; written from the D40/D42 definitions, not by importing the compiler), used
+   for the pilot of record (P-196), runs with its defaults on every hashed scored plan and every compiled skipped draw
+   after the compile and again at the freeze; its JSON report goes in the freeze log and any failing plan stops the
+   freeze and goes to the user. `check_plans.py` and the `make_trials.py` it imports are frozen paths. **Also at every
+   scored start (O-4 B):** `run.py` runs the same gates on every registered plan (`plan_gate_problems`; tag
+   `k8-x568-sg10`, gate 10 mm, ranks 5, 6, 8, 0.2 rad) and refuses the start on any failure;
+   `coverage_coax_L6.json`, which the gate reads, is a frozen path. **Plan provenance at the freeze (decided, P-192 NR2 a; code on `main`, merged in
    `6b520cf`):** every scored draw and every skipped draw of the list is recompiled at the freeze commit
    with the frozen compiler, as `compile_batch` compiles one sequence, by
    `experiments/E9_scored_g4/plan_provenance.py`; each hashed plan must be byte-identical to the recompiled one
@@ -1609,9 +1615,6 @@ any round-2 record; §0.12, §0.17):**
     a controller change and would void the round-2 pilot (P-199 (2)).
   - **The release-end fail-safe and the scored `A7d_c2c` requirement** (DISCREPANCIES D-1, D-2; O-2, O-3): code
     behaviour not named in P-198; confirm, or record in a DECISION_LOG row.
-  - **Independent continuity gate for scored plans** (DISCREPANCIES D-9; O-4): whether `pilot_r2/check_plans.py`'s
-    wrap and continuity checks (or an equivalent) are applied to the scored list before the freeze, beside the
-    compiler's own P1 check (a scoring-side check, allowed under P-199 (2)).
   - **Compute and wall-time cap** (O-5): whether the pilot of record, the D41 replays, the D46 checks, the P-194
     regression and the D45 injection tests count against the P-187 #18 a cap, and how the scored run's wall time is
     accounted (§6).
diff --git a/experiments/E9_scored_g4/run.py b/experiments/E9_scored_g4/run.py
index 31f9ef8..9cd28ef 100644
--- a/experiments/E9_scored_g4/run.py
+++ b/experiments/E9_scored_g4/run.py
@@ -131,6 +131,9 @@ FROZEN_PATHS = [
     "experiments/D28_g4_planner/compile.py",             # the compiler of the scored plans (§2, R3-58; the G-1 c stand
     "experiments/D28_g4_planner/planner.py",             # gate and the module it calls are added with its code, NB1)
     "experiments/E9_scored_g4/plan_provenance.py",       # freeze-time recompile of every scored / skipped draw (P-192 NR2 a)
+    "experiments/E9_scored_g4/pilot_r2/check_plans.py",  # independent plan gate at the freeze step (O-4 A, D-9)
+    "experiments/E9_scored_g4/pilot_r2/make_trials.py",  # imported by check_plans.py (parse_seeds, parse_replace)
+    "experiments/D28_g4_planner/results/coverage_coax_L6.json",  # read by check_plans.py at every start (O-4 B)
     "tests/test_g4_plan_provenance.py",                  # its tests (P-192)
     "experiments/D28_g4_planner/compile_batch.py",       # batch driver of the scored compile (allowed set, k / exclude-ranks)
     "experiments/D33_edge_precheck/precheck.py",         # stand_sweep / StandScene, called by the G-1 c carry stand gate
@@ -419,6 +422,27 @@ def scored_list_problems(doc: dict, plan_root: Path = REPO) -> list[str]:
     return [f"undecided: {u}" for u in SL.undecided()] + SL.list_problems(doc, plan_root)
 
 
+def plan_gate_problems(doc: dict, plan_root: Path = REPO) -> list[str]:
+    """O-4 B: the independent plan gate pilot_r2/check_plans.py (G1-G5, its defaults) on every plan of a scored list, at
+    every scored start (first and resume); it reads only the plan JSON, coverage_coax_L6.json and the D10 plans."""
+    import importlib.util
+    from types import SimpleNamespace
+    spec = importlib.util.spec_from_file_location("g4_check_plans", HERE / "pilot_r2" / "check_plans.py")
+    CP = importlib.util.module_from_spec(spec)
+    spec.loader.exec_module(CP)
+    plans = [json.loads((plan_root / t["plan"]).read_text(encoding="utf-8")) for t in doc["trials"]]
+    qs = CP.start_postures(sorted(CP.D10_PLANS.glob("seq_*.json")))
+    if len(qs) != 1:
+        return [f"plan gate: A start posture not unique over the D10 plans: {sorted(qs)}"]
+    a = SimpleNamespace(allowed_tag="k8-x568-sg10", gate_mm=10.0, tol=0.2)
+    excl = CP.excluded_edges([5, 6, 8])
+    probs = []
+    for t, p in zip(doc["trials"], plans):
+        for g in CP.check_plan(p, t["draw_seed"], list(next(iter(qs))), a, excl)["gates_failed"]:
+            probs.append(f"plan gate {t['exp']}/{t['tid']}: {g}")
+    return probs
+
+
 def key_of(t: dict) -> tuple[str, str]:
     return t["exp"], t["tid"]
 
@@ -1320,7 +1344,7 @@ def _main(a) -> None:
     if doc["mode"] != a.experiment:
         raise Refusal(f"the trials file is a {doc['mode']} list, not {a.experiment}")
     if not smoke:
-        probs = scored_list_problems(doc, REPO)
+        probs = scored_list_problems(doc, REPO) + plan_gate_problems(doc, REPO)     # O-4 B: start-time plan gate
         if probs:
             raise Refusal("refusing scored start: the registered list breaks or lacks its rules (scored_list.py):\n  "
                           + "\n  ".join(probs))
````

### R30C_continuity_compiler_only_disclose

<!-- patch: R30C_continuity_compiler_only_disclose.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..2887dd3 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -632,8 +632,11 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
    `plan_provenance.py` step re-checks continuity on the hashed plans, and R10's compile arguments do not record the
    tolerance (a compiler constant, covered by the compiler commit and the unchanged-compiler-files check); the
    independent JSON gate `pilot_r2/check_plans.py` (G4 no 2π wrap at an A receive, G5 A-chain continuity <= 0.2 rad)
-   is used for the pilot of record only (P-196). Whether scored plans get the same independent gate is open (§9.2;
-   DISCREPANCIES D-9). **Plan provenance at the freeze (decided, P-192 NR2 a; code on `main`, merged in
+   is used for the pilot of record only (P-196). **Decided (O-4 C, ⟦FILL: DECISION_LOG row⟧; DISCREPANCIES D-9):**
+   scored plans get no independent continuity gate; continuity rests on the compiler's own P1 check and on the
+   executor's start guard, which stops a tour with a start discontinuity (a failed trial, never a pass). Disclosed:
+   D40's carry loss came from a compiler-side miss, which a gate sharing the compiler's code cannot catch.
+   **Plan provenance at the freeze (decided, P-192 NR2 a; code on `main`, merged in
    `6b520cf`):** every scored draw and every skipped draw of the list is recompiled at the freeze commit
    with the frozen compiler, as `compile_batch` compiles one sequence, by
    `experiments/E9_scored_g4/plan_provenance.py`; each hashed plan must be byte-identical to the recompiled one
@@ -1609,9 +1612,6 @@ any round-2 record; §0.12, §0.17):**
     a controller change and would void the round-2 pilot (P-199 (2)).
   - **The release-end fail-safe and the scored `A7d_c2c` requirement** (DISCREPANCIES D-1, D-2; O-2, O-3): code
     behaviour not named in P-198; confirm, or record in a DECISION_LOG row.
-  - **Independent continuity gate for scored plans** (DISCREPANCIES D-9; O-4): whether `pilot_r2/check_plans.py`'s
-    wrap and continuity checks (or an equivalent) are applied to the scored list before the freeze, beside the
-    compiler's own P1 check (a scoring-side check, allowed under P-199 (2)).
   - **Compute and wall-time cap** (O-5): whether the pilot of record, the D41 replays, the D46 checks, the P-194
     regression and the D45 injection tests count against the P-187 #18 a cap, and how the scored run's wall time is
     accounted (§6).
````

### R32A_f1_commit_list_adopt

<!-- patch: R32A_f1_commit_list_adopt.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..917dc0a 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -343,12 +343,13 @@ file is unchanged from `e3f58f0` to the pilot commit `e3fa63b`):
     recorded after the first D10 record that changes this text, each with its P-number and the pilot result it
     followed (addendum §4 step C), or "none"; and likewise every entry recorded after the first record of the
     pre-freeze pilot of record⟧.
-    **`PROPOSAL` (self-review 2026-12-18 F1; not decided):** the two lists above are keyed on DECISION_LOG entries, so a
-    commit that changes scoring, verdict, runner or list code without its own entry (for example `c5edce0` on branch
-    `g4-freeze-prep`, which changed when an NR1 NOT PASSED is final) would not appear. Proposed addition at
-    application: every commit from the pilot of record's launch commit (`2276c24`) to the freeze commit that touches a
-    `FROZEN_PATHS` file, from `git log --format="%h %cI %s" 2276c24..FREEZE -- <FROZEN_PATHS>`, each with the
-    DECISION_LOG row or discrepancy item it implements and whether it can raise P(PASS).
+    **Decided (self-review 2026-12-18 F1, ⟦FILL: DECISION_LOG row⟧):** because the two lists above are keyed on
+    DECISION_LOG entries, a commit that changes scoring, verdict, runner or list code without its own entry (for
+    example `c5edce0` on branch `g4-freeze-prep`, which changed when an NR1 NOT PASSED is final) would not appear; so
+    this text also lists every commit from the pilot of record's launch commit (`2276c24`) to the freeze commit that
+    touches a `FROZEN_PATHS` file, from `git log --format="%h %cI %s" 2276c24..FREEZE -- <FROZEN_PATHS>`, each with
+    the DECISION_LOG row or discrepancy item it implements and whether it can raise P(PASS): ⟦FILL: post_pilot_commits
+    — written at application by this rule⟧.
     `FACT` (already known, to be carried into that list): P-192 (NR1 a, NR2 a; scored runs only; the user approved
     before either the user or the assistant had seen a pilot result, but the assistant had read the tail of
     `start2.log`, showing safe stops, before writing the row; P-192's own timing note) and **P-193**, recorded after the D10 results and the D40 RCA
````

### R32B_f1_not_adopted

<!-- patch: R32B_f1_not_adopted.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..527c78f 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -343,12 +343,6 @@ file is unchanged from `e3f58f0` to the pilot commit `e3fa63b`):
     recorded after the first D10 record that changes this text, each with its P-number and the pilot result it
     followed (addendum §4 step C), or "none"; and likewise every entry recorded after the first record of the
     pre-freeze pilot of record⟧.
-    **`PROPOSAL` (self-review 2026-12-18 F1; not decided):** the two lists above are keyed on DECISION_LOG entries, so a
-    commit that changes scoring, verdict, runner or list code without its own entry (for example `c5edce0` on branch
-    `g4-freeze-prep`, which changed when an NR1 NOT PASSED is final) would not appear. Proposed addition at
-    application: every commit from the pilot of record's launch commit (`2276c24`) to the freeze commit that touches a
-    `FROZEN_PATHS` file, from `git log --format="%h %cI %s" 2276c24..FREEZE -- <FROZEN_PATHS>`, each with the
-    DECISION_LOG row or discrepancy item it implements and whether it can raise P(PASS).
     `FACT` (already known, to be carried into that list): P-192 (NR1 a, NR2 a; scored runs only; the user approved
     before either the user or the assistant had seen a pilot result, but the assistant had read the tail of
     `start2.log`, showing safe stops, before writing the row; P-192's own timing note) and **P-193**, recorded after the D10 results and the D40 RCA
````

### R33A_f2_stopped_incomplete_not_passed

<!-- patch: R33A_f2_stopped_incomplete_not_passed.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..427ed80 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1014,7 +1014,10 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   (PASS is then unreachable); since `c5edce0` (branch `g4-freeze-prep`; DISCREPANCIES D-4) `verdict.py` keeps that
   NOT PASSED non-final (pending input `run_stopped`, so PROVISIONAL) until the run has stopped: the start cap is used
   (read from `STARTS.txt`) or the operator states the stop with `--run-stopped compute_cap|abandoned`, recorded in
-  the verdict. The flag never changes a status and never makes an INCOMPLETE run final. The verdict of record is the
+  the verdict. **Decided (F2, ⟦FILL: DECISION_LOG row⟧):** a scored run that stops (compute cap or abandonment,
+  stated with `--run-stopped`) with trials lacking a record and **no** failed record is **NOT PASSED**, final once
+  every other pending input is resolved; the missing records are reported, and no pass rate is reported for it
+  (`verdict.py` `stopped_incomplete`, ⟦FILL: commit⟧). The verdict of record is the
   one run after the run has stopped. (Before NR1, at PF `27a0f2d`, INCOMPLETE took precedence over a failing record, so such a run was not
   final until six starts were used; review 1 NR1.)
 - **PASS**: every scored trial passes (zero tolerance).
diff --git a/experiments/E9_scored_g4/verdict.py b/experiments/E9_scored_g4/verdict.py
index d579aac..1992ccb 100644
--- a/experiments/E9_scored_g4/verdict.py
+++ b/experiments/E9_scored_g4/verdict.py
@@ -16,7 +16,8 @@ Steps (as G2's analyze.py, E8_scored_g2/analyze.py, with G4's split into integri
      missing (review 1 NR1) is shown first in the report; its status follows criteria.FAILED_WHILE_INCOMPLETE_RULE
      (None: undecided, INCOMPLETE and listed as unresolved; "not_passed", P-192 NR1 a: NOT PASSED, final only once
      the run has stopped: MAX_STARTS starts used, or --run-stopped compute_cap|abandoned; until then the pending
-     input "run_stopped" keeps it PROVISIONAL).
+     input "run_stopped" keeps it PROVISIONAL). F2 (⟦FILL: DECISION_LOG row⟧): a scored INCOMPLETE with no failed
+     record becomes NOT PASSED when --run-stopped compute_cap|abandoned is given (stopped_incomplete).
   4. §5.6 / §7.6 (addendum R3-60, review 1 NB3): EVERY selfcheck.py rerun attempt in the registered folder
      RESULTS_DIR/../selfcheck_runs (selfcheck_dir; fixed by the results folder, not chosen by the operator) is read
      for this manifest. A non-identical result, or a folder that does not reconcile with its hash-chained log
@@ -100,7 +101,8 @@ UNRESOLVED_INPUTS = {
 # a judged scored record fails while a trial lacks a record (PASS is no longer reachable); whether the run has stopped is
 # not in the results folder unless the start cap is used up. So that NOT PASSED stays non-final (input "run_stopped")
 # until MAX_STARTS starts are used or the operator states the stop with --run-stopped (DISCREPANCIES D-4 of the rev3
-# candidate). The status itself never changes here; only "final" waits.
+# candidate). Here only "final" waits for that case; F2 (⟦FILL: DECISION_LOG row⟧) changes the status of a scored
+# INCOMPLETE with no failed record to NOT PASSED once --run-stopped is given.
 RUN_STOP_REASONS = ("compute_cap", "abandoned")   # stated by the operator; the start cap is read from STARTS.txt
 RUN_STOPPED_INPUT = ("run_stopped: P-192 NR1 a: NOT PASSED with judged scored record(s) failing while trial(s) lack a "
                      "record is final only once the run has stopped (start cap, compute cap or abandonment); cleared "
@@ -420,8 +422,9 @@ def verdict(out: Path, mode: str = "scored", *, trials_file: Path | None = None,
             list_rules: dict | None = None, run_stopped: str | None = None) -> dict:
     """`registered`: the registered list document (dict) or, for tests, its trial list; `list_rules`: scored_list
     rules (default: the registered ones, scored_list.current_rules()); `run_stopped`: the operator's statement that the
-    run has stopped and why (RUN_STOP_REASONS; P-192 NR1 a), recorded in the verdict; it changes only whether a NOT
-    PASSED reached with records missing can be final, never the status."""
+    run has stopped and why (RUN_STOP_REASONS; P-192 NR1 a), recorded in the verdict; it makes a NOT PASSED reached
+    with records missing final, and (F2, ⟦FILL: DECISION_LOG row⟧) turns a scored INCOMPLETE with no failed record
+    into NOT PASSED (final once nothing else is pending), the missing records reported."""
     out = Path(out)
     if run_stopped is not None and run_stopped not in RUN_STOP_REASONS:
         raise ValueError(f"run_stopped {run_stopped!r} not in {RUN_STOP_REASONS}")
@@ -488,6 +491,13 @@ def verdict(out: Path, mode: str = "scored", *, trials_file: Path | None = None,
         res["failed_while_incomplete"]["run_stopped"] = stopped
         if stopped is None:
             pending["run_stopped"] = RUN_STOPPED_INPUT
+    elif mode == "scored" and res["status"] == "INCOMPLETE" and run_stopped is not None:
+        # F2 (self-review 2026-12-18; ⟦FILL: DECISION_LOG row⟧): a scored run stated stopped (compute cap or
+        # abandonment) with trials lacking a record and no failed record is NOT PASSED, final once nothing else is
+        # pending; it is never reported with a pass rate. The missing trials stay listed in "problems".
+        res["status"] = "NOT PASSED"
+        res["stopped_incomplete"] = {"run_stopped": run_stopped, "n_starts": len(starts),
+                                     "note": "F2: stopped before every trial had a record; NOT PASSED, missing listed"}
     res["unresolved_inputs"] = list(pending.values())
     res["final"] = bool(mode == "scored" and res["runner_frozen"] and not res["unresolved"]
                         and not res["unresolved_inputs"] and res["status"] in ("PASS", "NOT PASSED", "INVALID"))
````

### R33B_f2_incomplete_never_with_pass_rate

<!-- patch: R33B_f2_incomplete_never_with_pass_rate.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..30f440e 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1014,7 +1014,10 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   (PASS is then unreachable); since `c5edce0` (branch `g4-freeze-prep`; DISCREPANCIES D-4) `verdict.py` keeps that
   NOT PASSED non-final (pending input `run_stopped`, so PROVISIONAL) until the run has stopped: the start cap is used
   (read from `STARTS.txt`) or the operator states the stop with `--run-stopped compute_cap|abandoned`, recorded in
-  the verdict. The flag never changes a status and never makes an INCOMPLETE run final. The verdict of record is the
+  the verdict. The flag never changes a status and never makes an INCOMPLETE run final. **Decided (F2 alternative,
+  ⟦FILL: DECISION_LOG row⟧):** a scored run that stops with trials lacking a record and no failed record stays
+  INCOMPLETE (PROVISIONAL) and is reported as "G4 not completed": never as, or beside, a pass rate or a count of
+  passing tours. The verdict of record is the
   one run after the run has stopped. (Before NR1, at PF `27a0f2d`, INCOMPLETE took precedence over a failing record, so such a run was not
   final until six starts were used; review 1 NR1.)
 - **PASS**: every scored trial passes (zero tolerance).
````

### R34A_f3_first_verdict_of_record

<!-- patch: R34A_f3_first_verdict_of_record.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..2f8ffd7 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1015,7 +1015,9 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   NOT PASSED non-final (pending input `run_stopped`, so PROVISIONAL) until the run has stopped: the start cap is used
   (read from `STARTS.txt`) or the operator states the stop with `--run-stopped compute_cap|abandoned`, recorded in
   the verdict. The flag never changes a status and never makes an INCOMPLETE run final. The verdict of record is the
-  one run after the run has stopped. (Before NR1, at PF `27a0f2d`, INCOMPLETE took precedence over a failing record, so such a run was not
+  **first** verdict run after the run has stopped with no pending input (decided, F3, ⟦FILL: DECISION_LOG row⟧);
+  the report lists every file in `verdict_runs/` with its status, inputs and flags, and two runs after the stop with
+  the same inputs and different statuses are reported and make the result INVALID pending review. (Before NR1, at PF `27a0f2d`, INCOMPLETE took precedence over a failing record, so such a run was not
   final until six starts were used; review 1 NR1.)
 - **PASS**: every scored trial passes (zero tolerance).
 - **NOT PASSED**: otherwise.
````

### R38A_d3_c1_only_disclosure

<!-- patch: R38A_d3_c1_only_disclosure.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..40e7c4c 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1969,6 +1969,9 @@ any round-2 record; §0.12, §0.17):**
     rule, a drop on any 0.15 s window mean below 0.11 N with no re-check (`seq_tour.py:367-376`; P-198 does not change it;
     open, §9.2 O-1); `FACT` (committed records, read-only scan 2026-12-18): it armed in no clean record (D10: 33 A7d
     releases, D46: 7) and only in the two TF5 28143 reruns of P-184.
+17. **Fault paths at the frozen code** (P-188 D-3 a; O-8 (2) a, ⟦FILL: DECISION_LOG row⟧): the pre-freeze D-3 fault
+    smoke ran one tour per fault on B's c1 hold only; the straddle fault path, which the scored fault blocks use
+    for one tour each, was not run at the code to be frozen before the scored run.
 
 ## Appendix A. Failure-reason table (P-187 #8 a; order P-188 F-order a; FRP Q2; report only)
 The runner records `OTHER` for a harness exception or a void start (with the traceback or `void_reasons`). For every
````

## Appendix B. Recommended set, one patch against g4-freeze-prep 0f0258a

<!-- patch: REC_freeze_prep_recommended_set.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..a447bba 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -343,12 +343,13 @@ file is unchanged from `e3f58f0` to the pilot commit `e3fa63b`):
     recorded after the first D10 record that changes this text, each with its P-number and the pilot result it
     followed (addendum §4 step C), or "none"; and likewise every entry recorded after the first record of the
     pre-freeze pilot of record⟧.
-    **`PROPOSAL` (self-review 2026-12-18 F1; not decided):** the two lists above are keyed on DECISION_LOG entries, so a
-    commit that changes scoring, verdict, runner or list code without its own entry (for example `c5edce0` on branch
-    `g4-freeze-prep`, which changed when an NR1 NOT PASSED is final) would not appear. Proposed addition at
-    application: every commit from the pilot of record's launch commit (`2276c24`) to the freeze commit that touches a
-    `FROZEN_PATHS` file, from `git log --format="%h %cI %s" 2276c24..FREEZE -- <FROZEN_PATHS>`, each with the
-    DECISION_LOG row or discrepancy item it implements and whether it can raise P(PASS).
+    **Decided (self-review 2026-12-18 F1, ⟦FILL: DECISION_LOG row⟧):** because the two lists above are keyed on
+    DECISION_LOG entries, a commit that changes scoring, verdict, runner or list code without its own entry (for
+    example `c5edce0` on branch `g4-freeze-prep`, which changed when an NR1 NOT PASSED is final) would not appear; so
+    this text also lists every commit from the pilot of record's launch commit (`2276c24`) to the freeze commit that
+    touches a `FROZEN_PATHS` file, from `git log --format="%h %cI %s" 2276c24..FREEZE -- <FROZEN_PATHS>`, each with
+    the DECISION_LOG row or discrepancy item it implements and whether it can raise P(PASS): ⟦FILL: post_pilot_commits
+    — written at application by this rule⟧.
     `FACT` (already known, to be carried into that list): P-192 (NR1 a, NR2 a; scored runs only; the user approved
     before either the user or the assistant had seen a pilot result, but the assistant had read the tail of
     `start2.log`, showing safe stops, before writing the row; P-192's own timing note) and **P-193**, recorded after the D10 results and the D40 RCA
@@ -619,21 +620,27 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
    The start offset and misalignment come from `TR.start_draw(s_i)` as in the development tours.
 2. **All scored plans are planned and compiled before the freeze** (static kinematics only; no simulation of a scored
    plan before the scored run). Each compiled plan becomes a hashed artifact in the manifest with its seed, sequence,
-   cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4). In scored mode
-   `load_trials` checks every hashed plan: each op's recorded clearance (`chosen.clear_m`, per class) against
-   `compile.py`'s 15 mm transit / 10 mm carry thresholds (§2), and each op's edge (`plan.from`/`plan.to`) against the
-   allowed set of §3.1; one check id per claim. `FACT` (printed from `seq_528146.json`, addendum R3-65): carry and
-   receive ops in the pilot plans carry `chosen.clear_m`, `per_class` / `per_class_min`, `from` and `to`; `b_receive`
-   ops have `plan.chosen` = None. Code: not written at PF `27a0f2d` (`run.py` `load_trials`; review 1 NB2 item 7;
-   §10 item 3); `FACT` (grep of `experiments/E9_scored_g4/*.py` at `aea37cc`: no `clear_m` reader) still not written
-   on `main`. **Continuity (P1, P-195):** each scored plan comes from the P1 compiler, for which a continuity
+   cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4). **Plan checks
+   at the freeze step (⟦FILL: DECISION_LOG row⟧; with the continuity gate below):** `pilot_r2/check_plans.py` (a
+   frozen path) runs on every hashed scored plan and every compiled skipped draw, after the compile and again at the
+   freeze; gate G3 refuses a step on an excluded edge of §3.1 (greedy ranks 5, 6, 8) and gate G6 re-applies the
+   compiler's acceptance rules to the recorded values (carry `chosen.clear_m` >= 10 mm, A receive and turn transit
+   `chosen.score_m` >= 15 mm, B receive line check `ok`); its JSON report goes in the freeze log and any failure stops
+   the freeze. `run.py load_trials` does not repeat these checks at a start. `FACT` (committed plans, read
+   2026-12-19): the earlier wording ("each op's `chosen.clear_m` against 15 mm transit / 10 mm carry") did not match
+   the compiler, whose transit rule is on `score_m`; `chosen.clear_m` is 10.9-14.7 mm at A receives and turns in
+   every D10 and PR2 plan, so that check would have refused all 18 committed plans; G6 passes the 12 PR2 plans.
+   **Continuity (P1, P-195):** each scored plan comes from the P1 compiler, for which a continuity
    violation is a compile failure (§2); such a draw is a counted `compile_failure` skip (§3.3 (3), (6); `INFERENCE`
    from P-195's "a violation is a compile failure" and P-183 D6). No scored-list rule, `run.py` check or
    `plan_provenance.py` step re-checks continuity on the hashed plans, and R10's compile arguments do not record the
-   tolerance (a compiler constant, covered by the compiler commit and the unchanged-compiler-files check); the
-   independent JSON gate `pilot_r2/check_plans.py` (G4 no 2π wrap at an A receive, G5 A-chain continuity <= 0.2 rad)
-   is used for the pilot of record only (P-196). Whether scored plans get the same independent gate is open (§9.2;
-   DISCREPANCIES D-9). **Plan provenance at the freeze (decided, P-192 NR2 a; code on `main`, merged in
+   tolerance (a compiler constant, covered by the compiler commit and the unchanged-compiler-files check).
+   **Independent gate at the freeze step (decided, O-4 A, ⟦FILL: DECISION_LOG row⟧; DISCREPANCIES D-9):** the JSON
+   gate `pilot_r2/check_plans.py` (G1-G5: plan binding, allowed tag and stand gate, excluded edges, no 2π wrap at an A
+   receive, A-chain continuity <= 0.2 rad; written from the D40/D42 definitions, not by importing the compiler), used
+   for the pilot of record (P-196), runs with its defaults on every hashed scored plan and every compiled skipped draw
+   after the compile and again at the freeze; its JSON report goes in the freeze log and any failing plan stops the
+   freeze and goes to the user. `check_plans.py` and the `make_trials.py` it imports are frozen paths. **Plan provenance at the freeze (decided, P-192 NR2 a; code on `main`, merged in
    `6b520cf`):** every scored draw and every skipped draw of the list is recompiled at the freeze commit
    with the frozen compiler, as `compile_batch` compiles one sequence, by
    `experiments/E9_scored_g4/plan_provenance.py`; each hashed plan must be byte-identical to the recompiled one
@@ -657,6 +664,10 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
 4. **Stop rule (P-183 D6):** if more than **5 %** of the draws needed for the scored list are excluded or fail to
    compile, the pre-registration does not freeze; the result is reported to the user. `INFERENCE`: the planner-only
    result above (0/1000 excluded) predicts few or none; compile failures are not yet known for the allowed set.
+   **What this means for 30 trials (`FACT`, `scored_list.py` R8):** the fraction is D6-counted skips (excluded +
+   compile failures + `no_eligible_fault_op`) over draws = trials + skipped draws; one skip gives 1/31 = 3.2 % (the
+   list can freeze), two give 2/32 = 6.25 % (it cannot). So the rule admits **at most one** skipped draw in the whole
+   list; stated before any scored draw is compiled (⟦FILL: DECISION_LOG row confirming the reading⟧).
 5. Compile cost (`FACT`, D28 README 3b): median 799 s per plan on 11 workers.
 6. **Skipped-draw reasons (registered, P-187 N-R3-8 a):** `not_plannable` (excluded), `compile_failure`
    (`PLANNER_FAILURE`), `no_eligible_fault_op` (P-187 #13 a; counted in D6's "excluded" count, its reason still listed
@@ -672,10 +683,22 @@ Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by
 ### 3.4 Seeds (block decided by P-183 D3; sub-blocks decided by P-187 #12 a)
 - **Scored block: 33000-33999** (sequence draws 533000-533999, +1000·r for replacements), decided by P-183 D3 after
   the unused-seed search below is **repeated and recorded** at the freeze (not yet done).
+  **Repeat at the freeze (⟦FILL: DECISION_LOG row⟧):** `E9_scored_g4/seed_search.py` over 33000-33999 (draw offset
+  500000, step 1000, `--rmax` ⟦FILL⟧), all branches, with `--ack E9_scored_g4/seed_search_ack.json` and `--own` for
+  the list's own artifacts; JSON record in the freeze log. Acknowledged in advance (before the search is run): the
+  two built-in uses named below (`coverage_x56_533000.json`, `tests/test_g4_criteria.py`) and the planner-only D35
+  cost file `D35_stand_gate/results/gate_cost.json` (draws 533000-533999, cited in §3.1; not a simulation start).
+  Any other STRONG hit fails the search and goes to the user; REVIEW hits are read by hand and listed in the record.
 - **Sub-blocks (decided, P-187 #12 a):** clean tours 33000-33019 in trial order, even seed c1, odd seed straddle;
   fault tours 33500-33509 in the order TF1 c1, TF1 straddle, TF2 c1, ..., TF5 straddle (so G4-2 33500-33501, G4-3
   33502-33503, G4-4 33504-33505, G4-5 33506-33507, G4-6 33508-33509); replacements only by §3.3's draw rule (the seed
   stays, the draw changes). §7.6 re-run trials: 33000 (c1) and 33001 (straddle).
+- **Registered seed list (⟦FILL: DECISION_LOG row⟧):** the input of the list writer is the JSON that
+  `scored_list.py --skeleton` prints at the list's compile commit: every seed, block, hold, fault and re-run key comes
+  from the frozen constants of `scored_list.py` (R1-R9), so it is not stored as a separate file; the filler
+  (`fill_scored_trials.py --seed-list`) refuses a seed list whose fixed fields differ from `scored_list.skeleton()` and
+  fills only `sequence`, `plan`, `fault_op` (and `r` / `draw_seed` for a skipped draw) from the compile. The skeleton
+  printed for the list is kept in the freeze log with its SHA-256.
 - **Registered list:** `E9_scored_g4/scored_trials.json` is a frozen path, written at the freeze. Its rules are
   `E9_scored_g4/scored_list.py` (frozen; rules R1-R9 at PF `27a0f2d`: written in `8cf86da`, parameters set by P-187
   in `b5f5058`, X-1 a in `d5db8b0`; R10 decided by P-192 NR2 a, on `main` since `6b520cf`): R1 every seed in 33000-33999 (P-183 D3); R2 the six blocks G4-1..G4-6,
@@ -842,9 +865,10 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   D10 pilot records (written without them) are judged as before. A record that carries any D42 field must carry all
   three settings, a `carry_logs` entry with its start guard (and, if the guard let it move, its carry-rule entry) for
   every executed carry and a start guard for every executed A receive (P-195 registration; `FACT`,
-  `criteria.d42_record`, `d42_online_failures`). `FACT` (code, not in the P-197 or P-198 rows; DISCREPANCIES D-2): a
-  scored record without `online_rules["A7d_c2c"]` also fails NOT_CHECKABLE under "8 thresholds", and every A7d release
-  of a C2c record must carry its `windows` (`criteria.thresholds_in_force`, `_a7d_c2c_failures`).
+  `criteria.d42_record`, `d42_online_failures`). **Decided (O-3 A, ⟦FILL: DECISION_LOG row⟧; P-197 (1)'s rule
+  extended):** a scored record without `online_rules["A7d_c2c"]` = [2.5, 0.6] fails NOT_CHECKABLE under "8
+  thresholds", and every A7d release of a C2c record must carry its `windows` (`FACT`, code since P-198:
+  `criteria.thresholds_in_force`, `_a7d_c2c_failures`).
   `FACT` (D42 `d10_rejudge.json`): the six D10 records give the same verdict, failures and reasons with and without the
   D42 registration (no D10 record is a D42 record).
 
@@ -1014,8 +1038,13 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   (PASS is then unreachable); since `c5edce0` (branch `g4-freeze-prep`; DISCREPANCIES D-4) `verdict.py` keeps that
   NOT PASSED non-final (pending input `run_stopped`, so PROVISIONAL) until the run has stopped: the start cap is used
   (read from `STARTS.txt`) or the operator states the stop with `--run-stopped compute_cap|abandoned`, recorded in
-  the verdict. The flag never changes a status and never makes an INCOMPLETE run final. The verdict of record is the
-  one run after the run has stopped. (Before NR1, at PF `27a0f2d`, INCOMPLETE took precedence over a failing record, so such a run was not
+  the verdict. **Decided (F2, ⟦FILL: DECISION_LOG row⟧):** a scored run that stops (compute cap or abandonment,
+  stated with `--run-stopped`) with trials lacking a record and **no** failed record is **NOT PASSED**, final once
+  every other pending input is resolved; the missing records are reported, and no pass rate is reported for it
+  (`verdict.py` `stopped_incomplete`, ⟦FILL: commit⟧). The verdict of record is the
+  **first** verdict run after the run has stopped with no pending input (decided, F3, ⟦FILL: DECISION_LOG row⟧);
+  the report lists every file in `verdict_runs/` with its status, inputs and flags, and two runs after the stop with
+  the same inputs and different statuses are reported and make the result INVALID pending review. (Before NR1, at PF `27a0f2d`, INCOMPLETE took precedence over a failing record, so such a run was not
   final until six starts were used; review 1 NR1.)
 - **PASS**: every scored trial passes (zero tolerance).
 - **NOT PASSED**: otherwise.
@@ -1058,16 +1087,16 @@ them with its own copy of the limits. **A trial passes only if all apply.** Zero
   `INFERENCE` (brief §1, updated for G-1 c): about 99 h modelled (D10 about 16.6 h; clean block about 62 h with rank 8
   excluded, about 58 h with it kept; faults about 14 h; re-runs about 6 h). The P-188 D-3 fault smoke tours (about 5-8
   h, §0.15), the scored compile, the freeze selfcheck and the D-5 slow tests are outside the cap (open-decisions brief
-  §4). `FACT`: D10 used 8.95 h wall. **Not decided:** whether the pre-freeze pilot of record (round 2, P-193 (e);
-  about 20-35 h, above), the D41 replays, the D46 checks, the P-194 regression and the D45 injection tests (if
-  approved; D45 `DESIGN.md` estimates 130 trials, about 42 h on a quiet host, `INFERENCE`) count against this cap
-  (§9.2). `FACT` (`run.py` `COMPUTE_CAP_H` = 120.0, `D10_COMPUTE_H` = None, `compute_line`; `b5f5058`): a scored start
-  logs "compute used" = `D10_COMPUTE_H` (None counts as 0, and the line says so) plus the summed `wall_s` of the run's
-  records over all starts (tours lost to an interruption and time between tours are not counted, so a lower bound)
-  against 120 h, at the start and after each record; above the cap the line reads STOP-AND-REPORT and the operator
-  stops the run; the runner does not stop itself. The pilot of record is not in the sum. `D10_COMPUTE_H` is to be set
-  at the freeze (8.95 h by `d10_pilot_final.md` section c, `FACT`); how the other runs above are counted is open
-  (§9.2 O-5).
+  §4). `FACT`: D10 used 8.95 h wall. **Decided (O-5 A, ⟦FILL: DECISION_LOG row⟧, as P-187 #18 a reads):** only the
+  D10 pilot and the scored run count against the cap; the pre-freeze pilot of record (round 2), the D41 replays, the
+  D46 checks, the P-194 regression, the D-3 smoke tours and the D45 injection tests (if approved) are reported with
+  their wall time but not counted. `run.py` `COMPUTE_CAP_H` = 120.0, `D10_COMPUTE_H` = 8.95 (⟦FILL: freeze
+  commit⟧), `compute_line`: a scored start logs "compute used" = `D10_COMPUTE_H` plus the summed `wall_s` of the
+  run's records over all starts (tours lost to an interruption and time between tours are not counted, so a lower
+  bound) against 120 h, at the start and after each record; above the cap the line reads STOP-AND-REPORT and the
+  operator stops the run; the runner does not stop itself. With the result, the report also gives the elapsed time
+  from the first STARTS line to the last record (reported only). Budget left for the scored run: about 111 h of
+  record wall time against about 82 h modelled (`INFERENCE`).
 
 **Zero-failure design:** PASS requires 0 failures in N_clean tours. With 0/N the one-sided 95 % upper bound on the
 per-tour failure rate is 1 − 0.05^(1/N) (rule of three: 3/N). Per-turn and per-handoff bounds would assume
@@ -1165,7 +1194,12 @@ implements only this policy (`void_policy: "fail"`). `FACT`: no void start in D2
 - Before a resume, leftover workers are stopped; in-flight temporary files of manifest trials move to `_interrupted/`;
   records without a ledger line are reconciled; every start logs the records present.
 - Each STARTS line carries the SHA-256 of `MANIFEST.json` and of the previous STARTS content. `STARTS.txt`,
-  `LEDGER.txt` and `MANIFEST.json` are committed after the run, as G2's results were. `FACT`: the two SHA-256 fields
+  `LEDGER.txt` and `MANIFEST.json` are committed after the run, as G2's results were. **Launch and logs
+  (⟦FILL: DECISION_LOG row⟧):** every start is made by `E9_scored_g4/run_scored.sh` with
+  `G4_FREEZE_COMMIT` = the freeze commit named in the freeze row (the launcher refuses a start whose frozen paths
+  differ from it); each start's output goes to `E9_scored_g4/scored_logs/start<k>.log` (last line `start<k> exit N`),
+  with `HEAD_at_launch.txt` and `RUN_DONE`; the folder is committed with the records and is part of the reported
+  run. `FACT`: the two SHA-256 fields
   were not in PF `27a0f2d` (`run.py` start logging, `integrity.starts_problems`; review 1 NB2 item 6); they are on
   `main` (`run.py`/`integrity.py` `CHAIN_KEYS` = `manifest_sha256`, `prev_starts_sha256`; merged `6b520cf`).
 - **Shared machine (P-185 (3); replaces "no other WSL jobs"):** the other project's WSL jobs keep running.
@@ -1336,11 +1370,10 @@ Every run is kept as `verdict_runs/VERDICT_<UTC %Y%m%dT%H%M%S.%fZ>.md/.json` in
   F1/F2/P1/P2/P4 (`04365de`, P-194) and after C2c (`3d5f039`, D46).
 
 ### 7.7 No hidden reset (evidence)
-- edit audit and model audit per record (§5.1); magnet step counting (§5.1); a test checks that the scored worker's
-  `arm.sim` is `AuditedSim` with `violations` and `numerical_failures` (`FACT`: both are read with `getattr(…, [])`,
-  `seq_tour.py:128, 164`, so a missing audit would silently read as "none"; the test is not in PF `27a0f2d`, review 1
-  NB2 item 8; `FACT`: no `AuditedSim` test of the scored worker found in `tests/` on `main` `aea37cc` by grep; still
-  open);
+- edit audit and model audit per record (§5.1); magnet step counting (§5.1). **Disclosed (waived,
+  ⟦FILL: DECISION_LOG row⟧; review 1 NB2 item 8):** no test checks that the scored worker's `arm.sim` is
+  `AuditedSim` with `violations` and `numerical_failures`; both are read with `getattr(…, [])` (`seq_tour.py:128,
+  164`), so a missing audit would read as "none";
 - `indep_check.py` re-run at the frozen code (`FACT`: d.ctrl hash identical on 193,262 steps and 7 online decisions
   equal, with every audit reader corrupted, at `2b07614`, at the P-184 code (`ec99c3d`) and at the merged P-185 code,
   whose clean ctrl hashes equal the P-184 clean run (`460cec1`)); under the zero-diff rule (§10 item 5, P-187 #14 a)
@@ -1607,11 +1640,8 @@ any round-2 record; §0.12, §0.17):**
     takes the C2c re-check. `FACT` (read-only scan of the committed records): the watch armed in no clean tour record
     (D10: 33 A7d releases, 0 watch entries; D46: 7, 0), only in the two TF5 28143 reruns (P-184). A change would be
     a controller change and would void the round-2 pilot (P-199 (2)).
-  - **The release-end fail-safe and the scored `A7d_c2c` requirement** (DISCREPANCIES D-1, D-2; O-2, O-3): code
-    behaviour not named in P-198; confirm, or record in a DECISION_LOG row.
-  - **Independent continuity gate for scored plans** (DISCREPANCIES D-9; O-4): whether `pilot_r2/check_plans.py`'s
-    wrap and continuity checks (or an equivalent) are applied to the scored list before the freeze, beside the
-    compiler's own P1 check (a scoring-side check, allowed under P-199 (2)).
+  - **The release-end fail-safe** (DISCREPANCIES D-1; O-2): code behaviour not named in P-198; confirm, or record in
+    a DECISION_LOG row. (The scored `A7d_c2c` requirement, D-2 / O-3, is decided: §5.1.)
   - **Compute and wall-time cap** (O-5): whether the pilot of record, the D41 replays, the D46 checks, the P-194
     regression and the D45 injection tests count against the P-187 #18 a cap, and how the scored run's wall time is
     accounted (§6).
@@ -1683,8 +1713,9 @@ any round-2 record; §0.12, §0.17):**
    (`f693bb7`, `eeef734`: NR2, decided by P-192); runner side (NB2 items 2-6: `FROZEN_PATHS` and coverage roots, the
    opened-files test `tests/test_g4_opened_files.py`, `mem_wait` in scored mode, thread pins, the `-O` refusal, the
    STARTS hash chain).
-   **Open** (review 1 NB1, NB2): scored-mode plan checks, clearances and allowed edges (§3.3 (2); `FACT`: not found on
-   `main`); the `AuditedSim` test (§7.7; `FACT`: not found on `main`); the
+   **Moved to the freeze step** (review 1 NB1, NB2 item 7; ⟦FILL: DECISION_LOG row⟧): plan checks of clearances and
+   excluded edges, `check_plans.py` G3 and G6 (§3.3 (2)). **Waived** (NB2 item 8): the `AuditedSim` test, disclosed
+   in §7.7. **Open:** the
    final frozen-path list at the freeze review; tests per §7.8 (D-5 a); review of everything merged since PF
    `27a0f2d`.
    **Done on branch `g4-freeze-prep` (`c5edce0`, not merged; scoring/report code and docstrings only, allowed under
@@ -1969,6 +2000,9 @@ any round-2 record; §0.12, §0.17):**
     rule, a drop on any 0.15 s window mean below 0.11 N with no re-check (`seq_tour.py:367-376`; P-198 does not change it;
     open, §9.2 O-1); `FACT` (committed records, read-only scan 2026-12-18): it armed in no clean record (D10: 33 A7d
     releases, D46: 7) and only in the two TF5 28143 reruns of P-184.
+17. **Fault paths at the frozen code** (P-188 D-3 a; O-8 (2) a, ⟦FILL: DECISION_LOG row⟧): the pre-freeze D-3 fault
+    smoke ran one tour per fault on B's c1 hold only; the straddle fault path, which the scored fault blocks use
+    for one tour each, was not run at the code to be frozen before the scored run.
 
 ## Appendix A. Failure-reason table (P-187 #8 a; order P-188 F-order a; FRP Q2; report only)
 The runner records `OTHER` for a harness exception or a void start (with the traceback or `void_reasons`). For every
diff --git a/experiments/E9_scored_g4/pilot_r2/check_plans.py b/experiments/E9_scored_g4/pilot_r2/check_plans.py
index 7c85c4f..a31b17a 100644
--- a/experiments/E9_scored_g4/pilot_r2/check_plans.py
+++ b/experiments/E9_scored_g4/pilot_r2/check_plans.py
@@ -12,6 +12,10 @@ the gate does not run the code it checks). Per seed (draw = seed + 500000, plan
      qA_start and a carry's first waypoint must equal A's posture; an A receive's last transit waypoint must equal its
      q_app; after an A receive A is at q_grasp unwound to q_app (whole turns on J1/J3/J5/J7), after a carry at its last
      waypoint
+  G6 recorded clearances meet the compiler's acceptance rules (scored-list §3.3 (2); readiness gap G2 option C):
+     every carry's chosen clear_m >= 10 mm (D26 tour_plan.CARRY_MIN_CLEAR), every A receive's and turn's chosen
+     transit score_m >= 15 mm (D26 transit.MIN_CLEAR; score_m, not clear_m, is the transit criterion), every B
+     receive's line check ok (constants copied, not imported)
 Also reported (not gates): handoffs, A->B handoffs (b_receive), E_z A->B handoffs (b_receive whose A grasp is n+z, i.e.
 A approaching from above; checked against D40's recorded A approach axis on all 34 D10 A->B rows), carries, turns,
 the D28 wall model (375 s per handoff or reorient + 470 s per turn; select_dev.py).
@@ -43,6 +47,27 @@ COVERAGE = REPO / "experiments" / "D28_g4_planner" / "results" / "coverage_coax_
 D10_PLANS = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "pilot_d10"
 WRAP_JOINTS = (0, 2, 4, 6)
 WALL_HANDOFF_S, WALL_TURN_S = 375, 470
+CARRY_MIN_CLEAR_M, TRANSIT_MIN_CLEAR_M = 0.010, 0.015   # G6: copies of tour_plan.CARRY_MIN_CLEAR, transit.MIN_CLEAR
+
+
+def clearance_problems(ops) -> list:
+    """G6: ops whose recorded chosen values fail the compiler's acceptance rules (op index, kind, value)."""
+    bad = []
+    for i, o in enumerate(ops):
+        pl = o.get("plan") or {}
+        c = pl.get("chosen")
+        if o["op"] == "carry":
+            v = (c or {}).get("clear_m")
+            if not isinstance(v, (int, float)) or v < CARRY_MIN_CLEAR_M:
+                bad.append({"op": i, "kind": "carry", "clear_m": v})
+        elif o["op"] in ("a_receive", "turn") and isinstance(c, dict) and "score_m" in c:
+            if not isinstance(c["score_m"], (int, float)) or c["score_m"] < TRANSIT_MIN_CLEAR_M:
+                bad.append({"op": i, "kind": o["op"], "score_m": c["score_m"]})
+        elif o["op"] == "a_receive":
+            bad.append({"op": i, "kind": "a_receive", "score_m": None})
+        elif o["op"] == "b_receive" and pl.get("ok") is not True:
+            bad.append({"op": i, "kind": "b_receive", "ok": pl.get("ok")})
+    return bad
 
 
 def _edge_key(e) -> tuple:
@@ -123,7 +148,10 @@ def check_plan(p: dict, draw: int, qA0, a, excl: dict) -> dict:
         fails.append(f"G4 wrap mismatch at A receives: {mism}")
     if viol:
         fails.append(f"G5 continuity violations: {viol}")
-    ho = [o for o in ops if o["op"] in ("b_receive", "a_receive")]
+    clr = clearance_problems(ops)
+    if clr:
+        fails.append(f"G6 recorded clearances below the compiler's rules: {clr}")
+    ho =[o for o in ops if o["op"] in ("b_receive", "a_receive")]
     ab = [o for o in ops if o["op"] == "b_receive"]
     ez = [i for i, o in enumerate(ops) if o["op"] == "b_receive" and ":n+z:" in o.get("A_gid", "")]
     n_turn = sum(o["op"] == "turn" for o in ops)
diff --git a/experiments/E9_scored_g4/run.py b/experiments/E9_scored_g4/run.py
index 31f9ef8..2d82d80 100644
--- a/experiments/E9_scored_g4/run.py
+++ b/experiments/E9_scored_g4/run.py
@@ -131,6 +131,8 @@ FROZEN_PATHS = [
     "experiments/D28_g4_planner/compile.py",             # the compiler of the scored plans (§2, R3-58; the G-1 c stand
     "experiments/D28_g4_planner/planner.py",             # gate and the module it calls are added with its code, NB1)
     "experiments/E9_scored_g4/plan_provenance.py",       # freeze-time recompile of every scored / skipped draw (P-192 NR2 a)
+    "experiments/E9_scored_g4/pilot_r2/check_plans.py",  # independent plan gate at the freeze step (O-4 A, D-9)
+    "experiments/E9_scored_g4/pilot_r2/make_trials.py",  # imported by check_plans.py (parse_seeds, parse_replace)
     "tests/test_g4_plan_provenance.py",                  # its tests (P-192)
     "experiments/D28_g4_planner/compile_batch.py",       # batch driver of the scored compile (allowed set, k / exclude-ranks)
     "experiments/D33_edge_precheck/precheck.py",         # stand_sweep / StandScene, called by the G-1 c carry stand gate
@@ -220,8 +222,9 @@ RUNNER_FAILURE_REASON = "OTHER"                      # P-187 #8 a: the reason th
 SCORED_WORKERS = 1                                   # P-187 #15 a (P-183 D11): scored tours run one at a time
 COMPUTE_CAP_H = 120.0                                # P-187 #18 a: about 5 machine-days for the D10 pilot plus scored G4
                                                      # incl. resumes; a stop-and-report trigger, not a target
-D10_COMPUTE_H = None                                 # the D10 pilot's compute (h; its records' wall_s summed), counted
-                                                     # toward COMPUTE_CAP_H; set at the freeze (None: counted as 0, said)
+D10_COMPUTE_H = 8.95                                 # the D10 pilot's compute (h; its records' wall_s summed), counted
+                                                     # toward COMPUTE_CAP_H (D36 d10_pilot_final.md section c; O-5 A,
+                                                     # ⟦FILL: DECISION_LOG row⟧: no other G4 run is counted)
 STOP_POINTS = ("after_array_tmp", "after_array_link", "after_tmp", "after_link", "after_ledger")
 
 
diff --git a/experiments/E9_scored_g4/scored_list.py b/experiments/E9_scored_g4/scored_list.py
index 6bf9603..ca6aff5 100644
--- a/experiments/E9_scored_g4/scored_list.py
+++ b/experiments/E9_scored_g4/scored_list.py
@@ -60,9 +60,9 @@ P-187 (2026-12-11/12) every rule parameter is decided; the mechanism stays for a
 the decided config values, R10's registered provenance). The fields the compile step (critical path step 7) fills in
 are None: each trial's sequence, plan and fault_op (and r / draw_seed change only for a skipped draw), each provenance
 entry's compiler_commit, args allowed_tag and note. The config carries the decided values: min_free_mem_gb 2.0
-(P-193: the P-186 (2) rule applied to the D10 pilot's peak RSS, read mechanically as P-188 MEM a; whether the round-2
-pilot of record re-derives it is still open, P-199, and a different value would be set here) and min_free_disk_gb 5.0
-(P-189). It writes no file and compiles nothing; scored_trials.json is written at the freeze.
+(P-200 (2): max(2.0, 1.5 P) rounded up to 0.5 GB, P = the round-2 pilot of record's peak RSS, read mechanically by
+pr2_mem_threshold.py; P-193 gave 2.0 from the D10 pilot; a value above 2.0 is set here only with its DECISION_LOG
+row) and min_free_disk_gb 5.0 (P-189). It writes no file and compiles nothing; scored_trials.json is written at the freeze.
 
 Usage (WSL, repo root): python experiments/E9_scored_g4/scored_list.py [FILE] [--plan-root DIR]
                         python experiments/E9_scored_g4/scored_list.py --skeleton     (prints the skeleton as JSON)
@@ -508,8 +508,8 @@ def provenance_problems(doc: dict, plan_root: Path, reg: dict) -> list[str]:
 
 # ---- the expected list (input of the compile step; no plan is compiled here) -----------------------------------------
 SKELETON_CONFIG = {            # the scored list's config as decided so far (run.py config_problems checks the list's)
-    "min_free_mem_gb": 2.0,    # P-193 (P-186 (2) rule on the D10 peak RSS 1138 MB; P-188 MEM a); re-derivation from
-                               # the round-2 pilot of record is open (P-199): change here only by a DECISION_LOG row
+    "min_free_mem_gb": 2.0,    # P-200 (2): the rule on the round-2 pilot of record's peak RSS (pr2_mem_threshold.py;
+                               # P-193 gave 2.0 on D10); a higher value only with its DECISION_LOG row
     "min_free_disk_gb": 5.0,   # P-189 (FRP recommendation; about 1.1 GB needed for 30 tours + 2 re-runs)
     "void_policy": "fail",     # P-183 D5
     "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},   # P-187 #8 a
diff --git a/experiments/E9_scored_g4/seed_search_ack.json b/experiments/E9_scored_g4/seed_search_ack.json
new file mode 100644
index 0000000..fe53489
--- /dev/null
+++ b/experiments/E9_scored_g4/seed_search_ack.json
@@ -0,0 +1,5 @@
+[
+ {"path": "experiments/D35_stand_gate/results/gate_cost.json",
+  "note": "planner-only draws 533000-533999 (D35 §4 (a) gate cost, rank 8 excluded vs kept); not a simulation start",
+  "source": "PREREG_REV3_CANDIDATE.md §3.1 'Eligible set'; acknowledged before the freeze search by FILL: DECISION_LOG row"}
+]
diff --git a/experiments/E9_scored_g4/verdict.py b/experiments/E9_scored_g4/verdict.py
index d579aac..1992ccb 100644
--- a/experiments/E9_scored_g4/verdict.py
+++ b/experiments/E9_scored_g4/verdict.py
@@ -16,7 +16,8 @@ Steps (as G2's analyze.py, E8_scored_g2/analyze.py, with G4's split into integri
      missing (review 1 NR1) is shown first in the report; its status follows criteria.FAILED_WHILE_INCOMPLETE_RULE
      (None: undecided, INCOMPLETE and listed as unresolved; "not_passed", P-192 NR1 a: NOT PASSED, final only once
      the run has stopped: MAX_STARTS starts used, or --run-stopped compute_cap|abandoned; until then the pending
-     input "run_stopped" keeps it PROVISIONAL).
+     input "run_stopped" keeps it PROVISIONAL). F2 (⟦FILL: DECISION_LOG row⟧): a scored INCOMPLETE with no failed
+     record becomes NOT PASSED when --run-stopped compute_cap|abandoned is given (stopped_incomplete).
   4. §5.6 / §7.6 (addendum R3-60, review 1 NB3): EVERY selfcheck.py rerun attempt in the registered folder
      RESULTS_DIR/../selfcheck_runs (selfcheck_dir; fixed by the results folder, not chosen by the operator) is read
      for this manifest. A non-identical result, or a folder that does not reconcile with its hash-chained log
@@ -100,7 +101,8 @@ UNRESOLVED_INPUTS = {
 # a judged scored record fails while a trial lacks a record (PASS is no longer reachable); whether the run has stopped is
 # not in the results folder unless the start cap is used up. So that NOT PASSED stays non-final (input "run_stopped")
 # until MAX_STARTS starts are used or the operator states the stop with --run-stopped (DISCREPANCIES D-4 of the rev3
-# candidate). The status itself never changes here; only "final" waits.
+# candidate). Here only "final" waits for that case; F2 (⟦FILL: DECISION_LOG row⟧) changes the status of a scored
+# INCOMPLETE with no failed record to NOT PASSED once --run-stopped is given.
 RUN_STOP_REASONS = ("compute_cap", "abandoned")   # stated by the operator; the start cap is read from STARTS.txt
 RUN_STOPPED_INPUT = ("run_stopped: P-192 NR1 a: NOT PASSED with judged scored record(s) failing while trial(s) lack a "
                      "record is final only once the run has stopped (start cap, compute cap or abandonment); cleared "
@@ -420,8 +422,9 @@ def verdict(out: Path, mode: str = "scored", *, trials_file: Path | None = None,
             list_rules: dict | None = None, run_stopped: str | None = None) -> dict:
     """`registered`: the registered list document (dict) or, for tests, its trial list; `list_rules`: scored_list
     rules (default: the registered ones, scored_list.current_rules()); `run_stopped`: the operator's statement that the
-    run has stopped and why (RUN_STOP_REASONS; P-192 NR1 a), recorded in the verdict; it changes only whether a NOT
-    PASSED reached with records missing can be final, never the status."""
+    run has stopped and why (RUN_STOP_REASONS; P-192 NR1 a), recorded in the verdict; it makes a NOT PASSED reached
+    with records missing final, and (F2, ⟦FILL: DECISION_LOG row⟧) turns a scored INCOMPLETE with no failed record
+    into NOT PASSED (final once nothing else is pending), the missing records reported."""
     out = Path(out)
     if run_stopped is not None and run_stopped not in RUN_STOP_REASONS:
         raise ValueError(f"run_stopped {run_stopped!r} not in {RUN_STOP_REASONS}")
@@ -488,6 +491,13 @@ def verdict(out: Path, mode: str = "scored", *, trials_file: Path | None = None,
         res["failed_while_incomplete"]["run_stopped"] = stopped
         if stopped is None:
             pending["run_stopped"] = RUN_STOPPED_INPUT
+    elif mode == "scored" and res["status"] == "INCOMPLETE" and run_stopped is not None:
+        # F2 (self-review 2026-12-18; ⟦FILL: DECISION_LOG row⟧): a scored run stated stopped (compute cap or
+        # abandonment) with trials lacking a record and no failed record is NOT PASSED, final once nothing else is
+        # pending; it is never reported with a pass rate. The missing trials stay listed in "problems".
+        res["status"] = "NOT PASSED"
+        res["stopped_incomplete"] = {"run_stopped": run_stopped, "n_starts": len(starts),
+                                     "note": "F2: stopped before every trial had a record; NOT PASSED, missing listed"}
     res["unresolved_inputs"] = list(pending.values())
     res["final"] = bool(mode == "scored" and res["runner_frozen"] and not res["unresolved"]
                         and not res["unresolved_inputs"] and res["status"] in ("PASS", "NOT PASSED", "INVALID"))
````

## Appendix C. Tests for the recommended set, one patch against g4-freeze-prep 0f0258a with Appendix B applied

`PROPOSAL`, validated in a throwaway clone (section 4.1). What it changes:
- `tests/test_g4_verdict.py`: `test_run_stopped_never_changes_a_status_or_makes_an_incomplete_run_final` (`:286-300`
  at `0f0258a`), which asserts the behaviour R33A removes, is replaced by
  `test_run_stopped_makes_a_stopped_incomplete_run_with_no_failed_record_a_final_not_passed` (without the flag:
  INCOMPLETE, not final; with `compute_cap` and with `abandoned`: NOT PASSED, final, `stopped_incomplete` recorded,
  the missing trial still in `problems` and the report, no `failed_while_incomplete`, no `run_stopped` input pending,
  exit code 1). New: `test_stopped_incomplete_is_scored_only_and_waits_for_every_other_pending_input` (a stopped
  INCOMPLETE with the §7.6 input pending is NOT PASSED but PROVISIONAL; a failing record plus a missing record stays
  on the NR1 path; a smoke run stays INCOMPLETE with the flag; a complete scored PASS stays PASS). A shared helper
  `_incomplete_scored` builds the run.
- `tests/test_g4_check_plans.py` (new, 22 tests): the G6 constants equal `tour_plan.CARRY_MIN_CLEAR` and
  `transit.MIN_CLEAR` (read from source, not imported) and `compile.py` accepts transits on `score_m`; a synthetic
  plan passes G1-G6; 14 single-value edits each give exactly the expected G6 finding or none (both thresholds
  inclusive; missing, non-numeric and `None` values; a turn without a transit is not checked; a low A-receive
  `clear_m` with `score_m` >= 15 mm is not a finding); findings in op order; `main()` exit 0 / 1 on a synthetic plan
  folder; the 18 committed plans (JSON only) all meet G6 while each has a transit op with `clear_m` < 15 mm <=
  `score_m` (the E1 finding); `main()` on the 12 PR2 plans exits 0 and reproduces every row of the committed
  `pilot_r2/plan_check.json`; on the 6 D10 plans it exits 1 with only G2-G5 findings (section 4.1); loading
  `check_plans.py` binds this runner even if another `run` / `make_trials` module is cached, and restores
  `sys.path` and `sys.modules`.
- `experiments/E9_scored_g4/run.py`: `tests/test_g4_check_plans.py` added to `FROZEN_PATHS` beside
  `check_plans.py` (R30A makes the gate frozen; its tests are frozen with it, as `tests/test_g4_plan_provenance.py`
  is with `plan_provenance.py`). The frozen-path closure test then scans it (it passes: section 4.1).
- `experiments/E9_scored_g4/pilot_r2/check_plans.py`: restores the space Appendix B dropped in `ho = [...]`
  (cosmetic; after B and C the line is as at `0f0258a`).

<!-- patch: REC_tests_appendix_C.patch base: g4-freeze-prep 0f0258a + Appendix B -->
````diff
diff --git a/experiments/E9_scored_g4/pilot_r2/check_plans.py b/experiments/E9_scored_g4/pilot_r2/check_plans.py
index a31b17a..83959fe 100644
--- a/experiments/E9_scored_g4/pilot_r2/check_plans.py
+++ b/experiments/E9_scored_g4/pilot_r2/check_plans.py
@@ -151,7 +151,7 @@ def check_plan(p: dict, draw: int, qA0, a, excl: dict) -> dict:
     clr = clearance_problems(ops)
     if clr:
         fails.append(f"G6 recorded clearances below the compiler's rules: {clr}")
-    ho =[o for o in ops if o["op"] in ("b_receive", "a_receive")]
+    ho = [o for o in ops if o["op"] in ("b_receive", "a_receive")]
     ab = [o for o in ops if o["op"] == "b_receive"]
     ez = [i for i, o in enumerate(ops) if o["op"] == "b_receive" and ":n+z:" in o.get("A_gid", "")]
     n_turn = sum(o["op"] == "turn" for o in ops)
diff --git a/experiments/E9_scored_g4/run.py b/experiments/E9_scored_g4/run.py
index 2d82d80..6cb8858 100644
--- a/experiments/E9_scored_g4/run.py
+++ b/experiments/E9_scored_g4/run.py
@@ -133,6 +133,7 @@ FROZEN_PATHS = [
     "experiments/E9_scored_g4/plan_provenance.py",       # freeze-time recompile of every scored / skipped draw (P-192 NR2 a)
     "experiments/E9_scored_g4/pilot_r2/check_plans.py",  # independent plan gate at the freeze step (O-4 A, D-9)
     "experiments/E9_scored_g4/pilot_r2/make_trials.py",  # imported by check_plans.py (parse_seeds, parse_replace)
+    "tests/test_g4_check_plans.py",                      # its G6 tests (E1C), frozen with it (R-30 A)
     "tests/test_g4_plan_provenance.py",                  # its tests (P-192)
     "experiments/D28_g4_planner/compile_batch.py",       # batch driver of the scored compile (allowed set, k / exclude-ranks)
     "experiments/D33_edge_precheck/precheck.py",         # stand_sweep / StandScene, called by the G-1 c carry stand gate
diff --git a/tests/test_g4_check_plans.py b/tests/test_g4_check_plans.py
new file mode 100644
index 0000000..782b832
--- /dev/null
+++ b/tests/test_g4_check_plans.py
@@ -0,0 +1,223 @@
+"""Tests for experiments/E9_scored_g4/pilot_r2/check_plans.py gate G6: recorded clearances against the compiler's
+acceptance rules (G4 freeze-edit proposal E1C, readiness gap G2 option C, run at the freeze step with R-30 A).
+JSON only: no MuJoCo, no compiling, no controller import. The synthetic plans are test values, not registered draws;
+the committed round-2 pilot (PR2) and D10 plan files are read, never written.
+"""
+from __future__ import annotations
+
+import argparse
+import ast
+import importlib
+import importlib.util
+import json
+import sys
+from pathlib import Path
+
+import pytest
+
+REPO = Path(__file__).resolve().parents[1]
+if str(REPO) not in sys.path:
+    sys.path.insert(0, str(REPO))
+R = importlib.import_module("experiments.E9_scored_g4.run")
+CHECK_PLANS = REPO / "experiments" / "E9_scored_g4" / "pilot_r2" / "check_plans.py"
+PR2_CHECK = REPO / "experiments" / "E9_scored_g4" / "pilot_r2" / "plan_check.json"
+COMPILED = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled"
+PR2_PLANS = COMPILED / "pilot_r2"
+D10_PLANS = COMPILED / "pilot_d10"
+TOUR_PLAN_SRC = REPO / "experiments" / "D26_handoff_pilot" / "tour_plan.py"     # read as text, never imported
+TRANSIT_SRC = REPO / "experiments" / "D26_handoff_pilot" / "transit.py"         # read as text, never imported
+COMPILE_SRC = REPO / "experiments" / "D28_g4_planner" / "compile.py"            # read as text, never imported
+PR2_SEEDS, D10_SEEDS = "28151-28162", "28145-28150"
+
+
+def _load():
+    """check_plans.py imports `run` and `make_trials` as top-level names from its own folders. Another test file may
+    have left modules of those names in sys.modules (E8's run.py, pilot_d10's make_trials.py), so the load binds this
+    runner and check_plans' own make_trials, then restores sys.path and sys.modules."""
+    saved_path, saved = list(sys.path), {k: sys.modules.get(k) for k in ("run", "make_trials")}
+    sys.modules["run"] = R
+    sys.modules.pop("make_trials", None)
+    try:
+        spec = importlib.util.spec_from_file_location("g4_check_plans", CHECK_PLANS)
+        mod = importlib.util.module_from_spec(spec)
+        spec.loader.exec_module(mod)
+    finally:
+        sys.path[:] = saved_path
+        for k, v in saved.items():
+            if v is None:
+                sys.modules.pop(k, None)
+            else:
+                sys.modules[k] = v
+    return mod
+
+
+CP = _load()
+G6 = "G6 recorded clearances below the compiler's rules: "
+
+
+def _const(path: Path, name: str) -> float:
+    """A module-level `NAME = <literal>` read from source (the D26 modules are not imported here)."""
+    for node in ast.parse(path.read_text(encoding="utf-8")).body:
+        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
+            return ast.literal_eval(node.value)
+    raise AssertionError(f"{name} not found in {path}")
+
+
+def _qa0() -> list:
+    qs = CP.start_postures(sorted(D10_PLANS.glob("seq_*.json")))
+    assert len(qs) == 1, qs
+    return list(next(iter(qs)))
+
+
+def _plan(draw: int, q0) -> dict:
+    """A synthetic plan passing G1-G6: A receive (transit q0 -> q_app, grasp), B receive, a turn without a transit
+    (chosen has no score_m, as 30 of the 72 PR2 turn ops), a turn with a transit, a carry from A's grasp posture."""
+    qa = [x + 0.1 for x in q0]
+    qg = [x + 0.15 for x in q0]
+    return {"meta": {"seed": draw, "moves": R.scramble_string(draw), "allowed": "tag"},
+            "carry_stand_gate_mm": 10.0, "steps": [], "fail": None,
+            "ops": [{"op": "a_receive", "nomA": {"kind": "fk", "q": list(q0)}, "A_gid": "a:n+x:0",
+                     "plan": {"qA_start": list(q0),
+                              "chosen": {"q_app": qa, "q_grasp": qg, "waypoints": [list(q0), qa],
+                                         "clear_m": 0.0109, "score_m": 0.0159}}},
+                    {"op": "b_receive", "A_gid": "a:n+x:0", "plan": {"ok": True}},
+                    {"op": "turn", "move": "U", "plan": {"chosen": {"q_grasp": qg}}},
+                    {"op": "turn", "move": "R", "plan": {"chosen": {"q_grasp": qg, "clear_m": 0.0147,
+                                                                    "score_m": 0.0258}}},
+                    {"op": "carry", "plan": {"chosen": {"waypoints": [qg, [x + 0.2 for x in q0]],
+                                                        "clear_m": 0.0147}}}]}
+
+
+def _args(**over):
+    return argparse.Namespace(**{"allowed_tag": "tag", "gate_mm": 10.0, "tol": 0.2, **over})
+
+
+# ---- the copied constants and the compiler's criterion ------------------------------------------------------------------
+def test_g6_constants_are_copies_of_the_compiler_thresholds():
+    assert CP.CARRY_MIN_CLEAR_M == _const(TOUR_PLAN_SRC, "CARRY_MIN_CLEAR") == 0.010
+    assert CP.TRANSIT_MIN_CLEAR_M == _const(TRANSIT_SRC, "MIN_CLEAR") == 0.015
+    src = COMPILE_SRC.read_text(encoding="utf-8")
+    # the compiler accepts a transit on score_m (not clear_m) and a carry on clear_m: G6 checks the same quantities
+    assert 'r["score_m"] >= TT.MIN_CLEAR' in src and 'results[0]["score_m"] >= TT.MIN_CLEAR' in src
+    assert 'r["clear_m"] >= TP.CARRY_MIN_CLEAR' in src
+
+
+# ---- synthetic plans --------------------------------------------------------------------------------------------------
+def test_synthetic_plan_passes_every_gate():
+    q0 = [0.0] * 7
+    p = _plan(900001, q0)
+    assert CP.clearance_problems(p["ops"]) == []
+    row = CP.check_plan(p, 900001, q0, _args(), {})
+    assert row["gates_failed"] == [] and row["carries"] == 1 and row["turns"] == 2 and row["handoffs"] == 2
+
+
+CASES = [  # (name, op index, edit, expected G6 finding or None)
+    ("carry_at_threshold", 4, lambda o: o["plan"]["chosen"].update(clear_m=0.010), None),
+    ("carry_below", 4, lambda o: o["plan"]["chosen"].update(clear_m=0.0099),
+     {"op": 4, "kind": "carry", "clear_m": 0.0099}),
+    ("carry_no_clear_m", 4, lambda o: o["plan"]["chosen"].pop("clear_m"), {"op": 4, "kind": "carry", "clear_m": None}),
+    ("carry_clear_m_text", 4, lambda o: o["plan"]["chosen"].update(clear_m="0.02"),
+     {"op": 4, "kind": "carry", "clear_m": "0.02"}),
+    ("carry_no_chosen", 4, lambda o: o["plan"].update(chosen=None), {"op": 4, "kind": "carry", "clear_m": None}),
+    ("a_receive_at_threshold", 0, lambda o: o["plan"]["chosen"].update(score_m=0.015), None),
+    ("a_receive_below", 0, lambda o: o["plan"]["chosen"].update(score_m=0.0149),
+     {"op": 0, "kind": "a_receive", "score_m": 0.0149}),
+    ("a_receive_no_score_m", 0, lambda o: o["plan"]["chosen"].pop("score_m"),
+     {"op": 0, "kind": "a_receive", "score_m": None}),
+    ("a_receive_clear_m_low_is_not_a_finding", 0, lambda o: o["plan"]["chosen"].update(clear_m=0.001), None),
+    ("turn_below", 3, lambda o: o["plan"]["chosen"].update(score_m=0.0149),
+     {"op": 3, "kind": "turn", "score_m": 0.0149}),
+    ("turn_without_transit_is_not_checked", 2, lambda o: o["plan"]["chosen"].update(clear_m=0.0), None),
+    ("b_receive_not_ok", 1, lambda o: o["plan"].update(ok=False), {"op": 1, "kind": "b_receive", "ok": False}),
+    ("b_receive_ok_missing", 1, lambda o: o["plan"].pop("ok"), {"op": 1, "kind": "b_receive", "ok": None}),
+    ("b_receive_ok_text", 1, lambda o: o["plan"].update(ok="true"), {"op": 1, "kind": "b_receive", "ok": "true"}),
+]
+
+
+@pytest.mark.parametrize("name,i,edit,finding", CASES, ids=[c[0] for c in CASES])
+def test_g6_flags_each_value_below_the_compiler_rule_and_nothing_else(name, i, edit, finding):
+    q0 = [0.0] * 7
+    p = _plan(900001, q0)
+    edit(p["ops"][i])
+    assert CP.clearance_problems(p["ops"]) == ([] if finding is None else [finding])
+    fails = CP.check_plan(p, 900001, q0, _args(), {})["gates_failed"]
+    assert fails == ([] if finding is None else [G6 + str([finding])]), fails
+
+
+def test_g6_reports_every_failing_op_in_order():
+    q0 = [0.0] * 7
+    p = _plan(900001, q0)
+    p["ops"][4]["plan"]["chosen"]["clear_m"] = 0.005
+    p["ops"][0]["plan"]["chosen"]["score_m"] = 0.01
+    p["ops"][1]["plan"]["ok"] = False
+    assert [(b["op"], b["kind"]) for b in CP.clearance_problems(p["ops"])] == [(0, "a_receive"), (1, "b_receive"),
+                                                                              (4, "carry")]
+
+
+def test_main_exit_code_follows_g6_on_synthetic_plan_files(tmp_path, capsys):
+    """End to end through main(): a plan folder with one synthetic plan (draw = seed + DRAW_OFFSET, A's start posture
+    = the D10 plans' qA0, so the posture stays unique); exit 0, then exit 1 with the G6 finding in the report."""
+    seed = 1
+    draw = seed + R.DRAW_OFFSET
+    p = _plan(draw, _qa0())
+    (tmp_path / f"seq_{draw}.json").write_text(json.dumps(p), encoding="utf-8")
+    argv = ["--seeds", str(seed), "--plans", str(tmp_path), "--allowed-tag", "tag", "--out", str(tmp_path / "o.json")]
+    assert CP.main(argv) == 0
+    assert json.loads((tmp_path / "o.json").read_text(encoding="utf-8"))["n_failing"] == 0
+    p["ops"][4]["plan"]["chosen"]["clear_m"] = 0.009
+    (tmp_path / f"seq_{draw}.json").write_text(json.dumps(p), encoding="utf-8")
+    assert CP.main(argv) == 1
+    res = json.loads((tmp_path / "o.json").read_text(encoding="utf-8"))
+    assert res["n_failing"] == 1
+    assert res["per_seed"][str(seed)]["gates_failed"] == [G6 + str([{"op": 4, "kind": "carry", "clear_m": 0.009}])]
+    assert "G6 recorded clearances" in capsys.readouterr().out
+
+
+# ---- committed plans (JSON only) -------------------------------------------------------------------------------------
+def _committed():
+    files = sorted(PR2_PLANS.glob("seq_*.json")) + sorted(D10_PLANS.glob("seq_*.json"))
+    assert len(files) == 18, files
+    return [(f, json.loads(f.read_text(encoding="utf-8"))) for f in files]
+
+
+def test_committed_plans_meet_g6_but_not_a_literal_clear_m_rule():
+    """The E1 finding: every committed PR2 and D10 plan meets G6, and every one has a transit op (A receive or turn)
+    whose chosen clear_m is below 15 mm while its score_m is at least 15 mm, so a check of clear_m >= 15 mm (the
+    candidate's earlier §3.3 (2) wording) would refuse all 18."""
+    for f, p in _committed():
+        assert CP.clearance_problems(p["ops"]) == [], f.name
+        low = [i for i, o in enumerate(p["ops"]) if o["op"] in ("a_receive", "turn")
+               and isinstance((o.get("plan") or {}).get("chosen"), dict) and "score_m" in o["plan"]["chosen"]
+               and o["plan"]["chosen"]["clear_m"] < CP.TRANSIT_MIN_CLEAR_M <= o["plan"]["chosen"]["score_m"]]
+        assert low, f.name
+
+
+def test_committed_pr2_plans_pass_g1_to_g6_and_reproduce_the_recorded_gate(tmp_path):
+    """The 12 PR2 plans pass every gate with the defaults, and every row equals the committed plan_check.json (written
+    before G6 existed): G6 adds no finding and changes no reported count."""
+    out = tmp_path / "pc.json"
+    assert CP.main(["--seeds", PR2_SEEDS, "--plans", str(PR2_PLANS), "--out", str(out)]) == 0
+    res = json.loads(out.read_text(encoding="utf-8"))
+    ref = json.loads(PR2_CHECK.read_text(encoding="utf-8"))
+    assert res["n_plans"] == 12 and res["n_failing"] == 0
+    for k in ("per_seed", "totals", "qA0", "n_failing", "allowed_tag", "gate_mm", "excluded_ranks", "tol_rad"):
+        assert res[k] == ref[k], k
+
+
+def test_committed_d10_plans_fail_only_their_known_gates_never_g6(tmp_path):
+    """The D10 plans predate G-1 c: every one fails G2 (tag k8-x56, no stand gate); 528146 and 528147 use the rank-8
+    edge (G3); 528146 (op 28) and 528149 (ops 13, 20) have the D40 2 pi wrap mismatch (G4), and 528149's carry at op 14
+    starts 2 pi from A's posture on J3 (G5); none fails G6."""
+    out = tmp_path / "d10.json"
+    assert CP.main(["--seeds", D10_SEEDS, "--plans", str(D10_PLANS), "--out", str(out)]) == 1
+    rows = json.loads(out.read_text(encoding="utf-8"))["per_seed"]
+    gates = {int(s): sorted({g.split(" ", 1)[0] for g in r["gates_failed"]}) for s, r in rows.items()}
+    assert gates == {28145: ["G2"], 28146: ["G2", "G3", "G4"], 28147: ["G2", "G3"], 28148: ["G2"], 28149: ["G2", "G4", "G5"],
+                     28150: ["G2"]}, gates
+
+
+def test_loading_check_plans_leaves_sys_path_and_modules_as_they_were():
+    before_path, before_run = list(sys.path), sys.modules.get("run")
+    mod = _load()
+    assert list(sys.path) == before_path and sys.modules.get("run") is before_run
+    assert mod.R is R and mod.parse_seeds("3,1-2") == [1, 2, 3]
diff --git a/tests/test_g4_verdict.py b/tests/test_g4_verdict.py
index a824d8e..44f3daa 100644
--- a/tests/test_g4_verdict.py
+++ b/tests/test_g4_verdict.py
@@ -283,21 +283,72 @@ def test_failed_record_while_incomplete_is_reported_first_and_follows_the_rule(t
         V.verdict(out, **kw, run_stopped="start_cap")              # the start cap is read, never stated
 
 
-def test_run_stopped_never_changes_a_status_or_makes_an_incomplete_run_final(tmp_path, monkeypatch):
-    """--run-stopped only lets a NOT PASSED reached with missing records be final (P-192 NR1 a): a run with a missing
-    record and no failing record stays INCOMPLETE and not final, with or without it."""
-    root, raw, out = _run(tmp_path, n=4, mode="scored")
+def _incomplete_scored(tmp_path, monkeypatch, executor=None, rerun=True):
+    """A frozen, fully decided scored run of four trials whose tour_s4 has no record (dropped after the run)."""
+    root, raw, out = _run(tmp_path, n=4, mode="scored", executor=executor)
     _drop_record(out, ("G4-1", "tour_s4"))
     tf = tmp_path / "scored_trials.json"
     tf.write_text(json.dumps(raw))
     _decide_all(monkeypatch)
-    _rerun(out)
+    if rerun:
+        _rerun(out, executor=executor)
     kw = {**_kw(root, raw, mode="scored", list_rules=_rules(n_clean=4)), "registered": None, "trials_file": tf}
-    for why in (None, "abandoned"):
+    return out, kw
+
+
+def test_run_stopped_makes_a_stopped_incomplete_run_with_no_failed_record_a_final_not_passed(tmp_path, monkeypatch):
+    """F2 (self-review 2026-12-18; R-33 option 1): a scored run with a missing record and no failing record is
+    INCOMPLETE and not final until the stop is stated; with --run-stopped compute_cap|abandoned it is NOT PASSED
+    (stopped_incomplete), final once nothing else is pending, the missing record still listed. It is not the NR1 case
+    (no failed record), so failed_while_incomplete is absent and no run_stopped input is pending."""
+    out, kw = _incomplete_scored(tmp_path, monkeypatch)
+    res = V.verdict(out, **kw)
+    assert res["status"] == "INCOMPLETE" and res["final"] is False, res.get("problems")
+    assert "stopped_incomplete" not in res and "failed_while_incomplete" not in res
+    assert V.RUN_STOPPED_INPUT not in res["unresolved_inputs"]
+    for why in V.RUN_STOP_REASONS:
         res = V.verdict(out, **kw, run_stopped=why)
-        assert res["status"] == "INCOMPLETE" and res["final"] is False and "failed_while_incomplete" not in res, \
-            res.get("problems")
-        assert V.RUN_STOPPED_INPUT not in res["unresolved_inputs"]
+        assert res["status"] == "NOT PASSED" and res["final"] is True, (res["unresolved"], res["unresolved_inputs"])
+        assert res["stopped_incomplete"]["run_stopped"] == why == res["run_stopped"]
+        assert res["stopped_incomplete"]["n_starts"] == res["n_starts"] == 1
+        assert "failed_while_incomplete" not in res and V.RUN_STOPPED_INPUT not in res["unresolved_inputs"]
+        assert any("G4-1/tour_s4" in p for p in res["problems"] if isinstance(p, str)), res["problems"]
+        assert V.EXIT[res["status"]] == 1
+        text = V.report(res)
+        assert "**NOT PASSED**" in text and "(PROVISIONAL)" not in text and "G4-1/tour_s4" in text
+
+
+def test_stopped_incomplete_is_scored_only_and_waits_for_every_other_pending_input(tmp_path, monkeypatch):
+    """F2 boundaries: (1) a stopped scored INCOMPLETE with another input pending (no §7.6 re-run in the registered
+    folder) is NOT PASSED but PROVISIONAL; (2) a failing record while a record is missing stays the NR1 path
+    (failed_while_incomplete), never stopped_incomplete; (3) a smoke run with a missing record stays INCOMPLETE with
+    the flag; (4) the flag leaves a complete scored PASS a PASS."""
+    out, kw = _incomplete_scored(tmp_path / "a", monkeypatch, rerun=False)
+    res = V.verdict(out, **kw, run_stopped="compute_cap")
+    assert res["status"] == "NOT PASSED" and res["final"] is False and "stopped_incomplete" in res
+    assert [u[:5] for u in res["unresolved_inputs"]] == ["§7.6:"], res["unresolved_inputs"]
+    assert "NOT PASSED (PROVISIONAL)" in V.report(res)
+
+    def slip(rec, trial):
+        if trial["seed"] == 1:
+            rec["turn_logs"]["t2"]["move"]["core_slip_mm"] = 1.2
+    out, kw = _incomplete_scored(tmp_path / "b", monkeypatch, executor=make_exec(slip))
+    res = V.verdict(out, **kw, run_stopped="abandoned")
+    assert res["status"] == "NOT PASSED" and "stopped_incomplete" not in res
+    assert res["failed_while_incomplete"]["run_stopped"] == "abandoned"
+
+    root, raw, out = _run(tmp_path / "c")
+    _drop_record(out, ("SMOKE", "tour_s3"))
+    res = V.verdict(out, **_kw(root, raw), run_stopped="abandoned")
+    assert res["status"] == "INCOMPLETE" and res["final"] is False and "stopped_incomplete" not in res
+
+    root, raw, out = _run(tmp_path / "d", n=2, mode="scored")
+    tf = tmp_path / "d" / "scored_trials.json"
+    tf.write_text(json.dumps(raw))
+    _rerun(out)
+    res = V.verdict(out, **{**_kw(root, raw, mode="scored", list_rules=_rules()), "registered": None,
+                            "trials_file": tf}, run_stopped="abandoned")
+    assert res["status"] == "PASS" and res["final"] is True and "stopped_incomplete" not in res
 
 
 def test_no_manifest_is_invalid_and_main_keeps_it(tmp_path):
````
