"""Check the numbers of rows P-276 to P-312 in docs/G7_TECH_REPORT_DRAFT.md (sections 4.4.13 to 4.4.18 and the short statements elsewhere).

Plain Python, standard library only; no simulation; writes nothing but stdout. Each check works a value out from its source, or finds it in its
row of the decision log or in the frozen pre-registration, builds the exact words and looks for them in one section of the report. At the end every
number of 4.4.13 to 4.4.18 that no check covers is listed.

Usage: python3 -I verify_rows_p276_p312_2027-01-01.py REPORT.md REPO [README.md] > out.md
  REPO   a checkout of the project that holds the report's state of main; older commits named below are read with "git show"
Exit 0 = every check found its words and no number is left uncovered; 1 otherwise.
"""
import glob
import gzip
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from collections import Counter

REPORT, REPO = sys.argv[1], os.path.abspath(sys.argv[2])
used, rows, bad = {}, [], 0


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"\n> ?", "\n", s)).replace("**", "")


def f2(x):
    return f"{x:.2f}"


def git(*a):
    return subprocess.run(["git", "-c", "safe.directory=*", "-C", REPO, *a], check=True, capture_output=True).stdout


def show(commit, path):
    b = git("show", f"{commit}:{path}")
    used[f"{commit}:{path}"] = hashlib.sha256(b).hexdigest()
    return b.decode("utf-8")


def read(path):
    with open(os.path.join(REPO, path), "rb") as f:
        b = f.read()
    used[path] = hashlib.sha256(b).hexdigest()
    return (gzip.decompress(b) if path.endswith(".gz") else b).decode("utf-8")


def load(path):
    return json.loads(read(path))


with open(REPORT, encoding="utf-8") as f:
    text = f.read()


def part(a, b):
    i = text.index(a)
    return norm(text[i:text.index(b, i + len(a))])


SEC = {f"4.4.{n}": part(f"#### 4.4.{n} ", f"#### 4.4.{n + 1} " if n < 18 else "### 4.5 ") for n in range(13, 19)}
SEC |= {"1": part("## 1. Summary", "## 2. "), "2.3": part("### 2.3 ", "### 2.4 "), "4.5": part("### 4.5 ", "### 4.6 "), "4.6": part("### 4.6 ", "### 4.7 "),
        "6.4": part("### 6.4 ", "### 6.5 "), "7": part("## 7. ", "## 8. ")}
left = {k: v for k, v in SEC.items() if k.startswith("4.4.")}


def say(what, ok, where, source):
    global bad
    bad += not ok
    rows.append((what.replace("|", "/"), where, "OK" if ok else "MISMATCH", source))


def words(where, w, source):
    w = norm(w)
    say(w, w in SEC[where], where, source)
    if where in left:
        left[where] = left[where].replace(w, " ~ ")


def true(what, ok, source):
    say(what, bool(ok), "-", source)


LOG = {m[1]: norm(line) for line in read("docs/DECISION_LOG.md").splitlines() if (m := re.match(r"\| (P-\d+) \|", line))}
PRE = norm(read("experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md"))


def log(row, needle, where=None, *ws):
    """The needle stands in the row, and the words stand in the report."""
    true(f"{row} says: {needle}", norm(needle) in LOG[row], row)
    for w in ws:
        words(where, w, row)


def pre(needle, where, *ws):
    true(f"the pre-registration says: {needle}", norm(needle) in PRE, "pre-registration, revision 3")
    for w in ws:
        words(where, w, "pre-registration, revision 3")


fixed = ("Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), "
         "not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.")
log("P-287", fixed[:-1], "4.4.13", fixed)
# ---------------------------------------------------------------- 4.4.13: PR4
E9, D36 = "experiments/E9_scored_g4/", "experiments/D36_pilot_report/results/pr4_pilot_final"
rep, turns = load(D36 + ".json"), load(D36 + "_turns.json")["tours"]
trials = load(E9 + "pilot_r4/trials.json")["trials"]
s = "records of PR4, worked out again"
REC = {}
for d, lab in (("pilot_d10", "D10"), ("pilot_r2", "PR2"), ("pilot_r3", "PR3"), ("pilot_r4", "PR4")):
    REC[lab] = {os.path.basename(f)[:-5]: load(os.path.relpath(f, REPO).replace("\\", "/")) for f in sorted(glob.glob(f"{REPO}/{E9}{d}/run/results/{lab}/s*.json"))}
P4 = REC["PR4"]
M = [(t, k, v["face"], v["move"]) for t, r in P4.items() for k, v in r["turn_logs"].items()]
true("ten records, 28173 to 28182, one-layer grip, six moves each, no safe stop", [int(k[1:]) for k in P4] == list(range(28173, 28183))
     and all(r["hold"] == "c1" and len(r["moves"].split()) == 6 and not r["safe_stop"] for r in P4.values()), s)
v4, rd = rep["a_verdict_criteria"], load(D36 + "_reading.json")
true("criteria.py: 10 of 10 pass; the second judge agrees; reading PASS", len(v4["per_trial"]) == 10 and all(x["pass_"] for x in v4["per_trial"]) and rd["independent_rejudge"] == "AGREE"
     and rd["mechanical_outcome"] == "PASS", D36)
words("4.4.13", "Ten new tours, 28173 to 28182, six random moves each, one-layer grips only. All ten passed, without an exception. Both judges agree on every tour", s)
words("4.4.13", "(UNSCORED; 10 of 10 tours; no exception)", s)
cp = 100 * (1 - 0.025 ** 0.1)
words("4.4.13", f"ten of ten still fits a failure rate of up to {cp:.0f} % per tour", "exact limit for 0 of 10, two-sided 95 %")
words("1", f"still fits a failure rate of up to {cp:.0f} % per tour", "exact limit for 0 of 10, two-sided 95 %")
half = 0
for x in trials:
    k = f"s{x['seed']}"
    tl = P4[k]["turn_logs"]
    top = max(tl, key=lambda a: tl[a]["move"]["core_rot_deg"])
    n = sum(v["face"].endswith("2") for v in tl.values())
    half += n
    words("4.4.13", f"| {k} | {x['sequence']} | {n} | {f2(tl[top]['move']['core_rot_deg'])}° ({top}, {tl[top]['face']}) | passed |", s)
