"""D49 backlog 3: S0 offline dry run (UNSCORED; DRAFT; planner only; NO compile, NO simulation).

Builds stage-S plan specs (short random-walk scramble, L_s = 10, stage-aware solver ``policy_for_stage``, D28
planner over the G4 round-2 allowed set), then runs, without any MuJoCo:

  1. ``g6_compile.dry_run`` (the compile driver's ``--dry-run``: re-plans with compile_batch's own allowed set, a stub
     compiler that raises if constructed, D48 CPU / wall estimate);
  2. ``g6_runner.validate_trials`` on a trial list whose plans are not compiled (``plan: null``) - the C4 dry-run
     checks (hashes, draw rule, scramble, plan-spec re-verification, budget, memory gate);
  3. ``g6_exec`` dry run (``load_g6_trials`` + ``dry_run_report``, the runner's ``--dry-run``) on the same trials
     with SYNTHETIC compiled plans (one op per plan step, the D10 op layout; ``g6_pipeline.attach_compile``) written
     to a scratch directory and never committed: the runner refuses uncompiled trials, and a real compile is S1.

The draws are OFFLINE PLANNING ONLY: their scrambles have been seen, so they must never be reused as G6 trial draws
(seed_audit registry row). Usage (WSL, worktree root, PYTHONPATH=src):

  python experiments/D49_g6_offline/s0_dryrun.py --seeds 38000-38009 --offset 900000 \
      --out experiments/D49_g6_offline/s0_dryrun --scratch /tmp/s0_scratch
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_compile as GC  # noqa: E402
import g6_exec as GX  # noqa: E402
import g6_pipeline as PIPE  # noqa: E402
import g6_runner as RN  # noqa: E402
import seed_audit as SA  # noqa: E402

from rubiknetic.g6.stage_solve import policy_for_stage  # noqa: E402

LABEL = "UNSCORED DRAFT (D49 S0): offline planning only; nothing compiled or simulated; draws never to be reused"
L_S = 10


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fake_compile(spec: dict) -> dict:
    """SYNTHETIC compile output (one op per plan step, as the D10 compiled plans lay them out: turn -> {"op": "turn",
    "move"}, handoff to B -> b_receive, to A -> a_receive, reorient -> carry). Only for the runner dry run."""
    ops = []
    for s in spec["steps"]:
        if s["kind"] == "turn":
            ops.append({"op": "turn", "move": s["move"]})
        elif s["kind"] == "handoff":
            ops.append({"op": "b_receive" if s["edge"][1] == "A" else "a_receive"})
        else:
            ops.append({"op": "carry"})
    return {"ops": ops, "fail": None, "search": {"expansions": 0, "dead_ends": 0, "note": "SYNTHETIC (no compiler)"}}


def build_specs(seeds: list[int], offset: int, out: Path) -> list[Path]:
    rule = PIPE.DrawRule("random_moves", offset, L_S)
    pol = policy_for_stage("random_moves", L_S)
    planner = PIPE.Planner()
    paths = []
    (out / "specs").mkdir(parents=True, exist_ok=True)
    for s in seeds:
        p = out / "specs" / f"spec_{rule.draw_seed(s)}.json"
        if p.exists():
            raise SystemExit(f"refused: {p} exists (never overwritten)")
        spec = PIPE.build_plan_spec(s, rule, planner=planner, stage_policy=pol)
        spec["g6"]["label"] = LABEL
        probs = PIPE.verify_plan_spec(spec, planner=planner)
        if probs:
            raise SystemExit(f"spec for seed {s} fails verification: {probs}")
        p.write_text(json.dumps(spec, indent=1), encoding="utf-8")
        paths.append(p)
    return paths


def trial_list(specs: list[Path], base: Path, plans: dict[str, Path] | None, cfg_over: dict) -> dict:
    trials = []
    for i, sp in enumerate(specs):
        spec = json.loads(sp.read_text(encoding="utf-8"))
        g = spec["g6"]
        plan = plans.get(sp.name) if plans else None
        trials.append({"exp": "S0dry", "tid": f"s0_{g['trial_seed']}", "seed": g["trial_seed"],
                       "hold": "c1" if g["trial_seed"] % 2 == 0 else "straddle", "scored": False,
                       "draw_rule": g["draw_rule"], "draw_seed": g["draw_seed"], "r": g.get("r", 0),
                       "scramble": {"cubie": g["scramble"]["cubie"], "moves": g["scramble"]["moves"]},
                       "solution": g["solution"], "plan_spec": sp.relative_to(base).as_posix(),
                       "plan_spec_sha256": _sha(sp), "plan": None if plan is None else plan.relative_to(base).as_posix(),
                       "plan_sha256": None if plan is None else _sha(plan)})
    seeds = [t["seed"] for t in trials]
    cfg = {"min_free_mem_gb": 4.0, "min_free_disk_gb": 5.0, "void_policy": "fail",
           "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},
           "seed_ranges": [[min(seeds), max(seeds)]], "workers": 1, "compute_cap_h": 60.0,
           "per_solve_wall_cap_h": 12.0, "seed_guard": "runner_seeds", "retry_max_tour": GX.RETRY_MAX_TOUR_IN_FORCE}
    cfg.update(cfg_over)
    return {"mode": "smoke", "label": LABEL, "config": cfg, "skipped_draws": [], "trials": trials}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seeds", required=True, help="trial seed range a-b (synthetic; never simulated)")
    ap.add_argument("--offset", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scratch", type=Path, required=True, help="where the SYNTHETIC compiled plans go (not git)")
    ap.add_argument("--workers", type=int, default=3, help="compile workers for the estimate")
    a = ap.parse_args(argv)
    lo, hi = (int(v) for v in a.seeds.split("-"))
    seeds = list(range(lo, hi + 1))
    blk = SA.Block(lo, hi, a.offset, 1000, 0)
    reg = [e for e in SA.REGISTRY if (e.lo <= hi and lo <= e.hi) or (e.lo <= blk.draw_span()[1] and
                                                                     blk.draw_span()[0] <= e.hi)]
    if reg and not all("S0 offline" in e.use for e in reg):
        raise SystemExit(f"refused: block touches registry rows {reg}")
    t0 = time.perf_counter()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    specs = build_specs(seeds, a.offset, out)
    t_specs = time.perf_counter() - t0
    base = GX.REPO
    # 1. compile driver dry run
    tasks = [GC.task_from_spec(json.loads(p.read_text(encoding="utf-8")), j, None, spec_path=str(p),
                               spec_sha256=_sha(p)) for j, p in enumerate(specs)]
    crep = GC.dry_run(tasks, a.workers, [json.loads(p.read_text(encoding="utf-8")) for p in specs])
    # 2. runner skeleton dry run, uncompiled
    doc_u = trial_list(specs, base, None, {})
    vrep = RN.validate_trials(doc_u, base=base, replan=True)
    # 3. g6_exec dry run with SYNTHETIC compiled plans (scratch, base = a mirror of the spec paths)
    a.scratch.mkdir(parents=True, exist_ok=True)
    mirror = a.scratch / "base"
    plans = {}
    sm = []
    for p in specs:
        rel = p.relative_to(base)
        q = mirror / rel
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_bytes(p.read_bytes())
        sm.append(q)
        spec = json.loads(p.read_text(encoding="utf-8"))
        cp = mirror / "synthetic_compiled" / f"seq_{spec['g6']['draw_seed']}.json"
        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps(PIPE.attach_compile(spec, fake_compile(spec))), encoding="utf-8")
        plans[q.name] = cp
    doc_c = trial_list(sm, mirror, plans, {})
    try:
        doc, info = GX.load_g6_trials(doc_c, base=mirror)
        xrep = GX.dry_run_report(doc, info, None)
    except GX.Refusal as e:
        xrep = {"refused": str(e)}
    rows = []
    for p, r in zip(specs, crep["plans"]):
        g = json.loads(p.read_text(encoding="utf-8"))["g6"]
        so = g["solver"]
        est = next(t["estimate"] for t in vrep["trials"] if t["tid"] == f"s0_{g['trial_seed']}")
        rows.append({"trial_seed": g["trial_seed"], "draw": g["draw_seed"], "scramble": g["scramble"]["moves"],
                     "solution": g["solution"], "solution_length": so["length"], "reproducible": so["reproducible"],
                     "solver_status": so["reason"], "counts": g["counts"], "compile_dry_run_ops": r.get("n_ops"),
                     "spec_steps_equal_round2_replan": r.get("spec_steps_equal"),
                     "compile_cpu_min": crep["estimate"]["cpu_min_per_plan"][rows.__len__()],
                     "sim_s": est["sim_s"], "wall_h": est["wall_h"], "peak_rss_mib": est["peak_rss_mib"],
                     "disk_mb": est["disk_mb"]})
    summary = {"label": LABEL, "date": time.strftime("%Y-%m-%d"), "block": {"trial_seeds": [lo, hi],
               "draw_rule": asdict(PIPE.DrawRule("random_moves", a.offset, L_S)), "draws": [lo + a.offset, hi + a.offset]},
               "stage": {"L_s": L_S, "policy": policy_for_stage("random_moves", L_S).to_record()},
               "pipeline_s": round(t_specs, 1), "per_solve": rows,
               "compile_dry_run": {k: crep[k] for k in ("semantics", "estimate", "problems", "compile_batch_sha256",
                                                        "compile_batch_sha256_expected")},
               "runner_skeleton_dry_run": {k: vrep[k] for k in ("ok", "problems", "warnings", "totals")},
               "runner_exec_dry_run": xrep,
               "notes": ["runner skeleton: plans are uncompiled (plan null); ok=True means no problem other than that",
                         "runner exec dry run used SYNTHETIC compiled plans (one op per step) in a scratch folder; "
                         "the real compile (S1) may add or change ops",
                         "estimates are INFERENCE from the D48 / D10 budget model (sim s per op kind, RTF quiet 0.0837 "
                         "/ busy 0.057, RSS 513 MiB + 0.27-0.50 MiB per sim s)"]}
    sp = out / "summary.json"
    if sp.exists():
        raise SystemExit(f"refused: {sp} exists")
    sp.write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    tl = out / "trials_uncompiled.json"
    tl.write_text(json.dumps(doc_u, indent=1), encoding="utf-8")
    print(json.dumps({"specs": len(specs), "pipeline_s": summary["pipeline_s"],
                      "ops": [r["compile_dry_run_ops"] for r in rows],
                      "compile": crep["estimate"], "skeleton_problems": vrep["problems"],
                      "exec": {k: xrep.get(k) for k in ("totals", "compute_cap_h", "seed_guard", "refused")}},
                     indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
