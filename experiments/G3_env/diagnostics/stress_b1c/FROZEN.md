# FROZEN: B1c stress map (UNSCORED; P-164)

Written **before any map seed was run** (2026-12-01). Parent commit `62ef3c0` (P-163, P-164). This file, the harness and
the code hashes are committed together before the first map job.

After this file is written, nothing listed in §6 changes: not `stress_run.py`, not `stress_analyze.py`, not the P-162
files they import. If a bug is found, the run stops and the bug is reported instead of being fixed and re-run.

**Purpose (P-164).** On the P-148 distribution S, B1c fails 0 of 58 valid episodes, so S leaves no room for RL. This
map looks for a region where **B1c fails 10–50 % from causes arm B can reach**, re-applying P-146 D1 to B1c. If none
exists within the pre-listed ranges, G3 is reported as a neutral comparison. Only B1c and B0 run. No RL policy (pilot
1, pilot 2 or any other) runs on any cell before a region is frozen.

## 1. Pre-freeze validation (dev seeds only, `validation_runs/`)

| Check | Result | Reference |
|---|---|---|
| B1c, cell `ref` (P-148 draw, no disturbance), dev seed 50323 | pass; per-move core rotation 0.141435°, 0.173510°, 0.243067°; δ0 0.275564°; 0 wrench writes | P-162 FROZEN.md §1 (`offset_fix/runs/full_pre1_50323.json`): identical |
| B0, cell `ref`, dev seed 50300 | δ0 2.287036°; fails (total core rotation 3.20°) | P-162 FROZEN.md §1: δ0 identical |
| B1c, dist10, seed 50323 | pass; core rotation 0.22°, 0.24°, 0.35°; 1200 wrench writes (3 pulses × 400 steps), all on body `xarm_gripper_base_link`; peak 10.0 N; torque 0; last write 0; no audit violations | mechanics check |
| B1c, dist160, seed 50323 | fails: core slip 0.97 / 12.39 / 6.67 mm per move, core rotation 8.99° in move 3; same pulse plan as dist10 (onsets 4759, 4455, 4129 in P5 = [3817, 5817]); no audit violations | mechanics check |
| B1c, mis8, seed 50323 | void: start cubie penetration 0.787 mm (faces scaled to m = 8°, e.g. F 5.094° → 7.998°) | as D24 (start penetration at large misalignment) |

These ran before two later edits, which do not change any of the cells above:
- `stress_run.py` gained the pre-listed bisection cells as dictionary entries.
- `stress_analyze.py` gained the per-move slip columns.

After the freeze, `ref` and dist160 on seed 50323 are re-run with the frozen code into `validation_runs_frozen/` and
must be identical, before the map starts. Seed 50323 is a dev seed. No map seed was run before the freeze.

**Reading the dist160 failure (`INFERENCE`).** At high force the cube slips in arm A's grip. The screening definition
(§4) counts this as reachable because every reason is a per-move turn check. Whether arm B can actually fix such
failures is the question the CMA-ES authority oracle answers (P-164 (2)), and it must answer it before any training.
`cells.csv` reports separately how many reachable failures include a per-move core slip > 3 mm.

## 2. Arms

- **B0 ("base")** and **B1c ("b1c") = pre1**, exactly as P-162 FROZEN.md §2. Both are taken from
  `../squaring/fresh_check_b1c/fresh_run.py` `FROZEN_ARMS`, which is imported and not edited.
- Both arms run with zero residual through `residual_arm.run_trial` and are judged by G2's per-trial `pass`.

## 3. Cells, seeds and jobs

**Seeds: 50700–50711 (12)**, from the pilot block. No G3 record has used them. 40000–43099 stay reserved. Every cell
uses the same 12 seeds in both arms. A seed's moves, start draw and pulse directions and onsets are therefore the same
at every level, and only the stressed quantity changes.