rot = max(M, key=lambda m: m[3]["core_rot_deg"])
dr = max(M, key=lambda m: m[3]["nontarget_drift_deg"])
crit = read(E9 + "criteria.py")
lim = {k: float(re.search(rf"^{k} = ([\d.]+)", crit, re.M)[1]) for k in ("TURN_ERROR_MAX_DEG", "NONTARGET_DRIFT_MAX_DEG", "CORE_ROT_MOVE_MAX_DEG")}
LR, LD, LT = lim["CORE_ROT_MOVE_MAX_DEG"], lim["NONTARGET_DRIFT_MAX_DEG"], lim["TURN_ERROR_MAX_DEG"]
words("4.4.13", f"| turns as asked | {sum(m[3]['observed_move'] == m[2] for m in M)} of {len(M)} | all |", s)
words("4.4.13", f"| largest twist of the cube in arm A's hand in a turn | {f2(rot[3]['core_rot_deg'])}° | {LR}° |", s)
words("4.4.13", f"| largest turn error | {f2(max(abs(m[3]['turn_error_deg']) for m in M))}° | {LT}° |", s)
words("4.4.13", f"| largest drift of the other layers | {dr[3]['nontarget_drift_deg']:.3f}° | {LD}° |", s)
words("4.4.13", f"The largest twist, {f2(rot[3]['core_rot_deg'])}°, came in tour {rot[0]}, turn {rot[1]}. Closer still to its limit came the drift of the layers that should stay still: "
      f"{dr[3]['nontarget_drift_deg']:.3f}° of {LD}°, in tour {dr[0]}, turn {dr[1]}, a half turn that also twisted the cube by {f2(dr[3]['core_rot_deg'])}°", s)
true("the drift is nearer to its limit than the twist, and that turn is a half turn", dr[3]["nontarget_drift_deg"] / LD > rot[3]["core_rot_deg"] / LR and dr[2].endswith("2"), s)
log("P-314", "0.974 of 1.0 degrees** (s28173, turn t14".replace("**", ""))
pre("The thinnest judged margin of all is the twist of the core in a turn: 1.776° of 2.0° in PR4", "4.4.13")
big = {lab: max(v["move"]["nontarget_drift_deg"] for r in REC[lab].values() for v in r["turn_logs"].values()) for lab in ("D10", "PR2", "PR3")}
words("4.4.13", f"the largest drifts were {f2(big['D10'])}° (D10), {f2(big['PR2'])}° (PR2, a failed tour) and {f2(big['PR3'])}° (PR3)", "records of D10, PR2, PR3")
words("4.4.17", f"in round 4 ({dr[3]['nontarget_drift_deg']:.3f}° of {LD}°, 4.4.13)", s)
words("1", f"Largest twist {f2(rot[3]['core_rot_deg'])}° of {LR}°, largest drift {dr[3]['nontarget_drift_deg']:.3f}° of {LD}°", s)
d8, d8r = v4["d8_judged_summary"], v4["d8_summary_reported_only"]
words("4.4.13", f"| handoffs judged | {d8r['statuses']['PASS']} of {d8['n_handoffs_judged']} pass | all |", D36)
words("4.4.13", f"| largest move of the cube in a handoff | {d8r['max_translation_mm']:.3f} mm and {d8r['max_rotation_deg']:.3f}° | {d8r['limits']['translation_mm']:.0f} mm and {d8r['limits']['rotation_deg']:.0f}° |", D36)
carry = rep["e_carry_slip"]["summary"]
words("4.4.13", f"| carries | {carry['n_carries']} of {sum(o == 'carry' for r in P4.values() for o in r['ops'])} | none lost |", D36 + ", records")
words("4.4.13", f"| largest slip in one carry | {f2(carry['d31_max_mm'])} mm | none (reported only) |", D36)
rel = [x for r in P4.values() for x in r["A7d_log"]]
words("4.4.13", f"| releases to arm B, looked at twice, false alarms | {len(rel)}, {sum(len(x['windows']) > 1 for x in rel)}, {sum(x['result'] != 'ok' for x in rel)} | no false alarm |", s)
words("4.4.13", f"| smallest load on arm B at a look that said \"ok\" | {min(x['mean_N'] for x in rel):.3f} N | 0.11 N |", s)
log("P-284", "(0.11 N, 2.5 N/s, 0.6 s)", "4.4.13")
true("the check before it (P-198) would have stopped none of them", all(x["present_rule"]["result"] == "ok" for x in rel), s)
log("P-287", "the new finger rule (way 4) acted in none, and the old check would have stopped none", "4.4.13", "its new part acted in no tour, and the check before it would have stopped none either")
wall = [r["wall_s"] for r in P4.values()]
words("4.4.13", f"| time | {sum(wall) / 3600:.1f} h for ten tours, {min(wall) / 60:.0f} to {max(wall) / 60:.0f} min each | – |", s)
words("7", f"| {sum(wall) / 3600:.1f} h; {min(wall) / 60:.0f} to {max(wall) / 60:.0f} min per tour; at most {max(r['peak_rss_mb'] for r in P4.values()):.0f} MB |", s)
aimed = [u for t in turns.values() for u in t["turns"] if "asked_deg" in u]
quarter = [u for t in turns.values() for u in t["turns"] if "asked_deg" not in u]
ms = sum(u["twist_deg"] ** 2 for u in aimed) / len(aimed)
miss = sum(u["miss_deg"] ** 2 for u in aimed) / len(aimed)
W = dict(enumerate("none one two three four five six seven eight nine ten".split()))
true("every half turn is aimed at, no quarter turn", all(u["face"].endswith("2") for u in aimed) and not any(u["face"].endswith("2") for u in quarter) and len(aimed) == half, D36 + "_turns")
words("4.4.13", f"Over the {len(aimed)} half turns, all aimed, the mean square of the twist is {f2(ms)} deg², the same as in the ten aiming tours (0.73), and "
      f"{W[sum(u['twist_deg'] > 1.5 for u in aimed)]} of them were above 1.5°", D36 + "_turns")
