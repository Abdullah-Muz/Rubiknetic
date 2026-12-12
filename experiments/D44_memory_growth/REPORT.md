# D44 — source of the per-simulated-second memory growth in G4 tours

UNSCORED analysis. Written 2026-12-12 from the analysing agent's report (the agent could not write this file).
No tracked file changed. Only development seed 29899 was simulated (one short run); the D10 pilot npz files were only
read. Labels: FACT, INFERENCE, PROPOSAL.

**Answer:** three Python containers each gain one entry per 200 Hz sample for the whole tour and are never trimmed.
Together they explain 1.05 of the 1.16 MiB per simulated second (91 %). More than half (0.64 MiB/s) is a diagnostic
log no tour code reads. It is not a MuJoCo or renderer leak: the growth is linear, deterministic and bounded by tour
length.

## Pilot data (FACT: `npz_inspect.json`, `reconcile.json`)

- Fit over the 6 D10 records: peak RSS = 513.2 MiB + 1.1614 MiB per simulated second, max residual 7.0 MiB
  (`peak_rss_mb` is `ru_maxrss/1024`, i.e. MiB).
- Timestep 0.5 ms; magnet steps / `sim_time_s` = 2000 exactly in every record.
- `.trace.npz`: `tr` float64 (N, 28), 191-197 rows per simulated second (mean 195.3).
- `.signals.npz`: 344-1240 keys `phase|key`, 88 B per sample (11 float64); sample count equals trace rows.

## Growth sources (MiB per simulated second)

Bytes per entry = RSS deltas on synthetic entries with the code's types and shapes; live deep sizes from the one real
run in brackets.

| # | Structure | Rate | Bytes/entry | MiB/s |
|---|---|---|---|---|
| C | `rca_run.RCAArm.log` (`G3_env/diagnostics/rca_core_physics/rca_run.py:128-269`): 24 lists, 12 small ndarrays per sample | 200/s | 3376 [2998] | **0.644** |
| A | `handoff.Handoff.trace` (`handoff.py:137-143`): 28-element list, 22 elements are 32-B numpy float64 scalars | 195/s | 1124 [1089]; 224 as an array | **0.209** |
| B | `signals.Monitor.samples` (`signals.py:110-113`): 7-key dict, 2 ndarray(3) + 5 floats | 195/s | 752 [674]; 88 as an array | **0.140** |
| D | end-of-tour copies alive at the peak: `np.array(h.trace)`, `mon.export()` (`seq_tour.py:978-979`) | once | 312 | **0.058** |
| | **Sum** | | | **1.052 (91 % of 1.161)** |

- Why C is there: the tour arm is `FreshArm -> Cage2Arm -> SquareArm -> RCAArm`; `RCAArm` sets `_rca_on = True` at
  the end of `__init__` and never resets it, so every 10 control steps it runs a full contact and magnet-pair analysis
  and appends to its log. Nothing in `seq_tour.py` or `handoff.py` reads `arm.log`.
- A and B are stored as Python objects at 5-9x their float64 array size.
- Checked and bounded (no per-step growth after t0): `AuditedSim` (snapshot replaced each step), `TwoArm.step`
  (per-phase maxima), `G3TwoArm` (traces off via `seq_tour.py:142` `trace=False`; F/T deque with `maxlen`),
  `SquareArm.sq_trace` (start sequence only), A7d buffers (0.15 s window, popped), magnet stats (counters), per-phase
  dicts (66-194 phases per tour, kB).

## Reconciliation

91 % explained by the in-memory trace and signals plus the unused RCA log. The remaining 0.11 MiB/s is attributed
(INFERENCE, not measured) to allocator fragmentation and per-operation allocations, e.g. `Handoff.a_ik_local`
compiling an arm-A `MjModel` on every call (`handoff.py:153`).

## The one live measurement (`live_29899.json`)

`free -g` showed 7 GB available (threshold 5 GB). Seed 29899, plan `d22_tour.json`, `seq_tour.run` unmodified, one
process, `timeout -s INT 290`, RSS and container lengths every 5 s. All three containers grow at 200.0 entries per
simulated second (C 199.9, A 200.0, B 200.0); deep sizes match the synthetic figures. The run reached 11.86 simulated
seconds (about 7 s start sequence); the RSS slope over the remaining 4.6 s is dominated by a one-off 46 MiB jump and
is not used — only counts and sizes are.

## Fix proposals (PROPOSAL; all touch FROZEN_PATHS controller files, so each needs the next pre-freeze pilot, which
P-193 already requires for the carry fixes)

- F1: turn off the RCA log in tours (saves 0.644 MiB/s, 55 %): `self._rca_on = False` at the end of
  `FreshArm.__init__`, or a flag on `RCAArm`. `_sample` only reads state (`mj_contactForce`, pure `ms.world`,
  `pair_forces(stats=None)`, `Rotation`), draws no random numbers and writes nothing to `d`, `ctrl` or controller
  state, so trajectories should stay bit-identical — to be confirmed with the existing bitwise prefix regression
  (`cmp_prefix.py`, 29899 c1, to handoff 5). Should also save some wall time (not measured). A runner-only variant
  (`run.py` setting `rca_run.EVERY` huge) is not recommended: it changes a frozen module's behaviour from outside the
  frozen set.
- F2: store the trace in preallocated float64 blocks (0.209 -> about 0.045 MiB/s); nothing reads `h.trace` during the
  tour, so the on-disk `tr` and the trajectory stay identical (`handoff.py`).
- F3: monitor samples as per-phase column arrays (0.140 -> about 0.02 MiB/s): riskier, the online rules read samples
  as dicts; not recommended before G4.
- F4: free the trace list once converted (0.058 MiB/s); automatic with F2.

Estimated full G6 solve (about 1930 simulated s, 513 MiB intercept kept; threshold by the P-186 (2) rule):

| Variant | Slope (MiB/s) | Peak | Threshold |
|---|---|---|---|
| As now | 1.16 | about 2.75 GB | 4.5 GB |
| F1 | about 0.52 | about 1.5 GB | 2.5 GB |
| F1 + F2 + F4 | about 0.27 | about 1.0 GB | 2.0 GB |
| F1 + F2 + F3 + F4 | about 0.15 | about 0.8 GB | 2.0 GB |

Recommendation: F1 (plus F2/F4 if wanted) on the carry-fix branch, proven trajectory-neutral by the 29899 prefix
regression; or accept the growth and set the G6 threshold from the now mechanically explained linear fit.

## Still open

The remaining 9 % (a tracemalloc diff over a long tour would close it); F1's wall-time saving; none of the fixes is
implemented.

## Files

`inspect_npz.py`, `run_inspect.sh`, `npz_inspect.json`; `synthetic_sizes.py`, `run_synthetic.sh`,
`synthetic_sizes.jsonl` (the RCA tracemalloc line was lost to a timeout on the rerun; its 3008 B/entry came from the
first run and is confirmed by the live 2998); `measure_live.py`, `run_live.sh`, `live_29899.json`,
`live_29899.jsonl`, `live_29899.log`, `live_free_before.txt`; `reconcile.py`, `reconcile.json`; `MUJOCO_LOG.TXT`
(MuJoCo's empty-prefix warning from the live run).
