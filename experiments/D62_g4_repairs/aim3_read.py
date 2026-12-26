"""D62, aiming step 3 (P-260, page DESIGN_AIM_V3.md): the only program that opens the SEALED files (DEVELOPMENT; UNSCORED). No MuJoCo.

Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot;
it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

  check  --number N   after every tour: "complete: yes" or what is missing; "ended early: no" or the kind; "STOP: no" or its kinds. Never a value
  look                after the fifth tour: "go on" or "end", nothing else
  report [--ended]    after the tenth tour, or after "end": opens everything, prints JSON
each with --code CODE --out DIR
Exit codes: 0 done; 3 STOP (check only); 7 something is missing or cannot be read.
"""
from __future__ import annotations

import sys

sys.modules.setdefault("mujoco", None)
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import aim3_table as T3  # noqa: E402
import aim_next_numbers as N1  # noqa: E402
import aim_next_numbers_v2 as V  # noqa: E402    (the rule: word, look, fits)
import aim_read as R2  # noqa: E402
import aim_replay as A  # noqa: E402
import numpy as np  # noqa: E402
import press_files as F  # noqa: E402
import press_read as Q  # noqa: E402

HERE = Path(__file__).resolve().parent
MAIN, WITHOUT, SIDE = "SEALED_tour", "without", 0.57                       # degrees: border of the side reading (page, section 5)
LIMIT = 2.0
ALWAYS = "Ten development tours, picked for half turns. Not a practice round. No rate for G4 follows."
OWN_STOPS = {"A7d: drop suspected": "a drop alarm", "A2/I1 failed": "a refused receive", "A2/I1 failed (A separated)": "a refused receive", "A2/I1 failed (A empty)": "a refused receive"}
CHECKS = {"start discontinuity": "a failed start check", "carry loss suspected": "a failed carry check"}
base = lambda phase: phase.split("#")[0]  # noqa: E731


# ---- opening ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
class Tour:
    """Everything of one tour. ``pairs``: per counted half turn of the plan the row, the main line's turn and the copy."""

    def __init__(self, out: Path, number: int):
        self.folder, self.number = out / f"d{number}", number
        fixed = json.loads(T3.FIXED.read_bytes())
        self.about = next(t for t in fixed["tours"] if t["number"] == number)
        self.rows = [r for r in fixed["rows"] if r["tour"] == number]
        self.rec = json.loads((self.folder / f"{MAIN}.json").read_bytes())
        self.apart = bool(self.rec.get("came_apart"))
        self.trace, self.names, self.signals = None, None, {}
        if not self.apart:
            with np.load(self.folder / f"{MAIN}.trace.npz") as z:
                self.trace, self.names = z["tr"], [str(x) for x in z["phases"]]
            with np.load(self.folder / f"{MAIN}.signals.npz") as z:
                self.signals = {k: z[k] for k in z.files if k == "tare" or k.startswith(("H0|t", "H4_"))}
        self.copies = {r["tag"]: F.load(self.folder, A.name_of(r["tag"], WITHOUT))[0] for r in self.rows if (self.folder / f"{A.name_of(r['tag'], WITHOUT)}.json").is_file()}

    def begun(self, r: dict) -> bool:
        """Did the main line come to the end of arm A's way for this receive, where the copy begins?"""
        return not self.apart and f"T1_{r['receive']}" in self.rec["phases"]


def lacks(out: Path, number: int) -> list[str]:
    folder = out / f"d{number}"
    import replay_aim_tours as W
    bad = W.lacks_main(folder)
    if bad:
        return bad
    if not (folder / "flight.json").is_file():
        return ["flight.json"]
    t = Tour(out, number)
    if t.rec.get("number") != number or t.rec.get("plan_sha256") != t.about["plan_sha256"] or t.rec.get("table_sha256") != T3.sha(T3.FIXED.read_bytes()):
        bad.append("number, plan or angles")
    if t.apart:
        return bad
    if t.rec.get("moves") != t.about["moves"] or t.rec["aimed_at"] != {r["tag"]: r["hand_deg"] for r in t.rows}:
        bad.append("moves or angles")
    for r in t.rows:
        if t.begun(r):
            bad += A.lacks(t.folder, A.name_of(r["tag"], WITHOUT))
    for r in t.rows:
        if r["tag"] in t.copies and t.copies[r["tag"]]["receive"] != r["receive"]:
            bad.append(f"copy {r['tag']}: receive")
    return bad


