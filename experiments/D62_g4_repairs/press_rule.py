"""D62, pressing (P), design version 3: the fixed rules as code, written before any run (PROPOSAL; UNSCORED; 2026-12-24). No MuJoCo, no file is read or written here.

All twists are vectors in arm A's axes, degrees: x across A's pads, y A's pad normal, z A's approach direction.
"""
from __future__ import annotations

import numpy as np

# ---- limits (page, sections 4 to 6) -------------------------------------------------------------------------------------------------------------------
G_WANTED = 0.25                  # part of the half turns' mean square that must go away: the estimated risk is at least halved
QUARTER_WORSE = 1.25             # the quarter turns' mean square with P may be at most this times the one without
TURN_MAX, PRESS_MAX = 2.0, 2.0   # degrees: a turn (G4's own limit, unchanged) and the twist of the pressing itself
SHIFT_MAX = 1.0                  # mm, one pressing, cube in arm A's grip
STRAIGHTENS = 0.5                # settings: the chosen cell leaves at most this part of the crookedness (root mean square, reached axes)
TIE = 0.05                       # degrees: cells this close to the best count as equal
CAP_H, SLOW = 60.0, 20.0         # machine-hours; seconds of computing per simulated second that a job is reckoned with before it may start
REACHED = {"+x": (1, 2), "+y": (0, 1), "-y": (0, 1)}      # the axes about which B, coming from +x, can straighten the cube (press geometry)
CELLS = [(f, e) for f in (4.0, 8.0, 16.0) for e in (0.5, 1.0)]                    # holding force of arm A (N per pad), push beyond contact (mm)


def left(side: str, crooked) -> float:
    """Crookedness about the axes that the pressing reaches on this side. Replaces D57's check A4-1, which asked for the pad normal and the approach axis on every side."""
    return float(np.linalg.norm(np.asarray(crooked, float)[list(REACHED[side])]))


def faults(p: dict) -> list[str]:
    """One pressing (and the turn after it, if made). Every entry is a hard stop outside the choice of settings; inside it, the cell is out. A missing value is a fault, not a pass."""
    out = []
    for k, limit, word in (("press_deg", PRESS_MAX, "the pressing turned the cube by more than 2.0 degrees"), ("shift_mm", SHIFT_MAX, "the cube moved more than 1.0 mm in arm A's grip")):
        v = p.get(k)
        if not isinstance(v, (int, float)) or not np.isfinite(v):
            out.append(f"{k} missing")
        elif v > limit:
            out.append(word)
    if p.get("phase_failures") != []:                          # list from criteria.py's own check of the phases: support, contacts, depth between the pieces
        out.append("phase check: " + (", ".join(map(str, p["phase_failures"])) if p.get("phase_failures") else "missing"))
    if "turn_deg" in p:
        v = p["turn_deg"]
        if not isinstance(v, (int, float)) or not np.isfinite(v):
            out.append("turn_deg missing")
        elif v > TURN_MAX:
            out.append("a turn above 2.0 degrees")
        if p.get("turn_failures") != []:                       # the turn's other limits (G4 5.2), those that the same turn did not fail without P
            out.append("turn check: " + (", ".join(map(str, p["turn_failures"])) if p.get("turn_failures") else "missing"))
    return out


def choose(rows: list) -> dict:
    """The settings. ``rows``: one per cell and place: {"cell", "side", "before", "after", "press_deg", "shift_mm", "phase_failures"}. The one with the straightest cube among the cells without any fault;
    among equals the larger holding force (a drop is the worst result), then the smaller push. No cell straightens enough: P does not press straight, the work ends."""
    out, places = {}, {}
    for c in CELLS:
        R = [r for r in rows if tuple(r["cell"]) == c]
        places[c] = sorted(r["place"] for r in R)
        rms = lambda k: float(np.sqrt(np.mean([left(r["side"], r[k]) ** 2 for r in R])))  # noqa: E731
        why = sorted({w for r in R for w in faults(r)})
        out[c] = {"places": len(R), "before": rms("before") if R else None, "after": rms("after") if R else None, "out": why}
    if len({tuple(v) for v in places.values()}) != 1 or not places[CELLS[0]]:
        return {"cells": out, "chosen": None, "word": "INCOMPLETE"}
    good = {c: v for c, v in out.items() if not v["out"] and v["after"] <= STRAIGHTENS * v["before"]}
    if not good:
        return {"cells": out, "chosen": None, "word": "STOP: no setting presses the cube straight without a fault"}
    best = min(v["after"] for v in good.values())
    return {"cells": out, "chosen": min((c for c in good if good[c]["after"] <= best + TIE), key=lambda c: (-c[0], c[1])), "word": "CHOSEN"}


def gone(tours: list, resamples: int = 4000, seed: int = 886010) -> tuple:
    """G: the part of the mean square that goes away with P, with its 95 % range from drawing whole tours. ``tours``: per tour a list of (without, with) in degrees; tours without such a turn do not enter."""
    A = np.array([[sum(a * a for a, _ in t), sum(b * b for _, b in t)] for t in tours if t], float)
    est = 1 - A[:, 1].sum() / A[:, 0].sum()
    pick = A[np.random.default_rng(seed).integers(0, len(A), (resamples, len(A)))].sum(1)
    return float(est), *map(float, np.percentile(1 - pick[:, 1] / np.maximum(pick[:, 0], 1e-12), [2.5, 97.5]))


def verdict(half: list, quarter: list, stops: list, last: bool, resamples: int = 4000) -> dict:
    """``half``, ``quarter``: tours as in ``gone``. ``last``: all planned tours are in (False: the look after the first six, or the hours ran out). Exactly one word."""
    out = {"stops": sorted(stops)}
    if stops:
        return {**out, "word": "STOP"}
    if not any(half):
        return {**out, "word": "NOT DECIDED"}
    est, lo, hi = gone(half, resamples)
    out.update(G=est, range_95=[lo, hi])
    if any(quarter):
        out["quarter_turns_with_over_without"] = 1 - gone(quarter, 1)[0]
    worse = out.get("quarter_turns_with_over_without", 0.0) > QUARTER_WORSE
    if hi < G_WANTED or (last and est <= 0):
        return {**out, "word": "GIVE UP"}
    if last and est >= G_WANTED and lo > 0 and not worse:
        return {**out, "word": "HELPS ENOUGH"}
    return {**out, "word": "NOT DECIDED"}


def may_start(used_h: float, simulated_s: float) -> bool:
    """No job begins that could end above the cap, reckoned with a slow machine."""
    return used_h + simulated_s * SLOW / 3600 <= CAP_H
