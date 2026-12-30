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
RESULT = {n: json.loads((HERE / "results" / f"{n}.json").read_text(encoding="utf-8")) for n in ("coverage", "forecast", "chance", "crooked")}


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


# ---- the cube from handoff to handoff ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_place_before_a_turn_is_the_one_of_the_rounds_own_reading():
    import crooked as K
    rec = load(PR4 / "s28173.json")
    told = json.loads((E / "D36_pilot_report/results/pr4_pilot_final_turns.json").read_text(encoding="utf-8"))["tours"]["s28173"]["turns"]
    mine = [z for z in K.steps(rec, PLAN["ops"]) if z["f"][0] == "turn"]
    assert [z["tag"] for z in mine] == [t["turn"] for t in told] and all(np.allclose(z["before"], t["place"], atol=0.002) for z, t in zip(mine, told))


def test_the_bookkeeping_finds_numbers_that_were_put_in():
    """Made-up tours: a known share kept by a pair, known pushes, no chance."""
    import crooked as K
    keep, rng, X = np.diag([0.5, 0.9, 0.8]), np.random.default_rng(1), []
    ops = [load(f)["ops"] for f in sorted((C.D28 / "results/compiled/pilot_r3").glob("seq_*.json"))]
    for o in ops:
        c = rng.normal(0, 0.5, 3)
        for f in K.kinds(o):
            if f is None:
                continue
            kind, name, W, W1, *_ = f
            new = W1.T @ (keep @ W @ c + 0.1) if kind == "pair" else c + 0.05 if kind == "carry" else c + np.array([-0.9 * c[0], -0.9 * c[1], 0]) + 0.2
            X.append({"f": f, "c0": c, "c1": new + rng.normal(0, 1e-6, 3), "hand": np.zeros(3)})
            c = X[-1]["c1"]
    T = K.fit(X)
    assert np.allclose(T["keep"], keep, atol=1e-3) and np.allclose(T["kept per axis"], [0.5, 0.9, 0.8], atol=0.05) and np.allclose(T["carry"], 0.05, atol=1e-4)
    assert all(np.allclose(s[0, 0], -0.9, atol=1e-3) and np.allclose(p, 0.2, atol=1e-3) for s, p, _ in T["turn"].values())
    turns, pairs = K.carried_on(T, ops[0], aim=False)
    assert len(turns) == 6 and pairs[-1][0] == max(f[4] for f in K.kinds(ops[0]) if f)


def test_every_possible_long_flight_gets_a_word_fixed_beforehand():
    import crooked as K
    robot, outside, ours = K.ENDS[1:]
    cases = [([0.9] * 29, K.ENDS[0], K.LOW), ([1.0] * 19 + [1.55] * 10, K.ENDS[0], K.RISING), ([1.0] * 19 + [1.9] * 10, K.ENDS[0], K.BETWEEN), ([1.0] * 19 + [6.0] * 10, K.ENDS[0], K.HIGH),
             ([6.0] * 24, robot, K.HIGH), ([6.0] * 5, robot, K.HIGH), ([6.0] * 24, ours, K.HIGH), ([1.0] * 24, robot, K.EARLY), ([1.0] * 24, outside, K.EARLY), ([], robot, K.EARLY), ([6.0], robot, K.EARLY),
             ([1.0] * 29, robot, K.EARLY), ([1.0] * 28 + [None], K.ENDS[0], K.MISSING), ([6.0] * 28 + [None], K.ENDS[0], K.HIGH), ([None] * 29, K.ENDS[0], K.MISSING), ([1.0] * 20, K.ENDS[0], K.EARLY)]
    for values, end, word in cases:
        r = K.word_of_flight(values, end=end)
        assert r["word"] == word and r["end"] == end and r["pairs flown"] == len(values), (values, end, r)
    assert K.word_of_flight([1.0] * 3 + [float("nan")] + [1.0] * 25)["pairs without a value"] == [4]
    with pytest.raises(ValueError):
        K.word_of_flight([1.0] * 29, end="something else")
    page = (HERE / "LONG_FLIGHT_PROTOCOL_DRAFT.md").read_text(encoding="utf-8")
    assert all(f"{v} deg²" in page for v in (*K.LIMITS, K.RISE)) and f"last {K.LAST} handoff pairs" in page and all(f"**{w}**" in page for w in (K.LOW, K.RISING, K.BETWEEN, K.HIGH, K.EARLY, K.MISSING)) and all(e in page for e in K.ENDS)


