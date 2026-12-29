"""Aiming (P-277; tried in P-243, P-246, P-260): at which receives of a plan arm A's hand is turned, and by how much.

Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the
twist during a half turn smaller, it does not make the cube lie straighter.

``angles`` reads the plan's operations and aim_numbers.json, nothing else: no value of the running simulation. The rule is the one of the development tests (experiments/D62_g4_repairs/aim_table.py, reckon, and aim_hand.py on the branch
g4-repair-design), so that the same plan gives the same angles to the last digit. Axes: arm A's hand, across the pads, the pads' normal, the approach; degrees.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

NUMBERS_FILE = Path(__file__).resolve().parent / "aim_numbers.json"
NUMBERS_SHA256 = NUMBERS_FILE.with_suffix(".sha256").read_text().split()[0]    # of the file with LF line ends. The two files are changed together and no program with them; both are frozen, every record names the checksum
LIMIT_DEG = 1.0                                      # no angle is larger
ACROSS = np.diag([1.0, 1.0, 0.0])                    # the approach axis is left out


def numbers() -> dict:
    data = NUMBERS_FILE.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != NUMBERS_SHA256:
        raise ValueError("aim_numbers.json is not the registered file")
    return json.loads(data)["fixed_numbers"]


def _grasp(op: dict) -> str:
    return op["A_gid"].split(":", 1)[1]


def _direction(W) -> str:
    return "".join("+-"[int(v.sum() < 0)] + "xyz"[int(np.argmax(np.abs(v)))] for v in (W[:, 2], W[:, 1]))


def _hands(ops: list, start: np.ndarray) -> list:
    """Per operation: arm A's planned hand axes in the room before and after it."""
    W, out = start, []
    for o in ops:
        new = W
        if o["op"] == "a_receive":
            new = np.round(np.array(o["plan"]["chosen"]["R_grasp"], float))
        elif o["op"] == "carry":
            new = np.round(np.array(o["plan"]["Qc"], float)) @ W
        out.append((W, new))
        W = new
    return out


def _turn(F: dict, o: dict, W) -> tuple:
    """(slope, push) of one turn in arm A's hand: what it adds to the crookedness c is slope @ c + push, across the approach. The file gives the push per side, and the slope as one number, or per side as a 3 x 3 table in the room's axes; an
    entry named "<side>'" is for counter-clockwise turns only."""
    name = o["side"] + "'" if o["move"].endswith("'") else o["side"]
    of = lambda t: np.array(t.get(name, t.get(o["side"])), float)  # noqa: E731
    slope = ACROSS @ W.T @ of(F["slope"]) @ W @ ACROSS if isinstance(F["slope"], dict) else F["slope"] * ACROSS
    return slope, ACROSS @ W.T @ of(F["push"])


def angles(ops: list) -> tuple[dict, dict]:
    """({number of the receive: turn of the hand}, what the record says). Aimed is every half turn that follows directly on a receive of arm A."""
    N = numbers()
    kept, c, k, before, seen = np.array(N["kept_through_a_pair"]), np.zeros(3), 0, None, set()
    aimed, record = {}, {"angles_deg": {}, "not_aimed": {}}
    for i, ((W, W1), o) in enumerate(zip(_hands(ops, np.array(N["start_direction_of_the_hand"])), ops)):
        if o["op"] == "b_receive":
            k, before = k + 1, (_grasp(o), W @ c)
        elif o["op"] == "a_receive":
            k += 1
            c = W1.T @ (kept * before[1] + np.array(N["added_by_a_pair"].get(f"{before[0]} > {_grasp(o)}", [0, 0, 0])))
        elif o["op"] == "carry":
            c = c + np.array(N["added_by_a_carry"].get(f"{_direction(W)} > {_direction(W1)}", [0, 0, 0]))
        else:
            half = o["move"].endswith("2")
            tag = f"t{k}"
            while tag in seen:
                tag += "+"
            seen.add(tag)
            slope, push = _turn(N["half_turn" if half else "quarter_turn"], o, W)
            if half and i and ops[i - 1]["op"] == "a_receive":
                more = -np.linalg.pinv(slope) @ push - ACROSS @ c              # by how much the cube should lie more crooked, so that the expected twist is zero
                hand = -more * min(1.0, LIMIT_DEG / max(np.linalg.norm(more), 1e-12))
                aimed[k] = [round(float(x), 4) for x in hand]
                record["angles_deg"][str(k)] = aimed[k]
            elif half:
                record["not_aimed"][tag] = "no receive of arm A directly before it"
            c = c + slope @ c + push
    return aimed, record


def turned(p, R, centre, hand_deg) -> tuple:
    """The planned hand pose (p, R) turned by ``hand_deg`` about ``centre``, the place where the controller believes the cube's centre to be."""
    v = np.asarray(hand_deg, float)
    if v.shape != (3,) or not np.isfinite(v).all() or np.linalg.norm(v) > LIMIT_DEG + 1e-3 or abs(v[2]) > 1e-9:
        raise ValueError(f"angle {hand_deg}")
    if not v.any():
        return p, R
    a = np.radians(v)
    n = np.linalg.norm(a)
    q = a / n
    K = np.array([[0, -q[2], q[1]], [q[2], 0, -q[0]], [-q[1], q[0], 0]])
    T = R @ (np.eye(3) + np.sin(n) * K + (1 - np.cos(n)) * K @ K) @ R.T
    return centre + T @ (p - centre), T @ R
