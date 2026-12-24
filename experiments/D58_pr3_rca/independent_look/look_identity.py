"""PR3 independent look, part 1: identity, hashes, times, own cube oracle, resume. Reads records only; imports no
scorer, executor or cube_logic code. Prints; writes nothing."""
import calendar, hashlib, json, re, time
from pathlib import Path
ROOT = Path("/mnt/c/dev/Rubiknetic")
P = ROOT / "experiments/E9_scored_g4/pilot_r3"
R = P / "run/results"
sha = lambda b: hashlib.sha256(b).hexdigest()
bad = []
def chk(ok, msg):
    if not ok: bad.append(msg)
iso = lambda t: time.strftime("%m-%dT%H:%M:%SZ", time.gmtime(t))

# ---- own cube model: stickers as (position, normal) integer vectors; a move rotates one layer (no cube_logic import)
AX = {"U": (0, 1, 0), "D": (0, -1, 0), "R": (1, 0, 0), "L": (-1, 0, 0), "F": (0, 0, 1), "B": (0, 0, -1)}
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
def rot_cw(v, a):                      # 90 deg clockwise seen from outside along axis a: v -> (v.a)a - a x v
    c = (a[1]*v[2]-a[2]*v[1], a[2]*v[0]-a[0]*v[2], a[0]*v[1]-a[1]*v[0])
    d = dot(v, a)
    return tuple(d * a[i] - c[i] for i in range(3))
def solved():
    return {(p, n): f for f, n in AX.items() for p in
            [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)] if dot(p, n) == 1}
def turn(s, m):
    a = AX[m[0]]
    for _ in range({"": 1, "2": 2, "'": 3}[m[1:]]):
        s = {((rot_cw(p, a), rot_cw(n, a)) if dot(p, a) == 1 else (p, n)): f for (p, n), f in s.items()}
    return s
CN = ["URF", "UFL", "ULB", "UBR", "DFR", "DLF", "DBL", "DRB"]      # Kociemba's published order
EN = ["UR", "UF", "UL", "UB", "DR", "DF", "DL", "DB", "FR", "FL", "BL", "BR"]
def cubies(s):
    def read(names, twist):
        perm, ori = [], []
        for nm in names:
            pos = tuple(sum(AX[f][i] for f in nm) for i in range(3))
            cols = "".join(s[(pos, AX[f])] for f in nm)
            j = next(k for k, x in enumerate(names) if sorted(x) == sorted(cols))
            perm.append(j)
            ori.append(cols.index(names[j][0]))
        return perm, ori
    cp, co = read(CN, 3); ep, eo = read(EN, 2)
    return {"cp": cp, "co": co, "ep": ep, "eo": eo}

led = [json.loads(x) for x in (R / "LEDGER.txt").read_text().splitlines()]
starts = [json.loads(x) for x in (R / "STARTS.txt").read_text().splitlines()]
man = json.loads((R / "MANIFEST.json").read_text())
tri = json.loads((P / "trials.json").read_text())["trials"]
chk([l["tid"] for l in led] == [f"s{s}" for s in range(28163, 28173)], "ledger order / set")
chk([t["tid"] for t in tri] == [l["tid"] for l in led], "ledger vs trials.json")
chk(sorted(x.name for x in (R / "PR3").iterdir()) == sorted(f"s{s}{e}" for s in range(28163, 28173)
    for e in (".json", ".signals.npz", ".trace.npz")), "PR3 folder holds other files")
msha = sha((R / "MANIFEST.json").read_bytes())
raw = (R / "STARTS.txt").read_bytes().splitlines(keepends=True)
for i, s in enumerate(starts):
    chk(s["manifest_sha256"] == msha, f"start {i+1} manifest hash")
    chk(s["prev_starts_sha256"] == sha(b"".join(raw[:i])), f"start {i+1} STARTS chain")
    chk(s["head"] == "49cac47f43b0bf17423104613ed25dc45f607c4a" and not s["frozen_porcelain"], f"start {i+1} head")
print("STARTS hash chain and manifest hash checked for", len(starts), "starts")

