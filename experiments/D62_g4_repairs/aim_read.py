"""D62, aiming (P-243): what may be seen of the trial and of step 1, and nothing more (DEVELOPMENT; UNSCORED; 2026-12-24). No MuJoCo.

Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot;
it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

  python -B aim_read.py check --job NAME --code CODE --out DIR      prints "complete: yes" or what is missing, and "hard stop: no" or its kinds
  python -B aim_read.py step1 --code CODE --out DIR                 the report after step 1, prints JSON
  python -B aim_read.py step2 --code CODE --out DIR                 the report after step 2 (P-246), prints JSON: the only place where the twist is read out. It refuses before all nine half turns are complete

After ``check`` and ``step1``:

Shown (page, section 4): how the cube lies in arm A's hand after arm B has left and before the turn, branch against record, across the pads and about the pads' normal apart; grip widths; smallest pad forces; contacts; how far
the cube moves in both handoffs; the checks for receive and release; hard stops; hours. NOT shown and not printed anywhere: the twist of the turn, the cube's direction after the turn or after the next handoff, G, the slope.
The files are read for the hard stops too, but of those only the kind is named ("a turn above 2.0 degrees"), never a value.
"""
from __future__ import annotations

import sys

sys.modules.setdefault("mujoco", None)
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import copy  # noqa: E402
import itertools  # noqa: E402
import json  # noqa: E402
from collections import defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "D61_g6_long_plans"), str(HERE.parents[1] / "src")]
import aim_replay as A  # noqa: E402
import press_files as F  # noqa: E402
import press_read as Q  # noqa: E402

FOLLOWS, NAMED = 0.5, 0.25                                          # page, section 6
AXES = ("across the pads", "about the pads' normal")
SENTENCE = ("Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make "
            "the twist during a half turn smaller, it does not make the cube lie straighter.")
KINDS = {"5.2 core-rot": "a turn above 2.0 degrees", "5.3 handoff-pose": "the cube moved too far in a handoff", "5.3 support": "the cube was not held", "5.3 contacts": "a foreign contact", "5.3 penetration": "the cube's pieces press into each other"}


def rotation(R1, R0) -> np.ndarray:
    return Q.rotvec(np.asarray(R1, float) @ np.asarray(R0, float).T) * 180 / np.pi


def merged(old: dict, raw: dict) -> dict:
    """The record with everything that the branch made in place of the same phases, so that G4's own judge can be asked."""
    new = copy.deepcopy(old)
    new["phases"].update(raw["phases"])
    new["phase_end_core_pose"].update(raw["poses"])
    new["handoff_logs"].update({k: v for k, v in raw["handoffs"].items() if v})
    if raw.get("turn"):
        new["turn_logs"][raw["tag"]] = raw["turn"]
    mine = {o["phase"] for o in raw["online"]}
    new["online_decisions"] = [o for o in old["online_decisions"] if o["phase"] not in mine] + raw["online"]
    ks = [int(k) for k in raw["handoffs"]]
    if isinstance(old.get("A7d_log"), list):
        new["A7d_log"] = [e for e in old["A7d_log"] if e.get("k") not in ks] + [e for v in raw["handoffs"].values() for e in (v or {}).get("A7d") or []]
    return new


def decisions(rec: dict, k: int) -> list:
    """What the controller's own checks decided at the next handoff: receive checks per attempt, release check."""
    h = (rec.get("handoff_logs") or {}).get(str(k + 1)) or {}
    return [[(bool(a.get("A2_ok")), bool(a.get("I1_ok"))) for a in h.get("attempts") or []], [e.get("result") for e in h.get("A7d") or []]]


