# G4 scope decision after the round-2 pilot (PR2): brief for the user (DRAFT, 2026-12-19)

**Status: DRAFT. Not a decision and not the P-200 (1) verdict. It has no recommendation yet.** P-199 (2) and
P-202 (1) say that if PR2 fails, the next step comes back to you as a scope decision, after a root-cause analysis.
This brief prepares that decision. **Interim results were seen at 6 of 10 tours (P-203).** Everything about PR2 below
comes from the six finished tours (s28151-s28156), as analysed in `experiments/D51_pr2_rca/README.md` (this branch,
`515dda3`) and `experiments/D49_g6_offline/RELIABILITY_UPDATE_PR2_INTERIM.md` (branch `g6-offline-tools`,
`7fdc198`). Tours 7-10 and the four prepared replays have not been read or run. Their slots are marked `⟦FILL⟧`.
No simulation was run to write this brief, and nothing under `pilot_r2/` was read.

Labels used in the detail part: `FACT` (read in a record, a committed table or a decision row; source given),
`INFERENCE` (reasoned or computed from facts), `ASSUMPTION` (taken as given, not checked), `PROPOSAL` (an option for
you; none is chosen here).

---

## Page 1, in plain words

**What happened.** PR2 was G4's second and last allowed practice run before the freeze (P-193 (e): at most two
rounds). It runs 10 six-move tours. A tour passes only if every check passes. Of the first 6 tours, **4 passed and 2
failed**, so PR2 cannot pass, whatever tours 7-10 show (P-200 (1) needs every tour to pass). Both failures were on
"straddle" tours, where the receiving gripper holds two layers of the cube. The three "c1" tours (one layer) all
passed. Six tours are too few to say that straddle is worse: chance alone could give this split.

**Why the two tours failed.**
1. *Small tilts build up and then snap back during a turn.* Each handoff can leave the cube about 1-2 degrees off
   square in the gripper. A two-pad grip does not correct a tilt about the line between its pads, so the tilt is
   passed on. When the next face turn starts, the cube's core snaps back towards square. The check sees that snap as
   too much core rotation (more than 2.0 degrees). It happened in both failed tours, and in one it also tripped the
   drift check. Evidence: fairly strong correlations in 56 turns; the replays will test it directly.
2. *An over-strict width check for two-layer grips.* In s28153 the receiving gripper closed 0.04-0.08 mm wider than
   the allowed band, twice, and the robot stopped safely. The band was set from three one-layer handoffs and never
   from two-layer grips, which close about 0.56 mm wider on average. The cube was held the whole time. Evidence:
   strong (a large, consistent difference in 36 vs 40 closures and in older development runs).

Neither cause comes from this week's fixes (drop detector, carry fixes, memory fix). Both mechanisms were already
present, below the limits, in older runs.

**What it means for later gates.** If the per-operation failure rate seen in PR2 (about 2 %) held for full solves,
a full solve (about 98 operations) would succeed about 14 % of the time and a 10-move scramble about 37 % (G6 note).
Most of that gap comes from the turn excesses (cause 1).

**The choice you will be asked to make** (each option is set out below with cost, what it lets the project claim,
risk and effect on G5/G6):

| | Option | In one line |
|---|---|---|
| A | Fix and run one more pre-registered pilot | Change the controller (and/or the planner) to stop tilts building up, then run a new 10-tour pilot under an amended round limit. |
| B | Narrow G4 to one-layer (c1) grips | Drop straddle; still needs a pilot, and cause 1 is not removed. |
| C | A statistical pass bar fixed in advance | Accept "most tours pass" with a confidence bound, fixed before any new data and disclosing that PR2's interim results were seen. |
| D | Stop G4 here | Record PR2 as a negative result with the analysis; G4 is not signed off. |
| E | A revised check, in a new pre-registration | Measure drift against the held layers, or re-base the core-rotation limit, only with a reason that does not depend on PR2. |

