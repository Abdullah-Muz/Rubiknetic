# Draft of the question to the user

**Kept for the record.** The user was asked in other words and answered on 2026-12-27; question and answer stand in P-278. This text itself was not put to him. A note on point 3: "three old practice paths had 0.6 mm" is right for the carries past the stand, but they were not all: the two-layer tours of D10 and PR2 also had 33 hand-overs with 1.9 mm between the arms. The words are the reader's (`docs/REVIEW_D64_RULE_AND_TEXTS_2.md`, section 4, `ab3c001c` on `g4-decision-audit`); the earlier draft is in `e07b8617`. Background: `RULE_PROPOSAL.md`.

> Before the 30 tours of the final G4 test are fixed, a program works out how close the planned paths bring the robot arms to each other, to the cube, to its stand and to the table. Nothing is simulated. We need a rule for bad results, and it should stand before anyone has seen these plans. None of the 28 practice plans touches anything on paper, so the rule may never be needed. It matters because one failed tour is enough for the whole test not to be passed.
>
> 1. **May the rule be added?** It would be a fourth reason for replacing a drawn tour, beside the three you approved, and it counts towards your 5 % limit. *I recommend yes.* Cost: changes in several test programs and a second reader, before the test is fixed. Without the rule, a tour that touches on paper would be flown and would probably fail.
> 2. **If a planned path touches something: replace that tour by the next one drawn, or stop?** *I recommend replacing it* and saying openly in the report that the planner made a mistake. Cost: about 40 minutes of computing. A second replaced tour, for whatever reason, stops the work, and it comes back to you. Stopping at the first one would probably mean changing the planner and flying another practice round, although you had decided that the third was the last.
> 3. **If a path comes closer than 5 mm without touching:** you would see the distances, but not the turns of the cube, and could say "go on with all 30" or "stop". No single tour could be exchanged. *I recommend this.* Cost: a tight tour stays in and can fail the test. Three old practice paths had 0.6 mm, and on one of them the arm did touch in the simulation; that route is no longer used.
>
> "Stop" means: this list is not used, you decide what comes next, and the report says that it happened.
>
> You can say yes to all three, or name the number that you want different.
