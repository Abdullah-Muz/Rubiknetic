# G6 in one page (for the user; 2026-12-19; DRAFT, nothing decided)

**What a G6 run would show.** The two robot arms, running the frozen G4 controller, carry out a computer-made
solution of a registered scramble, turn by turn and handoff by handoff, through contact only. The simulated cube
starts in its solved assembly and the scramble is applied "on paper" by relabelling the stickers (recolouring).
**Physically, a G6 solve is a long G4 tour** (about 49 operations for a 10-move scramble, about 100 for a random
state) that starts from the solved cube and ends with the pieces at X⁻¹. A success is reported as **"colour-solved
(recoloured start)"**, never as "solved a scrambled cube". The result is a count k of N per stage with an exact 95 %
interval; every started solve counts and every failure gets a reason. Any sign of a hidden reset or bookkeeping fault
voids the run, and **today so does a cube-state discontinuity, which is what an unobserved physical slip or drop
leaves** (decision G-28; see below). `PROPOSAL` (pre-registration draft v1, §1, §3.5).

**What a G6 pass would and would not claim** (review IR-1, decision G-31):

- It would claim: the robots executed every turn, handoff and regrasp of the registered solution through contact only,
  and the simulator's oracle saw the pieces end at X⁻¹ (checked by three code paths over that one oracle reading, by a
  second scorer and, for one solve per stage, by a bit-for-bit re-run).
- It would **not** claim: that anything observed a scrambled cube (the controller is given the scramble and the plan,
  with simulator-truth state; no camera is involved until G5); that the physical cube ends solved (its own colours end
  scrambled); or verification by anyone or anything outside the simulator.
- So v1, as written, does **not** meet VALIDATION_PLAN G6 item 2 ("system observes") or its pass line ("independently
  verified solved states") literally. Either you approve a written reinterpretation of the G6 gate for v1, or G6
  cannot be signed off on v1 alone. Both texts are in the brief §7.5; I recommend stating the second now.

**What is built and tested — with fakes only** (`FACT`, `STATUS.md`): scramble → solve → plan pipeline; compile
driver and its launcher; the runner (start / resume, caps, memory gate, a register of every run attempt); the verdict
with run-integrity checks; a second scorer that shares no code with the first but was written by the same team, and
must agree field by field; G6 failure reasons; the seed registry; and the reproducibility re-run (`g6_rerun.py`: one
trial per stage, chosen by a fixed rule, must re-run bit for bit). 369 tests pass (1 opt-in slow test skipped; 1 review
probe still expected to fail until you decide G-28; the record-format probe IR-11 is fixed). All runs use a fake executor that
replays the six D10 records.

**What has never run on the real simulation** (`FACT`): no G6 plan has been compiled, no G6 solve simulated, the
real executor adapter never called, and no full solve has been re-run to check it is bit-identical. Every time and
memory figure below is extrapolated from six-move D10 tours. D10 itself passed 2 of 6 tours with 6 of 116 operations
failing (`README.md:74`); at that rate a ~100-op solve succeeds about 0.5 % of the time, so 30 random-state solves
would give no success with 85 % probability (brief §7.2). **Reliability, not tooling, is the limit.**

**Machine time** (`INFERENCE`): compile of the 10 prepared short-scramble plans 3.2-4.3 CPU-h, about 1.3-1.7 h on 3
workers (`README.md:455`); one short (10-move) solve 3.0-3.5 h on a quiet host, 4.4-5.1 h busy (`README.md:457`); one
random-state solve 6.4 / 9.4 h (D48:78); 30 random-state solves 8.0 / 11.8 machine-days at one process, 100 solves
26.7 / 39 (D48:35-36); the reproducibility re-run of one solve per stage about 9.4-14.5 h (draft v1 §7.6).

**The decisions that matter most** (brief `G6_DECISION_BRIEF_DRAFT.md`; all of them sorted by when they are needed: `G6_DECISIONS_SHEET.md`; my recommendations, `PROPOSAL`)

| G-id | Question | Recommendation |
|---|---|---|
| G-31 | Does a recoloured, simulator-truth G6 meet the G6 gate? | not as written: say so now (brief §7.5 b); amend the gate only if you want this design to be G6 |
| G-7 | Seed block for G6 | trial seeds 52000-52999 (draws 752000-757999); 34000-34999 is out (G5 used part of it) |
| G-1 | Recolouring and its exact report wording | accept, with the fixed wording in `recolour.py` |
| G-2 | Short scrambles first? | yes: 10-move scrambles (~49 ops, `README.md:454`) first, then random states (~100 ops, `README.md:229`) |
| G-28 | Does an unobserved slip void the whole run? | no: fail that solve and flag it; only positive audit evidence voids a run (today's code voids it until you decide) |
| G-29 | Run random-state solves if short scrambles all fail? | no: start stage R only after at least one short-scramble pass, fixed in advance |
| G-30 | Re-running a registered block | not allowed: every attempt is reported; a re-attempt needs a new revision and fresh seeds (as G4 decided in P-188) |
| G-5 | What counts as the result | ≥ 1 verified solve + k/N per stage with exact interval; no success-rate threshold in v1 |
| G-9 | Two G4-frozen settings G6 needs (seed guard, retry budget) | seed guard: reuse G4's runner-seed path, no edit; retry budget: your choice at sign-off |
| G-11 | Compute caps | compile ≤ 9 CPU-h, first solves ≤ 60 machine-h, block cap set after those |
| G-22 | Second scorer | yes: register the combined verdict (it already caught one real gap, RS-1); it is code-independent, not author-independent |
| G-24 | Reproducibility re-run | 1 trial per stage by a fixed rule; a mismatch voids the run (INVALID, as G4 decided in P-188); if a chosen trial left no record, re-run the next one in the fixed ranking (code today: RERUN_REQUIRED, never INVALID) |

**What happens first** (`PROPOSAL`, `STATUS.md`): after PR2, P-201's order applies (D36 report and P-200 verdict,
merges, D-3 smoke tours, D45 stage 0; one MuJoCo job at a time), and this branch is merged only after the G4 freeze.
Then: (1) you choose the G-9 routes, so G6 seeds and a solve-sized retry budget can run; (2) the S1 compile of the 10
short-scramble plans (feasibility only, never simulated for G6; needs your approval row); (3) a partial solve and the
first full short-scramble solve on development seeds, each reported, plus the first real reproducibility re-run of one
of them (proposed as one pilot, with commands, time and stop rules: `S1_PILOT_PLAN.md`); (4) only then the remaining
decisions, reviews, a DECISION_LOG row and the freeze of the pre-registration.
