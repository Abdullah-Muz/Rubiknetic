import json
R = json.load(open("cache_rows.json"))
for r in R:
    if (r["rec"], r["ph"]) in [("s28146.json", "H4_3"), ("s28147.json", "H4_3"), ("s28147.json", "H4_13"), ("s28148.json", "H4_7")] or (r["rec"].startswith("tour_29878") and r["ph"] == "H4_3"):
        print(r["src"], r["rec"], r["ph"], "padA_z", round(r["padA_z"], 3), "A_above", r["A_from_above"])
res = json.load(open("results.json"))
for nm in ("C2c three-way + slope", "C2b suspect + rising slope->re-check", "C4p A effort plateau -> window"):
    for c in res["candidates"][nm]["rows"]["clean"]:
        if c["nwin"] > 1 or c["res"] == "drop": print(nm[:4], c["rec"][:20], c["ph"], c["res"], "nwin", c["nwin"], "m_decisive", round(c["m"], 3), "first", {k: round(v, 3) for k, v in c["first"].items()})