def test_the_values_of_a_flight_are_read_and_a_gap_is_named():
    """``steps`` stops silently at the first missing receive (second reading, section 4, point 6)."""
    import crooked as K
    rec = load(PR4 / "s28173.json")
    full = K.values_of(rec, PLAN["ops"])
    pairs = [z for z in K.steps(rec, PLAN["ops"]) if z["f"][0] == "pair"]
    assert len(full) == len(pairs) == sum(o["op"] == "a_receive" for o in PLAN["ops"]) and np.allclose(full, [z["c1"] @ z["c1"] for z in pairs])
    gap = next(n for n in list(rec["phase_end_core_pose"]) if n.startswith("R6_"))
    del rec["phase_end_core_pose"][gap]
    got = K.values_of(rec, PLAN["ops"])
    assert got[0] is None and got[1:] == full[1:] and K.word_of_flight(got, planned=len(got))["pairs without a value"] == [1]
    rec["ops_completed"] = 4                                                  # broken off: only what was flown
    assert len(K.values_of(rec, PLAN["ops"])) == 1 or len(K.values_of(rec, PLAN["ops"])) == sum(o["op"] == "a_receive" for o in PLAN["ops"][:4])


def test_the_bookkeeping_and_its_own_records_robot_by_robot():
    r = {k: v["does the bookkeeping fit its own records?"] for k, v in RESULT["crooked"]["robot by robot"].items()}
    assert r["rounds 3 and 4 together"]["made-up sets at least as steep"] < 0.02 and r["round 3, without aiming"]["made-up sets at least as steep"] < 0.02 and r["round 4, with aiming"]["made-up sets at least as steep"] > 0.15
    assert r["round 3, without aiming"]["records at pairs 1; 2-3; 4-5; 6-7; 8 and more"][-1] == 1.59 and r["round 4, with aiming"]["records at pairs 1; 2-3; 4-5; 6-7; 8 and more"][-1] == 0.84


def test_the_range_that_still_fits_is_wider_than_that_of_the_means():
    r = RESULT["chance"]["what still fits: mean and 95 % range"]["long solve 880020 (20 turns)"]
    assert [min(v[i] for v in r.values()) for i in (0, 1)] == [0.32, 0.07] and [max(v[i] for v in r.values()) for i in (0, 2)] == [0.73, 0.96]


def test_the_picture_that_the_page_tells():
    r = RESULT["crooked"]["rounds 3 and 4"]
    assert r["crooked2 after the first pair"] == [20, 0.31] and r["crooked2 after the pairs, records"]["8 to 12"] == [25, 1.2] and r["the same by the bookkeeping"]["8 to 12"][1] < 1.0          # its weakness: too low at the end
    assert 0.9 < r["largest share that a pair keeps in any direction"][0] <= 1.0
    one = RESULT["crooked"]["robot by robot"]["round 4, with aiming"]["one long flight of 880021"]
    assert one["one flight says, if it grows along the line"]["HIGH"] < 0.5                                    # for the robot that will fly, a slow growth is easily missed


# ---- the chances ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_bounds_are_the_known_ones():
    assert H.bound(0, 141, 0.05) == pytest.approx(0.02102, abs=1e-5) and H.bound(0, 10, 0.025) == pytest.approx(0.3085, abs=1e-4)      # draft v3.1 section 7; P-287: "up to 31 %"
    assert H.lower(1, 27, 0.025) == pytest.approx(1 - 0.975 ** (1 / 27), abs=1e-6) and H.lower(0, 5, 0.025) == 0
    assert H.mean_power(0, 9, 1, 1.0) == pytest.approx(10 / 11) and H.mean_power(1, 4, 2, 1.0) == pytest.approx(4 * 5 / (6 * 7))


def test_the_operations_of_round_4_are_those_of_its_report():
    n = H.add([H.count(load(f)["ops"]) for f in sorted((C.D28 / "results/compiled/pilot_r4").glob("seq_*.json"))])
    assert n["handoff"] == 166 and n["carry"] == 47 and n["quarter turn"] + n["early half turn"] + n["late half turn"] == 60 and n["early half turn"] + n["late half turn"] == 27      # P-287


def test_what_the_scored_run_could_change_and_what_is_only_the_prior():
    r = RESULT["chance"]
    a, b = (r["after 20 more tours like round 4's without a failure"][f"long solve {n} ({t} turns)"] for n, t in ((880021, 19), (880020, 20)))
    assert a["mean, by kind of operation"] == [0.591, 0.719] and b["mean, by kind of operation"] == [0.537, 0.673]                # the reader's own reckoning gave the same
    cut = r["the same records, cut otherwise (uniform and Jeffreys prior)"]["long solve 880020 (20 turns)"]
    assert cut["all turns one group, all handling one group"][1] == pytest.approx(0.725, abs=0.001) and cut["the four kinds that never failed, alone"] == [0.561, 0.747]


