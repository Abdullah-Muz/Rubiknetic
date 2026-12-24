# G6: open choices for the registered lists, and where the draft and the code disagree

2026-12-24. UNSCORED; NOT IN FORCE; approves no run. Found while building `g6_registered_list.py`. **Nothing here is settled by the programs.** "Rec." is my recommendation.

## 1. Values that draft v3.1 leaves open

The builder reads all of them from one decision-log row of the user and refuses without it. The standing approval P-214 is not enough.

| No. | Choice | What the draft says | Rec. |
|---|---|---|---|
| 1 | route: cameras, or the older paper design | cameras (V3-1, recommended; the user answers). Paper can never close G6 | cameras |
| 2 | number of solves | 10 and 30 (V3-9, open) | as the draft |
| 3 | time caps | 71 h and 418 h, "to be recomputed from measured times" (V3-5, open) | as the draft, recomputed after the preparation solves |
| 4 | first seeds | inside 52200-52999, S and R disjoint and contiguous | S from 52200, R from 52210 |
| 5 | names of the block and of the solves | nothing | block B1, names G6S and G6R. **Choose before any result:** the names decide which solve is repeated |
| 6 | order of the solves | nothing; "the first ten" of stage R depend on it | the order of the seeds |
| 7 | time after which a solve is marked | only the limit for a person: 19 h and 37 h | the same two numbers |
| 8 | memory before a solve | 6 GB (§6.3) | 6 GB |
| 9 | free disk space | nothing; the preparation lists use 5 GB | 5 GB |

**The row** (one line in the decision log; these are the recommended values):

`| P-NNN | **G6 registered lists: route camera; block B1; stage S 10 solves from seed 52200, names G6S_SEED; stage R 30 solves from seed 52210, names G6R_SEED; in the order of the seeds; caps 71 h and 418 h; marks 19 h and 37 h; memory 6 GB; disk 5 GB** | **APPROVED (USER DECISION yyyy-mm-dd)** |`

## 2. Where the draft and the code disagree, or do not say

| No. | Finding (`FACT` unless marked) | Rec. |
|---|---|---|
| A | **Done for the part before G5:** the runner accepts a camera list; plan and compile record are made during the run and bound to the reading. A real start is refused until G5 has delivered five parts (`G6_CAMERA_ROUTE_RUNNER_DESIGN.md`, section 6) | nothing |
| B | The route (`start_source`) is not part of the SHA-256 that the freeze pins. Pinned code | **done** |
| C | The draft has a compile cap for "registered plans" (§6.2) and a compile time for them (§6.1), but §3.2 allows no plan before the reading. The launcher compiles registered plans only for route paper | **done:** the draft (r11) says that these numbers hold for compiling during the run |
| D | "Registered runs start after G5" (§3) is asked by the builder, not by the start | **done:** every real start of a registered camera list asks for it |
| E | All planned code must be finished before any preparation solve, so route paper also waits for the camera route (`PLANNED`) | decide only if G5 fails |
| F | **Done:** the builder of the preparation lists now uses the numbers of the draft: 60 h for S1 part 2 with L, 20 h for P, 6 GB, marks of 19 h and 37 h. The long solve 52003 is accepted with its estimate of 10.5 h. **Left over:** the draft names no cap for the machine checks; the builder keeps 25 h. The 60 h hold for several lists together, but each run counts only its own hours: a person must add them up | name a cap for the machine checks; add up the hours of the lists by hand |
| G | Draft v2 §3.3 allows redraws for route paper. The builder refuses a list with redraws, because it does not write the evidence for skipped draws | build it only if route paper is chosen |
| H | **Done:** the old command `g6_pipeline.py spec` refuses G6 seeds and says that it uses one fixed setting. The README and the draft name only `s1p2_preflight.py specs`. (`g6_pipeline.py` is pinned code; no preparation solve exists yet, so nothing is voided) | nothing |
| I | The words "G5 signed off" in the decision log are not in the draft. Exact words are proposed in section 4 | confirm the words |
| J | Planning a preparation seed shows its scramble, so no plan file was made for 52003, 52010 or 52100-52102. Compile time and disk space are therefore estimates | make them after the user's row |

