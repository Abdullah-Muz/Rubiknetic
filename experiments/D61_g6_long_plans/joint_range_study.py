"""D61: how far does the wider joint range reach, and what would the narrower one change? (DEVELOPMENT; UNSCORED; 2026-12-24)

  python -B joint_range_study.py kinematics ROOT            own kinematics against stored poses and stored carries
  python -B joint_range_study.py records ROOT               joints 2, 4, 6 in plans and records of G2, G3, D26, D10, PR2, PR3
  python -B joint_range_study.py corrected ROOT             the carries that leave the 1305 ranges, solved again inside them
  python -B joint_range_study.py start ROOT                 G2's start postures, solved again with both sets of ranges
  python -B joint_range_study.py planner STUDY.json         plans without the affected carry

ROOT: a checkout with the records (only read). STUDY: D49 results/reading_solver_study_2026-12-24.json. Prints JSON. No MuJoCo: nothing here checks a collision.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import arm_b_last_joint as L  # noqa: E402
import joint_kinematics as K  # noqa: E402
import numpy as np  # noqa: E402

from rubiknetic.cube_logic import parse, random_scramble  # noqa: E402

HERE = Path(__file__).resolve().parent
REACH = HERE.parents[1] / "experiments/D22_face_reach/results/reach.json"
C = np.array([0.5, 0.0, 0.3])                            # cube centre of the layout (reach.json, meta)
YAW = np.diag([-1.0, -1.0, 1.0])                         # arm B stands opposite, turned by 180 degrees, 1 m away
TO_Z = ("reorient", "A", "COAX-p97:n-x:y+y", "COAX-p97:n+z:y-y")
Y_TO_Z = ("reorient", "A", "COAX-p97:n-y:y+z", "COAX-p97:n+z:y-y")


def poses(reach: dict, arm: str):
    for g in reach["grasps"]:
        p, R = np.array(g["p"]), np.array(g["R"])
        if arm == "B":
            p, R = YAW @ (p - [1.0, 0, 0]), YAW @ R
        for s in g[f"ik_{arm}"]:
            yield g["id"], np.array(s["q"]), p, R


def arm_a(reach: dict) -> K.Arm:
    return K.Arm.from_pose(*next(poses(reach, "A"))[1:])


def carries(root: Path):
    """(round, tour, step index, plan, operation) of every carry in the compiled plans of D10, PR2 and PR3."""
    for name, rec, plan in L.tours(root):
        for i, o in enumerate(plan["ops"]):
            if o["op"] == "carry":
                yield name, rec, i, plan, o


def turn_vector(arm: K.Arm, o: dict) -> np.ndarray:
    Q, w = K.rotvec(np.array(o["plan"]["Qc"])), np.array(o["plan"]["chosen"]["waypoints"])
    first = K.rotvec(arm.fk(w[1])[1] @ arm.fk(w[0])[1].T)
    return Q * (1 if Q @ first >= 0 else -1)             # half a turn can go both ways


def kinematics(root: Path) -> dict:
    reach, out = json.loads(REACH.read_bytes()), {}
    for arm in "AB":
        ps = list(poses(reach, arm))
        k = K.Arm.from_pose(*ps[0][1:])
        e = np.array([[np.linalg.norm(k.fk(q)[0] - p) * 1000, np.degrees(np.linalg.norm(K.rotvec(R @ k.fk(q)[1].T)))] for _, q, p, R in ps])
        out[f"arm_{arm}"] = {"stored_poses": len(ps), "hand_offset_mm": (k.tool_p * 1000).round(3).tolist(), "largest_error_mm": round(float(e[:, 0].max()), 4),
                             "largest_error_deg": round(float(e[:, 1].max()), 5)}
    a, seen, worst = arm_a(reach), set(), 0.0
    for _, _, _, _, o in carries(root):
        w = np.array(o["plan"]["chosen"]["waypoints"])
        if w.tobytes() not in seen:
            seen.add(w.tobytes())
            q, why = a.carry(w[0], turn_vector(a, o), C, K.URDF)
            assert q is not None, why
            worst = max(worst, float(np.abs(q - w).max()))
    out["stored_carries_solved_again"] = {"different_carries": len(seen), "largest_difference_rad": worst}
    return out


class Span:
    def __init__(self):
        self.q, self.units = [], defaultdict(lambda: [False, False, False])

    def add(self, unit, qs):
        qs = np.atleast_2d(np.array(qs, float))
        self.q.append(qs)
        for k, j in enumerate((1, 3, 5)):
            self.units[unit][k] |= bool(((qs[:, j] < K.SPEC[j, 0] - 1e-6) | (qs[:, j] > K.SPEC[j, 1] + 1e-6)).any())

    def report(self) -> dict:
        d = np.degrees(np.vstack(self.q))
        out = {f"joint_{j + 1}_deg": [round(float(d[:, j].min()), 1), round(float(d[:, j].max()), 1)] for j in (1, 3, 5)}
        return {**out, "units": len(self.units), "units_outside_1305": {f"joint_{j}": sum(u[k] for u in self.units.values()) for k, j in enumerate((2, 4, 6))}}


def records(root: Path) -> dict:
    E, out = root / "experiments", {}
    g2, without = {"A": Span(), "B": Span()}, 0
    for f in sorted((E / "E8_scored_g2/results").glob("G2-*/*.json")):
        ik = (json.loads(f.read_bytes()).get("scene") or {}).get("ik")
        if ik is None:
            without += 1
            continue
        for a in "AB":
            g2[a].add(f.stem, ik[a]["q"])
    out["G2, pose at the grasp"] = {**{f"arm_{a}": s.report() for a, s in g2.items()}, "records_without_any_joint_angle": without}
    n = Counter()
    for f in (E / "G3_env").rglob("*.json"):
        t = f.read_bytes()
        n["json files"] += 1
        n["with a joint pose"] += b'"ik": {' in t or b'"q": [' in t or b'"qpos": [' in t
    out["G3"] = dict(n)
    d26 = {"A": Span(), "B": Span()}
    for f in ("transit_plan", "tour_plan", "turn_plan"):
        d = json.loads((E / f"D26_handoff_pilot/results/{f}.json").read_bytes())

        def walk(o, arm, unit):
            if isinstance(o, dict):
                for k, v in o.items():
                    walk(v, "B" if k in ("qB", "B_start") or (f == "turn_plan" and k == "sides") else "A" if k.startswith("qA") else arm, unit)
            elif isinstance(o, list):
                if len(o) == 7 and all(isinstance(x, (int, float)) for x in o):
                    d26[arm].add(unit, o)
                else:
                    for x in o:
                        walk(x, arm, unit)
        walk(d, "A", f)
    out["D26, plans"] = {f"arm_{a}": s.report() for a, s in d26.items()}
    spans, guard, ended = defaultdict(Span), defaultdict(float), defaultdict(Counter)
    for name, rec, plan in L.tours(root):
        t, hit = rec["trial_id"], False
        for o in plan["ops"]:
            p, c = o["plan"], o["plan"].get("chosen") or {}
            if o["op"] == "a_receive":
                q = [p["qA_start"], p["qA_retreat"], *c["waypoints"], c["q_app"], c["q_grasp"]]
                spans[name, "B"].add(t, p["qB"][rec["hold"]])
            elif o["op"] == "carry":
                q = c["waypoints"]
            else:
                if o["op"] == "turn":
                    spans[name, "B"].add(t, [*c.get("waypoints", []), c["q_grasp"]])
                continue
            spans[name, "A"].add(t, q)
            hit |= bool(K.outside(np.array(q)).any())
        ended[name][("outside" if hit else "inside") + (", completed" if rec["ops_completed"] == len(plan["ops"]) else ", not completed")] += 1
        for x in [*rec["handoff_logs"].values(), *rec.get("carry_logs", {}).values()]:
            if "start_guard" in x:
                guard[name] = max(guard[name], x["start_guard"]["start_dev_rad"])
    for (name, a), s in spans.items():
        out.setdefault(name, {})[f"arm_{a}"] = s.report()
    for name in ended:
        n = [bool(K.outside(np.array(o["plan"]["chosen"]["waypoints"])).any()) for r, _, _, _, o in carries(root) if r == name]
        out[name].update({"tours_by_arm_A": dict(ended[name]), "carries": len(n), "carries_outside": sum(n), "largest_start_deviation_of_arm_A_in_the_record_deg": round(float(np.degrees(guard[name])), 2)})
    return out


def corrected(root: Path) -> dict:
    reach = json.loads(REACH.read_bytes())
    a, rows, kinds, clear = arm_a(reach), {}, Counter(), []
    for name, _, i, plan, o in carries(root):
        c = o["plan"]["chosen"]
        w = np.array(c["waypoints"])
        out = bool(K.outside(w).any())
        e = tuple(plan["steps"][i]["edge"])
        kinds[" ".join(e[2:]).replace("COAX-", "") + (", outside" if out else ", inside")] += 1
        if not out:
            continue
        clear.append((c["clear_m"], c.get("stand_clear_no_hull_m", np.inf)))              # D10 came before the stand check
        key = w[0].round(6).tobytes()
        if key in rows:
            rows[key]["uses"] += 1
            continue
        q, why = a.carry(w[0], turn_vector(a, o), C, K.SPEC)
        row = {"uses": 1, "outside_before": int(K.outside(w).sum()), "solved_inside": q is not None, "why": why}
        if q is not None:
            shift = max(float(np.linalg.norm(a.chain(x)[2] - a.chain(y)[2], axis=1).max()) for x, y in zip(q, w))
            p, R = a.fk(q[-1])
            now, ep, er = a.solve(p - 0.04 * R[:, 2], R, q[-1], K.SPEC)
            ways = {}
            for d, v in {"+z": [0, 0, 1], "-x+z": [-0.5 ** 0.5, 0, 0.5 ** 0.5], "-x": [-1, 0, 0], "out": -R[:, 2]}.items():
                x, ok = now, ep <= K.IK_POS and er <= K.IK_ROT
                for s in np.linspace(0, 1, 9)[1:]:
                    x, e1, e2 = a.solve(p - 0.04 * R[:, 2] + s * 0.08 * np.array(v, float), R, x, K.SPEC)
                    ok = ok and e1 <= K.IK_POS and e2 <= K.IK_ROT
                ways[d] = bool(ok)
            row.update({"largest_joint_change_deg": round(float(np.degrees(np.abs(q - w).max())), 1), "largest_step_rad": round(float(np.abs(np.diff(q, axis=0)).max()), 3),
                        "end_deg": np.degrees(q[-1]).round(1).tolist(), "end_before_deg": np.degrees(w[-1]).round(1).tolist(),
                        "largest_shift_of_a_joint_mm": round(shift * 1000, 1), "retreat_and_ways_back_solved": ways})
        rows[key] = row
    g = next(g for g in reach["grasps"] if g["id"] == TO_Z[3])
    found = []
    rng = np.random.default_rng(886000)
    for R in (np.array(g["R"]), np.array(g["R"]) @ np.diag([-1.0, -1, 1])):
        for _ in range(60):
            q, ep, er = a.solve(np.array(g["p"]), R, rng.uniform(-np.pi, np.pi, 7), K.SPEC)
            if ep <= K.IK_POS and er <= K.IK_ROT:
                found.append(q)
    room = lambda q: float(np.degrees(np.minimum(q - K.SPEC[:, 0], K.SPEC[:, 1] - q).min()))  # noqa: E731
    P = L.M.LP.FrozenPlanner()
    aa = {gid for x in P.allowed for gid in x[1:] if str(gid).startswith("COAX-p97")}
    best = {}
    for gid, q, _, _ in poses(reach, "A"):
        if gid in aa:
            best.setdefault(gid, []).append(bool(not K.outside(q)[0]))
    bb = {gid for x in P.allowed for gid in x[1:] if str(gid).startswith("COAX-c1")}
    bestb = {}
    for gid, q, _, _ in poses(reach, "B"):
        if gid in bb:
            bestb.setdefault(gid, []).append(bool(not K.outside(q)[0]))
    return {"carries": dict(kinds), "affected_solved_again": list(rows.values()), "stored_clearance_of_the_affected_mm": {"any": round(min(x for x, _ in clear) * 1000, 1), "stand": round(min(y for _, y in clear) * 1000, 1)},
            "grasp_from_above": {"starts_tried": 120, "solved_inside": len(found), "with_more_than_10_deg_room": sum(room(q) > 10 for q in found), "largest_room_deg": round(max(map(room, found)), 1)},
            "stored_solutions_inside_1305": {"arm A": {k: f"{sum(v)} of {len(v)}" for k, v in sorted(best.items())}, "arm B": {k: f"{sum(v)} of {len(v)}" for k, v in sorted(bestb.items())}}}


SEEDS = ([0, -0.247, 0, 0.909, 0, 1.15644, 0], [0, 0.3, 0, 1.2, 0, 0.9, 0], [0, 0.0, 0, 1.6, 0, 1.6, 0], [0, -0.5, 0, 0.8, 0, 1.3, 0], [0, 0.5, 0, 1.8, 0, 1.3, 0],
         [0, 0.2, 0, 2.2, 0, 2.0, 0])                    # layout.SEEDS


def start(root: Path) -> dict:
    """G2's start postures (the same layout serves G3 and G4) as ``layout.solve`` finds them: six starts of the search, the one with the smallest error wins. The errors are
    around 1e-7, so which start wins cannot be repeated exactly; each start is therefore compared by itself."""
    reach = json.loads(REACH.read_bytes())
    ik = json.loads(sorted((root / "experiments/E8_scored_g2/results/G2-2").glob("*.json"))[0].read_bytes())["scene"]["ik"]
    bare, sensor, d = arm_a(reach), K.Arm.from_pose(*next(poses(reach, "B"))[1:]), lambda q: np.degrees(q).round(1).tolist()
    p, R = np.array(ik["A"]["gripper_base"]), np.column_stack([[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0]])
    qz = K.rotvec(np.array(next(o["plan"]["Qc"] for _, _, i, plan, o in carries(root) if tuple(plan["steps"][i]["edge"]) == TO_Z)))
    rows = []
    for s in SEEDS:
        a, b = bare.solve(p, R, s, K.URDF), bare.solve(p, R, s, K.SPEC)
        w, _ = bare.carry(b[0], qz, C, K.SPEC)
        rows.append({"wide_deg": d(a[0]), "error": float(a[1] + 0.001 * a[2]), "narrow_deg": d(b[0]), "error_narrow": float(b[1] + 0.001 * b[2]), "same": bool(np.abs(a[0] - b[0]).max() < 1e-9),
                     "then_carry_x_to_z_inside_1305": w is not None, "largest_joint_2_of_it_deg": None if w is None else round(float(np.degrees(w[:, 1].max())), 1)})
    rec = np.array(ik["A"]["q"])
    mirror = rec * [-1, 1, -1, 1, -1, 1, -1]             # the layout is symmetric: left and right elbow are equal, rounding decides
    from_start = [int(k) for k, s in enumerate(SEEDS) if min(np.abs(bare.solve(p, R, s, K.URDF)[0] - x).max() for x in (rec, mirror)) < 1e-3]
    Rb = YAW @ np.column_stack([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]]) @ (np.diag([-1.0, -1, 1]) if ik["B"]["roll180"] else np.eye(3))
    pb = YAW @ (np.array(ik["B"]["gripper_base"]) - [1.0, 0, 0])
    b = [sensor.solve(pb, Rb, ik["B"]["q"], r)[0] for r in (K.URDF, K.SPEC)]
    back = [sensor.solve(pb - 0.04 * Rb[:, 2], Rb, q, r)[0] for q, r in zip(b, (K.URDF, K.SPEC))]
    return {"arm_A_record_deg": d(rec), "arm_A_record_comes_from_start": from_start, "arm_A_starts": rows,
            "arm_B": {"record_deg": d(np.array(ik["B"]["q"])), "40_mm_back_deg": d(back[0]), "changed_by_the_ranges_rad": float(max(np.abs(b[0] - b[1]).max(), np.abs(back[0] - back[1]).max()))}}


def planner(study: Path) -> dict:
    P = L.M.LP.FrozenPlanner()
    d = json.loads(study.read_bytes())
    sets = {"6 turns, 200 offline draws 178000-178199": [random_scramble(6, 178000 + j) for j in range(200)],
            "19 or 20 turns, 100 solver solutions of random states": [parse(r["solution"]) for r in d["uniform"]["rows"][:100]]}
    full, out = set(P.allowed), {}
    for label, gone in {"all 17 steps": set(), "without the affected carry (x to z)": {TO_Z}, "without both carries to the grasp from above": {TO_Z, Y_TO_Z}}.items():
        assert gone <= full
        P.allowed = full - gone
        for name, seqs in sets.items():
            n, none = [], 0
            for m in seqs:
                p = P.plan(m, L.M.RL.START_GRASP)
                if p is None:
                    none += 1
                else:
                    k = Counter(s["kind"] for s in p["steps"])
                    n.append((k["handoff"], k["reorient"], len(p["steps"]) + 1, sum(tuple(s["edge"]) == TO_Z for s in p["steps"])))
            a = np.array(n, float)
            out.setdefault(name, {})[label] = {"planned": len(n), "without_a_plan": none, **({} if not n else dict(zip(("handoffs", "carries", "operations", "affected_carries"), a.mean(0).round(2).tolist()))),
                                               **({} if not n else {"operations_max": int(a[:, 2].max()), "plans_with_the_affected_carry": int((a[:, 3] > 0).sum())})}
    return out


if __name__ == "__main__":
    what = {"kinematics": kinematics, "records": records, "corrected": corrected, "start": start, "planner": planner}[sys.argv[1]]
    print(json.dumps(what(Path(sys.argv[2])), indent=1))
