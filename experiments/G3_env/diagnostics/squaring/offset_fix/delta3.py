"""Paired x/y/z t0 offset deltas and delta0 between two arm tags (UNSCORED dev). Usage: python delta3.py ARM REF"""
import json, glob, sys, statistics as st
def L(a): return {int(f.rsplit('_', 1)[1][:-5]): json.load(open(f)) for f in glob.glob(f'runs/t0_{a}_5*.json')}
X, Y = L(sys.argv[1]), L(sys.argv[2]); s = sorted(set(X) & set(Y))
D = [[X[k]['core_offset_world_mm'][i] - Y[k]['core_offset_world_mm'][i] for k in s] for i in range(3)]
q = lambda v: st.quantiles(v, n=4) if len(v) > 1 else [v[0]] * 3
print(sys.argv[1], '-', sys.argv[2], 'n', len(s), ' '.join('%s med %+.3f iqr %+.2f..%+.2f' % (c, st.median(v), q(v)[0], q(v)[2]) for c, v in zip('xyz', D)))
print('delta0 med %.2f vs %.2f, max %.2f vs %.2f' % (st.median([X[k]['delta0_t0_deg'] for k in s]), st.median([Y[k]['delta0_t0_deg'] for k in s]),
      max(X[k]['delta0_t0_deg'] for k in s), max(Y[k]['delta0_t0_deg'] for k in s)))
for k in s:
    mb = [e for e in X[k]['events'] if e[0] == 'move_base']
    if mb: print(k, 'base moved', mb[0][3], 'core moved', mb[0][4]); break
