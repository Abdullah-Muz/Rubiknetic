# Scored-run tools under c1-only scoring: dry-run / synthetic check (runbook gap G-7)

**Status: UNSCORED readiness check, 2026-12-22 (branch `g4-scored-c1-check`, from `main` `b1a8616`). No MuJoCo was
imported, nothing was compiled, simulated or rendered; no real seed list, plan, trial list or record was written.**
Labels: `FACT` (observed here, with the evidence file named), `INFERENCE`, `PROPOSAL`. The two patches below are
`PROPOSAL`s; nothing is applied on any branch.

## 1. Setup (`FACT`)

- The scored tools other than `run.py` / `scored_list.py` / `verdict.py` / `criteria.py` / `integrity.py` /
  `verify_g4.py` are not on `main`: `fill_scored_trials.py`, `run_scored.sh`, `seed_search.py`, `pr2_mem_threshold.py`
  and their tests arrive with merge 2 (`g4-postpilot-prep` / `g4-freeze-r3`). The check therefore ran on the state a
  scored run would use, built in a throwaway clone in the session scratchpad (never in `C:\dev\Rubiknetic`):
  `main` `b1a8616` + merge 2 exactly as `docs/G4_AFTER_PR3_RUNBOOK.md` P1 lists it (`g4-freeze-prep`, `g4-d45-inject`,
  `g4-tour-gif`, `g4-postpilot-prep`, `g4-freeze-r3`; no conflict) + T1-T3 (`R3_apply_freeze_patches.patch`
  `dc8fd1c6…`, `R3B_apply_freeze_patches_01R.patch` `ecd821f9…`, `P206_release_09_from_awaiting_review.patch`
  `22fb76a7…`) + series S via `tools/apply_freeze_patches.sh --selfcheck-key PR3/s28163` (`--check`: 9 of 9 "check OK";
  applied: 15 files). Not included: the freeze-commit edits of `patches/FREEZE_COMMIT_EDITS.md` (PREREG rewrite,
  `min_free_mem_gb` placeholder) and `FROZEN = True`.
- Every Python process ran in WSL (`/home/fwdev/.venvs/rubiknetic/bin/python -B`, `OMP_NUM_THREADS=1`, one process at
  a time, after a MemAvailable >= 5 GiB gate) with a `sitecustomize.py` that raises `ImportError` on any `import mujoco`
  and logs it. Guard log: one entry, from `tests/test_freeze_groups.py::test_collection_guard_blocks_model_building`
  (see 2.8); no tool under test tried to import MuJoCo.
