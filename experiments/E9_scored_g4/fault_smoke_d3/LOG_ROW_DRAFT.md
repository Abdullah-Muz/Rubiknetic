# Drafts for the decision log: D-3 (nothing here is decided or asked)

2026-12-30. A test takes the two rows from this page as they stand, puts in a commit, a date and an answer, and asks `approval.py`. Whoever changes a word here runs that test again. **The programs compare a row with this page letter by letter;** only the places in `<...>` may be filled in. `<ANSWER>` is what the user said, word for word; which answers count, and what ends a row's force: `RUN_CARD.md`, "The rows".

## 1. The start

**Before asking:** the freeze is on `main`, the kit too, and the row is the last one about D-3. **Where it goes: directly behind the row P-15, as the last row of the table** (RUN_CARD.md, "The rows"). What "nothing that flies or judges" means: the frozen paths, the programs that move the robot, the judges and report programs, and the versions of Python, MuJoCo, NumPy and SciPy (`frozen_check.py`); not the log, this kit, `tools/run_logged.sh` and `pilot_r4/starts.py`. P-300 is no answer to this question; it is asked separately. With a yes the user also answers questions 2, 3 and 7 of `D3_READINGS_BEFORE_RUN.md`, as the question words them. Question 1 is answered already (P-300 (5)); the question only repeats it. If he wants one of them otherwise, that is no plain yes: change the question and ask again.

**The question, word for word:**

> May I start the five practice tours with planned faults (D-3) in the Rubiknetic project, with the frozen program, on this laptop in a window of its own? It is about six hours of computing, up to ten beside other work. There is one tour for each of the five faults, so they show that nothing breaks, not how often the robot handles a fault, and they do not count for the final test. First I make the five plans. If in one of them something touches or comes closer than 5 mm, I stop and ask you, and no plan is exchanged. A tour that is interrupted is flown again, a finished one never; after six starts, or two breaks in the same tour that did not clearly come from outside, I stop. If a tour fails, the final test does not start; we find the cause, then you choose, as you have decided already. Before every start a program checks that nothing that flies or judges has changed since the freeze.

**The row:**

```
| P-NNN | **D-3 may be started:** all five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5), with their plans and gaps, at freeze commit `<FREEZE>`. Question, <DATE>: "May I start the five practice tours with planned faults (D-3) in the Rubiknetic project, with the frozen program, on this laptop in a window of its own? It is about six hours of computing, up to ten beside other work. There is one tour for each of the five faults, so they show that nothing breaks, not how often the robot handles a fault, and they do not count for the final test. First I make the five plans. If in one of them something touches or comes closer than 5 mm, I stop and ask you, and no plan is exchanged. A tour that is interrupted is flown again, a finished one never; after six starts, or two breaks in the same tour that did not clearly come from outside, I stop. If a tour fails, the final test does not start; we find the cause, then you choose, as you have decided already. Before every start a program checks that nothing that flies or judges has changed since the freeze." Answer: "<ANSWER>". With it questions 2, 3 and 7 of `experiments/E9_scored_g4/fault_smoke_d3/D3_READINGS_BEFORE_RUN.md` are answered as the question words them; what a failed tour means was decided before (P-300 (5)); the stricter check goes beyond P-201 (1). UNSCORED. NOT covered: a flight in spite of a named gap (a row of its own), the scored run | APPROVED by the user <DATE> |
```

## 2. The gaps, if some are named and he accepts them

The program prints the first sentence (`<GAPS>`, `<PLANS>`, `<N>`). `<SHOWN>` are the named gaps in plain words, each with plan, place and size, and whether it lies behind the planned stop.

**The question, word for word:**

> In the plans of the practice tours with planned faults the check has named these places: <SHOWN>. May the five tours fly all the same, with exactly these plans?

**The row:**

```
| P-MMM | **D-3 may go on with its gaps as measured:** gap file `<GAPS>`, plans `<PLANS>`, <N> named. Question, <DATE>: "In the plans of the practice tours with planned faults the check has named these places: <SHOWN>. May the five tours fly all the same, with exactly these plans?" Answer: "<ANSWER>". NOT covered: other plans, the scored run | APPROVED by the user <DATE> |
```
