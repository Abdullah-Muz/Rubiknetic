"""D26 development analysis: per run, the mechanics (audit channel) and the robot-signal rules re-evaluated offline
under each threshold set in signals.THRESHOLDS (from the exported samples). Writes <dir>/dev_summary.json.
Usage (WSL): python analyze_dev.py dev_runs3
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import signals as SG  # noqa: E402


def main() -> None:
    d = HERE / (sys.argv[1] if len(sys.argv) > 1 else "dev_runs3")
    out = {}
    for f in sorted(d.glob("handoff_*.json")):
        tag = f.stem[len("handoff_"):]
        r = json.loads(f.read_text())
        row = {k: r.get(k) for k in ("seed", "fault", "giver_kp_mode", "regrasp_correct", "regrasp",
                                     "handoff_completed",
                                     "safe_stop", "first_unsupported_t", "state_unchanged", "core_drop_mm",
                                     "unsupported_steps_total", "residual_end_max_deg", "harness_error",
                                     "hold", "start_mode", "delta_deg", "void")}
        lo = r.get("layer_offset_U_minus_D_deg") or {}
        row["layer_offset_deg"] = {k: round(v, 3) for k, v in lo.items() if k in ("t0", "H3", "H4", "H6", "HOLD", "R6")}
        row["giver_kp_mode"] = row["giver_kp_mode"] or "iso (pre-flag code)"
        for k in ("cube_rel_A_t0_to_H3", "cube_rel_B_H2_to_H6", "cube_rel_B_H6_to_HOLD", "cube_rel_A_R2_to_R6",
                  "cube_rel_A_t0_to_R6"):
            v = r.get(k)
            row[k] = None if v is None else {"slip_mm": round(v["slip_mm"], 3), "rot_deg": round(v["rot_deg"], 3),
                                             "d_mm": v["delta_mm_in_frame"]}
        mag = r.get("magnets") or {}
        row["magnets_missing"] = mag.get("steps_without_magnet_force")
        row["online"] = r.get("online_decisions")
        row["regrasp"] = {k: v for k, v in (r.get("phases", {}).get("R1") or {}).items() if k.startswith("regrasp")}
        sf = d / f"signals_{tag}.npz"
        if sf.exists():
            S, tare = SG.samples_from_export(np.load(sf))
            row["rules"] = {}
            for name, th in SG.THRESHOLDS.items():
                ev = SG.evaluate(S, tare, th)
                row["rules"][name] = {"fires": sorted({x["rule"] + "@" + x["phase"] for x in ev["fires"]}),
                                      "first_fire": [(x["rule"], x["phase"], x["t"]) for x in ev["fires"]]}
                row["rules"][name + "_stats"] = ev.get("stats")
        out[tag] = row
    (d / "dev_summary.json").write_text(json.dumps(out, indent=1, default=float))
    for tag, row in out.items():
        print(f"== {tag}: fault={row['fault']} kp={row['giver_kp_mode']} corr={row['regrasp'] or row['regrasp_correct']} "
              f"completed={row['handoff_completed']} safe_stop={row['safe_stop']} err={row['harness_error']}")
        print(f"   hold={row['hold']} start={row['start_mode']} delta={row['delta_deg']} void={row['void']} "
              f"layer_offset={row['layer_offset_deg']}")
        print(f"   state_unchanged={row['state_unchanged']} drop_mm={row['core_drop_mm']} "
              f"unsupported={row['unsupported_steps_total']} first_unsup_t={row['first_unsupported_t']} "
              f"mag_missing={row['magnets_missing']} resid_end={row['residual_end_max_deg']}")
        for k in ("cube_rel_A_t0_to_H3", "cube_rel_B_H2_to_H6", "cube_rel_B_H6_to_HOLD", "cube_rel_A_R2_to_R6",
                  "cube_rel_A_t0_to_R6"):
            if row[k]:
                print(f"   {k}: {row[k]}")
        if row["regrasp"]:
            print(f"   regrasp: {row['regrasp']}")
        for o in row["online"] or []:
            print(f"   online {o['rule']}@{o['phase']} ok={o['ok']} ap={o['aperture_end_mm']:.2f} band={o['band']}"
                  + (f" witness={o['witness_max_dF_N']:.2f}" if "witness_max_dF_N" in o else ""))
        for name in SG.THRESHOLDS:
            if "rules" in row:
                print(f"   {name}: fires {row['rules'][name]['fires']}")
                print(f"      first: {row['rules'][name]['first_fire']}")
        if "rules" in row:
            print(f"   {SG.ACTIVE} stats: {json.dumps(row['rules'][SG.ACTIVE + '_stats'], default=float)[:900]}")


if __name__ == "__main__":
    main()
