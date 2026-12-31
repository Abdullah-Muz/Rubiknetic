# Response to the closure review of draft v3

2026-12-22, branch `g6-offline-tools`. Review: `REVIEW_DRAFT_v3_CLOSURE.md` (`da0a8b1b`), not edited. Each defect was checked in the code. No simulation, compile, render or
replay. v3 is unchanged; the changes are in `PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md`.

**All seven defects are confirmed. None is disputed.** For D4 I propose a better rule than the review does. For the reset problem I chose the second of the review's two repairs, for a
reason it did not have.

| Id | Check | What was done |
|---|---|---|
| **D1** | Confirmed: `g6_rerun.array_diffs` reports every array that only one run has, and a mismatch voids the run (P-202). `real_start.py` had no switch | The re-run keeps the log on; a test shows equal logs compare as equal. The effect of the log is tested by a separate preparation run with `pose_log: false` and its own comparison. It adds one short solve (3.3 h quiet, 6.2 h slow) |
| **D2** | Confirmed: `g6_runner.py:214` and `:250` compare with the true X, and v3 kept the redraw rule | Camera lists hold no solution, no plan and no redraw. A misreading runs and fails. The deciding function has no access to X. `g6_runner.py` changed on this branch; paper lists behave as before |
| **D3** | Confirmed | Item 5 only after all registered solves of the stage; the table says "10 run, 20 not run" |
| **D4** | Confirmed: 25 % | New rule that counts operations: a good robot (1 %) is stopped in 5 to 8 %, a poor one (4 %) passes in 1 to 5 % of cases. The review's "up to 5 attempts" gives 10.0 % and 8.4 % and takes up to 32 h of long solves. The fallback is fixed in advance: stage S only |
| **D5** | Confirmed | Missing or incomplete log: not solved, run can become final. Contradiction: not solved, and RERUN_REQUIRED. Both scorers apply it |
| **D6** | Confirmed. `FACT` (committed crash note): 343 MB available five minutes before PR3 broke off | 6 GB before a solve, checks every 30 s during it, pause below 2 GB, orderly end below 1 GB, one restart after a proven outside crash |
| **D7** | Confirmed: 61.5 h against 60 h | Now 43 h under the 60 h cap; P has a cap of 20 h; draws named |

**N1, reset between reading and tour.** Confirmed; my two-process idea is withdrawn. The review offers fixed cameras before anything moves, or one simulation. Fixed cameras alone are not
enough: G5 read 25 of 78 states from one view and 63 of 66 from two. So reading and tour share one simulation, with a pause. This needs the executor that G5 builds anyway.

**N1, leaks.** All five accepted (v3.1 §3.4). The test with a wrong X exists for the rule part; the full test needs the real executor.

**N2, G4.** The review is right and my note was wrong: G4 needs a short decision before its freeze. I agree with its recommendation, one sentence in G4's limits (V3-12).
**N2, independence of the re-scorer.** Accepted. The state is now recomputed a second time from the joint positions in `qpos`; the number of comparisons with the trace must be above
zero; the core's name is checked. Stale poses are found (tested on made-up data). Reading at the wrong moment is still not found.

**Code changed on this branch, no G4 frozen path** (tested against the list in `run.py`): `pose_log.py`, `seq_tour_adapter.py`, `real_start.py`, `g6_pose_rescore.py`, `g6_exec.py` (3 lines),
`g6_rescore.py`, `g6_combined.py`, `g6_integrity.py` (list of pinned files), `g6_runner.py`; new: `g6_camera_start.py`, `g6_go_rule.py`, `g6_interruptions.py`. No line that draft v2 §13 cites has moved.

**Not built:** the memory and restart rule is not wired into the runner (until then no G6 run may be resumed); k₁; the 10-failure stop; the camera executor and the binding of a record to its
reading. A camera list cannot be started today.

**Not run:** the older D49 and D53 test suites with these changes. Only my own test files were allowed.

| My tests (WSL, MuJoCo blocked, one process at a time) | Result |
|---|---|
| `test_d49_pose_log.py` | 29 passed |
| `test_d49_v31_rules.py` | 28 passed |
| `test_d49_prereg_draft_v31.py` | 8 passed |
| `test_d49_prereg_draft_v3.py` | 9 passed |
