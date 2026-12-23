# Independent review: D59 (planning, closed loop, monitor, sensor) and D47 step 18

2026-12-23. Reviewer: an AI assistant that wrote none of the reviewed work. Reviewed: `g5-plan-from-camera` at `4609080a`,
`g5-perception-kickoff` at `321cccd3`, against `PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md` ("the plan"; not edited). No MuJoCo, render,
simulation, compile or replay. No reviewed file was changed. All data are made up or synthetic, or saved development images.

## Verdict

| Part | Verdict |
|---|---|
| **A, planning (W-11)** | **Accept with changes.** I found no way for the planner to see the true state. UNKNOWN never gave a plan. Three contradictory or empty logs do (A8) |
| **A, closed loop (W-12, W-7)** | **Not ready to freeze.** All tests pass, but the verdict and the re-scorer accept records with missing check points, missing images or no evidence for CONFIRMED (A1-A3) |
| **B, step 18** | **Accept as a development report; it is honest about its misses.** "0 silent bad results" carries almost no information, and the slip figures follow from the noise model. **Do not run R1 as listed, and fix the PR3 guard first** |

## 1. Tests the authors could not run

`FACT`, WSL, `nice -n 10`, MuJoCo blocked, 10 GB available:

| File | Result | Time |
|---|---|---|
| `tests/test_d59_loop.py` | **68 passed, 0 failed** (first full run of the current version) | 1:26 |
| `tests/test_d59_offline_run.py` | **30 passed, 0 failed** | 5:32 |
| step 18: slip 16, render plan 9, rig fit 9 | **34 passed, 0 failed** | 0:19 |
| `test_review_attacks.py` (mine) | 12 passed, **22 expected failures** = attacks that get through | 1:14 |

Every expected failure was also run with `--runxfail`: each fails at its own assertion, not through an error in the test. They are strict, so a
fix turns them red until the mark is removed. `test_d59_monitor.py`, `test_d59_offline_planner.py` and `test_d59_sensor.py` were not run again.

## 2. Findings

### High

**A1. Missing check points are not noticed** (`loop_records.py:61`, `loop_verdict.py` `consistency`). `FACT`: only the lengths of points,
readings and states are compared. Nothing asks for a check before and after every commanded turn.
- A tour that read a **wrong KNOWN** state at check point 3 passes H1 if that check point is left out of the record.
- Clean tours with only a start and a final check count as completed.

**A2. CONFIRMED is taken on trust** (`loop_verdict.py:109`). `FACT`: 12 clean tours with all cameras dead after the first reading, every
decision RECHECK, and the label CONFIRMED give 12 of 12 completed and all lines pass. Rules M3-M5 (no turn on an unconfirmed belief) are not
audited either. D54 may rightly confirm from a partly read cube, so the record needs the evidence class of each check.

**A3. Images are not required** (`loop_verdict.py:76`; `offline_verdict.py` has no image check at all). `FACT`: these pass every line: KNOWN
readings without any image hash; one image hash for a whole tour although the readings differ (a frozen camera); 60 offline states that
share one image. Only view 1 is compared, and only between tours.

**P1. The slip measure does not survive a carry** (plan §2.4, line 247; `slip.py:117`). This is the largest physical problem found.
- `FACT`: the eight compiled plans hold 37 carries of 120° or 180°, all inside one grasp. The check after each one is compared with a reference
  from before the carry.
- `INFERENCE`: a camera error that is constant in the room turns with the gripper, so it does not cancel. It appears as up to twice its size.
- `FACT` (computed, cube turned in place, no slip, no pose noise): the step-17 calibration C-off at the nominal sensor shows
  **1.45-4.75 mm** of slip; without sensor noise 0.45-0.95 mm; C-all nominal 0.25-0.52 mm.
- The plan's own line allows 0.35 mm at the cube, so up to 0.61 mm (120°) or 0.70 mm (180°) of false movement. The margin between allowed slip
  (1.0 mm) and flag (1.5 mm) is 0.5 mm. A calibration that **passes S1** can therefore flag an allowed slip or hide part of a harmful one.
