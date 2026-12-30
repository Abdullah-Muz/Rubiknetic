# Scored-run rehearsal on synthetic data (2026-12-19)

**Status: REHEARSAL record. Nothing here is a G4 result, a PR2 result or a simulation.** Everything ran in a
throwaway clone under the session scratchpad (`git clone -c core.autocrlf=false --no-checkout` of this worktree's
repository, push URL set to `DISABLED`, deleted at the end). The scored rules were remapped to the fake block
990000-990999 **in the clone only**; every record is a criteria-passing synthetic seq_tour record built by a stand-in
executor (from `tests/test_g4_criteria.py`), marked `synthetic` in the record and in its signals array. Nothing in the
main tree (`C:\dev\Rubiknetic`), the stale OneDrive copy, or `experiments/E9_scored_g4/pilot_r2/run/` and `logs/` was
read or written. No MuJoCo model was built: every Python process ran with the scratch `sitecustomize` guard on
`PYTHONPATH` (any `MjModel.from_*`, `MjSpec.compile` or `Renderer` raises and is logged); the guard log stayed empty.
Peak RSS of any process 83 MB (seed search). No file under any `FROZEN_PATHS` was edited in a real worktree;
`docs/DECISION_LOG.md` and `RUBIKNETIC_MASTER_SPEC.md` were not touched. Labels: `FACT` (observed here, with the
command), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

It continues the freeze rehearsal of the same day (`docs/G4_FREEZE_REHEARSAL_2026-12-19.md`, which stopped at
`run_scored.sh` with a stand-in start) through the scored run itself: merged tree, freeze patches, fake seed block,
filler, launcher through a kill and two resumes to completion, the §7.6 re-runs, the verdict, and an independent
re-score.

**Result in one line (`FACT`):** the chain skeleton -> synthetic compile (one skipped draw) -> `fill_scored_trials.py`
(exit 3 asking for the replacement draw, then exit 0) -> `scored_list.py` check -> `check_plans.py` -> `seed_search.py`
-> freeze commit -> `run.py scored --dry-run` -> `run_scored.sh` start 1 (run.py SIGKILLed mid-run, exit 137) -> start 2
`--resume` (MemoryError interruption, exit 3) -> start 3 `--resume` (exit 0, `RUN_DONE`) -> two `selfcheck.py rerun`
(identical) -> `verdict.py --mode scored` (**PASS, final**, exit 0) -> independent re-score (agrees) works end to end;
a NOT PASSED variant and an INCOMPLETE / stopped variant also give the expected statuses and exit codes. One plain
launcher bug was fixed (SR-3, test first); one criteria-side reporting gap became a decision item with an exact diff
(SR-5); the rest are manual steps and findings for the user.

## 1. Setup (`FACT`)

```bash
S=<session scratchpad>/srh                                            # Git Bash
git clone -q -c core.autocrlf=false --no-checkout /c/dev/Rubiknetic_wt_postpilot $S/mr && cd $S/mr
git remote set-url --push origin DISABLED; git config core.autocrlf false; git config user.name/user.email <as main>
git checkout -q -b srh origin/main                                                     # 3a52572
git merge -q --no-ff --no-edit origin/g4-launcher-fix                                  # f8510f7
git merge -q --no-ff --no-edit origin/g4-pr2-report                                    # 3399496
git show origin/g4-postpilot-prep:experiments/E9_scored_g4/patches/p200_4_extra_rest.patch | git apply --check   # OK
git show origin/g4-postpilot-prep:experiments/E9_scored_g4/patches/p200_4_extra_rest.patch | git apply --index && git commit
for b in g4-freeze-prep g4-d45-inject g4-tour-gif g4-postpilot-prep g7-repro-guide; do git merge -q --no-ff --no-edit origin/$b; done
#        0f0258a        d086e72       a8fc89c     1fec356           4d05233
```

- Merge order = `POST_PR2_MERGE_PLAN.md` section 9.6 (merge 1, P-200 (4) patch, merge 2); 0 conflicts (two READMEs
  auto-merged, as before). `core.autocrlf=true` is set system-wide on this machine (`C:/Program Files/Git/etc/
  gitconfig`): a clone without `-c core.autocrlf=false` would check out the `.sh` files with CRLF for WSL bash
  (environment; the main tree is already checked out).
