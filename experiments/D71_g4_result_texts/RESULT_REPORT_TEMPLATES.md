# How the result of the scored G4 test will be reported

**Written on 2027-01-01, after the freeze (`caa08d32`, P-312) and before any scored or planned-fault tour had flown.** `PROPOSAL`: the user has not seen or approved these texts; only the two passages marked "approved" are the user's own. Nothing here is a result. The scored run is not approved. **Repaired on the same day after a reading by somebody else** (`REVIEW_D71.md`; what changed: `REPAIRS_D71.md`), and again after a second reading (`REVIEW_D71_REPAIRS.md`). Extended on the same day with the two narrow margins and the chances of D73 (items 6 and 8 of the block, the lines "How close it was"); this last change had no second reader. Extended once more on the same day, still before any scored tour: the errata of the frozen text (D74) and the margin of the early-release tours (D75), items 6, 8 and 11; no second reader either.

## How to use this page

1. `report_numbers.py` reads the verdict, the printout of the second judge and the records, and names the letter of the report (`TEMPLATE:`). **Nobody chooses the letter.**
2. Every `{{NAME}}` is filled with what the program prints under that name. The program gives the source beside it; the table at the end repeats it. Three are filled by hand and are marked so.
3. No sentence is left out, softened or moved. A number that does not exist is given as "not given", with the reason; so is a source that is missing. Neither is ever written as "none" or 0.
4. Whatever somebody wants to add goes under the heading **"Added after the result was known"**, with the date. The same holds for a correction of this page after today.
5. Every final verdict gets exactly one report. If the program refuses with exit 2 or 4, a source is missing, old or of another run, and the line says which; it is brought in order, then the report is written. Damaged files of the run itself are no such case: they make the test invalid, letter D. Exit 3 means that the judges differ: letter C, or D, E1 or E2 with the block of C.
6. Nobody writes one of the sentences that section 5.7 of the registration forbids, or a rate for real robots.

| Letter | Outcome | The verdict file says |
|---|---|---|
| A | passed | PASS, final |
| AW | every tour passed, but a required cause analysis is not reported yet | PASS, final; a cube slid more than 0.10 mm after a carry (section 5.3) |
| B | not passed, a tour failed | NOT PASSED, final; every tour has a record, no disagreement of the judges |
| C | not passed, the judges disagree | the judges differ on a tour or on the word |
| D | invalid | INVALID, final; or final verdicts with different words that the next paragraph does not settle (to be reviewed, section 5.6) |
| E1 | not passed, ended by the rules for interruptions | NOT PASSED by rule 6 of P-300, whatever the records say |
| E2 | not passed, stopped with tours missing | NOT PASSED, final; a tour has no record |
| N | no result yet | anything that is not final |
| F | no scored run, because the planned-fault practice tours did not all pass | there is none; the reading of D-3 decides. If the user allows the scored run all the same, its report is one of the others and names the row |

**Several final verdicts.** The first one counts (section 5.6). If a later one has another word: with the same inputs the result is D, to be reviewed. With other inputs the registration names no such case; this page chooses the stricter way: a "not passed" that came first stays, and an end by rule 6 of P-300 counts even if it came later. Otherwise, and whenever a repeat was not identical, D. Every kept verdict stands in item 11.

If two fit: E1 before D (section 7.3 of the registration), D before the others (section 5.6). That E2 goes before C and B is the choice of this page; the registration only says "not passed" for all three. If the judges differ in D, E1 or E2, the block of C (sentence and table) is put in as well, and the counts of good and failed tours and the largest values read "not given" there; the stored values stand in that block.

## The fixed block

It stands in every report at the place marked **[FIXED BLOCK]**, whole and in this order. In F, the places marked (run) say "no scored tour has flown".

