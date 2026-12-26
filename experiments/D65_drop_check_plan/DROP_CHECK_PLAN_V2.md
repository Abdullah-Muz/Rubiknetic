# G4's false drop alarm: what to do about it (version 2)

**`PROPOSAL`, 2026-12-26. UNSCORED, offline. Nothing is decided, no answer of the user is recorded, no program of the robot was changed.** Replaces `DROP_CHECK_PLAN.md` after the independent reading `c6523dca` ("sound and honest", changes needed); read again in `c8142bf4`; its corrections are made here and have not been looked at. Numbers: `drop_rules.py`, `whole_way.py`, `results/`. Section 11 answers the reading.

## 1. In short

1. **If aiming succeeds and the user allows a new practice round, one repair should ride along (way 4):** before the robot stops with "dropped", it asks arm B's own fingers whether something is between them.
2. **It costs about 7 more machine-hours.** The drop test D45 is due before the freeze in any case (P-198), and the round is needed for aiming anyway.
3. **The practice round will hardly test it:** the new part would act in about 12 of 100 rounds.
4. **If aiming does not succeed: no round for the check alone, it brings no gain.** I then recommend leaving the check as it is and saying the risk beforehand.

## 2. What the check does wrong

After arm A lets go, arm B's wrist must feel the cube's weight. If it does not, the robot stops: "drop suspected".

**Chance of at least one false alarm in the scored run** (`INFERENCE`, from 15 tours, P-227):

| Counted | Chance |
|---|---|
| the 20 clean tours | **about 23 %, anything from 0 to 53 %** |
| **with the ten fault tours,** which a false alarm before the fault fails too (counted as 4 full tours, because most end at their fault) | **about 27 %** (33 % if all ten counted in full) |

- **It hangs on one release.** Without s28166, handoff 13, the 23 % would be 4 %. The 0 is too low, because that release did happen; the 53 % may be too low as well, because nothing worse than the seen releases is in it.
- **Where:** all 10 low loads came directly after a carry (10 of 75 such releases, 0 of 65 others). There the cube lies more crooked in arm A's hand, and A's fingers help to carry a moment longer.
- **Missed drop:** one of six recorded drops (28143) passed the first look, because the cube lay on arm B's open finger. A second watch stopped the robot 0.04 s after it fell off, which counts as in time. No way below repairs this.
- **Not known:** how often releases worse than the seen ones occur; whether aiming makes the alarm rarer or more frequent.

## 3. The four ways

**All numbers on recorded data are SEEN DATA:** D10 shaped the present rule, round 3 raised the question. They can throw a form out, not prove one.

| | False alarm in 20 clean tours, recorded data | Real drops, six recorded | What changes | Round 3 and the claim | Extra machine-hours |
|---|---|---|---|---|---|
| **1. Leave it** | 23 % (27 % with the fault tours) | 5 noticed at once, 1 by the watch | nothing | round 3 stays the base | 0 |
| **2. Allow one false alarm** in the 20 clean tours | two or more: 3 % (up to 17). **A false alarm in a fault tour still fails** | as 1 | scoring only: `criteria.py`, `verdict.py`, `verify_g4.py`, the plan text; the rule "every stop fails a clean tour" (P-183 D4) | round 3 stays. **Weaker claim:** "at least 19 of 20, one false alarm allowed" | 0 |
| **3. One more look** before every stop | **0 % on these releases; not a rate** | the same, each 0.15 s later; 2 of 6 then later than 0.2 s (both single handoffs, never judged by that limit) | `seq_tour.py`, and the copies of the rule in `criteria.py`, `verify_g4.py`, `D36/round2.py`, three test files, plan text | round 3 no longer counts (P-210 (2)); new round (P-209); P-211 (a), P-212 (5) and P-198 must be changed | proof runs about 7; round with plans 27 to 31 |
| **4. Ask arm B's fingers** | **0 % on these releases; not a rate** | exactly as 1: in all six arm B's fingers were open | as 3 | as 3 | as 3 |

**What "0 %" is worth.** None of the 122 releases of rounds 2 and 3 troubles ways 3 and 4. That says nothing about releases of a new kind. **By count alone, up to 18 % of tours could hold a release that troubles way 4** (none in 15 tours, 95 % bound). What speaks for way 4 is the time in reserve: the load was back above the limit after 0.20 s at the latest, and way 4 waits up to 0.6 s.