log("P-271", "Mean square of the twist 0.73 deg2 with the angle", "4.4.13")
words("4.4.13", f"missed by a mean square of {f2(miss)} deg² (0.31 in the aiming tours) and by {f2(max(u['miss_deg'] for u in aimed))}° at most", D36 + "_turns")
log("P-287", "(0.31 in step 3)", "4.4.13")
words("4.4.13", f"The {len(quarter)} quarter turns are not aimed; the largest twist among them was {f2(max(u['twist_deg'] for u in quarter))}°", D36 + "_turns")
known = json.loads(show("5d75ae6a", "experiments/D62_g4_repairs/results/REPORT_aim_step3_2026-12-27.json"))
Q = known["pairs_deg"]
ko, kw = (next(k for k in Q[0] if k.startswith(z)) for z in ("without", "with "))
bad_one = [x for x in Q if x[kw] > LR]
true("27 pairs; one half turn above 2.0 degrees with the angle, in 887114, the tour that failed", len(Q) == 27 and len(bad_one) == 1 and bad_one[0]["tour"] == 887114 and list(known["the others failed by"]) == ["887114"], "5d75ae6a")
K, K0 = f2(bad_one[0][kw]), f2(bad_one[0][ko])
proof = load(E9 + "pilot_r4/proof_a/RESULT.json")
true("proof run A: EQUAL, tour 887114, no difference", proof["word"] == "EQUAL" and not proof["differences"] and "887114" in proof["what"], "proof run A")
words("4.4.13", f"887114, by a twist of {K}° (limit {LR}°)", "5d75ae6a, proof run A")
words("4.4.13", "tour 887114 was flown again with the new program and came out equal to its record", "proof run A")
words("1", f"The same robot fails the known tour 887114 ({K}°)", "5d75ae6a, proof run A")
log("P-286", "smallest gap that counts 12.0 mm", "4.4.13", "Smallest gap that counts 12.0 mm; arm B's open fingertip passes the cube at 2.2 mm in every plan")
log("P-286", "arm B's open fingertip passes the cube at 2.2 mm in every plan", "4.4.13")
log("P-281", "passes in about 8 of 10 cases by the best estimate, 1 of 2 by count", "4.4.13", "about 8 in 10 by the best estimate and 1 in 2 by simple counting")
design = norm(read("experiments/D67_g4_round4/DESIGN_ROUND4.md"))
true("the design page: at most 1.0 degree, at most 0.6 s, 6 starts", all(x in design for x in ("by a fixed angle (at most 1.0 degree)", "at a cube's width, at most 0.6 s", "At most 6 starts in all")), "DESIGN_ROUND4.md")
words("4.4.13", "turned by a fixed angle, at most 1.0°, when it receives the cube before a half turn", "DESIGN_ROUND4.md")
words("4.4.13", "while arm B's fingers stand at a cube's width, at most 0.6 s", "DESIGN_ROUND4.md")
log("P-287", "The laptop slept at least twice on 2026-12-28 while a tour was flying (s28177 and s28178)", "4.4.13")
true("two starts, the second after the first record", rep["b_kill_resume"]["n_starts"] == 2 and rep["b_kill_resume"]["starts"][1]["n_present"] == 1, D36)
# ---------------------------------------------------------------- 4.4.14: D45
D45 = "experiments/D45_drop_injection/"
sc, page = load(D45 + "results_stage0/score_options.json"), norm(read(D45 + "RESULT_STAGE0_2026-12-30.md"))
s = "score_options.json of D45, counted again"
T = {x["id"]: x for x in sc["trials"]}
A = {k: x for k, x in T.items() if k.startswith("A")}
C = {k: x for k, x in T.items() if k.startswith("C0")}


def stop(x):
    a = x["options"]["a"]
    return "check" if a["decision"] != "ok" else "watch" if a.get("watch_t") is not None else None


def by(v):
    return Counter(stop(x) for x in v)


one, two = [x for x in A.values() if x["hold"] == "c1"], [x for x in A.values() if x["hold"] != "c1"]
true(f"20 trials, ten drops, ten stops; one layer {dict(by(one))}, two layers {dict(by(two))}", len(T) == 20 and len(A) == 10 and all(x["loss"] and stop(x) for x in A.values()) and sc["first_run_identical"], s)
words("4.4.14", "In 20 trials we made the robot lose the cube, or tried to. Ten cubes were dropped, and the robot stopped ten times", s)
words("4.4.14", f"| arm A lets go too early, one-layer grip | {len(one)} | {len(one)} dropped; stopped {by(one)['watch']} times by the watch, never by the check |", s)
true("the check never stopped a one-layer drop", by(one)["check"] == 0, s)
words("4.4.14", f"| arm A lets go too early, two-layer grip | {len(two)} | {len(two)} dropped; stopped {by(two)['check']} times by the check, {by(two)['watch']} times by the watch |", s)
held = [k for k, x in C.items() if x["label"] == "held"]
none_ = [k for k, x in C.items() if x["label"] == "no_release"]
short = sorted({int(k.split("-")[1]) for k in held})
words("4.4.14", f"| arm B grips too short by {short[0]} to {short[-1]} mm | {len(held)} | the cube was held |", s)
words("4.4.14", f"| arm B grips too short by {none_[0].split('-')[1]} mm | {len(none_)} | the grasp check refused, arm A never opened |", s)
lab = sc["reading"]["with_height_rule"]
seen = lab["needs_the_watch"]
true("readings: check SAYS NOTHING (time unknown), with the watch NEEDS THE WATCH, B too short SAYS NOTHING; no late stop", lab["present_rule_AD"]["reading"] == "SAYS NOTHING (time unknown)" and seen["reading"] == "NEEDS THE WATCH"
     and lab["present_rule_C0"]["reading"].startswith("SAYS NOTHING") and not sc["reading"]["missed_or_late_drops"], s)
p5 = f"{len(seen['passed_by_the_check'])} of {seen['drops']}"
words("4.4.14", f"The check passed {p5} such drops", s)
words("4.4.17", f"It passed {p5} one-layer drops of this kind; the watch after it stopped all five", s)
words("1", f"The drop check alone missed {p5} early releases of a one-layer cube; the watch after it stopped all five", s)
words("6.4", f"the drop check alone missed {p5} early releases of a one-layer cube", s)
late = {k: x["options"]["a"]["after_last_contact_s" if stop(x) == "check" else "watch_after_last_contact_s"] for k, x in A.items()}
timed = {k: v for k, v in late.items() if v is not None}
words("4.4.14", f"The limit is 0.2 s after the last touch of a fingertip. For {W[len(timed)]} of the {W[len(A)]} drops the time is known: none was too late, the latest stop came {max(timed.values()):.3f} s after the last touch. "
      f"For the other {W[len(A) - len(timed)]} there is no time", s)
