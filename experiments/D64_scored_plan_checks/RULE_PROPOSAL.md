# What happens if a path of a scored plan touches or comes too close

2026-12-26. `PROPOSAL`; nobody has decided on it, and nothing of it is built into a program. **To be decided before anyone looks at a scored plan.** Otherwise the rule is made with the plan in view.

## The rule in four sentences

1. **Touches** (gap of 0 or less, or a path that could not be measured) at the one-layer grip, or on a path without a grip depth: the draw is not used. The next replacement of the same seed takes its place, as for a draw that cannot be compiled. It is listed with the reason `path_touches` and counts towards the 5 % limit for skipped draws.
2. **Below 5 mm, but no contact,** at the same grip depth: the plan stays as it is, and the paths go to the user before the freeze, for information. No single plan is exchanged for this reason.
3. **Below a limit of the planner, 5 mm or more:** the plan stays, and the path is listed in the report.
4. **The two-layer grip** is measured and listed, but decides nothing: no scored tour uses it.

Details:
- Gaps count with the hull around the fingers, as in the planner. So nobody has to judge afterwards whether a contact is "only the hull".
- B's open hand after a turn has 2.2 mm in every plan. It is named once and is not a case of sentence 2.
- The result of the measurement is reported whole, whatever it says.

## Why like this

- **Why replace and not repair:** repairing the planner would change it after the round in which it was tried.
- **Why not ask the user each time:** the answer would come with the plan in view.
- **Why 5 mm:** the arms are 1 to 3 mm off their way in a tour, and G6 already uses this limit (both from the reader). A contact in the simulation fails the tour anyway.
- **What is to be expected:** none of the 28 development plans touches. Below 5 mm at the one-layer grip are only the three D10 carries past the stand, a route excluded since P-188; in the 22 plans of PR2 and PR3 there is none. `INFERENCE`: with 0 of 28, a true share of up to 10 % is still possible (95 % bound), so in 30 scored plans a touching one can occur.
- **The 5 % limit bites early:** one skipped draw in 31 is 3.2 %, two in 32 are 6.3 %. A second skipped draw of any kind stops the work and brings it to the user, as already registered.

## What must be done first if the user agrees

**The reader's example ("counted as a draw that cannot be compiled") does not work as it stands** (`FACT`, read in the code). `plan_provenance.py` compiles every skipped draw again and demands that the listed reason comes out again. A plan with a touching path compiles without failure, so the program would report a difference. A new reason is needed:

| File | Change |
|---|---|
| `experiments/E9_scored_g4/scored_list.py` | reason `path_touches` in `SKIPPED_DRAW_REASONS` (counted as "excluded") and its evidence in `EVIDENCE_FIELDS`: checksum of the plan and of the gap result |
| `experiments/E9_scored_g4/plan_provenance.py` | for this reason: the plan must compile again byte for byte, and the gap result must name it as touching |
| `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` | §3.3 (3) and (6): the reason and the rule |
| their tests | one case each |

All three are on the way into the freeze (the two programs already stand in the frozen list, which is not in force yet). The change must therefore come before the freeze, with its own review.

**Order:** row in the decision log, then these changes, then the scored plans are compiled, then measured, and only then read.

## If the user wants something else

| Other way | For | Against |
|---|---|---|
| every touching plan goes to the user | no change of programs | the decision is made with the plan in view; open how it is counted |
| a touching plan stays, the tour is flown and may fail | simplest; the planner is judged as it is | a scored tour is spent on a fault known before |
| 5 mm also leads to a replacement | more margin | exchanges plans without a contact; meets the 5 % limit sooner |
