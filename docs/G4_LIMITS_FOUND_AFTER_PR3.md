# G4: limits found after PR3, for the plan's list of limits

**The open G4 questions are now put together on one page: [`G4_DECISIONS_AFTER_PR3.md`](G4_DECISIONS_AFTER_PR3.md). This page is an annex to it.**

**`PROPOSAL`, 2026-12-24. On paper only: `g4-freeze-r3`, `main` and all G4 files are unchanged. The user has answered nothing.** PR3 is unscored; its PASS holds only under exception V8 and is not accepted yet.
"Freeze text" means `PREREG_REV3_CANDIDATE.md` section 12 as it will be after the freeze series, RW4A, RW7 and RW8 (limits 1 to 18). I built it in a temporary git index and read it there.

## 1. Result

- **New to the freeze text: nine limits** (19 to 27 below; 27 added later the same day). **Four existing limits need a correction:** 7, 10, 15 and 16. Limit 18 (RW8) stays as it is.
- **One statement in the freeze text is wrong, in three places:** limit 16 says "no E_z drop has been recorded"; section 0.17 (d) and section 11 item 32 say "No recorded E_z drop exists". The missed drop 28143 was one (`FACT`: its plan has arm A gripping from above, `p97:n+z`; D45 `DESIGN.md` section 1 says the same).
- **An approved choice seems to have been left out.** P-17 approved "narrow J2/J4 to the 1305 spec if the arms are 1305+". P-96 then set the model to revision 1305+. The narrower ranges exist as a switch in `build_model.py`, but it is off, and I found no row that drops the choice.
  Turning it on now would change the robot model and all plans and end PR3's role (P-210 (2)). **The user should hear this before the freeze,** not only read it in a list of limits.

## 2. Each limit, its source, and what the freeze text says today

| No. | Limit in one sentence | Label, source | In the freeze text today? |
|---|---|---|---|
| **19** | The simulated arms may bend further than the maker's current xArm7, and some plans use this | `FACT`: `ARM_B_LAST_JOINT_2026-12-24.md` section 4 (`g5-plan-from-camera`, `8bd29c74`); `PHASE_2_ROBOT_MODEL_FINDINGS.md` lines 89, 90, 127. **Counted again by me from the plans:** 17 of 132 carries in 10 of 26 tours, always arm A's joint 2 at 120.0°; PR3: 9 of 51 carries, 5 of 10 tours; no other joint angle written in the plans is outside (for arm B they hold only the turns on the sides ±y) | **No.** Only "Simulation only" (limit 1) and "Menagerie joint parameters" (section 0.6) |
| **20** | Joint speed has no limit in the model; the way back of arm B's last joint is 1.6 to 3.1 times too fast for the real arm in about half of the turns, and the joint comes within 3.4° of its end | `FACT` for the ranges and the code (same report, sections 2 to 4; `two_arm.py`: every way back takes one second). `INFERENCE` for the speed, checked by me: 360° in 1 s has a peak of 565°/s, 180° has 283°/s; stated: 180°/s | **No.** The text caps only the speed of carries (3.0 rad/s, section 8) |
| **21** | The robot is commanded by joint torques, which the real xArm does not accept | `FACT`: P-134; G1/G2 write-up. **Not in the request; found while checking** | **No** |
| **22** | Turn angle, drift and pressing of cubies come from one measuring program and cannot be recomputed from the traces | `FACT`: `PR3_INDEPENDENT_LOOK_2026-12-24.md` finding 3 (`833272f9`) | **No, and other places suggest more:** section 5 says that the verdict script "recomputes every criterion from" the raw values, section 7.5 "from raw record values". For these numbers the raw value is the stored one |
| **23** | How far the pads sink into the cube is recorded but not judged | `FACT`: same report, finding 4; up to 1.915 mm in PR3; by my count 1.937 in PR2, 1.993 in D10 | **No** |
| **24** | Short force peaks, forces between cubies and the first seconds of a tour are not visible | `FACT`: same report, section 2 and finding 8 | **No** |
| **25** | The release check can stop a good tour, and its "ok" says less than it seems | `INFERENCE` for the chance, `FACT` for the rest: `RELEASE_CHECK_RISK_2026-12-24.md` with its corrections, `ONE_MORE_LOOK_CLAIM_2026-12-24.md`, look finding 5; `docs/G4_DROP_CHECK_DECISION.md` | **Half.** Limit 16 has the missed drop and the delays. It has no word on false stops in new tours; section 0.17 still says "0 of 193 clean false positives" |
| **26** | Nothing longer than 33 operations was ever run, and some arm movements occurred only once | `FACT`: PR3 records (D10 30, PR2 32, PR3 33 operations; at most 20 handoffs); `experiments/D61_g6_long_plans/REVIEW_2026-12-24.md` R1. Planned scored tours can have 24 handoffs (section 0.3) | **Half.** Section 0.3 says "longer and less tested than the run tours", with old numbers |
| **27** | All tours begin with a start sequence that no gate has tested | `FACT`: `docs/AUDIT_SECOND_OPINION_2026-12-24.md` section 2 (`g4-decision-audit`, `ae985864`); no row drops the re-validation | **Half.** Section 2 names B1c as the start; nothing says that its re-validation is missing |
| 7 | The narrowest margin is out of date | `FACT`: PR3 1.751° of 2.0° (s28169, t18) | Old: "core rotation 1.389° against 2.0°" |
| 10 | The slip of the cube during carries has no limit, and PR3 saw more of it than the text says | `FACT`: PR3 up to 1.842 mm in a carry, 3.328 mm over two carries (look, section 3) | **Yes:** "reported, not judged". Old numbers: 0.77-1.83 mm and 2.71 mm |
| 15 | There were three practice rounds, not two, and the last passed under an exception | `FACT`: P-207, P-209; `PR3_CRASH_EXCEPTION_BEFORE_READING.md` | Old: "Two pre-freeze pilot rounds ... round 2, the last allowed". **I found no edit for this item** in the list P1 to P13 of `FREEZE_COMMIT_EDITS.md` |
| 16 | see section 1 | as 25 | wrong sentence, no false stops |
| 18 | The cube states are stored labels | V3-12 | **Yes (RW8)** |