# ---- was the cube held? ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def held(rec: dict, trace: np.ndarray) -> bool:
    """A tour that the controller ended itself: do the records show that a hand had both fingers on the cube the whole time? In the whole tour no step in which the cube was not held; and from the start of the handoff, carry or
    receive in which it stopped to the end of the record, at every written instant (5 ms), both pads of the hand that has it press: at a drop alarm arm A until arm B has closed (end of H3), then arm B; at a refused receive arm A."""
    if rec.get("unsupported_steps_total") != 0 or rec.get("first_unsupported_t") is not None or "SAFE_STOP" not in rec["phases"]:
        return False
    t, pe, k = trace[:, 0], rec["phase_end_core_pose"], (rec.get("safe_stop") or {}).get("k")
    names = list(rec["phases"])
    first = next((i for i, p in enumerate(names) if base(p) == f"P1_{k}"), 0)
    closed = [p for p in names if base(p) == f"H3_{k}"]
    reason = (rec.get("safe_stop") or {}).get("reason", "")

    def both(cols, t0, t1=np.inf) -> bool:
        w = (t > t0 + 1e-9) & (t <= t1 + 1e-9)
        return bool(w.any() and (trace[w][:, cols] > 0).all())
    if reason == "A7d: drop suspected":
        return bool(closed) and first > 0 and both([3, 4], pe[names[first - 1]]["t"], pe[closed[-1]]["t"]) and both([5, 6], pe[closed[-1]]["t"])
    if reason.startswith("A2/I1 failed"):
        return first > 0 and both([3, 4], pe[names[first - 1]]["t"])
    last = names[max(0, names.index("SAFE_STOP") - 1)]                                          # a start or carry check: the hand that held the cube when the operation began
    since = pe[names[max(0, names.index("SAFE_STOP") - 3)]]["t"] if base(last).startswith("C") else pe[last]["t"]
    return both([3, 4], since) or both([5, 6], since)


# ---- STOP ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def happened(C, rec: dict, names: list, turns: dict, ks: list, count: set) -> set:
    """What section 6 of the page names, as (kind, place). ``turns``: half turn -> (log, move); ``ks``: handoffs to look at."""
    out = set()
    for p in names:
        for x in C._phase_failures(rec["phases"], [p]):
            out.add((R2.KINDS.get(C.criterion_id(x), C.criterion_id(x)), base(p)))
        if p.startswith("Z_") and "skipped" in (rec["phases"][p] or {}):
            out.add(("the re-centring gave up", base(p)))
    for tag, (log, move) in turns.items():
        for i in {C.criterion_id(x) for x in C.turn_criteria(log, move, tag)}:
            if i in ("5.2 contacts", "5.2 penetration") or tag in count:
                kind = {"5.2 contacts": R2.KINDS["5.3 contacts"], "5.2 penetration": R2.KINDS["5.3 penetration"]}.get(i) or R2.KINDS.get(i, f"G4 limit {i} in a counted half turn")
                out.add((kind, tag))
    for h in C.handoff_pose_changes(rec)["handoffs"]:
        if h["k"] in ks and h["status"] == "FAIL":
            out.add((R2.KINDS["5.3 handoff-pose"], h["k"]))
    return out


def merged(rec: dict, raw: dict) -> dict:
    """The main line's record with the copy's phases in place of its own, so that G4's judge can be asked about the copy."""
    new = R2.merged(rec, raw)
    new["ops_completed"] = len(rec["ops"])
    return new


def stops(C, t: Tour) -> list[str]:
    """Kinds only (page, section 6)."""
    if t.apart:
        return ["the simulation came apart"]
    rec, out = t.rec, set()
    moves = {tag: mv for _, mv, tag, _ in C.turn_entries(rec)}
    mine = happened(C, rec, list(rec["phases"]), {g: (v, moves.get(g)) for g, v in rec["turn_logs"].items() if "move" in v}, list(C.handoff_numbers(rec).values()), {r["tag"] for r in t.rows})
    theirs = set()
    for r in t.rows:
        raw = t.copies.get(r["tag"])
        if raw and not raw["failed"]:
            theirs |= happened(C, merged(rec, raw), list(raw["phases"]), {r["tag"]: (raw["turn"], r["move"])} if raw.get("turn") else {}, [r["receive"], r["receive"] + 1], {r["tag"]})
            if not (raw.get("identity") or {}).get("same"):
                out.add("main line and copy disturb each other")
    out |= {kind for kind, _ in mine - theirs}
    if rec.get("audit_violations") or rec.get("numerical_failures"):
        out.add("the simulation's own audit complains")
    if rec.get("unsupported_steps_total") != 0 and not any(k == R2.KINDS["5.3 support"] for k, _ in mine):
        out.add(R2.KINDS["5.3 support"])
    s = rec.get("safe_stop")
    if s:
        r = next((r for r in t.rows if s.get("k") in (r["receive"], r["receive"] + 1) and r["tag"] in t.copies), None)
        alike = r is not None and t.copies[r["tag"]].get("stop") == s["reason"]
        kind = own_stop(s["reason"])
        if not alike and kind is None:
            out.add("the tour stopped itself in a turn")
        elif not alike and not held(rec, t.trace):
            out.add(f"{kind}, and the records do not show that the cube was held")
    return sorted(out)


