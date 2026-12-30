"""G6 after round 4: coverage of the angle table, forecast, chances, and the end of a failed carry (UNSCORED). Stored plans and records only; no MuJoCo, planner, compiler or simulation. Needs no file of another branch: what comes from there is in results/."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src"), str(HERE.parents[1] / "experiments/E9_scored_g4")]
import carry_stop as S  # noqa: E402
import chance as H  # noqa: E402
import coverage as C  # noqa: E402
import forecast as F  # noqa: E402

E = HERE.parent
D10 = E / "E9_scored_g4/pilot_d10/run/results/D10"
PR4 = E / "E9_scored_g4/pilot_r4/run/results/PR4"
PLAN = json.loads((C.D28 / "results/compiled/pilot_r4/seq_528173.json").read_text(encoding="utf-8"))
RESULT = {n: json.loads((HERE / "results" / f"{n}.json").read_text(encoding="utf-8")) for n in ("coverage", "forecast", "chance")}


def load(f: Path) -> dict:
    return json.loads(f.read_text(encoding="utf-8"))


# ---- the angle table ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_a_step_that_the_table_does_not_know_is_silent_in_the_robot_and_named_here():
    """``aim.angles`` takes zero for an unknown pair or carry and says nothing."""
    ops = copy.deepcopy(PLAN["ops"])
    assert not any(r["unknown"] for r in C.walk(ops))
    i = next(i for i, o in enumerate(ops) if o["op"] == "a_receive" and ops[i + 1]["op"] == "turn" and ops[i + 1]["move"].endswith("2"))
    ops[i - 1]["A_gid"] = "COAX-p97:n-z:y+x"
    C.AM.angles(ops)                                                          # no error, no word
    rows = [r for r in C.walk(ops) if r["unknown"]]
    assert rows and rows[0]["half"] and "n-z:y+x > " in rows[0]["unknown"][0]


def test_a_half_turn_after_a_carry_is_not_aimed_and_a_side_without_a_number_is_named():
    ops = copy.deepcopy(PLAN["ops"])
    i = next(i for i, o in enumerate(ops) if o["op"] == "carry")
    turn = next(o for o in ops if o["op"] == "turn" and o["move"].endswith("2"))
    r = [r for r in C.walk([*ops[:i + 1], copy.deepcopy(turn)]) if r["half"]][-1]
    assert not r["aimed"] and r["angle"] is None and r["side_known"]


def test_rebuilt_plans_name_the_same_receives():
    know = C.learnt([PLAN])
    assert set(C.AM.angles(C.rebuilt(PLAN["steps"], know))[0]) == set(C.AM.angles(PLAN["ops"])[0])
    r = RESULT["coverage"]
    assert r["rebuilding"]["same receives"] == r["compiled_plans"] == 207
    for n in (880020, 880021):
        p = r[f"long plan {n}"]
        assert p["half_turns_aimed"] == p["half_turns"] and p["unknown"] == {} and p["sides_without_a_number"] == 0


# ---- the forecast ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_expected_place_is_that_of_the_rounds_own_reading():
    sys.path.insert(0, str(E / "E9_scored_g4/pilot_r4"))
    import turn_reading as TR
    a, b = F.expected(PLAN["ops"]), TR.forecasts(PLAN["ops"])
    assert len(a) == len(b) == 6 and all(np.allclose(x["c"], y["expected"]) for x, y in zip(a, b) if y["expected"] is not None) and any(y["expected"] is not None for y in b)


def test_by_its_own_numbers_the_error_does_not_grow_without_end():
    ops = PLAN["ops"] * 6
    m = [r["miss2"] for r in F.spread(ops)]
    assert max(m[6:]) < 1.3 * max(m[:12]) and m[0] < m[5]


def test_a_pair_adds_its_error_on_the_two_axes_it_was_measured_on():
    """D66 sums over the two axes across the approach; spread over three, a third of it was lost (reader of 1ed16d77)."""
    ops = [o for o in PLAN["ops"]][:3]
    assert [o["op"] for o in ops] == ["b_receive", "a_receive", "turn"] and F.spread(ops)[0]["miss2"] == pytest.approx(F.ADDED["pair"])


def test_the_late_half_turns_with_everything_that_was_left_out():
    late = RESULT["forecast"]["late half turns"]
    count = lambda name: [(g["half_turns"], g["above_1.5"]) for g in late[name].values()]  # noqa: E731
    assert count("all five") == [(53, 1), (38, 6)] and count("side +y, no carry since the last turn (three rounds)") == [(6, 0), (11, 4)] and count("all others (three rounds)") == [(33, 0), (24, 1)]
    assert 0.09 < late["chance test, three rounds"]["by chance, best of all splits"] < 0.13 and late["chance test, three rounds without 887114"]["by chance, trend"] > 0.05


def test_the_search_for_the_best_split_is_paid_for():
    """Made-up tours without any trend: the best of all splits must not look rarer than it is."""
    rng = np.random.default_rng(3)
    p = [F.shuffled([{"set": "x", "tour": t, "pairs": k, "twist": float(rng.uniform(0.2, 1.5))} for t in range(10) for k in range(1, 9)], 300)["by chance, best of all splits"] for _ in range(30)]
    assert 0.3 < np.mean(p) < 0.7


def test_late_half_turns_as_counted():
    R = [r for r in RESULT["forecast"]["rows"] if r["half"] and r["set"] in F.NEW]
    early, late = [r for r in R if r["pairs"] < H.LATE], [r for r in R if r["pairs"] >= H.LATE]
    assert (len(early), sum(r["twist"] > 1.5 for r in early), len(late), sum(r["twist"] > 1.5 for r in late), sum(r["twist"] > 2 for r in late)) == (39, 0, 35, 5, 1)


# ---- the chances ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_bounds_are_the_known_ones():
    assert H.bound(0, 141, 0.05) == pytest.approx(0.02102, abs=1e-5) and H.bound(0, 10, 0.025) == pytest.approx(0.3085, abs=1e-4)      # draft v3.1 section 7; P-287: "up to 31 %"
    assert H.lower(1, 27, 0.025) == pytest.approx(1 - 0.975 ** (1 / 27), abs=1e-6) and H.lower(0, 5, 0.025) == 0
    assert H.mean_power(0, 9, 1, 1.0) == pytest.approx(10 / 11) and H.mean_power(1, 4, 2, 1.0) == pytest.approx(4 * 5 / (6 * 7))


def test_the_operations_of_round_4_are_those_of_its_report():
    n = H.add([H.count(load(f)["ops"]) for f in sorted((C.D28 / "results/compiled/pilot_r4").glob("seq_*.json"))])
    assert n["handoff"] == 166 and n["carry"] == 47 and n["quarter turn"] + n["early half turn"] + n["late half turn"] == 60 and n["early half turn"] + n["late half turn"] == 27      # P-287


# ---- G6's verdict and today's robot ------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_g6_as_it_is_would_fail_every_solve_of_todays_robot():
    """g6_verdict.py:366 (branch g6-offline-tools) asks the judge without the plan's angles. Shown on a tour of round 4 that passed."""
    import aim_check
    import criteria as K
    rec = {**load(PR4 / "s28173.json"), "experiment": "G6S"}
    assert any("angles were not compared" in x for x in K.thresholds_in_force(rec)) and len(K.thresholds_in_force(rec)) == 1
    assert K.thresholds_in_force(rec, aim_check.expected(PLAN)) == []         # what has to be handed over


