"""D66: rough chance of a turn above 2.0 degrees, from the swing that the rule foretells and the leftovers of turns with a similar swing (INFERENCE; UNSCORED). Writes results/risk.json."""
from __future__ import annotations

import json

import numpy as np

import swing as W

NEAR, LIMIT, HALF, QUARTER = 25, 2.0, 1.6, 4.4                                       # turns with a similar swing; degrees; half and quarter turns in an ordinary tour (32 and 88 in 20)


def main() -> None:
    R = W.rows()
    p = W.fit(R)
    X = np.array([W.swing(p, r["q"], r["side"], r["W"], r["c0"])[:2] for r in R])
    V = np.array([r["w"] for r in R])
    n = np.linalg.norm(X, axis=1)
    u = X / n[:, None]
    along, across = (V[:, :2] * u).sum(1) - n, u[:, 0] * V[:, 1] - u[:, 1] * V[:, 0]
    half, flight, tour, rot = (np.array(v) for v in ([r["q"] == 2 for r in R], [r["cell"] for r in R], [r["tour"] for r in R], [r["rot"] for r in R]))
    ten = np.array([r["set"] == "AIM3" for r in R])

    def chance(i, pool):
        j = pool[np.argsort(abs(n[pool] - n[i]))[:NEAR]]
        f = np.clip(n[i] / np.maximum(n[j], 0.5), 0.7, 1.5)
        return float((np.sqrt((n[i] + along[j] * f) ** 2 + (across[j] * f) ** 2 + V[j, 2] ** 2) > LIMIT).mean())
    G = {"half turn, without the angle": half & (flight != "aimed"), "half turn, with the angle, ten tours": half & (flight == "aimed") & ten, "half turn, with the angle, all": half & (flight == "aimed"), "quarter turn": ~half}
    ch, out, rng = {}, {"per turn": {}}, np.random.default_rng(66)
    for k, m in G.items():
        ch[k] = np.array([chance(i, np.flatnonzero(half == half[i])) if m[i] else np.nan for i in range(len(R))])
        out["per turn"][k] = {"turns": int(m.sum()), "reckoned above 2.0": round(float(np.nanmean(ch[k])), 4), "seen above 2.0": int((rot[m] > LIMIT).sum()), "seen above 1.5": int((rot[m] > 1.5).sum())}

    def drawn(k):
        T_ = sorted(set(tour[G[k]]))
        return np.array([np.concatenate([ch[k][(tour == t) & G[k]] for t in rng.choice(T_, len(T_))]).mean() for _ in range(3000)])
    Q = drawn("quarter turn")
    for k in list(G)[:3]:
        H = drawn(k)
        out[k] = {f"at least one in {t} ordinary tours": [round(float(1 - (1 - np.nanmean(ch[k])) ** (HALF * t) * (1 - np.nanmean(ch["quarter turn"])) ** (QUARTER * t)), 2), *np.percentile(1 - (1 - H) ** (HALF * t) * (1 - Q) ** (QUARTER * t), [2.5, 97.5]).round(2).tolist()] for t in (10, 24)}
    # the same with the rule and its leftovers fitted again in every draw (the swings stay): this is the wider range that the second reader asked for
    feat = [np.c_[W.P @ (W.Rz(r["q"], 100 * p[1], 100 * p[2]) - np.eye(3)) @ (W.P @ r["c0"]), *(-W.P @ (W.Rz(r["q"], 100 * p[1], 100 * p[2]) - np.eye(3)) @ (W.P @ r["W"].T @ np.eye(3)[a]) * (r["side"] == s) for s in W.SIDES for a in W.ROOM[s])][:2] for r in R]
    F, Y, names = np.array(feat), V[:, :2], sorted(set(tour))
    place = {t: np.flatnonzero(tour == t) for t in names}
    ends = {k: {10: [], 24: []} for k in list(G)[:2]}
    for _ in range(600):
        i = np.concatenate([place[t] for t in rng.choice(names, len(names))])
        b = np.linalg.lstsq(F[i].reshape(-1, F.shape[2]), Y[i].ravel(), rcond=None)[0]
        x = F[i] @ b
        n_ = np.linalg.norm(x, axis=1)
        u_ = x / n_[:, None]
        al, ac, z, h = (Y[i] * u_).sum(1) - n_, u_[:, 0] * Y[i][:, 1] - u_[:, 1] * Y[i][:, 0], V[i, 2], half[i]

        def one(sel, pool):
            v = []
            for a in sel:
                j = pool[np.argsort(abs(n_[pool] - n_[a]))[:NEAR]]
                f = np.clip(n_[a] / np.maximum(n_[j], 0.5), 0.7, 1.5)
                v.append((np.sqrt((n_[a] + al[j] * f) ** 2 + (ac[j] * f) ** 2 + z[j] ** 2) > LIMIT).mean())
            return float(np.mean(v)) if v else np.nan
        quarter = one(np.flatnonzero(~h), np.flatnonzero(~h))
        for k in ends:
            hh = one(np.flatnonzero(G[k][i]), np.flatnonzero(h))
            for t in (10, 24):
                ends[k][t].append(1 - (1 - hh) ** (HALF * t) * (1 - quarter) ** (QUARTER * t))
    for k in ends:
        out[k]["95 % range with the rule fitted again in every draw"] = {f"{t} tours": np.nanpercentile(ends[k][t], [2.5, 97.5]).round(2).tolist() for t in (10, 24)}
    (W.HERE / "results/risk.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
