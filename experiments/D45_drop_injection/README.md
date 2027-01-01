# D45 drop-injection test set

The design is in `DESIGN.md`. This file covers only the development wrapper.

## inject.py (UNSCORED tooling)

**Update (2027-01-01):** stage 0 was approved (P-293) and has ended (P-294, recorded 2026-12-30; 20 trials, ten drops, ten stops). The text below was written before it; the other stages have not run.

**Status.** `inject.py` implements the wrapper that DESIGN.md §2 calls "Development wrapper (inject.py, PROPOSAL)".
It also implements the ground truth of §3 and the seed rules of §6. No simulation has been run with it.

Before it may run, the user must approve DESIGN §9:
- item 1: machine time;
- item 2: the wrapper and its read-only hooks;
- item 6: the ground-truth definitions as implemented here;
- item 3 as well, for class B2.

Its tests (`tests/test_d45_inject.py`, 124 tests) are pure Python. They never import MuJoCo.

**What it runs.** It calls the executors unchanged, one trial per process:
- `seq_tour.run`, with module settings set as its command line sets them;
- `handoff.run`.

It sets only the fault options and module constants that the executors already expose.

| Class | Executor and settings | Stage | Status |
|---|---|---|---|
| AD (A/D) | seq_tour `FAULT=TF5`, `FAULT_OP=I`, `stop_after=k` (E_z receive with a turn before it) | 0 / 1 | implemented |
| E | seq_tour, no fault, `stop_after=k` (clean E_z) | 1 | implemented |
| F | handoff `F5`, `RETURN=False` | 1 | implemented |
| B1 | handoff `F3`, `RETURN=False` | 2 | implemented |
| C0 | handoff `F2`, `F2_SHORT_M=s`, `RETURN=False` | 0 | implemented |
| B2 | seq_tour, no fault. One write, `set_grip(B, 10 N)`, before the first step of `P1_k` (model parameter, as D26 F3) | 2 | PROPOSAL hook (§9 item 3); needs `--allow-stage 2` |
| A', C at E_z | need a new branch in seq_tour's `b_receive` (controller path) | — | `NotImplementedError` (§9 item 5) |
| TF5 with no turn before it (k = 1) | needs lifting P-181's guard | — | refused (§9 item 5) |

**Hooks.** It uses the D41 pattern:
- `Handoff.__init__` capture;
- `TwoArm.ctrl_step` split into before/after.

The after-hook is read-only and logs one row per 200 Hz monitor sample. Logging starts at `H1_k` and ends at the end of
handoff k. For D26 singles, or after a SAFE_STOP, it runs to the end of the trial. Each row holds:
- A's and B's gripper actuator force, ctrl, driver angle and aperture;
- per pad, the normal force and the world tangential force on the cube;
- the core pose in A's and B's gripper frames, and the core height;
- B's actuator force range.

**Outputs.** Everything goes to `runs/<trial>/`, which is git-ignored and never overwritten:
- the executor's own files;
- `audit.npz`;
- `summary.json`. This holds:
  - the label and detector outcomes;
  - V0 and C2c recomputed offline from the monitor samples, and their agreement with the online C2c;
  - for A03-A06, a bitwise prefix check up to `H4_k` against the reference record;
  - the stop-and-report flags of DESIGN §8.

The exit code is 0 when the trial is clean, 1 on a stop-and-report flag, and 2 when the wrapper refuses the trial.

**Seed guard.**
- seq_tour: 28100-28150 and 29875-29899.
- D26 singles: 29810-29849.
- Always refused: 28151-28199 (round-2 pilot, P-196) and 33000+ (scored blocks).
- Only stage 0 runs unless `--allow-stage N` is given.

**Plans.** The batch plans (A07-A12, all E and B2 trials) are git-ignored. They exist only in the main tree's
`experiments/D28_g4_planner/results/compiled/batch*`. The wrapper records each plan's SHA-256. `--plan-root` points it at
another copy.

### Stage 0 command lines (would be run, one at a time, after approval)

Run in WSL from the repository root (`/mnt/c/dev/Rubiknetic`, after this branch is merged), on a quiet machine with no
other MuJoCo job:

```bash
cd /mnt/c/dev/Rubiknetic
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src
PY="/home/fwdev/.venvs/rubiknetic/bin/python -B -u experiments/D45_drop_injection/inject.py"

# check every stage-0 trial without simulating
for t in A03 A04 A05 A06 A07 A08 A09 A10 A11 A12 C0-8-1 C0-8-2 C0-10-1 C0-10-2 C0-11-1 C0-11-2 C0-12-1 C0-12-2 C0-13-1 C0-13-2; do $PY --trial $t --dry-run; done

# 0. clean prefix check before any fault run (DESIGN §8): A05's twin, s28150 straddle, to the first step of P1_5, bitwise against the D10 record
$PY --prefix-check A05

# 1. A/D, TF5 at E_z (10 trials)
$PY --trial A03; $PY --trial A04; $PY --trial A05; $PY --trial A06; $PY --trial A07
$PY --trial A08; $PY --trial A09; $PY --trial A10; $PY --trial A11; $PY --trial A12

# 2. C0 sweep, D26 F2 with s = 8, 10, 11, 12, 13 mm (10 trials)
for t in C0-8-1 C0-8-2 C0-10-1 C0-10-2 C0-11-1 C0-11-2 C0-12-1 C0-12-2 C0-13-1 C0-13-2; do $PY --trial $t; done
```

Stop the series at the first nonzero exit and report it (DESIGN §8 item 4). The `;` lists above do not stop by
themselves; they show what runs. **Launcher (added 2026-12-19):** `run_stage0.sh` runs the same sequence (dry-runs,
`--prefix-check A05`, A03-A12, the C0 sweep) through `run_logged` (`tools/run_logged.sh`, from `g4-launcher-fix`), stops
at the first nonzero exit, logs to `logs/<id>.log` (git-ignored), and refuses without a decision-log approval row:

```bash
bash experiments/D45_drop_injection/run_stage0.sh --approval P-NNN              # P-NNN: the user's D45 approval row
bash experiments/D45_drop_injection/run_stage0.sh --approval P-NNN --from A08   # only after a reviewed stop
```

Readiness review, refusals and machine time: `STAGE0_READINESS.md`.

**Cost.** DESIGN §7 estimates stage 0 at about 5.5 h quiet and 13 h loaded, plus the prefix check. Note:
`--stop-after k` does not end the tour at the end of handoff k. seq_tour still runs the turns and carries that come
before handoff k + 1. When handoff k completes without a stop, this tail adds simulated time that DESIGN §7 does not
count. The audit window closes at the end of `H6_k` regardless. For the ten stage-0 A/D trials the tail is zero
(`FACT`, 2026-12-19, from the plans): each target b_receive is followed directly by its a_receive, which is handoff
k + 1, so seq_tour stops there (`seq_tour.py` `if k > stop_after`). The tail matters for stage 1 trials only.

`--list [--stage N]` prints the trial list. `--class C --seed S ...` runs an ad-hoc trial under the same guards.
