# G6: the reading at the end of a solve, independent review

2026-12-26. Read: branch `g6-end-reading` at `14f27ff4` (code `6ebbaab1`), against `679dfc3c`; first the changes, then the author's page. Stand-ins only: no MuJoCo, planner, compiler or simulation. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
Own cases: `docs/review_g6_end_reading_2026-12-26/test_end_reading.py` (26, all pass; "finding" means the weakness is there).

## 1. Verdict

**READY WITH POINTS.** The word at the end cannot reach the decision whether a solve has passed (`FACT`, by reading and by the author's test with wrong readings). The usual trouble, a dead reader or a full disk at any single file, costs nothing. **Points 1 to 4 should be settled before the merge;** none of them needs a new design.

## 2. The points, by weight

**1. "It decides nothing" is not true for the repeat run.** `g6_camera_run.py:563-565`, `g6_camera_end.py:26` (`COMPARED`) and `:260`.
- The repeat compares word, state read, number of views and "kept". One difference there is a mismatch, and a mismatch makes the **combined verdict INVALID** (`g6_rerun.py:97`, `g6_combined.py:100`).
- `FACT`: a repeat in which the disk refused `END.json`, or in which a second view was needed, already counts as a mismatch. The arms may have done exactly the same.
- The page says twice (sections 2 and 5) that word and state are compared, as a proposal, but it does not name this consequence.
- `PROPOSAL`: as long as the end is only reported, leave `camera_end` out of the comparison and report a difference beside it.

**2. A new run that is silent about the end in every record passes as an old one.** `g6_camera_end.py:196` (`run_problems`), `g6_rescore.py:1679` (`_camera_ends`).
- `FACT`, tried through both verdicts: if no record has the field and the folder is missing, both checks are silent, the report has no line about the end, and even the note "the user has not answered" is gone from `unresolved`.
- Both checks make the same mistake here, because both ask the records and not the run.
- One silent record among others is found, as the author says.
- `PROPOSAL`: ask the manifest. It pins `g6_camera_end.py` for every new run (`PIN_WHEN_PRESENT`); an old run does not have it. Better still a field of its own in the list, such as `end_reading: true`.

**3. A run that is cut off during the reading at the end: the finished tour is lost, or gets a second chance.** The record is written only after the reading.
- `FACT`: only errors inside Python are caught. A crash of the picture program, a kill, or a stop because of low memory ends the worker, and there is no record. `SystemExit` and Ctrl-C do the same. There is no time limit for taking the pictures.
- The page says in section 6 that the solve then counts as interrupted. **It does not say that this can also help us:** if the cause was outside, the solve begins again once, even if the finished tour had failed (`INFERENCE` from the restart rule; the author's own test shows such a restart for a good tour).
- The sentence in the program "its record is never lost through this" (`:7`) is too strong.
- The time and memory for the second set of pictures come exactly at the point where the worker is largest.
- `PROPOSAL`: write down before the reading that the tour is over, with the hash of its end state, or better the tour's record itself. After that a cut-off costs only the reading. How a solve counts that was cut off after this line belongs to question 6.

**4. An error after a file is already in its place makes the whole run INVALID.** `g6_camera_end.py:99` and `:109`.
- `write_new` puts the file in place and then removes its temporary one. If that second step fails, `END.json` or `reading.json` is there, but the record says that it is not.
- `FACT`: both checks then say INVALID, for every solve of the run. Rare, but it needs no wrong act by anybody.
- `PROPOSAL`: after an error look whether the file is there with the right content, and only then decide what the record says.

**5. What both checks overlook** (`FACT`, tried; none of it can change a result):

| Case | First check | Second check |
|---|---|---|
| the second view shows the pictures of the start | nothing | nothing |
| both views are called "view 1" | nothing | nothing |
| a look a billion seconds after the tour, or a negative number of steps | nothing | nothing |
| the state written as text instead of numbers | nothing | nothing |
| the reading taken away and an error put in its place | nothing | nothing |

The last one is found all the same if it happens afterwards, because the hash of the record stands in the registry. A program that throws away readings it does not like would not be found. The first one matters once a second view is really used; the page says that only the first look is compared.

**6. Small.** The program's notice that a solve was read by a stand-in looks only at the start (`g6_camera_run.py:554`). The same reader serves both today, so nothing follows from it now.

## 3. The questions

**1. Can the record or the verdict be lost, changed or falsely improved?** Changed: no. Lost: yes, by point 3. Made INVALID without fault of the arms: yes, by points 1 and 4. Improved: only through the restart in point 3. A foreign record in the folder does not break the verdict (tried).

**2. Are the two checks independent?** Yes in code: no shared helper, and the second one works out cube, letters and hashes itself. Both follow the same page, though, so they share its gaps (points 2 and 5). And both can only judge what the reader wrote: neither looks at the pictures.

**3. Old records: judged exactly as before** (`FACT`, my own trial: a run of three solves with a pose log, made by the code of `679dfc3c` and judged by both codes; both verdicts together are 21,394 characters and the same to the last one). New runs without the field: point 2.

**4. Should a fault in a reading that decides nothing make a run invalid?** `PROPOSAL`: **no, not as a rule.**

| | |
|---|---|
| **Recommended** | A fault at the end makes **this reading** void: it counts as "not read", with its reason, in both verdicts and in one clear line ("n readings at the end are void"). The run and the solve stay |
| **INVALID stays** | when the fault touches the evidence of the tour itself: the simulation moved during the reading before the tour's last state was written down; a record changed after it was logged; readings in a list of compiled plans |
| **For it** | A run costs days, and one file error in a side matter would throw away every solve. The punishment falls on correct solves. A strict rule here also makes the reading at the end a danger to the run, and that is a reason to leave it out |
| **Against it** | "A changed file is a changed file" is simple. The answer: it stays visible, it can never count as "seen as solved", and it lowers the number that the cameras confirmed |
| **Condition** | fixed before the first counted solve. If the user chooses variant (b), a void reading fails that one solve, never the run |

**5. Does the text claim more than was shown?** Mostly no. Section 6 is open about the stand-ins, the missing call from the tour and the unanswered question. Too strong are:
- "What it decides: nothing" (heading of section 2; point 1);
- "its record is never lost through this" in the program;
- "Whatever goes wrong becomes `NOT_READ`": whatever Python can catch;
- "It stands in every record of a camera solve": true for this code, but nobody checks it for a whole run (point 2).

## 4. Ran, and not read

- **Own:** 26 passed; the comparison of old and new code. Not run again: the author's two files (103 passed, as the coordinator says).
- **Read:** all changed programs, the page, the author's tests in the second file in part (tables of faults and helpers; not every case).
- **Not read:** `test_d49_camera_end.py`; whether the older test files still pass; `g6_rerun.py` and `g6_combined.py` beyond the places named; the real reader and the tour, which do not exist yet.
- A slip: one very short `python3 -c pass` in the Windows shell instead of WSL. It ended at once. No command was refused.