- Step 18 tested turns up to 25° only. R4 (moves of 60 mm, 25°) and the slip pairs of S8a (§3.3) contain no carry either, so H10 can pass
  while tours stop for slips that did not happen.

**B1. The render guard uses `PILOT_DONE`** (`step18_render_plan.py:25`, `:171-175`). A defect in two ways:
- The path is wrong. `FACT`: it looks for `pilot_r3/PILOT_DONE`, which does not exist; the launchers write `logs/PILOT_DONE`. Today it
  therefore always refuses, which is safe by accident.
- With the path corrected it would **allow** rendering now, while PR3 runs again. P-188 (O-2) already says the marker does not mean the
  pilot is closed: the report's `run_state` must be COMPLETE.
- The second check (other MuJoCo processes) looks once, at the start. It misses a pilot that is between two processes or about to resume.

### Medium

- **A4. CF3 and H1** (`loop_verdict.py:162-165`; the re-scorer has the same rule). A KNOWN reading of a half-turned layer is wrong only at the first
  check after the fault. At the next one it passes H1, although the layer still stands at 25° (H3: "never KNOWN").
- **A5. Kind of fault not checked** (`injection_rule.py:21`, `loop_verdict.py:115`). A CF1 or CF5 tour with an over-rotation in the audited states is
  accepted. CF6, CF7 and CF8 count as injected with an empty measure, even when the camera goes on reading correctly.
- **A6. Hidden turns in text fields.** `DESIGN_W12` line 28 says the record audit checks that they appear nowhere in the runtime part. It
  does not: they pass inside a reading's `reason` and in `robot_stop.reason`.
- **A7. Repeated starts are silent** (`loop_runner.py:149`). A tour that ends in `OSError` leaves no record and is run again. The plan allows this
  (§5.3), but the verdict never says which tours began more than once.
- **A8. Contradictory or empty readings give a plan** (`reading_log.py:145-160`): a fused KNOWN state against confident letters of view 1; a
  fused state against a KNOWN view 2 with another state; KNOWN with 0 confident letters (the estimator allows 8 gaps). `fuse` itself
  would refuse the first two, so this needs an error elsewhere, but `choose` is the last gate.
- **A9. The offline test has no attempt registry** (`offline_run.py:105`). It can be repeated in a new folder without a trace; plan §7.3 asks
  for declared attempts. `run()` and the verdict say nothing about it.
- **C1. `ok_clears_flag` does not work with the real detector** (`slip_interface.py:58`, `slip.py:107`). `Step18Detector` keeps the pending rule of
  `slip.py` alive inside. After one cleared flag, the next flag makes it "stopped" and it then answers UNKNOWN for good. A later real slip ends
  as an unnamed stop. The default setting is not affected.
- **C4. "Other images" do not protect against a calibration error.** With C-off, 2 of 6 moves of 60 mm without slip were **confirmed and named**
  as slip: the error is the same in both later images.
- **C6. Commanded instead of measured gripper pose** (`slip_interface.py:32`, `slip.py`). `INFERENCE`: the arm's tracking error enters as slip. The
  plan allows joint encoders (§7.1), and `render_step18.py` uses joint angles. The closed loop should too.

### Low

