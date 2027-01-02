"""Tests of D73 (no simulation, no MuJoCo)."""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drift as D  # noqa: E402

R = D.turns()
OUT = json.loads((HERE / "results/drift.json").read_bytes())
MAR = json.loads((HERE / "results/margins.json").read_bytes())
PAGE = re.sub(r"\s+", " ", (HERE / "README.md").read_text(encoding="utf-8")).replace("**", "").replace("> ", "")
NOW = OUT["chance, today's robot (aimed half turns; all quarter turns with one layer)"]


def says(*words):
    for w in words:
        assert w in PAGE, w


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_curves_equal_scipy(seed):
    x = np.random.default_rng(seed).weibull(1.7, 60) * 0.4
    k, _, s = stats.weibull_min.fit(x, floc=0)
    p, aic = D.weibull(x)
    assert p == pytest.approx(stats.weibull_min.sf(1, k, 0, s), rel=0.02, abs=1e-7) and aic == pytest.approx(4 - 2 * stats.weibull_min.logpdf(x, k, 0, s).sum(), abs=1e-3)
    a, _, b = stats.gamma.fit(x, floc=0)
    p, aic = D.gamma(x)
    assert p == pytest.approx(stats.gamma.sf(1, a, 0, b), rel=0.02, abs=1e-7) and aic == pytest.approx(4 - 2 * stats.gamma.logpdf(x, a, 0, b).sum(), abs=1e-3)
    s, _, e = stats.lognorm.fit(x, floc=0)
    p, aic = D.lognormal(x)
    assert p == pytest.approx(stats.lognorm.sf(1, s, 0, e), rel=1e-3) and aic == pytest.approx(4 - 2 * stats.lognorm.logpdf(x, s, 0, e).sum(), abs=1e-3)
    g = math.sqrt((x ** 2).mean() / 2)
    assert D.rayleigh(x)[0] == pytest.approx(stats.rayleigh.sf(1, 0, g))


def test_lognormal_with_a_middle_above_the_limit():
    x = np.exp(np.random.default_rng(5).normal(0.3, 0.2, 400))
    assert D.lognormal(x)[0] == pytest.approx((x > 1).mean(), abs=0.05)


@pytest.mark.parametrize("k, n", [(0, 54), (1, 54), (3, 20), (20, 20)])
def test_exact_limits(k, n):
    lo, hi = D.exact(k, n)
    assert lo == pytest.approx(0 if k == 0 else stats.beta.ppf(0.025, k, n - k + 1), abs=1e-6)
    assert hi == pytest.approx(1 if k == n else stats.beta.ppf(0.975, k + 1, n - k), abs=1e-6)


def test_at_least_one():
    assert D.at_least_one(0, 0) == 0 and D.at_least_one(1 / 54, 0) == pytest.approx(1 - (53 / 54) ** 32)


def test_the_table_is_complete():
    n = {s: sum(r["set"] == s and r["cell"] == "flown" for r in R) for s in ("D10", "PR2", "PR3", "PR4", "AIM3")}
    assert n == {"D10": 24, "PR2": 56, "PR3": 60, "PR4": 60, "AIM3": 60}
    assert sum(r["aimed"] for r in R if r["set"] == "PR4") == 27 and sum(r["cell"] == "without" for r in R) == 27 and sum(r["set"] == "AIM12" for r in R) == 13
    assert all(r["before"] in ("a_receive", "carry", "start") for r in R if r["set"] != "DEV")


def test_records_of_round_four_say_the_same():
    f = HERE.parents[0] / "E9_scored_g4/pilot_r4/run/results/PR4/s28173.json"
    m = json.loads(f.read_bytes())["turn_logs"]["t14"]["move"]
    r = next(r for r in R if (r["tour"], r["tag"], r["set"]) == ("s28173", "t14", "PR4"))
    assert r["drift"] == m["nontarget_drift_deg"] and r["twist"] == m["core_rot_deg"] and round(r["drift"], 4) == 0.9743