> **1. Simulation only.** Everything here happened in a simulation (MuJoCo), on one computer. No real arm, gripper or cube was used, and nothing is said about how often a real robot would succeed.
>
> **2. What was not shown, whatever the result:**
> - that a real robot could measure the angles by which arm A aims. They come from the cube's true place in earlier simulation runs;
> - that aiming helped in this test: no tour was flown without it for comparison;
> - how often faults are noticed: two tours for each of five faults are no rate;
> - sequences longer than six moves, whole solves of the cube, a camera, a new plan after a failure;
> - the two-layer grip (it failed 3 of 5 tours in practice round 2 and is left out), and three kinds of movement that were left out of all plans (edges 5 and 6, carry 8);
> - that arm B can hold and arm A turn;
> - faults late in a tour: each planned fault comes at the first possible place after the first turn;
> - that the measuring is right: both judges read the same stored measurements.
>
> The run shared processor and memory with other programs on the same computer. That can change its duration and the number of interruptions; that it does not change the movements is what the repeats test.
>
> All limitations: section 12 of the registration.
>
> **3. Two limits of the maker are not kept.** Arm A's joint 2 goes to 120 degrees; the maker's data sheet ends at 116 (its robot description, which the model follows, at 120). In the 30 plans: 6 of 153 carries, in 5 tours. Flown (run): {{J2_FLOWN}}. Arm B's wrist turns back after a turn at up to 565 degrees per second; the data sheet allows 180 degrees per second. This is the commanded peak; the real speed in the simulation is not recorded. Flown (run): {{WRIST_FLOWN}}. A real arm could not fly these tours as they are. The user knew both before the freeze (P-303).
>
> **4. The scored sequences were not unknown when the robot was changed.** On 2026-12-24, before aiming was decided, all 30 were planned offline, without simulation, and the turns of the 20 tours without a fault were counted (32 half turns, 88 quarter turns). The count was used in the work that led to aiming: in the chances reckoned for the repair and for aiming, and for the borders of an earlier test with a straight cube. The user was told of the count only on 2027-01-01, before the freeze (P-312). Whether aiming would have been added without it cannot be shown. The angles themselves come from other tours, and no rule names a scored tour (registration, section 0, item 12).
>
> **5. The drop check.** At an early release of a one-layer cube the drop check alone did not see the drop; the watch that follows it did (the test with cubes dropped on purpose, D45: the check let all 5 of 5 such drops pass, the watch then stopped all five; aiming was switched off in those trials). Which rule stopped each planned-fault tour here (run): {{STOPS_FAULT}}. Releases checked (run): {{RELEASES}}.
>
> **6. Practice round 4 was 10 of 10, and the same robot fails a tour that we know.** Development tour 887114 ended with 2.12 degrees of twist in the cube's core although arm A aimed; the limit is 2.0. Flown again with round 4's program it came out equal (P-271, P-285). Round 1 failed (2 of 6), round 2 failed (7 of 10), round 3 passed (10 of 10) with an exception for one restart, round 4 passed (10 of 10) without one. After each of the first three something was changed.
>
> **The narrowest margin of round 4 was not the one that the frozen text names.** In one turn (s28173, t14) the layers that should stay still drifted by 0.974 degrees; the limit is 1.0. The registration (section 12, item 7) calls the twist "the thinnest judged margin of all", with 1.776 of 2.0 degrees. The drift was noticed on 2027-01-01, after the freeze and before any scored tour (P-314). No rule and no limit was changed for it. Aiming does not make the drift smaller. Another limit was not named either: where the cube lies after the pick-up. In round 4 it was up to 2.19 mm off; beyond 3.0 mm a tour fails (`experiments/D73_drift_margin/README.md`).
>
> **A third narrow place concerns the two tours in which arm A lets go too early.** The program has to decide to stop no later than 0.2 seconds after the last touch of a fingertip; when the arms then stand still is not judged. In one of the cubes dropped on purpose before the freeze (D45, trial A06) it was 0.175 seconds, and only because the falling cube brushed a finger once more; without that it would have been 0.215. There the robot acted on its decision only 2.04 seconds after the fingers had parted. A late decision of this kind can come only if arm A holds the cube from above; how it holds it in the two scored tours was not looked up before the run. The registration names 0.04 seconds as this margin (section 12, item 7) and says of these trials only that none was too late. This was noticed on 2027-01-01, after the freeze and before any scored tour. No rule and no limit was changed for it (`experiments/D75_early_release_margin/README.md`).
>
> **7. What aiming did in its own test** (ten development tours, P-271): the mean square of the twist was 38 % lower than in copies without the angle. The twist itself was about 21 % smaller. The number is uncertain (3 to 64 % of the mean square), and the test was passed only just (chance test 0.043, at most 0.05 was allowed). Against the robot of rounds 2 and 3 the mean square was about 23 % lower, a twist about 12 % smaller. Neither number is the true gain. No half turn was brought from above the limit to below it.
>
> **8. What had been expected.** Before the run the chance that no turn goes above 2.0 degrees was put at about 1 in 2 by counting (before round 4: about 1 in 4), and by two reckonings from before round 4 at about 2 in 3 (range 1 in 3 to nearly 1) and about 3 in 4 (range 1 in 4 to 1). The tour that is known to fail is counted in the first two. The chance to pass is lower, because other faults come on top.
>
> **These chances covered the twist only.** After the freeze, and before any scored tour, it was reckoned for both limits, the twist above 2.0 and the drift above 1.0 degrees: at least one such turn in the 20 tours without a fault about 1 in 3 (33 %; 4 to 68 % fits the records; by counting 45 %). A second reading had 38 %, and 43 % with the turns of the tours with planned faults (11 to 71 %). For the drift alone 19 % (0 to 52 %), for the twist alone 23 % (3 to 65 %). A start that lies too far off adds next to nothing (the user had first been told about 1 in 20; that was wrong and was corrected on the same day, D73). False stops of the drop check and the tours with planned faults are in none of these numbers (D73). For the two early-release tours the records give no rate: six comparable drops, none stopped too late. By the way it happens the chance that at least one of the two is stopped too late lies between almost none and about 3 in 10; the six records alone do not rule out 6 in 10 (D75). That holds if arm A comes from above in both; otherwise the chance is smaller.
>
> **The chance to pass** was put, before the run and all dangers together, at a little above 1 in 3, by fair ways to reckon between 1 in 4 and 1 in 2. Not counted in it: a crash of our own program, which ends the test (`experiments/D76_before_the_scored_choice/README.md`). Before the freeze the user had been told "about even at best" (P-311).
>
> **9. Replaced, lost, repeated, exceptions.**
> - Tours replaced before the freeze: none of the 30 (P-307). The run's own list says (run): {{REPLACED}}.
> - Starts (run): {{STARTS}}. Interruptions and every other start that did not end well (run): {{INTERRUPTIONS}}. Evidence and time lost: {{INTERRUPTION_EVIDENCE}}.
> - Tours lost in flight (run): {{LOST_TOURS}}.
> - Tours flown again to compare them bit by bit (run): {{REPEATS}}. Asked for were {{REPEATS_ASKED}} and every lost tour. Repeats that broke off: {{REPEATS_BROKEN_OFF}}.
> - Every exception used (run): {{EXCEPTIONS}}.
> - Eleven changes before the freeze made a pass more likely, six of them decided after results had been seen (registration, section 0, item 12). One of these is the exception for a cube that still touches a finger (P-295).
>
> **10. The planned-fault practice tours** (D-3, unscored, flown after the freeze): {{D3_WORD}}, {{D3_PASSED}} passed. {{D3_TOURS}}. Starts of these tours that broke off, with the cause (the word before does not count them): {{D3_BREAKS}}. If they did not all clearly pass, only the user could allow the scored test: {{D3_ROW}}. Even five of five would still fit a failure rate of up to 45 % per tour.
>
> **11. How it was judged.** Rules: `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`, frozen in `caa08d32`. **What is wrong or missing in that text** was looked for after the freeze and before any scored tour; it stands, with the right sentences, in `experiments/D74_registration_errata/ERRATA.md`. The frozen text was not changed, and no limit, criterion, plan or program is touched by it. Run (run): commit {{RUN_COMMIT}}, list of files {{MANIFEST_SHA}}. Every kept verdict (run): {{VERDICT_FILES}}. The rules were written by those who built the robot, after seeing it fly; the second readers were AI assistants.
>
> **12. Slide of the cube after a carry** (run): {{CAUSE_ANALYSIS}}. It is not judged. Above 0.10 mm the rules ask for a cause analysis, reported with the result before any claim (section 5.3). Where the slide is not known, it is not known either whether an analysis is required; the rules do not speak of that case.

