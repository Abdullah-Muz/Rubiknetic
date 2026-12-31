# Phase 6 (G6) Pre-registration DRAFT v0: integrated full-cube solves (recoloured start)

**Status: DRAFT v0 — NOT IN FORCE. UNSCORED. Requires G4 sign-off and user decisions.** Nothing here is registered,
approved, frozen or validated: no seed block, scramble distribution, threshold, cap, sample size or tool hash is in
force. Written 2026-12-19 on branch `g6-offline-tools` (D49, worktree `C:\dev\Rubiknetic_wt_g6_offline_tools`) from
`G6_PREREG_OUTLINE_DRAFT.md` ("the outline"), `G6_DECISION_BRIEF_DRAFT.md` ("the brief", decisions G-1..G-27), the
D49 README, D48 `experiments/D48_g6_groundwork/G6_GROUNDWORK_2026-12-18.md` ("D48") and the G6 plan draft
`experiments/PHASE_6_G6_PLAN_DRAFT.md` ("the G6 draft"), in the section structure of the G4 pre-registration draft
(`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`, revision 2a; revision-3 candidate
`experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`).

- **Before it can be in force** (as G4 draft status block, lines 22-24): G4 signed off (DECISION_LOG gate table line
  290: G4 AUTHORISED for design and unscored pilots, not signed off); G5 passed or the user's explicit decision that a
  G6 block may run with simulator-truth input labelled "G6 preparation" (⟦PH-17⟧); every placeholder ⟦PH-n⟧ of §9.2
  decided by the user; the code of §10 finished and tested; review rounds until "ACCEPTABLE AS IS"; the user's
  approval recorded in `docs/DECISION_LOG.md`; a freeze commit. DECISION_LOG gate table line 292: **G6 NOT STARTED**;
  line 291: **G5 NOT STARTED**.
- Gate: `docs/VALIDATION_PLAN.md` G6 (lines 94-102). **Pass line (`FACT`, line 102):** "independently verified solved
  states and transparent success denominator/failure taxonomy; must not require hidden mid-episode reset."
- The round-2 G4 pre-freeze pilot PR2 (P-196, P-199, P-200) was running when this was written. **No PR2 result is
  used**; no `pilot_r2/run/` or `pilot_r2/logs/` file was read. No MuJoCo simulation, compile or rendering was run.
- **Labels:** `FACT` (committed record, code, test result or approved decision; source file:line given), `INFERENCE`,
  `ASSUMPTION`, `PROPOSAL`, `DEV` (unscored D48/D49 offline measurement, never a validated result). **Placeholders**
  ⟦PH-n: …⟧ need a user decision (list in §9.2); ⟦FREEZE: …⟧ can only be filled at the freeze commit.
- Line numbers of D49 code refer to branch commit `34f12a9` (unchanged at `a4a1ae8`); D49 README line numbers to
  `a4a1ae8` (shifted by its contents table); frozen G4 files to `main` `da155ab` (the branch base) unless stated.

## 0. Disclosure (read first)

1. **Everything below was designed after unscored development on the same simulator** (`FACT`): G4 development and
   pilots (P-168..P-200), D10's six-tour pilot (P-193, a NEGATIVE feasibility result) and the D48/D49 offline work.
   Only the registered block of §3.4 would be independent of the design.
2. **No G6 solve has ever been simulated and no G6 plan has ever been compiled** (`FACT`, D49 README §4, §10.1, §16).
   Every time, memory and size figure for a solve is an extrapolation from six-move tours (`INFERENCE`, D48 §1.2).
3. **The only end-to-end evidence for the executor at length is D10** (`FACT`, P-193; outline line 25): per-op ledger
   A→B 4/34, B→A 0/30, carry 2/22, turn 0/24, t0 0/6 = 6/116 failed ops (95 % upper bound 9.95 %); 2/6 tours passed.
   `INFERENCE` (D48 lines 39, 255): at about 98 ops a 50 / 80 / 95 % solve success needs a per-op failure rate
   ≤ 0.70 / 0.23 / 0.052 %; D10's 5.2 % gives about 0.5 %. **Reliability, not tooling, is the binding constraint**; a
   v0 reader should expect the first stages to measure failure, not to demonstrate success.
4. **The scramble is realised by recolouring, not physically** (`PROPOSAL`, brief G-1 a): the simulated cube starts in
   the solved home assembly and the registered scramble X is applied logically. A G6 solve is therefore physically a
   long G4-style tour of X's solution from home (`INFERENCE`, outline lines 80-81). The mandatory wording of §3.5 is
   part of every result.
5. **Full-solve plans with the G4 round-2 edge set are long** (`DEV`, D49 README lines 225-230): 88-108 ops incl. t0,
   mean 100.2, for five uniform random states (draws 880020-880024); a 10-move short scramble needs 46-55 ops, mean
   49.0 (`DEV`, README line 453, S0 draws 938000-938009).
6. **Solver time-outs make some solutions non-reproducible** (`DEV`, README line 222): 13/40 uniform random states
   involved a timed-out ladder attempt; the recorded solution is authoritative for those draws (§3.3).
7. **`ASSUMPTION`s carried from G2/G4** (G4 draft §0 item 6) all apply: M7 clearance and magnet law, pad friction and
   compliance, F/T sensor model and noise, Menagerie joint parameters, collision geometry at the fingertip boxes.
   Added for G6: identical simulated pieces apart from colour (needed for recolouring, `recolour.py:52-57`).
8. **Simulation only.** Nothing here establishes sim-to-real transfer.
9. **Another project's WSL jobs share the machine** (`FACT`, P-185 (3), G4 draft §0 item 9): load and memory are
   recorded per record; wall-time figures carry a quiet / busy range (D48 line 20).

## 1. Question, hypotheses and mapping to VALIDATION_PLAN G6

