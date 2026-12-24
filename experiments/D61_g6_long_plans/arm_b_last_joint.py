"""D61: how close do the joints come to their limits, above all arm B's last one? (DEVELOPMENT; UNSCORED; 2026-12-24)

  python -B arm_b_last_joint.py ROOT      ROOT: a checkout that holds the plans and records of D10, PR2 and PR3; only read. Prints JSON.

No MuJoCo, no simulation. The angle of arm B's last joint (joint 7) is in no record. Its COMMAND is worked out here as the code gives it
(``seq_tour.py``, ``two_arm.py``): pre-grasp angle, +90 degrees for each change of the pads since the last turn, the small corrections of ``null_tau`` from the record,
then the turn. The record of a turn holds ``j7_lag_max_deg``, the largest difference between this command and the real joint during the roll.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import heapq  # noqa: E402
import json  # noqa: E402
from collections import Counter  # noqa: E402
from math import degrees  # noqa: E402
from pathlib import Path  # noqa: E402

import made_up as M  # noqa: E402
import numpy as np  # noqa: E402
from arm_moves import rolls_of_b  # noqa: E402

from rubiknetic.cube_logic import random_scramble  # noqa: E402

LIMIT = degrees(6.28319)                                 # joint 7 in the model; the same number stands in docs/research/GRIPPER_LITERATURE_REVIEW.md
PRE = degrees(-0.0598)                                   # joint 7 of B at its pre-grasp, seq_tour.SIM_QB_PRE
TURN = {1: 90.0, 2: 180.0, 3: -90.0}                     # two_arm.move: roll_sign * delta, roll_sign = -1 in every record
NULL_CAP = 0.25 + 2 * 2.0                                # handoff.py:279: first step 0.25, then at most two more of at most 2.0 degrees
#: manufacturer's joint ranges in degrees, docs/research/PHASE_0_SOURCE_REGISTER.md S21
#: and those of the robot model, docs/research/PHASE_2_ROBOT_MODEL_FINDINGS.md (radians there)
MODEL = ((-360, 360), (degrees(-2.059), degrees(2.0944)), (-360, 360), (degrees(-0.19198), degrees(3.927)), (-360, 360), (degrees(-1.69297), degrees(3.14159)), (-360, 360))
RANGE = ((-360, 360), (-117, 116), (-360, 360), (-6, 225), (-360, 360), (-97, 180), (-360, 360))
ROUNDS = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3"}
SCORED = [*range(33000, 33020), *range(33500, 33510)]    # scored_list.py R5; draw = seed + 500000 (first draw of each seed)


def tours(root: Path):
    for name, d in ROUNDS.items():
        for f in sorted((root / f"experiments/E9_scored_g4/{d}/run/results/{name}").glob("s*.json")):
            rec = json.loads(f.read_bytes())
            seed = rec.get("draw_seed") or rec["plan_meta"]["seed"]
            yield name, rec, json.loads((root / f"experiments/D28_g4_planner/results/compiled/{d}/seq_{seed}.json").read_bytes())


def nulled(rec: dict, k: int) -> list:
    """The corrections before handoff k (degrees of the layer; joint 7 moves by the opposite), one list for each attempt."""
    return [v["null_tau"]["steps_deg"] for p, v in rec["phases"].items() if p.split("#")[0] == f"H3_{k}" and "null_tau" in v]


def turns_of(rec: dict, plan: dict) -> list:
    """Every turn that was made: where joint 7 was sent, and what the record says about the roll."""
    rolled, out, small, k, null_n, done = {i: t for i, _, t in rolls_of_b(plan["steps"])}, [], 0.0, 0, 0, set()
    roll0 = PRE + degrees(rec["B_start_posture_minus_plan_rad"][6]) if rec.get("B_start_posture_minus_plan_rad") else PRE
    for i, (s, o) in enumerate(zip(plan["steps"], plan["ops"])):
        if s["kind"] == "handoff":
            k += 1
            if s["edge"][1] == "A":
                a = nulled(rec, k)
                small, null_n = small - sum(map(sum, a)), null_n + len(a)
        if s["kind"] != "turn":
            continue
        tag = f"t{k}"                                    # as seq_tour names it: the handoff before, "+" for a further turn after the same one
        while tag in done:
            tag += "+"
        done.add(tag)
        log = rec["turn_logs"].get(tag)
        if log is None or "move" not in log:
            break                                        # the tour ended before
        assert log["face"] == s["move"]
        m, q = log["move"], s["edge"][3]
        start = roll0 + rolled[i] + small if s["face_dir"] == "+x" else degrees(o["plan"]["chosen"]["q_grasp"][6])
        out.append({"side": s["face_dir"], "half": q == 2, "rolled": rolled[i], "small": small, "receives": null_n, "start": start, "end": start + TURN[q], "lag": m["j7_lag_max_deg"],
                    "error": abs(m["turn_error_deg"]), "torque": m["j7_budget_used_Nm"], "ft": m["ft_tau_z_max_Nm"], "seconds": rec["phases"][f"TURN_{tag}"]["sim_s"], "stop": m["jam_stop"] is not None, "sign": m["roll_sign_used"]})
        small, null_n = 0.0, 0
    return out


MODEL_2 = 2.0944 - 1e-6                                  # upper end of joint 2 in the model


def largest(v) -> dict:
    v = sorted(v)
    return {"n": len(v), "median": round(v[len(v) // 2], 3), "max": round(v[-1], 3)} if v else {"n": 0}


def records(root: Path) -> dict:
    rows, steps, joints, hold, at_limit = [], [], {"A": [], "B": []}, Counter(), Counter()
    for name, rec, plan in tours(root):
        hold[f"{name} {rec['hold']}"] += 1
        rows += [{**r, "tour": f"{name} {rec.get('trial_id')}", "hold": rec["hold"]} for r in turns_of(rec, plan)]
        for p, v in rec["phases"].items():
            if isinstance(v, dict) and "null_tau" in v:
                steps.append(v["null_tau"]["steps_deg"])
        two = [max(q[1] for q in o["plan"]["chosen"]["waypoints"]) >= MODEL_2 for o in plan["ops"] if o["op"] == "carry"]
        done = rec["ops_completed"] == len(plan["ops"])
        at_limit.update({"carries": len(two), "carries_that_reach_the_limit": sum(two), f"tours_with_one, {'completed' if done else 'not completed'}": any(two),
                         f"tours_without, {'completed' if done else 'not completed'}": not any(two)})
        for o in plan["ops"]:
            p, c = o["plan"], o["plan"].get("chosen") or {}
            if o["op"] == "a_receive":
                joints["A"] += [p["qA_start"], p["qA_retreat"], *c["waypoints"], c["q_app"], c["q_grasp"]]
                joints["B"].append(p["qB"][rec["hold"]])
            elif o["op"] == "carry":
                joints["A"] += c["waypoints"]
            elif o["op"] == "turn":
                joints["B"] += [*c.get("waypoints", []), c["q_grasp"]]
    groups = {}
    for key in sorted({(r["side"], r["half"], r["rolled"]) for r in rows}):
        g = [r for r in rows if (r["side"], r["half"], r["rolled"]) == key]
        groups[f"{key[0]}, {'half' if key[1] else 'quarter'}, rolled {key[2]}"] = {
            "end_deg": [round(min(r["end"] for r in g), 2), round(max(r["end"] for r in g), 2)], "by_round": dict(Counter(r["tour"].split()[0] for r in g)),
            **{x: largest([r[x] for r in g]) for x in ("lag", "error", "torque", "ft", "seconds")}, "stopped": sum(r["stop"] for r in g)}
    top = sorted(rows, key=lambda r: -r["end"])[:8]
    sums = [-sum(s) for s in steps]                      # towards the limit = positive
    lim = []
    for arm in "AB":
        q = np.degrees(np.array(joints[arm]))
        for j in range(7):
            (lo, hi), (lo2, hi2) = RANGE[j], MODEL[j]
            a, b = float(q[:, j].min()), float(q[:, j].max())
            if (arm, j) == ("B", 6):                     # the plan does not know the rolls: the commands worked out above
                a, b = min(min(r["start"], r["end"]) for r in rows), max(r["end"] for r in rows)
            lim.append({"arm": arm, "joint": j + 1, "planned_deg": [round(a, 1), round(b, 1)], "room_to_manufacturers_range_deg": round(min(a - lo, hi - b), 1),
                        "room_to_model_range_deg": round(min(a - lo2, hi2 - b), 1)})
    return {"tours": dict(hold), "turns": len(rows), "roll_sign": sorted({r["sign"] for r in rows}), "groups": groups,
            "largest_ends": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k in ("tour", "hold", "side", "end", "small", "receives", "lag", "error")} for r in top],
            "null_tau": {"corrections": len(steps), "steps_each": dict(Counter(map(len, steps))), "towards_limit_deg": largest(sums), "away_from_limit_deg": round(min(sums), 3),
                         "largest_single_step_deg": max((abs(x) for s in steps for x in s), default=0), "steps_at_the_cap_of_2": sum(abs(x) >= 2 for s in steps for x in s),
                         "sums_above": {str(t): sum(x > t for x in sums) for t in (0.25, 0.5, 1.0, 2.0, 3.43)}},
            "arm_A_joint_2_at_the_model_limit": {k: int(v) for k, v in at_limit.items() if v},
            "joints": sorted(lim, key=lambda x: x["room_to_model_range_deg"])}


def between_turns() -> dict:
    """All cheapest ways from one turn to the next over the allowed steps: how often does B receive the cube, and how far has it rolled at the next turn?
    A cheapest plan consists of cheapest ways between its turns, so nothing else can occur in a plan of any length."""
    P = M.LP.FrozenPlanner()
    m, B, G = P._mod, P._B, P._G

    def nexts(s):
        for w, how, s2 in m.GR.neighbours(B, G, s):
            e = m.edge_key(B, s, how, s2)
            if e in P.allowed:
                yield w, e, s2

    def turns(s):
        f, t = m.GR.turnable(B, G, s)
        gid = B["lut"][s[2]][s[1]]
        return [] if f is None else [(t["face_dir"], q) for q in (1, 2, 3) if ("turn", gid, t["turn_grasp"], q) in P.allowed]

    todo, known = [P._start], {P._start}
    while todo:
        for _, _, s2 in nexts(todo.pop()):
            if s2 not in known:
                known.add(s2)
                todo.append(s2)
    starts, out = [s for s in known if turns(s)], Counter()
    for s0 in {P._start, *starts}:
        cost, ways, pq, no = {s0: 0}, {s0: {(0, 0, "y")}}, [(0, 0, s0)], 0
        while pq:
            c, _, s = heapq.heappop(pq)
            if c > cost[s]:
                continue
            for w, e, s2 in nexts(s):
                got = set()
                for n, r, pads in ways[s]:
                    if e[0] == "handoff" and e[1] == "A":
                        ax = e[4][-1]
                        got.add((n + 1, r + 90 * (ax != pads), ax))
                    else:
                        got.add((n, r, pads))
                if c + w < cost.get(s2, 1 << 60):
                    cost[s2], ways[s2], no = c + w, got, no + 1
                    heapq.heappush(pq, (c + w, no, s2))
                elif c + w == cost[s2] and not got <= ways[s2]:
                    ways[s2] = ways[s2] | got
                    no += 1
                    heapq.heappush(pq, (c + w, no, s2))
        for s in cost:
            for side, q in turns(s):
                for n, r, pads in ways[s]:
                    out[side, "half" if q == 2 else "quarter", n, r + 90 * (pads != "y")] += 1
    worst = {}
    for (side, kind, n, r) in out:
        a = worst.setdefault(f"{side}, {kind}", {"rolls": set(), "receives": set()})
        a["rolls"].add(r)
        a["receives"].add(n)
    n = max(k[2] for k in out if k[0] == "+x" and k[1] == "half" and k[3] == 180)
    end = PRE + 180 + 180
    return {"robot_states": len(known), "ways": {k: {x: sorted(v) for x, v in a.items()} for k, a in sorted(worst.items())}, "limit_deg": round(LIMIT, 2),
            "half_turn_on_x_after_180": {"without_correction_deg": round(end, 2), "room_deg": round(LIMIT - end, 2), "most_receives_before_it": n, "cap_of_one_correction_deg": NULL_CAP,
                                         "worst_deg": round(end + n * NULL_CAP, 2), "worst_with_retries_deg": round(end + (n + min(n, 3)) * NULL_CAP, 2)}}


def scored() -> dict:
    P, rows = M.LP.FrozenPlanner(), {}
    for seed in SCORED:
        steps = P.plan(random_scramble(6, seed + 500000), M.RL.START_GRASP)["steps"]
        r = {i: t for i, _, t in rolls_of_b(steps)}
        rows[seed] = sum(s["kind"] == "turn" and s["face_dir"] == "+x" and s["edge"][3] == 2 and r[i] == 180 for i, s in enumerate(steps))
    clean = [v for s, v in rows.items() if s < 33500]
    return {"rule": "random_scramble(6, seed + 500000), first draw of each registered seed; a draw that does not compile would be replaced",
            "clean_20_tours": sum(clean), "clean_tours_with_one": sum(v > 0 for v in clean), "fault_10_tours_if_run_to_the_end": sum(rows.values()) - sum(clean), "each": rows}


if __name__ == "__main__":
    print(json.dumps({"between_turns": between_turns(), "records": records(Path(sys.argv[1])), "scored_draws": scored()}, indent=1))
