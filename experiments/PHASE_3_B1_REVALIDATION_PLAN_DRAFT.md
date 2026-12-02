# B1c = B0 + cage start + pre-drop re-centre: definition, G2-style re-validation and G3 consequences (DRAFT plan)

## Update 2026-12-01 (after P-159 to P-164). The plan below is left as written on 2026-11-30; this section overrides it where they differ

**Status:** still a DRAFT and NOT DECIDED. Under P-164 (7), this plan is prepared alongside the B1c stress map. Running
the G2-B1c battery needs its own pre-registration and approval.

**Settled since 2026-11-30 (`FACT`):**
- **Name (old Q1).** P-160 names the controller **B1c**. B1 keeps its P-146 D5 meaning (random residual), so "RR" below
  reads as B1. Wherever the plan below says "B1" for the controller, read **B1c**.
- **Definition (old Q3).**
  - P-160 asked for the cage's axial offset (about +0.8 mm) to be reduced first.
  - P-163 makes **B1c = pre1**: the P-159 cage start (table §1.1, steps 1–3c, values unchanged) plus **step 3d**.
    Step 3d: with the cube gripped and the stand still up, arm A's joint targets += pinv(J₆) · [−0.69, −0.44, +0.44 mm,
    0, 0, 0]. The move is a cosine over 0.3 s, then a 0.2 s hold, and the targets stay there. After that come B0's
    0.3 s hold and the stand drop, both unchanged.
  - t0 is therefore about 2.9 s later than B0's, not 2.4 s.
  - The frozen values are in P-162 FROZEN.md §2. The code is `squaring/offset_fix/of_run.py` `Cage2Arm` on
    `sq_run.SquareArm`.
- **Fresh evidence (P-159, P-162).**
  - On fresh P-148 seeds B1c passes 38/38 against B0's 33/38: 5 fixed, 0 broken.
  - It voids the same 12/140 starts as B0, and its median axial t0 offset is within 0.06 mm of B0's.
- **Headroom (§4.4, old Q9).** P-164 settles the question for S: there is no room. The B1c stress map
  (`G3_env/diagnostics/stress_b1c/`, frozen `ecd6d88`) decides whether G3 gets a new region or a neutral report.

**Changes to the plan (`PROPOSAL`):**
1. **§1.4 / §1.5 test 1.** The production module reproduces **pre1**, not the P-159 cage, bit for bit. The references
   are P-162 records:
   - `offset_fix/runs/full_pre1_50323.json` (per-move core rotation 0.141435°, 0.173510°, 0.243067°);
   - `t0_pre1_50300.json` (δ0 0.263578°);
   - 2 paired fresh records from `fresh_check_b1c/runs/`.

   Add one test: step 3d's commanded displacement of arm A's gripper base, from forward kinematics, equals
   −(0.69, 0.44, −0.44) mm to within 0.05 mm, and the step reads no cube state.
2. **§2.3 t0-offset risk: smaller than feared, but unmeasured under G2's draw.**
   - Under the P-148 draw (misalignment 3–6°), B1c's distance from nominal at t0 is 0.99 mm median and 2.45 mm p95.
     6/140 starts exceed 2.5 mm, against 5/140 for B0. Both arms have 3 t0-offset voids, on the same seeds (P-162 §4).
   - G2's draw is milder: misalignment ≤ ±2° and no deliberate offset. There B0 reached at most 2.25 mm in pilot 4 and
     1.89 mm in the scored run.
   - Keep step 3: 100 start-only dev starts under G2's draw, to measure B1c's margin before the freeze.
   - **Dev seeds.** 50300–50323 are used (P-160 tuning), so step 3 uses **50324–50423**.
3. **§3 seeds.**
   - Pilot seeds used so far: 50000–50039, 50100–50139, 50200–50299, 50300–50323, 50500–50539, 50600–50699, and
     50700–50711 (stress map).
   - 31000–31709 for G2-B1c is unchanged. The seed search over every tracked file is repeated at the freeze.
4. **§5 steps 7–8 (the fresh B0-vs-B1c comparison on 32000–32119): drop them.**
   - P-162 already gave the unscored fresh comparison.
   - P-164 (3) keeps B0 as a reported arm in G3's scored evaluation, which supplies the scored, held-out B0-vs-B1c
     measure.
   - Old Q7 and Q8 are therefore settled: B0 is a reported secondary arm.
