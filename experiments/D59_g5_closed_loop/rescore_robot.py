"""D59: the re-scorer's own look at the robot's record of a G5 tour (PROPOSAL; DEVELOPMENT; UNSCORED; 2027-01-01).

Same questions as ``robot_check`` and D63's ``paused_aim_check``, written again; it imports neither them nor any other scorer. **The angles are worked out with the other one of G4's two programs:** the verdict asks the judge's
``aim_check.py``, this file the robot's own ``aim.py`` (frozen, loaded by its path). What both share is the table of fixed numbers, which is what G4 registered.

``look(t, r, folder)`` -> {"fits": bool, "angles": bool}. ``fits``: files, plan, hidden turns, reading, turns and end (who stopped it, and why) belong to this tour. ``angles``: every receive was flown with the angle that the whole list asks for, and the
parts of the plan follow on each other.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from functools import lru_cache
from pathlib import Path

EXPERIMENTS = Path(__file__).resolve().parents[1]
START = "COAX-p97:n-x:y+y"


def _who(reason: str, asked: bool) -> tuple:
    """(who ended the tour, what the tour's own record must call it), from the robot's word. Written again from G4's list of stop rules and from the pause's texts. ``asked``: the camera's last look asked for a stop."""
    if reason == "the camera's monitor":
        return "camera", None
    begins = (("A7d", "drop"), ("A2/I1 failed", "handoff_failed"), ("carry loss", "carry_loss"), ("carry/transit start", "start_discontinuity"), ("jam_stop", "jam"), ("R2", "other"))
    for head, name in begins:
        if reason.startswith(head):
            return "robot", name
    if reason.startswith("no plan after the pause") and asked:
        return "camera", None
    if reason.startswith(("no plan after the pause", "the plan does not fit", "the work in the pause", "the pause took longer", "too many pauses", "no pause is allowed")):
        return "robot", "other"
    return "nobody", None


@lru_cache(maxsize=1)
def _rule():
    spec = importlib.util.spec_from_file_location("d59_rescorer_aim", EXPERIMENTS / "D28_g4_planner/aim.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _flown_angles(known: list, upto: int) -> dict:
    """{number of the receive: angle} that the robot had for the first ``upto`` operations when it knew the list ``known``."""
    n = sum(o["op"].endswith("_receive") for o in known[:upto])
    return {k: v for k, v in _rule().angles([o for o in known if o["op"] != "pause"])[0].items() if k <= n}


def _hands(ops: list) -> bool:
    """Every operation takes the cube where the one before has left it."""
    who, where = "A", START
    for o in ops:
        if o["op"] == "b_receive":
            ok, who, where = (who, where) == ("A", o["A_gid"]), "B", o["B_gid"]
        elif o["op"] == "a_receive":
            ok, who, where = (who, where) == ("B", o["B_gid"]), "A", o["A_gid"]
        elif o["op"] == "turn":
            ok = (who, where) == ("A", o["A_gid"])
        else:
            ok, where = who == "A" and where != o["A_gid"], o["A_gid"]
        if not ok:
            return False
    return True


def _look(t: dict, r: dict, folder: Path) -> dict:
    d, names = folder.with_name(folder.name + "_tours") / t["tid"], r["robot"]["files"]
    raw = {n: (d / n).read_bytes() for n in names}
    if any(_sha(b) != names[n] for n, b in raw.items()):
        return {"fits": False, "angles": False}
    rec, first = json.loads(raw["record.json"]), json.loads(raw["plan.json"])
    rt, hidden = r["runtime"], t["hidden"].split()
    moves = lambda ops: [o["move"] for o in ops if o["op"] == "turn"]  # noqa: E731
    whole, on_time, given = list(first["ops"]), True, []
    for n, e in enumerate(rec["pauses"], 1):
        at = e["op"]
        on_time &= e["n"] == n and whole[at]["op"] == "pause"
        had = _flown_angles(whole, at)
        if "plan" in e and e["outcome"] in ("PLAN", "PICTURES_ONLY"):
            if _sha(json.dumps(e["plan"], sort_keys=True, separators=(",", ":")).encode()) != e["plan_sha256"]:
                return {"fits": False, "angles": False}
            whole[at:at + 1] = e["plan"]["ops"]
            on_time &= _flown_angles(whole, at) == had
            given += [e] if moves(e["plan"]["ops"]) else []
        else:
            on_time &= n == len(rec["pauses"]) and rec["safe_stop"] is not None and rec["safe_stop"]["op"] == at
    known = [o for o in whole if o["op"] != "pause"]
    flown = [x["face"] for x in rec["turn_logs"].values()]
    done = rec["ops_completed"]
    fits = rec["plan_sha256"] == _sha(raw["plan.json"]) and (t["first_plan"] is None or t["first_plan"]["sha256"] == rec["plan_sha256"]) and moves(first["ops"]) == hidden == r["audit"]["hidden"] \
        and flown == hidden + rt["commanded"] and rec["program"]["name"] == "seq_tour_pausing" and len(given) < 2
    fits = fits and rec["hold"] == "c1" and rec["seed"] == (rec["seed"] if t["seed"] is None else t["seed"])
    if rt["end"]["how"] == "SAFE_STOP" and rec["safe_stop"] is None:
        fits = fits and rt["end"]["channel"] != "robot" and rt["points"][-1]["kind"] == "final"
    if given:
        e, p = given[0], (rt["plan"] or {}).get("plan") or {}
        log = json.dumps(rt["readings"][0], sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode() + b"\n"
        fits &= e["reading_sha256"] == _sha(log) and p.get("turns") == moves(e["plan"]["ops"]) == (e["solver"] or {}).get("solution", "").split() and p.get("steps") == e["plan"]["steps"]
    if rt["end"]["how"] == "PLAN_END":
        fits &= rec["safe_stop"] is None and bool(given)
    elif rec["safe_stop"] is not None:
        why, look = rec["safe_stop"]["reason"], rt["points"][-1]
        who, name = _who(why, look["decision"] == "SAFE_STOP")
        fits &= who == rt["end"]["channel"] and name == (rt["robot_stop"] or {"reason": None})["reason"] and (who == "robot" or look["decision"] == "SAFE_STOP") \
            and (why != "the camera's monitor" or look["state"] == rec["safe_stop"]["state"])
    ended = done == len(known) and len(known) == len(whole) if rec["safe_stop"] is None else rec["safe_stop"]["op"] == done
    words = [o["op"] + (":" + o["move"] if o["op"] == "turn" else "") for o in whole]
    inside = [moves(whole[:done]), moves(whole[:done + 1])]
    same = json.dumps(rec["aim"], sort_keys=True) == json.dumps(_rule().angles(known)[1], sort_keys=True) and rec["online_rules"]["aim"] == _rule().NUMBERS_SHA256
    return {"fits": bool(fits), "angles": bool(on_time and ended and same and words == rec["ops"] and flown in inside and _hands(known))}


def look(t: dict, r: dict, folder: Path) -> dict:
    if not r.get("robot"):
        return {"fits": True, "angles": t["seed"] is None}                    # only a made-up tour may do without a robot
    try:
        return _look(t, r, Path(folder))
    except (OSError, KeyError, TypeError, ValueError, IndexError, AttributeError):
        return {"fits": False, "angles": False}
