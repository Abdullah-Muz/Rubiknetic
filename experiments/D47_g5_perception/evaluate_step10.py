"""D47 step 10 item 2 (UNSCORED DEVELOPMENT CHECK, 2026-12-19): evidence fusion over a verified, commanded whole-cube
reorientation (``perception.fusion``), paired with the step-9 single-instant battery.

FROZEN before ``render_step10.py`` ran (this file, the fusion rule and the render plan were committed and pushed first).

Per battery state i (22 states, seeds 34700-34721; development material, not held out):
  view 1 = the step-9 AE-on frames (exposed frame where e < 1), commanded pose of step 9;
  view 2 = the step-10 frames after the commanded reorientation (lagged exposure), commanded view-2 pose;
  both read by the UNCHANGED step-9 estimator (``evaluate_step9.STEP9`` + exposure metadata + extended gain grid +
  FK occlusion mask), each with its own commanded pose (cube frame). Fusion: ``fusion.fuse`` with FusionConfig()
  (cap 8 = STEP9.max_unknown, min_overlap 9, min_support 2).
Reported (labels used only to score): identified / UNKNOWN / confident-wrong with exact (Clopper-Pearson) 95 %
  intervals for single view 1, single view 2 and fused; paired view 1 vs fused (both / fused only / view 1 only /
  neither); verification decisions; wrong facelets among read facelets; per condition.
Negative controls (no render):
  N1 mispaired: fuse(view 1 of state i, view 2 of state (i + 1) mod 22); correct = view-2 truth; confident-wrong must be 0.
  N2 hidden layer turn: for each state one single-layer move m (rng [4710, i]) is assumed to have happened between
     the views; view 2's confident letters are replaced by the moved truth on the slots view 2 actually read
     (ASSUMPTION: reads stay correct, as the step-9 fusion proxy), its state decided as the estimator's final step;
     correct = the moved truth; confident-wrong must be 0.
  N3 reorientation not executed in the belief: view-2 images read with the VIEW-1 commanded pose (the robot thinks
     the cube was not reoriented); expected UNKNOWN (centre mismatch / conflict); confident-wrong must be 0.
Run (WSL, worktree root): OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/evaluate_step10.py
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_step9 as E9  # noqa: E402  (also installs the full-camera occlusion memo)
from step9_tools import cp, upper_one_sided  # noqa: E402

from rubiknetic.cube_logic import ALL_MOVES  # noqa: E402
from rubiknetic.perception import estimator as EST  # noqa: E402
from rubiknetic.perception import exposure as X  # noqa: E402
from rubiknetic.perception.facelets import UNKNOWN  # noqa: E402
from rubiknetic.perception.fusion import FusionConfig, _decide, fuse  # noqa: E402
from rubiknetic.perception.hypothesis import predict_after  # noqa: E402

FIX4 = E9.FIX4
OUT = HERE / "results_step10.json"
STEP10 = E9.STEP9                       # FROZEN: the step-9 estimator, unchanged
FCFG = FusionConfig(max_unknown=STEP10.max_unknown)


def outcome(label, state, truth) -> str:
    if label != "KNOWN":
        return "unknown"
    return "identified" if state == truth else "confident_wrong"


def tally(rows: list[str]) -> dict:
    n = len(rows)
    c = Counter(rows)
    k_id, k_unk, k_cw = c["identified"], c["unknown"], c["confident_wrong"]
    return {"n": n, "identified": k_id, "identified_ci95": cp(k_id, n), "unknown": k_unk, "unknown_ci95": cp(k_unk, n),
            "confident_wrong": k_cw, "confident_wrong_upper95_one_sided": upper_one_sided(k_cw, n),
            "confident_wrong_per_reported_upper95": upper_one_sided(k_cw, k_id + k_cw)}


def view2_cases(fk, design, model, fixed, use_view1_pose=False):
    z = np.load(HERE / "out" / "step10_images.npz")["rgb"]
    inputs = json.loads((HERE / "out" / "step10_inputs.json").read_text())["states"]
    labels = json.loads((HERE / "out" / "step10_labels.json").read_text())["states"]
    m2 = X.extended_gains(model, E9.GAIN_LOW)
    out = []
    for st, lb in zip(inputs, labels):
        pose = st["view1_assumed_cube_pose"] if use_view1_pose else st["assumed_cube_pose"]
        out.append({"tag": f"R{st['index']:02d}_{lb['condition']}", "condition": lb["condition"],
                    "imgs": {n: z[r] for n, r in zip(st["cameras"], st["image_rows"])}, "cams": fixed,
                    "R": np.array(pose["R"]), "t": np.array(pose["t"]),
                    "parts": fk.parts(st["robot_joint_state"]), "truth": lb["truth_facelets"], "design": design,
                    "model": m2, "e": {n: st["exposure"][n]["e"] for n in FIX4}})
    return out


def wrong_read(e, truth) -> tuple[int, int]:
    read = [i for i in range(54) if e.facelets[i] != UNKNOWN]
    return sum(e.facelets[i] != truth[i] for i in read), len(read)


def main() -> None:
    t0 = time.perf_counter()
    _, _, fixed, design, model, _ = E9.S7.S4.load()
    fk = E9.S7.FK.RobotFK()
    v1c = E9.ae_on(E9.battery_cases(fk, design, model, fixed), model)
    v2c = view2_cases(fk, design, model, fixed)
    assert [c["truth"] for c in v1c] == [c["truth"] for c in v2c], "view truths differ"
    e1 = E9.run(v1c, STEP10)
    e2 = E9.run(v2c, STEP10)
    fu = [fuse(a, b, FCFG) for a, b in zip(e1, e2)]
    per = []
    for c1, a, b, f in zip(v1c, e1, e2, fu):
        T = c1["truth"]
        w1, r1 = wrong_read(a, T)
        w2, r2 = wrong_read(b, T)
        per.append({"tag": c1["tag"], "condition": c1["condition"],
                    "view1": {"outcome": outcome(a.label, a.state, T), "reason": a.reason_code,
                              "n_unknown": int(sum(x == UNKNOWN for x in a.facelets)), "wrong_read": [w1, r1],
                              "camera_faults": a.camera_faults},
                    "view2": {"outcome": outcome(b.label, b.state, T), "reason": b.reason_code,
                              "n_unknown": int(sum(x == UNKNOWN for x in b.facelets)), "wrong_read": [w2, r2],
                              "camera_faults": b.camera_faults},
                    "fused": {"outcome": outcome(f.label, f.state, T), "reason": f.reason_code, "source": f.source,
                              "n_unknown": f.n_unknown, "verification": f.verification}})
        print(per[-1]["tag"], "V1", per[-1]["view1"]["outcome"], a.reason_code, "| V2", per[-1]["view2"]["outcome"],
              b.reason_code, "| fused", per[-1]["fused"]["outcome"], f.reason_code, f.verification.get("decision"),
              "overlap", f.verification.get("n_overlap"), "min move support", f.verification.get("min_move_support"),
              flush=True)
    res = {"status": "UNSCORED DEVELOPMENT CHECK (D47 step 10 item 2); battery seeds 34700-34721; not held-out",
           "estimator": "evaluate_step9.STEP9 (unchanged)", "fusion_config": FCFG.__dict__, "per_state": per,
           "sets": {}}
    conds = ["clean", "light_shade", "bright", "pose_jitter"]
    for sub in ["all", "not_bright"] + conds:
        idx = [k for k, p in enumerate(per) if sub == "all" or p["condition"] == sub or
               (sub == "not_bright" and p["condition"] != "bright")]
        res["sets"][sub] = {v: tally([per[k][v]["outcome"] for k in idx]) for v in ("view1", "view2", "fused")}
        s = res["sets"][sub]
        print(f"{sub:11s} n {s['fused']['n']:2d} | V1 id {s['view1']['identified']} {s['view1']['identified_ci95']} "
              f"cw {s['view1']['confident_wrong']} | V2 id {s['view2']['identified']} cw {s['view2']['confident_wrong']}"
              f" | fused id {s['fused']['identified']} {s['fused']['identified_ci95']} cw {s['fused']['confident_wrong']}",
              flush=True)
    o1 = [p["view1"]["outcome"] == "identified" for p in per]
    of = [p["fused"]["outcome"] == "identified" for p in per]
    res["paired_view1_vs_fused"] = {"both": sum(a and b for a, b in zip(o1, of)),
                                    "fused_only": sum(b and not a for a, b in zip(o1, of)),
                                    "view1_only": sum(a and not b for a, b in zip(o1, of)),
                                    "neither": sum(not a and not b for a, b in zip(o1, of))}
    res["verification_decisions"] = dict(Counter(p["fused"]["verification"].get("decision") for p in per))
    res["fused_reasons"] = dict(Counter(p["fused"]["reason"] for p in per))
    res["wrong_facelets"] = {v: [sum(p[v]["wrong_read"][0] for p in per), sum(p[v]["wrong_read"][1] for p in per)]
                             for v in ("view1", "view2")}
    print("paired:", res["paired_view1_vs_fused"], "verification:", res["verification_decisions"],
          "wrong/read:", res["wrong_facelets"], flush=True)
    # ---- negative controls ----
    n1 = [outcome(f.label, f.state, v2c[(i + 1) % len(e2)]["truth"])
          for i, f in enumerate(fuse(e1[i], e2[(i + 1) % len(e2)], FCFG) for i in range(len(e1)))]
    n2 = []
    for i, (a, b, c) in enumerate(zip(e1, e2, v2c)):
        m = ALL_MOVES[int(np.random.default_rng([4710, i]).integers(len(ALL_MOVES)))]
        T2 = predict_after(c["truth"], m)
        fac = [T2[k] if b.reason[k] == "ok" else UNKNOWN for k in range(54)]
        st, why, _ = _decide(list(fac), STEP10.max_unknown)
        b2 = SimpleNamespace(facelets=fac, reason=list(b.reason), label="KNOWN" if st else "UNKNOWN", state=st,
                             reason_code=why)
        f = fuse(a, b2, FCFG)
        n2.append((str(m), outcome(f.label, f.state, T2), f.reason_code, f.verification.get("decision")))
    v2wrong = view2_cases(fk, design, model, fixed, use_view1_pose=True)
    e3 = E9.run(v2wrong, STEP10)
    n3 = [(b.reason_code, outcome(f.label, f.state, c["truth"]), f.reason_code)
          for b, c, f in zip(e3, v2wrong, (fuse(a, b, FCFG) for a, b in zip(e1, e3)))]
    res["negative_controls"] = {
        "N1_mispaired": {"outcomes": dict(Counter(n1))},
        "N2_hidden_layer_turn": {"outcomes": dict(Counter(x[1] for x in n2)),
                                 "verification": dict(Counter(x[3] for x in n2)), "cases": n2},
        "N3_view1_pose_for_view2": {"view2_reasons": dict(Counter(x[0] for x in n3)),
                                    "fused_outcomes": dict(Counter(x[1] for x in n3)),
                                    "fused_reasons": dict(Counter(x[2] for x in n3))}}
    print("N1", dict(Counter(n1)), "| N2", dict(Counter(x[1] for x in n2)), dict(Counter(x[3] for x in n2)),
          "| N3", res["negative_controls"]["N3_view1_pose_for_view2"], flush=True)
    res["wall_s"] = round(time.perf_counter() - t0, 1)
    OUT.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
