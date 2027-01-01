"""Static gate on the round-2 pilot's compiled plans (runbook N8; P-193 (b), (c); P-188 G-1 c; UNSCORED; JSON only).

Reads the compiled plan files only: no model, no MuJoCo, no import of the compiler or the controller (the checks below
are written from the definitions in D40 `wrap_scan` / D42 `p1_scan.py` and compile.py's documented P1 chain, so that
the gate does not run the code it checks). Per seed (draw = seed + 500000, plan <plans>/seq_<draw>.json):

  G1 plan exists, `fail` is None, ops non-empty; meta.seed == draw; meta.moves == run.scramble_string(draw)
  G2 meta.allowed == --allowed-tag and top-level carry_stand_gate_mm == --gate-mm (the G-1 c gate was on)
  G3 no planned step uses an excluded edge (greedy ranks 5, 6, 8 of coverage_coax_L6.json; --exclude-ranks)
  G4 no A receive whose chosen q_app and q_grasp differ by more than pi on any joint (the D40 2*pi wrap mismatch)
  G5 continuity of A's run-time chain within --tol rad on every joint (P-195: 0.2): start qA0; an A receive's
     qA_start and a carry's first waypoint must equal A's posture; an A receive's last transit waypoint must equal its
     q_app; after an A receive A is at q_grasp unwound to q_app (whole turns on J1/J3/J5/J7), after a carry at its last
     waypoint
  G6 recorded clearances meet the compiler's acceptance rules (scored-list §3.3 (2); readiness gap G2 option C):
     every carry's chosen clear_m >= 10 mm (D26 tour_plan.CARRY_MIN_CLEAR), every A receive's and turn's chosen
     transit score_m >= 15 mm (D26 transit.MIN_CLEAR; score_m, not clear_m, is the transit criterion), every B
     receive's line check ok (constants copied, not imported)
Also reported (not gates): handoffs, A->B handoffs (b_receive), E_z A->B handoffs (b_receive whose A grasp is n+z, i.e.
A approaching from above; checked against D40's recorded A approach axis on all 34 D10 A->B rows), carries, turns,
the D28 wall model (375 s per handoff or reorient + 470 s per turn; select_dev.py).

qA0 (A's start posture) is the first op's nomA joint vector in plans whose first op is not a carry (D42 p1_scan.py's
rule); it must be unique over the checked plans and the committed D10 plans.

Usage (WSL, repo root):
  python -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds <APPROVED LIST> \
      --plans experiments/D28_g4_planner/results/compiled/pilot_r2 --out experiments/E9_scored_g4/pilot_r2/plan_check.json
Exit 0 all gates pass, 1 a gate fails, 2 usage problem.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import run as R  # noqa: E402
from make_trials import parse_replace, parse_seeds  # noqa: E402

COVERAGE = REPO / "experiments" / "D28_g4_planner" / "results" / "coverage_coax_L6.json"
D10_PLANS = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "pilot_d10"
WRAP_JOINTS = (0, 2, 4, 6)
WALL_HANDOFF_S, WALL_TURN_S = 375, 470
CARRY_MIN_CLEAR_M, TRANSIT_MIN_CLEAR_M = 0.010, 0.015   # G6: copies of tour_plan.CARRY_MIN_CLEAR, transit.MIN_CLEAR


def clearance_problems(ops) -> list:
    """G6: ops whose recorded chosen values fail the compiler's acceptance rules (op index, kind, value)."""
    bad = []
    for i, o in enumerate(ops):
        pl = o.get("plan") or {}
        c = pl.get("chosen")
        if o["op"] == "carry":
            v = (c or {}).get("clear_m")
            if not isinstance(v, (int, float)) or v < CARRY_MIN_CLEAR_M:
                bad.append({"op": i, "kind": "carry", "clear_m": v})
        elif o["op"] in ("a_receive", "turn") and isinstance(c, dict) and "score_m" in c:
            if not isinstance(c["score_m"], (int, float)) or c["score_m"] < TRANSIT_MIN_CLEAR_M:
                bad.append({"op": i, "kind": o["op"], "score_m": c["score_m"]})
        elif o["op"] == "a_receive":
            bad.append({"op": i, "kind": "a_receive", "score_m": None})
        elif o["op"] == "b_receive" and pl.get("ok") is not True:
            bad.append({"op": i, "kind": "b_receive", "ok": pl.get("ok")})
    return bad


