# D63: the tour that pauses, takes pictures and gets its plan in the middle

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. Work items W-6, W-14 and W-15 of G5's plan (v2.1 §10); G6 waits for the same tour. **On paper and tested with stand-ins only. Nothing here has run with MuJoCo, and it is switched off** (`pausing_source.ENABLED = False`). No file of G4 was changed.
Line numbers: commit `49cac47f` (round 3). ST = `D28_g4_planner/seq_tour.py`, HO = `D26_handoff_pilot/handoff.py`, SG = `D26_handoff_pilot/signals.py`, TA = `D18_two_arm_m7/two_arm.py`, CP = `D28_g4_planner/compile.py`, RUN = `E9_scored_g4/run.py`. Everything is a `PROPOSAL` unless marked.

## What changed after the review (08bb08b1)

| Finding | Repair | Where |
|---|---|---|
| **P2, high:** a plan for another state was carried out | the plan is checked against the state the tour is in before anything moves (section 1, "The check on entry"). Plan, hash, reading and solver's record stand in the tour's record | `pause.py`, `whereabouts.py` |
| P1: the magnets' list of neighbours and more was not looked at | before and after now cover magnets, simulator's wrapper, model, all samples, the whole trace and the callback itself. **A forward calculation in this process is found even on a copy**, because it calls the magnets. The toy has such a list; disturbing it alone gives another tour | `pause.py`, `toy_world.py` |
| P3: a failure in the pause lost the tour | failure, time limit, endless pauses: SAFE_STOP with whole record and a named outcome | `pause.py` |
| P4: the record did not name the program | `program`: own name, own hash, hash of `pause.py`, G4's blob; `pauses`: each with times and outcome. The module no longer calls itself `seq_tour.py` | `pausing_source.py` |
| P5: no fault after the pause | the fault's checks are made again when operations arrive; a fault can also be asked for as "the second turn after the pause" | both |
| P6: every stored record would have differed | the runner's own fields are free. **Also found:** a stored record with ten or more handoffs would have differed because its keys are texts | `same_tour.py` |
| P7: a pause while arm B holds the cube | refused before anything is asked; the safe stop names the holder | `pause.py` |

All 14 expected failures are ordinary tests now; only their marks were removed. **Corrected here openly:** a G5 tour has about 33 operations, not 46 (section 8). Two of my own tests expect something else than before: a plan that is not compiled, and one that begins elsewhere, now end in the pause's own safe stop instead of an exception or G4's start guard.

**After the second look (`2089c715`), made by somebody else than the author of D63, not reviewed:** T1 to T3 are repaired in `proof_tour.py` and the run card; `pause.py` and `pausing_source.py` are unchanged. A tour that ends early leaves record, trace and signals so far; lock, memory, other runs, files, libraries and the user's row are checked before a start; a start test comes first.
The three expected failures are ordinary tests; in the reviewer's set-up one line was added that skips the new questions before a start. New tests: `test_d63_proof_tour.py`. T4 is open (section 7), T5 stands in the run card.

**After the second reading of the version that aims (2027-01-01):** each pause names what the angle table does not know; a judge's check for the angles of a paused tour; a disturbed tour keeps its record; a rule for second plans that begin with a half turn is prepared, off, and the user's to decide. `REPAIRS_2027-01-01.md`; the page on aiming: `AIMING_2026-12-31.md`.

## 0. In short

1. **The simulation simply is not stepped while the plan is made.** Then nothing can move, and a tour that pauses is the same tour bit for bit, if the pause touches nothing. The danger lies in the work done meanwhile, not in the waiting.
2. **The change to G4's tour is small:** eight replacements, 36 lines more. They can live in a version with its own name; G4's file stays as it is, before and after the freeze.
3. **G4's own text of the tour runs on a toy without MuJoCo.** There a pause at every place of four made-up plans gives the same commands, noise, trace and record. 193 tests pass.
4. **W-14 needs no change to a frozen file either.** A plan that ends in the start grasp was found for 100 of 100 made-up three-turn parts. It costs about 6 operations more (19.3 instead of 13.4). **New:** arm B's last joint must be turned back too; otherwise the second plan can drive it past 180 degrees.
5. **The real proof needs one tour of about 2.2 hours, not two:** the old side is already stored. `RUN_CARD_PROOF_TOUR.md`.
6. **This is G5's and G6's version of the tour, "the G4 controller with a pause". It is another program than the one G4 is judged with**, and its records, claims and plans must say so.
7. **S7 and S8b together need about 135 to 170 machine-hours, up to 85 more for replaced tours; on a slow machine up to about 290 in all** (section 8). The 105 to 151 in question 2 are too low.