unknown = sorted(set(A) - set(timed))
true(f"without a time: {', '.join(unknown)}; only A11 of them with one layer", [k for k in unknown if A[k]["hold"] == "c1"] == ["A11"] and max(timed.values()) <= 0.2, s)
words("4.4.14", "One of the four was a one-layer trial (A11)", s)
words("4.4.14", f"(5 of 5 still fits a miss rate of up to {100 * (1 - 0.05 ** 0.2):.0f} %)", "exact limit for 5 of 5, one-sided 95 %")
post = (5 / 7) * (6 / 8)                                              # uniform prior, 1 of 5 seen: Beta(5, 2), mean of q squared
log("P-294", "both scored TF5 tours would then escape this with 54 to 64 %", "4.4.14",
    f"With one of five trials ending like this, both scored tours of this kind would have escaped it with a chance of {100 * post:.0f} to {100 * 0.8 ** 2:.0f} %")
log("P-296", "of 17 recorded TF5 tours only D45 A04, A05, A10 and A11 change", "4.4.14", "It changes the reading of 4 of the 17 recorded tours of this kind, all four from D45")
true("these are the four without a time", unknown == ["A04", "A05", "A10", "A11"], s)
log("P-296", "(D45: up to 2.9 s)", "4.4.14", "the longest in D45 was 2.9 s")
log("P-295", "a stop counts as in time when the cube is still touching a finger at the end of the recording", "4.4.14")
true("the result page says that both new switches were off", "both new switches were off" in page, D45 + "RESULT_STAGE0_2026-12-30.md")
# ---------------------------------------------------------------- 4.4.15: the 30 plans
L = load(E9 + "scored_trials.json")
D64 = "experiments/D64_scored_plan_checks/results/"
G, G4 = load(D64 + "scored_g4_gaps.json")["body"], load(D64 + "round4_gaps_2026-12-30.json.gz")["body"]
s = "scored list, 30 plans and their gaps, counted again"
plans = {t["tid"]: (t, load(t["plan"])) for t in L["trials"]}
clean, faults = ([t["seed"] for t in L["trials"] if bool(t["fault"]) is z] for z in (False, True))
true("30 first draws, none replaced, five kinds of fault, two of each, all c1", len(plans) == 30 and not L["skipped_draws"] and all(t["r"] == 0 and t["hold"] == "c1" for t in L["trials"])
     and sorted(Counter(t["fault"] for t in L["trials"] if t["fault"]).values()) == [2] * 5, s)
words("4.4.15", f"{len(clean)} clean tours ({min(clean)} to {max(clean)}) and {len(faults)} with a planned fault ({min(faults)} to {max(faults)}), two of each of five kinds. All 30 plans are the first draws; none was replaced", s)
words("4.4.15", "The 30 scored tours: plans and distances", s)
words("4.4.15", "The 30 tours were drawn by the registered seeds", s)
words("4.4.16", "both judges, the 30 plans and their list", s)
S_, S4 = G["summary"]["as in the trial"], G4["summary"]["as in the trial"]
B = "below the planner's limit"


def su(q, k):
    return sum(v[k] for v in q.values())


def zero(q):
    return su(q, "touches") + su(q, "not measured") + su(q, "out of reach")


words("4.4.15", "| | 30 scored plans | Round 4 |", s)
words("4.4.15", f"| paths measured, at the grip depth flown | {su(S_, 'paths'):,} | {su(S4, 'paths'):,} |", s)
words("4.4.15", f"| paths that touch, were not measured or are out of reach | {zero(S_)} | {zero(S4)} |", s)
way = "B's way to the turn"
words("4.4.15", f"| paths below the planner's own limit, without touching | {su(S_, B)} ({S_[way][B]} of arm B's ways to the turn, {S_['transit'][B]} transits) | {su(S4, B)} |", s)
for line, k, g in (("smallest distance in a carry (cube to stand)", "carry", "cube_stand"), ("smallest distance in a transit (arm A's finger to the table)", "transit", "robot_table"),
                   ("arm B's open fingertip to the cube when the hand rolls back", "B's open hand rolls back after the turn", "robot_cube")):
    words("4.4.15", f"| {line} | {S_[k]['smallest_mm']:.1f} mm | {S4[k]['smallest_mm']:.1f} mm |", s)
    true(f"{k}: the smallest is {g}", S_[k]["smallest"]["gap"] == g, s)


def second_joint(o):
    """Arm A's joint 2 in degrees in every posture stored in a carry (a list of seven numbers)."""
    if isinstance(o, dict):
        for v in o.values():
            yield from second_joint(v)
    elif isinstance(o, list):
        if len(o) == 7 and all(isinstance(x, (int, float)) for x in o):
            yield math.degrees(o[1])
        else:
            for x in o:
                yield from second_joint(x)


def joint2(pl):
    tops = [(name, max(second_joint(o))) for name, p in pl for o in p["ops"] if o["op"] == "carry"]
    over = [(n, t) for n, t in tops if t > 116]
    return len(tops), len(over), len({n for n, _ in over}), {f"{t:.1f}" for _, t in over}


plan4 = {f"s{t['seed']}": load(t["plan"]) for t in trials}
a, b = joint2([(k, p) for k, (_, p) in plans.items()]), joint2(plan4.items())
true("each of them goes to 120.0", a[3] == b[3] == {"120.0"}, s)
words("4.4.15", f"| carries with arm A's joint 2 beyond the maker's 116° | {a[1]} of {a[0]}, in {a[2]} of 30 tours, each to 120.0° | {b[1]} of {b[0]}, in {b[2]} of 10 tours |", s)
halves = flown = bare = 0
for t, p in plans.values():
    ends = t["fault_op"] if t["fault"] not in (None, "TF1") else len(p["ops"])
    for i, o in enumerate(p["ops"]):
        if o["op"] == "turn" and o["move"].endswith("2"):
            halves += 1
            flown += i < ends
            bare += i < ends and not any(q["op"] == "a_receive" for q in p["ops"][:i])
