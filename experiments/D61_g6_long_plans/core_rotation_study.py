"""D61: what makes the cube turn in arm A's grip during a turn, and how likely is a value above 2.0 degrees? (DEVELOPMENT; UNSCORED; 2026-12-24)

  python -B core_rotation_study.py cause ROOT              mechanism: found on D10 and PR2, tested on PR3
  python -B core_rotation_study.py seeds ROOT              the same sequence with different seeds (development tours)
  python -B core_rotation_study.py chance ROOT STUDY.json  20 clean scored tours and one solve of 20 turns, for several tails

ROOT: a checkout with the records (only read). STUDY: D49 results/reading_solver_study_2026-12-24.json (share of half turns). Prints JSON. No MuJoCo.

Measured (``two_arm.py`` 754, 844-849): the core's orientation in arm A's gripper frame, before arm B settles and closes against after B's way back; the angle between the two.
Everything here comes from ``phase_end_core_pose``: the same readings at the end of the phases TA (B at the cube, still open) and TURN.

The tilt rule (from G3, ``rca_core_physics``): arm B rolls about its own axis b; the layer turns about the cube's axis c. If c is tilted against b by a small angle, a stiff B
would have to turn the held cube by Rot(b, a) Rot(c, -a), about 2 sin(a/2) times the tilt: 1.41 times for a quarter turn, 2 times for a half turn.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from collections import defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import arm_b_last_joint as L  # noqa: E402
import numpy as np  # noqa: E402
from joint_kinematics import about, rotvec  # noqa: E402

from rubiknetic.cube_logic import parse as L_parse  # noqa: E402

LIMIT = 2.0
NORMAL = {"U": (0, 0, 1), "D": (0, 0, -1), "R": (1, 0, 0), "L": (-1, 0, 0), "F": (0, -1, 0), "B": (0, 1, 0)}
ANGLE = {1: -90.0, 2: -180.0, 3: 90.0}
Q = {"": 1, "2": 2, "'": 3}
RIGHT = [np.round(about(a, k * np.pi / 2) @ about(b, m * np.pi / 2)) for a in np.eye(3) for b in np.eye(3) for k in range(4) for m in range(4)]


def crooked(R) -> np.ndarray:
    """Rotation vector (degrees) from the nearest straight position of the cube in a gripper: x, y = pad normal, z = approach."""
    return np.degrees(rotvec(R @ max(RIGHT, key=lambda m: np.trace(m.T @ R)).T))


def forced(b, c, a: float) -> np.ndarray:
    return np.degrees(rotvec(about(b, a) @ about(c, -a)))


def turns(root: Path) -> list:
    rows = []
    for name, rec, plan in L.tours(root):
        pe, k, seen, n = rec["phase_end_core_pose"], 0, set(), 0
        for i, o in enumerate(plan["ops"]):
            if o["op"] in ("a_receive", "b_receive"):
                k += 1
            if o["op"] != "turn":
                continue
            tag = f"t{k}"
            while tag in seen:
                tag += "+"
            seen.add(tag)
            log = rec["turn_logs"].get(tag)
            if log is None or "move" not in log or f"TURN_{tag}" not in pe:
                break
            n += 1
            A0, B0, A1 = (np.array(pe[p][s]["R"]) for p, s in ((f"TA_{tag}", "A"), (f"TA_{tag}", "B"), (f"TURN_{tag}", "A")))
            m, q = log["move"], Q[log["face"][1:]]
            a, c, b, z = np.radians(ANGLE[q]), A0 @ np.array(NORMAL[log["face"][0]], float), -(A0 @ B0.T)[:, 2], np.array([0, 0, 1.0])
            seen_rot = np.degrees(rotvec(A1 @ A0.T))
            assert abs(np.linalg.norm(seen_rot) - m["core_rot_deg"]) < 1e-6
            side = log.get("side", "+x")
            rows.append({"set": name, "tour": rec["trial_id"], "hold": rec["hold"], "tag": tag, "move": log["face"], "side": side, "q": q, "rot": m["core_rot_deg"], "seen": seen_rot,
                         "forced": forced(b, c, a), "unit": np.array([forced(about([0, 1, 0], np.radians(1)) @ z, z, a), forced(about([1, 0, 0], np.radians(1)) @ z, z, a)]),
                         "tilt": float(np.degrees(np.arccos(min(1.0, c @ b)))), "cube_part": c - z, "arm_part": b - z, "in_A": crooked(A0), "number": n, "handoffs": k,
                         "since_grip": pe[f"TA_{tag}"]["t"] - ((pe.get(f"R4_{k}") or {}).get("t") or 0.0), "after_carry": bool(i and plan["ops"][i - 1]["op"] == "carry"),
                         "torque": m["ft_tau_z_max_Nm"], "pads_mm": m["pen_pad_mm"], "way_back_torque": m["j7_budget_used_Nm"], "way_back_rot": m["rollback_rot_deg"], "miss_mm": m["grasp_err_mm"]})
    return rows


# ---- cause ---------------------------------------------------------------------------------------------------------------------------------------
def fit(kinds, train, test) -> dict:
    """Linear rule for the two components across arm A's approach axis; share of the summed squares explained in both sets."""
    def X(R, ax):
        return np.array([[*(r["forced"][ax:ax + 1] if "tilt" in kinds else []), *(-r["in_A"][ax:ax + 1] if "crooked" in kinds else []), *(r["unit"][:, ax] if "constant" in kinds else [])] for r in R])
    out, co = {}, []
    P = {"found_on": [], "tested_on": []}
    for ax in (0, 1):
        b = np.linalg.lstsq(X(train, ax), np.array([r["seen"][ax] for r in train]), rcond=None)[0]
        co.append(np.round(b, 3).tolist())
        P["found_on"].append(X(train, ax) @ b)
        P["tested_on"].append(X(test, ax) @ b)
    for k, R in (("found_on", train), ("tested_on", test)):
        O, p = np.array([r["seen"][:2] for r in R]), np.array(P[k]).T
        out[k] = {"explained": round(float(1 - ((O - p) ** 2).sum() / (O ** 2).sum()), 2), "correlation_of_size": round(float(np.corrcoef(np.linalg.norm(p, axis=1), [r["rot"] for r in R])[0, 1]), 2)}
    return {**out, "factors": co}


