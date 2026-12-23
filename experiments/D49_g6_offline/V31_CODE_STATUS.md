# State of the code for draft v3.1: memory, restart, launcher (for the independent review)

2026-12-22, branch `g6-offline-tools`. UNSCORED; NOT IN FORCE. No simulation. Every crash and every memory value in the tests is made up.

## What is in force in the code

| Rule (draft v3.1 §5.4, §6.3) | Where |
|---|---|
| before a solve: 6 GB free at every reading for 10 minutes | `g6_interruptions.wait_stable`, called by `g6_exec.RunRule.wait` |
| every 30 s: reading logged; pause below 2 GB; go on at 6 GB; end below 1 GB or after 6 hours of pause | `MemoryWatch.tick`, called by `RunRule.wait_for` while the solve runs |
| facts of the machine stored when a solve begins, and one line in the attempt registry | `RunRule.begin` (BEGUN.txt field `machine`, registry line `run_begun`) |
| evidence file per interrupted attempt, never overwritten, sources named, SHA-256 in the registry | `settle`; if the runner itself died: `g6_exec.py interruption --out DIR --trials FILE` |
| one restart after a proven outside crash; a second one: failed | `cause`, `next_step`, `g6_exec.startable` |
| inside or unproven crash: failed, **and the run is not resumed**; its other solves count as failures | `not_resumable`, `ended` |
| no evidence file: no resume; the verdict refuses **before it opens a record** | `resume_rule_problems`, `verdict_refusal` |
| evidence written after a verdict was run proves nothing | `opened.jsonl` beside the run folder |
| missing, altered or extra attempt or evidence: INVALID | `problems` (integrity check) and, written a second time, `g6_rescore._interruptions` |
| every attempt in every report | `interruptions` in the primary, re-scored and combined verdict |

**Switches.** The rule is on for a list with `interruption_rule: "v3.1"`; a real start needs it. **`RESUME_ENABLED = False`: every resume is refused until the review is done.**
A list without the rule is never resumed. A scored list without the rule or without the pose log can never get a final verdict.

**Stricter than the text of v3.1:** an unproven crash ends the whole run, not only the solve. This follows the coordinator's order ("without it the run cannot be resumed").

## Why a pause cannot change the physics (code reading; bitwise proof AFTER PR3)

- The pause is a signal of the operating system (SIGSTOP, SIGCONT) to the worker process. It does not wait for the end of a step: it can fall between two steps or inside
  one. The process keeps its memory and registers and goes on with the next machine instruction.
- Only code that reads the real clock could notice. In the stepping code of the 12 executor files checked, `time` is used in `main` and `run` functions only, to fill `wall_s`
  or to slow a viewer. Controllers and monitors use simulated time and step counts. Test: `test_no_clock_is_read_inside_the_stepping_code`.
- Not shown: a real tour with a pause compared bit for bit with the same tour without one. **To be done after PR3**, before the first run with this rule.

## Limits

1. The files cannot show whether a person opened a record by hand. They show only whether a verdict was run.
2. Someone who restarts WSL on purpose produces "outside" evidence.
3. If memory disappears within 30 seconds, no low reading is logged and the crash stays unproven. Then the run ends.
4. The registry and its heads file can be rewritten together (known limit of v2 §12).
5. Not built: k on first attempts as its own number (the verdict lists attempts per passing solve), the stop after 10 failures, the camera executor.

## S1 launcher

`s1_compile.sh` no longer looks at any `PILOT_DONE` file. It needs a committed decision-log row with "G4 signed off" and "freeze commit" plus the full hash, and that commit must
exist. It refuses if any G4 or G6 runner is alive, also a left-over worker that is known only by its environment marker (the same in `s1p2_compile.sh`).

## Test results on this code (2026-12-22/23, WSL, MuJoCo blocked, one file at a time)

**All 48 files ran: 764 passed, 5 skipped, 7 expected failures, 0 failed.** No file loads MuJoCo, so none was left out for that reason.

| Older D49 files | passed | | Older D49 files | passed |
|---|---|---|---|---|
| dry_verdict | 1 | | g4_reason_mapping | 43 |
| stats | 3 | | record_order | 9 |
| frozen_guard | 3 | | prereg_draft | 14 |
| s0 | 4 | | review2_changes | 20 |
| ledger | 6 | | s1_compile (changed) | 39 |
| c1_only_planning | 8 | | verdict | 20 |
| reliability_update | 7 | | c13_probe | 11 |
| reliability_c1 | 6 | | seed_audit | 17, 1 skipped |
| reasons | 23 | | compile | 13, 2 skipped |
| stage_solve | 10 | | review_g24_ivb | 12, 3 expected failures |
| reliability_update_final | 7 | | review2_g24_ivb | 17, 4 expected failures |
| cost_choice | 11 | | rerun_no_record_b | 20 |
| cube | 13 | | rescore | 31 |
| adapter_contract | 7 | | exec | 17 |
| runner | 9 | | integrity | 61 |
| draws | 12 | | rerun | 39 |
| pipeline | 13, 1 skipped | | docs_consistency | 14, 1 skipped |
| recolour | 9 | | futility | 21 |
| d53_findings | 9 | | **37 files** | **579** |

| D53 files | passed | | Files for v3 and v3.1 | passed |
|---|---|---|---|---|
| contract_check | 5 | | pose_log | 29 |
| registry | 6 | | v31_rules | 28 |
| trial_list | 12 | | interruptions | 23 |
| freeze_pin | 16 | | prereg_draft_v3 | 9 |
| s1p2_compile | 19 | | prereg_draft_v31 | 8 |
| executor | 30 | | **5 files** | **97** |
| **6 files** | **88** | | | |

- **The older tests run with one switch** (`conftest.py`): `RESUME_WITHOUT_RULE = True`. They resume lists that have no interruption rule, which the runner now refuses. The tests of the
  rule itself run without the switch.
- First runs that failed, all repaired: 2 tests in `s1_compile` and 1 in `pose_log` (old expectations), 2 in `executor` (my new start check came before the freeze check; the
  order in `real_start.py` was changed).
- `s1_trial_list.py` now writes both settings into the list for S1 part 2. Without them no real start would be possible.
- The 5 skipped tests are switched off by design: 3 read PR2 plans, 1 is slow, 1 needs the whole folder in one run.
