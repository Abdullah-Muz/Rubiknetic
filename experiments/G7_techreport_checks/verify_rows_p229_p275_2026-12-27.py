"""Check the numbers of rows P-229 to P-275 in docs/G7_TECH_REPORT_DRAFT.md and README.md.

Plain Python, standard library only; no simulation; reads files with "git show", writes nothing but stdout.
Each check works a value out from a committed file, or finds it in its row of the decision log, builds the exact words
and looks for them in one section of the report. At the end every number of the new parts that no check covers is listed.

Usage: python3 -I verify_rows_p229_p275_2026-12-27.py REPORT.md REPO README.md > out.md
  REPO          any checkout of the project that holds the commits named below (its working files are not read)
  README.md     checked as section "README"
Exit 0 = every check found its words and no number is left uncovered; 1 otherwise.
"""
import gzip
import hashlib
import json
import re
import subprocess
import sys

REPORT, REPO, README = sys.argv[1:4]
used, rows, bad = {}, [], 0
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"\n> ?", "\n", s)).replace("**", "")


def show(commit, path, packed=False):
    b = subprocess.run(["git", "-c", "safe.directory=*", "-C", REPO, "show", f"{commit}:{path}"], check=True, capture_output=True).stdout
    used[f"{commit}:{path}"] = hashlib.sha256(b).hexdigest()
    return (gzip.decompress(b) if packed else b).decode("utf-8")


text = open(REPORT, encoding="utf-8").read()


def part(a, b):
    i = text.index(a)
    return norm(text[i:text.index(b, i + len(a))])


SEC = {
    "4.4.11": part("#### 4.4.11 ", "#### 4.4.12 "), "4.4.12": part("#### 4.4.12 ", "#### 4.4.13 "), "4.5": part("### 4.5 ", "### 4.6 "),
    "4.6": part("### 4.6 ", "### 4.7 "), "6.4": part("### 6.4 ", "### 6.5 "), "6.5": part("### 6.5 ", "### 6.6 "),
    "6.6 old": part("### 6.6 ", "**Step 22: "), "6.6 new": part("**Step 22: ", "\n---\n"),
    "1": part("## 1. Summary", "## 2. "), "4.4.1": part("#### 4.4.1 ", "#### 4.4.2 "), "4.4.10": part("#### 4.4.10 ", "#### 4.4.11 "),
}
SEC["8"] = part("## 8. Reproduction", "## 9. ")
SEC["README"] = norm(open(README, encoding="utf-8").read())
left = {"4.4.12": SEC["4.4.12"], "6.6 new": SEC["6.6 new"]}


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


LOG = {}
for line in show("3b3b6c5f", "docs/DECISION_LOG.md").splitlines():
    m = re.match(r"\| (P-\d+) \|", line)
    if m:
        LOG[m[1]] = norm(line)


def log(row, needle, where, *ws):
    """The needle stands in the row, and the words stand in the report."""
    true(f"{row} says: {needle}", norm(needle) in LOG[row], row)
    for w in ws:
        words(where, w, row)


f2 = lambda x: f"{x:.2f}"
# ---------------------------------------------------------------- aiming, step 1
a1 = json.loads(show("961eccde", "experiments/D62_g4_repairs/results/REPORT_aim_step1_2026-12-25.json"))
ax = a1["followed_part_per_axis"]
parts = [v for b in a1["branches"] for v in b["before the turn"]["followed_part"].values() if v is not None]
force = min(h[w]["smallest_force_on_a_pad_N"] for b in a1["branches"] for h in b["handoffs"].values() for w in h)
s1 = "report of step 1 (961eccde)"
words("4.4.12", f"by {f2(a1['followed_part'])} of the commanded angle ({f2(ax['across the pads'])} across the pads, "
      f"{f2(ax['about the pads' + chr(39) + ' normal'])} about the pads' normal; the smallest single value is {f2(min(parts))})", s1)
words("4.4.12", f"the smallest pad force in the handoffs was {force:.1f} N", s1)
true("step 1: four half turns, no hard stop, no foreign contact",
     len(a1["branches"]) == 4 and not any(b["hard_stops"] or any(b["foreign_contacts"].values()) for b in a1["branches"]), s1)
words("4.4.12", "four recorded half turns of PR3", s1)
# ---------------------------------------------------------------- aiming, step 2
a2 = json.loads(show("8aed2970", "experiments/D62_g4_repairs/results/REPORT_aim_step2_2026-12-26.json"))
s2 = "report of step 2 (8aed2970), worked out again"
P = {(b["tour"], b["turn"]): (b["twist_deg"]["record"], b["twist_deg"]["with the angle"]) for b in a2["branches"] if b["angle"] == "aimed"}
G = lambda v: 1 - sum(y * y for x, y in v) / sum(x * x for x, y in v)
order = sorted(P, key=lambda k: -P[k][0])
allp = [P[k] for k in order]
loo = [G([v for k, v in P.items() if k[0] != t]) for t in {k[0] for k in P}]
less = sum(y < x for x, y in allp)
true("13 half turns, no hard stop, word NOT DECIDED", len(P) == 13 and a2["word"] == "NOT DECIDED" and not any(b["hard_stops"] for b in a2["branches"]), s2)
true("G and its parts worked out again equal the report's", abs(G(allp) - a2["G"]) < 1e-12 and abs(G(allp[3:]) - a2["G_without_the_three_largest_recorded_turns"]) < 1e-12
     and all(min(abs(x - y) for y in a2["G_without_one_tour"].values()) < 1e-12 for x in loo), s2)
