"""D62: the fixed reading of the straight-cube test (before any run, 2026-12-24). Means over the three large turns, in degrees."""
LOW, GAP, HIGH = 0.75, 0.40, 1.00            # reading A: mean straight <= LOW and mirrored - straight >= GAP; reading B: mean straight >= HIGH or the gap <= 0.1 with mean straight > LOW


def reading(straight: float, mirrored: float) -> str:
    if straight <= LOW and mirrored - straight >= GAP:
        return "A"
    if straight >= HIGH or (straight > LOW and mirrored - straight <= 0.10):
        return "B"
    return "C"
