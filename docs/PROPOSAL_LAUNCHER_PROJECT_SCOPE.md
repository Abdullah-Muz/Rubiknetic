# Proposal: the jobs after PR3 beside another project (launcher scope, compute cap) (`PROPOSAL`, not applied)

Written 2026-12-22 (UTC) on branch `g4-post-pr3-plan`, after PR3 launched (17:16:02Z, `main` `49cac47`) and before any
PR3 record was read. Answers item 5 of the coordinator's task after `docs/REHEARSAL_AFTER_PR3_2026-12-22.md` (branch
`g4-r3-rehearsal`, `4253a8a7`, blocker 6 and section 6.2). Nothing here is applied to a launcher: the changes are
patch files in `tools/launcher_scope/`, to be applied only under the decision-log row drafted in
`docs/ROWS_AFTER_PR3_DRAFT.md` (row "jobs after PR3 beside the other project"). No frozen path, no controller path and
not `pilot_r3/run_pilot.sh` is touched. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## 1. The problem (`FACT`)

| Launcher (branch) | Check | What it refuses |
|---|---|---|
| `fault_smoke_d3/run_smoke.sh` (D-3; `main`, re-pointed on this branch `4d89df6`) | `ps -eo pid,args \| grep -E 'seq_tour\.py\|replay\.py\|E9_scored_g4/run\.py\|…'` | any process on the machine whose arguments match, of any project |
| `fault_smoke_d3/compile_plans.sh` (D-3 compile) | the same form | the same |
| `D45_drop_injection/run_stage0.sh` (`g4-d45-inject`) | the same form | the same |
| `E9_scored_g4/run_scored.sh` (`g4-postpilot-prep`, `g4-freeze-r3`) | `$PSCMD \| awk` with `RS_RE` | the same |
| `tools/after_pilot_queue.sh` (`g4-pr2-rca`; F6 replays, F8 option A) | checks 2 and 3: run.py / seq_tour, replay / mujoco in the arguments, and **any process with libmujoco mapped** | every MuJoCo process of every project; `--wait-for-mujoco-free` then waits with no deadline |

P-218 (1) set the rule for PR3 only: "the launcher's other-job refusal applies only to this project's scripts; a
polypanda argument matching the replay pattern is not this project's job". `FACT` (`ps`, 2026-12-22 ~20:05Z): the
machine has 16 CPUs and 14 GB; besides PR3 (`/home/fwdev/.venvs/rubiknetic/bin/python`, working directory
`/mnt/c/dev/Rubiknetic`) it ran polypanda jobs (`/home/fwdev/projects/polypanda_v44code`, `…_v43train`) and AstraMesh
jobs (`/home/fwdev/projects/AstraMesh`), each near 110 % CPU. None of those has "rubiknetic" in its working directory or
command line.

## 2. The smallest change (`PROPOSAL`)

**Revised 2026-12-22 late evening** (written after PR3 launched, before any PR3 record was read) after the
independent review `docs/REVIEW_FREEZE_FIXES_2026-12-22.md`, findings 3, 4 and 15 (`FACT`, synthetic proc folders):
(3) an activated-venv job in a scratch clone whose path has no "rubiknetic" was dropped by the filter; (4) the
launcher patterns miss `replay_pr2.py`, `replay_pr3.py`, `make_tour_gif.py`, `dev_compile.py`, the queue, the freeze
tests, `run_scored.sh`, pytest and a spawn worker whose parent died; (15) `run_scored.sh` found the helper through
`readlink -f "$0"` after `cd`. Now:
- `project_only` also keeps a process whose working directory holds `src/rubiknetic` (a clone under any name), whose
  memory map names "rubiknetic" (a project-venv module loaded), or whose `VIRTUAL_ENV` names it; a live process whose
  working directory **or memory map** cannot be read is kept (fail safe).
- `mujoco_pids` lists every process with libmujoco mapped, and `project_jobs` (pattern matches + those, filtered,
  one line per pid) is what LS1-LS3 call: every launcher refuses on any project process with libmujoco mapped, as the
  queue's check 3 already did.
- The patterns gain `run_pilot.sh`'s wider form (`replay[A-Za-z0-9_]*.py`, `after_pilot_queue`, `make_tour_gif`) plus
  `pytest`, `run_scored`, `freeze_tests`, `run_candidate`, `dev_compile` and `multiprocessing.spawn`, each launcher
  without its own name (a wrapper naming the launcher itself is not refused).
