# What happens if a path of a scored plan touches or comes too close (third version)

2026-12-26. `PROPOSAL`; nobody has decided on it. The first version is in `f6f64606`, the second in `e07b8617`; the reader's findings are worked in (`docs/REVIEW_D64_RULE_AND_TEXTS.md`, `13315de2`, and `docs/REVIEW_D64_RULE_AND_TEXTS_2.md`, `ab3c001c`, on `g4-decision-audit`). Point 7 is new, in the reader's words. **To be decided before anyone looks at a scored plan.** The question to the user: `QUESTION_DRAFT.md`.

## 1. The rule

1. **Touches** (gap of 0 or less at the grip depth of the trial, or on a path without a grip depth): the draw is not used; the next draw of the same seed takes its place. It is listed as `path_touches`, counted on its own (category `separate`) and towards the 5 % limit. Every G4 report says how often it happened and that the planner had accepted the plan. That is a fault of the planner and is stated beside G4 item 2 ("Planner generates only feasible, collision-checked actions").
2. **Not measured, or the program refuses:** no draw is replaced. The freeze waits until the path has been measured. If that needs a change of the measuring program, its new checksum goes into the log with the reason before it measures again; then all plans are measured again, and the earlier result is kept.
3. **Below 5 mm, without contact:** the plan stays. The gaps are shown to the user, without the turns of the cube. The only choices are to go on with all plans or to stop the freeze. A single plan is never exchanged, and a stop is recorded with its reason. Exception: arm B's open fingertip beside the cube after a turn (2.2 mm in every plan), as long as it is not smaller than 2.2 mm.
4. **Below a limit of the planner, 5 mm or more:** the plan stays, and the path is reported.
5. **The two-layer grip** is measured and reported, but decides nothing.
6. **The measuring programs are fixed first:** committed, and their checksum (`gap_check.py pin`) written into the log before the first scored plan is compiled.
7. **After a stop,** neither this rule nor the 5 % limit is changed for this list. What follows is a new decision of the user, recorded with its reason before any new plan is compiled. If the planner is repaired, all 30 tours are planned again for the same seeds, from each seed's first draw. A stopped list and its gaps are reported with every later G4 result.

Gaps count with the hull around the fingers, as in the planner, so nobody has to judge afterwards whether a contact is "only the hull".

## 2. The order of work, and how a touching plan can be named

The first version had a circle in it: the program that picks the draws (`fill_scored_trials.py`) must know which plans touch, while the gap check wanted the finished list, and left every skipped draw out. **Solved in the programs of this folder** (tested without MuJoCo, not yet used on real shapes):

| Step | Program | State |
|---|---|---|
| 1. Fix the measuring programs, checksum into the log | `gap_check.py pin` | written |
| 2. Compile the 30 draws | as planned (runbook P10) | |
| 3. List **every** compiled plan, before a trial list exists | `plan_table.py write --before-list c1` | written |
| 4. Measure all of them | `gap_check.py measure` | written |
| 5. Pick the draws from the gap result: a touching plan becomes `path_touches`, a plan without a result is a refusal | `fill_scored_trials.py` | **to be changed** |
| 6. If a replacement is needed: compile it, then steps 3 to 5 again for all plans | | about 20 minutes to compile, 20 to measure |
| 7. Proof, both ways: every plan **in use** is in the result with the same checksum, was measured at its grip depth and touches nowhere; every replaced one is named as touching; no other plan touches | `gap_check.py confirm --pin SUM` | written; needs no MuJoCo |
| 8. Gaps below 5 mm go to the user | section "Below 5 mm" of `gap_check.py report`; plan, step, parts and gap, no turns | written |
| 9. A second list, from the finished trial list (the plans in use and the replaced ones by name) | `plan_table.py write --trials` | written |
| 10. At the freeze: step 7 again; `gap_check.py verify` with the list of step 3 (do planner files, shapes and programs still fit the result?); every plan compiled again, and its report checked against the list of step 9 | `gap_check.py confirm` and `verify`, `plan_provenance.py`, then `plan_table.py verify --provenance` | `plan_provenance.py` **to be changed** |

