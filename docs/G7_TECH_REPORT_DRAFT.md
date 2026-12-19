# Rubiknetic technical report (G7 skeleton): contact-driven Rubik's cube manipulation by two simulated arms

> **DRAFT. Not for circulation, not for publication, not a G7 pass.** Skeleton of the project technical report that
> `docs/G7_PLAN_DRAFT.md:122-139` (§6) proposes and decision G7-8 (`docs/G7_PLAN_DRAFT.md:154`, still open) would
> adopt. Written 2026-12-19 on branch `g7-repro-guide` while the G4 round-2 pilot (PR2) was running. Sections for G1-G3
> are filled **only** from existing write-ups and records; sections for G4-G6 are placeholders that say what is
> pending. **No new claim, no new number, no simulation:** every number below is copied from a committed file and
> cited as `file:line` (line numbers at this branch's head when written; a cited write-up in turn cites its own
> primary record). The LaTeX paper (branch `paper-draft3`, local-only) is a separate document and is not used here.
>
> Labels as `CLAUDE.md`: `FACT` (read from a committed file, cited), `INFERENCE` (a reading of facts, cited to where it
> was made), `ASSUMPTION` (a modelling assumption stated in a pre-registration), `PROPOSAL` (not done or not decided).
> A sentence that summarises a cited file carries that file's label. Authors: [TO BE DECIDED BY THE PROJECT OWNER].

---

## 1. Summary

**What was shown (`FACT`, simulation only):**
- **G1, cube mechanism M7:** 204/204 pre-registered trials passed (`experiments/E7_scored_m7/G1_REPORT_M7.md:29`;
  `docs/writeup/G1_G2_DRAFT.md:237`); signed off PASS by the user on 2026-11-26 (`docs/DECISION_LOG.md:174`, P-95).
- **G2, two xArm7 arms turn the U layer:** 128/128 scored trials passed, including 100 turn trials with 360 moves
  (`experiments/E8_scored_g2/G2_REPORT.md:25`, `:86`; `docs/writeup/G1_G2_DRAFT.md:274`, `:281`); signed off PASS on
  2026-11-28 (`docs/DECISION_LOG.md:223`, P-144).
- **G3, residual RL on the G2 controller:** closed as a **neutral comparison**, not a checklist PASS; no RL policy
  was trained and evaluated on a qualifying region (`docs/DECISION_LOG.md:245`, P-166; `docs/G7_PLAN_DRAFT.md:32-33`).
- **G4-G6:** pending (sections 4.4-4.6).

**What was not shown (`FACT` unless marked):** no real robot or cube was used and nothing claims sim-to-real transfer
(`docs/writeup/G1_G2_DRAFT.md:3-6`); the G2 turns are U-family turns from one grasp (`docs/writeup/G1_G2_DRAFT.md:33-34`);
no RL arm exists for the G7 ablation item (`experiments/G7_ablations/EXISTING_EVIDENCE.md:25`, `:73-74`); no full
solve has been attempted (G6 pending).

---

## 2. System

### 2.1 Cube mechanism M7 (G1) (`FACT`, `docs/writeup/G1_G2_DRAFT.md:121-142`)
- 26 convex rigid cubies at 19 mm pitch on ball joints, piece gap 0.05 mm; layers rotate only through contact forces;
  no runtime constraint switch, no weld, no state write, checked by an edit audit on every trial (`:124-128`).
- Rounded edges R 2.5 mm, replacing a 45° 1.4 mm chamfer that caused a ~6° catch and one jam (`:129`).
- 48 point-dipole-equivalent 4×2 mm N35 magnets from precomputed near-field tables, applied as a passive force
  callback, validated regime near-pair tilt ≤ 5°, no collision geometry (`:130-134`), within the P-16 rule for passive
  internal mechanisms (`docs/writeup/G1_G2_SUMMARY.md:15-17`).
- MuJoCo implicitfast at 0.5 ms with `noslip_iterations = 10`; NoSlip is "a numerical choice, not a physical law"
  (`:135-138`).
- G1 turned layers with a test rig (pads plus a torque-limited actuator, clip 1 N·m), not a robot (`:139-140`).
- Independent cube-logic oracle: two implementations, 59 tests (`:141-142`).

