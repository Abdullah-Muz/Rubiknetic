# G4: way I or way II? The page for your choice after the straight-cube test

> **CORRECTION, 2026-12-24, after your answer (P-238). Some numbers on this page were too good. They are left in place and marked, so that you can see what you were told.**
>
> - **What was wrong.** The share of 0.53 is measured correctly, but only for four half turns, and these had been picked *because* they were large. I used it for all turns.
> - **Corrected** *(estimates from the records of all three rounds, on paper; `docs/G4_SOURCE_OF_THE_CROOKED_CUBE_2026-12-24.md`, `g5-d59-review2`, `a4d190a4`)*:
>
> | Over all 37 one-layer half turns | Share taken away | Risk of a turn above 2.0 degrees in the scored run, by curve 1 / curve 2 |
> |---|---|---|
> | today | – | 38 / 58 %; **the figure to use: about one in two, anything from about 15 to 80 % fits the data** |
> | a **perfectly straight** cube | about **0.25** (0.09 to 0.38) | **12 / 28 %** |
> | **perfect pressing,** on the axes it reaches | about **0.12** (-0.08 to 0.32) | not given by the source; read from the test's own table: about 24 / 44 % *(my reading)* |
>
> - **Second correction, P-242: the two figures of a pair are the results of two fitted curves, not the ends of a range.** You were told "38 to 58 %", "2 to 6 %" and "12 to 28 %", also in the question on aiming. That was wrong. The pairs only compare cases; they are no forecast, and each is at least as uncertain as today's.
> - So **5 / 16 %, 73 / 65 % and 62 / 52 % must not be used.** With 0.12 pressing brings about as much as the extra round costs, not more *(my reading of the table at the end)*. The authors of the repair and of its review both expect pressing to fail.
> - **Your answer stands as you gave it:** "Recommendations are approved" (P-234), to trying the repair, first step only, up to 60 hours. **The pressing has not been started** and is not started before you have decided on the corrected numbers. None of the 60 hours was used for runs.
> - **New, seen once and never tried:** a half turn twists the cube towards a fixed place about 0.7 degrees beside straight, so straight is not the best start. The hand could *aim* instead: arm A receives the cube with a small calculated turn. On paper this takes away 0.45 (0.02 to 0.64) in one test and 0.75 (0.50 to 0.84) in the other. The numbers come from the true cube pose, which only the simulation knows.
> - **Open question, put to you anew: aim instead of press, or go on with the present robot?** P-234 covers pressing only. No answer to this is recorded here.

*Below: the page as it stood when you answered (`3d47bcf4`), with marks in bold brackets where a number is wrong.*

*[Added after the result, 2026-12-24.]* **The test is read: letter A, "a reason to try"** (P-233). Only version A below applies; its marks and those of the table and of the result are filled from the test's own file and from the table at the end of this page. The other three versions are kept in the annex, not deleted. No fixed sentence was changed; everything new is marked "added". The page as fixed before the result: `1eb9019f`.
**The question is put to you now. No answer is recorded here.** *[Out of date: answered with P-234, see above.]*

**Frame, written on 2026-12-24 before any result of the test was known. Not asked yet, nothing decided.** After the test exactly one of the four versions below is kept, its marks ⟦…⟧ are filled from the test's own output, and the others are deleted. The recommendations are fixed now, so that they are not made to fit the result.
Corrected the same day after a review (`docs/REVIEW_CHOICE_PAGE_2026-12-24.md`, `g4-decision-audit`, `b95db089`), still before any result.

**This choice is yours. The standing approval of my recommendations (P-214) does not apply to it:** without your explicit answer neither way begins.

*Scored run:* the 30 tours that decide G4. *Freeze:* the program is locked before it. *Practice round:* ten tours that must all pass first. *Share:* how much of a large twist goes away if the cube lies straight; 0 is nothing, 1 is everything.

## The question, the same in every case

> **Way I:** go on with the present robot program? Round 3 stays the base, the risks are written down, then freeze and scored run.
> **Way II:** first try one repair, pressing the cube straight before a turn? Only if it shows an effect: joint ranges and speed as once approved, and exactly one more practice round.

