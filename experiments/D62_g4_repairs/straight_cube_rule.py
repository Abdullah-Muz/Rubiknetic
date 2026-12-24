"""D62: the fixed reading of the straight-cube test, third version (before any run, 2026-12-24; ranges set by the scored risk after review f2a0d70d).

Every edited copy of a turn starts with the cube at x times its recorded crookedness: x = 0 straight, 0.5 half, -0.5 and -1 mirrored. The twist is a vector in arm A's axes. Fit over the edited copies
    twist(x) = push + x * crooked part
Share = the crooked part along the recorded twist, divided by the recorded twist. The recorded (unchanged) turn gives only direction and size; it is NOT in the fit, because it was picked for being large.

Letters, for repair P (press the cube straight) only:
  A  reason to try P       the whole 95 % range of the share is at WORTH or above, and the straight copies are smaller than the record by at least SEEN
  B  no reason for P       the whole range is at NOTHING or below, and the straight copies are smaller by less than WORTH
  C  open                  everything else. If only the second condition fails, share and straight copy disagree; the reading says so
The borders come from ``risk``: what a share would do to the scored run.
"""
from functools import lru_cache

import numpy as np
from scipy.stats import t as student


@lru_cache
def t975(dof: int) -> float:
    return float(student.ppf(0.975, dof))


DOSE = {"c5_sq": 0.0, "half": 0.5, "minus_half": -0.5, "mirror": -1.0}
NOTHING, WORTH, SEEN = 0.10, 0.15, 0.10

# 105 one-layer turns of D10, PR2 and PR3 (twist in degrees), and the 20 clean scored tours; worked out again from the records by choose_turns.py and compared by a test
TURNS = {"half": 32, "quarter": 88}
MEAN_SQUARE = {"half": 0.943, "quarter": 0.471}
WEIBULL = {"half": (1.705, 0.934), "quarter": (1.912, 0.68)}          # shape, scale
LIMIT = 2.0


def risk(share: float) -> dict:
    """Chance that at least one of the 20 clean scored tours has a turn above 2.0 degrees, if a straight cube takes ``share`` off the MEAN SQUARE of every half turn. Quarter turns stay as they are.
    Why the mean square: if push and crooked part are independent, the share measured on turns picked for being large is their share of the mean square (in the mean). ``ASSUMPTION``: pressing makes the
    cube perfectly straight and does no harm; the tails have these shapes."""
    left = {"half": max(1e-9, 1 - min(1.0, max(0.0, share))), "quarter": 1.0}
    ray = np.prod([(1 - np.exp(-LIMIT ** 2 / (MEAN_SQUARE[k] * left[k]))) ** TURNS[k] for k in TURNS])
    wei = np.prod([(1 - np.exp(-(LIMIT / (WEIBULL[k][1] * np.sqrt(left[k]))) ** WEIBULL[k][0])) ** TURNS[k] for k in TURNS])
    return {"Rayleigh": round(float(1 - ray), 3), "Weibull": round(float(1 - wei), 3)}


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
            "ss": float(((Y - X @ B) ** 2).sum()), "dof": 3 * (len(x) - 2), "var_share": float(V[1, 1] / (T @ T)), "var_push": float(V[0, 0]), "size": float(np.linalg.norm(T)), "straight": float(np.linalg.norm(copies["c5_sq"]))}


def together(fits: list, with_risk: bool = True) -> dict:
    """The share over several turns with its 95 % range, the straight copies' own fall in size, and the letter. The scatter is measured from the copies themselves, pooled over the turns."""
    n, dof = len(fits), sum(f["dof"] for f in fits)
    s2 = sum(f["ss"] for f in fits) / dof
    share = float(np.mean([f["share"] for f in fits]))
    half = float(t975(dof) * np.sqrt(s2 * sum(f["var_share"] for f in fits)) / n)
    lo, hi = share - half, share + half
    # size of the straight copies against the records (root mean squares; what the scatter alone adds to a size is taken off)
    fall = 1 - float(np.sqrt(max(0.0, np.mean([f["straight"] ** 2 for f in fits]) - 3 * s2) / np.mean([f["size"] ** 2 for f in fits])))
    letter, note = "C", "open: the range is too wide or lies between the borders"
    if lo >= WORTH:
        letter, note = ("A", "reason to try P") if fall >= SEEN else ("C", "open: share and straight copy disagree; the share is large, but the straight cube twists about as much")
    elif hi <= NOTHING:
        letter, note = ("B", "no reason for P") if fall < WORTH else ("C", "open: share and straight copy disagree; no share along the line, but the straight cube twists clearly less")
    each = [f["share"] for f in fits]
    wide = float(t975(n - 1) * np.std(each, ddof=1) / np.sqrt(n)) if n > 1 else None
    return {"turns": n, "share": share, "range_95": [lo, hi], "fall_of_the_straight_copies": fall, "each_share": each, "each_straight_against_record_deg": [[f["straight"], f["size"]] for f in fits],
            "scatter_deg": float(np.sqrt(s2)), "reading": letter, "in_words": note,
            **({"scored_risk_now": risk(0.0), "scored_risk_at_share": risk(share), "scored_risk_at_the_ends_of_the_range": [risk(lo), risk(hi)]} if with_risk else {}),
            "range_95_if_the_turns_are_a_sample_of_all_large_half_turns": [share - wide, share + wide] if n > 1 else None}
