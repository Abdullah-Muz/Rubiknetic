# G4 revision-3 candidate: resolution of DISCREPANCIES D-1..D-12 (2026-12-18)

**Status:** working note on branch `g4-freeze-prep` (based on `main` `b585661`; not merged). UNSCORED; the
pre-registration is not in force. Nothing here edits `docs/DECISION_LOG.md` or `RUBIKNETIC_MASTER_SPEC.md`; items that
need the user are written as decision briefs. Labels as `CLAUDE.md`: `FACT` (from code, a committed record or an
approved decision; source given), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

**Constraint (`FACT`, P-199 (2)):** the round-2 pilot PR2 was launched from the main tree at `2276c24`
(2026-12-18T20:33:15Z, `pilot_r2/logs/HEAD_at_launch.txt`) and was running while this was written. If it passes, only
scoring, report and documentation changes may follow without a new pilot; any change under the frozen controller paths
(executor `experiments/D28_g4_planner/seq_tour.py`, D26 `handoff.py` / `signals.py` / `tour.py`, G2 `two_arm.py` /
`layout.py`, the G3 start code, `src/rubiknetic` frozen entries; and, by P-196 / P-193 (c), the compiler that made its
plans) voids it as the pilot of record. So this branch changes documentation and verdict / scored-list code only.
**No MuJoCo simulation was run** for this note; only unit tests (one pytest process per file, in WSL) and read-only
JSON reads of committed records.

**Classes.** (a) documentation-only fix; (b) scoring / report code fix allowed under P-199 (2); (c) needs a user
decision (a DECISION_LOG row); (d) controller change, not allowed now (would void PR2 as the pilot of record).

## 1. Summary

| Item | Subject | Class | Done here | Commit |
|---|---|---|---|---|
| D-1 | C2c fail-safe: horizon wording; release-end drop not named in P-198 | (c) confirm as coded; a change would be (d) | text already states code behaviour; brief below | — |
| D-2 | `online_rules["A7d_c2c"]` required in scored records (code), not in P-197/P-198 text | (c) confirm as coded (a change would be (b)) | brief below | — |
| D-3 | P-184 (3) watch keeps the V0 rule, no C2c re-check | (c); changing it is (d) | record scan added (watch never armed in a clean record); brief below | candidate |
| D-4 | NR1: code gives NOT PASSED (and `final`) before the run has stopped | (b) | `verdict.py` keeps it non-final until the start cap is used or `--run-stopped compute_cap\|abandoned` is given; tests | `c5edce0` |
| D-5 | A's residual pad force: three numbers in three sources | (a) | already quoted side by side in §0.16; no rule depends on it | (`a47a04d`) |
| D-6 | stale `PROPOSAL` docstrings in `scored_list.py` R10 and `plan_provenance.py` | (a) | docstrings cite P-192 NR2 a; also the stale "NR1 UNDECIDED" comment in `criteria.py` | `c5edce0`, this commit |
| D-7 | `SKELETON_CONFIG["min_free_mem_gb"]` None with stale comment; P-193 set 2.0 GB | (b) | value 2.0 with P-193 comment; test updated; `run.py` docstring | `c5edce0` |
| D-8 | which tours give the `PILOT` values if 28161/28162 run | (a) | settled by P-199 (1) and `420fdef` (no top-up); candidate text and core-only `FILL` filled | candidate |
| D-9 | no independent continuity gate on scored plans | (c) (implementation would be (b)) | text already corrected; brief below | — |
| D-10 | carry speed cap text | (a) | already corrected in `a47a04d`; constants re-checked | — |
| D-11 | stale `pilot_r2/README.md` header | (a) | header points to its 2026-12-18 status; same fix for `fault_smoke_d3/README.md` | candidate commit |
| D-12 | Appendix Z item 24 inference weakened | (a) done; the underlying question (which record the real selfcheck re-runs) is (c) | brief in `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md` O-6 | — |

Also folded into the candidate (documentation): P-199 (1)-(3), the round-2 inputs commit `420fdef`, the launch log,
two corrections to §10 item 11 (the real-worker audit hook is not prepared; the D-3 28143 plan is a new draw), and the
runner's existing compute-cap line (§6), which the candidate did not mention.

## 2. Items

### D-1 C2c fail-safe (class (c): confirm as coded)
- `FACT` (P-198): "still unresolved 0.6 s after the window start -> SAFE_STOP (fail-safe)".
- `FACT` (code): `seq_tour.py:355-356` turns a "recheck" into a fail-safe drop when a window closes at or after
  `t_sep + A7D_HORIZON_S` (0.6 s); windows are 0.15 s and the first starts at `t_sep` (`:342`), so the fourth
  window that would re-check is a drop. `seq_tour.py:395-406` (`a7d_finish`): a release that ends (with its settle)
  while still re-checking is a drop, `failsafe: True`, `t_decision` = the last window's end. `criteria.py:616-620`
  (`_a7d_c2c_failures`) accepts either.