| | Way I | Way II |
|---|---|---|
| Until the scored result | about 1 to 2 weeks *(guess)* | about 3 to 5 weeks *(guess)*; after 1 to 2 weeks you know whether pressing helps |
| Chance that neither known danger strikes in the scored run *(estimate)* | about 4 in 10 (15 to 65 %) | **together with the new round, which must be passed first: about 62 / 52 % **[too good, see the correction at the top]** (at a share of 0.20 the same as way I, at 0.50 about 5 to 6 in 10), if pressing works as well as it can.** For the scored run alone about 73 / 65 % **[too good, see the correction at the top]**, at most 3 in 4. If pressing shows nothing in development: way I is still open, 7 to 11 days later |
| Strongest objection | "You start a run that you expect to fail more often than not." | "You change the robot until it passes, after promising that round 3 would be the last." |
| What you give up | the repair, unless the scored run fails; **and two things you approved that were not carried out: narrower joint ranges and the joint speed limit. In 5 of the 10 tours of round 3 arm A's joint 2 is planned beyond the data sheet, and arm B's last joint turns back faster than allowed. Way I means that this stays and is written down as a limit; it needs its own yes** | round 3 as the base, once the changed program goes into the new round; until then nothing |

**True in every case:** the test gives a reason, not a proof. It uses the program of round 2, and four turns from three tours. It does not show that pressing makes the cube straight, or that it does no harm. The danger of a false drop stop (about 23 %, range 0 to 53 %) is untouched by it. **The other explanation, that the half turn itself twists the cube, was weakened by round 3 (P-223), but not ruled out.** The limit of 2.0 degrees stays. Neither way is approved by the yes to round 3 (P-223).

**The result** *(to be filled)*: share 0.53, 95 % range 0.50 to 0.56 **[for these four picked turns only]**; the straight copies twist 0.40 less than the records; 4 of 4 half turns count; letter A. Turns left out, and why: none. Each turn's own share: 0.83 (s28156 t4), 0.64 (s28160 t8), 0.50 (s28154 t4), 0.17 (s28154 t6). Wider range, if the four turns stand for all large half turns: 0.09 to 0.98. Quarter turn: 0.55. Largest shift of the cube: 0.31 mm. Check for program errors: done. Source: `reading.json`, row P-233.

*[Added]* The file: `experiments/D62_g4_repairs/results/straight_cube_reading_2026-12-24.json` (`g5-plan-from-camera`, `25e26a93`). The table's figures come from the line "0.50" at the end of this page, the next smaller share **[this was the mistake: the line may be used only with the share of all half turns]**; the two figures belong to the two curves. "0.40 less" means 40 % less: the straight copies twisted 0.63, 0.72, 0.99 and 1.13 degrees
against 1.44, 1.56, 1.48 and 1.47. **The four turns differ widely:** in the last one a straight cube helped little. This was the second start of the test; the first stopped while saving, without a reading (P-230, P-231).

---

## Version A: "a reason to try"

*Used only if the whole range is at 0.15 or above and the straight copies twist at least 0.10 less.*

**What it means.** In these four turns the twist became 0.40 smaller when the cube lay straight. The share is 0.53; with 95 % certainty for these turns it is not below 0.50. Pressing reaches about three quarters of it. At best the risk of a turn above 2.0 degrees falls from 38 to 5 or from 58 to 16 % *(estimate)* **[too good, see the correction at the top]**.

**What it does not mean:** that pressing works. Nobody has tried it.

**Recommendation, fixed now** (`PROPOSAL`):
- share of 0.20 or more: **way II, first step only.** Try pressing on the present robot, at most 60 machine-hours, then you decide again. Round 3 stays valid meanwhile. If the wider range reaches below 0.10, the reason is weaker: it holds for these turns, not surely for others.
- share between 0.15 and 0.20: **way I.** The gain would be about as large as the cost of one more round.

*[Added]* **Here the first line applies: way II, first step only.** The share is 0.53 **[applied to the picked turns; for all half turns see the correction]**. **And its last sentence applies too:** the wider range reaches down to 0.09, below 0.10, so the reason is weaker; it holds for these turns, not surely for others.

---

## After your answer

| Answer | Row | Then |
|---|---|---|
| way I | [`G4_AFTER_THE_ANSWERS.md`](G4_AFTER_THE_ANSWERS.md), version 2: only the rows not entered yet (joint ranges and speed, D45, drop check, runs beside the other project), each asked by itself | checks, plan text, freeze; the scored run needs its own yes |
| way II | the same page, version 3, the row of the choice | a reviewed design page with its own row before the first run |
| stop here | a row of its own | G4 stays open, with three pilots reported |

**For filling in ⟦x⟧, ⟦y⟧ and ⟦z⟧** *(estimates of the review, section 2; the two figures belong to the two curves; for a share between two lines take the line with the smaller share)*. In version A, ⟦x⟧ and ⟦y⟧: second column. In the table at the top, ⟦z⟧: last column, and ⟦y⟧, the chance for the scored run alone: third column.

