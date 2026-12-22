# G4 round 3: what you are confirming (confirmation sheet, `PROPOSAL`, NOT IN FORCE, 2026-12-20)

> **Status note (2026-12-22, docs-status-sync):** confirmed by the user on 2026-12-20 and recorded as P-209 to P-212 (`cf6f6ad`); "nothing here is recorded" below describes the sheet before that. Kept as written.

Branch `g4-round3-confirm`: `g4-round3-kit` `5a1b888`, plus `g4-pr2-rca` `d028661` merged at `4978f1e` (no conflicts),
plus the kit fix for B01 v2 `33ba0dc`. Nothing here is recorded. `docs/DECISION_LOG.md`, the master specification,
`VALIDATION_PLAN.md`, frozen files, G6 files and `pilot_r2/` were not edited. No MuJoCo simulation, compile, replay or
rendering was run for this sheet. Labels: `FACT` (source given), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

Sources. Decision-log line numbers are for `main` `8a6273c` (`docs/DECISION_LOG.md`). This branch's copy predates P-204.
- Proposal revision 2: `docs/G4_ROUND3_PROPOSAL_DRAFT.md` (`d028661`).
- Independent review: `experiments/D56_g4_round3/REVIEW_ROUND3_INDEPENDENT.md` (`4b0270a`).
- Kit, at `5a1b888` unless marked: `experiments/E9_scored_g4/pilot_r3/README.md` ("kit README") and
  `PRELAUNCH_CHANGES.md` ("kit list").

---

## Page 1: in plain words

**What round 3 is.** The second pre-freeze pilot (PR2) failed: 7 of 10 tours passed, and the rule needed 10 of 10
(P-207, `DECISION_LOG.md:286`). Round 3 reruns the pilot with three things unchanged: PR2's controller, the same plan
compiler and the same pass rule (10 of 10). One thing changes. Gripper B always takes the cube at the shallow,
one-layer depth: "c1", 14 mm, instead of 25 mm "straddle". The pilot runs 10 tours on fresh seeds 28163-28172. You
approved this in principle in P-208 (`DECISION_LOG.md:287`). The code change is small, and only in scoring and
trial-list files (patch B01 v2, 0 controller files; proposal l. 186-238).

**What a pass would mean.** G4 could then be claimed only for one-layer receives. Every statement of a G4 pass has to
say "(c1 one-layer receives only, narrowed after PR2)" (review M2, l. 57; proposal l. 87-95). Two-layer (straddle)
receives become a documented limitation. The choice of c1 was made after PR2's results were seen, so it must be
disclosed as post hoc.

**Honest odds** (`INFERENCE`, review l. 44-55 and 126-127, proposal l. 403-425):
- PR2's c1 tours all passed (5 of 5), but that difference from straddle (2 of 5) is **not statistically significant**
  (Fisher one-sided p = 0.083). It is also mixed up with seed parity and the plan draw.
- Using only the c1 data, round 3 passes 10 of 10 with probability **about 1 in 3** (0.33-0.38).
- Round 3 passes **and** the later scored run passes 30 of 30 with probability **about 1 in 8** (0.11-0.13).
- At PR2's own pass rate (0.70), 10 of 10 has probability 0.028.
- A round-3 pass is a feasibility screen. It does not predict the scored result.

**Cost.**
- Before launch: the four P-208 (1) replays, about 5 h of machine time (proposal l. 451). Then the compile, about
  40-59 min (kit README l. 54-58). Then about 1-2 days of reviews and commits (proposal l. 452-454).
- The pilot: about 24.5 h (18-35 h) of machine time (proposal l. 455), or 20-30 h (kit README l. 85-87). One MuJoCo job
  runs at a time.
- About 4-6 calendar days to a round-3 verdict (proposal l. 456).
- If it passes, the freeze path follows: about 69-89 h, plus the D-3 smoke tours (5-8 h) and D45 stage 0
  (5.5-14 h). Then about 4-5 more days of machine time to a G4 verdict (proposal l. 469-471).

**What you are confirming.**
1. Recording the four decision-log rows in §2 (their text is final apart from the ⟦…⟧ values).
2. Your answers to the two questions in §1: the E_z top-up (recommended: no), and freeze options E4A/E7A
   (recommended: both in).
