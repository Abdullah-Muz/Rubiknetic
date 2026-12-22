# Roadmap decision brief, 2026-12-10: every open user decision from G4 freeze to v1, in one place

> **Status note (2026-12-22, docs-status-sync):** many items here were decided later (P-186 onward; G4 path P-207 to P-212; G7 artifacts and paper venue P-213; G6 draft decisions P-215). Kept as written; check `docs/DECISION_LOG.md` before acting on any item.

**Status: `PROPOSAL`, not in force, not a decision.** Written 2026-12-10 against `main` `df310eb`. It changes no
other file, code, seed or decision, and no simulation was run for it. Every recommendation below is a `PROPOSAL`
for the user. An item counts as decided only where a `docs/DECISION_LOG.md` entry is cited.

**Merged from:** `experiments/E9_scored_g4/FREEZE_READINESS_PROPOSAL.md` ("FRP", incl. its 2026-12-10 addendum),
`experiments/PHASE_5_G5_PLAN_DRAFT.md` §18 ("G5-Qn"), `experiments/PHASE_6_G6_PLAN_DRAFT.md` §11 ("G6-Qn"),
`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` §9.2 ("G4-Qn"). Context: `docs/VALIDATION_PLAN.md` G4-G7,
`phases/PHASE_7_EVALUATION.md`, `README.md` status, `experiments/D29_g6_solver_feasibility/README.md` ("D29"),
and DECISION_LOG P-148, P-166, P-168, P-181 to P-185.

**Labels:** `FACT` (with its source), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. Every compute figure is an `INFERENCE`
from the cited wall models, not a measured result.

**How to answer:** use the answer sheet in §4, for example "1 a, 2 a, 3 a, 4 a, 5 yes ...". If you reply "tier N:
all as recommended", I take every recommendation in that tier as approved. Tier 1 is needed first.

---

## 1. Critical path to v1 (one page)

**Status since FRP was written (`FACT`, git log):**
- `p185-seqtour` merged (`de6b231`).
- P-184 `indep_check` PASS (`ec99c3d`).
- `analyze_faults` S5 expects UNKNOWN for "A2/I1 failed (A separated)" (`90abc34`).
- D10 trial list committed: 6 tours, provisional config (`734e6ad`).
- `run.py` memory messages fixed (`ff1a267`).
- The P-185 (1) post-merge verification chain is running. Its results are not yet committed (G4 draft status note).

