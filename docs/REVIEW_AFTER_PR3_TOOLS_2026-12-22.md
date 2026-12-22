# Independent review of the after-PR3 tools (2026-12-22)

**Written after PR3 launched (2026-12-22T17:16:02Z, main `49cac47`) and before any PR3 record was read.** Nothing under
`pilot_r3/run/` or `pilot_r3/logs/` was listed or opened; only the existence of `logs/PILOT_DONE` was checked (absent).
Reviewer: an AI assistant working alone, not the author of the tools. Reviewed: branch `g4-post-pr3-plan`, head
`962e9e0`. No tool, reading, decision row or frozen file was changed. Labels: `FACT` = read in the source or observed
in a test here; `INFERENCE`; `PROPOSAL`.

## Verdict: READY WITH CHANGES

- **A complete PR3 (10 records), walked in order, is read correctly.** One failing or void tour gives FAIL. An extra
  record or a repeated ledger line gives UNDECIDABLE. None of these can give PASS.
- **The PASS reading is not tied to the second scorer, to exactly 10 tours, or to the launch commit** (findings 1, 6, 7).
- **The INCOMPLETE path does not work as written** (findings 3, 4, 5, 8).
- **The PASS branch stops at D-3 on `main`**, because no step merges this branch (finding 2).
- **Seven points in the pre-stated readings need a written ruling before any record is read** (section 3).

Findings 1 and 3 and section 3 should be settled before results are read. The others can wait for the step they affect.

## 1. Findings

### High

**1. A PASS does not require the re-judge to agree, or to have run.** `FACT`.
- `tools/post_pr3.sh:239-252` stops on a disagreement, but the continue command it prints is `--from reading`. The
  reading (`:261`) only copies the status: `tools/post_pr3_lib.py:275` writes `NOT RUN` if the file is absent, and
  `reading()` (`:176-235`) never uses it.
- Tests W1 and W2: with a disagreement on s28165, and with the re-judge skipped, the reading is PASS. With the
  disagreement, `--from freeze --outcome PASS` is accepted.
- Fix: the reading is UNDECIDABLE unless the status is `AGREE`. If the user wants to go on after a disagreement, add an
  explicit option that names the decision row and is written into the check file.

**2. `g4-post-pr3-plan` is never merged, so `main` keeps the old scripts.** `FACT`.
- The merge-2 list (`tools/post_pr3.sh:351-355`, runbook P1) has five branches and not this one. Runbook S1 runs
  `bash tools/post_pr3.sh` from the main tree, which is the old version: no `g4-freeze-r3`, "P1-P4", no SC1 patches.
- `run_smoke.sh --pilot-of-record PR3` (`:399`, gap G-1) exists only here. `main`'s launcher exits 2 (usage) on it.
  Without arguments, `main`'s launcher uses PR2's marker and PR2's launch commit as the frozen-path base.
- Fix: after `PILOT_DONE`, run `bash /mnt/c/dev/Rubiknetic_wt_post_pr3/tools/post_pr3.sh` (it still works on the main
  tree, and its library is identical on both). Add this branch as the first merge of merge 2. `git merge-tree` shows
  no conflict with `49cac47` or with `g4-freeze-prep`.

**3. A manual resume can never give a PASS.** `FACT`.
- P-210 (2), runbook 3.0 and the `derive` STOP offer a manual resume. The kill-and-resume check fails if any start has
  k >= 3 or if start 2 did not exit 0 (`experiments/D36_pilot_report/round2.py:387-390`), and a failed check fails
  PR3 (P-212 (2); `post_pr3_lib.py:223`).
- Test W11: PR2's real section b, with start 2 exit 3 and a start 3 added, gives FAIL on exactly those two checks. The
  reading of an otherwise clean 10 of 10 is then FAIL.
- Fix: a ruling before results are read. Either a resumed PR3 cannot pass, and the user is told so before choosing to
  resume, or the check covers only the scripted stop and first resume. The tools currently apply the first.

### Medium

**4. A missing record is reported as a scorer disagreement.** `FACT`.
- The report lists a row for every registered trial (`report.py:391-394`), and `verify_g4.py` compares only records.
  `post_pr3_lib.py:146` requires the two counts to be equal.
- Test, real tools on a copy of PR2's records with one removed: `verify_g4.py` exits 0 and 9 of 9 agree, yet the
  status is DISAGREE. The walk stops there and does not reach INCOMPLETE. The existing test misses it because its
  stand-in report omits the missing rows.
- Fix: compare over trials that have a record, and list the missing ones separately.

**5. `fill_brief.py --outcome INCOMPLETE` refuses every real incomplete report.** `FACT`.
- `experiments/D58_pr3_rca/tools/fill_brief.py:834-836` needs section a's ids to equal the recorded tours, but section a
  also lists trials without a record (test B1). The check file also names those trials as failing (`post_pr3_lib.py:228`).
