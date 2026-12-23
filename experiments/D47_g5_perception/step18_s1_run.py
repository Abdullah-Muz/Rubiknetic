"""D47 step 18 part A (DEVELOPMENT; UNSCORED; SYNTHETIC images only): runs the stage S1 fit on synthetic rigs and failure cases.
Usage: python step18_s1_run.py tune|final CONFIG [cases, comma separated]"""
from __future__ import annotations

import json
import resource
import sys
import time
from dataclasses import replace
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step17_score as S17  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402

# configurations tried on the tuning seeds (at most six); values replace RigConfig fields
# c1: start by a linear camera from random samples of face centres; failed on 2 of 4 rigs (too few faces), code replaced.
# c2: start by a grid of upright cameras; 2 of 5 rigs refused, coloured stickers of one camera matched in 11 poses, not 12.
# c3: as c2 with 9 instead of 5 points per sticker edge. c4: as c2, 8 matched poses are enough for the start; the final edge
# fit still needs 12 usable poses per camera.
# c5: as c4, but three s.d. inside the lines instead of the protocol's two (stricter), because two let cameras through that were
# 1.03 and 1.04 mm off on the wide target sets.
CONFIGS = {"c2": {"n_sd": 2.0}, "c3": {"n_sd": 2.0, "edges": EP.EdgeConfig(per_edge=9)}, "c4": {"min_start_poses": 8, "n_sd": 2.0},
           "c5": {"min_start_poses": 8, "n_sd": 3.0}}
CHOSEN = "c5"
CASES = ["ok"] + [f"F{i}" for i in range(1, 11)]
# added after the tuning runs, not in the protocol: a wider target set (40 poses, +-120 mm, 35 deg), alone and with the failures
# that need the final test. Without it every result is refused and "no silent bad result" shows little.
WIDE = ["W", "WF1", "WF3", "WF8", "WF10", "WW"]          # WW: 80 poses


def errors(cams, truth) -> dict:
    per = []
    for e, c in zip(cams, truth):
        q = S17.camera_errors(e, c)
        per.append([q["across_axis_deg"], abs(q["roll_deg"]), q["pos_mm"], round(float(np.hypot(e.cx - c.cx, e.cy - c.cy)), 3),
                    abs(q["f_rel_pct"])])
    cube = [1e3 * S17.cube_shift_by_calibration(cams, truth, SY.R_CUBE0, SY.T0 + o)[0] for o in RF.CHECK_OFFSETS]
    lines = RF.RigConfig().lines
    return {"per_camera": per, "cube_centre_mm": round(cube[0], 4), "cube_max_mm": round(max(cube), 4),
            "inside": bool((np.array(per) <= np.array(lines[:5])).all() and max(cube) <= lines[5])}


def main() -> None:
    mode, name = sys.argv[1], sys.argv[2]
    cases = sys.argv[3].split(",") if len(sys.argv) > 3 else CASES
    assert mode in ("tune", "final") and (mode == "tune" or (name == CHOSEN and cases in (CASES, WIDE)))
    cfg = replace(RF.RigConfig(), **CONFIGS[name])
    rows = []
    for case in cases:
        if case in WIDE:
            seeds = range(2) if mode == "tune" else range(100, 105) if case == "W" else range(100, 103) if case == "WW" else range(100, 102)
        elif mode == "tune":
            seeds = range(5) if case == "ok" else range(2)
        else:
            seeds = range(100, 110) if case == "ok" else range(100, 105)
        for s in seeds:
            t0 = time.time()
            d = SY.s1_set(s, case)
            t1 = time.time()
            r = RF.calibrate(d["input"], SY.DESIGN, SY.COLOURS, cfg)
            t2 = time.time()
            g = r["diagnostics"]
            cams = r["cams"] or [Camera.from_dict(c) for c in g.pop("rejected_cams", [])]
            err = errors(cams, d["truth"]["cams"]) if cams else None
            x = {"case": case, "seed": s, "status": r["status"], "reasons": r["reasons"], "error": err, "diagnostics": g,
                 "synth_s": round(t1 - t0, 1), "fit_s": round(t2 - t1, 1)}
            rows.append(x)
            print(case, s, x["status"], x["reasons"], "| cube", err and (err["cube_centre_mm"], err["cube_max_mm"]), "inside",
                  err and err["inside"], "| worst cam", err and np.max(err["per_camera"], 0).tolist(), "| rms", g.get("rms_px"),
                  "2sd cube", g.get("sd_cube_mm") and round(2 * g["sd_cube_mm"], 3), "bad", g.get("bad_images"), "share",
                  g.get("share"), x["synth_s"], x["fit_s"], flush=True)
    res = {"status": "UNSCORED DEVELOPMENT, SYNTHETIC IMAGES (D47 step 18)", "mode": mode, "config": name, "lines": cfg.lines,
           "silent_bad": [f"{x['case']}/{x['seed']}" for x in rows if x["status"] == "CALIBRATED" and not x["error"]["inside"]],
           "rss_mb_max": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, "rows": rows}
    if cases in (CASES, WIDE) or mode == "tune":
        tag = "" if cases == CASES else "_wide" if cases == WIDE else "_" + "-".join(cases)
        (HERE / f"results_step18_s1_{mode}_{name}{tag}.json").write_text(json.dumps(res), encoding="utf-8")
    print("silent bad", res["silent_bad"], "rss", res["rss_mb_max"])


if __name__ == "__main__":
    main()
