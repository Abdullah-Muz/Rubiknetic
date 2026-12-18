# D48 — G6 groundwork: throughput, pipeline gaps, reliability budget (2026-12-18)

**Status: UNSCORED analysis and `PROPOSAL`s only. Not a decision, not in force.** Written on branch `g6-groundwork`
(from `main` `b585661`) in worktree `C:\dev\Rubiknetic_wt_g6_groundwork`. No MuJoCo simulation, compile or rendering
was run. No existing file was changed; the decision log and master spec are untouched. Inputs are committed records
plus one read-only `/proc` sample of the running round-2 pilot worker (§1.4). The arithmetic is in `calc.py`
(output `calc_out.json`, a few seconds, pure Python + scipy).

**Labels:** `FACT` = committed record, report or decision (source given); `INFERENCE` = arithmetic or reading done
here; `ASSUMPTION` = taken as true for an estimate, not checked; `PROPOSAL` = for the user to decide. **Every number
about G6 below is an estimate.** No G6 run, compile or full-solve plan exists.

This note extends `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md` ("the G6 brief") and
`experiments/PHASE_6_G6_PLAN_DRAFT.md` ("the G6 draft"). It does not repeat their tables unless a number changed.

---

## 0. Summary (`INFERENCE` unless marked)

- **Per solve (about 98 ops, about 1,930 simulated s):** 6.4 h wall alone on a quiet host, 9.4 h on a busy one; plan
  compile about **40-53 CPU-minutes, single-threaded per plan** (the G6 brief's "15-17 min on 3 workers" is wrong:
  `compile.py` runs one plan in one process; three workers compile three plans at once, not one plan faster).
- **Memory per tour process:** about **1.0-1.5 GB** for a full solve after F1/F2, against 2.7 GB before. D44
  predicted 0.27 MiB per simulated s after the fixes; a 27-minute live read of the round-2 pilot worker (F1/F2 code)
  grew 0.0275 MiB per wall second, i.e. **0.32-0.50 MiB per simulated s** at RTF 0.085-0.055: well below the old
  1.16, somewhat above D44's estimate (§1.4; one tour, partial, unjudged). Planning value P ≈ 1.3 GB.
- **Parallel capacity of this machine:** memory allows about 4 solve processes when the other project leaves
  ≥ 6-7 GB free, about 8 only when ≥ 10-11 GB is free. CPU scaling is the open question: the only G4-tour
  measurement (D28 3c, two tours) gave **1.2×** throughput at c = 2; G2 records (a related two-arm model) imply about
  **3.5-4×** at c = 4-8. A one-day throughput probe decides between these (D-1 below).
- **Calendar (machine-days, every attempt run to completion, compile excluded):**

  | Solves | c = 1 (quiet / busy) | c = 4 (pess / mid / opt) | c = 8 (pess / mid / opt) |
  |---|---|---|---|
  | 30 | 8.0 / 11.8 d | 5.7 / 3.3 / 2.3 d | 5.3 / 2.9 / 2.0 d |
  | 100 | 26.7 / 39 d | 19.1 / 11.1 / 7.6 d | 17.8 / 9.5 / 6.5 d |

- **Reliability is still the binding constraint.** At 98 ops, solve success S = 50 / 80 / 95 % needs a uniform
  per-op failure rate ≤ **0.70 / 0.23 / 0.052 %**. D10 measured 5.2 % (`FACT`), i.e. S ≈ 0.5 %; even D10's most
  optimistic sensitivity case (0.9 %) gives S ≈ 42 %. Showing S ≥ 80 % directly needs **14 consecutive clean
  solves** (0 failures); showing it through per-op evidence needs ≥ 1,322 clean ops (about 45 G4 tours) and relies on
  the independence `ASSUMPTION`.
- **Round-2 pilot (PR2):** launched 2026-12-18 20:33 UTC from `main` `2276c24`; at the time of writing the first tour
  was still running and **no PR2 record exists**. Nothing here uses PR2 outcomes.
- **Biggest pipeline gaps:** a G6 runner/verdict (scrambled start semantics, solved check, seeds), full-solve compile
  (never run), the seed guard and `RETRY_MAX_TOUR = 3` in frozen executor code, and no in-tour checkpoint. Most can be
  built and unit-tested without long simulation; compile-at-length, long-tour drift and parallel throughput cannot.