true("fixed sentence is word for word that of the report file and of P-256", a2["what"] in SEC["4.4.12"] and a2["what"] in LOG["P-256"], s2)
words("4.4.12", a2["what"], s2)
r = a2["slope_range_95"]
words("4.4.12", f"| G at least 0.25 | {f2(G(allp))} | yes |", s2)
words("4.4.12", f"| G above 0, whichever tour is left out | {f2(min(loo))} to {f2(max(loo))} | yes |", s2)
words("4.4.12", f"| slope below -0.4 with its whole 95 % range | {f2(a2['slope'])} ({f2(r[0])} to {f2(r[1])}) | yes |", "report of step 2, read only")
words("4.4.12", f"| G above 0 without the three largest recorded turns | {f2(G(allp[3:]))} | no |", s2)
true("conditions met: three yes, one no", sorted(a2["conditions"].values()) == [False, True, True, True], s2)
g = a2["G_range_95"]
words("4.4.12", f"The 95 % range of G is {f2(g[0])} to {f2(g[1])}", "report of step 2, read only")
words("4.4.12", "| Half turn | " + " | ".join(" ".join(k) for k in order) + " |", s2)
words("4.4.12", "| Twist in the record | " + " | ".join(f"{P[k][0]:.2f}°" for k in order) + " |", s2)
words("4.4.12", "| Twist with the angle | " + " | ".join(f"{P[k][1]:.2f}°" for k in order) + " |", s2)
for k in order:
    big = P[k][1] > P[k][0]
    true(f"{' '.join(k)}: larger with the angle = {big}, bold = the same", (f"**{P[k][1]:.2f}°**" in text) == big, s2)
words("4.4.12", f"smaller in {less} of 13 half turns and larger in {13 - less} (bold). The largest was {allp[0][0]:.2f}° in the record and {max(y for x, y in allp):.2f}° with the angle", s2)
sq = a2["mean_square_across_the_approach_deg2"]
sr = "report of step 2, read only"
for name, line, bold in (("crookedness before the turn", "crookedness before the turn", " (more crooked)"), ("twist in the turn", "twist in the turn", ""),
                         ("crookedness after the turn", "crookedness after the turn", ""),
                         ("crookedness after the next handoff, in arm B's hand", "crookedness after the next handoff, in arm B's hand (12 half turns)", "")):
    c = sq[name]
    true(f"{name}: number of half turns", c["half_turns"] == (12 if "next handoff" in name else 13), sr)
    words("4.4.12", f"| {line} | {f2(c['record'])} | {f2(c['aimed'])}{bold} |", sr)
true("the twist's mean square across the approach gives the same G", abs(1 - sq["twist in the turn"]["aimed"] / sq["twist in the turn"]["record"] - a2["G"]) < 0.03, sr)
words("4.4.12", "Five of the 13 twisted more than before, and the 95 % range of the gain includes none", s2)
true("the range of G includes zero and five turns are larger", a2["G_range_95"][0] < 0 < a2["G_range_95"][1] and 13 - less == 5, s2)
words("4.4.12", "On 13 half turns that had been flown before", s2)
words("4.4.12", "the twist of all 13 was read", s2)
words("4.4.12", "All 13 half turns came from tours that had passed", s2)
words("1", f"fell by {f2(G(allp))} (95 % range {f2(g[0])} to {f2(g[1])}), but without the three largest turns it rose ({f2(G(allp[3:]))})", s2)
words("6.4", f"{13 - less} of 13 half turns twisted more than before", s2)
hours = a2["machine_hours_of_step_2"]
true(f"machine-hours of step 2 in the file: {hours}", "6.81" in json.dumps(hours) or abs(float(hours if not isinstance(hours, dict) else max(v for v in hours.values() if isinstance(v, (int, float)))) - 6.81) < 0.006, s2)
log("P-245", "Machine-hours in all: 3.23 of 5", "4.4.12", "3.23 of 5")
log("P-245", "was ended after 19 minutes", "4.4.12", "was ended after 19 minutes")
log("P-256", "6.81 of 10 machine-hours used", "4.4.12", "6.81 of 10")
log("P-256", "Low memory stopped s28169 twice", "4.4.12", "the last tour of step 2 was stopped twice")
log("P-266", "0.53 of 48 machine-hours", "4.4.12")
log("P-260", "at most 48 machine-hours", "4.4.12", "at most 48 machine-hours")
log("P-260", "forecast less twist 55 %, not decided 25 %, does not help 13 %, stopped by a serious fault 7 %", "4.4.12",
    "less twist 55 %, not decided 25 %, does not help 13 %, stopped by a serious fault 7 %")
log("P-243", "a chance of about 35 to 45 % (guesses of author and reviewer)", "4.4.12", "a chance of about 35 to 45 % (guesses of author and reviewer, P-243)")
log("P-246", "nine more half turns", "4.4.12", "nine more")
log("P-257", "aiming goes on; the final test with the current robot is not prepared now", "4.4.10", "Aiming, steps 1 and 2~~: not decided")
page = show("af02e2ed", "experiments/D62_g4_repairs/DRAFT_AIM_V3_NEW_TOURS_V2.md")
true("step 3 page: first ten tours with at least two half turns", "first ten whose moves hold at least two half turns" in page, "af02e2ed")
rule = show("e64d63f1", "experiments/D62_g4_repairs/DESIGN_AIM_V2.md")
words("4.4.12", "A slope near -1 would also come out if every turn ended at random", "e64d63f1")
true("rule of step 2 stands in the page fixed before the run", "slope below -0.4 with its whole 95 % range; G without the three largest recorded turns" in rule
     and "would have a slope near -1 as well" in rule, "e64d63f1")