def stops(C, old: dict, raw: dict) -> list[str]:
    """Kinds of hard stops, without a value (page, section 6 and version 1, section 5)."""
    if raw["failed"]:
        return ["the simulation came apart"]
    out = []
    if raw["stop"]:
        out.append("the tour stopped itself")
    if any("skipped" in (v or {}) for p, v in raw["phases"].items() if p.startswith("Z_")):
        out.append("the re-centring gave up")
    new, tag, k = merged(old, raw), raw["tag"], raw["receive"]
    if not raw["stop"]:
        if decisions(new, k) != decisions(old, k):
            out.append("a receive or release check decided otherwise than in the record")
        move = old["turn_logs"][tag]["face"]
        was = {C.criterion_id(x) for x in C.turn_criteria(old["turn_logs"][tag], move, tag)}
        out += [KINDS.get(i, f"G4 limit {i}") for i in (C.criterion_id(x) for x in C.turn_criteria(raw["turn"], move, tag)) if i not in was]
    mine = lambda r: C._phase_failures(r["phases"], [p for p in raw["phases"] if p in r["phases"]])  # noqa: E731
    cut = lambda x: C.criterion_id(x) + x.split("phase ", 1)[-1].split(":")[0]  # noqa: E731
    was = {cut(x) for x in mine(old)}
    out += [KINDS.get(C.criterion_id(x), f"G4 limit {C.criterion_id(x)}") for x in mine(new) if cut(x) not in was]
    if not raw["stop"]:
        bad = lambda r: {h["k"] for h in C.handoff_pose_changes(r)["handoffs"] if h["status"] != "PASS" and h["k"] in (k, k + 1)}  # noqa: E731
        out += [KINDS["5.3 handoff-pose"]] if bad(new) - bad(old) else []
    if raw["violations"] or raw["numerical_failures"]:
        out.append("the simulation's own audit complains")
    return sorted(set(out))


def width(trace: np.ndarray, t: float, col: int, cal: dict) -> float:
    i = int(np.searchsorted(trace[:, 0], t + 1e-9)) - 1
    return 1e3 * (cal["calib_width_m"] + (float(trace[i, col]) - cal["theta_at_calib_width_rad"]) * cal["d_opening_d_theta_m_per_rad"])


def least(trace: np.ndarray, t0: float, t1: float, cols: tuple) -> float:
    w = (trace[:, 0] > t0) & (trace[:, 0] <= t1)
    return float(trace[w][:, list(cols)].min()) if w.any() else float("nan")


