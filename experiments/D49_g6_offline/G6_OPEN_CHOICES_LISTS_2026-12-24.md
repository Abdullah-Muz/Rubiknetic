# G6: open choices for the registered lists, and where the draft and the code disagree

2026-12-24. UNSCORED; NOT IN FORCE; approves no run. Found while building `g6_registered_list.py`. **Nothing here is settled by the programs.** "Rec." is my recommendation.

## 1. Values that draft v3.1 leaves open

The builder reads all of them from one decision-log row of the user and refuses without it. The standing approval P-214 is not enough.

| No. | Choice | What the draft says | Rec. |
|---|---|---|---|
| 1 | route: cameras, or the older paper design | cameras (V3-1, taken, not logged). Paper can never close G6 | cameras |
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
| A | A finished camera list cannot be started: the runner asks for a compiled plan and a compile record for every solve. Known (§10), waits for the camera route | build with the camera route |
| B | The route (`start_source`) is not part of the SHA-256 that the freeze pins. Pinned code | add it together with A, before the first preparation solve |
| C | The draft has a compile cap for "registered plans" (§6.2) and a compile time for them (§6.1), but §3.2 allows no plan before the reading. The launcher compiles registered plans only for route paper | say in the draft that these numbers hold for compiling during the run |
| D | "Registered runs start after G5" (§3) is asked by the builder, not by the start | enough for now; add it to A |
| E | All planned code must be finished before any preparation solve, so route paper also waits for the camera route (`PLANNED`) | decide only if G5 fails |
| F | The builder of the preparation lists marks a solve after 8 h and has a cap of 25 h and 4 GB. The draft says 60 h for S1 part 2 with L, 20 h for P, and 6 GB. **The long solve 52003 is estimated at 10.5 h, so its list is refused today** | set the numbers of the draft, and marks of 19 h and 37 h; that file is not pinned |
| G | Draft v2 §3.3 allows redraws for route paper. The builder refuses a list with redraws, because it does not write the evidence for skipped draws | build it only if route paper is chosen |
| H | `g6_pipeline.py spec` uses one fixed solver setting; the draft asks for the rule of each stage. The new command `s1p2_preflight.py specs` uses the rule | use the new command |
| I | The words "G5 signed off" in the decision log are my copy of the G4 words; the draft names none | confirm the words |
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
