# D50: G4 tour GIFs (UNSCORED; rendering only)

`make_tour_gif.py` re-simulates one passing development tour with the current code and films it:
`record` (simulate and copy poses; physics untouched), `frames` (render saved poses; no simulation), `encode` (Pillow).

- Tour: D10 tour s28146 (straddle hold, moves F' B R B2 R2 F2, 30 operations, 8 carries; passed in D10). D10 seeds are
  development data under P-193. PR2 seeds 28151-28199 are refused.
- Stickers and room are switched back on after `trials.configure` (visual only; P-112: identical final qpos).
- GIFs go to `docs/media/` only if the re-run is a full tour that passes (state matches, no safe stop); otherwise to
  `test_gifs/` (git-ignored by the generic `*.gif` rule).

## Test 2026-12-19 (first handoff only, `--stop-after 1`)
- Run 3 (stickers on): 469 poses over 32.8 s simulated, 6 min 53 s wall, peak RSS 0.68 GB; first handoff completed,
  state matches, no safe stop. Wide 30 frames, close-up 78 frames; test GIFs 0.55 MB and 0.83 MB.
- Runs 1-2 found two script errors (missing output folder; stickers off), both fixed.

## When to run the full tour
After the PR2 pilot ends (one MuJoCo job at a time): `record` about 2.5-3 h, then `frames` and `encode` (minutes).
Estimate for the full tour: about 600 s simulated, about 550 wide frames (16x, about 40 s) and the first handoff + turn
close-up (2x).