true("13 of the 20 half turns of PR3, taken by cost only", "The half turns were taken by cost only" in rule and "13 of PR3's 20" in rule, "e64d63f1")
words("4.4.12", "Only 13 of PR3's 20 half turns were tried, picked by computing time", "e64d63f1")
true("the four values and what they mean stand in the page", "Always reported with the result" in rule and "A part of the movement is shifted from the turn into the handoff before it" in rule, "e64d63f1")
# ---------------------------------------------------------------- d5 on made-up rigs
d5 = json.loads(show("558de7fa", "experiments/D47_g5_perception/results_step22_count.json"))
R = d5["rows"]
s5 = "counted rigs (558de7fa), counted again"
counted = {"slip", "poses", "narrow", "drift", "cam_sudden", "cam_slow", "cam_late", "cam_turn", "cam_two", "double"}
acc = lambda v: sum(x["d5"] == "CALIBRATED" for x in v)
worst = lambda x: (x["truth"] or {}).get("worst")
D = [x for x in R if x["kind"] in counted and x.get("truth") and worst(x) is not None]
near = [x for x in D if 1 < worst(x) <= 2]
cam = [x for x in near if x["kind"] in ("cam_sudden", "cam_slow", "cam_late")]
far = [x for x in D if worst(x) > 1.5]
good = [x for x in R if x["kind"] == "ok" and x.get("truth") and worst(x) <= 1]


def upper(k, n):
    """Exact one-sided 95 % limit for k of n."""
    from math import comb
    lo, hi = 0.0, 1.0
    for _ in range(60):
        p = (lo + hi) / 2
        if sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k + 1)) > 0.05:
            lo = p
        else:
            hi = p
    return f"{100 * hi:.1f} %"


words("6.6 new", f"{len(R)} rigs with made-up edge errors", s5)
words("6.6 new", f"| bad rigs near the limit | {acc(near)} of {len(near)} accepted | {upper(acc(near), len(near))} |", s5)
words("6.6 new", f"| of these, rigs with a moved camera | {acc(cam)} of {len(cam)} accepted | {upper(acc(cam), len(cam))} |", s5)
words("6.6 new", f"| rigs more than 1.5 times a line off | {acc(far)} of {len(far)} accepted | {upper(acc(far), len(far))} |", s5)
words("6.6 new", f"| good rigs without a disturbance | {len(good) - acc(good)} of {len(good)} refused | {upper(len(good) - acc(good), len(good))} |", s5)
words("4.5", f"on {len(R)} made-up rigs, with {acc(near)} of {len(near)} bad rigs near the limit accepted, at most {upper(acc(near), len(near))}", s5)
log("P-244", "14 of 69 accepted rigs break the plan's camera lines", "6.6 new", "14 of the 69 rigs that d5 accepted break the plan's camera lines")
log("P-247", "The plan's line of 1 mm for each camera's position no longer decides", "6.6 new", "d5 drops the plan's line of 1 mm for each camera's position.")
words("6.6 new", "| | Accepted or refused | At most (one-sided 95 %) |", "heading")
# ---------------------------------------------------------------- R5
r5 = json.loads(show("0bfb8831", "experiments/D47_g5_perception/results_step23_r5_score.json"))
rm = json.loads(show("6fe90fc1", "experiments/D47_g5_perception/results_step23_r5_moved.json"))
s6 = "results of R5 (0bfb8831, 6fe90fc1)"
true("R5 PASS, all four lines met; moved camera NOTICED", r5["outcome"] == "PASS" and all(r5["inside"].values()) and len(r5["inside"]) == 4 and rm["outcome"] == "NOTICED", s6)
words("6.6 new", f"the cube was at most {r5['values']['cube_120_mm']:.3f} mm off within 120 mm (line {r5['lines']['cube_120_mm']} mm); all four lines were met", s6)
words("4.5", f"The cube was at most {r5['values']['cube_120_mm']:.3f} mm off (line {r5['lines']['cube_120_mm']} mm)", s6)
k = rm["camera_moved"]
words("6.6 new", f"With camera {k} moved by {rm['moved_mm_per_camera'][k]} mm after the last pose, d5 refused because of camera {k}: "
      f"{rm['again_px_moved'][k]:.2f} px, limit {rm['limit_px']} px, {rm['again_px_nothing_moved'][k]:.2f} px before", s6)
words("6.6 new", f"the cube was {rm['cube_120_mm_against_the_moved_cameras']:.2f} mm off", s6)
q = r5["poses_shown_again"]
words("6.6 new", f"{q['same_bit_for_bit']} of {q['of']} pictures were identical", s6)
true("six poses replaced for contact", r5["poses_replaced_for_contact"] == 6, s6)
true("d3 refused R5 too", r5["d3_decides_nothing"]["status"] == "NOT_CALIBRATED", s6)
true("largest camera place error rounds up to 0.22 mm or less", max(r5["camera_place_errors_mm"]) <= 0.22, s6)
log("P-249", "every camera's place was within 0.22 mm, so here the dropped 1 mm line would have been met", "6.6 new",
    "every camera was within 0.22 mm of its true place. Here the dropped 1 mm line would have been met")
