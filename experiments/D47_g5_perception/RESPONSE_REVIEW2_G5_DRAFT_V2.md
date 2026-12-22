# Response to the second review (2026-12-22; UNSCORED)

Answers `REVIEW2_G5_DRAFT_V2.md` (`c1d8bb86`). **v2.1** = `PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md`; **rows** =
`G5_RECOMMENDATIONS_2026-12-22_v2_1.md`. All 14 findings are accepted. None is disputed. "Fixed" means fixed in the plan; no
capability was built for it.

| # | Answer | Where |
|---|---|---|
| N1 offline planning test | Fixed. 60 new states three turns from solved (seeds 55900-55969). I repeated the reviewer's check: 0 of 5 states scrambled by 25 turns solved with a cap of 6 | v2.1 §2.3, §3.2; G5-16 |
| N2 alias limit | Fixed. Offset states only: 2 of 105 in S2, 4 of 165 in S8a. It fails at today's rate, and v2.1 says so | §5.2, §6.2; G5-2 |
| N3 pose limit | Fixed. One limit on the largest displacement of any cube corner, 0.7 mm, rotation included. v2.1 also says that P-106 tested no rotation error and that G5 aims no grasp with this pose | §2.4; G5-17 |
| N4 slip flag | Fixed. No handoff or regrasp while a slip flag is pending; confirmed in the same grasp or SAFE_STOP | §2.3; G5-10 |
| N5 held-out pose | Fixed on static scenes: new line H11 with 30 faulted and 30 correct turns, 30 harmful and 30 allowed slips. In tours the pose stays inside G4's verified range, and the claim says so | §1, §3.3; G5-14 |
| N6 faults never injected | Fixed. Fewer than three injected tours for a fault: INCOMPLETE. Stops before the injection are false stops. CF3 needs ≥ 10° by the audit | §3.4 |
| N7 S1 before S2 | Fixed | §3.1; G5-18 |
| N8 rounding | Fixed. 0 of at least 106 correct turns; 0 of 120 allowed slips. The conflict with H8 is stated | §1.1; G5-12, G5-17 |
| N9 the 300 in S8b | Fixed | §5.1; G5-3 |
| N10 target position | Fixed. Fitted with the cameras | §2.2; G5-17 |
| N11 hidden turns | Fixed. The ban names the camera software, monitor, solver and planner | §7.1; G5-11 |
| N12 shortest sequence | Fixed. Cap raised from 0 to 6; on 60 three-turn states this gave a three-turn solution every time | §2.3; G5-16 |
| N13, N14 | Fixed in the rows | G5-14, G5-8 |

**Other points of the review**

- Hours: 115-151 for S7 and S8b, plus 53-70 if all 24 fault tours are replaced (§6.3).
- A system that completes 70 % of clean tours passes H8 with probability 0.25. This is in the claim text, §6.2 and §11.
- Six work items added (W-12 to W-17), and the order changed so that short tests that can stop the project come first (§10).
- Reports separate "fault named" from "stopped with UNKNOWN" (§4.2).
- The coordinator's answers (a), (b) and (c) are in G5-11, G5-13, G5-16 and G5-17. No text offers a narrower G5 any more.

**Added by me, not reviewed:** the counts of H11, the minimum of 37 of 60 KNOWN states in the offline planning test, and the use
of the cube's corners (not only the grasped layer) for the pose limit, which is slightly stricter.
