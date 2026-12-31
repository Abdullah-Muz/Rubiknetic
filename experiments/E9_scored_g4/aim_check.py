"""G4 judge's own reckoning of the aiming angles (P-277), from a compiled plan and the registered fixed numbers.

Written from the rule's text (experiments/D62_g4_repairs/DESIGN_AIM_V2.md section 5 and the docstring of aim_numbers.json's source), not from the executor: it imports nothing of it, keeps its own steps and reads the plan and the
numbers file only. A test compares it with the executor's angles on every stored plan. Rule: the program follows the expected crookedness of the cube in arm A's hand along the plan; at the receive directly before a half turn the hand
is turned so that the expected twist of that turn would be zero, across the approach only, at most 1.0 degree.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

NUMBERS = Path(__file__).resolve().parents[1] / "D28_g4_planner" / "aim_numbers.json"
REGISTERED = NUMBERS.with_suffix(".sha256").read_text().split()[0]
SIDES = ("+x", "+y", "-y")


def fixed_numbers(path: Path = NUMBERS) -> dict:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != REGISTERED:
        raise ValueError(f"{path.name} is not the registered file")
    return json.loads(data)["fixed_numbers"]


def _t(M):
    return [list(r) for r in zip(*M)]


def _mv(M, v):
    return [sum(a * b for a, b in zip(r, v)) for r in M]


def _mm(A, B):
    return [[sum(a * b for a, b in zip(r, c)) for c in zip(*B)] for r in A]


def _whole(M):
    return [[float(round(float(x))) for x in r] for r in M]


def _axis(v) -> str:
    i = max(range(3), key=lambda j: abs(v[j]))
    return ("-" if sum(v) < 0 else "+") + "xyz"[i]


def _facing(H) -> str:
    """Approach and pads' normal of the hand in the room."""
    c = _t(H)
    return _axis(c[2]) + _axis(c[1])


def expected(plan: dict, N: dict | None = None) -> dict:
    """{number of the receive (str): [across the pads, pads' normal, 0.0] in degrees, 4 decimals}."""
    N = fixed_numbers() if N is None else N
    H, lie, n, given, out = N["start_direction_of_the_hand"], [0.0, 0.0, 0.0], 0, None, {}
    ops = plan["ops"]
    for i, o in enumerate(ops):
        what = o["op"]
        if what == "b_receive":                                    # what arm B gets, in the room
            n += 1
            given = (o["A_gid"].partition(":")[2], _mv(H, lie))
        elif what == "a_receive":                                  # kept part of it, plus what this pair of grasps adds
            n += 1
            H = _whole(o["plan"]["chosen"]["R_grasp"])
            plus = N["added_by_a_pair"].get(f"{given[0]} > {o['A_gid'].partition(':')[2]}", (0.0, 0.0, 0.0))
            lie = _mv(_t(H), [q * g + p for q, g, p in zip(N["kept_through_a_pair"], given[1], plus)])
        elif what == "carry":
            G = _mm(_whole(o["plan"]["Qc"]), H)
            lie = [a + b for a, b in zip(lie, N["added_by_a_carry"].get(f"{_facing(H)} > {_facing(G)}", (0.0, 0.0, 0.0)))]
            H = G
        elif what == "turn":
            half = o["move"].endswith("2")
            F = N["half_turn"] if half else N["quarter_turn"]
            name = o["side"] + "'" if o["move"].endswith("'") else o["side"]                        # an entry of its own for counter-clockwise, if the file has one
            pick = lambda d: d[name] if name in d else d[o["side"]]  # noqa: B023, E731
            push = _mv(_t(H), pick(F["push"]))
            S = _mm(_mm(_t(H), pick(F["slope"])), H) if isinstance(F["slope"], dict) else [[F["slope"], 0.0], [0.0, F["slope"]]]
            det = S[0][0] * S[1][1] - S[0][1] * S[1][0]
            if half and i and ops[i - 1]["op"] == "a_receive":
                goal = [-(S[1][1] * push[0] - S[0][1] * push[1]) / det, -(S[0][0] * push[1] - S[1][0] * push[0]) / det]
                want = [goal[j] - lie[j] for j in (0, 1)]
                size = math.hypot(*want)
                cut = min(1.0, 1.0 / size) if size > 1e-12 else 1.0
                out[str(n)] = [round(-want[0] * cut, 4), round(-want[1] * cut, 4), 0.0]
            more = [S[j][0] * lie[0] + S[j][1] * lie[1] + push[j] for j in (0, 1)]           # the turn moves the cube; nothing is known about the approach axis
            lie = [lie[0] + more[0], lie[1] + more[1], lie[2]]
    return out


def expected_of_file(path: Path) -> dict | None:
    """The angles of a plan file; None if it cannot be read (the judge then fails the record as not checkable)."""
    try:
        return expected(json.loads(path.read_bytes()))
    except (OSError, ValueError, KeyError, TypeError):
        return None
