"""D62, pressing (P): reads finished jobs and applies ``press_rule`` (PROPOSAL; UNSCORED; 2026-12-24). No MuJoCo.

  python -B press_read.py check --job NAME --code CODE --out DIR      complete and readable through every later program? Prints "complete: yes" or the names of what fails, never a value; hard stops as names
  python -B press_read.py read  --step settings|twist|all --code CODE --out DIR     the reading of a step; prints JSON. ``settings`` also writes CHOSEN.json
"""
from __future__ import annotations

import sys

sys.modules.setdefault("mujoco", None)
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import traceback  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "D61_g6_long_plans"), str(HERE.parents[1] / "src")]
import press_files as F  # noqa: E402
import press_replay as J  # noqa: E402
import press_rule as P  # noqa: E402
from core_rotation_study import crooked, rotvec  # noqa: E402


def criteria(code: Path):
    """G4's own judge, from round 3's commit."""
    path = code / "experiments/E9_scored_g4/criteria.py"
    if J.blob(path.read_bytes()) != J.blobs()["experiments/E9_scored_g4/criteria.py"]:
        raise SystemExit(f"REFUSED: {path} is not round 3's version")
    spec = importlib.util.spec_from_file_location("g4_criteria", path)
    C = importlib.util.module_from_spec(spec)
    sys.modules["g4_criteria"] = C
    spec.loader.exec_module(C)
    return C


def record(code: Path, rd: str, tour: str) -> dict:
    return json.loads((code / "experiments/E9_scored_g4" / J.FOLDER[rd] / "run/results" / rd / f"{tour}.json").read_bytes())


def pose(poses: dict, name: str) -> tuple:
    a = poses[name]["A"]
    return np.array(a["p_mm"], float), np.array(a["R"], float)


def twist(poses: dict, a: str, b: str) -> np.ndarray:
    return np.degrees(rotvec(pose(poses, b)[1] @ pose(poses, a)[1].T))


def judge_turn(C, log: dict, move: str, tag: str, phases: dict, old: dict) -> list[str]:
    """G4's limits for a turn and its phases, without those that the same turn failed in the record."""
    new = C.turn_criteria(log, move, tag) + C._phase_failures(phases, [f"{p}_{tag}" for p in F.TURN])
    was = C.turn_criteria(old["turn_logs"][tag], move, tag) + C._phase_failures(old["phases"], [f"{p}_{tag}" for p in F.TURN if f"{p}_{tag}" in old["phases"]])
    was = {C.criterion_id(x) for x in was}
    return [x for x in new if C.criterion_id(x) not in was]


def pressing(C, tag: str, start: str, poses: dict, phases: dict, log: dict, trace: np.ndarray | None, names: list | None) -> dict:
    """One pressing in the words of ``press_rule``. Twist and shift are known at the ends of the phases; from the trace (every 5 ms) comes how near it was to a slip."""
    sq = [f"{p}_{tag}" for p in F.SQ]
    end = sq[-1]
    p0 = pose(poses, start)[0]
    out = {"side": log["side"], "before": crooked(pose(poses, start)[1]).tolist(), "after": crooked(pose(poses, end)[1]).tolist(), "contact": log["contact"],
           "press_deg": float(max(np.linalg.norm(twist(poses, start, n)) for n in sq)), "shift_mm": float(max(np.linalg.norm(pose(poses, n)[0] - p0) for n in sq)),
           "phase_failures": C._phase_failures(phases, sq), "pushes": log["pushes"], "a_holds_n": log.get("a_holds_n")}
    if trace is not None and len(trace):
        t = trace[:, 0]
        between = lambda a, b: (t > poses[a]["t"]) & (t <= poses[b]["t"])  # noqa: E731
        soft, whole = trace[between(sq[2], sq[3])], trace[between(start, end)]
        out["smallest_force_n"] = float(soft[:, 3:5].min()) if len(soft) else float("nan")
        out["largest_movement_mm"] = float(np.linalg.norm(whole[:, 7:10] - p0, axis=1).max()) if len(whole) else float("nan")
    return out


