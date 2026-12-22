# Second independent review: G5 draft v2, recommendations v2 and the response

Date: 2026-12-22 (UTC). Reviewed head: `d5b936b8` (draft `a61a8ac9`, plus the source commit written into the rows). The
reviewer is the AI assistant that wrote `REVIEW_G5_DRAFT_V1.md`, so this review is independent of the draft but not of the
first findings. Nothing was rendered, simulated or compiled, and MuJoCo was not imported.

Files: **v2** = `PHASE_5_G5_PREREGISTRATION_DRAFT_v2.md`; **REC2** = `G5_RECOMMENDATIONS_2026-12-22_v2.md`; **RESP** =
`RESPONSE_REVIEW_G5_DRAFT_V1.md`; **D54** = `experiments/D54_g5_s3_motion/README.md` on `g5-s3-motion`. "v2:12" means line 12.
New findings are numbered N1 to N14.

The coordinator's three assumed user answers are called **(a)** hours accepted in principle, with a fresh estimate before
S7; **(b)** if slip detection fails, G5 stays open and the claim is not narrowed; **(c)** gate item 4 needs a planner that
uses the camera reading.

## Verdict: ACCEPT WITH CHANGES

v2 repairs the design. Passed in full, it would come close to the gate text, which v1 did not. It is not ready to
freeze: the offline planning test cannot work as written (N1), the alias limit does not protect a tour (N2), the pose limit
does not follow from its stated need (N3), a slip can be cleared before it is confirmed (N4), and three rows disagree with
answers (a), (b) and (c). Seven rows can be recorded as written, eleven with changes, none is refused.

## 1. The 18 findings of the first review

| # | Status | Reason |
|---|---|---|
| 1 S8b held-out, always stopping | **Only if development succeeds** (W-6) | H8 and the dummy test close the always-stop hole. Still open: no held-out cube pose in S8b (N5) and the rule for faults never injected (N6) |
| 2 Slip | **Only if development succeeds** (W-3, W-4) | The test is defined, but see N4 |
| 3 Planner | **Only if development succeeds** (W-6, W-11) | The tour design answers the finding. The offline test does not work as written (N1) |
| 4 Calibration | **Only if development succeeds** (W-2) | No fallback is left. But S2 runs before S1 (N7) |
| 5 Pose | **Only if development succeeds** (W-3) | Measured now; limit wrongly derived (N3) |
| 6 Fault line | **Open** | A rate by state is right, but it is taken over the wrong states (N2) |
| 7 Held-out groups | **Only if development succeeds** (W-9) | Four groups, each with its own minimum |
| 8 Colour interface | **Closed in the design** | Static test still to be written |
| 9 Declared start | **Only if development succeeds** (W-7) | D54 still uses it |
| 10 H3 in S8a | **Closed in the design** | Needs the arithmetic fix of N8 |
| 11 View-2 exposure | **Only if development succeeds** (W-5) | Disclosed; the metered run is required before S2 |
| 12 D54 exception | **Closed in the design** | |
| 13 Noise streams | **Closed in the design** | |
| 14 Runtime rule and settings | **Closed in the design** | |
| 15 Dropped criteria | **Closed in the design** | |
| 16 s28158 | **Closed in the design** | |
| 17 Source pointers | **Closed in the design** | |
| 18 Counting the 300 | **Closed for S2 and S8a** | Row G5-3 makes it impossible for S8b (N9) |

RESP says it accepts all 18 and that "designed" does not mean "exists". That is accurate, except for finding 6 and for the
points N1 to N9.

## 2. Would a full pass of v2 establish the gate text?

| Gate item | Answer |
|---|---|
| 1. Calibration, image reproduction | **Yes**, if the target's position in the gripper is fitted, not given (N10) |
| 2. Colour and pose estimate, UNKNOWN | **Yes** |
| 3. Reconstruction, independent legality check | **Yes** |
| 4. No simulator truth to the planner | **Yes** in S8b; the offline part needs N1 |
| 5. Missed rotation, slip, pose ambiguity | **Yes**, with N4 fixed |
| Classification under held-out camera, lighting, pose | **Yes, modestly:** up to 23 of 60 states per group may be UNKNOWN |
| Stop behaviour under held-out camera, lighting | **Yes, on small numbers:** each fault runs once per setting |
| Stop behaviour under held-out pose | **No.** S8b stays within ±1 mm and ±1° (v2:282-283). The turned and slipped states of S8a are built on main states only (v2:261-262) (N5) |

