# Independent review of D53 (G6 S1 tools T-1..T-6), branch `g6-s1-tools` at `9d5f782`

Reviewed 2026-12-20 (UTC) by an independent reviewer. I did not write this code and reviewed it cold, looking for ways
to break it. Labels: `FACT` (code read or a probe / command run), `INFERENCE`, `PROPOSAL`.

**Scope.** `experiments/D53_g6_s1_tools/` (README, `real_start.py`, `g4_freeze_pin.py`, `s1p2_compile.sh`,
`s1p2_preflight.py`, `s1_trial_list.py`, `s1_contract_check.py`, `d53_common.py`, patches 0001-0004, tests) and
`src/rubiknetic/g6/seq_tour_adapter.py`, `src/rubiknetic/g6/g4_freeze.py`. Context, read only: D49 (`g6_exec.py`,
`g6_rerun.py`, `g6_verdict.py`, `g6_integrity.py`, `S1_PILOT_PLAN.md`, `REAL_EXECUTOR_INTEGRATION.md`), the G4
executor `experiments/D28_g4_planner/seq_tour.py`, the G4 runner `experiments/E9_scored_g4/run.py` and `criteria.py`.

**Method (`FACT`).** Code read, then 13 probes in `probes/test_review_d53_probes.py`. Each probe asserts the behaviour
the gate should have and is marked `xfail(strict=True)` with its finding id. Each was also run once with `--runxfail`
to confirm that it fails for the stated reason (the assertion or the missing refusal) and not because of a setup
error. In the worktree (WSL, `PYTHONPATH=src`) the probes give **13 xfailed (24.4 s)**:
`pytest -q -p no:cacheprovider -o addopts="" experiments/D53_g6_s1_tools/probes`. The D53 suite is unchanged by
them: 73 passed, 2 skipped. Only a fake `seq_tour`, a fake compile command and throwaway git repositories under
pytest's `tmp_path` were
used. No MuJoCo, no simulation, compile or rendering. No `pilot_r2` file was read. The repository's
`docs/DECISION_LOG.md` was read only. Patches: §4.

## 1. Verdict

**NOT READY TO WIRE (changes required before patch 0001 / 0003 are applied and before `REAL_EXECUTION_ENABLED` is
set).**