- Fix: ignore rows with `present: false` in both places, and use the real report shape in the test.

**6. The reading does not require 10 tours or the seeds 28163-28172.** `FACT`.
- `post_pr3_lib.py:220-226` uses n = len(trials). Tests W3 and W3b: 9 of 9, 1 of 1 and ten PR2 seed ids labelled PR3
  all read PASS.
- `INFERENCE`: this cannot happen by itself, since the launcher checks the whole block and both scorers compare the list
  with the manifest. `fill_brief.py` already checks the seeds.
- Fix: UNDECIDABLE unless the ids are exactly s28163-s28172.

**7. The launch commit and a dirty tree are shown, not checked.** `FACT`.
- `HEAD_at_launch.txt` is never compared with the manifest commit (`post_pr3.sh:130-133, 183`). Test W4: a report naming
  another run commit still reads PASS.
- Tracked changes only print a warning (`:186`). The postmerge zero-diff compares two commits (`:381`), so an
  uncommitted controller edit passes as "empty" (test W5).
- `INFERENCE`: the runner and the D36 integrity check do refuse dirty or changed frozen paths, which limits the risk
  while results are produced.
- Fix: refuse the reading if the manifest commit (without its `+smoke` suffix) differs from the launch commit; refuse
  postmerge if `git status --porcelain -- <CONTROLLER_PATHS>` is not empty.

**8. INCOMPLETE and INVALID have no route to a commit, and an interrupted run has no route at all.** `FACT`.
- `commit` is refused for INCOMPLETE and for UNDECIDABLE (`post_pr3.sh:148-151`; tests W6, W7). Runbook S4 gives the
  commit command for any outcome, and 3.0 sends an abandoned run to the FAIL path, which the script refuses. For an
  INVALID run the script prints a continue command that it then refuses. P-193 (e) requires every pilot to be reported.
- After Ctrl-C the launcher writes no `PILOT_DONE` (`pilot_r3/run_pilot.sh:138, 147`); `INFERENCE`: nor after a reboot.
  The manual resume does not write it either. Every tool then refuses, even once all 10 records exist (test W8).
- Fix: allow `commit` for all outcomes, and `scope` for an abandoned INCOMPLETE given a decision row. State in the runbook
  who writes `PILOT_DONE` after an interruption, and when.

**9. The command for the pre-stated checker fails as written.** `FACT`.
- `PR3_PRESTATED_READINGS.md` section 6 says "repo root". On `main` the script does not exist. In this worktree the
  marker is absent, so it refuses (run here: exit 2, G3). Runbook F4 gives no command.
- Fix, in the runbook only (the readings file stays fixed); `PROPOSAL`, not run, because PR3 has not ended:
  ```bash
  cd /mnt/c/dev/Rubiknetic && /home/fwdev/.venvs/rubiknetic/bin/python -B \
      /mnt/c/dev/Rubiknetic_wt_post_pr3/experiments/D58_pr3_rca/check_pr3_readings.py --pr3-results-exist \
      --out /mnt/c/dev/Rubiknetic_wt_post_pr3/experiments/D58_pr3_rca/results/pr3_readings.json
  ```

**10. The brief can show "EXPLAINED" beside failing tours that have no event.** `FACT`.
- `fill_brief.py:943-963` does not compare the failing tours with the tours that have events. In the author's own FAIL
  test, four tours fail, one event exists, and the brief says EXPLAINED_BY_PR2_MECHANISMS (test B3).
- Fix: list failing tours without an event next to the set reading. See also ruling R5.

### Low

**11. `run_offline.sh` stops for all tours if one record is missing or is a harness exception.** `FACT`:
`tools/extract_tables.py:198-199` raises FileNotFoundError or KeyError `plan`. It fails loudly, but the output folder
stays and must be replaced. Fix: document passing an explicit trial list and a new `--out`, and state the omitted tours.

**12. `fill_brief.py` does not check where the readings came from.** `FACT`: `:869-879` accepts another `records_dir`, and
missing records with a COMPLETE report (test B2). Fix: require the PR3 folder and no missing records when COMPLETE.

**13. NaN values are left out of the over-limit counts without a note.** `FACT` (read, not run):
`tools/analyse.py:108-115` counts NaN in `n` but not in `n_over_limit`. Fix: add an `n_nonfinite` field.

**14. `replay_pr3.py` has loose guards.** `FACT` (read): `:178-182` compares only the first `head` line and skips the check if
the file is absent; `:169` looks only for `run.py` and `run_pilot.sh`, not other MuJoCo jobs. Fix before any `--execute`.

**15. Stale runbook text.** `FACT`: P13 omits SC1_01, SC1_02 and P-217 (3), which `post_pr3.sh` does list; P-218 is not
mentioned; gaps G-3 and G-4 are still open in the script text.

