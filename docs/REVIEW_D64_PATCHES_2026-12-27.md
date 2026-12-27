# Reading of the D64 patch drafts A1 to A3 and B1 to B4 against P-278

2026-12-27. Reader: not the author of the drafts. Nothing applied to any branch. Read: `RULE_PROPOSAL.md` and `patch_drafts/` at `8f9d55db`, P-278 at `219a4479`, `g4-freeze-r3` at `acacdb5f`, `g4-round4-kit` at `3446904e` (its additions up to `a9b3f806` only looked through). Tried in a separate clone in the scratch folder, MuJoCo blocked, with made-up plans. `FACT` = tried or read in the code; `INFERENCE` and `PROPOSAL` are marked.

## 1. Answer

The core is right: a touching plan is replaced, counted and proven; an unmeasured or changed plan never is. **Two parts of the rule are in no patch:** nothing looks at gaps below 5 mm, and the checksum of the measuring programs is whatever is typed on the command line. **After a passed round 4 the B patches do not fit, and the gap check measures with the wrong hand pose.**

| Patch | Word | Why |
|---|---|---|
| A1 `scored_list.py` | **AGREED** | reason, count and evidence as in the rule |
| A2 `fill_scored_trials.py` | **WITH POINTS** | 1, 2, 3, 4 |
| A3 `plan_provenance.py` | **WITH POINTS** | 2, 3 |
| B1 `run.py`, import scan | **WITH POINTS** | 5, 6 |
| B2 (for FC2) | **WITH POINTS** | right today, wrong number after round 4 (section 4) |
| B3 (for FC3) | **WITH POINTS** | the same |
| B4 (for P16) | **WITH POINTS** | the same, and it no longer applies |

None is NOT AGREED. Points 1 and 2 should be settled before A2 and A3 are applied.

## 2. Does it do what the rule says?

| Rule | Result (`FACT`) |
|---|---|
| touches -> `path_touches`, next draw, counts to 5 % | yes. One in 31 passes, two are refused (R8) |
| not measured, not in the result, other checksum -> refusal | yes, all three; no way found from there to a replaced draw. A plan with one touching **and** one unmeasured path is replaced; the contact is proven, so that is right |
| no single plan exchanged for a small gap | yes: no reason exists for it, and `confirm` finds a plan listed as touching that does not touch |
| **below 5 mm the user decides on all** | **not in any program** (point 1) |
| the two-layer grip decides nothing | yes |
| nothing loosened after a stop | by option: no option changes limit or reasons, but the pin can be exchanged (point 2). By file: point 3 |
| anything beyond the rule | one addition, sensible: an extra compiled plan that touches but is neither used nor named stops the work |

### Points

1. **Gaps below 5 mm pass in silence** (serious). All 30 plans with a gap of 0.1 mm: the fill program writes the list, and its report does not mention it. `confirm` prints a number, but its exit code stays 0. `PROPOSAL`: fill and provenance name plan, step and gap of every such path (not the turns) and end with a refusal unless the number of a decision-log row is given; that number goes into the report. The program then needs the user's decision, it does not make it.
2. **The pin is only typed in** (serious). A result of changed programs passes if their own new checksum is given with `--gap-pin`. The registered value is in P-274 (`b8df50c1...`), which no program reads. `PROPOSAL`: put it as a constant beside the reasons in `scored_list.py` (A1), drop the option, or compare it with the log row. Rule 2 (new checksum with its reason) then becomes a visible change of a file.
3. **An edited result passes if its own checksum is made again** (medium; it takes intent). Two "touches" turned into "free": accepted, no draw replaced. So does a result measured with another planner or scene; that one `gap_check.py verify` finds, but it is only a step in the order of work, and it measures nothing. `PROPOSAL`: at the freeze measure once more from a clean checkout and compare all values (about 20 minutes; P-274 shows that repeating gives the same values), and let the provenance report demand the result of `verify`.
4. **The stop comes late** (small). With two touching plans and no replacements compiled yet, the program first asks for two more plans (exit 3), and refuses only after they exist. The outcome is the same, but plans are compiled after the limit has been broken. `PROPOSAL`: count before asking.
5. **The frozen gap result is never opened** (medium). `run.py` only requires that the file exists. Without a replaced draw the list names no gap result, so any file at that place passes. `PROPOSAL`: the list always carries the checksum of the gap result, and the start check compares it with the frozen file. That also answers question 6 of the README: not enough as it is.
6. **The tests of the gap check and of the fill program are not run at the freeze** (small): they lie outside `tests/` and are not in `EXTRA_REST` of `tools/freeze_groups.py`.
7. Text (small): the sentence of rule 1 "the planner had accepted the plan" is produced by no program; the verdict shows only the number. It must stand in the report template. The open `FILL` places are P-278 now.