| # | Step | Blocked by | Rough compute (`INFERENCE`; source) |
|---|---|---|---|
| 0 | P-185 (1) post-merge checks: bitwise regression 29899 / 28129, static tests, `indep_check` | Running now | About 70 min regression plus about 1 h `indep_check` (FRP §5, 10.3b) |
| 1 | **D10 pilot**: 6 six-move tours through `run.py` smoke mode. It also serves as the kill-and-resume smoke run and the peak-RSS measurement (P-183 D10, P-185 (1)) | Step 0 PASS; **Tier 1 answers (#1-6)**; per-tour memory wait coded, if #3 a; free memory | **About 16.6 h serial** (FRP 10.7; D28 wall model 375 s per handoff or reorient, 470 s per turn) |
| 2 | **G4 freeze**: criteria code, verdict driver (FRP N1), rerun mode (N2), coverage test, scored compile, revision 3, review rounds, approval | Step 1 analysis (peak RSS, D8, no NOT_CHECKABLE); **Tier 2 answers (#7-18)** | Compile of 30 draws about 2.3 h on 3 workers (FRP 10.4). Reviews: G2 needed 7 rounds (P-141) |
| 3 | **Scored G4**: 20 clean tours (P-183 D2) + 10 fault tours (#11) + 2 re-runs | Freeze commit | Clean about 58 h (G4 draft §6), faults about 14 h (FRP Q6), re-runs about 6 h: **about 78 h, about 3.3 days serial**, plus up to about 3 h per resume (6-start cap) |
| 4 | **G5**: S0-S2 offline renders; S3 re-simulation of 28128/28129; S4-S7 development; then pre-registration and scored run | G4 sign-off for anything scored (Phase 5 prerequisite); **Tier 3 answers (#19-36)** | S3 about 5-6 h. S4-S7 not estimated (render cost unmeasured, G5 §14). Scale example only (`ASSUMPTION`): 30 closed-loop tours about 65-90 h, plus a cheap offline battery |
| 5 | **G6**: S1 compile 5-10 solve plans; S2 partial solve; S3 first full solve on simulator-truth input ("G6 preparation"); S4 camera-in-the-loop solve; S5 scored block | S3: G4 scored done (machine time); S4/S5: **G5 PASS**; **Tier 4 answers (#37-44)** | S1 about 1 h per plan on 11 workers (about 3-4 h on 3, `INFERENCE` linear). S2 2-3 h. S3 and S4 10-12 h each. **S5: about 10 h per solve, so N = 100 is about 1,000-1,150 h, about 6-7 weeks serial** (G6 §6-§7; D29: 50-58 handoffs per solve, 9.9-11.5 h modelled) |
| 6 | **G7**: clean-environment reproduction, ablations, licences, report | G6; **Tier 5 (#45-46)** | Depends on the ablation scale (#45). At full-solve scale, each ablation arm costs about N × 10 h |

**The G6 serial-runtime problem (`INFERENCE`).**
- One solve is one 9-12 h tour with about 90 operations (D29; G6 §6).
- Scored runs go one at a time (P-183 D11 precedent) on a shared machine (P-185 (3)), with 6 starts per run.
- The scored block alone is therefore the dominant cost of v1:

| G6 scored block | Serial run time | 0-failure 95 % upper bound (G6 §7) |
|---|---|---|
| N = 10 | about 4-5 days | 25.9 % |
| N = 20 | about 8-10 days | 13.9 % |
| N = 30 | about 13-14 days | 9.5 % |
| N = 100 | about 6-7 weeks | not given there |

- Levers:
  - two tours in parallel, if the D10 peak RSS allows (#15). This halves the time.
  - shorter solutions: target 20 instead of the first solution saves about 1.5 h per solve (D29).
  - more validated edges: about −2.7 h per solve, but 90 edges have never been run (G6 §6).
  - faster handoffs: about 74 % of modelled time is handoffs and reorients. Both of the last two levers need
    G4-type re-validation (#44).
- Reliability compounds as well. If operations failed independently (`ASSUMPTION`), 80 % solve success over about
  100 operations would need a per-operation failure rate ≲ 0.22 % (G6 §4). A 0.5 % false-alarm rate per camera check
  would give about 39 % of solves at least one false alarm (G6 §4).

**Rough machine time to v1 (`INFERENCE`/`ASSUMPTION`).** This counts serial MuJoCo time only. It excludes
development reruns, review time and idle time.

| G6 scored block | D10 + G4 | G5 (`ASSUMPTION`) | G6 preparation | G6 scored | Total |
|---|---|---|---|---|---|
| N = 20 | about 95 h | about 100-150 h | about 30 h | about 230 h | **about 3 weeks** |
| N = 100 | about 95 h | about 100-150 h | about 30 h | about 1,000-1,150 h | **about 7-8.5 weeks** |

## 2. All open decisions, deduplicated and merged

Columns: **#** answer-sheet number; **ID** source ID(s); **Rec.** recommendation (`PROPOSAL`) with its one-line
evidence basis; **Unblocks** what the answer releases. "Merged" means that one answer settles several source items.

### Tier 1: needed before the D10 pilot

| # | ID | Question | Options | Rec. (evidence) | Unblocks |
|---|---|---|---|---|---|
| 1 | FRP 10.7 (P-183 D10: 4-6) | D10 pilot size? | a) 6 tours; b) 4 tours (saves about 5-6 h) | **a**: the committed trial list already has 6 (`734e6ad`). It gives more peak-RSS and D8 samples | Pilot launch |
| 2 | G4-Q3 / FRP Q3 (formula) | Rule that turns the pilot's peak RSS P into the scored `min_free_mem_gb` (registered before the pilot) | a) max(2.0, ⌈1.5 P⌉ rounded up to 0.5 GB); b) 1.5 P with no floor (draft's version); c) a fixed 4.0 GB | **a**: the other project's use moved about 5.8 GB in 2 min (FRP §0). The floor gives headroom for growth that no start-time check can see. The pilot runs at a provisional 2.0 (`734e6ad`) | Pilot launch; freeze value |
| 3 | G4-Q3 / FRP Q3, N6 (timing) | Low memory before a tour: wait or interrupt? | a) wait, polling every 60 s and logging, up to 6 h, then interrupt. Coded before the pilot, so the pilot smoke-tests the final runner; b) interrupt at once (draft's version). Each interruption uses 1 of the 6 starts; c) check at start only (no code change) | **a**: an interruption costs a start (`run.py` MAX_STARTS = 6). There are 3 ENOMEM events and 2 reaper stops on record (FRP §4) | Runner code before the pilot |
| 4 | P-183 D8 / FRP §3, N3 | Judge the per-handoff pose change (≤ 1 mm / 2°)? And what follows a D10 outcome? | a) judge it in clean tours and in TF1's non-faulted handoffs. A D10 NOT_CHECKABLE means a mechanical fix and a rerun; a D10 FAIL goes back to you; b) report only (P-183 D8 fallback) | **a**: the worst recorded translation is 0.315 mm against 1 mm. The rotation field is merged (`ecdc647`, `de6b231`) and the computation exists (`handoff_pose.py`) | Pilot analysis rule; criteria code |
| 5 | FRP §4 `PROPOSAL` (procedure) | Launch the pilot and the scored run in the foreground of the user's own WSL terminal (not `setsid nohup`, which killed turn_dev3 and the D28 3c tours; not a Claude Code background shell)? | yes / no | **yes**: Claude Code's memory reaper stopped G4 runs at least twice (D28 README 195-197, 232-234; `49c989a`) | Pilot launch |
| 6 | Conflict C7 (P-168 "keep state to re-render" vs G5 §17.2) | Add a full-state dump to the G4 records before the code is frozen by the pilot? | a) no: G5 S3 re-simulates deterministically with a dump hook whose non-intrusiveness is checked; b) yes: add an audit-only state field now. That is a code change, so step 0 must be rerun first | **a**: the bitwise regressions show the replays are deterministic (`874558e`, 0 diffs). Adding a field now delays D10 | D10 code is final |

