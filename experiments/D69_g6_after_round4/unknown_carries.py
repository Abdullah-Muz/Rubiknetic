"""Do the carries that the table of the aiming counts as zero really add nothing? (UNSCORED; reading only, no planner, no simulation)

Records opened: D10, PR2 and PR3, one-layer tours, through ``aim_data.gather`` (from_g4_repair_design/: unchanged copies of the programs that made the table).
Of round 4 only the ten PLANS are read, never a record: the check of the forecast on round 4 needs a written choice first.
Usage: python -B experiments/D69_g6_after_round4/unknown_carries.py [--json FILE] [--plan PLAN]"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE / "from_g4_repair_design"), str(REPO / "src"), str(REPO / "experiments" / "D49_g6_offline")]
import aim_data as D  # noqa: E402
import aim_table as T  # noqa: E402
import d49_readonly as RO  # noqa: E402
import numpy as np  # noqa: E402

A = RO.aim_check()
N0 = A.fixed_numbers()
TABLE = N0["added_by_a_carry"]
MIN_CASES = 3                                                    # as in aim_table.learn
rnd = lambda x: [None if np.isnan(v) else round(float(v), 2) + 0.0 for v in np.atleast_1d(x)]  # noqa: E731


def cases(tours: list) -> dict:
    """kind of carry -> [(set, tour, what it added: across the pads, pads' normal, approach)]."""
    g: dict = {}
    for e in tours:
        for kind, v in e["carries"]:
            g.setdefault(kind, []).append((e["set"], e["tour"], v))
    return g


def means(g: dict, sets=("D10", "PR2", "PR3"), without=None, at_least: int = 1) -> dict:
    out = {}
    for kind, L in g.items():
        v = [x for s, t, x in L if s in sets and (s, t) != without]
        if kind not in TABLE and len(v) >= at_least:
            out[kind] = np.mean(v, 0)
    return out


def with_carries(m: dict) -> dict:
    N = copy.deepcopy(N0)
    N["added_by_a_carry"].update({k: [float(x) for x in v] for k, v in m.items()})
    return N


def table_of_kinds(g: dict) -> list:
    out = []
    for kind, L in sorted(g.items(), key=lambda x: (x[0] not in TABLE, -len(x[1]))):
        v = np.array([x for *_, x in L])
        n = len(v)
        sd = v.std(0, ddof=1) if n > 1 else np.full(3, np.nan)
        out.append({"kind": kind, "in_table": TABLE.get(kind) and rnd(TABLE[kind]), "cases": n, "by_round": {s: sum(x[0] == s for x in L) for s in ("D10", "PR2", "PR3")}, "tours": len({x[:2] for x in L}),
                    "mean": rnd(v.mean(0)), "spread": rnd(sd), "error_of_mean": rnd(sd / np.sqrt(n)), "size_across_of_mean": round(float(np.hypot(*v.mean(0)[:2])), 2),
                    "size_across_of_one": round(float(np.mean(np.hypot(v[:, 0], v[:, 1]))), 2)})
    return out


def plans_of_round_4(g: dict) -> dict:
    """The angles of the ten plans with the measured means in place of the zeros."""
    out, rng = {}, np.random.default_rng(20261231)
    plans = {s: json.loads((REPO / f"experiments/D28_g4_planner/results/compiled/pilot_r4/seq_{s}.json").read_text(encoding="utf-8")) for s in range(528173, 528183)}
    old = {s: A.expected(p) for s, p in plans.items()}
    at = lambda new: np.array([np.hypot(*(np.array(new[s][k]) - old[s][k])[:2]) for s in plans for k in old[s]])  # noqa: E731
    for name, m in (("every kind", means(g)), (f"kinds with at least {MIN_CASES} cases", means(g, at_least=MIN_CASES))):
        N = with_carries(m)
        new = {s: A.expected(p, N) for s, p in plans.items()}
        d = at(new)
        size = lambda x: np.array([np.hypot(*x[s][k][:2]) for s in plans for k in old[s]])  # noqa: E731
        out[name] = {"half_turns": len(d), "changed": int((d > 5e-4).sum()), "largest": round(float(d.max()), 2), "median_of_all": round(float(np.median(d)), 2), "mean_of_all": round(float(d.mean()), 2),
                     "median_of_changed": round(float(np.median(d[d > 5e-4])), 2), "above_0.3": int((d > 0.3).sum()), "at_the_limit_now_and_then": [int((size(x) > 0.9985).sum()) for x in (old, new)],
                     "mean_size_now_and_then": [round(float(size(x).mean()), 2) for x in (old, new)],
                     "rows": [[s, k, old[s][k][:2], new[s][k][:2], round(float(np.hypot(*(np.array(new[s][k]) - old[s][k])[:2])), 2)] for s in plans for k in old[s] if np.hypot(*(np.array(new[s][k]) - old[s][k])[:2]) > 5e-4]}
    L = [{"plan": s, **r} for s, p in plans.items() for r in moved(p["ops"], means(g))]
    out["expected_place_without_the_limit"] = {"half_turns": len(L), "largest_place": max(r["size"] for r in L), "largest_twist_left": max(r["twist_left"] for r in L), "median_twist_left": round(float(np.median([r["twist_left"] for r in L])), 2),
                                               "some_twist_stays": sum(r["along"] > 0.02 for r in L), "goes_too_far": sum(r["along"] < -0.02 for r in L), "neither": sum(abs(r["along"]) <= 0.02 for r in L), "mean_along": round(float(np.mean([r["along"] for r in L])), 3), "rows": L}
    se = {k: np.std([x for *_, x in g[k]], 0, ddof=1) / np.sqrt(len(g[k])) for k in means(g, at_least=MIN_CASES)}      # how sure is that? draw the means within their error
    L = []
    for _ in range(300):
        N = with_carries({k: m + rng.normal(size=3) * se[k] for k, m in means(g, at_least=MIN_CASES).items()})
        d = at({s: A.expected(p, N) for s, p in plans.items()})
        L.append((d.max(), d.mean()))
    out["drawn_within_the_error"] = {"largest_95": rnd(np.percentile(L, [2.5, 97.5], axis=0)[:, 0]), "mean_95": rnd(np.percentile(L, [2.5, 97.5], axis=0)[:, 1])}
    return out


def moved(ops: list, m: dict) -> list:
    """For every aimed half turn of a plan: by how much the expected place of the cube before the turn moves if the measured means stand in the table (no limit of 1 degree here), and the
    twist that the zeros then leave although the robot aims (slope x that), as a part along the twist without aiming: above 0 some of it stays, below 0 the angle goes too far."""
    a, b, slope, out = T.reckon(ops, N0), T.reckon(ops, with_carries(m)), N0["half_turn"]["slope"], []
    for tag, r in a.items():
        if r.get("carry_after"):
            continue
        d = (b[tag]["expected_before"] - r["expected_before"])[:2]
        if np.hypot(*d) > 5e-4:
            free = b[tag]["hand"][:2] * b[tag]["without_limit"] / np.hypot(*b[tag]["hand"][:2])            # expected place minus goal; the twist without aiming is slope x that
            out.append({"tag": tag, "move": r["move"], "place": rnd(d), "size": round(float(np.hypot(*d)), 2), "twist_left": round(float(abs(slope) * np.hypot(*d)), 2),
                        "along": round(float(np.dot(slope * d, slope * free) / np.hypot(*(slope * free))), 2)})
    return out


def since(ops: list) -> dict:
    """op index of every half turn -> number of handoff pairs since the last carry that is not in the table (None: no such carry before it)."""
    out, n = {}, None
    for i, ((W, W1), o) in enumerate(zip(T.hands(ops, np.array(N0["start_direction_of_the_hand"])), ops)):
        if o["op"] == "carry" and f"{T.direction(W)} > {T.direction(W1)}" not in TABLE:
            n = 0
        elif o["op"] == "a_receive" and n is not None:
            n += 1
        elif o["op"] == "turn" and o["move"].endswith("2"):
            out[i] = n
    return out


def forecast(tours: list, g: dict, sets: tuple) -> list:
    """Half turns directly after a receive in ``sets``: where the cube lay before the turn against the forecast with zero and with measured means (from the other rounds; from all other tours)."""
    rows, slope = [], N0["half_turn"]["slope"]
    for e in (e for e in tours if e["set"] in sets):
        gap = since(e["ops"])
        op_of = [i for i, o in enumerate(e["ops"]) if o["op"] == "turn"]
        Ns = {"zero": N0, "other rounds": with_carries(means(g, sets=("D10", "PR2"))), "other tours": with_carries(means(g, without=(e["set"], e["tour"])))}
        R = {k: T.reckon(e["ops"], N) for k, N in Ns.items()}
        for t, i in zip(e["turns"], op_of):
            r = R["zero"].get(t["tag"])
            if not t["half"] or r is None or r.get("carry_after"):
                continue
            miss = {k: (t["c"] - x[t["tag"]]["expected_before"])[:2] for k, x in R.items()}             # the cube lies more crooked than forecast, by so much
            w = t["w"][:2]                                                                            # the twist as flown, without aiming; in the hand's axes like c
            model = (slope * t["c"] + T.ACROSS @ t["W"].T @ np.array(N0["half_turn"]["push"][t["side"]]))[:2]        # control: what the table makes of the true place
            rows.append({"set": e["set"], "tour": e["tour"], "tag": t["tag"], "side": t["side"], "pairs_since_unknown_carry": gap[i], "miss": miss, "left": {k: slope * v for k, v in miss.items()}, "twist": w, "model": model})
    return rows


def summary(rows: list) -> dict:
    if not rows:
        return {"half_turns": 0}
    out = {"half_turns": len(rows), "tours": len({(r["set"], r["tour"]) for r in rows})}
    w, model = (np.array([r[q] for r in rows]) for q in ("twist", "model"))
    out["control"] = {"twist_rms": round(float(np.sqrt((w ** 2).sum(1).mean())), 2), "twist_not_explained_by_the_true_place_rms": round(float(np.sqrt(((w - model) ** 2).sum(1).mean())), 2)}
    for k in rows[0]["miss"]:
        v, left, w = (np.array([x for x in L]) for L in ([r["miss"][k] for r in rows], [r["left"][k] for r in rows], [r["twist"] for r in rows]))
        along = np.sum(left * w, 1) / np.linalg.norm(w, axis=1)
        out[k] = {"miss_rms": round(float(np.sqrt((v ** 2).sum(1).mean())), 2), "miss_mean": rnd(v.mean(0)), "twist_left_rms": round(float(np.sqrt((left ** 2).sum(1).mean())), 2),
                  "twist_left_mean": rnd(left.mean(0)), "along_the_twist_without_aiming": round(float(along.mean()), 2), "its_error": round(float(along.std(ddof=1) / np.sqrt(len(along))), 2) if len(along) > 1 else None}
    return out


def main() -> int:
    tours = D.gather(REPO)
    learnt = D.fit([e for e in tours if e["set"] != "PR3"])
    same = max(float(np.max(np.abs(np.array(learnt["added_by_a_carry"][k]) - TABLE[k]))) for k in TABLE)
    assert set(learnt["added_by_a_carry"]) == set(TABLE) and same < 1e-8, "the copies do not give the registered table"
    g = cases(tours)
    kinds = table_of_kinds(g)
    out = {"sets": {s: sum(e["set"] == s for e in tours) for s in D.SETS}, "kinds": kinds, "round_4_plans": plans_of_round_4(g)}
    for name, sets in (("PR3 (no part of the table)", ("PR3",)), ("D10 and PR2 (the table was made from them)", ("D10", "PR2"))):
        rows = forecast(tours, g, sets)
        out[name] = {"one pair since an unknown carry": summary([r for r in rows if r["pairs_since_unknown_carry"] == 1]), "two or more": summary([r for r in rows if (r["pairs_since_unknown_carry"] or 0) >= 2]),
                     "none before": summary([r for r in rows if r["pairs_since_unknown_carry"] is None]), "all": summary(rows)}
    if "--plan" in sys.argv:                                                     # another plan, never a record
        f = Path(sys.argv[sys.argv.index("--plan") + 1])
        ops = json.loads(f.read_text(encoding="utf-8"))["ops"]
        out["other_plan"] = {"plan": f.name, "aimed_half_turns": sum(not r.get("carry_after") for r in T.reckon(ops, N0).values()), "moved": moved(ops, means(g))}
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print("tours", out["sets"], "| the copies give the registered table")
    for r in kinds:
        print(r)
    for k, v in out["round_4_plans"].items():
        print(k, {q: x for q, x in v.items() if q != "rows"})
        for x in v.get("rows", []):
            print("   ", x)
    print("other plan", out.pop("other_plan", None))
    for k in list(out)[3:]:
        print(k)
        for q, v in out[k].items():
            print("  ", q, v)
    return 0


if __name__ == "__main__":
    sys.exit(main())