- **What is sound (`FACT`).** The G4 freeze-pin logic. The adapter's interface and binding checks. Fail-closed git
  handling. The refusal order. The documented gates all hold against the obvious attacks:
  - flag off;
  - approval missing, malformed or naming no row;
  - pin absent, rewritten, for a non-ancestor commit, or a later commit with frozen paths changed;
  - frozen file changed or stray (untracked) file added after pinning;
  - resume with another pin or another approval id;
  - a wrong spec hash or a duplicate seed in the pins file;
  - an edited plan after the trial list was built (the runner's own plan hash check);
  - a seed outside 52000-52099.

  The adapter keeps every failure that the D10 replay offers (4 of 6 records still fail through `g6_exec.execute`).
- **What fails.** The **approval gate S2 is effectively vacuous**: H1. Any decision-log row that contains the text
  "G6" opens it. Rows committed today, for example P-194 (G4 memory fixes) and P-204 (G6 judging clarifications),
  already do. So does a row that *refuses* the run, or a row that exists only in an uncommitted working copy (M1).
  Nothing binds the approval to the trial list or to the R10 re-run (H1, M3).
- **Mapping.** The adapter/verdict path counts records **without the D42 fields** as passes (M2). G6 records are
  smoke, so `criteria.d42_online_failures` judges them as pre-D42.

None of this is exploitable today, because `REAL_EXECUTION_ENABLED = False` and no pin exists. All of it should be
fixed before those two change.

Counts: **High 1, Medium 4, Low 8** (13 findings; 13 probes, all strict xfail; L8 is the patch staleness of §4 and
has no probe). Plus 5 documentation items (§3).

**Before wiring, in this order (`PROPOSAL`):** H1, M1, M2, M3, M4, then regenerate 0002 / 0003 (L8). The Low items
L1-L7 can follow.

## 2. Findings

Each entry: severity, where (file:line at `9d5f782`), probe, what happens (`FACT`), proposed fix (`PROPOSAL`).

### High

**D53-H1. The real-start approval (S2) accepts any row containing "G6" and is not bound to the run.**
`d53_common.py:73-85` (`approval_problems`, `must_mention=("G6",)`, `must_quote=()`), called by
`real_start.py:62`. Probes: `test_H1_rows_that_are_not_a_g6_run_approval_do_not_open_the_gate`,
`test_H1_one_approval_row_does_not_open_runs_of_another_trial_list`.

What happens (`FACT`):
- `--approval P-194` passes S2 with the checked-in decision log. P-194 approved the G4/G6 memory fixes F1/F2 for a G4
  pilot; it is not a G6 machine-time approval.
- A row reading "G6 real start NOT approved; deferred" passes too.
- A row that quotes the registered-list SHA-256 of list A also opens a run of a different list B in another folder.

`S1_PILOT_PLAN.md` gate 3 asks for "a user approval row for the machine time of each part". The Part-2 compile
launcher already enforces that: R2 requires the row to quote the pins-file SHA-256. The real start does not, although
it is the more expensive step (≈ 14-22 h of machine time).

Fix (`PROPOSAL`): require the row to quote the trial list's `registered_list_sha256`. The value is in
`<list>_registration.json` from T-4. Pass it as `must_quote` from `prepare`. Optionally also require a fixed phrase
(for example "G6 machine time approved"). Record the quoted hash in `environment.g6_approval`. Give the R10 re-run
the same rule: it must quote the original list's hash, or the original run's approval must be reused (see M3).

### Medium

**D53-M1. Approval rows (and the G4 sign-off row for P7) may come from an uncommitted working copy.**
`d53_common.py:48-62` reads the checkout's `docs/DECISION_LOG.md` first and `find_row` returns the first match.
`real_start.prepare` (`real_start.py:102`) has no clean-checkout check. Probe:
`test_M1_uncommitted_approval_row_is_refused`.

What happens (`FACT`): a row appended to the working copy and never committed opens S2. The same reader feeds P7 of
the pin check (`g4_freeze_pin.py:68`; `real_start` passes the joined texts at line 75). So an uncommitted "sign-off"
row also validates a pin. `s1p2_compile.sh` avoids this only because its R5 refuses a dirty checkout. `real_start`
and `g6_exec.execute` check only the G4 frozen paths.

Fix: read approvals only from committed text: `git show HEAD:docs/DECISION_LOG.md` (and `main:`). Or refuse when
`git status --porcelain -- docs/DECISION_LOG.md` is non-empty. Do the same in `g4_freeze_pin.py check`.

**D53-M2. Records without the D42 fields pass the G6 verdict.**
`seq_tour_adapter.py:105-121` checks shape and binding only. Through `g6_exec.run_job` (`scored` = False, smoke),
`criteria.d42_online_failures` (`criteria.py:725-731`) judges a record without `carry_logs` and the D42
`online_rules` keys "as before D42". The P-197 protection applies to `scored is True` only. Probe:
`test_M2_records_without_the_d42_fields_do_not_pass`.

What happens (`FACT`): through the real adapter and the fake `seq_tour`, the six D10 records carry no `carry_logs`.
`run_verdict` gives `k_success = 2`. The existing `test_dev_seed_run_equals_the_fake_executor_run` asserts exactly
that. Every G6 record will be smoke, and the pinned executor always writes the D42 fields (`seq_tour.py:303-309`). A
G6 record without them therefore means a wrong executor or a lost field, and it should not count as a pass. T-6
(`s1_contract_check.py` C2) catches this, but only on one record and only when someone runs it.

Fix: in the adapter, refuse (a `ValueError`, which `run_job` turns into a failing harness record) a record that is
not `criteria.d42_record`. Or require `carry_logs` and the three D42 `online_rules` keys. Or have the G6 verdict
apply the P-197 rule to G6 records regardless of `scored`. Keep D10 fixture runs working with an explicit
fixture-only flag.

**D53-M3. The R10 re-run does not check the original run's G4 pin or approval.**
`real_start.py:152-170` (`rerun_real_start`) gates the re-run folder only. `g6_rerun.manifest_diffs`
(`g6_rerun.py:305-315`) compares only the `R4.ENV_COMPARED` keys of `environment`, so `g4_freeze` and
`g6_approval` are never compared between the run and its re-run. Probe:
`test_M3_rerun_under_another_pin_than_the_original_run_is_refused`.

What happens (`FACT`): the run is started under pin A. A later commit is made (non-frozen) and pin B is recorded.
`rerun_real_start` then accepts pin B and a different approval row. `INFERENCE`: if B's frozen code differed, the
re-run would mismatch, which is fail-safe. But a "REPRODUCED" verdict can pair two runs that were never made under
one recorded freeze, and the re-run's approval is unrelated to the run's.

Fix: in `rerun_real_start`, read `<out>/MANIFEST.json` and require `environment.g4_freeze == manifest_entry(pin)`.
Require the approval to equal the original approval, or to quote the original list's hash (H1). Add `g4_freeze` to
the keys `manifest_diffs` compares.

**D53-M4. The pin's decision row (P7) need only mention "G4" and quote the commit prefix.**
`g4_freeze.py:238-246`. Probe: `test_M4_pin_decision_row_must_be_a_sign_off`.

What happens (`FACT`): a row "G4 PR2 interim at `<sha>`: 4 pass 2 fail, cannot pass; G4 NOT signed off" validates a
pin of that commit. G4 pilot rows routinely quote commits and mention G4. A pin can therefore be recorded at any
pilot commit before sign-off. The other pin checks would then pass for as long as the frozen paths stay unchanged.

Fix: require a fixed sign-off phrase in the row (for example "G4 signed off" and "freeze commit `<sha>`"), as the
sign-off row will be written. Or have the user's sign-off row quote the full 40-hex commit, and require that.

### Low

**D53-L1. A resume compares the approval id, not the recorded row hash.**
`real_start.py:89`; `row_sha256` is recorded at line 116 but never compared. Probe:
`test_L1_resume_after_the_approval_row_was_rewritten_is_refused`. A row withdrawn or rewritten after the first start
still lets the run resume. Fix: compare `row_sha256` too, or refuse when it differs and report both texts.

**D53-L2. A malformed manifest `environment` raises `AttributeError` instead of a refusal.**
`real_start.py:85-89`. Probe: `test_L2_malformed_manifest_environment_is_a_refusal`. A manifest whose `g6_approval`
is a string (or a manifest that parses to a list) crashes `prepare`; `g6_exec.main` catches only `Refusal`. Fix:
type-check `env` and the `g6_approval` entry, and report a problem.

**D53-L3. Git-ignored files under frozen paths are invisible to P6.**
`g4_freeze.py:231` (`git status --porcelain --untracked-files=all`, no `--ignored`). Probe:
`test_L3_ignored_stray_file_under_a_frozen_path_is_seen`. A sourceless `pkg/injected.pyc` under a frozen folder
passes, and Python can import it. The G4 runner has the same check, so this is inherited and the severity is low.
Related (`INFERENCE`, no probe): the adapter puts the whole `experiments/D28_g4_planner` folder on `sys.path`, but
only some of its files are frozen, so a new module there is outside every check. Fix: add `--ignored` (listing
`__pycache__` as information) or clear the bytecode caches before a start; consider the folder itself as the
import-shadowing boundary.

**D53-L4. The trial-list builder accepts compiled plans without `g6_compile` provenance.**
`s1_trial_list.py:108-112` (no `spec_sha256`: warning only) and `:122` (empty summary `meta.specs`: check skipped).
Probe: `test_L4_plan_without_spec_provenance_is_refused`. `g6_compile.py:180,464` always writes both. A plan or
summary lacking them was not written by `g6_compile`, so nothing ties it to the pinned spec. The runner's own
re-verification still requires the plan to realise the spec's solution (`test_the_runner_check_is_part_of_the_build`).
Fix: refuse when either is missing, with a `--fixture` switch for the D49 fixtures.

**D53-L5. A `reserved` registry row satisfies the builder's T-5 check.**
`s1_trial_list.py:60-67` checks space, range and the text mark, not the status. Probe:
`test_L5_reserved_registry_row_is_not_enough`. README §5 says G-7 gates "T-4's registry check", and patch 0004 adds
the row as `reserved` "until the G-7 decision row". As written, applying 0004 is enough to build a list. Fix: require
`status == "approved-unused"` (or "used") and a `P-` id in `source`. The existing `test_dev_block_seed_check` would
change with it.

**D53-L6. A boolean `r` passes the pins-file check as r = 1.**
`s1p2_preflight.py:84` (`isinstance(True, int)`). Probe: `test_L6_boolean_r_in_a_pinned_spec_is_refused`. Fix:
exclude `bool` as `C.in_dev_block` does. The same applies to `trial_seed` arithmetic at line 87.

**D53-L7. The compile launcher's test-only override silently drops the dev-block / rule check.**
`s1p2_compile.sh:58-63,144-146,166`. Probe: `test_L7_compile_override_does_not_silently_skip_the_block_check`.
Any non-empty `S1P2_COMPILE_CMD` turns on `--test-any-block` (and honours `S1P2_REPO` / `S1P2_PROC`). Specs with
seeds 38000-38002 then pass the dry run, and its report ("passed R1-R8") does not say that R7 was weakened. A real
`g6_compile.py` passed as `S1P2_COMPILE_CMD` would compile them; the log does say `fake=1`. Fix: say so in the
dry-run and confirm lines ("TEST MODE: R7 block / rule check skipped"). Better, let tests use stand-in specs inside
the block, so that R7 never needs a bypass. Refuse `--confirm-compile` in test mode unless a second test-only
variable is set.

## 3. Documentation versus code

1. README §1.1 ("`real_start` compares the pin and approval itself at every resume (tested)") overstates two things:
   only the approval *id* is compared (L1), and the R10 re-run is not compared with the original run at all (M3).
2. README §1 (T-4: "refuses seeds ... without the T-5 registry row") and §5 ("G-7 gates ... T-4's registry check")
   suggest the builder needs the G-7 decision. It accepts the `reserved` row of patch 0004 (L5).
3. README §1 (T-1) and the `real_start` docstring (S2) say "a row ... that mentions G6". That is accurate, but a
   reader of "approval row" will assume more than a substring test (H1). The S1 plan's "approval row for the machine
   time of each part" is enforced for the Part-2 compile only.
4. `g4_freeze_pin.py check` falls back to `git.exe` when WSL git cannot read a Windows-created worktree.
   `real_start` uses plain `git` (`real_start.py:43`, `G4F.git_runner`, and `C.decision_log_texts` with
   `git="git"`). From WSL on such a worktree, `check` can therefore pass while a real start refuses ("cannot verify
   the frozen paths"). That failure is safe, but it surprises the operator. State it, or share `auto_git`.
5. `REAL_EXECUTOR_INTEGRATION.md` §6 step 3 (contract on one current-executor record *before* enabling real
   execution) is a documented order only. Nothing in `real_start` checks that a T-6 report exists. Together with M2,
   a missed T-6 run leaves the D42 mapping unchecked. README F-3 (gate code `real_start.py` / `d53_common.py` not in
   `CODE_FILES`, so a resume does not detect changed gate code) is self-reported and agreed.

Checked and found consistent (`FACT`):
- the adapter's binding to seed / hold / plan path and `fault` (the real `seq_tour.run` writes `"plan": str(plan_path)`
  and `fault` None, `seq_tour.py:293-304`);
- the `RUNNER_ENV` / `SEEDS_OK` / `scored_tour` copies (static-parse test);
- a missing compile-summary record for a draw is refused, by the runner's own `load_g6_trials` check, as the builder
  promises (scratch run, not kept as a probe);
- SAFE_STOP, incomplete-operation and final-state failures of the D10 replay stay failures through the adapter;
- the test count of README §6: 73 passed, 2 skipped (75), re-run here.

## 4. Patches 0001-0004 (WSL-git throwaway clone)

**Setup (`FACT`).** A WSL-git clone (`--no-local`) of `g6-s1-tools` in the session scratchpad. It was sparse-checked-out
without `experiments/E9_scored_g4/pilot_r2/`, and its absence was verified before every step. The scripts were
`setup_clone.sh` and `patch_check.sh`, kept in the scratchpad (not committed). One pytest process ran. Two D49 tests
were deselected, exactly as in D53's own validation: `test_registry_matches_committed_constants` (it reads
`pilot_r2/trials.json`) and `test_spawned_pool_path` (it spawns processes). The probes were copied into the clone, and
the clone was reset afterwards.

