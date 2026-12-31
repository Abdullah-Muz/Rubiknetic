"""D62: what ``clearance_remeasure.py`` found, beside the compiler's limits and the simulation's own contact counts (UNSCORED; DEVELOPMENT; 2026-12-24). No MuJoCo.

  python -B clearance_report.py ROOT FILE... --out FILE
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

BLOCK = ("arm_arm", "robot_table", "self_A", "self_B", "robot_cube")
ROUND = {"pilot_d10": ("pilot_d10", "D10"), "pilot_r2": ("pilot_r2", "PR2"), "pilot_r3": ("pilot_r3", "PR3")}
CONTACTS = ("arm_arm", "robot_table", "robot_cube_nonpad", "robot_stand", "robot_block")
OWN_KNUCKLE = 14.65                                           # mm: the holding hand's knuckles sit 14.69 mm from the cube in every grasp; the compiler lowers its limit to that (compile.py a_grasp_alone)


def limit(path: str, c: str) -> float:
    """The planner's own limit for a class on a path, in mm; 0 = it only asks for no contact."""
    if path == "transit":
        return 10.0 if c.startswith("self") else 15.0        # 15 mm; self-distances get a credit of 5 mm (tour_plan.py SELF_CREDIT)
    if path == "carry":
        return 10.0
    if path == "B's way to the turn":
        return OWN_KNUCKLE if c == "robot_cube" else 15.0
    return 0.0


def least(row: dict, which: str) -> tuple:
    c = min(BLOCK + (("robot_stand",) if row["path"].startswith("carry") else ()), key=lambda k: row[which][k])
    return row[which][c], c


def wrong(rows: list) -> dict:
    """Per class: in how many paths the believed gap is more than 1 mm too large, and the smallest real gap in all paths."""
    out = {}
    for c in BLOCK + ("robot_stand",):
        R = [r for r in rows if c != "robot_stand" or r["path"] == "carry"]
        e = np.array([r["believed_mm"][c] - r["real_mm"][c] for r in R])
        out[c] = {"paths": len(R), "more_than_1_mm_too_large": int((e > 1).sum()), "more_than_0.1_mm_too_small": int((e < -0.1).sum()), "smallest_real_mm": round(min(r["real_mm"][c] for r in R), 1), "smallest_believed_mm": round(min(r["believed_mm"][c] for r in R), 1)}
    return out


def phases_of(rec: dict, ops: list) -> list:
    """The names of the simulation's phases that belong to each operation of the plan."""
    out, k, carries, seen = [], 0, 0, set()
    names = list(rec["phases"])
    base = lambda p, n: [x for x in names if x == f"{p}_{n}" or x.startswith(f"{p}_{n}#")]  # noqa: E731
    for o in ops:
        if o["op"] in ("a_receive", "b_receive"):
            k += 1
            out.append([x for p in (("P1", "H1", "H2", "H3", "H4", "H5", "H6", "BACK") if o["op"] == "b_receive" else ("T1", "R1", "R2", "R3", "R4", "R5", "R6")) for x in base(p, k)])
        elif o["op"] == "carry":
            carries += 1
            out.append([x for p in ("C1_park", "C2_carry", "C3_unpark") for x in names if x == (p if carries == 1 else f"{p}#{carries}")])
        else:
            t = f"t{k}"
            while t in seen:
                t += "+"
            seen.add(t)
            out.append([x for p in ("TP", "TA", "TURN", "TR") for x in base(p, t)])
    return out


