"""D43 (OFFLINE, PROPOSAL evaluation only; nothing here acts on any run). Candidate replacements for A7d evaluated on the
recorded releases of D40 variants.py (cache built by build_cache.py: 193 clean, 6 drops).
Online inputs a candidate may use (robot signals): B wrist F/T (fz, world, tared, noisy 200 Hz), A and B gripper encoders
(apA, apB, qgA), A's own release command (ctrl schedule, the controller wrote it), padA_z / plan grasp class.
Audit truth (tip forces, support) is used only for scoring (latency, contact end) and never by a candidate.
Fz threshold 0.11 N (P-182) is NOT re-tuned. Free parameters (effort level, rate, slope) are set by a robot-signal rule
on calibration sources and evaluated leave-one-source-out (D10 / earlier tours / D26 singles)."""
import json, sys, numpy as np
from common import *

rows = load()
WIN = 0.15
BAND_B = (54.68, 56.18)            # signals.py dev3 A2 band for B's aperture
REV = 0.11                         # "reversed" class: mean < -REV
MAXRE = 0.6                        # re-check horizon after the first window start (s)
NOISE_Q = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0   # encoder noise (mrad, Gaussian) for robustness runs
rng = np.random.default_rng(43)
grp = lambda r: "D10" if r["src"] == "D10" else ("D26single" if r["kind"] == "clean_single" else ("tours" if r["kind"] == "clean_tour" else "drop"))
for r in rows:
    r["g"] = grp(r)
    if NOISE_Q > 0:
        r["qgA"] = r["qgA"] + rng.normal(0, NOISE_Q * 1e-3, len(r["qgA"]))
        r["apA"] = r["apA"] + rng.normal(0, NOISE_Q * 1e-3 * 102.7, len(r["apA"]))
    u = effort_mrad(r) if NOISE_Q == 0 else 1e3 * (ctrl_cmd(r) - r["qgA"]) - 1e3 * KV_OVER_KP * 0.02  # no qdot term under noise
    k = 5                                                                                              # 25 ms causal mean
    r["u"] = np.convolve(np.nan_to_num(u, nan=9.9), np.ones(k) / k, mode="full")[:len(u)]
    v = np.gradient(r["apA"], r["t"])
    r["rate"] = np.convolve(v, np.ones(k) / k, mode="full")[:len(v)]
    r["t_Aend"] = a_contact_end(r)

def win(r, t0):
    t = r["t"]; w = (t >= t0 - 1e-9) & (t < t0 + WIN - 1e-9)
    if w.sum() < int(WIN * 200) - 1: return None
    m = float(np.mean(r["fz"][w])); s = float(np.polyfit(t[w] - t0, r["fz"][w], 1)[0])
    apb = float(np.mean(r["apB"][w]))
    return {"m": m, "slope": s, "apB": apb, "t_dec": t0 + WIN}

# ---- window start rules --------------------------------------------------------------------------------------------
def start_aperture(r, vert_thr=58.5, flat_thr=57.0, ez_thr=None):
    vert = r["padA_z"] is not None and r["padA_z"] > 0.7
    thr = vert_thr if vert else (ez_thr if (ez_thr is not None and r["A_from_above"]) else flat_thr)
    return sep_time(r, thr)

def start_effort(r, uthr, n=3):
    """A free: A's servo effort (25 ms mean) below uthr for n consecutive samples, from 0.2 s into the release."""
    ok = (r["u"] < uthr) & (r["t"] > r["t_h4"] + 0.2)
    c = np.convolve(ok.astype(int), np.ones(n, int), mode="full")[:len(ok)]
    i = np.flatnonzero(c >= n)
    return float(r["t"][i[0]]) if len(i) else None

def start_plateau(r, n=3, ulim=-1.0, slim=-3.0):
    """A free (spring-offset independent): A's effort has stopped falling (25 ms slope > slim mrad/s; in contact it falls
    at about -12 mrad/s with the command ramp) and is below ulim mrad, n consecutive samples."""
    du = np.gradient(r["u"], r["t"]); du = np.convolve(du, np.ones(5) / 5, mode="full")[:len(du)]
    ok = (du > slim) & (r["u"] < ulim) & (r["t"] > r["t_h4"] + 0.25)
    c = np.convolve(ok.astype(int), np.ones(n, int), mode="full")[:len(ok)]
    i = np.flatnonzero(c >= n)
    return float(r["t"][i[0]]) if len(i) else None

def start_rate(r, vthr, n=3):
    ok = (r["rate"] > vthr) & (r["t"] > r["t_h4"] + 0.2) & (r["apA"] > 56.0)
    c = np.convolve(ok.astype(int), np.ones(n, int), mode="full")[:len(ok)]
    i = np.flatnonzero(c >= n)
    return float(r["t"][i[0]]) if len(i) else None

