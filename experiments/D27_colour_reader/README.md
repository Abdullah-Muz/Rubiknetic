# D27: colour reader prototype (UNSCORED; G5 preparation; pilot seeds 29800–29809; 2026-11-28)

**Why.** G5 needs the cube state from cameras. D21 picked a three-camera rig by *visibility*, measured with
segmentation renders. This study asks whether the rig's **RGB images** can be *read*. It is a prototype, not a G5
result. G5 is not started, no phase gate is affected, no frozen file was changed, and nothing here feeds a controller.

**Rule kept.** The estimator (`estimator.py`, `legality.py`) reads only:
- RGB pixels;
- the camera model;
- the cube's design (geometry and sticker colours);
- the nominal cube pose of the D18 layout (P-108).

Segmentation renders and geom ids are produced only in `render.py`, as **labels** (`labels/`). Only `evaluate.py`
reads them, after estimation, for scoring. `estimator.py` imports no MuJoCo and opens no label file.

## Method

### Rendering (`render.py`)

- **Scene:** the G2 two-arm scene with stickers and the environment on (`TA.STICKERS = TA.ENV = True`), set up by
  `trials.configure` with the seed's start draw: cube offset ±1 mm and layer misalignment ±1°.
- **Snapshots:**
  - **t0:** arm A holds, arm B open at its pre-grasp pose;
  - **approach:** arm B open at the grasp;
  - **after_U:** after one physical U move, with B open and rolled back.
- **Cameras:** D21's set with every camera ≥ 0.14 m above the table: (azimuth, elevation) = (60, −30), (270, +15),
  (240, −60), each 0.6 m from (0.5, 0, 0.30). Images are 640 × 480 RGB.
- **Scrambled start, done visually.** The frozen scene always builds a solved cube, and no frozen file was edited.
  So `render.py` re-colours the sticker geoms (`m.geom_rgba`) to show `random_scramble(20, seed)`. Stickers are visual
  only (P-110). The physical cubies start at home and the U move is physical. For every snapshot of every seed, the
  ground-truth facelets read from the sticker geom poses equalled the logical state (scramble, then U) (30/30).
- **Run time:** 217–450 s per seed, with other jobs sharing the CPU.

### Estimator (`estimator.py`), per snapshot

1. **Geometry.** Each sticker's frame at the nominal pose is projected with a pinhole model of the MuJoCo free camera.
   - Check (labels): on t0, projected centres are 0.4–0.6 px from the sticker centroids in the segmentation render
     when the cube is near nominal.
   - The renderer's `scene.camera` position is the stereo left eye (offset by ipd / 2 = 34 mm), so the model uses the
     centre camera.
   - Facelets with cos(view angle) ≥ 0.12 are sampled. This includes the grazing U and bottom (F) faces, which appear
     as strips 2–3 px tall.
2. **Sampling.** Each sample uses nearest-pixel reads:
   - a 7 × 7 patch inside the sticker, shrunk to stay ≥ 1 px inside its projected parallelogram (local projection
     Jacobian);
   - "ring" points in the black band between neighbouring stickers, at 8 and 11 mm from the sticker centre. Not at
     9.5 mm: there, the groove between rounded cubie edges shows the background at the silhouette.
3. **Sample gate (RGB only).** A sample is accepted if:
   - at least half of the patch is bright, so black fingertips are rejected;
   - the bright part is uniform in chromaticity;
   - the ring is mostly dark, i.e. the cube's black border is where it should be. A pad or robot part covering a
     sticker also covers its border.

   Grazing samples get looser limits and half weight.
4. **Colour model ("albedo", the default).** The feature is (r, g, log value), where r and g are intensity-normalised
   chromaticity. For each (camera, face) group, one light gain is fitted so that the design sticker colours, scaled
   and **clipped at 1**, explain the samples. Clipping matters because the top face is over-exposed (fitted gains
   1.6–2.0), which pushes orange toward yellow. A sample that no colour explains is discarded; this catches grey robot
   parts.
5. **Fusion and legality.**
   - Costs are summed over cameras.
   - The estimator then finds the **exact lowest-cost legal state**: nine of each colour, legal cubies, twist sum
     ≡ 0 (mod 3), flip sum even, and equal corner and edge parity.
   - Search: Murty's k-best assignments (scipy's Hungarian solver), completed by an exact orientation dynamic
     programme.
   - Then four rounds of per-group prototype adaptation.
6. **Confidence.**
   - For each of the 20 slots, the cheapest legal state that differs there is found; the state margin is the second
     best minus the best.
   - A facelet is **unsure** if a legal state within 3 cost units gives it another colour.
   - The **full state is reported only if margin ≥ 3**; otherwise the estimator abstains.
7. **Temporal fusion (`move_cost`).** The t0 and approach evidence is carried through the *commanded* U move and
   added to after_U. This assumes the move happened, so it is not a post-turn check.

### Legality code (`legality.py`)

