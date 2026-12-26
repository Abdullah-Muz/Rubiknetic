# Rubiknetic technical report (G7 skeleton): contact-driven Rubik's cube manipulation by two simulated arms

> **Status note (2026-12-22, docs-status-sync):** the placeholders for "the user's scope decision" (status block, §4.4) and the heading "last allowed round" (§4.4.3) are out of date: PR2 failed 7/10 (P-207); P-209 raised the pre-freeze round cap to 3 and PR3 (10 fresh tours, c1 one-layer receives only, 10 of 10 to pass) is the final round (P-209 to P-212); the replays are deferred until after PR3. Kept as written until the next revision.

> **DRAFT. Not for circulation, not for publication, not a G7 pass.** Skeleton of the project technical report that
> `docs/G7_PLAN_DRAFT.md:122-139` (§6) proposes and decision G7-8 (`docs/G7_PLAN_DRAFT.md:154`, still open) would
> adopt. Written 2026-12-19 on branch `g7-repro-guide` while the G4 round-2 pilot (PR2) was running. Sections for G1-G3
> are filled **only** from existing write-ups and records. Section 4.4 (G4, unscored pilots and RCA) was added on
> 2026-12-20 on the same terms. The G5 and G6 sections are placeholders that say what is pending. **No new claim, no
> new number, no simulation:** every number below is copied from a committed file and cited as `file:line` (line
> numbers at this branch's head when written; a cited write-up in turn cites its own primary record). The LaTeX
> paper (branch `paper-draft3`, local-only) is a separate document and is not used here.
>
> **Status (2026-12-20):**
> - Sections for G1-G3 are filled from existing write-ups and records.
> - Section 4.4 (G4) is filled as a DRAFT with the D10 and PR2 pre-freeze pilots, the PR2 root-cause analysis
>   (development, unscored) and the G4 methods. G4 is **not scored and not passed**.
> - The PR2 final result (7 of 10 tours passed; the P-200 (1) verdict is FAIL) and the T1-T7 prediction results were
>   filled on 2026-12-20 (4.4.3-4.4.5). The replays and the user's scope decision are still placeholders.
> - Sections for G5 and G6 are placeholders.
> - Section 4.4 also cites `main` (`41e2d56`), branches `g4-pr2-rca` (`01ca1aa` and `baeb035`) and
>   `g4-launcher-fix`, and the D36 report of PR2 (read uncommitted; since committed on `main` in `c1a0584`,
>   byte-identical), each marked as such (source list at the top of 4.4). The carry-slip re-measure is cited from
>   development branch `g4-carry-path-fix` (`72c9527`).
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
- **G4, multi-move autonomy:** not scored and not passed. Both pre-freeze pilots are negative:
  - D10: 2 of 6 smoke tours passed (`docs/DECISION_LOG.md:272`, P-193);
  - PR2: 7 of 10 tours passed, so it fails its fixed 10-of-10 rule (P-200 (1)); the user looked at the first six
    results early (P-203). Sources in 4.4.3.

  A root-cause analysis on all ten tours exists (development, unscored, exploratory). The user's scope decision is
  open. See section 4.4.
- **G5-G6:** pending (sections 4.5-4.6).

**What was not shown (`FACT` unless marked):** no real robot or cube was used and nothing claims sim-to-real transfer
(`docs/writeup/G1_G2_DRAFT.md:3-6`); the G2 turns are U-family turns from one grasp (`docs/writeup/G1_G2_DRAFT.md:33-34`);
no RL arm exists for the G7 ablation item (`experiments/G7_ablations/EXISTING_EVIDENCE.md:25`, `:73-74`); no full
solve has been attempted (G6 pending).

---

## 2. System

### 2.1 Cube mechanism M7 (G1) (`FACT`, `docs/writeup/G1_G2_DRAFT.md:121-142`)
- 26 convex rigid cubies at 19 mm pitch, piece gap 0.05 mm, each retained at fixed radius about the cube centre: the
  8 corner and 12 edge cubies each on a ball joint at the centre, the 6 centre cubies each on a hinge about its face
  normal, none actuated (`FACT`, code: `src/rubiknetic/cube_physics/m1_model.py:186-194`, hinge at `:188-189` for a
  one-face cubie, ball at `:193` otherwise; M7 builds with `radial_preload = 0`, so the radial slide of `:195-201` is
  absent: `experiments/E5_scored_m5/run.py:97`, `experiments/D17_real_holder_m7/hold.py:93`). The cubies hang from a
  core body (`m1_model.py:262`) that is fixed to the world in the G1 rig (`:14-15`) and carries a free joint
  `core_free` in the arm scenes (`experiments/D18_two_arm_m7/two_arm.py:290-294`). The source text says "each on a ball
  joint at the cube centre" (`docs/writeup/G1_G2_DRAFT.md:124`); that is wrong for the six centres (correction
  proposed in `docs/POST_PR2_DOC_FIXES.md` §1; `docs/paper/main.tex:121-122` is already right).
- Layers rotate only through contact forces; no runtime constraint switch, no weld, no state write, checked by an edit
  audit on every trial (`docs/writeup/G1_G2_DRAFT.md:125-128`).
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
> scored and signed off. Pending: scope decision after the PR2 FAIL (P-200 (1), `docs/DECISION_LOG.md:279`; 4.4.3), freeze,
> scored run.
>
> The development-stage methods are summarised in section 4.4.1: planner, compiler, executor and audits, runner and
> second scorer.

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
  revision 3 once in force (P-199, P-200: `docs/DECISION_LOG.md:278-279`, "draft not in force"). The candidate text's
  rules, which are not in force, are summarised in section 4.4.1.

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
- **Records-only re-check** (`tools/verify_g3.py`, 2026-12-19; `FACT` from its run on the committed records,
  `docs/REPRODUCE.md:147-171`, `:488-508`): exit 0; all 53 documented numbers reproduced, none failed. The tool
  shares no code with the original G3 analysis and recounts from the per-episode records in `experiments/G3_env/`:
  B0 24/33 with the same 7 void starts in every arm (`b0_rate/results/`); pilot 1 12/33 at 30k and 7/33 at 50k, 0 fixed,
  12 and 17 broken, McNemar p 4.9e-4 and 1.5e-5 (`train/pilot1/eval_sac30k/`, `eval_sac50k/`); pilot 2 checkpoints
  18, 13, 11, 13 of 33 (`train/pilot2/eval_ck*/`); pilot 2 final 22/33, 0 fixed, 2 broken (50007, 50018), 9 both
  fail, p = 0.5 (`train/pilot2/eval_final/`); the P-155 rule gives **Stop**, as P-158 recorded. For the 165 pilot-2
  episodes the fail reasons were re-derived from G2's per-move flags and trial totals and matched. The 15 committed
  `summary.json` files equal the recount. Limits: B0 and pilot-1 pass/fail is G2's recorded classification (those
  records hold no per-move flags), checked for consistency only; G2's integrity, magnet and start checks are not in the
  G3 records; the policies were not re-evaluated (no simulation); B1c and the stress gates (P-162-P-166) are not
  covered.
- Limits: one training seed per pilot, 33 paired starts, unscored pilot seeds, no B1 or B3 arm
  (`docs/writeup/G3_DRAFT.md:394-395`). §G3.8 of the G3 draft still holds a placeholder for the P-159 fresh-seed check
  (`docs/writeup/G3_DRAFT.md:371`); its result is in P-163 (`docs/DECISION_LOG.md:242`) and should replace the
  placeholder when the G3 draft is next revised (`PROPOSAL`).

### 4.4 G4: multi-move bimanual autonomy (UNSCORED development and pre-freeze pilots only; G4 not scored, not passed)

