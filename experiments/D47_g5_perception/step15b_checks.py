"""D47 step 15b (DEVELOPMENT; UNSCORED; protocol STEP15B_PROTOCOL.md): floor battery B5 and bump checks T6 (i)-(ii).

Both compare the step-14 config with the step-15b config (``evaluate_noise.CFG15B``) on identical inputs, each resolved
for the run's declared pixel format. No render, no MuJoCo stepping (FK only, as the existing harnesses).

  battery <levels> <seeds> [tag]   B5: the 88 step-9 battery camera images (rule N3 frames), manipulations of the
                                   noiseless render before the sensor model: M1 black (x 0, kind 5), M2 undeclared
                                   under-exposure (x 0.1, kind 6), M3 undeclared over-exposure (x 4 clipped, kind 7);
                                   M4 cyclic camera swap (camera i reads camera (i + 1) mod 4's frame as read). Camera
                                   level with ``align_cameras``; M4 also as full estimates (both configs).
  bumps <level> <seed> [sets]      T6: every ``alias_margin.jobs()`` case (sets: nominal, other, ladder, c704; default
                                   all) with both configs; at a noise level the job image gets sensor noise with key
                                   kind 9, set id 13, case = state (ladder / nominal cases share their base frame).
Run (WSL, worktree root): OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/step15b_checks.py ...
"""
from __future__ import annotations

import json
import resource
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_noise as EN  # noqa: E402

E9, X, EST = EN.E9, EN.X, EN.EST
FIX4 = EN.FIX4
MANIP = {"M1_black": (0.0, 5), "M2_under_x0.1": (0.1, 6), "M3_over_x4": (4.0, 7)}


# tuning (protocol B1, seed 0 only): D47_15B_CANDIDATE=<step15b_dev candidate> replaces CFG15B in this process
CAND = __import__("os").environ.get("D47_15B_CANDIDATE", "")
if CAND:
    import step15b_dev as DEV
    CFG15B, STEP15B = DEV.pipeline_cfg(CAND), dict(EN.STEP14, **DEV.CANDIDATES[CAND])
else:
    CFG15B, STEP15B = EN.CFG15B, EN.STEP15B


def configs(level: str):
    fmt = EN.pixel_format(level)
    return {"step14": EST.config_for_pixel_format(EN.CFG14, fmt), "step15b": EST.config_for_pixel_format(CFG15B, fmt)}