- `INFERENCE`: both act in the fail-safe direction: they can stop a tour that might have resolved "ok", never let a
  drop pass. In a clean tour such a stop fails the trial (§5.3), so they can only lower P(PASS); they open no route to
  a false PASS. In a TF5 tour a fail-safe drop is a correct decision but may exceed the 0.2 s latency.
- Options: **(A) confirm as coded** (a DECISION_LOG row: "the 0.6 s horizon counts from the separation point, the
  start of the first window; a release that ends while re-checking is a drop (fail-safe)"); (B) remove the release-end
  drop (a controller change, (d): voids PR2).
- **Recommendation: A.** It can be decided before the PR2 result (it does not depend on it, and confirming changes no
  code). Detail: `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md` O-2.

### D-2 `A7d_c2c` required in scored records (class (c): confirm as coded)
- `FACT` (`criteria.py:550-553`): a scored record whose `online_rules` lacks `A7d_c2c` fails NOT_CHECKABLE under
  "8 thresholds"; a record that has it must equal `[2.5, 0.6]`. Smoke records without it are judged as before.
- `FACT`: P-197 (1) makes the D42 fields required in scored records ("missing fails, as for other scored fields");
  P-198 says only that the criteria's A7d consistency checks are updated. No row names `A7d_c2c` explicitly.
- `INFERENCE`: the requirement only adds a way to fail; without it, a scored record written by an executor without
  C2c would be judged against C2c-free checks, i.e. a different detector than the one pre-registered. Requiring it
  closes that gap. The merged executor writes it (`seq_tour.py:307`).
- Options: **(A) confirm** (a row extending P-197 (1)'s principle to `A7d_c2c`); (B) drop the requirement (a (b)
  change in `criteria.py`, allowed under P-199, but it weakens the guarantee that scored records ran C2c).
- **Recommendation: A**, decidable now. Detail: O-3.

### D-3 The A7d watch keeps the V0 rule (class (c); a change would be (d))
- `FACT` (`seq_tour.py:367-376`): the P-184 (3) watch fires on any 0.15 s sliding-window mean < 0.11 N, no re-check;
  `criteria.py:577-580` checks it unchanged.
- `FACT` (read-only scan of every committed G4 tour record with an `A7d_log`, 35 records; this branch): the watch armed
  only in the two TF5 28143 reruns (`seq_dev/p184/faults`, `seq_dev/p184_v1`; result drop, min mean 0.100 N). D10
  (6 records, 33 A7d release entries) and D46 (2 records, 7 entries): 0 watch entries. The watch arms only when A
  separates before B's A2/I1 check has passed.
- `INFERENCE`: in clean tours the watch has never armed, so the D10 false-alarm signature (a reversed window during
  the watch) has no recorded instance; the risk is real but rare. Changing the watch to C2c is a controller change
  (d) and would void PR2 (P-199 (2)); the watch is also the path that catches the 28143-type partial-load drop C2c
  misses, so a re-check there would trade latency in exactly the case C2c cannot see.
- Options: **(A) keep V0 in the watch for G4, confirm in a DECISION_LOG row, and disclose** (the limitation and the
  record count); (B) adopt C2c in the watch (d): new pilot needed, and P-193 (e) allows no third round, so this means
  a scope decision.
- **Recommendation: A**, decidable before the PR2 result; PR2's own watch count (read-only from its records) is
  reported with the result. Detail: O-1.

### D-4 NR1 trigger (class (b), done in `c5edce0`)
- `FACT` (P-192 NR1 a): "a scored run that stops (start cap, compute cap or abandonment) after one or more scored
  records have failed is NOT PASSED, final once every other pending input is resolved".
- `FACT` (before): `criteria.aggregate` set NOT PASSED as soon as a judged scored record failed while a trial lacked a
  record, and `verdict.py` made it `final` with no evidence that the run had stopped; a later verdict of the same
  run could still turn INVALID.
- **Change:** `verdict.py` (`RUN_STOP_REASONS`, `RUN_STOPPED_INPUT`, `verdict(..., run_stopped=)`, `--run-stopped`):
  that NOT PASSED stays NOT PASSED but non-final (pending input `run_stopped`, PROVISIONAL) until `STARTS.txt` shows
  `MAX_STARTS` starts or the operator gives `--run-stopped compute_cap|abandoned` after the stop; the value is recorded
  in the verdict JSON and report. It never changes a status and never makes an INCOMPLETE run final; "start_cap" cannot
  be stated (it is read). Tests: `tests/test_g4_verdict.py` (NR1 test extended; new
  `test_run_stopped_never_changes_a_status_or_makes_an_incomplete_run_final`). `INFERENCE`: the flag cannot turn a
  failing run into a passing one (PASS is unreachable once a scored record fails).
- The `criteria.py` comment that still called NR1 "UNDECIDED" was corrected in the same series (this commit).

### D-5 Residual pad force (class (a), done)
- The candidate's §0.16 quotes P-193 ("about 3 N"), P-198 ("about 2 N per pad") and D40 (1.4-2.5 N per pad) side by
  side. No threshold or rule uses the number. Nothing further.

### D-6 Stale `PROPOSAL` docstrings (class (a), done in `c5edce0`)
- `scored_list.py` R10 header and section comment, `plan_provenance.py` docstring: now cite P-192 NR2 a.

### D-7 Memory threshold in the skeleton (class (b), done in `c5edce0`)
- `FACT` (before): `scored_list.SKELETON_CONFIG["min_free_mem_gb"]` = None, comment "from the D10 pilot ... set at
  the freeze"; `run.py` requires the value with no default (`CONFIG_REQUIRED`, `run.py:215`; refusal `:951-957`).
- **Change:** value 2.0 (P-193), comment names P-188 MEM a and the open re-derivation question (P-199, O-7);
  `tests/test_g4_scored_list.py` asserts 2.0 and no config problem; `run.py` docstring updated.

### D-8 `PILOT` values and top-up (class (a), settled)
- `FACT`: P-199 (1) decides that every round-2 tour that runs counts, core figures alongside; `420fdef`: the ten core
  plans hold 21 E_z releases, so 28161/28162 were not added. The candidate's core-only `FILL` is filled ("no top-up
  seed ran") and the bullet states the decision.

### D-9 Continuity of scored plans (class (c); implementation would be (b))
- `FACT`: `compile.py:71` `CONTINUITY_TOL = 0.2`, checked on every compile (`:589`, a violation is compile failure
  kind "continuity"). No scored-list rule, `run.py` check or `plan_provenance.py` step re-checks continuity of the
  hashed scored plans (grep). `pilot_r2/check_plans.py` checks G4 (no 2π wrap at an A receive) and G5 (A-chain
  continuity <= 0.2 rad) from the plan JSON, independently of `compile.py`, for the pilot only.
- `INFERENCE`: the compiler's own check makes a discontinuous scored plan a compile failure, and the executor's P2
  guard would stop a tour with a start discontinuity (KNOWN stop, a failed trial, not a false pass). The independent
  gate guards against a compiler-side bug in the check itself (D40's defect was exactly a compiler-side miss), at no
  machine cost (JSON only, seconds).
- Options: **(A) add `check_plans.py`'s G4/G5 checks as a freeze step on the scored list** (run on every hashed
  scored plan, report in the freeze log, any failure stops the freeze) — scoring-side, allowed under P-199 (2), no
  controller change; (B) also make it a scored-list rule checked by `run.py` at every start (stronger, but adds an
  import of a pilot tool into the frozen scored path; it would have to be copied into `scored_list.py` and frozen);
  (C) rely on the compiler only (as now).
- **Recommendation: A** (freeze-log step, same tool the pilot of record used, recorded in the freeze log; `check_plans.py`
  joins `FROZEN_PATHS` or is copied into the freeze tools). Decidable before the PR2 result. Detail: O-4.

### D-10 Carry speed cap (class (a), done)
- `FACT` (re-checked): `seq_tour.py:93` `TRANSIT_RATE = 0.8`, `:130` `CARRY_RATE_MAX` = 3.0 rad/s; the candidate's §8
  P2 row states both, as P-195.

### D-11 Stale pilot README (class (a), done)
- `pilot_r2/README.md` already had a "Status 2026-12-18" section (`420fdef`); its title and opening status now point
  to it and name `420fdef` and the launch log. The same stale "not committed" header in `fault_smoke_d3/README.md`
  (committed in `f34b3b7`) got a status note.

### D-12 Appendix Z item 24 (class (a) done; question (c))
- The candidate text was already updated. The open question (which record the freeze's real-simulation selfcheck
  re-runs: a D10 record, as P-187 N-R3-4 a names and `tools/freeze_groups.py:60, :136` default to, or a PR2 record)
  is O-6 in `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md`.

## 3. Freeze dry-run on this branch

Run 2026-12-18 at `g4-freeze-prep` `9c76097` plus the uncommitted self-review edits (documentation only), in WSL
(Ubuntu-24.04, `~/.venvs/rubiknetic`), one pytest process per file, `OMP/OPENBLAS/MKL_NUM_THREADS=1`,
`G2_REQUIRE_SCENE=1`; `G4_SELFCHECK_REAL_SIM` **not** set (it would run a real MuJoCo tour, about 3 h, which this task
forbids while PR2 runs). This is a dry run, not the freeze procedure of §7.8 (that runs the four groups G1/G2/G3/REST
with every gate in the main tree, which has the git-ignored robot model and near-field tables).

**3.1 Frozen paths (`FACT`; read-only script over `run.FROZEN_PATHS` and `git ls-files`).**
- 82 entries, no duplicate; every entry exists and is tracked except `experiments/E9_scored_g4/scored_trials.json`,
  the one `WRITTEN_AT_FREEZE` entry (absent, as expected before the freeze). Directory entries: compiled `pilot_d10`
  plans 6 tracked files, `src/rubiknetic/cube_physics` 10, `src/rubiknetic/cube_logic` 8; no untracked file in any.
- `git status --porcelain -- FROZEN_PATHS`: clean.
- Frozen paths differing from the PR2 launch commit `2276c24`: only this branch's non-controller files
  (`criteria.py` comment, `plan_provenance.py` docstring, `run.py` docstring, `scored_list.py`, `verdict.py`,
  `tests/test_g4_scored_list.py`, `tests/test_g4_verdict.py`). **No controller path differs from `2276c24`**
  (`git diff --name-only 2276c24 HEAD` over D16/D17/D18/D22/D26/D28/D33, G3_env, P2_robot_model and
  `src/rubiknetic`: empty). For the record, the controller-path differences from the old base `e3fa63b` are the
  approved D42/P-194/P-198 changes (`handoff.py`, `analyze_faults.py`, `compile.py`, `seq_tour.py`, D42 fixture).
- `INFERENCE`: if PR2 passes, the branch's changes are of the kind P-199 (2) allows; the frozen-path set would differ
  from PR2's manifest only in E9 scoring files and tests, which is why O-9 (scope of P-199 (2)) should be confirmed.

**3.2 `tools/freeze_groups.py list`:** exit 0; groups G1 1 file, G2 1, G3 6, REST 33; no partition problem; no
unknown environment gate. Preconditions in this worktree: robot model **absent**, magnet near-field tables **absent**
(both git-ignored, present only in the main tree), `rl` group modules present, the default selfcheck record
`pilot_d10/run/results/D10/s28145.json` present.

**3.3 Tests (one process per file).**

| File | Result |
|---|---|
| `tests/test_g4_criteria.py` | 356 passed |
| `tests/test_g4_fault_analysis.py` | 38 passed |
| `tests/test_g4_frames.py` | 25 passed, **1 failed**: `test_scene_frames_match_planner` (ParseXML: the git-ignored robot model is absent in the worktree; with `G2_REQUIRE_SCENE=1` a missing scene fails by design). Without the gate: 25 passed, 1 skipped. Environmental, not a code failure; it must pass in the main tree at the freeze. |
| `tests/test_g4_handoff_pose.py` | 445 passed |
| `tests/test_g4_opened_files.py` | 2 passed |
| `tests/test_g4_plan_provenance.py` | 11 passed |
| `tests/test_g4_scored_list.py` | 29 passed |
| `tests/test_g4_selfcheck.py` | 22 passed, 1 skipped (the real-simulation re-run, not enabled here) |
| `tests/test_g4_verdict.py` | 56 passed |
| `tests/test_scored_g4_runner.py` | 125 passed |
| `tests/test_d28_carry_stand_gate.py` | 14 passed |
| `tests/test_d28_compile_batch_allowed.py` | 4 passed |
| `tests/test_d28_seq_tour_static.py` | 14 passed |
| `tests/test_d42_carry_fixes.py` | 20 passed |
| `tests/test_d42_memory_fixes.py` | 10 passed |
| `tests/test_freeze_groups.py` | 9 passed |
| `experiments/D36_pilot_report/test_report.py` | 45 passed, 4 skipped (carry-slip tests need the git-ignored robot model) |
| `experiments/E9_scored_g4/test_fill_rev3_pilot.py` | 22 passed (re-run after the self-review edits, see below) |
| `experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py` | 21 passed |

Total 1,268 passed, 1 failed (environmental), 5 skipped (4 environmental, 1 not enabled). No code failure; nothing was
fixed. **Not run here:** groups G1, G2, G3 and the rest of REST, the slow gates (`G3_SLOW`, `RUBIKNETIC_SLOW`,
`RUBIKNETIC_VERIFY_G2`) and the real re-run test; they belong to the freeze run in the main tree after PR2.

## 4. Related notes on this branch
- `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md` (`9c76097`): decision brief O-1..O-9 (O-1 = D-3, O-2 = D-1, O-3 = D-2,
  O-4 = D-9, O-6 = D-12's question).
- `experiments/E9_scored_g4/REV3_SELF_REVIEW_2026-12-18.md`: adversarial review of the candidate, findings F1-F12;
  documentation-only fixes applied (F5 in §12 item 16; F1 recorded as a labelled `PROPOSAL` in §0.12).