### 2.2 Two-arm system and classical controller (G2) (`FACT`, `docs/writeup/G1_G2_DRAFT.md:144-181`)
- Two xArm7 1305+ models facing each other, arm B at (1.0, 0, 0) m yawed 180°, cube centre nominally at
  (0.5, 0, 0.30) m (`:148-150`); two Gripper G2 models at 20 N; arm A holds D and E with 30 × 30 × 4 mm pads (P-97), arm
  B grips U with the C1 fingertip 25 × 14 × 4 mm (P-107) (`:151-153`); pad friction μ 0.8 and 0.01 s contact time
  constant are `ASSUMPTION`s (`:154-155`).
- Controllers read only robot-side signals, never cube state; a test shows arm B's outputs are bit-identical when every
  cube joint state is scrambled (`:156-158`). Arm B joints 1-6: Cartesian impedance K_P 4000 N/m, D_P 60 N·s/m (`:160`);
  J7: a torque law rolling 1 s per quarter turn (`:162`).
- Wrist F/T guard: a modelled 6-axis sensor at 200 Hz with N(0, 0.01 N·m) noise (size, mass, noise `ASSUMPTION`s);
  the roll stops at |τ_z| > 1.0 N·m on two consecutive samples, or on a J7 stall rule (> 2° for 20 ms) (`:173-177`).
- Abstraction (`FACT`, P-134): the controller is torque-level, which the real xArm (position or velocity setpoints
  only) cannot run (`docs/writeup/G1_G2_DRAFT.md:447-449`).

### 2.3 Planner, regrasp and tour controller (G4)
> **PLACEHOLDER (G4 pending).** To be written from the G4 pre-registration revision 3 and the G4 report once G4 is
> scored and signed off. Pending: PR2 result (P-200 pass rule, `docs/DECISION_LOG.md:279`), freeze, scored run.

### 2.4 Perception (G5)
> **PLACEHOLDER (G5 pending).** G5 design work is on branch `g5-perception-kickoff` (`docs/G7_PLAN_DRAFT.md:82`); no
> G5 pre-registration is in force. Gate text: `docs/VALIDATION_PLAN.md:84-93`.

---

## 3. Evaluation protocol (`FACT`, `docs/writeup/G1_G2_DRAFT.md:183-227` unless cited otherwise)

- **Pre-registration before scored data:** G1 revision 4, G2 revision 7, each stating configuration, trials, seeds,
  criteria and verdict logic, and disclosing choices made after unscored rehearsal and pilots (`:185-189`).
- **Held-out seeds:** G1 17000-17739, G2 30000-30999, searched for prior use and unused before the scored run
  (`:190-191`).
- **Zero tolerance:** one failing scored trial means NOT PASSED; M5 failed at 203/204 on one rest of 0.560° against a
  0.5° limit (`:192-195`).
- **Review by AI reviewer sub-agents, not human peer review** (`:197-198`): G1 rounds 1-3 required changes, round 4
  ACCEPTABLE AS IS (`:199-201`); G2 rounds 1-4 required changes, round 5 the first ACCEPTABLE AS IS, 7 rounds in total
  (`:202-206`). No human expert has reviewed the pre-registrations, code or write-ups (`:455-456`).
- **Freeze and integrity machinery:** frozen-path refusal, immutable manifest, append-only start log and SHA-256
  ledger, atomic never-overwritten records, refusing resume, independent `analyze.py` (`:209-216`).
- **Self-checks:** G1 17/17 records with 0 differences (`:218-220`); G2 3/3 physics-identical, 63 tests passed with 0
  skipped at the freeze commit (`:221-224`).
- **Magnet activity check** (added after the defect of section 6.1): a G2 trial fails unless steps without a
  magnet-force evaluation are 0, and since revision 6 unless the step count equals simulated time / dt (`:225-227`).
- **Sign-off records:** gate id, date, approver, evidence paths, tolerances, verdict, risks, with a decision-log row
  (`docs/G7_PLAN_DRAFT.md:30-31`); G1 `docs/DECISION_LOG.md:174` (P-95), G2 `docs/DECISION_LOG.md:223` (P-144).
