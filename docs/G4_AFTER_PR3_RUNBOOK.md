# G4 after PR3: runbook for the pass and fail branches (PROPOSAL, nothing run)

**Status: procedure (`PROPOSAL`), not a decision.** Written 2026-12-22 (UTC) on branch `g4-post-pr3-plan` (from
`main` `1489cd0`) while the round-3 pilot PR3 (`experiments/E9_scored_g4/pilot_r3/`, seeds 28163-28172, c1 only,
10/10 rule) was compiling or running in the main tree. Static reading and read-only git only: no simulation, no
MuJoCo, no test run, nothing under `pilot_r2/` or `pilot_r3/` opened or written. It orders steps that decision-log rows
already authorise and names the row for each. Where no row authorises a step, or a tool is missing, it says so and
lists it in section 8 (gaps). Nothing here decides a user decision.

**Update 2026-12-22, written after PR3 launched (17:16:02Z, `main` `49cac47`) and before any PR3 record was read.**
The independent review `docs/REVIEW_AFTER_PR3_TOOLS_2026-12-22.md` (`516f786`) found the after-PR3 tools READY WITH
CHANGES. Its findings are answered one by one in `docs/RESPONSE_REVIEW_AFTER_PR3_TOOLS_2026-12-22.md`. The rulings
`experiments/D58_pr3_rca/PR3_RULINGS_BEFORE_READING.md` (`f526cb5`: V1-V4 on the verdict, R1-R7 on the pre-stated
readings) are implemented in the tools: V1, V3 and V4 make the mechanical reading UNDECIDABLE, V2 is printed wherever a
manual resume is offered, and R1-R7 are applied by `experiments/D58_pr3_rca/apply_rulings.py` beside the unchanged
checker. **Section 1.1 gives one ordered command list per outcome** (PASS, FAIL, INCOMPLETE, interrupted, INVALID).
Two decision rows are new since this runbook was first written: **P-217** (scored-run c1 fixes SC1_01 and SC1_02
join the freeze series, applied only at a freeze after a PR3 pass; item (3), the memory config, P13) and **P-218**
(PR3 runs alongside the user's `polypanda_integ` jobs; no other Rubiknetic MuJoCo job runs during PR3; PR3 wall-clock
figures are measured under contention; launch inputs `612fa6c`).

**Update 2, 2026-12-22, also written after PR3 launched and before any PR3 record was read.** The second independent
review `docs/REVIEW2_AFTER_PR3_TOOLS_2026-12-22.md` (`960fc48`, READY WITH CHANGES) and addendum 2 to the rulings
(`00780704`: **V5**, a run declared ended without `PILOT_DONE` never reads PASS; **V6**, a PENDING kill-and-resume
check, such as a start log without its exit line, reads UNDECIDABLE with the missing line named, while a check that
reads FAIL still fails PR3) are answered in `docs/RESPONSE_REVIEW_AFTER_PR3_TOOLS_2026-12-22.md` (section "Second
review"). Changes here: the run-ended declaration is tied to its run (row in the decision log, launch commit and time,
lapses on a later start); the readings step is the guarded wrapper `experiments/D58_pr3_rca/tools/readings_pr3.sh`
(no live run, only the two named markers; outputs named after the report); lists A and B commit the readings and the
brief before merge 2; the manual resume has an exact command (section 3.0). **Addendum 3 (`d5193258`, ruling V7),
also before any PR3 record was read:** a COMPLETE run with the re-judge AGREE, at least one failing tour and a
PENDING kill-and-resume check reads **FAIL** (P-212 (2) needs every tour to pass); the pending lines are still named
(`kill_resume_pending`, `reading_notes`, and in the brief). V6 (UNDECIDABLE) applies only when the pending check is the
only open point. V1, V3, V4 are checked first; V5 only blocks PASS.

**Update 3, 2026-12-22 evening, also written after PR3 launched and before any PR3 record was read.** The rehearsal
`docs/REHEARSAL_AFTER_PR3_2026-12-22.md` (branch `g4-r3-rehearsal`, `4253a8a7`) found blockers on the PASS path and
errors in this runbook (its sections 5.1, 6 and 7). Changes, each checked again in a throwaway clone
(`docs/REHEARSAL_AFTER_PR3_2026-12-22_PART2.md`):
- **Order.** SC1_01 moves to merge 2 (P1); SC1_02 stays after series S. The c1 rewrite (P12) is written and reviewed
  on a review branch that already carries S, and reaches `main` with S in the freeze commit; its last round copies
  the candidate over the frozen `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` (P13;
  `experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md` sections 2.0 and 2.8 on `g4-freeze-r3`).
- **Freeze commit.** Two test fixes FC1, FC2 (the `FROZEN = True` assumption in `tests/test_g4_verdict.py`; the 82 pin
  in `tools/test_post_pr2.py`) and every `⟦FILL⟧` left in code, with a checker (sections 2.6, 2.7 there).
- **Commands.** P6 with `--pilot-of-record PR3`; P9 with the acknowledged-use file taken from patch 01R and U's row
  before reading 1; P13's reading 2 with `--ack` and the compile summary as `--own`; F6 uses the replay checkout
  that already exists, and `--pr3-abandoned` when PR3 ended without `PILOT_DONE`.
