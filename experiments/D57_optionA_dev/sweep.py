"""D57 parameter sweeps on block A1S (UNSCORED, PROPOSAL; offline, pure JSON; no MuJoCo). Revision 1, review M1:
the A4 sweep is pre-stated (DECISION_TABLE.md section 4) and its stop-after must include an in-scope turn.

  stops   per-seed stop-after for the A4 sweep, from the compiled base plans (launched by run_candidate.sh as the
          job stops_a4<scope>, after compile_base):
            python -B sweep.py stops --plans DIR --scope x_only|all --seeds 29881,... --out FILE.json --txt FILE.txt
          K(seed) = the number of handoffs before the plan's first in-scope turn, so `--stop-after K` stops before
          handoff K+1 and that turn runs. In scope (plan reading, INFERENCE about the hook's FK-based choice):
          x_only: A's grasp is n+x or n-x (A's approach along world x); all: any turn. A seed without an in-scope
          turn is left out and recorded. Fewer than MIN_SEEDS seeds left: UNDECIDABLE, exit 3 (the launcher stops
          and A4 is not tried; kept).
  select  the pre-stated selection among the six cells' dev_eval results:
            python -B sweep.py select --candidate A1|A4 --evals eval_1.json ... [--out FILE]
          A1: cells whose S1-S5 PASS; lowest A1-1 mean. A4: cells whose S1-S5 PASS, with a squared turn (A4-0
          decided) and A4-4 PASS; lowest A4-1 max pre-turn residual. Ties: lower f_hold_n, then lower excess_mm.
          No qualifying cell: verdict "STOP" (the candidate stops there; kept), exit 3.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev_seeds as DS  # noqa: E402

MIN_SEEDS = 4
GRID = {"f_hold_n": (4.0, 8.0, 16.0), "excess_mm": (0.5, 1.0)}
COMMON = ("S1", "S2", "S3", "S4", "S5")


def in_scope(op: dict, scope: str) -> bool:
    if op.get("op") != "turn":
        return False
    if scope == "all":
        return True
    parts = str(op.get("A_gid", "")).split(":")
    return len(parts) > 1 and parts[1] in ("n+x", "n-x")


def stop_after_for(ops: list, scope: str) -> int | None:
    """Handoffs before the first in-scope turn (seq_tour counts every op that is not a turn or a carry)."""
    k = 0
    for o in ops:
        if in_scope(o, scope):
            return k
        if o["op"] not in ("turn", "carry"):
            k += 1
    return None


def stops(plans: str, scope: str, seeds: list) -> dict:
    kept, excluded = {}, []
    for s in seeds:
        DS.check_seed(s, "A1S")
        ops = json.loads((Path(plans) / f"seq_{DS.draw_for(s)}.json").read_text(encoding="utf-8"))["ops"]
        k = stop_after_for(ops, scope)
        if k is None:
            excluded.append(s)
        else:
            kept[s] = k
    return {"scope": scope, "stops": kept, "excluded_no_in_scope_turn": excluded,
            "verdict": "OK" if len(kept) >= MIN_SEEDS else "UNDECIDABLE", "min_seeds": MIN_SEEDS,
            "note": "D57 A4 sweep stops (PROPOSAL); plan reading only, no MuJoCo"}


def _status(ev: dict, prefix: str):
    return next((r["status"] for r in ev["rules"] if r["rule"].startswith(prefix)), None)


def _detail(ev: dict, prefix: str) -> dict:
    return next((r["detail"] for r in ev["rules"] if r["rule"].startswith(prefix)), {}) or {}


def select(candidate: str, evals: list) -> dict:
    rows = []
    for path, ev in evals:
        cfg = ev.get("cfg") or {}
        if ev.get("candidate") != candidate or "f_hold_n" not in cfg or "excess_mm" not in cfg:
            raise SystemExit(f"REFUSED: {path} is not a {candidate} evaluation with a recorded cfg")
        if any(DS.block_of(s) != "A1S" for s in ev.get("seeds", [])):
            raise SystemExit(f"REFUSED: {path} has seeds outside A1S")
        why = [p for p in COMMON if _status(ev, p) != "PASS"]
        if candidate == "A1":
            metric = _detail(ev, "A1-1").get("mean")
            if metric is None:
                why.append("A1-1 undecided")
        else:
            if _status(ev, "A4-0") is not None:
                why.append("A4-0 no squared turn")
            if _status(ev, "A4-4") != "PASS":
                why.append("A4-4 not PASS")
            metric = _detail(ev, "A4-1").get("max_r0_deg")
            if metric is None:
                why.append("A4-1 metric missing")
        rows.append({"eval": str(path), "f_hold_n": float(cfg["f_hold_n"]), "excess_mm": float(cfg["excess_mm"]),
                     "qcage": cfg.get("qcage"), "metric": metric, "excluded": why})
    ok = [r for r in rows if not r["excluded"]]
    best = min(ok, key=lambda r: (r["metric"], r["f_hold_n"], r["excess_mm"])) if ok else None
    return {"candidate": candidate, "cells": rows, "selected": best, "verdict": "SELECTED" if best else "STOP",
            "rule": "DECISION_TABLE.md section 4 (pre-stated): lowest metric among qualifying cells; ties lower "
                    "f_hold_n, then lower excess_mm"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("stops")
    st.add_argument("--plans", required=True)
    st.add_argument("--scope", required=True, choices=["x_only", "all"])
    st.add_argument("--seeds", required=True)
    st.add_argument("--out", required=True)
    st.add_argument("--txt", required=True, help="'seed K' lines for run_candidate.sh")
    se = sub.add_parser("select")
    se.add_argument("--candidate", required=True, choices=["A1", "A4"])
    se.add_argument("--evals", required=True, nargs="+")
    se.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "stops":
        res = stops(a.plans, a.scope, [int(x) for x in a.seeds.split(",") if x.strip()])
        Path(a.out).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
        Path(a.txt).write_text("".join(f"{s} {k}\n" for s, k in res["stops"].items()), encoding="utf-8")
        print("SWEEP_STOPS", a.scope, json.dumps(res["stops"]), "excluded", res["excluded_no_in_scope_turn"],
              res["verdict"])
        return 0 if res["verdict"] == "OK" else 3
    res = select(a.candidate, [(p, json.loads(Path(p).read_text(encoding="utf-8"))) for p in a.evals])
    txt = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(txt + "\n", encoding="utf-8")
    print(txt)
    return 0 if res["selected"] else 3


if __name__ == "__main__":
    sys.exit(main())
