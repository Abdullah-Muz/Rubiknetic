"""Classify remaining disagreement rows of prop.py (scratch). argv: ROWS_JSONL"""
import sys, json, collections
rows = [json.loads(l) for l in open(sys.argv[1])]
def group(r):
    n = r["name"]
    if "|TF" in n or "TF1" in n.split("|")[-1] or any(p.startswith("TF") for p in n.split("|")): return "fault tour"
    if "|other|" in n: return "clean: stop state label not the registered one"
    if "|d=1|" in n or "|d=-1|" in n: return "clean: ops_completed != stop op (F2 shape)"
    return "clean: other"
G = collections.defaultdict(collections.Counter)
EX = {}
for r in rows:
    g = group(r)
    for d in r["diffs"]:
        k = d.split(":")[0] if not d.startswith("criterion ids") else d
        if d.startswith("reason") or d.startswith("first"): k = d
        G[g][k] += 1
        EX.setdefault((g, k), r["name"])
tot = collections.Counter(group(r) for r in rows)
print("rows with a disagreement:", len(rows), dict(tot))
for g in G:
    print("==", g)
    for k, n in G[g].most_common(40):
        print(f"  {n:5d}  {k[:170]}   e.g. {EX[(g, k)][:110]}")
