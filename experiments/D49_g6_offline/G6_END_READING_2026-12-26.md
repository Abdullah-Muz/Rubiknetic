# G6: the cameras look at the cube again at the end of a solve

2026-12-26, third state. UNSCORED; `PROPOSAL`. **Reviewed at `14f27ff4`** (`3c5cfc3a` on `g4-decision-audit`: ready with points). The points are worked in, except one that is open (section 5); **the changes since then are not reviewed.** Files: `g6_camera_end.py` (reading, record, first check, report), `g6_rescore.py` (second check, second report). Tests: `test_d49_camera_end.py`, `test_d49_camera_end_joined.py`, with stand-ins only.

> **This branch (`g6-end-reading`, from `679dfc3c`) changes program files.** The readers' READY for run B and the two long plans refers to the branch `g6-offline-tools`, not to this one. **It may be merged only after those runs are over,** and after a review.

**Why it is needed:** the claim says "Cameras read the cube at the start and at the end" (draft v3.1, sections 3.1 and 3.5).

## 1. How it works

1. After the last operation the tour, in the same simulation, calls `session.read_end(shots, moment)`. **No tour does that yet** (section 4).
2. The reader gets **exactly the form of a start,** with a new ticket. It is not told that this is the end, nor what was read or planned before. A reader that knew it was the end could lean towards "solved".
3. One of four words is kept: `SEEN_SOLVED`, `SEEN_NOT_SOLVED`, `ILLEGAL` (a state that cannot exist), `NOT_READ`.
4. Pictures, requests, reading and `END.json` lie in the folder `<run>_camera_end` beside the run folder.
5. **The record holds `g6.camera_end`:** the hash of `END.json`, the word, the state read, the number of views, an error if there was one. This code writes it into every record of a camera solve, also when nobody looked: then the word is `NOT_READ`, with the reason. If it is missing, both checks say so. They ask the run's manifest, which pins `g6_camera_end.py`.
6. **Every error that Python can catch becomes `NOT_READ`,** and the record of the tour is still written: no picture, reader dead, simulation without an answer, disk full, nonsense from the tour. **Not caught** is the end of the worker itself (section 5).

## 2. What it decides, and what not

**It has no part in whether a solve has passed.** That is still decided by the scorers from the simulation's state. Both verdicts put the two side by side: passed; passed and seen as solved; not read; **seen as solved but not solved** (the serious case); solved but seen as not solved. 

- **The repeat run** does not compare it. If word, state read or number of views differ, a line says so ("READING AT THE END differs in the repeat"), and the repeat can still be reproduced. (Before the review such a difference made the combined verdict INVALID.)
- **If the two scorers disagree** on these lines, a note says so and no status changes. Before, it was `RERUN_REQUIRED`. This was my own step, not asked for by the review: otherwise a small difference between the two checks would again cost the run.
- **It can still make a run INVALID in two cases,** see section 3.


