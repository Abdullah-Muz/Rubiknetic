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
| 4 | Mechanical check of predictions T1-T4 and T5-T7 on tours 7-10 | A | seconds |
| 4b | Fill the scope brief's result slots into a new file (`fill_brief.py`) | A | seconds |
| **5 (U2)** | **Create the detached replay checkout of `2276c24` with Windows git, link the robot model into it and copy the magnet tables into it (a git write in the main repository's metadata; corrected 2026-12-20, twice)** | **U** | seconds |
| **6 (U3)** | **Launch `tools/after_pilot_queue.sh` from a WSL terminal: replays Q2, Q1, Q2c, Q1c, GIF record, GIF frames** (or, the user's choice, `--review-order` with X6/X4, and Q4/C5b, enabled: Q1, Q2, X6, X4, Q4, C5b, Q2c, Q1c, GIF) | **U** launches, then unattended | about 7.7-8.4 h (with X6/X4 about 11.5-14 h; with Q4/C5b as well about 13.3-16.7 h) |
| 7 | `analyse_replay.py` on the replays that ran (no MuJoCo) | A | minutes |
| 8 | GIF encode (Pillow only); publishing stays a user decision | A; publishing **U** | about 1 min |
| 9 | Brief: replay rows and the hand-written parts (step 4b already filled the slots) | A | |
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

T5-T7 (added 2026-12-20): `check_predictions_t5_t7.py` (commit `99e5617`, 2026-12-20T02:17Z, before `PILOT_DONE`;
README §7 rules with the X1-X3 definitions; on the committed six-tour tables it reproduces the README's six-tour
values) scores them the same way:

```bash
$P -B experiments/D51_pr2_rca/check_predictions_t5_t7.py --dir experiments/D51_pr2_rca_t10 \
    --new s28157,s28158,s28159,s28160
```

Output: `experiments/D51_pr2_rca_t10/results/predictions_T5_T7.json`.

Revision 1 of the checker (2026-12-20, before tours 7-10 were opened; no rule or threshold changed) implements the
readings of `PRESTATED_READINGS.md` (review `REVIEW_T5T7_FILLER.md`): new turns in `turns.csv` without a
`turn_pose.csv` row are listed (`unscored_new_turns`) and T7 is then reported "on scorable turns"; T5c is marked
"reading-dependent" if a side with n ≥ 5 falls on the other side of 0.3; `--new` refuses s28151-s28156; a non-finite
value gives UNDECIDABLE; the output carries the checker's `checker_sha256`, which `fill_brief.py` copies into the brief.

## Step 4b. Fill the scope brief mechanically (A; no MuJoCo; seconds)

Added 2026-12-20 so that the scope decision can follow the pilot within minutes, before the replays. `FACT`
(`fill_brief.py`, tested on synthetic reports only, `test_fill_brief.py`): it reads the D36 report of step 1 and the two
prediction files of step 4, and writes a NEW file `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md` (the draft is never edited;
an existing output is refused). It fills every `⟦FILL⟧` slot (PILOT_DONE time, tours s28157-s28160 in the §1.1 table,
the P-200 (1) line with a mechanical reading of rows 1-6, T1-T7, option D's count; the replay rows as "not run when this
brief was filled") and inserts §1.1a (per-tour table for all 10 tours, counts by hold, per-operation failure estimates
with exact Clopper-Pearson intervals) and §3.0 (the brief's failure-count numbers and `option_numbers.py`'s S6
recomputed from PR2 final counts). It refuses (exit 2, nothing written) if the report's run state is not COMPLETE,
its seeds are not exactly 28151-28160, a section a/b/g/h has an error, the smoke verdict / D8 / kill-and-resume is
outside the P-200 (1) rule, the mechanical reading is PASS (then the PASS path applies), or any `⟦FILL` would remain.

```bash
cd /mnt/c/dev/Rubiknetic_wt_pr2_rca || exit 1
$P -B experiments/D51_pr2_rca/fill_brief.py \
    /mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.json \
    --predictions experiments/D51_pr2_rca_t10/results/predictions_T1_T4.json \
    --predictions-t5t7 experiments/D51_pr2_rca_t10/results/predictions_T5_T7.json
```

- Use the report's actual `--name` if step 1 needed a rerun (for example `pr2_pilot_final_2.json`).
- The printout lists every slot filled and the diff size. Read §1.1a and §3.0 before handing the brief to the user;
  the text outside the slots is the draft's (written at 6 of 10) and is not rewritten. Still by hand: the X9
  disclosure (README §7) and §5 (the recommendation, `PROPOSAL`).
- After step 7, the replay rows can be filled into a second new file:
  `... --replay-dir experiments/D51_pr2_rca/out --out docs/G4_SCOPE_DECISION_BRIEF_FILLED_REPLAYS.md`.

## Step 5 (U2). Detached checkout of the PR2 commit for the replays (user)

`FACT` (README section 7): the replays run the code PR2 ran (`2276c24`), because merges after PR2 may change controller
paths. Creating the worktree writes into the main repository's `.git/worktrees/`, so the user runs it.

**Corrected 2026-12-20.** The first version of this step ran `git worktree add` from WSL. Two facts found on
2026-12-19 (`OPTION_TESTS_READY.md` §6) break that, and a third was found on 2026-12-20 while checking this runbook:
- (a) `FACT`: WSL git (2.43) cannot read the main repository's objects (`git archive 2276c24` from WSL: "unable to
  read tree"; Windows git 2.55 reads it). The worktree must be made with **Windows git**.
- (b) `FACT`: `third_party_cad/` is git-ignored (`.gitignore` line 75 at `2276c24`: `third_party_cad/`), so a fresh
  checkout has no robot model, and every replay (and the GIF) would fail at model load. The robot model is made
  available by a link to the main tree's copy, made from WSL (Git Bash's `ln -s` copies by default; Windows git
  cannot make a WSL link). The GIF worktree already has such a link (`FACT`, checked 2026-12-20:
  `/mnt/c/dev/Rubiknetic_wt_g4_tour_gif/third_party_cad -> /mnt/c/dev/Rubiknetic/third_party_cad`).
- (c) `FACT` (2026-12-20): the magnet near-field table
  `experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz` is one of the 51 artifacts in PR2's
  `MANIFEST.json` and is git-ignored (`.gitignore` line 76 at `2276c24`: `experiments/D8_alignment/results/tables/`).
  It is the only manifest artifact outside `third_party_cad/` that `2276c24` does not track. Without it the replay
  stops before simulating anything: D41 `replay.py` `artifact_check` hashes every manifest artifact
  (`Path.read_bytes`, so a missing file raises), and E4's `magnet_availability` accepts validated table files only.
  The GIF worktree has it through a link (`results/tables -> /mnt/c/dev/Rubiknetic/experiments/D8_alignment/results/tables`).
  For the replay checkout this step **copies** the folder (6 files, about 0.2 MB): `magnets.py` writes into that
  folder when a table is missing or its grid differs, and a copy keeps any such write out of the main tree. The
  replay's manifest check and E4's check compare the SHA-256 either way.
- `FACT`: the main repository's own path is recorded by git as `C:/Dev/Rubiknetic` (capital D, `git worktree list`);
  the queue maps the gitdir to `/mnt/c/Dev/...`, which WSL resolves (checked on the GIF worktree's gitdir).

In the user's **PowerShell** (or Git Bash: the same `git` line with `/c/dev/...` paths):

```powershell
git -c core.autocrlf=false -C C:\dev\Rubiknetic worktree add --detach C:\dev\Rubiknetic_wt_pr2_code 2276c247782d8b2cc96298f9b75b7ba79af4352c
wsl -d Ubuntu-24.04 --exec ln -s /mnt/c/dev/Rubiknetic/third_party_cad /mnt/c/dev/Rubiknetic_wt_pr2_code/third_party_cad
wsl -d Ubuntu-24.04 --exec cp -a /mnt/c/dev/Rubiknetic/experiments/D8_alignment/results/tables /mnt/c/dev/Rubiknetic_wt_pr2_code/experiments/D8_alignment/results/
git -C C:\dev\Rubiknetic_wt_pr2_code rev-parse HEAD        # 2276c247782d8b2cc96298f9b75b7ba79af4352c
git -C C:\dev\Rubiknetic_wt_pr2_code status --short        # expected: only "?? third_party_cad" (the link; the copied tables folder is ignored)
wsl -d Ubuntu-24.04 --exec bash /mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_queue.sh --dry-run
```

- `--exec` runs the command without a shell, so nothing in it is expanded by WSL's login shell (`wsl -- cmd` hands
  the line to a shell; harmless here, since the lines have no variables, but `--exec` removes the question).

- `-c core.autocrlf=false` applies to this command only. The repository's `.gitattributes` (`* text=auto eol=lf`)
  already keeps LF; the option is a second guard, because the replay compares every loaded module's git blob with
  `py_blobs_2276c24.tsv` (D41 accepts CRLF-only differences, but LF avoids the question).
- The link is read-only in use (the replays only load the model) and is **never committed**: the ignore rule
  `third_party_cad/` matches directories, not a link, so `git status` shows the link as untracked (`FACT`, the same
  output in the GIF worktree). Never run `git add` in this checkout; it is a throwaway detached checkout.
- Fallback if a link is not wanted: a copy from WSL,
  `cp -a /mnt/c/dev/Rubiknetic/third_party_cad /mnt/c/dev/Rubiknetic_wt_pr2_code/` (about 203 MB; a directory, so the
  ignore rule hides it). The replay's manifest check compares every model artifact's SHA-256 with PR2's manifest
  either way.
- `--dry-run` must show no `INPUTS NOT READY` for the replays (it runs nothing; since 2026-12-20 it takes no lock and
  creates nothing, and prints the lock as free / HELD / absent). It prints "NOT READY" if any other MuJoCo job runs
  (naming each process's project path, "this project" or "OTHER project", and command line) or fewer than 5 GB are
  available.

The queue checks, before every replay (and before the X6/X4/C5/Q4/C5b replay entries), without calling git: the
checkout holds the D41 replay and `src/rubiknetic`; its `.git` file's gitdir is a drive-letter path (Windows git) whose
`HEAD` is detached `2276c247782d8b2cc96298f9b75b7ba79af4352c` (a `/mnt/...` gitdir means WSL git made it: refused, with
this step's instruction); `third_party_cad/robot/generated/xarm7_g2_1305+.xml` is readable through the checkout; and
(added 2026-12-20) the magnet table of (c) is readable in it. Before the GIF jobs it checks the same two paths in the
GIF worktree. `replay_pr2.py`, `replay_pr2_t2.py` and `x_t18_variants.py` refuse without the table too, and
`option_tests/option_test.sh` now copies the tables into its throwaway checkouts (an existing `code_a2` is rebuilt,
because its MANIFEST.txt now records the table's SHA-256). Tests with fakes: `tools/test_after_pilot_queue.py`
(64 tests, 2026-12-20).

## Step 6 (U3). The job queue (the user launches it; then unattended)

**Order after P-212 (added 2026-12-20; decision-log rows P-209..P-212 on main).** Round 3 (PR3: c1 only, seeds
28163-28172) runs **first**, launched from the main tree: `bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh`
(main's `pilot_r3/README.md`). This queue (replays, then the GIF) runs **afterwards**, once
`pilot_r3/logs/PILOT_DONE` exists.
- Do not start the queue while PR3 runs, nor before PR3 is launched, not even with a wait option. PR3's launcher
  refuses while any `after_pilot_queue` process exists, so a waiting queue would block PR3's launch. The queue
  refuses while any libmujoco process exists.
- `FACT` (main's `pilot_r3/run_pilot.sh`, read-only): run.py ends start 1 itself (exit 3, after the first record),
  and the launcher then begins start 2. In that gap no process has libmujoco mapped. The same holds during the
  launcher's pre-flight and its low-memory wait (up to 6 h). `--wait-for-mujoco-free` alone could therefore start a
  replay while PR3 is paused. Check 2 (a process named `run_pilot.sh` / `run.py`) covers the gap only while the
  launcher runs. It does not cover an interrupted PR3 that awaits the user's resume or abandonment (P-188 O-2).
- Guard added (check **1b**): the queue refuses while the main tree's `experiments/E9_scored_g4/pilot_r3/logs/`
  shows a launch (`HEAD_at_launch.txt` or a `start<k>.log`) but no `PILOT_DONE`. With `--wait-min` or
  `--wait-for-mujoco-free`, it waits instead. The check only tests whether files exist; nothing under `pilot_r3/` is
  written, and output folders under it are refused. An empty `logs/` (a launcher that refused in its memory wait)
  does not count as a launch. `--pr3-abandoned` skips 1b only. Use it only after the user has abandoned PR3 without
  `PILOT_DONE`; it is logged in `queue.log`. Tests with fakes: `tools/test_after_pilot_queue.py` 105 (15 new).
- `FACT` (`--dry-run` on this branch, 2026-12-20): `NOT READY`, because of four libmujoco processes of another
  project (`/home/fwdev/projects/polypanda_integ`, `run_v42_cell.py`). There was no PR3 launch yet and the lock was
  free. The inputs of all six jobs were ready.

`tools/after_pilot_queue.sh` (branch `g4-pr2-rca`; first version `deac4a7`) runs, one at a time and in this order: `replay_Q2`, `replay_Q1`,
`replay_Q2c`, `replay_Q1c`, `gif_record`, `gif_frames`. Before **every** job it refuses (exit 2) unless:
`PILOT_DONE` exists; no `run.py` / `run_pilot.sh` / `seq_tour` process is alive; no other MuJoCo job runs, of this
project or any other (arguments naming `replay.py`, `replay_pr2.py`, `make_tour_gif.py`, `dev_compile.py` or `mujoco`,
or `libmujoco` mapped in `/proc/<pid>/maps`); `free -g` shows at least 5 GB available; the job's inputs exist (step
5's checks). It stops on the first failure (exit 1), including any file under `pilot_r2/` newer than the job's start.
It is resumable: jobs with a recorded success are skipped.

**Added 2026-12-20 (tooling, not run for real).**
- The NOT READY / WAIT / REFUSED text names each blocking process: `pid N [project path <cwd>; this project|OTHER
  project] <command line>` (cwd from `/proc/<pid>/cwd`; "this project" when the cwd or command line contains
  `Rubiknetic`). `FACT` (dry run, 2026-12-20, this branch): five libmujoco processes, one of this project
  (`Rubiknetic_wt_g5_perception_kickoff`, `step15a_check.py`) and four of `/home/fwdev/projects/polypanda_integ`
  (`scripts/run_v42_cell.py`), labelled OTHER project.
- `--wait-for-mujoco-free N` (N >= 1 minutes): re-checks every N minutes and never gives up (one WAIT line per poll
  in `queue.log`); for when another project's MuJoCo jobs occupy WSL. `--wait-min N` keeps its meaning (poll every
  60 s, refuse after N minutes). The two exclude each other. Both now also wait for the lock.
- The lock `out/queue/.lock` is shared with the D57 option-A launcher (`run_candidate.sh` on `g4-optionA-dev` holds it
  around each heavy job, read-only). While D57 holds it the queue waits (with either wait option) or refuses. Never
  delete `out/queue/.lock`: D57 refuses when it is absent and shares its inode.

Commands (WSL terminal; the `nohup` lines survive closing the terminal; `queue.log` is the record):

```bash
Q=/mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_queue.sh
C=/mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_option_tests.conf
tail -f /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/queue/queue.log   # in a second terminal
bash $Q --list                                   # done / failed / pending per job

# (1) default: Q2, Q1, Q2c, Q1c, GIF record, GIF frames (about 8 h)
bash $Q --dry-run
nohup bash $Q --wait-for-mujoco-free 10 > /dev/null 2>&1 &

# (2) review order with the prepared diagnostics: Q1, Q2, X6, X4, C5, Q4, C5b, Q2c, Q1c, GIF
#     (X7 is a refusing placeholder and is not enabled; about 13.8-17.5 h, INFERENCE from the per-job times below)
bash $Q --review-order --config $C --enable x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse,c5_s28154_squared,c5_analyse,replay_Q4,q4_analyse,c5b_s28157_squared,c5b_analyse --dry-run
nohup bash $Q --review-order --config $C --enable x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse,c5_s28154_squared,c5_analyse,replay_Q4,q4_analyse,c5b_s28157_squared,c5b_analyse \
     --wait-for-mujoco-free 10 > /dev/null 2>&1 &

# (3) D57 flag-OFF regression (DECISION_TABLE.md section 1 on g4-optionA-dev; about 1.6 h, 1.2-2.4 h).
#     Once, first: the option-A worktree needs the robot model and the magnet table (git-ignored; as step 5)
wsl -d Ubuntu-24.04 --exec ln -s /mnt/c/dev/Rubiknetic/third_party_cad /mnt/c/dev/Rubiknetic_wt_optA/third_party_cad
wsl -d Ubuntu-24.04 --exec cp -a /mnt/c/dev/Rubiknetic/experiments/D8_alignment/results/tables /mnt/c/dev/Rubiknetic_wt_optA/experiments/D8_alignment/results/
#     (the two wsl lines are for PowerShell; in a WSL terminal drop "wsl -d Ubuntu-24.04 --exec")
#     alone:
bash $Q --config $C --only-config --enable d57_flagoff_pr2,d57_flagoff_dev,d57_flagoff_compare --dry-run
nohup bash $Q --config $C --only-config --enable d57_flagoff_pr2,d57_flagoff_dev,d57_flagoff_compare \
     --wait-for-mujoco-free 10 > /dev/null 2>&1 &
#     or after (2) in the same queue run (the D57 entries run after the GIF jobs):
nohup bash $Q --review-order --config $C --enable x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse,c5_s28154_squared,c5_analyse,replay_Q4,q4_analyse,c5b_s28157_squared,c5b_analyse,d57_flagoff_pr2,d57_flagoff_dev,d57_flagoff_compare \
     --wait-for-mujoco-free 10 > /dev/null 2>&1 &
cat /home/fwdev/d57_regress/verdict.json       # PASS / FAIL with reasons (after d57_flagoff_compare)
```

- D57 regression (`tools/d57_flagoff_regress.py`): `d57_flagoff_pr2` (pre-check: PR2 manifest artifacts' sha256 and
  `seq_tour.py` = PR2 blob, then the REF tour on `Rubiknetic_wt_pr2_code`), `d57_flagoff_dev` (pre-check: D57
  `flag_off_identity.py --manifest` PASS, then plain `seq_tour.py` on `Rubiknetic_wt_optA`, branch `g4-optionA-dev`
  required), `d57_flagoff_compare`. Pre-stated pass rule (conf comment): both pre-checks PASS; `cmp_prefix` NEW->REF
  and REF->NEW pass for trace and signals; no `harness_error`; NEW's `tour_29899_c1.json` equals REF's except
  `wall_s`, with no `optA` / `optA_log` key. A FAIL stops the queue (`d57_flagoff_compare.failed`, `verdict.json`
  kept) and refutes the flag-OFF identity: no D57 candidate tour until the cause is found. Outputs stay on the WSL
  disk (`/home/fwdev/d57_regress/`). Machine time from P-194's record (`wall_s` 2812.5 s = 47 min per run).
- Tests with fakes (2026-12-20): `tools/test_after_pilot_queue.py` 90 (105 with check 1b, above),
  `tools/test_d57_flagoff_regress.py` 18.

- Log folder `experiments/D51_pr2_rca/out/queue/`: `queue.log` (command, start/end UTC, exit code, wall seconds, peak
  RSS per job), `<job>.log`, `<job>.time`, `<job>.ok` or `<job>.failed`. The replay audit files
  (`out/<preset>/audit.npz`, about 60-110 MB each) stay out of git; the small logs and `summary.json` /
  `d51_checks.json` may be committed.
- GIF poses and frames go to `~/rubiknetic_tour_gif` (WSL disk, survives a WSL restart; `/tmp` may not).
- A replay that exits 1 has failed V1 (trace or signals not bit-identical, or a module differs): `INFERENCE` from D41
  `replay.py`'s return rule. Such a replay is **void**, not evidence. The queue stops there. The user decides whether
  to look first (`<job>.log`), rerun with `--retry-failed`, or run the remaining jobs by hand (README section 7).
- Ctrl-C or `kill <queue pid>` stops the running job's process tree (exit 3); that job reruns next time.
- Keep the machine awake (no Windows sleep) for the about 8 h. `ASSUMPTION` (not tested here): the `nohup` job keeps
  running after its terminal closes; keeping one WSL terminal open removes the question.

**The review's suggested order (`PROPOSAL`, added 2026-12-20; the user chooses).** The independent review and the
revised brief (§1.3) suggest Q1 → Q2 → X6 → X4 → X7 → Q2c/Q1c → X5: Q1 first (validity and the starting state of the
new variants), then Q2, then the counterfactual variants, the contrasts last. `--review-order` runs that order; the
default order above is unchanged. X6 and X4 are prepared (`x_t18_variants.py`, NOT RUN) as disabled entries of
`tools/after_pilot_option_tests.conf`; X7 has a placeholder entry that refuses (not prepared); X5 is not prepared.
C5 (the cheapest MuJoCo test of cause 5, the X4 edit on s28154 t4; about 30-45 min; `OPTION_DESIGNS.md` Revision 1)
has the entries `c5_s28154_squared`, `c5_analyse` and runs after X4 when enabled. Added 2026-12-20 after PR2 ended
(`docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md` §8; `OPTION_TESTS_READY.md` §9): **Q4** (replay of s28157 t8, the third
core-rotation excess; about 53-79 min; entries `replay_Q4`, `q4_analyse`) and **C5b** (the X4 edit on s28157 t8, a
diagnostic-only state edit; about 55-80 min; entries `c5b_s28157_squared`, `c5b_analyse`), run after C5 and before X7
when enabled.

```bash
C=/mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_option_tests.conf
bash $Q --review-order --config $C --enable x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse --dry-run
nohup bash $Q --review-order --config $C --enable x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse \
     --wait-min 30 > /dev/null 2>&1 &
```

- Order then: `replay_Q1`, `replay_Q2`, `x6_t18_perturb`, `x6_analyse`, `x4_t18_squared`, `x4_analyse`, `replay_Q2c`,
  `replay_Q1c`, `gif_record`, `gif_frames`. Added machine time (`INFERENCE`): X6 and X4 each replay s28151 to TA_t18
  once (about 1.8-2.7 h) and fork their variants there (a few minutes each), so about +3.7-5.5 h; the queue then
  totals about 11.5-14 h.
- With Q4 and C5b as well (checked with `--list`, 2026-12-20): `replay_Q1`, `replay_Q2`, `x6_t18_perturb`,
  `x6_analyse`, `x4_t18_squared`, `x4_analyse`, `replay_Q4`, `q4_analyse`, `c5b_s28157_squared`, `c5b_analyse`,
  `replay_Q2c`, `replay_Q1c`, `gif_record`, `gif_frames`; about +1.8-2.7 h, so about 13.3-16.7 h in all:

```bash
bash $Q --review-order --config $C --enable x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse,replay_Q4,q4_analyse,c5b_s28157_squared,c5b_analyse --dry-run
nohup bash $Q --review-order --config $C --enable x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse,replay_Q4,q4_analyse,c5b_s28157_squared,c5b_analyse \
     --wait-min 30 > /dev/null 2>&1 &
```

- **X4 is a diagnostic-only state edit** (the cube squared in A's grip by hand) and X6 a 1e-9 m perturbation of the
  same kind. Both must be disclosed wherever quoted, and neither may enter any scored path (CLAUDE.md, physics
  constraints). The script refuses to be imported, writes only under `out/X4/`, `out/X6/`, `out/C5/` and `out/C5b/`,
  and marks every output `DIAGNOSTIC_STATE_EDIT`. Pre-stated outcomes: the script's docstring and
  `OPTION_TESTS_READY.md` §8 (C5b: §9). C5 and C5b are the same kind of edit.

## Step 7. Replay checks (A; no MuJoCo)

After the four replays have `.ok` (it may run while `gif_record` runs; it imports numpy only):

```bash
P=/home/fwdev/.venvs/rubiknetic/bin/python
cd /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca || exit 1
OMP_NUM_THREADS=1 $P -B analyse_replay.py Q2 Q2c Q1 Q1c          # writes out/<tag>/d51_checks.json and out/P2a.json
```

The pre-stated checks V1, V2, P2b, P2c, P1a, P1b, P1c are in README section 7 and in the docstring of
`analyse_replay.py`. V1 failing voids that replay. Name only replays that ran: a tag without `out/<tag>/summary.json`
stops the script with FileNotFoundError. Q4 (if `replay_Q4` ran): the queue's `q4_analyse` already runs
`analyse_replay.py Q4` (V1, V2, P4a, P4b; `out/Q4/d51_checks.json`).

If X6/X4/C5/C5b ran (queue entries `x6_analyse`, `x4_analyse`, `c5_analyse`, `c5b_analyse`, or by hand:
`$P -B x_t18_variants.py analyse --variant x6`, then `--variant x4`, `--variant c5`, `--variant c5b`):
`out/X6/x6_checks.json`, `out/X4/x4_checks.json`, `out/C5/c5_checks.json`, `out/C5b/c5b_checks.json`, each with its
validity (V1p prefix, V1c control, the edit checks E1-E3) and the pre-stated outcome. Quote X4, X6, C5 and C5b only
with the `DIAGNOSTIC_STATE_EDIT` disclosure.

## Step 8. GIF encode (A); publishing (U)

```bash
cd /mnt/c/dev/Rubiknetic_wt_g4_tour_gif || exit 1
~/.venvs/drake/bin/python -B experiments/D50_tour_gif/make_tour_gif.py encode --out ~/rubiknetic_tour_gif
```

`FACT` (`make_tour_gif.py` at `e67d2a6`, merged into this branch 2026-12-20; the queue runs it from the
`Rubiknetic_wt_g4_tour_gif` worktree, which is at `e67d2a6`). The tour is **PR2 s28158, c1 hold** (P-208 c1 scope),
the passing PR2 c1 tour with the most handoffs and carries: moves R' L D2 L' U R', 30 operations (18 handoffs, 6
carries, 6 turns). `record` refuses any plan other than the committed `pilot_r2/seq_528158.json`; its SHA-256 must
equal the PR2 record's. Refused seeds: 28161-28199, which are unrun compile draws and fresh seeds and include the
round-3 seeds 28163-28172. Until 2026-12-19 the tour was the D10 development seed 28146. The re-run writes nothing
under `pilot_r2/` and is not a PR2 record. It runs after PR3 (P-212, step 6).
`encode` writes the GIFs to `docs/media/` of that worktree only if the re-run passed: state matches, no safe stop, and
moves equal to the PR2 record's. Otherwise they go to the git-ignored `test_gifs/`. Timing (`INFERENCE`, D50 README,
from the PR2 record of s28158: 598.2 s simulated, 12473 s wall at RTF 0.048 under load): `gif_record` about 2.5-3.5
h, then `gif_frames` and `encode` take minutes. The full s28158 tour has not been rendered. Putting a GIF in the
README (`README_SNIPPET.md`) and merging `g4-tour-gif` are the user's decisions (merge approval 2 in `post_pr2.sh`;
D50 "publish only if the re-run passes").

## Step 9. Fill the scope brief (A)

Status 2026-12-20: step 4b has filled every `⟦FILL⟧` slot of the draft into `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md`
(filled 2026-12-20T16:26:07Z, commit `baeb035`; the replay rows read "not run"), and
`docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md` (`0c7ade5`) lists what tours 7-10 changed, which page-1 statements are outdated,
the moved option numbers and the X9 record times (its §2.4). Neither the draft nor the filled brief is edited. What is
left for this step:

| Item | Source |
|---|---|
| §1.3 rows Q1, Q1c, Q2, Q2c | after step 7: `fill_brief.py ... --replay-dir experiments/D51_pr2_rca/out --out docs/G4_SCOPE_DECISION_BRIEF_FILLED_REPLAYS.md` (step 4b; it reads only these four tags; void replays stated as void) |
| Q4, X6, X4, C5, C5b (if run) | by hand from `out/Q4/d51_checks.json` and `out/<X6,X4,C5,C5b>/*_checks.json`; the state-edit variants with the `DIAGNOSTIC_STATE_EDIT` disclosure |
| X9 disclosure | the addendum's §2.4 (file times against the T1-T4 / T5-T7 commits) |
| §5, the recommendation | written only after the items above; labelled `PROPOSAL`; by the coordinator, for the user |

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
