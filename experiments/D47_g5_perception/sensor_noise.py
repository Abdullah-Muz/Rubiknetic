"""D47 step 12 item 1 (UNSCORED; SIMULATOR SIDE): physically motivated camera sensor model for the existing renders
(decision brief B1 / pre-registration placeholder PH-1). 2026-12-19.

This module belongs to the camera SIMULATION (like the renderer), not to the estimator: it turns a noiseless rendered
8-bit image into what a machine-vision camera would deliver. The estimator never imports it.

Model (EMVA 1288 linear camera model; FACT for the equations, see SOURCES):
  mu_y = K (mu_e + mu_d)                                     (EMVA 1288 R4.0 Linear, eq. 5)
  sigma_e^2 = mu_e   (photon shot noise is Poisson)           (eq. 13)
  sigma_y^2 = K^2 (sigma_d^2 + sigma_e^2) + sigma_q^2,  sigma_q^2 = 1/12 DN^2   (eq. 14)
  spatial nonuniformity: DSNU1288 (dark offset s.d., e-), PRNU1288 (gain s.d., relative)   (eqs. 66-68)

Per frame and colour channel c (all ASSUMPTIONs are listed in ASSUMPTIONS below):
  1. mean irradiance image  m_c = render_c (DN, linear; optional exposure factor already in the render or applied
     digitally to an unclipped render), optionally blurred by a Gaussian PSF of sigma ``blur_px`` (defocus / lens);
  2. optional Bayer RGGB mosaic: each photosite keeps one channel;
  3. electrons  n_c = Poisson( m_c / 255 * N_fs * qe_rel_c * (1 + PRNU map) ) + DSNU map + N(0, sigma_d^2),
     N_fs = full_scale_e / 10^(gain_db / 20) electrons map to 255 DN (8-bit output full scale; at 0 dB the
     saturation capacity), the photosite well clips at full_scale_e;
  4. digital value  y = n_c * 255 / N_fs / qe_rel_c  (white balance restores each channel's mean) + dark_offset_dn;
  5. optional bilinear demosaic (if Bayer); 6. round to integer DN and clip to [0, 255] (8-bit, no JPEG / no lossy
     compression anywhere).
Exposure: the D47 auto-exposure emulation renders a shorter exposure as proportionally fewer DN at fixed gain, so the
same light collects proportionally fewer electrons and photon shot noise rises relative to the signal (SNR ~ sqrt(n)).

Randomness: per frame ``rng_frame`` (shot + read noise); per camera ``pattern`` (PRNU / DSNU fixed-pattern maps, the
same for every frame of that camera within one noise seed). Keys are set by the caller (evaluate_noise.py).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import convolve, gaussian_filter

SOURCES = {
    "EMVA1288_R4_linear": {
        "cite": "EMVA Standard 1288, Release 4.0 Linear, 16 June 2021, European Machine Vision Association "
                "(CC 4.0 BY-ND; cited, not copied)",
        "url": "https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf", "accessed": "2026-12-19",
        "establishes": "linear camera model eq. (5); Poisson shot noise eq. (13); total temporal variance eq. (14) "
                       "with sigma_q^2 = 1/12 DN^2; DSNU1288 / PRNU1288 eqs. (66)-(68). Read at the source (text "
                       "extracted from the PDF)."},
    "FLIR_BFS-U3-50S5": {
        "cite": "Teledyne FLIR, Blackfly S BFS-U3-50S5, 'EMVA 1288 Imaging Performance' web page (Sony IMX264, "
                "3.45 um, 12-bit ADC, 20 C, ISP disabled)",
        "url": "https://softwareservices.flir.com/BFS-U3-50S5/latest/EMVA/EMVA.html", "accessed": "2026-12-19",
        "establishes": "mono: temporal dark noise 2.16 e-, saturation capacity 11085 e-, QE 65.08 % (525 nm); "
                       "colour: QE blue 48.62 % (470 nm), green 59.20 % (525 nm), red 45.52 % (630 nm), temporal "
                       "dark noise 2.19 e-, saturation capacity 11101 e-, gain 0.17 e-/ADU."},
    "FLIR_BFS-U3-122S6": {
        "cite": "Teledyne FLIR, Blackfly S BFS-U3-122S6, 'EMVA 1288 Imaging Performance' web page (Sony IMX304, "
                "3.45 um, page dated 11/6/2023)",
        "url": "https://softwareservices.flir.com/BFS-U3-122S6/latest/EMVA/EMVA.html", "accessed": "2026-12-19",
        "establishes": "corroboration: temporal dark noise 2.28 / 2.23 e- (mono / colour), saturation capacity "
                       "10917 / 10951 e-."},
    "MV_BVS_CA-BN4-0246ZC": {
        "cite": "MATRIX VISION (Balluff), BVS CA-BN4-0246ZC, EMVA 1288 Data Sheet m0999 (release 3.1 measurement, "
                "08.04.2022; Sony IMX530, 2.74 um, global shutter, gain 0 dB, black level 0.1)",
        "url": "https://assets.balluff.com/EMVA1288/PDF/emva1288_report_BVS-CA-BN4-0246ZC_short.pdf",
        "accessed": "2026-12-19",
        "establishes": "three operating points (468 / 535 / 630 nm): K 0.408-0.409 DN/e- (12-bit), temporal dark "
                       "noise 2.19-2.20 e-, saturation capacity 9503-9683 e-, DSNU1288 0.34-0.36 e-, PRNU1288 "
                       "0.69-0.74 %."},
}

ASSUMPTIONS = (
    "A-N1 one output pixel (640 x 480) = one photosite of the stated well capacity (no binning or downscaling; "
    "binning k x k would lower relative shot noise by k): conservative.",
    "A-N2 the MuJoCo render is linear in irradiance (fixed-function lighting, no gamma; consistent with the step-8 "
    "emulation check) and 255 DN = the 8-bit output full scale = saturation capacity at 0 dB gain.",
    "A-N3 rendered pixels that are already clipped (255) stay clipped (the true scene value is unknown).",
    "A-N4 dark current is negligible at millisecond exposures (not taken from a source).",
    "A-N5 analog gain (+12 dB pessimistic, +24 dB stress) scales the electrons per DN; read noise in electrons is kept "
    "at the 0 dB value (not taken from a source; real sensors usually have lower input-referred read noise at high "
    "gain, so this is conservative).",
    "A-N6 the uncorrected dark offset (0 / 1 / 3 / 3 DN), the Gaussian blur (0 / 0.5 / 1.0 / 1.5 px) and the doubled "
    "PRNU at pessimistic and stress are judgement ranges, not measured values.",
    "A-N7 colour: per-channel quantum efficiency relative to green from the FLIR colour column, white balance applied "
    "digitally after the photosite; Bayer RGGB + bilinear demosaic where enabled (no other ISP processing).",
    "A-N8 (D59 W-9, 2026-12-22; off by default) white-balance error: a digital gain per channel after the photosite; a full pixel is "
    "clipped first and multiplied then, so a gain below 1 gives a tinted grey below 255.",
    "A-N9 (D59 W-9; off by default) corner darkening: light factor 1 / (1 + a r^2)^2 (cos^4-like) around ``vignette_centre``, the same "
    "for all colours, applied to the light before photon noise and after the blur. Pixels already clipped in the render stay clipped "
    "(A-N3), so a clipped corner is not darkened.",
)


@dataclass(frozen=True)
class SensorConfig:
    name: str
    full_scale_e: float             # electrons at 255 DN at 0 dB (saturation capacity)
    read_noise_e: float             # temporal dark noise sigma_d (e-)
    dsnu_e: float = 0.0             # DSNU1288 (e-), fixed pattern per camera
    prnu: float = 0.0               # PRNU1288 (relative), fixed pattern per camera
    qe_rel: tuple = (1.0, 1.0, 1.0)  # (R, G, B) quantum efficiency relative to green
    gain_db: float = 0.0
    dark_offset_dn: float = 0.0     # uncorrected mean dark signal (black level) in output DN
    blur_px: float = 0.0            # Gaussian PSF sigma (px); 0 = none
    bayer: bool = False             # RGGB mosaic + bilinear demosaic
    wb_error: tuple = (1.0, 1.0, 1.0)   # (R, G, B) applied / correct white-balance gain (A-N8); 1 = no error
    corner_darkening: float = 0.0   # share of the light missing in the image corner (A-N9); 0 = none
    vignette_centre: tuple | None = None    # (x, y) in px; None = image centre

    def __post_init__(self):
        if len(self.wb_error) != 3 or not all(0.0 < g < 10.0 for g in self.wb_error):
            raise ValueError("wb_error needs three positive gains")
        if not 0.0 <= self.corner_darkening < 1.0:
            raise ValueError("corner_darkening must be in [0, 1)")

    @property
    def n_fs(self) -> float:
        """Electrons that map to 255 DN at this gain."""
        return self.full_scale_e / 10 ** (self.gain_db / 20.0)


# Colour QE relative to green, FLIR BFS-U3-50S5C (IMX264 colour): R 45.52 / 59.20, B 48.62 / 59.20.
QE_IMX264C = (round(45.52 / 59.20, 4), 1.0, round(48.62 / 59.20, 4))

LEVELS = {
    # low: best case; mono-like ideal 3-channel camera, largest verified well, lowest verified PRNU / DSNU, no blur.
    "low": SensorConfig("low", full_scale_e=11085.0, read_noise_e=2.16, dsnu_e=0.34, prnu=0.0069),
    # nominal: colour Bayer camera at 0 dB with the verified IMX530 / IMX264-colour figures (smallest well, largest
    # read noise / PRNU / DSNU of the cited points), 1 DN uncorrected offset, mild 0.5 px blur.
    "nominal": SensorConfig("nominal", full_scale_e=9503.0, read_noise_e=2.20, dsnu_e=0.36, prnu=0.0074,
                            qe_rel=QE_IMX264C, dark_offset_dn=1.0, blur_px=0.5, bayer=True),
    # pessimistic: nominal + 12 dB analog gain (4x fewer electrons per DN), doubled PRNU, 3 DN offset, 1 px blur.
    "pessimistic": SensorConfig("pessimistic", full_scale_e=9503.0, read_noise_e=2.20, dsnu_e=0.36, prnu=0.0148,
                                qe_rel=QE_IMX264C, gain_db=12.0, dark_offset_dn=3.0, blur_px=1.0, bayer=True),
    # stress (diagnostic only, no pass line): + 24 dB (16x fewer electrons per DN), 1.5 px blur.
    "stress": SensorConfig("stress", full_scale_e=9503.0, read_noise_e=2.20, dsnu_e=0.36, prnu=0.0148,
                           qe_rel=QE_IMX264C, gain_db=24.0, dark_offset_dn=3.0, blur_px=1.5, bayer=True),
}
LEVEL_INDEX = {"low": 1, "nominal": 2, "pessimistic": 3, "stress": 4}


def bayer_masks(h: int, w: int) -> np.ndarray:
    """(h, w, 3) bool: RGGB pattern (R at even row / even col, B at odd / odd, G elsewhere)."""
    m = np.zeros((h, w, 3), bool)
    m[0::2, 0::2, 0] = True
    m[0::2, 1::2, 1] = True
    m[1::2, 0::2, 1] = True
    m[1::2, 1::2, 2] = True
    return m


_K_G = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], float) / 4.0
_K_RB = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], float) / 4.0


def demosaic_bilinear(mosaic: np.ndarray, masks: np.ndarray) -> np.ndarray:
    """Standard bilinear demosaic of an RGGB mosaic (float, (h, w)); returns (h, w, 3)."""
    out = np.empty(mosaic.shape + (3,), float)
    for c, k in ((0, _K_RB), (1, _K_G), (2, _K_RB)):
        out[..., c] = convolve(mosaic * masks[..., c], k, mode="mirror")
    return out


def light_factor(cfg: SensorConfig, h: int, w: int) -> np.ndarray:
    """(h, w) share of the light that reaches each pixel (A-N9). The farthest image corner gets 1 - corner_darkening."""
    cx, cy = cfg.vignette_centre if cfg.vignette_centre is not None else ((w - 1) / 2.0, (h - 1) / 2.0)
    y, x = np.mgrid[0:h, 0:w]
    r2 = (x - cx) ** 2 + (y - cy) ** 2
    far = max((u - cx) ** 2 + (v - cy) ** 2 for u in (0, w - 1) for v in (0, h - 1))
    a = ((1.0 - cfg.corner_darkening) ** -0.5 - 1.0) / far
    return 1.0 / (1.0 + a * r2) ** 2


def colour_temperature_error(red: float, blue: float, light: str) -> tuple:
    """``wb_error`` of a camera whose white balance is set for another colour temperature than that of the light: red and blue shift in
    opposite directions, green is fixed (decision of the main session, 2026-12-23). ``red``, ``blue``: size of the shift, e.g. 0.04.
    ``light`` "warmer" than the setting: red too strong, blue too weak; "colder": the other way round. Green or magenta errors are not covered."""
    if not (0.0 < red < 1.0 and 0.0 < blue < 1.0) or light not in ("warmer", "colder"):
        raise ValueError("two sizes between 0 and 1, and 'warmer' or 'colder'")
    s = 1.0 if light == "warmer" else -1.0
    return (1.0 + s * red, 1.0, 1.0 - s * blue)


def pattern_maps(cfg: SensorConfig, shape: tuple, rng: np.random.Generator) -> dict:
    """Fixed-pattern maps of one camera: PRNU gain (relative) and DSNU offset (e-) per photosite and channel."""
    return {"prnu": rng.standard_normal(shape) * cfg.prnu, "dsnu": rng.standard_normal(shape) * cfg.dsnu_e}


def apply(img: np.ndarray, cfg: SensorConfig | None, rng_frame: np.random.Generator, pattern: dict | None,
          exposure_scale: float = 1.0) -> np.ndarray:
    """Noisy 8-bit image from a noiseless render ``img`` (uint8 or float DN, (h, w, 3)). ``exposure_scale`` < 1
    digitally shortens the exposure of the render first (exact for unclipped pixels: the scene is linear).
    ``cfg`` None returns the (scaled) render rounded to uint8 (the noiseless reference)."""
    m = img.astype(float) * float(exposure_scale)
    if cfg is None:
        return np.clip(np.rint(m), 0, 255).astype(np.uint8)
    if cfg.blur_px > 0:
        m = np.stack([gaussian_filter(m[..., c], cfg.blur_px, mode="nearest") for c in range(3)], -1)
    h, w, _ = m.shape
    qe = np.array(cfg.qe_rel, float)
    lam = m / 255.0 * cfg.n_fs * qe[None, None, :]                    # mean signal electrons per channel
    if cfg.corner_darkening > 0:                                      # A-N9
        lam = lam * light_factor(cfg, h, w)[..., None]
    if pattern is not None:
        lam = lam * (1.0 + pattern["prnu"])
    lam = np.clip(lam, 0.0, None)
    n = rng_frame.poisson(lam).astype(float)
    n = n + rng_frame.standard_normal(n.shape) * cfg.read_noise_e
    if pattern is not None:
        n = n + pattern["dsnu"]
    n = np.minimum(n, cfg.full_scale_e)                               # photosite well capacity
    y = n * (255.0 / cfg.n_fs) / qe[None, None, :]                    # DN, white balanced
    y = np.where(m >= 255.0, np.maximum(y, 255.0), y)                 # A-N3: a clipped render stays at full scale
    if tuple(cfg.wb_error) != (1.0, 1.0, 1.0):                        # A-N8
        y = np.minimum(y, 255.0) * np.array(cfg.wb_error, float)[None, None, :]
    if cfg.bayer:
        masks = bayer_masks(h, w)
        y = demosaic_bilinear((y * masks).sum(-1), masks)
    y = y + cfg.dark_offset_dn
    return np.clip(np.rint(y), 0, 255).astype(np.uint8)


def predicted_sigma_dn(mean_dn: float, cfg: SensorConfig) -> float:
    """EMVA eq. (14) for one green channel, no Bayer / blur / fixed pattern: temporal s.d. in output DN."""
    k = 255.0 / cfg.n_fs
    return float(np.sqrt(k ** 2 * (cfg.read_noise_e ** 2 + mean_dn / k) + 1.0 / 12.0))
