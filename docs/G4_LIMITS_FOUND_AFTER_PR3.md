# G4: limits found after PR3, for the plan's list of limits

**The open G4 questions are now put together on one page: [`G4_DECISIONS_AFTER_PR3.md`](G4_DECISIONS_AFTER_PR3.md). This page is an annex to it.** *(2026-12-24, 10:00Z: if the robot is repaired first, limits 7, 19, 20, 25 and 26 must be written anew after the new round. A limit on the risk of a core rotation above 2.0° is missing in RW9: about one in two for 20 clean tours, 15 to 80 % fits the data, `REVIEW_CORE_ROTATION_RISK_2026-12-24.md`, `09e8559f`.)*

**`PROPOSAL`, 2026-12-24. On paper only: `g4-freeze-r3` and the G4 plan are unchanged; the user has not been asked about these limits.** PR3 is unscored; its PASS holds only under exception V8, and the user accepted it on these terms (P-223, 2026-12-24). The two risks behind limit 25 and the core rotation are disclosed in P-227.
"Freeze text" means `PREREG_REV3_CANDIDATE.md` section 12 as it will be after the freeze series, RW4A, RW7 and RW8 (limits 1 to 18). I built it in a temporary git index and read it there.

## 1. Result

**Second version, after the independent review `docs/REVIEW_G4_LIMITS_2026-12-24.md` (`g4-decision-audit`, `d0171fa3`: "usable after changes"). All its points are taken; one only in part (section 1b).**

- **New to the freeze text: eleven limits** (19 to 29). **Corrected: limits 1, 3, 7, 10 and 16,** and seven other sentences of the plan text. **Limit 15 needs a hand edit** (section 4). Limit 18 (RW8) stays as it is.
- **All of this except limit 15 is now a real patch file, as a draft:** `experiments/G7_techreport_checks/drafts/RW9_prereg_limits_19_to_29.patch`, with its proof in `RW9_DRAFT.md` beside it. It is not on `g4-freeze-r3` and not in force.
- **One statement in the freeze text is wrong, in four places:** that no E_z drop was ever recorded (limit 16; section 0.17 (d); section 11 items 28 and 32). The missed drop 28143 was one (`FACT`: its plan has arm A gripping from above, `p97:n+z`; D45 `DESIGN.md` section 1 says the same).
- **An approved choice seems to have been left out.** P-17 approved "narrow J2/J4 to the 1305 spec if the arms are 1305+". P-96 then set the model to revision 1305+. The narrower ranges exist as a switch in `build_model.py`, but it is off, and I found no row that drops the choice.
  Turning it on now would change the robot model and all plans and end PR3's role (P-210 (2)). **The user should hear this before the freeze,** not only read it in a list of limits.

## 1b. Core rotation, counted again from the records

The first version called PR3's 1.751° the narrowest margin. **That was wrong.** `FACT` (`recount_core_rotation_2026-12-24.py`, `g7-techreport-update`; limit 2.0° in a turn):

| Round, arm B's grip | Tours / turns | Largest rotation of the cube in arm A's hand | Turns over 2.0° |
|---|---|---|---|
| **D10, one-layer** | 3 / 15 | **1.817°** (s28145 t12, half turn U2, tour passed) | 0 |
| D10, two-layer | 3 / 9 | 1.519° (s28146 t16) | 0 |
| PR2, one-layer | 5 / 30 | 1.563° (s28160 t8) | 0 |
| PR2, two-layer | 5 / 26 | 2.263° (s28157 t8), 2.195°, 2.155° | **3** |
| PR3, one-layer | 10 / 60 | 1.751° (s28169 t18); next 1.398° | 0 |

**Where I do not follow the review fully (its W4).** It says that the core rotation "cannot be recomputed either". True for the trace, and both scorers do read the stored value. But the records also hold the cube's pose in arm A's gripper at the end of each phase. From the poses before and after the turn, rotation and slip come out the same in **all 140 turns** of the three
pilots (largest difference 5e-10 degrees and 2e-14 mm; same script). So limit 22 names rotation and slip among the values that the scorers only read, and says that these two can be worked out again. The poses come from the same run, so this checks the arithmetic, not the simulator.

## 2. Each limit, its source, and what the freeze text says today

