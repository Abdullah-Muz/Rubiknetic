"""D26 robot-signal monitor (HD §3).

Slice 3: the A2 aperture check and the I1 interlock ACT online (the A->B handoff: a failed A2 sends the receiver back to
its pre-grasp for one retry; I1 must hold before the giver may start H4). Every other rule is still LOG-ONLY: it is
evaluated on the logged samples (causal, so the same result as online) and records what would fire. The samples are
exported, so thresholds can be re-evaluated offline against the signal-versus-truth log (HD §3: "calibrated on pilot
seeds against the signal-versus-truth log before any pre-registration").

Signals (robot side only; never cube state):
  F/T       arm B's wrist force (rotated to the world frame by arm B's kinematics) and torque (sensor frame), sampled at
            FT_RATE with Gaussian noise (force FT_NOISE_N, ASSUMPTION from D23; torque two_arm.FT_NOISE), RNG [seed, 26]
  aperture  each gripper's pad opening from its driver angle and the gripper calibration (linear about 57 mm)
  track     arm B's Cartesian tracking error |p_d - p| (proprioception)

Rules and thresholds: THRESHOLDS below. "hd" is HD §3 as written; "dev1" is the development calibration from the clean
reserve-seed trials 29875-29880 (README slice 2/3); "dev2" is dev1 with A5-tau on 0.1 s means (P-171). The active set
is ACTIVE.
"""
from __future__ import annotations

import numpy as np

FT_RATE = 200.0
FT_NOISE_N = 0.1
CUBE_W_N = 0.88

