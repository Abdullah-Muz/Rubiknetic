"""D61, finding R1: which arm moves of a compiled long plan did PR3 never make, and which in one tour only? (DEVELOPMENT; UNSCORED; 2026-12-24)

  python -B arm_moves.py --plans DIR --records DIR [--tol 0.2] [LONG_PLAN.json ...]        prints JSON

DIR of ``--plans``: PR3's compiled plans (``seq_*.json``); of ``--records``: PR3's records (``s*.json``). Both are only read. LONG_PLAN: compiled plans in the same
format (``compile.py`` / ``g6_compile.py --keep``). Without a long plan each PR3 tour is compared with the other nine: a test of the method.
No simulation, no MuJoCo; numpy only.

What counts as **the same move** of arm A (carry, or receiving the cube from arm B):
  1. the same step of the plan (which grasp it starts from and which it ends in; the transfer to B is a step of its own), and
  2. the same way in the joints: the planned joint angles from the posture before to the posture after, laid over each other by the share of the way covered, never
     differ by more than ``tol`` in any joint. 0.2 rad is the compiler's own limit for "the arm is where the plan says".
Angles are compared as they are: a whole turn of joint 1, 3, 5 or 7 more or less is another posture (the joint ends at two pi and the cables turn with it).
``definition: ends`` compares only the postures before and after; ``whole_turns: ignored`` lets joints 1, 3, 5 and 7 differ by whole turns. Both are weaker and are
reported beside the main count. The compiler's plan is compared, not the measured path: the arm's small corrections (millimetres) are in neither.

While arm B turns or receives, arm A stands still: that step together with A's posture is a **stand**, compared in the same way.

Arm B: PR3's records hold no joint angles of arm B, the plans hold them only for turns on the sides +y and -y. What can be compared is the step, how far B's last
joint has been rolled since the last turn (B rolls by +90 degrees each time its pads change between y and z, and only a turn brings it back), and for +-y turns
the planned way. **All other moves of arm B whose step PR3 knows are ``cannot_be_compared``**, neither made before nor new. The rolls are worked out from the plan and compared with those the records hold.

A tour counts only if its record shows that this very plan was carried out to the end with hold c1, without retry, stop or shift by a whole turn.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

TOL = 0.2
TOLS = (0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0)
TURNING = (0, 2, 4, 6)                       # joints 1, 3, 5, 7 reach over more than a whole turn
POINTS = 101
FAR = float("inf")


# ---- the way of a move ---------------------------------------------------------------------------------------------------------------------
def way(points) -> np.ndarray:
    """``POINTS`` postures at equal shares of the way (measured by the joint that moves most), first and last exactly as given."""
    q = np.array(points, float)
    s = np.concatenate([[0.0], np.cumsum(np.abs(np.diff(q, axis=0)).max(axis=1))]) if len(q) > 1 else np.zeros(1)
    if s[-1] == 0:
        return np.repeat(q[:1], POINTS, axis=0)
    at = np.linspace(0, s[-1], POINTS)
    return np.column_stack([np.interp(at, s, q[:, j]) for j in range(q.shape[1])])


def apart(a: np.ndarray, b: np.ndarray, ends: bool = False, whole_turns: bool = False) -> float:
    """Largest difference of any joint anywhere on the two ways (``ends``: only at both ends), in rad."""
    if whole_turns:                          # one shift for the whole way: the arm cannot jump by a turn in between
        b = b.copy()
        for j in TURNING:
            b[:, j] += 2 * np.pi * np.round((a[0, j] - b[0, j]) / (2 * np.pi))
    d = np.abs(a - b)
    return float(d[[0, -1]].max() if ends else d.max())


def near(q, ref) -> np.ndarray:
    """``q`` with whole turns of joints 1, 3, 5, 7 added so that it lies nearest to ``ref`` (as the compiler and the arm do at the grasp)."""
    q, ref = np.array(q, float), np.array(ref, float)
    for j in TURNING:
        q[j] += 2 * np.pi * np.round((ref[j] - q[j]) / (2 * np.pi))
    return q


# ---- a compiled plan as a list of moves --------------------------------------------------------------------------------------------------------
def short(edge) -> str:
    return " ".join(str(x).replace("COAX-", "") for x in edge)


def rolls_of_b(steps: list) -> list:
    """For each receive and turn of arm B: (step, roll made before it, roll since the last turn), in degrees. Needs no compiled plan."""
    out, pads, rolled = [], "y", 0
    for i, s in enumerate(steps):
        if s["kind"] == "reorient" or (s["kind"] == "handoff" and s["edge"][1] != "A"):
            continue
        axis = "y" if s["kind"] == "turn" else s["edge"][4][-1]
        roll = 90 * (axis != pads)
        out.append((i, roll, rolled + roll))
        pads, rolled = axis, 0 if s["kind"] == "turn" else rolled + roll
    return out


def moves(plan: dict) -> tuple[list, list, list]:
    """(moves of arm A, stands of arm A, moves of arm B, each a dict with step, name, way) of a compiled plan. ValueError if it cannot be followed."""
    steps, ops = plan.get("steps") or [], plan.get("ops") or []
    if plan.get("fail") is not None or not ops or len(steps) != len(ops):
        raise ValueError("the plan is not completely compiled")
    want = [{"turn": "turn", "reorient": "carry"}.get(s["kind"]) or ("b_receive" if s["edge"][1] == "A" else "a_receive") for s in steps]
    if [o["op"] for o in ops] != want:
        raise ValueError("steps and operations differ")
    for i, (s, o) in enumerate(zip(steps, ops)):                     # the operation must be made for this very step: same turn, same grasps
        e = s["edge"]
        said, meant = {"turn": ((s.get("move"), s.get("face_dir"), e[1]), (o.get("move"), o.get("side"), o.get("A_gid"))), "carry": ((e[-1],), (o.get("A_gid"),)),
                       "b_receive": ((e[2], e[-1]), (o.get("A_gid"), o.get("B_gid"))), "a_receive": ((e[2], e[-1]), (o.get("B_gid"), o.get("A_gid")))}[o["op"]]
        if None in said or said != meant:
            raise ValueError(f"step {i} and its operation name different things: {said} and {meant}")
    a, stands, b = [], [], []
    here = None                              # arm A's posture
    rolled = {i: (roll, total) for i, roll, total in rolls_of_b(steps)}
    for i, (s, o) in enumerate(zip(steps, ops)):
        p, name = o["plan"], short(s["edge"])
        if o["op"] == "a_receive":
            c = p["chosen"]
            pts = [p["qA_start"], p["qA_retreat"], *c["waypoints"], c["q_app"], near(c["q_grasp"], c["q_app"])]
        elif o["op"] == "carry":
            pts = p["chosen"]["waypoints"]
        else:
            if here is None:
                here = np.array(o["nomA"]["q"], float)
            stands.append({"step": i, "name": name, "way": way([here])})
            on_y = o.get("side") in ("+y", "-y")
            b.append({"step": i, "name": f"{name}, rolled {rolled[i][1]}", "roll": rolled[i][0], "way": way(p["chosen"]["waypoints"]) if on_y else None})
            continue
        if here is not None and np.abs(np.array(pts[0], float) - here).max() > TOL:
            raise ValueError(f"step {i} does not begin where arm A is")
        a.append({"step": i, "name": name, "way": way(pts)})
        here = np.array(pts[-1], float)
    return a, stands, b


# ---- PR3's records ---------------------------------------------------------------------------------------------------------------------------------
def record_problems(rec: dict, raw_plan: bytes, plan: dict) -> list[str]:
    """Why this tour does not show that the plan's moves can be made; [] if it does."""
    n = len(plan["ops"])
    logs = [*rec["handoff_logs"].values(), *rec["carry_logs"].values()]
    guards = [x["start_guard"] for x in logs if "start_guard" in x]
    seen = [v["pads"]["rolled_deg"] for k, v in rec["phases"].items() if isinstance(v.get("pads"), dict) and k.split("_")[0] in ("P1", "TP")]
    seen_y = [x["pads"]["rolled_deg"] for x in rec["turn_logs"].values() if isinstance(x.get("pads"), dict)]
    rolls = moves(plan)[2]
    # turns on +-y note the roll in the turn's own log, the others in the phase
    kinds = [o.get("side") in ("+y", "-y") for o in plan["ops"] if o["op"] in ("turn", "b_receive")]
    want, want_y = [m["roll"] for m, y in zip(rolls, kinds) if not y], [m["roll"] for m, y in zip(rolls, kinds) if y]
    tests = {"another plan file": rec["plan_sha256"] == hashlib.sha256(raw_plan).hexdigest(),
             "hold": rec["hold"] == "c1",
             "not completed": rec["ops_completed"] == n == len(rec["ops"]) and rec["safe_stop"] is None and rec["state_matches_expected"] is True,
             "retry or fault": rec["retries"] == 0 and rec["fault"] is None,
             "arm A was shifted by a whole turn or began elsewhere": len(guards) == sum(o["op"] in ("a_receive", "carry") for o in plan["ops"])
             and all(g["ok"] and not g["shifted"] and not np.any(g["shift_rad"]) and g["start_dev_rad"] <= TOL for g in guards),
             "arm B rolled otherwise than worked out": seen == want and seen_y == want_y}
    return [k for k, ok in tests.items() if not ok]