## A. Passed

(Only if no cause analysis is required, or the required one is named in item 12. Otherwise AW.)

**Title:** G4 passed in simulation (c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3)

*Title phrase and passage approved (P-303, P-282), word for word:*

> G4 passed in simulation: 20 of 20 clean tours and 10 of 10 fault tours. A clean tour has six random moves. Every grip in a handoff holds one layer only; this was narrowed after the second practice round. The third practice round was called the last, and it passed; after it two things were added, and a fourth round was flown: arm A aims, and the drop check is more patient. Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter. A real robot would have to measure these angles itself; that has not been shown.

**What the number of tours allows.** {{CLEAN_GOOD}} tours without a fault were good. That still fits a failure rate of up to {{CLEAN_RATE_UPPER}} per tour (one-sided 95 %). With planned faults {{FAULT_GOOD}} were good ({{FAULT_GOOD_EACH}}). Both judges agree on {{JUDGES_AGREE}} tours.

**How close it was.** Largest twist in a turn: {{TWIST_MAX}}, limit 2.0. Largest drift of the other layers in a turn: {{DRIFT_MAX}}, limit 1.0. Cube furthest from its place at the start of a tour: {{START_OFFSET_MAX}}, limit 3.0 mm. Half turns at which arm A aimed: {{AIMED_HALF_TURNS}}. In the clean tours: largest error of a turn {{TURN_ERROR_MAX}} (limit 2), slip {{SLIP_MAX}} (limit 1), handoffs {{HANDOFF_MAX}} (limits 1 mm, 2 degrees). Early-release tours: {{TF5_TIMES}}.

