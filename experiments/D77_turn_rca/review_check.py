"""Independent check of D77 (REVIEW_2027-01-01.md). Reads the raw records, the plans and the links' places in the robot's model file; uses none of D77's programs. UNSCORED; no simulation, no planner.

  python -B review_check.py --aim-records DIR --model xarm7_g2_1305+.xml      (both are not in the repository); writes results/review_check.json

Hand = arm B's hand against arm A's, cube = the cube in arm A's hand, both as rotation vectors in arm A's axes from the nearest square place; third number = about the turn's axis.
"""
from __future__ import annotations

import argparse
import glob
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as Ro
from scipy.stats import rankdata

HERE = Path(__file__).resolve().parent
E = HERE.parent
ROUNDS = (("D10", "pilot_d10"), ("PR2", "pilot_r2"), ("PR3", "pilot_r3"), ("PR4", "pilot_r4"))
TWO = {("s28173", "t14"), ("s28151", "t18")}
PHASES = ("Z", "TP", "TA", "TURN", "TR")
RATE, DEEP, SENSOR = 0.6, 0.040, 0.035                                 # seq_tour.B_RATE, APPROACH; two_arm's force sensor
DRAG, FRICTION, SPRING = np.array([10, 10, 5, 5, 5, 2.0]) + 1, 1.0, 2.0    # the model's joints + D_Q; the model's friction; K_Q


def crook(R) -> np.ndarray:
    R = np.asarray(R, float)
    return np.degrees(Ro.from_matrix(R @ np.round(R).T).as_rotvec())


def read(aim: str) -> list:
    todo = [(s, f) for s, d in ROUNDS for f in sorted(glob.glob(f"{E}/E9_scored_g4/{d}/run/results/{s}/s*.json"))] + [("AIM3", f) for f in sorted(glob.glob(f"{aim}/aim3/d??????/SEALED_tour.json"))]
    rows = []
    for s, f in todo:
        r = json.loads(Path(f).read_bytes())
        P, n, prev, first, sig = r["phase_end_core_pose"], 0, None, True, np.load(f[:-5] + ".signals.npz")
        for tag, L in r["turn_logs"].items():
            n += 1
            if not L.get("move") or f"TA_{tag}" not in P or f"TURN_{tag}" not in P:
                continue
            A = np.array(P[f"TA_{tag}"]["A"]["R"])
            side, d, c0, c1 = L.get("side", "+x"), 1 if L["face"].endswith("'") else -1, crook(A), crook(P[f"TURN_{tag}"]["A"]["R"])
            hand = {q: crook(np.array(P[f"{q}_{tag}"]["A"]["R"]) @ np.array(P[f"{q}_{tag}"]["B"]["R"]).T)[2] for q in PHASES if f"{q}_{tag}" in P}
            last = ([""] + [x for x in list(P)[:list(P).index(f"TA_{tag}")] if x.split("_")[0] in ("R6", "TURN", "C2")])[-1]
            t, ap = sig[f"TURN_{tag}|t"], sig[f"TURN_{tag}|apB"]
            shut = ap[(t > t[0] + 1.5) & (ap < 65)]
            x = {"set": s, "tour": r["hold"] and (Path(f).parent.name if s == "AIM3" else Path(f).stem), "one": r["hold"] == "c1", "n": n, "tag": tag, "face": L["face"], "half": L["face"].endswith("2"), "side": side, "first": side != "+x" and first, "drift": L["move"]["nontarget_drift_deg"],
                 "twist": L["move"]["core_rot_deg"], "lean": -c0[2] * d, "hand": hand, "b": abs(hand["TA"]), "fingers": float(np.median(shut)) if len(shut) else None, "fresh": last.startswith("R6")}
            x["gap"] = abs(hand["TA"] - c0[2])                       # arm B's hand against the CUBE, about the turn's axis
            before = [st["residual_max_deg"] for st in r["stages"] if st.get("residual_max_deg") is not None and st.get("t", 1e9) <= P[f"TA_{tag}"]["t"]]
            x["inside"] = before[-1] if before else None             # largest misfit of a piece against the core at the last stage before the turn
            if prev is not None:                                     # the crookedness that the turn before left, in the axes of arm A's present grip
                x["left"] = -float((np.round(A) @ prev[0].T @ prev[1])[2]) * d
            at = (r.get("turn_places") or {}).get(f"TURN_{tag}")
            if at:                                                   # round 4's log: what closing the grip does to the cube
                x["closing"] = crook(at["gripped"]["cube_R"]) - crook(at["before the grip"]["cube_R"])
            rows.append(x)
            prev, first = (np.round(np.array(P[f"TURN_{tag}"]["A"]["R"])), c1), first and side == "+x"
    return rows


