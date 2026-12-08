"""P-179 3b: attribute batch compile failures (results/compile_batch_k8_L6_greedy.json + kept per-sequence files) to edges."""
import json, collections
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
B = json.loads((HERE / "results" / "compile_batch_k8_L6_greedy.json").read_text())
cov = json.loads((HERE / "results" / "coverage_coax_L6.json").read_text())
new8 = [tuple(str(x) for x in e) for e, _ in cov["greedy_order"][:8]]
d22 = json.loads((HERE / "results" / "compiled" / "d22_tour.json").read_text())
fails, used_ok = collections.Counter(), collections.Counter()
detail = collections.defaultdict(list)
for r in B["records"]:
    s = json.loads((HERE / "results" / "compiled" / "batch_greedy" / f"seq_{B['meta']['seed0'] + r['j']}.json").read_text())
    if r["fail"] is None:
        for st in s["steps"]:
            used_ok[tuple(str(x) for x in st["edge"])] += 1
        continue
    st = s["steps"][r["fail"]["step"]]
    e = tuple(str(x) for x in st["edge"])
    fails[e] += 1
    p = s["ops"][-1]["plan"]
    if r["fail"]["kind"] == "carry":
        c = p["candidates"]
        info = ("ik" if any(x["ik"] for x in c) else "noIK",
                max([x.get("clear_m", -1) for x in c if x["ik"]], default=None),
                [x.get("worst_class") for x in c if x["ik"]])
    else:
        info = (p.get("fail"), {k: v for k, v in p.items() if k not in ("candidates", "chosen", "fail") and not isinstance(v, (list, dict))})
        cand = p.get("candidates") or []
        if cand:
            info += (max(cand, key=lambda x: x.get("clear_m", -1)).get("clear_m"), cand[0].get("worst_class"))
    # previous op that set A's posture
    prev = [o for o in s["ops"][:-1] if o["op"] in ("a_receive", "carry")]
    detail[e].append((r["j"], r["moves"], info, prev[-1]["plan"]["chosen"].get("gid", prev[-1]["plan"]["chosen"].get("q_grasp") and "transit") if prev else "G2 start"))
print("FAILED EDGE | n | in new8 | ok-sequence uses")
for e, n in fails.most_common():
    print(n, e, "NEW" if e in new8 else "run", used_ok[e])
    for d in detail[e][:4]:
        print("     ", d)
print("new8 uses in compiled-ok sequences:")
for e in new8:
    print("  ", used_ok[e], e)
