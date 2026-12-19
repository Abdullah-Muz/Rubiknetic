# G6 in one page (for the user; 2026-12-19; DRAFT, nothing decided)

**What a G6 run would show.** The two robot arms, running the frozen G4 controller, carry out a computer-made
solution of a registered scramble, turn by turn and handoff by handoff, through contact only. The simulated cube
starts in its solved assembly and the scramble is applied "on paper" by relabelling the stickers (recolouring), so a
success is reported as **"colour-solved (recoloured start)"**, never as "solved a scrambled cube". The result is a
count k of N with an exact 95 % interval; every started solve counts, every failure gets a reason, and any sign of a
hidden reset or bookkeeping fault voids the run. `PROPOSAL` (pre-registration draft v1, §1, §3.5).

**What is built and tested — with fakes only** (`FACT`, `STATUS.md`): scramble → solve → plan pipeline; compile
driver and its launcher; the runner (start / resume, caps, memory gate); the verdict with run-integrity checks; an
independently written second scorer that must agree field by field; G6 failure reasons; the seed registry; and, new
today, the reproducibility re-run (`g6_rerun.py`: one trial per stage, chosen by a fixed rule, must re-run bit for
bit). 312 tests pass (1 opt-in slow test skipped). All runs use a fake executor that replays the six D10 records.

**What has never run on the real simulation** (`FACT`): no G6 plan has been compiled, no G6 solve simulated, the
real executor adapter never called, and no full solve has been re-run to check it is bit-identical. Every time and
memory figure below is extrapolated from six-move D10 tours. D10 itself passed 2 of 6 tours with 6 of 116 operations
failing (`README.md:74`); at that rate a ~100-op solve almost never succeeds (D48 `G6_GROUNDWORK_2026-12-18.md:38-39`).
**Reliability, not tooling, is the limit.**

**Machine time** (`INFERENCE`): compile of the 10 prepared short-scramble plans 3.2-4.3 CPU-h, about 1.3-1.7 h on 3
workers (`README.md:455`); one short (10-move) solve 3.0-3.5 h on a quiet host, 4.4-5.1 h busy (`README.md:457`); one
random-state solve 6.4 / 9.4 h (D48:78); 30 random-state solves 8.0 / 11.8 machine-days at one process, 100 solves
26.7 / 39 (D48:35-36); the reproducibility re-run of one solve per stage about 9.4-14.5 h (draft v1 §7.6).

**The 8 decisions that matter most** (brief `G6_DECISION_BRIEF_DRAFT.md`; my recommendations, `PROPOSAL`)

| G-id | Question | Recommendation |
|---|---|---|
| G-7 | Seed block for G6 | trial seeds 52000-52999 (draws 752000-757999); 34000-34999 is out (G5 used part of it) |
| G-1 | Recolouring and its exact report wording | accept, with the fixed wording in `recolour.py` |
| G-2 | Short scrambles first? | yes: 10-move scrambles (~49 ops, `README.md:454`) first, then random states (~100 ops, `README.md:229`) |
| G-5 | What counts as the result | ≥ 1 verified solve + k/N with exact interval; no success-rate threshold in v1 |
| G-9 | Two G4-frozen settings G6 needs (seed guard, retry budget) | seed guard: reuse G4's runner-seed path, no edit; retry budget: your choice at sign-off |
| G-11 | Compute caps | compile ≤ 9 CPU-h, first solves ≤ 60 machine-h, block cap set after those |
| G-22 | Second, independent scorer | yes: register the combined verdict (it already caught one real gap, RS-1) |
| G-24 | Reproducibility re-run | 1 trial per stage by a fixed rule; a mismatch voids the run (INVALID, as G4 decided in P-188); the code today says RERUN_REQUIRED until you choose |

**What happens first after G4 sign-off** (`PROPOSAL`, `STATUS.md`): (1) you choose the G-9 routes, so G6 seeds and a
solve-sized retry budget can run; (2) the S1 compile of the 10 short-scramble plans, if not already done after PR2
ends (needs your approval row); (3) a partial solve and the first full short-scramble solve on development seeds,
each reported, plus the first real reproducibility re-run of one of them; (4) only then the remaining decisions,
reviews, a DECISION_LOG row and the freeze of the pre-registration (draft v1).
