"""D40 RCA (changes): what differs between the earlier successful runs and the D10 pilot. READ-ONLY on the repository;
writes only changes/compare.json. numpy/json only (no MuJoCo). Run in WSL with the project venv:
    OMP_NUM_THREADS=1 python -B experiments/D40_pilot_rca/changes/compare.py
Sections:
  tallies   ledger.py (D31) catalog + D10 runner, deduplicated as the ledger does: A->B / B->A handoffs, carries per
            catalog entry (rate role only, like the D36 section f pooled rows)
  records   one row per tour record (earlier tour entries of every role, and the pilot): fields compared
  ab_rows   one row per A->B handoff in tour records with a signals file: A7d mean load recomputed offline from the
            signals (same rule as seq_tour at e3fa63b), the plan edge, the op before it, offsets, stage offsets
  stats     post-hoc base-rate tests (hypergeometric / Fisher one-sided, exact)
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
EXP = REPO / "experiments"
sys.path.insert(0, str(EXP / "D31_rl_qualification"))
sys.path.insert(0, str(REPO / "src"))
import ledger as L  # noqa: E402

PILOT = EXP / "E9_scored_g4" / "pilot_d10" / "run" / "results"
D28 = EXP / "D28_g4_planner"
DT = 0.0005
A7D_WIN_S, A7D_MIN_N, SEP, SEP_VERT, PADZ_VERT = 0.15, 0.11, 57.0, 58.5, 0.7   # seq_tour e3fa63b / signals dev3

# commit that ADDED each folder's records (git log --diff-filter=A; see REPORT.md); code = tree at that commit
ADDED = {"dev_runs5": "fd7b0e8", "pilot_runs": "c1448ae", "dev_runs6": "2d61268", "pilot_next": "65b5bfc",
         "tour_dev": "41e8a96", "tour_dev3": "7a2109b", "pilot_tour": "acd5e53", "tour_dev5": "9e25cab",
         "tour_dev6": "67dd3b7", "turn_smoke": "6d0552f", "turn_dev3": "54fbdb5", "turn_dev4": "0d06de0",
         "turn_pilot": "ee514cf", "regress": "84e8dce", "c3": "8367a50", "s4_regress": "cc87808", "faults": "1da636b",
         "faultpilot": "3e973f6", "p184_v1": "9fa5483", "p184_regress": "874558e", "p184_faults": "49c989a",
         "runner": "e3fa63b (manifest; run 2026-12-12)"}
EARLIER = ("D26_pilot", "D26_dev", "D28_dev")


def jl(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------------------------------------------
def a7d_offline(Z, k: int, A_gid: str | None = None) -> dict | None:
    """seq_tour.on_sample's A7d on the exported monitor samples of H4_k (continuing into H5_k if the window is open).
    Records from before the padA_z sample key (tour_dev, tour_dev3, pilot_tour): padA_z INFERRED from A's grasp (pads
    vertical only at COAX-p97:n+y:y+z in every record that has the key); flagged padA_z_inferred."""
    ph = f"H4_{k}"
    if f"{ph}|t" not in Z.files or "tare" not in Z.files:
        return None
    tare = Z["tare"]
    t, f, apA = Z[f"{ph}|t"], Z[f"{ph}|f"], Z[f"{ph}|apA"]
    pz = float(Z[f"{ph}|padA_z"][0]) if f"{ph}|padA_z" in Z.files else None
    inferred = False
    if pz is None and A_gid:
        pz, inferred = (1.0 if A_gid.endswith("n+y:y+z") else 0.0), True
    sep = SEP_VERT if (pz is not None and pz > PADZ_VERT) else SEP
    i = np.flatnonzero(apA > sep)
    if not i.size:
        return {"padA_z": pz, "sep_mm": sep, "t_sep": None, "note": "no separation in H4"}
    t_sep = float(t[i[0]])
    tt, fz = t, f[:, 2] - tare[2]
    if f"H5_{k}|t" in Z.files:
        tt = np.concatenate([t, Z[f"H5_{k}|t"]])
        fz = np.concatenate([fz, Z[f"H5_{k}|f"][:, 2] - tare[2]])
    w = (tt >= t_sep - 1e-12) & (tt < t_sep + A7D_WIN_S - 1e-9)
    m = float(fz[w].mean())
    # load trace context: min over the first 0.5 s after separation, and the H4 pre-separation mean (A+B sharing)
    w5 = (tt >= t_sep) & (tt < t_sep + 0.5)
    pre = (t < t_sep) & (t >= t_sep - 0.15)
    return {"padA_z": None if pz is None else round(pz, 4), "padA_z_inferred": inferred, "sep_mm": sep,
            "t_sep": t_sep, "mean_N": m,
            "n": int(w.sum()), "fires": bool(m < A7D_MIN_N), "min_0p5s_N": float(fz[w5].min()),
            "pre_sep_mean_N": float((f[:, 2] - tare[2])[pre].mean()) if pre.any() else None}


def plan_ops(rec: dict, d26: bool) -> list[dict] | None:
    p = rec.get("plan") or (rec.get("spec") or {}).get("plan")
    if d26 or not p:
        p = "results/compiled/d22_tour.json"           # INFERENCE for D26 tour.py records: D22 fixed tour (README 3b)
    for c in (D28 / p, REPO / p, Path(p)):
        if c.exists():
            return jl(c)["ops"]
    return None


def op_desc(o: dict) -> str:
    pl = o.get("plan") or {}
    if o["op"] == "turn":
        return f"turn:{o.get('move')}@{o.get('side')}"
    if o["op"] == "carry":
        return f"carry:{str(pl.get('from'))[5:]}>{str(pl.get('to'))[5:]}#br{pl.get('branch')}/{pl.get('n_branches')}"
    if o["op"] == "b_receive":
        return f"b_receive:{str(o.get('A_gid'))[5:]}/pad{o.get('pad_axis')}"
    return f"a_receive:{str(o.get('A_gid'))[5:]}"


def handoff_ops(ops: list[dict] | None, d26_no_turns: bool) -> dict:
    """handoff number k -> (op dict, previous op kind, last 4 op descriptors, op index) from the plan's op order."""
    out, k, prev, hist = {}, 0, None, []
    for i, o in enumerate(ops or []):
        kind = o["op"]
        if d26_no_turns and kind == "turn":
            continue
        if kind in ("b_receive", "a_receive"):
            k += 1
            out[k] = (o, prev, list(hist[-4:]), i)
        prev = kind if kind != "turn" else f"turn:{o.get('move')}"
        hist.append(op_desc(o))
    return out