THRESHOLDS = {
    "hd": {
        "band": {"apB": (56.5, 58.0), "apA": (56.5, 58.0)},
        "a1_dF": 2.0, "a1_track": 3.0, "a1_track_after_s": 0.0,
        "witness": 0.3,
        "a3_peak": 8.0, "a3_peak_in_close": True, "a3_end": 3.0,
        "a4": 0.3,
        "a5_rate": 20.0, "a5_win": 4, "a5_tau": 0.1,
        "a7_tol": 0.3, "a7e_sep_ap_mm": 57.0,
    },
    # dev1: aperture band = HD's shape (-0.5 / +1.0 mm about the nominal closure) about each gripper's LOADED closure
    # (B 55.18, A 55.51 mm on 29875-29880, +-0.01); A1's tracking limit after the 1 s approach motion (HD §2.2 H1 is
    # "approach, then settle"); A3's peak over the dwell (the close transient is reported, not judged); A5's rate on
    # 0.1 s means (the 20 ms means carry ~6 N/s of noise alone); limits otherwise HD.
    "dev1": {
        "band": {"apB": (54.68, 56.18), "apA": (55.01, 56.51)},
        "a1_dF": 2.0, "a1_track": 3.0, "a1_track_after_s": 1.0,
        "witness": 0.3,
        "a3_peak": 8.0, "a3_peak_in_close": False, "a3_end": 3.0,
        "a4": 0.3,
        "a5_rate": 20.0, "a5_win": 20, "a5_tau": 0.1,
        "a7_tol": 0.3, "a7e_sep_ap_mm": 57.0,
    },
    # dev2 (P-171): dev1 with A5's torque also judged on 0.1 s means (a5_tau_win samples, the same non-overlapping
    # windows as A5's rate) instead of single 5 ms samples. The 0.1 N.m limit is unchanged.
    "dev2": {
        "band": {"apB": (54.68, 56.18), "apA": (55.01, 56.51)},
        "a1_dF": 2.0, "a1_track": 3.0, "a1_track_after_s": 1.0,
        "witness": 0.3,
        "a3_peak": 8.0, "a3_peak_in_close": False, "a3_end": 3.0,
        "a4": 0.3,
        "a5_rate": 20.0, "a5_win": 20, "a5_tau": 0.1, "a5_tau_win": 20,
        "a7_tol": 0.3, "a7e_sep_ap_mm": 57.0,
    },
    # dev3 (APPROVED P-176, effective from D26 step 3, not retroactive; reserve-seed data only): dev2 plus
    # - A7e's separation point depends on arm A's pad orientation (A's own FK, sample key padA_z = |world-z component
    #   of A's pad axis|). Pad axis vertical (padA_z > 0.7: pads on the cube's top and bottom faces): A's lower pad
    #   supports the cube until B's grip has sagged, so B carries the weight only at A apertures 57.3-58.0 mm
    #   (tour_dev2/3, handoffs 3 and 9; 9 cases); separation point 58.5 mm. Pad axis horizontal: 57.0 mm unchanged.
    # - A6's aperture gate 60.0 mm (was 59.0): at handoff 6 of the tour (A enters n-x, the first A grasp after the
    #   carry) B starts its release carrying 1.8-2.3 N vertically (cube 0.88 N); the decaying transient exceeds 0.5 N
    #   up to B aperture 59.25 mm on reserve seeds (tour_dev3), after B's pads have left the cube.
    # - A1-track judged from 1.5 s into H1 (was 1.0 s, the end of the approach motion): B's tracking lag peaks ~0.2 s
    #   after the motion ends and decays (tour_dev3 handoffs 3 and 9, one-layer: 3.05 mm at 1.2 s, 2.2 mm at 1.5 s,
    #   1.2 mm at 2.0 s); a blocked approach leaves a persistent error, which the later window still sees.
    # - A5-rate 25 N/s (P-176; was 20): reserve-seed clean max 18.9 N/s on 61 B receives, but step-2 pilot tours
    #   (28120-28123) reach 24.2 N/s (6/85 above 20) and no fault trial was caught by A5-rate. To be confirmed on the
    #   first fresh seeds before any scored use.
    "dev3": {
        "band": {"apB": (54.68, 56.18), "apA": (55.01, 56.51)},
        "a1_dF": 2.0, "a1_track": 3.0, "a1_track_after_s": 1.5,
        "witness": 0.3,
        "a3_peak": 8.0, "a3_peak_in_close": False, "a3_end": 3.0,
        "a4": 0.3,
        "a5_rate": 25.0, "a5_win": 20, "a5_tau": 0.1, "a5_tau_win": 20,
        "a7_tol": 0.3, "a7e_sep_ap_mm": 57.0, "a7e_sep_ap_vert_mm": 58.5,
        "a6_ap_mm": 60.0,
    },
}
ACTIVE = "dev3"                                      # P-176: from D26 step 3 (switched late, P-177; turn_dev1-4 ran on dev2)
KEYS = ("t", "f", "tau", "apA", "apB", "track_mm", "padA_z")


