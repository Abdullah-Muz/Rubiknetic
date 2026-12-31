"""The builder of the practice lists with cameras. Scrambles are made here for TEST seeds only (180020 and so on, draws 880xxx); for the seeds of the plan only previews. No MuJoCo, no picture."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import d53_common as C  # noqa: E402
import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_list_check as K  # noqa: E402
import g6_practice_camera_list as PL  # noqa: E402
import s1_trial_list as TL  # noqa: E402

SHA = "a" * 40
G4 = (f"| P-900 | **G4 signed off; freeze commit {SHA}.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), with the limitations of the G4 report "
      "| **APPROVED (USER DECISION 2027-01-01)** |")
TEST = {"S1": ((180020, 180021, 180022), PL.SHORT, "S1P2"), "P": ((180030, 180031, 180032), PL.SHORT, "P"), "L": ((180020,), PL.LONG, "L"), "MC": ((180040,), PL.SHORT, "MC")}


def log(words: str, last="**APPROVED (USER DECISION 2027-01-02)**", *more) -> list:
    return [("log", "\n".join([G4, f"| P-950 | **G6: the practice solves with the {words} may run** | {last} |", *more]) + "\n")]


def words(step, seeds=None, name=None):
    return PL.row_words(step, list(seeds or TEST[step][0]), name or TEST[step][2])


@pytest.fixture
def ready(monkeypatch):
    """Everything is there, and the seeds are test seeds."""
    monkeypatch.setattr(PL, "STEPS", TEST)
    monkeypatch.setattr(TL, "CAPS_H", {TEST["S1"][0]: 60.0, TEST["P"][0]: 20.0})
    monkeypatch.setattr(TL, "registry_problems", lambda seeds, allowed=(): [])
    monkeypatch.setattr(GO, "PLANNED", {k: True for k in GO.PLANNED})
    monkeypatch.setattr(G5, "missing", lambda: [])


def make(step, **k):
    k.setdefault("texts", log(words(step, [k["repeat"]] if k.get("repeat") else None, k.get("exp"))))
    return PL.build(step, decision="P-950", **k)


# ---- the lists --------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("step, n, cap, mark", [("S1", 3, 60.0, 19.0), ("P", 3, 20.0, 19.0), ("MC", 1, 25.0, 19.0)])
def test_a_list_holds_draws_and_scrambles_and_nothing_that_follows_from_a_reading(ready, step, n, cap, mark):
    doc, rep = make(step)
    assert rep["missing"] == [] and doc["start_source"] == "camera" and doc["mode"] == "smoke" and doc["compile_summaries"] == [] == doc["skipped_draws"] and "planner_data_sha256" not in doc
    assert (doc["config"]["compute_cap_h"], doc["config"]["per_solve_wall_cap_h"], doc["config"]["workers"], doc["config"]["interruption_rule"], doc["config"]["pose_log"]) == (cap, mark, 1, "v3.1", True)
    assert [t["seed"] for t in doc["trials"]] == list(TEST[step][0]) and len(doc["trials"]) == n
    for t in doc["trials"]:
        assert all(t[f] is None for f in CS.AFTER_READING) and t["scored"] is False and t["hold"] == "c1" and t["r"] == 0 and t["draw_seed"] == t["seed"] + 700000
        x = t["scramble"]["cubie"]                                                             # worked out again by the independent check of the registered lists
        assert t["scramble"]["moves"] == K.draw_moves(t["draw_seed"]) and K.turn(K.HOME, t["scramble"]["moves"]) == (list(x["cp"]), list(x["co"]), list(x["ep"]), list(x["eo"])) != K.HOME
        assert GO.length_class(t) == "short"
    assert CR.list_problems(doc) == [] and rep["registered_list_sha256"] == GI.registered_list_sha256(doc)
    assert make(step)[0] == doc                                                                # the same inputs, the same list


def test_the_long_solve_is_a_random_state(ready, monkeypatch):
    monkeypatch.setattr(TL, "CAPS_H", {TEST["L"][0]: 60.0})
    doc, _ = make("L")
    (t,) = doc["trials"]
    x = t["scramble"]["cubie"]
    assert (doc["config"]["compute_cap_h"], doc["config"]["per_solve_wall_cap_h"]) == (60.0, 37.0) and GO.length_class(t) == "long"
    assert K.draw_state(t["draw_seed"]) == (list(x["cp"]), list(x["co"]), list(x["ep"]), list(x["eo"])) == K.turn(K.HOME, t["scramble"]["moves"])


def test_a_list_passes_the_runner_but_not_the_start_today(ready, monkeypatch):
    doc, _ = make("P")
    d, info = X.load_g6_trials(doc)
    assert len(info["blocks"]) == 3 and d["plan_hashes"] == {}
    monkeypatch.undo()                                                                         # the real state of the code
    from rubiknetic.g6 import seq_tour_adapter as STA
    assert any("cannot read a cube" in p for p in CR.start_problems(doc, STA.SeqTourG6Executor))


def test_repeats_of_s1(ready):
    a, _ = make("S1")
    b, rep = make("S1", repeat=180021, exp="S1P2_again")
    c, _ = make("S1", repeat=180021, exp="S1P2_nolog", pose_log=False)
    first = next(t for t in a["trials"] if t["seed"] == 180021)
    for d, log_on in ((b, True), (c, False)):
        (t,) = d["trials"]
        assert {k: v for k, v in t.items() if k not in ("exp", "tid")} == {k: v for k, v in first.items() if k not in ("exp", "tid")} and t["exp"] != first["exp"] and d["config"]["pose_log"] is log_on
    assert rep["repeat_of"] == 180021 and len({GI.registered_list_sha256(d) for d in (a, b, c)}) == 3


@pytest.mark.parametrize("step, k, why", [
    ("P", {"repeat": 180030, "exp": "X"}, "only one of the solves of S1"), ("S1", {"repeat": 180030, "exp": "X"}, "only one of the solves of S1"), ("S1", {"repeat": 180020}, "name of its own"),
    ("S1", {"repeat": 180020, "exp": "S1P2"}, "belongs to another list"), ("S1", {"exp": "P"}, "belongs to another list"), ("S1", {"exp": "a b"}, "letters, digits"), ("S1", {"exp": "../x"}, "letters, digits"),
    ("S1", {"exp": "X", "pose_log": False}, "only one repeat of S1"), ("MC", {"pose_log": False}, "name of its own")])
def test_nothing_else_can_be_chosen(ready, step, k, why):
    doc, rep = PL.build(step, decision="P-950", texts=log(words(step)), **k)
    assert doc is None and any(why in m for m in rep["missing"]), rep["missing"]


# ---- what must be there first ---------------------------------------------------------------------------------------------------------------------------------
def test_every_missing_thing_is_named_and_no_scramble_is_made(ready, monkeypatch):
    monkeypatch.setattr(PL.PIPE, "make_scramble", lambda *a: pytest.fail("a scramble was made"))
    for change, why in (((GO, "PLANNED", {"something": False}), "planned code is not finished: something"), ((G5, "missing", lambda: ["read_view: x"]), "camera route: read_view"),
                        ((C, "signed_off", lambda texts, gate: False), "G4 is not signed off")):
        with monkeypatch.context() as m:
            m.setattr(*change)
            doc, rep = make("S1")
            assert doc is None and any(why in x for x in rep["missing"]), rep["missing"]
    assert make("S1", preview=True)[0] is None


@pytest.mark.parametrize("texts", [
    [("log", G4 + "\n")], log(words("P")), log(words("S1", (180020, 180021))), log(words("S1") + " and 52003"), log(words("S1"), "**APPROVED (USER STANDING APPROVAL, P-214)**"),
    log(words("S1"), "**REFUSED**"), log(words("S1"), "open"), log(words("S1"), "**APPROVED (USER DECISION 2027-01-02)**", "| P-950 | again | x |")],
    ids=["no row", "another step", "a seed missing", "a seed more", "standing approval", "refused", "open", "number twice"])
def test_the_users_row_must_name_exactly_these_seeds(ready, texts):
    doc, rep = PL.build("S1", decision="P-950", texts=texts)
    assert doc is None and rep["missing"]


def test_one_yes_is_one_list(ready):
    """Review L1: the row for S1 must not allow the same seeds again under another name."""
    row = log(words("S1"))
    assert PL.build("S1", decision="P-950", texts=row)[0] is not None
    doc, rep = PL.build("S1", decision="P-950", texts=row, exp="S1again")
    assert doc is None and "list S1again" in rep["missing"][-1]
    for t in (words("S1") + "x", words("S1") + "-2", words("S1") + " and list S1again", TL.SEED_WORDS.format("180020, 180021, 180022"), words("S1").replace("list S1P2", "list P")):
        assert PL.build("S1", decision="P-950", texts=log(t))[0] is None, t


def test_a_machine_check_needs_its_own_words(ready):
    assert PL.build("MC", decision="P-950", texts=log(TL.SEED_WORDS.format("180040") + ", list MC"))[0] is None and make("MC")[0] is not None
    assert PL.build("S1", decision=None, texts=log(words("S1")))[0] is None


def test_the_preparation_list_can_be_announced_but_not_with_the_code_of_today(ready, monkeypatch, tmp_path):
    doc, _ = make("P")
    monkeypatch.setattr(GO, "code_hash", lambda: "c"), monkeypatch.setattr(GO, "exact_code", lambda: "c")
    GO.announce(tmp_path / "a.jsonl", doc, "2027-01-02T00:00:00")
    assert GI.read_registry(tmp_path / "a.jsonl")[-1]["list_sha256"] == GI.registered_list_sha256(doc)
    monkeypatch.setattr(GO, "PLANNED", {"camera route": False})
    with pytest.raises(GO.Refused, match="planned changes of the code are missing"):
        GO.announce(tmp_path / "b.jsonl", doc, "2027-01-02T00:00:00")


# ---- the seeds of the plan, without a scramble ---------------------------------------------------------------------------------------------------------------------
def test_the_steps_are_those_of_the_draft_and_of_the_other_builder():
    assert sorted(s for k in ("S1", "P", "L") for s in PL.STEPS[k][0]) == sorted(TL.PREP_SEEDS) and PL.STEPS["MC"][0] == TL.MACHINE_CHECK_SEEDS
    draft = (C.D49 / "PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md").read_text(encoding="utf-8")
    for w in ("seeds 52000-52002", "seeds 52100-52102", "seed 52003", "**seed 52010**"):
        assert w in draft
    assert [PL.STEPS[k][1] for k in ("S1", "P", "L", "MC")] == [PL.SHORT, PL.SHORT, PL.LONG, PL.SHORT] and PL.rule_of(PL.SHORT)["length"] == 10
    doc = PL.__doc__
    for step, (seeds, kind, _) in PL.STEPS.items():                                            # the table of the program's text
        limits, p = TL.config_for(list(seeds), {kind}, machine_check=step == "MC")
        assert p == [] and re.search(rf"^\| {step} \| .*{seeds[0]}.* \| {limits['compute_cap_h']:g} h, {limits['per_solve_wall_cap_h']:g} h \|$", doc, re.M)


@pytest.mark.parametrize("step", PL.STEPS)
def test_the_plans_own_seeds_give_a_preview_only(monkeypatch, capsys, step, tmp_path):
    monkeypatch.setattr(PL.PIPE, "make_scramble", lambda *a: pytest.fail("a scramble of the plan was made"))
    monkeypatch.setattr(C, "decision_log_texts", lambda: [("log", "")])
    assert PL.main(["--step", step]) == 2                                                      # today: much is missing
    text = capsys.readouterr().out
    assert "no scramble is shown" in text and "planned code is not finished" in text and "camera route" in text and "G4 is not signed off" in text and "--seed-decision" in text
    assert PL.main(["--step", step, "--out", str(tmp_path / "x.json"), "--seed-decision", "P-1"]) == 2 and not (tmp_path / "x.json").exists()


def test_the_cap_of_p_is_named_as_too_small_for_a_slow_machine():
    assert PL.warnings(PL.SHORT, 3, 60.0) == [] == PL.warnings(PL.LONG, 1, 60.0) == PL.warnings(PL.SHORT, 1, 25.0)
    (w,) = PL.warnings(PL.SHORT, 3, 20.0)
    assert "choice R" in w and "no margin" in w and "Choice R" in (C.D49 / "G6_OPEN_CHOICES_LISTS_2026-12-24.md").read_text(encoding="utf-8")


def test_the_command_writes_once(ready, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(C, "decision_log_texts", lambda: log(words("P")))
    out = tmp_path / "p.json"
    args = ["--step", "P", "--seed-decision", "P-950", "--out", str(out)]
    assert PL.main(args) == 0 and "choice R" in capsys.readouterr().out
    doc, reg = json.loads(out.read_text()), json.loads((tmp_path / "p_registration.json").read_text())
    assert reg["registered_list_sha256"] == GI.registered_list_sha256(doc) and reg["trials_file_sha256"] == C.sha256_file(out) and reg["seed_decision"] == "P-950"
    assert "scramble" not in json.dumps(reg)
    before = copy.deepcopy(doc)
    assert PL.main(args) == 2 and "never overwritten" in capsys.readouterr().err and json.loads(out.read_text()) == before
    out.unlink()
    assert PL.main(args) == 2                                                                  # the registration alone is enough to refuse


def test_no_pinned_file_uses_it_and_it_uses_nothing_of_a_simulator():
    assert not any("g6_practice_camera_list" in f for f in GO.solve_files())
    src = Path(PL.__file__).read_text(encoding="utf-8")
    assert "import mujoco" not in src and "sys.modules" not in src