## 1. What is needed

### Where the tour stops

| | G6 | G5 (S8b) |
|---|---|---|
| Before the pause | the start, 0.5 s of rest and the tare (phase H0, ST 1116) | the hidden part: three turns from a plan compiled beforehand |
| First pause | before the first operation | after the last operation of the hidden part |
| If the first view is not enough | one carry of the whole cube (compiled beforehand), second pause | the same |
| Then | the whole solve | as a rule three turns, which undo the three hidden ones (the solver may use up to six) |
| At the end | pictures of the solved cube: a pause after which nothing follows | the same, or the monitor's last check |

### What stands still

`FACT`: simulated time advances only in `ctrl_step` (TA 588-598), which every phase reaches through `h.step` (HO 166-187). If nobody calls it, all of this stays as it is:

| Kept where | What |
|---|---|
| simulator's data | time, positions, speeds, commands, warm start of the solver, and values that the controllers read without a new calculation: poses, sensors, forces, contacts |
| arm B's controller | target, integrals, null-space posture, commanded roll (TA 451-476) |
| noise | the monitor's generator (SG 93) and the turn's (TA 457). There are no others in the tour |
| tour | estimates of the cube in both grippers (`cin`, ST 455), counters of retries and rules (ST 321), expected state (ST 981), names of phases (`HO.PHASES`, one list for the process) |
| **magnets** (new) | the list of near pairs and the place where it was made (`magnets.py` 619-631). The force does not depend on it, but the order of the sum does, and so the last bits |
| global settings | `TA.K_P`, `TA.OPEN_MIDTURN`, and the callback of the magnets |

**One trap, `FACT`:** the callback of the magnets is one for the whole process. Making any robot model takes it away (HO 206, 218: it is put back at once). A compiler, reader or renderer in the tour's process would do that, or leave another warm start behind. **Even `mj_forward` on a copy calls the magnets and can renew their list. Rule: no forward calculation in this process, not even on a copy** (section 5).

### How long

`INFERENCE`: reading 1 to 3 s per view; solver mostly seconds, once 122 s; planner under 2 s; **compiler about 45 s for each operation** (round 3): about 20 minutes for six turns (G5), 71 minutes for a whole solve (G6). During this time the simulated clock stands still. A real robot could not do that; the claim has to say so (G6 draft §3.5 does).

### What the arms hold

- Arm A holds the cube at the centre, closed, as after every receive or turn. Arm B stands open at its pre-grasp 40 mm beside the cube, or 100 mm higher after a carry.
- Before the pause the tour has rested: 0.5 s (H0), 0.3 to 0.5 s after a turn, 1.0 s after a receive (R6) or a carry.
- *Not known:* whether arm B at its pre-grasp hides stickers. That is a question for the camera work.

### The second view

The carry is an ordinary operation with a plan compiled beforehand from the start posture; the grasp after it is `n+z:y-y`. Two things follow:
1. The next plan begins where arm A stands now. `FACT`: `Compiler.compile` always begins at the start posture (CP 582). Solution without changing it: section 2.
2. **Look-ahead, `FACT`:** after a carry the tour looks at the NEXT operation: only if that is not a receive by arm B does B come down again (ST 1147-1148). At the pause nobody knows it yet. So the plan is asked for exactly there: the cube has been carried, arm B still waits above. Without this the tour differs from the one without a pause (tested).

### How the plan comes in

The plan's list gets an operation "pause". When the tour reaches it, the pause asks for the rest and puts it into the list **at its place**. The loop (ST 1126) goes on in the same list, so every number of an operation, every phase name and every index in the record is that of the whole plan. No plan: SAFE_STOP, state KNOWN, arm A holds, and it is not asked again.

### The check on entry (new)

