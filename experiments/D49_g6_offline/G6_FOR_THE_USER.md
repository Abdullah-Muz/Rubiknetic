# G6 in one page (for the user; 2026-12-19; DRAFT; your decisions of P-202 and P-204 (4) applied)

> **This design does NOT meet the G6 gate as written.** Solves that start from a recoloured cube and use
> simulator-truth state do not satisfy VALIDATION_PLAN G6: nothing observes a scrambled cube (item 2), and the
> physical cube ends at X⁻¹, checked by the simulator's own oracle, not in an independently verified solved state
> (pass line). A result would count towards G6 items 1, 3, 4 and 5 only, and **G6 cannot be signed off on this design
> alone**. You decided this on 2026-12-19 (decision G-31, P-202); the gate text is changed only if you ask later.

**What a G6 run would show.** The two robot arms, running the frozen G4 controller, carry out a computer-made
solution of a registered scramble, turn by turn and handoff by handoff, through contact only. The simulated cube
starts in its solved assembly and the scramble is applied "on paper" by relabelling the stickers (recolouring).
**Physically, a G6 solve is a long G4 tour** (about 49 operations for a 10-move scramble, about 100 for a random
state) that starts from the solved cube and ends with the pieces at X⁻¹. A success is reported as **"colour-solved
(recoloured start)"**, never as "solved a scrambled cube". The result is a count k of N per stage with an exact 95 %
interval; every started solve counts and every failure gets a reason. Positive evidence of a hidden reset, a state edit
seen by the edit audit, or a bookkeeping fault voids the run. A cube-state discontinuity (what an unobserved physical
slip or drop leaves) fails that solve and flags the run for review, but no longer voids it (decision G-28, P-202).
Note: a hidden state edit that the audit does not catch leaves the same trace as a slip, so under P-202 it too only
fails that solve and flags the run. `PROPOSAL` (pre-registration draft v1, §1, §3.5).

**What a G6 pass would and would not claim** (review IR-1, decision G-31, decided P-202):

- It would claim: the robots executed every turn, handoff and regrasp of the registered solution through contact only,
  and the simulator's oracle saw the pieces end at X⁻¹ (checked by three code paths over that one oracle reading, by a
  second scorer and, for one solve per stage, by a bit-for-bit re-run).
- It would **not** claim: that anything observed a scrambled cube (the controller is given the scramble and the plan,
  with simulator-truth state; no camera is involved until G5); that the physical cube ends solved (its own colours end
  scrambled); or verification by anyone or anything outside the simulator.
