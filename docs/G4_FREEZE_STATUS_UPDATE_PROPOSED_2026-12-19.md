# Proposed update text for `docs/G4_FREEZE_STATUS_2026-12-11.md` (2026-12-19)

**Status: `PROPOSAL`. Nothing is decided here.** This file proposes text only. The status sheet itself, the decision
log and the brief were not edited.

How this was made:
- Branch `g4-postpilot-prep`, from `main` `da155ab`, while PR2 was running.
- Static reading and read-only git only. No PR2 result, `pilot_r2/run/` or `pilot_r2/logs/` was read.
- Source: the audit `docs/G4_STATUS_DOCS_AUDIT_2026-12-19.md` (section 1). Its rows were re-checked where noted.

Labels follow `CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## How to use it (user's choice, as in the audit)

- **Option 1 (full update):** paste the block in section A at the top of the sheet, above "Update 2026-12-12 evening",
  after PR2 is closed.
  - Fill every `⟦FILL: …⟧` from the D36 PR2 report and the post-PR2 brief
    (`docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md`).
  - Delete the PASS / FAIL / INCOMPLETE variants that do not apply.
  - The older updates stay as written, as earlier updates did.
- **Option 2 (one line):** paste the line in section B at the top instead.
  - It marks the sheet superseded and adds no third copy of the status.
  - `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md` exists only on `g4-freeze-prep` (`FACT`, `git ls-tree`). It reaches
    `main` with that branch's merge (merge plan step 3), so the line names it only after that merge.

Either way, the change is a documentation change: the sheet is in no `FROZEN_PATHS` list (`FACT`, the merge plan's
frozen-path scan).

Re-checked here (`FACT`, 2026-12-19, read-only git):
- `run.FROZEN_PATHS` has 82 entries on `main` (ast parse).
- `FROZEN = False` is at `experiments/E9_scored_g4/run.py:110`.
- The 7 frozen files changed by `g4-freeze-prep` against `2276c24` are listed in `POST_PR2_MERGE_PLAN.md` §3 (the
  same seven by `git diff --name-only`).
- The PR2 launch commit `2276c24` is taken from the merge plan and the brief template. **Confirm it from
  `pilot_r2/logs/HEAD_at_launch.txt` after PR2 ends.** This review did not read that file.

---

## A. Block to paste (Option 1)

```markdown
## Update 2026-12-⟦FILL: day⟧ (after the round-2 pilot PR2)

Written against `main` `⟦FILL: commit⟧` by static reading and read-only git. The older updates and the original sheet
below are kept as written; in them "the pilot" is the D10 pilot (round 1). Labels as `CLAUDE.md`.

- **Decisions since the last update (`FACT`, `docs/DECISION_LOG.md`):**
  - P-194: memory fixes F1/F2 (bit-identical 29899 regression `04365de`).
  - P-195: carry fixes P1/P2/P4, with a 0.2 rad continuity tolerance and start guard, carry speed caps, and the
    carry-loss rule.
  - P-196: round-2 pilot design, with seeds 28151-28199 audited fresh, 10 tours, and an E_z top-up rule.
  - P-197: D42 fields required in scored records; D42 stops stay in category OTHER.
  - P-198: A7d change C2c (re-check on a reversed or rising window, S = 2.5 N/s, fail-safe 0.6 s).
  - P-199:
    - (1) every round-2 tour that runs counts;
    - (2) no third pilot round, and after a pass only scoring, report and documentation changes, since any change
      under the frozen controller paths voids PR2 as the pilot of record;
    - (3) the D-3 fault smoke tours run after PR2, on the code to be frozen.
  - P-200:
    - (1) PR2 pass rule: every tour passes, run state COMPLETE, kill-and-resume and D8 not FAIL / NOT_CHECKABLE;
    - (2) scored `min_free_mem_gb` = max(2.0, 1.5 P), rounded up to 0.5 GB, with P from the PR2 peak RSS;
    - (3) selfcheck record = the lowest-seed PR2 trial with a ledger line;
    - (4) `g4-pr2-report` merges after PR2, with its tests added to `EXTRA_REST`.
