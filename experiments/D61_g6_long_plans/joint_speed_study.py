"""D61: commanded joint and finger speeds of PR3 and the scored G2 run against R2-17 (3.14 rad/s; fingers 15 to 225 mm/s). DEVELOPMENT; UNSCORED; 2026-12-24.

  python -B joint_speed_study.py commands ROOT      largest commanded speed by kind of movement, way back of arm B's last joint, time a limit would add
  python -B joint_speed_study.py fingers ROOT       real finger speeds from the 200 Hz openings in PR3's records
  python -B joint_speed_study.py model              the way back in the one-joint model (``arm_b_limit_model.py``)

ROOT: a checkout with the records (only read). Prints JSON. No MuJoCo.

Commands are rebuilt from ``seq_tour.py``, ``handoff.py``, ``two_arm.py``, ``sq_run.py``: every movement is half a cosine, so its peak speed is pi/2 x way / time. Arm A is driven by joint
angles: exact, except for corrections of a few millimetres. Arm B's joints 1 to 6 follow a hand pose by torque: their "command" is what the hand's path asks of the joints
(own kinematics, ``INFERENCE``). Its joint 7 is commanded directly.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from math import degrees, pi, radians  # noqa: E402
from pathlib import Path  # noqa: E402

import arm_b_last_joint as L  # noqa: E402
import arm_b_limit_model as J  # noqa: E402
import joint_kinematics as K  # noqa: E402
import joint_range_study as S  # noqa: E402
import numpy as np  # noqa: E402
from arm_moves import near, rolls_of_b  # noqa: E402

LIMIT = 180.0                                            # degrees/s = 3.14 rad/s
OPEN = -102.85                                           # mm of opening per rad of the finger drive (P2_robot_model/README.md, row 8)
PEAK = pi / 2


class Speeds:
    def __init__(self):
        self.top, self.n = defaultdict(lambda: np.zeros(7)), Counter()

    def add(self, kind: str, way_rad, seconds: float) -> None:
        self.top[kind] = np.maximum(self.top[kind], np.degrees(PEAK * np.abs(np.array(way_rad, float)) / seconds))
        self.n[kind] += 1


def straight(arm: K.Arm, q0, v, seconds: float) -> np.ndarray:
    """Peak joint speeds (degrees/s) while the hand moves by ``v`` (arm's own frame) on a straight line, half a cosine in ``seconds``."""
    p, R = arm.fk(q0)
    qs, n = [np.array(q0, float)], 40
    s = 0.5 - 0.5 * np.cos(np.pi * np.arange(n + 1) / n)
    for x in s[1:]:
        qs.append(arm.solve(p + x * np.asarray(v, float), R, qs[-1], K.URDF)[0])
    return np.degrees(np.abs(np.diff(np.array(qs), axis=0)).max(axis=0) / (seconds / n))


def arm_a(plan: dict, rec: dict, out: Speeds) -> None:
    for i, o in enumerate(plan["ops"]):
        c = o["plan"].get("chosen") or {}
        if o["op"] == "a_receive":
            start, back = np.array(o["plan"]["qA_start"]), np.array(o["plan"]["qA_retreat"])
            out.add("A retreat after giving the cube", back - start, 1.0)                                       # seq_tour h5
            q = back
            for w in map(np.array, c["waypoints"]):
                out.add("A transit, empty", w - q, max(0.3, np.abs(w - q).max() / 0.8))                         # seq_tour t1, TRANSIT_RATE
                q = w
            out.add("A closing in on the cube, 5 steps of 8 mm", (near(c["q_grasp"], c["q_app"]) - np.array(c["q_app"])) / 5, 0.2)      # seq_tour r1
        elif o["op"] == "carry":
            w = np.array(c["waypoints"])
            for k, d in enumerate(np.diff(w, axis=0)):
                out.add("A carry, cube held", d, max(6.0 / 36, np.abs(d).max() / (0.8 if k == 0 else 3.0)))      # seq_tour carry_segment_T


def at_least(torque: float) -> float:
    """Lower bound of the REAL speed (degrees/s) from the recorded largest torque above the losses (``j7_budget_used_Nm``): the controller allows at most
    2.0 + 0.2 x (2 |speed| + 1) N.m (``two_arm.py`` 567-576, with the measured speed), so a larger torque proves a larger speed."""
    return max(0.0, degrees((torque - 2.2) / 0.4))


def back_ways(plan: dict, rec: dict) -> list:
    """(side, half turn?, degrees of the way back in one second, lower bound of the real speed) for every turn made."""
    rows = L.turns_of(rec, plan)
    return [(r["side"], r["half"], abs(r["end"] - L.PRE) if r["side"] == "+x" else abs(r["end"] - r["start"]), at_least(r["torque"])) for r in rows]


def commands(root: Path) -> dict:
    E, reach = root / "experiments", json.loads(S.REACH.read_bytes())
    a, b = S.arm_a(reach), K.Arm.from_pose(*next(S.poses(reach, "B"))[1:])
    sp, fast, extra, tours, held, proven = Speeds(), Counter(), [], 0, [], defaultdict(list)
    for name, rec, plan in L.tours(root):
        if name != "PR3":
            continue
        tours += 1
        arm_a(plan, rec, sp)
        add = 0.0
        for _side, half, way, real in back_ways(plan, rec):
            proven[str(round(way / 90) * 90)].append(round(real))
            fast[f"{'half' if half else 'quarter'} turn, back {round(way / 90) * 90} degrees"] += 1
            sp.add("B way back after a turn", [0] * 6 + [radians(way)], 1.0)
            add += max(0.0, PEAK * way / LIMIT - 1.0)
        extra.append(round(add, 2))
        held += [v["move"]["rollback_rot_deg"] for v in rec["turn_logs"].values()]
        rolled = {i: r for i, r, _ in rolls_of_b(plan["steps"])}
        total = {i: t for i, _, t in rolls_of_b(plan["steps"])}
        for i, o in enumerate(plan["ops"]):
            if rolled.get(i):
                sp.add("B turning its pads by 90 degrees", [0] * 6 + [pi / 2], 1.5)
            if o["op"] == "turn":
                q = plan["steps"][i]["edge"][3]
                sp.add("B turn, layer held", [0] * 6 + [pi / 2 * (2 if q == 2 else 1)], 2.0 if q == 2 else 1.0)
                if o["side"] != "+x":
                    w = np.array(o["plan"]["chosen"]["waypoints"])
                    first = w[0].copy()
                    first[6] += radians(total[i])
                    for p, r in zip([first, *w[:-1]], w):
                        if np.abs(r - p).max() > 0:
                            sp.add("B way to and from a turn on +-y", r - p, max(0.3, np.abs(r - p).max() / 0.6))
        for v in rec["phases"].values():
            for s in (v.get("null_tau") or {}).get("steps_deg", []) if isinstance(v, dict) else []:
                sp.add("B correction before a handoff, cube held", [0] * 6 + [radians(s)], 0.1)
    ik = json.loads(sorted((E / "E8_scored_g2/results/G2-2").glob("*.json"))[0].read_bytes())["scene"]["ik"]
    pre = b.solve(b.fk(ik["B"]["q"])[0] - 0.04 * b.fk(ik["B"]["q"])[1][:, 2], b.fk(ik["B"]["q"])[1], ik["B"]["q"], K.URDF)[0]
    lines = {"B in or out by 40 mm in 1 s (receive, turn on +x, G2's approach)": straight(b, pre, 0.04 * b.fk(pre)[1][:, 2], 1.0),
             "B up or down by 100 mm in 1.5 s (making room for a carry)": straight(b, pre, [0, 0, 0.1], 1.5)}
    p, R = a.fk(ik["A"]["q"])
    _, _, at, ax = a.chain(ik["A"]["q"])
    jac = np.vstack([np.cross(ax, p - at).T, ax.T])
    lines["A pushing the cube by 6 mm in 0.5 s (pick-up from the stand, G4 only)"] = np.degrees(PEAK * np.abs(np.linalg.pinv(jac) @ [0, 0.006, 0, 0, 0, 0]) / 0.5)
    table = {k: {"count": sp.n[k], "largest_deg_s": v.round(0).tolist(), "above_180": bool((v > LIMIT + 1e-6).any())} for k, v in sp.top.items()}
    table.update({k: {"largest_deg_s": v.round(0).tolist(), "above_180": bool((v > LIMIT).any())} for k, v in lines.items()})
    P, scored = L.M.LP.FrozenPlanner(), {}
    for seed in L.SCORED:
        steps = P.plan(L.random_scramble(6, seed + 500000), L.M.RL.START_GRASP)["steps"]
        total = {i: t for i, _, t in rolls_of_b(steps)}
        ways = [abs(total[i] + L.TURN[s["edge"][3]]) if s["face_dir"] == "+x" else abs(L.TURN[s["edge"][3]]) for i, s in enumerate(steps) if s["kind"] == "turn"]
        scored[seed] = [sum(w > 120 for w in ways), round(sum(max(0.0, PEAK * w / LIMIT - 1) for w in ways), 2)]
    clean = [v for k, v in scored.items() if k < 33500]
    n = sum(fast.values())
    return {"limit_deg_s": LIMIT, "tours": tours, "movements": table,
            "way_back": {"turns": n, "real_speed_at_least_deg_s": {k: [min(v), max(v)] for k, v in sorted(proven.items())}, "by_angle": dict(sorted(fast.items())), "peak_deg_s": {str(w): round(PEAK * w, 1) for w in (90, 180, 270, 360)}, "seconds_to_stay_below_the_limit": {str(w): round(PEAK * w / LIMIT, 2) for w in (90, 180, 270, 360)},
                         "largest_turn_of_the_cube_during_it_deg": round(max(held), 4)},
            "added_seconds_per_tour": {"each": extra, "mean": round(float(np.mean(extra)), 2), "simulated_seconds_of_a_tour": round(float(np.mean([r["sim_time_s"] for n_, r, _ in L.tours(root) if n_ == "PR3"])), 0)},
            "g4_scored_first_draws": {"clean_tours": len(clean), "too_fast_ways_back": sum(v[0] for v in clean), "tours_with_one": sum(v[0] > 0 for v in clean), "mean_added_seconds": round(float(np.mean([v[1] for v in clean])), 2)},
            "g2": g2(E)}


def g2(E: Path) -> dict:
    """G2's trials with a half turn: B starts at joint 7's start angle, so the way back is the turn itself."""
    n, turns, held = defaultdict(Counter), Counter(), 0.0
    for f in sorted((E / "E8_scored_g2/results").glob("G2-*/*.json")):
        r = json.loads(f.read_bytes())
        moves = [m["move"] for m in r.get("per_move") or []]
        half = sum(m.endswith("2") for m in moves)
        key = f.parent.name + (" (reported only)" if r["reported_only"] else "")
        n[key]["trials"] += 1
        n[key]["trials_with_a_half_turn"] += half > 0
        n[key]["half_turns"] += half
        turns["scored" if not r["reported_only"] else "reported only"] += len(moves)
        n[key]["passed_with_a_half_turn"] += bool(half and r.get("pass"))
        held = max([held, *(m["rollback_rot_deg"] for m in r.get("per_move") or [] if m.get("jam_stop") is None)])
    s = Counter()
    for k, v in n.items():
        if "reported" not in k:
            s.update(v)
    return {"scored": dict(s), "by_group": {k: dict(v) for k, v in n.items()}, "turns": dict(turns), "largest_turn_of_the_cube_during_a_way_back_deg": round(held, 4)}


def fingers(root: Path) -> dict:
    """Largest speed of the opening (both fingers together) over one sample (5 ms), by phase and arm, and how long it is above the limit."""
    top, above, n, slow = defaultdict(float), Counter(), Counter(), []
    for f in sorted((root / "experiments/E9_scored_g4/pilot_r3/run/results/PR3").glob("*.signals.npz")):
        with np.load(f) as z:
            for p in sorted({k.split("|")[0] for k in z.files if k.endswith("|apA")}):
                t = z[f"{p}|t"]
                for arm in "AB":
                    if len(t) < 3:
                        continue
                    v = np.diff(z[f"{p}|ap{arm}"]) / np.diff(t)
                    k = f"{p.split('_')[0]}, arm {arm}"
                    n[k] += 1
                    top[k] = max(top[k], float(np.abs(v).max()))
                    above[k] += int((np.abs(v) > 225).any())
                    if p.startswith("TURN") and arm == "B":
                        slow.append(float(v.max()))
    keep = {k: {"phases": n[k], "largest_mm_s": round(v, 1), "phases_above_225": above[k]} for k, v in sorted(top.items(), key=lambda x: -x[1]) if v > 10}
    return {"limit_mm_s": [15, 225], "by_phase": keep, "opening_after_a_turn_mm_s": [round(min(slow), 1), round(max(slow), 1)],
            "commanded_ramp_mm_s": round(abs(OPEN) * 0.5, 1), "commanded_slow_release_mm_s": round(abs(OPEN) * 0.02, 1)}


def model() -> dict:
    out = {}
    for way in (90, 180, 270, 360):
        j = J.Joint(J.ARM + 0.002, radians(way))
        top, k = 0.0, round(1 / J.DT)
        for i in range(1, k + 601):
            x = min(i, k) / k
            j.step(radians(way) * (0.5 + 0.5 * np.cos(pi * x)), -radians(way) * pi / 2 * np.sin(pi * x))
            top = max(top, abs(degrees(j.v)))
        out[str(way)] = {"commanded_peak_deg_s": round(PEAK * way, 1), "joint_peak_deg_s": round(top, 1)}
    return out


if __name__ == "__main__":
    what = sys.argv[1]
    print(json.dumps(model() if what == "model" else {"commands": commands, "fingers": fingers}[what](Path(sys.argv[2])), indent=1))
