"""D47 step 15a checks (ENGINEERING; UNSCORED): bit-identity of the faster FK mesh occlusion test, and timing.

Protocol: ``STEP15A_PROTOCOL.md`` (committed and pushed before the code change, ac1b4fc). No render, no MuJoCo step.

  calls A|R|X        C1 + T1: the step-14 pipeline (rule N0-N6, D47_PIPELINE=step14) at level "none" on the part's
                     material; every ``_tri_occluded`` call is evaluated by ``_tri_occluded_ref`` and the new code
                     (order alternating per call, both timed) and compared (shape, dtype, np.array_equal). The rows are
                     also compared with the committed step-14 "none" rows. -> results_step15a_calls_<part>.json
  e2e A|R|X SHARD    C2 + T3: one committed step-14 shard (SHARD = none,low | nominal | pessimistic | stress) re-run
                     with the new code; the result must equal results_noise14_<part>_<shard>.json in every field but
                     wall_s and rss_mb_max. Full result -> /tmp/d47_step15a/; verdict appended to
                     results_step15a_e2e.json
  bench              T2: battery case B00 (AE on, step-9 config + ALIAS10, memo off), cold estimate 3 x ref and 3 x new,
                     interleaved. -> results_step15a_bench.json

Run (WSL, worktree root, one process at a time):
  OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/step15a_check.py calls A
"""
from __future__ import annotations

import json
import os
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODE = sys.argv[1] if len(sys.argv) > 1 else ""
SHARD_OF = {"none,low": "none-low", "nominal": "nominal", "pessimistic": "pessimistic", "stress": "stress"}
if MODE in ("calls", "e2e"):
    os.environ["D47_PIPELINE"] = "step14"
    os.environ["D47_NOISE_SHARD"] = "none" if MODE == "calls" else sys.argv[3]
    os.environ.pop("D47_NOISE_SMOKE", None)
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

from rubiknetic.perception import occlusion as OC  # noqa: E402

NEW, REF = OC._tri_occluded, OC._tri_occluded_ref