### Tier 2: needed before the G4 freeze

| # | ID | Question | Options | Rec. (evidence) | Unblocks |
|---|---|---|---|---|---|
| 7 | G4-Q1 | Drop §5.6's "stored pass differs" clause? | a) remove it; a record that carries a `pass` key is INVALID; b) the runner stores a pass (a second verdict path) | **a**: nothing produces a `pass` field (FRP Q1) | Criteria code |
| 8 | G4-Q2 / FRP Q2 | Failure reasons | a) the runner maps harness exceptions and void starts to `OTHER`. The verdict assigns a reason from the first failing criterion by a fixed table (FRP Q2), report only; b) harness exception → `SIM_NUMERICAL_ERROR`; c) no taxonomy reason (G2 precedent) | **a**: a static map cannot tell a numerical error from a code bug | Verdict code, revision 3 |
| 9 | G4-Q4 | Judge the pre-fault turns in fault tours? | a) judged; a failure there fails the trial; b) report only | **a**: there are 19 committed fault records, with 0 pre-fault-turn failures apart from the field P-185 later added (FRP §0) | Criteria constant |
| 10 | G4-Q5 / FRP §9.1-2 | TF5 branch (ii) "A2/I1 failed (A separated)" | a) accept it in S1, and judge the 0.2 s latency against whichever rule stopped the tour; b) accept it, with latency reported only | **a**: P-184 (2) makes branch (ii) a correct decision. S5 is already done (`90abc34`); S1 and `tf5_latency` remain | Criteria and analyze_faults code |
| 11 | G4-Q6 | Fault tours per fault | a) n = 2, one per hold (10 tours, about 14 h); b) n = 3 (+7 h); c) n = 4 (+14 h) | **a**: no measured margin is close (TF5 worst +0.04 s against +0.2 s) | Scored list |
| 12 | G4-Q7 | Seed sub-blocks inside 33000-33999 (P-183 D3) | a) clean 33000-33019, even seeds c1 and odd seeds straddle. Faults 33500-33509 in the order TF1 c1, TF1 straddle, … TF5 straddle. The §7.6 re-run is 33000 and 33001; b) parity swapped; c) re-run trials drawn by a rule | **a**: as the draft. Only the draft, the criteria and P-183 mention 33xxx (FRP Q7 preview) | Scored list |
| 13 | FRP N5 | A fault draw with no eligible operation of its kind | a) treat it as a §3.3 skip: take r + 1, list it, count it toward D6's 5 %; b) other | **a**: all six D10 plans have eligible operations, so the rule is only a backstop | Scored list |
| 14 | FRP 10.5 | Do the merge-commit regression and `indep_check` stand for the frozen code if the controller paths have zero diff? (The selfcheck still runs at the freeze.) | a) yes; b) rerun both at the freeze (about +2 h) | **a**: a recorded `git diff` gives the same guarantee | Freeze checklist |
| 15 | P-183 D11 (follow-up) | Scored-run concurrency once the D10 peak RSS is known | a) 1 at a time; b) 2, if 2 × P plus the threshold fits | **a** for G4 (78 h fits, and the machine is shared). Look at b) again for G6, where it would halve weeks | Freeze config; G6 budget |
| 16 | FRP addendum | Meaning of "all tests, 0 skipped" at the freeze | a) one pytest process per frozen G1/G2 test file, plus one process for the rest; b) a single process (fails today because of test-order effects) | **a**: both files pass on their own. The failure is a known module-cache interaction in frozen G1 files that should not be edited | Freeze checklist |
| 17 | G4 draft §11.10 / conflict C10 | Phase-4 tasks 1 (solver integration) and 7 (naive vs manipulation-aware planning) | a) state that they are outside G4 and move them to G6 (#37, #38); b) add a planner comparison to G4 | **a**: G6 §8.1 options A vs B are task 7 | Revision 3 §12 |
| 18 | Conflict C6 (P-168 R-5 does not cover the scored run) | Compute cap for D10 plus scored G4 | a) about 5 machine-days including resumes; b) no cap | **a**: about 95 h modelled (§1). The cap is a stop-and-report trigger, not a target | Scored run |

