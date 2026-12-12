import json, numpy as np, sys
D = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10/"
for s in (28147, 28148, 28150):
    r = json.load(open(D + f"s{s}.json"))
    print("=====", s, r["safe_stop"], r["failure_reason"], r["first_unsupported_t"], r["unsupported_steps_total"])
    print("ops", r["ops"][:30])
    print("A7d_log", json.dumps(r["A7d_log"]))
    print("handoff_logs keys", list(r["handoff_logs"].keys()))
    k = list(r["handoff_logs"].keys())[-1]
    print("last handoff", k, json.dumps(r["handoff_logs"][k])[:3000])
    print("state_label", r["state_label"], "missed", r["missed_detections"])
    t = np.load(D + f"s{s}.trace.npz"); print("trace files", {f: t[f].shape for f in t.files})
    z = np.load(D + f"s{s}.signals.npz"); print("sig files", len(z.files), z.files[:12])
    break
