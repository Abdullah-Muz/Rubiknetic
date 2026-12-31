# Independent review: the camera route before G5 (`9c8a37a9..11d875c3`)

2026-12-24. Reviewer did not write the code. Nothing was simulated, rendered or compiled. Tests: `../D53_g6_s1_tools/test_d53_review_camera_route.py`. Every open finding there is a strict expected failure, so it turns red when it is repaired.

**Verdict: ACCEPTABLE WITH CHANGES as preparation for G5. Not yet good enough for the first camera solve.** Nothing can start today, so nothing is at risk now. I found no way for a stand-in or an exchanged file to give a counted pass. H1, M1 to M4 and choice K should
be closed before the first practice solve, because all of them change pinned code.

## Findings

| No. | Severity | Finding | Where | Smallest repair (`PROPOSAL`) |
|---|---|---|---|---|
| **H1** | High before the first camera run, no effect today | `FACT` (tested): reader, solver, planner and compiler are called **inside the worker process of the tour**. The environment there names the run folder (`D49_G6_RESULTS`), and its `MANIFEST.json` holds every scramble and seed. A made-up reader that never looks at a picture took the scramble from there: the pictures showed another cube, the solve passed, both checks said REPORTED and "right". The missing file guard is named in the design (section 6), but **no program asks for it**: it is not in `G5.PARTS` and not in the words of `PLANNED`. Once the five parts are delivered, a start would go through without it | `g6_camera_g5.py:55`, `g6_camera_run.py:212-237`, `g6_exec.py:536-537`; draft §3.4 | make the guarded separate process a sixth part of `g6_camera_g5.py`: own process, empty environment, only its input bytes; add it to the `PLANNED` item |
| **M1** | Medium | `FACT` (tested): "a different second reading after a crash is a failed solve" is decided in one place, in the worker. Both checks have both readings before them and do not compare them. With that one function broken, a wrong first and a right second reading gave a pass, REPORTED by both | `g6_camera_run.py:257-261`; missing in `:442-470` and in `g6_rescore.py` `_camera` | compare the readings of attempts 1 and 2 in both checks |
| **M2** | Medium | `FACT` (tested): the pictures themselves are not kept, only their hashes. Nobody can read them again or see afterwards what a wrong reading looked like. Draft §3.1 says that pictures are traced. It is not on the list of open points | `g6_camera_run.py:202-211`; design section 6 | write each picture into the attempt folder before it is read; both checks compare its hash |
| **M3** | Medium (rare, but costly) | `FACT` (tested): if the worker is killed from outside while it writes a file, `.plan.json.tmp` stays behind. The solve may begin again, but both checks call the file foreign, and the **whole run becomes INVALID** (up to 380 h) | `g6_camera_run.py:131-142`, `:407`; `g6_rescore.py` `_camera_attempt` | allow exactly these temporary names in an attempt that has no record, and report them |
| **M4** | Medium | `FACT` (tested): rows that do not say PASS still pass the G4 checks, see the table below. The check behind the real start (freeze pin) is the weakest: it sees only one row and does not ask for the user's own yes. For G5, "PASS WITHHELD", "PASS ...; stage 2 FAIL" and "PASS ..., only after W-15" count as signed off | `d53_common.py:221-232`, `g4_freeze.py:178`, `s1_compile.sh:135` | do not look for bad words; ask for the one agreed text. The row must contain exactly "G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2)", no word "fail" in any spelling, and the user's yes in the last cell. The pin check should call `signed_off` as well |
| **K** | Medium, a choice of the user | See question 1. In addition the recommended form ("for a fixed **time**") is dangerous: a search that stops by the clock can find another solution on a busier day. `FACT`: another solution in the repeat run is a mismatch, and a mismatch makes the run INVALID. `FACT` (read): today's solver stops by wall time (`cube_solve/solver.py:357-389`) | `G6_OPEN_CHOICES_LISTS_2026-12-24.md` section 6, K | the same rule, but limited by the **number of search steps**, not by seconds |
| **L1** | Low | `FACT` (tested): if the runner has written the registry line but cannot write its answer (disk full), a second call would log the same reading twice, which makes the run INVALID. Today the error ends the runner first, so there is no second call | `g6_camera_run.py:368-380` | look for an existing line before writing one |
| **L2** | Low | `FACT` (read): the worker looks for the answer, then at the clock. If it is halted for memory exactly between the two, it gives up although the answer is there. Very unlikely | `g6_camera_run.py:270-273` | look once more before giving up |
| **L3** | Low | `FACT` (tested): the leak search finds literal copies only. A facelet text, a list in another order, or "the scramble has 10 turns" goes through. It never looks at the bytes of a picture: the stand-in writes the trial id into every picture and nobody notices. So the search is a help, not a proof | `g6_camera_start.py:160-186`, `g6_camera_standin.py:85` | say so in the text; fix the form of `robot_belief` (allowed fields and numbers only); strip notes from picture files |
| **L4** | Low | The second check does not look at the pose log, as the author says. The consequence is small: a reading after the first turn is found by the first check, and one check is enough for INVALID. Without a pose log neither finds it, but then the solve does not pass (tested), and registered lists must have the log | `g6_rescore.py:1465-1468` | five lines in the second check, when the pose log is touched anyway |

