"""List-level property check (scratch): random failure lists in criteria.py's string form; criteria.py (main, pre-freeze)
first_failing_criterion / failure_reason vs verify_g4's failure_reason + compare(order_rule). argv: VDIR CLONE CMPDIR [N]"""
import sys, random, collections, json
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[3])
from common import load
from pathlib import Path
V, C = load(sys.argv[1], sys.argv[2])
rule = V.criteria_order_rule(Path(sys.argv[2])) if hasattr(V, "criteria_order_rule") else "text"
N = int(sys.argv[4]) if len(sys.argv) > 4 else 20000
rng = random.Random(7)
IDS = list(V.CRITERIA_ORDER)
STOPS = ["A7d: drop suspected", "A2/I1 failed", "jam_stop", "jam_stop+R2", "R2", "carry loss suspected",
         "carry/transit start discontinuity", "A2/I1 failed (A empty)", "A2/I1 failed (A separated)", "something new"]
stats = collections.Counter(); cats = collections.Counter(); ex = {}
def run(lst, s6=False):
    b = {"pass": False, "failures": lst, "first_failing": C.first_failing_criterion(lst), "reason": C.failure_reason(lst)}
    ids = sorted(set(V.criteria_ids(lst)), key=lambda c: V._RANK[c])
    first, reason = V.failure_reason(ids)
    a = {"pass": False, "ids": ids, "first": first, "reason": reason}
    row = V.compare({"x": a}, {"x": b}, True, rule)[0] if hasattr(V, "criteria_order_rule") else \
        V.compare({"x": a}, {"x": b}, True)[0]
    stats["lists" + ("_tf1" if s6 else "")] += 1
    if row["agree"]:
        stats["agree" + ("_tf1" if s6 else "")] += 1
        stats["agree_with_note"] += bool(row.get("notes"))
    for d in row["diffs"]:
        k = ("TF1 " if s6 else "") + d
        cats[k] += 1; ex.setdefault(k, lst)
# every single id, every ordered pair, then random lists; clean-tour stopped lists carry the SAFE_STOP strings
for c in IDS:
    run([f"[{c}] x"])
for x in IDS:
    for y in IDS:
        if x != y: run([f"[{x}] a", f"[{y}] b"])
for i in range(N):
    k = rng.randint(1, 6)
    lst = [f"[{rng.choice(IDS)}] m{j}" for j in range(k)]
    if rng.random() < 0.4:
        R = rng.choice(STOPS)
        lst = [f"[5.1 ops-recorded] SAFE_STOP {{'op': 7, 'reason': '{R}'}} is not a stop the fault rules allow"] + lst + \
              ["[5.4 ops-completed] 7 of 20", f"[5.4 safe-stop] safe_stop = {{'reason': '{R}'}}"]
    rng.shuffle(lst) if rng.random() < 0.3 else None
    run(lst)
for i in range(N // 4):   # TF1 S6 re-statements of 5.3 / 5.4 ids
    k = rng.randint(1, 4)
    lst = [f"[5.5 S6 / {rng.choice([c for c in IDS if c[:3] in ('5.3', '5.4')])}] m{j}" for j in range(k)]
    if rng.random() < 0.5: lst.append(f"[{rng.choice(IDS)}] z")
    run(lst, True)
print(json.dumps(dict(stats)), "order rule:", rule)
for k, n in cats.most_common(30):
    print(f"{n:6d}  {k[:150]}   e.g. {ex[k][:3]}")
