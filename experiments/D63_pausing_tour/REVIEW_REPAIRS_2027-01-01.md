# Second reading of the repairs M1 to M4 (2027-01-01)

Read: branch `g5-pausing-aim` at `915692be`, folder `experiments/D63_pausing_tour/`, against `82e55abb` and the findings of `REVIEW_PAUSING_AIM_2026-12-31.md` (`g5-v3-review`). The reader is an AI assistant and did not write the repairs. DEVELOPMENT; UNSCORED. No simulation, no MuJoCo, no planner; nothing of the package was changed. RAN = with a program of my own or the package's tests, in a clone of my own; READ = from the text.

## Verdict

**The four repairs do what they were written for, and recording the gaps changes nothing in the flight.** The pausing tour stays switched off, so nothing is urgent. **Three things must change before they are used:** the judge's check passes a paused record whose pauses have been taken out (R1); a saving that failed looks like one that worked, and three duties of the runner are missing (R2, R3); and the question to the user prices way 1 too high and way 2 too low (R4).

| Repair | State after this reading |
|---|---|
| M1 | good. One sentence of the page is too wide (R6) |
| M2 | catches every wrong, missing or swapped angle that I tried; does not catch pauses that are missing (R1) |
| M3 | the count is right; the question is not yet ready to be asked (R4) |
| M4 | works on the ordinary way; weak where saving itself fails (R2), and the list of duties is not complete (R3) |

## Findings

**R1 (medium; M2; RAN). A missing pause entry can pass.** `paused_aim_check.py:45-67`, `:109-127`.
1. *All entries taken out.* Record of s28176 with one pause; `pauses` emptied, `ops` and `aim` cut back to the first part. `problems` gives `[]`, although the record has 6 turn logs for 3 turns in the list and `ops_completed` 26. The check accepts a `pause` that is still in the list as "never reached" and does not ask whether the tour went on.
2. *One entry of two taken out.* If a pause gives back only another pause (first view, then a second one), the list is the same with and without its entry. Without it: `[]`.

Smallest repair: (a) a `pause` left in the whole list is NOT_CHECKABLE unless the tour ended in a safe stop or an error before it; (b) `ops_completed` and the number of `turn_logs` must fit the list; (c) the pause writes its number (1, 2, ...) into its entry and the check asks for an unbroken row. (c) finds a missing entry in the middle; for the last one the number of pauses has to stand somewhere else too, for example in the witness line.

**R2 (medium; M4; RAN). When saving fails, `kept` does not say so.** `keep.py:46-58`, `:80`. With a full disk at `fsync` the caller gets `kept = {"folder": ..., "files": {}}`, without `not_saved`, and all four files lie in the folder, unnamed. With too little memory for the arrays only two of four are named and nothing says that two are missing. Duty 6 of the page looks for `not_saved` and would see nothing. Smallest repair: `write_broken` also gives back the parts that failed, with the reason; `tour` puts them into `kept["not_saved"]`; a part that failed is removed or named as incomplete.