---

## 1. Throughput and parallelism

### 1.1 Inputs (`FACT`)

| Quantity | Value | Source |
|---|---|---|
| Machine | 16 logical CPUs (8 cores × 2 SMT), 14.8 GB RAM + 4 GB swap in WSL, shared with another project | `nproc`, `free -m` read 2026-12-18 20:52 UTC; G6 brief §2.1 |
| Free memory now | 11.7 GB available, load 4.3-4.9, while PR2 tour + other project (1.1 GB, 100 % CPU) + another agent's render probe run | same read |
| Free memory at D10 tour starts | 6.86-13.5 GB | G6 brief §2.1 |
| G4 tour RTF alone, quiet host | 0.0824-0.0854 (4 D10 tours, load ≈ 1 at start) | D10 records `s28147-s28150.json` |
| G4 tour RTF alone, busy host | 0.0550 (load 2.6), 0.0583 (load 9.3) | D10 `s28145`, `s28146` |
| G4 tour RTF, two at once | about 0.051 each (D28 3c, commit `19abe86`, host load not recorded) | G6 brief §2.1 |
| G4 dev regressions, single tour, load not recorded | 0.0516 (p185, pre-F1), 0.0678 (D42, F1+F2), 0.0688 (D46, F1+F2), 0.0694 (28129), 0.0721 (D46 s28148) | `tour_*.json` `sim_time_s / wall_s` |
| G2 scored run (different, related two-arm turn model) | `run.py all --jobs 8`, 138 records in 11,519 s, other project paused; per-process wall sum 90,760 s (mean concurrency 7.9); median per-process RTF **0.043**; aggregate 0.348 simulated s per wall s | `E8_scored_g2/G2_REPORT.md` §5, `results/**/*.json` |
| G2 smoke runs (5 trials at once, default `--jobs 8`) | per-process RTF median 0.065 / 0.085 / 0.061 (three runs) | `E8_scored_g2/smoke_*/results` |
| G2 pilots at 7-8 workers (other project running) | median per-process RTF 0.057-0.059 (pre-magnet pilots), 0.043 (pilot 4, magnets) | `E8_scored_g2/pilot*/results` |
| Peak RSS model before F1/F2 | 513 MiB + 1.161 MiB per simulated s (6 D10 tours) | D44 `REPORT.md` |
| F1/F2 merged | RCA log off in tours (F1), trace in float64 blocks (F2); expected slope about 0.27 MiB/s | P-194; D42; `seq_tour.py:291` |
| Record size on disk | 47 KB per simulated s (D10: json + trace.npz + signals.npz, e.g. s28146 25.7 MB for 544 s) | D10 file sizes |
| Compile time | 24.2-32.2 CPU-s per compiled op, one process per plan (`compile_batch` uses a Pool over plans); 118/118 six-move plans compiled on the k8 sets; DFS expansions 1.11 per op pooled (max 17 extra per plan); `MAX_EXPANSIONS = 400` | `D28_g4_planner/results/compile_batch_k8_L6.json`, `compile_pilot_d10_k8x56.json`, `compile_pilot_r2_k8x568.json`; `compile.py:650` |

### 1.2 Per-process cost of one full solve (`INFERENCE`; `ASSUMPTION`: per-op simulated time and RTF stay constant over a 3.5× longer tour)

| Item | Estimate | Basis |
|---|---|---|
| Ops | 98.4 (58.9 handoffs, 18.5 carries, 20 turns, t0) | D35 via G6 brief §1.1 |
| Simulated time | about 1,930 s (32 simulated minutes, not 15) | G6 brief §2.2 |
| Wall time, alone | **6.4 h** quiet, **9.4 h** busy | 1,930 / 0.0837 and / 0.057 |
| Peak RSS | **about 1.0-1.5 GB** after F1/F2 (513 + 0.27-0.50 × 1,930 MiB; planning value 1.3 GB); 2.7 GB without them | D44 table; live read §1.4 |
| Disk per solve record | about 90 MB (47 KB/s × 1,930 s) → 2.7 GB for 30 solves, 9 GB for 100 | D10 sizes |
| Compile of the solve plan | 98.4 × 24-32 s = **40-53 CPU-min**, one core | compile summaries; linear in ops (`ASSUMPTION`) |
| Solver | ≈ 9 s mean at target 20 / 30 s, 97 MB | G6 draft §5.3 |
| Planner | ≈ 0.8 s per solution | G6 draft §6 |

