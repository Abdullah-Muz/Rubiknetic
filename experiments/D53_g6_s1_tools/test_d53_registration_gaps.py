"""The registration step stops on plans that touch, come too near, or were not measured (second look c76195b1, G6 and G7). The gaps and the plans are real ones: two plans of round 3, measured with
``gap_check.py --counted``. No MuJoCo."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402

import pytest  # noqa: E402

import d53_common as C  # noqa: E402
import g6_compile as G  # noqa: E402
import g6_registered_list as RL  # noqa: E402

GAP = RL.GAP
REAL = json.loads((C.D49 / "results/gap_check_counted_example_2026-12-24.json").read_text())
PLANS = C.REPO / "experiments/D28_g4_planner/results/compiled/pilot_r3"
SEEDS = (528163, 528164)


@pytest.fixture
def reg(tmp_path):
    """(gaps as a dict, trials, summary file, a call of the step)"""
    trials = []
    for s in SEEDS:
        raw = (PLANS / f"seq_{s}.json").read_bytes()
        (tmp_path / f"seq_{s}.json").write_bytes(raw)
        trials.append({"tid": f"t_{s}", "plan": f"seq_{s}.json", "plan_sha256": C.sha256_bytes(raw), "solution": json.loads(raw)["meta"]["moves"]})
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"meta": {"commit": "a" * 40}, "plan_files_sha256": {t["plan"]: t["plan_sha256"] for t in trials}}))
    d = copy.deepcopy(REAL)
    d["known"] = GAP.origin([summary])

    def step(gaps, trials=trials):
        f = tmp_path / "gaps.json"
        f.write_text(gaps if isinstance(gaps, str) else json.dumps(gaps))
        return RL.gap_problems(f, trials, summary, "c1", tmp_path)
    return d, trials, summary, step


def row(d, seed=528164, path="transit", hold="c1"):
    return next(r for r in d["plans"][f"seq_{seed}"]["rows"] if r["path"] == path and r["hold"] == hold)


def test_two_real_plans_pass_and_the_place_below_a_limit_is_named(reg):
    d, _, _, step = reg
    p, below = step(d)
    assert p == [] and len(below) == 1 and "t_528163: operation 26, transit, 10.3 mm (limit 15)" in below[0]


def test_touching_near_and_not_measured_stop_the_registration(reg):
    d, trials, _, step = reg
    for value, word in ((-0.5, "TOUCHES"), (0.0, "TOUCHES"), (1.0, "NEAR"), (float("nan"), "")):
        x = copy.deepcopy(d)
        row(x)["real_mm"]["arm_arm"] = value                                 # the word in the file still says OK: the rows count
        p, _ = step(x)
        assert p and "t_528164" in p[0] and word in p[0], (value, p)
    x = copy.deepcopy(d)
    x["plans"]["seq_528164"]["rows"].remove(row(x))
    assert "NOT_MEASURED" in step(x)[0][0] and "is missing" in step(x)[0][0]
    del x["plans"]["seq_528164"]
    assert "its plan is not in" in step(x)[0][0]
    x = copy.deepcopy(d)
    x["plans"]["seq_528164"].update(state="NOT_MEASURED", not_measured=["the joints are 3 mm away"])
    assert "3 mm away" in step(x)[0][0]
    x = copy.deepcopy(d)
    x["plans"]["seq_528163"]["state"] = "OK"                                 # a word that its rows do not give
    assert "its own rows give BELOW" in step(x)[0][0]


def test_a_plan_changed_after_it_was_measured_is_not_measured(reg, tmp_path):
    d, trials, _, step = reg
    t = copy.deepcopy(trials)
    p = json.loads((tmp_path / t[1]["plan"]).read_bytes())
    p["ops"] = p["ops"][:-1]
    (tmp_path / t[1]["plan"]).write_text(json.dumps(p))
    t[1]["plan_sha256"] = C.sha256_file(tmp_path / t[1]["plan"])
    assert "its plan is not in" in step(d, t)[0][0]
    d["plans"]["seq_528164"]["sha256"] = t[1]["plan_sha256"]                 # even if the file is made to name it
    assert "NOT_MEASURED" in step(d, t)[0][0]
    t = copy.deepcopy(trials)
    t[0]["solution"] = "R U"
    assert "another cube" in step(d, t)[0][0]


@pytest.mark.parametrize("change, says", [
    (lambda d: d.update(counted=False), "--counted"), (lambda d: d.update(complete=False), "not finished"), (lambda d: d.update(hold="straddle"), "hold c1"),
    (lambda d: d["tools"].update(clearance_report="0" * 64), "other measuring programs"), (lambda d: d.update(check_of_the_check={}), "check of the check"), (lambda d: d.update(known=[]), "names no commit"),
    (lambda d: d["known"][0].update(commit=None), "names no commit"), (lambda d: d["known"][0].update(sha256="0" * 64), "not this compile summary"), (lambda d: d.pop("plans"), "cannot be used")])
def test_a_result_that_cannot_be_trusted_stops_it(reg, change, says):
    d, _, _, step = reg
    change(d)
    assert any(says in p for p in step(d)[0]), step(d)[0]


def test_no_file_no_registration(reg, tmp_path):
    _, trials, summary, step = reg
    assert "cannot be used" in step("{")[0][0] and "cannot be used" in RL.gap_problems(tmp_path / "nowhere.json", trials, summary, "c1", tmp_path)[0][0]
    assert "--gaps" in RL.paper_trials("S", {}, "c1", {}, tmp_path, {"specs": [1], "summary": 1, "plans": 1})[2][0]


# ---- the list names turns and commit ------------------------------------------------------------------------------------------------------------------------------
def test_a_list_for_plans_that_count_names_turns_and_commit(tmp_path):
    f = PLANS / "seq_528164.json"
    raw, sha = f.read_bytes(), C.sha256_file(f)
    moves = json.loads(raw)["meta"]["moves"]

    def says(text):
        x = tmp_path / "list"
        x.write_text(text if isinstance(text, str) else json.dumps(text))
        k = GAP.known_plans([x])
        return GAP.meant(f, raw, json.loads(raw), k) + GAP.not_tied(f.name, k, GAP.origin([x]))
    good = {"commit": "a" * 40, "plans": [{"file": f.name, "sha256": sha, "moves": moves}]}
    assert says(good) == [] == says({"commit": "a" * 40 + "+smoke", "trials": [{"plan": f"x/{f.name}", "plan_sha256": sha, "sequence": moves}]})
    assert says(f"{sha}  {f.name}\n") == ["the list does not name the turns of this cube", "the list does not name the commit it was made at"]
    for c in (None, "", "a" * 39, "a" * 40 + "+changed", "unknown"):
        assert says({**good, "commit": c}) == ["the list does not name the commit it was made at"], c
    assert "another cube" in says({"commit": "a" * 40, "plans": [{"file": f.name, "sha256": sha, "moves": moves + " U"}]})[0]
    assert REAL["counted"] and REAL["known"][0]["commit"] == "49cac47f43b0bf17423104613ed25dc45f607c4a" and len(REAL["known"][0]["sha256"]) == 64


def test_every_list_must_name_something_and_two_lists_must_agree(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    one = {"commit": "a" * 40, "plans": [{"file": "seq_1.json", "sha256": "1" * 64, "moves": "R"}]}
    a.write_text(json.dumps(one))
    b.write_text("{}")
    with pytest.raises(ValueError, match="names no plan"):                   # also when it is the second one (found while this was written: it was passed over)
        GAP.known_plans([a, b])
    b.write_text(json.dumps({**one, "plans": [{**one["plans"][0], "moves": "U"}]}))
    with pytest.raises(ValueError, match="two different cubes"):
        GAP.known_plans([a, b])
    b.write_text("1" * 64 + "  seq_1.json\n")                                # a list without turns takes nothing away from the other
    for files in ([a, b], [b, a]):
        k = GAP.known_plans(files)
        assert k["seq_1.json"]["moves"] == "R" and GAP.not_tied("seq_1.json", k, GAP.origin(files)) == []


def test_the_list_is_made_at_a_clean_commit_only(tmp_path):
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731
    f, out = tmp_path / "seq_1.json", tmp_path.parent / f"{tmp_path.name}_list.json"
    f.write_bytes((PLANS / "seq_528164.json").read_bytes())
    with pytest.raises(ValueError, match="which commit"):
        GAP.make_list([f], out)
    (tmp_path / "code.py").write_text("1")
    git("init", "-q"), git("add", "code.py"), git("commit", "-qm", "x")
    d = GAP.make_list([f], out)
    assert d == json.loads(out.read_text()) and d["commit"] == git("rev-parse", "HEAD") == G.commit_now(tmp_path) and d["plans"][0]["sha256"] == C.sha256_file(f)
    assert GAP.not_tied("seq_1.json", GAP.known_plans([out]), GAP.origin([out])) == []
    (tmp_path / "code.py").write_text("2")
    assert G.commit_now(tmp_path).endswith("+changed") and G.commit_now(tmp_path / "nowhere") == "unknown"
    with pytest.raises(ValueError, match="belong to no commit"):
        GAP.make_list([f], tmp_path.parent / f"{tmp_path.name}_2.json")
