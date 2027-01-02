"""D79: the two tables of README.md, made from the results so that no number is typed; the test compares them. python -B page.py      prints them"""
from __future__ import annotations

import json
from pathlib import Path

import summary

HERE = Path(__file__).resolve().parent
KINDS = {"handoffs": ("B's line to its grasp", "hand-over: one hand closes, the other opens", "B leaves after A took the cube", "B centres the cube"), "arm A on its way, arm B holds": ("A leaves its old grasp", "transit", "A goes to its turned grasp", "A goes to its new grasp"),
         "carry, B goes up and down": ("B goes up before the carry", "carry", "B comes down after the carry", "B's hand rolls back", "arm A turns back with the cube"), "turn at +x": ("B's line to the turn", "turn"), "open hand at +x": ("B's open hand rolls back after the turn",)}


def waiting() -> dict:
    d = json.loads((HERE / "results/gaps_waiting.json").read_bytes())
    out = {}
    for kind, paths in KINDS.items():
        out[kind] = {c: [min(v[c][0] for p in paths for s, v in d["paths"][p].items() if (s == "as planned") == plan) for plan in (True, False)] for c in ("arm_arm", "robot_cube", "self_B", "robot_stand")}
    assert {p for k in KINDS.values() for p in k} == set(d["paths"]) and len(d["tours"]) == 10
    return out


def line(name: str, cells: list) -> str:
    return f"| {name} | " + " | ".join(f"{a:.1f} / **{b:.1f}**" for a, b in cells) + " |"


def tables() -> tuple:
    S = summary.main()["table"]
    side = [line(f"{s} | {p}", [(S[f"{s} {p}"][c]["planned"], S[f"{s} {p}"][c]["real"]) for c in ("arm_arm", "robot_cube", "self_B", "robot_stand")]) for s in ("+y", "-y") for p in summary.PLANNED]
    other = ["| Part | Arm to arm | Arm B or A to cube | Arm B to itself | Arm to stand |", "|---|---|---|---|---|"] + [line(k, list(v.values())) for k, v in waiting().items()]
    return "\n".join(side), "\n".join(other)


if __name__ == "__main__":
    a, b = tables()
    print(a, b, sep="\n\n")
