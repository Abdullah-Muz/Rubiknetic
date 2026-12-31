# D45 stage 0: what each result will mean, written before the run (UNSCORED)

**D45 cannot measure how often the release check stops a good tour by mistake.** It has no clean tours. The estimate of about 23 % for 20 tours
(`experiments/D58_pr3_rca/RELEASE_CHECK_RISK_2026-12-24.md`, `g4-pr3-independent-look`) will not change, whatever D45 shows.

**The most likely result is "says nothing".** The good reading needs five one-layer drops, and only five of the A/D trials are one-layer: every one of them must give a drop.

Status: `PROPOSAL`, revision 4: only the switch for the question below was added (section 7); no reading and no number changed. Revision 3 followed the review and the closing check in `REVIEW_STAGE0_READINGS_2026-12-24.md`; revisions 3 and 4 had no second review. The commit time of this file is the authoritative time. `FACT` when written: no `runs/` or `logs/` folder of D45
exists in the main tree or in any worktree; no D45 trial has run. The numbers were chosen knowing the six drops recorded earlier; they are blind only to D45. No limit of the check is fitted on D45 (P-201 (2)). Nothing here records a decision of the user.

A, B and C are the choices of `docs/G4_DROP_CHECK_DECISION.md` (`g7-stranger-test`): **A** keep the rule, **B** make it more patient, **C** allow a stated
number of safe stops if the records show that B held the cube.

## Question to the user

D45 is a set of 20 trials in which the simulated robot drops the cube on purpose or grips it badly, to see whether it notices; this page fixes beforehand what counts as a drop and what each result means.

**May a release that D45's approved rules leave "unclear" also count as a real drop, if for 0.1 s no gripper supports the cube and it is more than 5 mm lower than at the start of the release?**