| No. | Limit in one sentence | Label, source | In the freeze text today? |
|---|---|---|---|
| **19** | The joint ranges are those of the maker's robot description, wider than its data sheet, and some plans use this | `FACT`: `ARM_B_LAST_JOINT_2026-12-24.md` section 4, `JOINT_RANGE_DECISION_2026-12-24.md` (`g5-plan-from-camera`); `PHASE_2_ROBOT_MODEL_FINDINGS.md` lines 89, 90, 127. Counted again by me: 17 of 132 carries, 10 of 26 tours; PR3 9 of 51, 5 of 10 | **No.** Only "Simulation only" (limit 1) and "Menagerie joint parameters" (section 0.6) |
| **20** | The wrist of arm B turns back too fast for the real arm, and comes within 3.4° (so far 2.2°) of its end stop | `FACT` for commands and ranges: same reports, sections 2, 4 and 8 | **No.** Only the speed of carries is capped (section 8) |
| **21** | The robot is commanded by joint torques, which the real xArm does not accept | `FACT`: P-134 | **No** |
| **22** | The values of a turn come from one measuring program; both scorers read them | `FACT`: `PR3_INDEPENDENT_LOOK_2026-12-24.md` finding 3; `criteria.py:893`, `verify_g4.py:562`; section 1b | **No,** and sections 5 and 7.5 said "recomputes every criterion"; corrected in RW9 |
| **23** | How far the pads sink into the cube is recorded but not judged | `FACT`: same report, finding 4; up to 1.993 mm in D10, 1.937 in PR2, 1.915 in PR3 | **No** |
| **24** | Short force peaks, forces between cubies and the first seconds of a tour are not visible | `FACT`: same report, section 2 and finding 8 | **No** |
| **25** | The release check can stop a good tour, and its "ok" says less than it seems | `INFERENCE` for the chance, `FACT` for the rest: `RELEASE_CHECK_RISK_2026-12-24.md` with its corrections, `ONE_MORE_LOOK_CLAIM_2026-12-24.md`; `docs/G4_DROP_CHECK_DECISION.md` | **Half.** Limit 16 has the missed drop and the delays, nothing on false stops in new tours |
| **26** | Nothing longer than 33 operations was ever run, and some arm movements occurred only once | `FACT`: records; `experiments/D61_g6_long_plans/REVIEW_2026-12-24.md` R1; section 0.3 | **Half.** Section 0.3, with old numbers |
| **27** | All tours begin with a start sequence that no gate has tested | `FACT`: `docs/AUDIT_SECOND_OPINION_2026-12-24.md` section 2 (`g4-decision-audit`) | **Half.** Section 2 names B1c, not the missing re-validation |
| **28** | The noise of the force sensor is assumed; the release check rests on it | `ASSUMPTION` of section 0.6; review M2 | **Half.** Section 0.6, not among the limits |
| **29** | Exact repeats were shown on one computer only | `FACT`: technical report 6.5; review M3 | **No** |
| 1 | The unsettled fit of the magnets comes with G1 | second audit reading, section 1; review M4 | No |
| 3 | One-layer grip only, chosen after PR2 | P-211; review M1 | Only inside limits 15 and 17 |
| 7 | The narrowest margins are out of date | section 1b; handoff: 0.343 mm (PR2), 0.687° (PR3) | Old numbers |
| 10 | The slip during carries has no limit, and PR3 saw more of it | `FACT`: PR3 up to 1.842 mm in a carry, 3.328 mm over two | "Reported, not judged", old numbers |
| 15 | Three practice rounds, the last passed under an exception | P-207, P-209; `PR3_CRASH_EXCEPTION_BEFORE_READING.md` | Old: "two rounds". By hand, section 4 |
| 16 | see section 1 | as 25 | wrong sentence |
| 18 | The cube states are stored labels | V3-12 | **Yes (RW8)** |

**Does RW8 contradict limit 22? No.** RW8 speaks of the cube's *state* (which sticker is where): it can be checked against the moves. Limit 22 speaks of *angles and distances*, and its last sentence names the difference.

## 3. Proposed text

Word for word as in the draft patch (made from the same source, `build_rw9_draft.py`).

**New limits, after limit 18:**

