import numpy as np, json, sys
for s in (50300,50301,50302,50303):
    for c in ('base','cage'):
        t=np.load(f'runs/t0_{c}_{s}_start.npy'); ev=json.load(open(f'runs/t0_{c}_{s}.json'))['events']
        marks=[0.3,0.8,1.5,2.3,2.6,3.1,3.3,3.8,4.0,4.6,4.9,5.4,6.0,t[-1,0]]
        row=[]
        for m in marks:
            i=np.argmin(abs(t[:,0]-m)); row.append(f"{t[i,0]:.1f}:{t[i,9]:+.2f}/{t[i,10]:+.2f}")
        print(s,c," ".join(row), "| t0", json.load(open(f"runs/t0_{c}_{s}.json"))["core_offset_world_mm"])
    print()
