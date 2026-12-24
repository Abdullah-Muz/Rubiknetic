"""Reviewer's measurements for REVIEW_2026-12-24.md (DEVELOPMENT; UNSCORED). Reads the ended PR3 records read-only; no MuJoCo.

  python -B review_measure.py PR3_RESULTS PR3_PLANS SOLVER_STUDY.json     prints JSON
SOLVER_STUDY: D49 results/reading_solver_study_2026-12-24.json (branch g6-offline-tools): real solutions of 200 uniform and 200 ten-turn states.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

import made_up as M  # noqa: E402
import numpy as np  # noqa: E402
import plan_check as PC  # noqa: E402

from rubiknetic.cube_logic import invert, parse  # noqa: E402

ARMS = {"handoff": lambda e: (e[1], e[3]), "reorient": lambda e: (e[1],), "turn": lambda e: ("A", "B")}


def contexts(steps) -> list:
    """For each step: (the last step of each arm that takes part, this step). The motion of an arm begins where its last step left it."""
    last, out = {"A": "start", "B": "start"}, []
    for s in steps:
        e = tuple(s["edge"])
        arms = ARMS[s["kind"]](e)
        out.append((*(f"{a} after {last[a]}" for a in arms), short(e)))
        for a in arms:
            last[a] = short(e)
    return out


def short(e) -> str:
    return " ".join(str(x).replace("COAX-", "") for x in e)


def share(rows, known) -> dict:
    n = sum(map(len, rows))
    new = Counter(x for r in rows for x in r if x not in known)
    return {"uses": n, "new_uses": sum(new.values()), "new_share": round(sum(new.values()) / n, 4), "distinct": len({x for r in rows for x in r}), "distinct_new": len(new),
            "plans_with_a_new_one": sum(any(x not in known for x in r) for r in rows), "plans": len(rows), "new": [[str(k), v] for k, v in new.most_common()]}


def grip(check, gid: str):
    """Gripper axes in the world from the name of the grasp: z points into the cube, y as named."""
    g = check.grasps[gid]
    z, y = -PC.AXIS[g["n"]], PC.AXIS[g["y"]]
    return np.column_stack([np.cross(y, z), y, z])


def against_simulation(check, plan, rec) -> dict:
    """After every handoff: the grasp and the cube's orientation as ``plan_check`` follows them, against the cube pose in the new holder's gripper that the
    simulation recorded. The two fingers are alike, so a gripper turned by 180 degrees about its own axis is the same grasp."""
    worst, n, R, wrong = 0.0, 0, PC.START_R.copy(), 0
    seen = rec["phase_end_core_pose"]
    half = np.diag([-1, -1, 1])
    angle = lambda P, Q: float(np.degrees(np.arccos(np.clip((np.trace(P.T @ Q) - 1) / 2, -1, 1))))  # noqa: E731
    for s in plan["steps"]:
        if s["kind"] == "reorient":
            R = np.array(s["R_after"]).round().astype(int)
        if s["kind"] != "handoff":
            continue
        n += 1
        arm, want = s["edge"][3], grip(check, s["edge"][4]).T @ R
        last = [k for k in seen if k.split("#")[0].endswith(f"_{n}")][-1]
        got = np.array(seen[last][arm]["R"])
        worst = max(worst, min(angle(want, got), angle(half @ want, got)))
        wrong += min(angle(want, got), angle(half @ want, got)) > 45
    return {"handoffs_compared": n, "wrong_grasp_or_orientation": wrong, "worst_deg": round(worst, 2)}


def postures(compiled) -> dict:
    """The joint angles of arm A at the end of each of its moves, as compiled for PR3. Two are the same posture if no joint differs by 0.2 rad (the compiler's own
    limit for a continuous motion). A move = posture before, step, posture after. ``new_expected``: share of the next moves that would be new (Good-Turing: seen once / all)."""
    kinds, ends, moves, last_new = [], Counter(), Counter(), {}
    for tour, p in enumerate(compiled, 1):
        at = "start"
        for s, o in zip(p["steps"], p["ops"]):
            if o["op"] not in ("a_receive", "carry"):
                continue
            q = np.array(o["plan"]["chosen"]["q_grasp" if o["op"] == "a_receive" else "q_end"])
            k = next((i for i, (g, x) in enumerate(kinds) if g == o["A_gid"] and np.abs(x - q).max() < 0.2), None)
            if k is None:
                k = len(kinds)
                kinds.append((o["A_gid"], q))
                last_new["posture"] = tour
            m = (at, short(s["edge"]), k)
            if m not in moves:
                last_new["move"] = tour
            ends[k], moves[m], at = ends[k] + 1, moves[m] + 1, k
    n = sum(ends.values())
    once = {"posture": sum(v == 1 for v in ends.values()), "move": sum(v == 1 for v in moves.values())}
    return {"moves_of_arm_A": n, "different_postures": len(kinds), "different_moves": len(moves), "seen_once": once, "new_expected": {k: round(v / n, 4) for k, v in once.items()},
            "last_tour_with_a_new_one": last_new, "largest_joint_angle_rad": round(max(float(np.abs(q).max()) for _, q in kinds), 2),
            "compiler_expansions": [[p["search"]["expansions"], len(p["ops"])] for p in compiled]}


def main() -> None:
    results, plans, study = map(Path, sys.argv[1:4])
    check, planner = PC.PlanCheck(), M.LP.LongPlanner()
    pr3, sim, totals, compiled = [], {}, Counter(), []
    for f in sorted((results / "PR3").glob("s*.json")):
        rec = json.loads(f.read_text())
        p = json.loads((plans / f"seq_{rec['draw_seed']}.json").read_text())
        plan = {"start_grasp": PC.START, "already_done": None, "steps": p["steps"], "turns": p["meta"]["moves"].split()}
        bad, faces = check.follow(plan)
        done = rec["ops_completed"] == len(p["steps"]) == len(rec["ops"]) and rec["safe_stop"] is None and rec["state_matches_expected"] is True
        sim[rec["trial_id"]] = {"problems": bad, "faces_are_the_moves_that_were_seen": faces == rec["moves"].split() and done, "hold": rec["hold"], "retries": rec["retries"],
                                **against_simulation(check, plan, rec)}
        pr3.append(p["steps"])
        compiled.append(p)
        totals.update(s["kind"] for s in p["steps"])
        totals["handoff from a vertical grasp"] += sum(s["kind"] == "handoff" and s["edge"][2] == PC.VIEW2 for s in p["steps"])
    edges = {short(s["edge"]) for r in pr3 for s in r}
    seen = {c for r in pr3 for c in contexts(r)}
    d = json.loads(study.read_text())
    sets = {"20 turns, seeds of measure.py": [M.case(20, 886080 + j)[1] for j in range(20)],
            "real solutions, 200 uniform states": [r["solution"] for r in d["uniform"]["rows"]], "real solutions, 200 ten-turn states": [r["solution"] for r in d["walk10"]["rows"]]}
    out = {"pr3": {"totals": dict(totals), "edges": dict(Counter(short(s["edge"]) for r in pr3 for s in r)), "allowed_edges_never_seen": sorted(short(e) for e in check.allowed if short(e) not in edges),
                   "contexts": len(seen), "arm_A": postures(compiled), "tours": sim}}
    for name, sols in sets.items():
        ps = []
        for sol in sols:
            r = planner.plan(M.raw(M.state_of(invert(parse(sol)))), sol)
            assert r["action"] == "PLAN" and check.check(r["plan"]) == []
            ps.append(r["plan"]["steps"])
        k = [Counter(s["kind"] for s in p) for p in ps]
        out[name] = {"mean": {x: round(sum(c[x] for c in k) / len(k), 2) for x in ("handoff", "reorient", "turn")}, "operations_with_start_max": max(len(p) for p in ps) + 1,
                     "operations_with_start_mean": round(sum(map(len, ps)) / len(ps) + 1, 2),
                     "handoffs_from_a_vertical_grasp": round(sum(s["kind"] == "handoff" and s["edge"][2] == PC.VIEW2 for p in ps for s in p) / len(ps), 2),
                     "edges": share([[short(s["edge"]) for s in p] for p in ps], edges), "contexts": share([contexts(p) for p in ps], seen)}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
