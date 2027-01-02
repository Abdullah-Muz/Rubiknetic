# Run card: the one real proof tour of the pausing version

2026-12-24, **changed on 2026-12-31 for the robot that aims** (`AIMING_2026-12-31.md`): another stored tour, another version. A yes given for the old card does not hold for this one. DEVELOPMENT; UNSCORED. **Not to be run without the user's yes, given as a row in the decision log. It has never run, and it is switched off** (`pausing_source.ENABLED = False`).

## Question

Is a G4 tour with a pause before every operation (but one kind, below) the same tour, bit for bit, as the stored one without a pause?

## Which tour

`s28176` of round 4 (c1; 1.79 hours then). `FACT`: finished, no fault, no retry; 26 operations, among them 4 carries (3 before a receive by arm B, 1 before a turn), 4 sideways turns, 2 aimed receives; it does not begin with a carry. So all kinds of transition occur. 25 pauses: one before each operation, one after the last, **but none between an aimed receive and its half turn:** arm A's hand is turned for that half turn, so it must be known before the receive. A real tour refuses a plan that breaks this.

## The question for the user (exact words)

**Worded anew on 2027-01-01, after G4's freeze (P-312). Not asked, no answer exists.** The older words spoke of the time before the freeze and of a second way for G4; they do not hold any more. Facts behind the words: below.

> **May the proof tour for the camera part run on your laptop, after the 30 scored tours of G4 are flown and judged?**
>
> For the camera tours the robot has to stand still in the middle of a tour, while the pictures are taken and the next movements are planned. G4's robot program cannot pause. We made a version that can, and so far it has only run on a toy without physics.
>
> **What is flown:** one simulated tour of practice round 4 that is already stored, with 26 movements. This time the program stops 25 times and then goes on. At the end all stored positions, forces and signals are compared with the first flight, down to the last digit.
>
> **How long:** a start test of 2 to 3 minutes, then the tour, about 1.8 to 2.4 hours (it took 1.8 hours in round 4). If the two differ, I may have to fly G4's own version of the same tour once more, about 2 hours, to see whether our program or the laptop is the cause. I would ask you first.
>
> **If all of them are equal:** a pause changes nothing, and we may say "the G4 robot program with a pause". **If they differ, or something moves during a pause:** no camera tour can start until the cause is found. It changes nothing for G4: no file of G4 is touched, and no result of G4 depends on it.
>
> **What it does not show:** that the cameras read the cube rightly, that a plan made from pictures works, or how often a tour succeeds. In the pauses nothing is done this time; a second tour with real pictures and planning follows later, 3 to 4 hours, with a question of its own. It is one tour, no statistics, and it counts for nothing.
>
> **My recommendation:** yes. It is the cheapest way to find out whether the camera tours are possible with today's robot. **Against it:** two hours of the laptop for something that only the camera part and the whole solves need. If G4's scored run does not pass and the robot is changed, it has to be flown again. That is why I would wait for G4's result. **If you say no or nothing:** the camera tours and the whole solves wait.

**Where the numbers come from**

| | |
|---|---|
| stored tour | `FACT`: s28176 of round 4, 26 operations, finished, `wall_s` 6,461 s = 1.79 hours (its record) |
| 1.8 to 2.4 hours; 2 to 3 minutes | `INFERENCE`, section "Time and memory" below; not measured |
| 25 stops | 26 operations, a pause before each and one at the end, less the two between an aimed receive and its half turn |
| the second tour, 3 to 4 hours | guess, `DESIGN.md` section 6, package 9 |
| G4's program is the one that is compared | `FACT`: `seq_tour.py`, `aim.py`, its numbers and `turn_log.py` are the same git blobs on the frozen `main` and in this version (`AIMING_2026-12-31.md`, point 5) |
| why after the scored run | no run of ours beside a scored run of G4 (plan v3, section 3.1); and `PROPOSAL`: a robot that is changed makes the proof worthless |

**The row for the decision log.** Only the user's yes fills it. Words in `<...>` are open; the program refuses the row while one is left, and it reads the row in the main tree only.

