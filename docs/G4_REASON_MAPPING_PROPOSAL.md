# G4 reason mapping proposal: stopped clean tours name their cause (2026-12-19)

Status: **`PROPOSAL`, not applied.** A decision item for the user under **P-202 (2)**. P-202 (2) approved "the
clearer Appendix A failure-reason mapping (this document) on condition that it changes no D10 pass/fail outcome", to
be applied only at the G4 freeze, after the PR2 verdict, together with its tests. Prepared by the G4 preparation
session on branch `g4-postpilot-prep` while PR2 ran. No worktree file other than the post-PR2 documents was changed.
No frozen file was edited in any worktree: every diff below was written and tested in throwaway clones under the
session scratchpad, which were deleted afterwards. No MuJoCo model was built and no simulation was run (records-only
judging of committed JSON).

**Update 2026-12-19 (later):** P-204 (2) confirmed part B; P-204 (3) adopted a part D (RM-5) on condition. Part D is in
section 9 and Appendix A (`reason_mapping_D`), validated in a throwaway clone, **awaiting review**. Parts A-C and
their blocks are unchanged (same SHA-256).

Bases: `g4-freeze-prep` `0f0258a` (revision-3 candidate, parts A and B), `g7-repro-guide` `58a70de`
(`tools/verify_g4.py`, part C), `g6-offline-tools` `60d4497` (read only, for consistency). `main` is `085334c`.

Labels: `FACT` = read in code or records, or run and recorded here; `INFERENCE` = drawn from facts, not run;
`PROPOSAL` = a change the user may adopt.

## 1. Summary and decision items

`FACT` (`criteria.py` at `0f0258a`, byte-identical to `main` apart from comments): in a clean tour, every online
SAFE_STOP fails **"5.1 ops-recorded"** ("SAFE_STOP ... in a clean tour (no fault rule allows it)"). Section 5.1 comes
first, and Appendix A maps "5.1 ops-recorded" to `OTHER`. So **every stopped clean tour is reported as `OTHER`**,
whatever stopped it. On D10, 4 of 6 tours failed this way and all 4 read `OTHER`. The real causes (a stand
contact, an A7d drop, a carry loss) appear only further down the criterion-id list.

`PROPOSAL`: for the **reason only**, a stopped clean tour skips the failures that restate the stop and maps the
first remaining failing criterion. If nothing else failed, the stop rule names the reason. Pass/fail, the first
failing criterion id and the id list are unchanged. The rule is G6's (`g6_reasons.py` M5, M6a-M6f), applied in G4's
section order.

| id | Decision | Rec. |
|---|---|---|
| RM-1 | Confirm the P-202 (2) condition is met (D10: no pass/fail outcome changes; section 4) and adopt part A at the freeze (`criteria.py`, its tests, PREREG §0/§7.1/§9.1/§10/Appendix A) | adopt |
| RM-2 | Adopt part B: within a section, `first_failing_criterion` follows the §5.x text order, as Appendix A already states and `verify_g4.py` already does. Today the code uses the record's failure-list order. Ids that another gate adds (G6's "5.4 scramble") keep list order | adopt (fixes a text/code mismatch) |
| RM-3 | Apply part C (`tools/verify_g4.py` + its tests) **in the same change** as A. Without it, the independent re-judge (post-PR2 step A3b and any later run) reports a reason DISAGREE on every stopped clean tour (shown on D10: 2 of 6 agree) | required with A |
| RM-4 | Tell the G6 lane: 16 G6 tests pin `secondary_g4_table == "OTHER"` / `reason_g4_table == "OTHER"`, the old G4 behaviour. With A, the G4 reason equals G6's own reason on the four D10 stops. G6 updates those tests when A lands (G6 merges after the G4 freeze, P-201 (3)) | note to G6 |
| RM-5 | (added 2026-12-19 after the G6 worker's finding, section 5) Should a jam stop name `EXCESS_FORCE`, and an unregistered stop keep `OTHER`, even when another failure remains (G6's M6e / M6z)? The approval of P-202 (2) assumed G4 and G6 agree on all ten G6 stop cases; with A as written they agree on 7 of 10. **Adopted by P-204 (3) on condition** (validated in a throwaway clone; every D10 pass/fail and first failing criterion unchanged; reviewed before it is applied). Part D, section 9 and patch 09: validated 2026-12-19, D10 unchanged, G4 = G6 on 10 of 10 reasons; **AWAITING REVIEW** | review, then apply at the freeze |

Not affected: the PR2 verdict and the post-PR2 re-judge of the PR2 records (step A3b). Both run before the freeze on
the unpatched `criteria.py` and the unpatched `verify_g4.py`, so the two judges use the same reason rule.

## 2. The rule (`PROPOSAL`, part A)

Applies only when the tour is clean, it failed, and its plain "5.4 safe-stop" failure shows a recorded
`safe_stop.reason` (`criteria.stop_reason_of`).

1. Skip, for the reason only, the stop's consequences: the "5.1 ops-recorded" failure whose detail starts
   `SAFE_STOP ` (any other "5.1 ops-recorded" failure stays), "5.4 ops-completed", "5.4 safe-stop" and
   "5.4 final-state" (`STOP_CONSEQUENCES`).
2. If any failure remains, take the first remaining failing criterion (same section order, `first_failing_criterion`)
   and map it with the unchanged `FAILURE_REASON_TABLE`.
3. If nothing remains, map the stop rule (first `+`-component of the stop reason) with `STOP_REASON_TABLE`:

| Stop rule | Reason | Sub-label | G6 rule |
|---|---|---|---|
| A7d: drop suspected | `HANDOFF_FAILURE` | `a7d_drop` | M6a |
| A2/I1 failed (also "(A separated)", "(A empty)") | `HANDOFF_FAILURE` | `a2i1_failed` | M6b |
| carry loss suspected | `HANDOFF_FAILURE` | `carry_drop` | M6c |
| carry/transit start discontinuity | `HANDOFF_FAILURE` | `start_guard` | M6d |
| jam_stop | `EXCESS_FORCE` | `jam_stop` | M6e |
| R2 | `HANDOFF_FAILURE` | `r2` | M6f |

4. An unregistered stop rule falls back to the old rule (table on the first failing criterion, i.e. `OTHER`).