| Cell | Stress | Start / moves |
|---|---|---|
| dist10, dist20, dist40, dist80, dist160 | an external force pulse on arm A in every move (below), peak 10 / 20 / 40 / 80 / 160 N | P-148 draw (`episode_spec(seed)`) |
| mis7, mis8 | none | P-148 moves; misalignment bound m fixed at 7° / 8° (each face U(−m, m) from stream [5, seed], P-148's m draw discarded) |

**The disturbance law** (`stress_run.py` `DistArm`):
- **Where:** arm A's gripper base `xarm_gripper_base_link`, at its centre of mass. That is a robot body; no cube body
  is ever pushed.
- **Shape:** a pure force with no torque, as a half-sine pulse lasting 0.2 s.
- **When:** once in every move, inside arm B's roll (phase P5). The onset is uniform over P5 with the whole pulse
  inside P5.
- **Direction:** uniform on the sphere.
- **Randomness:** direction and onset come from the stream [7, seed, move index] only.
- **How it is applied:** through the audited, logged channel `AuditedSim.set_test_wrench`. `allow_test_wrench` is
  switched on only after t0, so the start sequence runs with the audit exception off.
- **Logging:** every write is in `sim.wrench_log`. The record carries a summary: pulse list, bodies, peak force,
  maximum torque, and whether the last write was zero.
- **Assertions in each record:** the body is arm A's gripper base; there is one pulse per move; the torque is 0; the
  final wrench is 0. The mis cells have no wrench write.
- **P-16 reading (`INFERENCE`):** the force acts on the robot, not on the cube, and follows a fixed law that does not
  depend on any cube state or target. It is an environment disturbance that the robots must reject, not a turning aid.

**Jobs:** 7 cells × 2 arms × 12 seeds = **168** full 3-move episodes, listed in `jobs.txt`. They run with
`queue.sh 10 jobs.txt` (at most 10 sim processes, OMP_NUM_THREADS=1). Each job is a single-threaded, deterministic
process.

**Void:** as P-162: `trials._contact_reasons("start", …, cube_stand=False) + trials._pre_t0_reasons(start)` is
non-empty, or a harness exception occurs. A void episode stops at t0. The disturbance acts only after t0, so it cannot
make a start void.

## 4. Region selection rule (mechanical, `stress_analyze.py`)

**Definitions (B1c, per cell):**
- n_valid = non-void episodes.
- A failure is **reachable by arm B** when every one of its G2 fail reasons is a turn failure: a per-move check
  (`move i M: …`), a per-move core slip, "final state does not match the oracle", a trial total (core rotation or
  slip), or the end misalignment. It must also contain no guard stop and no integrity, magnet-validity, start or
  approach reason. This is a screening category; the CMA-ES oracle tests actual reachability.
- reach_rate = reachable failures / n_valid.

**Rules:**
1. **A cell qualifies** when all of these hold:
   - n_valid ≥ 8;
   - there are at least 2 reachable failures;
   - the void rate is ≤ 25 %;
   - 0.10 ≤ reach_rate ≤ 0.50.
2. **If several cells qualify,** choose the one whose reach_rate is closest to 0.30. Ties go to a dist cell over a mis
   cell, then to the lower level.
3. **Bisection, at most once per axis, only if no map cell qualifies.** It is allowed in two situations:
   - Between two adjacent levels of one axis where B1c's reach_rate goes from < 0.10 to > 0.50. The pre-listed
     bisection cells are dist14, dist28, dist57, dist113, mis6.5 and mis7.5.
   - If mis7 is already > 0.50, mis6.5 may be run.

   A bisection cell uses the same 12 seeds, and rules 1 and 2 are then applied to all cells.
4. **If no cell qualifies after rule 3,** G3 is reported as a neutral comparison (P-164 (1)).
- Every cell is reported, B0 included, chosen or not.
- The chosen cell defines the G3 region: its stress law over **new** pilot seeds, for the CMA-ES authority oracle
  (P-164 (2)) and then training and evaluation. The map seeds 50700–50711 are not reused for scoring.
- `INCOMPLETE` if any job is missing.

## 5. Also reported

- Per cell and arm: voids, passes, failures (reachable or other), Wilson 95 % intervals, reachable failures that
  include a per-move core slip > 3 mm.
- Per episode (`episodes.csv`): maximum per-move core rotation, maximum per-move core slip, guard stops, peak force,
  fail reasons.

## 6. sha256 of the code run (`sha256_frozen.txt`)

See `sha256_frozen.txt`, checked with `sha256sum -c` after the run. The libraries are those of the WSL venv
`~/.venvs/rubiknetic` (MuJoCo 4.0.1, numpy 2.5.4).
