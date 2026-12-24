# Closing check of the camera-route repairs, and first review of the step-limited solver

2026-12-24. Part A: `2f472ba7..f271c6cf`. Part B: `f271c6cf..44ecdbfa`. The reviewer wrote neither. Nothing was simulated, rendered or compiled. Tests: `../D53_g6_s1_tools/test_d53_review_camera_repairs.py`; own cube model and own scrambles: `review_tests/reading_solver_check.py`.

**Verdict A: READY WITH CHANGES.** Every finding of the camera review is closed; one weak point of M4 stays (A1). **Verdict B: the solver is sound; ACCEPTABLE WITH CHANGES** (B1: raise the first limit; it costs nothing).

## Findings

| No. | Severity | Finding | Where | Smallest repair (`PROPOSAL`) |
|---|---|---|---|---|
| **A1** | Medium | `FACT` (tested, 10 expected failures): the word search for a later withdrawal fails both ways. **Missed by all three checks:** "P-900 is void", "was a mistake and does not count", "is suspended", "is replaced", "given in error", "G4 is open again (see P-900)", "gate reopened". **Falsely blocked:** an honest later row that names P-900 and says that something else "is superseded" or "no longer used". Such a row would block G6 until somebody edits the log | `g4_freeze.py:52`, `:201-203`; `s1_compile.sh:134`, `:144` | **no words at all: a sign-off is taken back only by changing its own row.** Any change makes it differ from the agreed text, and all three checks refuse it at once (tested). Later rows then do not count, except a second row that begins like a sign-off, as today. It is the rule already used for approvals (`d53_common.approval_problems`). Write one sentence about it beside the agreed text. If the user wants no rule that depends on somebody knowing it, keep the words as a **warning**, not as a refusal |
| **B1** | Medium | The first limit rests on too little. `FACT`: 3,000,000 was read off the same 200 ten-turn states that are shown as its evidence; it was not tested on others. The most steps there were 308,478. In 723 fresh ten-turn states of mine all were solved, but the most were **815,109**. So the margin is 3.7, not ten. Reaching the limit is no failure, but the solve then gets about 20 turns and about 99 operations instead of 50 | `READING_SOLVER_2026-12-24.md` section 2 | 10,000,000. It costs nothing for full scrambles: there the first search ended by itself after at most 60,687 steps (236 states) |
| **B2** | Low, a choice | The solver takes the first solution. `FACT` (cost-aware study of 2026-12-20, 20 random states): the first solution needs 99.4 operations; the cheapest one with up to two more turns 89.7, although it has 20.8 turns instead of 20.1. `INFERENCE`: at 1 % failure per operation the chance of a whole solve is 41 % instead of 37 %, at 2 % 16 % instead of 13 %. So the limit of 20 turns is not what makes a solve cheap | draft §4.2 | not needed for a correct solver. If wanted: collect solutions up to a fixed number of steps and take the one with the fewest planned operations, also without a clock. To be decided before the first practice solve |
| **B3** | Low | `FACT`: a ten-turn practice scramble can have a solution of 7 turns (2 of 723). The go rule then calls it neither short nor long, and one more practice solve is needed. On the camera route nobody can see this beforehand | `g6_go.py:63` | count a practice solve by the kind of its draw when its list is a camera list |
| **A2** | Low | `FACT`: in an attempt without a record any number of `.NAME.tmp` files with any content is accepted, never opened, and named in every verdict | `g6_camera_run.py` `_temporary` | none needed. If wanted: at most two, because worker and runner each write one file at a time |

## Part A

**1. Is each point closed?**

| Point | Closed? |
|---|---|
| H1 | yes, as interface and refusal. All four functions go through the guard; a copy or a subclass of `Side` is refused (tested). The guard itself does not exist yet. When it is built it needs one test: a program inside it tries to read a run folder and the environment |
| M1 | yes, in both checks. Hiding the first reading under a temporary name is found (tested) |
| M2, M3 | yes |
| M4 | yes for the row itself: the agreed text letter by letter. Later rows: A1 |
| K, N | yes in the text; the go rule refuses a counted list of another route. The solver is part B |
| L1, L2 | yes |
| L3 | yes. The fixed form still lets 16 free numbers through, which could hold corner places and twists (tested). Only a fault on the simulation side could do that; the text now says honestly that the search is no proof |
| L4 | yes, written separately from the first check |

**Changes to tests: all fair.** The 20 marks went because the cases pass. The one changed line asks the freeze pin with the whole log, which is what the program does. The two cases marked "no longer so" recorded old behaviour that is gone.
The two probe cases: the first now also shows that a pin with a newer sign-off row is refused, which is stricter; the second only completes a made-up row, and its point (an approval changed after the start) stays.

