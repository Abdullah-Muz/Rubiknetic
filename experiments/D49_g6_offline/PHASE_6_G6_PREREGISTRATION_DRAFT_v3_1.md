# Phase 6 (G6) Pre-registration DRAFT v3.1: complete cube solves by two simulated arms

**Status: DRAFT v3.1 — NOT IN FORCE. UNSCORED. Requires G4 sign-off, G5 for the gate, and user decisions.** Written 2026-12-22 on branch
`g6-offline-tools`. It replaces draft v3 as the working draft; v3 and v2 stay unchanged. It answers the closure review
`REVIEW_DRAFT_v3_CLOSURE.md` (answers one by one: `RESPONSE_REVIEW_DRAFT_v3_CLOSURE.md`). No PR3 result was known or used. Nothing was simulated,
compiled or rendered for this text. **After this version the plan is closed until PR3's outcome is known.**
**Revision r2 (2026-12-23), after the code review `REVIEW_V31_CODE.md`:** only §5.3 (a minimum for the go rule), §5.4 (what proves an outside crash), §6.2 (pauses) and §6.3
(readings) changed, and the rows that repeat them. **Revision r3 (2026-12-23), after the review of `g6_go.py`:** §5.3 (sets, one registry, what counts as a failure), §5.5 (a crash
of the re-run), and rows V3-15 to V3-17. **Revision r4 (2026-12-23), after the closure check of `g6_go.py`:** §5.3 (order of work, sets, announcement), rows V3-15, V3-18 and
V3-19, and the order in §10. **Revision r5 (2026-12-23), after the last closure check:** §5.3 (machine checks, nothing announced is left out, every further set needs the user, the
user's row), rows V3-15, V3-18 to V3-20, and §10. **Revision r6 (2026-12-23), after the check of these repairs:** §5.3 only (the same solution, plan and
scramble; one folder and one branch). **Revision r7 (2026-12-23):** the six parts of the planned code that need no simulator are built; §3.5, §5.2, §5.3, §6.2 and §10 say how. **Revision r8 (2026-12-24), after their review:** §4.1 (twelve plans in the launcher), §5.3
(one stage and 30 solves per registered list; rule b as a proposal), §5.4 (a stop for time is our own fault) and §10 (seeds and their approval). **Revision r9 (2026-12-24), after the closing check:** §4.1 (how the verdict of
stage S opens stage R), §6.2 (solves that take too long) and §10 (seed 52010). **Revision r10 (2026-12-24), after the last check:** the same sections (what is refused
at a start, the user's own yes, what the rule for a person cannot do). **Revision r11 (2026-12-24):** §4.2 (one command for plan files), §6.1 and §6.2 (when registered plans are
compiled; one cap and one mark for each list). **Wording corrected (2026-12-24, no rule changed):** V3-1, V3-14 and V3-17 are recommendations that the user answers; G-32 and G-9 are covered by P-214 and wait for their rows. **Revision r12 (2026-12-24), after the review of the
camera route:** §3 (practice solves use the cameras) and §4.2 (one solver rule from the reading alone). Both go ahead under the user's standing approval P-214; they are not answers of the user. The plan is otherwise closed. **Brought up to date (2026-12-31, no rule of G6 changed):** G4 has flown a fourth practice round with a changed robot; §0, §2, §3.5 and §7 say so. The eight places where G6's rules differ from G4's since P-300 are questions to the user and are not settled here (`experiments/D69_g6_after_round4/G6_AFTER_ROUND4.md`, section 6).

**How to read it.** Every rule that differs from v2 is stated here; a mechanism that did not change is named with its v2 section. Labels: `FACT`,
`INFERENCE`, `ASSUMPTION`, `PROPOSAL`. **[TAKEN V3-n]** = decided by the main session under the user's standing approval (P-214), **to be recorded in the
decision log after PR3, not in force before that.** **[OPEN V3-n]** = still open. **[RECOMMENDED V3-n, the user answers]** = my recommendation; the standing approval does not cover it. "P-nnn" is a row of `docs/DECISION_LOG.md`.

## 0. The plan in short

1. **Goal.** Two simulated xArm7 arms solve a scrambled cube by contact, first once, then on a fixed list of random scrambles.
2. **Before anything runs:** the practice rounds of G4 are over (round 4 is the round of record, P-289), G4 is frozen, its planned-fault tours and its scored run pass, and G4 is signed off (§2).
3. **Then preparation:** a compile test, six short solves, one long solve and two repeats. 1.4 machine-days at quiet speed, 2.6 days at 1.9 times slower.
   A fixed rule then says whether the long registered solves may be prepared (§5.3).
4. **The registered runs wait for G5.** The scramble is visible to cameras, and the robot plans only from what the cameras read (§3).
5. **Everything together:** 11.2 days at quiet speed, 21.2 days at 1.9 times slower, plus compiling (§6.1).
6. **Without G5 this plan cannot close G6.** It can then give a narrower result, and the report must say so.

## 1. What changed from v3

| Point | Change | Section |
|---|---|---|
| D1 | the re-run keeps the pose log on; one extra run tests the log itself | §4.3 |
| D2, N1 | a wrong camera reading is a counted failure, never refused, redrawn or dropped; leaks closed; no reset between reading and tour | §3 |
| D3 | gate item 5 only after **all** registered solves of the stage | §3.1 |
| D4 | new rule before the long solves; it stops a good robot in at most 9 % and lets a poor one through in at most 4 % of cases | §5.3 |
| D5, N2 | a missing or incomplete pose log = not solved; the run can still become final | §4.3 |
| D6 | memory checked before and during a solve; one restart after a proven outside crash | §5.4, §6.3 |
| D7 | caps that fit; draws of the two long plans named | §4.1, §6.2 |
| PR3 | the crash of 23 December and its exception are included | §2 |

## 2. What each PR3 outcome does to this plan

