"""Post-turn hypothesis test (G5 design §4.4; UNSCORED prototype, D47 step 4, 2026-12-19). numpy + cube_logic only.

After a commanded face turn X, the supervisor holds a KNOWN pre-turn belief (a legal 54-letter state). Every outcome
hypothesis h in {none} + the 18 outer-face moves (X itself, X2 / X' for over- or under-rotation by a quarter, and the
15 wrong-layer moves) predicts the post-turn facelets through the independent oracle: the belief is assembled into a
``cube_logic.GeometricCube`` (``facelets.to_geometric``), ``GeometricCube.apply`` turns it, and ``facelets.
from_geometric`` reads it back. The post-turn camera observation (an ``estimator.Estimate``) scores each hypothesis:

  score(h) = sum over facelets i with accepted samples of max(L_i[pred_h(i)] - max_k L_i[k], -cap)

where L_i is the fused per-facelet log-likelihood. A hypothesis consistent with every reading scores 0. Hypotheses
that predict the same 54 facelets are merged (they cannot be told apart and lead to the same state).

Decision (never a guess):
  * NO_BELIEF            pre-turn belief missing / not legal                                  -> UNKNOWN
  * CAMERA_FAULT         observation has no accepted samples                                  -> UNKNOWN
  * POSE_MISMATCH        a confident centre facelet contradicts the assumed cube pose (slip, a two-layer turn that
                         moved the core, or a wrong whole-cube rotation)                       -> UNKNOWN
  * MISALIGNED           an optional layer-alignment check (``layer_alignment``) found a layer off the lattice
                                                                                              -> UNKNOWN
  * INCONSISTENT         the best hypothesis is contradicted by a confident facelet, or the observation's own KNOWN
                         state differs from it (belief wrong, misread, or an outcome outside the set) -> UNKNOWN
  * UNDECIDED            best hypothesis does not beat every other by >= tau_h, or fewer than min_support confident
                         facelets favour it over some alternative                              -> UNKNOWN (REOBSERVE)
  * ACCEPT               best hypothesis predicts the commanded move's state                   -> KNOWN post-turn state
  * FAULT_DETECTED       best hypothesis is a different outcome                                -> KNOWN state of that outcome
                         (tier 1: SAFE_STOP with that state; tier 2 could RETRY / REPLAN from it)

The test reads only its inputs (belief string, commanded move, observation arrays, optional images and calibrated
cameras for the alignment check). It never reads simulator state.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from rubiknetic.cube_logic import ALL_MOVES, Move, parse
from rubiknetic.cube_logic.geometric import move_rotation
from rubiknetic.cube_logic.notation import FACE_NORMAL

from .cube_model import CubeDesign
from .facelets import SLOTS, from_geometric, to_geometric, validate

NONE = "none"
HYPOTHESES: tuple[str, ...] = (NONE,) + tuple(str(m) for m in ALL_MOVES)
KNOWN_LABEL, UNKNOWN_LABEL = "KNOWN", "UNKNOWN"


@dataclass(frozen=True)
class HypothesisConfig:
    cap: float = 30.0          # per-facelet deficit cap (one confident misread cannot outweigh several facelets)
    tau_h: float = 12.0        # winner must beat every other distinct hypothesis by this score margin
    min_support: int = 2       # ... and be favoured by >= this many confident facelets against each alternative
    tau_facelet: float = 4.0   # confident facelet = estimator reason "ok" (margin >= estimator tau_facelet)


@dataclass
class TurnCheck:
    decision: str
    commanded: str
    label: str
    state: str | None
    winner: str | None = None             # hypothesis name(s) of the winning prediction ("U" or "U|...")
    runner_up: str | None = None
    margin: float = 0.0
    min_support: int = 0
    contradictions: list[int] = field(default_factory=list)
    scores: dict = field(default_factory=dict)
    detail: str = ""

    def summary(self) -> dict:
        return {"decision": self.decision, "commanded": self.commanded, "label": self.label, "state": self.state,
                "winner": self.winner, "runner_up": self.runner_up, "margin": round(float(self.margin), 2),
                "min_support": self.min_support, "contradictions": self.contradictions, "detail": self.detail}


def _move(m) -> Move | None:
    if m is None or m == NONE:
        return None
    if isinstance(m, Move):
        return m
    mv = parse(m)
    if len(mv) != 1:
        raise ValueError(f"expected one move, got {m!r}")
    return mv[0]


def predict_after(state: str, move) -> str:
    """Facelets after ``move`` (Move, notation string, or None / "none") from a legal 54-letter state, through the
    independent oracle (``GeometricCube.apply``)."""
    g, problems = to_geometric(state)
    if g is None:
        raise ValueError(f"belief is not an assembled cube: {problems[:2]}")
    mv = _move(move)
    return "".join(from_geometric(g if mv is None else g.apply(mv)))


def facelet_permutation(move) -> np.ndarray:
    """perm such that after ``move`` facelet i shows what facelet perm[i] showed before (from cube_logic's layer
    rotation; used only as a cross-check of ``predict_after`` in the tests)."""
    mv = _move(move)
    perm = np.arange(54)
    if mv is None:
        return perm
    n = np.array(FACE_NORMAL[mv.face])
    r = move_rotation(mv)
    index = {(f, p): i for i, (f, p) in enumerate(SLOTS)}
    normal_face = {v: k for k, v in FACE_NORMAL.items()}
    for j, (f, p) in enumerate(SLOTS):
        if np.dot(p, n) != 1:
            continue
        p2 = tuple(int(v) for v in r @ np.array(p))
        f2 = normal_face[tuple(int(v) for v in r @ np.array(FACE_NORMAL[f]))]
        perm[index[(f2, p2)]] = j
    return perm


@lru_cache(maxsize=256)
def hypothesis_predictions(belief: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Distinct predicted post-turn states of a legal belief, each with the hypothesis names that predict it
    (oracle route ``predict_after``; cached per belief string)."""
    preds: dict[str, list[str]] = {}
    for h in HYPOTHESES:
        preds.setdefault(predict_after(belief, h), []).append(h)
    return tuple((s, tuple(hs)) for s, hs in preds.items())