def cause(root: Path) -> dict:
    R = turns(root)
    old, new = [r for r in R if r["set"] != "PR3"], [r for r in R if r["set"] == "PR3"]
    corr = lambda f, S: round(float(np.corrcoef([f(r) for r in S], [r["rot"] for r in S])[0, 1]), 2)  # noqa: E731
    F = {"half turn": lambda r: r["q"] == 2, "tilt between B's axis and the face axis": lambda r: r["tilt"], "tilt x 2 sin(a/2)": lambda r: np.linalg.norm(r["forced"]),
         "cube crooked in A's grip, size": lambda r: np.linalg.norm(r["in_A"]), "cube crooked about A's pad normal": lambda r: abs(r["in_A"][1]), "number of the turn": lambda r: r["number"],
         "handoffs before": lambda r: r["handoffs"], "time since A's grip": lambda r: r["since_grip"], "directly after a carry": lambda r: r["after_carry"], "turning torque at B's wrist": lambda r: r["torque"],
         "pads pressed in": lambda r: r["pads_mm"], "B off its target": lambda r: r["miss_mm"], "torque of B's way back": lambda r: r["way_back_torque"], "cube's turn during the way back": lambda r: r["way_back_rot"]}
    names = {"tilt": ("tilt",), "crooked in A": ("crooked",), "tilt + crooked": ("tilt", "crooked"), "tilt + constant": ("tilt", "constant"), "all three": ("tilt", "crooked", "constant")}
    groups = defaultdict(list)
    for r in R:
        groups[f"{r['hold']}, {'half' if r['q'] == 2 else 'quarter'}, {r['side']}"].append(r["rot"])
    ho = lambda lo, hi, h: [r for r in R if lo <= r["handoffs"] <= hi and r["hold"] == h]  # noqa: E731
    top = sorted(R, key=lambda r: -r["rot"])[:12]
    part = np.array([np.degrees([np.linalg.norm(r["cube_part"][:2]), np.linalg.norm(r["arm_part"][:2])]) for r in R])
    axis = np.array([r["seen"] ** 2 for r in R]).sum(0)
    return {"turns": len(R), "correlation_with_size": {k: {"D10+PR2": corr(f, old), "PR3": corr(f, new)} for k, f in F.items()},
            "rules_found_on_D10_PR2": {k: fit(v, old, new) for k, v in names.items()}, "rules_found_on_PR3": {k: fit(v, new, old) for k, v in names.items()},
            "groups": {k: {"n": len(v), "mean": round(float(np.mean(v)), 2), "max": round(max(v), 2)} for k, v in sorted(groups.items())},
            "by_handoffs_before": {h: {f"{a}-{b}": {"n": len(x), "rotation": round(float(np.mean([r["rot"] for r in x])), 2), "crooked": round(float(np.mean([np.linalg.norm(r["in_A"]) for r in x])), 2),
                                                     "tilt": round(float(np.mean([r["tilt"] for r in x])), 2)} for a, b in ((0, 0), (1, 4), (5, 10), (11, 25)) if (x := ho(a, b, h))} for h in ("c1", "straddle")},
            "share_of_squares_by_axis_of_A": dict(zip(("x", "pad normal", "approach"), (axis / axis.sum()).round(2).tolist())),
            "tilt_from_cube_in_A_and_from_the_arms_deg": part.mean(0).round(2).tolist(),
            "largest": [{"tour": f"{r['set']} {r['tour']} {r['tag']}", "hold": r["hold"], "move": r["move"], "side": r["side"], "rotation": round(r["rot"], 2), "tilt": round(r["tilt"], 2), "forced": round(float(np.linalg.norm(r["forced"])), 2),
                         "seen": r["seen"].round(2).tolist()} for r in top]}


