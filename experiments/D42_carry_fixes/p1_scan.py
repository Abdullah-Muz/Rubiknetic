"""D42 P1 static scan (UNSCORED; JSON only, no model, no simulation): the P1 continuity check of compile.py
(continuity_violations, CONTINUITY_TOL) run over every existing compiled plan, and the a_receive wrap mismatches
(max |q_app - q_grasp| > pi on a +-2 pi joint, D40 wrap_scan) that the P1 unwinding removes.

Per plan (fail is None): n mismatched a_receives, the continuity violations (op, kind, joint, rad), and per carry the
run-time first command step max|wp1 - q_A| with q_A = A's run-time posture before the carry (compile.py's chain:
q_grasp unwound to q_app after an A receive, the last waypoint after a carry), as executed today, i.e. without P2's
shift (the step seq_tour.carry commands in CARRY_T / 36 s).
Plans read from the main working tree (read-only): batch*, pilot_d10, dev, d22_tour.json.
Output: p1_scan.json and a summary on stdout.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1]
sys.path.insert(0, str(WT / "experiments" / "D28_g4_planner"))
import compile as CP  # noqa: E402

MAIN = Path("/mnt/c/dev/Rubiknetic/experiments/D28_g4_planner/results/compiled")
FOLDERS = ["batch", "batch_greedy", "pilot_d10", "dev", "batch_dfs_nowrap_partial", "d22_tour.json"]


def plan_files(name):
    p = MAIN / name
    return [p] if p.is_file() else sorted(p.glob("*.json"))


def start_posture():
    """A's start posture (compile(): self.sol["A"]["q"], G2's arm-A posture): the first op's nomA in plans whose first
    op is not a carry (a carry op's nomA is its end posture). Every such plan must agree."""
    qs = set()
    for name in FOLDERS:
        for f in plan_files(name):
            ops = json.loads(f.read_text(encoding="utf-8")).get("ops") or []
            if ops and ops[0]["op"] != "carry" and ops[0].get("nomA", {}).get("kind") == "fk":
                qs.add(tuple(ops[0]["nomA"]["q"]))
    if len(qs) != 1:
        raise SystemExit(f"start posture not unique: {qs}")
    return list(qs.pop())


def scan_plan(p, q0):
    ops = p.get("ops") or []
    mism = []
    for i, o in enumerate(ops):
        c = (o.get("plan") or {}).get("chosen")
        if o["op"] == "a_receive" and c:
            d = np.abs(np.array(c["q_app"]) - np.array(c["q_grasp"]))
            if d.max() > np.pi:
                nxt = next((n["op"] for n in ops[i + 1:] if n["op"] in ("carry", "a_receive")), None)
                mism.append({"op": i, "joints": [int(j) + 1 for j in np.flatnonzero(d > np.pi)], "next_A_motion": nxt})
    viol = CP.continuity_violations(ops, q0)
    # run-time first carry step (today's executor: no shift), A's chain as continuity_violations models it
    steps, q = [], np.array(q0, float)
    for i, o in enumerate(ops):
        c = (o.get("plan") or {}).get("chosen")
        if o["op"] == "a_receive" and c:
            q = CP.unwind_to(c["q_grasp"], c["q_app"])
        elif o["op"] == "carry" and c:
            w = np.array(c["waypoints"])
            steps.append({"op": i, "wp0_minus_qA_max_rad": round(float(np.abs(w[0] - q).max()), 4),
                          "first_step_max_rad": round(float(np.abs(w[1] - q).max()), 4),
                          "planned_max_step_rad": round(float(np.abs(np.diff(w, axis=0)).max()), 4)})
            q = w[-1]
    return mism, viol, steps


def main():
    q0 = start_posture()
    out = {"tol_rad": CP.CONTINUITY_TOL, "qA0": q0, "folders": {}}
    for name in FOLDERS:
        files = plan_files(name)
        if not files:
            continue
        n_ok, rows, n_mism, n_viol, carry_steps = 0, {}, 0, 0, []
        for f in files:
            try:
                p = json.loads(f.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                continue
            if p.get("fail") is not None or not p.get("ops"):
                continue
            n_ok += 1
            mism, viol, steps = scan_plan(p, q0)
            n_mism += bool(mism)
            n_viol += bool(viol)
            carry_steps += [s for s in steps]
            if mism or viol:
                rows[f.name] = {"mismatched_a_receives": mism,
                                "violations": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()}
                                               for x in (viol or [])]}
        clean = [s for s in carry_steps if s["wp0_minus_qA_max_rad"] <= CP.CONTINUITY_TOL]
        out["folders"][name] = {
            "n_files": len(files), "n_compiled_ok": n_ok, "plans_with_mismatched_a_receive": n_mism,
            "plans_rejected_by_P1_check_as_compiled": n_viol, "n_carries": len(carry_steps),
            "n_carries_discontinuous": len(carry_steps) - len(clean),
            "continuous_carries_first_step_max_rad": max((s["first_step_max_rad"] for s in clean), default=None),
            "continuous_carries_planned_max_step_rad": max((s["planned_max_step_rad"] for s in clean), default=None),
            "plans": rows}
    (HERE / "p1_scan.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, v in out["folders"].items():
        print(k, {kk: vv for kk, vv in v.items() if kk != "plans"})
        for fn, r in v["plans"].items():
            print("   ", fn, "mismatch ops", [(m["op"], m["joints"], m["next_A_motion"]) for m in r["mismatched_a_receives"]],
                  "violations", [(x["op"], x["kind"], x["joint"], x["dev_rad"]) for x in r["violations"]])


if __name__ == "__main__":
    main()