def _rss() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def battery(levels, seeds, tag: str) -> dict:
    _, _, fixed, design, model, _ = E9.S7.S4.load()
    fk = E9.S7.FK.RobotFK()
    m2 = X.extended_gains(model, E9.GAIN_LOW)
    cases = E9.battery_cases(fk, design, model, fixed)
    cam_rows, est_rows = [], []
    for lv in levels:
        for k in (seeds if lv != "none" else [0]):
            nz = EN.Noise(lv, k)
            cfgs = configs(lv)
            for i, c in enumerate(cases):
                e_r = {n: c["exposure"][n]["e"] for n in FIX4}
                imgs, es, diag = EN.ae_view(nz, c["met"], c["exp"], e_r, c["cams"], design, c["R"], c["t"], model,
                                            EN.SET_ID["step9"], i)
                variants = {}
                for mname, (fac, kind) in MANIP.items():
                    v = {}
                    for ci, n in enumerate(FIX4):
                        d = diag[n]
                        src, sc = (c["exp"][n], 1.0) if d["case"] == "reduce" else (
                            (c["met"][n], d["e_n"]) if d["case"] == "flip_reduce" else (c["met"][n], 1.0))
                        render = np.clip(src.astype(float) * sc * fac, 0, 255)
                        v[n] = nz.frame(render, EN.SET_ID["step9"], i, ci, kind)
                    variants[mname] = v
                variants["M4_swap"] = {n: imgs[FIX4[(ci + 1) % 4]] for ci, n in enumerate(FIX4)}
                for mname, v in variants.items():
                    for cname, cfg in cfgs.items():
                        _, infos = EST.align_cameras([v[n] for n in FIX4], [c["cams"][n] for n in FIX4], design,
                                                     c["R"], c["t"], cfg, None, [es[n] for n in FIX4])
                        for n, info in zip(FIX4, infos):
                            cam_rows.append({"level": lv, "seed": k, "tag": c["tag"], "camera": n[:13], "manip": mname,
                                             "config": cname, "fault": info["fault"],
                                             "score_best": info.get("score_best"), "floor_eff": info.get("floor_eff"),
                                             "kappa": info.get("kappa"), "e": float(es[n])})
                for cname, cfg in cfgs.items():
                    e = EN.est(variants["M4_swap"], es, {**c, "design": design}, m2, cfg=cfg)
                    est_rows.append({"level": lv, "seed": k, "tag": c["tag"], "config": cname,
                                     "outcome": EN.outcome(e.label, e.state, c["truth"]), "reason": e.reason_code,
                                     "camera_faults": e.camera_faults})
            print(f"battery {lv}/{k} done rss {_rss():.0f} MB", flush=True)
    summ = {}
    for lv in levels:
        for k in (seeds if lv != "none" else [0]):
            for mname in list(MANIP) + ["M4_swap"]:
                for cname in ("step14", "step15b"):
                    rr = [r for r in cam_rows if (r["level"], r["seed"], r["manip"], r["config"]) == (lv, k, mname,
                                                                                                    cname)]
                    summ[f"{lv}/{k}/{mname}/{cname}"] = {"n": len(rr), "faulted": sum(r["fault"] is not None
                                                                                      for r in rr),
                                                         "codes": dict(Counter(r["fault"] for r in rr))}
                key = {(r["tag"], r["camera"]): r["fault"] for r in cam_rows
                       if (r["level"], r["seed"], r["manip"], r["config"]) == (lv, k, mname, "step14")}
                lost = [(r["tag"], r["camera"], key[(r["tag"], r["camera"])]) for r in cam_rows
                        if (r["level"], r["seed"], r["manip"], r["config"]) == (lv, k, mname, "step15b")
                        and r["fault"] is None and key[(r["tag"], r["camera"])] is not None]
                summ[f"{lv}/{k}/{mname}/faulted_by_step14_not_step15b"] = lost
            for cname in ("step14", "step15b"):
                rr = [r for r in est_rows if (r["level"], r["seed"], r["config"]) == (lv, k, cname)]
                summ[f"{lv}/{k}/M4_swap_estimates/{cname}"] = dict(Counter(r["outcome"] for r in rr))
    hard = {"M1_black_all_faulted_step15b": all(v["faulted"] == v["n"] for kk, v in summ.items()
                                                if kk.endswith("/M1_black/step15b")),
            "M4_swap_confident_wrong_step15b": sum(r["outcome"] == "confident_wrong" for r in est_rows
                                                   if r["config"] == "step15b"),
            "M4_swap_confident_wrong_step14": sum(r["outcome"] == "confident_wrong" for r in est_rows
                                                  if r["config"] == "step14")}
    return {"tag": tag, "levels": levels, "seeds": seeds, "summary": summ, "hard": hard, "camera_rows": cam_rows,
            "estimate_rows": est_rows}


