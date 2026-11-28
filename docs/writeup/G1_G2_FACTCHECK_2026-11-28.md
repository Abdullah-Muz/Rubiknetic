# Fact-check of the G1 + G2 write-up drafts (2026-11-28)

**Targets:** `docs/writeup/G1_G2_DRAFT.md` (rows D1–D147) and `docs/writeup/G1_G2_SUMMARY.md` (rows S1–S23), as
committed at HEAD `156f9aa`. The drafts themselves were not edited.

**Method.** Every factual statement and number was checked against the file the draft cites, or against the primary
record where it cites none. The G2 numbers were recomputed in Python from the 138 committed records in
`experiments/E8_scored_g2/results/` (read-only; no simulation was run). The two "verbatim" limitation lists were
checked with `diff` against the reports. Related-work claims were checked only against the project's research reports,
at the verification level each report records; no source was re-read online.

**Verdicts:** `CORRECT` (matches the source; a note may suggest a wording or citation fix); `WRONG` (contradicted by
the source or the records); `OVERSTATED` (claims more than the source supports); `UNSUPPORTED` (no source states it);
`UNVERIFIABLE` (could not be checked from the repository). Line numbers are those of the drafts at HEAD.

## 1. Draft (`G1_G2_DRAFT.md`)

### Header, abstract, introduction
| # | Location | Claim (short) | Source checked | Verdict | Correction / note |
|---|---|---|---|---|---|
| D1 | L4–5 | "Every number below is copied from a committed file … Nothing here goes beyond those records" | whole check | OVERSTATED | Holds for most numbers, but see D87 (t0 offset labelled "scored" but taken from a reported-only trial), D92, D95, D101, D113. Soften to "is taken from …; see the fact-check". |
| D2 | L6 | Written from commit `fbca90c` | `git log` | CORRECT | `fbca90c` = P-145 commit. |
| D3 | L1 | Title: contact-driven layer turns by two arms | G2_REPORT §1 | CORRECT | Only the U layer was turned; consider "U-layer turns" in the title. |
| D4 | L18–19 | Layers turn only by contact; no hidden actuators, welds or pose writes; two xArm7 with parallel-jaw grippers | G1_REPORT §2; G2 records `model_audit` (0 actuators/equalities/tendons/gravcomp on cube in all 138) | CORRECT | |
| D5 | L20–22 | Frozen criteria, held-out seeds, zero tolerance; "independent reviews continued until a reviewer found the plan acceptable" | P-86, P-121, P-92, P-141 | OVERSTATED | Reviewers were AI reviewer sub-agents, not human peer reviewers. A reader of the abstract will assume the latter. Say "independent reviewer sub-agents". |
| D6 | L22–24 | M7 = contact cubies, 48 magnets, rounded edges, NoSlip; 204/204 | G1_REPORT §1 | CORRECT | |
| D7 | L24–26 | 128/128 scored: 100 turn trials, 360 moves, 20 holds, 8 negatives | VERDICT.md, verdict.json; recomputed from records | CORRECT | Recomputed: 128 scored records all `pass`; 100 turn trials (60 single, 20 × 5, 20 × 10 moves = 360). |
| D8 | L27–28 | A pre-freeze review found the magnets disabled in every earlier two-arm trial | P-130; G2_REPORT §3 | CORRECT | |
| D9 | L28–29 | Limited to simulation, U-family turns from one grasp, uncalibrated parameters | G2_REPORT §6; G1_REPORT §3 | CORRECT | |
| D10 | L38–40 | D-06 quotes: "driven by modeled robot contacts/torques; no scripted cube angles in evaluated runs"; "but turns must be initiated and driven by robot contact" | `RUBIKNETIC_MASTER_SPEC.md` §2 row D-06; P-16 | CORRECT | Verbatim. "Fixed force law" is P-16's wording, not D-06's; citing both is right. |
| D11 | L42 | "the first two validation gates of the project" | VALIDATION_PLAN; P-95 ("G1 was the first gate after G0") | WRONG | G0 (literature and feasibility, conditional pass) is the first gate. Say "the first two simulation gates (G1, G2)". |
| D12 | L43–45 | M7 passed after M1, M4, M5 did not pass and M2 had no valid scored run | DECISION_LOG G1 gate row | CORRECT | |
| D13 | L46–47 | G2: two xArm7, grippers, custom fingertips; prescribed classical controllers; no learning | VALIDATION_PLAN G2; G2_REPORT §1 | CORRECT | |
| D14 | L49 | Contributions "framed as in" the M7 novelty note | `docs/research/M7_NOVELTY_LITERATURE_SEARCH_2026-11-26.md` | UNSUPPORTED | Contributions 1 and 3 follow the note's conclusion items 1–3. Contribution 2 (the two-arm turn) is not in the note, which predates G2. Cite the note for 1 and 3 only. |
| D15 | L54–56 | Method applies established practice; "We do not claim this method is new. Each element has precedent" | novelty note, conclusion 2–3 | CORRECT | |
| D16 | L58–59 | Long-term goal: full solves with residual RL and camera-based state (spec §1) | spec §1, D-10, §9 | CORRECT | §1 states solves and bounded residual RL; camera-based state is D-10 / §9. Add those to the citation. |

