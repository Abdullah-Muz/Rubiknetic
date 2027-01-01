"""D63, M2: the judge's own look at the aiming angles of a tour that paused (PROPOSAL; UNSCORED; 2027-01-01). No MuJoCo; nothing of the robot's program is imported.

G4's judge works the angles out from the plan FILE (E9 ``verdict.py``, ``aim_check.expected_of_file``). In a tour that paused this file holds only the first part, so G4's judge would fail a good tour, and D59's
judges do not look at the angles at all. Here the whole list of operations is put together again from the plan file and the record's ``pauses[].plan``, and G4's second program ``aim_check.expected`` is asked
about exactly that list. A tour without a pause is the special case without entries: then it is today's check.

  problems(record, plan_bytes) -> []           nothing wrong; otherwise one sentence for each thing that is. NOT_CHECKABLE is a failure, never a pass
  expected_of_record(record, plan_bytes)       the angles, or None: the same form as ``aim_check.expected_of_file``, for a judge that wants to hand them to G4's ``criteria`` as ``aim_angles``

What it cannot see: whether the hand really took the angle that stands in the record. G4's check does not see that either. A record of the proof tour is NOT_CHECKABLE here: it leaves the plans out on purpose
and is compared with the stored tour instead.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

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


def not_aimed(ops: list) -> set:
    """Names of the half turns without a receive of arm A directly before them (names as in the record: t, number of the receive, + for each further turn in the same grasp)."""
    out, k, more = set(), 0, 0
    for i, o in enumerate(ops):
        if o["op"] in RECEIVES:
            k, more = k + 1, 0
        elif o["op"] == "turn":
            if o["move"].endswith("2") and not (i and ops[i - 1]["op"] == "a_receive"):
                out.add(f"t{k}" + "+" * more)
            more += 1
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
    if not isinstance(a, dict) or not isinstance(a.get("angles_deg"), dict) or not isinstance(a.get("not_aimed"), dict):
        return [*out, "NOT_CHECKABLE: the record has no angles (aim)"]
    have = a["angles_deg"]
    out += [f"receive {k}: the record says {have.get(k, 'no angle')}, the whole list of operations and the angle table give {want.get(k, 'no angle')}"
            for k in sorted(have.keys() | want.keys(), key=lambda x: (len(x), x)) if have.get(k) != want.get(k)]
    if set(a["not_aimed"]) != not_aimed(real(ops)):
        out.append(f"half turns named as not aimed: {sorted(a['not_aimed'])}, in the list: {sorted(not_aimed(real(ops)))}")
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
        if "unknown_pairs" not in t or "unknown_carries" not in t or said != gaps(after):
            out.append(f"pause {n}: what the angle table does not know is not written down, or not rightly (angle_table)")
    return out


def problems(rec: dict, plan_bytes: bytes) -> list[str]:
    try:
        return _problems(rec, plan_bytes)
    except NotCheckable as e:
        return [f"NOT_CHECKABLE: {e}"]
    except (KeyError, TypeError, ValueError, AttributeError, IndexError) as e:
        return [f"NOT_CHECKABLE: plan or record is not in the agreed form ({type(e).__name__}: {e})"]