**A. Documented base: branch head `9d5f782`, whose D49 tree is identical to `40916b4`.**
- `git apply --check` passes for each patch. The four patches applied together (0002, 0001, 0003, 0004) change
  6 files, +26 / -10.
- Run on the D53 suite, the probes and D49 `test_d49_exec` / `_rerun` / `_integrity` / `_seed_audit` /
  `_docs_consistency`: **216 passed, 1 failed, 1 skipped, 2 deselected, 13 xfailed (232.7 s)**. This is the same as
  README §6 / `results/patched_copy_validation_2026-12-19.txt`.
- The single failure is the documented copy artifact (`PHASE_6_..._v1.md:166` names `pilot_r2/check_plans.py`,
  absent from a sparse copy). With the patches applied, the two patch-dependent D53 tests run and pass.
- All 13 probes stay xfail, so the patches neither fix nor mask a finding. No existing D49 assertion is weakened.
  The only D49 test edit (0004, `test_free_blocks_see_seed_blocks_on_other_branches`) filters the new T-5 rows out
  of the registry for a test that is about branch hits. That is legitimate, but it means no D49 test now checks
  that 52000-52099 is *registered*, other than `test_d53_registry.py`.

**B. Branch head merged with the current `g6-offline-tools` (`f555815`, the other worker's fixes `4fa974d`, `f555815`).**
- The merge itself is clean (no conflict).
- **0001 and 0004 still apply. 0002 and 0003 do not:**
  - 0002: context of `PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md:37`, whose line citations were renumbered upstream;
  - 0003: context of `g6_rerun.py:646`, whose `main` moved to line 816 and grew.
- At `f555815`, `g6_integrity.CODE_FILES` starts at line 104. So 0002's claim "lines 99-103 stay as cited" and the
  draft's `g6_integrity.py:99-103` citation are both stale there.
- Unpatched merged tree: 214 passed, 1 failed (the same copy artifact), 3 skipped (the 2 patch-dependent D53 tests
  and the D49 directory-only test), 13 xfailed. The D53 code itself works against the new D49 (execute gained
  `r10_log`; `run_rerun`'s signature is unchanged).

**D53-L8 (Low; patches/0002, patches/0003; transcript above, no probe).** Two of the four patches are stale against
the branch they must be applied to. README §2 foresaw this ("re-run `git apply --check` after their fixes land"),
but the fixes have now landed. Fix: regenerate 0002 / 0003 on `f555815`, re-cite the `CODE_FILES` lines, and re-run
the whole D49 suite with all four applied.

Counts including L8: **High 1, Medium 4, Low 8.**

## 5. Rules kept

- No MuJoCo, no simulation, compile or rendering. Fake `seq_tour`, fake compile command and throwaway repositories
  only.
- No frozen path and no D49 / D53 code file was edited. The only additions are this file and `probes/`.
- No `pilot_r2` file was read. The throwaway clone was sparse-checked-out without `experiments/E9_scored_g4/pilot_r2/`,
  and its absence was verified before any other step.
- One Python process at a time, with ≥ 5 GB available checked before each run.
- The main tree `C:\dev\Rubiknetic` was only read (`git clone --no-local` from it).
- Incident (reported in full): one inline `wsl ... bash -c '...'` command lost its shell variables to wsl.exe's
  re-parsing. Its `cd` became `cd ""`, so a `git clone` started in the session's default directory, the OneDrive
  copy. I stopped it after about three minutes, while it was still fetching objects. Git removed its partial `clone`
  folder: afterwards no `clone` folder existed there and the copy's `.git` was unchanged (mtime Dec 19 11:48). The
  folder's own mtime (Dec 19 19:34 local) shows the transient create and delete. From then on only script files with
  literal paths were run.
