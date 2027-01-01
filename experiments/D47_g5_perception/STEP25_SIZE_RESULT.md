# D47 step 25: why the cube comes out 0.25 % too small. The side walls of the stickers explain most of it; it costs about 0.01 mm

**DEVELOPMENT; UNSCORED; offline, 2026-12-30: spent pictures of R1, R5 and R6, and pictures drawn by a ray caster. No render, no simulation, no new seed.** Page written beforehand: `STEP25_SIZE_PROTOCOL.md` (`b03529e5`; addenda before the later tests: `407cebba` and the commit after it).
Read by a fresh reader on 2026-12-30 (agreed with points); his points are worked in and listed in section 8.

## 1. Answer

- **What it is (as far as shown).** The drawn stickers are boxes 0.2 mm thick. Our calculation knows only their upper surface. Where a camera sees the **side wall** of a sticker, the coloured area ends lower, at the foot of the wall. The program takes that for the edge, so every face looks a little deeper than it is, and the cube a little smaller.
- **Is it proved? Not by the rule I had written beforehand.** Of two tests one held and one just failed (section 3). `FACT`: in drawn pictures the walls make the cube 0.17 % smaller (d5's value), of the 0.24 that the rendered pictures show. `INFERENCE`, strong: the same happens in the rendered pictures. What was left open is named in section 4, with the small test that would close it.
- **What it costs.** Cube read by all four cameras: **nothing that can be measured**, at most about 0.01 mm of 0.05. Cube seen by **one camera alone:** about **0.6 mm too far away** along the line of sight (0.45 to 0.73 in five sets; camera 3: 1.2 to 1.6).
- **What changes.** Nothing in d5. A repair was made and tried (section 5): it removes the size error, but with four cameras the cube does not come out better. It is **not proposed** for S8a.

## 2. What the pictures show (true cameras, true poses)

| Picture edges as the fit saw them | R1 | R5 | R6, three setups |
|---|---|---|---|
| wall in view: mean shift outwards | 0.096 px | 0.098 | 0.101 / 0.094 / 0.102 |
| wall hidden | 0.033 | 0.033 | 0.034 / 0.037 / 0.036 |
| factor of the wall (1 = its foot) in view / hidden | 0.78 / -0.02 | 0.81 / -0.06 | 0.82 / -0.08, 0.77 / -0.06, 0.85 / -0.12 |
| size at the true cameras without / with walls | -0.19 / -0.07 % | -0.19 / -0.06 | -0.20 / -0.05, -0.18 / -0.05, -0.19 / -0.05 |

(d5 shows -0.25 where the true value is about -0.19, because its value is divided by the response of the edges.)

**The other explanations:**

| | Verdict |
|---|---|
| H2 real size of the drawing | **no.** Sizes in the scene file are the nominal ones; size within the face -0.02 to +0.01 %; the error is only in the depth |
| H3 blur, sampling, sensor | **no as the cause:** without sensor noise the difference between the two sides is there too, in both edge finders. Each finder adds a share of its own that is the same on both sides |
| H4 something beside the edge | **no:** inner edges show it as much as outer ones |
| H5 camera model | **no:** it changes from edge to edge in the same picture, by the side of the sticker |
| H6 the fit | **no as the cause:** it is there without any fit. But flat drawn stickers do not give 0 either: -0.03, or -0.05 % with the black faces at their right height. That part belongs to finder and fit |
| H7 black parts | **no sign** |

## 3. The tests written beforehand

| Test | Predicted | Found | |
|---|---|---|---|
| first rule: wall in view 0.5 to 1.3; hidden at most a quarter | | 0.77 to 0.85; -0.02 to -0.12 | held |
| the same without noise and with the other finder | | hidden side not free (-0.42 to -0.54; +0.20) | **missed** |
| size with walls at most a third | | 0.23 to 0.34 | held in 4 of 5, R1 just missed |
| **drawn pictures** of R5's poses with and without walls | flat 0.00 +- 0.05 %, walls -0.24 +- 0.06 % | **-0.03 and -0.22 %** | **held** (see the two limits below) |
| **brightness of the walls** calculated from the lights of the scene, no free factor | 1.0 +- 0.25 | 0.66 to 0.70 | **just missed** |
| ruler: the same factor on the drawn pictures | 0.60 to 0.76 if it is the finder; near 1.0: "something else takes part in the rendered pictures" | 1.18 | **something else takes part in the rendered pictures** |
| the same ruler on flat drawn stickers, where there is no wall | | brightness factor 0.16; wall "in view" +0.27, "hidden" -0.24 | the finder has a share of its own, nearly the same on both sides |

**Two limits of the drawn pictures** (second reader; checked, and drawn again after the tests, so no longer a test):
1. In the first flat pictures the black faces lay 0.2 mm higher than in those with walls, so not only the wall differed. With the same black faces flat stickers give **-0.05 %**, just outside the predicted range.
2. The first drawn walls get the full light of the lamps, which the rendered ones do not (next paragraph but one). With only 0.31 of it the walls give **-0.22 %** again, not less: larger shifts lose weight in the robust fit.

So the drawn pictures show that walls **can** make a size error of this size, about 0.17 of it by the walls themselves. They do not measure the share that walls have in the rendered pictures.

By my own rule the cause stays formally open. The edges do move out step by step with the calculated brightness (0.05 / 0.10 / 0.16 / 0.23 px for walls 0.43 / 0.62 / 1.13 / 1.91 times as bright as the top).

**Found afterwards, no longer a test:** the light I calculate is the light of the pictures (upper surfaces: measured over calculated 1.00, 1,346 stickers). Split by kind of light, the walls count with 0.90 to 0.95 for ambient light and headlight, but only with 0.28 to 0.33 for the two lamps that cast shadows, in all five sets, and the hidden side is then -0.01 to +0.02. `INFERENCE`: the shadow map of the renderer is
much coarser than 0.2 mm, so the walls lie mostly in shadow. That would explain the missed test.

## 4. Left open, and what would decide it

1. **Proof in the renderer itself.** Render R5's 80 poses once more with stickers that have no walls. Predicted: size -0.05 +- 0.06 %, d5's value. 352 pictures, 8 to 9 minutes, one small program and its tests (about half a day of work). **`PROPOSAL`: not now;** the answer changes nothing in our plans, because with four cameras the error costs nothing.
2. **All edges lie 0.03 to 0.05 px further out than calculated, on both sides of every sticker,** also where no wall is seen. In drawn pictures this is 0.01 or less. It makes stickers look 0.04 mm larger, not the cube, and shifts no place. Cause not looked for.

## 5. The repair, and why it is not proposed

`step25_repair.edges`: where a wall is in view, the calculated edge lies 0.78 of the way down the wall. 0.78 comes from R1 only and was used unchanged for R5 and R6. Without it the program gives R5's stored calibration again, number for number.

| | before | with walls |
|---|---|---|
| size (d5's value), five sets | -0.23 to -0.26 % | -0.05 to -0.07 % |
| rest of the edges | 0.101 px | 0.086 to 0.089 |
| places of the 20 cameras, r.m.s. along / across the line of sight | 0.30 / 0.08 mm | 0.28 / 0.08 mm |
| focal lengths of the 20 cameras, r.m.s. / largest | 0.053 / 0.10 % | 0.049 / 0.11 % |
| **cube read by all four cameras,** calibrated and read the same way, middle over 80 poses, five sets | **0.040 to 0.053 mm** | **0.048 to 0.063 mm** |
| largest of 80 poses | 0.11 to 0.16 | 0.11 to 0.17 |
| place of the cube within 120 mm (scoring of R5 and R6) | 0.03 to 0.04 | 0.05 to 0.07 (limit 0.35) |
| **cube seen by one camera alone,** along the line of sight, middle | **+0.45 to +0.73 mm** | **+0.02 to +0.13 mm** |
| the same, 90 % of the pictures lie within | 1.9 to 2.4 mm | 1.2 to 1.8 mm |

- With four cameras the size error cancels: most cameras see the cube too far away, from different sides, and calibration and reading make the same mistake. One average brightness for all walls does not fit each of them, and that leaves about 0.01 mm more than before.
- d3's old test "camera uncertainty", which refused all five good sets, would accept all five with walls (its reason was partly this scatter). That is a side effect, not a result: d3 decides nothing.
- **One camera alone scatters far more than it is off:** the middle is 0.6 mm too far, but single pictures lie up to 2.4 mm away (90 %). And 87 to 111 of the 320 pictures of each set were left out, because fewer than 20 edges were found in them; those would be worse.
- **Where the repair would matter:** if a pose is ever taken from one camera alone, or if three of four cameras are covered. G5's plan does not do that. The program stays in the folder, tested, unused.

## 6. What stays as it is

d5 (`585c3edc`), its counted test, and all results of R1, R5 and R6. Their pages say "cause unknown"; that was right when they were written. **From now on reports say:** "the size of the cube comes out about 0.25 % too small; most of it is explained by the side walls of the stickers, which the calculation does not know (shown on drawn pictures, not proved in the renderer); with four cameras it costs about 0.01 mm."
A real cube has sticker edges too, of another thickness and in other light. The size alarm of d5 (0.5 %) then has the same head start of about a quarter of a per cent. **So it is lopsided:** with a standing offset of -0.25 it refuses a further -0.25 but lets +0.75 through (d5's value; about -0.17 and +0.5 % of the arm's length). In our simulation the arm is exact and this does not matter; for a real robot it does.

## 7. Files, and what was tried

`step25_edges.py` (edges at the true cameras), `step25_walls.py` (light, drawn pictures, ruler), `step25_brightness.py` (after the tests), `step25_repair.py`; results `results_step25_*.json`. One factor (0.78) was tried, no other. The calibrations with walls were made twice, because the first time I had not saved the cameras; same numbers.
A slip in my first table (two columns that say the same thing) was corrected before it was read. Tests: `tests/test_perception_step25_walls.py`.

## 8. Points of the second reading, 2026-12-30

Worked in: the ruler on flat stickers; my own sentence that a ruler near 1.0 means that something else takes part; the black faces that differed; the full lamp light on the drawn walls; hidden side -0.01 to +0.02; scatter and left-out pictures of one camera alone; focal lengths; the lopsided alarm. Two evaluations (`wall_by_kind_of_light`,
`cameras_along_across_mm`) had been made with programs that I threw away; they are now `step25_brightness.py walls` and `step25_repair.py cameras`, and give the same numbers.
**One point came out differently when drawn:** the reader expected about -0.17 instead of -0.22 % for walls in shadow. It is -0.22 %.
