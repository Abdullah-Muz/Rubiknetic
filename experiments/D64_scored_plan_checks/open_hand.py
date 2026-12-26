"""D64: a closer look at one way that no program had measured: after every turn arm B opens its hand and rolls it back beside the cube. Static geometry; no simulation step.

  python -B open_hand.py --code CODE --plan PLAN.json --out FILE.json [--result GAPS.json] [--records FOLDER]
PLAN: one compiled plan that turns on all three sides, path inside CODE. GAPS: a result of ``gap_check.py``; the same gap is then listed over all its turns. FOLDER: records of simulated tours, path inside CODE; read only: did anything
of the robot but the fingertips touch the cube during a turn, and did the roll back move the turned layer?

Geometry: the planner's scene. B's hand stands in the turn grasp of the plan (one layer deep), fully open, and rolls about its own axis in steps of 1 degree; the cube is whole and stands where the plan holds it. For every part of the hand: the smallest
distance to the cube and the angle (0 = the angle of the grasp).
Second way, without MuJoCo's distance: at 45 degrees an edge of the cube points at a finger. The edge is half the cube's width times the square root of 2 away from the roll axis; the inner side of a part is as far away as its nearest corner point
along the opening direction. Their difference is the gap, as long as the inner side is flat and wide enough there.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gap_check as C  # noqa: E402
import gap_measure as G  # noqa: E402

NAME = "B's open hand rolls back after the turn"


def hand(M, qg, half_range: int) -> dict:
    """Per part of B's hand: smallest gap to the cube and where; and the same from the parts' corner points."""
    sc, m, d, mj = M.sc, M.sc.m, M.sc.d, M.mj
    cube, parts = M.real.cubes["cube_full"], [g for g in M.real.arms if sc.owner[g] == "B" and sc.link[g] == 8]
    sc.set_cube("full")
    out = {}
    for ang in range(-half_range, half_range + 1):
        q = qg.copy()
        q[6] += np.radians(ang)
        sc.set_arm("B", q, "open")
        mj.mj_kinematics(m, d)
        for g in parts:
            v = 1e3 * float(mj.mj_geomDistance(m, d, g, cube, 0.2, None))
            x = out.setdefault(g, {"part": M.real.name(g), "extra_hull": bool(sc.finger[g]), "fingertip": bool(sc.pad[g]), "smallest_mm": 1e9, "at_degrees": []})
            if v < x["smallest_mm"] - 1e-3:
                x["smallest_mm"], x["at_degrees"] = v, [ang]
            elif abs(v - x["smallest_mm"]) <= 1e-3:
                x["at_degrees"].append(ang)
    sc.set_arm("B", qg, "open")
    mj.mj_kinematics(m, d)
    b, half = sc.gb["B"], m.geom_size[cube][0]
    R, p = d.xmat[b].reshape(3, 3), d.xpos[b]
    depth_of_cube = float((d.geom_xpos[cube] - p) @ R[:, 2]) - half                             # where the cube's near face is, along the hand
    for g in parts:
        x = out[g]
        x["smallest_mm"] = round(x["smallest_mm"], 3)
        if m.geom_type[g] == mj.mjtGeom.mjGEOM_MESH:
            i = m.geom_dataid[g]
            V = m.mesh_vert[m.mesh_vertadr[i]:m.mesh_vertadr[i] + m.mesh_vertnum[i]]
        else:
            V = np.array([[a, c, e] for a in (-1, 1) for c in (-1, 1) for e in (-1, 1)]) * m.geom_size[g]
        W = (V @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g] - p) @ R                      # corner points as the hand sees them: y = opening direction, z = towards the cube
        if (x["extra_hull"] or x["fingertip"]) and W[:, 2].max() > depth_of_cube:
            inner = float(np.abs(W[:, 1]).min())
            x["second_way"] = {"inner_side_from_the_roll_axis_mm": round(1e3 * inner, 3), "cube_edge_from_the_roll_axis_mm": round(1e3 * half * np.sqrt(2), 3), "gap_mm": round(1e3 * (inner - half * np.sqrt(2)), 3),
                               "reaches_past_the_cubes_near_face_by_mm": round(1e3 * (float(W[:, 2].max()) - depth_of_cube), 3)}
    return {"half_width_of_the_cube_mm": round(1e3 * half, 3), "parts": sorted(out.values(), key=lambda x: x["smallest_mm"])}


def records(folder: Path) -> dict:
    n, other, back, bad = 0, 0, 0.0, 0
    files = sorted(folder.glob("*.json"))
    for f in files:
        for t in (json.loads(f.read_bytes()).get("turn_logs") or {}).values():
            v = t["move"]
            n += 1
            other, back, bad = max(other, v["robot_cube_nonpad_max"]), max(back, v["rollback_rot_deg"]), bad + (v["rollback_state_unchanged"] is not True)
    return {"tours": len(files), "turns": n, "most_contacts_of_other_parts_with_the_cube_in_a_step": other, "largest_rotation_of_a_cubie_during_the_roll_back_degrees": back, "turns_whose_state_changed_during_the_roll_back": bad}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--code", type=Path, required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--result", type=Path)
    ap.add_argument("--records")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    M = G.Measure(a.code)
    out, seen = {"what": "static geometry; no simulation step", "plan": a.plan, "scene_sha256": C.T.sha(M.model_bytes()), "sides": {}}, set()
    for i, o in enumerate(json.loads((a.code / a.plan).read_bytes())["ops"]):
        if o["op"] != "turn" or o["side"] in seen:
            continue
        seen.add(o["side"])
        if o["side"] == "+x":
            g = M.c.grasps[o["plan"]["turn_grasp"]]
            qg = M.c.b_line(M.c.q_pre, M.c.p_pre, M.c.Rh, g["p"] + (M.CP.TU.INSERTION_U - M.TT.DEPTHS["c1"]) * np.array([1.0, 0, 0]))[-1]
        else:
            qg = np.array(o["plan"]["chosen"]["q_grasp"], float)
        out["sides"][o["side"]] = {"step": i, "turn": o["move"], **hand(M, qg, 180)}
    if a.result:
        R = [(p, r) for p, v in C.read_result(a.result)["plans"].items() for r in v["paths"] if r["path"] == NAME]
        v = [r["real_mm"]["robot_cube"] for _, r in R]
        out["all_turns_of_the_result"] = {"turns": len(R), "plans": len({p for p, _ in R}), "smallest_mm": min(v), "largest_mm": max(v), "parts": sorted({r["nearest"]["parts"][0] for _, r in R})}
    if a.records:
        out["simulated_tours"] = records(a.code / a.records)
    C.T.write_new(a.out, json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
