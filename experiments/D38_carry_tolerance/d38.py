"""D38: carry end-grasp tolerance check (UNSCORED; static kinematics only).

D37 found that D33's rank-3 downstream failure ("carry does not end at the plan's grasp") comes from
experiments/D28_g4_planner/compile.py Compiler.carry: the start check uses np.allclose(atol=1e-3), but the end-grasp
match uses np.allclose(atol=1e-6). The IK (D18 layout.ik) stops at a rotation error of 1e-6 rad, so the result
depends on the IK residual.

This script does not edit compile.py. It builds, in this process only, a copy of Compiler.carry taken from
compile.py's own source (inspect.getsource). Exactly the two `atol=1e-6` literals are replaced by `atol=self.end_atol`;
the copy runs in a copy of compile.py's module namespace. Nothing else changes. Single carry calls only: no mj_step,
no seq_tour, no compile_batch, no full plan compiles.

Phases (one process each; resumable; outputs only under experiments/D38_carry_tolerance/results/):
  down     D33 downstream: every D33 rank-3 and rank-4 landing posture (precheck.json carries.*.results[].q_end), each
           carry that leaves n-y:y+z in D33's edge set, at atol 1e-6 / 1e-5 / 1e-4 / 1e-3. Also D28's
           unmodified Compiler.carry, to check the copy at 1e-6 is exact.
  admit    the largest and smallest rotation angle that np.allclose(R_t, E R_t, atol) admits, over rotation axes, at
           every A grasp rotation.
  regress  every carry op of the committed compiled plans (D35 stand_clear.plan_files: D28 results/compiled/{batch,
           batch_greedy, batch_dfs_nowrap_partial, dev, pilot_d10}/*.json + d22_tour.json, walked from G2 as D33
           precheck.walk_plan). For each distinct exact input it recomputes the carry at atol 1e-6 and at 1e-4.
           The two full results are compared, and the 1e-6 result is compared with the recorded op.
           Results are cached in results/regress_cache.jsonl; the phase stops after --budget-s and resumes from the cache.
  report   writes results/regression.json from the cache and prints the summary.

Usage (WSL, repo root): OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python experiments/D38_carry_tolerance/d38.py --phase down
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import sys
import textwrap
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
D33 = REPO / "experiments" / "D33_edge_precheck"
RES = HERE / "results"
sys.path.insert(0, str(D33))
import precheck as PC  # noqa: E402  (D33, read-only import; brings D28 compile as PC.CP)

CP = PC.CP
TT, LY, TP = CP.TT, CP.LY, CP.TP
ATOLS = [1e-6, 1e-5, 1e-4, 1e-3]
A_GIDS = ["COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z", "COAX-p97:n-y:y+z", "COAX-p97:n+z:y-y"]

# ------------------------------------------------------------------------------ the patched carry -------------------
ORIG_SRC = textwrap.dedent(inspect.getsource(CP.Compiler.carry))
assert ORIG_SRC.count("atol=1e-6") == 2 and ORIG_SRC.count("atol=1e-3") == 2, "compile.carry changed; re-check D38"
PATCHED_SRC = ORIG_SRC.replace("atol=1e-6", "atol=self.end_atol")
_ns = dict(vars(CP))                                # compile.py's globals (np, Rotation, TT, RC, TP, LY, _roll, ...)
exec(compile(PATCHED_SRC, "<D38 patched compile.Compiler.carry>", "exec"), _ns)


class TolCompiler(CP.Compiler):
    """compile.Compiler with the carry end-grasp match at a configurable atol (start check unchanged at 1e-3)."""
    end_atol = 1e-6
    carry = _ns["carry"]


def orig_carry(cm, *a):
    return CP.Compiler.carry(cm, *a)                # the unmodified method, on the same instance


def carry_at(cm, atol, *a):
    cm.end_atol = atol
    return cm.carry(*a)


def canon(r):
    """Exact canonical form of a carry result (float repr round-trips exactly)."""
    return json.dumps(PC.jsonable(r), sort_keys=True)


def max_dq(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape != b.shape:
        return None
    return float(np.max(np.abs(a - b)))


# ------------------------------------------------------------------------------ residuals ----------------------------
def rot_res(Rt, R):
    """max abs entry difference, Frobenius norm, angle (deg) between rotation R and target Rt."""
    D = R - Rt
    ang = float(np.degrees(Rotation.from_matrix(Rt.T @ R).magnitude()))
    return {"max_entry": float(np.max(np.abs(D))), "frobenius": float(np.linalg.norm(D)), "angle_deg": ang}


def targets(cm, gid):
    out = []
    for k in (gid, CP._roll(gid)):
        out.append((k, "R", cm.grasps[k]["R"]))
        out.append((k, "R@ROLL180", cm.grasps[k]["R"] @ LY.ROLL180))
    return out


def gate(cm, q0, gid_to, Qc):
    """compile.carry's end-grasp test, evaluated at every atol, and the residual to the nearest target rotation."""
    _, Rq0 = TT.fk(cm.mA, cm.dA, np.asarray(q0, float))
    R_end = Qc @ Rq0
    best = None
    for k, nm, Rt in targets(cm, gid_to):
        r = rot_res(Rt, R_end)
        if best is None or r["angle_deg"] < best["angle_deg"]:
            best = {**r, "target": f"{k} {nm}"}
    best["pass"] = {str(a): bool(any(np.allclose(Rt, R_end, atol=a) for _, _, Rt in targets(cm, gid_to)))
                    for a in ATOLS}
    return best


