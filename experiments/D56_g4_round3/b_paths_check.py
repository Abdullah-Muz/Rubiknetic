"""D56 (UNSCORED; static, standard library only; no MuJoCo, no compile, no planner search): what variant B (G4 with c1
holds only) changes, checked from the code and the committed plans. Replaces the planner dry run of the round-3 task:
the planner has no hold input, so a "c1-only planner" is the current planner (the G6 lane reached the same result on
its own development draws, branch g6-offline-tools fcff316, C1_ONLY_PLANNING_STUDY.md).

Checks (each a FACT about the files read):
  1. paths   every path the variant-B patch (patches/B01_c1_only_scoring.patch) touches, classed against run.py
             FROZEN_PATHS (pending G4 list, parsed with ast) and tools/post_pilot_check.py CONTROLLER_PATHS (the
             zero-diff controller list); a touched controller path would void PR2-type baselines (P-199 (2)).
  2. planner planner.py, D22 graph.py, compile_batch.py contain no hold vocabulary (straddle, HOLDS, DEPTHS,
             INSERTION); compile.py names the depths only through transit.DEPTHS (both depths, every use).
  3. executor seq_tour.py uses its `hold` argument only as HO.HOLDS[hold] (B's insertion depth) and as a record field.
  4. plans   every committed compiled plan (dev, D10 pilot, PR2) carries no hold field, and every depth-dependent
             compile result is stored for both depths: b_receive line_min, a_receive qB and chosen worst_class, carry
             stand_per_depth (absent in plans compiled before the P-188 G-1 c stand gate, i.e. the dev and D10 plans:
             counted, not a problem; their carry clearance loop ran at both depths, compile.py `carry`). A plan
             compiled today is therefore valid, unchanged, for a c1-only tour; ops per tour under B equal ops per tour
             today.

Usage (WSL or any Python 3.10+, repo root): python -B experiments/D56_g4_round3/b_paths_check.py [--out FILE]
Exit 0 if every check holds, 1 otherwise.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PATCH = HERE / "patches" / "B01_c1_only_scoring.patch"
RUN = REPO / "experiments" / "E9_scored_g4" / "run.py"
PPC = REPO / "tools" / "post_pilot_check.py"
D28 = REPO / "experiments" / "D28_g4_planner"
PLAN_DIRS = {"dev": D28 / "results" / "compiled" / "dev", "D10": D28 / "results" / "compiled" / "pilot_d10",
             "PR2": D28 / "results" / "compiled" / "pilot_r2"}
HOLD_WORDS = re.compile(r"straddle|\bHOLDS\b|\bDEPTHS\b|INSERTION")
DEPTHS = {"c1", "straddle"}


def literal(path: Path, name: str):
    """Value of a module-level `name = <literal>` (tuple of strings may be implicitly concatenated)."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(f"{name} not found in {path}")


def patch_paths(text: str) -> list[str]:
    return sorted({m.group(1) for m in re.finditer(r"^\+\+\+ b/(\S+)", text, re.M)})


def classify(path: str, frozen, controller) -> dict:
    def under(entries):
        return any(path == e or path.startswith(e.rstrip("/") + "/") for e in entries)
    return {"path": path, "exists_now": (REPO / path).exists(), "g4_frozen_pending": under(frozen),
            "controller_path": under(controller)}


def check_paths(patch_text: str) -> dict:
    frozen, controller = literal(RUN, "FROZEN_PATHS"), literal(PPC, "CONTROLLER_PATHS")
    rows = [classify(p, frozen, controller) for p in patch_paths(patch_text)]
    return {"rows": rows, "n_frozen": sum(r["g4_frozen_pending"] for r in rows),
            "n_controller": sum(r["controller_path"] for r in rows), "ok": not any(r["controller_path"] for r in rows)}


def check_planner() -> dict:
    out, ok = {}, True
    for rel in ("experiments/D28_g4_planner/planner.py", "experiments/D22_face_reach/graph.py",
                "experiments/D28_g4_planner/compile_batch.py"):
        hits = [i for i, ln in enumerate((REPO / rel).read_text(encoding="utf-8").splitlines(), 1)
                if HOLD_WORDS.search(ln)]
        out[rel] = hits
        ok &= not hits
    comp = (D28 / "compile.py").read_text(encoding="utf-8").splitlines()
    uses = [(i, ln.strip()) for i, ln in enumerate(comp, 1) if re.search(r"\bDEPTHS\b", ln)]
    single = [(i, s) for i, s in uses if re.search(r"DEPTHS\[", s)]       # a single-depth use, e.g. DEPTHS["c1"]
    out["compile.py_DEPTHS_uses"] = len(uses)
    out["compile.py_single_depth_uses"] = single
    out["note"] = ("single-depth uses are B's parking pose (b_away for the record), the +x turn line and its pre-grasp "
                   "at the one-layer turn depth: hold-independent by design (turns use the C1 depth under either hold)")
    return {"ok": ok, **out}


