# D36: one-command analysis of the D10 pre-freeze pilot (UNSCORED; offline, records only)

Written 2026-12-11, while the D10 pilot (P-183 D10, P-185 (1); `E9_scored_g4/run.py` smoke mode, seeds 28145-28150;
first start at `4c8a818` aborted before any record, restarted 2026-12-12 04:50 UTC at `e3fa63b`) was running. This is a
tool, not a result. No physics, no MuJoCo, no git writes. It reads the pilot folder only and writes nothing into it.
Labels updated 2026-12-12 to the decisions recorded since (P-186 to P-189; see "Decision labels" below).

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
  `INCOMPLETE` with the counts and whether `logs/PILOT_DONE` exists; below it the `Pilot closure` line (P-188 O-2:
  closed only at `COMPLETE`; `PILOT_DONE` alone does not close the pilot);
- `INCOMPLETE` from `verdict.verdict()` while records are missing;
- `INVALID` from integrity between the deliberate kill and the resume (a record without a ledger line, plus the
  temporary hard link that start 1 leaves behind); that state is expected;
- what a resume would do now (`run.py plan_resume`, read-only).

**Write guard.** Outputs go under `experiments/D36_pilot_report/results/` only. Writing into the input folder or into
`pilot_d10/` is refused. `verdict.run_and_keep` is never called, because it writes `verdict_runs/` beside the results
folder. Bytecode writing is off before any import. Every git call, including the one inside `verdict.verdict()`
(integrity's frozen-code check), uses `git --no-optional-locks`, so `git status` never rewrites the index of the tree
the pilot runs from. Nothing in the tool imports MuJoCo: the dry run of 2026-12-12 ran with `import mujoco` blocked.

## Round-2 pilot (PR2) and other non-D10 runs (branch `g4-pr2-report`, 2026-12-18)

For a runner folder whose manifest label is not `D10` (the round-2 pilot of record `PR2`, P-196/P-199) the report
takes the label, trial count, seeds and holds from the run's manifest (`pilot` key) instead of D10 constants, and adds
**section h** (`h_round2`, code in `round2.py`). The D10 report is unchanged: same keys, same wording, no `pilot` key
and no section h (tested against the committed `results/d10_pilot_final.json`).

What changes for a non-D10 run (labels only, except section h):
- `decisions.pilot_closure.rule`, `status.pilot_closure.rule`, the D8 `consequence` and the rank-8 rule text name the
  run's label and size (e.g. "the PR2 pilot ... (10 records ...)");
- section a's verdict note names the run commit and label (not "P-183 D10 pilot code");
- section d: `highlight.planned_uses_D33` is counted from the run's own plans (key name kept for the fill helper; the
  gated round-2 plans have none), plus `n_records_joined`;
- section f: ledger source `<label>_pilot` (e.g. `PR2_pilot`) instead of `D10_pilot`;
- section c: `scored_thresholds.min_free_mem_gb` adds the P-193 recorded value (2.0 GB) and a note that its
  re-derivation from this pilot is open (candidate §9.2).

Section h (UNSCORED; per-tour facts from the records; the per-op attribution and the bounds are report definitions,
`INFERENCE`):
- per tour: ops completed / planned, handoffs, SAFE_STOP reason, op index, op kind and state; pass and D8 gate from
  section a; **C2c** (P-198) per release: windows, re-check (windows > 1), outcome (ok in the first window / ok after n
  windows / drop / fail-safe drop / no separation seen), time from separation to decision, E_z or not (E_z = an A->B
  handoff whose A grasp is `n+z`, the `check_plans.py` rule, mapped to the record's handoff number k); A7d watch
  entries; **P2/P4** (P-195): start-guard shifts (carry and A transit) and stops, carry-rule fires, "A empty" stops,
  slowed segments, carry margins (A aperture min/max against the 55.01-56.51 mm band, B F/T change max, B tracking
  max); `missed_detections` (turn / carry); **memory**: `peak_rss_mb`, P, the P-186 (2) rule value and whether it stays
  within the recorded 2.0 GB (P <= 1365.3 MB), free memory at start against the run's `min_free_mem_gb`, `mem_wait`;
  wall and simulated time; E_z planned, reached and executed;
- `counting`: the P-199 (1) rule quoted; figures for **all** tours that ran and for the **core** 28151-28160
  (`core_equals_all` when no top-up seed ran); per-op failure table (b_receive, a_receive, handoff, turn, carry, all:
  attempted, failed = the op a tour stopped at, exact two-sided 95 % Clopper-Pearson bounds); tour failure bound;
  stop reasons; C2c and carry totals;
- `kill_resume_check`: start 1 exit 3, exactly one record written by start 1 and no RECORD line for it (D36 finding 2),
  start 2 reconciled exactly that record, not re-run, ledger SHA and orphan SHA equal, todo line "N-1 of N", one
  resume only, start 2 exit 0; each PASS / FAIL / PENDING (not observable yet); the launcher's `kill_resume 1|0` line
  is read from `logs/HEAD_at_launch.txt`;
- `comparison_d10`: D10 computed from its committed records with the same functions (its pass counts and smoke verdict
  as recorded in `d10_pilot_final.json`, not re-judged, P-193 (a)) beside this pilot;
- `fill_c2c_d42_fires`: a suggested text for the candidate's hand-filled `FILL: c2c_d42_fires` marker (the fill helper
  prints it; it never writes a FILL marker).