- **Code path to PR2 (`FACT`):**
  - `g4-carry-fixes` merged (`30c7a7c`), then `g4-prereview-fixes` merged into `main` (`6b520cf`; D36 tests
    `aea37cc`).
  - PR2 inputs `420fdef`; PR2 launched from the main tree at `2276c24` (`⟦FILL: launch UTC from
    pilot_r2/logs/HEAD_at_launch.txt⟧`).
  - The zero-diff base is `2276c24` (P-193 (d), P-196).
- **PR2 result (`⟦FILL⟧` from `experiments/D36_pilot_report/results/⟦FILL: name⟧.md`):** ⟦FILL: n⟧ tours run
  (28151-28160; 28161/28162 not added under the P-196 E_z rule, `pilot_r2/README.md`), run state ⟦FILL: COMPLETE / …⟧, ⟦FILL: k⟧ of ⟦FILL: n⟧ passed;
  kill-and-resume ⟦FILL⟧; D8 ⟦FILL⟧; peak RSS ⟦FILL⟧ MB; wall ⟦FILL⟧ h.
  - *PASS variant:* PR2 is the pilot of record (P-199 (2)). The next steps follow
    `experiments/E9_scored_g4/POST_PR2_MERGE_PLAN.md` §7 and the post-PR2 brief.
  - *FAIL variant:* no third round (P-199 (2)). Root-cause analysis follows, then a scope decision by the user. The
    critical-path rows below after step 1 are suspended.
  - *INCOMPLETE variant:* closure per P-188 O-2 (manual resume through `run_logged`, only while no frozen path differs
    from `2276c24`), or abandonment. The user decides.
- **Open decisions of the 2026-12-12 update, now settled (`FACT`):**
  1. A7d latency vs false alarms: decided by P-198 (C2c). What remains is the watch rule, O-1 (open).
  2. Next pilot's seed range and size: decided by P-196. 21 E_z releases, so no top-up (`pilot_r2/README.md`).
  3. Re-derive `min_free_mem_gb`: decided by P-200 (2). The value is
     ⟦FILL: D36 `c_resources.memory_rule_candidates_gb.a`⟧ GB. If it is above 2.0, `scored_list.SKELETON_CONFIG`
     changes; that is a scoring change, recorded in a DECISION_LOG row.
     - Machine-day cap accounting: **still open** (O-5).
     - What follows a failed round 2: decided by P-199 (2).
     - Selfcheck record: decided by P-200 (3), passed through `G4_SELFCHECK_RESULTS` / `G4_SELFCHECK_KEY` with no
       frozen-file change.
