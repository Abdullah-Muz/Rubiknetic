"""The 30 scored plans: what the carries that the table of the aiming counts as zero would do to arm A's angles (2026-12-31; UNSCORED; reading only: no planner, no simulation, no MuJoCo).

Beside ``unknown_carries.py`` (branch g6-robot-update, not changed), which is made for round 4's plans and is not on main. Written anew here:
  * the means of every kind of carry, from the records of D10, PR2 and PR3 (one-layer tours; no record of round 4 is opened);
  * first way: the judge's own reckoning (experiments/E9_scored_g4/aim_check.py) with the means in place of the zeros, for the angles as they are given (limit 1.0 degree, 4 decimals);
  * second way: only the DIFFERENCE is carried along the plan, step by step, with matrices of its own (no limit); it gives the place of the cube before every turn and, times the table's slope, the twist.
Aimed is a half turn directly after a receive. "Flown": a tour with the planned fault TF1 (one failed first try, then a second) is flown to its end; with TF2 to TF5 nothing behind the operation with the fault is flown if the robot
stops as planned. A turn that carries the fault itself (TF3, TF4) is counted apart: it is meant to fail.

  python -B experiments/D69_g6_after_round4/scored_carries.py [--plans FOLDER] [--steps DRAW ...]      a table for the page (Markdown); --steps prints one plan step by step
It writes no file: until the freeze the names of the scored tours stand in no new JSON file."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
E9 = REPO / "experiments" / "E9_scored_g4"
COMPILED = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled"
sys.path.insert(0, str(E9))
import aim_check as A  # noqa: E402

N = A.fixed_numbers()
KNOWN = N["added_by_a_carry"]
PLANE = np.diag([1.0, 1.0, 0.0])
TURNS24 = [m for m in (np.array([[s[i] * (p[i] == j) for j in range(3)] for i in range(3)], float) for p in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)) for s in np.ndindex(2, 2, 2) for s in [[1 - 2 * x for x in s]]) if np.linalg.det(m) > 0]


def crooked(R) -> np.ndarray:
    """Turning vector (degrees) from the nearest straight place."""
    D = np.array(R, float)
    D = D @ max(TURNS24, key=lambda q: np.trace(D @ q.T)).T
    w = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) / 2
    n = np.linalg.norm(w)
    return np.degrees(np.arctan2(n, (np.trace(D) - 1) / 2)) * w / max(n, 1e-15)


def walk(ops: list):
    """(index, operation, hand before, hand after, kind of carry or None) along a plan, from the plan alone."""
    H = np.array(N["start_direction_of_the_hand"], float)
    for i, o in enumerate(ops):
        G, kind = H, None
        if o["op"] == "a_receive":
            G = np.round(np.array(o["plan"]["chosen"]["R_grasp"], float))
        elif o["op"] == "carry":
            G = np.round(np.array(o["plan"]["Qc"], float)) @ H
            kind = f"{A._facing(H.tolist())} > {A._facing(G.tolist())}"
        yield i, o, H, G, kind
        H = G


def measured() -> dict:
    """kind -> list of (round, tour, what the carry added). A carry that lost the cube or was not finished, and all behind it, is left out."""
    got: dict = {}
    for name, folder in (("D10", "pilot_d10"), ("PR2", "pilot_r2"), ("PR3", "pilot_r3")):
        for f in sorted((E9 / folder / "run/results" / name).glob("s*.json")):
            rec = json.loads(f.read_bytes())
            if rec["hold"] != "c1":
                continue
            pose, n = rec["phase_end_core_pose"], 0
            for *_, kind in walk(json.loads((COMPILED / folder / f"seq_{500000 + rec['seed']}.json").read_bytes())["ops"]):
                if kind is None:
                    continue
                n += 1
                a, b = (f"{x}{'' if n == 1 else f'#{n}'}" for x in ("C1_park", "C2_carry"))
                if b not in pose or np.linalg.norm(pose[b]["A"]["p_mm"]) > 500:
                    break
                got.setdefault(kind, []).append((name, f.stem, crooked(pose[b]["A"]["R"]) - crooked(pose[a]["A"]["R"])))
    return got


def table(means: dict) -> dict:
    M = json.loads(json.dumps(N))
    M["added_by_a_carry"].update({k: [float(x) for x in v] for k, v in means.items() if k not in KNOWN})
    return M


def differences(ops: list, means: dict, say=None) -> dict:
    """Second way. op index of a turn -> difference of the cube's place before it (in the hand: across the pads, pads' normal, approach) if the means stood in the table."""
    d, room, out, kept = np.zeros(3), None, {}, np.array(N["kept_through_a_pair"])
    for i, o, H, G, kind in walk(ops):
        what = o["op"]
        if what == "b_receive":
            room = H @ d
        elif what == "a_receive":
            d = G.T @ (kept * room)
        elif kind is not None and kind not in KNOWN:
            d = d + means.get(kind, np.zeros(3))
        elif what == "turn":
            out[i] = d.copy()
            d = d + N["half_turn" if o["move"].endswith("2") else "quarter_turn"]["slope"] * PLANE @ d
        if say and d.any():
            say(f"    {i:2d} {what:9s} {o.get('move', ''):3s} {kind or '':14s} {'NOT IN THE TABLE' if kind and kind not in KNOWN else '':16s} difference in the hand {np.round(d, 3) + 0.0}")
    return out


def twists(ops: list, M: dict, given: dict) -> dict:
    """op index -> twist across the approach that the table M expects of every turn (degrees), with the angles ``given`` to the hand. An aimed angle moves the cube in the hand by minus itself."""
    c, room, k, out = np.zeros(3), None, 0, {}
    for i, o, H, G, kind in walk(ops):
        what = o["op"]
        if what == "b_receive":
            k, room = k + 1, (o["A_gid"].split(":", 1)[1], H @ c)
        elif what == "a_receive":
            k += 1
            c = G.T @ (np.array(M["kept_through_a_pair"]) * room[1] + np.array(M["added_by_a_pair"].get(f"{room[0]} > {o['A_gid'].split(':', 1)[1]}", [0, 0, 0])))
        elif what == "carry":
            c = c + np.array(M["added_by_a_carry"].get(kind, [0, 0, 0]))
        else:
            half = o["move"].endswith("2")
            F = M["half_turn" if half else "quarter_turn"]
            push = PLANE @ H.T @ np.array(F["push"][o["side"]])
            hand = np.array(given.get(str(k), [0, 0, 0])) if half and i and ops[i - 1]["op"] == "a_receive" else np.zeros(3)
            out[i] = F["slope"] * PLANE @ (c - hand) + push                        # what the judge's rule makes zero when no limit acts
            c = c + F["slope"] * PLANE @ c + push
    return out


def study(plan: dict, means: dict, fault=None, at=None) -> dict:
    ops = plan["ops"]
    old, new = A.expected(plan), A.expected(plan, table(means))
    diff, k, rows, slope = differences(ops, means), 0, [], abs(N["half_turn"]["slope"])
    stays, was = twists(ops, table(means), old), twists(ops, N, old)
    seen = [(i, kind) for i, *_, kind in walk(ops) if kind is not None and kind not in KNOWN]
    for i, o in enumerate(ops):
        k += o["op"] in ("a_receive", "b_receive")
        if o["op"] == "turn" and o["move"].endswith("2") and i and ops[i - 1]["op"] == "a_receive":
            place = diff[i][:2]
            rows.append({"op": i, "receive": k, "move": o["move"], "side": o["side"], "angle": float(np.hypot(*(np.array(new[str(k)]) - old[str(k)])[:2])), "place": float(np.hypot(*place)), "twist": float(slope * np.hypot(*place)),
                         "at_limit": np.hypot(*old[str(k)][:2]) > 0.9985, "stays": float(np.hypot(*stays[i][:2])), "was": float(np.hypot(*was[i][:2])), "flown": fault in (None, "TF1") or i < at, "faulted": fault in ("TF3", "TF4") and i == at})
    assert len(rows) == len(old) == len(new)
    other = [(i, o["move"], float(abs(N["half_turn" if o["move"].endswith("2") else "quarter_turn"]["slope"]) * np.hypot(*diff[i][:2])), float(np.hypot(*stays[i][:2]))) for i, o in enumerate(ops)
             if o["op"] == "turn" and not (o["move"].endswith("2") and i and ops[i - 1]["op"] == "a_receive")]
    pairs = [f"{ops[i - 1]['A_gid'].split(':', 1)[1]} > {o['A_gid'].split(':', 1)[1]}" for i, o in enumerate(ops) if o["op"] == "a_receive"]
    return {"carries": sum(o["op"] == "carry" for o in ops), "unknown": seen, "rows": rows, "other": other, "unknown_pairs": [p for p in pairs if p not in N["added_by_a_pair"]]}


def summary(name: str, S: dict) -> list:
    R = [r for s in S.values() for r in s["rows"]]
    ch = [r for r in R if r["place"] > 5e-4]
    fl = [r for r in R if r["flown"]]
    big = lambda key, L=R: max(L, key=lambda r: r[key])[key] if L else 0.0  # noqa: E731
    return [name, len(S), sum(bool(s["unknown"]) for s in S.values()), f"{sum(len(s['unknown']) for s in S.values())} of {sum(s['carries'] for s in S.values())}", len(R), f"{len(fl)} (+ {sum(r['faulted'] for r in R)} with the fault itself)", sum(r["angle"] > 5e-4 for r in R), f"{big('angle'):.3f}", f"{big('place'):.3f}", f"{big('twist'):.3f}",
            f"{np.median([r['twist'] for r in ch]) if ch else 0:.3f}", sum(r["at_limit"] for r in R), f"{big('was'):.2f}", f"{big('stays'):.2f}"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plans", type=Path, default=COMPILED / "scored_g4")
    ap.add_argument("--steps", nargs="*", default=[])
    a = ap.parse_args(argv)
    got = measured()
    means = {k: np.mean([x for *_, x in L], 0) for k, L in got.items()}
    print("| Kind of carry | In the table | Cases (D10, PR2, PR3) | Mean: across the pads, pads' normal, approach | Spread |\n|---|---|---|---|---|")
    for k, L in sorted(got.items(), key=lambda x: (x[0] not in KNOWN, -len(x[1]))):
        v = np.array([x for *_, x in L])
        print(f"| `{k}` | {'yes' if k in KNOWN else 'no, zero'} | {len(L)} ({', '.join(str(sum(r == n for r, *_ in L)) for n in ('D10', 'PR2', 'PR3'))}) | {np.round(means[k], 3) + 0.0} | {np.round(v.std(0, ddof=1), 3) if len(v) > 1 else 'one case'} |")
    listed = {Path(t["plan"]).name: t for t in json.loads((E9 / "scored_trials.json").read_text(encoding="utf-8"))["trials"]}
    S, T = {}, {}
    for f in sorted(a.plans.glob("seq_*.json")):
        t = listed.get(f.name, {})
        S[f.stem[4:]], T[f.stem[4:]] = study(json.loads(f.read_bytes()), means, t.get("fault"), t.get("fault_op")), t
    kinds = {}
    for s in S.values():
        for _, k in s["unknown"]:
            kinds[k] = kinds.get(k, 0) + 1
    print("\ncarries that the table does not know, by kind:", kinds, "| never measured:", sorted(set(kinds) - set(means)), "| pairs that the table does not know:", sum(len(s["unknown_pairs"]) for s in S.values()))
    print("\n| Draw | Planned fault, at operation | Carries not in the table | Aimed half turns (flown) | Angles that change | Largest change of an angle | Largest shift of the place | Largest extra twist | Largest twist expected with zeros > with the means |\n|---|---|---|---|---|---|---|---|---|")
    for n, s in S.items():
        R, m = s["rows"], lambda key: max((r[key] for r in s["rows"]), default=0.0)  # noqa: B023
        print(f"| {n} | {(T[n].get('fault') or 'none') + (f', {T[n]['fault_op']}' if T[n].get('fault') else '')} | {len(s['unknown'])} of {s['carries']} | {len(R)} ({sum(r['flown'] for r in R)}) | {sum(r['angle'] > 5e-4 for r in R)} | {m('angle'):.2f} | {m('place'):.2f} | {m('twist'):.2f} | {m('was'):.2f} > {m('stays'):.2f} |")
    print("\n| Plans | Tours | Tours with such a carry | Such carries | Aimed half turns | Of these flown | Angles that change | Largest change | Largest shift | Largest extra twist | Median extra twist where any | Angles at the limit | Largest expected twist, zeros | Largest, means |\n|" + "---|" * 14)
    part = lambda want: {n: s for n, s in S.items() if want(T[n].get("fault"))}  # noqa: E731
    r4 = {f.stem[4:]: study(json.loads(f.read_bytes()), means) for f in sorted((COMPILED / "pilot_r4").glob("seq_*.json"))}
    for name, s in (("all", S), ("without a fault", part(lambda x: x is None)), ("with a fault", part(lambda x: x is not None)), ("round 4, for comparison", r4)):
        print("| " + " | ".join(str(x) for x in summary(name, s)) + " |")
    print("\nten largest extra twists (draw, operation, receive, move, side, angle changes by, place, extra twist, expected twist with zeros > with the means, flown):")
    for n, r in sorted(((n, r) for n, s in S.items() for r in s["rows"]), key=lambda x: -x[1]["twist"])[:10]:
        print(f"  {n} op {r['op']} receive {r['receive']} {r['move']} {r['side']}: {r['angle']:.3f} {r['place']:.3f} {r['twist']:.3f} | {r['was']:.2f} > {r['stays']:.2f} | {'at the limit' if r['at_limit'] else ''} {'flown' if r['flown'] else 'the planned fault itself' if r['faulted'] else 'behind the fault'}")
    print("ten largest expected twists of aimed half turns with the means:")
    for n, r in sorted(((n, r) for n, s in S.items() for r in s["rows"]), key=lambda x: -x[1]["stays"])[:10]:
        print(f"  {n} op {r['op']} {r['move']} {r['side']}: {r['was']:.2f} > {r['stays']:.2f} {'at the limit' if r['at_limit'] else ''} {'flown' if r['flown'] else 'the planned fault itself' if r['faulted'] else 'behind the fault'}")
    o = [(n, *x) for n, s in S.items() for x in s["other"]]
    print(f"turns that are not aimed: {len(o)}, half turns among them {sum(x[2].endswith('2') for x in o)}; largest extra twist {max(x[3] for x in o):.3f}, largest expected twist with the means {max(x[4] for x in o):.2f}")
    for n in a.steps:
        print(f"\nstep by step, {n}:")
        differences(json.loads((a.plans / f"seq_{n}.json").read_bytes())["ops"], means, print)
    return 0


if __name__ == "__main__":
    sys.exit(main())
