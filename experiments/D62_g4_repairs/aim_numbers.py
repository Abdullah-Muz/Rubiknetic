"""D62, numbers behind DESIGN_AIM_V1.md: which small turn of arm A's hand at the receive, what it should do on paper, hours, chances of the rule (PROPOSAL; UNSCORED; on paper; no MuJoCo; 2026-12-24).

  python -B aim_numbers.py FOLDER        prints JSON
FOLDER: the reviewer's scripts docs/crooked_cube_2026-12-24/ (branch g5-d59-review2, a4d190a4) after ``get.py`` has written rec.pkl there. They are used unchanged: events, reckoning of the crookedness, fixed push per side.
The fixed numbers come from D10 and PR2 only; they are tried on the half turns of PR3. Nothing here is a program for a run.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

os.chdir(sys.argv[1])
sys.path.insert(0, ".")
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("m.py", encoding="utf-8").read().split('for hold in("c1",):')[0])            # events, build, addT, model, fitw, pred, P2, HN, O

CLIP, NEED, SLOW, USUAL = 1.0, 0.25, 22, 15                                                   # degrees; part of the mean square; seconds of computing per simulated second
STEP1 = [("s28164", "t2"), ("s28164", "t6"), ("s28163", "t4"), ("s28163", "t8")]
STEP2 = [("s28167", "t2"), ("s28166", "t4"), ("s28171", "t2"), ("s28171", "t10"), ("s28171", "t14"), ("s28169", "t2"), ("s28169", "t6"), ("s28169", "t16"), ("s28169", "t18")]
CHOSEN = STEP1 + STEP2
TRIAL = ("s28171", "t2")
seq = addT(build("c1"))
OLD, NEW = [x for x in seq if x[1]["set"] != "PR3"], [x for x in seq if x[1]["set"] == "PR3"]
half = lambda s, q=True: [r for t, r in s if t == "turn" and r["half"] == q]  # noqa: E731
F, Fq = fitw(half(OLD), "ck"), fitw(half(OLD, False), "ck")
KEEP, PAIR, CARRY = model(OLD, False)                                                         # without the joint sensors: the angle follows from the plan alone


def wanted() -> dict:
    """Per half turn of PR3: how much the crookedness should change so that the expected twist is zero (arm A's axes, degrees, across the approach only)."""
    key, out = None, {}
    for t, r in NEW:
        k = (r["set"], r["tour"])
        if k != key:
            key, c, had = k, np.zeros(3), False
        if t == "pair":
            c, had = r["W"].T @ (KEEP * (r["W"] @ (r["Tm"] @ c)) + PAIR.get((r["frm"], r["to"]), 0 * KEEP)), True
        elif t == "turn":
            if r["half"]:
                goal = -(P2 @ r["WT"].T @ F[2][r["side"]]) / F[0]
                out[(r["tour"], r["tag"])] = {"r": r, "d": goal - P2 @ c, "receive_before": had}
            c = c + pred(r, F if r["half"] else Fq, c)
        else:
            c = c + CARRY.get(("carry", r["kc"]), 0 * KEEP)
    return out


D = wanted()
cut = lambda d: d * min(1.0, CLIP / max(np.linalg.norm(d), 1e-9))  # noqa: E731
as_kept = lambda r, d: r["WT"].T @ (KEEP * (r["WT"] @ d))  # noqa: E731    (the hand's turn goes into the cube as a pair of handoffs keeps crookedness: 0.46, 0.89, 0.84 about the room's x, y, z)


def sizes(k, slope, follow, scatter=0.0, rng=None):
    r = D[k]["r"]
    w = r["w"] - slope * np.r_[follow(r, cut(D[k]["d"]))[:2], 0]
    if scatter:
        w = w + np.r_[rng.normal(0, scatter, 2), 0]
    return float(np.linalg.norm(r["w"])), float(np.linalg.norm(w))


gone = lambda P: 1 - sum(b * b for _, b in P) / sum(a * a for a, _ in P)  # noqa: E731


def by_tour(P):
    T = defaultdict(list)
    for k, v in P.items():
        T[k[0]].append(v)
    return T


def word(P) -> str:
    T = by_tour(P)
    g, least = gone(P.values()), min(gone([v for t in T if t != o for v in T[t]]) for o in T)
    return "stop" if max(b for _, b in P.values()) > 2 else "helps enough" if g >= NEED and least > 0 else "does not help" if g <= 0.1 else "not decided"


def chances(draw, n=4000, seed=886031) -> dict:
    rng, W, G, Q = np.random.default_rng(seed), Counter(), [], []
    for _ in range(n):
        slope, normal, across, scatter = draw(rng)
        follow = lambda r, d: np.array([across * d[0], normal * d[1], 0])  # noqa: E731
        q = sum(follow(None, cut(D[k]["d"])) @ cut(D[k]["d"]) for k in STEP1) / sum(cut(D[k]["d"]) @ cut(D[k]["d"]) for k in STEP1)
        Q.append(q)
        if q < 0.5:
            W["the hand does not carry the cube along"] += 1
            continue
        P = {k: sizes(k, slope, follow, scatter, rng) for k in CHOSEN}
        W[word(P)] += 1
        G.append(gone(P.values()))
    return {"percent": {k: round(100 * v / n) for k, v in W.most_common()}, "carried_along_5_50_95": np.percentile(Q, [5, 50, 95]).round(2).tolist(), "G_5_50_95": np.percentile(G, [5, 50, 95]).round(2).tolist()}


def cost() -> dict:
    out, T = {}, defaultdict(list)
    tours = {(o["set"], o["tour"]): o for o in O}
    for k in CHOSEN:
        t = {n: v for n, v, *_ in tours[("PR3", k[0])]["pe"]}
        r = D[k]["r"]
        a, e = t[f"T1_{r['k']}"], t.get(f"H6_{r['k'] + 1}") or t[f"TR_{k[1]}"]
        T[k[0]].append((a, e - a, k[1]))
    for t, L in T.items():
        s = max(a for a, *_ in L) + sum(b for _, b, _ in L)
        out[t] = {"half_turns": [x[2] for x in L], "simulated_s": round(s), "branches_s": [round(b) for _, b, _ in L]}
    return out


def tours_s(k) -> float:
    t = {n: v for n, v, *_ in next(o for o in O if o["tour"] == k[0])["pe"]}
    r = D[k]["r"]
    return t[f"H6_{r['k'] + 1}"]


if __name__ == "__main__":
    P = {k: sizes(k, -F[0], as_kept) for k in CHOSEN}
    C = cost()
    first = {t: v for t, v in C.items() if t in {k[0] for k in STEP1}}
    alone = tours_s(TRIAL)
    s1, s2, s0 = sum(v["simulated_s"] for v in first.values()), sum(v["simulated_s"] for t, v in C.items() if t not in first), alone
    hours = {n: {"simulated_s": s, "usual": round(s * USUAL / 3600, 1), "slow": round(s * SLOW / 3600, 1)} for n, s in (("trial", s0), ("step 1", s1), ("step 2", s2), ("together", s0 + s1 + s2))}
    big = sorted(CHOSEN, key=lambda k: -P[k][0])[:3]
    T = by_tour(P)
    rng = np.random.default_rng(1)
    draws = [gone([v for i in rng.integers(0, len(T), len(T)) for v in T[list(T)[i]]]) for _ in range(3000)]
    print(json.dumps({
        "fixed_numbers_from_D10_and_PR2": {"slope_of_twist_on_crookedness": round(F[0], 2), "push_per_side_room": {s: np.round(v, 2).tolist() for s, v in F[2].items()}, "goal_per_side_room": {s: np.round(-v / F[0], 2).tolist() for s, v in F[2].items()},
                                           "kept_through_a_pair_room_xyz": np.round(KEEP, 2).tolist(), "added_by_a_pair_room": {"-".join(k): np.round(v, 2).tolist() for k, v in PAIR.items()}, "kinds_of_carry": len([k for k in CARRY if k[0] == "carry"])},
        "hand": {f"{t} {g}": {"side": D[(t, g)]["r"]["side"], "move": D[(t, g)]["r"]["move"], "hand_across_and_about_pad_normal_deg": np.round(-cut(D[(t, g)]["d"])[:2], 2).tolist(), "size_deg": round(float(np.linalg.norm(cut(D[(t, g)]["d"]))), 2),
                               "without_the_limit_deg": round(float(np.linalg.norm(D[(t, g)]["d"])), 2)} for t, g in CHOSEN},
        "paper_twist_deg_record_and_aimed": {f"{t} {g}": [round(x, 2) for x in P[(t, g)]] for t, g in CHOSEN},
        "paper": {"gone": round(gone(P.values()), 2), "range_95": np.percentile(draws, [2.5, 97.5]).round(2).tolist(), "without_one_tour": {o: round(gone([v for t in T if t != o for v in T[t]]), 2) for o in T}, "step_1_only": round(gone([P[k] for k in STEP1]), 2),
                  "step_2_only": round(gone([P[k] for k in STEP2]), 2), "smaller_in": [sum(y < x for x, y in P.values()), len(P)], "largest": [round(max(x for x, _ in P.values()), 2), round(max(y for _, y in P.values()), 2)],
                  "three_largest": [" ".join(k) for k in big], "their_part_of_the_mean_square": round(sum(P[k][0] ** 2 for k in big) / sum(x * x for x, _ in P.values()), 2), "gone_without_them": round(gone([P[k] for k in CHOSEN if k not in big]), 2),
                  "all_19_half_turns_of_PR3_after_a_receive": round(gone([sizes(k, -F[0], as_kept) for k in D if D[k]["receive_before"]]), 2)},
        "tours": C, "hours": hours,
        "chances": {"by paper, with what I do not know drawn (slope 0.8 to 1.5; carried along 0.85 +- 0.15 and 0.5 +- 0.25; scatter 0.15 degrees)": chances(lambda g: (g.uniform(.8, 1.5), *np.clip([g.normal(.85, .15), g.normal(.5, .25)], [.2, 0], 1.1), .15)),
                    "half as strong as on paper": chances(lambda g: (.6, .85, .5, .15), 1500), "the cube follows, the twist does not answer": chances(lambda g: (0.0, .85, .5, .3), 1500)}}, indent=1))
