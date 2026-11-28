"""D27 step 3 (UNSCORED): run the estimator on the rendered images and score it against the simulator labels.

The estimator (estimator.estimate) gets only images/seed_<s>.npz (RGB) and the camera/cube models. This script then
opens labels/seed_<s>.json (simulator truth) to score. Development seeds 29800-29801 (the method and thresholds were
set while looking at them); held-out seeds are all others. Writes results.json (or --out).
Usage (WSL, repo root): python experiments/D27_colour_reader/evaluate.py [--seeds 29800-29809] [--dev]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402
import estimator as E  # noqa: E402
import legality as LG  # noqa: E402

DEV_SEEDS = (29800, 29801)     # development (thresholds set while looking at these); all others held out
ORACLE_VIS = 0.8
VIS_OCCLUDED = 0.5        # label: a (camera, facelet) sample is occluded when < 50 % of its sticker pixels show


def binom_upper(k: int, n: int, conf: float = 0.95) -> float:
    """Exact (Clopper-Pearson) one-sided upper bound on a rate after k events in n trials."""
    from scipy.stats import beta
    return 1.0 if k >= n else float(beta.ppf(conf, k + 1, n - k))


def oracle(truth: list[str], vis: list) -> dict:
    """Placement bound (labels only): a facelet is VISIBLE if some camera shows >= ORACLE_VIS of its sticker pixels
    (and >= 20 pixels without the robots). With perfect colour on visible facelets and no evidence elsewhere, is the
    legal state unique (margin > 0), and which facelets stay ambiguous?"""
    V = [any(nwo >= 20 and nw / nwo >= ORACLE_VIS for nw, nwo in (vis[c][i] for c in range(len(vis))))
         for i in range(54)]
    cost = np.zeros((54, 6))
    for i in range(54):
        if V[i]:
            cost[i] = 10.0
            cost[i, LG.COL[truth[i]]] = 0.0
    best = LG.resolve(cost)
    alts = LG.second_best(cost, best)
    amb = set()
    for a in alts:
        if a["cost"] - best["cost"] < 1e-9:
            amb |= {i for i in range(54) if a["facelets"][i] != best["facelets"][i]}
    return {"visible": V, "n_visible": int(sum(V)), "identifiable": bool(min(a["cost"] for a in alts) > best["cost"]),
            "ambiguous_facelets": sorted(amb)}


def score_snapshot(est: dict, truth: list[str], vis: list) -> dict:
    t = truth
    fac = est["facelets"]
    rep = est["report"]
    unsure = est["facelet_unsure"]
    correct = [fac[i] == t[i] for i in range(54)]
    reported_f = [not unsure[i] for i in range(54)]   # facelet-level reporting, independent of the state decision
    s = {"report": rep, "reason": est.get("reason", ""), "margin": est.get("margin"),
         "state_correct": bool(all(correct)), "confident_wrong": bool(rep and not all(correct)),
         "n_wrong_best_legal": int(54 - sum(correct)),
         "facelet_correct": correct, "facelet_reported": reported_f,
         "raw": est.get("raw"), "prototype_info": est["prototype_info"], "exact": est.get("exact")}
    # sample-level audit against the segmentation labels (labels only)
    acc_ok = acc_occ = acc_n = rej_vis = rej_n = acc_outlier = 0
    for r in est["features"]:
        if not r.get("facing") or "accepted" not in r:
            continue
        n_with, n_without = vis[r["cam"]][r["facelet"]]
        vf = n_with / n_without if n_without else 0.0
        if r["accepted"]:
            acc_n += 1
            acc_occ += vf < VIS_OCCLUDED
            nk = est.get("nearest", {}).get((r["cam"], r["facelet"]))
            acc_ok += nk == t[r["facelet"]]
            acc_outlier += bool(r.get("outlier"))
        else:
            rej_n += 1
            rej_vis += vf >= 0.95
    s["oracle"] = oracle(t, vis)
    s["samples"] = {"accepted": acc_n, "accepted_unexplained": acc_outlier, "accepted_nearest_correct": acc_ok,
                    "accepted_but_occluded": acc_occ,
                    "rejected": rej_n, "rejected_but_fully_visible": rej_vis}
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="29800-29809")
    ap.add_argument("--dev", action="store_true", help="print per-sample diagnostics for the first seed")
    ap.add_argument("--colour-model", default=None, choices=["albedo", "centres"],
                    help="ablation: override estimator.COLOUR_MODEL; results go to results_<model>.json")
    ap.add_argument("--refine-pose", action="store_true",
                    help="POST-HOC variant: estimator.REFINE_POSE = True (decided after seeing held-out failures)")
    ap.add_argument("--out", default="results.json")
    a = ap.parse_args()
    if a.colour_model:
        E.COLOUR_MODEL = a.colour_model
    if a.refine_pose:
        E.REFINE_POSE = True
    lo, hi = (int(x) for x in a.seeds.split("-"))
    geom = C.cube_geometry()
    cams = [C.camera_model(az, el) for az, el in C.CAMERAS]
    rows = []
    for seed in range(lo, hi + 1):
        fi_ = HERE / "images" / f"seed_{seed}.npz"
        if not fi_.exists():
            continue
        z = np.load(fi_)
        rgb, snaps = z["rgb"], [str(s) for s in z["snapshots"]]
        est_all = []
        for si, name in enumerate(snaps):                   # estimation: images only
            t0 = time.perf_counter()
            est = E.estimate(rgb[si], geom, cams)
            est["runtime_s"] = time.perf_counter() - t0
            est_all.append(est)
        if snaps == ["t0", "approach", "after_U"] and est_all[0].get("cost") is not None:
            # temporal fusion: t0 and approach evidence carried through the commanded U move, plus after_U's
            fc = (E.move_cost(np.array(est_all[0]["cost"]) + np.array(est_all[1]["cost"]), "U")
                  + np.array(est_all[2]["cost"]))
            fused = {"features": [], "prototype_info": {"model": "fused t0+approach->U + after_U"},
                     "raw": None, "runtime_s": 0.0}
            fused.update(E.decide(fc))
            est_all.append(fused)
            snaps = snaps + ["fused_after_U"]
        lab = json.loads((HERE / "labels" / f"seed_{seed}.json").read_text())   # scoring: labels
        for si, name in enumerate(snaps):
            sn = lab["snapshots"][min(si, 2)]
            assert sn["name"] == name.replace("fused_", "")
            s = score_snapshot(est_all[si], sn["truth"], sn["sticker_pixels_with_without_robots"])
            s.update({"seed": seed, "snapshot": name, "dev": seed in DEV_SEEDS, "runtime_s": est_all[si]["runtime_s"],
                      "truth": sn["truth"], "estimate": est_all[si]["facelets"]})
            rows.append(s)
            print(seed, name, "report" if s["report"] else "ABSTAIN", "correct" if s["state_correct"] else
                  f"{s['n_wrong_best_legal']} wrong", f"margin {s['margin']}", s["samples"],
                  s["prototype_info"], f"{s['runtime_s']:.1f} s", flush=True)
            if a.dev and seed == lo:
                for r in est_all[si]["features"]:
                    if not r.get("facing") or "accepted" not in r:
                        continue
                    nw, nwo = sn["sticker_pixels_with_without_robots"][r["cam"]][r["facelet"]]
                    print(f"  cam{r['cam']} {C.FACELETS[r['facelet']]} truth {sn['truth'][r['facelet']]} "
                          f"acc {int(r['accepted'])} vis {nw}/{nwo} cos {r['cos']:.2f} bright {r['bright_frac']:.2f} n {r['n_pix']} "
                          f"uni {r['uniform']:.2f} ring {r['ring_dark']:.2f} ch {np.round(r['chroma'], 3)} "
                          f"v {r['value']:.2f}")
    summarise(rows, a.out)


def summarise(rows: list[dict], out: str = "results.json") -> None:
    def agg(sel: list[dict]) -> dict:
        if not sel:
            return {}
        n = len(sel)
        rep = sum(r["report"] for r in sel)
        cw = sum(r["confident_wrong"] for r in sel)
        corr_rep = sum(r["report"] and r["state_correct"] for r in sel)
        f_rep = sum(sum(r["facelet_reported"]) for r in sel)
        f_rep_ok = sum(sum(c and p for c, p in zip(r["facelet_correct"], r["facelet_reported"])) for r in sel)
        f_all_ok = sum(sum(r["facelet_correct"]) for r in sel)
        raw_obs = sum(sum(x is not None for x in r["raw"]) for r in sel if r["raw"])
        raw_ok = sum(sum(x == t for x, t in zip(r["raw"], r["truth"]) if x is not None) for r in sel if r["raw"])
        smp = {k: sum(r["samples"][k] for r in sel) for k in sel[0]["samples"]}
        orc = {"states_identifiable_from_visible_facelets": sum(r["oracle"]["identifiable"] for r in sel),
               "mean_visible_facelets": float(np.mean([r["oracle"]["n_visible"] for r in sel])),
               "mean_ambiguous_facelets": float(np.mean([len(r["oracle"]["ambiguous_facelets"]) for r in sel]))}
        by_face = {}
        for f in C.FACES:
            idx = [i for i, (ff, _) in enumerate(C.FACELETS) if ff == f]
            nf = n * 9
            by_face[f] = {
                "where_at_t0": C.FACE_WORLD[f],
                "best_legal_accuracy": sum(r["facelet_correct"][i] for r in sel for i in idx) / nf,
                "raw_coverage": sum(r["raw"][i] is not None for r in sel if r["raw"] for i in idx) / nf,
                "raw_accuracy_on_observed": (sum(r["raw"][i] == r["truth"][i] for r in sel if r["raw"] for i in idx
                                                 if r["raw"][i] is not None)
                                             / max(1, sum(r["raw"][i] is not None for r in sel if r["raw"]
                                                          for i in idx))),
                "facelet_unsure_or_abstained": 1 - sum(r["facelet_reported"][i] for r in sel for i in idx) / nf,
                "oracle_visible": sum(r["oracle"]["visible"][i] for r in sel for i in idx) / nf}
        return {"n_states": n, "states_reported": rep, "state_abstention_rate": 1 - rep / n,
                "states_reported_correct": corr_rep, "confident_wrong_states": cw,
                "confident_wrong_rate": cw / n,
                "confident_wrong_rate_upper95_given_reported": binom_upper(cw, rep) if rep else None,
                "best_legal_state_correct_ignoring_abstention": sum(r["state_correct"] for r in sel) / n,
                "facelet_accuracy_reported": f_rep_ok / f_rep if f_rep else None,
                "facelet_abstention_rate": 1 - f_rep / (54 * n),
                "facelet_accuracy_best_legal_all": f_all_ok / (54 * n),
                "raw_facelet_coverage": raw_obs / (54 * n), "raw_facelet_accuracy_on_observed": raw_ok / max(1, raw_obs),
                "samples": smp, "oracle_placement_bound": orc, "by_face": by_face,
                "runtime_s_mean": float(np.mean([r["runtime_s"] for r in sel]))}

    res = {"study": "D27 colour reader (UNSCORED, G5 preparation)", "cameras_az_el": C.CAMERAS,
           "image": [C.W, C.H], "dev_seeds": list(DEV_SEEDS),
           "thresholds": {k: getattr(E, k) for k in ("COS_MIN", "PATCH_FRAC", "RING_MM", "DARK_V", "BRIGHT_MIN",
                                                    "CHROMA_TOL", "UNIFORM_MIN", "RING_REL", "RING_ABS", "RING_DARK_MIN",
                                                    "RING_PX_MIN", "FOOTPRINT_FULL", "GRAZING_PX", "UNIFORM_MIN_GRAZING",
                                                    "RING_DARK_MIN_GRAZING", "GRAZING_WEIGHT", "REFINE_POSE", "EDGE_PX_MARGIN", "SIGMA", "SIGMA_LOGV", "CAP", "OUTLIER",
                                                    "EM_ITERS", "PRIOR_N", "COLOUR_MODEL",
                                                    "MARGIN_MIN", "USE_DESIGN_PRIOR")},
           "all_single_snapshots": agg([r for r in rows if not r["snapshot"].startswith("fused")]),
           "held_out": agg([r for r in rows if not r["dev"] and not r["snapshot"].startswith("fused")]),
           "by_snapshot_held_out": {s: agg([r for r in rows if r["snapshot"] == s and not r["dev"]])
                                    for s in sorted({r["snapshot"] for r in rows})},
           "per_state": [{k: r[k] for k in ("seed", "snapshot", "dev", "report", "reason", "margin", "state_correct",
                                            "confident_wrong", "n_wrong_best_legal", "prototype_info", "samples",
                                            "oracle",
                                            "exact", "runtime_s")}
                         | {"wrong_facelets": [f"{C.FACELETS[i][0]}{C.FACELETS[i][1]}: est {r['estimate'][i]} "
                                               f"truth {r['truth'][i]}" for i in range(54)
                                               if not r["facelet_correct"][i]]}
                         for r in rows]}
    (HERE / out).write_text(json.dumps(res, indent=1))
    h = res["held_out"] or res["all_single_snapshots"]
    print(json.dumps({k: v for k, v in h.items() if k not in ("by_face",)}, indent=1))
    print(json.dumps(h.get("by_face"), indent=1))


if __name__ == "__main__":
    main()
