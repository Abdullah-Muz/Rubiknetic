"""D27 colour-state estimator (UNSCORED prototype; G5 preparation).

INPUTS (and nothing else): RGB images; the camera model (common.camera_model: pose from the rig's azimuth, elevation,
distance and look-at point; intrinsics from fovy and the image size); the cube's DESIGN (pitch, gap, sticker size,
and the six sticker material colours, FACE_RGBA of D18); the NOMINAL cube pose of the D18 layout (P-108). No
segmentation render, geom id, qpos or label is read here.

Pipeline per snapshot (frozen 2026-11-28 after development on seeds 29800-29801; see README):
  1. Geometry: every facelet's sticker frame at the nominal pose (REFINE_POSE, an image-based translation search, is
     implemented but OFF: the nominal projection is already within ~0.5 px and the search did not reliably improve
     it). Facelets facing a camera at cos(view angle) >= COS_MIN are sampled, including grazing faces.
  2. Sampling (nearest pixel): a 7 x 7 patch grid inside the sticker, shrunk per axis to stay >= EDGE_PX_MARGIN
     inside the sticker's projected parallelogram (local projection Jacobian) and to at most PATCH_FRAC; ring points
     in the black band between this sticker and its neighbours on the same face (RING_MM from the sticker centre,
     only on sides that have a neighbour and are >= RING_PX_MIN wide in the image).
  3. Sample quality (RGB only). Dark pixels: max(R, G, B) < DARK_V. A sample is ACCEPTED when at least BRIGHT_MIN of
     the patch is bright, the bright part is uniform (>= UNIFORM_MIN within CHROMA_TOL of its median chromaticity), and
     the ring is mostly dark (>= RING_DARK_MIN of ring pixels below RING_REL x the patch value or below RING_ABS): the
     cube body's black border is where it should be, while a robot part or pad covering the sticker also covers the
     border. GRAZING samples (projected half-width < GRAZING_PX) use looser uniformity/ring limits and half weight.
     Other samples are UNSURE and give no evidence. Weight = min(1, unique pixels / FOOTPRINT_FULL).
  4. Colour models. Feature = (r, g, log value): chromaticity of the patch's bright pixels (median) and their value.
     - "albedo" (default): per (camera, face) group, one light gain is fitted so that the design sticker colours
       (D18 FACE_RGBA; an ASSUMPTION standing in for a colour calibration), scaled by the gain and clipped at 1
       (sensor saturation; the top face is over-exposed), explain the group's samples; prototypes = the predicted
       colours; distance on chromaticity and log value.
     - "centres" (the task's baseline, run as an ablation): global chromaticity prototypes from the accepted CENTRE
       samples (centres are fixed and the core's orientation is the nominal layout); colours whose centre is never
       accepted (the gripped faces' centres are under the fingertips) fall back to the design chromaticity.
  5. Cost per accepted sample: w * (min(d^2, CAP) - min over colours), summed over cameras (fusion). A sample whose
     best colour costs > OUTLIER is unexplained (e.g. a grey robot part) and gives no evidence.
  6. Legality: the lowest-cost legal state (legality.resolve: nine of each colour, legal cubies, twist, flip, parity).
  7. Adaptation (EM_ITERS rounds): per (camera, face) group, prototypes move toward the samples' colours in the current
     legal state (PRIOR_N weight on the previous prototype); costs and the legal state are recomputed.
  8. Confidence: for every slot, the cheapest legal state that differs there (legality.second_best); the state margin
     is (second best - best). A facelet is UNSURE when a legal state within MARGIN_MIN of the best gives it another
     colour. The full state is REPORTED only when margin >= MARGIN_MIN; otherwise the estimator abstains.
  Temporal fusion (move_cost): evidence from an earlier snapshot can be carried through a KNOWN commanded move.
"""
from __future__ import annotations

import numpy as np

import common as C
import legality as LG

