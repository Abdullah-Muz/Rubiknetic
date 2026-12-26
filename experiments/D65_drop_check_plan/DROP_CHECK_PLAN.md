# G4's false drop alarm: what to do about it, ready for the day the aiming result is there

**`PROPOSAL`, 2026-12-26. UNSCORED, offline, not reviewed. Nothing is decided, no answer of the user is recorded, no program of the robot was changed.** Builds on `docs/G4_DROP_CHECK_DECISION.md` (`g7-stranger-test`), `RELEASE_CHECK_RISK_2026-12-24.md` (`833272f9`), D43 and D45. New numbers: `drop_rules.py`, `results/drop_rules_2026-12-26.json`.

**REPLACED by `DROP_CHECK_PLAN_V2.md` (2026-12-26, after the reading `c6523dca`).** The text below is unchanged; its reading rule in section 4 is replaced by `READING_RULE_TEN_TOURS.md` (P-269).

## 1. In short

1. **If aiming succeeds and the user allows a new practice round, one repair should ride along: before the robot shouts "dropped", it asks arm B's own fingers whether something is between them.** It is the only form that no recorded release troubles, that leaves the reaction to every recorded drop unchanged, and that was already on the list before rounds 2 and 3.
2. **The practice round will hardly test it.** The changed part would act in only about 12 of 100 rounds. Its evidence must come from elsewhere: the ten aiming tours, read afterwards by a rule fixed here, and the drop test D45.
3. **Extra machine time for the repair: about 13 to 21 hours** (D45 6 to 14, three proof runs about 7). The round itself is needed for aiming anyway.
4. **If aiming fails, a round for the drop check alone does not pay.** Then the choice is: leave it, allow one false alarm, or the repair without a round (section 6).

## 2. What the check does wrong

After arm A lets go, arm B's wrist must feel the cube's weight. If it does not, the robot stops: "drop suspected".

| | `FACT` or estimate |
|---|---|
| **False alarm** | Arm A's fingers sometimes still help to carry for a moment. No false alarm happened in the 122 releases of rounds 2 and 3, but some came close. **Chance of at least one in the 20 clean scored tours: about 23 %, anything from 0 to 53 %** (P-227). Round 3 alone: 33 % (0 to 66 %) |
| How uncertain | One single release (s28166, handoff 13) makes most of it; without it 4 %. The 0 is too low, because that release did happen; the 53 % may be too low as well, because a release worse than all seen is not in it |
| Where | All 10 low loads came directly after a carry (10 of 75 such releases, 0 of 65 others). There the cube lies more crooked in arm A's hand |
| **Missed drop** | One of six recorded drops (28143) passed the first look: the cube lay on arm B's open finger. A second watch stopped the robot 0.04 s after it fell off, which counts as in time. **No form below repairs this** |

**Not known:** how often releases worse than the seen ones occur; what happens if a cube is lost while arm B's fingers are closed (never recorded); whether aiming makes the false alarm rarer or more frequent. It changes how crooked the cube lies in arm A's hand, so it may do either.

## 3. The four ways

**All numbers on recorded data are SEEN DATA:** D10 shaped the present rule, round 3 raised the question. They can throw a form out, not prove one.