**[FIXED BLOCK]**

**The run.** {{COMPUTE_HOURS}} hours of computing in the tours; first start {{FIRST_START}}, last record {{LAST_RECORD}}; largest memory {{MEMORY_MAX}}; waits for memory {{WAITED_FOR_MEMORY}}; {{SPEED}}.

**What this does and does not start.** The verdict is not the sign-off. G4 is signed off only by the user's own yes (`SIGNOFF_ROW_R4.md`). Nothing in G6 starts by itself.

## AW. Every tour passed, but a cause analysis is still missing

**Title:** The scored G4 test: no result is claimed yet, a cause analysis comes first

> **Nothing is claimed yet.** By the records every tour was good, at both judges. But after a carry a cube slid further than 0.10 mm. The rule was written before: then the cause is worked out and reported together with the result, before anything is claimed. {{CAUSE_ANALYSIS}}.

The slide itself is not judged, and the analysis does not change the word of the verdict. As soon as it is written, the program is asked again with `--analysis`, and report A is made with it.

**Nobody writes:** "passed", in any form, before that.

**[FIXED BLOCK]**

## B. Not passed: a tour failed

**Title:** G4 was not passed in simulation: {{CLEAN_GOOD}} clean tours and {{FAULT_GOOD}} planned-fault tours were good; all had to be

> **G4 was not passed.** The rule was written before: one bad tour is enough. {{CLEAN_GOOD}} tours without a fault and {{FAULT_GOOD}} with a planned fault ({{FAULT_GOOD_EACH}}) were good. Tours on which both judges agree: {{JUDGES_AGREE}}. This is the result of G4. It stays, and no tour is flown again to change it.

**The tours that failed:** {{FAILED_TOURS}}.

This list gives what the judges found first and the class that goes with it. It is not yet the cause. The cause is looked for in the records afterwards and reported separately.

**Nobody writes:** "nearly passed", "passed but for one tour", "only the limit of 2.0 degrees was missed", or a share of good tours without the sentence that all had to be good.

