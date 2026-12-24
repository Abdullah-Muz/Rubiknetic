# Were the approved decisions carried out? Audit of the decision log (2026-12-24)

Read-only audit of `docs/DECISION_LOG.md` at `49cac47f` (the PR3 launch commit, equal to `main`). Nothing here changes a decision, a number or the log, and nothing records a new decision of the user. The case of the
joint ranges (P-17, P-96) is with another agent and left out. Labels: `FACT` (read in a file or commit), `INFERENCE`.

**Checked:** all 218 P rows, D-01 to D-15, EV-01 to EV-06, PH1-01 to PH1-03 and O-01 to O-13. Every "not carried out" was checked a second time by another route (other files, all remote branches or git history).

## 1. Findings

| No. | Severity | Row | What was decided | Status | Consequence | How sure |
|---|---|---|---|---|---|---|
| **A1** | Medium | P-67 (3), P-69 U1 | The real-mechanism fit of the magnets is a criterion for a new candidate; the configuration taken to a scored pre-registration must meet it, and before that the user chooses between moving the magnets (F-B) and a sourced wall thickness (F-C) | **NOT CARRIED OUT** for M7 | see 1.1. No simulated result changes. The limits stated for G1 are incomplete, and so are those of everything built on M7 | The step is missing: very sure. That it was due for M7: fairly sure |
| **A2** | Medium | P-160, P-163, P-164 (7) | The start sequence "B1c" gets a G2-style re-validation of its own before it counts as validated ("Fix the offset, then re-validate") | **OPEN, never closed.** A plan draft exists; no pre-registration, no run, no row that drops it | see 1.2. G4 has used B1c since D26 | Sure |
| **A3** | Medium | P-168 R-3, R-1; P-148 pending (a) | When the classical G4 pilots end and no skill qualifies, RL is reported neutral for v1, and the user decides between item (c) of the v1 definition and recovery in G5 | **DUE NEXT, in no plan** | see 1.3 | Sure that the runbook has no step. When exactly it falls due is a reading |
| **B1** | Low | P-210 (last sentence), P-211 (e), P-203 | Every PR3 report says that the c1 choice was made after all PR2 records, the D51 analysis and the early look at 6 of 10, and names the contradiction between the pre-registration text and `scored_list.py`. Every later PR2 report names the early look | **NOT YET DONE** in `pr3_pilot_final_v8.md`; missing in the committed `pr2_pilot_final.md` | A missing disclosure in the main result files. The runbook (section 3.2) asks for the first; README and the technical report have the early look | Sure for the two files |
| **B2** | Low | P-208 (1), P-209 | The replays after PR2 run after PR3 | **DUE NOW**; order not fixed | `post_pr3.sh` has no step for them on the pass path; the runbook names this as open. About 8 to 17 machine hours. They explain PR2's failures, no gate depends on them | Sure |
| **B3** | Low | P-148 (4), P-153 | The faster magnet program is adopted "for G3 only" | **Used in G4 as well** | It is the default of the class that G4's robot is built on (`residual_arm.py:80`), and `handoff.py` does not switch it off. Forces were shown to be bit-identical, so no result changes (`INFERENCE`). No row and no G4 text says it; P-201 (1) only approved a file list that contains it | Sure by reading the code; no run was made |
| **B4** | Low | P-67 (6) | A record row for ER9 parts A to D | **NOT CARRIED OUT** | Only a draft exists (`ER9_RECORD_DRAFT.md`). History is incomplete, nothing depends on it | Sure |
| **B5** | Low | P-67 (5), P-68 | The turning-stall diagnostic D12 runs | **NOT CARRIED OUT**, not cancelled | Protocol and scripts exist, no results folder. The question was answered another way (P-76 to P-80) | Sure |
| **B6** | Low | P-70 (1), P-71, P-72 (3) | The PG20 follow-up probe and 40 more long rests are "deferred, not cancelled" | **NEVER RUN, never closed** | PG20 was given up later (P-83), and M7's own 40 long rests were run (P-93), so both are out of date (`INFERENCE`) | Sure |
| **B7** | Low | P-187 N-R3-7 a | D32's four-arm replay after the D10 pilot | **NOT CARRIED OUT** (allowed, not required) | The cause of the 1.8 mm carry slip stays unknown; one OPEN item stays in the pre-registration candidate | Sure |
| **B8** | Low | P-97 (4) | Pad friction and **pad sizes** are assumptions "to be swept" | Friction done (0.5 in G2-6; 0.4 to 1.0 in D24, after G2). **Sizes: not found** | The result holds for one pad size each; the G2 report does not present this as a missing sweep | Fairly sure |
| **B9** | Low | P-20 | Subagents may be used (standing exception) | Applied, but `CLAUDE.md:7` still says "Do not spawn subagents" | Two rules contradict each other for every new session | Sure |
| **B10** | Low | P-27/P-28 (a), G1 gate row (M2) | The play criteria "return to the user"; M2's formal closure "awaits the user" | **OPEN, never closed** | No effect since G1 passed with M7 | Sure |
| **B11** | Low | P-218 (2) | No other Rubiknetic MuJoCo job during PR3 | **Broken once**, up to 9 minutes on 2026-12-22 | Already known: a draft row exists (`ROWS_AFTER_PR3_DRAFT.md`, `g4-post-pr3-plan`). It cannot change results | Taken from that draft |

