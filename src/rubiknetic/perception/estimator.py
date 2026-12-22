"""Multi-view cube-state estimator prototype (UNSCORED; D47). numpy only; reads no simulator state.

Inputs: one RGB uint8 image per calibrated camera, the cameras (``camera.Camera``), the cube design
(``cube_model.CubeDesign``), the ASSUMED cube pose (R cube->world, centre t; in G5 this comes from robot encoders and
the plan, never from the simulator), and a ``colour.ColourModel`` holding the design sticker colours as priors.

Steps:
 1. Place the 54 stickers at the assumed pose; for each camera keep facelets that face it (cos >= cos_min), project
    a small grid inside each sticker and a ring of points on the black border around it.
 2. Gate each (camera, facelet) sample on RGB only: projected footprint large enough, patch uniform, border ring dark
    relative to the patch (a robot part over a sticker also covers its border), not too dark.
 3. Colour: per camera a light tint (from white-labelled samples), per (camera, face plane) a light gain with
    clipping, then per-sample log-likelihoods of the 6 colours and an "other" class (``colour``).
 4. Fuse samples per facelet (weighted sum of log-likelihoods); posterior, margin (top-1 minus top-2 log-likelihood);
    a facelet is UNKNOWN when unseen, when every sample was "other", or when the margin is below ``tau_facelet``.
 5. Centre facelets: in the cube frame each centre shows its own face. A confident centre reading of another colour
    means the assumed pose is wrong (pose ambiguity): the state is UNKNOWN.
 6. State: if no facelet is UNKNOWN, judge the 54 facelets with the independent oracle (``facelets.validate`` ->
    cube_logic). If 1..max_unknown facelets are UNKNOWN, enumerate the colour assignments allowed by the counts (nine
    of each colour) and keep the legal ones; exactly one -> KNOWN (flagged "completed"), several -> UNKNOWN
    (ambiguous), none -> UNKNOWN (inconsistent). An illegal full reading -> UNKNOWN. Never a guess.
"""
from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass, field, replace

import numpy as np

from . import colour as C
from . import occlusion as OC
from .camera import Camera
from .cube_model import CubeDesign, place
from .facelets import CENTRE_INDICES, SLOTS, UNKNOWN, legal_completions, validate

KNOWN_LABEL, UNKNOWN_LABEL = "KNOWN", "UNKNOWN"


@dataclass(frozen=True)
class EstimatorConfig:
    cos_min: float = 0.20
    grid: int = 5                   # samples per side inside a sticker
    grid_extent: float = 0.55       # fraction of the sticker half-size covered by the grid
    min_area_px: float = 12.0       # projected sticker area below this -> sample skipped
    max_chroma_mad: float = 0.04    # patch uniformity (median absolute deviation of chromaticity)
    max_logi_mad: float = 0.35      # patch uniformity (median absolute deviation of log intensity)
    ring_ratio: float = 0.55        # border ring intensity must be below max(ring_ratio * patch intensity, ring_abs)
    ring_abs: float = 0.28          # (the black plastic renders at about 0.1-0.25; dark stickers are not much brighter)
    min_intensity: float = 0.04     # patch mean intensity below this -> too dark to read
    tau_facelet: float = 4.0        # log-likelihood margin for a facelet to be KNOWN
    max_unknown: int = 6            # legality completion only up to this many UNKNOWN facelets
    refine_pose: bool = False       # RGB-only cube pose refinement before reading colours (off: D47 dev finding)
    refine_max_mm: float = 4.0
    refine_max_deg: float = 4.0
    refine_prior: float = 0.003
    tint_iters: int = 2
    white_min_rel: float = 0.6      # a "white" sample dimmer than this x its face plane's bright level is "other"
    white_min_rel_cam: float = 0.3  # ... or dimmer than this x the whole camera's bright level
    gain_band: float = 2.5          # per-face gain limited to [g_cam / band, g_cam * band] (g_cam: whole camera)
    # per-camera image-shift alignment (2026-12-19, D47 step 4): search integer shifts in [-align_px, align_px]^2 of
    # the projected sticker grid against the image (score: ``pose_score`` terms), take the centroid of the score
    # plateau, and read colours with the camera's principal point moved by that shift. 0 = off.
    align_px: int = 0
    align_plateau: float = 0.15     # plateau = shifts scoring >= best - align_plateau * (best - median)
    align_min_score: float = 0.08   # best alignment score below this -> camera fault "poor_alignment"
    align_min_stickers: int = 6     # fewer front-facing in-frame stickers -> no alignment (shift 0), no fault
    drop_faulty_cameras: bool = True  # a faulted camera contributes no samples
    completion: str = "cubie"       # "cubie": exact cubie-level enumeration (2026-12-19); "permutation": D47 step 3
    # ---- D47 step 6 (2026-12-19) ----
    # robot occlusion mask (``occlusion``): sample / ring points inside the grown image footprint of a nearer robot
    # part (from the robot's own FK) are dropped; a sticker with too few uncovered points is not read ("robot"); only
    # active when ``estimate`` receives robot parts. ``occlusion_in_alignment`` also leaves such stickers out of the
    # alignment score (off: on the D47 development images it left too few stickers for rig_az270 and the low camera,
    # whose alignments then went to the search bound).
    occlusion_margin_px: float = 2.0
    occlusion_max_frac: float = 0.7    # more of the sticker's sample points covered -> not read (D47 dev: 0.3 lost
                                       # ~7 correctly read, partly covered stickers per state; 0.7 about 2)
    occlusion_min_ring: int = 3        # fewer uncovered border-ring points -> not read
    occlusion_in_alignment: bool = False
    # alignment alias check: the shift score is also computed over +-(align_px + one projected sticker pitch + 2 px)
    # (at most align_alias_max_px). The camera is faulted ("alignment_alias") when the best score OUTSIDE +-align_px
    # is not at least ``align_alias_gap`` x (best inside - median) below the best score inside, i.e. gap =
    # (best_in - best_out) / (best_in - median) < align_alias_gap: the in-range plateau may be an alias of a grid
    # shifted by about one sticker pitch (D47 step 5: a 2 deg bump).
    align_alias_check: bool = False
    align_alias_gap: float = 0.0
    align_alias_max_px: int = 32
    # ---- D47 step 10 (2026-12-19): alias check with a margin ("edge" mode; "gap" = the step-6 check above) ----
    # Candidates: local maxima (3 x 3) of the shift score OUTSIDE +-align_px, out to +-(align_px + align_alias_pitches
    # x pitch + 2 px) (at most align_alias_max_px), scoring at least align_alias_min_rel of (best inside - median);
    # the best align_alias_ncand of them. For a candidate shift d against the in-range plateau shift d_in, only the
    # stickers that can tell the two apart are used: T = stickers onto which no same-face sticker lands when the grid
    # moves by d - d_in (seen only under d_in), L = stickers that land on no same-face sticker (off the face under d).
    # A = how many T stickers pass the estimator's own read gates (``_sample_camera``, no occlusion mask) at d_in,
    # B = how many L stickers pass them at d; Z = (A - B) / max(A + B, 1) in [-1, 1] (+1: only the in-range alignment
    # explains the edge rows; -1: only the candidate does). With g_d = (best inside - score(d)) / (best inside -
    # median) (the step-6 gap for that candidate), the statistic is m = min over candidates of Z + lambda * g_d, and
    # the camera is faulted ("alignment_alias") when m < align_alias_margin. The edge counts normalise by the number
    # of stickers that carry alias information (feature density), so the margin does not depend on how many rows a
    # camera sees.
    align_alias_mode: str = "gap"
    align_alias_lambda: float = 0.5
    align_alias_margin: float = 0.0
    align_alias_ncand: int = 8
    align_alias_min_rel: float = 0.25
    align_alias_pitches: float = 1.0
    # saturated orange/yellow rule: a sample whose brightest channel (patch median) is >= sat_level is clipped, so
    # its own colour does not bound the light gain from above, and at a high enough gain orange clips to yellow.
    # For such a sample each class of a ``sat_pairs`` pair gets its best log-likelihood over every gain its face-plane
    # group cannot rule out (group robust cost within ``sat_gain_tol`` of the best; if that range reaches the top of
    # the per-face gain band, every model gain above the band is added, since the band is a fitting guard, not
    # physics). Orange and yellow then separate only if the plausible gains keep them apart; otherwise the facelet
    # margin collapses and it is unread ("saturated_pair") unless unsaturated samples or legality completion resolve
    # it. Evidence against every other colour is unchanged. 1.01 = off.
    sat_level: float = 1.01
    sat_gain_tol: float = 2.0
    sat_profile: str = "band"       # "band" (as described) or "full": plausible gains = every model gain whose group
                                    # cost is within sat_gain_tol of the group's best over all model gains
    sat_pairs: tuple = (("L", "D"),)
    # ---- D47 step 7 (2026-12-19): resolution of "saturated_pair" facelets by legality ----
    # "none": a saturated_pair facelet is an ordinary unknown (any colour in the completion; counts toward
    # max_unknown). "pair_domain": in the legality completion it may take only the two colours of its pair (the
    # evidence against every other colour is unchanged by the saturation rule), and it counts toward its own cap
    # ``sat_pair_max_unknown`` instead of ``max_unknown``; the state is KNOWN only if exactly one legal completion
    # exists. "pair_domain_hue": as "pair_domain", and additionally every such facelet's completed colour must be the
    # one its samples favour (the hue reading); otherwise the state is UNKNOWN (ambiguous): the hue reading is used
    # only when legality rules the alternative out.
    sat_resolve: str = "none"
    sat_pair_max_unknown: int = 6
    # ---- D47 step 13 (2026-12-19, DEVELOPMENT): sensor-aware reading (all OFF by default) ----
    # Colour-filter-aware patch extraction (``cfa``: "" = off, "RGGB" = Bayer phase with R at even row / even column,
    # camera metadata like the intrinsics). A colour camera's demosaicked image keeps each photosite's measured value
    # at its own site (true for bilinear and most demosaicking) and interpolates the other two channels from its
    # neighbours, which mixes a thin sticker with its black border. With ``cfa`` set, each channel of a sticker sample
    # point is read at the nearest photosite of that colour in the point's 3 x 3 neighbourhood that lies deep enough
    # inside the projected sticker outline (none: the deepest one); each channel of a border-ring point at the nearest
    # photosite of that colour on the point's own cubie face far enough outside every sticker of the face (none: the
    # demosaicked value, as before). "Enough": ``cfa_rule`` and ``cfa_margin_px`` (``cfa_read``). Only measured values
    # are read; gates and thresholds are unchanged by this switch. On a 3-channel camera every pixel is a
    # photosite of every colour, so the switch only moves points inward / outward by at most one pixel.
    cfa: str = ""
    cfa_margin_px: float = 0.75     # photosite centre at least this far inside the sticker / outside every sticker
    cfa_rule: str = "margin"        # "margin" or "own" (see ``cfa_read``)
    cfa_ring_both: bool = False     # ring photosite rule applied to the cubie face edge as well (``cfa_read``)
    cfa_clean_px: float = 0.0       # > 0: if at least cfa_min_clean visible sample points were read only from photosites
    cfa_min_clean: int = 3          # at least this deep inside the sticker, the patch uses those points only
    # the edge alias test counts stickers passing the read gates under two alignments; looser (noise-scaled /
    # ring-subset) gates let more mis-aligned edge stickers pass, so with this switch the test uses the gates
    # without noise_nsig and cfa_ring_clean_px (colour-filter-aware extraction kept)
    align_alias_strict_gates: bool = False
    cfa_ring_clean_px: float = 0.0  # > 0: if at least occlusion_min_ring visible ring points were read only from
                                    # pixels this far outside every sticker, the ring test uses those points only
    # Noise-aware patch-uniformity thresholds (``noise_nsig`` 0 = off): the EMVA 1288 per-pixel temporal variance of a
    # white-balanced DN value y in channel c, wb_c K y + wb_c^2 K^2 sigma_d^2 + 1/12 (K = noise_k_dn_per_e, sigma_d =
    # noise_read_e, wb_c = noise_wb), is propagated to the chromaticity and log-intensity of the patch median; the
    # gate thresholds become sqrt(max_*_mad^2 + (noise_nsig * predicted MAD)^2). Data-sheet constants of the design
    # camera (one config for every image; the estimator is not told any noise level).
    noise_nsig: float = 0.0
    noise_k_dn_per_e: float = 0.0
    noise_read_e: float = 0.0
    noise_wb: tuple = (1.0, 1.0, 1.0)
    # ---- D47 step 14 (2026-12-20, DEVELOPMENT): reading selected from the camera's declared pixel format (OFF) ----
    # True: the config is a template that must be resolved per image source with ``config_for_pixel_format`` from the
    # camera's DECLARED pixel format (camera metadata, like the intrinsics; never from image content): a Bayer format
    # gets the colour-filter-aware reading (``cfa`` = its phase), a 3-channel format the full-pixel reading
    # (``cfa`` = ""); every other field applies to every format. ``estimate`` refuses an unresolved config.
    cfa_by_pixel_format: bool = False
    # ---- D47 step 15b (2026-12-20, DEVELOPMENT; protocol STEP15B_PROTOCOL.md): optics-aware poor_alignment floor ----
    # "" = off (the floor is align_min_score x exposure, as before). "white" / "mono_rb": the floor is multiplied by
    # kappa = s_cam / s_ideal, the predicted contrast transfer of the frozen alignment score through the declared
    # camera optics, computed from the projected sticker geometry only (calibration + assumed pose, never image
    # content): s_ideal = the score at shift 0 on a synthetic image of the scored stickers (sticker 1, else 0; 2 x 2
    # sub-pixel coverage), s_cam = the same after a Gaussian PSF of align_floor_psf_px and, when the resolved config
    # declares a colour-filter mosaic (cfa "RGGB"), RGGB sampling + bilinear demosaic. "white": equal signal in all
    # channels; "mono_rb": signal in the red channel only (a quarter of the photosites). kappa is clipped to
    # [align_floor_kmin, 1]. The score surface, shift, at_bound and alias tests are unchanged.
    align_floor_model: str = ""
    align_floor_psf_px: float = 0.0
    align_floor_kmin: float = 0.5