New report-only output: `criteria.reason_detail(failures)` returns `{"reason", "criterion", "from", "stop_reason",
"sub_label"}`. `aggregate()` adds `failure_reason_details` per failing trial. The sub-label is a finer name that adds
no taxonomy label: the contact key for "contacts" (e.g. `robot_stand`), `carry_drop` for "5.3 support" in a carry
phase, otherwise `support`, `a7d_drop`, `retries`, `handoff_pose`, or the stop rule's label. Unchanged: fault tours
(5.5, TF1's "5.5 S6 / ..." re-statements), void and harness records, `FAILURE_REASON_TABLE`, every criterion id,
`first_failing_criterion`, pass/fail, the verdict status. P-197 (2) ("D42 stops keep `OTHER`") is amended for clean
tours only (PREREG §9.1 new P-202 (2) bullet).

**Part B** (`PROPOSAL`): `CRITERION_ORDER` (46 ids in §5.x text order; for the 42 ids it shares with
`verify_g4.CRITERIA_ORDER` the relative order is the same, `FACT`, compared in the clone). `first_failing_criterion`
ranks by (section, text order), with equal ranks in list order. If any failing id is not in `CRITERION_ORDER` (an id
another gate adds, such as G6's "5.4 scramble"), list order decides within each section, as before. `FACT`: an
earlier draft ranked unlisted ids last, which changed one G6 test (`test_mutation_missing_g6_block`: "5.4 scramble"
ranked after "5.4 final-state"). The fallback removes that change.

**Part C** (`PROPOSAL`): `verify_g4.py` gets the same rule written independently (`stopped_tour_reason`,
`STOP_CONSEQUENCE_IDS`, `STOP_REASON_ROWS`; it imports nothing from criteria.py). Its per-tour line keeps
`first X -> <old reason>` and adds `; reason (stopped clean tour, P-202 (2)) <criterion> -> <reason> (<how>)`. The
committed D42 comparison file `experiments/D42_carry_fixes/d10_rejudge.json` was made before P-202 (2), so it is
compared with the old reason (`reason_first`). A fresh `g4_criteria_dump.py` output is compared with the new one.

## 3. Why the first failing criterion is not changed

`INFERENCE`: Appendix A and FRP Q2 define the first failing criterion by section order, and the D36 report, the
verdict and `verify_g4.py` print it. Changing it would change a registered quantity. Only the label that P-187 #8 a
calls "reason" is restated. The P-202 (2) approval was for the "failure-reason mapping".

## 4. D10 re-mapping (`FACT`, records-only, clone with A+B on `0f0258a`; `criteria.evaluate_record` on the six committed D10 records)

| Tour | Pass | First failing (unchanged) | Reason before | Reason after | From | Stop reason | Sub-label |
|---|---|---|---|---|---|---|---|
| s28145 | PASS | – | – | – | – | – | – |
| s28146 | PASS | – | – | – | – | – | – |
| s28147 | FAIL | 5.1 ops-recorded | `OTHER` | **`ROBOT_COLLISION`** | 5.3 contacts | A7d: drop suspected | `robot_stand` |
| s28148 | FAIL | 5.1 ops-recorded | `OTHER` | **`HANDOFF_FAILURE`** | 5.3 A7d-drop | A7d: drop suspected | `a7d_drop` |
| s28149 | FAIL | 5.1 ops-recorded | `OTHER` | **`HANDOFF_FAILURE`** | 5.3 support | A2/I1 failed | `carry_drop` |
| s28150 | FAIL | 5.1 ops-recorded | `OTHER` | **`HANDOFF_FAILURE`** | 5.3 A7d-drop | A7d: drop suspected | `a7d_drop` |

Pass/fail (2 PASS, 4 FAIL), the first failing criterion and the criterion-id set of every tour are identical before
and after (A alone, and A+B). **The P-202 (2) condition holds on D10.** All four new reasons and sub-labels equal
G6's committed expectations (`g6_reasons.py`: s28147 ROBOT_COLLISION / contacts `robot_stand` in `C2_carry#2`;
s28148 and s28150 HANDOFF_FAILURE / `a7d_drop`; s28149 HANDOFF_FAILURE / `carry_drop` via M5).
`verify_g4.py` with part C prints the same four reasons (section 7, step 4).

## 5. Consistency with G6 and the remaining differences

`FACT`: on the four D10 stops G4's new reason equals G6's `reason`. **Correction (2026-12-19, G6 worker's finding):**
an earlier version said the same of all ten of G6's synthetic stop-rule cases (`test_stop_rule_labels`). That holds for
**7 of the 10** only. Those cases take D10 s28148 (a recorded A7d drop at op 10) and replace its `safe_stop.reason`.
The record keeps its "5.3 A7d-drop" failure, which is not one of the stop's consequences, so part A gives
`HANDOFF_FAILURE` for every replaced reason. G6 gives `EXCESS_FORCE` for "jam_stop" and "jam_stop+R2" and `OTHER` for
an unregistered reason. Rule 4 above (unregistered stop: `OTHER`) applies only when nothing else fails. The
statement about which G6 tests fail (only their `OTHER` pins; section 7, step 6) was correct. Whether G4 should name
the triggering stop in these cases is decision item **RM-5** (open; see `docs/G4_FREEZE_REHEARSAL_3_2026-12-19.md`,
"paused" section). The diffs in Appendix A are unchanged by this correction. (2026-12-19, later: P-204 (3) adopted a
part D on condition; section 9 gives it, validated, awaiting review. With A+B+D the ten cases agree 10 of 10.)
`INFERENCE`, differences that stay by design:
- **Order.** G6 takes the first failed operation in time; G4 takes section order (5.1 → 5.2 → 5.3 → 5.4 → 5.5 → 8).
  A tour with a 5.2 failure and a later stop gets G4's 5.2 reason.
- **R2.** In G4 an R2 stop usually also fails "5.2 guard", which maps to `EXCESS_FORCE`. G6 says
  `HANDOFF_FAILURE` / `r2`. G4 uses the R2 row only when nothing else fails.
- **A false-positive P4 carry-loss stop** (no actual drop) is labelled `carry_drop` by both. The P4 decision is
  criteria.py's alone (verify_g4 limit, REPRODUCE.md).

## 6. Coupling with the independent re-judge (post-PR2 step A3b)

`FACT` (clone, D10, real tools): patched criteria.py (A+B) with the **unpatched** `verify_g4.py` → 2 of 6 tours agree
against a fresh `g4_criteria_dump.py`, 4 `DISAGREE ... reason: mine OTHER, criteria.py ROBOT_COLLISION /
HANDOFF_FAILURE`, exit 1 (`G4 re-judge: FAIL`). With part C → 6 of 6 agree on pass, reason, first failing criterion
and id set, and 6 of 6 against the committed D42 file, exit 0. So A and C must land together, and A3b's STOP would
catch a partial application.

`INFERENCE` (no PR2 record read): before the freeze, criteria.py ranks ids within a section by list order and
verify_g4 by text order. A PR2 tour failing two ids of one section in a different list order would get an A3b
DISAGREE on "first failing criterion", with the same id set and pass/fail. That is a STOP that `post_pr2.sh` never
resolves; the user sees it is this known ordering difference. Part B removes it for the scored run.

## 7. Validation record (`FACT`, 2026-12-19, throwaway clones, deleted afterwards)

Clone: `git -c core.autocrlf=false clone --shared --no-checkout` of the repository, push URL disabled. Python: WSL
venv, `-B`, `OMP_NUM_THREADS=1`, one process at a time. Patches are extracted from Appendix A with the awk line of
`docs/G4_FREEZE_EDITS_PROPOSAL.md` (marker `<!-- patch: NAME base: REF -->`, fence of four backticks).

| Step | Result | Exit |
|---|---|---|
| 1. `git apply --check` + apply A, then B, on `0f0258a` | clean (3 files); also clean on `main` `085334c` | 0 |
| 2. D10 `evaluate_record` (records only) | section 4 table; identical to the run in the development clone | 0 |
| 3. `tests/test_g4_criteria.py`, `tests/test_g4_verdict.py`, `tests/test_g4_scored_list.py`, `experiments/D36_pilot_report/test_report.py` with A+B | 491 passed, 4 skipped, 1 failed: `test_resume_reconciled_not_rerun` (`KeyError: 'diff_by_head'`), which fails the same way on unpatched `0f0258a` (not caused by A+B) | 1 |
| 3a. Test-first: the new A tests on the unpatched code | 6 failed; the new B test on A only: 1 failed | 1 |
| 4. `git apply --check` + apply C on `58a70de`; `tests/test_verify_g4.py` | clean; 60 passed; before C (new tests, old code): 4 failed, 56 passed | 0 |
| 5. A+B on `0f0258a`, merged with `58a70de`, then C: `g4_criteria_dump.py` + `verify_g4.py --skip-git-check --compare` on D10 | dump exit 0, verify_g4 exit 0; 6 of 6 agree with the fresh dump (pass, reason, first failing criterion, id set) and 6 of 6 with the committed D42 file; the four reasons of section 4 | 0 |
| 6. A+B merged with `g6-offline-tools` `60d4497`: `test_d49_reasons.py` + `test_d49_verdict.py` | 17 failed, 26 passed. Without A+B: 1 failed, 42 passed (`test_rule_table_citations_point_at_the_named_tokens`, already failing, unrelated). The 16 new failures all assert `secondary_g4_table` / `reason_g4_table == "OTHER"` (RM-4) | 1 |
| 7. With the other freeze-time diffs: Appendix B + C + E3A of `docs/G4_FREEZE_EDITS_PROPOSAL.md` and SR-5 (`docs/G4_SCORED_RUN_REHEARSAL_2026-12-19.md` 5.1), in both orders (these first, or A+B first) | all apply; both orders give the same tree; `test_g4_criteria.py` + `test_g4_verdict.py` + `test_g4_scored_list.py`: 449 passed (run with the earlier B draft, which differs only for unlisted ids) | 0 |
| 8. Extraction: each Appendix A block, extracted with the awk line, byte-identical to the tested patch | A, B and C byte-identical (SHA-256 compared) | 0 |

Finding while validating (`FACT`, not part of this proposal): SR-5's diff block in
`docs/G4_SCORED_RUN_REHEARSAL_2026-12-19.md` 5.1 does not `git apply` as printed. Its blank context lines lost their
leading space ("corrupt patch at line 36"), and its hunk headers count lines that are then missing. With the blank
lines restored and `git apply --recount`, both hunks apply on `0f0258a` (with or without A+B and Appendices B, C).
Whoever applies SR-5 should apply it by hand or regenerate it.

Not done: the other freeze groups (G1, G2, G3, the rest of REST, the real-simulation selfcheck). Parts A-C touch
only `criteria.py`, `PREREG_REV3_CANDIDATE.md`, `tests/test_g4_criteria.py` (frozen G4 paths) and `tools/verify_g4.py`,
`tests/test_verify_g4.py` (not frozen). No controller file is touched.

## 8. How to apply (at the freeze, after the PR2 verdict; `PROPOSAL`)

1. With the freeze-time edits on the merged `g4-freeze-prep`: extract and `git apply` A, then B (base `0f0258a`; they
   also apply after Appendices B, C and E3A, section 7 step 7).
2. With `g7-repro-guide` merged (merge 1 of `POST_PR2_MERGE_PLAN.md`): apply C in the same freeze commit.
3. Run `tests/test_g4_criteria.py`, `tests/test_g4_verdict.py`, `tests/test_g4_scored_list.py`,
   `experiments/D36_pilot_report/test_report.py`, `tests/test_verify_g4.py`, then `tools/verify_g4.py` on D10 with a
   fresh dump (6 of 6 agree expected).
4. Decision-log row: "P-202 (2) reason mapping applied; D10 pass/fail unchanged (2 PASS, 4 FAIL); reasons
   OTHER → ROBOT_COLLISION, HANDOFF_FAILURE ×3".
5. G6 lane: update the 16 `OTHER` pins after the G4 freeze, before G6 merges (RM-4).
6. Part D (patch 09, section 9): only after its review is recorded (P-204 (3), section 9.5); it applies after 08.

## 9. Part D: jam stops name `EXCESS_FORCE`, unregistered stops keep `OTHER` (RM-5; P-204 (3); **AWAITING REVIEW**)

Status: **`PROPOSAL` adopted on condition by P-204 (3)** (main `3b9dfaf`): validated in a throwaway clone (done,
below), every D10 pass/fail and first failing criterion unchanged (done, below), **reviewed before it is applied (not
yet)**. Committed as `experiments/E9_scored_g4/patches/09_reason_mapping_D.patch` (SHA-256 `7423d6aa…`, byte-identical
to the Appendix A block `reason_mapping_D`); `tools/apply_freeze_patches.sh` refuses to apply the series while 09 is
listed in its `AWAITING_REVIEW_REAL` (`patches/APPLY_ORDER.md` note 5). Nothing was applied on any branch.

### 9.1 The rule (`PROPOSAL`)

Applies where parts A and B apply (a clean tour whose plain "5.4 safe-stop" failure shows a recorded stop reason).
Two changes to section 2, report only:

1. **A `jam_stop`** (first `+`-component, so also "jam_stop+R2") gives `EXCESS_FORCE` / `jam_stop` by the stop-rule
   table **even when other failures remain** (`criteria.STOP_RULES_NAMED_FIRST = ("jam_stop",)`), unless the first
   remaining failure is a §5.1 one (another "5.1 ops-recorded" failure, "5.1 numerical", ...): that stays first, as for
   every stop rule under part A. G6 M6e; G6 also puts its record-level rules M1-M4 first.
2. **An unregistered stop reason** keeps the old rule **even when other failures remain**: the first table on the
   first failing criterion of the whole list, i.e. `OTHER` for the stop's own "5.1 ops-recorded" (`SIM_NUMERICAL_ERROR`
   if "5.1 numerical" fails). G6 M6z (`OTHER`). Part A used the first remaining failure here.

The other registered stop rules (A7d, A2/I1, carry loss, start discontinuity, R2) are unchanged: first remaining
failure, else the stop rule. Unchanged as well: pass/fail, `first_failing_criterion`, the criterion-id list,
`FAILURE_REASON_TABLE`, `STOP_REASON_TABLE`, fault tours. `tools/verify_g4.py` `stopped_tour_reason` gets the same rule,
written independently (`STOP_RULES_NAMED_FIRST`; an unregistered stop returns `None`, i.e. the first failing id's
reason). The constant sits below `criteria.failure_reason`, so 09 moves none of the `criteria.py` lines that G6 cites.

### 9.2 D10 (`FACT`, records only; clone; `criteria.evaluate_record` before 09 = main + merges + 01-08, after = + 09)

| Tour | Pass before / after | First failing before / after | Id set | Reason before → after |
|---|---|---|---|---|
| s28145 | PASS / PASS | – / – | same | – → – |
| s28146 | PASS / PASS | – / – | same | – → – |
| s28147 | FAIL / FAIL | 5.1 ops-recorded / 5.1 ops-recorded | same | ROBOT_COLLISION → ROBOT_COLLISION (`robot_stand`) |
| s28148 | FAIL / FAIL | 5.1 ops-recorded / 5.1 ops-recorded | same | HANDOFF_FAILURE → HANDOFF_FAILURE (`a7d_drop`) |
| s28149 | FAIL / FAIL | 5.1 ops-recorded / 5.1 ops-recorded | same | HANDOFF_FAILURE → HANDOFF_FAILURE (`carry_drop`) |
| s28150 | FAIL / FAIL | 5.1 ops-recorded / 5.1 ops-recorded | same | HANDOFF_FAILURE → HANDOFF_FAILURE (`a7d_drop`) |

**The P-204 (3) condition holds on D10:** no pass/fail, first failing criterion, id set or reason changes (the four
D10 stops are registered handoff stops, which part D does not touch).

### 9.3 G6's ten stop-rule cases (`FACT`; D10 s28148 with `safe_stop.reason` replaced, as `test_stop_rule_labels`)

| Stop reason | G6 rule, reason, sub-label (`g6_reasons.py` run, `7fdc198`) | G4 A+B (before 09) | G4 A+B+D | Agree |
|---|---|---|---|---|
| A7d: drop suspected | M6a HANDOFF_FAILURE `a7d_drop` | HANDOFF_FAILURE | HANDOFF_FAILURE `a7d_drop` | yes |
| A2/I1 failed | M6b HANDOFF_FAILURE `a2i1_failed` | HANDOFF_FAILURE | HANDOFF_FAILURE `a7d_drop` | yes |
| A2/I1 failed (A separated) | M6b HANDOFF_FAILURE `a2i1_failed` | HANDOFF_FAILURE | HANDOFF_FAILURE `a7d_drop` | yes |
| A2/I1 failed (A empty) | M6b HANDOFF_FAILURE `a2i1_failed` | HANDOFF_FAILURE | HANDOFF_FAILURE `a7d_drop` | yes |
| carry loss suspected | M6c HANDOFF_FAILURE `carry_drop` | HANDOFF_FAILURE | HANDOFF_FAILURE `a7d_drop` | yes |
| carry/transit start discontinuity | M6d HANDOFF_FAILURE `start_guard` | HANDOFF_FAILURE | HANDOFF_FAILURE `a7d_drop` | yes |
| jam_stop | M6e EXCESS_FORCE `jam_stop` | HANDOFF_FAILURE | **EXCESS_FORCE** `jam_stop` | yes (was no) |
| jam_stop+R2 | M6e EXCESS_FORCE `jam_stop` | HANDOFF_FAILURE | **EXCESS_FORCE** `jam_stop` | yes (was no) |
| R2 | M6f HANDOFF_FAILURE `r2` | HANDOFF_FAILURE | HANDOFF_FAILURE `a7d_drop` | yes |
| something new | M6z OTHER `unknown_stop_reason` | HANDOFF_FAILURE | **OTHER** (sub-label none) | yes (was no) |

- **Reason: 10 of 10 agree** (7 of 10 before 09). In every case the G4 tour still fails with first failing criterion
  "5.1 ops-recorded". The same 10 of 10 come out of G6's own pipeline: `g6_reasons.g6_reason` loaded from a read-only
  extract of `g6-offline-tools` `7fdc198` whose `criteria.py` was the patched copy, comparing G6's primary reason
  with its `secondary_g4_table` (the patched `criteria.failure_reason` on G6's failure list).
- **Sub-labels still differ in 7 of 10** (`INFERENCE`, by design of parts A/D, not asked by P-204 (3)): G4 names
  the sub-label of the criterion it maps (here the record's remaining "5.3 A7d-drop" → `a7d_drop`), G6 names the stop
  rule. For "something new" G4 gives no sub-label, G6 `unknown_stop_reason`. Making G4 name the stop rule's sub-label
  for every registered stop would be a further change (not proposed).
- Remaining by design (section 5): G6 orders by operation time, G4 by section. With 09, a jam stop after an earlier
  §5.2 / §5.3 failure reads `EXCESS_FORCE` in G4 where G6 would give the earlier operation's reason.

### 9.4 Validation record (`FACT`, 2026-12-19; throwaway WSL-git clone, push URL `DISABLED`, deleted afterwards)

Clone: `main` `3b9dfaf` + merge-plan 9.6 (`g4-launcher-fix` `f8510f7`, `g4-pr2-report` `3399496`, the P-200 (4) patch,
`g7-repro-guide` `58a70de`, `g4-freeze-prep` `0f0258a`, `g4-d45-inject` `d086e72`, `g4-tour-gif` `a8fc89c`,
`g4-postpilot-prep` `76de25b`), 0 conflicts; patches 01-08 by `tools/apply_freeze_patches.sh` (check and apply exit 0).
Python: WSL venv, `-B`, `OMP_NUM_THREADS=1`, one process at a time, MuJoCo build guard on (0 blocked attempts).

| Step | Result | Exit |
|---|---|---|
| Test-first: the new and changed tests on 01-08 without 09 | criteria: 4 failed (the changed jam line, two new rule tests, the D10 s28148 ten-case test: 7 of 10); verify_g4: 2 failed | 1 |
| `tests/test_g4_criteria.py` with 09 | 366 passed | 0 |
| `tests/test_g4_verdict.py tests/test_g4_scored_list.py` | 86 passed | 0 |
| `tests/test_g4_check_plans.py` | 22 passed | 0 |
| `tests/test_verify_g4.py tests/test_verify_g3.py` | 85 passed | 0 |
| D36 `test_report.py test_pr2_report.py test_pr2_progress.py` | 75 passed, 5 skipped (environment, as rehearsal 3) | 0 |
| `tests/test_freeze_groups.py`; `tests/test_scored_g4_runner.py` | 9 passed; 125 passed | 0; 0 |
| D10 before/after (section 9.2) and the ten cases (9.3) | unchanged; 10 of 10 | 0 |
| `tools/g4_criteria_dump.py` + `tools/verify_g4.py --skip-git-check --compare` (fresh dump; committed D42 file) | 6 of 6 agree (pass, reason, first failing criterion, id set); 6 of 6 (pass, reason) | 0; 0 |
| `apply_freeze_patches.sh` with 01-09 on the merged head (no 01-08 applied) | `--check` 9 OK + "AWAITING REVIEW" note (exit 0); apply refused (exit 2, nothing changed); a copy with `AWAITING_REVIEW_REAL=''` applies all 9 (exit 0) and the staged tree equals the step-by-step tree | 0 / 2 / 0 |
| `tools/test_apply_freeze_patches.py` (worktree, synthetic repositories) | 17 passed (3 new awaiting-review tests; test-first not demonstrated for them) | 0 |
| G6 `test_d49_reasons.py` against the patched criteria (read-only extract of `g6-offline-tools` `7fdc198`) | 19 passed, 4 failed: `test_stop_rule_labels` for jam_stop, jam_stop+R2, something new (G6 pins `STOP_CASE_G4_REASON[MAPPED] = HANDOFF_FAILURE`: the G6 follow-up), and the citation test (the extract lacked `run.py`: an artefact of the partial extract, not of 09) | 1 |

G6 follow-up (`INFERENCE`): when 09 lands, `g4_reason_mode.STOP_CASE_G4_REASON` becomes per-case (`EXCESS_FORCE` for
"jam_stop" and "jam_stop+R2", `OTHER` for an unregistered reason, `HANDOFF_FAILURE` for the other seven), and its
mode detection needs a marker for part D (`STOP_RULES_NAMED_FIRST`).

### 9.5 Review checklist (for the reviewer; P-204 (3))

1. The rule of 9.1 matches P-204 (3) ("jam stops are reported as EXCESS_FORCE ...; an unregistered stop stays OTHER").
2. The §5.1 exception for jam stops (another 5.1 failure stays first) is acceptable.
3. 09 changes only the reason (diff: `reason_detail`, `stopped_tour_reason`, their tests, PREREG text).
4. `criteria.py` and `verify_g4.py` give the same reason on the same failure lists (both test files; D10 6 of 6).
5. Record the review in the decision log and remove `09_reason_mapping_D.patch` from `AWAITING_REVIEW_REAL` in a
   reviewed commit (or drop 09 from the series).

---

## Appendix A. Diffs (exact; base in each marker)

Part A: criteria.py rule, tests, PREREG text.

<!-- patch: reason_mapping_A.patch base: g4-freeze-prep 0f0258a -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 192db5a..55891ce 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -218,7 +218,8 @@ file is unchanged from `e3f58f0` to the pilot commit `e3fa63b`):
    RCA seeds become development data, fresh range for the pilot of record (§3.4); zero-diff base moved (§10 item 5).
 8. Changes after D10 (P-194 to P-198): memory fixes F1/F2 (§7.3); carry fixes P1 (compiler continuity), P2 (start
    guard, carry speed caps), P4 (carry-loss rule, "A empty") with their stop labels (§2, §3.3, §8); D42 fields
-   required in scored records, failure category OTHER (§5.1, §7.1, Appendix A); A7d detector C2c (§4.1, §5.5, §8);
+   required in scored records, failure category OTHER (§5.1, §7.1, Appendix A; reason rule amended by P-202 (2));
+   A7d detector C2c (§4.1, §5.5, §8);
    round-2 pilot design, seeds 28151-28160 (+28161/28162), the last allowed round (§3.4, §10 item 7b); all chosen
    after seeing the D10 records and disclosed as such, with the partial-load drop gap and the deferred D45 injection
    tests (§0.17, §12 item 16).
@@ -1144,8 +1145,11 @@ reported as descriptive counts only.
   reason is reported only, never part of pass/fail, and all failing criterion ids are listed beside it (`criteria.py`
   `FAILURE_REASON_TABLE`, `first_failing_criterion` and `failure_reason`: mechanism `8cf86da`, table and order
   `b304ab6`, PF). **D42 stops (decided, P-197 (2)):** the three D42 stops (start discontinuity, carry loss suspected,
-  A empty) keep failure category `OTHER`; `FAILURE_REASON_TABLE` is unchanged and no new criterion id is added; the
-  report shows the stop reason itself (Appendix A).
+  A empty) add no criterion id and `FAILURE_REASON_TABLE` is unchanged; the report shows the stop reason itself
+  (Appendix A). **Stopped clean tours (P-202 (2), `docs/G4_REASON_MAPPING_PROPOSAL.md`):** the reason of a clean tour
+  that ended in an online SAFE_STOP skips the failures that restate the stop and maps the first remaining failing
+  criterion; if nothing else fails, the stop rule names it (Appendix A, second table; `criteria.reason_detail`). The
+  first failing criterion itself and every pass/fail outcome are unchanged.
 
 ### 7.2 Void starts (decided, P-183 D5)
 A start failing the pre-t0 checks (`void_reasons`) **fails the trial** (as G2); it is not replaced. `FACT`: `run.py`
@@ -1578,6 +1582,9 @@ any round-2 record; §0.12, §0.17):**
 - P-197: (1) a scored record without any D42 field fails (NOT_CHECKABLE under "8 thresholds"); smoke and D10 records
   judged as before; (2) the three D42 stops keep failure category OTHER, `FAILURE_REASON_TABLE` unchanged, no new
   criterion id, the report shows the stop reason (§5.1, §7.1, Appendix A).
