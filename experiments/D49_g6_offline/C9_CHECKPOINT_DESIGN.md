# C9 — in-tour checkpoint / resume: design note (D49; DESIGN ONLY; UNSCORED; DRAFT)

**Status: design note. Nothing here is built, run or decided.** Written 2026-12-19 on branch `g6-offline-tools`
(worktree `C:\dev\Rubiknetic_wt_g6_offline_tools`). No MuJoCo simulation, compile or rendering was run; no frozen file
was changed. Gap C9 of `experiments/D48_g6_groundwork/G6_GROUNDWORK_2026-12-18.md` §2.2; decision D-6 there.

Labels: `FACT` (code read, file:line at `ebbc186`/`main da155ab`), `INFERENCE`, `ASSUMPTION` (not checked; to verify
before any build), `PROPOSAL` (for the user).

## 1. Problem

A stage-R solve is ≈ 1,930 simulated s, 6.4-9.4 h of wall time in one process (D48 §1.2, `INFERENCE`). The G6 runner
(`g6_exec.py`, like the G4 runner) resumes at **trial** granularity: an interrupted tour leaves no record and is
re-run from t0. Expected loss per interruption ≈ half a solve (3-5 h). An in-tour checkpoint would let a tour continue
from its last op boundary — but only if the continuation is **bit-identical** to the uninterrupted tour, otherwise it
is a different (and possibly cherry-picked) episode.

## 2. What state lives where (`FACT` unless marked)

| # | State | Where | In `mj_getState`? | What a checkpoint must do |
|---|---|---|---|---|
| S1 | Physics: time, qpos, qvel, act, ctrl, applied forces, mocap, eq_active, warm-start acceleration | `MjData` of the tour (built by `FR.FreshArm` → `TA.TwoArm`, `seq_tour.py:290`) | yes, with the full integration-state mask (`ASSUMPTION`: the installed MuJoCo's `mjSTATE_INTEGRATION` includes the warm-start; the solver's warm start changes the next step's result, so omitting it breaks bit-identity) | `mj_getState` / `mj_setState` on a model rebuilt identically (`ASSUMPTION`: the generated model and the magnet table are byte-identical; checked by the manifest's artifact SHA-256s) |
| S2 | Model | `MjModel` rebuilt per tour (same code, same XML, same calibration) | no (not state) | rebuild, then compare a model digest (e.g. the `model_audit` fields plus a hash of `opt` and sizes) with the one stored in the checkpoint |
| S3 | Passive magnet callback and its statistics | installed globally by `two_arm.py:401-442` (`H.install_magnets`, `ms.install()`); counters `mag_steps`, `mag_calls`, `mag_missing` and `ms.stats` (`max_near_tilt_deg`, `near_perpendicular`, `clamped_z`) (`two_arm.py:589-610`) | no | re-install the callback on the rebuilt model; restore the counters and `ms.stats` (they feed `magnets` in the record and criteria 5.1) |
| S4 | Step audit | `AuditedSim.steps`, `.violations` (`src/rubiknetic/cube_physics/rig.py:35-58`) | no | restore both; `steps` must continue (criteria check `steps == round(sim_time / dt)` and `sim_steps == steps`) |
| S5 | Controller state | `TwoArm`: impedance targets (`p_d`, posture reference `q0B`), integral action against joint friction (`two_arm.py:11`, `:53`), J7 command `[angle, rate, acc]` (`two_arm.py:455`), `j7_budget_used`, `acc` flags (e.g. `"rolling"`); `seq_tour` R2 roll freeze `ctl["r2_frozen"]` | no | explicit `to_state()` / `from_state()` per object; any field missed changes the next command |
| S6 | Random number generators | `SG.Monitor.rng = default_rng([seed, 26])` — F/T noise per monitor sample (`signals.py:93`, `:116-117`); `G3TwoArm._ft_rng = default_rng([3, seed, 1])` (`residual_arm.py:254`); `TwoArm.ft_rng = default_rng(29000)` (`two_arm.py:457`); the residual policy is `ZeroResidual` (no draws; `RandomResidual` exists but is not used, `residual_arm.py:195`, `:210`) | no | save and restore `bit_generator.state` of every generator (plain dicts); a missed generator changes every later noisy reading and therefore the online rules |
| S7 | Monitor | `Monitor.k`, `.samples` (every 200 Hz sample per phase), `.tare`, `.online` (`signals.py:91-104`) | no | restore all; the A7d windows, the P4 carry rule and the record's `online_decisions` read them |
| S8 | Online rules and tour bookkeeping | locals of `seq_tour.run` captured by closures (`on_sample`, `step_hooked`, `a7d_arm` / `a7d_finish`, `watch_*`; `seq_tour.py:317-420`): `ctl` (R2 state, A7d window and watch buffer, carry-loss rule state, retries, `chain_watch`, `seen`), `logs`, `stages`, `phases`, `poses`, `pose_t`, `expect`, `turns`, `nomA`, `pBn`/`RBn`, `k`, `completed`, `n_ops_done`, the partial `rec` | no | **not restorable as written**: the op loop must become an explicit state machine whose whole state is one serialisable object (a change to a G4-frozen controller file) |
| S9 | Handoff object | `Handoff.trace` (`TraceBlocks`, float64 blocks, P-194 F2), `.phase`, `.k`, `.unsupported_steps`, `first_unsupported_t`, `min_support` (`handoff.py:133-182`, `:668`) | no | restore; the trace is the largest item (≈ 47 KB per simulated s on disk, D48 §1.1) — store an offset into an append-only trace file instead of copying it |
| S10 | Module globals | `TA.SIM_STARTED`, `TA.K_P`, `TA.OPEN_MIDTURN` (set per op, reset at `seq_tour.py:1193-1194`), `SQR.SQ` (frozen arm set), `TR.configure` (insertion by hold), `FR.FreshArm.T0` / `ABORT_IF_VOID`, `seq_tour.FAULT` / `FAULT_OP` / `SCORED_SEEDS` | no | re-establish by the same start code, then compare with stored values |
| S11 | Python / NumPy runtime | allocator state, thread count, BLAS | no | must not influence results: thread pins (`OMP_NUM_THREADS=1` etc.) and the same environment (manifest `ENV_COMPARED`) |

