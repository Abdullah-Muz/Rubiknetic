# R1: first calibration test on rendered pictures, results (2026-12-24)

DEVELOPMENT, UNSCORED, simulation only. Protocol `STEP20_R1_PROTOCOL.md` with §9 to §11, approved by the user (P-232, P-235), result row P-237. Files: `out/step18_s1_R1_*`, `results_step20_r1_score_nominal.json`, commits `22a124b3` to `322f4a7a`.

## Verdict

**R1 is not passed. d3 refused set A and, finally, sets A and B together. Afterwards the refused calibration turned out good on all ten lines.** By §10.2 this is a **fail** ("refused although the fit was good"). One case, one light, one sensor model: no rate.

**A rule was changed on the way (P-235).** The first trial check was wrong and stopped the run. The second was written after it had stopped and after its four pictures had been seen, its limits included. The second reader agreed before set A (`a164a408`). d3, sets, light, cameras and lines were not changed.

**Sets A and B are spent as a test.** Their labels are open and may be used for development from now on.

## Reasons of d3

The only reason both times: "camera uncertainty above the S1 lines". Two s.d., in the units of the lines:

| Camera | Across axis (0.25°) | Roll (0.5°) | Position (1 mm) | Principal point (2 px) | Focal length (0.5 %) |
|---|---|---|---|---|---|
| **A:** 0 / 1 / 2 / 3 | 0.08 / 0.13 / 0.06 / 0.16 | ≤ 0.02 | 0.66 / 0.95 / 0.54 / **1.65** | 0.81 / 1.35 / 0.58 / 1.55 | 0.11 / 0.17 / 0.09 / 0.30 |
| **A and B:** 0 / 1 / 2 / 3 | 0.06 / 0.09 / 0.04 / 0.10 | ≤ 0.01 | 0.55 / 0.73 / 0.37 / **1.23** | 0.64 / 0.99 / 0.42 / 0.97 | 0.09 / 0.13 / 0.07 / 0.22 |

- **One value of 20 is over its line, both times: the position of camera 3.** Everything else is inside. All other tests of d3 passed: residual 0.10 px, share of edges 0.25 in camera 3 (limit 0.15), usable pictures 52 of 80 in camera 3 (limit 12), single pose 0.12 mm (0.25), step 0.03 mm (0.10).
- **Row P-237 agrees with the files.** One addition: the largest error, 0.59 mm, belongs to camera 0. Camera 3, the refused one, is only 0.16 mm off.

## Score against the labels (A and B)

| Line | Limit | Value |
|---|---|---|
| across the axis | 0.25° | 0.030 |
| roll | 0.5° | 0.003 |
| camera position | 1 mm | 0.59 (cameras 0-3: 0.59, 0.04, 0.04, 0.16) |
| principal point | 2 px | 0.33 |
| focal length | 0.5 % | 0.10 |
| cube | 0.35 mm | **0.024** |
| edge residual | 0.5 px | 0.10 |
| mean sticker shift | 3 px | 0.07 |
| sticker residual | 0.5 px | 0.03 |
| robot silhouette (calibration part only) | 2 px | 0.09 |

- **Errors in their own s.d.:** 2 of 20 above two, none above three. Both are camera 0 (position 2.16, focal length 2.09) and are one coupled error. About 1 of 20 is expected. So the s.d. was a little too small for camera 0, and larger than needed for camera 3 (its error was 0.26 s.d.).
- Fitted place of the cube in the gripper: 0.017 mm and 0.011° off.
- d3 was never tried with 80 poses on a bad rig.

**Edges at the true cameras** (px):

| Camera | Found | Mean | Spread | Part that repeats at the same sticker edge from pose to pose |
|---|---|---|---|---|
| 0 | 52 % | 0.06 | 0.12 | 0.15 |
| 1 | 45 % | 0.08 | 0.11 | 0.11 |
| 2 | 75 % | 0.06 | 0.10 | 0.11 |
| 3 | 34 % | 0.10 | 0.11 | 0.09 |

**Edge errors do repeat from pose to pose,** about as strongly as they scatter. d3's s.d. cannot see such errors. Here they did no harm.

## Trial check by the second rule: the values

| Camera | 1: countable edges found (75 %) | 2: shift, scale, turn (0.25 px) | 3: colours right (90 %) |
|---|---|---|---|
| 0 | 11 of 12 | 0.03, 0.07, 0.03 | 14 of 14 |
| 1 | 14 of 14 | 0.06, 0.06, 0.06 | 5 of 5 |
| 2 | 24 of 24 | 0.01, 0.03, 0.02 | 9 of 9 |
| 3 | **8 of 11 (73 %, below)** | 0.12, 0.18, 0.21 | 10 of 10 |

4: four different pictures, right size, none black, 36 shapes readable. Passed, because three cameras are enough for tests 1 and 2.

## Course and stops

| Step (UTC) | Result |
|---|---|
| 21:09 trial | 4 pictures; **stopped by the first check, exit 1** |
| 22:18 trial, second rule | passed, no new render |
| 22:19 walk-through | passed (2:21 min) |
| 22:22 set A | 160 pictures (2:42 min); one pose replaced by its next draw because of contact |
| 22:25 fit A | refused |
| 22:27 set B | 160 pictures (2:30 min); three poses replaced by their next draw |
| 22:29 fit A and B | refused, final |
| 22:32 score | good on all ten lines |

324 renders. No lost part, no repeated fit, no other stop.

## Forecast and result

Forecast for A and B: camera 3 at 0.42 of the line. d3: 1.23. `step20_r1_look.py` rebuilds the number step by step (two s.d. of the position of camera 3):

| Assumption | mm |
|---|---|
| forecast's formula, on the edges really used | 0.45 |
| real scatter of the edges and their measured hold on the camera (0.50 instead of 0.75) | 0.71 |
| errors that a whole picture has in common | 0.98 |
| d3's way: leave out one pose at a time | **1.23** |

- **Not the number of edges:** the share was forecast well (0.245 against 0.25). The start values were found both times.
- **Three things were missing in the forecast,** each worth a factor of 1.3 to 1.6: weaker hold, errors shared within a picture, and few pictures with much weight (camera 3 sees nothing in 19 of 80), which leaving-one-out punishes.
- My forecast was too friendly. The second reader's simulation with shared errors was closer, but also expected an acceptance of both sets (7 of 8).

What the options may do is in `STEP20_NEXT_STEP_OPTIONS.md`.