| | At least one false alarm in 20 tours, recorded data | Real drops, six recorded | What changes | Round 3 and the claim | Extra machine-hours |
|---|---|---|---|---|---|
| **1. Leave it** | 23 % (0 to 53) | 5 noticed at once, 1 by the watch | nothing | round 3 stays the base | 0 |
| **2. Allow one false alarm** | the alarm stays at 23 %; **two or more: 3 %** (up to 17) | as 1 | scoring only: `criteria.py`, `verdict.py`, `verify_g4.py`, the plan text; the rule "every stop fails a clean tour" (P-183 D4) | round 3 stays. **Weaker claim:** "at least 19 of 20, one false alarm allowed" | 0 (D45 can show the wording to be wrong) |
| **3. One more look** before every stop | 0 % | the same, **each 0.15 s later; 2 of 6 then later than 0.2 s,** the limit for the fault tours (both were single handoffs, never judged by it) | `seq_tour.py`, and the copies of the rule in `criteria.py`, `verify_g4.py`, `D36/round2.py`, three test files, plan text | **round 3 no longer counts** (P-210 (2)); a new round (P-209); "controller unchanged" (P-211 (a)), "no difference to round 3" (P-212 (5)) and the rule itself (P-198) must be changed | proof runs about 7; round with plans 27 to 31 |
| **4. Ask arm B's fingers** | 0 % | **exactly as 1:** in all six arm B's fingers were open | as 3 | as 3 | as 3 |

**What way 4 does.** If the load is low and flat, but arm B's finger sensor stands at the width of a cube (54.7 to 56.2 mm, the band of its grasp check), the robot looks again, at most until 0.6 s. Then it stops as today. It never says "all well" to an empty load; it only waits. **Its price:** a cube lost while the fingers stay at its width would be reported up to 0.45 s later. Such a loss was never recorded. If the cube slips out, the fingers close further and the old rule applies at once (`INFERENCE`).

**Why not simply a gentler limit** (1.5 instead of 2.5 N/s)? It gives 3 %, but the number would be chosen after seeing the release it has to pass.

**How much worse could the releases be?** A thought experiment (`ASSUMPTION`): arm A's fingers help longer or more strongly than ever recorded. At least one false alarm in 20 tours:

| | Leave it | One more look | Ask the fingers |
|---|---|---|---|
| times as long, as deep: 1, 1 | 23 % | 0 % | 0 % |
| times as long, as deep: 1.25, 1 | 80 % | 0 % | 0 % |
| times as long, as deep: 1.5, 1 | 96 % | 0 % | 0 % |
| times as long, as deep: 1, 1.25 | 75 % | 5 % | 0 % |
| times as long, as deep: 1.5, 1.25 | 76 % | 74 % | 0 % |
| times as long, as deep: 2, 1.5 | 100 % | 75 % | 74 % |

**Two lessons:** the present rule stands close to a cliff, so 23 % is no upper end; and way 4 has the most room, but not without limit.

**Why way 4 is not just a fit to round 3.** D43 already had it as "C2a" on 2026-12-12, before rounds 2 and 3, with 0 false alarms in 193 releases. It was passed over for the present rule because it was untested for drops with closed fingers. That gap is still open.

## 4. An honest test on new data

| Test | What it can show | For which way | Hours |
|---|---|---|---|
| **The ten aiming tours** (P-260), about 80 releases, read **after** their report | false alarms under every way on tours nobody has seen, with aiming on. Exact, without another flight | 1, 3, 4 | 0 |
| **D45 stage 0**, part C0: 10 trials, arm B grips too short | whether waiting hides a lost cube when the fingers are closed: the open gap of way 4. Whether the wording of way 2 excuses a real loss | 2, 4 | 0.8 to 1.7 |
| **D45 stage 0**, part A/D: 10 trials, arm A lets go too early | whether the present check notices such drops. **Way 4 cannot differ here** (fingers open); way 3 will be 0.15 s later and is likely to be blocked | 1, 3 | 4.7 to 11.5 |
| the practice round | that the whole works together. The changed part would act in it with about 12 % only | - | needed for aiming anyway |