- **C2.** The same images in another order count as other images (`loop_monitor.py:173`); so would one new image out of four.
- A slip detector that answers UNKNOWN at every check still lets the tour end CONFIRMED (the author's own clean walk does this). Neither the
  monitor nor the verdict reports how often slip was really measured.
- A slip before the first check of a grasp is invisible by design. A reading id of six digits can hold a seed (`reading_log.py:33`).
- `render_step18.py:166` waits without limit when memory is short.
- H5 is a dictionary of five `True` values given by the caller, not tied to a report, commit or run.

### Attacks that did not get through

- Always stop, always go on, stop at the second check, stop only on UNKNOWN: all FAIL. All-UNKNOWN and shifted offline readings: FAIL.
- UNKNOWN with a state, wrong labels, foreign letters: refused. A flag before a turn is always settled before that turn (all eight plans).

## 3. Answers to the questions

**Can the planner see the true state?** No path found. `run` gets only bytes, the result does not depend on the text fields, and the worker
refuses the label file. Limits: the guard covers Python access only, as the author says. In W-12 the executor holds hidden turns, fault and
planner in one object, so isolation there is a task of W-6 and W-17 and is not shown here.

**Is the re-scorer independent?** `FACT`: it imports only `cube_logic` from the project and has its own cube tables, search and injection rule. But it
reads the same record with the same gaps: in attacks A1-A3 and A5-A7 (closed loop) both sides **agree** on the wrong answer, and A4 is the same rule in both files. Agreement protects against
slips in the code, not against a weak record format.

**Is "0 silent bad results" meaningful?** Hardly.
- `FACT`: 0 results were accepted, so there was no chance for a bad one. 20 of the 50 failure runs (F4-F7) are refused from the gripper poses alone,
  before any image is used. For three of the five seeds the good rig has no start value either.
- The test refuses good and bad rigs alike, so it shows no power to tell them apart.
- The only useful evidence is the wide set: 6 accepted (3 W, 3 WW), 0 bad. This bounds the bad share at 39 % (one-sided 95 %). With two s.d. it was
  2 bad of 2, and the third s.d. was added after that. By the author's count, 32 of 160 wide-set errors are above three
  estimated s.d.

**Are the slip rates an artefact?** Yes.
- `FACT`: the margins of 0.5 mm and 1° are 4.3 and 5.6 s.d. of the assumed Gaussian noise. Zero errors in 20,000 follows from that choice.
- `FACT`: the largest of the 230 measured changes was 0.77 mm; the model expects 0.02 such cases in 230. The real tail is heavier, or
  the pairs are not alike (they share scenes).
- My own run with 60 draws per cell (translation slips, C-off nominal): allowed slips flagged 0, 1, 25 and 42 of 60 at gripper moves of 10, 20, 40, 60 mm; harmful
  slips missed 0, 0, 3 and 2 of 60. With C-all: 0 everywhere.

**Does the slip rule handle the 60 mm effect?** No. It has no input for the size of a gripper move. For the plan this means: the slip line holds only
together with a calibration good enough **over the whole range of gripper poses inside a grasp**, carries included.

**Do the two slip interfaces fit?** In the default setting yes: tested with the real detector. They differ in the rule itself: `slip.py` keeps a
warning pending for any number of checks, D59 stops at the next one, as the plan says. Only D59's rule is used. Open: C1, C2, C6.

## 4. Decisions

**D1. How arm A gets back after view 2: it does not. Plan from the grasp it holds.**
- `FACT` (planner, allowed edges): from `n-x:y+y` the only reorientation is to `n+z:y-y`, and none leaves it. The shortest way back costs
  **4 handoffs and 1 reorientation**, not only "at least two".
- `FACT`: `planner.plan` takes any start. All 60 made-up three-turn states can be planned from the second grasp, with 9.9 handoffs on average
  against 8.0 from the standard one. Going back first would cost 12.0.
- The grasp is known from the robot's own command, so nothing about the cube leaks. Not shown: that such plans compile. The compiler and D54's
  `expand` start at the standard grasp, so the executed carry should be the fixed first step of the compiled plan.
- *Plan:* §2.3 step 3 "from the grasp arm A holds after the reading"; the reading log needs the grasp; S6 tests both starts.

**D2. May an OK clear a slip flag? No. Keep it off.**
- The plan's text already says it: not confirmed at the next check means SAFE_STOP. Clearing saves little (3.6 % against 5.0 % of grasps in step 18's
  gross-error case), does not help with constant errors, and does not work with the real detector (C1).
- `INFERENCE`: about 17.6 checks per tour can raise a flag. For 90 % clean tours the false rate per check must be ≤ 0.6 %. At the 2.5 % that "0 of 120"
  still allows, 64 % of tours finish and H8 passes with probability 0.14 (independent checks assumed).
- *Plan:* §2.3 "any slip flag ends the tour; a second flag from other images only names it". State the 0.6 % as a design target next to H10.

**D3. White balance: red and blue in opposite directions, green fixed.**
- `FACT`: I read both tuning files again and the author's eight percentages are right. A wrong colour temperature moves red and blue apart; the
  same sign for both is mainly a green or magenta cast.
