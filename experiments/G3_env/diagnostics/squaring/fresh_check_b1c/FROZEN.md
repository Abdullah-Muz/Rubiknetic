# FROZEN: fresh-seed check of B1c = pre1 (UNSCORED; P-162)

Written **before any fresh seed was run** (2026-12-01). Parent commit `85735ec`. This file, the P-162 entry and the
harness are committed together before the first fresh job.

After this file is written, nothing listed below is changed: not `sq_run.py`, not `of_run.py`, no arm parameter and
no file hashed in §6. If a bug is found, the run stops and the bug is reported instead of being fixed and re-run.

## 1. Pre-freeze validation (old seeds only, `validation_runs/`)

| Check | Result | Reference |
|---|---|---|
| B0 full, seed 50033, move 1: core rotation / δ0 | 2.8017° / 3.34° | P-159 validation: 2.8017° / 3.34° |
| B0 full, seed 50004 (a B0 void start) | void, "cube 3.03 mm from nominal at t0" | P-159 validation: identical |
| Cage full, seed 50001, move 1: core rotation / δ0 / t0 offset | 0.1176° / 0.240° / 2.851 mm | P-159 validation: identical |
| Cage start, seed 50033: δ0 | 0.277° | P-159 validation: 0.277° |
| B0 start, dev seed 50300: δ0 | 2.287036° | `offset_fix/runs/t0_base_50300.json`: identical |
| B1c start, dev seed 50300: δ0 / t0 offset | 0.263578° / (1.208, 0.011, 0.289) mm | `offset_fix/runs/t0_pre1_50300.json`: identical |
| B1c full, dev seed 50323, 3 moves | pass; core rotation 0.141435°, 0.173510°, 0.243067° | `offset_fix/runs/full_pre1_50323.json`: identical |

Importing `of_run.py` swaps in its subclass `Cage2Arm`. With no re-centre or push-back setting, B0 and cage still give
exactly the P-159 numbers through it.

## 2. Arms

- **B0 ("base").** As P-159 FROZEN.md §2: B0's own start, then zero residual through `residual_arm.run_trial`.
- **Cage ("cage").** The P-159 cage start, `SQ = {"cand": "cage", "qcage": 0.30, "shift": 0.006}`, exactly as P-159
  FROZEN.md §2. It runs in **set B only** and is reported, not used in the rule.
- **B1c ("b1c") = pre1.** `SQ = {"cand": "cage", "qcage": 0.30, "shift": 0.006, "recentre_pre": (0.69, 0.44, -0.44)}`.
  1. Steps 1-6 of the P-159 cage start: cage at 0.30 rad, +6 mm world-y push over 0.5 s, 0.2 s hold, exact return
     over 0.5 s, 0.2 s hold, close to 0.85 rad at 0.5 rad/s, 0.3 s hold.
  2. **Re-centre.** The cube is gripped and the stand is still up. Arm A's 7 joint-position targets move by
     dq = pinv(J₆) · [−0.69, −0.44, +0.44 mm, 0, 0, 0]. J₆ is the 6×7 Jacobian of arm A's gripper base at that
     moment, with orientation held. The move follows a cosine profile over 0.3 s, then holds for 0.2 s. The targets
     stay there.
  3. B0's 0.3 s hold, stand drop (0.5 s) and 0.5 s settle are unchanged. t0 is the end of the settle; B0 runs
     unchanged from there.
  - Code: `offset_fix/of_run.py` `Cage2Arm._post_close` (`recentre_pre` branch) and `_move_base`, on top of
    `sq_run.SquareArm`.
  - Robot commands only. No cube state or target is used, and there is no model edit (P-16).

## 3. Runs and void rule

- **Set A, paired full episodes.** For each seed: `fresh_run.py --mode full --arm base|b1c --seed S`. That is the
  P-148 episode: the seed's 3 moves and misalignment draw, `episode_spec(seed)`.
- **Set B, start only.** For each seed: `fresh_run.py --mode start --arm base|b1c|cage --seed S`.
- **Void.** As P-159: `trials._contact_reasons("start", start["contacts"], cube_stand=False) +
  trials._pre_t0_reasons(start)` is non-empty, or a harness exception occurs. A void full episode is stopped at t0.
- **Jobs.** All 380 are in `jobs.txt`: 80 full, 300 start. They run with `queue.sh 10 jobs.txt`: at most 10 sim
  processes, OMP_NUM_THREADS=1. Each job is a single-threaded, deterministic process, so the number of parallel
  processes does not change any result.
- **Analysis.** `fresh_analyze.py` → `starts.csv`, `paired_A.csv`, `verdict.json`.
- **Operational definitions** (as P-159 §3, with "cage" read as "b1c"):
  - "fixes": B0 fails and B1c passes.
  - "breaks": B0 passes and B1c fails. Pass means G2's per-trial `pass`.
  - "at least half": fixed ≥ 0.5 × B0 failures among the paired seeds.
  - Void rate: void starts / all 140 starts per arm (A + B), in percentage points.
  - "New failure mode": a B1c failure-reason category that is absent from B0's failure reasons on the paired seeds.
    Also any B1c harness error, abort, audit violation or numerical failure in a non-void episode.
  - Guard stops: any `jam_stop` in a B1c full episode.
  - McNemar: exact two-sided binomial test on the discordant pairs.
  - **(v) axial offset:** the median of `t0_offset_axial_mm` (world x, the cube's U axis, at t0) over all 140 starts
    of each arm that have a t0 record, void or not. The condition is |median(B1c) − median(B0)| ≤ 0.3 mm.
  - If any job is missing, the verdict is "INCOMPLETE".

## 4. Seeds (P-162)

- **Set A (paired full episodes):** 50500-50539, 40 seeds.
- **Set B (start only):** 50600-50699, 100 seeds.
- Both ranges are from the pilot block (50000-50999). No G3 record or run has used them. 40000-43099 stay reserved for
  scored G3.

## 5. Decision rule (P-162, approved 2026-12-01)

- Paired set: only seeds valid (non-void) in BOTH arms.
- **HOLDS** requires all of:
  1. B1c breaks 0 B0 passes.
  2. B1c fixes at least half of B0's failures on the paired seeds.
  3. B1c's void rate over all 140 starts is no more than 5 percentage points above B0's.
  4. B1c has no guard stops or new failure modes.
  5. B1c's median axial (world x) t0 offset is within ±0.3 mm of B0's.
- Otherwise **DOES NOT HOLD**, stating which condition failed.
- Also reported:
  - the exact McNemar p;
  - voids from the t0-offset and stand-drop-shift checks per arm;
  - δ0 and offset distributions, including the cage on set B.

## 6. sha256 of the code run (`sha256_frozen.txt`)

See `sha256_frozen.txt`, checked with `sha256sum -c` after the run. Library versions are those of the WSL venv
`~/.venvs/rubiknetic` (MuJoCo 4.0.1, numpy 2.5.4), as P-159.
