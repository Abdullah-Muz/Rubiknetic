"""D47 step 12 item 1, diagnostic RCA (UNSCORED; written AFTER the first noisy estimates were seen, so it is a
post-hoc diagnostic, not part of the pre-stated rule N0-N6 in ``evaluate_noise.py``; nothing here changes a setting).

Question: which part of the nominal sensor model makes the step-9 battery states UNKNOWN, and which estimator gate
rejects the stickers? Material: the 22 step-9 battery states (AE on, rule N3), noise seed 0. Variants of the nominal
level, each changing one component (all other parameters nominal):
  nominal              the full nominal level
  no_bayer             Bayer mosaic / demosaic off
  no_blur              blur off
  no_offset            dark offset 0
  temporal_only        shot + read noise only (no Bayer, blur, offset, fixed pattern; QE ratios 1)
  optics_only          Bayer + blur + offset with (practically) no temporal noise (well 1e12 e-, read noise 0)
  low                  the low level (reference)
Reported per variant: identified / UNKNOWN; the per-camera gate codes of ``estimator._sample_camera`` for the
front-facing, in-frame, unoccluded stickers (ok / nonuniform / ring / dark / small), summed over states.
Run: OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src python -B experiments/D47_g5_perception/noise_rca.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_noise as EN  # noqa: E402
import sensor_noise as SN  # noqa: E402

E9, X = EN.E9, EN.X
NOM = SN.LEVELS["nominal"]
VARIANTS = {
    "nominal": NOM,
    "no_bayer": replace(NOM, bayer=False),
    "no_blur": replace(NOM, blur_px=0.0),
    "no_offset": replace(NOM, dark_offset_dn=0.0),
    "temporal_only": replace(NOM, bayer=False, blur_px=0.0, dark_offset_dn=0.0, prnu=0.0, dsnu_e=0.0,
                             qe_rel=(1.0, 1.0, 1.0)),
    "optics_only": replace(NOM, full_scale_e=1e12, read_noise_e=0.0, prnu=0.0, dsnu_e=0.0),
    "low": SN.LEVELS["low"],
}


def main() -> None:
    _, _, fixed, design, model, _ = E9.S7.S4.load()
    fk = E9.S7.FK.RobotFK()
    m2 = X.extended_gains(model, E9.GAIN_LOW)
    cases = E9.battery_cases(fk, design, model, fixed)
    res = {"note": __doc__.split("\n")[0], "variants": {k: v.__dict__ for k, v in VARIANTS.items()}, "rows": []}
    for name, cfg in VARIANTS.items():
        nz = EN.Noise("nominal", 0)                       # nominal keys (seed 0) for every variant: paired draws
        nz.cfg = cfg
        nz._pat = {}
        for i, c in enumerate(cases):
            imgs, es, diag = EN.ae_view(nz, c["met"], c["exp"], {n: c["exposure"][n]["e"] for n in EN.FIX4},
                                        c["cams"], design, c["R"], c["t"], model, EN.SET_ID["step9"], i)
            e = EN.est(imgs, es, c, m2)
            codes = E9.gate_codes({**c, "imgs": imgs, "e": es, "model": m2}, EN.CFG)
            per_cam = {n[:13]: dict(Counter(x for x in codes[n][0] if x not in ("backfacing", "behind", "outside",
                                                                                 "robot"))) for n in EN.FIX4}
            res["rows"].append({"variant": name, "tag": c["tag"], "outcome": EN.outcome(e.label, e.state, c["truth"]),
                                "reason": e.reason_code, "unread": dict(Counter(r for r in e.reason if r != "ok")),
                                "gate_codes": per_cam, "camera_faults": e.camera_faults})
        rows = [r for r in res["rows"] if r["variant"] == name]
        oc = Counter(r["outcome"] for r in rows)
        gc = Counter()
        for r in rows:
            for d in r["gate_codes"].values():
                gc.update(d)
        cam_gc = {n[:13]: dict(sum((Counter(r["gate_codes"][n[:13]]) for r in rows), Counter())) for n in EN.FIX4}
        res.setdefault("summary", {})[name] = {"outcomes": dict(oc), "gate_codes": dict(gc), "gate_codes_per_camera": cam_gc}
        print(name, dict(oc), dict(gc), flush=True)
    (HERE / "results_noise_rca.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