5. **Order.**
   - B1c is the baseline in every remaining G3 path (P-164), so G2-B1c is needed whatever the stress map shows.
   - Proposed sequence:
     1. production module and tests (M);
     2. dev runs (S–M);
     3. G2-B1c delta pre-registration, with reviews (M–L);
     4. user approval and freeze;
     5. the 138-trial battery, about 4 h on 8 workers;
     6. sign-off.
   - The battery should not share the WSL machine with a G3 training run (G2-PR throughput item).
6. **Still open (recommendations unchanged):**
   - Q2: implementation, A (a mixin with a start hook).
   - Q4: keep G2's zero-tolerance pre-t0 rule, with no void category in G2-B1c.
   - Q5: the full 138-trial battery.
   - Q6: 31000–31709.

## Original draft (2026-11-30)

**Status: DRAFT, NOT DECIDED (2026-11-30).** Documents only: no simulation was run and no code, frozen file or
decision was edited to write it.
- **Conditional.** This plan applies only **if** the P-159 fresh-seed check (`G3_env/diagnostics/squaring/fresh_check/`,
  running) gives **HOLDS** **and** the user then wants a controller variant B1. Its result is unknown here; no number below
  comes from it. If it gives DOES NOT HOLD, this plan is void (the synthesis' fallback is option D).
- P-158 and P-159 already require that any B1 gets separate approval, a pre-registered G2-style re-validation and a fresh
  comparison on new seeds. This plan proposes how. Every choice below is the user's.
- **Labels:** `FACT` (cited file or decision), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

**Sources:** G2 pre-registration rev. 7 (`PHASE_2_G2_PREREGISTRATION.md`, "G2-PR"); `E8_scored_g2/G2_REPORT.md`;
DECISION_LOG P-141–P-159; `docs/research/G3_ROOT_CAUSE_SYNTHESIS_2026-11-30.md`;
`G3_env/diagnostics/rca_core_physics/RCA_PHYSICS_REPORT.md`; `G3_env/diagnostics/squaring/SQUARING_REPORT.md` ("SQ");
`squaring/fresh_check/FROZEN.md`; `squaring/sq_run.py`; `PHASE_3_G3_PREREGISTRATION.md` ("G3-PR", draft update 3);
`PHASE_3_G3_DESIGN.md`; `PHASE_3_G3_ENV_SPEC.md`; `D18_two_arm_m7/two_arm.py`; `E8_scored_g2/{run,trials}.py`.

**Name clash (`FACT`).** "B1" already means the *random-residual* arm in P-146 D5 and G3-PR §2.2. P-158/P-159 use "B1"
for the controller variant. Here **B1 = the cage-start controller**; the random-residual arm is written **RR**. See Q1.

## 1. B1 definition

### 1.1 What changes (`FACT` from FROZEN.md §2 and two_arm.py:494-541; start sequence only)
| Start step | B0 (G2-PR §2) | B1 (cage) |
|---|---|---|
| 1 | settle on the stand 0.3 s | same |
| 2 | arm A ramps closed at 0.5 rad/s to 0.85 rad (2 s) | same ramp, but arm A's gripper target **capped at QCAGE = 0.30 rad** (about 60.9 mm, about 2 mm clear per side) |
| 3 | hold 0.3 s | same (still at the cage) |
| 3a | — | **push:** arm A joint targets += pinv(J6) · [0, **+0.006 m world y**, 0, 0, 0, 0] (J6 = arm A gripper-base Jacobian at that moment), cosine over 0.5 s, hold 0.2 s (measured shift about 4.5 mm on 50033) |
| 3b | — | **return** to the exact pre-push joint targets, cosine 0.5 s, hold 0.2 s |
| 3c | — | gripper ramps 0.30 → 0.85 rad at 0.5 rad/s, hold 0.3 s |
| 4–5 | stand drops 30 mm over 0.5 s; settle 0.5 s | same |

- t0 moves about **2.4 s later** in simulated time (SQ §5 risk 3). Everything after t0 is B0 unchanged: approach, arm A
  servos, arm B impedance and integral, J7 law, per-move schedule, F/T stop 1.0 N·m, stall rule, grip 20 N, fingertips.
- **P-16 / G2-PR §2 inputs (`INFERENCE`, code reading of `sq_run.py` cage branch):** the cage uses only robot commands
  (arm A gripper target, arm A joint targets) computed from fixed constants and arm A's own joint state (the Jacobian).
  It reads no cube state and no target; squaring comes only from pad–cube and stand–cube contact. The diagnostic code
  reads contact forces for **logging only** (`_padA_force`, first-contact events); production code must not.

### 1.2 Parameters frozen for B1 (`PROPOSAL`)
QCAGE 0.30 rad; push +0.006 m along world +y (fixed sign, not cube-dependent); push and return profiles (cosine
0.5 s + 0.2 s hold each); final close rate 0.5 rad/s to `DRIVE_RANGE[1]` 0.85 rad; final hold 0.3 s; Jacobian
recomputed once at push start. All B0 parameters unchanged (G2-PR §1–§2). **`PROPOSAL`: freeze exactly the P-159 values**,
so that the fresh check is evidence for the frozen B1. SQ §5 also proposes tuning push depth or an axial compensation;
any such change makes a different controller (B1′) that needs its own fresh check before re-validation (Q3).

### 1.3 Implementation without editing frozen files
`FACT`: the start sequence is inline in `TwoArm.__init__` (two_arm.py:494-541); `two_arm.py`, `trials.py` and the
G2 runner are in `run.FROZEN_PATHS` and must not change. `trials.run_trial` builds `TA.TwoArm`, which G3 already rebinds
at run time (`residual_arm.run_trial`, lines 612-635).

| Option | How | For | Against |
|---|---|---|---|
| **A. Mixin with a start hook** (`PROPOSAL`, recommended) | new module (e.g. `experiments/B1_cage_start/cage_start.py`): `CageStartMixin.step()` counts the calls made by the frozen `__init__` (call 0 = settle, 1..N = close ramp, N+1 = hold) and inserts the cage there, as `sq_run.SquareArm` does. `B1TwoArm(CageStartMixin, TA.TwoArm)` for G2-style runs; `B1G3TwoArm(CageStartMixin, RA.G3TwoArm)` for G3 | P-159's evidence comes from exactly this mechanism, so production can be checked bit-for-bit against P-159 records; ~100 lines; no frozen file copied; the call pattern cannot drift because `two_arm.py` is frozen | indirect: correctness depends on the frozen call pattern (a guard test must assert it and fail loudly); reviewers must read two files |
| B. Subclass that replaces `__init__` | copy `TwoArm.__init__` into the subclass with the start block rewritten | the start reads as straight-line code | copies a long frozen method; interacts with `G3TwoArm.__init__` (magnet install before the first step); a diff test must prove the copy equals the frozen text outside the start block |
| C. New frozen copy `two_arm_b1.py` | copy the whole file, edit the start block | most explicit | ~1,000 duplicated lines; G3's `G3TwoArm` and `trials.py` import `two_arm`, so the copy must still be bound in at run time (or `trials.py` copied too); highest review and drift cost |

Runner: a **new** G2-style runner folder (`PROPOSAL`: `experiments/E10_scored_b1/`; `E9_scored_g3` is G3-PR's proposed
name) with copies of E8's `run.py`, `analyze.py`, `selfcheck.py` and tests, changed only in: the bound arm class, the
seed base, and `FROZEN_PATHS` = G2's list + the B1 module + the new runner files. E8's files stay untouched.

### 1.4 From `sq_run.SquareArm` to production code (`PROPOSAL`)
- Base it on `TA.TwoArm` / `G3TwoArm`, **not** on the RCA-instrumented `RCAArm` (diagnostic traces, contact logging).
- Keep only the cage path: the gripper cap in the close loop, `_shiftA_ramp`, `_ramp_gripA`, `_hold`. Drop every other
  candidate, the 100 Hz trace, `_padA_force`, first-contact detection, the `--cand` switch and the `SQ` module dict.
- Replace hidden defaults and sentinels: `QCAGE = 0.26` and the `shift` default 0.011 in `_post_close` differ from the
  P-159 values (0.30, 0.006), which come only from the `SQ` dict; the return move is signalled by `dy = -1.0`. Use named
  constants equal to the frozen values and an explicit `_return_to_home()`.
- Record robot-side start events (achieved push displacement of arm A's gripper base from forward kinematics) and, as
  **reported, not judged** measurements after t0: δ0, the arm A pad-row load split, the t0 offset vector, and per-move
  core-rotation axis and sign (synthesis §4 recommendation).
- Replace the `RA.G3TwoArm = SquareArm` monkeypatch by an explicit `arm_cls` argument to `residual_arm.run_trial`
  (G3 code, not frozen; needs its own tests).

### 1.5 Tests (`PROPOSAL`; all with `G2_REQUIRE_SCENE=1`, 0 skipped)
1. **P-159 reproduction:** production B1 equals the frozen diagnostic cage bit-for-bit (final qpos SHA-256, δ0, t0
   offset, per-move flags) on 2–3 pilot seeds already run (e.g. 50001, 50033, one from 50100–50139).
2. **B0 identity:** the mixin with the cage disabled equals plain `TwoArm` bit-for-bit (G2 self-check references
   `U_s29500`, `jam_s29610`, `rand10_s29660`).
3. **Call-pattern guard:** the hook sees exactly 1 + N + 1 calls with the expected `n` values before the stand drop,
   else it raises.
4. **Arm A start commands ignore cube state:** with cube joint states scrambled before the start and physics stubbed,
   arm A's command sequence is identical; positive control (a command made to read the core pose) must differ.
5. Model audit unchanged (no new actuator, tendon, equality or gravity compensation).
6. Magnets: 0 steps without magnet force over the longer start; steps = `sim_steps` = round(t/dt).
7. Start-contact monitor active during push and return: positive control with an exaggerated push (e.g. 30 mm) must
   flag a judged contact.
8. Frozen-path coverage and file-open audit tests for the new runner (copies of G2's two coverage tests).
9. G3: B1 through `G3Env` with zero residual = B1 through the hook = plain `B1TwoArm`, bit-identical; fast vs original
   magnet callback bit-identical with the cage start (P-153 analogue).
10. Static check: the B1 module reads no `d.contact`, no cube body/joint state and no target.

## 2. G2-style re-validation of B1

### 2.1 Framing (`PROPOSAL`)
G2 stays PASSED for B0 (P-144). The B1 run is a separate pre-registered battery ("G2-B1") recorded as additional
evidence, not a reopening of G2. Its pre-registration is a short delta document over G2-PR rev. 7 (same limits, same
verdict code logic), reviewed until ACCEPTABLE AS IS and approved by the user before the freeze, as P-121.

### 2.2 Which checks repeat (`INFERENCE` unless labelled)
Every check after t0 depends on the cube's pose and grip at t0, which B1 changes on purpose. Only checks that do not
depend on the start could be argued unchanged.

| G2 item (G2-PR §3–§5) | Argue unchanged? | Plan |
|---|---|---|
| Model audit, magnet integrity, edit audit | the model is the same (`FACT`: the cage adds no element) | re-run anyway: judged in every record at no extra cost |
| Arm B controller tests (`test_controllers_ignore_cube_state`, `test_roll_commands_ignore_cube_state`) | yes: arm B code unchanged | keep passing in the new suite; **add** test 4 (arm A start) |
| G2-5 fingertip choice (P-107) | yes: decided, not a trial | not repeated |
| Pre-t0 checks (stand-drop shift ≤ 1 mm, t0 offset ≤ 3 mm), start-sequence contacts | **no**: this is what B1 changes | re-run; see §2.3 |
| G2-1 holds (20 × 60 s) | no: grip state at t0 differs (even pad split) | re-run |
| G2-2/3/4 turn trials (100: U, U′, U2, 5-move, 10-move) | no: every per-move and trial-level check depends on t0 | re-run, zero tolerance |
| G2-7 negatives (two_layer, collision, open_midturn, jam; 8 scored) | detection logic unchanged, scene state not | re-run (8 trials, cheap) |
| G2-7 offcentre (5 mm sideways, reported) | no: a 5 mm offset exceeds the 2 mm cage clearance, so the cage pad meets the cube during the ramp | re-run, reported; a new interaction worth seeing |
| G2-6 sensitivity (reported) | no: μ 0.5, grip 10/30/50 N and `offset2mm` (+2 mm y, against +y push and the t0 limit) interact with the cage | re-run, reported |
| G2-8 throughput | no: the start is about 2.4 s longer | re-run, reported |
| Self-check, smoke with kill-and-resume | runner copied | re-run on the copied runner |

**`PROPOSAL`: repeat the full 138-trial battery.** Arguing items unchanged saves well under an hour of an about 3.5 h run
(§5) and would need its own review.

### 2.3 Void-start rule and the t0 offset risk
- **G2 has no void category (`FACT`, G2-PR §4.1, §4.4):** a pre-t0 failure (t0 offset > 3 mm, stand-drop shift > 1 mm,
  a judged start contact) fails the trial, and one failure makes the battery NOT PASSED.
- **G3 / P-159 do have one (`FACT`, G3-PR §1.2, FROZEN.md §3):** `_contact_reasons("start", …, cube_stand=False) +
  _pre_t0_reasons(start)` non-empty → void, excluded from both arms (G3-PR D1, D2).
- **Risk (`FACT` + `INFERENCE`):** the cage adds about 1 mm of axial (+x) t0 offset; on the 15 stress seeds the offset
  went from 0.54–2.39 mm (B0) to 0.80–2.85 mm (SQ §3). Under G2's own draw B0 reached 2.25 mm in pilot 4 (mean 1.01, sd
  0.49) and 1.89 mm in the scored run (G2-PR §0.4, G2 report E1). If the 1 mm adds to the norm, B0's pilot-4 tail would
  become about 3.25 mm (`INFERENCE`, worst-case arithmetic, not measured). A single such start fails a zero-tolerance
  battery.
- **`PROPOSAL`:** keep G2's rule unchanged (pre-t0 failure = failure; no void in G2-B1), because voiding it would change
  the test to fit the controller (synthesis option G). Before the freeze, measure B1's t0 offset under G2's draw on 100
  start-only dev starts; if the maximum leaves less margin than G2's pilot did (2.25 of 3 mm), the user chooses between
  accepting the risk and a B1′ with axial compensation (new fresh check; Q3).
- **In G3** the void rule stays as G3-PR D1 recommends (every G2 start rule), but screening becomes **controller-
  dependent**: a start can be void for B1 and valid for B0. G3-PR D2's "screening is policy-independent" then holds only
  among arms that share B1's start (§4).

## 3. Seed blocks (`PROPOSAL`)
Never used: 30000–30999 (G2 scored), 40000–43099 (reserved for scored G3). Already used pilot seeds: 50000–50039,
50100–50139, 50200–50299.

| Block | Use | Why |
|---|---|---|
| **31000–31709** (31000–31999 reserved) | G2-B1 scored battery: `build_jobs(base=31000)`, the same layout as G2's 30000–30709 | outside every used or reserved range; mirrors G2's offsets so trial IDs line up (the starts differ; no pairing with G2 is claimed); G2-4's random sequences use `seed + 500000` → 531320–531339, no overlap with G2's 530320–530339 or D24's +700000/+800000 streams (`INFERENCE`, arithmetic) |
| **32000–32119** (32000–32999 reserved) | fresh B0-vs-B1 comparison in the P-148 format (§5 step 8) | a reported comparison must not use the pilot block (G3-PR §3.3: pilot seeds are "never in a reported comparison"); outside G3's training guard (40000–49999) and G3's reserve 44000–49999, which the env spec keeps for "future G3 re-evaluations or G4" |
| **50300–50499** | B1 development: smoke runs, the 100-start t0-offset study under G2's draw, any tuning (only if Q3 allows) | unused part of G3's pilot block; never reported as a comparison |

- `FACT` (text search 2026-11-30, tracked `.py`, `.md`, `.txt`, `.sh`): no seed in 31000–32999 or 50300–50499 occurs
  (hits were arXiv IDs and numeric constants). JSON records were not searched; repeat over every tracked file at the
  freeze (as P-141).
- The G3 seed guard (`residual_arm.SEED_BLOCKS`) needs a named block for 32000–32119 if that run goes through G3 code.

## 4. Consequences for G3 if B1 replaces B0 as G3's baseline

### 4.1 Sections that change (G3-PR unless named)
| Section | Change |
|---|---|
| Title, §0 disclosure | add P-158/P-159, SQ, the RCA and G2-B1; disclose that B1 was designed after pilot-seed failures, on seeds chosen post hoc |
| §1.1 "Physics and B0 (frozen by G2)" | becomes B1, frozen by G2-B1; frozen set = G2's + the B1 module (+ §6.5) |
| §1.2 Starts / screening | screening runs B1's start; void rate and void set change; D1 more consequential (t0 offset margin) |
| §1.2 Injection; env spec §3.3, §3.7 | `G3TwoArm` becomes `B1G3TwoArm` (mixin); `run_trial` takes `arm_cls` |
| Residual env start: env spec §2.2 P0 | P0 3.6 s / 7,200 steps → about 6.0 s / about 12,000 steps (`INFERENCE`: +2.4 s at 0.5 ms); window P3–P6, decision counts and test E2 (identical state at P3 across arms) unchanged in form |
| Actor observation (§1.2, env spec §4.1) | no field changes. Arm A joint error (ctrl − q, ÷ 0.01 rad) keeps its meaning because B1 returns to the same targets, but its distribution shifts (even pad loads). Pilot 1/2 policies and their evidence do not transfer. δ0 stays out of the actor (`PROPOSAL`: also out of the critic; logged only) |
| B0 rate (§0, §3.2 power, §7 Q-6) | P-150's 27 % (9/33) is B0's. **E-B1** (B1's failure rate on S) replaces Q-6; the §3.2 power table assumes about 73 % baseline success and must be redone |
| §2.2 arms | baseline B1; RR, B2_i, B3_i act on B1's starts; B0 per §4.3 |
| §2.1 S1 prefill, D3/D21 | prefill of B1 transitions (P-146 D4 says "B0 transitions": amend) |
| §4.2 hypotheses | H1–H4 and the negative control re-stated against B1; H2's no-harm bank compares to B1, which G2-B1 has validated on G2's draw |
| §3.3 seeds | add §3 blocks; G3's 40000–43099 banks unchanged (none screened yet, so nothing is lost) |
| §6.5 frozen paths, §7 evidence | add the B1 module and its tests; E-B1, G2-B1 sign-off as prerequisites |
| §8 limitations | B1 is open-loop (push depth fixed while cube position varies ±1–2 mm, SQ §5 risk 2); designed post hoc |
| Design doc D1 | the headroom premise (10–50 % baseline failure) must be re-checked for B1 (§4.4) |

### 4.2 Pre-registration discrepancies D1–D21 (G3-PR §11)
| D | Effect of B1 |
|---|---|
| D1 start screening | recommendation unchanged (every G2 start rule); B1's axial offset makes t0-offset voids likelier; screening is now controller-specific |
| D2 void starts excluded | still right among B1-based arms; B0 vs B1 needs pairing on starts valid in both (as P-159's rule) |
| D3 prefill size / sharing, D21 content | regenerate with B1; "B0 transitions" in P-146 D4 → B1 |
| D4, D5, D9, D10, D12, D14, D15, D16, D18, D19, D20 | no change (`INFERENCE`: they concern actions, rewards, streams, logging or verdict plumbing; the cage draws no random stream) |
| D6 T9 watchdog | median episode time re-measured with B1 |
| D7 magnets | unchanged, plus test 9 (fast = original with the cage) |
| D8 pre-screened starts | screened lists are tied to `code_sha256`: screen with B1 code (none screened yet) |
| D11 γ, D13 critic, D17 tail | choices stand, but their pilot evidence (X2/X3, pilots 1–2) was on B0 starts; any new pilot re-checks them |
| P-155 go/stop rule | was against B0's 24/33; a new pilot needs a new rule against B1 |

### 4.3 Keep B0 as an arm? (`PROPOSAL`)
Options: (a) drop B0; (b) **keep B0 as a reported, secondary arm on G3-H** with a pre-registered paired B0-vs-B1 test on
starts valid in both; (c) keep B0 as a primary comparator. Recommended **(b)**: it gives a held-out measure of the
classical fix (the likely headline: diagnosis → squaring → RL on top), costs one arm (N_H episodes), and keeps the
primary RL test clean against B1.

### 4.4 Headroom risk (`INFERENCE`; the main consequence)
On the 15 post-hoc seeds B1 failed 0/15 (SQ §4). If E-B1 confirms a failure rate near zero on S, H1 has no room (as G2's
draw had none for B0, design D1), and the §3.2 power rule cannot be met. Then the user chooses: a B1 stress map and a
new S (design D1 again: wider misalignment, offsets, pad friction, grip, approach error); or close G3 with B0's RL
result reported as negative plus the classical fix (synthesis option D, with B1 as a positive engineering result).

## 5. Steps (`PROPOSAL`; S = hours, M = about a day, L = several days)
Compute references (`FACT`): one 3-move episode about 6–10 worker-min (brief; b0_rate README: 5–6 min alone, 8–10 at
8 parallel); G2's 138-trial battery took 11,519 s (3.2 h) on 8 workers at real-time factor 0.043 (G2 report §5);
pilot 2's 50k SAC steps took 46,501 s (about 12.9 h; `train/pilot2/train_log.txt`). Up to 7–8 workers.

| # | Step | Effort | Compute (`INFERENCE`) | Decision point |
|---|---|---|---|---|
| 0 | P-159 finishes; verdict read mechanically | — | running | **DP0:** user reads the verdict; DOES NOT HOLD ends this plan |
| 1 | User approves B1 in principle, its name (Q1), parameter policy (Q3), implementation option (Q2) | S | none | **DP1** (DECISION_LOG entry) |
| 2 | Production module + tests 1–10, new runner copy | M | about 1 h of test simulations | — |
| 3 | Dev runs on 50300–50499: smoke (5 trials, kill-and-resume), 100 start-only starts under G2's draw (t0 offset margin), about 20 G2-format pilot trials | S–M | start-only about 3–4 min each (2.4 s more than B0's about 2 min void starts) → about 1 h on 7; pilot trials about 1 h | **DP2:** margin acceptable, or B1′ (back to a fresh check) |
| 4 | G2-B1 pre-registration (delta over G2-PR rev. 7), reviews until ACCEPTABLE AS IS | M–L | none | **DP3:** user approves, freeze commit |
| 5 | Scored G2-B1 battery, 31000–31709, 138 trials | S | about 3.2 h + about 2.4 s × 138 / 0.043 / 8 ≈ 0.3 h → **about 3.5 h on 8** (about 4 h on 7); no other WSL jobs | — |
| 6 | Verdict, report, sign-off | S | none | **DP4:** user sign-off of G2-B1 |
| 7 | Pre-register the fresh B0-vs-B1 comparison (P-148 format, fixed rule as P-159) | S | none | **DP5:** user approves the rule |
| 8 | Run it on 32000–32119, both arms | S | 240 episodes × 6–10 min = 24–40 worker-h → **about 3.5–6 h on 7** | — |
| 9 | E-B1 and headroom reading; G3 documents revised (G3-PR update 4, env spec rev. 3) | M | none | **DP6:** user chooses G3's direction (§4.4) and whether B0 stays an arm (§4.3) |
| 10 | If RL continues: new SAC pilot on B1 with a new go/stop rule | L | about 13 h per 50k-step pilot on 8 | **DP7:** pilot verdict |

Steps 7–8 can run before step 5 if the user wants the headroom answer first (it decides whether G3 needs a new S).

## 6. Open questions for the user (each with a recommended option)
1. **Name.** Keep "B1" for the cage controller (as P-158/P-159) and rename G3's random-residual arm (P-146 D5) to "RR",
   or name the controller "B0c"? *Recommended:* B1 = cage controller, random residual = RR, recorded as a naming note
   (no change of substance to P-146 D5).
2. **Implementation.** Mixin with a start hook (A), `__init__` copy (B) or full frozen copy (C)? *Recommended:* A, with
   the call-pattern guard and bit-for-bit P-159 reproduction tests.
3. **Parameters.** Freeze P-159's values exactly, or tune push depth / axial compensation first? *Recommended:* freeze
   P-159's values; tune only if step 3's t0-offset margin under G2's draw is worse than G2's own pilot margin, and then
   run a new fresh check before re-validation.
4. **Void rule in G2-B1.** Keep G2's zero-tolerance pre-t0 rule (no voids) or add a void category? *Recommended:* keep
   G2's rule unchanged.
5. **Scope of re-validation.** Full 138-trial battery, or only start-dependent items? *Recommended:* full battery (about
   3.5 h).
6. **Seeds.** 31000–31709 (G2-B1), 32000–32119 (fresh comparison), 50300–50499 (dev)? *Recommended:* yes, with the seed
   search repeated over all tracked files at each freeze.
7. **Order.** G2-B1 first, or the fresh P-148 comparison first? *Recommended:* the comparison first (steps 7–8), because
   its E-B1 result decides whether G3 needs a new stress distribution; G2-B1 is needed only if B1 becomes a baseline.
8. **B0 in G3.** Drop, reported secondary arm, or primary comparator? *Recommended:* reported secondary arm with a
   pre-registered paired B0-vs-B1 test.
9. **If B1 leaves no headroom on S.** New stress map for B1, or close G3 with the negative RL result and the classical
   fix? *Recommended:* decide at DP6 from E-B1; prefer a small B1 stress map (about 80 episodes, 8–13 worker-h, about 1–2 h on 7) before
   committing to either.
