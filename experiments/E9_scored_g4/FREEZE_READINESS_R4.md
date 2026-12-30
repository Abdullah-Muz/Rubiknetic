# Is G4 ready to be frozen? (after practice round 4)

2026-12-30, third version, branch `g4-freeze-r4`, tried on `main` `59699025`. **Prepared only. The freeze is not approved, nothing is applied to any branch.** A second reader (a model, not a person) read it three times: `312ca64a` "must change first", `4a48b8a5` "may be merged as preparation; the gap programs may be pinned as they are" (`patches/r4/REVIEW_R4.md`). `e8182cae` "may be merged as preparation" after four small points. These are worked in since; those last changes nobody has read.
Details: `patches/APPLY_ORDER_R4.md` (patches, frozen list, tests), `patches/r4/FREEZE_PROCEDURE_R4.md` (steps, what to undo), `patches/r4/FILL_LIST_R4.md` (numbers and texts), `patches/r4/after_yes/TEXTS.md` (what waits for an answer).

## In short

**Not ready.** The programs fit today's `main`, and their tests pass in a copy that is frozen on trial. Missing: the user's answers below, the text of the pre-registration, the 30 scored plans.

## Ready (`FACT`, tried from an empty copy)

- **One order, one script,** and a second one that runs all six test processes without a simulation step.
- **The gap check** takes arm A's turned targets and, since the reader's finding, puts **cube and arm B where the robot then sends them** (up to 2.5 mm beside the plan). All ten plans of round 4, old against new: 143 of 1,200 compared paths change, **no word changes, nothing touches, nothing is below 5 mm** but arm B's known open fingertip (2.23 mm). Largest losses: 12.0 to 11.2 mm and 10.3 to 9.7 mm (carries). It does not measure what the arms miss their targets by (round 4: up to 0.95 mm there). The 28 development plans: without the angles every distance as before, with them nothing touches (`../D64_scored_plan_checks/results/dev28_gaps_2026-12-30.md`).
- **The frozen list has 95 paths,** worked out by the coverage scan; 97 if the second judge joins (question 3c).
- **The freeze tests can now reach "0 failed, 0 skipped".** Before, they could not, on `main` either: three files prove that they load no MuJoCo, which cannot hold beside files that load it. They get a process of their own; the skipped test of a branch that no longer exists now asks today's program. Two tests would have failed only after the freeze, because the scored list then exists; every trial now runs with stand-ins for it.
- **No verdict of the 36 recorded tours changes**, and both judges agree on all of them, also with every waiting patch applied. **No file that moves the robot changes.**
- **The way back** if the freeze breaks off was tried with git: plans, list and gaps get commits of their own first. The version before would have deleted the 30 plans.
- **D-3's kit** measures its gaps with the programs that will be frozen, and its tests run on frozen code, too.
- The first scored start is refused if MuJoCo, numpy, scipy, Python or one of the 41 shape and table files is not round 4's.

## Missing

| What | Waits for |
|---|---|
| New checksum of the gap programs in the log (P-278) | the row is drafted (`patches/r4/LOG_ROWS_DRAFT_R4.md`); reading and measurements are done |
| Text of the pre-registration, read until accepted | the answers below |
| 30 scored plans, gaps, scored list | the user's yes; about 6 hours, and about as long again for the proof before the commit |
| Seed search, freeze commit, freeze tests (3 hours, real simulations) | at the freeze |

## Questions to the user

Nothing is decided. In this order; each needs its own answer.

**1. May the pre-registration carry these words?** Shown word for word before the freeze, as promised (P-282): scope phrase, the paragraph on aiming, the changed decisions (`CLAIM_ROUND4.md`), the exception for planned faults, "the drop check alone did not see an early release; the watch that follows it did", and that the planned-fault tours fly after the freeze.
*Recommended:* yes. *Strongest objection:* the list of what was changed after results were seen is long, and **five** of the changes make a pass more likely: one-layer grips only, aiming, the more patient drop check, the exception for a planned drop fault (TF5), and replacing a drawn tour that touches. *Cost:* reading time.

**2. If arm A cannot reach a turned place in a drawn tour, may the next draw replace that tour, as for a tour that touches, within the same 5 %?** It did not happen in round 4 (27 of 27 reached).
*Recommended:* yes; a program finds it before the tour is flown, and the tour would certainly break off. *Objection:* it takes out a tour that could only fail, so it helps us; the report must say so. *Cost:* none; if the answer is no, such a find stops the freeze. Needed before the plans are made.

**3. The two judges.**
- **a. A program error in a planned-fault tour: NOT PASSED or INVALID?** The text says one thing in one place and another in the other. *Recommended:* NOT PASSED, as for a clean tour. *Objection:* one bug in our own program, even in the logging, would end G4 as NOT PASSED although the robot did nothing wrong. INVALID would allow a new run; that is also what speaks against it, because it is a second try after the results were seen.
- **b. If the check of a release never saw arm A's fingers part, does the tour fail?** Today one judge passes it, the other does not. *Recommended:* fail, because nothing was checked. *Objection:* a good tour could be lost for a recording fault, and so could a planned-drop tour (TF5) that the watch had stopped correctly. It has not happened: the parting was seen in all 83 releases of round 4, and the reader found no such case in 76 records.
- **c. PASS only if both judges say so, and the second one frozen, too?** *Recommended:* yes. *Objection:* a mistake in the second judge could then block a good result until you decide. *Cost:* two more frozen files.

**4. What happens if a planned-fault tour fails after the freeze?** No rule exists.
*Recommended:* no scored run, no repetition, the cause is worked out, then you choose. *Objection:* the scored plans exist by then. *Cost:* a repair of the robot's program means a new practice round (about a day) and a new freeze.

**5. At 120 hours of computing: go on and tell you, instead of stopping?** About 60 hours are expected (`INFERENCE`).
*Recommended:* go on. *Objection:* it raises the chance to pass, because a stopped run counts as NOT PASSED. *Cost:* computing time beyond 120 hours, if it comes to that.

**6. Fixed rules for an interrupted run?** An interruption from outside (memory, power, restart) is always resumed. **One** crash of our own program ends the run as NOT PASSED; so does a second interruption whose cause cannot be shown, a closed window included. Lost tours are flown again afterwards and must be identical.
*Recommended:* yes, with the small addition to the verdict program (`Y6`): the rules are only text today, so the program could still print PASS where they say NOT PASSED. *Objection:* it is hard. Two closed windows could cost 60 hours. **A crash while a tour is only being repeated fails G4 even after 30 passed tours,** and a worker that holds more than 1.5 GB when it is ended counts as our own crash (it used 0.7 GB in round 4). *Cost:* about 2 hours for every lost tour.

**7. May the 30 scored plans be made, and then the freeze?** *Only after 1 to 6.*

To be told, no question: the freeze tests run as six processes instead of four; the start of the scored run is checked against round 4's versions and shapes.

## Order of work

Questions 1 to 6; then the steps of `patches/r4/FREEZE_PROCEDURE_R4.md`; then D-3; then, as a question of its own, the scored run.