Before anything moves, in this order; each failure is a safe stop with its own reason:

| Checked | Against |
|---|---|
| operations carried out so far | the steps the pause was told; arm A must hold the cube. Checked before anything is asked |
| ticket | the random number of this very pause |
| reading | its hash must be the one named in the plan |
| turns | must be the solver's, and must solve the state that was read (`cube_logic`) |
| steps of the plan | begin with holder, grasp, orientation of the cube and roll of arm B as the steps before left them; arm B's last joint never past 180 degrees |
| operations | each must be that of its step, and complete: all postures there, all numbers finite |
| arm A | commanded joints within 0.2 rad of the plan's first posture; a whole turn more is another posture |
| arm B | start posture in the plan's branch (G4's own check, ST 831-838) |
| injected fault | G4's own checks (ST 297-302) |

**Not checked, on purpose:** whether the reading is true. The tour's process knows the hidden turns, but may not use them. The record holds both, so the audit sees it.

| Outcome | Tour |
|---|---|
| `PLAN`, `PICTURES_ONLY` | goes on |
| `NO_PLAN`, `MISFIT`, `FAILED`, `TIME_LIMIT`, `TOO_MANY` (more than three pauses in a row), `NOT_HERE` | SAFE_STOP, state KNOWN, whole record |
| `NOT_STILL` | exception that carries the record: the tour was disturbed and is no result |

The time limit belongs to the runner (`seconds`); no value is proposed. It must be longer than compiling: 5 to 10 minutes for G5, up to 71 for G6. **Processes that are still at work when it ends must be stopped by the caller** (`ask`); the pause cannot do that.

### Back into the start grasp

Why: `FACT`: G4's planner and compiler know one start only: grasp `n-x:y+y`, the cube turned U to +x, arm A at one posture (CP 582), arm B with its pads on y. At run time the start guard stops the tour if arm A stands more than 0.2 rad away (ST 126, 149). The planner looks for the cheapest way to make the turns and does not care where it ends (`planner.py` 72, 85).

So the hidden part must end with **four** things as at the start:

| | Why | Where it is demanded |
|---|---|---|
| grasp and turn of the cube | the planner's start state | `return_home.py`, own search over the same allowed steps |
| arm A's posture, without a whole turn more | the compiler's start; whole turns use up the joint's range | `compile_ends.py`: an end elsewhere is a dead end and the search goes on. `FACT`: the compiler already offers the start posture whenever arm A comes back into this grasp (CP 298-305) |
| **arm B's last joint** (new) | it rolls 90 degrees each time its pads change between y and z, never back; only a turn undoes it (ST 659-675). The compiler does not know about it | `return_home.py`, `unrolled=True` |
| arm B at its pre-grasp | the first operation begins there | every receive by A and every turn end so |

`results/return_home_2026-12-24.json`, 100 made-up three-turn parts (`FACT`, planner only):

| Goal | Operations, mean (most) | Handoffs | Carries | Arm B rolled at the end |
|---|---|---|---|---|
| G4's: anywhere | 13.4 (19) | 8.1 | 2.3 | never |
| start grasp | 17.8 (25) | 11.1 | 3.7 | in 48 of 100, by 90 or 180 degrees |
| **start grasp, arm B unrolled** | **19.3 (32)** | 12.0 | 4.4 | never |

With the second goal the roll of hidden part and second plan together passes 180 degrees in some tours (tested); D61 found 357.3 degrees commanded at 180 already. ~~Two parts together are then about 46 operations, about 1.7 times a G4 tour.~~ Corrected: about 33 (at most 42 in 100), 1.2 times a G4 tour, because three hidden turns are undone by at most three (section 8).

**To decide before seeds are drawn:** 4 of 100 hidden parts are longer than 25 operations. `PROPOSAL`: draw again above 25, with the rule written down beforehand; short enough that a hidden part is never longer than a typical G4 tour.

With both parts, arm B's last joint is commanded to at most 356.6 degrees (review); 3.4 degrees remain, as in G4.

## 2. The smallest change