# ---- seeds ---------------------------------------------------------------------------------------------------------------------------------------
def seeds(root: Path) -> dict:
    E, out = root / "experiments", {}
    fixed = [("29899", "D26_handoff_pilot/turn_dev4/tour_29899_c1.json"), ("28124", "D26_handoff_pilot/turn_pilot/tour_28124_c1.json"), ("28126", "D26_handoff_pilot/turn_pilot/tour_28126_c1.json"),
             ("29889", "D26_handoff_pilot/turn_dev4/tour_29889_straddle.json"), ("28125", "D26_handoff_pilot/turn_pilot/tour_28125_straddle.json"), ("28127", "D26_handoff_pilot/turn_pilot/tour_28127_straddle.json")]
    val = lambda f: {f"{k} {t['move']['move']}": round(t["move"]["core_rot_deg"], 3) for k, t in json.loads((E / f).read_bytes())["turn_logs"].items()}  # noqa: E731
    for hold, S in (("c1", fixed[:3]), ("straddle", fixed[3:])):
        v = {s: val(f) for s, f in S}
        M = np.array([list(x.values()) for x in v.values()])
        out[hold] = {"turns": {k: [x[k] for x in v.values()] for k in v[S[0][0]]}, "sd_between_seeds": round(float(np.sqrt(M.var(0, ddof=1).mean())), 3), "sd_between_turns": round(float(M.mean(0).std(ddof=1)), 3),
                     "largest_range_between_seeds": round(float((M.max(0) - M.min(0)).max()), 3)}
    D = "D28_g4_planner/seq_dev/"
    same = {s: val(D + f) for s, f in (("28128", "c3/tour_28128_c1.json"), ("28130", "faults/tour_28130_c1_TF1.json"), ("28131", "faults/tour_28131_c1_TF2.json"), ("28133", "faults/tour_28133_c1_TF4.json"), ("28134", "faults/tour_28134_c1_TF5.json"))}
    out["U' D R2 B' R2 B2, c1, first turns"] = same
    rep = {f: val(D + f) for f in ("c3/tour_28129_straddle.json", "s4_regress/tour_28129_straddle.json", "p185/regress/tour_28129_straddle.json")}
    first = list(rep.values())
    out["same_seed_again"] = {"runs": len(rep), "identical": all(all(a[k] == first[0][k] for k in a) for a in first)}
    return out