def post_turn_test(belief: str | None, commanded, observation, cfg: HypothesisConfig = HypothesisConfig(),
                   alignment: dict | None = None) -> TurnCheck:
    """Accept / detect / abstain for a commanded turn from the pre-turn belief and a post-turn ``Estimate``."""
    cmd = str(_move(commanded) or NONE)
    if belief is None or len(belief) != 54 or not validate(belief).legal:
        return TurnCheck("NO_BELIEF", cmd, UNKNOWN_LABEL, None, detail="pre-turn belief missing or not legal")
    L = observation.loglik
    n_acc = np.asarray(observation.n_samples)
    if L is None or n_acc.sum() == 0:
        return TurnCheck("CAMERA_FAULT", cmd, UNKNOWN_LABEL, None, detail="no accepted samples")
    if observation.reason_code == "centre_mismatch":
        return TurnCheck("POSE_MISMATCH", cmd, UNKNOWN_LABEL, None, detail="; ".join(observation.problems[:3]))
    if alignment is not None and alignment.get("misaligned"):
        return TurnCheck("MISALIGNED", cmd, UNKNOWN_LABEL, None, detail=str(alignment.get("faces")))

    names = list(_names_of(observation))
    col = {c: k for k, c in enumerate(names)}
    read = n_acc > 0
    deficit = np.where(read[:, None], np.maximum(L - L.max(1, keepdims=True), -cfg.cap), 0.0)
    confident = np.array([r == "ok" for r in observation.reason])
    obs_letters = list(observation.facelets)

    preds = {s: list(hs) for s, hs in hypothesis_predictions(belief)}
    states = list(preds)
    idx = np.array([[col[c] for c in s] for s in states])             # (n_states, 54)
    scores = deficit[np.arange(54)[None], idx].sum(1)
    order = np.argsort(-scores)
    w = int(order[0])
    pw = states[w]
    wname = "|".join(preds[pw])
    score_map = {"|".join(preds[s]): round(float(sc), 2) for s, sc in zip(states, scores)}
    contra = [i for i in range(54) if confident[i] and obs_letters[i] != pw[i]]
    if contra:
        return TurnCheck("INCONSISTENT", cmd, UNKNOWN_LABEL, None, wname, None, 0.0, 0, contra, score_map,
                         "best hypothesis contradicted by confident facelets")
    margins, supports = [], []
    for k in order[1:]:
        g = states[int(k)]
        margins.append(float(scores[w] - scores[int(k)]))
        supports.append(sum(1 for i in range(54) if confident[i] and pw[i] != g[i] and obs_letters[i] == pw[i]))
    margin, support = min(margins), min(supports)
    runner = "|".join(preds[states[int(order[1])]])
    if margin < cfg.tau_h or support < cfg.min_support:
        return TurnCheck("UNDECIDED", cmd, UNKNOWN_LABEL, None, wname, runner, margin, support, [], score_map,
                         "visible facelets do not separate the hypotheses")
    if observation.label == KNOWN_LABEL and observation.state != pw:
        return TurnCheck("INCONSISTENT", cmd, UNKNOWN_LABEL, None, wname, runner, margin, support, [], score_map,
                         "observation's own KNOWN state differs from the best hypothesis")
    decision = "ACCEPT" if cmd in preds[pw] else "FAULT_DETECTED"
    return TurnCheck(decision, cmd, KNOWN_LABEL, pw, wname, runner, margin, support, [], score_map)