def posture_res(cm, q, gid):
    _, Rq = TT.fk(cm.mA, cm.dA, np.asarray(q, float))
    best = None
    for k, nm, Rt in targets(cm, gid):
        r = rot_res(Rt, Rq)
        if best is None or r["angle_deg"] < best["angle_deg"]:
            best = {**r, "target": f"{k} {nm}"}
    return best


def summ(r):
    ch = r.get("chosen")
    return {"ok": ch is not None, "fail": r["fail"],
            "chosen": None if ch is None else {k: ch[k] for k in ("gid", "sense", "angle_deg", "clear_m", "worst_class",
                                                                  "max_step_rad", "margin_end_deg")},
            "q_end": None if ch is None else ch["q_end"], "n_alts": len(r.get("alts", []))}


# ------------------------------------------------------------------------------ phase: down -------------------------
def phase_down(cm):
    t0 = time.perf_counter()
    pc = json.loads((D33 / "results" / "precheck.json").read_text(encoding="utf-8"))
    # D33's edge set (precheck.main): allowed = run edges + greedy[:8] minus indices 4, 5; plus E1-E4
    RUN = CP.PL.run_edges()
    cov = json.loads((D28 / "results" / "coverage_coax_L6.json").read_text(encoding="utf-8"))
    greedy = [PC.edge_t(e) for e, _ in cov["greedy_order"][:8]]
    allowed = RUN | {e for i, e in enumerate(greedy) if i not in (4, 5)}
    edges_all = allowed | {PC.E1, PC.E2, PC.E3, PC.E4}
    gid = "COAX-p97:n-y:y+z"
    assert pc["carries"]["rank3"]["edge"][3] == gid and pc["carries"]["rank4"]["edge"][3] == gid
    nxt = sorted([e for e in edges_all if e[0] == "reorient" and e[1] == "A" and e[2] == gid], key=str)
    # D33's own downstream verdicts at its 4 branch representatives (for the reproduction check)
    d33_ds = [(np.array(x["q"]), {o["edge"][3]: o for o in x["ops"] if o["edge"][0] == "reorient"})
              for x in pc["downstream"] if x["gid"] == gid]
    landings = []
    for nm in ("rank3", "rank4"):
        for j, c in enumerate(pc["carries"][nm]["results"]):
            if c["q_end"] is not None:
                landings.append({"from": nm, "start_index": j, "start_uses": c["start_uses"], "q": c["q_end"]})
    cases, eq_orig = [], []
    for li, L_ in enumerate(landings):
        q = np.array(L_["q"], float)
        L_["residual_vs_grasp"] = posture_res(cm, q, gid)
        d33_rep = [k for k, (qq, _) in enumerate(d33_ds) if np.array_equal(qq, q)]
        L_["d33_downstream_rep"] = d33_rep[0] if d33_rep else None
        for e in nxt:
            Qc = cm.grasps[e[3]]["R"] @ cm.grasps[e[2]]["R"].T        # as D33 Qc_of
            g = gate(cm, q, e[3], Qc)
            ro = orig_carry(cm, q, e[2], e[3], Qc)
            per = {}
            for a in ATOLS:
                r = carry_at(cm, a, q, e[2], e[3], Qc)
                per[str(a)] = {**summ(r), "_canon": canon(r), "_wps": (r["chosen"] or {}).get("waypoints")}
            eq_orig.append(canon(ro) == per["1e-06"]["_canon"])
            passing = [a for a in per if per[a]["ok"]]
            same = all(per[a]["_canon"] == per[passing[0]]["_canon"] for a in passing) if passing else None
            d33 = d33_ds[L_["d33_downstream_rep"]][1].get(e[3]) if L_["d33_downstream_rep"] is not None else None
            cases.append({"landing": li, "from": L_["from"], "start_index": L_["start_index"], "edge": list(map(str, e)),
                          "gate": g, "orig_ok": ro["chosen"] is not None, "orig_fail": ro["fail"],
                          "orig_equals_patched_1e-6": eq_orig[-1],
                          "per_atol": {a: {k: v for k, v in x.items() if not k.startswith("_")} for a, x in per.items()},
                          "passing_results_identical_across_atols": same,
                          "d33_recorded": None if d33 is None else {"ok": d33["ok"], "fail": d33["fail"],
                                                                    "relaxed_ok": d33["relaxed_ok"]}})
            print(li, L_["from"], e[3], "gate", f"{g['max_entry']:.3g}", f"{g['angle_deg']:.3g} deg",
                  [(a, per[a]["ok"]) for a in per], "orig==1e-6", eq_orig[-1], flush=True)
    counts = {}
    for a in ATOLS:
        for nm in ("rank3", "rank4", "all"):
            cs = [c for c in cases if nm == "all" or c["from"] == nm]
            counts.setdefault(str(a), {})[nm] = {"pass": sum(c["per_atol"][str(a)]["ok"] for c in cs), "n": len(cs),
                                                 "fails": dict(Counter(c["per_atol"][str(a)]["fail"] for c in cs
                                                                       if not c["per_atol"][str(a)]["ok"]))}
    d33_match = [c["per_atol"]["1e-06"]["ok"] == c["d33_recorded"]["ok"] for c in cases if c["d33_recorded"]]
    out = {"meta": {"note": "D38 downstream of D33 ranks 3/4 at several end-grasp atol; static kinematics; UNSCORED",
                    "argv": sys.argv, "atols": ATOLS, "next_edges": [list(map(str, e)) for e in nxt],
                    "runtime_s": time.perf_counter() - t0, "vm_hwm_mb": PC.vm_hwm_mb()},
           "patched_source": PATCHED_SRC,
           "checks": {"orig_equals_patched_1e-6": f"{sum(eq_orig)}/{len(eq_orig)}",
                      "d33_recorded_verdict_reproduced": f"{sum(d33_match)}/{len(d33_match)}"},
           "counts": counts, "landings": landings, "cases": cases}
    (RES / "downstream.json").write_text(json.dumps(PC.jsonable(out), indent=1), encoding="utf-8")
    print("counts", json.dumps(counts), "checks", out["checks"], "hwm", out["meta"]["vm_hwm_mb"],
          f"{out['meta']['runtime_s']:.0f} s", flush=True)


