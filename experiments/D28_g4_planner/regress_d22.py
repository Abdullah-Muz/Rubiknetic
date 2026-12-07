"""D28 step 3b regression (P-179; static): the compiled plan of D22's FIXED-coax tour ("U L R D B F", compile.py) must
contain the operations tour.py runs, in its order, with the offline paths of D26's results/tour_plan.json (A's transits
and the carry) and results/turn_plan.json (B's ±y turn paths). Prints the largest joint difference per path.

Usage: python regress_d22.py [results/compiled/d22_tour.json]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
D26 = HERE.parents[0] / "D26_handoff_pilot" / "results"
TOUR_OPS = ["turn:U", "b_receive:y", "a_receive", "turn:L", "b_receive:y", "a_receive", "turn:R", "carry",
            "b_receive:z", "a_receive", "turn:D", "b_receive:y", "a_receive", "turn:B", "b_receive:y", "a_receive",
            "turn:F"]                                   # tour.py with --turns 0:U,2:L,4:R,6:D,8:B,10:F


def main() -> int:
    c = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "results/compiled/d22_tour.json").read_text())
    tp = json.loads((D26 / "tour_plan.json").read_text())
    tn = json.loads((D26 / "turn_plan.json").read_text())
    ok = c.get("fail") is None
    print("compile fail:", c.get("fail"), "| plan cost", c.get("plan_cost"))
    ops = [o["op"] + (":" + o["move"] if o["op"] == "turn" else ":" + o["pad_axis"] if o["op"] == "b_receive" else "")
           for o in c["ops"]]
    print("ops match tour.py:", ops == TOUR_OPS)
    ok &= ops == TOUR_OPS

    def diff(a, b):
        a, b = np.array(a), np.array(b)
        return float(np.max(np.abs(a - b))) if a.shape == b.shape else float("inf")

    tr = [o for o in c["ops"] if o["op"] == "a_receive"]
    for j, (o, ref) in enumerate(zip(tr, tp["transits"])):
        ch, rc = o["plan"]["chosen"], ref["chosen"]
        dw = diff(ch["waypoints"], rc["waypoints"]) if ch and rc else float("inf")
        print(f"transit {j}: {ref['from']} -> {ref['to']}  chosen {ch and (ch['gid'], ch['path'])} "
              f"ref {(rc['gid'], rc['path'])}  max |dq| {dw:.2e}")
        ok &= dw < 1e-6
    (cy,) = [o for o in c["ops"] if o["op"] == "carry"]
    dw = diff(cy["plan"]["chosen"]["waypoints"], tp["carry"][0]["chosen"]["waypoints"])
    print(f"carry: max |dq| {dw:.2e}")
    ok &= dw < 1e-6
    for o in c["ops"]:
        if o["op"] == "turn" and o["side"] != "+x":
            rc = tn["sides"][o["side"]]["chosen"]
            dw = diff(o["plan"]["chosen"]["waypoints"], rc["waypoints"])
            print(f"turn {o['move']} at {o['side']}: max |dq| {dw:.2e}  sweep ok {o['plan']['turn_check']['ok']}")
            ok &= dw < 1e-6
        elif o["op"] == "turn":
            print(f"turn {o['move']} at +x: sweep ok {o['plan']['turn_check']['ok']}")
    print("REGRESSION", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