def main() -> None:
    root, files, dest = Path(sys.argv[1]), [Path(x) for x in sys.argv[2:sys.argv.index("--out")]], Path(sys.argv[sys.argv.index("--out") + 1])
    test, rows, sim = None, [], {}
    for f in files:
        d = json.loads(f.read_bytes())
        test = test or d["test"]
        for plan, L in d["plans"].items():
            rd, name = plan.split("/")
            folder, exp = ROUND[rd]
            seed = name.split("_")[1]
            trials = {str(t["draw_seed"]): t for t in json.loads((root / "experiments/E9_scored_g4" / folder / "trials.json").read_bytes())["trials"]}
            t = trials.get(seed)
            hold, tid, rec = (t["hold"], t["tid"], None) if t else (None, None, None)
            ops = json.loads((root / "experiments/D28_g4_planner/results/compiled" / rd / f"{name}.json").read_bytes())["ops"]
            if t:
                rec = json.loads((root / "experiments/E9_scored_g4" / folder / "run/results" / exp / f"{tid}.json").read_bytes())
                ph = phases_of(rec, ops)
                sim[tid] = {"operations_done": rec.get("ops_completed"), **{c: int(max((v.get(c) or 0) for v in rec["phases"].values())) for c in CONTACTS}}
            for r in L:
                if r.get("no_ik"):
                    rows.append({**r, "plan": plan, "tour": tid, "flown": False})
                    continue
                flown = bool(t) and r["op"] < rec["ops_completed"] and r.get("hold") in (None, hold)
                logged = None
                if flown:
                    P = [rec["phases"][x] for x in ph[r["op"]]]
                    logged = {c: int(max([p.get(c) or 0 for p in P] or [0])) for c in CONTACTS} | {"phases": len(P)}
                rows.append({**r, "plan": plan, "tour": tid, "flown": flown, "logged_contacts": logged})
    ok = [r for r in rows if not r.get("no_ik")]
    judged = [r for r in ok if r["path"] != "carry, only the compiler's 37 points"]
    # does the re-made check say what the plan stores?
    diff, both = [], {}
    for r in ok:
        if r["path"] in ("transit", "carry, only the compiler's 37 points"):                    # these are stored as the smaller value of both grip depths
            both.setdefault((r["plan"], r["op"]), []).append(r)
        elif r["path"] != "carry":
            diff += [abs(r["believed_mm"][c] - 1e3 * r["stored"][c]) for c in BLOCK if (r.get("stored") or {}).get(c) is not None]
    for L in both.values():
        diff += [abs(min(x["believed_mm"][c] for x in L) - 1e3 * L[0]["stored"][c]) for c in BLOCK]
    fine = {(r["plan"], r["op"], r["hold"]): r for r in ok if r["path"] == "carry"}
    coarse = [(r, fine[(r["plan"], r["op"], r["hold"])]) for r in ok if r["path"].startswith("carry, only")]
    table = {}
    for r in judged:
        t = table.setdefault(r["path"], {"paths": 0, "believed_least_mm": 99.0, "real_least_mm": 99.0, "largest_overstatement_mm": 0.0, "below_the_planners_limit": 0, "of_these_flown": 0, "limit_mm": sorted({limit(r["path"], c) for c in BLOCK}),
                                         "below_10_mm": 0, "below_5_mm": 0, "touching": 0, "looked_at_by_the_compiler": r["path"] not in ("A leaves its old grasp", "A goes to its new grasp", "B's last 40 mm to the turn")})
        b, v = least(r, "believed_mm")[0], least(r, "real_mm")[0]
        t["paths"] += 1
        t["believed_least_mm"], t["real_least_mm"] = min(t["believed_least_mm"], b), min(t["real_least_mm"], v)
        t["largest_overstatement_mm"] = round(max(t["largest_overstatement_mm"], max(r["believed_mm"][c] - r["real_mm"][c] for c in BLOCK)), 1)
        under = [c for c in BLOCK + (("robot_stand",) if r["path"] == "carry" else ()) if r["real_mm"][c] < limit(r["path"], c)]
        r["below_limit"] = under
        t["below_the_planners_limit"] += bool(under)
        t["of_these_flown"] += bool(under) and r["flown"]
        t["below_10_mm"] += v < 10
        t["below_5_mm"] += v < 5
        t["touching"] += v <= 0

    def short(r):
        v, c = least(r, "real_mm")
        return {"plan": r["plan"], "tour": r["tour"], "flown": r["flown"], "step": r["op"], "path": r["path"], "hold": r.get("hold"), "move": r.get("move"), "side": r.get("side"), "real_mm": round(v, 1), "believed_mm": round(r["believed_mm"][c], 1),
                "class": c, "parts": (r["where"].get(c) or {}).get("parts"), "logged_contacts": r["logged_contacts"]}
    small = sorted(judged, key=lambda r: least(r, "real_mm")[0])
    kinds, seen = [], set()
    for r in small:
        x = short(r)
        k = (x["path"], x["hold"], x["side"], x["class"], tuple(x["parts"] or ()), round(x["real_mm"]))
        if k not in seen:
            seen.add(k)
            kinds.append({**x, "paths_like_this": sum(1 for q in judged if q["path"] == r["path"] and q.get("hold") == r.get("hold") and q.get("side") == r.get("side") and least(q, "real_mm")[1] == x["class"]
                                                      and abs(least(q, "real_mm")[0] - x["real_mm"]) < 0.6)})
    under = [{**short(r), "classes": {c: {"real": r["real_mm"][c], "believed": r["believed_mm"][c], "limit": limit(r["path"], c), "parts": (r["where"].get(c) or {}).get("parts")} for c in r["below_limit"]}} for r in judged if r["below_limit"]]
    out = {"check_of_the_check": {**test, "remade_check_against_the_values_stored_in_the_plans_mm": {"compared": len(diff), "largest_difference": round(max(diff), 6)}},
           "paths": len(judged), "poses_per_waypoint": "0.01 rad per joint at most", "no_inverse_kinematics": sum(bool(r.get("no_ik")) for r in rows), "by_path": table,
           "ten_smallest": [short(r) for r in small[:10]], "ten_smallest_kinds": kinds[:10], "below_the_planners_limits": under,
           "operations_below_a_limit": len({(x["plan"], x["step"]) for x in under}), "largest_change_of_a_real_gap_by_sampling_a_carry_finer_mm": round(max(a["real_mm"][c] - b["real_mm"][c] for a, b in coarse for c in BLOCK + ("robot_stand",)), 2),
           "how_wrong_the_contact_list_is": wrong(judged),
           "flown_with_contact": [short(r) for r in judged if r["flown"] and any(r["logged_contacts"][c] for c in CONTACTS)],
           "contacts_logged_in_the_simulation": sim, "flown_paths": sum(r["flown"] for r in judged), "flown_paths_with_a_logged_contact": sum(bool(r["flown"] and any(r["logged_contacts"][c] for c in CONTACTS)) for r in judged),
           "least_flown_mm": round(min(least(r, "real_mm")[0] for r in judged if r["flown"]), 1)}
    dest.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: out[k] for k in ("check_of_the_check", "paths", "no_inverse_kinematics", "by_path", "ten_smallest_kinds", "operations_below_a_limit", "largest_change_of_a_real_gap_by_sampling_a_carry_finer_mm", "how_wrong_the_contact_list_is", "flown_with_contact", "flown_paths", "flown_paths_with_a_logged_contact", "least_flown_mm")}, indent=1))
    print("below limits:", len(under))


if __name__ == "__main__":
    main()