**Numbers: no difference found.** All approved thresholds, limits and seeds of G4 and the main ones of G2 are in the code as approved (section 2).

### 1.1 A1: the magnets do not fit the real cube part as well as the rule asks

- `FACT`: measured in the real cube CAD, M7's corner magnets leave **0.175 mm** of wall against the 0.4 mm asked for (`experiments/ER9_anchored_core_layouts/PROTOCOL.md`, table P3). The edge magnets meet it (0.425 mm).
- `FACT`: the protocol text says that before any scored pre-registration the user chooses F-B or F-C. M7 went through a scored pre-registration (P-92, P-93). Neither option is named in any later row.
- `FACT`: the M7 pre-registration (section 0, item 5) says that "the magnets keep the 0.4 mm wall". That check used the simulated part, not the CAD (`r0_magnet_fit.py`; D15 README line 34). The 0.175 mm appears neither there nor in the G1 report's 12 limitations.
- `FACT`: P-83 gives as a reason for this layout that it adds no core-magnet fit problem. It does not mention the corner wall.
- In its favour: 0.4 mm is the simulation's own default, not a manufacturing figure, and no source was found for a real one (`docs/research/MAGNET_POCKET_WALL_FINDINGS.md`).
- Other reading: M7 has M5's magnets, so it is no "new candidate", and U1 was written for Part G. P-69 records U1 in general words ("the configuration taken to a scored pre-registration").

### 1.2 A2: G4 starts with a sequence that no gate has tested

- `FACT`: G2 passed with the start "B0". G4 uses "B1c" (`handoff.py:3-4`, `:334`): arm A first closes to a wide cage, squares the cube, then grips. Unscored checks were good: 38 of 38 against 33 of 38 (P-163).
- `FACT`: `experiments/PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md` was last changed on 2026-12-01 and is marked "NOT DECIDED". It proposes 138 trials, about 4 hours.
- `FACT`: P-168 lets D26 start and names B1c in its condition, so its use was visible. No row says that the re-validation is no longer needed.
- `INFERENCE`: G4's own scored run will test B1c in every tour, so G4 is not invalid. But "G4 builds on the G2 controller" needs the addition "with a changed start that was checked only unscored". The candidate text names B1c as the start and does not say this.

### 1.3 A3: the ruling on reinforcement learning

