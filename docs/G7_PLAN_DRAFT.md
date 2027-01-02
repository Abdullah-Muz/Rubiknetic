# G7 plan draft (reproducible release; Phase 7), 2026-12-19

> **Status note (2026-12-22, docs-status-sync):** §3's "G4 is in its round-2 pilot (PR2, running)" is out of date: PR2 failed 7/10 (P-207); P-209 raised the pre-freeze round cap to 3 and PR3 (10 fresh tours, c1 one-layer receives only, 10 of 10 to pass) is the final round (P-209 to P-212); the replays are deferred until after PR3. P-213 approved the G7 artifact plan in principle and set the paper target (IROS 2027). The paper draft (`docs/paper/`) has been moved out of this public repository (commit `28386d2`); paths under `docs/paper/` here no longer resolve on `main`. **Update 2027-01-01:** rounds 3 and 4 passed 10 of 10 (unscored; round 3 only under an exception; P-223, P-287), and G4's rules and robot program are frozen (P-312). The scored run has not been flown; G4 is not passed.

**Status:** `PROPOSAL`, groundwork only. This is not a G7 pass, not a pre-registration and not a release sign-off. It
changes no decision and no locked scope. It ran no simulation; every number below is read from a committed file
(cited) or derived from such numbers (marked `INFERENCE`). Branch `g7-repro-guide`, on top of `204adb9`.

**Labels** (as in `CLAUDE.md`): `FACT` (read from a committed file, cited), `INFERENCE` (a reading of facts),
`ASSUMPTION` (taken without evidence, stated), `PROPOSAL` (not done; needs the user's decision).

---

## 1. The gate as written (`FACT`, `docs/VALIDATION_PLAN.md` §G7)

> ### G7 — Reproducible release (Phase 7)
> - [ ] Locked dependencies and documented environment/hardware requirements.
> - [ ] Runnable demonstration and benchmark commands tested from clean environment.
> - [ ] Classical/RL ablations with equal evaluation conditions, seeds and confidence estimates.
> - [ ] GPU optional, CPU throughput limitations reported.
> - [ ] Code/CAD/robot assets and puzzle name licenses/permissions checked.
> - [ ] Technical report includes negative and uncertain outcomes; no false novelty or sim-to-real claims.
>
> **Pass:** a reader can reproduce claims without privileged information omitted from docs.

Related text (`FACT`):
- `phases/PHASE_7_EVALUATION.md`: prerequisite "G6 integrated solver evaluated and all earlier results reproducibly
  recorded"; task 2 "Evaluate classical-only, residual RL and any task-planning alternatives on matched valid scrambles
  and physics conditions"; task 3 "Run ablations for camera vs simulator state, contact feedback, curriculum,
  fingertip geometry, planning cost function and recovery where supported by compute"; exit "another developer can
  reproduce stated results on documented CPU-compatible hardware".
- Sign-off protocol (`VALIDATION_PLAN.md`): gate id, date, approver, evidence paths, pre-registered tolerances and
  trial counts, PASS/CONDITIONAL/BLOCKED, unresolved risks; a `DECISION_LOG.md` row.
- G3 row of `DECISION_LOG.md` (P-166): "CLOSED: NEUTRAL COMPARISON ... not a checklist PASS (no SAC policy trained and
  evaluated on a qualifying region)". P-168 R-1/R-3: RL moved into G4 with a qualification screen (failure rate
  >= 10 %, Wilson lower bound > 5 %, failures inside the residual's authority).

`INFERENCE`: the third checklist item cannot be met as written by existing evidence, because no RL policy has been
trained or evaluated (P-166). Section 4 and decision G7-1 deal with this.

---

## 2. What already exists, item by item