words("4.4.15", f"| half turns | {halves}, of which {flown} are flown without a fault of their own if each planned fault stops its tour as planned: {flown - bare} aimed, {bare} not | {len(aimed)}, all aimed |", s)
hand = [sum(o["op"] in ("a_receive", "b_receive") for o in p["ops"]) for _, p in plans.values()]
far = {k: (max(r["ops_completed"] for r in v.values()), max(r["handoffs_completed"] for r in v.values())) for k, v in REC.items()}
words("4.4.15", f"| longest tour | {max(len(p['ops']) for _, p in plans.values())} operations, {max(hand)} handoffs | {far['PR4'][0]} operations, {far['PR4'][1]} handoffs |", s)
words("4.4.15", f"{W[sum(h == max(hand) for h in hand)]} scored tours have {max(hand)} handoffs; no tour so far had more than {max(v[1] for v in far.values())}", s + "; records of four rounds")
first = [str(t["draw_seed"]) for t, p in plans.values() if p["ops"][0]["op"] == "turn" and p["ops"][0]["move"].endswith("2")]
words("4.4.15", f"{W[len(first)].capitalize()} half turns are not aimed at, because the tour begins with them (draws {', '.join(first[:-1])} and {first[-1]})", s)
pre("In the 30 scored plans 41 of 153 carries, in 27 tours, are of these three kinds", "4.4.15",
    "41 of the 153 carries, in 27 tours, are of these kinds; by the table's own slope that adds at most about 0.2° to the twist of a half turn. The table was not changed (pre-registration §12 item 33)")
pre("at most 0.16 degrees of twist to a half turn (0.21 at the edge of the means' error; limit 2.0)", "4.4.15")
log("P-310", "the verdict there would have read INVALID", "4.4.15")
log("P-312", "all 30 scored plans compiled again byte for byte the same and all gaps measured again the same", "4.4.15", "all 30 were compiled again byte for byte the same")
# ---------------------------------------------------------------- 4.4.16: the freeze


def quoted(src, head, end):
    i = src.index(head)
    return re.findall(r'"([^"]+)"', re.sub(r"#.*", "", src[i:src.index(end, i)]))


runpy = read(E9 + "run.py")
words("4.4.16", f"can no longer be changed for this run: {len(quoted(runpy, 'FROZEN_PATHS = [', chr(10) + ']'))} paths", "run.py, FROZEN_PATHS counted")
CP = quoted(read("tools/post_pilot_check.py"), "CONTROLLER_PATHS = (", "\n)")
diff = git("diff", "--name-only", "15f7ade0", "HEAD", "--", *CP).decode().split()
true(f"none of the {len(CP)} controller paths differs from round 4's launch commit 15f7ade0", not diff, "git diff")
words("4.4.16", f"None of the {len(CP)} files that move the robot differs from round 4", "post_pilot_check.py, git diff")
log("P-312", "none of the 45 controller paths differs from `15f7ade0`", "4.4.16")
true("FROZEN = True, six starts, 120 hours", re.search(r"^FROZEN = True", runpy, re.M) and re.search(r"^MAX_STARTS = 6\b", runpy, re.M) and re.search(r"^COMPUTE_CAP_H = 120\.0", runpy, re.M), "run.py")
words("4.4.16", f"all 30 tours pass: {len(clean)} clean ones and {len(faults)} with a planned fault", s)
words("4.4.16", "after 120 hours of computing the run goes on", "run.py")
table = text[text.index("#### 4.4.16 "):text.index("#### 4.4.17 ")]
true("eleven changes in the table, numbered 1 to 11", [int(x) for x in re.findall(r"(?m)^\| (\d+) \| ", table)] == list(range(1, 12)), "the report")
for n in range(1, 12):
    left["4.4.16"] = left["4.4.16"].replace(f"| {n} | ", "| ~ | ", 1)
i = PRE.index("What makes a pass more likely")
j = PRE.index("What makes a pass harder:", i)
k = PRE.index("Two more changes do not make this run harder", j)
true("the pre-registration lists eleven and seven", " 11. in a planned-fault tour" in PRE[i:j] and " 12. " not in PRE[i:j] and " 7. the first scored start" in PRE[j:k] and " 8. " not in PRE[j:k], "pre-registration §0 item 12")
words("4.4.16", "The pre-registration lists eleven (§0 item 12)", "pre-registration §0 item 12")
log("P-313", "STEP 13: PASS, all three, at the freeze commit")
log("P-313", "Both runs are the same in all 193,262 steps and all 7 decisions", "4.4.16", "the same in all 193,262 steps and all 7 decisions")
n13 = [int(x.replace(",", "")) for x in re.search(r"G1 (\d+), G2 (\d+), G3 (\d+), REST ([\d,]+), PLANS (\d+), OFFLINE (\d+) passed", LOG["P-313"]).groups()]
log("P-313", "0 failed, 0 errors, 0 skipped", "4.4.16", f"the tests: none failed, {sum(n13):,} passed")
log("P-313", "has quarter turns only, so arm A never aims in it", "4.4.16", "this tour has quarter turns only, so arm A never aims in it")
pre("(0.68; 10 to 90 % range 0.34 to 0.97;", "4.4.16", "about 2 in 3 that there is none (10 to 90 % range 0.34 to 0.97)")
n54 = len(Q) + len(aimed)
true(f"by counting: (53/54) to the power of 34 is {(53 / 54) ** 34:.2f}, to the power of 38.4 {(53 / 54) ** 38.4:.2f}", n54 == 54 and max(u["twist_deg"] for u in aimed) < LR, "reckoned")
words("4.4.16", f"about 1 in 2 by counting, from 1 such turn in {n54} aimed half turns", "reckoned")
pre("So far 1 of 54 aimed half turns in new tours was above the limit", "4.4.16")
log("P-311", "the chance is about even at best", "4.4.16")
words("4.4.16", f"a turn above {LR}° in the scored run", "criteria.py")
# ---------------------------------------------------------------- 4.4.17: what speaks against us
words("4.4.17", f"Tour 887114 ends with a twist of {K}° (limit {LR}°), with aiming, by the very quantity that aiming is for; without it {K0}°", "5d75ae6a")
log("P-303", "arm A's joint 2 goes to 120 degrees instead of the 116 of the data sheet, arm B's wrist turns at up to 565 degrees per second instead of 180", "4.4.17",
    "Arm A's joint 2 goes to 120° instead of the 116° of the data sheet. Arm B's wrist is commanded to turn back at up to 565 degrees per second instead of 180")
TURN = {1: 90, 2: 180, 3: -90}