### Tier 3: needed before G5 work starts

| # | ID | Question | Options | Rec. (evidence) | Unblocks |
|---|---|---|---|---|---|
| 19 | **Merged:** P-168 R-3, G5-Q6 (RL part), G6 §12.2 / phase-6 task 2, P-148 (a), G7 checklist and phase-7 task 2; conflict C1 | Where does RL go now that G3 is closed neutral (P-166)? | a) keep R-3's measurement rule running through G4-scored, G5 and G6 development. G5 and G6 stay classical, and an RL comparison happens only where a skill qualifies (classical failure ≥ 10 %). The final ruling on MS §14 (c) and D-07 comes as a formal change request at the G6 pre-registration; b) RL for G5 tier-3 physical layer re-alignment: a new skill, R-5's about 5 compute days, SB3 install; c) a G6 RL-assisted arm on the same scrambles whatever the qualification result: this roughly doubles G6 compute; d) declare RL neutral for v1 now and request an amendment to MS §14 (c) | **a**: there is no qualifying skill so far (B1c 0/58, P-164; handoffs 0 mechanical failures in 55, README). Under R-3 the ruling is due when the classical G4 pilots end, i.e. after D10 (`INFERENCE`). A forced RL arm at G6 scale is unaffordable (§1). Note: b), c) or d) touches the locked D-07 and needs explicit approval | Scope of G5 and G6 plans, and of G7 ablations |
| 20 | G5-Q1 | Authorise G5 preparation, and when | a) S0-S2 (render cost and determinism, calibration, lighting sweeps on saved states) now, one process, only when no tour is running; S3+ after the G4 scored run; b) wait for G4 sign-off; c) S0-S7 in parallel now | **a**: S0-S2 are offline renders with a small footprint. S3+ re-simulates tours, which competes with G4 for memory (P-185 (3)) | G5 S0-S2 |
| 21 | G5-Q5 / conflict C4 | May camera images become a runtime decision input (amending P-181 R1 for G5 and later)? | a) yes, for G5+ executors only: "robot signals and camera images; never simulator truth". The G4 frozen code and verdict stay unchanged; b) no | **a**: D-10 requires camera-based final autonomy. G5 §8's static test, poison test and positive control enforce the boundary | G5 architecture |
| 22 | G5-Q4 | Which planning decision tests "no simulator truth to the planner"? | a) Option A: camera-gated G4 tours (continue or stop only); b) Option B: short camera-driven solves of a hidden near-solved state, using `solver.py` | **b**: with Option A the camera never shapes a plan, so G5 item 4 would be close to trivial. B prepares G6 at about one G4 tour per trial (with #23 a) | G5 S7 design |
| 23 | **Merged:** G5-Q8 = G6-Q4; conflict C9 | How is a scrambled start put on the cube? | a) visual re-colouring of a physically solved cube (D27 method), disclosed as "colours solved"; b) a physically scrambled assembly at setup (feasibility with M7 unknown: check offline first); c) the robot executes the scramble (about 20 h per G6 trial) | **a**, with b) checked offline as a possible upgrade. D27 verified that the re-colouring is carried correctly by a physical U move (30/30). c) doubles G6's dominant cost | G5 Option B, G6 S3 |
| 24 | G5-Q6 (tiers) | Recovery scope | a) tier 1 (detect, REOBSERVE, SAFE_STOP) + tier 2 (RETRY / REPLAN from a confident camera state through `solver.py`); tier 3 out; b) tier 1 only; c) tiers 1-3 | **a**: G6 task 4 needs "replan from observed state" (conflict C3). Tier 3 is a new skill (#19 b) | G5 S7, G6 §8.2 |
| 25 | G6-Q3 / conflict C2 | Is `solver.py` also G5's bounded search and the REPLAN engine? | yes / no | **yes**: one module verified by two cube models (72 tests; D29 100/100). It avoids a second search code path | G5 Option B, REPLAN |
| 26 | G5-Q7 / conflict C8 | Sensors and tools | a) RGB only. The numpy/scipy reader stays; OpenCV only if S1's PnP needs it (pinned then); MS §9.2's "OpenCV baseline" is recorded as meaning "classical CV baseline"; b) OpenCV required as the baseline; c) depth allowed | **a**: D27's numpy/scipy reader had 0 confident-wrong states on held-out data. Depth is optional in MS §9.2 | G5 S1 dependencies |
| 27 | G5-Q15 | Camera definition | a) free cameras plus a versioned calibration file; the G4-frozen scene model is untouched; b) MJCF `<camera>` elements (model change, needs a physics-invariance check) | **a**: no model-hash change under the frozen G4 paths | G5 S0 |
| 28 | G5-Q2 | Reading of "image reproduction" | a) both geometric reprojection and render reproducibility; b) one of them | **a**: both are cheap in S0/S1. If renders are not reproducible, scoring uses stored images | G5 S0/S1 |
| 29 | G5-Q3 | Camera set | a) D27's 3 cameras plus views across regrasps, with a 4th camera decided after S3; b) a 4th camera now | **a**: 9/24 held-out states could not be identified at one instant (D27). S3 measures what regrasps recover | G5 S3 |
| 30 | G5-Q9 | Clean-tour rule for camera actions | a) a camera-triggered REOBSERVE is allowed and reported; a camera-triggered SAFE_STOP fails a clean tour; b) any camera action fails it | **a**: mirrors P-183 D4 | G5 pre-registration |
| 31 | G5-Q10 | Pass reading | a) zero confident-wrong states, a registered maximum abstention, and zero missed injected faults; b) other | **a**: abstention is safe but must be capped and reported | G5 pre-registration |
| 32 | G5-Q11 | Location of the facelet validator | a) keep `src/rubiknetic/cube_solve/facelets.py` (exists, `02d101b`, provisional), shared with G6; b) an experiment folder | **a**: written apart from D27 and cross-checked against the geometric model | G5 §7.2 |
| 33 | G5-Q12 | Evaluation split | a) a large offline classification battery plus a small closed-loop block, sized after the pilots; b) closed-loop only | **a**: offline re-renders are cheap; tours cost hours each | G5 pre-registration |
| 34 | G5-Q14 | Who sets the visual variation ranges | a) drafted from S2 and approved by you before any held-out render; b) fixed now | **a**: D27's rule (freeze before held-out data) | G5 S2 onward |
| 35 | **Merged:** G5-Q13, G6-Q7, G4 §11.8; conflict C5 | Seed handling after G4 | a) one tracked seed registry that includes the offline symbolic draws: 178000-178999, 533000-533999, 600000-602999, 699000-699004, 900000-900399. Each gate gets a draw-offset rule checked against it. G5 development reuses D27 29800-29809 and re-simulations of 28128/28129. You assign fresh blocks at each pre-registration; b) per-gate ad hoc, as now | **a**: G4's s + 500000 rule maps trial seeds 100000-102049 into D29's draws, inside G3's training range 100000-209999 (D29 seed note) | G5 S3; G5 and G6 pre-registrations |
| 36 | G5-Q16; conflict C6 | G5 compute cap | a) about 5 machine-days for unscored S0-S7 (as R-5); the scored size is capped separately after the pilots; b) no cap | **a**: S3 alone is about 5-6 h; render cost is unmeasured (S0) | G5 S3+ |

