# G6 run A: the guarded compiler made the same plan (2026-12-26)

UNSCORED; development. Allowed by P-262, logged as P-263. Program `cd592e40`, read independently (`ef438732` on `g4-decision-audit`). One try, used. Page with the outcomes fixed beforehand: `G6_COMPILE_ONE_PLAN_2026-12-26.md`.

**Outcome: SAME.** Result file: `results/g6_compile_one_528164_20261226T084949Z.json`.

- `FACT`: plan `seq_528164` of round 3, 25 operations. 4,805 values compared, none differs, not in the last digit either. The static check outside the guard passed.
- `FACT`: 622 seconds, at most 528 MB, never halted. Processor 0, idle for 98 % before. By the log it had 528 MB after the first minute and never more: **the search needs no further memory.**
- `FACT`: the ordinary compile of the same plan took 888 seconds in round 3, with three plans side by side. `INFERENCE`: the guard and the replaced timer do not slow the compiler noticeably. A fair comparison (both alone on the machine) was not made.
- `FACT`: it ran in a window of its own and ended by itself.

**What it does not show**
1. **Nothing about reading, solver, camera route or leaks in a real solve.** Turns and start state were handed over openly.
2. **It was the simplest of the ten plans** (`FACT`, counted afterwards in the stored plans): its search never went back (0 dead ends; seven of the other nine did, up to 6 times), and all its turns are at one side of the cube (+x). Taking another way after a dead end, and turns at the two other sides, have not been compared in the guard yet. That is what run B is for (`G6_RUN_B_CARD_2026-12-26.md`).
3. **Nothing about long plans.** No plan with more than six turns was ever compiled, in the guard or outside.
4. One plan on one machine. That the same bytes come out twice inside was not tried.
