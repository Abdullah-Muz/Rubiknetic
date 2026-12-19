"""D49 finding 1 follow-up: solution-length distribution of the stage-aware solve (UNSCORED; symbolic only; no MuJoCo).

For each stage: draws ``first .. first + n - 1`` (offline symbolic draws in the D49 range 880000-880999), scramble by
``random_scramble(L_s, draw)`` or ``uniform_random_state(draw)``, solved by ``rubiknetic.g6.stage_solve.stage_solve``
under ``policy_for_stage``; every solution is checked in both cube models (the call raises / flags otherwise). For
comparison the short stages are also solved at the G6 draft's fixed "target 20" setting.

Usage (WSL, worktree root, PYTHONPATH=src):
  python -B experiments/D49_g6_offline/solver_length_probe.py --stage short:8:880100:100 --stage short:10:880200:100 \
      --stage short:12:880300:50 --stage uniform:880400:40 --minimise-short --out experiments/D49_g6_offline/results/x.json
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path

from rubiknetic.cube_logic import SOLVED, invert, random_scramble
from rubiknetic.cube_solve.solver import solve
from rubiknetic.g6.cube import inverse, uniform_random_state
from rubiknetic.g6.stage_solve import LengthSummary, policy_for_stage, stage_solve


def run_stage(spec: str, minimise_short: bool, compare_t20: bool) -> dict:
    parts = spec.split(":")
    if parts[0] == "short":
        L, first, n = int(parts[1]), int(parts[2]), int(parts[3])
        pol = policy_for_stage("random_moves", L, minimise=minimise_short)
    elif parts[0] == "uniform":
        L, first, n = None, int(parts[1]), int(parts[2])
        pol = policy_for_stage("uniform_state")
    else:
        raise SystemExit(f"bad stage {spec!r}")
    summ, summ_target_only, t20 = LengthSummary(), {}, {}
    rows = []
    for j in range(n):
        draw = first + j
        if L is not None:
            mv = random_scramble(L, draw)
            x = SOLVED.apply_all(mv)
            rec = stage_solve(x, pol, scramble_moves=mv)
        else:
            x = uniform_random_state(draw)
            # a move sequence realising X for the geometric check: inverse of the first solution <= 30 (as g6_pipeline)
            r0 = solve(x, max_length=30, timeout_s=30.0)
            mv = invert(r0.moves) if r0.moves is not None else None
            assert mv is not None and SOLVED.apply_all(mv) == x and inverse(x).apply_all(mv) == SOLVED
            rec = stage_solve(x, pol, scramble_moves=mv)
        if rec["status"] == "VERIFICATION_FAILED":
            raise SystemExit(f"verification failed at draw {draw}: {rec['verification']}")
        summ.add(rec)
        first_len = min((a["length"] for a in rec["attempts"] if a["length"] is not None), default=None)
        summ_target_only[first_len] = summ_target_only.get(first_len, 0) + 1
        row = {"draw": draw, "status": rec["status"], "length": rec["length"], "n_attempts": rec["n_attempts"],
               "attempt_lengths": [a["length"] for a in rec["attempts"]],
               "attempt_timed_out": [a["timed_out"] for a in rec["attempts"]],
               "proven_minimal": rec["minimise"]["proven_minimal"], "reproducible": rec["reproducible"],
               "elapsed_s": rec["elapsed_s"], "verified_both_models": None if rec["verification"] is None else rec["verification"]["ok"]}
        if compare_t20 and L is not None:
            r = solve(x, max_length=30, timeout_s=30.0, target_length=20)
            assert x.apply_all(r.moves) == SOLVED
            t20[r.length] = t20.get(r.length, 0) + 1
            row["target20_length"] = r.length
        rows.append(row)
        print(json.dumps(row), flush=True)
    out = {"stage": spec, "policy": pol.to_record(), "summary": summ.to_record(),
           "length_hist_at_policy_target_before_minimise": dict(sorted((k, v) for k, v in summ_target_only.items()
                                                                       if k is not None)),
           "rows": rows}
    if t20:
        out["comparison_fixed_target20_length_hist"] = dict(sorted(t20.items()))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", action="append", required=True)
    ap.add_argument("--minimise-short", action="store_true")
    ap.add_argument("--no-compare-t20", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    if out.exists():
        print(f"refused: {out} exists", file=sys.stderr)
        return 2
    t0 = time.time()
    res = {"meta": {"label": "UNSCORED; D49; symbolic only; no MuJoCo", "argv": sys.argv[1:],
                    "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)),
                    "host": platform.node(), "python": platform.python_version(),
                    "omp_num_threads": os.environ.get("OMP_NUM_THREADS"),
                    "load_avg_start": os.getloadavg()},
           "stages": [run_stage(s, a.minimise_short, not a.no_compare_t20) for s in a.stage]}
    res["meta"]["runtime_s"] = round(time.time() - t0, 1)
    res["meta"]["load_avg_end"] = os.getloadavg()
    res["meta"]["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    for s in res["stages"]:
        print(s["stage"], json.dumps(s["summary"]), s.get("comparison_fixed_target20_length_hist"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
