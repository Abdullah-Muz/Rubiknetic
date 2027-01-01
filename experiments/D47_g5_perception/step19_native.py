"""D47 step 19 (DEVELOPMENT; UNSCORED): sticker edges measured on the camera's own colour samples. A Bayer camera samples each colour at
one pixel in four (red, blue) or two (green); the other values in the picture are interpolated, and that interpolation is what
scatters the edge positions of ``edge_pose.measure`` (STEP19_RESULTS.md). Here one blurred step is fitted per sticker edge, only to
pixels that really carry the colour used. Input besides the picture: the declared pixel format (RGGB, red at even row and column of
the full picture), which the plan allows. numpy and scipy only.
"""
from __future__ import annotations

import numpy as np
from scipy.special import ndtr

import step18_rig_fit as RF

SIGMA = 0.6                 # blur of an edge in px: lens 0.5 and the pixel's own width 0.29
HALF = 7                    # half size of the pixel window
G_GAIN = 1.4                # green has twice the samples


class NativeCrop(RF.Crop):
    """Use with ``EdgeConfig(per_edge=1, span=0.0)``: one value per sticker edge, at its middle."""

    def measure(self, e: dict, rng_px: float, cfg, points=None, iters: int = 5):
        im = self.im if self.im.dtype != np.uint8 else self.im.astype(np.float32) / np.float32(255.0)
        H, W = im.shape[:2]
        uv, n = e["uv"], e["n"]
        N, rows = len(uv), np.arange(len(uv))
        # the sticker is a sheared rectangle in the picture: length and shear of an edge from an edge that crosses it
        T = np.stack([-n[:, 1], n[:, 0]], 1)
        cross = np.abs(T @ n.T) * (e["facelet"][:, None] == e["facelet"][None])
        j = cross.argmax(1)
        known = cross[rows, j] > 0.3
        length = e["inside_px"][j] / np.maximum(cross[rows, j], 0.3)
        den = (T[j] * n).sum(1)
        shear = np.where(np.abs(den) > 0.2, (T[j] * T).sum(1) / np.where(np.abs(den) > 0.2, den, 1.0), 0.0)
        half = np.minimum(0.35 * length, HALF - 2.0)[:, None]
        back, fwd = np.minimum(0.5 * e["inside_px"], 4.0)[:, None], np.clip(e["border_px"] - 0.8, 1.0, 3.0)[:, None]
        g = np.arange(-HALF, HALF + 1)
        gx, gy = (x.ravel() for x in np.meshgrid(g, g))
        c0 = np.floor(uv).astype(int)
        col, row = c0[:, :1] + gx, c0[:, 1:] + gy
        dx, dy = col + 0.5 - uv[:, :1], row + 0.5 - uv[:, 1:]
        s = dx * n[:, :1] + dy * n[:, 1:]
        t = -dx * n[:, 1:] + dy * n[:, :1] - s * shear[:, None]
        use = (col >= 0) & (row >= 0) & (col < W) & (row < H) & (np.abs(t) <= half) & (s > -back - rng_px - 0.5) & (s < fwd + rng_px + 0.5)
        ci, ri = col.clip(0, W - 1), row.clip(0, H - 1)
        # colour: the brightest inside the sticker, with a preference for green
        rgb = im[ri, ci]
        core = use & (s < -1.0) & (s > -back)
        lev = (rgb * core[..., None]).sum(1) / np.maximum(core.sum(1), 1)[:, None]
        ch = (lev * [1.0, G_GAIN, 1.0]).argmax(1)
        R, C, k = (row + self.y0) % 2, (col + self.x0) % 2, ch[:, None]
        use &= np.where(k == 0, (R == 0) & (C == 0), np.where(k == 2, (R == 1) & (C == 1), R != C))
        pick = np.argsort(~use, axis=1, kind="stable")[:, :max(int(use.sum(1).max(initial=0)), 1)]
        s, use = s[rows[:, None], pick], use[rows[:, None], pick]
        v = rgb[rows[:, None], pick, k]
        d, a, b = np.zeros(N), lev[rows, ch], np.zeros(N)
        chi, cnt = np.full(N, np.inf), np.zeros(N, int)
        for _ in range(iters):
            x = s - d[:, None]
            m = use & (x > -back) & (x < fwd)
            cnt = m.sum(1)
            x = x / SIGMA
            p = ndtr(-x)
            r = v - b[:, None] - (a - b)[:, None] * p
            J = np.stack([p, 1 - p, (a - b)[:, None] * np.exp(-0.5 * x ** 2) / (SIGMA * np.sqrt(2 * np.pi))], 2) * m[..., None]
            A = np.einsum("nki,nkj->nij", J, J) + np.diag([1e-4, 1e-4, 1e-7])
            y = np.linalg.solve(A, np.einsum("nki,nk->ni", J, r)[..., None])[..., 0]
            chi = np.sqrt((r ** 2 * m).sum(1) / np.maximum(cnt - 3, 1))
            a, b, d = a + y[:, 0], b + y[:, 1], np.clip(d + np.clip(y[:, 2], -0.6, 0.6), -rng_px - 0.5, rng_px + 0.5)
        ok = known & (cnt >= 7) & (a - b >= cfg.contrast_min) & (b <= cfg.border_ratio * a) & (np.abs(d) <= rng_px) & (chi <= 0.10 * (a - b))
        return np.where(np.isfinite(d), d, 0.0), ok & np.isfinite(d)