- `FACT`: the last allowed pilot round has ended (P-209), and the ledger D31 finds no skill that qualifies. The pre-registration candidate only says that RL is not part of the G4 gate.
- `FACT`: the master specification (section 14, c) lists "a tested residual RL component" as a condition for v1. G3 closed without a trained policy (P-166).
- `FACT`: a search for this ruling in the runbook for the time after PR3 finds nothing. The open question G7-1 (`docs/G7_PLAN_DRAFT.md`) touches it.
- `INFERENCE`: it is not urgent for the G4 freeze, but it decides what G5 to G7 must contain.

## 2. Approved numbers against the code

### 2.1 G4, code at `49cac47f`

"3 copies" means `seq_tour.py`, `criteria.py` and `tools/verify_g4.py`, each with its own value.

| Row | Quantity | Approved | In the code | Same |
|---|---|---|---|---|
| P-182, P-198 | Release check: window, load, slope S, end | 0.15 s, 0.11 N, 2.5 N/s, 0.6 s | 3 copies: 0.15, 0.11, 2.5, 0.6 | yes |
| P-182 | Separation aperture of A (pads vertical) | 57.0 (58.5) mm | `signals.py` dev3; `criteria.py`, `verify_g4.py` | yes |
| P-169, P-177 | Closing band B / A; threshold set | 54.68-56.18 / 55.01-56.51 mm; dev3 | `signals.py:76`, `:86`; both scorers | yes |
| P-176, P-171 | A5 rate / torque (log only) | 25 N/s; 0.1 N m on 0.1 s means | `signals.py:81` | yes |
| P-181 | R2, B opens during a roll | band from clean turns; no number in the row | 58.5 mm, 2 samples, 3 copies | no approved number |
| P-125 | Wrist torque stop | 1.0 N m, 2 samples | `trials.py:44`; `two_arm.py:92` | yes |
| P-195 | Start guard; carry speeds | 0.2 rad; 0.8 (transit rate) and 3.0 rad/s | `seq_tour.py:126`, `:130`; `handoff.py:285` | yes |
| P-195 | Carry-loss rule; "A empty" | 2 samples outside the band, 5 N, 10 mm, first 20 samples; 45 mm | 3 copies | yes |
| P-195 | Compiler continuity | 0.2 rad | `compile.py:71` | yes |
| P-188 G-1 c, G-4 a | Stand clearance of a carry; end tolerance | 10 mm; 1e-6 | `compile.py:137`, `:382` | yes |
| P-183 D1, P-184, P-188 | Excluded edges | ranks 5, 6, 8 of 8 | `compile_plans.sh:69`; `scored_list.py:131` | yes |
| P-169, P-170 | Giver stiffness; feed-forward; torque nulling | 1000 N/m; 0.55 mm; 0.05 N m, 0.25 deg, 2 deg, 3 steps | `handoff.py:261`, `:273`, `:279` | yes |
| P-211 | Hold | c1, B 14 mm deep | `HOLDS`; `SCORED_HOLDS = ("c1",)` in list and criteria | yes |
| P-183 D2, P-187 #11, #12, P-211 | Tours, seeds, re-runs | 20 clean 33000-33019; 2 per fault 33500-33509; 33000, 33001 | `scored_list.py:91-108` | yes |
| P-183 D3, D6 | Seed block, draws; stop above | 33000-33999, + 500000, step 1000; 5 % | both scorers, `scored_list.py:94` | yes |
| P-183 D4, D5 | Retry allowed in a clean tour; failed start fails | yes; yes | `CLEAN_RETRY_ALLOWED`, `VOID_START_FAILS` | yes |
| P-186 (4), P-191 | Pose change per handoff | 1 mm, 2 deg, judged | both scorers; `JUDGE_HANDOFF_POSE = True` | yes |
| P-185 (2) | Drop reported within | 0.2 s after the last contact (0.05 N, 0.1 s) | both scorers | yes |
| P-187 N-R3-2 | Carry drift that asks for an analysis | 0.10 mm | `criteria.py:188` | yes |
| P-186 (3) | Low memory: wait | every 60 s, at most 6 h | `run.py:204-205` | yes |
| P-187 #15, #18; P-189 | One tour at a time; cap; disk | 1; about 5 machine days; 5.0 GB | 1; 120 h; 5.0 | yes |
| P-187 #7, #8 | A stored "pass" is invalid; reasons | invalid; OTHER | `STORED_PASS_RULE`; `RUNNER_FAILURE_REASON` | yes |
| P-192 NR1 | Stopped run with a failed record | NOT PASSED | `"not_passed"` | yes |
| P-201 (1) | Controller list | 41 files | `post_pilot_check.py`: 41 | yes |
| P-180, P-174, P-168 | Development seeds | 28100-28199, 29875-29899; 29810-29899 | `seq_tour.py:90`; `handoff.py:69` | yes |
| P-212 | PR3 seeds; patch B01 | 28163-28172; SHA-256 `db30462e…` | `make_trials.py:40`; same hash | yes |

