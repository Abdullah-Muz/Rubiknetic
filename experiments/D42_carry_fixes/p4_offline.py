"""D42 P4 offline check (UNSCORED; numpy + seq_tour's pure rule functions, no model, no simulation): the carry-loss rule
exactly as seq_tour runs it online (carry_rule_state / carry_loss_update on each 200 Hz monitor sample of a C2_carry
phase, A's band SG.THRESHOLDS[SG.ACTIVE]["band"]["apA"]) replayed on every recorded carry with monitor samples, and the
A-empty test (A_EMPTY_MM) on the recorded A2/I1 decisions and handoff phases.

Records read from the main working tree (read-only): the D10 pre-freeze pilot (E9_scored_g4/pilot_d10, 6 tours) and every
earlier D26 / D28 tour folder whose signal file has a C2_carry phase. A carry is "held" when its audit is clean (the
record's phase entries, seq_tour.carry_audit over C1_park / C2_carry / C3_unpark) has no support failure (ok_support:
no unsupported step); its other audit failures (stand / block contact) are listed but do not make the cube lost.
Regression re-runs of a tour (bit-identical repeats in seq_dev/p184, p185, s4_regress, regress) are counted once in the
"unique" counts (key: record name, carry phase, start time).

Output: p4_offline.json and a summary on stdout: per carry the rule's decision and margins (A's aperture min / max vs
its band, B's F/T change max after the reference window, B's tracking error max), fires on held carries (false alarms)
and on lost carries; s28149 carry 3's fire time.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1]
sys.path.insert(0, str(WT / "experiments" / "D28_g4_planner"))
import seq_tour as ST  # noqa: E402

EXP = Path("/mnt/c/dev/Rubiknetic/experiments")
BAND = tuple(ST.SG.THRESHOLDS[ST.SG.ACTIVE]["band"]["apA"])
PEN = float(ST.TA.T["penetration_mm"])


def records():
    """(group, record path, signals path) for every recorded tour with carry phases."""
    out = []
    d10 = EXP / "E9_scored_g4/pilot_d10/run/results/D10"
    for f in sorted(d10.glob("s*.signals.npz")):
        out.append(("D10", d10 / f.name.replace(".signals.npz", ".json"), f))
    for f in sorted(list(EXP.glob("D26_handoff_pilot/**/signals_*.npz")) + list(EXP.glob("D28_g4_planner/**/signals_*.npz"))):
        r = f.parent / f.name.replace("signals_", "tour_").replace(".npz", ".json")
        if r.exists():
            out.append((str(f.parent.relative_to(EXP)), r, f))
    return out


def carry_phase_groups(names):
    """The record's carries: lists of phase names C1_park[#n], C2_carry[#n], C3_unpark[#n] in execution order."""
    groups, cur = [], None
    for n in names:
        base = n.split("#")[0]
        if base == "C1_park":
            cur = [n]
            groups.append(cur)
        elif base in ("C2_carry", "C3_unpark") and cur is not None:
            cur.append(n)
        else:
            cur = None
    return groups


def replay(sig, ph):
    S = {k.split("|")[1]: sig[k] for k in sig.files if k.startswith(ph + "|")}
    st = ST.carry_rule_state()
    for i in range(len(S["t"])):
        ST.carry_loss_update(st, {"t": float(S["t"][i]), "apA": float(S["apA"][i]), "f": S["f"][i],
                                  "track_mm": float(S["track_mm"][i])}, BAND)
    return st, S


