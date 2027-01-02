# Rubiknetic technical report (G7 skeleton): contact-driven Rubik's cube manipulation by two simulated arms

> **Revision 2027-01-01 (rows P-276 to P-314; text only, no simulation).** New:
> - a fourth pilot, PR4, with aiming and a more patient drop check: **10 of 10 new tours, no exception, unscored** (P-287; 4.4.13). **The same robot fails the development tour 887114** (P-271, P-285);
> - the deliberate drops D45 and the rule changed after them (4.4.14);
> - the 30 scored tours, their plans and distances (4.4.15); the freeze and every change that makes a pass more or less likely (4.4.16);
> - what speaks against us, on one list (4.4.17); the places for the scored result, **open and marked `⟦G4 SCORED …⟧`** (4.4.18);
> - a margin we had named wrongly: in PR4 the drift of the other layers came closer to its limit than the twist (4.4.13);
> - the chance of a bad turn with both limits, twist and drift, and a second margin at the start of a tour (D73; 4.4.13, 4.4.16);
> - what the limit at a deliberate early release counts, a second reading of the chances, and a best guess for a pass (D75, D76; 4.4.14, 4.4.16);
> - these numbers are checked by a program against their sources (appendix F).
>
> **G4 is frozen, not scored and not passed** (P-312). Neither the planned-fault practice tours nor the scored run has flown. Sections 4.4.1 to 4.4.12 keep the state of their day: where they say that round 3 is the last round, that aiming is no part of G4 or that no pre-registration is in force, read 4.4.13 to 4.4.16.
>
> **Revision 2026-12-27 (rows P-268 to P-275; text only, no simulation).** Changed:
> - aiming arm A's hand on ten new tours: **LESS TWIST IN NEW TOURS**. **9 of 10 whole tours would have passed G4's own rules.** The size of the gain is uncertain (G between 0.03 and 0.64). The limits that belong to it are in 4.4.12 (P-271, P-272, P-275). The earlier result on recorded turns stays **NOT DECIDED** (P-256);
> - the drop check, read on the same ten tours: **NOT TESTED** for both possible repairs (P-272; 4.4.12);
> - G5: the small trial R6 with three moved camera setups: all accepted and good, no rate (P-273; 4.5, 6.6). A second reader agrees (P-275);
> - gaps: the check now measures the hand-over too; no path of the 28 development plans touches (P-274, P-275; 6.5);
> - what came next was the owner's decision and open at that time.
>
> **Nothing is scored for G4, G5 or G6.** Words like *now*, *open* and *not run* describe the state after row P-275, 2026-12-27.
>
> **Revision 2026-12-26 (rows P-243 to P-267; text only, no simulation).** Changed:
> - aiming arm A's hand (new section 4.4.12): tried on 13 recorded half turns, result **NOT DECIDED** (P-256). A test on ten new tours is approved; only its trial, without an angle, is reported (P-260, P-266);
> - the pressing was dropped and never ran (P-243; 4.4.11);
> - G5: a new check, d5, met its lines on made-up rigs (P-244) and accepted a good calibration on rendered pictures once (R5: P-249, P-252). The test before it, R1, **stays not passed** (4.5, 6.6);
> - G6: the plan compiler ran inside its safety layer; the first start failed, and one stored plan was later made again exactly (P-250, P-258, P-263; 4.6);
> - gaps: a separate check of all 28 development plans found no path that touches (P-261, P-265 to P-267; 4.4.1, 6.5);
> - what a public clone reproduces was tried again on 2026-12-24 (section 8);
> - these numbers, and the main ones of the revision below, are checked by a program (appendix E).
>
> **Nothing was scored for G4, G5 or G6.**
>
> **Revision 2026-12-24, night (rows P-228 to P-241; text only, no simulation).** Changed:
> - the straight-cube test **and its correction** (new section 4.4.11): the share measured on four picked turns had been used for all turns, and the expected gain of a repair was overstated. The repair was approved and had not been started (*dropped since, P-243*);
> - the first camera calibration test on rendered pictures, **not passed** (4.5, 6.6);
> - the planner's stored gaps between the arms are unreliable (4.4.1, 6.5); no planned path touches, no verdict changes;
> - the wrongly started seed search and the risk of a large twist are named with PR3 (4.4.9);
> - G6: one test of real processes failed in one of six cases (4.6).
> These additions were read by hand from the rows and files named (appendix D). *Since then checked by a program: appendix E.*
>
> **Revision 2026-12-24, evening (PR3 accepted; no simulation).** Changed:
> - the user has accepted PR3 as a passed practice round under exception V8 (P-223; the exception is P-222, the disclosures P-224 to P-227). The mark "not accepted" is gone, and all PR3 places are filled;
> - what was stated before PR3 and did not hold: P4 and P7 (4.4.9), with what that means for the causes (4.4.4);
> - **the acceptance approves neither the merges nor the freeze nor the scored run.** A test with a straight cube comes first (P-219), then the choice between the present robot program and a repair (4.4.9, 4.4.10);
> - the PR3 numbers were checked again against the committed files (appendix C).
>
> **Revision 2026-12-24, earlier (after the end of PR3; no simulation).** Changed: PR3's numbers, the disclosure of V8, what the result supports, and the margins (4.4.9); the margins from an independent look at the raw records, and the finding that the
> release check can stop a good tour by mistake.
>
> The two revision notes below are kept as written; where they conflict with these, these are newer.

> **Revision 2026-12-23 (sceptical read-through; no simulation; PR3 still running, no result known).** Changed:
> - section 1 has a table of all results, negative ones included;
> - the failed cube mechanisms before M7 are stated (4.1, 6.2); earlier versions named only M5, in passing;
> - two fixes were called unmerged although they are on `main` (4.4.1, 4.4.5); corrected;
> - only two of the three false-alarm stops of the first pilot were replayed (4.4.2); corrected;
> - PR3's crash, the exception granted for it and one text per possible outcome (4.4.9.1, 4.4.9.2);
> - G5 and G6 rewritten in plain words (4.5, 4.6); G5's failed calibration steps are in 6.6;
> - what a public clone does and does not reproduce (section 8).
>
> The revision note of 2026-12-22 below is kept; where it conflicts with this one, this one is newer.

> **Revision 2026-12-22 (branch `g7-techreport-update`, from `main` `b2aaa95`, fast-forwarded to `main` `49cac47`).**
> Updated for decision-log rows P-207 to P-218 (`docs/DECISION_LOG.md:286-297`): the PR2 FAIL is recorded (P-207);
> round 3 (PR3, c1 one-layer receives only, chosen post hoc and disclosed) is approved (P-208 to P-212) and was
> launched on 2026-12-22 (inputs `612fa6c`, P-218); standing approval (P-214); G7 artifact plan (P-213); G6 decisions
> (P-215); record-keeping (P-216); scored-run fixes for the freeze series (P-217); PR3 alongside another project
> (P-218). New or changed: the status block and
> section 1; 4.4 header, 4.4.3 (heading and source notes), 4.4.4 (RCA status after PR2), 4.4.6 to 4.4.9 (scope
> decision, round-3 design and disclosure, PR3 pre-stated readings, PR3 result placeholders), 4.4.10 (pending);
> 4.5 to 4.7 (G5, G6, G7 status, development only); 6.4; section 11 ("what would change the conclusions"); appendix A;
> appendix B (every number added or restated in this revision, checked against committed files with plain Python).
> PR3's outcome is left as marked placeholders (**`⟦PR3: …⟧`**). The earlier docs-status-sync note on this file is
> resolved by this revision. Text not listed above is kept as written on 2026-12-19/20 (its `file:line` citations
> were taken at the commits named in its own source lists and are not re-checked here).

> **DRAFT. Not for circulation, not for publication, not a G7 pass.** Skeleton of the project technical report that
> `docs/G7_PLAN_DRAFT.md:122-139` (§6) proposes and decision G7-8 (`docs/G7_PLAN_DRAFT.md:154`, still open) would
> adopt. Written 2026-12-19 on branch `g7-repro-guide` while the G4 round-2 pilot (PR2) was running. Sections for G1-G3
> are filled **only** from existing write-ups and records. Section 4.4 (G4, unscored pilots and RCA) was added on
> 2026-12-20 on the same terms. The G5, G6 and G7 sections state development status only. **No new claim, no
> simulation:** every number below is copied from a committed file and cited as `file:line` (line numbers at the
> head of the branch named for that section when written; a cited write-up in turn cites its own primary record), or,
> for this revision, recomputed from committed records (appendix B). This report is the project's public account; no
> other write-up is used here.
>
> **Status (2027-01-01):** G4 is **frozen, not scored and not passed**. Round 4 (PR4) passed 10 of 10 with aiming and a more patient drop check, without an exception (P-287, P-288). The pre-registration is in force (P-312). The three checks after the freeze passed (P-313). Next come five practice tours with planned faults, then the scored run; each needs the user's yes.
>
> **Status (2026-12-27, kept as written):**
> - G4 is **not scored and not passed**. Round 2 (PR2) failed 7 of 10 (P-207). Round 3 (PR3: 10 fresh tours, c1 only,
>   10 of 10 to pass) is the last pre-freeze round (P-209 to P-212). It was launched 2026-12-22T17:16:02Z at `main` `49cac47` and
>   ended 2026-12-24T07:52:19Z. **It was interrupted once and resumed by hand under an exception to its own rules, granted
>   after launch** (4.4.9.1). Result: 10 of 10 tours, PASS only under that exception (4.4.9).
>   **Accepted by the user on 2026-12-24 as a passed practice round, under this exception (P-223, P-222).** Nothing further is approved by that.
> - **After PR3:** a diagnostic test points to the crooked cube as one cause of large twists; the gain first expected from a straight cube was too high and is corrected (P-233, P-238; 4.4.11). The repair by pressing was dropped, never run (P-243). Receiving the cube with a small angle ("aiming") was tried on 13 recorded half turns: **not decided** (P-256; 4.4.12).
>   On ten new development tours the word is LESS TWIST IN NEW TOURS: 9 of 10 whole tours would have passed G4's own rules (P-271; the size of the gain is uncertain, P-275; limits in 4.4.12). It is not part of G4. Whether another practice round with a changed program and a changed claim follows is the owner's decision (P-209, P-211) and is open.
> - G5, G6 and G7: development work only, no pre-registration in force, nothing scored (4.5 to 4.7). The first calibration test on rendered pictures was **not passed** (P-237). A second one, with a check made after that result, met its lines once (P-249, P-252). A small trial with three moved camera setups met them three times out of three (P-273). No rate follows from either.
>
> **Status (2026-12-20, kept as written):**
> - Sections for G1-G3 are filled from existing write-ups and records.
> - Section 4.4 (G4) is filled as a DRAFT with the D10 and PR2 pre-freeze pilots, the PR2 root-cause analysis
>   (development, unscored) and the G4 methods. G4 is **not scored and not passed**.
> - The PR2 final result (7 of 10 tours passed; the P-200 (1) verdict is FAIL) and the T1-T7 prediction results were
>   filled on 2026-12-20 (4.4.3-4.4.5). The replays and the user's scope decision are still placeholders.
> - Sections for G5 and G6 are placeholders.
> - Section 4.4 also cites `main` (`41e2d56`), branches `g4-pr2-rca` (`01ca1aa` and `baeb035`) and
>   `g4-launcher-fix`, and the D36 report of PR2 (read uncommitted; since committed on `main` in `c1a0584`,
>   byte-identical), each marked as such (source list at the top of 4.4). The carry-slip re-measure is cited from
>   development branch `g4-carry-path-fix` (`72c9527`).
>
> Labels as `CLAUDE.md`: `FACT` (read from a committed file, cited), `INFERENCE` (a reading of facts, cited to where it
> was made), `ASSUMPTION` (a modelling assumption stated in a pre-registration), `PROPOSAL` (not done or not decided).
> A sentence that summarises a cited file carries that file's label. Authors: [TO BE DECIDED BY THE PROJECT OWNER].

---

## 1. Summary

**All results at a glance** (`FACT`; simulation only; "scored" means pre-registered and judged once):

| Item | Scored? | Result | Where |
|---|---|---|---|
| Cube mechanisms M1, M4, M5 | yes | **not passed** (M4 123/204, M5 203/204); M2 has no valid scored run | 4.1 |
| Cube mechanism M7 (G1) | yes | passed, 204/204 | 4.1 |
| Two arms turn the U layer (G2) | yes | passed, 128/128, from one grasp | 4.2 |
| Learned residual control (G3) | no | **no gain over the classical controller**; closed as neutral, not passed | 4.3 |
| First multi-move pilot, D10 (G4) | no | **failed, 2 of 6 tours** | 4.4.2 |
| Second multi-move pilot, PR2 (G4) | no | **failed, 7 of 10 tours** (10 needed); cause not established | 4.4.3, 4.4.4 |
| Third pilot, PR3 (G4) | no | 10 of 10 tours; PASS **only under an exception** to its own rules, made after a crash; narrowed to c1 receives **after** PR2's results. Accepted by the user on these terms (P-223) | 4.4.7, 4.4.9 |
| Straight-cube test (G4; diagnostic, the cube's state set by hand) | no | in four turns picked for being large, 0.53 of the twist goes with the cube's crookedness; **over all half turns only about 0.25** (corrected, P-238). The repair by pressing was dropped, never run (P-243) | 4.4.11 |
| Aiming arm A's hand (G4; 13 recorded half turns of PR3 flown again; the angle comes from the simulation's true cube pose) | no | **not decided** (P-256): the mean square of the twist fell by 0.49 (95 % range -0.24 to 0.70), but without the three largest turns it rose (-0.11) | 4.4.12 |
| Aiming on ten new tours (G4; development, picked for half turns; the same fixed numbers) | no | **less twist in new tours** (P-271); **9 of 10 whole tours would have passed G4's own rules**. Mean square 0.73 instead of 1.18 deg² (G 0.38, uncertain: 0.03 to 0.64); the chance test was met only just; no half turn was brought from above the limit to below it (P-272, P-275) | 4.4.12 |
| Fourth pilot, PR4, with aiming and a more patient drop check (G4) | no | **10 of 10 tours, no exception** (P-287). Largest twist 1.78° of 2.0°, largest drift 0.974° of 1.0°; still fits a failure rate of up to 31 % per tour; no comparison without aiming. **The same robot fails the known tour 887114 (2.12°)** | 4.4.13 |
| Deliberate drops, D45 stage 0 (G4; 20 trials, without aiming) | no | ten cubes dropped, ten stops. **The drop check alone missed 5 of 5 early releases of a one-layer cube; the watch after it stopped all five.** A rule was changed after this result (P-295) | 4.4.14 |
| Scored run of G4 | **yes** | **⟦G4 SCORED 3: the word⟧** not flown; rules, robot and 30 plans frozen since 2027-01-01 (P-312) | 4.4.15 to 4.4.18 |
| Two possible repairs of the drop check, read on these ten tours (G4) | no | **not tested**: at no release did today's check have a chance of more than 1 % for a false alarm (P-272) | 4.4.12 |
| Gaps along the paths of the 28 development plans (G4; geometry only) | no | no path touches; 22 of 4,858 below a planner limit, the hand-over now included (P-274; first 22 of 3,974, P-261) | 6.5 |
| Camera calibration from images, step 17 (G5) | no | **failed**: cube position 0.8-0.9 mm off, limit 0.7 mm | 4.5, 6.6 |
| Camera calibration, step 18 (G5; made-up data) | no | **failed: 0 of 10 rigs accepted** | 4.5, 6.6 |
| Camera calibration on rendered pictures, R1 (G5) | no | **not passed:** our own check refused a calibration that was good on all ten lines (P-237) | 4.5, 6.6 |
| New calibration check d5 on 320 made-up rigs (G5; made-up data) | no | met all its lines; made after R1 (P-244) | 6.6 |
| Camera calibration on rendered pictures, R5, judged by d5 (G5) | no | passed once, and one camera moved on purpose was noticed. **R1 before it was not passed; d5 was made after R1; a pass was expected; no rate follows** (P-249, P-252) | 4.5, 6.6 |
| Small trial R6: three slightly moved camera setups, judged by d5 (G5) | no | three of three accepted and good; **no rate follows,** and what belongs to R5 belongs to it too (P-273, P-275) | 4.5, 6.6 |
| Plan compiler inside its safety layer (G6) | no | first start **did not load** (P-250); later one stored plan of PR3 was made again exactly (P-263) | 4.6 |
| Complete cube solve (G6) | no | **never attempted** | 4.6 |

**Results per gate (`FACT`, simulation only):**
- **G1, cube mechanism M7:** 204/204 pre-registered trials passed (`experiments/E7_scored_m7/G1_REPORT_M7.md:29`;
  `docs/writeup/G1_G2_DRAFT.md:237`); signed off PASS by the user on 2026-11-26 (`docs/DECISION_LOG.md:174`, P-95).
  M7 was the fourth mechanism to complete a scored battery; the first three did not pass (4.1).
- **G2, two xArm7 arms turn the U layer:** 128/128 scored trials passed, including 100 turn trials with 360 moves
  (`experiments/E8_scored_g2/G2_REPORT.md:25`, `:86`; `docs/writeup/G1_G2_DRAFT.md:274`, `:281`); signed off PASS on
  2026-11-28 (`docs/DECISION_LOG.md:223`, P-144).
- **G3, residual RL on the G2 controller:** closed as a **neutral comparison**, not a checklist PASS; no RL policy
  was trained and evaluated on a qualifying region (`docs/DECISION_LOG.md:245`, P-166; `docs/G7_PLAN_DRAFT.md:32-33`).
- **G4, multi-move autonomy:** not scored and not passed. The first two pre-freeze pilots are negative:
  - D10: 2 of 6 smoke tours passed (`docs/DECISION_LOG.md:272`, P-193);
  - PR2: 7 of 10 tours passed, so it fails its fixed 10-of-10 rule (P-200 (1)); verdict FAIL confirmed by the user
    and recorded as P-207 (`docs/DECISION_LOG.md:286`); the user looked at the first six results early (P-203).
    Sources in 4.4.3.

  A root-cause analysis on all ten tours exists (development, unscored, exploratory); **no cause is established**
  (4.4.4). The scope decision was taken (P-208 to P-212): a third and last pre-freeze round, PR3, with c1 one-layer
  receives only, PR2's controller unchanged, 10 fresh tours, 10 of 10 to pass. The c1 restriction was chosen after
  PR2's results were seen and is disclosed as post hoc (P-211 (d), 4.4.7). PR3's readings were stated before any PR3
  record existed (4.4.8). PR3 ran from 2026-12-22 to 2026-12-24. During the third tour a worker process was
  killed, by our reading from outside; one resume by hand was allowed under an exception written after launch (4.4.9.1).
  **PR3 result:** 10 of 10 tours passed, unscored; PASS only under that exception (4.4.9).
  **Accepted by the user on 2026-12-24 as a passed practice round, under this exception (P-223, P-222).**
  After it, an attempt to make half turns twist the cube less (aiming) ended **not decided** on recorded turns (P-256). On ten new development tours it gave less twist; 9 of 10 whole tours would have passed G4's own rules; the size of the gain is uncertain (G 0.03 to 0.64) (P-271, P-275, 4.4.12).
  **Since then:** aiming and a more patient drop check were added to the robot, and a fourth round, PR4, passed 10 of 10 without an exception (P-287, 4.4.13). G4 was frozen on 2027-01-01 (P-312); the scored run has not flown. What speaks against us stands on one list in 4.4.17.
  See section 4.4.
- **G5, G6, G7:** development only; no pre-registration in force; nothing scored (sections 4.5-4.7). The G5
  calibration tests of steps 17 and 18 and R1 were not passed. R5 was passed once, with a check made after R1, and the small trial R6 three times out of three (6.6).

**What was not shown (`FACT` unless marked):** no real robot or cube was used and nothing claims sim-to-real transfer
(`docs/writeup/G1_G2_DRAFT.md:3-6`); the G2 turns are U-family turns from one grasp (`docs/writeup/G1_G2_DRAFT.md:33-34`);
no RL arm exists for the G7 ablation item (`experiments/G7_ablations/EXISTING_EVIDENCE.md:25`, `:73-74`); no full
solve has been attempted (G6 pending).

---

## 2. System

### 2.1 Cube mechanism M7 (G1) (`FACT`, `docs/writeup/G1_G2_DRAFT.md:121-142`)
- 26 convex rigid cubies at 19 mm pitch, piece gap 0.05 mm, each retained at fixed radius about the cube centre: the
  8 corner and 12 edge cubies each on a ball joint at the centre, the 6 centre cubies each on a hinge about its face
  normal, none actuated (`FACT`, code: `src/rubiknetic/cube_physics/m1_model.py:186-194`, hinge at `:188-189` for a
  one-face cubie, ball at `:193` otherwise; M7 builds with `radial_preload = 0`, so the radial slide of `:195-201` is
  absent: `experiments/E5_scored_m5/run.py:97`, `experiments/D17_real_holder_m7/hold.py:93`). The cubies hang from a
  core body (`m1_model.py:262`) that is fixed to the world in the G1 rig (`:14-15`) and carries a free joint
  `core_free` in the arm scenes (`experiments/D18_two_arm_m7/two_arm.py:290-294`). The source text says "each on a ball
  joint at the cube centre" (`docs/writeup/G1_G2_DRAFT.md:124`); that is wrong for the six centres (correction
  proposed in `docs/POST_PR2_DOC_FIXES.md` §1).
- Layers rotate only through contact forces; no runtime constraint switch, no weld, no state write, checked by an edit
  audit on every trial (`docs/writeup/G1_G2_DRAFT.md:125-128`).
- Rounded edges R 2.5 mm, replacing a 45° 1.4 mm chamfer that caused a ~6° catch and one jam (`:129`).
- 48 point-dipole-equivalent 4×2 mm N35 magnets from precomputed near-field tables, applied as a passive force
  callback, validated regime near-pair tilt ≤ 5°, no collision geometry (`:130-134`), within the P-16 rule for passive
  internal mechanisms (`docs/writeup/G1_G2_SUMMARY.md:15-17`). Their fit in a real piece was not settled: by calculation from the one CAD mechanism
  examined, the wall over the corner magnets would be 0.175 mm, against the 0.4 mm of the simulated piece, and a decision agreed in P-69 on this was not taken before the
  scored run; no simulated result depends on it (`docs/AUDIT_SECOND_OPINION_2026-12-24.md`, branch `g4-decision-audit`, `ae985864`).
- MuJoCo implicitfast at 0.5 ms with `noslip_iterations = 10`; NoSlip is "a numerical choice, not a physical law"
  (`:135-138`).
- G1 turned layers with a test rig (pads plus a torque-limited actuator, clip 1 N·m), not a robot (`:139-140`).
- Independent cube-logic oracle: two implementations, 59 tests (`:141-142`).

### 2.2 Two-arm system and classical controller (G2) (`FACT`, `docs/writeup/G1_G2_DRAFT.md:144-181`)
- Two xArm7 1305+ models facing each other, arm B at (1.0, 0, 0) m yawed 180°, cube centre nominally at
  (0.5, 0, 0.30) m (`:148-150`); two Gripper G2 models at 20 N; arm A holds D and E with 30 × 30 × 4 mm pads (P-97), arm
  B grips U with the C1 fingertip 25 × 14 × 4 mm (P-107) (`:151-153`); pad friction μ 0.8 and 0.01 s contact time
  constant are `ASSUMPTION`s (`:154-155`).
- Controllers read only robot-side signals, never cube state; a test shows arm B's outputs are bit-identical when every
  cube joint state is scrambled (`:156-158`). Arm B joints 1-6: Cartesian impedance K_P 4000 N/m, D_P 60 N·s/m (`:160`);
  J7: a torque law rolling 1 s per quarter turn (`:162`).
- Wrist F/T guard: a modelled 6-axis sensor at 200 Hz with N(0, 0.01 N·m) noise (size, mass, noise `ASSUMPTION`s);
  the roll stops at |τ_z| > 1.0 N·m on two consecutive samples, or on a J7 stall rule (> 2° for 20 ms) (`:173-177`).
- Abstraction (`FACT`, P-134): the controller is torque-level, which the real xArm (position or velocity setpoints
  only) cannot run (`docs/writeup/G1_G2_DRAFT.md:447-449`).
- "1305+" means the meshes and torque limits of that revision. The joint ranges are wider than the maker's data for it, and joint speed has no
  limit in the model (6.5).

### 2.3 Planner, regrasp and tour controller (G4)
> **PLACEHOLDER (G4 pending).** To be written from the G4 pre-registration revision 3 and the G4 report once G4 is
> scored and signed off. The scope decision after the PR2 FAIL is taken (P-208 to P-212, 4.4.6): every PR3 tour and
> every scored trial uses hold c1 (P-211 (a)), and any G4 pass carries the phrase "(c1 one-layer receives only,
> narrowed after PR2)" (P-211 (b)). PR3: 10 of 10 tours, PASS only under exception V8 (4.4.9);
> **Accepted by the user on 2026-12-24 as a passed practice round, under this exception (P-223, P-222).**
> What followed: PR4 with aiming, 10 of 10 (4.4.13), and the freeze (4.4.16). The scope phrase of a pass is longer now (P-303): "(c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3)".
>
> The development-stage methods are summarised in section 4.4.1: planner, compiler, executor and audits, runner and
> second scorer.

### 2.4 Perception (G5)
> **PLACEHOLDER (G5 pending).** G5 design work is on branch `g5-perception-kickoff` (`docs/G7_PLAN_DRAFT.md:82`); no
> G5 pre-registration is in force. Gate text: `docs/VALIDATION_PLAN.md:84-93`.
> Development results, among them calibration tests that were not passed and one that was: 4.5 and 6.6.

---

## 3. Evaluation protocol (`FACT`, `docs/writeup/G1_G2_DRAFT.md:183-227` unless cited otherwise)

- **Pre-registration before scored data:** G1 revision 4, G2 revision 7, each stating configuration, trials, seeds,
  criteria and verdict logic, and disclosing choices made after unscored rehearsal and pilots (`:185-189`).
- **Held-out seeds:** G1 17000-17739, G2 30000-30999, searched for prior use and unused before the scored run
  (`:190-191`).
- **Zero tolerance:** one failing scored trial means NOT PASSED; M5 failed at 203/204 on one rest of 0.560° against a
  0.5° limit (`:192-195`).
- **Review by AI reviewer sub-agents, not human peer review** (`:197-198`): G1 rounds 1-3 required changes, round 4
  ACCEPTABLE AS IS (`:199-201`); G2 rounds 1-4 required changes, round 5 the first ACCEPTABLE AS IS, 7 rounds in total
  (`:202-206`). No human expert has reviewed the pre-registrations, code or write-ups (`:455-456`).
- **Freeze and integrity machinery:** frozen-path refusal, immutable manifest, append-only start log and SHA-256
  ledger, atomic never-overwritten records, refusing resume, independent `analyze.py` (`:209-216`).
- **Self-checks:** G1 17/17 records with 0 differences (`:218-220`); G2 3/3 physics-identical, 63 tests passed with 0
  skipped at the freeze commit (`:221-224`).
- **Magnet activity check** (added after the defect of section 6.1): a G2 trial fails unless steps without a
  magnet-force evaluation are 0, and since revision 6 unless the step count equals simulated time / dt (`:225-227`).
- **Sign-off records:** gate id, date, approver, evidence paths, tolerances, verdict, risks, with a decision-log row
  (`docs/G7_PLAN_DRAFT.md:30-31`); G1 `docs/DECISION_LOG.md:174` (P-95), G2 `docs/DECISION_LOG.md:223` (P-144).
- **G4 additions** (run-state rule, kill-and-resume, counting rule): **PLACEHOLDER**, from the G4 pre-registration
  revision 3 once in force (P-199, P-200: `docs/DECISION_LOG.md:278-279`, "draft not in force"). The candidate text's
  rules, which are not in force, are summarised in section 4.4.1. P-211 (e) (`docs/DECISION_LOG.md:290`) has the
  candidate rewritten to c1 only in the freeze commit; until then the contradiction between its hold text and
  `scored_list.py` is disclosed in every PR3 report. *Since 2027-01-01 revision 3 is in force, rewritten to c1 only (P-312); its rules in short: 4.4.16.*

---

## 4. Results per gate

### 4.1 G1: cube mechanism M7 (`FACT`; VALIDATED_RESULT, signed off P-95)

