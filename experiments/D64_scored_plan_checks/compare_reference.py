"""D64: a result of ``gap_check.py`` for the 28 development plans beside the numbers of 2026-12-24 (D62, branch g4-repair-design). No MuJoCo. It only reports; nothing is adjusted.

  python -B compare_reference.py RESULT.json clearance_remeasure_2026-12-24.json clearance_stand_2026-12-24.json --code CODE --out COMPARISON.json
The two reference files: ``git show origin/g4-repair-design:experiments/D62_g4_repairs/results/<name>``.
Exit codes: 0 every number compared agrees within 0.01 mm (0.1 mm where the reference has one decimal only); 1 something differs, listed in the file.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gap_check as C  # noqa: E402
import gap_measure as G  # noqa: E402

SAME = 0.0101                                                                       # mm; both sides are rounded to 0.001, the stand file to 0.01


def short(plan: str) -> str:
    return "/".join(plan.split("/")[-2:]).removesuffix(".json")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for x in ("result", "reference", "stand"):
        ap.add_argument(x, type=Path)
    ap.add_argument("--code", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    body, ref, stand = C.read_result(a.result), json.loads(a.reference.read_bytes()), json.loads(a.stand.read_bytes())
    rows = [{**r, "plan": short(p)} for p, v in body["plans"].items() for r in v["paths"]]
    bad, n = [], {}

    def same(what, mine, theirs, tol=SAME):
        n[what] = n.get(what, 0) + 1
        if mine is None or theirs is None or abs(mine - theirs) > tol:
            bad.append({"what": what, "now": mine, "reference": theirs})
    old = [r for r in rows if not r["new"]]                                          # the paths that were measured on 2026-12-24
    classes = lambda r: G.PLANNER + (("robot_stand",) if r["path"] == "carry" else ())  # noqa: E731    what was counted there
    same("number of paths", len(old), ref["paths"], 0)
    for path, t in ref["by_path"].items():
        R = [r for r in old if r["path"] == path]
        same(f"{path}: number", len(R), t["paths"], 0)
        same(f"{path}: smallest real gap", min((r["real_mm"][c] for r in R for c in classes(r)), default=None), t["real_least_mm"])
        same(f"{path}: smallest gap in the planner's view", min((r["planner_view_mm"][c] for r in R for c in classes(r)), default=None), t["believed_least_mm"])
        same(f"{path}: below the planner's limit", sum(r["word"] == C.BELOW for r in R), t["below_the_planners_limit"], 0)
        same(f"{path}: below 10 mm", sum(min(r["real_mm"][c] for c in classes(r)) < 10 for r in R), t["below_10_mm"], 0)
        same(f"{path}: touching", sum(min(r["real_mm"][c] for c in classes(r)) <= 0 for r in R), t["touching"], 0)
    # path by path: everything below a limit
    mine = {(r["plan"], r["op"], r["path"], r["grip_depth"]): r for r in old}
    low = {k for k, r in mine.items() if r["word"] == C.BELOW}
    theirs = {(x["plan"], x["step"], x["path"], x["hold"]): x for x in ref["below_the_planners_limits"]}
    for k in sorted(low ^ set(theirs), key=str):
        bad.append({"what": "below a limit only " + ("now" if k in low else "in the reference"), "path": list(k)})
    parts = lambda p: [x.replace(" (extra hull)", "") for x in p or []]  # noqa: E731
    for k in sorted(low & set(theirs), key=str):
        for c, x in theirs[k]["classes"].items():
            g = next((g for g in mine[k]["below_limit"] if g["gap"] == c), None)
            same("below a limit, path by path: real gap", g and g["mm"], x["real"])
            same("below a limit, path by path: planner's view", g and g["planner_view_mm"], x["believed"])
            same("below a limit, path by path: same two parts", None if not g else int(parts(g["parts"]) == x["parts"]), 1, 0)
    for x in ref["ten_smallest"]:
        r = mine.get((x["plan"], x["step"], x["path"], x["hold"]))
        same("ten smallest: real gap", r and r["real_mm"][x["class"]], x["real_mm"], 0.051)
    # the stand beside arm A's moves without the cube, every path, grip depth c1
    for plan, L in stand.items():
        for x in L:
            r = mine.get((plan, x["op"], x["path"], "c1"))
            same("stand beside A's moves: real gap", r and r["real_mm"]["robot_stand"], x["real_mm"])
            same("stand beside A's moves: planner's view", r and r["planner_view_mm"]["robot_stand"], x["believed_mm"])
    # the planner's view made again against what the plans themselves store (the scene is the planner's)
    group = {}
    for r in old:
        if r["path"] == "transit":                                                  # stored: the smaller of both grip depths
            group.setdefault((r["plan"], r["op"]), []).append(r)
    diff = [abs(min(x["planner_view_mm"][c] for x in L) - L[0]["stored_mm"][c]) for L in group.values() for c in G.PLANNER]
    diff += [abs(r["planner_view_mm"][c] - r["stored_mm"][c]) for r in old if r["path"] in ("B's line to its grasp", "B's line to the turn") for c in G.PLANNER]
    both = {}
    for r in old:
        if r["path"] == "carry":                                                    # stored: the smaller of both grip depths, at 37 postures; the view here has many more postures, so it can only be smaller
            both.setdefault((r["plan"], r["op"]), []).append(r)
    carry = [L[0]["stored_mm"][c] - min(x["planner_view_mm"][c] for x in L) for L in both.values() for c in G.PLANNER]
    out = {"what": "result of gap_check.py against the numbers of 2026-12-24", "result_fingerprint": body["fingerprint"], "compared": n, "numbers_compared": sum(n.values()), "differences": bad,
           "planner_view_against_the_values_stored_in_the_plans_mm": {"compared": len(diff), "largest_difference": round(max(diff), 6), "carries_compared": len(carry), "stored_value_smaller_than_the_finer_view_by_at_most": round(max(0.0, -min(carry)), 6),
                                                                     "stored_value_larger_by_at_most": round(max(carry), 3)},
           "paths_not_measured_then": {p: {"paths": sum(r["path"] == p for r in rows), "smallest_mm": min(r["nearest"]["mm"] for r in rows if r["path"] == p and r["word"] != C.NOT)} for p in sorted({r["path"] for r in rows if r["new"]})}}
    C.T.write_new(a.out, json.dumps(out, indent=1) + "\n")
    print(json.dumps({**out, "differences": bad[:20]}, indent=1))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