> **DRAFT section, not for circulation (written 2026-12-20 on `g7-repro-guide`).** No G4 result is scored. No G4
> pre-registration is in force. Both pre-freeze pilots failed (D10 2 of 6, PR2 7 of 10). Nothing here says G4 passed or
> will pass. Sources and the commits they were read at:
> - this branch (`58a70de`): line numbers given as `file:line`;
> - `main` at `41e2d56`: written `main:file:line`; decision-log rows P-201 to P-206 exist only there;
> - branch `g4-pr2-rca` at `01ca1aa`: written `rca:file:line`; the files are `experiments/D51_pr2_rca/README.md`
>   (revision 1) and `REVIEW_RCA_INDEPENDENT.md` (review commit `0f71be6`);
> - branch `g4-launcher-fix`: `tools/run_logged.sh`.
>
> Added 2026-12-20, after `PILOT_DONE` (2026-12-20T06:18:48Z), for 4.4.3-4.4.5:
> - `d36:file:line`: the D36 report of PR2, `experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.md` in the
>   worktree of branch `g4-pr2-report` (HEAD `3399496`), generated 2026-12-20T06:20:19Z (`:8`). **Not committed on
>   any branch** when read (untracked file). SHA-256 `b3ee138decd88b49…` (`.md`) and `25fffdc672720ca3…`
>   (`.json`, the hash the filled brief also records, `rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:3`). Since then
>   committed on `main` in `c1a0584` as `experiments/D36_pilot_report/results/pr2_pilot_final.md`; the committed
>   `.md` has the same SHA-256 (`b3ee138d…34ef`, checked 2026-12-20), so every `d36:` line number holds for it.
> - carry-slip re-measure: development branch `g4-carry-path-fix` at `72c9527`,
>   `experiments/D36_pilot_report/out_pr2_carry_remeasure/` (not on `main`).
> - `rca10:file:line`: branch `g4-pr2-rca` at `baeb035` (2026-12-20 16:26Z): the offline RCA re-run on all ten
>   tours `experiments/D51_pr2_rca_t10/` and the mechanically filled brief `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md`;
>   the prediction texts in `experiments/D51_pr2_rca/README.md` at the same commit.
> - File modification times of the ten PR2 records, read with `stat` on 2026-12-20 for the X9 disclosure only
>   (metadata, no record opened; not in any commit).
>
> **Not read:** the contents of `experiments/E9_scored_g4/pilot_r2/`. PR2 numbers come from the decision log, the
> `main` README, the D36 report and the RCA.

#### 4.4.1 Methods (`FACT` from the cited files unless labelled; nothing in this subsection is a result)

**Planner** (`experiments/D28_g4_planner/README.md:3-6`). It works over D22's checked grasp graph:
- a move is a zero-cost step from any state where its face can be turned;
- handoffs, then reorients, are the costs, compared in that order;
- the check is static only: end poses, approaches and sweeps are collision-checked, reorient paths are not, and
  there are no dynamics.

Results (`:16-30`):
- 1,000 random sequences at each of lengths 6, 8 and 10 were all plannable;
- a six-move plan needs 11.65 handoffs on average, about 2 per move;
- reason: only arm A holds for a turn and only arm B turns, so presenting another face needs A -> B -> A (`:28-30`).

The allowed edge set grew in steps:
- step 3a: the 12 edges already run plus 8 new edges, 1000/1000 coverage at k = 8 (`:43-68`);
- edges 5 and 6 were excluded later (`experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md:555-557`):
  - edge 5 for core rotation of 1.973° and 1.975° against 2.0° (`experiments/D28_g4_planner/README.md:138-140`);
  - edge 6 for arm-stand contact in 4 of 6 runs (`:277-284`);
- a carry stand gate of 10 mm also removes rank 8 (`PREREG_REV3_CANDIDATE.md:558-567`).

On the scored draws 533000-533999 the resulting set plans 1000/1000 draws, with 17.26 handoffs and 5.22 reorients
per draw on average (`:568-575`).

**Compiler** (`experiments/D28_g4_planner/README.md:70-106`). `compile.py` turns a plan into executable ops: turn,
B receive, A receive and carry. Its thresholds are 15 mm for transits and 10 mm for carries, as the compiler measures
them. Its measurement found every collision tried (189 of 189) but can overstate a gap. Measured again, 13 of the 221
transits in the 28 pilot plans lie below the limit at one or both of the two grip depths, 4 of 205 at the grip depth flown; the
smallest has 10.3 mm, none touches (P-239). These gaps include a hull around each finger that the simulation does not
have; without it three remain below the limit, at 13.4 mm.
- A greedy compiler compiled 36 of 100 plans.
- A depth-first search over A's IK branches with unwound ±2π joint variants compiled 100/100 (`:90-102`).
- A later continuity rule (P1, P-195, `docs/DECISION_LOG.md:274`) makes a compile fail if any op starts more than
  0.2 rad, on any joint, from where the previous op ended. This was added after the D10 wrap defect (4.4.2).

**Executor and its audits:**
- `seq_tour.py` executes the compiled ops (`experiments/D28_g4_planner/README.md:76`).
- Online stops use robot signals only:
  - `jam_stop` (F/T τz or J7 stall), R2 and A7d;
  - the A2/I1 receive check, with one retry per handoff and three per tour (`:148-153`);
  - since P-195, the P2 start guard and the P4 carry-loss rule (`docs/DECISION_LOG.md:274`).
- The cube-logic oracle and the G2 per-move checks are **audit only**. An audit failure the controller did not act
  on is logged in `missed_detections` (`rca:README.md:166-176`).
- A control-flow independence check corrupts every audit reader. The control hash stayed identical on all 193,262
  physics steps, and all 7 online decisions were equal (`experiments/D28_g4_planner/README.md:188-195`, `:318-321`).
- Development evidence:
  - 5/5 development faults were handled as designed (`:197-212`);
  - in a 10-tour fault pilot, 8 tours passed and 2 failed: a carry touched the stand, and a drop was missed. Both
    led to P-184 changes, and the reruns pass (`:267-321`).
  - All of this is development evidence, not a scored result (`:210-212`).

**Scored runner and integrity checks** (`experiments/E9_scored_g4/`; as specified in
`PREREG_REV3_CANDIDATE.md:1055-1292`):
- *Runner:* `run.py` runs one tour per spawned process, one tour at a time (`:1111-1121`).
  - It refuses to start below `min_free_mem_gb`.
  - It allows at most 5 resumes (6 starts); a run still INCOMPLETE after that is NOT PASSED (`:1119`).
  - It keeps an append-only `STARTS.txt` with a SHA-256 chain, and a ledger of record and array hashes.
  - On resume it reconciles orphans; in-flight files move to `_interrupted/`.
- *Verdict:* `verdict.py` runs `integrity.py` twice. If the two runs disagree there is no verdict (`:1217-1235`).
- *Criteria:* `criteria.py` is the only verdict path. It imports nothing from the executor, holds its own copies of
  the limits and recomputes every criterion from raw record values (`:1236-1260`).
- *Re-run:* trials 33000 and 33001 are re-run after the scored run; any bitwise difference makes the run INVALID
  (`:1261-1262`, `:1217-1235`).

**Criteria and design in the candidate text** (`PROPOSAL` until applied; `:777-999`):
- A tour passes only if every check applies, with zero tolerance (`:779`). The checks cover:
  - integrity (`:781-814`): edit audit, model audit, magnets counted per step;
  - every turn (`:816-828`): the oracle, turn error ≤ 2°, drift ≤ 1°, core slip ≤ 1 mm, core rotation in A's grip
    ≤ 2.0°;
  - every handoff (`:839-906`): support continuity, no judged contact, no SAFE_STOP in a clean tour, and pose
    change ≤ 1 mm / 2°;
  - tour level (`:908-920`) and fault tours S1-S6 (`:922-957`).
