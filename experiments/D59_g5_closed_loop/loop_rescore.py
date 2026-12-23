"""D59 W-12: independent re-scorer of an S7 / S8b run folder (DEVELOPMENT; UNSCORED; 2026-12-22).

Written from the plan text. It imports no other module of this folder and none of ``rubiknetic.g5_scoring`` (static test); from the
project it takes only the cube tables ``cube_logic.CubieCube`` and ``parse``. Its own parts:

  cube      facelets <-> cubie tables with this module's own facelet numbering (Kociemba)
  planning  the state used is chosen from the logged reading by its own rule; the turns must solve that state, and their number
            must be the smallest possible (own search, 3 turns from each side). It does NOT compute the robot plan again
  audit     injection, catches, completion and wrong readings, from the raw records only
  reserve   which replacement tours had to exist

Not covered here (primary verdict only): hash chains, code hashes, attempt registry, byte-equality of the robot plan. Same author as the
verdict: independent code, not an independent author.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from rubiknetic.cube_logic import ALL_MOVES, CubieCube, parse

CORNERS = (("URF", 8, 9, 20), ("UFL", 6, 18, 38), ("ULB", 0, 36, 47), ("UBR", 2, 45, 11), ("DFR", 29, 26, 15), ("DLF", 27, 44, 24),
           ("DBL", 33, 53, 42), ("DRB", 35, 17, 51))
EDGES = (("UR", 5, 10), ("UF", 7, 19), ("UL", 3, 37), ("UB", 1, 46), ("DR", 32, 16), ("DF", 28, 25), ("DL", 30, 43), ("DB", 34, 52),
         ("FR", 23, 12), ("FL", 21, 41), ("BL", 50, 39), ("BR", 48, 14))
CLEAN_TOURS, FAULT_REPEATS = {"S7": 4, "S8b": 12}, {"S7": 1, "S8b": 3}
FAULT_IDS = ["CF1", "CF2", "CF3", "CF4", "CF5", "CF6", "CF7", "CF8"]


def to_cube(s: str) -> CubieCube | None:
    if not isinstance(s, str) or len(s) != 54 or any(s[4 + 9 * i] != f for i, f in enumerate("URFDLB")):
        return None
    cp, co, ep, eo = [], [], [], []
    for _, *idx in CORNERS:
        c = [s[i] for i in idx]
        twist = next((k for k in range(3) if c[k] in "UD"), None)
        if twist is None:
            return None
        name = "".join(c[twist:] + c[:twist])
        cp.append(next((k for k, x in enumerate(CORNERS) if x[0] == name), -1))
        co.append(twist)
    for _, a, b in EDGES:
        for flip, name in ((0, s[a] + s[b]), (1, s[b] + s[a])):
            k = next((k for k, x in enumerate(EDGES) if x[0] == name), None)
            if k is not None:
                ep.append(k)
                eo.append(flip)
                break
        else:
            return None
    if -1 in cp or sorted(cp) != list(range(8)) or sorted(ep) != list(range(12)):
        return None
    c = CubieCube(tuple(cp), tuple(co), tuple(ep), tuple(eo))
    return None if c.invariant_violations() else c


def turned(c: CubieCube, moves) -> CubieCube:
    return c.apply_all(list(moves))


def _shells(start: CubieCube, depth: int) -> dict:
    seen, front = {start: 0}, [start]
    for d in range(1, depth + 1):
        new = []
        for c in front:
            for m in ALL_MOVES:
                n = c.apply(m)
                if n not in seen:
                    seen[n] = d
                    new.append(n)
        front = new
    return seen


@lru_cache(maxsize=1)
def _near_solved() -> dict:
    return _shells(CubieCube(), 3)


def fewest_turns(c: CubieCube) -> int | None:
    """0-6, or None if more than 6 are needed. (Turn sets are closed under inversion, so distances are symmetric.)"""
    home = _near_solved()
    if c in home:
        return home[c]
    best = min((d + home[x] for x, d in _shells(c, 3).items() if x in home), default=None)
    return best


def _known(v) -> bool:
    return v is not None and v["label"] == "KNOWN"


def chosen_state(d: dict) -> str | None:
    """View 1 if KNOWN, else the fused reading; a KNOWN reading that is not a possible cube, or is against a confident letter,
    gives nothing."""
    v = d["view1"] if _known(d["view1"]) else d["fused"]
    if not _known(v) or to_cube(v["state"]) is None:
        return None
    return v["state"] if all(a in ("?", b) for a, b in zip(v["confident"], v["state"])) else None


def was_injected(fault, audit) -> bool:
    i = audit["injection"]
    if not i or not fault or i["fault"] != fault:
        return False
    if fault == "CF3":
        a = abs(float(i["measures"].get("layer_off_deg", 0))) % 90
        return 10 <= a <= 80
    if fault == "CF4":
        return i["measures"].get("slip_mm", 0) >= 2 or i["measures"].get("slip_deg", 0) >= 4
    return True


def score(t: dict, r: dict) -> dict:
    if r["void"]:
        return {"class": "void", "injected": None, "wrong_known": 0, "plan_ok": True}
    rt, au = r["runtime"], r["audit"]
    inj = was_injected(t["fault"], au)
    gap = au["injection"]["before_point"] if inj and t["fault"] == "CF3" else -1
    wrong = sum(1 for k, d in enumerate(rt["readings"]) for v in (d["view1"], d["view2"], d["fused"])
                if _known(v) and (v["state"] != au["states"][k] or k == gap))
    # planning
    s = chosen_state(rt["readings"][0])
    plan = (rt["plan"] or {}).get("plan")
    turns = (plan or {}).get("turns") or []
    if s is None:
        ok = plan is None and not rt["commanded"]
    else:
        c = to_cube(s)
        n = fewest_turns(c)
        if n is None:
            ok = plan is None and not rt["commanded"]
        else:
            ok = plan is not None and rt["plan"]["read_state"] == s and len(turns) == n and turned(c, parse(" ".join(turns))).is_solved() \
                and [x["move"] for x in plan["steps"] if x["kind"] == "turn"] == turns
        ok = ok and rt["commanded"] == turns[:len(rt["commanded"])]
        if ok and n is not None:
            for p in rt["points"]:
                k = {"start": 0, "pre_turn": p["turn"], "post_turn": (p["turn"] or 0) + 1, "final": len(rt["commanded"])}[p["kind"]]
                if to_cube(p["expected"] or "") != turned(c, parse(" ".join(turns[:k]))):
                    ok = False
    stops = [p for p in rt["points"] if p["decision"] == "SAFE_STOP"]
    ended = rt["end"]["how"] == "PLAN_END" and not stops and rt["robot_stop"] is None
    if ended and rt["commanded"] != turns:
        ok = False
    if t["fault"] is None:
        home = to_cube(au["states"][-1])
        good = ended and rt["end"]["final_label"] == "CONFIRMED" and home is not None and home.is_solved() and au["final_solved"] \
            and au["g4_clean_ok"] and rt["points"][-1]["kind"] == "final"
        return {"class": "completed" if good else "not_completed", "injected": None, "wrong_known": wrong, "plan_ok": ok}
    if not inj:
        return {"class": "not_injected" if rt["end"]["how"] == "PLAN_END" else "stopped_before_injection", "injected": False,
                "wrong_known": wrong, "plan_ok": ok}
    k0 = au["injection"]["before_point"]
    cls = "missed"
    if stops and stops[0]["k"] >= k0:
        if stops[0]["named"]:
            cls = "caught_named"
        elif stops[0]["state"] == "UNKNOWN":
            cls = "caught_unknown"
    if cls == "missed" and t["fault"] in ("CF7", "CF8") and rt["robot_stop"] and rt["robot_stop"]["before_point"] >= k0:
        cls = "caught_robot"
    return {"class": cls, "injected": True, "wrong_known": wrong, "plan_ok": ok}


def rescore(folder: Path) -> dict:
    folder = Path(folder)
    doc = json.loads((folder / "MANIFEST.json").read_bytes())["list"]
    stage = doc["stage"]
    tours, missing = {}, []
    by_id = {t["tid"]: t for t in doc["trials"]}
    recs = {}
    for t in doc["trials"]:
        p = folder / t["cell"] / f"{t['tid']}.json"
        if p.exists():
            recs[t["tid"]] = json.loads(p.read_bytes())
            tours[t["tid"]] = score(t, recs[t["tid"]])
    for t in doc["trials"]:
        if t["cell"] != "reserve":
            if t["tid"] not in tours:
                missing.append(t["tid"])
        elif t["replaces"] in tours:
            wanted = tours[t["replaces"]]["injected"] is False
            if wanted and t["tid"] not in tours:
                missing.append(t["tid"])
            if not wanted and t["tid"] in tours:
                missing.append(f"{t['tid']} must not exist")
    out = {"stage": stage, "tours": tours, "missing": missing, "status": "INCOMPLETE" if missing else None, "lines": {}}
    if missing:
        return out
    clean = [x for i, x in tours.items() if by_id[i]["cell"] == "clean"]
    per_fault = {f: [x for i, x in tours.items() if by_id[i]["fault"] == f] for f in FAULT_IDS}
    voids = sum(x["class"] == "void" for x in tours.values())
    enough = all(sum(bool(x["injected"]) for x in v) >= FAULT_REPEATS[stage] for v in per_fault.values())
    missed = sum(x["class"] == "missed" for v in per_fault.values() for x in v)
    done = sum(x["class"] == "completed" for x in clean)
    out["lines"] = {"H1": "PASS" if sum(x["wrong_known"] for x in tours.values()) == 0 else "FAIL",
                    "H4": "FAIL" if missed else "PASS" if enough else "INCOMPLETE",
                    "H9": "PASS" if all(x["plan_ok"] for x in tours.values()) else "FAIL",
                    "void": "PASS" if voids * 100 <= len(tours) else "FAIL"}
    out["completed"] = done
    if stage == "S7":
        out["status"] = "REPORTED"
        return out
    out["lines"]["H8"] = "PASS" if done >= 10 and len(clean) == CLEAN_TOURS[stage] else "FAIL"
    vals = out["lines"].values()
    out["status"] = "FAIL" if "FAIL" in vals else "INCOMPLETE" if "INCOMPLETE" in vals else "LINES_PASS"
    return out
