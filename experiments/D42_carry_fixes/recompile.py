"""D42 P1 recompile check (UNSCORED; static kinematics: model loads and IK / collision queries, no mj_step): one draw
compiled single-process with the P1 compiler exactly as compile_batch does (compile_batch._init / _one_inner, allowed
set k8 minus greedy ranks 5, 6, tag k8-x56, the D10 note), and compared with its committed D10 pilot plan.

The committed D10 plans predate the P-188 carry stand gate (no carry_stand_gate_mm key), so the comparison compile
runs with the gate off (Compiler(stand_gate_mm=None), "the pre-P-188 compiler", whose only output differences are the
keys carry_stand_gate_mm and each carry's stand_gate_mm, both None): those two keys are removed and the result is
re-serialised as compile_batch writes it (json.dumps(default=float)); the committed file re-serialises to its own bytes
(checked). Byte identity then says P1 changed nothing in that plan.

Checks: P1 continuity_violations of the new plan ([] expected), every carry's first command step from A's run-time
posture (< 0.2 rad expected), the a_receive wrap mismatches (none expected), and the first difference to the committed
plan. Usage (WSL): python recompile.py SEED [--gate]   (--gate: the scored compiler, gate on, no identity check)
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1]
sys.path.insert(0, str(WT / "experiments" / "D28_g4_planner"))
import compile as CP  # noqa: E402
import compile_batch as CB  # noqa: E402

OLD = Path("/mnt/c/dev/Rubiknetic/experiments/D28_g4_planner/results/compiled/pilot_d10")
NOTE = "compile_batch; static; G4 pre-freeze pilot P-183 D10 / P-184 (5); allowed = run + greedy ranks 1-4,7,8"


def first_diff(a, b, path="$"):
    if type(a) is not type(b):
        return f"{path}: type {type(a).__name__} != {type(b).__name__}"
    if isinstance(a, dict):
        if list(a) != list(b):
            return f"{path}: keys {list(a)[:12]} != {list(b)[:12]}"
        for k in a:
            d = first_diff(a[k], b[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: len {len(a)} != {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_diff(x, y, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if a == b else f"{path}: {a!r} != {b!r}"


def strip_gate(p):
    p = json.loads(json.dumps(p))
    p.pop("carry_stand_gate_mm", None)
    for o in p.get("ops") or []:
        if o["op"] == "carry":
            o["plan"].pop("stand_gate_mm", None)
    return p


def main():
    seed = int(sys.argv[1])
    gate = "--gate" in sys.argv
    out_dir = HERE / "recompiled" / ("gate10" if gate else "nogate")
    t = time.perf_counter()
    CB._init(8, (5, 6))
    CB.W["C"] = CP.Compiler() if gate else CP.Compiler(stand_gate_mm=None)
    rec = CB._one_inner((0, 6, seed, str(out_dir), "k8-x56", NOTE))
    new_b = (out_dir / f"seq_{seed}.json").read_bytes()
    new = json.loads(new_b)
    old_b = (OLD / f"seq_{seed}.json").read_bytes()
    old = json.loads(old_b)
    ops = new.get("ops") or []
    q0 = CB.W["C"].sol["A"]["q"]
    viol = CP.continuity_violations(ops, q0)
    steps, q = [], np.array(q0, float)
    mism = []
    for i, o in enumerate(ops):
        c = (o.get("plan") or {}).get("chosen")
        if o["op"] == "a_receive" and c:
            if np.abs(np.array(c["q_app"]) - np.array(c["q_grasp"])).max() > np.pi:
                mism.append(i)
            q = CP.unwind_to(c["q_grasp"], c["q_app"])
        elif o["op"] == "carry" and c:
            w = np.array(c["waypoints"])
            steps.append({"op": i, "first_step_rad": round(float(np.abs(w[1] - q).max()), 4),
                          "wp0_dev_rad": round(float(np.abs(w[0] - q).max()), 6)})
            q = w[-1]
    res = {"seed": seed, "gate_mm": CB.W["C"].stand_gate_mm, "fail": new.get("fail"), "n_ops": len(ops),
           "ops": [o["op"] for o in ops], "continuity_violations": viol, "a_receive_mismatches": mism,
           "carry_first_steps": steps, "compile_s": round(time.perf_counter() - t, 1),
           "new_sha256": __import__("hashlib").sha256(new_b).hexdigest(),
           "old_sha256": __import__("hashlib").sha256(old_b).hexdigest(),
           "old_reserialises_to_its_bytes": json.dumps(old, default=float).encode() == old_b,
           "old_ops": [o["op"] for o in old.get("ops") or []]}
    if not gate:
        s = strip_gate(new)
        res["byte_identical_without_gate_keys"] = json.dumps(s, default=float).encode() == old_b
        res["first_diff"] = first_diff(s, old)
        diffs = []
        for i, (a, b) in enumerate(zip(s.get("ops") or [], old.get("ops") or [])):
            if a != b:
                ca, cb = (a["plan"].get("chosen") or {}), (b["plan"].get("chosen") or {})
                d = {"op": i, "kind": a["op"], "first_diff": first_diff(a, b, f"ops[{i}]")}
                for key in ("q_grasp", "q_end"):
                    if key in ca and key in cb:
                        d[f"{key}_minus_old_rad"] = np.round(np.array(ca[key]) - np.array(cb[key]), 4).tolist()
                if "waypoints" in ca and "waypoints" in cb and len(ca["waypoints"]) == len(cb["waypoints"]):
                    dw = np.array(ca["waypoints"]) - np.array(cb["waypoints"])
                    d["waypoints_minus_old_rad"] = {"min": np.round(dw.min(axis=0), 4).tolist(),
                                                    "max": np.round(dw.max(axis=0), 4).tolist()}
                diffs.append(d)
        res["op_diffs"] = diffs
    (HERE / f"recompile_{seed}{'_gate' if gate else ''}.json").write_text(json.dumps(res, indent=1, default=float),
                                                                         encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "op_diffs"}, default=float)[:3000])
    for d in res.get("op_diffs", []):
        print(json.dumps(d, default=float)[:600])


if __name__ == "__main__":
    main()