log("P-249", "388 pictures", "6.6 new", "388 pictures")
log("P-252", "a pass was expected in about 9 of 10 cases, so it is a confirmation, not a discovery", "6.6 new", "in about 9 of 10 cases")
log("P-252", "d5 is the third development after R1's result was seen", "6.6 new", "d5 is the third development after R1's result had been seen")
# ---------------------------------------------------------------- R6
h = json.loads(show("c01e557a", "experiments/D47_g5_perception/results_step24_rehearsal.json"))
words("6.6 new", f"passed {sum(h['tests'].values())} of {len(h['tests'])} checks", "rehearsal (c01e557a)")
# ---------------------------------------------------------------- G6
D49 = "experiments/D49_g6_offline/results/"
g1 = json.loads(show("3407818f", D49 + "g6_compiler_start_20261225T165046Z.json"))
gt = json.loads(show("045bb04b", D49 + "g6_mujoco_tiny_20261226T070154Z.json"))
g2 = json.loads(show("045bb04b", D49 + "g6_compiler_start_20261226T070233Z.json"))
ga = json.loads(show("3cda99c4", D49 + "g6_compile_one_528164_20261226T084949Z.json"))
true("first start did not load; tiny test SAME; second start loaded with difference 0", g1["result"] == "DID NOT LOAD" and "SAME" in json.dumps(gt)
     and g2["result"].startswith("LOADED") and g2["largest_difference"] == 0.0, "G6 result files")
words("4.6", f"The first real start failed after {g1['seconds']} s", "3407818f")
words("4.6", f"{ga['comparison']['values_compared']:,} values compared, largest difference {ga['comparison']['largest_difference']}, in {ga['seconds']:.0f} s and at most {ga['peak_mb']} MB", "3cda99c4")
true("run A: SAME, no value differs", ga["result"] == "SAME" and ga["comparison"]["same"] and not ga["comparison"]["places_that_differ"], "3cda99c4")
log("P-263", "The other nine plans (run B, about 3.2 hours) are not approved", "4.6", "The other nine plans were not compiled inside")
log("P-229", "5 of 6 cases passed, case (f) failed", "4.6", "5 of 6 cases passed. One failed:")
# ---------------------------------------------------------------- gaps
gaps = show("96820eb2", "experiments/D64_scored_plan_checks/results/dev28_gaps.md")
tab = lambda s: [[x.strip() for x in z.strip("|").split("|")] for z in s.splitlines() if z.startswith("| ") and "Smallest" not in z]
A, B = (tab(gaps.split(h)[1].split("\n## ")[0]) for h in ("## All grip depths", "## Only the grip depth"))
su = lambda T, i: sum(int(x[i]) for x in T)
low = lambda T, n: next(int(x[8]) for x in T if x[0] == n)
sg = "table of gaps (96820eb2), added up again"
words("6.5", f"{su(A, 1):,} paths, most of them counted at both grip depths. None touches, {su(A, 8)} lie below a limit of the planner ({low(A, 'transit')} transits, "
      f"{low(A, 'carry')} carries); at the depth flown {su(B, 8)} do", sg)
true("no path touches, none unmeasured", su(A, 7) == 0 and su(A, 10) == 0 and su(B, 7) == 0, sg)
sm = sorted({float(x[2]) for x in A})[:3]
words("6.5", f"The smallest gaps are {sm[0]} mm (the D10 carry past the stand, excluded since), {sm[1]} mm between arm B's open hand and the cube, and {sm[2]} mm between the arms", sg)
words("1", f"first {su(A, 8)} of {su(A, 1):,}, P-261", sg)
both = sum(int(x[1]) for x in A if int(x[1]) in (286, 442))
true(f"most paths counted at both depths: {both} of {su(A, 1)} stand in rows of 2 x 143 or 2 x 221", both > su(A, 1) / 2, sg)
read = show("dda3ecba", "docs/REVIEW_D64_GAP_CHECK.md")
true("scope of the second method", "I compared the smallest gap to the table, to the stand and (transits) between the arms at both grip depths: 200 values" in norm(read)
     and "Not recalculated: an arm to itself, arm to cube, and the paths on which B moves" in norm(read), "dda3ecba")
log("P-265", "190 of 200 values agree within 0.001 mm, the other ten are not comparable", "6.5", "for arm A's transits and carries: 190 of 200 values agree within 0.001 mm, the other ten cannot be compared")
log("P-265", "the arms are 1.95 mm apart with the two-layer grip and 12.95 mm with the one-layer grip", "6.5", "the arms are 1.95 mm apart with the two-layer grip and 12.95 mm with the one-layer grip")
log("P-266", "60 roll backs, 12,000 samples, largest force of arm B's fingertips 0.0 N", "6.5", "0.0 N in all 12,000 samples (one every 5 ms) of the 60 roll backs")
true("12,000 samples in 60 roll backs of one second: one every 5 ms", 60 * 1000 / 12000 == 5, "P-266")
log("P-239", "13 of 221 transits lie below the planner's own limit of 15 mm (smallest 10.3 mm to the table, 14.3 mm between the arms)", "6.5",
    "13 of 221 transits lie below the planner's own limit of 15 mm: three pass the table at 10.3 mm, ten the other arm at 14.3 mm")
log("P-239", "a real 12.5 mm was read as 19.8 mm", "6.5", "a real 12.5 mm was read as 19.8 mm")
words("4.4.1", "(189 of 189)", "P-239")
true("P-239 has 189 of 189", "189 of 189" in LOG["P-239"], "P-239")
# ---------------------------------------------------------------- the revision of 2026-12-24, night
log("P-233", "Single shares: s28156 t4 0.83, s28160 t8 0.64, s28154 t4 0.50, s28154 t6 0.17; straight copies 0.63, 0.72, 0.99 and 1.13 degrees against 1.44, 1.56, 1.48 and 1.47",
    "4.4.11", "| s28156 t4, half | 1.44° | 0.63° | 0.83 |", "| s28160 t8, half | 1.56° | 0.72° | 0.64 |", "| s28154 t4, half | 1.48° | 0.99° | 0.50 |", "| s28154 t6, half | 1.47° | 1.13° | 0.17 |")
