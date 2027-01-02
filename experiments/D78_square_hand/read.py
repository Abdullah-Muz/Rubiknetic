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

PLAN = json.loads((HERE / "plan.json").read_bytes())
TURNS = {f"{j} {t}": c for j, x in PLAN["jobs"].items() for t, c in x["tags"].items()}      # turn -> its copies
GOOD, LARGEST = tuple(PLAN["good"]), PLAN["largest"]

# READING_RULES.md, fixed before the run. Everything against the copy "waited"
DRIFT_SHARE, WITHOUT_LARGEST, FEWER_TURNS = 2 / 3, 0.8, 3     # sum of the squared drift; the same without s28173 t14; so many of the four bad turns with less drift
TWIST_SHARE, GOOD_DRIFT = 1.3, 0.1                            # sum of the squared twist; the good turns' mean drift may grow by so much, degrees
LIMITS = {"drift": (1.0, 0.2), "twist": (2.0, 0.3)}           # G4's own limit, and by how much a turn must be worse for it to count as the copy's doing
RESTLESS = {"drift": 0.10, "twist": 0.25}                       # waited against flown, root mean square over the seven turns: more than this, and waiting alone changes the turns too much to read anything
MOVED_DEG, MOVED_MM, LEFT_DEG = 0.1, 0.1, 0.5                 # how far squaring may move the cube; how far the hand may still be off
SHORT_DEG = 0.5                                               # a told half turn that ends shorter than this was stopped by the robot (a whole one is 0.1 short at most, because a state is stored every 0.02 s)
G4_TURN_DEG, G4_PRESS_MM = 2.0, 0.5                           # G4's own limits for the turn error and for how deep the pieces press into each other (scored.THRESHOLDS; a test compares them)
TOUCHES = ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")
TIE = 1e-9
WORDS = {"NOT DECIDED": "It says nothing about repairing first or starting as it is: the choice stands as before this test, with D76's recommendation",
         "SQUARING DOES HARM": "It speaks against putting this repair into the robot. Starting as it is stays as good or as bad as before; repairing first would need another idea",
         "SQUARING HELPS": "There is now a first tried candidate against the larger danger. If the user wants to repair first, this is what to build: a new program, quarter turns tried, a new practice round, a new freeze (D76: 45 to 67 hours). It does not say by how much the chance of passing would rise, and starting as it is stays open",
         "SQUARING DOES NOT HELP": "It speaks for starting as it is: there is still no tried cure for a turn that goes too far, and repairing first would not touch the larger danger"}


def at_most(x: float, line: float) -> bool:
    """A value exactly on the line keeps it."""
    return x <= line + TIE


def judge(waited: dict, squared: dict, good: tuple = GOOD, largest: str = LARGEST) -> dict:
    """Both: turn -> {drift, twist, and after a turn that broke: broke; squared also: moved}. The harm and what is missing for a help, each in words."""
    harm, lack = [], []
    s = lambda v, k, T: sum(v[t][k] ** 2 for t in T)  # noqa: E731
    harm += [f"{t}: {squared[t]['broke']}" for t in waited if squared[t].get("broke")]
    if harm:
        return {"harm": harm, "lack": ["a turn broke; the sums are not made"]}
    bad = [t for t in waited if t not in good]
    for t in waited:
        harm += [f"{t}: {f}, and not when it only waited" for f in squared[t].get("fails", []) if f not in waited[t].get("fails", [])]
        d, mm = squared[t].get("moved", (0.0, 0.0))
        if not at_most(d, MOVED_DEG) or not at_most(mm, MOVED_MM):
            harm.append(f"{t}: squaring pushed the cube")
        for k, (limit, worse) in LIMITS.items():
            if not at_most(squared[t][k], limit) and at_most(waited[t][k], limit) and not at_most(squared[t][k], waited[t][k] + worse):
                harm.append(f"{t}: {k} now above the limit of {limit:g}, and worse by more than {worse:g}")
    if not at_most(s(squared, "twist", waited), TWIST_SHARE * s(waited, "twist", waited)):
        harm.append("the sum of the squared twist is more than 30 % larger")
    if not at_most(float(np.mean([squared[t]["drift"] - waited[t]["drift"] for t in good])), GOOD_DRIFT):
        harm.append("the good turns drift more, by more than 0.1 degrees on average")
    if not at_most(s(squared, "drift", waited), DRIFT_SHARE * s(waited, "drift", waited)):
        lack.append("the sum of the squared drift is not a third smaller")
    rest = [t for t in waited if t != largest]
    if not at_most(s(squared, "drift", rest), WITHOUT_LARGEST * s(waited, "drift", rest)):
        lack.append(f"without {largest} it is not a fifth smaller")
    if sum(squared[t]["drift"] < waited[t]["drift"] - TIE for t in bad) < FEWER_TURNS:
        lack.append("fewer than three of the four bad turns drift less")
    return {"harm": harm, "lack": lack}