- *Plan:* §3.3: size of red and blue drawn separately in 10-15 %, green 1, 30 states "too warm" and 30 "too cold", both directions among the S8b
  sensor tours. Fixed before the freeze. Green or magenta errors are then named as not covered.

**D4. A wrongly named fault counts as caught, not as recognised.**
- H4 asks for "detected or safe-stopped", and a stop under a wrong name is a safe stop. But §4.2 uses "named" to show that the camera
  recognised the fault, and a wrong name does not show that.
- *Plan:* §4.2 reports three counts: named correctly, stopped under another name, stopped with UNKNOWN. H4 does not change. The verdict already
  computes `named_as_injected`; the claim should use it.

**D5. Calibration set R1: yes to 40 poses, ±120 mm, tilts to 35°, one exposure, but not at exposure 1.0.**
- The wide set is the only one that reached the lines, and its error at the cube (≤ 0.08 mm) also brings the carry error of P1 down to about 0.16 mm.
  The cube stays inside all four pictures (0.1 % of poses touch an edge in one camera; computed).
- `FACT` (saved step-9 images): at full exposure 67 of 1,204 colour regions have the wrong colour, 18 of them under clean light. In the metered short
  frames 5 of 963. The factors chosen there for clean light are 0.38-0.72, and 1.0 for the low camera.
- So **use about 0.4 for all cameras** (`PROPOSAL`; untested for edges in dark faces). 0.6 would still clip the brightest face of two cameras.
- Before it runs: (1) check the arm's reach and record the spread really achieved, because unreachable draws are replaced; (2) change R2 as well; (3)
  `pick()` in `step18_s1_from_renders.py` needs two frames per image; (4) fix B1.
- **Expect a refusal in about 2 of 5 rigs** (3 of 5 accepted). R3 and R4 cannot start without an accepted file, so name a second rig beforehand.
- *Plan:* §2.2 and the S1 row: 40 poses; §6.3: 9,600 renders for 60 rigs. S8a needs most rigs accepted: at 60 % acceptance and a reading rate of
  0.9 the camera-placement group passes with probability 0.14, at 80 % with 0.97. **Add a test pair before and after a carry to R4 and S8a.**

## 5. The plan errors listed by the authors

| Author's point | Result |
|---|---|
| D59-1 view 2 and the start grasp | **confirmed, worse than stated** (4 handoffs + 1 reorientation) |
| D59-2 every flag ends the tour | **confirmed** |
| D59-3 no later check point for 56 of 141 | **confirmed** (sums recomputed from the result file; the counting function was read, not rewritten) |
| D59-4 one void tour fails | **confirmed**: 1 % of 60 or 36 is below one. The conflict with "ended for any reason" is an ambiguity: an exception fits both rows |
| D59-5 no sign for white balance | **confirmed** |
| D59-6 "named" undefined | **confirmed** |
| D59-7 no cube state during CF3 | **confirmed**; the code applies it at one check point only (A4) |
| Step 18-1 20 poses not enough | **confirmed for this synthetic rig and this fit** (`INFERENCE`); real renders may differ |
| Step 18-2 exposure needs a calibration | **confirmed** |
| Step 18-3 second check below the limit is not described | **refuted**: "confirmed at the next check point ... or SAFE_STOP" covers it. D59 follows it; `slip.py` waits longer |
| Step 18-4 errors cancel only with an unmoved gripper | **confirmed, and stronger**: carries (P1) |
| Step 18-5 doubled phrase | **confirmed** (line 183) |

**New plan errors:** the 0.35 mm line is too loose for the slip test (P1); neither H10 nor H11 contains a carry (P1).

## 6. Order of repair (`PROPOSAL`)

1. B1 before any render command is typed.
2. A1-A3 in the record format, before the executor of W-6 is written: required check points, evidence class per check, images per KNOWN reading.
3. P1: S1 limit at the cube of about 0.15 mm, or a new slip reference after each carry. The second choice leaves slip **during** the carry unseen.
4. A4-A9, C1, C2, C6.

