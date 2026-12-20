# D55 — Parallel-throughput benchmark protocol (pre-registered, UNSCORED)

**Status: PROPOSAL, not run.** Written 2026-12-19 on branch `g6-scaling-bench` (from `main` `3b9dfaf`). It answers
D48 decision D-1 (`experiments/D48_g6_groundwork/G6_GROUNDWORK_2026-12-18.md` §1.3, §4; gap C13): how much faster
does the machine finish tours when several run at once? No benchmark, MuJoCo simulation, compile or render has been
run for this protocol. Running it needs the user's go-ahead; it is meant to run **after the G4 PR2 pilot ends**.

Labels: `FACT` = committed record or code (source given); `INFERENCE` = arithmetic or reading done here;
`ASSUMPTION` = taken as true for planning, not checked; `PROPOSAL` = for the user to decide.

## 1. Question and decision it feeds

- `FACT` (D48 §1.3): past records disagree by about 3x on aggregate throughput at c = 2-8 concurrent tours
  (D28 3c pair: 1.2x at c = 2; G2 records: about 3.5x at c = 4). The G6 estimate for 30 solves at c = 4 spans
  2.3-5.7 machine-days because of it.
- Measured here: the **speedup S(c)** = aggregate simulated seconds per wall second at c workers ÷ the same at c = 1,
  for c = 1, 2, 3, 4 (6 optional), and the parallel efficiency S(c)/c.
- Decision fed (`PROPOSAL`): the worker count for G6 (and later G4-style blocks) under the memory cap, and the G6
  calendar figures. Rule in §7.4.

## 2. Workload (fixed; identical in every worker)

| Item | Value | Why |
|---|---|---|
| Executor | `experiments/D28_g4_planner/seq_tour.py`, **unchanged**, command line, one process per worker | the G4/G6 tour code; its SHA-256 is recorded |
| Seed | **29899** (hold `c1`) | `FACT`: development reserve 29875-29899, already used (P-173); in `seq_tour.SEEDS_OK`. Not a PR2 seed (28151-28162), not a D10 pilot seed (28145-28150), not in any held-out bank. No fresh seed is used. `bench.py` refuses the D10 pilot seeds and the whole G4 block 28151-28199 (PR2, round 3 28163-28172, G4 reserve 28173-28199; G6 uses none of it: G4 round-3 proposal rev 2, `g4-pr2-rca` `d028661`, on P-208; added 2026-12-20) |
| Plan | `experiments/D28_g4_planner/results/compiled/d22_tour.json` (on `main`) | `FACT`: the P-185 / P-194 bitwise regression workload (29899 c1); its SHA-256 is recorded. No `pilot_r2` or `pilot_d10` plan is read |
| Window | `--stop-after 2` (stop before handoff 3) | `FACT`: no simulated-time stop exists in the CLI; `--stop-after K` counts handoffs (`seq_tour.py:1163`). `INFERENCE` from the D46 regression record's stages: the tour then ends after turn L at about **96.6 simulated s** (ops: t0, turn U, B receive, A receive, turn L) |
| Outputs | each worker writes `tour_29899_<tag>.json` (and `.npz` arrays, deleted after reading unless `--keep-arrays`) | the record gives `sim_time_s` and `wall_s` (P-185 fields) |

All workers run the same deterministic tour, so every valid record must report the same `sim_time_s`; a difference
marks the entry invalid (workload changed). `ASSUMPTION`: contention measured on this 97 s prefix (turns and both
handoff kinds, no carry; it includes about 2-3 min of model build and t0 settling, D44 live log) transfers to full
solves. The ratio S(c) is less sensitive to this than the absolute RTF.

## 3. Levels, order, repetitions

- Levels **1, 2, 3, 4**; level **6** only on request (`--levels 1,2,3,4,6`, a recorded deviation; about +1.3-3.3 h).
- One **entry** = one level run once: c workers started together, the entry ends when the last one exits.
- **2 repetitions, ABBA order:** `r1_c1 r1_c2 r1_c3 r1_c4 r2_c4 r2_c3 r2_c2 r2_c1`, so a linear drift in host load
  cancels in the paired ratios; 60 s pause between entries.
- No scored seed, no gate, no pilot data is involved; the G4 pilot must not be running (§5).

## 4. What is measured

Per worker (bench.py): exit code, `sim_time_s` and `wall_s` from its record (executor-internal wall, includes model
build, excludes Python imports), process wall (spawn to reap), **peak RSS** (`ru_maxrss` from `os.wait4`, exact),
CPU seconds (`ru_utime + ru_stime`). Every 10 s: each worker's VmRSS / VmHWM / CPU ticks (`/proc/<pid>`), system
`MemAvailable`, `/proc/stat` CPU jiffies, load average and running tasks. Per entry: per-worker RTF
(`sim_time_s / wall_s`), mean per-worker RTF, aggregate RTF (sum), makespan aggregate (total simulated s ÷ longest
process wall), host busy cores and **foreign busy cores** (host busy minus ours), minimum MemAvailable. Provenance per
session: git HEAD, SHA-256 of executor, plan, bench.py, analyse.py and this protocol, Python, CPU count, MemTotal,
kernel.

