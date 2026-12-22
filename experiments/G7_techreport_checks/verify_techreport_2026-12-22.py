"""Check every number added or restated in the 2026-12-22 revision of docs/G7_TECH_REPORT_DRAFT.md (appendix B).

Plain Python (stdlib only); no MuJoCo, no simulation, no third-party package. Reads, from a checkout of main 49cac47
(or a branch from it): the PR2 JSON records and the D36 report (committed in c1a0584), the D51 ten-tour tables,
docs/DECISION_LOG.md, the T10 addendum, README.md, docs/G7_PLAN_DRAFT.md, the D51 README; and, from a folder given as
the second argument, files exported from pinned branch commits:

    git show b5c5f14:experiments/D58_pr3_rca/PR3_PRESTATED_READINGS.md        > EXP/d58.md
    git show b5c5f14:experiments/D58_pr3_rca/test_check_pr3_readings.py       > EXP/d58_test.py.txt
    git show 7ad1507:docs/G4_AFTER_PR3_RUNBOOK.md                             > EXP/runbook.md
    git show 5275f9b:experiments/D49_g6_offline/G6_RECOMMENDATIONS_2026-12-22.md > EXP/g6rec.md
    git show -s --format=%cI b5c5f14                                          > EXP/d58_time.txt
    git log -1 --format=%cI b5c5f14 -- experiments/D58_pr3_rca/PR3_PRESTATED_READINGS.md >> EXP/d58_time.txt

Usage: python3 -I verify_techreport_2026-12-22.py REPO_ROOT EXP_DIR > out.md  (exit 0 = no mismatch).
From pilot_r3/ only the committed launch inputs plan_check.json, trials.json and compiler_commit.txt (612fa6c) are read;
nothing under pilot_r3/run/ or pilot_r3/logs/ is opened or listed. Nothing is written except stdout.
"""
import csv, glob, hashlib, json, math, os, re, sys

R = os.path.abspath(sys.argv[1]) + "/"
X = os.path.abspath(sys.argv[2]) + "/"
for p in (R, X):
    assert "pilot_r3" not in p
rows = []


def check(rid, claim, computed, expected, ok, source):
    rows.append((rid, claim, str(computed), str(expected), "OK" if ok else "MISMATCH", source))


def close(a, b, tol):
    return abs(a - b) <= tol


def text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def has(path, *needles):
    t = text(path)
    missing = [n for n in needles if n not in t]
    return not missing, missing


def line_of(path, needle):
    for i, ln in enumerate(text(path).splitlines(), 1):
        if needle in ln:
            return i
    return None


# ---------- PR2 records (committed, main c1a0584) ----------
recdir = R + "experiments/E9_scored_g4/pilot_r2/run/results/PR2/"
recs = {}
for f in sorted(glob.glob(recdir + "s*.json")):
    assert "pilot_r3" not in f
    recs[os.path.basename(f)[:-5]] = json.load(open(f))
seeds = sorted(r["seed"] for r in recs.values())
check("B1", "PR2 records: 10, seeds 28151-28160", f"{len(recs)}, {seeds[0]}-{seeds[-1]}", "10, 28151-28160",
      len(recs) == 10 and seeds == list(range(28151, 28161)), "PR2 records")


def turns(r):
    out = []
    for tag, t in (r.get("turn_logs") or {}).items():
        if isinstance(t, dict) and isinstance(t.get("move"), dict) and "core_rot_deg" in t["move"]:
            out.append((tag, t["move"]))
    return out


def tour_fail(r):
    bad_turn = any(m.get("ok_all") is False for _, m in turns(r))
    return bad_turn or r.get("safe_stop") is not None or r.get("state_matches_expected") is not True


