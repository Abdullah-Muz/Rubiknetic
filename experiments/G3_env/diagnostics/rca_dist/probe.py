"""RCA probe (UNSCORED diagnostic; no new seeds: re-runs already-run pilot seeds): what happens in the closed chain
arm A - cube - arm B during an external pulse on arm A's gripper base.

Same run as ../stress_b1c/stress_run.py (B1c, cell distF, imported, not edited) plus a per-step trace from 0.3 s
before to 0.5 s after every pulse:
  t, pulse force (world), arm A gripper-base position, arm B gripper-base position and its impedance spring force
  K_P (p_d - p) + I_p (the residual's lever: a +-3 mm setpoint shift changes it by up to K_P * 3 mm = 12 N), the core
  position and rotation relative to arm A (two_arm.rel, the quantities G2's core slip and rotation checks use), and
  the summed contact force between arm A's pads and the cube.
Usage (WSL): python probe.py --cell dist80 --seed 50712 --out probe_dist80_50712.npz
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stress_b1c"))
import stress_run as SR  # noqa: E402

FR, RA = SR.FR, SR.RA
TA = RA.TA
PRE, POST = 0.3, 0.5


class ProbeArm(SR.DistArm):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.tr = []
        self._tipsA = set(self.tipsA)
        self._tipsB = set(self.tipsB)

    def _probe_padA_contacts(self):
        """Sum over contacts between an arm-A fingertip geom and any non-robot geom (the cube): |normal|, |t1|, |t2|."""
        d, m = self.d, self.m
        f = np.zeros(6)
        tot = np.zeros(3)
        for i in range(d.ncon):
            c = d.contact[i]
            g1, g2 = c.geom1, c.geom2
            if (g1 in self._tipsA) == (g2 in self._tipsA):
                continue
            other = g2 if g1 in self._tipsA else g1
            if other in self._tipsB or m.body(m.geom_bodyid[other]).name.startswith(("link", "xarm", "B_", "left", "right")):
                continue
            mujoco.mj_contactForce(m, d, i, f)
            tot += np.abs(f[:3])
        return tot

    def impedance(self) -> None:
        super().impedance()
        if not hasattr(self, "tr"):                 # start sequence (inside __init__): nothing to trace
            return
        mv = self._mv
        if mv is None or self._phase not in RA.WINDOW or "bounds" not in mv or mv.get("w") is None:
            return
        mi = len(self.moves_log)
        lo, hi = mv["bounds"]["P5"]
        n = self.secs(SR.PULSE_S)
        _, frac = SR.pulse_plan(SR.DistArm.SEED, mi)
        onset = lo + int(round(frac * max(0, hi - lo - n)))
        w = mv["w"] - 1
        if onset - self.secs(PRE) <= w <= onset + n + self.secs(POST):
            d = self.d
            pT, RT = self.rel()
            b = self.bodyB
            spring = TA.K_P * (self.p_d - d.xpos[b]) + self.Ip
            self.tr.append([mi, w - onset, *self._dist_cur[:3], *d.xpos[self.baseA], *d.xpos[b], *spring,
                            *(pT * 1e3), *np.degrees(Rotation.from_matrix(RT).as_rotvec()), *self._probe_padA_contacts()])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    SR.SQR.SQ.clear()
    SR.SQR.SQ.update(FR.FROZEN_ARMS["b1c"])
    spec = SR.spec_for(a.cell, a.seed)
    SR.DistArm.PEAK_N, SR.DistArm.SEED = SR.CELLS[a.cell][1], a.seed
    FR.FreshArm.ABORT_IF_VOID, FR.FreshArm.T0 = True, None
    RA.G3TwoArm = ProbeArm
    rec, arm = RA.run_trial(spec["moves"], a.seed, RA.ZeroResidual(), overrides=spec["overrides"], trace=False,
                            seed_block="pilot")
    cols = ["move", "w_rel", "Fx", "Fy", "Fz", "Ax", "Ay", "Az", "Bx", "By", "Bz", "Sx", "Sy", "Sz",
            "core_x_mm", "core_y_mm", "core_z_mm", "rot_x_deg", "rot_y_deg", "rot_z_deg", "padA_n", "padA_t1", "padA_t2"]
    np.savez(a.out, tr=np.array(arm.tr), cols=np.array(cols),
             per_move=json.dumps([{k: v for k, v in pm.items() if not isinstance(v, (dict, list))} for pm in rec["per_move"]]),
             pulses=json.dumps(arm.dist_summary()["pulses"]), passed=bool(rec.get("pass")),
             fail=json.dumps(rec.get("fail_reasons")), stepsec=arm.m.opt.timestep)
    print("PROBE_DONE", a.out, rec.get("pass"), rec.get("fail_reasons"))


if __name__ == "__main__":
    main()