> 19. **Joint ranges of the maker's robot description, not of its data sheet.** The model lets joint 2 go to 120° and joint 4 to −11°. Both values are the maker's own (robot description, developer manual); its data sheet for the current xArm7 ends at 116° and −6°. The narrower ranges had been approved (P-17, P-97 (4)) and were not applied; ⟦FILL: joint range and speed row⟧. In the unscored pilots 17 of 132 carries, in 10 of 26 tours, were planned with arm A's joint 2 exactly at 120.0° (PR3: 9 of 51 carries, 5 of 10 tours). A robot with the narrower range could not carry out these plans as they are. "Feasible" in this text means: within the joint ranges of the model. In the scored plans: ⟦FILL: number of carries and tours with arm A's joint 2 above 116°⟧.
> 20. **In the simulation the wrist of arm B turns back faster than the real one can.** After each turn arm B's last joint turns back in one second, with the hand open but still around the cube, which arm A holds. The commanded peak is 283, 424 or 565°/s for a way back of 180, 270 or 360°. The maker states at most 180°/s, and the project's own limit of the same size (R2-17, kept by P-97 (4)) was not built in. In PR3 this concerned 29 of 60 turns. The real speed is not recorded. The same joint comes close to its end stop: a half turn on arm B's nearest side (+x), after two handoffs for which B had turned its fingers by 90° each, is commanded to 3.4° from the stop, with corrections to 2.2° so far. No code checks this angle and no record holds it. At the stop a turn would end short, or the tour would stop.
> 21. **Commands the real arm does not take.** Both arms are controlled by joint torques. The real xArm accepts only positions or speeds (P-134).
> 22. **One measuring program.** The angle of a turn, the rotation and the slip of the cube in arm A's hand, the drift of the other layers and the pressing of cubies into each other are measured by one program during the run and stored, and both scorers read the stored values. That both scorers agree therefore does not test the measurement. The trace holds no rotation of the cube and no angle of a cubie. Rotation and slip of the cube in the hand can be worked out again from the poses stored at the end of each phase (done after PR3: the same values in all 140 turns of the three pilots); these poses come from the same run. Turn angle, drift and pressing cannot be worked out again without a new run. (The cube states of limit 18 can at least be checked against the moves.)
> 23. **Sinking pads are not judged.** The finger pads sink into the cube by up to 2.0 mm in the pilots (PR3: 1.9 mm). This is recorded, no criterion judges it, and it is not shown that real pads do the same.
> 24. **Not visible in the records:** force peaks shorter than 5 ms, the forces between cubies, and the first seconds of each tour (the pick-up from the stand), for which only summary values exist.
> 25. **The release check can stop a good tour by mistake.** One such stop fails the tour, and with it G4. From recorded data, the chance of at least one false stop in 20 clean tours was estimated before the scored run at about 23 % (bootstrap range 0 to 53 %; the true value is above 0). The figure rests on 15 one-layer tours; one single release makes most of it (without it about 4 %). An "ok" means that B carries weight, not that A has let go: in 59 of 82 releases of PR3 A still touched the cube. The robot acts on the check only when the release phase has ended, 1.2 to 1.9 s after the decision in the six recorded drops; the 0.2 s limit judges the recorded decision, not the reaction. All six drops recorded at a release had B's hand open.
> 26. **Tested length.** No tour before the scored run had more than 33 operations or 20 handoffs; the planned scored tours can have up to 24 handoffs (§0.3). Of 39 different movements of arm A in PR3 (counted as different if any joint ends more than 0.2 rad apart), 10 occurred only once, and a new one still appeared in the ninth tour.
> 27. **The start sequence.** Each tour begins with the start B1c (arm A first closes to a wide cage, squares the cube, then grips), not with the start B0 that passed G2. B1c was checked only in unscored runs; the separate re-validation foreseen in P-160, P-163 and P-164 (7) was not carried out. The scored run tests B1c for G4's start range only (within 1 mm and 1 degree), and only as part of a whole tour.
> 28. **Assumed noise of the force sensor.** The release check was built and judged with noise of 0.1 N, independent in each sample, without drift. A real sensor may behave differently.
> 29. **One computer.** That a run repeats exactly was shown on one computer with one set of versions only.

**Corrections in other places:**