d36 = json.load(open(R + "experiments/D36_pilot_report/results/pr2_pilot_final.json"))
v = d36["a_verdict_criteria"]["verdict"]
d36_pass = {k.split("/")[1]: x["pass"] for k, x in v["records"].items()}
rec_pass = {k: not tour_fail(r) for k, r in recs.items()}
npass = sum(rec_pass.values())
check("B2", "Tours passed 7 of 10 (record proxy: no failed turn, no safe stop, final state matches; equals D36 per-tour pass)",
      f"{npass}; D36 blocks {v['blocks']['G4-1']}", "7; pass 7 of n 10",
      npass == 7 and rec_pass == d36_pass and v["blocks"]["G4-1"] == {"n": 10, "pass": 7}, "PR2 records; D36 .json")
byhold = {}
for k, r in recs.items():
    h = r["hold"]
    byhold.setdefault(h, [0, 0])
    byhold[h][0] += rec_pass[k]
    byhold[h][1] += 1
check("B3", "By hold: c1 5 of 5, straddle 2 of 5", byhold, "{'c1': [5, 5], 'straddle': [2, 5]}",
      byhold == {"c1": [5, 5], "straddle": [2, 5]}, "PR2 records (hold field)")
t18 = recs["s28151"]["turn_logs"]["t18"]["move"]
check("B4", "s28151 t18 drift 1.391 deg", round(t18["nontarget_drift_deg"], 3), 1.391,
      round(t18["nontarget_drift_deg"], 3) == 1.391, "s28151.json turn_logs.t18.move")
check("B5", "s28151 t18 core rotation 2.195 deg", round(t18["core_rot_deg"], 3), 2.195,
      round(t18["core_rot_deg"], 3) == 2.195, "s28151.json turn_logs.t18.move")
t2 = recs["s28153"]["turn_logs"]["t2"]["move"]
check("B6", "s28153 t2 core rotation 2.155 deg", round(t2["core_rot_deg"], 3), 2.155,
      round(t2["core_rot_deg"], 3) == 2.155, "s28153.json turn_logs.t2.move")
t8 = recs["s28157"]["turn_logs"]["t8"]["move"]
check("B7", "s28157 t8 core rotation 2.263 deg", round(t8["core_rot_deg"], 3), 2.263,
      round(t8["core_rot_deg"], 3) == 2.263, "s28157.json turn_logs.t8.move")
r53 = recs["s28153"]
ss = r53["safe_stop"]
a = r53["handoff_logs"]["7"]["attempts"]
check("B8", "s28153: SAFE_STOP 'A2/I1 failed' at k7, state KNOWN; 11 of 30 ops; A2 closures 56.255 / 56.222 mm",
      f"{ss['reason']} k{ss['k']} {ss['state']}; {r53['ops_completed']} of {len(r53['ops'])}; "
      f"{a[0]['aperture_end_mm']:.3f} / {a[1]['aperture_end_mm']:.3f}",
      "A2/I1 failed k7 KNOWN; 11 of 30; 56.255 / 56.222",
      ss["reason"] == "A2/I1 failed" and ss["k"] == 7 and ss["state"] == "KNOWN" and r53["ops_completed"] == 11
      and len(r53["ops"]) == 30 and round(a[0]["aperture_end_mm"], 3) == 56.255
      and round(a[1]["aperture_end_mm"], 3) == 56.222, "s28153.json safe_stop, ops, handoff_logs.7")
allt = [(k, tag, m, recs[k]["hold"]) for k in recs for tag, m in turns(recs[k])]
n_t = len(allt)
over = sorted((k, tag, round(m["core_rot_deg"], 3)) for k, tag, m, h in allt if m["core_rot_deg"] > 2.0)
check("B9", "56 turns in PR2 (also D36 n_turns)", f"{n_t}; D36 {v['per_turn_max (G4-1)']['n_turns']}", 56,
      n_t == 56 and v["per_turn_max (G4-1)"]["n_turns"] == 56, "PR2 records; D36 .json")
check("B10", "3 turns over the 2.0 deg core-rotation limit (the three above), all straddle", over,
      "s28151 t18, s28153 t2, s28157 t8",
      [(o[0], o[1]) for o in over] == [("s28151", "t18"), ("s28153", "t2"), ("s28157", "t8")]
      and all(recs[o[0]]["hold"] == "straddle" for o in over), "PR2 records")