def branch(C, folder: Path, name: str, old: dict) -> dict:
    r, z = F.load(folder, name)
    row = {"tour": r["tour"], "place": f"{r['tour']} {r['tag']}", "tag": r["tag"], "cell": r["cell"]["name"], "failed": r["failed"], "sim_s": r["sim_s"], "wall_s": r["wall_s"]}
    if r["failed"]:
        return row
    row.update(pressing(C, r["tag"], r["start"], r["poses"], r["phases"], r["log"], z["trace"], None))
    if r["with_turn"]:
        tag = r["tag"]
        v = twist(r["poses"], f"TA_{tag}", f"TURN_{tag}")
        m, was = r["turn"]["move"], old["turn_logs"][tag]
        if abs(np.linalg.norm(v) - m["core_rot_deg"]) > 1e-6:
            raise ValueError("the turn's twist from the places and from the turn itself differ")
        row.update(move=was["face"], half=was["face"].endswith("2"), turn=v.tolist(), turn_deg=m["core_rot_deg"], without_deg=was["move"]["core_rot_deg"],
                   turn_failures=judge_turn(C, r["turn"], was["face"], tag, r["phases"], old))
    return row


def whole(C, folder: Path, old: dict) -> dict:
    """A tour with the pressing before every turn: every pressing and turn as in a branch, and the tour's own judgement beside the record's."""
    r, z = F.load(folder, "tour")
    out = {"tour": r["tour"], "failed": r["failed"], "rows": []}
    if r["failed"]:
        return out | {"stops": ["the simulation failed"]}
    poses, phases, order = r["phase_end_core_pose"], r["phases"], list(r["phases"])
    for tag, log in r["turn_logs"].items():
        start = order[order.index(f"SQ1_{tag}") - 1]
        row = {"tour": r["tour"], "place": f"{r['tour']} {tag}", "tag": tag, "cell": r["cell"]["name"], "failed": None}
        row.update(pressing(C, tag, start, poses, phases, r["press_log"][tag], z["tr"], None))
        row.update(move=log["face"], half=log["face"].endswith("2"), turn_deg=log["move"]["core_rot_deg"], without_deg=old["turn_logs"][tag]["move"]["core_rot_deg"],
                   turn_failures=judge_turn(C, log, log["face"], tag, phases, old))
        out["rows"].append(row)
    # the same handoffs of the same tour are compared: a fault counts if this handoff did not have it in the record
    cut = lambda x: x.split(": ", 1)[0] + ": " + " ".join(x.split(": ", 1)[-1].split()[:3])  # noqa: E731
    was = {cut(x) for x in C.handoff_criteria(old) + C.tour_clean(old)}
    out["stops"] = [x for x in C.handoff_criteria(r) + C.tour_clean(r) if cut(x) not in was]
    if out["stops"] and any("A7d-drop" in x for x in out["stops"]):
        out["false_drop_alarm_possible"] = "the alarm of P-227 can come without any pressing; the report names it"
    return out


def jobs(kind: str) -> list[str]:
    return [k for k, j in J.plan()["jobs"].items() if j["kind"] == kind]


def branches(C, code: Path, out: Path, name: str) -> list[dict]:
    j = J.job_of(name, out)
    old = record(code, j["round"], j["tour"])
    return [branch(C, out / name, f"{t}__{c['name']}", old) for t in j["tags"] for c in j["cells"]]


def pairs(rows: list, half: bool, without: set = frozenset()) -> list:
    tours = {}
    for r in rows:
        tours.setdefault(r["tour"], [])
        if r["half"] == half and (r["tour"], r["tag"]) not in without:
            tours[r["tour"]].append((r["without_deg"], r["turn_deg"]))
    return list(tours.values())


def settings(C, code: Path, out: Path) -> dict:
    p = J.plan()
    rows = [r for n in jobs("settings") for r in branches(C, code, out, n)]
    res = P.choose(rows, p["cells"])
    return {**res, "rows": rows}


def reading(C, code: Path, out: Path, last: bool) -> dict:
    """All twist jobs and whole tours that are finished."""
    done = lambda k: [n for n in jobs(k) if (out / f"{n}.ok").is_file()]  # noqa: E731
    rows = [r for n in done("twist") for r in branches(C, code, out, n)]
    W = [whole(C, out / n, record(code, J.plan()["jobs"][n]["round"], J.plan()["jobs"][n]["tour"])) for n in done("whole")]
    all_rows = rows + [r for w in W for r in w["rows"]]
    stops = [f"{r['place']}: {x}" for r in all_rows for x in P.faults(r)] + [f"{w['tour']}: {x}" for w in W for x in w["stops"]]
    good = [r for r in rows if not r["failed"]]
    complete = len(done("twist")) == len(jobs("twist"))
    res = P.verdict(pairs(good, True), pairs(good, False), stops, last and complete, unknown=pairs(good, True, P.KNOWN), whole=[p for w in W for p in pairs(w["rows"], True)] if W else [],
                    whole_wanted=len(jobs("whole")))
    n = len(all_rows)
    if res["word"] == P.LESS:
        res["always_with_it"] = P.sentence(n)
    near = [r for r in all_rows if not r["failed"]]
    return {**res, "pressings": n, "no_contact": sum(not r["contact"] for r in near), "smallest_force_on_a_pad_n": min((r["smallest_force_n"] for r in near), default=None),
            "largest_movement_mm": max((r["largest_movement_mm"] for r in near), default=None), "rows": rows, "whole_tours_read": W}


