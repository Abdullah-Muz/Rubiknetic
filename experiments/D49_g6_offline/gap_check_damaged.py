"""gap_check.py against damaged plans, with the real robot model (UNSCORED; static geometry; review 298c1b51, G1). Run by hand; the tests read its result.

  python -B gap_check_damaged.py --code CHECKOUT --out FILE.json --part named|numbers [--samples 300]          both parts go into the same file, one after the other

Every damaged copy is made from the genuine plan 528164 of round 3. **The list given with --known vouches for the damaged file itself,** as if it had been damaged before anybody noted its hash: only the
plan's own content can give it away. "found by" names the question that refused it. Then single numbers of what is flown, drawn at random, are changed a little: 1 mm, 0.2 degrees of a direction, 0.1 degrees
of a joint (0.0017 rad)."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import random
import sys
import tempfile
from pathlib import Path

import gap_check as GC

PLAN = GC.HERE.parents[1] / "experiments/D28_g4_planner/results/compiled/pilot_r3"


def first(p, op, side=None) -> dict:
    return next(o for o in p["ops"] if o["op"] == op and (side is None or o["side"] == side))


def damages(other: dict) -> dict:
    """{name: change of a plan, or the bytes of the file}"""
    def cut(n, *also):
        def f(p):
            p["ops"] = p["ops"][:n]
            for k in also:
                if k == "steps":
                    p["steps"] = p["steps"][:n]
                if k == "fail":
                    del p["fail"]
        return f

    def swap(i, j, *what):
        def f(p):
            for k in what:
                p[k][i], p[k][j] = p[k][j], p[k][i]
        return f

    def put(where, value):
        """``value``: added to a number, or put in its place."""
        def f(p):
            o = where(p)
            *way, last = o[1:]
            x = o[0]
            for k in way:
                x = x[k]
            x[last] = x[last] + value if isinstance(value, float) and isinstance(x[last], (int, float)) else value
        return f
    turn_y, receive, carry, b = (lambda p: first(p, "turn", "-y")), (lambda p: first(p, "a_receive")), (lambda p: first(p, "carry")), (lambda p: first(p, "b_receive"))
    ch = lambda w: (lambda p: (w(p)["plan"]["chosen"],))  # noqa: E731
    at = lambda w, *k: (lambda p: (*ch(w)(p), *k))  # noqa: E731

    def another_cube(p):
        p["meta"]["moves"] = p["meta"]["moves"].replace("F2", "B2", 1)

    def another_move(p):
        i = next(i for i, o in enumerate(p["ops"]) if o["op"] == "turn")
        m = p["ops"][i]["move"]
        for o in (p["ops"][i], p["steps"][i]):
            o["move"] = "B" + m[1:]
        p["meta"]["moves"] = "B" + p["meta"]["moves"][1:]

    def stored(p, w, *k, by):
        x = w(p)["plan"]
        for a in k[:-1]:
            x = x[a]
        x[k[-1]] += by
    return {
        "review: only the first 6 of 25 operations": cut(6), "review: the same, and the field fail removed": cut(6, "fail"), "review: arm B's grasp point of a side turn moved by 20 mm": put(at(turn_y, "p_grasp", 2), 0.020),
        "the last operation missing": cut(24), "first 6 operations and steps": cut(6, "steps"), "field fail removed": lambda p: p.pop("fail"), "fail not empty": lambda p: p.update(fail={"kind": "ik"}),
        "two operations exchanged": swap(3, 7, "ops"), "two steps exchanged": swap(3, 7, "steps"), "two operations and their steps exchanged": swap(3, 7, "ops", "steps"),
        "an operation twice": lambda p: p["ops"].insert(3, copy.deepcopy(p["ops"][3])), "an operation and its step twice": lambda p: [p[k].insert(3, copy.deepcopy(p[k][3])) for k in ("ops", "steps")],
        "an operation of another plan": lambda p: p["ops"].__setitem__(2, copy.deepcopy(next(o for o in other["ops"] if o["op"] == "a_receive" and o != p["ops"][2]))),
        "the operations of another plan": lambda p: p.update(ops=copy.deepcopy(other["ops"])), "the turns named are those of another cube": another_cube, "another face turned, everywhere in the text": another_move,
        "the cost changed": lambda p: p.update(plan_cost=[p["plan_cost"][0] + 2, p["plan_cost"][1]]), "the cube turned otherwise by a carry": lambda p: p["steps"][0].update(R_after=[[0, 1, 0], [1, 0, 0], [0, 0, -1]]),
        "arm A's grasp point moved by 20 mm": put(at(receive, "p_grasp", 1), 0.020), "arm A's grasp joints moved": put(at(receive, "q_grasp", 3), 0.05), "arm A's place before the grasp moved": put(at(receive, "q_app", 5), 0.10),
        "a point in the middle of arm A's way moved": put(at(receive, "waypoints", 5, 2), 0.05), "a point of arm A's way missing": lambda p: ch(receive)(p)[0]["waypoints"].pop(4),
        "a point of a carry moved": put(at(carry, "waypoints", 18, 4), 0.02), "arm B's grasp joints of a side turn moved": put(at(turn_y, "q_grasp", 0), 0.02), "arm B's way to a side turn moved": put(at(turn_y, "waypoints", 12, 1), 0.03),
        "arm B's joints of a front turn moved": put(at(lambda p: first(p, "turn", "+x"), "q_grasp", 6), 0.05), "another grasp named": lambda p: ch(receive)(p)[0].update(gid="COAX-p97:n+z:y-y"),
        "arm B's pads named wrongly": lambda p: b(p).update(pad_axis="y" if b(p)["pad_axis"] == "z" else "z"), "arm A's nominal place moved by 5 mm": put(lambda p: (receive(p)["nomA"], "p", 0), 0.005),
        "arm B's posture beside arm A's way moved": put(lambda p: (receive(p)["plan"]["qB"], "c1", 2), 0.05), "a number that is none": put(at(receive, "p_grasp", 0), math.nan),
        "a value of the compiler changed: another model": lambda p: stored(p, receive, "chosen", "per_class_min", "self_A", by=0.001), "the stored distance to the stand changed: another model": lambda p: stored(p, carry, "chosen", "stand_clear_no_hull_m", by=0.001),
        "an empty file": b"", "an empty object": b"{}", "a list": b"[]", "half a file": "half", "a number too large": "1e999", "a field given twice": "twice"}


def make(name, change, raw: bytes) -> bytes:
    if isinstance(change, bytes):
        return change
    if change == "half":
        return raw[:len(raw) // 2]
    if change == "1e999":
        return raw.replace(b'"waypoints": [[', b'"waypoints": [[1e999, ', 1)
    if change == "twice":
        return b'{"fail": null, ' + raw.lstrip()[1:]
    p = json.loads(raw)
    change(p)
    return json.dumps(p).encode()


def flown_numbers(p: dict) -> list[tuple]:
    """(path to the number, change) of everything the arms are sent to."""
    out = []
    for i, o in enumerate(p["ops"]):
        c = ("ops", i, "plan", "chosen")
        ch = (o.get("plan") or {}).get("chosen") or {}
        for k in ("waypoints",):
            out += [((*c, k, j, n), 0.1 * math.pi / 180) for j, w in enumerate(ch.get(k) or []) for n in range(7)]
        for k in ("q_grasp", "q_app"):
            out += [((*c, k, n), 0.1 * math.pi / 180) for n in range(7) if ch.get(k)]
        out += [((*c, "p_grasp", n), 0.001) for n in range(3) if ch.get("p_grasp")] + [((*c, "R_grasp", a, b), 0.0035) for a in range(3) for b in range(3) if ch.get("R_grasp")]
        nom = o["nomA"]
        out += [(("ops", i, "nomA", "q", n), 0.1 * math.pi / 180) for n in range(7) if nom["kind"] == "fk"] + [(("ops", i, "nomA", "p", n), 0.001) for n in range(3) if nom["kind"] != "fk"]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--code", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--part", choices=("named", "numbers"), required=True)
    ap.add_argument("--samples", type=int, default=300)
    a = ap.parse_args()
    raw, other = (PLAN / "seq_528164.json").read_bytes(), json.loads((PLAN / "seq_528163.json").read_bytes())
    M, report, out = GC.tool("clearance_remeasure").Measure(a.code), GC.tool("clearance_report"), json.loads(a.out.read_text()) if a.out.exists() else {"what": __doc__.split("\n")[0]}
    if a.part == "numbers":
        return numbers(json.loads(raw), M, a, out)
    out["named"] = {}
    with tempfile.TemporaryDirectory() as d:
        for name, change in {"genuine": lambda p: None, **damages(other)}.items():
            f = Path(d) / "seq_528164.json"
            b = raw if name == "genuine" else make(name, change, raw)
            f.write_bytes(b)
            known = {f.name: {"sha256": hashlib.sha256(b).hexdigest(), "moves": None, "from": "a list that vouches for the damaged file"}}
            r = GC.check([f], known, "c1", M, report, [], Path(d) / "r.json", {})["seq_528164"]
            out["named"][name] = {"state": r["state"], "measured": bool(r["rows"]), "why": r["not_measured"][:3]}
    a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    bad = [k for k, v in out["named"].items() if (v["state"] == GC.NOT_MEASURED) == (k == "genuine")]
    print(len(out["named"]) - 1, "damaged plans; wrong word:", bad)
    return 1 if bad else 0


def numbers(p: dict, M, a, out: dict) -> int:
    rng = random.Random(886030)
    L = flown_numbers(p)
    missed, first_word = [], {}
    for way, by in rng.sample(L, min(a.samples, len(L))):
        q = copy.deepcopy(p)
        x = q
        for k in way[:-1]:
            x = x[k]
        x[way[-1]] += by
        why = GC.whole(q) or GC.fits(q, M)
        if not why:
            missed.append([str(k) for k in way])
        kind = f"{p['ops'][way[1]]['op']} {way[4] if way[2] == 'plan' else 'nomA'}"
        n = first_word.setdefault(kind, [0, 0])
        n[0] += 1
        n[1] += bool(why)
    out["one number changed a little"] = {"flown numbers in the plan": len(L), "tried": min(a.samples, len(L)), "missed": missed, "tried and found by kind": first_word}
    a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("small changes missed:", len(missed), "of", min(a.samples, len(L)), first_word)
    return 1 if missed else 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main())