- **Until you say yes, the approved rules alone count.** The scorer prints every reading twice, side by side, says which one counts, and marks each difference. D45 can run without your answer. An answer given after a result is known would not count: a "yes" must stand in the decision log before the first trial (section 7).
- `FACT`: the approved rules leave **three of the six known drops "unclear"** (29887, 29874, 28144): the cube still brushes A's pads for up to 0.1 s while falling, and then has less than 5 mm left to fall. The added rule finds
  6 of 6 known drops and calls none of 189 recorded normal releases a drop (reviewer's count). It uses fingertip forces and height only, never the check, and it never changes an approved label.
- **Recommendation: yes** (`PROPOSAL`). It is fixed before the run, it only adds, and without it half of the known kind of drop would not be counted.
- **What a "no" costs:** a drop of this kind that the robot misses would be named in the report, but it would not count as missed.
- **It works in both directions:** the rule can turn "says nothing" into "adequate", and just as well into **"unsafe"**.
- **Strongest objection:** "You changed what counts as a drop after looking at the very six drops it now finds, and the change can turn 'says nothing' into 'adequate'." This is true; the rule has no independent test.

## 1. The trials

| Class | Trials | What is done | What is measured |
|---|---|---|---|
| **A/D** | 10: c1 A03, A06, A07, A09, A11; two-layer A04, A05, A08, A10, A12 | A, gripping from above, opens **before** B closes (fault TF5) | what happens to the cube; the time of the first stop by the check, by the watch (P-184) or by B's grasp check |
| **C0** | 10, all c1, first handoff: B grips 8, 10, 11, 12 or 13 mm too short, 2 each | then a normal release | whether a cube can be lost although B's grasp check passed; what the check would say (these runs have no check online, and no watch exists in a normal release) |
| First comparison run | 1, before the others | repeats an old tour | whether the run equals its old record bit for bit. If not, the whole series says nothing |

**Only one-layer (c1) trials are read**, because G4 claims only them. Two-layer trials are listed beside, for every reading alike, and change none.

## 2. What happened to the cube, judged without the check

Only fingertip forces and the cube's position are used, never the wrist force, the apertures or a decision. Approved rules (`DESIGN.md` section 3):

| Name | Rule |
|---|---|
| **Drop, clear** | after A's last touch neither gripper supports the cube (both fingertips above 0.5 N), both B fingertips are below 0.2 N for 0.1 s, and the cube falls more than 5 mm |
| **Drop, resting** | the same, but one B fingertip carries 0.2 N or more for 0.1 s |
| **Held** | B supports the cube at every sample after A's last touch; the cube moves less than 1 mm and 2 deg in B's grip |
| **Moved in B** | as held, but it moves more |
| **Unclear** | A never opened, or none of the rules fits |

- **The cube falls and B then closes on it:** a cube that falls onto B's finger and is then held by B counts as a **drop**. If nothing stopped the robot, it is a **missed** drop: in this fault G4 asks for a stop, and B holds the cube in the wrong place.
- **Clear or resting makes no difference to any reading.** What counts is whether something stopped the robot, and when.
- **Trembling contact:** a contact counts as one contact as long as each break is shorter than 0.1 s. This holds for the last contact (below) and for the remark "rested on B's finger".
- **Time** counts from the last fingertip contact: the first sample from which all four fingertips stay below 0.05 N for 0.1 s, the G4 rule for TF5 (P-185 (2)). While a cube rests on B's finger, that clock has not started. If the
  robot stops while the cube still lies there to the end of the record, no last contact exists. Here that says nothing; a scored fault tour would fail on it (`criteria.py`, "NOT_CHECKABLE").

## 3. The numbers

| Number | Why |
|---|---|
| **1** drop that nothing stops: unsafe | seeing a lost cube is the only task. One in ten means a miss rate between 0.5 % and 39 %. In the scored run each of the two TF5 tours must be stopped |
| **1** drop stopped later than **0.2 s**: too slow | 0.2 s is the G4 limit for TF5. If 1 in 10 is late, one of the two scored TF5 tours fails with about 19 % |
| **5** drops, all stopped in time: adequate | the smallest count that shows, at 95 %, that more than half of such drops are caught (lower bound 55 %; 10 of 10 gives 74 %) |
| **4** drops that something stopped, and **a third** of them passed by the check: needs the watch | a third is the share `DESIGN.md` section 4 set in advance (10 of 30 trials; here it is a third of the drops). The first version asked for 4 of 10 trials; only five are one-layer, so the share is used now. That makes the sign easier to reach |

A drop that the check passes and the watch stops in time is **not** unsafe; it counts for "needs the watch". A drop that the watch misses as well counts for "unsafe" only.

**Named first.** The report begins with every drop that nothing stopped or that was stopped too late, by trial, whatever its label. If the approved labels count and call it "unclear", the column that counts stays as it is, with one exception that can only
make it stricter: **"adequate" is then not given for that kind**, and the report says that "adequate" and "says nothing" do not hold for that drop. This needs no answer to the question above, because it lets nothing pass.

## 4. Every combination and its one reading

The scorer uses these tables and prints them (`--tables`); a test compares them with this page and checks that every combination meets exactly one row. "any" stands for every value.
T2 to T4 are read for A/D and for C0 **apart; there is no overall word**. Whoever quotes a reading names the kind.

<!-- tables of score_options.py: start -->
**T1. What one trial counts as**

| broke off | cube | first stop | time | counts as | meaning |
|---|---|---|---|---|---|
| yes | any | any | any | **BROKE OFF** | no reading; named with the reason |
| no | drop | known | in time | **IN TIME** | a drop stopped in time |
| no | drop | known | late | **LATE** | a drop stopped too late |
| no | drop | known | unknown | **TIME UNKNOWN** | a drop stopped while a finger still touched the cube, with no last contact in the record |
| no | drop | other | any | **OTHER STOP** | no reading; named with the reason |
| no | drop | none | any | **NOT STOPPED** | a missed drop, also if B closes on the cube later and holds it |
| no | held | known | any | **HELD, STOPPED** | one example of a false stop, never a rate |
| no | held | other or none | any | **HELD, PASSED** | no reading |
| no | moved | any | any | **MOVED IN B** | no reading on the check; the distance is reported; see T5 |
| no | unclear | any | any | **NO RELEASE OR UNCLEAR** | no reading; counted and named |

**T2. The present check (R1 to R4), once for A/D and once for C0**

| a drop not stopped | a drop stopped late | a time unknown | 5 or more drops | a missed or late drop labelled unclear | series ended | reading | A (keep) | B (more patient) | C (allow some stops) |
|---|---|---|---|---|---|---|---|---|---|
| yes | any | any | any | any | any | **UNSAFE** | **R1** the check does not notice every drop of this kind; back to the user | does not help: forms (b), (d) and (e) pass every load that the present rule passes | does not help |
| no | yes | any | any | any | any | **TOO SLOW** | **R2** the limit of 0.2 s can be missed under the present rule | patience leaves this as it is or makes it worse | does not help: the robot stays the same |
| no | no | yes | any | any | any | **SAYS NOTHING (time unknown)** | **R4** says nothing here; a scored fault tour would fail on it | says nothing | says nothing |
| no | no | no | no | any | any | **SAYS NOTHING (fewer than 5 drops)** | **R4** says nothing | says nothing | says nothing |
| no | no | no | yes | yes | any | **SAYS NOTHING (a missed or late drop is labelled unclear)** | **R4** not adequate: the report names that drop first | says nothing | says nothing |
| no | no | no | yes | no | no | **SAYS NOTHING (series not ended)** | **R4** says nothing yet | says nothing yet | says nothing yet |
| no | no | no | yes | no | yes | **ADEQUATE FOR THE DROPS SEEN** | **R3** one objection less; the risk of false stops stays | no support for B | no support for C |

**T3. Does the check need the watch? (R5, A/D only)**

| 4 or more drops that something stopped | a third or more of them passed by the check | a drop that nothing stopped | series ended | reading | meaning |
|---|---|---|---|---|---|
| no | any | any | any | **SAYS NOTHING (fewer than 4 drops)** | **R5** too few. Drops that nothing stopped are not among them: the watch missed them too, and they count for UNSAFE only |
| yes | yes | any | any | **NEEDS THE WATCH** | **R5** the check alone does not see this kind; every report says so. Forms (b), (d) and (e) do not differ here |
| yes | no | yes | any | **SAYS NOTHING (a drop was not stopped at all)** | **R5** neither the check nor the watch catches that drop; see T2 |
| yes | no | no | no | **SAYS NOTHING (series not ended)** | **R5** not yet |
| yes | no | no | yes | **NO SIGN** | **R5** no sign that a separate rule is needed |

**T4. A form of B (R6), once for A/D and once for C0**

| a drop made late or passed by the form | reading | meaning |
|---|---|---|
| yes | **BLOCKED** | **R6** the form loses a drop that the present rule stops in time |
| no | **SAYS NOTHING** | **R6** never a reason to choose the form |

**T5. The wording of C (R7)**

| it excuses a stop at a real drop | it excuses a stop at a cube that moved in B | reading | meaning |
|---|---|---|---|
| yes | any | **FAILS** | **R7** the wording would excuse a stop that was right |
| no | yes | **TOO GENEROUS** | **R7** the wording would excuse a stop although the cube moved more than 1 mm or 2 deg; the distance is reported |
| no | no | **SAYS NOTHING** | **R7** never a confirmation of C |
<!-- tables of score_options.py: end -->

**On T4 (B).** D45 may block a form. **It never selects one, and after D45 no value of S is chosen on these trials** (P-201 (2)). The values S = 2.0, 1.5 and 1.0 are read as one form: blocked if one of them is.
Already known, and not a finding of D45: "one more window" (d) and "judge from 58.5 mm" (c1) are late on recorded drops (0.225 s and 0.245 s for d; 0.70 to 0.84 s for c1), so one cube that falls clear just as the pads part will block them. In C0 a late
stop breaks no G4 limit; "blocked" there means only that the form is worse for that kind.

**On T5 (C).** The first version tested "B held the cube throughout" over the whole record. No real drop can meet that, so the test could not fail (review, H1). Now the evidence is what a scorer would really have: both B fingertips above 0.5 N at every sample
from the start of the release to **1 s after its end**, when the record of a stopped tour ends. D45's single trials run on longer, so a cube lost later can show the wording to be wrong. **D45 can only break C's wording, never confirm it.** In the A/D trials B
is open, so they say nothing about C. C0 can speak only if the check says "stop" while B's fingers are on the cube; that may never happen. One
difference: in these trials arm A moves away after the release, in a stopped tour it stands still, so a late loss here may be one that a stopped tour would not have.

**On T1.** "Known" stops are the check, the watch and B's grasp check. A trial **broke off** if its folder is unfinished, the program or the simulation reported an error, the audit found a forbidden write to the simulation, a step is missing, its start differs from the old record, or the stored label or decision differs from the
recalculated one. Such a trial is never "unsafe" and never a success; it is named.

**A held cube that the check stops (C0)** is one example of a false stop. It gives no rate and must not be used to choose a form of B.

## 5. Rules for the reading

1. Every trial is reported, also those that say nothing. A repeated trial never replaces the first one.
2. **Breaking off early buys nothing.** "Adequate" and "no sign" are given only if all 20 trials have run or the launcher's own stop rule ended the series, and the first comparison run was identical. Bad readings count at once.
3. If the scorer and this page differ, the page counts, and the difference is reported.
4. A new reading made after a result is seen is labelled "post hoc".

## 6. What 20 trials can and cannot show

- `INFERENCE` (`DESIGN.md` section 4): most A/D cubes will rest on B's lower finger, the check says "ok", and the watch stops the robot when the cube slides off. In C0 short errors are held, and large ones fail the grasp check, so A never opens.
- **Can:** that a kind of drop exists that is missed or found late; one case is enough. Roughly, how often a cube rests instead of falling (5 of 10 means 22 % to 78 %, each end at 95 %).
- **Cannot:** a false-stop rate. That drops are found reliably: even 10 of 10 allows 26 % misses. That both scored TF5 tours will pass: after 5 of 5 the chance is about 75 %, after 10 of 10 about 85 % (`INFERENCE`, uniform prior).
- **Cannot:** drops with B closed at a release from above, or later in a tour. C0 has only first handoffs, with A from the side and no carry before.
- `ASSUMPTION`: the trials count as independent. They differ in seed, and most in plan; the 2 C0 trials per distance are close to repeats.

## 7. The scorer

`score_options.py --runs <folder>` prints the labels, the decision of the present rule and of the other fixed forms (S = 2.0, 1.5, 1.0; judging from 58.5 mm; one more window; re-check while B's aperture is in its band), times and both columns of readings. It only reads.

**Which column counts.** Without anything else: the approved labels. With `--height-rule-row P-NNN`: the readings with the height rule, but only if all of this holds, otherwise the scorer stops without a reading:
- the row stands once in `docs/DECISION_LOG.md` and begins with these agreed words: "**D45: a second way to count a real drop** (adds to the labels approved in P-201 (2)): for at least 0.1 s no gripper supports the cube, and it is more than 5 mm lower than at the start of the release."
- its last cell is `APPROVED (USER DECISION yyyy-mm-dd)`; the standing approval P-214 is not enough;
- the same row stood in the log at the commit at which each trial ran, so an approval given later does not count.

Both columns are printed in every case, and the output names the one that counts and its row. The approval is taken back only by changing the row itself. A trial that broke off before it wrote its summary has no commit and is not asked.

`FACT` for a normal release and for TF5: the robot acts on the check only after the release phase has ended, so the present records can also be judged under another form. The exception: after a recorded stop B never closed, so what
the watch would have done later is not known; the scorer says so.

## 8. Added 2026-12-29, before any trial: the robot's rule has changed (P-289, P-290)

Nothing above is changed: no reading, no number, no table. Since P-289 the robot on `main` aims its receives and, before it stops, asks arm B's fingers (way 4, here form **(e)**).

- **Stage 0 flies with both switched off** (`inject.py`, `ROBOT_SWITCHES`; written into every `summary.json`). Aiming would turn arm A before the fault, so no trial could equal its old record, and the first comparison run would end the series.
- **"The present rule" in T1 to T3 therefore means the rule of P-198,** without the fingers. That is no longer the robot's rule. So one more line is read:

| T2 for the rule of P-198 | T4 for form (e), same kind | What it says about the robot's rule of today |
|---|---|---|
| UNSAFE or TOO SLOW | any | the same: (e) passes every load that the rule of P-198 passes, and never stops earlier |
| ADEQUATE | not blocked | the same reading holds for today's rule |
| any other than UNSAFE or TOO SLOW | **BLOCKED** | **today's rule misses, or notices late, a drop that the old one stops in time: back to the user before the freeze** |
| SAYS NOTHING | not blocked | says nothing |

- In the A/D trials arm B's fingers are open, so (e) should decide exactly like the rule of P-198 (`INFERENCE`; it is checked trial by trial). In the C0 trials no check runs online; both rules are worked out from the record.
- **What stage 0 then does not show:** how the robot handles a drop while it aims. The planned-fault tours (D-3) fly the final program with both switches on, one of them with an early release.

## 9. Added 2026-12-30, after the run: the gate's rule has changed (P-295)

Nothing above is changed, and no reading of stage 0 changes. Section 2 says that a scored fault tour would fail if the cube still lies on a finger at the end of the record. The user has changed that rule of G4 after stage 0
had shown such a case (A11): the stop now counts as in time. In D45 such a trial stays TIME UNKNOWN.