**Question (`PROPOSAL`, outline lines 44-47):** can the frozen G4 executor (classical controllers, D28 planner and
compiler, `seq_tour.py`), fed with a symbolic solver's solution of a registered scramble X, take the cube from a
recoloured start to an independently verified colour-solved state through robot contacts only, without any hidden
reset — once (G6 item 4), and then on a pre-registered scramble distribution with a declared denominator (G6 item 5)?

### 1.1 Hypotheses (`PROPOSAL`; outline lines 49-57; brief G-5 a)

| ID | Hypothesis (falsifiable) | Primary measurement | Pass line |
|---|---|---|---|
| H1 first verified solve | ≥ 1 uninterrupted solve passes every per-solve criterion (§5.1) | per-solve verdict | ≥ 1 PASS in the registered block, per stage, the stage named in the claim |
| H2 solve-level success | the success rate is reported, not assumed | k/N, two-sided exact (Clopper-Pearson) 95 % interval, one-sided 95 % lower bound | **none in v1** (⟦PH-14⟧; brief G-5 a) |
| H3 integrity | no hidden reset, state edit or unreported restart | `hidden_reset`, G4 `integrity`, edit/model audits (§7.7) | **0** violations; a violation makes the run INVALID |
| H4 independent verification | "solved" is shown by the oracle and two cube models, not by the controller | colour-solved by the cubie, facelet and geometric paths (§3.5); scramble ∘ solution = identity in both models | **0** disagreements; every PASS colour-solved by all three paths |
| H5 transparent taxonomy | every started solve counted, every failure labelled | N = every started trial; reason rule §5.3 | 0 unlabelled failures, 0 dropped trials |
| H6 cost | the block fits the registered cap | CPU-h, wall-h, peak RSS per solve and total | within ⟦PH-7⟧; an exceeded cap stops the run (§6.3) |
| H7 per-op exposure | where solves fail | per-op exposure and failure counts (t0, A→B, B→A, carry, turn) with exact upper bounds | reported only; independence across ops is an `ASSUMPTION` (D48 §3) |

`INFERENCE` (outline lines 59-60): H3 and H4 are zero-tolerance integrity claims, H1 an existence claim, H2 a reported
rate, because no feasible N certifies a high success rate at present per-op rates (§6.1).

### 1.2 Mapping to VALIDATION_PLAN G6 (lines 96-100)

| G6 item | Measurement / criterion (`PROPOSAL`) | Evidence today (`FACT` / `DEV`) |
|---|---|---|
| 1. Legal scrambles from an independent symbolic oracle | X = `random_scramble(L_s, draw)` or `uniform_random_state(draw)` from a registered draw rule (§3.4); X recorded in both cube models before t0; reachability by group invariants | `g6_pipeline.make_scramble` (line 107), `rubiknetic.g6.cube` sampler; tests `test_d49_pipeline.py`, `test_d49_cube.py` |
| 2. Observes, plans and executes through robot contacts only | solution → D28 planner (round-2 set) → `g6_compile.py` → executor; G4 integrity and controller-blindness checks at the frozen code. **Observation:** simulator-truth t0 state until G5 passes (⟦PH-17⟧); recolouring needs no t0 estimate because the start is home by construction | G4 executor development only; no G6 run |
| 3. All rotations, releases, handoffs and verifications traced | one record per solve, every op traced (G4 record + `g6` block, `g6_exec.py` README §11.1); per-turn oracle state chain | record format tested on D10 replays only (`test_d49_exec.py`) |
| 4. ≥ 1 uninterrupted, independently verified full solve on a nontrivial legal scramble | H1 per stage; "nontrivial" for a 10-move stage S is the user's call (⟦PH-1⟧) | none |
| 5. Pre-registered distribution of randomized unseen scrambles (target 100 if compute allows) | stage-R block of N = ⟦PH-6⟧ draws, N declared from the cap (§6) | none; at D48's model 100 stage-R solves ≈ 27 (quiet) / 39 (busy) machine-days at c = 1 (§6.2) |
| Pass: verified solved states; transparent denominator / taxonomy; no hidden reset | H3, H4, H5 | verdict `g6_verdict.py` (C5) on D10 fixtures reproduces the D10 outcome 2/6 (`test_d49_verdict.py`) |

**Out of scope (as G6 draft §1):** sim-to-real; optimal solutions; turner/stabiliser role swap beyond G4 (P-168 D-6);
RL (brief G-21: classical baseline first, P-148 (a)); replanning after a failure (brief G-17 a); in-tour checkpoints
(brief G-16 a).

## 2. System under test (to be frozen; `PROPOSAL`)

- **Executor:** the G4 executor as signed off at G4 (`experiments/D28_g4_planner/seq_tour.py` with D26 `handoff.py`,
  `signals.py`, `tour.py` and their imports), unchanged except the two frozen-file items of §2.2, if the user chooses
  the editing route. ⟦FREEZE: G4 sign-off commit⟧.
- **Planner:** D28 `planner.py`, allowed set = run edges + greedy ranks 1-4, 7 of `coverage_coax_L6.json` (ranks 5, 6,
  8 excluded: P-183 D1, P-184 (1), P-188 G-1 c), tag `k8-x568-sg10` (outline lines 96-97; brief G-19 a, ⟦PH-20⟧).
- **Compiler:** D28 `compile.py` through `compile_batch.py`'s own `_init(8, [5, 6, 8])`, driven by D49 `g6_compile.py`
  (`FACT`, code: `g6_compile.py:1-46`): carry stand gate 10 mm (`compile.py:137`), P1 continuity 0.2 rad
  (`compile.py:71`, P-195), `MAX_EXPANSIONS = 400` (`compile.py:650`). No frozen compile file is edited
  (outline line 229).
- **Solver:** in-house two-phase `src/rubiknetic/cube_solve/solver.py` with the stage policy of
  `rubiknetic.g6.stage_solve.policy_for_stage` (`stage_solve.py:79-106`), every solution checked in both cube models
  (⟦PH-2⟧, ⟦PH-3⟧; brief G-3, G-4).