**2. M4.** The agreed row is accepted by all three, also after unrelated rows. No changed row passed. Note (`FACT`, read): the launcher asks `HEAD` first and stops there, so a withdrawal that exists only on `main` is not seen from an older branch. Real runs should start from `main`.

**3. M3.** No way to hide a file unnoticed: the names are exact, they are refused beside a record, and each one is listed. A complete reading cannot be hidden, because the registry knows it.

**4. M2.** The pictures bring nothing new to the reader. It gets bytes, not paths. A PNG loses text, time, camera notes and everything after its end (tested). The folder name holds the trial name, but the guarded process sees no folder. What is drawn in the pixels stays, as it must.

**5. The process test (read, not run).** It tests cases (a) to (e) as I described them, and (e) after every case. It is safe beside nothing else: it signals only processes that carry the path of its own temporary folder, or that it started; MuJoCo is blocked in the worker too; signal 9 writes no crash file. Up to three processes.
`INFERENCE`: case (b) ends by itself only because each worker does one task and its result is small. **Not covered:** the runner dies while a worker finishes a long tour. Its result is larger than the pipe holds, nobody reads it, and the worker would wait until the next start ends it. Worth one more case (f).

## Part B

**1. Only state and limits?** Yes. `FACT` (read): the tables are built from the turn definitions alone and nobody writes to them later; the clock is asked but compared with infinity; the counter refuses step N + 1 before anything is done. `FACT` (tested): the old solver with its real clock was run in between, in the same process, and the
order was reversed: same answers and same steps. The answer also depends on the code: `cube_logic` is covered by G4's frozen list (`run.py:197`), `cube.py` and `cube_solve` by G6's own. **`reading_solver.py` is on neither list yet**; it must be there when it is connected.

**2. Wrong solutions?** None. With my own model (54 stickers as points in space, no table, no helper of the author) 36 solutions from all six directions were right (12 states, at most 100,000 steps for each direction; 3 to 8 hits for each direction), and so were all 759 solutions of the full rule.

**3. The limits.**
- Second limit: chosen on 60 states and tested on 200 others, as the text says. My 36 fresh states (60 random turns): all solved, most 5,091,133 of 6,000,000 steps, one in the last direction. The limit is enough but tight.
- 1.5 % is right for 0 of 200 (exactly 1.49 %). With my states, 0 of 236: 1.3 %. `INFERENCE`: each further direction misses about one state in three, which points to about 0.2 %, but this is an estimate from few cases.
- **For the plan:** at the upper limit 0.45 of 30 long solves would fail for this reason, with a chance of 36 % for at least one. Such a solve costs no robot time. The number of planned solves need not change; the operations themselves fail far more often. To be safe, the second limit can be doubled: the longest search then takes about four minutes instead of two.
- **Turns:** the draft allows them: long means 16 to 30 turns in the go rule, and the time estimate for long solves already assumes 20 turns. The old rule also gave about 20 (mean 20.1 in the study), so nothing gets longer than planned. One turn costs about five operations. Cost: B2.

**4. A cube read as solved.** `FACT` (tested): today it is a failed solve with the reason "no_solution", and the reading counts as wrong. I agree with your recommendation **for the start**. Cases to keep apart:
- **The reading at the end of a solve** (draft §3.1, not built yet): there "solved" is the success. The rule must be tied to the start and must not sit in shared code or in the solver.
- The reason should have its own name, for example "start_read_as_solved"; "no_solution" sounds like a fault of the solver.
- A registered scramble that really is solved: practically impossible for both kinds of draw. One line in the list check could exclude it.

## Tests, exact counts

One process at a time, `nice -n 15`, at least 9,108 MB available. Mine: `test_d53_review_camera_repairs.py` 14 passed, 10 expected failures (A1); `test_d53_review_camera_route.py` 28 passed, 2 expected failures. The author's: solver 17; registered list, freeze pin and probes 85. **Together 144 passed, 12 expected failures, 0 failed.**
Two of my own solver runs were ended by my time limit without a result; I repeated them in smaller slices.

## Not checked

- **`test_d49_camera_run.py` on the new code.** I had put it into one command with `test_d49_camera_processes.py` (real-process switch off). That was my mistake: the second file was only to be read. The permission system refused the command, and I did not run either file afterwards.
- Real processes, real pictures, the guard, reader, planner and compiler; the author's total of 1162; the study's 560 states again; other machines or versions of Python and numpy; `test_d49_review_v31_code.py` and `test_d59_loop.py`, by order; the G5 branches; PR3.
