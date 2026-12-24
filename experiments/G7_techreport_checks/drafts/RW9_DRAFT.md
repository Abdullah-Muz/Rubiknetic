# RW9: G4 limits 19 to 29 and corrections (DRAFT, not in force)

**`PROPOSAL`, 2026-12-24. Not on `g4-freeze-r3`, not applied, not approved, not yet reviewed as a file.** It changes one file only, `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`. What each limit rests on: `docs/G4_LIMITS_FOUND_AFTER_PR3.md`.

| | |
|---|---|
| File | `RW9_prereg_limits_19_to_29.patch`, +77/-16 lines |
| SHA-256 | `15c27bc4059f0c46d23cd5a4d4c853167c8ad4b058f4e1300d6470ecb9637c4d` |
| Starts from | the candidate after series S and RW8, blob `a53712b2` |
| Made by | `build_rw9_draft.py` in this folder: it stops if an old text is not there exactly once |
| Open marks in it | `⟦FILL: joint range and speed row⟧`, `⟦FILL: number of carries and tours with arm A's joint 2 above 116°⟧`. `fill_check.py` stops the freeze while they are left |
| Order | after RW8, before the hand edits P1 to P13 |

**Proof** (`FACT`, 2026-12-24, git only, in a temporary index; base: the candidate after the series, blob `17ff6ac8`; the other patches from `g4-freeze-r3` `acacdb5f`; each with `git apply --cached`):

| Order | Result | Blob of the candidate |
|---|---|---|
| RW8, RW9, RW7 | all apply | `e2f68362` |
| RW4A, RW7, RW8, RW9 | all apply | `f2f304f9` |
| RW4A, RW8, RW9, RW7 | all apply | `f2f304f9`, the same |
| RW4B (value not filled), RW7, RW8, RW9 | all apply | `54e2d3ec` |
| RW9 without RW8 | refused, as it should be | - |

**Not checked:** the hand edits P1 to P13 on top of it; `fill_check.py` and the freeze tests with it; whether the user's answers change limits 19, 20 or 25.