**The same numbers as with a pass.** Failure rate of clean tours that this still fits, upper end: {{CLEAN_RATE_UPPER}} (one-sided 95 %). Largest twist in a turn: {{TWIST_MAX}}, limit 2.0; turns above the limit: {{TWIST_ABOVE}}. Largest drift of the other layers in a turn: {{DRIFT_MAX}}, limit 1.0; turns above the limit: {{DRIFT_ABOVE}}. Cube furthest from its place at the start of a tour: {{START_OFFSET_MAX}}, limit 3.0 mm. Half turns at which arm A aimed: {{AIMED_HALF_TURNS}}. In the clean tours: turn error {{TURN_ERROR_MAX}}, slip {{SLIP_MAX}}, handoffs {{HANDOFF_MAX}}. Stops in clean tours: {{STOPS_CLEAN}}. Early-release tours: {{TF5_TIMES}}.

**[FIXED BLOCK]**

**The run.** {{COMPUTE_HOURS}} hours of computing in the tours; first start {{FIRST_START}}, last record {{LAST_RECORD}}; largest memory {{MEMORY_MAX}}; waits for memory {{WAITED_FOR_MEMORY}}; {{SPEED}}.

**What follows** (section 6, P-188 D-6 a). G4 stays unsigned. Another attempt is the user's choice. It needs a new revision of the rules, a new reading, a new freeze and new seeds; if the robot changes, a new practice round, too. Every attempt is then reported, this one included. The 30 seeds of this run are never used for scoring again.

## C. Not passed: the judges disagree

**Title:** G4 was not passed in simulation: its two judges disagree; failed at both of them: {{FAILED_AT_BOTH}}

> **G4 was not passed.** The rule was written before: the test passes only if both judges say so and agree on every tour. They do not: {{JUDGES_DIFFER}}.

| | First judge (`verdict.py`, `criteria.py`) | Second judge (`tools/verify_g4.py`) |
|---|---|---|
| Word, by the records | {{VERDICT_BY_RECORDS}} | {{SECOND_JUDGE}} |
| Tours that pass | {{FIRST_PASSES}} | {{SECOND_PASSES}} |

**Failed at both judges: {{FAILED_AT_BOTH}}.** These tours failed whatever becomes of the difference, and one is enough for "not passed". Failed at one judge only: {{FAILED_AT_ONE}}. Same word, but another reason: {{OTHER_REASON}}.

**No common number of good tours and no agreed measured value is given, and neither reading is called the right one here.** Largest values stored in the records, for the search for the cause and not as a result: {{STORED_LARGEST}}. Neither judge is repaired for this run. Cause of the difference: {{JUDGE_CAUSE}}. If one judge turns out to be wrong, the report gives both readings and the cause, the result stays "not passed", and what follows is a new decision of the user (P-300, rule 4; P-303).

**Nobody writes:** "passed by the first judge", or a count of good tours from one judge alone.

**[FIXED BLOCK]**

**The run.** {{COMPUTE_HOURS}} hours of computing in the tours; first start {{FIRST_START}}, last record {{LAST_RECORD}}; largest memory {{MEMORY_MAX}}; waits for memory {{WAITED_FOR_MEMORY}}.

**What follows.** As in B.

## D. Invalid

**Title:** The scored G4 test is invalid. It says nothing about whether the robot passes

> **The test is invalid.** That is neither a pass nor a fail. Reason: {{PROBLEMS}}.

If the reason is a repeat that was not identical: the same tour, flown twice with the same program and the same numbers, did not come out the same ({{REPEATS}}). Then the records of this run cannot be relied on, the good ones included.

If the reason is a damaged, missing or foreign file, the values below and in the fixed block say which file could not be used. If it is two final verdicts with different words, both stand in item 11, and the result is to be reviewed.

**What the records said, for completeness, not as a result:** first judge {{CLEAN_GOOD}} clean and {{FAULT_GOOD}} planned-fault tours, second judge {{SECOND_JUDGE}}. Tours that failed: {{FAILED_TOURS}}.

**How close it was** (from the records, for completeness, not as a result). Largest twist in a turn: {{TWIST_MAX}}, limit 2.0. Largest drift of the other layers in a turn: {{DRIFT_MAX}}, limit 1.0. Cube furthest from its place at the start of a tour: {{START_OFFSET_MAX}}, limit 3.0 mm.

**Nobody writes:** "would have passed", "would have failed", or that only a formality was broken.

