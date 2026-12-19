"""D47 step 9 (UNSCORED DEVELOPMENT CHECKS, 2026-12-19): development battery, failure analysis, calibration robustness.

Nothing here is held-out evidence: the battery states come from a development seed block (34700-34739, see
``render_step9.py``), the estimator was developed on renders of the same scene, and the conditions are the development
ranges of design §6. The estimator and exposure settings are the frozen step-8 ones (``evaluate_step8.STEP8``,
``AE8``, ``GAIN_LOW``), unchanged; this file and ``render_step9.py`` were committed and pushed before the renders.

Part B (battery; needs ``render_step9.py`` output): per state the exposed frames (metering frame where e = 1) read with
  STEP8 + exposure metadata + extended gain grid (AE on: the full current pipeline), and the metering frames read with
  STEP7 (AE off: fixed design exposure), same states, paired. Identified / UNKNOWN / confident-wrong with exact
  (Clopper-Pearson) 95 % intervals, overall and per condition; wrong facelets among read facelets.
Part F (failure analysis): every UNKNOWN state of the AE-on battery plus the step-8 bright state left UNKNOWN (9
  unknowns): the state-level reason, and for every unread facelet a cause from the per-camera gate codes
  (geometry / FK occlusion mask / ring-uniformity gate / small footprint / too dark / dropped camera / clipping /
  low margin / other-class). State categories (fixed before the run): alignment flag (camera_fault, or a facelet
  readable only by a dropped camera tips the count over the cap), legality conflict (illegal_reading,
  no_legal_completion, colour_count_exceeded, centre_mismatch), completion cap (too_many_unknown) split by the
  dominant facelet cause, ambiguity (>= 2 legal completions within the cap), other. Diagnostic what-ifs (never adopted
  here; labels used only to score them): completion cap 10 / 12; faulted cameras kept; and a fusion proxy (the
  state's read set united with the read set of another battery state at a different whole-cube orientation, assuming
  readability depends on geometry, not colours, and reads are correct; legality completion with cap 8).
Part C (calibration robustness; synthetic, no render): the calibration handed to the estimator is perturbed (the
  images are unchanged, so this equals a camera that differs from its calibration): focal length +-1 %, principal
  point +-2 px, rotation +-0.5 deg (pan / tilt / roll), translation +-1 mm (camera right / up / forward), each at the
  bound on all four cameras; random combined draws within the bounds (independent per camera) and at the corners;
  and an extrapolation ladder (rotation 1 / 1.5 / 2 / 3 deg, translation 3 mm, principal point 5 px, focal 3 %).
  Measured: camera fault codes, identified / UNKNOWN / confident-wrong, wrong facelets, and the image displacement of
  the projected sticker centres (mean = absorbed by the +-7 px alignment; residual after removing the mean).

Run (WSL, worktree root): OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/evaluate_step9.py B|F|C|BFC [k/n]   (k/n: run every n-th Part C config from k;
    writes results_step9_Ckofn.json; merge with merge_c)
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_step6 as S6  # noqa: E402
import evaluate_step7 as S7  # noqa: E402
import evaluate_step8 as E8  # noqa: E402
from step9_tools import cp, perturb, upper_one_sided  # noqa: E402

from rubiknetic.perception import estimator as EST  # noqa: E402
from rubiknetic.perception import exposure as X  # noqa: E402
from rubiknetic.perception.cube_model import place  # noqa: E402
from rubiknetic.perception.facelets import CENTRE_INDICES, SLOTS, UNKNOWN, legal_completions  # noqa: E402

FIX4 = S7.FIX4
OUT = HERE / "results_step9.json"
# FROZEN 2026-12-19 before render_step9.py ran: the step-8 settings, unchanged.
STEP9 = E8.STEP8
AE9 = E8.AE8
GAIN_LOW = E8.GAIN_LOW
CAP = STEP9.max_unknown

# ---- occlusion memo keyed on the FULL camera (evaluate_step7's memo omits f / pose, which Part C perturbs) ----
_occ_orig = S7._occ_orig
_occ_cache: dict = {}


def _occ_memo(cam, parts, pts, z, margin):
    key = (cam.name, float(cam.f), float(cam.cx), float(cam.cy), tuple(np.round(cam.pos, 9)),
           tuple(np.round(cam.forward, 9)), tuple(np.round(cam.up, 9)), id(parts), float(margin),
           hashlib.sha1(np.ascontiguousarray(pts).tobytes() + np.ascontiguousarray(z).tobytes()).hexdigest())
    if key not in _occ_cache:
        if len(_occ_cache) > 20000:
            _occ_cache.clear()
        _occ_cache[key] = _occ_orig(cam, parts, pts, z, margin)
    return _occ_cache[key]


EST.OC.occluded = _occ_memo


# ------------------------------------------------------------------------------------------------ statistics
def tally_ci(per: list[dict]) -> dict:
    t = S6.tally(per)
    n, rep = t["n"], t["n"] - t["unknown"]
    read = sum(p["facelets_known"] for p in per)
    t.update({"reported": rep,
              "identified_rate": round(t["identified"] / n, 4) if n else None, "identified_ci95": cp(t["identified"], n),
              "unknown_rate": round(t["unknown"] / n, 4) if n else None, "unknown_ci95": cp(t["unknown"], n),
              "confident_wrong_ci95": cp(t["confident_wrong"], n),
              "confident_wrong_upper95_one_sided": upper_one_sided(t["confident_wrong"], n),
              "confident_wrong_per_reported_upper95": upper_one_sided(t["confident_wrong"], rep),
              "facelets_read": read, "wrong_facelets_per_read_ci95": cp(t["facelets_wrong"], read),
              "reasons": dict(Counter(p["reason_code"] for p in per if p["label"] != "KNOWN"))})
    return t


# ------------------------------------------------------------------------------------------------ battery data
def battery_cases(fk, design, model, fixed, prefix="step9"):
    z = np.load(HERE / "out" / f"{prefix}_images.npz")
    rgb = z["rgb"]
    inputs = json.loads((HERE / "out" / f"{prefix}_inputs.json").read_text())["states"]
    labels = json.loads((HERE / "out" / f"{prefix}_labels.json").read_text())["states"]
    cases = []
    for st, lb in zip(inputs, labels):
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        met = {n: rgb[r] for n, r in zip(st["cameras"], st["metering_rows"])}
        exp_rows = st["exposed_rows"]
        expd = {n: (rgb[exp_rows[n]] if exp_rows.get(n) is not None else met[n]) for n in st["cameras"]}
        cases.append({"tag": f"B{st['index']:02d}_{lb['seed']}_{lb['condition']}_{lb['orientation']}_{lb['arm_B']}",
                      "condition": lb["condition"], "orientation": lb["orientation"], "arm_B": lb["arm_B"],
                      "met": met, "exp": expd, "exposure": st["exposure"], "ae_complete": st["ae_complete"],
                      "cams": fixed, "R": R, "t": t, "parts": fk.parts(st["robot_joint_state"]),
                      "truth": lb["truth_facelets"], "design": design, "model": model})
    return cases


def ae_on(cases, model):
    m2 = X.extended_gains(model, GAIN_LOW)
    return [{**c, "imgs": c["exp"], "model": m2, "e": {n: c["exposure"][n]["e"] for n in FIX4}} for c in cases]


def ae_off(cases):
    return [{**c, "imgs": c["met"], "e": {}} for c in cases]


def run(cases, cfg, cams_override=None):
    out = []
    for c in cases:
        cams = cams_override(c) if cams_override else [c["cams"][n] for n in FIX4]
        ex = c.get("e", {})
        out.append(EST.estimate([c["imgs"][n] for n in FIX4], cams, c["design"], c["R"], c["t"], c["model"], cfg,
                                robot_parts=c["parts"], exposures=[ex.get(n, 1.0) for n in FIX4]))
    return out


def per_state(c, e):
    return {"tag": c["tag"], "condition": c["condition"], "reason_code": e.reason_code,
            "n_unknown": int(sum(f == UNKNOWN for f in e.facelets)), **S6.score(e, c["truth"])}


def part_b(cases, model, res):
    on, off = ae_on(cases, model), ae_off(cases)
    t0 = time.perf_counter()
    est_on = run(on, STEP9)
    t_on = (time.perf_counter() - t0) / max(len(on), 1)
    est_off = run(off, S7.STEP7)
    per_on = [per_state(c, e) for c, e in zip(on, est_on)]
    per_off = [per_state(c, e) for c, e in zip(off, est_off)]
    out = {"note": "DEVELOPMENT battery (seed block 34700-34739; not held-out evidence). AE on = the full current "
                   "pipeline (STEP8 + exposure metadata + extended gains) on the exposed frames; AE off = STEP7 on the "
                   "metering frames (fixed design exposure); same states, paired.",
           "estimate_s_per_state_ae_on": round(t_on, 2), "sets": {}}
    conds = sorted({c["condition"] for c in cases}, key=lambda s: ("clean", "light_shade", "bright",
                                                                   "pose_jitter").index(s))
    for name, per in (("AE_on", per_on), ("AE_off", per_off)):
        for sub in ["all", "not_bright"] + conds:
            pp = [p for p in per if sub == "all" or p["condition"] == sub or (sub == "not_bright" and p["condition"]
                                                                               != "bright")]
            if not pp:
                continue
            t = tally_ci(pp)
            out["sets"][f"{name}/{sub}"] = t
            print(f"B {name:6s} {sub:11s} n {t['n']:2d} id {t['identified']:2d} {t['identified_ci95']} unk "
                  f"{t['unknown']:2d} cw {t['confident_wrong']} (1-sided up {t['confident_wrong_upper95_one_sided']}) "
                  f"fw {t['facelets_wrong']}/{t['facelets_read']} cov {t['facelet_coverage']:.3f} {t['reasons']}",
                  flush=True)
    out["per_state_AE_on"] = per_on
    out["per_state_AE_off"] = per_off
    # paired AE on vs off (identified)
    both = sum(a["correct"] is True and b["correct"] is True for a, b in zip(per_on, per_off))
    on_only = sum(a["correct"] is True and b["correct"] is not True for a, b in zip(per_on, per_off))
    off_only = sum(a["correct"] is not True and b["correct"] is True for a, b in zip(per_on, per_off))
    out["paired_identified"] = {"both": both, "AE_on_only": on_only, "AE_off_only": off_only,
                                "neither": len(per_on) - both - on_only - off_only}
    print("B paired identified:", out["paired_identified"], flush=True)
    out["exposure"] = {c["tag"]: {n[:13]: c["exposure"][n].get("e") for n in FIX4} for c in cases}
    out["n_exposed_frames"] = int(sum(c["exposure"][n]["e"] < 1.0 for c in cases for n in FIX4))
    res["B"] = out
    return on, est_on


# ------------------------------------------------------------------------------------------------ failure analysis
GEOM = {"backfacing", "behind", "outside"}


def gate_codes(c, cfg):
    """Per camera: (code list of 54, faulted?) from the same alignment and sampling the estimator uses."""
    imgs = [c["imgs"][n] for n in FIX4]
    cams = [c["cams"][n] for n in FIX4]
    es = [c.get("e", {}).get(n, 1.0) for n in FIX4]
    al, infos = EST.align_cameras(imgs, cams, c["design"], c["R"], c["t"], cfg, c["parts"], es)
    cen, nor, a1, a2 = place(c["design"], c["R"], c["t"])
    out = {}
    for n, img, cam_al, cam0, info, e in zip(FIX4, imgs, al, cams, infos, es):
        faulted = bool(info["fault"]) or EST._image_fault(img) is not None
        cam = cam0 if faulted else cam_al
        _, _, _, code = EST._sample_camera(img, cam, c["design"], cen, nor, a1, a2, EST.exposure_cfg(cfg, e), c["parts"])
        out[n] = (code, faulted, info["fault"])
    return out


def facelet_cause(i, e, codes) -> str:
    r = e.reason[i]
    if r == "saturated_pair":
        return "clipping (saturated_pair)"
    if r == "low_margin":
        return "low_margin"
    if r == "other":
        return "other_class (dim white / non-sticker colour)"
    if r == "robot_occluded":
        return "occlusion (FK robot mask)"
    live = [codes[n][0][i] for n in FIX4 if not codes[n][1]]
    dropped = [codes[n][0][i] for n in FIX4 if codes[n][1]]
    if any(x not in GEOM for x in dropped) and all(x in GEOM for x in live):
        return "alignment flag (only a dropped camera views it)"
    if all(x in GEOM for x in live):
        return "no view (geometry: back-facing / out of frame)"
    if "dark" in live:
        return "too dark"
    if any(x in ("ring", "nonuniform") for x in live):
        return "ring / uniformity gate (unmasked occluder or fingertip edge)"
    if "small" in live:
        return "grazing (footprint < min area)"
    return "other (" + ",".join(sorted(set(live))) + ")"


def classify_state(e, causes: dict[int, str]) -> dict:
    code = e.reason_code
    n_unk = len(causes)
    by = Counter(causes.values())
    if code == "camera_fault":
        cat = "alignment flag"
    elif code in ("illegal_reading", "no_legal_completion", "colour_count_exceeded", "centre_mismatch"):
        cat = "legality conflict"
    elif code == "ambiguous":
        cat = "ambiguity (>= 2 legal completions within the cap)"
    elif code == "too_many_unknown":
        excess = n_unk - CAP
        n_drop = by.get("alignment flag (only a dropped camera views it)", 0)
        if n_drop >= excess > 0:
            cat = "alignment flag"
        else:
            cat = "completion cap"
    else:
        cat = "other"
    dominant = by.most_common(1)[0][0] if by else None
    # smallest set of cause classes whose removal brings the unknowns within the cap (greedy by size)
    need, removed = n_unk - CAP, []
    for k, v in by.most_common():
        if need <= 0:
            break
        removed.append(k)
        need -= v
    return {"category": cat, "reason_code": code, "state_reason": e.state_reason, "n_unknown": n_unk,
            "excess_over_cap": max(n_unk - CAP, 0), "facelet_causes": dict(by), "dominant_cause": dominant,
            "causes_to_remove_to_reach_cap": removed if code == "too_many_unknown" else [],
            "camera_faults": e.camera_faults}


def fusion_proxy(on, est_on, cap=CAP):
    """For each state i (any label), its read set united with the read set (by facelet index, i.e. cube-frame slot)
    of every other battery state j at a different whole-cube orientation; the union is filled with state i's TRUE
    colours (ASSUMPTION: reads are correct and readability depends on geometry, not colours) and judged by the legality
    completion with the cap. Returns per i the fraction of partners j with a unique completion."""
    known = [np.array([f != UNKNOWN for f in e.facelets]) for e in est_on]
    for k in known:
        k[list(CENTRE_INDICES)] = True
    rows = []
    for i, ci in enumerate(on):
        ok = n = 0
        for j, cj in enumerate(on):
            if j == i or cj["orientation"] == ci["orientation"]:
                continue
            u = known[i] | known[j]
            full = [ci["truth"][k] if u[k] else UNKNOWN for k in range(54)]
            nu = int((~u).sum())
            n += 1
            if nu == 0:
                ok += 1
            elif nu <= cap and len(legal_completions(full, limit=2)) == 1:
                ok += 1
        rows.append({"tag": ci["tag"], "single_instant": est_on[i].label, "partners": n,
                     "fused_identified_frac": round(ok / n, 4) if n else None})
    return rows


def part_f(on, est_on, extra, res):
    rows = []
    for c, e in list(zip(on, est_on)) + extra:
        if e.label == "KNOWN":
            continue
        codes = gate_codes(c, STEP9)
        causes = {i: facelet_cause(i, e, codes) for i in range(54) if e.facelets[i] == UNKNOWN and i not in
                  CENTRE_INDICES}
        row = {"tag": c["tag"], "condition": c["condition"], **classify_state(e, causes),
               "unknown_facelets": {str(i): [SLOTS[i], causes[i]] for i in sorted(causes)}}
        rows.append(row)
        print("F", row["tag"], row["category"], row["state_reason"], row["facelet_causes"], row["camera_faults"],
              flush=True)
    cats = Counter(r["category"] for r in rows)
    fcauses = Counter()
    for r in rows:
        fcauses.update(r["facelet_causes"])
    out = {"note": "every UNKNOWN state of the AE-on battery plus the step-8 bright state left UNKNOWN; categories and "
                   "facelet causes from the estimator's own gate codes (no label used)",
           "states": rows, "category_counts": dict(cats), "facelet_cause_counts": dict(fcauses),
           "dominant_cause_counts": dict(Counter(r["dominant_cause"] for r in rows))}
    print("F categories:", dict(cats), flush=True)
    print("F facelet causes:", dict(fcauses), flush=True)
    # ---- what-ifs (diagnostic; labels only score them; NOT adopted) ----
    wi = {}
    for name, cfg in (("cap10", replace(STEP9, max_unknown=10)), ("cap12", replace(STEP9, max_unknown=12)),
                      ("keep_faulted_cameras", replace(STEP9, drop_faulty_cameras=False))):
        ests = run(on, cfg)
        per = [per_state(c, e) for c, e in zip(on, ests)]
        t = tally_ci(per)
        wi[name] = {k: t[k] for k in ("n", "identified", "identified_ci95", "unknown", "confident_wrong",
                                      "facelets_wrong", "reasons")}
        print(f"F what-if {name:20s} id {t['identified']}/{t['n']} cw {t['confident_wrong']} fw {t['facelets_wrong']}",
              flush=True)
    fp = fusion_proxy(on, est_on)
    fr = [r["fused_identified_frac"] for r in fp if r["fused_identified_frac"] is not None]
    unk_fr = [r["fused_identified_frac"] for r in fp if r["single_instant"] != "KNOWN" and
              r["fused_identified_frac"] is not None]
    wi["fusion_proxy"] = {"per_state": fp, "mean_fused_identified_frac": round(float(np.mean(fr)), 4) if fr else None,
                          "mean_over_single_instant_unknown": round(float(np.mean(unk_fr)), 4) if unk_fr else None}
    print("F fusion proxy: mean fused identified fraction", wi["fusion_proxy"]["mean_fused_identified_frac"],
          "over single-instant UNKNOWN states", wi["fusion_proxy"]["mean_over_single_instant_unknown"], flush=True)
    out["what_if"] = wi
    res["F"] = out


def step8_unknown_extra(fk, design, model, fixed):
    """The step-8 AE-on case(s) left UNKNOWN (expected: the third bright state, 9 unknowns)."""
    cases = E8.step8_cases(fk, design, model, fixed)
    m2 = X.extended_gains(model, GAIN_LOW)
    on = [{**c, "imgs": c["exp"], "model": m2, "orientation": None,
           "e": {n: (c["exposure"][n]["e"] if c["ae_complete"] else 1.0) for n in FIX4}} for c in cases]
    ests = run(on, STEP9)
    return [(c, e) for c, e in zip(on, ests) if e.label != "KNOWN"]


# ------------------------------------------------------------------------------------------------ calibration
def displacement(c, cams_p) -> dict:
    """Image displacement of the projected front-facing sticker centres (nominal -> perturbed calibration), per
    camera: |mean shift| (absorbed by the alignment if <= 7 px) and the max residual after removing the mean."""
    cen, nor, _, _ = place(c["design"], c["R"], c["t"])
    out = {}
    for n, cp_ in zip(FIX4, cams_p):
        c0 = c["cams"][n]
        v = c0.pos[None] - cen
        front = (nor * v).sum(1) / np.linalg.norm(v, axis=1) >= STEP9.cos_min
        a, _ = c0.project(cen[front])
        b, _ = cp_.project(cen[front])
        dlt = b - a
        mu = dlt.mean(0)
        out[n] = (float(np.linalg.norm(mu)), float(np.linalg.norm(dlt - mu, axis=1).max()))
    return out


def calib_configs(rng) -> list[tuple[str, str, object]]:
    """(name, family, f(cam_index, rng) -> kwargs). Bounds from the task: f +-1 %, pp +-2 px, 0.5 deg, 1 mm."""
    cf = []
    for s in (1, -1):
        cf.append((f"f{'+' if s > 0 else '-'}1%", "bound", lambda k, r, s=s: dict(df=0.01 * s)))
    for (dx, dy) in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        cf.append((f"pp({dx:+d},{dy:+d})px", "bound", lambda k, r, dx=dx, dy=dy: dict(dpp=(dx, dy))))
    for ax, nm in (((0, 1, 0), "pan"), ((1, 0, 0), "tilt"), ((0, 0, 1), "roll")):
        for s in (1, -1):
            cf.append((f"{nm}{'+' if s > 0 else '-'}0.5deg", "bound",
                       lambda k, r, ax=ax, s=s: dict(rot_axis=ax, rot_deg=0.5 * s)))
    for ax, nm in (((1, 0, 0), "right"), ((0, 1, 0), "up"), ((0, 0, 1), "fwd")):
        for s in (1, -1):
            cf.append((f"t_{nm}{'+' if s > 0 else '-'}1mm", "bound",
                       lambda k, r, ax=ax, s=s: dict(dt_cam_mm=tuple(s * np.array(ax, float)))))

    def rand_within(k, r):
        ax = r.normal(size=3)
        tv = r.normal(size=3)
        return dict(df=float(r.uniform(-0.01, 0.01)), dpp=tuple(r.uniform(-2, 2, 2)), rot_axis=ax,
                    rot_deg=float(r.uniform(0, 0.5)), dt_cam_mm=tuple(tv / np.linalg.norm(tv) * r.uniform(0, 1)))

    def corner(k, r):
        ax = r.normal(size=3)
        tv = r.normal(size=3)
        return dict(df=0.01 * float(r.choice([-1, 1])), dpp=tuple(2.0 * r.choice([-1, 1], 2)), rot_axis=ax,
                    rot_deg=0.5, dt_cam_mm=tuple(tv / np.linalg.norm(tv)))
    for q in range(4):
        cf.append((f"combined_within_{q}", "combined", rand_within))
    for q in range(2):
        cf.append((f"combined_corner_{q}", "combined", corner))
    for deg in (1.0, 1.5, 2.0, 3.0):
        cf.append((f"rot{deg}deg_randaxis", "extrapolation",
                   lambda k, r, deg=deg: dict(rot_axis=r.normal(size=3), rot_deg=deg)))
    cf.append(("t3mm_randdir", "extrapolation", lambda k, r: dict(dt_cam_mm=tuple(
        (lambda v: v / np.linalg.norm(v) * 3.0)(r.normal(size=3))))))
    cf.append(("pp5px_randdir", "extrapolation", lambda k, r: dict(dpp=tuple(
        (lambda a: (5 * np.cos(a), 5 * np.sin(a)))(r.uniform(0, 2 * np.pi))))))
    cf.append(("f+3%", "extrapolation", lambda k, r: dict(df=0.03)))
    cf.append(("f-3%", "extrapolation", lambda k, r: dict(df=-0.03)))
    return cf


def part_c(on, est_on, res, shard=(0, 1)):
    base = [per_state(c, e) for c, e in zip(on, est_on)]
    base_state = [e.state for e in est_on]
    configs = calib_configs(None)
    out = {"note": "calibration handed to the estimator perturbed; images unchanged; all four cameras perturbed in "
                   "every config (random draws independent per camera, rng default_rng([47, 9, state, config]); no new integer seed)",
           "baseline": tally_ci(base), "configs": {}}
    t0 = time.perf_counter()
    for ki, (name, fam, fn) in enumerate(configs):
        if ki % shard[1] != shard[0]:            # execution sharding only; config list and rng keys unchanged
            continue
        per, faults, disp, changed = [], Counter(), [], 0
        for si, c in enumerate(on):
            r = np.random.default_rng([47, 9, si, ki])
            cams_p = [perturb(c["cams"][n], **fn(j, r)) for j, n in enumerate(FIX4)]
            e = run([c], STEP9, cams_override=lambda _c, cp_=cams_p: cp_)[0]
            p = per_state(c, e)
            per.append(p)
            faults.update(e.camera_faults.values())
            d = displacement(c, cams_p)
            disp.extend(d.values())
            changed += int(e.label == "KNOWN" and e.state != base_state[si])
        t = tally_ci(per)
        sh = np.array([x[0] for x in disp])
        rs = np.array([x[1] for x in disp])
        out["configs"][name] = {"family": fam, **{k: t[k] for k in ("n", "identified", "identified_ci95", "unknown",
                                                                    "confident_wrong", "facelets_wrong", "reasons")},
                                "identified_delta_vs_baseline": t["identified"] - out["baseline"]["identified"],
                                "camera_faults": dict(faults), "n_camera_images": 4 * len(on),
                                "known_state_changed": changed,
                                "mean_shift_px": {"median": round(float(np.median(sh)), 2),
                                                  "max": round(float(sh.max()), 2)},
                                "residual_px_max": round(float(rs.max()), 2),
                                "per_state": [{k: p[k] for k in ("tag", "label", "reason_code", "facelets_wrong",
                                                                 "camera_faults")} for p in per]}
        print(f"C {name:22s} {fam:13s} id {t['identified']:2d}/{t['n']} (d {t['identified'] - out['baseline']['identified']:+d}) "
              f"cw {t['confident_wrong']} fw {t['facelets_wrong']} faults {dict(faults)} shift med/max "
              f"{np.median(sh):.2f}/{sh.max():.2f} px resid max {rs.max():.2f} px  [{time.perf_counter() - t0:.0f} s]",
              flush=True)
    res["C"] = out


def merge_c(n: int) -> None:
    """Merge the Part C shard files into results_step9.json (configs in the frozen order)."""
    res = json.loads(OUT.read_text())
    shards = [json.loads((HERE / f"results_step9_C{k}of{n}.json").read_text())["C"] for k in range(n)]
    order = [name for name, _, _ in calib_configs(None)]
    allc = {k: v for s in shards for k, v in s["configs"].items()}
    res["C"] = {"note": shards[0]["note"], "baseline": shards[0]["baseline"],
                "configs": {k: allc[k] for k in order if k in allc}}
    OUT.write_text(json.dumps(res, indent=1, default=str))


# ------------------------------------------------------------------------------------------------ main
def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "B"
    shard = tuple(int(x) for x in sys.argv[2].split("/")) if len(sys.argv) > 2 else (0, 1)
    out_path = OUT if shard == (0, 1) else HERE / f"results_step9_C{shard[0]}of{shard[1]}.json"
    t0 = time.perf_counter()
    res = json.loads(out_path.read_text()) if out_path.exists() else {}
    res["status"] = "UNSCORED DEVELOPMENT CHECK (D47 step 9); development seed block 34700-34739; not held-out"
    res["settings"] = {"estimator": "evaluate_step8.STEP8 (= evaluate_step7.STEP7)", "exposure": AE9.__dict__,
                       "gain_low": GAIN_LOW, "completion_cap": CAP}
    _, _, fixed, design, model, _ = S7.S4.load()
    fk = S7.FK.RobotFK()
    cases = battery_cases(fk, design, model, fixed)
    on, est_on = part_b(cases, model, res) if "B" in which else (ae_on(cases, model), None)
    if est_on is None and ("F" in which or "C" in which):
        est_on = run(on, STEP9)
    if "F" in which:
        part_f(on, est_on, step8_unknown_extra(fk, design, model, fixed), res)
    if "C" in which:
        part_c(on, est_on, res, shard)
    res[f"wall_s_last_run_{which}"] = round(time.perf_counter() - t0, 1)
    out_path.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "merge_c":
        merge_c(int(sys.argv[2]))
    else:
        main()
