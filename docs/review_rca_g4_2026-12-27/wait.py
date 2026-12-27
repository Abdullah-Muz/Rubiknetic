import sys; sys.modules["mujoco"]=None
import json,numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation as Ro
E9=Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4"); D=Path("/mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs/out/aim3")
L=[]
fs=[(s,p.with_suffix("")) for s,f in (("D10","pilot_d10"),("PR2","pilot_r2"),("PR3","pilot_r3")) for p in sorted((E9/f/"run/results"/s).glob("s*.json"))]+[("AIM3",d/"SEALED_tour") for d in sorted(D.glob("d??????"))]
for s,b in fs:
    r=json.load(open(str(b)+".json")); 
    if r["hold"]!="c1": continue
    z=np.load(str(b)+".trace.npz"); tr,ph=z["tr"],[str(x) for x in z["phases"]]; pe=r["phase_end_core_pose"]; ks=list(pe)
    for a,k in zip(ks,ks[1:]):
        if k not in ph: continue
        q=tr[tr[:,1]==ph.index(k)]
        if len(q)<20: continue
        for h,own,oth in (("A",slice(3,5),slice(5,7)),("B",slice(5,7),slice(3,5))):
            if q[:,oth].max()==0 and q[:,own].min()>1:
                w=np.degrees(np.linalg.norm(Ro.from_matrix(np.array(pe[k][h]["R"])@np.array(pe[a][h]["R"]).T).as_rotvec())); t0=Ro.from_matrix(np.array(pe[a][h]["R"])@np.round(pe[a][h]["R"]).T).magnitude()*180/np.pi; L.append((w,s,r.get("tid",b.parent.name),k,h,q[-1,0]-q[0,0],t0))
L.sort(key=lambda x:-x[0]); print(len(L)); [print([x if isinstance(x,str) else round(float(x),2) for x in l]) for l in L[:8]]
L=[l for l in L if "carry" not in l[3]]; print(len(L),"without the carries"); [print([x if isinstance(x,str) else round(float(x),2) for x in l]) for l in L[:6]]; a_=[l for l in L if l[4]=="A"]; print(len(a_),"by arm A alone, second largest",a_[1][0])
c=[l for l in L if l[6]>1.5]; print("crooked above 1.5 at the start:",len(c),"of them moved more than 0.1:",sum(l[0]>.1 for l in c)); print("most crooked at start",[ [x if isinstance(x,str) else round(float(x),2) for x in l] for l in sorted(L,key=lambda x:-x[6])[:14]])