def main():
    rows, empty_rows = [], []
    for grp, rpath, spath in records():
        r = json.loads(rpath.read_text(encoding="utf-8"))
        sig = np.load(spath)
        P = r.get("phases") or {}
        sig_ph = {k.split("|")[0] for k in sig.files if "|" in k}
        for g in carry_phase_groups(list(P)):
            c2 = [x for x in g if x.split("#")[0] == "C2_carry"]
            if not c2 or c2[0] not in sig_ph:
                continue
            st, S = replay(sig, c2[0])
            failed = ST.carry_audit([P[x] for x in g], PEN)
            f = st["fired"]
            rows.append({"group": grp, "record": rpath.name, "carry_phase": c2[0], "t_start": float(S["t"][0]),
                         "audit_failed": failed, "held": "ok_support" not in failed,
                         "fired": None if f is None else {k: (round(v, 4) if isinstance(v, float) else v)
                                                          for k, v in f.items()},
                         "apA_min": round(st["apA_min"], 3), "apA_max": round(st["apA_max"], 3),
                         "dF_max_N": round(st["dF_max_N"], 3), "track_max_mm": round(st["track_max_mm"], 3),
                         "samples": st["n"]})
        # A-empty test: the latest apA at every recorded A2/I1 decision, and A's aperture over every B-receive phase
        for o in r.get("online_decisions") or []:
            ph = o.get("phase")
            if o.get("rule") in ("A2", "I1") and ph and f"{ph}|apA" in sig.files:
                ap = sig[f"{ph}|apA"]
                empty_rows.append({"group": grp, "record": rpath.name, "phase": ph, "rule": o["rule"],
                                   "ok": o.get("ok"), "apA_last": round(float(ap[-1]), 3),
                                   "apA_min_phase": round(float(ap.min()), 3)})
    held = [x for x in rows if x["held"]]
    lost = [x for x in rows if not x["held"]]
    uniq = {(x["record"], x["carry_phase"], round(x["t_start"], 3)) for x in held}
    uniq_lost = {(x["record"], x["carry_phase"], round(x["t_start"], 3)) for x in lost}
    s49 = next((x for x in rows if x["record"] == "s28149.json" and x["carry_phase"] == "C2_carry#3"), None)
    fails_held = [x for x in held if x["fired"]]
    summ = {
        "band_apA_mm": BAND, "rule": {"ap_n": ST.CARRY_AP_N, "ft_N": ST.CARRY_FT_N, "track_mm": ST.CARRY_TRACK_MM,
                                      "ft_ref_samples": ST.CARRY_FT_REF_N},
        "n_carries": len(rows), "n_held": len(held), "n_held_unique": len(uniq), "n_lost": len(lost),
        "n_lost_unique": len(uniq_lost),
        "held_with_other_audit_failures": [[x["group"], x["record"], x["carry_phase"], x["audit_failed"]]
                                           for x in held if x["audit_failed"]],
        "fires_on_held": len(fails_held), "fires_on_held_rows": fails_held,
        "held_margins": {
            "apA_min_mm": min(x["apA_min"] for x in held), "apA_max_mm": max(x["apA_max"] for x in held),
            "apA_margin_low_mm": round(min(x["apA_min"] for x in held) - BAND[0], 3),
            "apA_margin_high_mm": round(BAND[1] - max(x["apA_max"] for x in held), 3),
            "dF_max_N": max(x["dF_max_N"] for x in held), "track_max_mm": max(x["track_max_mm"] for x in held)},
        "held_margins_D10": {
            "n": sum(1 for x in held if x["group"] == "D10"),
            "apA_min_mm": min(x["apA_min"] for x in held if x["group"] == "D10"),
            "apA_max_mm": max(x["apA_max"] for x in held if x["group"] == "D10"),
            "dF_max_N": max(x["dF_max_N"] for x in held if x["group"] == "D10"),
            "track_max_mm": max(x["track_max_mm"] for x in held if x["group"] == "D10")},
        "lost": lost, "s28149_carry3": s49,
        "a_empty_mm": ST.A_EMPTY_MM,
        "a2i1_decisions": {"n": len(empty_rows),
                           "apA_last_min_ok": min((x["apA_last"] for x in empty_rows if x["ok"]), default=None),
                           "apA_last_min_failed": min((x["apA_last"] for x in empty_rows if not x["ok"]), default=None),
                           "would_be_empty": [x for x in empty_rows if x["apA_last"] < ST.A_EMPTY_MM],
                           "failed": [x for x in empty_rows if not x["ok"]]},
        "per_group": {},
    }
    for x in rows:
        g = summ["per_group"].setdefault(x["group"], {"carries": 0, "held": 0, "fires_held": 0, "fires_lost": 0})
        g["carries"] += 1
        g["held"] += x["held"]
        g["fires_held"] += bool(x["held"] and x["fired"])
        g["fires_lost"] += bool((not x["held"]) and x["fired"])
    (HERE / "p4_offline.json").write_text(json.dumps({"summary": summ, "carries": rows, "a2i1": empty_rows}, indent=1,
                                                     default=float), encoding="utf-8")
    print(json.dumps({k: v for k, v in summ.items() if k not in ("fires_on_held_rows",)}, indent=1, default=float)[:6000])


if __name__ == "__main__":
    main()
