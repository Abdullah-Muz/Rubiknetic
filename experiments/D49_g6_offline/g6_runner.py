"""D49 C4: G6 runner mode -- trial-list schema, dry-run validation and per-solve budget estimates (UNSCORED; DRAFT
PROPOSAL). Nothing here starts a tour, a worker or a simulation; the execution path (start / resume bookkeeping,
worker hand-off, records, ledger) is ``g6_exec.py``, which calls ``validate_trials`` and the budget model below.

UNTESTED AGAINST REAL SIMULATION: the schema and checks below have only been exercised on synthetic trial lists and
plan specs built offline by g6_pipeline.py and on D10-based fixtures (g6_fake_executor.py). The hand-off semantics
(seed guard C6, retry budget C7) are PROPOSALs documented in g6_exec.py; see README §8 and §11.

The G4 runner (``experiments/E9_scored_g4/run.py``, G4-frozen) is imported READ-ONLY for its taxonomy, holds, config
keys and the free-memory reader / check; it is not modified and none of its run logic is called.

G6 TRIALS FILE (JSON, PROPOSAL):
  {"mode": "smoke" | "scored",
   "config": {<G4 CONFIG_REQUIRED keys>, "compute_cap_h": float > 0, "per_solve_wall_cap_h": float > 0,
              "workers": int >= 1 (scored: 1 until the D-1 throughput probe decides otherwise)},
   "skipped_draws": [{"draw_seed", "reason"}],      # e.g. compile failure -> next alternative / next r
   "trials": [{"exp", "tid", "seed", "hold", "scored", "draw_rule": {kind, offset, length, step}, "draw_seed", "r",
               "scramble": {"cubie": {...}, "moves": str | null},   # as recorded in the plan spec
               "solution": str,
               "plan_spec": repo-relative path, "plan_spec_sha256": sha256 of the file bytes,
               "plan": repo-relative path of the COMPILED plan or null, "plan_sha256": str or null}]}

Dry-run checks per trial: fields; unique tid / seed / draw; hold = DECLARED_HOLD (scored: problem; smoke: warning;
review R7); seed in config seed_ranges; draw = rule(seed, r); draw not
in a known-used range (scored: problem; smoke: warning); scramble recomputed from the draw rule; plan spec present,
hash-matched and re-verified (g6_pipeline.verify_plan_spec); compiled plan (if any) hash-matched with turn ops equal
to the solution, and "scramble o plan = identity" re-checked with the independent oracle (cubie AND geometric models)
on the compiled plan's own turn ops. Per solve: simulated time, wall time, peak RSS and disk estimated from the plan's
op counts (``estimate_solve``); totals checked against compute_cap_h and the memory gate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import d49_readonly as RO  # noqa: E402
import g6_pipeline as PIPE, g6_camera_start as CS  # noqa: E401,E402

from rubiknetic.cube_logic import SOLVED, parse  # noqa: E402
from rubiknetic.g6.cube import cubie_from_record, geometric_after  # noqa: E402

R4 = RO.g4_runner()
TRIAL_FIELDS = ("exp", "tid", "seed", "hold", "scored", "draw_rule", "draw_seed", "r", "scramble", "solution",
                "plan_spec", "plan_spec_sha256", "plan", "plan_sha256")
CONFIG_REQUIRED = tuple(R4.CONFIG_REQUIRED) + ("compute_cap_h", "per_solve_wall_cap_h")
DECLARED_HOLD = "c1"     # G4 option B, P-211 (a): one declared hold for every solve, c1 (draft v2 §3.2); was seed parity; R7

# ---- budget model (FACT inputs with source; the model itself is an INFERENCE / ASSUMPTION) -------------------------
# Mean simulated seconds per executed op kind, from the D10 records' phase sim_s (per_kind_sim_seconds() recomputes
# them; tests check these copies): A->B 511.8 s / 34, B->A 760.8 / 30, carry 198.9 / 22, turn 671.9 / 24, t0 3.0 / 6;
# plus the pre-t0 settle (sim_time_s minus the phase sum), 6.9 s per tour.
SIM_S_PER_OP = {"a_to_b": 15.05, "b_to_a": 25.36, "carry": 9.04, "turn": 28.0, "t0": 0.5}
PRE_T0_SIM_S = 6.9
RTF = {"quiet": 0.0837, "busy": 0.057}            # D48 §1.2 (D10 tours alone; ASSUMPTION: constant over a solve)
RSS_BASE_MIB = 513.0                              # D44 fit (FACT); slope after F1/F2 0.27 (D44) - 0.50 (D48 §1.4) MiB/s
RSS_SLOPE_MIB_PER_SIM_S = {"d44": 0.27, "d48_high": 0.50}
DISK_MB_PER_SIM_S = 0.047                         # D48 §1.1: 47 KB per simulated s
MEM_FLOOR_GB = 2.0                                # P-193 floor quoted in D48 §1.3


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def plan_op_counts(steps: list[dict]) -> dict:
    """Executed op counts of a planned solve: handoff steps split by direction (edge[1] = holder), reorients = carries,
    turns, and the t0."""
    c = {"a_to_b": 0, "b_to_a": 0, "carry": 0, "turn": 0, "t0": 1}
    for s in steps:
        k = s.get("kind")
        if k == "handoff":
            c["a_to_b" if s["edge"][1] == "A" else "b_to_a"] += 1
        elif k == "reorient":
            c["carry"] += 1
        elif k == "turn":
            c["turn"] += 1
    return c


def estimate_solve(counts: dict) -> dict:
    """INFERENCE: simulated s, wall h (quiet / busy host), peak RSS MiB (two slopes) and disk MB of one full attempt."""
    sim = PRE_T0_SIM_S + sum(SIM_S_PER_OP[k] * counts.get(k, 0) for k in SIM_S_PER_OP)
    return {"ops": sum(counts.values()), "sim_s": round(sim, 1),
            "wall_h": {k: round(sim / v / 3600, 2) for k, v in RTF.items()},
            "peak_rss_mib": {k: round(RSS_BASE_MIB + v * sim) for k, v in RSS_SLOPE_MIB_PER_SIM_S.items()},
            "disk_mb": round(DISK_MB_PER_SIM_S * sim, 1)}


def per_kind_sim_seconds(records: list[dict]) -> dict:
    """Recompute SIM_S_PER_OP and PRE_T0_SIM_S from executor records (phase sim_s attributed to ops)."""
    import g6_verdict as V
    tot, cnt, pre = {}, {}, []
    for rec in records:
        pm, _ = V.phase_ops(rec)
        kinds = V.C.op_kinds(rec)
        s = 0.0
        for name, i in pm.items():
            v = (rec["phases"][name] or {}).get("sim_s", 0.0)
            s += v
            if i is None:
                continue
            k = "t0" if i == V.T0 else V.OP_KIND[kinds[i]]
            tot[k] = tot.get(k, 0.0) + v
        for i in V.executed_ops(rec):
            k = V.OP_KIND[kinds[i]]
            cnt[k] = cnt.get(k, 0) + 1
        cnt["t0"] = cnt.get("t0", 0) + 1
        pre.append(rec["sim_time_s"] - s)
    return {"per_op": {k: tot[k] / cnt[k] for k in tot}, "pre_t0": sum(pre) / len(pre)}


def memory_gate(peak_rss_mib: float, workers: int, min_free_mem_gb: float | None) -> list[str]:
    """PROPOSAL (D48 §1.3): need >= workers x peak RSS + 2.0 GB floor of free memory at a solve start."""
    need = workers * peak_rss_mib / 1024 + MEM_FLOOR_GB
    if min_free_mem_gb is None:
        return [f"min_free_mem_gb not set (estimate needs >= {need:.2f} GB)"]
    if min_free_mem_gb < need:
        return [f"min_free_mem_gb {min_free_mem_gb} < estimated need {need:.2f} GB ({workers} x "
                f"{peak_rss_mib:.0f} MiB + {MEM_FLOOR_GB} GB floor)"]
    return []


# --------------------------------------------------------------------------------------------------------- dry run
def validate_trials(doc: dict, base: Path = RO.REPO, planner=None, replan: bool = False) -> dict:
    problems, warnings, per = [], [], []
    if not isinstance(doc, dict) or doc.get("mode") not in ("smoke", "scored"):
        return {"ok": False, "problems": ["trials file: mode must be smoke or scored"], "warnings": [], "trials": []}
    scored = doc["mode"] == "scored"
    cfg = doc.get("config") or {}
    for k in CONFIG_REQUIRED:
        if k not in cfg:
            problems.append(f"config.{k} missing")
    workers = cfg.get("workers", 1)
    if scored and workers != 1:
        problems.append(f"scored mode needs workers = 1 (got {workers}; G4 D11 until D-1 decides)")
    ranges = cfg.get("seed_ranges") or []
    trials = doc.get("trials")
    if not isinstance(trials, list) or not trials:
        return {"ok": False, "problems": problems + ["no trials"], "warnings": warnings, "trials": []}
    seen = {"tid": set(), "seed": set(), "draw_seed": set()}
    total_wall = {k: 0.0 for k in RTF}
    max_rss = 0.0
    for t in trials:
        tid = t.get("tid") if isinstance(t, dict) else None
        try:
            r = _check_trial(t, tid, doc, scored, ranges, seen, warnings, base, planner, replan, cfg)
        except Exception as e:  # noqa: BLE001 -- D53 F-2: a malformed trial / spec / plan is a problem, never a crash
            r = {"tid": tid, "problems": [f"malformed trial, plan spec or plan ({type(e).__name__}: {e})"]}
        per.append(r)
        problems += [f"{tid}: {x}" for x in r["problems"]]
        est = r.get("estimate")
        if est is not None:
            for k in RTF:
                total_wall[k] += est["wall_h"][k]
            max_rss = max(max_rss, est["peak_rss_mib"]["d48_high"])
    cap = cfg.get("compute_cap_h")
    if cap is not None and total_wall["busy"] > cap:
        problems.append(f"estimated total wall {total_wall['busy']:.1f} h (busy host, every attempt to completion) > "
                        f"compute_cap_h {cap}")
    if max_rss:
        problems += memory_gate(max_rss, workers, cfg.get("min_free_mem_gb"))
    return {"ok": not problems, "problems": problems, "warnings": warnings, "trials": per,
            "totals": {"wall_h": {k: round(v, 1) for k, v in total_wall.items()}, "max_peak_rss_mib": max_rss,
                       "label": "INFERENCE: D48 budget model; untested at solve length"}}


def _hashable(x):
    return json.dumps(x, sort_keys=True, default=str) if isinstance(x, (dict, list)) else x


def _check_trial(t, tid, doc: dict, scored: bool, ranges, seen: dict, warnings: list, base: Path, planner,
                 replan: bool, cfg: dict) -> dict:
    """The dry-run checks of one trial: {"tid", "problems", "plan", "estimate"} (validate_trials catches any exception
    raised here and reports it as a problem of that trial, D53 F-2)."""
    tp: list[str] = []
    missing = [f for f in TRIAL_FIELDS if not isinstance(t, dict) or f not in t]
    if missing:
        return {"tid": tid, "problems": [f"fields missing {missing}"]}
    for f in seen:
        v = _hashable(t[f])
        if v in seen[f]:
            tp.append(f"duplicate {f} {t[f]}")
        seen[f].add(v)
    seed_ok = isinstance(t["seed"], int) and not isinstance(t["seed"], bool)
    if not seed_ok:
        tp.append(f"seed {t['seed']!r} is not an integer")
    if t["hold"] not in R4.HOLDS:
        tp.append(f"hold {t['hold']} not in {R4.HOLDS}")
    elif t["hold"] != DECLARED_HOLD:
        msg = f"hold {t['hold']} != {DECLARED_HOLD} (declared hold, R7)"
        (tp if scored else warnings).append(msg if scored else f"{tid}: {msg}")
    if t["scored"] is not scored:
        tp.append(f"scored flag {t['scored']} != mode {doc['mode']}")
    if seed_ok and not any(lo <= t["seed"] <= hi for lo, hi in ranges):
        tp.append(f"seed {t['seed']} outside config seed_ranges {ranges}")
    if not seed_ok:
        return {"tid": tid, "problems": tp}
    try:
        rule = PIPE.DrawRule(**t["draw_rule"])
        draw = rule.draw_seed(t["seed"], t["r"])
    except (TypeError, ValueError) as e:
        return {"tid": tid, "problems": tp + [f"draw rule invalid: {e}"]}
    if draw != t["draw_seed"]:
        tp.append(f"draw_seed {t['draw_seed']} != rule value {draw}")
    for c in PIPE.draw_collisions([t["draw_seed"]], trial_seed=t["seed"]):   # D53 F-1: own G6 block rows exempt
        (tp if scored else warnings).append(f"{tid}: {c}" if not scored else c)
    sc = PIPE.make_scramble(rule, draw)
    if sc["cubie"] != (t["scramble"] or {}).get("cubie"):
        tp.append("scramble != state recomputed from the draw rule")
    x = cubie_from_record(sc["cubie"])
    if CS.is_camera(doc):   # D2 (draft v3.1): nothing that depends on the reading is checked here, so nothing can drop out of N
        return {"tid": tid, "problems": tp + CS.registration_problems(t, doc), "plan": "made from the camera reading",
                "estimate": estimate_solve(CS.PLANNING_COUNTS[rule.kind])}
    # plan spec
    est = None
    sp = base / t["plan_spec"]
    if not sp.is_file():
        tp.append(f"plan spec {t['plan_spec']} missing")
    else:
        if _sha_file(sp) != t["plan_spec_sha256"]:
            tp.append("plan spec sha256 mismatch")
        spec = json.loads(sp.read_text(encoding="utf-8"))
        tp += [f"plan spec: {p}" for p in PIPE.verify_plan_spec(spec, planner=planner, replan=replan)]
        g = spec.get("g6") or {}
        if g.get("solution") != t["solution"] or g.get("draw_seed") != t["draw_seed"]:
            tp.append("plan spec solution / draw != trial")
        if "steps" in spec:
            est = estimate_solve(plan_op_counts(spec["steps"]))
    # compiled plan
    if t["plan"] is None:
        tp_note = "not compiled (a real run would refuse this trial)"
    else:
        tp_note = "compiled"
        pp = base / t["plan"]
        if not pp.is_file():
            tp.append(f"compiled plan {t['plan']} missing")
        else:
            if _sha_file(pp) != t["plan_sha256"]:
                tp.append("compiled plan sha256 mismatch")
            cp = json.loads(pp.read_text(encoding="utf-8"))
            if cp.get("fail") is not None:
                tp.append(f"compiled plan failed: {cp.get('fail')}")
            tm = PIPE.compiled_turn_moves(cp)
            if (cp.get("meta") or {}).get("moves") != t["solution"] or tm != [str(m) for m in
                                                                               parse(t["solution"])]:
                tp.append("compiled plan moves / turn ops != solution")
            mv = parse(" ".join(tm)) if tm else []
            if x.apply_all(mv) != SOLVED:
                tp.append("scramble o compiled plan turn ops != identity (cubie model)")
            if sc.get("moves") is not None and not geometric_after(sc["moves"]).apply_all(mv).is_solved():
                tp.append("scramble o compiled plan turn ops != identity (geometric model)")
    if est is not None:
        cap = cfg.get("per_solve_wall_cap_h")
        if cap is not None and est["wall_h"]["busy"] > cap:
            tp.append(f"estimated wall {est['wall_h']['busy']} h (busy host) > per_solve_wall_cap_h {cap}")
    return {"tid": tid, "problems": tp, "plan": tp_note, "estimate": est}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 G6 runner skeleton: dry run only")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dry-run")
    d.add_argument("--trials", required=True)
    d.add_argument("--replan", action="store_true")
    sub.add_parser("run")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        print("refused: the execution path is g6_exec.py (real starts refused there until C6/C7 sign-off, S1 and "
              "user approval)", file=sys.stderr)
        return 2
    r = validate_trials(json.loads(Path(a.trials).read_text(encoding="utf-8")), replan=a.replan)
    print(json.dumps(r, indent=1))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
