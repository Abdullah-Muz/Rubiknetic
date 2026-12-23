# PR2 runbook: from "the round-2 pilot has finished" to a committed, reported result

> **Status note (2026-12-22, docs-status-sync):** done. PR2's result is recorded (P-207, FAIL 7/10; records and report in `c1a0584`). The round-2 rules quoted in §7 were later amended for round 3 (P-209 to P-212). Kept as written.

**Status: procedure (`PROPOSAL`), not a decision.** Written 2026-12-18 on branch `g4-pr2-report` (`75defb4`, based on
`main` `b585661`) while the round-2 pilot of record (label `PR2`, seeds 28151-28160, launched 20:33 UTC from the main
tree at `2276c24`) was running. It orders steps that `docs/DECISION_LOG.md` already authorises and quotes the decided
reading rules; it decides nothing. Labels as `CLAUDE.md`: `FACT`, `INFERENCE`, `PROPOSAL`.

Conventions: every command runs in WSL (Ubuntu-24.04) from the repository root of the tree named in the step, with
`P=~/.venvs/rubiknetic/bin/python` and `OMP_NUM_THREADS=1`. One heavy job at a time. Never write inside
`experiments/E9_scored_g4/pilot_r2/run/` or `logs/` (the D36 report and the fill helper refuse to). Git from WSL with
`git --no-optional-locks` for anything read-only.

## 0. Where the tools are (read first)

- `FACT`: the PR2-aware D36 report (section h, label from the manifest, P-199 counting, kill-and-resume check, D10
  comparison) and the fill-helper fixes are on branch `g4-pr2-report`, not on `main`. `main`'s `report.py` would
  still run on `pilot_r2` but with D10 wording and without section h (candidate §11 item 35).
- `FACT`: none of the files changed on the branch is in the pilot manifest's 82 `frozen_paths` (checked 2026-12-18
  against `pilot_r2/run/results/MANIFEST.json`): `experiments/D36_pilot_report/*`, `experiments/E9_scored_g4/
  fill_rev3_pilot.py` and its test. P-199 (2) allows "scoring, report and documentation changes" after a passing round
  2 without a new pilot.