- **G4 additions** (run-state rule, kill-and-resume, counting rule): **PLACEHOLDER**, from the G4 pre-registration
  revision 3 once in force (P-199, P-200: `docs/DECISION_LOG.md:278-279`, "draft not in force").

---

## 4. Results per gate

### 4.1 G1: cube mechanism M7 (`FACT`; VALIDATED_RESULT, signed off P-95)

Run: one start at `2708ba4`, 6 workers, 9,789 s; seeds 17000-17739; 501 records plus 2 registered "not run"
(`docs/writeup/G1_G2_DRAFT.md:233-235`; `docs/DECISION_LOG.md:172`, P-93). **Verdict: PASS, 204/204 Option A trials**
(`docs/writeup/G1_G2_DRAFT.md:237`; `experiments/E7_scored_m7/G1_REPORT_M7.md:29`).

| E1-1 rest 60 s | E1-2 quarter | E1-3 half | E1-4 sequences | E1-5 offsets | E1-5s snap-back | E1-6a | E1-6b | E1-6c | E1-6t |
|---|---|---|---|---|---|---|---|---|---|
| 20/20 | 24/24 | 22/22 | 40/40 | 42/42 | 20/20 | 6/6 | 6/6 | 8/8 | 16/16 |

Source: `docs/writeup/G1_G2_DRAFT.md:239-241`. Energy and impulse accounting held on 1,376/1,376 moves; 0 slip events in
the 60 s rests; 0 integrity violations, 0 missing records (`:243-245`).

| Quantity (G1 scored) | Maximum | Limit | Source |
|---|---|---|---|
| Non-target drift | 0.761° | 1.0° | `docs/writeup/G1_G2_DRAFT.md:249`; `G1_REPORT_M7.md:42` |
| Penetration | 0.293 mm | 0.5 mm | `docs/writeup/G1_G2_DRAFT.md:250`; `G1_REPORT_M7.md:43` |
| Turn error | 0.372° | 2.0° | `docs/writeup/G1_G2_DRAFT.md:251`; `G1_REPORT_M7.md:44` |
| Rest rotation, 0-10 s | 0.0035° | 0.5° | `docs/writeup/G1_G2_DRAFT.md:252` |
| Turner torque | 0.191 N·m | clip 1.0 N·m | `docs/writeup/G1_G2_DRAFT.md:253` |

Reported beyond the verdict: without magnets the long sequences fail (E1-3 11/22, E1-4 22/40, E1-5s 8/20); at a
0.1 mm gap sexy6 failed; at 0.75 ms both sequences failed on penetration (`docs/writeup/G1_G2_DRAFT.md:258-261`;
`experiments/E7_scored_m7/G1_REPORT_M7.md:116`). Ablation view: section 5.

### 4.2 G2: two arms turn the U layer (`FACT`; VALIDATED_RESULT, signed off P-144)

Run: `run.py all --jobs 8` at manifest commit `a3e4c98`, frozen code `5aab69d`, one uninterrupted start, 138 records in
11,519 s (`docs/writeup/G1_G2_DRAFT.md:270-271`; `experiments/E8_scored_g2/G2_REPORT.md:78`; `docs/DECISION_LOG.md:222`,
P-143). **Verdict: PASS, 128/128** (`docs/writeup/G1_G2_DRAFT.md:274`).

| Battery | Result | Source |
|---|---|---|
| G2-1 holds | 20/20; core slip ≤ 0.16 mm, rotation ≤ 0.34° (limits 1 mm, 1°) | `docs/writeup/G1_G2_DRAFT.md:278` |
| Turn trials G2-2 … G2-4 | 100/100, 360 moves, 0 guard stops; Clopper-Pearson one-sided 95 % upper bound 3.0 % | `docs/writeup/G1_G2_DRAFT.md:281`; `G2_REPORT.md:86-87` |
| G2-7 negative cases | 8/8 detected; jam stops at 43.6° and 40.8° (window 20-50°) | `docs/writeup/G1_G2_DRAFT.md:282`; `G2_REPORT.md:90` |