+- P-202 (2): the reason of a stopped clean tour names its cause (Appendix A; `docs/G4_REASON_MAPPING_PROPOSAL.md`),
+  approved on condition that no D10 pass/fail outcome changes (checked: none changes; the four stopped D10 tours
+  report ROBOT_COLLISION / HANDOFF_FAILURE instead of OTHER). Amends P-197 (2) for clean tours only; report only.
 - P-198: A7d detector C2c (window start and 0.11 N unchanged; re-check on mean < −0.11 N or slope > 2.5 N/s; drop
   otherwise; fail-safe drop 0.6 s after the window start); B's aperture-band status and A's gripper actuator
   force/ctrl logged only; partial-load drops disclosed as missed; D45 stage 0 injection tests after the round-2 pilot
@@ -1701,7 +1708,8 @@ any round-2 record; §0.12, §0.17):**
      first carry segment, 3.0 rad/s on planned segments (§8; DISCREPANCIES D-10).
    - **P4 carry-loss rule and "A empty"** (P-195; `seq_tour.py`): §8 rows; carry audit failures in
      `missed_detections`; registered in `criteria.py` and `analyze_faults.py` (`b1400e9`); D42 fields required in
-     scored records, category OTHER (P-197, `baf71b9`, `0c4a053`; §5.1, §7.1, Appendix A).
+     scored records, category OTHER (P-197, `baf71b9`, `0c4a053`; §5.1, §7.1, Appendix A; in a clean tour the reason
+     names the stop rule if nothing else fails, P-202 (2)).
    - **F1/F2** (P-194; `seq_tour.py` `rca_log_off`, D26 `handoff.py` `TraceBlocks`; `579a431`, `0742093`).
    - `FACT`: `g4-carry-fixes` merged into PF in `30c7a7c` after the P-194 regression came out bit-identical
      (`04365de`, run by the user 2026-12-12), as P-195's merge condition requires; new tests