log("P-233", "0.53, 95 % range 0.50 to 0.56, for these four half turns", "4.4.11", "0.53 (95 % range 0.50 to 0.56, for these four)")
log("P-233", "the range is 0.09 to 0.98", "4.4.11", "the range is 0.09 to 0.98")
log("P-238", "about 0.25 of the mean square (0.09 to 0.38)", "4.4.11", "0.25 (0.09 to 0.38)")
log("P-238", "about 0.12 (-0.08 to 0.32)", "4.4.11", "0.12 (-0.08 to 0.32)")
log("P-238", "0.45 (0.02 to 0.64) on PR3 and 0.75 (0.50 to 0.84) on D10 and PR2", "4.4.11", "0.45 (0.02 to 0.64) on PR3 and by 0.75 (0.50 to 0.84) on D10 and PR2")
log("P-242", "about one in two, and anything from about 15 to 80 % fits the data", "4.4.11", '"about one in two; anything from about 15 to 80 %"')
log("P-237", "largest camera position error 0.59 mm, line 1.0; largest direction error 0.03 degrees, line 0.25", "6.6 old", "largest camera position error 0.59 mm (line 1 mm), largest direction error 0.03° (0.25°)")
log("P-240", "9 of 12 rigs with wrong arm lengths, with errors up to 5.7 times a line", "6.6 old", "d3 at 160 poses accepted 9 of 12 rigs in which the arm's lengths were wrong, with errors of up to 5.7 times a line")
log("P-242", "for 40 poses it is 0 of 48, at most 6.1 %", "6.6 old", "0 of 48 bad ones: at most 6.1 %")
no = [m for m in re.findall(r"\d+ to \d+ %", norm(text)) if m in ("38 to 58 %", "2 to 6 %", "12 to 28 %")]
true("no pair of the two curves is written as a range in the report", not no, "P-242")

# ---------------------------------------------------------------- section 8, rows of 2026-12-24
rep = norm(show("529a798d", "docs/REPRODUCE.md"))
for needle in ("PASS 10/10; 10 of 10 tours agree", "FAIL of the kill-and-resume check", "`verify_g1.py`, small clone, 1.8 GB, command of §0.1 (run separately) | yes, exit 0",
               "`verify_g2.py --no-artifacts` | yes, exit 0 | 128 scored", "tested in a new clone of the branch, ledger byte-identical", "`verify_g1.py` needs about 2.1 GB of free memory"):
    true(f"REPRODUCE.md says: {needle}", needle in rep, "529a798d")
words("8", "10/10 reproduced; the two scorers agree on every tour. These programs do not know the exception;", "529a798d")
words("8", "both pass (*12-24*, §0.1, §7.1). G1 needs about 2.1 GB of memory.", "529a798d")
words("8", "the same byte for byte (*12-24*, §7.2; tried in a clone of the branch that brought the four plan files it needs, `31e0c94c`).", "529a798d")
# ---------------------------------------------------------------- README
words("README", a2["what"], s2)
words("README", f"On 13 recorded half turns the twist became smaller in {less} and larger in {13 - less}. The range of the gain includes none.", s2)
log("P-227", "bootstrap 0 to 53 %", "README", "about 23 % for a false drop stop (range 0 to 53 %; P-227, estimates)")
log("P-227", "anything from about 15 to 80 % fits the data", "README", "(anything from about 15 to 80 % fits the data)")
log("P-238", "over all 37 one-layer half turns a perfectly straight cube takes away about 0.25", "README", "it is only about a quarter")
d47 = norm(show("6847a83", "experiments/D47_g5_perception/README.md"))
true("D47 step 14: two views 63/66 on 22 states, one view 25/78 on 26 states, harsher noise 0", re.search(r"fused, step 10 \(22\) \|[^|]*\|[^|]*\| 35 / 63 -> 63/66 \(21, 21, 21\) \| 0 -> 0/66", d47)
     and re.search(r"\(26\) \| 19 / 16 -> 19/26 \|[^|]*\| 0 / 25 -> 25/78 \| 0 / 0 -> 0/78", d47), "6847a83")
words("README", "read 63 of 66 cases (22 states, three noise draws each); one view mostly answers \"unknown\" (25 of 78 cases read, 26 states)", "6847a83")
rng = [m for m in re.findall(r"\d+ to \d+ %", SEC["README"]) if m in ("38 to 58 %", "2 to 6 %", "12 to 28 %")]
true("no pair of the two curves is written as a range in the README", not rng, "P-242")

