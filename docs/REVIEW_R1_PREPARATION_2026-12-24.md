# Check of the R1 preparation (`325ba557..fb3655c1`), 2026-12-24

**Verdict: READY to ask the user and to run the trial. Two small changes before set A (A and B below).** Neither touches a picture, the fit or d3.

By reading; no MuJoCo, no render, the author's tests not run. One small try: a sleeping command started the way the launcher starts its programs, to see what Ctrl-C does. No output of the running straight-cube test was looked at.

## To change before set A

**A. Two gaps in the outcomes (`STEP20_R1_PROTOCOL.md` §10.2).** `FACT`
1. Set A refused, and set B is never finished (no valid pictures, a fault, or nobody goes on): "refuses the last fit" would allow **fail**, "no verdict exists" does not fit. Somebody would have to choose afterwards. `PROPOSAL`: "A refused and no joint verdict: **no reading**, reported together with the refusal of A; B is always rendered after a refusal."
2. The run card (§7) lets the scoring be repaired. It does not say that this ends once a score file exists, and pass or fail hangs on that file. `PROPOSAL`: "Repair only while no score file exists. After that the first score stays, and an error is reported beside it."

**B. Ctrl-C does not stop a step (`run_r1.sh`, `run()`; run card "Stop and start again").** `FACT`, tried in a WSL terminal: `timeout` puts the program into its own process group, so Ctrl-C does not reach it. The command ran to its normal end and gave exit 0. A render or a fit that somebody believes stopped goes on, and a fit then gives its verdict. No result becomes wrong. `PROPOSAL`: `timeout --foreground`, tried once with a sleeping command from Git Bash, the window that will be used. I did not try Git Bash itself.

## 1. What can fail only at the end?

- **The boundary is in the right place.** Fit and scoring read only files (pictures, JSON, NPZ). After the trial these files come from the real simulator, and the walk-through takes them through loading, sensor noise, the full scoring with real robot shapes and edges, and saving. The stand-ins matter only for the render script, and the trial itself runs that with real objects to the last line.
- **Not covered by the walk-through:** it is refused for lack of motion, so start values, edge fit, uncertainty and their saving are **not** run on simulator pictures. They were run to the end on made-up pictures in the same file form, set A alone and A with B (review of 2026-12-23). By reading, everything the fit reports is a plain number, text or list, so I expect no saving fault. A crash there leaves no verdict and may be repaired.
- 160 pictures instead of 4, and the search for reachable poses, are first met in set A. A fault there costs only the renders.
- LOW: `inputs.json` is written before the manifest. A stop exactly between them leaves "this part exists already" for the render and "manifest missing" for the fit. It needs a rule by hand; very unlikely.

## 2. Outcomes, looking, choosing

- Apart from A, pass, fail and no reading are complete and agree with the scoring program (a missed line counts before a line that could not be measured).
- Between trial and set A only the trial pictures exist. Looking is allowed, and nothing may be changed because of them. For sets A and B "nobody looks" is a promise: the files lie open and the label files are pushed. That is written honestly.
- Stop and restart cannot be used to choose: same seeds, checksum of every picture, one verdict per fit, a ledger, and the verdict is printed only after it is saved. Set B is refused by three programs unless A was refused, and is fitted once, only together with A.

## 3. Launcher

- Right by reading: the user's own row (P-214 does not count), lock, 6 GB for renders, committed files of the step before, checksums of the robot model. The other project is counted and left alone.
- A second run of ours is found by its process, also a program left over after a closed window. While the straight-cube test runs, R1 answers "NOT NOW".
- LOW: `r1 status` is itself a Python program of this project. Called **during** a render, it can end that render. One line in the run card is enough.
- LOW: the row test accepts an unfilled `[date]`; `run_r1.sh` itself is not checked for uncommitted changes (only Python files are); after a repaired and repeated trial the old `step20_walk_ok.json` still counts, so rename it with the trial files.

## 4. Did the fit, the ten checks or d3 change?

No. The fit, d3, the picture loader, the render plan, the reach file and all of `src` are unchanged to the byte. In `step20_score_r1.py` only the saving changed; the ten lines and limits are the same. `render_step18.py` got one more check for uncommitted code. The protocol only gained text.

## 5. The question to the user

Right: one trial, 160 pictures, 160 more only after a refusal; the sum of the steps is about 8 to 10 minutes, 14 to 16 with set B; "refused is the likely result" is said openly; unscored; waiting is named as the other choice. "Two to three times" beside the other project is an estimate. I would add two things:
- To "refused": **"R1 is then not passed, and the next picture tests (R2-R4) cannot start."** "No harm" alone sounds too good.
- To "it works": once, with a simulated arm that is exact. A real arm whose lengths are slightly wrong would not be noticed.

## Not checked

The tests of the author, real rendering, the times, Ctrl-C from Git Bash, whether every file the simulator loads is in the checksum list.

---

# The stopped trial (`7b185efa`, `STEP20_TRIAL_ANALYSIS.md`), 2026-12-24

**Verdict: the author's cause is right. Option (a) is honest with the user's yes, but not in the proposed wording: that check misses four kinds of fault. It needs two more tests (section 2).**

Own geometry, own depth picture of the robot, own spoiled copies; the finder and d3's decision code are the project's, unchanged. Only trial pictures and labels were opened. No MuJoCo, no render.

## 1. Are the numbers right? Yes, all of them (`FACT`)

