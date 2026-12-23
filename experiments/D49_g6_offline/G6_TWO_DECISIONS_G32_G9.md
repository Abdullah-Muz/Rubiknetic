# G6: two decisions for you before the first preparation solve

2026-12-23. UNSCORED; NOT IN FORCE; nothing here is built. Both must be settled **before** the first preparation solve, because a later change of the code would void those solves (draft v3.1 §10).

## 1. A time limit inside a solve (G-32)

Today a solve that takes too long is only marked. The machine-time cap is checked between solves, so a solve that hangs would block the machine until somebody notices.

| Option | What it needs | Machine time | Effect on the chance of a pass |
|---|---|---|---|
| a) mark only (today) | nothing | a hanging solve costs time without limit | none |
| **b) our runner ends the solve at the limit** | a small change in `g6_exec.py` and tests; the G4 files stay as they are | at most the limit: 19 h (short), 37 h (long) | none for a solve that ends in time. An ended solve is a failure and is not started again |
| c) the controller ends the solve itself | a change of a file that G4 freezes, so G4's result would no longer cover it | as b | as b |

**Recommendation: b,** with a loose limit of three times the time expected on a slow machine (3 × 6.2 h and 3 × 12.2 h). Pauses for memory and sleep of the laptop must not count. `ASSUMPTION`: no full solve
has been timed yet; if the first ones are slower than planned, the limit in the list is too tight and must be raised before the freeze.

## 2. How many retries a solve may use (G-9)

If a gripper fails to take the cube at a handoff, the controller may try that handoff once more, and at most 3 times in the whole tour. A G4 tour is short. A G6 solve has about 30 handoffs (short) or 60 (long).

Chance that a solve ends **only** because it needs a fourth retry, if every retry succeeds (`INFERENCE`: handoffs fail independently):

| Retries needed per 100 handoffs | Short solve, 3 allowed | Long solve, 3 allowed | Long solve, 5 allowed | Long solve, 10 allowed |
|---|---|---|---|---|
| 0.5 | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| 1 | 0.0 % | 0.3 % | 0.0 % | 0.0 % |
| 2 | 0.3 % | 3.2 % | 0.1 % | 0.0 % |
| 3 | 1.2 % | 10.6 % | 0.9 % | 0.0 % |
| 5 | 6.1 % | 35.3 % | 7.9 % | 0.0 % |

Seen so far (`FACT`, final report of PR2): one retry in ten tours, and it did not save the tour. That is roughly 0.5 per 100 handoffs (`INFERENCE`).

| Option | What it needs | Machine time | Effect on the chance of a pass |
|---|---|---|---|
| **a) keep 3** | nothing | none | the "3 allowed" columns |
| b) about 10 for each solve | a change of two files that G4 freezes; G4's result would no longer cover the changed controller | a few extra movements per retry; not measured | the "10 allowed" column |

**Recommendation: a.** At the rate seen, 3 is enough, and the controller stays exactly the one G4 tests. Look again after G4's scored tours and before the first preparation solve: if they need more than about 2 retries
per 100 handoffs, a long solve loses more than 3 % and the question is worth reopening.

**What I need from you:** "G-32: b" and "G-9: a", or another choice. Both change what counts as a failed solve, so they are yours.
