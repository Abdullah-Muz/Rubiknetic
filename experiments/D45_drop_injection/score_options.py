"""Offline scorer: the present release check (A7d with C2c, P-198) and other forms of it, applied to finished D45 trials
or to the six drops recorded before D45. UNSCORED tooling. Reads records only; imports no executor and no MuJoCo;
changes nothing that a tour or a verdict uses. No threshold is fitted here (P-201 (2)): the options are fixed below.

    python -B experiments/D45_drop_injection/score_options.py --runs experiments/D45_drop_injection/runs [--json FILE]
    python -B experiments/D45_drop_injection/score_options.py --recorded [--json FILE]

What each number means was written before any D45 trial ran: STAGE0_READINGS_BEFORE_RUN.md. D45 cannot measure how often
the check stops a clean tour by mistake.

Per trial: the label (what really happened) comes from fingertip forces and the cube's position only (inject.py
label_release, and height_rule for drops that it leaves unclassified; never from the wrist force, the apertures or a decision). The options are replayed on the recorded wrist
force and apertures of the release phase. Times are counted from the last fingertip contact (P-185 (2): all four
fingertips below 0.05 N for 0.1 s, searched from the first unsupported step), as the G4 criterion for TF5 does, and from
A's last contact (DESIGN section 3).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("_d45_inject_for_scoring", HERE / "inject.py")
inj = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inj)

LIMIT_S = 0.2                                   # P-185 (2): decision at most 0.2 s after the last fingertip contact
CONTACT_N, GONE_S = 0.05, 0.1                   # P-185 (2) last contact
APB_BAND = (54.68, 56.18)                       # B's closing-aperture band (signals.py dev3), used by option (e)
NOISE_N, TARE_N = 0.1, 60                       # simulator F/T noise per axis and sample; samples in the tare
PRESENT = "a"
OPTIONS = {                                     # RELEASE_CHECK_RISK_2026-12-24.md section 3; fixed, never fitted here
    "a": {"name": "(a) present rule, S = 2.5"},
    "b2.0": {"name": "(b) S = 2.0", "S": 2.0},
    "b1.5": {"name": "(b) S = 1.5", "S": 1.5},
    "b1.0": {"name": "(b) S = 1.0", "S": 1.0},
    "c1": {"name": "(c1) judge from 58.5 mm aperture", "sep": 58.5},
    "d": {"name": "(d) one more window before a stop", "flats": 2},
    "e": {"name": "(e) re-check while B's aperture is in band", "apb": True},
}
LOSS = ("dropped", "partial_load")
MIN_LOSSES = 5                                  # readings page: smallest n for which 0 misses shows detection > 50 %
MANY_PAST = 4                                   # readings page: 4 of 10, the first count above DESIGN section 4's 10 of 30
RECORDED = {                                    # the six recorded real drops (all with B open)
    "29887": "D26_handoff_pilot/dev_runs3/handoff_29887_F5.json",
    "29873": "D26_handoff_pilot/pilot_runs/handoff_29873_F5_F5.json",
    "29874": "D26_handoff_pilot/pilot_runs/handoff_29874_F5_F5.json",
    "28134": "D28_g4_planner/seq_dev/p184/faults/tour_28134_c1_TF5.json",
    "28143": "D28_g4_planner/seq_dev/p184/faults/tour_28143_c1_TF5.json",
    "28144": "D28_g4_planner/seq_dev/p184/faults/tour_28144_straddle_TF5.json",
}


# ---- the check, with options -----------------------------------------------------------------------------------------
def separation_mm(padA_z, o: dict) -> float:
    if "sep" in o:
        return float(o["sep"])
    return inj.SEP_AP_VERT_MM if float(np.asarray(padA_z, float)[0]) > inj.PADA_Z_VERT else inj.SEP_AP_MM


def decide(ts, fz, apA, apB, padA_z, o: dict) -> dict:
    """The check replayed on one release phase, sample by sample as seq_tour does it. `o`: S (slope limit), sep
    (separation aperture), flats (how many low and flat windows make a stop), apb (a low and flat window is looked at
    again while B's aperture is in its band). decision: ok, drop or None (no window closed, or never separated)."""
    ts, fz, apA, apB = (np.asarray(x, float) for x in (ts, fz, apA, apB))
    S, need, out = o.get("S", inj.A7D_SLOPE_N_S), o.get("flats", 1), {"decision": None, "t_decision": None, "t_sep": None, "windows": [], "failsafe": False}
    if not len(ts):
        return out
    sep, t_sep, t0, wt, wf, flats = separation_mm(padA_z, o), None, None, [], [], 0
    for i in range(len(ts)):
        t = float(ts[i])
        if t_sep is None:
            if apA[i] <= sep:
                continue
            t_sep = t0 = out["t_sep"] = t
        if t < t0 + inj.A7D_WIN_S - 1e-9:
            wt.append(t)
            wf.append(float(fz[i]))
            continue
        m = float(np.mean(wf))
        s = float(np.polyfit(np.asarray(wt) - wt[0], wf, 1)[0]) if len(wt) >= 2 and wt[-1] > wt[0] else 0.0
        if m >= inj.A7D_MIN_N:
            d = "ok"
        elif m < -inj.A7D_MIN_N or s > S:
            d = "recheck"
        elif o.get("apb") and APB_BAND[0] <= apB[i] <= APB_BAND[1]:
            d = "recheck"
        else:
            flats += 1
            d = "drop" if flats >= need else "recheck"
        if d == "recheck" and t >= t_sep + inj.A7D_HORIZON_S - 1e-9:
            d, out["failsafe"] = "drop", True
        out["windows"].append({"t1": t, "mean_N": m, "slope_N_s": s, "decision": d})
        if d != "recheck":
            out.update(decision=d, t_decision=t)
            return out
        t0, wt, wf = t, [], []
    if out["windows"]:                          # still looking when the release phase ends: a stop (seq_tour a7d_finish)
        out.update(decision="drop", t_decision=out["windows"][-1]["t1"], failsafe=True)
    return out


def watch(ts, fz, t0: float):
    """P-184 (b): after an "ok" given before B's grasp check, stop at the first 0.15 s mean below 0.11 N. Time or None."""
    buf = []
    for t, f in zip(np.asarray(ts, float), np.asarray(fz, float)):
        if t < t0 - 1e-9:
            continue
        buf.append((t, f))
        while buf and buf[0][0] < t - inj.A7D_WIN_S + 1e-9:
            buf.pop(0)
        if t - t0 >= inj.A7D_WIN_S - 1e-9 and float(np.mean([x for _, x in buf])) < inj.A7D_MIN_N:
            return float(t)
    return None


def last_contact(t, tips, t_from: float):
    """P-185 (2): first time at or after t_from from which every fingertip stays below 0.05 N for 0.1 s, else None."""
    start = None
    for x, f in zip(np.asarray(t, float), np.asarray(tips, float).max(axis=1)):
        if x < t_from:
            continue
        if f < CONTACT_N:
            start = float(x) if start is None else start
            if x - start >= GONE_S - 1e-9:
                return start
        else:
            start = None
    return None


# ---- exact chances when the sensor noise is drawn again (no random numbers) --------------------------------------------
_X, _W = np.polynomial.hermite_e.hermegauss(41)
_E, _P = _X * NOISE_N / math.sqrt(TARE_N), _W / _W.sum()
_cdf = np.vectorize(lambda z: 0.5 * math.erfc(-z / math.sqrt(2.0)), otypes=[float])


def redraw(ts, f0, apA, apB, padA_z, o: dict) -> dict:
    """Chances over new sensor noise, the motion as recorded. f0: noise-free tared load. {"ok": chance of "ok",
    "stop": [(time, chance of a stop at that time), ...]}. Window means and slopes are independent normals given the
    tare error, which is integrated over 41 nodes."""
    ts, f0, apA, apB = (np.asarray(x, float) for x in (ts, f0, apA, apB))
    i = np.flatnonzero(apA > separation_mm(padA_z, o))
    n, nw = int(round(inj.A7D_WIN_S * 200)), int(round(inj.A7D_HORIZON_S / inj.A7D_WIN_S))
    ws = [] if not len(i) else [(int(i[0]) + n * w + (w > 0), int(i[0]) + n * (w + 1)) for w in range(nw)]
    ws = [(a, b) for a, b in ws if b < len(ts)]
    out, st = {"ok": 0.0, "stop": []}, {0: np.ones_like(_E)}
    for w, (a, b) in enumerate(ws):
        y, x = f0[a:b], ts[a:b] - ts[a:b].mean()
        m, s = y.mean() - _E, float((x * y).sum() / (x * x).sum())
        sm, ss = NOISE_N / math.sqrt(b - a), NOISE_N / math.sqrt(float((x * x).sum()))
        ok, rev = _cdf((m - inj.A7D_MIN_N) / sm), _cdf((-inj.A7D_MIN_N - m) / sm)
        up = float(_cdf((s - o.get("S", inj.A7D_SLOPE_N_S)) / ss))
        low = 1 - ok - rev
        again, flat = rev + low * up, low * (1 - up)
        if o.get("apb") and APB_BAND[0] <= apB[b] <= APB_BAND[1]:
            again, flat = again + flat, 0 * flat
        new, stop = {}, 0.0
        for c, q in st.items():
            out["ok"] += float((_P * q * ok).sum())
            if w == len(ws) - 1:
                stop += float((_P * q * (again + flat)).sum())
                continue
            new[c] = new.get(c, 0) + q * again
            if c + 1 >= o.get("flats", 1):
                stop += float((_P * q * flat).sum())
            else:
                new[c + 1] = new.get(c + 1, 0) + q * flat
        st = new
        out["stop"].append((float(ts[b]), stop))
    return out


def height_rule(tr, t_start: float) -> dict | None:
    """Second, additive rule for a lost cube (readings page, section 2). inject.label_release asks for a fall of 5 mm AFTER
    A's last touch; a falling cube that still brushes A's pads for up to 0.1 s has little height left then, and three of
    the six recorded drops stay "unclassified". Here: no gripper supports the cube (both fingertips above 0.5 N) for at
    least 0.1 s while it is more than 5 mm below its height at the start of the release. Resting: a B fingertip carries
    0.2 N or more for 0.1 s before the cube is free of B for 0.1 s."""
    q = np.asarray(tr, float)
    q = q[q[:, 0] >= t_start - 1e-9]
    if not len(q):
        return None
    t, f, drop = q[:, 0], q[:, 3:7], q[0, 13] - q[:, 13]
    lost = ~(f[:, :2] > inj.SUPPORT_N).all(1) & ~(f[:, 2:] > inj.SUPPORT_N).all(1) & (drop > inj.FALL_MM)
    run = inj.runs(lost, t, inj.MIN_INTERVAL_S)
    if not run:
        return None
    touch = (f[:, 2:] >= inj.B_TIP_N).any(1)
    rest, free = inj.runs(lost & touch, t, inj.MIN_INTERVAL_S), inj.runs(lost & ~touch, t, inj.MIN_INTERVAL_S)
    if rest and (not free or rest[0][0] < free[0][0]):
        return {"label": "partial_load", "sub_label": "rests (height rule)", "t_loss": float(t[rest[0][0]])}
    return {"label": "dropped", "sub_label": "height rule", "t_loss": float(t[run[0][0]])}


# ---- records -----------------------------------------------------------------------------------------------------------
def _npz(p: Path) -> dict:
    with np.load(p, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _phase_order(sig: dict) -> list[str]:
    return sorted((k[:-2] for k in sig if k.endswith("|t") and len(sig[k])), key=lambda p: float(sig[p + "|t"][0]))


def make_trial(tid: str, cls: str, hold: str, release: str, rec: dict, tr, tr_phases, sig: dict, label: dict | None = None) -> dict:
    tr = np.asarray(tr, float)
    names = [str(x) for x in tr_phases]
    if label is None:                           # from the trace; the cube's rotation is not in it and is not judged
        rows = np.flatnonzero(tr[:, 1] == names.index(release)) if release in names else np.array([], int)
        if not len(rows):
            label = {"label": "no_release", "reason": f"no {release} phase (A never released)"}
        else:
            label = inj.label_release(tr[:, 0], tr[:, 3:7], tr[:, 13] * 1e-3, tr[:, 10:13] * 1e-3,
                                      np.repeat(np.eye(3)[None], len(tr), 0), float(tr[rows[0], 0]))
    raw = label.get("label")
    if raw == "unclassified":                   # only added to, never overruled
        label = {**label, **(height_rule(tr, float(label["t_start"])) or {})}
    return {"id": tid, "class": cls, "hold": hold, "release": release, "rec": rec, "tr": tr, "sig": sig, "label": label, "label_D45": raw}


def load_recorded(tid: str, root: Path) -> dict:
    j = Path(root) / RECORDED[tid]
    r = json.loads(j.read_text(encoding="utf-8"))
    tag = j.stem.split("_", 1)[1]
    T, sig = _npz(j.parent / f"trace_{tag}.npz"), _npz(j.parent / f"signals_{tag}.npz")
    rel = [p for p in r["phases"] if re.fullmatch(r"H4(_\d+)?", p)][-1]
    return make_trial(tid, "recorded", r.get("hold") or "c1", rel, r, T["tr"], T["phases"], sig)


def load_run(d: Path) -> dict:
    """One finished D45 trial folder (inject.py run_trial). The label is recomputed from audit.npz with inject.py's own
    function, which also uses the cube's rotation, and compared with the stored one."""
    s = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    sp = s["spec"]
    j = sorted([*d.glob("tour_*.json"), *d.glob("handoff_*.json")])
    if len(j) != 1:
        raise ValueError(f"{d}: {len(j)} record files")
    tag = j[0].stem.split("_", 1)[1]
    rec = json.loads(j[0].read_text(encoding="utf-8"))
    T, sig, au = _npz(d / f"trace_{tag}.npz"), _npz(d / f"signals_{tag}.npz"), _npz(d / "audit.npz")
    again = inj.score_trial(sp, au["rows"], [str(x) for x in au["phase_names"]], sig, rec)["label"]
    t = make_trial(sp["id"], sp["class"], sp["hold"], sp["phases"]["release"], rec, T["tr"], T["phases"], sig, again)
    stored = ((s.get("score") or {}).get("label") or {}).get("label")
    t["label_agrees"], t["flags"] = stored == again.get("label"), s.get("stop_and_report")
    return t


# ---- scoring ----------------------------------------------------------------------------------------------------------
def _later(t: dict, t0: float) -> tuple[np.ndarray, np.ndarray]:
    """tared load from the release phase to the end of B's grasp check (H2_k, H3_k), in time order."""
    k = t["release"][2:]
    ph = [p for p in _phase_order(t["sig"]) if re.fullmatch(rf"H[234]{re.escape(k)}(#\d+)?", p)]
    ph = [p for p in ph if t["sig"][p + "|t"][-1] >= t0]
    if not ph:
        return np.array([]), np.array([])
    z = float(np.asarray(t["sig"]["tare"], float)[2])
    return np.concatenate([t["sig"][p + "|t"] for p in ph]), np.concatenate([t["sig"][p + "|f"][:, 2] for p in ph]) - z


def score(t: dict) -> dict:
    lab, rel, sig, tr = t["label"], t["release"], t["sig"], t["tr"]
    r = {"id": t["id"], "class": t["class"], "hold": t["hold"], "label": lab.get("label"), "sub_label": lab.get("sub_label"),
         "label_D45": t.get("label_D45"), "label_agrees": t.get("label_agrees"), "loss": lab.get("label") in LOSS, "t_A_last_contact": lab.get("t_Alc"),
         "t_last_contact": None, "B_held_throughout": None, "B_was_closed": None, "options": {}, "stops": []}
    if f"{rel}|t" not in sig or np.isnan(np.asarray(sig.get("tare", [np.nan]), float)).any():
        return r
    ts, f, z = sig[f"{rel}|t"], sig[f"{rel}|f"][:, 2], float(np.asarray(sig["tare"], float)[2])
    fu = t["rec"].get("first_unsupported_t")
    fu = lab.get("first_unsupported_t") if fu is None else fu
    if fu is not None:
        r["t_last_contact"] = last_contact(tr[:, 0], tr[:, 3:7], float(fu))
    w = tr[:, 0] >= float(ts[0]) - 1e-9
    b = (tr[w][:, 5:7] > inj.SUPPORT_N).all(axis=1)
    r["B_held_throughout"], r["B_was_closed"] = bool(len(b) and b.all()), bool(b[tr[w][:, 0] < (lab["t_loss"] if lab.get("t_loss") is not None else np.inf)].any())
    ap = (sig[f"{rel}|apA"], sig[f"{rel}|apB"], sig[f"{rel}|padA_z"] if f"{rel}|padA_z" in sig else [0.0])
    i = np.clip(np.searchsorted(tr[:, 0], ts - 1e-6), 0, len(tr) - 1)
    h0 = sig["H0|t"][-TARE_N:] if "H0|t" in sig else None
    f0 = None
    if h0 is not None and np.abs(tr[i, 0] - ts).max() < 1e-6:
        f0 = tr[i, 16] - tr[np.clip(np.searchsorted(tr[:, 0], h0 - 1e-6), 0, len(tr) - 1), 16].mean()
    lat = lambda x, ref: None if x is None or ref is None else float(x - ref)
    for key, o in OPTIONS.items():
        d = decide(ts, f - z, *ap, o)
        e = {"decision": d["decision"], "t_decision": d["t_decision"], "failsafe": d["failsafe"], "n_windows": len(d["windows"]),
             "after_last_contact_s": lat(d["t_decision"], r["t_last_contact"]) if d["decision"] == "drop" else None,
             "after_A_last_contact_s": lat(d["t_decision"], lab.get("t_Alc")) if d["decision"] == "drop" else None}
        if f0 is not None:
            q = redraw(ts, f0, *ap, o)
            e["chance_ok"] = q["ok"]
            e["first_decision_after_last_contact_s"] = lat(q["stop"][0][0], r["t_last_contact"]) if q["stop"] else None
            e["chance_late"] = None if r["t_last_contact"] is None else sum(p for x, p in q["stop"] if x - r["t_last_contact"] > LIMIT_S + 1e-9)
        r["options"][key] = e
    a = r["options"][PRESENT]
    if a["decision"] == "drop":
        r["stops"].append(("check", a["t_decision"]))
    fault = t["rec"].get("fault")
    early = t["class"] == "AD" or (fault.get("id") if isinstance(fault, dict) else fault) == "TF5"
    for key, e in r["options"].items():         # the watch exists only when A let go before B's grasp check (TF5)
        if early and e["decision"] == "ok":
            e["watch_t"] = watch(*_later(t, e["t_decision"]), e["t_decision"])
            e["watch_after_last_contact_s"] = lat(e["watch_t"], r["t_last_contact"])
            e["watch_decidable"] = a["decision"] == "ok"      # after a recorded stop B never closed: nothing to replay
    if early and a.get("watch_t") is not None:
        r["stops"].append(("watch", a["watch_t"]))
    ss = t["rec"].get("safe_stop")
    if isinstance(ss, dict) and str(ss.get("reason", "")).startswith("A2/I1"):
        bad = [x.get("t") for x in t["rec"].get("online_decisions") or [] if not x.get("ok") and x.get("phase", "").startswith("H2" + rel[2:])]
        r["stops"].append(("grasp check", bad[-1] if bad else ss.get("t")))
    r["first_stop"] = min(r["stops"], key=lambda x: x[1]) if r["stops"] else None
    if r["loss"]:
        if r["first_stop"] is None:
            r["present"] = "not stopped"
        elif r["t_last_contact"] is None:
            r["present"] = "time not decidable"
        else:
            r["present"] = "late" if r["first_stop"][1] - r["t_last_contact"] > LIMIT_S + 1e-9 else "in time"
    return r


def lower_bound(n: int, a: float = 0.05) -> float:
    """one-sided 95 % lower bound on a detection rate after n of n."""
    return 0.0 if n == 0 else a ** (1.0 / n)


def reading(rows: list[dict]) -> dict:
    """The readings of STAGE0_READINGS_BEFORE_RUN.md section 4, by its numbers. Marker ids R1-R7 as on the page."""
    loss = [r for r in rows if r["loss"]]
    held = [r for r in rows if r["label"] == "held"]
    c1 = [r for r in loss if r["hold"] == "c1"]
    out = {"n_trials": len(rows), "n_loss": len(loss), "n_loss_c1": len(c1), "n_held": len(held),
           "n_other": len(rows) - len(loss) - len(held)}
    clear_ok = [r["id"] for r in loss if r["label"] == "dropped" and r["options"].get(PRESENT, {}).get("decision") == "ok"]
    unsafe = sorted({r["id"] for r in loss if r["present"] == "not stopped"} | set(clear_ok))         # R1
    late = [r["id"] for r in loss if r["present"] == "late"]                                          # R2
    open_ = [r["id"] for r in loss if r["present"] == "time not decidable"]
    if unsafe:
        verdict = "UNSAFE"
    elif late:
        verdict = "TOO SLOW"
    elif not open_ and len(c1) >= MIN_LOSSES:
        verdict = "ADEQUATE FOR THE DROPS SEEN"                                                       # R3
    else:
        verdict = "SAYS NOTHING (too few one-layer drops, or a time that cannot be decided)"          # R4
    ad = [r for r in rows if r["class"] == "AD"]
    past = [r["id"] for r in ad if r["loss"] and r["options"].get(PRESENT, {}).get("decision") == "ok"]
    out.update({"present_rule": verdict, "unsafe_trials": unsafe, "late_trials": late, "undecidable_trials": open_,
                "detection_lower_bound_c1": lower_bound(len(c1)) if not unsafe else None,
                "drops_past_the_first_look_AD": past, "separate_rule_needed": len(past) >= MANY_PAST,   # R5
                "stops_on_a_held_cube": [r["id"] for r in held if r["options"].get(PRESENT, {}).get("decision") == "drop"]})
    B = {}
    for k in OPTIONS:                                                                                 # R6
        if k == PRESENT:
            continue
        base = [r for r in loss if r["options"].get(PRESENT, {}).get("decision") == "drop" and r["t_last_contact"] is not None]
        worse = [r["id"] for r in base if r["options"][PRESENT]["after_last_contact_s"] <= LIMIT_S + 1e-9
                 and (r["options"][k]["decision"] != "drop" or r["options"][k]["after_last_contact_s"] > LIMIT_S + 1e-9)]
        n1 = sum(r["hold"] == "c1" for r in base)
        B[k] = {"worse_than_present": worse, "n_compared": len(base), "n_compared_c1": n1,
                "reading": "BLOCKED" if worse else "NOT BLOCKED BY D45" if n1 >= MIN_LOSSES else "SAYS NOTHING"}
    closed = [r["id"] for r in loss if r["B_was_closed"]]                                             # R7
    fooled = [r["id"] for r in loss if r["B_held_throughout"]]
    out["choice_B"] = B
    out["choice_C"] = {"drops_with_B_closed": closed, "drops_that_pass_the_B_held_test": fooled,
                       "reading": "TEST FAILS" if fooled else "TEST HELD ON THESE" if closed else "SAYS NOTHING"}
    return out


# ---- output -----------------------------------------------------------------------------------------------------------
def _f(x, n=3):
    return "-" if x is None else f"{x:.{n}f}"


def report(rows: list[dict]) -> str:
    L = ["UNSCORED. D45 cannot measure how often a clean tour is stopped by mistake.", "",
         "| trial | class | hold | what happened | D45's own label | first stop (present robot) | after last contact, s | B held throughout |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        fs = r.get("first_stop")
        x = None if not fs or r["t_last_contact"] is None else fs[1] - r["t_last_contact"]
        L.append(f"| {r['id']} | {r['class']} | {r['hold']} | {r['label']} ({r['sub_label']}) | {r['label_D45']} | {fs[0] if fs else 'none'} | {_f(x)} | {r['B_held_throughout']} |")
    L += ["", "Decision of each option: d = stop, ok = passed; time after the last contact in s; chance that new sensor noise makes it pass / makes the stop late", "",
          "| trial | " + " | ".join(o["name"] for o in OPTIONS.values()) + " |", "|---" * (len(OPTIONS) + 1) + "|"]
    for r in rows:
        c = []
        for k in OPTIONS:
            e = r["options"].get(k)
            if e is None:
                c.append("-")
                continue
            p = "" if e.get("chance_ok") is None else f" [{e['chance_ok']:.1e} / {_f(e.get('chance_late'))}]"
            q = f"; watch {_f(e['watch_after_last_contact_s'])}" if e.get("watch_t") is not None and e["watch_decidable"] else ""
            c.append(f"{'d' if e['decision'] == 'drop' else e['decision']} {_f(e['after_last_contact_s'])}{q}{p}")
        L.append(f"| {r['id']} | " + " | ".join(c) + " |")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--runs", type=Path, help="folder of finished D45 trials (one subfolder each)")
    g.add_argument("--recorded", action="store_true", help="the six drops recorded before D45")
    ap.add_argument("--root", type=Path, default=REPO / "experiments", help="experiments folder for --recorded")
    ap.add_argument("--json", type=Path, help="also write the result here (new file, never inside --runs)")
    a = ap.parse_args(argv)
    if a.json is not None:
        if a.json.exists():
            print(f"REFUSED: {a.json} exists", file=sys.stderr)
            return 2
        if a.runs is not None and a.runs.resolve() in a.json.resolve().parents:
            print("REFUSED: --json lies inside the records folder", file=sys.stderr)
            return 2
    if a.recorded:
        rows, skipped = [score(load_recorded(t, a.root)) for t in RECORDED], []
    else:
        ds = sorted(d for d in a.runs.iterdir() if d.is_dir()) if a.runs.is_dir() else []
        done = [d for d in ds if (d / "summary.json").exists() and (d / "audit.npz").exists()]
        skipped = [d.name for d in ds if d not in done]
        if not done:
            print(f"no finished trial in {a.runs}", file=sys.stderr)
            return 2
        rows = [score(load_run(d)) for d in done]
    out = {"status": "UNSCORED", "source": "recorded drops" if a.recorded else str(a.runs), "skipped_folders": skipped, "trials": rows, "reading": reading(rows)}
    print(report(rows))
    print("\nskipped folders (no finished trial):", skipped or "none")
    if not a.recorded:
        print("\nreading by the numbers of STAGE0_READINGS_BEFORE_RUN.md:\n" + json.dumps(out["reading"], indent=1))
    if a.json is not None:
        with open(a.json, "x", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=float)
    return 0


if __name__ == "__main__":
    sys.exit(main())
