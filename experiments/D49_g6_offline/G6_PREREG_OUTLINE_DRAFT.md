# G6 pre-registration OUTLINE (DRAFT; NOT IN FORCE; UNSCORED)

**Status: DRAFT OUTLINE. NOT APPROVED, NOT FROZEN, NOT IN FORCE. Nothing here is a registered threshold, seed block,
scramble distribution or result.** Written 2026-12-19 on branch `g6-offline-tools` (D49), worktree
`C:\dev\Rubiknetic_wt_g6_offline_tools`. DECISION_LOG gate table: **G6 NOT STARTED**, **G5 NOT STARTED**, **G4
AUTHORISED for design and unscored pilots (P-168), not signed off**; the round-2 pre-freeze pilot PR2 (P-196, P-199,
P-200) was running when this was written and **no PR2 result is used here**. A scored G6 run cannot start before G4
sign-off and G5 (phase prerequisites), the user's approval of a full pre-registration written from this outline, and
a DECISION_LOG row.

This outline turns `experiments/PHASE_6_G6_PLAN_DRAFT.md` ("the G6 draft"), `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md`
("the G6 brief"), `experiments/D48_g6_groundwork/G6_GROUNDWORK_2026-12-18.md` ("D48") and the D49 tools into the
skeleton of a future pre-registration. It mirrors the G5 outline (`D47_g5_perception/G5_PREREG_OUTLINE_DRAFT.md`).
Every number is a `PROPOSAL` unless labelled otherwise.

Labels: `FACT` (committed record, code, test result or approved decision; source given), `INFERENCE`, `ASSUMPTION`,
`PROPOSAL`, `DEV` (unscored D48/D49 offline measurement; never a validated result).

---

## 0. Evidence this outline rests on

| Item | Value | Label / source |
|---|---|---|
| D10 pilot, per-op ledger | A→B 4/34, B→A 0/30, carry 2/22, turn 0/24, t0 0/6 = 6/116 (95 % upper 9.95 %); 2/6 tours passed | `FACT` P-193; D49 verdict reproduces it from the records (`test_d49_verdict.py`) |
| Full-solve plan size, random states (static planner) | 5 uniform draws 880020-880024, target 20: **88-108 ops incl. t0 (mean 100.2; handoffs mean 60.0) with the G4 round-2 set** (rank 8 out); 84-96 (mean 91.2; handoffs 50.4) with the D10 set (D49 README §7); D35 mean 98.4 | `DEV` (D49, 2026-12-19) |
| Simulated time / wall per full solve | ≈ 1,930 simulated s; 6.4 h quiet, 9.4 h busy, one process | `INFERENCE` D48 §1.2 |
| Plan compile | 24.2-32.2 CPU-s per compiled op → 40-53 CPU-min per ~98-op plan, one process per plan; never run at solve length | `FACT` (six-move compiles) / `INFERENCE` (length) D48 §1.1; `g6_compile.estimate` |
| Peak RSS per tour process | ≈ 1.0-1.5 GB after F1/F2 (planning value 1.3 GB) | `INFERENCE` D48 §1.4 |
| Solver at the draft's "target 20" | a 10-move scramble is solved in ≈ 20 moves | `FACT` D49 finding 1 |
| Stage-aware solver (`rubiknetic.g6.stage_solve`) | L_s = 8 / 10: 100/100 solved in exactly L_s moves (fixed target 20: means 13.8 / 16.5); L_s = 12: 49/50; random states: 37/40 at <= 20, 3 at 21 (§2.4) | `DEV` |
| G6 compile driver (`g6_compile.py`) | compile_batch's per-seed path for supplied moves; byte-identical to the committed PR2 plans with recorded compile output; **untested against a real compile** | `FACT` (tests with a fake compiler) |
| G6 runner (`g6_exec.py`, README §11) | start / resume bookkeeping on the G4 runner's read-only helpers (manifest, STARTS hash chain, ledger, trial-granularity kill-and-resume, memory gate, compute-cap stop), G6 record = executor record + `g6` block, C5 verdict over a run folder; real starts refused | `FACT` (tests with a fake executor replaying D10 records: 2/6 pass as in D10); **untested against real simulation** |
| C13 throughput probe (`c13_probe.sh`, `c13_analyze.py`, README §12) | launcher and analysis prepared; **never run** | `FACT` (tests on synthetic logs and fake tours) |
| C9 checkpoint (`C9_CHECKPOINT_DESIGN.md`) | design only; recommendation: not for the first G6 stages | `PROPOSAL` |
| PR2 | running; no record read | — |

`INFERENCE` (D48 §3): at 98 ops, solve success S = 50 / 80 / 95 % needs a uniform per-op failure rate ≤ 0.70 / 0.23 /
0.052 %; D10's 5.2 % gives S ≈ 0.5 %; the plausible post-fix range (D10 cases B-C) is S ≈ 8-42 %. Reliability, not
tooling, is the binding constraint.

## 1. Question and hypotheses (`PROPOSAL`)

Question: can the frozen G4 executor (classical controllers, D28 planner and compiler, `seq_tour.py`), fed with a
symbolic solver's solution, take a cube from a legal unseen scramble to an independently verified (colour-)solved
state through robot contacts only, without any hidden reset — once (first demonstration, G6 item 4), and then on a
pre-registered scramble distribution with a declared denominator (G6 item 5)?