def env_info() -> dict:
    return {"numpy": np.__version__, "python": sys.version.split()[0], "loadavg": list(os.getloadavg()),
            "omp": os.environ.get("OMP_NUM_THREADS"), "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def strip(d: dict) -> dict:
    return {k: v for k, v in d.items() if k not in ("wall_s", "rss_mb_max")}


def res_head(EN, part: str) -> dict:
    """The result header exactly as ``evaluate_noise.main`` builds it."""
    return {"part": part, "rule": "evaluate_noise.py docstring N0-N6", "runs": EN.RUNS, "pipeline": EN.PIPELINE,
            "cfg": EN.CFG.__dict__, "pixel_formats": {f"{lv}/{k}": EN.NOISES[(lv, k)].pixel_format for lv, k in EN.RUNS},
            "resolved_cfa": {f"{lv}/{k}": EN.NOISES[(lv, k)].ecfg.cfa for lv, k in EN.RUNS}}


def calls(part: str) -> None:
    import evaluate_noise as EN
    st = {"n": 0, "n_diff": 0, "first_diff": None, "t_ref": [], "t_new": [], "n_points": 0, "n_true": 0}

    def dual(cam, V, F, uv, depth, margin):
        order = (REF, NEW) if st["n"] % 2 == 0 else (NEW, REF)
        out = {}
        for fn in order:
            t = time.perf_counter()
            out[fn] = fn(cam, V, F, uv, depth, margin)
            (st["t_ref"] if fn is REF else st["t_new"]).append(time.perf_counter() - t)
        r, n = out[REF], out[NEW]
        same = r.shape == n.shape and r.dtype == n.dtype and bool(np.array_equal(r, n))
        st["n"] += 1
        st["n_points"] += int(r.size)
        st["n_true"] += int(r.sum())
        if not same:
            st["n_diff"] += 1
            if st["first_diff"] is None:
                st["first_diff"] = {"call": st["n"], "cam": getattr(cam, "name", None), "n_faces": int(len(F)),
                                    "shape": [list(r.shape), list(n.shape)], "dtype": [str(r.dtype), str(n.dtype)],
                                    "n_elem_diff": int((r != n).sum()) if r.shape == n.shape else None}
        return n

    OC._tri_occluded = dual
    t0 = time.perf_counter()
    res = res_head(EN, part)
    info0 = env_info()
    {"A": EN.part_a, "R": EN.part_r, "X": EN.part_x}[part](res)
    wall = time.perf_counter() - t0
    committed = json.loads((HERE / f"results_noise14_{part}_none-low.json").read_text())
    c_rows = [r for r in committed["rows"] if r["level"] == "none"]
    c_layer = [r for r in committed.get("layer_rows", []) if r.get("level") == "none"]
    got = json.loads(json.dumps(res, default=str))
    tr, tn = np.array(st["t_ref"]), np.array(st["t_new"])
    out = {"mode": "calls", "part": part, "protocol": "STEP15A_PROTOCOL.md C1 + T1", "env_start": info0,
           "env_end": env_info(), "tri_calls": st["n"], "calls_differing": st["n_diff"], "first_diff": st["first_diff"],
           "query_points_total": st["n_points"], "occluded_points_total": st["n_true"],
           "C1_pass": st["n_diff"] == 0 and st["n"] > 0,
           "rows_none": len(got["rows"]), "rows_equal_committed_none": got["rows"] == c_rows,
           "layer_rows_none": len(got.get("layer_rows", [])),
           "layer_rows_equal_committed_none": got.get("layer_rows", []) == c_layer,
           "T1": {"ref_total_s": round(float(tr.sum()), 3), "new_total_s": round(float(tn.sum()), 3),
                  "ratio_total": round(float(tr.sum() / max(tn.sum(), 1e-12)), 2),
                  "ref_median_ms": round(float(np.median(tr)) * 1e3, 3) if len(tr) else None,
                  "new_median_ms": round(float(np.median(tn)) * 1e3, 3) if len(tn) else None},
           "wall_s": round(wall, 1), "rss_mb_max": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024}
    (HERE / f"results_step15a_calls_{part}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out), flush=True)


def e2e(part: str, shard: str) -> None:
    import evaluate_noise as EN
    t0 = time.perf_counter()
    info0 = env_info()
    res = res_head(EN, part)
    {"A": EN.part_a, "R": EN.part_r, "X": EN.part_x}[part](res)
    res["wall_s"] = round(time.perf_counter() - t0, 1)
    res["rss_mb_max"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    tag = SHARD_OF[shard]
    scratch = Path("/tmp/d47_step15a")
    scratch.mkdir(parents=True, exist_ok=True)
    (scratch / f"results_noise14_{part}_{tag}.json").write_text(json.dumps(res, indent=1, default=str))
    got = json.loads(json.dumps(res, default=str))
    committed = json.loads((HERE / f"results_noise14_{part}_{tag}.json").read_text())
    diff_keys = sorted(k for k in set(strip(got)) | set(strip(committed)) if got.get(k) != committed.get(k))
    first_row = None
    if "rows" in diff_keys:
        for i, (a, b) in enumerate(zip(got["rows"], committed["rows"])):
            if a != b:
                first_row = {"i": i, "new": a, "committed": b}
                break
    v = {"part": part, "shard": tag, "C2_pass": not diff_keys, "differing_fields": diff_keys,
         "first_differing_row": first_row, "rows": len(got.get("rows", [])),
         "layer_rows": len(got.get("layer_rows", [])), "n_estimates": got.get("n_estimates"),
         "wall_s_new": res["wall_s"], "wall_s_committed": committed.get("wall_s"),
         "rss_mb_max_new": round(res["rss_mb_max"], 1), "rss_mb_max_committed": committed.get("rss_mb_max"),
         "env_start": info0, "env_end": env_info()}
    f = HERE / "results_step15a_e2e.json"
    allv = json.loads(f.read_text()) if f.exists() else {"protocol": "STEP15A_PROTOCOL.md C2 + T3", "shards": {}}
    allv["shards"][f"{part}_{tag}"] = v
    allv["all_pass"] = all(x["C2_pass"] for x in allv["shards"].values())
    allv["n_shards"] = len(allv["shards"])
    f.write_text(json.dumps(allv, indent=1))
    print(json.dumps(v), flush=True)


def bench() -> None:
    from dataclasses import replace

    import alias_margin as AM
    import evaluate_step9 as E9
    from rubiknetic.perception import estimator as EST
    EST.OC.occluded = E9.S7._occ_orig                    # memo off: cold estimates
    _, _, fixed, design, model, _ = E9.S7.S4.load()
    fk = E9.S7.FK.RobotFK()
    c = E9.ae_on(E9.battery_cases(fk, design, model, fixed)[:1], model)[0]
    cfg = replace(E9.STEP9, **AM.ALIAS10)
    info0 = env_info()
    out = {"ref": [], "new": []}
    recs = {}
    occ_t = {"t": 0.0}

    def timed(fn):
        def w(*a, **k):
            t = time.perf_counter()
            r = fn(*a, **k)
            occ_t["t"] += time.perf_counter() - t
            return r
        return w
    for rep in range(3):
        for name, fn in (("ref", REF), ("new", NEW)) if rep % 2 == 0 else (("new", NEW), ("ref", REF)):
            OC._tri_occluded = timed(fn)
            occ_t["t"] = 0.0
            t, p = time.perf_counter(), time.process_time()
            e = E9.run([c], cfg)[0]
            out[name].append({"wall_s": time.perf_counter() - t, "cpu_s": time.process_time() - p,
                              "occlusion_s": occ_t["t"]})
            recs.setdefault(name, json.dumps([e.label, e.state, list(e.facelets), list(e.reason), e.reason_code,
                                              e.camera_faults], default=str))
    OC._tri_occluded = NEW
    med = {k: {f: round(float(np.median([r[f] for r in v])), 3) for f in ("wall_s", "cpu_s", "occlusion_s")}
           for k, v in out.items()}
    res = {"mode": "bench", "protocol": "STEP15A_PROTOCOL.md T2", "case": c["tag"], "env_start": info0,
           "env_end": env_info(), "runs": out, "median": med,
           "speedup_wall": round(med["ref"]["wall_s"] / med["new"]["wall_s"], 2),
           "occlusion_share_ref": round(med["ref"]["occlusion_s"] / med["ref"]["wall_s"], 3),
           "occlusion_share_new": round(med["new"]["occlusion_s"] / med["new"]["wall_s"], 3),
           "estimate_outputs_equal": recs["ref"] == recs["new"],
           "rss_mb_max": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024}
    (HERE / "results_step15a_bench.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res), flush=True)


if __name__ == "__main__":
    if MODE == "calls":
        calls(sys.argv[2])
    elif MODE == "e2e":
        e2e(sys.argv[2], sys.argv[3])
    elif MODE == "bench":
        bench()
    else:
        raise SystemExit(__doc__)