## 5. Gates and abort rules

| Rule | Value |
|---|---|
| Refuse to start | any live `E9_scored_g4/run.py` process, any process with `E9_SCORED_G4_RESULTS` in its environment (the runner's spawned workers), any live `seq_tour` process (exit 3); MemAvailable < **8 GB** (exit 4) |
| Before each entry | the same process check (stop, resumable); MemAvailable ≥ 3 + 0.8 × c GB (c = 4: 6.2 GB), else wait, polling every 2 min, up to 30 min, then the entry is `skipped_low_mem` |
| During an entry | MemAvailable < **3 GB** at any 10 s sample → all its workers stopped (SIGTERM, then SIGKILL after 10 s), entry `aborted_low_mem`; every later entry at a level ≥ that one is `skipped_after_abort` (lower levels continue) |
| Worker timeout | 3 × the pessimistic expected worker wall (c = 1: 71 min; c = 4: 3.4 h) → entry `worker_error` |
| Time cap | 7.5 h of cumulative entry wall; later entries `skipped_time_cap` |
| Interrupt | Ctrl-C / SIGTERM / SIGHUP (unless under nohup) stops the workers; the entry keeps no `result.json` and is re-run from its start on resume; finished entries are never re-run |
| Resume | the same command; refused if the design, git HEAD, executor or plan bytes differ from the first start (exit 5); one bench per results folder (lock, exit 6) |

## 6. Budget (`INFERENCE` from `ASSUMPTION`s)

Planning values: RTF alone 0.068 (D42 / D46 runs of this workload to handoff 5: 190.72 simulated s in 2,773-2,813 s;
host load not recorded) and the D48 §1.3 scenarios (c = 3 and 6 interpolated). Printed by `--dry-run`:

| Design | optimistic | middle | pessimistic |
|---|---|---|---|
| levels 1-4, 2 reps (registered) | **3.5 h** | **4.5 h** | **6.3 h** |
| levels 1-4, 1 rep | 1.8 h | 2.2 h | 3.2 h |
| levels 1-4 + 6, 2 reps | 4.8 h | 6.3 h | 9.6 h (time cap applies) |

The ≤ 6 h target holds unless the machine is as contention-bound as the pessimistic scenario; then the 7.5 h cap
bounds the run. D10's quiet-host RTF (0.082-0.085) would make every figure about 20 % shorter.

## 7. Analysis (analyse.py; fixed before any data)

1. **Validity:** an entry counts only if `completed`, every worker exited 0 with a record and no `harness_error`,
   c workers present, and `sim_time_s` equal (1e-6 s) to the common value. Invalid entries are listed, not dropped
   silently. No exclusion for host load; foreign load is reported per entry.
2. **Speedup:** S(c, r) = aggregate RTF of entry (c, r) ÷ RTF of (1, r) of the same repetition (paired); the pooled
   c = 1 mean is used when that repetition's c = 1 entry is invalid (marked "pooled"). Efficiency = S/c. The makespan
   speedup is reported as a secondary.
3. **Uncertainty:** per level, the geometric mean over repetitions, min-max, and a 95 % Student-t interval on the log
   scale (n = 2 gives a very wide interval; it is reported as such, not narrowed).
4. **Recommended worker count** (`PROPOSAL` rule): memory cap c_mem = floor((MemAvailable − 2.0 GB floor) ÷ P), P =
   1.3 GB per full-solve process (D48 planning value; the bench's own peak RSS covers a 97 s prefix only and is
   reported, not used); default MemAvailable 9 GB (`ASSUMPTION`), and a table for 6 / 8 / 10 / 12 GB. Among measured
   levels ≤ c_mem: if S(2) < 1.5 → **c = 1** (D48 D-1); otherwise the **smallest c with S(c) ≥ 0.9 × the best S**
   allowed (diminishing returns; the throughput-maximising c is also printed).
5. **Calendar:** machine-days for 30 / 100 full solves at the recommended c, from 1,930 simulated s per solve and
   (a) the bench's own c = 1 RTF, (b) D48's 6.4 h alone; with the interval from item 3. Nearest D48 scenario at c = 2
   and 4 (log distance).
6. Every number stays `INFERENCE` from an unscored benchmark; it changes no gate or decision by itself.

## 8. Limits

- One workload, one 97 s prefix, two repetitions on a shared host whose other load is not controlled (recorded only).
- RTF and memory over a 32-minute (simulated) solve are not measured here (D48 §1.3 items 2-3; S2/S3 work).
- Speedups above 8 workers or with the other project paused are out of scope.
