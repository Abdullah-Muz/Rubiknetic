# FROZEN: CMA-ES authority oracle on dist57 (UNSCORED; P-164 (2), P-165)

Written **before any seed in this file was run** (2026-12-02). Parent: the P-165 decision-log entry, in the same
commit as this file.

The 80 N pre-registration (`../oracle_dist80/FROZEN.md`, `a852309` and `fb24774`) stopped at its Phase A gate: B1c
had 23/37 reachable failures, a rate of 0.62. The user approved option 1 of `../oracle_dist80/PHASE_A_REPORT.md` on
2026-12-02 ("approved"): the same design at 57 N, on new seeds.

**This file adopts `../oracle_dist80/FROZEN.md` §1–§6 word for word, with only these substitutions:**

| Item | 80 N file | This file |
|---|---|---|
| Region (cell) | `dist80`: 80 N peak | **`dist57`: 57 N peak** (`stress_run.py` `CELLS["dist57"]`, the stress map's pre-listed bisection level; same pulse shape, duration, body, timing and direction law) |
| Phase A / B seeds | 50712–50751 | **50792–50831** (40) |
| Phase C held-out seeds | 50752–50791 | **50832–50871** (40) |
| Records | `dist80_<arm>_<seed>.json` | `dist57_<arm>_<seed>.json` |

**Everything else is unchanged:**
- the Phase A gate: B1c n_valid ≥ 30, void ≤ 25 %, 0.10 ≤ reach_rate ≤ 0.50, otherwise STOP;
- the first 8 reachable failures are searched;
- the θ_k = (c_k, p_k) law and the pulse decisions;
- CMA-ES with x0 = 0, σ0 = 0.3, λ = 10, μ = 5, RNG [11, seed, k], at most 8 generations per move, stopping on the
  first passing generation;
- k\*, truncation, fitness f = 10·H + M, and the confirmation / FIXED conditions;
- the verdict: POSITIVE if FIXED ≥ ⌈searched/2⌉;
- Phase C only if POSITIVE (first 4, REPLICATED if at least 2 of 4);
- the 36 h cap, reporting, validation on dev seed 50323 only, and 40000–43099 reserved.

**The code** is a copy of `../oracle_dist80/` (`cmaes.py`, `oracle_eval.py`, `oracle_driver.py`,
`check_validation.py`, `validate.sh`). Only the cell string, the peak force (57.0), the seed ranges and the
directory paths are changed. `cmaes.py` is byte-identical. The 80 N files are not edited.

**Phase A** uses only the frozen stress harness (`../stress_b1c/stress_run.py --cell dist57`, `ecd6d88`) through
`jobs_baseline.txt`, and starts after this commit.

§7 (validation re-run at dist57 on dev seed 50323: V1–V5 as in the 80 N file) and §8 (sha256) are appended before any
Phase B evaluation. After §8, a bug stops the run; it is not fixed and re-run.

## 7. Validation (dev seed 50323 only; appended 2026-12-02 during Phase A, before any Phase B evaluation)

These are the checks of `../oracle_dist80/FROZEN.md` §7, re-run at dist57 (`validate.sh`,
`oracle_driver.py --smoke 50323 0 1` and `check_validation.py`). The result is in `validation_checks.json`: **all 9
checks OK**.

- **V1 (identity at θ = 0 vs `stress_run.py --cell dist57`):** identical in the G2 verdict, fail reasons, every
  per-move field, trial totals, t0 record, disturbance log and reachable flag. The peak applied force is 56.9996 N
  (the sampled half-sine).
- **V2 (truncation after moves 0 and 1):** identical to the full run.
- **V3 (action law):** decisions 47–52 for onset 4759; the residual changes move-0 core rotation from 0.294° to
  0.574°; the θ = 0 run's actions are all exactly 0.
- **V4 (`cmaes.py`, byte-identical):** passed earlier.
- **V5 (dry run, one generation of 10):** complete.
- **Note (`INFERENCE`):** dev seed 50323 passes at dist57 under B1c, while it fails at dist80.

## 8. sha256 of the code run (`sha256_frozen.txt`)

- The 20 files of `../stress_b1c/sha256_frozen.txt`.
- The oracle files `cmaes.py`, `oracle_eval.py`, `oracle_driver.py`, `check_validation.py`, `validate.sh`,
  `jobs_baseline.txt`, `jobs_heldout.txt` and this file.

They are checked with `sha256sum -c` after each phase.