- PASS needs every scored trial to pass (`:982`). A smoke run is never a G4 verdict (`:987-988`).
- Scored design (`:726-735`, `:643-648`):
  - 20 clean tours on seeds 33000-33019, 10 c1 and 10 straddle by seed parity;
  - 10 fault tours (TF1-TF5, two each) on 33500-33509;
  - 0/20 gives a one-sided 95 % upper bound of 13.9 % on the per-tour failure rate (`:1028-1037`).
- `INFERENCE` (the candidate's own figures): with independent tours, P(PASS) over 30 tours = (1 - p)^30, which is
  0.40 at p = 3 % (`:1039-1041`).
- After a scored NOT PASSED: it is the G4 result, kept as a negative result; any re-attempt needs a new revision and
  fresh seeds (`:1042-1048`).

**Pre-registration status.** `PREREG_REV3_CANDIDATE.md` is the **candidate** text of revision 3, written by static
reading only (`:3-9`).
- It was last updated 2026-12-18, for P-192 and P-194 to P-198 (`:33-46`).
- It does not yet fold in P-199 or P-200 (0 mentions).
- It is applied over the draft only after the pilot of record closes with run state COMPLETE (`:47-50`).
- The decision-log rows say "draft not in force" (`docs/DECISION_LOG.md:278-279`).
- `FACT`: **no G4 pre-registration is in force**, and no scored G4 run exists.

**Second scorer** (`tools/verify_g4.py`, added `24a4f3b`; docstring `:1-70`). A records-only re-judge.
- It shares no judging code with `criteria.py`, `verdict.py` or `integrity.py` (`:4-11`).
- It re-implements §5.1-§5.5 and §8 from the candidate text, plus the run-level checks (`:13-49`).
- Its result on the D10 records is in 4.4.2.
- Since then, an independent review of the reason-mapping patch has found three pre-existing disagreements (F1-F3)
  between `verify_g4.py` and `criteria.py`. They are being fixed on branch `g7-verify-fixes`
  (`main:docs/DECISION_LOG.md:285`, P-206).
- `INFERENCE`: until those fixes land and are re-run, the 6-of-6 agreement below holds for the D10 records only. It
  is not a general equivalence of the two scorers.

#### 4.4.2 Round-1 pre-freeze pilot D10 (UNSCORED smoke; negative feasibility result; `FACT`, P-193, `docs/DECISION_LOG.md:272`)

Six smoke tours on seeds 28145-28150, run code `e3fa63b`, records `e522e44`. Run state COMPLETE.
- **Smoke verdict: NOT PASSED, 2 of 6 tours passed** (s28145, s28146).
- Four safe stops:
  - three A7d "drop suspected" stops at A->B handoffs (s28147 k13, s28148 k7, s28150 k5);
  - one cube loss in a carry (s28149 carry 3, then "A2/I1 failed").
- What held:
  - D8 pose: 60 judged handoffs passed, max 0.330 mm / 0.534°;
  - 24/24 turns matched the oracle;
  - the kill-and-resume worked (an orphan was reconciled, nothing was re-run).
- Disclosed:
  - a rank-8 carry touched the stand in 1 of 3 executions;
  - the carry RCA trigger fired once (s28149, 11.0 mm, the cube on the floor).

**RCA (D40, read-only; P-193):**
1. *The three A7d stops were false positives.* B held the cube, at about 19 N per pad. In the A-from-above
   receive, A's opening pads still pressed about 3 N at the separation point and dragged the cube up into B.
   - The D41 replays were bit-identical to the records.
   - In them, A's tangential pad force explains 104-105 % of the dip (`docs/DECISION_LOG.md:277`, P-198).
2. *The carry loss was a compiler defect.* A 2π joint-3 wrap mismatch was executed with no start-continuity check
   and no speed limit: 360° in 0.167 s. About 13 % of compiled plans contained the mismatch.

P-193 states that no physics, magnet, grasp or threshold change occurred.

**Fixes approved for round 2** (`docs/DECISION_LOG.md:273-277`):
- P1 compiler continuity, P2 start guard and carry speed caps, P4 carry-loss and A-empty rules (P-195);
- memory fixes F1/F2, accepted only under a bit-identical regression (P-194);
- D42 fields required in scored records (P-197);
- the A7d decision C2c, which re-checks a reversed or rising window and has a 0.6 s fail-safe (P-198). Offline:
  0/193 clean false positives and 5/6 recorded drops detected. Disclosed gap: partial-load drops are still missed.

**Decided with the D10 result (P-193):**
- the D10 result is kept and not re-judged;
- its seeds become development data;
- at most **2** fix-and-re-pilot rounds are allowed before the freeze (P-193 (e)).

The `main` README summarises the same result and causes in plain language (`main:README.md:162-183`).

**Records-only re-judge of the D10 development records** (`tools/verify_g4.py`, 2026-12-19). `FACT` from its run
(`docs/REPRODUCE.md:202-228`, `:597-620`). **D10 development records only; scored G4 not yet run; a smoke run is never
a G4 verdict.**
- Exit 0. On the six D10 records (`experiments/E9_scored_g4/pilot_d10/run/results/`) the run-level checks are OK,
  including the kill-and-resume evidence (one orphan logged and reconciled at start 2).
- 2 of 6 tours pass (s28145, s28146), as P-193 recorded (`docs/DECISION_LOG.md:272`).
- s28147, s28148 and s28150 stop on A7d "drop suspected", and s28149 on "A2/I1 failed" after the carry-3 loss.
- Each failing tour fails first on `5.1 ops-recorded` (reason `OTHER`, Appendix A). Its other failing criteria
  include:
  - the stand contact of s28147 (`5.3 contacts`);
  - the A7d drops (`5.3 A7d-drop`);
  - s28149's unsupported carry phases (`5.3 support`).
- D8 pose change: 60 handoffs within 1 mm / 2°, maximum 0.330 mm / 0.534°, as P-193.
- Agreement with criteria.py's output on the same records, run in a separate process: 6 of 6 tours agree on
  pass/fail, reason, first failing criterion and the set of failing criterion ids.
- Not re-implemented (`docs/REPRODUCE.md:622-629`):
  - P4 carry-loss samples, the I1 witness, carry displacement (report only) and the §7.6 re-run;
  - fault-tour checks, which have no runner fault record to run on yet.

#### 4.4.3 Round-2 pre-freeze pilot PR2 (UNSCORED; pilot of record; last allowed round)

**Design** (P-196, `docs/DECISION_LOG.md:275`):
- fresh seeds 28151-28160, with a static E_z top-up of 28161/28162 only if the ten plans hold fewer than 15 E_z
  releases;
- holds by seed parity;
- plans compiled with the merged compiler and checked by `pilot_r2/check_plans.py`;
- the deliberate kill-and-resume is repeated.

PR2 ran at commit `2276c24` (`rca:README.md:355`, `:437`).

**Rule fixed before any PR2 result was read** (`FACT`):
- **P-199 (1)** (`docs/DECISION_LOG.md:278`, 2026-12-18): every tour that runs counts, including any top-up seed.
- **P-199 (2):** if round 2 fails, no third round follows automatically. A root-cause analysis is done, and the next
  step returns to the user as a scope decision.
- **P-200 (1)** (`docs/DECISION_LOG.md:279`, 2026-12-18): PR2 passes only if
  - every tour that runs passes the G4 criteria with zero tolerance;
  - the run state is COMPLETE;
  - the kill-and-resume check and D8 do not fail.
- P-200 was recorded when the first record existed but had not been opened.
- P-202 (1) (`main:docs/DECISION_LOG.md:281`): accept the P-200 verdict as the rule gives it.

**Early look at 6 of 10** (`FACT`, P-203, `main:docs/DECISION_LOG.md:282`). At about 21:35 UTC on 2026-12-19, with 6
of 10 records written and tour 7 running, **the user chose to see the interim results**. This was after being told
of the risk of reacting mid-run.

Commitments recorded before reading:
- the pilot is not stopped, changed, extended or re-seeded;
- the P-200 verdict is taken only on all 10 records;
- every later report of PR2 must state that interim results were seen at 6 of 10. This section does so.

**Interim counts (`FACT`, six records s28151-s28156; not from P-203, see the note below):**
- 4 of 6 tours passed (`main:README.md:184-188`);
- by hold, c1 passed 3/3 and straddle 1/3; the Fisher one-sided p is 0.20 and the 95 % CI for the tour pass rate is
  0.22-0.96 (`rca:README.md:315-318`).

The two failures (`rca:README.md:64-82`, `:211-225`, `:299-311`):
- **s28151 (straddle).** Turn t18, a +y half turn, ran to the correct final state. It exceeded two limits:
  - core rotation in A's grip **2.195°** against 2.0°;
  - non-target drift **1.391°** against 1.0°.
  - No robot signal came near a stop limit (F/T 60 % of FT_STOP), so no online rule could catch it (`:166-176`).
- **s28153 (straddle).**
  - Turn t2 (R') had core rotation **2.155°**, which already fails the tour.
  - At handoff k7, B's A2 closure was 56.255 mm, then 56.222 mm on the retry, against the band [54.68, 56.18] mm.
    The result was SAFE_STOP "A2/I1 failed", state KNOWN.

**Consequence:** "PR2 cannot pass under P-200", as recorded in P-204 (`main:docs/DECISION_LOG.md:283`). "The P-200
verdict for PR2 is FAIL whatever tours 7-10 show" (`rca:README.md:385`).

Note on sources (`FACT`): the P-203 row records the decision to look, not the counts. The 4/2 split appears in the
`main` README and the RCA, and "cannot pass" in P-204.

**Final result, all 10 records** (`FACT` from the D36 report, `d36:`, unless labelled; UNSCORED; a smoke verdict is
never a G4 verdict, `d36:17`, `:20`):
- **Run state COMPLETE**: 10 of 10 records, all ledgered, `PILOT_DONE` present (`d36:3`, `:9`); `PILOT_DONE` written
  2026-12-20T06:18:48Z (`d36:79`).
- **Seeds:** exactly 28151-28160; the top-up seeds 28161/28162 did not run, so the core figures equal the all-tour
  figures (`d36:11`, `:233`).
- **Tours passed: 7 of 10** (verdict code; `d36:26-35`, `:234`). Smoke verdict NOT PASSED, integrity holds, 2 starts
  (`d36:17`). Exact 95 % interval for the tour failure rate 0.067-0.652 (`d36:234`).
- **By hold** (`d36:232`, `:239-248`): c1 **5 of 5**, straddle **2 of 5**. All three failures are straddle tours.
- **The three failing tours, with the failures in the order the report lists them** (`d36:37-55`):
  - **s28151** (straddle): t18 D2 drift **1.391°** > 1.0° and core rotation **2.195°** > 2.0°; logged as a missed
    detection. All 32 ops ran and the final state was the expected one (`d36:216`).
  - **s28153** (straddle): first listed `5.1 ops-recorded`, the SAFE_STOP "A2/I1 failed" at handoff k7 (op 11,
    state KNOWN), which no fault rule allows in a clean tour; also t2 R' core rotation **2.155°** > 2.0°, the
    retry not followed by a passing attempt, and 11 of 30 ops (6 of 18 handoffs) completed.
  - **s28157** (straddle): t8 L2 core rotation **2.263°** > 2.0°; logged as a missed detection. All 26 ops ran and
    the final state was the expected one (`d36:222`).
- **Oracle:** 56 of 56 turns matched the cube-logic oracle; 1 SAFE_STOP; 0 harness exceptions, 0 void records
  (`d36:212`).
- **Per operation** (`INFERENCE`: report definitions, ops within a tour correlated, `d36:284`): tour-ending failures
  1 of 255 operations (exact 95 % interval 0-0.022), turns 0/56, carries 0/50, B receives 1/75 (`d36:234`). With
  limit excesses on completed turns counted as failures (the G6 note's definition), **4 of 265 = 1.51 %**
  (0.41-3.82 %): c1 0/141, straddle 4/124 (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:137-139`). D10 had
  6/116 = 5.2 % on that definition (`main:docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md:26`).
- **Margins** (`FACT`, `rca10:experiments/D51_pr2_rca_t10/results/summary.json:4-13`): over the 56 turns, core
  rotation mean 0.88°, maximum 2.263°; 3 turns over the 2.0° limit and 9 over 75 % of it.
- **Kill-and-resume: PASS**, all ten checks (`d36:253-263`). Start 1 stopped by `--stop-after 1` (exit 3) after
  writing exactly one record, s28151; start 2 reconciled it without re-running it, the ledger SHA equals the record,
  and start 2 wrote the other nine and exited 0 (`d36:62-78`).
- **D8 per-handoff pose (judged): PASS** on 148 judged handoffs, 0 FAIL, 0 not checkable; maximum **0.343 mm /
  0.596°** against 1 mm / 2° (`d36:57`).
- **Resources:** peak RSS 727 MB at most; the recorded rule gives **`min_free_mem_gb` = 2.0 GB** (P-186 (2), P-188
  MEM a); total wall time 22.70 h (`d36:96-97`). No tour waited for memory (`d36:101`).
- **Drop rule C2c:** 74 releases decided, 3 re-checks (all E_z, all ok at 0.30 s), 0 drops, 0 fail-safe stops; carry
  rules: 50 carries, 0 start-guard shifts or stops, 0 carry-rule fires, 0 "A empty" stops (`d36:234`, `:285`).
- **Stand contact:** 0 robot-stand contacts in 50 executed carries; the excluded rank-8 carry was not executed
  (`d36:105`, `:163-164`).
- **Not measured in this report** (`FACT`, `d36:168-175`): section e (carry slip, the pre-registered RCA trigger)
  raised a `ValueError` for every one of the 10 records (the record path lies outside the report's worktree), so its
  "RCA required for 0 of 0 carries" is **not** a measured zero. The filled brief reads it as "row 7 n_rca_required 0
  (a finding)" (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:114`, `:141`); `INFERENCE`: that reading needs the
  section re-run before it is used.
- **Carry slip, re-measured** (`FACT`, development branch `g4-carry-path-fix` at `72c9527`,
  `experiments/D36_pilot_report/out_pr2_carry_remeasure/README.md:36-52`; not on `main`): the D36 report was re-run
  on the committed PR2 records with the unedited (frozen) `carry_slip.py` loaded from the checkout that holds the
  records; no code changed, no simulation. 50 carries, 0 errors; D31 carry displacement max **1.830 mm** (s28157
  carry 3); static drift after a carry max **0.053 mm**; **0 of 50** carries over the 0.10 mm RCA trigger
  (`n_rca_required` 0). Both maxima are slightly above the D32 references (1.826 mm, 0.043 mm), which have no
  pre-registered limit other than the trigger (`:50-52`). Sections a-d and f-h equal the committed report except
  timestamps, runtimes, peak RSS and output paths (`:54-59`). `INFERENCE`: the filled brief's "n_rca_required 0" now
  holds as a measurement, on development-branch evidence.

**P-200 (1) verdict: FAIL.** `FACT`: the rule needs every tour to pass (`docs/DECISION_LOG.md:279`); 3 of 10 failed.
The filled brief's mechanical reading of the rule's rows gives FAIL (rows 2, 3 and 4 do not hold; run state, the
kill-and-resume check and D8 do) (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:112-114`, `:141`). The user confirmed
the FAIL on 2026-12-20, recorded as **P-207** (`main:docs/DECISION_LOG.md:286`, commit `c51348c`: "PR2 ... result
recorded: FAIL, 7 of 10 ... User confirmed the verdict 2026-12-20").

**Tours 1-6 against the early look:** the six first tours have the same results as reported at 6 of 10
(`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:135`).

**Independent re-judge** (`FACT`, record committed on this branch at `6a0f764`,
`experiments/D50_verify_g4/pr2_rejudge/`): `tools/verify_g4.py` re-judged the 10 PR2 records from the records only
(no simulation) and agreed with criteria.py's output, made in a separate process, on 10 of 10 tours (pass, reason,
first failing criterion, criterion-id set) (`experiments/D50_verify_g4/pr2_rejudge/verify_g4_stdout.txt:34`); its own
status is 7 of 10 passes, NOT PASSED as a smoke run (`:32`), run-level checks OK (`:9`), exit 0. The first re-judge
ran on 2026-12-20 06:22 UTC and printed to the terminal only; its script and criteria dump are kept verbatim, and a
re-run at 17:01 UTC kept the stdout, with a dump byte-identical to the first (`.../pr2_rejudge/README.md`). Git checks
were skipped (`--skip-git-check`).

**X9 record-timing disclosure** (pre-stated at `rca10:experiments/D51_pr2_rca/README.md:524-531`; `FACT` from file
modification times, see the source list; `ASSUMPTION`: a record's mtime is the time it was written, as the runner
writes each record once):

| Record | mtime (UTC) | Before or after the predictions |
|---|---|---|
| s28157 (tour 7) | 2026-12-19 22:07:32 | 9 min **after** T1-T4 (`515dda3`, 21:58:33Z); 1 h 35 min **before** T5-T7 (`c770783`, 23:42:06Z) |
| s28158 | 2026-12-20 01:35:49 | after T5-T7; before the T5-T7 readings (`658833e`, 03:13:11Z) |
| s28159 | 2026-12-20 04:00:03 | after the readings |
| s28160 | 2026-12-20 06:18:46 | after the readings |

`INFERENCE`: T1-T4 were committed before any of tours 7-10 had a record. T5-T7 were committed when tour 7's record
existed, and their readings when tours 7 and 8 existed; for those the protection is procedural only (the records
were not read; review F7, `rca:REVIEW_RCA_INDEPENDENT.md:176-187`).

#### 4.4.4 Root-cause analysis of the PR2 failures (D51; development, UNSCORED, exploratory; revision 1 on six tours, re-run on ten)

**Scope of the analysis:**
- Revision 1 (below, up to the predictions) was written from the first six tours. On 2026-12-20 the same analysis
  was re-run offline on all ten records, records only, with no simulation (`FACT`,
  `rca10:experiments/D51_pr2_rca_t10/RUN_INFO.txt:1-4`); its outputs are the prediction outcomes and the ten-tour
  numbers further down.
- Records only. No simulation, replay or compile ran, and nothing under `pilot_r2/` was written. The six records'
  SHA-256 hashes are unchanged (`rca:README.md:1-11`).
- Every statistical test was chosen after the results were seen (`:19`).
- An independent review (an AI assistant, not a human expert; `REVIEW_RCA_INDEPENDENT.md`) reproduced the tables
  byte for byte, apart from line endings. Its findings led to revision 1 (`rca:README.md:21-46`;
  `rca:REVIEW_RCA_INDEPENDENT.md:17-31`).

**Correction of the first analysis: a statistical artefact, not evidence** (`FACT`, review F1,
`rca:REVIEW_RCA_INDEPENDENT.md:56-75`; `rca:README.md:30-34`). The first version rated cause 1 "moderate-strong" on
three correlations: corr(z0, dz) = -0.63, corr(y0, dy) = -0.88 and corr(|dz|, drift) = 0.75.
- corr(x0, x1 - x0) is negative under almost any model, a regression-to-the-mean effect. If z1 were independent of
  z0 it would be **-0.78**, and the observed -0.63 is *less* negative than that.
- In fact corr(z0, z1) = +0.92 with slope 0.75: offsets mostly **persist** through a turn.
- corr(|dz|, drift) is close to a definition, because drift is measured in the core's frame.

The rating was withdrawn.

**Further corrections from the review:**
- *F2* (`:77-96`): a pure re-seat cannot exceed 2° in either failure, because the starting offsets were 1.58° and
  1.41°.
  - t18 ended as far from square as it started (1.58° → 1.55°).
  - The G4 scope brief's wording, that the core "snaps back towards square", is contradicted for t18.
  - The first README's "re-seated the core about the face axis, by roughly the inherited offset" holds only for the
    face-axis component (`:94-95`).
- *F3* (`:97-119`): move class explains R² 0.31 of core rotation; |z0| explains 0.007.
- *F4* (`:121-128`): PR2's higher mean core rotation (2.7× G2's) is partly a move-mix effect. It is not evidence
  that offsets grew.

**Revised cause ranking** (`rca:README.md:364-379`). `INFERENCE` unless marked; no cause is established.

| Rank | Cause | Status in revision 1 |
|---|---|---|
| 1 | (id 1) Inherited cube-orientation offsets about the pad normals, carried through handoffs and partly re-seated in turns | A contributor in both core-rotation failures and the main explanation for t2. **Not enough by itself to exceed 2° in either.** Moderate for +x prime turns (within-class corr 0.96, n = 11), weak for ±y half turns (corr 0.02, n = 13) |
| 2 | (id 5, new) Move type: ±y half turns rotate the core more (1.10° mean against 0.49° for quarter turns), independently of the offset's size | **Plausible.** For t18 about as consistent with the records as cause 1: t18 ≈ a 1.81° face-axis re-seat combined with a 1.24° pad-normal rotation, √(1.81² + 1.24²) = 2.19° (`rca:README.md:146-153`) |
| 3 | (id 2) A2 band never calibrated for straddle grips (+0.56 mm shift, `FACT`), plus the inherited 1.6° cube-in-A offset at k7 (cause-1 class) | Linked to cause 1. The B-versus-A roll mismatch at k7 was ordinary (z = +0.74); the tail was the inherited offset (z = -2.55) (`rca:REVIEW_RCA_INDEPENDENT.md:130-155`). Did not change s28153's result, because t2 had already failed it |
| 4 | (id 3) Limits calibrated outside the tour regime; drift ≈ 0.63·\|dz\| + 0.2° mostly re-measures core motion | Plausible. Changing a limit or a definition now would be post hoc (`rca:README.md:198-209`) |
| 5 | (id 4) Turn torque on t18's edge | Weak: over 56 turns, corr(FT τz, core rotation) = -0.08 |

- Not ranked: numerical sensitivity, which can be neither supported nor excluded (check X6).
- "This week's fixes caused it" is not supported: D10, before the fixes, shows the same patterns
  (`rca:README.md:344-362`; `rca:REVIEW_RCA_INDEPENDENT.md:43-46`).

**Still hypotheses** (`INFERENCE` or `PROPOSAL`; nothing below has been run):
- whether the A-held layers rotated relative to each other (replay Q1, P1b);
- whether part of the "offset" is play between the core and the cubies (`rca:README.md:157-159`);
- the straddle mechanism, which predicts "rigid" in replay Q2 ("twist" would refute it; `:293-296`);
- cause 1 against cause 5 on t18 (X4: the core squared in A's grip; `:546`).

The replays Q1, Q2, Q2c, Q1c and the variants X4-X7 are prepared and **NOT RUN** (`rca:README.md:421-549`).

**Advance predictions and their outcomes.** `FACT` that they were stated before tours 7-10 were read (texts:
`rca10:experiments/D51_pr2_rca/README.md:489-494`, `:501-522`). They were **not** stated before any PR2 result was
seen: T1-T4 (`515dda3`, 2026-12-19 21:58:33Z) came after the early look at six tours (P-203, about 21:35Z), and the
T5-T7 ranges (`c770783`, 23:42:06Z) "were chosen with the six-tour results in view, so these predictions are out of
sample only with respect to tours 7-10" (`rca10:experiments/D51_pr2_rca/README.md:505-506`). The T5-T7 readings
were pre-stated at `658833e` (03:13:11Z). Scoring was mechanical, on the new tours s28157-s28160 only, by
`check_predictions_t5_t7.py` (SHA-256 `4027d157…`; `rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:168`) for T5-T7, and
as "a mechanical check of predictions stated before tours 7-10 were read" for T1-T4 (`predictions_T1_T4.json:2`).
Outcomes (`FACT`, `rca10:experiments/D51_pr2_rca_t10/results/predictions_T1_T4.json`,
`predictions_T5_T7.json`, lines given; UNSCORED):

| Id | Claim (cause it tests) | Outcome | Values on the new tours |
|---|---|---|---|
| T1 | Straddle-minus-c1 mean B closure ≥ 0.3 mm | **HELD** | 0.572 mm, n 15 / 18 (`T1_T4:16-21`) |
| T2 | Within straddle closures, corr(A2 width, misalignment about B's approach axis) ≥ 0.5, slope 0.1-0.35 mm/° | **HELD** | corr 0.858, slope 0.183 mm/°, n 15 (`T1_T4:23-32`) |
| T3 | corr(z0, dz) < -0.3 and, at +x, corr(y0, dy) < -0.5 | **HELD** | -0.679 (n 24), -0.866 (n 14) (`T1_T4:34-41`) |
| T4 | Any new core-rotation or drift failure has a pre-turn offset ≥ 1.0° along its rotation axis | **HELD** | one new failure, s28157 t8: core 2.263°, drift 0.435°, offset along axis **1.037°** (`T1_T4:43-59`) |
| T5a | New ±y half turns rotate the core ≥ 0.3° more than new quarter turns (cause 5) | **UNDECIDABLE** | 2 ±y half turns, 9 quarter turns; needs ≥ 3 per group (`T5_T7:23-29`) |
| T5b | Within new +x prime turns, corr(core rotation, \|y0\|) ≥ 0.5 (cause 1) | **HELD** | corr 0.865, n 6 (`T5_T7:31-36`) |
| T5c | Within new ±y half turns, corr(core rotation, \|r0\|) < 0.3 (cause 5 against cause 1) | **UNDECIDABLE** | 2 such turns; needs ≥ 5 (`T5_T7:38-53`) |
| T6 | Slope of z1 on z0 0.5-0.95 and sd ratio < 1 (offsets partly persist) | **HELD** | slope 0.789, sd ratio 0.821, n 24 (`T5_T7:55-65`) |
| T7 | No new turn > 1.5° is a pure re-seat; every new ±y half turn > 1.5° has ≥ 1.0° of rotation across "back to square" | **HELD** | 4 turns > 1.5°, none a pure re-seat; the one ±y half turn (s28157 t14, 1.74°) has 1.06° across (`T5_T7:67-134`) |

What the outcomes do and do not show (`INFERENCE`):
- The review's power note still applies (F6, `rca:REVIEW_RCA_INDEPENDENT.md:156-174`): T3 passes under almost any
  model, T1 re-tests an established shift and T2's slope range includes c1's. Their HELD outcomes add little.
- T4, the one prediction with real power, held by a margin of 0.037° (1.037° against 1.0°), on a single new failure.
- The two predictions meant to separate cause 5 from cause 1 (T5a, T5c) could not be scored: tours 7-10 held only
  two ±y half turns. **The cause 1 against cause 5 question is not settled by tours 7-10.**
- The new failure, s28157 t8, is a +x half turn (side +x, q 2), a class that neither T5b (+x prime) nor T5a/T5c
  (±y half) covers. It is not a pure re-seat: |r1|/|r0| = 1.17 with cos(axis, -r0) = 0.97 and 0.57° across "back to
  square" (`T5_T7:67-82`); read with the X3 definitions, the core turned back towards square and past it.
- No cause is established; the cause ranking above (revision 1) was not revised on the ten-tour data in any committed
  file (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:193-204` is the six-tour text).
- Hold effect over the 80 turns of PR2 and D10 pooled (56 + 24; exploratory, post hoc; `FACT` from
  `rca10:experiments/D51_pr2_rca_t10/results/summary.json:92-129`, pooling per `analyse.py:124`): straddle minus c1
  mean core rotation +0.19°, permutation p 0.11; drift +0.11°, p 0.009. B closures, PR2 and D10 pooled: straddle
  minus c1 +0.563 mm, p < 1e-4 (`summary.json:170-186`, `analyse.py:140`).

**Replays: PLACEHOLDER (NOT RUN).** Q1, Q1c, Q2 and Q2c were not run when the brief was filled
(`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:178-181`); the variants X4-X7 have not run either. To be filled from the
replay outputs if they run.

**Scope options, no option chosen** (`PROPOSAL`). The RCA README lists (a)-(d) (`rca:README.md:381-419`):
- (a) fix and run a new pilot under an amended P-193 (e);
- (b) narrow G4 to c1 holds;
- (c) a statistical pass bar fixed before more data; interim results seen must be disclosed;
- (d) stop G4 and keep the negative result.

The filled brief adds (E), a revised metric or limit in a new pre-registration, with numbers recomputed from the
final counts (`rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:72-78`, `:238-247`); its recommendation section is
empty (`:395-397`).

> **PLACEHOLDER: the user's scope decision** (P-199 (2), P-202 (1)). Open on 2026-12-20. To be filled from its
> decision-log row.

#### 4.4.5 Negative results and corrections (kept as recorded)

- **D10 failed, 2 of 6** (P-193). It is preserved and not re-run or re-judged to a different outcome. Its causes
  were a false-alarm drop rule and a compiler wrap defect that threw the cube.
- **PR2 failed, 7 of 10** (P-200 (1) verdict FAIL; 4.4.3, `d36:26-35`). At 6 of 10 it already could not pass
  (P-204); the look was early, by the user's choice (P-203). All three failures were straddle tours and all three
  exceeded the 2.0° core-rotation limit in a turn that reached the correct state (2.195°, 2.155°, 2.263°). s28151
  also failed on drift (1.391°), and s28153 also stopped safely on the A2 band at k7. c1 tours passed 5 of 5. Tours
  1-6 did not change after the early look. The run is preserved as recorded.
- **Predictions without power to separate the causes.** T1-T7 have no falsified outcome, but T1-T3 have little power
  (review F6), T4 held by 0.037° on one failure, and the two predictions that test cause 5 against cause 1 (T5a,
  T5c) were undecidable on tours 7-10 (4.4.4). They are kept as recorded, not counted as support.
- **The D36 report's carry-slip section did not run** (`d36:168-175`): a path error on every record. Its "0 of 0
  carries" is not a measurement, and the filled brief's "n_rca_required 0 (a finding)" rested on it (4.4.3). A
  re-measurement on the same records (development branch `g4-carry-path-fix` `72c9527`, not on `main`) found 0 of
  50 carries over the trigger, static drift after a carry at most 0.053 mm (4.4.3).
- **The first RCA overstated its main cause.**
  - Its correlation evidence for re-seating was a statistical artefact.
  - Cause 1 alone cannot explain either core-rotation failure.
  - The scope brief's "snaps back towards square" was wrong for t18.

  Revision 1 keeps the original text in git
  (`git show 9ebb7fb:experiments/D51_pr2_rca/README.md`, `rca:README.md:25-26`) and narrows the claim.
- **The PR2 launcher stalled** (`FACT`, `tools/run_logged.sh:6-9` on `g4-launcher-fix`, added `a9b09ef`). At PR2
  start 1, after `run.py`'s deliberate `os._exit(3)` stop:
  - an idle spawn worker and the resource_tracker survived as orphans holding the `tee` pipe;
  - the launcher hung for **2 h 20 min**.
  - The fix (`run_logged`) is on that branch, which is not merged into `main`. P-201 (1) plans to merge the branch
    after PR2 (`main:docs/DECISION_LOG.md:280`).
  - Effect on the records (`FACT`, `d36:62-79`, `:253-263`): start 1 wrote exactly one record (s28151) and exited 3;
    start 2 reconciled it with an equal SHA and did not re-run it; all ten kill-and-resume checks pass and the
    ledger has no problems. `INFERENCE`: the stall delayed start 2 but left no trace in the records; the report does
    not measure the stall itself.

#### 4.4.6 What is pending, in order (`FACT` from P-199, P-201, P-202, `main:docs/DECISION_LOG.md:278-281`; items 3-4 from `rca:README.md:421-428`)

1. ~~PR2 `PILOT_DONE` and its D36 report.~~ Done 2026-12-20 (4.4.3); the report is not yet committed.
2. ~~The P-200 verdict.~~ FAIL, confirmed by the user 2026-12-20 (4.4.3); its decision-log row is not yet written.
3. ~~The RCA re-run on all tours and the scoring of T1-T7.~~ Done at `baeb035` on `g4-pr2-rca` (4.4.4).
4. The replays (not run).
5. The user's scope decision (open).
6. Only if G4 continues: merges, D-3 fault smoke tours, D45 stage 0, freeze (revision 3 applied), scored run, G4
   report and sign-off.

**Not done here:** no G4 claim, no scope option chosen, and no record under `pilot_r2/` opened (only file times
read, for X9).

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
(`docs/writeup/G3_DRAFT.md:376-377`; both counts and the 0 fixed re-counted from the records by `tools/verify_g3.py`,
section 4.3); a negative result for this residual on this task, not for RL on the cube in
general (`INFERENCE`, `:379-380`).

### 6.4 G4 pilots
Section 4.4.5 lists the G4 negative results and corrections; they are not repeated here (`FACT`, sources cited
there):
- D10 2 of 6 (P-193);
- PR2 failed, 7 of 10 (P-200 (1) FAIL), after an early look at 6 of 10 by the user's choice (P-203, P-204);
- T1-T7 held or were undecidable, without power to separate the leading causes;
- the first PR2 RCA's withdrawn correlation evidence;
- the 2 h 20 min launcher stall;
- the D36 carry-slip section that did not run (re-measured on development branch `g4-carry-path-fix` `72c9527`: 0
  of 50 carries over the 0.10 mm trigger, 4.4.3).

The D10 pass count and per-tour failures were re-judged from the records by `tools/verify_g4.py`, with no
disagreement with criteria.py (section 4.4.2). The PR2 records were re-judged the same way, agreeing on 10 of 10
tours (`experiments/D50_verify_g4/pr2_rejudge/verify_g4_stdout.txt:34`, 4.4.3).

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
| Verdict re-checks | verify_g1 85.7 s, 2,031 MB; verify_g2 14.7 s, 120 MB; verify_g3 (G3 closure numbers) 7.0-12.3 s, 19 MB; verify_g4 (D10 records, about 100 MB read) 2.6 s, 50 MB | `docs/REPRODUCE.md:97`, `:115`, `:147`, `:202-204` |

- `INFERENCE` (G1 report): the magnet force law costs about 40 % while turning (`docs/writeup/G1_G2_DRAFT.md:266`).
- Scaling disagreement of about 3× between records (D48 D-1) is unresolved (`docs/G7_PLAN_DRAFT.md:88`, `:153`).
- **PLACEHOLDER:** G4 scored, G5 and G6 costs from their reports.

---

## 8. Reproduction

- Environment: MuJoCo 4.0.1, Python 3.12.3, NumPy 2.5.4, SciPy 1.18.1, WSL Ubuntu 24.04 (`docs/writeup/G1_G2_DRAFT.md:460-464`);
  reader's guide and lock: `docs/REPRODUCE.md` §0-§1 (`docs/REPRODUCE.md:22-313`).
- Verdict re-checks from committed records without simulation: `tools/verify_g1.py`, `tools/verify_g2.py --no-artifacts`
  (`docs/REPRODUCE.md:75-131`); G3 closure numbers: `tools/verify_g3.py` (`docs/REPRODUCE.md:132-176`, §4.3 at
  `:451-508`); the slim archive keeps every verify_g3 input (`docs/REPRODUCE.md:216-230`).
- Generated inputs not in git (robot MJCF from BSD-3 sources, magnet tables) and how the runners treat committed
  results: `docs/writeup/G1_G2_DRAFT.md:466-494`.
- Scored commands, G1 frozen at `2708ba4` and G2 at `5aab69d`: `docs/writeup/G1_G2_DRAFT.md:496-500`.
- Gaps that block a clean-machine reproduction: `docs/REPRODUCE.md:642` onward; clean-environment test is open
  (decision G7-5, `docs/G7_PLAN_DRAFT.md:151`).
- G4 tour records: `tools/verify_g4.py` (`docs/REPRODUCE.md:183-228`, §4.4 at `:562-629`); written and run on the D10
  development records only; the scored G4 run does not exist yet.
- **PLACEHOLDER:** one verifier per later scored gate (G5, G6; decision G7-4, `docs/G7_PLAN_DRAFT.md:150`), and the
  verify_g4 run on the scored G4 folder once it exists.

## 9. Licences and naming
> **PLACEHOLDER.** From `docs/THIRD_PARTY_LICENSES.md` and `docs/RELEASE_READINESS_2026-12-18.md` §1 (inventory and
> history audit) once the open release decisions are taken (`docs/G7_PLAN_DRAFT.md:49`, `:157-159`). "Rubik's Cube"
> is a trademark; the README disclaimer applies.
> Re-verified audit with gaps L1-L9 and proposed `NOTICE`/README text: `docs/G7_LICENCE_AUDIT.md` (2026-12-19).

## 10. Related work and claim audit

> **Sources and limits.** Every source below is recorded in one of three notes, and no other source is used:
> - `docs/research/PAPER_NOVELTY_SEARCH_2026-12-18.md` (IDs `S…`; accessed 2026-12-18);
> - `docs/research/G4_BIMANUAL_REGRASP_LITERATURE_2026-11-28.md` (IDs `G4-…`; accessed 2026-11-28);
> - `docs/research/G5_CUBE_STATE_VISION_LITERATURE_2026-11-28.md` (rows `G5#…`; accessed 2026-11-28).
>
> The level each note records is shown as FULL, ABS (abstract only) or META (bibliographic only). A statement
> about a source is `FACT` only at that level. **Nothing was re-read for this section.** None of the searches
> queried Google Scholar or IEEE Xplore, and none was systematic (novelty search §"Scope limits"). Every "not found"
> below is therefore an `INFERENCE` from those searches, not proof of absence.

### 10.1 Related work

**Simulated, contact-driven cubes.** Contact-driven simulated cubes are not new.
- OpenAI's MuJoCo cube has 26 convex cubelets, with each centre on a hinge, and relies "on the cubelet shapes,
  contact forces and friction" (S1, FULL). Its environments are public in robogym (S2, FULL).
- The MuJoCo MPC `rubik` task deletes the face motors so that a simulated Shadow Hand turns faces by contact. Its
  cost uses face joint angles, and its scrambles are written into `qpos` (S14, FULL).
- On 2026-11-30 the 3×3×3 model shipped with MuJoCo gained calibrated inertia, 1,054 contact pairs including detent
  pairs, and stated torques of ~0.17 N·m breakaway and ~0.10 N·m kinetic. It keeps centre hinges and six face motors,
  and the source of its calibration is not stated (S13, FULL; the earlier model is S12/G4-22).
- Amiet et al. model a giant cube with two passive revolute joints and measured friction, and train a quadruped to
  turn it (S5, FULL).
- A concurrent MuJoCo 2×2×2 holds all cubies on ball joints and lets contact restrict their motion (S11, FULL, README).
- Lin et al. learn two-handed lid twisting on a revolute joint with an artificial brake (S24, FULL).

**Robot cube manipulation with parallel grippers and two arms.**
- Yang, Lancaster and Smith's PR2 is the closest system and uses the same grasp split as this project: one
  parallel-jaw gripper holds two layers while the other turns the third (G4-01, G4-02, FULL).
  - On hardware it solved 8/10 scrambles with pre-touch sensing and 0/10 without.
  - All of its failures occurred at a regrasp (G4-02, FULL).
  - The authors later proposed the cube as a benchmark (G4-03, FULL).
- The Warsaw IRp-6 pair used position-force control while the kinematic chain was closed (G4-04, FULL).
- Fan and Yuan run a single Franka arm in CoppeliaSim and on hardware, with LLM-generated per-move scripts. They
  report 79 % end-to-end success, and their paper does not describe the cube's simulated physics (S7, FULL).
- Dexterous-hand solvers are a different embodiment: OpenAI on hardware (S1), Li et al. in simulation (G4-20, FULL; S3) and
  FINGR on hardware (S6, FULL).

**Regrasp and handover.**
- Dual-arm regrasp planners search graphs of collision-free grasps and check the two grippers against each other at
  the handover pose. They are kinematic and do not model contact during the handoff (G4-10, G4-12, FULL).
- Costanzo et al. control the force transfer of a parallel-gripper handover under torsional load, with slip-triggered
  regrasp. This is one demonstration with no success rate (G4-16, FULL).
- Nagahama et al. reduce object pose uncertainty by bimanual regrasps between flat pads (G4-18, FULL).

**Camera-derived cube state** (for G5).
- Classical pipelines normalise colour, average each facelet and classify it. Cube legality constraints are the main
  defence against errors (G5#3, G5#4, full text; G5#10, code).
- OpenAI tracked pose and face angles but not sticker colours. Its full-scramble success fell from 20 % to 0 % when
  face angles came from vision instead of an instrumented cube (G5#1, full text).
- Amiet et al. read full colour state from partial RGB-D views, of a cube at rest (G5#2, full text).

**Simulation credibility and evaluation practice.**
- Simulators favour plausibility over accuracy, and validating them is a stated open problem (S25, FULL). Contact
  relaxations can widen the reality gap (S27, ABS), and validation against real data is partial (S26, ABS).
- Contact artefacts can fail simulated benchmarks silently and be found by per-step auditing (S28, ABS).
- Recommended practice in robot learning includes defining success criteria in advance, blind comparison and
  statistical reporting (S34, FULL; S35, ABS).
- Pre-registration has been piloted in machine learning (S36, META). One review found it in 3.38 % of 296
  child-robot interaction papers (S37, FULL).
- LLM reviewers have low recall on real errors (S45, ABS), and a code-reading reviewer reports higher agreement with
  humans (S43, ABS).
- Method references for G3: residual RL (S47, S48, ABS), asymmetric actor-critic (S49, ABS) and SAC (S50, META).

### 10.2 Claim audit (`INFERENCE` from the sources above; `PROPOSAL` for wording)

| Gate | Claim this report may make | Closest prior work | Status |
|---|---|---|---|
| G1 | A contact-driven cube model whose regime of validity was set by a pre-registered battery, including the configurations where it fails; detents come from a modelled passive magnet force law | S1, S2, S13, S14, S5, S11 | **Survives, narrowed.** Do not claim a contact-driven simulated cube is new. The distinguishing points are the validation evidence and the magnet detents (S13 uses contact cams; S1 and S11 have no detents). **Correction needed:** the novelty search's sharpest proposed distinction, that no hinge defines a layer axis (§1.3), does not hold for the code. `src/rubiknetic/cube_physics/m1_model.py:189` puts each centre cubie on a hinge about its face normal, as OpenAI does (S1). `docs/paper/main.tex:121-122` already says so. §2.1 above, first copied from `docs/writeup/G1_G2_DRAFT.md:124` ("each on a ball joint"), is corrected with the code citation (2026-12-19); the writeup's correction and a list of the other places that say so are in `docs/POST_PR2_DOC_FIXES.md` §1 (to apply after PR2). |
| G2 | In simulation, two parallel-jaw arms turn a layer of a fully contact-driven cube, with controllers that never read cube state, and with a pre-registered reliability bound | G4-01 to G4-03 (hardware, same grasp split); S14 (simulation, contact, but the cost reads face angles); S7 (simulation, one arm) | **Survives, narrowed** to simulation and to the reliability evidence. Use the wording proposed in novelty search §1.2 claim 2. Do not write "first two-arm cube turn" or "first contact-driven robot turn in simulation". |
| G3 | A narrow, task-specific negative result: residual SAC did not beat the classical controller | S47, S48 (S48 reports improvement in MuJoCo tasks) | **Survives as a narrow negative.** Cite the methods. |
| G4 | (pending the scored run) Multi-move tours with handoffs between two parallel grippers on a contact-driven cube | G4-01 to G4-03 (hardware); G4-10, G4-12 (kinematic planners); S15 (bimanual humanoid cube in Isaac Lab, student page, mechanics not described) | **Open.** The G4 note (§1 item 7) found no simulation of contact-driven turns plus parallel-gripper handoffs (2026-11-28). The later novelty search adds S15 and S7, neither with a contact-driven cube and parallel jaws. Re-search before any G4 claim. |
| G5 | (pending) State from fixed cameras with grippers occluding the cube during manipulation | G5#1, G5#2, G5#3 | **Open.** G5 note §1: no published system covers that combination. Each source covers part of it. |
| G6 | (pending) Integrated solves | S1, G4-02, S5 (hardware); S7 (simulation and hardware, 79 %) | **Open.** Simulated full solves exist (S7), so any G6 claim must rest on the contact-driven cube, the parallel-jaw embodiment and pre-registered numbers. |

Before publication, still to do:
- the novelty search's text changes (its §1.4);
- a re-run of its queries (§5 of that note) after G4-G6;
- a full re-read of every ABS/META source that is cited for content.

---

## Appendix A. Pending items (what each placeholder waits for)

| Section | Waits for |
|---|---|
| 4.4.3 (PR2 final; filled 2026-12-20) | the D36 report committed (cite its commit instead of the worktree file); the decision-log row of the FAIL verdict (the PR2 re-judge output is committed: `6a0f764`) |
| 4.4.4 (replays, scope decision), 6.4 | the replays, if run; the user's scope decision (P-199 (2)) |
| 2.3, 3 (G4 additions), 4.4 (scored), 7 (G4) | the user's scope decision after PR2 (P-199 (2)); if G4 continues: G4 freeze, scored run, G4 report and sign-off |
| 2.4, 4.5 | G5 pre-registration, scored run, report |
| 4.6, 7 (G6) | G6 pre-registration, scored solves, report |
| 5 (A8-A14) | G5/G6-era runs or G4 scored data; decisions G7-1, G7-2 |
| 8 (verifiers), 9 | the verify_g4 run on the scored G4 folder (the tool exists and was run on the D10 records); verifiers for G5 and G6; decisions G7-4, G7-5, the release decisions D1-D9 (licence audit: `docs/G7_LICENCE_AUDIT.md`) |
| 10.2 (G4-G6 rows) | G4-G6 results and a re-run of the novelty-search queries |

Not done here: no fact-check of this draft; no edit to the cited write-ups, `docs/VALIDATION_PLAN.md`,
`docs/DECISION_LOG.md` or the specification; no simulation.
