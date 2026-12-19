# Post-PR2 to freeze rehearsal on synthetic data (2026-12-19)

**Status: REHEARSAL record. Nothing here is a PR2 result.** Everything was run in a throwaway clone of the repository
under the session scratchpad (push disabled with `git remote set-url --push origin DISABLED`; deleted at the end),
with **SYNTHETIC** PR2-shaped data built from the committed D10 records. Nothing in the main tree
(`C:\dev\Rubiknetic`), the stale OneDrive copy, or `experiments/E9_scored_g4/pilot_r2/run/` and `logs/` of the main
tree was read or written (the clone's own `pilot_r2/run` and `logs` held only the synthetic data). No MuJoCo model
was built: every Python process ran with a `sitecustomize` guard on `PYTHONPATH` that makes `MjModel.from_*`,
`MjSpec.compile` and `Renderer` raise and log; the guard log stayed empty in every step. Peak RSS of any process
320 MB (`freeze_tests.sh --dry-run`). No file under any `FROZEN_PATHS` was edited in a real worktree;
`docs/DECISION_LOG.md` and `RUBIKNETIC_MASTER_SPEC.md` were not touched anywhere (no rehearsal row was needed).
Labels: `FACT` (observed in this rehearsal, with the command), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

Result in one line (`FACT`): the walk `post_pr2.sh` -> D36 report -> P-200 (1) reading -> `pr2_mem_threshold.py` ->
selfcheck key -> `fill_rev3_pilot.py` -> Appendix B + C (+ E3A) -> freeze groups -> `seed_search.py` ->
`fill_scored_trials.py` -> `run_scored.sh` works end to end on all three synthetic variants, every refusal fired where
expected, and the mechanical P-200 (1) reading was PASS / FAIL / INCOMPLETE as built. **Two findings break a
freeze-time check** (F1, F2 below); one small orchestrator gap was fixed on this branch (F3); the rest are wording,
order or environment items.

## 1. Setup (`FACT`)

```bash
S=<session scratchpad>/frz                                           # Git Bash
git clone -q --no-checkout /c/dev/Rubiknetic $S/mr && cd $S/mr
git remote set-url --push origin DISABLED
git checkout -q -b frz-rehearsal origin/main                                   # 3a52572
for b in g4-launcher-fix g4-postpilot-prep g4-pr2-report g4-freeze-prep g4-d45-inject g4-tour-gif g7-repro-guide; do
  git merge -q --no-ff --no-edit origin/$b || break; done
```

| Branch | Head merged |
|---|---|
| `g4-launcher-fix` | `2a7e8ae` |
| `g4-postpilot-prep` | `66833ed` |
| `g4-pr2-report` | `ac8dc79` |
| `g4-freeze-prep` | `0f0258a` |
| `g4-d45-inject` | `d086e72` |
| `g4-tour-gif` | `a8fc89c` |
| `g7-repro-guide` | `d7d5cd0` |

- 0 conflicts (two READMEs auto-merged, as rehearsal 2). The first merge failed with `Committer identity unknown`:
  no global git identity is configured on this machine; the main tree has a local one. Fixed in the clone with
  `git config user.name/user.email` copied from the main tree (environment; in the main tree it is already set).
- The P-200 (4) `EXTRA_REST` edit (merge plan section 4) was applied by the scratch script of rehearsal 2 and committed
  in the clone. **Manual step (M1):** that edit exists only as a diff inside `POST_PR2_MERGE_PLAN.md`; no committed
  patch or script applies it. `post_pr2.sh` `report` refuses until it is there (checked: `grep -q test_pr2_report.py
  tools/freeze_groups.py`), so it is caught, but it has to be typed by hand at merge time.
- **Order difference (by design of the rehearsal):** all seven branches were merged before the report, whereas the
  real sequence is merge 1 -> report -> merge 2. Effect seen: the D36 report and `post_pilot_check.py` list the 7
  `g4-freeze-prep` frozen files as differing from `2276c24` (expected; `INFERENCE`: in the real order the report runs
  before those merges and shows no difference). The controller-path zero-diff was empty throughout.
- `third_party_cad/robot/generated/xarm7_g2_1305+.xml` (git-ignored) was copied read-only from the main tree into the
  clone after the first report (see R-e below); the magnet tables were not copied.

## 2. Synthetic PR2 folder (`FACT`)

Built by `build_synth.py` (scratchpad, not committed) with `experiments/E9_scored_g4/run.py`'s **own** `execute()`
(`in_process=True`, a stand-in executor, as `test_pr2_report.py` does), so MANIFEST, STARTS (hash chain), LEDGER
(SHA-256 of every record and array), `_interrupted/`, kill-and-resume and logs are the runner's real format:

- 10 trials `PR2/s28151` ... `s28160`; each returns a committed D10 record and its `.trace.npz` / `.signals.npz`
  (`pilot_d10/run/results/D10/`) with runner fields removed, `seed` relabelled, `plan` pointed at the clone, and a
  `synthetic` field (`SYNTHETIC REHEARSAL DATA ... NOT a PR2 record, NOT a simulation result`). Peak RSS and free
  memory per record are the D10 source's (so A5 gives a realistic P).
- Start 1: `--stop-after 1 --stop-point after_link` (a raised exception instead of `os._exit(3)`), log ends
  `start1 exit 3`; start 2 resumes, reconciles `PR2/s28151`, moves its temporary hard link to
  `_interrupted/k2__PR2__.s28151.json.tmp`, writes 9 records, `start2 exit 0`; `PILOT_DONE`, `HEAD_at_launch.txt`
  (head `2276c24...`). STARTS 2 lines, LEDGER 10 lines.
- Variants: **all-pass** (odd seeds <- D10 `s28145`, even <- `s28146`, the two passing D10 records);
  **one-fail** (as all-pass, `s28157` <- D10 `s28147`, which stops with "A7d: drop suspected" at op 22);
  **incomplete** (all-pass with `s28160`'s record, arrays and ledger line removed).
- Marking: every record carries `synthetic`; logs, `HEAD_at_launch.txt` and `PILOT_DONE` carry a `# SYNTHETIC ...`
  line; MANIFEST's environment fields read `SYNTHETIC`; a `SYNTHETIC_README.txt` sits beside `run/`. LEDGER, STARTS
  and the `.npz` arrays carry no in-file marker: any added line or array would break their line-JSON format or the
  hashes the runner wrote (`ASSUMPTION`: acceptable, since the folder only ever lived in the deleted clone).
- Limits (`FACT`): each trial uses its D10 source's sequence, plan and `draw_seed`, so `run.load_trials` would refuse
  the list (draw_seed != seed + 500000); integrity and the report do not re-check that. `wall_s` is the builder's
  (seconds), so wall-time fields read 0 min. The clone's committed `pilot_r2/trials.json` was replaced by the
  synthetic list for the walk (REHEARSAL commits) and restored before the test rows.

## 3. The walk, step by step

Driver: `POST_PR2_TEST=1 PP_REPO=<clone> PP_P=<venv python> PP_PS=<ps stand-in printing a header only> bash
tools/post_pr2.sh ...` in WSL, guard on `PYTHONPATH`, `OMP_NUM_THREADS=1`.

| Step | Variant(s) | Result | Exit | Notes |
|---|---|---|---|---|
| refusal: no `PILOT_DONE` | (before copying data) | `REFUSED: .../PILOT_DONE does not exist` | 2 | pass |
| refusal: real `ps` | all-pass | refused: the real PR2 `run.py smoke` (this machine) | 2 | pass; the check sees the live pilot |
| `verify` | all-pass | logs listed, `start1 exit 3` / `start2 exit 0`, STARTS 2 / LEDGER 10, git status empty, STOP merge1 | 10 | **352 s**, almost all in WSL `git status` over `/mnt/c` (W1); spawn/resource_tracker not checked (F3, fixed) |
| `report` (D36) | all-pass | COMPLETE, verdict PASS, D8 PASS (150 handoffs), kill-resume PASS, `sections with errors: ['e_carry_slip']` | -> p200 | e error = git-ignored robot MJCF absent in a clone (R-e) |
| `post_pilot_check.py` (inside `report`) | all three | exit 1 "pilot running" / 2 (incomplete: frozen paths changed while not closed) | printed only | uses the real `ps` even in test mode (W2) |
| `p200` reading | all-pass | **PASS**; row 7 `UNREADABLE: KeyError: 'summary'` (section e error) | 10 | as designed (row 7 is a finding), but see W3 |
| `p200` reading | one-fail | **FAIL** (verdict NOT PASSED, `s28157` false, counting 9/1/0), row 7 = 0 (MJCF present) | 10 | pass |
| `p200` reading | incomplete | **INCOMPLETE** (9 of 10 records) | 10 | pass |
| wrong / missing `--outcome` | all three | `FAIL` vs PASS, `PASS` vs FAIL refused; no outcome after p200 refused; INCOMPLETE past derive refused | 2 | pass |
| `derive` A5 | all-pass, one-fail | `pr2_mem_threshold.py`: P 1.1114 GB (s28152, 1138.1 MB) -> 2.0; D36 `a` 2.0, agree | 10 at commit | pass |
| `derive` A5 | incomplete | STOP derive (resume or abandonment), walk ends; `pr2_mem_threshold.py` alone: exit 2 (not COMPLETE) | 10 / 2 | pass |
| `derive` A6 | all-pass, one-fail | ledgered keys sorted by seed, selfcheck key `PR2/s28151` | | pass |
| `derive` A8 | all-pass | `fill_rev3_pilot.py` filled 10, UNFILLED 1 (`carry`: section e error) | 0 | R-e |
| `derive` A8 | one-fail | filled 11 of 11; `SUGGESTED c2c_d42_fires` printed | 0 | pass; texts W4 |
| `derive` A8 | incomplete | `fill_rev3_pilot.py` alone: exit 2 (refuses unless COMPLETE) | 2 | pass |
| `commit`, `d3`, `merge2` STOPs | PASS and FAIL | texts as the template; FAIL branch: d3 asks for the RCA scope first | 10 | wording W5, W6 |
| `postmerge` | all-pass | `freeze_groups.py list` exit 0 (G1 1 / G2 1 / G3 6 / REST 37); controller zero-diff vs `2276c24` empty | 10 at d45 | pass |
| `d45`, `gif`, `freeze` STOPs | all-pass | as written; freeze STOP prints `G4_SELFCHECK_KEY=<key>` | 10 | W7 |
| kept re-judge (runbook step 7; not in `post_pr2.sh`) | all-pass, one-fail | `verdict.py --mode smoke` at the patched merged code: PASS (PROVISIONAL), exit 0 / NOT PASSED (PROVISIONAL), exit 1; writes `pilot_r2/run/verdict_runs/` | 0 / 1 | triggers F2 |

Report runtime 45 s (no MJCF) to 203 s (with section e); peak RSS 135 MB.

## 4. Freeze patch and freeze tests (`FACT`)

Appendix B and C of `docs/G4_FREEZE_EDITS_PROPOSAL.md` were extracted with the document's own awk line (SHA-256
`82e77234...` and `6dc1b96c...`, identical to section 4.1) and applied to the **merged** tree (not only to
`0f0258a`): both apply cleanly (the six files B touches are identical to `g4-freeze-prep`'s after the merges).
`tests/test_g4_verdict.py` with B only: 1 failed, 55 passed (the predicted R33A test). Then C, then
`E3A_selfcheck_defaults_pr2` with the A6 key `PR2/s28151` (applies cleanly on top of the `EXTRA_REST` edit).
The committed `pilot_r2/trials.json` was restored; the all-pass synthetic folder stayed in `pilot_r2/run` so the
selfcheck precondition could be checked.

| Row (one pytest process each; guard on) | Result | Exit |
|---|---|---|
| `tools/freeze_groups.py list` | G1 1 / G2 1 / G3 6 / REST 38 (`test_g4_check_plans.py` added), `unknown_env` {}, `partition_problems` [], REST ends with the 4 EXTRA_REST files; selfcheck precondition `PR2/s28151` ok | 0 |
| A `tools/test_run_logged.py`, `test_sim_import_graph.py`, `test_post_pilot_check.py`, `test_post_pr2.py` | **1 failed**, 71 passed: `test_sim_import_graph.py::test_audit_on_the_repository` (**F1**) | 1 |
| B `tests/test_freeze_groups.py` | 9 passed | 0 |
| C D36 `test_report.py`, `test_pr2_report.py`, `test_pr2_progress.py` | **1 failed**, 78 passed, 1 skipped: `test_pr2_report.py::test_live_pr2_partial_read_only` (**F2**); skip = `g4-prereview-fixes` branch absent in the clone (environment) | 1 |
| D E9 `test_fill_rev3_pilot`, `test_fill_scored_trials`, `test_pr2_mem_threshold`, `test_run_scored`, `test_seed_search` | 118 passed | 0 |
| F `tests/test_g4_verdict.py`, `test_g4_scored_list.py` | 86 passed | 0 |
| G `tests/test_g4_criteria.py` | 356 passed, 1 warning | 0 |
| H `tests/test_d45_inject.py` | 127 passed | 0 |
| J `test_existing_evidence.py`, `test_make_release_archive.py` | 29 passed | 0 |
| K `tests/test_g4_check_plans.py` (new, Appendix C) | 22 passed | 0 |
| `RUBIKNETIC_PY=$P bash tools/freeze_tests.sh --dry-run --log-dir <scratch>` | collected G1 35, G2 63, G3 92, REST 1965 tests; 0 collection errors, 0 skips, **0 blocked model builds**; `G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r2/run/results G4_SELFCHECK_KEY=PR2/s28151` (E3A exports); precondition `[MISSING] magnet near-field tables` (git-ignored, clone only) | 0 |

## 5. Scored-list tools (`FACT`)

`seed_search.py` (fake block): see section 5.1.

`fill_scored_trials.py`, test mode, through the real CLI on the test module's synthetic plans (`fill_drive.py`):
`--test-block` wrote 30 trials, 0 skipped draws, D6 0.0, `min_free_mem_gb` 2.0 (exit 0); the same `--out` again:
exit 1 (never overwritten); without `--test-block`: exit 1 (test-block seeds outside test mode); `--out
experiments/E9_scored_g4/scored_trials.json`: exit 1 (registered frozen path).

`run_scored.sh` with `RUN_SCORED_TEST=1 RS_REPO=<clone>`, a meminfo stand-in (8 GB), a `ps` stand-in and a `$P`
wrapper that sends `-c` snippets and `run.py scored --dry-run` to the real python but **never** runs a real start
(prints a stand-in line). A REHEARSAL freeze commit in the clone only set `FROZEN = True` and committed the test-block
list and its plans:

| Case | Result | Exit |
|---|---|---|
| S1 before the rehearsal freeze commit | `REFUSED: run.py FROZEN is not True` | 2 |
| S2 `G4_FREEZE_COMMIT` unset | refused | 2 |
| S3 real `ps` | refused: `run_pilot.sh` and `run.py smoke` of the real PR2 are running | 2 |
| S4 `G4_MEM_THRESHOLD_JSON` = 2.5 | `config.min_free_mem_gb 2.0 != 2.5` refused | 2 |
| S5 real `run.py scored --dry-run`, memory JSON = the all-pass `pr2_mem_threshold.py` output | dry-run refused by the scored_list rules (R5 sub-blocks, R9 re-run seeds: test-block seeds); launcher refused | 2 |
| S6 `--resume` without MANIFEST (dry-run stand-in) | refused | 2 |
| S7 dry-run stand-in, start stand-in | `HEAD_at_launch.txt` (`test_mode 1`), `start1 exit 0`, `RUN_DONE` | 0 |
| S8 again | `RUN_DONE exists ... never a restart` | 2 |

Before S1 the clone's index was refreshed once from WSL (`git update-index -q --refresh`, clone only); afterwards
every WSL `git status` in the launcher took seconds instead of minutes (W1).

### 5.1 `seed_search.py`

Run on the clone root (local branches `main`, `frz-rehearsal` only, so the branch scan is much smaller than in the
main tree with ~30 local branches; `INFERENCE`):

| Case | Result | Exit |
|---|---|---|
| `--seeds 990000-990009 --ack experiments/E9_scored_g4/seed_search_ack.json` (Appendix B's E9A file) `--own experiments/E9_scored_g4/scored_trials.json --own 'plans/*'` (the rehearsal freeze commit's list and plans) | **PASS**: 0 STRONG unacknowledged, 50 STRONG acknowledged (all `--own`: the list and 40 plan hits, on the work tree and on branch `frz-rehearsal`), 12 REVIEW (test files naming the fake block); 10 071 tree files, 2 branches; 166 s, 82 MB | 0 |
| `--seeds 28151-28160 --no-branches` (sanity: a used block) | **FAIL**: 44 STRONG in 22 files (the committed PR2 plans and compile summary, `out_pr2_partial/`, and the clone's synthetic D36 reports); none under `pilot_r2/run` or `pilot_r2/logs` (the synthetic records there were skipped, as the tool promises); 127 s | 1 |

`INFERENCE`: at the freeze the real block's own artifacts must be passed with `--own` exactly like this, or the
search fails on the registration itself; the readiness text should show that argument (it is in the tool's
docstring, not checked against the runbook here).

## 6. Findings

### Break a freeze-time check (decision or a fix on another branch)

- **F1 (`FACT`): Appendix C makes `tools/test_sim_import_graph.py::test_audit_on_the_repository` fail.** Appendix C
  adds `experiments/E9_scored_g4/pilot_r2/check_plans.py` and `make_trials.py` to the G4 `FROZEN_PATHS`;
  `tools/sim_import_graph.py` (branch `g4-launcher-fix`) places neither, so `classify_frozen` returns
  `unclassified` and the test asserts there is none. `sim_import_graph.py` itself still exits 0 (it fails only on a
  missing controller path), and the test is not in a freeze group (tools/), but it is a merge-plan section 9.6 check
  and section 4.1 of the proposal did not run it. `PROPOSAL` (verified in the clone: the test then passes, 7 passed;
  `sim_import_graph.py` exit 0), to go with Appendix C:

  ```diff
  --- a/tools/sim_import_graph.py
  +++ b/tools/sim_import_graph.py
  @@ -97,6 +97,7 @@ COMPILER_PATHS = (
       "experiments/D22_face_reach/graph.py", "experiments/D22_face_reach/reach.py",
       "experiments/D26_handoff_pilot/tour_plan.py", "experiments/D26_handoff_pilot/transit.py",
       "experiments/D26_handoff_pilot/turn_plan.py", "experiments/E9_scored_g4/plan_provenance.py",
  +    "experiments/E9_scored_g4/pilot_r2/check_plans.py", "experiments/E9_scored_g4/pilot_r2/make_trials.py",  # R-30 A plan gate
   )
  ```
  The class ("compiler", as `plan_provenance.py`; or "scoring") is a reviewer's choice; either clears the test.

- **F2 (`FACT`): the kept re-judge and the freeze test run conflict.**
  `experiments/D36_pilot_report/test_pr2_report.py::test_live_pr2_partial_read_only` (branch `g4-pr2-report`; in
  `EXTRA_REST`, so in the freeze REST group) runs on the live `pilot_r2/run/results` whenever a MANIFEST exists and
  asserts `not (PILOT_R2 / "run" / "verdict_runs").exists()`. The kept `verdict.py --mode smoke` re-judge of the pilot
  records "belongs to the freeze step" (`PR2_RUNBOOK.md` section 4; runbook step 7; N-R3-6 a) and writes exactly that
  folder. In the rehearsal, after the re-judge, the test failed (row C); with `verdict_runs/` moved aside the same test passed (1 passed), and failed again when it was put back. So if the re-judge is kept before
  `tools/freeze_tests.sh`, the freeze run reports 1 failed and FAILS. `PROPOSAL`, one of: (a) order the freeze step
  as freeze tests first, kept re-judge after (both at the freeze commit), written into runbook step 13; (b) change the
  test (on `g4-pr2-report`) to compare a snapshot of the pilot folder before/after its own report instead of
  asserting that `verdict_runs/` is absent (as the fixture tests already do with `snapshot()`); (b) is the robust
  one. Neither `post_pr2.sh` nor template Part A has a re-judge step today (W8).

### Fixed on this branch (tests first)

- **F3 (`FACT`): `post_pr2.sh verify` did not check what template A1 checks.** A1 lists runner, launcher, spawn
  worker and resource_tracker processes; the script's refusal pattern covers `run.py`, `seq_tour`, `run_pilot.sh`
  only, so an orphaned spawn worker or resource_tracker (the 2026-12-19 hang pattern) passed silently. Now `verify`
  lists `multiprocessing.spawn` / `resource_tracker` processes as a WARNING (not a refusal: another job's pool
  matches the same pattern) and prints "none" otherwise. New test
  `tools/test_post_pr2.py::test_verify_lists_leftover_spawn_workers_without_refusing` (2 cases) failed before the
  change and passes after; `tools/test_post_pr2.py`: 42 passed.

### Wording, order and environment (no fix made; for the user or the owning worker)

- **W1 (`FACT`)**: `verify`'s `git status --short --untracked-files=no` in WSL over `/mnt/c` took ~350 s on a
  2.9 GB, 10 016-file tree whose index was written by Windows git (`--no-optional-locks` never refreshes it). The real
  main tree is likely similar (`INFERENCE`). Template A1 says "~5 min" for the whole step; worth a note in A1 (or a
  one-off `git update-index -q --refresh` in WSL after PR2 has ended, which writes `.git/index`).
- **W2 (`FACT`)**: in test mode `post_pr2.sh` passes its `ps` stand-in to its own refusal only; `post_pilot_check.py`
  reads the real process list, so a rehearsal while PR2 runs shows exit 1 "pilot running". Harmless for the real walk
  (PR2 has ended then); the script only prints that exit code.
- **W3 (`FACT`)**: with section e in error, row 7 (`n_rca_required`) is `UNREADABLE` and the mechanical reading is
  still PASS (by the P-200 (1) rule row 7 is a finding). The p200 STOP text does not say that the RCA-trigger
  finding is unknown in that case. `PROPOSAL`: name an unreadable row 7 in the STOP text, or treat a section-e
  error as "re-report under a new name with the robot MJCF present" before the user confirms.
- **R-e (`FACT`, environment)**: D36 section e (`carry_slip.load_chain`) and `fill_rev3_pilot.py`'s `carry` marker
  need the git-ignored `third_party_cad/robot/generated/xarm7_g2_1305+.xml`. Present in the main tree (`FACT`: listed
  read-only); absent in any clone or fresh worktree.
- **W4 (`FACT`, synthetic artefact)**: the filled `rank8_stand` text read "10 of 2 planned rank-8 carries executed"
  (D10 plans reused by 5 trials each: planned uses are counted per distinct plan, executions per record) and `wall`
  read "0-0 min" (builder wall time). `INFERENCE`: real PR2 trials have 10 distinct, gated plans, so neither appears;
  the planned/executed mix is a latent oddity only if one plan were shared.
- **W5**: the `merge1` STOP text cites merge plan "section 7 steps 1-2", the `merge2` STOP "section 7 steps 3-7"; the
  plan says section 9.6 supersedes section 7 (same commands, so no behavioural difference).
- **W6 (`FACT`)**: template A9 lists `g6-offline-tools` and `g5-perception-kickoff` among the A9 merges; merge plan
  9.6 (findings R2-2, R2-3) and the `merge2` STOP put them after the G4 freeze. The template should follow 9.6.
- **W7**: the `freeze` STOP prints `G4_SELFCHECK_KEY=<key>` although `derive` computed the key; with E3A applied the
  variables are exported by `freeze_tests.sh` anyway.
- **W8**: names differ: template A8 / `PR2_RUNBOOK.md` step 5 write `PREREG_REV3_CANDIDATE_pr2_filled.{md,json}`,
  `post_pr2.sh` writes `PREREG_REV3_CANDIDATE_<name>_filled.*` (`..._pr2_pilot_final_filled`). `PR2_RUNBOOK.md`
  step 6's commit list does not name the two files the orchestrator adds, `<name>_p200_check.json` and
  `<name>_mem_threshold.json` (commit them with the report, or say they are scratch). No re-judge step (F2).
- **W9 (`FACT`)**: `freeze_tests.sh --dry-run` exits 0 with a `[MISSING]` precondition (by its docstring a missing
  one makes tests skip or fail in the full run); the dry run is therefore not a precondition gate on its own.

## 7. Reproduction

Scratch scripts (not committed; the clone and the scratch folder were deleted): `build_synth.py CLONE OUT pass|fail`
(section 2), `wsl.sh` (cd into the clone, refuse any cwd outside the scratchpad, guard on `PYTHONPATH`), walk scripts
calling `post_pr2.sh` as in section 3, `fill_drive.py`, `rs_fakepy.sh` / `rs_fakepy_dry.sh`. Clone commits were all
labelled `REHEARSAL` and never left the clone (push URL `DISABLED`).
