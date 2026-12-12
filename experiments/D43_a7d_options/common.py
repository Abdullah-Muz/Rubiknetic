"""D43 shared loader and robot-signal features (OFFLINE). Candidates may use only: t, fz, fxy, tau, apA, apB, qgA, padA_z,
t_h4 (the controller's own phase start) and the release command it issued (reconstructed from handoff.release():
RELEASE_PRE 0.02 rad over 0.1 s, then -RELEASE_RATE 0.02 rad/s for 3 s). truth_* fields are audit-only (scoring)."""
import json, numpy as np
D = "/mnt/c/dev/Rubiknetic/experiments/D43_a7d_options/"
THR = 0.11
KV_OVER_KP = 0.05 / 2.0        # P2 build_model: kp = f/GRIP_SAT_ERR_RAD (0.05), kv = f/DRIVE_VEL_LIMIT (2.0) -> 0.025 s
PRE, RATE, SPAN = 0.02, 0.02, 0.06

def load():
    rows = json.load(open(D + "cache_rows.json"))
    Z = np.load(D + "cache.npz")
    for r in rows:
        n = r["i"]
        for k in ("t", "fz", "fxy", "tau", "apA", "apB", "qgA", "truth_tips", "truth_sup", "truth_ftz"):
            r[k] = Z[f"{n}|{k}"]
    return rows

def ctrl_cmd(r):
    """A's gripper command during the release, from the controller's own schedule (q at the H4 start + PRE ramp)."""
    tau = r["t"] - r["t_h4"]
    q0 = float(r["qgA"][0])
    c = np.where(tau < 0.1, q0 + PRE * np.clip(tau / 0.1, 0, 1), q0 + PRE - RATE * (tau - 0.1))
    c = np.where(tau > 0.1 + SPAN / RATE, np.nan, c)   # after the span the fast open runs (not needed here)
    return c

def effort_mrad(r):
    """A's servo effort in mrad of position error, net of the damping term: u = ctrl - q - (kv/kp) qdot.
    Positive = squeezing (larger angle = narrower). Actuator force = kp*u (clipped at forcerange)."""
    q = r["qgA"].astype(float)
    qd = np.gradient(q, r["t"])
    return 1e3 * (ctrl_cmd(r) - q - KV_OVER_KP * qd)

def wmean(t, x, t0, T=0.15):
    w = (t >= t0 - 1e-9) & (t < t0 + T - 1e-9)
    if w.sum() < int(T * 200) - 1: return None, None
    return float(np.mean(x[w])), float(t0 + T)

def wslope(t, x, t0, T=0.15):
    w = (t >= t0 - 1e-9) & (t < t0 + T - 1e-9)
    if w.sum() < 5: return None
    return float(np.polyfit(t[w] - t0, x[w], 1)[0])

def sep_time(r, thr=None):
    vert = r["padA_z"] is not None and r["padA_z"] > 0.7
    thr = thr if thr is not None else (58.5 if vert else 57.0)
    i = np.flatnonzero(r["apA"] > thr)
    return float(r["t"][i[0]]) if len(i) else None

def a_contact_end(r, lvl=0.5):
    """AUDIT truth: last time both of A's tips carry > lvl N (support definition)."""
    a = r["truth_tips"][:, :2]
    ok = (a[:, 0] > lvl) | (a[:, 1] > lvl)
    i = np.flatnonzero(ok)
    return float(r["t"][i[-1]]) if len(i) else None
