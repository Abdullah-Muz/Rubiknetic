"""D47 step 10 item 1 (UNSCORED; 2026-12-19): the alias check with a margin ("edge" mode), offline on existing images.

For every fixed-camera image on disk and every synthetic calibration error, ``estimator.align_cameras`` is run with
  OLD = the frozen step-8/9 settings (``evaluate_step8.STEP8``: step-6 gap check, fault when g < 0), and
  NEW = the same settings with ``align_alias_mode="edge"`` (``ALIAS10`` below, chosen on the development split),
and the fault codes, the applied alignment shift and the new statistic m are recorded. Alignment only (the estimator's
colour reading is not run; the occlusion mask is not part of the alignment). Reads images, calibration, commanded pose
and exposure factors only; labels are not read.

Sets (README step 10 item 1, acceptance rule A1-A4 stated before the statistic was chosen):
  nominal  the 88 step-9 battery AE-on frames, exact calibration;
  other    step-2, step-5, step-6, step-7, step-8 fixed-camera images and the 67 distinct step-9 metering frames, exact
           calibration (categories: exact / exact_misaligned_layer / jitter_0.5deg_3mm / bump_rendered_*);
  ladder   every battery image with the calibration rotated 0.25-3 deg (pan / tilt, both signs);
  c704     the 32 step-9 Part C calibration configurations x 22 states x 4 cameras (same random keys as step 9).
A synthetic error is a "bump" when its rotation is >= 0.5 deg or its predicted mean sticker shift is >= 5 px; its
required alignment shift = the plateau shift at exact calibration minus the predicted mean displacement.

Run (WSL, worktree root; shards in parallel, then merge):
  OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/alias_margin.py build k/n   (k = 0..n-1)
  OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/alias_margin.py merge n
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_step4 as S4  # noqa: E402
import evaluate_step8 as E8  # noqa: E402
from step9_tools import perturb  # noqa: E402

from rubiknetic.perception.cube_model import place  # noqa: E402
from rubiknetic.perception.estimator import align_cameras  # noqa: E402

FIX4 = ["rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "low_az30_el15"]
OLD = E8.STEP8
# Chosen 2026-12-19 on the development split (ladder on battery states 0-10, step-2..8 exact images, nominal battery;
# README step 10 item 1); not changed after the full evaluation.
ALIAS10 = dict(align_alias_mode="edge", align_alias_lambda=0.5, align_alias_margin=0.0, align_alias_ncand=8,
               align_alias_min_rel=0.25, align_alias_pitches=2.0, align_alias_max_px=40)
NEW = replace(OLD, **ALIAS10)
LADDER_DEG = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 3.0)
LADDER_AX = ((0, 1, 0), (1, 0, 0), (0, -1, 0), (-1, 0, 0))
O = HERE / "out"


def _states(p):
    return json.loads((O / p).read_text())["states"]


def jobs() -> list[dict]:
    """Every (image, calibration) case, in a fixed order."""
    out = []
    for st in _states("step9_inputs.json"):
        for n, mr in zip(st["cameras"], st["metering_rows"]):
            er = st["exposed_rows"].get(n)
            out.append({"set": "nominal", "category": "exact", "src": ("9", er if er is not None else mr),
                        "pose": st["assumed_cube_pose"], "e": st["exposure"][n]["e"], "camera": n,
                        "state": st["index"], "tag": f"B{st['index']:02d}"})
    for st, lb in zip(_states("inputs.json"), _states("labels.json")):
        cat = "jitter_0.5deg_3mm" if lb["condition"] == "all_plus_cam_jitter" else "exact"
        for n in FIX4:
            out.append({"set": "other", "category": cat, "src": ("2", st["index"], n), "pose": st["assumed_cube_pose"],
                        "e": 1.0, "camera": n, "tag": f"step2_s{st['index']}"})
    for st, lb in zip(_states("step5_inputs.json"), _states("step5_labels.json")):
        if st["set"] == "C":
            out.append({"set": "other", "category": f"bump_rendered_{lb['bump_deg']}deg", "src": ("5", st["image_rows"][0]),
                        "pose": st["assumed_cube_pose"], "e": 1.0, "camera": lb["camera"], "tag": f"step5_C{st['index']}"})
            continue
        cat = {"A": "jitter_0.5deg_3mm" if lb["condition"] == "all_plus_cam_jitter" else "exact",
               "B": "exact_misaligned_layer"}[st["set"]]
        for n, r in zip(st["cameras"], st["image_rows"]):
            out.append({"set": "other", "category": cat, "src": ("5", r), "pose": st["assumed_cube_pose"], "e": 1.0,
                        "camera": n, "tag": f"step5_{st['set']}{st['index']}"})
    for st, lb in zip(_states("step6_inputs.json"), _states("step6_labels.json")):
        if st["set"] == "G":
            out.append({"set": "other", "category": f"bump_rendered_{lb['bump_deg']}deg", "src": ("6", st["image_rows"][0]),
                        "pose": st["assumed_cube_pose"], "e": 1.0, "camera": lb["camera"], "tag": f"step6_G{st['index']}"})
            continue
        for n, r in zip(st["cameras"], st["image_rows"]):
            out.append({"set": "other", "category": "exact", "src": ("6", r), "pose": st["assumed_cube_pose"], "e": 1.0,
                        "camera": n, "tag": f"step6_F{st['index']}"})
    for st in _states("step7_inputs.json"):
        cat = "exact" if st["set"] == "F" else "exact_misaligned_layer"
        for n, r in zip(st["cameras"], st["image_rows"]):
            out.append({"set": "other", "category": cat, "src": ("7", r), "pose": st["assumed_cube_pose"], "e": 1.0,
                        "camera": n, "tag": f"step7_{st['set']}{st['index']}"})
    for st in _states("step8_inputs.json"):
        for n, r in zip(st["cameras"], st["metering_rows"]):
            out.append({"set": "other", "category": "exact", "src": ("8", r), "pose": st["assumed_cube_pose"], "e": 1.0,
                        "camera": n, "tag": f"step8_N{st['index']}_meter"})
            er = st["exposed_rows"].get(n)
            if er is not None:
                out.append({"set": "other", "category": "exact", "src": ("8", er), "pose": st["assumed_cube_pose"],
                            "e": st["exposure"][n]["e"], "camera": n, "tag": f"step8_N{st['index']}_exposed"})
    in9 = _states("step9_inputs.json")
    for st in in9:
        for n, r in zip(st["cameras"], st["metering_rows"]):
            if st["exposed_rows"].get(n) is not None:
                out.append({"set": "other", "category": "exact", "src": ("9", r), "pose": st["assumed_cube_pose"],
                            "e": 1.0, "camera": n, "tag": f"step9_B{st['index']:02d}_meter"})
    nominal_src = {(j["state"], j["camera"]): j for j in out if j["set"] == "nominal"}
    for st in in9:
        for n in FIX4:
            base = nominal_src[(st["index"], n)]
            for deg in LADDER_DEG:
                for ax in LADDER_AX:
                    out.append({**base, "set": "ladder", "category": "synthetic", "kw": dict(rot_axis=ax, rot_deg=deg),
                                "rot_deg": deg, "tag": f"rot{deg}_{ax}"})
    import evaluate_step9 as E9                       # calibration configs and random keys of step 9 Part C
    for ki, (name, fam, fn) in enumerate(E9.calib_configs(None)):
        for st in in9:
            r = np.random.default_rng([47, 9, st["index"], ki])
            kws = [fn(j, r) for j in range(len(FIX4))]
            for n, kw in zip(FIX4, kws):
                base = nominal_src[(st["index"], n)]
                rot = float(kw.get("rot_deg", 0.0)) if kw.get("rot_axis") is not None else 0.0
                out.append({**base, "set": "c704", "category": fam, "kw": kw, "rot_deg": rot, "tag": name})
    return out


def run_one(job, img, fixed, design, cache) -> dict:
    R, t = np.array(job["pose"]["R"]), np.array(job["pose"]["t"])
    cam0 = fixed[job["camera"]]
    cam = perturb(cam0, **{k: (tuple(v) if isinstance(v, list) else v) for k, v in job["kw"].items()}) \
        if job.get("kw") else cam0
    _, (io,) = align_cameras([img], [cam], design, R, t, OLD, None, [job["e"]])
    _, (inw,) = align_cameras([img], [cam], design, R, t, NEW, None, [job["e"]])
    rec = {k: job[k] for k in ("set", "category", "camera", "tag", "e") if k in job}
    rec.update({"state": job.get("state"), "rot_deg": job.get("rot_deg", 0.0),
                "old_fault": io["fault"], "old_gap": (io.get("alias") or {}).get("gap"),
                "new_fault": inw["fault"], "new_m": (inw.get("alias") or {}).get("m"),
                "new_candidates": (inw.get("alias") or {}).get("candidates"),
                "shift_old": io["shift_px"], "shift_new": inw["shift_px"]})
    if job.get("kw"):                                   # synthetic error: predicted displacement, required shift
        key = (job["state"], job["camera"])
        if key not in cache:
            cache[key] = align_cameras([img], [cam0], design, R, t, OLD, None, [job["e"]])[1][0]["shift_px"]
        cen, nor, _, _ = place(design, R, t)
        v = cam0.pos[None] - cen
        fr = (nor * v).sum(1) / np.linalg.norm(v, axis=1) >= OLD.cos_min
        a, _ = cam0.project(cen[fr])
        b, _ = cam.project(cen[fr])
        dm = (b - a).mean(0)
        req = np.array(cache[key]) - dm
        rec.update({"disp_mean_px": [round(float(x), 3) for x in dm], "required_shift": [round(float(x), 3) for x in req],
                    "bump": bool(job["rot_deg"] >= 0.5 - 1e-9 or np.linalg.norm(dm) >= 5.0)})
        for w in ("old", "new"):
            s = rec[f"shift_{w}"]
            rec[f"comp_err_{w}"] = round(float(np.linalg.norm(np.array(s) - req)), 3)
    return rec


def build(k: int, n: int) -> None:
    _, _, fixed, design, _, _ = S4.load()
    z2 = np.load(O / "images.npz")
    arrays = {"2": (z2["rgb"], list(z2["cameras"]))}
    for s in "56789":
        arrays[s] = np.load(O / f"step{s}_images.npz")["rgb"]

    def get(src):
        if src[0] == "2":
            rgb, names = arrays["2"]
            return rgb[src[1], names.index(src[2])]
        return arrays[src[0]][src[1]]
    cache, recs = {}, []
    for i, job in enumerate(jobs()):
        if i % n == k:
            recs.append(run_one(job, get(job["src"]), fixed, design, cache))
            if len(recs) % 200 == 0:
                print(k, len(recs), flush=True)
    (HERE / f"results_step10_alias_{k}of{n}.json").write_text(json.dumps(recs))
    print("done", k, len(recs), flush=True)


def caught(r, w) -> bool:
    return r[f"{w}_fault"] is not None or (r.get(f"comp_err_{w}") is not None and r[f"comp_err_{w}"] <= 2.0)


def merge(n: int) -> None:
    recs = []
    for k in range(n):
        p = HERE / f"results_step10_alias_{k}of{n}.json"
        recs += json.loads(p.read_text())
    exact = [r for r in recs if r["category"] == "exact"]
    summ = {"status": "UNSCORED DEVELOPMENT CHECK (D47 step 10 item 1): alignment only, existing images, synthetic "
                      "calibration errors; no render", "new_settings": ALIAS10, "n_records": len(recs)}
    for w in ("old", "new"):
        s = {}
        ff = [r for r in exact if r[f"{w}_fault"]]
        s["A1_exact_false_faults"] = {"n_faults": len(ff), "n_images": len(exact),
                                      "by_camera": dict(Counter(r["camera"] for r in ff)),
                                      "by_code": dict(Counter(r[f"{w}_fault"] for r in ff))}
        for cat in ("exact_misaligned_layer", "jitter_0.5deg_3mm"):
            rr = [r for r in recs if r["category"] == cat]
            s[f"{cat}_faults"] = [sum(bool(r[f"{w}_fault"]) for r in rr), len(rr)]
        rb = [r for r in recs if r["category"].startswith("bump_rendered")]
        s["A3_rendered_bumps_faulted"] = {"n": len(rb), "faulted": sum(bool(r[f"{w}_fault"]) for r in rb),
                                          "codes": [(r["tag"], r["camera"], r["category"], r[f"{w}_fault"]) for r in rb]}
        for st in ("ladder", "c704"):
            b = [r for r in recs if r["set"] == st and r.get("bump")]
            miss = [r for r in b if not caught(r, w)]
            s[f"A3_{st}_bumps"] = {"n": len(b), "faulted": sum(bool(r[f"{w}_fault"]) for r in b),
                                   "compensated": sum((not r[f"{w}_fault"]) and caught(r, w) for r in b),
                                   "missed": len(miss), "missed_by_rot_deg": dict(Counter(str(r["rot_deg"]) for r in miss)),
                                   "missed_by_camera": dict(Counter(r["camera"] for r in miss)),
                                   "missed_cases": [(r["tag"], r["state"], r["camera"], r.get("disp_mean_px"),
                                                     r.get(f"comp_err_{w}")) for r in miss][:40]}
            nb = [r for r in recs if r["set"] == st and not r.get("bump")]
            s[f"A4_{st}_non_bump_faults"] = {"n": len(nb), "faults": sum(bool(r[f"{w}_fault"]) for r in nb),
                                             "by_config": dict(Counter(r["tag"] for r in nb if r[f"{w}_fault"]))}
        summ[w] = s
    m_ex = {}
    for cam in FIX4:
        ms = [r["new_m"] for r in exact if r["camera"] == cam and r["new_m"] is not None]
        gs = [r["old_gap"] for r in exact if r["camera"] == cam and r["old_gap"] is not None]
        m_ex[cam] = {"new_m_min": round(min(ms), 3), "new_m_p05": round(float(np.percentile(ms, 5)), 3),
                     "new_m_median": round(float(np.median(ms)), 3), "n": len(ms),
                     "old_gap_min": round(min(gs), 3), "old_gap_median": round(float(np.median(gs)), 3)}
    summ["A2_margin_exact_per_camera"] = m_ex
    out = HERE / "results_step10_alias.json"
    out.write_text(json.dumps({"summary": summ, "records": recs}, default=str))
    print(json.dumps(summ, indent=1, default=str)[:12000])


if __name__ == "__main__":
    if sys.argv[1] == "build":
        k, n = (int(x) for x in sys.argv[2].split("/"))
        build(k, n)
    elif sys.argv[1] == "merge":
        merge(int(sys.argv[2]))