def word(flown: dict, waited: dict, squared: dict, **k) -> dict:
    """Turn -> values, or None where a copy is missing, cannot be read or does not count. Always exactly one word."""
    gone = [f"{t} {n}" for n, v in (("flown", flown), ("waited", waited), ("squared", squared)) for t in waited if v.get(t) is None]
    gone += [f"{t} {n}: {v['broke']}" for n, x in (("flown", flown), ("waited", waited)) for t, v in x.items() if v and v.get("broke")]
    if gone:
        return {"word": "NOT DECIDED", "why": gone}
    alone = {x: float(np.sqrt(np.mean([(waited[t][x] - flown[t][x]) ** 2 for t in waited]))) for x in RESTLESS}
    if (much := [f"waiting alone changed the {x} by {v:.3f} degrees (root mean square), more than {RESTLESS[x]:g}" for x, v in alone.items() if not at_most(v, RESTLESS[x])]):
        return {"word": "NOT DECIDED", "why": much}
    j = judge(waited, squared, **k)
    return {"word": "SQUARING DOES HARM" if j["harm"] else "SQUARING DOES NOT HELP" if j["lack"] else "SQUARING HELPS", "why": j["harm"] or j["lack"], "the drift alone": "would help" if not j["lack"] else j["lack"]}


def width(z: dict, rolling) -> float | None:
    t = z["row_t"][rolling]
    s = (z["sample_t"] >= t[0]) & (z["sample_t"] <= t[-1])
    return float(np.median(z["sample_apB"][s])) if s.any() else None


def layers(z: dict, a: int, b: int) -> dict:
    """The pieces that are not in the turned layer, one by one, about the turn's axis, seen from arm A's hand, degrees. ``stand before``: how they lie in the hand before the move, beside the core's own lean (records before D78 hold the core only);
    ``turned``: between two stored states."""
    S = [np.einsum("ji,jk,nkl->nil", z["row_R_A"][q], z["row_R_cube"][q], z["row_pieces"][q]) for q in (a, b)]
    stay = [n for n, (x, y) in enumerate(zip(*S)) if np.trace(y @ x.T) > 1]                # the turned layer goes far: left out
    say = lambda v: {"count": len(v), **({"mean": float(np.mean(v)), "smallest": float(min(v)), "largest": float(max(v))} if v else {})}  # noqa: E731
    return {"core stands before": float(M.crooked(z["row_R_A"][a], z["row_R_cube"][a])[2]), "stand before": say([float(M.crooked(np.eye(3), S[0][n])[2]) for n in stay]), "turned": say([float(np.degrees(M.rotvec(S[1][n] @ S[0][n].T))[2]) for n in stay])}


def one(folder: Path, name: str) -> dict:
    """One sealed file as values, or why it does not count."""
    try:
        r, z = F.load(folder, name)
        return values(r, z)
    except Exception as e:  # noqa: BLE001
        return {"counts": False, "why": f"cannot be read ({type(e).__name__})"}


def not_square(done: dict, left: float | None) -> str | None:
    """Why a squared copy does not count, whatever became of its turn."""
    if (q := done.get("squared") or {}).get("refused"):
        return f"the last joint was not turned: {q['refused']}"
    return None if left is None or at_most(abs(left), LEFT_DEG) else "the hand was not square"


