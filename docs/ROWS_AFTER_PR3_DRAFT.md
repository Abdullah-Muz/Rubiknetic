# Decision-log rows needed after PR3: drafts (`PROPOSAL`; not in force; `docs/DECISION_LOG.md` is not edited here)

Written 2026-12-22 (UTC) on branch `g4-post-pr3-plan`, after PR3 launched (17:16:02Z, `main` `49cac47`) and before any
PR3 record was read. `main` is not changed while PR3 runs, so these rows are drafted here and copied into
`docs/DECISION_LOG.md` by the coordinator after PR3 ends, each with the user's approval or P-214 as it applies. Row
numbers are left open (`P-⟦n⟧`): they follow the PR3 result row. **PR3's outcome is a marked blank throughout:
`⟦PR3 OUTCOME: PASS / FAIL / INCOMPLETE / UNDECIDABLE⟧`.** Times are commit times in UTC (`git log`, read 2026-12-22).
Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## 1. PR3 result (blank)

| Row | Text | Status |
|---|---|---|
| P-⟦n⟧ | **PR3 result: ⟦PR3 OUTCOME⟧.** ⟦the reading, the re-judge status, the run state, kill-and-resume, D8, the counts; written from the `post_pr3.sh` outputs after `PILOT_DONE`, with rows 2-6 below cited⟧ | ⟦approval⟧ |

## 2. Rulings made after PR3 launched and before any PR3 record was read