def shown(C, old: dict, old_trace: np.ndarray, raw: dict, trace: np.ndarray, cal: dict) -> dict:
    """One branch beside the record, only what may be seen."""
    k, tag = raw["receive"], raw["tag"]
    out = {"tour": raw["tour"], "turn": tag, "angle": raw["cell"], "hand_turned_deg": dict(zip(AXES, raw["hand_deg"][:2])), "hard_stops": stops(C, old, raw)}
    if raw["failed"] or raw["stop"]:
        return out
    P, O = raw["poses"], old["phase_end_core_pose"]
    for name, p in (("after arm B has left", f"R6_{k}"), ("before the turn", f"Z_{tag}")):
        a, b = P[p]["A"]["R"], O[p]["A"]["R"]
        change = rotation(a, b)[:2]
        out[name] = {"cube_in_A's_hand_record_deg": dict(zip(AXES, map(float, Q.crooked(np.array(b))[:2]))), "with_the_angle_deg": dict(zip(AXES, map(float, Q.crooked(np.array(a))[:2]))), "changed_by_deg": dict(zip(AXES, map(float, change)))}
        h = -np.array(raw["hand_deg"][:2])
        out[name]["followed_part"] = {x: (float(c / v) if abs(v) >= 0.1 else None) for x, c, v in zip(AXES, change, h)}
    move = {h["k"]: h for h in C.handoff_pose_changes(merged(old, raw))["handoffs"]}, {h["k"]: h for h in C.handoff_pose_changes(old)["handoffs"]}
    out["handoffs"] = {}
    for q, name, close, hold, col, pads, last in filter(lambda x: x[-1] in P, ((k, "A receives", f"R3_{k}", f"R4_{k}", 17, (3, 4), f"R6_{k}"), (k + 1, "next: B receives", f"H3_{k + 1}", f"H4_{k + 1}", 18, (5, 6), f"H6_{k + 1}"))):                        # the last half turn of a tour has no next handoff
        w = {}
        for who, poses, tr, m in (("record", O, old_trace, move[1]), ("with the angle", P, trace, move[0])):
            w[who] = {"cube_moved_mm": m[q]["translation_mm"], "cube_turned_deg": m[q]["rotation_deg"], "grip_width_mm": width(tr, poses[close]["t"], col, cal), "smallest_force_on_a_pad_N": least(tr, poses[close]["t"], poses[last]["t"], pads)}
        out["handoffs"][name] = w
    out["checks_at_the_next_handoff"] = {"record": decisions(old, k), "with the angle": decisions(merged(old, raw), k)}
    mine = [p for p in raw["phases"] if not p.startswith(("TA_", "TURN_", "TR_"))]
    out["foreign_contacts"] = {c: int(max((raw["phases"][p].get(c) or 0) for p in mine)) for c in ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")}
    return out


def verdict(rows: list) -> dict:
    """The word after step 1 (page, section 6), from the four aimed branches, before the turn."""
    if any(r["hard_stops"] for r in rows):
        return {"word": "STOP", "why": sorted({s for r in rows for s in r["hard_stops"]})}
    h = np.array([[-r["hand_turned_deg"][x] for x in AXES] for r in rows])
    c = np.array([[r["before the turn"]["changed_by_deg"][x] for x in AXES] for r in rows])
    part = float((h * c).sum() / (h * h).sum())
    axis = {x: float((h[:, i] * c[:, i]).sum() / (h[:, i] ** 2).sum()) for i, x in enumerate(AXES)}
    against = int(((h * c).sum(1) < 0).sum())
    end = part < FOLLOWS or against >= 2
    return {"word": "THE HAND DOES NOT CARRY THE CUBE: end" if end else "REPORT", "followed_part": part, "followed_part_per_axis": axis, "axes_that_hardly_follow": [x for x, v in axis.items() if v < NAMED], "branches_against_the_hand": against}


def inputs(code: Path, out: Path, name: str):
    j = A.job_of(name)
    base = code / "experiments/E9_scored_g4" / Q.J.FOLDER[j["round"]] / "run/results" / j["round"]
    with np.load(base / f"{j['tour']}.trace.npz") as z:
        tr = z["tr"]
    raws = [F.load(out / name, A.name_of(r["tag"], c)) for r in j["rows"] for c in j["cells"]]
    return j, json.loads((base / f"{j['tour']}.json").read_bytes()), tr, raws, json.loads((code / A.CALIB).read_bytes())


def rows_of(C, code: Path, out: Path, name: str) -> list[dict]:
    _, old, tr, raws, cal = inputs(code, out, name)
    return [shown(C, old, tr, r, z["trace"], cal) for r, z in raws]


def check(C, code: Path, out: Path, name: str) -> tuple[list[str], list[str]]:
    """(what is missing or fails, kinds of hard stops). Every job goes through every program that the report uses."""
    j, bad = A.job_of(name), []
    try:
        for r in j["rows"]:
            for c in j["cells"]:
                bad += [f"{r['tag']} {c}: {x}" for x in A.lacks(out / name, A.name_of(r["tag"], c))]
        if not (out / name / "replay.json").is_file():
            bad.append("replay.json")
        if bad:
            return bad, []
        rows = rows_of(C, code, out, name)
        aimed = [r for r in rows if r["angle"] == "aimed"]
        if not any(r["hard_stops"] for r in aimed):
            verdict(aimed * 4)
        json.dumps(F.plain(rows))
        return [], sorted({s for r in aimed for s in r["hard_stops"]})
    except Exception as e:  # noqa: BLE001
        return [A.where(e)], []


def step1(C, code: Path, out: Path) -> dict:
    p = A.plan()
    rows = [r for n in p["steps"]["step1"] for r in rows_of(C, code, out, n)]
    rows = [r for r in rows if r["angle"] == "aimed"]
    return {"what": SENTENCE, "row": "P-243", "page": "DESIGN_AIM_V2.md", "unscored": True, "not_shown": "the twist of the turn and the cube's direction after the turn and after the next handoff; they stay sealed", **verdict(rows), "branches": rows}


# ---- after step 2 (page, section 6) -------------------------------------------------------------------------------------------------------------------------
NEEDED, NOTHING, WEAKEST = 0.25, 0.10, -0.4
BIG = (("s28169", "t18"), ("s28169", "t2"), ("s28164", "t6"))                    # the three largest recorded twists, named on the page
ALWAYS = "Same tours, seen before. New tours have not been tried, and drops are not settled."


def gone(P: list) -> float:
    """G: the part of the mean square twist that goes away. ``P``: (record, with the angle), degrees."""
    return 1 - sum(b * b for _, b in P) / sum(a * a for a, _ in P)


def slope(X: dict, resamples: int = 300, rng=None) -> tuple:
    """Change of the twist against measured change of the start, both axes across the approach, through zero; 95 % range from drawing whole tours."""
    T = defaultdict(lambda: np.zeros(2))
    for k, (dc, dw) in X.items():
        T[k[0]] += [dc @ dw, dc @ dc]
    M = np.array(list(T.values()))
    pick = M[(rng or np.random.default_rng(3)).integers(0, len(M), (resamples, len(M)))].sum(1)
    return float(M[:, 0].sum() / M[:, 1].sum()), *np.percentile(pick[:, 0] / pick[:, 1], [2.5, 97.5]).tolist()


def every_draw(M: np.ndarray) -> np.ndarray:
    """Sums over every way to draw as many tours as there are, with putting back."""
    return M[np.array(list(itertools.product(range(len(M)), repeat=len(M))))].sum(1)


def word2(P: dict, X: dict) -> dict:
    """The word after step 2 from the 13 half turns; ``P``: twist (record, with the angle); ``X``: (change of the start, change of the twist), both across the approach. Keys (tour, half turn), step 1 first, as on the page."""
    T = defaultdict(list)
    for k, v in P.items():
        T[k[0]].append(v)
    g, b = gone(list(P.values())), slope(X)
    without = {t: gone([v for u in T if u != t for v in T[u]]) for t in T}
    rest = gone([v for k, v in P.items() if k not in BIG])
    met = {"G at least 0.25": g >= NEEDED, "G above 0 whichever tour is left out": min(without.values()) > 0, "slope below -0.4 with its whole 95 % range": b[2] < WEAKEST, "G without the three largest recorded turns above 0": rest > 0}
    S = np.array([[sum(np.dot(*X[k]) for k in X if k[0] == t), sum(X[k][0] @ X[k][0] for k in X if k[0] == t)] for t in T])
    Q2 = np.array([[sum(a * a for a, _ in T[t]), sum(c * c for _, c in T[t])] for t in T])
    s, q = every_draw(S), every_draw(Q2)
    exact = np.percentile(s[:, 0] / s[:, 1], [2.5, 97.5])
    return {"word": "LESS TWIST IN SEEN TOURS" if all(met.values()) else "DOES NOT HELP" if g <= NOTHING else "NOT DECIDED", "conditions": met, "G": g, "G_range_95": np.percentile(1 - q[:, 1] / q[:, 0], [2.5, 97.5]).tolist(), "G_without_one_tour": without,
            "G_without_the_three_largest_recorded_turns": rest, "slope": b[0], "slope_range_95": list(b[1:]), "slope_range_95_over_every_possible_draw": exact.tolist(), "both_ways_of_drawing_agree": bool((exact[1] < WEAKEST) == (b[2] < WEAKEST)),
            "half_turns_with_less_twist": [sum(c < a for a, c in P.values()), len(P)]}


def turn_values(old: dict, raw: dict) -> dict:
    """What was sealed, for one half turn: start, twist and end of the cube in arm A's hand; and how it lies in arm B's hand after the next handoff."""
    k, tag, out = raw["receive"], raw["tag"], {}
    for who, poses, log in (("record", old["phase_end_core_pose"], old["turn_logs"][tag]), ("aimed", raw["poses"], raw["turn"])):
        R = lambda p, s: np.array(poses[p][s]["R"], float)  # noqa: E731,B023
        w = rotation(R(f"TURN_{tag}", "A"), R(f"TA_{tag}", "A"))
        if abs(np.linalg.norm(w) - log["move"]["core_rot_deg"]) > 1e-6:
            raise ValueError("the twist from the places and from the turn itself differ")
        out[who] = {"before": Q.crooked(R(f"TA_{tag}", "A")), "twist": w, "after": Q.crooked(R(f"TURN_{tag}", "A")), "next": Q.crooked(R(f"H6_{k + 1}", "B")) if f"H6_{k + 1}" in poses else None}
    return out


def step2(C, code: Path, out: Path) -> dict:
    p = A.plan()
    names = p["steps"]["step1"] + p["steps"]["step2"]
    miss = [n for n in names if not (out / f"{n}.ok").is_file()]
    if miss:
        raise RuntimeError("not all half turns are complete")
    head = {"what": SENTENCE, "row": "P-246", "page": "DESIGN_AIM_V2.md", "unscored": True}
    rows, V = [], {}
    for n in names:
        _, old, tr, raws, cal = inputs(code, out, n)
        for r, z in raws:
            rows.append(shown(C, old, tr, r, z["trace"], cal))
            V[(r["tour"], r["tag"])] = (old, r)
    if any(r["hard_stops"] for r in rows):
        return {**head, **verdict(rows), "branches": rows}
    V = {k: turn_values(*v) for k, v in V.items()}
    size = lambda x: float(np.linalg.norm(x))  # noqa: E731
    P = {k: (size(v["record"]["twist"]), size(v["aimed"]["twist"])) for k, v in V.items()}
    X = {k: ((v["aimed"]["before"] - v["record"]["before"])[:2], (v["aimed"]["twist"] - v["record"]["twist"])[:2]) for k, v in V.items()}
    res = word2(P, X)
    table = {}
    for name, key in (("crookedness before the turn", "before"), ("twist in the turn", "twist"), ("crookedness after the turn", "after"), ("crookedness after the next handoff, in arm B's hand", "next")):
        L = [v for v in V.values() if v["record"][key] is not None and v["aimed"][key] is not None]
        table[name] = {**{who: float(np.mean([v[who][key][:2] @ v[who][key][:2] for v in L])) for who in ("record", "aimed")}, "half_turns": len(L)}
    paper = json.loads((HERE / "results/aim_numbers_2026-12-24.json").read_bytes())["paper_twist_deg_record_and_aimed"]
    for r in rows:
        k = (r["tour"], r["turn"])
        r["twist_deg"] = {"record": P[k][0], "with the angle": P[k][1], "forecast on paper": paper[" ".join(k)][1]}
    again = None
    if (out / "trial.ok").is_file():                                                             # the trial flew s28171 t2 with the same angle; it is not one of the 13, but it must have given the same
        a, b = F.load(out / "trial", A.name_of("t2", "aimed"))[0], F.load(out / "step2_s28171", A.name_of("t2", "aimed"))[0]
        again = a["poses"] == b["poses"]
    return {**head, **({"always_with_it": ALWAYS} if res["word"].startswith("LESS") else {}), **res, "mean_square_across_the_approach_deg2": table, "note": "The cube does not lie better in the hand; a part of the movement is shifted from the turn into the handoff before it.",
            "follows_the_hand": {k: v for k, v in verdict(rows).items() if k != "word"}, "s28171_t2_as_in_the_trial": again, "branches": rows}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c, s, s2 = sub.add_parser("check"), sub.add_parser("step1"), sub.add_parser("step2")
    c.add_argument("--job", required=True)
    for x in (c, s, s2):
        x.add_argument("--code", type=Path, required=True)
        x.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    C = Q.criteria(a.code)
    if a.cmd == "check":
        bad, kinds = check(C, a.code, a.out, a.job)
        print("complete: " + ("yes" if not bad else "NO: " + "; ".join(bad)))
        if bad:
            return 7
        print("hard stop: " + ("no" if not kinds else "YES: " + "; ".join(kinds)))
        return 3 if kinds else 0
    try:
        res = {"step1": step1, "step2": step2}[a.cmd](C, a.code, a.out)
    except Exception as e:  # noqa: BLE001
        print(f"the report fails: {A.where(e)}", file=sys.stderr)
        return 7
    print(json.dumps(F.plain(res), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
