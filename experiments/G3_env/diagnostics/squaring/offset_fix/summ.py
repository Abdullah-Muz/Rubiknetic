import json,glob,re
rows={}
for f in sorted(glob.glob('runs/t0_*.json')):
    d=json.load(open(f)); tag=f.split('/')[-1][3:-5]; arm,seed=tag.rsplit('_',1)
    sp=d['pad_split_N']; pads={}
    for k,v in sp.items(): p,r=k.split('_'); pads.setdefault(p,{})[r]=v
    split=sum(max(r.values())/max(sum(r.values()),1e-9) for r in pads.values())/max(len(pads),1)
    o=d['core_offset_world_mm']; n=sum(x*x for x in o)**.5
    rows.setdefault(arm,[]).append((seed,d['delta0_t0_deg'],split,o,n))
for arm,v in rows.items():
    print(f"{arm:14s}", '  '.join(f"{s}: d0 {d0:.2f} sp {sp:.2f} x {o[0]:+.2f} y {o[1]:+.2f} |{n:.2f}|" for s,d0,sp,o,n in v))
