"""D59 W-12: independent re-scorer of an S7 / S8b run folder (DEVELOPMENT; UNSCORED; revision 2, 2026-12-23).

Written from the plan text. It imports no other module of this folder and none of ``rubiknetic.g5_scoring`` (static test); from the
project it takes only the cube tables ``cube_logic.CubieCube`` and ``parse``. Its own parts:

  cube      facelets <-> cubie tables with this module's own facelet numbering (Kociemba)
  planning  the state used is chosen from the logged reading by its own rule; the turns must solve that state, and their number
            must be the smallest possible (own search, 3 turns from each side). It does NOT compute the robot plan again
  record    needed check points, images, evidence behind KNOWN and CONFIRM, rules of the monitor, words that tell the hidden turns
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


GRASP_WITHOUT_VIEW2, GRASP_AFTER_VIEW2 = "COAX-p97:n-x:y+y", "COAX-p97:n+z:y-y"
CENTRE_NUMBERS = {4, 13, 22, 31, 40, 49}


def pictures(rt: dict) -> list[tuple]:
    """(check point, view, camera, image hash) of every image that gave accepted samples."""
    return [(k, v, cam, x["sha256"]) for k, d in enumerate(rt["readings"]) for v in ("view1", "view2") if d[v]
            for cam, x in sorted(d[v]["cameras"].items()) if x and x["samples"]]


def believable(v: dict, cameras: int) -> bool:
    """A KNOWN view with a possible cube, letters that agree with it, at most 8 open facelets besides the centres, and 2 cameras."""
    if to_cube(v["state"]) is None or cameras < 2:
        return False
    open_ = [i for i in range(54) if v["confident"][i] == "?" and i not in CENTRE_NUMBERS]
    return len(open_) <= 8 and all(a in ("?", b) for a, b in zip(v["confident"], v["state"]))


def chosen_state(d: dict) -> str | None:
    """View 1 if KNOWN, else the fused reading; nothing if it is not believable or if any two views disagree in one facelet."""
    v = d["view1"] if _known(d["view1"]) else d["fused"]
    if not _known(v):
        return None
    count = {w: sum(1 for x in d[w]["cameras"].values() if x and x["samples"]) if d[w] else 0 for w in ("view1", "view2")}
    if not believable(v, count["view1"] + (0 if v is d["view1"] else count["view2"])):
        return None
    for i in range(54):
        seen = {t[i] for w in ("view1", "view2", "fused") if d[w] for t in (d[w]["confident"], d[w]["state"] or "?" * 54)}
        if len(seen - {"?"}) > 1:
            return None
    return v["state"]


def what_turned(before: str, after: str, order: str) -> str:
    a, b = to_cube(before), to_cube(after)
    hits = [m for m in ALL_MOVES if a.apply(m) == b]
    if a == b:
        return "nothing"
    if not hits:
        return "more than one turn"
    return "right" if str(hits[0]) == order else "amount" if hits[0].face == order[0] else "layer"


def was_injected(fault, r) -> bool | None:
    """None: the audit shows another fault than the registered one."""
    au, rt = r["audit"], r["runtime"]
    i = au["injection"]
    if not i or not fault:
        return False
    if i["fault"] != fault:
        return None
    k, m = i["before_point"], i["measures"]
    if fault in ("CF1", "CF2", "CF5"):
        n = len([p for p in rt["points"][:k + 1] if p["kind"] == "post_turn"])
        if k == 0 or n == 0 or rt["points"][k]["kind"] != "post_turn":
            return None
        w = what_turned(au["states"][k - 1], au["states"][k], rt["commanded"][n - 1])
        return False if w == "right" else True if w == {"CF1": "nothing", "CF2": "amount", "CF5": "layer"}[fault] else None
    if fault == "CF3":
        return au["layer_off_deg"][k] >= 10
    if fault == "CF4":
        return m.get("slip_mm", 0) >= 2 or m.get("slip_deg", 0) >= 4
    if fault == "CF6":
        return k == 0 and any(abs(m.get("setup_rotation_deg", 0) % 360 - q) <= 1 for q in (90, 180, 270))
    if fault == "CF8":
        return m.get("fall_mm", 0) >= 20
    names, way = m.get("cameras") or [], m.get("way")
    after = [(cam, x) for d in rt["readings"][k:] for v in ("view1", "view2") if d[v] for cam, x in d[v]["cameras"].items() if cam in names and x]
    if way == "dead":
        return None if any(x["samples"] for _, x in after) else bool(names)
    if way == "frozen":
        return None if any(len({x["sha256"] for c, x in after if c == cam}) > 1 for cam in names) else bool(names)
    return way == "moved" and m.get("moved_deg", 0) >= 1 and bool(names)


def needed(plan: dict | None) -> list[str]:
    """The check points as words: S start, U<i> after step i, B<i> / A<i> before and after turn step i, E end."""
    words = ["S"]
    for i, x in enumerate((plan or {}).get("steps") or []):
        words += [f"B{i}", f"A{i}"] if x["kind"] == "turn" else [f"U{i}"]
    return words + ["E"] if plan else words


def record_ok(r: dict) -> bool:
    """Every needed check point is there, every image is new, and each KNOWN and CONFIRM has its evidence; the monitor kept its rules."""
    rt, au = r["runtime"], r["audit"]
    pts, plan = rt["points"], (rt["plan"] or {}).get("plan")
    letter = {"start": "S", "unchanged": "U", "pre_turn": "B", "post_turn": "A", "final": "E"}
    walk = [letter[p["kind"]] + ("" if p["step"] is None else str(p["step"])) for p in pts if p["kind"] != "extra"]
    want = needed(plan)
    if walk != want[:len(walk)] or (rt["end"]["how"] == "PLAN_END" and walk != want):
        return False
    if len(rt["commanded"]) != sum(w[0] == "A" for w in walk) or any(p["decision"] == "SAFE_STOP" for p in pts[:-1]):
        return False
    if rt["robot_stop"] and rt["robot_stop"]["before_point"] + 1 != len(pts):
        return False
    i = au["injection"] or {"fault": None, "before_point": 0, "measures": {}}
    ice = set(i["measures"].get("cameras") or []) if i["measures"].get("way") == "frozen" else set()
    pics = [x for x in pictures(rt) if not (x[2] in ice and x[0] >= i["before_point"])]
    if len({x[3] for x in pics}) != len(pics):
        return False
    count = [{v: sum(1 for x in pics if x[0] == k and x[1] == v) for v in ("view1", "view2")} for k in range(len(pts))]
    for c in count:
        c["fused"] = c["view1"] + c["view2"]
    if any(_known(d[v]) and not believable(d[v], count[k][v]) for k, d in enumerate(rt["readings"]) for v in ("view1", "view2", "fused")):
        return False
    sure, waiting, flag = False, False, False                 # belief confirmed; contradiction open; slip flag open
    for k, p in enumerate(pts):
        halt, d = p["decision"] == "SAFE_STOP", rt["readings"][k]
        if p["kind"] == "post_turn":
            sure = False
        if p["evidence"] == "CONFIRM":
            v = "fused" if d["fused"] else "view1"
            if not count[k][v] or not backs(d[v], p["expected"], pts[k - 1]["expected"] if p["kind"] == "post_turn" else p["expected"]):
                return False
            sure = True
        if (flag and not halt) or (waiting and p["kind"] != "extra" and not halt and p["evidence"] != "CONFIRM"):
            return False
        if p["kind"] != "extra":
            waiting = p["evidence"] == "CONTRADICT"
        flag = p["slip"] == "SLIP"
        if not halt and ((p["kind"] == "pre_turn" and (waiting or not sure)) or (p["kind"] == "final" and (waiting or flag))):
            return False
    if rt["end"]["final_label"] == "CONFIRMED":
        return bool(sure and pts[-1]["kind"] == "final" and count[-1]["fused"] and rt["end"]["how"] == "PLAN_END")
    return True


def backs(v: dict, expected: str | None, before: str | None) -> bool:
    """The letters read confidently fit ``expected``, and at least two of them speak against each other single turn from ``before``."""
    if expected is None or before is None:
        return False
    if _known(v) and v["state"] == expected:
        return True
    read = [i for i in range(54) if v["confident"][i] != "?"]
    if any(v["confident"][i] != expected[i] for i in read):
        return False
    c = to_cube(before)
    others = {to_letters(x) for x in [c] + [c.apply(m) for m in ALL_MOVES]} - {expected}
    return all(sum(o[i] != expected[i] for i in read) >= 2 for o in others)


@lru_cache(maxsize=None)
def to_letters(c: CubieCube) -> str:
    f = ["URFDLB"[i // 9] if i in CENTRE_NUMBERS else "" for i in range(54)]
    for slot in range(8):
        for n in range(3):
            f[CORNERS[slot][1 + (n + c.co[slot]) % 3]] = CORNERS[c.cp[slot]][0][n]
    for slot in range(12):
        for n in range(2):
            f[EDGES[slot][1 + (n + c.eo[slot]) % 2]] = EDGES[c.ep[slot]][0][n]
    return "".join(f)


def tells_hidden_turns(r: dict) -> bool:
    """The hidden turns, written in any usual way, inside any word of the runtime part (the plan and its turns are left out)."""
    words = []

    def walk(x):
        if isinstance(x, dict):
            for a, b in x.items():
                words.append(a)
                walk(b)
        elif isinstance(x, list):
            for b in x:
                walk(b)
        elif isinstance(x, str):
            words.append(x)
    walk({a: b for a, b in r["runtime"].items() if a not in ("plan", "commanded")})
    flat = ["".join(ch for ch in w.lower() if ch.isalnum()) for w in words]
    flat = [w for w in flat if len(w) not in (54, 64)]                  # facelet strings and hashes
    forms = {"".join(h.lower().replace("'", p) for h in r["audit"]["hidden"]) for p in ("", "i", "p", "3", "prime")}
    return any(f in w for f in forms for w in flat)


def score(t: dict, r: dict) -> dict:
    if r["void"]:
        return {"class": "void", "injected": None, "wrong_known": 0, "plan_ok": True, "record_ok": True}
    rt, au = r["runtime"], r["audit"]
    inj = was_injected(t["fault"], r)
    wrong = sum(1 for k, d in enumerate(rt["readings"]) for v in (d["view1"], d["view2"], d["fused"])
                if _known(v) and (v["state"] != au["states"][k] or au["layer_off_deg"][k] >= 10))
    # planning
    first = rt["readings"][0]
    s = chosen_state(first)
    plan = (rt["plan"] or {}).get("plan")
    turns = (plan or {}).get("turns") or []
    c = to_cube(s) if s else None
    n = fewest_turns(c) if c else None
    if n is None:
        ok = plan is None and not rt["commanded"]
    else:
        ok = plan is not None and rt["plan"]["read_state"] == s and len(turns) == n and turned(c, parse(" ".join(turns))).is_solved() \
            and [x["move"] for x in plan["steps"] if x["kind"] == "turn"] == turns and starts_in_hand(plan, first)
        ok = ok and rt["commanded"] == turns[:len(rt["commanded"])]
        done = 0
        for p in rt["points"] if ok else []:
            done += p["kind"] == "post_turn"
            ok = ok and to_cube(p["expected"] or "") == turned(c, parse(" ".join(turns[:done])))
    stops = [p for p in rt["points"] if p["decision"] == "SAFE_STOP"]
    ended = rt["end"]["how"] == "PLAN_END" and not stops and rt["robot_stop"] is None
    if ended and rt["commanded"] != turns:
        ok = False
    rec = record_ok(r)
    out = {"injected": None, "wrong_known": wrong, "plan_ok": ok, "record_ok": rec, "tells": tells_hidden_turns(r), "other_fault": inj is None}
    if t["fault"] is None:
        home = to_cube(au["states"][-1])
        good = rec and ended and rt["end"]["final_label"] == "CONFIRMED" and home is not None and home.is_solved() and au["final_solved"] \
            and au["g4_clean_ok"] and rt["points"][-1]["kind"] == "final"
        return {**out, "class": "completed" if good else "not_completed"}
    out["injected"] = bool(inj)
    if not inj:
        return {**out, "class": "not_injected" if rt["end"]["how"] == "PLAN_END" else "stopped_before_injection"}
    k0 = au["injection"]["before_point"]
    cls = "missed"
    if stops and stops[0]["k"] >= k0:
        if stops[0]["named"]:
            cls = "caught_named"
        elif stops[0]["state"] == "UNKNOWN":
            cls = "caught_unknown"
    if cls == "missed" and t["fault"] in ("CF7", "CF8") and rt["robot_stop"] and rt["robot_stop"]["before_point"] >= k0:
        cls = "caught_robot"
    return {**out, "class": cls if rec else "missed"}


def starts_in_hand(plan: dict, reading: dict) -> bool:
    """The first robot step begins with the grasp that arm A holds after the reading."""
    held = GRASP_AFTER_VIEW2 if reading["view2"] else GRASP_WITHOUT_VIEW2
    if reading["grasp"] != held or plan["start_grasp"] != held or (plan["already_done"] is not None) != bool(reading["view2"]):
        return False
    if not plan["steps"]:
        return True
    e = plan["steps"][0]["edge"]
    return (e[1] if e[0] == "turn" else e[2]) == held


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
                    "record": "PASS" if all(x["record_ok"] for x in tours.values()) else "FAIL",
                    "void": "PASS" if voids * 100 <= len(tours) else "FAIL"}
    out["completed"] = done
    out["refused"] = sorted(i for i, x in tours.items() if x.get("tells") or x.get("other_fault"))
    if stage == "S7":
        out["status"] = "REPORTED"
        return out
    out["lines"]["H8"] = "PASS" if done >= 10 and len(clean) == CLEAN_TOURS[stage] else "FAIL"
    vals = out["lines"].values()
    out["status"] = "FAIL" if "FAIL" in vals else "INCOMPLETE" if "INCOMPLETE" in vals else "LINES_PASS"
    return out
