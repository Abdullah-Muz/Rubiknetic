"""D78: opens the sealed files and says the word of READING_RULES.md (UNSCORED; numpy only). Started by launch.py when everything has ended, or by hand with the same effect; it refuses before that.

  python -B read.py --out DIR      writes DIR/REPORT.json and prints the word and the table
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import files as F  # noqa: E402
import moves as M  # noqa: E402

# READING_RULES.md, fixed before the run
DRIFT_SHARE, TWIST_SHARE, FEWER_TURNS = 2 / 3, 1.05, 3        # sum of squares against the flown turns; at least so many of the five turns with less drift
WORSE_DRIFT, WORSE_TWIST = 0.1, 0.3                           # degrees, no single turn may be worse by more
LIMIT_DRIFT, LIMIT_TWIST = 1.0, 2.0                           # G4's own limits
LEFT, DISTURBED_DEG, DISTURBED_MM = 0.5, 0.1, 0.1             # squared: what may be left, and how far squaring may move the cube
LEAN_LEFT, TILT_CHANGED, PRESSED_MM, HELD_N = 0.2, 0.2, 1.0, 30.0      # no_lean
TIE = 1e-9
COPIES = ("squared", "no_lean", "both")


def at_most(x: float, line: float) -> bool:
    """A value exactly on the line keeps it."""
    return x <= line + TIE


def helps(flown: dict, copy: dict) -> tuple[bool, list]:
    """(does this copy help?, every rule it breaks). Both: turn -> {drift, twist, broke}."""
    no = []
    s = lambda v, k: sum(v[t][k] ** 2 for t in flown)  # noqa: E731
    lost = [t for t in flown if copy[t].get("broke")]
    if lost:
        return False, [f"{t}: {copy[t]['broke']}" for t in lost]
    if not at_most(s(copy, "drift"), DRIFT_SHARE * s(flown, "drift")):
        no.append("the sum of the squared drift is not a third smaller")
    if sum(copy[t]["drift"] < flown[t]["drift"] - TIE for t in flown) < FEWER_TURNS:
        no.append("fewer than three turns have less drift")
    if not at_most(s(copy, "twist"), TWIST_SHARE * s(flown, "twist")):
        no.append("the sum of the squared twist is more than 5 % larger")
    for t in flown:
        for k, worse, limit in (("drift", WORSE_DRIFT, LIMIT_DRIFT), ("twist", WORSE_TWIST, LIMIT_TWIST)):
            if not at_most(copy[t][k], flown[t][k] + worse):
                no.append(f"{t}: {k} worse by more than {worse:g}")
            if not at_most(copy[t][k], limit) and at_most(flown[t][k], limit):
                no.append(f"{t}: {k} now above the limit")
    return not no, no


def word(flown: dict, copies: dict) -> dict:
    """``copies``: name -> turn -> values, or None where a copy is missing or does not count."""
    out = {}
    for c in COPIES:
        lack = [t for t in flown if (copies.get(c) or {}).get(t) is None]
        out[c] = {"read": not lack, "lacks": lack}
        if not lack:
            out[c]["helps"], out[c]["breaks"] = helps(flown, copies[c])
    q, n, b = (out[c].get("helps") for c in COPIES)
    if q is None:
        w, m = "NOT DECIDED", "the copy with the squared hand cannot be read; nothing is said about the remedy"
    elif q:
        w, m = "THE ROLLED HAND IS A CAUSE", "squaring the hand is worth developing" + ("; taking the lean away helps, too" if n else "")
    elif n:
        w, m = "THE LEAN IS THE CAUSE", "squaring the hand alone is no remedy; the lean would have to be foretold or seen"
    elif b:
        w, m = "ONLY BOTH TOGETHER HELP", "squaring the hand alone is no remedy"
    elif n is None or b is None:
        w, m = "SQUARING IS NO REMEDY", "what the lean does cannot be read"
    else:
        w, m = "NEITHER", "no repair is proposed from this test"
    return {"word": w, "means": m, "copies": out}


def width(r: dict, z: dict, rolling) -> float | None:
    t = z["row_t"][rolling]
    s = (z["sample_t"] >= t[0]) & (z["sample_t"] <= t[-1])
    return float(np.median(z["sample_apB"][s])) if s.any() else None


def layers(z: dict, a: int, b: int) -> dict:
    """Turning about the turn's axis, between two stored states, of every piece that is not in the turned layer, seen from arm A's hand, degrees: the first look at single pieces."""
    S = [np.einsum("ji,jk,nkl->nil", z["row_R_A"][q], z["row_R_cube"][q], z["row_pieces"][q]) for q in (a, b)]
    turn = np.array([np.degrees(M.rotvec(y @ x.T))[2] if np.trace(y @ x.T) > 1 else np.nan for x, y in zip(*S)])        # the turned layer goes far: left out
    return {"count": int(np.isfinite(turn).sum()), "mean": float(np.nanmean(turn)), "smallest": float(np.nanmin(turn)), "largest": float(np.nanmax(turn))}


def one(folder: Path, name: str) -> dict:
    """One sealed file as values, or why it does not count."""
    try:
        r, z = F.load(folder, name)
    except Exception as e:  # noqa: BLE001
        return {"counts": False, "why": f"cannot be read ({type(e).__name__})"}
    if r.get("failed"):
        return {"counts": True, "broke": "the simulation came apart"}
    m, c = r["move"], r["copy"]
    f, s = r["first"], r["start"]
    rolling = np.flatnonzero(z["row_rolling"] > 0)
    if not len(rolling):
        return {"counts": False, "why": "no state during the roll"}
    i = rolling[0]
    before, start, grip, end = (M.crooked(a, b) for a, b in ((f["R_A"], f["R_cube"]), (s["R_A"], s["R_cube"]), (z["row_R_A"][i], z["row_R_cube"][i]), (z["row_R_A"][-1], z["row_R_cube"][-1])))
    tr = z["trace"]
    held = tr[(tr[:, 0] > s["t"] - 0.2) & (tr[:, 0] <= s["t"])] if s["t"] > f["t"] else tr[:5]
    v = {"counts": True, "drift": m["nontarget_drift_deg"], "twist": m["core_rot_deg"], "slip_mm": m["core_slip_mm"], "torque_Nm": m["ft_tau_z_max_Nm"], "turn_error": m["turn_error_deg"], "pad_pressed_mm": m["pen_pad_mm"],
         "fingers_B_mm": width(r, z, rolling), "hand_left_deg": {"before the grip": M.angle(s["R_B"], r["R_plan"])[0], "when the roll begins": M.angle(z["row_R_B"][i], r["R_plan"])[0]}, "crooked": {"before": before.tolist(), "when the move begins": start.tolist(), "gripped": grip.tolist(), "after": end.tolist()},
         "finger_force_A_N": {"before": float(held[:, 3:5].sum(1).mean()) if len(held) else None, "smallest in the roll": float(tr[(tr[:, 0] >= z["row_t"][i]) & (tr[:, 0] <= z["row_t"][rolling[-1]])][:, 3:5].sum(1).min())}, "pieces": layers(z, max(0, np.searchsorted(z["row_t"], s["t"]) - 1), -1)}
    if m.get("jam_stop"):
        v["broke"] = "the robot stopped the turn"
    why, done = [], r["done"]
    if c in ("squared", "both"):
        q = done["squared"]
        v["last_joint"] = q
        ref = np.array((done.get("cube_by_hand") or {}).get("crooked_set_deg") or before)
        v["squaring_moved_the_cube"] = {"deg": float(np.linalg.norm(start - ref)), "mm": float(np.linalg.norm(np.array(s["R_A"]).T @ (np.array(s["p_cube"]) - s["p_A"]) - np.array(f["R_A"]).T @ (np.array(f["p_cube"]) - f["p_A"])) * 1e3)}
        if q.get("refused"):
            why.append(f"the last joint was not turned: {q['refused']}")
        elif not at_most(abs(v["hand_left_deg"]["before the grip"]), LEFT):
            why.append("the hand was not square")
        if not at_most(v["squaring_moved_the_cube"]["deg"], DISTURBED_DEG) or not at_most(v["squaring_moved_the_cube"]["mm"], DISTURBED_MM):
            why.append("squaring disturbed the cube")
    if c in ("no_lean", "both"):
        h = done["cube_by_hand"]
        v["cube_by_hand"] = h
        if not at_most(abs(start[2]), LEAN_LEFT) or not at_most(float(np.linalg.norm(start[:2] - before[:2])), TILT_CHANGED):
            why.append("the cube did not stay as it was set")
        if not at_most(h["pressed_after_mm"], PRESSED_MM):
            why.append("the cube was pressed too far into the pads")
        if v["finger_force_A_N"]["before"] is None or v["finger_force_A_N"]["before"] < HELD_N:
            why.append("arm A did not hold the cube as before")
    return v if not why else {**v, "counts": False, "why": "; ".join(why)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    out = ap.parse_args().out
    ended = out / "ENDED"
    if not ended.is_file():
        print("REFUSED: not everything has ended; the sealed files stay closed")
        return 2
    if (out / "REPORT.json").exists():
        print("REFUSED: REPORT.json exists; it is read once")
        return 2
    jobs = json.loads((HERE / "plan.json").read_bytes())["jobs"]
    flown, copies, lines, all_ = {}, {c: {} for c in COPIES}, [], {}
    bad = [j for j in jobs if not (out / j / "main_line.json").is_file()]
    if bad:
        rep = {"word": "NOT DECIDED", "means": f"not flown to the end, or not equal to the record: {', '.join(bad)}. No sealed file was opened", "ended": ended.read_text(encoding="utf-8").strip()}
    else:
        for j, x in jobs.items():
            for t in x["tags"]:
                for c in ("flown", *COPIES):
                    v = all_[f"{j} {t} {c}"] = one(out / j, f"SEALED_{t}__{c}")
                    if c == "flown":
                        flown[f"{j} {t}"] = v
                    else:
                        copies[c][f"{j} {t}"] = v if v["counts"] else None
        w = word(flown, copies) if all(v["counts"] and "drift" in v for v in flown.values()) else {"word": "NOT DECIDED", "means": "a flown turn cannot be read"}
        rep = {**w, "sums of squares": {c: {k: (round(sum(v[t][k] ** 2 for t in flown), 4) if all(v.get(t) and k in v[t] for t in flown) else None) for k in ("drift", "twist")} for c, v in (("flown", flown), *copies.items())},
               "without s28173 t14": {c: {k: (round(sum(v[t][k] ** 2 for t in flown if t != "s28173 t14"), 4) if all(v.get(t) and k in v[t] for t in flown) else None) for k in ("drift", "twist")} for c, v in (("flown", flown), *copies.items())}, "turns": all_, "ended": ended.read_text(encoding="utf-8").strip()}
        for k, v in all_.items():
            lines.append(f"{k:24s} " + (f"drift {v['drift']:.3f}  twist {v['twist']:.3f}  hand left {v['hand_left_deg']['when the roll begins']:+.2f}  fingers {v['fingers_B_mm']:.2f}  torque {v['torque_Nm']:.2f}  slip {v['slip_mm']:.3f}" if "drift" in v else "") + ("" if v["counts"] else f"  DOES NOT COUNT: {v['why']}") + (f"  {v['broke']}" if v.get("broke") else ""))
    rep["limits"] = "five turns picked because they were bad or are like those: no rate follows. In no_lean and both the cube was set by hand, a diagnosis only. UNSCORED"
    F.write(out / "REPORT.json", (json.dumps(F.plain(rep), indent=1) + "\n").encode())
    print("\n".join([*lines, f"WORD: {rep['word']}", rep["means"]]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