def load(plans: Path, records: Path) -> tuple[dict, dict]:
    """({tour: (moves, stands, moves of B)}, {tour: problems}). Tours with a problem are left out of the first."""
    good, bad = {}, {}
    for f in sorted(Path(records).glob("s*.json")):
        rec = json.loads(f.read_bytes())
        raw = (Path(plans) / f"seq_{rec['draw_seed']}.json").read_bytes()
        plan = json.loads(raw)
        why = record_problems(rec, raw, plan)
        if why:
            bad[rec["trial_id"]] = why
        else:
            good[rec["trial_id"]] = moves(plan)
    return good, bad


# ---- the comparison ----------------------------------------------------------------------------------------------------------------------------------
def compare(new: list, known: dict, ends: bool = False, whole_turns: bool = False) -> list:
    """For each move of ``new``: its distance to every move of the same name in ``known`` ({tour: moves}), nearest first."""
    out = []
    for m in new:
        d = []
        for tour, old in known.items():
            for o in old:
                if o["name"] == m["name"]:
                    d.append((None if m["way"] is None or o["way"] is None else apart(m["way"], o["way"], ends, whole_turns), tour, o["step"]))
        out.append({"step": m["step"], "name": m["name"], "found": sorted(d, key=lambda x: (x[0] is None, x[0] or 0.0, *x[1:]))})
    return out