Failed attempts stop at the first failure, so at low S an attempt costs 0.4-0.7 of a full solve (G6 brief §2.2).

### 1.3 How many tours can run in parallel (`INFERENCE`; scenarios are `ASSUMPTION`s)

**Memory.** Need ≈ c × P + 2.0 GB floor (P-193 floor). With P = 1.0 GB (D44 estimate): c = 1: 3.0 GB, 2: 4.0,
4: 6.0, 8: 10.1 GB. With P = 1.3 GB (planning value from §1.4): c = 4: 7.2 GB, c = 8: 12.4 GB. With the old 2.7 GB:
c = 4 would need 12.8 GB (does not fit). So after F1/F2 memory permits **c = 4 on most observed days** (6.9-13.5 GB
free at D10 starts; 8.2-12.1 GB during the §1.4 read) and c = 8 only when the other project is light. The runner's
per-tour free-memory gate (`run.py` P-186 (3)) already defers submissions when memory is short.

**CPU.** 8 physical cores; the other project typically holds 1-2 cores; other agents' jobs come and go.

| Scenario (aggregate throughput vs one tour alone, quiet) | c = 2 | c = 4 | c = 8 | Evidence |
|---|---|---|---|---|
| Pessimistic: saturates early | 1.2× | 1.4× | 1.5× | D28 3c pair (one measurement, old commit, host load unknown) |
| Middle | 1.5× | 2.4× | 2.8× | none: placed between the two |
| Optimistic: G2-like | 1.9× | 3.5× | 4.1× | G2 at 8 workers 8 × 0.043 / 0.084; G2 smoke at 5 workers 0.061-0.085 each (`ASSUMPTION`: G2's single-process RTF ≈ the G4 tour's 0.084, never measured) |

Reading:
- The two sources disagree by about 3×. The D10 busy-host tours (a tour slowed only 1.45× by about 9 foreign
  runnable threads) fit the optimistic side better than the 3c pair does, but they measure slowdown from foreign load,
  not tour-on-tour contention.
- Beyond 8 processes SMT siblings share cores; nothing here supports c > 8, and with the other project running c = 8
  already oversubscribes physical cores.
- **Practical ceiling today (`INFERENCE`): c = 4** (memory fits on most days, CPU leaves room for the other project);
  c = 8 is worth it only if the probe shows the optimistic curve and the other project is light.

**What must be measured before trusting any of this (none can be inferred from records):**
1. **Contention slowdown:** RTF per tour at c = 1, 2, 4 (and 8 if memory allows) on identical unscored tours of
   development seeds, same commit, host load and `MemAvailable` logged every 60 s. A 6-move tour at c = 4 is about
   2-3 h; the whole probe fits in about one machine-day.
2. **Peak RSS after F1/F2** at tour lengths ≥ 500 simulated s (PR2 records will give this for six-move tours at no
   extra cost; a full solve needs S2/S3).
3. **RTF constancy over a long tour** (state growth, drift): only S2/S3 can show it.
4. **Compile time and failure at solve length** (S1): 5-10 full plans.
5. **Interruptions per machine-week** on this shared host (memory events, reaper, reboots): with 6-9 h tours and no
   in-tour checkpoint, each interruption costs a whole attempt.

### 1.4 Live read of the round-2 pilot worker (read-only; `FACT` as read, `INFERENCE` as interpreted)

`/proc/<pid>/status` (VmRSS, VmHWM) of the PR2 tour worker was read every 30 s by
`rss_sample.sh` (no signal, no ptrace; nothing written in the pilot tree). Samples are in `rss_pr2.log`.
See §1.4.1 for the numbers. This is one tour, the first of PR2, partial and unjudged; simulated time is not visible
from outside, so the per-simulated-second slope uses the D10 RTF range (0.055-0.085) as an `ASSUMPTION`.

#### 1.4.1 Numbers

55 samples, 2026-12-18 20:53:11-21:20:12 UTC, worker pid of the first PR2 tour, worker age 1,186-2,810 wall s
(`rss_fit.py` → `rss_fit.out`):