| Section | Old words | New words |
|---|---|---|
| 0.17 | C2c: 0 of 193 clean false positives, | C2c: 0 of 193 clean false positives in recorded runs (not the rate to expect: §12 item 25), |
| 0.17 (d) | No recorded E_z drop exists, so C2c's detection in the E_z geometry is untested. | The only recorded E_z drop is 28143, which C2c's window missed; it has not been tested further in the E_z geometry. |
| 1 | every op of every scored plan passes `compile.py`'s static checks (recorded clearances, | every op of every scored plan passes `compile.py`'s static checks (feasible = within the joint ranges of the model, §12 item 19; recorded clearances, |
| 5 | recomputes every criterion from them with its own copy of the limits. | judges every criterion from them with its own copy of the limits. Turn angle, drift, cubie penetration, core rotation and core slip are measured once, by the executor; the script reads these stored values and does not measure them again (§12 item 22). |
| 7.5 | recomputes each criterion from raw record values (never the stored `ok_*` flags), | judges each criterion from the stored record values, never the stored `ok_*` flags (what it cannot measure again: §12 item 22), |
| 11 item 28 | no E_z drop is recorded, and the injection tests (D45) | the only recorded E_z drop (28143) was missed, and the injection tests (D45) |
| 11 item 32 | No recorded E_z drop exists, so C2c's E_z detection is untested; | The only recorded E_z drop is 28143, which C2c's window missed; it has not been tested further there; |
| 12 item 1 | 1. Simulation only; every `ASSUMPTION` of §0.6 applies. | 1. Simulation only; every `ASSUMPTION` of §0.6 applies, with the limits of G1 and G2, including the unsettled fit of the magnets in a real piece. |
| 12 item 3 | it costs about 2.7 handoffs and 0.21 modelled h per draw (D35 §4 (a)). | it costs about 2.7 handoffs and 0.21 modelled h per draw (D35 §4 (a)). Arm B receives the cube only with the one-layer grip (c1), a restriction made after PR2's results (P-211). Nothing is claimed for the two-layer grip, which failed 3 of 5 PR2 tours. |
| 12 item 7 | core rotation 1.389° against 2.0° (28128 t10, D31); handoff translation 0.315 mm against 1 mm (FRP §0). | core rotation 1.817° against 2.0° (D10 s28145 t12, one-layer grip); in PR3 1.751° (s28169 t18; the next largest 1.398°); in PR2's two-layer tours it was exceeded three times (up to 2.263°). Handoff: 0.343 mm against 1 mm (PR2) and 0.687° against 2° (PR3). |
| 12 item 10 | 2.71 mm over two consecutive carries in one holding segment) | 2.71 mm over two consecutive carries in one holding segment; in PR3 up to 1.84 mm per carry and 3.33 mm over two carries) |
| 12 item 10 | It is reported, not judged (§5.3), and | It is reported, not judged (§5.3); there is no limit for it, so a larger slip would not fail a tour by itself; and |
| 12 item 16 | no E_z drop has been recorded, so detection in that geometry rests on | the only recorded E_z drop is 28143, which this check missed; the second watch (P-184 (3)) stopped the repeated tour 0.04 s after the last contact. That watch is off in normal releases. More evidence in that geometry rests on |

## 4. Which patch, what is hashed, and the hand edits