The list of step 3 says of no plan that it is in use. It is therefore **not** for the proof of origin (NR2): `plan_table.py verify --provenance` needs the list of step 9.
A draw listed as `path_touches` is also measured when the list exists already (before: left out).
`FACT`, tried on the stored result: `confirm` finds the ten plans of PR3 and the ten of PR2 in order.

## 3. Changes in programs outside this folder

Described here; written as patch drafts in `patch_drafts/`, applied nowhere. They depend on the user's answer.

| File | Change |
|---|---|
| `experiments/E9_scored_g4/scored_list.py` | `SKIPPED_DRAW_REASONS`: `path_touches` with category `separate` (the category exists and counts towards the 5 %). `EVIDENCE_FIELDS`: result, checksum of the plan, checksum of the gap result |
| `experiments/E9_scored_g4/fill_scored_trials.py` (branch `g4-freeze-r3`) | new input: the gap result and its pin. In `outcome`, after the other reasons: a plan that touches gives `path_touches`; a plan that is not in the result, has another checksum or was not measured is a refusal (`Stop`), never a skip |
| `experiments/E9_scored_g4/plan_provenance.py` | a draw listed as `path_touches` must compile again byte for byte, and the same test as `gap_check.py confirm` must pass, in both directions |
| `experiments/E9_scored_g4/run.py` | the three programs of this folder, their tests and the gap result become frozen paths |
| freeze edits FC2 and FC3 | both pin the list of frozen paths (FC2 the count 82 or 85, FC3 the count 85 and its checksum) and must be made again |
| tests | also those that pin the list of reasons and the counts: `tests/test_g4_scored_list.py:101`, `:242`, `:245`, `:309`, `:393` and `:422` |
| `tools/sim_import_graph.py` | sorts every frozen path by its role; without an entry its test fails |
| `fault_smoke_d3/test_fault_smoke_d3.py` | pins the number of frozen paths (text edit P16) |
| `PREREG_REV3_CANDIDATE.md` §3.3 (3), (4), (6) | the reason, the count and the rule. **In the freeze commit, after the patches (P-211 e).** The first line of (6) must stay as it is until patch 01R is in, otherwise 01R fails; 01R itself brings a sentence in (4) that lists the counted reasons, where `path_touches` is to be added afterwards |

The sentence that E1C reads the planner's own values is a separate edit after 01R (correction 14 in `TEXT_CORRECTIONS_PROPOSAL.md`). E1C itself is approved (P-202 (2)); patch 01R need not change.

## 4. Why like this, and what to expect

- **No choice afterwards:** the seed stays, the next draw is fixed, the reason comes from a program, and gaps below 5 mm allow only "all or none".
- **Why replace and not repair the planner:** a repair would change plans of the kind that PR3 flew (P-239: 9 of the 28, 4 of them of PR3).
- **Why 5 mm:** the arms are 1 to 3 mm off their way in a tour, and G6 already uses this limit (both from the reader).
- **Development plans:** none of 28 touches. Below 5 mm at the grip depth of the tour are only the three D10 carries past the stand, a route excluded since P-188.
- **The 5 % limit:** one replaced draw in 31 is 3.2 %, two in 32 are 6.3 %. A second skipped draw of any kind stops the work.
- `INFERENCE`: 0 of 28 leaves room for a true share of up to 10 % (95 % bound). If it were 1 %, two or more touching plans among 30 would come up in 4 of 100 cases; at 5 % in 45 of 100. Then the work stops and goes back to the user.

## 5. Open

- **The measuring programs have changed since the 28 plans were measured** (hand-over, plans before a list, section below 5 mm). Before they are fixed, the ten tests with the robot's shapes must pass and the 28 plans must be measured again. If a test fails, the programs change once more, and with them the checksum.
- The changes of section 3 need their own reviewer.
