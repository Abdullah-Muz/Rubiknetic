# G4 pre-freeze pilot, round 3 (PR3): runbook and kit (DRAFT, NOT IN FORCE, NOTHING RUN)

**Status (2026-12-20): `PROPOSAL`.** P-208 (main `c798209`) approves round 3, variant B of
`docs/G4_ROUND3_PROPOSAL_DRAFT.md`, **in principle**: c1 holds only, PR2's controller unchanged, 10 tours on seeds
28163-28172, pass rule 10 of 10. It is not in force until the replays and the independent review
(`experiments/D56_g4_round3/REVIEW_ROUND3_INDEPENDENT.md`, SOUND WITH CHANGES) are done and the user confirms. Nothing
in this folder has been compiled, run or judged:
- no PR3 plan, trial list, record or result exists;
- the only runs were unit tests and a dry run on synthetic records in a throwaway clone (see "Dry run").

Round 2's kit (`../pilot_r2/`) is the model, and it is never written to. The label is **PR3**, not the draft's `R3`,
because `R3` is already a D41 replay preset name (s28149).

## Kit contents

| File | What it does |
|---|---|
| `compile_plans.sh` | Compiles the 10 plans (draws 528163-528172) with round 2's settings, then runs the plan gate. Refuses: another MuJoCo job running, < 4 GB available, existing outputs, uncommitted compiler paths. |
| `prepare.sh` | Runs the plan gate (`../pilot_r2/check_plans.py`, re-run if `plan_check.json` exists; the result must agree), then `make_trials.py`, then `run.py smoke --dry-run`. Prints the `git add` list for the launch commit. JSON only; takes seconds. |
| `make_trials.py` | Writes the PR3 trial list: hold c1 on every trial, label PR3. Refuses any seed outside 28163-28172, any used seed, a list that is not the whole block (unless `--partial`, for an uncommitted draft; B01 v2's rule), and any output under `pilot_r2/` or `pilot_d10/`. Supersedes B01's file of the same name. |
| `run_pilot.sh` | The launcher. Copied from round 2's, plus three things: the `g4-launcher-fix` stall fix (`tools/run_logged.sh`: launch tag, orphan reaping, interrupt status), the low-memory wait, and the PR3 checks (listed under Launch). |
| `../../../tools/post_pr3.sh`, `post_pr3_lib.py` | The after-pilot walk. It never assumes a pass. The mechanical reading is PASS, FAIL, INCOMPLETE or UNDECIDABLE, and each outcome only reaches the steps that apply to it (see "After the pilot"). |
| `../patches/03R_selfcheck_defaults_ledger.patch`, `R3_apply_freeze_patches.patch`, `APPLY_ORDER_R3.md` | Freeze-series changes for round 3. 03R replaces 03, which hard-codes `PR2/s28151`. The apply script accepts `PR3/s<N>`. Patch 01 must be regenerated. |
| `PRELAUNCH_CHANGES.md` | For the user: the decision-log rows and pre-registration text that must change before launch (`PROPOSAL` wording). |
| `dryrun/` | The end-to-end dry run on FAKE records in a throwaway clone. |
| `test_kit.py`, `../../../tools/test_post_pr3.py`, `../../../tools/test_freeze_patch_03r.py` | Tests with fakes. |

## Before launch (in this order; about 1 h of work plus the 40 min compile)

1. **Rows recorded** (user): the final row set is `docs/G4_ROUND3_CONFIRMATION_SHEET.md` (branch
   `g4-round3-confirm`), which reconciles `PRELAUNCH_CHANGES.md` A1-A6 with proposal revision 2; it includes the
   top-up question. The kit implements "no top-up". Re-audit the seeds 28163-28172 (C5).
2. **Before-launch merges into `main`**, each with its tests. The launch commit is the zero-diff base and the
   runner refuses a frozen path that changed after it, so these merges cannot wait until after the launch:
   - `g4-launcher-fix` (provides `tools/run_logged.sh`; adopts P-201 (1));
   - `g4-pr2-report` (D36 `round2.py`; P-200 (4) is met because PR2 has ended);
   - the P-200 (4) `EXTRA_REST` commit (`experiments/E9_scored_g4/patches/p200_4_extra_rest.patch` on `g4-postpilot-prep`);
   - `g7-repro-guide` (`tools/verify_g4.py`, `tools/g4_criteria_dump.py`; contains `g7-verify-fixes`);
   - this branch (`g4-round3-kit`).

   `FACT` (dry run, 2026-12-20): these merge without conflict onto main `8a6273c` in this order.
3. **B01 v2** (the revision for review m1/m2, `g4-pr2-rca` `d028661`; SHA-256 `db30462e…241a`). Apply it without the
   two files this kit supersedes (without the excludes `git apply` refuses, because `pilot_r3/make_trials.py` exists):
   `git apply --index --exclude=experiments/E9_scored_g4/pilot_r3/make_trials.py --exclude=tests/test_g4_pilot_r3_trials.py experiments/D56_g4_round3/patches/B01_c1_only_scoring_v2.patch`.
   Then run its tests (`tests/test_g4_scored_list.py tests/test_g4_criteria.py tests/test_g4_verdict.py tests/test_scored_g4_runner.py experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py`) and commit.
   v1 (`B01_c1_only_scoring.patch`) is kept for the record only: it leaves 14 tests of `tests/test_g4_verdict.py` and
   one D-3 test failing (`docs/G4_ROUND3_PROPOSAL_DRAFT.md` §B(b)). The launcher checks B01 by its effect
   (`SCORED_HOLDS == ("c1",)`), not by hash, so it cannot tell v1 from v2: commit v2.
4. **Compile** (written, NOT run):
   `MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 --exec bash /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/compile_plans.sh`.
   It runs `compile_batch.py --seeds 528163,...,528172 --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 3`.
   Outputs:
   - plans in `experiments/D28_g4_planner/results/compiled/pilot_r3/`;
   - `results/compile_pilot_r3_k8x568.json` and `results/compile_pilot_r3.log`;
   - `pilot_r3/compiler_commit.txt`.

   Then it runs the plan gate and writes `pilot_r3/plan_check.json`.
   - **Machine time:**
     - `FACT`, from round 2's `experiments/D28_g4_planner/results/compile_pilot_r2.log` and `compile_pilot_r2_k8x568.json`:
       12 plans took 2872 s with 3 workers, 424-885 s per plan (mean 661 s), about 0.66 GB per process.
     - `INFERENCE` for 10 plans: about 40 min (about 2390 s); about 59 min if the four slowest round-2 times recur in one
       worker; about 2 GB in total.
   - Run it only when no other MuJoCo job is running (P-201 (3)); the script refuses otherwise.
5. **Plan gate.** `compile_plans.sh` runs `pilot_r2/check_plans.py --seeds 28163-28172 --plans experiments/D28_g4_planner/results/compiled/pilot_r3 --out experiments/E9_scored_g4/pilot_r3/plan_check.json`.
   The gate checks: G1 binding, G2 allowed tag and 10 mm gate, G3 no rank 5/6/8 edge, G4 no 2*pi wrap mismatch,
   G5 continuity. If a plan fails, it goes back to the user; the draw is not skipped.
6. **Trial list and runner dry run:** `MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 --exec bash /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/prepare.sh`.
7. **One commit** with explicit paths: `trials.json`, `plan_check.json`, `compiler_commit.txt`, the 10 plans and the
   compile summary and log. `prepare.sh` prints the list. Make no further commit before the launch.

## Launch

`MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 --exec bash /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run_pilot.sh`
(from a terminal that stays open). The launcher refuses to start in any of these cases:
- PR2 has not ended;
- the list or plans are not committed, or are dirty;
- the list is not exactly the PR3 list (10 tours, exactly the seeds 28163-28172, c1, PR3, smoke, unscored);
- B01 is not applied (`SCORED_HOLDS == ("c1",)`);
- `run_logged.sh`, `verify_g4.py`, `g4_criteria_dump.py` or D36 `round2.py` is missing;
- another MuJoCo job is running (replays, `after_pilot_queue`, compile, D45, GIF, D-3);
- `run.py smoke --dry-run` fails;
- the run folder already has a MANIFEST, except for the scripted resume.

If MemAvailable is below `PR3_LAUNCH_MIN_FREE_GB` (default 4), it polls every 60 s for up to 6 h, then refuses.

Start 1 stops deliberately after the first record (`--stop-after 1 --stop-point after_link`, exit 3). Start 2
resumes; this is the repeated kill-and-resume check. `R3_KILL_RESUME=0` skips the check, but only if the rows say
so. `logs/HEAD_at_launch.txt` records the launch commit. `logs/PILOT_DONE` marks the end.
- **Machine time:** `INFERENCE`, by round 2's wall model (`../pilot_r2/README.md`: about 1.9-2.0 h per tour quiet,
  2.7-3.0 h busy; the planner model gave about 30 h for PR2's 10 tours). The PR3 plans' figure comes from
  `plan_check.json` after compile. Expect about 20-30 h, one MuJoCo job at a time.

## After the pilot

`MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 --exec bash /mnt/c/dev/Rubiknetic/tools/post_pr3.sh` (`--list`, `--help`).
The steps are:
1. `verify`: `post_pilot_check.py` on the run.
2. `report`: D36 `report.py --name pr3_pilot_final`.
3. `rejudge`: `verify_g4.py` against `g4_criteria_dump.py`. Any disagreement stops the walk.
4. `reading`: the P-200 (1) rule as amended by P-NEW-P, written to `pr3_pilot_final_pr3_check.json`. **STOP**:
   the user accepts or corrects the verdict (P-202 (1)).
5. `derive`: the selfcheck key (lowest-seed PR3 ledger line) and `min_free_mem_gb` (P-186 (2) rule on max(PR3, PR2)).
6. `commit`: **STOP**.

What follows depends on the reading:
- **FAIL:** `scope`, a **STOP** that ends the walk with a user scope decision. There is no fourth round.
- **INCOMPLETE:** the walk ends at `derive` (resume or abandonment is the user's decision).
- **UNDECIDABLE:** every later step is refused.
- **PASS:** these steps follow, each with its STOP:
  - `merge2`: `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif`, `g4-postpilot-prep`, then `R3_apply_freeze_patches.patch`;
  - `postmerge`: verdict `--run-stopped`, freeze groups, B01 still in force, controller-path zero-diff against the
    PR3 launch commit;
  - `d3`: the D-3 smoke tours (`fault_smoke_d3/run_smoke.sh` must first point at `pilot_r3`; C3);
  - `d45`, `gif`;
  - `freeze`: regenerate 01, then `apply_freeze_patches.sh --check --selfcheck-key PR3/s<N>`, then
    `G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r3/run/results bash tools/freeze_tests.sh`.

The walk never overwrites an output. Pass `--from <step> --outcome <PASS|FAIL|INCOMPLETE>` to resume it after a STOP.

## Dry run (REHEARSAL ONLY; synthetic records, not a G4 result)

`bash experiments/E9_scored_g4/pilot_r3/dryrun/dryrun.sh <new scratch folder> [branch]` (in WSL). It works in a
throwaway clone of `/mnt/c/dev/Rubiknetic` with push disabled. In order, it:
1. applies the before-launch merges and B01 (with the excludes), in the clone only;
2. writes 10 SYNTHETIC plans (PR2 plans rebound to the PR3 draws; `dryrun/make_fake_plans.py`);
3. runs `prepare.sh`;
4. runs `run_pilot.sh`, using `run.py`'s own `main()` with only the executor swapped for `dryrun/standin.py`, which
   builds criteria-format records from each plan's op list;
5. runs `post_pr3.sh` through the PASS outcome (to the freeze STOP, after merge 2 and the R3 apply patch) and the
   FAIL outcome (two injected failures, to the scope STOP);
6. runs `apply_freeze_patches.sh --check` with the PR3 key.

Every Python process loads a guard that makes any MuJoCo model or renderer build raise an error and logs the attempt.
**Result (`FACT`, 2026-12-20, on main `8a6273c` plus the merges above, kit `cad14c1`): all 42 checks as expected, and the
guard log is empty: no MuJoCo model was built. PASS variant: re-judge AGREE (10 of 10); D8 gate PASS on 160 judged
handoffs; reading PASS; selfcheck key `PR3/s28163`; `min_free_mem_gb` 2.0; postmerge controller-path zero-diff empty;
the freeze STOP prints the 03R command; `apply_freeze_patches.sh --check --selfcheck-key PR3/s28163` reports that all 9
patches apply in order (09 still AWAITING REVIEW); an `R3/s...` key is refused. FAIL variant: reading FAIL naming
s28167 and s28170; merge 2 is refused; the walk ends at the scope STOP.

The first attempt found a gap in the stand-in, not in the kit. Its records had no trace, so the D36 D8 gate was
NOT_CHECKABLE, and the kit read that as FAIL, as P-200 (1) says. The walk then refused every PASS-only step,
consistently. These are synthetic records: the result shows only that the kit's tooling works, not anything about
the controller.

## Tests

```
cd /mnt/c/dev/Rubiknetic && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B -m pytest -q -p no:cacheprovider \
    experiments/E9_scored_g4/pilot_r3/test_kit.py tools/test_post_pr3.py tools/test_freeze_patch_03r.py
```