**Overtaken, kept as history (2026-12-31).** PR3 passed 10 of 10 under exception V8 (P-223). After it the robot was changed (arm A aims, and the drop check is more patient) and the user allowed a fourth round (P-277); it passed 10 of 10 and is on `main` (P-287 to P-289). **What comes before G6 now:** the freeze of G4, five planned-fault tours, the scored run (20 clean and 10 planned-fault tours), the sign-off. If a planned-fault tour after the freeze fails, the scored run does not start (P-300, rule 5), and G6 waits. Everything below speaks of the plan before that.

PR3 is the third and last G4 pilot: ten tours, one-layer (c1) receives, ten of ten must pass (P-209 to P-212). `FACT`: on 23 December (UTC) a worker process of PR3
was killed during tour 3 when another project used up the memory. Before any PR3 record was opened, the user allowed **one** manual resume (ruling V8,
branch `g4-post-pr3-plan`, to be logged after PR3). It holds only if the cause lies outside our simulation.

**How to know that PR3 has ended:** its report says run state COMPLETE and the user has accepted the verdict. The file `PILOT_DONE` proves nothing: it was written
when start 2 broke off, and start 3 ran after that.

| PR3 | What it means for G6 |
|---|---|
| **PASS: 10 of 10, COMPLETE, accepted, V8 still valid** | G6 still may not run. Next: G4 freeze, 20 clean and 10 fault scored tours, sign-off; then the rows G-9 and G-33 and the approval row for the first compile test |
| "UNDECIDABLE, V8 pending" | not a PASS. The tools do not know V8 yet. G6 waits for the reviewed change |
| **FAIL: any tour fails** | this plan stops. No G6 compile, preparation or registered run. No fourth round (P-209). Root-cause analysis, then the user decides the scope (P-210 (2)) |
| **Second unplanned stop, or INCOMPLETE** | V8 covers one event only. The user decides again. Until then G6 waits. **Abandoned = the same as FAIL** |
| V8 lapses (the cause was our own program) | the older rule applies: PR3 cannot pass. The same as FAIL |
| INVALID or not checkable | treated as FAIL unless a decision-log row says otherwise (`PROPOSAL`) |
| PASS, then a controller file changes | PR3 no longer counts as the pilot (P-210 (2)); G6 waits for a user decision |

| G4 scored run | What it means for G6 |
|---|---|
| PASS and sign-off | preparation may start |
| **FAIL** | the plan stops as after a PR3 FAIL. From today's data: at least 57 % (uniform prior) or 35 % (Jeffreys prior) even if PR3 passes (`INFERENCE`; clean tours only) |
| INCOMPLETE | G6 waits; abandoned = FAIL |

**In every case:** the stop rules of §5.3 stay as they are, whatever PR3 shows. No G6 document quotes PR3's result before the verdict is accepted.

**One G4 decision is needed before the G4 freeze [OPEN V3-12].** The closure review is right on this point; my earlier note was wrong. G4's saved cube states are
labels, and the scored tours cannot get the pose log after the freeze. Recommended: accept that and add one sentence to the limits of the G4 text: *"The cube
states in the records are labels read by the simulator's oracle. The poses behind them are not saved, so the states can be checked against the moves but not
recomputed."* No code, no effect on PR3.

## 3. How the gate can be passed [RECOMMENDED V3-1, the user answers]

**Route:** the scramble is shown on the stickers of a second, visual model. The physics model stays as signed off. The solver and the planner work only from a camera
reading. The registered stages S and R start after G5 is signed off. **The practice solves use the cameras too** [choice N, under P-214; changes G-14, P-215], so that no counted solve
is the first one with cameras. The program refuses a counted list whose practice solves used another route.

### 3.1 Which boxes may be ticked

| Gate item | Without cameras | This route, after G5 |
|---|---|---|
| 1 legal scrambles, independent source | yes | yes |
| 2 observes, plans, executes by contact | **no** | yes: observed at the start and at the end, not in between. The claim says so |
| 3 everything traced | yes with the pose log | same, plus pictures and readings |
| 4 one uninterrupted, verified solve of a nontrivial scramble | no | yes: stage R, first attempt, both scorers and the pose check agree |
| 5 registered distribution | yes, once complete | yes, once complete |
| Pass line | **no** | yes in simulation; the user signs |

| Stage S (10) | Stage R (30) | Items that may be ticked |
|---|---|---|
| 0 passes | not started (G-29) | 1, 3. G6 not passed |
| 1 or more | stopped after 10 failures | 1, 2, 3. **Item 5 stays open: "10 run, 20 not run"**. G6 not passed |
| 1 or more | all 30 done, 0 passes | 1, 2, 3, 5. Item 4 not met. G6 not passed |
| 1 or more | all 30 done, passes only after a restart | the same |
| 1 or more | all 30 done, 1 or more on a first attempt | 1 to 5. The user decides on the sign-off and sees k of N. No rate is claimed |

**Item 5 is ticked for a stage only when every registered solve of that stage has run to a record or has failed under §5.4 [TAKEN V3-13].** An INVALID run ticks nothing.

### 3.2 A wrong reading is a failed solve

The list is registered with the draws, the seeds and the scrambles X. **It holds no solution and no plan, and it allows no redraw.** From then on:

| What happens at the start | What the program does | Counted as |
|---|---|---|
| read correctly, plan made | runs the tour | what the tour gives |
| **read wrongly, but solvable** | runs the tour; nobody is told | the cube ends unsolved: failure |
| not read, or an impossible state read | stops | failure, reason "start_not_read" or "start_reading_illegal" |
| read as a solved cube (a registered start never is one) | stops | failure, reason "start_read_as_solved". This holds for the start only: at the end of a solve "solved" is the success |
| no solution, no plan, or it does not compile | stops | failure, with its reason. A planner that stops earlier keeps its own reason ("planner_refused_reading", "second_view_not_supported", "solution_refused", "hold_not_covered", "plan_check_failed", "planner_files_changed" for a fault of our own setup; anything else "planner_stop_not_known"), and its own words are in every report. A failure of the guarded process is a failed solve too, reason "guard_" and its kind (refused, barrier, time, memory, program, reply, input, not_available) |

