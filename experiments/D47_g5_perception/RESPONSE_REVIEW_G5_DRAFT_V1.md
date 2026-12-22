# Response to the review of G5 draft v1 (2026-12-22; UNSCORED)

Answers `REVIEW_G5_DRAFT_V1.md` (`79efeff5`), finding by finding. **v2** = `PHASE_5_G5_PREREGISTRATION_DRAFT_v2.md`.
**REC2** = `G5_RECOMMENDATIONS_2026-12-22_v2.md`. **W-n** = the needed-work table, v2 §10.

I accept all 18 findings. "Designed" means the draft now holds a test that can fail. It does not mean the capability
exists. Three choices differ from the reviewer's suggested wording; they are listed under "Open for the coordinator".

## High findings

| # | Answer | Where | Still needed |
|---|---|---|---|
| 1 S8b conditions, always stopping | **Designed.** All 36 S8b tours run under held-out appearance, placement or sensor draws. ≥ 10 of 12 clean tours must be completed. 0 wrong KNOWN readings is a line. The verdict code must fail an always-stop dummy. The clean-tour rule is now a real line (H8) | v2 §1.1, §3.4, §7.2 | W-6; about 105-139 h for S7 and S8b |
| 2 Slip | **Designed, not solved.** The camera compares the cube pose relative to the gripper within one grasp. 240 slip pairs in S8a, CF4 in S8b, both on the camera record. If it does not work, G5 is NOT PASSED | v2 §2.4, §4.2; REC2 G5-11, G5-17 | W-3, W-4 |
| 3 No perception-based planner | **Designed.** Hidden robot-made scramble, then solver and planner from the reading only; an offline swap test on 60 states | v2 §2.3; REC2 G5-16 | W-6, W-11 |
| 4 Calibration holds simulator truth | **Designed.** Calibration from images of a target held by arm A, for moved cameras too. The fallback is removed, which also removes the contradiction in v1 | v2 §2.2 | W-2 |
| 5 Pose not measured | **Designed.** H10: 0.7 mm and 1.0°, from the ±2 mm grasp tolerance minus arm B's 1.3 mm error. Judged only on states with a pose offset, beside the error of the robot's own belief | v2 §2.4 | W-3 |
| 6 Fault line of 0 | **Changed** to a rate by state, from a stated need: about one lost camera per tour. The alias test is to be fixed in development step 16 first | v2 §2.1, §5.2; REC2 G5-2 | W-1 |
| 7 Weak held-out part | **Changed.** Four groups of 60, each with 0 wrong and ≥ 37 identified. The sensor group uses effects development never simulated. Cameras move at least 2° and 2 %. Headlight and sticker colour are back; 2 px blur is listed as dropped | v2 §3.3; REC2 G5-14 | W-9 |
| 8 Colour interface | **Fixed.** Runtime code sees only P. X and X * P exist on the verdict side only | v2 §2.5; REC2 G5-15 | none in the text; a static test |

## Medium findings

| # | Answer | Where |
|---|---|---|
| 9 Declared start | Forbidden at runtime; the belief starts from the first KNOWN reading; a test with a wrong declared start | v2 §7.1, §7.2; W-7 |
| 10 H3 in S8a | 350 turned states, beliefs from the estimator's own readings, lower bound by state, minimum numbers of usable states | v2 §3.3, §5.3 |
| 11 View-2 exposure | Disclosed; a metered run at nominal is required before S2 | v2 §0 item 8; W-5 |
| 12 D54 exception | Switched off | v2 §2.3; REC2 G5-10 |
| 13 Noise streams | `kind` added; one fixed pattern per state and camera | v2 §3.5 |
| 14 Runtime rule and settings | Forbidden: level and seed of a frame. Constants disclosed | v2 §7.1 |
| 15 Dropped criteria | Silhouette and sticker-shift lines restored. The 95 % line is dropped openly and replaced by H8 and H9 | v2 §2.2, §9.1 |

## Low findings and errors of fact

| Item | Answer |
|---|---|
| 16 s28158 | Exception written into the exclusion list |
| 17 Source pointers | Every row names file, branch and commit |
| 18 Counting the 300 | Main states only; a wrong state anywhere fails H1 |
| 0.003 → 0.002; 0.001 → 0.0004; 403 / 404 | Corrected. I recomputed them and agree with the reviewer |
| 36 scenes | 32 distinct cube states and the separate real handoff are now stated |
| Remaining rows of review §7 | Corrected in v2 or REC2 |
| Review §5, exact kinematics | Disclosed (v2 §0 item 10); not tested |

## Found while answering

- The three alias faults are all on `rig_az270_el15`, in 2 of 22 states, both with a cube pose offset. That is a cluster, not
  random noise. Counting images would overstate the evidence, so the line counts states.
- The 0.25° calibration tolerance equals 2.6 mm at 0.6 m. It is fine for reading colours and far too loose for a 0.7 mm pose,
  so v2 has a separate calibration line for pose.
- Halving arm A's grip to 10 N did not make the cube slip in the one G2 sensitivity run (at most 0.10 mm and 0.43° per move).
  The CF4 injection planned so far ("A's grip force lowered") may therefore not be a fault at all.
- The robot's own pose belief was 2.5 mm off in the one recorded handoff, more than the slip threshold. The slip test
  therefore uses changes within one grasp, not the difference from the belief.

## Open for the coordinator

I disagree with no finding. In three places I did not take the suggested wording:

1. **Alias limit (finding 6).** The reviewer proposes ≤ 2 % of images. I propose ≤ 6.2 % of states, about 0.8 % of images.
   Evidence: the need of one camera per tour (31.1 check points x 4 cameras) and the clustering above. It is stricter; at the
   development rate it passes with probability about 0.40 if images were independent.
2. **Slip and partial rotation (finding 2, G5-11).** The reviewer allows either channel. I require the camera record, because
   G4 has no rule for slip in arm A's grip and the gate is about camera-derived detection. This can make G5 fail.
3. **Minimum per group (finding 7).** The reviewer proposes ≥ 10 reported. I require 37 of 60 identified: 10 of 40 would let a
   reader pass that answers in a quarter of the cases.

The new rows G5-16 to G5-18 and the numbers in v2 §2.4, §3.3 and §3.4 have not been reviewed. I suggest an independent
check of these before they are recorded.
