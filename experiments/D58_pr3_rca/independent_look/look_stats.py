"""PR3 independent look, part 5: what 0 failures support. Exact binomial, no data beyond counts and move lists."""
import json
from collections import Counter
u1 = lambda n: 1 - .05 ** (1 / n); u2 = lambda n: 1 - .025 ** (1 / n)
for q, n in (("handoffs", 164), ("turns", 60), ("carries", 51), ("tours", 10)):
    print(f"{q:9} 0/{n}: upper 95 % one-sided {100*u1(n):.2f} %, two-sided {100*u2(n):.2f} %")
print("per-operation failure rate if a tour (27.5 operations on average) is the unit:", f"{100*(1-(1-u1(10))**(1/27.5)):.2f} % one-sided upper")
for a, b, w in ((11, 1, "PR3 only, uniform prior"), (16, 1, "PR3 + PR2's five c1 tours (hold chosen after seeing them), uniform prior")):
    p = 1.
    for i in range(20): p *= (a + i) / (a + b + i)
    print(f"chance of 20 of 20 in a new run, {w}: {p:.2f}")
for f in (.01, .02, .05, .1, .2): print(f"  true tour failure rate {f:.2f}: chance of 10/10 {(1-f)**10:.2f}, of 20/20 {(1-f)**20:.2f}")
t = json.load(open("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/trials.json"))["trials"]
c = Counter(m for x in t for m in x["sequence"].split()); al = [f + s for f in "UDLRFB" for s in ("", "'", "2")]
print("moves:", {m: c[m] for m in al}, "| never turned:", [m for m in al if not c[m]])