### Tier 4: needed before G6 work starts

| # | ID | Question | Options | Rec. (evidence) | Unblocks |
|---|---|---|---|---|---|
| 37 | G6-Q1 = P-148 (b); conflict C2 | Solver | a) the in-house two-phase `solver.py` as the baseline. "Vetted" is met by checking every solution with two independent cube models; an external solver is at most an optional offline cross-check, with no GPL code in the repo; b) an external vetted solver as a required cross-check; c) an external solver as the primary | **a**: 72 tests, and D29 100/100 verified in every setting. Kociemba's reference code is GPL-3.0 (G6 §5.1) | G6 S1 |
| 38 | G6-Q2 (+ phase-4 task 7, #17) | Solution choice | a) A, the shortest within a budget (target 20, 30 s), as the baseline, plus B, re-ranking alternatives by planner cost, reported against A on the same draws; b) A only; c) C, a robot-cost-aware search | **a**: target 20 models 9.94 h against 11.45 h for the first solution; the better of A and B is 9.81 h (D29). C only if B leaves a large gap | G6 S1 plans |
| 39 | G6-Q9 | First full solve (simulator-truth input, labelled "G6 preparation") before G5 passes? | a) yes, after the scored G4 run; b) wait for G5 | **a**: the largest unknown (a 90-operation tour) does not depend on G5. The label keeps it out of any G6 claim | G6 S2/S3 |
| 40 | G6-Q6; conflict C6 | G6 scored sample size and budget | a) N = 20 (about 8-10 days serial; 0-failure bound 13.9 %); b) N = 10 (about 4-5 days); c) N = 30 (about 2 weeks); d) N = 100 (about 6-7 weeks) | **a**: it matches G4's N. "100 if compute allows" stays a stated, unmet target (VALIDATION_PLAN G6 wording). Revisit if #15 b) halves the time | G6 pre-registration |
| 41 | G6-Q11 | Shape of the G6 pass | a) ≥ 1 verified full solve, plus the pre-registered N with every start counted, reported as k/N with an exact 95 % interval and a failure taxonomy, and no minimum rate; b) 0 failures in N; c) a pre-registered minimum k | **a**: the G6 pass text asks for a transparent denominator, not a rate. With about 90 operations per solve, 0/N is unlikely (G6 §4) | G6 pre-registration |
| 42 | G6-Q5 | Scramble distribution | a) a uniform random-state sampler (new, tested with both cube models); b) `random_scramble` with L = 30; c) L = 25 | **a**: with #23 a) any legal state can be shown directly. L = 30 near-uniformity is only an `ASSUMPTION` (G6 §3) | G6 draws |
| 43 | G6-Q8 | Retry and replan budgets per solve | a) set from S2/S3 data before the G6 pre-registration, starting by scaling the G4 budget with handoffs (3 × 55 / 14.6 ≈ 11 retries, `INFERENCE`); b) keep `RETRY_MAX_TOUR = 3` | **a**: 3 was sized for tours of about 14 handoffs (G6 §4) | G6 pre-registration |
| 44 | G6-Q10 (+ G6 §6 edge lever) | Speed study or edge expansion before G6? | a) no, not before G4 sign-off; reconsider only if the budget forces N < 20. Any speed or edge change needs G4-type re-validation; b) speed study now; c) validate more edges (−2.7 h per solve, 90 unrun edges) | **a**: both change the G4-validated controllers or edge set | G6 budget |