def _names_of(observation) -> tuple[str, ...]:
    """Class order of ``observation.loglik`` columns. The estimator uses the colour model's names; the D47 scheme is
    URFDLB. Stored on the observation if present."""
    return tuple(getattr(observation, "class_names", None) or "URFDLB")


# ---- misaligned layer: RGB-only alignment of one layer's stickers over a range of layer angles -------------------
def layer_alignment(images, cams, design: CubeDesign, R, t, faces=("U", "R", "F", "D", "L", "B"),
                    max_deg: float = 45.0, step_deg: float = 1.5, cos_min: float = 0.2, min_stickers: int = 4,
                    plateau: float = 0.15, min_offset_deg: float = 6.0, min_gain: float = 0.03) -> dict:
    """For each face (cube frame), rotate that layer's stickers (positions with p . n = 1, the face's own stickers
    included) by angle a about the face normal through the cube centre and score the sticker/border alignment summed
    over cameras (``estimator.shift_scores`` terms at zero shift). The angle estimate is the centroid of the score
    plateau. A layer is flagged misaligned when |angle| >= min_offset_deg and the score gain over angle 0 is >=
    min_gain. Cameras should already carry their image-shift alignment (``estimator.align_cameras``).

    Returns {"faces": {face: {"angle_deg", "gain", "score0", "best", "n"}}, "misaligned": [faces]}."""
    from .estimator import _grid_points                        # local import: shared grid definition
    cen0, nor0, a10, a20 = design.facelet_frames()
    R = np.asarray(R, float)
    t = np.asarray(t, float)
    angles = np.arange(-max_deg, max_deg + 1e-9, step_deg)
    out, flagged = {}, []
    for f in faces:
        n = np.array(FACE_NORMAL[f], float)
        layer = np.array([np.dot(p, n) == 1 for _, p in SLOTS])
        sc = np.zeros(len(angles))
        cnt = np.zeros(len(angles), int)
        for ai, a in enumerate(angles):
            Rl = _rot_about(n, np.radians(a))
            c, nn, e1, e2 = (x[layer] @ Rl.T for x in (cen0, nor0, a10, a20))
            c, nn, e1, e2 = c @ R.T + t, nn @ R.T, e1 @ R.T, e2 @ R.T
            P = _grid_points(design, c, e1, e2)
            for img, cam in zip(images, cams):
                v = cam.pos[None] - c
                front = (nn * v).sum(1) / np.linalg.norm(v, axis=1) >= cos_min
                if front.sum() == 0:
                    continue
                uv, z = cam.project(P[front])
                H, W = img.shape[:2]
                ok = np.all((z > 0) & (uv[..., 0] >= 0) & (uv[..., 0] < W - 1) & (uv[..., 1] >= 0)
                            & (uv[..., 1] < H - 1), 1)
                if not ok.any():
                    continue
                uu = uv[ok].astype(int)
                M = img[uu[..., 1], uu[..., 0]].max(-1) / 255.0
                sc[ai] += float((M[:, :9].mean(1) - M[:, 9:].mean(1)).sum())
                cnt[ai] += int(ok.sum())
        if cnt.min() < min_stickers:
            out[f] = {"angle_deg": None, "n": int(cnt.min()), "note": "too few stickers in view"}
            continue
        s = sc / cnt
        best = float(s.max())
        med = float(np.median(s))
        pl = s >= best - plateau * (best - med)
        wts = s[pl] - (best - plateau * (best - med)) + 1e-9
        ang = float(angles[pl] @ wts / wts.sum())
        s0 = float(s[np.argmin(np.abs(angles))])
        gain = best - s0
        out[f] = {"angle_deg": round(ang, 2), "gain": round(gain, 4), "score0": round(s0, 4), "best": round(best, 4),
                  "n": int(cnt.min())}
        if abs(ang) >= min_offset_deg and gain >= min_gain:
            flagged.append(f)
    return {"faces": out, "misaligned": flagged}


