"""Offline scorer: the present release check (A7d with C2c, P-198) and other forms of it, applied to finished D45 trials
or to the six drops recorded before D45. UNSCORED tooling. Reads records only; imports no executor and no MuJoCo;
changes nothing that a tour or a verdict uses. No threshold is fitted here (P-201 (2)): the options are fixed below.

    python -B experiments/D45_drop_injection/score_options.py --runs experiments/D45_drop_injection/runs [--json FILE]
                                                              [--height-rule-row P-NNN]
    python -B experiments/D45_drop_injection/score_options.py --recorded [--json FILE]

Both readings are always printed. The approved labels count, unless --height-rule-row names a decision-log row in which the
user approved the height rule in the agreed words, and that row stood in the log when every trial ran (agreed_row).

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
import datetime
import importlib.util
import json
import math
import re
import subprocess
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
LOG = "docs/DECISION_LOG.md"
AGREED = ("**D45: a second way to count a real drop** (adds to the labels approved in P-201 (2)): for at least 0.1 s no gripper supports the cube, "
          "and it is more than 5 mm lower than at the start of the release.")            # the row's text begins with this, word for word
LOSS = ("dropped", "partial_load")
MIN_LOSSES = 5                                  # readings page: smallest n for which 0 misses shows detection > 50 %
MIN_WATCH = 4                                   # readings page: fewest A/D drops for R5; the sign is a third or more (DESIGN section 4: 10 of 30)
SETTLE_S = 1.0                                  # a stopped tour is recorded for 1 s after the stop (seq_tour SAFE_STOP)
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


def came_to_rest(t, tips, t_from: float) -> bool:
    """Did the cube rest on B's open finger? A fingertip force of 0.2 N or more while B does not support the cube, over
    at least 0.1 s. A trembling contact counts as one contact as long as each break is shorter than 0.1 s (the same 0.1 s
    as in the last-contact rule). Only described; no reading depends on it."""
    t, f = np.asarray(t, float), np.asarray(tips, float)[:, 2:]
    i = np.flatnonzero((t >= t_from - 1e-9) & (f >= inj.B_TIP_N).any(1) & ~(f > inj.SUPPORT_N).all(1))
    start = None
    for a, b in zip(i, [*i[1:], None]):
        start = t[a] if start is None else start
        if t[a] - start >= inj.MIN_INTERVAL_S - 1e-9:
            return True
        if b is not None and t[b] - t[a] >= inj.MIN_INTERVAL_S - 1e-9:
            start = None
    return False


# ---- records -----------------------------------------------------------------------------------------------------------
STAGE0 = ("A03", "A04", "A05", "A06", "A07", "A08", "A09", "A10", "A11", "A12", "C0-8-1", "C0-8-2", "C0-10-1", "C0-10-2",
          "C0-11-1", "C0-11-2", "C0-12-1", "C0-12-2", "C0-13-1", "C0-13-2")        # run_stage0.sh, in its order


def _npz(p: Path) -> dict:
    with np.load(p, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _phase_order(sig: dict) -> list[str]:
    return sorted((k[:-2] for k in sig if k.endswith("|t") and len(sig[k])), key=lambda p: float(sig[p + "|t"][0]))


def make_trial(tid: str, cls: str, hold: str, release: str, rec: dict, tr, tr_phases, sig: dict, label: dict | None = None) -> dict:
    """`label`: the approved label (DESIGN section 3). `label_height`: the same, plus the height rule where it is unclassified."""
    tr = np.asarray(tr, float)
    names = [str(x) for x in tr_phases]
    if label is None:                           # from the trace; the cube's rotation is not in it and is not judged
        rows = np.flatnonzero(tr[:, 1] == names.index(release)) if release in names else np.array([], int)
        if not len(rows):
            label = {"label": "no_release", "reason": f"no {release} phase (A never released)"}
        else:
            label = inj.label_release(tr[:, 0], tr[:, 3:7], tr[:, 13] * 1e-3, tr[:, 10:13] * 1e-3,
                                      np.repeat(np.eye(3)[None], len(tr), 0), float(tr[rows[0], 0]))
    more = label
    if label.get("label") == "unclassified":    # only added to, never overruled
        more = {**label, **(height_rule(tr, float(label["t_start"])) or {})}
    return {"id": tid, "class": cls, "hold": hold, "release": release, "rec": rec, "tr": tr, "sig": sig, "label": label,
            "label_height": more, "broke": []}


def load_recorded(tid: str, root: Path) -> dict:
    j = Path(root) / RECORDED[tid]
    r = json.loads(j.read_text(encoding="utf-8"))
    tag = j.stem.split("_", 1)[1]
    T, sig = _npz(j.parent / f"trace_{tag}.npz"), _npz(j.parent / f"signals_{tag}.npz")
    rel = [p for p in r["phases"] if re.fullmatch(r"H4(_\d+)?", p)][-1]
    return make_trial(tid, "recorded", r.get("hold") or "c1", rel, r, T["tr"], T["phases"], sig)


def broken(tid: str, cls: str, hold: str, why: list[str]) -> dict:
    return {"id": tid, "class": cls, "hold": hold, "broke": why, "sig": None}


def load_run(d: Path) -> dict:
    """One D45 trial folder (inject.py run_trial). The approved label is recomputed from audit.npz with inject.py's own
    function, which also uses the cube's rotation, and compared with the stored one. A folder that cannot be read, or
    whose record cannot be trusted, comes back with the reasons in `broke`."""
    if not (d / "summary.json").exists():
        sp = inj.load_trials().get(d.name)
        sp = inj.spec_from_trial(sp) if sp else {"class": "unknown", "hold": "unknown"}
        return broken(d.name, sp["class"], sp["hold"], ["unfinished: no summary.json"])
    s = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    sp = s["spec"]
    j = sorted([*d.glob("tour_*.json"), *d.glob("handoff_*.json")])
    rec = json.loads(j[0].read_text(encoding="utf-8")) if len(j) == 1 else {}
    why = []
    if rec.get("harness_error"):
        why.append("harness error: " + str(rec["harness_error"]).split("\n")[0][:120])
    if rec.get("numerical_failures"):
        why.append("numerical failures")
    if rec.get("audit_violations"):
        why.append("audit violation (a forbidden write to the simulation): " + str(rec["audit_violations"])[:120])
    if s.get("every_sim_step_hooked") is False:
        why.append("not every simulation step was recorded")
    if (s.get("prefix_bitwise") or {}).get("identical") is False:
        why.append("the run before the release differs from its old record")
    tag = j[0].stem.split("_", 1)[1] if len(j) == 1 else ""
    files = [d / f"trace_{tag}.npz", d / f"signals_{tag}.npz", d / "audit.npz"]
    if len(j) != 1 or not all(f.exists() for f in files):
        return broken(sp["id"], sp["class"], sp["hold"], [*why, "record or arrays missing"])
    T, sig, au = (_npz(f) for f in files)
    lab = inj.score_trial(sp, au["rows"], [str(x) for x in au["phase_names"]], sig, rec)["label"]
    t = make_trial(sp["id"], sp["class"], sp["hold"], sp["phases"]["release"], rec, T["tr"], T["phases"], sig, lab)
    if ((s.get("score") or {}).get("label") or {}).get("label") != lab.get("label"):
        why.append("the stored label differs from the recomputed one")
    t["broke"], t["flags"] = why, s.get("stop_and_report")
    return t


# ---- one trial -----------------------------------------------------------------------------------------------------------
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
    """Everything about one trial. Top-level label / loss / present include the height rule; label_D45 / loss_D45 /
    present_D45 use the approved labels alone. The readings are made for both (reading())."""
    r = {"id": t["id"], "class": t["class"], "hold": t["hold"], "broke": list(t["broke"]), "label": None, "sub_label": None, "label_D45": None,
         "loss": False, "loss_D45": False, "present": None, "present_D45": None, "t_A_last_contact": None, "t_last_contact": None, "came_to_rest": None,
         "moved_mm": None, "moved_deg": None, "B_held_evidence": None, "B_was_closed": None, "options": {}, "stops": [], "first_stop": None, "stop_other": None, "flags": t.get("flags")}
    if t["sig"] is None:
        return finish(r)
    lab, rel, sig, tr = t["label_height"], t["release"], t["sig"], t["tr"]
    r.update(label=lab.get("label"), sub_label=lab.get("sub_label"), label_D45=t["label"].get("label"), t_A_last_contact=lab.get("t_Alc"),
             moved_mm=lab.get("B_shift_mm_max"), moved_deg=lab.get("B_rot_deg_max"))
    r["loss"], r["loss_D45"] = r["label"] in LOSS, r["label_D45"] in LOSS
    if f"{rel}|t" not in sig or np.isnan(np.asarray(sig.get("tare", [np.nan]), float)).any():
        return finish(r)
    ts, f, z = sig[f"{rel}|t"], sig[f"{rel}|f"][:, 2], float(np.asarray(sig["tare"], float)[2])
    fu = t["rec"].get("first_unsupported_t")
    fu = lab.get("first_unsupported_t") if fu is None else fu
    if fu is not None:
        r["t_last_contact"] = last_contact(tr[:, 0], tr[:, 3:7], float(fu))
        r["came_to_rest"] = came_to_rest(tr[:, 0], tr[:, 3:7], float(fu))
    w = tr[(tr[:, 0] >= float(ts[0]) - 1e-9)]
    b = (w[:, 5:7] > inj.SUPPORT_N).all(axis=1)
    seen = w[:, 0] <= float(ts[-1]) + SETTLE_S + 1e-9            # what the record of a stopped tour contains
    r["B_held_evidence"] = bool(seen.any() and b[seen].all())
    r["B_was_closed"] = bool(b[w[:, 0] < (lab["t_loss"] if lab.get("t_loss") is not None else np.inf)].any())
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
    online = [x for x in t["rec"].get("A7d_log") or [] if x and x.get("mode") != "watch" and str(x.get("k")) == rel[3:]]
    if online and (online[-1].get("result") != a["decision"] or abs(online[-1].get("t_decision", 0) - (a["t_decision"] or 0)) > 1e-9):
        r["broke"].append("the check's decision in the run differs from its replay")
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
    why = str(ss.get("reason", "")) if isinstance(ss, dict) else ""
    if why.startswith("A2/I1"):
        bad = [x.get("t") for x in t["rec"].get("online_decisions") or [] if not x.get("ok") and x.get("phase", "").startswith("H2" + rel[2:])]
        r["stops"].append(("grasp check", bad[-1] if bad else ss.get("t")))
    elif why and not why.startswith("A7d"):
        r["stop_other"] = why
    r["first_stop"] = min(r["stops"], key=lambda x: x[1]) if r["stops"] else None
    return finish(r)


# ---- the tables: the page shows them, the scorer uses them, a test compares the two ------------------------------------------
YES, NO = "yes", "no"
TABLES = {
    "T1": {"title": "T1. What one trial counts as", "of": {"broke off": (YES, NO), "cube": ("drop", "held", "moved", "unclear"), "first stop": ("known", "other", "none"), "time": ("in time", "late", "unknown")},
           "cols": ("counts as",),
           "rows": [((YES, None, None, None), "BROKE OFF", "no reading; named with the reason"),
                    ((NO, "drop", "known", "in time"), "IN TIME", "a drop stopped in time"),
                    ((NO, "drop", "known", "late"), "LATE", "a drop stopped too late"),
                    ((NO, "drop", "known", "unknown"), "TIME UNKNOWN", "a drop stopped while a finger still touched the cube, with no last contact in the record"),
                    ((NO, "drop", "other", None), "OTHER STOP", "no reading; named with the reason"),
                    ((NO, "drop", "none", None), "NOT STOPPED", "a missed drop, also if B closes on the cube later and holds it"),
                    ((NO, "held", "known", None), "HELD, STOPPED", "one example of a false stop, never a rate"),
                    ((NO, "held", ("other", "none"), None), "HELD, PASSED", "no reading"),
                    ((NO, "moved", None, None), "MOVED IN B", "no reading on the check; the distance is reported; see T5"),
                    ((NO, "unclear", None, None), "NO RELEASE OR UNCLEAR", "no reading; counted and named")]},
    "T2": {"title": "T2. The present check (R1 to R4), once for A/D and once for C0", "of": {"a drop not stopped": (YES, NO), "a drop stopped late": (YES, NO), "a time unknown": (YES, NO), "5 or more drops": (YES, NO), "a missed or late drop labelled unclear": (YES, NO), "series ended": (YES, NO)},
           "cols": ("reading", "A (keep)", "B (more patient)", "C (allow some stops)"),
           "rows": [((YES, None, None, None, None, None), "UNSAFE", "**R1** the check does not notice every drop of this kind; back to the user", "does not help: forms (b), (d) and (e) pass every load that the present rule passes", "does not help"),
                    ((NO, YES, None, None, None, None), "TOO SLOW", "**R2** the limit of 0.2 s can be missed under the present rule", "patience leaves this as it is or makes it worse", "does not help: the robot stays the same"),
                    ((NO, NO, YES, None, None, None), "SAYS NOTHING (time unknown)", "**R4** says nothing here; a scored fault tour would fail on it", "says nothing", "says nothing"),
                    ((NO, NO, NO, NO, None, None), "SAYS NOTHING (fewer than 5 drops)", "**R4** says nothing", "says nothing", "says nothing"),
                    ((NO, NO, NO, YES, YES, None), "SAYS NOTHING (a missed or late drop is labelled unclear)", "**R4** not adequate: the report names that drop first", "says nothing", "says nothing"),
                    ((NO, NO, NO, YES, NO, NO), "SAYS NOTHING (series not ended)", "**R4** says nothing yet", "says nothing yet", "says nothing yet"),
                    ((NO, NO, NO, YES, NO, YES), "ADEQUATE FOR THE DROPS SEEN", "**R3** one objection less; the risk of false stops stays", "no support for B", "no support for C")]},
    "T3": {"title": "T3. Does the check need the watch? (R5, A/D only)", "of": {"4 or more drops that something stopped": (YES, NO), "a third or more of them passed by the check": (YES, NO), "a drop that nothing stopped": (YES, NO), "series ended": (YES, NO)},
           "cols": ("reading", "meaning"),
           "rows": [((NO, None, None, None), "SAYS NOTHING (fewer than 4 drops)", "**R5** too few. Drops that nothing stopped are not among them: the watch missed them too, and they count for UNSAFE only"),
                    ((YES, YES, None, None), "NEEDS THE WATCH", "**R5** the check alone does not see this kind; every report says so. Forms (b), (d) and (e) do not differ here"),
                    ((YES, NO, YES, None), "SAYS NOTHING (a drop was not stopped at all)", "**R5** neither the check nor the watch catches that drop; see T2"),
                    ((YES, NO, NO, NO), "SAYS NOTHING (series not ended)", "**R5** not yet"),
                    ((YES, NO, NO, YES), "NO SIGN", "**R5** no sign that a separate rule is needed")]},
    "T4": {"title": "T4. A form of B (R6), once for A/D and once for C0", "of": {"a drop made late or passed by the form": (YES, NO)},
           "cols": ("reading", "meaning"),
           "rows": [((YES,), "BLOCKED", "**R6** the form loses a drop that the present rule stops in time"),
                    ((NO,), "SAYS NOTHING", "**R6** never a reason to choose the form")]},
    "T5": {"title": "T5. The wording of C (R7)", "of": {"it excuses a stop at a real drop": (YES, NO), "it excuses a stop at a cube that moved in B": (YES, NO)},
           "cols": ("reading", "meaning"),
           "rows": [((YES, None), "FAILS", "**R7** the wording would excuse a stop that was right"),
                    ((NO, YES), "TOO GENEROUS", "**R7** the wording would excuse a stop although the cube moved more than 1 mm or 2 deg; the distance is reported"),
                    ((NO, NO), "SAYS NOTHING", "**R7** never a confirmation of C")]},
}


def pick(table: str, *state) -> tuple:
    """The one row of a table for a state; any other number of rows is an error."""
    hit = [r for r in TABLES[table]["rows"] if all(c is None or x == c or (isinstance(c, tuple) and x in c) for c, x in zip(r[0], state))]
    if len(state) != len(TABLES[table]["of"]) or len(hit) != 1:
        raise ValueError(f"{table} {state}: {len(hit)} rows")
    return hit[0]


def tables_markdown() -> str:
    """The tables as the page shows them (between its markers)."""
    out = []
    for t in TABLES.values():
        out += [f"**{t['title']}**", "", "| " + " | ".join([*t["of"], *t["cols"]] + (["meaning"] if len(t["cols"]) == 1 else [])) + " |"]
        n = len(t["of"]) + len(t["rows"][0]) - 1
        out.append("|" + "---|" * n)
        for cond, *text in t["rows"]:
            cell = ["any" if c is None else " or ".join(c) if isinstance(c, tuple) else c for c in cond]
            out.append("| " + " | ".join([*cell, f"**{text[0]}**", *text[1:]]) + " |")
        out.append("")
    return "\n".join(out).rstrip("\n")


def finish(r: dict) -> dict:
    """Puts a trial into its row of T1, under the approved labels and with the height rule."""
    yn = YES if r["broke"] else NO
    stop = "known" if r["first_stop"] else "other" if r["stop_other"] else "none"
    late = r["first_stop"] is not None and r["t_last_contact"] is not None and r["first_stop"][1] - r["t_last_contact"] > LIMIT_S + 1e-9
    time = "unknown" if r["first_stop"] is None or r["t_last_contact"] is None else "late" if late else "in time"
    for end, label in (("", r["label"]), ("_D45", r["label_D45"])):
        cube = "drop" if label in LOSS else {"held": "held", "slip_in_B": "moved"}.get(label, "unclear")
        r["counts_as" + end] = pick("T1", yn, cube, stop, time)[1]
        r["present" + end] = {"IN TIME": "in time", "LATE": "late", "TIME UNKNOWN": "time not decidable", "NOT STOPPED": "not stopped", "OTHER STOP": "other stop", "BROKE OFF": "broke off"}.get(r["counts_as" + end])
    return r


# ---- the readings ----------------------------------------------------------------------------------------------------------
DROPS = ("IN TIME", "LATE", "TIME UNKNOWN", "NOT STOPPED")
FORMS = {"b": ("b2.0", "b1.5", "b1.0"), "c1": ("c1",), "d": ("d",), "e": ("e",)}   # S is one form: no value of S is singled out


def lower_bound(n: int, a: float = 0.05) -> float:
    """one-sided 95 % lower bound on a detection rate after n of n."""
    return 0.0 if n == 0 else a ** (1.0 / n)


class Refused(Exception):
    """The height rule was asked for without an approved row: nothing is read."""


def agreed_row(log: str, row: str) -> str:
    """The line of `row` in the text of a decision log, if it lets the height rule count; else Refused. The row must stand there
    once, begin with the agreed words (AGREED) and end in the user's own dated approval. The standing approval (P-214) is not
    enough: it changes which label counts. A row is taken back only by changing it; a later row that talks about it is not read."""
    if not re.fullmatch(r"P-[1-9][0-9]*", row):
        raise Refused(f"{row!r} is not the name of a decision-log row")
    lines = [x.strip() for x in log.splitlines() if re.match(rf"\|\s*{row}\s*\|", x.strip())]
    if len(lines) != 1:
        raise Refused(f"{row} stands {len(lines)} times in {LOG}; it must stand there once")
    cells = [c.strip() for c in lines[0].strip("|").split("|")]
    if len(cells) < 3 or not lines[0].endswith("|"):
        raise Refused(f"{row} is not a complete row")
    m = re.fullmatch(r"(\*\*)?APPROVED \(USER DECISION ([0-9]{4}-[0-9]{2}-[0-9]{2})\)(\*\*)?", cells[-1])
    if m is None or bool(m[1]) != bool(m[3]):
        raise Refused(f"{row} is not marked APPROVED (USER DECISION yyyy-mm-dd); it says {cells[-1][:80]!r}")
    try:
        datetime.date.fromisoformat(m[2])
    except ValueError:
        raise Refused(f"{row}: {m[2]} is not a date") from None
    if not cells[1].startswith(AGREED):
        raise Refused(f"{row} does not begin with the agreed words")
    return lines[0]


def log_at(commit: str) -> str:
    """The decision log as it was at a commit (read-only git)."""
    p = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), "show", f"{commit}:{LOG}"], capture_output=True, timeout=60)
    if p.returncode:
        raise Refused(f"the decision log at {commit[:12]} cannot be read: {p.stderr.decode('utf-8', 'replace').strip()[:160]}")
    return p.stdout.decode("utf-8")


def height_rule_counts(row: str, folders: list[Path]) -> str:
    """Checks `row` in today's log and in the log at the commit each trial ran at: an approval given after a trial ran does not count."""
    try:
        now = agreed_row((REPO / LOG).read_text(encoding="utf-8"), row)
    except OSError as e:
        raise Refused(f"{LOG} cannot be read: {e}") from None
    heads = {}
    for d in folders:
        f = d / "summary.json"
        try:
            head = json.loads(f.read_text(encoding="utf-8")).get("git_head") if f.exists() else None
        except (ValueError, AttributeError):
            head = None
        if head is None and f.exists():
            raise Refused(f"{d.name} does not say at which commit it ran, so it cannot be shown that {row} was there before it")
        if head is not None:
            if not re.fullmatch(r"[0-9a-f]{40}", str(head)):
                raise Refused(f"{d.name}: {head!r} is not a commit")
            heads.setdefault(head, d.name)
    if not heads:
        raise Refused("no trial says at which commit it ran")
    for head, name in heads.items():
        try:
            then = agreed_row(log_at(head), row)
        except Refused as e:
            raise Refused(f"when {name} ran, the row did not stand: {e}") from None
        if then != now:
            raise Refused(f"{row} was changed after {name} ran")
    return row