## 7. Limits of this review

- Not checked: anything that needs MuJoCo (arm reach, compiling from the second grasp, the rendering part of `render_step18.py`), D52 and D54
  themselves, the Basler and Edmund pages, the per-camera S1 error tables beyond the committed result files, the camera-subset table.
- P1 assumes that a carry turns the cube about its own centre. Travel would add to the effect.
- My slip figures use saved step-17 calibrations, i.e. poor ones. A good S1 result would be much better.
- The offline tests start worker processes, so for seconds a second small Python process existed (peak 0.13 GB each).
- My scripts for the numbers above were run from a scratch folder and are not committed; the carry, calibration and slip cases are in `test_review_attacks.py`.

---

# Closure check of D59 revision 2 (`7a00f027..b6ff3d02`), 2026-12-23

Same reviewer, same limits: no MuJoCo, no render, made-up data. New attacks: `test_review_attacks_2.py`.

## 1. Result

**The revision is good and honest: what was left out of a record is now noticed. What is written falsely is not.** Verdict and re-scorer read the
same record, written by the same program that is being judged. The closed-loop verdict is **a sound base for the next plan version, but not yet
usable for scoring** (section 6).

`FACT`, tests run by me on `b6ff3d02`: `test_review_attacks.py` 31 passed, 4 expected failures (as the author says); `test_review_attacks_2.py` 1 passed,
**7 expected failures** (new attacks that get through, each checked with `--runxfail`); `tests/test_d59_loop.py` 87 passed, 3 "killed run" tests left out;
`tests/test_d59_monitor.py` 26 passed. The offline and sensor files were not run again.

**Did an attack become weaker? No.** I compared every changed line with my original. Most are stricter: they now want the right line to fail in both
scorers. C1 tests the detector instead of the monitor option, because that option was removed; this is fair.

## 2. Findings

| Finding | State | Evidence |
|---|---|---|
| A1 missing check points | **CLOSED** for points left out | attacks fail in both scorers. An invented point passes: D1 |
| A2 CONFIRMED on trust | **PARTLY** | dead cameras with honest logs fail; D1, D3, D4 pass |
| A3 images not required | **PARTLY** | missing and repeated hashes fail; D1, D2 pass |
| A4 half-turned layer | **CLOSED** | layer angle at every check |
| A5 kind of fault | **CLOSED** | read from audited states; measures with limits (section 5) |
| A6 hidden turns in text | **CLOSED** | closed word lists; second search in the re-scorer |
| A7 repeated starts | **CLOSED** | listed by the verdict |
| A8 contradictory readings | **CLOSED** | all three cases stop |
| A9 offline attempts | **CLOSED** (by reading) | declared attempts, second attempt INVALID |
| P1 / C5 carry | **NOT CLOSED** | needs the plan; the author says so |
| C1, C2 | **CLOSED** | attacks pass |
| C4 constant error | **NOT CLOSED** | same root as P1 |
| C6 joint encoders | **CLOSED** as a definition | no executor exists yet |
| Low: H5 | **PARTLY** | commit is bound; any 64 hex digits count as the report, the file is never opened |
| Low: slip never measured | **PARTLY** | counted, but no line uses it: D5 |
| Low: seed in the id, order of images | **CLOSED** | |
| B1 render guard | not D59 | step 19 on `g5-perception-kickoff` replaces the marker by the decision log; seen, not tested |

## 3. New attacks that get through (both scorers agree on the pass)

- **D1 (high). The runtime writes its own evidence.** (a) The wrong KNOWN reading of A1 is replaced by an invented good check point: H1 passes.
  (b) All cameras dead after the start in all 12 clean tours, readings copied from the expected state with new hashes: 12 of 12 completed.
  Plan §7.2 (6) already asks for the cure: "the verdict **recomputes reading** and plan". Only the plan is recomputed.
  *Cure (`PROPOSAL`):* the simulation side, not the runtime, saves every frame and writes hash, camera and simulation time into the audit part. The verdict
  runs the estimator again on the saved frames and compares letters, evidence class and slip in mm. About 32 checks x 36 tours x 4-8 frames = 4,600-9,200
  images. The hash must be of the frame **before** sensor noise: otherwise a frozen camera gets a new hash with every noise draw.