`| P-NNN | **The proof tour of the pausing version may run (DEVELOPMENT; UNSCORED)** (user, <yyyy-mm-dd>: "<user's words>") `experiments/D63_pausing_tour/proof_tour.py`, version `d44807aa8e54`, commit `<commit>`: first the start test of two to three minutes, repeated if something has to be corrected, then once the stored tour s28176 of round 4 with 25 pauses, as fixed in `RUN_CARD_PROOF_TOUR.md`. No result that counts, no file of G4 changed. Only after G4's scored run has ended and is judged; no other MuJoCo job of this project runs meanwhile. | **APPROVED (USER DECISION <yyyy-mm-dd>)** |`

The version is the hash of the tour's text. If G4's file or one of the edits changes, the row no longer fits and a new yes is needed.

**Changed on 2027-01-01** (`REPAIRS_2027-01-01.md`): the tour's text and its version are the same, but `pause.py` and `proof_tour.py` are not. Each pause now also names the pairs and carries that the angle table does not know, and the saving after an early end lies in `keep.py`. The version does not show such a change (reviewer's L2), so the row should also name the commit that is used; the program does not demand it.

## Before it may start

1. The user's yes: the row above, in the main tree's decision log.
2. The repairs after the second look (`REVIEW_2026-12-24.md`) ~~read once by somebody else~~ were part of the second reading of 2026-12-31 (`pause.py`, `pausing_source.py`, `proof_tour.py`); those of 2027-01-01 were read by others the same day, but for the last ones in `keep.py` (C10, C11) and `pause.py` (pauses for pictures), which the reader of the joined state has seen and tried. The three test files that use the planner still have to run once (`REPAIRS_2027-01-01.md`, section 5); they need the user's yes. From the newest commit that holds all repairs; the row names it. Then `ENABLED = True` in a commit of its own.
3. **The files that git does not hold, in the checkout that is used.** The program compares all 41 with round 4's list (`experiments/E9_scored_g4/pilot_r4/run/results/MANIFEST.json`, SHA-256 `1c2813fa509df5f044e4c0cff6290b9e21b62071b2fb4b6c264ce70f4bc6f0d3`) and refuses if one is missing or different:

| File | SHA-256 |
|---|---|
| robot model `third_party_cad/robot/generated/xarm7_g2_1305+.xml` | `a7a031b4811c7c01d1138286b9489478620fef3b041d7512fafc4c8e6e8097da` |
| its gripper calibration `third_party_cad/robot/generated/xarm7_g2_1305+_gripper_calibration.json` | `2c55021f99e7f32b5dd6a3357d4a6244c8a099c84ae1c793ec32047ad1d36896` |
| magnets' table `experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz` | `c2ff0fcc4443419c8fa06b43cbbae24f5d541843ac9500a1b75bb378ffd2481f` |
| 32 meshes under `third_party_cad/robot/g2_meshes` and `third_party_cad/robot/src` | in the list above |
| 6 check records of the magnets (`experiments/D8_alignment/results/d8_1b_checks*.json`; these are in git) | in the list above |

   `FACT`: this worktree does not have the first four rows today. They are copied once from the main tree (203 MB; ignored by git; the robot files are private and never go into the repository):

```
cd /mnt/c/dev/Rubiknetic_wt_g5_integration2
cp -r /mnt/c/dev/Rubiknetic/third_party_cad .
mkdir -p experiments/D8_alignment/results/tables
cp /mnt/c/dev/Rubiknetic/experiments/D8_alignment/results/tables/*.npz experiments/D8_alignment/results/tables/
```

4. G4's `seq_tour.py` is blob `65a46f0d`, and `aim.py`, its numbers and `turn_log.py` are those of round 4; MuJoCo, numpy, scipy, Python, processor and the three thread settings too. All are checked.
5. **The machine:** at least 5000 MB available, no other run of this project (MuJoCo loaded, or one of our launchers). The user's other projects are named and ignored. A lock keeps a second start away, from any checkout. All checked at the start, not later.

## Commands

In the Linux part. **First look; nothing is started:**

```
cd /mnt/c/dev/Rubiknetic_wt_g5_integration2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
R=/mnt/c/dev/Rubiknetic_wt_g5_integration2/experiments
RUN="nice -n 10 /home/fwdev/.venvs/rubiknetic/bin/python -B -u experiments/D63_pausing_tour/proof_tour.py --record $R/E9_scored_g4/pilot_r4/run/results/PR4/s28176.json --plan $R/D28_g4_planner/results/compiled/pilot_r4/seq_528176.json"
$RUN
```

**Then the start test, two to three minutes:**

```
$RUN --approval P-NNN --out ~/d63_start_test --start-test
```