def bumps(level: str, seed: int, sets) -> dict:
    import alias_margin as AM
    from step9_tools import perturb
    from rubiknetic.perception.cube_model import place
    _, _, fixed, design, _, _ = AM.S4.load()
    z2 = np.load(AM.O / "images.npz")
    arrays = {"2": (z2["rgb"], list(z2["cameras"]))}
    for s in "56789":
        arrays[s] = np.load(AM.O / f"step{s}_images.npz")["rgb"]

    def get(src):
        if src[0] == "2":
            rgb, names = arrays["2"]
            return rgb[src[1], names.index(src[2])]
        return arrays[src[0]][src[1]]
    nz = EN.Noise(level, seed)
    cfgs = configs(level)
    frames, exact, recs = {}, {}, []
    jobs = [j for j in AM.jobs() if j["set"] in sets]
    t0 = time.perf_counter()
    for ji, job in enumerate(jobs):
        key = (job["src"], job["camera"])
        if key not in frames:
            img = get(job["src"])
            if nz.cfg is not None:
                img = nz.frame(img, 13, int(job.get("state") if job.get("state") is not None else 1000 + ji),
                               FIX4.index(job["camera"]), 9)
            frames = {key: img}                    # jobs come grouped by base frame; keep one in memory
        img = frames[key]
        R, t = np.array(job["pose"]["R"]), np.array(job["pose"]["t"])
        cam0 = fixed[job["camera"]]
        cam = perturb(cam0, **{k: (tuple(v) if isinstance(v, list) else v) for k, v in job["kw"].items()}) \
            if job.get("kw") else cam0
        rec = {k: job[k] for k in ("set", "category", "camera", "tag", "e") if k in job}
        rec.update({"state": job.get("state"), "rot_deg": job.get("rot_deg", 0.0)})
        for cname, cfg in cfgs.items():
            _, (inf,) = EST.align_cameras([img], [cam], design, R, t, cfg, None, [job["e"]])
            rec[f"{cname}_fault"] = inf["fault"]
            rec[f"shift_{cname}"] = inf["shift_px"]
            if job.get("kw"):
                ek = (key, cname)
                if ek not in exact:
                    exact[ek] = EST.align_cameras([img], [cam0], design, R, t, cfg, None, [job["e"]])[1][0]["shift_px"]
        if job.get("kw"):
            cen, nor, _, _ = place(design, R, t)
            v = cam0.pos[None] - cen
            fr = (nor * v).sum(1) / np.linalg.norm(v, axis=1) >= cfgs["step14"].cos_min
            a, _ = cam0.project(cen[fr])
            b, _ = cam.project(cen[fr])
            dm = (b - a).mean(0)
            rec["bump"] = bool(job["rot_deg"] >= 0.5 - 1e-9 or np.linalg.norm(dm) >= 5.0)
            for cname in cfgs:
                req = np.array(exact[(key, cname)]) - dm
                rec[f"comp_err_{cname}"] = round(float(np.linalg.norm(np.array(rec[f"shift_{cname}"]) - req)), 3)
        recs.append(rec)
        if len(recs) % 500 == 0:
            print(f"bumps {level}/{seed} {len(recs)}/{len(jobs)} {time.perf_counter() - t0:.0f} s rss {_rss():.0f} MB",
                  flush=True)

    def caught(r, w):
        return r[f"{w}_fault"] is not None or (r.get(f"comp_err_{w}") is not None and r[f"comp_err_{w}"] <= 2.0)
    summ = {}
    for w in cfgs:
        s = {}
        ex = [r for r in recs if r["category"] == "exact"]
        s["exact_false_faults"] = [sum(bool(r[f"{w}_fault"]) for r in ex), len(ex),
                                   dict(Counter(r[f"{w}_fault"] for r in ex if r[f"{w}_fault"]))]
        rb = [r for r in recs if r["category"].startswith("bump_rendered")]
        s["rendered_bumps_faulted"] = [sum(bool(r[f"{w}_fault"]) for r in rb), len(rb),
                                       [(r["tag"], r["camera"][:13], r[f"{w}_fault"]) for r in rb]]
        for st in ("ladder", "c704"):
            b = [r for r in recs if r["set"] == st and r.get("bump")]
            miss = [r for r in b if not caught(r, w)]
            s[f"{st}_bumps"] = {"n": len(b), "faulted": sum(bool(r[f"{w}_fault"]) for r in b), "missed": len(miss),
                                "missed_cases": [(r["tag"], r["state"], r["camera"][:13], r.get(f"comp_err_{w}"))
                                                 for r in miss][:40]}
            nb = [r for r in recs if r["set"] == st and not r.get("bump")]
            s[f"{st}_non_bump_faults"] = [sum(bool(r[f"{w}_fault"]) for r in nb), len(nb)]
        for cat in ("exact_misaligned_layer", "jitter_0.5deg_3mm"):
            rr = [r for r in recs if r["category"] == cat]
            s[f"{cat}_faults"] = [sum(bool(r[f"{w}_fault"]) for r in rr), len(rr)]
        summ[w] = s
    return {"level": level, "seed": seed, "sets": sets, "n_records": len(recs), "summary": summ, "records": recs}


def main() -> None:
    mode = sys.argv[1]
    t0 = time.perf_counter()
    if mode == "battery":
        levels, seeds = sys.argv[2].split(","), [int(x) for x in sys.argv[3].split(",")]
        tag = sys.argv[4] if len(sys.argv) > 4 else "final"
        res = battery(levels, seeds, tag)
        out = HERE / f"results_step15b_battery_{tag}{('_' + CAND) if CAND else ''}_{'-'.join(levels)}.json"
    elif mode == "bumps":
        level, seed = sys.argv[2], int(sys.argv[3])
        sets = sys.argv[4].split(",") if len(sys.argv) > 4 else ["nominal", "other", "ladder", "c704"]
        res = bumps(level, seed, sets)
        out = HERE / f"results_step15b_bumps_{level}_{seed}.json"
    else:
        raise SystemExit("mode: battery | bumps")
    res["status"] = "DEVELOPMENT (D47 step 15b, STEP15B_PROTOCOL.md B5 / T6); UNSCORED"
    res["candidate"] = STEP15B
    res["candidate_name"] = CAND or "evaluate_noise.STEP15B"
    res["wall_s"] = round(time.perf_counter() - t0, 1)
    res["rss_mb_max"] = _rss()
    out.write_text(json.dumps(res, default=str))
    print("wrote", out.name, res["wall_s"], "s", json.dumps({k: v for k, v in res.items() if k in ("hard",)}),
          flush=True)


if __name__ == "__main__":
    main()