| Quantity | Value |
|---|---|
| VmRSS | 559.5 → 608.6 MiB (VmHWM = VmRSS throughout: no earlier, higher peak) |
| Least-squares slope | **0.0275 MiB per wall s** (end-to-end 0.0303) |
| Converted, RTF 0.085 / 0.07 / 0.055 | 0.32 / 0.39 / 0.50 MiB per simulated s |
| Expected per wall s before F1/F2 (1.161 × RTF) | 0.064-0.099 MiB per wall s, i.e. 2.3-3.6× the observed |
| Host during the read | load 3.9-5.9; MemAvailable 8.2-12.1 GB (other project and another agent's jobs running) |

Reading (`INFERENCE`):
- The growth is clearly below the pre-fix rate, so F1/F2 act as intended in the running code.
- It is about 1.2-1.9× D44's post-fix estimate (0.27). D44 left 0.11 MiB/s unexplained (allocator, per-op
  allocations such as `Handoff.a_ik_local` building an `MjModel` per call), and the samples show steps at what look
  like op boundaries, so a 27-minute window over-weights them. Not resolved here.
- Full-solve peak at the observed slope: 513 + (0.32-0.50) × 1,930 ≈ 1.10-1.48 GiB. **Planning value 1.3 GB**; the
  PR2 records' `peak_rss_mb` (six-move tours, F1/F2 code) will give the first proper fit.

### 1.5 Calendar estimates (`INFERENCE`; 1 week = 168 machine-hours; compile, pilots, resumes and G5 rendering excluded; every attempt run to completion)

| Solves | c = 1 quiet | c = 1 busy | c = 4 pess / mid / opt | c = 8 pess / mid / opt |
|---|---|---|---|---|
| 30 | 192 h = 8.0 d | 282 h = 11.8 d | 137 / 80 / 55 h = 5.7 / 3.3 / 2.3 d | 128 / 69 / 47 h = 5.3 / 2.9 / 2.0 d |
| 100 | 641 h = 26.7 d | 941 h = 39.2 d | 458 / 267 / 183 h = 19.1 / 11.1 / 7.6 d | 427 / 229 / 156 h = 17.8 / 9.5 / 6.5 d |

- **Compile on top:** 30 plans = 20-26 CPU-h (about 7-9 h wall on 3 workers); 100 plans = 66-88 CPU-h (about
  22-29 h on 3 workers), plus replacements for plans that fail to compile (§2, item C3). Compile can run ahead of the
  block, on spare cores, but competes with tours for CPU.
- **At low S** failed attempts end early: multiply tour hours by about 0.4-0.7 (G6 brief §2.2).
- Disk: 30 solves ≈ 2.7 GB, 100 ≈ 9 GB of records (above the 5 GB disk floor of P-189 only for the 100 block).

---

## 2. Full-solve pipeline: what exists vs what G6 needs

Sizes are rough engineering estimates (`INFERENCE`). "Offline" = can be built and unit-tested with pure Python on
committed records and synthetic inputs, without MuJoCo stepping.

### 2.1 Exists (`FACT`)

| Component | Where | G6-relevant state |
|---|---|---|
| Independent cube oracle (two models) | `src/rubiknetic/cube_logic/` (G2-frozen) | cubie + geometric models cross-checked; `observe` reads the sim; per-turn audit in tours |
| Scramble generator | `cube_logic/scramble.py` `random_scramble(length, seed)` | legal random walk (no same-face repeats); not uniform over states |
| Solver | `src/rubiknetic/cube_solve/solver.py` | two-phase, verified by both models; target 20 / 30 s ≈ 9 s mean, 100/100 solved (G6 draft §5) |
| Graph planner | `D28_g4_planner/planner.py` | static; planned 80/80 G6 solutions on the current set (D35) and 150/150 + 1,000 alternatives on the P-184 set (G6 draft §6) |
| Motion compiler | `D28_g4_planner/compile.py`, `compile_batch.py` | DFS over A's IK branches, P1 continuity, 10 mm stand gate; **only six-move plans ever compiled** (118/118 OK) |
| Executor | `D28_g4_planner/seq_tour.py` | runs any compiled plan; online rules A2/I1, A7d (C2c), P2 guard, P4 carry loss; oracle audit per turn (audit only); `RETRY_MAX_TOUR = 3`; seed guard `SEEDS_OK = (29875-29899, 28100-28199)` or runner-passed scored seeds |
| Runner | `E9_scored_g4/run.py` | manifest/ledger/STARTS integrity, kill-and-resume at **trial** level (an interrupted tour is re-run from its start), free-memory gate, compute cap 120 h (G4), scored concurrency 1; checks each plan against `random_scramble(SEQ_LEN = 6, draw)` |
| Verdict | `E9_scored_g4/criteria.py`, `verdict.py` | G4 criteria (six-move tours) |
| Memory fixes | F1/F2 (P-194) | merged; full-solve peak ≈ 1.0-1.5 GB expected |