**Empty until the freeze, as decided:** the scored memory value (`scored_list.py:513`; the rule gives 2.0 GB from PR3's 751 MB and PR2's 727 MB) and D10's machine time (`run.py:222`; the freeze proposal sets 8.95 h). Until then the
cap counts D10 as 0, and the program says so.

**Kept from G2:** turn error 2 deg, drift 1 deg, core rotation 2 deg, core slip 1 mm, cubie penetration 0.5 mm, end misalignment 4 deg, start offset 3 mm, stand drop 1 mm: the same in both scorers.

### 2.2 G2, code of the signed-off run (`5aab69d`, run at `a3e4c98`)

`two_arm.py`, `trials.py` and `analyze.py` are the same files in both commits and at `49cac47f`.

| Row | Quantity | Approved | In the code | Same |
|---|---|---|---|---|
| P-108 | Distance of the arms; cube height | 1.0 m; 0.30 m | `trials.py:30` | yes |
| P-97, P-105 | Grip; pad contact time | 20 N; 0.01 s | `trials.py:31` | yes |
| P-97 (2) | Other grips | 10, 30, 50 N | G2-6 (reported only) | yes |
| P-115 | Arm B gains | 4000 / 60 / 8000 | `trials.py:31` | yes |
| P-107 | Turner depth | 14 mm | `insertion_u` 0.014 | yes |
| P-119 | Start draw | 1 mm, 1 deg | `trials.py:33-34` | yes |
| P-119 | Hold; slip per move; jam shift | 1 mm / 1 deg; 1 mm; 0.5 mm | `:35`, `:36`, `:42` | yes |
| P-123 | Core rotation per move | 2 deg | `analyze.py:27` | yes |
| P-125 | Torque stop; end misalignment | 1.0 N m; 4 deg | `:44`, `:40` | yes |
| P-127 | Stand drop; start offset | 1 mm; 3 mm | `:45`, `:46` | yes |
| P-136 | Magnet tilt | 5 deg | `:39` | yes |
| P-129 | Starts | 6 | `MAX_STARTS = 6` | yes |
| P-116, P-141 | Seeds; frozen | 30000-30999; yes | `run.py:47`, `:49` | yes |

The J7 stall rule (2 deg for 0.02 s) has no approved number in a row of its own; it came in force with the frozen pre-registration (P-141). The gains were tuned while the magnets were off by mistake (P-130) and not tuned again; the G2 report says so (limitation 3).

## 3. Not checked

- The joint ranges (other agent), and the reasoning behind the decisions.
- Rows that only record a result: I did not recompute the result.
- Where the annex says "log", a later row shows that it was done; I did not open the files. "File" means that I did.
- Whether deleted branches and worktrees (P-202, P-213) are gone. The private repository. Anything only said in a session and never written down.
- The freeze patches on `g4-freeze-r3` were seen as files, not reviewed.
- No simulation and no test was run.

---

## Annex: every row

**Status:** `done` carried out; `record` only records, nothing to do; `replaced` by the row named; `not due` with its trigger; `OPEN` or `NOT DONE` with the finding above.

### Decisions D, evidence EV, PH rows

