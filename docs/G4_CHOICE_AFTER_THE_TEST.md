# G4: way I or way II? The page for your choice after the straight-cube test

**Frame, written on 2026-12-24 before any result of the test was known. Not asked yet, nothing decided.** After the test exactly one of the three versions below is kept, its marks ⟦…⟧ are filled from the test's own output, and the other two are deleted. The recommendations are fixed now, so that they are not made to fit the result.

## The question, the same in every case

> **Way I:** go on with the present robot program? Round 3 stays the base, the risks are written down, then freeze and scored run.
> **Way II:** first try one repair, pressing the cube straight before a turn? Only if it shows an effect: joint ranges and speed as once approved, and exactly one more practice round.

| | Way I | Way II |
|---|---|---|
| Until the scored result | about 1 to 2 weeks *(guess)* | about 3 to 5 weeks *(guess)*; after 1 to 2 weeks you know whether pressing helps |
| Chance that neither known danger strikes in the scored run *(estimate)* | about 4 in 10 (15 to 65 %) | at best about 2 in 3, after a new round that must be passed first; if pressing does nothing, 4 in 10 |
| Strongest objection | "You start a run that you expect to fail more often than not." | "You change the robot until it passes, after promising that round 3 would be the last." |
| What you give up | the repair, unless the scored run fails | round 3 as the base, once the changed program goes into the new round; until then nothing |

**True in every case:** the test gives a reason, not a proof. It looks at four half turns and one quarter turn of round 2. It does not show that pressing makes the cube straight, or that it does no harm. The danger of a false drop stop (about 23 %) is untouched by it. The limit of 2.0 degrees stays. Neither way is approved by the yes to round 3 (P-223).

**The result** *(to be filled)*: share ⟦s⟧, 95 % range ⟦low⟧ to ⟦high⟧; the straight copies twist ⟦fall⟧ less than the records; ⟦n⟧ of 4 half turns count; letter ⟦A / B / C⟧. Turns left out, and why: ⟦…⟧. Source: `reading.json`, row P-⟦n⟧.

---

## Version A: "a reason to try"

*Used only if the whole range is at 0.15 or above and the straight copies twist at least 0.10 less.*

**What it means.** When the cube lay straight, the large twists became clearly smaller. At least about ⟦low⟧ of a large twist goes away with a straight cube. Pressing reaches about three quarters of that. At best the risk of a turn above 2.0 degrees falls from 38 to ⟦x⟧ or from 58 to ⟦y⟧ % *(estimate)*.

**What it does not mean:** that pressing works. Nobody has tried it.

**Recommendation, fixed now** (`PROPOSAL`):
- share of 0.20 or more: **way II, first step only.** Try pressing on the present robot, at most 60 machine-hours, then you decide again. Round 3 stays valid meanwhile.
- share between 0.15 and 0.20: **way I.** The gain would be about as large as the cost of one more round.

## Version B: "no reason"

*Used only if the whole range is at 0.10 or below and the straight copies twist less than 0.15 less.*

**What it means.** With a straight cube the large twists stayed almost as large. The crooked cube is not the main cause, and the only repair on the list would change little.

**What it does not mean:** that the twist is harmless, or that its cause is known. The chance for the scored run is as before.

**Recommendation, fixed now** (`PROPOSAL`): **way I,** with the risk written into the plan before the freeze. The other honest choice is to stop G4 here for now and look for the cause first; then nothing is scored.

## Version C: "open"

*Used in every other case, also if fewer than three half turns count (then there is no reading at all).*

**What it means.** The test did not decide. ⟦one sentence: range too wide / share and straight copies disagree / too few turns counted⟧. This was the likely outcome from the start, if the copies scatter as much as the records do. **It must not be read as "pressing does not help".**

**What can still be said:** ⟦the share and its range, and the risk at both ends, in one sentence⟧.

**Recommendation, fixed now** (`PROPOSAL`): **way I.** Way II would only be the better bet if pressing worked with a chance of about 70 %, and an open test does not give that. *One exception:* if the share is 0.30 or more and only the range is too wide, the first step of way II (60 hours) is as good a choice, and you decide by taste: sooner a result, or later a better one.

---

## After your answer

| Answer | Row | Then |
|---|---|---|
| way I | [`G4_AFTER_THE_ANSWERS.md`](G4_AFTER_THE_ANSWERS.md), version 2: only the rows not entered yet (joint ranges and speed, D45, drop check, runs beside the other project), each asked by itself | merge 2, D45, D-3, plan text, freeze; the scored run needs its own yes |
| way II | the same page, version 3, the row of the choice | a reviewed design page with its own row before the first run |
| stop here | a row of its own | G4 stays open, with three pilots reported |

**Where the figures come from:** annexes 1, 2 and 4 of [`G4_DECISIONS_AFTER_PR3.md`](G4_DECISIONS_AFTER_PR3.md); the letters and their limits: `experiments/D62_g4_repairs/C5_X4_READINGS_BEFORE_RUN.md`, sections 4 to 6 (`g5-plan-from-camera`, `e9c6f253`). **Not checked:** the recommendations by a second reader; do that before the result is opened.