**What way 4 does.** If the load is low and flat, but arm B's finger sensor stands at the width of a cube (54.68 to 56.18 mm, the band of its grasp check), it looks again, at most until 0.6 s; then it stops as today. It never says "all well" to an empty load.
**Its price:** for a cube lost while the fingers stay at its width, the written time of the alarm would be up to 0.45 s later. **The robot itself would not react later:** it acts on the check only when the release is over, 1.3 to 2.2 s after arm A's fingers part (all 140 releases).

**Would the fingers tell a held cube from a lost one?**
- `FACT`: arm B keeps pressing. In all 140 releases its width was 55.03 to 55.40 mm.
- `FACT`: a loss with closed fingers was recorded once, with **arm A** (D10, s28149, third carry). The width left the cube's band 0.12 s **before** the last touch, and the hand ended at 4.4 mm. The fingers gave the loss away early. For arm B such a loss was never recorded.
- `FACT`: a constant error of the sensor between -0.3 and +0.75 mm changes nothing. From about -0.5 or +1 mm on, way 4 slowly becomes today's rule: no protection, but no new danger. The simulated sensor has no error at all; a real one would.

**Why not simply a gentler limit** (1.5 instead of 2.5 N/s)? It gives 3 %, but the number would be chosen after seeing the release it has to pass.
**Why way 4 is not just a fit to round 3:** D43 listed it as "C2a" on 2026-12-12, before rounds 2 and 3.

**The 23 % hangs on small changes, in both directions.** A thought experiment (`ASSUMPTION`): arm A's fingers help for a shorter or longer time than recorded.

| Help lasts | Present rule, 20 tours | without s28166 handoff 13 | s28166 handoff 13 alone |
|---|---|---|---|
| 0.75 times | 0 % | 0 % | 0 % |
| 0.9 times | 2 % | 2 % | 0 % |
| as recorded | 23 % | 4 % | 16.5 % |
| 1.1 times | 65 % | 7 % | 72 % |
| 1.25 times | 80 % | 22 % | 100 % |

So the lesson is not "it is probably worse", but "nobody can say it closely, and most of it is one release". Ways 3 and 4 stay at 0 % in all five rows. Way 4 fails only when the help is both much longer and stronger (twice and 1.5 times: 74 %).

## 4. An honest test on new data