@@ -1975,9 +1983,22 @@ The runner records `OTHER` for a harness exception or a void start (with the tra
 other failing record the verdict takes its **first failing criterion id** in the order 5.1 → 5.2 → 5.3 → 5.4 → 5.5 →
 8 and reports the reason below; all failing criterion ids are listed beside it. The reason is never part of pass/fail.
 Taxonomy: `docs/VALIDATION_PLAN.md:115-117` (it has no void-start category). **D42 stops (decided, P-197 (2)):** the
-three D42 stops ("carry/transit start discontinuity", "carry loss suspected", "A2/I1 failed (A empty)") keep failure
-category `OTHER`; this table is unchanged and no criterion id is added; the report shows the stop reason itself.
-`INFERENCE` (from `criteria.py`): in a clean tour such a stop first fails "5.1 ops-recorded", which maps to `OTHER`.
+three D42 stops ("carry/transit start discontinuity", "carry loss suspected", "A2/I1 failed (A empty)") add no
+criterion id and this table is unchanged; the report shows the stop reason itself.
+
+**Stopped clean tours (P-202 (2); `docs/G4_REASON_MAPPING_PROPOSAL.md`).** `FACT` (`criteria.py`): every online
+SAFE_STOP in a clean tour fails "5.1 ops-recorded" first, which alone would map every such tour to `OTHER` whatever
+caused the stop. For the reason only (the first failing criterion id, the listed ids and pass/fail are unchanged), a
+clean tour whose record shows a SAFE_STOP with a recorded reason (a "5.4 safe-stop" failure) skips the failures that
+restate the stop: the "5.1 ops-recorded" failure that names the SAFE_STOP (any other "5.1 ops-recorded" failure stays),
+"5.4 ops-completed", "5.4 safe-stop" and "5.4 final-state". The first remaining failing criterion id, in the order
+above, is mapped by the table below. If none remains, the stop rule (first `+`-component of the stop reason) gives the
+reason by the second table; an unregistered stop reason falls back to the first table on the first failing criterion.
+A sub-label (report only, no new taxonomy label) names the cause more finely: the contact key for "contacts"
+(e.g. `robot_stand`), `carry_drop` for "5.3 support" in a carry phase (`C1_park`, `C2_carry`, `C3_unpark`), otherwise
+`support`, `a7d_drop`, `retries`, `handoff_pose`, or the stop rule's label. Fault tours are unchanged (5.5 and TF1's
+"5.5 S6 / ..." re-statements). The rules are those of G6's proposed mapping (`experiments/D49_g6_offline/
+g6_reasons.py` M5, M6a-M6f), applied in G4's section order instead of G6's first failed operation.
 
 | Criterion id (first failing) | Reason |
 |---|---|
@@ -1994,6 +2015,15 @@ category `OTHER`; this table is unchanged and no criterion id is added; the repo
 | 5.3 support, retries, A7d-drop, handoff-pose; 5.4 ops-completed, safe-stop | `HANDOFF_FAILURE` |
 | 5.4 sequence, any 5.5, any 8 | `OTHER` |
 
+| Stop rule (clean tour, nothing else failing) | Reason | Sub-label |
+|---|---|---|
+| A7d: drop suspected | `HANDOFF_FAILURE` | `a7d_drop` |
+| A2/I1 failed (also "(A separated)", "(A empty)") | `HANDOFF_FAILURE` | `a2i1_failed` |
+| carry loss suspected | `HANDOFF_FAILURE` | `carry_drop` |
+| carry/transit start discontinuity | `HANDOFF_FAILURE` | `start_guard` |
+| jam_stop | `EXCESS_FORCE` | `jam_stop` |
+| R2 | `HANDOFF_FAILURE` | `r2` |
+
 **Order (decided, P-188 F-order a):** the reason comes from the first failing criterion in section order (FRP Q2,
 P-187 #8 a); within a section, in the order the criteria appear in §5.x (open-decisions brief §2.16). `FACT`: at
 `8cf86da` `criteria.failure_reason` returned the first table row that fully matched any failing criterion id (table
diff --git a/experiments/E9_scored_g4/criteria.py b/experiments/E9_scored_g4/criteria.py
index 29a239c..6635ceb 100644
--- a/experiments/E9_scored_g4/criteria.py
+++ b/experiments/E9_scored_g4/criteria.py
@@ -256,6 +256,26 @@ FAILURE_REASON_TABLE = [
 ]
 FAILURE_REASON_SECTIONS = ("5.1", "5.2", "5.3", "5.4", "5.5", "8")   # FRP Q2: "first failing criterion id in the order
                                                                       # 5.1 -> 5.2 -> 5.3 -> 5.4 -> 5.5 -> 8"
+# Reason of a clean tour that ended in an online SAFE_STOP (docs/G4_REASON_MAPPING_PROPOSAL.md, approved on condition by
+# P-202 (2); Appendix A; report only, never part of pass/fail). Such a tour fails "5.1 ops-recorded" first, which maps
+# to OTHER whatever caused the stop. For the REASON only, the failures that restate the stop are skipped and the first
+# remaining failing criterion (same section order) is mapped by FAILURE_REASON_TABLE; if nothing else fails, the stop
+# rule names the reason (STOP_REASON_TABLE, the rules of experiments/D49_g6_offline/g6_reasons.py M6a-M6f). The rule
+# applies only when a plain "5.4 safe-stop" failure (clean tours) shows a recorded safe_stop.reason; fault tours (5.5,
+# TF1's "5.5 S6 / 5.4 ..." re-statements) and the first failing criterion itself are unchanged. No criterion id and no
+# taxonomy label is added; the sub-label is a finer report-only name (as G6's).
+STOP_CONSEQUENCES = ("[5.1 ops-recorded] SAFE_STOP ", "[5.4 ops-completed]", "[5.4 safe-stop]", "[5.4 final-state]")
+STOP_REASON_TABLE = [                  # first '+'-component of safe_stop.reason -> reason, sub-label
+    [r"A7d: drop suspected", "HANDOFF_FAILURE", "a7d_drop"],
+    [r"A2/I1 failed.*", "HANDOFF_FAILURE", "a2i1_failed"],
+    [r"carry loss suspected", "HANDOFF_FAILURE", "carry_drop"],
+    [r"carry/transit start discontinuity", "HANDOFF_FAILURE", "start_guard"],
+    [r"jam_stop", "EXCESS_FORCE", "jam_stop"],
+    [r"R2", "HANDOFF_FAILURE", "r2"],
+]
+_SAFE_STOP_REASON = re.compile(r"""'reason': (?:'([^']*)'|"([^"]*)")""")
+_CARRY_PHASE_FAILURE = re.compile(r"phase (C1_park|C2_carry|C3_unpark)(#\d+)?:")
+_CONTACT_KEY = re.compile(r": ([a-z_]+) = ")
 
 TBD = {
     "N_FAULT_PER_TF": "fault block sizes n_TFk (draft §4: [pending: §9.2 Q6]; brief #11)",
@@ -1802,17 +1822,59 @@ def first_failing_criterion(failures: list[str]) -> str | None:
 def failure_reason(failures: list[str], table=None):
     """§7.1 (P-187 #8 a): the reason of a failing record from FAILURE_REASON_TABLE (or `table`): the first failing
     criterion id (first_failing_criterion) mapped by the first row, in registered order, whose regex fully matches it;
-    None if no row matches it or nothing failed. Report only. Raises ValueError while the table is undecided."""
+    for a clean tour that ended in an online SAFE_STOP, the first failing criterion after the stop's consequences, or the
+    stop rule (reason_detail; G4_REASON_MAPPING_PROPOSAL); None if no row matches it or nothing failed. Report only.
+    Raises ValueError while the table is undecided."""
+    d = reason_detail(failures, table)
+    return None if d is None else d["reason"]
+
+
+def stop_reason_of(failures: list[str]) -> str | None:
+    """safe_stop.reason of a clean tour that stopped online, read from its plain "5.4 safe-stop" failure (the record's
+    safe_stop dict as written by tour_clean); None if there is none or it shows no reason."""
+    for f in failures:
+        if f.startswith("[5.4 safe-stop]"):
+            m = _SAFE_STOP_REASON.search(f)
+            if m:
+                return m.group(1) if m.group(1) is not None else m.group(2)
+    return None
+
+
+def _sub_label(cid: str, failures: list[str]) -> str | None:
+    """Report-only finer name of the reason (G6 g6_reasons sub-labels; no taxonomy label is added)."""
+    same = [f for f in failures if criterion_id(f) == cid]
+    if cid == "5.3 support":
+        return "carry_drop" if any(_CARRY_PHASE_FAILURE.search(f) for f in same) else "support"
+    if cid.endswith("contacts"):
+        m = next((m for m in (_CONTACT_KEY.search(f) for f in same) if m), None)
+        return m.group(1) if m else "contacts"
+    return {"5.3 A7d-drop": "a7d_drop", "5.3 retries": "retries", "5.3 handoff-pose": "handoff_pose"}.get(cid)
+
+
+def reason_detail(failures: list[str], table=None) -> dict | None:
+    """How the reason of a failing record is chosen (report only): {"reason", "criterion" (the id mapped, None for a
+    stop rule), "from", "stop_reason", "sub_label"}; None if nothing failed. Raises ValueError while the table is
+    undecided. The first failing criterion (first_failing_criterion) is not changed by the SAFE_STOP rule."""
     rows = FAILURE_REASON_TABLE if table is None else table
     if rows is None:
         raise ValueError("FAILURE_REASON_TABLE is undecided (brief #8)")
-    first = first_failing_criterion(failures)
-    if first is None:
+    if first_failing_criterion(failures) is None:
         return None
-    for pattern, reason in rows:
-        if re.fullmatch(pattern, first):
-            return reason
-    return None
+    stop = stop_reason_of(failures)
+    use, src = failures, "first failing criterion"
+    if stop is not None:
+        rest = [f for f in failures if not f.startswith(STOP_CONSEQUENCES)]
+        if rest:
+            use, src = rest, "first failing criterion after the stop's consequences"
+        else:
+            head = stop.split("+")[0]
+            for pattern, reason, sub in STOP_REASON_TABLE:
+                if re.fullmatch(pattern, head):
+                    return {"reason": reason, "criterion": None, "from": "stop rule", "stop_reason": stop,
+                            "sub_label": sub}
+    cid = first_failing_criterion(use)
+    reason = next((r for pattern, r in rows if re.fullmatch(pattern, cid)), None)
+    return {"reason": reason, "criterion": cid, "from": src, "stop_reason": stop, "sub_label": _sub_label(cid, use)}
 
 
 def block_of(entry: dict) -> str | None:
@@ -1911,7 +1973,10 @@ def aggregate(entries: list[dict], integrity_problems: list[str] | None = None,
                                       for k, v in failed.items()}
             res["failure_reasons_note"] = ("report only (P-187 #8 a, FRP Q2): the first failing criterion id in "
                                            "section order 5.1 -> 5.2 -> 5.3 -> 5.4 -> 5.5 -> 8, mapped by "
-                                           "FAILURE_REASON_TABLE; never part of pass/fail")
+                                           "FAILURE_REASON_TABLE; never part of pass/fail; for a clean tour that "
+                                           "ended in a SAFE_STOP the first failing criterion after the stop's "
+                                           "consequences, or the stop rule (failure_reason_details)")
+            res["failure_reason_details"] = {k: reason_detail(v) for k, v in failed.items()}
     res["records"] = {k: {"block": r["block"], "kind": r["kind"], "pass": r["pass"], "n_failures": len(r["failures"])}
                       for k, r in results.items()}
     blocks: dict = {}
diff --git a/tests/test_g4_criteria.py b/tests/test_g4_criteria.py
index 2e9d468..42a489c 100644
--- a/tests/test_g4_criteria.py
+++ b/tests/test_g4_criteria.py
@@ -1771,6 +1771,9 @@ DOCUMENTED_ONLY = {
     "PREFAULT_FAULTS": "P-188 D-2 a: TF2-TF5 (derived from FAULT_OP_KIND without TF1)",
     "STORED_PASS_RULES": "brief #7 options a / b (the decided value is the TBD STORED_PASS_RULE)",
     "FAILURE_REASON_SECTIONS": "FRP Q2 / P-187 #8 a section order (test_failure_reason_table_is_frp_q2)",
+    "STOP_CONSEQUENCES": "reason of a stopped clean tour, P-202 (2) (test_reason_of_a_stopped_clean_tour_is_the_first_...)",
+    "STOP_REASON_TABLE": "seq_tour's stop reasons -> reason / sub-label, as G6 g6_reasons M6a-M6f, P-202 (2) "
+                         "(test_reason_of_a_stop_with_nothing_else_failing_is_the_stop_rule)",
     "TF5_A7D_REASON": "seq_tour's 'A7d: drop suspected' stop reason (test_tf5_expected_restated_as_decided)",
     "TF5_A_SEPARATED_REASON": "seq_tour's 'A2/I1 failed (A separated)' stop reason, P-184 (2) (same test)",
     "CARRY_RCA_TRIGGER_MM": "P-187 N-R3-2 A; D32 README §3 (0.10 mm; reported trigger, not a limit)",
@@ -2101,13 +2104,17 @@ def test_d42_stop_reason_without_its_decision_is_inconsistent():
     assert any("without a failed start guard there" in f for f in _ev(rec)["failures"])
 
 
-def test_d42_failure_reason_of_a_stopped_clean_tour_is_the_existing_mapping():
-    """No new criterion id: a D42 stop in a clean tour fails 5.1 ops-recorded first (as every SAFE_STOP), mapped by
-    the decided table; §8 consistency findings map to OTHER ("8 .*")."""
-    for reason, state in (("carry loss suspected", "UNKNOWN"), ("carry/transit start discontinuity", "KNOWN")):
+def test_d42_failure_reason_of_a_stopped_clean_tour_names_the_stop_rule():
+    """No new criterion id: a D42 stop in a clean tour still fails 5.1 ops-recorded first (as every SAFE_STOP); the
+    reason (report only; G4_REASON_MAPPING_PROPOSAL, P-202 (2)) skips the stop's consequences and, as nothing else
+    fails, names the stop rule (G6 g6_reasons M6c / M6d)."""
+    for (reason, state), sub in zip((("carry loss suspected", "UNKNOWN"), ("carry/transit start discontinuity", "KNOWN")),
+                                    ("carry_drop", "start_guard")):
         res = _ev(_d42_stopped_at_carry(reason, state))
         assert C.first_failing_criterion(res["failures"]) == "5.1 ops-recorded"
-        assert C.failure_reason(res["failures"]) == "OTHER"
+        assert C.failure_reason(res["failures"]) == "HANDOFF_FAILURE"
+        d = C.reason_detail(res["failures"])
+        assert d["from"] == "stop rule" and d["stop_reason"] == reason and d["sub_label"] == sub, d
 
 
 # ---- fault tours: no D42 stop is an allowed decision of any fault --------------------------------------------------
@@ -2173,3 +2180,95 @@ def test_d42_analyze_faults_rules():
     rec["fault"] = {"id": "TF3", "op": 3, "op_kind": "turn"}
     assert AF.signal5_state_label(rec)["checks"].get("label_KNOWN") is True
     assert AF.rules_fired(clean_record()) == {}
+
+
+# ---- reason mapping of clean-tour SAFE_STOPs (docs/G4_REASON_MAPPING_PROPOSAL.md; P-202 (2); report only) -----------
+_SS = "{'k': 13, 'op': 22, 'reason': %r, 't': 80.0, 'state': 'UNKNOWN'}"
+_STOP = ["[5.1 ops-recorded] SAFE_STOP %s is not a stop the fault rules allow (fault None)" % _SS,
+         "[5.4 ops-completed] 22 of 30 planned operations", "[5.4 safe-stop] safe_stop = %s" % _SS,
+         "[5.4 final-state] observed moves ['L', 'R2'] != drawn moves"]
+
+
+def _stopped(reason, *extra):
+    return [x % reason for x in _STOP[:1]] + list(extra) + [_STOP[1], _STOP[2] % reason, _STOP[3]]
+
+
+def test_reason_of_a_stopped_clean_tour_is_the_first_criterion_after_the_stop_consequences():
+    f = _stopped("A7d: drop suspected", "[5.3 contacts] phase C2_carry#2: robot_stand = 1",
+                 "[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 13}]")
+    assert C.first_failing_criterion(f) == "5.1 ops-recorded"              # unchanged (section order, P-188 F-order a)
+    assert C.failure_reason(f) == "ROBOT_COLLISION"
+    d = C.reason_detail(f)
+    assert d["criterion"] == "5.3 contacts" and d["sub_label"] == "robot_stand" and d["stop_reason"] == "A7d: drop suspected"
+    f = _stopped("A7d: drop suspected", "[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 7}]")
+    assert C.failure_reason(f) == "HANDOFF_FAILURE" and C.reason_detail(f)["sub_label"] == "a7d_drop"
+    f = _stopped("A2/I1 failed", "[5.3 support] unsupported_steps_total = 13445",
+                 "[5.3 support] phase C2_carry#3: unsupported_steps = 13445", "[5.3 contacts] phase C2_carry#3: arm_arm = 2",
+                 "[5.3 retries] handoff 9: 2 attempts")
+    d = C.reason_detail(f)
+    assert d["reason"] == "HANDOFF_FAILURE" and d["criterion"] == "5.3 support" and d["sub_label"] == "carry_drop", d
+    f = _stopped("A2/I1 failed", "[5.3 support] unsupported_steps_total = 40", "[5.3 support] phase H3_5: unsupported_steps = 40")
+    assert C.reason_detail(f)["sub_label"] == "support"
+    f = _stopped("jam_stop", "[5.2 guard] t3: jam_stop fired in a clean tour: {'ft': 31.0}")
+    assert C.failure_reason(f) == "EXCESS_FORCE" and C.reason_detail(f)["criterion"] == "5.2 guard"
+
+
+def test_reason_of_a_stop_with_nothing_else_failing_is_the_stop_rule():
+    for stop, want, sub in (("A7d: drop suspected", "HANDOFF_FAILURE", "a7d_drop"),
+                            ("A2/I1 failed (A empty)", "HANDOFF_FAILURE", "a2i1_failed"),
+                            ("carry loss suspected", "HANDOFF_FAILURE", "carry_drop"),
+                            ("carry/transit start discontinuity", "HANDOFF_FAILURE", "start_guard"),
+                            ("jam_stop+R2", "EXCESS_FORCE", "jam_stop"), ("R2", "HANDOFF_FAILURE", "r2")):
+        d = C.reason_detail(_stopped(stop))
+        assert (d["reason"], d["from"], d["sub_label"]) == (want, "stop rule", sub), (stop, d)
+    d = C.reason_detail(_stopped("some new rule"))                         # unknown rule: the table, as before
+    assert d["reason"] == "OTHER" and d["criterion"] == "5.1 ops-recorded" and d["from"] == "first failing criterion"
+
+
+def test_reason_rule_leaves_other_records_unchanged():
+    # another 5.1 ops-recorded failure (not the stop's own) stays first: OTHER
+    f = _stopped("A7d: drop suspected", "[5.1 ops-recorded] 3 turn logs for 4 executed turn ops",
+                 "[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 7}]")
+    assert C.failure_reason(f) == "OTHER"
+    # no SAFE_STOP (no '5.4 safe-stop'): unchanged; a missing safe_stop key is not a stop
+    assert C.failure_reason(["[5.4 ops-completed] 3 of 30", "[5.4 final-state] x"]) == "HANDOFF_FAILURE"
+    assert C.failure_reason(["[5.1 ops-recorded] ops_completed 3 of 30 planned, no SAFE_STOP",
+                             "[5.4 safe-stop] safe_stop = not recorded"]) == "OTHER"
+    # fault tours: a stop there has no plain '5.4 safe-stop' (TF1 re-states it under 5.5 S6): unchanged
+    f = ["[5.1 ops-recorded] SAFE_STOP {'op': 9, 'reason': 'carry loss suspected'} is not a stop the fault rules allow",
+         "[5.5 S1] expected A2/I1", "[5.5 S6 / 5.4 safe-stop] safe_stop = {'op': 9, 'reason': 'carry loss suspected'}"]
+    assert C.failure_reason(f) == "OTHER" and C.reason_detail(f)["from"] == "first failing criterion"
+    # every single-id reason of FRP Q2 stays as registered (the rule needs a parsed stop reason)
+    for cid, want in FRP_Q2.items():
+        assert C.failure_reason([f"[{cid}] x"]) == want, cid
+
+
+def test_aggregate_reports_reason_details_beside_the_unchanged_reasons():
+    rec = clean_record()
+    rec["phases"]["C2_carry"]["robot_stand"] = 1
+    res = C.aggregate(_entries([rec]))
+    assert res["failure_reasons"]["T0"] == {"reason": "ROBOT_COLLISION", "first_failing": "5.3 contacts",
+                                            "criteria": ["5.3 contacts"]}
+    assert res["failure_reason_details"]["T0"]["criterion"] == "5.3 contacts"
+    assert res["failure_reason_details"]["T0"]["sub_label"] == "robot_stand"
+
+
+D10_RES = E9 / "pilot_d10" / "run" / "results"
+
+
+@pytest.mark.skipif(not (D10_RES / "MANIFEST.json").is_file(), reason="D10 records absent")
+def test_d10_reasons_after_the_mapping_change_and_pass_fail_unchanged():
+    """P-202 (2) condition: no D10 pass/fail outcome changes; the four stopped tours now report their causes, as G6's
+    hand-written expectations (experiments/D49_g6_offline/results/d10_g6_reason_expectations.json, g6-offline-tools)."""
+    man = json.loads((D10_RES / "MANIFEST.json").read_text(encoding="utf-8"))
+    got = {}
+    for t in man["trials"]:
+        rec = json.loads((D10_RES / t["exp"] / f"{t['tid']}.json").read_text(encoding="utf-8"))
+        ev = C.evaluate_record(rec, draw_seed=t.get("draw_seed"), expected_moves=t.get("sequence"), trace=None)
+        d = C.reason_detail(ev["failures"])
+        got[t["tid"]] = (ev["pass"], C.first_failing_criterion(ev["failures"]), d and (d["reason"], d["sub_label"]))
+    assert got == {"s28145": (True, None, None), "s28146": (True, None, None),
+                   "s28147": (False, "5.1 ops-recorded", ("ROBOT_COLLISION", "robot_stand")),
+                   "s28148": (False, "5.1 ops-recorded", ("HANDOFF_FAILURE", "a7d_drop")),
+                   "s28149": (False, "5.1 ops-recorded", ("HANDOFF_FAILURE", "carry_drop")),
+                   "s28150": (False, "5.1 ops-recorded", ("HANDOFF_FAILURE", "a7d_drop"))}, got
````

Part B: within-section order (apply after A).

<!-- patch: reason_mapping_B.patch base: g4-freeze-prep 0f0258a with reason_mapping_A.patch applied -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index 55891ce..129d984 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -2029,7 +2029,10 @@ P-187 #8 a); within a section, in the order the criteria appear in §5.x (open-d
 `8cf86da` `criteria.failure_reason` returned the first table row that fully matched any failing criterion id (table
 order, Appendix Z item 9); at PF `27a0f2d` (`b304ab6`) it takes the first failing criterion id
 (`first_failing_criterion`) and maps it by the first row whose regex fully matches it, which is the decided rule. The
-rows of this table are `criteria.FAILURE_REASON_TABLE` (`b304ab6`).
+rows of this table are `criteria.FAILURE_REASON_TABLE` (`b304ab6`). Within a section the code took the first id in the
+record's failure list until `criteria.CRITERION_ORDER` (the §5.x text order, as `tools/verify_g4.py`) made it follow
+the order stated here (`docs/G4_REASON_MAPPING_PROPOSAL.md` part B); a failure list holding an id not named in §5.x
+(another gate's addition) keeps the list order within its sections.
 
 ## Appendix Y. Change map (application aid; delete when applying)
 Status: **APPLIED** (text in place, no `OPEN` or `PILOT` marker; it may carry a `FILL` or `RESULT` marker),
diff --git a/experiments/E9_scored_g4/criteria.py b/experiments/E9_scored_g4/criteria.py
index 6635ceb..e91a891 100644
--- a/experiments/E9_scored_g4/criteria.py
+++ b/experiments/E9_scored_g4/criteria.py
@@ -256,6 +256,24 @@ FAILURE_REASON_TABLE = [
 ]
 FAILURE_REASON_SECTIONS = ("5.1", "5.2", "5.3", "5.4", "5.5", "8")   # FRP Q2: "first failing criterion id in the order
                                                                       # 5.1 -> 5.2 -> 5.3 -> 5.4 -> 5.5 -> 8"
+# Within a section (P-188 F-order a; Appendix A: "in the order the criteria appear in §5.x"): criterion ids in the order
+# of the §5.x text, as tools/verify_g4.py CRITERIA_ORDER (G4_REASON_MAPPING_PROPOSAL B; before it, the record's
+# failure-list order decided within a section). Ids of equal rank keep their list order; if any failing id is not in
+# the list (another gate's id, e.g. G6's "5.4 scramble"), list order decides within every section, as before; TF1's "5.5 S6 / ..." re-statements rank as "5.5 S6".
+CRITERION_ORDER = (
+    "5.1 harness", "5.1 numerical", "5.1 edit-audit", "5.1 model-audit", "5.1 magnets", "5.1 magnet-validity",
+    "5.1 t0-solved", "5.1 pre-t0", "5.1 start-contacts", "5.1 ops-recorded",
+    "5.2 oracle", "5.2 state", "5.2 turn-error", "5.2 drift", "5.2 penetration", "5.2 causality", "5.2 drive",
+    "5.2 rollback", "5.2 contacts", "5.2 core-slip", "5.2 core-rot", "5.2 guard", "5.2 fields",
+    "5.3 support", "5.3 contacts", "5.3 penetration", "5.3 retries", "5.3 A7d-drop", "5.3 handoff-pose",
+    "5.4 ops-completed", "5.4 safe-stop", "5.4 missed-detections", "5.4 sequence", "5.4 final-state",
+    "5.4 residual-end",
+    "5.5 fault-definition", "5.5 S1", "5.5 S2", "5.5 S3", "5.5 S4", "5.5 S5", "5.5 S6", "5.5 penetration",
+    "5.5 TF5-latency",
+    "8 thresholds",
+    "5.6 parse",
+)
+_CRITERION_RANK = {c: i for i, c in enumerate(CRITERION_ORDER)}
 # Reason of a clean tour that ended in an online SAFE_STOP (docs/G4_REASON_MAPPING_PROPOSAL.md, approved on condition by
 # P-202 (2); Appendix A; report only, never part of pass/fail). Such a tour fails "5.1 ops-recorded" first, which maps
 # to OTHER whatever caused the stop. For the REASON only, the failures that restate the stop are skipped and the first
@@ -1814,9 +1832,12 @@ def _section_rank(cid: str) -> int:
 
 def first_failing_criterion(failures: list[str]) -> str | None:
     """P-187 #8 a / FRP Q2: the first failing criterion id in section order 5.1 -> 5.2 -> 5.3 -> 5.4 -> 5.5 -> 8;
-    within a section, the first in the record's failure list (for §5.2 the earliest failing turn)."""
+    within a section, in the order of the §5.x text (CRITERION_ORDER; P-188 F-order a); equal ranks in list order;
+    list order within a section if any failing id is not in CRITERION_ORDER (an id another gate adds)."""
     ids = [criterion_id(f) for f in failures]
-    return min(ids, key=_section_rank) if ids else None      # min() keeps the first of equal rank
+    known = all(c.split(" / ")[0] in _CRITERION_RANK for c in ids)
+    rank = lambda c: (_section_rank(c), _CRITERION_RANK[c.split(" / ")[0]] if known else 0)  # noqa: E731
+    return min(ids, key=rank) if ids else None      # min() keeps the first of equal rank
 
 
 def failure_reason(failures: list[str], table=None):
diff --git a/tests/test_g4_criteria.py b/tests/test_g4_criteria.py
index 42a489c..0b08ad6 100644
--- a/tests/test_g4_criteria.py
+++ b/tests/test_g4_criteria.py
@@ -1368,7 +1368,7 @@ def test_failure_reason_criterion_order_decides_not_table_row_order(monkeypatch)
     # the failure list order is not the section order either: §8 failures are listed before §5.2 in a record
     assert C.first_failing_criterion(["[8 thresholds] x", "[5.4 sequence] y", "[5.2 drift] z"]) == "5.2 drift"
     assert C.first_failing_criterion(["[5.5 S6 / 5.3 contacts] x", "[5.4 residual-end] y"]) == "5.4 residual-end"
-    assert C.first_failing_criterion(["[5.2 drift] t2", "[5.2 core-rot] t0"]) == "5.2 drift"   # list order within
+    assert C.first_failing_criterion(["[5.2 drift] t2", "[5.2 core-rot] t0"]) == "5.2 drift"   # §5.x order within
     assert C.first_failing_criterion([]) is None and C.failure_reason([]) is None
     monkeypatch.setattr(C, "FAILURE_REASON_TABLE", [])
     assert C.aggregate(_entries([bad]))["failure_reasons"]["T0"]["reason"] is None
@@ -1771,6 +1771,8 @@ DOCUMENTED_ONLY = {
     "PREFAULT_FAULTS": "P-188 D-2 a: TF2-TF5 (derived from FAULT_OP_KIND without TF1)",
     "STORED_PASS_RULES": "brief #7 options a / b (the decided value is the TBD STORED_PASS_RULE)",
     "FAILURE_REASON_SECTIONS": "FRP Q2 / P-187 #8 a section order (test_failure_reason_table_is_frp_q2)",
+    "CRITERION_ORDER": "P-188 F-order a within-section order, §5.x text (test_first_failing_criterion_within_a_..."
+                       "section_follows_the_section_text_order)",
     "STOP_CONSEQUENCES": "reason of a stopped clean tour, P-202 (2) (test_reason_of_a_stopped_clean_tour_is_the_first_...)",
     "STOP_REASON_TABLE": "seq_tour's stop reasons -> reason / sub-label, as G6 g6_reasons M6a-M6f, P-202 (2) "
                          "(test_reason_of_a_stop_with_nothing_else_failing_is_the_stop_rule)",
@@ -2272,3 +2274,26 @@ def test_d10_reasons_after_the_mapping_change_and_pass_fail_unchanged():
                    "s28148": (False, "5.1 ops-recorded", ("HANDOFF_FAILURE", "a7d_drop")),
                    "s28149": (False, "5.1 ops-recorded", ("HANDOFF_FAILURE", "carry_drop")),
                    "s28150": (False, "5.1 ops-recorded", ("HANDOFF_FAILURE", "a7d_drop"))}, got
+
+
+def test_first_failing_criterion_within_a_section_follows_the_section_text_order():
+    """P-188 F-order a / Appendix A: "within a section, in the order the criteria appear in §5.x" (CRITERION_ORDER; the
+    same order as tools/verify_g4.py CRITERIA_ORDER), not the record's failure-list order (G4_REASON_MAPPING_PROPOSAL B)."""
+    assert C.first_failing_criterion(["[5.2 core-rot] t0", "[5.2 drift] t2"]) == "5.2 drift"
+    assert C.first_failing_criterion(["[5.3 penetration] phase H1_1", "[5.3 contacts] phase H3_2: arm_arm = 1"]) \
+        == "5.3 contacts"
+    assert C.first_failing_criterion(["[5.3 A7d-drop] x", "[5.3 retries] y", "[5.3 support] z"]) == "5.3 support"
+    assert C.first_failing_criterion(["[5.4 final-state] x", "[5.4 ops-completed] y"]) == "5.4 ops-completed"
+    assert C.first_failing_criterion(["[5.5 TF5-latency] x", "[5.5 S1] y"]) == "5.5 S1"
+    assert C.first_failing_criterion(["[5.5 S6 / 5.3 contacts] x", "[5.5 S2] y"]) == "5.5 S2"   # S6 re-statement = S6
+    assert C.first_failing_criterion(["[5.5 S6] x", "[5.5 S6 / 5.3 contacts] y"]) == "5.5 S6"   # equal rank: list
+    assert C.first_failing_criterion(["[5.2 brand-new] x", "[5.2 guard] y"]) == "5.2 brand-new"  # unlisted: list order
+    assert C.first_failing_criterion(["[5.4 scramble] x", "[5.4 final-state] y"]) == "5.4 scramble"   # G6's id
+    assert C.first_failing_criterion(["[5.4 final-state] y", "[5.4 scramble] x", "[5.3 support] z"]) == "5.3 support"
+    src = (E9 / "criteria.py").read_text(encoding="utf-8")
+    emitted = set(re.findall(r'_f\("([0-9.]+ [A-Za-z0-9-]+)"', src)) | {"5.1 ops-recorded", "5.5 fault-definition",
+                                                                       "8 thresholds"}
+    emitted |= {f"5.5 S{i}" for i in range(1, 7)}
+    assert emitted <= set(C.CRITERION_ORDER), emitted - set(C.CRITERION_ORDER)
+    assert [c.split(" ", 1)[0] for c in C.CRITERION_ORDER] == sorted(
+        (c.split(" ", 1)[0] for c in C.CRITERION_ORDER), key=lambda x: (C.FAILURE_REASON_SECTIONS + ("5.6",)).index(x))
````

Part C: the companion change to the independent re-judge (apply in the same change as A).

<!-- patch: reason_mapping_C_verify_g4.patch base: g7-repro-guide 58a70de -->
````diff
diff --git a/tests/test_verify_g4.py b/tests/test_verify_g4.py
index 8bc9cc1..05fc8c7 100644
--- a/tests/test_verify_g4.py
+++ b/tests/test_verify_g4.py
@@ -178,7 +178,8 @@ def test_committed_d10_records_judged(g4):
     assert j["pass"], j["failures"]
     assert len([h for h in j["info"]["handoff_pose"] if h["status"] == "PASS"]) == 14
     j = g4.judge_record(_rec("s28147"), _trial("s28147"), "smoke")
-    assert not j["pass"] and j["first"] == "5.1 ops-recorded" and j["reason"] == "OTHER"
+    assert not j["pass"] and j["first"] == "5.1 ops-recorded" and j["reason_first"] == "OTHER"
+    assert j["reason"] == "ROBOT_COLLISION" and j["reason_criterion"] == "5.3 contacts"     # P-202 (2) rule
     assert "5.3 contacts" in j["ids"] and any("C2_carry#2: robot_stand = 1" in m for _, m in j["failures"])
 
 
@@ -384,7 +385,7 @@ def test_synthetic_run_passes_then_tampering(g4, tmp_path, capsys):
 def test_changed_state_is_found_and_disagrees_with_criteria(g4, tmp_path, capsys):
     repo, out, tf = _build_run(tmp_path)
     claims = {"s28145": {"pass": True, "failures": [], "first_failing": None, "reason": None},
-              "s28147": {"pass": False, "first_failing": "5.1 ops-recorded", "reason": "OTHER",
+              "s28147": {"pass": False, "first_failing": "5.1 ops-recorded", "reason": "ROBOT_COLLISION",
                          "failures": ["[5.1 ops-recorded] x", "[5.3 contacts] x", "[5.3 A7d-drop] x",
                                       "[5.4 ops-completed] x", "[5.4 safe-stop] x", "[5.4 final-state] x"]}}
     cf = tmp_path / "crit.json"
@@ -474,5 +475,34 @@ def test_real_d10_rejudge(g4, capsys):
         assert f"  {tid} " in o and next(x for x in o.splitlines() if x.startswith(f"  {tid} ")).count("PASS") == 1
     for tid in ("s28147", "s28148", "s28149", "s28150"):
         assert "first 5.1 ops-recorded -> OTHER" in next(x for x in o.splitlines() if x.startswith(f"  {tid} "))
+    want = {"s28147": "5.3 contacts -> ROBOT_COLLISION", "s28148": "5.3 A7d-drop -> HANDOFF_FAILURE",
+            "s28149": "5.3 support -> HANDOFF_FAILURE", "s28150": "5.3 A7d-drop -> HANDOFF_FAILURE"}
+    for tid, w in want.items():                                  # P-202 (2): stopped clean tours name their cause
+        assert f"reason (stopped clean tour, P-202 (2)) {w}" in next(x for x in o.splitlines()
+                                                                    if x.startswith(f"  {tid} "))
     assert "kill-and-resume evidence: 2 starts; orphans moved to _interrupted/ and logged: 1; reconciled ledger " \
            "lines: 1" in o
+
+
+def test_stopped_clean_tour_reason_p202(g4):
+    """Appendix A as amended by P-202 (2) (docs/G4_REASON_MAPPING_PROPOSAL.md), the same rule as criteria.reason_detail."""
+    ss = {"op": 7, "reason": "A7d: drop suspected"}
+    F = g4.Fails()
+    for c, m in (("5.1 ops-recorded", f"SAFE_STOP {ss} in a clean tour (no fault rule allows it)"),
+                 ("5.3 A7d-drop", "x"), ("5.4 ops-completed", "x"), ("5.4 safe-stop", "x"), ("5.4 final-state", "x")):
+        F.add(c, m)
+    assert g4.stopped_tour_reason("clean", F, {"safe_stop": ss})[:2] == ("5.3 A7d-drop", "HANDOFF_FAILURE")
+    assert g4.stopped_tour_reason("TF1", F, {"safe_stop": ss}) is None                # fault tours unchanged
+    assert g4.stopped_tour_reason("clean", F, {"safe_stop": None}) is None
+    F.add("5.1 ops-recorded", "op 3 (turn t1) completed but its turn log is missing")   # not the stop's own: stays
+    assert g4.stopped_tour_reason("clean", F, {"safe_stop": ss})[:2] == ("5.1 ops-recorded", "OTHER")
+    for stop, want in (("jam_stop+R2", "EXCESS_FORCE"), ("R2", "HANDOFF_FAILURE"), ("carry loss suspected",
+                       "HANDOFF_FAILURE"), ("carry/transit start discontinuity", "HANDOFF_FAILURE"),
+                       ("A2/I1 failed (A empty)", "HANDOFF_FAILURE")):
+        G = g4.Fails()
+        G.add("5.1 ops-recorded", "SAFE_STOP {...} in a clean tour (no fault rule allows it)")
+        G.add("5.4 safe-stop", "x")
+        assert g4.stopped_tour_reason("clean", G, {"safe_stop": {"reason": stop}})[1:2] == (want,), stop
+    G = g4.Fails()
+    G.add("5.4 safe-stop", "x")
+    assert g4.stopped_tour_reason("clean", G, {"safe_stop": {"reason": "new rule"}}) is None   # unregistered: as before
diff --git a/tools/verify_g4.py b/tools/verify_g4.py
index 0b336ad..ad02966 100644
--- a/tools/verify_g4.py
+++ b/tools/verify_g4.py
@@ -167,6 +167,16 @@ REASON_ROWS = (
     (r"5\.3 (support|retries|A7d-drop|handoff-pose)|5\.4 (ops-completed|safe-stop)", "HANDOFF_FAILURE"),
     (r"5\.4 sequence|5\.5 .*|8 .*", "OTHER"),
 )
+# Appendix A as amended by P-202 (2) (docs/G4_REASON_MAPPING_PROPOSAL.md): a clean tour that ended in an online
+# SAFE_STOP with a recorded reason skips, for the reason only, its SAFE_STOP "5.1 ops-recorded" failure and 5.4
+# ops-completed / safe-stop / final-state; the first remaining id gives the reason by REASON_ROWS; if none remains, the
+# stop rule (first '+'-component) by STOP_REASON_ROWS; an unregistered stop rule falls back to the first failing id.
+STOP_CONSEQUENCE_IDS = ("5.4 ops-completed", "5.4 safe-stop", "5.4 final-state")
+STOP_REASON_ROWS = (
+    (r"A7d: drop suspected", "HANDOFF_FAILURE"), (r"A2/I1 failed.*", "HANDOFF_FAILURE"),
+    (r"carry loss suspected", "HANDOFF_FAILURE"), (r"carry/transit start discontinuity", "HANDOFF_FAILURE"),
+    (r"jam_stop", "EXCESS_FORCE"), (r"R2", "HANDOFF_FAILURE"),
+)
 
 _CL = None
 
@@ -1062,6 +1072,24 @@ def failure_reason(ids: list[str]) -> tuple[str | None, str | None]:
     return first, "UNMAPPED"
 
 
+def stopped_tour_reason(kind, F, rec) -> tuple[str | None, str | None, str] | None:
+    """(criterion id used or None, reason, how) for a clean tour that ended in an online SAFE_STOP (P-202 (2)); None if
+    the rule does not apply."""
+    ss = rec.get("safe_stop") if isinstance(rec, dict) else None
+    if kind != "clean" or not F or not isinstance(ss, dict) or not isinstance(ss.get("reason"), str):
+        return None
+    rest = sorted({c for c, msg in F if c not in STOP_CONSEQUENCE_IDS
+                   and not (c == "5.1 ops-recorded" and str(msg).startswith("SAFE_STOP "))}, key=lambda c: _RANK[c])
+    if rest:
+        first, reason = failure_reason(rest)
+        return first, reason, "first failing criterion after the stop's consequences"
+    head = ss["reason"].split("+")[0]
+    for rx, reason in STOP_REASON_ROWS:
+        if re.fullmatch(rx, head):
+            return None, reason, f"stop rule {head!r}"
+    return None
+
+
 def judge_record(rec, trial: dict | None = None, mode: str = "smoke", trace_loader=None) -> dict:
     """Independent per-record judgement: {'kind', 'pass', 'failures': [(id, detail)], 'ids', 'first', 'reason',
     'info'}."""
@@ -1069,7 +1097,7 @@ def judge_record(rec, trial: dict | None = None, mode: str = "smoke", trace_load
     info: dict = {}
     if not isinstance(rec, dict):
         F.add("5.1 harness", "record is not a JSON object")
-        return _result(None, F, info)
+        return _result(None, F, info)          # no record: the P-202 (2) rule does not apply
     f = rec.get("fault")
     fid = f.get("id") if isinstance(f, dict) else (None if f is None else str(f))
     kind = "clean" if f is None else (fid or "unknown-fault")
@@ -1077,7 +1105,7 @@ def judge_record(rec, trial: dict | None = None, mode: str = "smoke", trace_load
     check_integrity(rec, F)
     check_thresholds(rec, mode, F)
     if rec.get("void") is not False or any(rec.get(k) for k in ("harness_exception", "harness_error", "aborted")):
-        return _result(kind, F, info)
+        return _result(kind, F, info, rec)
     check_ops_recorded(rec, kind, fault_op, F)
     if kind == "clean":
         check_turns(rec, F)
@@ -1094,13 +1122,16 @@ def judge_record(rec, trial: dict | None = None, mode: str = "smoke", trace_load
         check_fault(rec, trial, kind, trace_loader, F, info)
     info["handoff_pose"] = [{x: h[x] for x in ("k", "receiver", "mm", "deg", "status")}
                             for h in handoff_poses(rec)]
-    return _result(kind, F, info)
+    return _result(kind, F, info, rec)
 
 
-def _result(kind, F: Fails, info: dict) -> dict:
+def _result(kind, F: Fails, info: dict, rec=None) -> dict:
     ids = sorted({c for c, _ in F}, key=lambda c: _RANK[c])
-    first, reason = failure_reason(ids)
+    first, reason_first = failure_reason(ids)
+    st = stopped_tour_reason(kind, F, rec)
+    reason, how = (st[1], st[2]) if st else (reason_first, "first failing criterion")
     return {"kind": kind, "pass": not F, "failures": list(F), "ids": ids, "first": first, "reason": reason,
+            "reason_first": reason_first, "reason_how": how, "reason_criterion": st[0] if st else first,
             "info": info}
 
 
@@ -1421,8 +1452,9 @@ def compare(mine: dict[str, dict], theirs: dict[str, dict], detailed: bool) -> l
         else:
             if a["pass"] != b.get("pass"):
                 d.append(f"pass: mine {a['pass']}, criteria.py {b.get('pass')}")
-            if a["reason"] != b.get("reason"):
-                d.append(f"reason: mine {a['reason']}, criteria.py {b.get('reason')}")
+            mr = a["reason_first"] if b.get("reason_rule") == "first failing criterion" else a["reason"]
+            if mr != b.get("reason"):
+                d.append(f"reason: mine {mr}, criteria.py {b.get('reason')}")
             if detailed:
                 if a["first"] != b.get("first_failing"):
                     d.append(f"first failing: mine {a['first']}, criteria.py {b.get('first_failing')}")
@@ -1439,7 +1471,8 @@ def load_compare(path: Path) -> tuple[dict, bool]:
     D42 re-judge (index 0 = criteria.py at the base commit)."""
     obj = json.loads(path.read_text(encoding="utf-8"))
     if isinstance(obj, dict) and isinstance(obj.get("records"), dict):
-        return ({tid: {"pass": (v.get("pass") or [None])[0], "reason": (v.get("reason") or [None])[0]}
+        return ({tid: {"pass": (v.get("pass") or [None])[0], "reason": (v.get("reason") or [None])[0],
+                       "reason_rule": "first failing criterion"}        # made before P-202 (2): compared as such
                  for tid, v in obj["records"].items()}, False)
     return obj, True
 
@@ -1569,7 +1602,10 @@ def main(argv=None) -> int:
         poses = [h for h in j["info"].get("handoff_pose", []) if h["status"] != "NOT_CHECKABLE"]
         pmax = (max(h["mm"] for h in poses), max(h["deg"] for h in poses)) if poses else None
         print(f"  {tid} {t.get('hold'):8s} {j['kind']:5s} {'PASS' if j['pass'] else 'FAIL'}"
-              + ("" if j["pass"] else f"; first {j['first']} -> {j['reason']}; ids {', '.join(j['ids'])}")
+              + ("" if j["pass"] else f"; first {j['first']} -> {j['reason_first']}; ids {', '.join(j['ids'])}")
+              + ("" if j["pass"] or j["reason_how"] == "first failing criterion" else
+                 f"; reason (stopped clean tour, P-202 (2)) {j['reason_criterion'] or '-'} -> {j['reason']}"
+                 f" ({j['reason_how']})")
               + (f"; handoff pose max {pmax[0]:.3f} mm / {pmax[1]:.3f} deg over {len(poses)}" if pmax else ""))
         for c, msg in (j["failures"] if a.full else j["failures"][:4]):
             print(f"      [{c}] {msg[:200]}")
````

Part D: jam stops name EXCESS_FORCE, unregistered stops keep OTHER (P-204 (3); apply after 08; AWAITING REVIEW).

<!-- patch: reason_mapping_D.patch base: main 3b9dfaf + merge-plan 9.6 merges (g4-postpilot-prep 76de25b) + patches 01-08 -->
````diff
diff --git a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
index e40f071..e1ae3e4 100644
--- a/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
+++ b/experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md
@@ -1178,7 +1178,9 @@ reported as descriptive counts only.
   (Appendix A). **Stopped clean tours (P-202 (2), `docs/G4_REASON_MAPPING_PROPOSAL.md`):** the reason of a clean tour
   that ended in an online SAFE_STOP skips the failures that restate the stop and maps the first remaining failing
   criterion; if nothing else fails, the stop rule names it (Appendix A, second table; `criteria.reason_detail`). The
-  first failing criterion itself and every pass/fail outcome are unchanged.
+  first failing criterion itself and every pass/fail outcome are unchanged. Part D (P-204 (3)): a `jam_stop` names
+  `EXCESS_FORCE` even when other failures remain (unless another 5.1 failure remains), and an unregistered stop
+  reason keeps `OTHER` even when other failures remain (Appendix A).
 
 ### 7.2 Void starts (decided, P-183 D5)
 A start failing the pre-t0 checks (`void_reasons`) **fails the trial** (as G2); it is not replaced. `FACT`: `run.py`
@@ -1618,6 +1620,10 @@ any round-2 record; §0.12, §0.17):**
 - P-202 (2): the reason of a stopped clean tour names its cause (Appendix A; `docs/G4_REASON_MAPPING_PROPOSAL.md`),
   approved on condition that no D10 pass/fail outcome changes (checked: none changes; the four stopped D10 tours
   report ROBOT_COLLISION / HANDOFF_FAILURE instead of OTHER). Amends P-197 (2) for clean tours only; report only.
+- P-204 (3): part D of the same mapping (`docs/G4_REASON_MAPPING_PROPOSAL.md` RM-5): a `jam_stop` names `EXCESS_FORCE`
+  and an unregistered stop reason keeps `OTHER` even when other failures remain, as G6 (`g6_reasons.py` M6e, M6z);
+  approved on condition that it is validated in a throwaway clone, leaves every D10 pass/fail and first failing
+  criterion unchanged (checked: unchanged, and the four D10 reasons too) and is reviewed before it is applied.
 - P-198: A7d detector C2c (window start and 0.11 N unchanged; re-check on mean < −0.11 N or slope > 2.5 N/s; drop
   otherwise; fail-safe drop 0.6 s after the window start); B's aperture-band status and A's gripper actuator
   force/ctrl logged only; partial-load drops disclosed as missed; D45 stage 0 injection tests after the round-2 pilot
@@ -2028,6 +2034,10 @@ restate the stop: the "5.1 ops-recorded" failure that names the SAFE_STOP (any o
 "5.4 ops-completed", "5.4 safe-stop" and "5.4 final-state". The first remaining failing criterion id, in the order
 above, is mapped by the table below. If none remains, the stop rule (first `+`-component of the stop reason) gives the
 reason by the second table; an unregistered stop reason falls back to the first table on the first failing criterion.
+**Part D (P-204 (3)):** a `jam_stop` gives `EXCESS_FORCE` by the second table even when other failures remain, unless
+the first remaining one is a 5.1 failure (it stays first, as for every stop rule); an unregistered stop reason takes the
+first table on the first failing criterion of the whole list (`OTHER` for the stop's own "5.1 ops-recorded") even when
+other failures remain (G6 `g6_reasons.py` M6e, M6z).
 A sub-label (report only, no new taxonomy label) names the cause more finely: the contact key for "contacts"
 (e.g. `robot_stand`), `carry_drop` for "5.3 support" in a carry phase (`C1_park`, `C2_carry`, `C3_unpark`), otherwise
 `support`, `a7d_drop`, `retries`, `handoff_pose`, or the stop rule's label. Fault tours are unchanged (5.5 and TF1's
@@ -2049,7 +2059,7 @@ g6_reasons.py` M5, M6a-M6f), applied in G4's section order instead of G6's first
 | 5.3 support, retries, A7d-drop, handoff-pose; 5.4 ops-completed, safe-stop | `HANDOFF_FAILURE` |
 | 5.4 sequence, any 5.5, any 8 | `OTHER` |
 