### 2. Related work
| # | Location | Claim (short) | Source checked | Verdict | Correction / note |
|---|---|---|---|---|---|
| D17 | L63–66 | Sources not re-checked; no systematic search (novelty note conclusion 4) | novelty note | CORRECT | |
| D18 | L69–73 | OpenAI: bevels 1.425 mm on 1.9 cm, "very rudimentary dynamics calibration", on record in TURNING_TORQUE_FINDINGS; 26 convex cubelets and contact-driven rotation marked `UNVERIFIED` | novelty note §1; TURNING_TORQUE_FINDINGS L132 | CORRECT | Attributed correctly. Note: `G4_BIMANUAL_REGRASP_LITERATURE_2026-11-28.md` §4 records the same modelling detail as `FACT` ("FULL on record; not re-read today"). The two reports disagree; resolve by re-reading the paper before publication. |
| D19 | L74–76 | Li et al.: simulated 2×2×2, simulated Shadow hand, 90.3 % in sim, ~5° chamfer tolerance; FULL (G4-20) | G4 report §4, §5, source list | CORRECT | Consider adding the G4 report's caveat: the 90.3 % used a "rollback mechanism" that may be a state reset. |
| D20 | L77–78 | Zakka `mujoco_cube`: Apache-2.0, centre hinges driven by six actuators; FULL (README + XML), G4-22 | G4 report §4, source list | CORRECT | |
| D21 | L79–80 | `INFERENCE`: contact-driven MuJoCo cube not new in kind; M7 distinguished by what is validated | novelty note §1 | CORRECT | |
| D22 | L83–85 | PR2: one gripper holds two layers, other turns by wrist rotation; 8/10 with pre-touch vs 0/10; all failures at a regrasp; FULL | G4 report §1 items 1–2, §2, G4-01–03 | CORRECT | |
| D23 | L86–87 | Warsaw IRp-6 (Szynkiewicz 2012 FULL; Zieliński 2007 ABSTRACT): position-force control in the closed chain; force sensing prevents jams | G4 report §1 item 3, §2 | CORRECT | |
| D24 | L88–89 | Chen et al. CCDC 2023, 86 %, ABSTRACT, S30; Higo et al. IROS 2018, 70 % over 30 turn-and-regrasp cycles in 10 s, ABSTRACT, S31 | G4 report §2, §5 table | CORRECT | |
| D25 | L90–91 | No source simulates contact-driven turns plus handoffs between two parallel grippers | G4 report §1 item 7 | CORRECT | The report states it as a search finding, not labelled `INFERENCE`; the draft's label is acceptable. |
| D26 | L94–96 | SimuGuard (arXiv 2610.41857): records every step, flags contact artefacts, bit-for-bit replay with one solver parameter changed; abstract read | novelty note §3 | CORRECT | Minor: the note says it replays bit for bit *and* reruns with one solver parameter changed (two operations). |
| D27 | L97–98 | ASME V&V 40, NASA-STD-7009 / HDBK-7009 `UNVERIFIED` | novelty note §4 | CORRECT | |
| D28 | L99–100 | Pre-registration in HRI `UNVERIFIED`, except one README read | novelty note §2 | CORRECT | Alt et al. abstract was also read (`FACT`), but its pre-registration point is `UNVERIFIED`; the draft's statement holds. |
| D29 | L103–104 | MuJoCo IROS 2012, DOI, META, S17 | PHASE_0_SOURCE_REGISTER S17 | CORRECT | |
| D30 | L105 | MuJoCo NoSlip documentation S13, PARTIAL | register S13 | CORRECT | S13 is the *Modeling* chapter (which covers NoSlip), not a NoSlip page. |
| D31 | L106–107 | Menagerie `ufactory_xarm7` BSD-3 © UFACTORY (S19, FULL file listing); limits and 1305+ meshes from xarm_ros2, BSD-3 | register S19; G2_STEP1_MODEL_SOURCE_STATUS L10–13 | CORRECT | |

