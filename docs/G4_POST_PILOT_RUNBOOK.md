# G4 runbook: from "D10 pilot finished" to the scored launch

**Status: procedure (`PROPOSAL`), not a decision.** Written 2026-12-12 (about 07:30 UTC) against `main` `44f2bd0`
while the D10 pilot ran from this working tree (static reading and read-only git only; no simulation, no test of the
G4 code, no git write). It orders steps that `docs/DECISION_LOG.md` P-186 to P-191 already authorise; it decides
nothing. Where a step needs a new decision it says so. (`main` moved to `342f953` while this was written; the checker
showed no frozen-path or controller-path change since `e3fa63b` at 07:37 UTC.) Labels as `CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`,
`PROPOSAL`; **UNVERIFIED** marks what could not be determined from the repository.

Checker: `tools/post_pilot_check.py` (read-only; exit 0 ready for the next step, 1 waiting, 2 problem) prints the
pilot state and the next step number of this runbook. Run it before each of steps 1-7.

```bash
# WSL, repo root (the pilot runs in WSL, so its /proc is only visible there)
cd /mnt/c/dev/Rubiknetic && ~/.venvs/rubiknetic/bin/python -B tools/post_pilot_check.py
```

## Update 2026-12-12 (evening): the path after the D10 pilot failed

Written against `main` `0d94393` by static reading and read-only git only (no simulation, no test of the G4 code, no
git write). It decides nothing: it orders what P-193 authorises and marks what still needs the user. The original step
list below is kept; steps it supersedes are marked there.

**Where things stand (`FACT`).**
- D10 is **closed and negative**: run state COMPLETE (P-188 O-2), UNSCORED smoke verdict NOT PASSED, 2 of 6 tours
  passed; three A7d "drop suspected" stops (s28147, s28148, s28150) and one cube loss in a carry (s28149 carry 3)
  (`experiments/D36_pilot_report/results/d10_pilot_final.md`). Old steps 1-5 are done: report and records committed
  in `e522e44`; DECISION_LOG row P-193 in `0d94393`.
- Root causes (D40, read-only; `experiments/D40_pilot_rca/{a7d,carry_s28149,changes}/REPORT.md`, commits `14ae883`,
  `3ed79b6`, `4e60eaf`, `5097a8c`): the A7d stops were false positives (B held the cube; A's opening pads still pressed
  at the 57.0 mm separation point on the A-from-above edge E_z); the carry loss was a compiler 2π wrap defect on A's
  J3, executed by a carry with no start-continuity check and no speed limit; no physics or controller change since
  the earlier runs.
- P-193 decided: D10 recorded as negative and preserved; scored `min_free_mem_gb` = 2.0 GB (six-move tours only);
  D10 seeds 28145-28150 and every D40/D41 seed are development data; a fresh, disjoint seed range for the next
  pre-freeze pilot, committed before it runs; carry fixes P1/P2/P4 approved; the A7d change waits for the D41 replays
  and a separate user decision; zero-diff base moves from `e3fa63b` to the next pilot's commit; at most 2
  fix-and-re-pilot rounds (D10 = round 1); every pilot reported.
- Branch `g4-carry-fixes` exists at `67a8405` (= `g4-prereview-fixes` head, which already contains the review-1
  branches and P-192) with no commit of its own when read (`git rev-list --count g4-prereview-fixes..g4-carry-fixes`
  = 0); work on it is in progress in worktree `C:\dev\Rubiknetic_wt_carryfix`. D41 (`experiments/D41_rca_replay/`)
  is uncommitted; its replays have not been run.

**New step list (`PROPOSAL` order; steps marked "new" are not in the original list).**

| # | Step | Who | Authorised by | Status |
|---|---|---|---|---|
| N1 | D10 closed negative (old steps 1-5) | A, U | P-188 O-2; P-193 | **done** (`e522e44`, `0d94393`) |
| N2 | Carry fixes P1 (compiler continuity), P2 (executor start-continuity guard + carry speed limit), P4 (carry-loss rule; empty closed gripper not "holding") on `g4-carry-fixes`, with tests; merge into `g4-prereview-fixes` | A (U approves the merge) | P-193 (c) | **in progress** (no commit yet) |
| N3 | D41 audit-only replays R1, R2, R2c, R3 of D10 tours (`experiments/D41_rca_replay/README.md` "Commands"), one at a time, foreground | **U runs**, A prepares and analyses | P-193 (c) ("waits for the D41 replays"); D40 proposals | not run (new) |
| N4 | User decision on A7d: latency against false alarms (options in D40 `a7d/REPORT.md` and cand. §9.2) | **U decides** (DECISION_LOG row) | P-193 (c) | **open** (new) |
| N5 | A7d implementation per N4, on a branch, with tests; merge into `g4-prereview-fixes` | A | the N4 row | blocked by N4 (new) |
| N6 | Fresh seed range and size of the next pilot: decision, then a commit of the seed list and trial list **before** it runs; seed-guard change if the range lies outside `SEEDS_OK` 28100-28199 (`seq_tour.py:72`, a controller path; cand. §11 item 31) | **U decides**, A commits | P-193 (b) | **open**: range and size not decided (new) |
| N7 | Old step 6 (finish and merge the code branches into `main`; tests), now with the carry fixes and A7d | A (U approves the merge set) | as old step 6; P-193 (c) | changed: see below |
| N8 | Compile the new pilot's plans with the final allowed set, the G-1 c gate and the P1 compiler; P1 continuity check (`wrap_scan.py`-style: 0 J1/J3/J5/J7 wrap mismatches, every op starting within 0.2 rad of the previous op's end) as a gate; plan provenance (R10) recorded | U runs the compile, A prepares | P-193 (b), (c); P-188 G-1 c; P-192 NR2 a | not started (new) |
| N9 | New pre-freeze pilot (round 2 of at most 2), smoke mode, foreground in U's terminal, own launcher and results folder (not `pilot_d10/`) | **U runs**, A prepares | P-193 (b)-(e); P-186 (5) | not started (new) |
| N10 | D36 report on the new pilot; close it (O-2 rule applied to it, `INFERENCE`); report it whatever the outcome (P-193 (e)); if it fails, back to U (what follows a failed round 2 is not decided) | A, U | P-193 (e); P-188 O-2 | – |
| N11+ | Old steps 7-14 against the new pilot (below) | as listed | as listed | – |

**Old steps re-used, changed or superseded.**
- **Steps 1-5: done for D10** (superseded for the new pilot by N9-N10, which repeat steps 1-3 for it). Step 4's MEM
  row is **done**: P-193 recorded 2.0 GB; whether the new pilot's peak RSS re-derives it is not decided (cand. §9.2).
  Step 5's commit pattern is re-used for the new pilot's records, logs and report.
- **Step 6: changed.** The merge set now also contains `g4-carry-fixes` (P1/P2/P4) and the A7d branch (after N4), and
  P2/P4 change `seq_tour.py`, a controller path. The "a controller-path change is not allowed" line of step 6 no
  longer holds: controller paths may change **until the new pilot's commit**, and must not change after it. The merge
  into `main` must precede N8-N9 (the pilot runs the code to be frozen).
