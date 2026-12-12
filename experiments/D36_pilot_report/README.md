# D36: one-command analysis of the D10 pre-freeze pilot (UNSCORED; offline, records only)

Written 2026-12-11, while the D10 pilot (P-183 D10, P-185 (1); `E9_scored_g4/run.py` smoke mode, seeds 28145-28150,
started at `4c8a818`) was running. This is a tool, not a result. No physics, no MuJoCo, no git writes. It reads the
pilot folder only and writes nothing into it.

## Command (after the pilot ends; WSL, repo root)

```bash
cd /mnt/c/dev/Rubiknetic
OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B experiments/D36_pilot_report/report.py --name d10_pilot_final
```

The defaults are `experiments/E9_scored_g4/pilot_d10/run/results`, with logs at `pilot_d10/logs` and the trial list
at `pilot_d10/trials.json`. Outputs (exclusive create, never overwritten):

- `results/<name>.md`: the report (also printed);
- `results/<name>.json`: every number;
- `results/<name>_d31_ledger.json`: the D31 ledger rerun.

The default name is `pilot_report_<UTC>`. Options:

- `RESULTS_DIR`: any runner results folder, or a folder of seq_tour `tour_*.json` records;
- `--logs DIR`, `--trials FILE`;
- `--no-ledger`, `--no-carry-slip`.

The command refuses, before doing any work, if any of the three output names exists.

Runtime on the partial pilot: about 19 s with peak RSS 75 MB. About 16 s of that is the D31 ledger, which also reads
its whole catalog. With 6 records expect about 1-2 min, mostly D32's per-carry kinematics.

**Partial folders.** The tool can run while the pilot is still going. Every section has its own try/except; a section
that cannot run shows its error text instead. The markdown is also rendered per section: a section whose data has an
unexpected shape shows `Render error` and the rest of the report is still written. In-flight states show up as they
are:

- a `Run state` line at the top: `COMPLETE` only when every manifest trial has a record and a ledger line, otherwise
  `INCOMPLETE` with the counts and whether `logs/PILOT_DONE` exists;
- `INCOMPLETE` from `verdict.verdict()` while records are missing;
- `INVALID` from integrity between the deliberate kill and the resume (a record without a ledger line, plus the
  temporary hard link that start 1 leaves behind); that state is expected;
- what a resume would do now (`run.py plan_resume`, read-only).