3. That the launch checklist in §3 runs in that order, starting only after the replays (P-208 (1)).

Round 3 is the last pre-freeze round. If it fails, no fourth round follows, and the next step comes back to you as a
scope decision.

---

## 1. Differences between the two sources, and the choice made for each

| # | Difference | Proposal rev 2 (`d028661`) | Kit (`5a1b888`) | Choice in this sheet and reason |
|---|---|---|---|---|
| D1 | Experiment label | `R3` (rows, l. 510-582) | `PR3` (kit README l. 11-12; kit list A4 l. 18) | **`PR3`.** `R3` is already a D41 replay preset (`experiments/D41_rca_replay/replay.py:77`, s28149). The kit's code hard-codes `PR3`: `make_trials.py` `EXP`, the `run_pilot.sh` list check, `post_pr3.sh`, the 03R key `PR3/s<N>`. The kit's dry run shows `apply_freeze_patches.sh` refusing an `R3/s…` key (kit README l. 134). In prose, "round 3" stays as written. |
| D2 | E_z top-up | none (l. 369-373, row draft 4 (2)). Revision 1 had one: 28173-28174 (`8838b3e` l. 236-237) | none, with the choice left to the user (kit list A3 l. 17) | **Question Q1 below.** Both sources now recommend no top-up. |
| D3 | Number and shape of rows | 4 rows, one per amended row (l. 500-582) | 6 rows: P-NEW-R, -B, -S, -P, -O (order), -F (forking paths) (kit list l. 15-20) | **4 rows** (§2). Revision 2 is the reviewed text that answers M1-M3, and the kit list says the proposal lane owns the final text (kit list l. 7-9). The kit's order row goes into row 4 (6) and its forking-paths row into row 3 (d). The mapping is at the end of §2. |
| D4 | Patch B01 version | v2, SHA-256 `db30462e8e79514841e719493b0db8f6246d9c73ccc273cac189a27fd1ec241a` (l. 205-234, 572) | v1 applied with two excludes (kit README l. 41-44; kit list C1 l. 42) | **v2, applied with the kit's two excludes.** `FACT` (2026-12-20, this branch): v2 without excludes is refused, because `pilot_r3/make_trials.py` already exists. With the excludes it applies, and 647 tests pass, 0 fail (§3 step 5). v1 breaks 14 tests in `tests/test_g4_verdict.py` and one D-3 test (proposal l. 207-221). |
| D5 | Trial-list guard | v2 builder: only 28163-28172, the whole block unless `--partial` (l. 230-232) | kit builder: only 28163-28172, but subsets allowed; the launcher did not check for exactly 10 seeds | **The kit builder now has v2's whole-block rule, and `run_pilot.sh` requires exactly 28163-28172** (`33ba0dc`, tests in `pilot_r3/test_kit.py`). The kit's builder stays the one used, as the v2 excludes require. |
| D6 | Selfcheck key and patch 03 | patch 03 regenerated; `apply_freeze_patches.sh` must accept an R3 key (l. 486-489) | `03R_selfcheck_defaults_ledger.patch` replaces 03; `R3_apply_freeze_patches.patch` accepts `PR3/s<N>` (`patches/APPLY_ORDER_R3.md` l. 11-13) | **The kit's 03R and apply-script patch.** They exist, have tests (`tools/test_freeze_patch_03r.py`) and passed the dry run (kit README l. 130-135). They still need an independent review before the freeze. |
| D7 | Patch 01 and the PREREG hold text | regenerate 01; rewrite the PREREG text **after** the series, in the freeze commit (l. 485, 488) | regenerate 01, in either order (kit list B9 l. 35) | **The proposal's ordering rule** (review M4 (c)). The regenerated 01 then does not depend on the new text. The kit list's B1-B8 wording becomes the content of that rewrite. |
| D8 | Merges before launch | not stated | `g4-launcher-fix`, `g4-pr2-report`, the P-200 (4) `EXTRA_REST` commit, `g7-repro-guide`, then the kit, merged into `main` before compile, because the runner refuses a frozen path that changed after the launch commit (kit README l. 32-40) | **Added to row 4 (3).** The kit now comes in as `g4-round3-confirm`, which contains the kit and `g4-pr2-rca`. P-200 (4)'s condition (PR2 ended) is met (P-207). |
| D9 | A FAIL of the kill-and-resume check or of D8 | "kill-and-resume check, D8 PASS" | "a FAIL fails PR3" (kit list A4) | **As P-200 (1)** (`DECISION_LOG.md:279`): a kill-and-resume FAIL, or a D8 result of FAIL or NOT_CHECKABLE, fails PR3. |
| D10 | INCOMPLETE outcome | not stated | "fails or is INCOMPLETE: RCA, then a user scope decision" (kit list A5 l. 19) | **As P-202 (1) for PR2** (`DECISION_LOG.md:281`), in row 2 (2). |
| D11 | E4A / E7A | dropped in revision 2 (it was in revision 1's item 5) | "decided with this row (P-204 (1))" (kit list A5) | **Question Q2 below.** P-204 (1) (`DECISION_LOG.md:283`) ties this decision to the scope decision after the PR2 RCA, which is this confirmation. |
| D12 | Scope phrase and seed allocation | "(c1 one-layer receives only, narrowed after PR2)". G6 uses none of 28151-28199 (l. 159-165) | "for c1 receives". No G6 statement | **The proposal's wording** (review M2; m7). |

### Questions for you

**Q1. E_z top-up: yes or no?** P-196 added up to two extra seeds when the ten plans together had fewer than 15 E_z
releases (`DECISION_LOG.md:275`). E_z releases were where D10's false A7d stops happened. `PROPOSAL`
(recommendation): **no top-up.**
- P-208 (2) fixes 10 tours on 28163-28172.
- The forking-paths text fixes the pilot's size before compile.
- The v2 seed guard refuses 28173 and above.
- The E_z count of the ten plans (`plan_check.json` `e_z_a_to_b`, `pilot_r2/check_plans.py:133`) is reported before
  any tour runs, as a disclosure, not a trigger.

"Yes" would cost a B01 v3 (`R3_SEEDS` and its test), a change to the kit's builder, `compile_plans.sh` and the
launcher, a counting rule as in P-199 (1), and a re-review (proposal l. 372-373; kit list A3).

**Q2. Do freeze options E4A and E7A join the freeze set?**
- E4A: the scored compile uses the allowed-set tag `k8-x568-sg10`.
- E7A: the scored run starts only through the launcher, with `G4_FREEZE_COMMIT` as an input (runbook step 14).
- Source: `docs/G4_FREEZE_EDITS_PROPOSAL.md` l. 49, 52, 145, 174, branch `g4-postpilot-prep`. That proposal
  recommends A for both.

`PROPOSAL` (recommendation): **yes, both.**
- Neither depends on the hold.
- E4A makes the scored compile use the same tag as the PR3 compile (`pilot_r3/compile_plans.sh`: `--allowed-tag
  k8-x568-sg10`, kit README l. 47).
- E7A keeps the zero-diff base tied to the freeze commit.
- Both applied cleanly on `g4-launcher-fix` `2a7e8ae` (that proposal l. 277).

If you say no, the runbook keeps E4B/E78B, and row 4 (6) says so.

(The label, D1, is not asked: `PR3` is chosen for the technical reason given. Tell the coordinator if you want `R3`
instead; that would need code changes in the kit.)

---

## 2. Final decision-log rows (exact text to record; `PROPOSAL`)

These are new rows. No existing row is edited, and each amended row keeps its text. `P-NEW1`..`P-NEW4` stand for the
next free numbers. ⟦…⟧ marks a value to fill when recording. The text is proposal revision 2's row drafts
(l. 510-582) with this sheet's choices D1-D12 applied. Changes from revision 2 are listed after the rows. The rows are
recorded together, after the replays (P-208 (1)) and your confirmation.

**Row 1: round cap (amends P-193 (e)).**

> | P-NEW1 | **G4: pre-freeze pilot round cap raised from 2 to 3 (amends P-193 (e); UNSCORED; draft not in force)**
> (user, ⟦date⟧: "⟦words⟧", confirming P-208 (2) after the independent review of the round-3 proposal
> (`experiments/D56_g4_round3/REVIEW_ROUND3_INDEPENDENT.md` `4b0270a`, SOUND WITH CHANGES), its revision 2
> (`d028661`), the confirmation sheet `docs/G4_ROUND3_CONFIRMATION_SHEET.md` ⟦commit⟧ and the P-208 (1) replays
> ⟦result reference⟧). P-193 (e) ("a limit on fix-and-re-pilot rounds before the freeze: 2 rounds") is amended to
> **3 rounds**. Round 3 (experiment label **PR3**; folder `experiments/E9_scored_g4/pilot_r3/`; "R3" is not used as a
> label because it names a D41 replay preset) is the last: if it fails, no fourth round follows, and the next step
> returns to the user as a scope decision. Every pilot, passing or failing, is still reported. PR2 (P-207) and D10
> (P-193 (a)) stay recorded negative results. They are not re-judged, and they are not counted toward PR3: selecting
> PR2's five passing c1 tours after the fact would be post hoc. P-193 (e) keeps its text. | **APPROVED (USER DECISION ⟦date⟧)** |

**Row 2: counting, failure path and smoke-tour order for round 3 (amends P-199 (2)).**

> | P-NEW2 | **G4 round 3 (PR3): P-199's counting rule, failure path and smoke-tour order applied to PR3 (amends
> P-199 (2); UNSCORED; draft not in force)** (user, ⟦date⟧, with P-NEW1). P-199 (2)'s "no third pilot round follows
> automatically" stands as written for round 2: PR3 exists because the user approved it (P-208, P-NEW1), not
> automatically. For PR3: **(1)** every PR3 tour that runs counts for PR3's pass/fail and its PILOT values (P-199 (1)
> with "round 2" read as "round 3"); ⟦Q1 = no: there is no top-up⟧ ⟦Q1 = yes: replace with the top-up rule and its
> counting⟧; **(2)** if PR3 fails or ends INCOMPLETE (as P-202 (1) for PR2), no fourth round follows, a root-cause
> analysis is done and the next step returns to the user as a scope decision; an INCOMPLETE run's manual resume or
> abandonment is the user's choice (P-188 O-2). If PR3 passes, only scoring, report and documentation changes may
> follow without a new pilot. Any change under the frozen controller paths (the 41-entry list, P-201 (1)) voids PR3
> as the pilot of record. Patch B01 v2 (scoring and trial-list files only; 0 controller paths, D56
> `b_paths_check.py`, confirmed by the independent review) does not trigger this clause; **(3)** the D-3 fault smoke
> tours (P-188 D-3 a) run after PR3, on the code to be frozen, all c1, before D45 stage 0. The PR3 design was chosen
> after all 10 PR2 records, the D51 root-cause analysis and the interim view at 6 of 10 (P-203) had been read. Every
> PR3 report states this. P-199 keeps its text. | **APPROVED (USER DECISION ⟦date⟧)** |