- **Critical path (§2), refreshed (`FACT` unless marked):**
  1. Pre-freeze pilot: D10 negative (P-193); PR2 is the pilot of record (P-196), result above.
  2. D36 report: D10 done (`e522e44`); PR2 ⟦FILL: report name, commit⟧ (`g4-pr2-report` merged after PR2,
     P-200 (4)).
  3. Tier-1 answers: P-186. The #3 a memory wait is on `main` (via `6b520cf`).
  4. Rank-8 carry: decided G-1 c (P-188; 10 mm carry-only stand gate, merged).
  5. Tier 2, N-R3, G-3, D38: decided P-187; G-4 a decided P-188.
  6. Code following the answers: on `main` (`6b520cf`, `aea37cc`). Freeze-prep fixes D-4/D-6/D-7 are on
     `g4-freeze-prep`; they change 7 frozen files, all scoring or documentation (merge plan §3), and merge after
     PR2 is closed.
  7. Scored list compile: pending (runbook step 10). Open: O-4 continuity gate, and the allowed-set tag
     `k8-x568-sg10` vs `k8-x568` (`INFERENCE`).
  8. Revision 3: candidate on `g4-freeze-prep` (`11eb92d`); PILOT values from PR2 through `fill_rev3_pilot.py`.
  9. `FROZEN_PATHS`: 82 entries, including `verdict.py`, `selfcheck.py`, their tests, `plan_provenance.py` (P-192)
     and the D42 files (P-195); `FROZEN = False` (`run.py:110`).
  10. Review rounds: review 1 done (P-192); further rounds pending on revision 3.
  11. Scored seeds: decided P-187 #12 a (clean 33000-33019, faults 33500-33509, re-runs 33000/33001).
  12. Freeze commit: pending. "0 skipped" covers env-gated tests (P-188 D-5 a), four processes (T-split), and the
      D36 + PR2 tests (P-190, P-200 (4)).
  13. Selfcheck real-simulation run: on the PR2 record (P-200 (3)).
  14. Scored launch: pending; log through `run_logged` (`g4-launcher-fix`).
  - D-3 fault smoke tours (P-188 D-3 a, P-199 (3)): prepared in `fault_smoke_d3/`. The launcher checks frozen paths
    against `2276c24`; option A (all 82) or B (controller paths, plus a listed set of scoring paths allowed to differ;
    `g4-launcher-fix` `bdb4ebc`) is the user's decision. Option B is needed if D-3 runs after `g4-freeze-prep` is
    merged.
  - D45 stage 0 (P-198 deferral): readiness review `experiments/D45_drop_injection/STAGE0_READINESS.md`
    (`g4-d45-inject` `d086e72`). It needs the user's approval of DESIGN §9 items 1, 2, 6 and 7, about 6 h quiet /
    14 h loaded.
- **Risks (§5), refreshed:**
  - Shared WSL memory: a per-tour wait is coded (P-186 (3)); the scored threshold comes from PR2 (P-200 (2)).
  - Pilot resume integrity: still true for PR2 until it is closed. Hence `g4-freeze-prep` merges only after the D36
    state is COMPLETE (merge plan §3).
  - Start cap: a 6 h memory wait without recovery still interrupts and uses a start (`run.py` docstring).
  - **New: launcher pipe hang.** On 2026-12-19, PR2 start 1 hung 2 h 20 min in `tee` after `os._exit(3)`, held open by
    an orphaned spawn worker and the resource_tracker. Fixed by `tools/run_logged.sh` (`g4-launcher-fix`); not merged
    while PR2 runs.
  - Claude Code memory reaper: unchanged (foreground launches, P-186 (5)).
- **Still open (no decision row; `FACT`):**
  - O-1: A7d watch V0 vs C2c.
  - O-2: release-end fail-safe.
  - O-3: scored `A7d_c2c` requirement.
  - O-4: independent continuity gate.
  - O-5: compute-cap accounting.
  - O-8: D-3 details.
  - O-9: scope of P-199 (2) for runner and tool code.
  - Self-review F1-F3.
  - D45 stage-0 approval.
  - The D-3 launcher's frozen-path option (A or B).
  - All of these are listed in `docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md` Part B.
- **Not changed:** the scored block 33000-33999 and its sub-blocks; N = 20 clean + 10 fault tours; the criteria and
  the pass rule. No scored run exists.
```

## B. One-line alternative (Option 2)

```markdown
> **Superseded (2026-12-⟦FILL: day⟧):** the status in this sheet stops at 2026-12-12. For the state after the round-2
> pilot see `docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md` (filled as `⟦FILL: brief file⟧`) and
> `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md`; decisions P-194..P-200 are in `docs/DECISION_LOG.md`.
```

## C. Notes on the audit rows not carried into the block

- Audit §1.1 "(new) review 1 NR1/NR2": no change. It is already in the 2026-12-12 list.
- Audit §1.3 §3 #1-#6 and G-5: no change.
- Audit §2 (the brief `G4_OPEN_DECISIONS_2026-12-12.md`) is a separate document. This file proposes text for the
  sheet only, as the backlog item asks. The same two options apply to the brief, using the audit's section 2 rows.
- §4 machine-time table: replace the D10 estimate with recorded values only once PR2's wall time is known. The block
  carries it as `⟦FILL⟧`.
