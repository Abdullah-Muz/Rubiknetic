# D45 stage 0: what each result will mean, written before the run (UNSCORED)

**D45 cannot measure how often the release check stops a good tour by mistake.** It has no clean tours. The estimate of about 23 % for 20 tours
(`experiments/D58_pr3_rca/RELEASE_CHECK_RISK_2026-12-24.md`, `g4-pr3-independent-look`) will not change, whatever D45 shows.

Status: `PROPOSAL`. The commit time of this file is the authoritative time. `FACT` when written: no `runs/` or `logs/` folder of D45 exists in the main
tree or in any worktree; no D45 trial has run. The numbers below were chosen knowing the six drops recorded earlier; they are blind only to D45. No
limit of the check is fitted on D45 (P-201 (2)). Nothing here records a decision of the user.

A, B and C are the choices of `docs/G4_DROP_CHECK_DECISION.md` (`g7-stranger-test`): **A** keep the rule, **B** make it more patient, **C** allow a stated
number of safe stops if the records show that B held the cube.

## 1. The trials

| Class | Trials | What is done | What is measured |
|---|---|---|---|
| **A/D** | 10: c1 A03, A06, A07, A09, A11; two-layer A04, A05, A08, A10, A12 | A, gripping from above, opens **before** B closes (fault TF5) | what happens to the cube; the time of the first stop by the check, by the watch (P-184) or by B's grasp check |
| **C0** | 10, all c1, first handoff: B grips 8, 10, 11, 12 or 13 mm too short, 2 each | then a normal release | whether a cube can be lost although B's grasp check passed; what the check would say (these runs have no check online) |
| Prefix check | 1, before the others | repeats an old tour | whether the run equals its old record bit for bit |

`ASSUMPTION`: a two-layer trial bears on the mechanism only. G4 claims one-layer (c1) receives, so the numbers in section 4 count c1 trials.

## 2. What happened to the cube, judged without the check

Only fingertip forces and the cube's position are used, never the wrist force, the apertures or a decision.

| Name | Rule |
|---|---|
| **Real drop, clear** | from A's last touch on, neither gripper supports the cube (both fingertips above 0.5 N), both B fingertips are below 0.2 N for 0.1 s, and the cube falls more than 5 mm (`DESIGN.md` section 3) |
| **Real drop, resting** | the same, but one B fingertip carries 0.2 N or more for 0.1 s |
| **Held** | B supports the cube at every sample after A's last touch; the cube moves less than 1 mm and 2 deg in B's grip |
| **Moved in B** | as held, but it moves more. Neither a drop nor held |
| **No release / unclear** | A never opened, or none of the rules fits |

**One addition, made before the run.** `FACT`: these approved rules leave **three of the six known drops "unclassified"** (29887, 29874, 28144). The cube
still brushes A's pads for up to 0.1 s while falling, and then has less than 5 mm left to fall. `PROPOSAL`: an "unclear" release also counts as a real drop if for 0.1 s no
gripper supports the cube while it is more than 5 mm **below its height at the start of the release**. This finds 6 of 6 known drops and 0 of
186 recorded clean releases (D10, PR2, PR3). It only adds to the approved rules and never overrules them; both labels are printed.

**Time** counts from the last fingertip contact (all four fingertips below 0.05 N for 0.1 s), the G4 rule for TF5 (P-185 (2)). While a cube rests
on B's finger, that clock has not started.

## 3. What is expected

`INFERENCE` (`DESIGN.md` section 4): most A/D cubes rest on B's lower finger, the check says "ok", and the watch stops the robot when the cube slides off. In
C0, short errors are held and large ones fail the grasp check, so A never opens. Many trials may therefore say nothing.

## 4. The numbers

| | If this happens | the present check is called | Why this number |
|---|---|---|---|
| **R1** | **1** real drop that nothing stops, or **1** clear drop that the check passes as "ok" | **unsafe** for that kind of drop | Seeing a falling cube is the check's only task. One in ten means a miss rate between 0.5 % and 39 %. In the scored run each of the two TF5 tours must be stopped |
| **R2** | **1** real drop first stopped more than **0.2 s** after the last contact | **too slow** | 0.2 s is the G4 limit for TF5. If 1 in 10 is late, the chance that one of the two scored TF5 tours fails is about 19 % |
| **R3** | at least **5** one-layer real drops, **all** stopped within 0.2 s, no R1 or R2 | **adequate for the drops seen** | 5 of 5 is the smallest count that shows, at 95 %, that more than half of such drops are caught (lower bound 55 %; 10 of 10 gives 74 %) |
| **R4** | anything else: fewer than 5 one-layer drops, or a time that cannot be determined | **says nothing** | too few to exclude a coin toss |
| **R5** | **4** or more of the 10 A/D drops pass the check itself and are left to the watch | the check alone does not see this kind; it needs the watch | the first count above the "10 of 30" that `DESIGN.md` section 4 set in advance as the sign for a separate rule |