| Row | Status | Basis |
|---|---|---|
| D-01, D-02, D-03, D-05, D-06, D-11, D-12, D-13 | done | file: specification section 2; D-06 wording as P-16; six or more fingertip concepts in the Phase 0 reports |
| D-04 | done | P-97, P-107 (simulation); a real part needs the caliper check, not due |
| D-07, D-08, D-09 | OPEN | A3: no RL policy trained; role exchange counted as holder swap (P-168 D-6) |
| D-10 | not due | G5 |
| D-14 | done | log: P-94, P-205 |
| D-15 | replaced | P-19, P-20, P-214; see B9 |
| EV-01 to EV-06 | record | |
| PH1-01, PH1-02, PH1-03 | done | file: `pyproject.toml` pins; 59 cube tests |

### Open items O

| Item | State in the log | What I found |
|---|---|---|
| O-01 | open, note of 2026-11-19 | answered in practice by P-17, P-96; no closing note |
| O-02 | no note | answered for simulation by P-97, P-107 |
| O-03 | no note | answered by P-95 (M7 has no switched constraints) |
| O-04 | no note | partly: torque disclosed as uncalibrated (P-83) |
| O-05 | no note | answered by P-115, P-134, P-146 |
| O-06 | no note | G5, not due |
| O-07 | no note | answered per gate by the pre-registrations |
| O-08 | no note | G7, not due (P-213) |
| O-09 | open | open; does not block G1 (P-83) |
| O-10 | open | open; 50 N once in G2-6, named in P-95 and P-144 as a risk |
| O-11 | closed (P-62) | confirmed |
| O-12 | open (P-96) | open by choice of the user |
| O-13 | closed (P-96) | confirmed |

### Rows P-01 to P-218

