"""D74: numbers of the frozen G4 registration (caa08d32) worked out again from records, results and programs, and compared with its sentences.

  python -X utf8 -B check_numbers.py [--aim-records DIR]      writes results/numbers.json and prints what does not fit; exit 1 if a sentence is not found

Each check names a sentence of the text and says whether the value worked out fits it. Records only: no simulation, no planner. The 30 scored plans and their gaps are not opened here; what the text
says of them had been counted before by the report's checker (experiments/G7_techreport_checks/verify_rows_p276_p312_out_2027-01-01.md).
DIR: raw records of the ten aiming tours, not in the repository; without it two checks are left out.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
E9 = "experiments/E9_scored_g4/"
ROUNDS = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3", "PR4": "pilot_r4"}
OUT = []


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"\n> ?", "\n", s)).replace("**", "").replace("*", "").replace("`", "")


def text(p):
    return (ROOT / p).read_text(encoding="utf-8")


def load(p):
    return json.loads(text(p))


REG = norm(text("experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md"))
WORDS = norm(text(E9 + "patches/r4/WORDS_FOR_THE_USER_R4.md"))


def check(place, words, ok, source, value="", doc=REG):
    """A sentence as it stands in the text, and whether the value worked out fits it."""
    w = norm(words)
    OUT.append({"place": place, "sentence": w, "result": "SENTENCE NOT FOUND" if w not in doc else "fits" if ok else "DOES NOT FIT", "value": str(value), "source": source})


def fits(place, words, source, doc=REG):
    """`words` was built from the values worked out: they fit if the words stand in the text."""
    check(place, words, True, source, "in the words", doc)


def missing(place, value, source):
    OUT.append({"place": place, "sentence": "(nothing is said of it)", "result": "MISSING", "value": value, "source": source})


def turns(rs):
    return [(t, k, v["face"], v["move"]) for t, r in rs.items() for k, v in r["turn_logs"].items()]


def upper(n, k=0.05):
    return 100 * (1 - k ** (1 / n))


def plan_of(r):
    return json.loads((ROOT / ("experiments/" + r["plan"].replace("\\", "/").split("/experiments/")[-1])).read_bytes())


def joint(o, k):
    """Joint k in degrees in every posture of an operation (a list of seven numbers)."""
    if isinstance(o, dict):
        for v in o.values():
            yield from joint(v, k)
    elif isinstance(o, list):
        if len(o) == 7 and all(isinstance(x, (int, float)) for x in o):
            yield math.degrees(o[k - 1])
        else:
            for x in o:
                yield from joint(x, k)


def way_back(steps):
    """Degrees of arm B's way back after each turn (rule of arm_moves.py and joint_speed_study.py, 515c8236)."""
    pads, rolled, out = "y", 0, []
    for st in steps:
        if st["kind"] == "reorient" or (st["kind"] == "handoff" and st["edge"][1] != "A"):
            continue
        axis = "y" if st["kind"] == "turn" else st["edge"][4][-1]
        total = rolled + 90 * (axis != pads)
        if st["kind"] == "turn":
            out.append(abs((total if st["face_dir"] == "+x" else 0) + {1: 90, 2: 180, 3: -90}[st["edge"][3]]))
        pads, rolled = axis, 0 if st["kind"] == "turn" else total
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aim-records", type=Path)
    a = ap.parse_args()
    R = {lab: {Path(f).stem: json.loads(Path(f).read_bytes()) for f in sorted(glob.glob(f"{ROOT}/{E9}{d}/run/results/{lab}/s*.json"))} for lab, d in ROUNDS.items()}
    P4, P4s = R["PR4"], "PR4, ten records"
    T = {lab: turns(rs) for lab, rs in R.items()}
    rep = {k: load(f"experiments/D36_pilot_report/results/{k.lower()}_pilot_final{'_v8' if k == 'PR3' else ''}.json") for k in ROUNDS}

    def top(lab, q, hold=None):
        return max((x for x in T[lab] if hold is None or R[lab][x[0]]["hold"] == hold), key=lambda x: abs(x[3][q]))

    # margins against the limits of section 5
    lim = {"core_rot_deg": 2.0, "nontarget_drift_deg": 1.0, "turn_error_deg": 2.0, "core_slip_mm": 1.0, "pen_cubie_mm": 0.5, "rollback_rot_deg": 1.0}
    used = {q: (abs(top("PR4", q)[3][q]) / lim[q], top("PR4", q)) for q in lim}
    drift, twist = top("PR4", "nontarget_drift_deg"), top("PR4", "core_rot_deg")
    dv, tv = drift[3]["nontarget_drift_deg"], twist[3]["core_rot_deg"]
    check("12 item 7", "The thinnest judged margin of all is the twist of the core in a turn: 1.776° of 2.0° in PR4", max(used, key=lambda q: used[q][0]) == "core_rot_deg", P4s,
          "; ".join(f"{q} {100 * u:.1f} % of its limit ({x[0]} {x[1]}, {abs(x[3][q]):.3f})" for q, (u, x) in sorted(used.items(), key=lambda z: -z[1][0])))
    fits("12 item 7", f"{tv:.3f}° of 2.0° in PR4 ({twist[0]}, turn {twist[1]}, {twist[2]})", P4s)
    nxt = sorted(T["PR4"], key=lambda x: -x[3]["core_rot_deg"])[1]
    t10, t3 = top("D10", "core_rot_deg", "c1")[3]["core_rot_deg"], top("PR3", "core_rot_deg")[3]["core_rot_deg"]
    fits("12 item 7", f"next {nxt[3]['core_rot_deg']:.3f}° ({nxt[0]}, {nxt[1]}); PR3 had {t3:.3f}°, D10 {t10:.3f}°", "records")
    mm = {k: v["a_verdict_criteria"]["d8_summary_reported_only"] for k, v in rep.items()}
    k1, k2 = max(mm, key=lambda k: mm[k]["max_translation_mm"]), max(mm, key=lambda k: mm[k]["max_rotation_deg"])
    fits("12 item 7", f"Handoff: {mm[k1]['max_translation_mm']:.3f} mm of 1 mm ({k1}) and {mm[k2]['max_rotation_deg']:.3f}° of 2° ({k2}) at most", "D36 reports of the four rounds")
    fits("0 item 19", f"the largest twist with one-layer grips was {t10:.3f} degrees in D10, {t3:.3f} in PR3 and {tv:.3f} in PR4", "records")
    check("0 item 19", "a turn can twist the core by more than 2.0 degrees, and the drop check can stop a good tour by mistake", dv < 0.888, P4s, f"incomplete: the drift, {dv:.3f} of 1.0 in {drift[0]} {drift[1]}, is not named")
    off = max((r["t0"]["start"]["core_offset_from_nominal_mm"], t) for t, r in P4.items())
    d73 = load("experiments/D73_drift_margin/results/start_correction.json")["registered range (up to 1 mm per axis)"]
    missing("12", f"place of the cube at the start, judged by 5.1: {off[0]:.2f} of 3.0 mm in PR4 ({off[1]}), {d73['largest, mm']:.2f} mm in the worst of {d73['starts']} recorded starts with the registered range", P4s + ", D73 start_correction.json")
    # handoffs, carries
    for k, n, a1, a2 in (("PR4", 166, "max 0.239 mm / 0.73° (limits", "PASS 166 / FAIL 0 / NOT_CHECKABLE 0"), ("D10", 60, "max 0.330 mm / 0.534°;", "60 judged handoffs PASS, 0 FAIL")):
        m = mm[k]
        v = f"{m['max_translation_mm']:.3f} mm, {m['max_rotation_deg']:.3f} deg, {m['statuses']}"
        check("5.3", a1, f"{m['max_translation_mm']:.3f} mm" in a1, f"D36 report {k}", v)
        check("5.3", a2, m["statuses"]["PASS"] == n and m["statuses"]["FAIL"] == 0, f"D36 report {k}", v)
    car = {k: v["a_verdict_criteria"]["verdict"]["carries (reported, N-R3-2 A)"] for k, v in rep.items() if k != "D10"}
    one = [c["d31_mm"] for cs in car["PR4"]["per_record"].values() for c in cs]
    c4, seg = car["PR4"], {k: c["max_segment_max_mm"] for k, c in car.items()}
    fits("5.3", f"{len(one)} carries; per-carry displacement (D31 metric) {min(one):.3f}-{max(one):.3f} mm, end max {c4['max_end_mm']:.3f} mm; holding-segment maximum {c4['max_segment_max_mm']:.3f} mm; "
         f"post-carry static drift max {c4['max_post_carry_static_drift_mm']:.3f} mm", "carry values of verdict.py in the D36 report")
    err = len(rep["PR2"]["e_carry_slip"]["errors"]), rep["PR2"]["e_carry_slip"]["summary"]["n_carries"]
    segs = ", ".join(f"{k} {v:.3f}" for k, v in seg.items())
    check("12 item 10", "up to 1.847 mm per carry, PR4, and 3.328 mm over one holding stretch, PR3", max(seg, key=seg.get) == "PR3", "carry values of verdict.py in the D36 reports",
          f"{segs} mm. PR2's own section on carries had broken off ({err[0]} errors, {err[1]} carries); the verdict section of the same file holds its values")
    check("5.4", "all other recorded segments 0.98-1.43 mm", max(seg.values()) < 1.43, "the same", f"true of the records D32 read on 2026-12-10; since then {segs} mm")
    fired = [(t, k) for t, r in P4.items() for k, v in r["turn_logs"].items() if v["R2"]["fired"] or v["move"]["jam_stop"]]
    check("8", "A2/I1 retries 0 (in 0 tours); R2 fires 0 and jam_stop 0 over 60 turns; SAFE_STOP 0", not fired and len(T["PR4"]) == 60 and not any(r["retries"] or r["safe_stop"] for r in P4.values()), P4s)
    # drop check
    rel = {lab: [(t, x) for t, r in rs.items() for x in r["A7d_log"]] for lab, rs in R.items()}
    twice = sorted((t, x["k"], round(x["t_decision"] - x["t_sep"], 2)) for t, x in rel["PR4"] if len(x["windows"]) > 1)
    check("8", "83 releases of arm A, 20 of them over the edge E_z; 2 looked at twice (s28176 handoff 13 and s28179 handoff 9, both E_z, both ok after 0.30 s)",
          len(rel["PR4"]) == 83 and twice == [("s28176", 13, 0.3), ("s28179", 9, 0.3)] and rep["PR4"]["h_round2"]["counting"]["all"]["e_z"]["executed"] == 20, P4s, twice)
    seen = sum(isinstance(x["t_sep"], float) for _, x in rel["PR4"])
    check("5.5", "It was seen in all 83 releases of round 4 and in every release of D45", seen == 83, P4s + " (D45 not worked out again)", seen)
    touch = 0
    for t, r in R["PR3"].items():
        with np.load(ROOT / f"{E9}pilot_r3/run/results/PR3/{t}.trace.npz", allow_pickle=False) as z:
            tr = np.array(z["tr"])[:, :7]
        for x in r["A7d_log"]:
            i = int(np.searchsorted(tr[:, 0], x["t_decision"] - 1e-9))
            touch += tr[min(i, len(tr) - 1), 3:5].max() > 0
    check("12 item 28", "in 59 of 82 releases of PR3 arm A still touched the cube", touch == 59 and len(rel["PR3"]) == 82, "PR3, force of arm A's fingertips (trace) at the moment of the decision", f"{touch} of {len(rel['PR3'])}")
    if a.aim_records:
        c1 = [x for lab in ("PR2", "PR3") for t, x in rel[lab] if R[lab][t]["hold"] == "c1"] + [x for f in glob.glob(f"{a.aim_records}/aim3/d*/SEALED_tour.json") for x in json.loads(Path(f).read_bytes())["A7d_log"]]
        more = sum(len(x["windows"]) > 1 for x in c1)
        check("12 item 19", "in 7 of 208 one-layer releases only its second or third look was good enough", (more, len(c1)) == (7, 208), "one-layer tours of PR2 and PR3, ten aiming tours", f"{more} of {len(c1)}")
        check("12 item 19", "The check of P-198 had stopped none", all(x["result"] == "ok" for x in c1), "the same")
    low = {lab: min(x["mean_N"] for _, x in rel[lab] if x["result"] == "ok") for lab in ("PR2", "PR3", "PR4")}
    missing("12 item 7", "smallest load at which the drop check said ok: " + ", ".join(f"{k} {v:.3f}" for k, v in low.items()) + " N; limit 0.11 N (8 names 0.216 N, from before the rounds)", "records")
    waits = [r["mem_wait"] for lab in ("PR2", "PR3", "PR4") for r in R[lab].values()]
    check("12 item 14", "in none of the 30 tours of rounds 2 to 4 did the runner have to wait", len(waits) == 30 and not any(waits), "records")
    check("12 item 16", "it armed in no clean record (D10: 33 A7d releases, D46: 7)", len(rel["D10"]) == 33 and not any(x.get("mode") == "watch" for _, x in rel["D10"]), "D10 records (D46 not opened)", len(rel["D10"]))
    # rounds
    per = {k: {x["id"].split("/")[1]: x["pass_"] for x in v["a_verdict_criteria"]["per_trial"]} for k, v in rep.items()}
    check("0 item 2", "2 of 6 tours passed (s28145, s28146)", [t for t, p in per["D10"].items() if p] == ["s28145", "s28146"], "D36 report D10", per["D10"])
    stops = {t: r["handoffs_completed"] + 1 for t, r in R["D10"].items() if r["safe_stop"] and r["safe_stop"]["reason"].startswith("A7d")}
    check("0 item 2", 'three A7d "drop suspected" at A→B handoffs (s28147 k13, s28148 k7, s28150 k5)', stops == {"s28147": 13, "s28148": 7, "s28150": 5}, "D10 records", stops)
    s = {t: tuple(round(max(v["move"][q] for v in r["turn_logs"].values()), 3) for q in ("core_rot_deg", "nontarget_drift_deg")) for t, r in R["PR2"].items() if not per["PR2"][t]}
    check("0 item 18", "s28151 and s28157 by a core rotation of 2.195 and 2.263 degrees in a turn (limit 2.0; s28151 also by a drift of 1.391, limit 1.0), s28153 by two refused grasps at a handoff, and one of its turns was above the limit, "
          "too (2.155)", s["s28151"] == (2.195, 1.391) and s["s28157"][0] == 2.263 and s["s28153"][0] == 2.155 and len(s) == 3, "PR2 records", s)
    hold = Counter((R["PR2"][t]["hold"], p) for t, p in per["PR2"].items())
    check("0 item 18", "With the one-layer grip 5 of 5 tours passed, with the two-layer grip 2 of 5", hold["c1", True] == 5 and hold["straddle", True] == 2 and len(per["PR2"]) == 10, "D36 report PR2", dict(hold))
    check("0 item 18", "Fisher one-sided p = 0.083", round(math.comb(5, 3) / math.comb(10, 3), 3) == 0.083, "worked out")
    check("0 item 2", "both judges agree on all ten", all(per["PR4"].values()) and len(per["PR4"]) == 10 and load("experiments/D36_pilot_report/results/pr4_pilot_final_reading.json")["independent_rejudge"] == "AGREE", "D36 report PR4")
    ops = {lab: (max(r["ops_completed"] for r in rs.values()), max(r["handoffs_completed"] for r in rs.values())) for lab, rs in R.items()}
    fits("12 item 29", f"No tour of the four rounds had more than {max(x for x, _ in ops.values())} operations or {max(x for _, x in ops.values())} handoffs", "records")
    fits("12 item 26", f"The finger pads sink into the cube by up to {max(top(q, 'pen_pad_mm')[3]['pen_pad_mm'] for q in R):.1f} mm (PR4: {top('PR4', 'pen_pad_mm')[3]['pen_pad_mm']:.3f})", "records of four rounds")
    fits("12 item 25", f"done for the {sum(len(T[q]) for q in ('D10', 'PR2', 'PR3'))} turns of D10, PR2 and PR3", "records")
    first = {t: round(turns({t: r})[0][3]["core_rot_deg"], 2) for lab in R for t, r in R[lab].items() if r["ops"][0].startswith("turn:") and r["ops"][0].endswith("2")}
    check("12 item 34", "No tour of PR4 began like that; one in D10 (s28149) and one in PR3 (s28168) did, with a twist of 0.02 and 0.39 degrees", first == {"s28149": 0.02, "s28168": 0.39}, "records", f"judged twist {first}; 0.02 and 0.39 are only the part across the hand's approach axis (D73: turns.json, w)")
    # limits of the maker
    n, back, j4 = Counter(), {lab: Counter() for lab in R}, 0.0
    for lab, rs in R.items():
        for r in rs.values():
            p = plan_of(r)
            back[lab].update(way_back(p["steps"]))
            j4 = min([j4, *(x for o in p["ops"] if o["op"] in ("carry", "a_receive") for x in joint(o, 4))])
            over = [(i < r["ops_completed"], max(joint(o, 2)) > 116) for i, o in enumerate(p["ops"]) if o["op"] == "carry"]
            for what, rows in (("planned", over), ("flown", [x for x in over if x[0]])):
                n[lab, what, "carries"] += len(rows)
                n[lab, what, "over"] += sum(x for _, x in rows)
                n[lab, what, "tours"] += any(x for _, x in rows)
    tot = {w: [sum(n[lab, w, q] for lab in R) for q in ("over", "carries", "tours")] for w in ("planned", "flown")}
    check("12 item 22", "In PR4 2 of 47 carries, in 2 of 10 tours (draws 528179 and 528180), go to 120.0 degrees at arm A's joint 2", [n["PR4", "flown", q] for q in ("over", "carries", "tours")] == [2, 47, 2], "records and plans of PR4")
    check("12 item 22", "in all four rounds 19 of 179 carries in 12 of 36 tours", tot["flown"] == [19, 179, 12], "records and plans of four rounds", f"that counts the plans; flown were {tot['flown'][0]} of {tot['flown'][1]} carries, in {tot['flown'][2]} tours (five tours broke off)")
    check("12 item 22", "Joint 4 stays inside it in every plan of the four rounds", j4 >= -6, "arm A, carries and receives in the 36 plans", f"lowest {j4:.1f} degrees, sheet -6")
    proof = load(E9 + "pilot_r4/proof_a/RESULT.json")
    check("12 item 15", "The robot of the scored run has been flown in PR4 only: 10 tours", False, "pilot_r4/proof_a/RESULT.json", f"also in proof run A ({proof['word']}): tour 887114, which fails by its twist of 2.12 degrees")
    fast = {lab: sum(v for k, v in c.items() if k >= 180) for lab, c in back.items()}
    fits("12 item 23", f"In PR4 this concerns {fast['PR4']} of 60 turns ({back['PR4'][180]}, {back['PR4'][270]} and {back['PR4'][360]}), in PR3 {fast['PR3']} of 60", "plans of PR3 and PR4")
    peak = [x * math.pi / 2 for x in (180, 270, 360)]
    check("12 item 23", "the commanded peak is 283, 424 or 565 degrees per second", all(abs(x - y) < 1 for x, y in zip(peak, (283, 424, 565))), "half a cosine over one second", [round(x, 1) for x in peak])
    # aiming
    am = [x for t in load("experiments/D36_pilot_report/results/pr4_pilot_final_turns.json")["tours"].values() for x in t["turns"] if "asked_deg" in x]
    fits("12 item 19", f"In PR4 arm A aimed at all {len(am)} half turns; the largest twist of the core in any turn was {tv:.3f} degrees of 2.0, and the mean square over the {len(am)} half turns "
         f"{sum(x['twist_deg'] ** 2 for x in am) / len(am):.2f} deg²", "pr4_pilot_final_turns.json")
    Q = json.loads(subprocess.run(["git", "-c", "safe.directory=*", "-C", str(ROOT), "show", "5d75ae6a:experiments/D62_g4_repairs/results/REPORT_aim_step3_2026-12-27.json"], check=True, capture_output=True).stdout)["pairs_deg"]
    ko, kw = (next(k for k in Q[0] if k.startswith(z)) for z in ("without", "with "))

    def gain(rows):
        return 1 - sum(x[kw] ** 2 for x in rows) / sum(x[ko] ** 2 for x in rows)
    g, g3, worse, by = gain(Q), gain(sorted(Q, key=lambda x: -x[ko])[3:]), sum(x[kw] > x[ko] for x in Q), Counter()
    for x in Q:
        by[x["tour"]] += x[kw] ** 2 - x[ko] ** 2
    fits("12 item 19", f"{100 * g:.0f} % less mean square of the twist against copies without the angle, which is a twist about {100 * (1 - math.sqrt(1 - g)):.0f} % smaller", "5d75ae6a")
    check("12 item 19", f"in three of the ten tours and in {worse} of the 27 half turns it was more; without the three turns that twisted most without the angle the 38 % are {100 * g3:.0f} %", sum(v > 0 for v in by.values()) == 3 and len(by) == 10, "5d75ae6a")
    check("12 item 19", "no half turn was brought from above the limit to below it", not any(x[ko] > 2 >= x[kw] for x in Q), "5d75ae6a")
    check("12 item 19", "So far 1 of 54 aimed half turns in new tours was above the limit", len(Q) + len(am) == 54 and sum(x[kw] > 2 for x in Q) == 1 and max(x["twist_deg"] for x in am) < 2, "5d75ae6a, PR4")
    fits("12 item 19", hashlib.sha256((ROOT / "experiments/D28_g4_planner/aim_numbers.json").read_bytes().replace(b"\r\n", b"\n")).hexdigest(), "aim_numbers.json")
    # section 6
    for N, k in ((10, "25.9 % (30 %)"), (20, "13.9 % (15 %)"), (30, "9.5 % (10 %)")):
        check("6, table", k, f"{upper(N):.1f} % ({300 / N:.0f} %)" == k, "worked out")
    for p_, k, ok in (("6", "0.74 at p = 1 %, 0.40 at 3 %, 0.21 at 5 %", [round((1 - p) ** 30, 2) for p in (.01, .03, .05)] == [.74, .40, .21]), ("0 item 2", "up to 31 % per tour (exact, two-sided 95 %)", round(upper(10, .025)) == 31),
                      ("0 item 17", "5 of 5 fits a miss rate of up to 45 %", round(upper(5)) == 45), ("6", "(53/54) to the power of 38.4 = 0.49", round((53 / 54) ** 38.4, 2) == .49),
                      ("6", "(53/54) to the power of 34 = 0.53", round((53 / 54) ** 34, 2) == .53), ("6", "by simple counting about 1 in 4 (0.23, from 1 of 27)", abs((26 / 27) ** 38.4 - .23) < .006)):
        check(p_, k, ok, "worked out")
    wall = [r["wall_s"] for r in P4.values()]
    fits("6", f"10 tours, measured wall {min(wall) / 60:.0f}-{max(wall) / 60:.0f} min per tour ({sum(wall) / 3600:.1f} h in all)", P4s)
    st = [json.loads(x) for x in text(E9 + "pilot_r4/run/results/STARTS.txt").splitlines() if x.strip()]
    el = (datetime.fromisoformat(rep["PR4"]["b_kill_resume"]["logs"]["pilot_done_mtime_utc"]) - datetime.fromisoformat(st[0]["time"])).total_seconds() / 3600
    check("6", "From the hours of PR4 (1.8 to 2.1 per whole tour) about 50 to 55 h", el / 10 < 2.15, "STARTS.txt, time of PILOT_DONE", f"by the clock the ten tours took {el:.1f} h ({el / 10:.1f} per tour); wall_s has {sum(wall) / 3600:.1f} h; the laptop slept at least twice (P-287)")
    dw = [r["wall_s"] for r in R["D10"].values()]
    check("6", "1746-9320 s per tour, 8.95 h in total", (round(min(dw)), round(max(dw)), round(sum(dw) / 3600, 2)) == (1746, 9320, 8.95), "D10 records")
    rss = {q: max(r["peak_rss_mb"] for r in rs.values()) for q, rs in R.items()}
    fits("7.3", f"{rss['PR2']:.0f}, {rss['PR3']:.0f} and {rss['PR4']:.0f} MB", "records")
    check("7.3", "P = 1138 MB / 1024 = 1.111 GB (s28146, the largest of the six records", round(rss["D10"]) == 1138 and max(R["D10"], key=lambda t: R["D10"][t]["peak_rss_mb"]) == "s28146", "D10 records")
    check("7.3", "D10's longest tour simulated 543.6 s (s28146, 16 handoffs judged)", round(R["D10"]["s28146"]["sim_time_s"], 1) == 543.6, "D10 records")
    G = load("experiments/D35_stand_gate/results/gate_cost.json")["six_move_533000"]["P184_minus_rank8"]
    check("0 item 3", "need 17.26 handoffs and 5.22 reorients per sequence on average (max 24 and 9", (round(G["handoffs_mean"], 2), round(G["reorients_mean"], 2), G["handoffs_max"], G["reorients_max"]) == (17.26, 5.22, 24, 9), "gate_cost.json")
    b = G["paired_vs_base"]
    check("3.1", "+2.69 handoffs, −0.66 reorients and +0.21 modelled h per draw, 732/1000 draws costlier", (b["handoffs_delta_mean"], b["draws_costlier"], round(b["hours_delta_mean"], 2)) == (2.69, 732, .21) and abs(b["reorients_delta_mean"] + .66) < .006, "gate_cost.json", b)
    cv = load("experiments/D28_g4_planner/results/coverage_x56_533000.json")
    check("3.1", "mean 14.57 handoffs and 5.87 reorients (max 18 and 10); with edges 5 and 6 kept the means are 13.39 and 5.19", [round(cv[x][y], 2) for x in ("allowed", "reference_no_exclusion") for y in ("handoffs_mean", "reorients_mean")]
          == [14.57, 5.87, 13.39, 5.19], "coverage_x56_533000.json")
    e5 = sorted(t["core_rot_deg"] for x in load("experiments/D28_g4_planner/results/c3/analyze_c3.json")["tours"] for t in x["turns"])[-2:]
    check("0 item 4", "edge 5's core rotation in arm A's grip was 1.973° and 1.975°", [round(x, 3) for x in e5] == [1.973, 1.975], "analyze_c3.json")
    # D45, D42, D43
    tr_ = {x["id"]: x for x in load("experiments/D45_drop_injection/results_stage0/score_options.json")["trials"]}
    A = {k: x for k, x in tr_.items() if k.startswith("A")}
    chk = {k: x["options"]["a"]["decision"] != "ok" for k, x in A.items()}
    late = {k: x["options"]["a"]["after_last_contact_s" if chk[k] else "watch_after_last_contact_s"] for k, x in A.items()}
    none_, c1d = [k for k, v in late.items() if v is None], [k for k in A if A[k]["hold"] == "c1"]
    check("0 item 17 (d)", "None of the six stops whose time could be worked out was too late; for four (one with the one-layer grip) there was no last contact", len(A) == 10 and len(tr_) == 20 and len(none_) == 4
          and sum(k in c1d for k in none_) == 1 and max(v for v in late.values() if v is not None) <= .2, "score_options.json", late)
    lat = {k: v for k, v in late.items() if v is not None and k in c1d}
    big = max(lat, key=lat.get)
    told = f"the latest stop of a one-layer drop in D45 came {lat[big]:.3f} s after the last contact ({big}), limit 0.2 s; the text says 'none too late' and gives no number"
    check("12 item 7", "TF5 +0.04 s against +0.2 s in 28143", lat[big] <= .045, "score_options.json", told)
    check("4", "Detection margins measured so far", lat[big] <= .045, "score_options.json", told)
    check("12 item 8", "without it one of five one-layer and three of five two-layer drops there would have failed", len(c1d) == 5 and len(none_) == 4, "score_options.json", none_)
    check("12 item 16", "the check passed 5 of 5 such drops, the watch stopped all five", not any(chk[k] for k in c1d) and all(A[k]["options"]["a"]["watch_t"] is not None for k in c1d), "score_options.json")
    p4 = load("experiments/D42_carry_fixes/p4_offline.json")["summary"]
    h = p4["held_margins"]
    check("12 item 7", "P4 0.588/0.618 mm on aperture, 0.554 N against 5 N, 3.255 mm against 10 mm on 100 held carries", (h["apA_margin_low_mm"], h["apA_margin_high_mm"], h["dF_max_N"], h["track_max_mm"], p4["n_held"]) == (.588, .618, .554, 3.255, 100), "p4_offline.json")
    c2 = next(v["summary"] for k, v in load("experiments/D43_a7d_options/results.json")["candidates"].items() if "C2c" in k)
    check("8", "0/193 clean false positives, 5/6 recorded drops detected with unchanged latency, clean decisions 0.15 s (max 0.30 s)", (c2["clean_fp"], c2["clean_n"], c2["drops_detected"], c2["drops_n"], round(c2["clean_dec_minus_sep_max"], 2))
          == (0, 193, 5, 6, .30), "D43 results.json")
    # D28, D31, D32, manifests
    c3 = {h: load(f"experiments/D28_g4_planner/seq_dev/c3/tour_{t}.json") for h, t in (("c1", "28128_c1"), ("straddle", "28129_straddle"))}
    check("5.1", "3c records 0 steps without force, tilt 2.39° and 1.76°", sorted(round(r["magnets"]["max_near_tilt_deg"], 2) for r in c3.values()) == [1.76, 2.39] and not any(r["magnets"]["steps_without_magnet_force"] for r in c3.values()), "records of 3c")
    check("5.4", "FACT: 3c 0.44° and 0.78°", sorted(round(r["residual_end_max_deg"], 2) for r in c3.values()) == [.44, .78], "records of 3c")
    d32 = load("experiments/D32_carry_slip/results/carry_slip_2026-12-10.json")
    check("5.4", "one development segment reached 2.71 mm (two consecutive carries, 28128)", round(d32["limit_inputs"]["rate_allowed_max_segment_mm"], 2) == 2.71, "carry_slip_2026-12-10.json")
    frozen = [len(load(f"{E9}{d}/run/results/MANIFEST.json")["frozen_paths"]) for d in ("pilot_r3", "pilot_r4")]
    check("9.1", "the frozen list from 82 to 87, and with the freeze to 97", frozen == [82, 87], "manifests of PR3 and PR4, run.py", frozen)
    arts = [x for x in load(E9 + "pilot_r4/run/results/MANIFEST.json")["artifacts"] if "results/compiled" not in x]
    tracked = set(subprocess.run(["git", "-c", "safe.directory=*", "-C", str(ROOT), "ls-files"], check=True, capture_output=True, text=True, encoding="utf-8").stdout.split("\n"))
    check("2", "the 41 shape, table and check files are those of PR4's manifest (35 of them are not in the repository;", (len(arts), sum(x not in tracked for x in arts)) == (41, 35), "manifest of PR4, git", (len(arts), sum(x not in tracked for x in arts)))
    L, bad = rep["PR4"]["f_d31_ledger"]["rows_with_source"], 0
    for x in L:
        bad += norm(f"{x['skill']}/{x['sub']} ({x['scope']}): {x['k']}/{x['n']}, Wilson 95 % [{x['wilson95'][0]:.3f}, {x['wilson95'][1]:.3f}]") not in REG
    check("12 item 11", "the pilot of record's rows: t0/all (all recorded edges): 0/10", not bad, "ledger rows in the D36 report", f"{len(L) - bad} of {len(L)} rows found word for word")
    # programs
    src = text(E9 + "run.py")
    i = src.index("FROZEN_PATHS = [")
    fp = re.findall(r'"([^"]+)"', re.sub(r"#.*", "", src[i:src.index("\n]", i)]))
    check("2", "run.py FROZEN_PATHS, 97 paths", len(fp) == 97, "run.py", len(fp))
    v1, v2 = text(E9 + "criteria.py"), text("tools/verify_g4.py")
    for name, a1, a2, val, w in (("turn error", "TURN_ERROR_MAX_DEG", "TURN_ERR_MAX_DEG", 2.0, "| Turn error | <= 2° |"), ("drift", "NONTARGET_DRIFT_MAX_DEG", "DRIFT_MAX_DEG", 1.0, "| Non-target drift | <= 1° |"),
                                 ("twist", "CORE_ROT_MOVE_MAX_DEG", "CORE_ROT_MAX_DEG", 2.0, "| Core rotation relative to arm A's gripper | <= 2.0°"), ("start place", "T0_OFFSET_MAX_MM", "T0_OFFSET_MAX_MM", 3.0, "t0 offset <= 3 mm")):
        x = [float(re.search(rf"^{k}\s*=\s*([\d.]+)", v, re.M)[1]) for k, v in ((a1, v1), (a2, v2))]
        check("5.1, 5.2", w, x == [val, val], "criteria.py, verify_g4.py", x)
    # what the user was told
    W = "WORDS, "
    check(W + "in short", "Thin margin, few tours. The largest twist in round 4 was 1.78 degrees.", dv < 0.888, P4s, f"the twist is right, but the thinnest margin was the drift: {dv:.3f} of 1.0 ({drift[0]} {drift[1]})", WORDS)
    check(W + "in short", "In new tours 1 of 54 aimed half turns was above the limit", len(Q) + len(am) == 54, "5d75ae6a, PR4", "", WORDS)
    check(W + "question 2", "In 2 of round 4's 10 tours arm A's second joint goes to 120 degrees", n["PR4", "flown", "tours"] == 2, "plans of PR4", "", WORDS)
    fits(W + "question 2", f"in {fast['PR4']} of 60 turns arm B's wrist turns back faster than his 180 degrees per second, up to 565", "plans of PR4", WORDS)
    check(W + "question 4", "Round 4 needed at most 0.7 GB", rss["PR4"] / 1024 < 0.75, P4s, f"{rss['PR4'] / 1024:.2f}", WORDS)
    check(W + "question 3", "round 4 needed two", len(st) == 2, "STARTS.txt", len(st), WORDS)
    check(W + "part 5", "It was needed for 4 of the 10 cubes dropped in D45, one of the 5 with the one-layer grip", len(none_) == 4, "score_options.json", none_, WORDS)
    c = Counter(x["result"] for x in OUT)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/numbers.json").write_text(json.dumps({"counts": dict(c), "checks": OUT}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(dict(c))
    for x in OUT:
        if x["result"] != "fits":
            print(f"- {x['result']} | {x['place']} | {x['sentence'][:160]} | {x['value'][:460]}")
    return 1 if c["SENTENCE NOT FOUND"] else 0


if __name__ == "__main__":
    sys.exit(main())
