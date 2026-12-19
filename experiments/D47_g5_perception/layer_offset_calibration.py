"""D47 step 8 item 2 (UNSCORED, 2026-12-19): calibrate the relative layer-offset threshold (``hypothesis.layer_offsets``,
frozen in step 7 as ``evaluate_step7.LAYER7``: 3 deg) against the end-of-turn layer offsets of recorded CLEAN turns.

Reads committed audit records only (no simulation, no rendering, no estimator run):
  * G2 scored records ``experiments/E8_scored_g2/results/G2-*/*.json`` (per move: ``turn_error_deg`` = mean rotation of
    the turned layer's cubies about the face axis relative to the core minus the nominal quarter/half turn, measured
    after arm B opened; ``nontarget_drift_deg`` = largest |rotation about the face axis| of any non-turned edge/corner
    cubie; per trial: ``residual_end_deg`` = per-cubie angle to the nearest lattice rotation at the end of the trial);
  * the G4 D10 pilot records ``experiments/E9_scored_g4/pilot_d10/run/results/D10/*.json`` (same per-move fields in
    ``turn_logs``; ``stages[].residual_max_deg`` = largest per-cubie lattice residual at each phase end, i.e. at every
    planned camera observation point of the S3 note; ``residual_end_max_deg``).

What the camera test thresholds is the relative angle of an outer layer against the middle layer AND the opposite
layer (both must agree in sign; the smaller magnitude is compared with 3 deg). Physical upper bounds of that quantity
from the audit fields (``INFERENCE``, conservative):
  B_turn  = |turn_error_deg| + nontarget_drift_deg   (turned layer vs any reference layer, right after the turn);
  B_stage = 2 x residual_max_deg                     (any layer vs any other layer at a phase end: a layer's mean
                                                      angle about its axis cannot exceed its cubies' residual).
The image measurement adds its own error: on lattice states the step-7 statistic reached at most 0.88 deg (dev
renders) and 0.63 deg (new renders). A clean observation can be flagged only if bound + measurement error >= the
threshold. Writes ``results_layer_offset.json``.
Run (any Python with numpy, worktree root): python -B experiments/D47_g5_perception/layer_offset_calibration.py
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
MEAS_ERR_MAX_DEG = 0.88      # step-7 largest decision statistic on lattice (negative) renders, dev; new renders 0.63
POS_MIN_DEG = 4.2            # step-7 smallest statistic on a true 5 deg misaligned layer (new renders, grip pose error)
THRESHOLDS = (2.0, 2.5, 3.0, 3.5)
FAULT_GROUPS = ("G2-7",)     # G2 fault-injection study (collision, jam, open mid-turn, two-layer): never "clean"


def q(v, p):
    return round(float(np.percentile(v, p)), 3) if len(v) else None


def summary(v):
    v = np.asarray(v, float)
    return {"n": int(len(v)), "median": q(v, 50), "p95": q(v, 95), "p99": q(v, 99), "max": q(v, 100)}


def upper95(k, n):
    """Exact one-sided 95 % upper bound of a binomial proportion (Clopper-Pearson), by bisection (no scipy)."""
    if n == 0:
        return None
    from math import comb
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        cdf = sum(comb(n, i) * mid ** i * (1 - mid) ** (n - i) for i in range(k + 1))
        lo, hi = (mid, hi) if cdf > 0.05 else (lo, mid)
    return round(hi, 6)


def main() -> None:
    turns, stages, trial_res = [], [], []
    for f in sorted(glob.glob(str(EXP / "E8_scored_g2" / "results" / "G2-*" / "*.json"))):
        r = json.loads(Path(f).read_text())
        grp = Path(f).parent.name
        clean_trial = bool(r.get("pass")) and grp not in FAULT_GROUPS   # G2-7: injected faults (pass = detected)
        for pm in r.get("per_move", []):
            if pm.get("turn_error_deg") is None:
                continue
            turns.append({"src": f"{grp}/{Path(f).stem}", "group": grp, "move": pm["move"],
                          "clean": clean_trial and bool(pm.get("ok_all")),
                          "turn_error_deg": abs(float(pm["turn_error_deg"])),
                          "drift_deg": float(pm["nontarget_drift_deg"]),
                          "B_turn": abs(float(pm["turn_error_deg"])) + float(pm["nontarget_drift_deg"])})
        res_end = (r.get("trial") or {}).get("residual_end_deg")
        if res_end:
            trial_res.append({"src": f"{grp}/{Path(f).stem}", "group": grp, "clean": clean_trial,
                              "residual_end_max_deg": max(map(float, res_end))})
    for f in sorted(glob.glob(str(EXP / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10" / "*.json"))):
        r = json.loads(Path(f).read_text())
        sid = Path(f).stem
        for tk, tl in r.get("turn_logs", {}).items():
            pm = tl.get("move") or {}
            if pm.get("turn_error_deg") is None:
                continue
            turns.append({"src": f"D10/{sid}/{tk}", "group": "D10", "move": pm["move"],
                          "clean": bool(pm.get("ok_all")) and not tl.get("fault"),
                          "turn_error_deg": abs(float(pm["turn_error_deg"])),
                          "drift_deg": float(pm["nontarget_drift_deg"]),
                          "B_turn": abs(float(pm["turn_error_deg"])) + float(pm["nontarget_drift_deg"])})
        for s in r.get("stages", []):
            stages.append({"src": f"D10/{sid}/k{s.get('k')}", "residual_max_deg": float(s["residual_max_deg"]),
                           "B_stage": 2 * float(s["residual_max_deg"])})
        if r.get("residual_end_max_deg") is not None:
            trial_res.append({"src": f"D10/{sid}", "group": "D10", "clean": bool(r.get("state_matches_expected")),
                              "residual_end_max_deg": float(r["residual_end_max_deg"])})

    out = {"status": "UNSCORED (D47 step 8 item 2); audit records only", "meas_err_max_deg": MEAS_ERR_MAX_DEG,
           "pos_min_deg": POS_MIN_DEG, "groups": {}}
    clean = [t for t in turns if t["clean"]]
    for name, sel in (("G2_clean", [t for t in clean if t["group"] != "D10"]),
                      ("D10_clean", [t for t in clean if t["group"] == "D10"]), ("all_clean", clean),
                      ("not_clean", [t for t in turns if not t["clean"]])):
        out["groups"][name] = {"turn_error_deg": summary([t["turn_error_deg"] for t in sel]),
                               "drift_deg": summary([t["drift_deg"] for t in sel]),
                               "B_turn": summary([t["B_turn"] for t in sel])}
    out["by_g2_group"] = {g: summary([t["B_turn"] for t in clean if t["group"] == g])
                          for g in sorted({t["group"] for t in clean})}
    out["D10_stages"] = {"residual_max_deg": summary([s["residual_max_deg"] for s in stages]),
                         "B_stage": summary([s["B_stage"] for s in stages])}
    out["trial_end"] = {"clean": summary([x["residual_end_max_deg"] for x in trial_res if x["clean"]]),
                        "not_clean": summary([x["residual_end_max_deg"] for x in trial_res if not x["clean"]])}
    # possible false flags: physical bound + largest measured image error reaches the threshold
    ff = {}
    for thr in THRESHOLDS:
        need = thr - MEAS_ERR_MAX_DEG
        kt = sum(t["B_turn"] >= need for t in clean)
        ks = sum(s["B_stage"] >= need for s in stages)
        ff[f"{thr:g}deg"] = {"bound_needed_deg": round(need, 2),
                             "turns_possible_flag": kt, "turns_n": len(clean), "turns_upper95": upper95(kt, len(clean)),
                             "stages_possible_flag": ks, "stages_n": len(stages),
                             "stages_upper95": upper95(ks, len(stages)),
                             "detection_margin_deg": round(POS_MIN_DEG - thr, 2)}
    out["possible_false_flags"] = ff
    out["largest_clean_turns"] = sorted(clean, key=lambda t: -t["B_turn"])[:8]
    out["largest_stages"] = sorted(stages, key=lambda s: -s["B_stage"])[:8]
    out["not_clean_turns"] = [t for t in turns if not t["clean"]]
    out["fault_injection_trials_end"] = [x for x in trial_res if x["group"] in FAULT_GROUPS]
    (HERE / "results_layer_offset.json").write_text(json.dumps(out, indent=1))
    for k in ("groups", "by_g2_group", "D10_stages", "trial_end", "possible_false_flags"):
        print(k, json.dumps(out[k], indent=1))
    print("largest clean turns", [(t["src"], t["move"], round(t["B_turn"], 2)) for t in out["largest_clean_turns"]])
    print("largest stages", [(s["src"], round(s["B_stage"], 2)) for s in out["largest_stages"]])
    print("not clean", [(t["src"], t["move"], round(t["B_turn"], 2)) for t in out["not_clean_turns"]])
    print("fault-injection trial ends", [(x["src"], round(x["residual_end_max_deg"], 2))
                                         for x in out["fault_injection_trials_end"]])


if __name__ == "__main__":
    main()