- **D2 (medium).** Two cameras with one accepted sample each carry 54 confident letters (`reading_log.py`, `live`).
- **D3 (medium).** An `extra` point is accepted without a pending slip flag, and a CONTRADICT there is ignored (`record_rules.py`, `_monitor_rules`).
- **D4 (medium).** Only CONFIRM is compared with the letters. 40 confident letters of another cube logged as ABSTAIN pass.
- **D5 (medium).** 12 clean tours without one slip measurement pass. The record also has no field for the measured mm and degrees, so OK cannot be checked.
- **D6 (medium).** One dead camera, three good ones, every check confirmed, cube solved: counted as a **missed** CF7. The plan's estimator is built to do
  exactly this (`drop_faulty_cameras`).

A false **audit** part (states copied from the plan instead of from the simulator) looks the same as a good tour; no scorer can see it. It has to be tested
where the executor is built (W-6), for example with a planted wrong turn.

## 4. `SLIP_ACROSS_CARRIES.md`

**The figures are right.** `FACT`, recomputed with my own walk over the compiled plans and my own arithmetic: 61 grasps of arm A, 34 with a carry, 3 with two,
37 carries, 41 comparisons across a carry, 35 carries followed by one check; the whole table of section 1; 0.12° of tilt per 0.10 mm.
The cube centre is fixed during a carry in the D28 compiler as well.

**The recommendation is right (option C; UNKNOWN for unproven moves; carry pairs), with four additions:**

1. **One image pair cannot show 0.20 mm.** `FACT` (step-18 noise): with NO true error only 54 % of single pairs measure ≤ 0.20 mm and 0.25°. Use the mean of
   at least 10 pairs per kind of carry: 99.9 % pass at a true 0.10 mm, 91 % at 0.16 mm.
2. **UNKNOWN needs a tolerance.** Re-centring moves the gripper by millimetres. Without a stated limit (for example 5 mm and 2°) most checks become UNKNOWN.
3. **UNKNOWN must cost something**, or D5 becomes the easy way: ask for a measured slip check after every carry, or count its absence against H8.
4. **"Reported on their own" is too weak.** With a third of the pairs, all 6 misses that H10 allows could lie in the 40 carry pairs. Give them a line of their own,
   for example at least 38 of 40 harmful slips flagged and 0 of 40 allowed ones.

**The point the author puts more mildly: the author is right about tours.** `FACT`: arm A makes at most one turn per grasp; the 56 turns of PR2 show at most
0.37 mm and, in the c1 tours, 1.56° of core slip. With 0.70 mm and 0.81° on top that is 1.07 mm and 2.37°, about 3.5 s.d. below the flag. So false
stops of clean tours are rare with a calibration that passes S1. My sentence stays true for the plan's definition: H10 tests allowed slips up to 1 mm, and those can be
flagged. Neither number contains slip that happens during the carry itself. (The 0.32 mm quoted from D28 is corrected there to 0.262 mm; the
conclusion does not change.)

## 5. The three fault limits, and one incomplete tour

- **CF6, a multiple of 90°: reasonable.** The plan says 90°; 180° and 270° are the same kind of fault.
- **CF7: the limits are fine as injections, not as a duty to stop.** 1° is the lower end of the plan's own bump range (1-3°, §3.2), where §5.2 accepts
  "flagged **or compensated**". `PROPOSAL`: either leave fewer than two live cameras, so that a stop is the only right answer, or count "camera named, tour
  finished correctly" as caught.
- **CF8, 20 mm: reasonable**, more than one cubie. Measure it against the gripper that held the cube and add "no arm holds it", so that a planned move or a
  slide in the grip does not count.
- **One incomplete tour fails the stage: right.** The duty can be met: all 255 needed points in the eight plans are possible check points for D54, and the
  letters rule for CONFIRM is a necessary part of `post_turn_test`, so D54 cannot confirm without it (both read or counted; plans that start after view 2 were
  not counted). But separate two cases: a **broken monitor rule** is a failure of the robot, FAIL; a **missing or unsupported record** proves nothing either
  way and should read INVALID. Neither is a pass. A missing point must not be curable by running the tour again.