# ------------------------------------------------------------------------------ phase: admit ------------------------
def phase_admit(cm):
    t0 = time.perf_counter()
    rng = np.random.default_rng(38)
    ax = rng.normal(size=(4000, 3))
    lat = [np.array(v, float) for v in
           [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, -1, 0), (1, 0, -1), (0, 1, -1),
            (1, 1, 1), (1, 1, -1), (1, -1, 1), (-1, 1, 1)]]
    ax = np.vstack([ax] + [np.stack([v, -v]) for v in lat])
    ax /= np.linalg.norm(ax, axis=1, keepdims=True)
    out = {}
    for a in ATOLS:
        mins, maxs = [], []
        for g in A_GIDS:
            for _, _, Rt in targets(cm, g):
                lo, hi = np.zeros(len(ax)), np.full(len(ax), 0.2)       # rad; bisection per axis
                for _ in range(60):
                    mid = 0.5 * (lo + hi)
                    E = Rotation.from_rotvec(ax * mid[:, None]).as_matrix()
                    Re = E @ Rt
                    ok = np.all(np.abs(Rt - Re) <= a + 1e-5 * np.abs(Re), axis=(1, 2))   # np.allclose(Rt, Re, atol=a)
                    lo, hi = np.where(ok, mid, lo), np.where(ok, hi, mid)
                mins.append(lo.min())
                maxs.append(lo.max())
        out[str(a)] = {"min_admitted_deg_over_axes": float(np.degrees(min(mins))),
                       "max_admitted_deg_over_axes": float(np.degrees(max(maxs))),
                       "small_angle_bounds_deg": [float(np.degrees(a)), float(np.degrees(np.sqrt(3) * a))]}
        print(a, out[str(a)], flush=True)
    res = {"meta": {"note": "angle admitted by np.allclose(R_target, E @ R_target, atol) (rtol 1e-5 default), "
                            "bisection per axis, 4039 axes x 16 grasp targets (4 A grasps, rolls, ROLL180)",
                    "ik_stop_rad": 1e-6, "ik_accept_deg": CP.RC.IK_ROT, "runtime_s": time.perf_counter() - t0,
                    "vm_hwm_mb": PC.vm_hwm_mb()}, "admitted": out}
    (RES / "admit_angles.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


# ------------------------------------------------------------------------------ phase: regress ----------------------
def plan_files():                                   # = D35 stand_clear.plan_files
    fs = []
    for sub in ("batch", "batch_greedy", "batch_dfs_nowrap_partial", "dev", "pilot_d10"):
        fs += sorted((D28 / "results" / "compiled" / sub).glob("*.json"))
    fs.append(D28 / "results" / "compiled" / "d22_tour.json")
    return fs


def harvest_carries(cm):
    qA0 = np.array(cm.sol["A"]["q"])
    by_key, n_ops, n_files = {}, 0, 0
    for f in plan_files():
        r = json.loads(f.read_text(encoding="utf-8"))
        n_files += 1
        tag = f.parent.name + "/" + f.stem
        for i, (st, op, qA, gidA) in enumerate(PC.walk_plan(r, qA0)):
            if op["op"] != "carry":
                continue
            n_ops += 1
            e = st["edge"]
            Qc = np.array(st["R_after"]) @ np.array(st["R_before"]).T          # as compile._dfs
            qc_rec = op["plan"].get("Qc")
            qc_same = qc_rec is None or bool(np.array_equal(np.array(qc_rec), Qc))
            h = hashlib.sha1(np.asarray(qA, float).tobytes() + Qc.tobytes() + f"{e[2]}|{e[3]}".encode()).hexdigest()
            k = by_key.setdefault(h, {"q0": np.asarray(qA, float), "from": e[2], "to": e[3], "Qc": Qc, "ops": []})
            pl = op["plan"]
            k["ops"].append({"src": f"{tag}#{i}", "qc_matches_record": qc_same, "ok": pl.get("chosen") is not None, "fail": pl.get("fail"),
                             "branch": pl.get("branch", 0), "n_branches": pl.get("n_branches"),
                             "wps": (pl.get("chosen") or {}).get("waypoints")})
    return by_key, n_ops, n_files


def phase_regress(cm, budget):
    t0 = time.perf_counter()
    by_key, n_ops, n_files = harvest_carries(cm)
    cache = RES / "regress_cache.jsonl"
    done = set()
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(json.loads(line)["key"])
    todo = [k for k in sorted(by_key) if k not in done]
    print("files", n_files, "carry ops", n_ops, "distinct inputs", len(by_key), "cached", len(done), "todo", len(todo),
          flush=True)
    n = 0
    with cache.open("a", encoding="utf-8") as fh:
        for k in todo:
            if time.perf_counter() - t0 > budget:
                break
            d = by_key[k]
            args = (d["q0"], d["from"], d["to"], d["Qc"])
            r6 = carry_at(cm, 1e-6, *args)
            r4 = carry_at(cm, 1e-4, *args)
            alts6 = r6.get("alts", [])
            w6 = (r6["chosen"] or {}).get("waypoints")
            w4 = (r4["chosen"] or {}).get("waypoints")
            ops = []
            for o in d["ops"]:            # reproduction of the recorded op by the 1e-6 result
                rep = {"src": o["src"], "qc_matches_record": o["qc_matches_record"], "rec_ok": o["ok"], "rec_fail": o["fail"], "branch": o["branch"],
                       "ok_matches": o["ok"] == (r6["chosen"] is not None), "fail_matches": o["fail"] == r6["fail"]}
                if o["ok"]:
                    b = o["branch"]
                    rep["n_branches_matches"] = (o["n_branches"] is None and b == 0) or o["n_branches"] == len(alts6)
                    ref = alts6[b]["waypoints"] if b < len(alts6) else None
                    rep["max_dq_vs_record"] = None if ref is None else max_dq(ref, o["wps"])
                ops.append(rep)
            line = {"key": k, "from": d["from"], "to": d["to"], "n_ops": len(d["ops"]),
                    "gate": gate(cm, d["q0"], d["to"], d["Qc"]),
                    "ok_1e-6": r6["chosen"] is not None, "fail_1e-6": r6["fail"],
                    "ok_1e-4": r4["chosen"] is not None, "fail_1e-4": r4["fail"],
                    "full_result_identical": canon(r6) == canon(r4),
                    "chosen_max_dq": None if (w6 is None or w4 is None) else max_dq(w6, w4),
                    "n_alts_1e-6": len(alts6), "n_alts_1e-4": len(r4.get("alts", [])), "ops": ops}
            fh.write(json.dumps(PC.jsonable(line)) + "\n")
            fh.flush()
            n += 1
            if n % 20 == 0:
                print(n, f"{time.perf_counter() - t0:.0f} s", "hwm", PC.vm_hwm_mb(), flush=True)
    left = len(todo) - n
    print("done this run", n, "left", left, f"{time.perf_counter() - t0:.0f} s", "hwm", PC.vm_hwm_mb(), flush=True)
    (RES / f"regress_run_{int(time.time())}.json").write_text(json.dumps(
        {"computed": n, "left": left, "runtime_s": time.perf_counter() - t0, "vm_hwm_mb": PC.vm_hwm_mb()}),
        encoding="utf-8")


def phase_report(cm):
    by_key, n_ops, n_files = harvest_carries(cm)
    lines = [json.loads(x) for x in (RES / "regress_cache.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    lines = {x["key"]: x for x in lines}
    assert set(lines) == set(by_key), (len(lines), len(by_key))
    L = list(lines.values())
    p6 = [x for x in L if x["ok_1e-6"]]
    ops = [o for x in L for o in x["ops"]]
    rec_ok = [o for o in ops if o["rec_ok"]]
    dqs = [o["max_dq_vs_record"] for o in rec_ok if o.get("max_dq_vs_record") is not None]
    gates = [x["gate"] for x in L]
    rep = {
        "plan_files": n_files, "carry_ops": n_ops, "distinct_inputs": len(L),
        "inputs_pass_1e-6": len(p6), "inputs_pass_1e-4": sum(x["ok_1e-4"] for x in L),
        "ops_pass_1e-6": sum(x["n_ops"] for x in p6), "ops_pass_1e-4": sum(x["n_ops"] for x in L if x["ok_1e-4"]),
        "passing_1e-6_full_result_identical_at_1e-4": f"{sum(x['full_result_identical'] for x in p6)}/{len(p6)}",
        "passing_1e-6_chosen_max_dq_zero": f"{sum(x['chosen_max_dq'] == 0.0 for x in p6)}/{len(p6)}",
        "passing_1e-6_chosen_max_dq_max": max((x["chosen_max_dq"] for x in p6), default=None),
        "failing_1e-6_inputs": [{k: x[k] for k in ("from", "to", "n_ops", "fail_1e-6", "ok_1e-4", "fail_1e-4",
                                                     "full_result_identical")} | {"gate": x["gate"]}
                                for x in L if not x["ok_1e-6"]],
        "fail_counts_1e-6": dict(Counter(x["fail_1e-6"] for x in L if not x["ok_1e-6"])),
        "fail_counts_1e-4": dict(Counter(x["fail_1e-4"] for x in L if not x["ok_1e-4"])),
        "all_inputs_full_result_identical": f"{sum(x['full_result_identical'] for x in L)}/{len(L)}",
        "reproduction_vs_record": {
            "ops_qc_matches_record": f"{sum(o['qc_matches_record'] for o in ops)}/{len(ops)}",
            "ops_ok_matches": f"{sum(o['ok_matches'] for o in ops)}/{len(ops)}",
            "ops_fail_matches": f"{sum(o['fail_matches'] for o in ops)}/{len(ops)}",
            "recorded_ok_ops_n_branches_matches": f"{sum(bool(o.get('n_branches_matches')) for o in rec_ok)}/{len(rec_ok)}",
            "recorded_ok_ops_waypoints_max_dq_zero": f"{sum(d == 0.0 for d in dqs)}/{len(rec_ok)}",
            "recorded_ok_ops_waypoints_max_dq_max": max(dqs, default=None)},
        "gate_residuals_over_inputs": {
            "max_entry_max": max(g["max_entry"] for g in gates), "angle_deg_max": max(g["angle_deg"] for g in gates),
            "max_entry_p50": float(np.median([g["max_entry"] for g in gates])),
            "inputs_gate_pass": {a: sum(g["pass"][a] for g in gates) for a in map(str, ATOLS)}},
        "by_edge": {},
    }
    be = defaultdict(lambda: {"inputs": 0, "ops": 0, "pass_1e-6": 0, "pass_1e-4": 0, "identical": 0,
                              "gate_max_entry_max": 0.0})
    for x in L:
        b = be[f"{x['from']} -> {x['to']}"]
        b["inputs"] += 1
        b["ops"] += x["n_ops"]
        b["pass_1e-6"] += x["ok_1e-6"]
        b["pass_1e-4"] += x["ok_1e-4"]
        b["identical"] += x["full_result_identical"]
        b["gate_max_entry_max"] = max(b["gate_max_entry_max"], x["gate"]["max_entry"])
    rep["by_edge"] = dict(be)
    (RES / "regression.json").write_text(json.dumps(PC.jsonable(rep), indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k not in ("failing_1e-6_inputs",)}, indent=1))
    print("failing_1e-6_inputs", len(rep["failing_1e-6_inputs"]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True, choices=["down", "admit", "regress", "report"])
    ap.add_argument("--budget-s", type=float, default=420.0)
    a = ap.parse_args()
    RES.mkdir(parents=True, exist_ok=True)
    t = time.perf_counter()
    cm = TolCompiler()
    print("init", f"{time.perf_counter() - t:.1f} s", flush=True)
    {"down": phase_down, "admit": phase_admit, "report": phase_report}.get(a.phase, lambda c: phase_regress(c, a.budget_s))(cm)
    print("phase", a.phase, "total", f"{time.perf_counter() - t:.0f} s", "VmHWM_MB", PC.vm_hwm_mb(), flush=True)


if __name__ == "__main__":
    main()