## 3. Do they apply today?

**Yes** (`FACT`), on `main` `219a4479` with the five freeze branches and `g4-plan-gap-check` merged, no conflict. Complete order that worked:

T1, T2, T3 -> SC1_01, E4A, E7A -> **A1, A2, A3** -> 01R, 02, 03R, 04 to 09 -> SC1_02, FC1 -> FC4A -> **B1, B2, B3, B4**.

- A1 to A3 also fit after the series; A1 and A3 also fit plain `main`; A2 needs `g4-freeze-r3`.
- B1 needs series S. **B2, B3 and B4 replace FC2, FC3 and P16.** After FC2 and FC3 they no longer apply, and the other way round.
- RW4A, RW7 and RW8 fit as before. RW4B and FC4B not tried.
- Tests: the reasons, fill, provenance, import scan and gap check files pass (117; 10 more need MuJoCo and were skipped), as do the plan gate, the runner tests selected by "frozen, check, list, closure, written", the D-3 kit and the verdict file under the same selection, with one expected failure (`test_the_committed_runner_is_frozen` needs `FROZEN = True`).

## 4. Round 4

**Not as they are** (`FACT`). Round 4 adds 5 frozen paths and 4 controller paths.

| | Today | With round 4 |
|---|---|---|
| frozen paths with S and D64 | 90, `73fa7c32...` | **95, `071eb5c96d57e334776b7a915082e8054bb7ef0e790ef5222b1a1bc53971de34`** (tree of `3446904e`; order of the list counts) |
| A1, A2, A3, B1 | apply | apply; tests of A pass |
| B2 | right | applies, but does not allow 95 |
| B3 | right | applies, its test fails (95, not 90) |
| B4 | right | **does not apply** (same line, now 87) |
| **patch 04** (`tests/test_g4_criteria.py`) | applies | **conflict**, one place |
| **patch 06** (`tools/verify_g4.py`) | applies | **conflict**, one place |
| 05, 09, SC1_02 | apply | clean once 04 and 06 are solved |

So series S itself must be made again after round 4, with new checksums and a reader. The round's pages do not say so yet.

**The gap check does not turn arm A's hand** (`FACT`). `gap_check.py` takes the planned pose and has no input for the angle. Round 4 has its own program for it (`pilot_r4/gaps_aimed.py`): arm A moves in, closes, arm B moves away. Still missing:

- **The half turn itself.** Arm A keeps the turned hand until the next handover; the robot only then goes back to the planned pose. Arm B's way to the turn, the turn, its open hand and its way back are measured with the planned pose only, in both programs. That "all gaps, also with the turned hand" are measured is therefore not right yet. On the 28 development plans the smallest gap arm to arm there is 13.0 mm. `INFERENCE`: 1 degree moves a part 20 cm from the cube by 3.5 mm, 40 cm by 7 mm; a contact is unlikely, a gap near 5 mm is not excluded. To be added before the round's plans are judged.
- **The way out of the turned pose:** back to the planned pose, or into the first step of a carry.
- **For scored plans:** the angle belongs into `gap_check.py` itself, with the checksum of `aim_numbers.json` in the result, and `confirm` and A2 must refuse a result without it. Today they accept it without a word. This changes the programs: new checksum in the log, all tests, the 28 plans again (P-274).
- **A target that cannot be reached with the angle** is neither "touches" nor "not measured" in P-278. Round 4 stops and asks. For scored plans the user has to decide this **before** they are compiled.

## 5. Missing tests

1. All plans below 5 mm: refused without a log row, named in the report (fails today).
2. A result by other programs with their own checksum: refused (accepted today; the test in A2 tries only a wrong one).
3. A result with other planner files or another scene: refused, or `verify` demanded.
4. Two touching plans without compiled replacements: R8 stop, not "compile".
5. Start check: missing gap result, and one that does not belong to the list.
6. One plan with a touching and an unmeasured path; a touching plan of a **fault** tour (all touching ones tried are clean tours).
7. The whole chain with the real programs: `plan_table.py --before-list`, `measure`, fill, `confirm`, provenance. So far each test makes its own gap result by hand.
8. After round 4: a result without the angle, or with another table, is refused.

## 6. Not checked

Everything that needs MuJoCo or the real compiler; the whole files `test_scored_g4_runner.py` and `test_post_pr2.py` (B2's number only read); RW4B, FC4B; round 4's additions after `3446904e` in the patch trial. Conflicts 04 and 06 were only located, not solved.
