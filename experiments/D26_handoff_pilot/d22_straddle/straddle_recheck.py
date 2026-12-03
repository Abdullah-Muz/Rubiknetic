"""D26 preparation (P-168 D-2, P-169 (4)): the D22 kinematic recheck with arm B's C1 grasp at the STRADDLE depth.

D22 (`experiments/D22_face_reach`, frozen, imported read-only) checks every grasp pair at static poses with the C1
turner pad 14 mm inside the entry face (TU.INSERTION_U, one layer). The straddle hold (G2-7 `two_layer` case, P-119:
`insertion_u` 0.025) puts the pad 25 mm in, across the U/E boundary by 6 mm. Here only that depth is changed
(reach.TIP["c1"]["depth"]); everything else is D22's code, seeds and layout. Outputs go to this folder's results/,
never to D22's.

Steps (WSL, single process, about 20 min): reach -> graph -> matrix -> clearance, as D22's Reproduce.
Usage: python straddle_recheck.py [--depth 0.025]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
D22 = HERE.parents[1] / "D22_face_reach"
sys.path.insert(0, str(D22))
import reach  # noqa: E402
import graph  # noqa: E402
import matrix  # noqa: E402
import clearance  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--depth", type=float, default=0.025)
    a = ap.parse_args()
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    reach.TIP["c1"]["depth"] = a.depth
    print(f"C1 depth set to {a.depth * 1e3:.1f} mm (D22: {reach.TU.INSERTION_U * 1e3:.1f} mm)", flush=True)
    rj, gj = str(out / "reach.json"), str(out / "graph.json")
    sys.argv = ["reach.py", "--out", str(out)]
    reach.main()
    sys.argv = ["graph.py", "--reach", rj, "--out", str(out)]
    graph.main()
    sys.argv = ["matrix.py", "--reach", rj, "--out", str(out)]
    matrix.main()
    clearance.HERE = HERE                        # clearance.py writes HERE/results/tour_clearance.json
    sys.argv = ["clearance.py", "--reach", rj, "--graph", gj]
    clearance.main()


if __name__ == "__main__":
    main()
