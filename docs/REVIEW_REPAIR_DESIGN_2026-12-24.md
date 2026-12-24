# Review of the repair draft for way II (D62 `DESIGN_DRAFT.md`, `dfad6d51`)

2026-12-24. DEVELOPMENT; UNSCORED. Independent reader, on paper. Nothing was run in the simulator, no answer of the user recorded, no file of the author changed. Lines: `main` at `49cac47f`; D57 on `g4-optionA-dev`. Labels: `FACT` (read or recomputed), `INFERENCE`, `PROPOSAL`.
All chances below concern **only the twist** (20 clean scored tours, one-layer), as "Rayleigh / Weibull". They rest on 105 turns and on simple assumptions: good for comparing, not for the second digit.

## Verdict: a good base, NOT READY to be put to the user as a plan

It is honest about its weak points and its places in the code are nearly all right. But its rule for "go on" would throw away the repair it expects, its order makes the first answer expensive, and three technical points are missing.

| | Severity | Finding |
|---|---|---|
| R1 | **HIGH** | **The go-on rule rejects P even if P works exactly as the draft expects.** The draft's fitted rule gives a mean square of about 0.66 to 0.73 for half turns; the rule wants 0.55 or less. Chance to pass: about 5 to 15 %. More tours make it worse, not better |
| R2 | **HIGH** | **P cannot straighten everything.** From its side, arm B reaches two of three axes. On side +x the crookedness across A's pads stays. The largest turn of round 3 (R2, side +x) twisted mostly about that axis |
| R3 | **MEDIUM** | **P first, on the present base, is the better order.** It answers the question for roughly half the machine time and leaves round 3 valid if P fails |
| R4 | **MEDIUM** | **The copy of `TwoArm.move` can switch off a fault test without a word.** `move` reads `OPEN_MIDTURN` from its own file, and `seq_tour.py` (869, 874) sets it there. A copy in a new file reads its own value: fault TF4 would no longer happen. The planned text comparison would not notice |
| R5 | **MEDIUM** | **The pressing shifts the cube** by about 0.5 to 1 mm in arm A's grip before every turn, and the controller's estimate is not updated (D57 review, m6). The draft does not name it |
| R6 | **MEDIUM** | G2's files stay untouched, but **G4 would no longer run the turn that G2 tested.** That must be said wherever G2 is named as support |
| R7 | LOW | The new time for the way back has no margin: its planned peak is exactly 3.14 rad/s |
| R8 | LOW | Small errors: section 7 |

## 1. The smallest set and its order

**The set is right as an end state:** joint ranges (J) and joint speed (S) were approved and not carried out; P is the only listed repair with an expected effect; the drop check stays and the second form is only logged.

**The order should change** (R3). `INFERENCE`:

| | J + S first (draft) | P first on the present base |
|---|---|---|
| Runs without P for comparison | 6 + 6 new tours, about 31 h with plans | **already there:** PR2 has 5 and PR3 10 one-layer tours with plans, seeds and records (29 half turns) |
| Until the first answer on P | about 50 to 60 h | about 35 to 45 h (identity 1.5, settings 18 to 28, six tours 16) |
| Until 12 tours with P | 83 to 93 h | about 50 to 60 h |
| If P fails | about 30 h of J + S were for nothing, unless way II goes on without P | the present robot was never changed; round 3 stays valid |
| If P works | done, except the round | J + S still to come: plans, identity checks and a few tours on the new base, about 20 to 30 h |
| Against it | - | the settings were found on the old start posture; round 3's seeds become development seeds |

- P and J + S hardly touch each other: J changes postures, S only the way back, during which the cube turns by at most 0.06 degrees. P's settings (holding force, push) belong to the contact.
- D57's program accepts only its own seeds. Using PR2's and PR3's tours needs a change there and a sentence in the decision row.

## 2. Files and lines, G2, and "is this hiding a change?"

`FACT`: checked and right: `layout.py` 52-57; its callers in `two_arm.py`, `reach.py`, `handoff.py`, `seq_tour.py` 317; the way back 813-821; `run.py` 164 and 719-720; `post_pilot_check.py` 53; `tt_move` 867-875; the builder's lines. The clipped model and its calibration already lie in `third_party_cad`; the calibration equals the present one. D57's
branch differs from `main` in `seq_tour.py` by exactly the 20 guarded lines.