Written in-house; no GPL code was used. `selftest.py` checks it on 200 reachable scrambles:
- the in-house check and `rubiknetic.cube_logic` both find every scramble legal;
- with exact (one-hot) costs, `resolve` returns the true state, also when 6 facelets are blanked;
- the in-house check flags twisted, flipped and parity-violating variants;
- a mirrored corner is rejected.

### Scoring (`evaluate.py`)

- Per-facelet accuracy and abstention.
- Full-state accuracy, abstention, and **confident-but-wrong** states, with an exact 95 % upper bound.
- Results broken down by face.
- An audit of accepted samples against the segmentation labels.
- A **placement bound** (labels only). A facelet is called "visible" if some camera shows ≥ 80 % of its sticker
  pixels. The bound asks: with perfect colours on the visible facelets, is the legal state unique?

### Development and held-out seeds

- The method and thresholds were developed while looking at seeds **29800–29801**.
- They were frozen before seeds **29802–29809** (held out) were scored.
- The held-out set is 8 seeds × 3 snapshots = **24 single-snapshot states**, plus 8 fused states.

## Results

### Frozen estimator (`results.json`, held out, n = 24 single-snapshot states)

| Metric | Value |
|---|---|
| States reported / correct / **confident-but-wrong** | 10 / 10 / **0** (95 % upper bound on the confident-wrong rate among reported: 0.26) |
| State abstention | 14/24 (58 %) |
| Best legal state correct, ignoring abstention | 15/24 |
| Facelet accuracy on reported (not unsure) facelets | **100 %** (facelet abstention 6.7 %) |
| Facelet accuracy of the best legal state, all 54 | 96.6 % |
| Raw per-facelet coverage / accuracy, no legality, ≥ 1 accepted sample | 76.5 % / 100 % |
| Accepted samples: nearest colour correct / sticker actually < 50 % visible | 1255/1302 (96.4 %) / 33 |
| Placement bound: states identifiable from visible facelets | 15/24 |
| Estimator time per snapshot (CPU) | 0.6 s |

- **Margin separation:** reported states had margins of 9.4–15. Every abstention had margin 0.0. On these images the
  threshold choice was not delicate.
- **Fused after_U** (held out): 4/8 reported, 4 correct, 0 wrong. This is the same as after_U alone.

### Post-hoc variant: pose refinement on (`results_posthoc_refine_pose.json`)

This variant is **not a clean held-out result**: the change was chosen after seeing held-out failures.

**Failure found** on held-out seeds 29803, 29804 and 29806 (labels, `FACT`):
- The cube sat about **1.5 mm off nominal along world x** at t0. This is inside G2's 3 mm t0 limit.
- The nominal projection error rose to 1.3–1.6 px (mean); grazing and edge samples were rejected.
- The frozen estimator abstained on 5 states that were identifiable.

**The fix** was already implemented but switched off: an RGB-only translation search, ±4 mm, that maximises sticker
brightness minus band darkness. On those seeds it found +1.25 to +2.0 mm in x, within 0.5 mm of a fit to the label
centroids. The error fell to about 0.4 px.

| Metric (held out, n = 24) | Frozen | Pose refinement on |
|---|---|---|
| Reported / correct / confident-wrong | 10 / 10 / 0 | **15 / 15 / 0** (95 % upper bound 0.18) |
| States identifiable by the placement bound | 15 | 15 |
| Facelet accuracy, reported / abstention | 100 % / 6.7 % | 100 % / 3.0 % |
| Facelet accuracy, best legal, all 54 | 96.6 % | 99.3 % |
| Visible stickers rejected (≥ 95 % visible) | 79 | 1 |
| Time per snapshot | 0.6 s | 2.1 s |

With pose refinement, the estimator **reached the placement bound**. It reported every state that is identifiable from
the visible facelets, all of them correctly. Every abstention was on a state that the rig cannot determine.

### Ablation: the task's baseline colour model (`results_centres_ablation.json`)

This is the "centres" colour model: chromaticity prototypes from the accepted centre stickers. The R and L centres are
always under the fingertips, so their colours fell back to the design values.

- 7/24 reported, all correct, 0 confident-wrong.
- Raw facelet accuracy 98.2 %. On the over-exposed top face it fell to 91.5 % (orange read as yellow).
- Nearest-colour accuracy of accepted samples: 92.0 %.

### By face (held out, frozen; faces in the cube frame, where they point at t0)

| Face | Best-legal accuracy | Raw coverage | Unsure | Placement visible |
|---|---|---|---|---|
| U (toward arm B; grazing from camera 3) | 94.9 % | 82.9 % | 6.9 % | 100 % |
| R (gripped, +y) | 99.5 % | 71.8 % | 5.6 % | 62 % |
| F (bottom; grazing from camera 2) | 100 % | 98.6 % | 0.5 % | 100 % |
| **D (toward arm A)** | **89.8 %** | **50.5 %** | **14.8 %** | **55.6 %** |
| L (gripped, −y) | 95.4 % | 55.6 % | 12.5 % | 52.8 % |
| B (top) | 100 % | 100 % | 0 % | 100 % |