# ---- a failed carry --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def phase(**k):
    return {**dict.fromkeys(S.CONTACTS, 0), "unsupported_steps": 0, "pen_cubie": 0.04, **k}


def solve(stop=None, done=4, **change):
    P = {"C1_park": phase(), "C2_carry": phase(), "C3_unpark": phase(), "C1_park#2": phase(), "C2_carry#2": phase()}
    for n, v in change.items():
        P[n.replace("_2nd", "#2")] = v
    return {"ops": ["a_receive", "carry", "turn:R", "carry"], "ops_completed": done, "phases": P, "safe_stop": stop}


def words(rec):
    return [c["word"] for c in S.carries(rec)]


def test_a_clean_solve_goes_on():
    assert words(solve()) == [S.CLEAN, S.CLEAN] and S.after_solve(solve()) == {"go_on": True, "why": []}


@pytest.mark.parametrize("rec, word, go_on", [
    (solve({"op": 3, "reason": S.CARRY_STOP}, 3), S.IN_TIME, True), (solve({"op": 3, "reason": S.START_STOP}, 3), S.KNOWN, True),
    (solve({"op": 3, "reason": S.CARRY_STOP}, 3, C2_carry_2nd=phase(unsupported_steps=40)), S.LATE, False), (solve(C2_carry_2nd=phase(unsupported_steps=1)), S.UNNOTICED, False),
    (solve(C2_carry_2nd=phase(cube_stand=1)), S.TOUCHED, False), (solve(C1_park_2nd=phase(pen_cubie=0.51)), S.TOUCHED, False), (solve(C2_carry_2nd={}), S.UNCLEAR, False),
    (solve({"op": 3, "reason": "something new"}, 3), S.UNCLEAR, False)], ids=["stopped in time", "refused at the start", "stopped too late", "not noticed", "touched", "pressed", "a count is missing", "an unknown stop"])
