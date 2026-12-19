"""D47 step 9 item 2 diagnostic (UNSCORED; 2026-12-19): expected gain of fixing each facelet-loss cause, from the
Part F records of ``results_step9.json`` (no image, no render, no estimator change).

For every UNKNOWN state of the failure analysis, the unread facelets of the chosen cause classes are assumed read
CORRECTLY (their true colours from the label files: this is a what-if scored with labels, never estimator input); the
other unread facelets stay unknown; the state counts as recovered if the legality completion (cap 8) then has exactly
one solution. This bounds the gain of a perfect fix of those causes at single instants. Output:
``results_step9.json`` key "F_counterfactual".

Run (WSL, worktree root): PYTHONPATH=src python -B experiments/D47_g5_perception/failure_counterfactual.py
"""
from __future__ import annotations

import json
from pathlib import Path

from rubiknetic.perception.facelets import UNKNOWN, legal_completions

HERE = Path(__file__).resolve().parent
OUT = HERE / "results_step9.json"
CAP = 8
FIXES = {
    "white-sticker gates (other_class + ring/uniformity)": ("other_class", "ring / uniformity gate"),
    "other_class only (dim-white rule)": ("other_class",),
    "ring/uniformity gate only": ("ring / uniformity gate",),
    "FK occlusion mask only": ("occlusion",),
    "geometry only (no camera view)": ("no view",),
}


def main() -> None:
    res = json.loads(OUT.read_text())
    lab9 = {s["index"]: s for s in json.loads((HERE / "out" / "step9_labels.json").read_text())["states"]}
    lab8 = {s["index"]: s for s in json.loads((HERE / "out" / "step8_labels.json").read_text())["states"]}
    out = {"note": "what-if scored with labels: unread facelets of the named causes assumed read correctly; recovered "
                   "= unique legal completion within the cap", "fixes": {}}
    whites = {"n_unread": 0, "n_white": 0}
    for name, causes in FIXES.items():
        rows = []
        for st in res["F"]["states"]:
            tag = st["tag"]
            truth = (lab9[int(tag[1:3])] if tag.startswith("B") else lab8[int(tag[1])])["truth_facelets"]
            unk = {int(i): c for i, (_, c) in st["unknown_facelets"].items()}
            still = {i for i, c in unk.items() if not c.startswith(causes)}
            full = [UNKNOWN if i in still else truth[i] for i in range(54)]
            ok = not still or (len(still) <= CAP and len(legal_completions(full, limit=2)) == 1)
            rows.append({"tag": tag, "remaining_unknown": len(still), "recovered": bool(ok)})
            if name.startswith("white"):
                sel = [i for i, c in unk.items() if c.startswith(causes)]
                whites["n_unread"] += len(sel)
                whites["n_white"] += sum(truth[i] == "U" for i in sel)
        out["fixes"][name] = {"recovered": sum(r["recovered"] for r in rows), "of": len(rows), "per_state": rows}
        print(f"{name:52s} recovered {out['fixes'][name]['recovered']}/{len(rows)}",
              [(r["tag"][:3], r["remaining_unknown"], r["recovered"]) for r in rows], flush=True)
    out["gate_losses_true_colour_white"] = whites
    print("other_class + ring/uniformity unread facelets that are truly white:", whites, flush=True)
    res["F_counterfactual"] = out
    OUT.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