### 2.2 Gaps

| # | Gap | What G6 needs | Size | Offline? | Notes |
|---|---|---|---|---|---|
| C1 | **Scramble realisation** | The sim always starts from the solved home assembly (`t0_solved`). G6 needs a cube that *reads* as scramble X at t0 | Recolouring (logical relabel of pieces): small, about 1 day. Physical scrambled assembly: medium-large plus physics validation | Recolour: yes. Assembly: no | `INFERENCE`: with recolouring, a G6-preparation run is physically the same as a G4-style tour of the 20-move solution from home; only the claim and the verification mapping differ. That is honest only if stated as "colour-solved" (G6 draft §8.3; user decision D-3) |
| C2 | **Scramble/solution pipeline** | registered draw rule → `random_scramble(L_s, draw)` (or a uniform random-state sampler) → solver (target 20) → planner → compile; scramble recorded by both cube models | small (1-2 days) for a driver script; uniform sampler + tests about 1 day | yes (except the compile step's cost) | New package or experiment folder (`cube_logic` is G2-frozen). Draw offsets must avoid 600000-602999 (G6 draft §10) |
| C3 | **Compile at solve length** | about 98 ops per plan; failure rate and time unmeasured | none to build; S1 = 5-10 plans, about 40-53 CPU-min each | needs MuJoCo kinematics (no stepping), 2-4 h wall on 3 workers | `INFERENCE`: 0 failures in 2,937 compiled ops bounds per-op compile failure at ≤ 0.10 % (95 %), so P(a 98-op plan compiles) ≥ about 90 % under independence. Mean DFS expansions ≈ 108 per plan vs budget 400; worst observed rate would give ≈ 165. A failed plan → next solver alternative (`solve_many`), already supported |
| C4 | **G6 runner mode** | trials carry scramble draw + solution plan; check "scramble ∘ plan = identity" with the independent oracle instead of `random_scramble(6, draw) == plan`; G6 compute cap; per-solve wall estimate in the memory gate | medium (2-4 days, mostly tests) | yes (synthetic trial lists, dry runs, D10/PR2 records as fixtures) | Must not edit `E9_scored_g4` files under G4 FROZEN_PATHS; new folder |
| C5 | **G6 verdict / criteria** | success = final oracle state equals the expected (colour-)solved state, every turn audit consistent, no hidden reset; failure taxonomy mapping per op; per-op exposure counts for §3 | medium (2-3 days) | yes | Reuses criteria building blocks read-only |
| C6 | **Seed guard** | `seq_tour.SEEDS_OK` admits only 29875-29899, 28100-28199 (+ runner scored seeds) | small code, but in a frozen controller file | yes | Either pass G6 seeds through the runner's scored-seed path (no frozen edit; semantics to be agreed) or change after G4 sign-off |
| C7 | **Retry budget** | `RETRY_MAX_TOUR = 3` sized for ~15-handoff tours; ~59 handoffs per solve (G6 brief D-10: ≈ 10) | one constant, but frozen | yes | Any edit under frozen controller paths before the G4 freeze voids PR2 as pilot of record (P-199 (2)); so after G4 sign-off only |
| C8 | **Memory over a 32-minute (simulated) tour** | peak RSS ≈ 1.0-1.5 GB expected | nothing to build | measured passively: PR2 records (≤ 600 s), then S2/S3 | §1.4: slope 0.32-0.50 MiB/s, above D44's 0.27 |
| C9 | **In-tour checkpoint/resume** | none exists; an interrupted 6-9 h solve is re-run from scratch | large (5-10 days): MuJoCo state is easy (`mj_getState`), but controller, monitor, A7d windows, magnet stats and RNG state live in Python objects; proof needs a bitwise resumed-vs-uninterrupted comparison | **no** (needs simulation to verify) | Integrity: a resumed solve passes G6's "no hidden mid-episode reset" only if bit-identical and disclosed. `PROPOSAL`: do not build for S3; count interruptions; reconsider if they exceed about 1 per 10 solves |
| C10 | **State-verification cadence** | G6-prep: oracle at t0, after every turn (audit only, already there, no extra step) and at the end; G5 camera checks later | none for G6-prep; G5's checks are G5 work | yes | G5 false-alarm compounding over ~100 checks (G6 draft §4) not included anywhere yet |
| C11 | **Record storage** | ≈ 90 MB per solve; D10 records are committed to git | small (policy + hash ledger) | yes | 100 solves ≈ 9 GB in git is not workable; keep hashes in the ledger, arrays in an archive (decision) |
| C12 | **Replan / recovery after a failure** | phase task 4 ("replan from observed state"): planner from mid-tour grasp state, compile from mid-tour pose, solver from observed state | large (1-2 weeks + G5) | partly (planner/solver yes; compile-from-pose needs kinematics; execution needs sim) | `PROPOSAL`: out of scope for the first G6 block; report failures, not recoveries (§3.4) |
| C13 | **Parallel throughput probe** | §1.3 item 1 | small script, about 1 machine-day | no (short simulation) | Before deciding c > 1 |

---

## 3. Reliability budget

### 3.1 Required per-op failure rate (`INFERENCE`; independence across ops is an `ASSUMPTION` the G4 draft §11 item 9 warns may not hold)

S = (1 − p)^n, n = 98.4 ops (100 in brackets).

| Target S | p ≤ (uniform) | Ops with 0 failures to show it (95 %) | = G4 six-move tours (29.5 ops) | Ops for 80 % power if true p = half the limit | Solves with 0 failures to show S directly (95 %) |
|---|---|---|---|---|---|
| 50 % | 0.702 % (0.691 %) | 426 (433) | 14.4 | 2,777 (≈ 94 tours) | **5** |
| 80 % | 0.227 % (0.223 %) | 1,322 (1,343) | 44.8 | 8,598 (≈ 291 tours) | **14** |
| 95 % | 0.052 % (0.051 %) | 5,747 (5,841) | 195 | 37,576 (≈ 1,270 tours) | **59** |

Reading:
- **Direct solve-level evidence is cheaper and assumption-free.** Five clean solves show S ≥ 50 % (lower bound
  54.9 %); 14 show S ≥ 80 %. Per-op evidence needs more machine time *and* the independence assumption; its only
  advantage is that it can be collected from shorter (G4-length) tours.
- The "0 failures" column is the minimum. If the true rate is near the limit, any failure pushes the requirement to
  the power column, which is 6-7× larger.
- Machine time for the direct route at c = 1 quiet: 5 solves ≈ 32 h, 14 ≈ 90 h, 59 ≈ 378 h (2.3 weeks) — and that
  only if no solve fails.

### 3.2 Where the evidence stands

| Source | Per-op failure | Implied S at 98.4 ops (uniform) | Status |
|---|---|---|---|
| D10 case A, all failures | 6/116 = 5.2 % (95 % upper 9.9 %) | **0.5 %** | `FACT` counts; negative result (P-193) |
| D10 case B, three A7d stops removed (`ASSUMPTION`; C2c, P-198, addresses them) | 3/116 = 2.6 % | 7.6 % | sensitivity |
| D10 case C, also s28149 counted once and rank-8 removed (`ASSUMPTION`; P1/P2/P4 address the carry loss) | 1/113 = 0.9 % | 42 % | sensitivity |
| Pooled unscored, all / without A7d stops (post hoc) | 1.1 % / 0.55 % | 33 % / 58 % | sensitivity |
| **PR2 (round 2)** | — | — | **launched 20:33 UTC today; 0 records at writing; unjudged** |

(The G6 brief's per-skill products give 0.43 / 7.1 / 37 % for A/B/C; the uniform figures here differ slightly because
they ignore the skill mix.)

Reading (`INFERENCE`): every fix since D10 (C2c, P1/P2/P4) targets an observed failure, so cases B-C are the
plausible range if the fixes work and nothing new appears. That range is S ≈ 8-42 % for a full solve — enough for
"at least one verified solve" (G6 item 4) to be likely within about 2-13 attempts, not enough for an 80 % claim.
PR2 (10 tours, ≈ 280-300 ops) can bound the post-fix per-op rate at best near 1 % (0 failures in 300 ops → 95 %
upper bound ≈ 1.05 %), i.e. S ≥ about 35 % under independence. It cannot certify 80 %.

### 3.3 Scope reductions

**Shorter scrambles / solutions** (ops ≈ 4.87 per move + 1; `INFERENCE` from the D35 mix, linear in moves):

| Solution length | Ops | p ≤ for S = 50 / 80 / 95 % | S at D10 case A / B / C / pooled-E rates |
|---|---|---|---|
| 3 moves | 16 | 4.3 / 1.4 / 0.33 % | 44 / 66 / 87 / 92 % |
| 6 moves (G4 tour) | 30 | 2.3 / 0.74 / 0.17 % | 20 / 45 / 76 / 85 % |
| 10 moves | 50 | 1.4 / 0.45 / 0.10 % | 7 / 27 / 64 / 76 % |
| 14 moves | 69 | 1.0 / 0.32 / 0.074 % | 2.5 / 16 / 54 / 68 % |
| 20 moves (full solve) | 98 | 0.70 / 0.23 / 0.052 % | 0.5 / 7.6 / 42 / 58 % |

- A random-state scramble needs about 18-20 moves to solve (two-phase at target 20 gives 20.2 mean, G6 draft §5.3);
  a short scramble (e.g. L_s = 8-10) is solved in at most L_s moves but is not a random cube state. G6 item 4 asks
  for a "nontrivial legal scramble"; whether 10 moves qualifies is the user's call (D-4).
- **Fewer solves** changes the confidence bound, not the required rate (G6 brief §3: N = 30 gives a lower bound
  ≈ 17-25 % at S ≈ 35 %).

**Solve with recovery** (`INFERENCE`, Poisson, budget K recoveries per solve; `ASSUMPTION`: a fraction f of op
failures is detected *and* recovered without collateral damage; the rest end the solve):

| Base per-op rate | f = 0 | f = 0.5 | f = 0.8 | f = 0.9 (K = 3 / 10) |
|---|---|---|---|---|
| 2.6 % (D10 case B) | 7.8 % | 27-28 % | 51-60 % | 62 / 78 % |
| 0.9 % (case C) | 42 % | 65 % | 84 % | 91 / 92 % |
| 0.55 % (pooled E) | 58 % | 76 % | 90 % | 95 / 95 % |

- Recovery multiplies the effective rate by (1 − f). It is worth as much as a 2-10× reliability improvement, but
  only for failures that are **detected while recoverable**. In D10, the carry loss put the cube on the floor (not
  recoverable without a pick-up skill); the A7d stops were false alarms (fixed by C2c, not by recovery). So D10 gives
  no evidence that f > 0 for real failures (`INFERENCE`).
- The existing A2/I1 retry is the only recovery path (1 per handoff, 3 per tour). A budget K = 10 adds little over
  K = 3 once p ≲ 1 %.
- **Restart-from-checkpoint after a failure is not recovery** under G6's pass text ("must not require hidden
  mid-episode reset"); a disclosed "segmented solve" would be a different, weaker claim.

---

## 4. Decisions for the user (`PROPOSAL`)

| # | Question | Options | Recommendation | What would change it |
|---|---|---|---|---|
| D-1 | **Parallel throughput probe** (G6 brief D-3, now sharper) | a) after PR2 and its RCA/report, one machine-day probe: identical unscored dev-seed tours at c = 1, 2, 4 (8 if ≥ 11 GB free), RTF and RSS per minute; b) plan at c = 1 and never probe; c) run G6 at c = 4 untested | **a**. The records disagree by 3× (1.2× vs ≈ 4×); the answer changes a 100-solve block from about 27 to about 7-19 machine-days | If the probe shows < 1.5× at c = 2, stay at c = 1 |
| D-2 | **Evidence route for G6 reliability** | a) solve-level: report k/N with an exact interval, plus a "first verified solve" (as G6 brief D-1 a); b) per-op budget from G4-length tours, extrapolated | **a**. Assumption-free, and cheaper for 50-80 % targets (5 / 14 clean solves vs 426 / 1,322 clean ops) | Strong evidence that op failures are independent and identically distributed would make (b) a useful complement, not a replacement |
| D-3 | **Scramble realisation for G6 preparation runs** (G6 draft Q4) | a) recolouring: the cube is physically home and logically relabelled to X; "colour-solved" is the success state, stated in every report; b) physical scrambled assembly (needs model work and validation); c) robot executes the scramble first (doubles tour time) | **a** for S1-S3, with the claim worded as "colour-solved"; revisit b) only if a reviewer-facing claim needs a physically scrambled assembly | A finding that cubies of a class are not mechanically interchangeable would not affect (a) but would rule out claiming equivalence to (b) |
| D-4 | **Scramble length for the first demonstration** | a) random-state (L_s = 25-30, solution ≈ 20 moves, 98 ops); b) short (L_s ≈ 10, ≤ 50 ops) as a stepping stone, reported as such; c) both, short first | **c**. At case-B/C rates a 10-move solve is ≈ 1.5-3.5× likelier to succeed than a 20-move one, costs half the machine time, and exercises every G6 component; then the random-state solve | PR2 clean (0 failures in ≈ 300 ops) → go straight to (a) |
| D-5 | **What to build now, before G4 sign-off** (offline only, nothing under frozen paths) | a) C2 + C4 + C5 + C11 (scramble/solve/plan driver, G6 runner mode, G6 verdict, storage policy) with unit tests on synthetic inputs and D10/PR2 records; b) wait for G4 | **a**. About 1-1.5 weeks of offline work; it needs no machine time and touches no frozen file. C6/C7 (seed guard, retry budget) wait for G4 sign-off | A G4 outcome that changes the executor interface |
| D-6 | **In-tour checkpoint/resume** (C9) | a) not for S1-S3; count interruptions; b) build now | **a**. Large, needs simulation to prove bit-identity, and raises a hidden-reset question | Interruptions ≥ about 1 per 10 solves in S2-S5 |
| D-7 | **Recovery scope for the first G6 block** (C12) | a) none beyond the existing A2/I1 retry (budget scaled, C7); b) build replan-from-observed-state first | **a**. No D10 evidence that real failures are recoverable; replan needs G5 | RCA showing a failure class that is reliably detected while the cube is still held |
| D-8 | **Full-solve compile (S1)** (G6 brief D-5 restated) | a) after PR2 ends, compile 5-10 full-solve plans when no tour runs (≈ 40-53 CPU-min each, 3 workers); b) later | **a**. It is the last unmeasured budget input, needs no stepping, and does not depend on PR2's outcome unless the compiler changes | A compiler change from the PR2 RCA (then S1 is redone) |
| D-9 | **Record storage for G6** (C11) | a) arrays outside git (archive with SHA-256 in the committed ledger); b) commit everything as for D10 | **a** for blocks > 10 solves | Use of git LFS, if the user prefers it |