def test_every_end_of_a_carry_has_a_word_and_only_safe_ones_go_on(rec, word, go_on):
    assert words(rec) == [S.CLEAN, word] and S.after_solve(rec)["go_on"] is go_on and (go_on or "operation 3" in S.after_solve(rec)["why"][0])


def test_what_is_not_known_never_goes_on():
    assert not S.after_solve({"ops": ["carry"], "phases": {}})["go_on"]
    r = solve()
    del r["phases"]["C2_carry#2"]
    assert words(r) == [S.CLEAN, S.UNCLEAR]
    assert words(solve({"op": 2, "reason": "jam_stop"}, 2)) == [S.CLEAN]      # a carry that was never begun is none


def test_the_lost_cube_of_the_first_round_and_the_one_that_touched_the_stand():
    lost, stand = S.after_solve(load(D10 / "s28149.json")), S.after_solve(load(D10 / "s28147.json"))
    assert not lost["go_on"] and S.UNNOTICED in lost["why"][0] and "13445" in lost["why"][0]
    assert not stand["go_on"] and S.TOUCHED in stand["why"][0] and "robot_stand" in stand["why"][0]
    assert all(S.after_solve(load(f))["go_on"] for f in PR4.glob("s?????.json"))


def test_todays_rule_would_have_stopped_before_the_loss_and_is_the_robots_own():
    rule, rec = S.robots_rule(), load(D10 / "s28149.json")
    assert (rule["CARRY_AP_N"], rule["CARRY_FT_N"], rule["CARRY_TRACK_MM"], rule["band"]) == (2, 5.0, 10.0, (55.01, 56.51))
    with np.load(D10 / "s28149.signals.npz", allow_pickle=False) as sig:
        at = S.replay(rule, sig, "C2_carry#3")["fired"]["t"]
        assert 0.1 < rec["first_unsupported_t"] - at < 0.15
        assert {w[0] for w in S.longer_watch(rule, rec, sig) if w[3]} == {"Z_9", "P1_9", "H1_9"}      # the robot of that round stopped 24 s after the loss, at the next handoff


def test_a_loss_beside_the_carrying_itself_is_seen_by_nobody_today():
    """Why a longer watch is proposed to G4: the robot\'s rule is armed in C2_carry only."""
    text = S.SEQ_TOUR.read_text(encoding="utf-8")
    assert text.count('ctl["carry"] = carry_rule_state()') == 1 and "def park():" in text.split('def turn():\n            wps')[0]
    r = solve(C1_park_2nd=phase(unsupported_steps=9))
    assert words(r) == [S.CLEAN, S.UNNOTICED] and math.isfinite(S.PEN_MM)