| G7 item | Existing material (`FACT` unless marked) | State | Gap |
|---|---|---|---|
| Locked dependencies, environment, hardware | `uv.lock` (29 Linux distributions), `pyproject.toml` (`requires-python ==3.12.*`); `docs/REPRODUCE.md` §0.1 and §1 (OS, Python, uv 0.13.5, RAM); CI runs `uv sync --locked` | mostly done | `uv sync --locked` never run on a clean machine (REPRODUCE §1.3 `PROPOSAL`); mesh-tool venv (trimesh 5.2.1, pycollada 0.9.3) not locked (RELEASE_READINESS §4 item 4); G1 frozen-path drift in `pyproject.toml`/`uv.lock` not yet accepted (RELEASE_READINESS D6) |
| Demonstration and benchmark commands from a clean environment | `tools/verify_g1.py`, `tools/verify_g2.py --no-artifacts` run in a tracked-files-only worktree under a MuJoCo-build guard (REPRODUCE §0.3, 2026-12-19: G1 PASS 501 records, 85.7 s, 2.03 GB; G2 PASS 128/128, 14.7 s, 120 MB); `tools/make_release_archive.py` slim archive, verifiers pass from the extracted archive (commit `204adb9`) | verdict re-check done for G1/G2 | no re-simulation path is supported (REPRODUCE §5.4: runners write into committed `results/`); no demo command (GIF/video) documented as tested; G2 artifact check needs 35 git-ignored files (RELEASE_READINESS §2.1; bundle decision D5); nothing for G4-G6 yet |
| Classical/RL ablations, equal conditions, seeds, confidence | G3 design (P-146: SAC B2 vs B0, random residual B1, PPO B3, exact McNemar per seed, Wilson intervals); G3 B0/B1c results (P-163, P-164, P-166); D31 RL-qualification ledger (P-168 R-3; `experiments/D31_rl_qualification/`); magnet, NoSlip, timestep and gap controls in the G1 records | partial; RL arm absent | section 4 |
| GPU optional, CPU throughput reported | everything runs CPU-only (`CLAUDE.md`; no CUDA dependency in `uv.lock`); throughput numbers in REPRODUCE §5.4, `experiments/D19_speed_study/`, `experiments/D48_g6_groundwork/G6_GROUNDWORK_2026-12-18.md` §1 | numbers exist, scattered | one table in the report; the parallel-throughput probe (D48 D-1) is not run |
| Licences and permissions | `docs/THIRD_PARTY_LICENSES.md` (draft 2026-12-11); `docs/RELEASE_READINESS_2026-12-18.md` §1 (14-row inventory, history audit: no CAD ever pushed); `NOTICE`; README trademark disclaimer | audit done; edits pending | `NOTICE` lacks the paper figures, GrabCAD credit and trademark line; CI comment wrong; GrabCAD terms `UNVERIFIED` (HTTP 403) (RELEASE_READINESS §4 items 1, 10) |
| Technical report with negative and uncertain outcomes | paper draft `docs/paper/` (G1/G2, the silent magnet defect section, limitations); `docs/writeup/G1_G2_DRAFT.md`; `docs/paper/NUMBER_CHECK.md`; `docs/research/PAPER_NOVELTY_SEARCH_2026-12-18.md` | G1/G2 only | G3 neutral result, G4-G6 results and their negatives not yet written; novelty wording audit (Phase 7 task 7) not done for G4+ |
| Citation, tag, archive | `docs/CITATION_DRAFT.cff` (not at the root on purpose); tag and DOI proposals (RELEASE_READINESS §4 items 5-6, D8, D9) | drafts | user decisions D8/D9; Zenodo process `UNVERIFIED` |

---

## 3. Gate timing (`INFERENCE`)

- Phase 7's prerequisite is G6. G4 is in its round-2 pilot (PR2, running 2026-12-19/20); G5 and G6 are in
  preparation. A full G7 pass is therefore at least G4 scored + G5 + G6 away.
