# Second independent review of the after-PR3 tools (2026-12-22)

**Written after PR3 launched (2026-12-22T17:16:02Z, main `49cac47`) and before any PR3 record was read.** Nothing under
`pilot_r3/run/` or `pilot_r3/logs/` of the main tree was listed or opened; only the existence of `logs/PILOT_DONE` was
checked (absent). Same reviewer as `docs/REVIEW_AFTER_PR3_TOOLS_2026-12-22.md`. Reviewed: `g4-post-pr3-plan` at `b6d4765`
(tools `f6e91bc`, runbook and response `11f74ff`, rulings `f526cb5` with addendum `b6d4765`). No tool, ruling or earlier
review was changed. Labels: `FACT` = read in the source or observed in a test here; `INFERENCE`; `PROPOSAL`.

## Verdict: READY WITH CHANGES

- **The first review's findings are fixed**: 14 closed, 1 partly closed (stale runbook text).
- **A clean, synthetic 10 of 10 reads PASS from launch to the merge STOP** with the real runner, scorers, report and walk.
- **One change is needed before results are read (finding 1):** a lost exit line in a start log turns a clean 10 of 10
  into FAIL.
- **Findings 2-5 should be fixed or ruled on before the step they affect.** None gives a PASS to a run with a failing or
  missing tour.

## 1. New findings

### High

**1. A clean 10 of 10 reads FAIL if a start log lacks its `start<k> exit N` line.** `FACT`.
- The kill-and-resume check then returns PENDING, not FAIL (`experiments/D36_pilot_report/round2.py:347-394`).
  `tools/post_pr3_lib.py:264-268` treats anything but PASS as FAIL.
- Seen end to end in the scratch clone: 10 of 10 tours pass, re-judge AGREE, D8 PASS, check PENDING, reading **FAIL**, with
  no failing tour. My harness had overwritten the line. With the line intact, the same records read PASS.
- P-212 (2) fails PR3 on "a kill-and-resume check FAIL", and PENDING is not FAIL. `fill_brief.py:139, 460` already calls
  PENDING "outside the rule", so the two tools disagree.
- `INFERENCE`: unlikely with the real launcher, which appends and stops leftover workers first. A closed terminal or a
  reboot just after the last record could cause it.
- Fix: with run state COMPLETE, a check other than PASS or FAIL gives UNDECIDABLE and names the pending checks.

### Medium

**2. The run-ended declaration is weakly tied to the run it describes.** `FACT`.
- The row is checked by pattern only: `--declare-ended P-999` is accepted with no such row in the log
  (`post_pr3.sh:113-115`; test N7). `--abandon-row` and `replay_pr3.py --allow-concurrent` behave the same way.
- `check_ended` (`post_pr3_lib.py:318-329`) and `tools/run_ended.py:29-45` do not compare the declaration's launch commit
  with `HEAD_at_launch.txt`, or its time with the last start. A 2020 declaration naming another commit is accepted
  (N10). A declaration made before a manual resume therefore stays valid during and after it.
- A declared run can read PASS if all 10 records are clean, although the script prints "PR3 cannot PASS"
  (`post_pr3.sh:169`; N6 and end to end). The check file does not record that `PILOT_DONE` was absent, so an interruption
  is visible only in the console text, the declaration and the brief.
- Fix: look the row up in `docs/DECISION_LOG.md`; compare the launch commit; refuse a declaration older than the last
  `STARTS.txt` line; write `ended_by` into the check file. Rule on whether a declared run may PASS (`PROPOSAL`:
  UNDECIDABLE).

**3. The checker and `apply_rulings.py` can read records while a run is alive.** `FACT`.
- Neither looks for a live process. `PILOT_DONE` stays in place during a manual resume, and so does a declaration.
- The checker accepts any existing file as `--pilot-done`; `apply_rulings.py:274-284` accepts any file named `PILOT_DONE`,
  such as PR2's (N11). `post_pr3.sh`, `run_offline.sh` and `replay_pr3.py --execute` do check processes.
- Fix: add the process check, and a fixed marker path for PR3 sets, to `apply_rulings.py`. The checker is a fixed file,
  so runbook F4 should require the S0 process check just before it and allow only the two named markers.

**4. Ruling A1 is only half implemented.** `FACT`.
- The first failing decision decides, with its own pose, as ruled. The second attempt's values, which A1 wants reported
  beside it, are missing (`apply_rulings.py:122-142`). With 56.30 mm then 56.47 mm at 3.4 degrees, neither the second
  aperture nor its pose appears in the output (test A1).