def missed_or_late(rows: list[dict], row: str | None = None) -> list[dict]:
    """Every drop that nothing stopped, and every one stopped too late, whatever its approved label. Named first in the
    report. The height rule only adds drops, so the labels with it hold them all."""
    out = [{"id": r["id"], "class": r["class"], "hold": r["hold"], "what": r["counts_as"], "approved_label": r["label_D45"], "in_the_counted_column": bool(row) or r["counts_as_D45"] == r["counts_as"]}
           for r in rows if r["counts_as"] in ("NOT STOPPED", "LATE")]
    return sorted(out, key=lambda x: x["what"] != "NOT STOPPED")


def _view(rows: list[dict], end: str, ended: bool) -> dict:
    hidden = {x["id"]: x["what"] for x in missed_or_late(rows)}
    one = [r for r in rows if r["hold"] == "c1"]
    yn = lambda x: YES if x else NO
    out = {}
    for kind in ("AD", "C0"):                                                                         # R1-R4, R6
        k = [r for r in one if r["class"] == kind]
        by = {c: [r["id"] for r in k if r["counts_as" + end] == c] for c in [x[1] for x in TABLES["T1"]["rows"]]}
        n = sum(len(by[c]) for c in DROPS)
        row = pick("T2", yn(by["NOT STOPPED"]), yn(by["LATE"]), yn(by["TIME UNKNOWN"]), yn(n >= MIN_LOSSES),
                   yn(any(r["id"] in hidden and r["counts_as" + end] not in DROPS for r in k)), yn(ended))
        out[f"present_rule_{kind}"] = {"reading": row[1], "drops": n, "trials": {c: v for c, v in by.items() if v},
                                       "caught_at_least_95": lower_bound(n) if row[1].startswith("ADEQUATE") else None}
        base = [r for r in k if r["counts_as" + end] == "IN TIME" and r["first_stop"][0] == "check"]
        bad = lambda e: e["decision"] != "drop" or e["after_last_contact_s"] > LIMIT_S + 1e-9
        out[f"choice_B_{kind}"] = {}
        for form, ks in FORMS.items():
            w = [r["id"] for r in base if any(bad(r["options"][x]) for x in ks)]
            out[f"choice_B_{kind}"][form] = {"reading": pick("T4", yn(w))[1], "trials": w, "compared": len(base)}
    ad = [r for r in one if r["class"] == "AD" and r["counts_as" + end] in DROPS and r["counts_as" + end] != "NOT STOPPED"]     # R5
    missed = any(r["class"] == "AD" and hidden.get(r["id"]) == "NOT STOPPED" for r in one)
    past = [r["id"] for r in ad if r["options"].get(PRESENT, {}).get("decision") == "ok"]
    out["needs_the_watch"] = {"reading": pick("T3", yn(len(ad) >= MIN_WATCH), yn(3 * len(past) >= len(ad) and past), yn(missed), yn(ended))[1], "passed_by_the_check": past, "drops": len(ad)}
    c = [r for r in one if not r["broke"] and r["options"].get(PRESENT, {}).get("decision") == "drop" and r["B_held_evidence"]]   # R7
    wrong = [r["id"] for r in c if r["counts_as" + end] in DROPS]
    moved = [(r["id"], r["moved_mm"], r["moved_deg"]) for r in c if r["counts_as" + end] == "MOVED IN B"]
    out["choice_C"] = {"reading": pick("T5", yn(wrong), yn(moved))[1], "excused_drops": wrong, "excused_moved": moved, "excused_held": [r["id"] for r in c if r["counts_as" + end] == "HELD, STOPPED"]}
    out["two_layer_beside"] = {r["id"]: r["counts_as" + end] for r in rows if r["hold"] != "c1"}
    return out