**Can a poor system still pass?**

- **One that stops too often:** hardly, but the bar is low. At a true completion rate of 0.50 / 0.62 / 0.70 / 0.80 the chance
  of passing H8 is 0.02 / 0.11 / 0.25 / 0.56.
- **One that answers UNKNOWN too often:** not a constant UNKNOWN. A reader with 30 % UNKNOWN in every held-out group passes H1x
  with probability 0.77, with 40 % UNKNOWN 0.04. Fault tours do not catch this, because a stop with UNKNOWN counts as caught.
  Reports must separate "fault named" from "stopped with UNKNOWN".
- **One that uses the declared start state:** no, if W-7 and the wrong-start test exist. The hidden turns make the declared
  state wrong in every tour.

## 3. The new limits, recomputed

| Limit | Arithmetic | From a need or from results? | Probability of passing at development performance |
|---|---|---|---|
| ≥ 10 of 12 clean tours | One-sided lower bound 0.562; 9 of 12 gives 0.473. Correct | From a stated need, "more often than not". The need is a weak convention, not a requirement of the task | **Unknown:** no camera tour exists. 0.98 / 0.89 / 0.56 at a true rate of 0.95 / 0.90 / 0.80. G4's five c1 tours passed 5/5, lower bound 0.55, without cameras |
| Pose ≤ 0.7 mm and ≤ 1.0° | 156 of 165 is correct. 0.7 mm at 40.3 mm is 0.995°. **Derivation wrong** (N3) | From grasp numbers, written after the refinement result was known (disclosed) | **About 0.** The existing refinement is biased by −1.25° and +1.0° about two axes on clean states (`README.md:127-129`), about 1.6° together |
| Alias ≤ 6.2 % of states | 1 in 124.4 images is 0.80 %; with 8 images 6.25 % of states; 17 of 420 has bound 6.01 %, 18 has 6.29 %. Correct | From a stated need, but applied to the wrong states (N2) | **0.37 to 0.40** as written (3 of 66 state readings, or 3/528 per image). Below 1e-6 if applied to offset states |
| ≥ 37 of 60 per group | Lower bound 0.502; 36 gives 0.486. Correct | From the same convention, "more than half" | **Unknown.** At the in-range rate 0.955: 1.00. All four groups at 0.7: 0.77; at 0.6: 0.04 |
| Slip flagged: 114 of 120 | Lower bound 0.904; 113 gives 0.893. Correct | From G4 limits and the grasp band | **Unknown:** no slip has been seen. At a true rate of 0.95 / 0.97: 0.61 / 0.93 |
| False slip flags ≤ 2.8 % on 120 | **Zero allowed:** 0 gives 2.47 %, 1 gives 3.89 %. v2 does not say so | From a need (N8) | Unknown. 0.30 at a true rate of 1 % |
| False contradictions ≤ 2.8 % on ≥ 105 turns | **Zero allowed.** 0 of 105 gives 2.81 %, which misses "2.8 %" (N8) | From a need | Unknown at nominal. 0.35 for 105 turns at a true rate of 1 % |
| Faulted turns: 142 of 150 | Lower bound 0.906; correct if all 150 are usable. With 100 usable, 96 are needed | From the gate's wish for detection; kept from v0 | Unknown: never run under the sensor model |
| Partial rotation, 3 of 3 by camera | 3 of 3 bounds the miss rate only at 63 % | From the gate | Layers ≥ 10° off: flagged in 12 of 15 readings, never KNOWN in 15 of 15 (5 states). At a catch rate of 0.8 / 0.95: 0.51 / 0.86 |
| 0 missed in 24 fault tours | Bound 11.7 %. Correct | From the gate | 0.62 at a miss rate of 2 %, 0.29 at 5 % |

