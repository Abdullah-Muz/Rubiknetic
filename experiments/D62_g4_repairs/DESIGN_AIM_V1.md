# Aiming instead of pressing: the smallest experiment (design, version 1)

**Replaced by `DESIGN_AIM_V2.md` (2026-12-24, after the review `e043fcd7`).** Its rule for "less twist" compared sizes only and could be met without any effect of the angle; the risk and the price of a success were missing. The text below is unchanged.

**2026-12-24. On paper only; UNSCORED; not reviewed. The user is being asked; no answer exists, and P-234 covers pressing only.** Unmarked statements are `PROPOSAL`.
Base: `docs/G4_SOURCE_OF_THE_CROOKED_CUBE_2026-12-24.md` (`a4d190a4`, "source page"). Its numbers were made again with its scripts and agree. Numbers here: `aim_numbers.py`, `results/aim_numbers_2026-12-24.json`. No program for a run is written.

## 1. In short

1. **The idea:** a half turn twists the cube towards a fixed place per side, about 0.7 degrees beside straight. So arm A receives the cube with its hand turned by a small calculated angle, at most 1.0 degree. The next half turn should then twist less.
2. **It fits into 15 hours:** 9.2 usual, 13.6 on a slow machine. The first question is answered after about 3 hours (4.2 slow).
3. **My forecast:** the hand carries the cube along: 80 %. The words "helps enough" at the end: **about 55 %**. Expected gain about 0.35 of the half turns' mean square.
4. **The strongest reason against:** three of the 13 half turns make up 62 % of the mean square. Without them the paper gain is 0.19, below the 0.25 that is asked for. And the idea was found in the same data on which it is tried.
5. **What it cannot show:** that aiming helps in new tours. It can refute the idea; it cannot prove it.

## 2. The experiment

Two questions, in this order. Each branch answers both.

**(i) Does the cube follow the hand, and does the rest bear it?**
**(ii) Does the half turn then twist less?**

- **Where the branch starts:** in the last receive by arm A before the half turn, after A's transit (`T1`) and before A moves in (`R1`). At this moment A's hand is empty and B holds the cube. With and without aiming start from the same state of the same tour.
- **The only change:** the target of A's hand in `R1` (`seq_tour.py` 728-730, where the planned grasp is read) is turned by the angle about the point where the controller believes the cube's centre to be. The hand's base moves by at most 3 mm. Everything after it runs as before.
- **Why this becomes an aim:** before the turn the program brings A's hand back to its planned direction anyway (`recentre`, line 811). The cube, held in the hand, turns back with it and then lies beside straight by the angle.
- **Where the branch ends:** after the next handoff, when A has let go and B holds the cube; at the end of the tour after the turn. Then the release check has run once with an aimed cube.
- **What is compared for (i),** branch against record: how much the cube is turned in A's hand after B has left and before the turn; A's and B's grip width; the smallest pad force; contacts; the release check and its decision; how far the cube moves at both handoffs.
- **One branch costs** 28 to 70 simulated seconds, that is 7 to 17 minutes (up to 26 slow), plus one replay of the tour up to its last branch.

**What speaks for (i):** a pair of handoffs keeps 0.89 and 0.84 of the crookedness about the room's y and z axes, because closing pads hardly straighten a cube (G3 saw the same). **What speaks against it:** about the x axis only 0.46 is kept. And arm B is soft in its turning directions: when A closes with a turned hand, B may yield instead of the cube slipping into place. The turns on -y need the x axis most.

## 3. The rule for the angle

The angle is **worked out before the run from the plan alone** and stands in a table; nothing is measured for it during the run.

1. The program counts along the plan how crooked the cube is expected to be: the kept part per pair of handoffs (3 numbers), what each kind of pair adds (4 kinds), what turns and carries add.
2. The wanted crookedness is the one at which the expected twist is zero: the fixed push per side (3 sides) divided by the slope 1.18.
3. The hand is turned by the difference, across A's approach only. **Largest angle: 1.0 degree.** Two of the 13 are cut (from 1.25 and 1.42).