- `run_scored.sh` reads the helper as `tools/project_jobs.sh` after `cd "$REPO"`, like the other launchers; LS3 adds
  tests that run the filter inside the launcher (`RS_PROC`). LS4's queue sources the same helper, which LS4 adds to
  `g4-pr2-rca` byte for byte (checked by `tools/test_project_jobs.py`).
The text below is the first version, kept for the record; where it differs, this paragraph holds.

One rule, the one the queue already uses to label processes (`pinfo`: "this project" when the working directory or the
command line contains "Rubiknetic"), applied as a filter after each existing check. The patterns are not changed.

- **New helper `tools/project_jobs.sh`** (committed on this branch; inert until a launcher sources it): `project_only
  PROC` reads "pid rest" lines and keeps those whose `/proc/<pid>/cwd` or line contains "rubiknetic" in any case (main
  tree, every `Rubiknetic_wt_*` worktree, the venv `/home/fwdev/.venvs/rubiknetic`). Fails safe: a live process whose
  working directory cannot be read is kept; an exited one is dropped. Tests: `tools/test_project_jobs.py` (synthetic
  proc folder; no process is started).
- **Launchers** (one added block each, after the existing `OTHERS=` line; patch files below): `OTHERS=$(printf '%s\n'
  "$OTHERS" | project_only /proc)`. The filter runs on the captured list, after `ps` has returned, so the launcher's own
  pipeline cannot match itself. `run_scored.sh` takes the helper from its own location, and in its test mode filters
  only when `RS_PROC` names a fake proc folder, so its existing tests are unchanged.
- **Queue**: a new opt-in flag `--project-only` (default unchanged, so the existing tests that expect an
  other-project refusal still hold). With it, checks 2 and 3 (process list and libmujoco maps) keep only this
  project's processes; every other-project process left out is written to `queue.log` as `IGNORED (--project-only)`
  with its project path and command line. Check 4 (at least 5 GB available) still sees the whole machine.

| Patch (`tools/launcher_scope/`) | Applies to | SHA-256 |
|---|---|---|
| `LS1_fault_smoke_d3_project_only.patch` | `run_smoke.sh`, `compile_plans.sh` (merged `main`) | see `tools/launcher_scope/SHA256SUMS` |
| `LS2_d45_run_stage0_project_only.patch` | `run_stage0.sh` (after merge 2) | idem |
| `LS3_run_scored_project_only.patch` | `run_scored.sh` (after merge 2) | idem |
| `LS4_after_pilot_queue_project_only.patch` | `tools/after_pilot_queue.sh` and its test, on `g4-pr2-rca` | idem |

Order: LS1-LS3 in one commit on `main` after merge 2 and after the row; LS4 on `g4-pr2-rca` (the queue runs from that
worktree). The runbook commands then gain nothing except `--project-only` on the queue lines (F6, F8).