def check(C, code: Path, out: Path, name: str) -> tuple[list[str], list[str]]:
    """(what is missing or fails, hard stops). Goes through every later program, so that a job is complete only if the reading can use it."""
    j = J.job_of(name, out)
    folder, bad, stops = out / name, [], []
    try:
        if j["kind"] == "whole":
            bad += F.lacks_tour(folder)
            if not bad:
                w = whole(C, folder, record(code, j["round"], j["tour"]))
                stops = w["stops"] + [x for r in w["rows"] for x in P.faults(r)]
                P.verdict([[(1.0, 1.0)]], [], [], True, 10, whole=pairs(w["rows"], True) if w["rows"] else [], whole_wanted=1)
        else:
            for t in j["tags"]:
                for c in j["cells"]:
                    bad += [f"{t} {c['name']}: {x}" for x in F.lacks(folder, f"{t}__{c['name']}")]
            if not (folder / "replay.json").is_file():
                bad.append("replay.json")
            if not bad:
                rows = branches(C, code, out, name)
                P.choose(rows, j["cells"])
                if j.get("with_turn", True):
                    ok = [r for r in rows if not r["failed"]]
                    P.verdict(pairs(ok, True), pairs(ok, False), [], True, 10, unknown=pairs(ok, True, P.KNOWN))
                stops = [x for r in rows for x in P.faults(r)] if j["kind"] == "twist" else []
                json.dumps(F.plain(rows))
    except Exception as e:  # noqa: BLE001
        bad.append(f"{type(e).__name__} in {traceback.extract_tb(e.__traceback__)[-1].name}")
    return bad, sorted({s.split(":")[0] if s.startswith(("phase", "turn")) else s for s in stops})


def forecast(out: Path, name: str) -> str:
    """Trial only: did the largest push that arm B's own sensor felt lie where the force model of the page says? It judges the model, not the pressing, and shows no value."""
    f = json.loads((HERE / "results/press_forces_2026-12-24.json").read_bytes())["forecast_for_the_trial"]
    j = J.job_of(name, out)
    if j["cells"][0]["name"] != f["cell"]:
        return "not comparable: another setting"
    r, _ = F.load(out / name, f"{j['tags'][0]}__{f['cell']}")
    if r["failed"] or not r["log"]["contact"]:
        return "REFUTED: no contact, or the simulation failed"
    lo, hi = f["refuted_outside_n"]
    return "held" if lo <= max(p["most_n"] for p in r["log"]["pushes"]) <= hi else "REFUTED"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c, r = sub.add_parser("check"), sub.add_parser("read")
    c.add_argument("--job", required=True)
    r.add_argument("--step", required=True, choices=["settings", "twist", "all"])
    for s in (c, r):
        s.add_argument("--code", type=Path, required=True)
        s.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    C = criteria(a.code)
    if a.cmd == "check":
        bad, stops = check(C, a.code, a.out, a.job)
        print("complete: " + ("yes" if not bad else "NO: " + "; ".join(bad)))
        if not bad and J.plan()["jobs"][a.job]["kind"] in ("twist", "whole"):
            print("hard stop: " + ("no" if not stops else "YES"))
        if not bad and J.plan()["jobs"][a.job]["kind"] == "trial":
            print("force model: " + forecast(a.out, a.job))
        return 7 if bad else 3 if stops else 0
    if a.step == "settings":
        res = settings(C, a.code, a.out)
        if res["chosen"]:
            F.write(a.out / "CHOSEN.json", (json.dumps({"name": res["chosen"], "plan_sha256": hashlib.sha256(J.PLAN.read_bytes()).hexdigest()}) + "\n").encode())
    else:
        res = reading(C, a.code, a.out, True)
    print(json.dumps(F.plain(res), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
