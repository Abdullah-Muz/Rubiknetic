# Phase 6 (G6) Pre-registration DRAFT v3: complete cube solves by two simulated arms

**Status: DRAFT v3 — NOT IN FORCE. UNSCORED. Requires G4 sign-off, G5 for the gate, and user decisions.** Written 2026-12-22 on branch
`g6-offline-tools`. It replaces `PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md` ("v2") as the working draft; v2 stays unchanged. It answers the
independent review `REVIEW_DRAFT_v2_INDEPENDENT.md` (N1-N11; answers one by one in `RESPONSE_REVIEW_DRAFT_v2.md`). No PR3 result was
known or used. Nothing was simulated, compiled or rendered for this text.

**How to read it.** This text states every rule that changed and the plan as a whole. For a mechanism that did not change, it names the
v2 section, which stays valid. Where v2 and v3 differ, v3 counts. Labels: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. **[OPEN V3-n]** marks
a decision of the user (list in §9). "P-nnn" is a row of `docs/DECISION_LOG.md`.

## 0. The plan in short

1. **Goal.** Two simulated xArm7 arms solve a scrambled cube by contact, first once, then on a fixed list of random scrambles.
2. **Before anything runs:** PR3 passes, the G4 scored run passes, and G4 is signed off (§2).
3. **Then preparation only:** a compile test, a few short solves, one to three long solves. 1.2 to 2.0 machine-days at quiet speed.
4. **The registered runs wait for G5** and use a cube whose scramble is visible (§3). They cost 9.8 days at quiet speed and 18.6 days if the
   machine is 1.9 times slower (§6.1).
5. **Without G5 this plan cannot close G6.** It can then give a narrower result, and the report must say so.

## 1. What changed from v2

| Finding | Change | Section |
|---|---|---|
| N1 | recommended route to a pass: scramble shown on the stickers, start read by camera, registered runs after G5 | §3 |
| N2 | poses of all pieces saved; the state is recomputed from them by separate code | §4.3 |
| N3 | rule for running beside the user's other project | §6.3 |
| N4 | two new stops protect stage R | §5.3 |
| N5 | reliability given for the moment when G6 may really start, and the chance that it starts at all | §7 |
| N6 | time cap sized for a slow machine; passes over started trials reported beside k/N | §6.2 |
| N7 | restarts: first attempts counted separately; the "uninterrupted solve" needs a first attempt | §5.2 |
| N8 | every PR3 and G4 outcome has a stated effect | §2 |
| N9 | one table with all machine time; a compile cap | §6.1, §6.2 |
| N10 | the partial solve S2 is dropped; two long plans join the first compile test | §4.1 |
| N11 | contradictions removed | §8 |

## 2. What each PR3 outcome does to this plan

PR3 is the third and last G4 pilot: ten tours, one-layer (c1) receives, ten of ten must pass (P-209 to P-212). **How to know that PR3 has
ended:** the PR3 report says run state COMPLETE and the user has accepted the verdict. The file `PILOT_DONE` alone proves nothing: it can
exist while the run is still going after a crash and a resume.

| PR3 | What it means for G6 |
|---|---|
| **PASS: 10 of 10, COMPLETE, accepted** | G6 still may not run. Next come the G4 freeze, the 20 clean and 10 fault scored tours, and the sign-off. Then the G-9 and G-33 rows and the approval row for the first compile test |
| **PASS, reached after a crash and a resume** | the same as PASS. PR3's rules allow resumes. A failed kill-and-resume check fails PR3 (P-212 (2)) |
| **FAIL: any tour fails** | this plan stops. No G6 compile, preparation or registered run. There is no fourth round (P-209). Root-cause analysis, then the user decides the scope (P-210 (2)). A new executor or scope needs a new G6 draft |
| **Stopped or INCOMPLETE** | the user chooses: resume by hand, or abandon (P-210 (2), P-188 O-2). While that is open, G6 waits. **Abandoned = the same as FAIL.** Tours already recorded are reported but never counted as a pass |
| **INVALID or not checkable** | (`PROPOSAL`) treated as FAIL for G6 unless the user decides otherwise in a decision-log row |
| **PASS, then a controller file changes** | PR3 no longer counts as the pilot (P-210 (2)). G6 waits for a new pilot, which needs a user decision |

| G4 scored run | What it means for G6 |
|---|---|
| PASS and sign-off | preparation may start |
| **FAIL** | the plan stops as after a PR3 FAIL. From today's data this has a chance of at least 57 % (uniform prior) or 35 % (Jeffreys prior) even if PR3 passes (`INFERENCE`; clean tours only) |
| INCOMPLETE | G6 waits; abandoned = FAIL |

