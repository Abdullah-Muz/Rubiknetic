# Way II, if the answer is "yes": what would have to be changed, tried and written down

**DRAFT on paper, 2026-12-24. UNSCORED. Nothing is decided, nothing is built, no answer of the user exists.** It follows annex 1.2 of `docs/G4_DECISIONS_AFTER_PR3.md` (`g7-stranger-test`, `34c31015`), called "the page" here. Everything is a `PROPOSAL` unless marked; *guess* marks guesses. Lines: `main` at `49cac47f`.
Numbers: `repair_numbers.py`, `results/repair_numbers_2026-12-24.json`. The core-rotation study (D61, `7af21f45`) is being reviewed; a finding there can overturn sections 1.4, 1.5 and 5. A limit above 2.0 degrees is not considered.

## 0. Three things first

1. **Repair Q does not repair.** `FACT` for the rule: two quarter turns the same way twist the held cube at right angles to each other, and together exactly as much as one half turn (1 degree of tilt: half turn 2.00; parts 1.41 and 1.41; both together 2.00; also when the grip gives way only partly). `FACT` in the records (c1): the
   mean square of the twist is **0.943 for half turns and 2 x 0.471 = 0.942 for two quarter turns** (ratio 2.0, 95 % 1.4 to 2.9). Judged over both parts, the chance stays at 38 %; "3 %" appears only if each part is judged alone. **That figure came from my own study (D61, section 5) and misled the page;** a correction stands there now.
2. **Repair P is the only prepared repair with an expected effect:** 38 % would become about **11 %** (fitted rule) and at best **2 %** (nothing left along "back to straight"). `INFERENCE` from records; it was never run.
3. **The smallest set worth trying:** joint ranges + joint speed as the new base, then P alone on top. The new drop rule is only computed and logged beside the old one. Q is left out.

## 1. The changes

### 1.1 Joint ranges (J)

| | |
|---|---|
| Model file | `build_model.py --revision 1305+ --clip-1305-spec-limits` already writes `xarm7_g2_1305+_clip.xml` and its own calibration file (lines 317-331, 340). New name, so G2's two files stay |
| Which file is used | today fixed in `D18_two_arm_m7/layout.py` lines 52-57 (`robot_path`, `calib`). This file is G2-frozen (`E8_scored_g2/run.py` line 54) and must not be edited. Every user calls these two functions when it runs (`two_arm.py` 245, 284, 398; `reach.py` 148, 229, 279; `handoff.py` 196, 213, 350, 361; `seq_tour.py` 317). So a small **new** file for G4 replaces the two functions at start |
| Where it is called | first lines of `seq_tour.run`, `compile.py` (`Compiler.__init__`), `reach.py`'s caller; model name in `E9_scored_g4/run.py` lines 719-720 (manifest) and in both freeze lists |
| Touches | compiler (all plans new), controller (start posture, own inverse kinematics), runner's manifest. **Not** the planner's steps: all stored solutions of the grasps in use lie inside. Both scorers: no rule; new: report joints 2 and 4 of every plan (R2-15) |
| Switched off by | not calling the new file: old model, old plans |
| Everything else unchanged? | off: bit for bit (section 5.4). On: no bit comparison possible, the start posture changes (D61, `JOINT_RANGE_DECISION`, section 3). `reach.py` should be run again with the new model (about 10 minutes of MuJoCo); the 17 steps must come out allowed again |

### 1.2 Speed of B's way back (S)

| | |
|---|---|
| Place | `two_arm.py` lines 813-821, always `secs(1.0)`. G2-frozen (line 54), G4-frozen (`run.py` line 164), controller list (`tools/post_pilot_check.py` line 53) |
| Change | a **G4-only copy** of `TwoArm.move` in a new file, put in place at the start of `seq_tour.run`; one line differs: time = the longer of 1.0 s and pi/2 x angle / 3.14 rad/s (1.57 / 2.36 / 3.14 s for 180 / 270 / 360 degrees). A test compares the copy with the original text: only this line may differ |
| Touches | controller only. No plan holds a time. Scorers: no rule today; new: compute the peak from the record and report it (R2-17). `residual_arm.py` 382 counts on 1.0 s, without effect while the learned part is zero |
| Off | the original function stays in place |
| Unchanged? | bit for bit up to the first way back that was too fast; after that every sample is later and gets other sensor noise |

### 1.3 Drop check (D)

Place: `seq_tour.py` lines 112-121 (rule), 337-368 (windows), 395-407 (end of the release). Copies: `criteria.py` 154-160, 549-554, 605-655; `tools/verify_g4.py` 132-138, 1018-1060; three test files; `D36_pilot_report/round2.py`; plan text. See section 4.

### 1.4 Repair Q (a half turn as two quarter turns): written down, not proposed

- **If it were built:** in the executor (`seq_tour.tt_move`, lines 867-875): `X`, open, back, close, `X` again, as **one** operation "X2". Planner, compiler, trial list, number of operations and the rule "six moves" (`criteria.py` 126, 1261-1300) would stay. The value `core_rot_deg` would span both parts, from before the first closing to after the second way
  back, which is what `criteria.py` 891-893 and `verify_g4.py` 565 judge today: **no scoring rule changes.** The parts would be reported beside it.
