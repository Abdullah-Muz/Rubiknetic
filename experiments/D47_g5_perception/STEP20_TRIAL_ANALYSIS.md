# R1: why the trial stopped (2026-12-24)

Only the four trial pictures and their labels were used. No new picture, no value of set A or B. Scripts: `step20_trial_look.py`, `step20_forecast.py`.

## 1. Why so few edges were found (`FACT`, nominal sensor)

The check expects every sticker edge that faces the camera. **It does not know what is covered.**

| Camera | Expected | Covered | Free, sticker seen too flat | Free, inner edge: found | Free, at the rim of a face: found | Found |
|---|---|---|---|---|---|---|
| 0 | 54 | 14 | 18 | 11 of 12 | 8 of 10 | 19 |
| 1 | 72 | 44 | 0 | 14 of 14 | 6 of 14 | 22 (2 partly covered) |
| 2 | 36 | 0 | 0 | 24 of 24 | 12 of 12 | 36 |
| 3 | 80 | 49 | 12 | 8 of 11 | 4 of 8 | 13 (1 partly covered) |
| all | 242 | **107 (44 %)** | **30 (12 %)** | **57 of 61 (93 %)** | 30 of 44 (68 %) | 90 |

- **Covered:** by the fingers and knuckles, and in camera 3 **also by the lowered stand.** The stand was in no earlier estimate for the low camera.
- **Too flat:** if a sticker is seen flat, only two of its four edges are long enough to be used. The finder needs a crossing edge to know the sticker's length, so it drops them. This is a gap in the finder of step 19 (settings d3), not in the picture. It exists on synthetic pictures too.
- **Rim of a face:** the black border there is narrow and the bright sky or table begins right behind it. The model "bright sticker, dark border" does not fit.
- **Not too dark, not too small.** No free inner edge was refused for low contrast. The finder of step 17 finds 726 of 800 free points on the same pictures. The lens, the size and the label cameras are right: found edges lie within 0.02-0.14 px on average.

## 2. Is the check wrong, or would set A be refused?

**The check is wrong.** It asks for 20 found edges in three cameras. I chose this number from pictures without covered stickers and without counting what is covered. d3 itself asks for 12 per picture; all four trial pictures have that (19, 22, 36, 13). The shares are 0.35, 0.31, 1.00 and 0.16 against the limit 0.15.

**Forecast for the planned poses** (`INFERENCE`; robot shapes moved to every planned pose, covering counted, the rates of the table above):

| | Set A | A and B | Limit of d3 |
|---|---|---|---|
| share of edges, cameras 0-3 (median) | 0.51, 0.43, 0.66, **0.30** | 0.48, 0.43, 0.65, **0.25** | at least 0.15 |
| usable pictures | 36, 38, 40, 23 | 75, 75, 80, 49 | at least 12 |
| pictures with too low a share | 12 % | 10 % | at most 20 % |
| two s.d. against the line, worst value: ideal | 0.65 | 0.42 | at most 1 |

- **A refusal for too few edges is unlikely.** The trial pose is a bad one for the low camera.
- **A refusal for uncertainty stays possible.** The second reader ran d3's own fit on simulated edge distances at the planned poses: set A accepted in 6 of 10 runs, or 2 of 10 if some errors repeat; both sets together in 5 of 5, or 7 of 8. So: **open. Set A alone about even or
  worse, both together better, start values unknown.** (Corrected 2026-12-24. A line "scaled from the synthetic rigs, about 0.9" was removed: its calculation was in no script.)
- Weak points: rates from one pose and one light; edge errors taken as independent (0.10 px); the start value is not forecast. A forecast is not a result.

## 3. What may be changed now?

The trial pictures have been seen, set A has not. §10.3: nothing in the settings changes because of the trial.

| | Option | What it does to the protocol | User's word? |
|---|---|---|---|
| **a** | **Correct only the trial check:** count uncovered, not too flat inner edges; at least 75 % of them found and a mean within 0.15 px, in at least three cameras with 8 or more such edges. The same four pictures are checked again, no new render. They would pass (11 of 12, 14 of 14, 24 of 24, 8 of 11) | Dated line in §11. d3, sets, light and lines stay. Honest label: **the rule was changed after it had stopped the run and after its pictures were seen.** The pass then shows only that rendering works. R1's verdict does not depend on it | **Yes, I would ask:** P-232 covers the protocol as fixed, and this changes a stop rule |
| b | **Better finder (d4):** use flat stickers and rims | d3 is replaced, so not R1 as fixed: new number, new tuning, new 150 test rigs, new protocol. The trial pictures become tuning data. One to two days | Yes, new row |
| c | **Light, camera places, distance, the stand** | A new rig. Reach, exposure, forecast and trial anew, and the plan's camera list changes | Yes, new row |
| d | Go on without a check, or lower the number 20 until it passes | Not honest | not offered |

A repeated trial of the same pose gives the same pictures. A trial of another pose costs 4 renders and would exceed the 324 of P-232 if set B is needed.

**Decided on 2026-12-24:** option a, by the user (P-235), with the second reader's stricter wording instead of the one above: protocol §11.1.

## 4. Recommendation (`PROPOSAL`)

**Option a, with the user's yes, then R1 with d3 unchanged;** the gaps of the finder are kept for d4, whatever R1 gives.
