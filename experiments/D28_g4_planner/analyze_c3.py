"""D28 step 3c (P-179 3c; UNSCORED): offline summary of the development tour records written by seq_tour.py.

Read-only: reads tour_<seed>_<hold>.json + signals_<seed>_<hold>.npz (+ the compiled plan named in the record and
results/dev_selection.json); runs no simulation. Every number printed is computed from the records (FACT); the two
candidate rules (R2, A7d) are evaluated here offline as a false-alarm check only, they do not act anywhere.

Per tour:
 1. ops completed / plan length, handoffs, safe_stop, void, harness_error, state_matches_expected, unsupported steps,
    audit violations, wall time
 2. per turn: face, observed move, ok_oracle, ok_all (+ failing ok_* keys), jam_stop, turn error, non-target drift,
    core rotation in A's grip, F/T tau_z max, cubie penetration
 3. judged contacts per phase (TA.CONTACT_KEYS): the integer counts if nonzero; pen_cubie (a depth, mm, always > 0)
    as its max against scored.THRESHOLDS["penetration_mm"] = 0.5 mm
 4. online decisions (A2 / I1) all ok
 5. D26 signals.evaluate() under dev3 per handoff (phases H*_k / R*_k mapped onto the un-suffixed names, as D26
    analyze_tour.py), fires and A5-rate max
 6. grasp-graph edges executed (and passed) vs the 8 new edges of results/dev_selection.json (index 1-based, as
    select_dev.py writes new_edge_idx); a turn passes on its ok_all; a reorient (carry op) has no per-op oracle in the
    record: "passed" = op completed, no nonzero integer contact count and no unsupported steps in its C* phases
 7. end world offset (core_world_minus_C_mm at the last stage) and max core_rot_deg over the turns
 8. candidate rules: R2 (apB > 58.5 mm on 2 consecutive samples in the roll window, window as r2_calib.py) and A7d
    (P-182: mean f_z - tare_z over 0.15 s from A's pad separation in H4_k < 0.11 N)

Usage: python analyze_c3.py [tour_*.json ...] [--json OUT]
       (default: seq_dev/c3/tour_*.json; default OUT results/c3/analyze_c3.json)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "D26_handoff_pilot"))
import signals as SG  # noqa: E402  (numpy only)

CONTACT_KEYS = ("pen_cubie", "robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")
COUNT_KEYS = CONTACT_KEYS[1:]                       # integer contact counts; pen_cubie is a depth (mm)
PEN_CUBIE_MM = 0.5                                  # src/rubiknetic/cube_physics/scored.py THRESHOLDS["penetration_mm"]
TH_NAME = "dev3"

# R2 (P-181 candidate): roll window as r2_calib.py
R2_CLOSED_MM, R2_TRIM_START_S, R2_TRIM_END_S = 60.0, 1.0, 0.4
R2_LIMIT_MM, R2_CONSEC = 58.5, 2
# A7d (P-182 candidate)
A7D_SEP_MM, A7D_SEP_VERT_MM, A7D_PADZ_VERT = 57.0, 58.5, 0.7
A7D_WIN_S, A7D_LIMIT_N = 0.15, 0.11


def load_signals(path: Path) -> tuple[dict, np.ndarray | None]:
    z = np.load(path)
    S: dict[str, dict] = {}
    for key in z.files:
        if "|" in key:
            ph, k = key.split("|")
            S.setdefault(ph, {})[k] = z[key]
    tare = z["tare"]
    return S, (None if np.isnan(tare).any() else tare)


def as_samples(d: dict) -> list[dict]:
    return [{k: v[i] for k, v in d.items()} for i in range(len(d["t"]))]


def phase_for(S_or_P: dict, base: str) -> str | None:
    """The phase name actually used for `base` (last of base, base#2, ... if a retry suffixed it)."""
    names = [n for n in S_or_P if n == base or re.fullmatch(re.escape(base) + r"#\d+", n)]
    return names[-1] if names else None


def closed_run(a: np.ndarray, closed: float) -> tuple[int, int] | None:
    m = a < closed
    best, i = None, 0
    while i < len(m):
        if m[i]:
            j = i
            while j < len(m) and m[j]:
                j += 1
            if best is None or j - i > best[1] - best[0]:
                best = (i, j)
            i = j
        else:
            i += 1
    return best


def r2_turn(sig: dict | None) -> dict:
    if sig is None or "apB" not in sig:
        return {"error": "no signals"}
    t, a = sig["t"], sig["apB"]
    run = closed_run(a, R2_CLOSED_MM)
    if run is None:
        return {"closed": False}
    dt = float(np.median(np.diff(t)))
    i0, i1 = run[0] + int(round(R2_TRIM_START_S / dt)), run[1] - int(round(R2_TRIM_END_S / dt))
    seg = a[i0:i1]
    if seg.size == 0:
        return {"closed": True, "n": 0, "error": "empty window"}
    over = seg > R2_LIMIT_MM
    fire = bool(np.any(over[:-1] & over[1:])) if R2_CONSEC == 2 else bool(over.any())
    return {"closed": True, "n": int(seg.size), "dur_s": round(seg.size * dt, 3), "t_start": round(float(t[i0]), 3),
            "max_apB_mm": round(float(seg.max()), 3), "min_apB_mm": round(float(seg.min()), 3), "fires": fire}


def a7d_handoff(S: dict, k: int, tare) -> dict:
    p4 = phase_for(S, f"H4_{k}")
    if p4 is None:
        return {"error": "no H4 phase"}
    if tare is None:
        return {"error": "no tare"}
    s4 = S[p4]
    pz = float(s4["padA_z"][0]) if "padA_z" in s4 else None
    sep = A7D_SEP_VERT_MM if (pz is not None and pz > A7D_PADZ_VERT) else A7D_SEP_MM
    i = np.flatnonzero(s4["apA"] > sep)
    if not i.size:
        return {"phase": p4, "padA_z": pz, "sep_ap_mm": sep, "t_sep": None, "error": "no separation in H4"}
    j = int(i[0])
    t_sep = float(s4["t"][j])
    t, fz = s4["t"][j:], s4["f"][j:, 2]
    crossed = False
    p5 = phase_for(S, f"H5_{k}")
    if t[-1] < t_sep + A7D_WIN_S - 1e-9 and p5 is not None:      # window runs past H4's end: continue into H5
        t, fz, crossed = np.concatenate([t, S[p5]["t"]]), np.concatenate([fz, S[p5]["f"][:, 2]]), True
    w = t < t_sep + A7D_WIN_S - 1e-9
    val = float(fz[w].mean() - tare[2])
    return {"phase": p4, "padA_z": round(pz, 4) if pz is not None else None, "sep_ap_mm": sep,
            "t_sep": round(t_sep, 4), "n": int(w.sum()), "into_H5": crossed, "load_N": round(val, 4),
            "fires": bool(val < A7D_LIMIT_N)}


def monitor_handoff(S: dict, k: int, tare) -> dict | None:
    """D26 analyze_tour.py: the handoff's phases mapped onto the pilot's names, evaluated under dev3."""
    if phase_for(S, f"H2_{k}"):
        names, recv = ("H1", "H2", "H3", "H4", "H5"), "B"
    elif phase_for(S, f"R2_{k}"):
        names, recv = ("R2", "R3", "R4", "R5"), "A"
    else:
        return None
    m = {}
    for p in names:
        ph = phase_for(S, f"{p}_{k}")
        if ph:
            m[p] = as_samples(S[ph])
    ev = SG.evaluate(m, tare, SG.THRESHOLDS[TH_NAME])
    if "error" in ev:
        return {"receiver": recv, "error": ev["error"]}
    st = ev["stats"]
    return {"receiver": recv, "fires": sorted({x["rule"] + "@" + x["phase"] for x in ev["fires"]}),
            "A5_rate_Nps": (st.get("A5") or {}).get("max_dFdt_Nps"),
            "A5_tau_Nm": (st.get("A5") or {}).get("max_tau_z_Nm"),
            "A7e_load_N": (st.get("A7e") or {}).get("load_at_sep_N"),
            "A7": (st.get("A7_H5") or st.get("A7_R5") or {}).get("load_step_N")}


def edge_key(e) -> tuple:
    return tuple(str(x) for x in e)


def analyze(path: Path, new8: list[tuple], expected_idx: dict) -> dict:
    r = json.loads(path.read_text(encoding="utf-8"))
    tag = path.stem[len("tour_"):]
    out: dict = {"tag": tag, "file": str(path), "notes": []}
    for k in ("seed", "hold", "moves", "plan", "void", "safe_stop", "harness_error", "ops_completed",
              "handoffs_completed", "state_matches_expected", "state_unchanged", "unsupported_steps_total",
              "residual_end_max_deg", "wall_s"):
        out[k] = r.get(k)
    out["plan_len"] = len(r.get("ops") or [])
    out["audit_violations"] = r.get("audit_violations")
    if r.get("harness_error"):
        out["notes"].append("harness_error present")
    phases = r.get("phases") or {}

    # 3. judged contacts
    contacts = {ph: {k: p[k] for k in COUNT_KEYS if p.get(k)} for ph, p in phases.items()}
    out["contacts_nonzero"] = {ph: v for ph, v in contacts.items() if v}
    pen = [(p.get("pen_cubie"), ph) for ph, p in phases.items() if p.get("pen_cubie") is not None]
    if pen:
        mx = max(pen)
        out["pen_cubie_max_mm"] = {"value": round(float(mx[0]), 4), "phase": mx[1], "limit_mm": PEN_CUBIE_MM,
                                   "phases_over_limit": [ph for v, ph in pen if v > PEN_CUBIE_MM]}
    out["unsupported_by_phase"] = {ph: p["unsupported_steps"] for ph, p in phases.items() if p.get("unsupported_steps")}
    st0 = (r.get("t0") or {}).get("start_contacts") or {}
    out["start_contacts_nonzero"] = {k: v for k, v in st0.items() if k in COUNT_KEYS and v}

    # 4. online decisions
    od = r.get("online_decisions") or []
    out["online"] = {"n": len(od), "all_ok": all(o.get("ok") for o in od),
                     "failed": [o for o in od if not o.get("ok")]}

    # 2. turns
    turn_logs = r.get("turn_logs") or {}
    turns = []
    for tg, tl in turn_logs.items():
        pm = tl.get("move") or {}
        turns.append({"tag": tg, "face": tl.get("face"), "observed_move": pm.get("observed_move"),
                      "ok_oracle": pm.get("ok_oracle"), "ok_all": pm.get("ok_all"),
                      "failing_ok": [k for k, v in pm.items() if k.startswith("ok_") and k != "ok_all" and not v],
                      "jam_stop": pm.get("jam_stop"), "turn_error_deg": pm.get("turn_error_deg"),
                      "nontarget_drift_deg": pm.get("nontarget_drift_deg"), "core_rot_deg": pm.get("core_rot_deg"),
                      "ft_tau_z_max_Nm": pm.get("ft_tau_z_max_Nm"), "pen_cubie_mm": pm.get("pen_cubie_mm")})
    out["turns"] = turns

    # signals: 5 (monitor), 8 (R2, A7d)
    sz = path.with_name(f"signals_{tag}.npz")
    S, tare = (load_signals(sz) if sz.exists() else ({}, None))
    if not sz.exists():
        out["notes"].append(f"no signals file {sz.name}")
    hk = sorted({int(m.group(1)) for n in S for m in [re.fullmatch(r"[HR]\d_(\d+)(#\d+)?", n)] if m})
    out["monitor"] = {str(k): monitor_handoff(S, k, tare) for k in hk}
    rates = [v["A5_rate_Nps"] for v in out["monitor"].values() if v and v.get("A5_rate_Nps") is not None]
    out["A5_rate_max_Nps"] = round(max(rates), 3) if rates else None
    out["A5_rate_limit_Nps"] = SG.THRESHOLDS[TH_NAME]["a5_rate"]
    out["monitor_fires_total"] = sum(len(v.get("fires") or []) for v in out["monitor"].values() if v)
    for t in turns:
        ph = phase_for(S, f"TURN_{t['tag']}")
        t["R2"] = r2_turn(S.get(ph) if ph else None)
    out["R2_fires"] = sum(1 for t in turns if t["R2"].get("fires"))
    r2max = [t["R2"]["max_apB_mm"] for t in turns if "max_apB_mm" in t["R2"]]
    out["R2_max_apB_mm"] = max(r2max) if r2max else None
    b_ks = [k for k in hk if phase_for(S, f"H4_{k}")]
    out["A7d"] = {str(k): a7d_handoff(S, k, tare) for k in b_ks}
    vals = [v["load_N"] for v in out["A7d"].values() if "load_N" in v]
    out["A7d_min_N"] = min(vals) if vals else None
    out["A7d_fires"] = sum(1 for v in out["A7d"].values() if v.get("fires"))

    # 7. end offset, core rotation
    stages = r.get("stages") or []
    if stages:
        out["end_stage"] = {"k": stages[-1].get("k"), "holder": stages[-1].get("holder"),
                            "core_world_minus_C_mm": stages[-1].get("core_world_minus_C_mm"),
                            "norm_mm": round(float(np.linalg.norm(stages[-1]["core_world_minus_C_mm"])), 3)}
        nrm = [(float(np.linalg.norm(s["core_world_minus_C_mm"])), s["k"]) for s in stages]
        out["max_world_offset_mm"] = {"norm_mm": round(max(nrm)[0], 3), "stage": max(nrm)[1]}
    cr = [(t["core_rot_deg"], t["tag"]) for t in turns if t["core_rot_deg"] is not None]
    out["core_rot_max_deg"] = {"value": round(max(cr)[0], 4), "turn": max(cr)[1]} if cr else None

    # 6. edges
    plan_p = HERE / r["plan"] if r.get("plan") else None
    edges = []
    if plan_p and plan_p.exists():
        plan = json.loads(plan_p.read_text(encoding="utf-8"))
        steps, pops = plan.get("steps") or [], plan.get("ops") or []
        kind_of = {"turn": "turn", "carry": "reorient", "b_receive": "handoff", "a_receive": "handoff"}
        if len(steps) != len(pops) or any(kind_of.get(o["op"]) != s["kind"] for o, s in zip(pops, steps)):
            out["notes"].append("plan steps and ops do not align one-to-one; edge mapping skipped")
        else:
            n_done = r.get("ops_completed") or 0
            ti, ci, ui = 0, 0, 0
            nxt_ops = [o["op"] for o in pops[1:]] + [None]
            for i, (o, s) in enumerate(zip(pops, steps)):
                ek = edge_key(s["edge"])
                row = {"i": i, "op": o["op"] + (":" + o["move"] if o["op"] == "turn" else ""), "edge": list(ek),
                       "executed": i < n_done}
                if o["op"] == "turn":
                    tl = turns[ti] if ti < len(turns) else None
                    ti += 1
                    if tl is not None and tl["face"] != o["move"]:
                        out["notes"].append(f"turn op {i} move {o['move']} != turn_logs face {tl['face']}")
                    row["executed"] = tl is not None
                    row["passed"] = bool(tl and tl["ok_all"])
                elif o["op"] == "carry":
                    ci += 1
                    names = ["C1_park", "C2_carry"]
                    names = [n if ci == 1 else f"{n}#{ci}" for n in names]
                    if nxt_ops[i] not in ("b_receive", None):
                        ui += 1
                        names.append("C3_unpark" if ui == 1 else f"C3_unpark#{ui}")
                    present = [n for n in names if n in phases]
                    clean = all(not contacts.get(n) and not phases[n].get("unsupported_steps") for n in present)
                    row["phases"] = present
                    row["passed"] = bool(row["executed"] and len(present) == len(names) and clean)
                else:
                    row["passed"] = row["executed"]
                if ek in new8:
                    row["new_edge_idx"] = new8.index(ek) + 1
                edges.append(row)
    else:
        out["notes"].append(f"plan file not found: {r.get('plan')}")
    out["edges"] = edges
    newx = sorted({e["new_edge_idx"] for e in edges if "new_edge_idx" in e and e["executed"]})
    newp = sorted({e["new_edge_idx"] for e in edges if "new_edge_idx" in e and e["passed"]})
    newf = sorted({e["new_edge_idx"] for e in edges if "new_edge_idx" in e and e["executed"] and not e["passed"]})
    out["new_edges_executed"], out["new_edges_passed"], out["new_edges_failed_any"] = newx, newp, newf
    seq = (r.get("plan_meta") or {}).get("seed")
    out["new_edges_expected"] = expected_idx.get(seq)
    return out


def fmt(x, n=3):
    return "None" if x is None else (f"{x:.{n}f}" if isinstance(x, float) else str(x))


def report(o: dict) -> None:
    print(f"== {o['tag']} (FACT, from records)  moves={o['moves']}  plan={o['plan']}")
    print(f"  ops {o['ops_completed']}/{o['plan_len']}  handoffs={o['handoffs_completed']}  safe_stop={o['safe_stop']}"
          f"  void={o['void']}  error={o['harness_error']}  state_matches_expected={o['state_matches_expected']}"
          f"  unsupported_steps_total={o['unsupported_steps_total']}  audit_violations={o['audit_violations']}"
          f"  residual_end_max_deg={fmt(o['residual_end_max_deg'])}  wall_s={fmt(o['wall_s'], 0)}")
    print("  turns: tag face obs oracle all | jam | err_deg drift_deg core_rot_deg tau_z_Nm pen_mm | R2 max_apB fires")
    for t in o["turns"]:
        r2 = t["R2"]
        print(f"   {t['tag']:5s} {t['face']:3s} {str(t['observed_move']):3s} {t['ok_oracle']!s:5s} {t['ok_all']!s:5s}"
              f" fail={t['failing_ok']} | jam={t['jam_stop']} | {fmt(t['turn_error_deg'])} {fmt(t['nontarget_drift_deg'])}"
              f" {fmt(t['core_rot_deg'])} {fmt(t['ft_tau_z_max_Nm'])} {fmt(t['pen_cubie_mm'])}"
              f" | R2 n={r2.get('n')} max={r2.get('max_apB_mm')} fires={r2.get('fires')}"
              + (f" err={r2['error']}" if "error" in r2 else ""))
    print(f"  contacts (integer counts, nonzero): {o['contacts_nonzero'] or 'none'}"
          f"  start: {o['start_contacts_nonzero'] or 'none'}")
    pc = o.get("pen_cubie_max_mm") or {}
    print(f"  pen_cubie max {pc.get('value')} mm in {pc.get('phase')} (limit {PEN_CUBIE_MM}; over: "
          f"{pc.get('phases_over_limit')})  unsupported by phase: {o['unsupported_by_phase'] or 'none'}")
    print(f"  online decisions: n={o['online']['n']} all_ok={o['online']['all_ok']} failed={o['online']['failed']}")
    print(f"  monitor ({TH_NAME}, log-only) per handoff:")
    for k, v in o["monitor"].items():
        if v is None:
            continue
        print(f"   k={k:>2s} recv={v['receiver']} fires={v.get('fires')} A5rate={fmt(v.get('A5_rate_Nps'), 1)}"
              f" A5tau={fmt(v.get('A5_tau_Nm'))} A7e={fmt(v.get('A7e_load_N'))} A7={fmt(v.get('A7'))}"
              + (f" err={v['error']}" if "error" in v else ""))
    print(f"  monitor fires total={o['monitor_fires_total']}  A5-rate max={o['A5_rate_max_Nps']} N/s"
          f" (dev3 limit {o['A5_rate_limit_Nps']})")
    print(f"  R2 (apB>{R2_LIMIT_MM} mm x{R2_CONSEC} in roll window): fires={o['R2_fires']}/{len(o['turns'])}"
          f"  max apB={o['R2_max_apB_mm']} mm")
    print(f"  A7d (mean dFz over {A7D_WIN_S} s from A's separation < {A7D_LIMIT_N} N):")
    for k, v in o["A7d"].items():
        print(f"   k={k:>2s} padA_z={v.get('padA_z')} sep={v.get('sep_ap_mm')} t_sep={v.get('t_sep')} n={v.get('n')}"
              f" intoH5={v.get('into_H5')} load={v.get('load_N')} N fires={v.get('fires')}"
              + (f" err={v['error']}" if "error" in v else ""))
    print(f"  A7d min={o['A7d_min_N']} N fires={o['A7d_fires']}/{len(o['A7d'])}")
    es = o.get("end_stage") or {}
    print(f"  end stage k={es.get('k')} holder={es.get('holder')} core_world_minus_C_mm={es.get('core_world_minus_C_mm')}"
          f" (|.|={es.get('norm_mm')})  max over stages={o.get('max_world_offset_mm')}"
          f"  core_rot max over turns={o['core_rot_max_deg']}")
    print("  edges (turn / reorient):")
    for e in o["edges"]:
        if e["op"].startswith("turn") or e["op"] == "carry":
            print(f"   op{e['i']:>2d} {e['op']:8s} exec={e['executed']!s:5s} pass={e['passed']!s:5s}"
                  f" new={e.get('new_edge_idx', '-')} {e['edge']}")
    print(f"  new edges executed={o['new_edges_executed']} passed={o['new_edges_passed']}"
          f" executed-not-passed={o['new_edges_failed_any']} expected(dev_selection)={o['new_edges_expected']}")
    for n in o["notes"]:
        print(f"  NOTE: {n}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tours", nargs="*", help="tour_*.json (default seq_dev/c3/tour_*.json)")
    ap.add_argument("--json", default=str(HERE / "results" / "c3" / "analyze_c3.json"))
    ap.add_argument("--selection", default=str(HERE / "results" / "dev_selection.json"))
    a = ap.parse_args()
    files = [Path(f) for f in a.tours] or sorted((HERE / "seq_dev" / "c3").glob("tour_*.json"))
    sel = json.loads(Path(a.selection).read_text(encoding="utf-8"))
    new8 = [edge_key(e) for e in sel["new_edges"]]
    expected = {s["seq_seed"]: s["new_edge_idx"] for s in sel["selected"]}
    res = []
    for f in files:
        o = analyze(f.resolve(), new8, expected)
        report(o)
        res.append(o)
    ux = sorted(set().union(*[o["new_edges_executed"] for o in res])) if res else []
    up = sorted(set().union(*[o["new_edges_passed"] for o in res])) if res else []
    union = {"new_edges_total": len(new8), "executed_union": ux, "passed_union": up,
             "not_executed": [i for i in range(1, len(new8) + 1) if i not in ux],
             "not_passed": [i for i in range(1, len(new8) + 1) if i not in up]}
    print(f"== union over {len(res)} tour(s): new edges executed {ux}, passed {up} of 1..{len(new8)};"
          f" not executed {union['not_executed']}, not passed {union['not_passed']}")
    for i, e in enumerate(new8, 1):
        print(f"   new edge {i}: {list(e)}  executed={i in ux} passed={i in up}")
    outp = Path(a.json)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps({"label": "FACT (computed from records); UNSCORED development tours",
                                "thresholds": TH_NAME,
                                "rules": {"R2": {"closed_mm": R2_CLOSED_MM, "trim_start_s": R2_TRIM_START_S,
                                                 "trim_end_s": R2_TRIM_END_S, "limit_mm": R2_LIMIT_MM,
                                                 "consecutive": R2_CONSEC},
                                          "A7d": {"sep_mm": A7D_SEP_MM, "sep_vert_mm": A7D_SEP_VERT_MM,
                                                  "padA_z_vert": A7D_PADZ_VERT, "win_s": A7D_WIN_S,
                                                  "limit_N": A7D_LIMIT_N}},
                                "tours": res, "union": union}, indent=1, default=float), encoding="utf-8")
    print(f"wrote {outp}")


if __name__ == "__main__":
    main()
