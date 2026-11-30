import sys, numpy as np
tag=sys.argv[1]; z=dict(np.load(f"runs/{tag}.npz"))
ph=z["phase"]; idx=np.where((ph>=1)&(ph<=7))[0]
for i in idx[::20]:
    print(f"{z['t'][i]:.2f} ph{ph[i]} core={np.round(z['core_rv'][i],2)} axisErr(coreU,Bgripper)={z['coreU_vs_Baxis_deg'][i]:.2f} act={np.round(z['act'][i],2)} uq={z['uq'][i]:.1f} padB_M={np.round(z['tauCube_padB'][i]*1e3,0)}")
