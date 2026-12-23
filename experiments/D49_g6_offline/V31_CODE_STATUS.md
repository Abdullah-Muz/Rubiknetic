# State of the code for draft v3.1 (revision r2): memory, restart, launcher

2026-12-23, branch `g6-offline-tools`. UNSCORED; NOT IN FORCE. No simulation. Every crash and every memory value in the tests is made up. **`RESUME_ENABLED = False`.**
Answers to the code review: `RESPONSE_REVIEW_V31_CODE.md`. The rule itself: draft v3.1 §5.4 and §6.3.

## Where the rule sits

| Part | Code |
|---|---|
| wait for 6 GB over 10 minutes | `g6_interruptions.wait_stable`, `g6_exec.RunRule.wait` |
| readings every 30 s or 5 s, pause, stop, chained log | `MemoryWatch`, called by `RunRule.wait_for` |
| how the worker ended | `RunRule.worker_exit` |
| what the runner saw, into the registry first | `RunRule.interrupted` (line `run_ended`) |
| cause and consequence | `cause`, `next_step` |
| evidence file | `settle`; if the runner is gone: `g6_exec.py interruption --out DIR --trials FILE` |
| never begun | `void_begins` |
| checks | `problems`, `memory_problems` (integrity check); second version in `g6_rescore._interruptions` |
| no evidence, no opening | `verdict_refusal`, `g6_rescore._no_evidence`, `g6_pose_rescore.unproven_attempts` |
| pauses not counted against the cap | `without_pauses`, `RunRule.recorded` |
| go rule | `g6_go_rule.decide`, applied to the records by `g6_go.py`; a scored start needs its result |
| crash counts at the head of every report | `g6_exec.crash_report` |

## Why a pause cannot change the physics (code reading; bitwise proof AFTER PR3)

The operating system halts the worker process, also in the middle of a step, and later continues with the next machine instruction. Only code that reads the real clock could notice. `seq_tour.run`, the whole
tour, contains no clock call; in the other 11 files checked such calls sit in `main` and `run`, the files' own command-line paths. MuJoCo's compiled code was not read.

## Limits

1. The files cannot show whether a person opened a record by hand.
2. The registry and its heads file can be rewritten together (known limit of v2 §12).
3. "Outside" after a kill is an inference from signal, time and size.
4. If the runner is killed together with its worker, the solve is failed even if the cause was outside.
5. Not built: k on first attempts as its own number, the stop after 10 failures, the camera executor.

## S1 launcher

`s1_compile.sh` looks at no `PILOT_DONE` file. It needs a committed decision-log row with "G4 signed off" and "freeze commit" plus the full hash of an existing commit. It refuses while any G4 or G6 runner or
left-over worker is alive (the same check of workers in `s1p2_compile.sh`).

## Tests (WSL, MuJoCo blocked, one file at a time)

**On the final code (r2): 22 files, 464 passed, 7 expected failures, 0 failed.**

| File | passed | | File | passed |
|---|---|---|---|---|
| review_v31_code (reviewer's tests) | 17 | | rerun | 39 |
| interruptions | 36 | | rerun_no_record_b | 20 |
| v31_rules | 43 | | review2_changes | 20 |
| prereg_draft_v31 | 8 | | review2_g24_ivb | 17, 4 expected failures |
| pose_log | 29 | | prereg_draft | 14 |
| exec | 17 | | dry_verdict | 1 |
| rescore | 31 | | D53 executor | 30 |
| integrity | 61 | | D53 trial_list | 12 |
| futility | 21 | | D53 contract_check | 5 |
| record_order | 9 | | D53 registry | 6 |
| | | | D53 freeze_pin | 16 |
| | | | review_g24_ivb | 12, 3 expected failures |

**NOT RUN on the final code (battery stop):** `runner`, `docs_consistency`, `d53_findings`, `seed_audit`, `compile`, `c13_probe` and the D53 file `s1p2_compile` import or read changed files. They passed on
the version before (`1c3ebe7c`). The other older files (`stats`, `frozen_guard`, `s0`, `ledger`, `c1_only_planning`, three `reliability` files, `reasons`, `stage_solve`, `cost_choice`, `cube`, `adapter_contract`,
`draws`, `pipeline`, `recolour`, `g4_reason_mapping`, `verdict`, `s1_compile`, `prereg_draft_v3`) test code that did not change since they passed there; they were not repeated either.

**First runs that failed on this version, repaired:** one wrong figure in a test (8 instead of 9 %); an edited or cut memory log was not always found. The log is now chained over the whole file.

The older files run with one switch (`conftest.py`, `RESUME_WITHOUT_RULE = True`), because they resume lists without the rule. The tests of the rule and the reviewer's tests run without it.

## Added after the closure check (2026-12-23): `g6_go.py`, crash counts first

`test_d49_go.py` is new. Its end-to-end tests use two solves of six turns with lowered planned numbers; seven real records do not exist yet. On this code passed: go 16, interruptions 36, integrity 61, futility 21,
exec 17, rescore 31, rerun 39, dry_verdict 1, docs_consistency 14 (1 skipped), d53_findings 9, prereg_draft_v31 8, D53 executor 30. **`review_v31_code` was NOT RUN on this code**, by order: one of its tests crashes a real process
(README, last section). That test now runs only on request. The seven files left open above passed in the reviewer's closure check.