New options: `--out-dir DIR` (a folder inside `experiments/D36_pilot_report/`; outputs are still refused inside the
input folder, `pilot_d10/` and `pilot_r2/`), `--robot-xml FILE` (section e's robot MJCF when the git-ignored default
is absent, e.g. in a worktree: the main tree's `third_party_cad/robot/generated/xarm7_g2_1305+.xml`, read as text),
`--d10-reference DIR`. Tests: `test_pr2_report.py` (PR2-shaped runner folder made by `run.py`'s own `execute()` from
the real C2c record `experiments/D46_c2c_check/s28148/tour_28148_straddle.json` and three edited copies with a P4
carry-loss stop, an A7d fail-safe drop and a P2 start-guard stop; kill after record 1 and resume). The after-pilot
commands are in `PR2_RUNBOOK.md`.

Monitoring while the pilot runs: `python -B experiments/D36_pilot_report/pr2_progress.py [PILOT_DIR] [--json]`
(standard library only, read-only): tours done and ledgered, starts and log exit lines, the current tour and its
elapsed time, SAFE_STOPs so far, and an ETA from `pilot_r2/plan_check.json`'s per-plan D28 wall model (also scaled by
measured / model of the tours that completed every op). Progress only, not a result. Tests: `test_pr2_progress.py`.

## What each section calls

Every module below is imported read-only. Nothing is modified.

