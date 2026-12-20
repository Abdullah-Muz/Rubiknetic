# D47 step 15a protocol: faster FK occlusion test, outputs bit-identical (ENGINEERING; UNSCORED)

Written, committed and pushed on 2026-12-20 BEFORE any step-15a code change, check or timing run (`PROPOSAL`).
Register item R04 (`G5_OPEN_DECISIONS.md`), plan in `G5_STATUS_2026-12-20.md` section 4. No render, no new image,
no MuJoCo stepping (FK evaluation and model loading only, as the existing harnesses do), no estimator setting change.

## A1 What changes

Only `src/rubiknetic/perception/occlusion.py`, function `_tri_occluded` (mesh silhouettes; 93 % of a cold estimate,
measured 13.0 of 14.0 s on battery case B00 at `af2ddc5` while writing this protocol). `occluded`'s interface, the
point-set hull path (`footprints`, `inside_convex`, `_in_polys` itself), `mask_image` and every estimator setting are
unchanged. The implementation at `af2ddc5` is kept verbatim in the module as `_tri_occluded_ref` (the reference for
the checks below; not called by the estimator).

Method: the old code evaluates every (query point, triangle) pair on dense (N, t, 4, 2) arrays. The new code
1. keeps the old prelude (projection, near-plane clipping, triangle pre-selection `sel`) unchanged;
2. selects candidate pairs by the triangle's pixel bounding box grown by `margin + 1 px` (a point outside it is
   farther than the margin from the polygon, so the old test is False there); triangles that are thin
   (area > 1e-6 px^2 and area / longest edge < 0.01 px) skip this pre-selection and are evaluated on every point;
3. evaluates the old expressions, operation for operation (same per-triangle quantities computed on the same
   triangle arrays, then gathered per pair), only on the candidate pairs, and the perspective depth only on the pairs
   found inside.
Expected outputs: identical booleans by construction (`INFERENCE`; it relies on element-wise IEEE arithmetic being
layout-independent; checked for `einsum` vs explicit products on numpy 2.5.4 in WSL while writing this protocol: equal
on 3.15 M random pairs). The checks below decide, not the argument.

## A2 Bit-identity checks (acceptance; one differing element anywhere = FAIL)

- **C1, call level, every committed case.** The step-14 pipeline (`evaluate_noise.py`, rule N0-N6,
  `D47_PIPELINE=step14`) run on its full material at level `none`, i.e. every committed image set as rendered:
  - part A: step-9 battery, step-10 view 2, fusion and controls N1-N3;
  - part R: the real-pose handoff;
  - part X: tuned, step 5 A/B/C, step 6 F/G, step 7 F/M, step 8, including the layer rows.
  Every `_tri_occluded` call is evaluated by both `_tri_occluded_ref` and the new code. The check requires equal
  shape and dtype and `np.array_equal` for each call; the count of calls and of differing calls is reported. The
  existing in-process occlusion memo stays in place, so each unique `occluded` input is checked once. Equal mesh
  results imply equal `occluded` results, because the rest of `occluded` is unchanged.
- **C2, end to end, every level.** The complete step-14 re-check is re-run with the new code: parts A, R, X, each
  in the level shards none,low / nominal / pessimistic / stress, the same 12 shards as committed. Outputs are written
  to a scratch folder; committed files are not overwritten. Each shard's result must equal the committed
  `results_noise14_<part>_<shard>.json` in every field except `wall_s` and `rss_mb_max`. JSON equality covers rows,
  layer rows, `n_estimates`, AE flips, cfg, runs and pixel formats: 2,418 estimates.
- **C3, unit tests (pure numpy, in `tests/`).** Reference vs new on:
  - random meshes and points;
  - points exactly on edges and vertices, and at exactly the margin distance;
  - degenerate triangles (area ≤ 1e-6), thin slivers, near-plane-clipped triangles;
  - margin 0 and 3;
  - empty inputs.
  All perception tests (187 before this step) must still pass.

If C1, C2 or C3 fails, the change is not adopted. The failure is reported as a negative result with the first
differing case, and no tolerance is introduced.

## A3 Timing (reported; no pass line)

Machine and settings: WSL Ubuntu-24.04, one Python process, `OMP_NUM_THREADS=1`. The numpy version and `loadavg`
are logged at start and end.

- **T1, per call.** In the C1 run, every `_tri_occluded` call is timed for both implementations in the same process
  on identical inputs, with the order alternating per call. Reported: total and median `perf_counter` seconds, ref
  vs new, and the ratio of totals.
- **T2, cold estimate.** Battery case B00 (AE on, step-9 config + ALIAS10, memo off), estimated 3 times with each
  implementation, interleaved. Reported: median wall and `process_time`, and the occlusion share.
- **T3, re-check wall.** The wall time of each C2 shard vs the committed step-14 `wall_s` (171 min in total), with
  `loadavg`. This comparison is confounded by machine load; T1 and T2 are the controlled measures.

The status note's expectation (S2 about 1 h instead of 2.2-2.4 h) is an `INFERENCE`. It is re-stated from T2 and T3
only as an estimate.

## A4 Rules

- One process at a time, peak RSS below 1.5 GB; `free -g` must show at least 5 GB available before each start.
- Nothing under any signed-off gate's FROZEN_PATHS.
- Results go to `results_step15a_*.json` and `step15a_*.log` in this folder, and to a new README section "Step 15a".
- The step-14 result files are read only.
