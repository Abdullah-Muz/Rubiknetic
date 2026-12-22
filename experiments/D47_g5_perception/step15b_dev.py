"""D47 step 15b (DEVELOPMENT; UNSCORED; protocol STEP15B_PROTOCOL.md, pushed before this file): tuning-set harness.

Modes (WSL, worktree root; one process):
  OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/step15b_dev.py diag
      B2: step-14 estimator, alignment only, per camera image of the tuning set (battery view 1, seed 0): best /
      median score, exposure, floor, stickers, fault; factor variants and levels.
  ... step15b_dev.py levels <candidate|step14> [lv,lv,...]
      full estimates on the tuning set (noise_dev.run_variant) with the candidate's resolved config.
  ... step15b_dev.py battery <candidate|step14> [lv,...] [seeds]
      B5 floor battery at camera level (and the camera-swap full estimates).
Material: tuning set only (protocol B1) unless the final-check runner passes other seeds.
"""
from __future__ import annotations

import json
import resource
import sys
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_noise as EN  # noqa: E402
import noise_dev as ND  # noqa: E402
import sensor_noise as SN  # noqa: E402

E9, X, EST = EN.E9, EN.X, EN.EST
FIX4 = EN.FIX4
DIAG_VARIANTS = ("nominal", "nominal-bayer", "nominal-blur", "temporal_only")

# Protocol B3: candidates (overrides of the step-14 config), in order; results are recorded in README step 15b.
CANDIDATES = {
    "c1_opt_white": dict(align_floor_model="white", align_floor_psf_px=0.5, align_floor_kmin=0.5),
    "c2_opt_mono_rb": dict(align_floor_model="mono_rb", align_floor_psf_px=0.5, align_floor_kmin=0.5),
    "c3_opt_white_psf0": dict(align_floor_model="white", align_floor_psf_px=0.0, align_floor_kmin=0.5),
}


def pipeline_cfg(name: str):
    if name == "step14":
        return EN.CFG14
    if name in CANDIDATES:
        return replace(EN.CFG14, **CANDIDATES[name])
    raise SystemExit(f"unknown candidate {name}")


def fmt_for(sensor) -> str:
    return "BayerRG8" if sensor is not None and sensor.bayer else "RGB8"


def noise_for(level_key: str, seed: int, sensor):
    nz = EN.Noise(level_key, seed)
    nz.cfg = sensor
    nz._pat = {}
    return nz


def load():
    _, _, fixed, design, model, _ = E9.S7.S4.load()
    fk = E9.S7.FK.RobotFK()
    m2 = X.extended_gains(model, E9.GAIN_LOW)
    cases = E9.battery_cases(fk, design, model, fixed)
    return design, model, m2, cases


def view_frames(nz, c, i, design, model):
    return EN.ae_view(nz, c["met"], c["exp"], {n: c["exposure"][n]["e"] for n in FIX4}, c["cams"], design, c["R"],
                      c["t"], model, EN.SET_ID["step9"], i)


def align_rows(cfg, imgs, es, c, design, name, extra=None):
    _, infos = EST.align_cameras([imgs[n] for n in FIX4], [c["cams"][n] for n in FIX4], design, c["R"], c["t"], cfg,
                                 None, [es[n] for n in FIX4])
    out = []
    for n, info in zip(FIX4, infos):
        e = float(es[n])
        r = {"variant": name, "tag": c["tag"], "camera": n[:13], "e": round(e, 4),
             "floor_step14": round(cfg.align_min_score * e, 5), "score_best": info.get("score_best"),
             "score_median": info.get("score_median"), "n_stickers": info.get("n_stickers"), "fault": info["fault"]}
        for k in ("floor_eff", "kappa"):
            if k in info:
                r[k] = info[k]
        if extra:
            r.update(extra)
        out.append(r)
    return out


def diag(design, model, m2, cases):
    rows = []
    variants = {"none": None, "low": SN.LEVELS["low"], "pessimistic": SN.LEVELS["pessimistic"],
                **{v: ND.VARIANTS[v] for v in DIAG_VARIANTS}}
    for name, sensor in variants.items():
        level_key = name if name in ("none", "low", "pessimistic") else "nominal"
        nz = noise_for(level_key, 0, sensor)
        cfg = EST.config_for_pixel_format(EN.CFG14, fmt_for(sensor))
        for i, c in enumerate(cases):
            imgs, es, _ = view_frames(nz, c, i, design, model)
            rows += align_rows(cfg, imgs, es, c, design, name)
        f = Counter(r["fault"] for r in rows if r["variant"] == name)
        print(f"{name:16s} faults {dict(f)} rss {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB",
              flush=True)
    poor = sorted({(r["tag"], r["camera"]) for r in rows if r["fault"] == "poor_alignment"})
    table = {f"{t}|{cam}": {r["variant"]: [r["score_best"], r["floor_step14"], r["fault"]] for r in rows
                            if r["tag"] == t and r["camera"] == cam} for t, cam in poor}
    temporal_poor = sum(r["fault"] == "poor_alignment" for r in rows if r["variant"] == "temporal_only")
    return {"rows": rows, "poor_cameras": table,
            "summary": {v: dict(Counter(r["fault"] for r in rows if r["variant"] == v)) for v in variants},
            "rule_B2_temporal_only_poor_faults": temporal_poor,
            "rule_B2_try_F_NOISE": temporal_poor > 0}


def main() -> None:
    mode = sys.argv[1]
    design, model, m2, cases = load()
    t0 = time.perf_counter()
    res = {"status": "DEVELOPMENT (D47 step 15b, STEP15B_PROTOCOL.md); tuning set unless stated", "mode": mode}
    if mode == "diag":
        res.update(diag(design, model, m2, cases))
        out = HERE / "results_step15b_diag.json"
    elif mode == "levels":
        pipe = sys.argv[2]
        lvs = sys.argv[3].split(",") if len(sys.argv) > 3 else ["none", "low", "nominal", "pessimistic"]
        base = pipeline_cfg(pipe)
        res.update({"pipeline": pipe, "cfg": base.__dict__, "rows": [], "summary": {}})
        for lv in lvs:
            sensor = None if lv == "none" else SN.LEVELS[lv]
            cfg = EST.config_for_pixel_format(base, fmt_for(sensor))
            rows, summ = ND.run_variant(cases, design, model, m2, cfg, lv, sensor, level_key=lv)
            res["rows"] += rows
            res["summary"][lv] = summ
        out = HERE / f"results_step15b_dev_levels_{pipe}.json"
    else:
        raise SystemExit("mode: diag | levels")
    res["wall_s"] = round(time.perf_counter() - t0, 1)
    res["rss_mb_max"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    out.write_text(json.dumps(res, indent=1, default=str))
    print("wrote", out.name, res["wall_s"], "s", flush=True)


if __name__ == "__main__":
    main()
