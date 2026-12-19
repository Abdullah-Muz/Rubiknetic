"""D47 step 4 (UNSCORED development result, 2026-12-19): estimator changes and the post-turn hypothesis test, offline
on the EXISTING 60 probe images (no new render).

Part A: the step-3 estimator (``STEP3``) vs the step-4 estimator (``STEP4``: per-camera image-shift alignment +-7 px,
exact cubie-level legality completion, completion cap 8 unknown facelets) on every camera set. The step-4 settings
were chosen while looking at these same 10 states (development; see README "Step 4"). A fresh check on new renders
with the settings frozen beforehand is step 5 (``render_step5.py`` / ``evaluate_step5.py``).

Part B: post-turn hypothesis-test battery (``rubiknetic.perception.hypothesis.post_turn_test``). Each probe image set
is treated as the post-turn observation. The harness plays the supervisor's pre-turn belief, built from the test
label T of that state (labels are read here ONLY to construct beliefs and to score; the estimator and the test read
only images, calibration, the assumed pose and the belief string):
  * consistent-belief cases: for every actual outcome a in {none} + 18 moves and every commanded move c (18), the
    belief is T with a undone (``predict_after(T, a^-1)``). Expected: ACCEPT with state T when a == c; otherwise
    FAULT_DETECTED naming a with state T; UNKNOWN (UNDECIDED / INCONSISTENT) is safe. 10 x 19 x 18 = 3,420 per set.
  * wrong-belief cases: the belief is T with two random moves undone (outside the one-move hypothesis set) and the
    commanded move is the second of them. Every KNOWN output is confident-wrong. 10 x 30 per set.
Counts: correct decisions, safe abstentions, confident-wrong (KNOWN with a state != T, or ACCEPT when a != c).
Run (WSL): OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/evaluate_step4.py
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate as E  # noqa: E402  (D47 step-3 runner: camera sets, loading, scoring)

from rubiknetic.cube_logic import ALL_MOVES  # noqa: E402
from rubiknetic.perception.camera import Camera, load_calibration  # noqa: E402
from rubiknetic.perception.colour import ColourModel  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402
from rubiknetic.perception.estimator import EstimatorConfig, estimate  # noqa: E402
from rubiknetic.perception.hypothesis import HYPOTHESES, HypothesisConfig, post_turn_test, predict_after  # noqa: E402

STEP3 = EstimatorConfig(completion="permutation")
STEP4 = EstimatorConfig(align_px=7, max_unknown=8)          # frozen 2026-12-19 before any step-5 render
HCFG = HypothesisConfig()
HYP_SETS = ("rig3", "rig3+low", "all6")


def load():
    z = np.load(HERE / "out" / "images.npz")
    rgb, names = z["rgb"], list(z["cameras"])
    cal = json.loads((HERE / "calibration.json").read_text())
    fixed = {c.name: c for c in load_calibration(HERE / "calibration.json")}
    design = CubeDesign(**cal["meta"]["design"])
    scheme = cal["meta"]["colour_scheme"]
    model = ColourModel(tuple(scheme), np.array([scheme[k] for k in scheme], float))
    inputs = json.loads((HERE / "out" / "inputs.json").read_text())["states"]
    return rgb, names, fixed, design, model, inputs


def estimates_for(cfg, sname, rgb, names, fixed, design, model, inputs):
    out = []
    for st in inputs:
        si = st["index"]
        wrist = {c["name"]: Camera.from_dict(c) for c in st["wrist_cameras_fk"]}
        cams = [fixed[n] if n in fixed else wrist[n] for n in E.SETS[sname]]
        imgs = [rgb[si, names.index(n)] for n in E.SETS[sname]]
        out.append(estimate(imgs, cams, design, np.array(st["assumed_cube_pose"]["R"]),
                            np.array(st["assumed_cube_pose"]["t"]), model, cfg))
    return out


def hypothesis_battery(ests, truths, rng) -> dict:
    tally = Counter()
    decisions = Counter()
    wrong_examples = []
    margins_accept, margins_undecided = [], []
    for si, (est, T) in enumerate(zip(ests, truths)):
        for a in HYPOTHESES:
            inv = "none" if a == "none" else str([m for m in ALL_MOVES if str(m) == a][0].inverse())
            belief = predict_after(T, inv)
            for c in ALL_MOVES:
                chk = post_turn_test(belief, c, est, HCFG)
                decisions[chk.decision] += 1
                if chk.label == "KNOWN":
                    ok = chk.state == T and ((chk.decision == "ACCEPT") == (a == str(c)) or a in chk.winner.split("|"))
                    tally["known_correct" if ok else "confident_wrong"] += 1
                    if chk.decision == "ACCEPT":
                        margins_accept.append(chk.margin)
                    if not ok and len(wrong_examples) < 10:
                        wrong_examples.append({"state": si, "actual": a, "commanded": str(c), **chk.summary()})
                else:
                    tally["unknown"] += 1
                    if chk.decision == "UNDECIDED":
                        margins_undecided.append(chk.margin)
        for _ in range(30):                                # wrong belief: two moves undone
            m1, m2 = rng.choice(len(ALL_MOVES), 2, replace=False)
            m1, m2 = ALL_MOVES[int(m1)], ALL_MOVES[int(m2)]
            if m1.face == m2.face:
                continue
            belief = predict_after(predict_after(T, m2.inverse()), m1.inverse())
            chk = post_turn_test(belief, m2, est, HCFG)
            tally["wrong_belief_cases"] += 1
            tally["wrong_belief_known" if chk.label == "KNOWN" else "wrong_belief_unknown"] += 1
            decisions["wb_" + chk.decision] += 1
            if chk.label == "KNOWN" and len(wrong_examples) < 10:
                wrong_examples.append({"state": si, "wrong_belief": f"{m1} {m2}", **chk.summary()})
    return {"tally": dict(tally), "decisions": dict(decisions), "examples_confident_wrong": wrong_examples,
            "accept_margin_min": float(min(margins_accept)) if margins_accept else None,
            "undecided_margin_max": float(max(margins_undecided)) if margins_undecided else None}


def main() -> None:
    t_start = time.perf_counter()
    rgb, names, fixed, design, model, inputs = load()
    labels = json.loads((HERE / "out" / "labels.json").read_text())["states"]
    truths = [lab["truth_facelets"] for lab in labels]
    res = {"status": "UNSCORED DEVELOPMENT RESULT (probe images seen during development; 10 correlated states)",
           "configs": {"step3": STEP3.__dict__, "step4": STEP4.__dict__}, "hypothesis_config": HCFG.__dict__,
           "part_a": {}, "part_b": {}}
    est_cache = {}
    for cname, cfg in (("step3", STEP3), ("step4", STEP4)):
        res["part_a"][cname] = {}
        for sname in E.SETS:
            ests = estimates_for(cfg, sname, rgb, names, fixed, design, model, inputs)
            est_cache[(cname, sname)] = ests
            per = []
            for si, (e, T) in enumerate(zip(ests, truths)):
                known = [i for i in range(54) if e.facelets[i] != "?"]
                wrong = [i for i in known if e.facelets[i] != T[i]]
                per.append({"index": si, "label": e.label, "reason": e.state_reason, "correct":
                            (e.state == T) if e.label == "KNOWN" else None, "facelets_known": len(known),
                            "facelets_wrong": len(wrong), "camera_faults": e.camera_faults,
                            "shifts_px": {pc["camera"]: (pc.get("alignment") or {}).get("shift_px")
                                          for pc in e.per_camera}})
            rep = [p for p in per if p["label"] == "KNOWN"]
            res["part_a"][cname][sname] = {
                "facelet_coverage": round(sum(p["facelets_known"] for p in per) / 540, 4),
                "facelets_wrong": sum(p["facelets_wrong"] for p in per), "states_reported": len(rep),
                "states_correct": sum(bool(p["correct"]) for p in rep),
                "states_confident_wrong": sum(p["correct"] is False for p in rep), "per_state": per}
            s = res["part_a"][cname][sname]
            print(f"A {cname} {sname:11s} cover {s['facelet_coverage']:.3f} fw {s['facelets_wrong']} "
                  f"rep {s['states_reported']} ok {s['states_correct']} cw {s['states_confident_wrong']}", flush=True)
    rng = np.random.default_rng(4747)                       # wrong-belief move draws (harness only)
    for cname in ("step3", "step4"):
        res["part_b"][cname] = {}
        for sname in HYP_SETS:
            b = hypothesis_battery(est_cache[(cname, sname)], truths, rng)
            res["part_b"][cname][sname] = b
            print(f"B {cname} {sname:11s} {b['tally']} accept_margin_min {b['accept_margin_min']} "
                  f"undecided_margin_max {b['undecided_margin_max']}", flush=True)
    res["wall_s"] = round(time.perf_counter() - t_start, 1)
    (HERE / "results_step4.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
