# Way II, first step: pressing the cube straight before a turn (design, version 4)

**2026-12-24. UNSCORED. Changed after the review "READY WITH CHANGES" (`docs/REVIEW_REPAIR_DESIGN_V3_2026-12-24.md`, `89cd4157`); this version is not reviewed and not in force. No development run is made.** `P-234` asks for this page, reviewed and with its own row, before the first run.
Unmarked statements are `PROPOSAL`. Section 11 answers every point of the review.

| What | Where |
|---|---|
| rules | `press_rule.py` |
| forces | `press_forces.py`, `results/press_forces_2026-12-24.json` |
| hours, order, chances | `press_plan_numbers.py`, `results/press_plan_numbers_v4_2026-12-24.json` |
| settings and jobs as data | `press_grid.json`, `press_plan.json` |
| programs | `seq_tour_press.py`, `press_hooks.py`, `press_replay.py`, `press_read.py`, `press_launch.py` |

## 1. In short

1. **Question:** does pressing (P) take enough twist out of the turns to be worth more work? At most 60 machine-hours, then the user decides again, whatever the result.
2. **The push of version 3 could not work,** and not only because it was too weak (section 3). Arm B's own joint friction would have swallowed nearly all of it, and a longer push of the same kind turns the cube too far.
3. **So the push is a new one:** arm B moves until its own force sensor feels the cube, then a fixed small way further.
4. **Honest expectation:** **my forecast is that this will probably not work.** By a rough force model no setting takes away half of the crookedness, which is what the rule asks for. Then the work ends after the settings, about 6 hours (9 on a slow machine), with the word STOP. The forecast is written down before any run (section 5).
5. **Hours, if everything is run:** about 39, or 57 on a slow machine. A trial of about 45 minutes comes first; the settings are decided after about 6 to 9 hours. If pressing does not straighten the cube, the work ends there.
6. **Go on** if P removes at least **0.25** of the half turns' mean square, the whole 95 % range is above 0, and it also holds without the four known turns and in the whole tours. The word is then "**LESS TWIST, DROPS NOT SETTLED**".

## 2. Room for arm B

`FACT` (static geometry, `press_room.py`): all 132 turns in the plans of rounds 2 and 3 (28 at -y, 39 at +y, 65 at +x; 16 different postures of arm A).

| Side | Smallest gap between the arms | With the cube 3 mm beside |
|---|---|---|
| -y | 9.2 mm | 6.3 mm |
| +y | 9.2 mm | 6.3 mm |
| +x | 16.1 mm | 13.0 mm |

Checked again for the new push, which may go 5 mm to either side (3 mm before). There is room everywhere. The arms' bending is not included.

## 3. The forces (W1)

Friction 0.8, P-167's measured twist resistance (0.28 Nm per pad at 18 N) **scaled in proportion to the holding force**; cube 90 g; A's pads 30 x 30 mm, B's fingertips 25 x 14 mm.

### 3.1 What the push has to overcome

Force of the push at which it happens, in newtons (per pad for A's holding force):

| Side | A holds with | Straightens about the pad normal | Straightens about the second axis | Makes crooked again | Whole cube slides |
|---|---|---|---|---|---|
| +x | 4 N | 3.7 | 4.4 | 5.0 | 6.4 |
| +x | 6 N | 5.5 | 6.7 | 7.6 | 9.6 |
| +x | 8 N | 7.3 | 8.9 | 10.1 | 12.8 |
| +x | 16 N | 14.6 | 17.8 | 20.2 | 25.6 |
| +y, -y | 4 N | 5.0 | 4.4 | 6.3 | 6.4 |
| +y, -y | 6 N | 7.5 | 6.7 | 9.5 | 9.6 |
| +y, -y | 8 N | 9.9 | 8.9 | 12.6 | 12.8 |
| +y, -y | 16 N | 19.9 | 17.8 | 25.3 | 25.6 |

As a turning moment about A's pad normal: 0.14, 0.21, 0.27 and 0.55 Nm for 4, 6, 8 and 16 N. This agrees with the review (0.12, 0.25 and 0.50 Nm for 4, 8 and 16 N). On +x the weight (0.9 N) is added when B pushes up and taken off when it pushes down.

"Straightens" = B touches with the far edge of its fingertip. "Makes crooked" = B touches with the near edge, or pushes on after the cube lies flat: the middle of A's grip is not between the edges of B's fingertip, so the cube turns away from it.

- **The review is right that the push was too weak,** and it was even weaker than the review says. The lever is not 36 mm: it is 31 mm on side +x and 17 mm on +y and -y.
- **Arm B's joints swallow the push.** `FACT` (static calculation with the model's joint friction of 1 Nm): moving the hand sideways costs about 10 N on +y and -y and 13 N on +x. The controller's own correction for this is switched off while B grips. D57's push, 2 mm of play and 0.5 or 1.0 mm more, is a pull of 10 to 12 N in all. So it would hardly have reached the cube.
- **I disagree with the review's way out** (4, 6 and 8 N with 1, 2 and 3 mm). More push alone makes it worse, see 3.2.