- Freeze patches, extracted from `docs/G4_FREEZE_EDITS_PROPOSAL.md` with its awk line (SHA-256 of B `82e77234`, C
  `6dc1b96c`, identical to its section 4.1) and applied in this order, each `git apply --check` clean on the merged
  tree: Appendix B, Appendix C, E3A (key `PR2/s28151` as in the freeze rehearsal), E4A, E7A.
- **REHEARSAL-only remap (manual, clone only):** `scored_list.py` `SCORED_SEED_RANGE`, `SEED_SUB_BLOCKS` and
  `RERUN_SEEDS` shifted to 990000+ (the same shift as `fill_scored_trials.fake_block_rules()`), so the real
  `run.py scored --dry-run`, `load_trials`, the scored-list rules R1-R10 and `verdict.py --mode scored` all judge the
  fake block (the freeze rehearsal could not get past S5 for that reason). This is the one place where the rehearsal
  differs from the real code path.
- Git-ignored robot model: `artifacts()` reads `third_party_cad/robot/generated/xarm7_g2_1305+.xml` and its
  calibration JSON; a one-line SYNTHETIC placeholder was written in the clone (the main tree has the real files, R-e of
  the freeze rehearsal).

Stand-ins (scratch, not committed; section 7): `srh_standin.StandInExec` (run.py's executor interface:
`reset_phase`, `simulation_started`, `run_tour`, `teardown`, `artifact_paths`); `driver.py` = the clone's own
`run.main()` with only the executor default swapped (so every refusal, git check, manifest, STARTS hash chain, spawned
worker with `max_tasks_per_child=1`, ledger, compute line and exit code is run.py's); `fakepy.sh` (`RS_P`: every call to
the real venv python except a scored **start**, which goes to `driver.py`); `fakeps.sh` (`RS_PS`: the real `ps`, lines
of this clone only, because the live PR2 pilot would refuse every start: freeze rehearsal S3); `rerun_driver.py`
(`selfcheck.main()` with the stand-in executor).

`FACT` (stand-in check, before the run): `criteria.evaluate_record` passes the stand-in record of every block (clean,
TF1-TF5 at the fault op the filler assigns: b_receive op 1 for TF1/TF2/TF5, turn op 3 for TF3/TF4); TF5 needed a C2c
window on its drop entry (`8 thresholds NOT_CHECKABLE: C2c windows not recorded` otherwise, P-198).

## 2. The walk, step by step (`FACT`; WSL, guard on, `OMP_NUM_THREADS=1`; readiness step numbers)