**Does RW8 contradict limit 22? No.** RW8 speaks of the cube's *state* (which sticker is where): it can be checked against the moves, and the look did that with its own cube model. Limit 22 speaks of *angles and distances*: they cannot be checked against anything stored. A reader could mix the two up, so 22 should
stand after 18 and name the difference, as below. For both the tour would have to be run again.

## 3. Proposed text

**New limits, after limit 18:**

> 19. **Joint ranges wider than the maker's.** The robot model lets joint 2 go to 120° and joint 4 to −11°; the maker's data for the current xArm7 end at 116° and −6°. In the unscored pilots 17 of 132 carries, in 10 of 26 tours, were planned with arm A's joint 2 exactly at 120.0° (PR3: 9 of 51 carries, 5 of 10 tours). A
>     robot with the narrower range could not carry out these plans as they are. "Feasible" in this text means: within the ranges of the model. In the scored plans: ⟦FILL: number of carries and tours with arm A's joint 2 above 116°⟧.
> 20. **No limit on joint speed.** After each turn arm B's last joint turns back in one second, with the hand open but still around the cube, which arm A holds. The commanded peak is 283, 424 or 565°/s after 180, 270 or 360°; the maker states at most 180°/s. In PR3 this concerned 29 of 60 turns, 9 of them quarter turns. The real speed is not recorded. At half turns on side +x after two changes of
>     the pads, the same joint is commanded to 3.4° from its end stop. No code checks this angle and no record holds it. At the stop a turn would end short, or the tour would stop.
> 21. **Commands the real arm does not take.** Both arms are controlled by joint torques. The real xArm accepts only positions or speeds (P-134).
> 22. **One measuring program.** The angle of a turn, the drift of the other layers and the pressing of cubies into each other are measured by one program during the run and stored. The traces hold no cubie angles, so neither scorer can recompute them; that both scorers agree does not test the
>     measurement. (The cube states of limit 18 can at least be checked against the moves; these numbers cannot.)
> 23. **Sinking pads are not judged.** The finger pads sink into the cube by up to 1.9 mm in PR3. This is recorded, no criterion judges it, and it is not shown that real pads do the same.
> 24. **Not visible in the records:** force peaks shorter than 5 ms, the forces between cubies, and the first seconds of each tour (the pick-up from the stand), for which only summary values exist.
> 25. **The release check can stop a good tour by mistake.** From recorded data, the chance of at least one false stop in 20 clean tours was estimated before the scored run at about 23 % (bootstrap range 0 to 53 %; the true value is above 0). An "ok" means that B carries weight, not that A has let go: in 59 of 82
>     releases of PR3 A still touched the cube. The robot acts on the check only when the release phase has ended, 1.2 to 1.9 s after the decision in six recorded drops; the 0.2 s limit judges the recorded decision, not the reaction. All recorded drops had B's hand open.
> 26. **Tested length.** No tour before the scored run had more than 33 operations or 20 handoffs. Of 39 different movements of arm A in PR3, 10 occurred only once, and a new one still appeared in the ninth tour.
> 27. **The start sequence.** Each tour begins with the start sequence B1c, not with the start B0 that passed G2. B1c was checked only in unscored runs; the separate re-validation foreseen in P-160, P-163 and P-164 (7) was not carried out. The scored run tests B1c for G4's start range only (within 1 mm and 1 degree), and only as part of a whole tour.