# ---- decision rules --------------------------------------------------------------------------------------------------
first = []
def decide(r, ts, mode="single", slope_max=None, thr=THR):
    """Returns (result, t_decision, decisive window mean, n_windows). mode flags: 'three' reversed -> re-check;
    'slope' rising -> re-check; 'band' B aperture in its grasp band -> defer (re-check)."""
    if ts is None: return ("none", None, None, 0)
    j, t0 = 0, ts
    while True:
        w = win(r, t0)
        if w is None: return ("none", None, None, j)
        if j == 0: first.append(w)
        j += 1
        if w["m"] >= thr: return ("ok", w["t_dec"], w["m"], j)
        recheck = False
        if "three" in mode and w["m"] < -REV: recheck = True
        if "slope" in mode and slope_max is not None and w["slope"] > slope_max: recheck = True
        if "band" in mode and BAND_B[0] <= w["apB"] <= BAND_B[1]: recheck = True
        if not recheck: return ("drop", w["t_dec"], w["m"], j)
        t0 = t0 + WIN
        if t0 > ts + MAXRE - 1e-9: return ("drop", w["t_dec"], w["m"], j)   # conservative: still unresolved -> drop

# ---- robot-signal calibration rules (no Fz used) ---------------------------------------------------------------------
def late_mask(r):
    """Robot-only 'certainly free' region: 0.5-0.9 s after the aperture point, inside the slow release span."""
    ts = sep_time(r)
    return (r["t"] > ts + 0.5) & (r["t"] < min(ts + 0.9, r["t_h4"] + 3.05)) & (r["u"] < 9)
def cal_uthr(cal):  # above every free level seen late in the release on calibration data, + 0.15 mrad (about 0.3 N)
    return max(float(np.median(r["u"][late_mask(r)])) for r in cal if late_mask(r).sum() > 5) + 0.15
def cal_vthr(cal):  # 85 % of the median free opening rate
    return 0.85 * float(np.median([np.median(r["rate"][late_mask(r)]) for r in cal if late_mask(r).sum() > 5]))
def cal_slope(cal): # 5 x the slope sd of 0.15 s windows on settled load (late, robot-only)
    s = []
    for r in cal:
        ts = sep_time(r); w = win(r, ts + 0.75)
        if w: s.append(w["slope"])
    return 5 * float(np.std(s))

CANDS = {
    "V0 current (aperture 57.0/58.5)":            lambda r, P: decide(r, start_aperture(r)),
    "C1 three-way, reversed->re-check":           lambda r, P: decide(r, start_aperture(r), "three"),
    "C2a suspect + B aperture in band->defer":    lambda r, P: decide(r, start_aperture(r), "band"),
    "C2b suspect + rising slope->re-check":       lambda r, P: decide(r, start_aperture(r), "slope", P["slope"]),
    "C2c three-way + slope":                      lambda r, P: decide(r, start_aperture(r), "three+slope", P["slope"]),
    "C3 E_z class sep 58.5 mm":                   lambda r, P: decide(r, start_aperture(r, ez_thr=58.5)),
    "C4u A effort (servo error) free -> window":  lambda r, P: decide(r, start_effort(r, P["uthr"])),
    "C4r A opening rate free -> window":          lambda r, P: decide(r, start_rate(r, P["vthr"])),
    "C4p A effort plateau -> window":             lambda r, P: decide(r, start_plateau(r)),
    "C5c C4p + three-way + slope":                lambda r, P: decide(r, start_plateau(r), "three+slope", P["slope"]),
    "C6 hybrid: pads vertical 58.5 mm, else C4p": lambda r, P: decide(r, sep_time(r) if (r["padA_z"] or 0) > 0.7 else start_plateau(r)),
    "C6s C6 + three-way + slope":                 lambda r, P: decide(r, sep_time(r) if (r["padA_z"] or 0) > 0.7 else start_plateau(r), "three+slope", P["slope"]),
    "C5a C4u + three-way + slope":                lambda r, P: decide(r, start_effort(r, P["uthr"]), "three+slope", P["slope"]),
    "C5b C4u + B band defer":                     lambda r, P: decide(r, start_effort(r, P["uthr"]), "band"),
    "X1 C4u, threshold 0.40 N (exploratory)":     lambda r, P: decide(r, start_effort(r, P["uthr"]), thr=0.40),
}

clean = [r for r in rows if r["kind"] != "drop"]; drops = [r for r in rows if r["kind"] == "drop"]
groups = ["D10", "tours", "D26single"]
def params(cal): return {"uthr": cal_uthr(cal), "vthr": cal_vthr(cal), "slope": cal_slope(cal)}
P_all = params(clean)
P_loso = {g: params([r for r in clean if r["g"] != g]) for g in groups}
def ez_key(r): return (r["rec"].split(".")[0][-5:] if r["rec"].startswith("s") else r["rec"], r["ph"], round(float(r["fz"][:20].mean()), 2))