**Fixed now, before the aiming report exists** (it says nothing about P-260's own word and may be read only after that report is published):

> For each of ways 1, 3 and 4 the chance of a false alarm is worked out for every release of the ten aimed tours with `drop_rules.py`'s rule, unchanged. **"Low" release:** below 0.216 N at the first look.
> - **Way 3 or 4 FAILS** if any release has a chance above 1 %, or the arm's true support shows a lost cube that the way would have reported later than the present rule.
> - **HOLDS ON NEW TOURS** if it does not fail and at least 3 releases were low.
> - **SAYS NOTHING** otherwise. Round 3 had 8 low releases, round 2 one in five tours; so this may happen.
> Always said with it: these tours are aimed and picked for half turns; no rate for the scored run follows. No limit is changed after the reading.

## 5. D45: what is approved, what is missing, can the order be shorter?

| | State |
|---|---|
| **Approved** (P-201 (2)) | stage 0: 20 trials with deliberate faults, 6 hours on a quiet machine, about 14 beside other work; the program with read-only watching; the labels; the trial list. Not approved: stages 1 and 2 |
| **Ready** | program and launcher (`g4-d45-inject`), readings fixed beforehand and scorer (`g4-d45-readings`, last check `e73f516f`: READY). No trial has run |
| **Needs the user's word** | (a) the order: P-198 puts D45 before the freeze, P-212 (6) after it and after the fault smoke tours; (b) whether it may run beside his other projects; (c) the open question whether a fall of more than 5 mm without support also counts as a drop |
| **Needs no word, but work** | both branches must first come to `main` (the launcher and the program are not there); a window of its own, because low memory ended other runs |

**The order "D45, repair, practice round" holds, and it can be shortened:**
- D45 can run on **today's** robot, as soon as the aiming tours are over, while the repair is being written. The robot acts on the check only after the release is finished, so every form can be judged afterwards on the same records (`FACT` for normal releases and this fault, by the scorer's own check). **No second D45 on the changed robot.**
- **Way 4 needs only part C0 (about 1.5 to 3 hours with the comparison run).** I still suggest all 20: the readings were fixed for the whole series, "adequate" is given only for a complete one, and P-198 wants part A/D before the freeze in any case.
- D45 must not decide which way is taken, only whether one is blocked (its own rule). It can be read before the last word on the repair.
- **What stays open:** D45 flies without aiming.

## 6. Aiming and the repair in ONE practice round

**Fixed before the first tour, in one commit:** one program with two switches, both on; the aiming numbers and the 0.6 s and the finger band as they are here; ten new tours, not picked for half turns; pass only if all ten pass G4's rules; no top-up, no second try; the table below; that a failure of either part fails the round.

**Three proof runs before it (about 7 hours, `PROPOSAL`):**

| Run | Must show |
|---|---|
| a round 3 tour with both switches off | equal to its record, bit for bit |
| an aiming tour with both switches on | equal to its record, bit for bit, unless the present rule stopped it. So the repair changes nothing where it is not needed |
| a known tour up to a low release, with sensor noise chosen so that the present rule stops | the new part really acts, and the tour goes on with the cube held. **This is the only place where it is sure to be used** |

**During the round** the robot acts by the new rule. The old rule's answer is written beside it at every release, and so is what really happened to the cube (contact forces, not known to the robot):

| Old rule | New rule | The cube | Meaning | The tour |
|---|---|---|---|---|
| ok | ok | held | the repair played no part | goes on |
| stop | ok | held | **the repair prevented a false alarm** | goes on; named in the report |
| stop | ok | **lost** | **the repair hid a loss** | round fails, by the repair; what loosened the cube is asked separately |
| stop | stop | held | a false alarm in spite of the repair | round fails, by the repair |
| stop | stop | lost | the check was right; the cause lies before it | round fails; aiming is suspected if the last receive before it was an aimed one |
| ok | ok | lost | both rules blind, the old weakness | round fails, by the check as such |

**Failures of aiming** show elsewhere: a turn above 2.0 degrees, a contact, a cube that moves too far at an aimed receive. **They cannot hide behind the repair,** because the repair only delays a stop at releases, and every "stop, then ok" is checked against the true support.
**The limits of telling them apart:** one failed tour names a place, not a cause. If aiming makes the cube lie more crooked at a release and an alarm follows, both parts share it. Then the report says "not separable", and nobody may keep one part as "passed". To help, the chance of an alarm under both rules is reported for every release, aimed or not.
**What a passed round would say about the repair: next to nothing,** if it never acted. The report must say how often it did.

