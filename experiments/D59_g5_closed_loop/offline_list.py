"""D59 W-11: near-solved list and labels (SCORING side; the planning side never imports this; DEVELOPMENT; 2026-12-22).

Plan section 3.2: 60 states ``random_scramble(3, s)``, 15 per main condition. A state is given either by a seed or by a written
move sequence (made-up lists, no random draw). Three kinds of data:

  MADE_UP      written move sequences and made-up readings. Never evidence that G5 works
  DEVELOPMENT  seeds of the plan's development block 34722-34739 (18 seeds: too few for the lines, so never a pass)
  REGISTERED   refused here until G5 is frozen. The registered block is then given by the freeze file, not by this module
"""
from __future__ import annotations

import itertools

from rubiknetic.cube_logic import ALL_MOVES, GeometricCube, parse, random_scramble, to_string
from rubiknetic.cube_logic.notation import OPPOSITE
from rubiknetic.perception.facelets import from_geometric

import reading_log as RL

LIST_SCHEMA, LABEL_SCHEMA = "d59-g5-near-solved-list-v1", "d59-g5-near-solved-labels-v1"
CONDITIONS = ("clean", "light_shade", "pose_jitter", "bright")
N_STATES, N_PER_CONDITION, TURNS = 60, 15, 3
DEVELOPMENT_SEEDS = range(34722, 34740)
MADE_UP, DEVELOPMENT, REGISTERED = "MADE_UP", "DEVELOPMENT", "REGISTERED"
G5_FROZEN = False


def facelets_after(moves) -> str:
    """Geometric route (``cube_logic`` model A)."""
    return "".join(from_geometric(GeometricCube().apply_all(list(moves))))


def moves_of(state: dict) -> list:
    if (state.get("seed") is None) == (state.get("moves") is None):
        raise ValueError(f"{state.get('id')}: give a seed or moves, not both")
    return parse(state["moves"]) if state.get("moves") is not None else random_scramble(TURNS, state["seed"])


def written_sequences(n: int, turns: int = TURNS) -> list[str]:
    """``n`` made-up sequences: every k-th of the ordered list of sequences without a repeated or cancelling face. No seed."""
    ok = [m for m in itertools.product(ALL_MOVES, repeat=turns)
          if all(a.face != b.face for a, b in zip(m, m[1:]))
          and all(not (a.face == c.face and b.face == OPPOSITE[a.face]) for a, b, c in zip(m, m[1:], m[2:]))]
    step = len(ok) // n
    return [to_string(list(ok[i * step + (i * 7) % step])) for i in range(n)]


def build(kind: str, seeds=None, moves=None) -> dict:
    if kind == REGISTERED and not G5_FROZEN:
        raise PermissionError("the registered block is not used before the G5 freeze")
    if kind == DEVELOPMENT:
        if moves is not None or not seeds or any(s not in DEVELOPMENT_SEEDS for s in seeds):
            raise ValueError("development lists use seeds 34722-34739 only")
        if len(set(seeds)) != len(seeds):
            raise ValueError("a seed appears twice")
        rows = [{"seed": int(s), "moves": None} for s in seeds]
    elif kind == MADE_UP:
        if seeds is not None or not moves:
            raise ValueError("made-up lists use written moves only")
        rows = [{"seed": None, "moves": to_string(parse(m))} for m in moves]
    else:
        raise ValueError(kind)
    states = [{"id": f"r{i + 1:03d}", "condition": CONDITIONS[i % 4], **r} for i, r in enumerate(rows)]
    return {"schema": LIST_SCHEMA, "data": kind, "states": states}


def labels(lst: dict) -> dict:
    """The label file: in a real run the renderer's own record of the cube it posed; here derived from the list."""
    return {"schema": LABEL_SCHEMA, "labels": {s["id"]: facelets_after(moves_of(s)) for s in lst["states"]}}


def list_sha256(lst: dict) -> str:
    return RL.sha256(RL.canonical(lst))
