# G3 step 3: B0 failure rate in the P-148 format, and throughput (UNSCORED; pilot seeds 50000–50039; 2026-11-28)

**What ran:** `run_b0_rate.py`, 40 episodes of `g3_env.py --mode eval --policy zero` (B0 through the G3 environment;
bit-identical to G2, `tests/test_g3_env.py`). P-148 format: 3 U-family moves, every face misaligned U(−m, m),
m ~ U(3, 6)°, start screening. One environment per process. The machine was quiet (another project paused by the
user). Commit `62e38c0`.

## B0 (`FACT`; `results/summary.json`)
- **33 scored episodes: 24 pass, 9 fail (27 %).**
- **7 of 40 starts void (17.5 %)**, screened out before arm B acts:
  - cubie penetration at setup;
  - t0 offset 3.03–3.04 mm (just over G2's 3 mm limit).
- **Every failure is excess core rotation:** 8 of 9 exceed G2's 2° per-move limit (often from the first move); seed
  50010 fails only the trial-level total (2.09° > 2°). Totals reached 2.05–3.50°. (Corrected 2026-11-28 after the G3
  document review; DECISION_LOG P-150 says "every failure core rotation > 2 deg in a move", which is true for 8 of 9.)

| Misalignment bound m | n | B0 pass | B0 fail |
|---|---|---|---|
| 3–4° | 6 | 6 | 0 |
| 4–5° | 14 | 9 | 5 |
| 5–6° | 13 | 9 | 4 |

## Throughput (`FACT`)
| Parallel environments | Decisions/s (total) | vs 1 environment |
|---|---|---|
| 1 | 0.67 | 1.0× |
| 4 | 1.56 | 2.3× |
| 8 | 2.65 | 3.9× |

One episode ≈ 215 decisions (3 × ~72); one environment ≈ 5–6 min per episode alone, ~8–10 min at 8 in parallel.

## Reading (`INFERENCE`)
- **There is room for RL:** B0 fails 27 % of P-148 starts, inside the 10–50 % band, with one physical failure mode (the
  holding arm lets the core rotate) that arm B's setpoint residual can plausibly influence.
- **Training cost is higher than estimated:** 2×10⁵ decisions per seed at 2.65 decisions/s ≈ **21 h per seed** on
  8 environments, plus void starts (~2 min each, ~17 % of starts unless the training seeds are pre-screened offline)
  and learner overhead. The P-146 plan (3 SAC + 3 PPO seeds at 2×10⁵) would take about **6 days** of computing.