## The questions

**1. Can the truth reach the reader or planner?** Not through the arguments: they get the request, the pictures and the reading, nothing else; list, plan, reason words, file names and error texts are not handed over (`FACT`, read and tested). Yes through the shared process (H1).

**The length of the scramble.** `FACT`: the interface built today does not pass it. The older solver rule for short solves contains it (ten turns). `INFERENCE`: it cannot make a false pass. It names no turn, the solution is checked against the state that was read, and a misread cube would rather
end as "no solution". But it breaks the sentence "the planner works only from the reading", and so gate item 2. Smallest repair: one rule for all solves, made from the reading alone, limited by search steps (K).

**2. Can something pass falsely?** I tried and could not: stand-ins (never final, refused by the go rule, by a registered start and by the real start); a plan bound to another reading; late, replaced or repeated readings and plans; list entries exchanged between the routes; a missing pose log.
A compiled plan made for another reading with the same solution is harmless: the solution fixes the state. Remaining: M1 (depends on one function) and H1.

**3. Worker and runner.** Only the runner writes the registry, each question is answered once, and a question of an older attempt is never answered (`FACT`, tested in one process). A dead runner leaves the worker waiting for at most 15 minutes; the arms do not move. Two workers are refused by the interruption rule (`FACT`, read).
**I did not run a test with real processes:** it needs at least two Python processes, and my limits allow one. It is still needed. Proposed: `execute` with `in_process=False`, one worker, the stand-in executor, MuJoCo blocked in the worker too, on the Linux disk.
Cases: (a) a normal solve; (b) the runner is stopped between registry line and answer, then started again; (c) the worker ends while its question is open; (d) the worker is halted for longer than 15 minutes (with a short limit for the test); (e) no worker is left over after each case.

**4. Refusals until G5.** Hold in every path I tried: `RESUME_ENABLED`, `G6_FROZEN` and `REAL_EXECUTION_ENABLED` are False, no list is pinned, and the four open `PLANNED` items (camera, G4 scope, G-32, G-9) are False. If only four of the five parts are delivered, a start is still refused, in both modes.
Note: a **practice** list with cameras asks for the five parts but not for the G5 sign-off. That fits the draft; it matters for choice N.

**5. Sign-off rows** (x = wrongly accepted; the rest of the agreed row unchanged)

| Wording | List builder | Freeze pin | Launcher |
|---|---|---|---|
| "G4 Signed Off: Fail", "G4 signed off: fail" | x | x | |
| "SIGNED OFF:FAIL", "SIGNED OFF : FAIL", "SIGNED OFF - FAIL" | x | x | x |
| "The gate FAILED" | x | x | x |
| "PASS for c1, FAIL for the fault block"; "PASS WITHHELD" | x | x | x |
| second row, other number, says FAIL | | x | x |
| later row "P-900 is superseded" | x | x | x |
| later row "G4 sign-off withdrawn" | | x | |

The agreed text itself is accepted by all three. A row like these would have to be written by mistake, so this is a safety net and not an open door.

**6. Older repairs since `5b5a67f6`.** Read once, with less care: L1 to L5, the list builder, the list check, the launcher. **I found nothing wrong.** L1, L2 and L4 do what I had asked for. The list check shares no code with the builder. The changed marks in my own test file are fair. This was not a full review.

## Compared with the author's texts

The design's section 6 is honest: it names the guard, the threads and the single pose-log check. Not named there: that no program asks for the guard (H1), M1, M2 and M3. The record of the compile step (command, exit code, code hash) from the design is not built; this is acceptable, because the code is on the pinned list.

## Tests, exact counts

One process at a time, `nice -n 15`, at least 11,705 MB available. Mine: 10 passed, 20 expected failures (H1 one, M1 one, M2 one, M3 two, M4 fourteen, L1 one). The author's camera tests 49 passed. List builder, trial list and launcher 112 passed. My last-check tests together with the walk 29 passed,
9 expected failures. **Together 200 passed, 29 expected failures, 0 failed.**

## Not checked

Real processes (question 3); real pictures, reader, planner or compiler; the author's total of 1087; `test_d49_review_v31_code.py` and `test_d59_loop.py`, by order; the G5 branches; whether the simulator repeats a picture bit for bit; the frozen G4 files; PR3.