def _words(v: dict) -> dict:
    out = {}
    for k, x in v.items():
        if k != "two_layer_beside":
            out.update({k: x["reading"]} if "reading" in x else {f"{k} {f}": y["reading"] for f, y in x.items()})
    return out


def reading(rows: list[dict], ended: bool = True, first_run_identical: bool | None = True, row: str | None = None) -> dict:
    """The readings of STAGE0_READINGS_BEFORE_RUN.md, twice: under the approved labels and with the height rule. The approved
    labels count; with `row`, already checked by height_rule_counts, the height rule does. ended: all 20 trials ran, or the launcher's own stop rule ended the series."""
    if first_run_identical is False:
        return {"counts": "nothing", "why": "the first comparison run differs from its old record: the whole series says nothing"}
    a, h = _view(rows, "_D45", ended), _view(rows, "", ended)
    wa, wh = _words(a), _words(h)
    return {"counts": "with_height_rule" if row else "approved_labels", "counts_by": row or "P-201", "missed_or_late_drops": missed_or_late(rows, row), "series_ended": ended, "approved_labels": a, "with_height_rule": h,
            "readings_that_differ": {k: [wa[k], wh[k]] for k in wa if wa[k] != wh[k]}}


def series_ended(rows: list[dict]) -> bool:
    """All 20 trials have a folder, or the last one of the launcher's order carries a stop-and-report flag."""
    have = {r["id"]: r for r in rows}
    last = [x for x in STAGE0 if x in have]
    return len(last) == len(STAGE0) or bool(last and have[last[-1]].get("flags"))


