# Review of the design page for pressing the cube straight (D62 `DESIGN_V3.md`, `081aa441`)

2026-12-24. DEVELOPMENT; UNSCORED. A reader who did not write the page. Read: page, rule, numbers, room check, tests, D57's kit, P-233, P-234, the review of the first draft. No simulation; light own calculations on the records (read only, not committed). Nothing repaired. Labels: `FACT` (read or recomputed), `INFERENCE`, `PROPOSAL`.

## Verdict: READY WITH CHANGES

The question, the branching, the rule and the hours are sound; I get the same numbers. **But the six settings probably cannot do what is asked of them (W1).** The work could then end after about 6 hours with "pressing does not work", although only the settings were wrong. That, a real trial at the start (W2) and the use of the whole tours (W3) must be settled before the programs are written.

| | Severity | Finding | When |
|---|---|---|---|
| W1 | **HIGH** | The push is too weak for the holding forces: at 16 N by about three times, at 8 N by about 1.7 | before the programs |
| W2 | **HIGH** | No real end-to-end trial; the first real saving with a pressing **and** a turn comes after 7 to 10 hours | before the programs |
| W3 | MEDIUM | The four whole tours can only stop the work; if they show no gain, no word changes | before the programs |
| W4 | MEDIUM | On side +x the push misses the cube in 7 or 8 of 45 turns, one of them a place for the settings | before the programs |
| W5 | MEDIUM | `opta_hooks.py` cannot be copied alone; it needs a D52 file that is not on this branch | before the programs |
| W6 | **HIGH for the user** | "HELPS ENOUGH" says nothing about drops; the word itself does not say so | before the row |
| W7 | MEDIUM | The row leaves out four things (section 8) | before the row |
| W8 | MEDIUM | The four turns of P-233 carry 38 % of G | before the first run |
| W9 | LOW | Small points (section 9) | before the first run |

## 1. Branching

**Yes, it answers the question.** With and without P start from the same state, so nothing but the pressing differs. The state is right if the copy is made after the re-centring and before the first motion of the pressing; that is where D57's call stands. Put the exact place on the page, with a check: the copy's first state equals the recorded pose at the end of `Z_t...`.

**What it misses:** the effect of an earlier pressing on the next turn; the cube's place at the next handoff; arm B leaving after the turn (the branch ends with `TURN`). The four whole tours show all three, 24 turns and about 60 handoffs. For a first look that is enough. For handoffs it leaves a fault rate up to about 5 % open.

**W3 (MEDIUM).** The whole tours hold 12 half turns with P before every turn, the way the repair would really be used. Today they can only give a hard stop. If their twist is **not** smaller than in the records, the word stays "HELPS ENOUGH".
`PROPOSAL`: compute G for the four tours as well; if it is at or below 0, the word is "NOT DECIDED".

## 2. The rule

- **Words:** no gap and no overlap (`FACT`, code read). Quarter turns worse than 1.25 with a good G give NOT DECIDED.
- **g = 0.25** stood in the author's code at 06:06, before the straight-cube test ran (12:00). Not fitted to it.
- **Order and choice of the 27 half turns:** I get the same order, 27 half and 28 quarter turns, by half turns per hour. No twist enters.
- **Six-tour look:** the 95 % range from six tours is somewhat too narrow. With my code a P that removes 0.25 is given up in 8 to 15 % of cases, in all. Acceptable.

| Case (own code, 700 developments) | Helps enough: mine / page | Give up: mine / page |
|---|---|---|
| removes 0.1 | 2 / 2 | 68 / 66 |
| removes 0.25 | 45 / 50 | 15 / 10 |
| removes 0.4 | 83 / 85 | 2 / 1 |
| removes 0.5 | 93 / 93 | 0 / 1 |
| only shuffles | 5 / 4 | 39 / 37 |

**W8 (MEDIUM).** The four known turns are 15 % of the half turns but **38 % of the mean square.** If P reaches there what the page expects (0.48), they alone bring G to about 0.18. The page says openly that they are among the 27; it does not say how heavy they are.
`PROPOSAL`: give that number, and ask for "HELPS ENOUGH" that G without the four is above 0 too.

## 3. What "HELPS ENOUGH" allows one to conclude (W6)

**Only this: in development the half turns twist less, and nothing went wrong in 79 pressings.** It does not say that a scored run would pass.

If none of 79 drops, a rate of 3.7 % stays possible. At that rate at least one drop in the 120 pressings of a scored run is nearly certain (99 %). The page says "up to about 4 %" in sections 1 and 10, but the word that the user will hear does not carry it.
`PROPOSAL`: call it **"LESS TWIST, DROPS NOT SETTLED"**, always followed by: "No drop in N pressings. One in 27 could still drop the cube; a scored run needs about 120."

**A cheap addition helps, but does not solve it.** One pressing without a turn costs 0.06 to 0.08 hours.