res = {"params_all_clean": P_all, "params_loso": P_loso, "noise_q_mrad": NOISE_Q, "candidates": {}}
for name, fn in CANDS.items():
    out = {"clean": [], "drops": []}
    for r in clean:
        P = P_loso[r["g"]]                       # held-out: parameters from the other two sources
        first.clear(); res_, td, m, nw = fn(r, P); fw = first[0] if first else {}
        out["clean"].append({"g": r["g"], "rec": r["rec"], "ph": r["ph"], "Ez": bool(r["A_from_above"]), "res": res_, "m": m,
                             "dec_minus_sep": None if td is None else td - r["t_sep"], "nwin": nw, "first": fw,
                             "dec_minus_Aend": None if (td is None or r["t_Aend"] is None) else td - r["t_Aend"]})
    for r in drops:
        first.clear(); res_, td, m, nw = fn(r, P_all); fw = first[0] if first else {}   # drops never calibrate
        fu = r["first_unsupported_t"]
        out["drops"].append({"rec": r["rec"], "ph": r["ph"], "res": res_, "m": m, "nwin": nw, "first": fw,
                             "lat_vs_first_unsupported": None if (td is None or fu is None) else td - fu,
                             "lat_vs_Aend": None if (td is None or r["t_Aend"] is None) else td - r["t_Aend"]})
    C = out["clean"]; Dd = out["drops"]
    ms = [c["m"] for c in C if c["m"] is not None]
    ok_ms = [c["m"] for c in C if c["res"] == "ok"]
    ez = [c for c in C if c["Ez"]]
    s = {"clean_n": len(C), "clean_fp": sum(c["res"] == "drop" for c in C), "clean_undecided": sum(c["res"] == "none" for c in C),
         "fp_list": [f"{c['g']}:{c['rec'][:12]}:{c['ph']}" for c in C if c["res"] == "drop"],
         "clean_min_decisive_mean": min(ok_ms) if ok_ms else None,
         "Ez_n": len(ez), "Ez_distinct": len({(c['rec'], c['ph'], None if c['m'] is None else round(c['m'], 3)) for c in ez}),
         "Ez_min_decisive_mean": min([c["m"] for c in ez if c["res"] == "ok"], default=None),
         "clean_dec_minus_sep_median": float(np.median([c["dec_minus_sep"] for c in C if c["dec_minus_sep"] is not None])),
         "clean_dec_minus_sep_max": float(np.max([c["dec_minus_sep"] for c in C if c["dec_minus_sep"] is not None])),
         "drops_detected": sum(d["res"] == "drop" for d in Dd), "drops_n": len(Dd),
         "drop_max_mean": max([d["m"] for d in Dd if d["m"] is not None], default=None),
         "lat_fu": [None if d["lat_vs_first_unsupported"] is None else round(d["lat_vs_first_unsupported"], 3) for d in Dd],
         "lat_Aend": [None if d["lat_vs_Aend"] is None else round(d["lat_vs_Aend"], 3) for d in Dd],
         "drop_res": [d["res"] for d in Dd], "drop_m": [None if d["m"] is None else round(d["m"], 3) for d in Dd]}
    res["candidates"][name] = {"summary": s, "rows": out}
    print(f"{name:44s} FP {s['clean_fp']}/{s['clean_n']} undec {s['clean_undecided']} cleanmin {s['clean_min_decisive_mean'] if s['clean_min_decisive_mean'] is None else round(s['clean_min_decisive_mean'],3)} "
          f"Ez min {None if s['Ez_min_decisive_mean'] is None else round(s['Ez_min_decisive_mean'],3)} (n {s['Ez_n']}) | drops {s['drops_detected']}/6 m {s['drop_m']} lat_fu {s['lat_fu']} lat_Aend {s['lat_Aend']} | dec-sep med {s['clean_dec_minus_sep_median']:+.3f} max {s['clean_dec_minus_sep_max']:+.3f} {s['fp_list']}")
print("drops order:", [f"{r['rec'][:22]}:{r['ph']}" for r in drops])
print("params all-clean", P_all); print("params LOSO", P_loso)
fn = "results.json" if NOISE_Q == 0 else f"results_noise{NOISE_Q}.json"
json.dump(res, open(D + fn, "w"), indent=1, default=float)
# first-window detail of every suspect (first window mean < THR) under the aperture start, and of every drop
print("\nfirst-window detail (aperture start): suspects among clean, and drops")
for c in res["candidates"]["C2c three-way + slope"]["rows"]["clean"]:
    f = c["first"]
    if f and f["m"] < 0.4: print(f"  clean {c['g']:9s} {c['rec'][:22]:22s} {c['ph']:6s} Ez {c['Ez']!s:5s} m {f['m']:+.3f} slope {f['slope']:+.2f} N/s apB {f['apB']:.2f} -> {c['res']} after {c['nwin']} win")
for c in res["candidates"]["C2c three-way + slope"]["rows"]["drops"]:
    f = c["first"]; print(f"  drop  {c['rec'][:22]:22s} {c['ph']:6s} m {f['m']:+.3f} slope {f['slope']:+.2f} N/s apB {f['apB']:.2f} -> {c['res']}")
