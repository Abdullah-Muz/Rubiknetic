"""D51 option A2: the pre-stated pass/fail (OPTION_DESIGNS.md §1.2 A2, written before any run) evaluated on the outputs
of option_test.sh's a2_* jobs. Reads only: out/optiontests/<job>/tour_<job>.json (+ trace npz for the regression
job) and the PR2 record of s28153 (read only; the A2 test's baseline is the PR2 record itself). No MuJoCo.

Pre-stated (OPTION_DESIGNS.md §1.2 A2), all must hold for PASS:
  C1  |mis_BA_z| at the end of H1 <= 0.4 deg at every B receive of the A2-on runs (mis_BA = residual(R_B R_A^T) from
      phase_end_core_pose, exactly D51 turn_pose.py's quantity; computed for every H1_k / H1_k#2 present)
  C2  s28153 k7 passes A2 on the first attempt at <= 55.95 mm
  C3  s28148 k3 (A2 on) <= 55.90 mm (first attempt)
  C4  mean first-attempt straddle A2 aperture over the B receives of the on-runs is 0.15-0.50 mm LOWER than the paired
      baselines (s28153: the PR2 record, same handoffs; s28148: the a2_s28148_off run), pooled over both tours
FAIL: any of C1-C4 misses (or a run is missing / has a harness error / lacks the a2_match record).
Also reported (pre-stated "not a cure-all" check, not part of PASS): s28153 t2 core rotation stays > 1.5 deg.
Optional regression (a2_s28153_off_regress present): with --a2-match off the patched code reproduces the PR2 record's
trace bit for bit over the common prefix ("regress_identical"); a mismatch voids the A2 result (the patch changed the
off path).

Usage (WSL): python -B option_tests/a2_check.py [--out out/optiontests]   -> out/optiontests/a2_check.json; exit 0 PASS,
             1 FAIL, 2 incomplete
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
D51 = HERE.parent
sys.path.insert(0, str(D51.parent / "D52_receive_squaring"))
import a2_match as AM  # noqa: E402


def residual(R):
    """D51 closure_pose.residual's quantity (deg, gripper frame: rotation of R from the nearest of the 24 axis
    rotations), computed with a2_match's nearest_axis_rotation, which selects the candidate by trace. closure_pose
    selects by |rotvec|, and its rotvec returns about 0 for an exact half turn, so an exactly single-axis R (as in
    synthetic tests) can pick a candidate 180 deg away; on simulated records (all components non-zero) both agree
    (INFERENCE: the half-turn candidates then sit at pi - O(smallest component), far from the true nearest)."""
    return np.degrees(AM.nearest_axis_rotation(np.asarray(R, float))[1])

PR2 = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2")
MIS_MAX, K7_MAX, K3_MAX, DROP = 0.4, 55.95, 55.90, (0.15, 0.50)


def load(out: Path, job: str):
    p = out / job / f"tour_{job}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def b_receives(rec: dict) -> dict:
    """{k: first-attempt A2 aperture (mm)} for the B receives in handoff_logs."""
    out = {}
    for k, v in (rec.get("handoff_logs") or {}).items():
        att = v.get("attempts") if isinstance(v, dict) else None
        if att:
            out[int(k)] = {"ap_mm": att[0].get("aperture_end_mm"), "A2_ok": att[0].get("A2_ok")}
    return out


def mis_h1(rec: dict) -> dict:
    pe = rec.get("phase_end_core_pose") or {}
    out = {}
    for ph, v in pe.items():
        if re.fullmatch(r"H1_\d+(#\d+)?", ph):
            RA, RB = np.array(v["A"]["R"]), np.array(v["B"]["R"])
            out[ph] = float(residual(RB @ RA.T)[2])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(D51 / "out" / "optiontests"))
    ap.add_argument("--pr2", default=str(PR2))
    a = ap.parse_args()
    out = Path(a.out)
    runs = {j: load(out, j) for j in ("a2_s28153_ab", "a2_s28148_off", "a2_s28148_ab", "a2_s28153_off_regress")}
    p = Path(a.pr2) / "s28153.json"
    base153 = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    res = {"prestated": {"C1_mis_max_deg": MIS_MAX, "C2_k7_max_mm": K7_MAX, "C3_k3_max_mm": K3_MAX,
                         "C4_drop_mm": DROP}, "missing": [], "problems": []}
    for j in ("a2_s28153_ab", "a2_s28148_off", "a2_s28148_ab"):
        r = runs[j]
        if r is None:
            res["missing"].append(j)
        elif r.get("harness_error"):
            res["problems"].append(f"{j}: harness_error")
        elif j.endswith("_ab") and (r.get("a2_match") or {}).get("mode") != "ab":
            res["problems"].append(f"{j}: no a2_match record (patch not applied?)")
        elif j.endswith("_off") and "a2_match" in r:
            res["problems"].append(f"{j}: a2_match present in an off run")
    if base153 is None:
        res["missing"].append("PR2 record s28153")
    if res["missing"] or res["problems"]:
        res["verdict"] = "INCOMPLETE"
        (out / "a2_check.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res, indent=1))
        return 2
    on153, off148, on148 = runs["a2_s28153_ab"], runs["a2_s28148_off"], runs["a2_s28148_ab"]
    mis = {"s28153": mis_h1(on153), "s28148": mis_h1(on148)}
    c1 = all(abs(v) <= MIS_MAX for d in mis.values() for v in d.values()) and all(mis.values())
    b153, b148 = b_receives(on153), b_receives(on148)
    r153, r148 = b_receives(base153), b_receives(off148)
    k7 = b153.get(7) or {}
    c2 = bool(k7.get("A2_ok") and k7.get("ap_mm") is not None and k7["ap_mm"] <= K7_MAX)
    k3 = b148.get(3) or {}
    c3 = bool(k3.get("ap_mm") is not None and k3["ap_mm"] <= K3_MAX)
    pairs = [(b153[k]["ap_mm"], r153[k]["ap_mm"]) for k in sorted(set(b153) & set(r153))] + \
            [(b148[k]["ap_mm"], r148[k]["ap_mm"]) for k in sorted(set(b148) & set(r148))]
    diff = float(np.mean([x - y for x, y in pairs])) if pairs else None
    c4 = diff is not None and -DROP[1] <= diff <= -DROP[0]
    t2 = ((on153.get("turn_logs") or {}).get("t2") or {}).get("move", {}).get("core_rot_deg")
    res.update({"mis_BA_z_end_H1_deg": mis, "C1": c1,
                "s28153_B_receives_on": b153, "s28153_B_receives_PR2": r153, "C2": c2,
                "s28148_B_receives_on": b148, "s28148_B_receives_off": r148, "C3": c3,
                "C4_mean_on_minus_baseline_mm": diff, "C4_pairs": len(pairs), "C4": c4,
                "not_a_cure_all_t2_core_rot_deg": t2,
                "not_a_cure_all_t2_core_rot_above_1p5": None if t2 is None else bool(t2 > 1.5),
                "a2_logs_s28153": {k: v.get("a2") for k, v in on153["handoff_logs"].items() if v.get("a2")},
                "a2_logs_s28148": {k: v.get("a2") for k, v in on148["handoff_logs"].items() if v.get("a2")}})
    reg = runs["a2_s28153_off_regress"]
    if reg is not None:
        try:
            A = np.load(out / "a2_s28153_off_regress" / "trace_a2_s28153_off_regress.npz")["tr"]
            Bz = np.load(Path(a.pr2) / "s28153.trace.npz")
            B = Bz["tr"] if "tr" in Bz.files else None
            n = min(len(A), len(B)) if B is not None else 0
            res["regress_identical"] = bool(B is not None and n > 0 and np.array_equal(A[:n], B[:n]))
            res["regress_rows_compared"] = n
            res["regress_lengths"] = [int(len(A)), None if B is None else int(len(B))]
        except Exception as e:  # noqa: BLE001
            res["regress_identical"] = None
            res["regress_error"] = f"{type(e).__name__}: {e}"
    ok = c1 and c2 and c3 and c4 and res.get("regress_identical", True) is not False
    res["verdict"] = "PASS" if ok else "FAIL"
    (out / "a2_check.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: res[k] for k in ("C1", "C2", "C3", "C4", "C4_mean_on_minus_baseline_mm", "verdict")}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