| | |
|---|---|
| It may use | the plan (sequence, grasps, sides) and the fixed numbers |
| It must never read | the cube's place or direction, contact lists, the oracle, the twist of earlier turns, anything of the record that is replayed |
| Left out on purpose | the arms' joint sensors. With them the paper gain is 0.45 instead of 0.40 on PR3. Without them the whole angle can be checked before the run |

**Where the fixed numbers come from: the true cube pose, which only the simulation knows,** read out of the records of D10 and PR2. This is knowledge of this simulation, not of a real robot.
**A real robot** would have to measure its own: hold a marked cube, do every kind of handoff and turn some dozens of times, and measure the cube with cameras, again after every change of pads or arms. The numbers must be right to about 0.2 to 0.3 degrees. Whether our cameras can do that is not shown (R1 did not pass).

**Does it fit the rules?**
- `CLAUDE.md` forbids free state edits, snapping, "layer-level or target-aware alignment forces" and "high-level solver state injection". P-16 bans "any force that knows the target".
- **For it:** nothing acts on the cube but the pads, through the same contact law. What changes is where the hand goes, by at most 1 degree. The planned grasp already depends on the coming turn. No value of the running simulation enters.
- **Against it:** the hand is turned **in order to** bring the cube into a wanted position, and the angle depends on the coming turn. That is alignment with a target, done by a hand and not by a force. And the numbers carry the true cube pose of earlier runs into the controller, though as constants.
- **My view:** the letter of the rules allows it, like any calibrated feed-forward. The spirit is touched. So it needs the user's explicit word, and every text must say "fixed numbers taken from the simulation's true cube pose".

## 4. Out of sample, and what that is worth

- **Numbers from D10 and PR2 only; tried on half turns of PR3.** They are frozen before the first run.
- **All data have been seen.** The form of the rule was chosen after looking at PR3 too, as the last of about fifteen attempts. I also know the paper result of every turn below. So PR3 is **not** a fresh test of the numbers. What is new in a run is only the mechanics: does the cube follow, does the twist answer, do the handoffs bear it?
- **Which half turns:** by cost only. All 20 of PR3 but: s28168 t0 (no receive before it) and the six that cost most replay time per half turn (s28163 t16, s28165 t20, s28166 t10 and t16, s28167 t14, s28172 t14). 13 remain: 7 at +x, 4 at +y, 2 at -y.
- **Order:** trial s28171 t2 (cheapest). Step 1: s28164 t2, t6 and s28163 t4, t8, two cheap tours with two half turns each that together have all three sides (the start of s28169 is as cheap, but that tour is replayed whole in step 2). Step 2: s28167 t2, s28166 t4, s28171 t2, t10, t14, s28169 t2, t6, t16, t18.
- **Paper forecast per turn** is in the results file: 0.49 (0.06 to 0.62) for the 13, 0.44 for all 19 that have a receive before them. Four of the 13 should get **worse**. If exactly this comes out, the mechanics are confirmed, not the rule.

## 5. Words and rules

G = the part of the 13 half turns' mean square twist that goes away. The range (whole tours drawn) is reported.

| After | Word | Rule |
|---|---|---|
| trial | complete, or repair | as in `DESIGN_V4.md`: only "complete: yes or no" |
| step 1 | **THE HAND DOES NOT CARRY THE CUBE: end** | the cube turned with the hand by less than half of the commanded angle (all four branches together, weighted by the angle), or against it in two of four |
| step 1 | go on | otherwise, and no hard stop. The twist of step 1 is not looked at yet |
| step 2 | **LESS TWIST IN SEEN TOURS** | G at least 0.25, and above 0 whichever tour is left out |
| step 2 | **DOES NOT HELP** | G at or below 0.10 |
| step 2 | **NOT DECIDED** | everything between |
| any time | **STOP** | a hard stop |

**Always with the third word:** "Same tours, seen before; numbers from the simulation's true cube pose. New tours have not been tried, and drops are not settled."
**Reported beside it:** G without the three turns with the largest recorded twist, the number of turns that got smaller, measured against forecast per turn.

**Hard stops,** as in version 4: unsupported or dropped cube, a foreign contact, pieces pressed more than 0.5 mm into each other, a turn above 2.0 degrees, any other G4 limit of a turn or handoff that the same place of the record met, the simulation coming apart.
Added: a receive check or release check that decides otherwise than in the record. G4's limits do not change; a handoff may still move the cube by at most 1 mm and 2 degrees.
Crash rule, saving, reading back, who looks when: as in version 4. **No second set of numbers, angles or turns.**