| Part | Needed | How | G4 file touched? |
|---|---|---|---|
| **ST** the tour | 1. the pause's place in the loop (1126-1129). 2. The question after a carry (1092, 1147-1148). 3. The check of arm B's start posture for sideways turns again after the pause (831-838). 4. variables for pause and program (103). 5. the checks of a fault (297-302). 6. the fields of the record | **openly named version** `seq_tour_pausing`: `pausing_source.py` takes G4's text, checks its hash and makes eight replacements. Taking them back gives G4's file byte for byte (tested) | no |
| **HO**, **SG**, **TA** | nothing | - | no |
| **CP** the compiler | another start (after the second view); a demanded end (hidden part) | `compile_ends.py`: a class of its own on top of G4's. The search is G4's | no |
| **planner** | a plan that ends at the start | `return_home.py` | no |
| **RUN** G4's runner | nothing. G5 and G6 have their own. `scored_tour` (ST 1251-1269) is the same entry for the new version | the G5/G6 worker loads the new version and sets its pause | no |
| **record** | `ops` is the whole list after the pause. `plan`, `plan_meta`, `moves` name the first part only | `program` and `pauses` hold the rest: which version, each pause with times, outcome, plan, hashes, reading and solver's record | no |

**Why not a silent hook in `seq_tour.py`?** Four inert lines there would be shorter, but:

| Rule | Before G4's freeze | After the freeze, before the sign-off | After the sign-off |
|---|---|---|---|
| a change to a controller file (41 paths, P-201 (1)) | **voids round 3** as pilot of record (P-210 (2)), even if inert | the scored run refuses to start: the frozen paths must not differ (RUN 764); the zero-difference baseline is round 3's launch commit (P-212 (5)) | possible, but then G4's result and its file no longer fit together |
| a new file outside the lists | allowed; nothing compares it | allowed | allowed |

So the version with its own name is right **in every phase**. Its price: G5 and G6 must say "the G4 controller with a pause", name both hashes, and show section 3. It reads G4's file, so a change there stops it at once ("must be looked at again").

**What the pause changes in the record besides** (`FACT`, found by the test): if the very first operation is a carry, two audit numbers differ (`cinA_t0_minus_plan_nominal_mm`, stage 0), because a carry's nominal pose is its END (CP 636). No command depends on it.

## 3. The main test: a pause that changes nothing

**Claim to prove:** a tour that pauses and then gets the plan it would have had anyway is bit-identical to the same tour without a pause.

### With stand-ins (done)

`toy_world.py` replaces MuJoCo and the arm. **What runs on it is G4's own text** of ST, HO and SG. The toy magnifies the smallest disturbance: one step, one drawn random number or one forward calculation more changes all later numbers.

| Test | Result |
|---|---|
| the new version without a pause against G4's text, four plans | same commands of every step, same trace, signals and record |
| a pause at each place of each plan (28 places) | the same |
| a pause before EVERY operation and at the end, in one tour | the same |
| the place after a carry without its own edit | another tour: the edit is needed |
| 17 disturbances during the pause: a forward calculation on a copy, another callback, a step, a draw from either generator, a forward calculation on the live data, a joint, a command, a target, an integral, the roll, a sensor value, the callback, the stiffness, the phase, a counter | each stops the tour with an error |
| four of them with that check blind | the comparison sees them as well |
| only the order in which the magnets' forces are added is changed | another tour |
| hidden part, reading, solver's record, plan: a whole G5 tour, and G6's second view with two pauses | solved cube, whole record |
| 14 plans that do not fit; 5 kinds of failure; 3 kinds of waiting too long | safe stop, nothing moved |
| no plan; a plan that is not compiled; a pause nobody answers; a first part that ends elsewhere | safe stop; safe stop; error; safe stop |

It shows that the logic does not notice a pause. **It shows nothing about MuJoCo.**

### With MuJoCo (one tour, after G4's freeze)

`RUN_CARD_PROOF_TOUR.md`, `proof_tour.py`: tour s28163 of round 3 again, with a pause **before every operation**, each time giving back the stored operation. Trace, signals and record are compared with the stored ones, bit for bit. A second tour then does the real work in the pauses (pictures, reader, compiler, each in its own process). `FACT`: a replay of a G4 tour repeats it bit for bit (D41).

