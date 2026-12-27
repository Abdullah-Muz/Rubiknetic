# Second reading of the D64 patch drafts (P-278)

2026-12-27. Read: what changed from `8f9d55db` to `517732cb` on `g4-plan-gap-check`. First reading: `REVIEW_D64_PATCHES_2026-12-27.md` (`308e5298`). Nothing applied to any branch. Tried in two clones in the scratch folder, MuJoCo blocked, with made-up plans; the real measurement of 2026-12-27 was only read. `FACT` = tried or read in the code; `INFERENCE` and `PROPOSAL` are marked.

## 1. Answer

All seven points of the first reading are worked in, and they work. **One serious point is new: the program takes a "stop" of the user for a "go on".** It sits in the reading of the log row (A1) and in the text that asks for the row (A2). With that settled I have no objection to the drafts for today's robot.

| Draft | Word | Why |
|---|---|---|
| A0 | **AGREED** | |
| A1 `scored_list.py` | **WITH POINTS** | the log row, section 3. Rule R11 itself: agreed |
| A2 `fill_scored_trials.py` | **WITH POINTS** | the text at exit 4, section 3. The rest: agreed |
| A3 `plan_provenance.py` | **AGREED** | uses the same row check, so it gains from the change in A1 |
| A4 `verdict.py` | **AGREED** | |
| B1, B2, B3, B4 | **AGREED** | for today's robot; after round 4 as in `ROUND4_CHANGES.md` |
| B5 | **AGREED** | needs its line in the log first ("four processes", P-187 #16 a, becomes five) |

## 2. What I tried

| Case | Result (`FACT`) |
|---|---|
| **1. All 30 plans with 0.1 mm** | |
| no row | stops, names all 30, writes nothing |
| row for another gap result | refused |
| row only RECORDED, or with the standing approval as status | refused |
| **row: question "go on with all 30, or stop the freeze?", answer "Stop"** | **ACCEPTED** |
| **row: "the user does not want to go on with all 30"** | **ACCEPTED** |
| row that names the standing approval P-214 in its text, but has the right status | accepted |
| row without question, answer or number of gaps | accepted |
| **2. Changed measuring programs with their own checksum** | refused. Also if the constant is changed and the programs are not |
| **3. Edited result, checksum renewed** | |
| list unchanged | refused by the list check (rule R11), which scored start and verdict both call |
| list changed as well | start and verdict find nothing; **measuring again finds it** (A3, tried with a stand-in for the measurement) |
| edited before the fill | the fill accepts it; again only A3 finds it |
| **4. Touching fault tour** | right for all ten fault seeds, TF1 to TF5: next draw, listed, right fault step. In the provenance check too; a touching draw without a step for its fault is refused there |
| **5. `try_order.sh`** | every step fits on `main` `219a4479`; 90 paths, `73fa7c32...`. With round 4 (`982e0d4a`): 04, 05, 06, 09, SC1_02 and B4 fail, 95 paths, `071eb5c9...`, as the list says |

Case 3 means: **the measurement in A3 is the only protection against an edited result together with an edited list.** It must therefore not be skipped at the freeze.

## 3. Does the wording make a mistake likely? Yes

The program cannot know whether the user has answered. But three things make a wrong row likely:

1. **It looks only for words in the row.** This log quotes question and answer word for word (P-277 to P-279). A row about a stop written in that way holds "go on with all 30" in the question, the checksum, and the status "APPROVED (USER DECISION ...)". It passes as a yes.
2. **The text at exit 4 is a recipe.** It says which status, words and checksum are needed "to go on", but not "ask the user first". An agent that only wants the program to continue can follow it in good faith.
3. **The standing approval (P-214) covers recommendations unless the user objects.** Without a clear word here, "I recommend going on" can turn into a row. The check of the status catches this only if the row is honestly labelled.

`PROPOSAL`, small:

- The decision stands in a field of its own, outside any quotation: exactly one of `DECISION: GO ON WITH ALL 30` and `DECISION: STOP THE FREEZE`. Neither, both, or STOP: refused.
- The row must also hold `Question, <date>: "` and `Answer: "`, and the number of gaps and the smallest one (for example "30 gaps, smallest 0.1 mm"). Then it is visible what the user was shown.
- Refuse the row if it names P-214 or "standing approval".
- Text at exit 4, first line: "Show the user these lines and ask him. His standing approval (P-214) does not cover this. Write no row before he has answered; quote question and answer word for word." Name both ways, going on and stopping, with equal weight.
- Tests: the two accepted rows in bold above must be refused.

## 4. The four questions of the README

1. **A2:** no way found from "not measured" or "below 5 mm" to a replaced draw. Past exit 4 without the user's yes: yes, by the rows above.
2. **R11 and the measuring program** say the same as the rule. R11 on the real measurement: PR3 ten free, no gap below 5 mm; PR2 ten free, 21 gaps; D10 five free, one not measured, **15 gaps, not only the three carries at 0.6 mm** (the other twelve are of another kind, the next one 1.9 mm). The README should say 15.
3. **A3:** yes, it closes the edited result, and only the commit may differ. The list of plans must be the one of the first measurement; that is checked.
4. **B5:** a process of its own is right. Its two files pass together in the order in which they will run, without MuJoCo.

Small, no condition: if the gap check fails, A3 still compiles all plans again, which takes hours; and with `--only` it measures all plans again each time (about 20 minutes).

## 5. The user's words, and round 4

- **Table in `RULE_PROPOSAL.md`: agrees with P-278.** Question, answer, the rule as told and the parts "told earlier or following" are given correctly. Section 1 is unchanged since `8f9d55db`. One detail could be added to the last line: that a gap is shown without the turns of the cube.
- **`ROUND4_CHANGES.md`: agreed.** The question about a target that cannot be reached is fair, names the other choice and claims no answer.
- **Correction of my first reading, section 4.** I wrote that arm A keeps the turned hand during the half turn. **That is wrong.** Before every turn the robot first brings arm A back to the planned direction (`do_turn` calls `recentre`; `FACT`, read again at `982e0d4a`). It stays turned only if that step finds an error above 5 mm and is skipped. Round 4's `gaps_after.py` describes this correctly and measures both postures. Right in my note was only that neither program measured these paths at that time. My estimate of 3.5 to 7 mm applies to the skipped case alone.

## 6. Tests and what was not checked

Passed on the finished state: list, fill, provenance, import scan and gap check 148 (10 with the robot's shapes skipped); frozen paths, registered list and D-3 list 9; verdict, freeze groups and dry run all but two, both expected: `FROZEN` is not yet `True`, and one test needs MuJoCo.

Not checked: everything that needs MuJoCo or the real compiler, above all the real second measurement of A3 and group five with the robot's shapes; the whole files `test_scored_g4_runner.py` and `test_post_pr2.py`; RW4B and FC4B; `gaps_after.py` beyond its description.

## 7. Third reading, 2026-12-27: only the shared point on A1 and A2

Read: `1fc8debf` on `g4-plan-gap-check`. Tried in a new clone: every step of the order fits, and the tests of list, fill and provenance pass (136).

**A1 AGREED. A2 AGREED.** A3 uses the same check and stays AGREED. My point is settled. The drafts still wait for their time (`NEXT_STEPS.md`).

| Row (`FACT`, the same result in A2 and in the check that A3 uses) | Result |
|---|---|
| my two examples: question quoted and answer "Stop"; "does not want to go on with all 30" | both refused now |
| proper stop | the fill ends (exit 5), also if nobody names the row |
| proper go on, but not named | asks the user, does not use it by itself |
| field only inside the quoted question or answer; "The user said not DECISION: GO ON ..." | refused |
| field in bold, or with a full stop behind it | refused; the safe side |
| empty answer, wrong number of gaps, P-214 named | refused |
| two rows, one go on and one stop, whichever is named; two rows with the same number | refused |
| two rows, both go on | accepted, right |
| **answer "Stop", field GO ON** | **accepted** |
| answer "Go on", field STOP | stops |
| go on row, beside a stop row without the checksum or without the field | accepted; the program cannot recognise that stop |

**No stop is read as a go on any more, as long as the field agrees with the answer.** The contradiction can only be seen by a reader, and so can an invented answer.

**Is the text at exit 4 enough?** Against a mistake in good faith, yes: "ASK THE USER FIRST" is the first line, P-214 is excluded, both choices have the same form. `PROPOSAL`, no condition: add one sentence, "The last words must say what the quoted answer says; if the answer is not clear, ask again", and let the reader of the freeze commit compare field and answer. A program should not try to understand the answer.

Small, no condition: any later row that quotes the other field **and** the checksum blocks the go on, even a row that is only RECORDED. That is the safe side; whoever keeps the log should not quote the fields.

### `NEXT_STEPS.md`: true

`FACT`, tried with `main` `219a4479` and `g4-round4-kit` `60be1360`:

- D64 merges into `main` without conflict: 37 new files, all in its own folder. A0 fits on it.
- Neither that folder nor `tools/freeze_groups.py` is covered by a list of frozen or controller paths, on `main` or on the round 4 branch.
- Without A0, `tests/test_freeze_groups.py` fails on the unknown name `D64_CODE`; with it, that failure is gone. (One other test of the file needs a file that my reduced clone did not have, and the one with MuJoCo was not run.)
- Round 4 merges afterwards without conflict, with A0 as well. Its three measuring programs are the same files byte for byte.

One condition stands there already and matters: after the merge the three programs must not change on either side.