c1max = max(((m["core_rot_deg"], k, tag) for k, tag, m, h in allt if h == "c1"))
check("B11", "Largest c1 core rotation 1.563 deg (s28160 t8)", f"{c1max[0]:.3f} ({c1max[1]} {c1max[2]})",
      "1.563 (s28160 t8)", round(c1max[0], 3) == 1.563 and c1max[1:] == ("s28160", "t8"), "PR2 records")
d8 = d36["a_verdict_criteria"]["d8_judged_summary"]
d8r = d36["a_verdict_criteria"]["d8_summary_reported_only"]
check("B12", "D8 gate PASS on 148 judged handoffs; max 0.343 mm / 0.596 deg",
      f"{d8['gate']} {d8['n_handoffs_judged']}; {d8r['max_translation_mm']:.3f} / {d8r['max_rotation_deg']:.3f}",
      "PASS 148; 0.343 / 0.596",
      d8["gate"] == "PASS" and d8["n_handoffs_judged"] == 148 and round(d8r["max_translation_mm"], 3) == 0.343
      and round(d8r["max_rotation_deg"], 3) == 0.596, "D36 .json a_verdict_criteria")
st = d36["status"]
kr = d36["b_kill_resume"]
check("B13", "Run state COMPLETE, 10 of 10 ledgered; 2 starts; PILOT_DONE 2026-12-20T06:18:48Z",
      f"{st['run_state']['state']} {st['n_ledgered']}/{st['n_trials']}; {kr['n_starts']}; {kr['logs']['pilot_done_mtime_utc']}",
      "COMPLETE 10/10; 2; 2026-12-20T06:18:48+00:00",
      st["run_state"]["state"] == "COMPLETE" and st["n_ledgered"] == 10 and kr["n_starts"] == 2
      and kr["logs"]["pilot_done_mtime_utc"] == "2026-12-20T06:18:48+00:00", "D36 .json status, b_kill_resume")


def find_all(o, path=""):
    if isinstance(o, dict):
        if "all" in o and isinstance(o["all"], dict) and "attempted" in o["all"]:
            yield path, o["all"]
        for k, x in o.items():
            yield from find_all(x, path + "/" + str(k))
    elif isinstance(o, list):
        for i, x in enumerate(o):
            yield from find_all(x, path + f"[{i}]")


alls = list(find_all(d36))
a255 = [x for p, x in alls if x["attempted"] == 255 and x["failed"] == 1]
ops_h = {"c1": 0, "straddle": 0}
fail_h = {"c1": 0, "straddle": 0}
for k, r in recs.items():
    ops_h[r["hold"]] += r["ops_completed"] + (1 if r.get("safe_stop") else 0) + 1  # attempted: completed + stopped op + t0
    nf = sum(1 for _, m in turns(r) if m.get("ok_all") is False) + (1 if r.get("safe_stop") else 0)
    fail_h[r["hold"]] += nf
tot = sum(ops_h.values())
check("B14", "Tour-ending failures 1/255 ops (D36, without t0); 1/265 with the 10 t0 ops (P-212 (7))",
      f"D36 all: {a255[0] if a255 else None}; records ops_completed+t0 = {tot}", "1/255; 265",
      bool(a255) and tot == 265 and has(R + "docs/DECISION_LOG.md", "1/255 operations", "1/265")[0],
      "D36 .json h_round2; PR2 records; DECISION_LOG P-212 (7)")
nfail = sum(fail_h.values())
check("B15", "Any-failure ops 4/265 = 1.51 %; c1 0/141, straddle 4/124",
      f"{nfail}/{tot} = {100 * nfail / tot:.2f} %; c1 {fail_h['c1']}/{ops_h['c1']}, straddle {fail_h['straddle']}/{ops_h['straddle']}",
      "4/265 = 1.51 %; 0/141; 4/124",
      nfail == 4 and tot == 265 and f"{100 * nfail / tot:.2f}" == "1.51" and ops_h == {"c1": 141, "straddle": 124}
      and fail_h == {"c1": 0, "straddle": 4}, "PR2 records (3 failing turns + 1 safe stop)")
