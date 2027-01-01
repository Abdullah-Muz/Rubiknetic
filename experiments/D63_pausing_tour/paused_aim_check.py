"""D63, M2: the judge's own look at the aiming angles of a tour that paused (PROPOSAL; UNSCORED; 2027-01-01). No MuJoCo; nothing of the robot's program is imported.

G4's judge works the angles out from the plan FILE (E9 ``verdict.py``, ``aim_check.expected_of_file``). In a tour that paused this file holds only the first part, so G4's judge would fail a good tour, and D59's
judges do not look at the angles at all. Here the whole list of operations is put together again from the plan file and the record's ``pauses[].plan``, and G4's second program ``aim_check.expected`` is asked
about exactly that list. A tour without a pause is the special case without entries: then angles and places are judged as by G4's ``criteria._aim_failures`` (a test compares them).

Since the second reading (2027-01-01, R1, R5, R7) also: what was flown must be what the list explains (``flown``, for every tour; G4 looks at that in other criteria, so this is stricter and stays so: the list
is made from the record here), and in a paused tour the entries must be numbered without a gap and their steps must follow on each other (``in_order``, with the pause's own book-keeping ``whereabouts.py`` and,
since the closing reading, a second time with ``by_operations``, which shares nothing with it).

  problems(record, plan_bytes) -> []           nothing wrong; otherwise one sentence for each thing that is. NOT_CHECKABLE is a failure, never a pass
  expected_of_record(record, plan_bytes)       the angles, or None: the same form as ``aim_check.expected_of_file``, for a judge that wants to hand them to G4's ``criteria`` as ``aim_angles``

What it cannot see: whether the hand really took the angle that stands in the record. G4's check does not see that either. A record of the proof tour is NOT_CHECKABLE here: it leaves the plans out on purpose
and is compared with the stored tour instead. Nor: a path or a grasp point changed in a pause's plan together with its hash, because that hash stands in the same record. Plan file and hashes have to be compared
with what was written down elsewhere (registered list, witness line); that is the runner's and G5's judge's part.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from whereabouts import Where, operations_differ  # noqa: E402

_spec = importlib.util.spec_from_file_location("d63_ro_aim_check", Path(__file__).resolve().parents[1] / "E9_scored_g4" / "aim_check.py")
AC = importlib.util.module_from_spec(_spec)                  # G4's second program, unchanged
_spec.loader.exec_module(AC)

WENT_ON = ("PLAN", "PICTURES_ONLY")                          # outcomes of a pause after which the tour goes on (pause.py)
RECEIVES = ("a_receive", "b_receive")


class NotCheckable(Exception):
    pass


def canonical_sha256(plan: dict) -> str:
    """As pause.py writes it."""
    return hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def real(ops: list) -> list:
    return [o for o in ops if o["op"] != "pause"]


def text(o: dict) -> str:
    return o["op"] + (":" + o["move"] if o["op"] == "turn" else "")


def whole_list(rec: dict, plan_bytes: bytes) -> tuple[list, list]:
    """(every operation of the tour, [(number of the pause, its place, the list as it was known before it)]). Raises NotCheckable if the record does not give the list, or gives another one."""
    if hashlib.sha256(plan_bytes).hexdigest() != rec.get("plan_sha256"):
        raise NotCheckable("the plan file is not the one that the record names (plan_sha256)")
    ops, before = list(json.loads(plan_bytes)["ops"]), []
    pauses = rec.get("pauses") or []
    for n, e in enumerate(pauses):
        i = e.get("op")
        if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(ops) or ops[i]["op"] != "pause":
            raise NotCheckable(f"pause {n} is at place {i!r}, and there is no pause in the list")
        before.append((n, i, list(ops)))
        if e.get("outcome") in WENT_ON:
            plan = e.get("plan")
            if not isinstance(plan, dict) or not isinstance(plan.get("ops"), list):
                raise NotCheckable(f"pause {n}: its plan is not in the record")
            if canonical_sha256(plan) != e.get("plan_sha256"):
                raise NotCheckable(f"pause {n}: its plan is not the one of its hash")
            ops[i:i + 1] = plan["ops"]
        elif n != len(pauses) - 1 or not rec.get("safe_stop"):
            raise NotCheckable(f"pause {n} ended with {e.get('outcome')!r}, but the tour went on")
    if [text(o) for o in ops] != rec.get("ops"):
        raise NotCheckable("the operations put together from plan file and pauses are not those of the record")
    return ops, before


def turns(ops: list) -> list:
    """(place, name, move) of every turn; names as in the record: t, number of the receive, + for each further turn in the same grasp."""
    out, k, more = [], 0, 0
    for i, o in enumerate(ops):
        if o["op"] in RECEIVES:
            k, more = k + 1, 0
        elif o["op"] == "turn":
            out.append((i, f"t{k}" + "+" * more, o["move"]))
            more += 1
    return out


def not_aimed(ops: list) -> set:
    """Names of the half turns without a receive of arm A directly before them."""
    return {name for i, name, move in turns(ops) if move.endswith("2") and not (i and ops[i - 1]["op"] == "a_receive")}


def flown(rec: dict, ops: list) -> list[str]:
    """Does the list explain what the record says was flown? ``ops``: the whole list; a "pause" in it was never reached."""
    done, logs, stop, known = rec["ops_completed"], rec["turn_logs"], rec["safe_stop"], real(ops)
    left = [i for i, o in enumerate(ops) if o["op"] == "pause"]
    have, must = {n: x["face"] for n, x in logs.items()}, {n: m for i, n, m in turns(known) if i < done}
    out = []
    if have != must and have != {**must, **{n: m for i, n, m in turns(known) if i == done}}:          # the second: stopped in that turn
        out.append(f"turns flown: {have}; the first {done} operations of the list have {must}")
    if stop is None and (left or done != len(known)):
        out.append(f"the tour ended without a stop after {done} operations; the list has {len(known)}, and {len(left)} pauses without an entry")
    if stop is not None and stop["op"] != done:
        out.append(f"the tour stopped at operation {stop['op']}, but {done} operations are said to be done")
    if stop is not None and left:
        last = (rec.get("pauses") or [{}])[-1]
        if stop["op"] > left[0] or (stop["op"] == left[0] and (last.get("op") != left[0] or last.get("outcome") in WENT_ON)):
            out.append(f"the tour stopped at operation {stop['op']}, and the pause at place {left[0]} has no entry that says so")
    return out


_V = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}
_CUBE = {"U": "+x", "D": "-x", "R": "+y", "L": "-y", "B": "+z", "F": "-z"}                            # where each face lies at the start
_START = "COAX-p97:n-x:y+y"                                  # arm A's grasp at the start
_JOINTS_RAD = 0.2                                            # as G4's plan gate G5 (check_plans.py, P-195) and the pause itself; in the stored plans the difference is 0.000


def by_operations(ops: list) -> str | None:
    """The same question as ``Where.follow``, answered a second time from the COMPILED operations alone: their grasps, the rotation of each carry (``Qc``), side and face of each turn, and arm A's joints, which must
    begin each way where the way before has ended (two parts with the same words in the wrong order differ only there). It shares neither program nor
    data (``steps``) with ``whereabouts.py``, which the pause itself uses, so a fault there does not hide itself here. ``ops``: without pauses."""
    def turned(Q, v):
        return tuple(int(round(sum(Q[r][c] * v[c] for c in range(3)))) for r in range(3))
    holder, grasp, lies, pads, roll = "A", _START, {f: _V[s] for f, s in _CUBE.items()}, "y", 0
    stands = None                                            # arm A's joints, as soon as an operation has said them
    for i, o in enumerate(ops):
        if o["op"] in ("carry", "a_receive"):
            c = o["plan"]["chosen"]
            begins = o["plan"]["qA_start"] if o["op"] == "a_receive" else c["waypoints"][0]
            off = 0.0 if stands is None else max(abs(x - y) for x, y in zip(begins, stands, strict=True))
            if not off <= _JOINTS_RAD:
                return f"operation {i} ({o['op']}) begins {off:.3f} rad away from where arm A stands"
            stands = c["waypoints"][-1] if o["op"] == "carry" else [g + 2 * math.pi * round((p - g) / (2 * math.pi)) for p, g in zip(c["q_app"], c["q_grasp"], strict=True)]
        k, a, b = o["op"], o.get("A_gid"), o.get("B_gid")
        if (holder, grasp) != (("B", b) if k == "a_receive" else ("A", a) if k in ("turn", "b_receive") else ("A", grasp)):
            return f"operation {i} ({k}) does not begin with arm {holder} holding the cube in {grasp}"
        axis = "y" if k == "turn" else b[-1] if k == "b_receive" else pads
        roll, pads = roll + 90 * (axis != pads), axis
        if roll > 180:
            return f"operation {i} ({k}): arm B's last joint would be rolled by {roll} degrees"
        if k == "turn":
            if lies[o["move"][0]] != _V[o["side"]]:
                return f"operation {i}: face {o['move'][0]} does not lie on side {o['side']}"
            roll = 0
        elif k == "carry":
            old, new = ([_V[x[1:]] for x in g.split(":")[1:]] for g in (grasp, a))
            Q = o["plan"]["Qc"]
            if [turned(Q, v) for v in old] != new:
                return f"operation {i}: the carry does not bring the hand from {grasp} to {a}"
            lies, grasp = {f: turned(Q, v) for f, v in lies.items()}, a
        else:
            holder, grasp = ("B", b) if k == "b_receive" else ("A", a)
    return None


def in_order(rec: dict, plan_bytes: bytes) -> list[str]:
    """The pauses of a tour: numbered 1, 2, ..., later and later, and the steps of each plan begin where the ones before have left the cube."""
    pauses, steps, out = rec["pauses"], list(json.loads(plan_bytes).get("steps") or []), []
    if [e.get("n") for e in pauses] != list(range(1, 1 + len(pauses))):
        out.append(f"the pauses are numbered {[e.get('n') for e in pauses]}: an entry is missing or in the wrong place")
    at = [e["steps_before"] for e in pauses]
    if at != sorted(at):
        out.append(f"the pauses do not follow each other in time (steps_before {at})")
    first = real(json.loads(plan_bytes)["ops"])
    parts = [("the plan file", steps, first), *((f"pause {n}", e["plan"].get("steps") or [], real(e["plan"]["ops"])) for n, e in enumerate(pauses) if e.get("outcome") in WENT_ON)]
    for name, s, o in parts:
        why = operations_differ(s, o)
        if why:
            return [*out, f"NOT_CHECKABLE: the steps of {name} are not those of its operations, so the order cannot be looked at ({why})"]
        steps += s if s is not steps else []
    for who, why in (("", Where().follow(steps)[1]), (" (from the operations alone)", by_operations([x for _, _, o in parts for x in o]))):
        if why:
            out.append(f"the parts of the plan do not follow on each other{who}: {why}")
    return out


def gaps(ops: list) -> tuple[list, list]:
    """([[place, pair]], [[place, carry]]) that the angle table does not know, worked out with the judge's own names."""
    N = AC.fixed_numbers()
    H, given, pairs, carries = N["start_direction_of_the_hand"], None, [], []
    for i, o in enumerate(ops):
        if o["op"] == "b_receive":
            given = o["A_gid"].partition(":")[2]
        elif o["op"] == "a_receive":
            H, name = AC._whole(o["plan"]["chosen"]["R_grasp"]), f"{given} > {o['A_gid'].partition(':')[2]}"
            if name not in N["added_by_a_pair"]:
                pairs.append([i, name])
        elif o["op"] == "carry":
            G = AC._mm(AC._whole(o["plan"]["Qc"]), H)
            name, H = f"{AC._facing(H)} > {AC._facing(G)}", G
            if name not in N["added_by_a_carry"]:
                carries.append([i, name])
    return pairs, carries