- **Step 7: changed.** The zero-diff base is the new pilot's commit, not `e3fa63b` (P-193 (d)): replace `e3fa63b` in
  the first `git diff` by that commit. `INFERENCE`: the second diff (`de6b231` → HEAD) will list `seq_tour.py` (P2),
  so by P-187 #14 a the `indep_check` and bitwise regression are rerun at the freeze commit (~+2 h). Re-judge the
  **new** pilot's records; D10's verdict stands as recorded (P-193 (a)); a re-judge of D10 at the merged code is for
  information only and does not change its outcome.
- **Step 8: re-used, input changed.** Run `fill_rev3_pilot.py` on the new pilot's D36 report. The candidate now has 11
  `PILOT` markers (10 keys) referring to the pilot of record; `mem_rule` is already filled (2.0 GB). The helper's
  output guard covers `pilot_d10/` only (`PILOT_DIR`); a guard for the new folder is a small pending change.
- **Step 9 (D-3 fault smoke tours): re-used, later.** "At the code to be frozen" now means after N2-N5 (`INFERENCE`;
  cand. Appendix Z item 25); whether before or after N9 is not stated. Seeds unchanged (P-188 D-3 a).
- **Step 10 (scored list): re-used, changed input.** Compile with the P1 compiler and run its continuity check on
  every scored plan as well; `min_free_mem_gb` = 2.0 GB (P-193).
- **Steps 11-14: re-used.** Step 13's real-simulation selfcheck default (`pilot_d10/run/results`, key `D10/s28145`)
  must point at a record of the new pilot (`INFERENCE`: a D10 record re-run after P2 would not be bit-identical;
  cand. Appendix Z item 24); not decided. Step 14 unchanged.
- **Not on the critical path:** D32's four-arm replay (unchanged); the D41 replays are now on it (N3).

**Open decisions for U (none decided here):** A7d latency vs false alarms (N4); the new pilot's seed range and number
of tours (N6); MEM re-derivation; whether the new pilot and D41 count against P-187 #18 a's ~5 machine-day cap; what
follows a failed round 2; which record the freeze selfcheck uses.

## Conventions

- **Shell.** Every command runs in WSL Ubuntu-24.04 from `/mnt/c/dev/Rubiknetic` with
  `PY=~/.venvs/rubiknetic/bin/python` and `export OMP_NUM_THREADS=1` (user memory "experiments run in WSL";
  `pilot_d10/run_pilot.sh:5-7`).
- **Long runs** (> ~10 min, any MuJoCo tour, compile or freeze test) are started by the **user, in the foreground of
  their own WSL terminal**, not in a Claude Code background shell (reaped before: sheet §5 "memory reaper") and not with
  `setsid`/`nohup` (P-186 (5)). **Log through `run_logged`** (`tools/run_logged.sh`, branch `g4-launcher-fix`,
  tests `tools/test_run_logged.py`, no MuJoCo), never with a bare `CMD 2>&1 | tee -a FILE` + `${PIPESTATUS[0]}`:

  ```bash
  cd /mnt/c/dev/Rubiknetic && . tools/run_logged.sh     # once per shell; defines run_logged and RK_INTERRUPTED
  RC=0; run_logged LOGFILE $PY -u SCRIPT.py ARGS || RC=$?
  echo "SCRIPT exit $RC" | tee -a LOGFILE
  [ "$RK_INTERRUPTED" = 1 ] && echo "interrupted by Ctrl-C: stop here, read LOGFILE"
  ```

  `FACT` (2026-12-19, PR2 start 1): the bare pipe waits for EOF, not for the command. `run.py`'s deliberate stop is
  `os._exit(3)`, which skips the pool shutdown; an idle spawn worker and the `resource_tracker` kept the pipe's write
  end open and the launcher hung for 2 h 20 min. Any runner death that skips the pool shutdown (SIGKILL, an
  out-of-memory kill of the parent, a `compile_batch.py` `Pool` worker left by a crash) hangs it the same way.
  `run_logged` still tees (`tee -i -a`) and returns the command's own exit status; once the command has exited it
  stops processes still carrying its `RUBIKNETIC_LAUNCH_TAG` (SIGTERM after 2 s, SIGKILL 5 s later) and lists them
  on `launcher:` lines in LOGFILE. `run_logged.sh` is a bash file (it uses `PIPESTATUS`, `trap -p`): source it from
  bash, not `sh`. Alternative without the wrapper: `CMD >> LOGFILE 2>&1; echo "exit $?" >> LOGFILE` with a separate
  `tail -f LOGFILE`. If a piped command hangs after the runner ended anyway: `ps -eo pid,ppid,args | grep -E
  'multiprocessing.spawn|resource_tracker'` and stop those processes (they belong to the ended run).
  `INFERENCE`: a plain `> FILE 2>&1` lost `run_pilot.sh`'s `start1 exit N` line (step 1, finding F1), a pipe does not
  share a file offset; `run_logged` appends (`tee -a`), so it keeps that fix.
- **Memory.** Before any MuJoCo job: `free -g`, column `available`. The pilot used a provisional 2.0 GB
  (`trials.json` config); after step 4 the threshold is the recorded MEM value. Other WSL jobs share this memory
  (sheet §5 "shared WSL memory"). One MuJoCo job at a time unless a step says otherwise.
- **git in the pilot tree.** Until the pilot is closed (step 3): `git --no-optional-locks ...` only, no plain
  `git status`, no checkout, merge or commit that touches a `FROZEN_PATHS` entry (`run.py:72-123`; addendum §4 A).
  `FACT`: STARTS k=2 logged head `44f2bd0`; a manual resume (start 3+) runs the resume check against HEAD
  (`run.py:821-825`, `:645-649`).
- **Who.** **U** = user (decides, approves, launches long runs); **A** = assistant (offline code/text, short commands,
  commits). Commits on `main` follow the user's standing commit authorisation (user memory "auto commit and push"):
  no co-author lines, and no DECISION_LOG row or record edit without the user's approval. Under `CLAUDE.md` the
  assistant still states objective, files and evidence before each change.
- **Durations** are `INFERENCE` from the cited sources unless marked `FACT`.

Sources, short names: **sheet** = `docs/G4_FREEZE_STATUS_2026-12-11.md` (§2 critical path, steps 1-14);
**addendum** = `experiments/E9_scored_g4/DRAFT_REV3_ADDENDUM_2026-12-11.md` (§4 application order A-H);
**brief** = `docs/G4_OPEN_DECISIONS_2026-12-12.md`; **cand.** = `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`;
**FRP** = `experiments/E9_scored_g4/FREEZE_READINESS_PROPOSAL.md`; **PF** = branch `g4-prereview-fixes` (read with
`git show g4-prereview-fixes:<path>`); **D36** = `experiments/D36_pilot_report/README.md`.

## Step list

