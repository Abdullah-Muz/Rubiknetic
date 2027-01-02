"""D59: the judge's look at the robot's own record of a G5 tour (verdict side; PROPOSAL; DEVELOPMENT; UNSCORED; 2027-01-01). No MuJoCo; of the robot's program only its text is read, for the hash.

``look(t, r, out)`` -> (record, angles), two lists of sentences:

record   the robot's record and G5's own record of the same tour contradict each other, or a file is not the one that is named. The run is INVALID, as for every record that cannot be what it claims to be:
         program of the tour; plan file against the registered list; hidden turns; the reading, the solver's turns and the steps behind the plan that was flown; turns flown against turns commanded; how it ended, and **which channel stopped it, for which reason**
angles   what D63's ``paused_aim_check.problems`` says: angles of arm A, order of the plan parts, pauses without an entry. **A tour with such a sentence is not judged good**: a clean one is not completed (plan
         v3 section 2.3 (5): G4's criteria for a clean tour, and the angles are one of them), a tour with a fault proves no catch (PROPOSAL, as for a record or monitor that is not in order)

A made-up tour without a robot has nothing to look at; that is counted (``no_robot``). A REGISTERED tour without the robot's record is never good.
"""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

import reading_log as RL
import robot_tour as RT

D63 = Path(__file__).resolve().parents[1] / "D63_pausing_tour"
if str(D63) not in sys.path:
    sys.path.insert(0, str(D63))
import paused_aim_check as PC  # noqa: E402

NONE = "the robot's own record is missing: angles and order of the plans cannot be checked"

HOLD = "c1"                                                  # one-layer receives (P-211, plan v3 section 1)


@lru_cache(maxsize=1)
def program() -> dict:
    import pausing_source as S
    return json.loads(json.dumps(S.program(S.pausing(S.original()))))


def turns(ops: list) -> list[str]:
    return [o["move"] for o in ops if o["op"] == "turn"]


def against(t: dict, r: dict, rec: dict, raw: bytes) -> list[str]:
    rt, out = r["runtime"], []
    if rec.get("program") != program():
        out.append("the robot's record names another program than the pausing tour of today")
    if t["first_plan"] is not None and RT.sha(raw) != t["first_plan"]["sha256"]:
        out.append("the plan of the hidden part is not the one of the registered list")
    if t["seed"] is not None and rec["seed"] != t["seed"]:
        out.append(f"the robot flew with seed {rec['seed']}, the list names {t['seed']}")
    if rec["hold"] != HOLD:
        out.append(f"the robot flew with the grip {rec['hold']}, G5 has {HOLD} only")
    first = turns(json.loads(raw)["ops"])
    if first != t["hidden"].split() or r["audit"]["hidden"] != first:
        out.append(f"the plan of the hidden part turns {' '.join(first)}, the list says {t['hidden']}")
    plans = [e for e in rec["pauses"] if e.get("outcome") in PC.WENT_ON and turns(e["plan"]["ops"])]
    planned = rt["plan"]["plan"] if rt["plan"] else None
    if len(plans) > 1:
        out.append("more than one plan with turns came out of the pauses; the tour has one reading and one plan")
    for e in plans[:1]:
        if e["reading_sha256"] != RT.sha(RL.canonical(rt["readings"][0])):
            out.append("the plan that was flown was not made from the reading that the tour logged")
        if planned is None or (e.get("solver") or {}).get("solution") != " ".join(planned["turns"]) or turns(e["plan"]["ops"]) != planned["turns"]:
            out.append("the turns of the plan that was flown are not those that the solver gave for the reading")
        elif json.loads(json.dumps(e["plan"]["steps"])) != planned["steps"]:
            out.append("the steps of the plan that was flown are not those of the planning result")
    flown = [x["face"] for x in rec["turn_logs"].values()]
    if flown != (first + rt["commanded"])[:len(flown)] or len(flown) != len(first) + len(rt["commanded"]):
        out.append(f"the robot flew {' '.join(flown)}; hidden and commanded are {' '.join(first + rt['commanded'])}")
    out += RT.stop_problems(rt, rec)
    if rt["end"]["how"] == "PLAN_END" and not plans:
        out.append("the tour is said to have reached the end of its plan, but the robot never got one")
    if rt["end"]["how"] == "SAFE_STOP" and rec["safe_stop"] is None and (rt["end"]["channel"] == "robot" or rt["points"][-1]["kind"] != "final"):      # at the last look of all the robot has nothing left to stop
        out.append("the tour is said to have been stopped, but the robot flew on to the end of its list")
    return out


def look(t: dict, r: dict, out: Path, registered: bool) -> tuple[list[str], list[str]]:
    if not r.get("robot"):
        return [], [NONE] if registered else []
    try:
        rec, raw = RT.robot_record(out, r), (RT.beside(out, "tours") / r["tid"] / RT.PLAN).read_bytes()
    except (OSError, ValueError) as e:
        return [f"the robot's record: {e}"], [NONE]
    try:
        record = against(t, r, rec, raw)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError) as e:
        record = [f"the robot's record is not in the agreed form ({type(e).__name__}: {e})"[:300]]
    return record, PC.problems(rec, raw)
