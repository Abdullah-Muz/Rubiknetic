# Second reader's word on R5: protocol version 2, programs, pose list, rehearsal (`495138f2`), 2026-12-25

DEVELOPMENT; UNSCORED. **The user has not answered whether the 1 mm line may be dropped, and R5 is not approved. This page claims no answer of his.** It is only one of the conditions of the gate.

**READY for the trial, as soon as the user's own row is on `main`.**

agree: protocol c31fab9f0d89, code 495138f2

The word is void as soon as protocol, a program or the pose list changes.

## 1. My findings of `1a6529fe`: really repaired?

Yes, all, checked in the code and not only in the text:

| Finding | Repair | How I checked it |
|---|---|---|
| list program took a pair for the joint angles | takes the angles; test with a real draw | read; list recalculated (section 2) |
| the trial's way for differing pictures always failed | run name changed inside the copies; test to the end | read; test run by me, passed |
| reader's word asked only before renders | asked before every step; every program compared with the last commit | read; test run by me, passed |
| what follows NO READING | same list, once, only while there is no verdict and nobody has seen a picture | read |
| rehearsal kept a verdict on R1's pictures | folder deleted, uncommitted code refused | read |
| "nothing to find" was fixed text | follows from a comparison bit for bit | read |

d5, finder, fit and noise are those of `585c3edc`. The programs that were rehearsed (`507e9621`) are the ones at `495138f2`.

## 2. The pose list

`FACT`, recalculated from the saved joint angles with my own geometry, my own covering test and my own chain of the arm:

| Median share, cameras 0 to 3 | |
|---|---|
| the file | 0.529, 0.430, 0.675, **0.232** |
| mine, planned poses | 0.529, 0.430, 0.658, **0.232** |
| mine, poses that will really be used (section 3) | 0.520, 0.430, 0.665, **0.237** |

- The rule (0.18) is met in every case. Camera 3 sees nothing in 4 poses, as the page says.
- 80 poses, draws in order, each within 0.0001 mm of the drawn one. All 22 left-out draws are out of reach (this with the project's own solver).

## 3. The check with the real model, without a picture

Stand-ins hid an error on 2026-12-24, so I did this check myself (`FACT`): `render_step18.render` ran **unchanged with the real MuJoCo model** for T5, R5 parts 0, 1 and 2, and R5M: model, joint angles, contacts, light, labels, robot shapes, saving. Only `mujoco.Renderer` was replaced, by an object that returns numbers made from the state. A simulation step would have raised an error. **No picture was made.** It wrote into a folder of my own; labels of R5 were not printed, and the folder is deleted. 143 seconds, 1.2 GB.

| Question | Answer |
|---|---|
| all five parts run to the end and save | yes |
| **T5 against the stored trial** | cameras, labels, inputs and robot shapes **equal to the last bit** |
| the first 8 poses again (part 2 and R5M) | same gripper, same cube, same light and view to the last bit; in R5M only camera 3 differs |
| camera 3 in R5M | moved by 1.2000 mm, nothing along its line of sight |
| one grasp in all parts | yes |
| **poses replaced for contact** | **6 of 80**, none among the first 8, at most the second next draw |
| the loader, the noise and the scoring's reader of robot shapes take these files | yes |

So the point that the page calls open ("never tried with MuJoCo itself") is closed except for the drawing of the pictures. That is what the trial is for: same state, so the pictures should be the stored ones bit for bit.

**What can still fail only in the run:** the renderer itself, memory at 160 real pictures (R1 managed it with the same code), and d5 on a picture with a really moved camera.

## 4. The moved camera: can it be mistaken for R5's own verdict?

**No, in the programs.** Own file, own name in the ledger, own words, a second verdict only after the first, and it never writes to the first file. R5's score is finished before.

In the report it could happen. Findings, all **LOW**:

1. The sentence for a pass has only "[noticed / not noticed]". Two cases are missing: NO READING, and not run because the user did not allow it. Then it has to say: "No bad setup was shown to it."
2. The score file of R5 can say PASS and does not name the moved camera, because that comes later. **Never quote PASS without the second outcome beside it.**
3. `step23_verdict.py` writes down whether the second calibration equals the first. If it does not, nothing follows (`step23_score.py`, `moved()`). It should count as NO READING. Unlikely: the calculation repeats itself.
4. `noticed()` counts the value 99 as "noticed". 99 also stands for "too few edges". That cannot happen easily, because the same poses gave a value before. In the report, name the reason d5 gives.

I do not ask for a change of the programs for these four before the trial; they can be kept in the report.

## 5. Can the gate open without the user's own row?

**Not through the launcher.** `FACT`: I called the gate's own functions with **all 245 rows** of the log on `main` and with this page as my word. Every one of the ten steps is closed (4, "not allowed"), because no row holds the words. Nothing was started.
With a row made up in memory only, the trial step would open; the same row as a standing approval stays closed. So **the user's row is now the last lock before the trial.** It may be written only after his own answer.

Two things by hand, both LOW:
- `render_step18.py T5` started directly asks for no row, and R5 directly asks only for the passed trial. **Use only the launcher.**
- The gate looks for words. A row like "`run_r5.sh` may run; whether the 1 mm line is dropped stays open" would contain both. The page forbids such a row; whoever writes the row has to keep to it.

The gate also does not see changes of programs outside `D47_g5_perception` and `src` after my word, for example the model in `D18_two_arm_m7`. The trial, bit for bit, catches such a change. So no merge into the branch between trial and score.

## 6. Checked by me, and only read

- **Run by me:** the check of section 3; the list; the tests of steps 22 and 23 and the MuJoCo test of the scripts: **95 passed, 0 failed.**
- **Only read:** protocol, all programs of step 23, the changed parts of the render script, plan and loader, the rehearsal and its result.
- **Not checked:** the other 164 tests (steps 18, 20, 21), the rehearsal itself, times beside another project.