REFINE_POSE = False      # image-based translation refinement of the nominal cube pose
ALIGN_COS_MIN = 0.3
ALIGN_RANGE_MM = 4.0
COS_MIN = 0.12           # facelets seen up to ~83 deg from their normal are sampled (grazing faces are thin strips)
PATCH_FRAC = 0.6         # at most the inner 60 % of the sticker is sampled
EDGE_PX_MARGIN = 1.0     # and at least 1 px inside its projected edge
RING_MM = (8.0, 11.0)    # band radii: the black band between stickers is 6.5-12.5 mm; its centre (9.5 mm) is the
                         # groove between rounded cubie edges, where the background shows at the silhouette
DARK_V = 0.22
BRIGHT_MIN = 0.5
CHROMA_TOL = 0.05
UNIFORM_MIN = 0.85
RING_REL = 0.5           # a band pixel is dark if below half the patch's value or below RING_ABS
RING_ABS = 0.3
RING_DARK_MIN = 0.6
RING_PX_MIN = 1.0        # a ring side is used only if its inner band point is >= 1 px outside the sticker edge
FOOTPRINT_FULL = 12
GRAZING_PX = 2.5         # a sample is GRAZING when the sticker's projected half-extent is < 2.5 px along one axis;
UNIFORM_MIN_GRAZING = 0.5  # grazing samples (thin strips with mixed edge pixels) use looser tests and half weight
RING_DARK_MIN_GRAZING = 0.5
GRAZING_WEIGHT = 0.5
SIGMA = 0.02             # chromaticity spread of one colour
SIGMA_LOGV = 0.15        # log-value spread of one colour (albedo model only)
CAP = 30.0
OUTLIER = 8.0            # a sample whose best colour costs more is unexplained (e.g. a grey robot part): no evidence
COLOUR_MODEL = "albedo"  # "albedo" (design albedo x per-group light gain, clipped) or "centres" (task baseline)
EM_ITERS = 4
PRIOR_N = 1.0
MARGIN_MIN = 3.0
USE_DESIGN_PRIOR = True
DESIGN_RGB = {"U": [1, 1, 1], "D": [1, 0.85, 0], "R": [0.8, 0.05, 0.05], "L": [1, 0.45, 0],
              "F": [0, 0.6, 0.15], "B": [0, 0.25, 0.8]}          # D18 FACE_RGBA (cube design)


def chroma(rgb: np.ndarray) -> np.ndarray:
    s = rgb.sum(-1, keepdims=True) + 1e-6
    return (rgb / s)[..., :2]


def _sample(img: np.ndarray, uv: np.ndarray):
    col = np.floor(uv[..., 0]).astype(int)
    row = np.floor(uv[..., 1]).astype(int)
    inside = (col >= 0) & (col < C.W) & (row >= 0) & (row < C.H)
    col, row = np.clip(col, 0, C.W - 1), np.clip(row, 0, C.H - 1)
    return img[row, col].astype(float) / 255.0, inside, row * C.W + col