def fails(m: dict, touched: dict) -> list:
    """G4's own checks of one turn that this one does not keep, beside drift and twist (seq_tour.turn_audit): names only."""
    out = [] if at_most(abs(m["turn_error_deg"]), G4_TURN_DEG) else ["the layer did not end where it should"]
    out += [] if at_most(m["pen_cubie_mm"], G4_PRESS_MM) else ["the pieces were pressed into each other"]
    out += [] if at_most(m["rollback_rot_deg"], LIMITS["drift"][0]) and m["rollback_state_unchanged"] else ["the hand took a layer along on its way back"]
    return out + [f"a touch that is not allowed ({k})" for k in TOUCHES if m[f"{k}_max"] or touched.get(k)]


def values(r: dict, z: dict) -> dict:
    if r.get("failed"):
        if (why := not_square(r["done"], (r["done"].get("squared") or {}).get("left_deg"))):
            return {"counts": False, "why": why}
        return {"counts": True, "broke": "the simulation came apart"}
    m, c, f, s = r["move"], r["copy"], r["first"], r["start"]
    rolling = np.flatnonzero(z["row_rolling"] > 0)
    i = rolling[0]                                                                         # no state during the roll: IndexError, cannot be read
    before, start, grip, end = (M.crooked(a, b) for a, b in ((f["R_A"], f["R_cube"]), (s["R_A"], s["R_cube"]), (z["row_R_A"][i], z["row_R_cube"][i]), (z["row_R_A"][-1], z["row_R_cube"][-1])))
    place = np.array(s["R_A"]).T @ (np.array(s["p_cube"]) - s["p_A"]) * 1e3
    tr = z["trace"]
    held = tr[(tr[:, 0] > s["t"] - 0.2) & (tr[:, 0] <= s["t"])] if s["t"] > f["t"] else tr[:5]
    num = {"drift": float(m["nontarget_drift_deg"]), "twist": float(m["core_rot_deg"])}
    if not np.isfinite([*num.values(), *start, *place]).all():
        return {"counts": False, "why": "a number is not finite"}
    v = {"counts": True, **num, "slip_mm": m["core_slip_mm"], "torque_Nm": m["ft_tau_z_max_Nm"], "turn_error": m["turn_error_deg"], "pad_pressed_mm": m["pen_pad_mm"],
         "fingers_B_mm": width(z, rolling), "hand_left_deg": {"before the grip": M.angle(s["R_B"], r["R_plan"])[0], "when the roll begins": M.angle(z["row_R_B"][i], r["R_plan"])[0]}, "crooked": {"before": before.tolist(), "when the move begins": start.tolist(), "gripped": grip.tolist(), "after": end.tolist()},
         "cube_place_mm": place.tolist(), "finger_force_A_N": {"before": float(held[:, 3:5].sum(1).mean()) if len(held) else None, "smallest in the roll": float(tr[(tr[:, 0] >= z["row_t"][i]) & (tr[:, 0] <= z["row_t"][rolling[-1]])][:, 3:5].sum(1).min())}, "pieces": layers(z, max(0, np.searchsorted(z["row_t"], s["t"]) - 1), -1)}
    told = abs(float(np.degrees(z["row_q7_told"][rolling[-1]] - z["row_q7_told"][i])))           # the robot's second stop (the fingers open too far) only holds the roll: the move itself does not report it
    if m.get("jam_stop") or told < 180 - SHORT_DEG:
        v["broke"] = "the robot stopped the turn"
    v["fails"] = fails(m, r["touched_before_the_move"])
    done = r["done"]
    if c in ("squared", "both"):
        v["last_joint"] = done["squared"]
        if (why := not_square(done, v["hand_left_deg"]["before the grip"])):
            v.update(counts=False, why=why)
    if c in ("no_lean", "both"):
        v["cube_by_hand"] = done["cube_by_hand"]
    return v


