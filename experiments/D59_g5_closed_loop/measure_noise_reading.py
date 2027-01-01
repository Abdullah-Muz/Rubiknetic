"""D59 revision 4: the four saved step-2 scenes read with nominal sensor noise, three noise draws each, WITHOUT the robot mask (no render, no MuJoCo).

  D59_STAND_IN_IMAGES=<folder with images.npz> PYTHONPATH=src python -B experiments/D59_g5_closed_loop/measure_noise_reading.py

Writes results/noise_reading_without_mask.json: the numbers that README names and that had no saved source (review, section 5). DEVELOPMENT; four scenes with the
same covered place on the cube are one case, not a rate. The step-14 results hold the same pictures with the mask.
"""
from __future__ import annotations

import json
from pathlib import Path

import measure_reread as MR                                          # blocks MuJoCo, sets the paths
from frame_store import deliver, image_sha256
from frozen_reader import FrozenReader, Picture


def main() -> None:
    reader = FrozenReader(MR.D47 / "calibration.json")
    labels = json.loads((MR.D47 / "out/labels.json").read_text())["states"]
    rows = []
    for i, s in enumerate(MR.stand_ins(range(4))):
        t = labels[i]["truth_facelets"]
        for draw in (None, 0, 1, 2):
            pics = {}
            for n, (c, im) in enumerate(s["images"].items()):
                seen = im if draw is None else deliver(im, MR.noise(i, n, draw))
                pics[c] = Picture(seen, image_sha256(seen), 1.0, "RGB8" if draw is None else "BayerRG8")
            v = reader.read(pics, s["scene"]).view
            rows.append({"scene": i, "noise_draw": draw, "label": v["label"], "state_right": None if v["state"] is None else v["state"] == t,
                         "wrong_letters": [[k, c, t[k]] for k, c in enumerate(v["confident"]) if c not in ("?", t[k])]})
    out = {"note": "stand-ins: 4 saved step-2 scenes, nominal noise, no robot mask; wrong_letters: [facelet, read, true]", "rows": rows}
    p = Path(__file__).resolve().parent / "results/noise_reading_without_mask.json"
    p.write_text(json.dumps(out, indent=1) + "\n", newline="\n")
    for r in rows:
        print(json.dumps(r))


if __name__ == "__main__":
    main()
