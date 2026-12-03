"""D26 robot-signal monitor (HD §3), LOG-ONLY in this version: it evaluates the abort rules on robot signals and records
what would fire, without acting, so the thresholds can be calibrated against the audit channel (HD §3: "calibrated on
pilot seeds against the signal-versus-truth log before any pre-registration").

Signals (robot side only; never cube state):
  F/T   arm B's wrist force (rotated to the world frame by arm B's kinematics) and torque (sensor frame), sampled at FT_RATE with Gaussian noise
        (force FT_NOISE_N, ASSUMPTION from D23; torque two_arm.FT_NOISE), seeded RNG [seed, 26]
  aperture  each gripper's pad opening from its driver angle and the gripper calibration (linear about 57 mm)
  track     arm B's Cartesian tracking error |p_d - p| (proprioception)
  time      phase durations
Rules (HD §3; thresholds as HD, to be calibrated):
  A1  H1: |F - tare| > 2 N (B receiver) or tracking error > 3 mm
  A2  end of H2 / R2: receiver aperture outside [56.5, 58.0] mm
  I1  before H4 / R4: receiver aperture in band AND a contact witness seen in H2 (|F - tare| change > 0.3 N)
  A3  H2-H3 / R2-R3: horizontal |F_xy - tare_xy| > 8 N at any sample, or > 3 N at the end of the dwell
  A4  H4: receiver (B) aperture changes by > 0.3 mm during the giver's release
  A5  H4: |dF/dt| > 20 N/s (on 4-sample means) or |tau_z| > 0.1 N m
  A6  R4: B's aperture > 59 mm while |F_z - tare_z| > 0.5 N
  A7  end of H5 / end of R5: F_z - tare_z outside 0.88 +- 0.3 N (B holds alone) / outside 0 +- 0.3 N (B free)
"""
from __future__ import annotations

import numpy as np

