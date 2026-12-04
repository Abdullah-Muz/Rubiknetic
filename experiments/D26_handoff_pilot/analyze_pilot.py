"""D26 pilot summary (HD §6.4 metrics and pass signals, per block). Reads <dir>/handoff_*.json written by pilot.sh
(file tag <seed>[_<fault>]_<block>) and writes <dir>/pilot_summary.json; prints a per-trial table and per-block
max / median. Pass signals are PROPOSALs (HD §6.4), not gate criteria.
Usage: python analyze_pilot.py [pilot_runs]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CONTACT_KEYS = ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")
G2_GROWTH_DEG = 1.064
CUBE_W_N, LOAD_TOL_N = 0.88, 0.3


def rel(r, k):
    v = r.get(k)
    return (None, None) if v is None else (v["slip_mm"], v["rot_deg"])


def trial(r: dict, block: str) -> dict:
    ph = r.get("phases") or {}
    sig = r.get("signals") or {}
    st = sig.get("stats") or {}
    fires = sig.get("fires") or []
    t = {"seed": r["seed"], "block": block, "fault": r.get("fault"), "hold": r.get("hold"),
         "start": r.get("start_mode"), "delta": r.get("delta_deg"), "thresholds": r.get("signals_thresholds"),
         "void": r.get("void"), "harness_error": r.get("harness_error"), "completed": r.get("handoff_completed"),
         "safe_stop": r.get("safe_stop"), "state_unchanged": r.get("state_unchanged"),
         "drop_mm": r.get("core_drop_mm"), "unsupported": r.get("unsupported_steps_total"),
         "first_unsupported_t": r.get("first_unsupported_t"),
         "contacts": {k: int(sum((p or {}).get(k, 0) or 0 for p in ph.values())) for k in CONTACT_KEYS},
         "mag_missing": (r.get("magnets") or {}).get("steps_without_magnet_force"),
         "mag_tilt_deg": (r.get("magnets") or {}).get("max_near_tilt_deg"),
         "mag_perp": (r.get("magnets") or {}).get("near_perpendicular"),
         "audit_violations": len(r.get("audit_violations") or []),
         "resid_t0_deg": r.get("residual_t0_max_deg"), "resid_end_deg": r.get("residual_end_max_deg"),
         "wall_s": r.get("wall_s")}
    t["handoff_mm"], t["handoff_deg"] = rel(r, "cube_rel_B_H2_to_H6")
    t["hold_mm"], t["hold_deg"] = rel(r, "cube_rel_B_H6_to_HOLD")
    t["return_mm"], t["return_deg"] = rel(r, "cube_rel_A_R2_to_R6")
    t["giver_mm"], t["giver_deg"] = rel(r, "cube_rel_A_t0_to_H3")
    t["roundtrip_mm"], t["roundtrip_deg"] = rel(r, "cube_rel_A_t0_to_R6")
    t["hold2_mm"], t["hold2_deg"] = rel(r, "cube_rel_A_R6_to_HOLD2")         # P-173 step 1: A alone at the next grasp
    go = r.get("grasp_offset_mm") or {}
    t["grasp_offset_mm"] = go
    t["next_offset_norm_mm"] = None if "HOLD2" not in go else float(np.linalg.norm(go["HOLD2"]))
    t["next_grasp"] = r.get("next_grasp")
    lo = r.get("layer_offset_U_minus_D_deg") or {}
    t["layer_offset_H3"], t["layer_offset_H6"] = lo.get("H3"), lo.get("H6")
    t["fires"] = sorted({f["rule"] + "@" + f["phase"] for f in fires})
    t["fire_times"] = {f["rule"]: f["t"] for f in fires if f.get("t") is not None}
    t["online"] = [(o["rule"], o["phase"], o["ok"]) for o in r.get("online_decisions") or []]
    t["load_step_N"] = (st.get("A7_H5") or {}).get("load_step_N")
    t["a5_tau"] = (st.get("A5") or {}).get("max_tau_z_Nm")
    t["a5_tau_raw"] = (st.get("A5") or {}).get("max_tau_z_raw_Nm")
    t["a5_rate"] = (st.get("A5") or {}).get("max_dFdt_Nps")
    t["a3_end"] = (st.get("A3_H2H3") or {}).get("end_internal_N")
    t["a7e_load"] = (st.get("A7e") or {}).get("load_at_sep_N")
    return t


def mech_ok(t: dict) -> list[str]:
    """HD §6.4 signal 1 checks except 'no aborts' (reported separately). Returns the list of failed checks."""
    bad = []
    if t["harness_error"]:
        bad.append("harness_error")
    if not t["completed"]:
        bad.append("not completed")
    if t["unsupported"]:
        bad.append("unsupported steps")
    if t["drop_mm"] is not None and t["drop_mm"] > 1.0:
        bad.append("drop")
    if not t["state_unchanged"]:
        bad.append("state changed")
    if any(t["contacts"].values()):
        bad.append("judged contact " + ",".join(k for k, v in t["contacts"].items() if v))
    if t["mag_missing"] or t["mag_perp"] or (t["mag_tilt_deg"] or 0) > 5.0:
        bad.append("magnets")
    if t["audit_violations"]:
        bad.append("audit violations")
    for k, lm, ld in (("handoff", 1.0, 2.0), ("return", 1.0, 2.0), ("hold", 1.0, 1.0), ("hold2", 1.0, 1.0)):
        if t[k + "_mm"] is not None and (t[k + "_mm"] > lm or t[k + "_deg"] > ld):
            bad.append(f"{k} pose")
    if t["resid_end_deg"] is not None and t["resid_end_deg"] > 4.0:
        bad.append("cubie end > 4 deg")
    return bad


def main() -> None:
    d = HERE / (sys.argv[1] if len(sys.argv) > 1 else "pilot_runs")
    rows = []
    for f in sorted(d.glob("handoff_*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        block = f.stem.split("_")[-1]
        t = trial(r, block)
        t["mech_fail"] = mech_ok(t) if block[0] in "ABN" else None
        t["load_ok"] = None if t["load_step_N"] is None else abs(t["load_step_N"] - CUBE_W_N) <= LOAD_TOL_N
        rows.append(t)
    blocks = {}
    for t in rows:
        blocks.setdefault(t["block"], []).append(t)

    def mm(vals):
        v = [x for x in vals if x is not None]
        return None if not v else {"max": float(np.max(v)), "median": float(np.median(v)), "n": len(v)}

    summ = {}
    for b, ts in sorted(blocks.items()):
        s = {"n": len(ts), "seeds": [t["seed"] for t in ts]}
        for k in ("handoff_mm", "handoff_deg", "hold_mm", "hold_deg", "return_mm", "return_deg", "giver_mm",
                  "roundtrip_mm", "hold2_mm", "hold2_deg", "next_offset_norm_mm", "drop_mm", "resid_end_deg", "a5_tau", "a5_tau_raw", "a5_rate", "a3_end",
                  "a7e_load", "load_step_N", "wall_s"):
            s[k] = mm([t[k] for t in ts])
        s["growth_deg"] = mm([None if t["resid_end_deg"] is None else t["resid_end_deg"] - t["resid_t0_deg"]
                              for t in ts])
        s["trials_with_fires"] = sum(bool(t["fires"]) for t in ts)
        s["fires"] = {}
        for t in ts:
            for x in t["fires"]:
                s["fires"][x] = s["fires"].get(x, 0) + 1
        if b[0] in "ABN":
            s["mech_pass"] = sum(not t["mech_fail"] for t in ts)
            s["load_ok"] = sum(bool(t["load_ok"]) for t in ts)
            s["void"] = sum(bool(t["void"]) for t in ts)
        if b == "A3":
            s["realign_le_0p5"] = sum(t["layer_offset_H6"] is not None and abs(t["layer_offset_H6"]) <= 0.5
                                      for t in ts)
        if b == "F1":
            s["blocked_safe_stop"] = sum(bool(t["safe_stop"]) for t in ts)
        if b == "F5":
            s["flag_latency_s"] = [None if t["first_unsupported_t"] is None else
                                   {k: v - t["first_unsupported_t"] for k, v in t["fire_times"].items()} for t in ts]
        summ[b] = s
    (d / "pilot_summary.json").write_text(json.dumps({"trials": rows, "blocks": summ}, indent=1, default=float),
                                          encoding="utf-8")
    f3 = lambda x: "-" if x is None else f"{x:.3f}"  # noqa: E731
    for t in rows:
        print(f"{t['seed']} {t['block']:3s} done={t['completed']} ss={t['safe_stop']} st={t['state_unchanged']} "
              f"uns={t['unsupported']} ho={f3(t['handoff_mm'])}/{f3(t['handoff_deg'])} hold={f3(t['hold_mm'])} "
              f"ret={f3(t['return_mm'])}/{f3(t['return_deg'])} rt={f3(t['roundtrip_mm'])} h2={f3(t['hold2_mm'])} "
              f"off={t['grasp_offset_mm'].get('HOLD2')} res={f3(t['resid_end_deg'])} "
              f"lo6={f3(t['layer_offset_H6'])} tau={f3(t['a5_tau'])} load={f3(t['load_step_N'])} "
              f"fires={t['fires']} mech_fail={t['mech_fail']} err={t['harness_error']}")
    for b, s in summ.items():
        print(f"== {b}: " + json.dumps({k: v for k, v in s.items() if k != "seeds"}, default=float))


if __name__ == "__main__":
    main()