| Step | Command (clone root) | Result | Exit |
|---|---|---|---|
| 2 skeleton | `scored_list.py --skeleton` | 30 trials, `selfcheck_rerun` [G4-1/s990000, G4-1/s990001], config 2.0 / 5.0 / fail / workers 1, `seed_ranges` [[990000, 990999]] | 0 |
| 3 compile (synthetic) | `mk_compile.py . <dir> summary_r0.json --skip-graph 990005` | 30 draws, 29 plans; draw 1490005 a planner failure (`fail.kind = graph`) | 0 |
| 5 filler, try 1 | `fill_scored_trials.py --test-block --seed-list skeleton.json --plans <dir> --summary-json summary_r0.json --compiler-commit <HEAD> --min-free-mem-gb 2.0 --out <scratch>` | `NEED COMPILE: G4-1/s990005: draw 1491005 (r=1) not in any summary`, prints the `--seeds 1491005` to compile; nothing written | **3** |
| 3' replacement compile (synthetic) | `mk_compile.py ... summary_r1.json --skip-graph 990005 --replacement-only` | 1 plan (draw 1491005) | 0 |
| 5 filler, try 2 | same with both `--summary-json` and `--report` | 30 trials, 1 skipped draw (`not_plannable`, D6 `excluded`), D6 1/31 = 0.0323 (stop above 0.05) | 0 |
| 5 check | `scored_list.py <list>` | `undecided: none`, `problems: none` | 0 |
| 4 plan gate | `pilot_r2/check_plans.py --seeds 990000-990019,990500-990509 --replace 990005=1:not_plannable --plans <dir>` | 30 of 30 FAIL, **G6 only** (synthetic plans record no `clear_m` / `score_m` / `ok`); G1-G5 pass. Not meaningful on synthetic plans (`FACT` for comparison: the 12 committed PR2 plans pass G1-G6, run today) | 1 |
| 2 seed search (freeze form) | `seed_search.py --seeds 990000-990999 --ack seed_search_ack.json --own '<dir>/*'` | **PASS**: 0 STRONG unacknowledged, 60 STRONG acknowledged (all `--own`), 16 REVIEW (test files naming the fake block); 2 min 43 s, 83 MB, 10 055 tree files, 2 branches | 0 |
| 7 freeze commit | `FROZEN = True`; list copied to `experiments/E9_scored_g4/scored_trials.json` (manual, M2); plans added; commit `59191ee` (= `G4_FREEZE_COMMIT`) | | |
| (env) | `git update-index -q --refresh` in WSL after the Windows-git commit | 189 s; afterwards `git status --untracked-files=no` 9 s | 0 |
| 8 dry run | `run.py scored --dry-run` | G4-1 20, G4-2..G4-6 2 each, both holds; "30 trials; 1 skipped draws listed" | 0 |
| 7 groups | `tools/freeze_groups.py list` | (as the freeze rehearsal) | 0 |
| 10 start 1 | `RUN_SCORED_TEST=1 RS_REPO=<clone> RS_P=fakepy.sh RS_PS=fakeps.sh G4_FREEZE_COMMIT=59191ee G4_MEM_THRESHOLD_JSON=<2.0 file> bash experiments/E9_scored_g4/run_scored.sh` with the stand-in told to SIGKILL run.py when it reaches s990007 | pre-flight and dry run pass; `HEAD_at_launch.txt` (MemAvailable 8.04 GB); 7 records; run.py killed; `run_logged` reaped the orphaned spawn worker and the resource_tracker (`launcher: 2 process(es) ... sent TERM`); `start1 exit 137`; no `RUN_DONE` | **137** (40 s) |
| refusal | same command without `--resume` | `REFUSED: ... has a MANIFEST: ... the user decides: --resume, or stop and verdict.py --run-stopped` | 2 |
| 11 start 2 | `... run_scored.sh --resume`, stand-in raises MemoryError at s990502 | STARTS line 2 (present 7, orphans 0, reconciled 0, stopped 0, porcelain []); s990007 re-run from the start (lost tour); 15 records; `INTERRUPTED after 28 s: MemoryError ... Resume with the same command.`; `start2 exit 3` | **3** (51 s) |
| 11 start 3 | `... run_scored.sh --resume` | 8 records (the fault blocks; safe stops as built); `complete: 8 records written this start`; `start3 exit 0`; `RUN_DONE` | **0** (41 s) |
| refusal | `--resume` and a plain start after the end | `REFUSED: .../RUN_DONE exists: the scored run has ended; next is verdict.py ..., never a restart` (both) | 2, 2 |
| 12 §7.6 re-runs | `rerun_driver.py .../selfcheck.py rerun experiments/E9_scored_g4/results G4-1/s990000 --as-runner-worker`, then `G4-1/s990001` | `IDENTICAL`, trace and signals equal, attempts 1 and 2 logged in `selfcheck_runs/` (6.9 s, 58 MB each) | 0, 0 |
| 13 verdict | `verdict.py experiments/E9_scored_g4/results --mode scored` | **PASS**, `run.py FROZEN: True; final: True`, integrity holds, 3 starts, both re-runs identical, unresolved none, blocks 20/20, 2/2 x 5, D6 1/31, kept under `verdict_runs/` (9.0 s, 55 MB) | **0** |
| 13 integrity | `integrity.py experiments/E9_scored_g4/results --trials experiments/E9_scored_g4/scored_trials.json` | `INTEGRITY OK (criteria decide)` (9.4 s) | 0 |
| 13' re-score | `rescore.py results scored_trials.json <kept verdict JSON>` (section 4) | PASS; status, failed trials and per-block counts equal to the verdict's; no symbolic finding | 0 |

State after the run (`FACT`): STARTS 3 lines (hash chain checked by the verdict), LEDGER 30 lines, `_interrupted/`
empty, `scored_logs/` = `HEAD_at_launch.txt` (3 blocks), `start1.log`..`start3.log` (each ending `start<k> exit N`),
`RUN_DONE`; results 2.0 MB (synthetic arrays are tiny), `selfcheck_runs/` 170 kB. `results/`, `scored_logs/`,
`selfcheck_runs/` and `verdict_runs/` are **not** git-ignored on the merged tree (`git check-ignore`), so they can be
committed as the runbook says.