Run: one start at `2708ba4`, 6 workers, 9,789 s; seeds 17000-17739; 501 records plus 2 registered "not run"
(`docs/writeup/G1_G2_DRAFT.md:233-235`; `docs/DECISION_LOG.md:172`, P-93). **Verdict: PASS, 204/204 Option A trials**
(`docs/writeup/G1_G2_DRAFT.md:237`; `experiments/E7_scored_m7/G1_REPORT_M7.md:29`).

| E1-1 rest 60 s | E1-2 quarter | E1-3 half | E1-4 sequences | E1-5 offsets | E1-5s snap-back | E1-6a | E1-6b | E1-6c | E1-6t |
|---|---|---|---|---|---|---|---|---|---|
| 20/20 | 24/24 | 22/22 | 40/40 | 42/42 | 20/20 | 6/6 | 6/6 | 8/8 | 16/16 |

Source: `docs/writeup/G1_G2_DRAFT.md:239-241`. Energy and impulse accounting held on 1,376/1,376 moves; 0 slip events in
the 60 s rests; 0 integrity violations, 0 missing records (`:243-245`).

| Quantity (G1 scored) | Maximum | Limit | Source |
|---|---|---|---|
| Non-target drift | 0.761° | 1.0° | `docs/writeup/G1_G2_DRAFT.md:249`; `G1_REPORT_M7.md:42` |
| Penetration | 0.293 mm | 0.5 mm | `docs/writeup/G1_G2_DRAFT.md:250`; `G1_REPORT_M7.md:43` |
| Turn error | 0.372° | 2.0° | `docs/writeup/G1_G2_DRAFT.md:251`; `G1_REPORT_M7.md:44` |
| Rest rotation, 0-10 s | 0.0035° | 0.5° | `docs/writeup/G1_G2_DRAFT.md:252` |
| Turner torque | 0.191 N·m | clip 1.0 N·m | `docs/writeup/G1_G2_DRAFT.md:253` |

**Earlier mechanisms did not pass** (`FACT`, `docs/DECISION_LOG.md`, G1 row of the gate table, P-37, P-51). M7's pass
came after these attempts, each on its own seeds:

| Mechanism | Scored result | Why |
|---|---|---|
| M1 | not passed | small excesses in sequences (38/40), and numerical failures in the E1-6 cases |
| M2 | no valid scored run | the first run was invalid; the fresh run was never made |
| M4 (0.2 mm gap) | not passed, 123/204 | other layers drifted more than 1° in 73 trials |
| M5 (0.05 mm gap) | not passed, 203/204 | one rest rotated 0.560° against a limit of 0.5°; no rerun was allowed |

M7 added rounded edges and the NoSlip setting after unscored tests on the earlier designs (6.2). `INFERENCE`: M7's seeds
were fresh, so its 204/204 is not a selected result. But the design was tuned with the same kind of trial, and four scored
attempts stand behind one pass.

Reported beyond the verdict: without magnets the long sequences fail (E1-3 11/22, E1-4 22/40, E1-5s 8/20); at a
0.1 mm gap sexy6 failed; at 0.75 ms both sequences failed on penetration (`docs/writeup/G1_G2_DRAFT.md:258-261`;
`experiments/E7_scored_m7/G1_REPORT_M7.md:116`). Ablation view: section 5.

### 4.2 G2: two arms turn the U layer (`FACT`; VALIDATED_RESULT, signed off P-144)

Run: `run.py all --jobs 8` at manifest commit `a3e4c98`, frozen code `5aab69d`, one uninterrupted start, 138 records in
11,519 s (`docs/writeup/G1_G2_DRAFT.md:270-271`; `experiments/E8_scored_g2/G2_REPORT.md:78`; `docs/DECISION_LOG.md:222`,
P-143). **Verdict: PASS, 128/128** (`docs/writeup/G1_G2_DRAFT.md:274`).

| Battery | Result | Source |
|---|---|---|
| G2-1 holds | 20/20; core slip ≤ 0.16 mm, rotation ≤ 0.34° (limits 1 mm, 1°) | `docs/writeup/G1_G2_DRAFT.md:278` |
| Turn trials G2-2 … G2-4 | 100/100, 360 moves, 0 guard stops; Clopper-Pearson one-sided 95 % upper bound 3.0 % | `docs/writeup/G1_G2_DRAFT.md:281`; `G2_REPORT.md:86-87` |
| G2-7 negative cases | 8/8 detected; jam stops at 43.6° and 40.8° (window 20-50°) | `docs/writeup/G1_G2_DRAFT.md:282`; `G2_REPORT.md:90` |

| Quantity (scored turn trials) | Maximum | Limit | Source (`docs/writeup/G1_G2_DRAFT.md`) |
|---|---|---|---|
| Turn error | 0.414° | 2° | `:286` (also `G2_REPORT.md:94`) |
| Drift of other layers | 0.307° | 1° | `:287` |
| Cubie penetration | 0.144 mm | 0.5 mm | `:288` |
| F/T τ_z, any move | 0.503 N·m | 1.0 N·m stop | `:289` |
| Core slip per move / total | 0.260 / 0.656 mm | 1 / 2 mm | `:291` |
| Core rotation per move / total | 1.237° / 1.188° | 2° / 2° | `:292` |
| End misalignment | 1.064° | 4° | `:294` |
| Causality gap (force before motion) | min 2 steps (1.0 ms), median 24 | > 0 | `:296` |
| Magnets | 0 steps without force; near-pair tilt ≤ 2.32° | 0; ≤ 5° | `:298` |

Margins (`INFERENCE`, from the G2 report): the closest judged margin was the jam window, 43.6° = 87 % of the 50° bound
(6.4° headroom); every other judged quantity stayed at or below 63 % of its limit (`docs/writeup/G1_G2_DRAFT.md:315-318`;
`G2_REPORT.md:117`). Reported only: the G2-6 sensitivity screen (n = 1 each) and one offset trial failing the pre-t0
offset check at 3.23 mm > 3 mm with its moves passing (`docs/writeup/G1_G2_DRAFT.md:306-310`).

### 4.3 G3: residual RL (`FACT` unless marked; UNSCORED pilots; closed NEUTRAL, P-166)

- **Task with room for RL** (P-148): misaligned faces, 3 U-family moves per episode; B0 (the G2 controller) passed 24
  of 33 scored episodes (27 % fail), every failure excess core rotation (`docs/writeup/G3_DRAFT.md:22-28`).
- **Pilot 1** (SAC, one seed, 50k steps): paired deterministic evaluation on 33 seeds, B0 24/33, SAC 30k 12/33, SAC
  50k 7/33; 0 B0 failures fixed by either policy; McNemar p 4.9e-4 and 1.5e-5 (pilot only, not pre-registered)
  (`docs/writeup/G3_DRAFT.md:79-83`, `:92-93`).
- **Pilot 2** (fixes for the wrap bug, noise and release; 46,494 s wall): 22/33 vs B0 24/33, 0 B0 failures fixed; not
  Go under P-155/P-158 (`docs/writeup/G3_DRAFT.md:236`, `:269`, `:292`, `:381-382`).
- **Root cause of B0's failures** (`INFERENCE`, strong per the synthesis): a tilt of the held block in arm A's grip
  set at t0 by the grasp, outside what an arm-B setpoint residual can observe or move (`docs/writeup/G3_DRAFT.md:305-311`,
  `:376-380`).
- **Start rule B1c instead of RL** (P-162/P-163): paired 38/38 vs B0 33/38 on fresh seeds, exact McNemar p = 0.0625
  (`docs/DECISION_LOG.md:242`; `experiments/G7_ablations/EXISTING_EVIDENCE.md:94`).
- **No room for RL** (P-164-P-166): B1c 0/58 failures on S (two-sided 95 % upper bound 6.2 %,
  `experiments/G7_ablations/EXISTING_EVIDENCE.md:47`; 38 of the 58 episodes are in a committed result file, the 20
  development episodes only in a committed report); the stress-region gates failed at 80 N (B1c 23/37 = 0.62 > 0.50)
  and at 57 N (3/32 = 0.094 < 0.10) (`docs/DECISION_LOG.md:244-245`). B1c failure rate by force 40 N 0/12, 57 N 3/32,
  80 N 29/49 (`docs/DECISION_LOG.md:245`).
- **Closure:** "CLOSED: NEUTRAL COMPARISON ... not a checklist PASS" (`docs/G7_PLAN_DRAFT.md:32-33`, quoting P-166);
  P-168 R-1 counts G3 as evaluated (neutral), the VALIDATION_PLAN G3 checklist stays unticked and RL moves into G4 with
  a qualification screen (`docs/DECISION_LOG.md:247`).
- **Records-only re-check** (`tools/verify_g3.py`, 2026-12-19; `FACT` from its run on the committed records,
  `docs/REPRODUCE.md` §0.3 and §4.3): exit 0; all 53 documented numbers reproduced, none failed. The tool
  shares no code with the original G3 analysis and recounts from the per-episode records in `experiments/G3_env/`:
  B0 24/33 with the same 7 void starts in every arm (`b0_rate/results/`); pilot 1 12/33 at 30k and 7/33 at 50k, 0 fixed,
  12 and 17 broken, McNemar p 4.9e-4 and 1.5e-5 (`train/pilot1/eval_sac30k/`, `eval_sac50k/`); pilot 2 checkpoints
  18, 13, 11, 13 of 33 (`train/pilot2/eval_ck*/`); pilot 2 final 22/33, 0 fixed, 2 broken (50007, 50018), 9 both
  fail, p = 0.5 (`train/pilot2/eval_final/`); the P-155 rule gives **Stop**, as P-158 recorded. For the 165 pilot-2
  episodes the fail reasons were re-derived from G2's per-move flags and trial totals and matched. The 15 committed
  `summary.json` files equal the recount. Limits: B0 and pilot-1 pass/fail is G2's recorded classification (those
  records hold no per-move flags), checked for consistency only; G2's integrity, magnet and start checks are not in the
  G3 records; the policies were not re-evaluated (no simulation); B1c and the stress gates (P-162-P-166) are not
  covered.
- Limits: one training seed per pilot, 33 paired starts, unscored pilot seeds, no B1 or B3 arm
  (`docs/writeup/G3_DRAFT.md:394-395`). §G3.8 of the G3 draft still holds a placeholder for the P-159 fresh-seed check
  (`docs/writeup/G3_DRAFT.md:371`); its result is in P-163 (`docs/DECISION_LOG.md:242`) and should replace the
  placeholder when the G3 draft is next revised (`PROPOSAL`).

### 4.4 G4: multi-move bimanual autonomy (UNSCORED development and pre-freeze pilots only; G4 not scored, not passed)

> **DRAFT section, not for circulation (written 2026-12-20 on `g7-repro-guide`).** No G4 result is scored. The G4
> pre-registration is in force since 2027-01-01 (P-312; 4.4.13 to 4.4.18 have the state of that day). The first two pre-freeze pilots failed (D10 2 of 6, PR2 7 of 10); for the third see 4.4.9. Nothing here says G4 passed or
> will pass. Sources and the commits they were read at:
> - this branch (`58a70de`): line numbers given as `file:line`;
> - `main` at `41e2d56`: written `main:file:line`; decision-log rows P-201 to P-206 exist only there;
> - branch `g4-pr2-rca` at `01ca1aa`: written `rca:file:line`; the files are `experiments/D51_pr2_rca/README.md`
>   (revision 1) and `REVIEW_RCA_INDEPENDENT.md` (review commit `0f71be6`);
> - branch `g4-launcher-fix`: `tools/run_logged.sh`.
>
> Added 2026-12-20, after `PILOT_DONE` (2026-12-20T06:18:48Z), for 4.4.3-4.4.5:
> - `d36:file:line`: the D36 report of PR2, `experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.md` in the
>   worktree of branch `g4-pr2-report` (HEAD `3399496`), generated 2026-12-20T06:20:19Z (`:8`). **Not committed on
>   any branch** when read (untracked file). SHA-256 `b3ee138decd88b49…` (`.md`) and `25fffdc672720ca3…`
>   (`.json`, the hash the filled brief also records, `rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:3`). Since then
>   committed on `main` in `c1a0584` as `experiments/D36_pilot_report/results/pr2_pilot_final.md`; the committed
>   `.md` has the same SHA-256 (`b3ee138d…34ef`, checked 2026-12-20), so every `d36:` line number holds for it.
> - carry-slip re-measure: development branch `g4-carry-path-fix` at `72c9527`,
>   `experiments/D36_pilot_report/out_pr2_carry_remeasure/` (not on `main`).
> - `rca10:file:line`: branch `g4-pr2-rca` at `baeb035` (2026-12-20 16:26Z): the offline RCA re-run on all ten
>   tours `experiments/D51_pr2_rca_t10/` and the mechanically filled brief `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md`;
>   the prediction texts in `experiments/D51_pr2_rca/README.md` at the same commit.
> - File modification times of the ten PR2 records, read with `stat` on 2026-12-20 for the X9 disclosure only
>   (metadata, no record opened; not in any commit).
>
> **Not read (2026-12-20):** the contents of `experiments/E9_scored_g4/pilot_r2/`. PR2 numbers come from the decision
> log, the `main` README, the D36 report and the RCA.
>
> Added 2026-12-22 (revision for P-207 to P-218; 4.4.4 status, 4.4.6-4.4.10):
> - this branch (`g7-techreport-update`, at `main` `49cac47`): `file:line`. The D36 report, the D51 RCA folders
>   (`experiments/D51_pr2_rca/`, `experiments/D51_pr2_rca_t10/`), `docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md` and the PR2
>   records (`experiments/E9_scored_g4/pilot_r2/run/results/PR2/`, committed in `c1a0584`) are all on `main` now, so
>   `d36:` lines equal `experiments/D36_pilot_report/results/pr2_pilot_final.md` lines (same SHA-256,
>   `b3ee138d…34ef`, re-checked 2026-12-22, appendix B). D51 files on `main` carry a two-line status note at the top
>   (docs-status-sync), so `rca:`/`rca10:` line numbers refer to the pinned commits named above, not to `main`.
> - `d58:` = branch `g4-post-pr3-plan`, commit `b5c5f14` (committed 2026-12-22T09:19:30Z),
>   `experiments/D58_pr3_rca/PR3_PRESTATED_READINGS.md` (cited by section, §0-§6); runbook
>   `docs/G4_AFTER_PR3_RUNBOOK.md` at `7ad1507` on the same branch.
> - The PR2 records were read for this revision (JSON only, plain Python, no simulation; appendix B); reading them is
>   allowed since `PILOT_DONE` (`docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md:14-15`). **Nothing under
>   `experiments/E9_scored_g4/pilot_r3/run/` or `pilot_r3/logs/` was read or listed**; no PR3 record or log is used. From PR3 only the committed launch inputs (`612fa6c`: `pilot_r3/plan_check.json`, `trials.json`, `compiler_commit.txt`) are read.

#### 4.4.1 Methods (`FACT` from the cited files unless labelled; nothing in this subsection is a result)

**Planner** (`experiments/D28_g4_planner/README.md:3-6`). It works over D22's checked grasp graph:
- a move is a zero-cost step from any state where its face can be turned;
- handoffs, then reorients, are the costs, compared in that order;
- the check is static only: end poses, approaches and sweeps are collision-checked, reorient paths are not, and
  there are no dynamics. It finds collisions; the *gaps* it reports can be too large (P-239, 6.5).

Results (`:16-30`):
- 1,000 random sequences at each of lengths 6, 8 and 10 were all plannable;
- a six-move plan needs 11.65 handoffs on average, about 2 per move;
- reason: only arm A holds for a turn and only arm B turns, so presenting another face needs A -> B -> A (`:28-30`).

The allowed edge set grew in steps:
- step 3a: the 12 edges already run plus 8 new edges, 1000/1000 coverage at k = 8 (`:43-68`);
- edges 5 and 6 were excluded later (`experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md:555-557`):
  - edge 5 for core rotation of 1.973° and 1.975° against 2.0° (`experiments/D28_g4_planner/README.md:138-140`);
  - edge 6 for arm-stand contact in 4 of 6 runs (`:277-284`);
- a carry stand gate of 10 mm also removes rank 8 (`PREREG_REV3_CANDIDATE.md:558-567`). Its real gap in D10's plans is 0.6 mm, not the 0.9 to 1.2 mm
  stated there (`experiments/D62_g4_repairs/CLEARANCE_REMEASURE.md` sections 1 and 7, branch `g4-repair-design`, `228aa114`; P-239).

On the scored draws 533000-533999 the resulting set plans 1000/1000 draws, with 17.26 handoffs and 5.22 reorients
per draw on average (`:568-575`).

**Compiler** (`experiments/D28_g4_planner/README.md:70-106`). `compile.py` turns a plan into executable ops: turn,
B receive, A receive and carry. Its thresholds are 15 mm for transits and 10 mm for carries, as the compiler measures
them. Its measurement found every collision tried (189 of 189) but can overstate a gap. Measured again, 13 of the 221
transits in the 28 pilot plans lie below the limit at one or both of the two grip depths, 4 of 205 at the grip depth flown; the
smallest has 10.3 mm, none touches (P-239). These gaps include a hull around each finger that the simulation does not
have; without it three remain below the limit, at 13.4 mm. More on the gaps, and on what was not measured: 6.5.
- A greedy compiler compiled 36 of 100 plans.
- A depth-first search over A's IK branches with unwound ±2π joint variants compiled 100/100 (`:90-102`).
- A later continuity rule (P1, P-195, `docs/DECISION_LOG.md:274`) makes a compile fail if any op starts more than
  0.2 rad, on any joint, from where the previous op ended. This was added after the D10 wrap defect (4.4.2).

**Executor and its audits:**
- `seq_tour.py` executes the compiled ops (`experiments/D28_g4_planner/README.md:76`).
- Online stops use robot signals only:
  - `jam_stop` (F/T τz or J7 stall), R2 and A7d;
  - the A2/I1 receive check, with one retry per handoff and three per tour (`:148-153`);
  - since P-195, the P2 start guard and the P4 carry-loss rule (`docs/DECISION_LOG.md:274`).
- The cube-logic oracle and the G2 per-move checks are **audit only**. An audit failure the controller did not act
  on is logged in `missed_detections` (`rca:README.md:166-176`).
- A control-flow independence check corrupts every audit reader. The control hash stayed identical on all 193,262
  physics steps, and all 7 online decisions were equal (`experiments/D28_g4_planner/README.md:188-195`, `:318-321`).
- Development evidence:
  - 5/5 development faults were handled as designed (`:197-212`);
  - in a 10-tour fault pilot, 8 tours passed and 2 failed: a carry touched the stand, and a drop was missed. Both
    led to P-184 changes, and the reruns pass (`:267-321`).
  - All of this is development evidence, not a scored result (`:210-212`).

**Scored runner and integrity checks** (`experiments/E9_scored_g4/`; as specified in
`PREREG_REV3_CANDIDATE.md:1055-1292`):
- *Runner:* `run.py` runs one tour per spawned process, one tour at a time (`:1111-1121`).
  - It refuses to start below `min_free_mem_gb`.
  - It allows at most 5 resumes (6 starts); a run still INCOMPLETE after that is NOT PASSED (`:1119`).
  - It keeps an append-only `STARTS.txt` with a SHA-256 chain, and a ledger of record and array hashes.
  - On resume it reconciles orphans; in-flight files move to `_interrupted/`.
- *Verdict:* `verdict.py` runs `integrity.py` twice. If the two runs disagree there is no verdict (`:1217-1235`).
- *Criteria:* `criteria.py` is the only verdict path. It imports nothing from the executor, holds its own copies of
  the limits and recomputes every criterion from raw record values (`:1236-1260`).
- *Re-run:* trials 33000 and 33001 are re-run after the scored run; any bitwise difference makes the run INVALID
  (`:1261-1262`, `:1217-1235`).

**Criteria and design in the candidate text** (`PROPOSAL` until applied; `:777-999`):
- A tour passes only if every check applies, with zero tolerance (`:779`). The checks cover:
  - integrity (`:781-814`): edit audit, model audit, magnets counted per step;
  - every turn (`:816-828`): the oracle, turn error ≤ 2°, drift ≤ 1°, core slip ≤ 1 mm, core rotation in A's grip
    ≤ 2.0°;
  - every handoff (`:839-906`): support continuity, no judged contact, no SAFE_STOP in a clean tour, and pose
    change ≤ 1 mm / 2°;
  - tour level (`:908-920`) and fault tours S1-S6 (`:922-957`).
- PASS needs every scored trial to pass (`:982`). A smoke run is never a G4 verdict (`:987-988`).
- Scored design (`:726-735`, `:643-648`):
  - 20 clean tours on seeds 33000-33019, 10 c1 and 10 straddle by seed parity;
  - 10 fault tours (TF1-TF5, two each) on 33500-33509;
  - 0/20 gives a one-sided 95 % upper bound of 13.9 % on the per-tour failure rate (`:1028-1037`).
