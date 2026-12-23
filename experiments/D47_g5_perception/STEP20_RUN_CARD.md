# R1 run card (D47 step 20)

Rules: `STEP20_R1_PROTOCOL.md`, addendum §9 first. **Do the steps in this order. At every STOP: change nothing, report, wait.**

All commands are for Git Bash. Paste this once per window:

```bash
cd /c/dev/Rubiknetic_wt_g5_perception_kickoff
run() { MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff/experiments/D47_g5_perception/step18_run.sh "$@"; }
O=experiments/D47_g5_perception/out
keep() { git add "$@" && git commit -m "$MSG" && git push origin g5-perception-kickoff; }
```

One command at a time. While rendering, **no other Python of this project may run, agents and tests included.** Give every command 10 minutes; do not start it twice. Never delete or change a file named
`step18_s1_*`.

## 0. Ready?

```bash
git pull --ff-only origin g5-perception-kickoff; git status -sb
run render_step18.py T --check
```

- Expected: no changed files (`third_party_cad` may be listed as untracked), then `READY`.
- `NOT READY: PR3 is not closed ...`: STOP. The approved row with the PR3 result is missing on local `main` of `C:\dev\Rubiknetic`.
- `NOT READY: a runner ... is alive` or `less than 6.0 GB`: wait until it has ended, then ask again.

## 1. Trial render (4 pictures, under 1 minute)

```bash
run render_step18.py T --part 0
run step20_trial_check.py
```

- Expected: `T/0/0 renders 4`, then `TRIAL OK`.
- Look at `out/step18_T_p0_cam0.png` to `cam3.png`: upright, arm A holds the cube, the cube is visible (in the low camera, cam3, it may be partly covered), the light looks normal.
- `TRIAL FAILED`, an error, or a wrong picture: STOP. The simulator part needs a repair. **Do not go on to set A.**

```bash
MSG="D47 step 20: trial render of one state, technical check passed"; keep $O/step18_T_p0_inputs.json $O/step18_T_p0_labels.json $O/step18_T_p0_render_log.txt experiments/D47_g5_perception/step18_T_p0_manifest.json
```

## 2. Set A (160 pictures, about 3 minutes, 1 GB)

```bash
run render_step18.py R1 --part 0
```

- Expected last line: `R1/0/39 renders 160`.
- `STOPPED before ...`: nothing is saved. Note the reason, remove the cause, give **the same command** again. This is allowed (§9.4).
- `picture N differs ...` or any other error: STOP.

```bash
MSG="D47 step 20: set A rendered, labels not opened"; keep $O/step18_R1_p0_inputs.json $O/step18_R1_p0_labels.json $O/step18_R1_p0_render_log.txt experiments/D47_g5_perception/step18_R1_p0_manifest.json
```

**Do not open the labels file.**

## 3. Fit set A, once (about 1.5 minutes)

```bash
run step18_s1_from_renders.py R1 0 nominal
MSG="D47 step 20: verdict of d3 on set A"; keep $O/step18_s1_R1_p0_nominal.json $O/step18_s1_ledger.jsonl
```

| First word | Go to |
|---|---|
| `CALIBRATED` | step 6 |
| `NOT_CALIBRATED` (the likely case) | step 4 |
| `NO VALID PICTURES` | STOP. Not a verdict (§9.3) |
| an error without a result file | STOP. A repair is allowed, then the same command |

With a verdict there is no second fit, whatever is found later.

## 4. Set B, only after `NOT_CALIBRATED` (about 3 minutes)

```bash
run render_step18.py R1 --part 1
MSG="D47 step 20: set B rendered after d3 refused set A, labels not opened"; keep $O/step18_R1_p1_inputs.json $O/step18_R1_p1_labels.json $O/step18_R1_p1_render_log.txt experiments/D47_g5_perception/step18_R1_p1_manifest.json
```

Expected last line: `R1/1/39 renders 160`. Stops as in step 2. Set B is rendered also if A was refused for too few edges, although it cannot cure that.

## 5. Fit A and B together, once (about 2.5 minutes)

```bash
run step18_s1_from_renders.py R1 0+1 nominal
MSG="D47 step 20: final verdict of d3 on sets A and B"; keep $O/step18_s1_R1_p0+1_nominal.json $O/step18_s1_ledger.jsonl
```

Expected: `CALIBRATED` or `NOT_CALIBRATED`. **Both are final. Go to step 6 in both cases.** Otherwise as in step 3.

## 6. Score (1-2 minutes on made-up files; longer with the real robot shapes)

```bash
run step20_score_r1.py nominal
MSG="D47 step 20: R1 scored against its labels"; keep experiments/D47_g5_perception/results_step20_r1_score_nominal.json
```

- Expected: a report with `"d3"`, `"good"` and `"meaning"`. `labels stay closed`: a step was left out; STOP.
- An error here does not touch the verdict. A repair of the **scoring** is allowed and is reported.

| d3 | good | Say | Next |
|---|---|---|---|
| `CALIBRATED` | `true` | S1 worked once, on the design rig, in simulation. No rate | R2, then R3 and R4 |
| `CALIBRATED` | `false` | d3 is not safe on rendered images | STOP. R2-R4 refuse by themselves |
| `CALIBRATED` | `null` | not every line was measured, S1 is not passed | STOP |
| `NOT_CALIBRATED` | any | R1 refused, S1 not passed | STOP. New poses or cameras only as a new, written step |

Then write `STEP20_R1_RESULTS.md`: verdict, reasons, all ten lines, errors in s.d., edges at the true cameras, every stop and lost render.