# Declared pixel formats (GenICam PFNC names) -> colour-filter phase of the reading; "" = full-pixel reading.
PIXEL_FORMAT_CFA = {"BayerRG8": "RGGB", "RGB8": ""}


def config_for_pixel_format(cfg: EstimatorConfig, pixel_format: str) -> EstimatorConfig:
    """D47 step 14: resolve ``cfg`` for images declared with ``pixel_format`` (camera metadata). A config without
    ``cfa_by_pixel_format`` is returned unchanged (the format is ignored). Otherwise the returned config has ``cfa``
    set from the format (``PIXEL_FORMAT_CFA``) and ``cfa_by_pixel_format`` False; an unknown or missing format raises
    ValueError (no guess). Depends on the declared format string only, never on image data."""
    if not cfg.cfa_by_pixel_format:
        return cfg
    if not isinstance(pixel_format, str) or pixel_format not in PIXEL_FORMAT_CFA:
        raise ValueError(f"undeclared or unsupported pixel format {pixel_format!r}; known: {sorted(PIXEL_FORMAT_CFA)}")
    return replace(cfg, cfa=PIXEL_FORMAT_CFA[pixel_format], cfa_by_pixel_format=False)


@dataclass
class Estimate:
    facelets: list[str]                       # 54 face letters or UNKNOWN ("?")
    posterior: np.ndarray                     # (54, K)
    margin: np.ndarray                        # (54,) log-likelihood margin (0 if unseen)
    n_samples: np.ndarray                     # (54,) accepted samples per facelet
    reason: list[str]                         # per facelet: "ok", "unseen", "other", "low_margin", "robot_occluded",
                                              # "saturated_pair" (step 6)
    label: str                                # KNOWN / UNKNOWN
    state: str | None                         # 54-letter facelet string when KNOWN
    state_reason: str
    n_completions: int = 0
    problems: list[str] = field(default_factory=list)
    per_camera: list[dict] = field(default_factory=list)
    pose_refinement: dict | None = None        # RGB-only pose correction from the assumed pose (slip signal in G5)
    loglik: np.ndarray | None = None           # (54, K) fused per-facelet log-likelihoods (hypothesis test input)
    reason_code: str = ""                      # machine-readable state reason (see contract.REASONS)
    camera_faults: dict = field(default_factory=dict)   # camera name -> fault code (camera dropped if configured)
    class_names: tuple = ()                    # column order of loglik / posterior (colour model names)

    def summary(self) -> dict:
        return {"label": self.label, "state": self.state, "state_reason": self.state_reason,
                "reason_code": self.reason_code, "camera_faults": self.camera_faults,
                "n_unknown_facelets": int(sum(f == UNKNOWN for f in self.facelets)),
                "n_completions": self.n_completions, "problems": self.problems[:5],
                "facelets": "".join(self.facelets), "margin": [round(float(m), 2) for m in self.margin],
                "n_samples": [int(n) for n in self.n_samples], "reason": self.reason, "per_camera": self.per_camera,
                "pose_refinement": self.pose_refinement}


_CFA_PHASE = {"RGGB": ((0, 0), (1, 1))}            # (row, col) parity of R and of B; G elsewhere
_NB = np.array([(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)])   # 3 x 3 neighbourhood (row, col) offsets


