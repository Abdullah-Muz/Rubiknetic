"""Tests of practice_round.py: on a made-up repository, and on G4's real freeze (read-only git; no MuJoCo)."""
from __future__ import annotations

import json
import shutil

import d53_common as C
import d53_testutil as U
import practice_round as PR
import pytest

from rubiknetic.g6 import g4_freeze as G4F

FREEZE = "caa08d32bbc847d142f4116644d160e6597dde91"                          # P-312


@pytest.fixture
def repo(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git not on PATH")
    return U.freeze_repo(tmp_path / "r")


def ask(r, env=None, files=None, commit=None):
    return PR.problems(r["git"], commit or r["freeze"], {**U.ROUND_ENV, **(env or {})}, {**U.ROUND_FILES, "plans/mine.json": "7" * 64, **(files or {})}, {"plans/mine.json"})


def test_the_same_robot_passes_and_every_difference_has_its_name(repo):
    assert ask(repo) == []
    assert ask(repo, {"cpu": "a third one"}) == []                                                 # the processor is not compared: G4 does not do it between round and scored run either
    got = ask(repo, {"python": "3.99"}, {"robot/model.xml": "0" * 64, "robot/more.stl": "5" * 64})
    assert got == ["python is 3.99 here, G4's practice round 4 flew with fake", "robot file is not the one of G4's practice round 4: robot/model.xml", "robot file that G4's practice round 4 did not have: robot/more.stl"]
    assert PR.problems(repo["git"], repo["freeze"], U.ROUND_ENV, {}, set()) == [f"robot file of G4's practice round 4 is missing: {k}" for k in sorted(U.ROUND_FILES)]


def recommit(r, rel, text):
    U.write(r["root"], rel, text)
    U.git(r["root"], "add", "-A")
    U.git(r["root"], "commit", "-q", "-m", "another freeze")
    return U.git(r["root"], "rev-parse", "HEAD")


@pytest.mark.parametrize("change", ["no manifest", "no json", "another list", "another version", "no trials", "no constants", "no commit"])
def test_what_cannot_be_read_or_does_not_fit_the_freeze_is_a_refusal(repo, change):
    m = json.loads(json.dumps(U.ROUND_MANIFEST))
    if change == "another list":
        m["artifacts"]["robot/model.xml"] = "8" * 64
    elif change == "another version":
        m["environment"]["numpy"] = "0"
    elif change == "no trials":
        del m["trials"]
    c = {"no commit": lambda: "f" * 40, "no constants": lambda: recommit(repo, PR.RUN, "FROZEN_PATHS = ['a']\n"), "no json": lambda: recommit(repo, PR.MANIFEST, "{"),
         "no manifest": lambda: (U.git(repo["root"], "rm", "-q", PR.MANIFEST), U.git(repo["root"], "commit", "-q", "-m", "gone"), U.git(repo["root"], "rev-parse", "HEAD"))[2]}.get(change, lambda: recommit(repo, PR.MANIFEST, json.dumps(m)))()
    got = ask(repo, commit=c)
    assert len(got) == 1 and "cannot be read at the freeze" in got[0]
    assert ("is not the list of the round that the freeze names" in got[0]) is (change in ("another list", "another version"))


def test_the_list_is_read_at_the_freeze_and_not_as_it_is_today(repo):
    recommit(repo, PR.MANIFEST, "{")
    assert ask(repo) == []


def test_the_real_freeze_names_round_4_and_its_41_files():
    try:
        git, _ = C.auto_git(C.REPO)
        git("cat-file", "-e", f"{FREEZE}^{{commit}}")
    except G4F.GitError:
        pytest.skip("no git history here")
    versions, files = PR.flown_with(git, FREEZE)
    assert versions == {"mujoco": "4.0.1", "numpy": "2.5.4", "scipy": "1.18.1", "python": "3.12.3"} and len(files) == 41
    assert any(k.endswith("xarm7_g2_1305+.xml") for k in files) and not any("compiled" in k for k in files)
    assert PR.problems(git, FREEZE, versions, {**files, "plans/x.json": "0" * 64}, {"plans/x.json"}) == []
    (one,) = PR.problems(git, FREEZE, {**versions, "scipy": "1.0"}, files, set())
    assert one == "scipy is 1.0 here, G4's practice round 4 flew with 1.18.1"
    model = next(k for k in files if k.endswith("xarm7_g2_1305+.xml"))
    (one,) = PR.problems(git, FREEZE, versions, {**files, model: "0" * 64}, set())
    assert one.endswith(model)


def test_it_reckons_as_g4s_own_check_does():
    """The same difference that G4's pilot_differences finds: read from its frozen source, not imported."""
    import ast
    import hashlib
    src = (C.REPO / PR.RUN).read_text(encoding="utf-8")
    fn = next(ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "pilot_differences")
    k = PR.constants(src)
    ns = {"json": json, "_sha": lambda b: hashlib.sha256(b).hexdigest(), **k}
    exec(fn, ns)                                                                                   # noqa: S102
    man = json.loads((C.REPO / PR.MANIFEST).read_bytes())
    plans = {t["plan"] for t in man["trials"]}
    assert ns["pilot_differences"](man["environment"], man["artifacts"], plans) == [] and PR.checksum({a: h for a, h in man["artifacts"].items() if a not in plans}) == k["PILOT_SHAPES"]
