# Documentation status sync against the decision log as of P-215 (2026-12-22)

**What this is:** a consistency pass over the tracked markdown on `main` `8d9cb28`. It checks each status statement
against `docs/DECISION_LOG.md` up to P-215. It changes no decision, record, result, signed report or frozen file.
No simulation, compile or test run was done for it: only static reading and read-only git. Line numbers are for
`main` `8d9cb28`, before this branch. Each status note this branch inserts adds 2 lines at the top of its file, so
uncommitted `file:line` citations into those files move down by 2.

**Rule used:** non-frozen, non-record files with a stale current-status statement are corrected in place. Dated
documents keep their text and get a short "Status note (2026-12-22, docs-status-sync)" line under the title. Frozen
files, freeze-patch targets, tool inputs/outputs, `pilot_r2/`, `pilot_r3/`, `docs/DECISION_LOG.md` and
`RUBIKNETIC_MASTER_SPEC.md` are listed here and not edited.

Frozen paths checked (`FROZEN_PATHS` in `experiments/E4..E9_*/run.py`): the markdown under them is the M4-M7, G2 and G4
pre-registrations (`experiments/PHASE_1_M{4,5,6,7}_PREREGISTRATION.md`, `experiments/PHASE_2_G2_PREREGISTRATION.md`,
`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`). Freeze-patch targets on `g4-freeze-r3` / `g4-postpilot-prep`
(`docs/G4_POST_PILOT_RUNBOOK.md`, `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`) are also left alone, since an
edit would stop the patches applying.

Short form used below: **G4-now** = PR2 failed 7/10 (P-207); the pre-freeze round cap went from 2 to 3 (P-209); PR3 is
the final round: 10 fresh tours, c1 only, 10 of 10 to pass (P-209 to P-212); the replays are deferred until after
PR3 (P-209).

## 1. Fixed in place (12 statements, 10 files)

| # | File:line (main) | Current text (abridged) | Corrected text (abridged) | Rests on |
|---|---|---|---|---|
| F1 | `README.md:67` | "second and last pilot round failed ... replays not run; scope decision pending" | "second pilot failed ...; third and final pre-freeze pilot (PR3 ... c1 ... 10 of 10) approved, replays deferred until after it" | P-207, P-209..P-212 |
| F2 | `docs/VALIDATION_PLAN.md:3` | "Validation protocol defined, not executed. All tests below start NOT RUN" | per-gate status: G1/G2 passed, G3 closed neutral, G4 unscored pilots with PR3 approved, G5-G7 not started; "not a sign-off" | P-95, P-144, P-166, P-168, P-193, P-207, P-209..P-212 |
| F3 | `phases/PHASE_0_RESEARCH.md:3` | "Status: NOT STARTED" | G0 CONDITIONAL PASS | P-01..P-04, gate table |
| F4 | `phases/PHASE_1_PHYSICS.md:3` | "Status: NOT STARTED" | G1 PASSED for M7 | P-95 |
| F5 | `phases/PHASE_2_ROBOT_INTEGRATION.md:3` | "Status: NOT STARTED" | G2 PASSED for M7, 128/128 | P-144 |
| F6 | `phases/PHASE_3_REINFORCEMENT_LEARNING.md:3` | "Status: NOT STARTED" | G3 CLOSED, neutral comparison | P-166 |
| F7 | `phases/PHASE_4_BIMANUAL_AUTONOMY.md:3` | "Status: NOT STARTED" | G4 AUTHORISED; D10 2/6, PR2 7/10 failed; PR3 approved; no scored run | P-168, P-193, P-207, P-209..P-212 |
| F8 | `docs/REPRODUCE.md:38-39` | "Today the only committed G4 runner records are the D10 pre-freeze pilot" | D10 and PR2 (10 smoke tours, §0.6) records; unscored pilot records only | P-207 (records `c1a0584`) |
| F9 | `docs/REPRODUCE.md:58` | renders set `MUJOCO_GL` in `docs/paper/figs/render_scene.py` | `docs/media/render_scene.py` | paper move `28386d2` |
| F10 | `docs/media/render_scene.py:1,15` (docstring) | "for docs/paper/main.tex"; run `docs/paper/figs/render_scene.py` | the paper is kept outside this repository; run `docs/media/render_scene.py` | `28386d2` |
| F11 | `docs/writeup/G1_G2_DRAFT.md:423` | broken link `../D16_free_core_m7/README.md` | `../../experiments/D16_free_core_m7/README.md` | link check (§4) |

`phases/PHASE_5..7` say NOT STARTED, which is still correct; they are unchanged.

## 2. Dated documents given a status note (22 files; text below the note unchanged)