- **G6 runner:** D49 `g6_exec.py` (C4; README §11), built on the G4 runner's read-only helpers; **untested against
  real simulation** (README §11.3). Today it refuses real starts (`g6_exec.py:82` `REAL_EXECUTION_ENABLED = False`)
  and scored starts (`g6_exec.py:81` `G6_FROZEN = False`); both are flipped only in the freeze commit.
- **Verdict:** D49 `g6_verdict.py` (C5) importing G4 `criteria.py` read-only, plus `rubiknetic.g6.recolour` and
  `rubiknetic.g6.stats` (§5, §7.5).
- **Storage:** `rubiknetic.g6.ledger` (C11; §7.8).

### 2.1 Tools and hashes to be pinned at the freeze (`PROPOSAL`)

The freeze commit pins the SHA-256 of every file below in the G6 manifest (as `g6_exec.CODE_FILES` =
`g6_integrity.CODE_FILES` does today for 12 of the 15 D49 files below, plus `g6_integrity.py` and `g6_draws.py` added
in the seventh session; not yet for `g6_compile.py`, `s1_compile.sh`, `run_logged.sh`) and in this document. The values shown are **draft-time values at `34f12a9` (first 16 hex digits), for orientation only;
they will change** and are not a registration.

| Role | File | Draft-time SHA-256 (16 hex) |
|---|---|---|
| G6 runner | `experiments/D49_g6_offline/g6_exec.py` | `4edb9c2f1fa9e0b0` |
| trial-list validation, budget | `experiments/D49_g6_offline/g6_runner.py` | `27ff55441a06edb2` |
| scramble / solve / plan specs | `experiments/D49_g6_offline/g6_pipeline.py` | `ef3a5bd10e14d2f2` |
| verdict (C5) | `experiments/D49_g6_offline/g6_verdict.py` | `3eb7ac3798e41da9` |
| compile driver (S1) | `experiments/D49_g6_offline/g6_compile.py` | `0c5f621dea20e934` |
| S1 launcher | `experiments/D49_g6_offline/s1_compile.sh` | `f16f47e93dada693` |
| logging wrapper (copy of `tools/run_logged.sh` @ `a9b09ef`) | `experiments/D49_g6_offline/run_logged.sh` | `773837787e64b62b` |
| read-only loader | `experiments/D49_g6_offline/d49_readonly.py` | `f69a44a5bcf948ee` |
| seed / draw registry and audit | `experiments/D49_g6_offline/seed_audit.py` | `8c6f4e3804b5c6c0` |
| cube helpers, sampler, recolouring model | `src/rubiknetic/g6/cube.py` | `63d16121e6ba8ec5` |
| exact intervals | `src/rubiknetic/g6/stats.py` | `0acbf28f5e6fae75` |
| stage solver policy | `src/rubiknetic/g6/stage_solve.py` | `d955ec6c223da0fb` |
| recolouring adapter + report wording | `src/rubiknetic/g6/recolour.py` | `47dc183a58e19bb9` |
| array ledger | `src/rubiknetic/g6/ledger.py` | `81d829c0107f7fcb` |
| package init | `src/rubiknetic/g6/__init__.py` | `0717a0a818a50530` |
| frozen G4 inputs (already frozen by G4) | `compile_batch.py` (pinned in `g6_compile.py:80`: `d50f7def…`), `compile.py`, `planner.py`, `seq_tour.py`, `criteria.py`, `run.py`, `pilot_r2/check_plans.py`, `cube_solve/solver.py` | `d50f7def717016f4`, `ef19af509a112ed9`, `72b57f47037e6f5e`, `3b0a6e67396a659e`, `b0b8afd835f123f9`, `fd6d6ca4c566cdc9`, `38dfb7fb8d945afb`, `c1637c32a6ba406e` |

Plus every compiled plan file and plan spec (artifact hashes in the manifest, as G4 §3.3 item 2), the trial list,
the seed registry snapshot and the C13 probe result if used for c > 1. ⟦FREEZE: full 64-hex values and commit⟧.

### 2.2 Frozen-file changes needed after G4 sign-off (list only; outline §7; brief G-9)

| # | File (G4-frozen) | Change | Route (⟦PH-10⟧, ⟦PH-11⟧) |
|---|---|---|---|
| C6 seed guard | `seq_tour.py:90` `SEEDS_OK`, assert `:279` | admit G6 seeds | (a) no edit: `seed_guard = "runner_seeds"` (G4 scored-seed path reused, `g6_exec.py` README §11.2), accepted at G4 sign-off; (b) widen `SEEDS_OK` / add a G6 marker |
| C7 retry budget | `seq_tour.py:121` `RETRY_MAX_TOUR = 3` and its copy `criteria.py:116`, checked by `thresholds_in_force` (`criteria.py:539-549`) and the tour retry count (`criteria.py:1224-1225`) | per-solve budget ≈ 1 per handoff (G6 brief D-10: ≈ 10) | (a) change both files together after sign-off; (b) keep them and give the G6 verdict its own thresholds check |

`FACT` (outline line 233): any controller-path edit before the G4 freeze voids PR2 as pilot of record (P-199 (2)), so
C6/C7 wait for sign-off. `FACT` (`g6_exec.py` README §11.2): with today's code a G6 trial always runs the whole plan;
`scored_tour` has no `stop_after`.

## 3. Task distribution

### 3.1 Stages (`PROPOSAL`, ⟦PH-1⟧; brief G-2 c; outline lines 64-73)