def moved(w: dict, q: dict) -> tuple:
    """How far squaring moved the cube in arm A's hand, against the copy that only waited: degrees, mm."""
    d = lambda a, b: float(np.linalg.norm(np.subtract(a, b)))  # noqa: E731
    return d(w["crooked"]["when the move begins"], q["crooked"]["when the move begins"]), d(w["cube_place_mm"], q["cube_place_mm"])


def sums(all_: dict, copy: str, turns) -> dict:
    v = [all_[t].get(copy) or {} for t in turns]
    return {k: round(sum(x[k] ** 2 for x in v), 4) if all(k in x for x in v) else None for k in ("drift", "twist")}


def report(all_: dict) -> dict:
    """``all_``: turn -> copy -> values of ``one``."""
    ok = lambda t, c: v if (v := all_[t][c])["counts"] else None  # noqa: E731
    flown, waited, squared = ({t: ok(t, c) for t in all_} for c in ("flown", "waited", "squared"))
    for t in all_:
        if (w := waited[t]) and (q := squared[t]) and "crooked" in w and "crooked" in q:
            q["moved"] = moved(w, q)
    side = {"+y": ("s28173 t10", "s28173 t14", "s28178 t8", "s28178 t16"), "-y": ("s28173 t2", "s28178 t4", "s28178 t10")}
    groups = {"all seven": tuple(all_), f"without {LARGEST}": tuple(t for t in all_ if t != LARGEST), "the four bad": tuple(t for t in all_ if t not in GOOD), "the three good": GOOD, **side}
    change = {t: {k: round(w[k] - f[k], 3) for k in ("drift", "twist")} if "drift" in (f := all_[t]["flown"]) and "drift" in (w := all_[t]["waited"]) else None for t in all_}
    w = word(flown, waited, squared)
    return {**w, "what it means for the choice": WORDS[w["word"]], "sums of squares": {g: {c: sums(all_, c, T) for c in ("flown", "waited", "squared")} for g, T in groups.items()},
            "what waiting alone changed (waited minus flown)": change,
            "the lean, no word": {"why": "only one of the four bad turns has a cube that leans clearly against its turn; one turn cannot decide it. s28173 t2 hardly leans: what no_lean changes there is what the edit by hand does", **{t: {c: {k: v.get(k, v.get("why") or v.get("broke")) for k in ("drift", "twist")} for c, v in all_[t].items()} for t in all_ if "no_lean" in all_[t]}}, "turns": all_}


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
    lines = []
    if (gone := [j for j in PLAN["jobs"] if not (out / j / "main_line.json").is_file()]):
        rep = {"word": "NOT DECIDED", "why": [f"not flown to the end, or not equal to the record: {', '.join(gone)}. No sealed file was opened"], "what it means for the choice": WORDS["NOT DECIDED"]}
    else:
        rep = report({t: {c: one(out / t.split()[0], f"SEALED_{t.split()[1]}__{c}") for c in ("flown", *copies)} for t, copies in TURNS.items()})
        for t, x in rep["turns"].items():
            for c, v in x.items():
                lines.append(f"{t + ' ' + c:20s} " + (f"drift {v['drift']:.3f}  twist {v['twist']:.3f}  hand off {v['hand_left_deg']['when the roll begins']:+.2f}  torque {v['torque_Nm']:.2f}  slip {v['slip_mm']:.3f}" if "drift" in v else "") + ("" if v["counts"] else f"  DOES NOT COUNT: {v['why']}") + (f"  {v['broke']}" if v.get("broke") else "") + "".join(f"  {f}" for f in v.get("fails", [])))
    rep["ended"] = ended.read_text(encoding="utf-8").strip()
    rep["limits"] = "seven picked turns, four bad and three good: no rate follows. In no_lean and both the cube was set by hand, a diagnosis only. UNSCORED"
    F.write(out / "REPORT.json", (json.dumps(F.plain(rep), indent=1) + "\n").encode())
    print("\n".join([*lines, f"WORD: {rep['word']}", *map(str, rep["why"]), rep["what it means for the choice"]]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