`INFERENCE`: `mj_getState` covers S1 only. Everything that decides the robot's next command or the record's audit
(S3-S9) lives in Python objects, much of it in closures. This is why D48 sized C9 as large.

**Checkpoint granularity (`PROPOSAL`):** only at **op boundaries** (after a handoff, carry or turn has completed and its
stage is marked), never inside a phase: phases are straight-line code calling `h.step(n)`, so a mid-phase checkpoint
would need generator-level control flow that does not exist. Between ops the live state is smallest (no A7d window or
carry rule armed).

## 3. How a bitwise resumed-vs-uninterrupted proof would run (`PROPOSAL`)

Prerequisite (`FACT` claimed by the code, to re-check): two uninterrupted runs of the same tour on the same machine
and environment are bit-identical (`seq_tour.py:30`: "clean tours run bit-identically to 19abe86"). Without this, no
resume proof is possible.

1. **Digest stream.** The executor writes, at every op boundary, a digest: SHA-256 over S1 (`mj_getState` bytes),
   S3-S9 serialised canonically (sorted keys, float64 bytes), and every generator state. Audit only (no RNG draw, no
   extra `mj_forward`), like the P-185 audit fields.
2. **Reference run.** Tour T uninterrupted → record R0, arrays A0, digest list D0.
3. **Resumed runs.** For each op kind (A→B handoff, B→A handoff, carry, turn) choose a boundary b; run T with a
   checkpoint at b, **kill the process** (SIGKILL, not a clean exit), restore in a fresh process, continue → R1, A1, D1.
4. **Comparison (all must hold):** D1 == D0 element by element; A1 == A0 byte for byte (trace, signals); R1 == R0
   after removing wall-clock fields only (`wall_s`, `loadavg_*`, `free_mem_gb_start`, `peak_rss_mb`, `mem_wait`, and
   the checkpoint disclosure block itself). Any difference fails the build, not the tour.
5. **Sensitivity (negative controls):** the same procedure with (a) one generator state not restored and (b) the
   warm-start omitted from the physics state must FAIL the comparison; otherwise the comparison is too weak.
6. **Coverage:** ≥ 2 seeds × both holds × the 4 op kinds on six-move tours (8+ pairs), then one full stage-S solve
   with resumes at three boundaries. Repeat after any controller or MuJoCo change.

## 4. Integrity: hidden mid-episode reset (`INFERENCE` / `PROPOSAL`)

