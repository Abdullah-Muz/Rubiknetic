"""D65: the rough chances of whole_way.py again after aiming step 3 (P-271), and the raw counts beside them (INFERENCE; UNSCORED; post hoc; 2026-12-27).

  python -B whole_way_after_step3.py AIMING_RESULTS_FOLDER     (experiments/D62_g4_repairs/results on g4-repair-design)
"""
import json
import math
import sys

import numpy as np
import whole_way as Y

keys=("1 leave it","aiming, 1 leave it","aiming and 4 in one round","the round for aiming and 4 passes")
print("before (less .55, gone .45):",{k:round(v,2) for k,v in Y.ways().items() if k in keys})
for today in (0.15,0.5,0.6,0.8):
    for gone in (0.22,0.38,0.45):
        for al in (0.01307,):
            r=Y.ways(today=today,less=1.0,gone=gone)
            print(f"today {today} gone {gone}:",{k:round(r[k],2) for k in keys},"no way back:",round(Y.ways(today=today,less=1.0,gone=gone,back=False)["aiming and 4 in one round"],2),"aimed twist alone, 20 tours fail:",round(1-Y.twist_ok(today,gone,20),2))
B = sys.argv[1].rstrip('/') + '/'
d=json.load(open(B+'aim_data_2026-12-26.json')); r=json.load(open(B+'REPORT_aim_step3_2026-12-27.json'))
W=[np.linalg.norm(x['w']) for x in d['rows']]
a=[p['without the angle'] for p in r['pairs_deg']]; b=[p['with it'] for p in r['pairs_deg']]
def fit(x):
    x=np.array(x); best=None
    for k in np.linspace(.8,5,211):
        s=np.mean(x**k)**(1/k); ll=np.sum(np.log(k/s)+(k-1)*np.log(x/s)-(x/s)**k)
        if best is None or ll>best[0]: best=(ll,k,s)
    return best[1:]
rng=np.random.default_rng(1)
def fail(x,n=32,L=2.0): k,s=fit(x); return 1-(1-math.exp(-(L/s)**k))**n
def boot(x): 
    f=[fail(rng.choice(x,len(x))) for _ in range(400)]; return np.round(np.quantile(f,[.1,.5,.9]),2)
for name,x in (('today 37+27',W+a),('aimed 27',b),('without, same 27',a)):
    x=np.array(x); print(name,len(x),'over 2:',int((x>2).sum()),'shape/scale',np.round(fit(x),2),'32 turns: at least one over',round(fail(x),2),'80% range',boot(x),'by count alone',round(1-(1-(x>2).mean())**32,2))
