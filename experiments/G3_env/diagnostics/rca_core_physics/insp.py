import sys, json, numpy as np
from rubiknetic.cube_logic.geometric import HOME_POSITIONS
tag=sys.argv[1]
z=dict(np.load(f"runs/{tag}.npz")); H=np.array(HOME_POSITIONS)
ph=z["phase"]; mv=z["move"]
for m in sorted(set(mv[mv>=0])):
    idx=np.where((mv==m)&(ph==4))[0]
    if len(idx)==0: continue
    a,b=idx[0]-1,idx[-1]
    print(f"move {m} P5 t {z['t'][a]:.3f}-{z['t'][b]:.3f} core d(x,y,z)=",np.round(z['core_rv'][b]-z['core_rv'][a],3))
    d=z['cub_rv'][b]-z['cub_rv'][a]
    for i,h in enumerate(H):
        nz=np.count_nonzero(h)
        kind={1:'centre',2:'edge',3:'corner'}[nz]
        if h[2]==1 and nz>1: continue
        print(f"  {str(tuple(h)):12s} {kind:6s} d(x,y,z)={np.round(d[i],3)}")