Source: `experiments/D58_pr3_rca/PR3_RULINGS_BEFORE_READING.md` on `g4-post-pr3-plan`. Each section of that file says
it was written while `logs/PILOT_DONE` was absent and no PR3 record had been read; the commit time is the
authoritative time (the file's own statement). Basis: P-214.

| Rulings | What they rule (one line each; the file has the text) | Ruling commit, time | Implemented in |
|---|---|---|---|
| V1-V4 | V1: PASS and FAIL need the independent re-judge AGREE, else UNDECIDABLE. V2: after an unplanned interruption and a manual resume PR3 cannot pass (P-212 (2)). V3: a complete PR3 is exactly s28163-s28172, c1, once each. V4: the manifest's run commit must equal `HEAD_at_launch.txt` | `f526cb57`, 2026-12-22T17:44:02Z (source: review `516f786d`, 17:43:05Z) | `f6e91bc8`, `11f74ff9` (18:12:24-25Z) |
| R1-R7 | On the pre-stated readings (`PR3_PRESTATED_READINGS.md`, `b5c5f14e`, 09:19:30Z, unchanged): R1 one event per turn by its F2 label; R2 a lone FLAG_MISMATCH reads NO_FAILURE_EVENT, checked by hand; R3 misB_z from the failing attempt's own H1 pose; R4 a non-finite first-closure aperture makes P1 UNDECIDABLE; R5 F6 always quoted, a failing tour without an F1 event caps the set at PARTLY_EXPLAINED; R6 P1-P7 provisional when a record is missing or F6 is not decidable; R7 labels not in the text are "not decidable" | `f526cb57`, 17:44:02Z | `f6e91bc8` (`apply_rulings.py`) |
| A1-A5 | A1 both closing attempts fail A2: the first failing decision decides, with its own pose; A2 an absent aperture is non-finite; A3 R5 before R2; A4 one undecidable event makes the set NOT_DECIDABLE_FROM_RECORDS; A5 an INCOMPLETE run the re-judge cannot process is UNDECIDABLE | `b6d47658`, 18:13:14Z | `f6e91bc8`, `abf77670` |
| V5, V6 | V5: a run declared ended without `PILOT_DONE` never reads PASS (UNDECIDABLE instead). V6: a PENDING kill-and-resume check reads UNDECIDABLE with the missing line named | `00780704`, 18:44:45Z (source: review `960fc488`, 18:44:00Z) | `abf77670`, `eca0aca5` (19:09:38Z) |
| V7 | Run state COMPLETE, re-judge AGREE, at least one failing tour, kill-and-resume PENDING: FAIL (P-212 (2) needs every tour to pass); the pending lines are still named | `d5193258`, 19:10:32Z | `71412609`, 19:14:45Z |
| V8 | After the unplanned stop of start 2 (2026-12-23T00:57:19Z, `BrokenProcessPool`, exit 3): one manual resume (start 3); exactly two kill-and-resume items waived ("one scripted resume only (no start k >= 3)", "start 2 ended with exit 0"), only in this project's reading layer, only with the cause confirmed external from the kernel log and committed before start 3 ended, exactly one further start (k = 3) at the launch commit with clean frozen paths, s28163/s28164 not re-run, every other item PASS; the D36 report's FAIL shown beside it; 10 of 10 still required | `9f82448d` (2026-12-23T01:10:51Z), `f441cdaf` (01:26:43Z), `e21d6b90` (01:54:30Z): `PR3_CRASH_EXCEPTION_BEFORE_READING.md` (user's decision, before any PR3 record was opened) | `experiments/D58_pr3_rca/tools/v8.py` and the "ended" test `run_ended.pilot_ended` (this change; under independent review) |

Draft row:

| Row | Text | Status |
|---|---|---|
| P-⟦n⟧ | **PR3 rulings made after launch and before any PR3 record was read.** Copied from `experiments/D58_pr3_rca/PR3_RULINGS_BEFORE_READING.md` (`g4-post-pr3-plan`), each section written while `pilot_r3/logs/PILOT_DONE` was absent and no PR3 record had been read: V1-V4 and R1-R7 (`f526cb5`, 2026-12-22T17:44:02Z, after review `516f786`), addendum A1-A5 (`b6d4765`, 18:13:14Z), addendum 2 V5-V6 (`0078070`, 18:44:45Z, after review `960fc48`), addendum 3 V7 (`d519325`, 19:10:32Z). The pre-stated readings and their checker (`b5c5f14`, SHA-256 `dc57851b…`) did not change, except the commit note `3109a28` (before launch: five lines added to `PR3_PRESTATED_READINGS.md` stating its own commit, time and the checker's SHA-256; no reading changed); the checker's output is reported as it is, with the ruling beside it. Every ruling takes the stricter or less conclusive option, and every report states that they were made after launch. Implemented in `f6e91bc`, `abf7767`, `7141260`. PR3's reading under them: ⟦PR3 OUTCOME⟧ | APPROVED (USER STANDING APPROVAL, P-214), ⟦date⟧ |

V8 gets its own row (drafted 2026-12-23 after PR3's start 2 was killed and before any PR3 record was opened). It goes
into `docs/DECISION_LOG.md` after PR3 has ended (the "ended" test of runbook list F), directly after the rulings row
above and before the PR3 result row; the cause file `experiments/D58_pr3_rca/PR3_V8_CAUSE.json` is already committed on
`g4-post-pr3-plan` before start 3 ended (runbook list F step 2; the row cites that commit); `main` is not changed before
PR3 has ended. Revised 2026-12-23 after the independent review `docs/REVIEW_V8_TOOLS_2026-12-23.md`, while start 3 ran
and before any PR3 record was opened.

| Row | Text | Status |
|---|---|---|
| P-⟦n⟧ | **PR3 crash exception (ruling V8), decided by the user before any PR3 result was seen.** `FACT` (`PR3_CRASH_EXCEPTION_BEFORE_READING.md`, `9f82448d` 2026-12-23T01:10:51Z, additions `f441cdaf`, `e21d6b90`): start 2 of PR3 ended at 2026-12-23T00:57:19Z during tour 3 with "BrokenProcessPool: A process in the process pool was terminated abruptly" and exit 3; `run_pilot.sh` then wrote `PILOT_DONE` (which therefore did not mean that PR3 had ended); 2 of 10 tours had a record; s28165's first attempt was lost and re-run from its beginning in start 3, the one manual resume (from about 01:52Z, `49cac47f`). Cause: ⟦the reading of `PR3_V8_CAUSE.json` by `v8.py check-cause`: external confirmed / unconfirmed / internal, with the reason; the file holds only the raw kernel-log lines and their source, and the tool read the victim's name, size and time from them; shares from the kernel's process table or, if not logged, from the main session's measurements before the crash (cited); written ⟦written_utc⟧, committed ⟦commit time⟧, pushed to GitHub ⟦push time, from GitHub's record of the push⟧, when the ledger had ⟦n⟧ lines (finished tours; count only), before start 3 ended at ⟦start3.log time⟧⟧. V8 loosens a rule after launch (V2): exactly two kill-and-resume items ("one scripted resume only (no start k >= 3)", "start 2 ended with exit 0") are waived in this project's own reading (`tools/post_pr3_lib.py` through `experiments/D58_pr3_rca/tools/v8.py`), never in the committed D36 report, whose FAIL of that check is shown beside the waiver; only if the cause is confirmed external (settled and committed before start 3 ended), exactly one further start (k = 3) ran at the launch commit with clean frozen paths, s28163 and s28164 were not re-run (the ledger in the runner's own form: s28163 by start 2 reconciled, s28164 by start 2, the rest by start 3), start 2's log shows exit 3 and one BrokenProcessPool line, start 3 exited 0 with no INTERRUPTED line, and every other item passes. `INFERENCE` (tools, from V8 item 5 "no second event"): start 3 must exit 0; a start 3 that died without its exit line is a second event, not covered by V8, never PASS, back to the user (the records are still reported). `INTERPRETATION` (tools, of V8 item 4, which has no time limit): a cause still unconfirmed when start 3 ended, or confirmed only afterwards, gives UNDECIDABLE ("V8: cause not confirmed" / "V8: cause settled after start 3 ended"), never PASS, rather than V2's FAIL; the user may rule otherwise. Cause internal: V2 applies (FAIL); a start 4 or any other deviation: V8 does not apply. A failing tour gives FAIL whatever V8 says (V7). Everything else stands (10 of 10, COMPLETE, V1, V3-V7, R1-R7, A1-A5). The tooling was changed after start 2's kill and before any PR3 record was opened, and reviewed independently ⟦review ref⟧. PR3's reading under it: ⟦PR3 OUTCOME; V8 decision⟧ | APPROVED BY THE USER before any PR3 record was opened (exception file), ⟦date of the row⟧ |

## 3. SC1_01 moves to merge 2 (amends P-217)

| Row | Text | Status |
|---|---|---|
| P-⟦n⟧ | **SC1_01 is applied with merge 2, not in the freeze commit (amends P-217's wording for item (1)).** The rehearsal `docs/REHEARSAL_AFTER_PR3_2026-12-22.md` (`g4-r3-rehearsal` `4253a8a`, blocker 4) found that the runbook's P1 stops on red fill-tool tests and P11 uses the fill tool, both before series S. `SC1_01_fill_scored_trials_c1.patch` (SHA-256 `04f70eeb…`) is applied after T3 in its own commit; `SC1_02` stays after series S in the freeze commit (it needs patch 06's `verify_g4.py`). `FACT` (`docs/REHEARSAL_AFTER_PR3_2026-12-22_PART2.md`): S touches neither of SC1_01's files, S applies after it (9 × check OK, exit 0), and the tree after S + SC1_02 is byte-identical to the old order's. Nothing else in P-217 changes. Applies only after a PR3 PASS (⟦PR3 OUTCOME⟧) | ⟦approval⟧ |

## 4. Jobs after PR3 beside the user's other project

| Row | Text | Status |
|---|---|---|
| P-⟦n⟧ | **The Rubiknetic jobs after PR3 may run while the user's other projects run (extends P-218 (1) beyond PR3).** P-218 covered PR3 only. The jobs after PR3 (D-3 compile and tours, D45 stage 0, the scored compile, plan provenance, the freeze tests, the scored run and its re-runs, and on the FAIL path the replays and option-A work) may run while `polypanda_integ` or another project's processes run. (1) Once the patches `tools/launcher_scope/LS1`-`LS4` are applied with this row (helper `tools/project_jobs.sh`; the queue with `--project-only`; `docs/PROPOSAL_LAUNCHER_PROJECT_SCOPE.md`), their launchers' other-job refusals and the replay queue's checks 2 and 3 count only this project's processes: a working directory or command line containing "rubiknetic", a working directory that is a clone of the repository, the project venv mapped or activated; a process whose working directory or memory map cannot be read counts as this project's. A viewer such as `less` or `tail` whose command line names a project script, and a shell or job (even another project's) started with the project venv active, count too (false refusals, fail safe): the refusal names each process by pid and command line, with the advice to close it or deactivate the venv and start again. Every launcher also refuses on any process of this project with libmujoco mapped (replays, pytest, the GIF recorder, a spawn worker left by a dead parent). `plan_provenance.py`, `selfcheck.py rerun` and the freeze tests have no launcher check: for them the one-job rule is kept by hand (U checks `ps` first). (2) One Rubiknetic MuJoCo job at a time still holds (P-201 (3)), and every memory gate is unchanged. (3) Wall-clock figures are reported as measured under contention. (4) The compute cap under contention is decided separately, before the freeze commit (row 4b). No frozen or controller path and not `pilot_r3/run_pilot.sh` changes | ⟦approval⟧ |

## 4b. Compute cap: option B (recommended; the user's decision; amends P-187 #18 a; settled BEFORE the freeze commit)

Review of the freeze fixes (`docs/REVIEW_FREEZE_FIXES_2026-12-22.md` finding 5, question 7): `COMPUTE_CAP_H` (120 h)
is in frozen `run.py` and PREREG section 6, so it can change only in the freeze commit; with F2, stopping at the cap
turns a run with no failed tour into a final NOT PASSED. The projection comes from PR3's walls as soon as
`PILOT_DONE` exists: `tools/compute_cap_projection.py --pilot PR3` (tested on the committed PR2 records: 9 full tours,
mean 2.416 h, scored 56.55-58.85 h, 65.5-67.8 h with D10, so 120 h would be kept).

| Row | Text | Status |
|---|---|---|
| P-⟦n⟧ | **G4 compute cap (amends P-187 #18 a; the user's decision; recorded before the freeze commit).** **Today (P-187 #18 a): at 120 h the run stops and you are told. New: at the cap you are told the hours used, and the run goes on to 30 tours.** That change holds even if the number stays 120 h. Two separate questions: **Q1, the cap rule** ((1)-(5)), and **Q2, F2** ((6)). (1) What is counted does not change: wall time (`wall_s`, `run.py` `compute_line`: D10's 8.95 h plus the scored records' walls, resumes included); only D10 and the scored run count. (2) Value, from PR3's measured walls (`tools/compute_cap_projection.py --pilot PR3`, output committed with this row; the rule reads its unrounded total `total_high_unrounded_h`): below 100 h with D10, `COMPUTE_CAP_H` stays 120 h; otherwise 8.95 h + 1.5 x the projected scored run (the high end), rounded up to a multiple of 10 h. PR3's projection: ⟦tool output⟧. (3) Meaning: a machine-time trigger, never a result. When the compute used exceeds the cap, the runner's line reads REPORT-AND-CONTINUE; you are told the hours used only, never a per-tour result, and the run continues to 30 tours (and the §7.6 re-runs) unless a reason written down before the scored launch applies. Only a real stop is stated to the verdict: `--run-stopped abandoned` for an abandonment; `--run-stopped compute_cap` only when the run is stopped at the cap for such a written reason. (4) Frozen text, needed even if 120 h stays: PREREG section 6 (patch RW4A, or RW4B with the value, on the review branch as its first round) and `run.py`'s log line, docstrings, `COMPUTE_CAP_H` and its test pin (FC4A, or FC4B with the value, in the freeze commit); `FREEZE_COMMIT_EDITS.md` section 2.9 on `g4-freeze-r3`. (5) Not chosen: keep P-187 #18 a as it is (stop and report at 120 h); count CPU time instead of wall time; pause the other project during the scored run. (6) **Q2: the user is asked to re-confirm F2** (P-202 (2), R33A: a scored INCOMPLETE with no failed record becomes NOT PASSED once `--run-stopped` is given), because P-202 was given before the cap could be reached through another project's load | ⟦approval⟧ |


## 5. G6: rule G-24 (iv) b (the reviewer's wording, verbatim)

Source: `experiments/D49_g6_offline/RESPONSE_REVIEW2_G24_IVB.md` section 4 on `g6-offline-tools` `dc60a69d`
(2026-12-22T19:03:41Z, "G-24 (iv) b: changes C1-C3, R2-6, R2-9 of the second independent review"). The response
says C1-C3 are built, so the two bracketed conditions hold; whether to keep the brackets is the coordinator's choice.
The text below keeps them, as quoted:

| Row | Text | Status |
|---|---|---|
| P-⟦n⟧ | G-24 (iv) b clarified (P-215, review `REVIEW_G24_IVB.md` / `REVIEW2_G24_IVB.md`): "the next trial" is the next trial in the same stage's SHA-256 ranking (key g6-r10-subset-v1) that has an original record; every trial ranked ahead of it without one is skipped, listed and stated, and stays a failure in k/N; a stage with fewer than k recorded trials keeps rule a for its remaining places (RERUN_REQUIRED, never INVALID). b is refused unless both G-27 rules count a trial without a record as a failure. "Has an original record" = the record file exists and agrees with the original's LEDGER (record and array SHA-256s), the STARTS chain holds, and [after C1] the record logged for the original in the attempt registry; any disagreement refuses the re-run and is a mismatch at comparison. A stop of the original stated to a re-run is recorded in the attempt registry [after C3: only once every check has passed] and ends the original for good; the verdicts use it. Each R10 declaration names the original (attempt id) and records its selection and rule; a difference at comparison is a mismatch. Only the first ordinary R10 attempt over an original run, whatever its subset, is the R10 result; any other except the one declared P-204 re-attempt makes the run INVALID (G-30). Limit: a consistent rewrite of the attempt registry and its heads file is not detectable from files (both rules). Switched on once C1-C3 of REVIEW2 are in and its tests R2-1, R2-3, R2-7 pass. | ⟦approval⟧ (merged with `g6-offline-tools` after the G4 freeze, P-201 (3)) |

## 6. Disclosures

| Row | Text | Status |
|---|---|---|
| P-⟦n⟧ | **Disclosure: a stray run of the default test suite beside PR3.** Source: the main (coordinator) session's own log of 2026-12-22; no committed file records it. On 2026-12-22, at about 19:05-19:14Z (up to 9 minutes, times from that log), while PR3 was running, an assistant session started the default pytest suite in a worktree. The default suite can load MuJoCo (it includes tests that build models). It was a second Rubiknetic process beside PR3, against P-218 (2) ("no other Rubiknetic MuJoCo job ... runs during PR3"). `INFERENCE`: it cannot change PR3's simulated results (separate processes; PR3's verdicts depend on simulation time only, P-218), but it may have lengthened the wall time of the tour that was running then; that tour's wall time is reported with this note. ⟦PR3 tour running at 19:05-19:14Z, from the start log, after `PILOT_DONE`⟧ | ⟦approval⟧ |
| P-⟦n⟧ | **Disclosure: the seed search was run once, by mistake, on the registered scored block.** During the after-PR3 rehearsal (`docs/REHEARSAL_AFTER_PR3_2026-12-22.md` section 8), one check ran `seed_search.py` on 33000-33999 in a throwaway clone. `G4_FREEZE_EDITS_PROPOSAL.md` (E9) makes that search the user's act. The run was read-only, wrote nothing to the repository, ran on a clone in an inconsistent state, and its output was discarded and not used: it is not reading 1 or 2. The search is still done as registered (runbook P9 and P13). The check was repeated on a fake block | ⟦approval⟧ |

| P-⟦n⟧ | **Disclosure: PR3's unplanned stop and the exception V8.** `FACT` (`PR3_CRASH_EXCEPTION_BEFORE_READING.md`): start 2 was killed at 2026-12-23T00:57:19Z (BrokenProcessPool, exit 3), very probably by the kernel's out-of-memory killer when another project on the same machine (polypanda_v43train, 561 runaway helper processes) exhausted the memory ⟦cause file status⟧; PR3 ran beside that project by choice (P-218). This project's own assistant agents held about 0.6 GB of resident memory when they were stopped at about 00:50Z, seven minutes before the kill, after running in the hour before; with the PR3 worker they held about 7 % of memory and swap (`INFERENCE`, independent review), so the cause is external to the simulation but not unrelated to this project. The user approved the exception V8 (one manual resume; two named kill-and-resume items waived only with a confirmed external cause settled before start 3 ended) before any result was seen. It loosens a rule after launch: V2 was itself written after launch and before the crash, and V8 relaxes it for this one event; the tools applying V8 were changed after the crash. That no PR3 record had been opened rests on this project's own statement and commit times; lines of start2.log were read to diagnose the crash. The strongest objection, in plain words: "You wrote down that a manual resume can never pass. Hours later it happened to you, and you changed the rule for your own run. You decide yourselves whether the cause was external, your own jobs were using memory too, and only your word says that nobody had looked." Every PR3 report says so. s28165's first attempt was lost and does not count anywhere (no record, no wall time; `tools/compute_cap_projection.py` says so) | ⟦approval⟧ |

## 7. What the freeze row states and cites

Corrected 2026-12-22 (review of the freeze fixes, finding 7). `FACT`: no row of `docs/DECISION_LOG.md` (`49cac47`)
*names* O-5 A, F2 or the acknowledged entry, but **P-202 (2)** (user, 2026-12-19) approved "the recommended freeze-edit
set (`docs/G4_FREEZE_EDITS_PROPOSAL.md` Appendix B …)", and Appendix B's recommended set lists **E2A** (O-5 A),
**R33A** (F2) and **E9A** (the acknowledged seed-search entry). So the code markers of
`experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md` section 2.6 (on `g4-freeze-r3`) are filled with
"P-202 (2) (E2A / R33A / E9A)" plus the freeze row. Only on a PR3 PASS (⟦PR3 OUTCOME⟧).
- **O-5 A** (`run.py` l. 228; P-202 (2), E2A): only the D10 pilot and the scored run count against `COMPUTE_CAP_H`.
- **F2** (`verdict.py` l. 19, 104, 426, 495; P-202 (2), R33A): a scored INCOMPLETE with no failed record becomes NOT
  PASSED once `--run-stopped compute_cap|abandoned` is given. **The freeze row asks the user to re-confirm F2**
  (row 4b (6)): P-202 was given before the cap could be reached through another project's load.
- **The acknowledged seed-search entry** (`seed_search_ack.json`, the planner-only
  `D35_stand_gate/results/gate_cost.json`, draws 533000-533999; P-202 (2), E9A, approved 2026-12-19, before reading 1):
  no separate row is needed before runbook P9.
- **No row yet, stated by the freeze row:** FC1, FC2, FC3 (test fixes of the freeze commit; the verdict code is
  unchanged), and the rewrite on a review branch in its own worktree that carries series S, brought to `main` with S
  (section 2.0 there).
- **Before the freeze commit, its own row:** the compute cap (row 4b).
