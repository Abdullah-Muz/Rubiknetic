"""D79: where arm B's joints are during a whole tour, reckoned from the program's own force law (UNSCORED; no MuJoCo, no simulation: links without mass, no cube, nothing fitted).

  python -B tour_posture.py --model xarm7_g2_1305+.xml --tours PR4:s28173,PR4:s28174 [--joints DIR]      adds to results/postures_<round>.json

The law, the friction and the joint path are those of D78's roll_check.py; here the handoffs, carries and turns at +x between two visits are followed as well, because friction keeps the elbow where the last motion left it.
--joints DIR: experiments/D41_rca_replay/out, the only replays in which arm B's joint angles were stored (December, tours of round 1); then the reckoned joints are compared with them.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path.insert(0, str(E / "D78_square_hand"))
import roll_check as R  # noqa: E402

ROUND = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3", "PR4": "pilot_r4"}
Y = np.diag([-1.0, -1.0, 1.0])
IN, UP = np.array([0.040, 0, 0]), np.array([0, 0, 0.10])             # arm B's own axes: towards the cube; up (seq_tour: APPROACH; C1_park)
THIN = 0.005                                                          # radians between two kept postures
DEEPER = {"c1": 0.0, "straddle": 0.011}                               # seq_tour's own comment: the pre-grasp of the two-layer grip is 11 mm deeper


class Tour(R.Follow):
    """Arm B through a whole tour; ``kept`` holds the postures of the operation under way."""

    def __init__(self, arm, q_pre, hold):
        super().__init__(arm, q_pre)
        self.kept, self.deeper = [self.q.copy()], DEEPER[hold]
        if self.deeper:
            from posture_from_torque import hold as at
            p, Rm, *_ = arm(q_pre)
            q = at(arm, np.array(q_pre, float), p + [self.deeper, 0, 0], Rm[:, 2])
            super().__init__(arm, q)
            self.kept = [self.q.copy()]
        self.pre = self.p_d.copy()
        self.home = self.a_d.copy()

    def step(self) -> None:
        super().step()
        if np.max(np.abs(self.q - self.kept[-1])) >= THIN:
            self.kept.append(self.q.copy())

    def op(self, o) -> dict:
        """One operation; {path: postures}, and the roll of the hand where there is one to compare."""
        out = {}

        def part(name, *moves):
            self.kept = [self.q.copy()]
            for m, *a in moves:
                m(*a)
            out[name] = [*self.kept, self.q.copy()]
        kind = o["op"]
        if kind == "b_receive":
            part("line to its grasp", (self.line, self.pre, 1.0), (self.rest, 0.3), (self.line, self.pre + IN, 1.0), (self.rest, 1.0))
        elif kind == "a_receive":
            part("leaves after A took the cube", (self.line, self.pre, 1.0), (self.rest, 0.5))
        elif kind == "carry":
            part("up before the carry", (self.line, self.pre + UP, 1.5), (self.rest, 0.3))
            part("down after the carry", (self.line, self.pre, 1.5), (self.rest, 0.3))
        elif o["side"] == "+x":
            tgt = self.pre - [self.deeper, 0, 0] + IN
            part("line to the turn", (self.line, tgt - IN, 1.0), (self.rest, 0.3), (self.line, tgt, 1.0), (self.rest, 1.0))
            out["grip"] = [self.q.copy()]
            part("back", (self.line, tgt - IN, 1.0), (self.rest, 0.3))
        else:
            c = o["plan"]["chosen"]
            way, Rg = [np.array(q, float) for q in c["waypoints"]], Y @ np.array(c["R_grasp"], float)
            pg = Y @ (np.array(c["p_grasp"]) - [1.0, 0, 0])
            app, saved, q7 = pg - R.APPROACH * Rg[:, 2], (self.q0.copy(), self.a_d.copy(), self.p_d.copy()), self.q[6]
            part("way to the side", (self.path, [self.q.copy(), way[0]]), (self.path, way), (self.rest, 0.5))
            self.Ip[:], self.Ir[:] = 0, 0
            out["roll before the last 40 mm"] = R.roll(self.arm(self.q)[1], Rg)
            part("last 40 mm", (self.line, app, 0.5), (self.line, pg, 1.0), (self.rest, 1.0))
            out["roll at the grip"], out["grip"] = R.roll(self.arm(self.q)[1], Rg), [self.q.copy()]
            part("way back", (self.line, app, 1.0), (self.line, app, 0.5), (self.path, [self.q.copy(), *way[::-1]]))
            self.q0, self.a_d = saved[0], saved[1]
            self.rest(0.5)
            del q7
        return out


def fly(arm, rec: dict, ops: list, until: int | None = None) -> tuple:
    way = next(o["plan"]["chosen"]["waypoints"] for o in ops if o["op"] == "turn" and o["side"] != "+x")
    F = Tour(arm, np.array(way[0], float), rec["hold"])
    return F, [F.op(o) for o in ops[:until]]


def plan_of(rec: dict) -> list:
    return json.loads((E / rec["plan"].split("experiments/")[-1]).read_bytes())["ops"]


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--model", required=True)
    a.add_argument("--tours", default="")
    a.add_argument("--joints", type=Path)
    a = a.parse_args()
    arm = R.Arm(a.model)
    T = {(t["tour"], t["n"]): t for t in json.loads((E / "D77_turn_rca/results/turns.json").read_bytes())["turns"]}
    for name in filter(None, a.tours.split(",")):
        rd, tour = name.split(":")
        rec = json.loads((E / f"E9_scored_g4/{ROUND[rd]}/run/results/{rd}/{tour}.json").read_bytes())
        ops, n = plan_of(rec), 0
        _, parts = fly(arm, rec, ops)
        rows = []
        for i, (o, p) in enumerate(zip(ops, parts)):
            row = {"op": i, "kind": o["op"], "side": o.get("side"), "move": o.get("move"), "postures": {k: np.round(v, 5).tolist() for k, v in p.items() if isinstance(v, list)}}
            if o["op"] == "turn":
                n += 1
                t = T[tour, n]
                row.update(tag=t["tag"], measured={"before the last 40 mm": round(-t["phiTP"], 3), "at the grip": round(-t["b0"][2], 3)}, reckoned={k: round(v, 3) for k, v in p.items() if isinstance(v, float)})
            rows.append(row)
        f = HERE / f"results/postures_{rd}.json"
        old = json.loads(f.read_bytes()) if f.is_file() else {"what": "D79 tour_posture.py: arm B's joints (radians) in every operation, reckoned; UNSCORED", "tours": {}}
        old["tours"][tour] = rows
        f.write_bytes((json.dumps(old) + "\n").encode())
        for r in rows:
            if r["kind"] == "turn" and r["side"] != "+x":
                print(tour, r["tag"], r["side"], "measured", r["measured"], "reckoned", list(r["reckoned"].values()), flush=True)
    if a.joints:
        out = {}
        for p in sorted(a.joints.glob("*/summary.json")):
            s = json.loads(p.read_bytes())
            z = np.load(p.with_name("audit.npz"))
            tour, c, names = s["trial"]["tid"], s["columns"], s["phase_names"]
            rec = json.loads((E / f"E9_scored_g4/pilot_d10/run/results/D10/{tour}.json").read_bytes())
            ops, k = plan_of(rec), 0
            for i, o in enumerate(ops):
                k += o["op"] in ("a_receive", "b_receive")
                if names[0].startswith("H3_") and k == int(names[0].split("_")[1]):
                    until, parked = i + 1, False
                    break
                if names[0].startswith("C1_park") and sum(x["op"] == "carry" for x in ops[:i + 1]) == int(names[0].split("#")[1]):
                    until, parked = i, True
                    break
            F, _ = fly(arm, rec, ops, until)
            true = z["rows"][0, slice(*c["qB"])]
            out[f"{tour} {names[0]}"] = {"hold": rec["hold"], "side visits before": [o["side"] for o in ops[:until] if o["op"] == "turn" and o["side"] != "+x"], "stored joints 1 to 6": np.degrees(true[:6]).round(1).tolist(), "reckoned": np.degrees(F.q[:6]).round(1).tolist()}
            print(out[f"{tour} {names[0]}"], flush=True)
        (HERE / "results/joints_against_replays.json").write_bytes((json.dumps({"what": "D79: arm B's joints, degrees, stored in D41's replays and reckoned; UNSCORED", **out}, indent=1) + "\n").encode())


if __name__ == "__main__":
    main()