**Do G2's files and G2's verdict stay untouched?** Yes. G2's verdict rests on its records and on the hashes of its files; neither changes. But:
- **R6:** G4's text calls its turn "G2's move". With S it is another function, with J another model. G2's result then supports G4 only by similarity. Say so, or run G2's turn trials again on the new version (3.2 h by the page).
- **Is it hiding?** A replacement at run time **can look like it:** the list of frozen files would show `two_arm.py` and `layout.py` as unchanged while the program uses something else. It is not hiding if (1) the new files stand in G4's frozen list and controller list, (2) every record names the version of move and model that really ran, (3) the G4 text says it
  in its first section.
- `PROPOSAL`: **no silent replacement for S.** `move` is called for a turn in only one place (`tt_move`). An openly named G4 function there is just as short and leaves no doubt.
- **R4:** the copy must read its switches from `two_arm`. The test must show that TF4 still opens the hand in mid-turn. Test: the TF4 smoke tour of D-3 on the new version **before** any long run.
- For J: `seq_tour_dev.py` reads the calibration before `seq_tour.run` starts, so "first lines of `run`" comes too late for it. Harmless today (equal calibration), but the replacement should come before that.

## 3. Repair P

**Does the program do what the draft says?** Yes: six phases, forces by position targets, the turn after it unchanged. By reading: no cube position is used. In the records arm A's pads always lie so that B can grip across them (105 of 105); the program never has to skip a turn.

**What it reaches (R2).** B grips from +x and pushes once along its own pads' direction. It can straighten the cube about A's pad normal and about B's own direction.

| Turn's side | Straightened | Not straightened |
|---|---|---|
| +x (48 of 105 turns) | pad normal, A's approach axis | **the axis across A's pads.** It matters for the tilt |
| +y, -y (57 turns) | pad normal, the axis across | A's approach axis. It hardly matters for the tilt |

Estimated effect with a perfect press (fitted rule, 105 turns): mean square of half turns 0.94 today, **0.73** with what P reaches, 0.66 if all axes were straight. So P reaches **about three quarters** of what a perfectly straight cube would give. The risk would be about 12 / 16 % instead of 38 / 58 %.
D57's check A4-1 asks for at most 0.5 degrees about pad normal **and** approach axis on every turn. On the sides ±y P cannot influence the approach axis: this check would fail for a reason that does not matter.

**Which rules must judge the pressing?** `FACT`: the scorer already judges **every** phase for support, forbidden contacts and depth between the cube's pieces (`criteria.py`, `_phase_failures`, called with all phases). The draft calls these new; they are not. Really new and needed:
1. the twist of the pressing itself, at most 2.0 degrees (as the draft says);
2. **the shift of the cube in A's grip** (R5), with a limit named beforehand. The handoff rule (1 mm, 2 degrees) does not look at the pressing;
3. the largest depth of A's and B's pads and the smallest holding force.

**Can it hide twist?** Yes, in one way: the turn's value starts **after** the pressing, so whatever the pressing does is outside today's rule. With rule 1 and the reported sum this is open and fair. It is not the same as splitting a half turn: the pressing makes the next twist really smaller, it does not divide it.

**P-211.** It speaks of receives with 14 mm depth; P is no receive, so the claim stays true. But disclosure alone is not enough: P-211 (a) also says "The controller code ... unchanged". `PROPOSAL`: a new row that names P-211, and an addition to the scope phrase: "with a two-layer pressing grip before each turn". Also to be named: P-168 D-8 (an alignment step only
if the pilot shows more than about 1 degree). Its condition is met; the draft does not mention it.

## 4. The go-on numbers

Share = part of the mean square that goes away. Whole tours drawn from today's 18 (20,000 tries) and, second number, drawn from a Rayleigh curve. Rule of step 5: no turn above 1.5 **and** mean square at most 0.55, 12 tours.

| Share that P really removes | Go on after step 4 | **Passes step 5** | Risk left in the scored run | If the rule is not met, the draft throws away |
|---|---|---|---|---|
| 0 | 26 / 31 % | **0.4 / 0.3 %** | 38 / 58 % | rightly |
| 0.2 | 61 / 61 % | **4 / 5 %** | 15 / 32 % | a repair that halves the risk |
| 0.3 | 85 / 78 % | **12 / 15 %** | 7 / 20 % | a repair that cuts it to a third or less |
| 0.5 | 100 / 98 % | **87 / 70 %** | 1 / 4 % | seldom |
| 0.7 | 100 / 100 % | **100 / 99 %** | 0 / 0 % | - |