| # | File:line (main) | Stale statement | Note says | Rests on |
|---|---|---|---|---|
| N1 | `START_HERE.md:3` | "Every phase gate starts NOT STARTED" (2026-11-12 package) | historical; gates since; where the current status lives | P-95, P-144, P-166, G4-now |
| N2 | `docs/G4_FREEZE_STATUS_2026-12-11.md:1` | "what stands between now and the scored G4 run" (D10 era) | superseded; G4-now | P-207, P-209..P-212 |
| N3 | `docs/ROADMAP_DECISION_BRIEF_2026-12-10.md:1` | "every open user decision" | many decided later | P-186+, P-207..P-215 |
| N4 | `docs/G4_OPEN_DECISIONS_2026-12-12.md:1` | "every decision still open after P-187" | settled or overtaken; G4-now | P-188+, P-209..P-212 |
| N5 | `docs/README_UPDATE_DRAFT_2026-12-20.md:27,53,85` | "second and last pre-freeze pilot"; "this was the last pilot round" | superseded; G4-now | P-209 |
| N6 | `docs/README_UPDATE_FINAL_2026-12-20.md` (its `.patch:99-101`) | "Next: this was the last pilot round ... No option is chosen yet" | overtaken by README `1489cd0`, `b1a8616`; G4-now; `docs/paper/` moved | P-209..P-212 |
| N7 | `docs/G4_ROUND3_PROPOSAL_DRAFT.md:1` | "PROPOSAL, NOT IN FORCE"; `P-NEW-*` rows | decided; P-NEW-R → P-209 (P-210), P-NEW-B → P-211, P-NEW-S/P → P-212 (1)/(2); P-NEW-A not adopted | P-209..P-212 |
| N8 | `docs/G4_ROUND3_CONFIRMATION_SHEET.md:4` | "Nothing here is recorded" | confirmed and recorded as P-209..P-212 (`cf6f6ad`) | P-209..P-212 |
| N9 | `docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md:3` | "Not a decision" (feeds the pending scope decision) | the decision was taken | P-208..P-212 |
| N10 | `docs/G7_PLAN_DRAFT.md:57`, `:50` | "G4 is in its round-2 pilot (PR2, running 2026-12-19/20)"; technical-report row cites `docs/paper/` | G4-now; P-213 artifact plan and IROS 2027; `docs/paper/` moved | P-207, P-209..P-213 |
| N11 | `docs/G7_TECH_REPORT_DRAFT.md:17`, `:45`, `:94`, `:407` | "the user's scope decision are still placeholders"; "Pending: scope decision after the PR2 FAIL"; "PR2 ... last allowed round" | out of date; G4-now | P-209..P-212 |
| N12 | `docs/G7_LICENCE_AUDIT.md:16` (and A6, A14, L3, §5.3) | audits `docs/paper/main.pdf` and its fonts as repository content | `docs/paper/` parts apply to the private copy only | `28386d2` |
| N13 | `docs/RELEASE_READINESS_2026-12-18.md:28,49,152` | `docs/paper/...` as repository content | `docs/paper/` moved | `28386d2` |
| N14 | `docs/POST_PR2_DOC_FIXES.md:3` | "must not be touched while ... PR2 runs"; L5 and `docs/paper/` paths | PR2 ended; `docs/paper/` items concern the private copy | P-207, `28386d2` |
| N15 | `experiments/E9_scored_g4/fault_smoke_d3/README.md:92`, `:113` | refuses until `pilot_r2/logs/PILOT_DONE`; "If round 2 fails, no third round follows" | D-3 after PR3, all c1, before D45 stage 0; `run_smoke.sh` to be re-pointed to `pilot_r3`; option B adopted | P-201 (1), P-210 (3), P-212 (6) |
| N16 | `experiments/D51_pr2_rca/README.md:386` | "P-193 (e) caps fix-and-re-pilot rounds at 2" (scope options open) | decision taken; option A on dev seeds; D, E not chosen | P-208, P-209..P-212 |
| N17 | `experiments/D51_pr2_rca/OPTION_DESIGNS.md:3` | options A, B, E open | variant B chosen; A in parallel; D, E not chosen | P-208 |
| N18 | `experiments/D51_pr2_rca/OPTION_TESTS_READY.md:1` | "NO OPTION CHOSEN" | variant B chosen; replays deferred | P-208, P-209 |
| N19 | `experiments/D51_pr2_rca/AFTER_PILOT_FAIL_PATH.md:124` | "P-199 (2): no third round follows automatically" (procedure pending) | done; G4-now | P-207..P-212 |
| N20 | `experiments/D36_pilot_report/PR2_RUNBOOK.md:169` | quotes "P-193 cap of 2 rounds stands" as the rule in force | done; rules amended for round 3 | P-207, P-209..P-212 |
| N21 | `experiments/D56_g4_round3/README.md:1` | "nothing applied" | B01 v2 applied on `main` `1c72db6` | P-212 (3) |
| N22 | `experiments/PHASE_6_G6_PLAN_DRAFT.md:289` | §11 item 7 "Seeds and draw offsets" and other open G6 questions | settled for draft v2.1: seed block 52000-52999, offset 700000; c1; L_s = 10 | P-205, P-215 |

