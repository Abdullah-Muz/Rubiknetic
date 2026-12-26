# R6, three slightly moved camera setups: the second reader's word

2026-12-26. Independent. DEVELOPMENT; UNSCORED; simulated pictures. Read before: `REVIEW_R6_FIRST_LOOK_2026-12-25.md`, `REVIEW_R6_SECOND_LOOK_2026-12-25.md`, `REVIEW_R6_THIRD_LOOK_2026-12-25.md`.

agree: protocol 58d499dc2102, code c01e557a

This allows the start as far as the second reader is concerned. The user's yes is P-254, with its conditions: once, only through `run_rigs.sh R6`, **not beside other projects of the user.** When this was written, other projects of his were computing in WSL. So the start has to wait until they have ended by themselves.

## 1. Did the rehearsal run on the code that I read?

**Yes, as far as it can be seen afterwards.** Its folder was deleted, as planned.
- `FACT`: between `c7b92d46` and `c01e557a` only `results_step24_rehearsal.json` was added. It names `c7b92d46`. The program refuses the result unless every start had the commit of the check and the loaded programs are unchanged; every verdict and every drawn part refuses uncommitted programs.
- `FACT`: the times add up. The steps took 14.8 minutes, all together 15.3. The rest is the cut of the first start after about 25 seconds.

## 2. Does its result carry what the author says?

**Yes, with one gap, which I have closed by a trial of my own.** I built a made-up end state in which all 13 checks are true and spoiled one thing at a time, 14 in all.

| Noticed (12) | Not noticed (2) |
|---|---|
| one number of the fit different in the last digit; another measured value; setup 1 accepted; another calibration; first start not cut; only one start; a failed step; a verdict noted twice; a missing step; no end; cameras of setup 2 not moved; other pictures shown again | **setup 2 without any fit; setup 2 accepted and bad** |

- For setups 0 and 1 the checks cannot be true by chance: about a thousand numbers have to be those of R5, and the refusal that of R5M.
- **The gap:** what came out for setup 2, the only one with moved cameras, stands nowhere. "And that of rig 2 is not" is also true if there was no fit. The page says openly that no answer is expected there, but then the rehearsal does not show that moved cameras are found.
- **My own trial** (the author's functions, stand-in pictures, seed 34739 outside the trial, first 40 poses and the 8 again, in a scratch folder): cameras moved by up to 1.4 degrees and 1.4 %; d5 accepted; cube at most 0.01 mm off, cameras at most 0.11 mm. So the chain does find moved cameras. This is no evidence for d5 on rendered pictures; the stand-ins have no robot, no shadows and no real light.

## 3. What was open, and what is not covered

| Point | Judgement |
|---|---|
| small points of the third look | none needs a change; the list of harmless programs in the run card: idle system services are normal |
| writing to the Windows disk | tried by me in the third look: a whole made-up trial, a verdict by hard link, 300 signs of life |
| early ends | by tests only, the author's and mine (more than 200 made-up trials). Enough |
| launcher with an open gate | not tried whole. The gate itself can be asked without a start; see section 5 |
| MuJoCo with moved cameras: contacts, replaced poses | open until the run. An error there comes in the first part of setup 0, before any verdict |
| d5 on rendered pictures of moved setups | that is the question of R6 |

Nothing in this list stops a start.

## 4. What R6 can show, and what not

- **Three setups give no rate.** Three passes fit a true share of refusals of up to 63 %. If d5 accepts nine in ten, all three pass in 73 % of cases, and one refusal comes in 24 %.
- Cameras moved by at most 1.5 degrees and 1.5 %. Nothing follows for the 2 to 5 of S8a.
- Pose lists checked beforehand for the planned places; arms exact in the simulation; no camera moves during a setup, so the poses shown again have nothing to find.
- d5 is the third development after R1's result was seen; R1 was not passed. The cube came out about 0.25 % too small in R1 and R5, cause unknown.
- No gate item is met by R6, whatever comes out.
- With one refusal the cause is explained in writing before S8a is planned further, and the setup is not repeated. An accepted bad setup stops everything that needs a calibration.

## 5. For the run

1. **Before and after:** the two commands of the run card. Another project busy or paused: not now. Never stop it.
2. Commit nothing in this worktree while it runs, and start no Python of this project, tests and agents included; not even the status command.
3. The first drawn part of setup 0 is the one to watch: about 3 minutes. If it stops with exit 1: stop, read only the log of that step, report.
4. Exit 3: same command later. Exit 1: nothing is changed without a new word of mine. Exit 5: the trial is closed.
5. Do not open verdicts, scores, labels or pictures before the trial is closed; commit them unopened.
6. The report names the points of section 4, replaced poses, what else ran, and the changes that I asked for after the user's yes (page, section 10).

## 6. Checked, not checked

- **Checked by me:** the difference between the two commits; the 13 checks (section 2); setup 2 in part; the page's fingerprint, by git and by the gate's own function: `58d499dc2102`.
- **Not checked:** the rehearsal's own files, because they are deleted; everything with MuJoCo; the launcher as a whole.
