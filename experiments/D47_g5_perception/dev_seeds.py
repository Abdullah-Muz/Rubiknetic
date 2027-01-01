"""D47 (DEVELOPMENT; 2026-12-31): which seeds of G5's development block 34722-34739 are still fresh. ``step18_render_plan.SEEDS`` names the whole block as "never rendered before"; that was true on 2026-12-22 and is not any more.
That file stays as it is, because R1, R5 and R6 ran with it. **A new picture test takes its seeds from here** and adds itself to USED before its first list of poses. No import, no picture."""
from __future__ import annotations

BLOCK = tuple(range(34722, 34740))
USED = {                                                                 # seed: what it was used for (pictures or a list of poses)
    34722: "R1, set A", 34726: "R1, set B", 34727: "trial picture of step 20 and of R5",
    34728: "lists of R1b (not run)", 34729: "lists of R1b (not run)", 34730: "lists of R1b (not run)", 34731: "lists of R1b (not run)",
    34732: "R5", 34736: "R6, setup 0", 34737: "R6, setup 1", 34738: "R6, setup 2", 34739: "rehearsal of R6"}
FREE = tuple(s for s in BLOCK if s not in USED)


def fresh(*seeds: int) -> tuple:
    """The seeds, if every one is in the block and unused; otherwise an error that says why."""
    for s in seeds:
        if s not in BLOCK:
            raise ValueError(f"seed {s} is outside the development block of G5")
        if s in USED:
            raise ValueError(f"seed {s} was used: {USED[s]}")
    if len(set(seeds)) != len(seeds):
        raise ValueError("a seed is named twice")
    return seeds
