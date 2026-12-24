import json,collections
R='/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run/results/PR3/'
D=collections.defaultdict(list)
for s in range(28163,28173):
    r=json.load(open(f'{R}s{s}.json'))
    for t,l in r['turn_logs'].items():
        D[(l.get('side','+x'),'half' if '2' in l['move']['move'] else 'quarter')].append((round(l['move']['pen_pad_mm'],3),s,t))
    for n,p in r['phases'].items():
        if not n.startswith('TURN'): D[('phase',n.split('_')[0])].append((round(p['pen_pad'],3),s,n))
for k,v in sorted(D.items()): print(k,len(v),'min',min(v)[0],'max',max(v))
print('turns over 0.5 mm:',sum(x[0]>.5 for k,v in D.items() if k[0]!='phase' for x in v),'over 1.5:',sum(x[0]>1.5 for k,v in D.items() if k[0]!='phase' for x in v))