| § | Content | Existing code called |
|---|---|---|
| a | Run-level verdict and per-trial criteria (pass, failures grouped by criterion id); for the pilot an UNSCORED smoke verdict of the run's code (manifest commit `e3fa63b`). D8 per-handoff pose change, JUDGED per P-186 (4) / P-187 N-R3-1 b / P-188 D-2 a / P-191: per record `d8_judged` (gate over the completed handoffs the selection keeps; clean tours: every completed handoff) and `d8_judged_summary`. The pilot's `criteria.py` has `JUDGE_HANDOFF_POSE = None`, so its verdict leaves D8 out and the D8 gate is read from these values. Agreement against criteria's own D8 computation | `verdict.verdict()` (integrity twice, then `criteria.aggregate`); `criteria.evaluate_record`; `handoff_pose.analyse_file`; `criteria.handoff_pose_changes` |
| b | Starts (head, present, orphans, reconciled, stopped workers, free memory). The interrupted trial: record start, ledger line, SHA equality, whether it was re-run or skipped on resume (RECORD log lines, present list, the `N of M trials to run` line), and whether the orphan's SHA equals the record's. The runner's own consistency checks now. Frozen paths: (1) a start k > 1 logged in STARTS.txt means the runner's resume check (git diff of the manifest frozen paths) passed, because `execute()` appends the start line only after every resume check; (2) an independent git diff from the manifest commit to each start head and to HEAD; (3) `integrity.code_problems`. Per start, `frozen_porcelain` (P-188 D-4 a runner, branch `g4-prereview-fixes`): the dirty frozen paths it logged, `clean`, `not read`, or `absent (older runner)` (the pilot); `integrity.starts_tree_notes` when the loaded `integrity.py` has it | `run.py`: `ledger_problems`, `ledger_hash_problems`, `foreign_files`, `orphan_arrays`, `plan_resume`. `integrity.code_problems`, using a read-only git (`--no-optional-locks`) |
| c | Per tour: `peak_rss_mb`, `wall_s`, `sim_time_s` (P-185 (1)), RTF, free memory and load at start, load retries. The brief's D28 wall model per plan (375 s per handoff or reorient op, 470 s per turn op; 16.6 h for the 6 plans). Remaining-time estimate. The scored `min_free_mem_gb` per the recorded rule (P-186 (2), P-188 MEM a): `memory_rule_candidates_gb.a` = max(2.0, 1.5 P) rounded up to 0.5 GB, P = `peak_rss_mb_max` / 1024; labelled final only at run state `COMPLETE` (`scored_thresholds`); b 1.5 P and c 4.0 GB shown as superseded. `min_free_disk_gb` 5.0 (P-189) for reference. Low-memory waits before tours (runner branch `g4-lowmem-wait`, P-186 (3)), from both sources: the `MEMWAIT` log lines (one per reading; a wait is recovered, interrupted at the cap, or has no outcome yet; deferred submissions; low-memory `INTERRUPTED` lines) and the record field `mem_wait` (`absent` = older runner, `none` = no wait), cross-checked (polls and waited seconds). A `MEMWAIT` line that does not parse is listed as a problem. With neither source: "no wait data (runner before g4-lowmem-wait)" | record fields written by `run.py` `run_job`; the log format of `wait_for_memory` / `execute` on `g4-lowmem-wait` |
| d | Per carry: contact counts (`robot_stand`, `cube_stand`, `arm_arm`, `robot_table`, `robot_block`, `robot_cube_nonpad`) in C1_park, C2_carry and C3_unpark (`#k`), joined to the plan's carry edge. Highlight: the rank-8 edge `A COAX-p97:n-x:y+y → n+y:y+z`, excluded from G4 by P-188 G-1 c (a 10 mm carry-only stand gate decided before any D10 record); its pilot contacts are labelled DISCLOSURE ONLY, not a decision input. Also shown: D33's static clearances and its 0/11 prior simulation tally, and any stand contact outside carries | The join repeats D33 `sim_carry_records`' 15 lines (that function needs the D28 compiler and a MuJoCo scene). Reference values come from D33's committed `precheck.json` |
| e | Needs the git-ignored robot MJCF `third_party_cad/robot/generated/xarm7_g2_1305+.xml` (read as text by `load_chain`; present in the main working tree only; without it the section reports why). Per carry: D31 metric, end vector and size, static window after the carry (end of carry to B's first touch) compared with the 0.10 mm pre-registered RCA trigger (P-187 N-R3-2 A: reported per carry; a trip requires a trace RCA reported with the result before any G4 claim; verdict unchanged): `rca_required` per carry, `n_rca_required`. P-185 rotation, FK lag check, holding segments; D32's reference maxima. When the loaded `criteria.py` has `carry_report()` (branch `g4-prereview-fixes`), its per-carry drift and `rca_required` beside D32's (`criteria_carry_report`; otherwise "absent") | `carry_slip.load_chain` and `analyse_record`, through a small path adapter for the runner's `<tid>.trace.npz` naming; `criteria.carry_report` if present |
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
Result on 2026-12-12 in the main working tree: **35 passed** (about 75 s, 96 MB peak RSS); after the decision-label
update: **49 passed** (about 110 s, 95 MB peak RSS). P-190 puts this file in the freeze's "all tests". The 14 added tests check: the existing JSON keys are still there;
no stale label in the markdown; D8 labelled JUDGED and its gate (unit cases: FAIL, NOT_CHECKABLE, a handoff not
completed, record errors, none); the pilot-closure rule; the scored memory value equals `memory_rule_candidates_gb.a`
and is final only at `COMPLETE`, disk 5.0; rank 8 as disclosure; the RCA trigger label and per-carry `rca_required`;
the branch's `criteria.carry_report` (executed from `git show g4-prereview-fixes:...`) against D32's static drift
(equal to < 1e-9 mm on the P-185 records); `frozen_porcelain` read when present (a copy of the synthetic folder with
the key added) and `absent (older runner)` otherwise.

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

**Dry run on the live pilot (2026-12-12 07:30 UTC, after the label update).** Same as before, with `import mujoco`
blocked by a meta-path finder and `report.RESULTS` pointed at a scratch folder outside the repository (so nothing was
written in the repository either): exit 0, 30.9 s, 98 MB peak RSS, no section error, MuJoCo not imported;
`pilot_d10/` unchanged during the run (path, size and mtime of every file before and after). State seen: 1 of 6
records (s28145, ledgered), 2 starts (the deliberate kill and the resume at 07:28 UTC), run state INCOMPLETE, pilot NOT
CLOSED; partial numbers only, not a result.

Example outputs, kept in `results/` (written before the label update; their labels are the old ones):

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

## Decision labels (P-186 to P-189)

Labels only: no computation changed, and no existing JSON key was renamed or removed (other tools read
`status.run_state`, `c_resources.peak_rss_mb_max`, `c_resources.memory_rule_candidates_gb.a` and others). Keys whose
names predate a decision keep them (`d8_reported_only`, `d8_summary_reported_only`,
`rca_trigger_mm (D32 PROPOSAL, not approved)`) and carry a `key_name_note`; the decision-labelled data is in added keys:
top-level `decisions`; `status.pilot_closure`; `meta.run_code_commit`; `a_verdict_criteria.d8_decision`,
`d8_judged_summary`, per trial `d8_judged`; `b_kill_resume.starts[].frozen_porcelain` / `frozen_dirty_paths` /
`frozen_tree`, `starts_tree_notes`; `c_resources.scored_thresholds`, `run_config_min_free_disk_gb`;
`d_stand_contact.highlight.role` / `decision`; `e_carry_slip.rca_trigger`, per carry `rca_required`, summary
`n_rca_required` / `rca_required_carries` / `n_static_not_computed`, `criteria_carry_report`.

- D8 per-handoff pose: JUDGED (P-186 (4); P-187 N-R3-1 b; P-188 D-2 a; P-191). Clean tours: every completed handoff (a handoff
  the tour stopped inside is not completed and not judged). Fault tours: the selection of the loaded `handoff_pose.py`
  (TF1's faulted handoff after its retry, N-R3-1 b, is noted as to be re-judged at the freeze commit, N-R3-6 a). The
  pilot ran at `e3fa63b` (`JUDGE_HANDOFF_POSE = None`), so its UNSCORED smoke verdict has no D8; the D8 gate is the
  report's own `d8_judged_summary.gate`. Consequence (P-186 (4)): NOT_CHECKABLE means a mechanical fix and a pilot
  rerun; FAIL goes back to the user.
- 0.10 mm post-carry static drift: the P-187 N-R3-2 A pre-registered RCA trigger (reported per carry; a trip requires an
  RCA; verdict unchanged).
- Rank-8 carry: excluded by P-188 G-1 c; its pilot stand contacts are disclosure, not a decision input.
- Pilot closure: P-188 O-2, run state `COMPLETE` only.
- Memory: P-186 (2) / P-188 MEM a: `c_resources.memory_rule_candidates_gb.a` is the scored `min_free_mem_gb` (b, c
  superseded); `min_free_disk_gb` 5.0 (P-189) shown for reference.

## Known gaps

- Kill-and-resume parsing was built on synthetic logs and folders. The real pilot's start 2 (07:28 UTC) was parsed by
  the 07:30 UTC dry run (record reconciled at start 2, not re-run, orphan SHA equal to the record's); no test covers
  the real logs.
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
- The scored free-memory value is the decided formula (P-186 (2)) applied as written; recording it is the user's step
  after the pilot (P-188 MEM a).
- D8 for fault tours uses the selection coded in the loaded `handoff_pose.py`; this report does not recompute the
  P-187 N-R3-1 b TF1 selection (the pilot has no fault tours).
- The D28 wall model is the brief's per-op constants (INFERENCE: it reproduces the brief's 16.6 h total for these
  plans).
- `git status` and `git diff` run from WSL on `/mnt/c`. They were clean on the frozen paths at 18:16 UTC. Line-ending
  differences between Windows and WSL git, if any appear, would show in section b as dirty files.