## 2. The runbook walked on paper

| Outcome | Result |
|---|---|
| PASS | S0-S4 work. P1 lacks this branch (2); P6 then fails on `main`. Files for P1-P13 were looked up by branch: those named by `post_pr3.sh` all arrive with merge 2, except this branch's launcher. |
| FAIL | S1-S4 and the scope STOP work. F4 needs the command in 9 and, for exception records, 11. F5 works with absolute paths. F6-F8 use files that exist in their own worktrees. |
| INCOMPLETE | Stops early at the re-judge (4); no brief (5); no commit (8); a resume cannot pass (3). |
| Interrupted, no `PILOT_DONE` | Every tool refuses, with no written way on (8). |
| INVALID | Correctly UNDECIDABLE; then no commit step (8) and no brief. |

## 3. Pre-stated readings: rulings needed before any record is read

The thresholds, comparison directions, minimum counts and labels of F1-F6, P1-P7 and G1-G4 match the code, apart from
the points below. Neither fixed file should change. The rulings go in a separate dated note, and the checker's output
is reported as it is, with the ruling beside it. The last column is a `PROPOSAL`.

| # | Point (`check_pr3_readings.py`) | Proposed ruling |
|---|---|---|
| R1 | One turn over both limits makes two events (`:316-321`). With no C1 or C5 signature it reads NONE and DRIFT_WITH_CORE, and the set reads PARTLY_EXPLAINED (test C6). A drift failure alone, with core rotation 1.6° and no signature, reads EXPLAINED (C7), although F3 says to read it by F2. | Count one event per turn, read by its F2 label; NONE is not explained. |
| R2 | If the only event is a FLAG_MISMATCH, the set reads EXPLAINED (`:444-447`, C2). The text supports either this or NO_FAILURE_EVENT. | NO_FAILURE_EVENT, plus the hand check. |
| R3 | For a failure on the second closing attempt, misB_z is taken from the first attempt's H1 pose (`:275-277`). An offset of 3.4° then reads as BASELINE (C4). The text says "H1_k" and does not mention retries. | Use the failing attempt's own H1 pose; report both. |
| R4 | A NaN aperture on a first closure is dropped, and P1 can read HELD (`:364-369`, C1). The code's "non-finite" branch catches only infinity. | P1 is UNDECIDABLE if any first closure is non-finite. |
| R5 | A tour can fail criteria that F1 does not list (handoff pose, D8, contacts). F6 then describes only the tours with events. | F6 is quoted with the list of failing tours that have no event; if there is one, the set is at most PARTLY_EXPLAINED. |
| R6 | P1-P7 are scored even when F6 is NOT_DECIDABLE. P2 reads HELD with a record missing (C5). | P outcomes on an incomplete set are provisional and not quoted as HELD. |
| R7 | Labels not in the text (UNSCORABLE, DRIFT_UNSCORABLE, A2_UNKNOWN, A2_WIDE_UNKNOWN_POSE, A2_IN_BAND) count as "not explained" (C9). A NaN core rotation with a drift failure reads DRIFT_WITHOUT_CORE (`:319-320`, C8). | These mean "not decidable", never "a new mechanism". |

Two smaller points, no ruling needed: a missing core value with a failed flag gives only FLAG_MISMATCH (C3), and the "not
testable" column prints as UNDECIDABLE.

## 4. What was tested

All in a throwaway clone in the session scratch folder, with imports of MuJoCo blocked and one Python process at a time.
- **Real scorers on five copies of PR2's committed records** (`verify_g4.py`, `g4_criteria_dump.py`, D36 `report.py`,
  `post_pr3_lib.py`). Two integrity checks (artifact files, git diff) were stubbed because they cannot hold in the
  clone. The PR2 label was allowed and the trial holds were set to c1 for the reading.

  | Copy | Re-judge | Reading |
  |---|---|---|
  | unchanged (PR2, 7 of 10) | AGREE | FAIL |
  | one record missing | DISAGREE (false, finding 4) | INCOMPLETE |
  | one extra record | DISAGREE | UNDECIDABLE |
  | one ledger line repeated | DISAGREE | UNDECIDABLE |
  | one tour marked void | AGREE | FAIL, the void tour named |

- **31 adversarial tests on synthetic inputs, 31 pass.** Most assert the behaviour described above, so a pass confirms
  the finding, not that the tool is right.
- **`run_offline.sh --pilot PR3`** on PR2's records under synthetic PR3 ids: exit 0. The 56 turns and 76 closures equal an
  independent count, with no row dropped.
- **The branch's own tests** for these tools: 145 pass.

Not tested: any PR3 record, any replay or simulation, the PASS steps after `freeze`, and the freeze patches.
