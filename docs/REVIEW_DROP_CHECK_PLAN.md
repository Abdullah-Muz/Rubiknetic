# Independent reading of the plan for the drop check (D65)

2026-12-26. Read: branch `g4-drop-check-plan` at `2d608d73`, `experiments/D65_drop_check_plan`; background: log rows P-183, P-184, P-198, P-201, P-206, P-209 to P-212, P-227, P-260, D43, D45 (`g4-d45-readings`), `RELEASE_CHECK_RISK_2026-12-24.md`. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
No simulation, no MuJoCo, nothing of the running aiming test opened. The numbers come from the stored records of D10, PR2 and PR3, by a program of my own. The author's 8 tests pass.

## 1. What I would recommend

| Aiming | Recommendation |
|---|---|
| **succeeds,** and the user allows a round | **Way 4 together with aiming in one round.** I agree with the author, about 80 % sure |
| **does not succeed** | **No round for the check, and leave the check as it is (way 1),** with the risk stated beforehand. About 65 % sure. The twist is the larger danger, and way 2 lowers the mark after the risk was seen. It is a question of value, so the user decides |

The plan is sound and honest. Before a question goes to the user, sections 3.1 to 3.5 have to be changed.

## 2. What I worked out again

| | Author | Mine |
|---|---|---|
| Way 1, at least one false alarm in 20 tours | 23 % (0 to 53) | 23.1 % (0 to 53.1) |
| Way 2, two or more | 3 % (up to 17) | 2.8 % (up to 16.9) |
| Ways 3 and 4 | 0 % | below one in a million per release |
| Low first looks | 10, all after a carry | the same 10 |
| Six recorded drops | five noticed, 28143 passed; fingers open | the same; arm B's fingers at 86.8 mm in all six |
| Arm A 25 % longer | 80 % | 81 % |

**What "0 %" is worth (`INFERENCE`):** it is calculated for motions that were seen. It says that none of the 122 releases troubles way 4. It does not say how often a new kind of release will. By count alone, no trouble in 15 tours still allows it in up to 18 % of tours (95 % bound). In the table write "**0 % on these releases; not a rate**".
What speaks for way 4 is the time in reserve: the load was back above the limit after 0.20 s at the latest, and way 4 waits up to 0.6 s.

## 3. Findings, by weight

**3.1 High: the risk is given for the 20 clean tours only.** The scored run has ten fault tours besides. A false alarm before the fault fails such a tour too. Counted as 24 full tours the risk is **27 %** (33 % if all 30 counted in full; both also in `RELEASE_CHECK_RISK_2026-12-24.md`). Way 2 as worded does not cover these tours. Change: name both numbers, and say in way 2 that a false alarm in a fault tour still fails.

**3.2 High: the reading rule for the aiming tours is not precise enough.** The idea is good, and it does not disturb the aiming test: it is read after the report and changes nothing there. But:
- **"Holds" can be reached without the new part ever being needed.** Three low releases are enough, and most low releases do not trouble the present rule either (2 of the 9 in rounds 2 and 3 have a chance above 1 %). Demand at least one release at which the **present** rule has a chance above 1 %. In about 3 of 4 cases ten tours like the past ones hold one.
- **Way 1 has no word.** State that the present rule is only reported.
- **Which flights?** Say: the main line only, all releases made, also of a tour that ended early. The copies do not count.
- **If the aiming test ends "not complete", its values stay closed** (its own rule). Then this reading is SAYS NOTHING, and nothing is opened for it.
- "The arm's true support" needs one fixed test. Use: both fingertips of arm B have force at every written instant from the release to the end of the next phase.
- The aiming report itself will already print the chances under the present rule. So this rule must stand **in the decision log, with its commit, before the first aiming tour has ended**. Today it stands on a branch only.
- `drop_rules.py` finds only the folders of the practice rounds. The small part that reads the aiming files is missing. It should be written and tested before the report.

**3.3 Medium: the price of the repair is counted too high.** D45 is due before the freeze **for every way** (P-198). So the repair costs about **7** more machine-hours, not 13 to 21. This stands in sections 1, 7 and 8 and in the question to the user.

**3.4 Medium: a round for the check alone is worth less than stated.** The page says that it lifts the chance from 0.4 to 0.45. With its own assumptions I get no gain: today 0.32 to 0.48, with way 4 and a round of ten tours 0.27 to 0.49, because the round itself can fail by a twist. This strengthens the recommendation.

**3.5 Medium: the order of D45.** P-198 (before the freeze) and P-212 (6) do not really contradict each other. The runbook reads the list in P-212 (6) as a list, not an order, and puts D45 before the freeze. **The real change is another one:** D45 before the fault tours. That goes against P-201 (3), P-210 (3) and P-212 (6), and all three must be named in the row.

