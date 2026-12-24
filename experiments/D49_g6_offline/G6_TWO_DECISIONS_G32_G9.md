# G6: two decisions for you before the first preparation solve

2026-12-23, corrected 2026-12-24 after the review. UNSCORED; NOT IN FORCE; nothing here is built. Both must be settled **before** the first preparation solve, because a later change of the code would void those
solves (draft v3.1 §10).

## 1. What happens to a solve that hangs (G-32)

**Recommendation: a, mark only.** No program ends a solve for its time. One rule is written down now, before any result exists:

> A person may end a solve only after **three times its expected time on a slow machine: 19 h for a short solve, 37 h for a long one**, and **without looking at its results**. The solve then counts as failed and is
> never repeated. The run goes on with the other solves.

**Why:**
- The tour program has no open-ended loop: every operation has a fixed number of steps, and a handoff is tried at most twice (`FACT`, read by the reviewer). A real hang could come only from the operating system or from
  inside MuJoCo. No hanging tour is known in the records read so far.
- Every automatic limit is a new way to fail a good solve, and it needs new code in pinned files. Its gain is at most about a day of machine time for each hang.
- No clock becomes a pass criterion. Draft §6.3 can stay as it is.

**How a person ends it safely**
1. Read the start time in `BEGUN.txt`. Take off the pauses in the memory log and the time the laptop slept. Is it more than 19 h or 37 h?
2. Do not open any record, log of the tour, or verdict.
3. **Before** ending it, write one line into the decision log or a committed note and push it: the solve, its start time, the time used, the limit, and "I have not looked at its results".
4. The last line of the memory log beside the run folder (`..._interruptions/memory.jsonl`) names the solve and the process number (`pids`). End that process with `kill -TERM NUMBER`. Never use `kill -9`: if memory were short
   in that minute, the program could take it for a crash from outside. If the solve is paused, `kill -CONT NUMBER` must follow.
5. The runner notes the signal, the time and the memory by itself and stops. Commit and push the registry, then give the same command again.

**What the programs then do** (`FACT`, tested on made-up runs; no real process was ended): the cause is "unproven", even if memory was short in that minute. The solve is failed and never begun again; the others run. The go rule counts one
failure and asks for another preparation solve. The stop of stage R counts it as a failed solve. **Limits:** each ended solve uses one of the six starts of the run, and step 5 works only once `RESUME_ENABLED` is on.

**What this rule cannot do**
- Nobody can check "without looking at its results". It rests on trust. The ended solve itself cannot be hidden: every verdict shows it as failed and "unproven".
- **Never end a re-run without asking the user.** It would then count as "not reproduced" for good, and after stage S the long stage R could never start.
- In the preparation, ending a bad solve helps the go rule: a solve with five failed operations counts five, but one if it is ended by hand, and its replacement adds good operations. It stays visible, and **the user
  must see every preparation solve ended by hand before a "go" is used**.
- `PROPOSAL`, not built: count such a solve with at least the operations that had already failed. The programs cannot know that number today, because a solve writes its record only at its end. It would need a running log
  from the worker, so new code in pinned files. The simpler way is to give no "go" with such a solve unless a row of the user allows it; that is a few lines, but a new rule for the user to decide.

**Rejected alternatives**

| Option | Why not |
|---|---|
| b) our runner ends a solve at a clock time of 19 h / 37 h | clock time would become a pass criterion; a slow machine could fail a correct solve or its repeat |
| c) our runner ends a solve if no turn was finished for 6 hours | the runner cannot see a finished turn today; a new signal from the worker would be needed. The longest planned time between two turns is about 1.25 h on a slow machine, so 6 h is about five times that, not nine times as I wrote before. With cameras, reading, planning and compiling take up to about 1.7 h (`INFERENCE`) without any turn. How the WSL clock behaves while the laptop sleeps was not measured. A program that finishes one turn every five hours would not be caught |
| d) a limit on simulated time | a stuck program has no simulated time |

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

**What I need from you:** "G-32: a" and "G-9: a", or another choice. Both change what counts as a failed solve, so they are yours.
