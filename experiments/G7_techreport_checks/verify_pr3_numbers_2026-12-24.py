"""Check the PR3 numbers in docs/G7_TECH_REPORT_DRAFT.md (section 4.4.9 and the short statements elsewhere).

Plain Python, standard library only; no simulation; reads files, writes nothing but stdout.
Each check computes a value from its source, builds the exact words from it and looks for them in the report. At the end
every number in the result section 4.4.9 (up to 4.4.9.1) that no check covers is listed.

Usage: python3 -I verify_pr3_numbers_2026-12-24.py REPORT_REPO PR3_REPO CAUSE_REPO LOOK_REPO SPEED_REPO AUDIT_REPO > out.md
  REPORT_REPO  checkout that holds the report
  PR3_REPO     checkout that holds the PR3 records, logs and D36 report (pr3_pilot_final_v8*)
  CAUSE_REPO   checkout of g4-post-pr3-plan (PR3_CRASH_EXCEPTION_BEFORE_READING.md, PR3_V8_CAUSE.json)
  LOOK_REPO    checkout of g4-pr3-independent-look (the two reports of 2026-12-24)
  SPEED_REPO   checkout of g5-plan-from-camera (joint_speed_study_2026-12-24.json)
  AUDIT_REPO   checkout of g4-decision-audit (AUDIT_SECOND_OPINION_2026-12-24.md)
Exit 0 = every check found its words and no number is left uncovered; 1 otherwise.
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re
import sys

REP, PR3, CAU, LOOK, SPD, AUD = (os.path.abspath(a) for a in sys.argv[1:7])
D36 = PR3 + "/experiments/D36_pilot_report/results/pr3_pilot_final_v8"
RUN = PR3 + "/experiments/E9_scored_g4/pilot_r3"
REC = RUN + "/run/results/PR3"
used = {}


def rd(path):
    with open(path, "rb") as fh:
        b = fh.read()
    used[path] = hashlib.sha256(b).hexdigest()
    return b.decode("utf-8")


report = rd(REP + "/docs/G7_TECH_REPORT_DRAFT.md")
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"\n> ?", "\n", s))
i = report.index("#### 4.4.9 PR3 result")
sec = norm(report[i:report.index("##### 4.4.9.1 ")])
whole = norm(report)
left = sec
rows, bad = [], 0


def say(what, ok, source, where="4.4.9"):
    global bad
    bad += not ok
    rows.append((what, where, "OK" if ok else "MISMATCH", source))


def words(text, source, everywhere=False):
    """The exact words, built from computed values, must stand in the report; they then count as covered."""
    global left
    text = norm(text)
    say(text, text in (whole if everywhere else sec), source, "report" if everywhere else "4.4.9")
    if not everywhere:
        left = left.replace(text, " ~ ")


md = rd(D36 + ".md")
js = json.loads(rd(D36 + ".json"))
chk = json.loads(rd(D36 + "_pr3_check.json"))
rej = json.loads(rd(D36 + "_rejudge.json"))
rejt = rd(D36 + "_rejudge.txt")
dump = json.loads(rd(D36 + "_criteria_dump.json"))
crit = rd(PR3 + "/experiments/E9_scored_g4/criteria.py")
head = rd(RUN + "/logs/HEAD_at_launch.txt")
s2, s3 = rd(RUN + "/logs/start2.log"), rd(RUN + "/logs/start3.log")
exc = norm(rd(CAU + "/experiments/D58_pr3_rca/PR3_CRASH_EXCEPTION_BEFORE_READING.md"))
cause_b = rd(CAU + "/experiments/D58_pr3_rca/PR3_V8_CAUSE.json")
F = chk["fields"]
recs = {}
for f in sorted(glob.glob(REC + "/s*.json")):
    recs[os.path.basename(f)[:-5]] = json.loads(rd(f))


def lim(name):
    return float(re.search(rf"^{name} = ([0-9.]+)", crit, re.M).group(1))


def utc(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


# launch and end
launch = re.search(r"launch_utc (\S+)", head).group(1)
commit = re.search(r"head (\S+)", head).group(1)
end3 = chk["v8"]["start3_end_utc"]
words(f"launched {launch} at `main` `{commit[:7]}` and ended {end3}", "HEAD_at_launch.txt; _pr3_check.json", True)
words(f"Launched {launch} at `main` `{commit[:7]}`; interrupted once, resumed by hand, ended {end3}", "same", True)
m = re.search(r"\*\*Run state: (\w+)\*\* \((\d+) of (\d+) records, all ledgered", md)
exit3 = re.search(r"start3 exit (\d+)", s3).group(1)
words(f"{m.group(1)}; {m.group(2)} records, all {m.group(3)} ledgered; start 3 ended {end3}, exit {exit3}",
      "D36 .md; start3.log; _pr3_check.json")

# outcome
n, ok = len(recs), sum(1 for v in dump.values() if v["pass"])
say(f"mechanical outcome PASS, V8 WAIVED, status not a decision; {ok} of {n} pass",
    chk["mechanical_outcome"] == "PASS" and chk["v8"]["decision"] == "WAIVED" and "not a decision" in chk["status"]
    and F["4_counting_all"] == {"n_tours": 10, "n_pass": 10, "n_fail": 0, "n_not_evaluated": 0} and n == ok == 10,
    "_pr3_check.json; _criteria_dump.json; records")
words(f"PASS, {ok} of {n} tours, only under exception V8", "_criteria_dump.json; _pr3_check.json")
words(f"| Tours passed (10 of 10 needed) | {ok} of {n} |", "_criteria_dump.json")
say("cause 'external confirmed'", chk["v8"]["cause_status"] == "external confirmed" and "external confirmed" in sec,
    "_pr3_check.json")
say("seeds 28163-28172, all c1, unscored", sorted(r["seed"] for r in recs.values()) == list(range(28163, 28173))
    and {r["hold"] for r in recs.values()} == {"c1"} and not any(r["scored"] for r in recs.values()), "records")
agree = sum(1 for v in rej["per_tour"].values() if v["verify_g4"] and v["criteria_py"] and v["d36_report"])
say("re-judge AGREE, git check skipped", rej["status"] == "AGREE" and "SKIPPED (--skip-git-check)" in rejt, "_rejudge")
words(f"{agree} of {rej['n_tours']} tours agree", "_rejudge.json")

# kill-and-resume, D8
kr = re.findall(r"^  - (PASS|FAIL): ", md, re.M)
words(f"kill-and-resume **FAIL** in {kr.count('FAIL')} of {len(kr)} items", "D36 .md section h")
for w in chk["v8"]["waived"]:
    words(f'"{w}"', "_pr3_check.json v8.waived")
say("exactly the two failed items are waived", len(chk["v8"]["waived"]) == kr.count("FAIL") == 2
    and chk["v8"]["d36_kill_resume_overall"] == "FAIL", "D36 .md; _pr3_check.json")
d8 = re.search(r"PASS\*\* over (\d+) judged handoffs in 10 records .*?max ([\d.]+) mm / ([\d.]+) deg", md)
words(f"D8 PASS, {d8.group(1)} handoffs judged, largest change {d8.group(2)} mm and {d8.group(3)}°", "D36 .md")

# tours, turns, operations
s = json.loads(re.search(r"- summary: `(\{\"n_records\".*?\})`", md).group(1))
words(f"none; {s['n_safe_stop']} safe stops, {s['n_void']} void tours, {s['n_harness_exception']} exceptions inside a tour",
      "D36 .md section g")
turns = [(t, k, v["move"]) for t, r in recs.items() for k, v in r["turn_logs"].items()]


def top(key):
    return sorted(((abs(mv[key]), t, k) for t, k, mv in turns), reverse=True)


core = top("core_rot_deg")
over = sum(1 for c in core if c[0] > lim("CORE_ROT_MOVE_MAX_DEG"))
match = sum(1 for *_, mv in turns if mv["ok_oracle"])
words(f"{match} of {len(turns)}; {core[0][0]:.2f}° ({core[0][1]}, {core[0][2]}); {over} |", "records (recomputed)")
say("D36 gives the same: 60 turns, 60 match", (s["turns"], s["turns_state_match"]) == (len(turns), match) == (60, 60),
    "D36 .md section g")
op = {k: tuple(map(int, re.search(rf"\b{k} (\d+)/(\d+) \[", md).groups()))
      for k in ("b_receive", "a_receive", "turn", "carry", "all", "handoff")}
f = lambda k: f"{op[k][0]}/{op[k][1]}"
words(f"{op['all'][0]} of {op['all'][1]}: receives by B {f('b_receive')}, receives by A {f('a_receive')}, turns "
      f"{f('turn')}, carries {f('carry')}. With the {n} t0 grasps: {op['all'][0]} of {op['all'][1] + n}", "D36 .md section h")
say("operations in the records add up", sum(r["ops_completed"] for r in recs.values()) == op["all"][1]
    and op["all"][1] == sum(op[k][1] for k in ("b_receive", "a_receive", "turn", "carry"))
    and op["handoff"][1] == int(d8.group(1)), "records; D36 .md")
c = json.loads(re.search(r"- summary: `(\{\"n_carries\".*?\})`", md).group(1))
words(f"{c['n_static_over_trigger']} of {c['n_carries']} over {lim('CARRY_RCA_TRIGGER_MM'):.2f} mm; largest "
      f"{c['static_after_carry_max_mm']:.3f} mm", "D36 .md section e; criteria.py")
ez = re.search(r"E_z executed (\d+) of (\d+) planned; C2c \{'releases': (\d+)", md).groups()
words(f"{ez[1]} E_z A-to-B releases of {ez[2]} (known before the run); all {ez[0]} carried out", "D36 .md section h")

# memory, wall time
peak = max(r["peak_rss_mb"] for r in recs.values())
g = re.search(r"scored min_free_mem_gb .*?: ([\d.]+) GB\*\*", md).group(1)
words(f"PR3's largest memory was {peak:.0f} MB, and the D36 report gives {g} GB for PR3 alone", "records; D36 .md section c")
say("threshold rule", float(g) == max(2.0, -(-1.5 * peak / 1024 // 0.5) * 0.5), "max(2.0, 1.5 P up to 0.5), recomputed")
w = [r["wall_s"] / 3600 for r in recs.values()]
words(f"{sum(w):.2f} h for the ten tours, {min(w):.2f} to {max(w):.2f} h each", "records")
cnt = int(re.search(r"written this start in (\d+) s", s3).group(1))
st = re.search(r"\| 3 \| (\S+) \| 49cac47f43", md).group(1)
el = int((utc(end3) - utc(st)).total_seconds())
words(f"Start 3 counted {cnt:,} s, but {el:,} s passed between its start and its end", "start3.log; D36 .md; _pr3_check.json")
a, b = "2026-12-23T06:28:29Z", "2026-12-23T16:48:44Z"
sb = int((utc(b) - utc(a)).total_seconds())
say("standby times stand in the exception file", "06:28:29Z" in exc and "16:48:44Z" in exc and sb < el - cnt + 60, "exception file")
words(f"on 2026-12-23 (06:28:29Z to 16:48:44Z, {sb:,} s)", "exception file; difference recomputed")

# disclosure
v = chk["v8"]["cause_classification"]
sh, vic = v["shares"], v["victim"]
stop = re.search(r"start 2 ended at (\S+?) during tour 3", exc).group(1)
exit2 = re.search(r"start2 exit (\d+)", s2).group(1)
words(f"On 2026-12-23 at {stop[11:]} a worker process ended abruptly during the third tour (exit code {exit2})", "exception file; start2.log")
gap = int((utc(stop) - utc(vic["time_utc"])).total_seconds())
words(f"at {vic['time_utc'][11:]}, {gap} seconds before the stop. It held {vic['size_mb']} MB; our worker had been measured at 622 MB. "
      f"Other processes held {sh['others_pct']} % of the listed memory", "_pr3_check.json v8")
say("622 MB, about 0.6 GB, about 00:50Z, ten files, PILOT_DONE", all(x in exc for x in (
    "622 MB of its own memory", "about 0.6 GB resident when stopped at about 00:50Z", "ten files", "then wrote `PILOT_DONE`")), "exception file")
words("held about 0.6 GB until about 00:50Z", "exception file")
say("cause file SHA-256 as the tool read it", hashlib.sha256(cause_b.encode()).hexdigest() == chk["v8_cause_sha256"], "PR3_V8_CAUSE.json")
rowsd = norm(rd(CAU + "/docs/ROWS_AFTER_PR3_DRAFT.md"))
say("stray test suite 19:05 to 19:14Z in the draft rows", "19:05" in rowsd and "19:14" in rowsd, "ROWS_AFTER_PR3_DRAFT.md")
words("On 2026-12-22, about 19:05 to 19:14Z, an assistant session ran the project's test suite beside PR3, against P-218 (2), during tour s28163",
      "ROWS_AFTER_PR3_DRAFT.md")
r1 = recs["s28163"]
say("s28163 ran from start 1 (17:16:17Z) for more than 1 h 58 min", r1["start_k"] == 1 and utc("2026-12-22T17:16:17Z")
    + dt.timedelta(seconds=r1["wall_s"]) > utc("2026-12-22T19:14:00Z"), "records")
q = "You wrote down that a manual resume can never pass."
say("the objection reads as in 4.4.9.1", whole.count(q) == 2, "report")

# what no failures supports
for k, unit, src in ((n, "tours", "records"), (op["handoff"][1], "handoffs", "D36"), (op["turn"][1], "turns", "D36")):
    one, two = 100 * (1 - .05 ** (1 / k)), 100 * (1 - .025 ** (1 / k))
    words(f"| 0 of {k} {unit} | {one:.1f} % | 0 to {int(two * 10 + .5) / 10:.1f} % |", f"1 - a^(1/n); n from {src}")
words(f"A failure rate above {100 * (1 - .05 ** (1 / n)):.1f} % per tour is unlikely", "1 - 0.05^(1/10)")
words(f"With a true failure rate of 5 % per tour, ten of ten would still happen in {100 * .95 ** 10:.0f} % of cases, and "
      f"twenty clean scored tours in a row in only {100 * .95 ** 20:.0f} %", "0.95^10, 0.95^20")

# margins
hand = {t: re.search(rf"{t} c1 +clean PASS; handoff pose max ([\d.]+) mm / ([\d.]+) deg", rejt).groups() for t in recs}
hm = max(hand, key=lambda t: float(hand[t][0]))
hd = max(hand, key=lambda t: float(hand[t][1]))


def share(label, val, unit, where, limit, bold=False):
    a = f"**{val:.3f}{unit}** ({where})" if bold else f"{val:.3f}{unit} ({where})"
    p = f"{100 * val / limit:.0f} %"
    words(f"| {label} | {a} | {limit}{unit} | {'**' + p + '**' if bold else p} |", "records or _rejudge.txt; limit from criteria.py")


for label, key, unit, L, bold in (
        ("Core rotation in a turn", "core_rot_deg", "°", "CORE_ROT_MOVE_MAX_DEG", True),
        ("Drift of the other layers in a turn", "nontarget_drift_deg", "°", "NONTARGET_DRIFT_MAX_DEG", False),
        ("Core slip in a turn", "core_slip_mm", " mm", "CORE_SLIP_MOVE_MAX_MM", False),
        ("Cubies pressed into each other in a turn", "pen_cubie_mm", " mm", "PEN_CUBIE_MAX_MM", False),
        ("Error of the turn angle", "turn_error_deg", "°", "TURN_ERROR_MAX_DEG", False)):
    x = top(key)[0]
    share(label, x[0], unit, f"{x[1]}, {x[2]}", lim(L), bold)
share("Change of the cube's angle in a handoff", float(hand[hd][1]), "°", hd, lim("HANDOFF_POSE_MAX_DEG"))
share("Shift of the cube in a handoff", float(hand[hm][0]), " mm", hm, lim("HANDOFF_POSE_MAX_MM"))
say("one turn within 0.25° of the limit", 0.24 < 2.0 - core[0][0] <= 0.25, "records")
words("One turn came within 0.25° of failing its tour", "records")
words(f"the next largest is {core[1][0]:.3f}°, and {sum(1 for c_ in core if c_[0] > 1.0)} of {len(core)} turns are above 1.0°", "records")
p2 = []
for fn in sorted(glob.glob(PR3 + "/experiments/E9_scored_g4/pilot_r2/run/results/PR2/s*.json")):
    r = json.loads(rd(fn))
    p2 += [(abs(x["move"]["core_rot_deg"]), r["hold"]) for x in r["turn_logs"].values()]
hi = sorted(x for x in p2 if x[0] > 2.0)
say("PR2: the three turns over 2.0° are two-layer receives", len(hi) == 3 and {h for _, h in hi} == {"straddle"}, "PR2 records")
words(f"larger than any c1 turn of PR2 ({max(x for x, h in p2 if h == 'c1'):.3f}°, B11)", "PR2 records")
words(f"PR2 failed on the same limit three times, at "
      f"{hi[0][0]:.3f}° to {hi[-1][0]:.3f}°", "PR2 records")

# independent look and false stops
look = norm(rd(LOOK + "/experiments/D58_pr3_rca/PR3_INDEPENDENT_LOOK_2026-12-24.md"))
risk = norm(rd(LOOK + "/experiments/D58_pr3_rca/RELEASE_CHECK_RISK_2026-12-24.md"))
fs = json.loads(rd(REP + "/experiments/G7_techreport_checks/recompute_false_stop_out_2026-12-24.json"))
ho = [(w_, t_, L["k"], n_) for t_, r in recs.items() for L in r["A7d_log"] for n_, w_ in enumerate(L["windows"])]
okw = min((x for x in ho if x[0]["decision"] == "ok"), key=lambda x: x[0]["mean_N"])
words(f'accepted as "B holds the cube" | {okw[0]["mean_N"]:.3f} N ({okw[1]}, handoff {okw[2]}) | at least 0.11 N |', "records, A7d_log")
rew = min((x for x in ho if x[0]["decision"] == "recheck" and x[0]["mean_N"] >= -0.11), key=lambda x: x[0]["slope_N_s"])
words(f"allowed a second look | {rew[0]['slope_N_s']:.2f} N/s ({rew[1]}, handoff {rew[2]}) | above 2.5 N/s |", "records, A7d_log")
apb = [(d["aperture_end_mm"], t_, int(d["phase"].split("_")[1])) for t_, r in recs.items() for d in r["online_decisions"]
       if d["rule"] == "A2" and d["phase"].startswith("H2_")]
nar = min(apb, key=lambda x: min(x[0] - 54.68, 56.18 - x[0]))
words(f"B's fingers closed | {nar[0]:.3f} mm ({nar[1]}, handoff {nar[2]}) | 54.68 to 56.18 mm |", "records, online_decisions (limits: G4 plan, quoted in the look)")
x = top("pen_pad_mm")[0]
words(f"sink up to {x[0]:.3f} mm into the cube ({x[1]}, {x[2]})", "records")
say("the look gives the same four values", all(s_ in look for s_ in ("0.144 N", "3.16 N/s", "54.969 mm", "1.915 mm", "Nothing found contradicts")), "PR3_INDEPENDENT_LOOK")
w1 = fs["PR3_worst"][0]
words(f"at {w1['tour']}, handoff {w1['k']}, the first reading was {rew[0]['mean_N']:.3f} N, below the 0.11 N needed", "records, A7d_log")
words(f"stopped in {100 * w1['p']:.0f} % of cases. For the same ten tours with new noise, the chance of at least one false stop is "
      f"{100 * fs['at_least_one_in_PR3_ten_again']:.0f} %", "recompute_false_stop_out")
a20 = fs["at_least_one_in_20"]
words(f"For **20 new clean tours**, as in the scored run: **about {100 * a20[0]:.0f} %, with a range of {100 * a20[1]:.0f} to {100 * a20[2]:.0f} %** "
      f"(bootstrap over the {fs['tours']} c1 tours", "recompute_false_stop_out")
words(f"Without that one release it would be {100 * fs['without_s28166_20']:.0f} %", "recompute_false_stop_out (whole tour s28166 left out; its other releases are near 0)")
say("the risk report gives the same: 23 %, 0 to 53 %, 16.5 %, 19.1 %, 4 %, one of six", all(s_ in risk for s_ in (
    "**23 %**", "0 to 53 %", "16.5 %", "19.1 %", "0.2 % | 4 %", "1 of 6 (28143)")), "RELEASE_CHECK_RISK")
d43 = json.loads(rd(PR3 + "/experiments/D28_g4_planner/seq_dev/p184/faults/tour_28143_c1_TF5.json"))["A7d_log"]
words(f"missed 1 of 6 recorded ones (28143, the cube rested on B's open finger). A second watch, added because of that case (P-184), stopped the repeated tour "
      f'{d43[2]["t_decision"] - d43[1]["t_decision"]:.1f} s after the check had said "ok"', "RELEASE_CHECK_RISK; record of 28143")

# core rotation by round and hold; tested length
cr = json.loads(rd(REP + "/experiments/G7_techreport_checks/recount_core_rotation_out_2026-12-24.json"))
bh = [cr["by_round_and_hold"][k_] for k_ in ("D10 c1", "D10 straddle", "PR2 c1", "PR2 straddle", "PR3 c1")]
words("| Turns | " + " | ".join(str(g_["turns"]) for g_ in bh) + " |", "recount_core_rotation_out")
words("| Largest core rotation | " + " | ".join(f"{g_['largest'][0][0]:.3f}°" for g_ in bh) + " |", "recount_core_rotation_out")
words("| Turns over 2.0° | " + " | ".join(str(g_["over_the_limit"]) for g_ in bh) + " |", "recount_core_rotation_out")
d1 = bh[0]["largest"][0]
words(f"D10 had {d1[0]:.3f}° in a c1 tour that passed ({d1[1]}, {d1[2]})", "recount_core_rotation_out; D10 report: s28145 passed (P-193)")
say("s28145 finished, and PR3's largest is the one computed here", d1[4] == "tour finished" and abs(bh[4]["largest"][0][0] - core[0][0]) < 6e-4, "recount_core_rotation_out; records")
words(f"the same value in all {cr['turns_compared']} turns of the three pilots", "recount_core_rotation_out")
say("largest difference between the two ways below 1e-6", max(cr["largest_difference_rotation_deg"], cr["largest_difference_slip_mm"]) < 1e-6, "recount_core_rotation_out")
say("not visible: as in the look", all(x_ in look for x_ in ("force peaks shorter than 5 ms, and forces between cubies", "the first 6.9 s of each tour")), "PR3_INDEPENDENT_LOOK")
words("force peaks shorter than 5 ms", "PR3_INDEPENDENT_LOOK")
allrec = [json.loads(rd(f_)) for l_, d_ in (("D10", "d10"), ("PR2", "r2"), ("PR3", "r3")) for f_ in sorted(glob.glob(f"{PR3}/experiments/E9_scored_g4/pilot_{d_}/run/results/{l_}/s*.json"))]
hn = lambda r_: r_["handoffs_completed"] if isinstance(r_["handoffs_completed"], int) else len(r_["handoffs_completed"])
words(f"no tour had more than {max(r_['ops_completed'] for r_ in allrec)} operations or {max(map(hn, allrec))} handoffs, while the planned scored tours can have up to 24 handoffs", "records of 26 tours; candidate section 0.3", True)

# joint ranges and speed (section 6.5)
jr = json.loads(rd(REP + "/experiments/G7_techreport_checks/recount_joint_ranges_out_2026-12-24.json"))
p3, sp = jr["per_round"]["PR3"], jr["peak_speed_way_back_deg_per_s"]
words(f"{jr['carries_with_joint_2_above_116']} of {jr['carries']} carries in {jr['tours_with_such_a_carry']} of {jr['tours']} pilot tours were planned with arm A's "
      f"joint 2 exactly at {jr['largest_joint_2_deg']:.1f}°; in PR3 {p3['carries_above']} of {p3['carries']} carries in {p3['tours_above']} of {p3['tours']} tours",
      "recount_joint_ranges_out", True)
words(f"The commanded peak is {sp['180']:.0f}, {sp['270']:.0f} or {int(sp['360'])}°/s for a way back of 180, 270 or 360°", "recount_joint_ranges_out", True)
sv = json.loads(rd(SPD + "/experiments/D61_g6_long_plans/results/joint_speed_study_2026-12-24.json"))["commands"]
wb, g2 = sv["way_back"], sv["g2"]["scored"]
half = sum(v_ for k_, v_ in wb["by_angle"].items() if k_.startswith("half"))
quick = wb["by_angle"]["quarter turn, back 270 degrees"]
own = sum(1 for *_, mv in turns if mv["move"].endswith("2"))
say("half turns in PR3 counted in the records equal the speed study's; the same three peaks", own == half == 20 and all(abs(wb["peak_deg_s"][a_] - sp[a_]) < 0.1 for a_ in sp),
    "records; joint_speed_study", "6.5")
words(f"In PR3 this concerns {half + quick} of {wb['turns']} turns ({half} half turns and {quick} quarter turns), in all ten tours", "joint_speed_study", True)
say("in all ten tours", len(sv["added_seconds_per_tour"]["each"]) == 10 and min(sv["added_seconds_per_tour"]["each"]) > 0, "joint_speed_study", "6.5")
words(f"in G2 {g2['trials_with_a_half_turn']} of the {g2['trials']} scored trials contain such a way back", "joint_speed_study", True)
words(f"the recorded torque shows at least {wb['real_speed_at_least_deg_s']['360'][0]}°/s for the 360° cases", "joint_speed_study", True)
say("the wrong words are gone", "away from the cube" not in whole.replace("hand is away from the cube and named", ""), "report", "report")

# start sequence and magnets
aud = norm(rd(AUD + "/docs/AUDIT_SECOND_OPINION_2026-12-24.md"))
words("the wall over the corner magnets would be 0.175 mm, against the 0.4 mm of the simulated piece", "AUDIT_SECOND_OPINION 1.4", True)
say("the audit's second reading says the same", all(x_ in aud for x_ in ("would be 0.175 mm in the one CAD mechanism examined, against the 0.4 mm of the simulated piece",
    "No simulated result depends on it", "B1c was checked only in unscored runs", "P-160, P-163 and P-164 (7) was not carried out")), "AUDIT_SECOND_OPINION", "2.1, 6.5")
words("re-validation foreseen in P-160, P-163 and P-164 (7) was not carried out", "AUDIT_SECOND_OPINION 2", True)

# after the acceptance: readings, memory rule, decision-log rows
rr = json.loads(rd(CAU + "/experiments/D58_pr3_rca/results/pr3_pilot_final_v8_readings_ruled.json"))
json.loads(rd(CAU + "/experiments/D58_pr3_rca/results/pr3_pilot_final_v8_readings.json"))
pop = {k_[:2]: v_ for k_, v_ in rr["ruled"]["population"].items()}
say("readings: no failure event; P1, P2, P5, P6 held, P3 not tested, P4 and P7 falsified; rulings change nothing",
    rr["ruled"]["set_reading"]["reading"] == "NO_FAILURE_EVENT_IN_RECORDS" and rr["n_differences"] == 0
    and {k_: v_["outcome"] for k_, v_ in pop.items()} == {"P1": "HELD", "P2": "HELD", "P3": "NOT_TESTED", "P4": "FALSIFIED", "P5": "HELD", "P6": "HELD", "P7": "FALSIFIED"},
    "_readings_ruled.json")
say("the readings used the committed D36 report", rr["inputs"]["report_sha256"] == hashlib.sha256(open(D36 + ".json", "rb").read()).hexdigest(), "_readings_ruled.json; D36 .json")
p1, p4, p5, p6, p7 = (pop[k_] for k_ in ("P1", "P4", "P5", "P6", "P7"))
words(f"at most {p1['max_mm']:.2f} mm | largest {p1['observed_max_mm']:.2f} mm, {p1['n']} closings", "_readings_ruled.json")
words(f"no stop by the check of B's grip | {pop['P2']['n_A2I1_stops']} |", "_readings_ruled.json")
words(f"offset of the cube of at least {pop['P3']['min_a_par_deg']:.1f}°", "_readings_ruled.json")
words(f"twist the core at least {p4['min_diff_deg']}° more than quarter turns | **{p4['diff_deg']:.3f}° more** ({p4['mean_y_half_deg']:.3f}° on {p4['n_y_half']} against {p4['mean_quarter_deg']:.3f}° on {p4['n_quarter']})", "_readings_ruled.json")
words(f"(slope {p5['slope_range'][0]} to {p5['slope_range'][1]}, spread below {p5['sd_ratio_max_excl']:.0f}) | slope {p5['slope']:.3f}, spread {p5['sd_ratio']:.3f}", "_readings_ruled.json")
words(f"(correlation at least {p6['min_corr']}) | {p6['corr_core_abs_y0']:.2f} on {p6['n_plus_x_prime']}", "_readings_ruled.json")
words(f"slope below {p7['slope_max_excl']:.1f}, intercept below {p7['intercept_max_excl']}° | **slope {p7['slope']:.2f}**, intercept {p7['intercept_deg']:.2f}°, {p7['n_plus_x_half']} turns", "_readings_ruled.json")
words(f"misses the line by {p4['min_diff_deg'] - p4['diff_deg']:.3f}°", "_readings_ruled.json")
mt = json.loads(rd(D36 + "_mem_threshold.json"))
say("the derived memory value is the present one", mt["change_from_2_0"] is False and mt["peak_rss_mb"]["used"] == max(mt["peak_rss_mb"]["PR2"], mt["peak_rss_mb"]["PR3"]), "_mem_threshold.json")
words(f"**{mt['min_free_mem_gb']} GB, unchanged.**", "_mem_threshold.json")
log = {m_.group(1): m_.group(0) for m_ in re.finditer(r"^\| (P-2(?:19|2\d)) \|.*$", rd(PR3 + "/docs/DECISION_LOG.md"), re.M)}
say("P-223: accepted by the user, not the freeze, not the scored run", "APPROVED (USER DECISION 2026-12-24)" in log["P-223"] and "PASS under exception V8" in log["P-223"]
    and "approves neither merge 2 nor the freeze nor the scored run" in log["P-223"], "DECISION_LOG.md", "report")
say("P-222 is the exception V8, P-219 the straight-cube test, P-224 to P-227 disclosures", "ruling V8" in log["P-222"] and "straight-cube test may run" in log["P-219"]
    and all("Disclosure" in log[f"P-{n_}"] for n_ in range(224, 228)), "DECISION_LOG.md", "report")
words("45 input files tracked and unchanged, 0 frozen paths changed since `49cac47`", "P-223 (its own statement)")
say("P-223 says the same", "45 input files tracked and unchanged, 0 frozen paths changed since `49cac47f`" in log["P-223"], "DECISION_LOG.md")
words('"Yes to all three", to "Do you accept round 3 as a passed practice round, with the crash exception stated in every report?"', "P-223")
say("P-223 has the question and the words", "Yes to all three" in log["P-223"] and "Do you accept round 3 as a passed practice round, with the crash exception stated in every report?" in log["P-223"], "DECISION_LOG.md")

words("9 of 10 whole tours would have passed G4's own rules; the size of the gain is uncertain (G 0.03 to 0.64) (P-271, P-275; 4.4.12)", "P-271, P-275; the ten tours are checked in verify_rows_p229_p275_2026-12-27.py")

# short statements elsewhere in the report
say("every place outside 4.4.9 says PASS only under the exception", all(x in whole for x in (
    "10 of 10 tours, PASS only under that exception (4.4.9)", "PASS **only under an exception** to its own rules",
    "10 of 10 tours passed, unscored; PASS only under that exception", "10 of 10 tours, PASS only under exception V8 (4.4.9)",
    "PR3: 10 of 10 tours, PASS only under an exception, accepted on these terms (P-223)")), "report", "report")
say("no '_v8'-less file name of the PR3 report left", re.findall(r"pr3_pilot_final(?!_v8)", whole) == ["pr3_pilot_final"], "report (one: the note in A.1)", "report")
say("no open PR3 place and no mark NOT ACCEPTED left", re.findall(r"⟦PR3[^⟧]*⟧|⟦NOT ACC[^⟧]*⟧", whole) == ["⟦PR3: …⟧"], "report (one: the note of 2026-12-22)", "report")

# numbers of 4.4.9 that no check covers: references are taken out first
ref = left
for pat in (r"`[^`]*`", r"P-\d{3}( \(\d+\))?( \([a-e]\))?(-style)?", r"\bB\d+(-B\d+)?\b", r"\b4\.4\.\d+(\.\d)?", r"\bs28\d{3}\b", r"\bV[28]\b", r"\bPR[23]\b",
            r"\bD(8|10|36|45|58|-3)\b", r"\bG4\b", r"\bc1\b", r"\bt0\b", r"\bF1-F6\b|\bP1-P7\b", r"\bP[1-7]\b", r"\bC[15]\b", r"P-200 \(1\)", r"\bG-21\b", r"SHA-256", r"g4-pr3\S*",
            r"sections 2\.1 and 2\.2", r"\bstart [23]\b", r"[Ss]tart 3", r"(?<= )\d{1,2}\. \*\*", r"2026-12-2[234]", r"\bSTAGE 0|stage 0", r"revision 3", r"95 %"):
    ref = re.sub(pat, " ", ref)
nums = [(x.group(), ref[max(0, x.start() - 45):x.end() + 25].strip()) for x in re.finditer(r"\d[\d.,/]*", ref)]
allowed = {"turns over 2.0°": "row title", "releases in the 10 plans": "row title", "30 scored plans": "P-187",
           "(10 of 10 needed)": "rule",
           "10 of 10. It adds": "checked above", "10 of 10 was in part": "checked above"}
rest = [(a_, c_) for a_, c_ in nums if not any(k.strip() in c_ for k in allowed)]
print("# PR3 numbers in docs/G7_TECH_REPORT_DRAFT.md: check of 2026-12-24\n")
print(f"**{len(rows)} checks, {bad} mismatches; {len(rest)} numbers of section 4.4.9 not covered.**\n")
print("| # | Words or fact checked | Where | Result | Source |\n|---|---|---|---|---|")
for k, (a_, wh, r_, so) in enumerate(rows, 1):
    print(f"| {k} | {a_.replace('|', '/').strip()} | {wh} | {r_} | {so} |")
print("\n## Numbers not covered\n")
for a_, c_ in rest:
    print(f"- `{a_}` in: {c_}")
print("" if rest else "none")
print("\n## Files read (SHA-256)\n")
for p, h in sorted(used.items()):
    if p.startswith(REP):
        continue
    for root_, name_ in ((CAU, 'g4-post-pr3-plan: '), (LOOK, 'g4-pr3-independent-look: '), (SPD, 'g5-plan-from-camera: '), (AUD, 'g4-decision-audit: '), (PR3, '')):
        p = p.replace(root_ + '/', name_)
    print(f"- `{p}` {h}")
sys.exit(1 if bad or rest else 0)
