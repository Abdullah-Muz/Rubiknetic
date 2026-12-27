"""D66: every failed operation and stop of the G4 tours, and per criterion how close the passing operations came to the limit (records only; no MuJoCo; UNSCORED)."""
from __future__ import annotations

import collections
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.modules.setdefault("mujoco", None)
import tables as T  # noqa: E402

sys.path.insert(0, str(T.ROOT / "src"))
_s = importlib.util.spec_from_file_location("d66_criteria", T.E9 / "criteria.py")
C = importlib.util.module_from_spec(_s)
sys.modules["d66_criteria"] = C
_s.loader.exec_module(C)


def tours():
    for s, folder in T.SETS.items():
        for f in sorted((T.E9 / folder / "run/results" / s).glob("s*.json")):
            yield s, f.stem, json.loads(f.read_bytes()), f.with_suffix("")
    for d in sorted((T.AIM / "out/aim3").glob("d??????")):
        yield "AIM3", d.name, json.loads((d / "SEALED_tour.json").read_bytes()), d / "SEALED_tour"


def shares(rec: dict) -> list:
    """(criterion, share of the limit, place) for every operation; 1.0 is the limit."""
    out, add = [], lambda n, v, lim, where: out.append((n, abs(float(v)) / lim, where))
    band = lambda v, b: abs(v - (b[0] + b[1]) / 2) / ((b[1] - b[0]) / 2)  # noqa: E731
    for tag, log in rec["turn_logs"].items():
        m = log.get("move") or {}
        if "core_rot_deg" not in m:
            continue
        w = f"{tag} {log['face']}"
        for n, k, lim in (("turn: twist of the cube (2.0 deg)", "core_rot_deg", 2), ("turn: drift of other layers (1.0 deg)", "nontarget_drift_deg", 1), ("turn: angle error (2.0 deg)", "turn_error_deg", 2), ("turn: slip of the cube (1.0 mm)", "core_slip_mm", 1), ("turn: pieces into each other (0.5 mm)", "pen_cubie_mm", .5),
                          ("turn: way back moves the cube (1.0 deg)", "rollback_rot_deg", 1), ("turn: jam stop, wrist torque (1.0 Nm)", "ft_tau_z_max_Nm", 1), ("turn: jam stop, lag of the last joint (2 deg)", "j7_lag_max_deg", 2)):
            add(n, m[k], lim, w)
        ap = (log.get("R2") or {}).get("roll_apB_max_mm")
        if ap:
            out.append(("turn: arm B's fingers open while rolling (58.5 mm)", (ap - 55.4) / (58.5 - 55.4), w))
    for h in C.handoff_pose_changes(rec)["handoffs"]:
        mm, deg = h["translation_mm"], h["rotation_deg"]
        if mm is not None:
            add("handoff: shift (1.0 mm)", mm, 1, f"k{h['k']}")
            add("handoff: turn (2.0 deg)", deg, 2, f"k{h['k']}")
    for o in rec.get("online_decisions") or []:
        if o["rule"] == "A2":
            b = "B" if o["phase"].startswith("H") else "A"
            out.append((f"handoff: grasp check, width of arm {b}'s fingers (band)", band(o["aperture_end_mm"], o["band"]), o["phase"]))
        elif o["rule"] == "I1" and o.get("witness_max_dF_N"):
            out.append(("handoff: grasp check, force seen (0.3 N at least)", 0.3 / o["witness_max_dF_N"], o["phase"]))
    for name, ph in rec["phases"].items():
        ph = ph or {}
        if "carry_rule" in ph:
            c = ph["carry_rule"]
            add("carry: force change (5 N)", c["dF_max_N"], 5, name)
            add("carry: arm B off its place (10 mm)", c["track_max_mm"], 10, name)
        if "pen_cubie" in ph and not name.startswith("TURN"):
            add("other phases: pieces into each other (0.5 mm)", ph["pen_cubie"], .5, name)
        if name.startswith("Z_") and ph.get("err_mm"):
            add("re-centring, first error (5 mm)", max(np.linalg.norm(e) for e in ph["err_mm"]), 5, name)
        if isinstance(ph.get("start_guard"), dict):
            add("start of a way (0.2 rad)", ph["start_guard"]["start_dev_rad"], .2, name)
    for k, x in {**(rec.get("carry_logs") or {}), **(rec.get("handoff_logs") or {})}.items():
        if isinstance(x, dict) and isinstance(x.get("start_guard"), dict):
            add("start of a way (0.2 rad)", x["start_guard"]["start_dev_rad"], .2, str(k))
    add("whole tour: layers askew at the end (4.0 deg)", rec.get("residual_end_max_deg") or 0, 4, "end")
    add("whole tour: tilt of magnets (5 deg)", rec["magnets"]["max_near_tilt_deg"], 5, "any")
    add("start: offset (3 mm)", rec["t0"]["t0_offset_norm_mm"], 3, "H0")
    return out


def main() -> None:
    fails, table = [], collections.defaultdict(list)
    for s, name, rec, path in tours():
        with np.load(str(path) + ".trace.npz") as z:
            ev = C.evaluate_record(rec, draw_seed=rec.get("draw_seed"), expected_moves=rec["moves"], trace=z["tr"], trace_phases=[str(x) for x in z["phases"]])
        stop = rec.get("safe_stop")
        if not ev["pass"] or stop:
            fails.append({"set": s, "tour": name, "hold": rec["hold"], "stop": stop and {k: stop.get(k) for k in ("k", "op", "reason")}, "failures": ev["failures"][:6]})
        for n, v, w in shares(rec):
            table[(n, "D10+PR2+PR3+aimed, one layer" if rec["hold"] == "c1" else "two layers")].append((round(v, 3), s, name, w))
        for a in rec.get("A7d_log") or []:
            if a.get("windows"):
                table[("release check: load at the deciding look (0.11 N at least)", "D10+PR2+PR3+aimed, one layer" if rec["hold"] == "c1" else "two layers")].append((round(0.11 / max(a["mean_N"], 1e-3), 3), s, name, f"k{a['k']}"))
    out = {"failed or stopped": fails, "share of the limit": {}}
    for (n, h), v in table.items():
        v.sort(reverse=True)
        passing = [x for x in v if x[0] <= 1]
        out["share of the limit"].setdefault(h, {})[n] = {"operations": len(v), "over": len(v) - len(passing), "largest": v[:4], "above 0.75": sum(x[0] > .75 for x in passing), "95 % below": round(float(np.percentile([x[0] for x in v], 95)), 3)}
    for h in out["share of the limit"]:
        out["share of the limit"][h] = dict(sorted(out["share of the limit"][h].items(), key=lambda kv: -kv[1]["largest"][0][0]))
    (Path(__file__).resolve().parent / "results/margins.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    for f in fails:
        print(f["set"], f["tour"], f["hold"], f["stop"], [x[:110] for x in f["failures"][:4]])
    for h, t in out["share of the limit"].items():
        print("==", h)
        for n, x in t.items():
            print(f"{n:66s} n {x['operations']:4d} over {x['over']:2d} >0.75: {x['above 0.75']:2d} 95% {x['95 % below']:.2f} largest", [(a, c, d) for a, b, c, d in x["largest"][:3]])


if __name__ == "__main__":
    main()