**In every case:** the "do not continue" line of 4.53 % (§5.3) stays as it is, whatever PR3 shows. The offline tools may be worked on. No G6
document quotes PR3's result before the verdict is accepted.

## 3. Can this plan close the gate? [OPEN V3-1]

`FACT`: under v2 a robot that never looks at the cube passes every hypothesis, so v2 cannot close G6 (G-31, P-202). Three routes are
compared in `N1_ROUTES_TO_A_G6_PASS.md`.

**Recommended (`PROPOSAL`): route 1.** The scramble X is shown on the stickers of a second, visual copy of the scene; the physics model stays
as signed off. A camera reading of the start is the only state the solver and the planner get. The registered stages S and R start only
after G5 is signed off. Preparation runs do not need a camera (G-14, P-215).

| Gate item | v2 design (routes 2 and 3) | Route 1, after G5 |
|---|---|---|
| 1 legal scrambles, independent source | yes | yes |
| 2 observes, plans, executes by contact | **no**: nothing is observed | yes, if the plan uses only the reading |
| 3 everything traced | yes with the pose log (§4.3) | same, plus pictures and readings |
| 4 one uninterrupted, verified solve of a nontrivial scramble | only as "colour-solved (recoloured start)" | yes: stage R, first attempt, both scorers and the pose check agree |
| 5 registered distribution | yes, as k of N | yes |
| Pass line | **no** | yes in simulation; the user signs |

**Which boxes may be ticked for which result (route 1):**

| Stage S (10) | Stage R (30) | Items that may be ticked |
|---|---|---|
| 0 passes | not started (G-29) | 1, 3. G6 not passed |
| 1 or more | first 10 all fail, stopped | 1, 2, 3, 5 with 0 of 30. Item 4 not met. G6 not passed |
| 1 or more | 0 of 30 | the same |
| 1 or more | 1 or more, but none on a first attempt | the same; item 4 not met |
| 1 or more | 1 or more on a first attempt | 1 to 5. The user decides on the sign-off and sees k of N. No rate is claimed |

Item 3 needs complete records. An INVALID run ticks nothing. Under routes 2 and 3 items 2 and 4 and the pass line stay open in every row.

**Wording.** v2 §3.5 stays mandatory as long as the scramble exists on paper only, with one correction: the runtime gets the planned turns
and never the scramble X (`FACT`, adapter code; same rule as G5 draft v2.1 §2.5). The stored sentence "the executor receives X" is wrong and is
corrected with V3-1. For route 1 (`PROPOSAL`): "In simulation, two arms solved k of N registered random scrambles by contact. The scramble was
shown by sticker colours at set-up, not made by the robots. The start state came from cameras." Every claim also carries "(c1 one-layer
receives only, narrowed after PR2)" (P-211 (b)).

## 4. System, tasks and data

### 4.1 Stages

| Step | Content | Counts for the result? |
|---|---|---|
| S1 part 1 | compile only: the 10 prepared short plans **and 2 long plans** [OPEN V3-7]. All must compile | no |
| S1 part 2 | 3 short solves (10-move scrambles, about 50 operations), then one bitwise re-run | no |
| S3b | long solves (random state, about 100 operations), at most 3, stopping at the first pass [OPEN V3-4] | no |
| P | 3 to 5 short solves with the final tools; under route 1 with camera readings | no |
| **Stage S** | 10 registered short solves + 1 re-run | yes |
| **Stage R** | 30 registered solves of random states + 1 re-run [OPEN V3-9] | yes; gate items 4 and 5 |

- **S2 is dropped.** It ran 12 operations through a command line that by-passes the G6 adapter. PR2 tours already ran 22 to 32 operations
  through that code. The first solve of S1 part 2 replaces it. This changes G-13 (P-215) and frees the G4 seed it would have used.
- **Order:** S before R. R starts only if S has at least one pass (G-29, P-202).
- **100 solves in stage R** remain a target of the gate text, not a plan: 27 days at quiet speed, 52 days at 1.9 times slower.

### 4.2 Unchanged from v2

Executor: the signed-off G4 controller, hold c1 (v2 §2, §3.2). Solver, planner, redraw rule (v2 §3.3). Seeds 52000-52999 and draws
752000-757999 (v2 §3.4). Independent re-scorer (v2 §7.5). Bitwise re-run of one trial per stage (v2 §7.6). Storage (v2 §7.8). Exact intervals (v2 §6.1).
**Seed registry [OPEN V3-10]:** only 52000-52099 are listed as reserved in `seed_audit.py` today. List the whole block 52000-52999 now.