- The program that decides never sees X (`g6_camera_start.start_outcome`; the function has no such input). So it cannot refuse a misreading.
- `FACT`: v3 kept v2's rule that a plan must solve the true X (`g6_runner.py`). For camera lists this check is now off (changed on this branch, tested). For
  the paper design it stays.
- The redraw rule of v2 §3.3 (at most 5 redraws, stop above 5 %) does **not** apply to camera lists. It stays for preparation without cameras.
- Reading failures are reported apart from execution failures. Both are in k of N.

### 3.3 No reset between the reading and the tour

**One simulation [RECOMMENDED V3-1, the user answers].** Reading and tour share one running simulation. It stops the clock while the pictures are read, solved, planned and compiled; then the same
simulation goes on. My earlier idea of two processes is withdrawn: it could hide a reset.

- **Why not simply read before anything moves?** `FACT` (G5 draft v2.1, step results): one view identified the state in 25 of 78 cases, two views with one turn of the
  cube in 63 of 66. The hand hides stickers. So an arm must move between the views, and that movement belongs to the solve.
- **What is needed:** an executor that can pause and take a second plan. G5 needs the same (its work item W-6, with W-15 as proof that it still behaves like the G4
  controller). It exists only after G5's work. This is one more reason why the registered runs wait.
- **How a reset would be seen** (checks in `g6_camera_start.no_reset_problems`, plus existing ones):
  1. A fingerprint of the whole simulated state (positions, speeds, commands, contacts' warm start, time) is taken before the pictures and before the arms move
     on. Both must be equal, bit for bit.
  2. The first view must be the tour's own start state, by the same fingerprint.
  3. Steps taken × 0.5 ms must equal the simulated time at every view and at the end. Time never runs backwards.
  4. The simulator stops with an error if anything writes to its state between two steps (`FACT`, `AuditedSim`, G1/G2).
  5. The pose log shows that no piece changed place between two turns, or between the last view and the first turn.
  6. The movement for the second view is in the record like every other operation. If it fails, the solve fails.
- **What stays undetectable:** going back and repeating exactly the same steps. That changes nothing a robot could profit from. Stated as a limit.
- On a real robot the cube would be held while the computer plans, for up to an hour with today's compiler. The claim says that the clock stood still.

### 3.4 Leaks closed

| Possible leak | Rule |
|---|---|
| draw seed: X follows from it, and it follows from the trial seed | reader, solver, planner and compiler get neither seed nor trial id nor the list; only a random ticket |
| colours and piece names in the painted model | that model lives in its own process. Only pictures leave it, with neutral file names |
| true cube or camera pose given to the reader | only joint angles, the robot's own belief about the cube, and the calibration made from pictures (G5 draft §7.1) |
| the registered solution as a fallback | the list has none |
| a person repeats a failed reading | one reading per view. Pictures are hashed first, the reading is written once and never overwritten |
| error texts and file names | searched for seeds, moves and state numbers (`g6_camera_start.leaks`) |

**Test that decides:** put a deliberately wrong X into the list. Request, plan and tour must not change; only the verdict may. The rule part passes today without a
simulator; the full test needs the real executor. The reading and planning processes run under a file guard as in G5's `plan_worker.py`.

### 3.5 Wording

Without cameras v2 §3.5 stays mandatory, with one correction, now in `recolour.py`: "X is used beforehand to compute the plan; the executor never receives X. It gets the compiled plan and
simulator-truth state." `FACT` (read): the plan file also holds X as a note on its origin. The executor opens that file but reads only its operations and header. For this route (`PROPOSAL`): "In simulation, two arms solved k of N
registered random scrambles by contact. The scramble was shown by sticker colours at set-up, not made by the robots. Cameras read the cube at the start and at the end.
The clock stood still while the plan was computed." Every claim also carries G4's scope words, since P-303: "(c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3)". This stands beside "planned only from the cameras" and must not be hidden by it: the plan comes from the pictures, the aiming angles do not. **Two limits of the arm's maker are not kept, and every report of a G4 result says so with both numbers (P-303 (2)):** arm A's joint 2 goes to 120 degrees instead of the 116 of the data sheet, and arm B's wrist turns at up to 565 degrees per second instead of 180. A real arm could not fly these tours as they are. G6 flies the same robot; `PROPOSAL`: every report of a G6 result says it, too, with the numbers measured in G6's own runs.

## 4. System, tasks and data

### 4.1 Stages

| Step | Content | Counts for the result? |
|---|---|---|
| S1 part 1 | compile only: the 10 prepared short plans and 2 long plans (draws 880020 and 880021, development draws already used for planning). All must compile, and then the real gaps of all twelve are measured (§8, item 6): "compiles" does not mean that 15 or 10 mm are kept. The launcher `s1_compile.sh` holds these twelve; about 4.6 to 6.1 CPU-hours | no |
| S1 part 2 | 3 short solves (10-move scrambles, about 50 operations; seeds 52000-52002), then **2 repeats of one of them** (§4.3) | no |
| P | 3 more short solves (seeds 52100-52102) | no |
| L | 1 long solve (random state, about 100 operations; seed 52003). Tests length, memory and time; need not pass | no |
| **Go rule** | over the 7 solves above (§5.3) | — |
| **Stage S** | 10 registered short solves + 1 re-run, after G5 | yes |
| **Stage R** | 30 registered solves of random states + 1 re-run, after G5 [OPEN V3-9] | yes; items 4 and 5 |

- S2 stays dropped [OPEN V3-7; changes G-13, P-215]. S runs before R; R starts only if S has at least one pass (G-29). The final verdict of S is written to a file (`g6_combined.py --write`), its SHA-256 goes into the attempt registry, and stage R and its
  re-runs are started with that file (`--stage-s-verdict`). The start refuses a file that is edited, replaced, provisional, failed, or from another list, code or setting, and records which file it used. This shows when the file was written, not that it is true; anybody can compute stage S again from its folder.
- 100 solves in stage R remain a target of the gate text, not a plan: 27 days at quiet speed, 52 days at 1.9 times slower.
- Before stage S a few camera solves must test the new parts. They are G5-type development, are not counted here, and get their own row.

### 4.2 Unchanged from v2

Executor: the signed-off G4 controller, hold c1 (v2 §2, §3.2). Solver and planner (v2 §3.3; the "carry gate 10 mm" there holds only as the compiler measures gaps, §8, item 6); plan files of G6 seeds are made only with `s1p2_preflight.py specs`, which uses the solver rule of each stage. **That holds for lists with compiled plans only. With cameras [choice K, under P-214]:** one solver rule for all solves, made from the reading alone. It looks for a solution of at most 10 turns
within a fixed number of search steps, then for one of at most 20 turns within a second fixed number. It never stops by seconds and is never told the stage or the length of the scramble. The two numbers are set in an offline test before the first practice solve. Seeds 52000-52999, draws 752000-757999 (v2 §3.4); only 52000-52099 are in the registry
today, the rest should be added now [OPEN V3-10]. Independent re-scorer (v2 §7.5). Bitwise re-run of one trial per stage (v2 §7.6). Storage (v2 §7.8). Exact intervals (v2 §6.1).

### 4.3 Pose log [TAKEN V3-2]

The G6 adapter saves the pose of every piece at each reading, with the fingerprint of the simulated state. Separate code recomputes the cube state in two ways: from the poses and
from the joint positions. **In G6 only; G4 stays as it is.** The code is on this branch, touches no G4 frozen path, and is switched on by `pose_log: true` in the trial list.

| Result for a solve | Consequence |
|---|---|
| AGREES | the solve counts as its record says |
| **missing or incomplete** | **the solve counts as NOT solved.** The run can still become final |
| contradicts the record | not solved, and the verdict is RERUN_REQUIRED until the cause is found |

- **The reproducibility re-run keeps the log on.** It compares every array, so both runs must have it (D1).
- **Does the log change the tour?** One extra repeat in S1 part 2 runs with the log off, from its own small list (`pose_log: false`, allowed only for preparation). All other
  arrays must be equal bit for bit (`g6_pose_rescore.py --neutral`). It is not part of the re-run check, so it cannot void the run. If it differs, the log is not used until the cause is known.

## 5. Criteria, denominator and stops

### 5.1 One solve

Pass criteria as v2 §5.1, plus the pose log. Failure reasons and verdict states as v2 §5.3 and §5.4.

### 5.2 Which trials count [OPEN V3-6]

- **k of N per stage, never pooled.** N is the number of registered trials. A trial that fails, leaves no record or never starts is a failure (G-27).
- k₁ (passes on the first attempt) stands beside k, both with their interval. Item 4 may be claimed only from a first attempt. **Built:** both scorers count the attempts of each solve and must agree; the
  report names the solves in k₁. N is the same for both.
- A later block with new seeds is reported together with every earlier block. All preparation solves are reported with their number of passes.
- Rule G-24 (iv) b (substitute for a re-run trial without a record): built, reviewed twice, switched off (`g6_rerun.py:110`). Recommended: on **[OPEN V3-8]**, before the freeze.

### 5.3 Stops

| Stop | Rule | Status |
|---|---|---|
| S1 | no larger stage if more than 4.53 % of the operations in S1 part 2 fail | P-215 |
| **Go rule before the long registered solves** | count the operations begun (n) and failed (f) in all 7 preparation solves. Go only if f is not above the limit in the table | **[OPEN V3-4]**, replaces v3's "one of three long solves" |
| Before stage R | at least one pass in stage S | G-29, P-202 |
| Inside stage R | if the first 10 solves all fail, stop. The other 20 count as failures; item 5 stays open. **Built** | [OPEN V3-4] |

| Operations begun | 100 | 150 | 200 | 300 | 350 | 399 (all 7 complete) |
|---|---|---|---|---|---|---|
| Failures allowed | 2 | 3 | 4 | 5 | 6 | 7 |

The limit is the smallest number that a robot failing 1 % of its operations keeps with at least 90 % (`g6_go_rule.py`). **Minimum:** all seven solves
have a record, and together they began at least 200 operations. A failed solve without a failed operation, and a crash of our own program, count as one failure each. A solve without a record is
replaced by another preparation solve and reported. A solve that ended without a record for any reason
other than a proven outside crash (our own crash, unproven, or stopped by somebody) counts as one failure. **No go = no stage R under this plan.** Stage S alone may still be run
as a narrower result; that is fixed here, not decided after seeing the numbers.

**How good is the rule?** (`INFERENCE`: operations fail independently. The range covers all cases from "no failure ends a solve" to "every failure ends it".)

| | Good robot (1 %) wrongly stopped | Poor robot (4 %) let through | Machine time, quiet / 1.9 times slower |
|---|---|---|---|
| **Go rule: 6 short + 1 long** | **5 to 9 %** | **1 to 4 %** | 26 h / 49 h |
| v3: 1 pass in 3 long solves | 25 % | 5 % | up to 19 / 37 h |
| 1 pass in 5 long solves | 10.0 % | 8.4 % | up to 32 / 61 h |
| 1 pass in 6 long solves | 6.3 % | 10.0 % | up to 39 / 73 h |

- **One rule can do both within the time budget,** because it counts operations and not whole solves. The six short solves are needed anyway.
- **The 10-failure stop as built.** "The first 10" are the first ten of the registered list, in its order. The runner checks between two solves, never inside one. A solve counts as failed only if the
  verdict's own rules say so, or if it left no record and can never be begun again. The runner writes the stop into the attempt registry; nobody can state it by hand, and a stopped run is never
  resumed. Every verdict shows it. **Stricter readings:** a stop that the records do not bear out makes the run INVALID, and so do solves begun after ten failures. The rule cannot raise k: at that
  point k is 0, and the solves not run count as failures. It applies only to registered lists of stage R. **So that it cannot be avoided,** a registered list holds exactly one stage,
  and stage R is one list of 30 solves; any other list is refused at the start and never gets a final verdict. (If V3-9 changes the number 30, the code changes with it, before the first preparation solve.)
- **After such a stop** the re-run may pick a solve that was never run. With G-24 (iv) rule a the run then stays without a final verdict; rule b (V3-8) takes the next solve that has a record. About two re-runs in three would
  meet this case (`INFERENCE`: 20 of 30 never ran). `PROPOSAL`, not decided: switch on rule b at the freeze. It is one of the five switches and needs no new code, only its decision-log row.
- With the 10-failure stop on top, a good robot is stopped in at most about 9 % of cases. If cameras also misread one start in five, this rises to about 11 %.
- **Why 200 and not 300 operations** (the review proposed 300): if every failure ends its solve, a good robot has fewer than 300 operations in 47 % of cases and would be stopped for
  that alone. With 200 it is stopped in 9 % in all.
- If failures cluster in some solves, the review's simulation gives 9 % for the good robot and 8 % for the poor one.
- **Order of work [TAKEN V3-18].** All planned code is finished first, the camera route included (§10, step 1). Only then is the first preparation solve run, on that final code. The program refuses the
  first set while a planned change is missing.
- **Machine checks [TAKEN V3-18].** The first machine runs (§10, step 2) test the machine, not the robot. Each is announced as a machine check, before the first preparation list. They are no evidence: the
  report shows them and their crashes, the go rule never counts them, and neither their seeds nor their scrambles are used again, whatever the seed. They do not use up a set.
- **Repairs and sets [TAKEN V3-15].** A set is seven solves on one code. A repair of the code ends the set, decided or not, and starts a new one with new seeds. The text of a repair names the defect, the
  record that showed it, and the changed function; a changed comment is no repair.
  **Every further set needs the user's row (below), whatever ended the one before:** a repair, a "stop", or a set that was given up. The row quotes the SHA-256 of the result if there is one. If the set had all
  its records but no result was written, the row must say "set 1 is complete but has no result". So the approval cannot be avoided by not writing the decision. After a result, a new set also needs a
  real repair. A set without a result may end without a repair (damaged files, wrong settings), but only if the row says "without a repair". The report shows the earlier sets first.
- **The user's row [TAKEN V3-20].** It is the user's own explicit yes to that one set. The standing approval (P-214) does not count. The committed row must contain the words "explicit yes of the user to
  preparation set 2, not under P-214" (with the number of the set), and its last cell must read "APPROVED (USER DECISION yyyy-mm-dd)". The program checks both. The last row about a set counts, so a later no
  ends an earlier yes. Any other status, for example REFUSED, is a no.
- **Nothing announced is left out [TAKEN V3-19].** Every announced preparation solve must be run with its own seeds, solution and plan. The announcement
  stores the solution and the SHA-256 of the plan; the program refuses a later list that changes them. A list may be withdrawn with a reason before it starts, for example because of a wrong
  setting, but its solves must then be run in a corrected list. Until then each missing solve counts as a failure and the program gives no decision. The only other way is a row of the user for "not running
  list" with the first 12 characters of the list's SHA-256. The same seed, solution and plan give the same solve (`ASSUMPTION` until a full solve was repeated), so hiding a bad run gains nothing. If a wrong seed was announced
  and is run after all, the set has one solve more, and it counts. The report shows every announced solve and what became of it.
- **The final camera code gets its own set [TAKEN V3-18].** If the camera code changes once more after a "go" (for example at the end of G5), seven new solves are run on it. This does not count as a repair,
  is possible once, needs its own "go", and needs no row of the user.
- **Two sets help a poor robot (`INFERENCE`).** One that fails 4 % of its operations gets "go" in up to 4 % of cases with one set, and in up to about 8 % over two sets. If failures cluster, the figures are
  about 8 % and 16 %. The camera set does not raise them: it needs a second "go" after the first. Every report of the program prints this.
- **One registry, seen from outside [TAKEN V3-19].** Only the attempt registry of the repository counts. The list of a run, with every solve in it, is written into the registry before the run. The registry is
  then committed and pushed. The start refuses if the server does not hold the same registry; the push is the outside record. Every entry that was ever committed must still be there, in
  its place. If a damaged version was committed (a merge mark, a torn line), the good version is committed again. Only lines that are no entries may disappear; they stay in the history and are shown in the report.
  **G6 is run from one folder and one branch only.** If two copies both add entries and push them, the start is refused for good, because one of them would have to lose entries.
- **Short and long** are read from the turns of the solve (8 to 10, 16 to 30), not from its label. A scored start compares every program file that runs in a solve (the frozen controller included), the robot and magnet files, settings and hold with the
  result; only comments and the switches of the freeze may differ. A
  registered solve without "go" must be a ten-move scramble.
- **Weak point:** it assumes that a long solve fails at the same rate per operation as a short one. One long solve can show only a gross difference. A robot between the two (2 %) passes in
  about 4 of 10 cases.

### 5.4 Interrupted solves [RECOMMENDED V3-14, the user answers]

Written before any G6 run, after the PR3 crash; revised after the code review.

1. **What counts as an outside crash.** Only what the runner itself saw and logged when the solve ended. Either
   - the runner ended the solve itself, and its last reading was below 1 GB, or the solve had been paused for 6 hours; or
   - the worker process ended by signal 9 (the kill signal), not sent by the runner, **and in the last logged minute** the system's counter of memory kills rose, the last reading was below
     2 GB, and our worker, swap included, was not larger than 1.5 times its plan.
2. **This is an inference and every report says so:** that our worker was the victim follows from signal, time and size, not from the kernel's own record. This is enough for registered solves.
3. **Our own fault:** a solve that our runner ends at its own time limit (always, even if memory was short or the pauses were long; no such limit exists, G-32), any other crash signal (for example a segmentation fault), an exit code, an error message, or too much memory.
4. **Unproven:** everything else. That includes a runner that was killed too, and **every restart of the machine or of WSL**. A deliberate restart during a solve is our own interruption. The program
   cannot tell it from an accidental one, so both fail the solve.
5. **Consequence.** Outside crash: the solve starts again **once**, from its beginning. Own fault, unproven, or a second interruption: **that solve is failed** and never begun again. **The other
   solves go on in every case.**
6. **The interrupted attempt is never dropped.** The report lists every attempt with time, cause and sources. A solve that passes on the restart counts in k, not in k₁, and cannot carry item 4.
7. Nobody looks at the interrupted tour to decide. Whether that attempt had already failed is unknown, and the report says so. A verdict on an unfinished run is logged; evidence after that proves nothing.
8. After an outside crash the next start waits for the memory condition of §6.3. A whole run still has at most six starts (G-23).

**Why the run goes on after a crash of our own.** Ending it is not needed for honesty: the number of registered solves is fixed, the solve counts as failed, and the code cannot be changed (its hash is
pinned). Ending it would only turn unrelated solves into failures and waste up to 16 days of machine time. If our own crashes repeat, the limit of six starts ends the run.

**Two open points since the compiler is a process of its own [OPEN, part of V3-14; the user answers with question 6].** Not decided. "Today" is what the program does.

- **(a) The system kills the compiler and not the worker.** Today: our failure, no restart. The worker lives on and writes a failed start, and point 1 accepts only a killed **worker**. `INFERENCE`: during a compile this is the
  more likely of the two, because the compiler is a little larger (528 MB in run A, the worker about 513) and the system tends to take the largest.
  **Recommended: leave it so.** It is strict against us. The other way, an outside crash under the same proofs, would mean setting aside a record that already says "failed", and that is a new way to repeat a solve. It should be
  rare: the runner pauses the solve below 2 GB and ends it below 1 GB, and that is an outside crash. It takes a shortage that comes between two readings (30 seconds apart, 5 when less than 3 GB is free). The reason in the record names the signal. If it happens in a
  practice solve, the user is asked again before the freeze.
- **(b) Worker and compiler together against 1.5 times the plan.** Today: yes, both are added up, although point 1 says "our worker". So a stop at low memory can become our own fault because of the compiler.
  **Recommended: keep it so,** and write "our worker and the compiler it has started" in point 1. Both are our programs. If only the worker counted, a compiler that takes far too much would be called an outside crash.
  The room is enough: a short solve may use 1,504 MiB; both together need about 1,041. In a long solve 2,226 are allowed, more than the worker at the start and the compiler at its own limit of 1,500 MB. The compiler's memory for a long plan is not measured yet (`G6_LONG_PLANS_2026-12-26.md`).

Code: `g6_interruptions.py`, wired into the runner, the integrity check, the verdict and the re-scorer. **Every resume is still refused (`RESUME_ENABLED = False`)** until the conditions of the review are met.

### 5.5 A crash of the reproducibility re-run [RECOMMENDED V3-17, the user answers]

If the re-run itself crashes, it is started again once, but only after a proven outside crash (§5.4). Otherwise the run is final and says **"not reproduced"**: its count stands, reproducibility was not shown,
and no further re-run is allowed. A stage S that is not reproduced does not open stage R (G-29 asks for a reproduced one).

## 6. Machine time

### 6.1 All stages in one table

`INFERENCE`. 980 simulated seconds per short solve, 1,942 per long solve. Quiet = 0.0837 simulated seconds per second; the PR2 tours ran at 0.061. One tour at a time.

| Step | Quiet speed | 1.9 times slower |
|---|---|---|
| One short solve / one long solve | 3.3 h / 6.4 h | 6.2 h / 12.2 h |
| S1 part 2: 3 short + 2 repeats | 16 h | 31 h |
| P: 3 short | 10 h | 19 h |
| L: 1 long | 6 h | 12 h |
| **Preparation together** | **32 h (1.4 days)** | **62 h (2.6 days)** |
| Stage S: 10 + 1 re-run | 36 h (1.5 days) | 68 h (2.8 days) |
| Stage R: 30 + 1 re-run | 200 h (8.3 days) | 380 h (15.8 days) |
| **Registered runs together** | **236 h (9.8 days)** | **448 h (18.6 days)** |
| **Everything** | **268 h (11.2 days)** | **509 h (21.2 days)** |
| Saved if the first 10 long solves fail | 129 h | 245 h |

**Compiling comes on top** (24.2 to 32.2 CPU-seconds per operation; not measured on a busy machine):

| Plans | CPU-hours |
|---|---|
| S1 part 1: 10 short + 2 long | 4.7 to 6.3 |
| Preparation: 6 short + 1 long | 2.7 to 3.6 |
| Stage S: 10 | 3.4 to 4.5 |
| Stage R: 30 | 20.0 to 26.7 |
| **Together** | **30.9 to 41.1** |

**With cameras no registered plan exists before its solve** (§3.2). The two lines for stages S and R then hold for compiling **during the run**, while the simulation waits. That lengthens the registered runs by 23 to
31 h at quiet speed.

**Not in these tables:** all G4 work; G5 (its draft names 115 to 151 h for the closed-loop runs alone); the camera development solves before stage S; pictures, readings and the extra arm
moves for the second view; waiting for memory; restarts.

### 6.2 Caps [OPEN V3-5]

- A slow machine must not turn into failed solves. Block cap = number of trials × (solve + compiling) at 1.9 times slower: **71 h for stage S, 418 h for stage R**, to be recomputed from measured times.
- S1 part 2 and L together 60 h (G-11): they need 43 h at 1.9 times slower (with cameras about 50 h, compiling included). They are four lists (S1, two repeats, L) and the runner counts each by itself; the hours are added up by hand before each start. **P: 20 h.** Compile caps: 9 CPU-h for S1, 9 for preparation, 40 for the registered plans (with cameras: for all compiling during the registered runs).
  One list has one cap and one mark: P, S1 part 2 and the long solve 52003 each get a list of their own. Marks: 19 h for short, 37 h for long solves.
- Logged memory pauses do not count against a cap.
- If a cap still stops the run, never-started trials stay failures in k of N, and passes over started trials are reported beside it with the reason "machine time". **Built:** the count is always shown, but
  without a rate or an interval, and the report says that k of N is the result (the stricter reading). A stop for another reason is shown under its own name.
- **A solve that takes too long (G-32: a, recommended and covered by P-214; in force once its row is on `main`):** it is only marked; no program ends it. A person may end it only after three times its expected time on a slow machine (19 h short, 37 h long) and without
  looking at its results. It then counts as failed ("unproven"), is never repeated, and the run goes on. Before ending it, the person writes down the solve, its start, the time used and that no result was looked at.
  Reasons: the tour program has no open-ended loop, no hanging tour is known, and every automatic limit is a new way to fail a good solve. Steps and rejected alternatives: `G6_TWO_DECISIONS_G32_G9.md`. Nobody can check that no result was looked at; the rule rests on trust. A re-run ended by hand is "not reproduced" for good, so stage R could
  never start: not without the user. A bad preparation solve ended by hand counts as one failure, however many operations had failed; it stays visible, and the user sees it before a "go" is used.

### 6.3 Memory and running beside another program

**Beside the user's other project [OPEN V3-3]:** `FACT`: P-201 (3) allows one MuJoCo job at a time; P-218 makes an exception for PR3 only. Recommended: the same exception for G6. No second job
of **this** project runs beside a solve, tests of our own agents included. Times are planned for 1.9 times slower. `s1_compile.sh` and S-8 of the S1 plan are reworded to match.

**Memory [RECOMMENDED V3-14, the user answers]:** `FACT`: five minutes before PR3 broke off, 343 MB were available and falling fast. The old check (2 GB, only before a tour) could not help.

| When | Rule |
|---|---|
| **Before** a solve | at least 6 GB available, stable for 10 minutes (as for PR3's start 3). Otherwise wait, up to 6 hours |
| **During** a solve, every 30 s, every 5 s below 3 GB | one line logged: available memory, free swap, the counter of memory kills, and the size of our worker with swap. The lines are chained by hash, and the last hash goes into the attempt registry when the solve ends. Below 2 GB: the solve is paused; simulated time stands still and nothing is lost. It goes on when 6 GB are free again. The guarded process that compiles in a camera solve is counted, paused and ended with the worker; what that means for "our own fault": §5.4, points a and b |
| Below 1 GB, or paused for 6 hours | the runner ends its own solve before the system does. This counts as an outside crash (§5.4) |

`INFERENCE`: a long solve needs 1.0 to 1.5 GB. Pausing stops only our own growth; if the other program takes everything within seconds, the system may still kill us.
`ASSUMPTION`: a pause does not change the result. No criterion uses wall time.

## 7. How likely is success? (`INFERENCE`; no claim rests on it)

**Overtaken (2026-12-31):** the table counts tours of a robot that is no longer used, and every operation alike. With the 20 tours of the robot that aims (one late half turn failed, tour 887114): a short solve passes with at least 66 %, a long one of 19 turns with at least 44 %, of 20 turns with at least 41 % (one rate for all, one-sided 95 %); the means with a rate for each kind are 64 to 77 %, 38 to 54 % and 32 to 48 %. **Beside every one of these numbers belongs what still fits:** for a long solve of 20 turns the best guess lies between 1 in 3 and 3 in 4, depending on how one counts, and anything from about 1 in 10 to 19 in 20 still fits; for 19 turns 11 to 96 %, for a short solve 39 to 98 % (best guess between 2 in 3 and 17 in 20); all this only if late turns get no worse. Read section 3 of `experiments/D69_g6_after_round4/G6_AFTER_ROUND4.md` with its limits before quoting any of these.

| Moment | Failure rate at most (one-sided 95 %) | Short solve passes with at least | Long solve passes with at least |
|---|---|---|---|
| today (0 of 141) | 2.10 % | 34.4 % | 12.2 % |
| after a PR3 pass (0 of about 282) | 1.06 % | 58.6 % | 34.9 % |
| **when G6 may start: PR3 and 20 clean scored tours (0 of about 846)** | **0.35 %** | **83.7 %** | **70.4 %** |

- **G6 may never start:** PR3 and the 20 clean tours both pass with only 14 % (uniform prior) or 38 % (Jeffreys prior), seen from today. The crash changes nothing here.
- **With cameras multiply by the share of starts that are read correctly.** G5's development value is 63 of 66 with two views; G5's own pass line asks for a lower limit of 80 %.
- Against: in D10 the one-layer hold was the worse one (4 of 64 against 2 of 52); PR2's largest core rotation was 1.56° against a limit of 2.0°; no tour was ever longer than 32 operations.
- Quoting rule (U-3, P-215): the one-sided limit first, then the ranges for both priors, never a single figure. Name the moment.

## 8. Corrections to v2 and v3

1. The executor never receives X; v2 §3.5 says it does. `recolour.py` said so too and is corrected.
2. `s1_compile.sh:64` checks the PR2 marker file. It must check the G4 sign-off. Until then the launcher is not used.
3. v2 §7.6 cites `g6_rerun.py:91` and `:92`; correct are 97 and 98.
4. v3 §4.3 made the only re-run without the pose log; that would have voided the run. v3 §5.3's S3b rule is replaced. v3 §3 ticked item 5 after 10 of 30 solves.
5. `POSE_LOG_PATCH/README.md` said that G4 needs no decision before the freeze. It needs one (§2). `N1_ROUTES_TO_A_G6_PASS.md` proposed two processes; withdrawn (§3.3).
6. **"Carry gate 10 mm" (v2 §2, planner and compiler) and the 15 mm for transits are limits of the compiler's own measuring, not real gaps** (P-239). It can miss near misses: a real 10.3 mm was read as 16.3 mm. Collisions are found. No verdict of G6 reads a gap.
   [PROPOSED] `gap_check.py` measures all plans again; every result is reported, none is used to choose a cube or a plan (`GAP_RULE_PROPOSAL_2026-12-24.md`).

## 9. Decisions

| Id | Question | State |
|---|---|---|
| **V3-1** | route: stickers on a visual model, planning only from a reading, registered runs after G5, one simulation | recommended; **the user answers** (question 4). Before the first practice solve; changes G-1 (P-215) and later the statement of G-31 |
| **V3-2** | pose log in G6 only; missing or incomplete = not solved | taken, to be logged |
| **V3-3** | may G6 run beside the other project? | open; recommended: yes, as §6.3. Before S1 |
| **V3-4** | go rule and 10-failure stop | open; recommended: both. Before the first preparation solve |
| **V3-5** | caps for 1.9 times slower; compile caps | open; recommended: yes. Before the freeze |
| **V3-6** | k₁ beside k; item 4 only from a first attempt | open; recommended: yes. Before the freeze |
| **V3-7** | drop S2, 2 long plans in S1 (changes G-13, P-215) | open; recommended: yes. Before S1 |
| **V3-8** | switch on G-24 (iv) b | open; recommended: yes. Before the freeze |
| **V3-9** | 10 short and 30 long registered solves | open; confirm with measured times. Before the freeze |
| **V3-10** | reserve seeds 52100-52999 | open; recommended: now. Entered as "reserved" on this branch, which only blocks other uses |
| **V3-11** | PR3 fails or is abandoned | open; recommended: nothing runs, G4's scope is decided first |
| **V3-12** | G4's cube states are labels: accept with one sentence, or add the log to `run.py` | open; recommended: the sentence. **Before the G4 freeze** |
| **V3-13** | item 5 only after all registered solves of its stage | taken, to be logged |
| **V3-14** | memory rule; one restart after an outside crash as defined in §5.4; a restart of WSL fails the solve; the proof is an inference and is named so | recommended; **the user answers** (question 6), together with the two open points a and b of §5.4 (the system kills the compiler; worker and compiler counted together). The numbers 6, 3, 2 and 1 GB are my proposal |
| **V3-15** | a repair starts a new set of seven; every further set needs the user's row; earlier sets reported first | taken, to be logged after PR3 |
| **V3-16** | a preparation solve ended by signal 15 or by any stop of ours counts as a failure unless an outside crash is proven | taken, to be logged |
| **V3-17** | a crashed re-run: once again after a proven outside crash, otherwise final and "not reproduced" | recommended; **the user answers** (question 6) |
| **V3-18** | all planned code before the first preparation solve; machine checks are not evidence; the final camera code gets its own set, not counted as a repair | taken, to be logged |
| **V3-19** | every run is announced, committed and pushed before it starts; every announced solve is run, or the user's row says why not | taken, to be logged |
| **V3-20** | the user's row is his own explicit yes for that set, in fixed words; P-214 does not count | taken, to be logged |

**Waiting for others, as in v2 §9:** G-33, W-1 to W-3, and one approval row for each machine run. **Covered by P-214, row not yet in the log:** G-32 (a, mark only) and G-9 (a, 3 retries).

## 10. Still to be built or shown

In this order:

1. **Finish all planned code.** The list is `PLANNED` in `g6_go.py`. "True" there means built and tested, not reviewed. Built are the items marked so:
   - k₁ (passes on a first attempt) beside k: **built**
   - passes over started trials beside k of N: **built**
   - the stop of stage R after 10 failures: **built**
   - the corrected wording in `recolour.py`: **built**
   - three more files on the pinned list (v2 §10, item 7), `g6_compile.py`, `s1_compile.sh` and `run_logged.sh`: **built**. Every manifest now holds their SHA-256, and a run whose files differ is INVALID.
     In a shell file even a changed comment counts as a change (the stricter reading). No compile was started
   - the G4 scope words and the signed-off thresholds in every verdict (v2 §10, item 9); waits for G4's outcome
   - the status of the registered seeds in `seed_audit.py`: **built**. Seeds 52100-52199 (more preparation solves) and 52200-52999 (registered solves) and their draws are entered as "reserved", and this
     status is final: it says who holds the numbers and approves no run (the stricter reading). A run is opened by its decision-log row and its registered list, so nothing in this file changes at the
     freeze. The list builder (`s1_trial_list.py`) accepts exactly the preparation seeds of §4.1 (52000-52003, 52100-52102), and only if a committed decision-log row, named by its number, approves
     exactly the seeds of that list in the words "preparation seeds 52000, 52001, 52002". The status "reserved" alone is never an approval. The machine checks of step 2 use
     **seed 52010** (one short solve) with a row of its own in the words "machine-check seeds 52010". Every such number may appear in the decision log only once, and the row must end with the cell "APPROVED (USER DECISION yyyy-mm-dd)": the user's own yes to that list. The standing approval
     (P-214), a condition, or a missing last cell is refused for every run
2. **Machine checks, after the G4 sign-off and with an approval row** (§5.3; no evidence, never counted), all with the same short solve, seed 52010, in three lists (with the log, without it, with a pause): the pose log against a real tour (names, joint addresses, bit identity), and a paused tour against the
   same tour without a pause, bit for bit. `REAL_EXECUTION_ENABLED` is switched on for them.
3. **`RESUME_ENABLED` is switched on,** if the paused tour was identical. It stays off until then.
4. **A check of the final code by the reviewer.**
5. **The preparation set** on that code, then the go rule. If the camera code changes after the "go": its own set first (§5.3).
6. **The freeze:** `G6_FROZEN`, `REGISTERED_LIST_SHA256` and `NO_RECORD_RERUN_RULE` are set. A registered list that is not pinned, or a start while `RESUME_ENABLED` is off, is refused before the list is used up. The program does not count these five switches, or comments, as a change of the code.

Everything listed in v2 §10 that is not named here belongs to step 1 if it is code. **Consequence (`INFERENCE`):** the preparation solves now wait for the camera route, and so for G5's work on it.

## 11. Limits to be stated with any result

As v2 §12. In addition: simulation only; the scramble is shown by colour, not made by hand or robot; observed at the start and the end only; the clock stands still during planning; one-layer
receives only; both scorers and the pose check were written by the same team; the poses come from the simulator itself; the time figures come from a shared laptop.