What it does not change: the one-job-at-a-time rule inside this project (P-201 (3) for this project's own jobs; the
patterns are unchanged); the memory gates (`run.py`'s wait before each tour, `run_scored.sh`'s `min_free_mem_gb`,
the queue's 5 GB, the D-3 and compile 4 GB checks); `pilot_r3/run_pilot.sh`.

Residual risk (`INFERENCE`, revised): a process of this project run by a system Python from a copy outside any
clone, with no project module mapped and no project venv activated, would be missed; so would a MuJoCo job of this
project run as another user (its map cannot be read, so `mujoco_pids` cannot see it). Every launcher and
runbook command here runs from the main tree or a `Rubiknetic_wt_*` worktree with the project venv, so this needs a
deliberate departure from the runbook.

False refusals (`INFERENCE`; reviewer's closure check N5, N6, 2026-12-22 night; kept fail safe, the filter is not loosened): a
read-only viewer in this tree whose command line names a pattern (`less run_scored.sh`, `rg pytest docs`, `tail -f` on a
D45 log), a job of another project started from a shell with the project venv active (`VIRTUAL_ENV`), and a matching
process of another user (unreadable). Since then the LS1-LS3 refusal lists each process by pid and command line and
adds: "A viewer such as less or tail naming a project file, or a shell started with the project venv active, counts
too: close it or deactivate the venv, then start again." (`experiments/E9_scored_g4/test_run_scored.py` checks the
advice in the refused cases; 32 passed, rehearsal part 4.)

## 3. Compute cap under contention (`FACT` for the code, `INFERENCE` for the estimate)

**How the cap is counted.** `run.py` (`COMPUTE_CAP_H = 120.0`, P-187 #18 a; `compute_line`, `records_wall_s`,
`run_job`): compute used = `D10_COMPUTE_H` (8.95 h after patch 01R) + the sum of the scored records' `wall_s`.
`wall_s` is **wall-clock time** (`time.perf_counter()`), measured in the worker from the start of the last model-load
attempt to the end of the tour. It is not CPU time. Not counted: the low-memory waits before a tour (they run in the
parent before the worker starts), failed load attempts (t0 is reset per attempt), the time between tours and starts,
and tours lost to an interruption (no record). The §7.6 re-runs write no scored record and are not counted. Above the
cap the runner logs STOP-AND-REPORT; it does not stop itself (the operator does, P-187 #18 a).

**So sharing the CPU can trigger the cap.** A tour that waits for CPU time takes longer in wall time, and that whole
wall time is counted.

| Basis | Scored tours, quiet | Room under the cap (120 - 8.95 = 111.05 h) | Slowdown factor that reaches the cap |
|---|---|---|---|
| Runbook P14 (`INFERENCE` from PR2's walls, 2.42 h per full tour) | 57-59 h | 111.05 h | **1.88-1.95** |
| Readiness bracket | 55-74 h | 111.05 h | **1.50-2.02** |

Precedent for the size of a slowdown on this machine (`FACT`, `experiments/D45_drop_injection/STAGE0_READINESS.md`
section 4, branch `g4-d45-inject`): the D45 cost model uses a wall/sim ratio of 12 quiet and about 30 loaded, a factor
of about 2.5. PR2's walls were also measured beside other work. `INFERENCE`: a factor of 1.5-2 is plausible if the
other project keeps several CPU-heavy processes running for the whole 2-3 days; with 16 CPUs and one scored tour at a
time (`SCORED_WORKERS = 1`), the slowdown comes from memory bandwidth, cache and WSL scheduling rather than from a lack
of cores, so it is not predictable from the core count.

**What to do (`PROPOSAL`; superseded 2026-12-22 by the review's option B, drafted as row 4b of
`docs/ROWS_AFTER_PR3_DRAFT.md`: the cap is decided before the freeze commit, with `tools/compute_cap_projection.py`).**
1. Before the scored launch, read PR3's own measured walls (section c of `pr3_pilot_final.md`, available after
   `PILOT_DONE`): PR3 ran beside `polypanda_integ` (P-218). Their ratio to PR2's walls is the measured slowdown under
   that contention. If (scored tours at PR3's walls) + 8.95 h exceeds about 100 h, report it to U before the launch.
2. Watch the COMPUTE lines (`run_scored.sh` logs one after each record). The cap is a stop-and-report trigger, not a
   target; reaching it under contention is an operations event, and only U decides what follows (P-187 #18 a,
   P-192 NR1 a for a stopped run).
3. If U wants the cap to be insensitive to other projects, the alternative is to stop the other project during the
   scored run, or a new row that changes what is counted. Neither is proposed here; counting CPU time instead of wall
   time would change a frozen file and the pre-registered rule.

## 4. Validation (`FACT`, 2026-12-22; first version: `docs/REHEARSAL_AFTER_PR3_2026-12-22_PART2.md`; revised version: `docs/REHEARSAL_AFTER_PR3_2026-12-22_PART3.md`)

- `tools/test_project_jobs.py`: 3 passed (synthetic proc folder).
- LS1-LS3 apply with `git apply --check` on the rehearsal clone after merge 2; `bash -n` passes on all four scripts;
  `experiments/E9_scored_g4/test_run_scored.py` passes unchanged after LS3.
- LS4 on `g4-pr2-rca` `4bbb499a`: `tools/test_after_pilot_queue.py` 111 passed (105 earlier + 6 new: other projects
  ignored and logged, this project's processes still refused in four forms, an exited process dropped).