def r_p(U: list, x: str, y: str, rng, rank=False) -> dict:
    """Half and quarter turns each from their own mean; chance by the signs of whole tours."""
    a, b, h = (np.array([float(u[k]) for u in U]) for k in (x, y, "half"))
    if rank:
        a, b = rankdata(a), rankdata(b)
    for v in set(h):
        a[h == v] -= a[h == v].mean()
        b[h == v] -= b[h == v].mean()
    who = np.array([u["tour"] for u in U])
    s = np.array([(a * b)[who == w].sum() for w in sorted(set(who))])
    draws = np.abs(rng.choice([-1, 1], (50000, len(s))) @ s)
    return {"r": round(float(a @ b / np.sqrt((a @ a) * (b @ b))), 2), "p": round(float(1 + (draws >= abs(s.sum()) - 1e-12).sum()) / 50001, 5), "n": len(U)}


def told(U: list, f) -> float:
    X, y, w = np.array([f(u) for u in U], float), np.array([u["drift"] for u in U]), np.array([u["tour"] for u in U])
    e = np.zeros(len(y))
    for q in set(w):
        e[w == q] = y[w == q] - X[w == q] @ np.linalg.lstsq(X[w != q], y[w != q], rcond=None)[0]
    return round(float(1 - e @ e / ((y - y.mean()) ** 2).sum()), 2)


class Arm:
    def __init__(self, model: str):
        def way(b, path):
            for c in b.findall("body"):
                if c.get("name") == "xarm_gripper_base_link":
                    return [*path, c]
                if (q := way(c, [*path, c])):
                    return q
            return None
        num = lambda s, d: np.array((s or d).split(), float)  # noqa: E731
        self.links = [(num(b.get("pos"), "0 0 0"), Ro.from_quat(num(b.get("quat"), "1 0 0 0")[[1, 2, 3, 0]]).as_matrix(), b.find("joint") is not None) for b in way(ET.parse(model).getroot().find("worldbody"), [])]
        p, R, _ = self.links[-1]
        self.links[-1] = (p + R @ [0, 0, SENSOR], R, False)

    def __call__(self, q):
        R, p, i, ax, at = np.diag([-1.0, -1, 1]), np.array([1.0, 0, 0]), 0, [], []
        places = []
        for pos, turn, joint in self.links:
            p, R = p + R @ pos, R @ turn
            places.append(p)
            if joint:
                ax.append(R[:, 2])
                at.append(p)
                R, i = R @ Ro.from_rotvec([0, 0, q[i]]).as_matrix(), i + 1
        self.places = np.array(places)
        return p, R, np.array([np.cross(a, p - c) for a, c in zip(ax[:6], at[:6])]).T, np.array(ax[:6]).T


def about(R, W) -> float:
    S = W.T @ R
    return float(np.degrees(np.arctan2(S[1, 0] - S[0, 1], S[0, 0] + S[1, 1])))


