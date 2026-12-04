"""D26 step 1 (HD §6.6 (1); P-173; UNSCORED, kinematics only): arm A's transit from its retreat pose at the G2 grasp
(COAX-p97 entering D) to the next FIXED-coax tour grasp (COAX-p97 entering R, pads on B/F; D22 FIXED-coax tour step 2),
while arm B holds the cube with its C1 grasp entering U. Then A's approach (40 mm along its axis), the both-closed
handoff and B's retreat. Static collision checks along the paths, in D22's scene (reach.Scene, read-only import; contact
margin raised to 60 mm as D22's clearance.py, so clearances up to 60 mm are measured).

Planning: joint-space straight lines between waypoints, sampled at <= 0.01 rad per joint. Candidates:
  direct    retreat -> approach(new)
  via       retreat -> retreat + 80 mm further along -x (A pulls back) -> approach(new) + 80 mm along +y -> approach(new)
for each IK posture of the new grasp (both 180-degree roll variants, up to 3 postures each). The chosen path is the one
with the largest minimum clearance, >= MIN_CLEAR (none otherwise). B's hold: one-layer C1 (14 mm) and straddle (25 mm).

Output: results/transit_plan.json (waypoints in arm A's joint space; nominal poses; clearances per segment).
Usage (WSL): python transit.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "D22_face_reach"))
import reach as RC  # noqa: E402  (read-only import; D22 code unchanged)

RC.MARGIN = 0.060                        # measure clearances up to 60 mm (as D22 clearance.py)
LY, H, TU = RC.LY, RC.H, RC.TU
L, HC = 1.0, 0.30                        # G2 layout (TR.L, TR.HC)
NEXT = "COAX-p97:n+y:y+z"                # D22 FIXED-coax tour, step 2: A enters R, pads on B/F
NEXT_ROLL = "COAX-p97:n+y:y-z"           # the same grasp rolled 180 deg (symmetric fingers)
VIA = 0.080
STEP_RAD = 0.01
MIN_CLEAR = 0.015
DEPTHS = {"c1": 0.014, "straddle": 0.025}
CLASSES = ("arm_arm", "robot_table", "self_A", "self_B", "robot_cube", "finger_hull_cube")
# blocking classes: as D22 (verdict, hull_blocks=False): the finger-mesh hulls of a GRASPING arm (only B here; A is
# 'free' in transit, so its fingers count as robot_cube) are a conservative extra, reported, not blocking
BLOCKING = ("arm_arm", "robot_table", "self_A", "self_B", "robot_cube")


def fk(m, d, q):
    qa = [m.jnt_qposadr[m.joint(j).id] for j in RC.bm.ARM_JOINTS]
    d.qpos[:] = 0
    d.qpos[qa] = q
    mujoco.mj_kinematics(m, d)
    b = m.body("xarm_gripper_base_link").id
    return d.xpos[b].copy(), d.xmat[b].reshape(3, 3).copy()


def ik1(m, d, p, R, seeds):
    q, ep, er = LY.ik(m, d, "xarm_gripper_base_link", p, R, seeds)
    if q is None or ep > RC.IK_POS or er > RC.IK_ROT:
        return None
    return q


def worst(res):
    k = min(BLOCKING, key=lambda c: res[c])
    return float(res[k]), k


def main() -> None:
    t = time.perf_counter()
    G = RC.geometry(L, HC)
    grasps = {g["id"]: g for g in RC.world_grasps(G)}
    mA, dA = RC.arm_model("A")
    mB, dB = RC.arm_model("B")
    sol = LY.solve(L, HC)
    qA0 = np.array(sol["A"]["q"])                       # G2's arm-A grasp joints (TwoArm uses the same solve)
    pA0, RA0 = fk(mA, dA, qA0)
    qret = ik1(mA, dA, pA0 - RC.APPROACH * RA0[:, 2], RA0, [qA0])
    assert qret is not None
    # arm B at its C1 grasp entering U, both depths (G2 posture, roll as G2)
    _, _, _, (pB, RB), _ = LY.targets(L, HC)
    RBt = RB @ (LY.ROLL180 if sol["B"]["roll180"] else np.eye(3))
    qB = {}
    for k, dep in DEPTHS.items():
        pBk = pB + (TU.INSERTION_U - dep) * np.array([1.0, 0, 0])      # deeper insertion: B's base moves toward -x
        pb, Rb = RC.to_base("B", pBk, RBt, L)
        q = ik1(mB, dB, pb, Rb, [np.array(sol["B"]["q"])])
        assert q is not None, k
        qB[k] = {"grasp": q, "p": pBk}
        pp, Rp = RC.to_base("B", pBk + RC.APPROACH * np.array([1.0, 0, 0]), RBt, L)
        qB[k]["pre"] = ik1(mB, dB, pp, Rp, [q])
    # the next grasp: postures for both roll variants, with their approach poses
    cands = []
    for gid in (NEXT, NEXT_ROLL):
        g = grasps[gid]
        for s in RC.solve_all(mA, dA, g["p"], g["R"], [qret] + LY.SEEDS + list(np.random.default_rng(26).uniform(
                -np.pi, np.pi, (12, 7))), keep=3):
            app = RC.approach_ik(mA, dA, g["p"], g["R"], s["q"])
            if app is not None:
                cands.append({"gid": gid, "q_grasp": s["q"], "q_app": app["q"], "margin_deg": s["margin_deg"],
                              "p": g["p"], "R": g["R"]})
    sc = RC.Scene(G, "p97", "c1")
    sc.set_cube("full")

    def sweep(path, qBk, gripA="open", gripB="closed", roleA="free"):
        """Min clearance per class along joint-linear segments of arm A (B fixed)."""
        sc.set_arm("B", qBk, gripB)
        best = {c: RC.MARGIN for c in CLASSES}
        for a, b in zip(path[:-1], path[1:]):
            n = max(2, int(np.ceil(np.max(np.abs(b - a)) / STEP_RAD)) + 1)
            for s in np.linspace(0, 1, n):
                sc.set_arm("A", a + s * (b - a), gripA)
                r = sc.check({"A": roleA, "B": "grasp"})
                for c in CLASSES:
                    best[c] = min(best[c], r[c])
        return best

    def cart_line(q0, p0, R0, p1, n=9):
        """Joint configurations along a Cartesian straight line (gripper base), IK warm-started."""
        out, q = [q0], q0
        for s in np.linspace(0, 1, n)[1:]:
            q = ik1(mA, dA, p0 + s * (p1 - p0), R0, [q])
            if q is None:
                return None
            out.append(q)
        return out

    results = []
    pret = pA0 - RC.APPROACH * RA0[:, 2]
    backs = {}                                                    # A leaves its retreat pose (Cartesian), 3 directions
    for bk, v in (("-x", np.array([-1.0, 0, 0])), ("+z", np.array([0, 0, 1.0])),
                  ("-x+z", np.array([-1.0, 0, 1.0]) / np.sqrt(2))):
        bl = cart_line(qret, pret, RA0, pret + VIA * v)
        if bl is not None:
            backs[bk] = bl
    for c in cands:
        # via: Cartesian pull-back, joint-linear to VIA outside the new approach pose, Cartesian in to the approach pose
        papp = c["p"] - RC.APPROACH * c["R"][:, 2]
        q_out = ik1(mA, dA, papp - VIA * c["R"][:, 2], c["R"], [c["q_app"]])
        paths = {"direct": [qret, c["q_app"]]}
        if q_out is not None:
            inn = cart_line(q_out, papp - VIA * c["R"][:, 2], c["R"], papp)
            if inn is not None and np.max(np.abs(inn[-1] - c["q_app"])) < 0.05:
                for bk, bl in backs.items():
                    paths[f"via{bk}"] = bl + inn
        for name, path in paths.items():
            per = {k: sweep(path, qB[k]["grasp"]) for k in DEPTHS}
            clr = min(worst(per[k])[0] for k in DEPTHS)
            results.append({"gid": c["gid"], "path": name, "margin_deg": c["margin_deg"], "clear_m": clr,
                            "per_hold": {k: {kk: float(v) for kk, v in per[k].items()} for k in DEPTHS},
                            "waypoints": [q.tolist() for q in path], "q_grasp": c["q_grasp"].tolist(),
                            "q_app": c["q_app"].tolist(), "p_grasp": c["p"].tolist(), "R_grasp": c["R"].tolist()})
    results.sort(key=lambda r: -r["clear_m"])
    chosen = results[0] if results and results[0]["clear_m"] >= MIN_CLEAR else None
    checks = {}
    if chosen is not None:
        qg, qa = np.array(chosen["q_grasp"]), np.array(chosen["q_app"])
        Rg, pg = np.array(chosen["R_grasp"]), np.array(chosen["p_grasp"])
        line = cart_line(qa, pg - RC.APPROACH * Rg[:, 2], Rg, pg)
        for k in DEPTHS:
            ck = {}
            ck["approach_open"] = sweep(line, qB[k]["grasp"]) if line else None
            sc.set_arm("B", qB[k]["grasp"], "closed")
            sc.set_arm("A", qg, "closed")
            ck["both_closed"] = sc.check({"A": "grasp", "B": "grasp"})
            # B opens and retreats 40 mm along +x while A holds (closed)
            sc.set_arm("A", qg, "closed")
            sc.set_arm("B", qB[k]["grasp"], "open")
            ck["B_open"] = sc.check({"A": "grasp", "B": "free"})
            if qB[k]["pre"] is not None:
                worstB = {c_: RC.MARGIN for c_ in CLASSES}
                for s in np.linspace(0, 1, 21):
                    sc.set_arm("B", qB[k]["grasp"] + s * (qB[k]["pre"] - qB[k]["grasp"]), "open")
                    r = sc.check({"A": "grasp", "B": "free"})
                    worstB = {c_: min(worstB[c_], r[c_]) for c_ in CLASSES}
                ck["B_retreat"] = worstB
            ck["margin_A_grasp_deg"] = RC.margin_deg(mA, qg)
            checks[k] = {kk: ({c_: float(v[c_]) for c_ in v} if isinstance(v, dict) else v) for kk, v in ck.items()}
    out = {"meta": {"L": L, "H": HC, "next_grasp": NEXT, "via_m": VIA, "step_rad": STEP_RAD, "margin_m": RC.MARGIN,
                    "min_clear_m": MIN_CLEAR, "runtime_s": time.perf_counter() - t,
                    "note": "static kinematics; A's sim path starts from its commanded retreat joints"},
           "qA_g2_grasp": qA0.tolist(), "qA_retreat": qret.tolist(), "pA_g2": pA0.tolist(), "RA_g2": RA0.tolist(),
           "qB": {k: {kk: (None if v is None else (v.tolist() if hasattr(v, "tolist") else v)) for kk, v in qv.items()}
                  for k, qv in qB.items()},
           "candidates": [{k: r[k] for k in ("gid", "path", "margin_deg", "clear_m", "per_hold")} for r in results],
           "chosen": chosen, "checks": checks}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "transit_plan.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    for r in out["candidates"]:
        print({k: r[k] for k in ("gid", "path", "margin_deg", "clear_m")},
              {h: {c: round(v * 1e3, 1) for c, v in r["per_hold"][h].items()} for h in DEPTHS})
    print("CHOSEN", None if chosen is None else {k: chosen[k] for k in ("gid", "path", "clear_m", "margin_deg")})
    for k, v in checks.items():
        print(k, json.dumps(v, default=float)[:900])


if __name__ == "__main__":
    main()
