# Proposal: `git update-index -q --refresh` before the launchers' WSL `git status` pre-flight (`PROPOSAL`, not applied)

Prepared 2026-12-22 on branch `g4-freeze-r3`. Nothing in this file is applied: no launcher, test, frozen file or
`docs/DECISION_LOG.md` row is changed. Labels: `FACT` (read in the repository on 2026-12-22, file and line named),
`INFERENCE`, `PROPOSAL`.

## 1. The problem (`FACT`)

- `experiments/E9_scored_g4/SCORED_C1_READINESS.md` row 2.5 (branch `g4-scored-c1-check` `4516bd3`, cherry-picked
  here): in a Windows-created tree, each WSL `git status` in `run_scored.sh`'s pre-flight took about 5 min. The index
  holds stat data written by Windows git; WSL git sees every entry as possibly changed and re-hashes the content. The
  launchers call git as `git --no-optional-locks`, which keeps `status` from writing the refreshed index back, so every
  call pays the cost again. The result is still correct (content is compared); only time is lost.
- `git update-index -q --refresh` run once in WSL rewrites the index's stat data. Later WSL `status` calls take
  seconds. It changes no tracked file, no commit, no `HEAD`, and does not change what `status --porcelain` reports
  (`INFERENCE` from git's documented behaviour: a refresh updates cached stat information only; an entry whose content
  differs stays reported as modified).
- The fix is already used in tests and notes: `experiments/E9_scored_g4/pilot_r3/dryrun/dryrun.sh` l. 75, 126 (`G
  update-index -q --refresh`), and `tools/post_pr2.sh` l. 181 prints it as operator advice (freeze rehearsal W1).

## 2. Where WSL `git status` runs in a launcher pre-flight (`FACT`, line numbers on `g4-freeze-r3` `5e96bd9`)

| Script | Calls | G4 role | In `run.py` `FROZEN_PATHS`? | Compared by its own pre-flight? |
|---|---|---|---|---|
| `experiments/E9_scored_g4/pilot_r3/run_pilot.sh` | l. 78 `status --porcelain -- <trials, plans, run_pilot.sh, make_trials.py, run_logged.sh>` | **PR3 launcher** (launch inputs `612fa6c`, P-218 (3)) | no (82 entries on `main` `589f52c`, 85 after series S, none under `pilot_r3/`; ast read 2026-12-22) | **yes**: l. 78 refuses if `run_pilot.sh` differs from `HEAD` |
| `experiments/E9_scored_g4/run_scored.sh` (merge 2) | l. 100 (frozen paths), 113 (list, plans, launcher), 116 (whole tree, tracked) | scored-run launcher, after the freeze | no | yes (l. 113) |
| `experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh` | l. 46 (list, plans, launcher files), 49 (whole tree, tracked) | D-3 smoke tours, after PR3, before S | no | yes (l. 46) |
| `tools/freeze_tests.sh` | l. 58 (whole tree; full run only) | freeze tests at the freeze commit | no | no |
| `tools/post_pr3.sh` (main and `g4-post-pr3-plan`) | `verify` step (whole tree, tracked) | after-PR3 walk, read-only | no | no |
| `experiments/E9_scored_g4/pilot_r2/run_pilot.sh` | l. 44 | PR2, ended (P-207) | no | — (`pilot_r2/` is not to be edited) |

## 3. Does a change to `pilot_r3/run_pilot.sh` risk PR3? (`FACT` and `INFERENCE`)

- `FACT`: `pilot_r3/run_pilot.sh` is not a frozen path and not one of the controller paths whose change voids a pilot
  (P-199 (2), P-210 (2)); `tools/post_pr3.sh` `postmerge` compares controller paths only against the PR3 launch commit.
  So by the written rules a launcher-only change would **not** void PR3.
- `FACT`: the launcher is part of the PR3 launch inputs (P-218 (3), `612fa6c`), it checks its own file against `HEAD`
  (l. 78), and its header says "merge a change only after the run has ended anyway". `tools/post_pr3.sh` l. 7-8 records
  why merges were made before launch: merging "after launch would change files the runner compares on resume".
- `INFERENCE`: a change made while PR3 is pending, running or resumable would make the resume path run a launcher that
  is not the launch-commit launcher. That would need its own audit note in the PR3 report and DECISION_LOG row, for a
  saving of operator minutes only. The risk is to the record's clarity, not to the simulated results.

**Recommendation for `pilot_r3/run_pilot.sh`: do NOT change it now.** For PR3 (launch and any manual resume) the
operator runs the refresh by hand in the user's WSL terminal, in the main tree, before the launcher:

```
cd /mnt/c/dev/Rubiknetic && git update-index -q --refresh; bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh
```

This changes `.git/index` stat data only, no tracked file and no file the launcher compares, so it cannot affect PR3.
With `-q` the refresh exits 0 even when a tracked file is modified (`FACT`, checked 2026-12-22 on a scratch
repository: modified file, exit 0, `status --porcelain` still ` M f`); it fails only if it cannot write the index
(e.g. the lock is held). `;` rather than `&&` keeps the launcher's own checks as the deciding step either way.

## 4. The proposed change for the post-PR3 launchers (`PROPOSAL`)

After PR3 has ended (`pilot_r3/logs/PILOT_DONE`), in an ordinary reviewed commit (not a freeze-series patch):

1. `run_scored.sh`, `fault_smoke_d3/run_smoke.sh`, `tools/freeze_tests.sh` (full run only): before the first
   `status`, one line
   ```
   git -C "$REPO" update-index -q --refresh > /dev/null 2>&1 || true    # stat data only (WSL on a Windows-created tree)
   ```
   without `--no-optional-locks` (the point is to write the index). `|| true` because the refresh exits non-zero when
   it cannot write the index (lock held); the following `status` checks decide, as now.
2. `tools/post_pr3.sh` `verify`: print the advice as `post_pr2.sh` l. 181 does, rather than refresh (the walk promises
   to "only read files, git and the process list").
3. Tests: each launcher's test mode already uses a synthetic repository; add one assertion per launcher that the
   refresh line precedes the first `status` call (text check, no simulation).

Timing: `run_smoke.sh` and `run_scored.sh` are not in `FROZEN_PATHS` (checked after series S in the P-217 apply
check, `APPLY_ORDER_VARIANT_B.md` validation 2026-12-22), but each compares its own file against `HEAD`, so the change must be committed **before** the D-3 or
scored launch it serves, never during a run. `freeze_tests.sh` changes before the freeze tests run.

Trade-offs (`INFERENCE`):
- After a WSL refresh, Windows git sees the index with WSL stat data and its own next `status` is slow once (the same
  effect in reverse). Agents that use Windows git on the main tree pay that once per switch.
- A refresh takes the index lock. If a Windows git process holds it at that moment, the refresh fails silently with
  `|| true` and the pre-flight is merely slow, as today.

## 5. What would decide it

The user, under P-214: accept section 3 (manual refresh for PR3, no launcher change) and section 4 (launcher change after
PR3 ends), or keep the status quo (correct, slow pre-flight).