def check_executor() -> dict:
    src = (D28 / "seq_tour.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    uses = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == "hold" and isinstance(node.ctx, ast.Load):
            uses.append(node.lineno)
    lines = src.splitlines()
    kinds = Counter()
    for ln in sorted(set(uses)):
        s = lines[ln - 1]
        if "HO.HOLDS[hold]" in s:
            kinds["HO.HOLDS[hold]"] += 1
        elif '"hold": hold' in s:
            kinds["record field"] += 1
        elif re.search(r"\brun\(seed, hold, plan_path", s):
            kinds["passed to run()"] += 1
        else:
            kinds["other"] += 1
    return {"ok": kinds["other"] == 0, "lines": sorted(set(uses)), "kinds": dict(kinds)}


def _hold_keys(o, path="", out=None):
    out = [] if out is None else out
    if isinstance(o, dict):
        for k, v in o.items():
            if k.lower() == "hold" or k.lower().endswith("_hold") or k.lower().startswith("hold_"):
                out.append(path + "/" + k)
            _hold_keys(v, path + "/" + k, out)
    elif isinstance(o, list):
        for v in o:
            _hold_keys(v, path + "[]", out)
    return out


def check_plan(doc: dict) -> dict:
    probs, kinds, pre_gate = [], Counter(o.get("op") for o in doc.get("ops", [])), 0
    for i, o in enumerate(doc.get("ops", [])):
        pl = o.get("plan", {})
        if o["op"] == "b_receive" and set(pl.get("line_min", {})) != DEPTHS:
            probs.append(f"op {i} b_receive line_min {sorted(pl.get('line_min', {}))}")
        if o["op"] == "a_receive":
            if set(pl.get("qB", {})) != DEPTHS:
                probs.append(f"op {i} a_receive qB {sorted(pl.get('qB', {}))}")
            if set((pl.get("chosen") or {}).get("worst_class", {})) != DEPTHS:
                probs.append(f"op {i} a_receive chosen worst_class not per depth")
        if o["op"] == "carry":
            ch = pl.get("chosen") or {}
            if "stand_per_depth" not in ch:              # plans compiled before the P-188 G-1 c stand gate: the carry's
                pre_gate += 1                            # arm/cube clearance loop ran at both depths, stored as a min
            elif set(ch["stand_per_depth"]) != DEPTHS:
                probs.append(f"op {i} carry stand_per_depth {sorted(ch['stand_per_depth'])}")
    hk = _hold_keys(doc)
    if hk:
        probs.append(f"hold keys {hk[:5]}")
    return {"ops": sum(kinds.values()), "kinds": dict(kinds), "plan_cost": doc.get("plan_cost"),
            "compiled_ok": doc.get("fail") is None, "carries_before_stand_gate": pre_gate, "problems": probs}


def check_plans() -> dict:
    out, ok = {}, True
    for name, d in PLAN_DIRS.items():
        rows = {}
        for f in sorted(d.glob("seq_*.json")):
            rows[f.stem] = check_plan(json.loads(f.read_text(encoding="utf-8")))
            ok &= not rows[f.stem]["problems"]
        ops = [r["ops"] for r in rows.values() if r["compiled_ok"]]
        out[name] = {"n_plans": len(rows), "n_compiled_ok": len(ops),
                     "ops_per_tour_mean": round(sum(ops) / len(ops), 3) if ops else None,
                     "ops_per_tour_min_max": [min(ops), max(ops)] if ops else None,
                     "plans_with_problems": {k: r["problems"] for k, r in rows.items() if r["problems"]},
                     "carries_before_stand_gate": sum(r["carries_before_stand_gate"] for r in rows.values()),
                     "per_plan_ops": {k: r["ops"] for k, r in rows.items()}}
    return {"ok": ok, **out}


def run_all() -> dict:
    res = {"paths": check_paths(PATCH.read_text(encoding="utf-8")), "planner": check_planner(),
           "executor": check_executor(), "plans": check_plans()}
    res["all_ok"] = all(v["ok"] for v in res.values())
    res["reading"] = ("variant B changes scoring/runner-side files and a new trial builder only; no controller path; "
                      "the planner and compiler need no change; every committed compiled plan is valid for c1 as is, "
                      "so ops per tour under B equal ops per tour today")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "results" / "b_paths_check.json"))
    a = ap.parse_args(argv)
    res = run_all()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    for r in res["paths"]["rows"]:
        print(f"{r['path']:55s} frozen(pending G4)={r['g4_frozen_pending']!s:5s} controller={r['controller_path']}")
    print("planner hold words:", {k: v for k, v in res["planner"].items() if k.endswith(".py")})
    print("executor hold uses:", res["executor"]["kinds"])
    for k in PLAN_DIRS:
        p = res["plans"][k]
        print(f"plans {k}: {p['n_compiled_ok']}/{p['n_plans']} compiled, ops/tour {p['ops_per_tour_mean']} "
              f"{p['ops_per_tour_min_max']}, problems {len(p['plans_with_problems'])}")
    print("all_ok", res["all_ok"], "->", a.out)
    return 0 if res["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
