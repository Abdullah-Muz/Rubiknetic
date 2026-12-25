# D47 step 23, R5: one calibration test on rendered pictures with checker d5

**DEVELOPMENT; UNSCORED; written on 2026-12-24, before any picture, any pose and any run of the programs named here. The user has been asked two things (dropping the 1 mm line; this run). There is no answer. Nothing starts without it.**
Version 2, after the second reader's look (`docs/REVIEW_R5_PROTOCOL_2026-12-24.md`, `1a6529fe`: NOT READY, small repairs; all points taken over, section 9). Version 1: `45fb3d4f`.
R5 is the successor of R1. R1b was withdrawn (P-240, P-241). R2 to R4 are other tests and stay closed.

## 1. Said openly, in every report and every claim

1. **R1 was not passed** (P-237). It is named beside R5 whatever R5 gives.
2. **Third development after that result was seen:** the choice of poses and their number, the blindness test, checker d5. d5 would accept R1; that is no evidence.
3. d5 was tried **only on made-up numbers** (320 rigs, P-244), never on pictures.
4. **The rule for the pose list** (every camera must see the cube, section 2) was added after tuning and before counting. d5's result holds only for lists checked in this way.
5. **Arms: not measured, exact in the simulation.** Wrong arm lengths would not be noticed.
6. **The first poses shown again have nothing to find here.** In the simulation no camera moves and the same state should give the same picture; only the sensor noise is new. The verdict program compares the pictures bit for bit and reports the result. They are made so that the program and the time are the real ones.
   For this reason section 4.1 adds **one** case with a camera moved on purpose. That is one case, moved by us, after the poses; it says nothing about movements during the poses, slip or wrong arms.
7. d5 drops the plan's line of 1 mm for each camera's place. The true errors of all cameras are reported.
8. One run, one placement of the cameras (that of R1), simulation: **no rate follows, and no gate item is met.**
9. **A pass is a confirmation, not a strong test:** d5 would accept R1, and about 9 in 10 is expected. What it may claim (second reader): "Once, in simulation, for the camera placement of R1 and a pose list checked beforehand, checker d5 accepted a calibration from rendered pictures, and it placed the cube correctly to within 0.35 mm.
   One bad setup was shown to it, with a camera moved on purpose [noticed / not noticed]. R1 before it was not passed."

## 2. What is rendered

- **80 poses, then the first 8 again: 352 pictures.** One set, one grasp, one fit, one verdict. No second set. No verdict on a part. R1's pictures are not used. Cameras, light, exposure 0.4, sensor noise "nominal" and picture size as in R1; new random streams (seed block of the development, own stream number 5).
- **List, fixed now, chosen by nobody** (`step23_poses.py`): seed 34732; its draws in order; the first 80 that arm A reaches. The list is taken if every camera is expected to find at least **0.18** of a picture's edges (median, from planned geometry). Otherwise seed 34733, then 34734, 34735. None good: stop and report. The seeds tried and their shares are
  written down. The list is a plain random one, like those d5 was counted with, and not the improved one of R1b.
- A pose in which something touches is replaced by its next draw, as in R1. The number is reported.

## 3. Verdict and "good"

- **Verdict:** d5 exactly as in `585c3edc`. The gate compares finder, fit, checker and noise model with that commit. d3's own verdict is printed beside it and decides nothing.
- **Good,** the lines of d5's counted test, measured against the labels by the scoring of R1:

| Line | |
|---|---|
| place of the cube, at the middle and 28 places within 120 mm | at most 0.35 mm |
| stickers, mean shift / rest | at most 3 px / 0.5 px |
| outline of the robot near the cube, 99 % | at most 2 px. Measured as in R1: only the part across the outline. The counted test took the whole shift, so this is a little milder |

- **The plan's camera lines** (place 1 mm, two angles, middle of the picture, focal length) are printed and decide nothing. `INFERENCE` from the made-up rigs: about one accepted setup in five misses them.
- `INFERENCE` Chance that d5 accepts: about 9 in 10 if pictures behave like the made-up edges. Little room in two tests: the size of the cube (R1 -0.25 %, good made-up rigs to -0.31, limit 0.5) and the poses again.

## 4. Outcomes, fixed now

