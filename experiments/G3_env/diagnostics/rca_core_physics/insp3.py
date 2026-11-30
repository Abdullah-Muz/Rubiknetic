import sys, numpy as np, json
tag=sys.argv[1]
z=dict(np.load(f"runs/{tag}.npz")); meta=json.load(open(f"runs/{tag}.json"))
src=meta["sources_H"]
ph=z["phase"]; mv=z["move"]; t=z["t"]
for m in sorted(set(mv[mv>=0])):
  for code,name in ((3,"P4"),(4,"P5"),(5,"P6")):
    idx=np.where((mv==m)&(ph==code))[0]
    if len(idx)<3: continue
    tau=z["tauH"][idx]   # n,src,3
    print(f"move {m} {name}: mean torque on H (mN.m, core axes x,y,z) by source:")
    for k,s in enumerate(src):
        v=tau[:,k,:].mean(0)*1e3
        if np.abs(v).max()>0.5: print(f"   {s:7s} {np.round(v,1)}")
    print("   cube from padB", np.round(z["tauCube_padB"][idx].mean(0)*1e3,1), " grav", np.round(z["tauCube_grav"][idx].mean(0)*1e3,1))
  idx=np.where((mv==m)&(ph>=2)&(ph<=6))[0]
  c=z["core_rv"][idx]; tt=t[idx]
  rate=np.linalg.norm(np.gradient(c[:,:2],tt,axis=0),axis=1)
  w=np.abs(z["uqd"][idx]); M=np.linalg.norm(z["tauCube_padB"][idx][:,:2],axis=1); Tz=np.abs(z["tauH"][idx][:,0,2])
  print(f" move {m} P3-P7 corr(tilt rate, |layer speed|)={np.corrcoef(rate,w)[0,1]:.2f}  corr(tilt rate,|B bending moment|)={np.corrcoef(rate,M)[0,1]:.2f}  corr(tilt rate,|padA z torque|)={np.corrcoef(rate,Tz)[0,1]:.2f} corr(tilt rate, |M|*|w|)={np.corrcoef(rate,M*w)[0,1]:.2f}")