def test_scored_plans_are_not_read():
    for f in ("extract.py", "drift.py", "margins.py", "second_reckoning.py"):
        s = (HERE / f).read_text(encoding="utf-8")
        assert "scored_trials" not in s and "compiled/scored" not in s
    assert not any("compiled/scored" in f or "seq_533" in f for f in json.loads((HERE / "results/turns.json").read_bytes())["files"])


def test_failures():
    f = OUT["failures"]["turns"]
    assert [(x["tour"], x["by"]) for x in f] == [("s28151", "drift and twist"), ("s28153", "twist"), ("s28157", "twist"), ("d887114", "twist")]
    assert [round(x["drift"], 2) for x in OUT["failures"]["turns stopped by a guard or a planned fault"]] == [1.57, 1.73]


def test_page_section_1():
    t = OUT["table"]
    for name, k in (("Round 1 (D10)", "D10, one layer"), ("Round 2 (PR2)", "PR2, one layer"), ("Round 3 (PR3)", "PR3, one layer"), ("Round 4 (PR4)", "PR4, one layer"), ("Ten aiming tours", "AIM3, one layer"), ("Development tours", "DEV, one layer")):
        a = t[k]["all"]
        where = a["in"].replace("d8", "8").replace("faultpilot/tour_28143_c1_TF5", "28143")
        says(f"| {name} | {a['turns']} | {a['mean']:.2f} | {a['above 0.5']} | {a['largest']:.2f} ({where}) | {a['its twist']:.2f} |")
    two = [r for r in D.flown(R) if r["hold"] != "c1"]
    says(f"rounds 1 and 2 | {len(two)} | {np.mean([r['drift'] for r in two]):.2f} | {sum(r['drift'] > .5 for r in two)} | 1.39 (s28151 t18) | 2.20 |")
    s = t["one layer, rounds and aiming tours"]
    for name in ("half turn, aimed", "half turn, not aimed", "quarter turn"):
        says(f"| {name} | {s[name]['turns']} | {s[name]['mean']:.2f} | {s[name]['above 0.5']} | {s[name]['largest']:.2f} |")
    b = [s[f"last before the turn: {x}"] for x in ("arm A took the cube", "a carry", "nothing, first step of the tour")]
    says("| " + " | ".join(" / ".join(f.format(x[k]) for x in b) for k, f in (("turns", "{}"), ("mean", "{:.2f}"), ("above 0.5", "{}"), ("largest", "{:.2f}"))) + " |")
    side = OUT["drivers, one layer"]["turns with a drift above 0.5, by the side of arm B"]
    says(f"{side['-y'][0]} of the {sum(v[0] for v in side.values())} turns above 0.5 are turns with arm B at -y ({side['-y'][1]} of the {sum(v[1] for v in side.values())} turns)")


def test_page_section_2():
    d, p, h = OUT["drivers, one layer"], OUT["angle"]["both"], OUT["cube set by hand"]
    a, n = d["of the tenth with the largest drift, so many are in the tenth with the largest twist"]
    says(f"(correlation {d['twist']['correlation']:.2f} over {d['turns']} turns)", f"Of the {n} turns with the largest drift {a} are among the {n}")
    rolled = d["turns that rolled more than 1 degree"] + OUT["drivers, two layers"]["turns that rolled more than 1 degree"]
    assert [x["tour"] for x in rolled] == ["s28173", "s28151"] and sorted((r["drift"] for r in D.flown(R)), reverse=True)[:2] == sorted((r["drift"] for r in D.flown(R) if r["tour"] in ("s28173", "s28151") and r["tag"] in ("t14", "t18")), reverse=True)[:2]
    says(*(f"{x['tour']} {x['turn']} ({x['roll']:.2f})" for x in rolled))
    q = h["mean square as flown, set straight"]
    assert h["drift smaller when straight"] == [5, 5]
    says(f"fell from {q['drift'][0]:.3f} to {q['drift'][1]:.3f} deg²")
    lo, hi = p["ratio, range 95"]
    t = p["mean square of the twist without, with"]
    says(f"is {p['ratio with/without']:.2f} times as large with it (95 %: {lo:.2f} to {hi:.2f}), smaller in {p['smaller with the angle']} of {p['pairs']}", f"the mean square of the twist fell by {100 * (1 - t[1] / t[0]):.0f} %",
         f"(correlation {p['the two drifts of a turn go together']['correlation']:.2f} between the two flights)")