**[FIXED BLOCK]**

**The run.** {{COMPUTE_HOURS}} hours of computing in the tours; first start {{FIRST_START}}, last record {{LAST_RECORD}}; largest memory {{MEMORY_MAX}}; waits for memory {{WAITED_FOR_MEMORY}}.

**What follows.** The cause is found first. A new test would be allowed by the rules. It needs the user's yes and a new freeze, and its report names this one.

## E1. Not passed: ended by the rules for interruptions

**Title:** G4 was not passed in simulation: the run was ended by its rules for interruptions

> **G4 was not passed.** The rule was written before: one crash of our own program, or a second interruption without a shown cause, ends the test as not passed, whatever the tours say, also in a repeat after 30 good tours. That happened: {{ENDED_BY}}.

**What the records said up to then:** {{CLEAN_GOOD}} clean and {{FAULT_GOOD}} planned-fault tours were good. Failed: {{FAILED_TOURS}}. Without a record: {{MISSING_TOURS}}. By the records alone the first judge says {{VERDICT_BY_RECORDS}}, the second {{SECOND_JUDGE}}. What would have made the test invalid besides: {{PROBLEMS}}. This is reported for completeness and does not change the result.

**How close it was** (from the records, for completeness, not as a result). Largest twist in a turn: {{TWIST_MAX}}, limit 2.0. Largest drift of the other layers in a turn: {{DRIFT_MAX}}, limit 1.0. Cube furthest from its place at the start of a tour: {{START_OFFSET_MAX}}, limit 3.0 mm.

**Nobody writes:** "the robot passed, only the computer failed". The result is "not passed", and the user knew the rule (P-300, rule 6; P-303).

**[FIXED BLOCK]**

**The run.** {{COMPUTE_HOURS}} hours of computing in the tours; first start {{FIRST_START}}, last record {{LAST_RECORD}}; largest memory {{MEMORY_MAX}}; waits for memory {{WAITED_FOR_MEMORY}}.

**What follows.** The cause of the end is looked into first; then as in B.

## E2. Not passed: stopped with tours missing

**Title:** G4 was not passed in simulation: the run ended with tours missing

> **G4 was not passed.** The rule was written before: a run that stops before every tour has a record is not passed. Why it stopped: {{RUN_STOPPED}}. Without a record: {{MISSING_TOURS}}.

**What was flown:** {{CLEAN_GOOD}} clean and {{FAULT_GOOD}} planned-fault tours were good, counted against the full numbers. Failed: {{FAILED_TOURS}}. **No failure rate is given for a stopped run.**

**How close it was** (from the records, for completeness, not as a result). Largest twist in a turn: {{TWIST_MAX}}, limit 2.0. Largest drift of the other layers in a turn: {{DRIFT_MAX}}, limit 1.0. Cube furthest from its place at the start of a tour: {{START_OFFSET_MAX}}, limit 3.0 mm.

**Nobody writes:** "all tours that were flown passed" without the number that is missing in the same sentence.

**[FIXED BLOCK]**

**The run.** {{COMPUTE_HOURS}} hours of computing in the tours; first start {{FIRST_START}}, last record {{LAST_RECORD}}; largest memory {{MEMORY_MAX}}; waits for memory {{WAITED_FOR_MEMORY}}.

**What follows.** As in B.

## N. No result yet

**Title:** The scored G4 test has no result yet

> **There is no result yet.** The verdict program has given no final word. Still open: {{STILL_OPEN}}. Starts: {{STARTS}}. Hours of computing: {{COMPUTE_HOURS}}.

Nothing else about the tours is written in such a note: no count, no "so far good". (While the run goes on, the user hears the hours used and the interruptions, never the outcome of a tour: section 6. The program prints no more than this either, so that whoever writes down the cause of an interruption has not seen an outcome.) If no final word can come because the files do not hold together, that stands first under "still open".

**[FIXED BLOCK]** (its places marked (run) say "not given, no result yet")

## F. No scored run: the planned-fault practice tours did not all pass

**Title:** The scored G4 test has not been started: {{D3_PASSED}} planned-fault practice tours passed