# ---------------------------------------------------------------- aiming, step 3 (P-271, P-272)
import itertools
a3 = json.loads(show("5d75ae6a", "experiments/D62_g4_repairs/results/REPORT_aim_step3_2026-12-27.json"))
s7 = "report of step 3 (5d75ae6a), worked out again from its 27 pairs"
W, O, N = "with it", "without the angle", "9 of 10 whole tours would have passed G4's own rules"
Q = sorted(a3["pairs_deg"], key=lambda x: -x[O])
G3 = lambda v: 1 - sum(x[W] ** 2 for x in v) / sum(x[O] ** 2 for x in v)
gain = {t: sum(x[O] ** 2 - x[W] ** 2 for x in Q if x["tour"] == t) for t in sorted({x["tour"] for x in Q})}
ways = sum(sum(s * d for s, d in zip(z, gain.values())) >= sum(gain.values()) - 1e-9 for z in itertools.product((1, -1), repeat=len(gain)))
f3 = lambda x: f"{x:.3f}"
true("word, whole tours, 27 pairs, 10 tours, none left out or ended early", a3["word"] == "LESS TWIST IN NEW TOURS" and a3["whole tours"] == N and len(Q) == 27
     and len(gain) == 10 and not a3["left_out"] and not a3["ended_early"] and not a3["replaced"] and list(a3["the others failed by"]) == ["887114"], s7)
true("the fixed sentence is that of step 2 and stands in P-271", a3["what"] == a2["what"] and a3["what"] in LOG["P-271"], s7)
true("G, chance test, G without three largest: file equals the values worked out again", f3(G3(Q)) == f3(a3["G"]) and f3(ways / 1024) == f3(a3["chance_test"])
     and f2(G3(Q[3:])) == f2(a3["first line"]["G without the three largest without the angle"]), s7)
words("4.4.12", N, s7)
words("4.4.12", f"| G at least 0.25 | {f2(G3(Q))} | yes |", s7)
words("4.4.12", f"| chance test over whole tours at most 0.05 | {f3(ways / 1024)} ({ways} of 1,024 ways) | yes, only just |", s7)
ms = lambda k: f2(sum(x[k] ** 2 for x in Q) / len(Q))
words("4.4.12", f"| twist in the turn, as G4 counts it ({len(Q)} half turns) | {ms(O)} | {ms(W)} |", s7)
m3 = a3["mean_square_across_the_approach_deg2"]
for key, line, bold in (("before the turn", "crookedness before the turn", " (more crooked)"), ("after the turn", "crookedness after the turn", ""),
                        ("after the next handoff", f"crookedness after the next handoff ({m3['after the next handoff']['turns']} half turns)", "")):
    got = {k: [sum(c * c for c in x[k][key]) for x in Q if x[k].get(key)] for k in ("without", "with")}
    again = {k: sum(v) / len(v) for k, v in got.items()}
    true(f"{key}: worked out again from {len(got['with'])} pairs", all(abs(again[k] - m3[key][k]) < 0.0015 for k in again) and len(got["with"]) == m3[key]["turns"], s7)
    words("4.4.12", f"| {line} | {f2(m3[key]['without'])} | {f2(m3[key]['with'])}{bold} |", s7)
worse = [str(t) for t, d in gain.items() if d < 0]
fewer = sum(x[W] < x[O] for x in Q)
words("4.4.12", f"In three of the ten tours ({', '.join(worse)}) the sum of the squared twist was larger with the angle", s7)
true("three tours with more twist", len(worse) == 3, s7)
words("4.4.12", f"smaller in {fewer} of {len(Q)} half turns and larger in {len(Q) - fewer}", s7)
words("4.4.12", f"G is {f2(G3(Q[3:]))}, below the line of 0.25", s7)
over = {k: [x for x in Q if x[k] > 2.0] for k in (O, W)}
true("one half turn above 2.0 degrees, the same with and without the angle", len(over[O]) == len(over[W]) == 1 and over[O][0] is over[W][0] and (over[O][0]["tour"], over[O][0]["turn"]) == (887114, "t16"), s7)
words("4.4.12", f"The tenth tour, 887114, failed: its half turn t16 twisted the cube by {f2(over[W][0][W])}° (limit 2.0°). Without the angle the same turn twisted it by {f2(over[O][0][O])}°", s7)
true("two half turns above 1.5 degrees with the angle", sum(x[W] > 1.5 for x in Q) == 2, s7)
words("4.4.12", "Only one of the 27 was above 2.0°, with the angle and without it. Two were above 1.5° with the angle", s7)
step2 = f2(sum(y * y for x, y in allp) / len(allp))
words("4.4.12", f"With the angle the mean square is {ms(W)}. The page says of values above 0.6 that the angle does not work as always (P-275). It is also higher than in step 2 ({step2}), and higher than the 0.37 to 0.44 that the page expected", s7)
true("the page says it of values above 0.6", "**Why the border of 0.6:**" in page and "Above it the angle does **not** work as always" in page, "af02e2ed")
import random
rng_, square = random.Random(20261227), {t: [sum(x[k] ** 2 for x in Q if x["tour"] == t) for k in (O, W)] for t in gain}
draws = []
for _ in range(20000):
    pick = [square[rng_.choice(list(square))] for _ in square]
    draws.append(1 - sum(x[1] for x in pick) / sum(x[0] for x in pick))