### 3. Methods
| # | Location | Claim (short) | Source checked | Verdict | Correction / note |
|---|---|---|---|---|---|
| D32 | L114–116 | 26 convex cubies, 19 mm pitch, ball joint at centre, fixed radius; gap 0.05 mm | G1_REPORT §1–§2 | CORRECT | |
| D33 | L117–118 | No switched constraint, no weld, no state writes; edit audit every trial | G1_REPORT §2 | CORRECT | |
| D34 | L119 | R 2.5 mm replaced 45° 1.4 mm chamfer (~6° catch, one jam) | G1_REPORT §2 | CORRECT | |
| D35 | L120–124 | 48 point-dipole-equivalent 4×2 mm N35 magnets; tables vs quadrature; passive callback; tilt ≤ 5°; no collision geometry | G1_REPORT §1–§2 | CORRECT | |
| D36 | L125–128 | implicitfast 0.5 ms; NoSlip 10; "numerical choice, not a physical law" | G1_REPORT §2 | CORRECT | |
| D37 | L129–130 | G1 rig: two pads, torque-limited actuator clip 1 N·m; fixture not robot | G1_REPORT §1–§2 | CORRECT | |
| D38 | L131–132 | Oracle: two implementations, 59 tests | G1_REPORT §2; P-94 | CORRECT | |
| D39 | L136 | Free core, free joint, 1.7 g; only the cubies hold it | G2_REPORT §2; pre-reg §1 | CORRECT | |
| D40 | L137–140 | Arm A at origin; arm B at (1.0, 0, 0), yaw 180°; cube centre (0.5, 0, 0.30); U faces arm B | pre-reg §1; record `scene` | CORRECT | |
| D41 | L141–145 | Two Gripper G2 at 20 N; arm A 30×30×4 pad (P-97); C1 25×14×4 (P-107); μ 0.8 and 0.01 s are `ASSUMPTION`s (§0 item 6) | pre-reg §0.6, §1; record `pad_mu` 0.8, `grip_N` 20 | CORRECT | |
| D42 | L146–148 | Controllers read only robot state, kinematics, F/T, targets, time; two tests, one bit-identical under scrambled cube state | pre-reg §2 | CORRECT | |
| D43 | L149–153 | Arm A joint servos; arm B K_P 4000, D_P 60, integral only while open; J7 torque law with feedforward and budget, 1 s per quarter turn, cosine ramp; roll sign from nominal layout | pre-reg §2; record `impedance` [4000, 60, …] | CORRECT | |
| D44 | L154–158 | Stand under D+E, gravity on; arm A closes (2 s ramp); stand drops 30 mm; end = t0 | pre-reg §2 | CORRECT | |
| D45 | L159–162 | Per move: settle, close, "rolls J7 by −90° (U), +90° (U′) or −180° (U2)", hold, open, roll back open | pre-reg §2 | CORRECT | The pre-registration gives the commanded rotation "about U's outward normal", not a J7 joint angle; reword to avoid implying a J7 sign. |
| D46 | L163–167 | Modelled UFACTORY F/T between flange and gripper, 200 Hz, N(0, 0.01 N·m); size/mass/noise `ASSUMPTION`; stop at \|τ_z\| > 1.0 N·m on two samples; stall > 2° for 20 ms | pre-reg §0.6, §1, §2; P-114, P-125 | CORRECT | |
| D47 | L168–169 | F/T adopted after lag guard false-triggered (P-111); torque budget infeasible at ±20 % (P-113) | P-111, P-113 | CORRECT | |
| D48 | L170–171 | Stickers and room off in scored runs; identical final-state hash with and without (P-110, P-112) | P-110, P-112; records `stickers: false` | CORRECT | |
| D49 | L175–176 | G1 pre-registration revision 4; G2 revision 7 | P-92; P-141 | CORRECT | |
| D50 | L177–179 | Each pre-registration discloses post-hoc choices | G1_REPORT §3 item 8; G2 pre-reg §0 item 1 | CORRECT | |
| D51 | L180–181 | Scored seed ranges searched and unused before the run (P-93, P-141) | P-92, `E7_scored_m7/seed_search_2026-11-26.md`, P-141 | CORRECT | The G1 seed search is P-92 (block 17000–17999), not P-93. Fix the citation. |
| D52 | L182–184 | Zero tolerance (P-105); M5 NOT PASSED 203/204, rest 0.560° vs 0.5°, final | P-105; G1 gate row | CORRECT | P-105 is the G2 decision; G1's zero tolerance comes from the M-series pre-registrations. |
| D53 | L186–187 | "one independent reviewer sub-agent per round, given the plan and the code but not the main session's conclusions" | P-86 (Q8), P-89, P-121 | WRONG | G1 review round 1 used **two** reviewer sub-agents (P-89: "permits two subagents for that round only"). "Not the conclusions" is recorded for G2 only (P-121); for G1, P-86 says "text and code together". Correct to: "one reviewer sub-agent per round (two in G1 round 1); for G2, given the plan and code but not the main session's conclusions". |
| D54 | L188 | "Rounds continued until a reviewer returned ACCEPTABLE AS IS (P-86, P-121)" | G2_REPORT §3; P-135, P-137, P-139 | CORRECT | True as a minimum, but misleading for G2: round 5 was already ACCEPTABLE AS IS; rounds 6 and 7 reviewed applied suggestions. Say so. For G1, rounds 1–3 were "ACCEPTABLE WITH CHANGES", round 4 AS IS. |
| D55 | L189 | G1 4 rounds; G2 7 rounds | G1_REPORT §7; G2_REPORT §3 | CORRECT | |
| D56 | L190–191 | G1 rev 4 in force under conditional approval of P-91 (P-92); G2 freeze approved explicitly (P-141) | P-91, P-92, P-141 | CORRECT | |
| D57 | L192–199 | Freeze and integrity machinery (frozen-code refusal, manifest with artifact SHA-256s, append-only start log and ledger, atomic parent writes, resume refusals, independent `analyze.py`) | G2 pre-reg §6, §4.4; G1 pre-reg §2 | CORRECT | Minor: the ledger, not the start log, holds record SHA-256s; the artifact hashes (robot model, meshes) are G2-specific. |
| D58 | L200–202 | Self-checks: "pilot trials were re-run and compared … final generalized-position hash, start sequence and observed moves" (both gates) | G1 pre-reg §6.2, §6.8, P-88–P-91; G2 pre-reg §7 | WRONG | Correct for G2 (whose list also includes magnet step counts, guard stops and F/T peaks). For G1 the self-check re-ran rehearsal (D15 R1/R2/R3) trials, 17/17, compared field by field (`gs_diff`), at code commit `1b5c758`; not pilot trials and not a qpos hash. Describe the two separately. |
| D59 | L201–202 | G2: 3/3 physics-identical at freeze commit; 63 passed, 0 skipped | `freeze_check_2026-11-28.log`; P-142 | CORRECT | |
| D60 | L203–205 | Every G2 record counts steps without magnet force; fails unless 0 and steps = sim time / dt (P-131, P-136) | pre-reg §4.1; `analyze._integrity`; records | CORRECT | Recomputed: 0 in all 138 records; steps = round(sim_time/0.0005) in all 138. |