- With pose refinement: D 97.2 %, L 98.6 %, every other face 100 %.
- The gripped sides and **the D face (arm A's gripper body)** are the worst. The D face had no D21 visibility
  problem, because D21 scored faces by a pixel fraction.

## Reading

- `FACT`: no reported state was wrong in any variant:
  - frozen: 0/10 held out (0/13 with development);
  - pose refinement: 0/15 (0/18);
  - centres ablation: 0/7.

  Wrong best-legal guesses happened only at margin 0 and were withheld.
- `FACT`: **the D21 rig cannot always determine the state at a single instant.** In 9/24 held-out states (and in
  development seed 29800), the facelets visible to the three cameras leave 4–5 facelets ambiguous, even with perfect
  colours. These are edges near arm A's grip: the DL edge was fully hidden, and the DF/FL edges were partly hidden.

  A U turn does not move those cubies, so temporal fusion across the U move did not help (fused = after_U).
- `INFERENCE`: the remaining ambiguity comes from the placement and grasp, not from colour. Possible remedies:
  - a fourth camera aimed at the D face and the arm-A side, below the cube;
  - reading the state before arm A's grasp;
  - accumulating evidence across regrasps (G4).

  Each is a design choice for the user.
- `INFERENCE`: grazing faces (U from camera 3 and F from camera 2, cos ≈ 0.2) were readable once:
  - the patch was shrunk to the projected strip;
  - the band test avoided the cubie groove;
  - the cube's millimetre-level pose error was corrected.

  D21's visibility fraction does not show how marginal these views are.
- `INFERENCE`: on these renders, the colour model must handle **saturation** (the over-exposed top face). Plain
  chromaticity nearest-neighbour to the centres confuses orange and yellow there.
- `INFERENCE`: millimetre-level cube offsets in arm A's grip are enough to break nominal-pose sampling. A pose
  refinement (or a measured cube pose) should be part of any G5 reader.

## Limitations

- **Idealised renders:**
  - one fixed lighting setup and no lighting variation;
  - no noise, blur or lens distortion;
  - sticker colours exactly equal to the design colours, which the albedo model uses (an `ASSUMPTION` standing in for
    a colour calibration);
  - no domain randomisation.

  Per the literature note, results on one render setting say little about robustness. Phase 5 task 6 requires
  held-out lighting and materials.
- **Small sample:**
  - 10 seeds, 3 snapshots each, highly correlated within a seed;
  - one move type (U) and the G2 grasp only;
  - n = 24 held-out states gives a wide confident-wrong bound (0.18–0.26).
- **Visual scramble.** Re-coloured stickers on a physically solved cube. The rendering is identical to a physically
  scrambled cube, but cubie poses and the physics are those of a solved cube.
- **Pose model:**
  - the nominal pose (or a translation-only refinement) is used;
  - core rotation in the grip and the turned layer's residual misalignment (≤ 4°) are not estimated;
  - snapshots during a turn are not handled.
- **Temporal fusion** assumes the commanded move succeeded. A post-turn verification (hypotheses such as no turn or
  ±90°) is not implemented.
- **Development set.** The method and thresholds were tuned on two development seeds. The pose-refinement result is
  post-hoc.
- **Placement bound.** The 80 % visible-pixel threshold is a convention, not a measured readability limit.

## Files

| File | Content |
|---|---|
| `common.py` | Cameras, facelet indexing, nominal geometry, PNG writer |
| `render.py` | Simulation and rendering; `images/` (estimator input) and `labels/` (truth) |
| `estimator.py` | RGB-only reader |
| `legality.py` | Legality check and exact constrained resolution |
| `selftest.py` | Legality check against `cube_logic` |
| `evaluate.py` | Scoring and placement bound |
| `results.json` | Frozen estimator |
| `results_posthoc_refine_pose.json` | Post-hoc variant |
| `results_centres_ablation.json` | Centres ablation |
| `png/` | Seed 29800 renders, for inspection |

**Reproduce (WSL, repo root):**

```
MUJOCO_GL=egl ~/.venvs/rubiknetic/bin/python experiments/D27_colour_reader/render.py --seeds 29800-29809  # ~1 h
~/.venvs/rubiknetic/bin/python experiments/D27_colour_reader/selftest.py
~/.venvs/rubiknetic/bin/python experiments/D27_colour_reader/evaluate.py
~/.venvs/rubiknetic/bin/python experiments/D27_colour_reader/evaluate.py --refine-pose --out results_posthoc_refine_pose.json
~/.venvs/rubiknetic/bin/python experiments/D27_colour_reader/evaluate.py --colour-model centres --out results_centres_ablation.json
```

## Repository note (main session, 2026-11-28)
The RGB input arrays in `images/` (about 6.4 MB) are not committed (`.gitignore`); `render.py` regenerates them
deterministically from the seeds. The labels, the seed-29800 PNG renders and all results files are committed.