def swing_in(arm: Arm, c: dict, dt=0.01) -> dict:
    """Arm B's way to the side: place and axis exactly as told; the one motion left to six joints goes where drag, friction and the weak spring need least. Nothing is fitted."""
    way, W, pg = [np.array(q) for q in c["waypoints"]], np.array(c["R_grasp"]), np.array(c["p_grasp"])
    q = way[0].copy()
    ad = W[:, 2]

    def go(pd, axis, q7, q0):
        new = q.copy()
        for k in range(3):
            p, R, Jp, Jr = arm(new)
            a = R[:, 2]
            B = np.linalg.svd(np.outer(a, a))[0][:, 1:]
            J = np.r_[Jp, B.T @ Jr * 0.3]
            new[:6] += np.linalg.pinv(J) @ np.r_[pd - p, B.T @ np.cross(a, axis) * 0.3]
            if k == 0:
                free = np.linalg.svd(J)[2][-1]
        step = new[:6] - q[:6]
        cost = lambda x: (DRAG * (step + x * free) ** 2 / (2 * dt) + FRICTION * abs(step + x * free) + SPRING * (new[:6] + x * free - q0[:6]) ** 2 / 2).sum()  # noqa: E731
        lo, hi = -0.05, 0.05
        for _ in range(60):
            m, n = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
            lo, hi = (lo, n) if cost(m) < cost(n) else (m, hi)
        q[:6], q[6] = new[:6] + (lo + hi) / 2 * free, q7
    soft = lambda s: 0.5 - 0.5 * np.cos(np.pi * np.arange(1, round(s / dt) + 1) / round(s / dt))  # noqa: E731
    for a, b in zip(way[:-1], way[1:]):
        for u in soft(max(0.3, float(np.abs(b - a).max()) / RATE)):
            t = a + u * (b - a)
            p, R, *_ = arm(t)
            go(p, R[:, 2], t[6], t)
    end, app = arm(way[-1])[0], pg - DEEP * ad
    for a, b, s in ((end, end, 0.5), (end, app, 0.5)):
        for u in soft(s):
            go(a + u * (b - a), ad, q[6], way[-1])
        if a is b:
            before = about(arm(q)[1], W)
    for a, b, s in ((app, pg, 1.0), (pg, pg, 1.0)):
        for u in soft(s):
            go(a + u * (b - a), ad, q[6], way[-1])
    arm(q)
    real = arm.places
    arm(c["q_grasp"])
    off = (real - arm.places) * 1e3
    far = int(np.linalg.norm(off, axis=1).argmax())
    return {"largest distance of a joint from the plan, mm, and its x, y, z": [round(float(np.linalg.norm(off[far]))), off[far].round().tolist()], "40 mm before the grip": round(before, 2), "at the grip": round(about(arm(q)[1], W), 2), "joints minus plan at the grip": np.degrees(q - np.array(c["q_grasp"])).round(1).tolist()}


