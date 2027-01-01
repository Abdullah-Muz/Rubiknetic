"""D63, M3: how often does a stored plan begin with a half turn? Counts in compiled plans that exist already; no planner, no MuJoCo, nothing is made (UNSCORED; 2027-01-01).

  python -B first_turns.py NAME=FOLDER [NAME=FOLDER ...]      prints JSON

Every plan of G4's compiler begins in the same grasp of arm A as the second plan of a G5 tour does. If that second plan begins with a half turn and the last operation before the pause was a receive of arm A,
the pause refuses it (``pausing_source.NINTH``). How often the first part ends with such a receive is NOT counted here: no stored plan is such a first part, and making some needs the planner.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from whereabouts import FACE, START_GRASP, Where  # noqa: E402


def half(o: dict) -> bool:
    return o["op"] == "turn" and o["move"].endswith("2")


def count(plans: list) -> dict:
    """``plans``: lists of compiled operations."""
    first_move = [next(o["move"] for o in ops if o["op"] == "turn") for ops in plans]
    at_once = [(m, ops[0]["side"]) for m, ops in zip(first_move, plans) if ops[0]["op"] == "turn"]
    return {"plans": len(plans), "first_operation": dict(sorted(Counter("half turn" if half(o[0]) else o[0]["op"] for o in plans).items())),
            "first_turn_is_a_half_turn": sum(m.endswith("2") for m in first_move),
            "faces_turned_at_once": dict(sorted(Counter(f"{m[0]} on {side}" for m, side in at_once).items())),
            "same_faces_first_but_not_turned_at_once": sum(m[0] in {x[0][0] for x in at_once} and ops[0]["op"] != "turn" for m, ops in zip(first_move, plans)),
            "last_operation": dict(sorted(Counter(o[-1]["op"] for o in plans).items())),
            "half_turns_after": dict(sorted(Counter("the start" if i == 0 else ops[i - 1]["op"] for ops in plans for i, o in enumerate(ops) if half(o)).items()))}


def ways_round(plans: list) -> dict:
    """``plans``: lists of steps. What would it cost to turn the face that is free in the start grasp only after a new receive of arm A? Counted from every moment at which arm A holds the cube in the start
    grasp to the next turn of that same face, if that turn follows directly on a receive of arm A; turns of other faces in between are left out, for they do not move the cube in the hand.
    c carry, h handoff. Also: how the cube comes into the start grasp."""
    ways, comes = Counter(), Counter()
    for steps in plans:
        w, before = Where(), []
        for s in steps:
            before.append(w)
            w, why = w.after(s)
            if why:
                raise ValueError(why)
            if s["kind"] != "turn" and (w.holder, w.grasp) == ("A", START_GRASP):
                comes["receive of arm A" if s["kind"] == "handoff" else "carry"] += 1
        for i, w in enumerate(before):
            if (w.holder, w.grasp) != ("A", START_GRASP):
                continue
            face = next(f for f, v in FACE.items() if np.array_equal(np.array(w.R) @ np.array(v), [1, 0, 0]))
            j = next((j for j in range(i + 1, len(steps)) if steps[j]["kind"] == "turn" and steps[j]["move"][0] == face), None)
            if j is not None and steps[j - 1]["kind"] == "handoff" and steps[j - 1]["edge"][3] == "A":
                ways["".join("h" if s["kind"] == "handoff" else "c" for s in steps[i:j] if s["kind"] != "turn")] += 1
    least = min(map(len, ways), default=None)
    return {"shortest": least, "the_shortest_ones": {w: n for w, n in sorted(ways.items()) if len(w) == least}, "into_the_start_grasp_by": dict(sorted(comes.items()))}


def read(folder: Path) -> tuple[list, int]:
    """(every complete plan, how many were left out: not completely compiled)."""
    plans = [json.loads(f.read_bytes()) for f in sorted(Path(folder).glob("seq_*.json"))]
    good = [p for p in plans if p.get("fail") is None and p.get("ops")]
    return good, len(plans) - len(good)


def main() -> None:
    out, every = {}, []
    for a in sys.argv[1:]:
        name, _, folder = a.partition("=")
        plans, left = read(Path(folder))
        out[name] = {**count([p["ops"] for p in plans]), "left_out_not_complete": left}
        every += plans
    out["together"] = {**count([p["ops"] for p in every]), "ways_round": ways_round([p["steps"] for p in every])}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
