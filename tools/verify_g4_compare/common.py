"""Shared loader of the verify_g4 vs criteria.py comparison harness (VERIFY_G4_FIXES.md section 3; not a test, not a judge).
Imports verify_g4 from VERIFY_TOOLS_DIR and criteria.py from CLONE_ROOT (main,
pre-freeze, or any tree). Writes nothing. Run with -B from a WSL venv; one process at a time."""
import sys
sys.dont_write_bytecode = True
import importlib.util, json, copy
from pathlib import Path

CLONE = []

def load(vdir, clone):
    CLONE.append(clone)
    clone = Path(clone)
    sys.path.insert(0, str(clone / "src"))
    sys.path.insert(0, str(vdir))
    import verify_g4 as V
    spec = importlib.util.spec_from_file_location("crit_main", clone / "experiments/E9_scored_g4/criteria.py")
    C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
    return V, C

def bases(clone):
    clone = Path(clone)
    res = clone / "experiments/E9_scored_g4/pilot_d10/run/results"
    man = json.loads((res / "MANIFEST.json").read_text())
    out = {}
    for t in man["trials"]:
        out[t["tid"]] = (json.loads((res / t["exp"] / f"{t['tid']}.json").read_text()), t)
    for name in ("experiments/D46_c2c_check/regress/tour_29899_c1.json",
                 "experiments/D46_c2c_check/s28148/tour_28148_straddle.json"):
        r = json.loads((clone / name).read_text())
        pm = r.get("plan_meta") or {}
        ds = r.get("draw_seed", pm.get("seed"))
        t = {"tid": Path(name).stem, "seed": r.get("seed"), "r": r.get("replacement_r", 0), "draw_seed": ds,
             "sequence": r.get("moves"), "hold": r.get("hold"), "fault": None, "fault_op": None}
        out["D46_" + Path(name).stem] = (r, t)
    return out

def judge_both(V, C, rec, trial):
    j = V.judge_record(rec, trial, "smoke", None)
    ev = C.evaluate_record(rec, draw_seed=(trial or {}).get("draw_seed"), expected_moves=(trial or {}).get("sequence"),
                           trace=None)
    b = {"pass": ev["pass"], "failures": ev["failures"], "first_failing": C.first_failing_criterion(ev["failures"]),
         "reason": C.failure_reason(ev["failures"])}
    rule = V.criteria_order_rule(Path(CLONE[0])) if hasattr(V, "criteria_order_rule") else "text"
    row = (V.compare({"x": j}, {"x": b}, True, rule) if hasattr(V, "criteria_order_rule") else V.compare({"x": j}, {"x": b}, True))[0]
    return j, b, row
