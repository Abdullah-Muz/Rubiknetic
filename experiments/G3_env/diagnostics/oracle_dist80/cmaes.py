"""Minimal (mu/mu_w, lambda)-CMA-ES with the default constants of Hansen, "The CMA Evolution Strategy: A Tutorial"
(arXiv:1604.00772, 2016), Table 1 and Fig. 2 (no restarts, no boundary handling: the caller clips actions).
Deterministic given its numpy Generator. Oracle FROZEN.md §4: x0 = 0, sigma0 = 0.3, lambda = 10, mu = 5."""
from __future__ import annotations

import numpy as np


class CMAES:
    def __init__(self, x0, sigma0: float, lam: int, mu: int, rng: np.random.Generator):
        n = len(x0)
        self.n, self.lam, self.mu, self.rng = n, int(lam), int(mu), rng
        self.m, self.sigma = np.array(x0, float), float(sigma0)
        w = np.log(mu + 0.5) - np.log(np.arange(1, mu + 1))
        self.w = w / w.sum()
        self.mueff = 1.0 / float(np.sum(self.w ** 2))
        me = self.mueff
        self.cc = (4 + me / n) / (n + 4 + 2 * me / n)
        self.cs = (me + 2) / (n + me + 5)
        self.c1 = 2 / ((n + 1.3) ** 2 + me)
        self.cmu = min(1 - self.c1, 2 * (me - 2 + 1 / me) / ((n + 2) ** 2 + me))
        self.damps = 1 + 2 * max(0.0, np.sqrt((me - 1) / (n + 1)) - 1) + self.cs
        self.chiN = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
        self.pc, self.ps = np.zeros(n), np.zeros(n)
        self.C, self.B, self.D = np.eye(n), np.eye(n), np.ones(n)
        self.g = 0

    def ask(self) -> np.ndarray:
        z = self.rng.standard_normal((self.lam, self.n))
        return self.m + self.sigma * (z * self.D) @ self.B.T              # x = m + sigma * B D z

    def tell(self, X: np.ndarray, f) -> None:
        X, f = np.asarray(X, float), np.asarray(f, float)
        idx = np.argsort(f, kind="stable")[: self.mu]
        old = self.m.copy()
        Y = (X[idx] - old) / self.sigma
        self.m = old + self.sigma * (self.w @ Y)
        yw = self.w @ Y
        n, cs, cc, me = self.n, self.cs, self.cc, self.mueff
        Cinvh = self.B @ np.diag(1.0 / self.D) @ self.B.T
        self.ps = (1 - cs) * self.ps + np.sqrt(cs * (2 - cs) * me) * (Cinvh @ yw)
        self.g += 1
        hsig = (np.linalg.norm(self.ps) / np.sqrt(1 - (1 - cs) ** (2 * self.g)) / self.chiN) < (1.4 + 2 / (n + 1))
        self.pc = (1 - cc) * self.pc + hsig * np.sqrt(cc * (2 - cc) * me) * yw
        rank_mu = (Y.T * self.w) @ Y
        self.C = ((1 - self.c1 - self.cmu) * self.C
                  + self.c1 * (np.outer(self.pc, self.pc) + (1 - hsig) * cc * (2 - cc) * self.C)
                  + self.cmu * rank_mu)
        self.sigma *= float(np.exp((cs / self.damps) * (np.linalg.norm(self.ps) / self.chiN - 1)))
        self.C = np.triu(self.C) + np.triu(self.C, 1).T
        d2, self.B = np.linalg.eigh(self.C)
        self.D = np.sqrt(np.maximum(d2, 1e-20))


def _selftest() -> None:
    """Validation V4 (FROZEN.md §7): converges on a shifted 12-D ellipsoid from x0 = 0, sigma0 = 0.3."""
    rng = np.random.default_rng([11, 0, 0])
    target = np.linspace(-0.8, 0.8, 12)
    scale = np.logspace(0, 2, 12)
    es = CMAES(np.zeros(12), 0.3, 10, 5, rng)
    for _ in range(400):
        X = es.ask()
        es.tell(X, [float(np.sum(scale * (x - target) ** 2)) for x in X])
    err = float(np.max(np.abs(es.m - target)))
    print("CMAES_SELFTEST", {"generations": es.g, "max_abs_err": err, "sigma": es.sigma})
    assert err < 1e-6, err


if __name__ == "__main__":
    _selftest()