| ID | Hypothesis (falsifiable) | Primary measurement | Proposed pass line |
|---|---|---|---|
| H1 first verified solve | At least one uninterrupted solve passes every per-solve criterion (§5.1) | per-solve verdict | ≥ 1 PASS in the registered block (stage S or R; stage named in every claim) |
| H2 solve-level success | Report, do not assume, the solve success rate | k/N with two-sided exact (Clopper-Pearson) 95 % interval; one-sided lower bound | no threshold in v1 (§3, decision Q-6); reported per stage |
| H3 integrity | No hidden mid-episode reset, no state edit, no unreported restart | `hidden_reset` checks (one H0, monotonic time, magnet counters), G4 `integrity`, model/edit audit | **0** violations (zero tolerance; a violation voids the run, not just the solve) |
| H4 independent verification | "Solved" is shown by the oracle, not by the controller | final cubie state = inverse(X) (colour-solved) in BOTH cube models; scramble ∘ solution = identity in both models; every turn audited | **0** disagreements between models; every PASS colour-solved in both |
| H5 transparent taxonomy | Every started solve is counted and every failure labelled | denominator = every started trial; reason per failure (§5.2) | 0 unlabelled failures; 0 silently dropped trials |
| H6 cost | The block fits the registered compute cap | CPU-h, wall-h, peak RSS per solve and in total | within cap; an exceeded cap stops the run as G4 NR1 (P-192) |
| H7 per-op exposure (reported, no pass line) | Where solves fail | per-op exposure and failure counts (t0, A→B, B→A, carry, turn) with exact upper bounds | reported only; independence across ops is an `ASSUMPTION` (D48 §3) |

`INFERENCE`: H3 and H4 are zero-tolerance integrity claims; H1 is an existence claim; H2 is a reported rate, not a
pass line, because no feasible N can certify a high S at present rates (§3).

## 2. Task distribution (`PROPOSAL`)

### 2.1 Stages (D48 D-4 c: short first, then random state)

| Stage | Scramble | Solver policy (`policy_for_stage`) | Expected ops (`DEV`) | Wall per solve, alone (`INFERENCE`) |
|---|---|---|---|---|
| **S — short scramble** (stepping stone; reported as such, never as a "random cube") | `random_scramble(L_s, draw)`, L_s = 10 (`PROPOSAL`; 8 if the user prefers more margin; not 12, §2.4) | target = L_s, max length 30, phase-1 bound ≥ L_s, attempts 120 s then 600 s | ≈ 50 ops (4.87 per move + 1) | ≈ 3.3-4.8 h |
| **R — random state** (G6 item 4 "nontrivial", item 5 "randomized") | `uniform_random_state(draw)` (D49 sampler, tested) | target 20, max 30, ladder (12, 30 s) → (13, 60 s) → (14, 120 s) | ≈ 88-108 ops (round-2 set) | ≈ 6.4-9.4 h |

`INFERENCE`: whether a 10-move scramble is "nontrivial" (G6 item 4) is the user's call (Q-4); stage S exists because at
D10 case B/C rates a 10-move solve is 1.5-3.5× likelier to succeed than a 20-move one (D48 §3.3), and it exercises
every G6 component at half the machine time.

### 2.2 Scramble realisation (D48 D-3 a)

Recolouring: the cube is physically home at t0 and logically relabelled to the scramble X; success is "colour-solved"
(physical final = inverse(X)), stated in every report. `FACT`: `rubiknetic.g6.cube.Recolouring` checks colour-solved
by the cubie model and by a geometric sticker-paint model built two independent ways (tests). Nothing in the physics
changes. `INFERENCE`: with recolouring a G6 solve is physically a long G4-style tour of the solution from home; the
claim must not be worded as a physically scrambled assembly.

