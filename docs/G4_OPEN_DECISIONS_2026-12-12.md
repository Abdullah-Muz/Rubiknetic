# G4: every decision still open after P-187, one brief (2026-12-12)

> **Status note (2026-12-22, docs-status-sync):** the items here were settled or overtaken by P-188 and later rows. PR2 failed 7/10 (P-207); P-209 raised the pre-freeze round cap to 3 and PR3 (10 fresh tours, c1 one-layer receives only, 10 of 10 to pass) is the final round (P-209 to P-212); the replays are deferred until after PR3. Kept as written. **Update 2027-01-01:** rounds 3 and 4 passed 10 of 10 (unscored; round 3 only under an exception; P-223, P-287), and G4's rules and robot program are frozen (P-312). The scored run has not been flown; G4 is not passed.

**Status: `PROPOSAL`, not a decision.** Written 2026-12-12 (about 06:20 UTC) against `main` `379904c` (P-187), and
updated for `4fbb1cf` (the revision-3 candidate `E9_scored_g4/PREREG_REV3_CANDIDATE.md`, "Cand.", with its Appendix Z
contradictions at lines 1255-1310). The D10 pilot runs from this working tree. Static reading only: no simulation, compile, test or git write. This file is
the only file written. Labels as `CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. An item counts as decided
only when `docs/DECISION_LOG.md` records it.

**Pilot state (`FACT`, read-only, 06:16 UTC):** `pilot_d10/run/results/STARTS.txt` has one line (k=1, head `e3fa63b`,
2026-12-12T04:50:25Z, `present: []`). `logs/start1.log` says "6 of 6 trials to run". There is no record yet.
`git status --porcelain` lists only two untracked paths, `E9_scored_g4/PREREG_REV3_CANDIDATE.md` and
`pilot_d10/run/`. Neither is a `FROZEN_PATHS` entry (`run.py:77-123`).

**Sources.** Addendum = `experiments/E9_scored_g4/DRAFT_REV3_ADDENDUM_2026-12-11.md` (`b8717e1`). PR =
`docs/G4_PREREVIEW_2026-12-11.md` (`e3fa63b`). Sheet = `docs/G4_FREEZE_STATUS_2026-12-11.md`; its §2 numbers the
critical-path **steps 1-14**. P-186 and P-187 are rows 265 and 266 of `docs/DECISION_LOG.md`. Draft L<n> =
`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`. PF = branch `g4-prereview-fixes` (`8cf86da`). LW = branch
`g4-lowmem-wait` (`7060f9e`).

**List check.** P-187's "Still open" sentence names: rank 8 (G-1), D38 tolerance (G-4), D-1..D-6, R3-79, and the scored
`min_free_mem_gb`. All are below. More items need the user and are not decided:
- **X-3** (= Cand. X-3): a log line stating that P-186 (6) supersedes part of P-168 R-2.
- **O-2:** declaring the pilot closed.
- **O-3:** the choice between G-1 options b and c. It is folded into G-1.
- **X-1, X-2** (Cand. §9.2 lines 944-947, Z items 4-5): the D6 category of `no_eligible_fault_op`, and the label of
  a missing §7.6 result.
- **T-split** (Z item 2): the freeze test-process split.
- **F-order** (Z item 9): the order used to assign failure reasons.

The coordinator flagged X-1, X-2, X-3, T-split and F-order. Each was checked against the sources cited in its section.
Items that need no answer are listed in §3.

---

## 1. Summary

| ID | Question (short) | Recommendation (`PROPOSAL`) | Answerable | Unblocks (sheet step) |
|---|---|---|---|---|
| D-1 | TF1: does a retry at another handoff fail S6? | **a**: yes, fails (as coded) | now | 6, 8 |
| D-2 | TF2-TF5: judge handoffs and reorients before the fault under §5.3? | **a**: judged | now | 6, 8 |
| D-3 | Fault smoke runs through `run.py` before the freeze? | **a**: yes, 5 tours on used c1 seeds | now | E (between 9 and 12) |
| D-4 | Smoke mode with a dirty frozen path | **a**: refuse, and log porcelain | now | 6, 8 |
| D-5 | Env-gated tests at the freeze | **a**: run them all | now | 8, 12 |
| D-6 | What follows a NOT PASSED | **a**: conditions for any re-attempt fixed now | now | 8, 10 |
| R3-79 | Base and path list of the zero-diff rule | **a**: `e3fa63b`; `src` = `FROZEN_PATHS` entries | now | 13 (saves about 2 h) |
| G-1 | Rank-8 carry | **c**: 10 mm carry gate, decided now whatever the pilot shows; else pre-commit rule §2.8 | now (or rule now, apply after) | 4 → 6, 7, 8 |
| G-4 | D38 end-grasp tolerance in G4 | **a**: keep 1e-6 for G4; 1e-4 is a G6 question | now | 7 |
| MEM | Scored `min_free_mem_gb` | **a**: mechanical from the D36 field; no further question | rule now, value after | 7, 8, 14 |
| X-3 | Log the supersession of P-168 R-2 by P-186 (6) | **yes** | now | 8 |
| O-2 | Declare the pilot closed | when D36 says `COMPLETE` | after pilot | 2 → 6 (merges) |
| X-1 | D6 category of a `no_eligible_fault_op` skip | **a**: "excluded"; reasons listed separately | now | 6, 7 |
| X-2 | A registered §7.6 key with no identical result | **b**: PROVISIONAL (as PF) | now | 6, 8 |
| T-split | Is the separate G3 test process a clarification of #16 a? | **yes**: a clarification (4 processes) | now | 8, 12 |
| F-order | Failure-reason order | **a**: section order, as FRP Q2 / #8 a | now | 6 |

---

## 2. Items

### 2.1 D-1: a successful A2/I1 retry at another handoff in a TF1 tour
- **Question.** In a TF1 tour, does a successful retry at a handoff other than the faulted one fail S6?
- **Options.**
  - a) It fails S6. This is how the code works now.
  - b) It is allowed and reported, as in a clean tour. The bounds of ≤ 1 retry per handoff and ≤ 3 per tour still
    apply.
- **Evidence (`FACT`).**
  - The draft says S6 is "exactly one retry at the faulted handoff" (L316). D4 (a) allows a successful retry in
    clean tours (L277-279).
  - The code fails such a tour: `analyze_faults.py:475-476` (`no_retry_elsewhere`, `rec_retries_eq_1`), used by
    `criteria.py:910-933`. It is tested by `tests/test_g4_fault_analysis.py:99`.
  - PR R1 (lines 126-139). The addendum's R3-56 (lines 223-232) and §5 item 8 (lines 549-550) note that S6 also reads
    as "one retry in the tour".
- **Recommendation: a.**
  - No code change. The text gets one clarifying clause.
  - It is the stricter rule, so it can only lower P(PASS); it cannot inflate a claim.
  - It agrees with P-187's stricter TF1 choice (N-R3-1 b).
  - Disclose in §5.5 that TF1 is stricter than a clean tour on retries elsewhere.
- **Cost.** a: text only. b: a criteria override and one test, about 1-2 h of main-session work (`INFERENCE`).
- **Unblocks.** Step 6 (criteria code) and step 8 (R3-56 text).

### 2.2 D-2: operations before the fault in TF2-TF5
- **Question.** Are the handoffs, reorients and carries completed before the faulted op in TF2-TF5 tours judged
  under §5.3 (support, contacts, retries)?
- **Options.**
  - a) Judged; a failure there fails the trial.
  - b) Not judged; disclosed in §12.
- **Evidence (`FACT`).**
  - Draft L291-292: "TF2-TF5 tours are not judged under §5.3".
  - Penetration is already judged in every phase (`criteria.py:1012-1020`). Contacts are judged only through TF1's S6
    (`criteria.py:1021-1023`).
  - PR R2 (lines 141-150). Addendum R3-57 (lines 234-241).
  - P-187 #9 a already judges pre-fault **turns** and fails the trial on them.
- **Recommendation: a.**
  - It is consistent with #9 a. These are ordinary clean-path operations.
  - Without it, a robot-stand contact before the fault would pass. This is the edge-6 failure mode (D28 README:242,
    274).
  - Boundary: ops whose index is below the fault op index. The faulted op itself stays under S1-S6.
- **Cost.** `criteria.fault_criteria` (`:991-1027`) plus a test, about half a day of main-session work (`INFERENCE`).
  No machine time. The clean pilot records are not affected.
- **Unblocks.** Steps 6 and 8.

### 2.3 D-3: fault-kind smoke runs through `run.py` before the freeze
- **Question.** Do you authorise a new simulation, using no new seeds? One record of each fault kind TF1-TF5 would go
  through `run.py smoke` at the code to be frozen, then `verdict.py --mode smoke`, with the R3-59 audit-hook worker
  riding on one of them.
- **Options.**
  - a) Yes.
  - b) No. Disclose that the scored run is the runner's first fault run.
- **Evidence (`FACT`).**
  - The D10 trial list holds 6 clean tours only (`pilot_d10/trials.json`).
  - PR R7 (lines 202-211): TF1, TF3, TF4 and TF5 have never run through the runner, and no TF1 record has
    `phase_end_core_pose`.
  - P-187 N-R3-1 b now pose-judges TF1's faulted handoff after its retry. That rule has therefore never met a real
    record.
  - The seeds are in `SEEDS_OK` (`seq_tour.py:72`, 28100-28199). Addendum R3-61 (lines 280-289) and §5 item 7
    (lines 547-548).
- **Recommendation: a.** Seed rule, fixed now: the c1 seed of each kind from the fault pilot, 28135 TF1, 28137 TF2,
  28139 TF3, 28141 TF4 and 28143 TF5 (`experiments/D28_g4_planner/README.md:241-274`; P-181 Q4).
  - Their plans are recompiled with the final allowed set (after G-1). The edge-6 plans that the fault pilot used
    are not reused.
  - 28143 also re-tests the P-184 TF5 fix: before that fix it failed S1.
  - Reason: a fault-path bug found only in the scored run makes that run INVALID or forces a new revision. That costs
    about 78 h of scored run (sheet step 14), against about 5-8 h here.
- **Cost (`INFERENCE`).**
  - Compile 5 plans: about 0.4 h. Scale: 6 plans took 1598 s on 3 workers (FRP 10.4).
  - TF1 runs a whole tour: about 2.5-3.3 h, the modelled range of the pilot plans (D35 README:140-145).
  - TF2-TF5 stop at the fault: about 0.5-1 h each (R3-61).
  - Total about 5-8 h serial. These hours are not D10 or scored hours, so they fall outside the P-187 #18 cap.
- **Unblocks.** Addendum §4 step E (line 507), between sheet steps 9 and 12. The freeze waits for it.

### 2.4 D-4: smoke mode and a dirty frozen path
- **Question.** Every smoke STARTS line records `git status --porcelain -- FROZEN_PATHS`. Should a dirty frozen path
  at a start be refused, or only flagged?
- **Options.**
  - a) Refused.
  - b) An integrity finding.
- **Evidence (`FACT`).**
  - A smoke run's commit is `head+"+smoke"`, with no clean check (`run.py:989`). Resume compares commits only
    (`:645-649`).
  - Scored mode already refuses a dirty tree (`:937-940`).
  - PR R8 (lines 213-223). Addendum R3-62 (lines 291-301).
- **Recommendation: a.**
  - Under N-R3-6 a, smoke records (the D10 pilot, the D-3 runs) are re-judged as evidence for the frozen code. They
    need the same clean-tree guarantee as scored mode.
  - Development runs that need a dirty tree use the `seq_tour` command line, not `run.py`.
  - The running pilot cannot get this check retroactively. The tree was clean on frozen paths at 06:16 UTC (header).
    D36 §b diffs the commits of every start (D36 README:57).
- **Cost.** About 1-2 h of main-session work for code and a test (`INFERENCE`).
- **Unblocks.** Steps 6 and 8. It protects D-3.

### 2.5 D-5: environment-gated tests at the freeze
- **Question.** For the freeze's "all tests, 0 skipped" (P-187 #16 a), do the `G3_SLOW`, `RUBIKNETIC_SLOW` and
  `RUBIKNETIC_VERIFY_G2` tests run, or are they listed as skipped by design?
- **Options.**
  - a) Run all of them.
  - b) List them by node id as skipped by design; any other skip fails the freeze.
- **Evidence (`FACT`).**
  - Gates: `test_g3_env.py:37` ("~10 min each"); `test_g3_residual.py:35-36` ("~25 min measured");
    `test_g3_magnets.py:37-38` (two trials, "~10 min each"); `test_cube_logic_solver.py:26` ("long batch", no time
    given); `test_verify_tools.py:3, 204` ("about 15 s").
  - Addendum R3-51 (lines 118-137). PR R12 (lines 262-268).
- **Recommendation: a.**
  - #16 a says "0 skipped". Option b would quietly redefine that decision.
  - The cost is small next to the scored run.
- **Cost (`INFERENCE`, from the docstrings).** At least about 1 h of MuJoCo tests, plus the unmeasured solver batch.
  It needs the `rl` group and the git-ignored robot model.
- **Unblocks.** Step 8 (R3-51 text) and step 12 (freeze tests).

### 2.6 D-6: what follows a NOT PASSED
- **Question.** What is pre-committed now about what follows a scored NOT PASSED?
- **Options.**
  - a) Fix the conditions now.
    - The NOT PASSED is the G4 result, reported in full and kept as a negative result (`CLAUDE.md`). Failure RCA on
      the scored records is allowed for diagnosis only.
    - G4 stays unsigned.
    - Whether to try again is the user's call at that time. Any re-attempt needs:
      - a new revision, review rounds and a freeze;
      - a new pilot only if controller paths change (as N-R3-6 a);
      - a fresh seed sub-block inside 33000-33999 (P-183 D3), registered before the run and never compiled for
        scoring or simulated;
      - every attempt and its verdict reported, with no best-of selection.
  - b) Report only: G4 closes as NOT PASSED and the user chooses the next phase. Precedents: P-37 (M4 NOT PASSED,
    then M5) and P-166 (G3 closed neutral).
  - c) Re-run the same seeds after a fix. **Not recommended:** those seeds are no longer held out.
- **Evidence.**
  - `FACT`: draft L340-342 (PASS = every scored trial passes) and L421-422. The latter already requires "a new
    revision, review, freeze and a fresh run in an empty folder" after an INCOMPLETE run.
  - `INFERENCE`: P(PASS) is 0.74, 0.40 or 0.21 at a per-tour failure rate of 1, 3 or 5 % (addendum R3-71, lines
    365-372). A NOT PASSED is therefore a realistic outcome. PR M6 (lines 306-312).
- **Recommendation: a.** It extends the draft's existing INCOMPLETE rule to every NOT PASSED. It also blocks seed
  reuse, and it does not pre-commit the user to a re-attempt.
- **Cost.** Text only (R3-71).
- **Unblocks.** Step 8, and step 10 (a reviewer will ask).

### 2.7 R3-79: base commit and path list of the zero-diff rule
- **Question.** Two parts:
  - Is the base of the recorded `git diff` `e3fa63b` (the pilot commit)?
  - Does "`src/rubiknetic`" in the controller-path list mean the `FROZEN_PATHS` entries only (`__init__.py`,
    `cube_physics`, `cube_logic`; `run.py:122`)?
- **Is it already implied? Partly.**
  - **Base: yes.** N-R3-6 a says "<pilot commit>", and the pilot commit is `FACT` `e3fa63b` (STARTS k=1). This holds
    unless P-186 (4) forces a pilot rerun; the rerun's commit would then be the base.
  - **Path list: no.** P-187 #14 a speaks of the "merge-commit" regression (`de6b231`), and brief #14's list names all
    of `src/rubiknetic`. Read literally, the diff is already non-empty. `FACT`, checked now: `git diff --name-only
    de6b231 e3fa63b` over the controller paths lists only `src/rubiknetic/cube_solve/{__init__,facelets,solver}.py`
    (`a49d119`). Over the three `FROZEN_PATHS` entries it lists nothing.
  - G-3 (P-187) keeps `cube_solve` out of every G4 frozen path. That fits the narrowing but does not state it.
  - Cand. Z item 3 (lines 1263-1266) reaches the same reading, and Cand. §9.2 (lines 941-943) keeps R3-79 open.
  - So N-R3-6 a implies the base but not the path set.
- **Options.**
  - a) Accept R3-79: one diff from `e3fa63b` over the narrowed list. Also record the `de6b231` → freeze diff over the
    same list for #14. Both must be empty.
  - b) Literal reading: rerun the regression and `indep_check` at the freeze.
- **Recommendation: a.**
  - `cube_solve` is not on the scored path (addendum R3-58, lines 252-256, grep).
  - Option b spends machine time on a guaranteed-empty physics change.
- **Cost.** a: none. b: about +2 h of machine time (brief #14 b; sheet step 13).
- **Unblocks.** Step 13 (whether to rerun) and step 8 (R3-39 item 5 text).

### 2.8 G-1: the rank-8 carry (A `p97:n-x:y+y → n+y:y+z`)
- **Question.** Should the scored allowed set keep greedy rank 8, remove it by list, or remove it by a 10 mm
  carry-only, no-hull stand gate in `Compiler.carry`?
- **Options** (addendum R3-54, lines 181-204):
  - a) Keep it, disclosed.
  - b) Exclude it by the edge list.
  - c) The D35 gate.
- **Evidence (`FACT`).**
  - Rank 8's static no-hull stand clearance is 0.9-1.2 mm on all 13 compiled paths. Excluded edge 6 sits at 1.2 mm and
    had 6 contacts in 8 runs (D35 README:51-52).
  - The 0/11 prior runs were all on one right-knuckle path. The pilot's 3 uses are on left-knuckle paths never
    simulated before: `seq_528146` ops 4 (1.22 mm) and 12 (0.87 mm), and `seq_528147` op 4 (0.87 mm)
    (D35 README:72-81).
  - Any stand contact fails a tour (draft L267, "none"). One failing tour makes the run NOT PASSED (L341-342).
  - b and c give the **same allowed set and the same plans** on present data (D35 README:85-86, 109-111). No edge has
    some paths passing and others failing, and any carry threshold in (1.2, 31.8] mm removes exactly rank 8 and
    edge 6 (D35 README:95-97).
  - An all-motion or hull gate makes every draw unplannable (D35 README:112-113).
- **Cost of excluding (b or c), `FACT`, modelled planner hours (D35 README:118-133, 138-147).**
  - Six-move draws 533000-533999: 1000/1000 stay plannable; handoffs go from 14.57 to 17.26 (+2.69); +0.21 h per draw.
    `gate_cost.json` `six_move_533000.P184_minus_rank8.paired_vs_base.draws_costlier` = 732/1000.
  - G6 (t20): +0.68 h per solve (dev) and +0.74 h (held-out). All 80 scrambles stay plannable.
  - Pilot: s28146 +0.10 h and s28147 +0.31 h. Neither becomes unplannable.
  - `INFERENCE`: the 30 scored draws are a subset of 533000-533999 (FRP 10.4), so the scored run gains at most
    30 × 0.21 ≈ 6.4 h on the ~78 h of sheet step 14. Fault tours stop early, so the real gain is smaller.
  - Code under c: the gate in a new compiler version (D38 caveat 1), tests and the per-op recorded value. About half a
    day of main-session work (`INFERENCE`). The kinematic check is cheap: D35 measured 242 motions in 309 s
    (README:197).
- **Exposure if kept (`INFERENCE`).**
  - A tour uses rank 8 whenever removing it would raise the plan cost. That happens in 732/1000 draws, so about 22 of
    the 30 scored tours would carry rank 8 at least once.
  - With per-carry contact probability p, P(at least one contact) = 1 − (1 − p)^22. That is 20 % at p = 1 %, 68 % at
    5 % and 99.5 % at 21.5 %.
  - 21.5 % is the Wilson 95 % upper bound for 0 contacts in 14 runs (3.84 / (n + 3.84)), which is what a contact-free
    pilot would leave (D35 README:165).
  - Bringing that bound to ≤ 5 % needs about 73 contact-free left-knuckle rank-8 runs; ≤ 2 % needs about 189. Neither
    fits the G4 budget.
- **Pre-committed reading rule (`PROPOSAL`)**, applied to `experiments/D36_pilot_report/results/d10_pilot_final.json`,
  key `d_stand_contact` (built at `report.py:695-747`; the highlight edge is set at `:67`).
  - **Numbers that decide it:**
    - `highlight.n_executed` = E (3 expected);
    - `highlight.n_robot_stand_contact` = C;
    - per carry, `highlight.occurrences[*].robot_stand_total` (summed over C1_park, C2_carry and C3_unpark,
      `:715`).
  - **Reported but not deciding:** `highlight.occurrences[*].any_contact_total`, `by_edge`,
    `stand_contact_outside_carries`.
  - **Rule:**
    - R1: C ≥ 1 → exclude (c), and record that the pilot repeated edge 6's pattern.
    - R2: C = 0 and E = 3 → exclude (c). 0/14 does not bound the risk; keep (a) is open only as an explicit acceptance
      of the risk above.
    - R3: E < 3 (a tour stopped before a rank-8 carry) → as R2, and list the carries that did not run.
    - R4: any `robot_stand` contact on another allowed edge, or outside carries → a separate RCA item for the user.
      It does not change G-1.
  - **No pilot result leads to "keep".** "Keep" would need a far larger contact-free sample than G4 can afford.
- **Recommendation.** **Decide c now, unconditionally.** The pilot's rank-8 numbers are then reported and disclosed,
  not used to choose.
  - Deciding before the result removes the "chosen after seeing pilot data" disclosure that PR B3 asks for (lines
    87-95), at least for the choice itself.
  - c rather than b: the plans are the same now, and the gate also protects postures never compiled (D35 README:211).
    G6 compiles new plans all the time.
  - b is acceptable if you want no `compile.py` change before G4.
  - If you prefer to wait, approve the rule above now. Applying it after the pilot is then mechanical.
- **Unblocks.**
  - Step 4.
  - Then: step 6 (the gate code under c); step 7 (the scored compile needs the final allowed set; addendum §4 C,
    line 498); step 8 (R3-54 text, §0 item 14, §6 hours); D-3's plans.

### 2.9 G-4: D38 carry end-grasp tolerance
- **Question.** Does the G4 compiler keep `atol=1e-6` for the end-grasp match, or move to `CARRY_END_ATOL = 1e-4`?
- **Options** (addendum R3-78, lines 416-422):
  - a) Keep 1e-6 for G4. The 1e-4 question waits for a G6 compiler version.
  - b) 1e-4 in a G4 compiler version.
- **Evidence (`FACT`).**
  - D38's failures come from landing at `n-y:y+z` after a D30/D33 rank-3 or rank-4 carry (D38 README:24-28, 41-46).
    That carry (`n-x:y+y → n-y:y+z`) is not in the G4 allowed set: D35's allowed carries are greedy ranks 2, 3 and 8
    plus run carries (D35 README:51-55).
  - 1e-4 leaves every passing committed carry identical (44/44 inputs, 1,097 ops; D38 README:58-65). Plan-level
    identity is not shown: 87 of 263 plans have DFS dead ends (caveat 2, D38 README:122-127).
  - The G4 compiler at 1e-6 compiled 100/100 batch sequences (D28 README:91-94) and 6/6 pilot plans.
- **Recommendation: a.**
  - G4 gains nothing measurable from 1e-4.
  - Option b would make the scored plans come from a compiler the pilot did not use, and needs its own regression.
  - D38 itself proposes 1e-4 "for a G6 compiler version only" (D38 README:110).
  - Any rare 1e-6 compile failure among the 30 scored draws is a counted `compile_failure` skip (P-187 N-R3-8 a,
    #13 a), inside D6's 5 %.
- **Regression still needed.**
  - Under a: none for G4. In G6, the caveat-2 recompile regression is needed: 264 plan files, about 19-20 h on
    3 workers (`INFERENCE`, from 1598 s per 6 plans on 3 workers).
  - Under b, before step 7: recompile at least the 6 pilot plans and the 30 scored draws at both tolerances and
    compare them op by op. That is about +2.8 h (`INFERENCE`), plus caveat 2's batch if you require it.
  - Interaction with G-1 c: both are `compile.py` changes. Under G-4 b they must share one new compiler version and
    one regression.
- **Unblocks.** Step 7 (the compiler the scored list is compiled with).

### 2.10 MEM: the scored `min_free_mem_gb`
- **Question.** After the pilot, is the value read mechanically from the D36 report, with no further question?
- **Rule (decided, P-186 (2)).**
  - `min_free_mem_gb` = max(2.0, 1.5 P) rounded up to a multiple of 0.5 GB.
  - P = the largest `peak_rss_mb`/1024 over the D10 records.
  - The units are GiB, labelled GB (`run.py:393, 403`). Addendum R3-47 (lines 46-64).
- **Field (`FACT`).** In `d10_pilot_final.json`:
  - P comes from `c_resources.peak_rss_mb_max` (`report.py:619-621`).
  - The value is `c_resources.memory_rule_candidates_gb.a` (`:624`).
  - The code computes `max(2.0, ceil(1.5 P / 0.5) · 0.5)` (`report.py:482`). That is R3-47's reading, with no
    whole-GB ceiling first, although its label text says "ceil(1.5 P)" (`:70, :484`).
  - `peak_rss_mb` is each spawned worker's `ru_maxrss`; the parent's RSS is not recorded (`:626`).
  - Under #15 a (one worker) the threshold covers one tour. R3-32's 2P variant is moot.
- **Recommendation: a.** Mechanical: the value is recorded in the next log row and in the scored config.
  - One exception goes back to you: P is missing from any complete record.
  - There is no second exception for "the value exceeds the free memory the machine usually has (9-13 GB, D35
    README:193)": the wait (P-186 (3)) handles that.
- **Cost.** None.
- **Unblocks.** Step 7 (scored config), step 8 (R3-47 value) and step 14.

### 2.11 X-3: supersession of P-168 R-2 (PR M5)
- **Question.** Should the next DECISION_LOG row state that P-186 (6) ("no full-state dump") replaces P-168 R-2's
  "keep state to re-render camera views … after each handoff"?
- **Evidence.**
  - PR M5 (lines 298-304) and addendum R3-70 (lines 354-363).
  - P-187 does not state it (`FACT`, row 266).
  - Cand. lists it as X-3 (lines 948-949) and as Z item 15.
- **Recommendation: yes.** One sentence in your log. The draft text is R3-70.
- **Cost.** None.
- **Unblocks.** Step 8.

### 2.12 O-2: declaring the pilot closed (after the pilot)
- **Question.** When is the pilot "closed"? Until then no `FROZEN_PATHS` commit can land, including the LW and PF
  merges (addendum §4 A-B, lines 478-484).
- **Evidence (`FACT`).** `run_pilot.sh` writes `logs/PILOT_DONE` **whatever start 2's exit code is** (last line). So
  `PILOT_DONE` does not mean 6/6.
- **Recommendation.**
  - Close the pilot when the D36 report's `status.run_state` is `COMPLETE` (6 records, each with a ledger line; D36
    README:37-38).
  - If it is `INCOMPLETE`, you choose: a manual resume (starts 3-6 remain, draft L421) or abandon. Abandoning goes back
    to the P-186 (1) design.
- **Unblocks.** Step 2, then the step-6 merges.

### 2.13 X-1: the D6 category of a `no_eligible_fault_op` skip
- **Question.** D6 reports two counts. Which one does a skipped fault draw with no eligible fault op go into?
- **Options.**
  - a) "excluded".
  - b) A third reported count, beside "excluded" and "compile failure".
- **Evidence (`FACT`).**
  - P-187 #13 a counts the skip toward D6's 5 % and names no category.
  - The draft's stop rule (L172-174) takes "excluded or fail to compile" together, against 5 %. Both counts are
    reported (L171).
  - PF's `scored_list.py`: `D6_CATEGORIES = ("excluded", "compile_failure", None)` (line 91), and the R8 test sums
    excluded + compile_failures (lines 292-294) (`git show 8cf86da:…`). Cand. §3.3 (6) is at lines 311-315, Z item 4
    at lines 1267-1268.
  - All six D10 plans have an eligible op for every fault (Cand. line 306, citing FRP §0).
- **Recommendation: a.**
  - #13 a is met with no code change: the manifest maps the reason to "excluded".
  - The 5 % test is the same under a and b.
  - The split stays visible: every skipped-draw entry carries its `reason` (P-187 format), and the report lists
    reasons.
- **Cost.** a: none. b: a third category in `scored_list.py` and `verdict.py`, plus tests, about 1 h of
  main-session work.
- **Unblocks.** Step 6 (the registered vocabulary) and step 7 (the scored list).

### 2.14 X-2: a registered §7.6 re-run key with no identical result
- **Question.** When a registered re-run trial has no identical selfcheck result, is the run INCOMPLETE (addendum
  R3-60, lines 272-274) or PROVISIONAL (PF)?
- **Evidence (`FACT`, `git show 8cf86da:experiments/E9_scored_g4/verdict.py`).**
  - A missing key leaves the `selfcheck` input pending (lines 166-175), so the verdict stays PROVISIONAL
    (`final: false`, lines 18-20).
  - A supplied non-identical result makes the run INVALID (lines 14-15, `sc_probs` into integrity at line 248).
    R3-60 says the same, so non-identical results are not in dispute.
  - The draft defines INCOMPLETE as "a manifest trial without a record", which becomes NOT PASSED after the last
    allowed start (L340).
- **Options.**
  - a) INCOMPLETE, as R3-60.
  - b) PROVISIONAL, as PF.
- **Recommendation: b.**
  - A missing re-run is an input the verifier has not received yet. It is not a scored trial without a record.
  - Labelling it INCOMPLETE would tie it to the 6-start cap, which concerns `run.py` starts, not `selfcheck.py`.
  - Either way the verdict is not final and cannot be reported as the G4 result.
  - R3-60's fixed results folder still applies (§3), so the operator cannot leave a result out.
- **Cost.** b: none; one sentence in §7.6. a: a `verdict.py` change and a test.
- **Unblocks.** Step 6 and step 8 (§7.6 text).

### 2.15 T-split: the freeze test-process split
- **Question.** P-187 #16 a reads "one process per frozen G1/G2 file plus one for the rest". Is a separate G3 process
  a clarification of that, or a new decision?
- **Evidence (`FACT`).**
  - The brief's #16 a (`docs/ROADMAP_DECISION_BRIEF_2026-12-10.md:100`) gives the reason for the split: a known
    module-cache interaction.
  - The Rev3 N-R3-4 recommendation (`DRAFT_REV3_PROPOSAL.md:104`) says: "Combined with brief #16 a: one process per
    frozen G1/G2 test file, one for the G3 RL tests, one for the rest". P-187 approved N-R3 "as recommended".
  - PR R12 (lines 262-268): the G3 tests need the `rl` group, so "the rest" without that group would skip them.
  - Cand. Z item 2 is at lines 1260-1262.
- **Recommendation.** **A clarification (`INFERENCE`).**
  - The approved N-R3-4 recommendation already contains the 4-process split.
  - The split exists only so that the G3 tests run, and are not skipped, with their dependency group installed.
  - It keeps "0 skipped" literal and loosens nothing.
  - Answer "yes" to confirm. D-5 decides the environment variables of the same processes.
- **Cost.** None.
- **Unblocks.** Step 8 (§7.8) and step 12.

### 2.16 F-order: which failing criterion gives the reported failure reason
- **Question.** Is the reason taken from the first failing criterion in section order (FRP Q2), or from the first
  table row that matches any failing criterion (PF)?
- **Evidence (`FACT`).**
  - FRP Q2 (`FREEZE_READINESS_PROPOSAL.md:79`), adopted by P-187 #8 a, says: "the **first failing criterion id** in
    the order 5.1 → 5.2 → 5.3 → 5.4 → 5.5 → 8, by a fixed table".
  - PF's `criteria.failure_reason` returns "the first row, in registered order, whose regex fully matches one of the
    failing criterion ids" (`git show 8cf86da:experiments/E9_scored_g4/criteria.py`, lines 1135-1146).
  - The rows "any penetration" and "any contacts" span sections, so the two rules can disagree (Cand. Z item 9,
    lines 1285-1288).
  - The reason is reported only and is never part of pass/fail (FRP Q2).
- **Options.**
  - a) Section order, as decided: sort the failing ids by section, take the first, look up its row. Within a section,
    use the order in which the criteria appear in the draft's §5.x text (my addition: the decided rule does not fix
    within-section order).
  - b) Table-row order, as PF, recorded as an amendment of #8 a.
- **Recommendation: a.** It is what #8 a approved, so the PF code is brought in line and #8 a needs no amendment.
- **Cost.** About 1 h of main-session work for the code and a test.
- **Unblocks.** Step 6.

---

## 3. No answer needed (mechanical, moot or decided), unless you object
- **R3-49 / N-R3-1 conflict.** Closed by P-187 N-R3-1 b ("extends P-186 (4)").
- **R3-60 (PR R6), the selfcheck result folder.**
  - PF registers the re-run keys and clears `selfcheck` only when every key has an identical result
    (`git show 8cf86da:experiments/E9_scored_g4/verdict.py`, lines 64-66, 166-178).
  - It still reads the result files named on the command line (lines 117-133).
  - `selfcheck.py` still writes to a scratch folder (`selfcheck.py:9, 245`).
  - R3-60's fixed folder is `MECHANICAL` and goes into the step-6 batch. Only the missing-key label is open (X-2).
- **Moot under #15 a:** R3-63, R3-48's bracket and R3-32's 2P bracket.
- **Filled from the D36 report:** R3-67, R3-75, R3-76 and R3-77. R3-77 includes whether the 28129 record carries
  `phase_end_core_pose`.
- **The real-sim selfcheck record (N-R3-4 a).** The test defaults to `D10/s28145` (`tests/test_g4_selfcheck.py:360`).
- **G-5 (D37 resume).** Not on the G4 path (sheet §3).

## 4. Machine-time check against P-187 #18 (about 5 machine-days = 120 h for D10 plus scored, a stop-and-report trigger)
`INFERENCE`; none of these figures is a measurement:

| Item | Hours |
|---|---|
| D10 | about 17 |
| Scored run | about 78 (sheet step 14) |
| G-1 b or c | at most +6.4 |
| Total | about 101 h, leaving about 19 h for resumes |

Outside the cap:
- D-3: 5-8 h.
- Scored compile: 2.3 h (FRP 10.4).
- Freeze selfcheck: about 3 h (N-R3-4 a).
- D-5: at least 1 h.
- R3-79 b only: +2 h.

---

## 5. Answer sheet

**Answerable now** (one reply):
`D-1 a, D-2 a, D-3 a (seeds 28135/28137/28139/28141/28143), D-4 a, D-5 a, D-6 a, R3-79 a, G-1 c now (unconditional) [or: G-1 rule §2.8 approved, apply after pilot], G-4 a, MEM a, X-3 yes, X-1 a, X-2 b, T-split yes, F-order a`

**After the pilot** (only if not settled above):
`O-2: close at D36 COMPLETE [or resume/abandon]; G-1 per rule §2.8 (if not decided now); MEM value recorded from c_resources.memory_rule_candidates_gb.a`