| Quantity (scored turn trials) | Maximum | Limit | Source (`docs/writeup/G1_G2_DRAFT.md`) |
|---|---|---|---|
| Turn error | 0.414° | 2° | `:286` (also `G2_REPORT.md:94`) |
| Drift of other layers | 0.307° | 1° | `:287` |
| Cubie penetration | 0.144 mm | 0.5 mm | `:288` |
| F/T τ_z, any move | 0.503 N·m | 1.0 N·m stop | `:289` |
| Core slip per move / total | 0.260 / 0.656 mm | 1 / 2 mm | `:291` |
| Core rotation per move / total | 1.237° / 1.188° | 2° / 2° | `:292` |
| End misalignment | 1.064° | 4° | `:294` |
| Causality gap (force before motion) | min 2 steps (1.0 ms), median 24 | > 0 | `:296` |
| Magnets | 0 steps without force; near-pair tilt ≤ 2.32° | 0; ≤ 5° | `:298` |

Margins (`INFERENCE`, from the G2 report): the closest judged margin was the jam window, 43.6° = 87 % of the 50° bound
(6.4° headroom); every other judged quantity stayed at or below 63 % of its limit (`docs/writeup/G1_G2_DRAFT.md:315-318`;
`G2_REPORT.md:117`). Reported only: the G2-6 sensitivity screen (n = 1 each) and one offset trial failing the pre-t0
offset check at 3.23 mm > 3 mm with its moves passing (`docs/writeup/G1_G2_DRAFT.md:306-310`).

### 4.3 G3: residual RL (`FACT` unless marked; UNSCORED pilots; closed NEUTRAL, P-166)

- **Task with room for RL** (P-148): misaligned faces, 3 U-family moves per episode; B0 (the G2 controller) passed 24
  of 33 scored episodes (27 % fail), every failure excess core rotation (`docs/writeup/G3_DRAFT.md:22-28`).
- **Pilot 1** (SAC, one seed, 50k steps): paired deterministic evaluation on 33 seeds, B0 24/33, SAC 30k 12/33, SAC
  50k 7/33; 0 B0 failures fixed by either policy; McNemar p 4.9e-4 and 1.5e-5 (pilot only, not pre-registered)
  (`docs/writeup/G3_DRAFT.md:79-83`, `:92-93`).
- **Pilot 2** (fixes for the wrap bug, noise and release; 46,494 s wall): 22/33 vs B0 24/33, 0 B0 failures fixed; not
  Go under P-155/P-158 (`docs/writeup/G3_DRAFT.md:236`, `:269`, `:292`, `:381-382`).
- **Root cause of B0's failures** (`INFERENCE`, strong per the synthesis): a tilt of the held block in arm A's grip
  set at t0 by the grasp, outside what an arm-B setpoint residual can observe or move (`docs/writeup/G3_DRAFT.md:305-311`,
  `:376-380`).
- **Start rule B1c instead of RL** (P-162/P-163): paired 38/38 vs B0 33/38 on fresh seeds, exact McNemar p = 0.0625
  (`docs/DECISION_LOG.md:242`; `experiments/G7_ablations/EXISTING_EVIDENCE.md:94`).
- **No room for RL** (P-164-P-166): B1c 0/58 failures on S (two-sided 95 % upper bound 6.2 %,
  `experiments/G7_ablations/EXISTING_EVIDENCE.md:47`); the stress-region gates failed at 80 N (B1c 23/37 = 0.62 > 0.50)
  and at 57 N (3/32 = 0.094 < 0.10) (`docs/DECISION_LOG.md:244-245`). B1c failure rate by force 40 N 0/12, 57 N 3/32,
  80 N 29/49 (`docs/DECISION_LOG.md:245`).
- **Closure:** "CLOSED: NEUTRAL COMPARISON ... not a checklist PASS" (`docs/G7_PLAN_DRAFT.md:32-33`, quoting P-166);
  P-168 R-1 counts G3 as evaluated (neutral), the VALIDATION_PLAN G3 checklist stays unticked and RL moves into G4 with
  a qualification screen (`docs/DECISION_LOG.md:247`).