**3.6 Medium: the thought experiment is right, but tells less than it seems.**
- The whole jump to 80 % comes from **one** release (s28166, handoff 13): its own chance goes from 17 to 100 %.
- It works the other way just as strongly. 10 % longer gives 65 %, **10 % shorter 2 %,** 25 % shorter 0 %.
- So the lesson is "the 23 % hangs on small changes in either direction", not "it is probably worse". Show both directions.

**3.7 Small: the table for telling the two changes apart** is usable. It lacks a row for "held at the decision, moved or lost later, or unclear": *not separable*. Also say that a tour ends at its first failure, so what the other part would have done afterwards stays unknown.

## 4. Would arm B's fingers really tell a held cube from a lost one?

**Yes, as far as records can show it.**
- `FACT`: arm B keeps pressing with full force. A finger width of 55 mm is only possible if something of that width lies between the fingers. In all 140 releases the width was 55.03 to 55.40 mm, and arm B's fingertips always pressed with at least 18 N.
- `FACT`, **new: a loss with closed fingers was recorded, with arm A.** In D10 (s28149, third carry, 280.07 s) the cube slipped out of arm A's closed hand. The width left the band **0.12 s before the last touch of the pads**, and the hand ended at 4.4 mm. Same gripper model, but one violent case. So "never recorded" should read "never recorded for arm B; once for arm A, and there the width gave the loss away early".
- `INFERENCE`: I found no loss that way 4 would turn into "all well" while the fingers stand at the cube's width. It can only report it later.
- `FACT`: **the robot itself would not react later.** It acts on the check only when the release phase is over, about 3 s after the fingers part. The 0.45 s concern the written time, and the 0.2 s limit applies only to fault tours in which arm B is open. The page should say so where it names the price.
- **How serious is the gap?** Not serious enough to stand against way 4. D45's own design expects that such a loss cannot be produced with commands a robot can give, because the grasp check would refuse first.

**Would a real robot have the signal?** Yes, grippers report their width. But the simulated reading has no error at all. `FACT`: a constant error between -0.3 and +0.75 mm changes nothing. Beyond about -0.5 or +1 mm the fingers seem to be off the cube, and way 4 becomes today's rule: no protection, but no new danger. This belongs in the limits.

## 5. D45

- **No repeat after the repair: agreed** (`FACT`, by the code: the check is read only after the release). The new program still meets a real drop before the freeze, because the fault tours contain one early release and run on the final code (P-188 D-3 a). The page should give this as the reason.
- **The 10 trials with a short grip can block way 4, but not support it.** One counterexample is enough to block. But they are first handoffs only, arm A comes from the side, no carry went before, and probably none of them loses a cube after a passed grasp check. The fixed readings say the same: for a form of the check there is only "blocked" or "says nothing". Write this in sections 4 and 7: "not blocked" is no evidence.
- **All 20 trials: agreed.**

## 6. The questions to the user

| Question | When | Change |
|---|---|---|
| Order of D45, beside other projects | with the aiming result at the latest; may be asked now | "new is only the order, before the fault tours **and before we lock the setup**": the second half is not new (P-198). Drop it |
| What counts as a drop | **before the first D45 trial**, own words of the user needed | none; it fits the row text that the scorer asks for |
| Repair together with aiming | only after a success, with the question about the round | see below |
| Aiming does not succeed | after that result | see below |

**Proposed text, repair:**
> In the final test there is a second danger besides the twist: about one chance in four that the robot believes it has dropped the cube although it has not. That alone would fail the test. I suggest a small repair: before it stops, it checks whether its own fingers still hold something, and waits up to half a second. May this repair go into the same practice round as aiming? It costs about 7 more hours of tests. On the releases seen so far it would have prevented every false alarm, but that is no proof for new ones. The round will probably never need it, so a passed round does not prove it either. If the round fails, neither change is kept.

**Proposed text, no success:**
> The robot stays as it is. There is about one chance in four that a false drop alarm alone fails the final test. Do we (1) keep the rule and accept that, or (2) allow one false alarm in the 20 normal tours if the records prove that the cube was held? With (2) this danger falls to about 3 in 100, by today's figures, but we would have to say openly that we lowered the mark after seeing the risk, and the claim becomes "at least 19 of 20". I recommend (1): the twist of the cube is the larger danger, and (2) does not touch it.

The shortcut (way 4 without a new round) should not be asked. The page is right about the reason: P-210 (2) was written to prevent exactly this.

## 7. Not checked

- How aiming changes the loads at a release.
- The hours of D45 and of the proof runs, and whether the third proof run can be made as described: other sensor noise also changes the motion a little.
- D45's launcher and simulation side.
- Two-layer releases, which G4 no longer uses.
