# After PR2 on the FAIL path: from `PILOT_DONE` to a scope brief ready for the user

**Status: procedure (`PROPOSAL`), not a decision. NOT RUN.** Written 2026-12-19 on branch `g4-pr2-rca` while PR2 was
still running (tour 7 of 10; `PILOT_DONE` absent). It orders steps that are already approved: accept the verdict
after the D36 report (P-202 (1)); on FAIL, root-cause analysis first, then a scope decision by the user (P-199 (2));
the G4 tour GIF after the D36 report, one MuJoCo job at a time (D50). It decides nothing.

Labels: `FACT` (read from code, files or git), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

Why a separate FAIL path (`FACT`): `tools/post_pr2.sh` on `g4-postpilot-prep` (`3c04385`) starts with merge
approval 1 (`g4-pr2-report` into `main`) and is built mainly for the PASS path. The interim read (P-203) already has
two failed tours, so the P-200 (1) verdict is FAIL whatever tours 7-10 show (README section 6). Nothing below needs a
merge into `main`.

Conventions: every command runs in WSL Ubuntu-24.04; `P=/home/fwdev/.venvs/rubiknetic/bin/python`; `OMP_NUM_THREADS=1`;
one heavy job at a time. Nothing is ever written under `experiments/E9_scored_g4/pilot_r2/` (the report tool, the
offline scripts, the prediction check and the queue refuse to). Who: **U** = the user must act or decide (a STOP);
**A** = the assistant may run it unattended once the previous STOP is cleared.

## Overview