def _native_masks(cfa: str, rows: np.ndarray, cols: np.ndarray) -> list[np.ndarray]:
    """Per channel (R, G, B): True where pixel (row, col) is a photosite of that colour."""
    (rr, rc), (br, bc) = _CFA_PHASE[cfa]
    r = (rows % 2 == rr) & (cols % 2 == rc)
    b = (rows % 2 == br) & (cols % 2 == bc)
    return [r, ~(r | b), b]


def _outline(quads: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Outward unit normals (n, 4, 2) and offsets (n, 4) of convex image quads (n, 4, 2): the signed distance of a
    point p to quad i is max_k (n_ik . p - o_ik) (> 0 outside, < 0 inside; exact inside, a lower bound outside)."""
    e = np.roll(quads, -1, 1) - quads
    x, y = quads[..., 0], quads[..., 1]
    sgn = np.sign((x * np.roll(y, -1, 1) - np.roll(x, -1, 1) * y).sum(1))[:, None, None]
    sgn = np.where(sgn == 0, 1.0, sgn)
    nrm = sgn * np.stack([e[..., 1], -e[..., 0]], -1)
    nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-12)
    return nrm, (nrm * quads).sum(-1)


def _sdist(p: np.ndarray, nrm: np.ndarray, off: np.ndarray) -> np.ndarray:
    """Signed distance of points p (..., 2) to quads broadcast as nrm (..., 4, 2), off (..., 4)."""
    return ((p[..., None, :] * nrm).sum(-1) - off).max(-1)


def cfa_read(img: np.ndarray, uv: np.ndarray, uvr: np.ndarray, quads: np.ndarray, cubie_quads: np.ndarray,
             cfa: str, margin: float = 0.75, rule: str = "own", return_depth: bool = False,
             ring_both: bool = False):
    """Colour-filter-aware values (D47 step 13; ``EstimatorConfig.cfa``) of the sticker sample points ``uv`` (54, P, 2)
    and border-ring points ``uvr`` (54, Q, 2), given the projected sticker outlines ``quads`` (54, 4, 2) and cubie face
    outlines ``cubie_quads`` (54, 4, 2). Per point and channel, the photosites of that colour in the point's 3 x 3
    pixel neighbourhood are candidates (pixel centres at integer + 0.5). With d = the candidate's depth inside the own
    sticker outline (sticker point) or its distance outside every sticker of the face (ring point; the candidate must
    also lie on the own cubie face), a candidate qualifies if
      rule "margin": d >= ``margin``;
      rule "own":    d >= min(d of the point's own pixel, ``margin``), i.e. it is never nearer to a sticker edge than
                     the pixel the step-12 reading used, unless both are at least ``margin`` px from it;
    with ``ring_both`` a ring candidate must in addition satisfy the same rule for its depth inside the own cubie face
    outline (never nearer to the cubie edge, where bevels and the gap can be lit, than the step-12 pixel);
    the nearest qualifying candidate to the point is read. None qualifies: sticker point -> the deepest candidate;
    ring point -> the demosaicked value at the point (the step-12 reading).
    Returns (patch (54, P, 3), ring (54, Q, 3)) as float in [0, 1]; with ``return_depth`` also (54, P): the smallest
    depth (px) inside the sticker outline of the three photosites read for each sticker point, and (54, Q): the
    smallest distance (px) outside every sticker of the face of the pixels read for each ring point. Points must be at least
    one pixel inside the image (the estimator's "outside" check)."""
    H, W = img.shape[:2]
    nq, oq = _outline(quads)
    nh, oh = _outline(cubie_quads)
    own = 4                                                            # index of offset (0, 0) in _NB
    assert tuple(_NB[own]) == (0, 0)

    def cands(p):
        r0 = np.clip(np.floor(p[..., 1]).astype(int), 1, H - 2)
        c0 = np.clip(np.floor(p[..., 0]).astype(int), 1, W - 2)
        rows, cols = r0[..., None] + _NB[:, 0], c0[..., None] + _NB[:, 1]
        pc = np.stack([cols + 0.5, rows + 0.5], -1)
        return rows, cols, pc, np.linalg.norm(pc - p[..., None, :], axis=-1)

    def floor_(d):
        return margin if rule == "margin" else np.minimum(d[..., own:own + 1], margin)

    def pick(rows, cols, score, c, d=None):
        k = score.argmax(-1)[..., None]
        v = img[np.take_along_axis(rows, k, -1)[..., 0], np.take_along_axis(cols, k, -1)[..., 0], c].astype(float)
        return v if d is None else (v, np.take_along_axis(d, k, -1)[..., 0])

    # sticker points
    rows, cols, pc, dist = cands(uv)                                   # (54, P, 9)
    depth = -_sdist(pc, nq[:, None, None], oq[:, None, None])          # > 0 inside the own sticker
    patch = np.empty(uv.shape[:2] + (3,))
    dmin = np.full(uv.shape[:2], np.inf)
    for c, m in enumerate(_native_masks(cfa, rows, cols)):
        ok = m & (depth >= floor_(depth) - 1e-9)
        near, dn = pick(rows, cols, np.where(ok, -dist, -np.inf), c, depth)
        deep, dd = pick(rows, cols, np.where(m, depth - 1e-3 * dist, -np.inf), c, depth)
        has = ok.any(-1)
        patch[..., c] = np.where(has, near, deep)
        dmin = np.minimum(dmin, np.where(has, dn, dd))
    # ring points
    rows, cols, pc, dist = cands(uvr)                                  # (54, Q, 9)
    same = (np.arange(54) // 9)[:, None] * 9 + np.arange(9)[None]      # (54, 9) stickers of the same face
    d_st = _sdist(pc[:, :, :, None], nq[same][:, None, None], oq[same][:, None, None]).min(-1)    # (54, Q, 9)
    d_h = -_sdist(pc, nh[:, None, None], oh[:, None, None])           # > 0 inside the own cubie face
    good = (d_h >= 0) & (d_st > 0) & (d_st >= floor_(d_st) - 1e-9)
    if ring_both:                                                      # also never nearer to the cubie face edge
        good &= d_h >= floor_(d_h) - 1e-9
    r_own = np.clip(np.floor(uvr[..., 1]).astype(int), 0, H - 1)
    c_own = np.clip(np.floor(uvr[..., 0]).astype(int), 0, W - 1)
    ring = np.empty(uvr.shape[:2] + (3,))
    rmin = np.full(uvr.shape[:2], np.inf)
    for c, m in enumerate(_native_masks(cfa, rows, cols)):
        ok = m & good
        v, dv = pick(rows, cols, np.where(ok, -dist, -np.inf), c, d_st)
        has = ok.any(-1)
        ring[..., c] = np.where(has, v, img[r_own, c_own, c])
        rmin = np.minimum(rmin, np.where(has, dv, d_st[..., own]))
    if return_depth:
        return patch / 255.0, ring / 255.0, dmin, rmin
    return patch / 255.0, ring / 255.0


def noise_mad(med: np.ndarray, cfg: EstimatorConfig) -> tuple[float, float]:
    """Predicted MAD (chromaticity L1 deviation, log intensity) of a patch with median RGB ``med`` (in [0, 1]) from
    the EMVA 1288 per-pixel temporal noise (D47 step 13; ``EstimatorConfig.noise_*``)."""
    y = np.maximum(np.asarray(med, float) * 255.0, 0.0)
    wb = np.asarray(cfg.noise_wb, float)
    k = cfg.noise_k_dn_per_e
    var = wb * k * y + (wb * k * cfg.noise_read_e) ** 2 + 1.0 / 12.0  # DN^2 per channel
    S = max(float(y.sum()), 1e-6)
    J = (np.eye(3) * S - y[:, None]) / S ** 2                          # d chroma_i / d y_j  (rows i)
    sd_ch = np.sqrt((J ** 2 * var[None]).sum(1))
    I = max(float(y.mean()), 1e-6)
    sd_li = float(np.sqrt(var.sum()) / 3.0 / I)
    return float(0.8 * sd_ch.sum()), 0.6745 * sd_li


def _sample_camera(img: np.ndarray, cam: Camera, design: CubeDesign, cen, nor, a1, a2, cfg: EstimatorConfig,
                   robot_parts=None):
    """Per facelet (54): accepted flag, patch median RGB, view cosine, and a gate code. With ``robot_parts`` the
    sample and ring points covered by a nearer robot part are dropped; a facelet with more than
    ``occlusion_max_frac`` of its sample points or fewer than ``occlusion_min_ring`` ring points left gets the code
    "robot" (not read); otherwise it is read from its uncovered points only."""
    h = (design.pitch - design.gap) / 2
    s = design.sticker_half
    v = cam.pos[None] - cen
    cosv = (nor * v).sum(1) / np.linalg.norm(v, axis=1)
    g = np.linspace(-cfg.grid_extent, cfg.grid_extent, cfg.grid) * s
    du, dv = np.meshgrid(g, g)
    pts = cen[:, None, :] + du.reshape(1, -1, 1) * a1[:, None, :] + dv.reshape(1, -1, 1) * a2[:, None, :]
    # border ring: on the black band between the sticker edge (s) and the cubie face edge (h), away from the
    # chamfered cubie corners (points on the diagonal would land on the chamfer and see the background)
    ring_r = (s + h) / 2
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 0.5), (-1, -0.5), (0.5, -1), (-0.5, 1)]
    ring = np.stack([cen + ring_r * (x * a1 + y * a2) for x, y in dirs], 1)
    corners = np.stack([cen + s * (x * a1 + y * a2) for x, y in [(1, 1), (-1, 1), (-1, -1), (1, -1)]], 1)
    uv, z = cam.project(pts)
    uvr, zr = cam.project(ring)
    uvc, _ = cam.project(corners)
    vis_p = np.ones(pts.shape[:2], bool)
    vis_r = np.ones(ring.shape[:2], bool)
    if robot_parts is not None:
        front = cosv >= cfg.cos_min
        if front.any():
            fi = np.nonzero(front)[0]
            occ = OC.occluded(cam, robot_parts, np.concatenate([pts[fi], ring[fi]], 1),
                              np.concatenate([z[fi], zr[fi]], 1), cfg.occlusion_margin_px)
            vis_p[fi] = ~occ[:, :pts.shape[1]]
            vis_r[fi] = ~occ[:, pts.shape[1]:]
    rob = ((1 - vis_p.mean(1)) > cfg.occlusion_max_frac) | (vis_r.sum(1) < cfg.occlusion_min_ring)
    x, y = uvc[..., 0], uvc[..., 1]
    area = 0.5 * np.abs((x * np.roll(y, -1, 1) - np.roll(x, -1, 1) * y).sum(1))
    H, W = img.shape[:2]
    out_rgb = np.zeros((54, 3))
    acc = np.zeros(54, bool)
    code = []
    cfa_p = cfa_r = None
    if cfg.cfa:
        cub = np.stack([cen + h * (x * a1 + y * a2) for x, y in [(1, 1), (-1, 1), (-1, -1), (1, -1)]], 1)
        uvh, _ = cam.project(cub)
        cfa_p, cfa_r, cfa_d, cfa_rd = cfa_read(img, uv, uvr, uvc, uvh, cfg.cfa, cfg.cfa_margin_px, cfg.cfa_rule, True,
                                         cfg.cfa_ring_both)
    for i in range(54):
        if cosv[i] < cfg.cos_min:
            code.append("backfacing")
            continue
        if not (np.all(z[i] > 0) and np.all(zr[i] > 0)):
            code.append("behind")
            continue
        u_, v_ = uv[i, :, 0], uv[i, :, 1]
        ur, vr = uvr[i, :, 0], uvr[i, :, 1]
        if (min(u_.min(), ur.min()) < 1 or min(v_.min(), vr.min()) < 1 or max(u_.max(), ur.max()) > W - 2
                or max(v_.max(), vr.max()) > H - 2):
            code.append("outside")
            continue
        if area[i] < cfg.min_area_px:
            code.append("small")
            continue
        if rob[i]:
            code.append("robot")
            continue
        if cfa_p is not None:
            sel = vis_p[i]
            if cfg.cfa_clean_px > 0:                   # prefer points read only from photosites deep in the sticker
                clean = sel & (cfa_d[i] >= cfg.cfa_clean_px)
                if clean.sum() >= cfg.cfa_min_clean:
                    sel = clean
            rsel = vis_r[i]
            if cfg.cfa_ring_clean_px > 0:              # prefer ring points read far enough from every sticker
                rclean = rsel & (cfa_rd[i] >= cfg.cfa_ring_clean_px)
                if rclean.sum() >= cfg.occlusion_min_ring:
                    rsel = rclean
            patch, ringv = cfa_p[i][sel], cfa_r[i][rsel]
        else:
            patch = img[v_[vis_p[i]].astype(int), u_[vis_p[i]].astype(int)].astype(float) / 255.0
            ringv = img[vr[vis_r[i]].astype(int), ur[vis_r[i]].astype(int)].astype(float) / 255.0
        med = np.median(patch, 0)
        I = med.mean()
        if I < cfg.min_intensity:
            code.append("dark")
            continue
        thr_c, thr_l = cfg.max_chroma_mad, cfg.max_logi_mad
        if cfg.noise_nsig > 0:
            pc, pl = noise_mad(med, cfg)
            thr_c = float(np.hypot(thr_c, cfg.noise_nsig * pc))
            thr_l = float(np.hypot(thr_l, cfg.noise_nsig * pl))
        ch = C.chroma(patch)
        if np.median(np.abs(ch - np.median(ch, 0)).sum(1)) > thr_c:
            code.append("nonuniform")
            continue
        li = np.log(np.maximum(patch.mean(1), C.EPS))
        if np.median(np.abs(li - np.median(li))) > thr_l:
            code.append("nonuniform")
            continue
        if np.median(ringv.mean(1)) > max(cfg.ring_ratio * I, cfg.ring_abs):
            code.append("ring")
            continue
        out_rgb[i] = med
        acc[i] = True
        code.append("ok")
    return acc, out_rgb, cosv, code


def _axis_rot(k: int, deg: float) -> np.ndarray:
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    i, j = [(1, 2), (2, 0), (0, 1)][k]
    r = np.eye(3)
    r[i, i], r[i, j], r[j, i], r[j, j] = c, -s, s, c
    return r


def pose_score(images, cams, design: CubeDesign, R, t, cfg: EstimatorConfig) -> float:
    """RGB-only alignment score: mean over cameras and front-facing stickers of (brightest channel inside the sticker)
    minus (brightest channel on its black border ring). Stickers are coloured or white, the border is black, so the
    score peaks when the projected sticker grid sits on the image's sticker grid."""
    cen, nor, a1, a2 = place(design, R, t)
    s = design.sticker_half
    h = (design.pitch - design.gap) / 2
    rr = (s + h) / 2
    ins = [(0, 0), (0.8, 0), (-0.8, 0), (0, 0.8), (0, -0.8), (0.75, 0.75), (-0.75, 0.75), (0.75, -0.75),
           (-0.75, -0.75)]
    ring = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 0.5), (-1, -0.5), (0.5, -1), (-0.5, 1)]
    tot, n = 0.0, 0
    for img, cam in zip(images, cams):
        v = cam.pos[None] - cen
        front = (nor * v).sum(1) / np.linalg.norm(v, axis=1) >= cfg.cos_min
        if not front.any():
            continue
        c, e1, e2 = cen[front], a1[front], a2[front]
        P = np.concatenate([np.stack([c + s * (x * e1 + y * e2) for x, y in ins], 1),
                            np.stack([c + rr * (x * e1 + y * e2) for x, y in ring], 1)], 1)
        uv, z = cam.project(P)
        H, W = img.shape[:2]
        ok = np.all((z > 0) & (uv[..., 0] >= 0) & (uv[..., 0] < W) & (uv[..., 1] >= 0) & (uv[..., 1] < H), 1)
        if not ok.any():
            continue
        uv = uv[ok].astype(int)
        val = img[uv[..., 1], uv[..., 0]].max(-1) / 255.0
        tot += float((val[:, :len(ins)].mean(1) - val[:, len(ins):].mean(1)).sum())
        n += int(ok.sum())
    return tot / max(n, 1)