**Row 3: pre-registration amendment (amends P-183 D9 and D2, P-187 #12 a, P-196 "Holds").**

> | P-NEW3 | **G4 pre-registration amended after PR2: scope narrowed to one-layer (c1) receives (amends P-183 D9 and
> D2, P-187 #12 a, P-196 "Holds"; post hoc, disclosed; UNSCORED; draft not in force)** (user, ⟦date⟧, with P-NEW1).
> **(a) Rule.** Every PR3 tour and every scored trial uses hold c1 (B's insertion 14 mm, `handoff.HOLDS["c1"]`).
> P-183 D9 ("both holds, balanced") becomes "c1 only". P-183 D2 becomes 20 clean scored tours, all c1. P-187 #12 a's
> hold-by-parity rule becomes "c1 for every seed". The sub-blocks 33000-33019 / 33500-33509, the fault order TF1..TF5,
> the re-run seeds 33000/33001 and n = 2 per fault (P-187 #11 a) are unchanged, all c1. The controller code and the
> G4 gate text are unchanged. **(b) Scope phrase.** Every statement of a G4 pass carries "(c1 one-layer receives only,
> narrowed after PR2)": the VALIDATION_PLAN sign-off line, the decision-log row that records the pass, README and
> status files, and the scored report's title and summary. Two-layer (straddle) receives are not covered; the D10,
> PR2 and D51 evidence is cited. **(c) Evidence stated with the amendment.** PR2 c1 passed 5/5 tours with 0/141
> operations failing; straddle passed 2/5. The hold difference is not significant (Fisher exact one-sided
> p = 0.083, two-sided 0.167, tour level). The hold is confounded with seed parity and the plan draw.
> `INFERENCE` (uniform prior, c1 data only): P(PR3 10/10) ≈ 0.33-0.38; P(PR3 10/10 and scored 30/30) ≈ 0.11-0.13.
> **(d) Forking paths.** "The c1 restriction was selected after inspecting PR2 by hold, turn type, edge and pre-turn
> offset; the PR2 hold difference was not significant (Fisher one-sided p = 0.083). A pre-data preference for C1
> existed (P-168 D-2, 2026-12-02: 'prefer C1 if margins are similar'). PR3 tests the hypothesis 'with c1 receives the
> PR2 controller passes every tour' on fresh seeds; PR2's c1 tours are not pooled with PR3. The pass rule, seeds, size
> and ⟦Q1 = no: the absence of a top-up⟧ ⟦Q1 = yes: the top-up rule⟧ are fixed before compile. No PR3 or scored tour
> is excluded, re-classified or re-judged by turn type, edge, hold, offset or any other subset after its record
> exists; any further scope restriction requires a new round, which P-NEW1 forbids." **(e) Text.**
> `PREREG_REV3_CANDIDATE.md` is rewritten to this rule in the freeze commit, after the freeze patch series has been
> applied (ordering rule, review M4 (c)): §3.2 holds, §3.4 sub-blocks and the pilot-of-record bullet, §0 pointers and
> `⟦PILOT:…⟧` placeholders (to PR3 and `pr3_pilot_final`), §4 table, §10 items 7b and 16, and Appendix Z items 23-27
> (content as `experiments/E9_scored_g4/pilot_r3/PRELAUNCH_CHANGES.md` B1-B8). Until then the contradiction between
> the PREREG hold text and `scored_list.py` is disclosed in every PR3 report. Freeze patch 01 is regenerated so that
> its item 17 no longer says the straddle fault path went untested. P-183, P-187 and P-196 keep their text. | **APPROVED (USER DECISION ⟦date⟧)** |

**Row 4: PR3 design fixed before compile (amends P-193 (b) for PR2's seeds; replaces P-200 (3)'s key; P-201 (3) and
P-202 (1) order read for PR3; P-204 (1) decided).**

> | P-NEW4 | **G4 round 3 (PR3) design fixed before compile (UNSCORED; draft not in force)** (user, ⟦date⟧, with
> P-NEW1). **(1) Seeds.** PR3 = 28163-28172, draws 528163-528172 (P-208 (2)), re-audited before compile by the
> `pilot_r2/README.md` "Seed audit" method ⟦audit commit⟧. PR2's 28151-28162 / 528151-528162 become development data
> (as P-193 (b)). 28173-28199 / 528173-528199 are an unassigned G4 reserve, and any use needs its own row. G6 uses
> none of 28151-28199 (G6 draft v1 §3.4; G6's block is its own G-7 decision). **(2) Pilot.** 10 tours, all c1, label
> PR3, smoke mode, unscored. Pass rule: as P-200 (1): every tour that runs passes the G4 criteria with zero tolerance
> and the run state is COMPLETE; a kill-and-resume check FAIL, or a D8 result of FAIL or NOT_CHECKABLE, fails PR3; a
> carry RCA trigger is a finding, not a failure. The deliberate stop after the first record and one resume are
> repeated. ⟦Q1 = no: No E_z top-up; the E_z release count of the 10 plans (`plan_check.json`) is reported from plan
> content before any tour runs.⟧ **(3) Code and merges, all committed to `main` before compile, because the runner
> refuses a frozen path that changed after the launch commit:** `g4-launcher-fix`, `g4-pr2-report` (P-200 (4) is met:
> PR2 has ended), the P-200 (4) `EXTRA_REST` commit, `g7-repro-guide`, `g4-round3-confirm` (the PR3 kit with
> `g4-pr2-rca`); then `experiments/D56_g4_round3/patches/B01_c1_only_scoring_v2.patch` (SHA-256
> `db30462e8e79514841e719493b0db8f6246d9c73ccc273cac189a27fd1ec241a`), applied with
> `--exclude=experiments/E9_scored_g4/pilot_r3/make_trials.py --exclude=tests/test_g4_pilot_r3_trials.py` (the kit's
> builder supersedes B01's), committed as ⟦commit⟧: `scored_list.py` and `criteria.py` c1-only (the `per_hold` report
> over `SCORED_HOLDS`, other holds shown), `tests/test_g4_verdict.py` fixtures and the D-3 parity test updated. 0
> controller paths. **(4) Trial list.** `experiments/E9_scored_g4/pilot_r3/trials.json` from the kit's
> `pilot_r3/make_trials.py --seeds 28163-28172` (only that whole block is accepted), committed with the 10 plans,
> `plan_check.json` and the compile summary in one commit before launch, and reviewed. **(5) Records and
> thresholds.** Scored `min_free_mem_gb` re-derived by P-186 (2) from max(PR2, PR3) peak RSS. Selfcheck record = the
> lowest-seed PR3 trial with a ledger line, key `PR3/s<N>` (replaces P-200 (3)'s PR2 key). Zero-diff baseline
> (P-193 (d)) = the PR3 launch commit (`pilot_r3/logs/HEAD_at_launch.txt`). D36 report name `pr3_pilot_final`; the
> verdict is read with `tools/post_pr3.sh` and accepted or corrected by the user (as P-202 (1)). **(6) Freeze path.**
> Patch 03 is superseded by `03R_selfcheck_defaults_ledger.patch`; `R3_apply_freeze_patches.patch` lets
> `tools/apply_freeze_patches.sh` accept `PR3/s<N>`; patch 01 is regenerated; SHA-256 values are re-recorded in
> `APPLY_ORDER.md` and `SERIES_REAL`; all are independently reviewed before the freeze (review M4). Freeze options
> ⟦Q2 = yes: E4A and E7A join the freeze set⟧ ⟦Q2 = no: E4B and E78B are kept⟧ (P-204 (1)). If PR3 passes, the
> P-201 (3) order applies with "PR2" read as "PR3": merge 2, the freeze, the D-3 smoke tours (`run_smoke.sh`
> re-pointed to `pilot_r3`) before D45 stage 0. **(7) Exposure note.** P-207's "tour-ending failures 1/255
> operations" is D36's count without the 10 t0 operations; with them it is 1/265 (T10 addendum §4). Both figures
> stand, and PR3 reports name the exposure they use. | **APPROVED (USER DECISION ⟦date⟧)** |

**Changes from revision 2's drafts** (all from D1-D12):
- `R3` is replaced by `PR3` throughout (D1).
- Row 1 cites this sheet.
- Row 2 adds INCOMPLETE (D10) and "before D45 stage 0" (P-201 (3)).
- Row 3 (e) lists the PREREG sections from kit list B1-B8 (D7).
- Row 4:
  - (2) uses P-200 (1)'s failing checks (D9);
  - (3) adds the merges (D8) and the excludes (D4);
  - (4) names the kit's builder (D5);
  - (5) adds the key format and the report name;
  - (6) adds 03R and the apply-script patch (D6) and Q2 (D11).
- The Q1 placeholders keep the top-up choice visible in rows 2, 3 and 4.

**Mapping to the kit's six rows:**

| Kit row | Where it now sits |
|---|---|
| P-NEW-R | rows 1 and 2 |
| P-NEW-B | row 3 (a)-(c) |
| P-NEW-S | row 4 (1) |
| P-NEW-P | row 4 (2), (5) |
| P-NEW-O | row 4 (6) and row 2 (2) |
| P-NEW-F | row 3 (d) |

Kit row A7 (the G6 hold rule) is not a G4 row. It stays with the G6 lane (proposal l. 183-184).

---

## 3. Ordered launch checklist

Who does each step:
- **U**: the user.
- **C**: the coordinator session (assistant) on `main`.
- **R**: an independent review agent.

Machine time is for one MuJoCo job at a time (P-201 (3)).

| # | Step | Who | Machine time | Basis |
|---|---|---|---|---|
| 1 | Run the replays X6, X4, Q4/s28157 and C5b (`tools/after_pilot_queue.sh --review-order`), then read them. Prepared, NOT RUN as of `a722b09`. | C (U approves the start) | about 5 h + 0.5 day analysis | P-208 (1); proposal l. 451 |
| 2 | Independent review of this sheet, and of the kit fix `33ba0dc`, until ACCEPTABLE | R | none | proposal l. 452 |
| 3 | Answer Q1 and Q2; confirm; record rows 1-4 (with the replay reference and this sheet's commit) | U, then C records | none | P-208 "Not yet in force" |
| 4 | Merges into `main`, each with its tests: `g4-launcher-fix`, `g4-pr2-report`, P-200 (4) `EXTRA_REST` (`p200_4_extra_rest.patch` on `g4-postpilot-prep`), `g7-repro-guide`, `g4-round3-confirm`. `FACT`: each merges into `main` `8a6273c` without conflict on its own (`git merge-tree`, 2026-12-20); the kit's dry run did them in sequence (kit README l. 40). `g4-round3-confirm` changes no file under `tests/`, `experiments/E9_scored_g4/*.py`, D26 or D28 (`git diff --name-only`) | C | minutes (tests) | row 4 (3); kit README l. 32-40 |
| 5 | Apply B01 v2 with the two excludes (kit README step 3, as revised on this branch); run its tests; commit. `FACT` (throwaway WSL clone of this branch, deleted afterwards): with the excludes it applies; without them it is refused ("already exists"). After applying, `tests/test_g4_criteria.py`, `test_g4_scored_list.py`, `test_g4_verdict.py`, `test_scored_g4_runner.py`, `fault_smoke_d3/test_fault_smoke_d3.py`, `pilot_r3/test_kit.py`, `tools/test_post_pr3.py` and `tools/test_freeze_patch_03r.py` gave **647 passed, 0 failed, 0 skipped**. `INFERENCE`: re-run the same set on the merged `main` | C | minutes | row 4 (3) |
| 6 | Seed re-audit of 28163-28172 / 528163-528172, by the `pilot_r2/README.md` "Seed audit" method (l. 24-28); commit the result | C | minutes, no MuJoCo | row 4 (1); kit list C5 |
| 7 | Compile: `MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 --exec bash /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/compile_plans.sh`. It refuses if another MuJoCo job runs, if less than 4 GB is free, or if compiler paths are dirty. | C | **about 40 min; 59 min if the slow plans fall in one worker; about 2 GB** | kit README l. 45-59 |
| 8 | Plan check: `compile_plans.sh` runs `pilot_r2/check_plans.py` (G1-G5) into `pilot_r3/plan_check.json`. A plan that fails goes back to U; no draw is skipped. Report the E_z count and the wall model. | C, then U on a failure | seconds | kit README l. 60-62 |
| 9 | Trial list and runner dry run: `pilot_r3/prepare.sh` (re-runs the gate, `make_trials.py --seeds 28163-28172`, `run.py smoke --dry-run`) | C | seconds | kit README l. 63 |
| 10 | One commit with explicit paths: `trials.json`, `plan_check.json`, `compiler_commit.txt`, the 10 plans, the compile summary and log. Then review the trial list. No further commit before launch. | C, R | none | row 4 (4); kit README l. 64-65 |
| 11 | Launch, in the user's own WSL terminal, in the foreground: `MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 --exec bash /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run_pilot.sh`. Start 1 stops after the first record; start 2 resumes. The launcher refuses on any precondition above, and on a list that is not exactly 28163-28172. | **U** | **about 24.5 h (18-35 h)** | kit README l. 67-87; `run_pilot.sh:30-31` |
| 12 | In parallel with the pilot (needed only at the freeze): regenerate patch 01; independent review of 01, 03R and `R3_apply_freeze_patches.patch`; then `apply_freeze_patches.sh --check --selfcheck-key PR3/s<N>` on the real merged base, with B01 v2 committed first | C, R | none | row 4 (6); `APPLY_ORDER_R3.md` l. 18-26; proposal l. 489 |

The launcher checks B01 by its effect (`scored_list.SCORED_HOLDS == ("c1",)`, `run_pilot.sh:94-100`; `post_pr3.sh`
l. 371-378), not by its hash. So it cannot tell v1 from v2. Step 5 must commit v2, and the reviewer in step 10
confirms the committed hunks match the v2 file.

---

## 4. What happens next

`MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 --exec bash /mnt/c/dev/Rubiknetic/tools/post_pr3.sh` runs these steps:
- verify;
- report (`pr3_pilot_final`);
- re-judge (`verify_g4.py`; any disagreement stops the walk);
- reading: PASS, FAIL, INCOMPLETE or UNDECIDABLE. **STOP**: you accept or correct the verdict;
- derive: the selfcheck key and `min_free_mem_gb`;
- commit. **STOP**.

Source: kit README l. 89-114.

**On PASS** (row 4 (6), P-201 (3)):
1. Merge 2: `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif`, `g4-postpilot-prep`, then the reviewed
   `R3_apply_freeze_patches.patch`.
2. Postmerge checks: the verdict with `--run-stopped`, the freeze groups, B01 still in force, and the controller-path
   zero-diff against the PR3 launch commit.
3. The D-3 smoke tours. `run_smoke.sh` must first be re-pointed from `pilot_r2` to `pilot_r3` (kit list C3). 5-8 h.
4. D45 stage 0 (5.5-14 h) and the GIF.
5. The freeze: the regenerated 01, the series with `PR3/s<N>`, and the PREREG rewrite in the freeze commit (row 3 (e)).
6. The scored run: 30 c1 trials (20 clean, 10 fault), zero tolerance.

`INFERENCE`: given a PR3 pass, P(scored 30/30) is about 0.33-0.35 on the c1 data (proposal l. 413). Any G4 pass
statement carries the scope phrase (row 3 (b)).

**On FAIL:**
- PR3 stays a recorded negative result, with PR2 and D10.
- No fourth round (row 1).
- A root-cause analysis is done, and the next step returns to you as a scope decision (row 2 (2); `post_pr3.sh` ends at
  its `scope` STOP and refuses merge 2, kit README l. 102, 135).
- Option A's straddle work (P-208 (3)) could not become a fourth pilot without a new amendment from you. Row 1 makes
  round 3 the last.

**On INCOMPLETE:** not a pass (P-200 (1) needs COMPLETE). You choose a manual resume or abandonment (P-188 O-2). If
it is abandoned, the FAIL path applies (row 2 (2)).

**On UNDECIDABLE:** every later step is refused (kit README l. 104). It goes back to you.

---

## 5. Note for the G6 lane (not edited here)

Proposal revision 2 gives all of 28151-28199 to G4. PR3 uses 28163-28172, and 28173-28199 is a G4 reserve. G6 uses
none of the block (proposal l. 355-367). G6 draft v1 §3.4 already says "28151-28199 … Withdrawn / never used by G6"
(`PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md:215`, `g6-offline-tools` `00eafa0`).

These G6 files still offer or register 28163-28199 as available. The paths are under
`experiments/D49_g6_offline/`. Line numbers are for `g6-offline-tools` `00eafa0`; `g6-s1-tools` `4beb9ef` has the
same text, with `seed_audit.py` at l. 144/166 and `test_d49_seed_audit.py` at l. 229.

| File:line | Text |
|---|---|
| `G6_DECISION_BRIEF_DRAFT.md:118` | option (i) "unused dev seeds **28163-28199**" (§3.2) |
| `G6_PREREG_OUTLINE_DRAFT.md:279`, `:304` | registry rows "28163-28199 approved-unused" and "528163-528199 approved-unused" |
| `G6_PREREG_OUTLINE_DRAFT.md:347-348` | option (i) "unused dev seeds 28163-28199" |
| `PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md:210` | "28163-28199 only with a new explicit approval" (superseded by v1) |
| `README.md:283`, `:399` | "only unused dev seeds (28163-28199, P-196) qualify"; "a new user approval to use 28163-28199" |
| `g6_exec.py:42` | docstring: "Only unused dev seeds (28163-28199, P-196) qualify". `seed_guard = "dev"` accepts any `SEEDS_OK` seed in code, so it would accept 28163-28172 |
| `seed_audit.py:149`, `:171` | registry `Entry(28163, 28199, … "approved-unused" …)` and `Entry(528163, 528199, …)` |
| `results/seed_audit_inventory_2026-12-19.md:15`, `:47` | the same registry rows |
| `test_d49_seed_audit.py:233` | asserts that 28163-28199 is approved-unused (P-196) |

Once row 4 is recorded, the registry rows should be split into 28163-28172 "G4 PR3" and 28173-28199 "G4 reserve".

Also, D55's `bench.py:59` (`g6-scaling-bench`) forbids only 28145-28162. Adding 28163-28172 there would be a
defensive change; the bench uses seed 29899 only (proposal l. 347).
