"""D62, aiming (P-246, page DESIGN_AIM_V2.md): the angles of the nine half turns of step 2, by the same rule and the same fixed numbers as the table of step 1 (DEVELOPMENT; UNSCORED; 2026-12-25). No MuJoCo.

  python -B aim_table_step2.py make|check --root ROOT        as aim_table.py; writes or compares aim_table_step2.json

Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot;
it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

aim_table.json (step 1) is not changed. Its fixed numbers are used as they stand there; of round 3 only the plans are opened. The page printed these angles with two decimals before step 1 (results/aim_numbers_2026-12-24.json).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import aim_table as T

TABLE = T.HERE / "aim_table_step2.json"
AIMED = [("s28167", "t2"), ("s28166", "t4"), ("s28171", "t2"), ("s28171", "t10"), ("s28171", "t14"), ("s28169", "t2"), ("s28169", "t6"), ("s28169", "t16"), ("s28169", "t18")]


def make(root: Path) -> dict:
    first = json.loads(T.TABLE.read_bytes())
    rows = []
    for tour, tag in AIMED:
        r = T.reckon(T.plan_of(root, T.TEST, int(tour[1:]))["ops"], first["fixed_numbers"])[tag]
        if r.get("carry_after"):
            raise ValueError(f"{tour} {tag}: a carry lies between the receive and the turn; the page does not cover that")
        rows.append({"step": "step2", "tour": tour, "tag": tag, "move": r["move"], "side": r["side"], "receive": r["receive"], "hand_deg": [round(float(x), 4) for x in r["hand"]], "without_limit_deg": round(r["without_limit"], 4),
                     "plan_sha256": hashlib.sha256((root / f"experiments/D28_g4_planner/results/compiled/{T.TEST}/seq_{500000 + int(tour[1:])}.json").read_bytes()).hexdigest()})
    return {"what": first["what"], "row": "P-246", "page": first["page"], "axes": first["axes"], "limit_deg": first["limit_deg"], "fixed_numbers_from": {"file": T.TABLE.name, "sha256": hashlib.sha256(T.TABLE.read_bytes()).hexdigest()}, "rows": rows}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["make", "check"])
    ap.add_argument("--root", type=Path, required=True)
    a = ap.parse_args()
    data = T.as_bytes(make(a.root))
    if a.what == "make":
        TABLE.write_bytes(data)
    elif TABLE.read_bytes() != data:
        print("NOT THE SAME")
        return 1
    print(hashlib.sha256(data).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
