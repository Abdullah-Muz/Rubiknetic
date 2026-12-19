# D52 — G5 scored-test infrastructure (S2 / S8): trial lists, runner, verdict, re-scorer

**Status: DRAFT — NOT IN FORCE — UNSCORED.** Written 2026-12-19 on branch `g5-s2-harness` (branched from
`g5-perception-kickoff` at `e32ff89`), before the G5 pre-registration is frozen. DECISION_LOG gate table: **G5 NOT
STARTED**; no placeholder is decided; G4 is not signed off. Nothing here is a G5 result.

Labels: `FACT` (code or test result in this branch), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

- `FACT`: **no MuJoCo simulation, physics step, compile or render was run** for D52. Every test drives the runner with
  a FAKE executor (`fake_executor.py`). The real render + estimate adapter (`src/rubiknetic/g5_scoring/real_executor.py`)
  is written but has **never run a line of `run_trial`**; `REAL_EXECUTION_ENABLED = False` and the CLI refuses
  `--executor real`.
- `FACT`: all code lives in new paths only: `src/rubiknetic/g5_scoring/` and `experiments/D52_g5_scored/`. No
  existing file was edited; nothing was added under a frozen path (`cube_logic` is imported, never extended).
- Sources (read-only): `experiments/D47_g5_perception/PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md` ("the draft"; S1-S8,
  H1-H7, PH-1..PH-23), `G5_DECISION_BRIEF_DRAFT.md`, `S2_BUDGET.md`, the D47 README; `src/rubiknetic/perception/`
  (contract, estimator, g6_adapter); the G6 offline tools on `g6-offline-tools` (`g6_integrity.py` attempt registry
  after review F2, `g6_draws.py`, `g6_exec.py`, `g6_rescore.py`, `g6_combined.py`) and the G4 runner
  `experiments/E9_scored_g4/run.py` on `main` — ideas reused, nothing imported across branches.

## 1. What is built (`FACT` for the code; every rule is a `PROPOSAL`)

