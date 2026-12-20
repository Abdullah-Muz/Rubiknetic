# G4 after PR2: ordered checklist and decision-brief template (2026-12-19)

**Status: `PROPOSAL` (procedure and template), not a decision. All result fields are blank on purpose.** Written on
branch `g4-postpilot-prep` while the round-2 pilot PR2 (10 tours, seeds 28151-28160, label `PR2`, launched from the
main tree at `2276c24`) was still running. Nothing under `experiments/E9_scored_g4/pilot_r2/run/` or `logs/` was read
for it (P-200 fixed the pass rule before any PR2 result is read). It orders what `docs/DECISION_LOG.md` P-185 to P-200
already decide and lists what still needs the user. Labels as `CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`,
`PROPOSAL`. **U** = user, **A** = assistant.

Sources: `docs/G4_POST_PILOT_RUNBOOK.md` (branch `g4-launcher-fix`, run_logged commands), `experiments/D36_pilot_report/
PR2_RUNBOOK.md` (branch `g4-pr2-report`), `experiments/E9_scored_g4/POST_PR2_MERGE_PLAN.md` (this branch),
`docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md` and `experiments/E9_scored_g4/REV3_SELF_REVIEW_2026-12-18.md` (branch
`g4-freeze-prep`), `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` §9.2.

Conventions: WSL Ubuntu-24.04, `cd /mnt/c/dev/Rubiknetic`, `P=~/.venvs/rubiknetic/bin/python`,
`export OMP_NUM_THREADS=1`. **One MuJoCo job at a time** (P-196; runbook Conventions). Long runs in the foreground of
U's own terminal (P-186 (5)), logged through `run_logged` (`. tools/run_logged.sh`), never `CMD | tee` (it hung after
`os._exit` on 2026-12-19).

---

## Part A. Ordered checklist from `start2 exit` to a user decision

### A1. Verify the run has ended (A; read-only; ~5 min)

```bash
ps -eo pid,ppid,etime,args | grep -E 'E9_scored_g4/run.py|run_pilot.sh|multiprocessing.spawn|resource_tracker' | grep -v grep
ls experiments/E9_scored_g4/pilot_r2/logs/           # expect HEAD_at_launch.txt start1.log start2.log PILOT_DONE
tail -n 3 experiments/E9_scored_g4/pilot_r2/logs/start1.log experiments/E9_scored_g4/pilot_r2/logs/start2.log
wc -l experiments/E9_scored_g4/pilot_r2/run/results/STARTS.txt experiments/E9_scored_g4/pilot_r2/run/results/LEDGER.txt
$P -B experiments/D36_pilot_report/pr2_progress.py   # after step A2 (the tool is on g4-pr2-report)
```