- Most release work does not depend on G4-G6: licences, environment, the G1/G2 verdict re-checks, the slim archive,
  the citation file. It can be finished and tagged as a release milestone (for example `v0.1.0`, "G1 and G2
  verdicts") that is explicitly **not** a G7 pass.
- Each later gate should add its own verifier (`tools/verify_g4.py` etc., read-only, from committed records, as
  `verify_g1/g2`) when its scored run is committed. That keeps G7's "tested from a clean environment" item cumulative
  rather than a single end-of-project effort.

---

## 4. Proposed ablation list (`PROPOSAL`), and what existing evidence already answers

"Answered" means a committed record answers the question under stated conditions; it does not mean the record meets
G7's "equal evaluation conditions, seeds and confidence estimates" bar. The last column says which bar it meets.

| # | Ablation | Existing evidence (`FACT`, cited) | Answered? | Meets the G7 bar? |
|---|---|---|---|---|
| A1 | **Residual RL vs classical** (G3 design: SAC B2 vs B0, B1 random residual, B3 PPO) | No policy trained (P-166). B1c (classical start rule) had 0 failures in 58 valid episodes on S (exact two-sided 95 % upper bound 6.2 %; P-164), so an RL gain on S cannot be shown at affordable size; stress-region gates failed at 80 N and 57 N (P-165, P-166: B1c 3/32 reachable failures at 57 N, below the 10 % gate). D31 ledger: no skill qualifies for RL under P-168 R-3 in the committed records (P-173: handoff closed-chain phase 0/55 mechanical failures) | **answered as "no room for RL"**, not as an RL comparison | **No.** There is no RL arm. Decision G7-1 |
| A2 | **Classical controller variants: B0 (G2 start) vs B1c (start rule)** | B0's G2 failures came from the start tilt (P-163); B1c 0/58 on S (P-164); on the same 5 seeds of S, B0 fails 5/5 and B1c passes 5/5 (`experiments/G3_env/diagnostics/rca_torsion/README.md`, 0.005 m identity runs); B1c failure rate by force 40 N 0/12, 57 N 3/32, 80 N 29/49 (P-166) | **yes**, unscored | Partly: same seeds on 5 starts only; the 58-episode B1c bank has no matched B0 arm of equal size (`INFERENCE`; a matched re-analysis from the committed records may be possible, not checked here) |
| A3 | **Magnets on/off** (cube mechanism) | G1 scored records, E1-6n (no magnets): half turns 11/22, sequences 22/40, snap-back 8/20, against the M7 PASS (E7 `RESULTS.md`; `docs/paper/NUMBER_CHECK.md` rows 59-61). Two-arm: every G2 trial before the fourth review round ran without magnets and turns still succeeded (paper §"The Silent Magnet Defect"; pilot P5 56/56, P-118) | **yes** for G1 sequences; for two-arm turns only as a disclosed defect, not a planned ablation | G1: yes (pre-registered, scored, fixed seeds; the counts give Wilson intervals). Two-arm: no |
| A4 | **NoSlip on/off** | Warm-ups without NoSlip exceeded the 0.5° rest limit in 3/20 rehearsal, 1/20 fresh and 1/40 scored REST-X (0.5412°); largest rest with NoSlip 0.0035° (`G1_REPORT_M7.md` §3 item 1; NUMBER_CHECK rows 65-66). Speed: NoSlip is about 80 % of the two-arm step, 5.3× faster without it (P-133; `D19_speed_study`) | **yes** for G1 rests (paired within trial, but 10 s warm-up vs 60 s rest); no for two-arm outcomes | G1: partly (unequal durations). Two-arm: no; the G3 design chose not to pursue a NoSlip-off surrogate (P-146 design §1) |
| A5 | **Timestep and piece gap** | at 0.75 ms both tested sequences failed on penetration; at a 0.1 mm gap one sequence failed (paper §G1 results; E7 `RESULTS.md`) | yes (small n) | Partly: few trials, development conditions |
| A6 | **Rounded edges** | rounded edges fixed the turning catch (D15; paper) | yes, qualitatively | No: chosen after rehearsal results (paper "Post-hoc choices") |
| A7 | **Pad torsional friction** (contact model sensitivity) | 14 runs at 0, 0.005, 0.009 m: B1c on S 5/5 pass at every value; one marginal B0 verdict flipped (0.01° over the limit); push failures rotate 11-17 % more/less (P-166 (2), P-167; `rca_torsion/README.md`) | **yes** | Partly: same seeds and code at each value (equal conditions), but n = 14 and unscored |
| A8 | **Camera-derived vs simulator state** | none (G5 not started; G5 design `experiments/D47_g5_perception/` on branch `g5-perception-kickoff`) | no | needs G5 |
| A9 | **Contact feedback** (F/T stop, jam window on/off) | none as an ablation; the limits were tuned on the magnet-free cube (paper §defect) | no | new runs |
| A10 | **Fingertip geometry** | G2 step-2 fingertip proposal and development runs (`docs/research/G2_STEP2_GRIPPER_FINGERTIP_PROPOSAL.md`) | development only | No |
| A11 | **Planning cost / handoff count** (G4 planner) | G4 compile statistics (D48 §1.1: 118/118 six-move plans compiled on the k8 sets); no outcome comparison between planners | no | needs G4/G6 runs |
| A12 | **Recovery on/off** (A2/I1 retry, 1 per handoff, 3 per tour) | G4 records log retries (D48 §2); no on/off comparison | no | G4 scored data can report retry use; an on/off ablation needs new runs |
| A13 | **Hold c1 vs straddle** | G4 scored fault blocks run one c1 and one straddle tour each (fault_smoke_d3 README, question 2) | will be answered by G4 scored, if run | Yes if the G4 scored design holds (pre-registered, fixed seeds) |
| A14 | **CPU throughput vs concurrency** | G4 tour RTF 0.082-0.085 alone quiet, 0.055-0.058 busy, about 0.051 each at c = 2; G2 0.043 at 8 workers (D48 §1.1) | partly; the records disagree by about 3× on scaling (D48 D-1) | Reporting item, not a hypothesis test; the D48 D-1 probe would settle it |

`INFERENCE` summary: A3, A4 (G1), A5 and A7 are answered by committed evidence and can be reported with their stated
limits. A2 is answered on a small matched set. A1, the item the gate names, is answered only negatively ("no
qualifying region for RL"). A8-A12 need G5/G6-era runs; A13 comes from G4 scored if it runs.

---

## 5. Compute estimates from existing run times (`INFERENCE` unless marked)

| Unit | Measured cost (`FACT`, cited) | Used for |
|---|---|---|
| G1 full battery | 501 records in 9,789 s (2.7 h) at `--jobs 6` (REPRODUCE §5.4, P-93) | A3-A5 re-runs on new seeds |
| G2 full battery | 138 records in 11,519 s (3.2 h) at `--jobs 8`; per-process wall sum 90,760 s, i.e. about 658 s per trial (G2_REPORT §5; D48 §1.1) | A1, A2, A7, A9 at turn scale |
| G4 six-move tour | RTF 0.082-0.085 quiet, 0.055-0.058 busy (D48 §1.1); D10 s28146: 544 simulated s | A11-A13 |
| Full solve (G6) | about 1,930 simulated s, 6.4 h quiet / 9.4 h busy per solve, 1.0-1.5 GB (D48 §1.2) | G6-scale ablations |
| Verdict re-checks | verify_g1 85.7 s / 2.03 GB; verify_g2 14.7 s / 120 MB (REPRODUCE §0.3) | clean-environment test |

Derived estimates:
- **G4 tour:** 544 s / 0.084 ≈ 1.8 h quiet, 544 / 0.057 ≈ 2.7 h busy per process.
- **A1 as a G3-scale comparison** (if decision G7-1 picks (b)): a paired McNemar design on N held-out starts needs
  2N turn episodes for B0/B1c vs SAC, plus training. At 658 s per episode, N = 100 is about 37 CPU-h (about 5 h wall
  at 8 workers if memory allows, `ASSUMPTION`: G2-like scaling). P-168 R-5 caps an RL comparison at about 5 compute
  days, of which training dominates (`ASSUMPTION`: no training run exists to measure it). And on S the classical
  failure rate is about 0 (P-164), so a stress region would have to be pre-registered first, which P-166 found
  none in the listed range.
- **A9 contact-feedback ablation at G2 scale:** two arms × 40 starts × 658 s ≈ 15 CPU-h (about 2 h wall at 8 workers).
- **A12 recovery on/off at G4 scale:** two arms × 20 tours × 1.8-2.7 h ≈ 72-108 process-h, i.e. 3-4.5 machine-days at
  c = 1 (D48 D-1 decides whether c > 1 helps).
- **A8 camera vs simulator state:** depends on G5's renderer cost (not measured; G5 design §10).
- **Clean-environment test:** fresh `uv sync --locked` (minutes) + verify_g1 + verify_g2 ≈ under 1 h per machine.

---

## 6. Technical report outline (`PROPOSAL`)

1. Summary: what was shown (G1 mechanism, G2 two-arm turn, G4 handoff/tour if scored, G5/G6 as they end) and what was
   not (no physical robot, no sim-to-real, RL neutral so far).
2. System: cube mechanism (contact cubies, magnets, rounded edges, NoSlip), robot model and licences, controllers,
   planner, perception (if G5).
3. Evaluation protocol: pre-registration, frozen paths, held-out seeds, independent cube oracle, verdict tools,
   language-model reviewers disclosed (RELEASE_READINESS §4 item 2), sign-off records.
4. Results per gate: G1, G2, G3 (neutral comparison and why), G4, G5, G6; each with counts, Wilson intervals, the
   pre-registered limits and the worst margins.
5. Ablations (section 4 table): answered, partly answered, not run, with reasons and compute.
6. Negative and uncertain outcomes: silent magnet defect, post-hoc choices, PR2/D10 failures and their RCAs,
   G3 no-room-for-RL, unvalidated assumptions (pad friction, magnet table), single-host bit identity.
7. Compute and CPU throughput: per-unit costs (section 5), memory, scaling, GPU not used.
8. Reproduction: environment, verifiers, what needs the inputs bundle, what cannot be reproduced (private CAD
   measurements), archive and tag.
9. Licences and naming: third-party assets, "Rubik's Cube" trademark disclaimer.
10. Related work and claim audit (Phase 7 task 7; `PAPER_NOVELTY_SEARCH_2026-12-18.md`).

---

## 7. Open decisions (`PROPOSAL`; each needs a `DECISION_LOG.md` row when taken)

| # | Question | Options | Recommendation | Blocks |
|---|---|---|---|---|
| G7-1 | How is the "Classical/RL ablations" item met, given G3 closed neutral with no RL policy (P-166)? | a) amend the G7 item to "a classical vs RL comparison where a skill qualifies under P-168 R-3; otherwise the qualification screen, its data and the neutral result are reported" (a `VALIDATION_PLAN.md` change, user approval); b) train and evaluate SAC on a pre-registered region (needs a qualifying region first; P-168 R-5 ≈ 5 compute days); c) leave the item unticked and sign G7 as CONDITIONAL | **a**, unless a G4/G5/G6 skill qualifies under R-3 before G7, then b for that skill. It matches the evidence and the existing R-3 rule; c is the fallback | the G7 checklist; report §5 |
| G7-2 | Which existing evidence counts for the ablation item? | a) report A2-A7 as they are, with their bar stated per row; b) re-run A3-A5 on fresh held-out seeds under one pre-registration (about 3 h, G1 battery scale) | **a** for the report; **b** only for claims the abstract makes (for example "without magnets long sequences fail") if a reviewer asks | report wording |
| G7-3 | Release milestone before G7 | a) tag `v0.1.0` (G1/G2 verdicts) once RELEASE_READINESS §4 is done, labelled "not a G7 pass"; b) wait for G7 | **a** (RELEASE_READINESS D8) | paper citation |
| G7-4 | Per-gate verifiers | a) each scored gate adds a read-only `tools/verify_gN.py` with its scored run; b) one verifier at G7 | **a** | G4 report merge |
| G7-5 | Clean-environment test | a) fresh WSL distro or container: `uv sync --locked`, verify_g1, verify_g2 (with the inputs bundle), recorded in REPRODUCE; b) rely on CI | **a**, once before the tag and again at G7 | G7 item 2 |
| G7-6 | Confidence method for all ablations | a) Wilson intervals per arm, exact McNemar for paired seeds (the G3 design, P-146 D5), every seed listed; b) per-ablation choice | **a** | pre-registration of any new ablation |
| G7-7 | CPU throughput reporting | a) run the D48 D-1 probe (one machine-day, after PR2) and report scaling; b) report the existing single-process numbers and the 3× disagreement | **a** if G6 needs it anyway (D48 D-1), else b | G7 item 4 |
| G7-8 | Report form | a) a technical report in `docs/` plus the paper; b) the paper only | **a**: the paper's page limit cannot hold every negative outcome G7 requires | G7 item 6 |
| G7-9 | Second-host bit identity of re-simulation | a) run one G2 self-check on a second machine; b) state single-host only | **b** unless a second host is available; never imply more | report §8 |

Release decisions already open in `RELEASE_READINESS_2026-12-18.md` §5 (D1 paper PDF public, D2 visibility, D3
licence, D4 records in the release, D5 G2 inputs bundle, D6 accept G1 drift, D7 AI-workflow files, D8 tag name, D9
citation file) are not repeated here; they are prerequisites for G7 items 1, 2 and 5.

---

## 8. Not done

- No simulation, no compile, no new measurement. No `VALIDATION_PLAN.md`, `DECISION_LOG.md` or spec edit.
- The matched B0/B1c re-analysis from committed records (A2) was not attempted.
- Training cost of SAC on this task is unknown (no training ever ran).