started = {s["k"]: calendar.timegm(time.strptime(s["time"][:19], "%Y-%m-%dT%H:%M:%S")) for s in starts}
print(f"{'tour':7}{'start':>6}{'written':>17}{'elapsed_s':>11}{'wall_s':>8}{'diff':>8}{'sim_s':>7} ops moves")
prev, prevk, hashes = None, None, {}
for l, t in zip(led, tri):
    b = (R / "PR3" / f"{l['tid']}.json").read_bytes()
    chk(sha(b) == l["sha256"], l["tid"] + " record hash")
    mt = [(R / "PR3" / f"{l['tid']}.json").stat().st_mtime]
    for k, h in l["arrays"].items():
        f = R / "PR3" / f"{l['tid']}.{k}.npz"
        chk(sha(f.read_bytes()) == h, f"{l['tid']} {k} hash"); hashes.setdefault(h, []).append(l["tid"])
        mt.append(f.stat().st_mtime)
    r = json.loads(b)
    planb = (ROOT / t["plan"]).read_bytes(); plan = json.loads(planb)
    for k, a, c in (("seed", r["seed"], t["seed"]), ("hold", r["hold"], "c1"), ("hold2", t["hold"], "c1"),
                    ("moves", r["moves"], t["sequence"]), ("plan moves", plan["meta"]["moves"], t["sequence"]),
                    ("plan path", r["plan"].endswith(t["plan"]), True), ("plan sha", r["plan_sha256"], sha(planb)),
                    ("manifest sha", man["artifacts"][t["plan"]], sha(planb)), ("draw", r["draw_seed"], t["draw_seed"]),
                    ("ops done", r["ops_completed"], len(plan["steps"])), ("n ops", len(r["ops"]), len(plan["steps"])),
                    ("fault", r["fault"], None), ("safe_stop", r["safe_stop"], None), ("void", r["void"], False),
                    ("load_retries", r["load_retries"], []), ("commit", r["start_head"], starts[0]["head"]),
                    ("start_k", r["start_k"], 1 if l["reconciled"] else l["start"])):
        chk(a == c, f"{l['tid']} {k}: {a} != {c}")
    want = []
    for s in plan["steps"]:
        want.append({"handoff": lambda: ("b" if s["edge"][3] == "B" else "a") + "_receive", "reorient": lambda: "carry",
                     "turn": lambda: "turn:" + s["move"]}[s["kind"]]())
    chk([re.sub(r"^turn.*?([UDLRFB]['2]?)$", r"turn:\1", o) for o in r["ops"]] == want, f"{l['tid']} op list != plan: {r['ops'][:6]} {want[:6]}")
    mv = t["sequence"].split(); s = solved()
    for (tag, tl), m in zip(sorted(r["turn_logs"].items(), key=lambda x: int(re.search(r"\d+", x[0]).group())), mv):
        s = turn(s, m); o = tl["move"]
        chk(o["observed_move"] == m, f"{l['tid']} {tag} observed {o['observed_move']} != {m}")
        chk({k: o["observed_state"][k] for k in ("cp", "co", "ep", "eo")} == cubies(s), f"{l['tid']} {tag} state")
    chk({k: r["final_observed_state"][k] for k in ("cp", "co", "ep", "eo")} == cubies(s), f"{l['tid']} final state")
    chk(len(r["turn_logs"]) == 6, l["tid"] + " turns")
    base = prev if prevk == r["start_k"] else started[r["start_k"]]
    el = mt[0] - base
    print(f"{l['tid']:7}{r['start_k']:>6}{iso(mt[0]):>17}{el:11.0f}{r['wall_s']:8.0f}{el-r['wall_s']:8.0f}{r['sim_time_s']:7.1f}{len(r['ops']):4} {t['sequence']}")
    prev, prevk = mt[0], r["start_k"]
print("ledger last modified", iso((R / "LEDGER.txt").stat().st_mtime), "last record", iso(prev))
print("sum wall_s start 3:", round(sum(json.loads((R/'PR3'/f's{s}.json').read_bytes())['wall_s'] for s in range(28165, 28173)), 1))
chk(all(len(v) == 1 for v in hashes.values()), "two tours share an array hash")
chk(len({t["sequence"] for t in tri}) == 10, "two tours share a sequence")
tmp = list((R / "_interrupted").iterdir())
print("_interrupted:", [(x.name, sha(x.read_bytes()) == led[0]["sha256"], x.stat().st_nlink) for x in tmp],
      "s28163.json nlink", (R / "PR3/s28163.json").stat().st_nlink)
# self-test of the cube model: (R U R' U') has order 6, R L' differs from L' R in nothing
s = solved()
for i in range(6):
    for m in ("R", "U", "R'", "U'"): s = turn(s, m)
    assert (s == solved()) == (i == 5)
print("own cube model self-test OK")
print("PROBLEMS:", len(bad)); [print("  ", b) for b in bad]