# ---- chance --------------------------------------------------------------------------------------------------------------------------------------
def tails(tours: list, sides: dict) -> dict:
    """Chance of at least one turn above the limit among ``sides`` = {(half turn?, side): number of turns}, for several shapes of the tail."""
    from scipy import optimize, stats
    counts = {h: sum(n for (hh, _), n in sides.items() if hh == h) for h in (True, False)}
    half = np.array([r for t in tours for h, _, r in t if h])
    quarter = np.array([r for t in tours for h, _, r in t if not h])
    both, n = np.concatenate([half, quarter]), counts[True] + counts[False]
    out = {}

    def two(name, sf):
        p = sf(half) * counts[True] + sf(quarter) * counts[False]
        out[name] = 1 - np.exp(-p) if p < 0.05 else 1 - (1 - sf(half)) ** counts[True] * (1 - sf(quarter)) ** counts[False]

    two("Rayleigh", lambda x: np.exp(-LIMIT ** 2 / (x ** 2).mean()))
    two("Weibull", lambda x: (lambda c, s: float(np.exp(-(LIMIT / s) ** c)))(*(lambda c: (c, (x ** c).mean() ** (1 / c)))(optimize.brentq(lambda c: (x ** c * np.log(x)).sum() / (x ** c).sum() - 1 / c - np.log(x).mean(), 0.2, 20))))
    two("gamma", lambda x: (lambda k: float(stats.gamma.sf(LIMIT, k, scale=x.mean() / k)))((lambda s: (3 - s + np.sqrt((s - 3) ** 2 + 24 * s)) / (12 * s))(np.log(x.mean()) - np.log(x).mean())))
    two("lognormal", lambda x: float(stats.norm.sf((np.log(LIMIT) - np.log(x).mean()) / np.log(x).std())))
    stay = 1.0
    for (h, side), m in sides.items():
        x = np.array([r for t in tours for hh, s, r in t if (hh, s) == (h, side)])
        if len(x) < 4:                       # too few in this drawing of tours: the whole size group stands in
            x = half if h else quarter
        stay *= (1 - float(stats.norm.sf((LIMIT - x.mean()) / x.std(ddof=1)))) ** m
    out["normal, per side and size"] = 1 - stay
    for u in (0.8, 1.0):
        e = both[both > u] - u
        out[f"exponential above {u}"] = 1 - (1 - len(e) / len(both) * np.exp(-(LIMIT - u) / e.mean())) ** n if len(e) else 0.0
    e = both[both > 0.8] - 0.8
    if len(e) > 5:                           # generalised Pareto, probability-weighted moments
        x = np.sort(e)
        b0, b1 = x.mean(), (x * (1 - (np.arange(1, len(x) + 1) - 0.35) / len(x))).mean()
        k = b0 / (b0 - 2 * b1) - 2
        s = 2 * b0 * b1 / (b0 - 2 * b1)
        z = 1 - k * (LIMIT - 0.8) / s
        out["generalised Pareto above 0.8"] = 1 - (1 - len(e) / len(both) * (max(z, 0.0) ** (1 / k) if abs(k) > 1e-6 else np.exp(-(LIMIT - 0.8) / s))) ** n
    return out


def likelihood(tours: list) -> dict:
    """Log-likelihood per shape with its number of free values (half and quarter turns each with their own)."""
    from scipy import stats
    out = {}
    for name, d, k in (("Rayleigh", stats.rayleigh, 2), ("Weibull", stats.weibull_min, 4), ("gamma", stats.gamma, 4), ("lognormal", stats.lognorm, 4)):
        ll = 0.0
        for h in (True, False):
            x = np.array([r for t in tours for hh, _, r in t if hh == h])
            ll += d.logpdf(x, *d.fit(x, floc=0)).sum()
        out[name] = {"log_likelihood": round(float(ll), 1), "aic": round(float(2 * k - 2 * ll), 1)}
    return out


