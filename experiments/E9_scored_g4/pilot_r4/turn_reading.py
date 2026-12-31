"""Practice round 4 (PR4): how a turn above the limit, and a release where the drop check waited, are read. The rules and their numbers were fixed before the round (DESIGN_ROUND4.md, section 5; from RCA_G4.md version 2, section 10, items 4 and 5, 09197599).
A finding, never a verdict: G4 judges the tours, this page only says why. Records only; no MuJoCo; UNSCORED.

  python -B turn_reading.py RESULTS TRIALS [--out FILE]

Every turn, in arm A's hand (x across the pads, y the pads' normal, z the approach = axis of the turn), degrees:
  place      how far the cube lies from straight before arm B grips (end of TA)
  forecast   where the fixed numbers expected it (aimed turns only)
  twist      the turn of the cube in arm A's hand from the end of TA to the end of TURN; its length is what G4 judges
  followed   how far the cube went along with the swinging axis: twist against (swing - 1) x (place - axis of the side), numbers of RCA_G4.md, section 3; usual 0.5 to 0.7
A turn above 2.0 degrees is given every name that fits:
  forecast error   aimed, and the place is more than 0.5 from the forecast
  unusual drag     followed more than 0.85
  roll             more than half of the twist is about the axis of the turn
  turned by itself  since arm A's last receive the cube turned by more than 0.3 in arm A's hand in a phase in which arm A holds alone and does not carry
  not explained    none of these
Every release where the check waited (fingers_waited): from the closed grip (end of H3) to the end of the release (H4) the cube may move by at most 1 mm and 2 degrees in arm B's hand; and arm B must hold it at the usual depth (within 4.5 mm of the
median of the 168 one-layer releases of PR3 and the ten aimed tours; largest there 3.4). "Against the plan", as RCA_G4.md asked, cannot be used: 124 of those 168 good releases lie more than 1 mm from that median.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "experiments/D28_g4_planner")]
import aim  # noqa: E402

LIMIT, FORECAST, DRAG, SLID = 2.0, 0.5, 0.85, 0.3
SWING = {2: 144.0, 1: 73.0}                                                   # fitted numbers, not measured swings (REVIEW_RCA_G4_2026-12-27.md, 1a, point 4)
AXIS = {"+x": (0.0, 0.30, -0.32), "+y": (0.13, 0.0, -0.54), "-y": (-0.21, 0.0, 0.27)}
MOVED_MM, MOVED_DEG, USUAL_DEPTH_MM, DEPTH_MM = 1.0, 2.0, 187.214, 4.5
STRAIGHT = [np.array(m) for m in (np.array([[s[i] * (p[i] == j) for j in range(3)] for i in range(3)], float) for p in itertools.permutations(range(3)) for s in itertools.product((1, -1), repeat=3)) if np.linalg.det(m) > 0]


def vec(R) -> np.ndarray:
    R = np.asarray(R, float)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    n = np.linalg.norm(w)
    return np.degrees(np.arctan2(n, (np.trace(R) - 1) / 2)) * w / max(n, 1e-15)


def crooked(R) -> np.ndarray:
    R = np.asarray(R, float)
    return vec(R @ max(STRAIGHT, key=lambda q: np.trace(R @ q.T)).T)


def forecasts(ops: list) -> list:
    """Per turn of the plan: (hand axes in the room, side, quarter turns, expected place or None, receive before it or None). Same steps as aim.angles."""
    N = aim.numbers()
    kept, c, before, k, out = np.array(N["kept_through_a_pair"]), np.zeros(3), None, 0, []
    for i, ((W, W1), o) in enumerate(zip(aim._hands(ops, np.array(N["start_direction_of_the_hand"])), ops)):
        if o["op"] == "b_receive":
            k, before = k + 1, (aim._grasp(o), W @ c)
        elif o["op"] == "a_receive":
            k += 1
            c = W1.T @ (kept * before[1] + np.array(N["added_by_a_pair"].get(f"{before[0]} > {aim._grasp(o)}", [0, 0, 0])))
        elif o["op"] == "carry":
            c = c + np.array(N["added_by_a_carry"].get(f"{aim._direction(W)} > {aim._direction(W1)}", [0, 0, 0]))
        else:
            half = o["move"].endswith("2")
            aimed = half and i and ops[i - 1]["op"] == "a_receive"
            out.append({"W": W, "side": o["side"], "q": 2 if half else -1 if o["move"].endswith("'") else 1, "expected": c.copy() if aimed else None, "receive": k if aimed else None})
            slope, push = aim._turn(N["half_turn" if half else "quarter_turn"], o, W)
            c = c + slope @ c + push
    return out


def swing(q: int, side: str, W, place) -> np.ndarray:
    a = -np.sign(q) * np.radians(SWING[abs(q)])
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    return aim.ACROSS @ (R - np.eye(3)) @ aim.ACROSS @ (np.asarray(place) - W.T @ np.array(AXIS[side]))


def alone(rec: dict, tag: str) -> list:
    """Phases from arm A's last receive to the end of TA of this turn in which nothing but arm A should move the cube: arm B away, no carry. (size of the cube's own turn, phase)."""
    names, pe = list(rec["phases"]), rec["phase_end_core_pose"]
    i = names.index(f"TA_{tag}")
    start = max((j for j in range(i) if names[j].startswith(("R6_", "TR_")) or names[j] == "H0"), default=0)
    return [(float(np.linalg.norm(vec(np.array(pe[b]["A"]["R"]) @ np.array(pe[a]["A"]["R"]).T))), b) for a, b in zip(names[start:i], names[start + 1:i + 1]) if not b.startswith("C2_") and a in pe and b in pe]


def turns(rec: dict, ops: list) -> list:
    pe, out = rec["phase_end_core_pose"], []
    angles = (rec.get("aim") or {}).get("angles_deg", {})
    for (tag, log), f in zip(rec["turn_logs"].items(), forecasts(ops)):
        if f"TA_{tag}" not in pe or f"TURN_{tag}" not in pe:
            continue
        A0, A1 = (np.array(pe[f"{p}_{tag}"]["A"]["R"], float) for p in ("TA", "TURN"))
        place, w, u = crooked(A0), vec(A1 @ A0.T), None
        u = swing(f["q"], f["side"], f["W"], place)
        size, followed = float(np.linalg.norm(w)), float(w @ u / (u @ u)) if np.linalg.norm(u) > 0.6 else None
        r = {"turn": tag, "face": log["face"], "twist_deg": round(size, 3), "place": place.round(3).tolist(), "twist": w.round(3).tolist(), "followed": None if followed is None else round(followed, 2)}
        if f["receive"] is not None and str(f["receive"]) in angles:
            told = f["expected"] - np.array(angles[str(f["receive"])])                     # the hand is turned by the angle, so the cube lies turned back by it
            r.update(asked_deg=angles[str(f["receive"])], forecast=told.round(3).tolist(), miss_deg=round(float(np.linalg.norm((place - told)[:2])), 3))
        slid = max(alone(rec, tag), default=(0.0, None))
        r["slid_deg"], r["slid_in"] = round(slid[0], 3), slid[1]
        if size > LIMIT:
            r["read_as"] = [n for n, hit in (("forecast error", r.get("miss_deg", 0) > FORECAST), ("unusual drag", (followed or 0) > DRAG), ("roll", abs(w[2]) > size / 2), ("turned by itself", slid[0] > SLID)) if hit] or ["not explained"]
        out.append(r)
    return out


def waited(rec: dict) -> list:
    pe, out = rec["phase_end_core_pose"], []
    for a in rec.get("A7d_log") or []:
        if not a.get("fingers_waited"):
            continue
        k, r = a["k"], {"release": a["k"], "looks_waited": a["fingers_waited"], "said": a["result"]}
        if f"H3_{k}" in pe and f"H4_{k}" in pe:
            x, y = pe[f"H3_{k}"]["B"], pe[f"H4_{k}"]["B"]
            r["moved_mm"], r["moved_deg"] = round(float(np.linalg.norm(np.subtract(y["p_mm"], x["p_mm"]))), 3), round(float(np.linalg.norm(vec(np.array(y["R"]) @ np.array(x["R"]).T))), 3)
            r["depth_beside_usual_mm"] = round(y["p_mm"][2] - USUAL_DEPTH_MM, 2)
            r["grip"] = "held as gripped" if r["moved_mm"] <= MOVED_MM and r["moved_deg"] <= MOVED_DEG and abs(r["depth_beside_usual_mm"]) <= DEPTH_MM else "NOT AS IT SHOULD BE"
        else:
            r["grip"] = "not recorded"
        out.append(r)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", type=Path)
    ap.add_argument("trials", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    out = {"what": "a finding, no verdict; rules fixed before the round", "tours": {}}
    for t in json.loads(a.trials.read_bytes())["trials"]:
        f = a.results / t["exp"] / f"{t['tid']}.json"
        if not f.is_file():
            out["tours"][t["tid"]] = "no record"
            continue
        rec = json.loads(f.read_bytes())
        out["tours"][t["tid"]] = {"turns": turns(rec, json.loads((HERE.parents[2] / t["plan"]).read_bytes())["ops"]), "waited": waited(rec)}
    miss = [r["miss_deg"] for v in out["tours"].values() if isinstance(v, dict) for r in v["turns"] if "miss_deg" in r]
    out["forecast of all aimed turns"] = {"turns": len(miss), "mean_square_miss_deg2": round(float(np.mean(np.square(miss))), 3) if miss else None, "largest_deg": max(miss, default=None),
                                          "why": "no judge can see whether the hand was really turned; if it was not, the miss would be about as large as the angles asked for. In step 3: 27 turns, 0.31 deg2 (RCA_G4.md, section 4)"}
    text = json.dumps(out, indent=1) + "\n"
    if a.out:
        with open(a.out, "x", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print("forecast of all aimed turns:", {k: v for k, v in out["forecast of all aimed turns"].items() if k != "why"})
    for tid, v in out["tours"].items():
        for r in v["turns"] if isinstance(v, dict) else []:
            if "read_as" in r:
                print(f"{tid} {r['turn']} {r['face']}: {r['twist_deg']} deg, read as {', '.join(r['read_as'])}")
        for r in v["waited"] if isinstance(v, dict) else []:
            print(f"{tid} release {r['release']}: waited {r['looks_waited']} look(s), said {r['said']}; {r['grip']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