def _bilinear(v: np.ndarray, uv: np.ndarray) -> np.ndarray:
    x = np.clip(uv[..., 0] - 0.5, 0, C.W - 1.001)
    y = np.clip(uv[..., 1] - 0.5, 0, C.H - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    return ((1 - fx) * (1 - fy) * v[y0, x0] + fx * (1 - fy) * v[y0, x0 + 1]
            + (1 - fx) * fy * v[y0 + 1, x0] + fx * fy * v[y0 + 1, x0 + 1])


def refine_pose(images: np.ndarray, geom: dict, cams: list[dict]) -> tuple[np.ndarray, dict]:
    """Image-based refinement of the cube's TRANSLATION from the nominal pose (rotation kept nominal): the offset that
    maximises (mean brightness at sticker centres) - (mean brightness in the black bands between stickers) over the
    facelets seen at cos >= ALIGN_COS_MIN, by a coarse-to-fine grid search (+-ALIGN_RANGE_MM). RGB pixels only."""
    cen, nor, a1, a2 = C.facelet_frames(geom)
    hs, rr = geom["sticker_half"], RING_MM[0] * 1e-3
    vals = [img.astype(float).max(-1) / 255.0 for img in images]
    pts_in, pts_out = [], []
    for ci, cam in enumerate(cams):
        for fi, (f, p) in enumerate(C.FACELETS):
            view = cam["pos"] - cen[fi]
            if nor[fi] @ view / np.linalg.norm(view) < ALIGN_COS_MIN:
                continue
            for x, y in ((0, 0), (0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4)):
                pts_in.append((ci, cen[fi] + x * hs * a1[fi] + y * hs * a2[fi]))
            axes = [k for k in range(3) if C.FACE_NORMAL[f][k] == 0]
            for j, k in enumerate(axes):
                for sgn in (1, -1):
                    if p[k] == sgn:
                        continue
                    for tt in (-0.4, 0.0, 0.4):
                        o = [0.0, 0.0]
                        o[j], o[1 - j] = sgn * rr, tt * hs
                        pts_out.append((ci, cen[fi] + o[0] * a1[fi] + o[1] * a2[fi]))

    def score(delta: np.ndarray) -> float:
        si, so = [], []
        for ci, cam in enumerate(cams):
            Pi = np.array([p for c, p in pts_in if c == ci]).reshape(-1, 3)
            Po = np.array([p for c, p in pts_out if c == ci]).reshape(-1, 3)
            if len(Pi):
                si.append(_bilinear(vals[ci], C.project(cam, Pi + delta)[0]))
            if len(Po):
                so.append(_bilinear(vals[ci], C.project(cam, Po + delta)[0]))
        return float(np.concatenate(si).mean() - np.concatenate(so).mean())

    best = np.zeros(3)
    s0 = score(best)
    for step, n in ((ALIGN_RANGE_MM / 4, 4), (0.5, 2), (0.25, 1)):
        grid = np.arange(-n, n + 1) * step * 1e-3
        cands = [best + np.array([x, y, z]) for x in grid for y in grid for z in grid]
        sc = [score(c) for c in cands]
        best = cands[int(np.argmax(sc))]
    return best, {"offset_mm": (best * 1e3).round(2).tolist(), "score_nominal": round(s0, 4),
                  "score_refined": round(score(best), 4)}


def features(images: np.ndarray, geom: dict, cams: list[dict], offset=None) -> list[dict]:
    """Per (camera, facelet) sample features; images (n_cam, H, W, 3) uint8; offset = cube translation (m)."""
    cen, nor, a1, a2 = C.facelet_frames(geom, centre=C.CUBE_C + (0 if offset is None else offset))
    hs = geom["sticker_half"]
    u7 = np.linspace(-1.0, 1.0, 7)
    u4 = np.linspace(-1.0, 1.0, 4)
    out = []
    for ci, cam in enumerate(cams):
        img = images[ci]
        for fi, (f, p) in enumerate(C.FACELETS):
            view = cam["pos"] - cen[fi]
            cosang = float(nor[fi] @ view / np.linalg.norm(view))
            rec = {"cam": ci, "facelet": fi, "face": f, "cos": cosang, "facing": cosang >= COS_MIN}
            if not rec["facing"]:
                out.append(rec)
                continue
            # ring sides toward a neighbour on the same face: in-plane axes a1/a2 correspond to the two non-normal
            # cube axes in order; a side exists toward +/-axis if the slot coordinate there is not already +/-1
            # adaptive patch: along each in-plane axis keep the samples >= EDGE_PX_MARGIN pixels inside the sticker's
            # projected edge (grazing views shrink one axis to a few pixels)
            # local projection Jacobian (pixels per metre along a1, a2); the sticker projects to a parallelogram whose
            # centre-to-edge distance across axis k is hs * |det J| / |J e_other|
            q, _ = C.project(cam, np.array([cen[fi], cen[fi] + 1e-3 * a1[fi], cen[fi] + 1e-3 * a2[fi]]))
            J = np.column_stack([q[1] - q[0], q[2] - q[0]]) * 1e3
            detJ = abs(float(np.linalg.det(J)))
            px_per_m = [detJ / max(np.linalg.norm(J[:, 1]), 1e-9), detJ / max(np.linalg.norm(J[:, 0]), 1e-9)]
            halfs = [hs * v for v in px_per_m]
            frac = [float(np.clip(1.0 - EDGE_PX_MARGIN / max(h, 1e-6), 0.0, PATCH_FRAC)) for h in halfs]
            rec["patch_frac"] = frac
            rec["half_px"] = halfs
            rec["grazing"] = bool(min(halfs) < GRAZING_PX)
            patch_off = np.array([(x * frac[0] * hs, y * frac[1] * hs) for x in u7 for y in u7])
            axes = [k for k in range(3) if C.FACE_NORMAL[f][k] == 0]
            ring = []
            for j, k in enumerate(axes):
                for sgn in (1, -1):
                    if p[k] == sgn:
                        continue
                    # skip a side whose band is under RING_PX_MIN pixels from the sticker edge in this view
                    if (RING_MM[0] * 1e-3 - hs) * px_per_m[j] < RING_PX_MIN:
                        continue
                    for rr in np.array(RING_MM) * 1e-3:
                        for tt in u4 * frac[1 - j] * hs:
                            o = [0.0, 0.0]
                            o[j], o[1 - j] = sgn * rr, tt
                            ring.append(o)
            ring = np.array(ring).reshape(-1, 2)
            P = cen[fi] + patch_off[:, :1] * a1[fi] + patch_off[:, 1:] * a2[fi]
            R = cen[fi] + ring[:, :1] * a1[fi] + ring[:, 1:] * a2[fi]
            uvp, _ = C.project(cam, P)
            uvr, _ = C.project(cam, R)
            px, inp, pid = _sample(img, uvp)
            rx, inr, _ = _sample(img, uvr) if len(ring) else (np.zeros((0, 3)), np.zeros(0, bool), None)
            if not inp.all():
                rec["facing"] = False
                out.append(rec)
                continue
            val = px.max(-1)
            bright = val >= DARK_V
            ch = chroma(px)
            med = np.median(ch[bright], 0) if bright.any() else np.array([1 / 3, 1 / 3])
            vmed = float(np.median(val[bright])) if bright.any() else 0.0
            uniform = float((np.linalg.norm(ch[bright] - med, axis=-1) < CHROMA_TOL).mean()) if bright.any() else 0.0
            if len(ring) == 0:
                ring_dark = 1.0                          # no usable side (grazing view): the ring test is skipped
            else:
                rv = rx.max(-1)
                ring_dark = float(((rv < RING_REL * vmed) | (rv < RING_ABS))[inr].mean()) if inr.any() else 0.0
            n_pix = int(len(np.unique(pid[bright])))
            rec.update({"bright_frac": float(bright.mean()), "uniform": uniform, "ring_dark": ring_dark,
                        "chroma": med.tolist(), "value": vmed, "n_pix": n_pix, "ring_n": int(len(ring)),
                        "rgb": (np.median(px[bright], 0) if bright.any() else np.zeros(3)).tolist(),
                        "weight": float(min(1.0, n_pix / FOOTPRINT_FULL))})
            if rec["grazing"]:
                rec["weight"] *= GRAZING_WEIGHT
            rec["accepted"] = bool(rec["bright_frac"] >= BRIGHT_MIN
                                   and uniform >= (UNIFORM_MIN_GRAZING if rec["grazing"] else UNIFORM_MIN)
                                   and ring_dark >= (RING_DARK_MIN_GRAZING if rec["grazing"] else RING_DARK_MIN))
            out.append(rec)
    return out


def _feat(r: dict) -> np.ndarray:
    return np.array([r["chroma"][0], r["chroma"][1], np.log(max(r["value"], 1e-3))])


def _albedo_proto(gain: float) -> np.ndarray:
    """Predicted (r, g, log value) of the six design colours under a white light of this gain, with sensor clipping."""
    out = []
    for f in C.FACES:
        rgb = np.clip(gain * np.array(DESIGN_RGB[f], float), 0.0, 1.0)
        ch = chroma(rgb)
        out.append([ch[0], ch[1], np.log(max(rgb.max(), 1e-3))])
    return np.array(out)


def _d2(x: np.ndarray, P: np.ndarray, use_value: bool) -> np.ndarray:
    d = ((x[:2] - P[:, :2]) ** 2).sum(-1) / (2 * SIGMA ** 2)
    if use_value:
        d = d + (x[2] - P[:, 2]) ** 2 / (2 * SIGMA_LOGV ** 2)
    return d


def group_prototypes_albedo(feats: list[dict]) -> tuple[dict, dict]:
    """COLOUR_MODEL 'albedo': per (camera, face) group, the light gain that best explains the group's accepted samples
    (each sample scored against its nearest design colour, capped); prototypes = the predicted clipped colours."""
    groups, out, gains = {}, {}, {}
    for r in feats:
        if r.get("accepted"):
            groups.setdefault((r["cam"], r["face"]), []).append(r)
    grid = np.exp(np.linspace(np.log(0.15), np.log(4.0), 120))
    protos = [_albedo_proto(gn) for gn in grid]
    for key, rs in groups.items():
        X = [_feat(r) for r in rs]
        w = [r["weight"] for r in rs]
        costs = [sum(wi * min(_d2(x, P, True).min(), CAP) for x, wi in zip(X, w)) for P in protos]
        b = int(np.argmin(costs))
        gains[key] = float(grid[b])
        out[key] = protos[b]
    return out, gains


def prototypes_centres(feats: list[dict]) -> tuple[np.ndarray | None, dict]:
    """COLOUR_MODEL 'centres' (the task's baseline): global chromaticity prototypes from the accepted centre samples;
    colours whose centre is never accepted take the design chromaticity (USE_DESIGN_PRIOR) or the estimator abstains."""
    protos, info = {}, {"from_centres": [], "from_design": []}
    for k, f in enumerate(C.FACES):
        ci = C.FACELET_INDEX[(f, C.FACE_NORMAL[f])]
        s = [r for r in feats if r["facelet"] == ci and r.get("accepted")]
        if s:
            w = np.array([r["weight"] for r in s])
            protos[k] = (np.array([_feat(r) for r in s]) * w[:, None]).sum(0) / w.sum()
            info["from_centres"].append(f)
    for k in range(6):
        if k not in protos:
            if not USE_DESIGN_PRIOR:
                return None, info
            rgb = np.array(DESIGN_RGB[C.FACES[k]], float)
            protos[k] = np.array([*chroma(rgb), 0.0])
            info["from_design"].append(C.FACES[k])
    return np.array([protos[k] for k in range(6)]), info


def cost_table(feats: list[dict], P_group: dict, P_default, use_value: bool):
    """Fused (54, 6) cost; a sample whose best colour still costs > OUTLIER is unexplained and gives no evidence."""
    cost = np.zeros((54, 6))
    n_acc = np.zeros(54, int)
    for r in feats:
        if not r.get("accepted"):
            continue
        P = P_group.get((r["cam"], r["face"]), P_default)
        if P is None:
            continue
        c = np.minimum(_d2(_feat(r), P, use_value), CAP)
        r["outlier"] = bool(c.min() > OUTLIER)
        if r["outlier"]:
            continue
        cost[r["facelet"]] += r["weight"] * (c - c.min())
        n_acc[r["facelet"]] += 1
    return cost, n_acc


def adapt(feats: list[dict], P_group: dict, P_default, state: list[str]) -> dict:
    """Per (camera, face) group, move each colour's prototype toward the samples that the current legal state gives
    that colour (weight PRIOR_N on the previous prototype)."""
    groups = {}
    for r in feats:
        if r.get("accepted") and not r.get("outlier"):
            groups.setdefault((r["cam"], r["face"]), []).append(r)
    out = dict(P_group)
    for key, rs in groups.items():
        P0 = P_group.get(key, P_default)
        P = P0.copy()
        for k, col in enumerate(C.FACES):
            s = [r for r in rs if state[r["facelet"]] == col]
            if s:
                w = np.array([r["weight"] for r in s])
                X = np.array([_feat(r) for r in s])
                P[k] = ((X * w[:, None]).sum(0) + PRIOR_N * P0[k]) / (w.sum() + PRIOR_N)
        out[key] = P
    return out


def estimate(images: np.ndarray, geom: dict, cams: list[dict], colour_model: str | None = None) -> dict:
    model = colour_model or COLOUR_MODEL
    offset, pose_info = refine_pose(images, geom, cams) if REFINE_POSE else (np.zeros(3), {"offset_mm": [0, 0, 0]})
    feats = features(images, geom, cams, offset)
    if model == "albedo":
        P_group, gains = group_prototypes_albedo(feats)
        P_default, use_value = None, True
        pinfo = {"model": "albedo", "gains": {f"cam{k[0]} {k[1]}": round(v, 3) for k, v in gains.items()}}
    else:
        P_default, pinfo = prototypes_centres(feats)
        P_group, use_value = {}, False
        pinfo["model"] = "centres"
    out = {"features": feats, "prototype_info": pinfo, "colour_model": model, "pose": pose_info}
    if model == "centres" and P_default is None:
        out.update({"report": False, "reason": "no prototype for some colour", "facelets": [None] * 54,
                    "facelet_unsure": [True] * 54, "raw": None, "nearest": {}, "margin": None})
        return out
    cost, n_acc = cost_table(feats, P_group, P_default, use_value)
    raw = [C.FACES[int(np.argmin(cost[i]))] if n_acc[i] else None for i in range(54)]
    nearest = {}
    for r in feats:
        if r.get("accepted") and not r.get("outlier"):
            P = P_group.get((r["cam"], r["face"]), P_default)
            nearest[(r["cam"], r["facelet"])] = C.FACES[int(np.argmin(_d2(_feat(r), P, use_value)))]
    best = LG.resolve(cost)
    first = list(best["facelets"])
    n_it = 0
    for n_it in range(1, EM_ITERS + 1):
        P_group = adapt(feats, P_group, P_default, best["facelets"])
        cost, _ = cost_table(feats, P_group, P_default, use_value)
        nb = LG.resolve(cost)
        changed = nb["facelets"] != best["facelets"]
        best = nb
        if not changed:
            break
    out.update({"raw": raw, "nearest": nearest, "n_accepted": n_acc.tolist(), "cost": cost.tolist(),
                "facelets_before_adaptation": first, "em_iterations": n_it})
    out.update(decide(cost, best))
    return out


def decide(cost: np.ndarray, best: dict | None = None) -> dict:
    """Legal state, margin, per-facelet unsure flags and the report/abstain decision for a fused cost table."""
    best = best or LG.resolve(cost)
    alts = LG.second_best(cost, best)
    c1 = best["cost"]
    margins = [a["cost"] - c1 for a in alts]
    unsure = [False] * 54
    for a, mg in zip(alts, margins):
        if mg < MARGIN_MIN:
            for i in range(54):
                if a["facelets"][i] != best["facelets"][i]:
                    unsure[i] = True
    margin = float(min(margins))
    return {"best_cost": c1, "margin": margin, "facelets": best["facelets"], "facelet_unsure": unsure,
            "legal": best["check"]["legal"], "exact": best["exact"] and all(a["exact"] for a in alts),
            "report": bool(margin >= MARGIN_MIN),
            "reason": "" if margin >= MARGIN_MIN else f"state margin {margin:.2f} < {MARGIN_MIN}"}


def move_cost(cost: np.ndarray, move: str) -> np.ndarray:
    """Carry a cost table through a KNOWN commanded face turn (temporal fusion): the evidence for the facelet at slot
    (f, p) before the move becomes evidence for the slot the turn carries it to."""
    from rubiknetic.cube_logic import parse
    from rubiknetic.cube_logic.geometric import move_rotation
    out = cost.copy()
    for mv in parse(move):
        R = move_rotation(mv)
        n = np.array(C.FACE_NORMAL[mv.face])
        nxt = out.copy()
        for i, (f, p) in enumerate(C.FACELETS):
            if np.dot(p, n) != 1:
                continue
            p2 = tuple(int(v) for v in R @ np.array(p))
            f2 = C.NORMAL_FACE[tuple(int(v) for v in R @ np.array(C.FACE_NORMAL[f]))]
            nxt[C.FACELET_INDEX[(f2, p2)]] = out[i]
        out = nxt
    return out
