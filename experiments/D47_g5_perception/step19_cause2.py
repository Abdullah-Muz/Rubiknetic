"""D47 step 19 section 4 (DEVELOPMENT; UNSCORED; SYNTHETIC): the two suspected causes taken away and put back, on several tuning rigs.
Every rig: (a) pictures with the colour mosaic, measured on interpolated and on native colour samples, (b) pictures without mosaic,
(c) no pictures: exact distances with the scatter of the interpolated edges (0.27 px), so only the formula can be wrong.
Every fit is judged with the s.d. of the plain formula and with the s.d. corrected for the measured response.
Resumable: python step19_cause2.py FIRST-LAST     starts no new part after 95 s; finished parts are skipped.  ... show  prints the table"""
from __future__ import annotations

import json
import os
import sys
import time

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
import step19_rigs as R  # noqa: E402, I001
import numpy as np  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
import step18_synth as SY  # noqa: E402
import step19_native as NA  # noqa: E402

PATH = R.Path(__file__).with_name("results_step19_cause2.json")
OLD = RF.RigConfig(edges=R.scaled_edges(ranges_px=(2.5, 1.5), tukey_px=(2.0, 0.7)), sweeps=6, response=True)       # cut of steps 17 and 18
NEW = RF.RigConfig(edges=R.scaled_edges(ranges_px=(2.5, 1.5), tukey_px=(1.5, 0.4), per_edge=1, span=0.0), sweeps=5, response=True)
PARTS = {"mosaic": (dict(), {"interpolated": (RF.Crop, OLD), "native": (NA.NativeCrop, NEW)}),
         "no_mosaic": (dict(sensor={"bayer": False}), {"no mosaic": (RF.Crop, OLD)}), "exact": (dict(exact=0.27), {"exact, 0.27 px": (None, OLD)})}


def save(res: dict) -> None:
    tmp = PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(res), encoding="utf-8")
    os.replace(tmp, PATH)                                                # a power cut leaves the old or the new file, never half


def part(seed: int, name: str) -> list[dict]:
    kw, fits = PARTS[name]
    d = R.rig(seed, **kw)
    i, t, out = d["input"], d["truth"], []
    for label, (cls, cfg) in fits.items():
        ims = i["images"] if cls is None else [[cls(c.im, c.x0, c.y0) for c in row] for row in i["images"]]
        f = RF.fit_rig_edges(ims, t["cams"], i["grippers"], SY.DESIGN, t["R_gt"], t["t_gt"], cfg)
        e = R.errors(f["cams"], t["cams"])
        z = {}
        for k, r in (("plain", None), ("corrected", f["response"])):
            sd = np.array(RF.leave_one_out_sd({**f, "response": r}, SY.DESIGN, SY.R_CUBE0, SY.T0)["per_camera"])
            z[k] = (np.array(e["per_camera"]) / sd).round(2).tolist()
        out.append({"seed": seed, "part": name, "label": label, "z": z, "per_camera": e["per_camera"], "cube_mm": e["cube_mm"], "good": e["good"],
                    "response": f["response"].round(3).tolist()})
    return out


def show(res: dict) -> None:
    by: dict = {}
    for r in res["rows"]:
        by.setdefault(r["label"], []).append(r)
    for label, rows in by.items():
        pos = np.array([[c[2] for c in r["per_camera"]] for r in rows])
        s = f"{label:15s} rigs {len(rows)} good {sum(r['good'] for r in rows)} position mm median {np.median(pos):.2f} max {pos.max():.2f} response {np.mean([r['response'] for r in rows]):.2f}"
        for k in ("plain", "corrected"):
            z = np.array([r["z"][k] for r in rows])
            s += f" | {k}: beyond 3 {int((z > 3).sum())}/{z.size} = {100 * (z > 3).mean():.1f} %, median {np.median(z):.2f}, max {z.max():.1f}"
        print(s)


def main() -> None:
    t0 = time.time()
    res = json.loads(PATH.read_text()) if PATH.exists() else {"status": "UNSCORED DEVELOPMENT, SYNTHETIC (D47 step 19)", "rows": []}
    if sys.argv[1] != "show":
        a, b = (int(x) for x in sys.argv[1].split("-"))
        for seed in range(a, b + 1):
            for name in PARTS:
                if any(r["seed"] == seed and r["part"] == name for r in res["rows"]):
                    continue
                if time.time() - t0 > (120 if name == "exact" else 95):
                    print("next:", seed, name)
                    return
                res["rows"] += part(seed, name)
                save(res)
                print(seed, name, "done", round(time.time() - t0), "s", flush=True)
    show(res)


if __name__ == "__main__":
    main()
