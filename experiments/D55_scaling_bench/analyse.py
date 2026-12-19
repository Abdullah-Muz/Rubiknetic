"""D55 analysis (UNSCORED; PROTOCOL.md §7): speedup curve, parallel efficiency, recommended worker count under a
memory cap, and G6 calendar arithmetic, from a benchmark run folder written by bench.py. Pure Python (no numpy,
no MuJoCo). Never applied to real benchmark data as of 2026-12-19; tested on synthetic data only.

Usage (WSL): python -B experiments/D55_scaling_bench/analyse.py experiments/D55_scaling_bench/results/run1
             [--mem-available-gb 9] [--floor-gb 2] [--per-process-gb 1.3]
Writes <run>/analysis.json and prints a table.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

# FACT/ASSUMPTION inputs (PROTOCOL.md §7): D48 §1.2-§1.3
SIM_S_SOLVE = 1930.0                 # simulated s per full solve (G6 brief §2.2 via D48), INFERENCE there
H_SOLVE_ALONE_QUIET_D48 = 6.4        # h per solve alone, quiet host (D48 §1.2)
FLOOR_GB = 2.0                       # P-193 min_free_mem_gb floor
PER_PROCESS_GB = 1.3                 # D48 planning value for a full-solve tour process after F1/F2
MEM_AVAILABLE_GB = 9.0               # ASSUMPTION: typical MemAvailable with the other project running (D48 §1.3)
NEAR_BEST = 0.9                      # smallest c within 10 % of the best speedup allowed by memory
D1_MIN_S2 = 1.5                      # D48 D-1: speedup < 1.5 at c = 2 -> stay at c = 1
SIM_TOL_S = 1e-6                     # identical workloads: simulated time must agree to this
SCENARIOS_D48 = {"pessimistic": {2: 1.2, 4: 1.4}, "middle": {2: 1.5, 4: 2.4}, "optimistic": {2: 1.9, 4: 3.5}}
# two-sided 95 % Student t quantiles, df 1..30
T975 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131,
        2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042]


def t975(df: int) -> float:
    return T975[df - 1] if df <= len(T975) else 1.96


def load_entries(run_dir: Path) -> list[dict]:
    """Final result.json of every entry (interrupted attempts, *.interrupted.N, are not read)."""
    out = []
    for f in sorted((run_dir / "runs").glob("r*_c*/result.json")):
        if ".interrupted." in f.parent.name:
            continue
        out.append(json.loads(f.read_text(encoding="utf-8")))
    return out


def worker_rtf(w: dict) -> float | None:
    s, t = w.get("sim_time_s"), w.get("rec_wall_s")
    return s / t if s and t else None


def validate(entries: list[dict]) -> tuple[list[dict], list[dict], float | None]:
    """Valid = status completed, every worker exited 0 with a record (no harness_error), all simulated times equal
    (one workload). Returns (valid, invalid with reasons, the common simulated time)."""
    valid, invalid, sims = [], [], []
    for e in entries:
        why = []
        if e.get("status") != "completed":
            why.append(f"status {e.get('status')}")
        ws = e.get("workers") or []
        if len(ws) != e.get("c"):
            why.append(f"{len(ws)} workers for c = {e.get('c')}")
        for w in ws:
            if w.get("exit_code") != 0 or w.get("harness_error") or w.get("record_error") or worker_rtf(w) is None:
                why.append(f"worker {w.get('i')} invalid")
        if why:
            invalid.append({"entry": e.get("entry"), "reasons": why})
        else:
            valid.append(e)
            sims += [w["sim_time_s"] for w in ws]
    common = None
    if sims:
        ref = sorted(sims)[len(sims) // 2]
        bad = [e for e in valid if any(abs(w["sim_time_s"] - ref) > SIM_TOL_S for w in e["workers"])]
        for e in bad:
            invalid.append({"entry": e["entry"], "reasons": [f"simulated time differs from {ref} (workload changed)"]})
        valid = [e for e in valid if e not in bad]
        common = ref
    return valid, invalid, common


def aggregate(e: dict) -> float:
    return sum(worker_rtf(w) for w in e["workers"])


def geo_stats(xs: list[float]) -> dict:
    """Geometric mean, min-max and a t-based 95 % interval on the log scale (needs n >= 2; very wide at n = 2)."""
    n = len(xs)
    lx = [math.log(x) for x in xs]
    m = sum(lx) / n
    out = {"n": n, "point": math.exp(m), "min": min(xs), "max": max(xs), "values": xs}
    if n >= 2:
        sd = math.sqrt(sum((v - m) ** 2 for v in lx) / (n - 1))
        h = t975(n - 1) * sd / math.sqrt(n)
        out.update({"ci95_low": math.exp(m - h), "ci95_high": math.exp(m + h), "log_sd": sd})
    else:
        out.update({"ci95_low": None, "ci95_high": None, "log_sd": None})
    return out


def speedup_curve(valid: list[dict]) -> tuple[dict, dict]:
    """S(c, rep) = aggregate RTF at (c, rep) / RTF at (1, rep) (same repetition: paired against drift); the pooled
    c = 1 mean is the reference when that repetition has no valid c = 1 entry. Returns (per-level stats, reference)."""
    ones = {e["rep"]: aggregate(e) for e in valid if e["c"] == 1}
    if not ones:
        return {}, {}
    pooled = sum(ones.values()) / len(ones)
    levels = {}
    for c in sorted({e["c"] for e in valid}):
        vals, pairing = [], []
        for e in sorted((e for e in valid if e["c"] == c), key=lambda e: e["rep"]):
            ref = ones.get(e["rep"], pooled)
            vals.append(aggregate(e) / ref)
            pairing.append("paired" if e["rep"] in ones else "pooled")
        st = geo_stats(vals)
        st.update({"efficiency": st["point"] / c, "pairing": pairing,
                   "rtf_per_worker_mean": sum(aggregate(e) / c for e in valid if e["c"] == c) /
                   sum(1 for e in valid if e["c"] == c),
                   "makespan_speedup": [e["summary"].get("aggregate_rtf_makespan") / ones.get(e["rep"], pooled)
                                        for e in valid if e["c"] == c and e.get("summary")
                                        and e["summary"].get("aggregate_rtf_makespan")]})
        levels[c] = st
    return levels, {"rtf1_by_rep": ones, "rtf1_pooled": pooled}


def memory_cap(mem_available_gb: float, floor_gb: float, per_process_gb: float) -> int:
    return max(0, int(math.floor((mem_available_gb - floor_gb) / per_process_gb + 1e-9)))


def recommend(levels: dict, c_mem: int, near_best: float = NEAR_BEST, d1_min_s2: float = D1_MIN_S2) -> dict:
    """Pre-registered rule (PROTOCOL.md §7.4): (1) only measured levels <= the memory cap; (2) if c = 2 was measured
    and S(2) < 1.5 (D48 D-1), recommend 1; (3) else the smallest allowed c with S(c) >= 0.9 x the best allowed S."""
    allowed = {c: s for c, s in levels.items() if c <= c_mem}
    if not allowed:
        return {"c": None, "reason": f"memory cap {c_mem} allows no measured level"}
    if 2 in levels and levels[2]["point"] < d1_min_s2:
        return {"c": 1, "reason": f"S(2) = {levels[2]['point']:.2f} < {d1_min_s2} (D48 D-1: stay at c = 1)"}
    best = max(s["point"] for s in allowed.values())
    c = min(k for k, s in allowed.items() if s["point"] >= near_best * best)
    cmax = max(allowed, key=lambda k: allowed[k]["point"])
    return {"c": c, "reason": f"smallest measured c <= {c_mem} with S >= {near_best} x best allowed S "
                              f"({best:.2f} at c = {cmax})", "throughput_max_c": cmax}


def nearest_scenario(levels: dict) -> dict:
    out = {}
    for c in (2, 4):
        if c in levels:
            s = levels[c]["point"]
            out[c] = min(SCENARIOS_D48, key=lambda k: abs(math.log(s) - math.log(SCENARIOS_D48[k][c])))
    return out


def calendar(levels: dict, c: int | None, rtf1: float | None, n_solves=(30, 100)) -> dict:
    if c is None or c not in levels:
        return {}
    s = levels[c]["point"]
    out = {"c": c, "speedup": s, "rows": []}
    for basis, h1 in (("bench rtf1 (host as during the bench)", SIM_S_SOLVE / rtf1 / 3600 if rtf1 else None),
                      ("D48 6.4 h alone, quiet host", H_SOLVE_ALONE_QUIET_D48)):
        if h1 is None:
            continue
        for n in n_solves:
            row = {"basis": basis, "h_per_solve_alone": h1, "solves": n, "machine_days": n * h1 / s / 24}
            lo, hi = levels[c].get("ci95_low"), levels[c].get("ci95_high")
            if lo and hi:
                row["machine_days_ci95"] = [n * h1 / hi / 24, n * h1 / lo / 24]
            out["rows"].append(row)
    return out


def analyse(entries: list[dict], mem_available_gb: float = MEM_AVAILABLE_GB, floor_gb: float = FLOOR_GB,
            per_process_gb: float = PER_PROCESS_GB) -> dict:
    valid, invalid, sim_common = validate(entries)
    levels, ref = speedup_curve(valid)
    res = {"n_entries": len(entries), "n_valid": len(valid), "invalid": invalid, "sim_time_s_common": sim_common,
           "reference": ref, "levels": {str(c): v for c, v in levels.items()}}
    if not levels:
        res["verdict"] = "insufficient: no valid c = 1 entry"
        return res
    c_mem = memory_cap(mem_available_gb, floor_gb, per_process_gb)
    rec = recommend(levels, c_mem)
    res.update({"memory": {"mem_available_gb": mem_available_gb, "floor_gb": floor_gb,
                           "per_process_gb": per_process_gb, "c_mem": c_mem},
                "recommendation": rec, "nearest_d48_scenario": {str(k): v for k, v in nearest_scenario(levels).items()},
                "calendar": calendar(levels, rec.get("c"), ref.get("rtf1_pooled")),
                "by_memory": {str(m): {"c_mem": memory_cap(m, floor_gb, per_process_gb),
                                       "recommended_c": recommend(levels, memory_cap(m, floor_gb, per_process_gb))["c"]}
                              for m in (6.0, 8.0, 10.0, 12.0)}})
    rss = [e["summary"]["peak_rss_mb_max"] for e in valid if e.get("summary") and e["summary"].get("peak_rss_mb_max")]
    foreign = {e["entry"]: e["summary"].get("foreign_busy_cores_mean") for e in valid if e.get("summary")}
    res["host"] = {"bench_peak_rss_mb_max": max(rss) if rss else None, "foreign_busy_cores_by_entry": foreign,
                   "note": "bench windows are short (~97 simulated s): their peak RSS is not a full-solve figure"}
    caveats = []
    f = [v for v in foreign.values() if v is not None]
    if f and max(f) - min(f) > 2.0:
        caveats.append(f"foreign CPU load varied by {max(f) - min(f):.1f} busy cores between entries")
    if any(v["n"] < 2 for v in levels.values()):
        caveats.append("some levels have one repetition: no interval")
    res["caveats"] = caveats
    res["verdict"] = "analysed"
    return res


def print_table(res: dict) -> None:
    print(f"valid entries {res['n_valid']}/{res['n_entries']}; invalid: {res['invalid']}")
    if res.get("verdict") != "analysed":
        print(res.get("verdict"))
        return
    print(f"rtf1 pooled {res['reference']['rtf1_pooled']:.4f}; common simulated time {res['sim_time_s_common']}")
    print(f"{'c':>2} {'n':>2} {'S':>6} {'95% CI':>15} {'min-max':>13} {'eff':>5} {'rtf/worker':>10}")
    for c, v in res["levels"].items():
        ci = f"{v['ci95_low']:.2f}-{v['ci95_high']:.2f}" if v["ci95_low"] else "-"
        print(f"{c:>2} {v['n']:>2} {v['point']:6.2f} {ci:>15} {v['min']:.2f}-{v['max']:.2f} "
              f"{v['efficiency']:5.2f} {v['rtf_per_worker_mean']:10.4f}")
    print("memory:", res["memory"], "->", res["recommendation"])
    print("nearest D48 scenario:", res["nearest_d48_scenario"])
    for r in res["calendar"].get("rows", []):
        print(f"  {r['basis']}: {r['solves']} solves -> {r['machine_days']:.1f} machine-days "
              f"(CI {r.get('machine_days_ci95')})")
    print("by memory:", res["by_memory"])
    print("caveats:", res["caveats"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run_dir")
    ap.add_argument("--mem-available-gb", type=float, default=MEM_AVAILABLE_GB)
    ap.add_argument("--floor-gb", type=float, default=FLOOR_GB)
    ap.add_argument("--per-process-gb", type=float, default=PER_PROCESS_GB)
    a = ap.parse_args(argv)
    run = Path(a.run_dir)
    res = analyse(load_entries(run), a.mem_available_gb, a.floor_gb, a.per_process_gb)
    (run / "analysis.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    print_table(res)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