| | Outcome | What follows |
|---|---|---|
| d5 accepts, all four lines met | **PASS**, once | reported with section 1. The user is asked about the next picture tests. S1 of the plan is not passed by this |
| d5 accepts, a line is missed | **FAIL, SERIOUS** | d5 is not safe on pictures. d5 is not used any more, S8a and all tests that need a calibration stop, cause first |
| d5 refuses, all four lines met | **FAIL** | the calibration was good and could not be shown to be |
| d5 refuses, a line is missed | **FAIL** | the calibration was bad and d5 saw it |
| d5 refuses, a line cannot be measured, or the scoring never ends | **FAIL** | a refusal is a FAIL, whether or not the scoring ends |
| d5 accepts, a line cannot be measured, no other is missed | **NO READING** | the scoring may be repaired while no score file exists |
| no verdict exists: no valid pictures; a repeated part gives other pictures; a program stops and is not repaired | **NO READING** | reported with its cause, never as a pass or a fail |
| the trial fails, or no list is good enough | **STOPPED** | nothing of R5 exists; report |

**After NO READING without a verdict:** only while no verdict exists and nobody has seen a picture or a label of R5: repair, a new word of the second reader, the **same** list, rendered again. **Once.** Otherwise R5 ends without a reading, and another list is a new test with its own page. With a verdict nothing is rendered again.

**After any FAIL there is no further try with the same idea:** no other or more poses of this kind, no other limit in d5, no other checker made after looking at these pictures, for this placement of cameras, light and finder. What is left is another idea (other cameras, other light, another finder) with its own page, or the statement that camera calibration is
not solved in this project. **A verdict and a score are final.** The pictures of R5 are spent after its score.

What may be looked at: the 4 trial pictures by anyone; the pictures and labels of R5 by nobody before the verdict.

### 4.1 One camera moved on purpose (R5M, 32 pictures, after the score of R5)

- **Fixed now:** the first 8 poses of R5 once more, with **camera 3 shifted by 1.2 mm to its own right**, across its line of sight, not turned. The other three cameras, cube, arm and light as before. Camera 3 is the one that sees the fewest edges, so this is the hard choice, not the easy one. New sensor noise, same sensors.
- d5 gets the **same 80 poses** and these pictures in place of the unmoved repeat. The calibration must come out as in the first verdict; the program compares it. **d5 has to refuse because of camera 3.**
- Made in every case in which R5 has a verdict and a score, also after a FAIL. It has its own outcome and **cannot change the first one.**

| | Outcome | What follows |
|---|---|---|
| d5 refuses, its value for camera 3 is above the limit (0.55 px) and was not above it before | **NOTICED** | one case, moved by us. Said with it: the size, or that the pictures agreed with no single movement; whether the setup was really bad (cube more than 0.35 mm off against the moved camera) |
| the value for camera 3 stays at or below the limit, whatever the verdict says | **NOT NOTICED, SERIOUS** | as serious as "accepted and bad": d5 is not used any more, S8a and all tests that need a calibration stop, cause first |
| camera 3 was above the limit already when nothing had moved; no fit; no valid pictures; a program stops | **NO READING** | reported with its cause. Repair and one repetition only while no verdict on these pictures exists, with the reader's word |

## 5. Before the first picture

1. **The user's own row or rows on `main`** (APPROVED (USER DECISION date)). Together they must contain the words `run_r5.sh` and "1 mm line is dropped", and for section 4.1 "one camera moved on purpose". If he does not drop the 1 mm line, R5 does not run. His standing approval (P-214) is not enough.
2. **The second reader's word**, in `docs/REVIEW_R5_PREPARATION.md` on his branch, one line in this form (the gate prints the first name):
   `agree: protocol <first 12 signs of this file's git name>, code <commit he has read>`. After that commit no program and no list may change. **The gate checks this before every step,** not only before the renders, and it compares every program with the last commit.
3. **The list** and **the rehearsal** exist and are committed. The rehearsal (`step23_rehearsal.py`) runs the render script with stand-ins, and the verdict and score programs **with real files of full size to the very end**: R1's 80 rendered poses and their first 8 again, under R5's names, in a separate folder. No verdict and no error of it is shown or kept, only that every
   step ended and saved, and how long it took. The last step deletes the folder. Uncommitted code does not count. A picture of a moved camera does not exist before R5M; that way is rehearsed with stand-ins and with the unmoved pictures.
4. **Trial, 4 pictures:** the state of R1's trial is rendered once more with the changed script. The pictures have to be the stored ones **bit for bit**; those passed the second rule (P-235). The trial does not go through the script's new way for R5's own list; only the stand-ins do. If they differ, the second rule, unchanged, decides once about the new ones. Fails: STOPPED.
5. **Quiet machine.** No other run of this project, agents and tests included, from the first render to the score; an active one makes the gate say "not now", and one that starts ends the render part. The aiming run (P-243) goes first. Beside the user's other project only if his row says "beside the user's other project".
6. At least 6 GB free for renders, 5 GB otherwise. Mains power, no sleep. Robot model and meshes are compared with their recorded checksums.