def pc(x):
    return f"{100 * x:.1f}" if 0 < x < 0.01 and round(100 * x, 1) < 1 else f"{100 * x:.0f}"


def test_page_section_3():
    for name, label in (("Weibull", "Weibull curve, as in the registration"), ("Rayleigh", "Rayleigh curve"), ("gamma", "gamma curve"), ("exponential tail", "only the largest 30 % of the values, exponential")):
        cells = []
        for w in ("drift", "twist", "either"):
            c = NOW[w]["curves"][name]
            cells.append(f"{pc(c['at least one'])} % ({100 * c['range 95'][0]:.0f} to {100 * c['range 95'][1]:.0f})")
        says(f"| {label} | " + " | ".join(cells) + " |")
    g = {w: NOW[w]["curves"]["lognormal"] for w in NOW}
    says(f"{100 * g['drift']['at least one']:.0f} % ({100 * g['drift']['range 95'][0]:.0f} to {100 * g['drift']['range 95'][1]:.0f}), fits the drift best", f"{100 * g['twist']['at least one']:.0f} %, fits the twist worst", f"{100 * g['either']['at least one']:.0f} %, fits worst")
    for w, ext in (("drift", min), ("twist", max), ("either", max)):
        full = {n: c["aic half"] for n, c in NOW[w]["curves"].items() if c["aic half"] is not None}
        assert ext(full, key=full.get) == "lognormal"
    says("| best-fitting curve, chosen anew in every draw | " + " | ".join(f"{100 * b['middle']:.0f} % ({100 * b['2.5 %']:.0f} to {100 * b['97.5 %']:.0f})" for b in (NOW[w]["best curve chosen anew in every draw"] for w in ("drift", "twist", "either"))) + " |")
    c = {w: NOW[w]["counting"] for w in NOW}
    assert [c[w]["above the limit"]["half"] for w in ("drift", "twist", "either")] == [0, 1, 1] and not any(c[w]["above the limit"]["quarter"] for w in c)
    e = c["either"]["range from the exact limits of the half turns alone"]
    says(f"| 0 %, up to {100 * c['drift']['range from the exact limits of the half turns alone'][1]:.0f} % | {100 * c['either']['at least one']:.0f} % ({100 * e[0]:.0f} to {100 * e[1]:.0f}) |")
    w = OUT["chance, without the turn s28173 t14"]["drift"]["best curve chosen anew in every draw"]["middle"]
    says(f"Without the one turn s28173 t14 the 19 % are {100 * w:.0f} %")
    b = OUT["chance, all half turns with one layer"]["either"]["best curve chosen anew in every draw"]
    says(f"either limit falls with {100 * b['middle']:.0f} % ({100 * b['2.5 %']:.0f} to {100 * b['97.5 %']:.0f})")
    pre = (HERE.parents[0] / "PHASE_4_G4_PREREGISTRATION_DRAFT.md").read_text(encoding="utf-8")
    assert f"{D.HALF} half and {D.QUARTER} quarter turns in the 20 clean tours" in pre