- **Beside another project.** The launchers of D-3, D45, the compile and the scored run, and the replay queue, count
  every matching process of every project. A launcher filter limited to this project (P-218 (1)'s rule) and the
  compute-cap analysis are in `docs/PROPOSAL_LAUNCHER_PROJECT_SCOPE.md` (patches, not applied); the rows needed are
  drafted in `docs/ROWS_AFTER_PR3_DRAFT.md`.

**Update 4, 2026-12-22 late evening, also written after PR3 launched and before any PR3 record was read.** The
independent review `docs/REVIEW_FREEZE_FIXES_2026-12-22.md` (READY WITH CHANGES) found that the RB check of update 3
always fails in the real order, and other points. Changes, rehearsed again in the real order
(`docs/REHEARSAL_AFTER_PR3_2026-12-22_PART3.md`):
- **P12.** The review branch is made in its own worktree (`git worktree add`), never by a branch switch in the main
  checkout, which stays on `main` from P5 to P13 (D-3 and D45 run from it). RB = S + SC1_02 + FC1 + FC2 + FC3.
- **P13.** The RB check compares only the paths RB changes, requires that `main` has not touched the two PREREG
  files since RB^ and that the branch changed only those two, in one `&&` chain ending in the checkout. FC3 (P16's
  name check in a freeze-test group) is staged with FC1, FC2. `fill_check.py`, now strict (no `⟦` at all, `FROZEN`
  True, every frozen path present, the draft copied and naming PR3, every `P-<n>` of L1-L6 a real row), runs
  **before** the commit.
- **Rows.** O-5 A, F2 and the acknowledged seed-search entry are approved by reference in P-202 (2) (E2A, R33A, E9A),
  so P9 needs no separate row; F2 is re-confirmed by U with the compute-cap decision, which is settled before the
  freeze commit (option B, `tools/compute_cap_projection.py`; `docs/ROWS_AFTER_PR3_DRAFT.md` section 4b).
- **Launchers.** The project filter also keeps scratch-clone jobs (a clone of the repository, a project venv mapped or
  activated) and keeps a process whose map cannot be read; every launcher also refuses on any project process with
  libmujoco mapped (replays, pytest, the GIF recorder, orphaned spawn workers), and the name patterns are widened
  (LS1-LS4 regenerated; still proposals).
- **Memory value above 2.0** (section 4): P-217 (3) holds; the value changes only after S, and P10-P11 are re-run at P13.

**Update 5, 2026-12-22 night, also written after PR3 launched and before any PR3 record was read.** The reviewer's
closure check (same file, section "Closure check": 14 of 15 findings closed, N1-N8 open). Changes, the changed steps
rehearsed in a throwaway clone (`docs/REHEARSAL_AFTER_PR3_2026-12-22_PART4.md`):
- **Compute cap (N1, N2, N7).** Row 4b now says plainly that "stop and report" becomes "report and continue" even
  if 120 h stays, which changes P-187 #18 a, and asks the cap and F2 as two questions. The texts that still said
  "stop" (PREREG section 6, `run.py`'s log line, docstrings, `COMPUTE_CAP_H` and its test pin) are prepared patches
  with two variants (`FREEZE_COMMIT_EDITS.md` section 2.9: RW4A/FC4A for 120 h, RW4B/FC4B for a new value). The
  decision is a step in P12 and in the `freeze` STOP.
- **P4b (N2).** When LS1-LS3 are applied: after their row, after merge 2, before D-3 starts.
- **P13 (N3, N4).** The RB check is split: 3a **before** S (tracked tree clean, `main` has not touched RB's paths or
  the draft since RB^, the branch changed only the two PREREG files), 3b after S (nothing staged outside RB's paths
  and an explicit `FREEZE_ADD` list, nothing unstaged, RB's paths as in RB, then the checkout), and the staged-set
  check again before `fill_check.py`. Undo after a stop: `git reset --hard HEAD` (no history rewritten, untracked
  records untouched).
- **False refusals (N5, N6).** Kept fail safe; the LS1-LS3 refusal now also says that a viewer or a venv shell counts
  and how to clear it (P4b).
- **N8.** The old runbook's step 11 still says to keep the N-R3-7 marker; corrected in commit E (row E4).


Labels as `CLAUDE.md`: `FACT` (read from a file, script or git), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.
**Who:** **U** = the user (their own WSL terminal for every long MuJoCo job, P-186 (5)); **C** = the coordinator (the
assistant session); **R** = an independent reviewer (an AI assistant working alone, as for every earlier G4 review).

Sources read (all on `main` `1489cd0` unless a branch is named; P-215..P-218 on `main` `49cac47`):
`docs/DECISION_LOG.md` P-181..P-218;
`experiments/E9_scored_g4/pilot_r3/{README.md,PRELAUNCH_CHANGES.md,run_pilot.sh}`; `tools/post_pr3.sh`,
`tools/post_pr3_lib.py`; `docs/G4_ROUND3_CONFIRMATION_SHEET.md`; `docs/G4_POST_PILOT_RUNBOOK.md`;
`experiments/E9_scored_g4/{scored_list.py,run.py,verdict.py,selfcheck.py,plan_provenance.py}`;
`experiments/E9_scored_g4/fault_smoke_d3/*`; `experiments/D51_pr2_rca/*`; on `g4-freeze-r3` (`26ca8bb`):
`experiments/E9_scored_g4/patches/APPLY_ORDER_VARIANT_B.md`, `REVIEW_01R_INDEPENDENT.md`,
`docs/G4_SCORED_RUN_READINESS.md`, `experiments/E9_scored_g4/{fill_scored_trials.py,run_scored.sh,seed_search.py}`,
`tools/apply_freeze_patches.sh`; on `g4-freeze-prep`: `verdict.py`; on `g4-d45-inject`:
`experiments/D45_drop_injection/{run_stage0.sh,STAGE0_READINESS.md}`; on `g4-tour-gif`: `experiments/D50_tour_gif/`;
on `g4-pr2-rca`: `tools/after_pilot_queue.sh`, `experiments/D51_pr2_rca/AFTER_PILOT_FAIL_PATH.md`; on
`g4-optionA-dev`: `experiments/D57_optionA_dev/{README.md,DECISION_TABLE.md,run_candidate.sh,decide.py}`.

---

## Plain-language summary (one page)

PR3 is the third and last practice run before the G4 test is frozen. It has 10 tours, all using the one-layer
("c1") grip when arm B receives the cube, and it passes only if all 10 tours pass. What happens next depends on that
one result.

**When PR3 ends (either result).** The coordinator runs this branch's after-pilot script by its worktree path,
`bash /mnt/c/dev/Rubiknetic_wt_post_pr3/tools/post_pr3.sh` (`main` still has the older copy until merge 2; review
finding 2). It checks that the run has finished and writes the pilot report. It then has a second, independent tool
re-score every tour and gives a mechanical reading: PASS, FAIL, INCOMPLETE or UNDECIDABLE. The reading is UNDECIDABLE
unless the independent re-score agrees, the trials are exactly s28163-s28172 (c1, once each) and the run commit is
the launch commit (rulings V1, V3, V4). It is also UNDECIDABLE, never PASS, if the run never wrote `PILOT_DONE`
(ruling V5), and if the kill-and-resume check is still pending, for example because a start log lost its last line,
and nothing else has failed (ruling V6); if a tour has failed, a pending check does not matter and PR3 reads FAIL
(ruling V7). **The user accepts or corrects that reading** (P-212 (5)). The records are then
committed, and a decision-log row records the result, whatever it is. If the run was interrupted and never wrote
`PILOT_DONE`, the user records that in a row and the script is told so explicitly (section 1.1, list D); nobody writes
`PILOT_DONE` by hand.

**If PR3 passes (section 2), about 16 steps follow, in this order:**
1. The PR3 records, the readings and the brief are committed. Then six branches are merged: this branch first, then
   four waiting branches and the freeze-patch branch. The merged code is checked.
2. Five fault "smoke" tours run on the code that will be frozen: dropped grasps, a jammed turn, a gripper opening
   too early. Their launcher already takes PR3 as the pilot of record (`--pilot-of-record PR3`, `4d89df6`).
3. The drop-injection study, stage 0 (about 6 h on a quiet machine, 14 h on a busy one) and an optional tour GIF.
4. The 30 scored plans are compiled (20 clean tours, 10 with injected faults, all c1) and the scored trial list is
   built from them. Tools for this exist on `g4-freeze-r3` but have not been re-tested since the switch to c1-only
   scoring.
5. The pre-registration text is rewritten for c1-only and reviewed until a reviewer finds it acceptable as is. Then
   the freeze patches are applied, the freeze commit is made, and the freeze tests run (about 3 h).
6. The scored run: 30 tours, one at a time, in the user's own terminal. Then the two repeat runs and the verdict.

Machine time from a PR3 pass to the scored verdict is about **80-114 h**, roughly 86 h in the middle case (3.3-4.7
days of computing, serial). That excludes interruptions, waits for free memory, the optional GIF, and the human time
for review rounds; G2 needed 7 review rounds. Any G4 pass must be written with the phrase **"(c1 one-layer receives
only, narrowed after PR2)"** (P-211 (b)).

**If PR3 fails or ends incomplete (section 3).** No fourth round is allowed (P-209, P-210 (2)). PR3 is kept as a
negative result with PR2 and D10. A root-cause analysis follows from the records, and then the user decides the scope.
The remaining options are:
- stop G4 with a negative result;
- a statistical pass bar fixed in advance;
- a revised check in a new pre-registration;
- a further fix-and-pilot round, which needs a new amendment because P-209 forbids it today.

Meanwhile the replay queue prepared after PR2 (about 14-17 h) and the option-A development for the two-layer grip can
run, one MuJoCo job at a time. The root-cause tools from PR2 (D51) are hard-wired to PR2. Copies that take the pilot as a
parameter now exist for the record-only tables, for one replay preset (`experiments/D58_pr3_rca/tools/`, `6269bbc`)
and for the scope brief (`fill_brief.py --pilot PR3`, `d886854`, written after PR3 launched and before any PR3 record
was read); gap G-8 is partly closed. None has been run on PR3. The predictions for a PR3 failure analysis were committed on 2026-12-22 at 09:19:30Z,
before any PR3 record existed (`experiments/D58_pr3_rca/`, commit `b5c5f14`; gap G-9 closed).

**Main gaps (section 8):**
- (closed 2026-12-22, `4d89df6`) the D-3 launcher now takes the pilot of record explicitly (`--pilot-of-record PR3`);
- (closed 2026-12-22, `e90c5982`) `post_pr3.sh`'s merge list now includes the variant-B freeze branch and its patches;
- the scored tooling has not been re-tested under c1-only;
- (partly closed 2026-12-22, `6269bbc`, `d886854`) the D51 offline tables, a replay preset and the scope brief
  (`fill_brief.py --pilot PR3`) now take PR3. `check_predictions*` is not ported, by decision (the PR3 readings are
  `check_pr3_readings.py`'s). A PR3 replay still needs the launch-commit checkout and its blob table;
- three things are not fixed by any row: what a failed D-3 tour means, where D45 stage 0 sits relative to the freeze,
  and when the replays run on the pass branch;
- the README headline is already out of date.

---

## 0. Conventions

- Every command runs in the user's WSL Ubuntu-24.04 terminal unless marked **(PowerShell)**:
  `cd /mnt/c/dev/Rubiknetic`, `P=/home/fwdev/.venvs/rubiknetic/bin/python`, `export OMP_NUM_THREADS=1`. The launchers
  set these themselves. Git for the Windows-created main tree and its worktrees is Windows git.
- **One MuJoCo job at a time** (P-196; P-201 (3)). Every launcher named here refuses while another MuJoCo job runs.
  Long jobs run in the foreground of U's own terminal (P-186 (5) for the pilot and the scored run, and the D-3 and D45
  launchers say the same), never from a Claude Code background shell.
- A **STOP** is a user decision. **P-214** (2026-12-22) makes a recommendation the assistant states count as approved
  unless U objects; it is recorded with the status "APPROVED (USER STANDING APPROVAL, P-214)". Three kinds of step
  stay with U in this runbook:
  - steps that need U's own terminal;
  - the PR3 verdict acceptance (P-212 (5): "accepted or corrected by the user");
  - the scope decision (P-210 (2)).

  Gate sign-offs are reported to U before they are marked (P-214). Whether P-214 also covers the verdict and the scope
  decision is U's call (gap G-22).
- Machine times are labelled with their source. "Quiet" and "loaded" are the host-load cases of the D28/D45 wall
  models: load from other WSL jobs, including the other project, P-185 (3).

---

## 1. Common start: from `PILOT_DONE` to the accepted reading (both branches)

The walk is `tools/post_pr3.sh` of this branch, run by its worktree path from WSL (it works on the main tree and uses
its own `post_pr3_lib.py`; review finding 2). `FACT`: steps verify, report, rejudge, reading, derive, commit, scope,
merge2, postmerge, d3, d45, gif, freeze; it never decides, merges, commits, edits the decision log or starts a
simulation; it refuses at every call while a `run.py` / `seq_tour` / `run_pilot.sh` process is alive, and unless
`pilot_r3/logs/PILOT_DONE` exists or, for an interrupted or abandoned run, `--run-ended` is given with a valid
declaration (list D); exit 10 = a STOP, 2 = refused, 1 = a step failed. Below, `PP=/mnt/c/dev/Rubiknetic_wt_post_pr3/tools/post_pr3.sh`. Its PASS and FAIL walks ran end to end on synthetic
records in a throwaway clone (kit README "Dry run", 42 checks as expected, no MuJoCo model built). That is evidence
about the tooling only.

| # | Step | Who | Command | Machine time (source) | Precondition | Stop condition | Rows |
|---|---|---|---|---|---|---|---|
| S0 | PR3 has ended: `PILOT_DONE`, no process, start logs end `start1 exit 3` / `start2 exit 0` (after the 2026-12-23 crash: list F; `PILOT_DONE` alone is no proof, ruling V8) | C (read-only) | `ls experiments/E9_scored_g4/pilot_r3/logs/; ps -eo pid,etime,args \| grep -E 'run.py\|run_pilot.sh\|seq_tour' \| grep -v grep` (every tool that opens records repeats this check itself: `post_pr3.sh`, `readings_pr3.sh`, `apply_rulings.py`, `run_offline.sh`, `replay_pr3.py`) | seconds | the launcher has exited | a process still running: wait; `PILOT_DONE` absent: PR3 not ended | P-188 O-2; P-212 (2) |
| S1 | verify, report (`pr3_pilot_final`), rejudge (`verify_g4.py` against `g4_criteria_dump.py`) | C | `bash $PP` | report 45-203 s on ten PR2-shaped records (`FACT`, freeze rehearsal §3, cited in `G4_SCORED_RUN_READINESS.md`); re-judge minutes | S0 | rejudge disagreement → STOP `rejudge` (U decides; the script never resolves it) | P-212 (5); P-207 precedent (independent re-judge) |
| S2 | **STOP `reading`**: mechanical PASS / FAIL / INCOMPLETE / UNDECIDABLE in `experiments/D36_pilot_report/results/pr3_pilot_final_pr3_check.json` (UNDECIDABLE also under rulings V1, V3, V4) | **U** accepts or corrects | (printed by S1) | – | S1 | UNDECIDABLE: only the `commit` STOP follows (`--outcome UNDECIDABLE`); back to U | P-212 (2), (5); P-210 (1), (2); P-200 (1) rule; P-202 (1) |
| S3 | derive: `min_free_mem_gb` (section 4), selfcheck key (lowest-seed PR3 ledger line, `PR3/s<N>`), `fill_rev3_pilot.py` into new files | C | `bash $PP --from derive --name pr3_pilot_final --outcome <PASS\|FAIL\|INCOMPLETE>` | seconds | S2 accepted | INCOMPLETE: STOP `derive` (resume or abandonment, with V2; section 3.0) | P-212 (5); P-186 (2) |
| S4 | **STOP `commit`**, for every outcome (review finding 8): one commit, explicit `git add`, of `pilot_r3/run/results`, `pilot_r3/logs` (force-add), the D36 report and the walk's outputs (and the run-ended declaration, if any); the filled candidate in a separate commit; the PR3 decision-log row (outcome, failing tours and causes, MEM value, selfcheck key, post hoc c1 choice, P-203, the rulings V1-V4/R1-R7 made after launch) | C prepares and commits; U approves the row wording (P-214 may apply) | `bash $PP --from commit --name pr3_pilot_final --outcome <…>` prints the list | minutes | S3 | – | P-193 (e) (every pilot reported); P-210 (2) last sentence; P-211 (d) |

Every PR3 report states that the c1 restriction was chosen after all 10 PR2 records, the D51 RCA and the interim view
at 6 of 10 (P-203) had been read, and that PR2's c1 tours are not pooled with PR3 (P-210 last sentence; P-211 (d)).
The report names which exposure it uses (P-212 (7)). Until the freeze commit rewrites the pre-registration's hold
text, every PR3 report also discloses that this text contradicts `scored_list.py` (P-211 (e)).

### 1.1 Ordered command lists, one per outcome (written after PR3 launched, before any PR3 record was read)

All in WSL. `PP=/mnt/c/dev/Rubiknetic_wt_post_pr3/tools/post_pr3.sh`, `W=/mnt/c/dev/Rubiknetic_wt_post_pr3`,
`P=/home/fwdev/.venvs/rubiknetic/bin/python`, `R=experiments/D36_pilot_report/results`. Each STOP waits for U's
decision. "Readings" means F4's two commands (the pre-stated checker, then `apply_rulings.py`), which run on every
outcome with records, because every pilot is reported (P-193 (e)).

**A. PASS** (`PILOT_DONE` present; reading PASS; re-judge AGREE):
1. `bash $PP` (verify, report, rejudge, reading) → STOP `reading`; U accepts PASS.
2. `bash $PP --from derive --name pr3_pilot_final --outcome PASS` → STOP `commit`; C commits the records, logs, report
   and outputs; U approves the PR3 row.
3. Readings (F4: `bash $W/experiments/D58_pr3_rca/tools/readings_pr3.sh`) and the brief:
   `$P -B $W/experiments/D58_pr3_rca/tools/fill_brief.py --pilot PR3 ... --outcome PASS` (F5; `--readings` and
   `--rulings` together, or neither).
3a. Commit the readings and the brief on this branch BEFORE merge 2 (second review, finding 11), with Windows git and
   an explicit list: `git -C C:\dev\Rubiknetic_wt_post_pr3 add experiments/D58_pr3_rca/results/pr3_pilot_final_readings.json
   experiments/D58_pr3_rca/results/pr3_pilot_final_readings_ruled.json docs/G4_SCOPE_BRIEF_PR3.md`, commit, push.
   Merge 2 then carries them to `main`.
4. `bash $PP --from merge2 --name pr3_pilot_final --outcome PASS` → STOP `merge2`; merge `g4-post-pr3-plan` FIRST, then
   the five branches, T1-T3, SC1_01 (row SC1a), E4A/E7A, and last `g7-techreport-update` once its PR3 placeholders
   are filled (P1, P2).
5. `bash $PP --from postmerge --name pr3_pilot_final --outcome PASS` (refuses uncommitted controller-path changes;
   zero-diff against the launch commit; B01 in force), then the `d3`, `d45`, `gif` and `freeze` STOPs (P4-P13; the
   freeze STOP lists the review branch, S, SC1_02, FC1, FC2, the fill check and P-217 (3)), then P14-P16.

**B. FAIL** (`PILOT_DONE` present; reading FAIL; re-judge AGREE):
1. `bash $PP` → STOP `reading`; U accepts FAIL.
2. `bash $PP --from derive --name pr3_pilot_final --outcome FAIL` → STOP `commit`; commit; U approves the PR3 row.
3. Readings (F4: `readings_pr3.sh`), `run_offline.sh --pilot PR3` (F4), `fill_brief.py --pilot PR3 ... --outcome
   FAIL --readings ... --rulings ...` (F5).
3a. Commit the readings, the tables and the brief on this branch, as list A step 3a (the RCA works from committed
   files; no merge 2 follows a FAIL).
4. `bash $PP --from scope --name pr3_pilot_final --outcome FAIL` → STOP `scope` (end): RCA scope, then F6-F9 and U's
   scope decision.

**C. INCOMPLETE** (`PILOT_DONE` present, run state not COMPLETE; re-judge AGREE over the records that exist):
1. `bash $PP` → STOP `reading`; U accepts INCOMPLETE.
2. `bash $PP --from derive --name pr3_pilot_final --outcome INCOMPLETE` → STOP `derive`: U chooses (section 3.0).
   **V2: after an unplanned interruption and a manual resume PR3 cannot pass** (the kill-and-resume check fails, and
   that fails PR3, P-212 (2)); a resume can only complete the records.
3. Resume chosen: the manual resume (3.0, exact command there); do not commit this walk's outputs; then start again at
   list A/B/C with `--name pr3_pilot_final_2` (the readings step then takes `--name pr3_pilot_final_2` too, and its
   outputs carry that name). If the run had no `PILOT_DONE` (list D), the old declaration lapses with the new start:
   U records a new row and C runs `bash $PP --declare-ended P-<new row>` again once the resume has ended.
4. Abandonment chosen: U records it in a decision-log row P-<n>; `bash $PP --from commit --name pr3_pilot_final
   --outcome INCOMPLETE` → STOP `commit`; commit; readings (F4, with the explicit trial list of F4 if a record is
   missing or an exception record); brief (F5, `--outcome INCOMPLETE`).
5. `bash $PP --from scope --name pr3_pilot_final --outcome INCOMPLETE --abandon-row P-<n>` → STOP `scope` (end); then
   as list B step 4 (P-210 (2): "if PR3 fails or ends INCOMPLETE ... no fourth round").

**D. Interrupted, no `PILOT_DONE`** (Ctrl-C, a reboot or the reaper: `run_pilot.sh` writes `PILOT_DONE` only when it
ends by itself, `run_pilot.sh:138, 147`; a manual resume does not write it either). **Nobody writes `PILOT_DONE` by
hand.**
1. C checks that no `run.py` / `run_pilot.sh` / `seq_tour` process is alive (S0) and reports to U.
2. U decides: a manual resume (then, once it has ended, this list again from step 1) or the end of the run. The end is
   recorded in a decision-log row P-<n> (P-214 may apply to the recommendation; the decision is U's).
3. `bash $PP --declare-ended P-<n>`: refuses while a process is alive, if the process list cannot be read, if
   `PILOT_DONE` exists, or if P-<n> is not a row of `docs/DECISION_LOG.md`; writes the NEW file
   `$R/pr3_run_ended.json` in the main tree (never anything under `pilot_r3/`) with the launch commit, the launch
   time and the start state (STARTS lines, start logs), and exits. Every tool re-checks all of these each time; a
   later start (a resume) makes the declaration invalid (second review, finding 2).
4. Then list B or C (**ruling V5: a declared run never reads PASS**; records that would read PASS read UNDECIDABLE,
   list E), adding `--run-ended` to every `post_pr3.sh` call and to `readings_pr3.sh`; `D58_RUN_ENDED=<that path>` to
   `run_offline.sh`, and `--run-ended <that path>` to `replay_pr3.py`. `fill_brief.py` finds the declaration itself
   and checks that the check file names the same row. Every tool says in its output that the run ended without
   `PILOT_DONE`. The commit STOP adds the declaration to the commit.

**E. INVALID or another UNDECIDABLE reading** (smoke verdict INVALID or RERUN_REQUIRED, a section error, D8
NO_HANDOFF / NO_RECORDS, ruling V1, V3, V4, V5 or V6 (V6 only when no tour fails; with a failing tour, V7 gives
FAIL, list B), or `kill_resume 0` at launch):
1. `bash $PP` → STOP `reading` with `undecidable_why`; U reads the reasons. A tool fault: fix and re-report under a new
   `--name` (the old outputs are kept, never overwritten).
2. Otherwise: `bash $PP --from commit --name pr3_pilot_final --outcome UNDECIDABLE` → STOP `commit` (the end of the
   walk); commit; the row states `undecidable_why` and U's decision. Readings (F4) may be run and quoted; the brief
   generator refuses UNDECIDABLE, so the brief is written by hand and labelled so. What follows is U's decision.

**F. The 2026-12-23 crash and ruling V8** (`experiments/D58_pr3_rca/PR3_CRASH_EXCEPTION_BEFORE_READING.md`; this list
was written on 2026-12-23 after PR3's start 2 was killed at 00:57:19Z and before any PR3 record was opened, and revised
the same day after the independent review `docs/REVIEW_V8_TOOLS_2026-12-23.md` (`ff1df8c8`) and its closure check (`7e685880`), while start 3 ran; the
tools it names are `PROPOSAL` until the review's closure check). Start 2 wrote `PILOT_DONE` when it was killed
(`run_pilot.sh` writes it after every start), so `PILOT_DONE` does NOT mean that PR3 has ended. Every tool that took it
as the end (`post_pr3.sh` and `post_pr3_lib.py`, `readings_pr3.sh`, `apply_rulings.py`, `run_offline.sh` and
`pilot_cfg.py`, `replay_pr3.py`, `fill_brief.py`, `tools/compute_cap_projection.py`) now also requires
`run_ended.pilot_ended`: the highest `start<k>.log` has exactly one `start<k> exit N` line of its own, `STARTS.txt` has
no more starts than that, and no runner process is alive (`run_pilot.sh`; `run.py` with `pilot_r3/trials.json`; a
`multiprocessing` spawn / resource_tracker python whose parent is a runner or whose working directory is the
repository, whatever its parent). A viewer of `trials.json` is not a runner. The name for this walk is
**`pr3_pilot_final_v8`** (no earlier walk output exists; a second walk takes `pr3_pilot_final_v8_2`). In list A step 3a
and every later file list, the names carry this suffix (`pr3_pilot_final_v8_readings.json`, and so on).
1. Ended test (C, read-only; it reads only the start logs, the line count of `STARTS.txt` and `/proc`):
   `$P -B $W/experiments/D58_pr3_rca/tools/run_ended.py --pilot-ended /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/logs`.
   Exit 0 prints "PR3 ended: ..."; exit 3 prints what is missing, and for each live process its command line and what
   it is: a runner (wait), or a PR3 worker left over after a hard stop (report to U, who decides whether to stop it;
   never ignore it). Nothing is opened and nothing is written by hand. A start 4 (another unplanned stop): report to U;
   V8 does not cover it (item 5).
1b. **Start 3 died without its exit line** (terminal killed, reboot, WSL shutdown; step 1 keeps saying "no 'start3 exit
   N' line" and no runner is alive): this is a second event; **V8 does not cover it, it never reads PASS, and it goes
   back to the user**. The records are still reported (P-193 (e)). U records it in a decision-log row P-<n>; then
   `bash $PP --declare-ended P-<n>` (it refuses while a runner is alive or if the highest start log has its exit line;
   the declaration records `pilot_done_present: true` and `dead_start: 3`), and every later call takes `--run-ended`
   (`post_pr3.sh`, `readings_pr3.sh`),
   `D58_RUN_ENDED=/mnt/c/dev/Rubiknetic/experiments/D36_pilot_report/results/pr3_run_ended.json` (`run_offline.sh`; the
   full path, because it changes folder before its scripts check the file again), `--run-ended <that path>`
   (`replay_pr3.py`); `fill_brief.py` finds it itself. The reading is FAIL or INCOMPLETE (V8 pattern W4; V5 blocks
   PASS) with the note "V8 does not cover this; back to the user". Never write an exit line or `PILOT_DONE` by hand.
2. **Cause file: write it now, commit and push it as early as possible; the hard limit is the end of start 3** (closure
   check N5: start 3 prints one line per finished tour into `start3.log` and on the terminal, so results show long
   before it ends; nobody looks at that terminal or log before the cause file is pushed). The file holds the raw
   kernel-log lines and where they came from, never a typed status, size or share (`tools/v8.py` refuses unknown keys
   and reads process name, size and time from the raw lines itself). Steps (U, with administrator rights where marked;
   nothing here reads PR3's records or logs):
   a0. Preferred: U copies `/var/log/kern.log` (e.g. `sudo cp /var/log/kern.log /mnt/c/dev/v8_kern.log`; never into
      the repository) and step c uses `--kern-log /mnt/c/dev/v8_kern.log` instead of `--lines`: the tool copies only
      the out-of-memory events whose "Killed process" line falls within 5 minutes of 00:57:19Z (each with its process
      table) and the crash lines in that window, masks the host name, and copies nothing else (the repository is
      public; the log holds unrelated information). The syslog prefix gives the time with its own offset (the copy of
      2026-12-23 prints -08:00 although the shell shows EST: the offset is parsed, never assumed) and needs no clock
      correction; the classic prefix ("Dec 22 19:57:02") has none and needs `--local-offset` with the zone the log
      was written in; steps a and b are then not needed. `dmesg` (a, b) is the fallback only: its live log starts
      after the event here. **kern.log never holds WSL's `CaptureCrash` lines** (`FACT`, `0c645d44`: they have the
      facility "user"; rsyslog here sends only "kern" messages to kern.log), so a cause file built from kern.log
      alone does not show that there was no crash line, and `v8.py` says which log was searched (closure check of the
      crash rules, item 3). `/var/log/syslog` holds both kinds (`sudo cp /var/log/syslog /mnt/c/dev/v8_syslog.txt`;
      administrator rights; the WSL user is not in the group that may read it); its result goes into the exception
      file, read as fixed there (a CaptureCrash pid 2679074 or 2496291: internal; neither: "external confirmed"
      stands).
   a. Otherwise, raw lines of every out-of-memory event and every crash line, as printed (WSL keeps the kernel log in
      `dmesg`; `/var/log/kern.log` exists only if rsyslog runs):
      `sudo dmesg -T | sed -n '/invoked oom-killer/,/Killed process/p' > /mnt/c/dev/v8_kernel_lines.txt` (each event
      with its process table) and
      `sudo dmesg -T | grep -E 'segfault|traps:|general protection' >> /mnt/c/dev/v8_kernel_lines.txt`.
      With rsyslog: `sudo grep -E 'oom-kill|Killed process|segfault|traps:|general protection' /var/log/kern.log`
      (no `-n`: the time must stand at the start of each line; an "NNN:" prefix is accepted, any other is refused),
      then the process table above the matching kill. If neither holds 00:57Z (WSL restarted), the cause stays
      unconfirmed.
   b. Clock correction, `dmesg` only (`dmesg -T` prints local time from a clock that drifts, about 21 minutes slow here): write a
      mark at a known time, `echo "V8 clock mark $(date -u +%FT%TZ)" | sudo tee /dev/kmsg`, then `sudo dmesg -T |
      tail -1`; the offset is the printed time minus the UTC time in the mark, in seconds (local time included; for
      19:36 printed at 00:57Z it is -1260 - 5 h = -19260). State how it was found in `--clock-basis`.
   c. Write the file (refuses to overwrite; counts the ledger's lines only, never their content):
      `$P -B $W/experiments/D58_pr3_rca/tools/v8.py write-cause --lines /mnt/c/dev/v8_kernel_lines.txt
      --clock-offset-s <N> --clock-basis "<how>" --source "dmesg -T" --command "<the exact commands of a>"
      --read-by "<who>" --ledger /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run/results/LEDGER.txt
      --out $W/experiments/D58_pr3_rca/PR3_V8_CAUSE.json`. It prints the reading at once.
   d. Check it (any time, using nothing from PR3): `$P -B $W/experiments/D58_pr3_rca/tools/v8.py check-cause
      $W/experiments/D58_pr3_rca/PR3_V8_CAUSE.json`: "external confirmed", "unconfirmed" or "internal" with the reason
      and every kill line it read (exit 0 / 1 / 2; 3 unusable).
   e. Commit and push it on THIS branch (`g4-post-pr3-plan`, worktree `C:\dev\Rubiknetic_wt_post_pr3`) with Windows
      git at once; the push to GitHub is the outside record of the time. Windows line ends are accepted.
   The tools read it from the tree of `post_pr3.sh` / `fill_brief.py` and take its commit time from the main
   repository's ref `g4-post-pr3-plan`. `written_utc` and the commit time must both be earlier than the end of start 3
   (the time of `start3.log`), the commit not earlier than `written_utc`, and the file equal to the committed one (line
   ends aside); otherwise UNDECIDABLE "V8: cause settled after start 3 ended" (CAUSE_LATE). There is no later
   confirmation: a cause still "unconfirmed" when start 3 ends stays UNDECIDABLE and U decides (an interpretation of
   item 4; a strict reading would give V2's FAIL). Criteria (the user's, 2026-12-23), within 5 minutes either side of
   00:57:19Z after the stated clock correction:
   a worker-size line is a "Killed process" line of a python with total-vm at least 900,000 kB and oom_score_adj 0
   when printed (`FACT`, main session 04:25:54Z: start 3's tour worker VmSize 1,127,680 kB, RssAnon 603,308 kB,
   oom_score_adj 0; a helper of the other project killed later: total-vm 128,788 kB, anon-rss 420 kB, oom_score_adj
   1000);
   * **internal**: a worker-size line with more than 1.5 GB (anon-rss plus its swapped pages from the process table,
     when logged), or a python crash line (segfault, traps:, general protection);
   * **external confirmed**: a worker-size line with total-vm at most 1,500,000 kB and at most 1.5 GB (any smaller
     anon-rss: part of the worker may have been in swap), no python crash line, and other processes held most of the
     memory (from the kernel's process table logged with that kill, rss plus swapents of every row, otherwise from
     the main session's measurements before the crash, cited as such (00:49:04Z: 422 `polypanda_v43train` helpers,
     summed RSS 19,550 MB with shared pages counted repeatedly, PR3's worker 662 MB; 00:52:10Z: 561 helpers, 343 MB
     available, 2,578 MB swap free). The table lists names only (mostly `python`); the link to the other project rests
     on the count of 561 helpers at 00:52:10Z); several such lines: the one nearest before 00:57:19Z is used and all
     are listed;
   * **unconfirmed**: anything else: kills of helper-size processes only (the output says "only helper-size
     processes killed"), no kill in the window, a python of another size, the table showing the victim holding most.
   Crash words count only in raw kernel lines, never in notes. Match by name, size and time, never by process number:
   the kernel's numbering differs from the distribution's, so 2679074 will not appear.
3. `bash $PP --name pr3_pilot_final_v8` → STOP `reading`. The output shows the D36 report's own kill-and-resume FAIL
   ("D36 kill-and-resume check: FAIL (the D36 report, unchanged)") and the V8 decision of `tools/v8.py` beside it
   (`v8`, `v8_cause_sha256` and `5v8_kill_resume_after_v8` in `$R/pr3_pilot_final_v8_pr3_check.json`); every later STOP
   repeats the V8 note. Every later step (and a repeated `reading` step) recomputes the reading from its inputs and
   stops if the kept check file differs: a changed, removed or re-committed cause file, a changed report or start log
   (V8 review H1).
   * WAIVED (W1-W7 of `v8.py`: the two named items the only FAIL items; starts exactly 1-3, one exit line each; start 1
     exit 3, start 2 exit 3 with one BrokenProcessPool line, start 3 exit 0 with no INTERRUPTED line; start 3 at the
     launch commit and every start with a clean frozen tree; the ledger in the runner's own form: s28163 by start 2
     reconciled, s28164 by start 2, s28165-s28172 by start 3; every other reading item passes; cause "external
     confirmed" from the raw lines, committed before start 3 ended) →
     reading PASS: list A with `--name pr3_pilot_final_v8` in every `post_pr3.sh` call, `readings_pr3.sh --name
     pr3_pilot_final_v8`, and `fill_brief.py --pilot PR3 $R/pr3_pilot_final_v8.json --check
     $R/pr3_pilot_final_v8_pr3_check.json --outcome PASS` (the brief re-derives the V8 decision from the same cause
     file, refuses a check file that disagrees or names another cause file hash, and states the cause commit time and
     the ledger line count at writing).
   * CAUSE_NOT_CONFIRMED or CAUSE_LATE → UNDECIDABLE: list E with `--name pr3_pilot_final_v8`; U decides.
   * INTERNAL_V2 (cause internal) or NOT_APPLICABLE (any deviation, a start 4, a failing tour: V7) → FAIL: list B with
     `--name pr3_pilot_final_v8`.
4. Cap projection (P12): `$P -B $W/tools/compute_cap_projection.py --pilot PR3 --repo /mnt/c/dev/Rubiknetic --json
   <outside pilot_r3>`; its `lost_attempts` line says that s28165's first attempt is not counted (it has no record and
   no wall time; the s28165 record must come from start k >= 3).
5. Commit STOP (`--from commit --name pr3_pilot_final_v8 --outcome <...>`): the cause file is already committed on this
   branch (step 2); cite that commit. The V8 decision-log row (`docs/ROWS_AFTER_PR3_DRAFT.md` section 2, "PR3 crash
   exception (ruling V8)") goes into `docs/DECISION_LOG.md` in that commit, after PR3 has ended (step 1), directly
   after the rulings row and before the PR3 result row, with the V8 disclosure row (section 6). `main` is not changed
   before then. The merge 2 and freeze STOPs repeat the V8 note; the README line for a PASS under V8 is the one in
   section 5 marked V8. The brief and every PR3 report carry the disclosure (`fill_brief.py` section 4 writes it,
   with the strongest objection in plain words): the crash, the exception, that it loosens a rule after launch, that
   it was decided before any result was seen, and this project's own memory load.

Branches with the same "`PILOT_DONE` means ended" assumption, NOT changed here (listed for their owners; `FACT`, `git
grep` of the remote branches, 2026-12-23): (1) `g4-pr2-rca` `tools/after_pilot_queue.sh` (and its test): reads "a launch in `pilot_r3/logs` and
no `PILOT_DONE` there" as "PR3 is running"; since start 2 wrote `PILOT_DONE` it would read PR3 as ended while start 3
runs and could start its queued MuJoCo jobs beside it. (2) `g5-perception-kickoff` and `g5-plan-from-camera`
`experiments/D47_g5_perception/step18_render_plan.py` (and `tests/test_perception_step18_render_plan.py`): `PR3_DONE =
.../pilot_r3/PILOT_DONE` (not even `logs/`) decides "PR3 is not finished". (3) `main` `tools/post_pr3.sh` (an older copy;
the runbook runs this branch's copy by path) refuses only on a missing `PILOT_DONE` and the ps check. Not consumers:
`main`/`g4-round3-kit` `pilot_r3/run_pilot.sh`, `dryrun/dryrun.sh`, `test_kit.py` (they write the marker);
`g7-techreport-update` and `g6-offline-tools` name PR2's marker only. Until their owners add the ended test, none of
them may be run on PR3 before list F step 1 passes.

---

## 2. PASS branch (mechanical reading PASS, accepted by U)

Order: P-212 (6), i.e. P-201 (3) with "PR2" read as "PR3". The steps are merge 2, the D-3 smoke tours (before D45
stage 0, P-210 (3)), D45 stage 0, the freeze, and then the scored run. P-188 D-3 a places D-3 "after the pilot, before
the freeze" "at the code to be frozen". `APPLY_ORDER_VARIANT_B.md` row S applies the freeze series "after the D-3
smoke tours and D45 stage 0", and `post_pr3.sh` orders `d3`, `d45`, `gif` before `freeze`. P-212 (6)'s wording ("merge
2, the freeze, the D-3 smoke tours") reads as a list, not an order (gap G-21). This runbook follows P-188 D-3 a and the
tooling.

### 2.1 Step list

| # | Step | Who | Machine time (source) | Rows |
|---|---|---|---|---|
| P1 | Merge 2 and the variant-B tooling patches; tests | U approves (P-214 may apply); C merges and tests | ~0.5-1 h (pure test run 10.5 min for 17 files, `APPLY_ORDER_VARIANT_B.md` validation 7) | P-212 (6); P-201 (3); P-206; P-204 (1) |
| P2 | E4A then E7A as their own commit (runbook compile tag `k8-x568-sg10`; launcher `run_scored.sh`) | C | seconds | P-212 (6) (E4A/E7A join the freeze set) |
| P3 | Postmerge checks (read-only) | C | seconds | P-210 (2) (controller zero-diff against the PR3 launch commit) |
| P4 | Re-point the D-3 launcher to `pilot_r3` (tool gap G-1, **closed** `4d89df6`: `run_smoke.sh --pilot-of-record PR3`; nothing left to write) | C writes; R reads the diff | minutes | P-212 (6) ("`run_smoke.sh` re-pointed to `pilot_r3`") |
| P4b | Apply LS1-LS3 (launcher scope), only if its row is approved: after the row and merge 2, before D-3 | C | minutes (one test file) | the launcher-scope row (`docs/ROWS_AFTER_PR3_DRAFT.md` section 4) |
| P5 | D-3: compile 5 plans, trial list, commit | U runs the compile; C builds the list and commits | compile ~25-35 min (D-3 README, from the round-2 compile log: 424-863 s per plan, 3 workers) | P-188 D-3 a; P-199 (3); P-210 (3); P-201 (1) option B |
| P6 | D-3: 5 fault smoke tours, then verdict and D36 report | **U** (foreground) | tours ~4-7 h (D-3 README, `INFERENCE`); P-188 states 5-8 h | P-188 D-3 a, D-4 a; P-210 (3) |
| P7 | D45 stage 0 (20 trials + prefix check) | **U** (foreground) | 5.51 h quiet / 13.19 h loaded for the 20 trials (`STAGE0_READINESS.md` cost table); ~6 h / ~14 h with the prefix check (P-201 (2)) | P-201 (2); P-210 (3) (after D-3) |
| P8 | Optional: D50 tour GIF (PR2 s28158, c1) | U | ~2.5-3 h record + 15-25 min frames (`AFTER_PILOT_FAIL_PATH.md` overview); P-202 (1) "about 3 h" | P-202 (1) |
| P9 | Scored-block seed search, reading 1 (before compile) | U approves the act; C runs | ~3-4 min (`G4_SCORED_RUN_READINESS.md`: 2 min 43 s / 3 min 42 s) | P-183 D3 ("repeated and recorded"); P-187 #12 a |
| P10 | Compile the 30 scored draws (+ replacements) | **U** runs; C prepares | ~2.3-3.5 h on 3 workers (readiness §3: FRP 10.4 measured ~2.3 h; 18-20 min per compile → ~3.3 h); +~20 min per replacement draw | P-183 D2, D3, D6; P-187 #11 a-#13 a, N-R3-8 a; P-188 G-1 c, G-4 a, X-1 a; P-211 (a); P-212 (6) (E4A tag) |
| P11 | Plan gate and `scored_trials.json` fill (to a new file) and rules check | C | seconds | P-187 N-R3-8 a; P-188 X-1 a; P-183 D6 |
| P12 | Revision-3 text with the c1 rewrite; review rounds until ACCEPTABLE AS IS | C writes; R reviews; U approves | none (days of human time; G2: 7 rounds, P-141) | P-211 (e); P-212 (6); P-187 N-R3-5 a; row C8 (V3-12, before P13) |
| P13 | Freeze: apply series S, freeze commit, freeze row; plan provenance; seed search reading 2; freeze tests; zero-diff; then the kept re-judge of the PR3 records | C applies/commits; **U** approves the freeze row and runs the tests | provenance ~3.3 h (3 workers); freeze tests "about 3 h or more" incl. the ~3 h real-simulation selfcheck (`tools/freeze_tests.sh` header; P-187 N-R3-4 a) | P-212 (5), (6); P-187 #14 a, #16 a, N-R3-4 a, N-R3-6 a; P-188 D-5 a, T-split, R3-79 a (base now the PR3 launch commit, P-212 (5)) |
| P14a | Evidence recorder (WSL) and ledger beacon (Windows) started before the first scored start, kept running across resumes and P15's re-runs, stopped by a stop file after the last re-run; the beacon pushes sealed lines every 3 h and its secret is published after the run; never close the run's terminal or these two (section 2.2 P14a; tests in FREEZE_COMMIT_EDITS.md 2.10) | **U** starts them; C makes the `g4-scored-evidence` worktree; the tools arrive on `main` with `g4-freeze-r3` | run with the scored run and the re-runs | rows C5, C9 (`FREEZE_COMMIT_EDITS.md` 2.10, `g4-freeze-r3`) |
| P14 | `run.py scored --dry-run`, then the scored launch | C dry-run; **U** launches (foreground) | **55-74 h** without interruption (readiness "Machine time and disk"); `INFERENCE` from PR2's measured walls: ~57-59 h (section 2.2 P14) | freeze row; P-186 (3), (5); P-187 #15 a, #18 a; P-189 |
| P15 | §7.6 re-runs `G4-1/s33000`, `G4-1/s33001` | **U** | 4.8-6.2 h (readiness) | P-187 N-R3-3 a; P-188 X-2 b |
| P16 | Verdict, independent re-judge, report, decision-log row, VALIDATION_PLAN line, README/status (section 5) | C; U approves the row and the sign-off | minutes | P-211 (b); P-188 D-6 a; P-214 (sign-off reported first) |

### 2.2 Details

**P1 Merge 2.** Precondition: S4 committed; no MuJoCo job running; the 01R review result in hand. `FACT`:
`experiments/E9_scored_g4/patches/REVIEW_01R_INDEPENDENT.md` on `g4-freeze-r3` gives **APPROVE WITH CHANGES**.
- 01R, R3B, P206 and the E4A/E7A extraction are correct.
- H1: 03R did not apply on `main` after `1c72db6`. `main` `12eb1ab` ("so freeze patch 03R applies again") is the
  announced fix. `INFERENCE`: it resolves H1. Re-check this with `--check` in P13.
- F1/F2/F3/F5 are to be fixed in the freeze commit.
- The D-3 frozen-path pin (82 → 85) remains (gap G-6).

Commands, in the main tree, one at a time. The order is `APPLY_ORDER_VARIANT_B.md` rows M2, T1-T3, SC1a, E; the text
edits that go with them are in `experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md` (on `g4-freeze-r3`): section 4
(R4, `APPLY_ORDER.md`, with T3) and section 3 (E1-E3, with P2). After each merge, run the pure tests of
`POST_PR2_MERGE_PLAN.md` §9.6 **that exist at that point**: the plan itself and several of its tests reach `main` only
with later merges (`g4-postpilot-prep`). Its zero-diff base `2276c24` reads as the PR3 launch commit `49cac47` here
(P-212 (5); `FACT`: the controller diff `2276c24..49cac47` is empty, so both give the same result today).
```bash
# (PowerShell or Git Bash, Windows git; the commands post_pr3.sh's merge2 STOP prints)
git -C /c/dev/Rubiknetic merge --no-ff g4-post-pr3-plan    # FIRST (review finding 2): post_pr3.sh, run_smoke.sh --pilot-of-record, D58
git -C /c/dev/Rubiknetic merge --no-ff g4-freeze-prep
git -C /c/dev/Rubiknetic merge --no-ff g4-d45-inject
git -C /c/dev/Rubiknetic merge --no-ff g4-tour-gif
git -C /c/dev/Rubiknetic merge --no-ff g4-postpilot-prep
git -C /c/dev/Rubiknetic merge --no-ff g4-freeze-r3        # APPLY_ORDER_VARIANT_B.md row M2 (in post_pr3.sh's list since gap G-2 was closed)
# T1, T2, T3 in order, each `git apply --check` then `git apply --index`, own commit (APPLY_ORDER_VARIANT_B.md):
#   experiments/E9_scored_g4/patches/R3_apply_freeze_patches.patch           sha256 dc8fd1c6...0357
#   experiments/E9_scored_g4/patches/R3B_apply_freeze_patches_01R.patch      sha256 ecd821f9...5d79
#   experiments/E9_scored_g4/patches/P206_release_09_from_awaiting_review.patch  sha256 22fb76a7...caccd
# SC1a (moved here from the freeze commit, rehearsal 2026-12-22 blocker 4; amends P-217's wording, row drafted in
# docs/ROWS_AFTER_PR3_DRAFT.md): own commit, so the fill tool's tests are green for P1's test run and for P11
#   experiments/E9_scored_g4/patches/scored_c1/SC1_01_fill_scored_trials_c1.patch   sha256 04f70eeb...4f99
# last, docs only, once its ⟦PR3: …⟧ placeholders are filled on its own branch (rehearsal section 3.1; it also merges
# cleanly first): git -C /c/dev/Rubiknetic merge --no-ff g7-techreport-update
```
Do not merge `g6-offline-tools` or `g5-perception-kickoff` yet (P-201 (3): after the G4 freeze). The re-test of the
scored tooling under c1-only belongs here, run by C with the MuJoCo import guard as in the rehearsals:
`experiments/E9_scored_g4/test_fill_scored_trials.py`, `test_run_scored.py`, `test_seed_search.py`,
`test_pr2_mem_threshold.py`. These ran before B01 and are not in the 01R validation's 17-file set (gap G-7).
`FACT` (rehearsal part 2): series S touches neither file of SC1_01, S applies after it, and the tree after S + SC1_02
equals the old order's. Stop condition: a merge conflict, or any test failure → U (the D-3 pin holds until S).

**P2 E4A / E7A.**
`git apply --check` then `git apply --index experiments/E9_scored_g4/patches/E4A_allowed_tag_sg10_runbook_launcherfix.patch`,
then E7A (SHA-256 `d88bda2b…4164`, `f2a22a66…ad43`), committed together. They change only
`docs/G4_POST_PILOT_RUNBOOK.md` (not frozen). They must precede P10, because E4A sets the compile command
(`APPLY_ORDER_VARIANT_B.md` note E). In the same commit make edits E1-E3 of `FREEZE_COMMIT_EDITS.md` section 3: E1 and
E3 fill the two `⟦FILL: DECISION_LOG row⟧` with P-212 (6); **E2** replaces `/tmp/pr2_mem_threshold.json` in the scored
launch command with `/mnt/c/dev/Rubiknetic/experiments/D36_pilot_report/results/pr3_pilot_final_mem_threshold.json`.

**P3 Postmerge.** `bash tools/post_pr3.sh --from postmerge --name pr3_pilot_final --outcome PASS` (after merge 2 the
main tree's copy is this branch's). It checks that `verdict.py` has `--run-stopped` (g4-freeze-prep merged), that
`freeze_groups.py list` exits 0, that `scored_list.SCORED_HOLDS == ("c1",)`, that `git status --porcelain --
<CONTROLLER_PATHS>` is empty (refused otherwise; review finding 7), and that `git diff --name-only <PR3 launch> HEAD --
<CONTROLLER_PATHS>` is empty. Stop condition: a non-empty controller diff voids PR3 as pilot of record (P-210 (2)) → U.

**P4 D-3 re-pointing (gap G-1, closed 2026-12-22 in `4d89df6`: `run_smoke.sh` takes `--pilot-of-record PR<N>`,
required, no default, mapped to `pilot_r<N>/logs`; run it as `run_smoke.sh --pilot-of-record PR3`. The text below is
the state before the fix.)** `FACT`: `fault_smoke_d3/run_smoke.sh` hard-codes
`R2L=experiments/E9_scored_g4/pilot_r2/logs` (line 58) for both the `PILOT_DONE` check and the frozen-path base. Its
`frozen_check.py --base` help names the round-2 launch commit. `pilot_r3/run_pilot.sh` writes the same
`head <sha>` line format (line 131), so the change is the path and the messages. `run_smoke.sh` is not a frozen path.
The current `ALLOWED_TO_DIFFER` list covers the seven frozen files `g4-freeze-prep` changes. `INFERENCE`: merge 2 adds
no other frozen-path change against the PR3 launch commit, because B01 was committed before launch. P3's output
confirms it. Commit the change with any test update. **No patch exists; C writes it, and nothing is invented beyond
the path swap.**

**P4b Launcher scope (only if the launcher-scope row is approved, `docs/ROWS_AFTER_PR3_DRAFT.md` section 4; review
closure check N2).** After that row and after merge 2, **before D-3 starts** (P5), so that every later launcher uses
the same rule; C applies, on `main`, in its own commit:
```bash
(cd tools/launcher_scope && sha256sum -c SHA256SUMS)                       # 4 x OK
for p in LS1_fault_smoke_d3_project_only LS2_d45_run_stage0_project_only LS3_run_scored_project_only; do
  git apply --check tools/launcher_scope/$p.patch && git apply --index tools/launcher_scope/$p.patch || break; done
$P -B -m pytest -q experiments/E9_scored_g4/test_run_scored.py               # 32 passed in the rehearsal (one job, >= 4 GB)
git commit -m "launcher scope LS1-LS3 (row P-<n>)"
```
LS4 (the replay queue) is applied on `g4-pr2-rca` in the same session; it only matters on the FAIL path. From then on
a launcher refuses only on this project's processes. False refusals stay possible and fail safe (closure check N5,
N6): a viewer such as `less run_scored.sh` or `tail -f` on a D45 log, `rg pytest docs`, or a shell (even another
project's job) started with the project venv active. The refusal lists each process by pid and command line and says
to close it or deactivate the venv; do that, then start again. The filter is not loosened for these cases.

**P5 D-3 compile and list** (D-3 README "Before launch"; tools on `main`):
```bash
bash experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh        # U; refuses: other MuJoCo job, < 4 GB, existing outputs, dirty compiler paths
$P -B experiments/E9_scored_g4/fault_smoke_d3/make_trials.py          # C; JSON only
$P -B experiments/E9_scored_g4/run.py smoke --trials experiments/E9_scored_g4/fault_smoke_d3/trials.json \
    --smoke-dir experiments/E9_scored_g4/fault_smoke_d3/run --dry-run
```
Success: `COMPILED_OK 5 / 5`, `check_plans exit 0`. C reviews `trials.json`, `plan_summary.json` and
`compile_provenance.json`, then commits the folder, the plans (`experiments/D28_g4_planner/results/compiled/smoke_d3/`),
the summary and the log with explicit paths. Stop condition: a plan fails to compile, fails the gate, or has no
eligible fault op → U. D-3 has no replacement rule (runbook step 9 (1)).

**P6 D-3 run** (U, foreground):
```bash
bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --pilot-of-record PR3   # exit 3: read logs/start<k>.log; U decides --resume (≤ 6 starts)
$P -B experiments/E9_scored_g4/verdict.py experiments/E9_scored_g4/fault_smoke_d3/run/results \
    --mode smoke --trials experiments/E9_scored_g4/fault_smoke_d3/trials.json
OMP_NUM_THREADS=1 $P -B experiments/D36_pilot_report/report.py experiments/E9_scored_g4/fault_smoke_d3/run/results \
    --logs experiments/E9_scored_g4/fault_smoke_d3/logs --trials experiments/E9_scored_g4/fault_smoke_d3/trials.json --name d3_fault_smoke
```
Success: every fault record passes its S1-S6 and pre-fault criteria (P-187 #9 a, P-188 D-1 a, D-2 a). The run state
must be COMPLETE: 5 records, each with a ledger line. Stop condition: a failing fault tour is a finding for U before
the freeze. **No row says what follows** (gap G-10). A fix under the 41 controller paths voids PR3 (P-210 (2)), and
P-209 forbids a fourth round. C commits records, logs, the verdict run and the report. D-3, resumes included, must end before series S: its
`frozen_check.py` refuses after S (rehearsal section 4). Without `--pilot-of-record PR3` the launcher prints its usage
and exits 2.

**P7 D45 stage 0** (U, foreground; launcher arrives with merge 2):
```bash
bash experiments/D45_drop_injection/run_stage0.sh --approval P-201          # dry-runs, A05 prefix check, A03-A12, C0 sweep
bash experiments/D45_drop_injection/run_stage0.sh --approval P-201 --from <TRIAL>   # only after a reviewed stop
```
`FACT`: the script refuses on any of these:
- the approval row does not mention D45 (P-201 does);
- `tools/run_logged.sh` is absent;
- `pilot_r2/logs/PILOT_DONE` is absent (it exists);
- tracked changes;
- another MuJoCo job.

It stops at the first nonzero exit, and a prefix-check mismatch stops the series before any fault trial. Items 3-5 of
DESIGN §9 are not approved, the thresholds are not re-tuned, and negative results are kept (P-201 (2)). Whether D45
must precede the freeze or the scored run is not fixed by any row (gap G-11). Moving it after the scored verdict
would take 6-14 h off the critical path.

**P8 GIF (optional).** Not on the critical path. The queue on `g4-pr2-rca` also contains `gif_record` / `gif_frames`.
Run it in one place only.

**P9 Seed search, reading 1** (tool `seed_search.py` arrives with merge 2). `--rmax` and the acknowledged entry are
U's (readiness G1). The acknowledged-use file `experiments/E9_scored_g4/seed_search_ack.json` (one entry: the
planner-only D35 file `gate_cost.json`, draws 533000-533999) is added by patch 01R, so it exists only after series S
(P13). The entry is already approved: P-202 (2) (user, 2026-12-19) approved the recommended freeze-edit set, which
includes E9A, this acknowledged entry (review of the freeze fixes, finding 7; it fills the file's `FILL: DECISION_LOG
row` at the freeze as "P-202 (2) (E9A)", `FREEZE_COMMIT_EDITS.md` 2.6 L6), so no separate row is needed before
reading 1. C takes the file out of the patch, unchanged, to a folder outside the repository:
```bash
L=<log dir outside the repository>
awk '/^\+\+\+ b\/experiments\/E9_scored_g4\/seed_search_ack.json/{f=1; next} f && /^diff --git/{exit} f && /^@@/{next} f {print substr($0, 2)}' \
    experiments/E9_scored_g4/patches/01R_appendix_B_recommended_set_variant_b.patch > $L/seed_search_ack_01R.json
git hash-object $L/seed_search_ack_01R.json      # must print fe53489..., the blob the patch names (index 0000000..fe53489)
$P -B experiments/E9_scored_g4/seed_search.py --seeds 33000-33999 --rmax <U> --ack $L/seed_search_ack_01R.json \
    --git '/mnt/c/Program Files/Git/cmd/git.exe' --out $L/seed_search_precompile.json
# exit 0 PASS, 1 FAIL; --git: the main tree was made by Windows git (path from seed_search.py's docstring; it exists:
# git version 2.55.0.windows.5, read 2026-12-22)
```
No `--own` here: no artifact of the block exists before the compile. Stop condition: a STRONG hit → U. `FACT`
(rehearsal part 2, fake block): the extraction reproduces blob `fe53489`, and the search accepts the file.

**P10 Scored compile** (U; the E4A command of `docs/G4_POST_PILOT_RUNBOOK.md` step 10). Run it only with ≥ 4 GB
available and no other MuJoCo job:
```bash
$P -B experiments/E9_scored_g4/scored_list.py --skeleton > <log dir>/g4_scored_skeleton.json   # all 30 trials hold c1 (B01)
SEEDS=$(python3 -c "print(','.join(map(str, [*range(533000, 533020), *range(533500, 533510)])))")
cd experiments/D28_g4_planner && free -g && . /mnt/c/dev/Rubiknetic/tools/run_logged.sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RC=0; run_logged results/compile_scored_g4.log $P -B compile_batch.py \
    --seeds "$SEEDS" --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 3 \
    --keep results/compiled/scored_g4 --out results/compile_scored_g4_k8x568sg10.json || RC=$?
echo "compile exit $RC" | tee -a results/compile_scored_g4.log
```
`FACT`: `compile_batch.py` has `--seeds --k --exclude-ranks --allowed-tag --workers --keep --out --note --n --length`.
A skipped draw is replaced in order with draw seed + 500000 + 1000 r. The filler (P11) exits 3 and names the
replacement draws to compile. Disclosed (§3.3 (2)): whoever writes the list sees every compiled scored plan before
the freeze; no scored plan is simulated before the scored run.

**P11 Plan gate, fill, rules check** (C; JSON only):
```bash
$P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds 33000-33019,33500-33509 \
    --plans experiments/D28_g4_planner/results/compiled/scored_g4 --out <log dir>/scored_plan_check.json   # [--replace SEED=R:REASON]
PYTHONPATH=src $P -B experiments/E9_scored_g4/fill_scored_trials.py --seed-list <log dir>/g4_scored_skeleton.json \
    --plans experiments/D28_g4_planner/results/compiled/scored_g4 \
    --summary-json experiments/D28_g4_planner/results/compile_scored_g4_k8x568sg10.json \
    --compiler-commit <40-hex> --min-free-mem-gb <section 4 value> --out <new file> [--report <file>]
$P -B experiments/E9_scored_g4/scored_list.py <new file>      # exit 0 required: R1-R10, D6 <= 5 %
```
Stop conditions:
- D6 above 5 % → U, before the freeze (P-183 D6). `FACT`, readiness G3: with 30 trials one skipped draw is admitted
  (1/31) and two stop the freeze (2/32).
- A plan-gate failure (G1-G5) → U. Whether a failure skips the draw or stops the freeze is open item O-4, which
  readiness recommends deciding with E1C (in Appendix B, hence 01R).

The filled list is copied to the registered path `experiments/E9_scored_g4/scored_trials.json` (a frozen path) only
in the freeze commit (readiness M2).

**P12 Revision 3 and reviews.** Not on `main` before S: a PREREG edit before series S makes S refuse (rehearsal
blocker 2; even a one-line edit made before S gives `01R` refused, exit 2), and S may only reach `main` after D-3 and
D45. So C makes a review branch that already carries S (`FREEZE_COMMIT_EDITS.md` section 2.0), **in its own
worktree**, with Windows git in Git Bash, never by a branch switch in the main checkout (review of the freeze fixes,
finding 2: D-3 and D45 run from the main checkout between P5 and P13; the runner's spawned tour processes import
`run.py` from disk, S changes it, and `frozen_check.py` refuses after S):
```bash
git -C /c/dev/Rubiknetic worktree add /c/dev/Rubiknetic_wt_rev3_rewrite -b g4-rev3-rewrite main    # after merge 2
cd /c/dev/Rubiknetic_wt_rev3_rewrite
bash tools/apply_freeze_patches.sh --check --selfcheck-key PR3/s<N> && bash tools/apply_freeze_patches.sh --selfcheck-key PR3/s<N>
# SC1_02, FC1, FC2, FC3: each SHA-256 (APPLY_ORDER_VARIANT_B.md), git apply --check, git apply --index; then
git commit -m "series S + SC1_02 + FC1-FC3 on the review branch (not the freeze)"            # = RB
```
RB has one definition: S + SC1_02 + FC1 + FC2 + FC3 on `main`'s tree of that day (RB^). The main checkout stays on
`main` from P5 to P13. All PREREG work is committed on that branch. C writes and R reviews, in rounds until
ACCEPTABLE AS IS:
- the c1 rewrite of `PREREG_REV3_CANDIDATE.md` (`PRELAUNCH_CHANGES.md` B1-B8, as P-211 (e) lists);
- the `⟦PILOT:…⟧` placeholders, pointing to PR3 / `pr3_pilot_final`;
- the D-3 result;
- the post-PR3 rows;
- the last round: the candidate copied over `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`, the only frozen
  PREREG file, with the clean-up of the old runbook's step 11 (`FREEZE_COMMIT_EDITS.md` section 2.8); R reads the draft.

A compiler change voids P10. A controller-path change voids PR3 (P-210 (2)). Can overlap P5-P11 in calendar time.

**Cap decision (row 4b; review closure check N1, N2), before the branch's first round.** Once `PILOT_DONE` exists, C
runs `$P -B tools/compute_cap_projection.py --pilot PR3` (aggregates only; the rule reads `total_high_unrounded_h`)
and commits its output with row 4b. U answers two questions: Q1, the cap rule and its value ("report and continue",
which changes P-187 #18 a even if 120 h stays), and Q2, F2. If Q1 is approved, the branch's **first** round is RW4A
(120 h) or RW4B filled with the value (`FREEZE_COMMIT_EDITS.md` section 2.9), and FC4A or FC4B goes into the freeze
commit at P13. If not, neither is applied and P-187 #18 a stands (stop and report at 120 h).


**Stored cube states (row C8; V3-12 of the G6 draft), before and in the branch's first round. PASS path only.** C records row
C8 (`FREEZE_COMMIT_EDITS.md` section 2.10, on `g4-freeze-r3`; P-214: recorded only, the user has not answered on it) in
`docs/DECISION_LOG.md`. Then, on the review branch after RB and after RW4A or RW4B if used, C applies
`experiments/E9_scored_g4/patches/freeze_commit/RW8_prereg_limitation_18_stored_state.patch` (SHA-256 as in section 2.10,
`git apply --check`, `git apply --index`) and fills `⟦FILL: stored-state row⟧` with the number of row C8. This depends
neither on RW7 nor on U's answer to rows C1-C4 and C6. Stop condition: no freeze (P13) while row C8 is missing in the log or
limitation 18 in the draft.

**P13 Freeze** (the `freeze` STOP of `post_pr3.sh`, which prints the key). The edit list is
`experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md` (on `g4-freeze-r3`, merged at P1): sections 2.0-2.8 here,
section 3 at P2, section 4 at P1. On `main`, after D-3 and D45:
```bash
# section 2.0 step 3 (review findings 1, 11; closure check N3, N4). Rows (P9, cap, freeze) and D-3/D45 records are
# committed first. 3a runs first, on a clean tracked tree, before the series; 3b after it; one shell throughout.
RB=<the review branch's base commit>
CAND=experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md; DRAFT=experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md
FREEZE_ADD="$DRAFT experiments/E9_scored_g4/scored_trials.json experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py experiments/D28_g4_planner/results/compiled/scored_g4 experiments/D28_g4_planner/results/compile_scored_g4_k8x568sg10.json"
# 3a, before S:
RBP=$(git diff --name-only "$RB^" "$RB") && [ -n "$RBP" ] &&
git diff --quiet && git diff --cached --quiet &&
git diff --quiet "$RB^" HEAD -- $RBP $DRAFT &&
git diff --quiet "$RB" g4-rev3-rewrite -- . ":(exclude)$CAND" ":(exclude)$DRAFT" &&
echo "before S: OK"
bash tools/apply_freeze_patches.sh --check --selfcheck-key PR3/s<N> && \
bash tools/apply_freeze_patches.sh --selfcheck-key PR3/s<N>            # stages 01R 02 03R 04-09, never commits
# P-217 (2): SC1_02 after series S (SC1_01 is already in, row SC1a at P1); then FC1, FC2 (FREEZE_COMMIT_EDITS.md 2.7);
# each SHA-256 first (APPLY_ORDER_VARIANT_B.md), then --check, then --index:
git apply --check experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch && \
git apply --index experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch
git apply --check experiments/E9_scored_g4/patches/freeze_commit/FC1_test_g4_verdict_frozen_flag.patch && \
git apply --index experiments/E9_scored_g4/patches/freeze_commit/FC1_test_g4_verdict_frozen_flag.patch
git apply --check experiments/E9_scored_g4/patches/freeze_commit/FC2_test_post_pr2_frozen_count.patch && \
git apply --index experiments/E9_scored_g4/patches/freeze_commit/FC2_test_post_pr2_frozen_count.patch
git apply --check experiments/E9_scored_g4/patches/freeze_commit/FC3_test_scored_g4_runner_frozen_paths.patch && \
git apply --index experiments/E9_scored_g4/patches/freeze_commit/FC3_test_scored_g4_runner_frozen_paths.patch
# 3b, after S, SC1_02, FC1-FC3 (the lines above): nothing outside RB's paths and FREEZE_ADD staged, nothing unstaged,
# RB's paths as in RB, then the reviewed text from the branch:
EXTRA=$(git diff --cached --name-only -- . $(printf ' :(exclude)%s' $RBP $FREEZE_ADD)) && [ -z "$EXTRA" ] &&
git diff --quiet &&
git diff --cached --quiet "$RB" -- $RBP &&
git checkout g4-rev3-rewrite -- $CAND $DRAFT &&
echo "RB check: OK"
# a stop in 3b or later, before the commit: git reset --hard HEAD (HEAD does not move; untracked records untouched;
# never git clean), then rebase the branch on main and re-read its last round
# cap (row 4b approved): FC4A, or FC4B filled with the value (FREEZE_COMMIT_EDITS.md 2.9), SHA-256, --check, --index
# P-217 (3): if max(PR2, PR3) peak memory gives min_free_mem_gb above 2.0 (section 4), scored_list.py's config changes
# now (it cannot change before S), and P10's skeleton and P11's fill and rules check are re-run on this staged state
# staged for the freeze commit (C): FROZEN = True + P2-P16 and review F1/F2/F3/F5 (incl. P16, the D-3 pin 82 -> 85,
# gap G-6) + every ⟦FILL⟧ left in code (section 2.6: run.py l. 228, verdict.py l. 19, 104, 426, 495,
# seed_search_ack.json, each with P-202 (2) (E2A / R33A / E9A) and the freeze row; L8, the cap row) + scored_trials.json
# + scored plans; then, BEFORE the commit (finding 10), the staged set again and the fill check:
EXTRA=$(git diff --cached --name-only -- . $(printf ' :(exclude)%s' $RBP $FREEZE_ADD)) && [ -z "$EXTRA" ] &&
git diff --quiet && echo "staged set: OK"
$P -B experiments/E9_scored_g4/patches/freeze_commit/fill_check.py     # exit 0 required; then the freeze commit
$P -B experiments/E9_scored_g4/plan_provenance.py --workers 3 --out <freeze log dir>/plan_provenance.json   # byte identity
$P -B experiments/E9_scored_g4/seed_search.py --seeds 33000-33999 --rmax <U> \
    --ack experiments/E9_scored_g4/seed_search_ack.json \
    --own experiments/E9_scored_g4/scored_trials.json --own 'experiments/D28_g4_planner/results/compiled/scored_g4/*' \
    --own experiments/D28_g4_planner/results/compile_scored_g4_k8x568sg10.json \
    --git '/mnt/c/Program Files/Git/cmd/git.exe' --out <freeze log dir outside the repository>/seed_search.json   # reading 2, recorded
G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r3/run/results bash tools/freeze_tests.sh --dry-run && \
G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r3/run/results bash tools/freeze_tests.sh   # U; PASS needs 0 failed, 0 skipped
git diff --name-only <PR3 launch commit> <freeze commit> -- <CONTROLLER_PATHS>                   # must be empty, recorded
# only AFTER the freeze tests (post_pr3.sh refuses otherwise): the kept re-judge, which writes pilot_r3/run/verdict_runs/
$P -B experiments/E9_scored_g4/verdict.py experiments/E9_scored_g4/pilot_r3/run/results --mode smoke \
    --trials experiments/E9_scored_g4/pilot_r3/trials.json
```
Stop conditions: a failing step of 3a, 3b or the staged-set check (after S: undo with `git reset --hard HEAD`), `fill_check.py` not exiting 0, any freeze-test failure or skip, a
provenance mismatch, or a non-empty zero-diff → U. The fix is a new freeze commit; a controller change voids PR3. Whether the D-3 records are re-judged at the
freeze commit, as pilot records are (P-187 N-R3-6 a), is not stated (gap G-15). `FACT` (rehearsal part 2, fake block
34000-34009 with stand-in list, plans and compile summary): without the compile summary as `--own` the search exits 1
on the summary's own draws; with it and `--ack` it exits 0. If the compile log or the skeleton is kept inside the
repository, add it as `--own` too. `INFERENCE`: `seed_search.py` never reads `pilot_r2/run` or `logs`, but it does read
`pilot_r3/run` and `logs` in the main tree; after `PILOT_DONE` that is allowed, and PR3's seeds 28163-28172 are not in
the block.

**P14a Scored-run evidence recorder** (added 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened;
`PROPOSAL`, rows C5/C9 of `FREEZE_COMMIT_EDITS.md` 2.10 on `g4-freeze-r3` `28ed6a96`; rule 5 of
`docs/G4_SCORED_RUN_CRASH_PREP.md` on `g7-stranger-test`; revised after the review
`docs/REVIEW_CRASH_RULES_2026-12-23.md` and its closure check; test results in `FREEZE_COMMIT_EDITS.md` 2.10). The
tools are on `g4-freeze-r3` and reach `main` with that branch's merge; none is a frozen path or in the freeze commit.
Before P14, C makes the evidence worktree with Windows git:
`git -C /c/dev/Rubiknetic worktree add /c/dev/Rubiknetic_wt_scored_evidence -b g4-scored-evidence main`, pushes the
branch once, and creates `/mnt/c/dev/g4_scored_evidence/` (outside the repository). Then **U starts two things**,
after the dry run and **before** the first `run_scored.sh` start, and leaves both running across interruptions and
through P15's re-runs:
```bash
# 1. second WSL terminal of U's own (not a Claude Code background shell): the recorder
$P -B tools/scored_run_recorder.py --out /mnt/c/dev/g4_scored_evidence/recorder.jsonl \
    --results /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/results --stop-when /mnt/c/dev/g4_scored_evidence/STOP
# 2. Git Bash on Windows (Windows git; it goes on if WSL stops): the ledger beacon with a Windows-side heartbeat
bash /c/dev/Rubiknetic/tools/scored_ledger_beacon.sh /c/dev/Rubiknetic/experiments/E9_scored_g4/results \
    /c/dev/Rubiknetic_wt_scored_evidence /c/dev/g4_scored_evidence/STOP /c/dev/g4_scored_evidence/BEACON_SECRET \
    10800 /c/dev/g4_scored_evidence/windows_heartbeat.txt
```
**Never close the run's terminal window, nor these two**, until P15 is done: a closed terminal is a stop whose cause
cannot be shown, and two such stops end the run as NOT PASSED even if both were harmless (rule 3, row C3), that is
up to 60 h of machine time lost.
The recorder appends, every 30 s (every 5 s below 3 GB available), MemTotal, available memory, swap, the kernel's
`oom_kill` counter (with the kills counted since its start for which no kill line was seen, judged after that cycle's
`dmesg`), the boot id, free disk, the runner's ids, each of this run's workers (the worker marker must name this run's
results folder or a folder under `selfcheck_runs`; other jobs' workers count as other processes) with its size and
swap, the ten largest other processes by name, and every new out-of-memory or crash line of `dmesg`, hash-chained, to
a file outside the repository. It reads `/proc` and `dmesg` only, never signals the runner and never writes under the
repository.

Where the crash evidence is (`FACT`, `0c645d44` and the closure check of the crash rules, question 2):
- `dmesg`: the live kernel buffer; holds both the kernel's out-of-memory lines and WSL's `CaptureCrash` lines; needs
  no administrator rights here; **loses old lines** as it fills and at a restart of WSL. The recorder copies the
  relevant ones as they appear, which is why it must run the whole time.
- `/var/log/syslog`: both kinds, kept on disk; needs administrator rights (`sudo`; the WSL user is not in the group
  that may read it).
- `/var/log/kern.log`: the kernel's lines only; **never holds a `CaptureCrash` line** (WSL writes those with the
  facility "user"). A search of kern.log alone never shows that there was no crash line.
Whose line: a `CaptureCrash` line names the process id as seen inside WSL; it is a crash of the run only if that id is
one the recorder listed as this run's runner or worker (its kernel line carries `capture_pid_of_run`); any other is
reported and decides nothing. An out-of-memory kill line uses the kernel's own ids, which differ: it is linked by
name, size and the time it was seen.

The beacon pushes at fixed times (every 3 h: 00:00, 03:00, ... UTC), whatever happened, one sealed line: a SHA-256 of
a secret number, the time and the line counts and SHA-256 of `STARTS.txt` and `LEDGER.txt`; neither the times nor the
lines show progress. The secret (`BEACON_SECRET`, made by the beacon when absent, outside the repository) is kept
private until the run is over; then C publishes it with the final counts and runs
`python -B tools/check_ledger_beacon.py --results experiments/E9_scored_g4/results --beacon
/mnt/c/dev/Rubiknetic_wt_scored_evidence/scored_run/LEDGER_BEACON.txt --secret /mnt/c/dev/g4_scored_evidence/BEACON_SECRET`:
every pushed line must match a beginning of the final files, in order (a removed or changed line shows). The
heartbeat runs in its own loop, so a stuck push cannot stop it; a push gets 300 s, never asks for a password and is
retried at the next fixed time. Before every resume and every re-run U checks that both still run; if not, U starts
them again with the same arguments (the recorder verifies its chain and continues it, skipping a piece left by a
failed write, or starts a new part after a half-written last line; the beacon pushes what is pending at its next
time). U creates `/mnt/c/dev/g4_scored_evidence/STOP` after the last P15 re-run;
both end by themselves then. Neither is a MuJoCo job; neither matches `run_scored.sh`'s one-job check.

**P14 Scored launch.** Dry run (C), then the launch (U, own terminal, foreground):
```bash
$P -B experiments/E9_scored_g4/run.py scored --dry-run        # refuses while FROZEN = False; no simulation
G4_FREEZE_COMMIT=<freeze sha> \
G4_MEM_THRESHOLD_JSON=experiments/D36_pilot_report/results/pr3_pilot_final_mem_threshold.json \
    bash experiments/E9_scored_g4/run_scored.sh               # logs scored_logs/start<k>.log; refuses without a TTY
# exit 3 or a signal: with RW7 in force (rules C1-C4, C6) C first classes the cause from the recorder's file, the
# kernel messages (dmesg; sudo grep CaptureCrash /var/log/syslog when dmesg has lost the time: kern.log never holds
# them; the class names the logs searched; a CaptureCrash pid counts only if the recorder listed it for this run's
# runner or a worker) and the start log without its tour lines:
#   grep -vE '^(RECORD|COMPUTE|STOP-AND-REPORT|REPORT-AND-CONTINUE) ' experiments/E9_scored_g4/scored_logs/start<k>.log
# commits and pushes the class in /c/dev/Rubiknetic_wt_scored_evidence (never the main checkout), then:
# outside or a MEMWAIT stop -> always resume; inside -> stop (verdict.py --run-stopped abandoned);
# not shown (Ctrl-C and a closed terminal included) -> resume once per run; a second one anywhere -> stop:
#   two stops whose cause cannot be shown end the run as NOT PASSED, even if both were harmless
G4_FREEZE_COMMIT=<freeze sha> bash experiments/E9_scored_g4/run_scored.sh --resume   # <= 6 starts; never automatic
```
`FACT`: `run_scored.sh` reads `min_free_mem_gb` from the JSON given, and the derive step writes that key. Low memory
before a tour: the runner waits with 60 s polls for at most 6 h, then interrupts (P-186 (3)). Compute cap: `run.py`
`COMPUTE_CAP_H` = 120 h. With E2A the compute line starts at 8.95 h (D10), and the line at the cap is U's (P-187 #18 a: STOP-AND-REPORT; with row 4b and FC4A/FC4B: REPORT-AND-CONTINUE). The cap value and its meaning are settled before the freeze commit (gap G-24; option B, `docs/ROWS_AFTER_PR3_DRAFT.md` section 4b): a machine-time trigger, never a result; if it is reached, U is told the hours only, not per-tour results, and the run continues to 30 tours unless a reason written down beforehand applies.

Machine-time basis (`INFERENCE`): PR2's 9 full tours took 6520-12473 s, a mean of 8698 s = 2.42 h. That is
measured/model 0.81 against the D28 wall model (`experiments/D36_pilot_report/results/pr2_pilot_final.md` section c,
`FACT`). So 22 full tours (20 clean + 2 TF1) ≈ 53 h. The 8 stopped fault tours add 3.4-5.7 h (readiness table).
Total ≈ 57-59 h. The readiness bracket is 55-74 h. PR3's own section-c walls replace this when they exist.

**P15 Re-runs** (U). With RW7 in force, every tour lost in flight is re-run first, the same way, then 33000 and
33001, so that the verdict of record reads them (`verdict.py` holds the verdict pending only for the registered keys):
```bash
$P -B experiments/E9_scored_g4/selfcheck.py rerun experiments/E9_scored_g4/results <EXP>/<lost tour> --as-runner-worker   # each lost tour, first
$P -B experiments/E9_scored_g4/selfcheck.py rerun experiments/E9_scored_g4/results G4-1/s33000 --as-runner-worker
$P -B experiments/E9_scored_g4/selfcheck.py rerun experiments/E9_scored_g4/results G4-1/s33001 --as-runner-worker
# then, before the first verdict (exit 0 required; it lists each lost tour and its re-run):
$P -B tools/check_lost_tour_reruns.py --results experiments/E9_scored_g4/results --logs experiments/E9_scored_g4/scored_logs
# then U creates /mnt/c/dev/g4_scored_evidence/STOP (recorder and beacon end)
```
A lost re-run attempt is classed like a start (closure check N2): outside -> made again (`selfcheck.py` allows a new
attempt for a key without a result); not shown -> counts toward the same one per run as the scored starts, made
again if it is the first, rule 2 if it is the second; inside (a crash line of the re-run's worker, or it above
1.5 GB) -> **G4 is not passed**, as for a crash of our own in the run. All records exist by then, so `--run-stopped`
cannot express this and `verdict.py` may still print PASS: the report states NOT PASSED by RW7, beside the verdict
tool's output. If a lost tour is 33000 or 33001, one re-run serves both rules. `check_lost_tour_reruns.py` pairs the
start logs with the `STARTS.txt` lines by order, leaving out logs ending in `exit 2` (refused, no STARTS line); if
the counts still differ it exits 2 and the pairing is made by hand from the logs' times.
A registered re-run with no identical result leaves the verdict PROVISIONAL; a non-identical result makes it INVALID
(P-188 X-2 b).

**P16 Verdict and records** (C):
```bash
$P -B experiments/E9_scored_g4/verdict.py experiments/E9_scored_g4/results --mode scored   # 0 PASS, 1 NOT PASSED/INCOMPLETE, 4 INVALID/RERUN_REQUIRED
$P -B tools/g4_criteria_dump.py --results experiments/E9_scored_g4/results > <file>
$P -B tools/verify_g4.py --results experiments/E9_scored_g4/results --trials experiments/E9_scored_g4/scored_trials.json \
    --compare <file> --full
```
An interrupted run that cannot be finished goes through `verdict.py … --run-stopped` (P-192 NR1 a). A NOT PASSED is
the G4 result: reported in full and kept as a negative result, with RCA on the scored records for diagnosis only and
G4 left unsigned. Any re-attempt is U's call under P-188 D-6 a: a new revision, review rounds, a freeze, and a fresh
registered sub-block in 33000-33999, with no best-of. The scored report has no generator (gap G-16). C writes the
decision-log row and the report title and summary by hand, with the scope phrase (section 5). The VALIDATION_PLAN G4
sign-off line is reported to U before it is marked (P-214).

---

## 3. FAIL or INCOMPLETE branch

`FACT`: `post_pr3.sh` refuses every pass-only step once the outcome is FAIL and ends at the `scope` STOP. D-3, D45
stage 0, merge 2 and the freeze do not follow from a failed PR3. P-210 (2) fixes the path: no fourth round, a
root-cause analysis, and the next step returns to U as a scope decision. PR3 stays a recorded negative result with
PR2 (P-207) and D10 (P-193 (a)) (P-209).

### 3.0 INCOMPLETE first

At the `derive` STOP U chooses one of two things (P-188 O-2; P-210 (2)); the ordered commands are section 1.1 list C
(and list D if the run never wrote `PILOT_DONE`):
- **Manual resume:** the `run.py smoke` command of `pilot_r3/run_pilot.sh`, by hand, in the foreground, through
  `run_logged`, only while no frozen path differs from the launch commit. U runs it in U's own WSL terminal, with
  `K` the next unused start number (one more than the highest `start<k>.log`; second review, finding 11):
  ```bash
  cd /mnt/c/dev/Rubiknetic && export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 && . tools/run_logged.sh \
    && K=3 && L=experiments/E9_scored_g4/pilot_r3/logs && RC=0 && { run_logged $L/start$K.log \
    /home/fwdev/.venvs/rubiknetic/bin/python -u experiments/E9_scored_g4/run.py smoke \
    --trials experiments/E9_scored_g4/pilot_r3/trials.json --smoke-dir experiments/E9_scored_g4/pilot_r3/run \
    || RC=$?; }; echo "start$K exit $RC" | tee -a $L/start$K.log
  ```
  It writes no `PILOT_DONE` (only `run_pilot.sh` does). `post_pr3.sh`'s `derive` STOP prints the same command.
  Afterwards C restarts the walk with a new name: `bash $PP --name pr3_pilot_final_2`; this walk's outputs are not
  committed. Without `PILOT_DONE`, a new declaration under a new row is needed (list D step 3). **Ruling V2** (`f526cb5`; P-212
  (2) as approved): after an unplanned interruption and a manual resume PR3 cannot pass. The kill-and-resume check
  (`round2.py:387-390`) fails when a start has k >= 3 or start 2 did not exit 0, and that fails PR3; it is not
  loosened. A pause without a process exit (the laptop sleeping) is not a start. `post_pr3.sh` prints this at the
  `reading` and `derive` STOPs, and the PR3 brief prints it for INCOMPLETE.
- **Abandonment** takes the FAIL path: P-210 (2) reads "if PR3 fails or ends INCOMPLETE … no fourth round follows, a
  root-cause analysis is done and the next step returns to the user", and the confirmation sheet §4 says the same.
  U records the abandonment in a decision-log row; then `commit`, and `scope` with `--abandon-row P-<n>` (gap G-4
  closed: the script text now says this).

### 3.1 Step list

| # | Step | Who | Machine time (source) | Rows |
|---|---|---|---|---|
| F1 | S1-S4 with outcome FAIL (or INCOMPLETE abandoned under a row, `--abandon-row`); `scope` STOP | C; U accepts the reading and the row | minutes | P-210 (2); P-212 (5); P-193 (e) |
| F2 | RCA scope approved: records only; no re-judging to another outcome; no subset re-reading by hold, edge, turn type or offset as a scope change | U (P-214 may apply to the recommendation; the scope decision itself stays U's) | – | P-211 (d); post_pr3.sh `scope` text |
| F3 | First RCA pass from what exists: the D36 report, the independent re-judge, the per-tour failure reasons, carry-slip, D8 pose | C | minutes (the outputs of S1 already exist) | P-210 (2) |
| F4 | D51-style table extraction on the PR3 records (`experiments/D58_pr3_rca/tools/run_offline.sh --pilot PR3`, gap G-8) | C | ~3 min, < 0.3 GB for 10 tours (D51 step 3, `FACT` for PR2; the D58 copies on PR2's 10 records: ~13 s, < 0.05 GB per script) | P-210 (2) |
| F5 | Interim scope brief to U (options in 3.3): `experiments/D58_pr3_rca/tools/fill_brief.py --pilot PR3` with the checker's and the ruled readings (gap G-8, `d886854`; review fixes on this branch) | C | seconds | P-210 (2) |
| F6 | Replay queue (PR2 diagnostics; PR3 ran PR2's controller unchanged) | U creates the checkout and launches; then unattended | default ~7.7-8.4 h; `--review-order` with X6/X4/Q4/C5b ~13.3-16.7 h, with C5 ~13.8-17.5 h (`AFTER_PILOT_FAIL_PATH.md`) | P-208 (1); P-209 (replays deferred until after PR3) |
| F7 | `analyse_replay.py`; brief replay rows (`fill_brief.py --replay-dir`) | C | minutes | P-208 (1) |
| F8 | Option-A development on development seeds (flag-OFF regression, then candidates in the D57 order) | U launches; C evaluates | flag-OFF regression ~1.6 h (1.2-2.4 h; P-194 record 47 min per run); each candidate block is a multi-hour MuJoCo job (not estimated in D57) | P-208 (3) |
| F9 | **STOP: U's scope decision**; decision-log row | **U** | – | P-210 (2); P-188 D-6 a (by analogy for any re-attempt) |

### 3.2 Details

**F3 First pass.** `pr3_pilot_final.{json,md}`, `pr3_pilot_final_rejudge.json` and `_pr3_check.json` already give
each failing tour's first failing criterion, its reason (P-187 #8 a order) and the D8, carry and kill-and-resume rows.
Read-only. Nothing is written under `pilot_r3/`. Compare against PR2's failure classes (P-207: core rotation > 2.0°,
drift > 1.0°, A2/I1 SAFE_STOP) without pooling PR2 tours into PR3 (P-211 (d)).

**F4 D51 tools on PR3 (gap G-8).** `FACT`, per tool:
- `experiments/D51_pr2_rca/run_offline.sh`: accepts ids `s28151-s28199` (PR3's `s28163-s28172` match) and
  `--out-name D51_pr2_rca_<x>`. Its `PILOT_DONE` path is `pilot_r2`, and it does not pass a record folder to
  `extract_tables.py`, whose default is `pilot_r2/run/results/PR2`.
- `extract_tables.py` has `--pr2 DIR` and `--trials`.
- `closure_pose.py` and `closure_settle.py` hard-code the PR2 folder in `SETS`.
- `check_predictions*.py` and `fill_brief.py` refuse anything but PR2 seeds (`fill_brief.py` has a PR3 copy, below;
  `check_predictions*.py` is not ported, by decision).

The adapter now exists (2026-12-22, `6269bbc`, gap G-8). D51's files are unchanged. The six record-only scripts are
copied to `experiments/D58_pr3_rca/tools/`. The pilot label, record folder, trial list and output folder come from
`pilot_cfg.py`, and `run_offline.sh` passes them:
```bash
bash /mnt/c/dev/Rubiknetic_wt_post_pr3/experiments/D58_pr3_rca/tools/run_offline.sh --pilot PR3 --out <new folder>
```
- Defaults: the records are `pilot_r3/run/results/PR3` and the trials are `s28163-s28172`. The output folder must not
  exist and must not lie under `pilot_r2/` or `pilot_r3/`.
- Refusals: exit 2, before any record is opened, unless `pilot_r3/logs/PILOT_DONE` exists. Only the marker's existence
  is checked. For a folder under `pilot_r3/` the marker path is fixed and cannot be redirected. A live `run.py` /
  `run_pilot.sh` is also refused, and so are PR3 ids in PR2 mode.
- PR2 check (`VALIDATED_RESULT`, 2026-12-22): PR2 mode with D51's six records, and with the ten, gives the same bytes
  as D51's committed tables and `summary.json` (`D51_pr2_rca`: 10/10 files; `D51_pr2_rca_t10`: 10/10 files). Each file
  matched the D51 worktree's file byte for byte and its LF-normalised git blob. The two `x_*` tables come from
  `x_checks.py`, which is not part of the six.
- PR3 differences: the hold, closure, misalignment and re-seat statistics use PR3 rows only (no PR2 or D10 pooling,
  P-211 (d)). A statistic with too few values is written as `skipped`; PR3 is c1 only. `tours` holds no pass counts.
  These outputs are descriptive and are not the pre-stated readings.
- Tests: 63 pass, on synthetic records only (`tools/test_offline_tools.py`, `tools/test_replay_pr3.py`).
- A missing record or a harness-exception record (no `plan`) stops every table (`extract_tables.py` raises
  FileNotFoundError or KeyError; review finding 11). Run again with an explicit trial list without those tours and a
  NEW `--out` (the failed folder stays; outputs are never overwritten), and state the omitted tours in the brief:
  `bash $W/experiments/D58_pr3_rca/tools/run_offline.sh --pilot PR3 --out <new folder> s28163,s28164,...`.
- Non-PR2 summaries carry `n_nonfinite` beside `n_over_limit` (review finding 13; a NaN is never "over"). PR2 output
  is unchanged: re-checked 2026-12-22 after this change, D51's six records give `D51_pr2_rca`'s 10 files (the csv
  tables equal after csv.writer's CRLF is normalised to LF, as git stores them; `summary.json` and `trials.json`
  byte for byte). The ten-record run was refused while PR3 runs (its live-process check), as designed.

**`check_predictions*.py` (PR2's T1-T7): not ported, by decision** (2026-12-22, written after PR3 launched at
17:16:02Z and before any PR3 record was read; P-214). `FACT`, from the D51 checkers and `check_pr3_readings.py`:
- T1 and T2 score straddle closures only. PR3 has no straddle tour, so both would be UNDECIDABLE by construction.
- T4, T5a, T5b and T6 are restated in `check_pr3_readings.py` as P3, P4, P6 and P5, with the same thresholds and
  minimum counts (`tools/test_fill_brief_d58.py::test_restated_predictions_have_d51_thresholds`). They are computed
  from the records, with the rotation axis not rounded (D51 used `turns.csv`'s 3-decimal axis).
- T3, T5c and T7 were not restated in `b5c5f14`. T7 part (ii)'s line (perpendicular ≥ 1.0°) is F2's C5 signature for
  failing turns; T7 part (i)'s cos 0.8 was replaced by 0.5 after calibration (`PR3_PRESTATED_READINGS.md` §0).

`INFERENCE`: a PR3 mode of the D51 checkers would score T4-T6 a second time by a slightly different path. The two
results could disagree at a boundary, and nothing says which one counts. It would also add T3, T5c and T7 as new PR3
readings after `b5c5f14`, which is the PR3 pre-statement and is not edited. So the PR3 readings are only those of
`check_pr3_readings.py`. Anything else run on PR3 later, T3/T5c/T7 included, is labelled post hoc.

**`fill_brief.py`: ported** (`d886854`, 2026-12-22, written after PR3 launched and before any PR3 record was read;
tested on synthetic inputs only). `experiments/D58_pr3_rca/tools/fill_brief.py`:
- `--pilot PR2` (default) is D51's filler. On the real PR2 inputs with `--now 2026-12-20T16:26:07Z`, its output is
  byte-identical to `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md` (`VALIDATED_RESULT`: git blob `ac2ca3d` of `baeb035`,
  sha256 `d0844290…`) and to D51's filler run at the same time.
- `--pilot PR3` writes the PR3 scope brief, a new file with default `docs/G4_SCOPE_BRIEF_PR3.md`. It contains:
  - the per-tour table (all c1) and the counts with both exposures (P-212 (7));
  - the D58 readings with the meanings stated in `b5c5f14`;
  - what PASS, FAIL and INCOMPLETE each trigger (P-209..P-212; sections 2, 3, 3.0);
  - the §3.3 options on a fail, and the PR3 disclosures;
  - no recommendation.
- PR3 guard: before any input is opened, the main tree's `pilot_r3/logs/PILOT_DONE` must exist. Only its existence is
  checked, and the path is fixed with no override.
- PR3 refusals:
  - seeds other than 28163-28172 (PR2 reports included), or any hold other than c1;
  - any path under `pilot_r2/` or `pilot_r3/`;
  - a check file that is UNDECIDABLE, or that disagrees with `--outcome` or with the tool's own reading of the report;
  - on FAIL, a missing `--readings`; readings not produced by the pre-stated checker (sha256 `dc57851b…`).
- Review fixes (written after PR3 launched, before any PR3 record was read): section-a rows with `present: false`
  (registered trials without a record) are accepted and listed apart (finding 5); section a must list exactly
  s28163-s28172 (V3); the check file's re-judge must be AGREE (V1) and its missing trials the report's; the readings
  must come from the PR3 record folder, with no missing records if COMPLETE (finding 12); `--rulings`
  (`apply_rulings.py` output from exactly that readings file) is required with `--readings`, and the brief quotes the
  checker's and the ruled reading side by side with every difference; failing tours without an event are listed
  beside the set reading (finding 10); the INCOMPLETE text carries V2; an interrupted run is accepted through the
  run-ended declaration (list D) and named in the brief.
- Second review (written after PR3 launched, before any PR3 record was read): the check file's `15_run_ended_by`
  must match how the run ended (V5); the ruled file must come from the same D36 report (finding 10); readings made
  with an explicit trial list are accepted and the left-out tours named (finding 11); every A2 attempt is quoted (A1).
- Tests: 55 pass (`tools/test_fill_brief_d58.py`).

Run after S1-S4 (F5) in WSL from the main tree:
```bash
$P -B /mnt/c/dev/Rubiknetic_wt_post_pr3/experiments/D58_pr3_rca/tools/fill_brief.py --pilot PR3 \
    experiments/D36_pilot_report/results/pr3_pilot_final.json \
    --check experiments/D36_pilot_report/results/pr3_pilot_final_pr3_check.json --outcome <accepted reading> \
    --readings $W/experiments/D58_pr3_rca/results/pr3_pilot_final_readings.json \
    --rulings $W/experiments/D58_pr3_rca/results/pr3_pilot_final_readings_ruled.json \
    --out /mnt/c/dev/Rubiknetic_wt_post_pr3/docs/G4_SCOPE_BRIEF_PR3.md
# a second walk (pr3_pilot_final_2): its report, check file, readings and a NEW --out (docs/G4_SCOPE_BRIEF_PR3_2.md)
```
D51's PR2-only replay rows (`--replay-dir`, F7) exist only in PR2 mode. PR3 replay results are added to the brief by
hand, labelled post hoc.

The PR3 readings have their own checker, below. Any PR3
predictions (as T1-T7 were for PR2) must be committed before the PR3 records are opened. They are:
`experiments/D58_pr3_rca/PR3_PRESTATED_READINGS.md` and `check_pr3_readings.py`, commit `b5c5f14`, 2026-12-22T09:19:30Z,
before any PR3 record existed (gap G-9 closed). The checker reads PR3 records directly (no D51 adapter needed for these
readings) and refuses them until `--pr3-results-exist` is given and `pilot_r3/logs/PILOT_DONE` exists. Run it in F4,
from the main tree (it is not on `main` before merge 2; in this worktree the marker path does not exist; review
finding 9), then apply the rulings beside it (`apply_rulings.py`, below):
```bash
bash $W/experiments/D58_pr3_rca/tools/readings_pr3.sh [--name pr3_pilot_final] [--run-ended] [--trials s28163,...]
# = check_pr3_readings.py (unchanged), then apply_rulings.py, after the guards the checker cannot have (second review,
#   finding 3): the process list must be readable and show no run.py / seq_tour / run_pilot.sh; the marker is one of
#   two fixed main-tree paths (pilot_r3/logs/PILOT_DONE, or with --run-ended the declaration $R/pr3_run_ended.json,
#   valid for this run). Outputs, named after the report (a second walk gets its own):
#   $W/experiments/D58_pr3_rca/results/<name>_readings.json and <name>_readings_ruled.json; never overwritten.
# a missing record: the checker reads it as NOT_DECIDABLE_FROM_RECORDS (no trial list needed); an exception record
# the checker cannot read: --trials <the others>; apply_rulings.py and the brief then name the omitted tour and treat
# it as a missing record (ruled set reading NOT_DECIDABLE_FROM_RECORDS, P outcomes PROVISIONAL)
```
`apply_rulings.py` (written after PR3 launched and before any PR3 record was read; the checker's guards plus its own
process check and the two fixed markers; 20 tests in `experiments/D58_pr3_rca/test_apply_rulings.py`, the review's
cases C1-C9 among them) reads the checker's unchanged output, the D36 report (R5's failing tours) and, for R3 and R4
only, the records. A trial without a record file that the checker did not list as missing is a refusal (second
review, finding 5). Ruling A1: every A2 attempt of a failed receive is listed with its own-pose misB_z. It writes a second file
with both readings side by side and every difference listed. Neither `PR3_PRESTATED_READINGS.md` nor
`check_pr3_readings.py` changes; every report quotes the checker's reading and the ruled reading.

Replays of PR3 failures: `experiments/D58_pr3_rca/tools/replay_pr3.py` (`6269bbc`, PREPARED, NOT RUN) is the
counterpart of `replay_pr2.py`. It takes one event on the command line: `--seed` (28163-28172), `--plan` (must equal
the trial's `plan` in the checkout's `pilot_r3/trials.json`), `--window-phase` or `--window-time`, and
`--stop-phase-end` or `--stop-time`. It turns them into a D41 preset and points D41 `replay.py`'s module paths at
PR3, as `replay_pr2.py` does. The default is a dry run, which loads neither D41 nor MuJoCo and opens no record.
`--execute` refuses, before D41 is loaded, unless all of these hold:
- PR3's `PILOT_DONE` exists (or `--run-ended <declaration>`, list D) and no MuJoCo job of this project (run.py,
  run_pilot.sh, seq_tour, a replay, render or compile script) is alive, nor another process naming mujoco or
  polypanda unless `--allow-concurrent P-<n>` names a row that allows it (P-218 covered PR3 only; review finding 14);
- `--pilot-commit` is given, `pilot_r3/logs/HEAD_at_launch.txt` exists and every `head` line in it equals it
  (finding 14);
- `--blobs` is given;
- the record, manifest, plan, robot model and magnet table exist.

Still missing: a detached checkout of the PR3 launch commit, and that commit's `.py` blob table (PR2's counterpart is
`py_blobs_2276c24.tsv`). Both can only be made after the launch.

**F6 Replay queue** (`g4-pr2-rca`; `AFTER_PILOT_FAIL_PATH.md` steps 5-6). The detached checkout **already exists**
(`FACT`, 2026-12-22: `C:/Dev/Rubiknetic_wt_pr2_code` at `2276c247782d8b2cc96298f9b75b7ba79af4352c`, made by Windows
git; `third_party_cad` is a link to the main tree's, `experiments/D8_alignment/results/tables` is present; its only
untracked entry is the link). Do not run `worktree add` again (it would fail on the existing path). Check it instead:
```powershell
git -C C:\dev\Rubiknetic_wt_pr2_code rev-parse HEAD          # must print 2276c247782d8b2cc96298f9b75b7ba79af4352c
git -C C:\dev\Rubiknetic_wt_pr2_code status --porcelain      # only "?? third_party_cad"
```
The queue's own check 5 repeats this before every replay (HEAD from the gitdir, model and table reachable). Only if it
is missing: `git -c core.autocrlf=false -C C:\dev\Rubiknetic worktree add --detach C:\dev\Rubiknetic_wt_pr2_code
2276c247782d8b2cc96298f9b75b7ba79af4352c`, then the link and the table copy (step 5). After that:
```bash
Q=/mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_queue.sh
C=/mnt/c/dev/Rubiknetic_wt_pr2_rca/tools/after_pilot_option_tests.conf
bash $Q --review-order --config $C --enable x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse,c5_s28154_squared,c5_analyse,replay_Q4,q4_analyse,c5b_s28157_squared,c5b_analyse --dry-run
nohup bash $Q --review-order --config $C --enable x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse,c5_s28154_squared,c5_analyse,replay_Q4,q4_analyse,c5b_s28157_squared,c5b_analyse \
     --wait-for-mujoco-free 10 > /dev/null 2>&1 &
```
Order with `--review-order` (`FACT`, script header):
1. `replay_Q1`, `replay_Q2`;
2. X6, X4, C5, Q4, C5b, each with its analysis;
3. `replay_Q2c`, `replay_Q1c`;
4. `gif_record`, `gif_frames`.

The default order (no `--review-order`) is Q2, Q1, Q2c, Q1c, then the GIF. The choice is U's. The queue's check 1b
refuses while `pilot_r3/logs` shows a launch without `PILOT_DONE`: **if PR3 ended without `PILOT_DONE` (list D) and U
recorded its end, add `--pr3-abandoned`** to both commands (it skips check 1b only, and is logged). The queue's check 3
counts every MuJoCo process of every project, so with another project running `--wait-for-mujoco-free` may wait
without end; the opt-in `--project-only` (patch LS4, `docs/PROPOSAL_LAUNCHER_PROJECT_SCOPE.md`) limits checks 2 and 3
to this project, and is used only under its row (draft in `docs/ROWS_AFTER_PR3_DRAFT.md`). It stops on the first failure, and a replay that
fails V1 is void, not evidence. X4/X6/C5/C5b are diagnostic-only state edits, disclosed wherever quoted and never in
a scored path.

**F8 Option-A development** (`g4-optionA-dev`; D57 README, `DECISION_TABLE.md`). The steps are:
1. The worktree needs the model link and the table copy (`AFTER_PILOT_FAIL_PATH.md` step 6 (3)).
2. Run the flag-OFF regression through the queue:
   `bash $Q --config $C --only-config --enable d57_flagoff_pr2,d57_flagoff_dev,d57_flagoff_compare`, then read
   `/home/fwdev/d57_regress/verdict.json`. A FAIL refutes the flag-OFF identity, and no candidate tour runs.
3. `python -B experiments/D57_optionA_dev/decide.py --fired <rows from the replay outcomes> [--void …] [--x6 …]` gives
   the candidate order (§3.3).
4. Run each candidate:
   `bash /mnt/c/dev/Rubiknetic_wt_optA/experiments/D57_optionA_dev/run_candidate.sh --candidate <C> --block D1 [--param k=v …]`,
   then `dev_eval.py`'s pre-stated rules. FAIL → the next candidate.

Development seeds only (29875-29898). The result is development evidence. Under P-209 it cannot become a fourth
pilot without a new amendment by U.

### 3.3 The decision U would face (F9)

`post_pr3.sh`'s `scope` STOP names three options: stop G4 with a negative result, option C (a statistical scored bar),
or another re-scope. Read against the five PR2-era options (`docs/G4_SCOPE_DECISION_BRIEF_FILLED.md` §3):

| Option | Status after a PR3 fail |
|---|---|
| D: stop G4, negative result | available; G4 unsigned; D10, PR2 and PR3 reported |
| C: statistical bar fixed in advance | available; must be fixed before any new data, disclosing that PR2's interim and PR3's records were seen |
| E: a revised check in a new pre-registration | available; only with a reason that does not depend on PR2 or PR3 |
| A: fix, then another pilot | **needs a new amendment** (P-209: round 3 is the last); option-A evidence (F8) would inform it |
| B: narrow to c1 | **used** (P-211); a further narrowing "requires a new round, which P-209 forbids" (P-211 (d)) |

The replays (F6) and option A (F8) inform C, E and A, but P-210 (2) does not require U to wait for them (gap G-12 for
the timing).

---

## 4. Memory threshold re-derivation (P-186 (2), P-212 (5))

- **Rule** (`FACT`): `min_free_mem_gb` = max(2.0, 1.5 P), rounded up to a multiple of 0.5 GB. P is the largest
  `peak_rss_mb` / 1024 over the PR2 and PR3 records (P-212 (5): "from max(PR2, PR3) peak RSS").
- **Tool** (`FACT`): `post_pr3_lib.py mem-threshold`, run by the `derive` step. It reads `c_resources.peak_rss_mb_max`
  from both D36 reports and writes `experiments/D36_pilot_report/results/pr3_pilot_final_mem_threshold.json` with
  `min_free_mem_gb`, `pr3_only_gb` and `change_from_2_0`.
  - It refuses a non-positive or non-finite value. It does not recompute from the records, unlike
    `pr2_mem_threshold.py`, which also checks LEDGER hashes.
  - `INFERENCE`: as a cross-check, C may run `pr2_mem_threshold.py experiments/E9_scored_g4/pilot_r3/run/results --out <file>`
    after merge 2 (its only arguments are `results`, `--logs`, `--out`). Its name says PR2, but its arguments are
    generic. Not run here.
- **PR2 input** (`FACT`, `pr2_pilot_final.json`): `peak_rss_mb_max` 726.59 MB (P = 0.710 GB, 1.5 P = 1.06 GB),
  giving 2.0 GB.
- **Breakpoint** (`INFERENCE`, arithmetic): the value stays 2.0 unless PR3's peak exceeds 1365.3 MB (1.5 P > 2.0 GB).
  From 1365.3 MB to 1706.7 MB it is 2.5 GB.
- **If 2.0:**
  - `scored_list.SKELETON_CONFIG["min_free_mem_gb"]` is already 2.0 after merge 2 (`g4-freeze-prep`; 01R changes only
    its comment, to "P-200 (2) … round-2 pilot of record").
  - P-212 (5) makes the source max(PR2, PR3). The comment should say so in the freeze commit (gap G-5, text only).
  - `fill_scored_trials.py --min-free-mem-gb 2.0`.
  - `run_scored.sh` checks the list's value against the JSON.
- **If above 2.0:** a scoring-config change in `scored_list.py` (frozen path, allowed under P-210 (2) as a scoring
  change), with a decision-log row. The filler refuses a value that differs from `SKELETON_CONFIG`. **Which order
  holds (review of the freeze fixes, finding 12): P-217 (3), the freeze commit.** The value cannot change on `main`
  before S, because 01R's hunk removes the line `"min_free_mem_gb": 2.0,` and S would then refuse (`FACT`, rehearsal
  part 3). So P11 runs with 2.0 only as a dry check, and P10's skeleton and P11's fill and rules check are re-run at
  P13 after S and M1 are staged, before `fill_check.py`. (Was: "before P11".)
- The value is recorded in the PR3 decision-log row (S4).

---

## 5. README and status wording (drafts, `PROPOSAL`; applied only with the row that records each result)

P-211 (b): every statement of a G4 pass carries **"(c1 one-layer receives only, narrowed after PR2)"**. That applies
to the VALIDATION_PLAN sign-off line, the decision-log row that records the pass, README and status files, and the
scored report's title and summary. Two-layer (straddle) receives are not covered. The disclosures that go with any
G4 statement:
- the turner/stabiliser swap is not demonstrated, and the role swap shown is the holder swap (P-168 D-6; PREREG §1);
- there is no replanning;
- simulation only;
- the c1 choice was post hoc, after PR2 (Fisher one-sided p = 0.083) (P-211 (d)).

`FACT`: `README.md` line 9 still reads "second and last pre-freeze pilot failed …, scope decision pending". That is
stale since P-209 (gap G-17). The Phase 4 "Next" paragraph (lines 208-212) is current.

| Moment | README line 9 G4 fragment (draft) |
|---|---|
| now (PR3 running) | "G4 multi-move work in unscored development: third and final pre-freeze pilot (c1 receives only) running" |
| PR3 PASS (before the freeze) | "G4: third pre-freeze pilot passed 10 of 10 (unscored, c1 receives only, narrowed after PR2); freeze in preparation; no G4 result scored or claimed" |
| PR3 PASS under ruling V8 (before the freeze) | "G4: third pre-freeze pilot passed 10 of 10 (unscored, c1 receives only, narrowed after PR2) under an exception decided after launch: the run was stopped once by an out-of-memory kill caused by another job and resumed, and two kill-and-resume checks were waived (ruling V8); freeze in preparation; no G4 result scored or claimed" |
| PR3 FAIL / abandoned | "G4 multi-move work in unscored development: final pre-freeze pilot failed (k of 10 tours passed); scope decision pending; no G4 result claimed" |
| scored PASS | "G4 multi-move bimanual autonomy passed in simulation (c1 one-layer receives only, narrowed after PR2): 30 of 30 pre-registered scored trials" |
| scored NOT PASSED | "G4 scored run not passed (k of 30; c1 one-layer receives only, narrowed after PR2); kept as a negative result; G4 not signed off" |

VALIDATION_PLAN sign-off line (draft, following the G2 form at line 62): "**G4 PASSED in simulation (c1 one-layer
receives only, narrowed after PR2) (<date>, user sign-off, P-<row>)** with the limitations of `<scored report>`: no
turner/stabiliser swap, no replanning, two-layer receives not covered." It is reported to U before it is marked
(P-214).

---

## 6. Machine time from a PR3 pass to the scored verdict (serial, one MuJoCo job at a time)

| Part | Low | High | Source |
|---|---|---|---|
| post_pr3 walk, merge 2, tests | 0.5 h | 1 h | report 45-203 s; test run 10.5 min (APPLY_ORDER_VARIANT_B validation 7) |
| D-3 compile + tours | 4.4 h | 7.6 h | D-3 README (compile 25-35 min; tours 4-7 h); P-188: 5-8 h |
| D45 stage 0 | 5.5 h | 14 h | STAGE0_READINESS (5.51 / 13.19 h for 20 trials); P-201 (2) |
| scored-block seed search ×2 | 0.1 h | 0.1 h | readiness G1 |
| scored compile | 2.3 h | 3.5 h | readiness §3 (+~0.3 h per replacement draw) |
| plan provenance | 3.3 h | 3.3 h | readiness §7 (3 workers) |
| freeze tests | 3 h | 3.5 h+ | `tools/freeze_tests.sh` header; P-187 N-R3-4 a |
| scored run | 55 h | 74 h | readiness (central ~57-59 h from PR2 measured walls, P14) |
| §7.6 re-runs | 4.8 h | 6.2 h | readiness §12 |
| verdict, re-judge, report | 0.2 h | 0.5 h | readiness §13 (`INFERENCE` 1-4 min per tool) |
| **total** | **~80 h** | **~114 h** | central ≈ 86 h (~3.6 days) |

Not included:
- the optional GIF (~3 h);
- each interruption, which loses one tour (≤ 3.5 h);
- low-memory waits (≤ 6 h each);
- human-gated time: the STOPs, and review rounds of revision 3 (days; G2 needed 7 rounds).

Reviews can overlap D-3, D45 and the compile, so `INFERENCE`: the calendar critical path is max(review rounds, ~16-30
h of pre-freeze machine work) + ~7 h of freeze work + 60-80 h of scored run and re-runs. Moving D45 after the scored
verdict (gap G-11) would remove 5.5-14 h from that path. Compute cap check (E2A): 8.95 + scored ≤ 120 h holds even
with two interruptions (readiness: 8.95 + 74 + 7 = 90 h).

---

## 7. Script and flag verification (`FACT`, read 2026-12-22; nothing executed)

| Script (branch) | Flags / modes used here, confirmed in the source |
|---|---|
| `tools/post_pr3.sh` (g4-post-pr3-plan; older copy on main until merge 2) | `--from STEP`, `--outcome PASS\|FAIL\|INCOMPLETE\|UNDECIDABLE`, `--name`, `--abandon-row P-<n>`, `--run-ended`, `--declare-ended P-<n>`, `--list`; steps as section 1 |
| `tools/post_pr3_lib.py` (g4-post-pr3-plan) | `launch-commit`, `selfcheck-key`, `mem-threshold`, `reading ... --launch-commit SHA`, `rejudge-compare`, `declare-ended`, `check-ended` |
| `D58_pr3_rca/apply_rulings.py` (g4-post-pr3-plan) | `--readings`, `--report`, `--records`, `--pr3-results-exist`, `--pilot-done`, `--out` |
| `fault_smoke_d3/{compile_plans.sh,make_trials.py,run_smoke.sh}` (main; `run_smoke.sh` changed on `g4-post-pr3-plan`) | no args; `run_smoke.sh --pilot-of-record PR<N> [--resume] [--print-pilot]` (G-1 closed, `4d89df6`) |
| `D58_pr3_rca/tools/readings_pr3.sh` (g4-post-pr3-plan; second review) | `--name`, `--run-ended`, `--trials` |
| `D58_pr3_rca/check_pr3_readings.py` (g4-post-pr3-plan) | `--pr3-results-exist`, `--records`, `--trials`, `--pilot-done`, `--plan-root`, `--expect-hold`, `--label`, `--out` |
| `run.py` (main) | `smoke\|scored`, `--trials`, `--smoke-dir`, `--dry-run`, `--stop-after`, `--stop-point` |
| `verdict.py` (main; `--run-stopped` from `g4-freeze-prep`) | `results`, `--mode`, `--trials`, `--plan-root`, `--excluded`, `--compile-failures`, `--selfcheck`, `--run-stopped` |
| `selfcheck.py` (main) | `rerun results key [--scratch] [--as-runner-worker]`, `compare` |
| `plan_provenance.py` (main) | `--plan-root`, `--workers`, `--only`, `--out` |
| `compile_batch.py` (main) | `--seeds`, `--k`, `--exclude-ranks`, `--allowed-tag`, `--workers`, `--keep`, `--out`, `--note`, `--n`, `--length` |
| `pilot_r2/check_plans.py` (main) | `--seeds`, `--plans`, `--allowed-tag`, `--gate-mm`, `--exclude-ranks`, `--tol`, `--out`, `--replace` |
| `scored_list.py` (main) | `[FILE] [--plan-root] [--skeleton]`; `SCORED_HOLDS = ("c1",)` |
| `D36_pilot_report/report.py` (main) | `results`, `--logs`, `--trials`, `--name`, `--no-ledger`, `--no-carry-slip`, `--out-dir`, `--robot-xml` |
| `tools/verify_g4.py`, `g4_criteria_dump.py` (main) | `--results`, `--trials`, `--compare`, `--skip-git-check`, `--require-artifacts`, `--full`, `--repo` |
| `tools/freeze_tests.sh` (main) | `--dry-run`; env `G4_SELFCHECK_RESULTS`, `G4_SELFCHECK_KEY` |
| `tools/apply_freeze_patches.sh` (g4-freeze-r3) | `--check`, `--selfcheck-key` |
| `fill_scored_trials.py` (g4-freeze-r3) | `--seed-list`, `--plans`, `--summary-json` (repeatable), `--compiler-commit`, `--min-free-mem-gb`, `--out`, `--report`, `--test-block`, `--repo` |
| `seed_search.py` (g4-freeze-r3) | `--seeds`, `--offset`, `--step`, `--rmax`, `--root`, `--names-root`, `--no-branches`, `--git`, `--ack`, `--own`, `--max-bytes`, `--out` |
| `run_scored.sh` (g4-freeze-r3) | `[--resume]`; env `G4_FREEZE_COMMIT`, `G4_MEM_THRESHOLD_JSON` |
| `pr2_mem_threshold.py` (g4-freeze-r3) | `results`, `--logs`, `--out` |
| `D45_drop_injection/run_stage0.sh` (g4-d45-inject) | `--approval P-NNN`, `--from TRIAL` |
| `D50_tour_gif/make_tour_gif.py` (g4-tour-gif) | `record\|frames\|encode`, `--stop-after`, `--out` |
| `tools/after_pilot_queue.sh` (g4-pr2-rca) | `--review-order`, `--config`, `--enable`, `--only-config`, `--wait-min`, `--wait-for-mujoco-free`, `--retry-failed`, `--pr3-abandoned`, `--list`, `--dry-run` |
| `D57_optionA_dev/{run_candidate.sh,decide.py}` (g4-optionA-dev) | `--candidate`, `--block`, `--n`, `--stop-after`, `--param`, `--wait-min`, `--retry-failed`; `decide.py --fired [--void] [--x6] [--q1-void] [--out]` |

---

## 8. Gaps (missing tools, stale text, undecided points)

Status update 2026-12-22 (branch `g4-post-pr3-plan`, under P-214): G-9, G-1 and G-2 are **closed** (rows below say
where); G-6 is cross-referenced to the freeze edit list on `g4-freeze-r3`. G-8 is partly closed (`6269bbc`, `d886854`; only the PR3 replay checkout and blob table remain). The
other rows are unchanged. Later the same day (after PR3 launched, before any PR3 record was read), the review fixes
closed G-3 and G-4 (rows below).

| # | Gap | Blocks | Kind |
|---|---|---|---|
| G-1 | **CLOSED** 2026-12-22, `4d89df6`: `run_smoke.sh --pilot-of-record PR<N>` (required, no default; `PR3` → `pilot_r3/logs` for `PILOT_DONE` and the launch commit), parsed before `cd`; `--print-pilot`; `frozen_check.py` and D-3 README wording; tests stop in argument parsing (29 pass). Not run. Was: `run_smoke.sh` pointed at `pilot_r2/logs` (line 58) for `PILOT_DONE` and the frozen-path base (kit C3; P-212 (6) authorises the re-pointing) | P6 | tool (non-frozen launcher) |
| G-2 | **CLOSED** 2026-12-22 (`e90c5982`): `merge2` now lists `g4-freeze-r3` (M2), then T1 R3, T2 R3B (01 → 01R), T3 P206 and the E4A/E7A commit in `APPLY_ORDER_VARIANT_B.md` order; `freeze` cites `PRELAUNCH_CHANGES.md` B1-B8 (P-211 (e)) and 01R; `d3` cites item C3 (was "T3") and `--pilot-of-record PR3`; `tools/test_post_pr3.py` checks the order and the citations. Was: 4 branches only, `SERIES_REAL` left with 01; "P1-P4" | P1, P13 | stale script text |
| G-3 | **CLOSED** 2026-12-22 (review finding 15): the placeholder rows are replaced by P-209, P-210 (2) and P-212 (5) in `post_pr3.sh` and `post_pr3_lib.py` (the mem-threshold `rule` string included); `tools/test_post_pr3.py::test_no_placeholder_rows_left`. Was: `P-NEW-P`, `P-NEW-R`, `P-NEW-B` printed | S3, S4 | cosmetic |
| G-4 | **CLOSED** 2026-12-22 (review findings 8, 15): the INCOMPLETE text cites P-210 (2) (abandonment takes the FAIL path, recorded in a row); `commit` is allowed for every outcome and `scope` for INCOMPLETE with `--abandon-row`. Was: "not decided by any row" | 3.0 | stale script text |
| G-5 | `scored_list.py` `min_free_mem_gb` comment (after 01R) cites the round-2 pilot of record / P-200 (2); P-212 (5) makes it max(PR2, PR3) | P13 text | freeze-time text |
| G-6 | `fault_smoke_d3/test_fault_smoke_d3.py` pins `len(FROZEN_PATHS) == 82`; the series makes 85 (01R review: 896 passed, 1 failed). Handled in the freeze edit list on `g4-freeze-r3` (edit P16). **Corrected 2026-12-22 (rehearsal section 7):** the pin is at line 298 after merge 2 (the G-1 commit `4d89df6` adds lines above it), and the file is in no freeze-test group, so it does not block the freeze tests; it is fixed so the suite stays green. A second pin of the same kind, `tools/test_post_pr2.py` (82 in the D10 re-judge test), is fixed by FC2 | P13 test suite (not the freeze tests) | freeze-time test edit |
| G-7 | Scored tooling (`fill_scored_trials.py`, `run_scored.sh`, `seed_search.py`, `pr2_mem_threshold.py` + tests) validated before B01 (docstrings still say "even c1 / odd straddle"); not in the 01R validation's 17-file test set; no recorded run under c1-only rules | P9-P14 | re-test needed |
| G-8 | **PARTLY CLOSED** 2026-12-22, `6269bbc` and `d886854`. Closed: D51's six record-only scripts are copied to `experiments/D58_pr3_rca/tools/`, with the pilot, record folder, trials and output folder as parameters (`pilot_cfg.py`, `run_offline.sh --pilot PR3`). PR3 is refused unless `pilot_r3/logs/PILOT_DONE` exists. PR2 defaults reproduce `D51_pr2_rca` and `D51_pr2_rca_t10` byte for byte (10/10 files each). `replay_pr3.py` takes a parameterised PR3 event (seed, plan, window) through D41's machinery; dry run by default, not run. 63 tests on synthetic inputs. D51 is unchanged. Closed 2026-12-22, `d886854` (written after PR3 launched at 17:16:02Z and before any PR3 record was read): `tools/fill_brief.py --pilot PR3` writes the PR3 scope brief (c1-only outcome; what PASS, FAIL and INCOMPLETE trigger under P-209..P-212 and sections 2, 3, 3.0, 3.3; the D58 readings as given). It needs PR3 `PILOT_DONE` before opening any input and refuses seeds other than 28163-28172, non-c1 holds and readings not from the pre-stated checker. PR2 mode output is byte-identical to `G4_SCOPE_DECISION_BRIEF_FILLED.md` (blob `ac2ca3d`) on the real PR2 inputs. 39 tests on synthetic inputs. `check_predictions*` is not ported, by decision (F4 details): T1/T2 are straddle-only, T4/T5a/T5b/T6 are P3/P4/P6/P5 with the same thresholds, and T3/T5c/T7 are not in the `b5c5f14` pre-statement. Review fixes 2026-12-22 (written after PR3 launched, before any PR3 record was read; response file `docs/RESPONSE_REVIEW_AFTER_PR3_TOOLS_2026-12-22.md`): `apply_rulings.py` applies R1-R7 beside the unchanged checker; `fill_brief.py` quotes both readings and takes the real report shape (51 tests); the run-ended declaration (`tools/run_ended.py`) is accepted by `pilot_cfg.py`/`run_offline.sh` (`D58_RUN_ENDED`), `replay_pr3.py` (`--run-ended`), `fill_brief.py` and `apply_rulings.py`; `replay_pr3.py` checks every `head` line and refuses without `HEAD_at_launch.txt` and while another MuJoCo job runs; `analyse.py` adds `n_nonfinite` for non-PR2 labels. PR2 outputs re-proved unchanged (fill_brief sha256 `d0844290…` = blob `ac2ca3d`; run_offline six records = `D51_pr2_rca`). Second review 2026-12-22 (`docs/REVIEW2_AFTER_PR3_TOOLS_2026-12-22.md`; written after PR3 launched and before any PR3 record was read): rulings V5 and V6 in the reading; the declaration checked against its run by one implementation (`run_ended.py`); `readings_pr3.sh` wraps the checker with the process check and the two fixed markers; `apply_rulings.py` checks processes and markers itself, refuses an unlisted missing record and reports every A2 attempt (A1); the six-outcome rehearsal is a committed test (`tools/test_post_pr3.py::test_six_outcome_rehearsal`, real `round2.kill_resume_check`, stand-in report and re-judge). 230 tests (48 + 182). PR2 outputs re-proved unchanged (fill_brief sha256 `d0844290…`; run_offline six records = `D51_pr2_rca`; the ten-record run is refused while PR3 runs). Not done: the runner-level rehearsal and `pilot_r3/dryrun/dryrun.sh` (under `pilot_r3/`, not edited while PR3 runs; finding 12). Open: a PR3 replay also needs a checkout of the PR3 launch commit and its blob table (after launch). Was: the D51 tools were PR2-bound (`run_offline.sh` PILOT_DONE path, no record-dir pass-through, `SETS`, PR2 presets) | F4, PR3 replays | tool |
| G-9 | **CLOSED** 2026-12-22T09:19:30Z, `b5c5f14` (time line `3109a28`), before any PR3 record existed: `experiments/D58_pr3_rca/PR3_PRESTATED_READINGS.md` (F1-F6 per-event readings, P1-P7 population readings, G1-G4 guard) and `check_pr3_readings.py` (refuses PR3 records without `--pr3-results-exist` and `PILOT_DONE`; PR2 calibration reproduces D51's readings; 24 tests) | F4 | decision / time-critical |
| G-10 | What a failing D-3 tour leads to is not decided: a controller fix voids PR3 (P-210 (2)) and P-209 forbids a fourth round | P6 | user decision |
| G-11 | D45 stage 0 placement: only "after D-3" (P-210 (3)) is decided; whether it precedes the freeze / scored run, and whether its result gates anything, is not stated | P7, critical path | user decision |
| G-12 | Timing of the P-208 (1) replays and P-208 (3) option-A work on the PASS branch (P-209 defers the replays "until after PR3"; they compete with D-3, D45 and the scored run for the one MuJoCo slot); on the FAIL branch whether U waits for them before deciding | both | user decision |
| G-13 | D36 `round2.py` `COUNTING_RULES` has `PR2` only: the PR3 report prints "no counting rule recorded" (kit C2; reading unaffected, P-210 (1) counts all). `fill_rev3_pilot.py` labels are PR2-oriented (kit C4) | S1, P12 | cosmetic / check at freeze |
| G-14 | D57 `run_candidate.sh` has no PR3 "launch without PILOT_DONE" guard (the queue's check 1b); matters only if started between PR3's starts | F8 if early | tool (minor) |
| G-15 | Whether the D-3 records (judged before series S) are re-judged at the freeze commit, as pilot records are (P-187 N-R3-6 a) | P13 | procedure |
| G-16 | No generator for the scored report (D36 `report.py` is pilot-oriented); title/summary with the scope phrase written by hand | P16 | tool / manual |
| G-17 | `README.md` line 9 headline is stale (says second and last pilot failed, scope pending) | now | doc |
| G-18 | Open item O-4 (a plan-gate failure on a scored draw: skip or stop the freeze); readiness recommends E1C (in Appendix B → 01R) | P11 | confirm with freeze set |
| G-19 | **CLOSED** 2026-12-22 (rehearsal section 7: stale): the path is recorded in `seed_search.py`'s docstring, `"/mnt/c/Program Files/Git/cmd/git.exe"`, and exists (`git version 2.55.0.windows.5`, read 2026-12-22); P9 and P13 pass it | P9, P13 | operator detail |
| G-20 | Order of P10 relative to the freeze row: the compile and list are pre-registration acts before the freeze; no row names when the compile may start beyond the P-183/P-187 rules (readiness: "U approves the act") | P10 | confirm (P-214 may apply) |
| G-21 | P-212 (6) lists "merge 2, the freeze, the D-3 smoke tours"; P-188 D-3 a, `post_pr3.sh` and `APPLY_ORDER_VARIANT_B.md` put D-3 (and D45) before the freeze | P5-P7, P13 | wording ambiguity |
| G-22 | Whether P-214's standing approval covers the PR3 verdict acceptance (P-212 (5)) and the scope decision (P-210 (2)); this runbook treats both as U's own | S2, F9 | user decision |
| G-23 | The jobs after PR3 (D-3, D45, the compiles, the freeze tests, the scored run, the replays and option A) beside the user's other project: P-218 covers PR3 only, and the launchers count every project's processes. Proposal and patches: `docs/PROPOSAL_LAUNCHER_PROJECT_SCOPE.md`; row drafted in `docs/ROWS_AFTER_PR3_DRAFT.md`. **Revised 2026-12-22 (review of the freeze fixes, findings 3, 4, 15):** scratch-clone jobs kept, unreadable map kept, every launcher also refuses on a project process with libmujoco mapped, wider name patterns; LS1-LS4 regenerated. Still open: `plan_provenance.py`, `selfcheck.py rerun` and `freeze_tests.sh` have no launcher check, so the one-job rule there is manual (U checks `ps` first) | P5-P15, F6, F8 | row + launcher patch |
| G-24 | `COMPUTE_CAP_H` counts wall time (`wall_s`): a slowdown of about 1.9 (1.5-2.0 on the readiness bracket) from CPU sharing would reach 120 h (`docs/PROPOSAL_LAUNCHER_PROJECT_SCOPE.md` section 3). **Revised 2026-12-22 (review of the freeze fixes, finding 5):** decided BEFORE the freeze commit (the cap is in frozen `run.py` and PREREG section 6), option B drafted as the recommendation in `docs/ROWS_AFTER_PR3_DRAFT.md` section 4b; after `PILOT_DONE`, `tools/compute_cap_projection.py --pilot PR3` gives the projection and the value (FACT on the PR2 records: 65.5-67.8 h with D10, so 120 h kept). U's decision; it amends P-187 #18 a | P12-P13 (decision), P14 | decision before the freeze |
| G-25 | `g7-techreport-update` (not this branch): line 892 names `pr3_readings.json` (the tool writes `pr3_pilot_final_readings.json`), line 895 lists the freeze before the D-3 tours (rehearsal section 7) | P1 (last merge) | stale text on another branch |