| Component | Files | What it does |
|---|---|---|
| Placeholders | `g5_scoring/placeholders.py` | every PH the tools depend on, with the draft's proposal; `resolve(pid, mode)`: decided value, or the proposal in **smoke** mode (labelled `proposal_smoke_only`), or `None` in **scored** mode (criterion NOT_JUDGED, scored list refused) |
| 1. Seed / draw registry and trial-list builder | `g5_scoring/trials.py`, `build_trials.py` | S2 (non_bright n = PH-8, bright n = PH-12, bump n = 20) and S8 (PH-14 cells, only after G4 sign-off) lists from a registered block (PH-5a / PH-5c); cube state `random_scramble(25, draw_seed)`; cells interleaved by largest deficit, non-bright sub-conditions by PH-15; per-trial orientation (24 lattice orientations), arm-B posture (PH-13), bump camera / 1-3° / pan-tilt / sign drawn from `default_rng([52, draw_seed, 1])`; visual stream key `[52, draw_seed, k]` recorded for the executor; **skipped-draw rule** (solved / duplicate / development state, decided from the logical draw only, next reserve seed, r ≤ 5, ≤ 5 % skipped); list pinned by `registered_list_sha256`; `verify_list` rebuilds the list from its own parameters and must reproduce it exactly |
| 2. Scored runner | `g5_scoring/runner.py`, `runio.py`, `attempts.py`, `run_g5_scored.py` | one process; injectable executor (`describe()`, `run_trial(trial, config) -> (body, arrays)`); refusals before any start: list fails verification, `--pin` differs, scored list (G5 not frozen), **dirty tree** (tracked changes anywhere, untracked files under code paths), low memory, **undeclared attempt**; manifest (commit, environment, code SHA-256s, config, cells, trials, list SHA-256, placeholder snapshot, executor identity); per trial: compute cap (PH-16), memory gate (wait / interrupt), chained BEGUN line (with the STARTS SHA-256), executor, record (arrays → record → chained LEDGER line with the BEGUN SHA-256; temp file + fsync + `os.link`, never overwritten); MemoryError / OSError = interruption (re-run at resume), any other exception = VOID record (a failure); kill-resume at trial granularity, in-flight temporaries and orphan arrays to `_interrupted/` (logged), unledgered record reconciled; at most 6 starts |
| Attempt registry | `g5_scoring/attempts.py` | hash-chained `G5_RUN_ATTEMPTS.jsonl` **outside the run folder**, anchored twice (G6 review F2 design): a heads file (`*.heads.jsonl`) and the declaration's anchor in STARTS line 1; explicit `declare` step; a scored list can be declared once (no best-of); a smoke repeat is allowed and flagged |
| 3. Primary verdict | `g5_scoring/verdict.py`, `integrity.py`, `truth.py`, `stats.py`, `g5_verdict.py primary` | truth from the cube state (geometric route, own net layout), never from estimator output; executor label must equal it; contract check with D27's separately written `legality.py`; outcomes identified / confident_wrong / unknown (by reason) / void / no_record / never_started; per cell (never pooled): H1 (0 confident-wrong; exact one-sided bound ≤ 1 % with ≥ PH-6 reported), H2 (Clopper-Pearson vs PH-7 with n ≥ PH-8; bright vs PH-BRIGHT), wrong facelets ≤ 0.5 % of read, 0 wrong facelets in KNOWN states, UNKNOWN cap (PH-UNK), camera faults on unperturbed cameras (PH-3), bump rule (flagged or compensated within 2 px, step-10 A3); statuses INVALID / INCOMPLETE / REPORTED; stage_result PASS only if every criterion passes and none is UNDERPOWERED / NOT_JUDGED |
| Integrity | `g5_scoring/integrity.py` | INVALID on: manifest vs list mismatch, list not the deterministic rebuild, code SHA-256 change, STARTS / BEGUN / LEDGER chain breaks, cross-links (BEGUN → STARTS prefix, LEDGER → BEGUN prefix: cover the last line of a file), ledger vs record / array SHA-256s, record without ledger or BEGUN line, foreign or unlogged `_interrupted/` files, attempt registry (declaration, heads, anchor, repeat attempt) |
| 4. Independent re-scorer | `g5_scoring/rescore.py`, `g5_verdict.py rescore` | imports nothing from `g5_scoring` (static AST test with a positive control); truth by the **cubie route** (Kociemba tables → own facelet tables); legality by its own facelet → cubie parser; statistics by bisection on the binomial CDF; reads the manifest's trials and placeholder snapshot |
| Combined verdict | `g5_scoring/combined.py`, `g5_verdict.py combined` | primary INVALID stands; otherwise any disagreement in per-trial outcomes, per-cell counts, intervals (1e-4), criteria or stage result → RERUN_REQUIRED; lists what the re-scorer does not cover |
| Real adapter | `g5_scoring/real_executor.py` | thin adapter over the D47 code at `e32ff89` (render_step9 per-state body, AE metering, STEP9 + ALIAS10, step-10 A3 required shift); **never run** |
| Fake executor | `fake_executor.py` | valid observations built with the real `contract.CubeObservation` (so the record format is the real one); scripted behaviours for every outcome, contract violations, label disagreement, a "liar" executor, exceptions, bumps |

Tests: `FACT` — **88 tests pass** (`test_d52_trials.py`, `test_d52_runner.py`, `test_d52_verdict.py`,
`test_d52_rescore.py`, `test_d52_attempts_git_static.py`), WSL Ubuntu 24.04, `/home/fwdev/.venvs/rubiknetic`, one
process, 2026-12-19. They cover: four truth routes agree on 300 seeds (verdict geometric, re-scorer cubie, perception
`from_geometric`, D27 `logical_facelets`); list determinism, edits of every registered field, skipped-draw rule
(duplicate, development, reserve exhaustion, > 5 %), scored / S8 refusals; every runner refusal; kill at each of the
5 stop points then resume to a clean REPORTED verdict; OSError / MemoryError interruptions; void records; memory wait
and timeout; compute cap; resume refusals (edited record, foreign file, code / environment change, broken BEGUN
chain, registry rewrite, start cap); verdict outcomes, cells, intervals, H1 FAIL on one confident-wrong, INVALID on
contract / label problems and 8 tamper kinds, INCOMPLETE then ended; scored-mode NOT_JUDGED; re-scorer independence,
statistics agreement with scipy, legality agreement with D27; combined agreement on random fake runs and
RERUN_REQUIRED on 5 kinds of disagreement; dirty-tree detection on a throwaway git repository; CLI exit codes.