---

## 5. Limits

- Throughput scenarios are bracketed, not measured; the optimistic one rests on a different model (G2) whose
  single-process RTF was never recorded, and G2 `wall_s` includes model build, which biases its RTF low.
- The full-solve figures extrapolate six-move tours 3.5× (simulated time, RTF, memory, compile time). Only S1-S3 can
  confirm them.
- Reliability arithmetic assumes independent, identically distributed op failures; D10 failures clustered by skill
  (handoffs, carries), so the per-skill picture in the G6 brief §1.3 remains the better guide.
- PR2 had no records at writing; nothing here reflects its outcome. The live memory read is one tour, partial.
- G5 (camera checks, rendering cost, false alarms) is excluded throughout.

## 6. Files

- `calc.py` → `calc_out.json`: every table in §1.5, §3.1, §3.3 and the memory figures (WSL,
  `/home/fwdev/.venvs/rubiknetic/bin/python -B experiments/D48_g6_groundwork/calc.py`, seconds, < 200 MB).
- `rss_sample.sh`, `rss_pr2.log`, `rss_fit.py` → `rss_fit.out`: the read-only `/proc` sampler, its 55 samples and the slope fit (§1.4).
- Other numbers in §1.1 were read from committed records with short read-only scripts (record scans of
  `E8_scored_g2/**/results`, `tour_*.json`, D10 records and the three compile summaries); the values are quoted with
  their source files.
