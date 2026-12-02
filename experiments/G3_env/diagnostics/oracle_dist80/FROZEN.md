# FROZEN: CMA-ES authority oracle on dist80 (UNSCORED; P-164 (2))

Written **before any seed in this file was run** (2026-12-02). Parent commit `3e5af22` (stress map:
`REGION SELECTED: dist80`). The user approved new pilot seeds 50712–50751 (search) and 50752–50791 (held out) on
2026-12-02 ("prog", on the proposal after the stress-map report).

**What is frozen now:** §1–§6, the whole design and every decision rule. They do not change after this commit.

**What is added later:**
- §7 (validation on dev seed 50323 only) and §8 (the code sha256) are appended when the oracle code is written. That
  happens while Phase A runs, and before any Phase B evaluation.
- The Phase A baseline uses only code that is already frozen: `../stress_b1c/stress_run.py` at `ecd6d88`, unchanged.

If a bug is found after §8, the run stops and the bug is reported instead of being fixed and re-run.

## 1. Question

Within D2's residual bounds (P-146, P-148: ±3 mm position, ±2° axis tilt per component, ±1.5° J7 roll, 20 Hz,
zero-order hold), can arm B turn B1c's dist80 failures into G2 passes when a per-seed search is allowed to use
privileged knowledge?

- **If even this oracle cannot,** an RL policy that sees only the actor observation has little room. G3 then follows
  the negative branch of P-164 (6): one SAC seed and a null report.
- **If the oracle can,** G3 follows the positive branch: three SAC seeds.

**What the oracle is (`INFERENCE`):**
- It is a probe of authority, an upper bound. It is never an evaluated policy.
- It knows the seed's pulse timing, and its parameters are tuned on that very seed.
- It acts only through `residual_arm`'s bounded setpoint residual on arm B (P-16: no force on the cube, no state
  edit).
- G2's own classification judges every run, unchanged.

## 2. Region and arms

- **Region:** cell `dist80` exactly as `../stress_b1c/FROZEN.md` §3. That is the P-148 draw (`episode_spec(seed)`)
  plus one 80 N, 0.2 s half-sine force pulse on arm A's gripper base in every move, during P5. Direction and onset
  come from stream [7, seed, move index]. It runs through `stress_run.DistArm`, imported and not edited.
- **B1c** (`b1c`) and **B0** (`base`) as P-162 FROZEN.md §2.
- **The oracle** = B1c plus the residual of §4.

## 3. Phase A: baseline on the search seeds (frozen code only)

**Runs:** B1c and B0 at dist80 on seeds **50712–50751** (40 each, 80 episodes). The command is
`../stress_b1c/stress_run.py --cell dist80 --arm b1c|base --seed S --out <here>/baseline_runs`, listed in
`jobs_baseline.txt` and run with `../stress_b1c/queue.sh 10`.

**Definitions:** void, n_valid and reachable failure are exactly as `../stress_b1c/FROZEN.md` §3–§4.

**Gate (B1c):** continue to Phase B only if all of these hold:
- n_valid ≥ 30;
- the void rate is ≤ 25 %;
- 0.10 ≤ reachable failures / n_valid ≤ 0.50.

If not, **STOP**: Phases B and C do not run, the result is reported, and the user decides. B0 is reported in every
case: failures, and an exact McNemar test of B0 vs B1c on the paired valid seeds, report only.

## 4. Phase B: per-seed CMA-ES oracle

**Seeds searched:** B1c's reachable failures from Phase A, in increasing seed order, **the first 8** (all of them if
fewer). Nothing else.

**Residual law** (one parameter vector θ_k ∈ R¹² per move k):
- θ_k = (c_k, p_k), each in R⁶, in `residual_arm`'s normalised action units.
- At every window decision of move k the action is `clip(c_k + p_k · 1[decision i is a pulse decision], −1, 1)`.
- The pulse decisions are i = ⌊onset/100⌋ … ⌊(onset + n)/100⌋ + 1. Here onset and n are the move's pulse onset and
  length in window steps. The oracle computes them exactly as `DistArm.impedance`, from the arm's own P5 bounds and
  `pulse_plan(seed, k)`, at the window start.
- The residual tail is the default `tail="spec"`.
- For moves without a θ, the action is 0.

**Per-seed procedure:**
1. **First move to search, k\*:** the first move named in B1c's Phase A fail reasons (`move i …`, so k\* = i − 1).
   If only trial totals are named, k\* = 2, the last move.
2. **Moves before k\*** keep θ = 0.
3. **For k = k\*, …, 2:**
   - If k > k\*, first evaluate θ_k = 0. If that run passes, keep θ_k = 0 and go to the next move.
   - Otherwise run **CMA-ES on θ_k:**
     - x0 = 0, σ0 = 0.3, λ = 10, μ = 5 (log weights), default (μ/μ_w, λ)-CMA-ES constants for n = 12;
     - RNG stream [11, seed, k];
     - at most **8 generations (80 evaluations)**.
   - It stops after the first generation that contains a passing evaluation. θ_k is then the passing candidate with
     the lowest fitness, first index on ties.
   - If no evaluation passes within 8 generations, the seed is **NOT FIXED** and its search stops.
4. **Evaluation:**
   - one deterministic run of the episode **truncated after move k** (moves 0…k), with θ_0…θ_k;
   - a single-threaded subprocess, at most 10 in parallel;
   - "passes" means G2's `pass` of that truncated record.