def back(steps):
    """Degrees of arm B's way back after each turn; written again from arm_moves.py (rolls_of_b) and joint_speed_study.py, 515c8236."""
    pads, rolled, out = "y", 0, []
    for st in steps:
        if st["kind"] == "reorient" or (st["kind"] == "handoff" and st["edge"][1] != "A"):
            continue
        axis = "y" if st["kind"] == "turn" else st["edge"][4][-1]
        total = rolled + 90 * (axis != pads)
        if st["kind"] == "turn":
            out.append(abs((total if st["face_dir"] == "+x" else 0) + TURN[st["edge"][3]]))
        pads, rolled = axis, 0 if st["kind"] == "turn" else total
    return out


def peak(w):
    return w * math.pi / 2


def fast(v):
    return sum(peak(w) > 180 for w in v)


true("peak of the way back (half a cosine over one second): " + ", ".join(f"{w} degrees {peak(w):.0f}/s" for w in (90, 180, 270, 360)), int(peak(360)) == 565 and peak(90) < 180 < peak(180), "reckoned")
b4 = [w for p in plan4.values() for w in back(p["steps"])]
bc = [back(p["steps"]) for t, p in plans.values() if not t["fault"]]
many = (sum(map(fast, bc)), sum(fast(v) > 0 for v in bc))
pre("In PR4 this concerns 34 of 60 turns (22, 7 and 5)", "4.4.17",
    f"In round 4 the fast way back concerns {fast(b4)} of {len(b4)} turns; in the plans of the 20 clean scored tours {many[0]} of {sum(map(len, bc))}, in {many[1]} tours")
true(f"PR4 by angle: {dict(sorted(Counter(b4).items()))}", Counter(b4) == {180: 22, 270: 7, 360: 5, 90: 26}, "plans of PR4")
sp = json.loads(show("515c8236", "experiments/D61_g6_long_plans/results/joint_speed_study_2026-12-24.json"))["commands"]["g4_scored_first_draws"]
true(f"the study of 2026-12-24 had the same for the 20 clean tours: {sp['too_fast_ways_back']} ways, {sp['tours_with_one']} tours", (sp["too_fast_ways_back"], sp["tours_with_one"]) == many, "515c8236")
ch = Counter(o["move"].endswith("2") for t, p in plans.values() if not t["fault"] for o in p["ops"] if o["op"] == "turn")
true("the risk page of 2026-12-24 says it of the 20 clean seeds", f"hold {ch[True]} half and {ch[False]} quarter turns" in show("7af21f45", "experiments/D61_g6_long_plans/CORE_ROTATION_RISK_2026-12-24.md"), "7af21f45")
words("4.4.17", f"counted the turns of the 20 clean ones: {ch[True]} half turns and {ch[False]} quarter turns", "the 20 plans, counted again")
words("4.4.17", "planned the first draws of all 30 scored tours", "P-312")
log("P-312", "the count was used in the chances reckoned for the repair and for aiming", "4.4.17")
log("P-312", "three offline studies of 2026-12-24", "4.4.17", "On 2026-12-24 three offline studies")
sq = {z: sum(x[z] ** 2 for x in Q) / len(Q) for z in (ko, kw)}
gain, now = 1 - sq[kw] / sq[ko], known["first line"]["today's robot so far (37 half turns)"]
words("4.4.17", f"\"{100 * gain:.0f} % less\" is the mean square of the twist. The twist itself was about {100 * (1 - math.sqrt(1 - gain)):.0f} % smaller", "5d75ae6a, worked out again")
words("4.4.17", f"Against the robot of rounds 2 and 3 it is about {100 * (1 - sq[kw] / now):.0f} % of the mean square, a twist about {100 * (1 - math.sqrt(sq[kw] / now)):.0f} % smaller", "5d75ae6a, worked out again")
log("P-281", "(38 % less twist, 3 to 64 %)", "4.4.17", "Anything from 3 to 64 % of the mean square fits, the chance test was passed only just (0.043, limit 0.05)")
log("P-271", "chance test 0.043 (rule: at most 0.05)", "4.4.17")
log("P-286", "\"38 % less twist\" is the mean square, the twist itself was about 21 % smaller", "4.4.17")
log("P-275", "neither number is the true gain", "4.4.17")
log("P-272", "brought no counted half turn from above the limit to below it", "4.4.17")
log("P-283", "nearly all its gain comes from one single turn", "4.4.17")
words("4.4.17", f"Passing 20 of 20 would not show high reliability: it still fits a failure rate of up to {100 * (1 - 0.05 ** 0.05):.1f} % per clean tour (one-sided 95 %)", "exact limit for 0 of 20")
pre("the chance of at least one false stop in 20 clean tours was reckoned at about 23 % (0 to 53 %;", "4.4.17", "the chance of at least one in 20 clean tours was reckoned at about 23 % (0 to 53 %)")
pre("The real xArm accepts only positions or speeds (P-134)", "4.4.17")
items = PRE[PRE.index("## 12. Limitations"):PRE.index("## Appendix A. Failure-reason")]
true("the pre-registration's list of limits ends with 34", " 34. " in items and " 35. " not in items, "pre-registration §12")
words("4.4.17", "The full list has 34 items", "pre-registration §12")
# ---------------------------------------------------------------- 4.4.18: places left open
i = LOG["P-282"].index("G4 passed in simulation: 20 of 20 clean tours")
end = "that has not been shown."
approved = LOG["P-282"][i:LOG["P-282"].index(end, i) + len(end)]
words("4.4.18", approved, "P-282, word for word")
true("the pre-registration has the same words", approved in PRE, "pre-registration §5.7")
open_part = text[text.index("#### 4.4.18 "):text.index("### 4.5 ")]
true("nine open places, numbered 2 to 10; place 1 is filled from P-313", [int(x) for x in re.findall(r"⟦G4 SCORED (\d+):", open_part)] == list(range(2, 11)), "the report")
words("4.4.18", "| 1, filled: checks at the freeze commit | passed, all three (4.4.16) | P-313 |", "P-313")
left["4.4.18"] = re.sub(r"⟦G4 SCORED \d+:", "~", left["4.4.18"])
pre("The five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; all c1)", "4.4.18", "five tours, 28135, 28137, 28139, 28141 and 28143")
words("4.4.18", f"clean: … of {len(clean)}; planned faults: … of {len(faults)}", "scored list")
words("4.4.18", f"… of {len(clean)} clean tours and … of {len(faults)} fault tours passed.", "scored list")
words("4.4.18", "120 instead of 116 degrees and up to 565 instead of 180 degrees per second", "P-303")
words("4.4.18", "how many turns above 1.5°", "a border for the report, no limit")
words("4.4.18", "the two numbers of place 8", "the table of open places")
words("4.4.18", "only if place 3 says PASS", "the table of open places")
scope = ("(c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check "
         "were added after PR3)")