## 6. Run card

One step per call; commit after each; at every STOP change nothing and report.

```bash
cd /c/dev/Rubiknetic_wt_g5_perception_kickoff
E=experiments/D47_g5_perception; O=$E/out; A="P-NNN"; C=COMMIT-OF-THE-READER      # several rows: A="P-NNN P-MMM"
r5() { MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff/$E/run_r5.sh "$1" --approval $A --reader-agreed $C; echo "exit $?"; }
keep() { git add "$@" $O/step23_run_log.txt && git commit -m "$MSG" && git push origin g5-perception-kickoff; }
```

| Step | Command | Time (quiet) | Files to commit |
|---|---|---|---|
| 1 | `r5 trial-render` | under 1 min | `$O/step18_T5_p0_{inputs.json,labels.json,render_log.txt} $E/step18_T5_p0_manifest.json` |
| 2 | `r5 trial` | under 1 min | `$O/step23_trial.json $O/step23_trial_ok.json` |
| 3 to 5 | `r5 render-0`, `render-1`, `render-2` | 2.5, 2.5 and 1 min, 1 GB | `$O/step18_R5_pN_{inputs.json,labels.json,render_log.txt} $E/step18_R5_pN_manifest.json` |
| 6 | `r5 verdict` | about 3.5 min (rehearsal) | `$O/step18_s1_R5_p0+1_nominal.json $O/step23_ledger.jsonl` |
| 7 | `r5 score` | about 2 min | `$E/results_step23_r5_score.json` |
| 8 | `r5 moved-render` | under 1 min | `$O/step18_R5M_p0_{inputs.json,labels.json,render_log.txt} $E/step18_R5M_p0_manifest.json` |
| 9 | `r5 moved-verdict` | about 3.5 min | `$O/step23_moved_nominal.json $O/step23_ledger.jsonl` |
| 10 | `r5 moved-score` | under 1 min | `$E/results_step23_r5_moved.json` |

In all about 20 minutes with the commits, at most **388 renders** (4 + 352 + 32), repeats of a lost part not counted. Exit codes as in the launcher: 1, 4 and 124 mean STOP, 3 means later. A stopped render part has saved nothing: same command again. A verdict program that stopped without a verdict: same command again. With a verdict: never again.
What is done: the launcher with the single word `status`, never while a render runs. It looks only at files and their order; "possible now" there says nothing about the user's row or the reader's word, which every step checks itself.

## 7. How long is one rig of S8a?

R5 is one such rig from the first picture to the verdict, except that its cameras are not moved. Its times are in `step23_run_log.txt` and in the verdict file; the rehearsal gives the part after the pictures beforehand. `FACT` (rehearsal, section 10): 3.4 minutes from the pictures to the verdict. Until R5's own time is known, `INFERENCE`: 352 pictures at 0.91 to 0.96 s (R1) are 5.4 to 5.6 minutes, together about 9 minutes; 60 rigs
about 9 hours, and with the 6.2 to 9.0 hours of S8a itself 15 to 18. **That is above the cap of 16.** The new cap is asked for after R5's time is known, not before, and S8a does not start in the hope of the lower end. Also to be fixed then: what a refused rig means in S8a.

## 8. The two questions to the user (draft; asked by the coordinator; **no answer exists**)

> **1. May a camera be more than 1 mm off its stated place, if the cube is still seen in the right place?**
>
> - **What would be dropped:** our plan promises that every camera's place is known to 1 mm. The new check would no longer ask for that.
> - **Why it seems harmless:** in made-up tests a camera was off by up to 1.8 mm, and the cube was still right to about 0.1 mm. The robot uses the place of the cube, not the place of the camera.
> - **About one accepted setup in five would break the 1 mm promise.**
> - **The new check has been tried only on made-up numbers, not yet on pictures.**
> - **You should know:** the wish came after our first camera test (R1) had failed for this reason. Under the new check R1 would pass. R1 stays "not passed".
> - **The other choice:** keep the 1 mm and show the cube in 160 poses instead of 80. For the 60 camera setups of the final test that means about 16 hours for the calibrations instead of about 9. The final test itself comes on top in both cases (6 to 9 hours). Our limit is 16 hours in all, so **both choices need a higher limit**; I would ask for it after one setup
>   has been timed.
> - **In both cases** we report the true error of every camera.
> - **What a pass would then mean:** "the camera system knows where the cube is", not "it knows where the cameras are". A reader of the paper may ask about this.
>
> **2. May I run one new test with simulated pictures (R5)?** Only if the answer to 1 is yes.
>
> - 80 new positions of the cube, 388 pictures in all, about 20 minutes; two to three times that beside your other project. May it run beside it?
> - First the new check gets one good setup. It should accept it, and the cube must then be in the right place.
> - Then we move one of the four cameras by about 1 mm on purpose and show 8 positions again (32 of the 388 pictures). The check must notice. **That is one single case; it does not show how often it would notice.**
> - **It works:** the calibration has worked once in simulation; R1's failure is named beside it. **It is refused:** we do not try again with the same idea. **It is accepted but wrong, or the moved camera is not noticed:** the check is not safe; the picture tests stop.
> - It counts for no gate.

