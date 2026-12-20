"""Property-style record-level comparison verify_g4 vs criteria.py (main, pre-freeze). Scratch tool; writes only the
summary JSON given as argv[4]. argv: VERIFY_TOOLS_DIR CLONE_ROOT CMP_DIR OUT_JSON [N_RANDOM]"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[3])
import copy, json, random, collections
from common import load, bases, judge_both
V, C = load(sys.argv[1], sys.argv[2])
B = bases(sys.argv[2])
N_RANDOM = int(sys.argv[5]) if len(sys.argv) > 5 else 2000
rng = random.Random(20261220)

def turns(r): return [k for k in (r.get("turn_logs") or {}) if isinstance(r["turn_logs"][k], dict)]
def phases(r): return [k for k in (r.get("phases") or {}) if k != "SAFE_STOP"]
def tm(r, last=False):
    ts = turns(r); return r["turn_logs"][ts[-1 if last else 0]]["move"] if ts else {}
def ph(r, last=False):
    ps = phases(r); return r["phases"][ps[-1 if last else 0]] if ps else {}
def setp(d, k, v):
    if isinstance(d, dict): d[k] = v
def corrupt_state(s):
    if isinstance(s, dict) and isinstance(s.get("co"), list): s["co"][0] = (s["co"][0] + 1) % 3; s["co"][1] = (s["co"][1] + 2) % 3
def pose_shift(r):
    P = r.get("phase_end_core_pose") or {}
    for n in P:
        if n.startswith("H6_") and isinstance(P[n].get("B"), dict):
            P[n]["B"]["p_mm"][0] += 1.5; return
def a7d_drop(r):
    for a in r.get("A7d_log") or []:
        a["result"] = "drop"; return
def add_retry(r):
    for k, e in (r.get("handoff_logs") or {}).items():
        if isinstance(e, dict) and isinstance(e.get("attempts"), list) and e["attempts"]:
            e["attempts"].insert(0, dict(e["attempts"][0], A2_ok=False)); return

TAMPERS = {
    "turn_error": lambda r: setp(tm(r), "turn_error_deg", 2.5),
    "turn_error_last": lambda r: setp(tm(r, True), "turn_error_deg", 2.5),
    "oracle": lambda r: setp(tm(r, True), "observed_move", "D"),
    "state": lambda r: corrupt_state(tm(r).get("observed_state")),
    "drift": lambda r: setp(tm(r, True), "nontarget_drift_deg", 1.5),
    "pen_turn": lambda r: setp(tm(r), "pen_cubie_mm", 0.6),
    "causality": lambda r: (setp(tm(r), "t_tip_force_s", 9.0), setp(tm(r), "t_layer_motion_rel_core_s", 1.0)),
    "drive": lambda r: setp(tm(r), "drive_impulse_Nms", 0.0),
    "rollback": lambda r: setp(tm(r), "rollback_rot_deg", 1.5),
    "rollback_state": lambda r: setp(tm(r, True), "rollback_state_unchanged", False),
    "turn_contact": lambda r: setp(tm(r), "robot_table_max", 1),
    "core_slip": lambda r: setp(tm(r), "core_slip_mm", 1.2),
    "core_slip_first_rot_last": lambda r: (setp(tm(r), "core_slip_mm", 1.2), setp(tm(r, True), "turn_error_deg", -3.0)),
    "core_rot": lambda r: setp(tm(r, True), "core_rot_deg", 2.5),
    "r2_fired": lambda r: setp((r.get("turn_logs") or {}).get(turns(r)[0], {}).get("R2"), "fired", {"t": 1.0}) if turns(r) else None,
    "jam_in_turn": lambda r: setp(tm(r), "jam_stop", {"t": 1.0, "why": "ft"}),
    "turn_field_missing": lambda r: tm(r).pop("turn_error_deg", None),
    "phase_contact_last": lambda r: setp(ph(r, True), "robot_stand", 1),
    "phase_support_last": lambda r: setp(ph(r, True), "unsupported_steps", 3),
    "phase_contact_first": lambda r: setp(ph(r), "arm_arm", 1),
    "phase_pen_first": lambda r: setp(ph(r), "pen_cubie", 0.7),
    "support_total": lambda r: (r.__setitem__("unsupported_steps_total", 5), r.__setitem__("first_unsupported_t", 1.0)),
    "pose": pose_shift,
    "a7d_drop": a7d_drop,
    "retry": add_retry,
    "final_state": lambda r: corrupt_state(r.get("final_observed_state")),
    "missed": lambda r: r.__setitem__("missed_detections", [{"op": 3, "why": "carry audit"}]),
    "residual": lambda r: r.__setitem__("residual_end_max_deg", 4.2),
    "moves": lambda r: r.__setitem__("moves", "R2 L B2 F R B"),
    "t0_state": lambda r: corrupt_state(r.get("t0_observed_state")),
    "numerical": lambda r: r.__setitem__("numerical_failures", ["nan at 3.2 s"]),
    "magnets": lambda r: (r.get("magnets") or {}).__setitem__("near_perpendicular", 1),
    "model_audit": lambda r: (r.get("model_audit") or {}).get("actuators_on_cube", []).append("x"),
    "stand_drop": lambda r: ((r.get("t0") or {}).get("start") or {}).__setitem__("stand_drop_shift_mm", 1.2),
    "start_contact": lambda r: ((r.get("t0") or {}).get("start_contacts") or {}).__setitem__("robot_table", 1),
    "ops_short": lambda r: r.__setitem__("ops_completed", r["ops_completed"] - 1),
    "online_rule": lambda r: (r.get("online_rules") or {}).__setitem__("A7d", [0.15, 0.10]),
    "decision_flip": lambda r: (r["online_decisions"][0].__setitem__("ok", not r["online_decisions"][0].get("ok"))
                                if r.get("online_decisions") else None),
    "edit_audit": lambda r: r.__setitem__("audit_violations", ["qpos write"]),
}
REASONS = ["A7d: drop suspected", "A2/I1 failed", "A2/I1 failed (A separated)", "A2/I1 failed (A empty)", "jam_stop",
           "R2", "jam_stop+R2", "carry loss suspected", "carry/transit start discontinuity",
           "jam_stop+R2+A7d: drop suspected", "R2+jam_stop", "something new", "", "jam", "A7d: drop suspected+jam_stop"]
LABELS = dict(V.STOP_LABELS)

cases = []   # (name, rec, trial)
for tid, (r0, t0) in B.items():
    cases.append((f"{tid}|base", r0, t0))
    stopped = isinstance(r0.get("safe_stop"), dict)
    # A: stop reasons, labels, ops_completed offsets (F2)
    if stopped:
        for R in REASONS:
            for lab in ("reg", "other"):
                for d in (0, -1, 1):
                    for md in (False, True):
                        r = copy.deepcopy(r0)
                        want = V.stop_label(R) or "UNKNOWN"
                        r["safe_stop"]["reason"] = R
                        r["safe_stop"]["state"] = want if lab == "reg" else ("KNOWN" if want == "UNKNOWN" else "UNKNOWN")
                        r["ops_completed"] = r0["ops_completed"] + d
                        if md: r["missed_detections"] = [{"op": 2}]
                        cases.append((f"{tid}|stop={R}|{lab}|d={d}|md={md}", r, t0))
        r = copy.deepcopy(r0); r["safe_stop"] = None
        cases.append((f"{tid}|stop_removed", r, t0))
    # B: missed detections (F1)
    r = copy.deepcopy(r0); r["missed_detections"] = [{"op": 3, "why": "carry audit"}]
    cases.append((f"{tid}|missed", r, t0))
    # C: fault conversions (F3)
    ops = V.op_list(r0)
    for fid in ("TF1", "TF2", "TF3", "TF4", "TF5"):
        d7 = V.first_fault_op(ops, fid)
        cands = {d7}
        if stopped: cands.add(r0["safe_stop"].get("op"))
        for fop in sorted(x for x in cands if x is not None):
            for R in ([None] + REASONS if stopped else [None]):
                for d in ((0, -1) if stopped else (0,)):
                    r = copy.deepcopy(r0)
                    r["fault"] = {"id": fid, "op": fop, "op_kind": V.FAULT_OP_KIND[fid]}
                    if R is not None:
                        r["safe_stop"]["reason"] = R
                        r["safe_stop"]["state"] = V.stop_label(R) or "UNKNOWN"
                    r["ops_completed"] = r0["ops_completed"] + d
                    t = dict(t0, fault=fid, fault_op=fop)
                    cases.append((f"{tid}|{fid}@{fop}|stop={R}|d={d}", r, t))
    # D: single tampers and pairs
    names = list(TAMPERS)
    for n in names:
        r = copy.deepcopy(r0)
        try: TAMPERS[n](r)
        except Exception as e: continue
        cases.append((f"{tid}|t={n}", r, t0))
    if not stopped:
        for a in range(len(names)):
            for b in range(a + 1, len(names)):
                r = copy.deepcopy(r0)
                try: TAMPERS[names[a]](r); TAMPERS[names[b]](r)
                except Exception: continue
                cases.append((f"{tid}|t={names[a]}+{names[b]}", r, t0))
# E: random combos
keys = list(B)
for i in range(N_RANDOM):
    tid = rng.choice(keys); r0, t0 = B[tid]
    r = copy.deepcopy(r0); t = t0
    chosen = rng.sample(list(TAMPERS), rng.randint(1, 4))
    try:
        for n in chosen: TAMPERS[n](r)
    except Exception: continue
    tag = "+".join(chosen)
    if isinstance(r.get("safe_stop"), dict) and rng.random() < 0.5:
        R = rng.choice(REASONS); r["safe_stop"]["reason"] = R; r["safe_stop"]["state"] = V.stop_label(R) or "UNKNOWN"; tag += f"|stop={R}"
    if rng.random() < 0.2:
        fid = rng.choice(["TF1", "TF2", "TF3", "TF4", "TF5"]); fop = V.first_fault_op(V.op_list(r), fid)
        if fop is not None:
            r["fault"] = {"id": fid, "op": fop, "op_kind": V.FAULT_OP_KIND[fid]}; t = dict(t0, fault=fid, fault_op=fop); tag += f"|{fid}"
    cases.append((f"{tid}|rand{i}|{tag}", r, t))

stats = collections.Counter(); cats = collections.defaultdict(list); allrows = open(sys.argv[4] + ".rows.jsonl", "w")
for name, r, t in cases:
    try:
        j, b, row = judge_both(V, C, r, t)
    except Exception as e:
        stats["exception"] += 1; cats["exception: " + type(e).__name__ + " " + str(e)[:80]].append(name); continue
    stats["cases"] += 1
    if row.get("notes"): stats["agree_with_order_note"] += row["agree"]
    if row["agree"]:
        stats["agree"] += 1; continue
    allrows.write(json.dumps({"name": name, "diffs": row["diffs"], "mine": [j["first"], j["reason"], j["ids"]], "crit": [b["first_failing"], b["reason"], sorted(set(V.criteria_ids(b["failures"])))]}) + "\n")
    for dline in row["diffs"]:
        kind = dline.split(":")[0]
        stats["dis_" + kind] += 1
        if kind == "pass": key = f"pass: mine {j['pass']} crit {b['pass']}"
        elif kind == "reason": key = f"reason: mine {j['first']}->{j['reason']} crit {b['first_failing']}->{b['reason']}"
        elif kind == "first failing": key = f"first: mine {j['first']} crit {b['first_failing']}"
        else: key = dline[:160]
        cats[key].append(name)
summary = {"stats": dict(stats), "categories": {k: {"n": len(v), "examples": v[:6]} for k, v in
                                                sorted(cats.items(), key=lambda kv: -len(kv[1]))}}
json.dump(summary, open(sys.argv[4], "w"), indent=1)
print(json.dumps(summary["stats"]))
for k, v in list(summary["categories"].items())[:80]:
    print(f"{v['n']:6d}  {k}   e.g. {v['examples'][:2]}")