## 2. Placeholders the tools depend on (all undecided; proposals used only in smoke mode)

| PH | Used for | Draft proposal (smoke value) |
|---|---|---|
| PH-1 | config `camera_model`; the real adapter supports only `noiseless_pinhole` | pinhole, noise / blur held-out only (step 12 E4-1 proposes noise in S2: not wired) |
| PH-2 | config `exposure` | auto-exposure per observation |
| PH-3 | camera-fault criterion (max unperturbed faults) and bump rule in force | edge check ALIAS10; max 0; bump rule in force |
| PH-5a | S2 block | none proposed — a scored S2 list cannot be built |
| PH-5c, PH-5d | S8 block, held-out visual stream | none proposed; S8 also needs G4 sign-off |
| PH-6 | H1 PASS needs ≥ PH-6 reported states per cell | 300 |
| PH-7 | H2 line (exact lower bound) | 0.50 |
| PH-8 | non_bright n (and H2 minimum n) | 100 |
| PH-12 | bright n | 30 |
| PH-13 | arm-B postures | the 3 development postures as stand-in (planner postures do not exist yet) |
| PH-14 | S8 cells / held-out ranges | none (smoke uses `SMOKE_S8_CELLS`) |
| PH-15 | proportions within non_bright | clean : light_shade : pose_jitter = 1 : 1 : 1 |
| PH-16 | compute cap (summed record wall time, h) | 48 |
| **PH-UNK (new)** | UNKNOWN cap per cell (brief C5) | none → REPORTED by reason |
| **PH-BRIGHT (new)** | H2 line for the bright cell | none → REPORTED |
| ⟦FREEZE⟧ | `placeholders.PINNED_LIST_SHA256`, `G5_FROZEN`, `G4_SIGNED_OFF` | None / False / False |

Constants copied from the draft text (no PH id, equally not in force): 95 % confidence, H1 bound ≤ 1 %, wrong facelets
≤ 0.5 %, 20 bumps of 1-3°, compensated within 2 px, scramble length 25, 6 starts, 5 GB memory gate, the four fixed
cameras, excluded seed ranges 29800-29809 / 34000-34999 / 28151-28199 and development 34700-34739.

## 3. What has never run on real renders (`FACT`)

- `RealRenderEstimateExecutor.run_trial` (scene build, posing, lights, metering / exposure, bump rendering, required
  shift, estimate, record) — every line. The record format it produces was matched only through the fake executor
  using the real `CubeObservation.record()`.
- The runner, verdict, re-scorer and combined verdict on real estimator output (reason codes, `camera_faults`, the
  `cameras[].alignment.shift_px` field used for the bump rule).
- Runtime and memory per trial (`ASSUMPTION` from `S2_BUDGET.md`: ≈ 7 renders and one 13 s cold estimate per state;
  ≈ 1 GB RSS) — the runner holds one trial at a time.
- `INFERENCE`: the bump required-shift sign convention (true-camera plateau shift minus predicted mean displacement)
  must be checked against step 10's numbers at the first real use.

## 4. Commands (WSL, worktree root; one process; `free -g` ≥ 3 GB first)

```bash
export PYTHONPATH=$PWD/src OMP_NUM_THREADS=1
PY=/home/fwdev/.venvs/rubiknetic/bin/python
# tests
$PY -B -m pytest -p no:cacheprovider -q experiments/D52_g5_scored
# smoke list (unregistered block), declare, run with the FAKE executor, verdicts
$PY -B experiments/D52_g5_scored/build_trials.py --stage S2 --mode smoke --block 990000 990299 --out /tmp/g5s/trials.json
$PY -B experiments/D52_g5_scored/run_g5_scored.py declare --trials /tmp/g5s/trials.json --out /tmp/g5s/run --registry /tmp/g5s/reg.jsonl
$PY -B experiments/D52_g5_scored/run_g5_scored.py run --trials /tmp/g5s/trials.json --out /tmp/g5s/run --registry /tmp/g5s/reg.jsonl --pin <sha256>
$PY -B experiments/D52_g5_scored/g5_verdict.py combined --trials /tmp/g5s/trials.json --out /tmp/g5s/run --registry /tmp/g5s/reg.jsonl --json /tmp/g5s/verdict.json
# scored (refused today: placeholders undecided, G5 not frozen)
$PY -B experiments/D52_g5_scored/build_trials.py --stage S2 --mode scored --out experiments/D52_g5_scored/results/S2_trials.json
```

