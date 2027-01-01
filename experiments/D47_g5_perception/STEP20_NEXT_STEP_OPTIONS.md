# After R1: options for the next step (2026-12-24, `PROPOSAL`)

**Decided later on 2026-12-24 (coordinator; the user has not been asked):** one new test R1b with 160 new poses and d3 unchanged (`STEP21_R1B_PROTOCOL.md`). Option (e) below is kept apart for S8a in
`S8A_CUBE_LINE_PROPOSAL.md`; the recommendation and the draft question for (e) on this page are not used.

**Everything here was written after R1's result had been seen.** Numbers: `step20_r1_options.py` (forecast for the 80 planned poses, multiplied by the factor by which it was wrong for R1; `INFERENCE`, good to about 15-20 %).

## How much does 1.2 mm matter?

**For reading the cube and guiding the arm: hardly at all, inside the space where the cube was shown.**

- The uncertain part is the camera's place **along its line of sight, together with its focal length.** A camera a little farther away with a little longer lens gives the same picture. The two errors cancel at the cube.
- d3's own uncertainty **at the cube** is 0.04 mm (two s.d.; line 0.35). The real error was 0.024 mm. The stickers were 0.07 px off (line 3 px).
- It would matter outside that space (more than about 12 cm from the middle), or if somebody used the camera's position itself.
- The 1 mm line comes from the step-9 study of what the colour reader tolerates, not from a need for the position itself. My step-18 report said on 2026-12-22, before any picture, that either the pose set must grow or the per-camera lines must change.

## The options

| | Option | Camera 3, two s.d. (line 1.0) | Cost | Chance of acceptance | Needs |
|---|---|---|---|---|---|
| **a** | More poses, d3 unchanged. **Better chosen poses alone do not help:** 80 poses that all show the cube to camera 3 give 1.04 | 120: 1.00; **160: 0.87** | 160 poses: 640 renders, about 11 min, fit about 5 min. **But then every rig of S8a needs this too:** 60 rigs, 38,400 renders, 10-13 h instead of 1.3-1.6 h | about 3 in 4 for 160 | new protocol and seeds, user's word |
| **b** | Take the stand away, or move camera 3 | without the stand: 1.16. Another place: not computed | stand: small. Camera: the reading tests of G5 start again | low for the stand alone | new protocol, user's word |
| **c** | Finder d4: also flat stickers and rims | 1.11 | 1-2 days, new test on 150 rigs | low alone; useful with others | new protocol |
| **d** | d3's factor 2 made smaller | with 1.6: 0.98 | minutes | certain, **because it would be fitted to this result** | see below |
| **e** | **Ask the right question:** for the values along the line of sight (position, focal length, principal point) judge the uncertainty **at the cube**, not camera by camera | at the cube: 0.04 mm, line 0.35 | about 1 day, then 320 renders, 6 min | good, not computed | change of the plan (§2.2), new protocol, user's word |

**On (d), plainly.** The number that would have to be let through is known. Any looser factor now would be chosen to let it through. The 150 synthetic rigs do not settle it: with a factor of 1.6 or 1.5 they still give 0 of 78 bad rigs accepted, but they have been used already, their edges are
half as noisy as rendered ones, and none was close to the limit. Independent evidence would be: a new synthetic set with errors like those of R1 (repeating, shared within a picture) and at least 59 bad rigs **near** the line, and several new rendered rigs. Until then d3 stays.

**On (e), plainly.** It also comes after the result. Different from (d): the reason does not depend on R1, it was written down before, and it follows from what the calibration is used for. It still has to prove itself on new data. **It is a real loosening:** with a rule at the cube only, 8 of the 78 synthetic
rigs that are bad by the present lines would have been accepted. All 8 are narrow sets and placed the cube within 0.03-0.25 mm (line 0.35), so harmless there; one of them misses the 0.10 mm proposed for the slip test across carries.

## Recommendation

**(e), tested like a new rule:** written and reviewed first; then a new synthetic set with render-like errors and at least 59 bad rigs; then one new rendered test with new seeds (80 poses), judged by the new rule **and** reported by d3 as well. R1 stays a fail.

## Draft question to the user

> The first camera test did not pass. The program that checks itself said "not sure enough", twice. Afterwards we compared with the truth: its answer was good on all ten checks.
>
> Why it said no: it could not tell exactly how far away the fourth camera stands (uncertain by 1.2 mm, allowed is 1 mm). For our purpose this hardly matters: where the cube is, the answer is known to within 0.04 mm, and 0.35 mm is allowed.
>
> **May I change the question the checker asks: not "is every camera's position known to 1 mm?" but "is the cube's position known well enough?"** This makes the check looser in one place, and I am proposing it after seeing the result. So it must first pass a new test: about one day of work, a new series of made-up cases with at least 59 bad
> ones, and then one new picture test (about 10 minutes of computing). R1 stays "not passed".
>
> The other way keeps the check as it is and takes twice as many pictures. It would probably work, but the later camera tests would then take about eight times as long as planned (10-13 hours instead of about 1.5).
>
> I recommend the first way.

No answer is assumed.