The row must contain `run_r5.sh`, "1 mm line is dropped", "one camera moved on purpose" (without it R5 runs without section 4.1) and, if allowed, "beside the user's other project". If only one of the two is approved, the row must not contain the words of the other.

## 9. State of the programs

**What has run stands in section 10.** Written on 2026-12-24 **without running any of them**, because no Python was allowed. Before the reader's word on the code: the tests (`tests/test_perception_step23_r5.py` and those of steps 18, 20, 21, 22), the list, the rehearsal. Repairs before the reader's word are listed here.

**Version 2 (2026-12-24, also only by reading; still nothing run).** Errors found by the second reader, checked and repaired: (1) `step23_poses.py` took the pair (joint angles, gaps) for the joint angles; (2) the way for differing trial pictures always failed, because the copied files still carried the name of the other run;
(3) the reader's word was asked only before renders; (4) the rehearsal kept a verdict on R1's pictures and accepted uncommitted code; (5) the sentence "nothing to find" was fixed text and now follows from the comparison. Found on reading again: (6) the gate saw only programs that it loads itself, so a changed scoring would have passed; now it compares all.
Tests were written for (1), (2), (3) and for the new outcome; they have not run.

## 10. What has run, 2026-12-25, 00:50 to 01:25 local time

No render, no picture of R5 or R5M, `run_r5.sh` not started, MuJoCo not loaded. The user has not answered; nothing here is an approval.

**Tests:** all passed, none skipped, nothing had to be repaired and no limit was changed: step 23 (35, one of them written today: the reader's word opens the gate only for this protocol and unchanged code), step 18 (52), step 20 (102), step 21 (10), step 22 (19), the test that the scripts of steps 17 to 23 leave MuJoCo alone (41).

**Pose list** (`results_step23_poses.json`, `507e9621`): the first seed, **34732**, meets the rule. 80 of its first 102 draws are reached by arm A. Planned median share of found edges: 0.53 / 0.43 / 0.67 / **0.23** for cameras 0 to 3 (limit 0.18). Calculated a second time from the saved joint angles: the same shares; every pose is the drawn one within 0.0001 mm; smallest distance to
a joint limit 7.9 degrees. Camera 3 is expected to see nothing in 4 of the 80 poses, one of them among the first 8. For the poses shown again about 140 of its edges should be found both times (at least 30 are needed).

**Rehearsal** (`results_step23_rehearsal.json`): **reached its end, all four steps passed, all on the committed code of `507e9621`.** The folder is deleted; verdict and errors on R1's pictures were neither shown nor kept.

| Step | With | Seconds | Memory |
|---|---|---|---|
| render script: T5, R5 parts 0 and 2, R5M | stand-ins for MuJoCo, 228 ray-cast pictures | 62 | 530 MB |
| verdict: 80 poses and the first 8 again | R1's real pictures, full size | 208 (loading and noise 81, fit 107, d5 12) | 391 MB |
| second verdict, name of the moved camera | the same, nothing moved | 204 | 392 MB |
| both scores, saving, deleting | the same | 99 | 464 MB |

**Still open for the second reader:**

1. His word on the code (section 5), after reading the programs as they are now. Since the version he has read, all programs of step 23 were changed, and small parts of `render_step18.py`, `step18_render_plan.py` and `step20_pictures.py`.
2. **Never tried with MuJoCo itself:** the new ways of the render script (T5, R5, R5M). How many poses are replaced for contact is therefore not known. An error there would show at the trial or at the first pose of part 0.
3. **Never tried on pictures:** a moved camera. The rehearsal shows only that this way runs to its end and that an unmoved camera is not called noticed.
4. Part 1 of R5 (poses 40 to 79) was not rendered with stand-ins; it takes the same way as part 0.
5. The trial's second rule on differing pictures was tried with stand-in pictures only (test).

**Found wrong in earlier work of the author:** `step21_gate.py` (R1b, withdrawn) compares the code with the commit of the reader's file, which lies on another branch; it would have refused for the wrong reason. It is not used and not repaired. The gate of R5 compares with the commit that the reader names.
