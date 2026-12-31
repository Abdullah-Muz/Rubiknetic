# Is G4 ready to be frozen? (after practice round 4)

2026-12-30, seventh version, branch `g4-freeze-text2-r4`, tried on `g4-freeze-steps23` (`main` `fde20b54` with steps 2 and 3). **Prepared only. The freeze is not approved, nothing is applied to any branch.** A second reader (a model, not a person) read it three times: `312ca64a` "must change first", `4a48b8a5` "may be merged as preparation; the gap programs may be pinned as they are" (`patches/r4/REVIEW_R4.md`). `e8182cae` "may be merged as preparation" after four small points. These are worked in since; those last changes nobody has read.
Details: `patches/APPLY_ORDER_R4.md` (patches, frozen list, tests), `patches/r4/FREEZE_PROCEDURE_R4.md` (steps, what to undo), `patches/r4/FILL_LIST_R4.md` (numbers and texts), `patches/r4/after_yes/TEXTS.md` (what waits for an answer).

## In short

**Not ready.** The user has said yes to the six rules (P-300). The programs fit today's `main`, and their tests pass in a copy that is frozen on trial. He has approved the words, too (P-303). Missing: the 30 scored plans, for which he has not been asked. Text, page and `Y7` to `Y11` were read twice by second readers (models); the last repairs were taken over as given (`patches/r4/REVIEW_TEXT_R4.md`, `patches/r4/REVIEW_R4.md`).

**To be known before any yes:** the robot that would be frozen fails one known development tour. Tour 887114 ended with a core twist of 2.12 degrees with the aiming angle (limit 2.0; P-271), and round 4's program flew it equal once more (P-285). Round 4 was 10 of 10 in other tours.

## Ready (`FACT`, tried from an empty copy)

- **One order, one script,** and a second one that runs all six test processes without a simulation step.
- **The gap check** takes arm A's turned targets and, since the reader's finding, puts **cube and arm B where the robot then sends them** (up to 2.5 mm beside the plan). All ten plans of round 4, old against new: 143 of 1,200 compared paths change, **no word changes, nothing touches, nothing is below 5 mm** but arm B's known open fingertip (2.23 mm). Largest losses: 12.0 to 11.2 mm and 10.3 to 9.7 mm (carries). It does not measure what the arms miss their targets by (round 4: up to 0.95 mm there). The 28 development plans: without the angles every distance as before, with them nothing touches (`../D64_scored_plan_checks/results/dev28_gaps_2026-12-30.md`).
- **The frozen list has 97 paths** (95 by the coverage scan and the two files of the second judge, P-300).
- **The freeze tests can now reach "0 failed, 0 skipped".** Before, they could not, on `main` either: three files prove that they load no MuJoCo, which cannot hold beside files that load it. They get a process of their own; the skipped test of a branch that no longer exists now asks today's program. Two tests would have failed only after the freeze, because the scored list then exists; every trial now runs with stand-ins for it.
- **No verdict of the 36 recorded tours changes**, and both judges agree on all of them, also with every waiting patch applied. **No file that moves the robot changes.**
- **The way back** if the freeze breaks off was tried with git: plans, list and gaps get commits of their own first. The version before would have deleted the 30 plans.
- **The finished text can be checked before the freeze:** `make_prereg_text.py final` finds every change outside the open places (step 12 of the procedure).
- **D-3's kit** measures its gaps with the programs that will be frozen, and its tests run on frozen code, too.
- The first scored start is refused if MuJoCo, numpy, scipy, Python or one of the 41 shape and table files is not round 4's.

## Missing

| What | Waits for |
|---|---|
| Text of the pre-registration, read until accepted. The whole draft is there: `patches/r4/PREREG_TEXT_R4_DRAFT.md`, made by a program | the numbers that only the scored plans and the freeze can give (17 places) |
| 30 scored plans, gaps, scored list | the user's yes; about 6 hours, and about as long again for the proof before the commit |
| `indep_check.py` and the regression with today's robot (about 2 hours of simulation; the text and the old runbook ask for them, the procedure of this page did not have them) | the freeze |
| A log row for limitation 18 (cube states are stored readings); `RW8` cites one. A draft exists (`patches/FREEZE_COMMIT_EDITS.md` section 2.10, C8, on `g4-freeze-r3`; copied into `patches/r4/LOG_ROWS_DRAFT_R4.md`), never entered; P-303 does not name it | whoever keeps the log |
| Seed search, freeze commit, freeze tests (3 hours, real simulations) | at the freeze |

## Answered (P-300, 2026-12-30)

Yes to all six rules, word for word in the log and in the draft: next draw if arm A cannot reach a turned place; a crash of our program in a planned-fault tour is "not passed"; a release that nobody saw fails; both judges must agree, and both are frozen; a failed planned-fault tour after the freeze stops the scored run; fixed rules for interruptions, and going on after 120 hours.

**Where text and programs did not do what he read** (found by the D-3 author, checked here): after a crash behind the last tour, or with a lost tour never repeated, the verdict program could print PASS. `Y7` to `Y11` repair that: PASS must now be proven, and the judge asks the second judge itself; details in `patches/r4/after_yes/TEXTS.md`.

**P-303 (2026-12-30): yes to the words and to four more points:** the page exactly as it stands at `03c9b9f2`; two limits of the maker are not kept, and every report of a result states both numbers; at most six starts; too much memory counts only at the end of a program; `run.py` and `selfcheck.py` may change after round 4. The text carries the answers; the approved page itself is not changed any more.

## The next question to the user

**May the 30 scored plans be made?** Only plans, their gaps and the list; no tour flies. About 7 hours in one window (`patches/r4/RUN_CARD_PLANS_R4.md`). *Recommended:* yes, after `g4-freeze-steps23` is on `main` (read by a second reader: "may be merged"; the card's block 2 is his). *Strongest objection:* from then on the tours are known; if the rules change after that, the text must say so. If a gap is below 5 mm he is asked again: all 30, or stop.
After that, each by itself: the freeze, the planned-fault tours, the scored run.

To be told, no question: the freeze tests run as six processes instead of four; the start of the scored run is checked against round 4's versions and shapes.

## Order of work

`g4-freeze-steps23` to `main`; the question above; then the steps of `patches/r4/FREEZE_PROCEDURE_R4.md`; then D-3; then, as a question of its own, the scored run.
