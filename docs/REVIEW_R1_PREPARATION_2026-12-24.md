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
