# README snippet for the G4 tour GIFs (draft; paste only after the GIFs exist and the re-run passed)

**Status: `PROPOSAL` text, not applied.** Written on branch `g4-tour-gif` on 2026-12-19. Nothing was rendered or
simulated for it; the two GIFs below do **not** exist yet. `make_tour_gif.py encode` writes them to `docs/media/` only
if the full re-run of the tour passes (state matches the cube-state oracle, no safe stop); otherwise to `test_gifs/`.
Labels as `CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## What the GIFs show (`FACT`, from `README.md` and `make_tour_gif.py` in this folder)

- One G4 **development** tour, re-simulated with the code at the recording commit: D10 seed **s28146**, straddle
  hold, moves **F′ B R B2 R2 F2**, 30 operations including 8 carries, magnets on, default tour settings. It passed in
  the D10 pilot (one of the 2/6 that did); D10 seeds are development data (P-193), so this is **not a scored result**
  and not a held-out seed. No PR2 or scored seed is used (the script refuses 28151-28199).
- `g4_tour_two_arms.gif` ("wide"): the whole tour, one frame per 1.12 s simulated, shown 70 ms per frame, **16×
  speed**; each frame captioned with simulated time and the current operation.
- `g4_handoff_and_turn_closeup.gif` ("close"): the first full handoff (phases H1-H6) and then the first layer turn,
  one frame per 0.14 s simulated, **2× speed**.
- Stickers and the room are visual only (no mass, no collision; P-112 found identical final joint positions with and
  without them).

## Before pasting (checklist)

1. `docs/media/g4_tour_two_arms.gif` and `docs/media/g4_handoff_and_turn_closeup.gif` exist, written by `encode`
   (not copied from `test_gifs/`).
2. The `record` run's summary says the tour completed, final state matches the expected state, no safe stop.
3. Fill the ⟦FILL⟧ markers below from the `record` summary and the `encode` printout (commit, simulated duration,
   GIF size); delete this file's other sections if desired.
4. Check the GIF sizes (`encode` prints MB). `INFERENCE` from the 2026-12-19 first-handoff test (wide 30 frames
   0.55 MB, close-up 78 frames 0.83 MB): about 550 wide frames could reach roughly 8-10 MB; if so, consider linking
   the wide GIF instead of embedding it, or a smaller width.
5. Update the README's "Current status" date and the G4 bullet only with what the decision log records; the GIF adds
   no claim.

## Snippet A: hero block (paste inside the top `<div align="center">`, below the existing G2 caption)

```markdown
<img src="docs/media/g4_tour_two_arms.gif" alt="Two simulated xArm7 arms pass a Rubik's cube back and forth and turn its layers by fingertip contact through a six-move development tour" width="480">

<sub>MuJoCo simulation, 16× speed: a G4 <b>development</b> tour (unscored; not a pre-registered or held-out result).
Two xArm7 arms hand the free-core cube between them and turn six layers, F′ B R B2 R2 F2, by contact only; 30
operations, magnets on, seed 28146 (development data), re-simulated at commit ⟦FILL: short commit⟧ (⟦FILL: simulated
seconds⟧ s simulated). Close-up of one handoff and one turn at 2× speed:
<a href="docs/media/g4_handoff_and_turn_closeup.gif">g4_handoff_and_turn_closeup.gif</a>.</sub>
```

## Snippet B: in "Current status", Phase 4 (alternative to A; one bullet after the D28 bullet)

```markdown
- Media (simulation, unscored development tour, not a G4 result):
  [whole tour, 16× speed](docs/media/g4_tour_two_arms.gif) and
  [one handoff and one layer turn, 2× speed](docs/media/g4_handoff_and_turn_closeup.gif).
  Seed 28146 (D10 development data, straddle hold), moves F′ B R B2 R2 F2, 30 operations, magnets on; re-simulated at
  ⟦FILL: short commit⟧; the re-run passed (final state matches the independent cube-state oracle, no safe stop).
```

`PROPOSAL`: use B (in the status section, where the unscored label sits next to the G4 status) and keep the G2 GIF as
the only hero image until a scored G4 result exists; A is given in case the user prefers a second hero image.

## Caption rules followed

- "simulation" and "MuJoCo" in every caption (README line 89: "Everything below is simulation only").
- "development tour", "unscored", "not a G4 result": the G4 pre-registration is a draft, not in force.
- Seed, moves, hold, speed and commit stated so the clip can be reproduced
  (`make_tour_gif.py record` / `frames` / `encode`).
- No success-rate wording: one passing tour shows feasibility of that tour only.
