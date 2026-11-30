"""Candidate x seed table (UNSCORED): delta0 at t0, pad load split, move-1 core rotation and G2's failed per-move flags,
next to B0 (delta0 and pad split from ../rca_core_physics/t0_probe.csv; move records from
../b0_merged_recheck/ep_<seed>.json, B0 = zero residual on the same pilot seeds). Reads runs/<prefix>_<cand>_<seed>.json.
Usage: python sq_summary.py PREFIX [PREFIX ...]   (e.g. m1 full)  -> summary_<prefix>.csv and a printed table"""
from __future__ import annotations

import csv
import glob
import json
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
D = H.parent


def b0(seed: int) -> dict:
    r = json.loads((D / "b0_merged_recheck" / f"ep_{seed}.json").read_text())
    return {"pm": r["g2_per_move"], "pass": r["info"]["g2_pass"], "fail": r["info"].get("fail_reasons"),
            "total": r["g2_trial"]["core_rot_total_deg"]}


def probe() -> dict:
    return {int(r["seed"]): r for r in csv.DictReader(open(D / "rca_core_physics" / "t0_probe.csv"))}


def split_frac(sp: dict) -> float:
    """Largest single-row share of a pad's load, averaged over the two pads (1.0 = diagonal grip, 0.5 = even)."""
    pads = {}
    for k, v in sp.items():
        p, row = k.split("_")
        pads.setdefault(p, {})[row] = v
    fr = [max(r.values()) / max(sum(r.values()), 1e-9) for r in pads.values()]
    return sum(fr) / len(fr)


def failed_flags(pm: dict) -> list[str]:
    return [k for k, v in pm.items() if k.startswith("ok_") and k != "ok_all" and not v]


def main():
    P = probe()
    for prefix in sys.argv[1:]:
        rows = []
        for f in sorted(glob.glob(str(H / "runs" / f"{prefix}_*.json"))):
            m = json.loads(Path(f).read_text())
            s = m["seed"]
            B = b0(s)
            pr = P[s]
            bsp = {"p0_E": float(pr["p0_Fn_Elayer"]), "p0_D": float(pr["p0_Fn_Dlayer"]),
                   "p1_E": float(pr["p1_Fn_Elayer"]), "p1_D": float(pr["p1_Fn_Dlayer"])}
            b_split = (max(bsp["p0_E"], bsp["p0_D"]) / (bsp["p0_E"] + bsp["p0_D"])
                       + max(bsp["p1_E"], bsp["p1_D"]) / (bsp["p1_E"] + bsp["p1_D"])) / 2
            pm = m["per_move"]
            n = len(pm)
            d0 = m.get("delta0_t0_deg")
            if d0 is None:                                     # older runs: the t0-only run of the same start
                f0 = H / "runs" / f"t0c_{m['cand']}_{s}.json"
                d0 = json.loads(f0.read_text())["delta0_deg"] if f0.exists() else float("nan")
            r = {"cand": m["cand"], "seed": s, "moves": m["spec"]["moves"], "b0_pass_full": B["pass"],
                 "b0_delta0": float(pr["coreU_vs_Bnominal_axis_deg"]), "delta0": round(d0, 3),
                 "axis_err_end": round(m["delta0_deg"], 3),
                 "b0_split": round(b_split, 2), "split": round(split_frac(m["pad_split_N"]), 2),
                 "t0_offset_mm": round(m["start"].get("core_offset_from_nominal_mm", float("nan")), 2),
                 "b0_core_rot": [round(p["core_rot_deg"], 2) for p in B["pm"][:n]],
                 "core_rot": [round(p["core_rot_deg"], 2) for p in pm],
                 "failed_flags": ";".join(f"m{i + 1}:{'+'.join(failed_flags(p))}" for i, p in enumerate(pm)
                                          if failed_flags(p)),
                 "b0_failed_flags": ";".join(f"m{i + 1}:{'+'.join(failed_flags(p))}" for i, p in enumerate(B["pm"][:n])
                                             if failed_flags(p)),
                 "pass": m["pass"], "fail_reasons": " | ".join(m.get("fail_reasons") or []),
                 "core_rot_total": round(m["trial"].get("core_rot_total_deg", float("nan")), 2)}
            if n == 3:
                r["b0_core_rot_total"] = round(B["total"], 2)
            rows.append(r)
        if not rows:
            continue
        with open(H / f"summary_{prefix}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, list(rows[0].keys()) + [k for k in ("b0_core_rot_total",) if k not in rows[0]])
            w.writeheader()
            w.writerows(rows)
        print(f"\n== {prefix}")
        for r in rows:
            print(f"{r['cand']:8s} {r['seed']} {r['moves']:9s} B0pass={str(r['b0_pass_full']):5s} d0 {r['b0_delta0']:.2f}->"
                  f"{r['delta0']:.2f} split {r['b0_split']:.2f}->{r['split']:.2f} off {r['t0_offset_mm']:.2f} "
                  f"rot {r['b0_core_rot']}->{r['core_rot']} pass={r['pass']} fails[{r['failed_flags']}] "
                  f"{r['fail_reasons'][:120]}")


if __name__ == "__main__":
    main()
