# Review: gap check, gap rule and list builder of G6 (`ec1dab75..6f4291f5`)

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. A reader who wrote none of it. Static geometry only, no simulation step, nothing repaired. Labels: `FACT` (run or read), `INFERENCE`, `PROPOSAL`.

## Verdict

| Piece | |
|---|---|
| `gap_check.py` | **NOT READY** for plans that count: a cut or changed plan can come out as OK (G1). The measuring itself is right |
| Rule for G6 | **READY WITH CHANGES** (G4, G5) |
| `g6_practice_camera_list.py` | **READY** as it stands; two small points (L1, L2) |
| Choice R, 24 hours | **agreed**, the reason needs a correction (L3) |

## 1. `gap_check.py`

**It measures with D62's program, unchanged** (`FACT`): both files have the hashes of `228aa114`, and they are compared before every use.
**Two plans of round 3, measured again by me:** 528163 `BELOW`, 528166 `OK`. The places below a limit are those of `228aa114` (10.3 mm to the table where the compiler thought 16.3; 14.3 mm with the other grip only). For 528163 all 106 rows equal the stored file, and so does the check of the check. 26 seconds each, 619 MB.

**G1 (HIGH): a damaged plan can be called OK** (`FACT`, three trials with changed copies of 528164):

| Copy | Result |
|---|---|
| only the first 6 of 25 operations | **OK, exit 0** |
| the same, and the field `fail` removed | **OK, exit 0** |
| arm B's grasp point of a turn on side y moved by **20 mm** | **OK, exit 0** |

- *Cut plan:* the program asks whether every path of each operation is there, but not whether every operation is there. The plan itself lists its 25 steps.
- *Moved grasp point:* some paths have no stored value of the compiler (last 40 mm to a side turn, arm A leaving and reaching its grasps). A change there is measured, but nobody notices that it does not fit the rest. The tour uses exactly this point.
- `PROPOSAL`: compare operations with the plan's steps; demand `fail` to be there and empty; check that grasp point, grasp joints and end of the way belong together; name the plan's expected SHA-256 (spec, summary or list) and refuse another one. The last point alone would catch all three.

**G2 (MEDIUM): two exit codes have a second meaning** (`FACT`).
- A crash gives **1, the code for "below a limit".** Tried: an output folder that does not exist. By the proposed rule 1 means "fly it".
- A wrong command line gives 2, the code for "touches". That is on the safe side.
- `PROPOSAL`: codes from 10 on, or a caller that reads `complete` and `result` in the file and never the code alone.

**G3 (LOW): the stand is not compared with the plan.** For carries the plan holds the distance to the stand, but the comparison "same model?" leaves this class out. With 60 mm put in everywhere (the value for "nothing seen") the word does not change.
A missing model or file is handled rightly: `NOT_MEASURED`, code 3.

## 2. The rule "measure and report every plan, fly it as it is"

**Sound, and the main reason is right.** A new cube for each plan with a small gap would favour short tours. I get the same chances: 19 % of short and 31 % of long solves have such a place. The order (rule first, all plans, no results in the check) is good.

**G4 (MEDIUM): 1 mm and 14.9 mm get the same word.** The arms miss their path by 1 to 2 mm and more. A plan with 1 mm is a likely contact, one with 14 mm is not. The page says nothing about it.
`PROPOSAL`: a third word, `NEAR`, below 5 mm, fixed now. In preparation it is treated like `TOUCHES` (look for the cause). In counted solves the plan is flown and the solve is named, as today. In all 28 plans so far only three carries of D10 were that near; one of them logged a contact, and that route is excluded.

**G5 (MEDIUM): a touching plan that is known before the list is registered.** The table says for counted solves "flown as it is". That is right with cameras, where the plan is known only afterwards. **For lists with compiled plans it is not:** there one would register a tour that is known to collide, because the compiler has an error. There the work should stop, as section 4 of the page already asks for G4.

**What if a plan touches or lies at 1 mm, in plain words:** never a new cube. Before registration: stop, find the cause, repair the compiler for **all** plans, keep the cubes. After the run: the simulation's contacts decide, the gap is only reported.

## 3. What carries over to G4's 30 scored plans

**Carries over:** measure all; never choose a seed by its gap; report the smallest gap; never say "all plans keep 15 mm". **Does not carry over:** "measured after the run". G4's plans exist before the freeze, so the rule can and must be fixed before they are made.
About one plan in ten will have a place below 15 mm (`INFERENCE`, 7.9 transits per plan), so expect about 3 of 30. The rule will be needed.

| Option | For | Against |
|---|---|---|
| **A. Fly all; stop the freeze at `TOUCHES` or below 5 mm** | no selection; no change of frozen code; a contact would be a true result | about 3 plans below the limit must be explained |
| B. Same cubes, another way for the arms, by a fixed rule for all plans | no selection; gaps really kept | changes the frozen compiler; the practice round then stands for other ways; time |
| C. Another seed | easy | **favours easy tours**; would need the rate given twice |
| D. Do not measure | nothing to do | against P-239 |

**Recommendation: A,** with this sentence fixed at the same time: *"If a plan touches or comes nearer than 5 mm, the cause is looked for. If it is an error of the compiler, the compiler is repaired and all 30 plans are compiled again for the same cubes. A seed is never replaced for this reason."* Without it, the decision would be made after seeing the plan.

Two things for G4's texts:
- The draft names "recorded clearances" as evidence that the planner makes only collision-checked actions (`PREREG_REV3_CANDIDATE.md`, line 457). That must say "as the compiler measures them", with the real values beside them.
- Whoever runs the check sees the scored plans before the freeze. Only gaps should be shown, no moves.

## 4. The list builder

