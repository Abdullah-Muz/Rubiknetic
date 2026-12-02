"""Offset-fix development runs (UNSCORED; dev seeds 50300-50499 only, P-160). Wraps ../sq_run.py (not edited);
adds candidate "cage2" (run as --cand cage with SHIFT2 set): the frozen P-159 cage (push +shift, return) followed by a push-back of the cube to the centre
(arm A's gripper base shifted by -shift2 along world y, then returned to the original joint targets) before the full
close. Also "re-centre" (RECENTRE="dx,dy,dz" mm, with --cand cage): after the stand drop, arm A's gripper base is moved
by (-dx, -dy, -dz) and stays there (see Cage2Arm.step). Robot commands only (P-16). Output: offset_fix/runs.
Usage: SHIFT2=0.0035 python of_run.py <sq_run args...>   or   RECENTRE=0.69,0.44,-0.44 python of_run.py <sq_run args...>"""
import os
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import mujoco  # noqa: E402
import numpy as np  # noqa: E402
import sq_run as SQR  # noqa: E402

SQR.HERE = HERE


class Cage2Arm(SQR.SquareArm):
    def _post_close(self) -> None:
        rp = SQR.SQ.get("recentre_pre")
        if rp and SQR.SQ["cand"] == "cage":
            # RECENTRE_PRE="dx,dy,dz" mm: the frozen P-159 cage start, then (cube gripped, stand still up) arm A's
            # gripper base moves by (-dx, -dy, -dz) mm over 0.3 s and stays there, hold 0.2 s. B0's 0.3 s hold, stand
            # drop and settle then run unchanged, so B0's stand-drop-shift check sees only the drop. Open-loop (P-16).
            super()._post_close()
            self._move_base(-np.array(rp) * 1e-3, self.secs(0.3))
            self._hold(0.2)
            self.sq_events.append(("recentred_pre", float(self.d.time), list(rp)))
            return
        if not (SQR.SQ["cand"] == "cage" and SQR.SQ.get("pushback")):
            return super()._post_close()
        d, full = self.d, float(SQR.TA.bm.DRIVE_RANGE[1])
        self.sq_events.append(("cage", float(d.time), self._drv(), self._padA_force()))
        self._shiftA_ramp(SQR.SQ["shift"], self.secs(0.5))
        self._hold(0.2)
        self.sq_events.append(("pushed", float(d.time), self._padA_force()))
        self._shiftA_ramp(-1.0, self.secs(0.5))          # back to the original joint targets
        self._hold(0.2)
        self._shiftA_ramp(-SQR.SQ["shift2"], self.secs(0.4))   # push back towards the centre with the other pad
        self._hold(0.2)
        self.sq_events.append(("pushed_back", float(d.time), self._padA_force()))
        self._shiftA_ramp(-1.0, self.secs(0.4))          # back to the original joint targets
        self._hold(0.2)
        self._ramp_gripA(full, SQR.TA.H.CLOSE_RATE)
        self._hold(0.3)


    def step(self, n: int) -> None:
        """cage + re-centre (RECENTRE="dx_mm,dy_mm[,dz_mm]"): at the start of B0's final 0.5 s settle (after the stand drop, the
        cube held by arm A only), arm A's joint targets move its gripper base by (-dx, -dy, -dz) mm in world x/y/z over
        0.3 s (resolved rate, orientation held) and stay there; the settle then runs its full 0.5 s. Open-loop, calibrated on dev seeds; no cube state (P-16)."""
        rc = SQR.SQ.get("recentre")
        if (self._sq_on and rc and hasattr(self, "nclose")
                and self._sq_calls == self.nclose + 2 + int(round(0.5 / self.m.opt.timestep))):
            self._move_base(-np.array([rc[0], rc[1], rc[2] if len(rc) > 2 else 0.0]) * 1e-3, self.secs(0.3))
            self.sq_events.append(("recentred", float(self.d.time), list(rc)))
        return super().step(n)

    def _move_base(self, dp, n: int) -> None:
        m, d = self.m, self.d
        jp, jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        mujoco.mj_jacBody(m, d, jp, jr, self.baseA)
        dofs = [int(m.jnt_dofadr[m.joint(j).id]) for j in SQR.TA.bm.ARM_JOINTS]
        dq = np.linalg.pinv(np.vstack([jp[:, dofs], jr[:, dofs]])) @ np.concatenate([dp, np.zeros(3)])
        q0 = d.ctrl[self.aA].copy()
        pb, pc = d.xpos[self.baseA].copy(), d.xpos[self.core].copy()
        for k in range(1, n + 1):
            d.ctrl[self.aA] = q0 + dq * (0.5 - 0.5 * np.cos(np.pi * k / n))
            self._step1()
        self.sq_events.append(("move_base", float(d.time), (dp * 1e3).round(3).tolist(),
                               ((d.xpos[self.baseA] - pb) * 1e3).round(3).tolist(),
                               ((d.xpos[self.core] - pc) * 1e3).round(3).tolist()))


SQR.SquareArm = Cage2Arm
SQR.SQ["shift2"] = float(os.environ.get("SHIFT2", "0.0035"))
SQR.SQ["recentre"] = tuple(float(v) for v in os.environ["RECENTRE"].split(",")) if os.environ.get("RECENTRE") else None
SQR.SQ["recentre_pre"] = (tuple(float(v) for v in os.environ["RECENTRE_PRE"].split(","))
                          if os.environ.get("RECENTRE_PRE") else None)
assert not (SQR.SQ["recentre"] and SQR.SQ["recentre_pre"]), "RECENTRE and RECENTRE_PRE are exclusive"
SQR.SQ["pushback"] = os.environ.get("SHIFT2") is not None    # cage2 = --cand cage with SHIFT2 set (the cage cap in
                                                               # sq_run.step applies only to cand "cage")

if __name__ == "__main__":
    s = list(sys.argv[1:])
    seed = int(s[s.index("--seed") + 1])
    assert 50300 <= seed <= 50499, "dev seeds 50300-50499 only (P-160)"
    sys.argv = ["sq_run.py", *s]
    SQR.main()
