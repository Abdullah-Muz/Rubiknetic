"""D79: the same for everything that is not a turn at a side: arm B waits, receives, leaves, is parked, turns at +x, while its elbow stands beside the plan (UNSCORED; static geometry; ten plans of practice round 4 only).

  python -B gaps_waiting.py --code CODE --model xarm7_g2_1305+.xml      adds to results/gaps_waiting.json

D64's whole measurement (Measure.plan, unchanged) runs three times: as planned, and with arm B's elbow where its first joint has the smallest and the largest angle recorded at the waiting place in any of the four rounds (from_records.json). Turns at the sides are left
out here (gaps.py). Set by the first joint and not as a swing on top of the plan, because at many handoffs the planner assumes the elbow on the other side (first joint at -12 to -16 degrees) than the robot ever has it (-2 to 24).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path[:0] = [str(HERE), str(E / "D64_scored_plan_checks")]
import swing as W  # noqa: E402
import roll_check as RC78  # noqa: E402

CLASSES = ("arm_arm", "robot_cube", "self_B", "robot_table", "robot_stand")


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--code", required=True, type=Path)
    a.add_argument("--model", required=True)
    a.add_argument("--tours", default=",".join(f"s{n}" for n in range(28173, 28183)))
    a = a.parse_args()
    import gap_measure as G
    arm = RC78.Arm(a.model)
    first = [r[w]["joints off the plan, deg"][0] for r in json.loads((HERE / "results/from_records.json").read_bytes())["turns"] for w in ("waiting before", "waiting after")]

    class Others(G.Measure):
        def op_turn(self, o, qA, roll, depths):
            if o["side"] != "+x":
                roll.update({k: 0.0 for k in roll})
                self.rest_x = 0.0
                return [], qA
            return super().op_turn(o, qA, roll, depths)
    me = Others(a.code.resolve())
    plain, kept = me.sc.set_arm, {}
    wait = float(np.degrees(me.c.q_pre[0]))
    levels = [None, round(wait + min(first), 1), round(wait + max(first), 1)]

    def elbow(j1):
        """Arm B at the same place of its hand, its first joint at j1 degrees."""
        def set_arm(which, q, grip):
            if which == "B" and j1 is not None:
                key = (j1, np.round(np.asarray(q, float), 6).tobytes())
                if key not in kept:
                    y = np.array(q, float)
                    for _ in range(6):
                        n = W.free(arm, y)[0]
                        y = W.swung(arm, y, float(np.radians(j1) - y[0]) / n[0], n)
                    assert abs(np.degrees(y[0]) - j1) < 0.05
                    y[6] = float(q[6])
                    kept[key] = y
                q = kept[key]
            plain(which, q, grip)
        return set_arm
    f = HERE / "results/gaps_waiting.json"
    out = json.loads(f.read_bytes()) if f.is_file() else {"what": "D79 gaps_waiting.py; smallest gap in mm per kind of path, over ten plans; UNSCORED", "first joint of arm B, deg (None: as planned)": levels, "tours": [], "paths": {}}
    if out["first joint of arm B, deg (None: as planned)"] != levels or set(out["tours"]) & set(a.tours.split(",")):
        sys.exit("REFUSED: other postures, or a tour that is measured already")
    out["tours"] += a.tours.split(",")
    for s in levels:
        me.sc.set_arm = elbow(s)
        for tour in a.tours.split(","):
            rec = json.loads((E / f"E9_scored_g4/pilot_r4/run/results/PR4/{tour}.json").read_bytes())
            assert "pilot_r4" in rec["plan"]
            for r in me.plan(json.loads((E / rec["plan"].split("experiments/")[-1]).read_bytes())["ops"], ["c1"]):
                if "real_mm" not in r:
                    continue
                best = out["paths"].setdefault(r["path"], {}).setdefault("as planned" if s is None else f"{s:g}", {c: [60.0, None] for c in CLASSES})
                for c in CLASSES:
                    if r["real_mm"][c] < best[c][0]:
                        best[c] = [r["real_mm"][c], f"{tour} op {r['op']}"]
            print(s, tour, flush=True)
    f.write_bytes((json.dumps(out, indent=1, default=float) + "\n").encode())


if __name__ == "__main__":
    main()
