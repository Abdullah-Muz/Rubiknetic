# The tiny MuJoCo test in the guard: may it run once?

2026-12-25. Independent. Subject: `g6-offline-tools` at `a84df37e` (base `37e53ec3`), `g6_mujoco_tiny.py` and page section 9. UNSCORED. The reviewer had recommended such a test (`2277faec`) and wrote none of it.
Own tests: `docs/review_g6_compiler_guard_2026-12-24/test_fifth_look.py`, 18, all pass. MuJoCo and planner not loaded; `--run` and `--start` not used.

## Result

**READY to run `--run` once,** under P-253: after aiming step 2 has ended. No change of the program is needed. Two rules for reading the result (section 4):
1. **Read the result file, not the exit code.** The program without `--run` ends with 0 too.
2. **"It works" means: SAME, and all five kinds of pairs stand in `pairs_that_met`.** SAME alone also comes out if nothing met.

## 1. Is it what the user allowed?

**Yes, apart from the size of the model.** One ordinary load outside, one inside. No robot model, private file, compiler, planner, step or picture (files and calls checked; 16 files are handed in, 3 of them the made-up model, all numbers made up).
The user was told "two boxes, one simple shape". It is two small arms with four joints each, two mesh shapes, boxes, a disc and a table plane. The difference is in the size **and in the form:** it copies the structure of the real scene (kinds of parts, order of calls), not its data. I would say it to him so: "a small made-up scene with two simple arms, built like the real one, without any robot data".

## 2. Will MuJoCo take the model? Very likely (`INFERENCE`)

I found no rule that it breaks. `FACT`:
- **Every element and attribute** (47 elements) stands in the schema that comes with the installed 4.0.1.
- Every name occurs once in its kind, and everything referred to exists. Numbers of values, ranges, masses and the triangle rule of the inertias are right. The stored posture has four values for four joints, two for two motors.
- The kinds of elements outside the bodies (exclusion, equalities, fixed tendon, motors, posture) are those of the robot's text, which this version accepts.
- What 4.0.0 newly rejects (fixed tendons with a joint twice, height fields, skins and others) does not occur.
- Meshes: closed and looking outwards (author's test); the default way of computing a volume does not ask for more. The L has flat faces with several corners and one corner inside its hull; ordinary parts have that too.
- The calls that join, change and build are those of D17, D18, D22 and D33, with the same names of fields.

If it is rejected all the same, the code is 34 and the guard was not tried. By P-253 (4) the user is told; a corrected model would be a new try.

## 3. The same as the real start?

**Yes:** guard, packages, library modules, `one_thread`, `no_timer`, the order, the two phases. The guard's files are unchanged. The page's table is right. **Not said there:**
- Threads are off and the timer says 0 **outside as well** (the same file runs twice). So SAME shows what the guard does to the numbers, not what these two switches do. For threads there is the earlier comparison of nine models; for the timer nothing yet. The real start compares with numbers made with MuJoCo's own timer.
- The real programs also call `MagnetSystem.uninstall`, which sets MuJoCo's passive callback to none. The tiny test does not.
- The real start reads tables and calibration and loads more than 30 further programs first. That part was rehearsed.

## 4. The outcomes

- **What is compared:** hand, Jacobian, 13 hashes over the finished model for one arm and for the scene, and all contacts with distances, before and after "ready". Any difference counts (tested: one unit in the last place, a missing number, another word, NaN, a shorter list).
- **SAME without a real answer:** the numbers must be there, but **an empty list of contacts on both sides is also SAME** (tested). Rule 2 closes that.
- **Do the pairs meet? Yes.** Own calculation of the posture: box and box 5 mm deep, box and disc 5, box and mesh 5, mesh and mesh 5, mesh and plane 20 (radius of the largest ball in both; depth for the plane). MuJoCo's rules about neighbouring parts do not remove them, as I read them.
- **A guarded end** is reported with the right call, or as "ends itself" with the process's words (tests, and earlier looks). Two small gaps:
  - **How far it came is named only if a signal ends it.** For time, memory or an error in Python form there is no stage, although page and program say so.
  - **A MuJoCo warning is not kept.** Outside it goes into a file in the temporary folder, which is deleted; inside it ends the process as "call 2 (open)" or 257 (tested). If that call comes, think of a warning first. `PROPOSAL`, not a condition: copy the outside run's log into the result.

## 5. What SAME allows us to say, and when the second real start follows

> "On this machine MuJoCo can be loaded in the guard, read a file with meshes, build and join models, and answer collision and distance questions after the files and the clock are closed, with the same numbers as outside, for a small made-up model. This says nothing yet about the real compiler, the robot's meshes, memory, or whether the real numbers agree."

**The author's rule is right: the second start only on 0 (with rule 2).** On 31, 32, 33 or 34 stop and tell the user. Reasons for 33: P-253 allows the second start "only if it works", and the numbers were part of the question. A difference in the last digits would probably be harmless, but it would mean that the real plans could not be compared byte for byte, and that is a question for him. 32 before anything was loaded is not a failure: the same command may be given later.

## 6. Limits, refusal, result file

Right, by tests with the stand-in: time and memory inside, refusal before the start and again between the two loads, no writing over a file, no path of this machine in the result (also in errors with made-up paths). Outside there is a limit of time and of memory. The program does not look for another simulation **while** the outside load runs; that takes seconds.

## Tests and limits

- Own: 18 passed; 29 of the fourth look again. Author's `test_d49_mujoco_tiny.py`: 11 passed. 0 failed.
- **Not checked:** whether MuJoCo accepts the model; its real calls, time and memory; the other test files; the author's count of 98 of 164 functions.
- My first version of two own tests was wrong (a count, and yes/1.0 as different values); corrected. No command was refused.