**What must be looked at before and after each pause** (`pause.py`, `controller_state` and `physics_state`): the full integration state of MuJoCo (`mjSTATE_INTEGRATION`: with warm start, commands, applied forces, equality switches), the derived arrays that controllers read (xpos, xmat, site_xmat, sensordata, actuator_force, cvel, contacts), every number, array and generator of arm, wrapper, monitor, magnets, simulator's wrapper and model (found by going through the objects, so a new one is not forgotten; what cannot be opened is listed), and the
global settings with the callback. Any difference stops the tour. *Still to check with MuJoCo at hand:* the list of names in `proof_tour.py`. **Not covered by it:** the local variables of `run` (`cin`, `ctl`, `expect`); nothing outside the function can reach them.

Nothing has to be **saved** for the pause itself, because the process waits. A tour that is killed while it waits is lost and begins again; the reading stays logged and is not made twice (G6 design §6).

## 4. Both ways of G4

| Part | Way I (as round 3) | Way II: repair P | Way II: narrower joints and slower way back |
|---|---|---|---|
| eight edits in ST | fit | **fit too:** each fits exactly once in D57's version with P's 20 lines, and undoing them gives its text back (`FACT`, tried) | S puts another function into `tt_move` (867-875), none of the edits is there (`INFERENCE`: they fit) |
| pinned hash of ST | as now | new; the edits are to be read again | new |
| toy test | as now | the toy lacks what P's hooks call; with P off nothing changes | another turn function in the toy |
| `return_home.py` | as now | as now | as now: no step is lost (D62: all stored solutions lie inside) |
| `compile_ends.py` | as now | as now | as now; another start posture, new plans |
| the tour of section 3 | against a round-3 record | against a record **with** P | against a record of the new model |
| pause | as now | P's pressing belongs to the turn after the pause. Pictures show the cube before it, perhaps 1 degree crooked | as now |

**Nothing here has to wait for the choice between the ways. Only the hash and the real tour do.**

## 5. The guarded processes

| Process | When | Knows | The simulation meanwhile |
|---|---|---|---|
| **renderer** (simulation side, not guarded) | at each pause, first | poses copied from the tour; for G6 also the painted colours | waits |
| **reader** (guarded, `g6_guard.py` on `g6-guarded-process`) | after the pictures | request, pictures; the calibration as a pinned file | waits |
| **solver and planner** (same guard, new process) | after the reading is logged | the reading | waits |
| **compiler** (second guard, not built) | after the plan | the plan; start posture, and it needs MuJoCo | waits, 20 to 70 minutes |

- **All four are other processes**, because of the callback and the warm start (section 1). The tour's process only waits for bytes.
- One after the other, so at most two processes are big at a time: the tour (0.65 to 1.1 GB) and the compiler (about 0.7 GB).
- Order inside the pause: state before, copy the poses, pictures, reading, log the reading, plan, compile, state after, put the operations in. In `Pause` all of this is the one function `ask`. G6's `session.look` and `session.plan` (`g6_camera_g5.py`) fit into it: `look` returning False means "give me the carry and another pause".
- The hidden part of a G5 tour is known to the tour's process, never to `ask`, which now gets a random ticket and the time limit only. Time and step count depend on the hidden turns; they stand in the log.

## 6. Work packages

*Guesses*; hours of work, not of waiting.

| No. | Package | Hours | Needs | State |
|---|---|---|---|---|
| 1 | the version with a pause, the pause, the toy, the main test | - | nothing | **written, switched off** |
| 2 | a plan that ends at the start (`return_home.py`) | - | nothing | **written**, checked with D61's independent check |
| 3 | the compiler with another start and end (`compile_ends.py`) | - | nothing | **written**, tested on G4's own search with made-up geometry |
| 4 | independent review of 1 to 3 | 3 to 5 | nothing | done (08bb08b1); repairs made; **a second look at them is open, next** |
| 5 | check the list of names for MuJoCo's data (written in `proof_tour.py`), copy of the poses for the renderer | 3 to 5 | MuJoCo, a free machine | open |
| 6 | three hidden parts compiled with package 3 | 1, and 45 min of computing | MuJoCo | open. Shows whether an end at the start posture is found |
| 7 | the tour of section 3, step 2 | 2, and 2.3 h of computing | G4's freeze; 4 and 5 | open |
| 8 | `ask` for G6 and G5: renderer, guard, compiler's guard | 10 to 15 | merges of the G6 design §7 | open |
| 9 | the same tour with the real work in the pauses | 2, and 3 to 4 h | 7, 8 | open |
| 10 | injected faults (W-13), monitor's hook, D59's record | 10 to 20 | 7 | open |