-| Stop rule (clean tour, nothing else failing) | Reason | Sub-label |
+| Stop rule (clean tour, nothing else failing; `jam_stop` also otherwise, part D) | Reason | Sub-label |
 |---|---|---|
 | A7d: drop suspected | `HANDOFF_FAILURE` | `a7d_drop` |
 | A2/I1 failed (also "(A separated)", "(A empty)") | `HANDOFF_FAILURE` | `a2i1_failed` |
diff --git a/experiments/E9_scored_g4/criteria.py b/experiments/E9_scored_g4/criteria.py
index 07bb58c..06bfdfe 100644
--- a/experiments/E9_scored_g4/criteria.py
+++ b/experiments/E9_scored_g4/criteria.py
@@ -1878,6 +1878,14 @@ def _sub_label(cid: str, failures: list[str]) -> str | None:
     return {"5.3 A7d-drop": "a7d_drop", "5.3 retries": "retries", "5.3 handoff-pose": "handoff_pose"}.get(cid)
 
 
+# Part D of the stopped-clean-tour reason (P-204 (3); docs/G4_REASON_MAPPING_PROPOSAL.md RM-5; report only): these stop
+# rules name the reason (STOP_REASON_TABLE) even when other failures remain, unless a 5.1 failure other than the stop's
+# own remains (it stays first, as for every stop rule); G6 g6_reasons.py M6e. An unregistered stop rule keeps the first
+# failing criterion of the whole list (OTHER for the stop's own "5.1 ops-recorded"), even when other failures remain;
+# G6 M6z. Placed here, below every criteria.py line that G6 cites (g4_reason_mode.CRITERIA_LINE_AFTER_P202_2).
+STOP_RULES_NAMED_FIRST = ("jam_stop",)
+
+
 def reason_detail(failures: list[str], table=None) -> dict | None:
     """How the reason of a failing record is chosen (report only): {"reason", "criterion" (the id mapped, None for a
     stop rule), "from", "stop_reason", "sub_label"}; None if nothing failed. Raises ValueError while the table is
@@ -1890,15 +1898,14 @@ def reason_detail(failures: list[str], table=None) -> dict | None:
     stop = stop_reason_of(failures)
     use, src = failures, "first failing criterion"
     if stop is not None:
+        head = stop.split("+")[0]
+        row = next((r for r in STOP_REASON_TABLE if re.fullmatch(r[0], head)), None)
         rest = [f for f in failures if not f.startswith(STOP_CONSEQUENCES)]
-        if rest:
+        if row is not None and (not rest or (head in STOP_RULES_NAMED_FIRST
+                                             and first_failing_criterion(rest).split(" ", 1)[0] != "5.1")):
+            return {"reason": row[1], "criterion": None, "from": "stop rule", "stop_reason": stop, "sub_label": row[2]}
+        if row is not None:                 # registered: part A; unregistered: the whole list (part D, G6 M6z)
             use, src = rest, "first failing criterion after the stop's consequences"
-        else:
-            head = stop.split("+")[0]
-            for pattern, reason, sub in STOP_REASON_TABLE:
-                if re.fullmatch(pattern, head):
-                    return {"reason": reason, "criterion": None, "from": "stop rule", "stop_reason": stop,
-                            "sub_label": sub}
     cid = first_failing_criterion(use)
     reason = next((r for pattern, r in rows if re.fullmatch(pattern, cid)), None)
     return {"reason": reason, "criterion": cid, "from": src, "stop_reason": stop, "sub_label": _sub_label(cid, use)}
diff --git a/tests/test_g4_criteria.py b/tests/test_g4_criteria.py
index d547c2a..4f860aa 100644
--- a/tests/test_g4_criteria.py
+++ b/tests/test_g4_criteria.py
@@ -1789,6 +1789,8 @@ DOCUMENTED_ONLY = {
     "STOP_CONSEQUENCES": "reason of a stopped clean tour, P-202 (2) (test_reason_of_a_stopped_clean_tour_is_the_first_...)",
     "STOP_REASON_TABLE": "seq_tour's stop reasons -> reason / sub-label, as G6 g6_reasons M6a-M6f, P-202 (2) "
                          "(test_reason_of_a_stop_with_nothing_else_failing_is_the_stop_rule)",
+    "STOP_RULES_NAMED_FIRST": "stop rules that name the reason even when other failures remain, P-204 (3) part D "
+                              "(test_part_d_jam_stop_names_excess_force_even_when_other_failures_remain)",
     "TF5_A7D_REASON": "seq_tour's 'A7d: drop suspected' stop reason (test_tf5_expected_restated_as_decided)",
     "TF5_A_SEPARATED_REASON": "seq_tour's 'A2/I1 failed (A separated)' stop reason, P-184 (2) (same test)",
     "CARRY_RCA_TRIGGER_MM": "P-187 N-R3-2 A; D32 README §3 (0.10 mm; reported trigger, not a limit)",
@@ -2225,7 +2227,8 @@ def test_reason_of_a_stopped_clean_tour_is_the_first_criterion_after_the_stop_co
     f = _stopped("A2/I1 failed", "[5.3 support] unsupported_steps_total = 40", "[5.3 support] phase H3_5: unsupported_steps = 40")
     assert C.reason_detail(f)["sub_label"] == "support"
     f = _stopped("jam_stop", "[5.2 guard] t3: jam_stop fired in a clean tour: {'ft': 31.0}")
-    assert C.failure_reason(f) == "EXCESS_FORCE" and C.reason_detail(f)["criterion"] == "5.2 guard"
+    assert C.failure_reason(f) == "EXCESS_FORCE"                            # part D (P-204 (3)): the stop rule names it
+    assert C.reason_detail(f)["from"] == "stop rule" and C.reason_detail(f)["sub_label"] == "jam_stop"
 
 
 def test_reason_of_a_stop_with_nothing_else_failing_is_the_stop_rule():
@@ -2310,3 +2313,62 @@ def test_first_failing_criterion_within_a_section_follows_the_section_text_order
     assert emitted <= set(C.CRITERION_ORDER), emitted - set(C.CRITERION_ORDER)
     assert [c.split(" ", 1)[0] for c in C.CRITERION_ORDER] == sorted(
         (c.split(" ", 1)[0] for c in C.CRITERION_ORDER), key=lambda x: (C.FAILURE_REASON_SECTIONS + ("5.6",)).index(x))
+
+
+# ---- part D (P-204 (3), docs/G4_REASON_MAPPING_PROPOSAL.md RM-5): jam stops name EXCESS_FORCE, unregistered stops OTHER
+def test_part_d_jam_stop_names_excess_force_even_when_other_failures_remain():
+    for stop in ("jam_stop", "jam_stop+R2"):
+        for extra in (["[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 7}]"],
+                      ["[5.3 contacts] phase H2_7: robot_stand = 1", "[5.3 retries] handoff 7: 2 attempts"],
+                      ["[5.2 core-rot] t2: 2.155 > 2.0", "[5.4 missed-detections] t2 audit"]):
+            d = C.reason_detail(_stopped(stop, *extra))
+            assert (d["reason"], d["from"], d["criterion"], d["sub_label"], d["stop_reason"]) == (
+                "EXCESS_FORCE", "stop rule", None, "jam_stop", stop), (stop, extra, d)
+            assert C.first_failing_criterion(_stopped(stop, *extra)) == "5.1 ops-recorded"     # unchanged
+    # a 5.1 failure other than the stop's own still comes first (as part A for every stop rule)
+    f = _stopped("jam_stop", "[5.1 ops-recorded] 3 turn logs for 4 executed turn ops", "[5.2 guard] t3: jam_stop fired")
+    d = C.reason_detail(f)
+    assert (d["reason"], d["criterion"], d["from"]) == ("OTHER", "5.1 ops-recorded",
+                                                        "first failing criterion after the stop's consequences"), d
+    f = _stopped("jam_stop", "[5.1 numerical] qacc warning at step 5", "[5.2 guard] t3: jam_stop fired")
+    assert C.failure_reason(f) == "SIM_NUMERICAL_ERROR"
+    # the other registered stop rules keep part A (first remaining failure, else the stop rule)
+    f = _stopped("R2", "[5.2 guard] t3: R2 fired in a clean tour")
+    assert C.reason_detail(f)["criterion"] == "5.2 guard" and C.failure_reason(f) == "EXCESS_FORCE"
+    f = _stopped("A2/I1 failed", "[5.3 A7d-drop] x")
+    assert C.reason_detail(f)["criterion"] == "5.3 A7d-drop"
+
+
+def test_part_d_unregistered_stop_keeps_other_even_when_other_failures_remain():
+    for extra in ([], ["[5.3 A7d-drop] A7d drop decision in a clean tour: [{'k': 7}]"],
+                  ["[5.2 guard] t3: something fired", "[5.3 contacts] phase H2_7: arm_arm = 1"]):
+        d = C.reason_detail(_stopped("something new", *extra))
+        assert (d["reason"], d["criterion"], d["from"], d["stop_reason"]) == (
+            "OTHER", "5.1 ops-recorded", "first failing criterion", "something new"), (extra, d)
+    # an earlier 5.1 failure is still the first failing criterion (old rule on the whole list)
+    assert C.failure_reason(_stopped("something new", "[5.1 numerical] nan")) == "SIM_NUMERICAL_ERROR"
+
+
+# G6's stop-rule cases (experiments/D49_g6_offline/test_d49_reasons.py test_stop_rule_labels, g6-offline-tools 7fdc198):
+# D10 s28148 (A7d drop decision at op 10, SAFE_STOP at op 10) with its safe_stop.reason replaced; G6's primary reason
+# (g6_reasons.py M6a-M6f, M6z) per case. Part D makes G4's reason equal it in all ten.
+G6_STOP_CASES = (("A7d: drop suspected", "HANDOFF_FAILURE"), ("A2/I1 failed", "HANDOFF_FAILURE"),
+                 ("A2/I1 failed (A separated)", "HANDOFF_FAILURE"), ("A2/I1 failed (A empty)", "HANDOFF_FAILURE"),
+                 ("carry loss suspected", "HANDOFF_FAILURE"), ("carry/transit start discontinuity", "HANDOFF_FAILURE"),
+                 ("jam_stop", "EXCESS_FORCE"), ("jam_stop+R2", "EXCESS_FORCE"), ("R2", "HANDOFF_FAILURE"),
+                 ("something new", "OTHER"))
+
+
+@pytest.mark.skipif(not (D10_RES / "MANIFEST.json").is_file(), reason="D10 records absent")
+def test_part_d_g6_stop_rule_cases_on_d10_s28148_agree_with_g6():
+    man = json.loads((D10_RES / "MANIFEST.json").read_text(encoding="utf-8"))
+    t = next(t for t in man["trials"] if t["tid"] == "s28148")
+    base = json.loads((D10_RES / t["exp"] / "s28148.json").read_text(encoding="utf-8"))
+    assert base["safe_stop"]["op"] == 10 and base["safe_stop"]["reason"] == "A7d: drop suspected"
+    got = {}
+    for stop, _want in G6_STOP_CASES:
+        rec = copy.deepcopy(base)
+        rec["safe_stop"]["reason"] = stop
+        ev = C.evaluate_record(rec, draw_seed=t.get("draw_seed"), expected_moves=t.get("sequence"), trace=None)
+        got[stop] = (ev["pass"], C.first_failing_criterion(ev["failures"]), C.failure_reason(ev["failures"]))
+    assert got == {stop: (False, "5.1 ops-recorded", want) for stop, want in G6_STOP_CASES}, got
diff --git a/tests/test_verify_g4.py b/tests/test_verify_g4.py
index 05fc8c7..2edfe39 100644
--- a/tests/test_verify_g4.py
+++ b/tests/test_verify_g4.py
@@ -506,3 +506,45 @@ def test_stopped_clean_tour_reason_p202(g4):
     G = g4.Fails()
     G.add("5.4 safe-stop", "x")
     assert g4.stopped_tour_reason("clean", G, {"safe_stop": {"reason": "new rule"}}) is None   # unregistered: as before
+
+
+def test_stopped_clean_tour_reason_part_d(g4):
+    """Part D (P-204 (3), docs/G4_REASON_MAPPING_PROPOSAL.md RM-5), the same rule as criteria.reason_detail: a jam stop
+    names EXCESS_FORCE even when other failures remain (unless a 5.1 failure other than the stop's own remains); an
+    unregistered stop keeps the first failing criterion's reason (OTHER) even when other failures remain."""
+    def fails(stop_extra):
+        F = g4.Fails()
+        F.add("5.1 ops-recorded", "SAFE_STOP {...} in a clean tour (no fault rule allows it)")
+        for c in stop_extra:
+            F.add(c, "x")
+        for c in ("5.4 ops-completed", "5.4 safe-stop", "5.4 final-state"):
+            F.add(c, "x")
+        return F
+    for stop in ("jam_stop", "jam_stop+R2"):
+        for extra in (["5.3 A7d-drop"], ["5.2 core-rot", "5.3 contacts"], ["5.2 guard"]):
+            st = g4.stopped_tour_reason("clean", fails(extra), {"safe_stop": {"reason": stop}})
+            assert st[:2] == (None, "EXCESS_FORCE") and "jam_stop" in st[2], (stop, extra, st)
+        st = g4.stopped_tour_reason("clean", fails(["5.1 numerical", "5.2 guard"]), {"safe_stop": {"reason": stop}})
+        assert st[:2] == ("5.1 numerical", "SIM_NUMERICAL_ERROR"), st
+    for extra in (["5.3 A7d-drop"], ["5.2 guard", "5.3 contacts"]):
+        assert g4.stopped_tour_reason("clean", fails(extra), {"safe_stop": {"reason": "something new"}}) is None
+    assert g4.stopped_tour_reason("clean", fails(["5.3 A7d-drop"]), {"safe_stop": {"reason": "R2"}})[:2] == (
+        "5.3 A7d-drop", "HANDOFF_FAILURE")                                       # other registered rules: part A
+
+
+@need_d10
+def test_part_d_g6_stop_rule_cases_on_d10_s28148(g4):
+    """G6's ten stop-rule cases (experiments/D49_g6_offline/test_d49_reasons.py test_stop_rule_labels, g6-offline-tools
+    7fdc198): D10 s28148 with its safe_stop.reason replaced; G6's primary reason per case (g6_reasons.py M6a-M6f, M6z)."""
+    cases = (("A7d: drop suspected", "HANDOFF_FAILURE"), ("A2/I1 failed", "HANDOFF_FAILURE"),
+             ("A2/I1 failed (A separated)", "HANDOFF_FAILURE"), ("A2/I1 failed (A empty)", "HANDOFF_FAILURE"),
+             ("carry loss suspected", "HANDOFF_FAILURE"), ("carry/transit start discontinuity", "HANDOFF_FAILURE"),
+             ("jam_stop", "EXCESS_FORCE"), ("jam_stop+R2", "EXCESS_FORCE"), ("R2", "HANDOFF_FAILURE"),
+             ("something new", "OTHER"))
+    got = {}
+    for stop, _want in cases:
+        rec = _rec("s28148")
+        rec["safe_stop"]["reason"] = stop
+        j = g4.judge_record(rec, _trial("s28148"), "smoke")
+        got[stop] = (j["pass"], j["first"], j["reason"])
+    assert got == {stop: (False, "5.1 ops-recorded", want) for stop, want in cases}, got
diff --git a/tools/verify_g4.py b/tools/verify_g4.py
index ad02966..ea18f60 100644
--- a/tools/verify_g4.py
+++ b/tools/verify_g4.py
@@ -177,6 +177,9 @@ STOP_REASON_ROWS = (
     (r"carry loss suspected", "HANDOFF_FAILURE"), (r"carry/transit start discontinuity", "HANDOFF_FAILURE"),
     (r"jam_stop", "EXCESS_FORCE"), (r"R2", "HANDOFF_FAILURE"),
 )
+# Part D (P-204 (3), RM-5): these stop rules give the reason even when other ids remain, unless the first remaining id is
+# a 5.1 id; an unregistered stop rule always keeps the first failing id's reason (OTHER for the stop's own 5.1 id).
+STOP_RULES_NAMED_FIRST = ("jam_stop",)
 
 _CL = None
 
@@ -1078,16 +1081,16 @@ def stopped_tour_reason(kind, F, rec) -> tuple[str | None, str | None, str] | No
     ss = rec.get("safe_stop") if isinstance(rec, dict) else None
     if kind != "clean" or not F or not isinstance(ss, dict) or not isinstance(ss.get("reason"), str):
         return None
+    head = ss["reason"].split("+")[0]
+    row = next(((rx, reason) for rx, reason in STOP_REASON_ROWS if re.fullmatch(rx, head)), None)
+    if row is None:                     # unregistered stop rule: the first failing id, even if others fail (part D)
+        return None
     rest = sorted({c for c, msg in F if c not in STOP_CONSEQUENCE_IDS
                    and not (c == "5.1 ops-recorded" and str(msg).startswith("SAFE_STOP "))}, key=lambda c: _RANK[c])
-    if rest:
+    if rest and not (head in STOP_RULES_NAMED_FIRST and not rest[0].startswith("5.1 ")):
         first, reason = failure_reason(rest)
         return first, reason, "first failing criterion after the stop's consequences"
-    head = ss["reason"].split("+")[0]
-    for rx, reason in STOP_REASON_ROWS:
-        if re.fullmatch(rx, head):
-            return None, reason, f"stop rule {head!r}"
-    return None
+    return None, row[1], f"stop rule {head!r}"
 
 
 def judge_record(rec, trial: dict | None = None, mode: str = "smoke", trace_loader=None) -> dict:
````