### 4. Results
| # | Location | Claim (short) | Source checked | Verdict | Correction / note |
|---|---|---|---|---|---|
| D61 | L211 | G1: one start at `2708ba4`, 2026-11-26, 6 workers, 9,789 s | P-93; RESULTS.md | CORRECT | |
| D62 | L212 | Seeds 17000–17739, never simulated before | G1_REPORT §1; P-92 | CORRECT | |
| D63 | L213 | 501 records + 2 registered "not run" | P-93; RESULTS.md L5 | CORRECT | |
| D64 | L215–219 | PASS 204/204; per-experiment counts table | G1_REPORT §1; P-93 | CORRECT | |
| D65 | L221–223 | E1-6m 1,376/1,376; 0 slip events in 60 s rests; 0 violations, 0 missing | G1_REPORT §1 | CORRECT | |
| D66 | L225–231 | Drift 0.761°, penetration 0.293 mm, turn error 0.372°, rest 0.0035°, turner 0.191 N·m | G1_REPORT §1; RESULTS.md L34–35, L145–146 | CORRECT | |
| D67 | L236 | No magnets: E1-3 11/22, E1-4 22/40, E1-5s 8/20 | G1_REPORT §3; P-93 | CORRECT | |
| D68 | L237–239 | E1-7: 0.1 mm gap sexy6 failed; 0.75 ms both sequences failed (penetration) | G1_REPORT §3 | CORRECT | |
| D69 | L241–244 | E1-8: 645 steps/s (0.32); 16 processes 6,010 (3.01); magnets ~40 % `INFERENCE` | G1_REPORT §4; P-94 | CORRECT | |
| D70 | L248 | `run.py all --jobs 8`, manifest `a3e4c98`, frozen code `5aab69d` | G2_REPORT §5; records `source_commit` = `a3e4c98` | CORRECT | |
| D71 | L249 | One uninterrupted start, 138 records, 11,519 s | `results/STARTS.txt` (1 start); `scored_run_log.txt` | CORRECT | 0 load retries in all records. |
| D72 | L250 | Another project's processes paused for the whole run | P-142, P-143 | CORRECT | |
| D73 | L252 | PASS, 128/128 scored | verdict.json; recomputed | CORRECT | |
| D74 | table | G2-1: 20/20; slip ≤ 0.16 mm, rotation ≤ 0.34° (limits 1 mm, 1°) | recomputed (0.159 mm, 0.341°) | CORRECT | |
| D75 | table | G2-2/3 (20 U, 20 U′, 20 U2) and G2-4 (20 × U U′ U2 U′ U, 20 × 10 random) all pass | records by experiment | CORRECT | |
| D76 | table | 100/100, 360 moves, 0 guard stops; Clopper–Pearson 95 % upper bound 3.0 % | recomputed; verdict.json 0.02951 | CORRECT | One-sided bound, as in `analyze.cp_upper`. |
| D77 | table | G2-7 8/8; jam stops 43.6° and 40.8°, window 20–50° | VERDICT.md; records | CORRECT | |
| D78 | table | Turn error 0.414° | recomputed 0.4139 | CORRECT | |
| D79 | table | Drift 0.307° | recomputed 0.3072 | CORRECT | |
| D80 | table | Cubie penetration 0.144 mm | recomputed 0.1438 | CORRECT | |
| D81 | table | F/T τ_z any move 0.503 N·m | recomputed 0.5031 | CORRECT | |
| D82 | table | F/T first turn 0.371 N·m (U′), 100 first turns | recomputed 0.3712 (`Up_s30125`) | CORRECT | |
| D83 | table | Core slip per move / total 0.260 / 0.656 mm | recomputed 0.2598 / 0.6555 | CORRECT | |
| D84 | table | Core rotation per move / total 1.237° / 1.188° | recomputed 1.2366 / 1.1877 | CORRECT | |
| D85 | table | Roll-back rotation 0.092° | recomputed 0.0918 | CORRECT | |
| D86 | table | End misalignment 1.064° | recomputed 1.0640 | CORRECT | |
| D87 | table | "t0 offset / stand-drop shift 2.09 / 0.14 mm" in the table headed "scored turn trials" | records `start.core_offset_from_nominal_mm`, `start.stand_drop_shift_mm` | WRONG | Both maxima come from **reported-only G2-6 trials**: 2.093 mm is `grip30_s30604`, 0.142 mm is `grip10_s30603`. Over the 100 scored turn trials (and over all 128 scored trials) the maxima are **1.889 mm** (`rand10_s30321`) and **0.121 mm** (`rand10_s30331`). The error is inherited from the G2_REPORT §5 table; VERDICT.md and verdict.json do not contain these quantities. Pass/fail is unaffected. |
| D88 | table | Causality gap min 2 steps (1.0 ms), median 24 | recomputed from `t_layer_motion_rel_core_s − t_tip_force_s` | CORRECT | |
| D89 | table | Drive impulse min 0.0090 N·m·s | recomputed 0.00900 | CORRECT | |
| D90 | table | Magnets: 0 steps without force; tilt ≤ 2.32°; 0 perpendicular pairs | recomputed over all 138 records (2.323°, 0) | CORRECT | L278 cites `VERDICT.md` too, but the causality, drive, t0 and magnet rows are only in G2_REPORT §5. |
| D91 | L281–282 | G2-6: turn checks pass for K_P ×0.5 and ×1.5, μ 0.5, grip 10/30/50 N, rigid pads | VERDICT.md; pre-reg §3 (K_P 2000, 6000) | CORRECT | |
| D92 | L283–284 | offset2mm failed the pre-t0 check (3.23 > 3 mm) "as that condition was expected to. Its moves passed." | pre-reg §3 G2-6 row; G2_REPORT §5; record | UNSUPPORTED | 3.23 mm and the 5 passing moves are correct. No expectation of a trip was registered before the run; G2_REPORT says only that "the check fired as designed" (post hoc). Say "the pre-t0 offset check fired (3.23 mm > 3 mm); its moves passed". |
| D93 | L285 | offcentre (5 mm): 2/2 clean | VERDICT.md | CORRECT | |
| D94 | L286 | G2-8 median real-time factor 0.043 per trial process, 8 workers | verdict.json (0.0434) | CORRECT | |
| D95 | L289–290 | "Every judged quantity stayed at or below 75 % of its limit. The closest were the t0 offset (2.09 of 3 mm) and the per-move core rotation (1.24 of 2°), as the pilots predicted" | G2_REPORT §5; pre-reg §0.4; P-136 (S2); records | OVERSTATED | (a) The judged jam window (20–50°): the stop at 43.6° is 87 % of its upper bound. The pre-registration (§0.4, review 5 S2) names this as the tightest margin, and G2_REPORT gives its 6.4° headroom separately. (b) 2.09 mm is from a reported-only trial (D87); the scored t0 maximum is 1.89 mm (63 %), core rotation 1.237° (62 %). Restate: "every judged turn-trial and hold quantity ≤ 63 % of its limit; the jam stop reached 87 % of its window's upper bound". The sentence is copied from G2_REPORT §5, which has the same problem. |
| D96 | L293 | Two-arm full control step 159 steps/s, one process | D19 README | CORRECT | D19 notes concurrent jobs, so rates are approximate (the draft says so). |
| D97 | L294 | NoSlip ~80 % of the step; bare step 5.3× faster without it | D19 README; P-133 | CORRECT | "About 80 %" is stated in P-133, not in the D19 README (derived from 5.3×, bare `mj_step` with magnets off). Add P-133 to the citation. |
| D98 | L295 | Magnets ~16–20 % | D19 README | CORRECT | |
| D99 | L296 | NoSlip part of validated M7; not an option for scored evaluation | D19 README "Reading" | CORRECT | |