- The checker's own `a2_attempts` gives the second attempt the first attempt's pose, so it cannot fill the gap.
- Fix: list every attempt with phase, aperture, band and own-pose misB_z.

**5. `apply_rulings.py` skips R3 and R4 silently if it cannot find the records.** `FACT`.
- `:304-307` ignores a missing file, and the default folder is relative. Run from another folder, the same input gives P1
  HELD instead of UNDECIDABLE (N12).
- `INFERENCE`: the normal path is protected, because the default marker is also relative. List D, with an absolute
  declaration path, is not.
- Fix: refuse if a trial that the readings do not list as missing has no record file.

### Low

**6. V1 can replace a clear FAIL with UNDECIDABLE.** `FACT`: AGREE also covers reason, first failing criterion and id sets
(`post_pr3_lib.py:176-179`). If both scorers fail the same tour but differ on its reason, the reading is UNDECIDABLE.
Fix: list the tours that fail under both scorers in the check file, and state that P-212 (2) then leaves no way to PASS.

**7. V4 ignores everything after the first `+`.** `FACT`: `post_pr3_lib.py:195-196`; `<launch>+dirty+smoke` passes (N3).
`run.py:1341` writes only `+smoke`. Fix: require exactly `<launch commit>+smoke`.

**8. A failed `ps` counts as "nothing running".** `FACT`: `post_pr3.sh:162`; with a `ps` that fails, the declaration is
accepted (N9). Fix: refuse if `ps` fails or prints no lines.

**9. `kill_resume 0` with the check "n/a" would read PASS.** `FACT`: `post_pr3_lib.py:264` (N5). P-212 (2) says the planned
stop and resume are repeated. Fix: UNDECIDABLE for PR3.

**10. The brief does not check which report the ruled file used.** `FACT`: `check_rulings` (`fill_brief.py:926`) compares
the readings hash but not `inputs.report_sha256` (test B4), so R5's list of tours could come from another report.

**11. Runbook details.** `FACT`.
- The summary still says "Four waiting branches", and that the D-3 launcher change is one "nobody has written yet".
- Lists A and B write the readings and the brief into this worktree, but no step commits them before merge 2.
- F4 and F5 use fixed names, so a second walk (`pr3_pilot_final_2`) needs its own output names and report path.
- The manual resume has no exact command or log file name.
- `fill_brief.py` refuses readings made with `--trials`, which F4 suggests for an unreadable exception record.

**12. `dryrun.sh` no longer runs on today's `main`.** See section 4.

## 2. First-review findings

My own first-round cases were re-run with my inputs, not the author's tests.

| # | Status | Evidence |
|---|---|---|
| 1 | Closed | V1: `post_pr3_lib.py:249-250`; after a disagreement or a skipped re-judge every PASS step is refused (W1, W2) |
| 2 | Closed | Own library `post_pr3.sh:156-160`; this branch merged first `:430`; no conflict with `49cac47`, `g4-freeze-prep`, `g4-freeze-r3` or `g4-postpilot-prep` |
| 3 | Closed by ruling V2 | Printed at `post_pr3.sh:340-342, 362-364`; a real start 3 in the clone reads FAIL on the two expected checks |
| 4 | Closed | `post_pr3_lib.py:112-113`; real tools, one record missing: AGREE, then INCOMPLETE |
| 5 | Closed | `fill_brief.py:850-856`; B1 on the real report shape |
| 6 | Closed | V3: `post_pr3_lib.py:242-248`; 9 of 9, 1 of 1 and PR2 ids are UNDECIDABLE (W3, W3b) |
| 7 | Closed | V4: `:251-255` (W4); postmerge refuses an uncommitted controller edit, `post_pr3.sh:461-464` (W5) |
| 8 | Closed; the new route has finding 2 | `post_pr3.sh:117-124, 165-181, 207`; commit and abandoned scope reached with the real tools (W6, W7) |
| 9 | Closed | Runbook lines 605-611, paths checked by reading; not run |
| 10 | Closed | `fill_brief.py:1052`; the brief names the three tours without an event (B3) |
| 11 | Closed | Runbook 533-537; `run_offline.sh:23-24` |
| 12 | Closed; see finding 10 | `fill_brief.py:913-922` (B2) |
| 13 | Closed, by reading | `analyse.py:115-116, 131-132` |
| 14 | Closed, by reading | `replay_pr3.py:174-217` |
| 15 | Partly closed | P13, P-217, P-218 and the placeholders are fixed; the summary is stale (finding 11) |