def _edge_key(e) -> tuple:
    return tuple(str(x) for x in e)


def excluded_edges(ranks) -> dict:
    cov = json.loads(COVERAGE.read_text(encoding="utf-8"))
    return {_edge_key(e): r for r, (e, _) in enumerate(cov["greedy_order"], 1) if r in set(ranks)}


def unwind_to(q, ref):
    q = list(map(float, q))
    for j in WRAP_JOINTS:
        n = round((ref[j] - q[j]) / (2 * math.pi))
        if n != 0:
            q[j] = q[j] + 2 * math.pi * n
    return q


def maxdev(a, b):
    d = [abs(float(x) - float(y)) for x, y in zip(a, b)]
    j = max(range(len(d)), key=d.__getitem__)
    return d[j], j + 1


def start_postures(files) -> set:
    qs = set()
    for f in files:
        try:
            ops = json.loads(f.read_text(encoding="utf-8")).get("ops") or []
        except (OSError, ValueError):
            continue
        if ops and ops[0]["op"] != "carry" and (ops[0].get("nomA") or {}).get("kind") == "fk":
            qs.add(tuple(ops[0]["nomA"]["q"]))
    return qs


def check_plan(p: dict, draw: int, qA0, a, excl: dict) -> dict:
    fails, ops = [], p.get("ops") or []
    meta = p.get("meta") or {}
    if p.get("fail") is not None or not ops:
        return {"gates_failed": [f"G1 plan failed or empty: {p.get('fail')}"]}
    if meta.get("seed") != draw:
        fails.append(f"G1 meta.seed {meta.get('seed')} != {draw}")
    seq = R.scramble_string(draw)
    if meta.get("moves") != seq:
        fails.append(f"G1 meta.moves {meta.get('moves')!r} != {seq!r}")
    if a.allowed_tag is not None and meta.get("allowed") != a.allowed_tag:
        fails.append(f"G2 meta.allowed {meta.get('allowed')!r} != {a.allowed_tag!r}")
    if a.gate_mm is not None and p.get("carry_stand_gate_mm") != a.gate_mm:
        fails.append(f"G2 carry_stand_gate_mm {p.get('carry_stand_gate_mm')!r} != {a.gate_mm}")
    used_excl = [(i, excl[_edge_key(s["edge"])]) for i, s in enumerate(p.get("steps") or [])
                 if s.get("edge") is not None and _edge_key(s["edge"]) in excl]
    if used_excl:
        fails.append(f"G3 excluded edges used (step, rank): {used_excl}")
    mism, viol, q = [], [], list(map(float, qA0))
    for i, o in enumerate(ops):
        pl = o.get("plan") or {}
        c = pl.get("chosen")
        if o["op"] == "a_receive" and c:
            d = [abs(float(x) - float(y)) for x, y in zip(c["q_app"], c["q_grasp"])]
            if max(d) > math.pi:
                mism.append({"op": i, "joints": [j + 1 for j, v in enumerate(d) if v > math.pi]})
            for what, x, y in (("qA_start vs A posture", pl["qA_start"], q),
                               ("transit end vs q_app", c["waypoints"][-1], c["q_app"])):
                dv, j = maxdev(x, y)
                if dv > a.tol:
                    viol.append({"op": i, "kind": "a_receive", "check": what, "joint": j, "dev_rad": round(dv, 4)})
            q = unwind_to(c["q_grasp"], c["q_app"])
        elif o["op"] == "carry" and c:
            dv, j = maxdev(c["waypoints"][0], q)
            if dv > a.tol:
                viol.append({"op": i, "kind": "carry", "check": "waypoint 0 vs A posture", "joint": j,
                             "dev_rad": round(dv, 4)})
            q = list(map(float, c["waypoints"][-1]))
    if mism:
        fails.append(f"G4 wrap mismatch at A receives: {mism}")
    if viol:
        fails.append(f"G5 continuity violations: {viol}")
    clr = clearance_problems(ops)
    if clr:
        fails.append(f"G6 recorded clearances below the compiler's rules: {clr}")
    ho = [o for o in ops if o["op"] in ("b_receive", "a_receive")]
    ab = [o for o in ops if o["op"] == "b_receive"]
    ez = [i for i, o in enumerate(ops) if o["op"] == "b_receive" and ":n+z:" in o.get("A_gid", "")]
    n_turn = sum(o["op"] == "turn" for o in ops)
    n_carry = sum(o["op"] == "carry" for o in ops)
    return {"gates_failed": fails, "moves": meta.get("moves"), "allowed": meta.get("allowed"),
            "carry_stand_gate_mm": p.get("carry_stand_gate_mm"), "n_ops": len(ops), "handoffs": len(ho),
            "a_to_b": len(ab), "e_z_a_to_b": len(ez), "e_z_ops": ez, "carries": n_carry, "turns": n_turn,
            "wall_model_h": round((WALL_HANDOFF_S * (len(ho) + n_carry) + WALL_TURN_S * n_turn) / 3600, 2)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--plans", required=True, type=Path)
    ap.add_argument("--allowed-tag", default="k8-x568-sg10", help="expected meta.allowed; 'none' skips G2's tag check")
    ap.add_argument("--gate-mm", default="10.0", help="expected carry_stand_gate_mm; 'none' skips it")
    ap.add_argument("--exclude-ranks", default="5,6,8")
    ap.add_argument("--tol", type=float, default=0.2)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--replace", default=None, help="as make_trials.py: SEED=R:REASON, the plan of draw r is checked")
    a = ap.parse_args(argv)
    a.allowed_tag = None if a.allowed_tag.lower() == "none" else a.allowed_tag
    a.gate_mm = None if str(a.gate_mm).lower() == "none" else float(a.gate_mm)
    seeds = parse_seeds(a.seeds)
    plans = a.plans if a.plans.is_absolute() else Path.cwd() / a.plans
    excl = excluded_edges([int(x) for x in a.exclude_ranks.split(",") if x.strip()])
    rep = {s: r for s, (r, _) in parse_replace(a.replace).items()}
    draw = {s: s + R.DRAW_OFFSET + R.DRAW_STEP * rep.get(s, 0) for s in seeds}
    files = {s: plans / f"seq_{draw[s]}.json" for s in seeds}
    qs = start_postures([f for f in files.values() if f.exists()] + sorted(D10_PLANS.glob("seq_*.json")))
    if len(qs) != 1:
        print(f"usage problem: A start posture not unique over the plans: {qs}", file=sys.stderr)
        return 2
    qA0 = list(qs.pop())
    rows = {}
    for s, f in files.items():
        if not f.exists():
            rows[s] = {"gates_failed": [f"G1 plan missing: {f}"]}
            continue
        rows[s] = check_plan(json.loads(f.read_text(encoding="utf-8")), draw[s], qA0, a, excl)
    n_fail = sum(bool(r["gates_failed"]) for r in rows.values())
    tot = {k: sum(r.get(k, 0) for r in rows.values()) for k in ("handoffs", "a_to_b", "e_z_a_to_b", "carries", "turns")}
    tot["wall_model_h"] = round(sum(r.get("wall_model_h", 0) for r in rows.values()), 2)
    res = {"note": "round-2 pilot plan gate (runbook N8); static; UNSCORED", "plans": str(plans),
           "allowed_tag": a.allowed_tag, "gate_mm": a.gate_mm, "excluded_ranks": sorted(excl.values()), "tol_rad": a.tol,
           "qA0": qA0, "n_plans": len(rows), "n_failing": n_fail, "totals": tot, "per_seed": rows}
    for s, r in rows.items():
        print(s, "PASS" if not r["gates_failed"] else "FAIL", {k: r.get(k) for k in
              ("moves", "handoffs", "a_to_b", "e_z_a_to_b", "carries", "turns", "wall_model_h")})
        for g in r["gates_failed"]:
            print("    ", g)
    print("totals", tot, "| failing plans", n_fail, "of", len(rows))
    if a.out:
        out = a.out if a.out.is_absolute() else Path.cwd() / a.out
        if out.resolve().is_relative_to((HERE.parent / "pilot_d10").resolve()):
            print("refusing to write inside pilot_d10/", file=sys.stderr)
            return 2
        out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
