"""Looks up every handoff of D22's FIXED tours (baseline graph.json, B's holding grasp C1 at 14 mm) in the straddle
recheck's handoff results (B's C1 at 25 mm), next to the baseline. Writes results/tour_pairs.json."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
D22 = HERE.parents[1] / "D22_face_reach" / "results"
g = json.loads((D22 / "graph.json").read_text())
base = json.loads((D22 / "reach.json").read_text())["handoffs"]
strad = json.loads((HERE / "results" / "reach.json").read_text())["handoffs"]


def idx(H):
    return {(h["scenario"], h["holder"], h["hold_grasp"], h["receiver"], h["recv_grasp"]): h for h in H}


IB, IS = idx(base), idx(strad)
out = []
for run in g["runs"]:
    if run["scenario"] != "FIXED":
        continue
    prev = None
    for st in run["tour"]:
        m = re.match(r"(A|B) holds .*?\[(\S+);", st["state"])
        cur = (m.group(1), m.group(2))
        if st["step"] == "handoff":
            key = ("FIXED", prev[0], prev[1], cur[0], cur[1])
            b, s = IB.get(key), IS.get(key)
            row = {"families": run["families"], "holder": prev[0], "hold_grasp": prev[1], "receiver": cur[0],
                   "recv_grasp": cur[1]}
            for tag, h in (("base14", b), ("straddle25", s)):
                row[tag] = None if h is None else {k: h.get(k) for k in ("ok", "fail", "approach_clear_mm",
                                                                         "grasp_clear_mm", "margin_holder_deg",
                                                                         "margin_recv_deg")}
            out.append(row)
        prev = cur
(HERE / "results" / "tour_pairs.json").write_text(json.dumps(out, indent=1))
for r in out:
    f = lambda h: "MISSING (pads overlap or not solo-ok)" if h is None else (  # noqa: E731
        f"ok={h['ok']} fail={h['fail']} app={h['approach_clear_mm']:.1f} both={h.get('grasp_clear_mm') or float('nan'):.1f} mm "
        f"margins {h['margin_holder_deg']:.1f}/{h['margin_recv_deg']:.1f} deg")
    print(f"{r['families']:5s} {r['holder']}:{r['hold_grasp']:22s} -> {r['receiver']}:{r['recv_grasp']:22s}")
    print(f"      14 mm: {f(r['base14'])}\n      25 mm: {f(r['straddle25'])}")
