"""D45 (OFFLINE; design only, nothing is run): deterministic proposal of the drop-injection trial list from
plan_b_receives.json (list_handoffs.py) and the D10 records. Writes trials_proposed.json and select_trials_out.txt.

Rules (fixed here, before any run; PROPOSAL until the user approves):
- Seeds: development seeds only (P-193 (b): every seed with a repository record is development data). seq_tour's own
  guard admits 29875-29899 and 28100-28199; the D26 single-handoff executor admits 29810-29899. Pools used here:
  seq_tour 28100-28150 then 29875-29899 (76 seeds, all with records); D26 singles 29810-29874 (all with records).
  NEVER 28151-28199 (reserved for the round-2 pilot; asserted) and never the G4 scored blocks (33000+).
  Each seed is used at most once inside D45 for seq_tour trials (a trial = seed + plan + target op + fault).
- Plans: compiled development plans (results/compiled/{pilot_d10, dev, batch, batch_greedy}, d22_tour.json). Excluded
  before the target op: a carry the D42 P1 scan flags (J3 wrap, P-193 root cause ii), carry edge 6 (P-184: robot-stand
  contact), turn edge 5 (thin core-rotation margin; excluded by the fault pilot rule). One target op per plan.
- Class A/D (TF5 at an E_z receive; existing machinery): target = the plan's earliest E_z b_receive with a turn before
  it (P-181 placement guard in seq_tour.run). Priority 1: the D10 seed/plan pairs (their prefixes are bit-checkable
  against the D10 records, and two are the A7d false-positive handoffs, s28148 k7 and s28150 k5); priority 2: 29899 c1
  with d22_tour.json (prefix checkable against seq_dev/p184/regress); then the batch plans by estimated end time.
  Holds alternate c1 / straddle. 30 trials; stage 0 = the first 10.
- Clean E_z set (specificity, held-out): (i) the clean twin (fault None, same seed/plan, stop after the target
  handoff) of every class A/D batch trial; (ii) the k = 1 E_z receive of every plan that starts with A's carry to the
  from-above grasp (cheapest prefixes); (iii) further batch plans' earliest E_z receive, to 60.
- Class B (B grip force setting 10 N, the G2 minimum): B1 A-from--x = D26 handoff.py --fault F3 (existing), 10 seeds;
  B2 E_z = the k = 1 E_z receives of (ii) with the setting applied at the start of that handoff (new dev hook), 10.
- Class C (B's axial grasp target short by s, D26 F2 generalised): C0 sweep with D26 handoff.py --fault F2 and
  F2_SHORT_M in {8, 10, 11, 12, 13} mm (c1 insertion 14 mm), 2 seeds each. C1 only if C0 finds a range of s where
  A2/I1 pass and the cube is lost after A's release.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = "/mnt/c/dev/Rubiknetic/experiments/"
D28 = R + "D28_g4_planner/"
RESERVED = set(range(28151, 28200))
EDGE6 = ("COAX-p97:n+y:y+z", "COAX-p97:n-x:y+y")
EDGE5 = ["turn", "COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", 3]
WALL_FIXED, RQ, RL = 70.0, 12.0, 30.0
D10 = {28145: "c1", 28146: "straddle", 28147: "c1", 28148: "straddle", 28149: "c1", 28150: "straddle"}


def wall_min(t_end, r):
    return (WALL_FIXED + r * (t_end + 1.0)) / 60.0


def prefix_flags(plan, op_index):
    ops, steps = plan["ops"], plan.get("steps") or []
    e6 = any(o["op"] == "carry" and (o["plan"].get("from"), o["plan"].get("to")) == EDGE6 for o in ops[:op_index])
    e5 = False
    if len(steps) == len(ops):
        for s in steps[:op_index]:
            e = s.get("edge")
            if e is not None and len(e) == 4 and e[0] == "turn" and [e[0], e[1], e[2], int(e[3])] == EDGE5:
                e5 = True
    return e6, e5, len(steps) == len(ops)


def main():
    L = []
    pr = lambda *a: L.append(" ".join(str(x) for x in a))
    pl = json.load(open(os.path.join(HERE, "plan_b_receives.json")))
    rec = json.load(open(os.path.join(HERE, "handoffs_recorded.json")))
    plans = {}

    def P(path):
        if path not in plans:
            plans[path] = json.load(open(D28 + path))
        return plans[path]

    for p in pl:
        p["edge6_before"], p["edge5_before"], p["steps_aligned"] = prefix_flags(P(p["plan"]), p["op_index"])
    ok = lambda p: (p["geometry"].startswith("E_z") and not p["p1_carry_violation_before_op"]
                    and not p["edge6_before"] and not p["edge5_before"])
    seq_pool = [s for s in list(range(28100, 28151)) + list(range(29875, 29900)) if s not in RESERVED]
    used = set()

    def take_seed(prefer=None):
        if prefer is not None and prefer not in used:
            used.add(prefer)
            return prefer
        for s in seq_pool:
            if s not in used:
                used.add(s)
                return s
        raise RuntimeError("seed pool exhausted")

    trials = []
    # ---- class A/D: TF5 at E_z -------------------------------------------------------------------------------------
    recd = {(r["seed"], r["plan"].split("compiled/")[-1], r["op_index"]): r for r in rec if r["src"] == "D10"}
    a_list = []
    for seed, hold in D10.items():
        cand = sorted([p for p in pl if p["folder"] == "pilot_d10" and p["plan"].endswith(f"seq_5{seed}.json")
                       and ok(p) and p["preceded_by_turn"]], key=lambda p: p["op_index"])
        if cand:
            p = cand[0]
            r = recd.get((seed, "pilot_d10/" + os.path.basename(p["plan"]), p["op_index"]))
            a_list.append({**p, "seed": take_seed(seed), "hold": hold, "priority": 1,
                           "t_end_recorded": r["t_handoff_end"] if r else None,
                           "recorded_clean_V0": r["V0"]["mean_N"] if r else None,
                           "note": "D10 twin: prefix bit-checkable against the D10 record"})
    d22 = json.load(open(D28 + "results/compiled/d22_tour.json"))
    d22_ez = [n for n, o in enumerate(d22["ops"]) if o["op"] == "b_receive" and ":n+z:" in o.get("A_gid", "")
              and any(x["op"] == "turn" for x in d22["ops"][:n])]
    if d22_ez:
        n = d22_ez[0]
        r = next((x for x in rec if x["seed"] == 29899 and x["plan"].endswith("d22_tour.json") and x["op_index"] == n), None)
        a_list.append({"plan": "results/compiled/d22_tour.json", "folder": "d22", "op_index": n,
                       "k": sum(1 for o in d22["ops"][:n + 1] if o["op"] in ("b_receive", "a_receive")),
                       "pad_axis": d22["ops"][n].get("pad_axis"), "A_gid": d22["ops"][n].get("A_gid"),
                       "geometry": "E_z (A from above)", "seed": take_seed(29899), "hold": "c1", "priority": 2,
                       "est_t_end_s": r["t_handoff_end"] if r else None, "t_end_recorded": r["t_handoff_end"] if r else None,
                       "recorded_clean_V0": r["V0"]["mean_N"] if r else None,
                       "note": "prefix bit-checkable against seq_dev/p184/regress/tour_29899_c1"})
    def prefix_key(p):   # identical executed prefix (batch_greedy often repeats the batch DFS plan up to the op)
        ops = P(p["plan"])["ops"][:p["op_index"] + 1]
        return tuple((o["op"], o.get("move"), o.get("A_gid"), o.get("B_gid"), o.get("pad_axis"),
                      json.dumps(o.get("nomA"), sort_keys=True)) for o in ops)
    seen_prefix = set()
    firsts = {}
    for p in sorted([p for p in pl if ok(p) and p["preceded_by_turn"] and p["folder"] in ("batch", "batch_greedy")],
                    key=lambda p: (p["est_t_end_s"], p["folder"] != "batch", p["plan"])):
        if p["plan"] in firsts:
            continue
        key = prefix_key(p)
        if key in seen_prefix:
            continue
        seen_prefix.add(key)
        firsts[p["plan"]] = p
    holds = ["c1", "straddle"]
    i = 0
    for p in sorted(firsts.values(), key=lambda p: (p["est_t_end_s"], p["plan"])):
        if len(a_list) >= 30:
            break
        a_list.append({**p, "seed": take_seed(), "hold": holds[i % 2], "priority": 3, "note": ""})
        i += 1
    stage0, n0 = set(), 0
    for n_, t in enumerate(a_list):     # stage 0: D10 twins ending by 230 s (incl. both A7d false-positive handoffs),
        te = t.get("t_end_recorded") or t.get("est_t_end_s")  # the d22 regression twin, then the shortest batch trials
        if (t["priority"] == 1 and te <= 230) or t["priority"] == 2 or (t["priority"] == 3 and n0 < 10):
            if n0 < 10:
                stage0.add(n_)
                n0 += 1
    for n_, t in enumerate(a_list):
        t_end = t.get("t_end_recorded") or t.get("est_t_end_s")
        trials.append({"id": f"A{n_ + 1:02d}", "class": "A/D TF5 at E_z", "stage": 0 if n_ in stage0 else 1,
                       "executor": "seq_tour (unchanged) via dev wrapper with read-only audit hooks",
                       "args": {"seed": t["seed"], "hold": t["hold"], "plan": t["plan"], "fault": "TF5",
                                "fault_op": t["op_index"], "stop_after": t["k"]},
                       "k": t["k"], "pad_axis": t["pad_axis"], "t_end_s": t_end,
                       "wall_min_quiet": round(wall_min(t_end, RQ), 1), "wall_min_load": round(wall_min(t_end, RL), 1),
                       "recorded_clean_V0_mean_N": t.get("recorded_clean_V0"), "note": t.get("note", "")})
    # ---- clean E_z ---------------------------------------------------------------------------------------------------
    clean = []
    for t in trials:
        if t["class"].startswith("A/D") and "D10 twin" not in t["note"] and "p184/regress" not in t["note"]:
            clean.append({"src": "clean twin of " + t["id"], **t["args"], "fault": None, "fault_op": None,
                          "t_end_s": t["t_end_s"]})
    k1 = sorted([p for p in pl if ok(p) and p["k"] == 1], key=lambda p: p["plan"])
    k1_trials = []
    for p in k1:
        s = take_seed()
        k1_trials.append({"plan": p["plan"], "op_index": p["op_index"], "k": 1, "seed": s,
                          "hold": holds[len(k1_trials) % 2], "t_end_s": p["est_t_end_s"]})
        clean.append({"src": "k=1 E_z (plan starts with the carry to the from-above grasp)", "seed": s,
                      "hold": k1_trials[-1]["hold"], "plan": p["plan"], "fault": None, "fault_op": None,
                      "stop_after": 1, "t_end_s": p["est_t_end_s"]})
    used_plans = {t["args"]["plan"] for t in trials} | {c["plan"] for c in clean}
    extra = sorted([p for p in pl if ok(p) and p["plan"] not in used_plans and p["folder"] in ("batch", "batch_greedy")],
                   key=lambda p: (p["est_t_end_s"], p["plan"]))
    ex_first = {}
    for p in extra:
        if p["plan"] in ex_first:
            continue
        key = prefix_key(p)
        if key in seen_prefix:
            continue
        seen_prefix.add(key)
        ex_first[p["plan"]] = p
    for p in sorted(ex_first.values(), key=lambda p: (p["est_t_end_s"], p["plan"])):
        if len(clean) >= 60:
            break
        clean.append({"src": "extra clean E_z", "seed": take_seed(), "hold": holds[len(clean) % 2], "plan": p["plan"],
                      "fault": None, "fault_op": None, "stop_after": p["k"], "t_end_s": p["est_t_end_s"]})
    for n_, c in enumerate(clean):
        trials.append({"id": f"E{n_ + 1:02d}", "class": "clean E_z (specificity)", "stage": 1,
                       "executor": "seq_tour (unchanged)",
                       "args": {k: c[k] for k in ("seed", "hold", "plan", "fault", "fault_op", "stop_after")},
                       "t_end_s": c["t_end_s"], "wall_min_quiet": round(wall_min(c["t_end_s"], RQ), 1),
                       "wall_min_load": round(wall_min(c["t_end_s"], RL), 1), "note": c["src"]})
    # ---- class B -----------------------------------------------------------------------------------------------------
    d26_pool = [s for s in range(29810, 29875) if s not in (29869, 29870, 29873, 29874)]
    for n_ in range(10):
        trials.append({"id": f"B1-{n_ + 1:02d}", "class": "B weak grip 10 N, A from -x (k = 1 single)", "stage": 2,
                       "executor": "D26 handoff.py --fault F3 (unchanged; RETURN=False set by the wrapper)",
                       "args": {"seed": d26_pool[n_], "hold": ["c1", "straddle"][n_ % 2], "fault": "F3"},
                       "t_end_s": 17.0, "wall_min_quiet": round(wall_min(17.0, RQ), 1),
                       "wall_min_load": round(wall_min(17.0, RL), 1), "note": ""})
    for n_, t in enumerate(k1_trials[:10]):
        trials.append({"id": f"B2-{n_ + 1:02d}", "class": "B weak grip 10 N, E_z (k = 1)", "stage": 2,
                       "executor": "seq_tour + dev hook: B grip setting 10 N at the start of P1_1 (PROPOSAL)",
                       "args": {"seed": t["seed"], "hold": t["hold"], "plan": t["plan"], "fault": None,
                                "fault_op": None, "stop_after": 1, "hook": {"grip_B_N": 10.0, "at_phase": "P1_1"}},
                       "t_end_s": t["t_end_s"], "wall_min_quiet": round(wall_min(t["t_end_s"], RQ), 1),
                       "wall_min_load": round(wall_min(t["t_end_s"], RL), 1),
                       "note": f"paired with the clean k=1 run of the same seed/plan"})
    # ---- class C0 ----------------------------------------------------------------------------------------------------
    j = 10
    for s_mm in (8, 10, 11, 12, 13):
        for rep in range(2):
            trials.append({"id": f"C0-{s_mm}-{rep + 1}", "class": "C short B insertion sweep (A from -x, k = 1 single)",
                           "stage": 0, "executor": "D26 handoff.py --fault F2 with F2_SHORT_M set by the wrapper",
                           "args": {"seed": d26_pool[j], "hold": "c1", "fault": "F2", "F2_SHORT_M": s_mm / 1000.0},
                           "t_end_s": 17.0, "wall_min_quiet": round(wall_min(17.0, RQ), 1),
                           "wall_min_load": round(wall_min(17.0, RL), 1), "note": ""})
            j += 1
    # ---- class F (supporting P1.4): clear-fall drops with B open, A from -x (D26 F5, existing) -------------------------
    for n_ in range(20):
        trials.append({"id": f"F-{n_ + 1:02d}", "class": "F clear drop, D26 F5 (A from -x, k = 1 single)", "stage": 1,
                       "executor": "D26 handoff.py --fault F5 (unchanged; RETURN=False set by the wrapper)",
                       "args": {"seed": d26_pool[20 + n_], "hold": ["c1", "straddle"][n_ % 2], "fault": "F5"},
                       "t_end_s": 17.0, "wall_min_quiet": round(wall_min(17.0, RQ), 1),
                       "wall_min_load": round(wall_min(17.0, RL), 1), "note": ""})
    seeds_d26 = [t["args"]["seed"] for t in trials if "D26" in t["executor"]]
    assert len(seeds_d26) == len(set(seeds_d26)), "D26 seed reused"
    for t in trials:
        assert t["args"]["seed"] not in RESERVED, t
    json.dump(trials, open(os.path.join(HERE, "trials_proposed.json"), "w"), indent=1)
    pr(f"{'id':<8} {'stage':<5} {'class':<44} {'seed':>5} {'hold':<8} {'plan':<44} {'op':>3} {'k':>3} {'t_end':>6} {'min_q':>6} {'min_L':>6}  note")
    tot = {}
    for t in trials:
        a = t["args"]
        pr(f"{t['id']:<8} {t['stage']:<5} {t['class'][:44]:<44} {a['seed']:>5} {a['hold']:<8} {str(a.get('plan', '-'))[-44:]:<44} "
           f"{str(a.get('fault_op', '-')):>3} {str(a.get('stop_after', '-')):>3} {t['t_end_s']:6.1f} {t['wall_min_quiet']:6.1f} "
           f"{t['wall_min_load']:6.1f}  {t.get('note', '')[:60]}")
        c = t["class"].split(" ")[0]
        q, l_, n = tot.get((t["stage"], c), (0, 0, 0))
        tot[(t["stage"], c)] = (q + t["wall_min_quiet"], l_ + t["wall_min_load"], n + 1)
    pr("")
    pr("Machine time by (stage, class): n, hours quiet (12 s/s), hours loaded (30 s/s), single process")
    for k_, (q, l_, n) in sorted(tot.items()):
        pr(f"  stage {k_[0]} {k_[1]:<6} n={n:<3} {q / 60:6.1f} h  {l_ / 60:6.1f} h")
    q = sum(v[0] for v in tot.values()); l_ = sum(v[1] for v in tot.values())
    pr(f"  total n={len(trials)}: {q / 60:.1f} h quiet, {l_ / 60:.1f} h loaded")
    pr(f"  seeds used (seq_tour): {sorted(used)}")
    txt = "\n".join(L)
    open(os.path.join(HERE, "select_trials_out.txt"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
