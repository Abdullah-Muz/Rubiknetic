# D50: G4 tour GIFs (UNSCORED; rendering only)

`make_tour_gif.py` re-simulates one passing PR2 pilot tour with the current code and films it:
`record` (simulate and copy poses; physics untouched), `frames` (render saved poses; no simulation), `encode` (Pillow).

- Tour (since 2026-12-20): **PR2 s28158, c1 hold**, moves R' L D2 L' U R', 30 operations = 18 handoffs (9 b_receive,
  9 a_receive), 6 carries, 6 turns; plan `experiments/D28_g4_planner/results/compiled/pilot_r2/seq_528158.json`
  (SHA-256 541c24c6...f771a0, equal to the PR2 record's `plan_sha256`; `record` refuses another file).
  Until 2026-12-19 it was D10 s28146 (straddle); switched because round 3 is c1 only (P-208).
- Why s28158 (FACT, committed PR2 records `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s2815{2,4,6,8}.json`
  and `experiments/D36_pilot_report/results/pr2_pilot_final.md`, read-only): all four c1 tours passed
  (verdict code pass, state matches, no safe stop). s28152: 26 ops, 14 handoffs, 6 carries; s28154: 27 ops, 16
  handoffs, 5 carries; s28156: 25 ops, 14 handoffs, 5 carries; **s28158: 30 ops, 18 handoffs, 6 carries** (the most
  of both, at the 30-op limit; D8 handoff pose max 0.121 mm / 0.592 deg; 598.2 s simulated in PR2).
- Seeds: PR2 has ended (run state COMPLETE), so a completed PR2 tour may be filmed; the re-run writes nothing under
  `pilot_r2/` and is not a PR2 record. Refused: 28161-28199 (unrun compile draws and fresh seeds, round-3 seeds
  28163-28172 among them).
- The plan is committed (420fdef, an ancestor of this branch), so it is present in this worktree; REPO is the worktree root
  (`Path(__file__).parents[2]`), so no copy or link is needed. The git-ignored robot model
  (`third_party_cad/`) and magnet table (`experiments/D8_alignment/results/tables/`) must be present (copies exist).
- `encode` also requires the re-run's moves to equal the PR2 record's (`EXPECTED_MOVES`) before writing to
  `docs/media/`. The re-run is not claimed to be bit-identical to the PR2 record (default tour settings, not run.py).
- Stickers and room are switched back on after `trials.configure` (visual only; P-112: identical final qpos).
- GIFs go to `docs/media/` only if the re-run is a full tour that passes (state matches, no safe stop); otherwise to
  `test_gifs/` (git-ignored by the generic `*.gif` rule).

## Test 2026-12-19 (first handoff only, `--stop-after 1`)
- Run 3 (stickers on): 469 poses over 32.8 s simulated, 6 min 53 s wall, peak RSS 0.68 GB; first handoff completed,
  state matches, no safe stop. Wide 30 frames, close-up 78 frames; test GIFs 0.55 MB and 0.83 MB.
- Runs 1-2 found two script errors (missing output folder; stickers off), both fixed.

The 2026-12-19 test above used the D10 tour s28146; it was not repeated for s28158 (no new renders).
Fixed 2026-12-20: `encode` joined the `moves` string character by character for the wide caption (`seq_tour.run`
returns a string, not a list), which also affects the 2026-12-19 test GIFs' top caption.

## When to run the full tour
After the PR2 pilot ends (one MuJoCo job at a time; `tools/after_pilot_queue.sh` jobs gif_record / gif_frames on
branch `g4-pr2-rca` call `record --out` / `frames --out` without a plan argument, so they pick up s28158).
Timing (INFERENCE from the PR2 record of s28158: 598.2 s simulated, 12473 s wall at RTF 0.048 under load 6.9; RTF
0.07 unloaded): `record` about 2.5-3.5 h, then `frames` and `encode` (minutes). Wide: 598.2 / 1.12 = about 535 frames
(+13 held) at 70 ms, about 38 s of GIF at 16x. Close-up: the first full handoff (H1-H6; s28158 op 1, after a carry at
op 0) and the first layer turn (R', op 5), 2x. Camera: unchanged; the c1 hold changes only B's insertion depth
(14 mm), so the handoff stays in the same place (ASSUMPTION; check the first frames after `frames`).