- The draft's 26, 0.4 and 10 % are reproduced. It says the loss of a small help is "intended", because about 11 % risk remains. **That compares with zero. The alternative is way I with about 38 to 58 %.**
- **Are 12 tours enough?** For a share of 0.5 or more: yes. For 0.2 to 0.3: no, and more tours do not help with this rule: at 0.3 the chance falls from 15 % (12 tours) to 5 % (24), because "no turn above 1.5" gets harder with every turn.
- `PROPOSAL`: decide on the **difference between the same turns with and without P**, with its range, not on two fixed limits. Twelve pairs see a share of 0.3 in about 64 % and 0.5 in 93 % of cases (`INFERENCE`, crude). Keep hard stops: a turn above 2.0, a drop, a new contact. Keep "1.5" as a reported figure.
- Hours: 83 to 93 fits its own bases. It leaves about 30 of 120 h, not enough for the "at most two attempts" of the page.

## 5. Missing before a first run

1. The result of the straight-cube test, with the reading that is now being corrected.
2. A check of B's room for P's grip on the sides ±y. That is **more than half** of all turns and was never calculated. No tour is needed, only the compiler's kind of check.
3. A rule and limit for the shift of the cube (R5), and whether the estimate is corrected afterwards.
4. The TF4 test for the copied turn (R4) and a margin for S (R7), for example 1.7 s instead of 1.57.
5. A new go-on rule (section 4), written before the first run.
6. The limits the draft itself calls open (5.4, J).
7. The rule for choosing one of the six settings exists in D57 (`DECISION_TABLE.md` section 4), but uses A4-1; it must be changed for ±y.
8. A review of the finished design page by somebody else. This page reviews a draft.

**For the user to decide** (the draft's three questions are good; two are missing):
1. If P fails: back to way I, or end G4 here for now?
2. The two-layer grip for pressing, with the words in the claim.
3. Drop check: old rule until P has been seen, or the second form now?
4. **New: how much help is enough to go on?** For example: "the risk is at least halved". That is a question of value, not of statistics.
5. **New: P first on the present robot, or the full new base first?** The first is cheaper if P fails, the second if P works.

## 6. From the test's result to the choice

The test measures the share for a cube that is straight about **all** axes. P reaches about three quarters of it. This raises the borders of my closing check of the test (0.15 to 0.25 there) to about **0.2 to 0.35** of the measured share. "Way II" = the round's ten tours and the scored run both stay under 2.0. Without the drop check and without
other failures.

| Measured share | What P would remove at best | Way I: scored run stays under 2.0 | Way II: round and scored run stay under 2.0 | Meaning |
|---|---|---|---|---|
| 0 to 0.10 | 0 to 0.08 | 62 / 42 % | about 49 to 60 / 27 to 37 % | **P has no reason.** Way II is worse than way I, because the extra round is one more place to fail |
| 0.10 to 0.20 | 0.08 to 0.15 | the same | about 60 to 71 / 37 to 48 % | about equal. Way II costs weeks for little |
| 0.20 to 0.35 | 0.15 to 0.26 | the same | about 71 to 85 / 48 to 65 % | **a reason to try P,** but not with the present go-on rule |
| 0.35 to 0.70 | 0.26 to 0.52 | the same | about 85 to 99 / 65 to 94 % | clear reason for P and for way II |
| above 0.70 | above 0.52 | the same | 99 / 94 % or more | the crooked cube is the main cause |

- If the range of the result covers several rows, the lowest and the highest row both hold: the test then did not decide.
- No row says that P works. It says what would be won **if** it straightens the cube well, does no harm and passes development.
- Way I does not change with any result. Weeks, a fourth round and four new parts in the program are not in the table; they speak against way II in every row.

## 7. Small errors in the draft

- "Four numbers have to be chosen": there are five, the safety factor is missing (`opta_hooks.REQUIRED`).
- "38 % would become about 11 %, at best 2 %" assumes that P straightens all axes. See R2.
- The quoted "1.06 to 1.55 degrees remain" (1.5, a) comes from five turns picked for being large, four of them two-layer; it was withdrawn in D61, section 9.

## Not checked

No simulation. Whether B collides with A's palm on ±y; whether the replacement of `robot_path` reaches the compiler's child processes; the real size of the shift; times beside the other project; joint coupling of J with P. The estimate of what P reaches rests on a fitted rule that explains less than half of the twist and was fitted and applied to the same turns.
My calculation is not committed.