**Only if it says START TEST PASSED, the tour:**

```
$RUN --approval P-NNN --after ~/d63_start_test --out ~/d63_proof_tour --go
```

The stored files are only read. `--out` must be a new folder each time.

**Time and memory** (`INFERENCE`):

| | Time | Memory |
|---|---|---|
| start test | 8.4 simulated seconds: 2 to 3 minutes. It ends by itself; after 10 minutes the program ends it | below 1 GB |
| the tour | about 1.8 to 2.4 hours (1.79 in round 4; other work on the laptop makes it slower), of it about 3 minutes for the looks before and after each pause | up to about 1.3 GB |

**If it ends early** (disturbed, an error, Ctrl-C, a normal kill): what had happened so far is written into the folder first (`broken.json`, the record, trace and signals so far), and the exit code is 3. After a hard kill or a crash of the machine only `progress.jsonl` is left, one line for each pause. **It cannot be continued: the tour then begins again from its start,** in a new folder.

## The start test

The same program with the same stored tour, up to the first pause: there it pauses twice, one after the other, then gets no plan and ends in the pause's own safe stop. It passes if both pauses find everything unchanged, the stop is the planned one, and the trace up to the first pause is the stored one bit for bit. **What could stop the tour at once, and where it shows:**

| No. | Possible stop (review, section 4) | Covered by |
|---|---|---|
| 1 | still switched off | refused before anything |
| 2 | robot model, calibration, meshes, magnets' table missing | first look, and refused |
| 3 | the contacts have another form than assumed | first pause, on the real contacts of the held cube |
| 4 | MuJoCo gives the magnets' callback a new wrapper at each question | first pause: before and after differ (`NotStill`, named `global['callback']`) |
| 5 | a property of the model raises an error of its own when it is read | first pause: error, with its name in `broken.json` |
| 6 | an object that changes by being looked at, or is made at the first look | before and after of the first pause, and once more in the second |

Not covered: what only appears later, for example contacts while arm B holds the cube too. If the start test finds something, it is corrected openly and the test is repeated; it takes minutes.

## Machine hours of G5's last two stages (for question 2, not for this tour)

**135 to 170, up to 85 more for replaced tours; on a slow machine up to about 290 in all** (`INFERENCE`; `DESIGN.md` section 8). Not in it: reading the frames again by both scorers (4 to 7 hours) and repeats after a stop.

## What is compared

| | How |
|---|---|
| trace: every tenth step, 28 columns (poses, forces) | bit for bit |
| all robot signals at 200 Hz with their noise | bit for bit |
| every field of the record, with the magnets' count of force calculations | equal, except where the plan came from, program, pauses, and what the runner adds (`same_tour.py`) |
| at each pause: data, controllers, magnets with their list of neighbours, model, global settings | before = after |

**Not compared, because the stored tour does not hold it:** the commands themselves (`d.ctrl`) and how often the magnets' list was renewed. A difference there shows in the trace at the latest a few steps later.

## What each result means

| Result (`comparison.json`) | Meaning | Then |
|---|---|---|
| **identical, finished** | the program with pauses is the program without them, at every kind of transition. The words "the G4 controller with a pause" are covered for this version (hash in the record) | next: the same tour with the real work in the pauses |
| only fields of the record differ, trace and signals are equal | the motion is the same, the book-keeping is not | name each field and its cause; not passed until then |
| trace or signals differ from a certain row on | the pause changes the tour, **or** this machine no longer repeats the old tour | repeat G4's own version of the same tour once (about 2 h). Equal to the stored one: the fault is in D63. Not equal: machine or libraries have changed, and D63 is not judged |
| `NotStill` (exit 3) | something moved while the tour stood still; the message names it | a fault of the program; nothing is proven |
| safe stop "the plan does not fit the tour" | the check on entry refuses a plan that G4 carried out | the tolerances (0.2 rad, 5 mm, 5 degrees) are wrong for real data; correct them openly, run again |
| another error (exit 3) | see `broken.json`; the start test should have found those of the first minutes | correct, start test again, run again |

**The proof tour uses the loose form of the pause:** ticket, reading, solver's record and grasp are not checked in it, because it gives back bare stored operations. Those checks are tried on made-up data only.

**It does not show** that pictures, reader, solver and compiler leave the tour alone (second tour), that a plan from a reading is right, or anything about success rates. One tour; no statistics.