h = hashlib.sha256(open(R + "experiments/D36_pilot_report/results/pr2_pilot_final.md", "rb").read()).hexdigest()
check("B16", "D36 .md SHA-256 b3ee138d...34ef (d36: line numbers hold)", h[:8] + "..." + h[-4:], "b3ee138d...34ef",
      h.startswith("b3ee138d") and h.endswith("34ef"), "experiments/D36_pilot_report/results/pr2_pilot_final.md")

# ---------- D51 ten-tour tables (offset along the rotation axis) ----------
T = R + "experiments/D51_pr2_rca_t10/tables/"
tp = {(r["set"], r["trial"], r["tag"]): r for r in csv.DictReader(open(T + "turn_pose.csv"))}
tu = {(r["set"], r["trial"], r["tag"]): r for r in csv.DictReader(open(T + "turns.csv"))}


def vec(s):
    return [float(x) for x in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", s)]


def apar(trial, tag):
    key = [k for k in tp if k[1].endswith(trial) and k[2] == tag and k[0].upper().startswith("PR2")]
    if not key:
        key = [k for k in tp if k[1].endswith(trial) and k[2] == tag]
    k = key[0]
    r0 = [float(tp[k]["resA_TA_" + c]) for c in "xyz"]
    ax = vec(tu[k]["axisA_TA_TURN"])
    n = math.sqrt(sum(x * x for x in ax))
    ax = [x / n for x in ax]
    dot = sum(p * q for p, q in zip(r0, ax))
    nr = math.sqrt(sum(x * x for x in r0))
    return abs(dot), -dot / nr, k


for rid, trial, tag, ea, ec in (("B17", "s28157", "t8", 1.037, 0.968), ("B18", "s28151", "t18", 1.113, 0.706),
                                ("B19", "s28153", "t2", 1.223, 0.867)):
    ap, cs, k = apar(trial, tag)
    check(rid, f"{trial} {tag}: offset along rotation axis a_par {ea} deg, cos to 'back to square' {ec}",
          f"{ap:.3f}, {cs:.3f}", f"{ea}, {ec}", close(ap, ea, 0.0015) and close(cs, ec, 0.0015),
          f"D51_pr2_rca_t10/tables turn_pose.csv resA_TA, turns.csv axisA_TA_TURN ({k[0]})")

# ---------- statistics (exact, stdlib) ----------
C = math.comb
p1 = C(5, 3) * C(5, 0) / C(10, 3)  # 3 failures all in straddle, hypergeometric tail
check("B20", "Fisher exact one-sided p = 0.083 (c1 0/5 vs straddle 3/5 failing tours)", f"{p1:.4f}", 0.083,
      round(p1, 3) == 0.083, "recomputed; P-211 (c)")
probs = [C(5, x) * C(5, 3 - x) / C(10, 3) for x in range(4)]
p2 = sum(q for q in probs if q <= probs[3] + 1e-12)
check("B21", "Fisher exact two-sided p = 0.167", f"{p2:.4f}", 0.167, round(p2, 3) == 0.167, "recomputed; P-211 (c)")
pp = 6 / (6 + 10)  # Beta(6,1) posterior from 5/5 c1 tours, uniform prior: E[p^10]
check("B22", "P(PR3 10/10) upper end 0.38 (uniform prior, c1 tours 5/5: E[p^10] = 6/16)", f"{pp:.3f}", "0.33-0.38",
      0.33 <= pp <= 0.38 + 1e-9 and has(R + "docs/DECISION_LOG.md", "P(PR3 10/10) ≈ 0.33-0.38")[0],
      "recomputed; P-211 (c) text")
pp40 = 6 / (6 + 40)
check("B23", "P(PR3 10/10 and scored 30/30) upper end 0.13 (E[p^40] = 6/46)", f"{pp40:.3f}", "0.11-0.13",
      round(pp40, 2) == 0.13 and has(R + "docs/DECISION_LOG.md", "≈ 0.11-0.13")[0], "recomputed; P-211 (c) text")
ub = 1 - 0.05 ** (1 / 10)
check("B24", "0/10 tours: one-sided 95 % upper bound 25.9 %", f"{100 * ub:.1f} %", "25.9 %",
      f"{100 * ub:.1f}" == "25.9", "recomputed (Clopper-Pearson, x = 0)")

# ---------- D58 (b5c5f14) ----------
d58 = X + "d58.md"
rp = list(csv.DictReader(open(T + "receive_pose_decomp.csv")))
k7 = [r for r in rp if r["trial"].endswith("s28153") and abs(float(r["a2_mm"]) - 56.255) < 0.0015]
mz = [abs(float(k7[0][c])) for c in ("resB_H1_z", "misBA_H1_z", "resA_H1_z")] if k7 else []
check("B25", "s28153 k7: A2 56.255 mm, |misB_z| 3.398 deg (core about B's approach axis)",
      f"rows {len(k7)}; |resB_H1_z|, |misBA_H1_z|, |resA_H1_z| = {[round(x, 3) for x in mz]}", "3.398 in one column",
      bool(k7) and any(round(x, 3) == 3.398 for x in mz) and has(d58, "56.255 mm, misB_z 3.398°")[0],
      "D51_pr2_rca_t10/tables/receive_pose_decomp.csv; d58 §5")
ok, miss = has(d58, "1.113°", "0.706", "1.223°", "0.867", "1.037°", "0.968", "EXPLAINED_BY_PR2_MECHANISMS",
               "not evidence about PR3")
check("B26", "D58 §5 calibration values and set reading as quoted", "present" if ok else miss, "present", ok, "d58 §5")
ok, miss = has(d58, "a_par ≥ 1.0°", "cos ≥ 0.5", "perp ≥ 1.0°", "≥ 1.5°", "< 50 mm", "≥ 2.5°", "≤ 55.90 mm",
               "≥ 0.3°", "[0.5, 0.95]", "≥ 0.5 (C1 in t2's class)", "slope < -1.0", "intercept < -0.2°", "not T7's 0.8",
               "At 09:16Z", "--pr3-results-exist", "PILOT_DONE")
check("B27", "D58 thresholds F2-F4, P1-P7, guard as summarised", "present" if ok else miss, "present", ok, "d58 §0-§4")
tt = text(X + "d58_time.txt").split()
_tsrc = text(X + "d58_test.py.txt")
# test cases = test functions, with the one parametrized function counted once per case
_nfun = len(re.findall(r"^def test_", _tsrc, re.M))
_par = re.findall(r"@pytest\.mark\.parametrize\([^\[]*\[(.*?)\]\)\s*\ndef test_", _tsrc, re.S)
ntests = _nfun - len(_par) + sum(len(re.findall(r"\(", p)) for p in _par)
check("B28", "D58 committed 2026-12-22T09:19:30Z (b5c5f14; file's adding commit); 24 tests",
      f"{tt}; def test_ = {ntests}", "04:19:30-05:00 = 09:19:30Z; 24",
      tt == ["2026-12-22T04:19:30-05:00"] * 2 and ntests == 24, "git show -s b5c5f14; test_check_pr3_readings.py")
check("B29", "Runbook: G-9 closed b5c5f14 at 09:19:30Z before any PR3 record",
      has(X + "runbook.md", "b5c5f14")[0], True, has(X + "runbook.md", "b5c5f14")[0], "runbook 7ad1507 (text)")

# ---------- decision-log text (rules, seeds, G6, G7) ----------
DL = R + "docs/DECISION_LOG.md"
for rid, pid, needles in (
        ("B30", "P-208", ["28163-28172", "14 mm", "10 of 10", "post hoc"]),
        ("B31", "P-209", ["from 2 to 3", "**3 rounds**", "five\npassing" if False else "five passing c1 tours"]),
        ("B32", "P-210", ["the 41-entry list", "no top-up", "Every PR3 report states this"]),
        ("B33", "P-211", ["5/5 tours with 0/141", "straddle passed 2/5", "p = 0.083, two-sided 0.167",
                          "33000-33019 / 33500-33509", "33000/33001", "n = 2 per fault", "(c1 one-layer receives only, narrowed after PR2)",
                          "The c1 restriction was selected after inspecting PR2 by hold, turn type, edge and pre-turn offset"]),
        ("B34", "P-212", ["528163-528172", "28173-28199 / 528173-528199", "28151-28199", "10 tours, all c1"]),
        ("B35", "P-213", ["35 git-ignored files", "34 UFACTORY", "1 magnet table", "242c6f9"]),
        ("B36", "P-215", ["L_s = 10", "N = 3", "4.53 % (3 × 4/265)", "52000-52999", "offset 700000",
                          "at most 5 redraws, stop above 5 %", "9 CPU-h / 60 machine-h", "5275f9b"]),
        ("B37", "P-216", ["PR3 plans compiling 2026-12-22", "28386d2"]),
        ("B38", "P-207", ["7 of 10", "c1 5/5 tours, 0/141 ops failing; straddle 2/5, 4/124", "1/255", "1.037", "c1a0584"])):
    ln = line_of(DL, f"| {pid} |")
    rowt = text(DL).splitlines()[ln - 1]
    missing = [n for n in needles if n not in rowt]
    check(rid, f"{pid} text: {'; '.join(needles)}", "present" if not missing else missing, "present", not missing,
          f"docs/DECISION_LOG.md:{ln}")
g6 = 3 * 4 / 265
check("B39", "G6 stop line 3 x 4/265 = 4.53 %", f"{100 * g6:.2f} %", "4.53 %", f"{100 * g6:.2f}" == "4.53",
      "recomputed")
check("B40", "P-213: 34 + 1 = 35 files", 34 + 1, 35, 34 + 1 == 35, "arithmetic")
ok, miss = has(X + "g6rec.md", "52000-52999", "700000")
check("B41", "G6 recommendations file holds the seed block and offset", "present" if ok else miss, "present", ok,
      "G6_RECOMMENDATIONS_2026-12-22.md at 5275f9b")
# decision-log row lines cited in the report
want = {"P-207": 286, "P-208": 287, "P-209": 288, "P-210": 289, "P-211": 290, "P-212": 291, "P-213": 292,
        "P-214": 293, "P-215": 294, "P-216": 295}
got = {p: line_of(DL, f"| {p} |") for p in want}
check("B42", "Decision-log row lines P-207..P-216 = 286..295", got == want, True, got == want, "docs/DECISION_LOG.md")

# ---------- T10 addendum line ----------
T10 = R + "docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md"
ok = (line_of(T10, "dy = -0.55° - 1.53·y0 (r = -0.96)") == 68 and line_of(T10, "hypothesis for C5b") == 77
      and line_of(T10, "same A grasp and B grasp as s28153 t2") == 43 and line_of(T10, "reading the records is allowed") == 14)
# recompute the T10 +x half-turn line from the tables: dy = resA_TURN_y - resA_TA_y on y0 = resA_TA_y
xs, ys = [], []
for k, r in tu.items():
    if r["side"] == "+x" and r["q"] == "2" and r["tag"] != "t0":
        p = tp[k]
        y0 = float(p["resA_TA_y"])
        xs.append(y0)
        ys.append(float(p["resA_TURN_y"]) - y0)
n = len(xs)
mx, my = sum(xs) / n, sum(ys) / n
sxx = sum((x - mx) ** 2 for x in xs)
sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
syy = sum((y - my) ** 2 for y in ys)
b = sxy / sxx
a0 = my - b * mx
rr = sxy / math.sqrt(sxx * syy)
check("B43", "T10 line over 9 +x half turns (PR2 + D10): dy = -0.55 - 1.53 y0, r = -0.96 (lines 43, 68, 77, 14 cited)",
      f"n {n}; dy = {a0:.2f} {b:+.2f} y0, r = {rr:.2f}; lines ok {ok}", "n 9; -0.55 -1.53; -0.96; True",
      ok and n == 9 and f"{a0:.2f}" == "-0.55" and f"{b:.2f}" == "-1.53" and f"{rr:.2f}" == "-0.96",
      "D51_pr2_rca_t10/tables; T10 addendum")

# ---------- README / plan lines cited ----------
RD = R + "README.md"
_rl = text(RD).splitlines()
ok = ("No cause is established" in _rl[206] and "**Phase 5" in _rl[215]
      and "no camera feeds any controller" in _rl[217] and "**Phase 6" in _rl[223] and "No solve has run" in _rl[224])
check("B44", "README lines cited (207; 216-222; 224-225)", ok, True, ok, "README.md")
GP = R + "docs/G7_PLAN_DRAFT.md"
ok = line_of(GP, "| G7-1 |") == 149 and line_of(GP, "| G7-9 |") == 157
check("B45", "G7 plan decisions G7-1..G7-9 at lines 149-157", ok, True, ok, "docs/G7_PLAN_DRAFT.md")
D51 = R + "experiments/D51_pr2_rca/README.md"
ok = line_of(D51, "## Revision 1") == 23 and line_of(D51, "## Files") == 50
check("B46", "D51 README revision-1 section at lines 23-49 on main", ok, True, ok, "experiments/D51_pr2_rca/README.md")

# ---------- PR3 launch inputs (612fa6c; plan gate and trial list only; never run/ or logs/) ----------
P3 = R + "experiments/E9_scored_g4/pilot_r3/"
pc = json.load(open(P3 + "plan_check.json"))
tot3 = pc["totals"]
check("B47", "PR3 plan gate: 10 plans, 0 failing; 33 E_z A-to-B releases of 82 A-to-B handoffs",
      f"{pc['n_plans']} plans, {pc['n_failing']} failing; {tot3['e_z_a_to_b']} of {tot3['a_to_b']}", "10, 0; 33 of 82",
      pc["n_plans"] == 10 and pc["n_failing"] == 0 and tot3["e_z_a_to_b"] == 33 and tot3["a_to_b"] == 82,
      "experiments/E9_scored_g4/pilot_r3/plan_check.json (612fa6c)")
tr = json.load(open(P3 + "trials.json"))["trials"]
sd = [t["seed"] for t in tr]
okt = (len(tr) == 10 and sd == list(range(28163, 28173)) and all(t["hold"] == "c1" and t["exp"] == "PR3"
       and t["scored"] is False and t["draw_seed"] == t["seed"] + 500000 for t in tr))
check("B48", "PR3 trial list: 10 tours s28163-s28172, all c1, label PR3, unscored, draws 528163-528172",
      f"{len(tr)}; {sd[0]}-{sd[-1]}; all c1/PR3/unscored {okt}", "10; 28163-28172; True", okt,
      "experiments/E9_scored_g4/pilot_r3/trials.json (612fa6c)")
cc = text(P3 + "compiler_commit.txt").strip()
check("B49", "PR3 plans compiled at 12eb1ab", cc[:7], "12eb1ab", cc.startswith("12eb1ab"),
      "experiments/E9_scored_g4/pilot_r3/compiler_commit.txt")
for rid, pid, needles in (("B50", "P-217", ["SC1_01", "SC1_02", "nothing applied now", "4516bd3"]),
                          ("B51", "P-218", ["612fa6c", "10/10 plans at compiler `12eb1ab`", "33 E_z A-to-B releases",
                                            "contention", "min_free_mem_gb 2.0"])):
    ln = line_of(DL, f"| {pid} |")
    rowt = text(DL).splitlines()[ln - 1]
    missing = [n for n in needles if n not in rowt]
    check(rid, f"{pid} text: {'; '.join(needles)}", "present" if not missing else missing, "present", not missing,
          f"docs/DECISION_LOG.md:{ln}")

w = sys.stdout.write
w("| Id | Number(s) | Computed | Expected | Result | Source |\n|---|---|---|---|---|---|\n")
for r in rows:
    w("| " + " | ".join(x.replace("|", "\\|").replace("\n", " ") for x in r) + " |\n")
bad = [r[0] for r in rows if r[4] != "OK"]
w(f"\nchecks {len(rows)}, mismatches {len(bad)} {bad}\n")
sys.exit(1 if bad else 0)