def own_stop(reason: str) -> str | None:
    """The three kinds of early end that the page names; anything else is None."""
    return OWN_STOPS.get(reason) or next((v for k, v in CHECKS.items() if k in reason.lower()), None)


# ---- pairs -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def pairs(t: Tour) -> tuple[list, list]:
    """(pairs with a value on both sides, the others by name). a: without the angle, b: with it."""
    good, left = [], []
    s = None if t.apart else t.rec.get("safe_stop")
    for r in t.rows:
        name = f"d{t.number} {r['tag']}"
        if not t.begun(r):
            left.append(f"{name}: the tour ended before it")
            continue
        raw, log = t.copies[r["tag"]], t.rec["turn_logs"].get(r["tag"])
        in_turn = bool(s) and own_stop(s["reason"]) is None and bool(t.rec["turn_logs"]) and r["tag"] == list(t.rec["turn_logs"])[-1]
        if not log or f"TR_{r['tag']}" not in t.rec["phases"] or in_turn:
            left.append(f"{name}: the main line did not finish the turn")
        elif raw["failed"] or not raw.get("turn") or f"TR_{r['tag']}" not in raw["phases"] or raw["turn"]["move"].get("jam_stop") or ((raw["turn"].get("R2") or {}).get("fired")):
            left.append(f"{name}: the copy did not finish the turn")
        else:
            good.append({**r, "a": float(raw["turn"]["move"]["core_rot_deg"]), "b": float(log["move"]["core_rot_deg"])})
    return good, left


def squares(P: list) -> np.ndarray:
    return np.array([[p["a"] ** 2, p["b"] ** 2] for p in P], float).reshape(-1, 2)


def look(tours: list) -> str:
    return V.look([squares(pairs(t)[0]) for t in tours])


# ---- chance of a false alarm (RELEASE_CHECK_RISK_2026-12-24.md, rule C2c, its programs rc.py and extract.py) ----------------------------------------------------------------------------------------
SD, THR, WIN, WINDOWS, SLOPE = 0.1, 0.11, 30, 4, 2.5
_x, _w = np.polynomial.hermite_e.hermegauss(41)
TARE, WEIGHT = _x * SD / np.sqrt(60), _w / _w.sum()


def false_alarm(load: np.ndarray, time: np.ndarray, start: int) -> np.ndarray:
    """Chance per possible error of the zero point that the release check stops the tour, from the noise-free load."""
    from scipy.stats import norm
    ws = [(start + WIN * w + (w > 0), start + WIN * (w + 1)) for w in range(WINDOWS)]
    ws = [(a, b) for a, b in ws if b < len(time)]
    going, stop = np.ones_like(TARE), np.zeros_like(TARE)
    if not ws:
        return going
    for i, (a, b) in enumerate(ws):
        y, x = load[a:b], time[a:b] - time[a:b].mean()
        m, s, sm, ss = y.mean() - TARE, (x * y).sum() / (x * x).sum(), SD / np.sqrt(len(y)), SD / np.sqrt((x * x).sum())
        ok, rev = norm.sf((THR - m) / sm), norm.cdf((-THR - m) / sm)
        low, up = 1 - ok - rev, norm.sf((SLOPE - s) / ss)
        if i == len(ws) - 1:
            stop += going * (rev + low)
        else:
            stop += going * low * (1 - up)
            going = going * (rev + low * up)
    return stop


def alarms(trace: np.ndarray, signals: dict) -> dict:
    """{release: chance}, and "tour": chance of at least one false alarm, for the releases that this tour made."""
    tt, fz = trace[:, 0], trace[:, 16]
    at = lambda t: np.clip(np.searchsorted(tt, np.asarray(t) - 1e-6), 0, len(tt) - 1)  # noqa: E731
    zero, out, all_ = float(fz[at(signals["H0|t"][-60:])].mean()), {}, np.ones_like(TARE)
    for ph in sorted({k.split("|")[0] for k in signals if k.startswith("H4_")}, key=lambda p: int(p.split("_")[1].split("#")[0])):
        t, ap = signals[f"{ph}|t"], signals[f"{ph}|apA"]
        open_ = np.flatnonzero(ap > (58.5 if signals[f"{ph}|padA_z"][0] > 0.7 else 57.0))
        p = false_alarm(fz[at(t)] - zero, t, int(open_[0])) if len(open_) else np.ones_like(TARE)
        all_ = all_ * (1 - p)
        out[ph] = float((WEIGHT * p).sum())
    return {**out, "tour": float(1 - (WEIGHT * all_).sum())}