**Adapter and required wording (`FACT`, code + `test_d49_recolour.py`; 2026-12-19):** `rubiknetic.g6.recolour.recolour_record`
maps any executor record whose cube starts home (`t0_solved` and `t0_observed_state` = solved) to the logical state
X * P for the registered X (from the record's or the trial list's `g6` block) and returns `COLOUR_SOLVED`,
`NOT_COLOUR_SOLVED`, `START_NOT_HOME`, `NOT_CHECKABLE` or `PATHS_DISAGREE` (cubie, facelet and geometric paths;
disagreement fails the solve in `g6_verdict`), plus the logical distance from solved per turn and at the end. Every
G6 report must use `REPORT_WORDING`: the claim term **"colour-solved (recoloured start)"**, its method sentence
("... the registered scramble X is applied logically by relabelling the stickers (recolouring), not by physically
scrambling the cube ... X * P = identity ..."), what it shows / does not show, and none of the forbidden phrases
("solved a scrambled cube", "physically scrambled", "unscrambled the cube", "returned the cube to its solved state")
in a claim. The verdict's aggregate carries the claim term, the method sentence and the colour-solved count.

### 2.3 Plan and compile (fixed semantics)

- Planner: D28 `planner.plan` over the **G4 round-2 allowed set** (run edges + greedy ranks 1-4, 7 of
  `coverage_coax_L6.json`; ranks 5, 6, 8 excluded: P-183 D1, P-184 (1), P-188 G-1 c), tag `k8-x568-sg10`.
- Compile: `g6_compile.py` (D49), which calls `compile_batch`'s own `_init(8, [5, 6, 8])` and mirrors `_one_inner`
  for the supplied solution: 10 mm carry stand gate, P1 continuity 0.2 rad (P-195), `MAX_EXPANSIONS = 400`. Plan
  file `seq_<draw>.json` = compile_batch layout + trailing `g6` provenance key. Post-compile gate: pilot_r2
  `check_plans.check_plan` G2-G5 (tag, gate recorded, no rank 5/6/8 edge, no 2π wrap mismatch, continuity) with G1 =
  "meta.moves = the G6 solution", and compiled turn ops = solution.
- Compile failure: the draw is skipped and listed (`skipped_draws`), outside N as G4 D6; replacement by **the next
  draw r + 1** (`PROPOSAL`, Q-7), not by a solver alternative, so that a plan's selection never depends on compile
  outcome beyond a listed, rule-based skip.
- Compiles run ahead of the block, never while a scored or pilot tour runs on a shared core budget (the driver
  refuses while a G4 job is found and without `--confirm-compile`).

### 2.4 Solver length per stage (`DEV`, D49 `solver_length_probe.py`, symbolic draws 880100-880439)

`DEV` (2026-12-19, one process, shared host, load 5-8; `results/solver_lengths_2026-12-19.json`; every solution
verified in both cube models; the "fixed target 20" column re-solves the same short scrambles at the G6 draft setting):

| Stage (draws) | Policy | Length histogram | Target met | Time s p50 / p95 / max | Not reproducible | Fixed target 20, same draws: mean (min-max) |
|---|---|---|---|---|---|---|
| L_s = 8 (880100-880199) | short | 8: 100 | 100/100 | 0.007 / 1.4 / 8.1 | 0 | 13.8 (8-20) |
| L_s = 10 (880200-880299) | short | 10: 100 | 100/100 | 0.19 / 1.5 / 65 | 1 (a minimise step timed out) | 16.5 (10-20) |
| L_s = 12 (880300-880349) | short | 11: 1, 12: 48, 14: 1 | 49/50 | 6.5 / 60 / 720 | 2 | 17.6 (12-20) |
| uniform (880400-880439) | random state, ladder | 17: 1, 18: 1, 19: 5, 20: 30, 21: 3 (mean 19.8) | 37/40 | 11 / 196 / 201 | 13 (an attempt timed out) | — |

- Minimise (downward iterative deepening) proved every completed short solution minimal (L_s = 8: 100/100; 10:
  99/100; 12: 48/50); none was shorter than L_s except one at L_s = 12 (11 moves). `INFERENCE`: random-walk scrambles
  of 8-10 moves are almost always at their full length, so stage S = L_s-move solutions.
- L_s = 12 draw 880312 missed (best 14 after 120 s + 600 s, both timed out): the L_s = 12 search can take > 12 min.
  `PROPOSAL`: stage S uses L_s <= 10.
- Random states: 25/40 met target 20 at the first attempt, 12 more after the ladder, 3 ended at 21 (`TARGET_MISSED`,
  verified, usable if the user accepts <= 21, Q-3); 13/40 involved a timed-out attempt, so the solution is recorded as
  authoritative and re-derivation is not bit-reproducible for those draws.

### 2.5 Start state and holds

Start = G4 home assembly (`t0_solved`), recoloured to X. Hold by seed parity (even c1, odd straddle), as PR2 and the
G4 scored rule R4 (P-187 #12 a). Turner/stabiliser roles as G4 (only A holds for a turn, only B turns).

## 3. Evidence route (D48 D-2 a)

Solve-level k/N with exact intervals; per-op numbers are reported (H7) but carry no claim, because they rest on the
independence `ASSUMPTION`.

| Clean solves / N | One-sided 95 % lower bound on S (`INFERENCE`, exact) | Shows |
|---|---|---|
| 1/1 | 5.0 % | first verified solve (H1) |
| 5/5 | 54.9 % | S ≥ 50 % |
| 14/14 | 80.7 % | S ≥ 80 % |
| 59/59 | 95.0 % | S ≥ 95 % |
| k/30 (k = 10, 15, 20) | 19.3 / 33.9 / 50.1 % (two-sided 95 %: 17.3-52.8 / 31.3-68.7 / 47.2-82.7 %) | a rate, with its interval |

`INFERENCE`: at the plausible post-fix S ≈ 8-42 % (D48 §3.2), the first verified solve is expected within about
2-13 attempts; an 80 % claim is out of reach. `rubiknetic.g6.stats` computes the intervals (tested against bisection
and G4 `criteria.cp_upper`).

## 4. Compute budget and parallelism (`INFERENCE` from D48 unless marked)

| Item | Stage S (≈ 50 ops) | Stage R (≈ 98-108 ops) |
|---|---|---|
| Compile per plan, one core | ≈ 20-27 CPU-min | ≈ 40-53 CPU-min at 98 ops; 42-58 at 104-108 ops |
| Tour, one process, quiet / busy | ≈ 3.3 / 4.8 h | ≈ 6.4 / 9.4 h |
| Peak RSS per tour | < 1.0 GB | ≈ 1.0-1.5 GB (planning 1.3 GB) |
| Record size | ≈ 45 MB | ≈ 90 MB (arrays outside git above 10 solves, §6) |
| Failed attempts | stop at first failure: about 0.4-0.7 of a full solve | same |

Calendar (machine-days, every attempt to completion, compile excluded; D48 §1.5): 30 stage-R solves = 8.0 / 11.8 d at
c = 1 (quiet / busy); 5.7 / 3.3 / 2.3 d at c = 4 (pessimistic / middle / optimistic contention). **Parallelism:
c = 1 until the D48 D-1 throughput probe** (one machine-day, unscored dev seeds, c = 1, 2, 4) shows the contention
curve; the records disagree by 3× (1.2× vs ≈ 4× at c = 2-4). The probe is prepared (`c13_probe.sh` → `c13_analyze.py`,
D49 README §12: identical spent-dev-seed tours, per-minute RSS / CPU / load / MemAvailable, the D48 §1.3 table, the
D-1 rule) and has not run; it may run after PR2 and its report, on a user-approved day (Q-19). Memory permits c = 4
when ≥ 6-7 GB is free; the G6 runner keeps the per-tour free-memory gate (P-186 (3)) with a per-trial threshold from
the D48 peak-RSS estimate (`g6_exec.memory_threshold_gb`).

Proposed caps (`PROPOSAL`, Q-9): S1 compile 5-10 stage-R plans ≈ 5-9 CPU-h; S2 partial solve ≈ 3 h; S3 first solves
(stage S then R) ≤ 60 machine-h; scored block cap set from N and c after S3 (for N = 30 stage R at c = 1 about
200-280 h plus 20-26 CPU-h compile).

## 5. Success definition and failure taxonomy

### 5.1 Per-solve PASS (`PROPOSAL`; implemented as a draft in `g6_verdict.py`)

All of: (1) G4 `criteria.integrity` and `thresholds_in_force` (with the G6 retry budget, §7) pass; (2) every turn
passes G4 `all_turns` (oracle match, per-turn physical state chain, drift, guard, contacts); (3) every handoff and
carry passes G4 `handoff_criteria` (support, retries, A7d, D8 pose ≤ 1 mm / 2°); (4) the executed turn sequence equals
the registered solution; (5) scramble ∘ solution = identity in both models and the final physical state =
inverse(X), colour-solved by both models; (6) every planned op completed, no SAFE_STOP, no missed detection, residual
end ≤ 4°; (7) `hidden_reset` clean (one H0, monotonic times, magnet counters). Any failure → solve FAIL; the run
continues to the next trial unless an integrity violation voids it.

### 5.2 Failure reason rule (D49 finding 3)

`FACT` (`criteria.py:235-256`, `:493`): under the G4 table the reason is that of the first failing criterion id in
section order; every online SAFE_STOP in an otherwise clean tour first fails `5.1 ops-recorded` and maps to `OTHER`,
and a carry drop maps through `5.3 support` to `HANDOFF_FAILURE`.

**Proposed G6 rule (`PROPOSAL`, Q-5):** report two reasons per failed solve and register which one is primary.
- **Primary: first-failed-op reason** (`g6_verdict` per-op attribution). The op where the solve first failed is found
  from the record's phases; its reason comes from the G4 table applied to that op's own failures, with two
  refinements: (a) a SAFE_STOP gets the reason of the rule that triggered it (A7d / A2-I1 exhausted / R2 / P2 start
  guard → `HANDOFF_FAILURE`; jam_stop → `EXCESS_FORCE`; P4 carry loss → see b), never `OTHER` merely because ops were
  not all recorded; (b) a cube lost during a carry (P4 rule, or the oracle reading the cube off both grippers) →
  `CUBIE_DETACHED` is **not** proposed (that label is for a cubie leaving the puzzle); instead **`HANDOFF_FAILURE`
  with sub-label `carry_drop`**, because the VALIDATION_PLAN taxonomy has no whole-cube-drop label and adding one is
  a taxonomy change. Alternative for the user: add `CUBE_DROPPED` to the taxonomy (VALIDATION_PLAN edit, approval
  needed).
- **Secondary: the G4-table reason**, kept unchanged for comparability with G4 reports.
- Additional G6 labels needed (from the VALIDATION_PLAN list, no new names): `PLANNER_FAILURE` (no plan over the
  allowed set; outside N, listed), compile failure (listed in `skipped_draws`, outside N, G4 D6 analogue),
  `CPU_TIMEOUT` (per-solve wall cap exceeded), `OTHER` (harness), `STATE_ESTIMATION_ERROR` only after G5.

### 5.3 Denominator

N = every started solve trial of the block (P-199 (1) analogue). Skipped draws (planner/compile failure) are listed
with their rule, outside N. Interrupted and resumed trials restart from t0 (no in-tour checkpoint, D48 D-6 a;
`C9_CHECKPOINT_DESIGN.md`); an interruption is disclosed (STARTS lines, `start_k` in the record) and the trial re-run
counts once. `FACT` (`g6_exec.py`, tests): a record's presence means the trial is done; a tour lost to an interruption
leaves no record and is re-run at the next start; at most 6 starts (as G4).

## 6. Storage (C11; `STORAGE_POLICY_PROPOSAL.md`)

Record JSONs, MANIFEST / STARTS / LEDGER and one `ARRAY_LEDGER.json` per run directory in git; `*.npz` arrays in a
write-once archive outside git with SHA-256 in the ledger (`rubiknetic.g6.ledger build / verify / check-records`) for
blocks above 10 solves; smaller pilots may commit arrays as D10 did. Open: archive location, off-machine copy, LFS,
retention (Q-12).

## 7. What changes in frozen files after G4 sign-off (list only; nothing changed)

| # | File (frozen) | Change | Why |
|---|---|---|---|
| C6 | `D28_g4_planner/seq_tour.py:90` `SEEDS_OK`, assert `:279` | admit the registered G6 seed block, or pass G6 seeds through the runner's scored-seed path. `g6_exec.py` implements both non-editing options as `config.seed_guard` = `"dev"` (seeds in `SEEDS_OK`) or `"runner_seeds"` (manifest seeds via `scored_tour(scored_seeds=...)` with the `E9_SCORED_G4_RESULTS` marker set by the G6 runner); the latter reuses the P-185 G4 path and needs acceptance at G4 sign-off (Q-16) | G6 trial seeds lie outside 29875-29899 / 28100-28199 |
| C7 | `seq_tour.py:121` `RETRY_MAX_TOUR = 3` (recorded in `online_rules`, `:307`) **and its copy** `E9_scored_g4/criteria.py:116`, checked by `thresholds_in_force` (`criteria.py:549`) and `_retries` | per-solve retry budget (G6 brief D-10: ≈ 10 for ≈ 59 handoffs); keep 1 per handoff | a stage-R solve has ≈ 4× the handoffs of a six-move tour. **Either** change both files together after sign-off, **or** keep `criteria.py` and give the G6 verdict its own thresholds check (D49 verdict currently inherits 3) |
| — | `compile.py`, `compile_batch.py` | **none**: `g6_compile.py` drives them unchanged | finding 2 solved without a frozen edit |
| — | executor record | a `g6` block (scramble, solution, recolouring) written by a G6 runner (new module), not by `seq_tour.py` | recolouring needs no physics change |
| — | `E9_scored_g4/run.py` | none; a G6 runner is a new module importing it read-only | G4 FROZEN_PATHS |

Any controller-path edit before the G4 freeze voids PR2 as pilot of record (P-199 (2)); so C6/C7 wait for sign-off.

## 8. Seeds (D49 finding 4; replaced 2026-12-19 by the seed / draw audit)

**Source of truth (`FACT`, code):** `seed_audit.REGISTRY` in `seed_audit.py` (D49 backlog 1); `g6_pipeline.KNOWN_USED_DRAW_RANGES`
is now derived from it, so the runner dry run and the plan specs warn / refuse on exactly these rows. The tables
below are rendered from it. Method (`FACT`; reproduces the P-196 audit, `pilot_r2/README.md` "Seed audit", as a tool):
`seed_audit.py inventory` walks the worktree (9,996 files; 5,911 text files < 3 MB read; 82 larger files and 4,003
binary files by name only; `logs/` and `pilot_r2/run/` never entered) and extracts every seed / draw mention with
file:line (plan file names `seq_<draw>.json`, record names `*_s<seed>.*` / `trace_<seed>_*` / `ep_<seed>.json`, JSON
seed / draw keys and `tid` strings, LEDGER / STARTS lines, keyword-line ranges in text and code, DECISION_LOG rows,
draw offsets); every record / plan / trial-list / manifest hit outside the registry is listed as UNREGISTERED (**none
left**, after adding D7 4300-4499, D8 5100-5299, the G1-era blanket 10000-21003, E5 smoke, D16, G2-B1c 31000-31999,
the G2-4 +500000 streams and the G3 blocks from the G3 pre-registration). Generated report:
`results/seed_audit_inventory_2026-12-19.md`. PR2 counts as used from its committed `trials.json` only.

**Shared integer namespace (`FACT`, code; `INFERENCE` for the consequence):** trial seeds and scramble draws are both
`numpy.random.default_rng(int)` seeds (`cube_logic/scramble.py:17`, `g6/cube.py:44`, `E8_scored_g2/trials.py:55,62`,
`D24 stress_map.py:38`), so a G6 draw must avoid used *seeds* as well as used *draws*, and vice versa; the checks
compare every number against both columns. The G4 executor's own generators use list entropy
(`default_rng([seed, 2602])`, D26 `handoff.py:294`) and cannot collide with an integer seed.

Status: **used** = a record, plan, trial list or committed offline result uses it; **approved-unused** = a
DECISION_LOG approval names it for a use that has not happened (or will not for these numbers); **reserved** = named
by a guard, pre-registration, draft or test without an approval to use it.

### 8.1 Simulation / trial seeds

| Range | Status | Use | Source |
|---|---|---|---|
| 1000-3999 | used | G1 M1-M2 scored / pilot (E1, E2; 1400-1419 P-33) | cube_physics/scored.py; P-17, P-33 |
| 4300-4499 | used | D7 touch-up records (s4302, s4401) | D7_touchup/results; D7_touchup/run_touchup.py:136 |
| 4700-4748 | used | G5 D47 harness generators default_rng(4700) / (4747) / (4748) (harness only; added SEED-1) | g5-perception-kickoff: D47 crosscheck_legality.py:57, evaluate_step4.py:144, evaluate_step5.py:89 |
| 5100-5299 | used | D8 stage-1 alignment runs (5100-5232) | D8_alignment/d8_1b_stage1.py:19,80; D8_alignment/results/stage1* |
| 6000-6999 | used | G1 M4 (scored 6000-6655; bases 6550, 6640) | E4_scored_m4/run.py; P-23, P-32, P-37 |
| 7000-9999 | used | G1 rehearsals / M4-M5 dev (7000-7999, 8000-8655, 9000-9655, 9800-9803) | P-24..P-30 |
| 10000-10999 | used | G1 M5 scored (trial seed = random_scramble draw) | E5_scored_m5/run.py; P-31, P-34, P-53 |
| 10000-21003 | used | G1-era start seeds (blanket used range; incl. E5 smoke 11000-11007 / 11051-11060, D16 21000-21003) | PHASE_3_G3_PREREGISTRATION.md:519; PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md; E5 smoke MANIFEST.json |
| 14000-14019 | used | G1 | P-54, P-55 |
| 16000-16999 | used | G1 ER7 / ER9 | ER7 er7_run.py; ER9 er9g_run.py; P-61..P-74 |
| 17000-17999 | used | G1 M6 scored; M7 17700-17739 | E6_scored_m6/run.py; P-66..P-92 |
| 18000-18099 | used | G1 M7 | E7_scored_m7/run.py; P-86 |
| 19000-19655 | used | G1 D15 / M7 | D15_rounded_edges/r4_run.py; P-86 |
| 28100-28150 | used | G4 development: D26 steps 1-3, 3c, faults, fault pilot, D10 pilot | P-174..P-193; pilot_r2 README seed audit |
| 28151-28160 | used | G4 round-2 pilot PR2 (committed trials.json; running) | P-196, P-199, P-200; pilot_r2/trials.json |
| 28161-28162 | approved-unused | PR2 E_z top-up seeds: compiled, not added (21 E_z >= 15) | P-196; pilot_r2 README |
| 28163-28199 | approved-unused (28163-28172) / reserved (28173-28199) | G4 round 3 28163-28172 (P-208 (2)) and the unassigned G4 reserve 28173-28199; inside SEEDS_OK; G6 uses none of 28151-28199 (reserved for G4 PR2/PR3 and the G4 reserve; refused by g6_exec.G4_RESERVED_SEEDS; 2026-12-20) | P-196, P-208; G4 round-3 proposal rev 2 (g4-pr2-rca d028661) §(c) |
| 29000-29999 | used | G2 smoke/pilot 29100-29699; D24 29454+, 29700-29779; D27 29800-29809; G4 handoff dev 29810-29899; G3 unit tests 29900-29999 | E8_scored_g2/run.py; D24 stress_map.py; P-116..P-180 |
| 30000-30999 | used | G2 scored | E8_scored_g2/run.py; P-116, P-141 |
| 31000-31999 | reserved | G2-B1c scored battery 31000-31709 (draft; G3 closed neutral P-166) | PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md:45,212 |
| 33000-33999 | approved-unused | G4 scored block (clean 33000-33019, faults 33500-33509) | criteria.py SCORED_SEED_RANGE; P-183 D3, P-187 #12 |
| 34700-34739 | used | G5 development (D47 step 9 battery; state i = random_scramble(25, 34700 + i); 22 states 34700-34721 rendered; added SEED-1, 2026-12-19) | g5-perception-kickoff a0fad51 (block), a06d3cd (renders); D47 step9_manifest.json |
| 38000-38009 | used | S0 offline planning only: synthetic trial seeds of the D49 S0 dry run (never simulated; never a G6 trial seed) | D49 s0_dryrun/summary.json |
| 40000-49999 | reserved | G3 evaluation banks V/H/N/neg/OOD and reserve | G3 prereg §3.3; P-159..P-166 |
| 50000-50999 | used | G3 development pilots (ep_5xxxx) | G3 prereg; P-150..P-166 |
| 100000-189999 | reserved | G3 scored training starts (pre-screened once, P-151) | PHASE_3_G3_PREREGISTRATION.md §3.3; P-151 |
| 190000-190999 | reserved | G3 B0 prefill | PHASE_3_G3_PREREGISTRATION.md §3.3 |
| 200000-209999 | reserved | G3 pilot training starts (SEED_BLOCKS pilot_train; pilot branches not inspected) | PHASE_3_G3_PREREGISTRATION.md §3.3; P-151 |
| 428145-428150 | reserved | D49 fake-executor test seeds (D10 seeds + 400000; never simulated) | test_d49_exec.py:21 |

### 8.2 Offline draws and derived streams

| Range | Status | Use | Source |
|---|---|---|---|
| 10000-10999 | used | M5 random_scramble(20, trial seed) | E5_scored_m5/run.py |
| 17000-17999 | used | M6 random_scramble(20, trial seed) | E6_scored_m6/analyze.py |
| 29800-29809 | used | D27 random_scramble(25, 29800 + k) | D27_colour_reader/selftest.py |
| 34700-34739 | used | G5 development: random_scramble(25, seed) of the D47 step-9 block (added SEED-1) | g5-perception-kickoff a0fad51; render_step9.py:197 |
| 178000-178999 | used | D28 planner / compile_batch / coverage default --seed0 178000 | planner.py; compile_batch.py |
| 528100-528150 | used | G4 dev draws (seed + 500000); D10 528145-528150 | P-183; pilot_r2 README |
| 528151-528162 | used | PR2 plans (528161-528162 compiled, unused) | P-196; results/compiled/pilot_r2 |
| 528163-528199 | approved-unused (528163-528172) / reserved (528173-528199) | G4 round-3 plan draws and the images of the G4 reserve (G6 uses none) | P-196, P-208; G4 round-3 proposal rev 2 §(c) |
| 529000-530999 | used | G2-4 random-sequence streams default_rng(seed + 500000) of G2 seeds 29000-30999 | E8_scored_g2/trials.py:62; PHASE_3_G3_PREREGISTRATION.md:525 |
| 529100-529150 | reserved | r = 1 images of G4 dev seeds (fault-smoke replacement 529139) | E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py:186 |
| 529151-529199 | approved-unused | r = 1 images of the P-196 seeds | P-196 |
| 529875-529899 | used | G4 dev seeds 29875-29899 + 500000 | P-183 |
| 530000-530999 | used | G2-era draws near 5303xx (530320-530339); r = 2 images of 28xxx | pilot_r2 README |
| 531000-531999 | reserved | G2-B1c +500000 streams (531320-531339) | PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md:212 |
| 533000-538999 | approved-unused | G4 scored draws s + 500000 + 1000 r (r <= 5); 533000-533999 also D28-D39 coverage (used offline) | criteria.py; P-183 |
| 600000-602999 | used | D29 / G6 draft solver tests, batches, planner draws | PHASE_6_G6_PLAN_DRAFT.md §10 |
| 610000-610039 | used | D30 dev pools (also D34, D35, D37) | D30_g6_edge_value/README.md |
| 620000-620039 | used | D30 held-out pools (also D35, D37) | D30_g6_edge_value/README.md |
| 699000-699004 | used | G6 draft smoke probes | PHASE_6_G6_PLAN_DRAFT.md §10 |
| 729700-729779 | used | D24 physics stream default_rng(seed + 700000), seeds 29700-29779 | D24_b0_stress_map/stress_map.py:38 |
| 829700-829779 | used | D24 physics stream default_rng(s + 800000) | D24_b0_stress_map/stress_map.py:57,87 |
| 880000-880999 | used | D49 unit tests and probes (symbolic only) | D49 README |
| 900000-900399 | used | G6 draft smoke probes; facelet-test draws | G6 draft §10; ROADMAP brief #35 |
| 938000-938009 | used | S0 offline planning only: random_scramble(10, draw) of the D49 S0 dry run (scrambles seen; never a G6 trial draw) | D49 s0_dryrun/specs |

### 8.3 Free blocks and the G6 proposal (`PROPOSAL`, Q-8 / Q-16; decision brief G-7)

- `seed_audit.py free` (`FACT`, 2026-12-19, window 30000-99999, 1000-wide aligned blocks, draw = s + offset + 1000 r,
  r ≤ 5): with offset 700000 the free blocks start 34000-39999, 51000-77999 (gaps at 78000), 79000-85999...; the
  same list holds for offset 400000. 32000-32999 is not free (a text mention), 31000-31999 is the G2-B1c reservation,
  40000-50999 G3.
- **SEED-1 (`FACT`, 2026-12-19):** the earlier candidate 34000-34999 is **not free**: G5 development used
  34700-34739 (`g5-perception-kickoff` a0fad51, registered there after the audit below; 22 states rendered in
  a06d3cd). It is now in the registry (§8.1, §8.2) and `seed_audit.py` reads every branch and remote-tracking ref in
  `free` as well as `check`, and refuses a clean `check` unless `REQUIRED_BRANCHES` (incl. the G5 branch) were read.
- **Proposed G6 block: trial seeds 52000-52999, draw = seed + 700000 + 1000 r (r ≤ 5) → draws 752000-757999** (SEED-1, 2026-12-19: moved from 34000-34999, which contains the G5 development block 34700-34739, g5-perception-kickoff a0fad51).
  `seed_audit.py free` and `check` with branches (`FACT`, `results/seed_audit_checks_2026-12-19_seed1.json`): no use
  in the worktree, the 32 branches and remote-tracking refs (6266 distinct blobs) or the registry; hits read by
  hand are listed there. The record below is that of the withdrawn 34000-34999 candidate (kept as history): `seed_audit.py check` (`FACT`, `results/seed_audit_checks_2026-12-19.json`, every
  hit read by hand): **no use** in the worktree (9,996 files), in any of the 32 local branches (6,199 distinct blobs
  < 3 MB) or in the file names of the 31 other checkouts under `C:\dev` (293,701 files). The only hits are G3 SAC
  pilot `timesteps` values (34000, 34160, ...; the seeds in those rows are 2002xx-2003xx) and the D49 proposal text
  itself (also quoted in `g4-postpilot-prep:docs/DECISION_REGISTER_2026-12-19.md:150`). The draws stay clear of
  D24's +700000 stream (729700-729779).
- **Sub-blocks (one 1000-block, so no draw image of one sub-block equals a draw of another):** 52000-52099 G6
  development (S2/S3 preparation runs), 52100-52199 unscored multi-solve pilot (decision brief G-15), 52200-52999
  registered block (N set later). Two separate 1000-blocks with the same offset would collide (seed s, r = 1 has the
  draw of seed s + 1000, r = 0); a second block needs another offset or a gap of ≥ 6000.
- **Caveat for the first runs (C6 seed guard):** these seeds are outside `seq_tour.SEEDS_OK`, so they can run only
  through `seed_guard = "runner_seeds"` (G4 scored-seed path reused; acceptance at G4 sign-off) or after a
  `SEEDS_OK` change. Options for S2/S3 before that (decision brief §3.2): (i) withdrawn 2026-12-20 — G6 uses none of
  28151-28199 (reserved for G4 PR2/PR3 and the G4 reserve; G4 round-3 proposal rev 2 on P-208; `g6_exec` refuses
  them under every `seed_guard` mode); (ii) re-use spent dev seeds (28100-28150) with new G6 plans as development
  runs (no fresh seed consumed; their outcomes are development data anyway, P-193 (b)); (iii) wait for G4 sign-off
  and use 52000-52099 through `runner_seeds`.
- **S0 dry-run block (registered as offline planning only):** synthetic trial seeds 38000-38009, draws 938000-938009
  (`random_scramble(10, draw)`); nothing simulated; never to be used as G6 trial seeds or draws (README §15.3).
- Before registration the block needs the recorded freeze-time re-run of `seed_audit.py check` (the P-196 practice)
  and a DECISION_LOG row; this audit is not a completeness guarantee (`.npz` / `.gz` contents, other machines and
  files > 3 MB were read by name only).

## 9. Staged plan (`PROPOSAL`; each stage unscored, small, falsifiable; stop and report on failure)

| Stage | Question | Pass line | Cost (`INFERENCE`) | Depends on |
|---|---|---|---|---|
| S0 (done, D48/D49 offline) | pipeline, verdict, ledger, runner (`g6_exec.py`, fake executor only), compile driver, stage solver, C13 probe prepared, C9 design | unit tests pass | done | — |
| S0b C13 probe | contention curve at c = 1, 2, 4 (8) | report only; D-1 rule | ≈ 1 machine-day | PR2 finished and reported; user-approved day (Q-19) |
| S1 compile | do stage-R / stage-S plans compile with the G4 round-2 semantics? failure kind per op, CPU time | report only; ≥ 4/5 stage-R plans compile, else RCA | 5-10 plans, 5-9 CPU-h | PR2 finished; no compiler change from the PR2 RCA |
| S2 partial solve | first ~12 ops of a stage-R plan, development seed | G4 criteria on the executed prefix | ≈ 3 h | S1; G4 sign-off or an approved dev-seed path. `FACT` (code): `seq_tour.scored_tour` calls `run` without `stop_after`, so a partial solve cannot go through the G6 runner; it needs the `seq_tour.py` command line (`--stop-after`, a dev seed in `SEEDS_OK`) (Q-20) |
| S3a first stage-S solve | one uninterrupted ≈ 50-op solve, colour-solved | §5.1 PASS | ≈ 4-5 h per attempt | S2 |
| S3b first stage-R solve | one ≈ 98-op solve | §5.1 PASS | ≈ 6-9 h per attempt | S3a |
| S4 camera in the loop | as S3 with G5's t0 state and checks | §5.1 + G5 rules | + renders | G5 passed |
| S5 registered block | N solves per stage, N from the cap | H1-H6 | §4 | S4, approved pre-registration, DECISION_LOG row |

Before G5 passes, S1-S3 are "G6 preparation" runs with simulator-truth input, labelled so (G6 draft §4).

## 10. Decisions still needed from the user (each with a recommendation; none decided here)

Ids: the decision brief's **G-n** is the single list (map: `G6_DECISION_BRIEF_DRAFT.md` §6); column G gives it.

| # | G | Decision | Recommendation (`PROPOSAL`) |
|---|---|---|---|
| Q-1 | G-3 | Solver (P-148 (b), G6 draft Q1) | in-house two-phase as baseline, verified by both models per solve; no GPL code |
| Q-2 | G-3 | Solution choice (G6 draft Q2) | option A (shortest within the stage policy) as baseline; B (re-rank alternatives by planner cost) only as a reported comparison |
| Q-3 | G-4 | Stage policy (finding 1) | stage S: target = L_s ≤ 10 (max length 30, phase-1 bound ≥ L_s); stage R: target 20 with the (12/30 s, 13/60 s, 14/120 s) ladder, accept a verified 21 (3/40 in the probe) rather than skip the draw; the recorded solution is authoritative (13/40 random states not bit-reproducible); minimise off (on only for reporting) |
| Q-4 | G-2 | Stages and L_s (D48 D-4) | c: stage S (L_s = 10) first, reported as a short-scramble solve; then stage R |
| Q-5 | G-6 | Failure-reason rule (finding 3) | primary = first-failed-op reason with the SAFE_STOP refinement; carry drop = `HANDOFF_FAILURE`/`carry_drop` (or approve a new `CUBE_DROPPED` label); G4-table reason kept as secondary |
| Q-6 | G-5 | Pass shape (G6 draft Q11) | H1 existence + H3/H4 zero tolerance + H2 reported k/N with exact intervals; no success-rate threshold in v1 |
| Q-7 | G-8 | Compile-failure fallback | next draw r + 1 (listed in `skipped_draws`, outside N), not the next solver alternative |
| Q-8 | G-7 | Seed block and draw rule (finding 4) | trial seeds 52000-52999, draw = s + 700000 + 1000 r (r ≤ 5), sub-blocks 52000-52099 dev / 52100-52199 pilot / 52200-52999 registered; `seed_audit.py check` found no use across every branch (2026-12-19, SEED-1, §8.3); re-run the check at the freeze; adopt `seed_audit.REGISTRY` (§8) as the tracked registry (roadmap brief #35 a) |
| Q-9 | G-11 | Compute caps | S1 ≤ 9 CPU-h; S3 ≤ 60 machine-h; scored cap after S3 |
| Q-10 | G-10 | Parallelism | c = 1 until the D48 D-1 probe; then c from its curve and the memory gate |
| Q-11 | G-9 | Retry budget (C7) | per-solve budget ≈ 10 (1 per handoff), changed in `seq_tour.py` and `criteria.py` together after G4 sign-off, or a G6-own thresholds check — the user picks which |
| Q-12 | G-18 | Storage | arrays outside git with ledger for blocks > 10 solves; archive + off-machine copy; keep all arrays |
| Q-13 | G-1 | Recolouring wording (D48 D-3 a) | "colour-solved (recoloured start)" in every G6 claim |
| Q-14 | G-14 | First solves before G5 (G6 draft Q9) | yes, as "G6 preparation", simulator-truth input, labelled |
| Q-15 | G-12 | S1 timing (D48 D-8) | after PR2 ends and no tour runs; `g6_compile.py --dry-run` first, then `--confirm-compile` |
| Q-16 | G-7, G-9 | Seed-guard path for G6 runs (C6; `g6_exec.py` `seed_guard`) | registered block: accept `"runner_seeds"` (G4 scored-seed path and marker reused for G6 seeds, no frozen edit) at G4 sign-off, or change `SEEDS_OK` / add a G6 marker after sign-off. First preparation runs (S2/S3): `"dev"` works only with seeds in `SEEDS_OK`; G6 uses none of 28151-28199 (reserved for G4 PR2/PR3 and the G4 reserve; G4 round-3 proposal rev 2 on P-208; refused under every guard mode, `G4_RESERVED_SEEDS`); options: re-use spent dev seeds 28100-28150 with new G6 plans (development data), or wait for sign-off and use 52000-52099 via `"runner_seeds"` (§8.3) |
| Q-17 | G-11 | Compute-cap semantics | the G6 runner **stops itself** before a trial whose busy-host estimate would cross `compute_cap_h` (STOP-AND-REPORT, exit 4; implemented), unlike G4's operator-triggered line; a refused start uses no start |
| Q-18 | G-11 | Per-solve wall cap (`per_solve_wall_cap_h`) | flag only (record + log line; implemented) for S2-S3; decide before a registered block whether a watchdog terminates the worker (an interruption, or a `CPU_TIMEOUT` record — the latter needs a record from a killed tour) |
| Q-19 | G-10 | C13 probe (D48 D-1) | run after PR2 and its report, on one user-approved machine-day, on the post-PR2 commit, spent dev seed 28145 with the D10 plan (identical tours); arrays outside git |
| Q-20 | G-13 | S2 partial-solve path | `seq_tour.py` command line with a dev seed and `--stop-after` (UNSCORED dev run, files as D26/D28 dev tours), not the G6 runner |
| Q-21 | G-16 | C9 checkpoint (D48 D-6) | not for the first G6 stages (`C9_CHECKPOINT_DESIGN.md`); count interruptions; reconsider at ≥ 1 per 10 solves |

## 11. What this outline does not do

- It registers nothing: no seed block, threshold, cap, stage or scramble distribution is in force.
- The G6 runner has only run against a fake executor (D10 record replays); its real adapter has never run and its
  command line refuses a real start. The C13 probe has never run. C9 is a design note.
- No G6 plan has been compiled; no G6 solve has been simulated; the compile driver is untested against a real
  compile; every G6 time and memory figure is an extrapolation from six-move tours.
- It changes no frozen file, no decision-log row, no master-spec or validation-plan text.
- It does not claim a physically scrambled assembly, optimal solutions, sim-to-real transfer or an RL contribution.