| Check | Expected (`FACT`: `run_pilot.sh`, P-196) | Observed |
|---|---|---|
| runner / launcher / spawn worker / resource_tracker processes of PR2 | none | |
| `logs/PILOT_DONE` | present (written whatever start 2's exit code) | |
| last line of `start1.log` | `start1 exit 3` (deliberate stop after record 1) | |
| last line of `start2.log` | `start2 exit 0` (2 refused, 3 interrupted) | |
| STARTS lines / LEDGER lines | 2 / 10 | |

- If processes remain after the runner ended (the 2026-12-19 hang pattern: the PR2 launcher predates the fix): they
  belong to the ended run; list them in the notes and stop them (`kill <pid>`); the launcher then writes its exit line.
- `PILOT_DONE` alone closes nothing (P-188 O-2). No `PILOT_DONE`: the launcher was stopped; go to A3 under another
  report name and then the INCOMPLETE branch of A4.
- Tracked changes: `git --no-optional-locks status --short --untracked-files=no` must print nothing (`tools/post_pr2.sh
  verify` runs it, times it and says "tracked changes: none"). `FACT` (freeze rehearsal 2026-12-19, W1): in WSL over
  `/mnt/c`, with an index written by Windows git, this one command took ~350 s, so A1 is ~5 min **plus** up to ~6 min
  for it; once PR2 has ended, one `git update-index -q --refresh` in WSL (writes `.git/index` only) makes later calls
  take seconds.

### A2. Merge the report tools first (U approves the merge set; A merges and commits) (~10 min)

P-200 (4): `g4-pr2-report` is merged only after PR2 ends; on merge its three test files join `EXTRA_REST`.
Commands, the exact `EXTRA_REST` diff and the reason for this order: `POST_PR2_MERGE_PLAN.md` sections 4 and 9.6
(9.6 supersedes section 7).

```bash
cd /c/dev/Rubiknetic && git merge --no-ff g4-launcher-fix && git merge --no-ff g4-pr2-report   # Git Bash
# then the EXTRA_REST commit from the committed patch (tools/freeze_groups.py + tests/test_freeze_groups.py):
git show g4-postpilot-prep:experiments/E9_scored_g4/patches/p200_4_extra_rest.patch | git apply --check
git show g4-postpilot-prep:experiments/E9_scored_g4/patches/p200_4_extra_rest.patch | git apply --index
git commit -m "P-200 (4): EXTRA_REST adds the PR2 report, PR2 progress and fill_rev3 tests"
git merge --no-ff g7-repro-guide     # the independent re-judge tools for A3b (no frozen path; merge plan 9.8)
# and in WSL:
$P -B tools/freeze_groups.py list > /tmp/fg.json; echo "list exit $?"     # 0 expected
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE tests/test_freeze_groups.py \
    experiments/D36_pilot_report/test_report.py experiments/D36_pilot_report/test_pr2_report.py \
    experiments/D36_pilot_report/test_pr2_progress.py experiments/E9_scored_g4/test_fill_rev3_pilot.py
```

Do **not** merge `g4-freeze-prep` (7 G4 frozen files) before A4 says COMPLETE: a manual resume would compare frozen
files with the launch commit.

### A3. D36 PR2 report (A; ~5 min; reads records, builds no simulation)

```bash
OMP_NUM_THREADS=1 $P -B experiments/D36_pilot_report/report.py experiments/E9_scored_g4/pilot_r2/run/results \
    --logs experiments/E9_scored_g4/pilot_r2/logs --trials experiments/E9_scored_g4/pilot_r2/trials.json \
    --name pr2_pilot_final
$P -B tools/post_pilot_check.py experiments/E9_scored_g4/pilot_r2 --report experiments/D36_pilot_report/results/pr2_pilot_final.json
```

Refuses an existing name (use `pr2_pilot_final_2`; never delete a report). Check the printout for
`sections with errors:`; an error in section a, b or h makes A4 undecidable until fixed (fix the tool, new name).

### A3b. Independent re-judge of the PR2 records (A; read-only; ~1 min; needs `g7-repro-guide`, merged in A2)

`tools/post_pr2.sh` step `rejudge` (merge plan 9.8). By hand, the same commands:

```bash
D=experiments/D36_pilot_report/results; R=experiments/E9_scored_g4/pilot_r2/run/results
$P -B tools/g4_criteria_dump.py --results $R > /tmp/pr2_crit.json          # criteria.py per tour, its own process
$P -B tools/verify_g4.py --results $R --trials experiments/E9_scored_g4/pilot_r2/trials.json \
    --compare /tmp/pr2_crit.json --skip-git-check --full                     # independent; write guard; no MuJoCo
```

`tools/verify_g4.py` re-implements the G4 criteria from the pre-registration text and shares no judging code with
`criteria.py` (`FACT`, its docstring; it imports only `verify_g1.py`'s read-only helpers and `rubiknetic.cube_logic`).
`post_pr2.sh` keeps the output as `$D/pr2_pilot_final_criteria_dump.json`, `_rejudge.txt` and `_rejudge.json` (new
files only) and compares per tour: verify_g4 vs criteria.py (pass, reason, first failing criterion, criterion-id set)
and criteria.py vs the D36 report's `per_trial[*].pass_`.

| Check | Expected | Observed |
|---|---|---|
| `g4_criteria_dump.py` exit | 0 | |
| `verify_g4.py` exit | 0 (1: an INVALID cause or a disagreement; 2: an input missing) | |
| `comparison with ... (criteria.py, separate process)` | `10 of 10 tours agree` | |
| `run-level checks` | `OK` | |
| `no-write check of .../pilot_r2/run/results` | `OK, nothing changed` | |
| criteria.py pass = D36 report `pass_`, every tour | yes | |
| `_rejudge.json` `status` | `AGREE` | |

- **Any other result is a STOP** (`post_pr2.sh` exit 10, `STOP [rejudge]`): A reports the disagreeing tours and
  criteria from `_rejudge.txt`; A does not decide which judge is right and the P-200 (1) reading (A4, from criteria.py
  via the D36 report) is not adjusted. U decides: fix a tool and re-report under a new name, or go on to A4 with the
  disagreement stated in B0 and in the PR2 DECISION_LOG row. `--from p200` continues.
- `--skip-git-check` because the PR2 records are uncommitted until A7. Not re-implemented by verify_g4 (printed):
  the P4 carry-loss per-sample decisions, the I1 witness decision, the reported-only carry values; on those points
  criteria.py judges alone.
- `g7-repro-guide` not merged: `post_pr2.sh` refuses (exit 2) and names it. Going on without A3b (`--from p200`) is
  U's decision; B0 then says "not run".

**Expected report-only lines (not problems; they do not set verify_g4's exit code in a smoke run).** `post_pr2.sh`
copies them into `_rejudge.json` `report_only`. Fill the Observed column; do not report them as findings.

| Line in verify_g4's output | Where it comes from (`FACT` unless labelled) | Expected for PR2 | Observed |
|---|---|---|---|
| `frozen-path list: manifest frozen_paths (52) differ from experiments/E9_scored_g4/run.py FROZEN_PATHS (82) read as text (smoke run: reported only)` | D10 only: its manifest was written at `e3fa63b` (52 entries); `run.py` has 82 since the P-193..P-199 work (verify_g4 on D10, REPRODUCE.md 0.3; the real-tool test of `tools/test_post_pr2.py`) | **no such line**: PR2's manifest comes from `run.py` at `2276c24`, whose `FROZEN_PATHS` block is identical to `main`'s and `g4-freeze-prep`'s (82 entries; checked 2026-12-19). A line here means `run.py`'s list changed after the launch: still report-only in a smoke run, but name it in B0 | |
| `artifacts: 12 of 47 hashed and compared; 35 absent here (not hashed)` and `note: 35 of 47 manifest artifacts absent here (git-ignored inputs; not hashed)` | D10 in a worktree or clone: the 35 absent artifacts are git-ignored (generated robot MJCF and gripper calibration 2, meshes 32, magnet near-field table 1); the 12 present are tracked (6 compiled plans, 6 `d8_1b_checks*.json`) (`run.py` `artifacts()`; `git ls-files` over the D10 manifest keys, 2026-12-19). Absent files are listed, never hashed and never a failure without `--require-artifacts` | in the **main tree** `INFERENCE`: all present (PR2 ran there), so `N of N hashed and compared; 0 absent` (N = PR2's manifest count, ~51 with 10 plans: not read before PR2 ends). Absent ones (a re-run in a clone): the same report-only note. A present artifact whose SHA-256 differs is **not** report-only: verify_g4 prints `INVALID: artifact SHA-256 differs from the manifest` and A3b stops | |
| `note: start 2 ran at HEAD <x>, not the manifest commit <y>` | a resume after `main` moved (D10 had it: `44f2bd0` vs `e3fa63b`); a smoke run's note | possible (start 2 began after start 1's deliberate stop); report-only | |
| `git checks (...): SKIPPED (--skip-git-check)` | `post_pr2.sh` passes `--skip-git-check` (records uncommitted until A7) | always | |
| `not re-implemented: P4 carry-loss ..., I1 witness ..., carry displacement / RCA trigger ...` | verify_g4's stated limits | always | |

### A4. Apply the P-200 (1) pass rule (A reads, U confirms) — exact field checks

```bash
$P - <<'EOF'
import json
r = json.load(open("experiments/D36_pilot_report/results/pr2_pilot_final.json"))
a, h, c = r["a_verdict_criteria"], r["h_round2"], r["c_resources"]
rows = [x for x in a["per_trial"] if isinstance(x, dict)]
cnt = h["counting"]["all"]
print("1 run_state            ", r["status"]["run_state"]["state"])                      # must be COMPLETE
print("2 smoke verdict status ", (a.get("verdict") or {}).get("status"))                 # must be PASS
print("3 per-trial pass_      ", [(x["id"], x.get("pass_")) for x in rows])              # every one True
print("4 counting.all         ", cnt["n_tours"], cnt["n_pass"], cnt["n_fail"], cnt["n_not_evaluated"])  # 10 10 0 0
print("5 kill_resume_check    ", h["kill_resume_check"]["overall"],
      [(k["check"], k["state"]) for k in h["kill_resume_check"]["checks"] if k["state"] != "PASS"])   # PASS
print("6 D8 gate              ", a["d8_judged_summary"]["gate"])                          # must be PASS
print("7 RCA-trigger carries  ", r["e_carry_slip"]["summary"]["n_rca_required"])         # finding only
print("8 core 28151-28160     ", h["counting"].get("core"))                              # reported alongside
print("9 peak RSS MB / MEM a  ", c["peak_rss_mb_max"], c["memory_rule_candidates_gb"]["a"])
print("10 section errors      ", [k for k, v in r.items() if isinstance(v, dict) and "error" in v])
EOF
```

| # | Field | PASS condition (P-200 (1); P-199 (1)) | Observed |
|---|---|---|---|
| 1 | `status.run_state.state` | `COMPLETE` (every trial has a record and a ledger line; P-188 O-2) | |
| 2 | `a_verdict_criteria.verdict.status` | `PASS` (UNSCORED smoke verdict; zero tolerance) | |
| 3 | `a_verdict_criteria.per_trial[*].pass_` | `true` for every trial that ran | |
| 4 | `h_round2.counting.all` | `n_pass` = `n_tours` = 10, `n_fail` 0, `n_not_evaluated` 0 (no top-up seed in `trials.json`) | |
| 5 | `h_round2.kill_resume_check.overall` | `PASS` (a `FAIL` fails PR2) | |
| 6 | `a_verdict_criteria.d8_judged_summary.gate` | `PASS` (`FAIL` or `NOT_CHECKABLE` fails PR2) | |
| 7 | `e_carry_slip.summary.n_rca_required` | any value; > 0 is a finding needing a trace RCA before any G4 claim, **not** a PR2 failure (P-187 N-R3-2 A). Unreadable (section e error, e.g. robot MJCF absent): the reading of rows 1-6 stands but the finding is unknown; `post_pr2.sh` says `FINDING UNKNOWN: row 7` and asks for a re-report under a new name before U confirms (W3) | |
| 8 | `h_round2.counting.core` | reported alongside (P-199 (1)); identical to `all` here | |

- **PR2 PASSES** only if rows 1-6 all hold. **PR2 FAILS** if row 1 is `COMPLETE` and any of rows 2-6 fails.
- `INCOMPLETE` (row 1): PR2 is neither passed nor failed yet; U chooses a manual resume (the `run.py smoke` command of
  `run_pilot.sh` through `run_logged`, `PR2_RUNBOOK.md` step 3, only while no frozen path differs from `2276c24`) or
  abandonment (P-188 O-2). `ASSUMPTION`: an abandoned PR2 counts as a failed round 2 for P-199 (2); not decided.
- **Not covered by the rule (go to U, do not choose):** row 2 `INVALID`/`RERUN_REQUIRED` with all tours passing (an
  integrity problem); D8 gate `NO_HANDOFF`/`NO_RECORDS`; a section error in a, b or h.
- Every failing tour and check is reported with its cause (P-200 (1)); the D10 side-by-side table is in section h.

### A5. Memory threshold (P-200 (2)) (A; mechanical)

`min_free_mem_gb` = max(2.0, 1.5 P) rounded up to a multiple of 0.5 GB, P = `c_resources.peak_rss_mb_max` / 1024
(D36 `memory_rule`: max(2.0, ceil(1.5 P / 0.5) x 0.5)) = `c_resources.memory_rule_candidates_gb.a`.
`INFERENCE`: the value exceeds 2.0 only if a PR2 tour peaked above 1.333 GiB (1365 MB).

| P (GiB) | value `a` (GB) | `scored_list.SKELETON_CONFIG["min_free_mem_gb"]` today | change needed? |
|---|---|---|---|
| | | 2.0 (after `g4-freeze-prep`; None on `main`) | |

If `a` > 2.0: `SKELETON_CONFIG` and the `fault_smoke_d3/make_trials.py` config change (scoring/runner config, not a
controller path), recorded in the PR2 DECISION_LOG row. Either way, the `g4-freeze-prep` comment "re-derivation open
(P-199)" is replaced by "P-200 (2)".

### A6. Selfcheck record (P-200 (3)) (A; mechanical)

Record = the lowest-seed PR2 trial with a ledger line (`LEDGER.txt`; expected `PR2/s28151` if ledgered). At the freeze
run it without code changes through the pass-through inputs of `tools/freeze_tests.sh`:
`G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r2/run/results G4_SELFCHECK_KEY=PR2/s<seed> bash tools/freeze_tests.sh`
(real simulation, ~3 h, at the freeze only; `tools/post_pr2.sh` prints the key derived here in its `freeze` STOP).
**Order at the freeze (freeze rehearsal 2026-12-19, F2):** `freeze_tests.sh --dry-run` (must exit 0), then
`freeze_tests.sh`, and only after them the kept `verdict.py --mode smoke` re-judge of the PR2 records (it writes
`pilot_r2/run/verdict_runs/`, which the freeze REST test `test_live_pr2_partial_read_only` refuses; `post_pr2.sh`
refuses the freeze step if that folder already exists). `PROPOSAL`: also change the defaults in `tools/freeze_groups.py`
(`SELFCHECK_DEFAULT_RESULTS`, key default) and the `freeze_tests.sh` comment, which are not frozen; leave
`tests/test_g4_selfcheck.py` (a G4 frozen file) unchanged.

| Ledgered PR2 keys (sorted) | Selfcheck key |
|---|---|
| | |

### A7. Commit records, logs and report (A after U confirms; as D10's `e522e44`)

`PR2_RUNBOOK.md` step 6 (explicit `git add` list; logs force-added; `_interrupted/` only if present; with the report,
the files `tools/post_pr2.sh` writes: `experiments/D36_pilot_report/results/pr2_pilot_final_criteria_dump.json`,
`..._rejudge.txt`, `..._rejudge.json` (A3b), `..._p200_check.json` (A4) and `..._mem_threshold.json` (A5)). One commit,
"UNSCORED smoke", counts from A4, no verdict wording beyond the report. Then the PR2 DECISION_LOG row (U approves the
wording; P-193 (e): every pilot reported): outcome by A4, MEM value (A5), selfcheck key (A6), RCA items, the launcher
hang (2 h 20 min after start 1) as a disclosed operational event.

### A8. Fill the rev-3 candidate (A; refuses unless COMPLETE)

```bash
$P -B experiments/E9_scored_g4/fill_rev3_pilot.py experiments/D36_pilot_report/results/pr2_pilot_final.json \
    --out experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr2_pilot_final_filled.md \
    --list-json experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr2_pilot_final_filled.json
```

(File names `PREREG_REV3_CANDIDATE_<report name>_filled.*`, as `tools/post_pr2.sh` writes them; changed 2026-12-19
from `..._pr2_filled.*`, freeze rehearsal W8.) Writes a new file only; `FILL` markers by hand (`PR2_RUNBOOK.md` step 5). Applying it is U's decision. On the FAIL
branch it still runs (the PILOT values describe the pilot of record whatever the outcome; `INFERENCE`).

### A9. Remaining merges (U approves; after A4 COMPLETE or abandonment)

`POST_PR2_MERGE_PLAN.md` section 9.6, steps 3-6: `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif`,
`g4-postpilot-prep` (`g7-repro-guide` moved to A2 for A3b, merge plan 9.8). **Not in A9:** `g6-offline-tools` and `g5-perception-kickoff` are merged only
after the G4 freeze (P-201 (3); merge plan 9.5 R2-2, R2-3: they change the G4 freeze test grouping), each after asking
its worker. Rehearsed 2026-12-19: no conflict, no controller path changed, guarded pure-Python tests pass. D-3 uses
option B (P-201 (1); merge plan finding 2: `run_smoke.sh` then checks controller paths only, so it runs after
`g4-freeze-prep`). Then the zero-diff check: `git diff --name-only 2276c24 HEAD -- <controller paths>` empty.

### A10. Machine jobs after PR2: order (one MuJoCo job at a time)

| Job | Authorised? | Duration (`INFERENCE` from the cited README) | Depends on PR2 outcome? | `PROPOSAL` order |
|---|---|---|---|---|
| D-3 fault smoke: compile then 5 tours (`fault_smoke_d3/compile_plans.sh`, `run_smoke.sh`) | yes, P-188 D-3 a; after PR2 by P-199 (3) | ~0.4 h + 5-8 h | yes: on FAIL it waits for U's scope decision (O-8 (8) a) | 1st (critical path; finds fault-path bugs before the freeze) |
| D45 stage 0 (prefix check, 10 A/D + 10 C0 trials, `inject.py`) | **no**: DESIGN §9 items 1-3, 6 need U | ~5.5 h quiet, ~13 h loaded, + prefix check | P-198: before the freeze; meaningful mainly on PASS | 2nd, if approved |
| D50 tour GIF (`make_tour_gif.py record` / `frames` / `encode`; D10 seed s28146) | prepared on `g4-tour-gif` (UNSCORED media; no new seed) | ~2.5-3 h + 15-25 min + minutes | no | 3rd (cosmetic); or 1st on the FAIL branch while U decides |

Commands: D-3 `docs/G4_POST_PILOT_RUNBOOK.md` step 9 (launchers); D45 `experiments/D45_drop_injection/README.md`
"Stage 0 command lines"; D50 `experiments/D50_tour_gif/make_tour_gif.py` docstring
(`MUJOCO_GL=egl $P -B experiments/D50_tour_gif/make_tour_gif.py record`, then `frames`, then
`~/.venvs/drake/bin/python -B ... encode`). Check `free -g` and that no other MuJoCo job runs before each.

### A11. Decision brief to U (A writes from Part B; U decides)

---

## Part B. Decision-brief skeleton (fill after A4; results blank here)

### B0. Header

- PR2 report: `experiments/D36_pilot_report/results/pr2_pilot_final.{md,json}` at commit ______
- Run state: ______ · smoke verdict: ______ · tours passed: __ / 10 · kill-and-resume: ______ · D8: ______
- RCA-trigger carries: ______ · peak RSS: ______ MB · MEM value: ______ GB · selfcheck key: ______
- Stop reasons (per tour): ______ · C2c re-checks / fail-safes / watch entries: ______ · D42 carry rule fires: ______
- **Independent re-judge agrees (A3b, `tools/verify_g4.py` vs criteria.py and the D36 report): yes / no / not run**
  (circle one; `_rejudge.json` `status` AGREE = yes) · tours agreeing: __ / 10 · disagreeing tours and criteria: ______
- **P-200 (1) outcome: PASS / FAIL / INCOMPLETE** (circle one; A4 rows)

### B1. If PR2 PASSES (P-199 (2): only scoring, report and documentation changes may follow without a new pilot)

Consequences (`FACT` from the decisions): PR2 is the pilot of record; the zero-diff base is `2276c24` (P-193 (d));
any controller-path change from here on voids it and no third round exists (P-193 (e)). Next steps: A9 merges, D-3
(A10), D45 stage 0 if approved, scored list compile (runbook step 10), revision 3 applied (step 11), review rounds
(step 12), freeze (step 13: freeze tests first, the kept re-judge after them, F2), scored launch (step 14).

Pending user decisions (recommendation slots; the recommendations already written are cited):

| # | Decision | Source | Recommendation | U's answer |
|---|---|---|---|---|
| 1 | Approve the merge set and order (A2, A9) | merge plan §9.6 | merge as rehearsed | |
| 2 | `run_smoke.sh` frozen-path check: controller paths only (a) / D-3 before `g4-freeze-prep` (b) / override (c) | merge plan §6 finding 2 | **decided by P-201 (1)**: option B = (a), 41-entry controller list | |
| 3 | O-1 A7d watch rule: V0 as coded (A) or C2c re-check (B, controller change: voids PR2) | open items O-1 | A | |
| 4 | O-2 C2c release-end fail-safe: confirm as coded (A) or remove (B, voids PR2) | O-2 | A | |
| 5 | O-3 scored `online_rules["A7d_c2c"]` required (A) or not (B) | O-3 | A | |
| 6 | O-4 independent continuity gate for scored plans: freeze step (A), + start-time rule (B), compiler only (C) | O-4 | A | |
| 7 | O-5 compute-cap accounting: D10 + scored only (A), every G4 run (B), wall-clock limit (C) | O-5 | A | |
| 8 | O-6 selfcheck record | O-6 | **decided by P-200 (3)**; confirm A6's key only | |
| 9 | O-7 scored `min_free_mem_gb` | O-7 | **decided by P-200 (2)**; record A5's value | |
| 10 | O-8 D-3 details (1)-(8) | O-8 | (1)a (2)a (3)a (4)a (5)b if O-9 A, else a (6)a (7)a (8)a | |
| 11 | O-9 scope of P-199 (2) for runner/tool code: clarify (A) or literal (B) | O-9 | A | |
| 12 | F1 list every `FROZEN_PATHS` commit `2276c24..FREEZE` in §0.12 with its row and P(PASS) effect | self-review F1 | adopt | |
| 13 | F2 a stopped INCOMPLETE scored run (no failed record) is NOT PASSED, final (or: never reported with a pass rate) | self-review F2 | first option (then a verdict.py change) | |
| 14 | F3 verdict of record = first run after the stop with no pending input; list every `verdict_runs/` file | self-review F3 | adopt | |
| 15 | D45 stage 0: machine time, `inject.py` wrapper, ground truth (DESIGN §9 items 1-3, 6), and what a missed/late injected drop changes (P-198 states no consequence) | D45 README; cand. §9.2 | **items 1, 2, 6, 7 approved by P-201 (2)** (3-5 not); open: what a missed/late injected drop changes | |
| 16 | D50 GIF: run now (A10 order) and publish to `docs/media/` only if the re-run passes | D50 README | ______ | |
| 17 | G5/G6 merges before or after the G4 freeze (their `tests/` files join the G4 freeze REST group) | merge plan §6 finding 3 | **decided by P-201 (3)**: after the G4 freeze | |
| 18 | Privacy: Windows user-name redaction branch `privacy-username-redaction` (`d9c8e4b`, 17 tracked files, also edits `docs/DECISION_LOG.md`; local-only by U's choice): merge, keep local, or drop | `docs/PRIVACY_REDACTION_PLAN.md` on that branch | ______ | |
| 19 | Paper venue and the repository/anonymity question (`paper-draft3`, local-only) | `docs/paper/REVIEW_DRAFT3.md` §3 on `paper-draft3` | ______ | |
| 20 | PR2 DECISION_LOG row wording (A7) | P-193 (e) | ______ | |
| 21 | P-202 (2) reason mapping at the freeze: stopped clean tours name their cause (RM-1 condition met on D10: no pass/fail change, OTHER → ROBOT_COLLISION / HANDOFF_FAILURE ×3); RM-2 within-section text order; RM-3 `verify_g4.py` companion in the same change; RM-4 note to G6 (16 `OTHER` pins) | `docs/G4_REASON_MAPPING_PROPOSAL.md` | adopt A+B+C together | |

### B2. If PR2 FAILS (P-199 (2): no third round; RCA; next step is U's scope decision)

Consequences (`FACT`): PR2 is reported as found (P-193 (e), P-200 (1): every failing tour and check with its cause);
no third pilot round follows automatically; D-3 waits for the scope decision (O-8 (8) a, recommended); D10 and PR2
seeds are development data for any later work (P-193 (b), `INFERENCE` for PR2).

| # | Decision | Source | Recommendation | U's answer |
|---|---|---|---|---|
| 1 | Approve the RCA scope (read-only analyses of PR2 records and traces; which replays, if any, with machine time) | P-199 (2) | ______ | |
| 2 | Scope decision after the RCA: stop G4 here with a negative result / new revision with a controller change and the user's own exception to P-193 (e) / re-scope G4 | P-199 (2); P-193 (e); P-188 D-6 a (by analogy) | ______ (after the RCA) | |
| 3 | Merge set (A2 is needed anyway; A9 merges are independent of PR2's outcome) | merge plan §9.6 | merge as rehearsed | |
| 4 | O-1..O-9 and F1-F3: still needed only if G4 continues; defer or decide now | open items; self-review | defer until #2 | |
| 5 | D45 stage 0, D50 GIF, G5/G6 merges, privacy branch, paper venue (B1 #15-#19) | as B1 | ______ | |
| 6 | Paper: how the PR2 failure enters the draft (negative result section beside D10) | paper-draft3 | ______ | |
| 7 | PR2 DECISION_LOG row wording | P-193 (e) | ______ | |

### B3. If INCOMPLETE

| # | Decision | Source | Recommendation | U's answer |
|---|---|---|---|---|
| 1 | Manual resume (A4) or abandonment | P-188 O-2 | ______ | |
| 2 | If abandoned: treat as a failed round 2 for P-199 (2)? (not decided anywhere) | `ASSUMPTION` in A4 | ______ | |

---

## Part C. Things that look like blockers (found 2026-12-19; details in `POST_PR2_MERGE_PLAN.md` §6)

1. `fault_smoke_d3/run_smoke.sh` refuses D-3 once `g4-freeze-prep` is merged (any of the 82 frozen paths differs from
   `2276c24`); needs B1 #2 before D-3.
2. The `test_d45_inject.py` freeze-run failure after merging frozen-path work is fixed on `g4-d45-inject` (`0e96cd7`).
3. `tools/test_run_logged.py` and `tools/test_post_pilot_check.py` are outside every freeze group: run them by hand.
4. The PR2 launcher is the pre-fix version: if start 2 ended by an interruption, the terminal may hang on `tee` until
   the leftover spawn worker is stopped (A1).
5. verify_g4's "frozen_paths (52) differ ... (82)" and "35 absent here (not hashed)" lines (A3b): report-only
   observations from the D10 records in a worktree (an older manifest; git-ignored inputs absent), not problems. For
   PR2 in the main tree neither is expected (A3b table); an artifact SHA-256 that differs is a real INVALID.
6. An A3b DISAGREE on "first failing criterion" only, with the same pass/fail and criterion-id set: `INFERENCE`, the
   known within-section order difference (criteria.py: record list order; verify_g4: §5.x text order;
   `docs/G4_REASON_MAPPING_PROPOSAL.md` part B). It is still a STOP; the user decides, `post_pr2.sh` never resolves it.