FT_RATE = 200.0
FT_NOISE_N = 0.1
APERTURE_BAND_MM = (56.5, 58.0)
CUBE_W_N, LOAD_TOL_N = 0.88, 0.3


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
        self.fires: list[dict] = []
        self.stats: dict[str, dict] = {}

    def aperture_mm(self, qadr: int) -> float:
        c = self.cal
        th = float(self.d.qpos[qadr])
        return 1e3 * (c["calib_width_m"] + (th - c["theta_at_calib_width_rad"]) * c["d_opening_d_theta_m_per_rad"])

    def sample(self) -> dict:
        d = self.d
        f = d.sensordata[self.adr_f:self.adr_f + 3] + self.rng.normal(0, FT_NOISE_N, 3)
        t = d.sensordata[self.adr_t:self.adr_t + 3] + self.rng.normal(0, self.ft_noise_tau, 3)
        arm = self.h.arm
        R = d.site_xmat[self.h.ft_site].reshape(3, 3)     # sensor orientation from arm B's own kinematics
        # "f" in the world frame (z vertical, xy horizontal); "tau" in the sensor frame (tau_z = about the tool axis)
        return {"t": float(d.time), "f": R @ f, "tau": np.array(t),
                "apA": self.aperture_mm(self.h.qgA), "apB": self.aperture_mm(self.h.qgB),
                "track_mm": float(np.linalg.norm(arm.p_d - d.xpos[arm.bodyB]) * 1e3)}

    def tick(self, phase: str) -> None:
        if self.k % self.every == 0:
            self.samples.setdefault(phase, []).append(self.sample())
        self.k += 1

    def take_tare(self, phase: str = "t0", n: int = 60) -> None:
        S = self.samples.get(phase, [])[-n:]
        self.tare = np.mean([s["f"] for s in S], axis=0) if S else None

    # ---- rule evaluation (after the run, on the logged samples; same result as online, since it is causal) -----
    def _fire(self, rule, phase, t, value, limit):
        self.fires.append({"rule": rule, "phase": phase, "t": t, "value": float(value), "limit": limit})

    def evaluate(self) -> dict:
        S, tare = self.samples, self.tare
        if tare is None:
            return {"error": "no tare"}
        st = {}

        def arr(ph, key):
            return np.array([s[key] for s in S.get(ph, [])])

        # A1 (H1)
        if "H1" in S:
            dF = np.linalg.norm(arr("H1", "f") - tare, axis=1)
            tr = arr("H1", "track_mm")
            st["A1"] = {"max_dF_N": float(dF.max()), "max_track_mm": float(tr.max())}
            for s, x, y in zip(S["H1"], dF, tr):
                if x > 2.0:
                    self._fire("A1", "H1", s["t"], x, 2.0)
                    break
            for s, y in zip(S["H1"], tr):
                if y > 3.0:
                    self._fire("A1-track", "H1", s["t"], y, 3.0)
                    break
        # A2 / I1 / A3 for both directions
        for close, dwell, rel, recv in (("H2", "H3", "H4", "apB"), ("R2", "R3", "R4", "apA")):
            if close not in S:
                continue
            ap_end = float(arr(close, recv)[-8:].mean())
            ok_band = APERTURE_BAND_MM[0] <= ap_end <= APERTURE_BAND_MM[1]
            dF = np.linalg.norm(arr(close, "f") - arr(close, "f")[:8].mean(0), axis=1)
            witness = bool(dF.max() > 0.3)
            st[f"A2_{close}"] = {"aperture_end_mm": ap_end, "in_band": ok_band}
            st[f"I1_{rel}"] = {"holds": bool(ok_band and witness), "witness_max_dF_N": float(dF.max())}
            if not ok_band:
                self._fire("A2", close, S[close][-1]["t"], ap_end, APERTURE_BAND_MM)
            if not (ok_band and witness):
                self._fire("I1", rel, S[close][-1]["t"], float(dF.max()), "band and witness")
            fxy = np.concatenate([arr(close, "f"), arr(dwell, "f")])[:, :2] - tare[:2]
            n = np.linalg.norm(fxy, axis=1)
            end = float(np.linalg.norm(arr(dwell, "f")[-8:, :2].mean(0) - tare[:2]))
            st[f"A3_{close}{dwell}"] = {"max_internal_N": float(n.max()), "end_internal_N": end}
            if n.max() > 8.0:
                self._fire("A3-peak", close + dwell, None, n.max(), 8.0)
            if end > 3.0:
                self._fire("A3-end", dwell, S[dwell][-1]["t"], end, 3.0)
        # A4 / A5 (H4)
        if "H4" in S:
            ap = arr("H4", "apB")
            st["A4"] = {"max_apB_change_mm": float(np.abs(ap - ap[0]).max())}
            if np.abs(ap - ap[0]).max() > 0.3:
                self._fire("A4", "H4", None, np.abs(ap - ap[0]).max(), 0.3)
            f = arr("H4", "f")
            k = 4
            fm = np.array([f[i:i + k].mean(0) for i in range(0, len(f) - k + 1, k)])
            rate = np.linalg.norm(np.diff(fm, axis=0), axis=1) * FT_RATE / k if len(fm) > 1 else np.zeros(1)
            tz = np.abs(arr("H4", "tau")[:, 2])
            st["A5"] = {"max_dFdt_Nps": float(rate.max()), "max_tau_z_Nm": float(tz.max())}
            if rate.max() > 20.0:
                self._fire("A5-rate", "H4", None, rate.max(), 20.0)
            if tz.max() > 0.1:
                self._fire("A5-tau", "H4", None, tz.max(), 0.1)
        # A6 (R4)
        if "R4" in S:
            ap, fz = arr("R4", "apB"), arr("R4", "f")[:, 2] - tare[2]
            bad = (ap > 59.0) & (np.abs(fz) > 0.5)
            st["A6"] = {"steps": int(bad.sum())}
            if bad.any():
                self._fire("A6", "R4", None, int(bad.sum()), "ap>59 & |dFz|>0.5")
        # A7 (H5 end: B holds alone; R5 end: B free)
        for ph, target in (("H5", CUBE_W_N), ("R5", 0.0)):
            if ph in S:
                fz = float(arr(ph, "f")[-40:, 2].mean() - tare[2])
                st[f"A7_{ph}"] = {"load_step_N": fz, "target_N": target}
                if abs(abs(fz) - target) > LOAD_TOL_N:
                    self._fire("A7", ph, S[ph][-1]["t"], fz, f"{target}+-{LOAD_TOL_N}")
        self.stats = st
        return {"stats": st, "fires": self.fires}