### 5. The magnet defect
| # | Location | Claim (short) | Source checked | Verdict | Correction / note |
|---|---|---|---|---|---|
| D100 | L304–307 | Callback installed; IK model built; `hold.robot_spec` uninstalls it; never re-installed | P-130; pre-reg §0.1a | CORRECT | |
| D101 | L308–310 | Every two-arm trial from the first commit to pilot 3 ran magnet-free, including D18, gain tuning, pilots P5, 2, 3 "and two self-checks" | P-120, P-124, P-129; `E8_scored_g2/selfcheck_2026-11-27.log`, `selfcheck_rev2_2026-11-27.log`, `selfcheck_rev4_2026-11-27.log`; P-130 | WRONG | The records hold **three** magnet-free G2 self-checks (P-120 at `6d7777b`, P-124 at revision 2, P-129 at `bb58342`), plus the P-120 kill-and-resume smoke. P-130, the pre-registration §0.1a ("both earlier self-checks") and G2_REPORT §3 ("two self-checks") all undercount. Inherited error; the owner should confirm and correct the count in the draft (the frozen pre-registration cannot be edited). |
| D102 | L311–312 | Gains and limits (F/T 1.0 N·m, jam window, two_layer detection, end misalignment) chosen on the magnet-free cube | P-130; pre-reg §0.1a | CORRECT | P-130 also lists the first-move turn-error margin. |
| D103 | L313 | Nothing failed loudly; turns still succeeded | P-118 (P5 56/56), P-124, P-127 | CORRECT | This is a reading of the records (`INFERENCE`); §5's header calls all of it `FACT` (see D113). |
| D104 | L316–318 | Review 4 required change N1; own probe: callback `None` after construction, force evaluated once in 3.6 s | P-130 | CORRECT | |
| D105 | L319–321 | Reviewer probes: 0.80° → −0.05°; forced-misalignment seed 1.56° → −0.22°, F/T 0.41 → 0.18 N·m | P-130 (`Up_s29300`, `Up_m1.00_4_s29404`) | CORRECT | |
| D106 | L322 | Rounds 1–3 required other changes; none found the defect | G2_REPORT §3 | CORRECT | |
| D107 | L325 | Callback re-installed after the IK model is built | P-131 | CORRECT | |
| D108 | L326–327 | Count must be 0 and steps = sim time / dt; checked in trial code and independently in `analyze.py` | P-131; P-136 (S4); `analyze.py` | CORRECT | The step-count equality was added at revision 6 (P-136), not with the fix (P-131). |
| D109 | L328 | Pilot 4 repeated every pilot, magnets on, new seeds: 144/144 | P-131, P-132 | CORRECT | |
| D110 | L329 | Every limit rechecked against pilot 4 and kept | P-132 | CORRECT | |
| D111 | L330 | Pre-registration rewritten from pilot-4 evidence with explicit disclosure (revision 5) | P-132 | CORRECT | |
| D112 | L331–332 | Review 5 confirmed the magnets act at every step; "found no other difference between the two-arm cube and G1's M7" | P-135 | OVERSTATED | P-135: "no other **N1-class** difference (options, geoms, bodies, joints, meshes, parameters)". Restore the qualifier. |
| D113 | L300–301, L333–335 | "All of it is `FACT`"; "G1 is not affected. D20 … the committed records were reproduced exactly" | D20 README (Result, Limit); P-133 | OVERSTATED | D20 is `FACT` for three trial kinds (E1-2, E1-4, E1-1) on rehearsal seeds. E1-3 and E1-5 to E1-7 were not probed (D20 "Limit"), so "G1 is not affected" as a whole is `INFERENCE`. The reproduced records are the committed **D15 rehearsal** records, not the scored records. |
| D114 | L336–337 | G2_REPORT §6 item 3: controllers tuned without magnets, not re-tuned | G2_REPORT §6 | CORRECT | |
| D115 | L340–343 | Lessons 1–2 (`INFERENCE`) | P-130; pre-reg §7 | CORRECT | |
| D116 | L344–345 | Lesson 3: a reviewer given the code, not the conclusions, found what three rounds and the author missed | P-121; G2_REPORT §3 | CORRECT | |
| D117 | L346–348 | Lesson 4: false `run.py` statement in revision 7, flagged by review 7, corrected, new kill-and-resume smoke | P-139, P-140 | CORRECT | |