**Write guard.** Outputs go under `experiments/D36_pilot_report/results/` only. Writing into the input folder or into
`pilot_d10/` is refused. `verdict.run_and_keep` is never called, because it writes `verdict_runs/` beside the results
folder. Bytecode writing is off before any import. Every git call, including the one inside `verdict.verdict()`
(integrity's frozen-code check), uses `git --no-optional-locks`, so `git status` never rewrites the index of the tree
the pilot runs from. Nothing in the tool imports MuJoCo: the dry run of 2026-12-12 ran with `import mujoco` blocked.

## What each section calls

Every module below is imported read-only. Nothing is modified.

| § | Content | Existing code called |
|---|---|---|
| a | Run-level verdict and per-trial criteria (pass, failures grouped by criterion id). D8 per-handoff pose change, REPORTED ONLY (`criteria.JUDGE_HANDOFF_POSE` is None), with its agreement against criteria's own D8 computation | `verdict.verdict()` (integrity twice, then `criteria.aggregate`); `criteria.evaluate_record`; `handoff_pose.analyse_file`; `criteria.handoff_pose_changes` |
| b | Starts (head, present, orphans, reconciled, stopped workers, free memory). The interrupted trial: record start, ledger line, SHA equality, whether it was re-run or skipped on resume (RECORD log lines, present list, the `N of M trials to run` line), and whether the orphan's SHA equals the record's. The runner's own consistency checks now. Frozen paths: (1) a start k > 1 logged in STARTS.txt means the runner's resume check (git diff of the manifest frozen paths) passed, because `execute()` appends the start line only after every resume check; (2) an independent git diff from the manifest commit to each start head and to HEAD; (3) `integrity.code_problems` | `run.py`: `ledger_problems`, `ledger_hash_problems`, `foreign_files`, `orphan_arrays`, `plan_resume`. `integrity.code_problems`, using a read-only git (`--no-optional-locks`) |
| c | Per tour: `peak_rss_mb`, `wall_s`, `sim_time_s` (P-185 (1)), RTF, free memory and load at start, load retries. The brief's D28 wall model per plan (375 s per handoff or reorient op, 470 s per turn op; 16.6 h for the 6 plans). Remaining-time estimate. Free-memory rule candidates from brief tier-1 #2: **a** max(2.0, ⌈1.5 P⌉ to 0.5 GB), b 1.5 P, c 4.0 GB. Low-memory waits before tours (runner branch `g4-lowmem-wait`, P-186 (3)), from both sources: the `MEMWAIT` log lines (one per reading; a wait is recovered, interrupted at the cap, or has no outcome yet; deferred submissions; low-memory `INTERRUPTED` lines) and the record field `mem_wait` (`absent` = older runner, `none` = no wait), cross-checked (polls and waited seconds). A `MEMWAIT` line that does not parse is listed as a problem. With neither source: "no wait data (runner before g4-lowmem-wait)" | record fields written by `run.py` `run_job`; the log format of `wait_for_memory` / `execute` on `g4-lowmem-wait` |
| d | Per carry: contact counts (`robot_stand`, `cube_stand`, `arm_arm`, `robot_table`, `robot_block`, `robot_cube_nonpad`) in C1_park, C2_carry and C3_unpark (`#k`), joined to the plan's carry edge. Highlight: the edge `A COAX-p97:n-x:y+y → n+y:y+z`. Also shown: D33's static clearances and its 0/11 prior simulation tally, and any stand contact outside carries | The join repeats D33 `sim_carry_records`' 15 lines (that function needs the D28 compiler and a MuJoCo scene). Reference values come from D33's committed `precheck.json` |
| e | Needs the git-ignored robot MJCF `third_party_cad/robot/generated/xarm7_g2_1305+.xml` (read as text by `load_chain`; present in the main working tree only; without it the section reports why). Per carry: D31 metric, end vector and size, static window after the carry (end of carry to B's first touch) compared with the 0.10 mm RCA trigger (D32 PROPOSAL, not approved), P-185 rotation, FK lag check, holding segments; D32's reference maxima | `carry_slip.load_chain` and `analyse_record`, through a small path adapter for the runner's `<tid>.trace.npz` naming |
| f | D31 RL ledger including the pilot, as source `D10_pilot`: rows and sequence rows of that source | `ledger.main(["--runner", ..., "--runner-source", "D10_pilot", "--out", <here>/results/...])` |
| g | `safe_stop`, `fault`, `failure_reason`, void, harness exception, state labels. Per turn: commanded, executed and observed move; observed state against solved + commanded moves so far (cube_logic); the §5.2 failures of that turn. Final state against the full sequence and against the executed turns. Fault signals S1-S6 | `criteria.turn_entries`, `observed_cube`, `all_turns`, `expected_state`, `fault_signals` |

## What was tested on what

| Section | Real committed records | Synthetic runner folder | Live pilot (partial, read-only) |
|---|---|---|---|
| a per-record criteria, D8 | `seq_dev/p185/regress` (2), `p185/faults` (1 TF2) | yes | 0 records yet |
| a run-level verdict | no (no manifest) | yes: partial INVALID, resumed NOT PASSED | yes: INCOMPLETE |
| b kill/resume | no | **synthetic only** | 1 start, no resume yet |
| c resources | `wall_s` and `sim_time_s` real; no `peak_rss_mb` in CLI records | yes (peak RSS is the test process's) | start free memory only |
| d stand contact | yes; edge join and D33 values checked against D33's README | yes | no records yet |
| e carry slip | yes: all 4 P-185 carries equal D32's committed values (< 1e-9 mm) | yes (runner naming) | no records yet |
| f D31 ledger | no (needs runner layout) | yes (partial and resumed) | yes: 0 records, ran |
| g labels and turns | yes (6 turns match the oracle; TF2 SAFE_STOP and S1-S6) | yes | no records yet |

**The synthetic runner folder** is built in `_fixture_tmp/` and deleted after the tests. It is made by `run.py`'s own
`execute()`, on the in-process path that `run.py` provides for unit tests. A stand-in executor returns the committed
P-185 records and arrays (28129 straddle, 28131 c1 TF2, 29899 c1) instead of simulating.

- Start 1 is stopped by `run.py`'s own `--stop-after 1 --stop-point after_link` mechanism, as `run_pilot.sh` does. The
  kill raises an exception instead of `os._exit(3)`.
- Start 2 resumes: it moves the orphan, reconciles the ledger, and "stops" a fake leftover worker whose PID is above the
  Linux PID limit.
- The log files are written as synthetic text in the format of `run.py`'s prints and `run_pilot.sh`'s
  `startN exit X` lines.
- These records are prefix runs (`stop_after`), so the criteria correctly fail them on ops-completed. They test the
  plumbing, not the controller.

**Tests:** `python -B -m pytest -q -p no:cacheprovider -o addopts="" -rsf experiments/D36_pilot_report/test_report.py`.
Result on 2026-12-12 in the main working tree: **35 passed** (about 75 s, 96 MB peak RSS).

- Two tests need the git-ignored robot MJCF (carry slip against D32's committed values, and the runner-naming carry
  slip). Without it (a fresh worktree or clone) they skip with that reason, and the fixture reports are built with
  `--no-carry-slip` so that their other checks still run. With the MJCF hidden: 33 passed, 2 skipped. In a fresh
  worktree the live-pilot test also skips (no pilot manifest there). The earlier "20 passed, 6 failed" in a worktree
  was this file: all 6 failures were section e's `FileNotFoundError` on the MJCF.
- The memory-wait tests use synthetic log lines and records, and the runner's own `wait_for_memory` (from `run.py` if
  merged, else from branch `g4-lowmem-wait` via `git show`, executed as a separate module with a fake clock and fake
  memory readings; nothing checked out). That test skips if neither exists.
- The last test checks that MuJoCo was never imported. The tests also check that a report changes nothing in its input (size, mtime and SHA-256 of every
file before and after), and that running it on the live pilot creates no `verdict_runs/` and no `__pycache__` there.

Example outputs, kept in `results/`:

- `example_p185_regress.*` and `example_p185_faults.*` (real records);
- `live_partial_check_20261211.*`: the live pilot at 18:16 UTC, 0 records, start 1 running (the aborted start of
  2026-12-11).

## Findings while building (FACT)

1. **D31 `ledger.py` `read_runner` filters by ledger line only if `LEDGER.txt` exists.** After the pilot's deliberate
   kill (record linked, no ledger line ever written), there is no `LEDGER.txt`, so the unledgered record is read and
   counted. This was shown on the synthetic folder. Section f prints a WARNING in that state. After the resume the
   record is reconciled, so the final run is not affected. D31 was not modified.
2. In the real pilot the kill is `os._exit(3)` inside `write_trial_files`, so start 1 prints no `RECORD` line for the
   interrupted trial. The "re-run on resume" check therefore expects zero `RECORD` lines for that key in every log.
3. The orphan that start 2 moves is the temporary name of the same file as the record, a hard link (`_link_new` links
   it and the kill comes before the unlink). Its SHA-256 equals the record's; section b reports this equality.

## Known gaps

- Kill-and-resume parsing has been exercised on synthetic logs and folders only. The real pilot's start 2 has not
  happened yet.
- The real worker `peak_rss_mb` under the spawned runner has not been seen yet. Section c only reads the field.
- Memory waits: tested on synthetic lines and on lines made by the branch's `wait_for_memory`; the `deferred` line is
  checked against the f-string fragments in the branch source, not produced by `execute()`. The D10 pilot uses the
  older runner, so its report says "no wait data".
- D31 `ledger.py` reads committed records whose plans are under the git-ignored `D28_g4_planner/results/compiled/batch*/`;
  in a fresh worktree `ledger._plan_for` returns None for them, so those other sources' rows may differ (INFERENCE, not
  measured; no test checks them). The `D10_pilot` rows use the committed
  `compiled/pilot_d10/` plans.
- Section d repeats D33's join rather than calling it. Phase numbering `C2_carry#k` = the k-th carry op is D33's and
  D32's convention; it was checked on the P-185 records only.
- Contact counts are reported as recorded. There is no contact-geometry analysis and no RCA.
- The free-memory rule candidate is the brief's formula, applied as written. Choosing it is the user's decision.
- The D28 wall model is the brief's per-op constants (INFERENCE: it reproduces the brief's 16.6 h total for these
  plans).
- `git status` and `git diff` run from WSL on `/mnt/c`. They were clean on the frozen paths at 18:16 UTC. Line-ending
  differences between Windows and WSL git, if any appear, would show in section b as dirty files.