5. **Fitness** (lower is better): `f = 10·H + M`.
   - **H** = the number of G2 fail reasons that are not a continuous core-rotation or core-slip reason. The
     continuous reasons are `move i M:` followed only by `ok_core_rot` and/or `core slip x mm`, and
     `total core rotation|slip`.
   - **M** = the maximum, over moves 0…k, of core_rot_deg / 2.0 and core_slip_mm / 1.0, together with
     core_rot_total_deg / 2.0 and core_slip_total_mm / 2.0. These are G2's limits (`two_arm.CORE_ROT_MOVE_DEG`,
     `trials.MOVE_SLIP_MM`, `TOTAL_ROT_DEG`, `TOTAL_SLIP_MM`).
   - A void run or a harness error has f = 1000.
6. **Confirmation:** one full 3-move run with the frozen θ_0…θ_2. The seed is **FIXED** only if all of these hold:
   - G2 `pass`;
   - not void, no harness error, no audit violation;
   - the stress-map disturbance assertions hold.

**Verdict:**
- **POSITIVE** if FIXED ≥ ⌈searched / 2⌉ (≥ 4 of 8);
- otherwise **NEGATIVE**.

This half-threshold is a judgement call (`INFERENCE`). An actor-only policy will do worse than this oracle. If the
oracle fixes fewer than half of the failures, the largest RL gain in the region is below about 0.5 × the reachable
rate, which is too small to show at an affordable held-out size.

## 5. Phase C: held-out replication (only if Phase B is POSITIVE)

- B1c at dist80 on **50752–50791** (40 episodes, frozen code).
- Then the identical §4 oracle on the **first 4** reachable B1c failures in seed order.
- **REPLICATED** if at least 2 of 4 are FIXED.
- If Phase B is NEGATIVE or Phase A stops, these 40 seeds stay unused.

## 6. Compute cap, reporting and seeds

- **Cap:** Phases B and C stop 36 h of wall time after the first Phase B evaluation. Seeds not finished then count as
  NOT FIXED and are reported as such. The whole step stays inside P-164 (5).
- **Reported per seed:**
  - k\*, generations and evaluations used, and θ (‖c‖, ‖p‖ per move);
  - the fitness trace;
  - the confirmation run's per-move core rotation and slip.
- **Also reported:** the total evaluations and wall time. Every eval record is kept (`evals/`, untracked like `runs/`;
  the summaries are tracked).
- **Seeds used:** 50712–50751, plus 50752–50791 only in Phase C. Validation uses dev seed 50323 only. 40000–43099 stay
  reserved.

## 7. Validation (dev seed 50323 only; appended 2026-12-02 during Phase A, before any Phase B evaluation)

All checks are in `check_validation.py`, run by `validate.sh` and `oracle_driver.py --smoke 50323 0 1`. The
records are in `validation/` and the result is in `validation_checks.json`: **all 9 checks OK**.

| Check | Result |
|---|---|
| V1: oracle at θ = 0 vs `stress_run.py --cell dist80 --arm b1c --seed 50323` (frozen harness) | identical in G2 verdict, fail reasons, every per-move field, trial totals, t0 record, disturbance log and reachable flag |
| V2: truncation after move 0 and after move 1 (θ = 0) | the moves run are identical to the full run's first 1 and 2 moves; same t0 record |
| V3: action law, θ_0 = (c = 0.2·1, p = (0.5, 0, 0, 0, 0, 0.9)) on move 0 | the actions equal `clip(c + p·pulse)` at every one of the 65 decisions; pulse decisions 47–52 for onset 4759 and n = 400, the same onset as DistArm's log; the residual changes the run (move-0 core rotation 0.806° → 1.046°); the θ = 0 run's actions are all exactly 0 |
| V4: `cmaes.py` self-test, a shifted 12-D ellipsoid (condition 10²) from x0 = 0, σ0 = 0.3 | converges to max error 1.2e-9 in 400 generations |
| V5: driver dry run, one generation of 10 on move 0 of 50323 | complete: 10 records, fitness 0.64–0.93 |

**Notes:**
- The dry run found a driver bug before the freeze: per-seed output folders were not created. It was fixed, and V5
  was rerun.
- `--smoke` does not stop on a pass, so its summary shows `found: false` although all 10 truncated runs pass
  (`FACT`). This is validation-only behaviour; Phases B and C use `stop_on_pass=True` as §4.
- `INFERENCE`: dev seed 50323 itself fails at dist80 under B1c. Its full-run fitness is 5.09, a per-move core slip
  above 1 mm. It is a dev seed and is not part of any phase.
- The evaluation records carry `passes` (§4 (4): G2 `pass` and not void) and `fixed_conditions` (§4 (6)). Only the
  confirmation run's `fixed_conditions` decides FIXED.

## 8. sha256 of the code run (`sha256_frozen.txt`)

- The 20 files of `../stress_b1c/sha256_frozen.txt`, unchanged since `ecd6d88`.
- The oracle files `cmaes.py`, `oracle_eval.py`, `oracle_driver.py`, `check_validation.py`, `validate.sh`,
  `jobs_baseline.txt`, `jobs_heldout.txt` and this file.

They are checked with `sha256sum -c` after each phase. Phase B starts only after this section is committed and
Phase A has passed its gate.