### 2.1 Variants (`FACT`; `variant.py` = `run.execute` with the stand-in executor, spawned workers, git checks on, into a scratch folder; same registered list)

| Variant | Verdict | Exit | Re-score |
|---|---|---|---|
| B: s990003's record has core slip 1.2 mm on its last turn | **NOT PASSED (PROVISIONAL)**; failed `G4-1/s990003: [5.2 core-slip] t10 L: 1.200 mm > 1.0`; blocks G4-1 19/20; provisional only because the variant folder has no §7.6 re-runs | 1 | NOT PASSED, agrees |
| C: interrupted at s990505 (MemoryError), not resumed (25 of 30 records) | **INCOMPLETE (PROVISIONAL)** | 1 | INCOMPLETE, agrees |
| C with `--run-stopped abandoned` | **NOT PASSED (PROVISIONAL)** (Appendix B R33A: a stopped INCOMPLETE run with no failed record is NOT PASSED); still provisional: no §7.6 re-runs (SR-6) | 1 | INCOMPLETE (the re-score does not model `--run-stopped`; by design) |

## 3. Manual steps (everything the operator typed that no tool does)

- **M1** The REHEARSAL remap of the scored rules (rehearsal only; the real block needs none).
- **M2** The filler never writes the registered path (`fill_scored_trials.py` refuses `experiments/E9_scored_g4/
  scored_trials.json` and, in test mode, any path in the repository): at the freeze commit the approved list is
  **copied by hand** to `scored_trials.json`. The readiness doc (step 5, step 7.1) and runbook step 13 should name the
  copy (`cp <approved list> experiments/E9_scored_g4/scored_trials.json && git add ...`) and say that the plans folder
  is committed in the same commit (`run_scored.sh` refuses an uncommitted plan; run.py hashes plans by repository path).
- **M3** The replacement compile: the filler stops with exit 3 and prints the draws; the operator compiles them with the
  same args, tag and note and reruns the filler with both summaries (worked as documented).
- **M4** The seed search at the freeze needs `--own` for the block's own artifacts (list, plans, and any compile
  summary kept inside the repository); written into readiness step 2 today (G1).
- **M5** One `git update-index -q --refresh` in WSL after any Windows-git commit to the tree the launcher runs in
  (189 s here); without it every WSL `git status` in the launcher re-hashes the tree (freeze rehearsal W1). In the real
  flow the freeze commit is made with Windows git, so this belongs before the first start.
- **M6** `G4_MEM_THRESHOLD_JSON`: in the real flow the `pr2_mem_threshold.py --out` file of step 1; it lives in `/tmp`
  in the readiness text, which does not survive a WSL restart between step 1 and the launch (`INFERENCE`); keep it
  with the freeze log.
- **M7** The §7.6 re-runs and the verdict are bare commands (no launcher); the operator types them after `RUN_DONE`.

## 4. Independent re-score (`FACT`; scratch tool `rescore.py`, read-only)

No committed G4 counterpart of `tools/verify_g1.py` / `verify_g2.py` / `verify_g3.py` exists (`git grep` on all
branches). For this rehearsal a scratch re-score was written that does **not** call `verdict.py` or `integrity.py`:
LEDGER SHA-256 of every record and array recomputed with `hashlib`; per record `criteria.evaluate_record` called
directly; a symbolic re-check with `rubiknetic.cube_logic` only (moves = `random_scramble(6, draw_seed)`, every
completed turn's observed state = the state replayed from SOLVED, final state of a complete tour = the scramble
applied); the record's fault and plan equal the registered trial's; then status, failed set and per-block counts are
compared with the kept verdict JSON. Results in the table above (2.7 s, 44 MB). It shares `criteria.py` with the
verdict (by design: the criteria are the frozen definition), so it is independent of the verdict *driver*, integrity
code and aggregation, not of the per-record criteria.

`PROPOSAL` (SR-7, U decides): a committed `tools/verify_g4.py` on the pattern of `verify_g2.py` (read-only, audit
hook, compares a fresh `verdict.verdict()` and the re-score above with the committed `VERDICT_*.json`), written and
tested on synthetic folders before the scored run ends, so the G4 closure gets the same records-only re-check as G1-G3.
Not written here (new tool; scope for U).

## 5. Findings

