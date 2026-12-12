import json, numpy as np
D = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10/"
r = json.load(open(D + "s28147.json"))
for ph in ("H3_11","H4_11","H3_13", "H4_13"):
    print(ph, json.dumps(r["phases"].get(ph))[:2500])
print(list(r["phase_end_core_pose"].keys())[-8:])
for ph in ("H3_13","H4_13"):
    print(ph, json.dumps(r["phase_end_core_pose"][ph]))
t = np.load(D + "s28147.trace.npz"); print(t["phases"][:40])
print([o for o in r["online_decisions"][-3:]])
print("stages", json.dumps(r["stages"][-3:])[:1500])