**Alias limit: which unit, and is it looser than my 2 %?** It is **stricter**. 2 % of images, spread evenly, is 14.9 % of states,
or at most 53 of 3,360 images. The new line allows 17 states. In the development data every faulted reading lost one image,
so 17 states are about 17 images (0.5 %). Even if all 8 images of each of the 17 states failed, it would be 4.0 % of images.
**The state is the right unit,** because the eight images of a state share its pose. My "2 % of images" was the worse
proposal. What remains wrong is which states are counted (N2).

## 4. New findings

### High

- **N1. The offline planning test contradicts the planning rule.** S6 takes 60 KNOWN states from S2 (v2:185). Those are 25-turn
  scrambles (v2:248), but more than six turns means stop (v2:174-175). I ran the project solver on 20 such states with a cap of
  six: 0 solved. All 60 would give "no plan", so the test shows nothing or fails. *Fix:* a separate registered cell of at
  least 60 posed states three turns from solved. The same cell closes another gap: S8b reads only such nearly solved cubes,
  while every static stage reads scrambled ones. Large areas of one colour may make a shift by one sticker harder to see
  (`INFERENCE`).
- **N2. The alias line does not protect a tour.** All 3 alias faults are in `pose_jitter` states: 3 of 15 state readings there
  (2 of 5 states), 0 of 51 elsewhere. The line averages over 420 states, of which only 105 have an offset. 17 faults could all
  lie there: 16 % of these states, or about 2.7 lost cameras per tour instead of 1. In a tour the cube always has some offset.
  *Fix:* judge the line on the 105 pose_jitter states and the 60 pose states of S8a (at most 4 of 165; in S2 at most 2
  of 105), and report the rest. At today's rate this fails, so step 16 must work first.
- **N3. The pose limit does not follow from the grasp band.** 0.7 mm uses up the whole margin (2.0 − 1.3). The rotation limit
  then adds another 0.7 mm at the corner: 1.3 + 0.7 + 0.7 = 2.7 mm, outside ±2 mm. P-106 tested axial errors to ±2 mm with
  lateral errors of 0 or 1 mm, and no rotation error. The camera pose is also not used to aim any grasp in v2. *Fix:* one
  combined limit, for example the largest displacement of any point of the grasped layer ≤ 0.7 mm; or keep 0.7 mm and 1.0° and
  call them a chosen accuracy target. "Bias of about 1°" (v2:74, REC2:171) should read "−1.25° and +1.0° about two axes".
- **N4. A slip can be cleared before it is confirmed.** Rule M1 needs a second contradicting view, and a new grasp starts a new
  reference (v2:182, v2:209). If a handoff follows the first slip flag, the next check has nothing to compare with, may read
  as "confirmed", and clears the flag (D54, rule M2). *Fix:* a pending slip flag forbids a handoff or regrasp; it
  is confirmed within the same grasp or ends in SAFE_STOP.
- **N5. Stop behaviour under held-out pose is never tested.** *Fix:* build part of the S8a turned and slip states on the 60
  held-out pose states, with their own reported counts, and say in the claim that S8b did not extend the pose.

### Medium

- **N6. Fault tours without a fault.** v2:284-285 replaces such a tour once. Nothing is said about a second time, or about a tour that
  stopped before the injection. *Fix:* if fewer than three injected tours exist for a fault, S8b is INCOMPLETE; each stop before
  the injection is reported as a false stop. For CF3, "injected" needs an audit rule, because the magnets may complete or
  undo a partial turn.
- **N7. S2 runs before S1.** v2:243 lets S2 start without S1, so S2 uses the simulator's camera definition, while v2:164 forbids it
  only "after S1". The settings would be accepted with a perfect calibration. *Fix:* S1 first, and S2 with its output.
- **N8. "≤ 2.8 %" is rounded.** The exact limit is 2.835 %. With 105 correct turns and no error the bound is 2.813 %, which fails
  "2.8 %". *Fix:* register "0 false contradictions on at least 106 correct turns" and "0 false flags on 120 allowed slips".
  The derivation also conflicts with H8: at 2.8 % per check half of the clean tours finish, and then H8 passes with probability
  0.02.
