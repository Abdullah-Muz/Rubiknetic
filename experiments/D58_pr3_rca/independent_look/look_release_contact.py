import json,numpy as np
R='/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run/results/PR3/'
n=0;L=[];sd=0
for s in range(28163,28173):
    r=json.load(open(f'{R}s{s}.json')); tr=np.load(f'{R}s{s}.trace.npz')['tr']
    for a in r['A7d_log']:
        i=np.searchsorted(tr[:,0],a['t_decision']); f=tr[i,3:5].max(); sd+=1
        j=i+np.nonzero(tr[i:,3:5].max(1)>0)[0][0] if (tr[i:i+2000,3:5]>0).any() else None
        if f>0:
            k=i
            while tr[k,3:5].max()>0:k+=1
            L.append((round(float(tr[k,0]-a['t_decision']),3),s,a['k'],round(float(f),2),len(a['windows'])))
print(sd,'decisions; A still touching at the decision:',len(L)); print(sorted(L,reverse=True)[:12])
