"""D79: the smallest real gaps at arm B's side turns in the ten plans of practice round 4, once with the planned postures and once with arm B's elbow where it really stood (UNSCORED; static geometry; a simulation step raises an error).

  python -B gaps.py --code CODE --model xarm7_g2_1305+.xml --tours s28173,s28174      adds to results/gaps_round4.json

CODE: a folder with the frozen program and the robot model, only read. Every gap is measured by D64's gap_measure.py, unchanged (Measure.arm_path, begin, pose, end; its own op_turn gives the planned values). The scored plans are not read: only pilot_r4 is.
Postures of arm B
  grip, turn, open hand   from the record of this very turn (from_records.py); and the same with 15 % less and 15 % more swing
  last 40 mm              from the recorded posture before it to the one at the grip
  way there, way back     the records hold the posture at both ends (waiting place, approach, grip), not in between. In between it is reckoned by the program's own force law (D78), begun at the recorded posture and held against the recorded one at the end;
                          and the same with the elbow swung 5 and 10 degrees further to both sides
The last joint stands where the program told it, so the hand is rolled as recorded.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path[:0] = [str(HERE), str(E / "D64_scored_plan_checks")]
import swing as W  # noqa: E402
import roll_check as RC78  # noqa: E402
from from_records import grasp, posture, turns, waiting  # noqa: E402
from tour_posture import Tour  # noqa: E402

BAND = (-10, -5, 0, 5, 10)                                     # degrees of swing beside the reckoned posture (length in joints 1 to 6)
CLASSES = ("arm_arm", "robot_cube", "self_B", "robot_table", "robot_stand")


def ways(F, o, q_grip, shift) -> dict:
    """Arm B's postures on the way to the side and back, by turn_y's commands (tp; tr_ after the turn), thinned to 0.005 radians. The way back begins at the recorded grip, beside the plan by ``shift`` as the cube is there."""
    c = o["plan"]["chosen"]
    way, (pg, Rg), out = [np.array(q, float) for q in c["waypoints"]], grasp(c), {}
    app = pg - RC78.APPROACH * Rg[:, 2]
    F.kept = [F.q.copy()]
    F.path([F.q.copy(), way[0]])
    F.path(way)
    F.rest(0.5)
    out["way there"] = [*F.kept, F.q.copy()]
    F.q[:], F.v[:], F.q0[:], F.p_d, F.a_d = q_grip, 0, way[-1], pg + shift, Rg[:, 2].copy()
    F.Ip[:], F.Ir[:] = 0, 0
    F.rest(0.3)
    F.kept = [F.q.copy()]
    F.line(app + shift, 1.0)
    F.line(app, 0.5)
    F.path([F.q.copy(), *way[::-1]])
    F.q0, F.a_d = way[0].copy(), F.arm(way[0])[1][:, 2].copy()
    F.rest(0.5)
    out["way back"] = [*F.kept, F.q.copy()]
    return out


def far(arm, postures, way) -> float:
    """Largest distance of a link from the nearest planned posture's, over the way."""
    plan = np.array([W.points(arm, a + k * (b - a)) for a, b in zip(way[:-1], way[1:]) for k in np.linspace(0, 1, max(2, int(np.abs(b - a).max() / 0.02)))])
    return round(float(max(np.linalg.norm(plan - W.points(arm, q), axis=2).max(1).min() for q in postures)), 1)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--code", required=True, type=Path)
    a.add_argument("--model", required=True)
    a.add_argument("--tours", required=True)
    a.add_argument("--mirror", action="store_true", help="only this: the planned ways with the elbow swung as far as at the grip, to the real side and to the other one; writes results/mirror.json")
    a = a.parse_args()
    import gap_measure as G

    class Real(G.Measure):
        quiet, last, stood, found = False, None, [], []

        def pose(self, roles, corotating=None, at=None):
            if self.quiet:
                self.n += 1
                return None
            return super().pose(roles, corotating, at)

        def op_turn(self, o, qA, roll, depths):
            again, self.last = self.last is o, o                                       # the second call for the same turn is "still turned", which was never flown
            if o["side"] == "+x" or again:
                return super().op_turn(o, qA, roll, depths)
            t0, self.quiet = time.perf_counter(), False
            rows = super().op_turn(o, qA, dict(roll), depths)
            tag, got = self.stood.pop(0)
            row = {"tour": self.tour, "tag": tag, "side": o["side"], "move": o["move"], "planned": {r["path"]: {c: r["real_mm"][c] for c in CLASSES} for r in rows[0] if "real_mm" in r}, "real": self.with_elbow(o, qA, got)}
            self.found.append(row)
            self.quiet = True
            print(self.tour, tag, o["side"], o["move"], f"{time.perf_counter() - t0:.0f} s", flush=True)
            return rows

        def with_elbow(self, o, qA, got):
            ch, one, sc, arm, out = o["plan"]["chosen"], {"A": "grasp", "B": "free"}, self.sc, self.fk, {}
            way, shift = [np.array(q, float) for q in ch["waypoints"]], np.array([-self.cube_x, 0, 0])          # arm B's own axes
            (_, q_wait), (_, q_end), (s_grip, q_grip), (_, q_after) = got

            if a.mirror:                                                                    # never flown: how much does the planned figure say by itself?
                rows = {}
                for k in (-1.0, 1.0):
                    n, L = None, []
                    for q in way[::-1]:
                        m = W.free(arm, q)[0]
                        n = m if n is None or m @ n > 0 else -m
                        L.append(W.swung(arm, q, k * s_grip, n))
                    rows[k] = self.arm_path("B", L[::-1], "A", qA, "open", "closed", one, "mirror")["real_mm"]["arm_arm"]
                return rows

            def least(rows):
                return {c: min((r["real_mm"][c], k) for k, r in rows.items()) for c in CLASSES}
            F = Tour(arm, way[0], "c1")                                                    # the ways: the program's own force law, begun at the recorded posture, held against the recorded one at the end
            F.q[:] = [*q_wait[:6], way[0][6]]
            to = lambda q: W.put(arm, q, arm(q)[0] + shift, arm(q)[1][:, 2], 6)  # noqa: E731
            lists = ways(F, o, to(q_grip), shift)
            seen = {"way there": q_end, "way back": q_after}
            for name, W_ in lists.items():
                thin = [W_[0]]                                                             # a posture every 0.03 radians; D64's own steps of 0.01 fill the gaps
                for q in W_[1:]:
                    if np.max(np.abs(q - thin[-1])) >= 0.03:
                        thin.append(q)
                W_, rows = [*thin, W_[-1]], {}
                for d in BAND:
                    L, n = [], None
                    for q in W_[::-1]:
                        m = W.free(arm, q)[0]
                        n = m if n is None or m @ n > 0 else -m
                        L.append(W.swung(arm, q, np.radians(d), n) if d else q)
                    rows[d] = self.arm_path("B", L[::-1], "A", qA, "open", "closed", one, name)
                out[name] = {**least(rows), "as reckoned": {c: rows[0]["real_mm"][c] for c in CLASSES}, "where": rows[0]["where"].get("arm_arm"), "of postures": len(W_), "elbow at the end against the record, mm": round(float(np.linalg.norm(W.points(arm, W_[-1]) - W.points(arm, seen[name]), axis=1).max()), 1),
                             "elbow off the plan on the way, at most, mm": far(arm, W_, way)}
            out["last 40 mm"] = least({1.0: self.arm_path("B", [to(q_end), to(q_grip)], "A", qA, "open", "closed", one, "last 40 mm")})
            turn, hand, nf = {}, {}, -np.array(ch["R_grasp"], float)[:, 2]
            half = 180 if o["move"].endswith("2") else 90
            for k in (0.85, 1.0, 1.15):
                qg = to(W.swung(arm, q_grip, (k - 1) * s_grip))
                sc.set_arm("A", qA, "closed")                                                # from here as in D64's op_turn
                sc.set_arm("B", qg, "closed")
                sc.set_cube("split", nf)
                self.mj.mj_kinematics(sc.m, sc.d)
                r0 = sc.d.xmat[sc.gb["B"]].reshape(3, 3).copy()
                self.begin()
                for ang in range(-half, half + 1, G.TURN_DEG):
                    q = qg.copy()
                    q[6] += np.radians(ang)
                    sc.set_arm("B", q, "closed")
                    self.mj.mj_kinematics(sc.m, sc.d)
                    sc.set_cube("split", nf, sc.d.xmat[sc.gb["B"]].reshape(3, 3) @ r0.T)
                    self.pose({"A": "grasp", "B": "grasp"}, corotating="B", at=["degrees", ang])
                turn[k] = self.end("turn")
                sc.set_cube("full")
                self.begin()
                for ang in range(-half, half + 1, G.OPEN_DEG):
                    q = qg.copy()
                    q[6] += np.radians(ang)
                    sc.set_arm("B", q, "open")
                    self.pose(one, at=["degrees", ang])
                hand[k] = self.end("open hand")
            out["turn"], out["open hand rolls back"] = least(turn), least(hand)
            return out

    arm, me = RC78.Arm(a.model), None
    me = Real(a.code.resolve())
    me.fk = arm
    f = HERE / "results/gaps_round4.json"
    for tour in a.tours.split(","):
        rec = json.loads((E / f"E9_scored_g4/pilot_r4/run/results/PR4/{tour}.json").read_bytes())
        assert "pilot_r4" in rec["plan"]
        ops = json.loads((E / rec["plan"].split("experiments/")[-1]).read_bytes())["ops"]
        real = []
        for tag, o in turns(rec):
            pe, c = rec["phase_end_core_pose"], o["plan"]["chosen"]
            before, grip = posture(arm, c, pe[f"TP_{tag}"], RC78.APPROACH), posture(arm, c, pe[f"TA_{tag}"], 0.0)
            real.append((tag, (waiting(arm, c, pe[f"Z_{tag}"]), before, grip, waiting(arm, c, pe[f"TR_{tag}"]))))
        me.tour, me.stood, me.found, me.last, me.quiet = tour, real, [], None, True
        me.plan(ops, ["c1"])
        assert not me.stood, "every recorded turn has its place in the plan"
        if a.mirror:
            f = HERE / "results/mirror.json"
            f.write_bytes((json.dumps({"what": "D79 gaps.py --mirror; smallest gap arm to arm in mm on the planned ways to the side, elbow swung by -1 and +1 times the recorded swing at the grip, all along; neither was flown like this; UNSCORED", "turns": [{**{k: t[k] for k in ("tour", "tag", "side")}, "arm to arm": t["real"]} for t in me.found]}, indent=1) + "\n").encode())
            continue
        old = json.loads(f.read_bytes()) if f.is_file() else {"what": "D79 gaps.py; mm; in real: [smallest gap, share of the swing at which it is]; UNSCORED", "turns": []}
        old["turns"] = [r for r in old["turns"] if r["tour"] != tour] + me.found
        f.write_bytes((json.dumps(old, default=float) + "\n").encode())


if __name__ == "__main__":
    main()
