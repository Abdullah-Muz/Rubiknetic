"""Pad torsional-friction sensitivity (UNSCORED model-validity check, P-166 (2); no new seeds: re-runs recorded seeds).

The P-97 fingertip pads of both arms use friction (mu, 0.005, 0.0001): 0.005 m is MuJoCo's default torsional
coefficient (hold.robot_spec, via M1Params.pad_friction; m1_model.py:76). The fingertips have priority 1, so their
friction governs pad-cube contacts. This script wraps hold.robot_spec (read-only import, nothing edited) so every
fingertip geom gets friction[1] = --torsion, then runs either
  probe : ../rca_dist/probe.py (B1c, a disturbance cell, per-step trace), or
  fresh : ../squaring/fresh_check_b1c/fresh_run.py --mode full (B0 or B1c on S, no disturbance).
--torsion 0.005 must reproduce the committed records exactly (identity check).
Usage (WSL): python torsion_run.py --torsion 0.009 probe --cell dist80 --seed 50712 --out runs/x.npz
             python torsion_run.py --torsion 0.009 fresh --arm b0 --seed 50502 --out runs/
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rca_dist"))
import probe as PR  # noqa: E402  (imports stress_run -> fresh_run -> two_arm)

TA = PR.TA
H = TA.H
PATCHED: list[tuple[str, list[float]]] = []


def main() -> None:
    argv = sys.argv[1:]
    assert argv[0] == "--torsion"
    tors = float(argv[1])
    kind, rest = argv[2], argv[3:]
    orig = H.robot_spec

    def robot_spec(*a, **k):
        sp = orig(*a, **k)
        for g in sp.geoms:
            if "fingertip" in g.name:
                g.friction = [float(g.friction[0]), tors, float(g.friction[2])]
                PATCHED.append((g.name, [float(x) for x in g.friction]))
        return sp

    H.robot_spec = robot_spec
    if kind == "probe":
        sys.argv = ["probe.py", *rest]
        PR.main()
        out = Path(rest[rest.index("--out") + 1])
    elif kind == "fresh":
        FR = PR.FR
        sys.argv = ["fresh_run.py", "--mode", "full", *rest]
        FR.main()
        out = Path(rest[rest.index("--out") + 1]) / f"full_{rest[rest.index('--arm') + 1]}_{rest[rest.index('--seed') + 1]}"
    else:
        raise SystemExit(f"unknown kind {kind}")
    names = sorted({n for n, _ in PATCHED})
    Path(str(out) + ".patch.json").write_text(json.dumps({"torsion": tors, "fingertips": names,
                                                          "n_specs": len(PATCHED), "values": PATCHED}, indent=1))
    print("TORSION_PATCH", tors, names)
    assert len(names) == 4, names            # 2 fingertips per arm


if __name__ == "__main__":
    main()
