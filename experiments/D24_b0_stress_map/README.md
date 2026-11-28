# D24: B0 stress map (UNSCORED; G3 step 2, P-146 D1; pilot seeds 29700–29779; 2026-11-28)

**Why:** under G2's start conditions, G2's classical controller (B0) passed 128/128, so a residual policy cannot show
a success gain there. This map finds where B0 starts failing; those conditions define G3's training and held-out
distributions (the user's decision).

**What ran:**
- `stress_map.py`: 80 trials of "U U′ U2", B0 unchanged. G2's frozen runner, trial code and checks are used read-only.
- **One factor changed at a time:**
  - cube offset 1–5 mm in a seeded direction;
  - all six faces' start misalignment ±2–5°;
  - fingertip friction 0.4–1.0;
  - grip 10–50 N;
  - turner insertion depth ±1.5 / ±3 mm.
- Commit `b5deb88`, 8 workers, 6,239 s, one uninterrupted start. Magnets on (every record carries G2's magnet
  check).
- **`analyze.py`:** reports G2's full pass/fail and, separately, **turn OK**. Turn OK = all moves observed correctly
  with every per-move check, no guard stop, final state = oracle, integrity clean, **ignoring G2's pre-t0 limits** (a
  deliberate offset trips the 3 mm t0 limit by design).

## Results (`FACT`; `results/`, `summary.json`)
| Condition | n | G2 pass | Turn OK | Failure |
|---|---|---|---|---|
| base (G2's start draw) | 8 | 8 | 8 | – |
| offset 1 / 2 mm | 4 / 4 | 4 / 4 | 4 / 4 | – |
| offset 3 / 4 / 5 mm | 4 / 4 / 4 | 3 / 1 / 0 | **4 / 4 / 4** | the t0 offset > 3 mm (start rule only) |
| misalignment ±2 / ±3 / ±4° | 4 each | 4 each | 4 each | – |
| **misalignment ±5°** | 4 | **2** | **2** | core rotation > 2° in a move (2.24°, 2.26°, 2.68°; total 2.07°, 2.34°) |
| friction 0.5 / 0.6 / 1.0 | 3 each | 3 each | 3 each | – |
| **friction 0.4** | 3 | **1** | **1** | causality: layer motion 1–2 ms before the 0.5 N fingertip force, at the U2 grasp; the turns themselves were correct (turn error ≤ 0.11°) |
| grip 10 / 15 / 30 / 50 N | 3 each | 3 each | 3 each | – |
| depth −3 / −1.5 / +1.5 / +3 mm | 3 each | 3 each | 3 each | – |

Worst per-move values over all 80 trials: turn error 0.36°, F/T 0.49 N·m, core slip 0.22 mm.

## Reading (`INFERENCE`)
- **B0 is robust to grip, insertion depth, friction ≥ 0.5, misalignment ≤ ±4°, and (for the turns themselves)
  offsets up to 5 mm.** Offsets fail only G2's start rule, so they give a residual no room to help.
- **Two failure edges, both inside the target 10–50 % band:**
  - **Large layer misalignment (±5°): 2/4 fail.** The holding arm lets the core rotate more than 2° during U′/U2.
    A residual on arm B's roll or setpoint (a gentler, better-aligned roll) could plausibly reduce this.
  - **Low friction (μ 0.4): 2/3 fail the causality check** by 1–2 ms at the U2 grasp. The layer starts moving just
    before the fingertip force reaches 0.5 N. The turns are otherwise correct, so this is a narrow, check-specific
    failure. A residual during the close might change the timing; it is a weaker case for "RL improves the task".
- **Small samples (3–4 per condition):** the follow-up set (45 trials: misalignment 4.5–6°, friction 0.40–0.48, 5
  seeds each, seeds 29454–29498) sharpens both edges before the user chooses.
