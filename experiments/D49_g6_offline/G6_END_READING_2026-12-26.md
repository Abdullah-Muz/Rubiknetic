# G6: the cameras look at the cube again at the end of a solve (first part)

2026-12-26. UNSCORED; `PROPOSAL`; **not connected, not reviewed.** File `g6_camera_end.py`, tests `test_d49_camera_end.py` (stand-ins only).

**Why it is needed:** the claim says "Cameras read the cube at the start and at the end" (draft v3.1, sections 3.1 and 3.5). Only the start was built.

## 1. How it works

1. After the last operation the tour, in the same simulation, hands over the pictures, one view or two.
2. The reader gets **exactly the form of a start,** with a new ticket. It is not told that this is the end, nor what was read or planned before. A reader that knew it was the end could lean towards "solved".
3. One of four words is kept: `SEEN_SOLVED`, `SEEN_NOT_SOLVED`, `ILLEGAL` (a state that cannot exist), `NOT_READ`.
4. Pictures, requests, reading and `END.json` lie in a folder beside the run folder. The record of the solve holds the hash of `END.json`, and the record itself is logged as before.
5. Whatever goes wrong here becomes `NOT_READ`. **The tour is over by then, and its record is never lost through this.**
6. A check from the files alone: every hash, the form, the word worked out again, no movement while the pictures were read, a ticket of its own, and that the cameras looked at the last state of this tour.

## 2. What it does not decide

**Whether a solve has passed is still decided by the scorers from the simulation's state.** The report puts both side by side: passed; passed and seen as solved; not read; **seen as solved but not solved** (the serious case); solved but seen as not solved.

**Question to the user (`PROPOSAL`), before the freeze:**
- **(a) Reported beside the verdict** (recommended, built so): the solve is judged by what is true. A reading mistake at the end is a mistake of the reader, not of the arms. The claim then says "k of N solved; the cameras confirmed m of them".
- (b) Needed for a pass: stricter, closer to a real robot without a simulator. But a hand that hides stickers would turn a solved cube into a failure, and one view identified the state in only 25 of 78 cases (`FACT`, G5's step results in the draft, section 3.3).

## 3. Still missing

| What | Waits for |
|---|---|
| the call from the tour: after the last operation, arms standing still, a second view if the first is not enough (it moves the cube once more) | G5's final tour program |
| `g6.camera_end` in the record; the check in the runner's integrity check and, written a second time, in the re-scorer; the lines in both verdicts; the files on the pinned list | nothing; half a day, better together with the connection |
| the repeat run: must the end reading be equal? Recommended: the word and the state yes, the picture hashes reported | the answer to section 2 |
| the time and disk for the second set of pictures: about as much as at the start (`G6_CAMERA_ROUTE_RUNNER_DESIGN.md`, section 6) | – |
| the real reader | G5 |

**For the reader:** can the reader find out by the request that it is the end (`robot_joints` and `robot_belief` differ from a start, because the arms stand elsewhere)? `INFERENCE`: yes, a program that knew the start posture could tell. The first view of every start has the same arm posture. That is not closed; it matters only for a reader that means harm or was trained on it.
