"""D79: one table from gaps_round4.json and gaps_waiting.json (UNSCORED). python -B summary.py      writes results/summary.json"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLASSES = ("arm_arm", "robot_cube", "self_B", "robot_table", "robot_stand")
PLANNED = {"way there": ("B leaves its pre-grasp", "B's way to the turn", "B goes in"), "way back": ("B leaves its pre-grasp", "B's way to the turn", "B goes in", "B's last 40 mm to the turn"), "last 40 mm": ("B's last 40 mm to the turn",), "turn": ("turn",),
           "open hand rolls back": ("B's open hand rolls back after the turn",)}


def main() -> dict:
    T = json.loads((HERE / "results/gaps_round4.json").read_bytes())["turns"]
    out = {"what": "D79: smallest gaps in mm over all side turns of round 4; UNSCORED", "turns": {s: sum(t["side"] == s for t in T) for s in ("+y", "-y")}, "table": {}}
    for s in ("+y", "-y"):
        for part, names in PLANNED.items():
            row = {}
            for c in CLASSES:
                real = min((t["real"][part][c][0], t["real"][part][c][1], f"{t['tour']} {t['tag']}") for t in T if t["side"] == s)
                row[c] = {"planned": min(t["planned"][n][c] for t in T if t["side"] == s for n in names), "real": real[0], "at": [real[1], real[2]]}
                if part.startswith("way"):
                    row[c]["real, as reckoned"] = min(t["real"][part]["as reckoned"][c] for t in T if t["side"] == s)
            out["table"][f"{s} {part}"] = row
    ways = [t["real"][w] for t in T for w in ("way there", "way back")]
    out["elbow off the plan on the ways, mm, largest"] = {s: max(t["real"][w]["elbow off the plan on the way, at most, mm"] for t in T if t["side"] == s for w in ("way there", "way back")) for s in ("+y", "-y")}
    out["reckoned way against the recorded end, elbow, mm, largest"] = {w: max(t["real"][w]["elbow at the end against the record, mm"] for t in T) for w in ("way there", "way back")}
    out["smallest gap of arm to arm"] = min((t["real"][p]["arm_arm"][0], f"{t['tour']} {t['tag']}", p) for t in T for p in PLANNED)
    out["number of ways"] = len(ways)
    (HERE / "results/summary.json").write_bytes((json.dumps(out, indent=1) + "\n").encode())
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