### 6. Limitations
| # | Location | Claim (short) | Source checked | Verdict | Correction / note |
|---|---|---|---|---|---|
| D118 | L352–392 | G1 §3 limitations quoted verbatim | `diff` against G1_REPORT_M7.md L74–113 | CORRECT | Identical. Note: "§4" (item 11) and "§7" (item 12) refer to the G1 report's sections, not the draft's; add a footnote as was done for the link. |
| D119 | L394–395 | Item 12's relative link resolves to `experiments/D16_free_core_m7/README.md` | file exists | CORRECT | |
| D120 | L397–407 | G2 §6 limitations quoted verbatim | `diff` against G2_REPORT.md L123–132 | CORRECT | Identical. |
| D121 | L409 | "§0.6" and "§8 item 8" refer to the G2 pre-registration | G2_REPORT header to §6 | CORRECT | |
| D122 | L412–414 | B0 = G2 controller, torque-level, an abstraction the real xArm cannot run (position/velocity setpoints only) | P-134 | CORRECT | Labelled `INFERENCE`, but it is a recorded decision (`FACT`, P-134). |
| D123 | L415–420 | Open items: O-09, O-10 (screened to 50 N in G2), O-12; O-13 closed in P-96; arm B joint margin 19.1° | P-95, P-96, P-144; G2_REPORT §8 | CORRECT | The arm B margin is a G2-only item, and a closed O-13 is not "carried"; reword "carried by both sign-offs". |