draws.sort()
true(f"range of G by drawing whole tours again: {draws[500]:.3f} to {draws[19499]:.3f}; P-275 has 0.03 to 0.64 (tolerance 0.02)", abs(draws[500] - 0.03) < 0.02 and abs(draws[19499] - 0.64) < 0.02, s7)
log("P-275", "whole tours drawn again by lot give 0.03 to 0.64 (95 %)", "4.4.12", "Whole tours drawn again by lot give G between 0.03 and 0.64 (95 %)")
now_ = a3["first line"]["today's robot so far (37 half turns)"]
less_now = 100 * (1 - sum(x[W] ** 2 for x in Q) / len(Q) / now_)
log("P-275", "the difference is about 23 %, and neither number is the true gain", "4.4.12", f"The {100 * G3(Q):.0f} % are measured against copies that start inside aimed tours. Against today's robot so far ({f2(now_)} deg², 37 half turns) the difference is about {less_now:.0f} %. Neither number is the true gain")
log("P-275", "are one event, the half turn t16; nothing was dropped, touched or unsupported", "4.4.12", "\"5.2 core rotation\" and \"5.4 missed detections\". They are one event, this half turn; nothing was dropped, touched or unsupported")
words("README", f"(G) was {f2(G3(Q))}, but anything from 0.03 to 0.64 fits (95 %, whole tours drawn again by lot)", "P-275")
words("README", f"these {100 * G3(Q):.0f} % are measured against copies that started inside tours that were already aimed. Against today's robot so far ({f2(now_)} deg²) the difference is about {less_now:.0f} %. Neither number is the true gain", s7)
words("README", "says of values above 0.6 that the angle does not work as always", "P-275")
words("4.4.12", f"it does not say {f2(G3(Q))}", s7)
true("0.37 to 0.44 stands in the page", "0.37 to 0.44" in page, "af02e2ed")
log("P-271", "29.78 of 48 machine-hours used, no interruption", "4.4.12", "29.78 of 48")
log("P-270", "27 half turns to be aimed at; every turned target reached; smallest gap 12.0 mm", "4.4.12", "27 half turns, no plan replaced, smallest gap 12.0 mm")
dc = json.loads(show("7507c2e5", "experiments/D65_drop_check_plan/results/READING_ten_tours_2026-12-27.json"))
true("drop check: both ways NOT TESTED, all releases held, none above 1 per cent", all(w["word"] == "NOT TESTED" for w in dc["ways"].values()) and dc["held"] == dc["releases"]
     and not dc["present rule, only reported"]["releases with a chance above 1 per cent"], "7507c2e5")
words("4.4.12", f"In all {dc['releases']} releases the cube was held, and at none was today's check at more than 1 % for a false alarm", "7507c2e5")
log("P-272", "brought no counted half turn from above the limit to below it", "4.4.12", "The angle brought no counted half turn from above the limit to below it")
words("README", f"The mean square of the twist was {ms(W)} deg² with the angle and {ms(O)} without it; {fewer} of {len(Q)} half turns twisted less, {len(Q) - fewer} more", s7)
words("README", f"the chance test was met only just ({f3(ways / 1024)}, rule at most 0.05)", s7)
words("README", f"without the three largest turns the gain is {f2(G3(Q[3:]))}, below the 0.25", s7)
words("README", f"({ms(W)} instead of 0.37 to 0.44 deg²)", s7)
words("README", "in three of the ten tours the twist was larger with the angle", s7)
words("1", f"Mean square {ms(W)} instead of {ms(O)} deg² (G {f2(G3(Q))}, uncertain: 0.03 to 0.64); the chance test was met only just", s7)
flat = {k: norm(v) for k, v in (("report", text), ("README", open(README, encoding="utf-8").read()))}
for k, v in flat.items():
    true(f"{k}: the fixed sentence stands there word for word", a3["what"] in v, s7)
    v = v.lower()
    spots = [m.end() for m in re.finditer("less twist in (new tours|ten new)", v)]
    far = [v[max(0, e - 60):e + 80] for e in spots if N.lower() not in v[e:e + 130] and "of these 10 would have passed" not in v[e:e + 90]]
    true(f"{k}: the tours that would have passed stand directly behind the word at all {len(spots)} places" + ("; missing at: " + " // ".join(far) if far else ""), not far, "P-271")
# ---------------------------------------------------------------- R6 (P-273)
r6 = json.loads(show("de4a6f44", "experiments/D47_g5_perception/results_step24_r6.json"))
s8 = "result of R6 (de4a6f44)"
rg = r6["rigs"]
true("three setups, all PASS, all lines met, d3 refused all, none breaks the old camera lines", r6["outcomes"] == ["PASS"] * 3 and all(all(x["inside"].values()) for x in rg)
     and all(x["d3_decides_nothing"]["status"] == "NOT_CALIBRATED" and x["plan_camera_lines_decide_nothing"]["all_met"] for x in rg) and not r6["accepted_rigs_that_break_the_plans_camera_lines"], s8)