| Pressings without a drop | Extra hours | Rate still possible | At that rate: a drop in 120 |
|---|---|---|---|
| 79 (page) | 0 | 3.7 % | 99 % |
| 139 | 3.5 to 4.7 | 2.1 % | 92 % |
| 199 | 7 to 9.3 | 1.5 % | 84 % |
| 379 | 17.5 to 23 | 0.8 % | 61 % |

A pressing repeated from the same state gives the same result, so only **different** states count; the replays have about 30 unused ones. `PROPOSAL`: instead of counting, record **how near** each pressing came to a slip: the smallest force on A's pads during the push and the largest movement of the cube. That costs nothing and says more than a count.

## 4. Settings

**W1 (HIGH): the push is probably too weak.**
- Arm B is a spring of 4 N per mm (K_P = 4000 N/m, `FACT`). A push of 0.5 or 1.0 mm beyond contact therefore gives at most **2 or 4 N**.
- To turn the cube in A's pads about their normal, friction must be overcome. P-167 measured about 0.28 Nm per pad at about 18 N (`FACT`). Scaled to two pads (`INFERENCE`):

| Holding force | Resistance | Most the push can give (4 N, lever up to about 36 mm) |
|---|---|---|
| 4 N | about 0.12 Nm | 0.14 Nm: just possible |
| 8 N | about 0.25 Nm | 0.14 Nm: no |
| 16 N | about 0.50 Nm | 0.14 Nm: no |

- G3's pressing, which worked, pushed 6 mm with 2 mm of play, so about 4 mm beyond contact, and the cube stood on its stand.
- So four of six cells are probably useless, and the best cell sits at the edge of the grid. If it fails too, the word is "STOP: no setting presses the cube straight", and the row forbids a second attempt.
- `PROPOSAL`: before the programs, one page of forces for each cell, then a grid along the line where the push can win and the cube does not slide away (for example 4, 6 and 8 N with 1, 2 and 3 mm). The room check already covers 3 mm; D57's own limit is 2 mm. And a rule for "best cell at the edge of the grid". `STRAIGHTENS` stays.

**Is 16 N "with 3 for safety"?** No. Weight needs 0.6 N per pad, with factor 3 it is 1.84 N. The cells have factors of about 6, 13 and 26 against the weight. Against weight **and** push, 4 N with a push of 4 N has only about 1.3. That is the number to show. "The larger force wins" is right in its aim, but between cells that straighten equally well it will hardly ever have a choice.

**W4 (MEDIUM): on side +x the push is aimed at the estimated cube, not at the real one.** Arm B pushes upwards there. In the records the cube sits up to 2.2 mm higher than the controller believes. A push of 0.5 mm then misses it in 8 of 45 turns, one of 1.0 mm in 7 (`INFERENCE` from logged errors). All are quarter turns, so G hardly suffers.
But **s28158 t12, one of the seven places for the settings, is one of them** (1.76 mm). There every cell would leave the cube as crooked as before. `PROPOSAL`: B's own force or tracking error tells whether it touched (no cube state needed); record it as "no contact" and say beforehand how it counts.

**Does the choice spoil the comparison?** No. s28158 and s28165 are not used later. Four tours meet the same condition (s28168 and s28172 too); say why these two. They were the slowest of all (20.9 and 20.3 seconds per simulated second), so step 1 needs about 7 hours, not 5.4.

## 5. Hours

Right: I get 25.6 hours for the twist and the same whole tours; 41 and 55 in all.
- **One repeated tour** costs up to 3.2 hours (4.2 on a slow machine): 45 or 59. Fits.
- **Two repeats on a slow machine** do not fit; the last whole tour then falls away. The page says how that is reported.
- Reckoning at 20 seconds is a little low, one tour had 20.9. `PROPOSAL`: 22.

## 6. Clean?

- **No cube state read:** right for D57's hook (gripper poses, own angles, plan). The test with data that raise an error is good; the static test of `seq_tour.py` should also run on the copy.
- **No frozen path:** right, all files are new.
- **W5 (MEDIUM):** `opta_hooks.py` imports `a2_match.py` from `D52_receive_squaring`, which is not on this branch. Copied unchanged, it fails at once. Its settings come from D57's `seq_tour_dev.py`, which refuses the rounds' seeds. The page must name both. Only the pressing's insertions are needed, not all nine.
- **Hard stops measurable?** Yes for support, foreign contacts, depth between the pieces (each phase logs them), twist, shift and turn limits. Shift and twist of the pressing are seen **only at the ends of phases**, not during the push. Say so.
- A whole tour can also stop because of the known false drop alarm (P-227), which has nothing to do with P. By the rule that ends the work. That is strict and allowed; the report must name it.

## 7. Could this morning's mistake happen again? Yes (W2, HIGH)