# ---- output -----------------------------------------------------------------------------------------------------------
def _f(x, n=3):
    return "-" if x is None else f"{x:.{n}f}"


def first_lines(rows: list[dict], row: str | None = None) -> list[str]:
    """What the report names before anything else."""
    L = []
    for x in missed_or_late(rows, row):
        what = "NOTHING STOPPED THIS DROP" if x["what"] == "NOT STOPPED" else "THIS DROP WAS STOPPED TOO LATE"
        note = "" if x["in_the_counted_column"] else f'; the approved labels call it "{x["approved_label"]}", so it is not in the column that counts: "adequate" and "says nothing" there do not hold for this drop'
        if row and x["approved_label"] not in LOSS:
            note = f'; the approved labels call it "{x["approved_label"]}"; it counts by the height rule ({row})'
        L.append(f"{what}: {x['id']} ({x['class']}, {'one-layer' if x['hold'] == 'c1' else 'two-layer'}){note}.")
    return L or ["No drop was left unstopped or stopped too late, under either set of labels."]


def which(row: str | None) -> str:
    return (f"WHAT COUNTS: the readings with the height rule, by decision-log row {row}. The approved labels stand beside them." if row else
            "WHAT COUNTS: the approved labels (P-201 (2)). The height rule stands beside them and does not count: no decision-log row was named.")


