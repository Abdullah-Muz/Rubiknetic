"""Paired cage-minus-base t0 core offset on dev seeds (UNSCORED, P-160). Usage: python paired.py ARM [BASEARM]"""
import json, glob, sys, statistics as st
arm = sys.argv[1] if len(sys.argv) > 1 else "cage"; base = sys.argv[2] if len(sys.argv) > 2 else "base"
def load(a):
    out = {}
    for f in glob.glob(f"runs/t0_{a}_5*.json"):
        d = json.load(open(f)); s = int(f.rsplit("_", 1)[1][:-5]); out[s] = d
    return out
B, C = load(base), load(arm)
dx, dy, rows = [], [], []
for s in sorted(set(B) & set(C)):
    ob, oc = B[s]["core_offset_world_mm"], C[s]["core_offset_world_mm"]
    dx.append(oc[0] - ob[0]); dy.append(oc[1] - ob[1])
    rows.append((s, B[s]["delta0_t0_deg"], C[s]["delta0_t0_deg"], ob, oc))
for s, db, dc, ob, oc in rows:
    print(f"{s} d0 {db:.2f}->{dc:.2f}  base x {ob[0]:+.2f} y {ob[1]:+.2f}  {arm} x {oc[0]:+.2f} y {oc[1]:+.2f}  delta x {oc[0]-ob[0]:+.2f} y {oc[1]-ob[1]:+.2f}")
if dx:
    print(f"n {len(dx)}  median dx {st.median(dx):+.2f} dy {st.median(dy):+.2f}  IQR dx {st.quantiles(dx,n=4)[0]:+.2f}..{st.quantiles(dx,n=4)[2]:+.2f} dy {st.quantiles(dy,n=4)[0]:+.2f}..{st.quantiles(dy,n=4)[2]:+.2f}")
    for nm, A in ((base, B), (arm, C)):
        xs = [A[s]["core_offset_world_mm"] for s in A]
        print(f"{nm}: n {len(xs)} median |off| {st.median([(o[0]**2+o[1]**2+o[2]**2)**.5 for o in xs]):.2f}  max {max((o[0]**2+o[1]**2+o[2]**2)**.5 for o in xs):.2f}  median d0 {st.median([A[s]['delta0_t0_deg'] for s in A]):.2f} max d0 {max(A[s]['delta0_t0_deg'] for s in A):.2f}")