**Corrections of existing limits:**

> 7, instead of "core rotation 1.389° against 2.0° (28128 t10, D31)": "core rotation 1.751° against 2.0° (PR3 s28169 t18; the next largest 1.398°)".
>
> 10, after "2.71 mm over two consecutive carries in one holding segment": "; in PR3 up to 1.84 mm per carry and 3.33 mm over two carries". After "It is reported, not judged (§5.3)": "; there is no limit for it".
>
> 15: to be rewritten for three rounds: D10 2 of 6, PR2 7 of 10, PR3 ⟦FILL: result as accepted⟧ with c1 only, chosen after PR2, and with exception V8 (one resume by hand after a crash, two check items waived, decided after launch).
>
> 0.17 (d) and 11 item 32, instead of "No recorded E_z drop exists, so C2c's detection in the E_z geometry (item 32: C2c's E_z detection) is untested": "The only recorded E_z drop is 28143, which C2c's window missed; more tests in that geometry are missing".
>
> 16, instead of "no E_z drop has been recorded, so detection in that geometry rests on": "the only recorded E_z drop is 28143, which this check missed; the second watch (P-184 (3)) stopped the repeated tour 0.04 s after the last contact. That watch is off in normal releases. More evidence in that geometry rests on".

## 4. Which patch, and what must be hashed again

**Recommended: leave every existing patch alone and make a new one, "RW9",** candidate only, on the review branch after RW8.

| Sentence | Goes into | Hashed again |
|---|---|---|
| 19 to 27 | RW9, right after limit 18, so it needs RW8 first | only RW9 (new) and the results after it. RW4A, RW4B, RW7, RW8 and the series keep their hashes |
| 7, 10, 16; 0.17 (d); 11 item 32 | RW9 as well | the same |
| 15 | the hand-written rewrite, beside P1 to P3, because the user's answer decides the text | none; add it to the list P1 to P13 |

- *Tried in a temporary index, nothing kept in the branch:* limits 19 to 27 with the changes of 7, 10, 16, 0.17 (d) and 11 item 32 (last tried 09:31Z) apply cleanly after RW8, with and without RW4A and RW7, in three orders with the same end result where the same patches are used; without RW8 they do not apply. RW4B (another time limit) was not tried. `fill_check.py` will stop the freeze while a new `⟦FILL⟧` mark is left.
- *If the text went into RW8 instead:* RW8's SHA-256 (`801f0dab…`), the four result blobs that contain it (`a53712b2`, `caa0315b`, `f630e59e`, `42427a5a`), row C8 and the runbook step P12 would all change.
- *If 01R were changed* (it wrote part of limit 16 and limit 17): its hash, the base blob `17ff6ac8`, and with it RW4A, RW4B, RW7 and RW8, the pins in `apply_freeze_patches.sh` and its tests. **Do not.**
- **Also needed:** one row, `P-⟦n⟧ | G4 limits 19 to 27 and corrections of 7, 10, 16, 0.17 (d), 11 item 32; adds disclosure only |` ⟦not recorded; P-214 may cover it⟧, and fills for the two `⟦FILL⟧` marks. The draft in `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` gets the text through the usual copy (section 2.8 there).
- **Two places outside section 12** should be made exact in the rewrite: the evidence for "Planner generates only feasible ... actions" (section 1: add "within the model's joint ranges, limit 19") and "recomputes every criterion" (sections 5 and 7.5: add "from the stored values; limit 22").

## 5. Do older texts claim that the plans suit the real xArm7?

**No text says so outright;** README, reports and plan all say "simulation only". These places suggest more than is shown, or give a margin without saying that it is measured against the model's wider range:

