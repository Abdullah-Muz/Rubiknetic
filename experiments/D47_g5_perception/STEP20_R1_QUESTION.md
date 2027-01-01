# R1: the question to the user and the row (proposal of 2026-12-24)

**Why a question.** `FACT`, decision log on `main` at `c072cf8f`:

- No row approves R1 or any other G5 render. The G5 rows of the plan v2.1 are "not in force", and the gate table says G5 "NOT STARTED".
- P-201 (3): one MuJoCo job at a time. P-218 applies this also beside the user's other project and excepts PR3 only. P-219 and P-231 except the straight-cube test only, each on the user's own word.
- P-214 (standing approval) would cover starting R1 as a recommendation. It does not name running beside the other project, and until now the user was asked for that every time.

So R1 needs the user's own yes for running beside the other project; it is asked together with R1 itself.

## The question

> May I run the first camera calibration test with simulated pictures (R1)?
>
> - **What:** the simulated arm holds the cube in 40 positions in front of four simulated cameras. From the pictures alone, a program works out where the cameras are. Then I compare that with the truth. First comes a trial of 4 pictures. If the program refuses the 40 positions as not reliable enough, 40 more follow, once.
> - **How long:** about 10 minutes, or about 20 with the second set; two to three times that beside your other project. It needs about 1 GB of memory while rendering. Nothing of your other project is touched. Nothing else of this project runs meanwhile.
> - **It may run beside your other project** (polypanda); without your yes I would have to wait until that is idle.
> - **It does not count for a gate.** It is a development test.

| Result | What follows |
|---|---|
| **It works** (accepted, and all ten checks met) | The camera calibration has worked once in simulation. I would ask you about the next picture tests (R2-R4) |
| **It is refused** (the likely result) | No harm: the program said "not sure" instead of giving a wrong answer. Camera calibration stays open. Next would be a new plan for positions or cameras |
| **It is accepted but wrong** | The most important bad news: the safety rule is not safe on such pictures. The next picture tests stop until it is repaired |
| **No reading** (a technical fault) | Neither good nor bad. I repair and tell you before trying again |

## The row (only after the user's answer; the bracket takes the user's own words)

Next free number on `main` today: P-232.

```text
| P-232 | **R1, the first camera calibration test on rendered pictures, may run (UNSCORED; development)** (user, [date]: "[the user's words]", to the question in `experiments/D47_g5_perception/STEP20_R1_QUESTION.md`, branch `g5-perception-kickoff`) One run of `experiments/D47_g5_perception/run_r1.sh` as fixed in `STEP20_R1_PROTOCOL.md` with addenda §9 and §10: a trial of 4 pictures, set A (seed 34722, 160 pictures), set B (seed 34726, 160 pictures) only if set A is refused; at most 324 renders, repeats of a lost part not counted. One verdict per fit, never repeated. It may run beside the user's other project: exception to P-201 (3) for this run only. No other MuJoCo job of this project runs meanwhile. It does not meet a G5 gate item. R2 to R4 are not covered | **APPROVED (USER DECISION [date])** |
```

The launcher reads this row: the number must match, the status must begin with `APPROVED (USER DECISION`, and the text must name `run_r1.sh`.

## Note of 2026-12-24, after the answer

The question above stays as it was asked. Two of its statements are out of date or too short:

- "The likely result" for a refusal: now **open**. Set A alone about even or worse, both sets together better, start values unknown.
- If R1 is refused, R1 is not passed, and the next picture tests (R2-R4) cannot start. If it works, it worked once, with a simulated arm that is exact.
