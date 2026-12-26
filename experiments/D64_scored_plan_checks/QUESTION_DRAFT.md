# Draft of the question to the user

`PROPOSAL`, not asked yet, no answer exists. Background: `RULE_PROPOSAL.md`.

> Before the 30 tours of the final G4 test are fixed, a program works out how close the robot arms come to each other, to the cube and to the table. It simulates nothing. We need a rule for bad results, and it should stand before anyone has seen these plans. None of the 28 practice plans touches anything, so it may never be needed.
>
> 1. **May the rule be added at all?** It adds a fourth reason for replacing a drawn tour to the three you approved, and counts towards your limit of 5 %. *I recommend yes.* Cost: changes in several test programs and a second reader, before the test is fixed.
> 2. **If a planned path touches something: replace that tour by the next one drawn, or stop?** *I recommend replacing it* and saying openly in the report that the planner made a mistake. Cost: about 40 minutes of computing. A second replaced tour stops the work anyway, and it comes back to you. Stopping at once would mean changing the planner, and then another practice round, which would need your separate yes.
> 3. **If a path comes closer than 5 mm without touching:** you would see the distances, but not the turns of the cube, and could only say "go on with all 30" or "stop". No single tour could be exchanged. *I recommend yes.* Cost: a tight tour stays in and counts as failed if it fails.
>
> Is that all right, all three points?