## 3. Estimated compile time and disk space

`INFERENCE`: 24.2 to 32.2 CPU-seconds per operation (D48); 50 operations for a short solve and 99 for a long one (C1 study); 4.3 kB per operation on disk (six D10 plans). Never measured on a full solve; a busy machine may need up to 1.9 times
longer. Three workers need about a third of the time and about 2 GB of memory.

| Plans | CPU-hours | Disk |
|---|---|---|
| 52000-52002 | 1.0 to 1.4 | 0.6 MB |
| 52100-52102 | 1.0 to 1.4 | 0.6 MB |
| 52003 | 0.7 to 0.9 | 0.4 MB |
| 52010 | 0.3 to 0.5 | 0.2 MB |
| stage S, 10 (route paper) | 3.4 to 4.5 | 2 MB |
| stage R, 30 (route paper) | 20 to 27 | 13 MB |

## 4. Proposed words for the sign-off of G5 (`PROPOSAL`)

The earlier gates were signed off in the form "G2 SIGNED OFF: PASS" (rows P-95, P-144). For G5 the builder now looks for exactly this:

`| P-NNN | **G5 SIGNED OFF: PASS** for the simulation, with the limits of the report | **APPROVED (USER DECISION yyyy-mm-dd)** |`

The row must begin with these words, be the only one with its number, and end with the user's own yes. A row that only mentions a sign-off, says "NOT signed off", "FAIL", "after G5 ..." or carries a condition does not count.
**The rule for taking a sign-off back (G4 and G5):** A sign-off is taken back only by changing its own row: any change makes it differ from the agreed text, and every check then refuses it; a later row that only talks about it does not count.
The programs print a warning if a later row names the sign-off in words such as "void" or "withdrawn". A second row that begins like a sign-off is still refused. Tested in `test_d53_registered_list.py` and `test_d53_review_camera_repairs.py`.
For G4 the programs look for other words, as before: `**G4 signed off; freeze commit FULL-40-CHARACTER-COMMIT**`, in this spelling. A row "G4 SIGNED OFF: PASS" alone would not be found.

## 5. Where the page for the user and `docs/ROWS_AFTER_PR3_G5_G6_G7.md` (`4333866e`, branch `g7-stranger-test`) differ

1. The rows page says ten planned pieces of code are missing. Today it is four: the camera part, G4's final wording, and the rows for G-32 and G-9.
2. Its questions 4 and 6 need your own answer; the G6 draft called the same points "taken" (corrected on 2026-12-24). In the same way it asks you to answer V3-7 inside question 8b.
3. The rows page asks for your own yes only for every **further** practice set. The newer G6 rule asks for it for **every** run, the first set and the machine checks included. The stricter rule is built.
4. V3-12: my status page said that you must decide it; that page puts it under your general approval. I corrected mine.
5. It lets questions 4, 6 and 8b wait until G5 is further. Question 8b comes earlier: the first G6 plans can be computed soon after G4.
6. It has no rows yet for the nine values, the machine checks, the G5 words, G-32 and G-9.
7. Its limit of 40 processor hours "for registered plans" now also covers planning during the run (draft r11).
8. It leaves open who decides V3-8, V3-9 and V3-11. "Only you" there is my reading of its own rule: the user's answer is needed where a rule gets easier or days of machine time are used.

**Update (2026-12-24):** the rows page at `ed0782bd` has taken over all points above and is the agreed version. New since then, and not yet on it: choices K and N below.

## 6. Choices found while the camera route was built (2026-12-24)

