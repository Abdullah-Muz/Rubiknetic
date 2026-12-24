"""D62, pressing (P), design version 4: the fixed rules as code, written before any run (PROPOSAL; UNSCORED; 2026-12-24). No MuJoCo, no file is read or written here.

All twists are vectors in arm A's axes, degrees: x across A's pads, y A's pad normal, z A's approach direction.
"""
from __future__ import annotations

import numpy as np

# ---- limits (page, sections 4 to 7) -------------------------------------------------------------------------------------------------------------------
G_WANTED = 0.25                  # part of the half turns' mean square that must go away: the estimated risk is at least halved
QUARTER_WORSE = 1.25             # the quarter turns' mean square with P may be at most this times the one without
TURN_MAX, PRESS_MAX = 2.0, 2.0   # degrees: a turn (G4's own limit, unchanged) and the twist of the pressing itself
SHIFT_MAX = 1.0                  # mm, one pressing, cube in arm A's grip
STRAIGHTENS = 0.5                # settings: the chosen setting leaves at most this part of the crookedness (root mean square, reached axes)
TIE = 0.05                       # degrees: settings this close to the best count as equal
MOVED_DEG, MOVED_MM = 0.1, 0.1   # the cube was moved at a place if it turned or shifted by at least this
CAP_H, SLOW = 60.0, 22.0         # machine-hours; seconds of computing per simulated second that a job is reckoned with before it may start
REACHED = {"+x": (1, 2), "+y": (0, 1), "-y": (0, 1)}      # the axes about which B, coming from +x, can turn the cube at all (press geometry)
KNOWN = {("s28156", "t4"), ("s28160", "t8"), ("s28154", "t4"), ("s28154", "t6")}      # the half turns whose straight copies are known from P-233

LESS = "LESS TWIST, DROPS NOT SETTLED"


def sentence(pressings: int) -> str:
    """Goes with ``LESS`` wherever it is written or said."""
    return f"No drop in {pressings} pressings. One in {round(pressings / 3)} could still drop the cube; a scored run needs about 120."


def left(side: str, crooked) -> float:
    """Crookedness about the axes that the pressing reaches on this side. Replaces D57's check A4-1, which asked for the pad normal and the approach axis on every side."""
    return float(np.linalg.norm(np.asarray(crooked, float)[list(REACHED[side])]))


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and bool(np.isfinite(v))


def faults(p: dict) -> list[str]:
    """One pressing (and the turn after it, if made). Every entry is a hard stop outside the choice of settings; inside it, the setting is out. A missing value is a fault, not a pass."""
    if p.get("failed"):
        return ["the simulation failed during the pressing or the turn"]
    out = []
    for k, limit, word in (("press_deg", PRESS_MAX, "the pressing turned the cube by more than 2.0 degrees"), ("shift_mm", SHIFT_MAX, "the cube moved more than 1.0 mm in arm A's grip")):
        v = p.get(k)
        if not _number(v):
            out.append(f"{k} missing")
        elif v > limit:
            out.append(word)
    for k, word in (("phase_failures", "phase check"),) + ((("turn_failures", "turn check"),) if "turn_deg" in p else ()):       # lists from criteria.py: support, contacts, depth between the pieces; the turn's limits
        if p.get(k) != []:
            out.append(f"{word}: " + (", ".join(map(str, p[k])) if p.get(k) else "missing"))
    if "turn_deg" in p:
        if not _number(p["turn_deg"]):
            out.append("turn_deg missing")
        elif p["turn_deg"] > TURN_MAX:
            out.append("a turn above 2.0 degrees")
    return out


def moved(r: dict) -> bool:
    return r["press_deg"] >= MOVED_DEG or r["shift_mm"] >= MOVED_MM