class Monitor:
    def __init__(self, h, seed: int, calib: dict, ft_noise_tau: float):
        self.h, self.m, self.d = h, h.m, h.d
        self.rng = np.random.default_rng([seed, 26])
        self.every = max(1, int(round(1.0 / FT_RATE / self.m.opt.timestep)))
        self.cal = calib
        self.ft_noise_tau = ft_noise_tau
        m = self.m
        self.adr_f = int(m.sensor_adr[m.sensor("B_ft_force").id])
        self.adr_t = int(m.sensor_adr[m.sensor("B_ft_torque").id])
        self.k = 0
        self.samples: dict[str, list] = {}
        self.tare = None
        self.online: list[dict] = []          # online decisions (A2 / I1), with what they acted on

    def aperture_mm(self, qadr: int) -> float:
        c = self.cal
        th = float(self.d.qpos[qadr])
        return 1e3 * (c["calib_width_m"] + (th - c["theta_at_calib_width_rad"]) * c["d_opening_d_theta_m_per_rad"])

    def angle_for_aperture(self, w_m: float) -> float:
        c = self.cal
        return c["theta_at_calib_width_rad"] + (w_m - c["calib_width_m"]) / c["d_opening_d_theta_m_per_rad"]

    def sample(self) -> dict:
        d = self.d
        f = d.sensordata[self.adr_f:self.adr_f + 3] + self.rng.normal(0, FT_NOISE_N, 3)
        t = d.sensordata[self.adr_t:self.adr_t + 3] + self.rng.normal(0, self.ft_noise_tau, 3)
        arm = self.h.arm
        R = d.site_xmat[self.h.ft_site].reshape(3, 3)     # sensor orientation from arm B's own kinematics
        # "f" in the world frame (z vertical, xy horizontal); "tau" in the sensor frame (tau_z = about the tool axis)
        return {"t": float(d.time), "f": R @ f, "tau": np.array(t),
                "apA": self.aperture_mm(self.h.qgA), "apB": self.aperture_mm(self.h.qgB),
                "track_mm": float(np.linalg.norm(arm.p_d - d.xpos[arm.bodyB]) * 1e3),
                # |world-z component of arm A's pad axis| (A's gripper frame column 1), from A's own kinematics
                "padA_z": float(abs(d.xmat[arm.baseA].reshape(3, 3)[2, 1]))}

    def tick(self, phase: str) -> None:
        if self.k % self.every == 0:
            self.samples.setdefault(phase, []).append(self.sample())
        self.k += 1

    def take_tare(self, phase: str = "t0", n: int = 60) -> None:
        S = self.samples.get(phase, [])[-n:]
        self.tare = np.mean([s["f"] for s in S], axis=0) if S else None

    def rename(self, old: str, new: str) -> None:
        if old in self.samples:
            self.samples[new] = self.samples.pop(old)

    # ---- online checks (act) -----------------------------------------------------------------------------------
    def a2_now(self, close: str, recv: str) -> dict:
        th = THRESHOLDS[ACTIVE]
        S = self.samples.get(close, [])
        ap_end = float(np.mean([s[recv] for s in S[-8:]])) if S else float("nan")
        lo, hi = th["band"][recv]
        r = {"rule": "A2", "phase": close, "t": S[-1]["t"] if S else None, "aperture_end_mm": ap_end,
             "band": [lo, hi], "ok": bool(lo <= ap_end <= hi)}
        self.online.append(r)
        return r

    def i1_now(self, close: str, recv: str) -> dict:
        th = THRESHOLDS[ACTIVE]
        S = self.samples.get(close, [])
        f = np.array([s["f"] for s in S]) if S else np.zeros((1, 3))
        wit = float(np.linalg.norm(f - f[:8].mean(0), axis=1).max())
        a2 = self.a2_now(close, recv)
        self.online.pop()
        r = {"rule": "I1", "phase": close, "t": a2["t"], "aperture_end_mm": a2["aperture_end_mm"], "band": a2["band"],
             "witness_max_dF_N": wit, "ok": bool(a2["ok"] and wit > th["witness"])}
        self.online.append(r)
        return r

    # ---- export / offline evaluation ---------------------------------------------------------------------------
    def export(self) -> dict:
        out = {}
        for ph, S in self.samples.items():
            for k in KEYS:
                if k not in S[0]:
                    continue
                out[f"{ph}|{k}"] = np.array([s[k] for s in S])
        out["tare"] = self.tare if self.tare is not None else np.full(3, np.nan)
        return out

    def evaluate(self, name: str = ACTIVE) -> dict:
        return evaluate(self.samples, self.tare, THRESHOLDS[name])


def samples_from_export(z) -> tuple[dict, np.ndarray]:
    """Rebuilds the per-phase sample lists from an exported npz (for offline re-evaluation)."""
    S: dict[str, list] = {}
    for key in z.files:
        if "|" not in key:
            continue
        ph, k = key.split("|")
        S.setdefault(ph, {})[k] = z[key]
    out = {ph: [{k: v[i] for k, v in d.items()} for i in range(len(d["t"]))] for ph, d in S.items()}
    tare = z["tare"]
    return out, (None if np.isnan(tare).any() else tare)


