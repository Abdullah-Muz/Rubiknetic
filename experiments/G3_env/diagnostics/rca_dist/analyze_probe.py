"""Summarise probe_*.npz: per pulse, arm A / arm B displacement, arm B spring-force change, core shift and rotation
relative to arm A (pre-pulse mean -> 0.3-0.5 s after the pulse), arm A pad contact forces; and the reproduction check
against the stress-map / oracle baseline record of the same run."""
import glob, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
src = {"dist80_50712": "../oracle_dist80/baseline_runs/dist80_b1c_50712.json",
       "dist80_50715": "../oracle_dist80/baseline_runs/dist80_b1c_50715.json",
       "dist40_50701": "../stress_b1c/runs/dist40_b1c_50701.json", "dist80_50701": "../stress_b1c/runs/dist80_b1c_50701.json"}
out = {}
for f in sorted(H.glob("probe_*.npz")):
    key = f.stem[6:]
    z = np.load(f); tr = z["tr"]; C = {n: i for i, n in enumerate(z["cols"])}
    pm = json.loads(str(z["per_move"])); pul = json.loads(str(z["pulses"]))
    ref = json.loads((H / src[key]).read_text())
    same = ref["per_move"] == pm
    print(f"== {key} pass={bool(z['passed'])} reproduces_record={same} fail={json.loads(str(z['fail']))}")
    rows = []
    for mi in range(len(pm)):
        T = tr[tr[:, 0] == mi]; w = T[:, 1]
        pre, post = T[(w < 0) & (w >= -200)], T[(w >= 1000) & (w < 1400)]
        g = lambda X, a: X[:, C[a]:C[a] + 3]
        dA = np.linalg.norm(g(T, "Ax") - g(pre, "Ax").mean(0), axis=1) * 1e3
        dB = np.linalg.norm(g(T, "Bx") - g(pre, "Bx").mean(0), axis=1) * 1e3
        dS = np.linalg.norm(g(T, "Sx") - g(pre, "Sx").mean(0), axis=1)
        drel = np.linalg.norm(g(T, "Ax") - g(pre, "Ax").mean(0) - (g(T, "Bx") - g(pre, "Bx").mean(0)), axis=1) * 1e3
        core_end = g(post, "core_x_mm").mean(0) - g(pre, "core_x_mm").mean(0)
        rot_end = g(post, "rot_x_deg").mean(0) - g(pre, "rot_x_deg").mean(0)
        pad_pre, pad_pk = g(pre, "padA_n").mean(0), g(T, "padA_n").max(0)
        r = dict(move=pm[mi]["move"], dir=pul[mi]["dir"], peak_dA_mm=dA.max(), peak_dB_mm=dB.max(), peak_dA_minus_dB_mm=drel.max(),
                 peak_dSpringB_N=dS.max(), core_shift_mm=core_end.round(3).tolist(), rot_change_deg=rot_end.round(3).tolist(),
                 pad_pre=pad_pre.round(1).tolist(), pad_peak=pad_pk.round(1).tolist(),
                 move_core_rot=pm[mi]["core_rot_deg"], move_core_slip=pm[mi]["core_slip_mm"])
        rows.append(r)
        print(f" m{mi} {r['move']:3s} dir={np.round(r['dir'],2)} |dA|={r['peak_dA_mm']:.2f} |dB|={r['peak_dB_mm']:.2f} |dA-dB|={r['peak_dA_minus_dB_mm']:.2f} mm "
              f"dSpringB={r['peak_dSpringB_N']:.1f} N | pulse: core {r['core_shift_mm']} mm rot {r['rot_change_deg']} deg | pad n,t1,t2 pre {r['pad_pre']} peak {r['pad_peak']} | move rot {r['move_core_rot']:.2f} slip {r['move_core_slip']:.2f}")
    out[key] = {"reproduces_record": same, "pass": bool(z["passed"]), "pulses": rows}
(H / "probe_summary.json").write_text(json.dumps(out, indent=1, default=float))