> **The scored test does not start.** The rule was written before: "If a planned-fault practice tour fails after the freeze, the scored test doesn't start. We find the cause, then you choose." {{D3_PASSED}} practice tours passed. {{D3_TOURS}}. **G4 is neither passed nor failed: no scored tour has flown.**

The one line that fits the word of the reading ({{D3_WORD}}; `fault_smoke_d3/D3_READINGS_BEFORE_RUN.md`):

- NOT ALL PASSED: a tour failed. No tour is flown a second time for it.
- THE USER DECIDES: the judges disagree, a record was not judged, or the files do not hold together ({{D3_ALSO}}; {{D3_FILES}}; judges: {{D3_JUDGES}}). This is not in the words of the rule, and the user is asked before anything starts.
- NOT CLEARLY FROM OUTSIDE: a tour broke off, and the cause may be our own program ({{D3_ALSO}}). Nothing starts before the cause is known.
- INCOMPLETE: a tour is missing, and every break came from outside ({{D3_ALSO}}). The user decides.

Cause, as far as it is known: {{D3_CAUSE}}.

**Nobody writes:** "only a practice tour failed", or that the frozen robot is fine otherwise.

**[FIXED BLOCK]**

**What follows.** The cause is found from the records, then the user chooses. If the robot's program has to change, the frozen rules no longer hold for it: a new practice round and a new freeze come first.

## Where each number comes from

"Program" means `report_numbers.py`; it prints the exact field beside each value.

| Placeholder | Filled | Field |
|---|---|---|
| `VERDICT`, `VERDICT_BY_RECORDS`, `PROBLEMS`, `STILL_OPEN`, `ENDED_BY`, `RUN_STOPPED` | program | verdict file: `status`, `status_by_the_records`, `problems`, `unresolved_inputs`, `rule6.failed` and `failed_by_rule`, `run_stopped` |
| `VERDICT_FILES` | program | every `VERDICT_*.json` in `verdict_runs/`; the first final one counts |
| `FAILED_AT_BOTH`, `FAILED_AT_ONE`, `OTHER_REASON` | program | the same two sources; only if the judges differ |
| `SECOND_JUDGE`, `SECOND_PASSES`, `JUDGES_AGREE`, `JUDGES_DIFFER`, `FIRST_PASSES` | program | printout of `tools/verify_g4.py --compare`; verdict file: `second_judge`, `records` |
| `CLEAN_GOOD`, `FAULT_GOOD`, `FAULT_GOOD_EACH`, `MISSING_TOURS` | program | verdict file: `records.pass`; `MANIFEST.json`: `trials` |
| `CLEAN_RATE_UPPER` | program | verdict file: `clean.failure_rate_upper95` |
| `FAILED_TOURS`, `STOPS_CLEAN`, `STOPS_FAULT` | program | verdict file: `failure_reasons`; records: `safe_stop`, `A7d_log` |
| `CAUSE_ANALYSIS` | program | verdict file: `carries (reported, N-R3-2 A)`; the analysis named with `--analysis` |
| `RELEASES` | program | records: `A7d_log`, `handoff_logs.A7d` |
| `TWIST_MAX`, `TWIST_ABOVE`, `AIMED_HALF_TURNS` | program | records: `turn_logs.move.core_rot_deg`, `aim.angles_deg`; the largest value of the clean tours is compared with the verdict file |
| `DRIFT_MAX`, `DRIFT_ABOVE` | program | records: `turn_logs.move.nontarget_drift_deg`; the largest value of the clean tours is compared with the verdict file |
| `START_OFFSET_MAX` | program | records: `t0.start.core_offset_from_nominal_mm`; a tour without the value is named |
| `STORED_LARGEST` | program | the three largest values above, together; only if the judges differ |
| `TURN_ERROR_MAX`, `SLIP_MAX`, `HANDOFF_MAX`, `SPEED` | program | verdict file: `per_turn_max (G4-1)`, `per_handoff (G4-1)`, `throughput (G4-7)` |
| `TF5_TIMES` | program | `criteria.tf5_latency` on record and recording |
| `J2_FLOWN`, `WRIST_FLOWN` | program | plans: paths of the carries, turns, changes of the pads; records: what was flown |
| `REPLACED` | program | `MANIFEST.json`: `skipped_draws`; verdict file: `plans` |
| `STARTS`, `INTERRUPTIONS`, `LOST_TOURS` | program | `STARTS.txt`; verdict file: `rule6.events`, `rule6.lost`; the start logs in `scored_logs/`; for a lost tour without a record also the trial list |
| `REPEATS`, `REPEATS_ASKED`, `REPEATS_BROKEN_OFF` | program | verdict file: `selfcheck` |
| `EXCEPTIONS` | program | P-295 from the recordings; an interruption without a shown cause, second tries, pieces set aside from the verdict file; a row that allowed a small gap from the trial list |
| `COMPUTE_HOURS`, `MEMORY_MAX`, `WAITED_FOR_MEMORY`, `FIRST_START`, `LAST_RECORD` | program | records: `wall_s`, `peak_rss_mb`, `mem_wait`; `STARTS.txt`; file time of the records |
| `RUN_COMMIT`, `MANIFEST_SHA` | program | `MANIFEST.json` |
| `D3_WORD`, `D3_PASSED`, `D3_TOURS`, `D3_ALSO`, `D3_FILES`, `D3_JUDGES`, `D3_BREAKS`, `D3_ROW` | program | the reading written by `fault_smoke_d3/reading.py`; the row named with `--d3-row` |

