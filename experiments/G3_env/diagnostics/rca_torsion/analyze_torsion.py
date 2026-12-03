"""Compare the torsion-sensitivity runs with their committed records (P-166 (2)).

Identity: runs at 0.005 must equal their records in every per-move field.
Sensitivity: at 0.009, per run: G2 verdict, fail reasons, per-move max core rotation and slip, trial totals, vs the
record at 0.005. Writes torsion_summary.json."""
import json
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
D = H.parent
PROBE_REF = {"dist80_50712": D / "oracle_dist80/baseline_runs/dist80_b1c_50712.json",
             "dist80_50715": D / "oracle_dist80/baseline_runs/dist80_b1c_50715.json",
             "dist40_50701": D / "stress_b1c/runs/dist40_b1c_50701.json",
             "dist80_50701": D / "stress_b1c/runs/dist80_b1c_50701.json"}
FRESH_REF = D / "squaring/fresh_check_b1c/runs"


def summ(pm, passed, fail, trial=None):
    return {"pass": bool(passed), "fail": fail,
            "core_rot": [round(p["core_rot_deg"], 3) for p in pm],
            "core_slip": [round(p["core_slip_mm"], 3) for p in pm],
            "trial": trial}


def load(tag):
    out = {}
    for f in sorted((H / "runs" / tag).glob("probe_*.npz")):
        key = f.stem[6:]
        z = np.load(f)
        pm = json.loads(str(z["per_move"]))
        ref = json.loads(PROBE_REF[key].read_text())
        out[f"probe {key}"] = {"new": summ(pm, z["passed"], json.loads(str(z["fail"]))),
                               "ref": summ(ref["per_move"], ref.get("g2_pass"), ref.get("fail_reasons"), ref.get("trial")),
                               "identical_per_move": ref["per_move"] == pm}
    for f in sorted((H / "runs" / tag).glob("full_*[0-9].json")):
        r = json.loads(f.read_text())
        ref = json.loads((FRESH_REF / f.name).read_text())
        if r.get("per_move") is None:
            out[f"fresh {r['arm']} {r['seed']}"] = {"void": r["void"], "err": r["harness_error"]}
            continue
        out[f"fresh {r['arm']} {r['seed']}"] = {
            "new": summ(r["per_move"], r["g2_pass"], r["fail_reasons"], r["trial"]),
            "ref": summ(ref["per_move"], ref["g2_pass"], ref["fail_reasons"], ref["trial"]),
            "identical_per_move": ref["per_move"] == r["per_move"], "void": r["void"]}
    return out


res = {t: load(t) for t in ("t0.005", "t0.009", "t0.0")}
for t, rows in res.items():
    print(f"=== torsion {t[1:]} m")
    for k, v in rows.items():
        if "new" not in v:
            print(f"  {k}: VOID/ERR {v}")
            continue
        n, r = v["new"], v["ref"]
        print(f"  {k:22s} identical={v['identical_per_move']!s:5s} pass {r['pass']!s:5s}->{n['pass']!s:5s} "
              f"maxrot {max(r['core_rot']):.2f}->{max(n['core_rot']):.2f} deg  maxslip {max(r['core_slip']):.2f}->"
              f"{max(n['core_slip']):.2f} mm  rot {r['core_rot']} -> {n['core_rot']}")
(H / "torsion_summary.json").write_text(json.dumps(res, indent=1, default=float))