def _rot_about(n: np.ndarray, a: float) -> np.ndarray:
    K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


# ---- relative layer offset (D47 step 7, 2026-12-19): finer misalignment test for small offsets (~5 deg) ------------
LAYER_AXES = {"U": "D", "R": "L", "F": "B"}


def _layer_profile(images, cams, design: CubeDesign, R, t, sel: np.ndarray, n: np.ndarray, angles: np.ndarray,
                   cos_min: float) -> tuple[np.ndarray, int]:
    """Mean sticker-minus-ring brightness score of the stickers ``sel`` rotated by each angle about the cube-frame
    axis ``n`` (through the cube centre), over all cameras; and the smallest number of in-view stickers over angles."""
    from .estimator import _grid_points
    cen0, nor0, a10, a20 = design.facelet_frames()
    sc = np.zeros(len(angles))
    cnt = np.zeros(len(angles), int)
    for ai, a in enumerate(angles):
        Rl = _rot_about(n, np.radians(a))
        c, nn, e1, e2 = (x[sel] @ Rl.T for x in (cen0, nor0, a10, a20))
        c, nn, e1, e2 = c @ R.T + t, nn @ R.T, e1 @ R.T, e2 @ R.T
        P = _grid_points(design, c, e1, e2)
        for img, cam in zip(images, cams):
            v = cam.pos[None] - c
            front = (nn * v).sum(1) / np.linalg.norm(v, axis=1) >= cos_min
            if not front.any():
                continue
            uv, z = cam.project(P[front])
            H, W = img.shape[:2]
            ok = np.all((z > 0) & (uv[..., 0] >= 0) & (uv[..., 0] < W - 1) & (uv[..., 1] >= 0) & (uv[..., 1] < H - 1),
                        1)
            if not ok.any():
                continue
            uu = uv[ok].astype(int)
            M = img[uu[..., 1], uu[..., 0]].max(-1) / 255.0
            sc[ai] += float((M[:, :9].mean(1) - M[:, 9:].mean(1)).sum())
            cnt[ai] += int(ok.sum())
    return sc / np.maximum(cnt, 1), int(cnt.min())


def _plateau_angle(s: np.ndarray, angles: np.ndarray, plateau: float) -> float:
    best, med = float(s.max()), float(np.median(s))
    pl = s >= best - plateau * (best - med)
    w = s[pl] - (best - plateau * (best - med)) + 1e-9
    return float(angles[pl] @ w / w.sum())