## 7. Recommendation

| If the aiming result is | I recommend | How sure |
|---|---|---|
| **less twist**, and the user allows a round | **way 4 together with aiming in one round,** if neither the reading in section 4 nor D45 blocks it. If one does: aiming alone, and way 1 or 2 for the check | that way 4 is the best of the forms: about 80 %. That both belong into one round: about 75 % |
| **not decided, does not help, or STOP** | **no round for the check alone:** by my rough reckoning it lifts the chance that neither known danger strikes only from about 0.4 to 0.45, because the round itself can fail by a twist. Choose between way 1 and way 2 (about 0.5) | about 75 % that a round alone does not pay; between way 1 and 2 it is a question of value, not of numbers |

**A shortcut, named for completeness: way 4 without a new round.** In rounds 2 and 3 the present rule never said "stop", so way 4 would have decided the same at all 122 releases. With the three proof runs (about 7 hours) one could keep round 3 and change P-210 (2) and P-212 (5) instead. Chance about as with way 2, and the claim stays "20 of 20". **Against it:** those two rules were written to prevent exactly this. I do not recommend it now; it is worth a question only if aiming fails.

**Strongest objection to way 4:** "You changed the alarm until it no longer disturbed you, and the practice round could not even show whether the change works." The first half is answered by the list of 2026-12-12 and by the unchanged reaction to real drops, the second only partly, by the third proof run and D45.

## 8. Hours, and when

| | Machine-hours |
|---|---|
| D45 stage 0 | 6 (beside other work 14) |
| three proof runs | about 7 (estimate, 2.3 per tour) |
| **extra for the repair** | **13 to 21** |
| practice round with plans, needed for aiming anyway | 27 to 31 |
| fault smoke tours, freeze, scored run | as before, for every way |

Writing the repair, its tests and the changed copies of the rule is my work, about 2 to 3 hours, plus a second reader (estimate). It can be done while D45 runs.

## 9. Drafts of the questions to the user

*None of them has been asked. No answer exists.*

**Can be asked now or with the aiming result (D45; good for every way):**
> May the drop test run right after the aiming tours? The robot drops the cube on purpose or grips it badly, 20 times, so that we see whether it notices. You approved the test already; new is only the order, before the fault tours and before we lock the setup. It takes 6 to 14 hours. May it run beside your other projects?

> One thing must be settled before it starts: the test's approved rules call some real falls "unclear". May a cube also count as dropped if nothing holds it for a tenth of a second and it is more than 5 mm lower? I recommend yes. It can count for us or against us.

**Only if aiming succeeds, together with the question about the new practice round:**
> In the scored run there is a second danger besides the twist: about one chance in four that the robot believes it has dropped the cube although it has not. I suggest a small repair: before it stops, it checks whether its own fingers still hold something, and waits up to half a second. May this repair go into the same practice round as aiming? It costs about 13 to 21 more hours of tests. The round will probably never need it, so a passed round does not prove it; and if the round fails, both changes fail together.

**Only if aiming does not succeed:**
> The robot stays as it is. Do we (1) keep the rule that a single false alarm fails the final test, with a risk of about one in four, or (2) allow one false alarm in 20 tours if the records prove that the cube was held? With (2) we would have to say openly that we lowered the mark after seeing the risk, and the claim becomes "at least 19 of 20".

## 10. Not checked

No simulation. Way 4 exists as a calculation only, not as a robot program. The numbers take the recorded motion as fixed; other noise would change it a little. Whether the fingers leave the cube's width when a cube slips out. How aiming changes the loads. The chances 0.4, 0.45 and 0.5 are the rough reckonings of the aiming page. D45's launcher and simulation side were not run by anybody. Nobody has reviewed this page.
