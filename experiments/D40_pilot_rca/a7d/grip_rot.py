"""D40 RCA: cube core orientation relative to A's and B's gripper frames at the end of H3_k (before A's release), for the
A-from-above releases: rotation vector (deg, in the gripper frame) from the nearest axis-aligned orientation."""
import json, os, itertools, numpy as np
P = "/mnt/c/dev/Rubiknetic/experiments/D40_pilot_rca/a7d/"
rows = json.load(open(P + "aapp_minus_z_detail.json"))
E = json.load(open(P + "earlier_tour_rows.json")); N = json.load(open(P + "pilot_d10_rows.json"))
D10 = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10"
dirs = {(x["rec"], x["k"]): x["dir"] for x in E}
dirs.update({(x["rec"], x["k"]): D10 for x in N})
perms = []
for p in itertools.permutations(range(3)):
    for s in itertools.product((1, -1), repeat=3):
        M = np.zeros((3, 3))
        for i in range(3): M[i, p[i]] = s[i]
        if np.linalg.det(M) > 0: perms.append(M)
def dev(R):
    R = np.array(R); best = None
    for M in perms:
        E_ = R @ M.T                      # residual rotation, expressed in the gripper frame
        ang = np.degrees(np.arccos(np.clip((np.trace(E_) - 1) / 2, -1, 1)))
        if best is None or ang < best[0]:
            w = np.array([E_[2, 1] - E_[1, 2], E_[0, 2] - E_[2, 0], E_[1, 0] - E_[0, 1]]) / 2
            best = (ang, np.degrees(w))
    return best
for r in rows:
    d = dirs[(r["rec"], r["k"])]
    rec = json.load(open(os.path.join(d, r["rec"])))
    pe = rec.get("phase_end_core_pose", {}).get(f"H3_{r['k']}")
    if pe is None:
        print(r["src"], r["rec"], r["k"], "no phase_end_core_pose"); continue
    a, b = dev(pe["A"]["R"]), dev(pe["B"]["R"])
    print(f"{r['src']:10s} {r['rec'][:24]:24s} k={r['k']:2d} mean_N={r['mean_N']:+.3f} tipA@sep={r['tipA@sep']} "
          f"core-in-A rot dev {a[0]:.2f} deg rotvec(A frame)={a[1].round(2)} | core-in-B dev {b[0]:.2f} rotvec(B)={b[1].round(2)} "
          f"| core-in-A p_mm={np.round(pe['A']['p_mm'], 2)}")