| Id | Finding | Kind | Status |
|---|---|---|---|
| SR-1 | `FACT`: with the rules remapped, every stage from the skeleton to a **final** PASS runs on the real code paths; the registered refusals fired where expected (filler exit 3, MANIFEST without `--resume`, `RUN_DONE`). | confirmation | – |
| SR-2 | `FACT`: a SIGKILL of run.py mid-run (out-of-memory pattern) is handled: `run_logged` reaps the orphaned spawn worker and resource_tracker, the log ends `start1 exit 137`, the next start resumes with nothing to reconcile (the tour in flight is lost and re-run). | confirmation | – |
| SR-3 | `FACT`: after exit 137 the launcher printed only "exit 3 -> the user decides", hiding that run.py was killed (memory). | plain bug (non-frozen launcher) | **fixed** on this branch, test first (`test_killed_start_is_named_as_a_signal_and_resumable_on_request`: failed before, `test_run_scored.py` 25 passed in the merged clone; skips on this branch until `tools/run_logged.sh` is merged) |
| SR-4 | `INFERENCE` (code, `run_scored.sh:116`, `:163`): the launcher refuses any tracked change. `results/`, `scored_logs/`, `selfcheck_runs/` are not git-ignored. If the operator commits `STARTS.txt` / `LEDGER.txt` after a start (the §7.3 `PROPOSAL` in readiness step 11 and the verdict docstring), every later start modifies tracked files (STARTS, LEDGER, `HEAD_at_launch.txt` is appended before each start), so the next `--resume` is refused unless the operator commits again after **every** start. Safe (a refusal, no data loss), but it must be written into the procedure; the synthetic test repository of `test_run_scored.py` git-ignores both folders, so the tests never see it. | procedure | `PROPOSAL` (U): either "commit after every start, before any resume" in runbook step 14, or exempt the run's own output folders from the tracked-change refusal (launcher change, with a test using a non-ignoring repository) |
| SR-5 | `FACT`: the verdict reported "0 carries in 22 clean/TF1 records ... RCA trigger: not tripped by any computed carry" although every one of those records executed a carry op: `criteria.carry_report` finds carries only from the trace's phase rows and never compares with the record's completed carry ops, so a trace without carry rows reads as "no carry, no trip" instead of "not computable". (Synthetic traces have 4 rows; real traces have every phase, so `INFERENCE`: unlikely to bite, but the pre-registered RCA trigger should not depend on it.) | reporting gap in a frozen file (`criteria.py`) | **decision item**, exact diff in section 5.1 |
| SR-6 | `FACT`: a stopped run (`--run-stopped abandoned`) with no failed record is NOT PASSED by R33A, but stays PROVISIONAL until both §7.6 re-runs exist, i.e. an abandoned run still needs ~2 tours (~5-6 h) of re-runs to become a final NOT PASSED. | decision | `PROPOSAL` (U): either accept (re-runs always required for a final status) or let `--run-stopped` waive the §7.6 requirement for a NOT PASSED (verdict.py, frozen; diff not written) |
| SR-7 | No committed G4 records-only re-check tool (section 4). | gap | `PROPOSAL` (U) |
| SR-8 | `FACT`: `check_plans.py` cannot be rehearsed on synthetic plans (G6 needs recorded clearances); the real gate was checked on the committed PR2 plans instead (12/12 PASS today). | limit | – |
| SR-9 | `FACT`: the launcher run itself is short (pre-flight 18-40 s per start in this clone, dominated by WSL `git status` over `/mnt/c`); the dry run inside the launcher re-checks the list, so a list or plan edited after the freeze is caught twice (dry run and frozen-path zero-diff). | confirmation | – |
| SR-10 | `FACT`: the compute line prints "D10 pilot 8.9 h" for `D10_COMPUTE_H = 8.95` (E2A, `f"{8.95:.1f}"`), as the proposal already notes. | cosmetic | unchanged |

Not exercised (limits): a kill during a file write (the stop points; PR2's kill-and-resume and the runner tests cover
them); a low-memory wait (`MEMWAIT`); a real artifact set; the 6-start cap (the launcher test covers it); real record
sizes and verdict runtime on ~25 MB records (section 6 of the readiness doc estimates them from D10).

### 5.1 SR-5 diff (decision item; `PROPOSAL`, not applied; base: the merged tree with Appendix B + C, clone commit `97a1b12`; `criteria.py` and `tests/test_g4_criteria.py` are frozen paths)

