"""P-195 follow-up: the six D10 pilot records judged by criteria.evaluate_record with the base code (67a8405, a temporary
detached worktree /mnt/c/dev/Rubiknetic_wt_d42base with the same third_party_cad and D8 table links, removed after the
run) and with this branch; and the verdict JSONs written by verdict_copy.sh (verdict.py --mode smoke on private copies
of the D10 results in ~/d42_verdict/{base,branch}; nothing written to the main tree). Output: d10_rejudge.json."""
import importlib.util, json, sys, glob
from pathlib import Path
import numpy as np
D10 = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10")
def load(root, name):
    sys.path.insert(0, f"{root}/src")
    spec = importlib.util.spec_from_file_location(name, f"{root}/experiments/E9_scored_g4/criteria.py")
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
A = load("/mnt/c/dev/Rubiknetic_wt_d42base", "crit_base")
B = load("/mnt/c/dev/Rubiknetic_wt_carryfix", "crit_branch")
out = {}
for f in sorted(D10.glob("s*.json")):
    rec = json.loads(f.read_text())
    tr = np.load(f.with_suffix(".trace.npz"), allow_pickle=True)
    t, ph = tr["tr"], list(tr["phases"]) if "phases" in tr.files else None
    ra = A.evaluate_record(json.loads(f.read_text()), trace=t, trace_phases=ph)
    rb = B.evaluate_record(json.loads(f.read_text()), trace=t, trace_phases=ph)
    out[f.stem] = {"pass": [ra["pass"], rb["pass"]], "n_failures": [len(ra["failures"]), len(rb["failures"])],
                   "identical_failures": ra["failures"] == rb["failures"],
                   "reason": [A.failure_reason(ra["failures"]) if ra["failures"] else None,
                              B.failure_reason(rb["failures"]) if rb["failures"] else None],
                   "d42_record": B.d42_record(rec), "missed_detections": rec.get("missed_detections")}
vs = {}
for lab in ("base", "branch"):
    p = glob.glob(f"/home/fwdev/d42_verdict/{lab}/run/verdict_runs/*.json")[0]
    v = json.load(open(p))
    vs[lab] = {k: v.get(k) for k in ("status", "records", "blocks", "clean", "per_turn_max (G4-1)",
                                     "per_handoff (G4-1)", "carries (reported, N-R3-2 A)")}
    vs[lab]["problems"] = v.get("problems")
same = {k: vs["base"][k] == vs["branch"][k] for k in vs["base"] if k != "problems"}
pb, pr = set(vs["base"]["problems"]), set(vs["branch"]["problems"])
res = {"records": out, "verdict_fields_equal": same,
       "problems_only_base": sorted(pb - pr), "problems_only_branch": sorted(pr - pb)}
Path("/mnt/c/dev/Rubiknetic_wt_carryfix/experiments/D42_carry_fixes/d10_rejudge.json").write_text(
    json.dumps(res, indent=1, default=str))
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "missed_detections"} for k, v in out.items()}, indent=0))
print("verdict fields equal:", same)
print("problems only base:", len(pb - pr), sorted(pb - pr)[:6]); print("problems only branch:", sorted(pr - pb)[:6])

# s28147 as the D42 executor would have recorded it: its C2_carry#2 carry audit (seq_tour.carry_audit on the recorded
# phase entries) as a missed detection; judged with the branch criteria (not part of the unchanged re-judge above).
sys.path.insert(0, "/mnt/c/dev/Rubiknetic_wt_carryfix/experiments/D28_g4_planner")
src = Path("/mnt/c/dev/Rubiknetic_wt_carryfix/experiments/D28_g4_planner/seq_tour.py").read_text()
import ast
t = ast.parse(src)
ns = {}
for n in t.body:
    if (isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "CARRY_AUDIT") or \
            (isinstance(n, ast.FunctionDef) and n.name == "carry_audit"):
        exec(compile(ast.Module(body=[n], type_ignores=[]), "seq_tour", "exec"), ns)
rec = json.loads((D10 / "s28147.json").read_text())
ops = [o.split(":")[0] for o in rec["ops"]]
names = [n for n in rec["phases"] if n.split("#")[0] in ("C1_park", "C2_carry", "C3_unpark")]
groups, cur = [], []
for n in names:
    if n.startswith("C1_park") and cur:
        groups.append(cur); cur = []
    cur.append(n)
groups.append(cur)
carry_ops = [i for i, o in enumerate(ops) if o == "carry"]
extra = []
for i, g in zip(carry_ops, groups):
    failed = ns["carry_audit"]([rec["phases"][x] for x in g], 0.5)
    if failed:
        extra.append({"op": i, "carry": [x for x in g if x.startswith("C2_carry")][0], "failed": failed})
r0 = B.evaluate_record(json.loads((D10 / "s28147.json").read_text()))
rec["missed_detections"] = list(rec.get("missed_detections") or []) + extra
r1 = B.evaluate_record(rec)
s47 = {"carry_audit_missed_detections": extra, "new_failures": [f for f in r1["failures"] if f not in r0["failures"]],
       "first_failing": [B.first_failing_criterion(r0["failures"]), B.first_failing_criterion(r1["failures"])],
       "reason": [B.failure_reason(r0["failures"]), B.failure_reason(r1["failures"])]}
res["s28147_with_d42_missed_detection"] = s47
Path("/mnt/c/dev/Rubiknetic_wt_carryfix/experiments/D42_carry_fixes/d10_rejudge.json").write_text(
    json.dumps(res, indent=1, default=str))
print("s28147:", json.dumps(s47, default=str))