- **N9. Row G5-3 makes H1 impossible in S8b.** It says "a stage" passes H1 only with ≥ 300 reported states. S8b has 36 tours, and
  v2:241 asks it only for 0 wrong readings. *Fix:* limit the 300 to S2 and S8a.
- **N10. The S1 target.** If its position in the gripper is taken from the model, calibration again contains simulator
  truth. *Fix:* estimate it in the same fit, and say so.
- **N11. The hidden turns and the executor.** Row G5-11 says G5 controllers may never read hidden turns, but the executor must
  execute them. *Fix:* the ban covers the camera software, monitor, solver and planner; the hidden plan runs in a separate part
  whose data they cannot reach.
- **N12. "The solver returns a shortest sequence"** (v2:174) is not what one call does. Called once with a cap of six on 200
  three-turn states, it returned a six-turn solution for one of them. Raising the cap from 0 gave the shortest for all 200.
  *Fix:* register that procedure.

### Low

- **N13.** Row G5-14 says G5 passes if S8a and S8b pass; v2:387 also needs S1 and S6. The row must say so.
- **N14.** Row G5-8 copies my earlier wording "recorded after the D36 report". That was unclear: P-202 (1) meant the PR2 report,
  which exists since P-207. It should name the PR3 report.

## 5. Needed-work table (v2 §10)

**Not complete.** Missing:

| Missing item | Why it matters |
|---|---|
| Closed-loop trial list, runner, verdict and re-scorer for S7 and S8b | D52 covers static stages only; W-8 lists cells, lines and streams |
| Injections CF1, CF2, CF3, CF5, CF6, CF7 in the executor and renderer | `seq_tour.py:102` has TF1-TF5 only; W-4 covers slip only |
| Planner and compiler change so that the hidden part ends at the start grasp | `planner.py:72` takes a start and moves, no end grasp. Both files are G4-frozen; W-6 names `seq_tour.py` only |
| Proof that the changed executor still behaves as in G4 | Identical `d.ctrl` with the hook off. Without it "the G4 controller" in the claim is not supported |
| Render tools for turned, slipped and three-turn states | S8a and S6 need them |
| Live versions of the static, poison and wrong-start tests | v2:460 says they exist for the recorded path only |

**Order: not right.** G5-18 lists what comes before S2 but leaves out S1, pose, slip and the CF4 injection. Under answer (b)
a failed slip test keeps G5 open, so the cheap tests that can stop the project belong first:

1. Now, without MuJoCo: W-7, W-8, W-9, S1 fitting code, solver procedure, closed-loop verdict code with a fake executor.
2. After PR3, short runs: step-15b check, W-5, step 16, W-4 (does anything slip?), W-3, S1.
3. Only then S2, S4 and S5; S3 after the recording.
4. After the G4 sign-off: planner, compiler and executor changes with their regression proof, live isolation tests, one
   development tour, a fresh estimate, then S7. S8a may run in parallel in calendar terms, one MuJoCo job at a time.

**Hours.** 48 tours at 2.2-2.9 h give 105.6-139.2 h; correct. Not included (`INFERENCE`): compiling the second plan, about 15
operations at 24-32 CPU-seconds, 5-6 h in all; camera work at 330-400 s per tour, 4-5 h; extra moves to end the hidden part at
the start grasp; up to 24 replacement tours, 53-70 h. A fair figure today is about 115-151 h, plus replacements.

## 6. Decision rows

