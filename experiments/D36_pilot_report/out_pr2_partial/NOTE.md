# PR2 pilot: partial D36 report, 2026-12-18 21:00 UTC (PARTIAL, UNJUDGED)

**This is in-flight data from a pilot that is still running. It is not a pilot result, it is not judged, and nothing
here may be reported as a pass or a failure.** The pilot of record (round 2, label `PR2`, P-196/P-199) was launched by
the user at 20:33 UTC from the main tree at `2276c24`; it is planned to take about 30 h (planner wall-time model,
`pilot_r2/README.md`).

## How it was made

- Tool: `experiments/D36_pilot_report/report.py` on branch `g4-pr2-report` (`b6b5e06`), run from the worktree
  `C:\dev\Rubiknetic_wt_g4_pr2_report` in WSL, reading the live folder
  `/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/{run/results,logs,trials.json}` read-only:
  `report.py <live results> --logs <live logs> --trials <live trials.json> --out-dir
  experiments/D36_pilot_report/out_pr2_partial --name pr2_partial_20261218T2104Z` (exit 0, 21 s, 76 MB, MuJoCo not
  imported).
- Outputs here: `pr2_partial_20261218T2104Z.{md,json}` and `..._d31_ledger.json`. Nothing was written in the main
  tree: no file in `pilot_r2/` is newer than `logs/start1.log`, and there is no `__pycache__` or `verdict_runs/` there.
- The worktree lacks git-ignored files that the manifest hashes (robot meshes and MJCF under `third_party_cad/`, the D8
  tilt table). A first run therefore read **INVALID** ("artifact unreadable", 35 files): a property of the worktree,
  not of the pilot. Those 35 files were copied read-only from the main tree into the worktree's git-ignored paths, each
  checked equal to the manifest SHA-256 before writing, and the report was rerun (the output kept here). That first
  output was deleted.
- Git checks in section b ("HEAD now", `integrity.code_problems`) are of the worktree (`b6b5e06`), not of the main tree;
  the frozen-path diff from the manifest commit to `b6b5e06` is empty.

## What it shows so far (FACT, as read at 21:00 UTC)

- Run state **INCOMPLETE**: 0 of 10 records, 0 ledgered, `PILOT_DONE` absent; pilot NOT CLOSED (P-188 O-2).
- `verdict.verdict()` (UNSCORED smoke): **INCOMPLETE** (10 trials without a record); no other integrity problem.
- Section b: 1 start (k = 1, 20:33:25 UTC, head `2276c24`, `frozen_porcelain` clean, 10.71 GB free); `start1.log`
  has the line "10 of 10 trials to run" and no RECORD line or exit line yet; the runner's read-only checks (ledger,
  ledger hashes, foreign files, orphan arrays, plan_resume) are all empty.
- Section h: label PR2 and 10 trials taken from the manifest; P-199 counting with no top-up seed in the trial list,
  so core = all; 21 E_z A->B releases planned over the 10 plans (static count; equals `plan_check.json`);
  kill-and-resume check **PENDING** (start 1 has not stopped yet; no start 2).
- No per-tour figure exists yet (no record). The D10 column of the side-by-side table is D10's committed data (6 tours,
  2 passed as recorded, stop reasons 3 x "A7d: drop suspected" and 1 x "A2/I1 failed", 4/110 ops stop-attributed).

## Not done / limits

- No judgement of any kind. The pass/fail reading rule for the pilot is not written down in the decided documents
  (see `PR2_RUNBOOK.md`, open question).
- Re-run the report under a new `--name` to update; outputs are never overwritten.