def refine_pose(images, cams, design: CubeDesign, R, t, cfg: EstimatorConfig):
    """Coordinate search over 3 translations and 3 small rotations (cube frame about its centre), bounded by
    refine_max_mm / refine_max_deg, maximising ``pose_score``. Returns (R, t, info)."""
    R = np.asarray(R, float)
    t = np.asarray(t, float)
    dt, rv = np.zeros(3), np.zeros(3)

    def pose(dt_, rv_):
        Rd = _axis_rot(0, rv_[0]) @ _axis_rot(1, rv_[1]) @ _axis_rot(2, rv_[2])
        return Rd @ R, t + dt_

    def reg(dt_, rv_):   # weak prior toward the assumed (robot-state) pose: 1 mm or 1 deg costs refine_prior
        return cfg.refine_prior * (float(np.sum((dt_ * 1e3) ** 2)) + float(np.sum(rv_ ** 2)))

    best = pose_score(images, cams, design, R, t, cfg)
    s0 = best
    for step_mm, step_deg in [(1.0, 1.0), (0.5, 0.5), (0.25, 0.25)]:
        improved = True
        while improved:
            improved = False
            for k in range(6):
                for sgn in (1, -1):
                    dt2, rv2 = dt.copy(), rv.copy()
                    if k < 3:
                        dt2[k] += sgn * step_mm * 1e-3
                        if abs(dt2[k]) > cfg.refine_max_mm * 1e-3 + 1e-12:
                            continue
                    else:
                        rv2[k - 3] += sgn * step_deg
                        if abs(rv2[k - 3]) > cfg.refine_max_deg + 1e-9:
                            continue
                    sc = pose_score(images, cams, design, *pose(dt2, rv2), cfg) - reg(dt2, rv2)
                    if sc > best + 1e-6:
                        best, dt, rv, improved = sc, dt2, rv2, True
    R2, t2 = pose(dt, rv)
    at_bound = bool(np.any(np.abs(dt) >= cfg.refine_max_mm * 1e-3 - 1e-12) or np.any(np.abs(rv) >= cfg.refine_max_deg
                                                                                     - 1e-9))
    return R2, t2, {"dt_mm": [round(float(v) * 1e3, 3) for v in dt], "rot_deg": [round(float(v), 3) for v in rv],
                    "score_before": round(s0, 4), "score_after": round(best, 4), "at_bound": at_bound}


