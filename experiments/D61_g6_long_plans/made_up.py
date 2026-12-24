"""D61: MADE-UP readings (development seeds 886000-886099 only). No picture, no reader; nothing here is evidence about real readings."""
from __future__ import annotations

import long_planner as LP                                            # puts D59 on the path
import reading_log as RL

from rubiknetic.cube_logic import GeometricCube, invert, random_scramble, to_string
from rubiknetic.perception.facelets import from_geometric

SEEDS = range(886000, 886100)
CAMS = {c: {"sha256": f"{i:064x}", "samples": 27} for i, c in enumerate(RL.CAMERAS[:2])}


def case(turns: int, seed: int) -> tuple[list, str]:
    """(scramble as moves, its solution as text). The solution is a made-up sequence of ``turns`` turns, the scramble its inverse."""
    if seed not in SEEDS:
        raise ValueError("development seeds 886000-886099 only")
    solution = random_scramble(turns, seed)
    return invert(solution), to_string(solution)


def state_of(scramble: list) -> str:
    return "".join(from_geometric(GeometricCube().apply_all(scramble)))


def known(state: str, confident: str | None = None) -> dict:
    return RL.view("KNOWN", "all_facelets_read_legal", state, confident or state, "estimate", CAMS, [1] * 54)


def unknown(state: str, hidden: slice) -> dict:
    letters = list(state)
    letters[hidden] = "?" * len(letters[hidden])
    return RL.view("UNKNOWN", "too_many_unknown", None, "".join(letters), "estimate", CAMS, [1] * 54)


def reading(state: str, how: str = "view1", rid: str = "r001") -> dict:
    """how: view1 (KNOWN at once), fused (KNOWN after the second view, other start grasp), unknown (never KNOWN)."""
    if how == "view1":
        return RL.make(rid, known(state))
    v1, v2 = unknown(state, slice(0, 27)), unknown(state, slice(27, 54))
    f = RL.view("KNOWN", "completed_by_legality", state, state, "fused") if how == "fused" else RL.view("UNKNOWN", "ambiguous", None, "?" * 54, "fused")
    return RL.make(rid, v1, v2, f)


def raw(state: str, how: str = "view1") -> bytes:
    return RL.canonical(reading(state, how))


__all__ = ["LP", "RL", "case", "known", "raw", "reading", "state_of", "unknown"]
