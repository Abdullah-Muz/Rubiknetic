# D47 step 23, R5: one calibration test on rendered pictures with checker d5

**DEVELOPMENT; UNSCORED; written on 2026-12-24, before any picture, any pose and any run of the programs named here. The user has been asked two things (dropping the 1 mm line; this run). There is no answer. Nothing starts without it.**
R5 is the successor of R1. R1b was withdrawn (P-240, P-241). R2 to R4 are other tests and stay closed.

## 1. Said openly, in every report and every claim

1. **R1 was not passed** (P-237). It is named beside R5 whatever R5 gives.
2. **Third development after that result was seen:** the choice of poses and their number, the blindness test, checker d5. d5 would accept R1; that is no evidence.
3. d5 was tried **only on made-up numbers** (320 rigs, P-244), never on pictures.
4. **The rule for the pose list** (every camera must see the cube, section 2) was added after tuning and before counting. d5's result holds only for lists checked in this way.
5. **Arms: not measured, exact in the simulation.** Wrong arm lengths would not be noticed.
6. **The first poses shown again have nothing to find here.** In the simulation no camera moves and the same state gives the same picture; only the sensor noise is new. They are made so that the program and the time are the real ones. R5 does not test whether d5 sees a moving camera.
7. d5 drops the plan's line of 1 mm for each camera's place. The true errors of all cameras are reported.
8. One run, one placement of the cameras (that of R1), simulation: **no rate follows, and no gate item is met.**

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
| outline of the robot near the cube, 99 % | at most 2 px |

- **The plan's camera lines** (place 1 mm, two angles, middle of the picture, focal length) are printed and decide nothing. `INFERENCE` from the made-up rigs: about one accepted setup in five misses them.
- `INFERENCE` Chance that d5 accepts: about 9 in 10 if pictures behave like the made-up edges. Little room in two tests: the size of the cube (R1 -0.25 %, good made-up rigs to -0.31, limit 0.5) and the poses again.

## 4. Outcomes, fixed now

| | Outcome | What follows |
|---|---|---|
| d5 accepts, all four lines met | **PASS**, once | reported with section 1. The user is asked about the next picture tests. S1 of the plan is not passed by this |
| d5 accepts, a line is missed | **FAIL, SERIOUS** | d5 is not safe on pictures. d5 is not used any more, S8a and all tests that need a calibration stop, cause first |
| d5 refuses, all four lines met | **FAIL** | the calibration was good and could not be shown to be |
| d5 refuses, a line is missed | **FAIL** | the calibration was bad and d5 saw it |
| d5 refuses, a line cannot be measured | **FAIL** | reported as refused |
| d5 accepts, a line cannot be measured, no other is missed | **NO READING** | the scoring may be repaired while no score file exists |
| no valid pictures; a repeated part gives other pictures; a program stops and is not repaired; no verdict exists | **NO READING** | reported with its cause, never as a pass or a fail |
| the trial fails, or no list is good enough | **STOPPED** | nothing of R5 exists; report |

**After any FAIL there is no further try with the same idea:** no other or more poses of this kind, no other limit in d5, no other checker made after looking at these pictures, for this placement of cameras, light and finder. What is left is another idea (other cameras, other light, another finder) with its own page, or the statement that camera calibration is
not solved in this project. **A verdict and a score are final.** The pictures of R5 are spent after its score.

What may be looked at: the 4 trial pictures by anyone; the pictures and labels of R5 by nobody before the verdict.

## 5. Before the first picture

1. **The user's own row or rows on `main`** (APPROVED (USER DECISION date)). Together they must contain the words `run_r5.sh` and "1 mm line is dropped". If the user says no to the second, R5 does not run. His standing approval (P-214) is not enough.
2. **The second reader's word**, in `docs/REVIEW_R5_PREPARATION.md` on his branch, one line in this form (the gate prints the first name):
   `agree: protocol <first 12 signs of this file's git name>, code <commit he has read>`. After that commit no program and no list may change.