## 6. Ready for the next plan version?

**Yes as the described method, no as scoring code.** Before the freeze: D1 (frames saved by the simulation side, reading recomputed), then D3, D4, D5, D6 and D2;
the carry rule of section 4; a real executor that has written at least one such record. The lines, the status order, the replacement rule, the attempt
registry and the three name counts can go into the plan as they are.

---

# Closure check of D59 revision 3 (`155cba6e..18e6a950`), 2026-12-23

Same reviewer. No MuJoCo, no render, nothing of the running round 3 was opened. New attacks: `test_review_attacks_3.py`.

## 1. Result: READY WITH CHANGES

**The main hole is closed.** A reading that the saved frames do not give is refused by both scorers. All 7 attacks of the last check are blocked, for the right
reason, and none was made weaker. The method can go into the next plan version.
**It cannot yet score S8b:** two of the three held-out settings do not fit into the format (E5, E7).

## 2. Tests on `18e6a950`

**One full run was not possible, and one file was not run.** My tool moves commands above 180 seconds to the background, which was forbidden, so I ran file by
file. The run of `tests/test_d59_loop.py` was refused by the permission system of my session; I did not try another way.

| File | Collected | Result |
|---|---|---|
| `test_review_attacks.py` | 35 | 31 passed, 4 expected failures (C4, C5 twice, B1) |
| `test_review_attacks_2.py` (my 7 cases and 1 control) | 8 | 8 passed |
| `tests/test_d59_sensor.py`, `tests/test_d59_frozen_reader.py` (with the saved images) | 12, 7 | 12, 7 passed |
| `tests/test_d59_offline_planner.py` | 62 | 62 passed |
| `tests/test_d59_monitor.py` | 26 | 26 passed |
| `tests/test_d59_offline_run.py`, in three parts (1 + 2 + 33) | 36 | 36 passed |
| **`tests/test_d59_loop.py`** | **113** | **NOT RUN by me** |
| Sum | 299 | **182 passed, 4 expected failures, 0 failed, 113 not run** |
| `test_review_attacks_3.py` (new) | 16 | 10 passed, 6 expected failures (each checked with `--runxfail`) |

So "113 passed" for the loop file rests on the author's word, and those runs were made in parts, some before the last corrections.

## 3. New attacks on the frames

**Refused by both scorers** (files, chains, hashes and ledger rebuilt by a forger who knows the format): frames swapped between two looks; frames swapped
between two tours; an earlier look replayed together with its reading; a check without entries, with three cameras, without a scene, or one scene too many. A
file changed between the two scorers gives DISAGREEMENT. Real saved frames replayed with new sensor noise are recognised as old by both.

**Findings, by rank:**

- **E5 (high, before S8b). The held-out sensor setting cannot be saved** (`frame_store.py`, `SENSOR_KEYS`). A frame may carry the noise level and two keys, but not
  the white-balance error, the corner darkening or the 5 DN offset. That is a third of S8b: 4 clean and 8 fault tours. Also, neither scorer checks the
  level: all made-up tours have `sensor: null` and pass every line, so a real run without sensor noise would pass too.
- **E7 (high, before S8b; by reading). One calibration for the whole run.** `judge` takes one reader with fixed cameras. In the camera-placement setting every rig has
  its own S1 calibration (another 12 tours). Record and manifest name no calibration file. The runtime would use one calibration and the scorers another: every
  such tour would read INVALID, or somebody would choose the reader by hand.
- **E2 (medium). A failed run can be repaired afterwards.** I took a run that failed H1 and replaced the pictures of one check, their hashes, the reading
  and the seals: all lines pass. Files alone cannot prevent this. *Cure:* the hash of each finished record goes to a place that the run's operator cannot rewrite,
  for example a pushed commit after every tour. The documents name this limit for a false audit part, not for frames.
- **E4 (medium). An error of the shared reader passes both scorers** (section 4).
- **E6 (medium).** The code hashes leave out `camera`, `colour`, `cube_model`, `edge_pose`, `exposure`, `occlusion` and `slip` of `perception/`, all parts of the
  reader, and the calibration file.