### 4.3 Saved data: the poses of all pieces [OPEN V3-2]

- `FACT`: today a record keeps the state only as labels. Nobody can recompute it.
- `PROPOSAL`: the G6 adapter saves the pose of every piece at the start, before and after every turn and at the end. Separate code recomputes the
  state and compares all labels (`POSE_LOG_PATCH/README.md`; patch ready, not applied, 20 tests without MuJoCo).
- **No G4 file changes, and the G4 freeze does not wait for this.** The cost is about 0.2 MB for a long solve.
- A solve counts only if both scorers **and** the pose check agree. A disagreement gives RERUN_REQUIRED.
- `ASSUMPTION`: saving the poses does not change the tour. Tested once in S1 part 2: the re-run is made without the pose log, and trace and
  signals must be equal bit for bit.

## 5. Criteria, denominator and stops

### 5.1 One solve

Pass criteria as v2 §5.1, plus the pose check. Failure reasons and verdict states as v2 §5.3 and §5.4.

### 5.2 Which trials count [OPEN V3-6]

- **k of N per stage, never pooled.** N is the number of registered trials. A trial that fails, leaves no record or never starts is a failure (G-27).
- **Restarts.** An interrupted trial has no record and runs again from the start when the run is resumed. A run may have up to six starts. So
  the same trial can run up to six times. v2 §7.3 said that such a trial is a failure; that is true only once the run has ended.
- **Two counts are reported side by side:** k (passes on any start) and k₁ (passes on the first attempt). Interval for both.
- **Gate item 4 may be claimed only from a solve that passed on its first attempt.**
- `INFERENCE`: if solves repeat exactly, a restart cannot change the outcome. That is an `ASSUMPTION` at this length until the first re-run.
- **Several lists.** A later block with new seeds is always reported together with every earlier block. All preparation solves (S1, S3b, P) are
  reported with their number of passes, whatever it is.
- **Rule G-24 (iv) b** (a substitute for a re-run trial without a record): built, reviewed twice, changes C1 to C3 made, switched **off**
  (`g6_rerun.py:110`). While it is off, a chosen trial without a record keeps stage S from becoming final, and stage R cannot start. It must
  be decided before the freeze **[OPEN V3-8]**. Recommended: switch it on.

### 5.3 Stops

