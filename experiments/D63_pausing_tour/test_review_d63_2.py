"""Second look at the pausing tour (08bb08b1..5e64cad3): one new case for each repaired finding, and what is open. Toy only, no MuJoCo. See REVIEW_2026-12-24.md, last section."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import hashlib  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pause as P  # noqa: E402
import pausing_source as S  # noqa: E402
import proof_tour as PT  # noqa: E402
import same_tour as ST  # noqa: E402
import toy_world as W  # noqa: E402
from test_d63_fit import given, parts, run  # noqa: E402
from test_d63_pausing import PAUSING, pauser, split, tour  # noqa: E402
from test_review_d63 import full_state  # noqa: E402


def open_(what, *errors):
    return pytest.mark.xfail(strict=True, raises=(AssertionError, pytest.fail.Exception, *errors), reason=f"REVIEW_2026-12-24, second look: {what}")


@pytest.mark.parametrize("what", ["a new attribute", "the copy of the last state", "an old sample's time", "a joint limit of the model"])
def test_P1_new(tmp_path, what):
    first, rest = split("tbactybat", 5)
    there = []

    def spoil():
        arm, h = there
        {"a new attribute": lambda: setattr(h, "note", 1), "the copy of the last state": lambda: setattr(arm.sim, "_snap", {"qpos": np.zeros(3)}),
         "an old sample's time": lambda: next(iter(h.mon.samples.values()))[0].__setitem__("t", -1.0), "a joint limit of the model": lambda: setattr(arm.m, "jnt_range", np.ones(2))}[what]()
        return rest
    try:
        with pytest.raises(P.NotStill):
            tour(tmp_path, first, PAUSING, pauser(lambda *a: spoil(), full_state(there)))
    finally:
        vars(W.MODEL).pop("jnt_range", None)


def test_P2_new_the_right_plan_for_a_cube_that_was_read_wrongly_shows_both_in_the_record(tmp_path):
    """The reading is false but fits its own plan. The pause must let it through (it may not know the hidden turns); the audit has to see it."""
    hidden, *_ = parts(886000)
    _, reading, solution, second = parts(886004)
    rec, _ = run(tmp_path, hidden, given(reading, solution, second))
    e = rec["pauses"][0]
    assert e["outcome"] == P.PLAN and rec["safe_stop"] is None and not rec["state_matches_expected"] or rec["final_observed_state"] != rec["t0_observed_state"]
    assert e["reading_sha256"] == hashlib.sha256(reading).hexdigest()


@pytest.mark.parametrize("answer", [7, "plan", {"ops": []}, P.Given({"ops": [], "x": float("nan")}), P.Given(None)])
def test_P3_new_nonsense_as_an_answer_is_a_safe_stop(tmp_path, answer):
    hidden, *_ = parts()
    rec, _ = run(tmp_path, hidden, lambda m: answer)
    assert rec["pauses"][0]["outcome"] == P.MISFIT and rec["safe_stop"]["state"] == "KNOWN" and rec["ops_completed"] == len(hidden["ops"])


def test_P4_new_the_hash_in_the_record_is_that_of_the_text_that_ran():
    ho, _ = W.modules()
    a, b = S.load(ho), S.load(ho, text=PAUSING + "\n# changed\n")
    assert a.PROGRAM["sha256"] == hashlib.sha256(PAUSING.encode()).hexdigest() != b.PROGRAM["sha256"] and a.__file__.endswith("seq_tour_pausing.py")


def test_P6_new_a_changed_field_of_the_tour_is_still_found():
    old = {"retries": 0, "wall_s": 1.0, "magnets": {"force_evaluations": 5}}
    assert ST.differences(old, {}, {**old, "wall_s": 2.0, "program": {}}, {}) == [] and ST.differences(old, {}, {**old, "magnets": {"force_evaluations": 6}}, {}) == ["record magnets"]


# ---- open ------------------------------------------------------------------------------------------------------------------------------------------------------
def fake(tmp_path, monkeypatch, what):
    """proof_tour.py --go with a tour that is made up."""
    for n in ("trace", "signals"):
        np.savez(tmp_path / f"{n}.npz", a=np.zeros(2))
    sha = lambda f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest()  # noqa: E731
    (tmp_path / "plan.json").write_text(json.dumps(W.plan("tb")))
    rec = {"trial_id": "x", "seed": 1, "hold": "c1", "wall_s": 1.0, "safe_stop": None, "fault": None, "void": False, "ops_completed": 2, "plan_sha256": sha("plan.json"),
           "array_files": {n: {"file": f"{n}.npz", "sha256": sha(f"{n}.npz")} for n in ("trace", "signals")}}
    (tmp_path / "rec.json").write_text(json.dumps(rec))
    monkeypatch.setattr(S, "ENABLED", True), monkeypatch.setattr(PT, "tour", what)
    monkeypatch.setattr(sys, "argv", ["x", "--record", str(tmp_path / "rec.json"), "--plan", str(tmp_path / "plan.json"), "--go", "--out", str(tmp_path / "new")])


@open_("T1: if the proof tour is disturbed, its record is lost although the exception carries it; nothing is written", P.NotStill)
def test_T1_a_disturbed_proof_tour_leaves_a_result(tmp_path, monkeypatch):
    def tour_(*a):
        e = P.NotStill("made up")
        e.record = {"pauses": [{"detail": ["magnets.p_ref"]}]}
        raise e
    fake(tmp_path, monkeypatch, tour_)
    PT.main()
    assert "p_ref" in " ".join(f.read_text() for f in (tmp_path / "new").iterdir())


@open_("T2: a second launch with another folder would start beside the first; memory and other runs are not looked at")
def test_T2_the_proof_tour_looks_at_the_machine_before_it_starts():
    src = Path(PT.__file__).read_text(encoding="utf-8")
    assert "MemAvailable" in src and "flock" in src


@open_("T3: files that the simulation needs are not looked at without --go: robot model, its calibration and the magnets' tables are not in git")
def test_T3_the_look_without_go_names_missing_inputs():
    src = Path(PT.__file__).read_text(encoding="utf-8") + (Path(PT.__file__).parent / "RUN_CARD_PROOF_TOUR.md").read_text(encoding="utf-8")
    assert "third_party_cad" in src