| Step | What | Who | Machine time |
|---|---|---|---|
| 0 | Has PR2 ended? (read-only) | A | seconds |
| 1 | D36 report from the `g4-pr2-report` worktree (no merge) | A | about 5 min, < 1 GB |
| 2 | P-200 (1) fields from the report | A | seconds |
| **STOP U1** | **The user confirms the P-200 verdict (FAIL expected) and the reading of rows 1-6** | **U** | |
| 3 | Offline RCA re-run on the full PR2 set into `experiments/D51_pr2_rca_t10/` | A | about 3 min, < 0.3 GB |
| 4 | Mechanical check of predictions T1-T4 on tours 7-10 | A | seconds |
| **5 (U2)** | **Create the detached replay checkout of `2276c24` (a git write in the main repository's metadata)** | **U** | seconds |
| **6 (U3)** | **Launch `tools/after_pilot_queue.sh` from a WSL terminal: replays Q2, Q1, Q2c, Q1c, GIF record, GIF frames** | **U** launches, then unattended | about 7.7-8.4 h |
| 7 | `analyse_replay.py Q2 Q2c Q1 Q1c` (no MuJoCo) | A | minutes |
| 8 | GIF encode (Pillow only); publishing stays a user decision | A; publishing **U** | about 1 min |
| 9 | Fill the `⟦FILL⟧` slots of `docs/G4_SCOPE_DECISION_BRIEF_DRAFT.md` | A | |
| **STOP U4** | **The user's scope decision (brief options A-E); then the DECISION_LOG row on the user's approval** | **U** | |

Total machine time (`INFERENCE`, from the estimates in README section 7, `make_tour_gif.py`'s docstring and the
partial report's 21 s): about 8-8.7 h, of which about 8 h is the unattended queue. The four replay estimates assume a
quiet machine (about 12 s wall per simulated second plus 70 s): 45 + 111 + 48 + 93 min = about 5.0 h; GIF record
2.5-3 h; frames 15-25 min.

## Step 0. Has PR2 ended? (A, read-only)

```bash
cd /mnt/c/dev/Rubiknetic || exit 1
ls experiments/E9_scored_g4/pilot_r2/logs/                         # PILOT_DONE must be listed
ps -eo pid,etime,args | grep -E 'E9_scored_g4/run.py|run_pilot.sh|seq_tour' | grep -v grep    # must print nothing
tail -2 experiments/E9_scored_g4/pilot_r2/logs/start*.log         # expected: "start2 exit 0" (complete)
```

- `FACT` (`PR2_RUNBOOK.md` step 1): `run_pilot.sh` writes `PILOT_DONE` whatever the exit code; `PILOT_DONE` alone
  closes nothing (P-188 O-2); the closing condition is the report's run state `COMPLETE` (step 2).
- From this point on, reading tours 7-10 is allowed. Before it, `run_offline.sh` and the queue refuse to read them or
  run (`PILOT_DONE` check).

## Step 1. D36 report without merging (A)

`FACT`: the PR2-aware report (section h: label from the manifest, P-199 counting, kill-and-resume check, D10
comparison; tours without a criteria result counted as not evaluated) is on `g4-pr2-report` (`3399496`), not on
`main`. `main`'s `report.py` would run with D10 wording and without section h. So the report must come from that
branch. Running it from its worktree is Option B of `experiments/D36_pilot_report/PR2_RUNBOOK.md` section 0, the way
the partial report of 2026-12-18 was made (`out_pr2_partial/NOTE.md`): the worktree holds copies of the 35 git-ignored
manifest artifacts (robot MJCF, meshes, D8 tilt table; SHA-256 equal to the manifest), without which the report reads
INVALID ("artifact unreadable"). Outputs go only to a sub-folder of the worktree's `experiments/D36_pilot_report/`
(`report.py` refuses any other place and refuses an existing name).

```bash
cd /mnt/c/dev/Rubiknetic_wt_g4_pr2_report || exit 1
export GIT_DIR=/mnt/c/dev/Rubiknetic/.git/worktrees/Rubiknetic_wt_g4_pr2_report \
       GIT_WORK_TREE=/mnt/c/dev/Rubiknetic_wt_g4_pr2_report OMP_NUM_THREADS=1   # the worktree's .git holds a Windows path
PR2=/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2
$P -B experiments/D36_pilot_report/report.py $PR2/run/results --logs $PR2/logs --trials $PR2/trials.json \
    --out-dir experiments/D36_pilot_report/out_pr2_final --name pr2_pilot_final
$P -B tools/post_pilot_check.py $PR2 --report experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.json
unset GIT_DIR GIT_WORK_TREE
```

- Check the end of the printout for `sections with errors:`. A section error is a reason to look, not a pilot result.
- If the report reads INVALID with "artifact unreadable", the git-ignored copies are missing: re-copy them as
  `out_pr2_partial/NOTE.md` describes, then rerun under a new `--name` (for example `pr2_pilot_final_2`).
- The report's git checks (section b) are of the worktree's HEAD, not of the main tree (`FACT`, NOTE.md). State this
  in the brief.
- Optional, user's call: the independent re-judge (A3b of `post_pr2.sh`) needs `tools/verify_g4.py` from
  `g7-repro-guide`. It is not needed for a FAIL that the report's own criteria already show.

## Step 2. P-200 (1) fields (A, read-only)

The same fields that `post_pr2.sh` step `p200` reads (P-200 (1): PASS iff rows 1-6 hold; row 7 is a finding):

```bash
$P -B -I - /mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.json <<'PY'
import json, sys
r = json.load(open(sys.argv[1], encoding="utf-8"))
a, h = r.get("a_verdict_criteria", {}), r.get("h_round2", {})
def get(f):
    try:
        return f()
    except Exception as e:  # noqa: BLE001
        return f"UNREADABLE: {type(e).__name__}: {e}"
print("1 run_state      ", get(lambda: r["status"]["run_state"]["state"]))
print("2 smoke verdict  ", get(lambda: (a.get("verdict") or {}).get("status")))
print("3 per-trial pass ", get(lambda: [[x.get("id"), x.get("pass_")] for x in a["per_trial"] if isinstance(x, dict)]))
print("4 counting all   ", get(lambda: {k: h["counting"]["all"][k] for k in ("n_tours", "n_pass", "n_fail", "n_not_evaluated")}))
print("5 kill-resume    ", get(lambda: h["kill_resume_check"]["overall"]))
print("6 D8 gate        ", get(lambda: a["d8_judged_summary"]["gate"]))
print("7 n_rca_required ", get(lambda: r["e_carry_slip"]["summary"]["n_rca_required"]))
print("section errors   ", sorted(k for k, v in r.items() if isinstance(v, dict) and "error" in v))
PY
```

- `FACT`: this snippet was run on 2026-12-19 on the committed partial report
  (`out_pr2_partial/pr2_partial_20261218T2104Z.json`, 0 records): rows 1-3 and 5-7 read; row 4 was UNREADABLE there
  because that report predates `n_not_evaluated` (added in `7e694eb`; present in the current `round2.py`).
- Reading: run state `COMPLETE` and any of rows 2-6 failing gives FAIL. Run state not `COMPLETE` is INCOMPLETE:
  this runbook ends there and the resume-or-abandon choice (P-188 O-2, `PR2_RUNBOOK.md` step 3) goes to the user.
  An integrity status (INVALID, RERUN_REQUIRED), a D8 gate NO_HANDOFF / NO_RECORDS or a section error in a, b or h
  is outside the rule: the user decides.

### STOP U1 (user): the PR2 verdict

The user confirms the P-200 (1) reading (FAIL expected; P-202 (1)) from the report, step 2's fields and the per-tour
table. The user also says when the records, logs and report are committed and approves the PR2 row of
`docs/DECISION_LOG.md` (no tool here commits records or edits the log). P-199 (2): no third round follows
automatically. Steps 3-9 may start once the verdict is confirmed; they do not depend on the commit.

## Step 3. Offline RCA re-run on the full PR2 set (A)

`FACT`: `run_offline.sh` (commit `a1973d4`) takes a trial list and `--out-name`; with a list other than the six it
copies the six analysis scripts to `experiments/<name>/` and runs them there, so the committed six-tour tables stay. It
refuses trials beyond the six while `PILOT_DONE` is absent or a PR2 process is alive. On the six allowed tours, the
copy reproduced the committed `tables/` and `results/summary.json` byte for byte (10 of 10 files, 2026-12-19).

```bash
cd /mnt/c/dev/Rubiknetic_wt_pr2_rca || exit 1
TIDS=$($P -B -I -c "import json,sys; print(','.join(t['tid'] for t in json.load(open(sys.argv[1]))['trials']))" \
       /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/trials.json)
echo "$TIDS"                       # expected s28151..s28160 (plus s28161/s28162 only if the P-196 top-up added them)
bash experiments/D51_pr2_rca/run_offline.sh --out-name D51_pr2_rca_t10 "$TIDS"
```

- Only trials with a finished record can be listed: a trial without `<tid>.json` makes `extract_tables.py` fail
  (`INFERENCE` from the code; it opens every listed record). If a tour has no record, drop it from the list and say so.
- Known limit (`FACT`, `analyse.py`): the `tours` block of `results/summary.json` is hard-coded to the six-tour
  interim (`"3/3"`, `"1/3"`, Clopper-Pearson of 4 of 6). In the t10 copy it is stale; take tour counts from the D36
  report. All other numbers are computed from the tables.

## Step 4. Predictions T1-T4 (A)

`FACT`: `check_predictions.py` (commit `a1973d4`, made while `PILOT_DONE` was absent) holds T1-T4's thresholds as
README section 7 states them and counts only the new tours' rows. It cannot be tuned after the fact without a visible
commit. In-sample smoke on the six tours (not evidence): T1-T4 all HELD.

```bash
cd /mnt/c/dev/Rubiknetic_wt_pr2_rca || exit 1
$P -B experiments/D51_pr2_rca/check_predictions.py --dir experiments/D51_pr2_rca_t10 \
    --new s28157,s28158,s28159,s28160        # add s28161,s28162 only if step 3's list has them
```

Output: `experiments/D51_pr2_rca_t10/results/predictions_T1_T4.json` with HELD / FALSIFIED / UNDECIDABLE /
NOT_TESTED per prediction. A FALSIFIED prediction is kept and reported as such (negative results are preserved).

## Step 5 (U2). Detached checkout of the PR2 commit for the replays (user)

`FACT` (README section 7): the replays run the code PR2 ran (`2276c24`), because merges after PR2 may change controller
paths. Creating the worktree writes into the main repository's `.git/worktrees/`, so the user runs it (from WSL, so
that WSL can read it):

```bash
git -C /mnt/c/dev/Rubiknetic worktree add --detach /mnt/c/dev/Rubiknetic_wt_pr2_code 2276c247782d8b2cc96298f9b75b7ba79af4352c
cat /mnt/c/dev/Rubiknetic_wt_pr2_code/.git
```

The queue checks the checkout's HEAD by reading its gitdir (no git call) and refuses anything other than detached
`2276c247782d8b2cc96298f9b75b7ba79af4352c`.

## Step 6 (U3). The job queue (the user launches it; then unattended)

`tools/after_pilot_queue.sh` (commit `deac4a7`) runs, one at a time and in this order: `replay_Q2`, `replay_Q1`,
`replay_Q2c`, `replay_Q1c`, `gif_record`, `gif_frames`. Before **every** job it refuses (exit 2) unless:
`PILOT_DONE` exists; no `run.py` / `run_pilot.sh` / `seq_tour` process is alive; no other MuJoCo job of the project
runs (arguments naming `replay.py`, `replay_pr2.py`, `make_tour_gif.py` or `mujoco`, or `libmujoco` mapped in
`/proc/<pid>/maps`); `free -g` shows at least 5 GB available; the job's inputs exist. It stops on the first failure
(exit 1), including any file under `pilot_r2/` newer than the job's start. It is resumable: jobs with a recorded
success are skipped.

```bash
Q=/mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_queue.sh
bash $Q --dry-run                                # machine ready? inputs ready? the exact commands; runs nothing
nohup bash $Q --wait-min 30 > /dev/null 2>&1 &   # survives closing the terminal; its log is the record
tail -f /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/queue/queue.log
bash $Q --list                                   # done / failed / pending per job
```

- Log folder `experiments/D51_pr2_rca/out/queue/`: `queue.log` (command, start/end UTC, exit code, wall seconds, peak
  RSS per job), `<job>.log`, `<job>.time`, `<job>.ok` or `<job>.failed`. The replay audit files
  (`out/<preset>/audit.npz`, about 60-110 MB each) stay out of git; the small logs and `summary.json` /
  `d51_checks.json` may be committed.
- GIF poses and frames go to `~/rubiknetic_tour_gif` (WSL disk, survives a WSL restart; `/tmp` may not).
- A replay that exits 1 has failed V1 (trace or signals not bit-identical, or a module differs): `INFERENCE` from D41
  `replay.py`'s return rule. Such a replay is **void**, not evidence. The queue stops there. The user decides whether
  to look first (`<job>.log`), rerun with `--retry-failed`, or run the remaining jobs by hand (README section 7).
- Ctrl-C or `kill <queue pid>` stops the running job's process tree (exit 3); that job reruns next time.
- Keep the machine awake (no Windows sleep) for the about 8 h.

## Step 7. Replay checks (A; no MuJoCo)

After the four replays have `.ok` (it may run while `gif_record` runs; it imports numpy only):

```bash
cd /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca || exit 1
$P -B analyse_replay.py Q2 Q2c Q1 Q1c          # writes out/<tag>/d51_checks.json and out/P2a.json
```

The pre-stated checks V1, V2, P2b, P2c, P1a, P1b, P1c are in README section 7 and in the docstring of
`analyse_replay.py`. V1 failing voids that replay.

## Step 8. GIF encode (A); publishing (U)

```bash
cd /mnt/c/dev/Rubiknetic_wt_g4_tour_gif || exit 1
~/.venvs/drake/bin/python -B experiments/D50_tour_gif/make_tour_gif.py encode --out ~/rubiknetic_tour_gif
```

`FACT` (`make_tour_gif.py`): the GIFs go to `docs/media/` of that worktree only if the re-run tour passed (state
matches, no safe stop); otherwise to the git-ignored `test_gifs/`. The tour is a D10 development seed (28146);
PR2 seeds are refused. Putting a GIF in the README (`README_SNIPPET.md`) and merging `g4-tour-gif` are the user's
decisions (merge approval 2 in `post_pr2.sh`; D50 "publish only if the re-run passes").

## Step 9. Fill the scope brief (A)

`docs/G4_SCOPE_DECISION_BRIEF_DRAFT.md` on this branch, slot by slot:

| Brief slot | Source |
|---|---|
| line 57 "tours 7-10 (about `⟦FILL: date⟧`)" | `PILOT_DONE` time / end of `start2.log` (step 0) |
| table rows s28157-s28160 (and s28161/s28162 only if present) | D36 report per-trial table, `out_pr2_final/pr2_pilot_final.md` |
| section 1.1 "k of 10", run state, kill-and-resume, D8 | step 2 rows 4, 1, 5, 6 |
| section 1.2 T1-T4 | step 4, `predictions_T1_T4.json` (values and outcome) |
| section 1.3 Q1, Q1c, Q2, Q2c | step 7, `out/<tag>/d51_checks.json` (void replays stated as void) |
| line 221 "k of 10" | step 2 row 4 |
| section 5, the recommendation (left empty in the draft) | written only after the slots above; labelled `PROPOSAL` |

Also state in the brief: the report came from the `g4-pr2-report` worktree (its git checks are of that worktree);
the interim read at 6 of 10 (P-203); the t10 summary's stale `tours` block (step 3); every exploratory test as
exploratory. Commit the brief, the t10 tables and the small replay outputs on `g4-pr2-rca` with explicit
`git add <paths>`; nothing is merged into `main`.

### STOP U4 (user): the scope decision

The user chooses among the brief's options (A fix + new pilot under an amended P-193 (e); B c1-only; C a statistical
bar fixed in advance; D stop with a negative result; E a revised metric in a new pre-registration) or something
else. The decision and any amendment go into `docs/DECISION_LOG.md` only on the user's approval.

## What this runbook does not do

- No merge into `main`, no commit of PR2 records, no edit of `docs/DECISION_LOG.md` or `RUBIKNETIC_MASTER_SPEC.md`.
- No change to any frozen file or threshold. Any change of a limit or metric suggested by tours 7-10 would be post hoc
  (README section 1, "Where the limits came from").
- `ASSUMPTION`: all MuJoCo jobs of the project run in WSL. The queue cannot see Windows-side processes.
