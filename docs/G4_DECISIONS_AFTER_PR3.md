# G4 after round 3: what you are asked

**`PROPOSAL`, 2026-12-24. No answer is recorded here and nothing was changed.** This is the one page to read. Annexes: [the drop check](G4_DROP_CHECK_DECISION.md), [the limits](G4_LIMITS_FOUND_AFTER_PR3.md), [all other rows and later questions](ROWS_AFTER_PR3_G5_G6_G7.md).

**What happened.** Round 3 passed 10 of 10 tours in the simulation, but only under exception V8, made after a crash. Afterwards two things were found:
- **Two approved decisions were not carried out.** The simulated arms may bend up to 5 degrees further than the data sheet says (joints 2 and 4), and one wrist joint turns back 1.6 to 3.1 times too fast. Half of the round 3 tours use the extra bend; 29 of its 60 turns use the speed. *(Corrected 2026-12-24, 09:27Z. Before, this line said "up to three times" and "every half turn"; 9 of the 29 are quarter turns. The questions are unchanged.)*
- **The drop check can stop a good tour by mistake:** about 23 % for the 20 clean scored tours, range 0 to 53 %. One false stop fails the scored run.

| | **Way I: keep both for now** | **Way II: correct everything at once** |
|---|---|---|
| What | Accept round 3; change the two old decisions openly; run D45, the test with drops on purpose; decide on the drop check before the freeze | New joint ranges, speed limit and drop check, new plans, one more practice round of ten tours; you lift "no fourth round" |
| Extra machine time | 6 to 14 h (D45) | the same, plus about 25 h for the round (tours of round 3: 23.4 h) |
| Extra calendar time | about a day | about a week more (measured: 6 days from the last program change to the next round, 1.6 days for a round) |
| Round 3 | counts | no longer counts, stays reported |
| G2 | stays signed off; its limits are stated | stays signed off for the old model; G4 then uses a robot that G2 did not test |
| The claim | "in a simulation, with wider joints and a faster wrist than the real arm" | closer to the real arm, still a simulation |
| **Strongest objection** | "You approved the limits, broke them, passed, and then changed the approval." | "You give up the only round that passed, for a point that no simulated result has failed on. The new round can fail too." |

After that, both ways need the same 74 to 100 machine-hours up to the scored result.

**My recommendation: way I,** if you would keep the drop check for now. No signed-off test was judged by these two limits, the claim is about a simulation, and a changed start posture would undo what has been tested.
**If the 23 % is already too much for you, take way II now:** D45 cannot measure false stops, and waiting would only cost time. If the drop check is changed later, the joints and the speed are corrected in the same new round.

| | Question (yes or no) | I recommend | Without an answer |
|---|---|---|---|
| **1** | Do you accept round 3 as passed, under exception V8 and with its disclosure? | Yes | Nothing is merged, nothing follows |
| **2** | May the wider joint ranges and the fast wrist stay for G4, stated openly in every report? "No" means way II | Yes | No freeze |
| **3** | May D45 run before the fault tours "D-3"? | Yes | D-3 runs first |
| **4** | In D45, may a cube also count as dropped if no gripper holds it for 0.1 s and it sinks more than 5 mm? The rule was made after seeing the old drops and can make the check look better or worse | Yes | The approved rule alone counts. It calls three of the six old drops "unclear", so a missed drop could go uncounted |
| **5** | May our next G4 runs go on beside your other project, one of ours at a time? | Yes | They wait until it is not running |
| **6** | May two test files be run once each, on a quiet machine? One holds the full test of the G5 loop, the other starts and stops real processes of its own (G6) | Yes | They stay untested; G5's scored tours and G6 wait |

*Later:* how the drop check stays or changes (after D45); the time limit and the crash rules (before the freeze); the part of reinforcement learning in version 1 (P-168 R-3; not before the G4 freeze); one more limitation in the G1 report, about the magnets (needs your yes); what happens to the re-validation of the start sequence (annex 4).

---

## Annex 1. Where the recommendation is weak

1. **"No signed-off result depends on it" holds for the joints, not for the speed.** `FACT`: R2-17 says "any violation fails the trial". 59 of G2's 128 scored trials contain a half turn, after which the joint is sent back at 283 degrees/s against 180 (`FACT` for the command; the real speed was not recorded). Word for word, these trials break it. G2 was judged and signed
   off by its own frozen plan (P-141, P-144), and that plan does not contain R2-17. So the sign-off stands, but the sentence must be "no signed-off test was judged by it".