def expected_of_record(rec: dict, plan_bytes: bytes) -> dict | None:
    """The angles only. It does not take the place of ``problems``: whether an entry is missing or the order is wrong is looked at there."""
    try:
        return AC.expected({"ops": real(whole_list(rec, plan_bytes)[0])})
    except (NotCheckable, KeyError, TypeError, ValueError, AttributeError, IndexError):
        return None


def _problems(rec: dict, plan_bytes: bytes) -> list[str]:
    ops, before = whole_list(rec, plan_bytes)
    want, out = AC.expected({"ops": real(ops)}), []
    if (rec.get("online_rules") or {}).get("aim") != AC.REGISTERED:
        out.append("the record does not name the registered angle table (online_rules, aim)")
    a = rec.get("aim")
    if not isinstance(a, dict) or set(a) != {"angles_deg", "not_aimed"} or not all(isinstance(v, dict) for v in a.values()):
        return [*out, "NOT_CHECKABLE: the record has no angles, or not in the agreed form (aim)"]
    have = a["angles_deg"]
    out += [f"receive {k}: the record says {have.get(k, 'no angle')}, the whole list of operations and the angle table give {want.get(k, 'no angle')}"
            for k in sorted(have.keys() | want.keys(), key=lambda x: (len(x), x)) if have.get(k, "no angle") != want.get(k, "no angle")]
    if set(a["not_aimed"]) != not_aimed(real(ops)):
        out.append(f"half turns named as not aimed: {sorted(a['not_aimed'])}, in the list: {sorted(not_aimed(real(ops)))}")
    out += flown(rec, ops)
    if before or len(real(ops)) != len(ops):
        out += in_order({**rec, "pauses": rec.get("pauses") or []}, plan_bytes)
    for n, i, known in before:                               # a receive is flown with the angle that was known THEN; the record's angles are worked out again at every pause
        then = AC.expected({"ops": real(known)})
        for k in range(1, 1 + sum(o["op"] in RECEIVES for o in known[:i])):
            if then.get(str(k)) != want.get(str(k)):
                out.append(f"receive {k} was flown before pause {n} with {then.get(str(k), 'no angle')}, the whole list needs {want.get(str(k), 'no angle')}")
    for n, i, known in before:
        e = rec["pauses"][n]
        if e.get("outcome") not in WENT_ON:
            continue
        t, after = e.get("angle_table") or {}, [*known[:i], *e["plan"]["ops"], *known[i + 1:]]
        said = [[x["op"], x["pair"]] for x in t.get("unknown_pairs", [])], [[x["op"], x["carry"]] for x in t.get("unknown_carries", [])]
        if "unknown_pairs" not in t or "unknown_carries" not in t or said != gaps(after) or (t.get("pairs"), t.get("carries")) != tuple(sum(o["op"] == k for o in after) for k in ("a_receive", "carry")):
            out.append(f"pause {n}: what the angle table does not know is not written down, or not rightly (angle_table)")
    return out


def problems(rec: dict, plan_bytes: bytes) -> list[str]:
    try:
        return _problems(rec, plan_bytes)
    except NotCheckable as e:
        return [f"NOT_CHECKABLE: {e}"]
    except (KeyError, TypeError, ValueError, AttributeError, IndexError) as e:
        return [f"NOT_CHECKABLE: plan or record is not in the agreed form ({type(e).__name__}: {e})"]
