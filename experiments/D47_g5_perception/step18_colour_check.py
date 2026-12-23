"""D47 step 18 part C (DEVELOPMENT; UNSCORED; SCORING SIDE): the colour detector of step18_rig_fit on the saved RENDERED images of
set K. A region is right if the nearest sticker (label pose, design cameras) of a face turned to the camera is within 3 px and has
that colour. No MuJoCo. Writes results_step18_colour.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step17_estimate as S  # noqa: E402
import step17_score as Q  # noqa: E402
import step18_rig_fit as RF  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402
from rubiknetic.perception.cube_model import place  # noqa: E402


def main() -> None:
    cams = [Camera.from_dict(d) for d in json.loads((HERE / "calibration.json").read_text())["cameras"][:4]]
    labels = {}
    for k in ("s2", "s5", "s6", "s7"):
        pre, letter = Q.FILES[k]
        for s in json.loads((HERE / "out" / f"{pre}labels.json").read_text(encoding="utf-8"))["states"]:
            if letter is None or s.get("set") == letter:
                labels[f"{k}/{s['index']}"] = (k, s)
    out = {}
    for level in ("none", "nominal"):
        per = np.zeros((4, 4), int)                                      # regions, right, wrong colour, visible coloured stickers
        for sc in S.load("K", level):
            k, s = labels[sc["key"]]
            dt, dR = Q.true_offset(k, s)
            cen, nor, _, _ = place(Q.DESIGN, dR @ sc["R"], sc["t"] + dt)
            truth = np.array(list(s["truth_facelets"]))
            for i, c in enumerate(cams):
                ray = c.pos - cen
                vis = np.flatnonzero((nor * ray).sum(1) / np.linalg.norm(ray, axis=1) > 0.1)
                uv = c.project(cen[vis])[0]
                per[i, 3] += int((truth[vis] != "U").sum())
                for n, b in RF.colour_regions(sc["images"][i], S.COLOURS).items():
                    for q in b:
                        d = np.linalg.norm(uv - q[:2], axis=1)
                        j = int(d.argmin())
                        per[i, 0] += 1
                        per[i, 1] += bool(d[j] < 3 and truth[vis[j]] == n)
                        per[i, 2] += bool(d[j] < 3 and truth[vis[j]] != n)
        tot = per.sum(0)
        out[level] = {"regions": int(tot[0]), "right": int(tot[1]), "right_share": round(tot[1] / tot[0], 4), "wrong_colour": int(tot[2]),
                      "coloured_stickers_facing": int(tot[3]), "per_camera": per.tolist()}
        print(level, out[level])
    (HERE / "results_step18_colour.json").write_text(json.dumps(
        {"status": "UNSCORED DEVELOPMENT (D47 step 18), set K, scrambled cubes at one place", "levels": out}), encoding="utf-8")


if __name__ == "__main__":
    main()
