# D47 step 25: why does the cube come out about 0.25 % too small, and what does it cost?

**DEVELOPMENT; UNSCORED; offline: only pictures, labels and results that already exist (R1, R5, R5M, R6; all of them spent). No render, no simulation, no new seed. Written on 2026-12-30 before any new number of this step was calculated.**

## 1. What is known

- `FACT` d5's value "size of the cube against the arm" is -0.25 (R1), -0.24 (R5), -0.25 / -0.23 / -0.26 % (R6). The arm is exact in the simulation. On ray-cast and made-up pictures the same program gives 0.00 +- 0.05 %.
- `FACT` In rendered pictures the sticker edges lie on average 0.06 to 0.10 px **outwards** of the calculated ones, and the error repeats at the same edge (R1, R5).
- `FACT` d5's value is one step from the finished fit, divided by the measured response of the edges (about 0.55). On made-up rigs a true -0.18 % reads as -0.25 %. So the size to be explained is **about -0.18 %**, that is 0.05 mm at the outer stickers (28.5 mm from the middle), or about 0.05 px.

## 2. Explanations and what each predicts

Measured at the **true** cameras and the **true** cube poses of the labels, so that no fit can hide or move anything. d = measured minus calculated edge, outward positive, in px.

| | Explanation | Prediction |
|---|---|---|
| **H1** | **Sides of the stickers.** The drawn stickers are boxes 0.2 mm thick; the calculated edge is the edge of their upper surface. On the edges that face the camera sideways the coloured side wall is seen too, and the coloured area ends at the **foot** of the wall. The ray caster of steps 18 to 22 paints flat stickers and has no walls | Let w be the shift (px) in the picture from the upper edge to the foot of the wall. d = r * w where the wall is seen (w > 0) and d = 0 where it is not (w < 0), with one factor r near the brightness of the wall over that of the top (0.5 to 1.3). It is there without sensor noise, with both edge finders, in all sets, with the same r. It makes every face look **deeper, not narrower**: the size error is in the depth of the faces, about 0.1 mm of 28.7. Put into made-up edges, it gives a size near the measured one without any factor fitted to the size |
| **H2** | **Real size of the drawing** differs from the nominal size (pitch, sticker, place of the stickers) | The scene file and the label places say so directly; d grows evenly with the distance from the middle of the face, equal on edges that face the camera and that do not |
| **H3** | **Blur, sampling, sensor** (blur 0.5 px, Bayer, rounding, offset) | d goes away or changes strongly without the sensor model; it depends on the width of sticker or border in px and on the colour, not on the side |
| **H4** | **Something beside the edge:** bright background or finger beyond the black rim | only outermost edges of a face; inner edges are free of it |
| **H5** | **Camera model** (middle of the pixel, focal length, lens) | a shift common to all edges of a picture, or growing from the middle of the **picture**; not tied to the cube |
| **H6** | **The fit itself** (one step, response, robust weights) | at the true cameras nothing is seen in d; a free fit of the size on made-up exact edges is wrong |
| **H7** | **Rounded edges, or cube drawn behind the stickers** (black parts) | would change only the black side of an edge, so d stays 0 for a black border wide enough |

What I expect, said beforehand: H1, from reading the scene code (`two_arm.py`, stickers as boxes) and the ray caster. The size of d and r have not been looked at.

## 3. How it is decided

1. Table of d by class: wall seen / not seen, inner / outer edge, colour, width; for every set; with and without the sensor model; with both finders (step 17, step 19).
2. One straight fit of d on: constant per camera, max(w, 0), min(w, 0), size within the face, depth of the face, outer edge. **H1 is called the cause (`FACT`)** if (a) the factor of max(w, 0) is between 0.5 and 1.3 in each of the five sets, (b) that of min(w, 0) is at most a quarter of it, (c) the same holds without noise and with the other finder,
   and (d) with the walls taken into account the size at the true cameras is at most a third of what it was, in every set. Otherwise the cause stays open, and what is left is named.
3. **What it costs:** the calibrations of R1, R5 and R6 are made again with and without the walls, with the same programs otherwise. Compared with the labels: place of every camera, along and across its line of sight; focal length; place of the cube seen by all four cameras, and by one camera alone along its line of sight.

## 4. Limits

- The repair, if there is one, is new code beside the old. d5 as counted (`585c3edc`) and all results of R1, R5 and R6 stay as they are. A checker with changed edges is **not** d5; whether it needs a new counted test is said in the result.
- These pictures are spent and no picture of a scored test. A factor for the brightness of the wall, if one is needed, is taken from R1 only and then used on R5 and R6 unchanged.