2. **"Both ranges come from the manufacturer" helps only the joints, and only a little.** For the speed both sources say 180 degrees/s. And P-17 chose the narrower ranges while both were known. This is why the argument is not on the page.
3. **"The claim is about a simulation" proves too much:** it would excuse any limit. It is honest only together with the disclosure.
4. **"A changed start posture would undo the tests" is a cost, not a reason why the present state is right.** That the posture would change is itself an `INFERENCE`.
5. **D45 may well lead to nothing.** Its own page says that "says nothing" is the most likely result, and that it never selects a new form of the check. So "decide after D45" often means deciding with what is known today.
6. **The freeze is the last cheap moment.** After it, the same correction costs a scored run or a signed-off gate.
7. **In way I, if the check is changed after D45,** everything of way II follows, later by D45's 6 to 14 hours and the days until then.

*For way II stands the opposite weakness:* counting round 3 alone, the chance that ten new tours all pass is only about one half (`INFERENCE`, 11 in 21, uniform prior), and a failure would leave G4 without a passed round.

## Annex 2. The missed decisions, checked

| Step | Source (`FACT`) |
|---|---|
| Joint ranges approved: "narrow J2/J4 to the 1305 spec if the arms are 1305+" | P-17 |
| The model is revision 1305+ | P-96 (3) |
| "18 R2 requirements kept", accepted as the basis of the G2 plan | P-97 (4) |
| The kept ones include "R2-15 joint envelope (now 1305+)" and "R2-17 speed limits" | `docs/research/G2_STEP2_GRIPPER_FINGERTIP_PROPOSAL.md` line 104 |
| R2-17: "The controller enforces arm joint speed ≤ 3.14 rad/s"; "any violation fails the trial" | `docs/research/PHASE_2_REQUIREMENTS_FROM_PHASE_1.md` lines 308 to 315 |

**So R2-17 is confirmed as kept, by the same chain as R2-15.** Two things soften it: P-97 names a number, not the single points, so you may not have seen them one by one; and the G2 plan, which you approved later, does not take them over and does not say that it drops them.
How far it reaches, and what a correction would change: `experiments/D61_g6_long_plans/JOINT_RANGE_DECISION_2026-12-24.md` (`g5-plan-from-camera`, `ca55ed3c`). In short: 17 of 132 carries in 10 of 26 practice tours, always arm A's joint 2 at 120 instead of 116 degrees; joint 4 is never outside. 
**Speed** (checked by another agent, same file, section 8, `515c8236`; added here 09:27Z): only one movement is too fast, the way back of arm B's last joint, always one second long: 283, 424 or 565 degrees/s for 180, 270 or 360 degrees. In round 3 these are 29 of 60 turns, in all ten tours: 20 half turns and 9 quarter turns.
The hand is open then but still around the cube, which arm A holds; no contact effect was found. Real speeds are not recorded. The recorded torque proves at least 334 degrees/s for the 360-degree cases, so the limit was really exceeded there. **The fingers never exceed their upper limit:** at most 139 mm/s in round 3 against 225.

## Annex 3. The figures

| Figure | From |
|---|---|
| D45: 6 h quiet, 14 h on a busy machine | `STAGE0_READINESS.md`, an estimate, not measured. It is approved for the time before the freeze (P-198), so it belongs to both ways |
| New round: 23.4 h of tours and 1 to 1.5 h for the plans | round 3: wall times of its ten records; eight of its ten plans were written within 68 minutes. On average a speed limit would add 3.8 s of simulated time to a tour of round 3 (about 532 s); it changes `two_arm.py`, which ends round 3's role by P-210 (2) |
| 6 days of preparation | end of the first pilot's evaluation (P-193, 2026-12-12) to the launch of the second (2026-12-18), the last time the robot program was changed. Without such a change: 2.5 days between round 2 and round 3 |
| 1.6 days for a round | round 3 from launch to end: 38.6 h, with 10.3 h of standby and one crash |
| 74 to 100 h after either way | runbook section 6, without D45: merges, D-3, compile, freeze tests, scored run, repeats. Reviews of the plan text come on top |
| G2 again, if somebody asks for it in way II | 3.2 h for its 138 trials, with 8 processes on a quiet machine |

## Annex 4. Result of the audit of all decision rows

`docs/DECISION_AUDIT_2026-12-24.md` (`g4-decision-audit`, `cd242e35`): all 218 rows were checked. **No recorded result changes, and the approved numbers of G4 and G2 equal the code.** The second reader's page: `docs/AUDIT_SECOND_OPINION_2026-12-24.md` (same branch, `ae985864`). For your information only; no question today:

