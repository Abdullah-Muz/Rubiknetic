"""D47 step 18 part D (DEVELOPMENT; UNSCORED): LATE ADDITION to step 17, pose results per camera subset, SET K ONLY (set T is not
opened). Saved step-17 calibrations (four-camera fits) and unchanged settings; only the pose fit is repeated with fewer cameras.

  python step18_subsets.py fit      estimation side (step-17 guard on: no label, no design calibration, no MuJoCo)
  python step18_subsets.py score    scoring side; writes results_step18_subsets.json (summary only)
The poses go to out/step18_subsets_poses.json (not committed)."""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
POSES = HERE / "out" / "step18_subsets_poses.json"
SUBSETS = [s for n in (1, 2, 3, 4) for s in itertools.combinations(range(4), n)]


def fit() -> None:
    import step17_estimate as S
    S.install_guard()
    from rubiknetic.perception import edge_pose as EP
    from rubiknetic.perception.camera import Camera
    from rubiknetic.perception.cube_model import CubeDesign
    est = json.loads((HERE / "results_step17_estimates_K_c2.json").read_text())["levels"]
    out = {}
    for level in ("none", "nominal"):
        scenes = S.load("K", level)
        for cal in ("C-off", "C-all"):
            cams = [Camera.from_dict(d) for d in est[level][cal]["cams"]]
            for sub in SUBSETS:
                rows = {}
                for s in scenes:
                    p = EP.fit_pose([s["images"][i] for i in sub], [cams[i] for i in sub], CubeDesign(**S.SIZES), s["R"], s["t"])
                    rows[s["key"]] = {"ok": p.ok, "R": p.R.tolist(), "t": p.t.tolist(), "R_cmd": s["R"].tolist(), "t_cmd": s["t"].tolist()}
                out[f"{level}|{cal}|{''.join(map(str, sub))}"] = rows
            print(level, cal, "done", flush=True)
    POSES.write_text(json.dumps(out), encoding="utf-8")


def score() -> None:
    import numpy as np

    import step17_score as Q
    from rubiknetic.perception import edge_pose as EP
    labels = {}
    for k, (pre, letter) in Q.FILES.items():
        if k in ("s2", "s5", "s6", "s7"):
            for s in json.loads((HERE / "out" / f"{pre}labels.json").read_text(encoding="utf-8"))["states"]:
                if letter is None or s.get("set") == letter:
                    labels[f"{k}/{s['index']}"] = (k, s)
    out = {}
    for name, rows in json.loads(POSES.read_text(encoding="utf-8")).items():
        disp, tri = [], []
        for key, p in rows.items():
            dt, dR = Q.true_offset(*labels[key])
            Rc, tc = np.array(p["R_cmd"]), np.array(p["t_cmd"])
            Rt, tt, R, t = dR @ Rc, tc + dt, np.array(p["R"]), np.array(p["t"])
            disp.append(EP.displacement(Q.DESIGN, R, t, Rt, tt) * 1e3 if p["ok"] else np.inf)
            if p["ok"]:
                tri.append((Rc, (R, t), (Rt, tt)))
        rel = np.array(Q.relative_errors(tri))
        d = np.array(disp)
        out[name] = {"scenes": len(d), "no_pose": int(np.isinf(d).sum()), "inside_0p7mm": int((d <= 0.7).sum()),
                     "median_mm": round(float(np.median(d)), 3) if np.isfinite(np.median(d)) else None,
                     "change_pairs": len(rel), "change_median_p95_max_mm": np.round([np.median(rel), np.percentile(rel, 95), rel.max()], 3).tolist() if len(rel) else None}
        print(name, out[name])
    (HERE / "results_step18_subsets.json").write_text(json.dumps(
        {"status": "UNSCORED DEVELOPMENT; LATE ADDITION to step 17; set K only (tuning set), not a test", "cameras": "index into the four fixed cameras",
         "rows": out}), encoding="utf-8")


if __name__ == "__main__":
    {"fit": fit, "score": score}[sys.argv[1]]()
