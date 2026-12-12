"""D40 RCA (read-only, numpy/json only): A7d timelines around A's release at every A->B handoff of the D10 pilot.
Trace columns (D26 handoff.Handoff.step): 0 t, 1 phase idx, 2 sup, 3-6 tip normal forces [A_l, A_r, B_l, B_r] (N, pads on
cubies), 7-9 core in A frame (mm), 10-12 core in B frame (mm), 13 core z (mm), 14-16 B F/T force world (noise-free, N),
17 qgA, 18 qgB, 19-21 A base world (mm), 22-24 B body world (mm), 25-27 core world (mm)."""
import json, sys, numpy as np
D = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10/"
SEEDS = [int(x) for x in sys.argv[1:]] or [28145, 28146, 28147, 28148, 28149, 28150]
VERBOSE = {28147: 13, 28148: 7, 28150: 5}
out = {}
for s in SEEDS:
    r = json.load(open(D + f"s{s}.json"))
    T = np.load(D + f"s{s}.trace.npz"); tr, phn = T["tr"], list(T["phases"])
    Z = np.load(D + f"s{s}.signals.npz"); tare = Z["tare"]
    rows = []
    for a in r["A7d_log"]:
        k = a["k"]; ph = f"H4_{k}"
        if a.get("t_sep") is None or f"{ph}|t" not in Z.files:
            rows.append({"k": k, "note": "no t_sep", **a}); continue
        st, sf, sap, spz = Z[f"{ph}|t"], Z[f"{ph}|f"], Z[f"{ph}|apA"], Z[f"{ph}|padA_z"]
        sapB = Z[f"{ph}|apB"]; stau = Z[f"{ph}|tau"]
        ts, td = a["t_sep"], a["t_decision"]
        w = (st >= ts - 1e-9) & (st < ts + 0.15 - 1e-9)
        m_sig = float(np.mean(sf[w, 2] - tare[2]))
        tt = tr[:, 0]
        wt = (tt >= ts - 1e-9) & (tt < ts + 0.15 - 1e-9)
        # pre-release reference: last 0.2 s before A's ramp (H3 end) and the phase start
        h4i = phn.index(ph); h4 = tr[tr[:, 1] == h4i]
        t_h4_0, t_h4_1 = h4[0, 0], h4[-1, 0]
        pre = tr[(tt >= t_h4_0 - 0.2) & (tt < t_h4_0)]
        endw = h4[h4[:, 0] > t_h4_1 - 0.2]
        # axes from positions: core - base ~ approach axis (core is ~174/188 mm along +z of each gripper frame)
        i0 = np.argmin(np.abs(tt - ts))
        axA = (tr[i0, 25:28] - tr[i0, 19:22]); axA /= np.linalg.norm(axA)
        axB = (tr[i0, 25:28] - tr[i0, 22:25]); axB /= np.linalg.norm(axB)
        hl = r["handoff_logs"].get(str(k), {})
        pads = r["phases"].get(f"P1_{k}", {}).get("pads", {})
        row = {"k": k, "result": a["result"], "mean_N_rec": a["mean_N"], "mean_N_resig": m_sig, "n_win": int(w.sum()),
               "mean_fz_trace_noisefree": float(np.mean(tr[wt, 16] - tare[2])),
               "padA_z": float(spz[0]), "sep_mm": a["sep_mm"],
               "A_approach_world": axA.round(3).tolist(), "B_approach_world": axB.round(3).tolist(),
               "B_pad_normal": pads.get("pad_normal"), "B_rolled_deg": pads.get("rolled_deg"),
               "fz_pre_H4": float(np.mean(pre[:, 16] - tare[2])) if len(pre) else None,
               "fz_end_H4": float(np.mean(endw[:, 16] - tare[2])),
               "tipA_win_mean": tr[wt, 3:5].mean(0).round(3).tolist(), "tipB_win_mean": tr[wt, 5:7].mean(0).round(3).tolist(),
               "tipA_pre": pre[:, 3:5].mean(0).round(3).tolist() if len(pre) else None,
               "tipB_pre": pre[:, 5:7].mean(0).round(3).tolist() if len(pre) else None,
               "tipB_end": endw[:, 5:7].mean(0).round(3).tolist(),
               "core_world_end_minus_pre_mm": (endw[-1, 25:28] - pre[-1, 25:28]).round(3).tolist() if len(pre) else None,
               "coreInB_end_minus_pre_mm": (endw[-1, 10:13] - pre[-1, 10:13]).round(3).tolist() if len(pre) else None,
               "Bbody_end_minus_pre_mm": (endw[-1, 22:25] - pre[-1, 22:25]).round(3).tolist() if len(pre) else None,
               "min_sup_H4": int(h4[:, 2].min()), "unsupported_rows_H4": int((h4[:, 2] == 0).sum()),
               "fuse": hl.get("fuse"), "B_target_offset_mm": hl.get("B_target_offset_mm"),
               "aperture_end_mm": (hl.get("attempts") or [{}])[-1].get("aperture_end_mm"),
               "H3": {kk: r["phases"].get(f"H3_{k}", {}).get(kk) for kk in ("B_comply_offset_mm", "null_tau")},
               "H4_contacts": {kk: r["phases"].get(ph, {}).get(kk) for kk in ("robot_cube_nonpad", "arm_arm", "cube_stand", "robot_stand")},
               "tauB_win_mean": stau[w].mean(0).round(4).tolist(),
               "f_xy_win_mean": (sf[w, :2] - tare[:2]).mean(0).round(3).tolist()}
        rows.append(row)
        if VERBOSE.get(s) is not None and (VERBOSE[s] == k or VERBOSE[s] - 2 == k or True):
            print(f"--- s{s} k={k} {a['result']} mean_N={a['mean_N']:.3f} padA_z={spz[0]:.3f} sepmm={a['sep_mm']} "
                  f"A_ax={axA.round(2)} B_ax={axB.round(2)} Bpad={pads.get('pad_normal')}")
            print("  dt_s   apA   apB  fz_sig  fz_tr  A_l   A_r   B_l   B_r  sup coreW_dz coreW_dx coreW_dy  cInB_d(x,y,z)  Bbody_dz")
            ref = tr[np.argmin(np.abs(tt - (ts - 0.5)))]
            for dt in np.arange(-0.5, 1.21, 0.05):
                i = np.argmin(np.abs(tt - (ts + dt))); j = np.argmin(np.abs(st - (ts + dt)))
                x = tr[i]
                print(f"  {dt:+.2f} {sap[j]:6.2f} {sapB[j]:5.2f} {sf[j,2]-tare[2]:+6.2f} {x[16]-tare[2]:+6.2f} "
                      f"{x[3]:5.2f} {x[4]:5.2f} {x[5]:5.2f} {x[6]:5.2f} {int(x[2])}  {x[27]-ref[27]:+6.3f} {x[25]-ref[25]:+6.3f} {x[26]-ref[26]:+6.3f}  "
                      f"{x[10]-ref[10]:+.3f},{x[11]-ref[11]:+.3f},{x[12]-ref[12]:+.3f}  {x[24]-ref[24]:+.3f}")
    out[s] = rows
for s, rows in out.items():
    for x in rows:
        print(s, json.dumps(x))
json.dump(out, open("/mnt/c/dev/Rubiknetic/experiments/D40_pilot_rca/a7d/a7d_pilot_rows.json", "w"), indent=1)