| Stop | Rule | Status |
|---|---|---|
| S1 | no larger stage if more than 4.53 % of all operations in S1 part 2 fail (3 × PR2's 4 of 265) | P-215 |
| Before stage R is registered | at least one of at most 3 long preparation solves (S3b) passes; otherwise the user decides | **[OPEN V3-4]** |
| Before stage R starts | at least one pass in stage S | G-29, P-202 |
| **Inside stage R** | **if the first 10 solves all fail, stop.** The other 20 count as failures, so the rule can never raise the result | **[OPEN V3-4]** |

What the stops do at different true failure rates per operation (`INFERENCE`: independent operations, exact binomial):

| True rate | Pass chance, long solve | S1 stops (150 operations) | No pass in 3 long solves | Stage S has no pass | First 10 of stage R all fail | Expected passes in 30 |
|---|---|---|---|---|---|---|
| 0.35 % | 70.4 % | 0 % | 3 % | 0 % | 0 % | 21.1 |
| 1.51 % (PR2, all holds) | 22.2 % | 1 % | 47 % | 0 % | 8 % | 6.6 |
| 2.10 % | 12.2 % | 4 % | 68 % | 1 % | 27 % | 3.7 |
| 3.82 % | 2.1 % | 35 % | 94 % | 22 % | 81 % | 0.6 |
| 5.17 % (D10) | 0.5 % | 66 % | 98 % | 48 % | 95 % | 0.2 |

The review asked for one passing long solve. One attempt alone would stop a system with the PR2 rate in 78 % of cases, so up to three are allowed
here. At that rate the rule still stops 47 % of the time. That is the price: such a system would pass only about 7 of 30.

## 6. Machine time

### 6.1 All stages in one table

`INFERENCE`. Simulated time per solve from the operation counts of 30 short and 20 random planned states: 980 s (short), 1,942 s (long).
Quiet = 0.0837 simulated seconds per second. The PR2 tours ran at 0.061 on average and never at the quiet speed. One tour at a time.

| Step | Quiet speed | 1.9 times slower |
|---|---|---|
| One short solve / one long solve | 3.3 h / 6.4 h | 6.2 h / 12.2 h |
| S1 part 2: 3 short + 1 re-run | 13 h | 25 h |
| S3b: 1 to 3 long | 6 to 19 h | 12 to 37 h |
| P: 3 to 5 short | 10 to 16 h | 19 to 31 h |
| **Preparation together** | **29 to 49 h (1.2 to 2.0 days)** | **56 to 92 h (2.3 to 3.8 days)** |
| Stage S: 10 + 1 re-run | 36 h (1.5 days) | 68 h (2.8 days) |
| Stage R: 30 + 1 re-run | 200 h (8.3 days) | 380 h (15.8 days) |
| **Registered runs together** | **236 h (9.8 days)** | **448 h (18.6 days)** |
| **Everything** | **265 to 284 h (11.0 to 11.8 days)** | **503 to 540 h (21.0 to 22.5 days)** |
| Saved if the first 10 long solves fail | 129 h | 245 h |

At the average PR2 speed everything takes 15.1 to 16.2 days.

**Compiling comes on top** (24.2 to 32.2 CPU-seconds per operation; not measured on a busy machine):

| Plans | CPU-hours |
|---|---|
| S1 part 1: 10 short + 2 long | 4.7 to 6.3 |
| Preparation: 6 to 8 short, 1 to 3 long | 2.7 to 6.3 |
| Stage S: 10 | 3.4 to 4.5 |
| Stage R: 30 | 20.0 to 26.7 |
| **Together** | **30.9 to 43.7** |

**Not in these tables:** all G4 work; G5 (its draft names 115 to 151 h for the closed-loop runs alone); pictures, readings and extra arm moves for a
second view under route 1; failed starts and waiting for memory.

### 6.2 Caps [OPEN V3-5]

- **Principle:** a slow machine must not turn into failed solves. In v2 a cap sized for 30 long solves at the old "busy" speed would have let
  only 23 of them start at 1.9 times slower; 7 would have counted as failures.
- **Block cap = number of trials × time per solve at the slowest accepted speed (1.9 times slower):** 62 h for stage S, 367 h for stage R. To be
  recomputed from the times measured in S1 and S3b. With this cap every trial starts, if the machine is not slower than that.
- If the cap still stops the run, never-started trials stay failures in k of N (strict rule kept), and **passes over started trials** are
  reported beside it with the reason "machine time". The user is told before the verdict is read.
- S1 compile 9 CPU-h, S1 and S3b together 60 h (G-11, P-215). **New compile caps:** 9 CPU-h for preparation plans, 40 CPU-h for registered plans.
- Time limit inside one solve: flag only during preparation; decided before the freeze from the measured times (G-32).

### 6.3 Running beside another program [OPEN V3-3]

`FACT`: P-201 (3) allows one MuJoCo job at a time. P-218 makes an exception for PR3 only. The user will not stop the other project. The S1 plan
(rule S-8) forbids a start beside any other MuJoCo job; the code only looks for this project's own programs. So by the text nothing can start.

`PROPOSAL`: a decision-log row for G6 like P-218:

1. G6 steps may run while the user's other project runs. No second job of **this** project runs at the same time.
2. Before each solve the free memory must be at least the solve's expected peak plus 2 GB (as in the code). Otherwise it waits, up to 6 hours.
3. Times are planned for 1.9 times slower and reported as "measured on a shared machine".
4. S-8 is reworded to match. If the slowdown is larger than 1.9, the run is not stopped, but the user is told and the cap is recomputed
   before the next stage.

`INFERENCE`: no pass criterion uses wall time, so sharing changes when a solve ends, not how. Running out of memory is the real risk: it leads to
restarts (§5.2). One exception: the solver has time limits in seconds, so a slow machine can give a longer solution. The recorded
solution is the one that counts, and it is fixed before the tour.

## 7. How likely is success? (`INFERENCE`; no claim rests on it)

Assumed: operations fail independently, at one rate. Data: PR2's one-layer tours, 0 failures in 141 operations. First column of
numbers: exact one-sided 95 % upper limit of the failure rate.

| Moment | Failure rate at most | Short solve passes with at least | Long solve passes with at least |
|---|---|---|---|
| today (0 of 141) | 2.10 % | 34.4 % | 12.2 % |
| after a PR3 pass (0 of about 282) | 1.06 % | 58.6 % | 34.9 % |
| **when G6 may start: PR3 and 20 clean scored tours (0 of about 846)** | **0.35 %** | **83.7 %** | **70.4 %** |

- **The last row is the one that applies when G6 starts.** v2 stopped at the middle row and was too pessimistic for that moment.
- **But G6 may never start.** Seen from today, PR3 passes with 33 % (uniform prior) or 58 % (Jeffreys prior). PR3 and the 20 clean tours both pass
  with **14 % or 38 %**; the fault tours lower this further (P-211 (c): 11 to 13 % with the uniform prior). Almost all the risk lies in G4.
- **Data that point the other way.** In D10, with an older controller, the one-layer hold was the *worse* one: 4 of 64 operations failed against
  2 of 52. The 30 one-layer turns of PR2 reach 1.56° of core rotation; the limit is 2.0°. So the clean record has little margin. The review's rough fit
  gives 0.3 to 1.8 % per turn above the limit.
- No tour was ever longer than 32 operations. Anything that gets worse with length is not in these numbers.
- **Quoting rule** (U-3, P-215): the one-sided limit first, then the ranges for both priors, never a single success figure. Name the moment.

## 8. Corrections to v2 (N11)

1. The executor never receives the scramble X. v2 §3.5 and `recolour.py:66` say it does.
2. `s1_compile.sh:64` checks the PR2 marker file, which exists, so this guard protects nothing. Do not point it at PR3's marker
   either (§2). It must check the G4 sign-off (the freeze pin file). To be changed before S1; until then the launcher is not used.
3. Line numbers: v2 §7.6 cites `g6_rerun.py:91` for the severity rule and `:92` for the tolerances. Correct: 97 and 98.
4. v2 says in five places that rule G-24 (iv) b still waits for a review. Both reviews are done (§5.2).
5. `G6_FOR_THE_USER.md` calls G-24 (iv) open in one table and decided in another, and leads with a success figure from D10. To be rewritten when V3-1 is decided.
6. P-217 and P-218 are later than v2 and are used here.

## 9. Decisions for the user

"Recommended" is my proposal. Rows that change an approved row (P-215) say so.

| Id | Question | Recommended | Needed before |
|---|---|---|---|
| **V3-1** | How can G6 be passed? Scramble on the stickers and camera reading; design as it is; or a narrower result | the first, with registered runs after G5. Changes G-1 (P-215) and later the statement of G-31 | any work on the camera part; the freeze |
| **V3-2** | Save all piece poses, and what a disagreement means | yes, in G6 only; RERUN_REQUIRED. G4 stays as it is | S1 part 2. **Not** needed for the G4 freeze |
| **V3-3** | May G6 run beside the other project? | yes, with the four conditions of §6.3 | S1 |
| **V3-4** | Two new stops for stage R | both | the freeze; the S3b rule before S3b |
| **V3-5** | Caps sized for 1.9 times slower; compile caps | yes | the freeze |
| **V3-6** | First attempts counted separately; item 4 only from a first attempt | yes | the freeze |
| **V3-7** | Drop S2, add 2 long plans to S1. Changes G-13 (P-215) | yes | S1 |
| **V3-8** | Switch on G-24 (iv) b | yes | the freeze |
| **V3-9** | 10 short and 30 long registered solves, or fewer | 10 and 30; confirm with the measured times | the freeze |
| **V3-10** | Reserve seeds 52100-52999 in the registry now | yes | now |
| **V3-11** | If PR3 fails or is abandoned: what happens to G6 (U-5) | nothing runs; the G4 scope is decided first | PR3's result |

**Waiting for others, as in v2 §9:** G-9 (seed and retry route, at G4 sign-off), G-33 (freeze commit), the memory gate (PR3's memory use and block P),
G-32 (time limit inside a solve), W-1 to W-3, and one approval row for each machine run.

## 10. Still to be built or shown

1. Pose log: apply, wire into the verdict, run the old test suites, first bitwise check.
2. k₁, passes over started trials, the stop after 10 failures and the S3b rule: not in the code yet.
3. Route 1: start reading, painted camera model, second view, wording (`N1_ROUTES_TO_A_G6_PASS.md`). The second view is the largest unknown.
4. The S1 launcher guard (§8 item 2). The registry entry (V3-10).
5. Everything listed in v2 §10 that is not named here.

## 11. Limits to be stated with any result

As v2 §12. In addition: simulation only; the scramble is shown by colour, not made by hand or robot; one-layer receives only; both scorers and the
pose check were written by the same team; the poses come from the simulator itself; the time figures come from a shared laptop.