# ---- the report ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def g(P: list, only=None) -> float | None:
    M = squares([p for p in P if only is None or only(p)])
    return None if not len(M) or not M[:, 0].sum() else float(1 - M[:, 1].sum() / M[:, 0].sum())


def lying(t: Tour, p: dict) -> dict:
    """Crookedness of the cube in the hand, across the approach, degrees: before and after the turn in arm A's hand, after the next handoff in arm B's."""
    k, tag, out = p["receive"], p["tag"], {}
    for who, poses in (("without", t.copies[tag]["poses"]), ("with", t.rec["phase_end_core_pose"])):
        c = lambda ph, s: [round(float(x), 4) for x in Q.crooked(np.array(poses[ph][s]["R"]))[:2]] if ph in poses else None  # noqa: E731,B023
        w = R2.rotation(poses[f"TURN_{tag}"]["A"]["R"], poses[f"TA_{tag}"]["A"]["R"])
        if abs(np.linalg.norm(w) - p["a" if who == "without" else "b"]) > 1e-6:
            raise ValueError("the twist from the places and from the turn itself differ")
        out[who] = {"before the turn": c(f"TA_{tag}", "A"), "twist": [round(float(x), 4) for x in w[:2]], "after the turn": c(f"TURN_{tag}", "A"), "after the next handoff": c(f"H6_{k + 1}", "B")}
    return out


