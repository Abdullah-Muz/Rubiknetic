# G6: two questions to the user, as drafts

2026-12-26, third version, after the reviews `8a0f205d` and `267d8fa6`. **Drafts. Neither was asked, neither has an answer.** One question for each run, so that each gets its own yes. Both wait until no run of G4 and no other long computation needs the laptop (the aiming runs are over). Newer wording for the long plans: `experiments/D69_g6_after_round4/G6_AFTER_ROUND4.md`, section 5.

## Question 1: the two long plans

> **May I try whether our program can plan the arm movements for a whole cube at all?**
>
> I recommend this one first. So far the program has only planned cubes with six turns. A fully mixed cube needs up to 20, and nobody knows whether that works. I'd use two made-up cubes with 19 and 20 turns. It is planning only: no arm moves in the simulation, and nothing counts for a test.
>
> **What happens, in five steps:** plan each of the two cubes, check the distances along each plan, and plan the first cube once more in the ordinary way for comparison.
>
> - **Time:** probably 2 to 4.5 hours. The limits I've set add up to 20 hours, or 25 if the laptop often runs short of memory. If a step is cut off and has to begin again, the lost time comes on top. It can be spread over several evenings.
> - **When:** when no run of G4 is under way, not beside one.
> - **Your other programs:** they can stay open. It needs 5 GB of free memory to begin, and it takes longer if they keep the laptop busy. It uses less than 1.5 GB and pauses by itself when memory gets short. The laptop must stay plugged in and awake.
> - **How to stop it:** close its window. The step that is running then starts from the beginning next time, and that uses up one of its three tries. The longest step can take hours. Finished steps are kept.
> - **If one of the two cubes can't be planned:** I won't take another one instead. Solving whole cubes would then need a change first, and I'd come back to you with a proposal. The part we're testing now (G4) isn't affected.
> - **If both work:** a good sign, not a proof. Two cubes are few.

**For the row on `main`, only after a yes:** it must name **880021** and **880020**, hold the words **"may begin again after a stop"**, and end with "APPROVED (USER DECISION yyyy-mm-dd)". Text: `G6_LONG_PLANS_2026-12-26.md`, section 7.

## Question 2: two more stored plans (run B)

> **May I repeat the last plan check with two more stored plans?**
>
> This one matters less than the two long plans. The first check passed: the program made exactly the same plan as before, even though it now runs closed off from everything else. But that plan was one of the simplest of the ten. These two also use the parts of the program that the first one didn't need, for example trying another way after a dead end. Again it is planning only: nothing moves and nothing counts.
>
> - **Time:** 29 to 42 minutes. The limits add up to 2 hours, or 4 if memory often runs short. If a plan is cut off and has to begin again, the lost time comes on top.
> - **When:** when no run of G4 is under way, not beside one.
> - **Your other programs:** they can stay open. It needs 5 GB of free memory to begin, uses about 0.5 GB, and takes longer if they keep the laptop busy. The laptop must stay plugged in and awake.
> - **How to stop it:** close its window. The plan that is running then starts from the beginning next time, and that uses up one of its three tries. A finished plan is kept.
> - **It stops by itself** at the first difference, and I'd tell you.
> - **What it shows:** that more kinds of plans come out the same. It says nothing about long plans or about real solves.

**For the row on `main`, only after a yes:** it must name **seq_528163** and **seq_528165**, hold the words **"may begin again after a stop"**, and end with "APPROVED (USER DECISION yyyy-mm-dd)". Text: `G6_RUN_B_CARD_2026-12-26.md`, section 3.

## Before either is asked

- Done on 2026-12-26: the last look at the lines changed since `042e39d0` (`docs/REVIEW_G6_WINDOW_AND_MEMORY_HALT.md`: ready from `679dfc3c`).
- **For the main session:** both programs refuse to begin if no processor was idle for 70 % of five seconds, or if less than 5,000 MB are free in WSL or in Windows. If one of the user's other programs takes the chosen processor later, the step only gets slower; its time limit counts that time too.