| | Expected | Covered | Free, too flat | Free inner: found | Free rim: found | Found |
|---|---|---|---|---|---|---|
| cameras 0 to 3 | 54, 72, 36, 80 | 14, 44, 0, 49 | 18, 0, 0, 12 | 11/12, 14/14, 24/24, 8/11 | 8/10, 6/14, 12/12, 4/8 | 19, 22, 36, 13 |
| all | 242 | **107** | **30** | **57 of 61** | 30 of 44 | 90 |

- **Darkness is not the cause.** The same pictures at 0.35 to 2.3 times the brightness, with new sensor noise, give 18-19, 22, 36 and 12-14 found edges.
- The edges are in the pictures: a simple edge search of mine sees 134 of the 135 free edges in the noiseless pictures, 29 of the 30 "too flat" ones included. The gap is in d3's finder.

## 2. Is option (a) honest?

**It does not pass by definition.** Which edges are left out follows from the label pose, the label camera and the robot shapes, never from whether the finder found them. It fails on many spoiled copies. But 75 % was chosen after 92, 100, 100 and 73 % had been seen. So the pass on these four pictures proves nothing about the number; only the spoiled copies do.

The check as proposed (at least 8 such edges, 75 % found, mean within 0.15 px, three cameras), on copies spoiled before the sensor noise:

| Spoiled copy | Proposed check | With the two tests below |
|---|---|---|
| unchanged; blur 0.5 px | passes | passes |
| black; stickers missing, all grey, or red and orange missing; mirrored; upside down; cameras 0 and 2 exchanged | stops | stops |
| robot shapes missing or 10 mm off; grip offset ignored; focal length +1 %, +3 %; blur 1 px and more | stops | stops |
| picture shifted 0.5 px and more; camera 1 and 3 mm off | stops | stops |
| **label cube turned by 90 degrees; left and right colours of the labels exchanged; red and blue exchanged in the picture** | **passes** | stops |
| **camera rolled 1 degree; camera 0.5 mm sideways** | **passes** | stops |
| **one camera shows only noise** | **passes** | stops |
| picture shifted 0.3 px | passes | passes |

- **Why:** the mean distance is measured outwards. With a shifted or rolled camera one side of a sticker gives plus and the other minus, so the mean stays near zero. And a solved cube has the same edges after a quarter turn; only the colours differ. The old check had both gaps too.

`PROPOSAL`, wording for §11:
> "The first check was wrong: it did not count covering. This rule was written after the trial had stopped and after its pictures were seen. An edge counts if it lies inside a face, nothing covers it, and the sticker is not seen too flat; this is worked out from labels and shapes only. Passed if, on the same four pictures:
> 1. in at least three cameras: 8 or more such edges, at least 75 % found;
> 2. in at least three cameras: common shift, scale and turn of the found free edges, fitted together, each at most 0.25 px (scale and turn at 40 px from the cube's middle);
> 3. in **every** camera: at least 90 % of the free stickers show the colour that the labels name;
> 4. as before: four different pictures, right size, none black, shapes readable.
>
> The check must stop every spoiled copy of the list and pass the unchanged pictures. A pass shows that rendering, labels and cameras fit together, nothing about R1."

- On the unchanged pictures: common values 0.07, 0.06, 0.03 and 0.21 px; colours right for 39 of 39 free stickers. **These limits of mine were also chosen after seeing the pictures.**
- Keep the spoiled copies as a test in the repository. Write the check in `step20_trial_check.py` only; do not touch the finder for it.
- The four pictures need not be rendered again. If the check fails once more: STOP, no third rule.

## 3. The forecast for set A

- **Too few edges: unlikely. Confirmed.** My covering for all 80 planned poses gives shares of 0.51, 0.43, 0.66, 0.30 (A) and 0.48, 0.43, 0.64, 0.25 (both), the author's numbers within 0.01.
- **Uncertainty.** I ran d3's own edge fit and decision on simulated edge distances at the planned poses, with the trial's rates (`INFERENCE`, few runs):

| Simulated edge errors | Set A accepted | A and B accepted |
|---|---|---|
| independent, 0.10 px | 6 of 10 | 5 of 5 |
| also small errors shared within a picture or repeating at the same sticker, as the trial hints | 2 of 10 | 7 of 8 |

- So "about even" for A is plausible, rather a little worse. For both sets together an acceptance looks more likely than a refusal. All refusals were for camera uncertainty.
- **This is too friendly in one point: the start values were assumed to work.** Nobody has tested them on pictures like these, and a missing start value is also a refusal. Rates come from one pose and one light.
- **The user was told "a refusal is the likely result".** That is no longer supported for the final verdict. `PROPOSAL`: "open; set A alone about even or worse, both together better, start values unknown."
- The line "scaled from the synthetic rigs, about 0.9 (0.7-1.9)" is in neither committed script nor result file. Add its calculation or remove it.

## 4. Does the change touch d3, the ten checks or the verdict?

No, if only the trial check changes. The fit, finder, d3, picture loader, scoring and `src` are the same at `fb3655c1` and `7b185efa`, and neither fit nor scoring imports the trial check. Sets, light and limits stay. It does change a stop rule of a protocol that P-232 names "as fixed", so **the user's own yes is right**; the standing approval should not be used for it.

## Not checked, and slips

- Not checked: start values, the walk-through on these files, the author's tests, light or shadows in other poses.
- Two commands ran past the 3-minute limit and were moved to the background: a script of mine that was too slow (it ended at its own time limit), and one with an empty Windows Python call that hung. Such a call is not allowed; I stopped it. Two more runs were too slow and ended at 150 seconds. I did not measure the memory of my processes. My scripts are only in my scratch folder.