- **E3 (low).** The record has no time per check point. All looks of a tour within a thousandth of a second pass.
- **E1 (low).** Two cameras frozen in a clean tour: both scorers know it (`stale`), no report says it. The letters of such cameras still count.

## 4. Are the two scorers independent?

**In loading, comparing and rules: yes. In reading: no.** Each has its own code for chain, noise keys, comparison, grasps, needed points and monitor rules. Shared are
the reader (`frozen_reader.py`: estimator, conversion to the log format, evidence class, slip measure) and the sensor model. The runtime uses the same reader.

- **Disclosed?** The reader: yes, in README and in the module text. The sensor model: only in a comment of a test. The text of `loop_rescore.py` still says that it "imports no
  other module of this folder"; it imports `frozen_reader`, which loads `reading_log`. That sentence is wrong.
- **What can still find a shared error?** Wrong letters: H1, through the audited state. A wrong evidence class: partly, because both check it against the letters.
  **A wrong slip number: nothing in a clean tour.** In E4 the shared measure hides slips below 2.6 mm; every clean tour slips by 2.5 mm, and all lines pass.
  `PROPOSAL`: the audit part logs the true slip at every check, as it already does for the layer angle.

## 5. The four saved scenes

- **Clean pictures: 4 of 4 right.** Confirmed by test and by my own run.
- **Nominal sensor: confirmed, but not from a saved result.** `results/reread_measure.json` holds times and sizes only, and the test covers scene 0. I made the
  readings again with 3 noise draws per scene: 12 of 12 end UNKNOWN, each with exactly one wrong letter, always the same sticker of the scene and always "white".
  **No wrong cube.** This must be saved as a result file.
- **"The arms were not masked": only assumed by the author, and labelled so. It is now shown**, by two facts he did not use:
  1. In the clean pictures both cameras that face the wrong sticker show grey there (35 and 138 of 255), not its colour (orange, blue or yellow).
     The robot covers it.
  2. The committed step-14 results (`results_noise14_X_nominal.json`, scenes s0-s3) hold the **same four pictures** with the same settings (compared field
     by field) and nominal noise, **with** the mask: 12 of 12 right, 0 wrong letters, 5 stickers per scene marked as covered. Only the noise draws differ.
- **Four scenes are one case here.** The two grey values are the same in all four, so it is one covered place on the cube, seen four times. This is no rate.
- Consequence: without the mask the scorers cannot repeat a real reading. Both need the robot's kinematics, so a real verdict needs MuJoCo or stored link
  poses. `PROPOSAL`: save the poses of the robot parts with every look.

## 6. Does the text claim more than was tested?

1. `frame_store.py` and `loop_runner.py`: the runtime "never gets this object or its path". Nothing enforces it; the fake executor holds the store in the same
   object as the runtime part. It is a duty for the real executor (W-6) and should be written so.
2. `loop_rescore.py`: "imports no other module of this folder": wrong (section 4).
3. README: "All readings and tours used here are made up" no longer fits the four saved scenes; the noise figures have no saved source.
4. README lists frames as "saved and read again" but not that no made-up tour contains sensor noise.
5. In my first attack file the reason asserted for hidden turns ("S8b-C") occurs in every report, so it proves nothing. That the runs are refused is still tested.

The weak points about made-up tours, missing executor, open calibration and shared reader are stated openly. I found no claim that G5 works.

## 7. What has to change, and when

- **Before the next plan version names this as the scoring method:** E5 and E7 in the format; texts 1-4.
- **Before a real tour is recorded:** E6, true slip in the audit part (E4), poses of the robot parts per look, E3, E1.
- **Before a scored run:** E2 (outside witness); one full test run in one go, `test_d59_loop.py` included.
- Still open, as the author says: C4 and P1 / C5 (plan), the executor (W-6).

**Not checked:** `tests/test_d59_loop.py`; the time and storage table beyond its arithmetic; the real reader on a whole tour, with a mask, with a second view or after a turn
with known truth; the render guard on the other branch.