| # | Step | Who | Duration | Authorised by |
|---|---|---|---|---|
| 0 | While the pilot runs: hold rules, prepare | A | – | P-186 (5); addendum §4 A |
| 1 | Pilot finished: processes gone, `PILOT_DONE`, logs | A (U if it stopped early) | 5 min | P-183 D10; P-188 O-2 |
| 2 | D36 final report `d10_pilot_final` | A | 2-5 min | sheet step 2; P-188 O-2 |
| 3 | Close the pilot (O-2) and read the results | U (A prepares) | 30 min | P-188 O-2; P-186 (4); P-188 G-1 R4; P-187 N-R3-2 A |
| 4 | DECISION_LOG row: MEM value and pilot results | U approves, A writes | 30 min | P-186 (2); P-188 MEM a |
| 5 | Commit pilot records, logs and report | A | 15 min | `CLAUDE.md` (preserve results); G2 precedent |
| 6 | Finish and merge the code branches into `main`; tests | A (U approves the merge set) | 0.5-1 day + tests | addendum §4 D; P-186..P-191 |
| 7 | Zero-diff check at the merged code (the re-judge moved to step 13, after the freeze tests: F2, 2026-12-19) | A | 15-30 min | P-187 N-R3-6 a; P-188 R3-79 a |
| 8 | Fill the PILOT markers of revision 3 (new file, not applied) | A | 15 min | P-187 N-R3-5 a; P-188 O-2 |
| 9 | D-3 fault smoke tours (5 tours) | U runs, A prepares | ~0.4 h compile + 5-8 h | P-188 D-3 a |
| 10 | Compile the scored list (`scored_trials.json`) | U runs, A prepares | ~2.3 h compile + checks | sheet step 7; addendum §4 F; P-187 #11-#13 |
| 11 | Apply revision 3 to the draft (one commit) | U approves, A applies | 0.5-1 day | P-187 N-R3-5 a; addendum §4 G |
| 12 | Review rounds until "ACCEPTABLE AS IS" | U + reviewer | days (G2: 7 rounds) | sheet step 10; FRP 10.8 |
| 13 | Freeze commit; freeze tests incl. real-sim selfcheck; then the kept re-judge of the pilot records; zero-diff recorded | U approves + runs tests, A commits | ~3 h+ tests | sheet steps 12-13; P-187 #16 a, N-R3-4 a, N-R3-6 a; P-188 D-5 a, T-split; P-190 |
| 14 | Scored launch | U | ~78-84 h serial | sheet step 14; P-186 (5); P-187 #15 a, #18 a |

