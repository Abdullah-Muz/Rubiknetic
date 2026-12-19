# Your decisions after the round-2 pilot (one page, 2026-12-19)

Plain-language extract of `docs/DECISION_REGISTER_2026-12-19.md` (ids R-xx), updated for **P-201** (recorded
2026-12-19 before any PR2 result was read). Order = the order they come up. "Rec." = recommendation.

## Already settled (no action)

| id | What | Settled by |
|---|---|---|
| R-01 (order part) | Merge G4/G7 branches after PR2 as rehearsed; `g4-freeze-prep` only after the report says COMPLETE | P-201 (3) |
| R-02 | Smoke-tour file check = option B (controller files only) | P-201 (1) |
| R-03 | Use the 41-entry controller list | P-201 (1) |
| R-16 | Drop-injection stage 0 approved (items 1, 2, 6, 7; not the B-E_z hook or new fault branches) | P-201 (2) |
| R-18 | Machine order: smoke tours, then drop injection; one MuJoCo job at a time | P-201 (3) |
| R-27 | G5 and G6 branches merge only after the G4 freeze | P-201 (3) |

## Step 1: right after the pilot ends

| id | Question | Rec. |
|---|---|---|
| R-01 (set) | Approve merging the report tools (`g4-launcher-fix`, `g4-pr2-report`) so the report can run, **and `g7-repro-guide` with them** (it carries the independent re-judge, `tools/verify_g4.py`; no frozen or controller file; merge plan 9.8) | approve |
| new (A3b) | **Second, independent judge.** `tools/verify_g4.py` re-judges the PR2 records with its own code and is compared tour by tour with the official judge (criteria.py, via the report). If they agree, nothing to decide. If they disagree, the walk stops and you decide (fix a tool and re-report, or go on with the disagreement written into the brief and the decision-log row). Nothing is resolved automatically and the official P-200 (1) reading is never changed by it | agree = no action; disagree = look at the named tours first |
| — | **PR2 verdict** under P-200 (1): all tours pass + run COMPLETE + kill-resume OK + D8 OK → PASS. The report computes it; you confirm | confirm what the records show |
| R-08 | Decision-log row recording the PR2 result | worded from the report's fields |
| R-20 | Record the scored memory threshold (P-200 (2) formula) and the selfcheck record (P-200 (3)) | record the computed values |

## Step 2a: if PR2 PASSES

| id | Question | Rec. |
|---|---|---|
| R-15 (O-9) | May runner/tool code (not controller code) still change after PR2, if the controller files stay identical and a bitwise regression holds? | yes (A) |
| R-04 | Keep `run.py` on the allowed-to-differ list (its only pending change is a docstring) | keep, with a content review |
| R-12 (O-1) | Drop-watch rule stays as coded (changing it would void PR2) | keep (A) |
| R-13 (O-2) | C2c release-end fail-safe stays as coded | keep (A) |
| R-14 (O-8) | Smoke-tour details: hold c1, label D3F, timing, compile replacement rule | as listed in the register |
| R-17 | Record the G4 tour GIF (development tour 28146, ~3 h) and publish only if the re-run passes | yes, after the smoke tours |
| freeze | The freeze-time edits: recommended set in `docs/G4_FREEZE_EDITS_PROPOSAL.md` (independently checked: applies cleanly, one predicted test change) | adopt the recommended set |
| P-202 (2) | **Clearer failure reasons** (`docs/G4_REASON_MAPPING_PROPOSAL.md`). Today every clean tour that stopped online reads "OTHER". With the change it names the cause (stand contact → ROBOT_COLLISION, A7d drop / carry loss → HANDOFF_FAILURE). Your condition holds on D10: no pass/fail changes. Apply the judge change and the second judge's matching change together at the freeze; G6 then updates 16 tests | adopt (parts A, B, C together) |

## Step 2b: if PR2 FAILS or is INCOMPLETE

| id | Question | Rec. |
|---|---|---|
| R-11 | INCOMPLETE: resume by hand or abandon; does abandonment count as a failed round 2? | decide then (not settled anywhere) |
| R-09 | Scope of the root-cause analysis (read-only analyses, which replays, machine time) | brief after the report |
| R-10 | After the RCA: stop G4 with a negative result / new revision with a controller change (needs an exception to P-193 (e)) / re-scope | decide after the RCA |
| R-25 | How the failure enters the paper (negative-result section beside D10) | beside D10 |

## Any time (not blocked by the pilot)

| id | Question | Rec. |
|---|---|---|
| R-06 | Record that G5 unscored preparation in parallel with the G4 freeze is authorised | record yes |
| R-07 | Record that the G6 offline tools were built (nothing under frozen paths) | record yes |
| R-21, R-22 | G6: compile the 10 short-scramble plans after PR2; one-day parallel-speed test | after PR2 and its report |
| R-19 | Old G4 status documents: add a one-line "superseded by" note | one-line note |
| R-23, R-24 | Paper venue (IROS 2027, deadline 1 Mar, or RA-L) and repository anonymity | decide together |
| R-26 | User-name redaction branch (local only): merge / keep local / drop | your call |
| new | Seed block 34700-34739 used by G5 development: record as used (it overlapped the G6 proposal, which is being moved) | record |
| new | Fix "every cubie on a ball joint" in `docs/writeup/G1_G2_DRAFT.md:124` (centres are hinges) after PR2 | apply the prepared diff |