Options can be combined (for example B + C, or A + E). **No recommendation is given yet.** It will be written after
tours 7-10 are read and the replays have run (the last section is left empty on purpose).

**Still to come before a recommendation:** tours 7-10 (about `⟦FILL: date⟧`), the four replays (about 5 h of machine
time, one job at a time) and the four predictions D51 wrote down in advance.

---

## 1. What PR2 showed

### 1.1 Tours (`FACT`, D51 and the G6 note; holds by seed parity: odd = straddle, P-196)

| Tour | Hold | Result | First cause | Detail |
|---|---|---|---|---|
| s28151 | straddle | FAIL | turn t18 (D2, op 27): core rotation 2.195° > 2.0°, drift 1.391° > 1.0° | all 32 ops completed; final cube state correct; oracle saw the right move; logged as a missed detection (no online rule covers it, by design, P-181 R1) |
| s28152 | c1 | PASS | | |
| s28153 | straddle | FAIL | turn t2 (R', op 3): core rotation 2.155° > 2.0°; then handoff 7 (op 11): SAFE_STOP "A2/I1 failed" on both attempts (B's aperture 56.255 / 56.222 mm, band upper end 56.18 mm), state KNOWN | the A2 stop ended the tour at op 11 of 30 |
| s28154 | c1 | PASS | | |
| s28155 | straddle | PASS | | |
| s28156 | c1 | PASS | | |
| s28157 | straddle | `⟦FILL⟧` | `⟦FILL⟧` | `⟦FILL⟧` |
| s28158 | c1 | `⟦FILL⟧` | `⟦FILL⟧` | `⟦FILL⟧` |
| s28159 | straddle | `⟦FILL⟧` | `⟦FILL⟧` | `⟦FILL⟧` |
| s28160 | c1 | `⟦FILL⟧` | `⟦FILL⟧` | `⟦FILL⟧` |
| s28161 / s28162 | | `⟦FILL: only if the P-196 E_z top-up added them⟧` | | |

- Interim: 4 of 6 passed (95 % CI for the tour pass rate 0.22-0.96, D51 §3). c1 3/3, straddle 1/3 (Fisher one-sided
  p = 0.20).
- **P-200 (1) verdict: FAIL** (`INFERENCE` from the rule: two tours already failed). Final count: `⟦FILL: k of 10⟧`;
  run state `⟦FILL: COMPLETE / INCOMPLETE⟧`; kill-and-resume `⟦FILL⟧`; D8 `⟦FILL⟧`. The verdict is taken only on
  the complete set (P-203).
- Per operation (G6 note §2): PR2 interim 3 failures in 150 operations (1 tour-ending, 2 limit excesses on turns that
  completed); 0 A7d drop decisions, 0 of 29 carries failed.

### 1.2 Predictions written before tours 7-10 (D51 §7; `⟦FILL⟧` after `PILOT_DONE`)

