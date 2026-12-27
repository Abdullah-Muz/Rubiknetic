import sys; sys.modules["mujoco"]=None
import json,numpy as np,pickle
from pathlib import Path
from scipy.spatial.transform import Rotation as Ro
b="/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28165"
r=json.load(open(b+".json")); pe=r["phase_end_core_pose"]; z=np.load(b+".trace.npz"); tr,ph=z["tr"],[str(x) for x in z["phases"]]
rv=lambda R: Ro.from_matrix(R).as_rotvec(degrees=True); tilt=lambda R: rv(np.array(R)@np.round(R).T)
ks=list(pe); i=next(j for j,k in enumerate(ks) if "t18" in k)
print("moves",r["moves"],"failure",r["failure_reason"],"recentre",[ (k,(v if not isinstance(v,(dict,list)) else "...")) for k,v in (r["recentre"] if isinstance(r["recentre"],dict) else {}).items()][:8])
for k in ks[i-5:i+9]:
    a=pe[k]["A"]; bb=pe[k]["B"]; m=tr[:,1]==ph.index(k) if k in ph else np.zeros(len(tr),bool); q=tr[m]
    print(f"{k:12s} t end {pe[k]['t']:.1f} dur {q[-1,0]-q[0,0] if len(q) else 0:.1f} in A tilt",tilt(a["R"]).round(2),"p",np.round(a["p_mm"],2),"| in B tilt",tilt(bb["R"]).round(2),"p",np.round(bb["p_mm"],1),"support",sorted(set(q[:,2].astype(int))) if len(q) else "")
k=next(x for x in ks if x.startswith("TP_t18")); m=tr[:,1]==ph.index(k); q=tr[m]
print("columns at start",q[0].round(2),"\nat end",q[-1].round(2))
for j in np.linspace(0,len(q)-1,16).astype(int): print(q[j,0].round(2),"cube in A",q[j,7:10].round(3),"f",q[j,3:6].round(3) if q.shape[1]>5 else "","rest",q[j,13:28].round(3))