- **RW9** goes onto the review branch after RW8 and **before the hand edits P1 to P13,** which change some of the same paragraphs. RW4A, RW4B, RW7, RW8 and the series keep their hashes; only RW9 and the results after it are new. Hash, order and proof: `RW9_DRAFT.md`.
- If the text went into RW8 or 01R instead, their hashes and everything after them would change. **Do not.**
- **Its marks stay open:** `⟦FILL: joint range and speed row⟧` (the user's answer to question 2) and `⟦FILL: number of carries and tours ...⟧` (after the scored plans are computed). `fill_check.py` stops the freeze while a mark is left.
- **Also needed:** one row, `P-⟦n⟧ | G4 limits 19 to 29 and corrections (RW9); adds disclosure only |` ⟦not recorded; P-214 may cover it⟧. The draft in `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` gets the text through the usual copy.

**For the list of hand edits** (P1 to P13 in `FREEZE_COMMIT_EDITS.md` on `g4-freeze-r3`; to be entered there by its author, **not done here**). Without this entry the disclosure of V8 is easily forgotten:

| # | Place | Old | New |
|---|---|---|---|
| **P3a** | section 12 item 15 | "**Two pre-freeze pilot rounds** ... round 2, the last allowed ..." | Three rounds: D10 2 of 6, PR2 7 of 10, PR3 ⟦FILL: result as accepted⟧. PR3 ran with the one-layer grip only, chosen after PR2's results (P-211), and **under exception V8:** its second start was ended by a crash during the third tour; one resume by hand was allowed and two items of the kill-and-resume check were waived, decided after launch and, by the project's account, before any result was seen; without V8 it would not have passed. All three rounds are reported with any G4 result, with every change between them |

## 5. Do older texts claim that the plans suit the real xArm7?

**No text says so outright;** README, reports and plan all say "simulation only". These places suggest more than is shown, or give a margin without saying that it is measured against the model's wider range:

| Place | Words | Proposal |
|---|---|---|
| `README.md` line 49 | "2 × UFACTORY xArm7, revision 1305+ (... UFACTORY xarm_ros2 limits and meshes)" | **Correct it:** the joint ranges are not those of revision 1305 (section 6) |
| `README.md` line 40 | "1,000/1,000 random six-move sequences planned" | add what was checked (section 6) |
| `README.md` lines 127-128 | limitations of the two-arm gate | add joint ranges, speed and torque commands (section 6) |
| Technical report 2.2 | "Two xArm7 1305+ models" | done: joint ranges and speeds added |
| Technical report 6.5 | "arm B's joint-limit margin of 19.1° is the tightest kinematic margin" | **was too wide:** true for G2 only. In G4's plans arm A's joint 2 has 0.0°. Done today |
| `docs/writeup/G1_G2_DRAFT.md` line 454, G2 report lines 151 and 170, `docs/VALIDATION_PLAN.md` line 54 | margins "arm B 19.1°, arm A 28.9°", "validated ... limits" | G2 is signed off: not edited. `INFERENCE`: arm B's narrow joint there is joint 4 near −11° (`D22_face_reach/README.md`), so against the maker's −6° about 14° are left. G2's results do not depend on it |
| `docs/writeup/G1_G2_SUMMARY.md` line 9 | "the way real arms would have to" | "by grip and friction alone" |
| G4 plan section 1; `docs/VALIDATION_PLAN.md` line 77 | "only (kinematically) feasible ... actions" | section 4 above; say it again at the G4 sign-off |
| `docs/DECISION_LOG.md` P-108, title | "two real xArm7 + G2 arms" | a record, not edited. "Real" there means the full robot model instead of a stand-in |

**A second approved requirement that was not carried out (corrected 2026-12-24; first called "an old gap" here):** R2-17, joint speed at most 3.14 rad/s, was kept by P-97 (4), as R2-15 was (chain: annex 2 of the decision page). No later text or code enforces it for arm B's last joint. 59 of G2's 128 scored trials use the same way back (283°/s). *(Corrected 09:27Z: the hand is open then but still around the cube, not away from it; arm A holds the cube, and the records show no contact effect.)* The results stand; a statement about real hardware would not.
The fingers never exceed their upper limit (at most 139 mm/s in PR3 against 225). Source: `JOINT_RANGE_DECISION_2026-12-24.md` section 8 (`g5-plan-from-camera`, `515c8236`).

## 6. README: draft wording (not applied; `README.md` is on `main`)

**Now** (independent of any G4 result; limits 19, 20, 21):
- **Line 49:** "2 × simulated UFACTORY xArm7 (MuJoCo Menagerie model with UFACTORY's meshes and torque limits for revision 1305+). The joint ranges are those of UFACTORY's robot description, not of its data sheet, which is narrower (joint 2: 116° instead of 120°)"
- **Line 40, evidence:** "1,000/1,000 random six-move sequences planned (grasps and steps; some compiled plans use a joint angle outside UFACTORY's data sheet)"
- **Lines 127-128:** "Limitations include: simulation only; ...; modelled friction, turning torque and force sensor. In the simulation the wrist of the turning arm goes back faster than the real one can, and the arms are commanded by joint torques, which the real xArm does not accept."

**With any G4 result** (also PR3's; limits 19, 22, 25, 26):
- "In the three pilots 17 of 132 carries were planned at a joint angle outside UFACTORY's data sheet."
- "The check that notices a dropped cube can also stop a good tour by mistake: from recorded data, a chance of about 23 % for 20 tours (range 0 to 53 %). It missed one of six recorded drops at first look."
- "The turn angles come from one measuring program. No tour had more than 33 operations."

## 7. Other limits in today's reports, not proposed for the list

| Finding | Why not in the list | Where it is said |
|---|---|---|
| The recorded wall times differ from the file times (762 to 1,426 s too short for three tours, 156 to 213 s too long for two), cause unknown | no criterion uses them; the time limit does | goes with row 4b (question A3) |
| 0 of 10 tours still allows a failure rate of 25.9 %; handoffs and turns are not independent | the plan has such bounds (section 6) | technical report 4.4.9 |
| Counts of contact with stand, table and the other arm are stored values, all 0 | same kind as limit 22 | - |
| That a repeated tour gives the same result was not tested on PR3 | section 7.6 tests it in the scored run | G4 report |
| Whether arm A holds the cube as well at 120° as elsewhere | not checked by anybody | open question of the joint report, section 5 (5) |
| D45: its review has two high and six medium findings on the readings page and said "not ready"; closed since, closing check "ready" (`g4-d45-readings`, `6ce78122`) | concerns D45, not G4's claim | before D45 starts |

## 8. Not checked

Measured joint angles (the records hold none for these joints); the maker's data sheet itself (taken from the project's source notes); plans of the scored draws (not compiled yet); the reports' numbers beyond those marked as counted by me; G5 and G6 texts.
