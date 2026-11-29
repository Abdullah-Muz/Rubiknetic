"""G3 only (P-148 (4)): D25's bit-identical pure-NumPy magnet force callback, for the G3 simulation path.

This is the "tuned" variant of experiments/D25_magnet_speedup/fast_magnets.py (spline "direct", scatter "blas", body
"blas"), copied with the study-only variants removed (the "fused" FITPACK re-implementation and the "bincount" sums).
It evaluates MagnetSystem.apply's force law (src/rubiknetic/cube_physics/magnets.py, pair_forces + apply) with the
same floating-point operations in the same order and fewer Python-level calls:
  * SciPy's compiled FITPACK wrappers `_fitpack.bispeu` / `pardeu` called directly instead of through
    RectBivariateSpline.ev (which calls exactly these with the spline's own tck; checked bit for bit at construction);
  * np.linalg.norm(x, axis=1) -> sqrt(add.reduce(x*x, axis=1)); np.sum -> add.reduce; np.einsum -> c_einsum (the
    computations numpy's wrappers run internally); np.clip(x, 0, 1) -> minimum(maximum(x, 0), 1);
  * the C2 taper with t**3 and t**4 computed once each.
Nothing else changes: the force law (fixed, between the same magnet pairs on specific pieces; P-16), the Verlet
neighbour list, the stats dict (near_perpendicular, clamped_z, max_near_tilt_deg, max_force_N, calls, list_rebuilds,
list_pairs) and the mj_applyFT accumulation are those of the wrapped MagnetSystem object itself (ms._update_list,
ms.stats, ms.scatter, ms.body_sum, ms._buf).

How it is put in place: `patch(ms)` sets `ms.apply` (an instance attribute) to `FastApply(ms).apply`; MagnetSystem's
installed passive callback looks `self.apply` up at call time. In G3, residual_arm.G3TwoArm does this inside
hold.install_magnets during TwoArm's constructor, BEFORE TwoArm wraps ms.apply with its P-130 step counter, so the
counter (steps_without_magnet_force, force_evaluations) counts the fast callback exactly as it counted the original.

Not for G1/G2 scored runs (their FROZEN_PATHS are not touched; nothing here is imported by them).
Equivalence evidence: experiments/G3_env/residual/magnet_equivalence.py and tests/test_g3_magnets.py.
Bit-identity holds for the library versions it was checked on (numpy 2.5.4, scipy 1.18.1, OpenBLAS DYNAMIC_ARCH,
MuJoCo 4.0.1); `_fitpack` is SciPy-private API, hence the construction-time check."""
from __future__ import annotations

import mujoco
import numpy as np
from numpy._core.multiarray import c_einsum
from scipy.interpolate import _fitpack

from rubiknetic.cube_physics import magnets as MG

NAME = "d25_tuned"                  # recorded in G3 records (residual_arm summary "magnet_callback")
cross = MG._cross                   # the original row-wise cross product


def norm_rows(x: np.ndarray) -> np.ndarray:
    """np.linalg.norm(x, axis=1) for a real 2-D array as numpy computes it, without the Python wrapper."""
    return np.sqrt(np.add.reduce(x * x, axis=1))


def cutoff(r: np.ndarray, r1: float, r2: float) -> tuple[np.ndarray, np.ndarray]:
    """magnets._cutoff with the same operations; t**3 and t**4 computed once."""
    t = np.minimum(np.maximum((r - r1) / (r2 - r1), 0.0), 1.0)
    t3, t4 = t ** 3, t ** 4
    w = 1 - (10 * t3 - 15 * t4 + 6 * t ** 5)
    dw = -(30 * t ** 2 - 60 * t3 + 30 * t4) / (r2 - r1)
    dw = np.where((r > r1) & (r < r2), dw, 0.0)
    return w, dw


def _ev3(s, x, y):
    """(value, d/dx, d/dy) of a cubic RectBivariateSpline at points (x, y), via the compiled FITPACK wrappers."""
    tx, ty, c = s.tck
    return (_fitpack.bispeu(tx, ty, c, 3, 3, x, y)[0],
            _fitpack.pardeu(tx, ty, c, 3, 3, 1, 0, x, y)[0],
            _fitpack.pardeu(tx, ty, c, 3, 3, 0, 1, x, y)[0])