- **Option A (recommended, `PROPOSAL`):** after step 1 shows the pilot has ended, the user merges `g4-pr2-report` into
  `main` (user's decision; the assistant was told not to merge), then runs steps 2-7 in the main tree
  `/mnt/c/dev/Rubiknetic`, where the git-ignored robot MJCF and meshes exist.
- **Option B:** run the report from the worktree `/mnt/c/dev/Rubiknetic_wt_g4_pr2_report` with absolute paths into the
  main tree, as for the partial report (`out_pr2_partial/NOTE.md`). The worktree now holds copies of the 35 git-ignored
  manifest artifacts (SHA-256 equal to the manifest); its git checks are of the worktree's HEAD. Use
  `--out-dir experiments/D36_pilot_report/<folder>` and replace the relative pilot paths below by
  `/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/...`. Inside WSL set
  `GIT_DIR=/mnt/c/dev/Rubiknetic/.git/worktrees/Rubiknetic_wt_g4_pr2_report
  GIT_WORK_TREE=/mnt/c/dev/Rubiknetic_wt_g4_pr2_report` (the worktree's `.git` file holds a Windows path).

## 1. Has the pilot ended? (read-only)

```bash
cd /mnt/c/dev/Rubiknetic
ps -eo pid,etime,args | grep -E 'E9_scored_g4/run.py|run_pilot.sh' | grep -v grep    # must print nothing
ls experiments/E9_scored_g4/pilot_r2/logs/                                          # PILOT_DONE, start1.log, start2.log
tail -2 experiments/E9_scored_g4/pilot_r2/logs/start1.log experiments/E9_scored_g4/pilot_r2/logs/start2.log
$P -B experiments/D36_pilot_report/pr2_progress.py                                  # tours done, SAFE_STOPs so far
```

`run_pilot.sh` writes `logs/PILOT_DONE` whatever the exit code; expected lines: `start1 exit 3` (deliberate stop after
record 1) and `start2 exit 0` (complete), `2` (refused) or `3` (interrupted). `PILOT_DONE` alone closes nothing
(P-188 O-2). While a process is still listed, stop here.

## 2. D36 report (read-only on the pilot; writes `experiments/D36_pilot_report/results/pr2_pilot_final.*`)

```bash
cd /mnt/c/dev/Rubiknetic
OMP_NUM_THREADS=1 $P -B experiments/D36_pilot_report/report.py experiments/E9_scored_g4/pilot_r2/run/results \
    --logs experiments/E9_scored_g4/pilot_r2/logs --trials experiments/E9_scored_g4/pilot_r2/trials.json \
    --name pr2_pilot_final
$P -B tools/post_pilot_check.py experiments/E9_scored_g4/pilot_r2 \
    --report experiments/D36_pilot_report/results/pr2_pilot_final.json
```

The report refuses an existing name (choose another, e.g. `pr2_pilot_final_2`). Expected runtime: a few minutes (the
D31 ledger and section e's per-carry kinematics dominate). Every section has its own error capture: check the end of
the printout for `sections with errors:`; a section error is a reason to look before going on, not a pilot result.

## 3. COMPLETE check (P-188 O-2)

```bash
$P - <<'EOF'
import json; r = json.load(open("experiments/D36_pilot_report/results/pr2_pilot_final.json"))
s = r["status"]; h = r["h_round2"]
print("run_state", s["run_state"]["state"], "|", s["run_state"]["why"])
print("pilot_closure", s["pilot_closure"]["closed"])
print("kill_resume_check", h["kill_resume_check"]["overall"], [(c["check"], c["state"]) for c in h["kill_resume_check"]["checks"] if c["state"] != "PASS"])
print("sections with errors", [k for k, v in r.items() if isinstance(v, dict) and "error" in v])
EOF
```

- `COMPLETE` (every trial has a record and a ledger line): the pilot is closed (P-188 O-2, quoted below). Go on.
- `INCOMPLETE`: the pilot is **not** closed. Quoted rule: "if INCOMPLETE the user chooses a manual resume or
  abandonment" (P-188 O-2). A manual resume is the `run.py smoke` command of `run_pilot.sh`, by hand, foreground,
  logged through `run_logged` (`tools/run_logged.sh`, branch `g4-launcher-fix`), not a bare `| tee` (it hung after
  start 1's `os._exit(3)` on 2026-12-19), only while no frozen path differs from the pilot commit
  (`pilot_r2/README.md` "Close"). From `/mnt/c/dev/Rubiknetic`, with `k` = number of `logs/start*.log` + 1:
  `. tools/run_logged.sh; L=experiments/E9_scored_g4/pilot_r2/logs; RC=0; run_logged $L/start$k.log
  ~/.venvs/rubiknetic/bin/python -u experiments/E9_scored_g4/run.py smoke --trials
  experiments/E9_scored_g4/pilot_r2/trials.json --smoke-dir experiments/E9_scored_g4/pilot_r2/run || RC=$?; echo
  "start$k exit $RC" | tee -a $L/start$k.log` (check the arguments against `run_pilot.sh` `ARGS` first). Then repeat
  from step 1 with a new report name.
- **Pass rule (decided after this runbook was written, P-200 (1)):** PR2 passes only if every tour that runs passes the
  G4 criteria with zero tolerance and the run state is `COMPLETE`; a kill-and-resume check `FAIL` and a D8 `FAIL` or
  `NOT_CHECKABLE` also fail PR2; a carry-drift RCA-trigger trip is a finding, not a failure. This answers the open
  question of step 7.
- `kill_resume_check` should be `PASS` (P-196 repeated the stop and resume because `run.py`'s resume path changed
  since `e3fa63b`). A `FAIL` item is reported as found; it does not change the run state.

## 4. Verdict notes (what the report already holds; no new verdict file now)

- Section a holds `verdict.verdict()` in smoke mode, read-only (`run_and_keep` is not called, so no `verdict_runs/`
  appears in the pilot folder). Smoke mode is "never a G4 verdict"; the pilot records "are re-judged at the freeze
  commit" (P-187 N-R3-6 a). The kept `verdict.py --mode smoke` run (which writes `pilot_r2/run/verdict_runs/`) belongs
  to the freeze step (candidate §10 item 7b "Open"), not here, and there it runs only **after** `tools/freeze_tests.sh`
  (freeze rehearsal 2026-12-19, finding F2: `test_pr2_report.py::test_live_pr2_partial_read_only`, a freeze REST
  test, asserts that `verdict_runs/` does not exist; `docs/G4_POST_PILOT_RUNBOOK.md` step 13 item 3;
  `tools/post_pr2.sh` refuses its freeze step if the folder exists).
- Read from the report, in this order, and copy into the results note: run state; smoke verdict status; tours passed
  (section a per trial `pass_`); section h `counting.all` and `counting.core` (P-199 (1)); stop reasons; D8 gate
  (`a_verdict_criteria.d8_judged_summary.gate`); RCA-required carries (`e_carry_slip.summary.n_rca_required`); rank-8
  (section d, expected none: gated plans); memory (`c_resources.peak_rss_mb_max`, `h_round2.counting.all.
  tours_over_2_0_gb_rule`); C2c and P2/P4 decisions (section h); `missed_detections`; the D10 side-by-side table.
- Decided consequences that apply mechanically (quoted below): a D8 `NOT_CHECKABLE` or `FAIL`, an RCA trigger trip,
  an `INCOMPLETE` run.

## 5. Fill the revision-3 candidate's PILOT markers (writes a new file; never the candidate)

```bash
cd /mnt/c/dev/Rubiknetic
$P -B experiments/E9_scored_g4/fill_rev3_pilot.py experiments/D36_pilot_report/results/pr2_pilot_final.json \
    --out experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr2_pilot_final_filled.md \
    --list-json experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr2_pilot_final_filled.json
```

(Names `PREREG_REV3_CANDIDATE_<report name>_filled.*`, as `tools/post_pr2.sh` derive writes them; changed 2026-12-19
from `..._pr2_filled.*`, freeze rehearsal W8.)

- It refuses unless the run state is `COMPLETE` (`--draft` makes a stamped partial fill), and refuses outputs inside
  `pilot_d10/` or `pilot_r2/` and existing files.
- `FACT` (tests on the branch): from a COMPLETE PR2-shaped report every one of the candidate's 11 PILOT markers
  (10 keys) fills; `d8` names the run commit and the JUDGED gate; `rank8_stand` reads "0 rank-8 carries planned or
  executed ..." for gated plans; `run_summary` adds the P-199 counting clause (all tours and the 28151-28160 core).
  Any marker left `UNFILLED` is listed with its reason (for example `carry` if section e failed).
- `FILL` markers are never touched. For `⟦FILL: c2c_d42_fires — ...⟧` the helper prints
  `SUGGESTED (hand-filled FILL marker, not written) c2c_d42_fires: ...` (also `suggested_fill` in the list JSON), taken
  from `h_round2.fill_c2c_d42_fires`; the hand-filled text still has to be checked against the records it names.
  Other FILL markers (results commit, number of tours and handoffs of the pilot of record, `field_presence`,
  `post_pilot_changes`, dates) are filled by hand from the source each names.
- Applying the filled text to the candidate is a user decision (revision 3 is a draft, not in force).

## 6. What to commit (as D10's `e522e44`; user confirms first)

One commit, message stating "UNSCORED smoke", the run code commit and the counts from step 4, no verdict wording
beyond what the report says:

```bash
cd /mnt/c/dev/Rubiknetic
git add experiments/E9_scored_g4/pilot_r2/run/results/MANIFEST.json experiments/E9_scored_g4/pilot_r2/run/results/STARTS.txt \
        experiments/E9_scored_g4/pilot_r2/run/results/LEDGER.txt experiments/E9_scored_g4/pilot_r2/run/results/PR2 \
        experiments/E9_scored_g4/pilot_r2/run/results/_interrupted \
        experiments/E9_scored_g4/pilot_r2/logs/start1.log experiments/E9_scored_g4/pilot_r2/logs/start2.log \
        experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE experiments/E9_scored_g4/pilot_r2/logs/HEAD_at_launch.txt \
        experiments/D36_pilot_report/results/pr2_pilot_final.json experiments/D36_pilot_report/results/pr2_pilot_final.md \
        experiments/D36_pilot_report/results/pr2_pilot_final_d31_ledger.json \
        experiments/D36_pilot_report/results/pr2_pilot_final_p200_check.json \
        experiments/D36_pilot_report/results/pr2_pilot_final_mem_threshold.json
git diff --cached --name-only   # check: nothing else staged (index vs HEAD: fast, unlike a whole-tree status on
                                # /mnt/c); the .npz files are about 10-25 MB each (D10: 28 files, ~100 MB)
# _interrupted/ exists only if start 2 moved an orphan (expected after the deliberate stop); drop it from the list if absent
# the _p200_check.json (P-200 (1) reading, template A4) and _mem_threshold.json (P-200 (2), A5) files are written by
# tools/post_pr2.sh (branch g4-postpilot-prep); drop them from the list if those steps were done by hand
```

The filled candidate (step 5) and any results note go in a separate commit. The DECISION_LOG row that records the
outcome needs the user's approval (P-193 (e): "every pilot, passing or failing, is reported").

## 7. The reading rule (quoted from the decided documents)

**What is decided (verbatim):**

- P-199 (1): "every round-2 tour that runs counts for the pilot's pass/fail and its PILOT values, including
  28161/28162 if the P-196 E_z top-up adds them (the top-up is decided from plan content only, before any tour runs);
  the 10-seed core (28151-28160) figures are reported alongside." (`FACT`: no top-up seed is in `trials.json`; 21 E_z
  releases in 28151-28160, `pilot_r2/README.md`.)
- P-199 (2): "If round 2 fails: no third pilot round follows automatically (P-193 cap of 2 rounds stands); a root-cause
  analysis is done and the next step returns to the user as a scope decision. If round 2 passes, only scoring, report
  and documentation changes may follow without a new pilot; any change under the frozen controller paths voids the
  round-2 pilot as the pilot of record."
- P-193 (e): "a limit on fix-and-re-pilot rounds before the freeze: 2 rounds ...; every pilot, passing or failing, is
  reported."
- P-188 O-2 (written for D10; `pilot_r2/README.md` applies it to round 2): "the D10 pilot counts as closed only when
  the D36 report's `status.run_state` is `COMPLETE` (6 records, each with a ledger line); `logs/PILOT_DONE` alone does
  not mean 6/6; if INCOMPLETE the user chooses a manual resume or abandonment."
- P-186 (4) (written for D10; candidate §9.2 marks its use for the pilot of record `INFERENCE`): "a D10 NOT_CHECKABLE
  means a mechanical fix and a pilot rerun, a D10 FAIL goes back to the user."
- P-187 N-R3-2 A: "a pre-registered RCA trigger at post-carry static drift > 0.10 mm (reported per carry; a trip
  requires a trace RCA reported with the result before any G4 claim; verdict unchanged)".
- Precedent, not a rule: D10 was recorded as negative by the user's decision P-193 (a) on the facts "smoke verdict NOT
  PASSED: 2 of 6 tours passed" and four safe stops.

**Open question for the user (not decided anywhere that this runbook found):** what makes round 2 "pass" or "fail" in
the sense of P-199 (2). Searched: `docs/DECISION_LOG.md` P-183 to P-199, `docs/G4_POST_PILOT_RUNBOOK.md`,
`docs/G4_OPEN_DECISIONS_2026-12-12.md`, `experiments/E9_scored_g4/pilot_r2/README.md` and
`experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` (it lists "what follows a failed round 2" as open, §9.2, and
`pilot_r2/README.md` "Close" says "If round 2 fails, it goes back to the user: what follows is not decided"; neither
defines failing). Readings the user could choose between (`PROPOSAL`s, none applied by the tools):
  (a) the UNSCORED smoke verdict of the D36 report is `PASS` (every tour passes `criteria`, zero tolerance, as
      `criteria.aggregate` does for a scored run), with the run state `COMPLETE`;
  (b) as (a) but judged at the freeze commit (N-R3-6 a re-judge), the D36 smoke verdict being provisional;
  (c) a feasibility reading without a zero-tolerance gate (for example no SAFE_STOP of a class that P-193 fixed: A7d
      false alarm on E_z, carry loss), with every failure still reported;
and whether a D8 `NOT_CHECKABLE`/`FAIL`, an RCA-trigger trip or a `kill_resume_check` `FAIL` counts as failing the
pilot or only as a finding. The decision should be recorded before the results are read, if it is still possible.

## Not covered here

- D45 stage 0 injection tests, D-3 fault smoke tours (P-199 (3): after the pilot, at the code to be frozen), the
  scored list and freeze steps: `docs/G4_POST_PILOT_RUNBOOK.md` and candidate §10.
- Whether `test_pr2_report.py` joins the freeze's "all tests" (P-190 lists `test_report.py` only; `tools/
  freeze_groups.py` `EXTRA_REST`): a user decision.