pre(scope, "2.3", scope)
# ---------------------------------------------------------------- D73: drift and start
D73 = "experiments/D73_drift_margin/results/"
d73, m73 = json.loads(show("c5a6530c", D73 + "drift.json")), json.loads(show("c5a6530c", D73 + "margins.json"))["numbers"]
s = "D73 (c5a6530c)"
dv, an, st = d73["drivers, one layer"], d73["angle"]["both"], d73["place of the cube at the start"]
words("4.4.13", f"Over the {dv['turns']} one-layer turns of the four rounds and the ten aiming tours it goes only loosely with the twist (correlation {f2(dv['twist']['correlation'])})", s)
true("two turns rolled more than 1 degree, and they have the two largest drifts", [x["tour"] for x in dv["turns that rolled more than 1 degree"] + d73["drivers, two layers"]["turns that rolled more than 1 degree"]] == ["s28173", "s28151"]
     and max(big["D10"], big["PR3"], sorted(m[3]["nontarget_drift_deg"] for m in M)[-2]) < dr[3]["nontarget_drift_deg"] < big["PR2"], s)
words("4.4.13", "the cube rolled by more than 1° about the turn's own axis", s)
t2 = an["mean square of the twist without, with"]
words("4.4.13", f"in {an['pairs']} half turns flown with and without the angle the mean square of the drift is {f2(an['ratio with/without'])} times as large with it (95 %: {f2(an['ratio, range 95'][0])} to {f2(an['ratio, range 95'][1])}), while that of the twist fell by {100 * (1 - t2[1] / t2[0]):.0f} %", s)
true("failed by drift: one tour, s28151, together with the twist", [x["tour"] for x in d73["failures"]["turns"] if "drift" in x["by"]] == ["s28151"] and all(x["by"] != "drift" for x in d73["failures"]["turns"]), s)
SC = load("experiments/D73_drift_margin/results/start_correction.json")["registered range (up to 1 mm per axis)"]
off = max(r["t0"]["start"]["core_offset_from_nominal_mm"] for r in P4.values())
SL = float(re.search(r"^T0_OFFSET_MAX_MM = ([\d.]+)", crit, re.M)[1])
words("4.4.13", f"In round 4 it was up to {f2(off)} mm off, {100 * off / SL:.0f} % of the limit of {SL} mm; the worst of {SC['starts']} recorded starts with the range of the scored run had {f2(SC['largest, mm'])} mm", "records of PR4, D73 start_correction.json")
words("4.4.13", f"An earlier version of this page named {f2(st['largest, mm'][0])} mm; that start, and the next largest, had been set up to 2 mm off on purpose, while the scored run draws up to 1 mm", "D73 start_correction.json")
words("4.4.13", f"the worst corner of the draw with the largest scatter seen gives {f2(SC['worst corner of the draw with the worst scatter of every axis, mm'])} mm", "D73 start_correction.json")
true("none of the made-up draws is above the limit", SC["of them above 3.0 mm"] == 0, "D73 start_correction.json")
true("no recorded start was void; D73 has the same value for round 4", st["void"] == 0 and abs(m73["place of the cube at the start"]["rounds"]["PR4"]["value"] - off) < 0.001, s)
words("4.4.17", f"in round 4 the cube lay up to {f2(off)} mm off its place, and the limit is {SL} mm", s)
CH = d73["chance, today's robot (aimed half turns; all quarter turns with one layer)"]


def both(w):
    q = CH[w]["best curve chosen anew in every draw"]
    return 100 * q["middle"], 100 * q["2.5 %"], 100 * q["97.5 %"]


def spread(w, without=()):
    v = [100 * c["at least one"] for n, c in CH[w]["curves"].items() if n not in without]
    return (f"{min(v):.1f}" if min(v) < 1 else f"{min(v):.0f}") + f" to {max(v):.0f} %"


cnt = f"1 seen: {100 * CH['either']['counting']['at least one']:.0f} %"
true("counting: none above the drift's limit, one above the twist's", [CH[w]["counting"]["above the limit"]["half"] for w in ("drift", "twist", "either")] == [0, 1, 1] and CH["drift"]["counting"]["turns"]["half"] == 54, s)
words("4.4.16", "with the 32 half and 88 quarter turns of the 20 clean tours", s)
words("4.4.16", "| Limit | Best-fitting curve (95 % range) | Different curves | Counting, 54 aimed half turns |", s)
for w, name, out_, c in (("drift", f"drift above {LD}°", (), "none seen"), ("twist", f"twist above {LR}°", ("lognormal",), cnt), ("either", "either of the two", ("lognormal",), cnt)):
    z = both(w)
    words("4.4.16", f"| {name} | {z[0]:.0f} % ({z[1]:.0f} to {z[2]:.0f}) | {spread(w, out_)} | {c} |", s)