### Tier 5: later (G7)

| # | ID | Question | Options | Rec. (evidence) | Unblocks |
|---|---|---|---|---|---|
| 45 | Phase-7 task 3, G7 checklist | Scale of the ablations (camera vs simulator state, planning cost, recovery) | a) ablations at six-move or short-solve scale, with the full solve only for the headline result; b) at full-solve scale | **a**: each full-solve arm costs about N × 10 h (§1) | G7 plan |
| 46 | G7 "classical/RL ablations"; depends on #19 | RL ablation in G7 | Decided by #19's outcome | Defer until #19 is ruled | G7 plan |

**Count per tier:**

| Tier | Items | Count |
|---|---|---|
| 1, before D10 | #1-6 | 6 |
| 2, before freeze | #7-18 | 12 |
| 3, before G5 | #19-36 | 18 |
| 4, before G6 | #37-44 | 8 |
| 5, later | #45-46 | 2 |
| **Total** | | **46** |

## 3. Cross-document conflicts and recommended resolutions

| ID | Conflict (sources) | Recommended resolution (`PROPOSAL`) | # |
|---|---|---|---|
| C1 | **RL's home.** P-168 R-3 says that if no skill qualifies, RL is reported neutral and the user decides between MS (c) and G5 recovery. The G5 draft assumes no RL (§9.3) and asks in Q6. Phase-6 task 2 asks for "classical and RL-assisted controllers", and P-148 (a) for an RL variant on the same scrambles. The G7 checklist and phase-7 task 2 ask for classical/RL ablations. MS §14 (c) and D-07 require an RL component; D-09 says "learned turning arm". | Keep R-3 as the single rule across G4-G6, and drop "RL-assisted" from G6's scored arm unless a skill qualifies. Rule on MS (c) and D-07 by a formal change request, never silently | 19, 46 |
| C2 | **Solver.** MS §9.1 asks for a "vetted" solver. P-148 (b) frames the choice as "own two-phase vs cost-aware search, at G6 design start". The G5 draft rules out a solver choice (§1.2) but Option B needs an "in-house bounded search". G6 built `solver.py`. | One module (`solver.py`) for G5 Option B, REPLAN and G6. "Vetted" means independently verified by two cube models; A is the baseline and B the cost-aware comparison | 25, 37, 38 |
| C3 | **Replanning.** P-181 Q3 says "no replanning in G4", but the VALIDATION_PLAN G4 item reads "bounded retry/replan/stop", G5 tier 2 has REPLAN, and phase-6 task 4 says "replan from observed state". The compiler has only ever started from the beginning of a tour (G6 §8.2 `ASSUMPTION`). | G4 stays without replanning (retry or stop meets "retry/replan/stop"; disclose this). Replanning first enters in G5 tier 2 as a solver call, with a mid-tour compile feasibility check as a G5/G6 preparation stage | 24, 25 |
| C4 | **Camera as runtime input.** P-181 R1 says robot signals only. G5 §4 makes images a decision input, and D-10 requires camera-based final autonomy. | Amend R1 for G5+ executors only, keeping simulator truth forbidden. The G4 frozen code is unchanged | 21 |
| C5 | **Seeds and draw offsets.** G4's s + 500000 rule collides with D29 and facelet-test draws (600000+, 900000+) and with G3's training range. G4 §11.8 notes 178000-178999 inside G3's range. G5-Q13 and G6-Q7 are each open on their own. | One tracked registry including offline symbolic draws. Each gate's offset rule is checked against it; blocks are assigned at each pre-registration | 35 |
| C6 | **Compute budgets.** R-5 caps G4 pilots and RCA (about 5 days) but not the scored run. G5-Q16 and G6-Q6 are open. G6's "target 100" is about 6 weeks serial on a shared machine (P-185 (3)) with one-at-a-time runs (D11) and 6 starts per run. Compiling on 11 workers may not fit next to the other project. | One cap per gate (#18, #36, #40). The G6 N comes from the budget; parallelism is reconsidered from D10's peak RSS | 15, 18, 36, 40 |
| C7 | **Re-render state.** P-168 (brief §5) asks to "keep state to re-render camera views after each handoff", but the D26/D28 records keep no full state (G5 §17.2). | Meet it by deterministic re-simulation with a verified non-intrusive dump hook (G5 S3), and record that in DECISION_LOG. Do not change the code before D10 | 6 |
| C8 | **"OpenCV baseline"** (MS §9.2) vs the numpy/scipy D27 reader. | Record it as a "classical CV baseline" clarification. Introduce OpenCV only if PnP needs it | 26 |
| C9 | **Scrambled start.** G5-Q8 and G6-Q4 ask the same question, and MS §11 defines a physical solve. | One answer for both. Re-colouring is disclosed as "colours solved", and a physical-assembly check is done offline | 23 |
| C10 | **G4 scope vs phase-4 tasks 1 and 7.** Neither is covered by G4 (G4 §11.10), but task 7 is G6's option A vs B. | Move both tasks to G6 explicitly | 17, 38 |
| C11 | **Pass shape.** G4 uses a zero-failure design (P-183 D2). G6 cannot inherit it: about 90 operations per solve, and a 100-trial target vs the budget. | G6 reports k/N with an interval and every start counted (#41). The G4 design is unchanged | 40, 41 |
| C12 | **Stale status text (no decision needed).** FRP §1/§8 still lists the merge, P-184 `indep_check` and the run.py messages as open; all are done (`de6b231`, `ec99c3d`, `ff1a267`). G5 §2 says P-185 is "not on main". G6 §12.6 says the D29 scripts are outside the repo, but they are tracked (`afdb8c6`). | Refresh in G4 revision 3 and in the next G5/G6 draft revisions (mechanical) | – |

## 4. Answer sheet

Reply with the number and a letter, or "yes"/"no". Anything you leave out stays open. **Bold** marks the
recommendation.

**Tier 1, before the D10 pilot**
1. D10 size: **a 6** / b 4
2. Memory formula: **a max(2.0, ⌈1.5 P⌉)** / b 1.5 P / c 4.0 GB fixed
3. Low memory before a tour: **a wait (coded before the pilot)** / b interrupt / c start-only check
4. D8 pose change: **a judged; NOT_CHECKABLE → fix and rerun, FAIL → back to you** / b report only
5. Launch in the foreground of your own WSL terminal (as the P-185 chain on 2026-12-10): **yes** / no
6. Full-state dump in the G4 records: **a no (re-simulate for G5)** / b add now

**Tier 2, before the G4 freeze**
7. Drop the stored-pass clause: **yes** / no
8. Failure reasons: **a OTHER plus a criterion table** / b SIM_NUMERICAL_ERROR / c none
9. Pre-fault turns judged: **yes** / no
10. TF5 branch (ii): **a accepted, latency judged** / b accepted, latency reported only
11. Fault n: **a 2** / b 3 / c 4
12. Seeds: **a as the draft (even c1; 33000/33001 re-run)** / b parity swapped / c drawn re-run
13. No eligible fault operation means a counted skip: **yes** / no
14. Zero-diff rule for the regression and indep_check: **yes** / no
15. G4 scored concurrency: **a 1** / b 2 if RSS fits
16. "0 skipped" checked one process per frozen file: **yes** / no
17. Phase-4 tasks 1 and 7 moved to G6: **yes** / no
18. G4 cap of about 5 machine-days (D10 plus scored): **yes** / no

**Tier 3, before G5 starts**
19. RL's home: **a R-3 keeps running; G5 and G6 classical; MS (c) ruled at the G6 pre-registration** / b G5 tier-3
    RL / c G6 RL arm / d neutral now, amend MS (c)
20. G5 preparation: **a S0-S2 now, S3+ after scored G4** / b wait for sign-off / c everything now
21. Camera images as a runtime input for G5+ (P-181 R1 amended forward only): **yes** / no
22. Item-4 test: a Option A / **b Option B (camera-driven short solves)**
23. Scrambled start (G5 and G6): **a re-colouring, disclosed** / b physical assembly / c robot-executed
24. Recovery: **a tiers 1+2** / b tier 1 only / c tiers 1-3
25. `solver.py` = G5 search and REPLAN engine: **yes** / no
26. Tools: **a RGB only, OpenCV only if needed, "classical CV baseline"** / b OpenCV required / c depth allowed
27. Cameras: **a free cameras plus a calibration file** / b MJCF cameras
28. Image reproduction = both readings: **yes** / no
29. Camera set: **a 3 cameras, 4th decided after S3** / b 4th now
30. Clean-tour camera rule (REOBSERVE ok, SAFE_STOP fails): **yes** / no
31. G5 pass = 0 confident-wrong + abstention cap + 0 missed faults: **yes** / no
32. Validator stays in `cube_solve/facelets.py`: **yes** / no
33. Offline battery + small closed-loop block: **yes** / no
34. Variation ranges drafted from S2, approved before held-out: **yes** / no
35. Seed registry incl. offline draws; G5 development reuse of 29800-29809 and 28128/28129: **yes** / no
36. G5 preparation cap of about 5 machine-days: **yes** / no

**Tier 4, before G6 starts**
37. Solver: **a in-house, verified by two models** / b external cross-check required / c external primary
38. Solution choice: **a A baseline + B reported** / b A only / c C
39. First full solve before G5 (labelled preparation): **yes** / no
40. G6 N: **a 20** / b 10 / c 30 / d 100
41. G6 pass shape: **a ≥ 1 solve + k/N with an interval** / b 0 failures / c minimum k
42. Scrambles: **a uniform state sampler** / b L = 30 / c L = 25
43. Retry and replan budgets set from S2/S3 (about 11 as the start): **yes** / no
44. Speed study or edge expansion: **a not now** / b speed study / c more edges

**Tier 5, later**
45. G7 ablations at short scale: **yes** / no
46. G7 RL ablation: defer until #19 is decided: **yes** / no