def tours_with(row: dict, tol: float) -> int | None:
    """In how many TOURS this move was made. None: the step is known, but there are no joint angles to compare."""
    n = len({t for d, t, _ in row["found"] if d is not None and d <= tol})
    return None if n == 0 and any(d is None for d, *_ in row["found"]) else n


def table(rows: list, tol: float) -> dict:
    """moves = made_before + never + cannot_be_compared; ``once``: made before, but in one tour only."""
    n = [tours_with(r, tol) for r in rows]
    return {"moves": len(n), "made_before": sum(bool(k) for k in n), "never": n.count(0), "cannot_be_compared": n.count(None), "once": n.count(1)}


def largest_counted(rows: list, tol: float) -> float | None:
    """The largest distance (rad) at which a move still counted as made before: its nearest match."""
    d = [r["found"][0][0] for r in rows if tours_with(r, tol)]
    return round(max(d), 3) if d else None


def listing(new: list, rows: list, tol: float) -> list:
    """The moves that PR3 never made or made in one tour only (``made_in_pr3``: number of tours). ``same_as_step``: an earlier step of this plan with the same move, else None."""
    out = []
    for i, (m, r) in enumerate(zip(new, rows)):
        k = tours_with(r, tol)
        if k is not None and k < 2:
            twin = next((x["step"] for x in new[:i] if x["name"] == m["name"] and (m["way"] is None or apart(m["way"], x["way"]) <= tol)), None)
            d, tour, step = r["found"][0] if r["found"] else (None, None, None)
            out.append({"step": r["step"], "move": r["name"], "made_in_pr3": k, "nearest_rad": None if d is None else round(d, 3), "nearest": tour and f"{tour} step {step}",
                        "same_name_in_pr3": len(r["found"]), "same_as_step": twin})
    return out


def report(plan_moves, known: dict, tol: float = TOL) -> dict:
    out = {}
    for k, who in enumerate(("arm_A_moves", "arm_A_stands", "arm_B_moves")):
        new, old = plan_moves[k], {t: v[k] for t, v in known.items()}
        rows = compare(new, old)
        found = listing(new, rows, tol)
        out[who] = {**table(rows, tol), "different_never": sum(x["made_in_pr3"] == 0 and x["same_as_step"] is None for x in found), "largest_counted_as_the_same_rad": largest_counted(rows, tol), "list": found,
                    "by_limit_rad": {str(t): table(rows, t) for t in TOLS}}
        if k == 0:
            out[who]["ends_only"] = table(compare(new, old, ends=True), tol)
            out[who]["whole_turns_ignored"] = table(compare(new, old, whole_turns=True), tol)
    return out


def among_themselves(known: dict) -> dict:
    """Each tour against the other ones: what the tool says about ten new plans of six turns. Sums over the tours."""
    out = {}
    for k, who in enumerate(("arm_A_moves", "arm_A_stands", "arm_B_moves")):
        for label, kw in {"way": {}, "ends": {"ends": True}, "way, whole turns ignored": {"whole_turns": True}}.items():
            if k and label != "way":
                continue
            rows = [compare(v[k], {t: w[k] for t, w in known.items() if t != tour}, **kw) for tour, v in known.items()]
            out[f"{who}, {label}"] = {str(t): {x: sum(table(r, t)[x] for r in rows) for x in ("moves", "made_before", "never", "cannot_be_compared", "once")} for t in TOLS}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plans", type=Path, required=True)
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--tol", type=float, default=TOL)
    ap.add_argument("long", nargs="*", type=Path)
    a = ap.parse_args()
    known, bad = load(a.plans, a.records)
    if not known:
        print("no usable tour", file=sys.stderr)
        return 2
    out = {"limit_rad": a.tol, "tours_used": sorted(known), "tours_left_out": bad}
    if a.long:
        out["plans"] = {}
        for f in a.long:
            p = json.loads(f.read_bytes())
            try:
                out["plans"][f.name] = report(moves(p), known, a.tol)
            except (ValueError, KeyError, TypeError, IndexError) as e:
                out["plans"][f.name] = {"refused": f"{type(e).__name__}: {e}"}
    else:
        out["each_tour_against_the_others"] = among_themselves(known)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