def check_splines(splines, n: int = 257) -> None:
    """Raises unless the direct FITPACK calls equal RectBivariateSpline.ev bit for bit on a deterministic point set
    covering each table's domain, its edges and rho = 0 (guards the SciPy-private `_fitpack` call signature)."""
    for s in splines:
        assert tuple(s.degrees) == (3, 3)
        tx, ty = s.tck[0], s.tck[1]
        x = np.concatenate([np.linspace(0.0, tx[-1], n), np.zeros(8), np.full(8, tx[-1])])
        y = np.concatenate([np.linspace(ty[0], ty[-1], n)[::-1], np.linspace(ty[0], ty[-1], 16)])
        mine = _ev3(s, x, y)
        ref = (s.ev(x, y), s.ev(x, y, dx=1), s.ev(x, y, dy=1))
        for a, b in zip(mine, ref):
            if not np.array_equal(a, b):
                raise RuntimeError("direct FITPACK evaluation differs from RectBivariateSpline.ev; "
                                   "g3_magnets cannot be used with this SciPy")


class FastApply:
    """Wraps an existing single-type MagnetSystem; `apply(model, d)` replaces MagnetSystem.apply."""

    def __init__(self, ms: MG.MagnetSystem):
        if ms.composite:
            raise ValueError("g3_magnets supports single-type magnet systems only (G3 uses G2's L0 layout)")
        self.ms, self.mp = ms, ms.mp
        self.mabs, self.c = ms.mp.moment, MG.MU0 / (4 * np.pi)
        self.zmin = ms.mp.length + 0.0001
        self.cos45 = np.cos(np.radians(45))
        self.recording = hasattr(type(ms), "last")
        self.bodies_int = [int(b) for b in ms.bodies]
        check_splines(ms.spline)

    # ------------------------------------------------------------------ the force law (magnets.pair_forces)
    def pair_forces(self, ii, jj, p, n, stats, scatter):
        mp = self.mp
        mabs, c = self.mabs, self.c
        i, j = ii, jj
        zmin = self.zmin
        rv = p[j] - p[i]
        r = norm_rows(rv)
        rh = rv / r[:, None]
        ni, nj = n[i], n[j]
        m1, m2 = mabs * ni, mabs * nj
        a1 = c_einsum("ij,ij->i", m1, rh)
        a2 = c_einsum("ij,ij->i", m2, rh)
        mm = c_einsum("ij,ij->i", m1, m2)
        wf, dwf = cutoff(r, mp.far_r1, mp.far_r2)
        cr3 = c / r ** 3
        Ud = cr3 * (mm - 3 * a1 * a2)
        U = float(np.add.reduce(wf * Ud))
        F2 = (3 * c / r ** 4)[:, None] * (a1[:, None] * m2 + a2[:, None] * m1 + mm[:, None] * rh
                                         - 5 * (a1 * a2)[:, None] * rh)
        F2 = wf[:, None] * F2 - (dwf * Ud)[:, None] * rh
        cr3c = cr3[:, None]
        B1 = cr3c * (3 * a1[:, None] * rh - m1)
        B2 = cr3c * (3 * a2[:, None] * rh - m2)
        wfc = wf[:, None]
        T2 = wfc * cross(m2, B1)
        T1 = wfc * cross(m1, B2)
        cosn = c_einsum("ij,ij->i", ni, nj)
        near = r < mp.r2
        par = near & (np.abs(cosn) > self.cos45)
        if stats is not None:
            stats["near_perpendicular"] += int(np.count_nonzero(near & ~par))
        k = np.flatnonzero(par)
        if len(k):
            ax = ni[k]
            s = np.sign(cosn[k])
            u = s[:, None] * nj[k]
            rk = rv[k]
            z = c_einsum("ij,ij->i", rk, ax)
            lat = rk - z[:, None] * ax
            rho = norm_rows(lat)
            az = np.abs(z)
            if stats is not None:
                stats["clamped_z"] += int(np.count_nonzero(az < zmin))
                tilt = float(np.degrees(np.arccos(min(1.0, float(np.abs(cosn[k]).min())))))
                stats["max_near_tilt_deg"] = max(stats["max_near_tilt_deg"], tilt)
            azc = np.maximum(az, zmin)
            zon = (az >= zmin).astype(float)
            sig = np.where(z >= 0, 1.0, -1.0)
            mu = c_einsum("ij,ij->i", u, ax)
            v = c_einsum("ij,ij->i", u, lat)
            S0, SA, SB, SD = self.ms.spline
            C0, C0r, C0z = _ev3(S0, rho, azc)
            A, Ar, Az = _ev3(SA, rho, azc)
            B, Br, Bz = _ev3(SB, rho, azc)
            D, Dr, Dz = _ev3(SD, rho, azc)
            q = 1.0 - mu * mu                           # the original expressions, verbatim (operation order matters)
            C = C0 + sig * A * v + 0.5 * B * q + 0.5 * D * v * v
            C_r = C0r + sig * v * Ar + 0.5 * q * Br + 0.5 * v * v * Dr
            C_z = (C0z + sig * v * Az + 0.5 * q * Bz + 0.5 * v * v * Dz) * zon
            C_v = sig * A + D * v
            C_mu = -B * mu
            w, dw = cutoff(r[k], mp.r1, mp.r2)
            U += float(np.add.reduce(s * w * C))
            lat_hat = np.where(rho[:, None] > 1e-12, lat / np.maximum(rho, 1e-12)[:, None], 0.0)
            grad = s[:, None] * ((dw * C)[:, None] * rh[k]
                                 + w[:, None] * (C_r[:, None] * lat_hat + (C_z * sig)[:, None] * ax
                                                 + C_v[:, None] * (u - mu[:, None] * ax)))
            F2k = F2[k] - grad
            F2[k] = F2k
            g_u = (s * w)[:, None] * (C_v[:, None] * lat + C_mu[:, None] * ax)
            T2k = T2[k] - cross(u, g_u)
            T2[k] = T2k
            T1[k] = -cross(rk, F2k) - T2k
        Si, Sj = scatter
        F = Sj @ F2 - Si @ F2
        T = Sj @ T2 + Si @ T1
        if stats is not None:
            stats["max_force_N"] = max(stats["max_force_N"], float(np.abs(F).max()))
        return F, T, U

    # ------------------------------------------------------------------ the callback (magnets.MagnetSystem.apply)
    def forces(self, p, n, stats: bool = False):
        ms = self.ms
        ms._update_list(p)
        F, T, U = self.pair_forces(ms.ii, ms.jj, p, n, ms.stats if stats else None, ms.scatter)
        if stats and self.recording:
            ms.last = (p.copy(), F.copy(), T.copy(), U)
        return F, T, U

    def apply(self, model: mujoco.MjModel, d: mujoco.MjData) -> None:
        ms = self.ms
        xpos = d.xpos
        R = d.xmat[ms.body].reshape(-1, 3, 3)                       # MagnetSystem.world without the einsum wrapper
        p = xpos[ms.body] + c_einsum("nij,nj->ni", R, ms.p_loc)
        n = c_einsum("nij,nj->ni", R, ms.d_loc)
        F, T, _ = self.forces(p, n, stats=True)
        ms.stats["calls"] += 1
        Tt = T + cross(p - xpos[ms.body], F)
        Fb = ms.body_sum @ F
        Tb = ms.body_sum @ Tt
        buf = ms._buf
        buf[:] = 0.0
        applyFT = mujoco.mj_applyFT
        for kk, b in enumerate(self.bodies_int):
            applyFT(model, d, Fb[kk], Tb[kk], xpos[b], b, buf)      # accumulates into buf, as MagnetSystem.apply
        d.qfrc_passive[:] += buf


def patch(ms: MG.MagnetSystem) -> FastApply:
    """Route ms's installed passive callback (install() looks up ms.apply at call time) to a FastApply."""
    fa = FastApply(ms)
    ms.apply = fa.apply
    return fa