def chance(root: Path, study: Path, draws: int = 1000) -> dict:
    R = turns(root)
    by = lambda S: [[(r["q"] == 2, r["side"], r["rot"]) for r in S if (r["set"], r["tour"]) == t] for t in sorted({(r["set"], r["tour"]) for r in S})]  # noqa: E731
    c1 = by([r for r in R if r["hold"] == "c1"])
    P = L.M.LP.FrozenPlanner()

    def planned(seqs, before_fault=False):
        n = defaultdict(float)
        for m in seqs:
            for s in P.plan(m, L.M.RL.START_GRASP)["steps"]:
                if s["kind"] == "turn":
                    n[s["edge"][3] == 2, s["face_dir"]] += 1
                    if before_fault:         # the fault comes after the first turn; this turn is judged for certain
                        break
        return dict(n)

    clean = planned([L.random_scramble(6, s + 500000) for s in L.SCORED if s < 33500])
    fault = planned([L.random_scramble(6, s + 500000) for s in L.SCORED if s >= 33500], True)
    sol = [L_parse(r["solution"]) for r in json.loads(study.read_bytes())["uniform"]["rows"][:100]]
    jobs = {"20 clean scored tours": clean, "the same and the first turn of the 10 fault tours": {k: clean.get(k, 0) + fault.get(k, 0) for k in {*clean, *fault}},
            "one solve of a random state": {k: v / len(sol) for k, v in planned(sol).items()}}
    rng, out = np.random.default_rng(886000), {}
    boot = [[c1[i] for i in rng.integers(0, len(c1), len(c1))] for _ in range(draws)]
    for name, cnt in jobs.items():
        best, all_ = tails(c1, cnt), defaultdict(list)
        for b in boot:
            for k, v in tails(b, cnt).items():
                all_[k].append(v)
        out[name] = {"turns": {f"{'half' if h else 'quarter'}, {s}": round(v, 1) for (h, s), v in sorted(cnt.items(), key=str)}, "chance": {k: {"best": round(float(v), 3), "95%": np.percentile(all_[k], [2.5, 97.5]).round(3).tolist()} for k, v in best.items()}}
    old = by([r for r in R if r["hold"] == "c1" and r["set"] != "PR3"])
    pr3 = [r for r in R if r["set"] == "PR3"]
    cnt = defaultdict(int)
    for r in pr3:
        cnt[r["q"] == 2, r["side"]] += 1
    n = sum(map(len, c1))
    two = {(False, s): clean.get((False, s), 0) + 2 * clean.get((True, s), 0) for s in ("+x", "+y", "-y")}
    ten = {k: v / 2 for k, v in clean.items()}
    pick = lambda d: {k: round(float(v), 3) for k, v in d.items() if k in ("Rayleigh", "Weibull", "normal, per side and size", "exponential above 1.0")}  # noqa: E731
    up = 1 - 0.05 ** (1 / n)
    more = {f"{int(p * 100)} %": int(np.ceil(np.log(0.05) / np.log((1 - p) ** (1 / 120)))) for p in (0.5, 0.2, 0.1, 0.05)}
    return {"c1": {"tours": len(c1), "turns": n, "above_1.0": sum(r > 1 for t in c1 for *_, r in t), "above_1.5": sum(r > 1.5 for t in c1 for *_, r in t), "above_2.0": sum(r > 2 for t in c1 for *_, r in t)},
            **out, "20 clean tours, every half turn made as two quarter turns": pick(tails(c1, two)), "10 clean tours like the scored ones": pick(tails(c1, ten)), "fit": likelihood(c1),
            "without_any_shape": {"turn_rate_upper_95": round(up, 4), "20_tours_upper_95": round(1 - (1 - up) ** 120, 3), "tour_rate_upper_95": round(1 - 0.05 ** (1 / len(c1)), 3),
                                  "20_tours_upper_95_by_tours": round(1 - 0.05 ** (20 / len(c1)), 3), "20_tours_with_a_uniform_prior_on_the_tour_rate": round(1 - (len(c1) + 1) / (len(c1) + 21), 2)},
            "turns_without_any_above_2_needed_to_show_a_chance_below": more,
            "found_on_D10_PR2_then_PR3": {"expected_chance_of_one_above_2_in_PR3": {k: round(float(v), 2) for k, v in tails(old, cnt).items()}, "seen_in_PR3": sum(r["rot"] > 2 for r in pr3)}}


if __name__ == "__main__":
    what = {"cause": cause, "seeds": seeds, "chance": chance}[sys.argv[1]]
    print(json.dumps(what(*map(Path, sys.argv[2:])), indent=1))
