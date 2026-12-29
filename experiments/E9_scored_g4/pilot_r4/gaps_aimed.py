"""Practice round 4 (PR4): the gaps along arm A's way to every TURNED target and on every path after it while arm A is off its planned pose (gaps_after.py), and one result for all gaps. Static geometry: positions and distances; a simulation step raises an error. UNSCORED.

  measure --out aimed.json                                   needs MuJoCo; every aimed receive of the ten plans, with angle zero and with its angle: A moves in, closes, B opens and moves away (method of aiming step 3, replay_aim_tours.py one_gap); then the paths after it, until arm A lets go or a carry has led it to a planned posture
  measure --trial proof_a/seq_887114.json --out FILE         the same for one plan, to try the program on the real shapes before the round's plans exist
  together --aimed aimed.json --paths paths.json --out gaps.json    JSON only; joins it with the result of gap_check.py (all other paths, P-274) into gaps.json, which round_list.py ready reads

It judges by one rule: a target that cannot be reached, a contact, a gap below 5 mm or a path that could not be measured is named, and the work stops for the user (DESIGN_ROUND4.md, section 2). No plan is replaced.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "experiments/D28_g4_planner")]
import round_list as RL  # noqa: E402

METHOD_SHA = "e1d1da4d42f648db79c2e1a443663565f2de9adbe40049441bd03d49c29b67fd"               # clearance_remeasure.py as at 63dba0d7
PATHS_PIN = "b8df50c1ef875a87824d847ab9100c541843345f1d7c890a99a6614ab30eda48"                # the three programs of gap_check.py (P-274)
CLASSES = ("arm_arm", "robot_table", "self_A", "self_B", "robot_cube", "robot_stand")


def one(G, M, turned, ops: list, k: int, hand: list) -> dict:
    """Arm A to the target of receive k, turned by ``hand``: reached or not, smallest gap (mm) in the three parts of the way."""
    c, sc, RC, TT = M.c, M.sc, M.RC, M.TT
    o = [x for x in ops if x["op"] in ("a_receive", "b_receive")][k - 1]
    ch = o["plan"]["chosen"]
    qB = c.b_conf(o["B_gid"], TT.DEPTHS["c1"])["q"]
    p, R = turned(np.array(ch["p_grasp"]), np.array(ch["R_grasp"]), c.G["C"], hand)
    way = [np.asarray(ch["q_app"], float)]
    for s in np.linspace(0, 1, 6):
        q = TT.ik1(c.mA, c.dA, p - (1 - s) * RC.APPROACH * R[:, 2], R, [way[-1]])
        if q is None:
            return {"reached": False}
        way.append(q)
    g, (fp, fR), back = c.grasps[o["B_gid"]], TT.fk(c.mB, c.dB, qB), [qB]
    away = RC.to_base("B", g["p"] + np.array([1.0, 0, 0]), np.eye(3), 1.0)[0] - RC.to_base("B", g["p"], np.eye(3), 1.0)[0]
    for s in np.linspace(0, 1, 9)[1:]:
        q = TT.ik1(c.mB, c.dB, fp + s * RC.APPROACH * away, fR, [back[-1]])
        if q is None:
            return {"reached": False}
        back.append(q)
    seen = []

    def part(poses, roles):
        M.begin()
        for arm, q, fingers in poses:
            sc.set_arm(arm, q, fingers)
            M.pose(roles, stand=True)
        seen.append(round(min(1e3 * M.real.best[x][0] for x in CLASSES), 2))
    sc.set_cube("full")
    sc.set_arm("B", qB, "closed")
    part((("A", q, "open") for u, v in zip(way[:-1], way[1:]) for q in G.fine(u, v, M.step)), {"A": "free", "B": "grasp"})
    part([("A", way[-1], "closed")], {"A": "grasp", "B": "grasp"})
    part((("B", q, "open") for q in back), {"A": "grasp", "B": "grasp"})
    return {"reached": True, "least_mm": min(seen), "moving in, closed, B away": seen}


def measure(out: Path, trial: Path | None = None) -> int:
    files = [trial] if trial else [RL.PLANS / f"seq_{s + 500000}.json" for s in RL.SEEDS]
    if RL.sha(HERE / "clearance_remeasure.py") != METHOD_SHA:
        print("REFUSED: clearance_remeasure.py is not the version of step 3")
        return 2
    if out.exists():
        print(f"REFUSED: {out.name} exists")
        return 2
    import aim
    import clearance_remeasure as G
    import gaps_after as GA
    M, res = G.Measure(REPO), {}
    for f in files:
        d, ops = f.stem.split("_")[1], RL.read(f)["ops"]
        aimed, _ = aim.angles(ops)
        res[d] = {"plan_sha256": RL.sha(f), "receives": {str(k): {"hand_deg": a, "angle zero": one(G, M, aim.turned, ops, k, [0.0, 0.0, 0.0]), "with the angle": one(G, M, aim.turned, ops, k, a)} for k, a in aimed.items()}}
        print(d, {k: v["with the angle"].get("least_mm", "NOT REACHED") for k, v in res[d]["receives"].items()}, flush=True)
    del M                                                                     # one scene at a time
    N, judge = GA.tools()
    for f in files:
        d, ops = f.stem.split("_")[1], RL.read(f)["ops"]
        r = res[d]["receives"]
        for k in r:
            r[k]["after"] = GA.after(N, judge, aim.turned, ops, int(k), r[k]["hand_deg"])
        seen = [(x["nearest"]["mm"], x["posture"], x["path"]) for v in r.values() for x in v["after"]["rows"] if x["word"] != "not measured"]
        print(d, "after the receives:", len(seen), "paths, smallest", min(seen, default="none"), flush=True)
    with open(out, "x", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps({"aim_numbers_sha256": aim.NUMBERS_SHA256, "plans": res}, indent=1) + "\n")
    return 0


def together(aimed: dict, paths: dict) -> dict:
    body, out, ask = paths["body"], {}, []
    pin = hashlib.sha256(json.dumps(body["inputs"]["programs"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if pin != PATHS_PIN:
        raise SystemExit("REFUSED: the paths were measured by other programs than those of P-274")
    by_draw = {str(p["draw"]): p for p in body["plans"].values()}
    for d, a in aimed["plans"].items():
        rows = [r for r in by_draw[d]["paths"] if r["used_by_trial"]] if d in by_draw else []
        if not rows or by_draw[d]["plan_sha256"] != a["plan_sha256"]:
            raise SystemExit(f"REFUSED: plan {d} was not measured, or is another plan")
        with_angle = {k: v["with the angle"].get("least_mm") for k, v in a["receives"].items()}
        named = [f"step {r['op']}, {r['path']}: {r['word']}" for r in rows if r["word"] in ("touches", "not measured") or r.get("below_5_mm")]
        named += [f"turned target of receive {k}: " + ("NOT REACHED" if v is None else f"{v} mm") for k, v in with_angle.items() if v is None or v < RL.LEAST_GAP_MM]
        n = 0
        for k, v in a["receives"].items():
            z = v["after"]                                                        # missing: KeyError, no result
            if not z["reached"]:
                named.append(f"receive {k}: NOT REACHED by the robot's own tolerance: {z['what']}")
                continue
            if {r["posture"] for r in z["rows"]} != {"back", "still turned"} or not all(any(r["path"] == p for r in z["rows"]) for p in ("arm A turns back with the cube", "turn")):
                raise SystemExit(f"REFUSED: plan {d}, receive {k}: the paths after it were not all measured")
            n += len(z["rows"])
            named += [f"after receive {k}, arm A {r['posture']}, step {r['op']}, {r['path']}: {r['word']}" + ("" if r["word"] == "touches" or not r.get("below_5_mm") else f", {r['below_5_mm'][0]['mm']} mm") for r in z["rows"] if r["word"] in ("touches", "not measured") or r.get("below_5_mm")]
        both = [(None, r) for r in rows] + [(k, r) for k, v in a["receives"].items() for r in v["after"]["rows"]]
        told = {"below_the_planners_own_limit": [f"{'' if k is None else f'after receive {k}, '}step {r['op']}, {r['path']}: {r['nearest']['mm']} mm" for k, r in both if r["word"] == "below the planner's limit"],
                "arm_Bs_open_fingertip_beside_the_cube_mm": min((r["known_open_hand_mm"] for _, r in both if r.get("known_open_hand_mm")), default=None)}
        out[d] = {"plan_sha256": a["plan_sha256"], "with_the_angle": with_angle, "named_but_no_reason_to_stop": told, "paths_after_an_aimed_receive": n, "to_ask_about": named}
        ask += [f"{d}: {x}" for x in named]
    return {"rule": f"touching, not measured, not reached or below {RL.LEAST_GAP_MM:g} mm: the work stops, the user decides; no plan is replaced", "to_ask_about": ask, "plans": out}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["measure", "together"])
    for x in ("--out", "--aimed", "--paths", "--trial"):
        ap.add_argument(x, type=Path)
    a = ap.parse_args()
    if a.what == "measure":
        return measure(a.out, a.trial)
    doc = together(RL.read(a.aimed), RL.read(a.paths))
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1) + "\n")
    print("ALL GAPS IN ORDER" if not doc["to_ask_about"] else "STOP, THE USER DECIDES:\n  " + "\n  ".join(doc["to_ask_about"]))
    return 1 if doc["to_ask_about"] else 0


if __name__ == "__main__":
    sys.exit(main())
