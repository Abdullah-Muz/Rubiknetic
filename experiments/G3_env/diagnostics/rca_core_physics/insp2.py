import sys, numpy as np
tag=sys.argv[1]; mvsel=int(sys.argv[2]) if len(sys.argv)>2 else 0
z=dict(np.load(f"runs/{tag}.npz"))
ph=z["phase"]; mv=z["move"]
idx=np.where((mv==mvsel)&(ph>=2)&(ph<=7))[0]
print(" t      ph  core x   y     z  | padA0 rv x y z | padA0 dp mm   | padA1 rv      | tauCube padB x y z (mNm) | padA x y z | grav x y z | FnA  FnB  uq   uqd")
for i in idx[::10]:
    print(f"{z['t'][i]:.3f} {ph[i]} {z['core_rv'][i][0]:6.2f}{z['core_rv'][i][1]:6.2f}{z['core_rv'][i][2]:6.2f} |"
          f"{np.array2string(z['padA_rv'][i][0],precision=2,suppress_small=True)} {np.array2string(z['padA_dp'][i][0],precision=2,suppress_small=True)} {np.array2string(z['padA_rv'][i][1],precision=2,suppress_small=True)} |"
          f" {np.array2string(z['tauCube_padB'][i]*1e3,precision=0,suppress_small=True)} {np.array2string(z['tauCube_padA'][i]*1e3,precision=0,suppress_small=True)} {np.array2string(z['tauCube_grav'][i]*1e3,precision=0,suppress_small=True)} | {z['FnA'][i]:5.1f} {z['FnB'][i]:5.1f} {z['uq'][i]:6.1f} {z['uqd'][i]:6.1f}")
