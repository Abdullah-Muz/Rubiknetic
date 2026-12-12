"""D40 RCA: cube state at the A7d decision and through SAFE_STOP for the three A7d stops (trace only)."""
import json, numpy as np
D = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10/"
for s, k in ((28147, 13), (28148, 7), (28150, 5)):
    r = json.load(open(D + f"s{s}.json")); T = np.load(D + f"s{s}.trace.npz"); tr, phn = T["tr"], [str(p) for p in T["phases"]]
    a = [x for x in r["A7d_log"] if x["k"] == k][0]
    h3 = tr[tr[:, 1] == phn.index(f"H3_{k}")]; ss = tr[tr[:, 1] == phn.index("SAFE_STOP")]
    h4 = tr[tr[:, 1] == phn.index(f"H4_{k}")]
    ref = h3[-1]; idec = np.argmin(np.abs(tr[:, 0] - a["t_decision"])); end = ss[-1]
    allp = np.vstack([h4, ss])
    print(f"s{s} k={k} t_sep={a['t_sep']:.3f} t_dec={a['t_decision']:.3f} H4 end={h4[-1,0]:.3f} SAFE_STOP {ss[0,0]:.3f}-{end[0]:.3f}")
    print("  ops before:", r["ops"][max(0, r["safe_stop"]["op"] - 4):r["safe_stop"]["op"] + 1])
    for lab, x in (("t_decision", tr[idec]), ("SAFE_STOP end", end)):
        print(f"  {lab:14s} sup={int(x[2])} tipA={x[3:5].round(2)} tipB={x[5:7].round(2)} core_world-H3end_mm={(x[25:28]-ref[25:28]).round(3)} "
              f"coreInB-H3end_mm={(x[10:13]-ref[10:13]).round(3)} fz_noisefree={x[16]:.2f}")
    print(f"  over H4+SAFE_STOP: min sup={int(allp[:,2].min())}, min(tipB_l,tipB_r)={allp[:,5:7].min():.2f} N, "
          f"max |core_world - H3end| = {np.abs(allp[:,25:28]-ref[25:28]).max():.3f} mm, max |coreInB - H3end| = {np.abs(allp[:,10:13]-ref[10:13]).max():.3f} mm")
    print("  record: first_unsupported_t", r["first_unsupported_t"], "unsupported_steps_total", r["unsupported_steps_total"],
          "SAFE_STOP phase:", {q: r["phases"]["SAFE_STOP"].get(q) for q in ("min_support", "unsupported_steps", "robot_cube_nonpad", "cube_stand")},
          "state_valid_after", r.get("state_valid_after"), "state_matches_expected", r.get("state_matches_expected"))