G6's pass text requires that a solve "must not require hidden mid-episode reset". A bit-identical resume restores the
state the episode already had, so it is not a reset to a *different* state; it becomes acceptable only if it is
**disclosed, verifiable and cannot select outcomes**:

- **Disclosure:** every resume is in the record (checkpoint boundary, op index, SHA-256 of the checkpoint file, wall
  time lost) and in STARTS; resumed solves are reported separately so a reader can exclude them.
- **No selection:** a resume is allowed only after an interruption that left no record (process died). A checkpoint
  is never used after a recorded failure; and because the continuation is deterministic and hash-checked, re-running
  from a checkpoint after a failure would reproduce the failure — changing anything (seed, generator state, code) breaks
  the hash and voids the solve.
- **Verifiability:** checkpoint files are write-once (temporary file, fsync, `os.link`), hashed in the ledger, kept with
  the arrays; the verdict re-checks the digest chain of a resumed record against its checkpoint hashes.
- **What `hidden_reset` cannot see** (`FACT`, `g6_verdict.hidden_reset` docstring): a reset that rewinds and replays
  bit-identically. With checkpoints that is exactly the allowed case, so the disclosure block, not the record's time
  series, is the evidence. A pre-registration must say this explicitly.
- **Weaker alternative** (D48 §3.4): a disclosed "segmented solve" without bit-identity is a different claim and does
  not meet G6's pass text.

## 5. Cost estimate (`INFERENCE`)

| Item | Effort | Machine time | Notes |
|---|---|---|---|
| Restructure `seq_tour.run` into a resumable op-boundary state machine (S8), object `to_state/from_state` (S3-S7, S9) | 4-7 days | — | changes a G4-frozen controller file: only after G4 sign-off, and non-resumed tours must stay bit-identical to the signed-off code (re-prove) |
| Digest stream + checkpoint writer + restore path (S1, S10 checks) | 1-2 days | — | `ASSUMPTION`s on `mj_getState` contents and model rebuild identity to verify first |
| Runner integration (resume from checkpoint vs t0, ledger of checkpoints, disclosure block, verdict check) | 1-2 days | — | offline, fake executor as in `test_d49_exec.py` |
| Bitwise proof (§3: 8+ six-move pairs incl. negative controls, one stage-S solve with 3 resumes) | 1 day setup | ≈ 2-3 machine-days | six-move tour ≈ 1.7-2.5 h; each pair = 2 tours; stage-S ≈ 3.3-4.8 h per run |
| **Total** | **≈ 7-12 working days** | **≈ 2-3 machine-days** | consistent with D48's 5-10 days plus proof |

Checkpoint size: S1 is kilobytes; with S9's trace as an offset into an append-only file, a checkpoint stays small (the
monitor samples S7 grow with the tour: `ASSUMPTION` tens of MB at solve length; keep the last two checkpoints).

Benefit at D48's trigger rate (1 interruption per 10 solves): ≈ 0.1 × 4 h = 0.4 h saved per solve, ≈ 12 h over 30
solves — far below the build and proof cost. Break-even needs roughly ≥ 1 interruption per 2-3 solves over a 30-solve
block (`INFERENCE`).

## 6. Recommendation (`PROPOSAL`, consistent with D48 D-6 a)

1. **Do not build C9 for the first G6 stages** (S1 compile, S2 partial solve, S3a/S3b first solves, and not for the
   first registered block). Interrupted solves restart from t0 and count once (outline §5.3); this keeps every solve
   an uninterrupted episode and avoids the hidden-reset question entirely.
2. **Count interruptions** (they are already visible: STARTS lines and records with `start_k > 1`; the G6 runner's
   `run_verdict` reports per-trial status). Reconsider C9 only if interruptions reach **≥ 1 per 10 solves** over
   S2-S5 (D48's trigger), or if running at c > 1 (C13) raises the out-of-memory rate.
3. **Cheaper levers first:** the per-trial memory gate (already in `g6_exec.py`), quiet-host scheduling, stage S
   (≈ half the tour length), and fixing the causes of interruptions.
4. If C9 is ever built: op-boundary checkpoints only, the §3 proof with negative controls before any use, the §4
   disclosure rules registered in the pre-registration, and the controller change made only after G4 sign-off.
5. A small offline piece that would help even without C9 (not built here): a record/array comparison tool that
   ignores only wall-clock fields — useful for re-checking the "bit-identical clean tours" prerequisite.