Exit codes: runner 0 complete, 2 refused, 3 interrupted (resume with the same command), 4 compute cap; verdicts
0 REPORTED, 1 INCOMPLETE, 4 INVALID / RERUN_REQUIRED. `--run-stopped compute_cap|abandoned` states that a run has
ended (missing trials then count as failures). The runner checks a real git tree only when run from a worktree WSL git
can read (`ASSUMPTION`: the scored run uses a WSL-git clone, because WSL git cannot read Windows-created worktrees).

## 5. Proposed hooks in existing files (diffs NOT applied; `PROPOSAL`)

1. **D47 render code as a function** (so `real_executor.py` delegates instead of mirroring `render_step9.main`):
   ```diff
   --- experiments/D47_g5_perception/render_step9.py
   +def render_posed_state(scene, seed, orient_R, arm_b, condition, rng, cams_render, calib, ae_cfg) -> dict:
   +    """One posed state: pose, lights, labels (3 routes), metering + exposed frames; returns images, exposures,
   +    labels and the estimator inputs. Body moved unchanged from main()'s per-state loop."""
   ```
   and `main()` calls it per state. Needs the parallel D47 worker's agreement (the file is on their branch).
2. **Sensor model (PH-1)** in the adapter after each render, if E4-1 is adopted:
   `img = sensor_noise.apply(img, level, rng=np.random.default_rng(visual_stream + [cam_index]))` (exact signature to
   be read from `sensor_noise.py` at that time).
3. **Test collection**: `pyproject.toml` `testpaths = ["tests"]` does not collect `experiments/D52_g5_scored`
   (G6 has the same layout):
   ```diff
   -testpaths = ["tests"]
   +testpaths = ["tests", "experiments/D52_g5_scored"]
   ```
4. **Seed audit**: once PH-5a / PH-5c are decided, add the G5 blocks to the D49 seed-audit registry
   (`g6-offline-tools`, `seed_audit.py`) and to `placeholders.SEED_EXCLUDED_RANGES` of the other gates.
5. **Pre-registration text** (draft §3.1, §4.1, §10 item 3): name these tools and fix the gaps of §6.

## 6. Gaps and contradictions found (`FACT` / `INFERENCE`)

- G1. PH-15 proposes clean : light_shade : pose_jitter : bright = 1 : 1 : 1 : 1, but PH-8 / PH-12 propose 100 non-bright
  and 30 bright. The builder applies PH-15 inside the non-bright cell only; the user must reconcile.
- G2. Draft H1 counts reported states over S2 + S8 + S7 (≥ 300); the tools judge H1 per cell (never pooled), so at
  the S2 sizes H1 is UNDERPOWERED by construction (`S2_BUDGET.md`: ≈ 95 reported states). A pooled H1 across stages
  would be a separate, registered rule.
- G3. PH-13 proposes planner postures from recorded tours, which do not exist; the smoke stand-in is the 3
  development postures.
- G4. The draft has no PH for an UNKNOWN cap (brief C5: caps after S3) or a bright pass line: PH-UNK and PH-BRIGHT
  are proposed new ids.
- G5. "0 wrong facelets from the bumped camera" (step-10 A3) cannot be attributed per camera from a fused reading; the
  tools count wrong facelets over the whole reading and judge the bump by flagged / compensated only.
- G6. The fused cell (brief E3-4), the real-pose cell (E3-7), S3 tours and S4 post-turn tests are not covered; the
  S8 held-out visual ranges (PH-14) are not wired into the real adapter.
- G7. A STARTS line followed by no BEGUN line (a start that ends before any trial) is protected only by the chain of
  later STARTS lines, not by a cross-link (`INFERENCE`: low risk; the manifest and attempt anchor are unaffected).
- G8. Independence of the re-scorer is code-level (same author, same draft), as for G6.