def rule(F: list, factor, noise, rng, which: str) -> float:
    """How often a copy with the true drift ``factor`` x flown and a neutral twist passes."""
    d, w = (np.array([u[k] for u in F]) for k in ("drift", "twist"))
    D, W = abs(np.array(factor) * d + rng.normal(0, noise[0], (100000, len(d)))), abs(w + rng.normal(0, noise[1], (100000, len(d))))
    ok = (D ** 2).sum(1) <= 2 / 3 * (d ** 2).sum()
    if which in ("D77", "D78"):
        ok &= ((D - d).max(1) <= 0.1) & ((W - w).max(1) <= 0.3)
    if which == "D78":
        ok &= ((D < d).sum(1) >= 3) & ((W ** 2).sum(1) <= 1.05 * (w ** 2).sum())
    if which == "proposed":
        bad = d > 0.4
        ok &= ((D < d)[:, bad].sum(1) >= 3) & ((W ** 2).sum(1) <= 1.25 * (w ** 2).sum()) & (D.max(1) <= 1.0) & (W.max(1) <= 2.0) & ((D - d)[:, ~bad].mean(1) <= 0.1)
        rest = d < 0.9                                               # and not by s28173 t14 alone
        ok &= (D[:, rest] ** 2).sum(1) <= 0.8 * (d[rest] ** 2).sum()
    return round(float(ok.mean()), 2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aim-records", required=True)
    ap.add_argument("--model", required=True)
    a = ap.parse_args()
    rng, T, arm = np.random.default_rng(1), read(a.aim_records), Arm(a.model)
    S = [u for u in T if u["one"]]
    pick = lambda U, side, half=None: [u for u in U if u["side"] == side and half in (None, u["half"])]  # noqa: E731
    rest = lambda U: [u for u in U if (u["tour"], u["tag"]) not in TWO]  # noqa: E731
    O: dict = {"turns": [len(T), len(S), len({u["tour"] for u in S})]}
    O["1 recorded: hand about the turn's axis at the end of each phase (mean, smallest, largest), fingers mm"] = {f"{s} {'first' if f else 'later'}": [len(U), {q: [round(float(g([u["hand"][q] for u in U if q in u["hand"]])), 2) for g in (np.mean, np.min, np.max)] for q in PHASES}, round(float(np.mean([u["fingers"] for u in U if u["fingers"]])), 2)]
        for s in ("+y", "-y") for f in (True, False) for U in [[u for u in T if u["side"] == s and u["first"] == f]]}
    ways, off = {}, [0.0, 0.0]
    for _, d in ROUNDS:
        for g in glob.glob(f"{E}/D28_g4_planner/results/compiled/{d}/seq_*.json"):
            for o in json.loads(Path(g).read_bytes())["ops"]:
                if o["op"] == "turn" and o["side"] != "+x":
                    c = o["plan"]["chosen"]
                    p, R, *_ = arm(c["q_grasp"])
                    off = [max(off[0], abs(about(R, np.array(c["R_grasp"])))), max(off[1], float(np.linalg.norm(p - c["p_grasp"])) * 1e3)]
                    ways.setdefault(o["side"], c)
    O["1 plan: largest roll (degrees) and miss (mm) of the planned joints against the planned grasp"] = off
    O["1 reckoned (sign about arm B's axis, opposite to the recorded)"] = {s: swing_in(arm, c) for s, c in ways.items()}
    q = lambda U, x, y="drift": {"all": r_p(U, x, y, rng), "without the two turns": r_p(rest(U), x, y, rng), "ranks, without the two": r_p(rest(U), x, y, rng, True)}  # noqa: E731
    O["2 lean and drift"] = {s: q(pick(S, s), "lean") for s in ("+x", "+y", "-y")}
    O["2 lean and drift, half turns"] = {s: r_p(rest(pick(S, s, True)), "lean", "drift", rng) for s in ("+x", "+y", "-y")}
    kind = lambda u: [1, u["half"]]  # noqa: E731
    two = lambda u, v: [v * u["half"], v * (not u["half"])]  # noqa: E731
    O["2 told in tours left out, +y: lean / lean only against the turn; then without s28173 t14"] = [told(U, lambda u, f=f: kind(u) + two(u, f(u["lean"]))) for U in (pick(S, "+y"), rest(pick(S, "+y"))) for f in (float, lambda v: max(v, 0))]
    O["2 lean left by the turn before and lean now"] = {s: q([u for u in pick(S, s) if "left" in u and u["fresh"]], "left", "lean") for s in ("+x", "+y", "-y")}
    O["2 cubes leaning more than 0.6 either way: lean, largest misfit of a piece inside the cube before the turn, drift"] = [[u["tour"], u["tag"], u["side"], round(u["lean"], 2), u["inside"] and round(u["inside"], 2), round(u["drift"], 2)] for u in T if u["half"] and u["side"] == "+y" and abs(u["lean"]) > 0.6]
    O["2 misfit inside before the turn and size of the lean"] = {s: round(float(np.corrcoef(*zip(*[(abs(u["lean"]), u["inside"]) for u in pick(S, s) if u["inside"]]))[0, 1]), 2) for s in ("+x", "+y", "-y")}
    O["3 rms of the drift (all; cube leaning less than 0.3)"] = {f"{s} {'half' if h else 'quarter'}": [[len(U), round(float(np.sqrt(np.mean([u["drift"] ** 2 for u in U]))), 3)] for U in (pick(S, s, h), [u for u in pick(S, s, h) if abs(u["lean"]) < 0.3])] for h in (True, False) for s in ("+x", "+y", "-y")}
    O["3 rms of the twist"] = {f"{s} {'half' if h else 'quarter'}": round(float(np.sqrt(np.mean([u["twist"] ** 2 for u in pick(S, s, h)]))), 2) for h in (True, False) for s in ("+x", "+y", "-y")}
    O["3 size of the roll at +y with drift and twist"] = [r_p(pick(S, "+y"), "b", o, rng) for o in ("drift", "twist")]
    O["4 closing the grip, round 4: about the turn's axis, size across it, mean of the two parts across"] = {s: [round(float(V[:, 2].mean()), 3), round(float(np.hypot(V[:, 0], V[:, 1]).mean()), 2), V[:, :2].mean(0).round(2).tolist()] for s in ("+x", "+y", "-y") for V in [np.array([u["closing"] for u in pick(S, s) if "closing" in u])]}
    O["3 hand against the CUBE and drift"] = {f"{s} {n}": {**r_p(U, "gap", "drift", rng), "without the two": r_p(rest(U), "gap", "drift", rng)["r"], "degrees of drift per degree": round(float(np.polyfit([u["gap"] for u in U], [u["drift"] for u in U], 1)[0]), 3), "range": [round(f(u["gap"] for u in U), 1) for f in (min, max)]} for s in ("+x", "+y", "-y") for n, h in (("half", True), ("quarter", False)) for U in [pick(S, s, h)]}
    O["3 hand against the cube and twist"] = {s: r_p(pick(S, s), "gap", "twist", rng) for s in ("+x", "+y", "-y")}
    H = pick(S, "-y", True)
    O["3 -y half turns: hand against the cube within first and later visits"] = [r_p([u for u in H if u["first"] == f], "gap", "drift", rng) for f in (True, False)]
    O["3 -y half turns told in tours left out: first visit / hand against the cube"] = [told(H, lambda u: [1, u["first"]]), told(H, lambda u: [1, u["gap"]])]
    O["3 first visits at -y, half turns"] = [[u["tour"], u["tag"], u["face"], u["n"], round(u["drift"], 2)] for u in sorted((u for u in H if u["first"]), key=lambda u: (u["n"], u["face"]))]
    by = {(u["tour"], u["tag"]): u for u in T}
    five = [by[k] for k in (("s28176", "t2"), ("s28178", "t4"), ("s28178", "t16"), ("s28173", "t2"), ("s28173", "t14"))]
    seven = [by[k] for k in (("s28173", "t2"), ("s28173", "t10"), ("s28173", "t14"), ("s28178", "t4"), ("s28178", "t8"), ("s28178", "t10"), ("s28178", "t16"))]
    O["5 turns"] = {n: [[u["tour"], u["tag"], u["face"], u["side"], round(u["hand"]["TA"], 1), round(u["lean"], 2), round(u["drift"], 2), round(u["twist"], 2)] for u in F] for n, F in (("five", five), ("seven", seven))}
    noise = {"small": (0.02, 0.05), "middle": (0.05, 0.10), "larger": (0.05, 0.15)}
    w = np.array([u["twist"] for u in five])
    O["5 the line twist sum x 1.05 is broken although nothing changes"] = {m: round(float(((w + rng.normal(0, z[1], (100000, 5))) ** 2).sum(1).__gt__(1.05 * (w ** 2).sum()).mean()), 2) for m, z in noise.items()}
    O["5 how often a copy passes: [D77, D78] with five turns, [proposed] with seven"] = {f"{n}: {m}": [rule(five, f5, z, rng, "D77"), rule(five, f5, z, rng, "D78"), rule(seven, f7, z, rng, "proposed")]
        for n, z in noise.items() for m, f5, f7 in (("nothing changes", 1, 1), ("all drift x 0.6", 0.6, 0.6), ("bad turns x 0.6, good ones as they are", 0.6, [0.6, 1, 0.6, 0.6, 1, 1, 0.6]), ("only s28173 t14 falls, to 0.30", [1, 1, 1, 1, 0.31], [1, 1, 0.31, 1, 1, 1, 1]))}
    (HERE / "results/review_check.json").write_bytes((json.dumps(O, indent=1) + "\n").encode())
    print(json.dumps(O))


if __name__ == "__main__":
    main()
