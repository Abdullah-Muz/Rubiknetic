"""How many separate contacts carry arm A's pinch on the cube? (P-166 (2) follow-up, UNSCORED, recorded seed only.)
Runs the dist40 50701 probe (B1c) and, at the first 20 traced steps of move 0, records each arm-A fingertip-cube
contact: geom names, position in arm A's grip frame, normal force. Stops after that (no record is written)."""
import json, sys
from pathlib import Path
import mujoco, numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rca_dist"))
import probe as PR  # noqa: E402

class Stop(Exception):
    pass

OUT = []
class CountArm(PR.ProbeArm):
    def impedance(self):
        n0 = len(getattr(self, "tr", []))
        super().impedance()
        if hasattr(self, "tr") and len(self.tr) > n0 and len(OUT) < 20:
            d, m, f = self.d, self.m, np.zeros(6)
            R = d.xmat[self.baseA].reshape(3, 3); p0 = d.xpos[self.baseA]
            rows = []
            for i in range(d.ncon):
                c = d.contact[i]
                if (c.geom1 in self._tipsA) == (c.geom2 in self._tipsA):
                    continue
                tip, oth = (c.geom1, c.geom2) if c.geom1 in self._tipsA else (c.geom2, c.geom1)
                on = m.body(m.geom_bodyid[oth]).name
                if oth in self._tipsB or on.startswith(("link", "xarm", "B_", "left", "right")):
                    continue
                mujoco.mj_contactForce(m, d, i, f)
                rows.append([m.geom(tip).name, on, *(R.T @ (c.pos - p0) * 1e3).round(2), round(f[0], 2), int(c.dim)])
            OUT.append(rows)
            if len(OUT) == 20:
                raise Stop

PR.ProbeArm = CountArm
sys.argv = ["probe.py", "--cell", "dist40", "--seed", "50701", "--out", "/dev/null"]
try:
    PR.main()
except Stop:
    pass
for k in (0, 19):
    print(f"step {k}: {len(OUT[k])} contacts")
    for r in OUT[k]:
        print("  ", r)
(HERE / "contacts_dist40_50701.json").write_text(json.dumps(OUT, indent=1, default=float))