# ---- G6's verdict and today's robot ------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_g6_joined_with_todays_judge_would_fail_every_solve():
    """Once joined with today's main: g6_verdict.py:366 (branch g6-offline-tools) asks the judge without the plan's angles. Shown on a tour of round 4 that passed. On its own branch the older judge does not know aiming at all and says nothing."""
    import aim_check
    import criteria as K
    rec = {**load(PR4 / "s28173.json"), "experiment": "G6S"}
    assert any("angles were not compared" in x for x in K.thresholds_in_force(rec)) and len(K.thresholds_in_force(rec)) == 1
    assert K.thresholds_in_force(rec, aim_check.expected(PLAN)) == []         # what has to be handed over


# ---- a failed carry --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def phase(**k):
    return {**dict.fromkeys(S.CONTACTS, 0), "unsupported_steps": 0, "pen_cubie": 0.04, **k}


def solve(stop=None, done=4, total=None, **change):
    P = {"C1_park": phase(), "C2_carry": phase(), "C3_unpark": phase(), "C1_park#2": phase(), "C2_carry#2": phase(), "Z_9": phase(), "H1_9": phase(), "H2_9": phase(), "H3_9": phase()}
    for n, v in change.items():
        P[n.replace("_2nd", "#2")] = v
    total = sum(e.get("unsupported_steps", 0) for e in P.values()) if total is None else total
    return {"ops": ["a_receive", "carry", "turn:R", "carry"], "ops_completed": done, "phases": P, "safe_stop": stop, "unsupported_steps_total": total}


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


@pytest.mark.parametrize("name", ["Z_9", "H1_9", "H2_9"])
def test_a_loss_after_the_carry_and_before_the_next_grip_is_seen(name):
    """First hole (reader of 1ed16d77): 5,000 steps without support in the phase after a carry said "go on"."""
    r = solve(**{name: phase(unsupported_steps=5000)})
    a = S.after_solve(r)
    assert words(r) == [S.CLEAN, S.UNNOTICED] and not a["go_on"] and name in a["why"][0]


@pytest.mark.parametrize("change", [{"cube_stand": 1}, {"robot_table": 2}, {"pen_cubie": 0.6}])
def test_touching_something_after_the_carry_is_seen_too(change):
    """Second reading, section 1: a contact with the stand in the phase right after a carry still said "go on"."""
    r = solve(Z_9=phase(**change))
    assert words(r) == [S.CLEAN, S.TOUCHED] and not S.after_solve(r)["go_on"]
    r = solve()
    del r["phases"]["H1_9"]["arm_arm"]
    assert words(r) == [S.CLEAN, S.UNCLEAR]


def test_a_loss_anywhere_else_ends_the_run_too():
    r = solve(H3_9=phase(unsupported_steps=3))
    assert words(r) == [S.CLEAN, S.CLEAN] and not S.after_solve(r)["go_on"] and "H3_9" in S.after_solve(r)["why"][0]
    assert not S.after_solve(solve(total=7))["go_on"]                         # the sum alone is enough


def test_a_program_error_is_read_and_not_waved_through():
    """Second hole: any record with a program error went on, a lost cube included."""
    lost = {**load(D10 / "s28149.json"), "harness_exception": "ValueError: x"}
    assert not S.after_solve(lost)["go_on"] and S.UNNOTICED in S.after_solve(lost)["why"][0]
    assert S.after_solve({**solve(), "harness_exception": "x"})["go_on"]      # the record shows that the cube was held
    empty = S.after_solve({"harness_exception": "x"})
    assert not empty["go_on"] and any("program error" in w for w in empty["why"])


@pytest.mark.parametrize("rec, go_on", [({"start_failed": "no_plan"}, True), ({"void": True}, True), ({"void": True, "harness_exception": "x"}, False), ({}, False), ({"start_failed": "x", "phases": {"H0": {}}}, False)])
def test_only_a_solve_in_which_nothing_moved_needs_no_record(rec, go_on):
    assert S.after_solve(rec)["go_on"] is go_on


def test_what_is_not_known_never_goes_on():
    assert not S.after_solve({"ops": ["carry"], "phases": {}})["go_on"]
    r = solve()
    del r["phases"]["C2_carry#2"]
    assert words(r) == [S.CLEAN, S.UNCLEAR]
    r = solve()
    del r["phases"]["Z_9"]["unsupported_steps"]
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