def test_second_reckoning_agrees():
    two = json.loads((HERE / "results/second_reckoning.json").read_bytes())
    assert two["turns"] == {"all": 225, "aimed half": 54, "other half": 37, "quarter": 134}
    for w in ("drift", "twist", "either"):
        for n, k in (("Weibull", "weibull"), ("Rayleigh", "rayleigh"), ("gamma", "gamma"), ("lognormal", "lognormal")):
            assert NOW[w]["curves"][n]["at least one"] == pytest.approx(two["ways"][w]["each curve"][k], abs=0.001)
    b = {w: [f"{100 * v:.0f}" for v in two["ways"][w]["best curve in every draw: middle, 95 % range"]] for w in two["ways"]}
    says(*(f"{x[0]} % ({x[1]} to {x[2]})" for x in b.values()))
    e = two["ways"]["either"]
    says(f"as if independent | not worked out | {100 * e['apart, each limit with its best curve']:.0f} %", f"instead of one best | not worked out | {100 * e['averaged over all Weibull shapes']:.0f} %",
         f"averaged in the same way | not worked out | {100 * two['ways']['drift']['averaged over all Weibull shapes']:.0f} %")
    code = (HERE / "second_reckoning.py").read_text(encoding="utf-8")
    assert "import drift" not in code and "turns.json" not in code


def test_page_section_4():
    n = MAR["numbers"]
    for k, words in (("drift of the layers that should stay still", "| drift of the other layers | 1.0° | {} % | {} % |"), ("twist of the cube in arm A's hand", "| twist of the cube | 2.0° | {} % | {} % |"),
                     ("drop check: load at the look that said ok", "| at least 0.11 N | {} % | {} % (0.127 N) |"), ("place of the cube at the start", "| 3.0 mm | {} % | {} % (2.19 mm) |"),
                     ("width of arm B's grip", "| 54.68 to 56.18 mm | {} % | {} % |"), ("jam guard: torque at arm B's wrist", "| 1.0 Nm | {} % | {} % (s28173 t14 again) |"), ("drop check: time until the decision", "| 0.6 s | {} % | {} % |")):
        says(words.format(*(f"{math.floor(n[k]['rounds'][r]['share'] + 0.5 - 1e-9)}" for r in ("PR3", "PR4"))))
    named = 7
    share = [max(v["rounds"][r]["share"] for r in ("PR3", "PR4")) for v in n.values()]
    assert share == sorted(share, reverse=True) and share[named - 1] >= 50 > share[named] and len(n) == 26
    assert len(MAR["tours"]["PR4"]) == len(MAR["tours"]["PR3"]) == 10
    s = OUT["place of the cube at the start"]
    assert s["starts"] == 181 and s["void"] == 0
    says(f"the worst lay {s['largest, mm'][0]:.2f} mm off", f"the next {s['largest, mm'][1]:.2f} and {s['largest, mm'][2]:.2f}", f"up to {100 * s['upper end by counting']:.0f} % by counting", f"{100 * s['at least one in 20 tours']['exponential tail']:.0f} % by the tail alone")
    assert round(100 * s["at least one in 20 tours"]["Weibull"]) == 5 and round(100 * s["at least one in 20 tours"]["Rayleigh"]) == 6


def test_the_judges_have_the_limit():
    c = (HERE.parents[0] / "E9_scored_g4/criteria.py").read_text(encoding="utf-8")
    assert re.search(r"^NONTARGET_DRIFT_MAX_DEG = 1\.0", c, re.M) and "5.2 drift" in c
    assert "nontarget_drift_deg" in (HERE.parents[1] / "tools/verify_g4.py").read_text(encoding="utf-8")


def test_the_correction_of_the_start():
    """Starts with twice the range of the scored run had been counted; with the registered range nothing comes near 3 mm."""
    c = json.loads((HERE / "results/start_correction.json").read_text(encoding="utf-8"))
    r, text = c["registered range (up to 1 mm per axis)"], (HERE / "README.md").read_text(encoding="utf-8")
    assert [x[1] for x in c["the three largest"].values()] == ["extended", "extended", "registered range"]
    assert (c["extended starts (up to 2 mm per axis)"]["starts"], r["starts"], r["largest, mm"], r["of them above 3.0 mm"]) == (23, 148, 2.568, 0)
    assert all(w in text for w in ("148 starts, worst 2.57 mm", "the worst corner with the worst scatter gives 2.86", "the danger is next to nothing"))
