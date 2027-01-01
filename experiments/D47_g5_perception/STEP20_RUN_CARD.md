# R1 run card (D47 step 20), version of 2026-12-24

Rules: `STEP20_R1_PROTOCOL.md`; its addenda §9 and §10 count first. **One step at a time, in this order. At every STOP: change nothing, report, wait.**

## Before the first step

- The user's own yes for R1 is **P-232**, his yes for the second rule of the trial check **P-235**. Both are given to every step.
- **Set A also needs the second reader's word** about exactly the committed `step20_trial_check.py`: a line in his file that names its git name (first 12 signs) and says "agree". The gate prints this name.
- No other run of this project, **and no Python of this project at all while rendering**, agents and tests included: one that starts ends the render part. The user's other project is ignored and not touched.
- 6 GB free for renders (protocol), 5 GB for the other steps. Mains power; no sleep.

Paste once into Git Bash:

```bash
cd /c/dev/Rubiknetic_wt_g5_perception_kickoff
A="P-232 P-235"   # the user's rows of 2026-12-24; written without quotes below on purpose
r1() { MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff/experiments/D47_g5_perception/run_r1.sh "$@"; echo "exit $?"; }
O=experiments/D47_g5_perception/out; E=experiments/D47_g5_perception
keep() { git add "$@" $O/step20_run_log.txt && git commit -m "$MSG" && git push origin g5-perception-kickoff; }
r1 status        # what is done, what comes next; never while a render runs, it would end it
```

| Exit | Meaning | Do |
|---|---|---|
| 0 | step finished; a refusal by d3 is also 0 | commit, next step |
| 1 | the step failed | **STOP** |
| 3 | not now: lock, memory, another run of this project | wait, same command |
| 4 | not allowed: approval, order, uncommitted file, robot model changed | read the line, **STOP** if it is not plain |
| 124 | time limit | **STOP** |

Times are for a quiet machine. Beside the other project a render step may take two to three times as long.

## 1. Trial: second rule on the four stored pictures (under 1 minute, no render)

The trial was rendered on 2026-12-24 and stopped by its first, wrong check. The corrected check is applied **once** to the same pictures (§11.1).

```bash
r1 trial --approval $A
MSG="D47 step 20: second rule of the trial check applied to the stored pictures"; keep $O/step20_trial_rule2.json $( [ -f $O/step20_trial_ok.json ] && echo $O/step20_trial_ok.json )
```

Expected: `TRIAL OK by the second rule`, exit 0. **`TRIAL FAILED`: STOP. There is no third rule.** Commit the result in both cases. Looking at `out/step18_T_p0_cam0.png` to `cam3.png` was done on 2026-12-24 (coordinator: nothing broken).

## 2. Walk-through of the trial files to the very end (about 2 minutes)

```bash
r1 walk --approval $A
MSG="D47 step 20: walk-through of the trial files passed, saving included"; keep $O/step20_walk_ok.json
```

Expected: `WALK-THROUGH OK`. It prints one refusal; that is expected and says nothing about R1. Failed: STOP, repair **before** set A exists.

## 3. Set A: 160 pictures (about 3 minutes, 1 GB)

```bash
r1 set-a --approval $A --looked --reader-agreed COMMIT      # the commit with the second reader's word
MSG="D47 step 20: set A rendered, pictures and labels not opened"; keep $O/step18_R1_p0_{inputs.json,labels.json,render_log.txt} $E/step18_R1_p0_manifest.json
```

Expected: `R1/0/39 renders 160`. `--looked` says that somebody has looked at the trial pictures. **Nobody looks at pictures or labels of set A or B before the final verdict.** `STOPPED before ...` (exit 1): nothing was saved; remove the cause, same command again (§9.4). `picture N differs`: STOP.

## 4. Fit A, once (about 1.5 minutes)

```bash
r1 fit-a --approval $A
MSG="D47 step 20: verdict of d3 on set A"; keep $O/step18_s1_R1_p0_nominal.json $O/step18_s1_ledger.jsonl
```

`CALIBRATED`: go to step 7. `NOT_CALIBRATED` (about even or more likely for set A alone): step 5. `NO VALID PICTURES`: STOP, no reading.

## 5. Set B, only after a refusal (about 3 minutes)

```bash
r1 set-b --approval $A
MSG="D47 step 20: set B rendered after d3 refused set A, pictures and labels not opened"; keep $O/step18_R1_p1_{inputs.json,labels.json,render_log.txt} $E/step18_R1_p1_manifest.json
```

## 6. Fit A and B together, once (about 2.5 minutes)

```bash
r1 fit-ab --approval $A
MSG="D47 step 20: final verdict of d3 on sets A and B"; keep $O/step18_s1_R1_p0+1_nominal.json $O/step18_s1_ledger.jsonl
```

Both answers are final.

## 7. Score (1-3 minutes)

```bash
r1 score --approval $A
MSG="D47 step 20: R1 scored against its labels"; keep $E/results_step20_r1_score_nominal.json
```

| d3 | good | Outcome (§10.2) | Next |
|---|---|---|---|
| `CALIBRATED` | `true` | **pass**, once, in simulation, no rate | ask the user about R2-R4 |
| `CALIBRATED` | `false` | **fail**: d3 is not safe on rendered pictures | STOP |
| `CALIBRATED` | `null` | **no reading** | STOP |
| `NOT_CALIBRATED` | any | **fail**: R1 refused | new poses or cameras only as a new, written step |

An error in the scoring does not touch the verdict. The scoring may be repaired **only while no score file exists**, and that is reported. A finished score is final. Set A refused and no joint verdict: **no reading**, reported with the refusal of A. Then write `STEP20_R1_RESULTS.md`: verdict, reasons, all ten lines, errors in s.d., edges at the true cameras, every stop and lost render.

## Stop and start again

- Stop: Ctrl-C in the same window; wait for `STEP ... STOPPED`, then check with `r1 status` that nothing goes on. A render part that was stopped saved nothing; same command again. A fit that was stopped without a result: same command again. **With a verdict: never again.** Files named `step18_s1_*` are never deleted or changed.
- After a power cut: `r1 status`, then the step it names. Sleep only pauses a step.
- A trial that fails by the second rule is not repeated.