- So v1, as written, does **not** meet VALIDATION_PLAN G6 item 2 ("system observes") or its pass line ("independently
  verified solved states"), and G6 cannot be signed off on v1 alone. Every G6 document and every verdict now says so
  (decided, P-202). A written reinterpretation of the gate (brief §7.5 a) is applied only if you ask for it.

**What is built and tested — with fakes only** (`FACT`, `STATUS.md`): scramble → solve → plan pipeline; compile
driver and its launcher; the runner (start / resume, caps, memory gate, a register of every run attempt); the verdict
with run-integrity checks; a second scorer that shares no code with the first but was written by the same team, and
must agree field by field; G6 failure reasons; the seed registry; the reproducibility re-run (`g6_rerun.py`: one
trial per stage, chosen by a fixed rule, must re-run bit for bit, else the run is INVALID); and the stage-R futility
rule (the runner refuses a scored stage-R start unless stage S has a pass). G6 also works under the clearer G4
failure-reason mapping you approved for the G4 freeze (P-202 (2)), and under the further part D of P-204 (3), each tested on a patched copy. The S1 pilot tools (D53: real-executor adapter behind approval and G4-freeze-pin gates, trial-list builder, seed check) are merged in; real starts stay switched off. The seed rows for the G6 development seeds 52000-52099 are registered (status reserved, P-215), and the re-run's rule for a chosen trial that left no record (re-run the next trial of its stage instead; P-215) is built and tested but not switched on: its first independent review (`REVIEW_G24_IVB.md`) found that it could be
gamed by a second re-run attempt; that and the other findings are fixed (`RESPONSE_REVIEW_G24_IVB.md`), and the rule
had a second independent review (`REVIEW2_G24_IVB.md`, approve with changes); its three required changes and two
recommendations are built (`RESPONSE_REVIEW2_G24_IVB.md`), and the rule stays off until a decision-log row switches it
on. 598 tests pass (measured, full run; 1 opt-in slow test skipped, 3 tests that read pilot_r2 files
skipped; 7 review probes xfailed, 3 from the first G-24 (iv) b review and 4 from the second, each asserting behaviour
that the fixes changed on purpose; the 7 strict probes of the independent review of the P-202 / P-204 changes,
`REVIEW_P202_P204_INDEPENDENT.md`, now pass after the fixes of 2026-12-19; the earlier IR-4 probe passes under your G-28 decision). All runs use a fake
executor that replays the six D10 records.

**What has never run on the real simulation** (`FACT`): no G6 plan has been compiled, no G6 solve simulated, the
real executor adapter never called, and no full solve has been re-run to check it is bit-identical. Every time and
memory figure below is extrapolated from six-move D10 tours. D10 itself passed 2 of 6 tours with 6 of 116 operations
failing (`README.md:74`); at that rate a ~100-op solve succeeds about 0.5 % of the time, so 30 random-state solves
would give no success with 85 % probability (brief §7.2). **Reliability, not tooling, is the limit.**

**Bookkeeping limit** (`INFERENCE`, both R10 rules): every run check rests on files we control. The attempt register
(hash-chained, with a heads file, and since 2026-12-22 logging every record) catches a change to one file that the
other does not repeat, but cutting back the register and its heads file together cannot be detected from the files
alone. `PROPOSAL`, not built: commit the register's head SHA-256 at each start and end of a run, so a later rewrite
would disagree with the pushed history (draft v2.1 §12).

Update from all ten PR2 tours (PR2 ended 7 of 10: FAIL); see `RELIABILITY_UPDATE_PR2_FINAL.md` (`INFERENCE`; the
interim note on six tours, `RELIABILITY_UPDATE_PR2_INTERIM.md`, is kept).
- 4 of 265 operations failed (1.51 %, CP 95 % 0.41-3.82 %). One ended a tour; the other three were turn core-rotation
  limit excesses on turns that completed. All four were on straddle tours; c1 tours had 0 of 141 (post hoc split).
- At that rate a random-state solve succeeds about 22-26 % of the time (first / cost-chosen solution) and a 10-move
  scramble about 47-48 %.
- 80 % random-state success needs about 6× fewer failures; 80 % on 10-move scrambles about 3.3×.
- If G4 were narrowed to c1 holds (option B), every solve stays plannable with the same ops and handoffs; only G6's
  hold rule would change (`C1_ONLY_PLANNING_STUDY.md`).

**Machine time** (`INFERENCE`): compile of the 10 prepared short-scramble plans 3.2-4.3 CPU-h, about 1.3-1.7 h on 3
workers (`README.md:455`); one short (10-move) solve 3.0-3.5 h on a quiet host, 4.4-5.1 h busy (`README.md:457`); one
random-state solve 6.4 / 9.4 h (D48:78); 30 random-state solves 8.0 / 11.8 machine-days at one process, 100 solves
26.7 / 39 (D48:35-36); the reproducibility re-run of one solve per stage about 9.4-14.5 h (draft v1 §7.6).

**Your decisions of 2026-12-19 (P-202), now in the draft and the code** (pre-registration draft, not in force):

| G-id | Decided | What the code does now |
|---|---|---|
| G-31 | recoloured simulator-truth solves do **not** meet the G6 gate as written | the primary and combined verdicts, the reproducibility comparison, the stage-R abandonment report and the combined-verdict command line carry the statement (the second scorer's own result does not; it is reported only inside the combined verdict); VALIDATION_PLAN unchanged |
| G-28 / G-26 | an unobserved slip fails that solve and flags the run; only positive audit evidence voids a run | both scorers fail the solve, list the flagged trials and must agree |
| G-29 | stage R only if stage S has at least one pass | the runner refuses a scored stage-R start otherwise; an abandoned R counts all its trials as failures |
| G-30 | every attempt over a registered list is declared and reported, never best-of | already so (attempt registry) |
| G-24 (iii) | a re-run that is not bit-identical makes the run INVALID | combined verdict INVALID on a mismatch; a chosen trial without a record stays RERUN_REQUIRED (sub-item (iv) still open) |

**Your three clarifications of P-202 (P-204 (4), 2026-12-19), now in the draft and the code** (brief §8.1; draft
v1 D-6..D-8; `FACT` for the code): (a) G-29 binds scored lists only, so preparation runs may measure stage R (code
unchanged; a new test runs a preparation stage-R list without a stage-S pass and refuses the same list as scored);
(b) one declared re-attempt of the reproducibility re-run is allowed, only for three pre-listed procedural causes (a
stray or partial file in the re-run folder; a re-run launched from another checkout or environment; the host stopping
the re-run before any trial began, as shown by the attempt register, not by the folder). It is refused if any
record, array or leftover of the first re-run ever differed in a comparison, and if any chosen trial began there
without a record that was compared and found equal. Every re-run logs, outside its folder, which trials began, what
each record's checksum was and which files the folder held, and every comparison is recorded before a re-attempt can
be declared, so a difference cannot be hidden by renaming, emptying or deleting anything (independent review F1,
fixed 2026-12-19). The re-attempt is declared in the attempt register before it starts; both attempts appear in every
reproducibility comparison and every combined verdict that includes the re-run; a second re-attempt is refused and a
real difference still makes the run INVALID (`g6_rerun.run_reattempt`); (c) a disagreement between the scorer's own
colour paths still makes the run INVALID (and so, since the review fix F4, does a geometric colour path that disagrees
with the scorer's own replay).

**The decisions still open that matter most** (brief `G6_DECISION_BRIEF_DRAFT.md`; all of them sorted by when they are needed: `G6_DECISIONS_SHEET.md`; my recommendations, `PROPOSAL`)

| G-id | Question | Recommendation |
|---|---|---|
| G-7 | Seed block for G6 | trial seeds 52000-52999 (draws 752000-757999); 34000-34999 is out (G5 used part of it) |
| G-1 | Recolouring and its exact report wording | accept, with the fixed wording in `recolour.py` |
| G-2 | Short scrambles first? | yes: 10-move scrambles (~49 ops, `README.md:454`) first, then random states (~100 ops, `README.md:229`) |
| G-5 | What counts as the result | ≥ 1 verified solve + k/N per stage with exact interval; no success-rate threshold in v1 |
| G-9 | Two G4-frozen settings G6 needs (seed guard, retry budget) | seed guard: reuse G4's runner-seed path, no edit; retry budget: your choice at sign-off |
| G-11 | Compute caps | compile ≤ 9 CPU-h, first solves ≤ 60 machine-h, block cap set after those |
| G-22 | Second scorer | yes: register the combined verdict (it already caught one real gap, RS-1); it is code-independent, not author-independent |
| G-24 (i), (ii), (iv) | Reproducibility re-run subset | 1 trial per stage by a fixed rule; if a chosen trial left no record, re-run the next one in the fixed ranking (code today: RERUN_REQUIRED, never INVALID) |

**What happens first** (`PROPOSAL`, `STATUS.md`): after PR2, P-201's order applies (D36 report and P-200 verdict,
merges, D-3 smoke tours, D45 stage 0; one MuJoCo job at a time), and this branch is merged only after the G4 freeze.
Then: (1) you choose the G-9 routes, so G6 seeds and a solve-sized retry budget can run; (2) the S1 compile of the 10
short-scramble plans (feasibility only, never simulated for G6; needs your approval row); (3) a partial solve and the
first full short-scramble solve on development seeds, each reported, plus the first real reproducibility re-run of one
of them (proposed as one pilot, with commands, time and stop rules: `S1_PILOT_PLAN.md`); (4) only then the remaining
open decisions, reviews, a DECISION_LOG row and the freeze of the pre-registration.