```diff
--- a/experiments/E9_scored_g4/criteria.py
+++ b/experiments/E9_scored_g4/criteria.py
@@ -1654,6 +1654,12 @@ def carry_report(rec: dict, trace=None, phase_names=None) -> dict:
             cur.append(nm)
         else:
             cur = None
+    done = rec.get("ops_completed")
+    if isinstance(done, int) and not isinstance(done, bool) and isinstance(rec.get("ops"), list):
+        n_done = sum(1 for o in rec["ops"][:done] if str(o).split(":")[0] == "carry")
+        if len(groups) < n_done:                     # scored-run rehearsal SR-5: never "0 carries" for executed carries
+            out["problems"] = [f"the trace has {len(groups)} carry phase group(s) for {n_done} completed carry op(s)"]
+            return out
     pose = rec.get(POSE_FIELD) if isinstance(rec.get(POSE_FIELD), dict) else {}
     for n_c, phs in enumerate(groups, start=1):
         c1 = phs[0]
--- a/tests/test_g4_criteria.py
+++ b/tests/test_g4_criteria.py
@@ -1501,6 +1501,19 @@ def test_carry_report_values():
     assert [s["carries"] for s in c["segments"]] == [[1], [1], [2]]         # D32's segment rule, incl. trace start
 
 
+def test_carry_report_not_computable_when_the_trace_lacks_completed_carries():
+    """Scored-run rehearsal 2026-12-19 SR-5: a trace with fewer carry phase groups than the record's completed carry
+    ops is NOT_COMPUTABLE (listed), never "0 carries" with the RCA trigger reported as not tripped."""
+    tr, names = carry_trace()
+    rec = dict(carry_record(), ops=["carry", "b_receive", "carry", "carry"], ops_completed=4)
+    c = C.carry_report(rec, tr, names)
+    assert c["status"] == "NOT_COMPUTABLE" and "2 carry phase group(s) for 3 completed carry op(s)" in c["problems"][0]
+    assert C.carry_report(dict(rec, ops_completed=3), tr, names)["status"] == "OK"     # 2 completed: computed
+    assert C.carry_report(carry_record(), tr, names)["status"] == "OK"                # no ops_completed: as before
+    s = C.carry_summary({"X/t": {"info": {"carries": c}}})
+    assert s["n_carries"] == 0 and s["not_computable"] == [{"trial": "X/t", "problems": c["problems"]}]
+
+
 @pytest.mark.parametrize("post, trips", [((0.0999, 0.0, 0.0), False), ((0.0, 0.08, 0.07), True)])
```

Validation (`FACT`, a clean worktree of the clone at `97a1b12`, i.e. before the rehearsal remap and freeze commit):
both hunks `git apply --check` clean; the new test alone **fails** (1 failed); with the code hunk
`tests/test_g4_criteria.py` 357 passed (1 warning), `tests/test_g4_check_plans.py` 22 passed,
`tests/test_g4_verdict.py` 56 passed + 1 failed **before and after** the change
(`test_scored_rerun_cannot_choose_its_folder`: `git rev-parse` fails in WSL inside a `git worktree` whose `.git` file
holds a Windows path; environment, not the patch); on the six committed D10 records and traces `carry_report` is
unchanged (status OK, carries found = completed carry ops: 2, 8, 5, 2, 3, 2). Behaviour: report only (P-187 N-R3-2 A);
the verdict status never depends on it. Not run: `tests/test_scored_g4_runner.py` on the patched tree (in the
rehearsal clone it fails on the REHEARSAL freeze state, not on this hunk).

## 6. Reproduction

Scratch files (not committed; deleted with the clone): `bin/srh_standin.py`, `driver.py`, `rerun_driver.py`,
`variant.py`, `mk_compile.py`, `rescore.py`, `fakepy.sh`, `fakeps.sh`, `w.sh` (cd into the clone, refuse any other
cwd, guard on `PYTHONPATH`, then source a step file) and the step files `s1.sh`..`s8.sh`. Clone commits were all
labelled `REHEARSAL` and never left the clone (push URL `DISABLED`). Note for a re-run: `wsl -- bash script ARGS`
re-parses ARGS in the Linux login shell (`$P` in a single-quoted argument was expanded there, empty), so pass a step
file, not a command string.