3. **The list** and **the rehearsal** exist and are committed. The rehearsal (`step23_rehearsal.py`) runs the render script with stand-ins, and the verdict and score programs **with real files of full size to the very end**: R1's 80 rendered poses and their first 8 again, under R5's names, in a separate folder. No verdict and no error of it is shown or kept, only that every
   step ended and saved, and how long it took.
4. **Trial, 4 pictures:** the state of R1's trial is rendered once more with the changed script. The pictures have to be the stored ones **bit for bit**; those passed the second rule (P-235). If they differ, the second rule, unchanged, decides once about the new ones. Fails: STOPPED.
5. **Quiet machine.** No other run of this project, agents and tests included, from the first render to the score; an active one makes the gate say "not now", and one that starts ends the render part. The aiming run (P-243) goes first. Beside the user's other project only if his row says "beside the user's other project".
6. At least 6 GB free for renders, 5 GB otherwise. Mains power, no sleep. Robot model and meshes are compared with their recorded checksums.

## 6. Run card

One step per call; commit after each; at every STOP change nothing and report.

```bash
cd /c/dev/Rubiknetic_wt_g5_perception_kickoff
r5() { MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff/experiments/D47_g5_perception/run_r5.sh "$@"; echo "exit $?"; }
E=experiments/D47_g5_perception; O=$E/out; A="P-NNN"; C=COMMIT-OF-THE-READER
keep() { git add "$@" $O/step23_run_log.txt && git commit -m "$MSG" && git push origin g5-perception-kickoff; }
```

| Step | Command | Time (quiet) | Files to commit |
|---|---|---|---|
| 1 | `r5 trial-render --approval $A --reader-agreed $C` | under 1 min | `$O/step18_T5_p0_{inputs.json,labels.json,render_log.txt} $E/step18_T5_p0_manifest.json` |
| 2 | `r5 trial --approval $A` | under 1 min | `$O/step23_trial.json $O/step23_trial_ok.json` |
| 3 to 5 | `r5 render-0`, `render-1`, `render-2`, each with `--approval $A --reader-agreed $C` | 2.5, 2.5 and 1 min, 1 GB | `$O/step18_R5_pN_{inputs.json,labels.json,render_log.txt} $E/step18_R5_pN_manifest.json` |
| 6 | `r5 verdict --approval $A` | about 4 min (from the rehearsal) | `$O/step18_s1_R5_p0+1_nominal.json $O/step23_ledger.jsonl` |
| 7 | `r5 score --approval $A` | about 2 min | `$E/results_step23_r5_score.json` |

In all about 15 minutes with the commits, at most 356 renders, repeats of a lost part not counted. Exit codes as in the launcher: 1, 4 and 124 mean STOP, 3 means later. A stopped render part has saved nothing: same command again. A verdict program that stopped without a verdict: same command again. With a verdict: never again.
`r5 status` never while a render runs.

## 7. How long is one rig of S8a?

R5 is one such rig from the first picture to the verdict, except that its cameras are not moved. Its times are in `step23_run_log.txt` and in the verdict file; the rehearsal gives the part after the pictures beforehand. Until then, `INFERENCE`: 352 pictures at 0.91 to 0.96 s (R1) are 5.4 to 5.6 minutes, the rest about 3 to 4 minutes, together about 9 minutes; 60 rigs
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
> - 80 new positions of the cube, about 356 pictures, about 15 minutes; two to three times that beside your other project. May it run beside it?
> - **It works:** the calibration has worked once in simulation; R1's failure is named beside it. **It is refused:** we do not try again with the same idea. **It is accepted but wrong:** the check is not safe; the picture tests stop.
> - It counts for no gate.

The row must contain `run_r5.sh`, "1 mm line is dropped" and, if allowed, "beside the user's other project". If only one of the two is approved, the row must not contain the words of the other.

## 9. State of the programs

Written on 2026-12-24 **without running any of them**, because no Python was allowed. Before the reader's word on the code: the tests (`tests/test_perception_step23_r5.py` and those of steps 18, 20, 21, 22), the list, the rehearsal. Repairs before the reader's word are listed here.