def choose(rows: list, cells: list) -> dict:
    """The setting. ``rows``: one per setting and place: {"cell": name, "place", "side", "before", "after", "press_deg", "shift_mm", "phase_failures", "contact"}. ``cells``: the grid {"name", "hold_n", "after_mm"}.
    The one with the straightest cube among those without any fault; among equals the larger holding force (a drop is the worst result), then the smaller way. A place without contact counts as it is: nothing changed.
    If none is good enough the word says what that is an answer about: about pressing with these fingertips if every fault-free setting did move the cube at most places, otherwise only about these settings."""
    out, places = {}, {}
    for c in cells:
        R = [r for r in rows if r["cell"] == c["name"]]
        places[c["name"]] = sorted(r["place"] for r in R)
        why = sorted({w for r in R for w in faults(r)})
        v = {"hold_n": c["hold_n"], "after_mm": c["after_mm"], "places": len(R), "out": why, "no_contact": sum(not r.get("contact") for r in R)}
        if R and not any(r.get("failed") for r in R):
            rms = lambda k: float(np.sqrt(np.mean([left(r["side"], r[k]) ** 2 for r in R])))  # noqa: E731
            v.update(before=rms("before"), after=rms("after"), moved=sum(map(moved, R)), smallest_force_on_a_pad_n=min(r.get("smallest_force_n", np.nan) for r in R), largest_shift_mm=max(r["shift_mm"] for r in R))
        out[c["name"]] = v
    if not cells or len({tuple(v) for v in places.values()}) != 1 or not places[cells[0]["name"]]:
        return {"cells": out, "chosen": None, "word": "INCOMPLETE"}
    good = {k: v for k, v in out.items() if not v["out"] and v["after"] <= STRAIGHTENS * v["before"]}
    if good:
        best = min(v["after"] for v in good.values())
        k = min((k for k in good if good[k]["after"] <= best + TIE), key=lambda k: (-good[k]["hold_n"], good[k]["after_mm"]))
        edge = [n for n in ("hold_n", "after_mm") if out[k][n] in (min(c[n] for c in cells), max(c[n] for c in cells)) and len({c[n] for c in cells}) > 1]
        return {"cells": out, "chosen": k, "word": "CHOSEN", "at_the_edge_of_the_grid": edge}
    clean = [v for v in out.values() if not v["out"]]
    tried = [v for v in out.values() if "moved" in v]
    about = bool(tried) and max(v["moved"] for v in tried) * 2 > max(v["places"] for v in tried)
    return {"cells": out, "chosen": None, "word": "STOP: no setting straightens the cube without a fault",
            "answer_about": "pressing with these fingertips and this grip: the cube was moved, but not made straight" if about else "these settings only: the cube was hardly moved", "settings_without_fault": len(clean)}


def gone(tours: list, resamples: int = 4000, seed: int = 886010) -> tuple:
    """G: the part of the mean square that goes away with P, with its 95 % range from drawing whole tours. ``tours``: per tour a list of (without, with) in degrees; tours without such a turn do not enter."""
    A = np.array([[sum(a * a for a, _ in t), sum(b * b for _, b in t)] for t in tours if t], float)
    est = 1 - A[:, 1].sum() / A[:, 0].sum()
    pick = A[np.random.default_rng(seed).integers(0, len(A), (resamples, len(A)))].sum(1)
    return float(est), *map(float, np.percentile(1 - pick[:, 1] / np.maximum(pick[:, 0], 1e-12), [2.5, 97.5]))


def verdict(half: list, quarter: list, stops: list, last: bool, resamples: int = 4000, unknown: list | None = None, whole: list | None = None, whole_wanted: int = 0) -> dict:
    """``half``, ``quarter``: tours as in ``gone``. ``last``: all planned tours are in (False: the look after the first ones, or the hours ran out). ``unknown``: the half turns without the four of P-233.
    ``whole``: the half turns of the whole tours with P before every turn; ``whole_wanted``: how many such tours are planned. Exactly one word."""
    out = {"stops": sorted(stops)}
    if stops:
        return {**out, "word": "STOP"}
    if not any(half):
        return {**out, "word": "NOT DECIDED"}
    est, lo, hi = gone(half, resamples)
    out.update(G=est, range_95=[lo, hi])
    ok = est >= G_WANTED and lo > 0
    if any(quarter):
        out["quarter_turns_with_over_without"] = 1 - gone(quarter, 1)[0]
        ok = ok and out["quarter_turns_with_over_without"] <= QUARTER_WORSE
    if unknown is not None:
        out["G_without_the_four_known_turns"] = gone(unknown, 1)[0] if any(unknown) else None
        ok = ok and out["G_without_the_four_known_turns"] is not None and out["G_without_the_four_known_turns"] > 0
    if whole_wanted:
        out["G_of_the_whole_tours"] = gone(whole, 1)[0] if whole and any(whole) else None
        out["whole_tours"] = [len(whole or []), whole_wanted]
        ok = ok and out["whole_tours"][0] == whole_wanted and out["G_of_the_whole_tours"] is not None and out["G_of_the_whole_tours"] > 0
    if hi < G_WANTED or (last and est <= 0):
        return {**out, "word": "GIVE UP"}
    return {**out, "word": LESS if last and ok else "NOT DECIDED"}


def may_start(used_h: float, simulated_s: float) -> bool:
    """No job begins that could end above the cap, reckoned with a slow machine."""
    return used_h + simulated_s * SLOW / 3600 <= CAP_H