- **As two plan steps** the sequence would have 7 or 8 turns, both scorers, the trial list and the draw check would need new rules (P-183 D3, §5.4), and each part would be judged alone. That comes close to a changed limit.
- **Honest effect:** none expected on the twist; the wrist would stay below 270 degrees; about 4 s more per half turn, twice as many closings. In G6 a solve of 20 turns with 9 half turns would get 9 more closings.
- *One thing could still speak for it (guess):* the cube might settle while B is open between the parts. No record shows it; in G3 nothing sprang back.

### 1.5 Repair P (press the cube straight; candidate A4 of D57)

| | |
|---|---|
| What exists | `D57_optionA_dev/opta_hooks.py`, `pre_turn` (phases SQ1 to SQ6); 9 guarded places in `seq_tour.py` (20 lines), runner, evaluation, 146 tests with stand-ins; **never run** |
| What it does | before a turn B grips loosely at **two-layer depth** across A's pads, A loosens to a holding force, B pushes 0.5 to 1.0 mm beyond contact and back, A closes again, B leaves; the turn follows unchanged |
| Scope | must be `all`. `x_only` would miss side -y (mean 1.32, largest 1.82) and +y |
| Touches | controller (`seq_tour.py` on the controller list). Planner, plans: none, but **the compiler has never checked B's pose for this grip** at turns on +-y. New rules for both scorers: contacts, support and twist of the pressing itself (D57 S3 and A4-4), new phases in the record format (P-185) |
| Off | `OPTA = None`; `flag_off_identity.py` proves by text that nothing else differs |
| Weak points | (a) D57 expects 1.06 to 1.55 degrees to remain on half turns at +-y; (b) A holds with little force for about 2 s: a drop is possible; (c) **the two-layer grip touches P-211** ("c1 one-layer receives only"): it is no receive, but every report must say it; (d) the pressing turns the cube in A's grip on purpose. That turn must be recorded and judged,
  otherwise it hides twist just as Q would; (e) four numbers have to be chosen (holding force, push, opening, assumed mass) |

## 2. Order and coupling

| Pair | Coupling |
|---|---|
| **J with everything** | new start posture, new plans, so every twist and every release gets a new value. **J must come first;** nothing measured before it can be compared turn by turn |
| **P with D** | bad: all low releases came after carries with a crooked cube (0.8 against 0.3 degrees). If both are switched on together, nobody can say which one removed a false stop |
| **P with Q** | bad: both change the same number, Q only by splitting it |
| S with D and P | mild: later samples get other noise; the motion is the same |
| J with S | none known; can go together |
| D with the motion | none until the rule says "drop" (`ONE_MORE_LOOK_CLAIM`), so it can run as a second, silent calculation |

Order: **(1)** all switches off, old model: identical to the old program. **(2)** J + S, plans new, D silent: "base". **(3)** base + P. **(4)** only if (3) is good: D as decided. New plans are needed for J alone; P, S and D use the same plans.

## 3. What is judged for the twist

- The rule of today stays: `core_rot_deg` of each turn at most 2.0, whole half turns included.
- New, reported only: the vector of the twist (from `phase_end_core_pose`), crookedness before the turn, twist of the pressing, and the sum from before the pressing to after the turn.
- `PROPOSAL`: the pressing's own twist also at most 2.0, as D57's A4-4. This is a **new** rule for a new movement, not a changed limit, and needs a row.

## 4. Drop check: which form could be named before the runs?

| Form | New number? | Tuned on what? | Objection |
|---|---|---|---|
| S = 2.0, 1.5 or 1.0 instead of 2.5 N/s | yes | only PR3 separates them | P-201 (2) forbids re-tuning on D45; the choice would rest on two releases |
| (c1) judge from 58.5 mm on | no new one (58.5 is in use for vertical pads) | - | real drops found at 0.70 to 0.85 s, the limit is 0.2 s |
| **(d) one more window before "drop"** | **none** | the idea came after PR3 | every real drop is reported 0.15 s later: 2 of 6 recorded ones after 0.225 and 0.245 s, over the 0.2 s that G4 asks of the TF5 tours (these two were never judged by it) |
| (e) look again while B's opening is in its band | none | - | a cube lost with B closed would be seen only after 0.6 s; never tested |

- **Answer: (d) is the only form that can be named beforehand without a new number.** That it was thought of after PR3 must be disclosed. Its price in D45 and in the TF5 tours is known beforehand.
- **"None yet" is just as defensible** and is the default in this draft: (d) is calculated silently in all development runs and in D45, and the old rule keeps deciding. If P removes the crooked cube, the false stops may go as well (*guess*).
- For (d): the scorers' copies need one more allowed ending ("drop, looked again"), rows P-198 and P-201 (2) need an amendment, and `ONE_MORE_LOOK` has already replayed 156 releases with no difference.