**Status 2026-12-12 (evening; see the update section above):** steps 1-5 **done for D10** (`e522e44`, `0d94393`);
D10 failed, so steps 6-14 now run against the **new pre-freeze pilot** (round 2), after N2-N10. Step 6 and step 7
are **changed** (controller paths may change until the new pilot's commit; zero-diff base = that commit, P-193 (d));
steps 8-14 are re-used with the inputs noted above. Where a step below says `e3fa63b` as the base, `pilot_d10/` as
the pilot folder or "the pilot", read the new pilot (superseded for D10).

---

## 0. While the pilot runs

- **Do:** run the checker (exit 1 = waiting). Offline work on branches or in other worktrees only.
- **Do not:** commit any `FROZEN_PATHS` path on `main`, merge PF, check out branches in this tree, or run another
  MuJoCo job next to the pilot (sheet §5; addendum §4 A).
- **D36 tool committed (`FACT`):** the label update of `experiments/D36_pilot_report/` (uncommitted at 07:25 UTC) was
  committed as `ff01715` (49 tests). Any later change to it should also be committed **before** step 2, so the final
  report comes from a committed tool (`report.py` records `meta.run_code_commit` of the pilot run; **UNVERIFIED**
  whether it records its own commit). D36 is not a frozen path, so committing it while the pilot runs is safe.
- **Code that must exist before step 9 and is not committed (`FACT`, 07:30 UTC):** the G-1 c stand gate. Branch
  `g4-p188-gate` (`d5db8b0`) holds only X-1 a; the gate (`compile.py` `CARRY_STAND_GATE_MM = 10.0`,
  `tests/test_d28_carry_stand_gate.py`, `experiments/D39_stand_gate_check/`) is uncommitted in worktree
  `C:/Dev/Rubiknetic_wt_p188c`. Its draft README says the compile command becomes `compile_batch --k 8
  --exclude-ranks 5,6,8` (the gated edge must also leave the planner's allowed set). **UNVERIFIED** until committed.
- Branch `g4-verdict-notes` (`1c46e01`) has one commit not in PF; PF already contains `g4-lowmem-wait`,
  `g4-p187-criteria`, `g4-p187-list`, `g4-p188-criteria`, `g4-p188-runner` and `g4-p188-gate` `d5db8b0`
  (`git rev-list --count g4-prereview-fixes..<b>` = 0, read 07:30 UTC).

## 1. Pilot finished

**Who:** A (U if anything below fails). **Duration:** 5 min. **Authorised by:** P-183 D10 (pilot), P-188 O-2.

```bash
~/.venvs/rubiknetic/bin/python -B tools/post_pilot_check.py           # exit 0 expected: "NEXT: step 2"
ps -eo pid,etime,rss,args | grep -E 'E9_scored_g4/run.py|run_pilot.sh' | grep -v grep   # expect nothing
ls experiments/E9_scored_g4/pilot_d10/logs/                         # start1.log start2.log PILOT_DONE
tail -n 3 experiments/E9_scored_g4/pilot_d10/logs/start2.log        # "complete: 5 records written ..." expected
wc -l experiments/E9_scored_g4/pilot_d10/run/results/{STARTS,LEDGER}.txt   # 2 starts, 6 ledger lines expected
```

- **Success:** no runner, launcher or worker process (`RUNNER_ENV` marker, `run.py:736-754`); `logs/PILOT_DONE`
  present; 6 records `run/results/D10/s2814[5-9].json`, `s28150.json`, each with one ledger line; 2 STARTS lines;
  `start2.log` ends with `complete:` (`run.py:1006`). Expected exit codes: start 1 exit 3 (deliberate kill,
  `run.py:529`, `os._exit(3)`), start 2 exit 0.
- **Finding F1 (`FACT`, 07:31 UTC):** `start1.log` has **no** `start1 exit N` line although `run_pilot.sh:12`
  appends one. `INFERENCE`: the multiprocessing resource-tracker warning, written later through the same
  non-append descriptor (`> $L/start1.log 2>&1`), overwrote it (the warning is the file's last text). The same can
  happen to `start2 exit N`. A missing exit line is therefore not by itself a failure; judge start 2 by its
  `complete:` line, the ledger and the D36 report. D36 section b's log parsing should be checked against this.
- **On failure:**
  - Processes gone, **no** `PILOT_DONE`: the launcher was stopped (reaper, reboot, Ctrl-C). Go to step 2 (report
    under another `--name`), then step 3's INCOMPLETE branch. Never restart `run_pilot.sh` (it would treat the run as
    a resume with k = number of logs + 1; P-188 O-2 says the user chooses).
  - `PILOT_DONE` present but fewer than 6 records or ledger lines: `PILOT_DONE` is written whatever start 2's exit
    code is (`run_pilot.sh:18`; brief §2.12). Step 2, then step 3's INCOMPLETE branch.
  - A worker still alive after the runner exited: report to U; do not signal it (a resume stops leftover workers
    itself, `run.py:827`).

## 2. D36 final report

**Who:** A. **Duration:** 1-2 min with 6 records (D36 "Runtime"); allow 5. **Authorised by:** sheet step 2;
P-188 O-2 (closing condition is read from this report).

```bash
free -g                                   # the report needs ~100 MB; no MuJoCo
OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B experiments/D36_pilot_report/report.py --name d10_pilot_final
```

- **Success:** exit 0; writes `experiments/D36_pilot_report/results/d10_pilot_final.{md,json}` and
  `d10_pilot_final_d31_ledger.json` (exclusive create; D36 "Command"); the printed header shows
  `Run state: COMPLETE`; no line `sections with errors: [...]` (`report.py` `main`).
- **On failure:** it refuses if an output name exists (choose another `--name`, e.g. `d10_pilot_final2`; never
  delete a report). A section error leaves the rest written: read its error text, fix the tool on a commit, re-run
  under a new name. Section e needs the git-ignored robot MJCF (present in the main tree only, D36 table row e).

### 2b. Independent re-judge of the pilot records (added 2026-12-19 for PR2; `PROPOSAL`)

**Who:** A. **Duration:** ~1 min, records only, no MuJoCo. **Needs:** `g7-repro-guide` merged (it brings
`tools/verify_g4.py`, which shares no judging code with `criteria.py`; merge plan
`experiments/E9_scored_g4/POST_PR2_MERGE_PLAN.md` 9.8 puts it in merge 1). For PR2, `tools/post_pr2.sh` step `rejudge`
runs it after the report: `tools/g4_criteria_dump.py` (criteria.py per tour, own process), then `tools/verify_g4.py
--results <run>/results --trials <pilot>/trials.json --compare <dump> --skip-git-check --full`; commands and the
expected lines: `docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md` A3b.

- **Success:** verify_g4 exit 0, "N of N tours agree", run-level checks OK, no-write check OK, and criteria.py's pass
  equals the report's `per_trial[*].pass_` for every tour (`<name>_rejudge.json` status AGREE).
- **Otherwise:** STOP. A lists the disagreeing tours and criteria; nothing is resolved automatically and the step-3
  reading is not adjusted; U decides (fix a tool and re-report under a new name, or go on with the disagreement stated).

## 3. Close the pilot (P-188 O-2) and read the results

**Who:** U decides; A prepares a one-page summary from the report. **Duration:** ~30 min.
**Authorised by:** P-188 O-2, P-186 (4), P-188 G-1 (rule R4), P-187 N-R3-2 A.

Read from `d10_pilot_final.json` (keys: D36 "Decision labels"; brief §2.8, §2.10):

| Key | Rule | If not met |
|---|---|---|
| `status.run_state.state` | `COMPLETE` closes the pilot (P-188 O-2) | `INCOMPLETE`: **U chooses** a manual resume (starts left: 6 − STARTS lines; draft L421) or abandonment (back to the P-186 (1) design). Resume = U runs the `run.py smoke` command of `run_pilot.sh:9,16` **by hand**, foreground, logged through `run_logged` (Conventions; not a bare `| tee`); only while no frozen path differs from `e3fa63b` (checker row "frozen-path diff") |
| `a_verdict_criteria.d8_judged_summary.gate` | `PASS` | `NOT_CHECKABLE`: mechanical fix and pilot rerun; `FAIL`: back to U (P-186 (4)) |
| `a_verdict_criteria.verdict.status` | `PASS` (UNSCORED smoke verdict at `e3fa63b`) | a failing tour goes back to U; a controller or threshold change needs a new revision and possibly a new pilot (sheet §5 "pilot outcome") |
| `d_stand_contact.highlight` | disclosure only: rank 8 already excluded (P-188 G-1 c) | – |
| `d_stand_contact.stand_contact_outside_carries`, `by_edge` | any `robot_stand` contact on another allowed edge or outside carries is a separate RCA item for U (brief §2.8 rule R4) | U decides |
| `e_carry_slip.summary.n_rca_required` | each carry above 0.10 mm needs a trace RCA reported with the result before any G4 claim; verdict unchanged (P-187 N-R3-2 A) | RCA item (not blocking the freeze by itself: **UNVERIFIED**, no decision says either way) |
| `c_resources.memory_rule_candidates_gb.a`, `peak_rss_mb_max` | value present for every record | P missing from a record goes back to U (brief §2.10) |

- **Success:** U says "pilot closed" (COMPLETE and no item above going back to U).

## 4. DECISION_LOG row: MEM value and pilot results

**Who:** A drafts, **U approves** the row before it is written. **Duration:** ~30 min. **Authorised by:** P-186 (2)
(rule), P-188 MEM a (value taken mechanically from `c_resources.memory_rule_candidates_gb.a`, recorded after the
pilot).

- Draft content (one row, next free P number): pilot closed under O-2 at `d10_pilot_final` (run state, 6/6, starts,
  kill/resume audit); scored `min_free_mem_gb` = value `a` (P = `peak_rss_mb_max`/1024 GiB, rule
  max(2.0, 1.5 P) rounded up to 0.5, `report.py` `memory_rule`); D8 gate; smoke verdict; rank-8 disclosure counts;
  carries over the RCA trigger; wall time per tour against the 16.6 h model (feeds P-187 #18's cap); Finding F1.
  Also the step-3 decisions if any were taken. Mark it UNSCORED.
- **Success:** U approves the wording; A edits `docs/DECISION_LOG.md` (one row) and commits it alone.
- **On failure:** U changes the wording; no value is rounded or chosen by A.

## 5. Commit the pilot records, logs and report

**Who:** A. **Duration:** ~15 min. **Authorised by:** `CLAUDE.md` (preserve results, including negative ones); G2
and G4 precedents below.

- **What is tracked by default (`FACT`, `git check-ignore -v`):** `pilot_d10/run/results/**` (MANIFEST, STARTS,
  LEDGER, `D10/*.json`, `D10/*.npz`, `_interrupted/*`) is **not** ignored. `pilot_d10/logs/` **is** ignored by
  `.gitignore:39` (`logs/`).
- **Precedents (`FACT`):** G4 development tours committed their `.npz` traces (`seq_dev/c3/`, `seq_dev/faultpilot/`;
  `1a78321`); G2 pilots committed `results/` and their console output under a non-ignored name (`run_log.txt`,
  `smoke_2_kill_resume/start*_*.log`); no file under any `logs/` folder is tracked.
- **Size (`FACT`, s28145):** record 0.23 MB, trace 16.0 MB, signals 7.4 MB, so about 6 × 24 ≈ 140 MB for the run
  (`INFERENCE`); every file is below GitHub's 100 MB per-file limit.
- **`PROPOSAL`** (U may prefer the G2 rename instead): keep the paths D36 cites and force-add the logs:

```bash
git --no-optional-locks status --short experiments/E9_scored_g4/pilot_d10 experiments/D36_pilot_report
git add experiments/E9_scored_g4/pilot_d10/run/results
git add -f experiments/E9_scored_g4/pilot_d10/logs
git add experiments/D36_pilot_report/results/d10_pilot_final.md experiments/D36_pilot_report/results/d10_pilot_final.json \
        experiments/D36_pilot_report/results/d10_pilot_final_d31_ledger.json
git commit -m "G4 D10 pre-freeze pilot results (UNSCORED): 6 records, logs, D36 report d10_pilot_final"
```

- **Success:** `post_pilot_check.py` row "pilot record files tracked by git" = 6 and NEXT = step 6. Record the commit
  hash: it fills cand. `⟦FILL: commit of the pilot results⟧` (cand. lines 74, 134, 1083).
- **On failure:** a push rejected for size: stop and ask U (Git LFS is not used in this repository: **UNVERIFIED**
  whether U wants it).

## 6. Finish and merge the code branches into `main`; tests

**Who:** A (U approves the merge set). **Duration:** finishing the open code is 0.5-1 day of offline work
(`INFERENCE`, brief §2 cost lines); merges minutes; tests below. **Authorised by:** addendum §4 D; P-186 (3),
P-187, P-188 (D-2 a, D-4 a, D-5 a, G-1 c, X-1 a, F-order a), P-190, P-191. Only after step 3 (closure): merging PF
changes `run.py`, a pilot frozen path, so no pilot resume is possible afterwards (`run.py:645-649`; brief §2.12).

1. Commit the G-1 c gate on `g4-p188-gate` (step 0), with its tests and D39 check, and merge it into PF.
2. Merge `g4-verdict-notes` (`1c46e01`) into PF.
3. Check the open-code list of cand. §10 item 3 ("**Open** (one reviewed batch ...)") against PF; items already
   committed per their messages: TF5 branch (ii), carry values + RCA trigger (`b304ab6`), D-2 a (`cda7de9`), D-4 a
   (`415f163`), freeze test script (`e3afed0`), P-190 (`691ef48`). **UNVERIFIED** which of the others are done
   (e.g. `verdict.py`, `selfcheck.py`, `compile.py`, `planner.py` in `FROZEN_PATHS`: `FACT`, PF's list adds only
   `scored_list.py`, `scored_trials.json`, `tests/test_g4_scored_list.py`). Finish them on PF with tests.
4. Merge PF into `main` (`FACT`: no file changed on both sides since merge base `5f61d85`, so `INFERENCE` no
   conflict).

```bash
git checkout main && git merge --no-ff g4-prereview-fixes          # after the pilot is closed only
PY=~/.venvs/rubiknetic/bin/python; export OMP_NUM_THREADS=1
bash tools/freeze_tests.sh --dry-run                                 # groups, gates, preconditions, collected counts
$PY -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf tests/test_scored_m7.py           # own process (REPRODUCE §2)
G2_REQUIRE_SCENE=1 $PY -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf tests/test_scored_g2.py
$PY -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf tests/test_g3_*.py
$PY -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf --ignore=tests/test_scored_m7.py \
    --ignore=tests/test_scored_g2.py $(for f in tests/test_g3_*.py; do echo --ignore=$f; done) tests \
    experiments/D36_pilot_report/test_report.py
$PY -B -m pytest -p no:cacheprovider -o addopts="" -q -rsf tools/test_post_pilot_check.py
```

- **Success:** dry run reports no partition problem and no unknown env gate; every process passes; skips only the
  env-gated tests (they run at step 13). Durations: G2 file 191-197 s (`FACT`, REPRODUCE §2 table); the rest
  **NOT MEASURED** (REPRODUCE §2).
- **On failure:** fix on a branch, merge again; a controller-path change is not allowed (step 7). **Superseded
  2026-12-12 (P-193):** controller-path changes (P2/P4, A7d) are allowed until the new pilot's commit, not after it.

## 7. Re-judge the pilot records at the merged code; zero-diff check

> **Changed 2026-12-12 (P-193 (d)):** the base is the new pre-freeze pilot's commit, not `e3fa63b`, and the records
> re-judged are the new pilot's (`pilot_d10/` paths below are D10's, kept as written). D10's smoke verdict stands
> (P-193 (a)).

> **Changed 2026-12-19 (freeze rehearsal finding F2; `PROPOSAL` for the order, no decision changed):** the kept
> `verdict.py --mode smoke` re-judge of the PR2 records is **not run in this step**. It writes
> `pilot_r2/run/verdict_runs/`, and the freeze REST test `experiments/D36_pilot_report/test_pr2_report.py::
> test_live_pr2_partial_read_only` asserts that folder does not exist, so a re-judge here makes the step-13 freeze run
> fail. It runs in step 13, item 3, **after** the freeze tests, at the freeze commit (which is also where
> `PR2_RUNBOOK.md` section 4 places it). This step keeps the two zero-diff commands only; the `verdict.py` line below is
> left as the record of the D10-era plan. `tools/post_pr2.sh` refuses its freeze step if `verdict_runs/` already exists.

**Who:** A. **Duration:** 15-30 min (**UNVERIFIED**: no timing of `verdict.py` on 6 full records exists).
**Authorised by:** P-187 N-R3-6 a (runner, criteria and verdict code may change; the pilot records are re-judged;
controller paths must not change); P-188 R3-79 a (base `e3fa63b`, `src` = its `FROZEN_PATHS` entries).

```bash
OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B experiments/E9_scored_g4/verdict.py \
    experiments/E9_scored_g4/pilot_d10/run/results --mode smoke --trials experiments/E9_scored_g4/pilot_d10/trials.json
CP="experiments/D28_g4_planner/seq_tour.py experiments/D28_g4_planner/aim.py experiments/D28_g4_planner/aim_numbers.json experiments/D28_g4_planner/aim_numbers.sha256 experiments/D28_g4_planner/turn_log.py experiments/D26_handoff_pilot/handoff.py experiments/D26_handoff_pilot/signals.py
experiments/D26_handoff_pilot/tour.py experiments/D18_two_arm_m7/two_arm.py experiments/D18_two_arm_m7/layout.py
experiments/G3_env/diagnostics/squaring/fresh_check_b1c/fresh_run.py experiments/G3_env/diagnostics/squaring/sq_run.py
experiments/G3_env/diagnostics/squaring/offset_fix/of_run.py experiments/G3_env/diagnostics/rca_core_physics/rca_run.py
experiments/G3_env/residual/residual_arm.py experiments/G3_env/residual/g3_magnets.py experiments/E8_scored_g2/trials.py
src/rubiknetic/__init__.py src/rubiknetic/cube_physics src/rubiknetic/cube_logic
experiments/D17_real_holder_m7/hold.py experiments/D17_real_holder_m7/turn.py experiments/D16_free_core_m7/grip_probe.py
experiments/P2_robot_model/build_model.py experiments/E7_scored_m7/run.py experiments/E7_scored_m7/analyze.py
experiments/E5_scored_m5/run.py experiments/E5_scored_m5/analyze.py experiments/E4_scored_m4/run.py experiments/E1_scored/run.py
experiments/D8_alignment/d8_1b_stage1.py experiments/D8_alignment/magnets.py experiments/D10_m5_rest_diagnostic/d10_rest.py
experiments/D13_rest_slip_mechanism/d13_run.py experiments/D13_rest_slip_mechanism/d13_analyze.py
experiments/D11_rest_slip_count/d11_analyze.py experiments/ER9_anchored_core_layouts/er9g_run.py
experiments/ER9_anchored_core_layouts/er9g_layouts.py experiments/ER9_anchored_core_layouts/er9g_stats.py
experiments/ER9_anchored_core_layouts/er9g_scan.py experiments/ER9_anchored_core_layouts/er9g_replay.py
experiments/ER9_anchored_core_layouts/er9_probe.py experiments/ER9_anchored_core_layouts/er9_layout.py
experiments/ER7_core_magnet_rehearsal/er7_run.py experiments/ER7_core_magnet_rehearsal/er7_analyze.py"
git --no-optional-locks diff --name-only e3fa63b HEAD -- $CP       # must print nothing (R3-79 a)
git --no-optional-locks diff --name-only de6b231 HEAD -- $CP       # must print nothing (P-187 #14 a)
```

- **Controller-path list:** brief #14 / FRP 10.5 names `seq_tour`, D26 `handoff`, `signals`, `tour`, `two_arm`,
  `layout`, `fresh_run` "and its imports", and `src/rubiknetic` (= its three `FROZEN_PATHS` entries, R3-79 a).
  "Its imports" is taken here from the `run.py` `FROZEN_PATHS` comments ("imported by fresh_run.py" and onwards:
  `sq_run`, `of_run`, `rca_run`, `residual_arm`, `g3_magnets`, E8 `trials.py`): `INFERENCE`, to be confirmed at the
  freeze review. The checker uses the same list (`CONTROLLER_PATHS`).
- **Changed 2026-12-19 (`PROPOSAL`, user decision; branch `g4-launcher-fix`): 16 → 41 entries.** The list above
  now also holds the 25 frozen files that `layout.py` loads in the simulation worker and that the 16-entry reading of
  "its imports" missed: D17 `hold.py`, `turn.py`; D16 `grip_probe.py`; P2 `build_model.py`; and the `load_e7` chain
  (E7/E5/E4/E1 `run.py`/`analyze.py`, D8 `d8_1b_stage1.py`/`magnets.py`, D10, D11, D13, ER9, ER7). Source: the static
  import graph `tools/sim_import_graph.py` from `seq_tour.py` (`tools/test_sim_import_graph.py` fails if a reachable
  frozen file is missing from `CONTROLLER_PATHS`, and checks it against the frozen G4 coverage scan). D26 `tour.py`
  stays although `seq_tour.py` does not import it (brief #14 names it). **Effect on this step and on
  `tools/post_pilot_check.py`** (which uses the same list): the zero-diff rule is stricter, never looser. `FACT`
  (2026-12-19, read-only `git diff --name-only`): none of the 25 differs between `de6b231`, `e3fa63b`, `2276c24`
  (PR2 launch) and the heads of `main`, `g4-launcher-fix`, `g4-freeze-prep`, `g4-pr2-report`, `g4-d45-inject`,
  `g4-tour-gif`, `g5-perception-kickoff`, `g6-offline-tools`, so both diffs above still print nothing and the
  checker's controller-path row is unchanged for D10 and PR2. If the user keeps the 16-entry list, revert that commit
  (`git log --oneline -- tools/post_pilot_check.py` names it) and this CP block with it (a test keeps them equal).
- **Success:** `verdict.py` exit 0 (PASS; 1 = NOT PASSED/INCOMPLETE, 4 = INVALID/RERUN_REQUIRED, verdict.py
  docstring); it writes `pilot_d10/run/verdict_runs/VERDICT_<UTC>.{md,json}` (exclusive create), which A commits
  with the two diff outputs. Smoke mode skips `integrity.code_problems` (PF `integrity.py:400-405`), so the frozen
  paths changed by the merge do not make it INVALID. Both diffs empty (`FACT` at 07:30 UTC for `main`, PF,
  `g4-verdict-notes`, `g4-p188-gate`).
- **On failure:** a verdict that differs from step 3's smoke verdict goes to U (criteria changed between `e3fa63b`
  and the merge; it is expected for D8, now judged in `criteria.py` with `JUDGE_HANDOFF_POSE = True`). A non-empty
  controller diff: a new pilot is needed (P-187 N-R3-6 a; brief §2.7) — back to U.

## 8. Fill the PILOT markers of revision 3 (new file; not yet applied)

**Who:** A. **Duration:** ~15 min. **Authorised by:** P-187 N-R3-5 a (revision 3 applied after the pilot); P-188 O-2
(the tool refuses unless COMPLETE).

```bash
~/.venvs/rubiknetic/bin/python -B experiments/E9_scored_g4/fill_rev3_pilot.py \
    experiments/D36_pilot_report/results/d10_pilot_final.json \
    --out experiments/E9_scored_g4/PREREG_REV3_PILOT_FILLED.md --list-json experiments/E9_scored_g4/rev3_pilot_fill.json
```

- **Success:** exit 0; the stdout lists filled and unfilled keys. `field_presence` and `post_pilot_changes` are never
  filled by the tool (`fill_rev3_pilot.py` docstring): A fills them by hand (from the records' `online_decisions` /
  A7d fields and the step-4 DECISION_LOG row). The output names are a `PROPOSAL`; it must not lie in `pilot_d10/`.
- **On failure:** exit 2 = refused (state not COMPLETE, output exists, or path in `pilot_d10/`). Do not use `--draft`
  for the applied text.
- **Why not applied yet:** the candidate also has `⟦FILL⟧` markers for the merge commits, the D-3 result and the
  application date (cand. lines 37, 68, 219, 748, 1033, 1101), so the text is applied after steps 9-10 (addendum §4
  F → G). The task framing put "apply" before D-3; the addendum order is used here.

## 9. D-3 fault smoke tours (P-188 D-3 a)

**Who:** A prepares (plans, trial list, commit); **U runs** the compile and the tours in their terminal.
**Duration:** compile ~0.4 h on 3 workers (brief §2.3: 6 plans took 1598 s on 3 workers, `FACT`
`results/compile_pilot_d10_k8x56.json`); tours ~5-8 h serial (TF1 a whole tour ~2.5-3.3 h, TF2-TF5 stop at the fault
~0.5-1 h each; P-188 D-3, brief §2.3); outside the P-187 #18 cap. **Authorised by:** P-188 D-3 a (seeds 28135 TF1,
28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5, c1; plans recompiled with the final allowed set incl. the rank-8 gate;
`run.py smoke` at the code to be frozen; then `verdict.py --mode smoke`). Requires steps 6-7 done (code to be frozen,
gate merged).

1. **Compile the 5 plans** (draw seed = seed + 500000, r = 0; `run.py` `DRAW_OFFSET`):

> **Changed 2026-12-19 (launcher fix):** use the committed launcher `experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh`
> (refusals, compiler commit, `check_plans.py` gate; it runs `compile_batch.py` through `run_logged`, tag
> `k8-x568-sg10`): `bash experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh` from `/mnt/c/dev/Rubiknetic`, in
> the foreground. The manual form below (kept for reference) is changed from `| tee -a` to `run_logged`
> (Conventions); the script is preferred because its flags and tag are the tested ones.

```bash
cd /mnt/c/dev/Rubiknetic/experiments/D28_g4_planner && free -g && . /mnt/c/dev/Rubiknetic/tools/run_logged.sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RC=0; run_logged results/compile_smoke_d3.log ~/.venvs/rubiknetic/bin/python -B compile_batch.py \
    --seeds 528135,528137,528139,528141,528143 \
    --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 3 \
    --keep results/compiled/smoke_d3 --out results/compile_smoke_d3_k8x568.json \
    --note "G4 P-188 D-3 fault smoke plans; allowed = run + greedy ranks 1-4,7; 10 mm carry stand gate" || RC=$?
echo "compile exit $RC" | tee -a results/compile_smoke_d3.log
```

   `--exclude-ranks 5,6,8`, the tag and the gate default come from the **uncommitted** D39 draft (step 0):
   **UNVERIFIED** until `g4-p188-gate` is committed. Memory: D39 measured VmHWM 659 MB for one gated compile process
   (`INFERENCE`: 3 workers ≈ 2 GB plus the parent; start only with ≥ 4 GB available and nothing else running).
   **Success:** `compiled_ok` 5; each plan's meta has `carry_stand_gate_mm` 10.0 (D39 README). A plan that fails to
   compile: back to U (P-188 names fixed seeds; no replacement rule is decided for D-3).
2. **Trial list** `experiments/E9_scored_g4/smoke_d3/trials.json`, written by a small script modelled on
   `pilot_d10/make_trials.py` (**not written yet**): per seed, `exp` e.g. `D3F`, `tid` `s<seed>`, `hold` `c1`,
   `sequence` = `run.scramble_string(draw_seed)`, `plan`, `fault` TFk, `fault_op` =
   `scored_list.first_eligible_fault_op(scored_list.plan_kinds(...), fault)` (D7 rule, PF `scored_list.py:173-191`),
   `scored` false, `r` 0; config as the pilot except `seed_ranges` [[28135, 28143]] and `min_free_mem_gb` = the step-4
   value (`PROPOSAL`). `run.load_trials` must accept it (it checks the scramble, the plan binding and the fault-op kind,
   PF `run.py:260-344`). A commits the list and plans; the tree must be clean on frozen paths (PF refuses smoke starts
   otherwise, P-188 D-4 a).
3. **Run** (U, foreground, one command; one tour at a time, `workers` 1):

> **Changed 2026-12-19 (launcher fix):** the committed folder is `experiments/E9_scored_g4/fault_smoke_d3/` (not
> `smoke_d3/`). Preferred: its launcher, which refuses before `pilot_r2/logs/PILOT_DONE`, with a dirty tree or a
> frozen-path diff from the round-2 launch commit, and runs the start through `run_logged`:
> `bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh` (first start) and, only after a start ended with exit
> 3, `bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --resume`. Logs: `fault_smoke_d3/logs/start<k>.log`.
> The manual form below is changed from `| tee -a` + `PIPESTATUS` to `run_logged` (Conventions).

```bash
cd /mnt/c/dev/Rubiknetic && export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 && free -g
. tools/run_logged.sh && mkdir -p experiments/E9_scored_g4/fault_smoke_d3/logs
LOG=experiments/E9_scored_g4/fault_smoke_d3/logs/start1.log          # start<k>.log, k = number of earlier starts + 1
RC=0; run_logged "$LOG" ~/.venvs/rubiknetic/bin/python -u experiments/E9_scored_g4/run.py smoke \
    --trials experiments/E9_scored_g4/fault_smoke_d3/trials.json \
    --smoke-dir experiments/E9_scored_g4/fault_smoke_d3/run || RC=$?
echo "start1 exit $RC" | tee -a "$LOG"     # 0 complete, 2 refused, 3 interrupted (run.py docstring)
```

   Exit 3: resume with the same command (≤ 6 starts, `run.py` `MAX_STARTS`). The R3-59 audit-hook worker "riding on
   one of them" (brief §2.3; addendum R3-59): **UNVERIFIED** how it is invoked; A reads R3-59 before step 9.
4. **Judge:** `verdict.py experiments/E9_scored_g4/smoke_d3/run/results --mode smoke --trials experiments/E9_scored_g4/smoke_d3/trials.json`.
   **Success:** every fault record passes its S1-S6 and pre-fault criteria (P-187 #9 a, P-188 D-2 a, P-191). A commits
   records, `run_log.txt`, verdict run; the outcome fills cand. `⟦FILL: D-3 smoke result⟧`.
   **On failure:** a failing fault tour is a finding for U before the freeze (brief §2.3: the point of D-3 is to find
   fault-path bugs before the scored run).

## 10. Compile the scored list

**Superseded by `experiments/E9_scored_g4/patches/r4/RUN_CARD_PLANS_R4.md`** (2026-12-31). Do not use the command below: it has no `--note`, and the fill program refuses every plan made without it.

**Who:** A prepares; **U runs** the compile. **Duration:** ~2.3 h on 3 workers (`INFERENCE`, FRP 10.4) plus up to
+0.21 h modelled per draw from the gate (P-188 G-1 cost; that is tour time, not compile time). **Authorised by:**
sheet step 7; addendum §4 F; P-187 #11 a-#13 a, N-R3-8 a; P-188 G-1 c, G-4 a (compiler `atol` 1e-6), X-1 a; P-189.

- **Workers:** P-187 #15 a fixes concurrency 1 for **scored tours**, not for the compile. 3 workers is what FRP 10.4
  measured; with the gate ~0.66 GB per process (D39 VmHWM, `INFERENCE`), so 3 workers need ≈ 2 GB plus the parent.
  `PROPOSAL`: 3 workers, started only with ≥ 4 GB available and no tour or other MuJoCo job running; 2 if U runs other
  WSL work.

```bash
~/.venvs/rubiknetic/bin/python -B experiments/E9_scored_g4/scored_list.py --skeleton > /tmp/g4_scored_skeleton.json
# draws: clean 533000-533019, faults 533500-533509 (seed + 500000), replacements +1000 r (draft §3.3)
SEEDS=$(python3 -c "print(','.join(map(str, [*range(533000, 533020), *range(533500, 533510)])))")
cd experiments/D28_g4_planner && free -g && . /mnt/c/dev/Rubiknetic/tools/run_logged.sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RC=0; run_logged results/compile_scored_g4.log ~/.venvs/rubiknetic/bin/python -B compile_batch.py \
    --seeds "$SEEDS" --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 3 \
    --keep results/compiled/scored_g4 --out results/compile_scored_g4_k8x568sg10.json || RC=$?
echo "compile exit $RC" | tee -a results/compile_scored_g4.log
```

(Changed 2026-12-19: `run_logged` instead of `2>&1 | tee -a`, Conventions; a `Pool` worker orphaned by a crash would
otherwise hang the pipe. The allowed-set tag of the D-3 and round-2 compiles is `k8-x568-sg10`
(`fault_smoke_d3/compile_plans.sh`); `PROPOSAL`: use the same tag here so `check_plans.py`'s default accepts the
scored plans. **Decided (G7, ⟦FILL: DECISION_LOG row⟧):** `k8-x568-sg10`, the tag of the D-3 and round-2 compiles;
`check_plans.py`'s default and the filler's one-tag check (R10) accept it.)

- **Then (A):** fill the skeleton (sequence, plan, `fault_op` by D7, `min_free_mem_gb` from step 4; any skipped draw
  with its reason and r + 1 replacement) into `experiments/E9_scored_g4/scored_trials.json`. No filling script exists
  (**UNVERIFIED** tool; the skeleton's docstring says the compile step fills these fields).
  `python -B experiments/E9_scored_g4/scored_list.py experiments/E9_scored_g4/scored_trials.json` must exit 0 (rules
  R1-R9, D6 ≤ 5 %). `run.py scored --dry-run` cannot be used before the freeze (`FACT`: the FROZEN refusal comes
  before the dry-run branch, `run.py:967` vs `:976` on `main`, PF `run.py:1179` vs `:1195`); run it after step 13.
  Record the §3.4 seed search (cand. §10 item 4).
- **On failure:** D6 above 5 % stops the run design (draft §3.3 (4)): back to U.

## 11. Apply revision 3 to the draft (one commit)

**Who:** A applies; **U approves** the diff. **Duration:** 0.5-1 day. **Authorised by:** P-187 N-R3-5 a; addendum §4 G;
cand. "Applying" note (lines 11-15).

- Copy the step-8 file over `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`; fill every `⟦FILL⟧` (application
  date, pilot-results commit from step 5, merge commits from step 6, D-3 result from step 9, the post-pilot
  DECISION_LOG rows); keep the `⟦OPEN: N-R3-7 result⟧` (cand. line 1185; not blocking, P-187 N-R3-7 a) as an open
  item; delete the candidate note and Appendices Y-Z (Appendix A stays); delete every bracket whose option was not
  chosen. `grep -c "⟦" experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` must be 0 except the one N-R3-7 item.
- **Success:** one commit, U's approval quoted in the commit message or a DECISION_LOG row (**UNVERIFIED** which;
  M5 recorded each revision and review as DECISION_LOG rows, e.g. P-45..P-48).

## 12. Review rounds

**Who:** U + one reviewer per round; A revises. **Duration:** days (G2 needed 7 rounds, P-141; FRP 10.8).
**Authorised by:** sheet step 10. **Success:** a review "ACCEPTABLE AS IS" recorded in DECISION_LOG. **On failure:**
every change is a new revision of text or code; a controller-path change voids step 7 (new pilot, P-187 N-R3-6 a);
a compiler change voids step 10.

## 13. Freeze commit; freeze tests; zero-diff recorded

**Who:** **U approves** (DECISION_LOG row) and runs the tests; A makes the commit. **Duration:** freeze tests "about
3 h or more" (PF `tools/freeze_tests.sh` header), including the real-simulation selfcheck (~3 h, P-187 N-R3-4 a)
and every env-gated test (P-188 D-5 a; G3 tests "~10-25 min" each, brief §2.5). **Authorised by:** sheet steps 12-13;
P-187 #16 a, N-R3-4 a, N-R3-6 a; P-188 D-5 a, T-split, R3-79 a; P-190.

1. Freeze commit: `FROZEN = True` in `run.py`; final `FROZEN_PATHS` (sheet step 9); `scored_trials.json` registered;
   DECISION_LOG approval row.
2. Tests at that commit (U, foreground; logs go outside the repository by default):

```bash
cd /mnt/c/dev/Rubiknetic && free -g && bash tools/freeze_tests.sh --dry-run && bash tools/freeze_tests.sh
# default G4_SELFCHECK_RESULTS = pilot_d10/run/results, key D10/s28145 (PF tools/freeze_groups.py:60)
```

   (2026-12-19: the dry run now exits 1 on a `[MISSING]` precondition as well as on a collection problem, so the `&&`
   above stops before the ~3 h run; freeze rehearsal W9. For PR2 the selfcheck record is P-200 (3)'s: pass
   `G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r2/run/results G4_SELFCHECK_KEY=<key from post_pr2.sh>` until
   the freeze-edit proposal's E3A makes them the defaults.)
   **Order (F2, 2026-12-19):** nothing may write into `experiments/E9_scored_g4/pilot_r2/` before these tests have
   finished: `verdict_runs/` must not exist when they start (check: `ls experiments/E9_scored_g4/pilot_r2/run`).

3. Kept re-judge of the PR2 records, only **after** item 2 has finished (P-187 N-R3-6 a; moved here from step 7,
   finding F2): `$P -B experiments/E9_scored_g4/verdict.py experiments/E9_scored_g4/pilot_r2/run/results --mode smoke
   --trials experiments/E9_scored_g4/pilot_r2/trials.json` at the freeze commit; it writes
   `pilot_r2/run/verdict_runs/VERDICT_<UTC>.{md,json}` (exclusive create), committed with the freeze-test log. Exit 0
   PASS; a verdict that differs from the D36 report's smoke verdict goes to U (step 7 "On failure").

4. Zero-diff: the two `git diff --name-only` commands of step 7 with `HEAD` = the freeze commit; both empty. If empty,
   the `460cec1` regression and `indep_check` stand for the frozen code (P-187 #14 a); else both rerun (+~2 h).
5. A commits the freeze-test log, the re-judge's `verdict_runs/` files and the diff outputs (G2 precedent
   `E8_scored_g2/freeze_check_2026-11-28.log`).

- **Success:** `FREEZE TESTS RESULT: PASS` (four processes G1, G2, G3, REST incl. the D36 tests; 0 failed, 0 skipped).
- **On failure:** any skip or failure fails the freeze; fix, new freeze commit, rerun. **UNVERIFIED:** whether U wants
  the tests run before the `FROZEN = True` commit (a dry freeze) to avoid a second freeze commit.

## 14. Scored launch

**Who:** **U** launches and watches. **Duration:** ~78 h serial for 20 clean + 10 fault tours + 2 re-runs (sheet step
14), at most +6.4 h from the gate (brief §4), ≤ 6 starts; above 120 h for D10 plus scored the user is told the hours and the run
continues, without an exception (P-300, rule 6). **Authorised by:** the freeze row of step 13; P-186 (5) (foreground, own terminal); P-187 #15 a
(concurrency 1).

```bash
cd /mnt/c/dev/Rubiknetic && free -g
# G4_FREEZE_COMMIT = the freeze commit named in the step-13 DECISION_LOG row (the launcher refuses any other state)
G4_FREEZE_COMMIT=<freeze sha> G4_MEM_THRESHOLD_JSON=/tmp/pr2_mem_threshold.json \
    bash experiments/E9_scored_g4/run_scored.sh            # logs: experiments/E9_scored_g4/scored_logs/start<k>.log
# exit 3 (interrupted): read the last start<k>.log; a resume is U's decision:
# G4_FREEZE_COMMIT=<freeze sha> bash experiments/E9_scored_g4/run_scored.sh --resume     (≤ 6 starts)
```

(Changed 2026-12-19: `run_logged` instead of `2>&1 | tee -a` + `PIPESTATUS`, Conventions. A scored start that ends
by `os._exit` or an out-of-memory kill would otherwise leave the terminal hung on `tee`. **Decided (⟦FILL:
DECISION_LOG row⟧):** starts are made by `experiments/E9_scored_g4/run_scored.sh` (refusals, `run_logged`,
`scored_logs/start<k>.log`, explicit `--resume`) with the operator input `G4_FREEZE_COMMIT`; the bare command
above it is no longer used.)

- **Success:** `complete:` line; then `verdict.py experiments/E9_scored_g4/results --mode scored` plus the §7.6
  re-runs via `selfcheck.py rerun ... --as-runner-worker` (P-187 N-R3-3 a) for 33000 and 33001.
- **On failure:** refusals name their cause (dirty frozen path, memory, disk 5.0 GB, P-189); low memory waits up to
  6 h before a tour (P-186 (3)); a NOT PASSED is the G4 result (P-188 D-6 a).

## Not on the critical path

- D32 four-arm replay (P-187 N-R3-7 a): after the pilot when machine time allows; fills the one `OPEN` item.
- D37 resume (sheet §3 G-5): not on the G4 path.

## UNVERIFIED items (collected)

1. The G-1 c gate code and the exact compile flags (`--exclude-ranks 5,6,8`, tag) are uncommitted (step 0, 9, 10).
2. Which cand. §10 item 3 "Open" code items remain after PF (step 6).
3. `verdict.py` runtime on 6 full records; full-suite runtime outside G2 (steps 6-7).
4. The D-3 trial-list builder and the scored-list filler do not exist (steps 9-10); R3-59's audit-hook worker usage.
5. How revision 3's approval is recorded (step 11); whether freeze tests precede the `FROZEN = True` commit (step 13).
6. Whether a carry over the 0.10 mm RCA trigger blocks the freeze (step 3).
7. Finding F1's cause (resource-tracker overwrite) is an `INFERENCE`.
8. The fresh_run import closure in the controller-path list (step 7) is read from `FROZEN_PATHS` comments.
