# What happens if a path of a scored plan touches or comes too close

**APPROVED by the user on 2026-12-27: P-278 in `docs/DECISION_LOG.md`.** The seven points of section 1 are word for word those of `8f9d55db`, the version that P-278 names. Earlier versions: `f6f64606`, `e07b8617`.

## Where the user's words end

| | |
|---|---|
| **Asked and answered on 2026-12-27** (P-278) | whether the rule for plans that touch or come too close may be added. Answer: "Approved" |
| **The rule as told to the user** (P-278) | a plan that touches is replaced by the next one drawn. If the smallest gap is under 5 mm, the user decides whether all 30 go ahead or the work stops |
| **Told in earlier messages or following from them** (P-278) | no single plan is exchanged for a small gap; a touching plan counts towards the 5 % limit; after a stop neither rule nor limit changes for that list |
| **From here on details of the author and the readers, not words of the user** | that gaps count with the hull around the fingers; which grip depth counts; the category `separate` and the sentence in the report; what happens with an unmeasured path (point 2); the exception for arm B's open fingertip; that gaps are shown without the turns of the cube; the form of the row with the user's decision; points 4, 5 and 6; that a repaired planner plans all 30 again; sections 2 to 5; everything in `patch_drafts/` |

If a detail turns out to matter to the user, it is asked; it is not covered by "Approved" merely because it stands here.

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
| 5. Pick the draws from the gap result: a touching plan becomes `path_touches`; a plan without a result is a refusal; a gap below 5 mm stops until the user's row is named | `fill_scored_trials.py` | drafted (A2) |
| 6. If a replacement is needed: compile it, then steps 3 to 5 again for all plans | | about 20 minutes to compile, 20 to measure |
| 7. Gaps below 5 mm: **the user is asked first** and shown plan, step, path and gap, no turns. He decides about all plans, go on or stop. Then his row is written: question and answer word for word, checksum of the gap result, number and smallest gap, and the decision in a field of its own | `fill_scored_trials.py` (exit 4), `gap_check.py report` | drafted (A2) |
| 8. Proof, both ways: every plan **in use** was measured and touches nowhere, every replaced one touches | rule R11, at every scored start and at the verdict; `gap_check.py confirm` | drafted (A1) |
| 9. At the freeze: every plan is compiled again and **measured again**, and everything is compared | `plan_provenance.py` | drafted (A3) |

The list of step 3 says of no plan that it is in use. It is therefore not for `plan_table.py verify --provenance`; that needs a second list, written from the finished trial list.
A draw listed as `path_touches` is also measured when the list exists already.
`FACT`, tried on the stored result: `confirm` finds the ten plans of PR3 and the ten of PR2 in order.

## 3. Changes in programs outside this folder

They are drafts in `patch_drafts/`, applied nowhere; its README says what each does, in which order and how the reader's points are settled. They are applied only after a second reading and before the scored plans are compiled. What practice round 4 would change: `patch_drafts/ROUND4_CHANGES.md`.

## 4. Why like this, and what to expect

- **No choice afterwards:** the seed stays, the next draw is fixed, the reason comes from a program, and gaps below 5 mm allow only "all or none".
- **Why replace and not repair the planner:** a repair would change plans of the kind that PR3 flew (P-239: 9 of the 28, 4 of them of PR3).
- **Why 5 mm:** the arms are 1 to 3 mm off their way in a tour, and G6 already uses this limit (both from the reader).
- **Development plans** (measured 2026-12-27): none of 28 touches. Below 5 mm **at the one-layer grip**, which all scored tours use, are only three carries of D10 past the stand (0.6 mm), a route excluded since P-188; PR2 and PR3 have none. **At the grip each tour really used** there are more, because half of the D10 and PR2 tours gripped two layers deep: D10 15 (the three carries and 12 hand-overs with 1.9 mm between the arms), PR2 21 (all such hand-overs), PR3 none.
- **The 5 % limit:** one replaced draw in 31 is 3.2 %, two in 32 are 6.3 %. A second skipped draw of any kind stops the work.
- `INFERENCE`: 0 of 28 leaves room for a true share of up to 10 % (95 % bound). If it were 1 %, two or more touching plans among 30 would come up in 4 of 100 cases; at 5 % in 45 of 100. Then the work stops and goes back to the user.

## 5. Open

- The drafts need their second reading.
- **If round 4 passes,** arm A takes the cube with a small angle that the measuring programs do not know. They have to learn it, with a new checksum. What happens with a turned target that arm A cannot reach is not covered by P-278; the question is in `patch_drafts/ROUND4_CHANGES.md`, section 5.