QREG: dict = {}


def q_branch(q) -> str | None:
    """A label per distinct arm-A joint vector at the handoff (wrapped to (-pi, pi]; 0.02 rad tolerance)."""
    if not q:
        return None
    w = (np.asarray(q, float) + np.pi) % (2 * np.pi) - np.pi
    for lab, v in QREG.items():
        if np.max(np.abs(((w - v) + np.pi) % (2 * np.pi) - np.pi)) < 0.02:
            return lab
    lab = f"Q{len(QREG) + 1}"
    QREG[lab] = w
    return lab


def vec_norm(v):
    return None if v is None else float(np.linalg.norm(np.asarray(v, float)))


def tour_records() -> list[dict]:
    out = []
    for ent in L.CATALOG:
        if ent["kind"] != "tour":
            continue
        d = EXP / ent["path"]
        for f in L._tour_files(d):
            tag = f.stem[len("tour_"):]
            out.append({"entry": ent["id"], "source": ent["source"], "role": ent["role"], "file": f,
                        "signals": d / f"signals_{tag}.npz", "d26": ent["path"].startswith("D26")})
    for f in sorted((PILOT / "D10").glob("s*.json")):
        out.append({"entry": "runner", "source": "D10_pilot", "role": "rate", "file": f,
                    "signals": f.with_name(f"{f.stem}.signals.npz"), "d26": False})
    return out


