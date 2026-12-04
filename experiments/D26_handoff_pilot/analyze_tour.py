"""D26 step 2 tour summary. Per tour record (<dir>/tour_*.json + trace_* + signals_*):
- per handoff k: the core's position change relative to the RECEIVER from the receiver's close to the end of its settle
  (trace columns: core in A's / B's gripper frame, mm), and the robot-signal rules re-evaluated with the handoff's
  phases mapped onto the pilot's names (B receives: H1..H5; A receives: R2..R5);
- per stage: the core's offset in the holder frame vs nominal, its world offset from C, and the cubie residual.
Writes <dir>/tour_summary.json. Usage: python analyze_tour.py tour_dev2
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import signals as SG  # noqa: E402

# trace columns (handoff.Handoff.step): t, phase, sup, f(4), core-in-A (3, mm), core-in-B (3, mm), core z, ft(3), ...
C_PA, C_PB = slice(7, 10), slice(10, 13)


def main() -> None:
    d = HERE / (sys.argv[1] if len(sys.argv) > 1 else "tour_dev2")
    out = {}
    for f in sorted(d.glob("tour_*.json")):
        if f.name == "tour_summary.json":
            continue
        tag = f.stem[len("tour_"):]
        r = json.loads(f.read_text(encoding="utf-8"))
        row = {k: r.get(k) for k in ("seed", "hold", "rezero", "handoffs_completed", "safe_stop", "state_unchanged",
                                     "unsupported_steps_total", "residual_end_max_deg", "harness_error", "wall_s")}
        row["contacts"] = {ph: {k: v for k, v in p.items() if k in ("robot_cube_nonpad", "arm_arm", "robot_table",
                                                                    "robot_stand", "robot_block", "cube_stand") and v}
                           for ph, p in (r.get("phases") or {}).items()}
        row["contacts"] = {k: v for k, v in row["contacts"].items() if v}
        row["magnets"] = {k: (r.get("magnets") or {}).get(k) for k in ("steps_without_magnet_force",
                                                                        "max_near_tilt_deg", "near_perpendicular")}
        row["online_failed"] = [o for o in r.get("online_decisions") or [] if not o["ok"]]
        row["stages"] = r.get("stages")
        tz = d / f"trace_{tag}.npz"
        per = {}
        if tz.exists():
            z = np.load(tz)
            tr, names = z["tr"], [str(x) for x in z["phases"]]
            ph = tr[:, 1].astype(int)

            def last(name, cols):
                if name not in names:
                    return None
                idx = np.where(ph == names.index(name))[0]
                return None if len(idx) == 0 else tr[idx[-1], cols]

            for k in range(1, 11):
                if f"H2_{k}" in names:                       # B received
                    a, b = last(f"H2_{k}", C_PB), last(f"H6_{k}", C_PB)
                    recv = "B"
                else:
                    a, b = last(f"R2_{k}", C_PA), last(f"R6_{k}", C_PA)
                    recv = "A"
                if a is not None and b is not None:
                    per[k] = {"receiver": recv, "slip_mm": float(np.linalg.norm(b - a)),
                              "delta_mm": (b - a).round(3).tolist()}
        sz = d / f"signals_{tag}.npz"
        if sz.exists():
            S, tare = SG.samples_from_export(np.load(sz))
            for k in range(1, 11):
                if f"H2_{k}" in S:
                    m = {p: S[f"{p}_{k}"] for p in ("H1", "H2", "H3", "H4", "H5") if f"{p}_{k}" in S}
                elif f"R2_{k}" in S:
                    m = {p: S[f"{p}_{k}"] for p in ("R2", "R3", "R4", "R5") if f"{p}_{k}" in S}
                else:
                    continue
                ev = SG.evaluate(m, tare, SG.THRESHOLDS[SG.ACTIVE])
                per.setdefault(k, {})["fires"] = sorted({x["rule"] + "@" + x["phase"] for x in ev["fires"]})
                st = ev["stats"]
                per[k]["A5"] = st.get("A5")
                per[k]["A7"] = st.get("A7_H5") or st.get("A7_R5")
        row["per_handoff"] = per
        out[tag] = row
    (d / "tour_summary.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    for tag, row in out.items():
        print(f"== {tag}: completed={row['handoffs_completed']} safe_stop={row['safe_stop']} "
              f"state_unchanged={row['state_unchanged']} unsupported={row['unsupported_steps_total']} "
              f"resid_end={row['residual_end_max_deg']} contacts={row['contacts']} mag={row['magnets']} "
              f"online_failed={len(row['online_failed'])} err={row['harness_error']}")
        for k, v in row["per_handoff"].items():
            a5 = v.get("A5") or {}
            print(f"   k={k} recv={v.get('receiver')} slip={v.get('slip_mm', float('nan')):.3f} mm "
                  f"fires={v.get('fires')} rate={a5.get('max_dFdt_Nps', float('nan')):.1f} "
                  f"tau={a5.get('max_tau_z_Nm', float('nan')):.3f} A7={(v.get('A7') or {}).get('load_step_N')}")
        for s in row["stages"] or []:
            print(f"   stage {s['k']} {s['holder']}: in-holder {s['core_in_holder_minus_nominal_mm']} "
                  f"world {s['core_world_minus_C_mm']} res {s['residual_max_deg']:.2f}")


if __name__ == "__main__":
    main()