| Question | Answer |
|---|---|
| Can it write too early? | **No** (read, and the preview run today). Named as missing: four unfinished code items, the camera route's parts, G4's sign-off, the user's row. The row must name exactly these seeds, with the user's own yes; the standing approval is refused |
| Can it show a scramble? | **Not by itself.** The preview shows none, the registration file holds none. Two limits: the finished list holds the scrambles in plain text, and **anybody can work them out from the seeds,** which stand in the draft. The separation of the solver must come from the guard, not from this program |
| Can it favour easy cubes? | **No.** Seeds, draws and lengths are fixed, there is no redraw |
| Do seeds collide? | **No.** 52000 to 52003, 52010, 52100 to 52102 and their draws (752000 ...) are held once each in the seed table, for G6 |

**L1 (LOW): the same user row allows several lists.** S1 can be written again under another `--exp`, with the same row (`FACT`, tried up to the moment before the scramble). The later announcement has a check for the same seeds, so I see no way to use it. Still, the builder should refuse it or say it.
**L2 (LOW): the 60 hours are no longer one cap.** The draft gives S1, its two repeats and the long solve **together** 60 hours. The builder makes four lists, and each gets 60. All together need about 50 hours on a slow machine, so nothing is wrong today; but the common limit is gone. Say so in the draft, or add the hours up.

## 5. Choice R

**The sum is right:** 58 operations x 61 s = 0.98 h, and 3 x (6.2 + 0.98) = **21.5 h**. S1 also needs 21.5 h, a long solve 14.0 h.

**L3 (LOW): "the third one would not be started" is not right at exactly this speed.** The runner does not add 6.2 h for the next solve but its own estimate of 5.4 h, without compiling: 14.4 + 5.4 = 19.7 h, just below 20. The third solve would start and end at 21.5 h. It would not start as soon as the first two need more than 7.3 h each.
So 20 hours are not surely too small, but there is no margin. **24 hours are right:** the first two solves may then need up to 9.3 h each. The page's reason should be corrected.

## Not checked

The other eight plans of round 3 (compared by the author); long plans; the behaviour with another robot model; the announcement and the runner beyond the lines named; no test file was run.

# Second look: after the repair (`6f4291f5..8f69310e`), 2026-12-24

Same reviewer, same limits, nothing repaired. `FACT` unless marked. No test file was run.

**In short: `gap_check.py` is READY as a measuring tool** for plans that a trusted list names. **READY WITH CHANGES as proof for counted plans:** the list itself must be tied down (G6), and nothing in the code stops a registration yet (G7).

## 1. Damaged plans

My three old ones now come out as `NOT_MEASURED` (refused by questions 1 and 2, read in the stored run; the case of 6 operations and the moved grasp point are among the author's 40).
**17 new ones of mine,** which the author does not have, with a list that vouches for the changed file:

| Result | Copies |
|---|---|
| **refused before measuring: 11** | elbow turned with the hand at the same place (4 ways), two joints exchanged, arm A's nominal direction turned by 1 degree, the turned-over grasp named, a way moved aside, the end of a way with one joint a whole turn further, carry backwards, carry with every point twice |
| **refused by the measuring: 2** | one joint of one point a whole turn further (53 mm difference to the stored value); stored gaps taken away (a missing value) |
| **harmless: 2** | a number written as text, "true" instead of 1: the same values |
| **OK: 2** | **a half turn made a quarter turn everywhere in the file; the last three operations left out, with steps, cost and turns set right** |

*How far tried:* the missing stored gaps stopped my own script with an error; that the program turns this into `NOT_MEASURED` I read in its code. The two harmless copies passed questions 1 and 2; I did not measure them.

The last two are whole plans for another cube. No look at the plan alone can find that; the author names this limit. If the list holds the turns, as a run's manifest does, both are found (tried: "made for another cube").

## 2. Where does the SHA-256 come from? (G6, MEDIUM)

**From a file that the caller names. Yes, plan and checksum can be changed together without being noticed.** Tried: the plan with the quarter turn and a new line of `sha256sum`: **OK, exit 0.**

- **A run's manifest or a trial list with turns** is good: the turns must fit too, and the list has its own hash in the registry or the commit. But the program does not check that; it takes any file of that form.
- **A plain `sha256sum` list has no turns and no origin.** That is the form proposed for **G4's 30 scored plans.** It is only worth something if it is made in the same step as the plans and committed at once.
- **The output names the list by its path only,** not by its hash. Afterwards nobody can say which version was used.

`PROPOSAL`: write the list's own SHA-256 into the output; for counted plans accept only a list that is committed, or whose hash stands in the registry; for G4 a list with file, SHA-256 **and turns**. This is protection against a mistake (a plan compiled again, the wrong folder), which is likelier than intent.

## 3. Exit codes, NEAR, registration

- **Codes: closed.** 0, 11 to 16. An output folder that is missing: refused, 15, before anything is measured. A crash has its own code (read).
- **NEAR below 5 mm: closed.** It also holds on paths for which the compiler has no limit. The order touches, not measured, near, below is right.
- **G7 (LOW now, needed before a registered list): "stops the registration" stands only in the text.** No program that builds, registers or announces a list reads the result of the gap check. For the camera route that is right. For lists with compiled plans the builder should ask for the result file, or a person must be named in the plan who does.

## 4. PR3's plans

528163 `BELOW` and 528166 `OK`, measured again with the run's manifest as the list: all 106 and 112 rows equal those of the first version, and the places below a limit those of `228aa114`. 28 seconds each, 601 MB.

## 5. "One user row, one list"

**Closed.** Tried with nine rows: another name, no name, two names in one row, and a name that only begins the same are all refused; the right ones pass.
**L4 (LOW):** the pose log is not part of the words. A row for "list S1P2_again" allows this list with the log or without it. Whoever writes the row should give the list without the log its own name, as the draft's example does.