ln = [100 * CH[w]["curves"]["lognormal"]["at least one"] for w in ("twist", "either")]
words("4.4.16", f"(lognormal; {ln[0]:.0f} % for the twist, {ln[1]:.0f} % for either)", s)
words("4.4.16", 'So "about 1 in 3" stays', s)
w5 = [100 * st["at least one in 20 tours"][n] for n in ("Weibull", "Rayleigh")]
true(f"start: {w5[0]:.1f} and {w5[1]:.1f} % by the two curves that fit best", all(5 <= x < 6 for x in w5) and set(sorted((n for n in st["aic"] if st["aic"][n] is not None), key=lambda n: st["aic"][n])[:2]) == {"Weibull", "Rayleigh"}, s)
words("4.4.16", 'adds next to nothing (an earlier "about 5 %" was wrong; 4.4.13)', "D73 start_correction.json")
z = both("either")
words("4.4.17", f"the chance of at least one bad turn in the {len(clean)} clean tours is about 1 in 3; {z[1]:.0f} to {z[2]:.0f} % fits the records", s)
# ---------------------------------------------------------------- D75, D76: the early release, the second reading, the chance to pass
L6 = load("experiments/D75_early_release_margin/results/late_stop.json")
a06, R2 = next(r for r in L6["rows"] if r["trial"] == "A06"), load("experiments/D76_before_the_scored_choice/results/second_reading.json")
seen, tn = next(v for k, v in R2.items() if k.startswith("D45 trial A06")), R2["turns"]
words("4.4.14", f"In the trial with {a06['after_s']} s (A06) the program decided {seen['the program decides to stop']:.2f} s after arm A's fingers had parted, and the arms acted on it only {seen['the release ends and the next movement begins']} s after the parting", "D75 late_stop.json, D76 second_reading.json")
true("D75 and the second reading have the same moment of the decision", a06["stop_s"] == seen["the program decides to stop"], "D75, D76")
words("4.4.14", f"without a last brush against a finger it would have been {a06['without the final touch']['after_s']} s, too late", "D75 late_stop.json")
words("4.4.14", "Two of the 30 scored tours let go too early on purpose", "trial list: two TF5")
true("two tours of the list are of this kind", sum(t.get("fault") == "TF5" for t in L["trials"]) == 2, "scored_trials.json")
n6 = L6["chance"]["one-layer early releases, held from above"]
words("4.4.17", f"{a06['after_s']} s of 0.2 s in one of {W[n6]} comparable drops (4.4.14)", "D75 late_stop.json")
t20, t30, tr = 100 * tn["at least one, 20 clean tours"], 100 * tn["at least one, with the turns of the planned-fault tours"], [100 * x for x in tn["range 95 %"]]
words("4.4.16", f"at least one turn beyond a limit {t20:.0f} % in the 20 clean tours and {t30:.0f} % with the turns of the fault tours ({tr[0]:.0f} to {tr[1]:.0f} % fits)", "D76 second_reading.json")
words("4.4.16", "About 4 in 10 is what is said now", "D76 second_reading.json")
true("38 and 43 % are about 4 in 10", 35 <= t20 <= t30 <= 45, "D76 second_reading.json")
words("4.4.17", f"A second reading has {t20:.0f} %, and {t30:.0f} % with the fault tours (4.4.16)", "D76 second_reading.json")
ps = [v["as it is"] for k, q in R2.items() if "planned-fault tours" in k and isinstance(q, dict) for v in q.values()]
words("4.4.16", "the best guess for a pass is a little above 1 in 3; fair ways to reckon give 1 in 4 to 1 in 2", "D76 second_reading.json")
true(f"the rows behind it lie between 1 in 4 and 1 in 2: {min(ps)} to {max(ps)}, middle {(min(ps) + max(ps)) / 2:.2f}", 0.25 <= min(ps) and max(ps) <= 0.5 and 1 / 3 < (min(ps) + max(ps)) / 2 < 0.4, "D76 second_reading.json")
if len(sys.argv) > 3:
    with open(sys.argv[3], encoding="utf-8") as f:
        SEC["README"] = norm(f.read())
    words("README", f"Largest twist in a turn {f2(rot[3]['core_rot_deg'])}° (limit 2°); the drift of the other layers came closer still, {dr[3]['nontarget_drift_deg']:.3f}° (limit 1°), and the angle does not make it smaller (D73)", s)
    words("README", f"the chance of at least one bad turn in the 20 tours is about 1 in 3 ({z[1]:.0f} to {z[2]:.0f} % fits the records; D73)", s)
    words("README", f"up to {f2(off)} mm off in round 4 (limit {SL} mm). An earlier line here gave {f2(st['largest, mm'][0])} mm and about 5 % in 20 tours", s)
if len(sys.argv) > 3:
    words("README", f"a second reading has {t20:.0f} %, and {t30:.0f} % with the turns of the other ten tours", "D76 second_reading.json")
    words("README", "the best guess for a pass, all dangers together: a little above 1 in 3; fair ways to reckon give 1 in 4 to 1 in 2 (D76)", "D76 second_reading.json")
# ---------------------------------------------------------------- G5, G6
log("P-309", "old table, 47 of 47 carries, at most 0.235 mm and 0.178 degrees beside it", "4.5", "all 47 carries lay at most 0.235 mm and 0.178° beside the older table")
log("P-301", "nobody has flown more than 11 pairs (a solve of 20 turns has about 30)", "4.6", "nobody has flown more than 11 pairs, while a solve of 20 turns has about 30")
log("P-301", "best guess 1 in 3 to 3 in 4, but anything from about 1 in 10 to 19 in 20 still fits", "4.6", "between 1 in 3 and 3 in 4 by the best guess, but anything from about 1 in 10 to 19 in 20 still fits")

# ---------------------------------------------------------------- what is left
NAMES = (r"\bP-\d+|`[^`]*`|\bs28\d+|202\d-\d\d-\d\d|\bPR[234]\b|\b[DGA]\d+\b|D-\d\b|\bt\d+\b|\b4\.4\.\d+|§[\d.]+( item \d+)?|\b887114\b|revision \d|[Rr]ounds? \d( and \d)?|way \d|stage \d"
         r"|rule \d|(?<=[.)~] )\d+\. (?=[A-Z\"~])|(?<= )8\. (?= ~)")
lost = []
for name, v in left.items():
    v = re.sub(NAMES, " ", v)
    lost += [(name, m.group(0), v[max(0, m.start() - 45):m.end() + 30]) for m in re.finditer(r"(?<![\w.])-?\d[\d,.]*\d|(?<![\w.])\d\b", v)]
print("# Numbers of rows P-276 to P-312 in the technical report\n")
print(f"**{len(rows)} checks, {bad} mismatches; {len(lost)} numbers of 4.4.13 to 4.4.18 not covered.**\n")
print("| What | Section | Result | Source |\n|---|---|---|---|")
for x in rows:
    print("| " + " | ".join(x) + " |")
print("\n## Numbers not covered\n")
print("\n".join(f"- {x}: `{y}` in: …{z}…" for x, y, z in lost) or "none")
print("\n## Files read (SHA-256)\n")
for x, y in used.items():
    print(f"- `{x}` {y}")
print(f"- the report itself: {hashlib.sha256(text.encode()).hexdigest()}")
sys.exit(1 if bad or lost else 0)