def report(C, code: Path, out: Path, ended: bool) -> dict:
    P = T3.plan()
    wanted = [t["number"] for t in json.loads(T3.FIXED.read_bytes())["tours"]][:P["look_after"] if ended else None]
    if any(not (out / f"d{n}.ok").is_file() for n in wanted):
        raise RuntimeError("not all tours are complete")
    tours = [Tour(out, n) for n in wanted]
    if any(stops(C, t) for t in tours):
        raise RuntimeError("a STOP is open: the values stay closed")
    L, left = zip(*(pairs(t) for t in tours))
    S, flat = [squares(p) for p in L], [p for q in L for p in q]
    if ended and V.look(S) != "end":
        raise RuntimeError("the look did not end the test")
    word = "DOES NOT HELP" if ended else V.word(S)
    judged = {t.number: C.evaluate_record(t.rec, draw_seed=t.number, expected_moves=t.about["moves"], trace=t.trace, trace_phases=t.names) for t in tours}
    M = squares(flat)
    big = sorted(flat, key=lambda p: -p["a"])[:3]
    X = {(p["tour"], p["tag"]): lying(t, p) for t, q in zip(tours, L) for p in q}
    change = {k: (np.array(v["with"]["before the turn"]) - np.array(v["without"]["before the turn"]), np.array(v["with"]["twist"]) - np.array(v["without"]["twist"])) for k, v in X.items()}
    table = {}
    for n in ("before the turn", "twist", "after the turn", "after the next handoff"):
        q = [v for v in X.values() if v["with"][n] is not None and v["without"][n] is not None]
        table[n] = {**{who: round(float(np.mean([np.dot(v[who][n], v[who][n]) for v in q])), 3) if q else None for who in ("without", "with")}, "turns": len(q)}
    first = {t.number: (q[0]["tag"] if (q := [r for r in t.rows]) else None) for t in tours}
    side = [{**p, "b": p["b"] if p["without_limit_deg"] >= SIDE else p["a"]} for p in flat]
    alarm = {t.number: {k: round(v, 4) for k, v in alarms(t.trace, t.signals).items()} for t in tours}
    passed = [n for n, v in judged.items() if v["pass"]]
    tidy = lambda v: None if v is None else round(v, 3)  # noqa: E731
    sig = [d.sum() for d in (s[:, 0] - s[:, 1] for s in S)]
    return {"what": R2.SENTENCE, "always_with_it": ALWAYS, "row": P["row"], "page": "DESIGN_AIM_V3.md", "unscored": True, "word": word, "ended_at_the_look": ended,
            "whole tours": f"{len(passed)} of {len(tours)} whole tours would have passed G4's own rules", "the others failed by": {n: sorted({C.criterion_id(x) for x in v["failures"]}) for n, v in judged.items() if not v["pass"]},
            "first line": {"mean square with the angle": tidy(float(M[:, 1].mean())), "without it": tidy(float(M[:, 0].mean())), "today's robot so far (37 half turns)": 0.94, "in round 3": 0.77, "share of turns above 1.0 degree without the angle": tidy(float((M[:, 0] > V.LARGE ** 2).mean())),
                           "G without the three largest without the angle": tidy(g([p for p in flat if p not in big]))},
            "G": tidy(g(flat)), "chance_test": tidy(N1.chance_test(np.array(sig))) if len(sig) == 10 else None, "pairs": len(flat), "left_out": [x for q in left for x in q],
            "G of the first counted turn of each tour": tidy(g(flat, lambda p: p["tag"] == first[p["tour"]])), "G of the later ones": tidy(g(flat, lambda p: p["tag"] != first[p["tour"]])), "G without one tour": {t.number: tidy(g(flat, lambda p, n=t.number: p["tour"] != n)) for t in tours},
            "side reading, no word": {"aimed only from (degrees)": SIDE, "G": tidy(g(side)), "aimed": sum(p["without_limit_deg"] >= SIDE for p in flat)},
            "smaller": [sum(p["b"] < p["a"] for p in flat), len(flat)], "largest": {"without": round(max(p["a"] for p in flat), 3), "with": round(max(p["b"] for p in flat), 3)} if flat else None, "with the angle above 1.5": [f"d{p['tour']} {p['tag']}" for p in flat if p["b"] > 1.5],
            "above 2.0 with and without": [f"d{p['tour']} {p['tag']}" for p in flat if p["b"] > LIMIT and p["a"] > LIMIT],
            "slope": dict(zip(("value", "low", "high"), (round(float(x), 3) for x in R2.slope(change)))) if len(change) > 1 and any(np.any(dc) for dc, _ in change.values()) else None, "mean_square_across_the_approach_deg2": table,
            "ended_early": {t.number: {"kind": own_stop(s["reason"]), "after_operations": t.rec["ops_completed"]} for t in tours if (s := t.rec.get("safe_stop"))},
            "turns that do not count above 2.0": [f"d{t.number} {tag}" for t in tours for tag, v in t.rec["turn_logs"].items() if tag not in {r["tag"] for r in t.rows} and v["move"]["core_rot_deg"] > LIMIT],
            "false_alarm_chance": {"per tour": {n: v["tour"] for n, v in alarm.items()}, "releases above 0.001": {f"d{n} {k}": x for n, v in alarm.items() for k, x in v.items() if k != "tour" and x > 0.001}, "note": "chance that the check would have stopped the tour under other noise; PR3: 0.02 per tour"},
            "forecast": {"less twist": 0.55, "not decided": 0.25, "does not help": 0.13, "STOP": 0.07, "G": 0.4}, "replaced": json.loads(T3.FIXED.read_bytes())["replaced"],
            "pairs_deg": [{"tour": p["tour"], "turn": p["tag"], "move": p["move"], "side": p["side"], "angle": p["hand_deg"][:2], "wanted": p["without_limit_deg"], "without the angle": round(p["a"], 4), "with it": round(p["b"], 4), **X[(p["tour"], p["tag"])]} for p in flat]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["check", "look", "report"])
    ap.add_argument("--number", type=int)
    ap.add_argument("--ended", action="store_true")
    ap.add_argument("--code", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    try:
        C = Q.criteria(a.code)
        if a.what == "check":
            bad = lacks(a.out, a.number)
            print("complete: " + ("yes" if not bad else "NO: " + "; ".join(bad)))
            if bad:
                return 7
            t = Tour(a.out, a.number)
            s = None if t.apart else t.rec.get("safe_stop")
            print("ended early: " + (f"yes: {own_stop(s['reason']) or 'in a turn'}" if s else "no"))
            kinds = stops(C, t)
            print("STOP: " + ("no" if not kinds else "YES: " + "; ".join(kinds)))
            return 3 if kinds else 0
        if a.what == "look":
            n = T3.plan()["look_after"]
            print(look([Tour(a.out, t["number"]) for t in json.loads(T3.FIXED.read_bytes())["tours"][:n]]))
            return 0
        print(json.dumps(report(C, a.code, a.out, a.ended), indent=1))
        return 0
    except Exception as e:  # noqa: BLE001
        print(f"cannot be read: {A.where(e)}", file=sys.stderr)                     # kind and place only; the text of an error could hold a value
        return 7


if __name__ == "__main__":
    sys.exit(main())
