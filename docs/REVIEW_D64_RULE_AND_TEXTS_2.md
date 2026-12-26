# Second look: rule for touching plans, programs, question to the user (D64)

2026-12-26. Read: branch `g4-plan-gap-check` at `e07b8617`, folder `experiments/D64_scored_plan_checks`. First reading: `docs/REVIEW_D64_RULE_AND_TEXTS.md` (`13315de2`). Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
MuJoCo was blocked, nothing was measured or simulated.

## 1. Verdict

| Piece | Verdict |
|---|---|
| Rule, second version | All my points are settled. **Add one sentence about what follows a stop** (section 2) |
| Programs | **Right.** Two small additions before they are pinned (section 3) |
| Question | **Change some words before asking** (section 4, full text there) |
| Number 14 and the two later groups | **As they stand** |
| Texts on `main` (P-267, `f7d2846d`) | Exactly the eleven corrections, nothing else in the five files. No objection to the versions without new lines |

## 2. The rule

Settled: measuring before a list exists, `fill_scored_trials.py`, proof for the plans in use, category `separate`, "not measured" lets the freeze wait, programs pinned first, below 5 mm all or none, text after the patches.

**Can a tour still be chosen after the fact? A single one, no. A whole list, yes (medium).** The rule says when the work stops, but not what may follow. This concerns both stops: the second replaced tour and the user's "stop" below 5 mm. After it, new seeds could be drawn or the 5 % limit raised, with the gaps in view, until a comfortable list appears. The "stop" below 5 mm is the wider door, because it is decided with the distances in view.

Add as point 7 (`PROPOSAL`):

> 7. **After a stop,** neither this rule nor the 5 % limit is changed for this list. What follows is a new decision of the user, recorded with its reason before any new plan is compiled. If the planner is repaired, all 30 tours are planned again for the same seeds, from each seed's first draw. A stopped list and its gaps are reported with every later G4 result.

Small, for point 2: a changed measuring program needs a new checksum in the log, with the reason, before it measures again. The earlier result is kept.

The figures in section 4 of the rule are right (0 of 28: about 10 %; two or more of 30: 3.6 % at a share of 1 %, 45 % at 5 %).

## 3. The programs

`FACT`: with MuJoCo blocked, 32 of the author's 42 tests pass; the other 10 need the robot's shapes and were skipped. My own cases on the stored result:

| Case | `confirm` says |
|---|---|
| PR3 as it is | in order |
| A plan in use touches at one layer, or on a path without a grip depth | found |
| It touches with the two-layer grip only | in order, as the rule wants |
| A plan in use is missing from the result | found |
| A draw listed as touching, but free | found |
| D10, tour s28149 (the known jump) | "not measured" |
| Result made by other programs than the pinned ones | found |

- **`--before-list`:** right. A plan that is committed later stays the same plan; a changed one is found.
- **Section below 5 mm:** right. It works without a planner limit. The exception covers one gap on one path and ends below 2.2 mm. The page shows no turns.
- **"NOT NOTED":** right; an old result cannot read as "none".

Two small things, best done before the checksum is taken:
1. **`confirm` without `--pin` says "in order"** and does not mention that the checksum was not compared. Add one line: "NOT checked: whether the pinned programs made this result".
2. **The list written before the trial list cannot be used for the proof of origin.** `plan_table.py verify --provenance` looks for plans "in use" and finds none there, so it reports every trial as a difference (tried). Add to step 9 of the order: write a second list from the finished trial list, use that one, and run `gap_check.py verify` once more. `confirm` compares the plans, but not the planner's files or the scene.

## 4. The question

**True as written:** the program simulates nothing; none of 28 plans touches; "a fourth reason to the three you approved" (P-187, N-R3-8 a); the 5 % limit (P-183 D6); about 40 minutes (about 20 to compile, 20 to measure).

**To change:**

| Statement | Why |
|---|---|
| "a tight tour stays in and counts as failed if it fails" | True, but the real price is missing: **one failed tour is enough for the whole test not to be passed.** Without this nobody can weigh point 2 or 3 |
| "Stopping at once would mean changing the planner, and then another practice round, which would need your separate yes" | Too certain, and incomplete. The planner is not among the controller files whose change voids PR3 by name. P-210 (2) allows only changes to scoring, report and documents without a new round, so a round is likely. And P-209 made PR3 the last one: it would be an exception to the user's own decision |
| "A second replaced tour stops the work anyway" | A second one **for whatever reason** |
| Point 3 | The one experience that helps is missing: three old practice paths had 0.6 mm to the stand, and on one the arm touched it in the simulation (P-193, P-239). That route has been excluded since |
| "Is that all right, all three points?" | Pushes to a single yes. Allow an answer per point |
| Not said at all | What a no to point 1 means, and what "stop" means |

**Proposed text:**

> Before the 30 tours of the final G4 test are fixed, a program works out how close the planned paths bring the robot arms to each other, to the cube, to its stand and to the table. Nothing is simulated. We need a rule for bad results, and it should stand before anyone has seen these plans. None of the 28 practice plans touches anything on paper, so the rule may never be needed. It matters because one failed tour is enough for the whole test not to be passed.
>
> 1. **May the rule be added?** It would be a fourth reason for replacing a drawn tour, beside the three you approved, and it counts towards your 5 % limit. *I recommend yes.* Cost: changes in several test programs and a second reader, before the test is fixed. Without the rule, a tour that touches on paper would be flown and would probably fail.
> 2. **If a planned path touches something: replace that tour by the next one drawn, or stop?** *I recommend replacing it* and saying openly in the report that the planner made a mistake. Cost: about 40 minutes of computing. A second replaced tour, for whatever reason, stops the work, and it comes back to you. Stopping at the first one would probably mean changing the planner and flying another practice round, although you had decided that the third was the last.
> 3. **If a path comes closer than 5 mm without touching:** you would see the distances, but not the turns of the cube, and could say "go on with all 30" or "stop". No single tour could be exchanged. *I recommend this.* Cost: a tight tour stays in and can fail the test. Three old practice paths had 0.6 mm, and on one of them the arm did touch in the simulation; that route is no longer used.
>
> "Stop" means: this list is not used, you decide what comes next, and the report says that it happened.
>
> You can say yes to all three, or name the number that you want different.

With these words a lay reader can decide all three points at once. They hang together: 2 and 3 only matter if 1 is a yes.

## 5. Number 14 and the later groups

`FACT`, tried on copies: after 01R, 04, 05, 09, RW4A or RW4B, RW7 and RW8 all seven later corrections (2, 4a, 4b, 12, 13, then 1 and 14) fit, each old text exactly once. Number 14 stands directly behind the rule of E1C, and "This check" refers to the right thing.
When 1 is applied, §3.3 must already hold the rule, because 1 points there.

## 6. Left for the freeze work

1. The ten tests with the robot's shapes; then measure the 28 plans again; then the checksum into the log.
2. The changes outside the folder (rule, section 3): `scored_list.py`, `fill_scored_trials.py`, `plan_provenance.py`, `run.py`, FC2, FC3, tests; with their own reader.
3. D64 on `main` before the scored plans are compiled, and the new steps in `docs/G4_POST_PILOT_RUNBOOK.md` (step 10).
4. The rule in §3.3 (3), (4), (6) and the seven corrections, after the patches; the line numbers in the G7 draft.

## 7. Not checked

The gap values of the hand-over and everything else that needs MuJoCo; `measure` with a real replaced plan; the changes of point 2 above, because none is written; the G7 draft's line references one by one.