- Synthetic inputs: 30 synthetic plans for the P-211 draws (533000-533019, 533500-533509, op kinds as
  `test_fill_scored_trials.py`'s `KINDS`) with a compile_batch-format summary; synthetic scored results folders written
  by `run.execute()` itself with a fake executor (as `tests/test_g4_verdict.py`), records from
  `tests/test_g4_criteria.py`'s `d42_record` (D42 fields, P-197).

## 2. Per tool

| # | Tool | Result | Evidence (`FACT`) |
|---|---|---|---|
| 2.1 | `scored_list.py --skeleton` / rules | **OK** | 30 trials, holds `{c1}`; G4-1 = 33000-33019 (20); G4-2..G4-6 = 33500/01 TF1, 33502/03 TF2, 33504/05 TF3, 33506/07 TF4, 33508/09 TF5; draw = seed + 500000; `selfcheck_rerun` `G4-1/s33000`, `G4-1/s33001`; `undecided: none`. A filled list passes (exit 0); one trial switched to straddle is refused (exit 1) by R3 and R4 |
| 2.2 | `fill_scored_trials.py` (real mode, P-211 skeleton) | **PROBLEM (minor)**, fixed by `SC1_01` | Clean fill: 30 trials, 0 skips, all c1, fault_op TF1/2/5 = 6, TF3/4 = 9 (exit 0). One `no_eligible_fault_op` skip (533504 → 534504): listed with provenance, D6 0.0323 (exit 0). Replacement draw not compiled: exit 3 naming `--seeds 534504`. Refused (exit 1): the registered path; `--min-free-mem-gb 2.5` while `SKELETON_CONFIG` says 2.0; a seed list with straddle on odd seeds ("fixed fields differ"). **Problem:** `--out experiments/E9_scored_g4/pilot_r3/…` was **written** (exit 0): `PROTECTED_DIRS` names `pilot_d10`, `pilot_r2`, `fault_smoke_d3` but not `pilot_r3` (the scratch-clone file was deleted at once; nothing real was touched). Docstring still says "even c1 / odd straddle" |
| 2.3 | `test_fill_scored_trials.py` | **PROBLEM**, fixed by `SC1_01` | 2 failed (`test_fake_block_rules_mirror_the_registered_rules`, `test_clean_fill_passes_load_trials_and_the_rules`: both assert P-187 #12 a parity even c1 / odd straddle). With `SC1_01`: all pass |
| 2.4 | `run.py scored --dry-run` | **OK** | `FROZEN = False`: refused (exit 2). With `FROZEN = True` set in the clone only: no registered list → refused (exit 2); filled list → exit 0, "G4-1: 20 trials (holds ['c1'])", G4-2..G4-6 2 each, "30 trials; 0 (1) skipped draws listed"; list with one straddle → refused (exit 2) with R3 / R4 |
| 2.5 | `run_scored.sh` (test mode `RUN_SCORED_TEST=1` on the clone; fake ps/meminfo; the real `run.py scored` start replaced by a stub, only `--dry-run` reached Python) | **OK** | Scratch "freeze" commit (FROZEN True + filled list + plans). Threshold JSON 2.5 vs list 2.0: refused; no `G4_FREEZE_COMMIT`: refused; happy path: all pre-flight checks pass, dry run prints the six c1 blocks, `HEAD_at_launch.txt` written, stub start, `start1 exit 0`, `RUN_DONE`; second launch after `RUN_DONE`: refused. Operator note: in a Windows-created tree each WSL `git status` in the pre-flight took about 5 min (index stat data from Windows git; `--no-optional-locks` keeps git from refreshing it). That is slow but correct, and `git update-index -q --refresh` in WSL first fixes it |
| 2.6 | `verdict.py` / `integrity.py` / `criteria.py` report (`run_and_keep`, scored mode, registered P-211 rules, R10 omitted for synthetic plans) | **OK** | G4-1 block (20 c1 records 33000-33019, rules restricted to G4-1): **PASS**, `per_hold {'c1': 20}`, `unscored_hold_n 0`, registered 20 / 20 per hold, CP upper bound 0.1391. One straddle record and list entry (33001): **INVALID** from the verdict-time rule recheck (R3, R4), `per_hold {'c1': 19, 'straddle': 1}`, `unscored_hold_n 1`; the straddle tour is shown, not dropped. One core slip 1.2 mm (33004): **NOT PASSED**, `G4-1/s33004 [5.2 core-slip]`, CP 0.2161. Full 30-trial folders: the fault fixtures of `test_g4_criteria.py` put the fault at op 4, not the D7 first eligible op 1, so the verdict is INVALID by R6 (correct), and both tools fail the TF5 fixtures (C2c windows missing after re-seeding). That is a limit of the fixtures, not of the tools: a full 30-trial PASS was **not** shown, and the fault path rests on the unit tests (2.8) |
| 2.7 | `tools/verify_g4.py` (independent re-judge) | **PROBLEM**, fixed by `SC1_02` | On the same folders it agrees per tour (PASS 20/20; core slip → `CONTACT_SLIP`, 19/20). On the straddle folder it printed `run-level checks: OK`, `re-judged status: PASS` (exit 0) and showed `s33001 straddle`. The P-211 (a) scope is checked only by `scored_list.py`, the same code at start and at verdict (verify_g4's docstring leaves §3.4 list rules out). With `SC1_02`: `INVALID: scored trial(s) outside the P-211 (a) hold scope ('c1',): G4-1/s33001 hold 'straddle'` (exit 1); the c1 folder still re-judges PASS (exit 0); smoke runs are not affected |
| 2.8 | Tests (pure, guarded; at the merge-2 + series-S state) | **OK** except 2.3 | `tests/test_g4_scored_list.py`, `test_g4_verdict.py`, `test_scored_g4_runner.py`, `test_g4_plan_provenance.py`: 222 passed. `tests/test_g4_criteria.py`, `test_verify_g4.py`: 446 passed. `test_run_scored.py`, `test_seed_search.py`, `test_pr2_mem_threshold.py`: pass (93 run, 2 failures, both 2.3). `tests/test_freeze_groups.py`, `tools/test_freeze_tests_dry_run.py`, `tools/test_apply_freeze_patches.py`: 34 passed, 1 failed. The failure is `test_collection_guard_blocks_model_building`, which imports MuJoCo on purpose to test the freeze guard, and this check's stricter guard blocked that import. `INFERENCE`: not a defect; it needs the real freeze run. With both patches: `test_fill_scored_trials.py` + `tests/test_verify_g4.py` 103 passed |
| 2.9 | `seed_search.py` | **OK (tests only; no c1 dependence)** | Its tests pass; it names no hold. Note: its never-read set is `pilot_r2/run`, `pilot_r2/logs`; `pilot_r3/run|logs` are read like any folder. PR3 seeds 28163-28172 do not overlap 33000-33999 and PR3 has ended by P13 (`INFERENCE`), so this is not changed here |
| 2.10 | `pr2_mem_threshold.py` | **OK (tests only)** | Its tests pass; it names no hold. It reads one results folder. P-212 (5) asks for max(PR2, PR3): run it on both and use the larger; `run_scored.sh` accepts one JSON (`G4_MEM_THRESHOLD_JSON`), which must then be the larger one, and `fill_scored_trials.py` refuses any value other than `SKELETON_CONFIG` (2.0 now; FREEZE_COMMIT_EDITS F3) |
| 2.11 | `selfcheck.py` rerun, `plan_provenance.py` | **not exercised** | Both simulate / compile; only their pure tests ran (2.8) |

## 3. Patches (`PROPOSAL`; `patches/scored_c1/`; none of the files is in `run.py` FROZEN_PATHS, but none is on `main`)

| File | SHA-256 | Changes | Applies on |
|---|---|---|---|
| `SC1_01_fill_scored_trials_c1.patch` | `04f70eeb06baa531dc7e791c095384314200e3c0f11918860c2050aab2864f99` | `fill_scored_trials.py`: `PROTECTED_DIRS` + `pilot_r3`; docstring hold rule → P-211 (a). `test_fill_scored_trials.py`: the two parity asserts → c1; new test: an `--out` inside each pilot folder is refused, nothing written | `g4-freeze-r3` head, merge 2 state, merge 2 + series S (`git apply --check`, all three) |
| `SC1_02_verify_g4_hold_scope.patch` | `08ae965bcfa6aaf9dfd0f860d2d73a98d9b6ee6ac09a8584dfd4410ccf05a8e8` | `tools/verify_g4.py`: own copy `SCOPE_HOLDS = ("c1",)`, `hold_scope_problems()` as an INVALID cause in scored runs, docstring and printed limits; `tests/test_verify_g4.py`: one test | **after series S only** (patch 06 changes `verify_g4.py`); not on `g4-freeze-r3` or the merge-2 state |

`PROPOSAL` order: `SC1_01` with merge 2 (P1, own commit, before P9-P14); `SC1_02` after series S, before the re-judge
of the PR3 records and before P16. Both need review; `SC1_02` changes what the independent re-judge reports, so it is
a user decision (P-214 if not objected).

## 4. What would block a scored run after a PR3 pass (`INFERENCE`)

- No tool fault blocks the c1-only scored path. The registered list, dry run, launcher pre-flight and verdict all
  handle the P-211 design, and a straddle entry is refused at the start and at the verdict.
- Before P11: apply `SC1_01`, or the fill tool's tests stay red (a P1 stop condition: "a test failure other than the
  known D-3 pin").
- `min_free_mem_gb`: if max(PR2, PR3) gives more than 2.0, `scored_list.SKELETON_CONFIG` must change in the freeze
  commit first; otherwise `fill_scored_trials.py` refuses (exit 1) and `run_scored.sh` refuses a threshold JSON that
  differs.
- Not shown here: a passing 30-trial synthetic folder with D7-conformant fault records; the real-simulation selfcheck;
  the freeze-guard test under the real freeze run (2.8).

## 5. Reproduction

Scratch only (session scratchpad `scored_c1/`, not committed): clone, merges, T1-T3, series S as in section 1; scripts
`synth_plans.py` (synthetic compile output), `synth_scored.py` (results folders through `run.execute` with a fake
executor, then `verdict.run_and_keep`), the strict guard `guard/sitecustomize.py`, and a stub `RS_P` that runs only
`--dry-run` and the launcher's `-c` helpers.