| Stage | Scramble X | Solver policy | Expected ops (`DEV`) | Wall per solve, one process (`INFERENCE`) |
|---|---|---|---|---|
| **S — short scramble** (stepping stone; never reported as a "random cube") | `random_scramble(L_s, draw)`, L_s = ⟦PH-1: 10 proposed (8 for more margin; not 12, outline line 125)⟧ | target = L_s, max length 30, phase-1 bound ≥ max(12, L_s), attempts 120 s then 600 s (`stage_solve.py:90-96`) | 46-55, mean 49.0 (README line 453) | 2.97-3.46 h quiet / 4.36-5.08 h busy (README line 456) |
| **R — random state** (G6 items 4-5) | `uniform_random_state(draw)` (D49 sampler) | target 20, max 30, ladder (12, 30 s) → (13, 60 s) → (14, 120 s) (`stage_solve.py:104-106`) | 88-108, mean 100.2 (README line 228) | 6.4 h quiet / 9.4 h busy at ≈ 98 ops (D48 line 78) |

`INFERENCE` (outline lines 71-73): at D10 case B/C per-op rates a 10-move solve is 1.5-3.5× likelier to succeed than a
20-move one (D48 §3.3), and it exercises every G6 component at about half the machine time.

### 3.2 Start state and holds (`PROPOSAL`, outline lines 130-133)

Start = G4 home assembly (`t0_solved`), recoloured to X (§3.5). Hold by seed parity (even c1, odd straddle) as the G4
scored rule (P-187 #12 a). Roles as G4: only arm A holds for a turn, only arm B turns.

### 3.3 Solving, planning and compiling (`PROPOSAL`; outline lines 94-107)

1. Trial i with seed s_i takes draw d_i = s_i + ⟦PH-4: 700000 proposed⟧ + 1000·r, r = 0 first. X is generated from
   d_i by the stage's scramble kind, recorded in both cube models (`g6_pipeline.build_plan_spec`, line 239).
2. The stage policy solves X; the solution is verified in both models (scramble ∘ solution = identity) and recorded
   with every attempt, its time-out flag and `reproducible` (= no attempt timed out). **The recorded solution is
   authoritative** (⟦PH-3⟧: accept a verified solution of 21 moves in stage R, 3/40 in the probe, outline line 127).
   Solution choice: the policy's first solution meeting the target (⟦PH-2⟧ option a; alternatives re-ranked by
   planner cost only as a reported comparison).
3. The D28 planner plans the solution over the round-2 set (§2). A solution the planner cannot plan is
   `PLANNER_FAILURE`: outside N, listed, the trial takes r + 1.