Agreement with the assumed answers: (a) no row states it, and G5-13 says "sized after S7"; (b) G5-11 still offers a narrower G5;
(c) G5-16 still offers the monitor-only reading as a question. v2:341-343, v2:576-579 and v2:582 ("the claim drops
'sensor'"), and REC2 §4 need the same corrections.

Amended decisions: G5-11 describes P-181 R1 correctly. It should add that the turn oracle and per-move checks stay audit only, as R1
says. G5-8 describes P-202 (1) correctly except for N14.

| Row | Result | Change (wording to use) |
|---|---|---|
| G5-1 | **as written** | |
| G5-2 | changes | Replace the alias line: "one-sided 95 % upper bound <= 6.2 % of states with a cube pose offset: at most 2 of 105 in S2 and 4 of 165 in S8a; the rate on all states is reported. All 3 development faults were in offset states (3 of 15 readings)." |
| G5-3 | changes | "S2 and S8a pass H1 only with ..." instead of "A stage passes H1 only with ...". Add: "S8b needs 0 wrong KNOWN readings; no minimum number applies." |
| G5-4 | **as written** | |
| G5-5 | **as written** | |
| G5-6 | **as written** | |
| G5-7 | **as written** | |
| G5-8 | changes | Replace "As in P-202 (1), it is recorded after the D36 report; it also waits for PR3" by "It is recorded after PR3 has ended and its D36 report (`pr3_pilot_final`) is written" |
| G5-9 | **as written** | |
| G5-10 | changes | Add: "A pending slip flag forbids a handoff or regrasp; it is confirmed within the same grasp or ends in SAFE_STOP." |
| G5-11 | changes | Replace "G5 controllers may read" by "The G5 camera software, monitor, solver and planner may read". Replace the sentence that starts "If the camera slip test of G5-17 fails" by "If the camera slip test of G5-17 fails, the gate item is not met and G5 stays open; the claim is not narrowed." Add: "The turn oracle and per-move checks stay audit only, as in P-181." |
| G5-12 | changes | Replace the 2.8 % part by "0 false contradictions on at least 106 correct turns (bound <= 2.8 %)" |
| G5-13 | changes | Replace "S7/S8b sized after S7" by "S7 and S8b: about 105-139 machine-hours accepted in principle by the user on 2026-12-22, without replacement tours, second plans and camera time; a fresh estimate with these goes to the user before S7 starts" |
| G5-14 | changes | Start: "G5 passes only if S1, S6, S8a (static) and S8b (closed loop) all pass; S8a and S8b run once." Add: "S8b does not extend the cube pose; stopping under held-out pose is tested on turned and slipped states built on the held-out pose group of S8a." |
| G5-15 | **as written** | |
| G5-16 | changes | Replace "An offline test on 60 S2 readings" by "An offline test on 60 readings of posed states three turns from solved". Replace "without it gate item 4 is shown for the monitor only and goes to the user as a gate-reading question" by "without it gate item 4 is not met and G5 stays open; the monitor alone does not satisfy it". Add: "A fault without three injected tours makes S8b INCOMPLETE." |
| G5-17 | changes | Pose: "largest displacement of any point of the grasped layer <= 0.7 mm", or call 0.7 mm and 1.0 degree a chosen target. Bias: "-1.25 and +1.0 degrees about two axes". Slip: "0 false flags on 120 allowed slips". Add: "The target's position in the gripper is estimated in the same fit." and "If the pose or slip line fails, G5 stays open." |
| G5-18 | changes | Before S2, add: "S1 calibration, whose output S2 uses; the pose estimator; the slip test; and a CF4 injection that slips." Add: "Planner, compiler and executor changes follow the G4 sign-off, with proof that the controller output is unchanged when the camera hook is off." |

If (a), (b) or (c) is not confirmed by the user, rows G5-11, G5-13, G5-16 and G5-17 must be reworded again.

## 7. What I checked, and what I did not

- Recomputed with exact binomials: every number in v2 §6.2 that is used above. No arithmetic error was found except the rounding
  in N8.
- Read from committed rows: alias faults by camera, state and condition; layer test by angle; the 10 N run (at most 0.10 mm and
  0.43° per move; correct as quoted).
- The solver was run on 200 three-turn and 20 twenty-five-turn states, with seeds 990000-990199, outside every G5 block.
- The document test file passes (16 tests), run with MuJoCo blocked. It checks text and figures, not the design.
- Not checked: any image, the estimator, the D54 monitor code, whether a slip can be produced or seen, and the S1 accuracy that
  can be reached. RESP's claim that these are designed is accepted; no evidence exists that they will work.