_INS = [(0, 0), (0.8, 0), (-0.8, 0), (0, 0.8), (0, -0.8), (0.75, 0.75), (-0.75, 0.75), (0.75, -0.75), (-0.75, -0.75)]
_RING = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 0.5), (-1, -0.5), (0.5, -1), (-0.5, 1)]


def _grid_points(design: CubeDesign, cen, a1, a2) -> np.ndarray:
    """(n, 17, 3): 9 points inside each sticker, then 8 on its black border ring (as ``pose_score``)."""
    s = design.sticker_half
    rr = (s + (design.pitch - design.gap) / 2) / 2
    return np.concatenate([np.stack([cen + s * (x * a1 + y * a2) for x, y in _INS], 1),
                           np.stack([cen + rr * (x * a1 + y * a2) for x, y in _RING], 1)], 1)


def shift_scores(img: np.ndarray, uv: np.ndarray, r: int) -> np.ndarray | None:
    """Alignment score for every integer image shift (du, dv) in [-r, r]^2 of projected grid points ``uv`` (n, 17, 2):
    mean over stickers of (mean brightest channel inside) - (mean brightest channel on the ring). Only stickers whose
    points stay inside the image at every shift are used (a fixed set, so scores are comparable). None if no sticker
    qualifies."""
    H, W = img.shape[:2]
    keep = ((uv[..., 0].min(1) >= r) & (uv[..., 1].min(1) >= r) & (uv[..., 0].max(1) < W - r - 1)
            & (uv[..., 1].max(1) < H - r - 1))
    if not keep.any():
        return None
    u = uv[keep, :, 0].astype(int)
    v = uv[keep, :, 1].astype(int)
    M = img.max(-1).astype(float) / 255.0
    n_in = len(_INS)
    sc = np.empty((2 * r + 1, 2 * r + 1))
    for a, dv in enumerate(range(-r, r + 1)):
        for b, du in enumerate(range(-r, r + 1)):
            val = M[v + dv, u + du]
            sc[a, b] = float((val[:, :n_in].mean(1) - val[:, n_in:].mean(1)).mean())
    return sc


def shift_scores_fast(img: np.ndarray, uv: np.ndarray, r: int) -> np.ndarray | None:
    """``shift_scores`` computed with one strided window per grid point (same values up to float summation order;
    D47 step 10, used by the edge alias test's extended search only, so the frozen alignment is untouched)."""
    H, W = img.shape[:2]
    keep = ((uv[..., 0].min(1) >= r) & (uv[..., 1].min(1) >= r) & (uv[..., 0].max(1) < W - r - 1)
            & (uv[..., 1].max(1) < H - r - 1))
    if not keep.any():
        return None
    u = uv[keep, :, 0].astype(int)
    v = uv[keep, :, 1].astype(int)
    M = img.max(-1).astype(float) / 255.0
    win = np.lib.stride_tricks.sliding_window_view(M, (2 * r + 1, 2 * r + 1))
    val = win[v - r, u - r]                                  # (k, 17, 2r+1, 2r+1): [a, b] = M[v + a - r, u + b - r]
    n_in = len(_INS)
    return (val[:, :n_in].mean(1) - val[:, n_in:].mean(1)).mean(0)


def _projected_pitch(uv_centres: np.ndarray, groups: np.ndarray) -> float:
    """Image sticker pitch (pixels): per face plane the median distance from each projected sticker centre to its
    nearest neighbour on the same face; the largest over faces (a grazing face has a small pitch, the face seen
    head-on sets the alias distance)."""
    best = 0.0
    for gname in np.unique(groups):
        c = uv_centres[groups == gname]
        if len(c) < 2:
            continue
        d = np.linalg.norm(c[:, None] - c[None], axis=-1)
        d[np.arange(len(d)), np.arange(len(d))] = np.inf
        best = max(best, float(np.median(d.min(1))))
    return best


_DM_G = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], float) / 4.0     # bilinear demosaic kernels (RGGB)
_DM_RB = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], float) / 4.0


def _gauss_blur(a: np.ndarray, sigma: float) -> np.ndarray:
    """Separable Gaussian blur of a 2-D array (radius int(4 sigma + 0.5), edge values repeated)."""
    if sigma <= 0:
        return a
    rad = int(4.0 * sigma + 0.5)
    x = np.arange(-rad, rad + 1, dtype=float)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()
    H, W = a.shape
    p = np.pad(a, ((rad, rad), (0, 0)), mode="edge")
    a = sum(k[j] * p[j:j + H] for j in range(len(k)))
    p = np.pad(a, ((0, 0), (rad, rad)), mode="edge")
    return sum(k[j] * p[:, j:j + W] for j in range(len(k)))


def _conv3(a: np.ndarray, k: np.ndarray) -> np.ndarray:
    """3 x 3 convolution (symmetric kernels), reflected border."""
    H, W = a.shape
    p = np.pad(a, 1, mode="reflect")
    return sum(k[i, j] * p[i:i + H, j:j + W] for i in range(3) for j in range(3))


def _coverage(corners: np.ndarray, u0: int, v0: int, H: int, W: int) -> np.ndarray:
    """(H, W) fraction of each pixel (pixel (v, u) covers [u, u + 1) x [v, v + 1) in image coordinates; crop origin
    (u0, v0)) inside the union of convex quads ``corners`` (n, 4, 2), from 2 x 2 sub-pixel samples."""
    cov = np.zeros((H, W))
    for q in corners:
        lo = np.floor(q.min(0)).astype(int) - np.array([u0, v0])
        hi = np.ceil(q.max(0)).astype(int) - np.array([u0, v0]) + 1
        a0, a1_ = max(lo[0], 0), min(hi[0], W)
        b0, b1 = max(lo[1], 0), min(hi[1], H)
        if a0 >= a1_ or b0 >= b1:
            continue
        uu = np.arange(a0, a1_) + u0
        vv = np.arange(b0, b1) + v0
        hit = np.zeros((b1 - b0, a1_ - a0))
        for du in (0.25, 0.75):
            for dv in (0.25, 0.75):
                pu = (uu + du)[None, :]
                pv = (vv + dv)[:, None]
                sgn = []
                for k in range(4):
                    (x1, y1), (x2, y2) = q[k], q[(k + 1) % 4]
                    sgn.append((x2 - x1) * (pv - y1) - (y2 - y1) * (pu - x1))
                s = np.stack(np.broadcast_arrays(*sgn))
                hit += (np.all(s >= 0, 0) | np.all(s <= 0, 0)) * 0.25
        cov[b0:b1, a0:a1_] = np.maximum(cov[b0:b1, a0:a1_], hit)
    return cov


def _score_at(M: np.ndarray, uv: np.ndarray, u0: int, v0: int) -> float:
    """The frozen alignment score (``shift_scores`` at shift 0) of grid points ``uv`` (n, 17, 2) on image M (crop
    origin (u0, v0))."""
    u = uv[..., 0].astype(int) - u0
    v = uv[..., 1].astype(int) - v0
    val = M[v, u]
    n_in = len(_INS)
    return float((val[:, :n_in].mean(1) - val[:, n_in:].mean(1)).mean())


