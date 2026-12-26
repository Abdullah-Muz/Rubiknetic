# G6: two questions to the user, as drafts

2026-12-26. **Drafts. Neither was asked, neither has an answer.** One question for each run, so that each gets its own yes. If only one is asked, the first tells more. Both wait until the aiming window is closed for good.

## Question 1: the two long plans

> **May I try whether our program can plan the arm movements for a whole cube at all?**
>
> So far it has only planned cubes with six turns. A fully mixed cube needs up to 20, and nobody knows whether that works. I'd use two made-up cubes with 19 and 20 turns. It is planning only: no arm moves in the simulation, and nothing counts for a test.
>
> - **Time:** probably 2 to 4.5 hours. By its own limits it can take at most 20 hours, 25 if the laptop runs short of memory in between. It can be spread over several evenings.
> - **Laptop:** its own window on your desktop, under 1.5 GB of memory, one processor. It pauses by itself if memory gets short. The laptop must stay on mains power and awake. You can close the window at any time.
> - **When:** after the aiming runs, not beside them.
> - **Tries:** one for each of the five steps. A step that is cut off from outside may begin again, at most three tries in all. If one of the two cubes can't be planned, I won't take another one instead.
> - **If the answer is no:** then the cube-solving part needs a change of its own before it can go on, and its preparation step can't be passed as planned. The part you're testing now (G4) is not touched by that.
> - **If both work:** that is a good sign, not a proof. Two cubes are few.

**For the row on `main`, only after a yes:** it must name **880021** and **880020**, hold the words **"may begin again after a stop"**, and end with "APPROVED (USER DECISION yyyy-mm-dd)". Text: `G6_LONG_PLANS_2026-12-26.md`, section 7.

## Question 2: two more stored plans (run B)

> **May I repeat the last plan check with two more stored plans?**
>
> The first check passed: inside its closed-off process the program made exactly the same plan as before. But that plan was the simplest of the ten. These two go through the parts of the program that the first one didn't use, for example trying another way after a dead end. Again it is planning only: nothing moves and nothing counts.
>
> - **Time:** 29 to 42 minutes, by the limits at most 2 hours, 4 if memory runs short in between.
> - **Laptop:** its own window, about 0.5 GB of memory. Not beside the aiming runs.
> - **Tries:** it stops at the first difference. A plan that is cut off from outside may begin again, at most three tries in all.
> - **What it shows:** that more kinds of plans come out the same. It says nothing about long plans or about real solves.

**For the row on `main`, only after a yes:** it must name **seq_528163** and **seq_528165**, hold the words **"may begin again after a stop"**, and end with "APPROVED (USER DECISION yyyy-mm-dd)". Text: `G6_RUN_B_CARD_2026-12-26.md`, section 3.

## Before either is asked

- The short second look at the changes since `f29108c0`: lists in section 8 of `G6_LONG_PLANS_2026-12-26.md` and section 4 of `G6_RUN_B_CARD_2026-12-26.md`.
- To be decided by the main session: whether it may run beside the user's other projects. Both programs need 5,000 MB free in WSL and in Windows to begin, and an idle processor; if another program takes that processor later, a step can take longer.
