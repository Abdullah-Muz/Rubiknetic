# Response to the review of the v3.1 code

2026-12-23, branch `g6-offline-tools`. Review: `REVIEW_V31_CODE.md` (`4dbce03e`), not edited. `RESUME_ENABLED` stays `False`. No simulation; every crash is made up.

**All findings are confirmed. Two of the proposed repairs are changed:** the minimum for the go rule is 200 operations, not 300 (G1), and a restart of the machine is never proof, whatever the
operator states (B2).

## The change that settles most of it

The proof no longer comes from a file. It comes from what the **living runner** saw. When a solve ends, the runner writes to the attempt registry first: the worker's exit signal, the readings of the
last minute, the kill counter, and the size of the worker with swap. Only then does it write the evidence file. If the runner died too, nothing is proven and the solve is failed.

| Id | Finding confirmed? | Repair |
|---|---|---|
| **A1** | yes | the exit signal is read from the worker process. 11, 6 and similar = our own crash. An exit code = our own crash. 9 is needed for "outside" |
| **A2** | yes | kill counter, low memory and size of our worker must all lie in the last logged minute; the last reading must be low |
| **A3** | yes | the runner's facts go into the registry before the evidence file. If the disk is full, the error is not lost |
| **A4** | yes | resident memory plus swap |
| **B1** | yes | hand-added lines have no effect on the cause. The log is chained over the whole file, and its hash is logged when a solve ends; a changed log makes the run INVALID |
| **B2** | yes | a restart of WSL or of the machine is "unproven" in every case. Stricter than the review: a statement by the operator cannot be checked, and the cost is one solve |
| **B3** | yes | the mark is a registry line; written only for an unfinished run |
| **B4** | yes | a deleted or edited memory log makes the run INVALID; the report shows the number of readings and the longest gap |
| **B5** | yes | evidence must stand before the next start in the registry |
| **B6** | yes | `g6_rescore` scores nothing and `g6_pose_rescore` opens nothing while an attempt has no evidence |
| **B7** | yes | `rerun_interruptions` in the combined verdict |
| **C1** | yes | a begin without a BEGUN line and without any trace is declared "never begun"; the run goes on. After the first reading (30 s) this is no longer possible |
| **C2** | yes | unreadable values are ignored; the length of the pause decides |
| **C4** | yes | logged pauses are subtracted from the machine time used |
| **C5** | yes | the message names the process and the command that ends it |
| **C6** | yes | settled by B2: the solve is failed, the run goes on |
| **G1** | yes, other number | all seven solves with a record and at least 200 operations |
| clock test | yes | `seq_tour.run`, which is the whole tour, must contain no clock call at all |
| real pool | yes | the two pool tests are in the suite |

**Readings:** one line every 30 s, every 5 s below 3 GB: available memory, free swap, kill counter, boot id, size, resident and swapped memory of the worker. With PR3's fall (1.2 to 0.34 GB in two
minutes) as model, the runner pauses at 1.2 GB and ends its own solve at 0.95 GB, before the system does.

## G1: why 200 and not 300

Seven solves have 399 planned operations. If every failure ends its solve, fewer are reached (`INFERENCE`; 20,000 draws, independent failures):

| Minimum | Good robot (1 %) stopped | Poor robot (4 %) passes |
|---|---|---|
| none | 8 % | 4.8 % |
| **200** | **8.4 to 8.6 %** | **4.3 %** |
| 250 | 18 % | 2.1 % |
| 300 | **47 %** | 0.2 % |

With 300 the rule would break its own target of at most 10 %. The case the review fears (six crashes and one clean solve) is stopped by the need for seven records.

## Must a crash of our own end the whole run? Recommendation: no

It is not needed for honesty. The number of registered solves is fixed, the solve counts as failed, and the code cannot change, because its hash is pinned. Ending the run would only turn unrelated solves into
failures and waste up to 16 days. If such crashes repeat, the limit of six starts ends the run. So built.

## Decisions built in, to be recorded after PR3 (P-214)

1. A restart or shutdown of WSL during a solve fails that solve.
2. The proof without the kernel's own line is enough for registered solves; every report says that it is an inference (`INFERENCE_NOTE`).
3. An unproven crash or one of our own fails that solve; the run goes on.

## State of the tests

- **The 14 expected failures pass.** `test_d49_review_v31_code.py` is the reviewer's file with only the marks removed: 17 passed. The original in `review_tests/` still carries its strict marks and
  therefore fails now if it is run; I did not edit it.
- Run on the final code: see `V31_CODE_STATUS.md`.
- **UNTESTED on the final code**, because the machine went on battery: listed there.
- Not shown: a real tour, a real memory kill of a tour, a pause compared bit for bit. After PR3.
