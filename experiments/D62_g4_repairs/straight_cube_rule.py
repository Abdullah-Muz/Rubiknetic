"""D62: the fixed reading of the straight-cube test, second version (before any run, 2026-12-24; the first version is replaced after review 0247a6b4).

Every edited copy of a turn starts with the cube at x times its recorded crookedness: x = 0 straight, 0.5 half, -0.5 and -1 mirrored. The twist is a vector in arm A's axes. Fit over the edited copies
    twist(x) = push + x * crooked part
Share = the crooked part along the recorded twist, divided by the recorded twist. The recorded (unchanged) turn gives only direction and size; it is NOT in the fit, because it was picked for being large.
"""
from functools import lru_cache

import numpy as np
from scipy.stats import t as student


@lru_cache
def t975(dof: int) -> float:
    return float(student.ppf(0.975, dof))


DOSE = {"c5_sq": 0.0, "half": 0.5, "minus_half": -0.5, "mirror": -1.0}
LOW, HIGH, REST = 0.30, 0.70, 0.50            # share up to LOW: B; from HIGH: A; between: C. A also needs that at most REST of the recorded size is left with a straight cube


def fit(record, copies: dict) -> dict:
    """One turn. ``record``: twist vector of the unchanged turn; ``copies``: name -> twist vector. At least three copies, the straight one among them."""
    names = [n for n in DOSE if n in copies]
    if "c5_sq" not in names or len(names) < 3:
        raise ValueError("the straight copy and two others are needed")
    T, x = np.asarray(record, float), np.array([DOSE[n] for n in names])
    X, Y = np.stack([np.ones(len(x)), x], 1), np.array([copies[n] for n in names], float)
    B = np.linalg.lstsq(X, Y, rcond=None)[0]
    V = np.linalg.inv(X.T @ X)
    push, part = B
    return {"push": push, "crooked_part": part, "share": float(part @ T / (T @ T)), "push_share": float(push @ T / (T @ T)), "left_over": float(1 - (push + part) @ T / (T @ T)),
            "ss": float(((Y - X @ B) ** 2).sum()), "dof": 3 * (len(x) - 2), "var_share": float(V[1, 1] / (T @ T)), "var_push": float(V[0, 0]), "size": float(np.linalg.norm(T))}


def together(fits: list) -> dict:
    """The share over several turns, its 95 % range, and the letters that range touches. The scatter is measured from the copies themselves, pooled over the turns."""
    n, dof = len(fits), sum(f["dof"] for f in fits)
    s2 = sum(f["ss"] for f in fits) / dof
    share = float(np.mean([f["share"] for f in fits]))
    half = float(t975(dof) * np.sqrt(s2 * sum(f["var_share"] for f in fits)) / n)
    lo, hi = share - half, share + half
    left = float(np.sqrt(max(0.0, np.mean([f["push"] @ f["push"] - 3 * s2 * f["var_push"] for f in fits])) / np.mean([f["size"] ** 2 for f in fits])))
    letters = [k for k, touched in (("B", lo <= LOW), ("C", hi > LOW and lo < HIGH), ("A", hi >= HIGH)) if touched]
    if left > REST and "A" in letters:                                # much twist stays, in another direction or because the push is large
        letters = [k for k in letters if k != "A"] or ["C"]
    each = [f["share"] for f in fits]
    wide = float(t975(n - 1) * np.std(each, ddof=1) / np.sqrt(n)) if n > 1 else None
    return {"turns": n, "share": share, "range_95": [lo, hi], "range_95_if_the_turns_are_a_sample_of_all_large_half_turns": [share - wide, share + wide] if n > 1 else None, "scatter_deg": float(np.sqrt(s2)), "left_with_a_straight_cube": left, "each": each,
            "reading": letters[0] if len(letters) == 1 else " or ".join(letters)}