Packages 4 and 6 could begin before G4's freeze: they touch no G4 file. Package 6 needs MuJoCo and a free machine.

## 7. Open, and not checked

1. **Nothing has run with MuJoCo.** The toy has no physics.
2. Whether the compiler finds an end at the start posture for most hidden parts. If not, the second plan would have to be compiled from wherever arm A stands, which `compile_ends.py` also allows.
3. A hidden part of 19 operations raises the risk of a stop before the reading: at most 32 operations against 25 to 33 in a whole G4 tour.
4. The seed guard (ST 90, 279) accepts G5's and G6's seeds only through `scored_tour` inside a runner's worker; not tried.
5. The toy test compares G4's text of today. After the freeze it must run again with the frozen file.
6. D51's, D57's and G4's own tests were not run.
7. Whether arm A's tolerances on entry fit real data. The proof tour shows it.
8. A tour that is disturbed ends in an exception with the record attached; G5's and G6's runners must store it. ~~`proof_tour.write_broken` shows how:~~ since 2027-01-01 `keep.tour` does it, and `REPAIRS_2027-01-01.md` section 4 says what the runner has to do: record, trace and signals so far, each by itself, before the error goes on.
9. From the second look, not repaired: T4. `DATA` lacks two parts of MuJoCo's integration state (`history`, a plastic state) that are probably empty here.

## 8. Machine time of S7 and S8b (new)

`s8b_hours.py`, `results/s8b_hours_2026-12-24.json`; `INFERENCE`. **From what:** simulated seconds of a turn (22.2), a handoff (20.7) and a carry (9.0) in the ten tours of round 3 (this gives each of them to within -6.5 to +3.0 %); 100 made-up hidden parts that end at the start, and G4's plan for undoing them; 15.9 to 17.6 s of computing for each simulated second (means of G4's three pilots); compiling 24 to 45 s per operation; 0.1 h per tour for pictures.

| | Operations | Simulated | Hours each, with compiling and pictures |
|---|---|---|---|
| round 3 | 27.5 | 532 s | 2.3 |
| G5 tour to its end | 32.9 (19.3 hidden, 13.5 second plan) | 617 s | 3.0 to 3.5 |
| G5 fault tour, stopped at the second turn after the pause | 28.2 | 530 s | 2.7 to 3.1 |

| Machine-hours | v2.1 / question 2 | Now, every fault stops its tour | Now, no tour stops early |
|---|---|---|---|
| S7 (12 tours) | 26 to 35 | 33 to 39 | 37 to 42 |
| **S8b (36 tours)** | 79 to 104 | **100 to 117** | **110 to 127** |
| **both** | 105 to 139; 115 to 151 with compiling and camera | **134 to 156** | **146 to 169** |
| up to 24 replaced fault tours | 53 to 70 | 64 to 74 | 73 to 85 |
| all | up to 221 | 198 to 230 | 219 to 254 |

**Why more than before:** v2.1 did not count the operations that bring the cube back into the start grasp (it says so). **Why less than the review's 165 for S8b:** that figure, and my 46 operations, took a second plan of six turns (27 operations). A hidden part of three turns is undone by at most three: 13.5 operations. The review's 275 also counts all 24 replacements; the same sum is here 164 to 212.
Not counted: the proof tours, development, repeats after an interruption. The slowest tour of round 3 needed 20 s per simulated second; a slow machine can add a quarter.

**Proposed wording for question 2** (the page itself is not changed):
> May G5 use about 135 to 170 machine-hours for its last two stages, up to 85 more for replaced tours; on a slow machine up to about 290 in all?

(Changed after the second look: "255 at most" was no upper limit. At the slowest speed of round 3, 20.3 s for each simulated second, everything together is about 290 hours. Not in it: reading the frames again by both scorers, 4 to 7 hours, and repeats after a stop.)