| No. | Choice | Rec. | Built today |
|---|---|---|---|
| K | How does the solver search, when it knows only the camera reading? The older rule is told that a short scramble has ten turns; a robot cannot know that | **goes ahead under P-214 (my recommendation, not an answer of the user):** one rule for all solves, made from the reading alone: at most 10 turns within a fixed number of search steps, then at most 20 turns within a second fixed number. **Never seconds:** a search that stops by the clock can find another solution on a busier day, and another solution in the repeat run makes the run INVALID. Never the length of the scramble | nothing; see below |
| L | After an outside crash the cube is read again. What if the second reading is different? | the solve has failed: the same simulation must look the same | this, the stricter choice. Different pictures with the same state are allowed |
| M | The repeat run takes new pictures. Must they be the same bit for bit? | no; the state read, the solution and every operation must be equal. Different pictures are reported. `ASSUMPTION`: pictures may differ slightly even on one machine; never tested | this |
| N | Must the seven practice solves use the cameras? The draft said that preparation needs none, so the camera start could have run for the first time in a counted solve | **goes ahead under P-214 (my recommendation, not an answer of the user):** yes, all seven | the go rule keeps the route of the practice solves, and a counted list of another route is refused. Missing: the list builder for practice solves with cameras (after G5) |

K and N change the plan (draft r12, §3 and §4.2) and must be settled before the first practice solve. L and M are the stricter or the necessary choice; they count unless the user objects.

**What a step-limited solver needs (K).** `FACT` (read): `src/rubiknetic/cube_solve/solver.py` counts its search steps already (`counter["nodes"]`), but `solve` stops only by the clock, which it looks at every 1024 steps (lines 286-287, 370-389). The file is under no
frozen path. Needed: (1) a fixed limit of steps that is checked by the count alone, with no clock; (2) the same answer for the same reading, always, also when the limit is reached ("no solution found" is then a failed solve); (3) no argument for stage, seed or length;
(4) the two limits from an offline test on development draws that no list uses: high enough that a solution of at most 20 turns is found for practically every state, and low enough for a few minutes on a slow machine. **Where (`PROPOSAL`):** a new module
`reading_solver.py` in `src/rubiknetic/g6/` that calls the search of `solver.py` with a counter that ends it; the old file stays as it is, because older results name it. It runs inside the guarded process, behind `plan_from_reading`. Not built.
Since today `cube_solve` is on the pinned list; before, a change of it would not have been noticed.

**Now built (not connected):** `src/rubiknetic/g6/reading_solver.py`; limits and study in `READING_SOLVER_2026-12-24.md`. Proposed: 10,000,000 steps for at most 10 turns, 12,000,000 for at most 20. They stay proposals and are fixed before the first practice solve.

**Row for the log (K and N):** `| P-NNN | **G6: practice solves use the cameras; the solver works from the reading alone, with one rule for all solves, limited by a fixed number of search steps.** Amends G-14 (P-215) and, for camera lists, G-4 | **APPROVED (USER STANDING APPROVAL, P-214)** |`

**Choice O: the first solution or the cheapest one (open; not built).** The solver takes the first solution it finds. The reviewer's numbers (`FACT`, cost study of 2026-12-20, 20 random states): the first solution needs 99.4 robot operations on average, the cheapest one with up to two more
turns 89.7, although it has 20.8 turns instead of 20.1. `INFERENCE`: if 1 % of the operations fail, a whole solve then works in 41 % of cases instead of 37 %; at 2 % in 16 % instead of 13 %. It would be built without a clock: collect solutions up to a fixed number of steps and take the one with
the fewest planned operations. **My recommendation:** decide when G4's scored result shows how often an operation really fails, and in any case before the first practice solve, because it changes pinned code. If operations fail less often than about 0.5 %, leave it.

**Choice P: the cap for compiling the registered plans.** 40 CPU-hours (draft §6.2) rest on 24 to 32 seconds for each operation. Round 3 needed 45 by the clock, beside other jobs; that would be 43 hours for the 40 plans. **My recommendation:** measure two long plans in S1 first, then set the cap to 1.5 times what they show; until then
nothing changes. It is needed before the counted solves are frozen.
