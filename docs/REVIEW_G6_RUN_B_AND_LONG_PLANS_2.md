# G6: run B and the two long plans, second look

2026-12-26. Read: `g6-offline-tools` at `1029538d` (changes since `f29108c0`). First look: `REVIEW_G6_RUN_B_AND_LONG_PLANS.md` (`00312fa5`). Nothing real was run: no MuJoCo, planner, compiler or simulation, only stand-ins. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
New tests: `docs/review_g6_run_b_and_long_plans_2026-12-26/test_second_look.py` (12 cases, all pass; "finding" means the weakness is there).

## 1. Verdict

| | Verdict |
|---|---|
| **Run B** | **READY with exactly `1029538d`** |
| **Long plans** | **READY with exactly `1029538d`** |

**One condition for both: exactly one window, opened once** (N1). The two questions to the user need a few changes first (section 4). These are words only.

## 2. The findings of the first look

**All are settled.** The account of my 21 tests is right (`FACT`, run again): 14 fail, 7 pass.
- **Ten** fail because the weakness is gone.
- **Four** fail because they call the D64 code, which was removed. I wrote them again without it: trouble with the gaps, of whatever kind, now comes after both compiles.
- **The remaining "finding" test** did use a made-up record without checksums. A real run writes them in its first line. With such a record the finished plan is found and judged, not made again.

| Part | Result |
|---|---|
| `judge_kept`, `unjudged`, `tried_before`, `answer_of` | A finished plan is judged later, by the sequence itself. One with another input, another checksum or torn is refused. An error of ours never leads to a second compile |
| `judge_for`, `judge_compile` | The same check right after the work and later. NO PLAN now comes only from the compiler itself |
| `child` | A crash is our error; TERM, HUP, INT and KILL are "from outside". The whole group ends |
| `SEQUENCE`, `LIMITS` | Both compiles first. 6.5 hours are enough for 400 steps at round 3's slowest pace (6.0) |
| `write_down`, `kept_well`, `compare_kept`, early checksum in `run` | Right. A torn file no longer blocks its plan |
| Run B's two plans | 528163 and 528165 cover all kinds, as counted in the first look |

The table for both plans together now names every case I missed, and says plainly what a failure means for S1.

## 3. New or still open: none blocks

**N1. A second window begins the same step again** (`FACT`, by tests of the parts).
- The guarded process hides its own data, so the search for other runs does not see it.
- "BEGUN, NO END" is also what a running try looks like. With the words "may begin again" in the row, a second window takes it for a cut-off try and starts beside it.
- Cost: twice the memory, a doubtful result, one of three tries.
- Run A did not have this, because it had only one try.
- **Now:** open one window, once, and look at the window, not at `--status`, before any second start. **Later, `PROPOSAL`:** a lock file that a running program holds.
- For the same reason another program of the project may not notice these runs. Nothing else should be started by hand meanwhile. I did not check whether the aiming launcher would notice.

**N2. "GAPS BAD" can also mean that our measuring program did not run.** The page then says "the compiler has missed something", which would be wrong. The reason stands in the result under `not_measured`. **Rule for the reader:** if the state is NOT_MEASURED, it says nothing about the plan. A second measuring needs a new yes, two minutes of work, and the plan is kept.

**N3. A window closed in the moment in which the finished plan is being written** (well below a second) loses the plan, although it is still in memory, and it is made again. So the sentence "a finished plan is never made again" is not quite true. Easy to repair: write it once more after the stop. Not needed for this run.

**N4. Small:**
- After GAPS BAD, DIFFERENT or CHECKS DISAGREE the sequence stands still for good. The steps after it can only be begun one by one with `--step`.
- "After a repair it can be judged once more" does not hold if the repaired file is on the guard's list (such as `g6_compile.py`). The kept plan then belongs to the old list.

If N1 to N3 are repaired before the runs, the changed lines need another short look.

## 4. The questions to the user

**He can decide from them.** They say what is tried, that nothing moves and nothing counts, how long it takes, and what a "no" means. The hours are honest by my own sums:

| | Expected | By the limits | With the longest halts |
|---|---|---|---|
| Run B | 29 to 42 minutes | 2 hours | 4 hours |
| Long plans | 2 to 4.5 hours | 20.2 hours | 25.2 hours |

**Must be changed in question 1:**
1. **"At most 20 hours" holds only without interruptions.** A step that is cut off and begun again adds its own time. Say: "plus the time lost if a step has to begin again".
2. **"The five steps" are not explained.** For example: "plan each of the two cubes, check the distances of each plan, and plan the first cube once more in the ordinary way for comparison".
3. **"You can close the window at any time" needs its price:** "the step that is running then starts from the beginning, and that uses one of its three tries".
4. **Beside his other projects?** The draft leaves this to the main session, but he should read it. For example: "It needs 5 GB of free memory to begin and may take longer if your other programs are busy." For question 2 as well.

**Should be changed:**
- "Its preparation step can't be passed as planned" is hard to understand. Better: "and I'd come back to you with a proposal before going on".
- Question 2: "the simplest of the ten" is more than we know. Stored plan 528167 also needed no second attempt anywhere. Better: "one of the simplest".
- Question 2 should say how to stop it too.
- Add one sentence of advice: "I recommend this one first" for question 1.

The words for the row are right: both numbers, "may begin again after a stop", "APPROVED (USER DECISION ...)".

## 5. What I ran, and what not

- **Own tests:** the 21 old ones (14 fail as described, 7 pass), 12 new ones pass.
- **Author's tests:** run B 13 passed; long plans 45 passed; `test_d49_compile_one.py` 13 chosen cases passed, among them the one that failed before. The other 34 were not run again.
- **Not checked:** the real compiler, gap check and window with these programs; the ordinary way outside with its real parts; whether a long plan compiles; two real windows side by side (N1 is shown on the parts).
- No command was refused and no bare Python was started this time.