## 5. Development runs

**Seeds** (all used in development before; draw = seed + 500000; **every tour with c1**, also the odd seeds): six for the first look 29875-29880 (17 half turns in 36), six for P's settings 29881-29886, six for the second look 29887-29892 (12 in 36), six in reserve for a second attempt 29893-29898 (15 in 36, none on -y). 29899 only for the identity
runs. Draws are taken as they come. The round's ten seeds stay untouched.

| Step | Runs | Hours (*guess* on measured bases: 2.34 h per tour, 11 min per plan) |
|---|---|---|
| 1 identity, old model, all switches off | 29899 twice | 1.5 |
| 2 base, first look | 6 tours | 15 with plans |
| 3 settings of P | short runs on 29881-29886, six cells (D57's grid: 4, 8, 16 N; 0.5, 1.0 mm) | 18 to 28 |
| 4 P, first look, same seeds and plans as 2 | 6 tours | 16 |
| 5 base and P, second look | 12 tours | 32 |
| **Together** | | **about 83 to 93 of the page's 120.** A second attempt would not fit fully |

### 5.1 Go on or give up

M = mean square of the twist of half turns (today 0.94), always for the whole half turn.

| After | Give up | Go on | By luck, with no improvement at all |
|---|---|---|---|
| step 4 (6 tours) | M at least 0.80, or a turn above 2.0, or any drop, new contact or new safe stop in the pressing | otherwise | 26 % go on |
| step 5 (12 tours with P) | anything else | **no turn above 1.5 and M at most 0.55** | **0.4 %** (1.5 alone, as on the page: 4 %) |

- "By luck" = 4,000 drawings of whole tours from today's 18 c1 tours (`ASSUMPTION`: the new base behaves like the old one, with the same share of half turns; the first six seeds hold more).
- **The other error is large:** if P made every value 15 % smaller (about what the fitted rule promises), it would pass step 5 in only 10 % of cases; 30 % smaller: 91 %. So "give up" can also hit a repair that helps a little. That is intended: a little help leaves a chance of about 11 % or more.
- Beside it, as information: the same turn with and without P (same plan, same seed). With c1 the spread between seeds was 0.08 degrees for quarter turns; for half turns it is unknown.
- **The new base can be better or worse than today by itself.** If the base alone already meets the rule of step 5, P is not needed; if it is clearly worse (M above 1.2, *guess*), stop and report before P is tried.

### 5.2 Even a full success proves little

Twelve good tours do not show a small risk: 519 turns without a miss would be needed for "below 50 %". The development runs show that the whole distribution has moved, not that the tail is gone.

### 5.3 Drop check, silent

Count how often the old rule and (d) would differ. Expected: almost never. No number for "go on" can be set on so few cases.

### 5.4 What replaces the bit-for-bit comparison

| Stage | Comparison |
|---|---|
| all switches off, old model | bit for bit against the stored run of 29899 (D46's workload), both ways |
| S alone, old model | bit for bit up to the first way back that was too fast; afterwards the same sequence of phases, each other phase equally long |
| J | plans: same steps and grasps as before for the same draw, hand poses equal within 0.02 mm, all joints inside; runs: same phases and durations; twist, handoff shift, aperture, force compared as distributions with the 18 c1 tours, limits fixed beforehand (*open: which*) |
| P | same plan and seed with and without; everything before the first pressing identical bit for bit |
| D | replay of the 156 recorded releases, then the silent calculation |

## 6. Before the first run: the decision row

One row, with the user's dated words, holding: (1) permission for one more round, amending P-209 and P-210 (2), and that PR3 is no longer the base; (2) J (P-17, P-96, R2-15) and S (R2-17) as in 1.1 and 1.2, with file names; (3) P with its scope, its ranges for the four numbers and the rule how one cell is chosen, and the words for P-211; **that Q is not used, and
why**; (4) the drop check: "old rule decides, (d) is only logged", or (d) with amendments of P-198 and P-201 (2); (5) the seeds of section 5; (6) the numbers of 5.1, and 2.0 unchanged; (7) budget 120 hours, at most two attempts, what happens then; (8) the round: ten tours, ten must pass, no top-up, crash rule; (9) comparison rules of 5.4; (10) G2: no file changed, sign-off
untouched, whether it is run again; (11) who reviewed this draft and the D61 study. P-212 (5) (zero difference to the launch commit) needs a new reference commit.

**Questions for the user (few):**
1. If P fails at step 4 or 5: stop and return to way I with the risk written down, or end G4 here for now? (The page says "comes back to you"; it helps to know the direction.)
2. May P grip the cube at two-layer depth for the pressing, although G4's claim speaks of one-layer receives?
3. Drop check: keep the old rule until P has been seen ("none yet"), or name (d) now?

## 7. Not checked

No line of this was run or built. Whether a replacement of `layout.robot_path` reaches every process of `compile_batch`; B's room for P's grip at turns on +-y; the scorers' behaviour with P's phases; `criteria.py`'s fault rules with a slower way back; machine times beside the other project; the D61 study itself (review running).