| Place | Words | Proposal |
|---|---|---|
| `README.md` line 49 | "2 × UFACTORY xArm7, revision 1305+ (... UFACTORY xarm_ros2 limits and meshes)" | **Correct it:** the joint ranges are not those of revision 1305 (section 6) |
| `README.md` line 40 | "1,000/1,000 random six-move sequences planned" | add what was checked (section 6) |
| `README.md` lines 127-128 | limitations of the two-arm gate | add joint ranges, speed and torque commands (section 6) |
| Technical report 2.2 | "Two xArm7 1305+ models" | done today: joint ranges and speeds added |
| Technical report 6.5 | "arm B's joint-limit margin of 19.1° is the tightest kinematic margin" | **was too wide:** true for G2 only. In G4's plans arm A's joint 2 has 0.0°. Done today |
| `docs/writeup/G1_G2_DRAFT.md` line 454, G2 report lines 151 and 170, `docs/VALIDATION_PLAN.md` line 54 | margins "arm B 19.1°, arm A 28.9°", "validated ... limits" | G2 is signed off: not edited. `INFERENCE`: arm B's narrow joint there is joint 4 near −11° (`D22_face_reach/README.md`), so against the maker's −6° about 14° are left. G2's results do not depend on it |
| `docs/writeup/G1_G2_SUMMARY.md` line 9 | "the way real arms would have to" | "by grip and friction alone" |
| G4 plan section 1; `docs/VALIDATION_PLAN.md` line 77 | "only (kinematically) feasible ... actions" | section 4 above; say it again at the G4 sign-off |
| `docs/DECISION_LOG.md` P-108, title | "two real xArm7 + G2 arms" | a record, not edited. "Real" there means the full robot model instead of a stand-in |

**A second approved requirement that was not carried out (corrected 2026-12-24; first called "an old gap" here):** R2-17, joint speed at most 3.14 rad/s, was kept by P-97 (4), as R2-15 was (chain: annex 2 of the decision page). No later text or code enforces it for arm B's last joint. 59 of G2's 128 scored trials use the same way back (283°/s). *(Corrected 09:27Z: the hand is open then but still around the cube, not away from it; arm A holds the cube, and the records show no contact effect.)* The results stand; a statement about real hardware would not.
The fingers never exceed their upper limit (at most 139 mm/s in PR3 against 225). Source: `JOINT_RANGE_DECISION_2026-12-24.md` section 8 (`g5-plan-from-camera`, `515c8236`).

## 6. README: draft wording (not applied; `README.md` is on `main`)

- **Line 49:** "2 × simulated UFACTORY xArm7 (MuJoCo Menagerie model with UFACTORY's meshes and torque limits for revision 1305+). The joint ranges are the wider ones of UFACTORY's robot description, not those of the 1305 data sheet (joint 2: 120° instead of 116°), and joint speed is not limited"
- **Line 40, evidence:** "1,000/1,000 random six-move sequences planned (grasps and steps; some compiled plans use a joint angle that the current xArm7 does not reach)"
- **Lines 127-128:** "Limitations include: simulation only; ...; modelled friction, turning torque and force sensor; torque commands, joint speeds and joint ranges that the real arm does not offer."
- **G4 part, with the PR3 status text:** "In the three pilots 17 of 132 carries were planned at a joint angle beyond the maker's current range, so these plans could not all be run on that robot."

## 7. Other limits in today's reports, not proposed for the list

| Finding | Why not in the list | Where it is said |
|---|---|---|
| The recorded wall times differ from the file times (762 to 1,426 s too short for three tours, 156 to 213 s too long for two), cause unknown | no criterion uses them; the time limit does | goes with row 4b (question A3) |
| 0 of 10 tours still allows a failure rate of 25.9 %; handoffs and turns are not independent | the plan has such bounds (section 6) | technical report 4.4.9 |
| Counts of contact with stand, table and the other arm are stored values, all 0 | same kind as limit 22 | could be added to 22 |
| That a repeated tour gives the same result was not tested on PR3 | section 7.6 tests it in the scored run | G4 report |
| Whether arm A holds the cube as well at 120° as elsewhere | not checked by anybody | open question of the joint report, section 5 (5) |
| D45: its review has two high and six medium findings on the readings page and says "not ready to run against this page yet" (`g4-d45-readings`, `a651eda2`) | concerns D45, not G4's claim | before D45 starts |

## 8. Not checked

Measured joint angles (the records hold none for these joints); the maker's data sheet itself (taken from the project's source notes); plans of the scored draws (not compiled yet); the reports' numbers beyond those marked as counted by me; G5 and G6 texts.