def layer_offsets(images, cams, design: CubeDesign, R, t, max_deg: float = 12.0, step_deg: float = 0.5,
                  cos_min: float = 0.2, min_stickers: int = 4, plateau: float = 0.15, min_rel_deg: float = 3.0,
                  min_rel_gain: float = 0.01, robot_mask=None) -> dict:
    """Relative layer-angle test for small misalignments (G5 design §4.4, CF3; D47 step 7).

    For each of the three cube axes, the three layers (outer +n, middle, outer -n) are aligned separately: each
    layer's stickers are rotated about the axis by angles in [-max_deg, max_deg] (``step_deg`` steps) and scored with
    the sticker-minus-border brightness terms of ``estimator.shift_scores``; the angle estimate is the plateau
    centroid. A whole-cube rotation error (grip pose error) turns all three layers of an axis together, so each OUTER
    layer is judged by its offsets RELATIVE to the two other layers on its axis:

        rel_mid = angle(layer) - angle(middle layer),   rel_opp = angle(layer) - angle(opposite outer layer)

    A layer is flagged only when EVERY measurable reference agrees: |rel| >= min_rel_deg with the same sign for each,
    and its own score at its estimate exceeds its score at each reference angle by >= min_rel_gain (the image
    actually prefers the offset). A one-layer misalignment moves one outer layer against both others; a wrong
    reference (a poorly measured middle layer, D47 dev: two outer layers both -2.7 deg against the middle with two
    cameras dropped) moves both outer layers together and is not flagged; a misaligned layer does not make its
    opposite layer look offset against the middle. (Development history: a median of both references leaked half of a
    5 deg offset into the opposite layer in synthetic tests; the middle alone gave the dev case above.) ``rel_deg`` in
    the output is rel_mid when the middle is measurable, else rel_opp. Layers or references with fewer than
    ``min_stickers`` in-view stickers are reported as unmeasured (never flagged; the caller should treat an unmeasured
    turned layer as "cannot confirm alignment"). Cameras should carry their image-shift alignment
    (``estimator.align_cameras``). ``robot_mask``: optional (54,) bool, stickers to leave out (e.g. robot-occluded).

    Returns {"layers": {face: {"angle_deg", "ref_deg", "rel_deg", "gain", "n"}}, "misaligned": [faces],
    "unmeasured": [faces]}."""
    R = np.asarray(R, float)
    t = np.asarray(t, float)
    angles = np.arange(-max_deg, max_deg + 1e-9, step_deg)
    keep = np.ones(54, bool) if robot_mask is None else ~np.asarray(robot_mask, bool)
    out, flagged, unmeasured = {}, [], []
    for f_pos, f_neg in LAYER_AXES.items():
        n = np.array(FACE_NORMAL[f_pos], float)
        d = np.array([int(np.dot(p, n)) for _, p in SLOTS])
        prof = {}
        for key, sel in (("+", (d == 1) & keep), ("0", (d == 0) & keep), ("-", (d == -1) & keep)):
            s, nmin = _layer_profile(images, cams, design, R, t, sel, n, angles, cos_min)
            prof[key] = (s, nmin, _plateau_angle(s, angles, plateau) if nmin >= min_stickers else None)
        for key, face in (("+", f_pos), ("-", f_neg)):
            s, nmin, ang = prof[key]
            refs = [(k, prof[k][2]) for k in ("0", "-" if key == "+" else "+") if prof[k][2] is not None]
            if ang is None or not refs:
                out[face] = {"angle_deg": None if ang is None else round(ang, 2), "n": nmin,
                             "note": "layer or reference not measurable"}
                unmeasured.append(face)
                continue
            rels = [ang - float(r) for _, r in refs]
            gains = [float(np.interp(ang, angles, s) - np.interp(float(r), angles, s)) for _, r in refs]
            out[face] = {"angle_deg": round(ang, 2), "ref_deg": round(float(refs[0][1]), 2), "rel_deg": round(rels[0], 2),
                         "rel_opp_deg": round(rels[-1], 2) if len(refs) == 2 or refs[0][0] != "0" else None,
                         "gain": round(min(gains), 4), "n": nmin,
                         "refs": ["middle" if k == "0" else "opposite" for k, _ in refs]}
            if (all(abs(r) >= min_rel_deg for r in rels) and len({np.sign(r) for r in rels}) == 1
                    and min(gains) >= min_rel_gain):
                flagged.append(face)
    return {"layers": out, "misaligned": flagged, "unmeasured": unmeasured}