4. **All registered plans are compiled before the freeze** (as G4 §3.3 item 2) with `g6_compile.py --confirm-compile`
   (S1 launcher pattern, README §16). Post-compile gates: pilot_r2 `check_plans.check_plan` G2-G5 with G1 replaced by
   "meta.moves = the G6 solution", and compiled turn ops = solution (`g6_compile.py:1-46`). A compile or gate failure
   is listed in `skipped_draws` (outside N) and the trial takes r + 1 (⟦PH-13⟧; brief G-8 a), never the next solver
   alternative, so plan selection depends on compile outcome only through this listed rule. `FACT` (code
   `g6_draws.py`, review R4 fixed): each listed draw carries hashed evidence of a permitted reason (plan spec status,
   or a registered compile summary's record / gate result); the runner refuses and the verdict invalidates a list
   that breaks the rule.
5. **Stop rule** (`PROPOSAL`, mirrors G4 P-183 D6, G4 draft line 172): if more than ⟦PH-13: 5 % proposed⟧ of the draws
   needed are skipped (planner or compile), or any trial needs r > ⟦PH-24: 5 proposed⟧, the pre-registration does not
   freeze and the result is reported.
6. No registered plan is simulated before the registered run (static kinematics only).

### 3.4 Seeds and draws (`PROPOSAL`, ⟦PH-4⟧, ⟦PH-5⟧; outline §8; brief G-7)

- **Registry:** `seed_audit.REGISTRY` (`seed_audit.py`; outline §8.1-8.2) is the source of truth; seeds and draws
  share one integer namespace (`default_rng(int)`), so every number is checked against both columns (outline lines
  249-253). The registry snapshot at the freeze is a hashed artifact.
- **Proposed block** (outline §8.3): trial seeds **52000-52999**, draw = s + 700000 + 1000 r (r ≤ 5) →
  draws 752000-757999 (SEED-1, 2026-12-19: moved from 34000-34999, which contains the G5 development block 34700-34739, g5-perception-kickoff a0fad51). Sub-blocks: 52000-52099 G6 development, 52100-52199 multi-solve pilot (brief G-15),
  52200-52999 registered block (N = ⟦PH-6⟧; stage S and stage R take disjoint, contiguous sub-ranges
  ⟦PH-6: split⟧). `FACT` (`results/seed_audit_checks_2026-12-19_seed1.json`): no use found in the worktree, the
  32 branches and remote-tracking refs, or the registry; not a completeness guarantee.
- **Never to be used by G6 (used or reserved elsewhere):** 34700-34739 (G5 development, SEED-1), 28151-28199 (P-196 PR2 range), 33000-33999 and
  533000-538999 (G4 scored), every row of the registry, the S0 offline-planning draws 938000-938009 and their seeds
  38000-38009 (README §15.3).
- **First preparation runs (S2/S3) before the block can run** (brief §3.2): ⟦PH-5: (iii) wait for G4 sign-off and use
  52000-52099 through `runner_seeds` proposed; (ii) re-use spent dev seeds 28100-28150 with new G6 plans; (i)
  28163-28199 only with a new explicit approval⟧.
- `seed_audit.py check` is re-run on the block at the freeze and its output committed (P-196 practice).

### 3.5 Scramble realisation and mandatory report wording (`PROPOSAL`, ⟦PH-19⟧; brief G-1 a; D48 D-3 a)

**Method (`FACT`, code `recolour.py`; `test_d49_recolour.py`):** the cube is physically home at t0
(`t0_observed_state` = solved); X is applied logically. `recolour_record` maps the oracle's physical states to the
logical state X * P and returns `COLOUR_SOLVED`, `NOT_COLOUR_SOLVED`, `START_NOT_HOME`, `NOT_CHECKABLE` or
`PATHS_DISAGREE` from three separately written paths (cubie model, `cube_solve.facelets`, geometric sticker model).
`PATHS_DISAGREE` fails the solve **and** makes the run INVALID (§5.4; `g6_integrity.PATHS_DISAGREE_RULE =
"invalid_run"`, the strict default while decision G-26 is open); any other status than `COLOUR_SOLVED` fails the solve
(review R6). On the D10 records read as solves of X = S⁻¹ it reproduces
2/6 colour-solved (README line 425-428).

**Mandatory wording in every G6 report, figure caption, abstract and claim** (`recolour.py:41-63`
`REPORT_WORDING`, reproduced verbatim):

- Claim term: **"colour-solved (recoloured start)"**.
- Method sentence: "Each solve starts from the solved home assembly; the registered scramble X is applied logically
  by relabelling the stickers (recolouring), not by physically scrambling the cube. A solve counts as colour-solved
  when the oracle's final physical cubie state P satisfies X * P = identity (equivalently P = X^-1), checked by the
  cubie model, a facelet model and a geometric sticker model."
- What it shows: "The robots executed, through contact only, every face turn, handoff and regrasp of the registered
  solution of X, and the cube ended in the permutation P = X^-1, which would show one colour per face had its
  stickers been painted as X."
- What it does not show: "It is not a solve of a physically scrambled assembly: the physical pieces start at home and
  end at X^-1, not at home; the physical cube's own colours end scrambled. No perception of a scrambled cube is
  involved unless G5's camera checks are reported separately. Physical differences between a home start and a
  scrambled start (piece-specific friction, magnets, wear) are not modelled because the simulated pieces are
  identical apart from colour (ASSUMPTION; disclose it)."
- Forbidden in any claim: "solved a scrambled cube", "physically scrambled", "unscrambled the cube", "returned the
  cube to its solved state".
- Per-result fields: scramble X (cubie record and, if any, its move sequence); draw rule and draw; solution
  executed; final physical state P; logical state X * P; colour_solved by each of the three paths;
  `physical_start_home`.

Any change of this wording after the freeze is a deviation (§7.9).

## 4. Conditions and blocks (`PROPOSAL`)

| Block | Seeds | Content | Purpose | Counts toward H1-H6 |
|---|---|---|---|---|
| D (development) | 52000-52099 (⟦PH-5⟧ for runs before sign-off) | S2 partial solve (first ~12 ops of a stage-R plan via the `seq_tour.py` command line, brief G-13), S3a/S3b first solves | feasibility; unscored | no |
| P (multi-solve pilot) | 52100-52199 | 3-5 stage-S and/or stage-R solves through `g6_exec.py` in pilot mode (brief G-15 a) | runner, budget and record check at length; unscored | no |
| S (registered, stage S) | ⟦PH-6⟧ inside 52200-52999 | N_S stage-S solves | H1 (stage S), H2-H7 | yes |
| R (registered, stage R) | ⟦PH-6⟧ inside 52200-52999 | N_R stage-R solves | H1 (stage R), H2-H7; G6 item 5 | yes |

No fault-injection block in v1 (`PROPOSAL`): G4 covers injected faults; G6's failures are natural. Stage order: S
before R; R starts only if ⟦PH-18: block S complete, or user decision⟧. One trial per spawned process, as G4.

## 5. Criteria (stated before any registered data; `PROPOSAL`; implemented as a draft in `g6_verdict.py`)

### 5.1 Per-solve PASS (outline lines 179-185)

All of: (1) G4 `criteria.integrity` and `thresholds_in_force` pass, with the retry budget of §2.2 C7 (⟦PH-10⟧);
(2) every turn passes G4 `all_turns` (oracle match, per-turn physical state chain, drift, guard, contacts); (3) every
handoff and carry passes G4 `handoff_criteria` (support, retries, A7d, D8 pose ≤ 1 mm / 2°); (4) the executed turn
sequence equals the registered solution; (5) scramble ∘ solution = identity in both models; final physical state =
X⁻¹; colour-solved by all three paths (§3.5); (6) every planned op completed, no SAFE_STOP, no missed detection,
residual end ≤ 4°; (7) `hidden_reset` clean (`g6_verdict.py:171`: one H0, monotonic times, magnet counters).
Any failure → solve FAIL; the run continues with the next trial unless an integrity violation makes it INVALID
(§5.4). Thresholds are the G4 values in force at sign-off (§8), none retuned for G6.

### 5.2 Per-op attribution (H7; `FACT`, code `g6_verdict.py:65-170`)

Each executed op (t0, A→B, B→A, carry, turn) is counted as exposed; the op where the solve first failed is attributed
with the G4 reason table applied to that op's failures. Reported per op type: exposed, failed, one-sided 95 %
Clopper-Pearson upper bound. No claim rests on these numbers (independence `ASSUMPTION`).

### 5.3 Failure-reason rule (⟦PH-12⟧; brief G-6; outline lines 187-206)

`FACT` (`criteria.py:233-256` table, `:1795-1815` rule): under the G4 table the reason is that of the first failing
criterion id in section order; an online SAFE_STOP in an otherwise clean tour first fails `5.1 ops-recorded` →
`OTHER`; a carry drop maps through `5.3 support` → `HANDOFF_FAILURE`.

**Proposed G6 rule:** two reasons per failed solve.
- **Primary — first-failed-op reason**, with (a) a SAFE_STOP labelled by the rule that triggered it (A7d / A2-I1
  exhausted / R2 / P2 start guard → `HANDOFF_FAILURE`; jam stop → `EXCESS_FORCE`), never `OTHER` merely because ops
  were not all recorded; (b) a cube lost during a carry → `HANDOFF_FAILURE` with sub-label `carry_drop`
  (⟦PH-12: or a new `CUBE_DROPPED` label, a VALIDATION_PLAN taxonomy change⟧).
- **Secondary — the G4-table reason**, unchanged, for comparability.
- Labels from the VALIDATION_PLAN taxonomy (line 117), no new names: `PLANNER_FAILURE` (plan or compile failure;
  outside N, listed), `CPU_TIMEOUT` (per-solve wall cap, if the watchdog of ⟦PH-16⟧ is adopted), `OTHER` (harness),
  `STATE_ESTIMATION_ERROR` only after G5.

### 5.4 Verdict (as G4 draft §5.6, adapted)

- **INVALID** (`FACT`, code `g6_integrity.py`, README §19.1): any G4 §5.6 cause (missing manifest, unparsable record,
  ledger mismatch, foreign / temporary files, inconsistent STARTS chain, frozen path differing from the manifest
  commit or dirty, trial list / config / skipped draws differing from the registered list, artifact SHA-256 mismatch
  incl. every compiled plan and plan spec, record metadata or tour fields not those of its manifest trial), the D49
  code differing from the manifest, a broken skipped-draw rule (§3.3), a broken BEGUN log, any H3 violation (incl. a
  cube-state discontinuity, decision G-28), any `PATHS_DISAGREE` (G-26), or (`PROPOSAL`, no code yet: review R10) a
  failed reproducibility re-run (§7.6). The integrity checks run twice; a disagreement is RERUN_REQUIRED. An INVALID
  run reports no rate.
- **INCOMPLETE:** a manifest trial without a record while the run can still resume. A trial begun (BEGUN.txt) without
  a record counts as a failed solve in N at once; once the run has ended (last start used, or a stated compute-cap /
  abandonment stop) never-started trials count too (decision G-27, strict defaults in `g6_verdict.py`).
- **REPORTED** (H2 has no threshold in v1): k/N per stage with intervals; H1 met or not per stage; H5, H6, H7.
- There is no PASS/NOT PASSED on a rate in v1 (⟦PH-14⟧). The G6 gate's checklist pass is the user's sign-off decision
  on the reported result against VALIDATION_PLAN line 102.

## 6. Sample size, statistics and compute

### 6.1 Statistics (`FACT`, code `rubiknetic.g6.stats`; outline lines 140-150)

- Two-sided exact Clopper-Pearson 95 % intervals (`stats.py:21`), one-sided 95 % bounds (`stats.py:30`, `:36`),
  checked against pure-Python bisection and G4 `criteria.cp_upper` (`criteria.py:1753`) in `test_d49_stats.py`.
- Reported always as k/N with both. One-sided lower bounds for all-clean blocks (`INFERENCE`, exact): 1/1 → 5.0 %;
  5/5 → 54.9 %; 14/14 → 80.7 %; 59/59 → 95.0 % (outline lines 142-145).
- **No success threshold in v1** unless the user decides one (⟦PH-14⟧). No hypothesis test, no multiple-comparison
  correction is needed because no rate claim is made; stage S and stage R are reported separately, never pooled.

### 6.2 Sample size (⟦PH-6⟧)

N_S and N_R are set from the compute cap actually approved, not from a target: `INFERENCE` (outline lines 162-164,
D48 §1.5): 30 stage-R solves ≈ 8.0 / 11.8 machine-days at c = 1 (quiet / busy); 100 ≈ 27 / 39. Proposed shape
(`PROPOSAL`): N_S = ⟦PH-6: 10-20⟧, N_R = ⟦PH-6: 30, "100" stays a target (VALIDATION_PLAN line 100)⟧.

### 6.3 Compute caps and memory gate (⟦PH-7⟧, ⟦PH-8⟧, ⟦PH-9⟧, ⟦PH-16⟧)

| Item | Value | Source / label |
|---|---|---|
| Compile per plan, one core | stage S 18-29 CPU-min; stage R 40-53 CPU-min at 98 ops | README line 454 (`INFERENCE`); D48 line 81 |
| S1 compile cap | ⟦PH-7: ≤ 9 CPU-h proposed⟧ | outline line 171; brief G-11 |
| S3 cap | ⟦PH-7: ≤ 60 machine-h proposed⟧ | outline line 172 |
| Registered block cap `compute_cap_h` | ⟦PH-7: from N and c after S3; for N_R = 30 at c = 1 about 200-280 h + 20-26 CPU-h compile⟧ | outline lines 172-173 |
| Cap semantics | the runner stops itself before a trial whose busy-host estimate would cross the cap (STOP-AND-REPORT, exit 4); a refused start uses no start | `FACT`, code `g6_exec.py:24-26`; `PROPOSAL` (outline Q-17) |
| Per-solve wall cap `per_solve_wall_cap_h` | ⟦PH-16: value; flag-only proposed for S2-S3; watchdog decided before the block⟧ | outline Q-18 |
| Parallelism c | ⟦PH-8: c = 1 until the C13 probe reports (README §12)⟧ | brief G-10 |
| Memory gate `min_free_mem_gb` | ⟦PH-9⟧; per-trial threshold = max(`min_free_mem_gb`, D48 peak-RSS estimate + in-flight growth + 2.0 GB floor) | `FACT`, code `g6_exec.py:26-27`, `g6_runner.py:61` (`MEM_FLOOR_GB = 2.0`, P-193 floor) |
| Peak RSS per tour | stage S 754-1,034 MiB = 0.74-1.01 GiB (`INFERENCE`, README line 457); stage R ≈ 1.0-1.5 GB, planning value 1.3 GB | D48 line 79 |

## 7. Run integrity (`PROPOSAL`; as G4 draft §7 unless stated)

### 7.1 Runner and records

`g6_exec.py` (README §11.1): G4 file primitives and resume helpers called unchanged (`write_trial_files`,
`plan_resume` / `apply_resume`, `foreign_files`, ledger and STARTS-chain checks, `wait_for_memory`, `stop_workers`);
MANIFEST with gate G6, the code hashes of §2.1, the seed-guard record and per-trial estimates; record = executor
record + runner metadata + `g6` block (`d49-g6-record-block-v1`: draw rule, trial seed, X in both models, solution,
recolouring, solver summary, plan spec / plan SHA-256s, seed guard, retry budget, estimate, wall-cap flag).

### 7.2 Void starts

As G4 (P-183 D5, G4 draft lines 410-413): a start failing the pre-t0 checks fails the trial; not replaced
(`void_policy: "fail"`).

### 7.3 Interruptions and resume

As G4 draft §7.3 (lines 415-436): trial granularity, no in-tour checkpoint (brief G-16 a; `C9_CHECKPOINT_DESIGN.md`);
a tour lost to an interruption leaves no record and is re-run from t0 at the next start, disclosed by the STARTS line
and `start_k` and by its `BEGUN.txt` lines (one per attempt handed to a worker); at most `MAX_STARTS` = 6 starts
(`g6_exec.MAX_STARTS` = G4 `run.py:202`). A begun trial that never leaves a record is a failed solve in k/N (reason
`OTHER`, sub-label `no_record`); once the run has ended, never-started trials count too (decision G-27; strict
defaults in `g6_verdict.py`, review R2 fixed). `FACT` (`test_d49_exec.py`): kill-after-link, MemoryError and load-error resumes reproduce the
G4 runner's behaviour on the fake executor. Interruptions per 10 solves are reported; ≥ 1 per 10 reopens C9
(brief G-16).

### 7.4 Integrity checks in the verdict

As G4 §7.4: read-only, deterministic, re-runnable (`g6_integrity.check_reproduced`: twice, RERUN_REQUIRED on
disagreement); every verdict run kept in exclusive-create mode with `g6_exec.py verdict --out DIR --trials FILE
--keep` (G4 `keep_verdict_run`; README §19.1, §19.5).

### 7.5 Independent analysis

The verdict imports nothing from the executor; its integrity step (`g6_integrity.py`) imports neither the executor
nor the G6 / G4 runner and reuses G4 `integrity.py` read-only (review R8, fixed); it reuses G4 `criteria.py`
(independently written, G4 draft §7.5) read-only through `d49_readonly.py` (no bytecode written next to a frozen file)
and adds G6 checks recomputed from raw record values: scramble from the draw rule, solution identity in both models, recolouring by three paths. `FACT`: on
D10 fixtures pass/fail equals G4 `evaluate_record` (`test_d49_verdict.py`). ⟦PH-22: whether an independently written
second G6 verdict is required, as G4's `criteria.py` was for `analyze_faults.py`⟧.

### 7.6 Reproducible state traces

`PROPOSAL` (as G4 §7.6): after the block, re-run ⟦PH-26: 2 pre-listed trials, one per stage⟧ at the frozen commit in
a separate folder and require the trace and signal arrays to be bitwise equal; a mismatch makes the run INVALID. For
one stage-S and one stage-R trial this costs ≈ 3.0-5.1 h + 6.4-9.4 h (`INFERENCE`, §3.1).

### 7.7 No hidden reset (evidence)

Edit and model audits per record (G4 §5.1); magnet step counting; `hidden_reset` (one H0, monotonic times, magnet
counters; `g6_verdict.py:171`), which `FACT` (README line 93-94) cannot detect a reset that rewinds and replays
bit-identically — §7.6's re-run and the G4 controller-blindness / `indep_check.py` evidence at the frozen code cover
that gap only partially (stated as a limitation).

### 7.8 Storage (⟦PH-15⟧; `STORAGE_POLICY_PROPOSAL.md`; brief G-18 a)

Record JSONs, MANIFEST / STARTS / LEDGER and one `ARRAY_LEDGER.json` per run directory in git; `*.npz` arrays in a
write-once archive outside git, SHA-256 in the ledger (`python -m rubiknetic.g6.ledger build / verify /
check-records`), for blocks above 10 solves. Size (`INFERENCE`, D48 line 80): ≈ 90 MB per stage-R record, 2.7 GB for 30.
Archive location, off-machine copy, LFS and retention: ⟦PH-15⟧. `verify` runs before any audit or RCA.

### 7.9 Deviations policy (`PROPOSAL`)

- Any change after the freeze to a pinned file, a threshold, the trial list, the wording of §3.5, a cap or N is a
  deviation: it needs a new revision, review, freeze and a fresh run in an empty folder (as G4 §7.3 "a code fix
  needs a new revision"), except the items below.
- Allowed without a new revision, but recorded in the run report with time and reason: a pause and resume within
  `MAX_STARTS`; an operator stop for an external cause (machine, power), counted as an interruption; a compute-cap
  stop (§6.3), reported as INCOMPLETE with the trials done.
- A deviation found after the run (e.g. a mis-specified criterion) is reported beside the pre-registered result,
  never instead of it; negative results are preserved (CLAUDE.md "preserve negative results").

## 8. Monitor thresholds in force

All per-turn, per-handoff and online-rule thresholds are the G4 values in force at G4 sign-off (G4 draft §8),
unchanged for G6, except the retry budget (§2.2 C7, ⟦PH-10⟧). `FACT`: `g6_exec.py` checks `config.retry_max_tour`
against the frozen `RETRY_MAX_TOUR = 3` and the executor's own value before each tour (README §11.2).
⟦FREEZE: table of values copied from the signed-off G4 pre-registration⟧.

## 9. Decisions

### 9.1 Decided

None for G6. `FACT`: DECISION_LOG has no G6 decision (gate table line 292). Inherited G4 decisions (P-183..P-200)
apply to the executor as signed off.

### 9.2 Placeholders needing the user's decision (each maps to the brief)

The brief's G-n ids are the single decision list (map: brief §6; review-added G-25..G-28 have no placeholder yet; the code behaviour under each is stated in the brief).

| PH | Decision | Brief | Proposal |
|---|---|---|---|
| PH-1 | stages and L_s; is 10 moves "nontrivial" | G-2 | S (L_s = 10) then R |
| PH-2 | solver and solution choice | G-3 | in-house two-phase; first solution meeting the target |
| PH-3 | solver settings; accept a verified 21 in stage R | G-4 | as `policy_for_stage`; accept 21 |
| PH-4 | seed block and draw offset | G-7 | 52000-52999, +700000 + 1000 r |
| PH-5 | seeds for runs before the block can run | G-7 §3.2 | (iii), else (ii) |
| PH-6 | N_S, N_R and their sub-ranges | G-5, G-11 | from the cap after S3 |
| PH-7 | compute caps (S1, S3, block) | G-11 | 9 CPU-h; 60 machine-h; from N |
| PH-8 | parallelism | G-10 | c = 1 until C13 |
| PH-9 | `min_free_mem_gb` | G-11 | after the multi-solve pilot measures peak RSS |
| PH-10 | retry budget route (C7) | G-9 | ≈ 1 per handoff; route by user |
| PH-11 | seed-guard route (C6) | G-9 | `runner_seeds` at sign-off |
| PH-12 | failure-reason rule; `carry_drop` vs `CUBE_DROPPED` | G-6 | primary first-failed-op; `carry_drop` |
| PH-13 | compile-failure fallback and stop rule | G-8 | r + 1; 5 % |
| PH-14 | pass shape; any rate threshold | G-5 | none in v1 |
| PH-15 | storage archive, off-machine copy, LFS, retention | G-18 | outside git + ledger; keep all |
| PH-16 | per-solve wall cap value and watchdog | G-11 | flag-only for S2-S3 |
| PH-17 | registered runs before G5 (simulator-truth, "G6 preparation") | G-14 | preparation runs yes; registered block after G5 or explicit decision |
| PH-18 | gate R on S / multi-solve pilot | G-15 | yes |
| PH-19 | recolouring and its wording | G-1 | a, `REPORT_WORDING` verbatim |
| PH-20 | edge set | G-19 | round-2 set unchanged |
| PH-21 | — (reserved for the freeze: hashes, commit) | — | ⟦FREEZE⟧ |
| PH-22 | second independent G6 verdict | G-22 | not required; G4 `criteria.py` is reused |
| PH-23 | RL placement | G-21 | out of G6 v1 |
| PH-24 | max replacement index r | G-8 | r ≤ 5 |
| PH-25 | `MAX_STARTS` | G-23 | 6, as G4 |
| PH-26 | reproducibility re-run subset | G-24 | 2 trials, one per stage |

## 10. To be finished before a freeze

1. G4 signed off; PR2 report written; C6/C7 route applied (§2.2).
2. S1 compile run (README §16; launcher prepared, never run). Outline line 355's RCA rule ("≥ 4/5 stage-R plans
   compile") is stated for stage-R plans; the prepared S1 compiles 10 stage-S specs, for which no pass line is set yet.
3. S2 partial solve and S3a/S3b first solves (outline §9), each reported; the multi-solve pilot (block P).
4. C13 throughput probe if c > 1 is wanted (README §12).
5. `g6_exec.py`'s real adapter (`SeqTourG6Executor`) run for the first time; record sizes and peak RSS at length
   measured; `REAL_EXECUTION_ENABLED` / `G6_FROZEN` flipped only in the freeze commit.
6. Registered plans compiled and hashed; `seed_audit.py check` re-run on the block; registry snapshot committed.
7. All placeholders decided; reviews until "ACCEPTABLE AS IS"; DECISION_LOG row; freeze commit with hashes (§2.1).

## 11. Gaps and contradictions found in the sources

1. **Line drift in sources** (`FACT`): the G6 draft cites `seq_tour.py:88` for `RETRY_MAX_TOUR`
   (`PHASE_6_G6_PLAN_DRAFT.md:45`); at `da155ab` it is `seq_tour.py:121`. The freeze must cite lines at the frozen
   commit.
2. **"Short scrambles solve in ≤ L_s moves" holds only with target = L_s** (`FACT`, README finding 1, lines 102-106);
   D48 line 258 assumed it at target 20.
3. **The G4 failure table maps stops to `OTHER`** (README finding 3) — addressed by §5.3, not by a frozen edit.
4. **Used-draw list of the G6 draft was incomplete** (README finding 4) — replaced by the registry (§3.4).
5. **`hidden_reset` cannot see a bit-identical rewind** (README line 93) — limitation (§12).
6. **The S1 launcher's R2 checks only that the named row exists and mentions G6**, not that it approves exactly S1
   (README §16.3).
7. **Review of this draft (sixth session):** `REVIEW_DRAFT_v0.md` lists the places where this text promised a check
   the code did not make (run-level INVALID, denominator, record binding, skipped draws, ...) and the edits applied.
   Seventh session: the four High findings and R5-R9, R15, R28 are fixed in code; status per finding in review §4.

## 12. Limitations (to be stated with any G6 result)

- Colour-solved (recoloured start), not a physically scrambled assembly (§3.5 wording, verbatim).
- Simulation only; one simulator, one cube model (M7), one robot pair; G4's `ASSUMPTION`s (§0 item 7).
- Simulator-truth t0 input unless G5 is reported (⟦PH-17⟧).
- Shared machine; wall times are host-dependent.
- Per-op numbers rest on an independence assumption and carry no claim.
- Solutions with a timed-out solver attempt are not bit-reproducible; the recorded solution is authoritative.
- No in-tour checkpoint: interruptions restart a solve from t0 (disclosed).
- Short-scramble results (stage S) are never reported as random-cube results.
- k/N is conditional on plannable and compilable draws: draws skipped under §3.3 are outside N (listed; review R29).