### 7. Reproducibility
| # | Location | Claim (short) | Source checked | Verdict | Correction / note |
|---|---|---|---|---|---|
| D124 | L425 | MuJoCo 4.0.1, Python 3.12.3, NumPy 2.5.4, SciPy 1.18.1 | G1 pre-reg §1; `pyproject.toml`; every G2 record's `environment` | CORRECT | |
| D125 | L426–427 | WSL Ubuntu 24.04, `~/.venvs/rubiknetic`; E1-8 on 16 logical CPUs | G1 pre-reg §1; G1_REPORT §4 | CORRECT | |
| D126 | L428 | Records store environment; runners refuse to resume on mismatch | G1 pre-reg §2; G2 pre-reg §6 | CORRECT | |
| D127 | L431–433 | MJCF generated by `build_model.py` into git-ignored `third_party_cad/robot/` | P2_robot_model README L17; `.gitignore` | CORRECT | |
| D128 | L434 | Generated model and meshes fingerprinted in the G2 manifest | G2 pre-reg §6 | CORRECT | |
| D129 | L435–436 | Scene tests skip without the model; `G2_REQUIRE_SCENE=1` turns skips into failures | P-136, P-138 | CORRECT | |
| D130 | L440–442 | G1 commands: `run.py all --jobs 6`; `analyze.py` | `E7_scored_m7/run.py` usage (`all [--jobs N] [--dry-run]`); `analyze.py` usage; P-93 | CORRECT | `analyze.py` without flags rewrites `RESULTS.md`; `--print` avoids that. Worth stating. |
| D131 | L443–447 | G2 commands: pytest line, `selfcheck.py --jobs 3`, `run.py all --jobs 8`, `analyze.py` | `selfcheck.py` usage (`[--jobs 3]`); `run.py` usage; `analyze.py` usage; freeze log | CORRECT | |
| D132 | L453–454 | Runner refuses a non-empty `results/`; "A reproduction should therefore use a fresh checkout" | `git ls-files`; `E5_scored_m5/run.py` (G1's runner) | WRONG | Both `results/` folders are **committed** (G1: raw records at `4938686`, 320 tracked files with `results_nomag/`; G2: 141 tracked files, added at `8fe341b`). A fresh checkout is therefore not empty, and G1's runner, finding a manifest, takes the resume path instead of a first start. Neither runner's `all` mode takes an output folder. Correct to: "move the committed `results/` (and, for G1, `results_nomag/`) aside before a fresh scored run, or re-run only the verdict scripts on the committed records". |
| D133 | L457–459 | Seeds G1 17000–17739; G2 30000–30999, used ranges 30000–30019, 30100–30139, 30200–30219, 30300–30339, 30600–30607, 30700–30709 | records (recomputed ranges); G2 pre-reg §3 | CORRECT | |
| D134 | L460 | G2 pilots 29000–29999; F/T noise `default_rng(29000)` | G2 pre-reg §0 items 1 and 6 | CORRECT | |
| D135 | table | G1 pre-registration in force: revision 4, `2708ba4` | P-92, P-93; G1_REPORT §7 | CORRECT | |
| D136 | table | G1 `results/`, `RESULTS.md`, `run_log.txt` "committed at `4938686` (P-94)" | `git log --diff-filter=A` | WRONG | `RESULTS.md` and `run_log.txt` were committed at `bc2ca4f` (P-93). `4938686` (P-94) holds the raw records plus MANIFEST/STARTS/LEDGER. |
| D137 | table | G1 sign-off P-95, 2026-11-26 | P-95 | CORRECT | |
| D138 | table | G2 pre-registration frozen, revision 7, `5aab69d` (P-141) | G2_REPORT §1; `git log` | CORRECT | |
| D139 | table | G2 scored run artifacts at manifest commit `a3e4c98` (P-143) | P-143; records | CORRECT | Optionally add that the records were committed at `8fe341b`. |
| D140 | table | G2 sign-off P-144, 2026-11-28 | P-144 | CORRECT | |

### 8. Future work
| # | Location | Claim (short) | Source checked | Verdict | Correction / note |
|---|---|---|---|---|---|
| D141 | L474–475 | G3 authorised, design first (P-145); B0 = G2 controller (P-134) | P-145, P-134; G3 gate row | CORRECT | |
| D142 | L476–478 | Residual policy (SAC first, PPO optional) vs B0, no-op and random residuals on matched starts, physics checks active; pass = "scientifically honest reproducible comparison, not necessarily an RL win" | VALIDATION_PLAN G3 | CORRECT | Quote is verbatim. |
| D143 | L479–480 | ~0.04× real time per trial process (G2-8); D19 cheaper training model is a `PROPOSAL` only | verdict.json; D19 README "Open" | CORRECT | |
| D144 | L481–482 | G4 not started: regrasp, support transfer, role swaps without teleportation, other faces | VALIDATION_PLAN G4; P-105 | CORRECT | |
| D145 | L483–485 | G5 not started; cameras, sticker state with uncertainty, injected failures; D21 study exists, unscored | VALIDATION_PLAN G5; `experiments/D21_camera_placement/README.md` | CORRECT | |
| D146 | L486–487 | G6: one uninterrupted verified solve, then a pre-registered distribution | VALIDATION_PLAN G6 | CORRECT | |
| D147 | L488–489 | G7: locked dependencies, clean-environment commands, licences, report with negatives, no sim-to-real claim | VALIDATION_PLAN G7 | CORRECT | |

## 2. Plain-language summary (`G1_G2_SUMMARY.md`)
| # | Location | Claim (short) | Source checked | Verdict | Correction / note |
|---|---|---|---|---|---|
| S1 | L6–9 | Simulation only (MuJoCo); no real robot or cube; nothing shows transfer to hardware | G1_REPORT §3 item 10; G2_REPORT §6 | CORRECT | |
| S2 | L11–15 | Layers move only when pushed; magnets allowed as passive parts acting between specific pieces through a fixed force law (P-16) | P-16; spec D-06 | CORRECT | |
| S3 | L18 | 26 separate pieces, 48 magnets | G1_REPORT §1 | CORRECT | |
| S4 | L19–20 | M1, M4, M5 failed; M2 never properly scored; M7 passed | G1 gate row | CORRECT | |
| S5 | L21–23 | A fixture turned layers in 204 trials incl. "resting still"; "All 204 passed on every planned check (turn accuracy, no pieces pushed into each other, no unwanted movement)" | G1_REPORT §1 | OVERSTATED | The checks are tolerances, not zero: penetration up to 0.293 mm (limit 0.5 mm), drift of other layers up to 0.761° (limit 1°). Say "pieces stayed within set limits for overlap and unwanted movement". Rests are not turns. |
| S6 | L24 | "A separate cube program … checked that the cube's colours ended up where a real cube's would" | G1_REPORT §2 (state oracle); G2 pre-reg §1 (stickers visual-only, off in scored runs) | WRONG | The oracle compares the discrete cube state read from cubie poses with an independent cube-logic model (two implementations, 59 tests). No colours are used; stickers are visual only and off in scored runs. Say "checked that every piece ended up where the rules of the puzzle say it should". |
| S7 | L27 | Two xArm7 models face each other across a table | pre-reg §1 | CORRECT | |
| S8 | L28–29 | "Arm B grips the top layer and twists its wrist …" | pre-reg §1 ("cube +z (U) = world +x"); P-108 ("cube axis horizontal") | WRONG | The turned layer is U, which in this layout faces arm B sideways; it is not physically the top layer. Say "the layer facing it". Same issue at L59 (S17). |
| S9 | L30–31 | Neither arm is told where the pieces are; joint sensors and a wrist F/T; stops instead of forcing | pre-reg §2 | CORRECT | Targets come from the nominal cube pose; that is consistent with "not told where the pieces are". |
| S10 | L32–36 | 128/128: 100 turning trials, 360 turns, no failures; 20 one-minute holds; 8 faulty setups, each caught | verdict.json; recomputed | CORRECT | |
| S11 | L37 | Largest turning error 0.414° vs 2° | verdict.json | CORRECT | |
| S12 | L40–43 | Rules and code frozen first; never-run seeds; one failure = not passed | P-141, P-92; pre-reg §4.4 | CORRECT | |
| S13 | L44–45 | "A separate reviewer, given the code but not the authors' conclusions … Reviews continued until the reviewer had no required changes: 4 rounds for G1 and 7 for G2" | G2_REPORT §3; P-89, P-121, P-135–P-139 | WRONG | G2 had no required changes from round 5 on; rounds 6 and 7 checked applied suggestions. G1 round 1 used two reviewers. The reviewers were AI sub-agents, which a lay reader should be told. Say "until a review required no changes (round 4 for G1, round 5 for G2, which then had two more short rounds)". |
| S14 | L47–49 | A bug switched off the magnets in every two-arm run before the fourth review; turns still worked; the fourth review found it | P-130 | CORRECT | |
| S15 | L50–53 | Fixed; per-step check; preliminary tests re-run 144/144; "confirmed with a separate check that the earlier cube test (G1) had not been affected" | P-131, P-132; D20 README | OVERSTATED | The fix, the check and 144/144 are correct. D20 checked three of G1's trial kinds on rehearsal seeds, not the whole G1 test (D113). Say "a separate check on three kinds of G1 trial". |
| S16 | L55–56 | Lesson: a helpful force can disappear unnoticed | draft §5 | CORRECT | |
| S17 | L59 | One face, one grip; no regrip, other faces or cameras | G2_REPORT §6 item 2 | CORRECT | Except "(the top layer)"; see S8. |
| S18 | L60–61 | Fit, real turning torque and fingertip grip are assumptions | pre-reg §0.6; G1_REPORT §3 | CORRECT | |
| S19 | L62 | About 0.04× real time per trial | verdict.json G2-8 | CORRECT | Measured per trial process with 8 running in parallel; a single process ran at about 0.08× (D19). |
| S20 | L63 | No full solve; nothing tested on real hardware | G2_REPORT §6 | CORRECT | |
| S21 | L66–67 | G3: test whether a learning controller improves on the hand-designed one; design authorised, training not started | P-145; G3 gate row | CORRECT | |
| S22 | L68–70 | G4 regrip and other faces; G5 cameras; G6 full solves | VALIDATION_PLAN | CORRECT | |
| S23 | L71 | "G7: a reproducible public release" | VALIDATION_PLAN G7; CLAUDE.md | UNSUPPORTED | G7 is "Reproducible release". Nothing records a decision to publish publicly; publication is the owner's decision. Drop "public". |

## 3. Counts
| Verdict | Draft (147) | Summary (23) | Total (170) |
|---|---|---|---|
| CORRECT | 133 | 17 | 150 |
| WRONG | 7 | 3 | 10 |
| OVERSTATED | 5 | 2 | 7 |
| UNSUPPORTED | 2 | 1 | 3 |
| UNVERIFIABLE | 0 | 0 | 0 |

Many `CORRECT` rows carry a citation or wording note; these do not change the claim.

## 4. Important problems (in order of weight)
1. **A G2 number labelled "scored" comes from reported-only trials (D87, D95).** The draft's "scored turn trials"
   table gives the t0 offset as 2.09 mm and the stand-drop shift as 0.14 mm. Both maxima are from G2-6 screen trials
   (`grip30_s30604`, `grip10_s30603`), which are reported only. The scored maxima are 1.89 mm and 0.12 mm. The error
   is copied from `G2_REPORT.md` §5 (not a frozen file), which should be corrected as well. The verdict is unaffected.
2. **The margin summary leaves out the tightest judged margin (D95).** "Every judged quantity ≤ 75 %" ignores the
   jam window: the stop at 43.6° is 87 % of the 50° upper bound. The pre-registration named this as the closest
   margin. The same sentence is in `G2_REPORT.md` §5.
3. **The review process is described wrongly or too generously (D5, D53, D54, S13).** G1 round 1 had two reviewer
   sub-agents. G2 had no required changes from round 5, so "continued until no required changes: … 7 for G2" is
   wrong. The abstract and the summary do not say that the reviewers were AI sub-agents, and a reader may assume human
   peer review.
4. **The magnet-defect account undercounts and overreaches in two places (D101, D112, D113, S15).** Three magnet-free
   self-checks (P-120, P-124, P-129) are on record, not two; the undercount comes from P-130, the frozen
   pre-registration and G2_REPORT. Review 5 found no other *N1-class* difference, not no difference. D20 shows that the
   magnets were on for three G1 trial kinds on rehearsal seeds; "G1 is not affected" for the whole battery is an
   inference, and the reproduced records were rehearsal records.
5. **The reproducibility advice would not work (D132, D136).** Both `results/` folders are committed, so a fresh
   checkout is not empty and the runners would not start a fresh run. `RESULTS.md` and `run_log.txt` were committed at
   `bc2ca4f`, not `4938686`.
6. **A post-hoc expectation is presented as prior (D92).** Nothing registered beforehand said that the
   `offset2mm` screen trial would trip the pre-t0 check.
7. **Plain-language paraphrases that mislead (S5, S6, S8, S23).** Tolerances are presented as "no pieces pushed
   into each other". The oracle is described as checking "colours". The U layer is called the "top" layer, although
   it faces arm B sideways. G7 is described as a "public" release.

**No overstatement of hardware, sim-to-real or solving was found.** Both drafts state that the work is simulation-only
and covers U-family turns from one grasp, and neither claims a solve. The two limitation lists are verbatim. Every G2
headline number except the t0 offset and stand-drop maxima recomputes exactly from the 138 records. All related-work
statements match their research reports at the stated verification levels; one inconsistency between the novelty note
and the G4 report on OpenAI's cube model is noted at D18.