| Test | What it can show | Hours |
|---|---|---|
| **The ten aiming tours** (P-260), read after their committed report | whether ways 3 and 4 leave a held cube alone, on tours nobody has seen. **The rule is fixed: `READING_RULE_TEN_TOURS.md`, in the log as P-269.** Words: HOLDS ON THESE TOURS, DOES NOT HOLD, NOT TESTED. In about 3 of 4 cases ten tours like the past ones hold a release that tests the ways (reviewer's estimate) | 0 |
| **D45, 10 trials with a too short grip** | they can **block** way 4 or the wording of way 2; one counterexample is enough. **"Not blocked" is no evidence for them:** the trials are first handoffs only, arm A comes from the side, there is no carry before, and probably none loses a cube after a passed grasp check | part of D45 |
| **D45, 10 trials in which arm A lets go too early** | whether the present check notices such drops. Way 4 cannot differ here (fingers open); way 3 is likely to be blocked | part of D45 |
| the practice round | that the whole works together | needed for aiming anyway |

**This sentence belongs to every HOLDS, here and in the later report** (the rule and its program stay as they are, P-269):
> "This says something about false alarms at a held cube only. Tours in which a cube was lost end the aiming test and are not read here."

## 5. D45: what is approved, what is missing, can the order be shorter?

| | State |
|---|---|
| **Approved** (P-201 (2)) | stage 0: 20 trials with deliberate faults, 6 hours on a quiet machine, about 14 beside other work. Not approved: stages 1 and 2 |
| **Ready** | program, launcher, readings fixed beforehand, scorer (`g4-d45-inject`, `g4-d45-readings`, last check `e73f516f`: READY). No trial has run |
| **Before the freeze?** | **Already so** (P-198). My version 1 saw a contradiction with P-212 (6); there is none if that row is read as a list, as the runbook does |
| **What really changes: D45 before the fault smoke tours** | against **P-201 (3), P-210 (3) and P-212 (6)**. All three must be named in the new row |
| **Needs the user's word** | that order; whether it may run beside his other projects; and, **before the very first trial,** what counts as a drop |
| **Needs work, not a word** | both branches must come to `main`; a window of its own |

- **D45 can run on today's robot** right after the aiming tours, while the repair is being written. **No repeat on the changed robot:** the check is only read after the release, so every form can be judged on the same records. And the changed program meets a real drop before the scored run anyway, because the fault smoke tours hold one early release and run on the final code (P-188 D-3 a).
- **All 20 trials,** although way 4 needs only ten of them: the readings were fixed for the whole series.
- D45 flies without aiming; that stays open.

## 6. Aiming and the repair in ONE practice round

**Fixed before the first tour, in one commit:** one program with two switches, both on; the aiming numbers, the 0.6 s and the finger band as here; ten new tours, not picked; pass only if all ten pass G4's rules; no top-up; the table below; a failure of either part fails the round, and then neither change is kept.

**Proof before it: three runs (about 7 hours, estimate) and two checks that cost no extra machine time:**

| | Must show |
|---|---|
| 1. a round 3 tour with both switches off | motion, signals and record equal to the old ones, bit for bit |
| 2. an aiming tour with both switches on, in which the fingers were not asked | motion and signals equal, bit for bit; in the record only `present_rule` and the named switch are new |
| 3. a known tour up to a low release, with sensor noise chosen so that the present rule stops | `present_rule` says "drop"; the new rule waited at least once and said "ok" within 0.6 s; both fingertips of arm B pressed all the time; the next handoff succeeds. **The only place where the new part is sure to be used.** Other noise also changes the motion a little, so the choice may need a second try |
| 4. **no extra time:** the fault tour with the early release, flown with the switch on (due before the freeze anyway, P-188 D-3 a) | the drop is noticed at the same look as by the present rule |
| 5. **no machine time:** the changed judges on the record of run 3 | they accept it, and refuse copies of it in which the switch, the width or the number of waits is altered |

**During the round** the robot acts by the new rule. The present rule's answer is written beside it at every release, and so is what really happened to the cube:

| Present rule | New rule | The cube | Meaning | The tour |
|---|---|---|---|---|
| ok | ok | held | the repair played no part | goes on |
| stop | ok | held | **the repair prevented a false alarm** | goes on; named |
| stop | ok | **lost** | **the repair hid a loss** | round fails, by the repair; what loosened the cube is asked separately |
| stop | stop | held | a false alarm in spite of the repair | round fails, by the repair |
| stop | stop | lost | the check was right; the cause lies before it | round fails; aiming is suspected if the last receive before it was an aimed one |
| ok | ok | lost | both rules blind, the old weakness | round fails, by the check as such |
| any | any | **held at the decision, but moved or lost later, or unclear** | **not separable** | round fails, if G4's rules say so; no part is blamed or cleared |

**Limits of telling them apart:** a failed tour names a place, not a cause. If aiming makes the cube lie more crooked at a release and an alarm follows, both share it: not separable. **A tour ends at its first failure; what the other part would have done afterwards stays unknown.** Failures of aiming itself show elsewhere (a turn above 2.0 degrees, a contact, a cube that moves too far) and cannot hide behind the repair, which only delays a stop at releases.
**A passed round says next to nothing about the repair** if it never acted. The report must say how often it did.

## 7. The whole way, with the fault tours

**Corrected after the reading `c8142bf4`:** the second column first counted only the false alarm in the fault tours. The turns before the fault are judged too (P-187 #9 a), so the twist belongs there as well. Both are now counted as four full tours; my own reckoning gives the reviewer's five values.

Rough chances that neither known danger strikes the scored run (`INFERENCE`; method and inputs of the aiming page; "twist risk about one in two; 15 to 80 % fits"). They are not the chance to pass G4.

| Way | 20 clean tours only | **with the ten fault tours** |
|---|---|---|
| today's robot | 0.38 | **0.32** |
| today's robot, one false alarm allowed | 0.49 | **0.40** |
| **way 4 alone, with a round of its own** | 0.33 | **0.28** |
| aiming, the check left as it is | 0.54 | **0.48** |
| **aiming and way 4 in one round** | 0.65 | **0.60** |

**A round for the check alone brings no gain.** The round itself passes in only about 7 of 10 cases, because today's twist can fail it. The reviewer's figures, by two guessed curves: 0.27 to 0.49 with it, 0.32 to 0.48 without. Version 1 said 0.45, because it let today's robot fly the scored run after a failed round. **That was too kind:** such a round fails by the twist of today's robot, so nobody could honestly go back to it. In the two aiming rows the way back is still counted; without it they read 0.46 and 0.59 (with the fault tours).

## 8. Recommendation

| If the aiming result is | I recommend | How sure |
|---|---|---|
| **less twist**, and the user allows a round | **way 4 together with aiming in one round,** unless the reading of the ten tours or D45 blocks it. If blocked: aiming alone | about 80 % |
| **anything else** | **no round for the check; leave it as it is and state the risk beforehand,** 27 % with the fault tours | about 65 %; it is a question of value, so the user decides |

**Why "leave it" and not "allow one", although the numbers say 0.32 against 0.40?** Allowing one would lower the mark after the risk was seen; the twist is the larger danger, and way 2 does not touch it. Against this advice: eight points for no hours, and the cube provably held.
**Way 4 without a round** (about 0.41) should not be asked: P-210 (2) was written to prevent exactly this.
**Strongest objection to way 4:** "You changed the alarm until it no longer disturbed you, and the practice round could not even show whether the change works." The first half is answered by the list of 2026-12-12 and the unchanged reaction to real drops; the second only partly, by the third proof run and the ten tours.

## 9. Hours

| | Machine-hours |
|---|---|
| **extra for the repair: three proof runs** | **about 7** |
| D45 stage 0, for every way | 6 (beside other work 14) |
| practice round with plans, needed for aiming anyway | 27 to 31 |

Writing the repair with its tests is 2 to 3 hours of my work, plus a second reader (estimate). A draft on paper lies in `draft_way4/` (`WAY4_DRAFT.md`).

## 10. The questions to the user, by the time they are asked

*Drafts, mostly in the reviewer's wording. None has been asked. No answer exists.* **A and B are asked together, in one message, later; C and D only after the aiming result.**

**A. Good for every way; before the drop test**
> May the drop test run right after the aiming tours? The robot drops the cube on purpose or grips it badly, 20 times, so that we see whether it notices. You approved the test already; new is only the order, before the fault tours. It takes 6 to 14 hours. May it run beside your other projects?

**B. In the same message, as a question of its own; needs the user's own words before the first trial**
> One thing must be settled before it starts: the test's approved rules call some real falls "unclear", among them three of the six we know. May a cube also count as dropped if nothing holds it for a tenth of a second and it is more than 5 mm lower than when the release began? I recommend yes. It finds all six known falls, but we made the rule after looking at them. It can count for us or against us.

**C. Only if aiming succeeds, together with the question about the new practice round**
> In the final test there is a second danger besides the twist: about one chance in four that the robot believes it has dropped the cube although it has not. That alone would fail the test. I suggest a small repair: before it stops, it checks whether its own fingers still hold something, and waits up to half a second. May this repair go into the same practice round as aiming? It costs about 7 more hours of tests. None of the releases seen so far would set off a false alarm with it, but that is no proof for new ones. The round will probably never need it, so a passed round does not prove it either. If the round fails, neither change is kept.

**D. Only if aiming does not succeed**
> The robot stays as it is. There is about one chance in four that a false drop alarm alone fails the final test. Do we (1) keep the rule and accept that, or (2) allow one false alarm in the 20 normal tours if the records prove that the cube was held? With (2) this danger falls to about 3 in 100 for these tours, by today's figures, but we would have to say openly that we lowered the mark after seeing the risk, and the claim becomes "at least 19 of 20". I recommend (1): the twist of the cube is the larger danger, and (2) does not touch it.

## 11. The reading's points

| Point | Accepted? | What changed |
|---|---|---|
| 3.1 fault tours | yes | 23 % and 27 % side by side; way 2; the table of the whole way (section 7) |
| 3.2 reading rule | yes | own page, P-269 |
| 3.3 hours | yes | 7 instead of 13 to 21 |
| 3.4 round for the check alone | yes, and the difference explained | no gain; version 1 counted a way back that nobody could honestly take |
| 3.5 order of D45 | yes | no contradiction about the freeze; three rows named |
| 3.6 thought experiment | yes, with one addition | both directions. Without the one release the risk still grows, 4 to 22 % at 1.25 times, so not the **whole** jump comes from it |
| 3.7 telling apart | yes | new row; a tour ends at its first failure |
| 4 fingers | yes, one number corrected | s28149, sensor error, "not a rate", 18 %. **The robot acts 1.3 to 2.2 s after the fingers part, not about 3 s** |
| 5 D45 | yes | "not blocked" is no evidence; the reason why no repeat is needed |
| 6 questions | yes; one half sentence added in D | "for these tours", because the ten fault tours are not covered by (2) |

**Second look (`c8142bf4`), all accepted:** the table of section 7 with the twist in the fault tours; the sentence beside every HOLDS (section 4); the two proof checks without extra machine time (section 6); question B with its strongest objection; and the statement about the judges in the patch draft, which was wrong (`draft_way4/WAY4_DRAFT.md`).

## 12. Not checked

No simulation. How aiming changes the loads. The hours of D45 and the proof runs, and whether the third can be made as described. The chances in section 7 rest on guesses named there: the shape of the twist's tail, 5 % false alarms left with way 4, 55 % for aiming. D45's launcher and simulation side were never run.