def floor_kappa(cam: Camera, cen: np.ndarray, a1: np.ndarray, a2: np.ndarray, sticker_half: float, uv: np.ndarray,
                r: int, cfg: EstimatorConfig) -> float:
    """D47 step 15b: predicted contrast transfer kappa in [align_floor_kmin, 1] of the alignment score through the
    declared camera optics (``EstimatorConfig.align_floor_model``). ``cen``, ``a1``, ``a2``: the scored (front,
    in-view) stickers; ``uv`` their projected grid points (n, 17, 2); ``r`` the alignment search radius (the same
    stickers as ``shift_scores`` are used). Geometry and camera metadata only; no image is read."""
    model = cfg.align_floor_model
    if model not in ("white", "mono_rb"):
        raise ValueError(f"unknown align_floor_model {model!r}")
    if cfg.cfa not in ("", "RGGB"):
        raise ValueError(f"unsupported colour-filter phase {cfg.cfa!r}")
    W_img, H_img = cam.width, cam.height
    keep = ((uv[..., 0].min(1) >= r) & (uv[..., 1].min(1) >= r) & (uv[..., 0].max(1) < W_img - r - 1)
            & (uv[..., 1].max(1) < H_img - r - 1))
    if not keep.any():
        return 1.0
    uv = uv[keep]
    s = sticker_half
    corners3 = np.stack([cen[keep] + s * (x * a1[keep] + y * a2[keep]) for x, y in ((1, 1), (-1, 1), (-1, -1),
                                                                                    (1, -1))], 1)
    corners, _ = cam.project(corners3)
    pad = int(4.0 * max(cfg.align_floor_psf_px, 0.0) + 0.5) + 4
    lo = np.floor(np.minimum(uv.reshape(-1, 2).min(0), corners.reshape(-1, 2).min(0))).astype(int) - pad
    hi = np.ceil(np.maximum(uv.reshape(-1, 2).max(0), corners.reshape(-1, 2).max(0))).astype(int) + pad
    u0, v0 = int(lo[0]) & ~1, int(lo[1]) & ~1                 # even origin keeps the RGGB phase of the full image
    Wc, Hc = int(hi[0]) - u0 + 1, int(hi[1]) - v0 + 1
    cov = _coverage(corners, u0, v0, Hc, Wc)
    s_ideal = _score_at(cov, uv, u0, v0)
    if s_ideal <= 0:
        return 1.0
    b = _gauss_blur(cov, cfg.align_floor_psf_px)
    if cfg.cfa == "RGGB":
        m = np.zeros((Hc, Wc, 3), bool)
        m[0::2, 0::2, 0] = True
        m[0::2, 1::2, 1] = True
        m[1::2, 0::2, 1] = True
        m[1::2, 1::2, 2] = True
        if model == "white":
            M = np.max([_conv3(b * m[..., c], k) for c, k in ((0, _DM_RB), (1, _DM_G), (2, _DM_RB))], 0)
        else:
            M = _conv3(b * m[..., 0], _DM_RB)
    else:
        M = b
    s_cam = _score_at(M, uv, u0, v0)
    return float(min(max(s_cam / s_ideal, cfg.align_floor_kmin), 1.0))


def exposure_cfg(cfg: EstimatorConfig, e: float) -> EstimatorConfig:
    """D47 step 8: the config for a frame taken at exposure factor ``e`` (camera metadata; 1 = design exposure). The
    absolute brightness thresholds (alignment score floor, border-ring floor, too-dark floor) scale with the exposure;
    every relative threshold is unchanged. e = 1 returns ``cfg`` itself."""
    if e == 1.0:
        return cfg
    return replace(cfg, align_min_score=cfg.align_min_score * e, ring_abs=cfg.ring_abs * e,
                   min_intensity=cfg.min_intensity * e)


def align_cameras(images, cams, design: CubeDesign, R, t, cfg: EstimatorConfig,
                  robot_parts=None, exposures=None) -> tuple[list[Camera], list[dict]]:
    """Per-camera image-shift alignment of the projected sticker grid (RGB only; the assumed pose is not changed).

    The shift is the centroid of the plateau of ``shift_scores`` (the score is flat while the sample points stay
    inside the stickers and the ring stays on the border, so the plateau centre, not its first maximum, is taken).
    Returns cameras with the principal point moved by the shift, and per-camera info. A camera whose plateau touches
    the search bound, or whose best score is below ``align_min_score``, is marked with a fault code (its shift is then
    not trusted: bumped camera, large pose error or slip, or no cube in view). With ``align_alias_gap`` > 0 a camera
    whose best score outside the search range (up to about one sticker pitch beyond it) comes close to the in-range
    best is marked "alignment_alias" (the periodic sticker grid can align one pitch off). With ``robot_parts`` and
    ``occlusion_in_alignment``, stickers covered by the robot (at zero shift) are left out of the score.
    ``exposures`` (optional, per camera): exposure factors of the frames (``exposure_cfg``)."""
    cen, nor, a1, a2 = place(design, R, t)
    P = _grid_points(design, cen, a1, a2)
    r = cfg.align_px
    out_cams, infos = [], []
    cfg0 = cfg
    for ci, (img, cam) in enumerate(zip(images, cams)):
        cfg = exposure_cfg(cfg0, exposures[ci] if exposures is not None else 1.0)
        v = cam.pos[None] - cen
        front = (nor * v).sum(1) / np.linalg.norm(v, axis=1) >= cfg.cos_min
        uv, z = cam.project(P[front])
        ok = np.all(z > 0, 1)
        n_rob = 0
        if robot_parts is not None and cfg.occlusion_in_alignment and ok.any():
            occ = OC.occluded(cam, robot_parts, P[front], z, cfg.occlusion_margin_px).any(1)
            n_rob = int((occ & ok).sum())
            ok &= ~occ
        sc = shift_scores(img, uv[ok], r) if ok.sum() >= cfg.align_min_stickers else None
        if sc is None:
            out_cams.append(cam)
            infos.append({"camera": cam.name, "shift_px": [0.0, 0.0], "n_stickers": int(ok.sum()), "fault": None,
                          "n_robot_excluded": n_rob, "note": "too few stickers in view; not aligned"})
            continue
        best = float(sc.max())
        med = float(np.median(sc))
        plateau = sc >= best - cfg.align_plateau * (best - med)
        a_idx, b_idx = np.nonzero(plateau)
        w = sc[plateau] - (best - cfg.align_plateau * (best - med)) + 1e-9
        dv = float((a_idx - r) @ w / w.sum())
        du = float((b_idx - r) @ w / w.sum())
        at_bound = bool(a_idx.min() == 0 or b_idx.min() == 0 or a_idx.max() == 2 * r or b_idx.max() == 2 * r)
        floor = cfg.align_min_score
        kappa = None
        if cfg.align_floor_model:                       # D47 step 15b (OFF by default): optics-aware floor
            fi = np.nonzero(front)[0][ok]
            kappa = floor_kappa(cam, cen[fi], a1[fi], a2[fi], design.sticker_half, uv[ok], r, cfg)
            floor = cfg.align_min_score * kappa
        fault = "alignment_at_bound" if at_bound else ("poor_alignment" if best < floor else None)
        info = {"camera": cam.name, "shift_px": [round(du, 2), round(dv, 2)], "score0": round(float(sc[r, r]), 4),
                "score_best": round(best, 4), "score_median": round(med, 4), "plateau_px": int(plateau.sum()),
                "n_stickers": int(ok.sum()), "n_robot_excluded": n_rob, "fault": fault}
        if kappa is not None:
            info["kappa"] = round(kappa, 4)
            info["floor_eff"] = round(floor, 5)
        if cfg.align_alias_check and cfg.align_alias_mode == "edge" and fault is None:
            info["alias"] = edge_alias_test(img, cam, design, cen, nor, a1, a2, np.nonzero(front)[0][ok], uv[ok],
                                            (du, dv), cfg)
            if fault is None and info["alias"].get("fault"):
                fault = info["fault"] = info["alias"]["fault"]
        elif cfg.align_alias_check and cfg.align_alias_mode != "edge":
            fr_faces = np.array([SLOTS[i][0] for i in np.nonzero(front)[0]])
            pitch = _projected_pitch(uv[ok][:, 0], fr_faces[ok])
            R_ext = int(min(cfg.align_alias_max_px, r + np.ceil(pitch) + 2))
            ext = shift_scores(img, uv[ok], R_ext)
            if ext is None:
                info["alias"] = {"note": "extended search not possible (grid near the image border)"}
                if fault is None:
                    fault = info["fault"] = "alignment_alias_unchecked"
            else:
                inner = np.zeros_like(ext, bool)
                inner[R_ext - r:R_ext + r + 1, R_ext - r:R_ext + r + 1] = True
                b_in, b_out, m_ext = float(ext[inner].max()), float(ext[~inner].max()), float(np.median(ext))
                gap = (b_in - b_out) / max(b_in - m_ext, 1e-9)
                ao, bo = np.unravel_index(np.argmax(np.where(inner, -np.inf, ext)), ext.shape)
                info["alias"] = {"pitch_px": round(pitch, 2), "R_ext": R_ext, "best_in": round(b_in, 4),
                                 "best_out": round(b_out, 4), "best_out_at": [int(bo - R_ext), int(ao - R_ext)],
                                 "gap": round(gap, 3)}
                if gap < cfg.align_alias_gap and fault is None:
                    fault = info["fault"] = "alignment_alias"
        c2 = Camera(cam.name, cam.pos, cam.right, cam.up, cam.forward, cam.f, cam.cx + du, cam.cy + dv, cam.width,
                    cam.height)
        out_cams.append(c2 if fault is None else cam)
        infos.append(info)
    return out_cams, infos


