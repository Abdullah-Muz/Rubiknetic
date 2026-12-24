# G6: two decisions for you before the first preparation solve

2026-12-23, corrected 2026-12-24 after the review. UNSCORED; NOT IN FORCE; nothing here is built. Both must be settled **before** the first preparation solve, because a later change of the code would void those
solves (draft v3.1 §10).

## 1. What happens to a solve that hangs (G-32)

Today a solve that takes too long is only marked. The machine-time cap is checked between solves, so a solve that hangs would block the machine until somebody notices.

**What a limit on the clock time would mean.** I recommended this before (19 h for a short solve, 37 h for a long one). The review showed three costs:
- **Clock time would become a pass criterion.** Draft §6.3 says that no criterion uses it. A correct but slow solve could fail only because the laptop was busy.
- **Every solve we end uses one of the six starts of the run.** After about five hanging solves the rest never start, and they count as failures too.
- **The repeat of a solve could be cut off on a slow day.** The result would then be "not reproduced", although the robot did the same.

| Option | What it needs | Machine time lost by one hanging solve | Effect on the chance of a pass |
|---|---|---|---|
| a) mark only (today) | nothing; somebody looks once a day | up to a day or more | none |
| b) end it at a clock time of 19 h / 37 h | a change of our runner | 19 h / 37 h | a slow machine can fail a correct solve |
| **c) end it only if nothing moves on: no turn finished for 6 hours** | a change of our runner and our adapter; the G4 files stay as they are | about 6 h | practically none: a turn is expected about every 40 minutes on a slow machine |
| d) a limit on simulated time | a change of our adapter | does not end a program that is stuck, because its simulated time stands still | none from a slow machine |

**Changed recommendation: c.** The limit is about nine times the expected time for one turn, not for the whole solve. A slow machine makes every turn slower, but not nine times. Pauses for memory and sleep of the
laptop do not count. Our own pose log already notices every finished turn, so the frozen controller is not touched. Such an end is our own fault, counts as a failure and is never repeated (this cause is built and
tested; the limit is not). `ASSUMPTION`: no full solve has been timed yet, and the longest time between two turns is not measured; the first timed solve must confirm the 6 hours.

**What remains with c:** strictly it is still a clock, only a very loose one, so draft §6.3 would have to say so. Each ended solve still uses one of the six starts. If you want no clock at all, choose a.

## 2. How many retries a solve may use (G-9)

If a gripper fails to take the cube at a handoff, the controller may try that handoff once more, and at most 3 times in the whole tour. A G4 tour is short. A G6 solve has about 30 handoffs (short) or 60 (long).

Chance that a solve ends **only** because it needs a fourth retry, if every retry succeeds (`INFERENCE`: handoffs fail independently):

| Retries needed per 100 handoffs | Short solve, 3 allowed | Long solve, 3 allowed | Long solve, 5 allowed | Long solve, 10 allowed |
|---|---|---|---|---|
| 0.5 | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| 0.67 | 0.0 % | 0.1 % | 0.0 % | 0.0 % |
| 1 | 0.0 % | 0.3 % | 0.0 % | 0.0 % |
| 2 | 0.3 % | 3.2 % | 0.1 % | 0.0 % |
| 3 | 1.2 % | 10.6 % | 0.9 % | 0.0 % |
| 3.1 | 1.3 % | 11.6 % | 1.1 % | 0.0 % |
| 5 | 6.1 % | 35.3 % | 7.9 % | 0.0 % |

**Seen so far** (`FACT`, final report of PR2): 1 retry in 149 handoffs, and it did not save the tour. That is **0.67 per 100**. One event says little: the true rate could be as high as **3.1 per 100** (one-sided 95 % limit).
At the rate seen, a long solve loses 0.1 %. At the upper limit it loses **about 12 %**, and a short solve about 1 %.

| Option | What it needs | Machine time | Effect on the chance of a pass |
|---|---|---|---|
| **a) keep 3** | nothing | none | the "3 allowed" columns |
| b) about 10 for each solve | a change of two files that G4 freezes; G4's result would no longer cover the changed controller | a few extra movements per retry; not measured | the "10 allowed" column |

**Recommendation: a,** mainly because the controller stays exactly the one G4 tests; the evidence that 3 is enough is thin. A second look is therefore part of the recommendation: after G4's scored tours and before
the first preparation solve, count again. If they need more than about 2 retries per 100 handoffs, the question is open again.

**What I need from you:** "G-32: c" and "G-9: a", or another choice. Both change what counts as a failed solve, so they are yours.