| Row | Status | Basis or trigger |
|---|---|---|
| P-01 | done | log: P-13, P-14 |
| P-02 | done | log: G1 gate row |
| P-03 | done | log: P-106 |
| P-04 | done | log: P-103; planner uses coaxial grasps |
| P-05 | done | file: specification section 13 |
| P-06 | done | P-64 |
| P-07 | OPEN | no physical cube available (P-83); does not block |
| P-08 | done | gate table |
| P-09 | done | P-97 (3), P-98 to P-101 |
| P-10 | replaced | M7 has no radial slide (P-83; G1 report, limitation 6) |
| P-11 | done | log: pre-registration M1 |
| P-12 | done | log: E1-6c |
| P-13 | done | file: `scored.py` thresholds, 0.3 mm amendment |
| P-14 | done | log: G1 gate row |
| P-15 | done | log: D4 folder; MuJoCo stays |
| P-16 | done | file: specification D-06, `CLAUDE.md:23`; no-magnet comparison E1-6n |
| P-17 cube part | OPEN | B10: M2's scored run on seeds 3000-3999 never made; replaced in effect by M7 |
| P-17: opening 85 mm, pads + 3 mm | done | file: `build_model.py:83-84` |
| P-17: spring offset | done | file: `build_model.py:263-293` (2.22 N) |
| P-17: J2/J4 | not audited | other agent |
| P-17: mount 2 x M3, caliper check | not due | before a real part is made |
| P-17: include the BSD-3 files | replaced | never added to the repository; P-213 (2) decides on a release file instead |
| P-17: STEP files stay out | done | file: `.gitignore`, no tracked CAD |
| P-18 | done | log: P-21 to P-23 |
| P-19 | done | log: P-136 (CI) |
| P-20 | done | B9 |
| P-21 | done | record |
| P-22 | done | log |
| P-23 | replaced | P-24 (E1-6c), P-37 |
| P-24 | done | condition failed, P-25 |
| P-25 | record | |
| P-26 | done | file: `E4_scored_m4/run.py:604`, test |
| P-27 | OPEN | B10 (part b) |
| P-28 | OPEN | B10 (part a); corrections done |
| P-29 | done | log |
| P-30 | record | |
| P-31 | replaced | P-32 to P-50 |
| P-32 | done | P-37 |
| P-33 | record | |
| P-34 | replaced | P-35 |
| P-35 | replaced | P-36 |
| P-36 | done | condition failed, P-38 |
| P-37 | record | |
| P-38 | record | |
| P-39 | done | P-40 |
| P-40 | done | condition failed, P-41 |
| P-41 | record | |
| P-42 | done | P-43 |
| P-43 | done | condition failed, P-44 |
| P-44 | record | |
| P-45 | done | condition failed, P-46 |
| P-46 | record | |
| P-47 | done | condition met, P-48 |
| P-48 | record | |
| P-49 | done | condition met, P-50 |
| P-50 | record | |
| P-51 | record | |
| P-52 | done | P-53; M2's closure open (B10) |
| P-53 | done | P-54 |
| P-54 | done | P-55 |
| P-55 | done | P-56 |
| P-56 | done | P-57 |
| P-57 | done | P-58 |
| P-58 | done | P-59 |
| P-59 | done | P-60 |
| P-60 | done | P-61, P-65 |
| P-61 | done | P-65 |
| P-62 | done | file: specification section 13 |
| P-63 | done | ER8 lapsed, P-66 |
| P-64 | done | its proposal decided in P-134 |
| P-65 | record | |
| P-66 | done | seeds 17000-17999 later used by M7 after a search (P-92) |
| P-67 (1), (2), (4), (7), (8) | done | log: P-69, P-72, P-82, P-93 |
| P-67 (3) | **NOT DONE** | A1 |
| P-67 (5) | **NOT DONE** | B5 |
| P-67 (6) | **NOT DONE** | B4 |
| P-68 | **NOT DONE** | B5 |
| P-69 U1 | **NOT DONE** | A1 |
| P-69 U2 to U8 | done | U5 not run, B6 |
| P-70 | OPEN | (1) B6; (2), (3) without object since P-72 |
| P-71 | OPEN | probe done; long rests B6 |
| P-72 | done | D13; deferral B6 |
| P-73 | done | P-74 |
| P-74 | done | P-75 |
| P-75 | replaced | stopped, P-76, P-79 |
| P-76 | done | P-77 |
| P-77 | done | decided by P-78, P-79 |
| P-78 | done | decided by P-79 |
| P-79 | done | P-80, P-81 |
| P-80 | done | P-81 |
| P-81 | done | item 3 not kept, disclosed in P-82 |
| P-82 | done | log |
| P-83 | done | file: G1 report, limitation 3 |
| P-84 | done | P-85; file: `E7_scored_m7/run.py:95-96` |
| P-85 | done | decided by P-86 |
| P-86 | done | P-87 to P-92 |
| P-87 | record | |
| P-88 | record | |
| P-89 | record | |
| P-90 | record | |
| P-91 | done | condition met, P-92 |
| P-92 | done | file: seeds, edge 2.5 mm, NoSlip 10 in `run.py` at `2708ba4` |
| P-93 | done | storage decided in P-94 |
| P-94 | done | P-95 |
| P-95 | done | file: `VALIDATION_PLAN.md:35-41` ticked |
| P-96 | done | revision: other agent |
| P-97 (1) to (3) | done | P-98 to P-107; file: G2-6 grips |
| P-97 (4) | partly | B8 |
| P-98 | record | |
| P-99 | done | file: G1 report, item 12; D16b in P-100 |
| P-100 | record | |
| P-101 | done | its proposal taken up in P-102 |
| P-102 | record | |
| P-103 | record | |
| P-104 | record | |
| P-105 | done | file: contact 0.01 s; rigid pads in G2-6 |
| P-106 | done | P-107 |
| P-107 | done | condition not triggered (G2-6, P-143); C2 stays the reserve |
| P-108 | record | |
| P-109 | done | (1) file: `two_arm.py:62`; (2) replaced by P-114; (3) P-115; (4) 138 trials |
| P-110 | done | log |
| P-111 | done | P-112 to P-114 |
| P-112 | done | log |
| P-113 | replaced | P-114 |
| P-114 | done | file: 0.6 kg, 75 x 35 mm, assumption disclosed; no official sheet found (D18 README) |
| P-115 | done | file; not tuned again with magnets, disclosed |
| P-116 | done | file |
| P-117 | done | P-119, P-125 |
| P-118 | done | P-119 |
| P-119 | done | file; stop raised by P-125 |
| P-120 | record | |
| P-121 | done | reviews 1 to 7 |
| P-122 | record | |
| P-123 | done | file |
| P-124 | done | P-125 |
| P-125 | done | file |
| P-126 | record | |
| P-127 | done | file |
| P-128 | record | |
| P-129 | done | file: 6 starts |
| P-130 | done | P-131 |
| P-131 | done | P-132 |
| P-132 | record | |
| P-133 | done | log |
| P-134 | done | D23 side study; G3 after G2 |
| P-135 | done | P-136 |
| P-136 | done | file: tilt 5 deg |
| P-137 | done | P-138 |
| P-138 | record | |
| P-139 | done | P-140 |
| P-140 | record | |
| P-141 | done | file: `FROZEN = True`; the three files unchanged since |
| P-142 | done | P-143 |
| P-143 | done | P-144 |
| P-144 | done | file: `VALIDATION_PLAN.md:54-58`; next phase P-145 |
| P-145 | done | file: `docs/media`, `docs/writeup` |
| P-146 | replaced | D1 done (D24); D2, D4, D5 changed by P-154, P-156, P-164; closed by P-166 |
| P-147 | done | log |
| P-148 (1) to (3) | done | log: P-150, P-156 |
| P-148 (4) | done, but used wider | B3 |
| P-148 pending (a) | OPEN | A3 |
| P-148 pending (b) | done | P-205 |
| P-149 | done | file: three pins |
| P-150 | done | decided by P-151 |
| P-151 | replaced | P-154, P-158 |
| P-152 | record | |
| P-153 | done | file: `residual_arm.py:80`; B3 |
| P-154 | done | P-156 |
| P-155 | done | P-158 (stop) |
| P-156 | done | P-157 |
| P-157 | done | P-158 |
| P-158 | done | P-159 |
| P-159 | done | P-160 |
| P-160 | OPEN | offset fixed (P-163); re-validation A2 |
| P-161 | record | |
| P-162 | done | P-163 |
| P-163 | OPEN | A2 |
| P-164 (1) to (6) | done or without object | P-165, P-166 |
| P-164 (7) | OPEN | A2 |
| P-165 | done | P-166 |
| P-166 | done | (2) P-167; (3) P-168; file: G3 boxes left empty |
| P-167 | done | file: zero-torsion runs reported in `7c524a8f`, 13 minutes before the first D26 commit; the condition of P-168 was met |
| P-168 R-1, R-2, R-4, R-5 | done | D-6 wording in the candidate, line 1833; D-9 in `handoff.py:69` |
| P-168 R-3 | not due / due next | A3; ledger D31 kept up (PR3 report, section f) |
| P-169 | done | file: bands, stiffness, 0.55 mm |
| P-170 | done | file: `handoff.py:278-279` |
| P-171 | done | file: `a5_tau_win` 20 |
| P-172 | record | |
| P-173 | done | P-174 to P-178 |
| P-174 | done | file: seed guard |
| P-175 | done | P-176, P-177 |
| P-176 | done | file: 25 N/s; confirmed on fresh seeds, largest 20.9 (D26 README:992) |
| P-177 | done | file: `signals.py:86` |
| P-178 | done | P-179 to P-183 |
| P-179 | done | file: plans and records compared; each allowed new edge (ranks 1 to 4 and 7) ran in the development tours 28128 or 28129 and again in PR3 |
| P-180 | done | file: seed guard |
| P-181 | done | file: robot-signal stops; R2 58.5 mm |
| P-182 | done | file; rule widened by P-198 |
| P-183 D1, D4 to D8, D10, D11 | done | file |
| P-183 D2, D9 | replaced | P-211 |
| P-183 D3 | not due | search repeated before the freeze |
| P-184 | done | file: ranks 5, 6; watch and "A separated" in `seq_tour.py` |
| P-185 | done | file: 0.2 s from the last contact; records carry the fields |
| P-186 (1), (3), (4), (6) | done | file |
| P-186 (2) | not due | value at the freeze; 2.0 GB by the rule |
| P-186 (5) | done, with an exception | user's own terminal; for PR3 the user asked the assistant to launch (P-218) |
| P-187 #7 to #11, #13 to #18 | done | file, section 2.1 |
| P-187 #12 | replaced in part | P-211 (all c1); seeds unchanged |
| P-187 N-R3-1, -2, -5, -6, -8 | done or not due | in the code; revision 3 applied at the freeze |
| P-187 N-R3-3, -4, -9 | not due | freeze, scored run, scored report |
| P-187 N-R3-7 | **NOT DONE** | B7, optional |
| P-188 D-1, D-2, D-4, G-1, G-4, X-1, X-2, X-3, O-2 | done | file |
| P-188 D-3, D-5, D-6 | not due | after a pass of PR3; at the freeze; after a failed scored run |
| P-188 MEM, R3-79 | replaced | P-200, P-212 (5); P-193 (d) |
| P-189 | done | file |
| P-190 | done | file: `freeze_groups.py:42` |
| P-191 | done | file |
| P-192 | done | file; the recompile step is not due until the freeze |
| P-193 | done | (e) replaced by P-209 |
| P-194 | done | file: `seq_tour.py:146`, block trace |
| P-195 | done | file, section 2.1 |
| P-196 | done | P-207 |
| P-197 | done | file: `criteria.py`, `d42_online_failures` |
| P-198 | done | file; D45 stage 0 not due: before the freeze |
| P-199 | done | P-207; (3) not due |
| P-200 | done | file: README:101, NOTICE, `EXTRA_REST`; (2), (3) replaced by P-212 (5) |
| P-201 | done or not due | (1) file: 41 entries; (2), (3) after a pass of PR3 |
| P-202 | not due | (1) film after a pass; (2) at the freeze; (3) G6 draft; (4) not checked |
| P-203 | done, one gap | B1: PR2's own report file |
| P-204 | done or not due | (1) P-212 (6); (3) P-206; (2), (4) at the freeze and in G6 |
| P-205 | done | (3) later, by its own words |
| P-206 | not due | freeze; patch 09 present on `g4-freeze-r3` |
| P-207 | record | |
| P-208 (1) | due now | B2 |
| P-208 (2) | done | P-209 to P-212 |
| P-208 (3), (4) | done | log: branch `g4-optionA-dev` |
| P-209 | done | E4A, E7A present on `g4-freeze-r3`; replays B2 |
| P-210 | done, one gap | B1; (3) not due |
| P-211 (a) | done | file, all c1 |
| P-211 (b), (e) | not due | with a pass, at the freeze; the disclosure in PR3 reports is B1 |
| P-211 (c), (d) | record | |
| P-212 (1) to (4) | done | file: seed audit `fbd045c9`, merges `3aedaf7a`, `14eef7ac`, `53c4b7b4`, `5d1ad166`, `b1f8d200`, B01 `1c72db67`, launch files `612fa6c7` |
| P-212 (5), (6) | not due | acceptance of PR3 and the freeze |
| P-212 (7) | not due | when PR3 reports quote the operation rate |
| P-213 | not due | (2) at G7; (1) not checked |
| P-214 | done | in use since P-215 |
| P-215 | not due | G6 starts after a G4 pass and freeze |
| P-216 | done | file: specification line 5; (4) not due: freeze |
| P-217 | not due | freeze; SC1_01, SC1_02 present on `g4-freeze-r3` |
| P-218 | done, broken once | B11 |