def main() -> None:
    # ---- 1. ledger tallies (same catalog, same dedup, rate role) -----------------------------------------------------
    items = []
    for ent in L.CATALOG:
        items += L.read_entry(ent)
    its, _ = L.read_runner(PILOT, "D10_pilot")
    items += its
    rate = [i for i in items if i["role"] in ("rate", "rerun")]
    pairs, _ = L.dedup(rate)
    tallies = {}
    for i, o in pairs:
        key = (i["source"], i["entry"])
        t = tallies.setdefault(key, {"source": i["source"], "entry": i["entry"], "records": set(), "AB": 0, "AB_fail": 0,
                                     "BA": 0, "BA_fail": 0, "carry": 0, "carry_fail": 0, "reorient": 0,
                                     "reorient_fail": 0, "turn": 0, "turn_fail": 0})
        t["records"].add(i["file"])
        sk = {"A->B": "AB", "B->A": "BA"}.get(o["sub"]) if o["skill"] == "handoff" else o["skill"]
        if sk in t:
            t[sk] += 1
            t[sk + "_fail"] += int(o["fail"])
    tal = []
    for (src, ent), t in sorted(tallies.items(), key=lambda x: (x[0][0] == "D10_pilot", L.ORDER.get(x[0][1], 99))):
        t["records"] = len(t["records"])
        t["records_commit"] = ADDED.get(ent)
        tal.append(t)
    pooled = {"earlier": {}, "pilot": {}}
    for t in tal:
        if t["source"] == "D10_pilot":
            g = pooled["pilot"]
        elif t["source"] in EARLIER:
            g = pooled["earlier"]
        else:
            continue
        for k in ("AB", "AB_fail", "BA", "BA_fail", "carry", "carry_fail", "reorient", "reorient_fail", "turn",
                  "turn_fail", "records"):
            g[k] = g.get(k, 0) + t[k]
    # which earlier A->B handoffs came from tours (multi-op) vs single-handoff trials
    ab_by_kind = {}
    for i, o in pairs:
        if o["skill"] == "handoff" and o["sub"] == "A->B" and i["source"] in EARLIER:
            kind = "single" if i.get("block") is not None else "tour"
            ab_by_kind[kind] = ab_by_kind.get(kind, 0) + 1

    # ---- 2. per tour record fields, 3. per A->B handoff rows -----------------------------------------------------------
    rec_rows, ab_rows = [], []
    for tr in tour_records():
        rec = jl(tr["file"])
        if "phases" not in rec:
            continue
        sim_t = rec.get("sim_time_s") or ((rec.get("magnets") or {}).get("sim_steps") or 0) * DT
        mg = rec.get("magnets") or {}
        hl = rec.get("handoff_logs") or {}
        fuse = [vec_norm((v.get("fuse") or {}).get("new_minus_old_mm")) for v in hl.values() if v.get("fuse")]
        bto = [vec_norm(v.get("B_target_offset_mm")) for v in hl.values() if v.get("B_target_offset_mm")]
        ss = rec.get("safe_stop")
        rel = str(tr["file"].relative_to(REPO))
        rec_rows.append({
            "file": rel, "entry": tr["entry"], "source": tr["source"], "role": tr["role"], "seed": rec.get("seed"),
            "hold": rec.get("hold"), "plan": rec.get("plan") or "D22 (tour.py)", "moves": rec.get("moves"),
            "stop_after": rec.get("stop_after"), "fault": rec.get("fault"),
            "handoffs_completed": rec.get("handoffs_completed"), "n_ops_planned": len(rec.get("ops") or []) or None,
            "sim_time_s": round(sim_t, 2), "safe_stop": ss, "signals_thresholds": rec.get("signals_thresholds"),
            "online_rules": rec.get("online_rules"), "stop_mode": rec.get("stop_mode"),
            "rezero": rec.get("rezero"), "recentre": rec.get("recentre"), "fuse": rec.get("fuse"),
            "model_audit": rec.get("model_audit"),
            "magnets": {k: mg.get(k) for k in ("steps_without_magnet_force", "max_near_tilt_deg", "near_perpendicular",
                                                "clamped_z")},
            "fuse_new_minus_old_max_mm": max(fuse) if fuse else None,
            "B_target_offset_max_mm": max(bto) if bto else None,
            "unsupported_steps_total": rec.get("unsupported_steps_total"),
            "first_unsupported_t": rec.get("first_unsupported_t"),
            "residual_end_max_deg": rec.get("residual_end_max_deg"),
            "runner": rec.get("runner"), "manifest_commit": rec.get("manifest_commit"),
            "start_head": rec.get("start_head"), "start_k": rec.get("start_k"),
            "loadavg_start": rec.get("loadavg_start"), "free_mem_gb_start": rec.get("free_mem_gb_start"),
            "peak_rss_mb": rec.get("peak_rss_mb"), "wall_s": rec.get("wall_s"),
            "sim_per_wall": (sim_t / rec["wall_s"]) if rec.get("wall_s") else None})
        if not tr["signals"].exists():
            continue
        Z = np.load(tr["signals"], allow_pickle=False)
        d26_no_turns = tr["d26"] and not any(p.startswith("TURN_") for p in rec["phases"])
        hops = handoff_ops(plan_ops(rec, tr["d26"]), d26_no_turns)
        online = {a["k"]: a for a in rec.get("A7d_log") or [] if a.get("mode") != "watch"}
        stages = {s.get("k"): s for s in rec.get("stages") or []}
        ks = sorted({int(m.group(1)) for p in rec["phases"] for m in [re.match(r"^(?:P1|H4)_(\d+)$", p)] if m})
        for k in ks:
            op, prev, hist, op_i = hops.get(k, (None, None, [], None))
            a = a7d_offline(Z, k, (op or {}).get("A_gid"))
            st = stages.get(k) or {}
            st_prev = stages.get(k - 1) or {}
            h = hl.get(str(k)) or {}
            fu = h.get("fuse") or {}
            stop_here = bool(ss and ss.get("k") == k and "A7d" in str(ss.get("reason", "")))
            ab_rows.append({
                "source": tr["source"], "entry": tr["entry"], "role": tr["role"], "file": rel, "seed": rec.get("seed"),
                "hold": rec.get("hold"), "k": k, "a7d": a,
                "a7d_online_mean_N": (online.get(k) or {}).get("mean_N"),
                "a7d_online_result": (online.get(k) or {}).get("result"),
                "stopped_here": stop_here, "safe_stop_k": (ss or {}).get("k"),
                "completed": k <= (rec.get("handoffs_completed") or 0),
                "A_gid": (op or {}).get("A_gid"), "B_gid": (op or {}).get("B_gid"),
                "pad_axis": (op or {}).get("pad_axis"),
                "nomA_kind": ((op or {}).get("nomA") or {}).get("kind"),
                "nomA_q": ((op or {}).get("nomA") or {}).get("q"),
                "q_branch": q_branch(((op or {}).get("nomA") or {}).get("q")),
                "prev_op": prev, "ctx": hist, "op_index": op_i, "edge_source": "D22 plan (inferred)" if tr["d26"] else "record plan",
                "B_target_offset_mm": h.get("B_target_offset_mm"),
                "fuse_new_minus_old_mm": fu.get("new_minus_old_mm"),
                "fuse_pad_nominal_minus_giver_mm": fu.get("pad_nominal_minus_giver_mm"),
                "stage_prev_holder": st_prev.get("holder"),
                "core_in_A_minus_nominal_mm_before": st_prev.get("core_in_holder_minus_nominal_mm")
                if st_prev.get("holder") == "A" else None,
                "estimate_minus_core_mm_before": st_prev.get("estimate_minus_core_mm"),
                "core_world_minus_C_mm_before": st_prev.get("core_world_minus_C_mm"),
                "core_in_B_minus_nominal_mm_after": st.get("core_in_holder_minus_nominal_mm")
                if st.get("holder") == "B" else None,
                "residual_before_deg": st_prev.get("residual_max_deg")})

    # ---- 4. stats ------------------------------------------------------------------------------------------------------
    def hyper_p_ge(k_pilot, n_pilot, k_tot, n_tot):
        """P(X >= k_pilot), X ~ Hypergeom(N=n_tot, K=k_tot, n=n_pilot): Fisher exact one-sided, conditional on margins."""
        den = math.comb(n_tot, n_pilot)
        return sum(math.comb(k_tot, x) * math.comb(n_tot - k_tot, n_pilot - x)
                   for x in range(k_pilot, min(k_tot, n_pilot) + 1)) / den

    def fisher_two(k1, n1, k2, n2):
        N, K, n = n1 + n2, k1 + k2, n1
        den = math.comb(N, n)
        probs = {x: math.comb(K, x) * math.comb(N - K, n - x) / den for x in range(max(0, n - (N - K)), min(K, n) + 1)}
        p0 = probs[k1]
        return sum(p for p in probs.values() if p <= p0 * (1 + 1e-9))

    def binom_p_ge(k, n, p):
        return sum(math.comb(n, x) * p ** x * (1 - p) ** (n - x) for x in range(k, n + 1))

    def wilson(k, n, z=1.959963984540054):
        if n == 0:
            return None
        ph = k / n
        c = (ph + z * z / (2 * n)) / (1 + z * z / n)
        h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / (1 + z * z / n)
        return [max(0.0, c - h), min(1.0, c + h)]

    E, P = pooled["earlier"], pooled["pilot"]
    stats = {"label": "POST-HOC, UNSCORED: tests chosen after seeing the pilot; not pre-registered; exchangeability "
                      "of earlier and pilot handoffs is NOT assumed by the data (different plans, lengths, rules)"}
    # earlier tour-record A->B handoffs actually exposed to an offline A7d check
    earlier_ab = [r for r in ab_rows if r["source"] in EARLIER and r["role"] in ("rate", "rerun") and r["a7d"]
                  and r["a7d"].get("mean_N") is not None]
    seen, ded = set(), []
    for r in reversed(earlier_ab):                     # same seed/hold/plan/k counted once, latest entry wins (ledger)
        kk = (r["seed"], r["hold"], r["k"], r["file"].split("/")[-1])
        if kk in seen:
            continue
        seen.add(kk)
        ded.append(r)
    n_e_a7d = len(ded)
    k_e_a7d = sum(r["a7d"]["fires"] for r in ded)
    for name, k1, n1, k0, n0 in (
            ("A->B handoff failures, all reasons (pilot 4/34 vs earlier ledger)", P["AB_fail"], P["AB"], E["AB_fail"], E["AB"]),
            ("A->B A7d stops only (pilot 3/34 vs earlier ledger 0/n)", 3, P["AB"], 0, E["AB"]),
            ("A7d fires: pilot online 3/34 vs earlier tour handoffs recomputed offline", 3, P["AB"], k_e_a7d, n_e_a7d),
            ("carry losses (pilot vs earlier ledger carries)", P["carry_fail"], P["carry"], E["carry_fail"], E["carry"]),
            ("reorient (cube unsupported in carry) pilot vs earlier", P["reorient_fail"], P["reorient"],
             E["reorient_fail"], E["reorient"])):
        stats[name] = {"pilot": [k1, n1], "earlier": [k0, n0],
                       "fisher_one_sided_p": hyper_p_ge(k1, n1, k1 + k0, n1 + n0),
                       "fisher_two_sided_p": fisher_two(k1, n1, k0, n0),
                       "wilson95_pilot": wilson(k1, n1), "wilson95_earlier": wilson(k0, n0)}
    # what per-handoff rate makes 0/n0 then >=k1/n1 unremarkable: P(0 in n0) * P(>=k1 in n1) maximised over p
    grid = np.linspace(1e-4, 0.2, 2000)
    for k1, n1, n0, nm in ((4, P["AB"], E["AB"], "all4"), (3, P["AB"], E["AB"], "a7d3")):
        joint = [(1 - p) ** n0 * binom_p_ge(k1, n1, p) for p in grid]
        j = int(np.argmax(joint))
        stats[f"homogeneous_rate_check_{nm}"] = {
            "what": f"if every A->B handoff had the same failure probability p, P(0 of {n0}) x P(>= {k1} of {n1}); "
                    "its maximum over p (a generous p-value-like number for 'nothing changed, same handoffs')",
            "max_joint": float(joint[j]), "at_p": float(grid[j])}
    # tour level and exposure: A->B handoffs at k >= 9 and after sim time 140 s
    stats["exposure"] = {
        "earlier_tour_AB_with_signals_dedup": n_e_a7d, "earlier_tour_AB_offline_A7d_fires": k_e_a7d,
        "earlier_tour_AB_k_ge_9": sum(r["k"] >= 9 for r in ded),
        "earlier_tour_AB_k_ge_11": sum(r["k"] >= 11 for r in ded),
        "earlier_tour_AB_t_sep_ge_140s": sum((r["a7d"].get("t_sep") or 0) >= 140 for r in ded),
        "pilot_AB_k_ge_11": sum(r["k"] >= 11 for r in ab_rows if r["source"] == "D10_pilot"),
        "pilot_AB_t_sep_ge_140s": sum((r["a7d"] or {}).get("t_sep", 0) >= 140 for r in ab_rows
                                      if r["source"] == "D10_pilot" and r["a7d"] and r["a7d"].get("t_sep")),
        "earlier_by_kind": ab_by_kind}
    out = {"tallies": tal, "pooled": pooled, "stats": stats, "records": rec_rows, "ab_rows": ab_rows,
           "q_branches": {k: [round(float(x), 3) for x in v] for k, v in QREG.items()}}
    (HERE / "compare.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps({"pooled": pooled, "stats": stats}, indent=1, default=str))


if __name__ == "__main__":
    main()
