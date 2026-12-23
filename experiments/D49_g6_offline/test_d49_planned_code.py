"""Code planned in draft v3.1 §10 that needs no simulator: counts by attempt and over started trials, the stop of stage R after ten
failures, the wording, the pinned files, the seed rows. MuJoCo blocked; the FAKE executor replays D10 records; no process is crashed."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402

import pytest  # noqa: E402

import g6_exec as X  # noqa: E402
import g6_rescore as RS  # noqa: E402
import g6_verdict as V  # noqa: E402
from rubiknetic.g6 import stats  # noqa: E402
from test_d49_go import good  # noqa: E402
from test_d49_interruptions import case, fixture_list  # noqa: E402,F401  (fixtures)


def block(v):
    (b,) = v["primary"]["aggregate"]["per_stage"].values()
    return b


# ---- passes on the first attempt ------------------------------------------------------------------------------------------------
def test_a_pass_after_a_restart_counts_in_k_and_not_in_k1(case):
    a, b, _ = good(case)
    case.out = case.tmp / "run"
    case.boom = {case.tids[a]: [case.outside()]}
    while True:                                                             # one proven outside crash, then the solve is begun again
        try:
            case.run()
            break
        except Exception as e:  # noqa: BLE001
            assert type(e).__name__ == "Interrupted"
    v = case.verdict()
    p, n = block(v), len(case.tids)
    f = p["first_attempt"]
    assert v["combined_status"] == "REPORTED" and (p["k_success"], f["k1"], f["of"]) == (2, 1, n) and f["tids"] == [case.tids[b]]
    assert "item 4" in f["note"] and v["primary"]["aggregate"]["first_attempt"] == f
    assert f["interval"]["cp95_two_sided"] == list(stats.clopper_pearson(1, n)) and f["interval"]["point"] == pytest.approx(1 / n)
    (q,) = v["rescore"]["per_stage"].values()
    assert (q["k_in_scope"], q["k1_in_scope"]) == (2, 1) and q["k1_interval_in_scope"]["two_sided"] == pytest.approx(f["interval"]["cp95_two_sided"])
    assert v["rescore"]["trials"][case.tids[a]]["attempts"] == 2
    st = next(iter(v["primary"]["aggregate"]["per_stage"]))
    for change in ({"k1": 2}, {"of": n - 1}, {"tids": [case.tids[a]]}, {"interval": None}, {"interval": {**f["interval"], "point": 0.9}}):
        wrong = copy.deepcopy(v["primary"])                                 # the second scorer finds a changed count
        wrong["aggregate"]["per_stage"][st]["first_attempt"].update(change)
        wrong["aggregate"]["first_attempt"].update(change)
        c = RS.compare(wrong, v["rescore"])
        assert c["combined_status"] == "RERUN_REQUIRED" and any("k1" in d or "first_attempt" in d for d in c["disagreements"]), change


def test_k1_is_given_only_where_the_attempts_are_known_and_has_no_rate_while_a_run_is_open():
    res = [{"tid": t, "pass": p, "attempts": n, "exposures": {}, "reason_g4_table": None, "reason_first_failed_op": None}
           for t, p, n in (("a", True, 1), ("b", True, 2), ("c", False, 1))]
    a = V.aggregate(res, n_registered=4, never_started=["d"], stages=dict.fromkeys("abcd", "s"))
    f = a["per_stage"]["s"]["first_attempt"]
    assert a["status"] == "INCOMPLETE" and f["k1"] == 1 and "interval" not in f
    a = V.aggregate(res, n_registered=4, never_started=["d"], stages=dict.fromkeys("abcd", "s"), run_ended=True)
    assert (a["first_attempt"]["k1"], a["first_attempt"]["of"], a["k_success"]) == (1, 4, 2) and a["first_attempt"]["interval"]["point"] == 0.25
    two = V.aggregate(res, stages={"a": "s", "b": "r", "c": "r"})
    assert "first_attempt" not in two and [b["first_attempt"]["k1"] for b in two["per_stage"].values()] == [1, 0]          # never pooled
    for r in res:
        r.pop("attempts")
    assert "first_attempt" not in V.aggregate(res)


# ---- passes over started trials ---------------------------------------------------------------------------------------------------
def test_passes_over_started_trials_stand_beside_k_of_n_without_a_rate(case):
    a, b, _ = good(case)
    case.out = case.tmp / "run"
    c = ({0, 1, 2} - {a, b}).pop()
    order = case.doc["trials"]
    case.doc["trials"] = [order[a], order[c], order[b]]                     # the third trial never starts
    with pytest.raises(X.Interrupted):
        case.run(stop_after=2)
    v = case.verdict()
    o = block(v)["over_started"]
    assert v["combined_status"] == "INCOMPLETE" and (o["k"], o["started"], o["not_started"], o["reason"]) == (1, 2, 1, "the run is still open")
    v = case.verdict(run_stopped="compute_cap")
    p = block(v)
    o = p["over_started"]
    assert v["combined_status"] == "REPORTED" and (p["k_success"], p["n_started"]) == (1, 3)                    # k of N is not touched
    assert (o["k"], o["started"], o["not_started"], o["reason"]) == (1, 2, 1, "machine time") and "k of N is the result" in o["note"]
    assert not {"point", "interval", "rate", "share"} & set(o) and v["primary"]["aggregate"]["over_started"] == o
    (q,) = v["rescore"]["per_stage"].values()
    assert q["started"] == 2
    st = next(iter(v["primary"]["aggregate"]["per_stage"]))
    for change in ({"k": 2}, {"started": 1}, {"not_started": 0}):
        wrong = copy.deepcopy(v["primary"])
        wrong["aggregate"]["per_stage"][st]["over_started"].update(change)
        wrong["aggregate"]["over_started"].update(change)
        c2 = RS.compare(wrong, v["rescore"])
        assert c2["combined_status"] == "RERUN_REQUIRED" and any("over_started" in d for d in c2["disagreements"]), change