| Id | Prediction | Result |
|---|---|---|
| T1 | straddle-minus-c1 mean B closure ≥ 0.3 mm in the new tours | `⟦FILL⟧` |
| T2 | within straddle closures, corr(A2 width, misalignment about B's approach axis) ≥ 0.5, slope 0.1-0.35 mm/° | `⟦FILL⟧` |
| T3 | over the new tours' turns, corr(z0, dz) < -0.3 and, at +x, corr(y0, dy) < -0.5 | `⟦FILL⟧` |
| T4 | any new §5.2 core-rotation or drift failure has a pre-turn offset ≥ 1.0° along its rotation axis | `⟦FILL⟧` |

### 1.3 Replays (prepared in D51 §7, not run; about 5 h in total, one MuJoCo job at a time)

| Preset | Trial, window | Pre-stated checks | Result |
|---|---|---|---|
| Q1 | s28151, TA_t18 → TURN_t18 (≈1.85 h) | V1, V2; P1a (drag during the roll?), P1b (core re-seat vs A's grip slipping) | `⟦FILL⟧` |
| Q1c | s28156, TA_t14 → TURN_t14 (≈1.55 h) | P1c (control: core moves < 0.3° in the roll) | `⟦FILL⟧` |
| Q2 | s28153, H1_7 → H2_7#2 (≈45 min) | P2b (rigid vs inter-layer twist), P2c (retry repeats the misalignment) | `⟦FILL⟧` |
| Q2c | s28155, H1_7 → H2_7 (≈48 min) | control for Q2 | `⟦FILL⟧` |

If V1 fails (trace not bit-identical), that replay is void and says nothing about the mechanism.

## 2. Root causes, with evidence levels (from D51)

| # | Cause | Evidence | Level |
|---|---|---|---|
| 1 | Orientation offsets about a gripper's pad normal are carried through handoffs and re-seated during the next turn, which shows as core rotation (and in t18 as drift). Drives both failing tours | `FACT`: in s28151 the +1.55° pre-turn offset about the face axis was built up across k15-k18; in s28153 t2 the -1.35° offset came from the receive at k2. Across 56 turns corr(z0, dz) = -0.63, corr(\|dz\|, drift) = 0.75, at +x corr(y0, dy) = -0.88 (n = 17). PR2 mean core rotation 0.91° vs 0.33° in G2 (2.7×) | `INFERENCE`, moderate to strong; replay Q1 P1b tests it |
| 2 | B's roll mismatch at receives (+1.52 ± 0.38° at straddle) plus the stiffer two-layer clamp widen B's closure; the A2 band was calibrated on 3 one-layer closures only | `FACT`: straddle closures 55.724 ± 0.199 mm (n = 36) vs c1 55.165 ± 0.102 mm (n = 40), +0.56 mm, permutation p < 1e-4; same in development history (n = 103 / 115); k7 had the largest misalignment of 36 straddle closures (3.40°) | `FACT` for the shift; `INFERENCE` for the mechanism; replay Q2 tests it |
| 3 | The limits were set outside the tour regime: drift is measured relative to the core, the 2° core-rotation limit comes from single G2 turns from a fresh grasp | `FACT`: 1° drift limit from Phase 1 E1-2 (observed 0.07°); 2° from G2 (mean 0.32°, sd 0.19°) | `INFERENCE`; replay Q1 P1b says whether the held layers really rotated |
| 4 | High turn torque on this edge (t18 had the highest of 56 turns) | `FACT` that it is the highest; causal role unclear | weak |

Also `FACT` (D51 §4): every A7d decision in the two failing tours was "ok"; no start-guard shift, slowed segment,
carry-loss or A-empty fire in any of 29 PR2 carries; controller paths unchanged from `2276c24`. `INFERENCE`: both
failures are independent of C2c, the carry fixes and the memory fix. Note: s28153 already failed §5.2 at t2
before its A2 stop, so fixing cause 2 alone would not have passed that tour.

Not shown by six tours (`INFERENCE`, D51 §3): a hold effect on core rotation (p = 0.12, not significant). c1 turns
also come close to the core-rotation limit (PR2 c1 max 1.52°, D10 c1 1.82°, i.e. 76 % and 91 % of the limit).

## 3. The options

Shared facts used below (`FACT` unless marked):
- PR2 tour wall time: 2.4-3.1 h per full tour (D10 measured 2.53 / 2.59 h; `docs/G4_SCORED_RUN_READINESS.md` on
  `g4-postpilot-prep`); a 10-tour pilot about 25-30 h (D51 §6).
- After a passing pilot, the freeze and scored run need about 69-89 h of machine time (3 h compile + 3 h provenance +
  3 h+ freeze tests + 55-74 h for the 30 scored tours + 5-6 h re-runs), plus D-3 fault smoke tours (5-8 h)
  (readiness doc, "Machine time and disk"). D45 stage 0 (P-201 (2)) is about 5.5-6 h quiet, 13-14 h loaded.
- The scored run passes only if **every one of its 30 trials passes** (rev-3 candidate §9, "PASS: every scored trial
  passes (zero tolerance)"). `INFERENCE` (independent tours, one rate): P(30 of 30) = p^30, which is 0.51 at a
  per-tour pass rate p = 0.978, 0.22 at 0.95, 0.04 at 0.90, 5 × 10⁻⁶ at PR2's interim 4/6.
- Calendar for the last fix cycle (`FACT`, decision log): D10 recorded as negative 2026-12-12 (P-193), PR2 launched
  2026-12-18 ~21:00 UTC. Development time for a controller fix is otherwise not measured (`ASSUMPTION`: of the same
  order).
- P-199 (2): any change under the frozen controller paths voids PR2 as the pilot of record. P-204 (1): whether freeze
  options E4A/E7A join the freeze set is decided together with this scope decision.

### Option A: fix, then a new pre-registered pilot under an amended P-193 (e) / P-199 (2)

- **What it is.** Address cause 1, and cause 2 if kept in scope, with the fix families of D51 §5: square the cube in
  A's grip before each turn or receive; compensate B's roll target at receives; and/or a planner cost that avoids
  handing a pad-normal error onto the turned face's axis (or exclude the worst edges, as edges 5 and 6 were,
  P-183 D1 / P-184 (1)). A per-hold A2 band (cause 2) is a threshold change: derived from development data only,
  it is post hoc for PR2 and must be stated as such.
- **What it needs.**
  - Code: controller and/or planner changes under FROZEN_PATHS (P-199 (2): PR2 stops being the pilot of record);
    development runs on development seeds only (as P-193 (c) did for the carry fixes), with a regression showing the
    clean path is otherwise unchanged where possible.
  - Decision log: amend P-193 (e) (2-round cap) and P-199 (2) (no third round); a fresh, disjoint seed range
    committed before compile (P-193 (b); P-196 audited 28151-28199 as unused, PR2 compiled 28151-28162:
    `INFERENCE` that 28163-28199 remain usable, to be re-audited); a pass rule fixed before launch (as P-200);
    disclosure that PR2's interim results were seen (P-203).
  - Machine time: replays about 5 h (already prepared); development runs not measured (`ASSUMPTION`: at least one
    regression tour plus targeted turn replays, several hours); new pilot 25-30 h; then the 69-89 h freeze and scored
    path.
- **What it would let the project claim.** If the new pilot and the scored run pass: the G4 gate as pre-registered,
  both holds, with PR2 and D10 disclosed as negative pre-freeze rounds and a third round added after amending the cap.
  **Would not** let the project claim the fix was found without looking at PR2: the fix is designed from PR2's failures.
- **Risk of failing again** (`INFERENCE`). Core-rotation margins are thin in both holds (D51 §3). Unless the fix
  raises per-tour reliability a lot, an all-pass pilot is unlikely: at PR2's interim 4/6 per-tour rate, P(10 of 10)
  ≈ 2 %; passing 10 of 10 with 80 % probability needs p ≥ 0.978 (D51 §6). The scored run then needs 30 of 30.
- **Effect on G5/G6** (`INFERENCE`). The largest gain for G6: in PR2 the turn excesses decide most of the gap
  between about 14 % (all failures, 2.0 %/op) and about 52 % (tour-ending failures only, 0.67 %/op) projected
  full-solve success (G6 note §4.1-4.2). G6 and G5 merges wait for the G4 freeze (P-201 (3)), so they slip by the
  development time + about 25-30 h + the freeze path.

### Option B: narrow G4 to c1 holds

- **What it is.** Scored tours (and the pilot) use c1 receives only.
- **What it needs.**
  - Code: `FACT` (`g4-freeze-prep`): the hold of a scored trial follows its seed parity, rule R4 in
    `scored_list.py` (P-187 #12 a: even c1, odd straddle), and `run.py` checks hold balance. Both are frozen scoring
    or runner files, not controller paths; the D-3 fault smoke tours already use c1 only (P-188 D-3 a).
  - Decision log: amend P-183 D9 ("both holds, balanced") and D2 (10 per hold); amend P-193 (e) for a pilot round
    (a c1-only pilot is still a new round, D51 §6 (b)); seeds and pass rule as in A.
  - Machine time: a 10-tour pilot 25-30 h, then the 69-89 h path. No controller development if B is taken alone.
- **What it would let the project claim.** G4 for one-layer grips only; straddle documented as a limitation with D51's
  evidence. **Would not** remove cause 1: c1 turns reach 76-91 % of the core-rotation limit.
- **Risk of failing again** (`INFERENCE`). Removes the A2 straddle issue (c1 margin 0.64 mm, more than 6 sd) and the
  higher straddle drift. PR2 c1: 0 failures in 81 operations, 3 of 3 tours. That bounds the c1 per-op rate only below
  4.5 % (95 % upper; G6 note §2.3); at that bound a 28-op tour passes 28 % of the time, at 0 % always. D10 c1 had
  4 of 64 (before the carry and A7d fixes). Six c1 tours cannot predict 10 of 10 or 30 of 30.
- **Effect on G5/G6** (`INFERENCE`). G6 draws the hold by seed parity (draft v1); to rest on a c1-only G4 it would
  also need c1-only solves (a G6 pre-registration change). Timing as A without development time.

### Option C: a statistical pass bar fixed in advance, interim viewing disclosed

- **What it is.** Replace "every tour passes" by a pass rate with a confidence bound, for the next pilot and/or the
  scored run, fixed before any new data are seen. Example (D51 §6): 16 of 20 gives a 95 % lower bound of about 0.56.
- **What it needs.**
  - Code: verdict rule changes in `verdict.py` / criteria aggregation (frozen scoring files; a freeze-time edit).
  - Decision log: a new row with the bar, N and the interval method; amend P-200 (1) for the next pilot and the
    rev-3 "PASS: every scored trial passes" rule; amend P-193 (e) if another pilot is run; state that PR2's interim
    results were seen at 6 of 10 (P-203) when the bar was chosen. PR2 itself cannot be re-judged under the new bar
    (`INFERENCE`: that would be post hoc; P-193 (a) did not re-judge D10 either).
  - Machine time: proportional to N (2.4-3.1 h per tour: 20 tours ≈ 48-62 h).
- **What it would let the project claim.** "G4 tours pass at rate x (95 % CI ...)", not "every tour passes". G4's gate
  text asks for "independent multi-move autonomous demonstrations with reproducible state traces"; whether a rate
  meets it is a reading for you to record.
- **Risk of failing again** (`INFERENCE`, binomial, independent tours). P(at least 16 of 20) is 0.15 at p = 0.667
  (PR2 interim), 0.03 at p = 0.568 (2.0 %/op over 28 ops), 0.75 at p = 0.83 (tour-ending failures only). A bar is
  only meaningful if fixed now, before tours 7-10 are read or before a new run, and the choice of bar is itself
  influenced by having seen 6 of 10.
- **Effect on G5/G6** (`INFERENCE`). Does not change executor reliability; G6 projections stay at about 14 % full
  solve / 37 % 10-move. G6's 80 % target would still need an 8.8× lower per-op rate (G6 note §0).

### Option D: stop G4 and record PR2 as a negative result

- **What it is.** Record PR2 (and D10) as negative pre-freeze results with D51's analysis, as P-193 (a) did for D10.
  No freeze, no scored run.
- **What it needs.**
  - Code: none.
  - Decision log: a row recording the result, that G4 is not signed off, and what happens to the branches waiting for
    the freeze (P-201 (3) order, the patch series of P-202 (2) / P-204, D-3 and D45 stage 0 approvals).
  - Machine time: none beyond optional replays (about 5 h) to document the mechanism.
- **What it would let the project claim.** A documented feasibility limit: physically simulated multi-move bimanual
  tours run end to end (`⟦FILL: k of 10⟧` PR2 tours passed every check), with named failure mechanisms and margins.
  **Would not** let the project claim the G4 gate, or a G6 result on a validated G4 executor.
- **Risk.** None of failing again; the risk is to scope (no G4 sign-off).
- **Effect on G5/G6** (`INFERENCE`). CLAUDE.md and the validation plan allow no phase advancement without a signed-off
  gate, so G6 (which executes through the G4 executor) is blocked unless you record a scope change. G5's offline
  perception work (D47) does not need G4 records; G5's items on injected manipulation failures would. The G5/G6
  merge order (P-201 (3), "after the G4 freeze") needs a new decision.

### Option E: a revised metric or limit, in a new pre-registration (D51 §5, cause 3)

- **What it is.** Measure non-target drift relative to the A-held layers instead of the core, and/or re-base the
  core-rotation limit for tours, with a rationale that does not depend on PR2.
- **What it needs.**
  - Evidence first: replay Q1 P1b (did the held layers move, or only the core?). Without an independent rationale this
    is post hoc (D51 §1, "Changing either limit or definition now would be post hoc").
  - Code: criteria and turn-audit changes (frozen scoring paths); the records store no per-cubie orientations
    (D51 §1), so a layer-relative drift needs a new recorded field (a controller-path change, `INFERENCE`).
  - Decision log: a new pre-registration section with the rationale; amend P-193 (e) for a pilot; disclose P-203.
  - Machine time: a pilot (25-30 h) and the 69-89 h path.
- **What it would let the project claim.** G4 under a changed metric, with the change and its timing disclosed.
  **Would not** let the project claim PR2 passed under it (post hoc).
- **Risk** (`INFERENCE`). Would remove only failures that are measurement artefacts. The A2 stop (cause 2) and real
  layer rotations remain. Reviewers may read it as moving the goalposts unless the rationale is independent.
- **Effect on G5/G6.** As A or C, depending on what is combined with it.

### Summary table (`INFERENCE`; details above)

| Option | Code under frozen paths | Decision-log changes | Machine time to a G4 verdict | Claim if it works | Risk it fails again |
|---|---|---|---|---|---|
| A fix + pilot | controller/planner | P-193 (e), P-199 (2), seeds, pass rule | dev (not measured) + 25-30 h + 69-89 h | G4 as registered, both holds | high unless per-tour p ≥ ~0.98 |
| B c1 only | scoring/runner only (R4 in `scored_list.py`, `run.py` hold balance) | P-183 D2/D9, P-193 (e), seeds, pass rule | 25-30 h + 69-89 h | G4 for c1 only | unknown (6 c1 tours); cause 1 remains |
| C statistical bar | verdict/scoring | new bar row, P-200-type rule, rev-3 PASS rule, P-193 (e) if a pilot | ∝ N (20 tours ≈ 48-62 h) | a rate with a CI | depends on bar; 0.15 for 16/20 at PR2 interim |
| D stop | none | negative-result row; G5/G6 path | 0 (replays optional, ~5 h) | feasibility limit only | n/a (scope risk) |
| E revised metric | criteria, maybe a new record field | new prereg section, P-193 (e) | pilot + 69-89 h | G4 under the changed metric | removes artefacts only |

## 4. Decisions you will be asked for (once the recommendation is written)

1. Which option (or combination).
2. If A, B, C or E: the amended round limit (P-193 (e), P-199 (2)), the seed range, the pass rule, and whether the
   replays run first.
3. E4A / E7A (P-204 (1)).
4. If D: what happens to the waiting branches and approvals (P-201, P-202 (2), P-204), and the G5/G6 path.

The reason-mapping patches (P-202 (2), P-204 (2)-(3)) change only reported failure reasons and apply only at a freeze;
they do not affect this choice.

## 5. Assistant recommendation (to be written after tours 7-10 and replays)

*(Intentionally empty.)*