**[Added 2026-12-24]** *The table takes the share over ALL half turns and lets pressing reach three quarters of it. The test measured four picked ones. Newer estimate for perfect pressing: 0.12.*

| Measured share | Risk of a turn above 2.0, best case with pressing | Neither danger in the scored run | Neither in the round **and** the scored run |
|---|---|---|---|
| way I | 38 / 58 % | **48 / 32 %** | (no round) |
| 0.15 | 25 / 45 % | 58 / 43 % | 44 / 28 % |
| 0.20 | 21 / 40 % | 61 / 46 % | **47 / 31 %** |
| 0.25 | 17 / 36 % | 64 / 50 % | 51 / 35 % |
| 0.30 | 14 / 31 % | 66 / 53 % | 54 / 39 % |
| 0.40 | 9 / 23 % | 70 / 59 % | 59 / 46 % |
| 0.50 | 5 / 16 % | 73 / 65 % | 62 / 52 % |
| 0.70 | 2 / 6 % | 75 / 72 % | 65 / 61 % |

**Where the figures come from:** annexes 1, 2 and 4 of [`G4_DECISIONS_AFTER_PR3.md`](G4_DECISIONS_AFTER_PR3.md); the letters and their limits: `experiments/D62_g4_repairs/C5_X4_READINGS_BEFORE_RUN.md`, sections 4 to 6 (`g5-plan-from-camera`, `e9c6f253`). **Checked by a second reader** (review named above). Not checked: calendar and hours.

---

## Annex: not used, as fixed before the result

*[Added]* Versions B, C and D, word for word as in `1eb9019f`, with their marks unfilled. The test gave letter A, so none of them applies.

## Version B: "no reason"

*Used only if the whole range is at 0.10 or below and the straight copies twist less than 0.15 less.*

**What it means.** With a straight cube the large twists stayed almost as large. Even a perfectly straight cube would lower the risk at best from 38 to 26 or from 58 to 46 %, pressing to about 29 or 49 %. That does not pay for one more round. The letter can be wrong if only the size of the crookedness counts and not its direction. **No tested explanation for the twist would be left.**

**What it does not mean:** that the twist is harmless, or that its cause is known. The chance for the scored run is as before.

**Recommendation, fixed now** (`PROPOSAL`): **way I,** with the risk written into the plan before the freeze. The other honest choice is to stop G4 here for now and look for the cause first; then nothing is scored.

## Version C: "open"

*Used in every other case in which there is a reading. Without a reading: version D.*

**What it means.** The test did not decide. ⟦one sentence: range too wide or between the borders / share and straight copies disagree, and which of the two cases⟧. This was the likely outcome from the start, if the copies scatter as much as the records do. **It must not be read as "pressing does not help".**

**What can still be said:** ⟦the share and its range, and the risk at both ends, in one sentence⟧.

**Recommendation, fixed now** (`PROPOSAL`), by the share and the reason:
- *Range too wide, share below 0.20:* **way I,** because it gives a result 2 to 3 weeks earlier. It is not the better bet: trying pressing first leaves way I open and costs 7 to 11 days.
- *Range too wide, share 0.20 or more:* **no recommendation.** Both are honest: sooner a result, or 7 to 11 days to learn whether pressing helps.
- *Little share, but the straight copies twist clearly less:* **no recommendation either.** A straight cube may help, or the turns were picked for being large; the test cannot tell which.
- *Large share, but the straight copies twist about as much:* **way I.** The twist only changes its direction.

*Added by me:* "range too wide" also covers a narrow range that lies between the borders 0.10 and 0.15; the program puts both into one sentence.

## Version D: "no reading"

*Used if fewer than three half turns count, the check found a program error, an unchanged turn did not repeat its record, or the test was not finished.*

**What it means.** The test says nothing about pressing. What we know is what we knew before. Reason: ⟦…⟧.

**If an unchanged turn did not repeat its record:** this machine no longer repeats old tours exactly. That must be explained first, because the drop test D45, the proof of the pausing tour and every comparison with old tours need it.

**Recommendation, fixed now** (`PROPOSAL`): find the cause; a repeat of the test needs your yes. If you do not want to wait, choose as after an open result with a small share: way I for an earlier result, or the first step of way II.

*Added by me, my only disagreement:* by the fixed page (section 4) the quarter turn never changes the reading. If only its unchanged copy fails, the half turns still give a reading, although the launcher stops before it prints one. Then the version of that reading is used, with the paragraph on the machine beside it.