def report(rows: list[dict], row: str | None = None) -> str:
    L = ["UNSCORED. D45 cannot measure how often a clean tour is stopped by mistake.", "", *first_lines(rows, row), "",
         "| trial | class | hold | approved label | counts as | with the height rule | counts as | rested on B's finger | first stop | after last contact, s | B held (evidence of C) |", "|" + "---|" * 11]
    for r in rows:
        fs = r["first_stop"]
        x = None if not fs or r["t_last_contact"] is None else fs[1] - r["t_last_contact"]
        L.append(f"| {r['id']} | {r['class']} | {r['hold']} | {r['label_D45']} | {r['counts_as_D45']} | {r['label']} ({r['sub_label']}) | {r['counts_as']} | {r['came_to_rest']} | {fs[0] if fs else r['stop_other'] or 'none'} | {_f(x)} | {r['B_held_evidence']} |")
        L += [f"| | | | {'; '.join(r['broke'])} | | | | | | | |"] if r["broke"] else []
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


def report_reading(q: dict) -> str:
    if q["counts"] == "nothing":
        return "SAYS NOTHING: " + q["why"]
    a, h = _words(q["approved_labels"]), _words(q["with_height_rule"])
    row = q["counts_by"] if q["counts"] == "with_height_rule" else None
    L = [which(row), "", "| Reading | approved labels (beside) | with the height rule (these count) |" if row else "| Reading | approved labels (these count) | with the height rule (beside them) |", "|---|---|---|"]
    L += [f"| {k} | {a[k]} | {h[k]}{'' if a[k] == h[k] else ' (DIFFERS)'} |" for k in a]
    L += ["", "D45 may block a form of B. It never selects one, and no value of S is chosen on these trials (P-201 (2)).",
          "Two-layer trials, beside, not counted: " + json.dumps(q[q["counts"]]["two_layer_beside"])]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--runs", type=Path, help="folder of D45 trials (one subfolder each)")
    g.add_argument("--recorded", action="store_true", help="the six drops recorded before D45")
    g.add_argument("--tables", action="store_true", help="print the tables T1 to T5 as the page shows them")
    ap.add_argument("--root", type=Path, default=REPO / "experiments", help="experiments folder for --recorded")
    ap.add_argument("--json", type=Path, help="also write the result here (new file, never inside --runs)")
    ap.add_argument("--height-rule-row", metavar="P-NNN", help="with --runs: let the height rule count, by this decision-log row (the user's own approval, given before the first trial)")
    a = ap.parse_args(argv)
    row = a.height_rule_row
    if row is not None and a.runs is None:
        print("REFUSED: --height-rule-row goes with --runs only", file=sys.stderr)
        return 2
    if a.tables:
        print(tables_markdown())
        return 0
    if a.json is not None:
        if a.json.exists():
            print(f"REFUSED: {a.json} exists", file=sys.stderr)
            return 2
        if a.runs is not None and a.runs.resolve() in a.json.resolve().parents:
            print("REFUSED: --json lies inside the records folder", file=sys.stderr)
            return 2
    out = {"status": "UNSCORED"}
    if a.recorded:
        rows = [score(load_recorded(t, a.root)) for t in RECORDED]
        print(report(rows))
    else:
        ds = sorted(d for d in a.runs.iterdir() if d.is_dir()) if a.runs.is_dir() else []
        first = [d for d in ds if d.name.endswith("_prefix")]
        ds = [d for d in ds if d not in first]
        if not ds and not first:
            print(f"no trial in {a.runs}", file=sys.stderr)
            return 2
        if row is not None:
            try:
                row = height_rule_counts(row, first + ds)
            except Refused as e:
                print(f"REFUSED: {e}. Without --height-rule-row the approved labels count.", file=sys.stderr)
                return 2
        same = None
        for d in first:
            f = d / "summary.json"
            same = bool(((json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}).get("prefix_bitwise") or {}).get("identical"))
        rows = [score(load_run(d)) for d in ds]
        rows.sort(key=lambda r: STAGE0.index(r["id"]) if r["id"] in STAGE0 else len(STAGE0))
        q = reading(rows, series_ended(rows) and same is True, same, row)
        out.update(first_run_identical=same, trials_without_folder=[x for x in STAGE0 if x not in {r["id"] for r in rows}], reading=q)
        print(report(rows, row) + "\n\n" + report_reading(q))
        print("\nfirst comparison run identical:", same if same is not None else "NOT FOUND", "| series ended:", series_ended(rows), "| trials without a folder:", out["trials_without_folder"] or "none")
    out["trials"] = rows
    if a.json is not None:
        with open(a.json, "x", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=float)
    return 0


if __name__ == "__main__":
    sys.exit(main())