R1 comes before R2, R2 before R3. R5 can come with any of them.

**For the choices:**

| | Result | Reading |
|---|---|---|
| **R6** (B) | a drop that the present rule stops in time is stopped later than 0.2 s, or passed, by a patient form: **1** is enough | that form is **blocked**: it buys fewer false stops with a broken G4 limit |
| | 0 such cases in at least 5 one-layer drops | **not blocked by D45**. This is not a reason to choose it |
| | fewer | says nothing |
| **R7** (C) | **1** real drop passes the test "B held the cube with both fingers throughout" | C's wording **fails**: it would excuse a stop that was right |
| | real drops with B closed exist and none passes | the wording held on these |
| | no real drop with B closed | says nothing. B is open in all A/D trials, so they pass this test by construction |

## 5. Every outcome

| Outcome | A (keep) | B (more patient) | C (allow some stops) |
|---|---|---|---|
| Prefix check differs | the whole series says nothing; it stops there | same | same |
| R1: drop missed because the cube rests on B and the watch does not fire either | the claim "drops are noticed" fails; back to the user as a new question | **does not help:** all listed forms pass a load of 0.11 N or more just as the present rule does | does not help; says nothing on C's wording |
| R1: clear drop passed as "ok" | as above | does not help, same reason | does not help |
| R1: drop with B closed that the check passes (C0) | a gap that `DESIGN.md` expected; must be stated. The scored fault tours contain no such case | does not help | only R7 bears on C |
| R2: a drop is stopped too late | G4's TF5 tours are at risk under the present rule | patience makes this worse or leaves it as it is | says nothing: C leaves the robot unchanged |
| R3 | one objection to A less. The risk of false stops stays | read R6 | read R7; the right stops C must not excuse are then real |
| R4 | says nothing | says nothing | says nothing |
| R5 with R3 | adequate only **together with the watch**; every report says so | says nothing: the forms do not differ there | says nothing |
| A held cube is stopped (C0) | one more example of a false stop, not a rate | says nothing, even if a form passes it: the example must not be used to choose | an example of the case C is meant for, not a rate |
| "Moved in B" | says nothing on the check, which only feels weight; reported as a mechanical finding | says nothing | the wording "held throughout" may be too generous; reported |
| No release, or unclear | says nothing; counted and named | same | same |
| The series stops early | the finished trials are read as they are; the numbers stay | same | same |

## 6. Rules for the reading

1. Every trial that ran is reported, also those that say nothing. A repeated trial never replaces the first one.
2. One-layer and two-layer trials are shown apart. A miss in a two-layer trial counts for R1 as a finding on the mechanism and is named as two-layer.
3. If the scorer and this page differ, the page counts, and the difference is reported.
4. A new reading made after a result is seen is labelled "post hoc".

## 7. What 20 trials can and cannot show

- **Can:** that a kind of drop exists that is missed or found late; one case is enough. How often, roughly, a cube rests instead of falling (5 of 10 means 22 % to 78 %, each end at 95 %).
- **Cannot:** a false-stop rate. That drops are found reliably: even 10 of 10 allows 26 % misses. That both scored TF5 tours will pass: after 5 of 5 the
  chance is about 75 %, after 10 of 10 about 85 % (`INFERENCE`, uniform prior).
- **Cannot:** drops with B closed at a release from above, or later in a tour. C0 has only first handoffs, with A from the side and no carry before.
- `ASSUMPTION`: the trials count as independent. They differ in seed, and most in plan; the 2 C0 trials per distance are close to repeats.

## 8. The scorer

`score_options.py --runs <folder>` prints labels, the decision of the present rule and of six other forms, times and the readings R1 to R7. The forms are fixed: S = 2.0, 1.5,
1.0; judging from 58.5 mm; one more window; re-check while B's aperture is in its band. It only reads.
`FACT` for a normal release and for TF5: the robot acts on the check only after the release phase has ended, so the present records can also be judged under
another form. The exception: after a recorded stop, B never closed, so what the watch would have done later is not known; the scorer says so.
