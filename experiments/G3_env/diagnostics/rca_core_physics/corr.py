import csv, json, glob, numpy as np
rows={int(r['seed']):r for r in csv.DictReader(open('t0_probe.csv'))}
B={}
for f in glob.glob('../b0_merged_recheck/ep_*.json'):
    r=json.load(open(f)); pm=r.get('g2_per_move') or []
    if pm: B[r['seed']]=(pm, r['g2_trial']['core_rot_total_deg'], r['info']['g2_pass'])
out=[]
for s,r in sorted(rows.items()):
    if s not in B: continue
    pm,tot,ps=B[s]
    mv1=pm[0]['move']; th={'U':90,"U'":90,'U2':180}[mv1]
    dB=float(r['coreU_vs_Bnominal_axis_deg']); dA=float(r['coreU_vs_Agripper_axis_deg'])
    pred=2*np.sin(np.radians(th)/2)*dB
    out.append((s,ps,mv1,dB,dA,pred,pm[0]['core_rot_deg'],tot,float(r['settle_rot_deg']),float(r['p0_Fn_Elayer']),float(r['p0_Fn_Dlayer']),float(r['p1_Fn_Elayer']),float(r['p1_Fn_Dlayer'])))
print("seed pass mv1 axisErr_vsB axisErr_vsA pred_rigid(2sin(th/2)d) rot_mv1 rot_total settle_rot  p0 E/D  p1 E/D (N)")
for o in out: print("%d %5s %3s %6.2f %6.2f %6.2f %6.2f %6.2f %6.2f   %5.1f/%5.1f %5.1f/%5.1f"%o)
A=np.array([o[3:8] for o in out],float)
print("n=",len(out))
print("corr(axisErr_vsB, rot_mv1)=%.2f  corr(pred, rot_mv1)=%.2f  corr(axisErr_vsA, rot_mv1)=%.2f corr(axisErr_vsB,total)=%.2f"%(np.corrcoef(A[:,0],A[:,3])[0,1],np.corrcoef(A[:,2],A[:,3])[0,1],np.corrcoef(A[:,1],A[:,3])[0,1],np.corrcoef(A[:,0],A[:,4])[0,1]))
k=np.sum(A[:,2]*A[:,3])/np.sum(A[:,2]**2); res=A[:,3]-k*A[:,2]
print("LSQ rot_mv1 = k*pred, k=%.2f, R2=%.2f"%(k,1-np.sum(res**2)/np.sum((A[:,3]-A[:,3].mean())**2)))
fail=np.array([not o[1] for o in out])
print("axisErr_vsB: fail mean %.2f (min %.2f) ; pass mean %.2f (max %.2f)"%(A[fail,0].mean(),A[fail,0].min(),A[~fail,0].mean(),A[~fail,0].max()))
for thr in (1.0,1.5,2.0):
    pr=A[:,0]>thr
    print(f"thr {thr}: predicted-fail {pr.sum()} ; TP {np.sum(pr&fail)} FP {np.sum(pr&~fail)} FN {np.sum(~pr&fail)}")
import csv as C
w=C.writer(open('t0_axis_vs_b0.csv','w',newline='')); w.writerow(["seed","b0_pass","move1","axis_err_vs_B_nominal_deg","axis_err_vs_A_gripper_deg","rigid_prediction_deg","b0_core_rot_move1_deg","b0_core_rot_total_deg","settle_rot_deg","p0_Fn_E","p0_Fn_D","p1_Fn_E","p1_Fn_D"])
for o in out: w.writerow([round(x,3) if isinstance(x,float) else x for x in o])
