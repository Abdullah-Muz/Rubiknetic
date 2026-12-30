# Is G4 ready to be frozen? (after practice round 4)

2026-12-30, fourth version, branch `g4-freeze-text-r4`, tried on `main` `48e2fe0d`. **Prepared only. The freeze is not approved, nothing is applied to any branch.** A second reader (a model, not a person) read it three times: `312ca64a` "must change first", `4a48b8a5` "may be merged as preparation; the gap programs may be pinned as they are" (`patches/r4/REVIEW_R4.md`). `e8182cae` "may be merged as preparation" after four small points. These are worked in since; those last changes nobody has read.
Details: `patches/APPLY_ORDER_R4.md` (patches, frozen list, tests), `patches/r4/FREEZE_PROCEDURE_R4.md` (steps, what to undo), `patches/r4/FILL_LIST_R4.md` (numbers and texts), `patches/r4/after_yes/TEXTS.md` (what waits for an answer).

## In short

**Not ready.** The user has said yes to the six rules (P-300). The programs fit today's `main`, and their tests pass in a copy that is frozen on trial. Missing: his answer to the words, one more reading of `Y7` to `Y11`, of the text and of the page (all changed after their first reading), the 30 scored plans.

**To be known before any yes:** the robot that would be frozen fails one known development tour. Tour 887114 ended with a core twist of 2.12 degrees with the aiming angle (limit 2.0; P-271), and round 4's program flew it equal once more (P-285). Round 4 was 10 of 10 in other tours.

## Ready (`FACT`, tried from an empty copy)

- **One order, one script,** and a second one that runs all six test processes without a simulation step.
- **The gap check** takes arm A's turned targets and, since the reader's finding, puts **cube and arm B where the robot then sends them** (up to 2.5 mm beside the plan). All ten plans of round 4, old against new: 143 of 1,200 compared paths change, **no word changes, nothing touches, nothing is below 5 mm** but arm B's known open fingertip (2.23 mm). Largest losses: 12.0 to 11.2 mm and 10.3 to 9.7 mm (carries). It does not measure what the arms miss their targets by (round 4: up to 0.95 mm there). The 28 development plans: without the angles every distance as before, with them nothing touches (`../D64_scored_plan_checks/results/dev28_gaps_2026-12-30.md`).
- **The frozen list has 97 paths** (95 by the coverage scan and the two files of the second judge, P-300).
- **The freeze tests can now reach "0 failed, 0 skipped".** Before, they could not, on `main` either: three files prove that they load no MuJoCo, which cannot hold beside files that load it. They get a process of their own; the skipped test of a branch that no longer exists now asks today's program. Two tests would have failed only after the freeze, because the scored list then exists; every trial now runs with stand-ins for it.
- **No verdict of the 36 recorded tours changes**, and both judges agree on all of them, also with every waiting patch applied. **No file that moves the robot changes.**
- **The way back** if the freeze breaks off was tried with git: plans, list and gaps get commits of their own first. The version before would have deleted the 30 plans.
- **D-3's kit** measures its gaps with the programs that will be frozen, and its tests run on frozen code, too.
- The first scored start is refused if MuJoCo, numpy, scipy, Python or one of the 41 shape and table files is not round 4's.

## Missing

| What | Waits for |
|---|---|
| `Y7` to `Y11`, read again: the program that judges the scored run, the launcher, the runner's and the re-run tool's logs. First reading: "must change first", R1 to R11 (`patches/r4/REVIEW_R4.md`); all worked in, unread in this form | next |
| What follows from joint ranges beyond the maker's data sheet (P-223 "not decided"; 2 of 47 carries of round 4) | the user |
| The words (`patches/r4/WORDS_FOR_THE_USER_R4.md`) and the points there that the user has not been told | the user |
| Text of the pre-registration, read until accepted. The whole draft is there: `patches/r4/PREREG_TEXT_R4_DRAFT.md`, made by a program | the two above; then the numbers that only the scored plans and the freeze can give |
| 30 scored plans, gaps, scored list | the user's yes; about 6 hours, and about as long again for the proof before the commit |
| `indep_check.py` and the regression with today's robot (about 2 hours of simulation; the text and the old runbook ask for them, the procedure of this page did not have them) | the freeze |
| A log row for limitation 18 (cube states are stored readings); `RW8` cites one. A draft exists (`patches/FREEZE_COMMIT_EDITS.md` section 2.10, C8, on `g4-freeze-r3`; copied into `patches/r4/LOG_ROWS_DRAFT_R4.md`), never entered; the user has not answered on it | whoever keeps the log |
| Seed search, freeze commit, freeze tests (3 hours, real simulations) | at the freeze |

## Answered (P-300, 2026-12-30)

Yes to all six rules, word for word in the log and in the draft: next draw if arm A cannot reach a turned place; a crash of our program in a planned-fault tour is "not passed"; a release that nobody saw fails; both judges must agree, and both are frozen; a failed planned-fault tour after the freeze stops the scored run; fixed rules for interruptions, and going on after 120 hours.

**Where text and programs did not do what he read** (found by the D-3 author, checked here): after a crash behind the last tour, or with a lost tour never repeated, the verdict program could print PASS. `Y7` to `Y11` repair that: PASS must now be proven, and the judge asks the second judge itself; details in `patches/r4/after_yes/TEXTS.md`.

## Questions to the user, in this order

**1. May the written rules of the test carry these words?** `patches/r4/WORDS_FOR_THE_USER_R4.md`, parts 1 to 7. *Recommended:* yes. *Strongest objection:* the list of what was changed after results had been seen is long: eleven changes make a pass more likely, seven make it harder, two only take away a second try. *Cost:* reading time, about 15 minutes.

**2. Joint ranges.** In 2 of round 4's 10 tours arm A's second joint goes to 120 degrees; the maker's data sheet ends at 116, his robot model at 120. *Recommended:* go on and say so beside every result. *Objection:* the narrower range had been approved (P-17, P-97 (4)) and was never switched on. *Cost of narrowing:* new plans, a new practice round, a new freeze.

**3. Six starts at most?** He read "an interruption from outside is always resumed"; the program allows six starts, then the test is not passed. *Recommended:* keep six; round 4 needed two. *Objection:* a bad week with many power cuts could end the test although the robot did nothing wrong.

**4. Too much memory:** does a tour that grows above 1.5 GB and still finishes count as a crash? *Recommended:* no, only if the program is above 1.5 GB when it is ended; it is reported. *Objection:* his words were "using too much memory counts as a crash", without that limit.

**5. Two programs change after round 4** (`run.py`, `selfcheck.py`): they mend their own logs after a power cut and refuse other versions. Neither moves the robot nor stands on the controller list. By the letter of P-210 (2) only scoring, report and text may follow without a new round. *Recommended:* accept. *Objection:* it is an exception, and exceptions add up.

**6. May the 30 scored plans be made, and then the freeze?** Only after 1 to 5 and the second reader.

To be told, no question: the freeze tests run as six processes instead of four; the start of the scored run is checked against round 4's versions and shapes.

## Order of work

Second reader for `Y7` to `Y11` and the text; questions 1 to 5; then the steps of `patches/r4/FREEZE_PROCEDURE_R4.md`; then D-3; then, as a question of its own, the scored run.
