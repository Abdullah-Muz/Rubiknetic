"""D28 step 3b (P-179; UNSCORED; static): compile many random 6-move sequences (planner over run edges + the first 8
unrun edges of coverage_coax_L6.json, then compile.py) to measure how often the motion compile fails after the graph
plan succeeds, and which operations fail.

Usage (WSL): python compile_batch.py [--n 100] [--seed0 178000] [--workers 12] [--keep DIR]
Sequence seeds as feasibility.json / coverage (offline planning draws, not simulation seeds).

Options added for the G4 pre-freeze pilot (P-183 D10, P-184 (1)/(5)); the defaults reproduce the P-179 3b run:
  --exclude-ranks 5,6   drop these 1-indexed greedy ranks (of the first k) from the allowed set
  --seeds 528145,...    explicit sequence draws (random_scramble seeds) instead of seed0 + j, j < n
  --allowed-tag k8-x56  string written to each plan's meta["allowed"] (default "k8", as before)
  --note TEXT           meta note of the per-sequence plans and the summary (defaults as before)
  --out PATH            summary JSON (default results/compile_batch_k{k}_L{length}.json)
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import compile as CP
import planner as PL
from rubiknetic.cube_logic.scramble import random_scramble

HERE = Path(__file__).resolve().parent
W = {}
SEQ_NOTE = "compile_batch; static; P-179 3b"
SUMMARY_NOTE = "static kinematics; UNSCORED; P-179 3b"


def greedy_edges(k: int, exclude_ranks=()) -> set:
    """Greedy ranks 1..k (1-indexed) of coverage_coax_L6.json's greedy_order, minus `exclude_ranks`, as edge tuples."""
    cov = json.loads((HERE / "results" / "coverage_coax_L6.json").read_text(encoding="utf-8"))
    ex = set(exclude_ranks)
    return {tuple(int(x) if x.isdigit() else x for x in e) for r, (e, _) in enumerate(cov["greedy_order"][:k], 1)
            if r not in ex}


def allowed_set(k: int, exclude_ranks=()) -> set:
    return PL.run_edges() | greedy_edges(k, exclude_ranks)


def _init(k, exclude_ranks=()):
    W["B"], W["G"], W["start"] = PL.load("coax")
    W["RUN"] = PL.run_edges()
    W["allow"] = W["RUN"] | greedy_edges(k, exclude_ranks)
    W["C"] = CP.Compiler()


def _one(args):
    try:
        return _one_inner(args)
    except Exception as ex:                       # record, do not kill the batch
        import traceback
        return {"j": args[0], "moves": " ".join(map(str, random_scramble(args[1], args[2]))),
                "fail": {"kind": "harness", "why": repr(ex), "tb": traceback.format_exc()[-800:]}, "s": 0.0}


def _one_inner(args):
    j, L, seed, keep, tag, note = args
    t = time.perf_counter()
    mv = random_scramble(L, seed)
    moves = " ".join(map(str, mv))
    p = PL.plan(W["B"], W["G"], W["start"], mv, allowed=W["allow"])
    if p is None:
        return {"j": j, "moves": moves, "fail": {"kind": "graph"}, "s": time.perf_counter() - t}
    c = W["C"].compile(p["steps"])
    rec = {"j": j, "moves": moves, "cost": p["cost"], "n_ops": len(c["ops"]), "fail": c["fail"],
           "unrun_edges": [list(map(str, s["edge"])) for s in p["steps"] if s["edge"] not in W["RUN"]],
           "min_pose_clear_m": _min_pose(c["ops"]), "search": c.get("search"),
           "branches": [o["plan"].get("branch") for o in c["ops"] if "branch" in o["plan"]],
           "s": round(time.perf_counter() - t, 1)}
    if keep:
        out = {"meta": {"moves": moves, "allowed": tag, "seed": seed, "note": note},
               "plan_cost": p["cost"], "steps": p["steps"], "unrun_edges": rec["unrun_edges"], **c}
        Path(keep).mkdir(parents=True, exist_ok=True)
        (Path(keep) / f"seq_{seed}.json").write_text(json.dumps(out, default=float), encoding="utf-8")
    return rec


def _min_pose(ops):
    """Smallest recorded clearance of the pose checks (B receive lines, +x turn lines, turn sweeps), per class."""
    vals = {}
    for o in ops:
        p = o["plan"]
        for d_ in (p.get("line_min") or {}).values():
            for c_, v in d_.items():
                vals[c_] = min(vals.get(c_, 1.0), v)
        for c_, v in (p.get("approach_line_min") or {}).items():
            vals[c_] = min(vals.get(c_, 1.0), v)
        tc = p.get("turn_check") or {}
        for v in (tc.get("sweep_min_clear_m") or {}).values():
            vals["sweep_any"] = min(vals.get("sweep_any", 1.0), v)
    return {k: round(v, 5) for k, v in vals.items()}


def _ints(s: str | None) -> list[int]:
    return [int(x) for x in s.split(",") if x.strip()] if s else []


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--length", type=int, default=6)
    ap.add_argument("--seed0", type=int, default=178000)
    ap.add_argument("--seeds", default=None, help="comma-separated explicit draws; overrides --n/--seed0")
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--exclude-ranks", default=None, help="comma-separated 1-indexed greedy ranks to drop")
    ap.add_argument("--allowed-tag", default="k8")
    ap.add_argument("--note", default=None)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--keep", default=str(HERE / "results" / "compiled" / "batch"))
    ap.add_argument("--out", default=None)
    return ap


def main() -> None:
    a = build_parser().parse_args()
    seeds = _ints(a.seeds) or [a.seed0 + j for j in range(a.n)]
    excl = _ints(a.exclude_ranks)
    n = len(seeds)
    t0 = time.time()
    tasks = [(j, a.length, s, a.keep, a.allowed_tag, a.note or SEQ_NOTE) for j, s in enumerate(seeds)]
    with Pool(a.workers, initializer=_init, initargs=(a.k, excl)) as pool:
        recs = []
        for r in pool.imap_unordered(_one, tasks):
            recs.append(r)
            print(r["j"], r["moves"], "FAIL" if r["fail"] else "ok", r["fail"] or "", r.get("cost"), r["s"], flush=True)
    recs.sort(key=lambda r: r["j"])
    fails = [r for r in recs if r["fail"]]
    meta = {"n": n, "length": a.length, "seed0": a.seed0, "k": a.k, "runtime_s": round(time.time() - t0, 1),
            "note": a.note or SUMMARY_NOTE}
    if a.seeds or excl or a.allowed_tag != "k8":         # non-default runs record what they used
        meta.update({"seeds": seeds, "exclude_ranks": excl, "allowed_tag": a.allowed_tag, "workers": a.workers})
        if a.seeds:
            meta.pop("seed0")
    out = {"meta": meta,
           "compiled_ok": n - len(fails),
           "fail_by_kind": dict(Counter((r["fail"]["kind"], r["fail"].get("why")) for r in fails).most_common()),
           "records": recs}
    out["fail_by_kind"] = {f"{k[0]}: {k[1]}": v for k, v in out["fail_by_kind"].items()}
    dst = Path(a.out) if a.out else HERE / "results" / f"compile_batch_k{a.k}_L{a.length}.json"
    dst.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print("COMPILED_OK", out["compiled_ok"], "/", n, out["fail_by_kind"], out["meta"]["runtime_s"], "s")


if __name__ == "__main__":
    main()