- Limits: one training seed per pilot, 33 paired starts, unscored pilot seeds, no B1 or B3 arm
  (`docs/writeup/G3_DRAFT.md:394-395`). §G3.8 of the G3 draft still holds a placeholder for the P-159 fresh-seed check
  (`docs/writeup/G3_DRAFT.md:371`); its result is in P-163 (`docs/DECISION_LOG.md:242`) and should replace the
  placeholder when the G3 draft is next revised (`PROPOSAL`).

### 4.4 G4: multi-move bimanual autonomy
> **PLACEHOLDER (pending).** Not scored. Known so far (`FACT`): the D10 pre-freeze pilot was recorded as a negative
> feasibility result, 2 of 6 smoke tours passed, with four safe stops (`docs/DECISION_LOG.md:272`, P-193); the round-2
> pilot of record PR2 (seeds from the fresh range 28151-28199, P-196, `docs/DECISION_LOG.md:275`) is judged by the P-200 (1)
> pass rule fixed before any PR2 result was read (`docs/DECISION_LOG.md:279`). Pending, in order: PR2 report and
> verdict, merges, D-3 fault smoke, freeze (pre-registration revision 3), scored run, G4 report, sign-off. To be filled
> only from the G4 report and its records.

### 4.5 G5: camera-derived estimation and recovery
> **PLACEHOLDER (pending).** No G5 pre-registration in force; gate text `docs/VALIDATION_PLAN.md:84-93`. To be filled
> from the G5 report.

### 4.6 G6: integrated full-cube solves
> **PLACEHOLDER (pending).** No G6 pre-registration in force; gate text `docs/VALIDATION_PLAN.md:94-103`; G6 compute per
> solve is estimated, not measured on a scored solve (section 7). To be filled from the G6 report.

---

## 5. Ablations (existing evidence; `experiments/G7_ablations/EXISTING_EVIDENCE.md`)

Recomputed from committed records, UNSCORED, none designed as a G7 ablation
(`experiments/G7_ablations/EXISTING_EVIDENCE.md:3-7`, `:17-19`). "Meets the G7 bar" = equal evaluation conditions,
seeds and confidence estimates (`:18`).

| # | Ablation | What the records show | Meets the G7 bar? | Source (`EXISTING_EVIDENCE.md`) |
|---|---|---|---|---|
| A1 | Residual RL "no room" | B1c 0/58 failures on S (CP upper 6.2 %); only stress cells reach 10 %; no D31 row passes R-3 | No: there is no RL arm | `:25`, `:43-55`, `:57-61` |
| A2 | B0 vs B1c | S fresh paired 33/38 vs 38/38, discordant 5/0, McNemar p = 0.0625; 0 discordant the other way in every row | Partly (n = 38, p > 0.05, unscored) | `:26`, `:94`, `:119` |
| A3 | Magnets on/off (G1) | 184/184 vs 143/184 paired, discordant 41/0, McNemar p = 9.1e-13; the cube was tuned with magnets | Yes for "this magnet-tuned cube needs its magnets" | `:27`, `:140`, `:145-147` |
| A4 | NoSlip on/off (G1 rests) | warm-up (off) 1/60 above 0.5° vs rest (on) 0/60; durations and order confounded | Partly; McNemar p = 1.0 at the criterion | `:28`, `:168`, `:172-181` |
| A5 | Timestep and piece gap | 0.75 ms fails both sequences on penetration; 0.1 mm gap fails sexy6 on drift | No: one seed per setting | `:29`, `:198-203`, `:205` |
| A7 | Pad torsional friction | 0 verdict changes of 14 at 0.009 m, 1 of 14 at 0 m (a marginal B0); B1c 5/5 at every value | Partly (n = 14, unscored) | `:30`, `:218-222` |