cube = [f"{x['values']['cube_120_mm']:.3f}" for x in rg]
words("6.6 new", "| place of the cube within 120 mm | 0.35 mm | " + " | ".join(cube) + " |", s8)
words("6.6 new", "| largest error of a camera's place (decides nothing) | – | " + " | ".join(f"{x['values']['position_mm']:.2f} mm" for x in rg) + " |", s8)
words("6.6 new", "| size of the cube | 0.5 % | " + " | ".join(f"{x['d5']['values']['size_pct']:.2f} %" for x in rg) + " |", s8)
log("P-273", "Poses replaced because of contact: 5, 1, 5", "6.6 new", "| poses replaced because of contact | – | 5 | 1 | 5 |")
log("P-273", "1,056 pictures, one start, no step lost or repeated", "6.6 new", "1,056 pictures, one start, nothing lost or repeated")
words("6.6 new", f"a true rate of refusals of up to {100 * (1 - 0.05 ** (1 / 3)):.0f} % (one-sided 95 %)", "exact limit for 3 of 3")
words("README", f"three of three still allows a true rate of refusals of up to {100 * (1 - 0.05 ** (1 / 3)):.0f} %", "exact limit for 3 of 3")
words("README", f"The cube was at most {max(cube)} mm off (line 0.35 mm)", s8)
words("4.5", f"The cube was at most {max(cube)} mm off", s8)
log("P-273", "the cameras were moved by at most 1.5 deg and 1.5 %, the 2 to 5 of S8a were not tried", "6.6 new", "The cameras were moved by at most 1.5° and 1.5 %. The 2 to 5 of the planned large test S8a were not tried")
log("P-273", "accepted setups that break the plan's old camera lines: 0 of 3", "6.6 new", "Accepted setups that break the plan's old camera lines: 0 of 3")
five = [abs(x["d5"]["values"]["size_pct"]) for x in rg] + [abs(r5["d5"]["values"]["size_pct"])]
true(f"size in R5 and R6: {', '.join(f'{x:.2f}' for x in five)} % too small; R1's 0.25 is in the result page of R5", 0.23 == round(min(five), 2) and 0.26 >= round(max(five), 2), s8)
log("P-275", "0.23 to 0.26 % too small in all five calibrations so far", "6.6 new", "The cube has come out 0.23 to 0.26 % too small in all five calibrations so far")
log("P-275", "0.23 to 0.26 % too small in all five calibrations so far", "README", "the cube has come out 0.23 to 0.26 % too small in all five calibrations so far")
log("P-273", "with a pass expected in about 9 of 10 cases", "6.6 new", "with a pass expected in about 9 of 10 cases")
# ---------------------------------------------------------------- hand-over (P-274)
g27 = show("49c9146c", "experiments/D64_scored_plan_checks/results/dev28_gaps_2026-12-27.md")
A2 = tab(g27.split("## All grip depths")[1].split("\n## ")[0])
hand = next(x for x in A2 if x[0].startswith("hand-over"))
old = {x[0]: x for x in A}
words("6.5", f"{hand[1]} more paths.", "49c9146c")
true("every earlier value stands unchanged in the new table", len(A2) == len(A) + 1 and all(old[x[0]] == x for x in A2 if x is not hand), "49c9146c")
true("new table: nothing touches, nothing unmeasured", su(A2, 7) == 0 and su(A2, 10) == 0, "49c9146c")
full = json.loads(show("49c9146c", "experiments/D64_scored_plan_checks/results/dev28_gaps_2026-12-27.json.gz", True))["body"]["plans"]
ho = {g: [p for x in full.values() for p in x["paths"] if p["path"].startswith("hand-over") and p["grip_depth"] == g] for g in ("straddle", "c1")}
arms = {g: min(p["real_mm"]["arm_arm"] for p in v) for g, v in ho.items()}
near = min(ho["c1"], key=lambda p: p["nearest"]["mm"])["nearest"]
true(f"hand-over paths, both grips: {len(ho['straddle'])} + {len(ho['c1'])}", len(ho["straddle"]) + len(ho["c1"]) == int(hand[1]), "49c9146c, .json.gz")
true(f"smallest with the one-layer grip: {near['gap']} {near['mm']} mm", near["gap"] == "robot_stand", "49c9146c, .json.gz")
words("6.5", f"With the two-layer grip the arms come as close as {arms['straddle']:.1f} mm to each other. With the one-layer grip of PR3 and of the planned scored tours it is {arms['c1']:.1f} mm, and the smallest gap of all is then {near['mm']:.1f} mm, arm to stand", "49c9146c, .json.gz")
words("README", f"There the arms come as close as {arms['straddle']:.1f} mm to each other with the two-layer grip. With the one-layer grip it is {arms['c1']:.1f} mm, and the smallest gap of all is then {near['mm']:.1f} mm, arm to stand", "49c9146c, .json.gz")
words("6.5", f"In all 28 plans that makes {su(A2, 1):,} paths; none touches, {su(A2, 8)} lie below", "49c9146c")
words("1", f"no path touches; {su(A2, 8)} of {su(A2, 1):,} below a planner limit, the hand-over now included", "49c9146c")

# ---------------------------------------------------------------- what is left
lost = []
for name, s in left.items():
    s = re.sub(r"\bP-\d+|`[^`]*`|\bs28\d+( t\d+)?|2026-\d\d-\d\d|\b[RDG]\d+\b|\bd[35]\b|PR[23]|\b[Ss]teps? \d+( (and|to) \d+)?|\b8871\d\d\b|\bt\d+\b|\bcamera \d|\b4\.4\.\d+|\b\d\. |\b6\.\d|\bS1\b|\bD10\b", " ", s)
    s = re.sub(r"\| [123] \(|95 % range|Step 22|Setup \d|32 of|deg²", " ", s)
    lost += [(name, m.group(0), s[max(0, m.start() - 45):m.end() + 30]) for m in re.finditer(r"(?<![\w.])-?\d[\d,.]*\d|(?<![\w.])\d\b", s)]
bad_total = bad + len(lost)
print("# Numbers of rows P-229 to P-275 in the technical report and the README\n")
print(f"**{len(rows)} checks, {bad} mismatches; {len(lost)} numbers of 4.4.12 and of the new parts of 6.6 not covered.**\n")
print("| What | Section | Result | Source |\n|---|---|---|---|")
for x in rows:
    print("| " + " | ".join(x) + " |")
print("\n## Numbers not covered\n")
print("\n".join(f"- {a}: `{b}` in: …{c}…" for a, b, c in lost) or "none")
print("\n## Files read (SHA-256)\n")
for a, b in used.items():
    print(f"- `{a}` {b}")
print(f"- the report itself: {hashlib.sha256(text.encode()).hexdigest()}")
sys.exit(1 if bad_total else 0)