def _shifted(cam: Camera, d) -> Camera:
    return Camera(cam.name, cam.pos, cam.right, cam.up, cam.forward, cam.f, cam.cx + float(d[0]), cam.cy + float(d[1]),
                  cam.width, cam.height)


def _edge_sets(uv_c: np.ndarray, faces: np.ndarray, delta: np.ndarray, pitch_face: dict) -> tuple[np.ndarray,
                                                                                                    np.ndarray]:
    """For a grid move ``delta`` (px): L = stickers whose centre lands on no same-face sticker centre (within half the
    face's pitch); T = stickers on which no same-face sticker lands."""
    L = np.zeros(len(uv_c), bool)
    T = np.zeros(len(uv_c), bool)
    for f in np.unique(faces):
        m = np.nonzero(faces == f)[0]
        d = np.linalg.norm(uv_c[m][:, None] + delta - uv_c[m][None], axis=-1)
        L[m] = d.min(1) > pitch_face[f] / 2
        T[m] = d.min(0) > pitch_face[f] / 2
    return L, T


def edge_alias_test(img, cam: Camera, design: CubeDesign, cen, nor, a1, a2, idx: np.ndarray, uv: np.ndarray, d_in,
                    cfg: EstimatorConfig) -> dict:
    """The step-10 alias check (``align_alias_mode="edge"``; see EstimatorConfig). ``idx``: facelet indices of the
    front-facing in-frame stickers, ``uv``: their projected grid points (n, 17, 2) at zero shift, ``d_in``: the
    in-range plateau shift, ``cfg``: the frame's (exposure-scaled) config. Returns the statistic m, the per-candidate
    numbers and ``fault`` ("alignment_alias", "alignment_alias_unchecked" or None)."""
    r = cfg.align_px
    gate_cfg = replace(cfg, noise_nsig=0.0, cfa_ring_clean_px=0.0) if cfg.align_alias_strict_gates else cfg
    faces = np.array([SLOTS[i][0] for i in idx])
    pitch = _projected_pitch(uv[:, 0], faces)
    pf = {}
    for f in np.unique(faces):
        c = uv[faces == f, 0]
        if len(c) >= 2:
            dd = np.linalg.norm(c[:, None] - c[None], axis=-1)
            dd[np.arange(len(dd)), np.arange(len(dd))] = np.inf
            pf[f] = float(np.median(dd.min(1)))
        else:
            pf[f] = pitch
    R_ext = int(min(cfg.align_alias_max_px, r + np.ceil(cfg.align_alias_pitches * pitch) + 2))
    ext = shift_scores_fast(img, uv, R_ext)
    if ext is None or R_ext <= r:
        return {"note": "extended search not possible", "fault": "alignment_alias_unchecked"}
    inner = np.zeros_like(ext, bool)
    inner[R_ext - r:R_ext + r + 1, R_ext - r:R_ext + r + 1] = True
    b_in, med = float(ext[inner].max()), float(np.median(ext))
    span = max(b_in - med, 1e-9)
    loc = (ext == _max3(ext)) & ~inner & ((ext - med) >= cfg.align_alias_min_rel * span)
    flat = np.where(loc, ext, -np.inf).ravel()
    order = [q for q in np.argsort(flat)[::-1][:cfg.align_alias_ncand] if np.isfinite(flat[q])]
    d_in = np.asarray(d_in, float)
    cam_in = _shifted(cam, d_in)
    acc_in = _sample_camera(img, cam_in, design, cen, nor, a1, a2, gate_cfg)[0][idx]
    uv_c, _ = cam_in.project(cen[idx])
    cands, m = [], np.inf
    for q in order:
        a, b = np.unravel_index(q, ext.shape)
        d = np.array([b - R_ext, a - R_ext], float)
        L, T = _edge_sets(uv_c, faces, d - d_in, pf)
        acc = _sample_camera(img, _shifted(cam, d), design, cen, nor, a1, a2, gate_cfg)[0][idx]
        A, B = int(acc_in[T].sum()), int(acc[L].sum())
        Z = (A - B) / max(A + B, 1)
        g = (b_in - float(ext[a, b])) / span
        mc = Z + cfg.align_alias_lambda * g
        m = min(m, mc)
        cands.append({"shift": [int(d[0]), int(d[1])], "A": A, "B": B, "nT": int(T.sum()), "nL": int(L.sum()),
                      "Z": round(Z, 3), "g": round(g, 3), "m": round(mc, 3)})
    m = float(m) if cands else float("inf")
    return {"mode": "edge", "pitch_px": round(pitch, 2), "R_ext": R_ext, "m": round(m, 4) if cands else None,
            "candidates": cands, "fault": "alignment_alias" if m < cfg.align_alias_margin else None}


def _max3(a: np.ndarray) -> np.ndarray:
    """3 x 3 maximum filter (edge-padded), numpy only."""
    p = np.pad(a, 1, mode="edge")
    out = a.copy()
    for i in range(3):
        for j in range(3):
            out = np.maximum(out, p[i:i + a.shape[0], j:j + a.shape[1]])
    return out


def _image_fault(img: np.ndarray) -> str | None:
    """RGB-only camera health: a (nearly) constant image is a dead / blacked-out camera."""
    if float(img.astype(float).std()) < 2.0:
        return "blank_image"
    return None


def estimate(images: list[np.ndarray], cams: list[Camera], design: CubeDesign, R: np.ndarray, t: np.ndarray,
             model: C.ColourModel, cfg: EstimatorConfig = EstimatorConfig(), robot_parts=None,
             exposures=None) -> Estimate:
    """``robot_parts``: optional list of (n, 3) world-frame point sets of the robot's own geometry from forward
    kinematics of its joint encoders (``occlusion``); never cube state. None = no occlusion mask. ``exposures``:
    optional per-camera exposure factors of the frames (camera metadata, D47 step 8; None = all 1)."""
    if cfg.cfa_by_pixel_format:
        raise ValueError("config has cfa_by_pixel_format=True: resolve it with config_for_pixel_format first")
    pose_info = None
    if cfg.refine_pose:
        R, t, pose_info = refine_pose(images, cams, design, R, t, cfg)
    faults: dict[str, str] = {}
    for img, cam in zip(images, cams):
        f = _image_fault(img)
        if f:
            faults[cam.name] = f
    align_info = None
    cams = list(cams)
    if cfg.align_px > 0:
        cams, align_info = align_cameras(images, cams, design, R, t, cfg, robot_parts, exposures)
        for a in align_info:
            if a["fault"] and a["camera"] not in faults:
                faults[a["camera"]] = a["fault"]
    use = [i for i, c in enumerate(cams) if not (cfg.drop_faulty_cameras and c.name in faults)]
    est = _estimate_at([images[i] for i in use], [cams[i] for i in use], design, R, t, model, cfg,
                       n_cams_total=len(cams), robot_parts=robot_parts,
                       exposures=[exposures[i] for i in use] if exposures is not None else None)
    est.pose_refinement = pose_info
    est.camera_faults = faults
    if align_info is not None:
        by = {a["camera"]: a for a in align_info}
        for pc in est.per_camera:
            pc["alignment"] = by.get(pc["camera"])
        for name in faults:
            if name not in {pc["camera"] for pc in est.per_camera}:
                est.per_camera.append({"camera": name, "dropped": faults[name], "alignment": by.get(name)})
    return est