## 3. Listed, not edited (owner or freeze-time action)

| # | File:line (main) | Stale statement | Correct per | Why not edited |
|---|---|---|---|---|
| L1 | `docs/DECISION_LOG.md:305` (gate table, G4 row) | "status updated 2026-12-10": P-168..P-188, pre-registration revision 2; no mention of D10, PR2, PR3 | P-193, P-207, P-209..P-212 | decision log: owner only |
| L2 | `docs/DECISION_LOG.md` (no row) | the move of the paper draft to the private repository (`28386d2`, 2026-12-20) has no row; P-202 and P-204 list it as needing the user's input, and P-213 does not mention it | – | decision log: owner only |
| L3 | `RUBIKNETIC_MASTER_SPEC.md:5` | "research and physics feasibility **not yet validated**" | G0 conditional pass, G1 passed (P-95), G2 passed (P-144) | master spec: owner only |
| L4 | `experiments/E9_scored_g4/criteria.py:136-137,1777`; `scored_list.py:87,91,98,99,108,190,310`; `tests/test_g4_criteria.py:1623,1765-1766`; `tests/test_g4_scored_list.py`; `tests/test_g4_verdict.py` | placeholder `P-NEW-B` for the c1-only amendment (`test_g4_criteria.py:1765-1766` asserts the string) | P-211 | G4 `FROZEN_PATHS`; change at the freeze with its test |
| L5 | `tools/post_pr3.sh:24,279,301,309,337`; `tools/post_pr3_lib.py:6,13,252` | placeholders `P-NEW-R`, `P-NEW-P` | P-209/P-210, P-212 (2)/(5) | PR3 read path; code, not docs |
| L6 | `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md:261,435-437,1544` | "round 2, the last allowed"; "what follows a failed round 2 is not decided" | P-209..P-211 | P-211 (e): rewritten in the freeze commit; freeze-patch target |
| L7 | `docs/G4_POST_PILOT_RUNBOOK.md:57` (N10) | "what follows a failed round 2 is not decided" | P-209, P-210 | freeze-patch target (`g4-freeze-r3`) |
| L8 | `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md:158,201` | both holds, balanced; G4-1 "10 c1 / 10 straddle" | P-211 (a) | G4 `FROZEN_PATHS` |
| L9 | `experiments/E9_scored_g4/pilot_r2/README.md:1` | "round 2 of at most 2 ... not authorised to run yet" | P-196, P-207, P-209 | `pilot_r2/` is never written |
| L10 | `experiments/E9_scored_g4/pilot_r3/README.md:1-5` | "not in force until the replays and the independent review are done and the user confirms" | P-209 (confirmed; replays deferred until after PR3) | `pilot_r3/` is never written; `pilot_r3/test_kit.py` reads this README |
| L11 | `docs/G4_SCOPE_DECISION_BRIEF_DRAFT.md:3`, `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:5` | "It has no recommendation yet" (scope decision open) | P-208..P-212 | input and output of `experiments/D51_pr2_rca/fill_brief.py` (the draft is "never edited"; `test_fill_brief.py` hashes and reads it) |
| L12 | `experiments/E9_scored_g4/patches/APPLY_ORDER_R3.md:1` | "PROPOSAL, round 3; not reviewed, not in force" | P-212 (6) adopts 03R / R3 patch, review before the freeze | freeze patch directory |
| L13 | `MANIFEST.json:4` | "all implementation gates unstarted" | gate table | 2026-11-12 package manifest with per-file hashes (historical record) |
| L14 | `experiments/E9_scored_g4/SEQ_TOUR_PATCH_PROPOSAL.md:1,3` | title "(NOT APPLIED)" vs status "APPLIED under P-185 ... pending" | P-185 | pre-PR2 internal inconsistency, outside the P-207..P-215 scope; listed only |

Historical documents that describe the state at their own date and do not claim to be current were not given notes. Examples: the D10-era runbooks and reviews, `docs/HANDOFF_2026-12-11.md`, the D36 report README and the D51 review files.

## 4. Broken internal links

Scan: every tracked `*.md` (fenced code skipped), every relative `](...)` link resolved against its file, checked
against tracked files and folders.

| File:line (main) | Link | Result |
|---|---|---|
| `docs/writeup/G1_G2_DRAFT.md:423` | `../D16_free_core_m7/README.md` | **fixed** (F11) |
| `docs/G7_LICENCE_AUDIT.md:28` | `LICENSE` | false positive: quoted text of an external README inside a table cell; left as written |

No tracked markdown links into the removed `docs/paper/`. Plain-text path mentions of `docs/paper/` remain in the dated
documents listed in N6, N10, N12-N14 and in `docs/DECISION_LOG.md` (P-200, historical).

## 5. Counts

Items found: 48: 12 fixed in place (11 status statements and 1 broken link), 22 dated files given a note, 14 listed. Broken links: 2 found, 1 fixed, 1
false positive.
