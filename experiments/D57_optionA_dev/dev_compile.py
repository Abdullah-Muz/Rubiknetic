"""D57 plan-side candidates A3p and A5 (UNSCORED, PROPOSAL; NOT RUN). One process, no pool.

  coverage (offline: planner only, NO compile, NO MuJoCo; minutes):
    python -B dev_compile.py coverage --candidate A5 --variant y2x2 [--n 1000] --out FILE
  compile (MuJoCo through D28 compile.py; about 5 min per plan; one job at a time, launched by run_candidate.sh):
    python -B dev_compile.py compile --candidate off|A3p|A5 [--variant V] [--set pilot|all] --seeds 29875,... --keep DIR

Flag OFF = `--candidate off`: compile_batch._init(8, (5, 6, 8)) and compile_batch._one (its _one_inner inside the
batch's own exception record, revision 1, review m9: one exception no longer kills the whole job), i.e. exactly the
code and the allowed set PR2's plans were compiled with (results/compile_pilot_r2_k8x568.json meta: k 8, exclude_ranks
[5, 6, 8], allowed_tag k8-x568-sg10), in one process instead of a Pool. Nothing in D28 is edited.
A5 (planner exclusion, as P-183 D1 did for edge 5): the same, with named turn edges removed from the allowed set after
_init. Variants (edges FACT: experiments/D51_pr2_rca_t10/tables/turns.csv, `edge` column of the failing turns):
  y2    ("turn", "COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", 2)   s28151 t18 (D2, 2.195 deg); +y half turn
  x2    ("turn", "COAX-p97:n-x:y+y", "COAX-c1:n+x:y+y", 2)   s28157 t8 (L2, 2.263 deg), s28160 t8 (R2, 1.563 deg)
  ym2   ("turn", "COAX-p97:n+y:y+z", "COAX-c1:n-y:y+x", 2)   s28154 t4 (R2, 1.481 deg; the C5 turn); -y half turn
  yy2 = y2 + ym2 (every +-y half turn), y2x2 = y2 + x2, all2 = y2 + ym2 + x2 (every half-turn edge PR2 ran: 14 + 7 +
  10 turns in turns.csv; coverage decides whether half turns stay plannable at all). s28153 t2 is the q = 3 prime
  turn of x2's edge; no variant removes it: A5 cannot address t2.
  Every excluded edge must be in the allowed set (otherwise refused: a typo would be a silent no-op).
A3p (orthogonal receives preferred): D51 a3_coverage.plan_cost with a VARIANTS entry (tie, tienew, max) on the pilot
edge set, or on every D22 coax edge (--set all; static feasibility only, uncompiled and unrun edges), then
compile_batch's Compiler; plan files in compile_batch's layout with meta["allowed"] = "a3p-<set>-<variant>".
Plan draws: dev seed + 500000 (dev_seeds.draw_for). Pre-stated verdicts: DECISION_TABLE.md §3 (coverage_verdict).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
D51 = REPO / "experiments" / "D51_pr2_rca"
sys.path.insert(0, str(HERE))
import dev_seeds as DS  # noqa: E402

PR2_K, PR2_EXCLUDE, PR2_TAG = 8, (5, 6, 8), "k8-x568-sg10"
PILOT_RANKS = (1, 2, 3, 4, 7)                     # = ranks 1..8 minus (5, 6, 8)
A5_EDGES = {"y2": [("turn", "COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", 2)],
            "ym2": [("turn", "COAX-p97:n+y:y+z", "COAX-c1:n-y:y+x", 2)],
            "x2": [("turn", "COAX-p97:n-x:y+y", "COAX-c1:n+x:y+y", 2)]}
A5_EDGES["yy2"] = A5_EDGES["y2"] + A5_EDGES["ym2"]
A5_EDGES["y2x2"] = A5_EDGES["y2"] + A5_EDGES["x2"]
A5_EDGES["all2"] = A5_EDGES["y2"] + A5_EDGES["ym2"] + A5_EDGES["x2"]
A3P_VARIANTS = ("tie", "tienew", "max")
NOTE = "D57 option-A development plan (UNSCORED, PROPOSAL; g4-optionA-dev)"
# pre-stated coverage lines (OPTION_DESIGNS.md §1.2 A3; applied to A5 as well)
COV_PASS_PLANNABLE, COV_FAIL_PLANNABLE = 0.99, 0.95
COV_PASS_DH, COV_FAIL_DH = 1.0, 2.0
COV_PASS_ORTHO = 0.80


def a5_exclusions(variant: str, allowed: set) -> list:
    if variant not in A5_EDGES:
        raise SystemExit(f"REFUSED: A5 variant must be one of {sorted(A5_EDGES)}")
    ex = A5_EDGES[variant]
    missing = [e for e in ex if e not in allowed]
    if missing:
        raise SystemExit(f"REFUSED: A5 edges not in the allowed set (typo or changed graph): {missing}")
    return ex


def coverage_verdict(s: dict, candidate: str) -> str:
    """s: {"plannable_frac", "d_handoffs_mean", "orthogonal_frac" (A3p only)} -> PASS / FAIL / BETWEEN."""
    if s["plannable_frac"] < COV_FAIL_PLANNABLE or s["d_handoffs_mean"] >= COV_FAIL_DH:
        return "FAIL"
    ok = s["plannable_frac"] >= COV_PASS_PLANNABLE and s["d_handoffs_mean"] <= COV_PASS_DH
    if candidate == "A3p":
        ok = ok and s["orthogonal_frac"] >= COV_PASS_ORTHO
    return "PASS" if ok else "BETWEEN"


def compile_failure_verdict(n_fail: int, n: int) -> str:
    """P-183 D6: plan exclusions and compile failures at most 5 % of draws."""
    return "PASS" if n and n_fail / n <= 0.05 else "FAIL"


def _planner_setup():
    sys.path.insert(0, str(D28))
    sys.path.insert(0, str(D51))
    import a3_coverage as A3                       # noqa: E402  (planner only; no MuJoCo)
    B, G, start = A3.PL.load("coax")
    pilot = A3.PL.run_edges() | A3.greedy_ranks(PILOT_RANKS)
    return A3, B, G, start, pilot


def coverage(a) -> dict:
    from rubiknetic.cube_logic.scramble import random_scramble
    A3, B, G, start, pilot = _planner_setup()
    allowed = None if (a.candidate == "A3p" and a.set == "all") else set(pilot)
    if a.candidate == "A5":
        allowed -= set(a5_exclusions(a.variant, allowed))
    H, P, N = A3.VARIANTS["base"] if a.candidate == "A5" else A3.VARIANTS[a.variant]
    rows, t0 = [], time.time()
    for j in range(a.n):
        mv = random_scramble(a.length, a.seed0 + j)
        base = A3.plan_cost(B, G, start, mv, *A3.VARIANTS["base"][:2], pilot)
        p = A3.plan_cost(B, G, start, mv, H, P, allowed, N, pilot)
        r = {"j": j, "base": None if base is None else base["cost"], "cost": None if p is None else p["cost"]}
        if p is not None:
            r.update({k: v for k, v in A3.describe(p, pilot).items() if k in ("receives", "parallel", "orthogonal")})
        rows.append(r)
    ok = [r for r in rows if r["cost"] is not None and r["base"] is not None]
    rec = sum(r["receives"] for r in ok)
    s = {"n": a.n, "plannable_frac": sum(r["cost"] is not None for r in rows) / a.n,
         "d_handoffs_mean": (sum(r["cost"][0] - r["base"][0] for r in ok) / len(ok)) if ok else float("inf"),
         "orthogonal_frac": (sum(r["orthogonal"] for r in ok) / rec) if rec else 0.0}
    out = {"candidate": a.candidate, "variant": a.variant, "set": a.set, "seed0": a.seed0, "length": a.length,
           "summary": s, "verdict": coverage_verdict(s, a.candidate), "runtime_s": round(time.time() - t0, 1),
           "rows": rows, "note": NOTE + "; offline planner only, no MuJoCo"}
    Path(a.out).write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print("COVERAGE", a.candidate, a.variant, json.dumps(s), out["verdict"])
    return out


def compile_plans(a) -> int:
    seeds = [int(x) for x in a.seeds.split(",") if x.strip()]
    for s in seeds:
        DS.check_seed(s)
    keep = Path(a.keep)
    if DS.under_e9(keep, REPO):                      # review m2: equal to or under this worktree's or the main tree's E9
        raise SystemExit(f"REFUSED: --keep {keep} is at or under an experiments/E9_scored_g4 folder")
    sys.path.insert(0, str(D28))
    import compile_batch as CB                       # noqa: E402  (imports D28 compile.py: MuJoCo)
    CB._init(PR2_K, PR2_EXCLUDE)
    tag = PR2_TAG
    if a.candidate == "A5":
        for e in a5_exclusions(a.variant, CB.W["allow"]):
            CB.W["allow"].discard(e)
        tag = f"{PR2_TAG}-a5{a.variant}"
    elif a.candidate == "A3p":
        sys.path.insert(0, str(D51))
        import a3_coverage as A3                     # noqa: E402
        tag = f"a3p-{a.set}-{a.variant}"
    keep.mkdir(parents=True, exist_ok=True)
    recs = []
    for j, s in enumerate(seeds):
        draw = DS.draw_for(s)
        if a.candidate == "A3p":
            recs.append(_compile_a3p(CB, A3, j, draw, keep, tag, a))
        else:
            recs.append(CB._one((j, a.length, draw, str(keep), tag, NOTE)))     # exceptions recorded (m9)
        r = recs[-1]
        print(draw, "FAIL" if r["fail"] else "ok", r["fail"] or "", r.get("cost"), flush=True)
    n_fail = sum(1 for r in recs if r["fail"])
    summ = {"candidate": a.candidate, "variant": a.variant, "set": a.set, "seeds": seeds,
            "draws": [DS.draw_for(s) for s in seeds], "allowed_tag": tag, "compiled_ok": len(recs) - n_fail,
            "p183_d6": compile_failure_verdict(n_fail, len(recs)), "records": recs, "note": NOTE}
    (keep / "dev_compile_summary.json").write_text(json.dumps(summ, indent=1, default=float), encoding="utf-8")
    print("DEV_COMPILE", tag, summ["compiled_ok"], "/", len(recs), summ["p183_d6"])
    return 0 if n_fail == 0 else 1


def _compile_a3p(CB, A3, j, draw, keep, tag, a) -> dict:
    """One A3p plan; an exception is recorded as compile_batch._one records it (review m9)."""
    try:
        return _compile_a3p_inner(CB, A3, j, draw, keep, tag, a)
    except Exception as ex:                          # record, do not kill the job
        import traceback
        return {"j": j, "fail": {"kind": "harness", "why": repr(ex), "tb": traceback.format_exc()[-800:]}, "s": 0.0}


def _compile_a3p_inner(CB, A3, j, draw, keep, tag, a) -> dict:
    from rubiknetic.cube_logic.scramble import random_scramble
    t = time.perf_counter()
    mv = random_scramble(a.length, draw)
    moves = " ".join(map(str, mv))
    H, P, N = A3.VARIANTS[a.variant]
    allowed = None if a.set == "all" else CB.W["allow"]
    p = A3.plan_cost(CB.W["B"], CB.W["G"], CB.W["start"], mv, H, P, allowed, N, CB.W["allow"])
    if p is None:
        return {"j": j, "moves": moves, "fail": {"kind": "graph"}, "s": time.perf_counter() - t}
    c = CB.W["C"].compile(p["steps"])
    d = A3.describe(p, CB.W["allow"])
    rec = {"j": j, "moves": moves, "cost": p["cost"], "n_ops": len(c["ops"]), "fail": c["fail"],
           "parallel": d["parallel"], "receives": d["receives"], "unrun_edges": d["edges_outside_pilot_set"],
           "min_pose_clear_m": CB._min_pose(c["ops"]), "s": round(time.perf_counter() - t, 1)}
    out = {"meta": {"moves": moves, "allowed": tag, "seed": draw, "note": NOTE}, "plan_cost": p["cost"],
           "steps": p["steps"], "unrun_edges": d["edges_outside_pilot_set"], **c}
    (keep / f"seq_{draw}.json").write_text(json.dumps(out, default=float), encoding="utf-8")
    return rec


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("coverage", "compile"):
        p = sub.add_parser(name)
        p.add_argument("--candidate", required=True, choices=["A3p", "A5"] + (["off"] if name == "compile" else []))
        p.add_argument("--variant", default=None)
        p.add_argument("--set", default="pilot", choices=["pilot", "all"])
        p.add_argument("--length", type=int, default=6)
    cov = sub.choices["coverage"]
    cov.add_argument("--n", type=int, default=1000)
    cov.add_argument("--seed0", type=int, default=178000, help="D28's offline planning draws (not simulation seeds)")
    cov.add_argument("--out", required=True)
    cmp_ = sub.choices["compile"]
    cmp_.add_argument("--seeds", required=True, help="comma-separated D57 development seeds (draw = seed + 500000)")
    cmp_.add_argument("--keep", required=True)
    return ap


def check_args(a) -> None:
    if a.candidate == "off" and (a.variant is not None or a.set != "pilot"):
        raise SystemExit("REFUSED: --candidate off takes no --variant / --set")
    if a.candidate == "A5" and (a.variant not in A5_EDGES or a.set != "pilot"):
        raise SystemExit(f"REFUSED: A5 needs --variant {sorted(A5_EDGES)} on the pilot set")
    if a.candidate == "A3p" and a.variant not in A3P_VARIANTS:
        raise SystemExit(f"REFUSED: A3p needs --variant {A3P_VARIANTS}")


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    check_args(a)
    if a.cmd == "coverage":
        return 3 if coverage(a)["verdict"] == "FAIL" else 0     # a FAIL stops run_candidate.sh before any compile
    return compile_plans(a)


if __name__ == "__main__":
    sys.exit(main())