**What the rule would say** (made-up runs, per cent):

| Case | Less twist | Not decided | Does not help | Hand does not carry | Stop |
|---|---|---|---|---|---|
| as on paper, what I do not know drawn at random | 85 | 10 | 1 | 3 | 1 |
| the twist answers half as strongly | 57 | 41 | 2 | 0 | 0 |
| the cube follows, the twist does not answer | 0 | 3 | 70 | 0 | 26 |

The rule finds a dead idea reliably. It is generous to a half-working one.

## 6. Hours

| Step | Usual (15 s per simulated second) | Slow (22 s) |
|---|---|---|
| trial, one branch | 0.4 | 0.5 |
| step 1, two tours, four branches | 2.5 | 3.7 |
| step 2, four tours, nine branches | 6.3 | 9.3 |
| **together** | **9.2** | **13.6** |

It fits. On a slow machine there is room for one repeated tour of up to 1.4 hours, not for the two long ones (3.3 and 4.4 hours). If time runs out, the last tour (s28169) falls away and the word is "NOT DECIDED". That tour holds two of the three largest turns.

## 7. If it works

G4's controller would no longer be the one of PR2 and PR3, and its claim would have to say that arm A aims with fixed numbers taken from the simulation (P-211 (a) must be amended). The turn itself is G2's, but it starts from a cube that lies crooked on purpose, so G2 supports it even less directly than today. Round 3 would no longer be the base: a new round on fresh tours would be needed, which P-209 does not allow without a new decision, and only that round would test the numbers.

## 8. My forecast before any run

- **The hand carries the cube along: 80 %.** I expect 0.7 of the commanded angle, more about the pad normal than across the pads.
- **The next handoff bears it: 85 %.** B's grip widths lie at 55.0 to 55.5 mm in these tours, the limit is 56.18; a cube 1 degree more crooked can widen the grip by 0.2 to 0.4 mm.
- **"Less twist in seen tours": about 55 %,** G about 0.35. The table above says 85 %, but it takes the paper's rule for right; I do not trust that so far.
- **That a new round would confirm at least 0.25: about 35 %.**

**Strongest reason against:** the gain hangs on three turns (s28169 t18, s28164 t6, s28169 t2), and why the push is fixed per side is not known. A rule without a known cause, found last in seen data, often does not hold in new data.
**Strongest reason for:** P-233 changed only the cube's direction, with nothing else touched. In all five turns the cube set half as crooked the other way twisted less than the straight one (0.19, 0.67, 0.64, 1.06 and 0.49 degrees against 0.63, 0.72, 0.99, 1.13 and 0.55). That is a cause, not a pattern; but set by hand, not by a grip.

## 9. Programs

| | |
|---|---|
| Usable as they are | saving and reading back (`press_files.py`: writing, `plain`), the comparison with the record bit for bit, forks, module and input checks (`press_replay.py`), the launcher with hours, approval row and order of steps (`press_launch.py`, with another cap, page name and plan), `gone` and most hard stops |
| To be changed | the branch point: today it lies before a turn, here before arm A's receive; the end of a branch (after the next handoff); the list of phases that a complete file must have; the reader |
| Missing | the angle table as a file, made from the plan before the run; the inserted lines in a new copy of the tour program (one at the target of `R1`, one for the branch, one for the end); the rule of section 5; tests, among them: angle zero must repeat the record bit for bit, and the table must not change when the records of PR3 are taken away |

## 10. Not checked

- Nothing was simulated. Whether A's hand reaches the turned target, and the gaps with it, was not calculated; the smallest gap at A's receive is 23 mm with this grip, the hand moves by 3 mm.
- Quarter turns: on paper the aim brings them 0.04 on PR3. They are not aimed here.
- Two-layer grips.
- Aiming before every half turn of a tour, so that one aim follows another.
- Whether the crookedness could be avoided at its source instead (source page, section 4: arm B's direction set anew after closing). That would need no numbers from the true cube pose, but by the same paper it does not help the half turns.