- A1 caveat: the D10 rerun of the D31 ledger has one row above 10 % (A->B handoffs 4/34 = 11.8 %, Wilson lower bound
  4.7 % < 5 %, 0 failures inside the residual's authority), on a superseded controller; R-3 should be re-run on PR2
  before "no room" is repeated for G4 (`INFERENCE`, `experiments/G7_ablations/EXISTING_EVIDENCE.md:65`, `:75-78`).
- Not answered by existing evidence: A6 rounded edges (chosen after rehearsal), A8 camera vs simulator state (needs
  G5), A9 contact feedback, A10 fingertip geometry, A11 planning cost, A12 recovery on/off, A13 hold c1 vs straddle
  (from G4 scored if run), A14 throughput vs concurrency (`docs/G7_PLAN_DRAFT.md:80`, `:82-88`).
- How the G7 ablation item is met is open (decision G7-1, `docs/G7_PLAN_DRAFT.md:147`); which evidence counts is
  open (G7-2, `:148`).

---

## 6. Negative and uncertain outcomes

### 6.1 The silent magnet defect (G2) (`FACT`, `docs/writeup/G1_G2_DRAFT.md:328-345`)
A helper used for arm B's pre-grasp IK model uninstalled the cube's passive magnet callback, which was never
reinstalled, so every two-arm trial up to pilot 3 ran without magnets (`:334-341`). Gains and several limits were
chosen on this magnet-free cube (`:342-343`). Nothing failed loudly: turns still succeeded, e.g. pilot P5 56/56
(`INFERENCE`, `:344-345`). The fourth G2 review round found it; it was fixed, a per-step magnet activity check was
added, and the preliminary tests were re-run with magnets, 144/144 passing (`docs/writeup/G1_G2_SUMMARY.md:54-61`).

### 6.2 Post-hoc choices and fragilities (G1)
The no-magnet, gap and timestep results of section 4.1; the cube's settings were chosen with magnets on
(`experiments/G7_ablations/EXISTING_EVIDENCE.md:145-147`); rounded edges were chosen after rehearsal results
(`docs/G7_PLAN_DRAFT.md:80`).

### 6.3 G3: RL did not beat the classical controller
Section 4.3. Two single-seed pilots made B0 worse (7/33) or did not match it (22/33), fixing no B0 failure
(`docs/writeup/G3_DRAFT.md:376-377`); a negative result for this residual on this task, not for RL on the cube in
general (`INFERENCE`, `:379-380`).

### 6.4 G4 pilots
> **PLACEHOLDER.** D10: 2 of 6 smoke tours passed, recorded as a negative feasibility result with root causes and a fix
> path (`docs/DECISION_LOG.md:272`, P-193). PR2 outcome and any RCA: pending (P-200, `docs/DECISION_LOG.md:279`).

### 6.5 Unvalidated assumptions and open items
- Pad friction μ 0.8, pad compliance, F/T sensor size/mass/noise are `ASSUMPTION`s (`docs/writeup/G1_G2_DRAFT.md:154-155`,
  `:175`).
- Open after both sign-offs: O-09 (real turning torque), O-10 (squeeze legality, screened to 50 N in G2), O-12 (G2 CAD
  licence); arm B's joint-limit margin of 19.1° is the tightest kinematic margin (`docs/writeup/G1_G2_DRAFT.md:450-454`).
- Whether a rebuilt robot model or magnet table reproduces the manifest hashes has not been checked
  (`docs/writeup/G1_G2_DRAFT.md:472-474`).
- Second-host bit identity of re-simulation: not tested (decision G7-9 open, `docs/G7_PLAN_DRAFT.md:155`).

---

## 7. Compute and CPU throughput (`FACT` from the cited files; CPU-only, no CUDA dependency: `docs/G7_PLAN_DRAFT.md:48`)

| Unit | Measured | Source |
|---|---|---|
| G1 full battery | 501 records in 9,789 s at `--jobs 6` | `docs/writeup/G1_G2_DRAFT.md:233-235` |
| M7 turning, one process | 645 raw steps/s, real-time factor 0.32 | `experiments/E7_scored_m7/G1_REPORT_M7.md:128`; `docs/writeup/G1_G2_DRAFT.md:264` |
| M7 turning, 16 processes | 6,010 aggregate steps/s (3.01) | `G1_REPORT_M7.md:133`; `docs/writeup/G1_G2_DRAFT.md:265` |
| G2 full battery | 138 records in 11,519 s at `--jobs 8` | `G2_REPORT.md:78` |
| G2 trial process | median real-time factor 0.043 with 8 workers | `G2_REPORT.md:114`; `docs/writeup/G1_G2_DRAFT.md:312` |
| Two-arm control step | 159 steps/s on one process; NoSlip about 80 % of the step; magnets about 16-20 % | `docs/writeup/G1_G2_DRAFT.md:323-325` |
| G3 SAC training | 0.829 transitions/s (pilot 2), about 12.9 h for 50k steps | `docs/writeup/G3_DRAFT.md:236`, `:400` |
| G4 six-move tour | RTF 0.082-0.085 quiet, 0.055-0.058 busy | `docs/G7_PLAN_DRAFT.md:102` |
| Full solve (G6), estimate | about 1,930 simulated s, 6.4 h quiet / 9.4 h busy, 1.0-1.5 GB | `docs/G7_PLAN_DRAFT.md:103` (estimate, not a measurement on a solve) |
| Verdict re-checks | verify_g1 85.7 s, 2,031 MB; verify_g2 14.7 s, 120 MB | `docs/REPRODUCE.md:93`, `:111` |

- `INFERENCE` (G1 report): the magnet force law costs about 40 % while turning (`docs/writeup/G1_G2_DRAFT.md:266`).
- Scaling disagreement of about 3× between records (D48 D-1) is unresolved (`docs/G7_PLAN_DRAFT.md:88`, `:153`).
- **PLACEHOLDER:** G4 scored, G5 and G6 costs from their reports.

---

## 8. Reproduction

- Environment: MuJoCo 4.0.1, Python 3.12.3, NumPy 2.5.4, SciPy 1.18.1, WSL Ubuntu 24.04 (`docs/writeup/G1_G2_DRAFT.md:460-464`);
  reader's guide and lock: `docs/REPRODUCE.md` §0-§1 (`docs/REPRODUCE.md:20-246`).
- Verdict re-checks from committed records without simulation: `tools/verify_g1.py`, `tools/verify_g2.py --no-artifacts`
  (`docs/REPRODUCE.md:71-127`).
- Generated inputs not in git (robot MJCF from BSD-3 sources, magnet tables) and how the runners treat committed
  results: `docs/writeup/G1_G2_DRAFT.md:466-494`.
- Scored commands, G1 frozen at `2708ba4` and G2 at `5aab69d`: `docs/writeup/G1_G2_DRAFT.md:496-500`.
- Gaps that block a clean-machine reproduction: `docs/REPRODUCE.md:515` onward; clean-environment test is open
  (decision G7-5, `docs/G7_PLAN_DRAFT.md:151`).
- **PLACEHOLDER:** `tools/verify_g4.py` etc., one per scored gate (decision G7-4, `docs/G7_PLAN_DRAFT.md:150`).

## 9. Licences and naming
> **PLACEHOLDER.** From `docs/THIRD_PARTY_LICENSES.md` and `docs/RELEASE_READINESS_2026-12-18.md` §1 (inventory and
> history audit) once the open release decisions are taken (`docs/G7_PLAN_DRAFT.md:49`, `:157-159`). "Rubik's Cube"
> is a trademark; the README disclaimer applies.

## 10. Related work and claim audit
> **PLACEHOLDER.** Phase 7 task 7; source `docs/research/PAPER_NOVELTY_SEARCH_2026-12-18.md`
> (`docs/G7_PLAN_DRAFT.md:139`). The G1/G2 related-work text is in `docs/writeup/G1_G2_DRAFT.md:68-118`; the claim
> audit for G4+ has not been done (`docs/G7_PLAN_DRAFT.md:50`).

---

## Appendix A. Pending items (what each placeholder waits for)

| Section | Waits for |
|---|---|
| 2.3, 3 (G4 additions), 4.4, 6.4, 7 (G4) | PR2 verdict (P-200), G4 freeze, scored run, G4 report and sign-off |
| 2.4, 4.5 | G5 pre-registration, scored run, report |
| 4.6, 7 (G6) | G6 pre-registration, scored solves, report |
| 5 (A8-A14) | G5/G6-era runs or G4 scored data; decisions G7-1, G7-2 |
| 8 (verifiers), 9, 10 | decisions G7-4, G7-5, the release decisions D1-D9, the claim audit |

Not done here: no fact-check of this draft; no edit to the cited write-ups, `docs/VALIDATION_PLAN.md`,
`docs/DECISION_LOG.md` or the specification; no simulation.
