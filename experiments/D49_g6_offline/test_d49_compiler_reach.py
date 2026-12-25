"""No program may be missing on the compiler's list, by name or by path (P-250: the first short real start was lost to one that is loaded by path and never entered among the modules).
Neither MuJoCo nor the planner is loaded: the walk reads text, the rehearsal has stand-ins for both."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_compiler_reach as RE  # noqa: E402
import g6_compiler_start as CS  # noqa: E402
import g6_guard as G  # noqa: E402

BARRIERS = pytest.mark.skipif(bool(G.barriers_missing()), reason="this machine does not give the barriers")
CHECKOUT = Path("/mnt/c/dev/Rubiknetic")
MODEL = pytest.mark.skipif(not (CHECKOUT / f"{CS.MODEL}.xml").is_file(), reason="the robot model is not on this machine")
E1 = "experiments/E1_scored/run.py"


@pytest.fixture(scope="module")
def walk():
    return RE.Walk()


def the_list() -> dict:
    return json.loads(CS.LIST.read_text(encoding="utf-8"))


# ---- the real list ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_source_reaches_nothing_that_is_missing(walk):
    d = the_list()
    assert CS.reach_problems(d, walk) == []
    before = {**d, "files": {f: h for f, h in d["files"].items() if f != E1}}                          # the list of the first try
    assert CS.reach_problems(before, walk) == [f"{E1} is reached from experiments/E4_scored_m4/run.py, _load_e1_runner, and is not on the list"]


def test_every_program_that_is_taken_away_is_missed(walk):
    d = the_list()
    programs = [f for f in d["files"] if f.endswith(".py") and f != RE.START and f not in RE.NOT_NEEDED]
    assert len(programs) == 44
    for f in [*programs, *CS.DATA]:
        found = CS.reach_problems({**d, "files": {g: h for g, h in d["files"].items() if g != f}}, walk)
        assert any(x.startswith(f"{f} is reached from") for x in found), f


def test_every_explanation_is_needed_and_says_something(walk):
    r = RE.differences(set(the_list()["files"]), walk)
    assert r["unused"] == [] and set(r["not reached"]) == set(RE.NOT_NEEDED) and all(len(v) > 30 for v in [*RE.EXPLAINED.values(), *RE.NOT_NEEDED.values()])
    one = next(iter(RE.EXPLAINED))
    r = RE.differences(set(the_list()["files"]), walk, {k: v for k, v in RE.EXPLAINED.items() if k != one})
    assert any(one in places for places in r["missing"].values())            # without its explanation a place is a missing file again
    assert walk.library - {"mujoco", "numpy", "scipy"} and not [n for n in walk.library if n.partition(".")[0] not in (*sys.stdlib_module_names, *RE.PACKAGES)]


def test_the_model_files_named_in_the_source_are_those_of_the_list(walk):
    used = {f for f, places in walk.model.items() if any(p[0] in the_list()["files"] and p not in RE.EXPLAINED for p in places)}
    assert used == {f"{CS.MODEL}.xml"}


# ---- the walk itself, on a small project ---------------------------------------------------------------------------------------------------------------------------------------------
FILES = {
    "a/start.py": "import sys\nfrom pathlib import Path\nHERE = Path(__file__).resolve().parent\nREPO = HERE.parents[0]\nsys.path.insert(0, str(REPO / 'b'))\nimport named\nNAMES = ['c/only_named.py']\n"
                  "def prepare():\n    return named.go()\ndef never():\n    import not_wanted\nif __name__ == '__main__':\n    import only_on_the_command_line\n",
    "b/named.py": "import importlib.util\nfrom pathlib import Path\nREPO = Path(__file__).resolve().parents[1]\nT = REPO / 'c' / 'table.json'\ndef _exec(name, path):\n    spec = importlib.util.spec_from_file_location(name, path)\n"
                  "    mod = importlib.util.module_from_spec(spec)\n    spec.loader.exec_module(mod)\n    return mod\nX = _exec('x', REPO / 'c/by_path.py')\ndef go():\n    import late\n    T.read_text()\n    return X\n",
    "b/late.py": "import runpy\nfrom pathlib import Path\nrunpy.run_path(str(Path(__file__).parent.parent / 'c' / 'by_runpy.py'))\n",
    "b/not_wanted.py": "", "b/only_on_the_command_line.py": "", "c/by_path.py": "V = 1\n", "c/by_runpy.py": "", "c/only_named.py": "", "c/table.json": "{}"}


def small(d: Path, **more) -> RE.Walk:
    for n, text in {**FILES, **{k.replace("__", "/") + ".py": v for k, v in more.items()}}.items():
        (d / n).parent.mkdir(exist_ok=True)
        (d / n).write_text(text)
    return RE.Walk(d, "a/start.py", ("a",))


def test_the_walk_follows_names_and_paths_and_not_mere_lists_of_names(tmp_path):
    w = small(tmp_path)
    assert set(w.programs) == {"a/start.py", "b/named.py", "b/late.py", "c/by_path.py", "c/by_runpy.py"} and set(w.data) == {"c/table.json"} and w.open == {}
    listed = {"a/start.py", "b/named.py", "b/late.py", "c/by_runpy.py", "c/table.json"}
    missing = RE.differences(listed, w, {})["missing"]
    assert set(missing) == {"c/by_path.py"} and set(missing["c/by_path.py"]) == {("b/named.py", "top level"), ("b/named.py", "constant X")}
    w = small(tmp_path, b__named=FILES["b/named.py"].replace("return X", "return 1"))             # loaded at import, and its name is never used again: still loaded
    assert "c/by_path.py" in w.programs


@pytest.mark.parametrize("text, says", [
    ("import importlib.util\nfrom pathlib import Path\ndef make():\n    return Path('x')\nS = importlib.util.spec_from_file_location('n', make())\n", "a loader whose program is not known"),
    ("import os\nexec(open(os.environ['P']).read())\n", "a loader whose program is not known"),
    ("from pathlib import Path\nL = [p for p in Path(__file__).parent.glob('*.json')]\n", "a search for files"),
    ("import nowhere_to_be_found\n", "no such file on the paths"),
    ("import os\nfrom pathlib import Path\nP = (Path(__file__).parent / os.environ['N']).read_text()\n", "a reading whose file is not known"),
    ("import os\nfrom pathlib import Path\ndef f(p):\n    return p\nP = f(Path(__file__).parent / os.environ['N'])\n", "a path that is put together at run time")])
def test_what_the_walk_cannot_work_out_is_an_open_question(tmp_path, text, says):
    w = small(tmp_path, c__by_path=text)
    assert says in w.open.values() and all(k[0] == "c/by_path.py" for k in w.open)
    assert RE.differences(set(w.programs) | set(w.data), w, {})["open"]


# ---- the rehearsal ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
@BARRIERS
@MODEL
def test_the_rehearsal_loads_every_program_and_opens_every_mesh_and_names_what_is_missing():
    d = the_list()
    files = CS.places(d, CHECKOUT)
    bad, r = CS.rehearse(d, files)
    assert bad == [] and r["meshes"] == 32 and E1 in r["programs"] and set(CS.LATE) - set(RE.NOT_NEEDED) <= set(r["programs"])
    for f in (E1, "experiments/D11_rest_slip_count/d11_analyze.py", "experiments/D33_edge_precheck/precheck.py", CS.DATA[1], CS.DATA[2]):                     # by path; by path from a program loaded by path; late; tables
        bad, _ = CS.rehearse(d, {n: v for n, v in files.items() if n != f})
        assert len(bad) == 1 and Path(f).stem in bad[0], f
    mesh = next(n for n in files if n.endswith(".stl") or n.endswith(".obj"))
    assert CS.rehearse(d, {n: v for n, v in files.items() if n != mesh})[0] == ["rehearsal: 1 of 32 meshes cannot be opened"]                                     # without its name


def test_a_model_file_that_lies_in_two_folders_goes_where_the_model_looks(tmp_path):
    """Found by the rehearsal: three of 34 files lay at the other place."""
    xml = tmp_path / f"{CS.MODEL}.xml"
    xml.parent.mkdir(parents=True)
    xml.write_text('<mujoco><compiler meshdir=".."/><asset><mesh name="a" file="z/mesh.stl"/></asset></mujoco>')
    xml.with_name(f"{Path(CS.MODEL).name}_gripper_calibration.json").write_text("{}")
    for folder in ("a", "z"):                                                 # the same content twice; "a" comes first
        (tmp_path / "third_party_cad/robot" / folder).mkdir()
        (tmp_path / "third_party_cad/robot" / folder / "mesh.stl").write_text("same")
    d = {"files": {}, "private": [{"name": f"private_{i}", "sha256": G.sha256(f)} for i, f in enumerate(CS.model_files(tmp_path))]}
    assert set(CS.places(d, tmp_path)) == {f"{CS.MODEL}.xml", f"{CS.MODEL}_gripper_calibration.json", "third_party_cad/robot/z/mesh.stl"}
    with pytest.raises(ValueError, match="other files than the list"):
        CS.places({**d, "private": [*d["private"], d["private"][0]]}, tmp_path)


@pytest.mark.parametrize("which", ["source", "rehearsal"])
def test_a_start_does_not_begin_if_something_is_missing(tmp_path, monkeypatch, capsys, which):
    monkeypatch.setattr(CS, "busy", lambda: None)
    monkeypatch.setattr(CS, "program", lambda d, model: G.Program("x", {}))
    monkeypatch.setattr(CS, "reach_problems", lambda d: ["x.py is reached"] if which == "source" else [])
    monkeypatch.setattr(CS, "rehearse", lambda d, files: (["rehearsal: y.py"], {}))
    monkeypatch.setattr(CS.GU, "call", lambda *a: pytest.fail("the start was made"))
    out = tmp_path / "result.json"
    assert CS.main(["--model", str(tmp_path), "--start", "--result", str(out)]) == CS.REFUSED and not out.exists()
    assert ("x.py is reached" if which == "source" else "rehearsal: y.py") in capsys.readouterr().out