- `INFERENCE` (the candidate's own figures): with independent tours, P(PASS) over 30 tours = (1 - p)^30, which is
  0.40 at p = 3 % (`:1039-1041`).
- After a scored NOT PASSED: it is the G4 result, kept as a negative result; any re-attempt needs a new revision and
  fresh seeds (`:1042-1048`).

**Pre-registration status.** `PREREG_REV3_CANDIDATE.md` is the **candidate** text of revision 3, written by static
reading only (`:3-9`).
- It was last updated 2026-12-18, for P-192 and P-194 to P-198 (`:33-46`).
- It does not yet fold in P-199 or P-200 (0 mentions).
- It is applied over the draft only after the pilot of record closes with run state COMPLETE (`:47-50`).
- The decision-log rows say "draft not in force" (`docs/DECISION_LOG.md:278-279`).
- `FACT` (2026-12-27): **no G4 pre-registration is in force**, and no scored G4 run exists. *Since 2027-01-01 it is in force (P-312); there is still no scored run.*

**Second scorer** (`tools/verify_g4.py`, added `24a4f3b`; docstring `:1-70`). A records-only re-judge.
- It shares no judging code with `criteria.py`, `verdict.py` or `integrity.py` (`:4-11`).
- It re-implements §5.1-§5.5 and §8 from the candidate text, plus the run-level checks (`:13-49`).
- Its result on the D10 records is in 4.4.2.
- An independent review (by an AI assistant) of the reason-mapping patch found three disagreements (F1-F3) between
  `verify_g4.py` and `criteria.py` (`main:docs/DECISION_LOG.md:285`, P-206). They were fixed and merged before the PR2
  re-judge (merge `d802c64`, on `main`).
- With the fixes, the two scorers agree on 6 of 6 D10 tours and 10 of 10 PR2 tours (4.4.2, 4.4.3).
  `INFERENCE`: this is agreement on 16 pilot tours, not a general equivalence of the two scorers. No runner record of a
  fault tour exists yet to compare them on.

#### 4.4.2 Round-1 pre-freeze pilot D10 (UNSCORED smoke; negative feasibility result; `FACT`, P-193, `docs/DECISION_LOG.md:272`)

Six smoke tours on seeds 28145-28150, run code `e3fa63b`, records `e522e44`. Run state COMPLETE.
- **Smoke verdict: NOT PASSED, 2 of 6 tours passed** (s28145, s28146).
- Four safe stops:
  - three A7d "drop suspected" stops at A->B handoffs (s28147 k13, s28148 k7, s28150 k5);
  - one cube loss in a carry (s28149 carry 3, then "A2/I1 failed").
- What held:
  - D8 pose: 60 judged handoffs passed, max 0.330 mm / 0.534°;
  - 24/24 turns matched the oracle;
  - the kill-and-resume worked (an orphan was reconciled, nothing was re-run).
- Disclosed:
  - a rank-8 carry touched the stand in 1 of 3 executions;
  - the carry RCA trigger fired once (s28149, 11.0 mm, the cube on the floor).

**RCA (D40, read-only; P-193):**
1. *The three A7d stops were false positives.* B held the cube, at about 19 N per pad. In the A-from-above
   receive, A's opening pads still pressed about 3 N at the separation point and dragged the cube up into B.
   - Two of the three stops were replayed (s28148, s28150), bit-identical to the records. In them, A's tangential pad
     force explains 104-105 % of the dip (`docs/DECISION_LOG.md:277`, P-198).
   - The third stop (s28147) was not replayed. Only a normal release of that tour was, for comparison
     (`experiments/D41_rca_replay/README.md:82-84`). That it had the same cause is an `INFERENCE` from its record.
2. *The carry loss was a compiler defect.* A 2π joint-3 wrap mismatch was executed with no start-continuity check
   and no speed limit: 360° in 0.167 s. About 13 % of compiled plans contained the mismatch.

P-193 states that no physics, magnet, grasp or threshold change occurred.

**Fixes approved for round 2** (`docs/DECISION_LOG.md:273-277`):
- P1 compiler continuity, P2 start guard and carry speed caps, P4 carry-loss and A-empty rules (P-195);
- memory fixes F1/F2, accepted only under a bit-identical regression (P-194);
- D42 fields required in scored records (P-197);
- the A7d decision C2c, which re-checks a reversed or rising window and has a 0.6 s fail-safe (P-198). Offline:
  0/193 clean false positives and 5/6 recorded drops detected. Disclosed gap: partial-load drops are still missed.

**Decided with the D10 result (P-193):**
- the D10 result is kept and not re-judged;
- its seeds become development data;
- at most **2** fix-and-re-pilot rounds are allowed before the freeze (P-193 (e)).

The `main` README summarises the same result and causes in plain language (`main:README.md:162-183`).

**Records-only re-judge of the D10 development records** (`tools/verify_g4.py`, 2026-12-19). `FACT` from its run
(`docs/REPRODUCE.md` §0.3 and §4.4). **D10 development records only; scored G4 not yet run; a smoke run is never
a G4 verdict.**
- Exit 0. On the six D10 records (`experiments/E9_scored_g4/pilot_d10/run/results/`) the run-level checks are OK,
  including the kill-and-resume evidence (one orphan logged and reconciled at start 2).
- 2 of 6 tours pass (s28145, s28146), as P-193 recorded (`docs/DECISION_LOG.md:272`).
- s28147, s28148 and s28150 stop on A7d "drop suspected", and s28149 on "A2/I1 failed" after the carry-3 loss.
- Each failing tour fails first on `5.1 ops-recorded` (reason `OTHER`, Appendix A). Its other failing criteria
  include:
  - the stand contact of s28147 (`5.3 contacts`);
  - the A7d drops (`5.3 A7d-drop`);
  - s28149's unsupported carry phases (`5.3 support`).
- D8 pose change: 60 handoffs within 1 mm / 2°, maximum 0.330 mm / 0.534°, as P-193.
- Agreement with criteria.py's output on the same records, run in a separate process: 6 of 6 tours agree on
  pass/fail, reason, first failing criterion and the set of failing criterion ids.
- Not re-implemented (`docs/REPRODUCE.md` §4.4, limits):
  - P4 carry-loss samples, the I1 witness, carry displacement (report only) and the §7.6 re-run;
  - fault-tour checks, which have no runner fault record to run on yet.

#### 4.4.3 Round-2 pre-freeze pilot PR2 (UNSCORED pilot; P-200 (1) verdict FAIL, P-207)

> **Note (2026-12-22).** When this subsection was written PR2 was the last allowed round (P-193 (e)); P-209
> (`docs/DECISION_LOG.md:288`) raised the cap to 3 rounds, and round 3 (PR3) is now the last (4.4.7). PR2 stays a
> recorded negative result, is not re-judged and is not counted toward PR3 (P-209). Its seeds 28151-28162 (draws
> 528151-528162) became development data (P-212 (1), `docs/DECISION_LOG.md:291`). The D36 report cited as `d36:` is
> committed on `main` in `c1a0584` (P-207, `docs/DECISION_LOG.md:286`), byte-identical to the copy read on 2026-12-20.
> Recomputed from the committed PR2 records for this revision (appendix B, rows B1-B16): 10 records, seeds
> 28151-28160; 7 of 10 tours pass; c1 5 of 5, straddle 2 of 5; the three failing turns' values; 56 turns, 3 over
> the 2.0° core-rotation limit; largest c1 core rotation 1.563°. All agree with D36 and P-207.
>
> **Exposure note** (P-212 (7), `docs/DECISION_LOG.md:291`): P-207's "tour-ending failures 1/255 operations" is D36's
> count without the 10 t0 operations; with them it is 1/265. Both figures stand; this report gives the exposure each
> time (1/255 below is D36's, 4/265 is with t0).

**Design** (P-196, `docs/DECISION_LOG.md:275`):
- fresh seeds 28151-28160, with a static E_z top-up of 28161/28162 only if the ten plans hold fewer than 15 E_z
  releases;
- holds by seed parity;
- plans compiled with the merged compiler and checked by `pilot_r2/check_plans.py`;
- the deliberate kill-and-resume is repeated.

PR2 ran at commit `2276c24` (`rca:README.md:355`, `:437`).

**Rule fixed before any PR2 result was read** (`FACT`):
- **P-199 (1)** (`docs/DECISION_LOG.md:278`, 2026-12-18): every tour that runs counts, including any top-up seed.
- **P-199 (2):** if round 2 fails, no third round follows automatically. A root-cause analysis is done, and the next
  step returns to the user as a scope decision.
- **P-200 (1)** (`docs/DECISION_LOG.md:279`, 2026-12-18): PR2 passes only if
  - every tour that runs passes the G4 criteria with zero tolerance;
  - the run state is COMPLETE;
  - the kill-and-resume check and D8 do not fail.
- P-200 was recorded when the first record existed but had not been opened.
- P-202 (1) (`main:docs/DECISION_LOG.md:281`): accept the P-200 verdict as the rule gives it.

**Early look at 6 of 10** (`FACT`, P-203, `main:docs/DECISION_LOG.md:282`). At about 21:35 UTC on 2026-12-19, with 6
of 10 records written and tour 7 running, **the user chose to see the interim results**. This was after being told
of the risk of reacting mid-run.

Commitments recorded before reading:
- the pilot is not stopped, changed, extended or re-seeded;
- the P-200 verdict is taken only on all 10 records;
- every later report of PR2 must state that interim results were seen at 6 of 10. This section does so.

**Interim counts (`FACT`, six records s28151-s28156; not from P-203, see the note below):**
- 4 of 6 tours passed (`main:README.md:184-188`);
- by hold, c1 passed 3/3 and straddle 1/3; the Fisher one-sided p is 0.20 and the 95 % CI for the tour pass rate is
  0.22-0.96 (`rca:README.md:315-318`).

The two failures (`rca:README.md:64-82`, `:211-225`, `:299-311`):
- **s28151 (straddle).** Turn t18, a +y half turn, ran to the correct final state. It exceeded two limits:
  - core rotation in A's grip **2.195°** against 2.0°;
  - non-target drift **1.391°** against 1.0°.
  - No robot signal came near a stop limit (F/T 60 % of FT_STOP), so no online rule could catch it (`:166-176`).
- **s28153 (straddle).**
  - Turn t2 (R') had core rotation **2.155°**, which already fails the tour.
  - At handoff k7, B's A2 closure was 56.255 mm, then 56.222 mm on the retry, against the band [54.68, 56.18] mm.
    The result was SAFE_STOP "A2/I1 failed", state KNOWN.

**Consequence:** "PR2 cannot pass under P-200", as recorded in P-204 (`main:docs/DECISION_LOG.md:283`). "The P-200
verdict for PR2 is FAIL whatever tours 7-10 show" (`rca:README.md:385`).

Note on sources (`FACT`): the P-203 row records the decision to look, not the counts. The 4/2 split appears in the
`main` README and the RCA, and "cannot pass" in P-204.

**Final result, all 10 records** (`FACT` from the D36 report, `d36:`, unless labelled; UNSCORED; a smoke verdict is
never a G4 verdict, `d36:17`, `:20`):
- **Run state COMPLETE**: 10 of 10 records, all ledgered, `PILOT_DONE` present (`d36:3`, `:9`); `PILOT_DONE` written
  2026-12-20T06:18:48Z (`d36:79`).
- **Seeds:** exactly 28151-28160; the top-up seeds 28161/28162 did not run, so the core figures equal the all-tour
  figures (`d36:11`, `:233`).
- **Tours passed: 7 of 10** (verdict code; `d36:26-35`, `:234`). Smoke verdict NOT PASSED, integrity holds, 2 starts
  (`d36:17`). Exact 95 % interval for the tour failure rate 0.067-0.652 (`d36:234`).
- **By hold** (`d36:232`, `:239-248`): c1 **5 of 5**, straddle **2 of 5**. All three failures are straddle tours.
- **The three failing tours, with the failures in the order the report lists them** (`d36:37-55`):
  - **s28151** (straddle): t18 D2 drift **1.391°** > 1.0° and core rotation **2.195°** > 2.0°; logged as a missed
    detection. All 32 ops ran and the final state was the expected one (`d36:216`).
  - **s28153** (straddle): first listed `5.1 ops-recorded`, the SAFE_STOP "A2/I1 failed" at handoff k7 (op 11,
    state KNOWN), which no fault rule allows in a clean tour; also t2 R' core rotation **2.155°** > 2.0°, the
    retry not followed by a passing attempt, and 11 of 30 ops (6 of 18 handoffs) completed.
  - **s28157** (straddle): t8 L2 core rotation **2.263°** > 2.0°; logged as a missed detection. All 26 ops ran and
    the final state was the expected one (`d36:222`).
- **Oracle:** 56 of 56 turns matched the cube-logic oracle; 1 SAFE_STOP; 0 harness exceptions, 0 void records
  (`d36:212`).
- **Per operation** (`INFERENCE`: report definitions, ops within a tour correlated, `d36:284`): tour-ending failures
  1 of 255 operations (exact 95 % interval 0-0.022), turns 0/56, carries 0/50, B receives 1/75 (`d36:234`). With
  limit excesses on completed turns counted as failures (the G6 note's definition), **4 of 265 = 1.51 %**
  (0.41-3.82 %): c1 0/141, straddle 4/124 (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:137-139`). D10 had
  6/116 = 5.2 % on that definition (`main:docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md:26`).
- **Margins** (`FACT`, `rca10:experiments/D51_pr2_rca_t10/results/summary.json:4-13`): over the 56 turns, core
  rotation mean 0.88°, maximum 2.263°; 3 turns over the 2.0° limit and 9 over 75 % of it.
- **Kill-and-resume: PASS**, all ten checks (`d36:253-263`). Start 1 stopped by `--stop-after 1` (exit 3) after
  writing exactly one record, s28151; start 2 reconciled it without re-running it, the ledger SHA equals the record,
  and start 2 wrote the other nine and exited 0 (`d36:62-78`).
- **D8 per-handoff pose (judged): PASS** on 148 judged handoffs, 0 FAIL, 0 not checkable; maximum **0.343 mm /
  0.596°** against 1 mm / 2° (`d36:57`).
- **Resources:** peak RSS 727 MB at most; the recorded rule gives **`min_free_mem_gb` = 2.0 GB** (P-186 (2), P-188
  MEM a); total wall time 22.70 h (`d36:96-97`). No tour waited for memory (`d36:101`).
- **Drop rule C2c:** 74 releases decided, 3 re-checks (all E_z, all ok at 0.30 s), 0 drops, 0 fail-safe stops; carry
  rules: 50 carries, 0 start-guard shifts or stops, 0 carry-rule fires, 0 "A empty" stops (`d36:234`, `:285`).
- **Stand contact:** 0 robot-stand contacts in 50 executed carries; the excluded rank-8 carry was not executed
  (`d36:105`, `:163-164`).
- **Not measured in this report** (`FACT`, `d36:168-175`): section e (carry slip, the pre-registered RCA trigger)
  raised a `ValueError` for every one of the 10 records (the record path lies outside the report's worktree), so its
  "RCA required for 0 of 0 carries" is **not** a measured zero. The filled brief reads it as "row 7 n_rca_required 0
  (a finding)" (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:114`, `:141`); `INFERENCE`: that reading needs the
  section re-run before it is used.
- **Carry slip, re-measured** (`FACT`, development branch `g4-carry-path-fix` at `72c9527`,
  `experiments/D36_pilot_report/out_pr2_carry_remeasure/README.md:36-52`; not on `main`): the D36 report was re-run
  on the committed PR2 records with the unedited (frozen) `carry_slip.py` loaded from the checkout that holds the
  records; no code changed, no simulation. 50 carries, 0 errors; D31 carry displacement max **1.830 mm** (s28157
  carry 3); static drift after a carry max **0.053 mm**; **0 of 50** carries over the 0.10 mm RCA trigger
  (`n_rca_required` 0). Both maxima are slightly above the D32 references (1.826 mm, 0.043 mm), which have no
  pre-registered limit other than the trigger (`:50-52`). Sections a-d and f-h equal the committed report except
  timestamps, runtimes, peak RSS and output paths (`:54-59`). `INFERENCE`: the filled brief's "n_rca_required 0" now
  holds as a measurement, on development-branch evidence.

**P-200 (1) verdict: FAIL.** `FACT`: the rule needs every tour to pass (`docs/DECISION_LOG.md:279`); 3 of 10 failed.
The filled brief's mechanical reading of the rule's rows gives FAIL (rows 2, 3 and 4 do not hold; run state, the
kill-and-resume check and D8 do) (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:112-114`, `:141`). The user confirmed
the FAIL on 2026-12-20, recorded as **P-207** (`main:docs/DECISION_LOG.md:286`, commit `c51348c`: "PR2 ... result
recorded: FAIL, 7 of 10 ... User confirmed the verdict 2026-12-20").

**Tours 1-6 against the early look:** the six first tours have the same results as reported at 6 of 10
(`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:135`).

**Independent re-judge** (`FACT`, record committed on this branch at `6a0f764`,
`experiments/D50_verify_g4/pr2_rejudge/`): `tools/verify_g4.py` re-judged the 10 PR2 records from the records only
(no simulation) and agreed with criteria.py's output, made in a separate process, on 10 of 10 tours (pass, reason,
first failing criterion, criterion-id set) (`experiments/D50_verify_g4/pr2_rejudge/verify_g4_stdout.txt:34`); its own
status is 7 of 10 passes, NOT PASSED as a smoke run (`:32`), run-level checks OK (`:9`), exit 0. The first re-judge
ran on 2026-12-20 06:22 UTC and printed to the terminal only; its script and criteria dump are kept verbatim, and a
re-run at 17:01 UTC kept the stdout, with a dump byte-identical to the first (`.../pr2_rejudge/README.md`). Git checks
were skipped (`--skip-git-check`).

**X9 record-timing disclosure** (pre-stated at `rca10:experiments/D51_pr2_rca/README.md:524-531`; `FACT` from file
modification times, see the source list; `ASSUMPTION`: a record's mtime is the time it was written, as the runner
writes each record once):

| Record | mtime (UTC) | Before or after the predictions |
|---|---|---|
| s28157 (tour 7) | 2026-12-19 22:07:32 | 9 min **after** T1-T4 (`515dda3`, 21:58:33Z); 1 h 35 min **before** T5-T7 (`c770783`, 23:42:06Z) |
| s28158 | 2026-12-20 01:35:49 | after T5-T7; before the T5-T7 readings (`658833e`, 03:13:11Z) |
| s28159 | 2026-12-20 04:00:03 | after the readings |
| s28160 | 2026-12-20 06:18:46 | after the readings |

`INFERENCE`: T1-T4 were committed before any of tours 7-10 had a record. T5-T7 were committed when tour 7's record
existed, and their readings when tours 7 and 8 existed; for those the protection is procedural only (the records
were not read; review F7, `rca:REVIEW_RCA_INDEPENDENT.md:176-187`).

#### 4.4.4 Root-cause analysis of the PR2 failures (D51; development, UNSCORED, exploratory; revision 1 on six tours, re-run on ten)

**Scope of the analysis:**
- Revision 1 (below, up to the predictions) was written from the first six tours. On 2026-12-20 the same analysis
  was re-run offline on all ten records, records only, with no simulation (`FACT`,
  `rca10:experiments/D51_pr2_rca_t10/RUN_INFO.txt:1-4`); its outputs are the prediction outcomes and the ten-tour
  numbers further down.
- Records only. No simulation, replay or compile ran, and nothing under `pilot_r2/` was written. The six records'
  SHA-256 hashes are unchanged (`rca:README.md:1-11`).
- Every statistical test was chosen after the results were seen (`:19`).
- An independent review (an AI assistant, not a human expert; `REVIEW_RCA_INDEPENDENT.md`) reproduced the tables
  byte for byte, apart from line endings. Its findings led to revision 1 (`rca:README.md:21-46`;
  `rca:REVIEW_RCA_INDEPENDENT.md:17-31`).

**Correction of the first analysis: a statistical artefact, not evidence** (`FACT`, review F1,
`rca:REVIEW_RCA_INDEPENDENT.md:56-75`; `rca:README.md:30-34`). The first version rated cause 1 "moderate-strong" on
three correlations: corr(z0, dz) = -0.63, corr(y0, dy) = -0.88 and corr(|dz|, drift) = 0.75.
- corr(x0, x1 - x0) is negative under almost any model, a regression-to-the-mean effect. If z1 were independent of
  z0 it would be **-0.78**, and the observed -0.63 is *less* negative than that.
- In fact corr(z0, z1) = +0.92 with slope 0.75: offsets mostly **persist** through a turn.
- corr(|dz|, drift) is close to a definition, because drift is measured in the core's frame.

The rating was withdrawn.

**Further corrections from the review:**
- *F2* (`:77-96`): a pure re-seat cannot exceed 2° in either failure, because the starting offsets were 1.58° and
  1.41°.
  - t18 ended as far from square as it started (1.58° → 1.55°).
  - The G4 scope brief's wording, that the core "snaps back towards square", is contradicted for t18.
  - The first README's "re-seated the core about the face axis, by roughly the inherited offset" holds only for the
    face-axis component (`:94-95`).
- *F3* (`:97-119`): move class explains R² 0.31 of core rotation; |z0| explains 0.007.
- *F4* (`:121-128`): PR2's higher mean core rotation (2.7× G2's) is partly a move-mix effect. It is not evidence
  that offsets grew.

**Revised cause ranking** (`rca:README.md:364-379`). `INFERENCE` unless marked; no cause is established.

| Rank | Cause | Status in revision 1 |
|---|---|---|
| 1 | (id 1) Inherited cube-orientation offsets about the pad normals, carried through handoffs and partly re-seated in turns | A contributor in both core-rotation failures and the main explanation for t2. **Not enough by itself to exceed 2° in either.** Moderate for +x prime turns (within-class corr 0.96, n = 11), weak for ±y half turns (corr 0.02, n = 13) |
| 2 | (id 5, new) Move type: ±y half turns rotate the core more (1.10° mean against 0.49° for quarter turns), independently of the offset's size | **Plausible.** For t18 about as consistent with the records as cause 1: t18 ≈ a 1.81° face-axis re-seat combined with a 1.24° pad-normal rotation, √(1.81² + 1.24²) = 2.19° (`rca:README.md:146-153`) |
| 3 | (id 2) A2 band never calibrated for straddle grips (+0.56 mm shift, `FACT`), plus the inherited 1.6° cube-in-A offset at k7 (cause-1 class) | Linked to cause 1. The B-versus-A roll mismatch at k7 was ordinary (z = +0.74); the tail was the inherited offset (z = -2.55) (`rca:REVIEW_RCA_INDEPENDENT.md:130-155`). Did not change s28153's result, because t2 had already failed it |
| 4 | (id 3) Limits calibrated outside the tour regime; drift ≈ 0.63·\|dz\| + 0.2° mostly re-measures core motion | Plausible. Changing a limit or a definition now would be post hoc (`rca:README.md:198-209`) |
| 5 | (id 4) Turn torque on t18's edge | Weak: over 56 turns, corr(FT τz, core rotation) = -0.08 |

- Not ranked: numerical sensitivity, which can be neither supported nor excluded (check X6).
- "This week's fixes caused it" is not supported: D10, before the fixes, shows the same patterns
  (`rca:README.md:344-362`; `rca:REVIEW_RCA_INDEPENDENT.md:43-46`).

**Still hypotheses** (`INFERENCE` or `PROPOSAL`; nothing below has been run):
- whether the A-held layers rotated relative to each other (replay Q1, P1b);
- whether part of the "offset" is play between the core and the cubies (`rca:README.md:157-159`);
- the straddle mechanism, which predicts "rigid" in replay Q2 ("twist" would refute it; `:293-296`);
- cause 1 against cause 5 on t18 (X4: the core squared in A's grip; `:546`).

The replays Q1, Q2, Q2c, Q1c and the variants X4-X7 are prepared and **NOT RUN** (`rca:README.md:421-549`).

**Advance predictions and their outcomes.** `FACT` that they were stated before tours 7-10 were read (texts:
`rca10:experiments/D51_pr2_rca/README.md:489-494`, `:501-522`). They were **not** stated before any PR2 result was
seen: T1-T4 (`515dda3`, 2026-12-19 21:58:33Z) came after the early look at six tours (P-203, about 21:35Z), and the
T5-T7 ranges (`c770783`, 23:42:06Z) "were chosen with the six-tour results in view, so these predictions are out of
sample only with respect to tours 7-10" (`rca10:experiments/D51_pr2_rca/README.md:505-506`). The T5-T7 readings
were pre-stated at `658833e` (03:13:11Z). Scoring was mechanical, on the new tours s28157-s28160 only, by
`check_predictions_t5_t7.py` (SHA-256 `4027d157…`; `rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:168`) for T5-T7, and
as "a mechanical check of predictions stated before tours 7-10 were read" for T1-T4 (`predictions_T1_T4.json:2`).
Outcomes (`FACT`, `rca10:experiments/D51_pr2_rca_t10/results/predictions_T1_T4.json`,
`predictions_T5_T7.json`, lines given; UNSCORED):

| Id | Claim (cause it tests) | Outcome | Values on the new tours |
|---|---|---|---|
| T1 | Straddle-minus-c1 mean B closure ≥ 0.3 mm | **HELD** | 0.572 mm, n 15 / 18 (`T1_T4:16-21`) |
| T2 | Within straddle closures, corr(A2 width, misalignment about B's approach axis) ≥ 0.5, slope 0.1-0.35 mm/° | **HELD** | corr 0.858, slope 0.183 mm/°, n 15 (`T1_T4:23-32`) |
| T3 | corr(z0, dz) < -0.3 and, at +x, corr(y0, dy) < -0.5 | **HELD** | -0.679 (n 24), -0.866 (n 14) (`T1_T4:34-41`) |
| T4 | Any new core-rotation or drift failure has a pre-turn offset ≥ 1.0° along its rotation axis | **HELD** | one new failure, s28157 t8: core 2.263°, drift 0.435°, offset along axis **1.037°** (`T1_T4:43-59`) |
| T5a | New ±y half turns rotate the core ≥ 0.3° more than new quarter turns (cause 5) | **UNDECIDABLE** | 2 ±y half turns, 9 quarter turns; needs ≥ 3 per group (`T5_T7:23-29`) |
| T5b | Within new +x prime turns, corr(core rotation, \|y0\|) ≥ 0.5 (cause 1) | **HELD** | corr 0.865, n 6 (`T5_T7:31-36`) |
| T5c | Within new ±y half turns, corr(core rotation, \|r0\|) < 0.3 (cause 5 against cause 1) | **UNDECIDABLE** | 2 such turns; needs ≥ 5 (`T5_T7:38-53`) |
| T6 | Slope of z1 on z0 0.5-0.95 and sd ratio < 1 (offsets partly persist) | **HELD** | slope 0.789, sd ratio 0.821, n 24 (`T5_T7:55-65`) |
| T7 | No new turn > 1.5° is a pure re-seat; every new ±y half turn > 1.5° has ≥ 1.0° of rotation across "back to square" | **HELD** | 4 turns > 1.5°, none a pure re-seat; the one ±y half turn (s28157 t14, 1.74°) has 1.06° across (`T5_T7:67-134`) |

What the outcomes do and do not show (`INFERENCE`):
- The review's power note still applies (F6, `rca:REVIEW_RCA_INDEPENDENT.md:156-174`): T3 passes under almost any
  model, T1 re-tests an established shift and T2's slope range includes c1's. Their HELD outcomes add little.
- T4, the one prediction with real power, held by a margin of 0.037° (1.037° against 1.0°), on a single new failure.
- The two predictions meant to separate cause 5 from cause 1 (T5a, T5c) could not be scored: tours 7-10 held only
  two ±y half turns. **The cause 1 against cause 5 question is not settled by tours 7-10.**
- The new failure, s28157 t8, is a +x half turn (side +x, q 2), a class that neither T5b (+x prime) nor T5a/T5c
  (±y half) covers. It is not a pure re-seat: |r1|/|r0| = 1.17 with cos(axis, -r0) = 0.97 and 0.57° across "back to
  square" (`T5_T7:67-82`); read with the X3 definitions, the core turned back towards square and past it.
- No cause is established; the cause ranking above (revision 1) was not revised on the ten-tour data in any committed
  file (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:193-204` is the six-tour text).
- Hold effect over the 80 turns of PR2 and D10 pooled (56 + 24; exploratory, post hoc; `FACT` from
  `rca10:experiments/D51_pr2_rca_t10/results/summary.json:92-129`, pooling per `analyse.py:124`): straddle minus c1
  mean core rotation +0.19°, permutation p 0.11; drift +0.11°, p 0.009. B closures, PR2 and D10 pooled: straddle
  minus c1 +0.563 mm, p < 1e-4 (`summary.json:170-186`, `analyse.py:140`).

**Replays: NOT RUN, deferred until after PR3.** Q1, Q1c, Q2 and Q2c were not run when the brief was filled
(`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:178-181`); the variants X4-X7 have not run either. P-208 (1) approved
running them with the diagnostic tests (X6, X4, Q4/s28157, C5b) before the scope was final; P-209 then deferred them
until after PR3 by the same user decision, "since PR3 runs the PR2 controller unchanged and its design does not
depend on them" (`docs/DECISION_LOG.md:287-288`). To be filled from the replay outputs if they run.

**RCA status after PR2 (2026-12-22; `FACT` for what the files say, `INFERENCE` for the reading):**
- The analysis of record is D51 **revision 1**, revised after the independent review `0f71be6` and the checks X1-X3
  (`experiments/D51_pr2_rca/README.md:23-49` on `main`; the original text stays in git at `9ebb7fb`). Its ranking
  (table above) was not revised on the ten-tour data in any committed file.
- T1-T7: no outcome FALSIFIED; T1-T4, T5b, T6, T7 HELD; T5a, T5c UNDECIDABLE (2 new ±y half turns), as P-207 records
  (`docs/DECISION_LOG.md:286`). The outcome table above gives the values.
- Addendum T10 (`docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md`, post hoc, "not a decision, no recommendation", `:5`, `:22`)
  reads the new failure s28157 t8 (+x half turn, the same A and B grasps as s28153 t2, `:43`) as "a cause-1 excess amplified
  by a turn-type bias on +x half turns", from a line fitted after seeing t8 on 9 turns,
  dy = -0.55° - 1.53·y0 (r = -0.96) (`:67-68`, `:75-77`); "it is a hypothesis for C5b (§5), not a finding" (`:77`).
  Recomputed from the committed tables (appendix B, B17-B19): s28157 t8's pre-turn offset along its rotation axis
  is 1.037° (T4's line 1.0°) with cosine 0.968 to "back to square".
- **No cause is established** (`INFERENCE`, as `main:README.md:207` and the T10 addendum): cause 1 (inherited
  offsets) and cause 5 (move type) both remain candidates; the predictions that would separate them were undecidable,
  and the replays have not run. c1 tours passed 5 of 5 but the c1-straddle difference is not significant at tour level
  (Fisher exact one-sided p = 0.083, two-sided 0.167; P-211 (c); recomputed, appendix B, B20-B21), and the hold is
  confounded with seed parity and the plan draw (P-211 (c)). D58's calibration (4.4.8) reads all three PR2
  core-rotation excesses with the cause-1 signature (one also with cause 5's); that is a check of a checker built on
  D51's definitions, not new evidence about the cause (`d58:` §5, last sentence).
- Option A's fix (squaring the cube in A's grip; for straddle holds) is developed in parallel on development seeds
  only, as a possible later extension (P-208 (3)); no result of it is used here.

**Scope options** (`PROPOSAL` when listed). The RCA README listed (a)-(d) (`rca:README.md:381-419`): (a) fix and
re-pilot under an amended P-193 (e); (b) narrow G4 to c1 holds; (c) a statistical pass bar fixed before more data;
(d) stop G4 and keep the negative result. The filled brief added (E), a revised metric or limit in a new
pre-registration (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:72-78`, `:238-247`). The decision is in 4.4.6.

#### 4.4.5 Negative results and corrections (kept as recorded)

- **D10 failed, 2 of 6** (P-193). It is preserved and not re-run or re-judged to a different outcome. Its causes
  were a false-alarm drop rule and a compiler wrap defect that threw the cube.
- **PR2 failed, 7 of 10** (P-200 (1) verdict FAIL; 4.4.3, `d36:26-35`). At 6 of 10 it already could not pass
  (P-204); the look was early, by the user's choice (P-203). All three failures were straddle tours and all three
  exceeded the 2.0° core-rotation limit in a turn that reached the correct state (2.195°, 2.155°, 2.263°). s28151
  also failed on drift (1.391°), and s28153 also stopped safely on the A2 band at k7. c1 tours passed 5 of 5. Tours
  1-6 did not change after the early look. The run is preserved as recorded.
- **Predictions without power to separate the causes.** T1-T7 have no falsified outcome, but T1-T3 have little power
  (review F6), T4 held by 0.037° on one failure, and the two predictions that test cause 5 against cause 1 (T5a,
  T5c) were undecidable on tours 7-10 (4.4.4). They are kept as recorded, not counted as support.
- **The D36 report's carry-slip section did not run** (`d36:168-175`): a path error on every record. Its "0 of 0
  carries" is not a measurement, and the filled brief's "n_rca_required 0 (a finding)" rested on it (4.4.3). A
  re-measurement on the same records (development branch `g4-carry-path-fix` `72c9527`, not on `main`) found 0 of
  50 carries over the trigger, static drift after a carry at most 0.053 mm (4.4.3).
- **The first RCA overstated its main cause.**
  - Its correlation evidence for re-seating was a statistical artefact.
  - Cause 1 alone cannot explain either core-rotation failure.
  - The scope brief's "snaps back towards square" was wrong for t18.

  Revision 1 keeps the original text in git
  (`git show 9ebb7fb:experiments/D51_pr2_rca/README.md`, `rca:README.md:25-26`) and narrows the claim.
- **The PR2 launcher stalled** (`FACT`, `tools/run_logged.sh:6-9` on `g4-launcher-fix`, added `a9b09ef`). At PR2
  start 1, after `run.py`'s deliberate `os._exit(3)` stop:
  - an idle spawn worker and the resource_tracker survived as orphans holding the `tee` pipe;
  - the launcher hung for **2 h 20 min**.
  - The fix (`run_logged`) was merged into `main` after PR2 and before PR3 was compiled (merge `3aedaf7`, P-212 (3)).
  - Effect on the records (`FACT`, `d36:62-79`, `:253-263`): start 1 wrote exactly one record (s28151) and exited 3;
    start 2 reconciled it with an equal SHA and did not re-run it; all ten kill-and-resume checks pass and the
    ledger has no problems. `INFERENCE`: the stall delayed start 2 but left no trace in the records; the report does
    not measure the stall itself.

#### 4.4.6 Scope decision after PR2 (`FACT`, P-208, `docs/DECISION_LOG.md:287`)

On 2026-12-20 the user approved in principle (P-208): the replays first (since deferred, P-209); **round 3 = variant B**
of `docs/G4_ROUND3_PROPOSAL_DRAFT.md` (c1 holds only, gripper B receives at 14 mm, PR2's controller unchanged, 10
tours on fresh seeds 28163-28172, pass rule 10 of 10 as P-200 (1)); option A's fix developed in parallel on
development seeds only; options E and D not chosen. P-208 states that "the choice of c1 was made after seeing PR2's
hold split and must be disclosed as post hoc, and the G4 claim narrows to a c1 receive". The rows that put this in
force (P-209 to P-212) followed the independent review of the round-3 proposal
(`experiments/D56_g4_round3/REVIEW_ROUND3_INDEPENDENT.md`, `4b0270a`, SOUND WITH CHANGES), its revision 2
(`d028661`) and the confirmation sheet `docs/G4_ROUND3_CONFIRMATION_SHEET.md` (`7ab9143`) (`docs/DECISION_LOG.md:288`).

#### 4.4.7 Round-3 design (PR3) and its post-hoc disclosure (`FACT` from P-209 to P-212, `docs/DECISION_LOG.md:288-291`; UNSCORED; pre-registration draft not in force)

**Round cap and failure path** (P-209, P-210):
- P-193 (e) is amended from 2 to **3** pre-freeze rounds; round 3 (label **PR3**, folder
  `experiments/E9_scored_g4/pilot_r3/`) is the last. If it fails, no fourth round follows; the next step returns to
  the user as a scope decision. Every pilot is still reported.
- PR2 and D10 stay recorded negative results, not re-judged and **not counted toward PR3**: "selecting PR2's five
  passing c1 tours after the fact would be post hoc" (P-209).
- Every PR3 tour that runs counts; there is **no top-up** (P-210 (1)). If PR3 fails or ends INCOMPLETE, no fourth
  round follows, a root-cause analysis is done and the scope returns to the user (P-210 (2)). Any change under the
  frozen controller paths (the 41-entry list, P-201 (1)) voids PR3 as the pilot of record. If PR3 passes, only scoring,
  report and documentation changes may follow without a new pilot.
- P-210 records that "the PR3 design was chosen after all 10 PR2 records, the D51 root-cause analysis and the interim
  view at 6 of 10 (P-203) had been read. Every PR3 report states this." **This report states it.**

**Scope narrowed to c1 one-layer receives** (P-211, post hoc, disclosed):
- (a) Every PR3 tour and every scored trial uses hold c1 (B's insertion 14 mm). The planned scored design becomes 20
  clean tours, all c1; sub-blocks 33000-33019 / 33500-33509, fault order TF1..TF5, re-run seeds 33000/33001 and n = 2
  per fault are unchanged, all c1. The controller code and the G4 gate text are unchanged.
- (b) Every statement of a G4 pass carries **"(c1 one-layer receives only, narrowed after PR2)"**. Two-layer
  (straddle) receives are not covered.
- (c) Evidence stated with the amendment: PR2 c1 passed 5/5 tours with 0/141 operations failing; straddle 2/5; the
  hold difference is not significant (Fisher exact one-sided p = 0.083, two-sided 0.167, tour level); the hold is
  confounded with seed parity and the plan draw. `INFERENCE` (uniform prior, c1 data only): P(PR3 10/10) ≈ 0.33-0.38;
  P(PR3 10/10 and scored 30/30) ≈ 0.11-0.13. (Appendix B, B20-B23, recomputes the counts, both p values and the
  upper end 0.375 of the first range.)
- (d) **Forking paths, as recorded** (P-211 (d), verbatim): "The c1 restriction was selected after inspecting PR2 by
  hold, turn type, edge and pre-turn offset; the PR2 hold difference was not significant (Fisher one-sided p = 0.083).
  A pre-data preference for C1 existed (P-168 D-2, 2026-12-02: 'prefer C1 if margins are similar'). PR3 tests the
  hypothesis 'with c1 receives the PR2 controller passes every tour' on fresh seeds; PR2's c1 tours are not pooled
  with PR3. The pass rule, seeds, size and the absence of a top-up are fixed before compile. No PR3 or scored tour is
  excluded, re-classified or re-judged by turn type, edge, hold, offset or any other subset after its record exists;
  any further scope restriction requires a new round, which P-209 forbids."
- (e) `PREREG_REV3_CANDIDATE.md` is rewritten to this rule in the freeze commit; until then the contradiction between
  its hold text and `scored_list.py` is disclosed in every PR3 report. **This report discloses it**: the candidate
  text summarised in 4.4.1 still describes 10 c1 and 10 straddle scored tours by seed parity; the c1-only rule of
  P-211 (a) supersedes it.

**Design fixed before compile** (P-212):
- Seeds 28163-28172, draws 528163-528172, re-audited before compile (`experiments/E9_scored_g4/pilot_r3/SEED_AUDIT_PR3.md`).
  28173-28199 / 528173-528199 are an unassigned G4 reserve; G6 uses none of 28151-28199.
- 10 tours, all c1, smoke mode, unscored. Pass rule as P-200 (1): every tour that runs passes the G4 criteria with
  zero tolerance and the run state is COMPLETE; a kill-and-resume FAIL, or a D8 result of FAIL or NOT_CHECKABLE,
  fails PR3; a carry RCA trigger is a finding, not a failure. The deliberate stop after the first record and one
  resume are repeated. The E_z release count of the 10 plans is reported from plan content before any tour runs.
- Code and merges committed to `main` before compile (P-212 (3); merges `3aedaf7`, `14eef7a`, `5d1ad16`, `b1f8d20`),
  then patch B01 v2 (scoring and trial-list files only; 0 controller paths): `scored_list.py` and `criteria.py`
  c1-only.
- Verdict read with `tools/post_pr3.sh` and accepted or corrected by the user (as P-202 (1)) (P-212 (5)).
- **Launch inputs** (`FACT`, commit `612fa6c`, P-218 (3), `docs/DECISION_LOG.md:297`; appendix B, B47-B49): the 10
  c1 plans were compiled at compiler commit `12eb1ab`, 10 of 10 compiled; the static plan gate
  (`experiments/E9_scored_g4/pilot_r3/plan_check.json`) passes 10 of 10 (0 failing); the plans hold **33 E_z
  A-to-B releases of 82 A-to-B handoffs** (reported from plan content before any tour ran, as P-212 (2) requires);
  the trial list (`pilot_r3/trials.json`) is s28163-s28172, label PR3, hold c1, unscored, draws 528163-528172.
- **Launched 2026-12-22T17:16:02Z at `main` `49cac47`; interrupted once, resumed by hand, ended 2026-12-24T07:52:19Z** (4.4.9). Launch time and
  commit are confirmed by `pilot_r3/logs/HEAD_at_launch.txt` (read 2026-12-24; committed in `4b5c2d7d`). The file `PILOT_DONE` does not show the end
  of PR3: it was already written when the interrupted start stopped.
- **Concurrency** (P-218, `docs/DECISION_LOG.md:297`): PR3 may run while another project's MuJoCo processes run
  (an exception to P-201 (3) for PR3 only); no other Rubiknetic MuJoCo job runs during PR3. P-218 records as
  `INFERENCE` that a concurrent job changes wall-clock time and memory pressure, not simulated results, so PR3
  verdicts are unaffected; **PR3's wall-clock figures are contended** and are reported as measured under contention.
- **Freeze-series additions** (P-217, `docs/DECISION_LOG.md:296`): scored-run fixes `SC1_01` (trial-fill tool c1
  wording, `pilot_r3` protection, tests) and `SC1_02` (an independent c1-only check in `tools/verify_g4.py`) join the
  freeze series; nothing is applied now, only at a freeze after a PR3 pass. They do not touch PR3.

`INFERENCE` (what the design can and cannot show): a PR3 pass would support "with c1 receives the PR2 controller passes
every tour" on 10 fresh tours; it would not show that straddle receives work, it would not identify the PR2 cause, and
10 of 10 alone bounds the per-tour failure rate only loosely (one-sided 95 % upper bound 25.9 % for 0/10; appendix B,
B24). A G4 claim needs the scored run as well.

#### 4.4.8 PR3 readings stated before any PR3 record (D58; `PROPOSAL` of readings; `FACT` that they were committed first)

`experiments/D58_pr3_rca/` (`PR3_PRESTATED_READINGS.md`, `check_pr3_readings.py`, `test_check_pr3_readings.py`, 24
tests) was committed on branch `g4-post-pr3-plan` at **`b5c5f14`, 2026-12-22T09:19:30Z**, before any PR3 record
existed: at 09:16Z neither `pilot_r3/run/` nor `pilot_r3/logs/` existed in the main tree (checked with `test -e` only;
nothing listed or read) and the PR3 plans were still compiling (`d58:` header). The runbook records gap G-9 as
"closed b5c5f14 at 09:19:30Z before any PR3 record" (`7ad1507`). This report has not opened anything under
`pilot_r3/run/` or `pilot_r3/logs/` to re-check that; the claim rests on the file's own statement and the commit time.

Disclosed by D58 itself (`d58:` §0): every threshold was chosen with the PR2 records and the D51/T10 analyses in view,
so the readings are out of sample only with respect to PR3; two lines were set after running the checker on PR2 (the
cause-1 cosine line 0.5 instead of T7's 0.8, and the A2 offset line 2.5°); P7 is in sample for PR2.

What is fixed in advance (`d58:` §2-§4; `INFERENCE` meanings as D58 states them, no fix chosen):
- **Per failure event (F1-F6).** F1 defines a failure event from the record fields. F2 reads a core-rotation excess
  as **C1** (offset along the rotation axis a_par ≥ 1.0°, T4's line, and cos ≥ 0.5), **C5** (a ±y half turn with
  ≥ 1.0° perpendicular to "back to square", T7 part ii), C1+C5 or NONE. F3 reads a drift excess as with core (core
  rotation ≥ 1.5°) or without core (new). F4 classifies an A2/I1 stop at c1 (A2_EMPTY below 50 mm, A2_WIDE_OFFSET
  with |misB_z| ≥ 2.5°, A2_WIDE_BASELINE, A2_NARROW, I1_ONLY). F5 puts anything else OUTSIDE_PR2_MECHANISMS. F6 gives
  a set-level reading (EXPLAINED / PARTLY / NOT_EXPLAINED by PR2 mechanisms, NO_FAILURE_EVENT, NOT_DECIDABLE).
- **Population readings on all PR3 tours (P1-P7).** P1 every c1 first B closure ≤ 55.90 mm; P2 no A2/I1 safe stop;
  P3 = T4 restated (every core or drift failure has a_par ≥ 1.0°); P4 = T5a restated (±y half turns ≥ 0.3° above
  quarter turns); P5 = T6 restated (slope of z1 on z0 in [0.5, 0.95], sd ratio < 1); P6 = T5b restated (+x prime
  turns, corr ≥ 0.5); P7 the T10 +x half-turn line out of sample (slope < -1.0, intercept < -0.2°). Each is HELD,
  FALSIFIED, UNDECIDABLE or NOT_TESTED, with the falsifying and not-testable conditions stated.
- **Guard (G1-G4).** The checker refuses PR3 paths, trial ids or records without `--pr3-results-exist`, needs
  `pilot_r3/logs/PILOT_DONE` with that flag, and requires every PR3 record to be c1.
- **Calibration on PR2** (`d58:` §5, a check of the checker, "not evidence about PR3"): set reading
  EXPLAINED_BY_PR2_MECHANISMS; s28151 t18 C1+C5 (a_par 1.113°, 1.114° from the D51 tables; cos 0.706), s28153 t2 C1 (a_par 1.223°, cos 0.867),
  s28157 t8 C1 (a_par 1.037°, cos 0.968), s28153 k7 A2_WIDE_OFFSET (56.255 mm, misB_z 3.398°). The three a_par values
  and cosines are recomputed from the committed D51 ten-tour tables in appendix B (B17-B19, B25-B28).
- Any later reading that departs from these is to be labelled post hoc (`d58:` §6).

#### 4.4.9 PR3 result (UNSCORED pilot; c1 receives only; PASS only under exception V8, accepted on these terms: P-223)

**PASS, 10 of 10 tours, only under exception V8.** **Accepted by the user on 2026-12-24 as a passed practice round, under this exception (P-223, P-222).**
Under the rules in force when the run crashed, it would not have passed. The run's own kill-and-resume check says FAIL, and that
stays in the report. The disclosure below belongs to this result and must not be separated from it.

What PR3 is: an unscored pilot. It is not a G4 result. It covers c1 one-layer receives only. That restriction was chosen
after all PR2 results were known (P-210, P-211). PR3 is not pooled with PR2 (P-211 (d)).

Read on 2026-12-24; the files are committed on `main` in `4b5c2d7d`. **R** = `experiments/D36_pilot_report/results/pr3_pilot_final_v8`
(`.md`, `.json` and the endings named below). The checker of appendix C prints the SHA-256 of each file it read, so that the committed files can be compared.

| Item | Value | Source |
|---|---|---|
| Run state; records / ledgered; end of start 3 | COMPLETE; 10 records, all 10 ledgered; start 3 ended 2026-12-24T07:52:19Z, exit 0 | **R** `.md`; `_pr3_check.json` |
| Exception V8: did its conditions hold to the end? | yes, as the tool reads them: cause read as "external confirmed", no second stop, all other kill-and-resume items pass; decision WAIVED | **R** `_pr3_check.json` (`v8`); P-222 |
| Tours passed (10 of 10 needed) | 10 of 10 | **R** `.json`, `_rejudge.json` |
| P-200 (1)-style verdict (P-212 (2)), as accepted or corrected by the user | read by the tool: PASS, V8 WAIVED. Accepted by the user: "Yes to all three", to "Do you accept round 3 as a passed practice round, with the crash exception stated in every report?" | **R** `_pr3_check.json`; P-223 |
| Kill-and-resume check; D8 gate | kill-and-resume **FAIL** in 2 of 10 items (both waived by V8 in the reading, not in the check); D8 PASS, 164 handoffs judged, largest change 0.183 mm and 0.687° | **R** `.md` |
| Failing tours and first failures | none; 0 safe stops, 0 void tours, 0 exceptions inside a tour | **R** `.md` |
| Turns matched by the oracle; largest core rotation; turns over 2.0° | 60 of 60; 1.75° (s28169, t18); 0 | **R** `.md`; records |
| Per-operation failures (exposure without t0) | 0 of 275: receives by B 0/82, receives by A 0/82, turns 0/60, carries 0/51. With the 10 t0 grasps: 0 of 285 | **R** `.md` |
| Carry slip after a carry (trigger for an analysis, not a failure) | 0 of 51 over 0.10 mm; largest 0.035 mm | **R** `.md` |
| E_z releases in the 10 plans (reported before any tour ran) | 33 E_z A-to-B releases of 82 (known before the run); all 33 carried out | `pilot_r3/plan_check.json`, `612fa6c` (B47); **R** `.md` |
| `min_free_mem_gb` re-derived from max(PR2, PR3) peak RSS (P-212 (5); a change goes into the freeze commit, P-217 (3)) | **2.0 GB, unchanged.** PR3's largest memory was 751 MB, and the D36 report gives 2.0 GB for PR3 alone, the present value | **R** `_mem_threshold.json` |
| Wall-clock figures (contended, P-218) | 23.41 h for the ten tours, 1.72 to 3.56 h each; measured under contention, standby not included (below) | **R** `.md` |
| Independent re-judge agreement | 10 of 10 tours agree. Its git check was skipped, because the records were not committed; repeated at `a91ccb17`: 45 input files tracked and unchanged, 0 frozen paths changed since `49cac47` | **R** `_rejudge.json`, `_rejudge.txt`; P-223 |
| D58 readings F1-F6 (set reading) and P1-P7 outcomes | set reading: no failure event. P1, P2, P5, P6 held; P3 not tested; **P4 and P7 falsified** (below). The rulings changed none of them | `experiments/D58_pr3_rca/results/pr3_pilot_final_v8_readings.json`, `…_readings_ruled.json` (`g4-post-pr3-plan`, `4c450fbf`) |
| Statement that the PR3 design was chosen after PR2 (P-210) and the PREREG/`scored_list.py` hold contradiction (P-211 (e)) | stated in 4.4.7 | – |

**What must be said with this result** (full texts and evidence in 4.4.9.1):
1. **The crash.** On 2026-12-23 at 00:57:19Z a worker process ended abruptly during the third tour (exit code 3). Two tours were finished. The third
   was lost and run again from its beginning; the lost attempt left no record and is counted nowhere. The time is that at which start 2 ended; the process itself was killed a few seconds earlier (see the cause below; P-228).
2. **The exception, V8.** One resume by hand was allowed. Two items of the kill-and-resume check were waived: "one scripted resume only (no start k >= 3)"
   and "start 2 ended with exit 0". Everything else had to pass as written.
3. **It loosens a rule after launch.** Rule V2, written after launch and before the crash, said that a run resumed by hand cannot
   pass. V8 changed that after the crash, for this one event. Under V2 this run would not have passed.
4. **The cause is a reading, not a proven fact.** By our reading, the system killed our worker because another project had used up the memory.
   The kernel log shows a python process killed for lack of memory at 00:57:11Z, 8 seconds before the stop. It held 623.7 MB; our worker had
   been measured at 622 MB. Other processes held 96.6 % of the listed memory. The log does not name the project.
5. **Decided before any result was seen**, by the project's own account and the commit times. Lines of the start log had been read to find
   the cause. An outside reader cannot check this.
6. **The strongest objection** (from an AI review): "You wrote down that a manual resume can never pass. Hours later it happened to you, and you changed the
   rule for your own run. You decide yourselves whether the cause was external, your own jobs were using memory too, and only your word says that nobody had looked."
7. **Our own load.** PR3 ran beside another project by choice (P-218). This project's own assistant agents held about 0.6 GB until about 00:50Z. The cause
   lies, by our reading, outside the simulation, but it is not unrelated to this project.
8. **A log that was not checked.** `/var/log/syslog` could have shown a crash of our own worker. It needs administrator rights, and the owner decided not to
   copy it. The kernel log cannot show this. The point stays open.
9. **Evidence lost through our own tests.** The folder for crash dumps keeps only the ten newest files. When we looked, all ten came from this project's own
   tests. A dump from the time of the crash, if there was one, would have been overwritten.
10. **A second breach.** On 2026-12-22, about 19:05 to 19:14Z, an assistant session ran the project's test suite beside PR3, against P-218 (2), during
    tour s28163. It may have lengthened that tour's wall time; that it did not change its result is an `INFERENCE`.
11. **A misleading marker.** The file `pilot_r3/logs/PILOT_DONE` was written when the crashed start 2 ended, not at the end of the run.
12. **A search run by mistake** (P-226). During a rehearsal in a throwaway copy, the seed search was run once on the registered block of the scored seeds. That search is the owner's act. It only read, its output was thrown away and not used, and it is still done as registered.
13. **Two risks for the scored run, described after PR3** (P-227). The release check can stop a clean tour by mistake (below), and a turn can twist the cube by more than the limit: about one in two for at least one such turn in the scored run (4.4.11).

**What was stated before PR3, and what came out** (`FACT` for the numbers; run after the acceptance, thresholds fixed on 2026-12-22 before any PR3 record existed, 4.4.8):

| | Stated beforehand | Found in PR3 | Outcome |
|---|---|---|---|
| P1 | every first closing of B's fingers at most 55.90 mm | largest 55.53 mm, 82 closings | held |
| P2 | no stop by the check of B's grip | 0 | held |
| P3 | every turn that fails has an offset of the cube of at least 1.0° | no turn failed | not tested |
| **P4** | half turns on the sides ±y twist the core at least 0.3° more than quarter turns | **0.285° more** (0.873° on 10 against 0.588° on 22) | **falsified** |
| P5 | the offset of the cube carries over from one turn to the next (slope 0.5 to 0.95, spread below 1) | slope 0.866, spread 0.899 | held |
| P6 | in +x quarter turns the twist goes with the offset (correlation at least 0.5) | 0.55 on 15 | held |
| **P7** | in +x half turns a line fitted on earlier data: slope below -1.0, intercept below -0.2° | **slope -0.77**, intercept -0.32°, 10 turns | **falsified** |

What the two failed statements mean, by the text fixed beforehand:
- **P4 weakens the reading that the half turn itself is the cause of the twist** (cause C5, 4.4.4). The difference has the stated direction and misses the line by 0.015°, but the line was set in advance and is not moved now.
- **P7 withdraws the line** that said a +x half turn pushes the core past square. It had been fitted to nine turns after the fact and did not hold on new ones. The +x half turns still show a part of it.
- P5 and P6, which speak for the other cause, the offset of the cube in arm A's hand (C1), held. P3, its sharpest test, needs a failure and was not tested. **No cause is established.** The straight-cube test (P-219) asks this question directly.

**What no failures in so few trials supports, and what not** (`INFERENCE`; exact binomial bounds):

| Failures | Highest failure rate still compatible (one-sided 95 %) | Two-sided 95 % interval |
|---|---|---|
| 0 of 10 tours | 25.9 % | 0 to 30.8 % |
| 0 of 164 handoffs | 1.8 % | 0 to 2.2 % |
| 0 of 60 turns | 4.9 % | 0 to 6.0 % |

- *Supported:* the unchanged PR2 controller completed ten fresh tours of six moves with c1 receives, in simulation. A failure rate above 25.9 % per tour is
  unlikely.
- *Not supported:* that tours do not fail. With a true failure rate of 5 % per tour, ten of ten would still happen in 60 % of cases, and
  twenty clean scored tours in a row in only 36 %.
- The bounds for handoffs and turns are too optimistic. They treat the operations as independent, but all come from the same ten tours.
- *Not tested:* two-layer receives, so PR3 does not show that c1 is the better hold. PR3 does not explain PR2's failures, and it says nothing
  about a full solve or a real robot.

**How close the tours came to the limits** (`FACT`; largest value in the ten tours; limits from `experiments/E9_scored_g4/criteria.py`):

| Quantity | Largest value | Limit | Share of the limit |
|---|---|---|---|
| Core rotation in a turn | **1.751°** (s28169, t18) | 2.0° | **88 %** |
| Drift of the other layers in a turn | 0.624° (s28169, t2) | 1.0° | 62 % |
| Core slip in a turn | 0.363 mm (s28169, t18) | 1.0 mm | 36 % |
| Change of the cube's angle in a handoff | 0.687° (s28168) | 2.0° | 34 % |
| Cubies pressed into each other in a turn | 0.167 mm (s28165, t20) | 0.5 mm | 33 % |
| Error of the turn angle | 0.406° (s28166, t10) | 2.0° | 20 % |
| Shift of the cube in a handoff | 0.183 mm (s28171) | 1.0 mm | 18 % |

- **The core rotation is a narrow margin.** One turn came within 0.25° of failing its tour, and with it PR3, which allowed no failure. It is one turn: the next
  largest is 1.398°, and 8 of 60 turns are above 1.0°.
- It is also larger than any c1 turn of PR2 (1.563°, B11). **It is not the narrowest so far:** D10 had 1.817° in a c1 tour that passed (s28145, t12). PR2 failed on the same limit three times, at 2.155° to 2.263°, all with two-layer receives
  (B5-B7, B10). By round and hold, largest value and turns over the limit:

| | D10, c1 | D10, two-layer | PR2, c1 | PR2, two-layer | PR3, c1 |
|---|---|---|---|---|---|
| Turns | 15 | 9 | 30 | 26 | 60 |
| Largest core rotation | 1.817° | 1.519° | 1.563° | 2.263° | 1.751° |
| Turns over 2.0° | 0 | 0 | 0 | 3 | 0 |

- **An independent look at the raw records** (a second assistant session with its own code; `experiments/D58_pr3_rca/PR3_INDEPENDENT_LOOK_2026-12-24.md`, branch
  `g4-pr3-independent-look`, `1e0ed04a`) found nothing that contradicts 10 of 10. It adds three narrow margins:

| Quantity | Closest value | Limit |
|---|---|---|
| Release check: load that was accepted as "B holds the cube" | 0.144 N (s28165, handoff 17) | at least 0.11 N |
| Release check: rise of the load that allowed a second look | 3.16 N/s (s28166, handoff 13) | above 2.5 N/s |
| Width at which B's fingers closed | 54.969 mm (s28170, handoff 9) | 54.68 to 56.18 mm |

- **What it could not confirm:** the turn angles, the drift and the pressing of cubies into each other come from one measuring program only; the
  saved traces do not hold them. The core rotation, the narrowest of these values, is measured by the same program, and both scorers read the stored number. It can be worked out again from
  the cube poses stored at the end of each phase: the same value in all 140 turns of the three pilots. Those poses come from the same run.
- **Not visible in the records at all:** force peaks shorter than 5 ms, the forces between cubies, and the first seconds of each tour (the pick-up from the stand).
- **A value without a limit:** the finger pads sink up to 1.915 mm into the cube (s28166, t10). No criterion judges this, so a pass does not say that it is realistic.

**The release check can stop a good tour by mistake** (`INFERENCE` from recorded data, no simulation; `RELEASE_CHECK_RISK_2026-12-24.md`, same branch; the main figures were calculated a second time with
separate code, appendix C). When arm A lets go, B's force sensor must feel the cube's weight, otherwise the robot stops with "drop suspected". Sometimes A still touches the cube and carries part of the weight.
- It did not happen in PR3, but it was close: at s28166, handoff 13, the first reading was 0.035 N, below the 0.11 N needed, while B held the cube firmly. With other sensor noise this
  release would be stopped in 17 % of cases. For the same ten tours with new noise, the chance of at least one false stop is 19 %. **PR3's 10 of 10 was in part luck with the noise.**
- For **20 new clean tours**, as in the scored run: **about 23 %, with a range of 0 to 53 %** (bootstrap over the 15 c1 tours of PR2 and PR3, which were not used to choose the rule; used together here only for
  the sensor noise, not to judge PR3). Without that one release it would be 4 %. The range is too narrow, because it cannot contain a release worse than those seen.
- One false stop fails a clean tour, and with it the scored run. This risk comes on top of the general failure rate above.
- **The check can also miss a real drop:** it missed 1 of 6 recorded ones (28143, the cube rested on B's open finger). A second watch, added because of that case (P-184), stopped the repeated tour 2.4 s after the check had said "ok".
- Whether the rule stays, changes, or a stated number of such stops is allowed is the owner's decision and is open. A change after PR3 would be a loosening and will be reported as one.

**Wall time.** Start 3 counted 69,628 s, but 107,977 s passed between its start and its end. A standby of the laptop on 2026-12-23 (06:28:29Z to
16:48:44Z, 37,215 s) explains most of the difference (`INFERENCE`). Recorded hours therefore leave standby out, against what had been expected when the
pause was noted. Real time can be longer than recorded time.

**What comes next.**
- **Not approved by the acceptance** (P-223): the merges, the freeze and the scored run.
- **Since then:** the straight-cube test was made and read (P-233). The owner approved the first step of a repair, pressing the cube straight before a turn (P-234). Before it began, the expected gain turned out to be overstated (P-238). **The pressing was dropped and never ran** (P-243; 4.4.11).
  Another idea, aiming arm A's hand, was tried on recorded half turns and ended **not decided** (P-256). On ten new development tours it gave less twist; 9 of 10 whole tours would have passed G4's own rules; the size of the gain is uncertain (G 0.03 to 0.64) (P-271, P-275; 4.4.12).
- **Where it stands** (P-257, P-271): nothing further is approved, and the final test with the present robot program is not being prepared now. Putting aiming into G4 would change the program. That would need a new practice round, which P-209 does not allow today, and a changed claim (P-211). Whether it follows is the owner's decision and is open. PR3 would then lose its role as the base and would still be reported.
- *If the present program is kept,* in the order of the runbook (`docs/G4_AFTER_PR3_RUNBOOK.md`, sections 2.1 and 2.2, branch
  `g4-post-pr3-plan`, `2849d71`): merges, tool patches and their tests; checks that the controller is unchanged; D-3 (five fault smoke tours: compile, then run);
  D45 stage 0; seed search and compile of the 30 scored plans; plan check; revision 3 of the pre-registration, rewritten to c1 and
  reviewed; **then** the freeze and its tests; the scored run; two repeat runs; verdict and records. D-3 and D45 come **before** the freeze: P-212 (6)
  names the freeze first, and the runbook reads that as a list, not an order (its gap G-21). Every statement of a G4 pass carries the P-211 (b) phrase.

##### 4.4.9.1 The crash during PR3 and the exception granted for it (written before any PR3 result; must stay in every version)

Sources: `experiments/D58_pr3_rca/PR3_CRASH_EXCEPTION_BEFORE_READING.md` and `PR3_V8_CAUSE.json` in the same folder, and
`docs/REVIEW_V8_TOOLS_2026-12-23.md`, all on the public branch `g4-post-pr3-plan` (`8a616fc`). The ruling, called V8, stands in
the decision log as P-222; its disclosure is P-224.

**What happened** (`FACT` from those files):
- PR3's second start ended at 2026-12-23T00:57:19Z, during the third tour. The runner reported that a worker process had
  been "terminated abruptly".
- The machine's memory was used up. Hundreds of small helper processes of another project on the same machine were
  running. PR3 ran beside that project by choice (P-218).
- This project's own agents had also been running jobs in the hour before, about 0.6 GB when they were stopped at about
  00:50Z.

**The exception.** The rules for PR3 included one, called V2, that said: after an unplanned interruption and a resume by
hand, PR3 cannot pass. It spelled out a condition fixed before launch (P-212 (2): a failed kill-and-resume check fails PR3). V2
itself was written on 2026-12-22 at 17:44Z (`f526cb5`), 28 minutes after launch and about seven hours before the crash. After the crash the project owner chose, from three options, to continue and still allow a pass:
- one resume by hand (start 3) is allowed, with the same trial list and the same code. The interrupted tour runs again from
  its beginning, and the tours already recorded stay as they are;
- two items of the kill-and-resume check are waived for this event only: that no third start exists, and that start 2
  ended normally;
- everything else stands: all 10 tours must pass with zero tolerance, both scorers must agree, and there is no fourth
  round;
- it holds only if the cause lies outside the simulation, and it covers no second event.

**This loosens a rule after launch.** It is not a clarification. The tools that check it were also changed after the crash.
The project states that nobody had opened a PR3 record, trace or tour result when it was decided. Some lines of the start's
log had been read; the project says they named no result. An outside reader cannot check either statement.

**The strongest objection**, in the reviewer's words (section 7 of the review; the reviewer is an AI assistant):

> "You wrote down that a manual resume can never pass. Hours later it happened to you, and you changed the rule for your
> own run. You decide yourselves whether the cause was external, your own jobs were using memory too, and only your word
> says that nobody had looked."

What can be said in reply (`INFERENCE`): the bar for the tours did not move, the exception was written down before any
result was read, and the evidence on the cause can be checked in the committed file. The objection is not removed by this. The
review calls the exception defensible for an **unscored pilot**, if the cause is settled from the kernel log before any
record is opened and if every statement of a pass carries the exception. It says that "passed 10 of 10" without the
exception would mislead. This report follows that.

**Evidence on the cause** (`FACT` from the kernel log, unless marked). The rule for reading the log was committed at
04:29:58Z; the log copy was opened at 04:30:10Z.
- At 00:57:11Z, eight seconds before start 2 ended, the kernel killed a python process because memory had run out. Free swap
  was zero.
- That process held 623 MB of its own. PR3's worker had been measured at 622 MB eight minutes earlier. The next largest
  python process held 407 MB.
- 709 small python processes held 88 % of the listed memory, the killed process about 3 %.
- There is no python crash line in the log around that time.
- `INFERENCE`: the killed process was PR3's worker, and the shortage came from outside the simulation. The committed reading
  is "external confirmed".

**Limits of this evidence:**
- The kernel log names no project. The link to PR3 rests on name, size and time, and the link to the other project on a
  count of its processes five minutes before.
- The project wrote the rule for reading the log, and the project read the log. The copy existed before the rule was
  committed, though it had not been opened, by the project's own account.
- The committed file holds selected lines, with the host name masked. Its description says that all kills of two hours
  are in it; three later ones are missing. They lie outside the time window and change nothing; the correction is
  recorded.
- The project's own jobs made the shortage come somewhat sooner. "Outside the simulation" is fair; "nothing to do with this
  project" is not.
- Whether the interruption could change a tour's result was not tested for this event. The interrupted tour starts again
  from its beginning. In PR2 a resume left the recorded tour untouched (4.4.3); no tour was run twice to compare.

##### 4.4.9.2 The outcome in one paragraph

*Four texts were written before any result was known: PASS, FAIL, UNDECIDABLE and INCOMPLETE. The first is kept, with one sentence changed after P-223 (marked); the others are deleted. They stand in this file at `b75d1be6`.*

> PR3 met its rule: all ten tours passed, with c1 one-layer receives only. It did so **under an
> exception to its own rules**. During the third tour a worker process was killed, by our reading from outside, and one resume by hand was
> allowed. The rules in force at the time said that such a run could not pass; that rule was loosened after launch and
> after the crash, and, by the project's account, before any result was seen (4.4.9.1). Under the original rule this run
> would have failed its kill-and-resume check. PR3 is an unscored pilot. *[Changed:]* The user has accepted it on these terms (P-223); this approves
> neither the freeze nor the scored run. It is not a G4 pass, it says nothing about two-layer receives, and it does not explain PR2's
> failures. The c1 restriction was chosen after PR2's results were seen, and PR3 is not pooled with PR2.

#### 4.4.10 What is pending, in order (`FACT` from P-207 to P-314, `docs/DECISION_LOG.md`)

1. ~~PR2 `PILOT_DONE`, its D36 report, the P-200 verdict.~~ Done: committed in `c1a0584`, FAIL recorded as P-207.
2. ~~The RCA re-run on all tours and the scoring of T1-T7.~~ Done at `baeb035` on `g4-pr2-rca` (4.4.4).
3. ~~The scope decision.~~ Taken: P-208 to P-212 (4.4.6, 4.4.7).
4. PR3: ~~compile, plan gate, trial list and launch inputs~~ (done, `612fa6c`); launched 2026-12-22T17:16:02Z at
   `49cac47`, interrupted at 2026-12-23T00:57:19Z, resumed by hand (start 3), ended 2026-12-24T07:52:19Z; ~~D36 report and
   `post_pr3.sh` reading~~; ~~the user's acceptance and the rows~~ (P-221 to P-227, 2026-12-24); ~~records and report committed~~ (`4b5c2d7d`); ~~D58 readings~~ (`4c450fbf`).
   ~~The straight-cube test~~ (P-230, P-231, P-233), corrected in P-238 (4.4.11). ~~The choice between the present robot program and a repair~~: first step of a repair approved (P-234), **never run and dropped** (P-238, P-243).
   ~~Aiming, steps 1 and 2~~: **not decided** (P-245, P-256). ~~Step 3, ten new tours~~: **less twist in new tours**, 9 of 10 whole tours would have passed G4's own rules; the size of the gain is uncertain (G 0.03 to 0.64) (P-271, P-275, 4.4.12). ~~Another practice round with a changed robot program and a changed claim~~: PR4, **10 of 10** (P-277, P-281, P-287; 4.4.13).
5. The replays (deferred until after PR3, P-209).
6. ~~D45 stage 0~~ (P-294; 4.4.14); ~~the 30 scored plans and their distances~~ (P-307, P-310; 4.4.15); ~~revision 3 and the freeze~~ (P-312; 4.4.16).
7. ~~The checks at the freeze commit~~: passed, all three (P-313; 4.4.16). **Now pending, each with its own approval:** five practice tours with planned faults (D-3), since P-290 after the freeze; the scored run; the G4 report and the sign-off (places left open: 4.4.18).

**Not done here:** no G4 claim; nothing under `pilot_r2/` or `pilot_r3/` written. PR3's files were read only after the run had ended.

#### 4.4.11 The straight-cube test, and its correction (diagnostic; UNSCORED; the cube's state was set by hand)

**In short.** In four half turns that had been picked for being large, about half of the twist goes with the cube's crooked place in arm A's hand. We first used this share for all half turns. **That was wrong:** over all of them it is about a quarter. A repair was approved on the
wrong figures; it never ran and was dropped (P-243). No cause of PR2's failures is established by this: the test used turns with one-layer receives that had passed.

**What was tested** (`FACT`; P-219, P-231; `experiments/D62_g4_repairs/C5_X4_READINGS_BEFORE_RUN.md`, branch `g5-plan-from-camera`, `e9c6f253`, fixed before any run). Five recorded turns of PR2 were repeated: all four one-layer half turns above 1.2°, and one quarter turn that does not count.
Shortly before the turn the simulated cube was set **by hand** to straight, half as crooked, and crooked the other way. Such an edit is allowed only for finding a cause, never in a run that counts.

**The first start gave no reading** (`FACT`, P-230). It began on 2026-12-24 at 14:57:42Z. Every copy that finished its simulation (2 of 6 in the first turn) crashed while saving its result. The tests had used stand-ins without the object that could not be saved. It was stopped at about 16:50Z. No measured
value was read. The second start needed the owner's new approval (P-231).

**Result of the second start** (`FACT`; P-233; `experiments/D62_g4_repairs/results/straight_cube_reading_2026-12-24.json`, `25e26a93`). All five turns count, and every unchanged turn repeated its record bit for bit.

| Turn | Twist in the record | Twist with a straight cube | Share of the crooked cube |
|---|---|---|---|
| s28156 t4, half | 1.44° | 0.63° | 0.83 |
| s28160 t8, half | 1.56° | 0.72° | 0.64 |
| s28154 t4, half | 1.48° | 0.99° | 0.50 |
| s28154 t6, half | 1.47° | 1.13° | 0.17 |
| **the four together** | | 0.40 less | **0.53** (95 % range 0.50 to 0.56, for these four) |
| s28156 t2, quarter (does not count) | 1.29° | 0.55° | 0.55 |

- By the rule fixed beforehand this is letter A, "a reason to try" the repair. It is not a proof that the repair works.
- The four turns differ widely. If they stand for all large half turns, the range is **0.09 to 0.98**.

**The correction** (P-238; `docs/G4_SOURCE_OF_THE_CROOKED_CUBE_2026-12-24.md`, branch `g5-d59-review2`, `a4d190a4`; `INFERENCE` from the records of D10, PR2 and PR3, on paper). The four turns had been picked *because* they were large. P-233 and the question to the owner used their share for all half turns.

| Over all 37 one-layer half turns | Share taken away | Estimated risk of a turn above 2.0° in the scored run, by curve 1 / curve 2 |
|---|---|---|
| today | – | 38 / 58 % |
| perfectly straight cube, **as first stated** | 0.53 | 2 / 6 % **(withdrawn)** |
| perfectly straight cube, **corrected** | **0.25** (0.09 to 0.38) | **12 / 28 %** |
| perfect pressing, on the axes it can reach | 0.12 (-0.08 to 0.32) | not estimated in the source |

- **Each pair gives the results of two fitted curves, not a range.** P-233, P-238 and the questions to the owner had called them ranges; corrected in P-242. The pairs compare cases and do not forecast; each is at least as uncertain as today's figure. For today the data allow **"about one in two; anything from about 15 to 80 %"** for at least one such turn in 20 clean tours (P-227; `docs/REVIEW_CORE_ROTATION_RISK_2026-12-24.md`, branch `g4-decision-audit`, `09e8559f`).
- **The repair, pressing the cube straight, was approved** as a first step of at most 60 machine-hours (P-234). **It never ran** (P-238) **and was dropped on 2026-12-24** (P-243). No machine-hours were used for runs. Its design asks for a gain of 0.25. By the author's own force model it would leave about 0.7 of the crookedness, where its rule allows half
  (P-238; `DESIGN_V4.md`, branch `g4-repair-design`, `bc039b13`). Author and reviewer both expect it to fail.
- **A new observation, seen once and after the fact** (`INFERENCE`): a half turn twists the cube towards a fixed place about 0.7° beside straight, a different one per side. So straight is not the best start. If arm A received the cube with a small calculated turn ("aiming"), the half turns' mean square would fall by 0.45 (0.02 to 0.64) on PR3
  and by 0.75 (0.50 to 0.84) on D10 and PR2, on paper. A second reader confirmed the calculation of the design made from it, and found that for its 13 turns the gain is 0.44 with a range that includes zero (-0.14 to 0.62), and 0.19 without the three largest turns (`e043fcd7`, branch `g4-decision-audit`).
  Its numbers come from the true pose of the cube, which only the simulation gives. It has been tried since: 4.4.12.
- The false stop of the release check (4.4.9) is untouched by all this.

#### 4.4.12 Aiming arm A's hand, steps 1 to 3 (development; UNSCORED)

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

**In short, step 3 first** (P-271). On ten new tours the word fixed beforehand is **LESS TWIST IN NEW TOURS**. **9 of 10 whole tours would have passed G4's own rules.** Ten development tours, picked for half turns. Not a practice round. No rate for G4 follows. The margin was narrow, the size of the gain is uncertain (P-275), and no half turn was brought from above G4's limit to below it.

**In short, step 2** (P-256). On 13 half turns that had been flown before, the twist became smaller on the whole, but the gain rests on the few turns that had twisted most: without the three largest it is gone. One of the four conditions fixed beforehand was not met. **The result is NOT DECIDED.** It is no result for G4, and it gives no rate for new tours. Five of the 13 twisted more than before, and the 95 % range of the gain includes none.

| Step | What was done | Outcome | Machine-hours |
|---|---|---|---|
| 1 (P-243, P-245) | four recorded half turns of PR3 flown again, with and without the angle from the same moment | the cube follows the hand; the twist was not looked at | 3.23 of 5 |
| 2 (P-246, P-256) | nine more; then the twist of all 13 was read | **NOT DECIDED** | 6.81 of 10 |
| 3 (P-260, P-264, P-266, P-270 to P-272) | ten new tours, aimed at every half turn that counts | **LESS TWIST IN NEW TOURS**; 9 of 10 whole tours would have passed G4's own rules | 29.78 of 48 |

**Step 1** (`FACT`; `experiments/D62_g4_repairs/results/REPORT_aim_step1_2026-12-25.json`, branch `g4-repair-design`, `961eccde`). The cube turned with the hand by 1.01 of the commanded angle (0.80 across the pads, 1.11 about the pads' normal; the smallest single value is 0.46).
There was no hard stop and no foreign contact, and the smallest pad force in the handoffs was 17.7 N. This does not say whether aiming helps.

**Step 2** (`FACT`; `REPORT_aim_step2_2026-12-26.json`, same folder, `8aed2970`; rules in `DESIGN_AIM_V2.md`, `e64d63f1`, fixed before the run). G is the part of the mean square of the twist that goes away; below zero the twist has grown. The slope says how the twist answers the change of the start; an angle without effect would give 0. A slope near -1 would also come out if every turn ended at random, so the slope alone proves nothing (same page).

| Condition for "less twist", all four needed | Found | Met? |
|---|---|---|
| G at least 0.25 | 0.49 | yes |
| G above 0, whichever tour is left out | 0.38 to 0.59 | yes |
| slope below -0.4 with its whole 95 % range | -1.32 (-1.50 to -1.23) | yes |
| G above 0 without the three largest recorded turns | **-0.11** | **no** |

| Half turn | s28169 t18 | s28164 t6 | s28169 t2 | s28171 t14 | s28163 t8 | s28171 t10 | s28164 t2 | s28169 t16 | s28166 t4 | s28171 t2 | s28167 t2 | s28163 t4 | s28169 t6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Twist in the record | 1.75° | 1.40° | 1.32° | 1.03° | 0.94° | 0.89° | 0.72° | 0.58° | 0.38° | 0.37° | 0.36° | 0.35° | 0.17° |
| Twist with the angle | 0.76° | 0.43° | 0.41° | 0.50° | 0.28° | 0.20° | 0.41° | **0.98°** | **1.08°** | **0.85°** | 0.33° | **0.87°** | **0.63°** |

- The 95 % range of G is **-0.24 to 0.70**; it includes no gain at all.
- The twist was smaller in 8 of 13 half turns and larger in 5 (bold). The largest was 1.75° in the record and 1.08° with the angle.
- **The cube does not lie straighter; a part of the movement is only shifted from the turn into the handoff before it.** The design page asks for these four values with every report of the result:

| Mean square across the approach, deg² | In the record | With the angle |
|---|---|---|
| crookedness before the turn | 0.37 | **0.51** (more crooked) |
| twist in the turn | 0.82 | 0.40 |
| crookedness after the turn | 0.57 | 0.30 |
| crookedness after the next handoff, in arm B's hand (12 half turns) | 0.84 | 0.82 |

G4 counts only the second of them. The lower crookedness after the turn is gone after the next handoff.
- `INFERENCE` (P-256): the gain comes from the few turns that twisted most. Turns that twisted little tend to twist more with the angle.

**What steps 1 and 2 do not show.**
- No rate for new tours, and no lower risk for the scored run: today's figure (4.4.11) stays. All 13 half turns came from tours that had passed, and their results were known.
- Only 13 of PR3's 20 half turns were tried, picked by computing time. Quarter turns, two-layer grips and several aims in one tour were not tried. False stops of the release check (4.4.9) are not touched.
- The numbers come from the simulation's truth, and the aim is made for the very quantity that is scored. A strict reader may call that tuning.
- Nothing about where a robot would get the angle from. In the runs it comes from fixed numbers; the running controller reads no cube pose (P-243).
- Even a clear success would be no G4 result (4.4.9, "Where it stands"). The owner was told before step 1 that new tours would confirm it with a chance of about 35 to 45 % (guesses of author and reviewer, P-243).

**Interruptions and a breach** (`FACT`; P-245, P-251, P-255, P-256). The first start of step 1 was ended after 19 minutes, and the last tour of step 2 was stopped twice, each time by the assistant program's low-memory protection. That tour began again from its start; its third start ran to the end. The programs were not changed, and no twist was read before the end.
The rule for a run that does not reach its end was written before step 2 began. A gap measurement of this project ran beside a part of step 2, against its brief; its part in the memory shortage is unknown.

**Step 3, what was fixed beforehand** (`FACT`; P-260, P-270; page `DRAFT_AIM_V3_NEW_TOURS_V2.md`, `af02e2ed`). The same fixed numbers on ten new tours, at most 48 machine-hours, each half turn also flown without the angle. The tours were picked to hold at least two half turns each, so they do not stand for ordinary tours. It is development, not a practice round, and nothing in it may change after the first simulation.
The forecast given to the owner beforehand: less twist 55 %, not decided 25 %, does not help 13 %, stopped by a serious fault 7 % (guesses). A second reader agreed to the programs (P-264). **The trial passed** (P-266): the start of a known tour, repeated bit for bit. It shows that the program repeats a record, not that a tour can be flown with aiming.
The ten plans and all angles were fixed in one commit before the first tour (`63dba0d7`, P-270): 27 half turns, no plan replaced, smallest gap 12.0 mm.

**Step 3, result** (`FACT`; P-271, with the additions in P-272 and P-275; `results/REPORT_aim_step3_2026-12-27.json`, branch `g4-repair-design`, `5d75ae6a`).

> **LESS TWIST IN NEW TOURS**
>
> **9 of 10 whole tours would have passed G4's own rules.**
>
> Ten development tours, picked for half turns. Not a practice round. No rate for G4 follows.

All ten tours flew to the end without a stop or an interruption, and no half turn was left out. The tenth tour, 887114, failed: its half turn t16 twisted the cube by 2.12° (limit 2.0°). Without the angle the same turn twisted it by 2.83°. The report names two failures, "5.2 core rotation" and "5.4 missed detections". **They are one event,** this half turn; nothing was dropped, touched or unsupported (P-275).

| Rule for this word, both needed | Found | Met? |
|---|---|---|
| G at least 0.25 | 0.38 | yes |
| chance test over whole tours at most 0.05 | 0.043 (44 of 1,024 ways) | yes, **only just** |

| Mean square, deg² | Without the angle | With the angle |
|---|---|---|
| twist in the turn, as G4 counts it (27 half turns) | 1.18 | 0.73 |
| crookedness before the turn | 0.40 | **0.53** (more crooked) |
| crookedness after the turn | 0.83 | 0.44 |
| crookedness after the next handoff (23 half turns) | 1.54 | 1.15 |

The twist is taken about all axes, the crookedness across the direction of the approach.

**The limits belong to the result:**
- **The size of the gain is uncertain** (P-275). Whole tours drawn again by lot give G between 0.03 and 0.64 (95 %). The chance test says "better than nothing"; it does not say 0.38.
- **The 38 % are measured against copies that start inside aimed tours.** Against today's robot so far (0.94 deg², 37 half turns) the difference is about 23 %. Neither number is the true gain (P-275).
- **With the angle the mean square is 0.73. The page says of values above 0.6 that the angle does not work as always** (P-275). It is also higher than in step 2 (0.43), and higher than the 0.37 to 0.44 that the page expected if the angle works as so far.
- The chance test is met only just. Without the three turns that twisted most without the angle, G is 0.22, below the line of 0.25.
- In three of the ten tours (887105, 887111, 887115) the sum of the squared twist was **larger** with the angle. The twist was smaller in 18 of 27 half turns and larger in 9.
- **The angle brought no counted half turn from above the limit to below it** (P-272). Only one of the 27 was above 2.0°, with the angle and without it. Two were above 1.5° with the angle.
- The copies cover single turns, so there is no count of passed tours for flying without the angle.
- The numbers still come from the simulation's true cube pose. That a robot could work with them is not shown.
- The reading program would not have noticed a failed carry as a reason to stop the test (P-275). It is a fault to repair before a later test.

**The drop check on the same ten tours: NOT TESTED** (`FACT`; P-269, P-272; `READING_ten_tours_2026-12-27.json`, branch `g4-drop-check-plan`, `7507c2e5`). Two possible repairs of the release check (4.4.9) were read by a rule fixed before the first tour. In all 86 releases the cube was held, and at none was today's check at more than 1 % for a false alarm. So there was nothing a repair could have made better. No rate for the scored run follows.

*State after P-275:* aiming was not part of G4, and taking it in needed another practice round (P-209), a changed claim (P-211) and the owner's decision. **Since then the decision was taken, the round was flown, and aiming is part of the frozen robot** (next section).

#### 4.4.13 Practice round 4, PR4: with aiming and a more patient drop check (UNSCORED; 10 of 10 tours; no exception)

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

**In short** (`FACT`; P-287, P-288). Ten new tours, 28173 to 28182, six random moves each, one-layer grips only. **All ten passed, without an exception.** Both judges agree on every tour, and the user confirmed the pass. It is a practice round and never a G4 verdict.
**What belongs to it:** ten of ten still fits a failure rate of up to 31 % per tour. The round has no comparison without aiming, so it does not show that aiming made it pass. **The same robot fails a tour we know: 887114, by a twist of 2.12° (limit 2.0°).**

**Why there was a fourth round.** PR3 had been called the last one (P-209). After the aiming test (4.4.12) the user allowed one more, with two changes of the robot together and a changed claim (P-277, P-281, P-282). Both changes are on in every tour:

| Change | What it does | What was known before the round |
|---|---|---|
| aiming | arm A's hand is turned by a fixed angle, at most 1.0°, when it receives the cube before a half turn | less twist in ten development tours; the size of the gain is uncertain (4.4.12) |
| more patient drop check ("way 4") | before the robot stops for a dropped cube it looks again while arm B's fingers stand at a cube's width, at most 0.6 s | tried on recorded releases only; the ten aiming tours could not test it (P-272) |

Both were made after results had been seen, and aiming works on the very quantity that is judged. Main kept the robot of round 3 until the round had passed (P-284).

**Fixed before the first tour** (`FACT`; `experiments/D67_g4_round4/DESIGN_ROUND4.md`; P-285, P-286):
- all ten must pass, no tour is repeated or taken out, at most six starts, and rules for interruptions stand beforehand (PR3 had needed an exception for that);
- a proof run: tour 887114 was flown again with the new program and came out **equal** to its record. That shows that the program repeats a known tour. It also shows that today's robot still fails this tour;
- plans, angles, a second forecast and all gaps were committed before the first start. Smallest gap that counts 12.0 mm; arm B's open fingertip passes the cube at 2.2 mm in every plan, as before.

The chance told to the user beforehand was about 8 in 10 by the best estimate and 1 in 2 by simple counting (P-281).

**Result** (`FACT`; `experiments/D36_pilot_report/results/pr4_pilot_final.json`, `pr4_pilot_final_turns.json`; records in `experiments/E9_scored_g4/pilot_r4/run/results/PR4/`).

| Tour | Moves | Half turns | Largest twist in a turn | Result |
|---|---|---|---|---|
| s28173 | L2 B F2 U R2 B | 3 | 1.71° (t14, R2) | passed |
| s28174 | U' B' U B2 L R | 1 | 0.79° (t12, L) | passed |
| s28175 | D2 F U B U B2 | 2 | 1.01° (t4, D2) | passed |
| s28176 | L2 F D U F2 L' | 2 | 0.88° (t16, L') | passed |
| s28177 | L2 B2 R2 F' B L' | 3 | 1.00° (t6, B2) | passed |
| s28178 | F' R2 D2 B2 U2 R2 | 5 | 1.18° (t8, D2) | passed |
| s28179 | D' L2 B L U2 D' | 2 | 1.26° (t12, L) | passed |
| s28180 | D' R2 L B2 U2 D2 | 4 | 0.81° (t16, U2) | passed |
| s28181 | F2 D' R U2 R' L2 | 3 | 1.78° (t18, L2) | passed |
| s28182 | L R' U R2 B' F2 | 2 | 1.18° (t16, F2) | passed |

| Quantity | PR4 | Limit |
|---|---|---|
| turns as asked | 60 of 60 | all |
| largest twist of the cube in arm A's hand in a turn | **1.78°** | 2.0° |
| largest turn error | 0.43° | 2.0° |
| largest drift of the other layers | **0.974°** | 1.0° |
| handoffs judged | 166 of 166 pass | all |
| largest move of the cube in a handoff | 0.239 mm and 0.731° | 1 mm and 2° |
| carries | 47 of 47 | none lost |
| largest slip in one carry | 1.85 mm | none (reported only) |
| releases to arm B, looked at twice, false alarms | 83, 2, 0 | no false alarm |
| smallest load on arm B at a look that said "ok" | 0.127 N | 0.11 N |
| time | 19.7 h for ten tours, 108 to 128 min each | – |

![Every turn of the four practice rounds: twist and drift against their limits. In round 4 the largest drift lies closer to its limit than the largest twist.](../experiments/G7_techreport_checks/figures/turns_against_limits.svg)

*Every turn of the four rounds, from the committed records; script `experiments/G7_techreport_checks/figures/make_figures.py`.*

**The margins are narrow, and the narrowest is not the one we had named.** The largest twist, 1.78°, came in tour s28181, turn t18. **Closer still to its limit came the drift of the layers that should stay still: 0.974° of 1.0°,** in tour s28173, turn t14, a half turn that also twisted the cube by 1.71°. The row of the result (P-287) and the question to the user (P-288) name the twist only, and the frozen pre-registration (§12 item 7) calls it "the thinnest judged margin of all"; for round 4 that is not right. The value stood in the round's report all the time; it was noticed on 2027-01-01, after the freeze, when this section was written, and is recorded in P-314. It changes no verdict.
In the rounds before, the largest drifts were 0.65° (D10), 1.39° (PR2, a failed tour) and 0.62° (PR3). 
**What drives the drift** (D73, `experiments/D73_drift_margin/`, branch `g4-drift-margin`, `c5a6530c`; `FACT` from the records). Over the 225 one-layer turns of the four rounds and the ten aiming tours it goes only loosely with the twist (correlation 0.46). The two largest drifts belong to the only two turns in which the cube rolled by more than 1° about the turn's own axis.
**Aiming does not touch it:** in 40 half turns flown with and without the angle the mean square of the drift is 1.01 times as large with it (95 %: 0.86 to 1.20), while that of the twist fell by 41 %. No tour has failed by drift alone; one of round 2 failed by drift and twist in the same turn (s28151, two-layer grip).
**A second margin that was not named** (D73): the place of the cube after the pick-up. In round 4 it was up to 2.19 mm off, 73 % of the limit of 3.0 mm; the worst of 148 recorded starts with the range of the scored run had 2.57 mm. None was beyond the limit; such a start would fail its tour. An earlier version of this page named 2.85 mm; that start, and the next largest, had been set up to 2 mm off on purpose, while the scored run draws up to 1 mm. With its range no start above the limit is to be expected: even the worst corner of the draw with the largest scatter seen gives 2.86 mm (D73, correction).

Over the 27 half turns, all aimed, the mean square of the twist is 0.73 deg², the same as in the ten aiming tours (0.73), and two of them were above 1.5°. The forecast behind the angles missed by a mean square of 0.36 deg² (0.31 in the aiming tours) and by 1.28° at most. The 33 quarter turns are not aimed; the largest twist among them was 1.26°.

**What PR4 does not show:**
- that aiming helped: nothing was flown without it beside the round;
- that the more patient drop check works: its new part acted in no tour, and the check before it would have stopped none either;
- anything about two-layer grips, planned faults or longer tours.

Two starts were needed, as planned: one stop on purpose after the first tour, then to the end. The laptop slept at least twice while a tour was flying (s28177 and s28178); both went on by themselves (P-287). The robot program of the round is on `main` since 2026-12-29 (P-289), and PR4 takes the place of PR3 as the round of record (P-288).

#### 4.4.14 Deliberate drops (D45 stage 0), and the rule changed after them (UNSCORED)

**In short** (`FACT`; P-294; `experiments/D45_drop_injection/RESULT_STAGE0_2026-12-30.md`). In 20 trials we made the robot lose the cube, or tried to. Ten cubes were dropped, and the robot stopped ten times. **At an early release of a one-layer cube the drop check alone did not see the drop; the watch that follows it did.** The check passed 5 of 5 such drops. Every report on the drop check has to say so.

The readings were written down before the first trial. A comparison run first repeated an old record bit for bit.

| What was done | Trials | What happened | Reading fixed beforehand |
|---|---|---|---|
| arm A lets go too early, one-layer grip | 5 | 5 dropped; stopped 5 times by the watch, never by the check | the check: SAYS NOTHING (one time is unknown); check and watch: **NEEDS THE WATCH** |
| arm A lets go too early, two-layer grip | 5 | 5 dropped; stopped 2 times by the check, 3 times by the watch | beside; decides nothing |
| arm B grips too short by 8 to 12 mm | 8 | the cube was held | SAYS NOTHING: no cube was dropped |
| arm B grips too short by 13 mm | 2 | the grasp check refused, arm A never opened | no release |

- **In time?** The limit is 0.2 s after the last touch of a fingertip. For six of the ten drops the time is known: none was too late, the latest stop came 0.175 s after the last touch. **For the other four there is no time:** the robot had stopped, but the cube still touched arm B's finger when the recording ended. One of the four was a one-layer trial (A11).
- **What these times count is the decision of the program, not the arms standing still.** In the trial with 0.175 s (A06) the program decided 0.30 s after arm A's fingers had parted, and the arms acted on it only 2.04 s after the parting, when the release was over. It was that late because the cube slid off quickly; without a last brush against a finger it would have been 0.215 s, too late. This can happen only if arm A holds the cube from above. Two of the 30 scored tours let go too early on purpose; which grip they have was not looked up, so that known test tours do not decide about a repair (`experiments/D75_early_release_margin/README.md`).
- **Not shown:** how often a good tour is stopped by mistake; how reliably drops are found (5 of 5 still fits a miss rate of up to 45 %); drops while arm A aims, because both new switches of the robot were off in these trials.

![When the robot stopped after each of the ten deliberate drops. Six times are known, none beyond the limit; four have no time.](../experiments/G7_techreport_checks/figures/d45_stop_times.svg)

*Same script; source `experiments/D45_drop_injection/results_stage0/score_options.json`.*

**A rule was changed after this result** (P-295, P-296). By the old rule a planned early release that ends like A11 would have failed the scored test, although the robot had stopped. With one of five trials ending like this, both scored tours of this kind would have escaped it with a chance of 54 to 64 % (`INFERENCE`). The user decided: such a stop counts as in time when the cube still touches a finger at the end of the recording. **This makes a pass more likely, and it was decided after the result had been seen.** The exception asks for a whole recording, because a second reader found that a hole in the data could otherwise hide a late stop. It changes the reading of 4 of the 17 recorded tours of this kind, all four from D45. How long the cube may lie on the finger before the stop has no limit, before and after; the longest in D45 was 2.9 s.

#### 4.4.15 The 30 scored tours: plans and distances (`FACT`, geometry; nothing flown)

The 30 tours were drawn by the registered seeds: 20 clean tours (33000 to 33019) and 10 with a planned fault (33500 to 33509), two of each of five kinds. All 30 plans are the first draws; none was replaced (P-307). Before the freeze all 30 were compiled again byte for byte the same, and all distances were measured again the same (P-312).

| | 30 scored plans | Round 4 |
|---|---|---|
| paths measured, at the grip depth flown | 3,632 | 1,293 |
| paths that touch, were not measured or are out of reach | 0 | 0 |
| paths below the planner's own limit, without touching | 23 (20 of arm B's ways to the turn, 3 transits) | 12 |
| smallest distance in a carry (cube to stand) | 9.6 mm | 9.7 mm |
| smallest distance in a transit (arm A's finger to the table) | 10.3 mm | 10.9 mm |
| arm B's open fingertip to the cube when the hand rolls back | 2.2 mm | 2.2 mm |
| carries with arm A's joint 2 beyond the maker's 116° | **6 of 153, in 5 of 30 tours, each to 120.0°** | 2 of 47, in 2 of 10 tours |
| half turns | 53, of which 37 are flown without a fault of their own if each planned fault stops its tour as planned: 34 aimed, 3 not | 27, all aimed |
| longest tour | 33 operations, 22 handoffs | 30 operations, 18 handoffs |

- **The distances are those of the plan,** with arm A's hand turned as the robot turns it. How far the moving arm strays from its plan is not in them.
- **Longer than anything flown:** two scored tours have 22 handoffs; no tour so far had more than 20.
- **Three half turns are not aimed at,** because the tour begins with them (draws 533002, 533505 and 533509).
- **A known weakness of the aiming table:** it counts three kinds of carry as zero although records show that they turn the cube. 41 of the 153 carries, in 27 tours, are of these kinds; by the table's own slope that adds at most about 0.2° to the twist of a half turn. The table was not changed (pre-registration §12 item 33).
- **Our own slip:** the first result of the distances named three files with Windows line ends. In any fresh copy of the repository the list would have been refused and a good run called INVALID. A reader found it before the freeze; everything was measured again, every value equal (P-310).

#### 4.4.16 The freeze of 2027-01-01: what holds now, and what was changed on the way (`FACT`, P-300 to P-312)

**G4's pre-registration, revision 3, is in force** (`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`; freeze commit `caa08d32`). Rules, limits, the robot's program, both judges, the 30 plans and their list can no longer be changed for this run: 97 paths. None of the 45 files that move the robot differs from round 4. **The scored run is not approved and has not flown.**

**The checks at the freeze commit passed, all three** (`FACT`, P-313; `experiments/D72_g4_after_freeze/evidence/step13`):
- a known tour was flown twice up to its second handoff, once with the true state of the cube spoiled in the record that only the judges read: the same in all 193,262 steps and all 7 decisions;
- the same tour up to its fifth handoff is bit for bit its old record;
- the tests: none failed, 2,831 passed.

*What they do not show:* this tour has quarter turns only, so arm A never aims in it.

**What a pass needs:**
- all 30 tours pass: 20 clean ones and 10 with a planned fault. One failed tour means NOT PASSED;
- both judges say PASS and agree on every tour. They are two programs, but both read the same stored measurements;
- two named tours, and every tour lost to an interruption, are flown once more and come out identical;
- one crash of our own program, or a second interruption without a provable cause, ends the test as NOT PASSED. An interruption from outside is resumed, at most six starts;
- before it, five practice tours with planned faults are flown with the frozen robot. If one fails, the scored run does not start.

**Changes on the way that make a pass more likely.** The pre-registration lists eleven (§0 item 12). The first six were approved after results had been seen:

| # | Change | Decided after |
|---|---|---|
| 1 | one-layer grips only (P-211) | round 2 had failed with the other grip |
| 2 | arm A aims (P-277) | round 3, on the very quantity that is judged |
| 3 | the more patient drop check (P-277) | round 3 |
| 4 | the exception for a planned early release (P-295) | trial A11 of D45 |
| 5 | the second look of the drop check (P-198) | three false stops in D10 |
| 6 | the repairs of carry and compiler (P-194, P-195) | a lost cube in D10 |
| 7 | a drawn tour that touches is replaced (P-278) | before any scored plan was compiled |
| 8 | a drawn tour out of arm A's reach is replaced (P-300) | the same |
| 9 | after 120 hours of computing the run goes on (P-300) | the same |
| 10 | a power cut in the middle of a line of our logs no longer ends the run | follows from rule 6 of P-300 |
| 11 | the second judge accepts a planned failed turn that came out as asked but outside the limits | recorded, not asked beforehand; named to the user later (P-303) |

It also lists seven changes that make a pass harder, among them the crash rule and the two judges. **No limit of a judged quantity was changed.** Four practice rounds were flown although two had been allowed at first: more tries to find a robot that passes.

**How likely is a pass?** (`INFERENCE`; pre-registration §6.) For one danger only, a turn above 2.0° in the scored run, the reckonings are: **about 2 in 3** that there is none (10 to 90 % range 0.34 to 0.97), from a fitted curve before round 4; **about 1 in 2** by counting, from 1 such turn in 54 aimed half turns. The chance to pass is lower, because other things can go wrong. The user was told "about even at best" (P-311).

**With the drift** (`INFERENCE`; D73, `c5a6530c`; reckoned after the freeze, with the 32 half and 88 quarter turns of the 20 clean tours). Chance that at least one turn breaks a limit:

| Limit | Best-fitting curve (95 % range) | Different curves | Counting, 54 aimed half turns |
|---|---|---|---|
| drift above 1.0° | 19 % (0 to 52) | 0.5 to 27 % | none seen |
| twist above 2.0° | 23 % (3 to 65) | 13 to 49 % | 1 seen: 45 % |
| **either of the two** | **33 % (4 to 68)** | 23 to 49 % | 1 seen: 45 % |

So "about 1 in 3" stays, now for both dangers: round 4 speaks for a smaller twist, and the drift comes on top. The curve that fits the twist worst (lognormal; 94 % for the twist, 84 % for either) is left out of the third column there. A cube that lies too far off after the pick-up adds next to nothing (an earlier "about 5 %" was wrong; 4.4.13). False stops of the drop check and the ten fault tours are in none of these numbers.

**A second reading** (`INFERENCE`; `experiments/D76_before_the_scored_choice`) weighted the curves by their fit: at least one turn beyond a limit 38 % in the 20 clean tours and 43 % with the turns of the fault tours (11 to 71 % fits). **About 4 in 10 is what is said now.** With all dangers together, the early releases and the other planned faults included, the best guess for a pass is a little above 1 in 3; fair ways to reckon give 1 in 4 to 1 in 2. Not counted: a crash of our own program, which ends the test.

#### 4.4.17 What speaks against us (to be read with any result)

Everything here is known before the scored run. None of it may be left out when a result is reported.

1. **Today's robot fails a tour we know.** Tour 887114 ends with a twist of 2.12° (limit 2.0°), with aiming, by the very quantity that aiming is for; without it 2.83°. It was flown again with round 4's program and came out equal (P-271, P-285).
2. **Two limits of the maker are not kept.** Arm A's joint 2 goes to 120° instead of the 116° of the data sheet. Arm B's wrist is commanded to turn back at up to 565 degrees per second instead of 180. Keeping both had been approved and was never built in; the user decided to go on and to say so in every report (P-303). A real arm could not fly these tours as they are. In round 4 the fast way back concerns 34 of 60 turns; in the plans of the 20 clean scored tours 46 of 120, in 19 tours. Besides, both arms are controlled by joint torques; the real xArm takes only positions or speeds (P-134).
3. **The scored tours were counted early.** On 2026-12-24 three offline studies planned the first draws of all 30 scored tours and counted the turns of the 20 clean ones: 32 half turns and 88 quarter turns. That was before aiming was decided, and the count was used in the chances behind that decision. The user was told so only on 2027-01-01, before the freeze (P-312). Whether aiming would have been added without the count cannot be shown. The angles themselves come from D10 and PR2, and no rule names a scored tour.
4. **The gain of aiming is uncertain and easily overstated.** "38 % less" is the mean square of the twist. The twist itself was about 21 % smaller. Anything from 3 to 64 % of the mean square fits, the chance test was passed only just (0.043, limit 0.05), and the comparison was with copies from tours that were already aimed. Against the robot of rounds 2 and 3 it is about 23 % of the mean square, a twist about 12 % smaller. Neither is the true gain (P-275). No half turn was brought from above the limit to below it (P-272).
5. **The drop check alone misses early releases.** It passed 5 of 5 one-layer drops of this kind; the watch after it stopped all five (4.4.14). The new, more patient part has never acted in a flown tour. If the cube slides off quickly, even the watch decides late: 0.175 s of 0.2 s in one of six comparable drops (4.4.14). The check can also stop a good tour by mistake, and one such stop fails the whole test. For the check before round 4 the chance of at least one in 20 clean tours was reckoned at about 23 % (0 to 53 %); for today's check it has not been reckoned from flown tours.
6. **A rule was loosened after a result** (P-295), and ten other changes make a pass more likely (4.4.16).
7. **The angles come from the simulation's truth.** A real robot would have to measure them itself; that has not been shown.
8. **Passing 20 of 20 would not show high reliability:** it still fits a failure rate of up to 13.9 % per clean tour (one-sided 95 %).
9. **A better rule for quarter turns was known before round 4 and not used,** because its gain rests on one turn (P-283).
10. **One computer, one simulator, one measuring program.** Both judges read the same stored values; if the measuring is wrong, both are wrong together. No human expert has reviewed any of this; the second readers were AI assistants.
11. **The drift came closer to its limit than the twist** in round 4 (0.974° of 1.0°, 4.4.13). The frozen text names the twist as the narrowest margin, and the chances told to the user before the freeze covered the twist only. Aiming does not make the drift smaller. With both limits the chance of at least one bad turn in the 20 clean tours is about 1 in 3; 4 to 68 % fits the records. A second reading has 38 %, and 43 % with the fault tours (4.4.16).
12. **The start takes up most of its limit:** in round 4 the cube lay up to 2.19 mm off its place, and the limit is 3.0 mm. No text named it before the freeze. It is not a danger worth a number (4.4.13).

The full list has 34 items: pre-registration §12.

#### 4.4.18 The scored run: places left open

Nothing below is filled before the run has ended and the verdict program has given its word. `tools/` and the judges are frozen; this section only takes over what they write.

| Place | What goes in | From |
|---|---|---|
| 1, filled: checks at the freeze commit | **passed, all three** (4.4.16) | P-313 |
| ⟦G4 SCORED 2: planned-fault practice tours⟧ | five tours, 28135, 28137, 28139, 28141 and 28143; passed or failed, each by its name | decision log; `experiments/E9_scored_g4/fault_smoke_d3/` |
| ⟦G4 SCORED 3: the word⟧ | PASS, NOT PASSED or INVALID, from both judges, with the checksums | report of `verdict.py` |
| ⟦G4 SCORED 4: tours⟧ | clean: … of 20; planned faults: … of 10; every failed tour by name, with its first failing criterion | the same |
| ⟦G4 SCORED 5: interruptions⟧ | starts, tours lost and flown again, whether the repeats are identical; computing hours | `STARTS.txt`, the repeats |
| ⟦G4 SCORED 6: margins⟧ | largest twist, drift, turn error, handoff move and place of the cube at the start; how many turns above 1.5° | the records |
| ⟦G4 SCORED 7: drop check⟧ | releases, looked at twice, false alarms; did the new part act; which rule stopped each fault tour, and was it the watch | the records |
| ⟦G4 SCORED 8: limits of the maker⟧ | 120 instead of 116 degrees and up to 565 instead of 180 degrees per second, with the number of turns flown too fast | P-303; the records |
| ⟦G4 SCORED 9: what it allows⟧ | the failure rate that still fits | the same |
| ⟦G4 SCORED 10: sign-off⟧ | the user's decision, date and row | decision log |

**The words for a pass are fixed** (P-282, P-303). They may be used only if place 3 says PASS:

> G4 passed in simulation: 20 of 20 clean tours and 10 of 10 fault tours. A clean tour has six random moves. Every grip in a handoff holds one layer only; this was narrowed after the second practice round. The third practice round was called the last, and it passed; after it two things were added, and a fourth round was flown: arm A aims, and the drop check is more patient. Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter. A real robot would have to measure these angles itself; that has not been shown.

**If it does not pass** (`PROPOSAL` for the first sentence; the rule is P-188 D-6): "G4 did not pass. … of 20 clean tours and … of 10 fault tours passed." It is then the result of G4, is kept as a negative result, and is reported as prominently as a pass would be.
With either word stand section 4.4.17 and the two numbers of place 8.

### 4.5 G5: seeing the cube with cameras (development only; UNSCORED; no pre-registration in force)

Gate text: `docs/VALIDATION_PLAN.md:84-93`. **No G5 trial has been scored. No camera has ever controlled anything here.** All
cameras are simulated. The work is on public development branches, not on `main`, except two early studies
(camera placement D21, colour reader D27).

**What exists** (`FACT`; UNSCORED):
- *A reader for the cube's colours* (D47, branch `g5-perception-kickoff`, `6847a83`; README, step 14). It was tested on images
  from the simulator, and it answers "unknown" when unsure. Two views combined read 22 of 22 states without image noise,
  and 63 of 66 with a realistic noise model. One view with that noise read only 25 of 78. With the harsher noise setting
  nothing was read (0 of 66). The 66 and 78 are the same 22 and 26 states with three noise draws each, not separate states.
- It has reported no wrong cube state so far. It has read single stickers wrongly in some tests; those states were
  reported as unknown.
- *Camera calibration from saved images* (step 17): **failed.** The cube's position comes out 0.8 to 0.9 mm wrong; the limit is
  0.7 mm (6.6).
- *The first calibration test on newly rendered pictures* (R1, step 20): **not passed** (P-237). Our own check refused a calibration that was good on all ten lines (6.6).
- *A second one, with another check, d5, made after that result* (R5, step 23): **passed once** (P-249, P-252). The cube was at most 0.042 mm off (line 0.35 mm), and a camera moved on purpose was noticed. It is a confirmation, not a discovery, and no rate follows (6.6).
- *A small trial with three slightly moved camera setups* (R6, step 24): **all three accepted and good** (P-273). The cube was at most 0.043 mm off. No rate follows, and it holds only with the list in 6.6.
- *Draft plans and test tools* for the scored run. The plan is not in force. The test file of the program that runs and judges G5's tours passed 113 of 113 in its one approved run (P-236). It uses stand-ins, no simulator and no camera, and says nothing about real pictures.

**What was tested on made-up data only.** It shows how the code behaves on its own assumptions, not that it works on images:
- the check d5 (step 22): it met all its lines on 320 made-up rigs, with 0 of 65 bad rigs near the limit accepted, at most 4.5 % (one-sided 95 %; P-244; 6.6);
- the third calibration method (step 19): 28 of 30 good made-up rigs accepted, 0 of 48 bad ones with 40 poses, at most 6.1 % (one-sided 95 %; the "0 of 78" first stated held 30 narrow sets of 20 poses; P-242). A review found that no rate may be claimed from this for rendered pictures (6.6);
- the second calibration method and the slip alarm (step 18). The calibration **failed: 0 of 10 made-up camera rigs were
  accepted**. The slip alarm met its targets, with mild noise (6.6);
- the rules for reading during motion (D54, branch `g5-s3-motion`, `89799a9`);
- the closed loop: planning from a reading, watching for errors, judging the result (D59, branch `g5-plan-from-camera`,
  `b6ff3d0`). Its own README says that all readings and tours in it are made up;
- the scored-test tools (D52, branch `g5-s2-harness`, `dcdc86e`).

**What has never been run:** the further calibration tests R2 to R4, which stay blocked, and the planned second test R1b (6.6); the large calibration test S8a, which is being planned and is not approved (P-273); a robot planning from a camera reading;
detecting and recovering from an error by camera; any scored G5 test; anything with a real camera.

`INFERENCE`: the colour reader is promising on simulated images. Measuring where the cube is, which the robot also needs,
failed several tests, then passed one, once, and a small trial with three slightly moved camera setups; the arms were taken as exact. ⟦G5: pre-registration, scored run, report⟧.

**A blind test on G4's scored tours is prepared** (`FACT`; P-308, P-309; branch `g5-slide-blind-test`, `0ca55ca9`; nothing of G4 changes). Before the camera looks, G5 expects the cube where it usually slides during a carry. The table of these slides was made again with round 4's tours and fixed with its checksum; it is to be checked on the first ten scored tours. An older table is tested beside it and decides nothing.
On round 4, which had been opened before and is therefore no blind test, all 47 carries lay at most 0.235 mm and 0.178° beside the older table.

### 4.6 G6: solving a whole cube (development only; UNSCORED; no pre-registration in force)

Gate text: `docs/VALIDATION_PLAN.md:94-103`. **No solve has been attempted, not even in simulation.** The work is on branch
`g6-offline-tools` (state of 2026-12-24: `8f69310e`; the figures below were read at `4dbce03`); related branches are `g6-s1-tools` and `g6-scaling-bench`.

**What exists** (`FACT`; UNSCORED):
- programs that turn a scramble into moves and moves into a robot plan, run a list of solves, judge them, and keep a
  register of every attempt;
- a draft plan, version 3.1, not in force. A review by an AI assistant found the newest code "ready with changes"; its
  function to resume an interrupted run stays switched off;
- the draft designs up to version 2 could **not** have met the gate: the robot never looked at the cube
  (`N1_ROUTES_TO_A_G6_PASS.md`). Version 3.1 shows the scramble to cameras, so it has to wait for G5.

**What was tested on made-up data only:** everything that runs, interrupts, resumes or judges a solve. The tests use a
stand-in for the robot, invented crashes and invented memory values.

**One test with real processes** (`FACT`, P-229; no simulator): 5 of 6 cases passed. **One failed:** a worker outlived its dead runner and never came back. A first start had ended after 3 s with an import error, before any case. The fault is repaired (`03d68627`) and shown with a made-up runner only; with real processes it is **unproven**.

**The plan compiler inside its safety layer** (`FACT`; P-248, P-250, P-258, P-263; results in `experiments/D49_g6_offline/results/`). The safety layer is a separate process that may open listed files only.
- **The first real start failed** after 2.5 s: a file was missing on the list (P-250, `3407818f`). A tiny MuJoCo test then gave the same numbers inside and outside, and a second start loaded the robot models with the same numbers (P-258, `045bb04b`).
- One stored plan of PR3 (`seq_528164`, six turns) was compiled inside: **the same as the stored plan**, 4,805 values compared, largest difference 0.0, in 622 s and at most 528 MB (P-263, `3cda99c4`).
- It shows that for this one plan the same input gives the same plan. It says nothing about the camera reading, the solver or leaks in a real solve; the cube's start state and the turns were handed over openly. The other nine plans were not compiled inside.
- *Disclosed* (P-248): on 2026-12-25 the same models had been loaded once outside the safety layer to list the files, without asking the owner first, although a reviewer had said that this needed the owner's yes.

**After G4's round 4: a study on paper** (P-301; `experiments/D69_g6_after_round4/G6_AFTER_ROUND4.md`; decides nothing). `FACT`: G6's own programs do not know the aiming yet; joined with `main` they fail every solve. The cube lies more crooked in arm A's hand with every pair of handoffs, and nobody has flown more than 11 pairs, while a solve of 20 turns has about 30.
Whether the crookedness levels off is open. `INFERENCE`: the chance of a long solve is between 1 in 3 and 3 in 4 by the best guess, but anything from about 1 in 10 to 19 in 20 still fits.

**What has never been run:** a compile of a full solve, any solve or part of one, the memory needed for one (an
estimate), and the benchmark for running several solves at once (D55, branch `g6-scaling-bench`, `310604b`: "never run for
real").

**What the estimates say** (`INFERENCE`, not results): at PR2's failure rate per operation, a ten-move solve would succeed
about 46 % of the time and a random full scramble about 22 % (`STATUS.md`, nineteenth session). An 80 % success rate would
need an operation failure rate 3 to 6 times lower. The whole plan would take about 11 machine-days, or 21 on a busy machine
(draft v3.1, §0). *The robot plan for a long solve is the largest unknown:* every compiled plan so far has six turns (`G6_READY_LIST_2026-12-24.md`).

Order fixed by decision P-215 (`docs/DECISION_LOG.md:294`): nothing runs under G6 before a G4 pass and freeze. The values
adopted by P-215 belong to draft v2.1; the later changes of v3.1 are not in the decision log yet. ⟦G6: pre-registration in
force, scored solves, report⟧.

### 4.7 G7: evaluation and release (development only; no release, tag or upload)

The G7 plan is a draft with open decisions G7-1 to G7-9 (`docs/G7_PLAN_DRAFT.md:149-157` on `main`); this report is its
skeleton (§6 of that plan).
- The records-only re-checks `tools/verify_g1.py` to `tools/verify_g4.py` exist and are on `main` (section 8).
- P-213 (`docs/DECISION_LOG.md:292`) approved in principle that the 35 git-ignored files a public clone lacks (34 UFACTORY
  robot-model files under BSD-3-Clause, 1 magnet table generated by this project) ship as a separate release asset with
  their licence notices, never committed (proposal `242c6f9`). The bundle is not built. Release drafts are in
  `docs/release/` (`PROPOSAL`).
- The release channel, the `verdict.py` skip patch and checks V1/V2 are not approved (P-213 (2)).
- The documented commands were tried in a fresh public clone on 2026-12-23
  (`docs/STRANGER_TEST_2026-12-22.md`) and again on 2026-12-24 (`docs/REPRODUCE.md`, `529a798d`); the outcome is in section 8.

⟦G7: release decisions D1-D9, clean-machine test, ablation decision G7-1⟧.

---

## 5. Ablations (existing evidence; `experiments/G7_ablations/EXISTING_EVIDENCE.md`)

Recomputed from committed records, UNSCORED, none designed as a G7 ablation
(`experiments/G7_ablations/EXISTING_EVIDENCE.md:3-7`, `:17-19`). "Meets the G7 bar" = equal evaluation conditions,
seeds and confidence estimates (`:18`).

| # | Ablation | What the records show | Meets the G7 bar? | Source (`EXISTING_EVIDENCE.md`) |
|---|---|---|---|---|
| A1 | Residual RL "no room" | B1c 0/58 failures on S (CP upper 6.2 %); only stress cells reach 10 %; no D31 row passes R-3 | No: there is no RL arm | `:25`, `:43-55`, `:57-61` |
| A2 | B0 vs B1c | S fresh paired 33/38 vs 38/38, discordant 5/0, McNemar p = 0.0625; 0 discordant the other way in every row | Partly (n = 38, p > 0.05, unscored) | `:26`, `:94`, `:119` |
| A3 | Magnets on/off (G1) | 184/184 vs 143/184 paired, discordant 41/0, McNemar p = 9.1e-13; the cube was tuned with magnets | Yes for "this magnet-tuned cube needs its magnets" | `:27`, `:140`, `:145-147` |
| A4 | NoSlip on/off (G1 rests) | warm-up (off) 1/60 above 0.5° vs rest (on) 0/60; durations and order confounded | Partly; McNemar p = 1.0 at the criterion | `:28`, `:168`, `:172-181` |
| A5 | Timestep and piece gap | 0.75 ms fails both sequences on penetration; 0.1 mm gap fails sexy6 on drift | No: one seed per setting | `:29`, `:198-203`, `:205` |
| A7 | Pad torsional friction | 0 verdict changes of 14 at 0.009 m, 1 of 14 at 0 m (a marginal B0); B1c 5/5 at every value | Partly (n = 14, unscored) | `:30`, `:218-222` |

- A1 caveat: the D10 rerun of the D31 ledger has one row above 10 % (A->B handoffs 4/34 = 11.8 %, Wilson lower bound
  4.7 % < 5 %, 0 failures inside the residual's authority), on a superseded controller; R-3 should be re-run on PR2
  before "no room" is repeated for G4 (`INFERENCE`, `experiments/G7_ablations/EXISTING_EVIDENCE.md:65`, `:75-78`).
- Not answered by existing evidence: A6 rounded edges (chosen after rehearsal), A8 camera vs simulator state (needs
  G5), A9 contact feedback, A10 fingertip geometry, A11 planning cost, A12 recovery on/off, A13 hold c1 vs straddle
  (from G4 scored if run), A14 throughput vs concurrency (`docs/G7_PLAN_DRAFT.md:80`, `:82-88`).
- How the G7 ablation item is met is open (decision G7-1, `docs/G7_PLAN_DRAFT.md:147`); which evidence counts is
  open (G7-2, `:148`).

---

## 6. Negative and uncertain outcomes

### 6.1 The silent magnet defect (G2) (`FACT`, `docs/writeup/G1_G2_DRAFT.md:328-345`)
A helper used for arm B's pre-grasp IK model uninstalled the cube's passive magnet callback, which was never
reinstalled, so every two-arm trial up to pilot 3 ran without magnets (`:334-341`). Gains and several limits were
chosen on this magnet-free cube (`:342-343`). Nothing failed loudly: turns still succeeded, e.g. pilot P5 56/56
(`INFERENCE`, `:344-345`). The fourth G2 review round found it; it was fixed, a per-step magnet activity check was
added, and the preliminary tests were re-run with magnets, 144/144 passing (`docs/writeup/G1_G2_SUMMARY.md:54-61`).

### 6.2 Post-hoc choices and fragilities (G1)
The no-magnet, gap and timestep results of section 4.1; the cube's settings were chosen with magnets on
(`experiments/G7_ablations/EXISTING_EVIDENCE.md:145-147`); rounded edges were chosen after rehearsal results
(`docs/G7_PLAN_DRAFT.md:80`). Three earlier mechanisms did not pass their scored batteries, and a fourth has no valid one
(4.1). M7 was designed after seeing how they failed.

### 6.3 G3: RL did not beat the classical controller
Section 4.3. Two single-seed pilots made B0 worse (7/33) or did not match it (22/33), fixing no B0 failure
(`docs/writeup/G3_DRAFT.md:376-377`; both counts and the 0 fixed re-counted from the records by `tools/verify_g3.py`,
section 4.3); a negative result for this residual on this task, not for RL on the cube in
general (`INFERENCE`, `:379-380`).

### 6.4 G4 pilots
Section 4.4.5 lists the G4 negative results and corrections; they are not repeated here (`FACT`, sources cited
there):
- D10 2 of 6 (P-193);
- PR2 failed, 7 of 10 (P-200 (1) FAIL, P-207), after an early look at 6 of 10 by the user's choice (P-203, P-204);
- T1-T7 held or were undecidable, without power to separate the leading causes; no cause is established (4.4.4);
- the c1-only round 3 is a post-hoc scope narrowing, disclosed as such (P-211 (d), 4.4.7); a PR3 pass would not
  cover straddle receives. PR3: 10 of 10 tours, PASS only under an exception, accepted on these terms (P-223);
- two of the statements written down before PR3 did not hold, P4 and P7 (4.4.9);
- the release check can stop a clean tour by mistake: about 23 % for 20 new tours, range 0 to 53 %, and it missed 1 of 6 recorded real drops (4.4.9);
- PR3 crashed once and went on under an exception that loosened its rules after launch (4.4.9.1). This stays in the list
  whatever the outcome;
- **our own overstatement after PR3:** the share of the crooked cube from four picked turns was used for all half turns, in a decision row and in a question to the owner; corrected from 0.53 to about 0.25 (P-238, 4.4.11). The first start of that test was lost to a program error (P-230);
- **the repair by pressing, approved on those figures, was dropped without a run** (P-243);
- **aiming arm A's hand is not decided** (P-256, 4.4.12): without the three largest turns the twist grew, and 5 of 13 half turns twisted more than before. On ten new tours it gave less twist, with a chance test met only just; 9 of 10 whole tours would have passed G4's own rules; the size of the gain is uncertain (G 0.03 to 0.64), and the angle brought no half turn from above the limit to below it (P-271, P-272, P-275);
- **PR4 (10 of 10) does not show that aiming or the new drop check helped:** nothing was flown without aiming beside it, and the new part of the check never acted (4.4.13);
- **the drop check alone missed 5 of 5 early releases of a one-layer cube;** only the watch after it stopped them (P-294, 4.4.14). Trials in which arm B grips too short dropped no cube and say nothing;
- **a pass rule was loosened after that result** (P-295), and the scored tours had been counted before aiming was decided (P-312, 4.4.17);
- **a narrower margin than the one we had named was noticed only after the freeze** (D73): the drift, 0.974° of 1.0° in round 4, which aiming does not make smaller (4.4.13);
- the first PR2 RCA's withdrawn correlation evidence;
- the 2 h 20 min launcher stall;
- the D36 carry-slip section that did not run (re-measured on development branch `g4-carry-path-fix` `72c9527`: 0
  of 50 carries over the 0.10 mm trigger, 4.4.3).

The D10 pass count and per-tour failures were re-judged from the records by `tools/verify_g4.py`, with no
disagreement with criteria.py (section 4.4.2). The PR2 records were re-judged the same way, agreeing on 10 of 10
tours (`experiments/D50_verify_g4/pr2_rejudge/verify_g4_stdout.txt:34`, 4.4.3).

### 6.5 Unvalidated assumptions and open items
- Pad friction μ 0.8, pad compliance, F/T sensor size/mass/noise are `ASSUMPTION`s (`docs/writeup/G1_G2_DRAFT.md:154-155`,
  `:175`).
- Open after both sign-offs: O-09 (real turning torque), O-10 (squeeze legality, screened to 50 N in G2), O-12 (G2 CAD
  licence); in G2 arm B's joint-limit margin of 19.1° is the tightest kinematic margin (`docs/writeup/G1_G2_DRAFT.md:450-454`),
  measured against the ranges of the model. In G4's plans the tightest is 0.0° (next point).
- **The G4 plans do not all fit the current real xArm7** (`FACT`, planned angles, not measured ones; added 2026-12-24). The model lets joint 2 go
  to 120°, the maker's data sheet for the current arm ends at 116° (the wider range is the maker's too, from its robot description). 17 of 132 carries in 10 of 26 pilot tours were planned with arm A's joint 2 exactly at 120.0°; in PR3 9 of 51 carries in 5 of 10 tours.
  A robot with the narrower range could not carry out these plans as they are. The difference had been noted before the two-arm work
  (`docs/research/PHASE_2_ROBOT_MODEL_FINDINGS.md:89-90`, `:127`). P-17 (`docs/DECISION_LOG.md:95`) approved the narrower ranges for 1305+ arms; they exist in the model as a switch, which is off, and no later row says why.
- **The wrist turns back faster than the real arm can** (`INFERENCE` from the code: every way back takes one second). After each turn arm B's
  last joint returns with the hand open but still around the cube, which arm A holds. The commanded peak is 283, 424 or 565°/s for a way back of 180, 270 or 360°; the maker
  states at most 180°/s. In PR3 this concerns 29 of 60 turns (20 half turns and 9 quarter turns), in all ten tours; in G2 59 of the 128 scored trials contain such a
  way back. Real joint speeds are not recorded; the recorded torque shows at least 334°/s for the 360° cases. The project had itself accepted this speed limit
  (R2-17, kept by P-97 (4)) and did not carry it out. At half turns on side +x after two changes of the pads, the same joint is commanded to 3.4° from its end stop of
  360°; the angle is not recorded and no code checks it. No sign of a joint held at its stop was found in the 18 such turns of the pilots.
  Sources: `experiments/D61_g6_long_plans/ARM_B_LAST_JOINT_2026-12-24.md` and `JOINT_RANGE_DECISION_2026-12-24.md` section 8 (branch `g5-plan-from-camera`, `515c8236`); numbers checked, appendix C.
  *(Corrected 2026-12-24: an earlier version said that the hand is away from the cube and named half turns only.)*
- **The start sequence of all G4 tours was never re-validated** (`FACT`): each tour begins with the start B1c, not with the start B0 that passed G2; B1c was checked only in unscored runs, and the separate
  re-validation foreseen in P-160, P-163 and P-164 (7) was not carried out (`docs/AUDIT_SECOND_OPINION_2026-12-24.md` section 2, `ae985864`).
- Whether a rebuilt robot model or magnet table reproduces the manifest hashes has not been checked
  (`docs/writeup/G1_G2_DRAFT.md:472-474`).
- **Tested length of G4 tours** (`FACT`): no tour had more than 33 operations or 20 handoffs, while the planned scored tours can have up to 24 handoffs. Of 39 different movements of arm A in PR3
  (different if any joint ends more than 0.2 rad apart), 10 occurred only once (`experiments/D61_g6_long_plans/REVIEW_2026-12-24.md`, branch `g5-plan-from-camera`).
- **The planner's gaps between the arms are not reliable** (`FACT`, static geometry; P-239; `experiments/D62_g4_repairs/CLEARANCE_REMEASURE.md`, branch `g4-repair-design`, `228aa114`). A margin is set for the parts but not for the bodies, so near misses can be missed or read too large (a real 12.5 mm was read as
  19.8 mm). Collisions are found (189 of 189 in a check). All 28 plans of D10, PR2 and PR3 were measured again: **no planned path touches.** 13 of 221 transits lie below the planner's own limit of 15 mm: three pass the table at 10.3 mm, ten the other arm at 14.3 mm, and these ten count only for the two-layer grip. Four of the 13 were flown, without contact.
  Three carries of D10 passed the stand at 0.6 mm, one of them with a logged contact; that route has been excluded since P-188. The verdicts rest on contacts logged by the simulation, not on these gaps. The fault is stated, not repaired, because a repair would change 9 plans, 4 of them of PR3. Every scored plan gets a separate check before the freeze.
  Not covered: how far the moving arm strays from its plan.
- **A second gap check of the same 28 plans, now for every kind of path measured** (`FACT`, static geometry; D64, branch `g4-plan-gap-check`, `96820eb2`; P-261, P-265, P-266): 3,974 paths, most of them counted at both grip depths. **None touches,** 22 lie below a limit of the planner (16 transits, 6 carries); at the depth flown 7 do. The smallest gaps are 0.6 mm (the D10 carry past the stand, excluded since),
  2.2 mm between arm B's open hand and the cube, and 9.1 mm between the arms.
  - A second reader found the check sound (`dda3ecba`, branch `g4-decision-audit`). A method without MuJoCo gave the same smallest gaps to the table, to the stand and between the arms, for arm A's transits and carries: 190 of 200 values agree within 0.001 mm, the other ten cannot be compared. An arm to itself, arm to cube and the paths of arm B were not calculated a second time.
  - *First not among the measured paths:* both hands closed on the cube. By the reader's calculation there the arms are 1.95 mm apart with the two-layer grip and 12.95 mm with the one-layer grip of PR3 and of the planned scored tours.
  - **Since 2026-12-27 the hand-over is measured too** (P-274; `49c9146c`): 884 more paths. **With the two-layer grip** the arms come as close as 1.9 mm to each other. **With the one-layer grip** of PR3 and of the planned scored tours it is 12.9 mm, and the smallest gap of all is then 12.1 mm, arm to stand (P-275). In all 28 plans that makes 4,858 paths; **none touches,** 22 lie below a limit of the planner as before, and every earlier value is unchanged.
  - **An inference of ours was wrong and is withdrawn** (P-261, P-265): that a fingertip of arm B may brush the cube's edge while the open hand rolls back. The records of PR3 hold that force: 0.0 N in all 12,000 samples (one every 5 ms) of the 60 roll backs (P-266).
  - It is geometry of the plans, not of the flown motion. It says nothing about the scored plans; those were measured on 2026-12-31 (4.4.15).
- Second-host bit identity of re-simulation: not tested (decision G7-9 open, `docs/G7_PLAN_DRAFT.md:155`).

### 6.6 G5: the calibration tests: several failed, two later ones passed (R5, R6)
UNSCORED development; branch `g5-perception-kickoff`, folder `experiments/D47_g5_perception/`. The targets were written and
pushed before the code.

**Step 17: calibration and cube position from saved simulator images** (`STEP17_RESULTS.md`, `8fcdc5c`). The deciding case
failed.

| Target (deciding case) | Limit | Without noise | With realistic noise |
|---|---|---|---|
| Calibration error at the cube | 0.35 mm | **0.81 mm** | **3.80 mm** |
| Scenes with the cube offset, placed within 0.7 mm | 9 of 10 | **0 of 10** | **0 of 10** |
| All scenes placed within 0.7 mm | 40 of 44 | **0 of 44** | **0 of 44** |

- The error is nearly the same in every scene. The cause given is the calibration reference: with a single grasp, an error
  in the assumed cube position goes into the cameras.
- A second case, which uses all scenes, did much better (44 of 44). It does not count: most of its calibration scenes
  sit exactly at the commanded pose, which no real set would.

**Step 18: a second method, on made-up data** (`STEP18_RESULTS.md`, `321cccd`; only the colour detector was tested on saved
simulator images).
- **0 of 10 camera rigs were accepted** with the planned set of 20 poses. Three gave no start value and seven were refused
  because the cameras were too uncertain.
- A larger set of 40 wider poses worked better: 5 of 5 rigs inside the limits, 3 of 5 accepted. It was added after the
  tuning runs, so it is not a test of the plan.
- The colour detector found the right colour in 87 % of cases without noise and 86 % with it; the target was 95 %.
- The method's own error estimate is too low, for a reason that is not known. In 47 of 140 cases the error was more than
  three times the estimate.
- One earlier setting accepted two made-up rigs with a camera just outside the 1 mm limit (1.03 and 1.04 mm).

**Step 19: a third method and a new check, called d3, on made-up data** (`STEP19_RESULTS.md`, `e2fa5e05`, with its note after the review `d3faf9d3`).
- d3 accepted 28 of 30 good rigs and, with 40 poses, 0 of 48 bad ones: at most 6.1 % (one-sided 95 %; P-242). The "0 of 78" first stated counted 30 narrow sets of 20 poses as well, which R1 does not use.
- d3 also refused all 32 disturbed rigs whose calibration was good. One line of the new edge finder was missed, and so was one line on the exposure.

**R1: the first test on newly rendered pictures. Not passed** (`FACT`; P-232, P-235, P-237; `STEP20_R1_RESULTS.md`, `3e861456`).
- d3 refused the first set (40 poses, 160 pictures) and, finally, both sets together (80 poses, 320 pictures). The only reason both times: two standard deviations of the position of camera 3 were 1.65 and then 1.23 mm; the line is 1 mm.
- **Compared with the truth afterwards, the refused calibration was good on all ten lines:** largest camera position error 0.59 mm (line 1 mm), largest direction error 0.03° (0.25°), error at the cube 0.024 mm (0.35 mm). By the outcomes fixed beforehand this is a fail, "refused although the fit was good". d3 was too careful here, not wrong.
- **A rule was changed on the way** (P-235). The first technical check of the trial pictures was wrong and stopped the run. The second was written after its four pictures had been seen; a second reader agreed before the first set was made. In it camera 3 found 8 of 11 edges, below the 75 % asked for, and three cameras were enough.
- One case, one light, one sensor model: no rate. R2 to R4 stay blocked.

**R1b: a second test with 160 poses. Not run** (`FACT`; P-240, P-241).
- With made-up errors like R1's, d3 at 160 poses accepted 9 of 12 rigs in which the arm's lengths were wrong, with errors of up to 5.7 times a line. This kind had been named beforehand as not deciding.
- **The reason first given was wrong.** P-240 stopped R1b because d3 had accepted a rig whose camera had moved, 1.89 times a line off. That rig had been judged against the camera's place before the movement. Against its place afterwards, where the calibration is used, it is good (0.92 of the line), and the stop rule would not have been met (P-241;
  `docs/REVIEW_D5_PROTOCOL_2026-12-24.md` section 0, branch `g4-decision-audit`, `1785849a`).
- R1b stays not run all the same: a stop rule is not read anew after its result because the new reading suits us, and d3 has no test that compares a camera before and after.
- So "no bad rig accepted" holds for slipped cubes and wrong poses at 40 poses (0 of 48) and for narrow sets of 20 (0 of 30), not for wrong arm lengths or moved cameras (P-242 corrects P-240 here).

**Step 22: a new check, d5, on made-up rigs. All lines met** (`FACT`; P-244; `STEP22_D5_RESULTS.md`, `558de7fa`; settings fixed in `585c3edc` before the first counted rig). 320 rigs with made-up edge errors, no picture:

| | Accepted or refused | At most (one-sided 95 %) |
|---|---|---|
| bad rigs near the limit | 0 of 65 accepted | 4.5 % |
| of these, rigs with a moved camera | 0 of 31 accepted | 9.2 % |
| rigs more than 1.5 times a line off | 0 of 56 accepted | 5.2 % |
| good rigs without a disturbance | 2 of 59 refused | 10.3 % |

- d5 was made after R1 and would accept it. **That is no evidence, and R1 stays not passed.**
- The rule that a pose list must show the cube to every camera was added after tuning and before counting. Without it d5 would probably have missed the line for good rigs.
- **d5 drops the plan's line of 1 mm for each camera's position.** It judges by the uncertainty of the cube's position. This loosens the plan, and the wish came after R1 had failed on that line; the owner approved it knowing this (P-247). 14 of the 69 rigs that d5 accepted break the plan's camera lines, although the cube lies inside its own.
- Not noticed by d5: wrong lengths of single links, small errors of the joint zeros, a camera that moves after the last pictures.

**R5: the second test on rendered pictures. Passed once** (`FACT`; P-247, P-249, P-252; `results_step23_r5_score.json`, `0bfb8831`; `results_step23_r5_moved.json`, `6fe90fc1`; 388 pictures).
- d5 accepted the calibration, and it was good: the cube was at most 0.042 mm off within 120 mm (line 0.35 mm); all four lines were met.
- With camera 3 moved by 1.2 mm after the last pose, d5 refused because of camera 3: 1.69 px, limit 0.55 px, 0.05 px before. That setup was really bad: the cube was 0.65 mm off.
- *To be said with it, always:*
  1. R1 was not passed (P-237), and d5 is the **third** development after R1's result had been seen.
  2. The pose list was checked beforehand, so that every camera sees the cube. Six of the poses were replaced because of contact.
  3. The first poses shown again had nothing to find: 32 of 32 pictures were identical. Only the camera moved on purpose tried this part of d5.
  4. A pass was expected in about 9 of 10 cases. It is a confirmation, not a discovery.
  5. The older check d3 refused this calibration too, although every camera was within 0.22 mm of its true place. Here the dropped 1 mm line would have been met.
  6. One run, one camera placement, one moved camera, simulation, arms taken as exact: no rate follows, and **S1 of the plan is not passed by this.**
- *A program fault* (P-252): the result file of the moved camera says that the calibration differs from R5's. It is the same; after a refusal the program compared an empty field. The file stays as it is.

**R6: a small trial with three moved camera setups. All three accepted and good** (`FACT`; P-254, P-273; `STEP24_R6_RESULT.md` and `results_step24_r6.json`, `de4a6f44`; 1,056 pictures, one start, nothing lost or repeated). A second reader has read it and agrees (P-275; `docs/REVIEW_RESULTS_2026-12-27.md`, `30384ac5`).

| | Limit | Setup 0 | Setup 1 | Setup 2 |
|---|---|---|---|---|
| place of the cube within 120 mm | 0.35 mm | 0.032 | 0.043 | 0.038 |
| largest error of a camera's place (decides nothing) | – | 0.52 mm | 0.45 mm | 0.61 mm |
| size of the cube | 0.5 % | -0.25 % | -0.23 % | -0.26 % |
| poses replaced because of contact | – | 5 | 1 | 5 |

- **No rate follows.** Three of three is compatible with a true rate of refusals of up to 63 % (one-sided 95 %).
- *To be said with it, always:*
  1. R1 was not passed (P-237). d5 is the third development after that result and would accept R1.
  2. R5 was accepted once, with a pass expected in about 9 of 10 cases.
  3. The cube has come out 0.23 to 0.26 % too small in **all five** calibrations so far: R1, R5 and these three. The cause is unknown and should be found before S8a (P-275).
  4. The pose lists were checked beforehand; the result holds only for such lists.
  5. The arms count as exact.
  6. The first poses shown again had nothing to find.
  7. Accepted setups that break the plan's old camera lines: 0 of 3.
  8. The cameras were moved by at most 1.5° and 1.5 %. The 2 to 5 of the planned large test S8a were not tried.
  9. No gate item is met, and S1 of the plan is not passed.
- The older check d3 refused all three good setups. It decides nothing.
- By the table fixed beforehand, planning of S8a goes on. S8a itself is not approved.
- Between the owner's yes and the first picture the second reader had asked for changes to the program. The result page names them; none touched d5, the lines, the setups, the lists or the outcomes.
- A gap in the procedure: against the run card, nobody looked at Windows' other programs right before and after the run.
- *Before it* (P-259): a rehearsal without new pictures passed 13 of 13 checks (`c01e557a`). The second reader found that these checks would not notice a bad third setup being accepted; a short trial of the reader's own closed that gap.

`INFERENCE`: R5 and R6 meet no gate item. G5 cannot start its scored run on them.

---

## 7. Compute and CPU throughput (`FACT` from the cited files; CPU-only, no CUDA dependency: `docs/G7_PLAN_DRAFT.md:48`)

| Unit | Measured | Source |
|---|---|---|
| G1 full battery | 501 records in 9,789 s at `--jobs 6` | `docs/writeup/G1_G2_DRAFT.md:233-235` |
| M7 turning, one process | 645 raw steps/s, real-time factor 0.32 | `experiments/E7_scored_m7/G1_REPORT_M7.md:128`; `docs/writeup/G1_G2_DRAFT.md:264` |
| M7 turning, 16 processes | 6,010 aggregate steps/s (3.01) | `G1_REPORT_M7.md:133`; `docs/writeup/G1_G2_DRAFT.md:265` |
| G2 full battery | 138 records in 11,519 s at `--jobs 8` | `G2_REPORT.md:78` |
| G2 trial process | median real-time factor 0.043 with 8 workers | `G2_REPORT.md:114`; `docs/writeup/G1_G2_DRAFT.md:312` |
| Two-arm control step | 159 steps/s on one process; NoSlip about 80 % of the step; magnets about 16-20 % | `docs/writeup/G1_G2_DRAFT.md:323-325` |
| G3 SAC training | 0.829 transitions/s (pilot 2), about 12.9 h for 50k steps | `docs/writeup/G3_DRAFT.md:236`, `:400` |
| G4 six-move tour | RTF 0.082-0.085 quiet, 0.055-0.058 busy | `docs/G7_PLAN_DRAFT.md:102` |
| G4 round 4 (PR4), ten tours beside other work | 19.7 h; 108 to 128 min per tour; at most 709 MB | `experiments/D36_pilot_report/results/pr4_pilot_final.json`, `c_resources` |
| Full solve (G6), estimate | about 1,930 simulated s, 6.4 h quiet / 9.4 h busy, 1.0-1.5 GB | `docs/G7_PLAN_DRAFT.md:103` (estimate, not a measurement on a solve) |
| Verdict re-checks | verify_g1 85.7 s, 2,031 MB; verify_g2 14.7 s, 120 MB; verify_g3 (G3 closure numbers) 7.0-12.3 s, 19 MB; verify_g4 (D10 records, about 100 MB read) 2.6 s, 50 MB | `docs/REPRODUCE.md` §0.3 |

- `INFERENCE` (G1 report): the magnet force law costs about 40 % while turning (`docs/writeup/G1_G2_DRAFT.md:266`).
- Scaling disagreement of about 3× between records (D48 D-1) is unresolved (`docs/G7_PLAN_DRAFT.md:88`, `:153`).
- **PLACEHOLDER:** G4 scored, G5 and G6 costs from their reports.

---

## 8. Reproduction

**What a reader can do today with a public clone and no simulation** (`FACT`; tried on 2026-12-23 in a fresh public clone of
`main` `49cac47` on the project's own machine; `docs/STRANGER_TEST_2026-12-22.md` §2.2; rows marked *12-24* were tried on 2026-12-24 in new public clones on the same machine; `docs/REPRODUCE.md` at `529a798d`, sections named in the row):

| Step | Result |
|---|---|
| Create the environment from the lock file | works |
| Re-check G3's closing numbers (`tools/verify_g3.py`) | reproduced |
| Re-judge the first two G4 pilots (`tools/verify_g4.py`) | 2/6 and 7/10 reproduced; the two scorers agree on every tour |
| Re-judge the third pilot, PR3 (*12-24*, §0.7) | 10/10 reproduced; the two scorers agree on every tour. **These programs do not know the exception;** the report program repeats the FAIL of the kill-and-resume check, and its run-level status reads "INVALID" for lack of the 35 files |
| Re-judge the fourth pilot, PR4 (*2027-01-01*, §0.8) | 10/10 reproduced; the two scorers agree on every tour; the output of `criteria.py`, the reading by the pass rule and the table of turns come out byte for byte |
| Check the list of the 30 scored tours and its distances (*2027-01-01*, §0.9) | no problem found. This reads the stored distances; measuring them again needs the 35 files |
| Run-level verdict of PR2 | "INVALID" on a clone, because 35 input files are not public; 7/10 per tour without that check |
| The number check of this report's 2026-12-22 revision | 51 checks, 0 mismatches |
| Re-check G1 (`tools/verify_g1.py`) and G2 (`tools/verify_g2.py --no-artifacts`) | both pass (*12-24*, §0.1, §7.1). G1 needs about 2.1 GB of memory. For G2 the check of the 35 files is left out, because they are not public |
| Rebuild the RL-qualification ledger (D31) | the same byte for byte (*12-24*, §7.2; tried in a clone of the branch that brought the four plan files it needs, `31e0c94c`). In a clone of an older `main` without them one entry differs, without a warning |

**What a reader cannot do:** run any robot simulation, or complete the input check of G2, without the 35 files. They can be
rebuilt in principle. That has never been shown.

- Environment: MuJoCo 4.0.1, Python 3.12.3, NumPy 2.5.4, SciPy 1.18.1, WSL Ubuntu 24.04
  (`docs/writeup/G1_G2_DRAFT.md:460-464`). Reader's guide: `docs/REPRODUCE.md` §0; tools and limits §4; known gaps §8.
- Generated inputs not in git, and how the runners treat committed results: `docs/writeup/G1_G2_DRAFT.md:466-494`.
- Scored commands, G1 frozen at `2708ba4` and G2 at `5aab69d`: `docs/writeup/G1_G2_DRAFT.md:496-500`.
- Not tested: a second machine (decisions G7-5, G7-9, `docs/G7_PLAN_DRAFT.md:149-157`).
- Some evidence in this report is only on public development branches: the PR2 carry-slip re-measurement
  (`g4-carry-path-fix`), the pre-stated PR3 readings and the crash exception (`g4-post-pr3-plan`), the straight-cube test and its correction (4.4.11), aiming and the first gap measurement (`g4-repair-design`), the second gap check (`g4-plan-gap-check`), the reading of the drop check (`g4-drop-check-plan`), and all of G5 and G6.
- **PLACEHOLDER:** one verifier per later scored gate (G5, G6; decision G7-4), and the `verify_g4.py` run on the scored G4
  folder once it exists.

## 9. Licences and naming
> **PLACEHOLDER.** From `docs/THIRD_PARTY_LICENSES.md` and `docs/RELEASE_READINESS_2026-12-18.md` §1 (inventory and
> history audit) once the open release decisions are taken (`docs/G7_PLAN_DRAFT.md:49`, `:157-159`). "Rubik's Cube"
> is a trademark; the README disclaimer applies.
> Re-verified audit with gaps L1-L9 and proposed `NOTICE`/README text: `docs/G7_LICENCE_AUDIT.md` (2026-12-19).

## 10. Related work and claim audit

> **Sources and limits.** Every source below is recorded in one of three notes, and no other source is used:
> - `docs/research/PAPER_NOVELTY_SEARCH_2026-12-18.md` (IDs `S…`; accessed 2026-12-18);
> - `docs/research/G4_BIMANUAL_REGRASP_LITERATURE_2026-11-28.md` (IDs `G4-…`; accessed 2026-11-28);
> - `docs/research/G5_CUBE_STATE_VISION_LITERATURE_2026-11-28.md` (rows `G5#…`; accessed 2026-11-28).
>
> The level each note records is shown as FULL, ABS (abstract only) or META (bibliographic only). A statement
> about a source is `FACT` only at that level. **Nothing was re-read for this section.** None of the searches
> queried Google Scholar or IEEE Xplore, and none was systematic (novelty search §"Scope limits"). Every "not found"
> below is therefore an `INFERENCE` from those searches, not proof of absence.

### 10.1 Related work

**Simulated, contact-driven cubes.** Contact-driven simulated cubes are not new.
- OpenAI's MuJoCo cube has 26 convex cubelets, with each centre on a hinge, and relies "on the cubelet shapes,
  contact forces and friction" (S1, FULL). Its environments are public in robogym (S2, FULL).
- The MuJoCo MPC `rubik` task deletes the face motors so that a simulated Shadow Hand turns faces by contact. Its
  cost uses face joint angles, and its scrambles are written into `qpos` (S14, FULL).
- On 2026-11-30 the 3×3×3 model shipped with MuJoCo gained calibrated inertia, 1,054 contact pairs including detent
  pairs, and stated torques of ~0.17 N·m breakaway and ~0.10 N·m kinetic. It keeps centre hinges and six face motors,
  and the source of its calibration is not stated (S13, FULL; the earlier model is S12/G4-22).
- Amiet et al. model a giant cube with two passive revolute joints and measured friction, and train a quadruped to
  turn it (S5, FULL).
- A concurrent MuJoCo 2×2×2 holds all cubies on ball joints and lets contact restrict their motion (S11, FULL, README).
- Lin et al. learn two-handed lid twisting on a revolute joint with an artificial brake (S24, FULL).

**Robot cube manipulation with parallel grippers and two arms.**
- Yang, Lancaster and Smith's PR2 is the closest system and uses the same grasp split as this project: one
  parallel-jaw gripper holds two layers while the other turns the third (G4-01, G4-02, FULL).
  - On hardware it solved 8/10 scrambles with pre-touch sensing and 0/10 without.
  - All of its failures occurred at a regrasp (G4-02, FULL).
  - The authors later proposed the cube as a benchmark (G4-03, FULL).
- The Warsaw IRp-6 pair used position-force control while the kinematic chain was closed (G4-04, FULL).
- Fan and Yuan run a single Franka arm in CoppeliaSim and on hardware, with LLM-generated per-move scripts. They
  report 79 % end-to-end success, and their paper does not describe the cube's simulated physics (S7, FULL).
- Dexterous-hand solvers are a different embodiment: OpenAI on hardware (S1), Li et al. in simulation (G4-20, FULL; S3) and
  FINGR on hardware (S6, FULL).

**Regrasp and handover.**
- Dual-arm regrasp planners search graphs of collision-free grasps and check the two grippers against each other at
  the handover pose. They are kinematic and do not model contact during the handoff (G4-10, G4-12, FULL).
- Costanzo et al. control the force transfer of a parallel-gripper handover under torsional load, with slip-triggered
  regrasp. This is one demonstration with no success rate (G4-16, FULL).
- Nagahama et al. reduce object pose uncertainty by bimanual regrasps between flat pads (G4-18, FULL).

**Camera-derived cube state** (for G5).
- Classical pipelines normalise colour, average each facelet and classify it. Cube legality constraints are the main
  defence against errors (G5#3, G5#4, full text; G5#10, code).
- OpenAI tracked pose and face angles but not sticker colours. Its full-scramble success fell from 20 % to 0 % when
  face angles came from vision instead of an instrumented cube (G5#1, full text).
- Amiet et al. read full colour state from partial RGB-D views, of a cube at rest (G5#2, full text).

**Simulation credibility and evaluation practice.**
- Simulators favour plausibility over accuracy, and validating them is a stated open problem (S25, FULL). Contact
  relaxations can widen the reality gap (S27, ABS), and validation against real data is partial (S26, ABS).
- Contact artefacts can fail simulated benchmarks silently and be found by per-step auditing (S28, ABS).
- Recommended practice in robot learning includes defining success criteria in advance, blind comparison and
  statistical reporting (S34, FULL; S35, ABS).
- Pre-registration has been piloted in machine learning (S36, META). One review found it in 3.38 % of 296
  child-robot interaction papers (S37, FULL).
- LLM reviewers have low recall on real errors (S45, ABS), and a code-reading reviewer reports higher agreement with
  humans (S43, ABS).
- Method references for G3: residual RL (S47, S48, ABS), asymmetric actor-critic (S49, ABS) and SAC (S50, META).

### 10.2 Claim audit (`INFERENCE` from the sources above; `PROPOSAL` for wording)

| Gate | Claim this report may make | Closest prior work | Status |
|---|---|---|---|
| G1 | A contact-driven cube model whose regime of validity was set by a pre-registered battery, including the configurations where it fails; detents come from a modelled passive magnet force law | S1, S2, S13, S14, S5, S11 | **Survives, narrowed.** Do not claim a contact-driven simulated cube is new. The distinguishing points are the validation evidence and the magnet detents (S13 uses contact cams; S1 and S11 have no detents). **Correction needed:** the novelty search's sharpest proposed distinction, that no hinge defines a layer axis (§1.3), does not hold for the code. `src/rubiknetic/cube_physics/m1_model.py:189` puts each centre cubie on a hinge about its face normal, as OpenAI does (S1). §2.1 above, first copied from `docs/writeup/G1_G2_DRAFT.md:124` ("each on a ball joint"), is corrected with the code citation (2026-12-19); the writeup's correction and a list of the other places that say so are in `docs/POST_PR2_DOC_FIXES.md` §1 (to apply after PR2). |
| G2 | In simulation, two parallel-jaw arms turn a layer of a fully contact-driven cube, with controllers that never read cube state, and with a pre-registered reliability bound | G4-01 to G4-03 (hardware, same grasp split); S14 (simulation, contact, but the cost reads face angles); S7 (simulation, one arm) | **Survives, narrowed** to simulation and to the reliability evidence. Use the wording proposed in novelty search §1.2 claim 2. Do not write "first two-arm cube turn" or "first contact-driven robot turn in simulation". |
| G3 | A narrow, task-specific negative result: residual SAC did not beat the classical controller | S47, S48 (S48 reports improvement in MuJoCo tasks) | **Survives as a narrow negative.** Cite the methods. |
| G4 | (pending the scored run; any pass statement carries the scope phrase of P-303, given in 2.3, and the two limits of the maker that are not kept) Multi-move tours with handoffs between two parallel grippers on a contact-driven cube | G4-01 to G4-03 (hardware); G4-10, G4-12 (kinematic planners); S15 (bimanual humanoid cube in Isaac Lab, student page, mechanics not described) | **Open.** The G4 note (§1 item 7) found no simulation of contact-driven turns plus parallel-gripper handoffs (2026-11-28). The later novelty search adds S15 and S7, neither with a contact-driven cube and parallel jaws. Re-search before any G4 claim. |
| G5 | (pending) State from fixed cameras with grippers occluding the cube during manipulation | G5#1, G5#2, G5#3 | **Open.** G5 note §1: no published system covers that combination. Each source covers part of it. |
| G6 | (pending) Integrated solves | S1, G4-02, S5 (hardware); S7 (simulation and hardware, 79 %) | **Open.** Simulated full solves exist (S7), so any G6 claim must rest on the contact-driven cube, the parallel-jaw embodiment and pre-registered numbers. |

Before publication, still to do:
- the novelty search's text changes (its §1.4);
- a re-run of its queries (§5 of that note) after G4-G6;
- a full re-read of every ABS/META source that is cited for content.

---

## 11. What would change the conclusions (`INFERENCE` unless cited; stated 2026-12-22, before any PR3 result)

*Added 2026-12-24:* the text below is kept as it was written before PR3's result. Since then: 10 of 10 tours, PASS only under exception V8 (4.4.9).
The user accepted it on these terms (P-223). G4 is still not passed. **Item 1:** the pass is there, and item 1's "would let G4 proceed" waits for the owner's choice (4.4.11). **Item 2:** no failure event, so F6 says nothing about the causes at c1;
P4 is falsified, which weakens cause 5, and P7 is falsified, which withdraws the T10 line; P1 and P2 held; P3 was not tested. **Item 3:** the replays named there have not run. The straight-cube test did what C5 asked, on five turns: the crooked cube is one cause of the twist in one-layer half turns, by about a quarter over all of them, with a wide spread (P-233, P-238).
It says nothing about the two-layer turns that failed in PR2.

*Added 2026-12-26:* **item 1** still waits: aiming goes on, and the final test with the present program is not being prepared now (P-257). **Item 3:** aiming ended not decided on 13 seen half turns (P-256), so no conclusion changes. What could change one is step 3 on ten new tours (P-260): a clear "does not help" would speak for dropping aiming, a clear "less twist" only for asking the owner about a new practice round and a changed claim.

*Added 2026-12-27:* **item 3:** step 3 came out as "less twist in new tours"; 9 of 10 whole tours would have passed G4's own rules (P-271). The word was reached by a narrow margin, and the size of the gain is uncertain (P-275). It changes no conclusion about G4, which is still not passed; it leaves the owner's question open (4.4.10).

*Added 2027-01-01:* **item 1** is overtaken: a fourth round was flown after the user had changed "no fourth round" (P-277), it passed without an exception, and G4 is frozen (P-312). **Item 5** is what counts now: only the scored run can change "G4 not passed". **New:** a failed practice tour with a planned fault would keep the scored run from starting (P-300). A turn above 2.0°, a drift above 1.0° or one false stop in one of 20 clean tours would be enough for NOT PASSED (4.4.16, 4.4.17).

Current conclusions in short: G1 and G2 passed (simulation only); G3 is a neutral comparison; G4 is not passed, with
two failed pre-freeze pilots and no established cause; G5-G7 are development only. Each item below names evidence that
would change one of these, and in which direction.

1. **PR3's result.** A PASS (10 of 10, run state COMPLETE, D8 not failing, kill-and-resume check not failing except the two
   items waived after the crash; P-212 (2), 4.4.9.1) would let
   G4 proceed to the freeze and scored run for c1 receives only; it would not by itself be a G4 pass. A FAIL or
   INCOMPLETE ends the pre-freeze rounds (no fourth round, P-209, P-210 (2)); G4 then returns to the user as a scope
   decision, with D10, PR2 and PR3 kept as negative results. Evidence that the crash came from the simulation itself would
   end the exception, and PR3 could then not pass.
2. **How PR3 failures read under D58** (4.4.8). F6 EXPLAINED_BY_PR2_MECHANISMS keeps the PR2 picture (cause 1, cause
   5, and the A2 offset tail) for c1. NONE, DRIFT_WITHOUT_CORE, A2_WIDE_BASELINE or OUTSIDE_PR2_MECHANISMS would show
   a failure class the PR2 RCA does not explain at c1. P3 FALSIFIED weakens cause 1 as the general driver; P4
   FALSIFIED weakens cause 5; P7 FALSIFIED withdraws the post-hoc T10 line; P1 or P2 FALSIFIED says c1-only did not
   remove the closure problem.
3. **The replays** (Q1, Q1c, Q2, Q2c, X4-X7, C5b; not run). Q2 "twist" would refute the straddle mechanism; X4
   (core squared in A's grip) would separate cause 1 from cause 5 on s28151 t18; C5b tests whether squaring before
   +x half turns removes the s28157 t8 excess. Any of these could move the cause ranking of 4.4.4.
4. **Process breaches that would void or weaken a result.** Any change under the frozen controller paths voids PR3 as
   the pilot of record (P-210 (2)). Excluding, re-classifying or re-judging a PR3 or scored tour by subset after its
   record exists is forbidden (P-211 (d)); if it happened, the result would be post hoc. Evidence that a PR3 record
   existed before `b5c5f14` (2026-12-22T09:19:30Z) would remove the D58 readings' pre-stated status.
5. **The scored run** (only after a PR3 pass and the freeze). Only a scored, frozen, pre-registered run can change
   "G4 not passed"; a scored NOT PASSED would be the G4 result, kept as a negative result (4.4.1).
6. **Independent re-judging.** A disagreement between `tools/verify_g4.py` and `criteria.py` on the PR3 or scored
   records would put the verdict in question until resolved (they agreed on 6 of 6 D10 and 10 of 10 PR2 tours).
7. **Reproduction.** A clean-machine or second-host reproduction that differs (decisions G7-5, G7-9 open) would limit
   every reproducibility statement in section 8; until the P-213 artifact bundle exists, a fresh public clone reads
   the PR2 run-level verdict as INVALID while the per-tour 7/10 reproduces.
8. **Review.** No human expert has reviewed the pre-registrations, code or write-ups (section 3); a human review
   finding an error in a criterion, a limit or the cube model would reopen the gate it affects.
9. **Physics credibility.** A defect of the kind found in G2 (section 6.1), or real-hardware data contradicting the
   modelled contact, friction or magnet assumptions (6.5), would narrow or withdraw the G1/G2 conclusions; nothing
   here claims sim-to-real transfer.

---

## Appendix A. Pending items (what each placeholder waits for)

| Section | Waits for |
|---|---|
| 4.4.4 (replays) | the replays of P-208 and P-209; the straight-cube test has taken the place of C5 (P-233, P-238; 4.4.11) |
| 1, 4.4.18 (nine places `⟦G4 SCORED 2⟧` to `⟦G4 SCORED 10⟧`), 2.3, 3, 7 (G4) | the practice tours with planned faults, the scored run, the G4 report and sign-off |
| 2.4, 4.5 | G5 pre-registration, scored run, report |
| 4.6, 7 (G6) | a G4 pass and freeze, then the G6 pre-registration in force, scored solves, report (P-215) |
| 4.7, 8 (verifiers), 9 | the verify_g4 run on the scored G4 folder; verifiers for G5 and G6; decisions G7-4, G7-5, G7-9; the release decisions D1-D9 and the P-213 artifact release (licence audit: `docs/G7_LICENCE_AUDIT.md`) |
| 5 (A8-A14) | G5/G6-era runs or G4 scored data; decisions G7-1, G7-2 |
| 10.2 (G4-G6 rows) | G4-G6 results and a re-run of the novelty-search queries |

### A.1 The 23 PR3 placeholders: all closed (2026-12-24)

10 were filled on 2026-12-24 before the files were committed, 10 after the acceptance (P-223) from the committed files, the rows P-221 to P-227, the step `derive` and the D58 readings; 3 went with the deleted texts for FAIL and UNDECIDABLE. The report name is **`pr3_pilot_final_v8`**; the
older name `pr3_pilot_final` is not used. The place for the independent look at the margins (4.4.9) was filled from `g4-pr3-independent-look` (`1e0ed04a`).

Not done here: no edit to the cited write-ups, `docs/VALIDATION_PLAN.md`, `docs/DECISION_LOG.md` or the
specification; no simulation. The 2026-12-22 revision's numbers are checked in appendix B; text kept from 2026-12-19/20
was not re-checked.

## Appendix B. Numbers in the 2026-12-22 revision and their sources (checked 2026-12-22)

Checked by `experiments/G7_techreport_checks/verify_techreport_2026-12-22.py` (plain Python 3.12.3, standard library
only; no MuJoCo, no simulation; one process in WSL), full output in
`experiments/G7_techreport_checks/verify_out_2026-12-22.md`: **51 checks, 0 mismatches**. "Recomputed" means derived
from committed records or tables; "text" means the number was found in the cited committed text. Records: the PR2
JSON records `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s281{51..60}.json` (committed `c1a0584`); D36 =
`experiments/D36_pilot_report/results/pr2_pilot_final.{json,md}`; T10 tables =
`experiments/D51_pr2_rca_t10/tables/`; DL = `docs/DECISION_LOG.md`; d58 = `b5c5f14`.

| Id | Number(s) in this report | Source | How checked |
|---|---|---|---|
| B1 | 10 records, seeds 28151-28160 | records | recomputed |
| B2 | 7 of 10 tours passed | records (no failed turn, no safe stop, final state matches) = D36 per-tour pass; D36 `blocks` G4-1 pass 7 of 10 | recomputed |
| B3 | c1 5 of 5, straddle 2 of 5 | records (`hold`) | recomputed |
| B4-B5 | s28151 t18 drift 1.391°, core rotation 2.195° | `s28151.json` `turn_logs.t18.move` | recomputed |
| B6 | s28153 t2 core rotation 2.155° | `s28153.json` `turn_logs.t2.move` | recomputed |
| B7 | s28157 t8 core rotation 2.263° | `s28157.json` `turn_logs.t8.move` | recomputed |
| B8 | s28153 SAFE_STOP "A2/I1 failed" at k7, state KNOWN; 11 of 30 ops; A2 56.255 / 56.222 mm | `s28153.json` `safe_stop`, `ops`, `handoff_logs.7` | recomputed |
| B9 | 56 turns | records; D36 `n_turns` | recomputed |
| B10 | 3 turns over 2.0°, all straddle | records | recomputed |
| B11 | largest c1 core rotation 1.563° (s28160 t8) | records | recomputed |
| B12 | D8 PASS, 148 judged handoffs, max 0.343 mm / 0.596° | D36 `.json` | text (report JSON) |
| B13 | run state COMPLETE, 10/10 ledgered, 2 starts, `PILOT_DONE` 2026-12-20T06:18:48Z | D36 `.json` | text (report JSON) |
| B14 | 1/255 (D36, without t0); 1/265 with t0 | D36 `.json` h_round2 `all` 255 attempted, 1 failed; records: completed + stopped op + t0 = 265; DL P-212 (7) | recomputed and text |
| B15 | 4/265 = 1.51 %; c1 0/141, straddle 4/124 | records (3 failing turns + 1 safe stop) | recomputed |
| B16 | D36 `.md` SHA-256 `b3ee138d…34ef` | D36 `.md` | recomputed |
| B17 | s28157 t8 a_par 1.037°, cos 0.968 | T10 tables `turn_pose.csv` (`resA_TA_*`), `turns.csv` (`axisA_TA_TURN`) | recomputed |
| B18 | s28151 t18 a_par 1.113° (D58), cos 0.706 | as B17: tables give 1.114°; D58's own residual gives 1.113°; agree within 0.001° | recomputed |
| B19 | s28153 t2 a_par 1.223°, cos 0.867 | as B17 | recomputed |
| B20-B21 | Fisher exact p one-sided 0.083, two-sided 0.167 | hypergeometric on 0/5 vs 3/5 failing tours; DL P-211 (c) | recomputed |
| B22-B23 | P(PR3 10/10) ≈ 0.33-0.38; P(10/10 and 30/30) ≈ 0.11-0.13 | upper ends recomputed (Beta(6,1): 6/16 = 0.375, 6/46 = 0.130); ranges are DL P-211 (c) text | recomputed (upper ends) and text |
| B24 | 0/10: one-sided 95 % upper bound 25.9 % | 1 - 0.05^(1/10) | recomputed |
| B25 | s28153 k7 56.255 mm, misB_z 3.398° | T10 tables `receive_pose_decomp.csv` (`resB_H1_z`); d58 §5 | recomputed |
| B26 | D58 calibration values, set reading | d58 §5 | text |
| B27 | D58 lines: a_par ≥ 1.0°, cos ≥ 0.5 (not 0.8), perp ≥ 1.0°, 1.5°, 50 mm, 2.5°, 55.90 mm, 0.3°, [0.5, 0.95], ≥ 0.5, slope < -1.0, intercept < -0.2°; 09:16Z check | d58 §0-§4 | text |
| B28 | D58 committed 2026-12-22T09:19:30Z (04:19:30-05:00), the file's adding commit; 24 tests | `git show -s b5c5f14`, `git log -- PR3_PRESTATED_READINGS.md`; test file (21 functions, one with 4 parametrized cases) | recomputed |
| B29 | runbook "G-9 closed b5c5f14 at 09:19:30Z" | `7ad1507` | text |
| B30-B38 | P-207..P-216 values quoted (28163-28172, 528163-528172, 14 mm, 10 of 10, 2 to 3 rounds, 41-entry list, sub-blocks 33000-33019 / 33500-33509, 33000/33001, n = 2, 28173-28199, 28151-28199, 35/34/1 files, L_s = 10, N = 3, 4.53 %, 52000-52999, 700000, 5 redraws, 5 %, 9 CPU-h / 60 machine-h, 0/141, 4/124, 1/255, 1.037) | DL rows, lines 286-295 | text |
| B39-B40 | 3 × 4/265 = 4.53 %; 34 + 1 = 35 | arithmetic | recomputed |
| B41 | G6 seed block 52000-52999, offset 700000 | `G6_RECOMMENDATIONS_2026-12-22.md` at `5275f9b` | text |
| B42 | P-207..P-216 at `docs/DECISION_LOG.md:286-295` | DL | recomputed (line numbers) |
| B43 | T10 line dy = -0.55° - 1.53·y0, r = -0.96, 9 turns; addendum lines 14, 43, 68, 77 | T10 tables (+x half turns, PR2 + D10, t0 excluded; OLS) and addendum | recomputed |
| B44-B46 | `README.md:207`, `:216-222`, `:224-225`; `docs/G7_PLAN_DRAFT.md:149-157`; `experiments/D51_pr2_rca/README.md:23-49` | those files on this branch | recomputed (line numbers) |
| B47 | PR3 plan gate 10 of 10 (0 failing); 33 E_z A-to-B releases of 82 | `pilot_r3/plan_check.json` (`612fa6c`) | recomputed (committed JSON) |
| B48 | PR3 trial list: 10 tours s28163-s28172, c1, PR3, unscored, draws 528163-528172 | `pilot_r3/trials.json` (`612fa6c`) | recomputed |
| B49 | compiler commit `12eb1ab` | `pilot_r3/compiler_commit.txt` | text |
| B50-B51 | P-217 (`SC1_01`, `SC1_02`, nothing applied now); P-218 (`612fa6c`, 10/10 at `12eb1ab`, 33 E_z, contention, `min_free_mem_gb` 2.0); rows at `docs/DECISION_LOG.md:296-297` | DL | text |
| – | 29 cited commits exist (`b2aaa95`, `49cac47`, `612fa6c`, `589f52c`, `12eb1ab`, `4516bd3`, `c1a0584`, `b5c5f14`, `7ad1507`, `3aedaf7`, `14eef7a`, `5d1ad16`, `b1f8d20`, `d802c64`, `5275f9b`, `4beb9ef`, `310604b`, `879329a`, `3f7b8ff`, `dcdc86e`, `89799a9`, `242c6f9`, `66ea534`, `4b0270a`, `d028661`, `7ab9143`, `0f71be6`, `9ebb7fb`, `baeb035`) | `git cat-file -t` (Windows git) | checked |
| – | PR3 launch 2026-12-22T17:16:02Z at `49cac47` | `pilot_r3/logs/HEAD_at_launch.txt` | checked 2026-12-24 (appendix C) |

**Added on 2026-12-23** (`FACT`: read by hand from the committed files named in the text; not covered by the checker): the
earlier G1 mechanisms (`docs/DECISION_LOG.md`, G1 gate row, P-37, P-51); the crash facts, times and memory figures (4.4.9.1,
branch `g4-post-pr3-plan` `8a616fc`); the G5 figures (4.5, 6.6; `6847a83`); the G6 figures (4.6; `4dbce03`); the clone results
(section 8; branch `g7-stranger-test` `d97d76f`). The checker was run again after this revision: exit 0, 51 checks, 0
mismatches. It re-checks the numbers of 2026-12-22 against their sources; it does not read the new text.

Disclosed about the checker (`FACT`): the first run gave 5 mismatches, all in the checker, none in the report. The
operation exposure first omitted the stopped operation of s28153 (264 instead of D36's attempted count + t0 = 265),
one text needle was misquoted, the test count ignored parametrized cases, and a line check used a phrase's first
occurrence. After these fixes: 0 mismatches. No number in the report was changed to fit the checker.

## Appendix C. PR3 numbers (2026-12-24)

Checked by `experiments/G7_techreport_checks/verify_pr3_numbers_2026-12-24.py` (standard library only; no simulation; reads the PR3 files, writes nothing).
It computes each number from its source, looks for the exact words in this report, and lists every number of section 4.4.9 that no check covers. Output with
the SHA-256 of each source file: `experiments/G7_techreport_checks/verify_pr3_out_2026-12-24.md`. Not covered: the texts of 4.4.9.1, which were read by hand on 2026-12-23.
Run again on 2026-12-24 after the acceptance, against the files as committed on `main` (`4b5c2d7d`, `b5c4bc9d`) and the readings (`4c450fbf`): 108 checks, 0 mismatches, no number of 4.4.9 uncovered. Run again on 2026-12-26 with the same result, and on 2026-12-27 with one check more, for the new sentence on aiming: 109 checks, 0 mismatches.
The figures on false stops were calculated a second time by `recompute_false_stop_2026-12-24.py` in the same folder (needs numpy; output beside it).
The core rotations by round and hold were counted again by `recount_core_rotation_2026-12-24.py` (same folder, needs numpy, output beside it).
The joint angles and speeds of 6.5 were counted again by `recount_joint_ranges_2026-12-24.py` (same folder, output beside it).

## Appendix D. Additions of 2026-12-24, night: sources

Read by hand from the decision log on `main` (`4c40fd53`) and the files named in the text. *Added 2026-12-26: the main numbers are now checked by the program of appendix E.* On 2026-12-24 the checkers of appendices B and C were not run again. Rows used: P-219, P-224 to P-228, P-229 to P-242.

| Where | Rows | Files compared with the rows |
|---|---|---|
| 4.4.11 | P-219, P-227, P-230, P-231, P-233, P-234, P-238 | the reading (its SHA-256 begins `13db79225818cd01`, as P-233 says); the page on the source of the crooked cube; the reviews `09e8559f` and `e043fcd7` |
| 4.4.1, 6.5 | P-239 | `CLEARANCE_REMEASURE.md` |
| 4.5, 6.6 | P-232, P-235 to P-237, P-240, P-241 | `STEP19_RESULTS.md`, `STEP20_R1_RESULTS.md`, `STEP21_BLIND_RESULTS.md`, the review `1785849a` |
| 4.6 | P-229 | `V31_CODE_STATUS.md`, `G6_READY_LIST_2026-12-24.md` |

## Appendix E. Numbers of rows P-229 to P-275 (2026-12-27)

Checked by `experiments/G7_techreport_checks/verify_rows_p229_p275_2026-12-27.py` (standard library only; no simulation). It reads the committed files with `git show` at the commits named below, works the values out again where the file allows it, looks for the exact words in this report, and lists every number of 4.4.12 and of the new parts of 6.6 that no check covers. It also checks the same results in the `README.md`.
Output: `verify_rows_p229_p275_out_2026-12-27.md` in the same folder. Rows used: P-229 to P-275.

| Where | Rows | Files read by the program |
|---|---|---|
| 4.4.12 | P-243, P-245, P-246, P-251, P-255 to P-257, P-260, P-264, P-266, P-270 to P-272, P-275 | the three reports of aiming (`961eccde`, `8aed2970`, `5d75ae6a`) and the reading of the drop check (`7507c2e5`); G, its parts, the counts and the chance test of step 3 are worked out again from the 13 and the 27 pairs, and the range of its G by drawing whole tours again. **The 95 % ranges and the slope are read, not worked out again** |
| 6.6, 4.5 | P-244, P-247, P-249, P-252, P-254, P-259, P-273, P-275 | the counted rigs (`558de7fa`; counts worked out again), the two results of R5 (`0bfb8831`, `6fe90fc1`), the rehearsal (`c01e557a`) and the result of R6 (`de4a6f44`) |
| 4.6 | P-248, P-250, P-258, P-263 | the four result files of the compiler (`3407818f`, `045bb04b`, `3cda99c4`) |
| 6.5, 4.4.1 | P-239, P-261, P-265 to P-267, P-274, P-275 | the tables of gaps (`96820eb2`, `49c9146c`); the second reader's numbers from the log, the scope of the second method from the reading (`dda3ecba`) |
| 8 (rows *12-24*) | none | `docs/REPRODUCE.md` (`529a798d`), read only |
| 4.4.11, 6.6 (R1, R1b) | P-233, P-238, P-237, P-240 to P-242 | the decision log |

Not checked by it: whether the measuring programs are right, and the wording of what a result does not show.

## Appendix F. Numbers of rows P-276 to P-314 (2027-01-01)

Checked by `experiments/G7_techreport_checks/verify_rows_p276_p312_2027-01-01.py` (standard library only; no simulation; writes nothing). It reads the committed files of the checkout and a few older ones with `git show`, works the values out again where the file allows it, looks for the exact words in this report, and lists every number of 4.4.13 to 4.4.18 that no check covers.
Output: `verify_rows_p276_p312_out_2027-01-01.md` in the same folder.

| Where | Rows | Files read by the program |
|---|---|---|
| 4.4.13 | P-277, P-281, P-284 to P-289 | the ten records of PR4, its trial list, its report and its table of turns; the records of D10, PR2 and PR3 (largest drift); the proof run; `criteria.py` (limits) |
| 4.4.14 | P-294 to P-296 | the scorer's result of D45 (`score_options.json`) and its result page |
| 4.4.15 | P-307, P-310, P-312 | the scored list, the 30 compiled plans, the gap results of the scored plans and of round 4; the records of the four rounds (longest tour) |
| 4.4.16 | P-300, P-303, P-311, P-312 | the pre-registration, `run.py` (number of frozen paths, starts, hours), `post_pilot_check.py` (files that move the robot) and `git diff` against round 4 |
| 4.4.17 | P-271, P-272, P-275, P-283, P-285, P-303, P-312 | the report of aiming, step 3 (`5d75ae6a`); the speed study (`515c8236`) and the risk page (`7af21f45`) of 2026-12-24; the plans |
| 4.4.16 (checks after the freeze) | P-313 | the decision log |
| 4.4.13, 4.4.16, 4.4.17 (drift, start) | P-314 | the results of D73 (`c5a6530c`): `drift.json`, `margins.json` |
| 4.5, 4.6 | P-301, P-308, P-309 | the decision log |

Not checked by it: whether the measuring programs are right; the 0.2° of the aiming table's weakness, the 34 to 97 % range and the sentence on the laptop's sleep are read from their pages, not worked out again.