### 3.2 What a push does to the recorded crooked cubes

A small model of its own (`press_forces.py`): a stiff cube, dry friction, the pads' touching points, everything slow. It knows no layers, no magnets and no bending arms, so it shows directions, not results. It was run on the crookedness of all 105 recorded one-layer turns.

**The kind of push in version 3 and in the review** (B goes a fixed way past the cube's place, in one direction; joint friction left out, cube exactly where it is believed to be). Crookedness left, in degrees (root mean square, the axes P reaches):

| Side, direction | A holds with | 0.5 mm | 1 mm | 2 mm | 3 mm |
|---|---|---|---|---|---|
| +y, -y, towards A's palm (before: 0.67) | 4 N | 0.48 | 0.42 | 0.47 | 0.63 |
| +y, -y, towards A's palm (before: 0.67) | 8 N | 0.52 | 0.45 | 0.49 | 0.66 |
| +y, -y, away from it (before: 0.67) | 4 N | 0.77 | 1.12 | 1.76 | 2.31 |
| +y, -y, away from it (before: 0.67) | 8 N | 0.70 | 1.11 | 1.88 | 2.57 |
| +x, down (before: 0.57) | 4 N | 0.45 | 0.74 | 1.43 | 2.11 |
| +x, down (before: 0.57) | 8 N | 0.41 | 0.70 | 1.44 | 2.17 |
| +x, up (before: 0.57) | 4 N | 0.66 | 1.03 | 1.79 | 2.53 |
| +x, up (before: 0.57) | 8 N | 0.59 | 0.98 | 1.78 | 2.55 |

**The new push** (B feels the cube, then goes a short way further):

| Setting | +y and -y, one push towards the palm | shift, mm | +x, up and then down | shift, mm |
|---|---|---|---|---|
| 4 N, 0.4 mm | 0.67 to 0.54 | 0.2 | 0.57 to 0.45 | 0.2 |
| 4 N, 0.7 mm | 0.67 to 0.49 | 0.5 | 0.57 to 0.43 | 0.4 |
| 4 N, 1.0 mm | 0.67 to 0.46 | 0.8 | 0.57 to 0.42 | 0.6 |
| 8 N, 0.4 mm | 0.68 to 0.60 | 0.1 | 0.58 to 0.52 | 0.1 |
| 8 N, 0.7 mm | 0.68 to 0.52 | 0.3 | 0.58 to 0.49 | 0.2 |
| 8 N, 1.0 mm | 0.68 to 0.49 | 0.6 | 0.58 to 0.49 | 0.4 |

**Both positions**

| | Review | Mine |
|---|---|---|
| Old push | too weak: gives 2 to 4 N or 0.14 Nm; needed are 0.25 Nm at 8 N and 0.50 Nm at 16 N | the same, and B's joint friction takes another 10 to 13 N |
| Way out | 4, 6 and 8 N with 1, 2 and 3 mm | 2 and 3 mm make things worse: on +x the crookedness grows from 0.57 to 1.4 and more, and the cube shifts by 1.6 to 2.8 mm, above the limit of 1.0 |
| Holding force | 4 to 8 N | agreed: 4 and 8 N |

- **Why a longer push does harm:** a flat pusher keeps an object straight only if the middle of what holds the object lies in front of it. Here it lies beside it: 3 to 17 mm on +y and -y, 17 to 31 mm on +x.
- **Best that the model finds:** about 0.7 of the crookedness stays. The rule asks for half at most.
- **What the model shows as well:** B's tips have to slide along the cube for it to turn, and their friction works against that.
- **Found on the way** (`FACT`, records): the crookedness about A's pad normal has a preferred direction: on +y and -y it is below -0.2 degrees in 40 of 57 turns and above +0.2 in 7; on +x in 23 and 10 of 48. `INFERENCE`: a good part of it is made the same way each time, probably at the handoffs. Then avoiding it there could do more than pressing it away. P-234 does not cover that.

**What this model rests on**

| | |
|---|---|
| Measured in the project's simulation | twist resistance of A's pads at 18 N (P-167); sizes and places of all pads; the crookedness of the 105 turns; mass; joint friction of arm B (model value 1 Nm, its effect calculated) |
| Scaled | that resistance down to 4 and 8 N, in proportion |
| Assumed | stiff cube without layers and magnets, stiff arms, everything slow, B's tips exactly in line with A, how soft the pads are (with a third and with three times that softness, 0.35 to 0.50 degrees stay for 4 N and 1.0 mm instead of 0.42 and 0.46) |
| Not contained | sticking and slipping of arm B's joints |

**One measurement in the trial can refute it:** the largest push that B's own sensor feels. The model says 12.4 N for the trial's setting (8 N, 1.0 mm, s28158 t4). **Outside 9.3 to 15.6 N the friction in it is wrong.** The program then says "force model: REFUTED", without a value.
The launcher then pauses before the settings (file `PAUSE`), and model and grid may be corrected once, openly and with a new look by somebody else. "Held" does not prove the model.

### 3.3 Weight and drops

| Holding force of arm A | Against the weight | Against weight and the strongest push |
|---|---|---|
| 4 N | 7 times | 1.0 (6.4 N of friction against a push of up to 6.4 N) |
| 8 N | 14 times | 1.0 (12.8 N against up to 12.6 N) |

The second number is near 1 by nature: the push is meant to move the cube in the grip. **It is no drop:** arm B's hand stops after its fixed way, and its fingers stand around the cube. The dangerous moment is the one without a push, when A holds loosely alone (about 3 s). There the first number counts.

## 4. How P works, and what is fixed about it

Six phases: B comes in open, two layers deep (SQ1, SQ2); A loosens to the holding force (SQ3); B pushes (SQ4); A closes firmly (SQ5); B leaves (SQ6). The turn follows unchanged.

- **The push:** B's target moves at 3 mm/s, with the controller's correction for joint friction on. **Contact** = B's own wrist sensor reads at least 1 N more than before, three samples running. Then the hand, measured by B's own joints, goes the setting's way further, stops, and returns. At most 5 mm from the middle. No contact by then is written down as "no contact".
- **Which signal, and does the real arm have it?** The force from the **6-axis wrist sensor of arm B** (`B_ft_force`, 200 samples per second, with 0.1 N noise). It is part of our robot model, approved in P-114, and the controller already uses it in evaluation (jam stop, release check, carry check).
  **The bare xArm7 does not have it:** it is UFACTORY's add-on sensor. Its noise in our model is an assumption, and 1 N is only 0.25 % of its 400 N range; whether the real sensor holds 1 N steadily for some seconds is not known. Joint angles or motor currents could not replace it here: B's joint friction (10 to 13 N at the hand) hides 1 N.
  No contact list and no cube position is used.
- **Fixed numbers:** threshold 1 N above the mean of the 0.2 s before the push; speed 3 mm/s; at most 5 mm from the middle; way after contact 0.4, 0.7 or 1.0 mm. B's open fingers stand 2 mm from the cube on each side, so the cube is found if it lies up to 3 mm beside its believed place. The records show up to 2.2 mm (W4). If the cube lies more than 2 mm beside, the way after contact is cut short at the 5 mm; the log says so.
- **Directions:** on +y and -y one push towards A's palm; on +x up and then down. The model finds the opposite order or a second push on ±y no better or clearly worse.
- **No cube position is read.** Only robot commands move anything; the cube is moved by contact alone. G4's own test for a blind controller also runs on the new files, and in a second test the controller gets an error if it asks for any body but the two hands.
- **New files only.** `seq_tour_press.py` is the frozen `D28_g4_planner/seq_tour.py` with nine lines added; a test compares them line by line. D57's file is not copied: it needs `D52_receive_squaring/a2_match.py`, which is not on this branch. The loosening of A and the way in and out were written anew after D57 (`g4-optionA-dev`, `86d374b2`). Of its nine insertions only the one before a turn is needed; new are one after the turn and two for the record.
- **Settings come from `press_grid.json`,** not from D57's starter, which refuses the rounds' seeds.
- **Shift of the cube:** at most **1.0 mm** in A's grip per pressing, the limit the handoffs have.
- **The controller's estimate is not corrected by the push.** The commanded push is not the real shift, today's estimate is already wrong by 1.1 mm in the middle case (95 %: 2.3 mm), and there is one pressing between two handoffs, so nothing adds up. Whether the next handoff bears it is seen in the whole tours.
- **P lays the cube along arm B's fingertips, not along arm A.** How far the two arms are out of line stays in the twist.

## 5. The settings

Six settings: A holds with **4 or 8 N** per pad; B goes **0.4, 0.7 or 1.0 mm** further after contact. Less than 4 N leaves little against the weight; more than 1.0 mm breaks the limit for the shift. The rest is the same for all: opening 0.30, mass 0.09 kg, safety factor 3.

**Forecast, written before any run** (force model, the six places below; crookedness in degrees):

| Setting | Before | After (forecast) | Largest shift, mm |
|---|---|---|---|
| 4 N, 0.4 mm | 0.48 | 0.41 | 0.2 |
| 4 N, 0.7 mm | 0.48 | 0.42 | 0.5 |
| 4 N, 1.0 mm | 0.48 | 0.44 | 0.8 |
| 8 N, 0.4 mm | 0.49 | 0.43 | 0.1 |
| 8 N, 0.7 mm | 0.49 | 0.44 | 0.3 |
| 8 N, 1.0 mm | 0.49 | 0.47 | 0.6 |

**So the forecast is: "STOP: no setting straightens the cube", as an answer about pressing with these fingertips.** The rule stays as it was: at most half may stay. It is not loosened to fit the forecast.
Even if the best setting were allowed, the expected G would be about 0.25 or less: P-233's share of 0.53, times the part P reaches, times the half of the mean square that the model takes away.

- **Places:** s28165 (t6, t8, t10) and s28172 (t6, t8, t10), two on every side. **Why these two tours:** each has turns on all three sides and only one half turn, so the test of the twist loses little. s28158 and s28168 fulfil this too, but s28168's half turn is by far the cheapest one for the test of the twist, and s28158 is used for the trial.
- **The review's missed push** (s28158 t12, cube 1.8 mm away from where the controller believes it) cannot happen in the same way: the push ends at the cube, not at a place. That turn is no longer a place for the settings anyway.
- **A setting is out** after any fault of section 7, or if more than half of the crookedness stays (root mean square over the six places, about the axes P can reach).
- **The straightest wins.** Within 0.05 degrees the larger holding force wins, then the smaller way.
- **"No contact"** counts as it is: the cube stays as crooked as before. It is reported.
- **Best setting at the edge of the grid:** it is used, and the report says that it lies at the edge. No setting is added.
- **No setting is good enough:** the work ends. The word says what that is an answer about. If the cube was moved (0.1 degrees or 0.1 mm) at more than half of the places, it is an answer about **pressing with these fingertips and this grip**; if not, only about **these settings**.

## 6. The steps

| Step | Hours, usual | Hours, slow machine | Ends the work if |
|---|---|---|---|
| 0. trial, one branch with press and turn | 0.7 | 1.0 | not complete |
| 1. settings, two tours, six places | 5.3 | 7.8 | no setting is good enough (**this is the forecast**) |
| 2. first whole tour with P, s28164 | 2.4 | 3.5 | hard stop |
| 3. twist, first six tours | 9.4 | 13.8 | hard stop or "give up" |
| 4. twist, the other four | 12.5 | 18.3 | hard stop or "give up" |
| 5. whole tours s28169, s28166, s28154 | 8.4 | 12.3 | hard stop |
| **Together** | 38.6 | 56.6 |  |

Usual = 15 s of computing per simulated second, slow = 22 (rounds 2 and 3: 13.4 to 20.9). One pressing is reckoned with 18 s (*guess*; the trial measures it). Part 1 and the static checks took less than 0.1 hours.

- **The trial (W2).** s28158 up to its turn t4, one branch that presses **and** turns, saved, read back and taken through every later program. Only "complete: yes or no" and "force model: held or REFUTED" are shown (section 3). If anything fails: repair in the open, and again. Nothing longer starts before it is complete.
- **Branch point:** the call before the pressing, after the controller has placed its estimate anew and before B moves. Check before every branch: trace and sensor values bit for bit as recorded, and the cube's place at the end of the phase `Z_t..` as recorded.
- **A branch now ends after arm B has left again,** so G4's own judge can be used on the turn. The next branch starts only after the last one has been saved and read back.
- **The replay without P must equal its record,** so the check "P switched off changes nothing" costs nothing extra.
- **What branches do not show:** pressing before every turn, the next handoff, the end of a tour. The four whole tours show that.

**Turns and seeds.** One layer. Twist, in this order: s28168, s28164, s28160, s28152, s28169, s28171, s28163, s28166, s28154, s28156. That is 24 half turns (11 at +x, 8 at +y, 5 at -y) and 20 quarter turns. The order goes by half turns per hour, not by any twist. s28167 and s28158 (three half turns) are left out: with them a slow machine would pass 60 hours. s28170 has no half turn.
These runs do not judge the tours of rounds 2 and 3 again and change no record.

## 7. Go on, give up, stop

**G** = the part of the half turns' mean square twist that goes away with P. The range comes from drawing whole tours.

| Word | Rule |
|---|---|
| **STOP** | any hard stop |
| **GIVE UP** | after six tours: the whole range is below 0.25. After all: the same, or G at or below 0 |
| **LESS TWIST, DROPS NOT SETTLED** | after all tours: G at least 0.25, the whole range above 0, the quarter turns' mean square at most 1.25 times the one without P, **G without the four known turns above 0 (W8), and G of all four whole tours above 0 (W3)** |
| **NOT DECIDED** | everything else |

- **Always with the third word:** "No drop in 68 pressings. One in 23 could still drop the cube; a scored run needs about 120."
- **The four turns of P-233** are 39 % of the mean square in this test. If P reaches there what section 3 of version 3 expected (0.48), they alone bring G to about 0.19.
- **How near to a slip:** for every pressing the smallest force on A's two pads during the push and the largest movement of the cube are recorded, every 5 ms (W6). Twist and shift are judged at the ends of the phases.
- **0.25 in plain words:** at least a quarter of the twist's mean square is gone; the estimated risk of a turn above 2.0 degrees in the scored run is then about half or less (38 to 12 %, or 58 to 28 %). Whether that is worth more work is the user's question (section 9).

What the rule would do (1,000 made-up developments per line, in per cent):

| Case | Less twist | Not decided | Give up | Stop |
|---|---|---|---|---|
| P removes 0 | 0 | 0 | 100 | 0 |
| P removes 0.1 | 3 | 34 | 62 | 2 |
| P removes 0.18 | 21 | 51 | 26 | 2 |
| P removes 0.25 | 47 | 41 | 9 | 3 |
| P removes 0.3 | 63 | 31 | 4 | 2 |
| P removes 0.4 | 82 | 15 | 2 | 1 |
| P removes 0.5 | 92 | 6 | 0 | 1 |
| P only shuffles | 4 | 34 | 35 | 27 |

**Hard stops** (in the choice of settings the setting is out instead):
- the cube is unsupported or dropped, an arm touches the other arm, the table or the cube with another part than its fingertips, or the cube's pieces press more than 0.5 mm into each other;
- a turn above 2.0 degrees with P, or a turn that fails another G4 limit which the same turn met without P;
- a pressing that twists the cube by more than 2.0 degrees or moves it more than 1.0 mm;
- the simulation comes apart while pressing;
- in a whole tour: a safe stop, or a fault in a handoff or at the end that the same place of the same tour did not have in the record. The known false drop alarm (P-227) also ends the work; the report must name it.

G4's limits stay as they are. A missing value counts as a fault.

**Hours.** The launcher adds up every simulation, failed ones too, and starts nothing that could end above 60, reckoned at 22 s per simulated second. If the cap comes first, nothing is extended: G and its range are reported with "NOT DECIDED", and how many tours are missing.

**Crashes**
| What happens | What follows |
|---|---|
| stopped from outside | the same tour again from its start; old files are renamed, not read; the third time the work pauses for a report |
| a program error, a replay that differs from its record, a file that cannot be saved or read | everything stops. Repair in the open, new commit, a look by somebody else |

**Who looks, and when.** The launcher shows names, times, "complete" and "hard stop: yes or no". Readings are made by the program with the fixed rules after the settings, after six tours, after all tours and at the end, and are written to files. The main session commits them unchanged. Nobody opens a result before that.

## 8. What is ready

All programs are written; none has made a simulation step.

- **Tested with stand-ins** (`test_d62_press_*.py`): real forks, real files, G4's own judge, the records of rounds 2 and 3, the cube's own `Observation` in the turn's result. Every hard stop, every word, broken and missing files, a killed branch, a replay that differs, a launcher stopped in the middle and started again, the refusal above 60 hours.
- **Dry run:** 503 program files as in round 3's commit, all inputs as in both manifests.
- **Loaded for real, without a step:** the tour program, its constants and all six settings.
- **What only the trial can show:** the pressing's own logs and phases as the simulation makes them, how arm B really moves, the time of a pressing, the memory needed.

## 9. One question to the user

*A draft. No answer exists.*

> Pressing the cube straight will probably **not** work; that is my estimate before any run. The first answer costs about 6 to 9 hours of computing, and only if it is good do up to 50 more follow. May I try it, beside your other project, and is it a success for you if at least a quarter of the twist goes away (about half the risk of a failed turn)? It would not show that the cube never falls while pressed.

*For the main session:* whether to recommend yes is open. For it: 6 to 9 hours settle the question, and the forecast rests on a rough model. Against it: the forecast itself, and that the crookedness seems to be made at the handoffs, where avoiding it may be the better idea.

## 10. Draft of the decision row

*A draft. No user has said this. The open places are filled only with the user's own words and date.*

> | P-NNN | **G4, way II, first step: rules for developing the pressing (UNSCORED; carries out P-234 (4)).** User, <date>: "<words>", to the question "<question>". Page: `experiments/D62_g4_repairs/DESIGN_V4.md` at `<commit>`, reviewed in `<review>`. (1) Pressing as in section 4: two-layer grip of arm B before each turn, contact forces only, new files on a branch, no frozen path. (2) One-layer tours of rounds 2 and 3 (seeds as listed in section 6) are replayed in development; no record and no judgement of a round changes. (3) At most six settings, choice by the fixed rule. (4) Wanted effect: at least <a quarter> of the half turns' mean square twist gone (G at least <0.25>), about half the risk or less. (5) **The four half turns of P-233, whose shares are known, count in G;** G without them must be above 0 too. (6) Words, hard stops and crash rule as in section 7; at most 1.0 mm shift; the controller's estimate is not corrected. (7) **The result cannot settle drops:** even without one, about one pressing in 23 could still drop the cube, and a scored run needs about 120. (8) <**It may run beside the user's other project:** exception to P-201 (3) for this work only; no other MuJoCo job of this project meanwhile.> (9) At most 60 machine-hours in all, part 1 included; no second attempt with other settings, turns or limits; one exception: if the trial refutes the force model, the settings may be corrected once before the settings run, with a new review. (10) Then the work stops and the user decides again, whatever the word is. **Not covered, as in P-234:** joint ranges and joint speed (P-17, R2-17), a fourth round or a change of the cap of 3 rounds (P-209), merge 2, the freeze, the scored run, D45. Also not covered: the claim of G4 (P-211) and P-168 D-8, which would have to be amended before the pressing is used in any round | <status> |

## 11. Answers to the review

| | Answer |
|---|---|
| W1 | **Agreed that the push was too weak; not agreed with the new grid.** Section 3: joint friction, levers, and a push that goes on makes the cube crooked again |
| W2 | Agreed, step 0 |
| W3 | Agreed. If the four whole tours show G at or below 0, or are not all made: NOT DECIDED |
| W4 | Agreed that a push at a believed place misses. Solved by feeling the cube; other places for the settings |
| W5 | Agreed, section 4 |
| W6 | Agreed, section 7 |
| W7 | Agreed, sections 9 and 10 |
| W8 | Agreed, section 7 |
| W9 | Agreed: same handoff of the same tour; alignment with arm B; time of a pressing from the trial; 22 s instead of 20 |

## 12. Not checked

- Nothing about the pressing has been simulated. The force model is my own, untested, and leaves out much; the friction at small holding forces is scaled, not measured.
- **Drops:** even without one, a rate of up to about one in 23 pressings stays possible, see section 7.
- Whether arm B stops softly enough: its joints stick and then slip, and the hand may go further than the setting says. The trial and the settings show it.
- Replays of round 3's tours: only turns of round 2 have been repeated bit for bit so far. The controller files are the same in both commits.
- The made-up developments use the same half turns as the plan and assume a P that presses perfectly.