**R3 (medium; M4; duties of G5's runner). Three are missing.** `REPAIRS_2027-01-01.md` section 4.
1. *A normal kill.* RAN: SIGTERM during a pause leaves nothing; `keep.tour` never gets to work. `proof_tour.py:313, 349` turns that signal into an error first; G5's worker has to do the same. The page names only the hard kill. Runs of this project have been ended from outside before.
2. *The hidden turns.* READ: `record_so_far.json` holds the whole list with the hidden first part. Draft v3, section 7.1: the hidden turns are written only to a file that camera software, monitor, solver and planner cannot open. `<run>_kept` has to fall under that rule, above all when the same tour is flown again.
3. *A new `Pause` for every tour.* RAN: with the pause of an earlier tour still on the module, an error before the first pause of the next tour saves the **earlier** tour's record, trace and signals under the new name. One tour per process avoids it; the page does not ask for that. Smallest repair in the program: `keep.tour` sets `mod.PAUSE.rec = mod.PAUSE.h = None` before it starts.

The seven duties that are there are right. Add to number 4: a folder in `<run>_kept` that no witness line names is a finding as well (a crash between the two).

**R4 (medium; M3; RAN and INFERENCE). The question is not yet fair.** `REPAIRS_2027-01-01.md` section 3.
1. *Way 1 may cost nothing.* The second plan undoes the hidden turns, so its first turn depends on them. I let the project's solver answer 1000 hidden rows of three turns (the development draws of `return_home.py`, no planner): 58 answers begin with U2 (5.8 %, so "1 in 18" holds), **51 of them because the last hidden turn was U2 itself**, the other 7 because it was a turn of D. In the start grasp, where the first part has to end anyway, U is the face that is free, and a turn costs no step. So the last hidden U turn can be made there, at the very end, with no operation more (`INFERENCE`; whether the real planner does that already, or can be told to, was not tried). Then the first part ends with a turn and nothing is refused. In the other 7 the two turns of opposite sides could change places. "More operations in many tours" is the price of the strictest form only.
2. *How often.* So the refused share is probably well below 1 in 18; the page says "or fewer" but gives the user no better number. "At most 2 to 3 of the 48 tours" is an expected value (48 x 0.058 = 2.8), no upper limit.
3. *Way 2's price.* "Only in the tours concerned" means every second plan that begins with U2, also those that today's tour would accept: `return_home.py:52` asks only how the plan begins. And six operations more are four hand-overs and two carries more, each of which can fail; the table names only the time.
4. *What is equal.* Ways 1 and 3 both make the half turn without an angle; the numbers 1.18 and 0.73 deg2 (P-271) come from half turns directly after a receive, so they describe way 3, not way 1.

Smallest repair: count with the planner, once that is approved, how often a first part ends with a receive **and** the second plan begins with U2; add the free form of way 1; name the hand-overs in way 2; then ask.

**R5 (low; M2; RAN). Without a pause it is not quite G4's own check.** All ten practice records of round 4 pass both. Of nine changed records both fail seven; two pass here and fail in `criteria.py` (`_aim_failures`): an extra receive with the value `null` in `aim.angles_deg`, and an extra field in `aim`. Cause: `have.get(k) != want.get(k)` (`:119`) and no look at the keys of `aim` (`:115`). Smallest repair: compare the two tables as wholes and ask for exactly the two keys. The sentence "then it is today's check" (`:5`) is wrong until then. Also not looked at: the numbers `pairs` and `carries` in `angle_table` (999 passes).

**R6 (low; M1; RAN). A plan that the pause itself refuses has no `angle_table`.** `pause.py:329-332`: it is written only after the pause's own look at the plan. The page says "it is written down also when the plan is then refused"; that holds for a refusal by the tour's checks (the angle), not for these. No such plan is flown. Smallest repair: the sentence.

**R7 (low; M2; RAN). What the hashes do not show.** The hash of a pause's plan stands in the same record as the plan. A path, a grasp point or the side of the last turn changed and the hash written anew: passes; with the old hash it is caught. **Two parts of the plan in the wrong order**, each with its own right hash: 2 of 5 possible cases pass (s28174, operations 1 to 3 against 4 to 6; s28181, 4 to 6 against 7 to 9), because the wording is the same and no later angle depends on it. So the change needs a deliberate forger, the wrong order only a fault of the writer. Smallest repair: one sentence under "Not seen"; G5's judge compares `plan_sha256` of the plan file with the registered list, and the hash of each pause's plan goes into the witness line before the tour goes on; number, steps and times of the entries must rise, and each pause's `steps` must begin where the ones before have left the cube (`whereabouts.py` has the rule).

**R8 (low; M4; RAN). Ctrl-C while the files are being written replaces the first error.** `keep.py:81` catches `Exception` only, so the caller gets `KeyboardInterrupt` without `kept`; the first error is only its context. The text says that the error is never replaced. Smallest repair: the sentence, or `BaseException` there.

**R9 (low; M3; READ). The stored count cannot be repeated from this branch.** The 30 scored plans came to `main` after the branch's base `40235ea2`; the result names no folder and no commit. I took them from `caa08d32`. Smallest repair: name commit and folders in the result.

## The questions, one by one

| Question | Answer | How |
|---|---|---|
| Does every pause that brings operations write down unknown pairs and carries? | every one whose operations are flown, yes; R6 for the rest. If the note itself fails, the tour goes on, the entry says so, and the judge's check then fails the record | RAN, READ |
| Does recording change the flight? | **No.** Two stored plans on the toy with and without the note, `ENABLED` False and True: every command, trace and signal equal; the records differ only in what also differs between two equal runs (ticket, clock, plan path, hash of the state) | RAN |
| Wrong, missing, swapped angle | all caught (but see R5 for an angle too many) | RAN |
| Wrong order, missing entry, changed operation | R1, R7 | RAN |
| "8 of 168" | **right.** Their program gives the stored file again; my own count gives the same eight plans, all U2: three scored (draws 533002, 533505, 533509), one of round 3, one of D10, three of the batch. All 168 differ in turns, seed and operations. The 30 scored plans are in it. Two of the 12 plans of round 2 were never flown | RAN |
| "1 in 18" | right as the chance that the second plan begins with U2 (solver: 58 of 1000); see R4 for "at most" | RAN |
| Is way 2 without effect while off? | yes, as far as it can be seen without the real graph: old and new program gave the same answer to 2072 questions on the made-up graph (1241 of them "no plan" in both). Nothing in D63 or D59 asks for `aimed=True` | RAN, READ |
| Does `keep.tour` save in every error path, and does the error reach the caller? | saves for a disturbed pause, a memory error later, any error after the first pause; the same error goes on, also through a pickle. Not in R2, R3.1, R8 | RAN |

## Tests

RAN, in a clone with a plain Linux git: `test_d63_repairs.py` 74, `test_d63_aim.py` 45, `test_d63_pausing.py` 69, `test_d63_proof_tour.py` 34, `test_review_d63.py` 19, `test_d63_compile_ends.py` 3: **244 passed, none failed.** Not run, as ordered: `test_d63_fit.py`, `test_d63_return_home.py`, `test_review_d63_2.py`. They have to run before anything is built on `pause.py` and `return_home.py`.

## Not checked

The real planner, compiler and simulator; D59's judge and runner with these parts, because they do not call them yet; whether the real arms or a real kill behave like the toy. The freeze `caa08d32` came after this branch: `seq_tour.py`, `aim_check.py`, `run_job`, `exception_record` and `_aim_failures` are the same there.