| Placeholder | Filled | Source |
|---|---|---|
| `INTERRUPTION_EVIDENCE` | by hand | `scored_logs/INTERRUPTIONS.txt`, the recorder's file, the start logs. "None" if there was no interruption |
| `JUDGE_CAUSE` | by hand | what is known on the day of the report; otherwise "not yet known" |
| `D3_CAUSE` | by hand | the same |

## Statements that do not fit their source word for word

The order for this page (2027-01-01) named statements for every report. Each was compared with its source (`FACT`).

| Statement in the order | Source | What stands here |
|---|---|---|
| "the turns of the 30 scored sequences were counted" | §0 item 12, P-312, `7af21f45` | **does not fit exactly:** all 30 were planned; the counts of half and quarter turns are those of the 20 clean tours. Line 4 says so |
| wrist "up to 565 instead of 180 degrees per second" | §12 item 23 | fits; 565 is the **commanded** peak, worked out from the plan. Added, because no record holds the real speed |
| joint 2 "120 instead of 116 degrees" | §12 item 22 | fits the data sheet; the maker's robot description says 120. Added |
| the drop check alone did not see the drop | §0 item 17 (d), P-294 | fits; added that aiming was switched off in those trials |
| "38 % less twist" is the mean square, the twist about 21 % smaller | §12 item 19, P-275 | fits; added the range and the smaller difference against the robot of rounds 2 and 3, because P-275 says that neither is the true gain |
| never the pair of 38 and 58 % | P-233, P-242 (1) | fits. That pair was never about less twist: it is the chance of a turn above 2.0 degrees from two fitted curves, and no range |
| 887114, 2.12 degrees | P-271, P-285 | fits |
| replaced, lost, repeated, exceptions | §5.6, §7.3 | fits; "replaced" is known already: none of the 30 |
| *added on 2027-01-01 from D73:* the twist was the narrowest margin of round 4 | §12 item 7, P-287, P-288, P-314 | **does not fit:** the drift, 0.974 of 1.0 degrees, was narrower. Items 6 and 8 of the block say so; the frozen text stays as it is |
| *the same:* the chances told before the freeze | §6, `WORDS_FOR_THE_USER_R4.md` | fit, but for the twist only. Item 8 gives both limits with their ranges |
| *added on 2027-01-01 from D74 and D75:* the margin of TF5 is +0.04 s of 0.2 s | §12 item 7, §4, P-294 | **does not fit:** D45 trial A06 has 0.175 s. Items 6 and 8 of the block say so |
| *the same:* the other errata of the frozen text | `D74_registration_errata/ERRATA.md` | item 11 names the page; no sentence of this page rests on one of them |