def _estimate_at(images, cams, design: CubeDesign, R, t, model: C.ColourModel, cfg: EstimatorConfig,
                 n_cams_total: int | None = None, robot_parts=None, exposures=None) -> Estimate:
    K = len(model.names)
    white = model.names.index("U") if "U" in model.names else int(np.argmax(model.albedo.sum(1)))
    cen, nor, a1, a2 = place(design, R, t)
    ll_sum = np.zeros((54, K))
    n_acc = np.zeros(54, int)
    n_other = np.zeros(54, int)
    n_sat = np.zeros(54, int)
    n_robot = np.zeros(54, int)
    pairs = [(model.names.index(a), model.names.index(b)) for a, b in cfg.sat_pairs
             if a in model.names and b in model.names]
    per_cam = []
    for ci, (img, cam) in enumerate(zip(images, cams)):
        cfg_c = exposure_cfg(cfg, exposures[ci] if exposures is not None else 1.0)
        acc, rgb, cosv, code = _sample_camera(img, cam, design, cen, nor, a1, a2, cfg_c, robot_parts)
        idx = np.nonzero(acc)[0]
        n_robot += np.array([c == "robot" for c in code], int)
        info = {"camera": cam.name, "accepted": int(acc.sum()), "gates": dict(Counter(code))}
        if len(idx) == 0:
            per_cam.append(info)
            continue
        x = rgb[idx]
        faces = np.array([SLOTS[i][0] for i in idx])
        tint = np.ones(3)
        for _ in range(cfg.tint_iters + 1):
            cost = np.zeros((len(idx), K))
            g_cam, _ = C.fit_gain(model, x, tint)
            band = tuple(g for g in model.gains if g_cam / cfg.gain_band <= g <= g_cam * cfg.gain_band)
            gains = {"camera": g_cam}
            for f in np.unique(faces):
                m = faces == f
                g, c = C.fit_gain(model, x[m], tint, band)
                cost[m] = c
                gains[str(f)] = g
            face_band = band
            labels = cost.argmin(1)
            tint_new = C.estimate_tint(model, x, white, labels, tint)
            if np.allclose(tint_new, tint, atol=1e-3):
                break
            tint = tint_new
        ll = C.log_likelihoods(model, cost)
        sat = x.max(1) >= cfg.sat_level
        if sat.any() and pairs:
            sat_gains = {}
            for f in np.unique(faces[sat]):
                m = faces == f
                if cfg.sat_profile == "full":            # every model gain, judged by the group's own cost
                    gb = np.array(model.gains, float)
                    tot, _ = C.gain_profile(model, x[m], tint, gb)
                    plaus = gb[tot <= tot.min() + cfg.sat_gain_tol]
                else:                                    # "band": the per-face band, extended above if reached
                    gb = np.array(face_band if face_band else model.gains, float)
                    tot, _ = C.gain_profile(model, x[m], tint, gb)
                    plaus = gb[tot <= tot.min() + cfg.sat_gain_tol]
                    if plaus.max() >= gb.max():        # band-limited or flat at the top: the gain may be higher
                        plaus = np.concatenate([plaus, [g for g in model.gains if g > gb.max()]])
                sat_gains[str(f)] = [round(float(plaus.min()), 3), round(float(plaus.max()), 3)]
                ms = m & sat
                _, cs = C.gain_profile(model, x[ms], tint, plaus)
                best_ll = (-0.5 * cs).max(0)             # (n_sat, K): each class at its most favourable gain
                for ka, kb in pairs:
                    for k in (ka, kb):
                        ll[ms, k] = np.maximum(ll[ms, k], best_ll[:, k])
            info_sat = sat_gains
        else:
            info_sat = {}
        w = np.clip(cosv[idx] / 0.5, 0.3, 1.0)
        is_other = ll.argmax(1) == K
        # dim achromatic samples (a shadowed grey robot part reads like a dim white sticker): "other"
        # reference: the camera's bright level = 90th percentile of the accepted samples' brightest channel
        inten = x.mean(1)
        wl = (ll.argmax(1) == white) & ~is_other
        if wl.any():
            ref_cam = np.percentile(x.max(1), 90)
            for f in np.unique(faces):
                m = faces == f
                ref_f = np.percentile(x[m].max(1), 90)
                is_other |= m & wl & ((inten < cfg.white_min_rel * ref_f) | (inten < cfg.white_min_rel_cam * ref_cam))
        for j, i in enumerate(idx):
            if is_other[j]:
                n_other[i] += 1
                continue
            ll_sum[i] += w[j] * ll[j, :K]
            n_acc[i] += 1
            n_sat[i] += int(sat[j])
        info.update({"tint": [round(float(v), 3) for v in tint], "gains": gains, "other": int(is_other.sum()),
                     "saturated": int(sat.sum()), "saturated_gain_range": info_sat})
        per_cam.append(info)

    post = np.exp(ll_sum - ll_sum.max(1, keepdims=True))
    post /= post.sum(1, keepdims=True)
    srt = np.sort(ll_sum, 1)
    margin = np.where(n_acc > 0, srt[:, -1] - srt[:, -2], 0.0)
    best = ll_sum.argmax(1)
    second = np.argsort(ll_sum, 1)[:, -2]
    pair_sets = [{a, b} for a, b in pairs]
    fac, reason = [], []
    for i in range(54):
        if n_acc[i] == 0:
            fac.append(UNKNOWN)
            reason.append("other" if n_other[i] else ("robot_occluded" if n_robot[i] else "unseen"))
        elif margin[i] < cfg.tau_facelet:
            fac.append(UNKNOWN)
            reason.append("saturated_pair" if n_sat[i] and {int(best[i]), int(second[i])} in pair_sets
                          else "low_margin")
        else:
            fac.append(model.names[best[i]])
            reason.append("ok")

    def result(label, state, why, ncomp=0, problems=(), code=""):
        return Estimate(fac, post, margin, n_acc, reason, label, state, why, ncomp, list(problems), per_cam,
                        loglik=ll_sum, reason_code=code or why.split(" ")[0], class_names=tuple(model.names))

    # 0. no camera delivered any accepted sample (all faulted / dropped / blind): camera fault
    if n_acc.sum() == 0:
        return result(UNKNOWN_LABEL, None, f"camera_fault (no accepted samples from {len(cams)} of "
                                           f"{n_cams_total or len(cams)} cameras)", code="camera_fault")
    # 5. centres: a confident centre of another colour means the assumed cube pose is wrong
    bad = [SLOTS[i][0] + "->" + fac[i] for i in CENTRE_INDICES if fac[i] not in (UNKNOWN, SLOTS[i][0])]
    if bad:
        return result(UNKNOWN_LABEL, None, "centre_mismatch (pose inconsistent)", problems=bad)
    full = [SLOTS[i][0] if i in CENTRE_INDICES else fac[i] for i in range(54)]
    unk = [i for i in range(54) if full[i] == UNKNOWN]
    pair_dom: dict[int, set] = {}
    if cfg.sat_resolve in ("pair_domain", "pair_domain_hue"):
        pair_dom = {i: {model.names[int(best[i])], model.names[int(second[i])]} for i in unk
                    if reason[i] == "saturated_pair"}
    n_free = len(unk) - len(pair_dom)
    counts = Counter(f for f in full if f != UNKNOWN)
    over = {k: v for k, v in counts.items() if v > 9}
    if over:
        return result(UNKNOWN_LABEL, None, "colour_count_exceeded", problems=[f"{k}:{v}" for k, v in over.items()])
    if not unk:
        val = validate(full)
        if val.legal:
            return result(KNOWN_LABEL, "".join(full), "all_facelets_read_legal")
        return result(UNKNOWN_LABEL, None, "illegal_reading", problems=val.problems)
    if n_free > cfg.max_unknown or len(pair_dom) > cfg.sat_pair_max_unknown:
        return result(UNKNOWN_LABEL, None, f"too_many_unknown ({len(unk)})" if not pair_dom else
                      f"too_many_unknown ({n_free} free + {len(pair_dom)} pair-restricted)")
    if pair_dom:                            # D47 step 7: pair-restricted completion (cubie level only)
        legal = legal_completions(full, limit=2, domains=pair_dom)
        if len(legal) == 1 and cfg.sat_resolve == "pair_domain_hue":
            against = [i for i in pair_dom if legal[0][i] != model.names[int(best[i])]]
            if against:
                return result(UNKNOWN_LABEL, None, f"ambiguous (legality forces {len(against)} saturated-pair "
                                                   f"facelet(s) against the hue reading)", 1,
                              problems=[f"{i}:{fac[i]}->{legal[0][i]}" for i in against], code="ambiguous")
        tag = f"{len(unk)} unknown, {len(pair_dom)} pair-restricted"
        if len(legal) == 1:
            return result(KNOWN_LABEL, legal[0], f"completed_by_legality ({tag})", 1)
        if not legal:
            return result(UNKNOWN_LABEL, None, f"no_legal_completion ({tag})")
        return result(UNKNOWN_LABEL, None, f"ambiguous (>=2 legal completions, {tag})", len(legal))
    if cfg.completion == "cubie":
        legal = legal_completions(full, limit=2)
    else:                                   # D47 step-3 brute force over colour permutations (kept for comparison)
        missing = [k for k in model.names for _ in range(9 - counts.get(k, 0))]
        legal = []
        for perm in set(itertools.permutations(missing)):
            cand = list(full)
            for i, f in zip(unk, perm):
                cand[i] = f
            if validate(cand).legal:
                legal.append("".join(cand))
                if len(legal) > 1:
                    break
    if len(legal) == 1:
        return result(KNOWN_LABEL, legal[0], f"completed_by_legality ({len(unk)} unknown)", 1)
    if not legal:
        return result(UNKNOWN_LABEL, None, f"no_legal_completion ({len(unk)} unknown)")
    return result(UNKNOWN_LABEL, None, f"ambiguous (>=2 legal completions, {len(unk)} unknown)", len(legal))