**Question to the user, before the freeze. Not answered.** Every verdict with readings at the end says so under `unresolved`, and so is not final until this is settled.
- **(a) Reported beside the verdict** (`PROPOSAL`, recommended, built so): the solve is judged by what is true. A reading mistake at the end is a mistake of the reader, not of the arms. The claim then says "k of N solved; the cameras confirmed m of them".
- **(b) Needed for a pass:** stricter, closer to a real robot without a simulator. But a hand that hides stickers would turn a solved cube into a failure, and one view identified the state in only 25 of 78 cases (`FACT`, G5's step results in the draft, section 3.3).

**What (b) would change,** if the user chooses it:

| Where | What |
|---|---|
| `g6_verdict.evaluate_solve` and `g6_rescore.score_record` | a new failure, for example "5.4 camera-end", if the word is not `SEEN_SOLVED`; its name in `RESCORE_SCOPE` |
| `g6_reasons.py` | a reason for it, so that a reader's mistake is not counted as one of the arms |
| `RULE` in `g6_camera_end.py` and the same words in `g6_rescore.py` | both scorers compare them, so one alone cannot be changed unnoticed |
| draft v3.1, sections 3.5 and 5, and the go rule | criterion, and what a practice solve with `NOT_READ` counts as |
| repeat run | must be decided anew: word and state would then belong into the comparison |
| a void reading | fails that one solve, never the run |

## 3. The two checks

The runner's check (`g6_camera_end.check`, called by `g6_integrity.camera_problems` and by the verdict) and the re-scorer's (`_camera_ends`, `_end_attempt`) share no code. **What a fault does** (`PROPOSAL`, after the review):

| Fault | Consequence |
|---|---|
| **in the reading at the end** | **this reading is void:** it counts as `NOT_READ`, with its reason, in both verdicts, and one line counts them ("1 readings at the end are void"). Run and solve stay |
| **the simulation moved during the reading, before the tour's last state was written down** | the run is INVALID: the tour's own evidence may be touched. Without a pose log nobody can tell, and it counts against us |
| **readings at the end in a list of compiled plans** | the run is INVALID |
| the solve's record was changed after it was logged | the run is INVALID, as always: other checks do that |
| files that belong to no recorded solve | a visible line |

**Found are:**
- `END.json` missing, changed, of another form, or of another attempt; a record that says something else, or nothing, also if **all** records of a new run say nothing;
- a request, picture or reading that is missing, changed or added; a request in another form or with the scramble in it; a view with the number of another one;
- two tickets, or one that was used before (start, end, other solves);
- a word that does not follow from the reading; a state that is not written in whole numbers;
- movement during the reading; a look at another state than the last one of the pose log; a look before the end of the tour, or more than 60 seconds after it (`PROPOSAL` for the number); time and steps that do not fit together;
- pictures of the start shown again in any view, although the state is another one;
- files of a solve that was never begun, and strange files of a broken-off one.

**Not found, and it cannot be from the files:** a program that throws a reading away and writes an error in its place. Afterwards nobody can do that, because the record's hash is in the registry.

**Each check was tried twice** (`test_d49_camera_end_joined.py`): it finds its own fault and nothing else, and with this one check taken out of the program the fault is no longer found. The one exception is the net for files that cannot be read at all; it is only shown to work.

**Old records** (shown again after the changes)**:** a run without `camera_end` is judged as before. `FACT`: the code of `679dfc3c` made one run with cameras and one from compiled plans and judged them; the new code judged the same folders. Both verdicts are the same to the last byte.

**Pinned list:** `g6_camera_end.py` is on it (`PIN_WHEN_PRESENT`). No existing check broke. The hash of the pinned code is another one now, so a run that was begun with the old code cannot be continued with this one. No such run exists.

## 4. What was wrong in the first part

1. **If only `END.json` could not be written,** the record said "seen as solved" and "not kept" at once. The check called that a fault: a full disk would have made the **whole run** INVALID.
2. **If a request could not be written,** it was named all the same. The same consequence.
3. **If the simulation gave no state, or a time that is no number, at the very end,** the program broke, and the record of the tour would have been lost.
4. **If a file was in its place and only then an error came,** the record said that the file was not there: again INVALID (found by the review). Now the file is looked at, not the error.
5. The check did not compare the error, the number of views and the state read, and it did not know the end of the pose log, the pictures of the start or the tickets of other solves.

All repaired and tested.

## 5. Still missing

| What | Waits for |
|---|---|
| **the call from the tour:** after the last operation, arms standing still; a second view if the first is not enough. It moves the cube once more, so the second look is at a later state than the pose log's last one: the check compares only the first look | G5's final tour program |
| the real reader; the time and disk for the second set of pictures (about as much as at the start) | G5 |
| the answer to section 2 | the user |
| a look at the changes since `14f27ff4` | – |

**Open: a worker that is ended during the reading at the end** (review, point 3). `FACT`: the record is written only after the reading. If the worker is killed there, there is no record, although the tour was over. That works in both directions:
- **Against us:** a finished, good tour is lost. If the cause was not provably outside, the solve has failed.
- **For us, wrongly:** if the cause was outside, the solve begins again once (draft §5.4), **even if the finished tour had failed.** So a failed solve could get a second chance. Neither the page nor the program said so before.
- The second set of pictures comes when the worker is largest, so a shortage of memory is more likely there than elsewhere. There is no time limit for taking the pictures.

**Not built, on purpose:** it touches the restart rule. `PROPOSAL`: before the reading, the worker puts the tour's finished record on the disk, and the runner logs its hash, as it does at the start. If the worker is ended after that, this record counts, with `NOT_READ`, and the solve is **not** begun again. To be settled for it: the question how such a solve counts (part of question 6), the check of both files in both checkers, and what happens if the worker is ended between the two steps. Rough size: one to two days with a review (`INFERENCE`). **It should be settled before the first practice solve that reads at the end.**

## 6. Limits

- **A reader could tell that it is the end.** The request holds the arms' joints and what the robot believes about the cube. At a start the arms always stand the same way, at the end they do not. Nothing in the request says "end" (tested), but a program that knew the start posture could tell. That is open. It matters for a reader that means harm or was trained on it. Leaving the joints out would close it, if G5's reader can do without them.
- Without a pose log nobody can check that the cameras looked at the last state. G6 requires the pose log anyway (V3-2).
- The line in the attempt registry is that of the record, which holds the hash. The end reading has no line of its own, unlike the start: nothing is done after it that could depend on it.
- If the worker is ended during the reading at the end, the tour's record is lost: section 5.
- Solves in which our program broke are left out of the lines, as in the report of the starts.
- **Everything was tried with stand-ins:** a picture is a line of text, the tour a replayed record.

## 7. For the reviewer, in this order

**Changed since `14f27ff4`:** `_put`, `check`, `reads_at_end`, `touches_the_tour`, `verdict_report`, `for_verdict`, `repeat_notes` and five lines in `problems`; the same in `g6_rescore.py`; one line each in `g6_rerun.py` and `g6_camera_run.py` (`comparable_block`, `never_final`).

1. `read_at_end` and `EndSession.finish`: can anything still cost the tour's record, or claim something that was not kept?
2. `g6_camera_run.Session.read_end`, `run`, `block_now`; the few changed places in `g6_exec.py`: can the word reach `pass` anywhere?
3. `check` and `problems` against `_camera_ends` and `_end_attempt`: does anything still make a run INVALID that should not, or leave one that should be? `touches_the_tour` above all.
4. `reads_at_end` and `ought`: what tells a new run from an old one.
5. `repeat_notes`, and the notes in `g6_rescore.compare`.