## 3. Rulings against the code, and against the approved rows

- **V1, V3, V4, R1-R7, A2-A5 match the code**, apart from findings 5 and 7. V2 matches `round2.py`, except for PENDING
  (finding 1). **A1 is half done** (finding 4).
- **A3 is correct in the code** (`apply_rulings.py:314-315, 199-203`). A failing tour with no event, or with only a flag
  mismatch, gives NOT_EXPLAINED; NO_FAILURE_EVENT appears only when no tour fails. With a C1 event in another tour the set
  reads PARTLY_EXPLAINED.
- **No ruling is looser than P-210, P-211 or P-212 in the sense of making a PASS easier.** Two notes:
  - Finding 6: V1 can send a failed PR3 to the user as UNDECIDABLE.
  - A3 replaces the pre-stated NO_FAILURE_EVENT with NOT_EXPLAINED. That is a stronger statement, not a "less
    conclusive" one as the rulings file says of all of them. It should be quoted as "no PR2 mechanism shown in the
    records", not as evidence of a new mechanism.

## 4. The questions about new attack surface

- **PASS by option?** Only `--declare-ended` with `--run-ended`, and only for 10 clean records (finding 2). The other options
  cannot change the reading.
- **Records read while PR3 runs?** Not through `post_pr3.sh`, which refuses while the run is alive, also for the
  declaration (N8). Yes through the checker and `apply_rulings.py` (finding 3).
- **An interruption hidden?** A resume is always visible as a third start in `STARTS.txt`. An end without `PILOT_DONE` is
  not recorded in the check file (finding 2).
- **A clean 10 of 10 refused?** Not by V4. CRLF, trailing blanks, no final newline and a repeated launch block all still
  read PASS (N1); an abbreviated commit reads UNDECIDABLE, never PASS (N2). PR2's committed files have the expected form:
  full commit in the head file, the same commit with `+smoke` in the manifest. A docs-only commit between the two planned
  starts does not matter. Finding 1 is the one case found.
  `INFERENCE`: a commit to `main` that touches a frozen path before the reading would make it INVALID, so nothing should
  be merged before S4.
- **Another worktree?** The rehearsal ran this worktree's script on a separate clone and it worked.
- **The pilot dry run and V4:** V4 does not break it, by reading. The clone's HEAD does not move between the launch line and
  the manifest, and the later merges come after the reading. But `dryrun.sh` stops earlier on today's `main`: line 49
  applies the P-200 (4) patch and line 54 applies B01, both already merged, and `git apply --check` fails for both. It
  was not run: `run.py:1214-1218` imports MuJoCo to record its version. Fix: skip patches already on `main`.

## 5. Runbook section 1.1, the five lists

| List | Result |
|---|---|
| A PASS | Steps 1-2 run with the real tools; steps 4-5 on stand-ins only. Missing: a commit of the step 3 outputs before merge 2. |
| B FAIL | Order and arguments are right. Same missing commit. |
| C INCOMPLETE | Run with the real tools through commit and the abandoned scope STOP. A resume reads FAIL, as V2 says. |
| D Interrupted | Refusal, declaration and `--run-ended` run with the real tools. If the user resumes after declaring (through list C), the old declaration still applies and cannot be replaced (finding 2). |
| E INVALID | Right; commit is the only step offered. |

## 6. What was tested

All in throwaway clones in the session scratch folder, one job at a time.
- **End-to-end rehearsal at `49cac47`.** `run.py`'s own `main()`, the kit's stand-in executor and synthetic records, then
  the real `report.py`, `g4_criteria_dump.py`, `verify_g4.py` and this branch's `post_pr3.sh`. Every import of `mujoco` was
  blocked in the parent and all workers, and `environment()` was replaced, so MuJoCo was not loaded.

  | Case | Reading |
  |---|---|
  | clean, planned stop and resume | PASS |
  | the same, `start1 exit 3` line lost | FAIL (finding 1) |
  | last record missing | INCOMPLETE |
  | the same, then a real start 3 | FAIL |
  | last record missing, no `PILOT_DONE`, declared | INCOMPLETE |
  | clean, no `PILOT_DONE`, declared | PASS (finding 2) |

- **42 cases of my own, all with the result I expected.** The W, B, R and A2-A4 cases confirm fixes; most N cases, A1 and
  B4 confirm the findings above.

Not tested: any PR3 record, any simulation or replay, the author's own test suites, and the freeze patches.