Section 8 wants "a complete result of a real turn", saved by a real branch, **without a simulation step**. That cannot exist for the pressing: its logs come into being only when it runs. So the rehearsal must use made-up ones again, which is what failed.
As planned, settings are pressed without a turn. The first real result with pressing and turn is saved in step 2, after 7 to 10 hours; the program that reads the branches sees its first real file after step 3, at 17 to 22 hours.

`PROPOSAL`, step 0b, about half an hour to 45 minutes, counted in the 60 hours: s28158 up to t4 (107 simulated seconds), one branch that presses **and** turns, saved, read back and taken through **every** later program (faults, choice, G, report). Only "complete: yes or no" is shown. If anything fails, repair in the open and repeat. Nothing longer starts before it is complete.
Also: each branch saves at once and is read back before the next begins; "complete" means read by the program that will judge it.

Crash rule, who looks, and renaming of old files: good.

## 8. The draft row (W7)

It claims nothing that the user has not said; words and date are left open. It leaves out:
1. **Running beside the user's other project.** P-231 and P-232 each had their own exception to P-201 (3). This row has none, and P-234 does not give it.
2. **What the result cannot show:** drops (section 3). It belongs in the row, not only on the page.
3. **That the four turns of P-233 count in G.**
4. **What g = 0.25 means in words:** "at least a quarter of the twist's mean square, about half the risk or less". This is the one question of value and the user should answer it.

## 9. Small points (W9)

- "A handoff in which the record had no fault": compare with the same handoff of the same tour; say it.
- P aligns the cube with arm B's pads, not with arm A. How far the two arms are out of line stays in the twist.
- The rolls of B's pads before and after the pressing are in the 14 seconds; the time is a guess, so read it from the trial of W2.

## Not checked

Whether P works at all; the friction figures at small forces (scaled, not measured); the real lever of the push; the room check was read, not run again; the tests were read, not run.

# Version 4 (`DESIGN_V4.md`, `press_forces.py`, `02003d3f`), 2026-12-24

Same reviewer. Paper and records only; the author's force model was run with other values, no simulation. The programs were not reviewed.

**In short:** the forecast is fair, and I withdraw my grid. **A stronger reason than the forces speaks against the test: even a perfectly pressed cube would probably miss G = 0.25.**

## 1. Is the force model fair?

- **Levers: yes, mine was wrong.** B's fingertips are 14 mm deep, not 25. That gives 31 and 17 mm, not 36.
- **Joint friction: fair, perhaps a little gloomy.** I had left it out. 10 to 13 N holds if the hand moves exactly sideways; if it may turn a little, less is enough. For the new push it hardly matters, because the force is felt at the wrist. The calculation itself is not in the committed files; it should be.
- **Friction in proportion to the holding force:** the usual assumption. With soft pads it is uncertain below 8 N, in both directions.
- **"A longer push makes it worse": right** for a tip that does not face the middle of A's grip. **I do not keep 4, 6, 8 N with 1, 2, 3 mm.**
- Tips with less friction do not help in the model (0.4 instead of 0.8: the same; 0.1: worse).

## 2. A variant that the model finds clearly better

**On +y and -y: B's fingertips about 10 mm deeper, so that they face the middle of A's grip, and a push both ways.** With 4 N and 1.0 mm the model gives 0.67 to **0.26** instead of 0.46, with at most 0.2 mm of shift. It needs about 35 mm of depth; room not checked. On +x this is not possible, the middle of A's grip lies on the far side. Section 3 holds for it as well.

## 3. Would I spend 6 to 9 hours? No (`PROPOSAL`)

**New (`docs/G4_SOURCE_OF_THE_CROOKED_CUBE_2026-12-24.md`):** a half turn twists the cube towards a fixed place beside straight. With P-233's own factor (`INFERENCE`), for the 29 one-layer half turns of rounds 2 and 3:

| Pressing | G |
|---|---|
| perfect, on the axes P reaches | **0.12** (-0.08 to 0.32) |
| perfect, on all axes | 0.20 (0.01 to 0.38) |
| the four known turns alone | 0.43 |
| **all others** | **-0.04** |

With other factors (0.8 to 1.5) the first line gives 0.22 to 0.03, never 0.25. The page's 0.25 ("even if the best setting were allowed") uses P-233's 0.53 for all half turns; that share belongs to the four large ones.

- **What the test would teach:** whether pads and arms behave as in the model, and how far the cube shifts. Useful for the simulator, not for the choice before the user.
- **What it would not teach:** whether G4 gets better, unless a setting passes, and then 30 to 50 hours follow with a small chance.
- **For it:** my number rests on four measured turns too, and nobody has ever pressed. If it is run, the trial alone (about 45 minutes) already tests the force model.

**The question to the user (section 9)** must therefore change before it is asked: "even if pressing works perfectly, the gain is probably below what we ask for". Without that sentence it is not complete.