| Point | State |
|---|---|
| **A1** Before the scored G1 run we had agreed to settle whether the magnets fit into a real cube piece with enough wall; this was left out: in the one CAD model we examined the wall over the corner magnets would be 0.175 mm instead of our own target of 0.4 mm, which changes no simulated result but should be added to the G1 limitations | **confirmed with corrections** by a second reader. The 0.175 mm is calculated from one CAD model, not measured in a cube; the 0.4 mm is the simulation's own target. Proposed: limitation 13 in the G1 report. It needs your yes; later |
| **A2** All G4 tours begin with an improved start sequence that has worked well in unscored tests, but the separate re-validation we had planned for it was never done, so G4's text must say so (P-160, P-163, P-164 (7)) | **confirmed.** The sentence is drafted as limit 27. Later: drop the re-validation with a reason, or do it |
| **A3** When the practice rounds end, you rule on reinforcement learning in version 1 (P-168 R-3) | later, not before the G4 freeze |
| **B1** The report files of PR2 and PR3 lack disclosures that P-210, P-211 (e) and P-203 ask for | to be added with the PR3 records; the technical report has them |
| **B2** The repeats that should explain PR2's failures (P-208, P-209) are due now | 8 to 17 machine-hours; no gate depends on them |

A2 bears on this page: a new round (way II) would have to carry the re-validation too, or say why not.

## Annex 5. Draft rows (**all not answered**; for `docs/DECISION_LOG.md` only after your answer)

| For | Text | Status |
|---|---|---|
| 1 | The rows for the result of PR3 and for exception V8: texts in `docs/ROWS_AFTER_PR3_DRAFT.md` sections 1, 2 and 6 (`g4-post-pr3-plan`), disclosure in `PR3_RESULT_TEXTS_DRAFT.md` | ⟦not answered⟧ |
| 2, yes | **G4: joint ranges and joint speed stay as simulated (changes P-17's clause on J2/J4, and R2-15 and R2-17 as kept by P-97 (4)).** The arms use the ranges of the manufacturer's robot description (joint 2 to 120°, joint 4 to −11°), not those of the 1305 data sheet (116°, −6°). Joint speed is not limited; arm B's last joint turns back at 283, 424 or 565°/s against 180°/s, with the hand open but still around the cube. Both decisions had been approved and were not carried out; this was found and changed **after** D10, PR2 and PR3 were known. The tours outside the narrower ranges are named: 2 of 6, 3 of 10, 5 of 10, and later those of the scored run. Every G4 report, the README and the plan's limits 19 and 20 say so. G2 stays signed off by its own plan; against the data sheet its margins are 14.1° (arm B) and 23.9° (arm A). If the robot program is changed for another reason before the scored run, both are corrected in the same round | ⟦not answered⟧ |
| 2, no | **G4: way II.** P-17's ranges and R2-17's speed are carried out, together with the drop check as ⟦exact rule⟧. PR3 is void as pilot of record (P-210 (2)) and stays reported. P-209 and P-210 (2) are amended to allow one fourth round: ten c1 tours on ⟦seeds from the reserve 28173-28199⟧, 10 of 10, no top-up. The model gets a new file name, so that G2's files and checks stay as they are | ⟦not answered⟧ |
| 3 | **D45 stage 0 runs before D-3:** text in `G4_DROP_CHECK_DECISION.md`, annex 2, first row | ⟦not answered⟧ |
| 4 | **D45: a second way to count a real drop** (adds to the labels approved in P-201 (2)): for at least 0.1 s no gripper supports the cube, and it is more than 5 mm lower than at the start of the release. Fixed before the run; both readings are always printed, and an approved label is never changed. Made after seeing the six old drops; no independent test exists | ⟦not answered⟧ |
| 5 | **The G4 jobs after PR3 may run beside the user's other project:** text in `docs/ROWS_AFTER_PR3_DRAFT.md` section 4 | ⟦not answered⟧ |
| 6 | **One run each of `test_d59_loop.py` and `test_d49_camera_processes.py`,** without MuJoCo, on a quiet machine, when no run of ours is active; the second starts up to three Python processes and stops only its own. A failure is reported and nothing is repeated without a word | ⟦not answered⟧ |

**On question 6:** the first file has 113 tests. Its author reported all passed; the reviewer's run was refused by the permission system, and nobody tried another way. The second was never run; it is switched off by default. Its duration is not known.
**On question 4:** the page for D45 is on `g4-d45-readings`. The closing check says "ready to run" (`6ce78122`); its three small points are closed in revision 3 (`f598fe7e`). **Revision 3 and the switch added after it (`7d7becc3`) have had no second review.** The scorer counts the approved rule alone; the added rule counts only by a row with your dated "yes" that stood in the decision log before D45 started. Both readings are always printed.

What is entered and done after your answers is prepared, as text only, in [`G4_AFTER_THE_ANSWERS.md`](G4_AFTER_THE_ANSWERS.md).