def evaluate(S: dict, tare, th: dict, padA_z: float | None = None) -> dict:
    """All rules on logged samples (causal). Returns stats per rule and the list of rules that would fire.
    padA_z: A's pad-axis z component for exports recorded before the padA_z sample key existed (nominal grasp)."""
    fires: list[dict] = []

    def fire(rule, phase, t, value, limit):
        fires.append({"rule": rule, "phase": phase, "t": None if t is None else float(t), "value": float(value),
                      "limit": limit})

    if tare is None:
        return {"error": "no tare", "fires": fires}
    st: dict = {}

    def arr(ph, key):
        return np.array([s[key] for s in S.get(ph, [])])

    # A1 (H1): unexpected contact anywhere in H1; tracking error after the approach motion
    if "H1" in S:
        t = arr("H1", "t")
        dF = np.linalg.norm(arr("H1", "f") - tare, axis=1)
        tr = arr("H1", "track_mm")
        late = t >= t[0] + th["a1_track_after_s"]
        st["A1"] = {"max_dF_N": float(dF.max()), "max_track_mm_all": float(tr.max()),
                    "max_track_mm_judged": float(tr[late].max()) if late.any() else None}
        i = np.flatnonzero(dF > th["a1_dF"])
        if i.size:
            fire("A1", "H1", t[i[0]], dF[i[0]], th["a1_dF"])
        i = np.flatnonzero(late & (tr > th["a1_track"]))
        if i.size:
            fire("A1-track", "H1", t[i[0]], tr[i[0]], th["a1_track"])
    # A2 / I1 / A3 for both directions
    for close, dwell, rel, recv in (("H2", "H3", "H4", "apB"), ("R2", "R3", "R4", "apA")):
        if close not in S:
            continue
        lo, hi = th["band"][recv]
        ap_end = float(arr(close, recv)[-8:].mean())
        ok_band = lo <= ap_end <= hi
        f = arr(close, "f")
        dF = np.linalg.norm(f - f[:8].mean(0), axis=1)
        witness = bool(dF.max() > th["witness"])
        st[f"A2_{close}"] = {"aperture_end_mm": ap_end, "band": [lo, hi], "in_band": ok_band}
        st[f"I1_{rel}"] = {"holds": bool(ok_band and witness), "witness_max_dF_N": float(dF.max())}
        if not ok_band:
            fire("A2", close, S[close][-1]["t"], ap_end, [lo, hi])
        if not (ok_band and witness):
            fire("I1", rel, S[close][-1]["t"], float(dF.max()), "band and witness")
        if dwell not in S:
            continue
        nc = np.linalg.norm(f[:, :2] - tare[:2], axis=1)
        nd = np.linalg.norm(arr(dwell, "f")[:, :2] - tare[:2], axis=1)
        end = float(np.linalg.norm(arr(dwell, "f")[-8:, :2].mean(0) - tare[:2]))
        judged = np.concatenate([nc, nd]) if th["a3_peak_in_close"] else nd
        st[f"A3_{close}{dwell}"] = {"max_internal_close_N": float(nc.max()), "max_internal_dwell_N": float(nd.max()),
                                    "end_internal_N": end}
        if judged.max() > th["a3_peak"]:
            fire("A3-peak", close + dwell, None, judged.max(), th["a3_peak"])
        if end > th["a3_end"]:
            fire("A3-end", dwell, S[dwell][-1]["t"], end, th["a3_end"])
    # A4 / A5 (H4, B receiver)
    if "H4" in S:
        ap = arr("H4", "apB")
        st["A4"] = {"max_apB_change_mm": float(np.abs(ap - ap[0]).max())}
        if np.abs(ap - ap[0]).max() > th["a4"]:
            fire("A4", "H4", None, np.abs(ap - ap[0]).max(), th["a4"])
        f = arr("H4", "f")
        k = th["a5_win"]
        fm = np.array([f[i:i + k].mean(0) for i in range(0, len(f) - k + 1, k)])
        rate = np.linalg.norm(np.diff(fm, axis=0), axis=1) * FT_RATE / k if len(fm) > 1 else np.zeros(1)
        kt = th.get("a5_tau_win", 1)                     # 1 = single samples (hd, dev1)
        tz_raw = arr("H4", "tau")[:, 2]
        tz = np.abs(np.array([tz_raw[i:i + kt].mean() for i in range(0, len(tz_raw) - kt + 1, kt)]))
        st["A5"] = {"max_dFdt_Nps": float(rate.max()), "max_tau_z_Nm": float(tz.max()), "window_samples": k,
                    "tau_window_samples": kt, "max_tau_z_raw_Nm": float(np.abs(tz_raw).max())}
        if rate.max() > th["a5_rate"]:
            fire("A5-rate", "H4", None, rate.max(), th["a5_rate"])
        if tz.max() > th["a5_tau"]:
            fire("A5-tau", "H4", None, tz.max(), th["a5_tau"])
    # A7e (H4, B receiver; added in slice 3): A7's drop check applied at the giver's pad separation instead of at
    # the end of H5. When arm A's aperture passes the calibrated unloaded closure (57.0 mm: its pads have left the
    # cube; under grip the pads are compressed to ~55.5-55.7 mm), B's F/T must already carry the weight: fire if the
    # load step is below CUBE_W_N - a7_tol (one-sided: a drop is missing load; extra load is internal force).
    # Robot signals only. (HD's A7 at the end of H5 comes seconds after a loss; HD §6.4 asks for a flag within 0.2 s.)
    # A first version (separation = +0.5 mm from the release start) fired on every clean trial: pad decompression.
    if "H4" in S:
        apA, t, fz = arr("H4", "apA"), arr("H4", "t"), arr("H4", "f")[:, 2] - tare[2]
        pz = float(arr("H4", "padA_z")[0]) if "padA_z" in S["H4"][0] else padA_z
        sep = th["a7e_sep_ap_mm"]
        if "a7e_sep_ap_vert_mm" in th and pz is not None and pz > 0.7:
            sep = th["a7e_sep_ap_vert_mm"]
        i = np.flatnonzero(apA > sep)
        if i.size:
            j = i[0]
            load = float(fz[max(0, j - 3):j + 1].mean())
            st["A7e"] = {"t_sep": float(t[j]), "load_at_sep_N": load, "sep_ap_mm": sep, "padA_z": pz}
            if load < CUBE_W_N - th["a7_tol"]:
                fire("A7e", "H4", t[j], load, f"{CUBE_W_N}+-{th['a7_tol']}")
        else:
            st["A7e"] = {"t_sep": None}
    # A6 (R4, B giver)
    if "R4" in S:
        ap, fz = arr("R4", "apB"), arr("R4", "f")[:, 2] - tare[2]
        bad = (ap > th.get("a6_ap_mm", 59.0)) & (np.abs(fz) > 0.5)
        st["A6"] = {"steps": int(bad.sum())}
        if bad.any():
            fire("A6", "R4", None, int(bad.sum()), f"ap>{th.get('a6_ap_mm', 59.0)} & |dFz|>0.5")
    # A7 (H5 end: B holds alone; R5 end: B free)
    for ph, target in (("H5", CUBE_W_N), ("R5", 0.0)):
        if ph in S:
            fz = float(arr(ph, "f")[-40:, 2].mean() - tare[2])
            st[f"A7_{ph}"] = {"load_step_N": fz, "target_N": target}
            if abs(abs(fz) - target) > th["a7_tol"]:
                fire("A7", ph, S[ph][-1]["t"], fz, f"{target}+-{th['a7_tol']}")
    return {"stats": st, "fires": fires}
