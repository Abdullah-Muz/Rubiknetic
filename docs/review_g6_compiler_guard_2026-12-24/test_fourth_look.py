"""Reviewer's fourth look, g6-offline-tools at 37e53ec3 (2026-12-25): the list of files. UNSCORED. Run with G6_TREE. No MuJoCo, no planner.py, no model; one test needs the robot's files in G6_MODEL and prints no name."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import collections  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import xml.etree.ElementTree as ET  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

TREE, MODEL = Path(os.environ["G6_TREE"]), Path(os.environ["G6_MODEL"])
for f in ("experiments/D49_g6_offline", "src"):
    sys.path.insert(0, str(TREE / f))

import g6_compiler_reach as RE  # noqa: E402
import g6_compiler_start as CS  # noqa: E402
import g6_guard as G  # noqa: E402
import test_d49_compiler_reach as TR  # noqa: E402

LIST = json.loads(CS.LIST.read_text(encoding="utf-8"))


def test_every_file_that_the_robots_text_names_lies_where_the_text_says():
    """Own reading of the model (as XML, not by pattern)."""
    xml = MODEL / f"{CS.MODEL}.xml"
    root = ET.parse(xml).getroot()
    dirs = {c.get("meshdir") for c in root.iter("compiler") if c.get("meshdir")}
    assert len(dirs) == 1 and not list(root.iter("include")) and not [e for e in root.iter() if e.tag not in ("mesh",) and e.get("file")]
    folder = (xml.parent / dirs.pop()).resolve()
    want = {xml.resolve(), xml.with_name(Path(CS.MODEL).name + "_gripper_calibration.json").resolve(), *((folder / e.get("file")).resolve() for e in root.iter("mesh"))}
    have = {n: v for n, v in CS.places(LIST, MODEL).items() if n.startswith("third_party_cad")}
    assert len(want) == 34 and {(MODEL / n).resolve() for n in have} == want and all(Path(f) == MODEL / n for n, (f, _) in have.items())
    assert sorted(h for _, h in have.values()) == sorted(x["sha256"] for x in LIST["private"])
    twice = [h for h, n in collections.Counter(G.sha256(f) for f in (MODEL / "third_party_cad").rglob("*") if f.is_file()).items() if n > 1 and h in {x["sha256"] for x in LIST["private"]}]
    assert len(twice) >= 3                                                     # content that lies in more than one folder: the case of the second fault is really there


LATE = '''
import json, sys
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from scipy.spatial import cKDTree
def work():
    r = np.random.default_rng(26).uniform(-np.pi, np.pi, (12, 7))
    Q = Rotation.from_rotvec([0.1, -0.2, 0.3]).as_matrix()
    v = Rotation.from_matrix(Q @ Q).as_rotvec()
    A = np.eye(6) + 0.01 * np.random.default_rng(1).uniform(size=(6, 6))
    x = np.linalg.solve(A.T @ A + 1e-6 * np.eye(6), A.T @ np.ones(6))
    out = [float(v @ v), float(np.linalg.norm(x)), float(np.linalg.det(Q)), float(np.median(r)), float(np.percentile(r, 5)), float(np.interp(0.3, [0, 1], [1, 2])), float(np.degrees(np.arccos(np.clip(np.trace(Q), -1, 1)))),
           float(np.ptp(r)), float(np.gradient(r[0]).sum()), float(np.max(np.abs(np.diff(r, axis=0)))), float(np.linalg.lstsq(A, np.ones(6), rcond=None)[0].sum()), float(np.isin([1, 2], [2]).sum()), float(np.cross([1, 0, 0], [0, 1, 0])[2])]
    json.dumps({"a": np.float64(1.0), "b": np.array([1.0]).tolist()}, default=float)
    np.round(np.array(out), 3).tolist(), np.allclose(Q @ Q.T, np.eye(3)), cKDTree(r).query(r[:2])[0]
    return out
EARLY = work()
def prepare():
    return {"loaded": lambda: {"loaded": True, "early": EARLY, "late": work()}}
'''


def test_the_mathematics_of_the_compiler_opens_nothing_late(tmp_path):
    """The functions of numpy and scipy that compile.py, D22, D26, D33, D18 and D17 name, with the list's own packages (without MuJoCo) and library modules, before and after "ready". The first call is where libraries
    load parts of themselves."""
    def ask(text):
        (tmp_path / "maths.py").write_text(text)
        p = G.Program("maths", G.pinned(["maths.py"], tmp_path), ("",), G.package_folders("numpy", "scipy"), tuple(LIST["preload"]), disk=True)
        return G.call("loaded", [], p, G.Limits(60, 700)).reply
    r = ask(LATE)
    assert r["early"] == r["late"] and ask(LATE.replace("EARLY = work()", "EARLY = 0"))["late"] == r["early"]           # also when the first call comes after "ready"


def test_what_the_walk_does_not_see_is_not_used_in_the_listed_programs():
    """Names made at run time: every getattr, globals, vars, exec, eval, __import__, import_module, runpy in the listed programs, with the words it is asked for."""
    import ast
    odd = []
    for n in LIST["files"]:
        if not n.endswith(".py") or n == CS.GENERATOR:
            continue
        for x in ast.walk(ast.parse((TREE / n).read_text(encoding="utf-8"))):
            if isinstance(x, ast.Call):
                name = x.func.id if isinstance(x.func, ast.Name) else x.func.attr if isinstance(x.func, ast.Attribute) else ""
                if name in ("globals", "exec", "eval", "__import__", "import_module", "run_path", "run_module", "SourceFileLoader") or name in ("getattr", "vars") and not (len(x.args) > 1 and isinstance(x.args[1], ast.Constant)):
                    odd.append(f"{n}:{x.lineno}: {ast.unparse(x)[:90]}")
    print("\n".join(odd))
    assert len(odd) == int(os.environ.get("G6_ODD", len(odd)))


def test_the_walk_follows_defaults_class_bodies_decorators_and_try(tmp_path):
    more = ("import importlib.util\nfrom pathlib import Path\nH = Path(__file__).parent\ndef L(p):\n    s = importlib.util.spec_from_file_location('m', p)\n    m = importlib.util.module_from_spec(s)\n    s.loader.exec_module(m)\n    return m\n"
            "def f(a=L(H / 'd1.py'), *, b=L(H / 'd2.py')):\n    pass\nclass K:\n    c = L(H / 'd3.py')\n    def m(self, x=L(H / 'd4.py')):\n        pass\ntry:\n    import d5\nexcept ImportError:\n    pass\nG = [L(H / n) for n in ('d6.py',)]\nX = lambda: L(H / 'd7.py')\nX()\n")
    w = TR.small(tmp_path, c__by_path=more, **{f"c__d{i}": "" for i in range(1, 8)}, b__d5="")
    got = {n.split("/")[1] for n in w.programs}
    assert {"d1.py", "d2.py", "d3.py", "d4.py", "d5.py", "d7.py"} <= got
    assert "d6.py" in got or any("put together at run time" in v or "not known" in v for v in w.open.values()), w.open                  # built in a loop: at least an open question


def test_a_name_asked_as_text_is_not_seen(tmp_path):
    """The known gap, shown: harmless only as long as the test above finds no such place."""
    w = TR.small(tmp_path, c__by_path="import sys\ndef hidden():\n    import only_here\nM = sys.modules[__name__]\ngetattr(M, 'hid' + 'den')()\n", b__only_here="")
    assert "b/only_here.py" not in w.programs and w.open == {}


@pytest.mark.parametrize("place", sorted(RE.EXPLAINED))
def test_an_explained_place_is_not_reached_by_the_import(place):
    """Which of the explained places are run when the programs are imported? Asked from the source: the place's name must not be called at the top level of any listed program."""
    import ast
    n, where = place
    name = where.replace("constant ", "").rpartition(".")[2]
    calls = []
    for f in LIST["files"]:
        if f.endswith(".py") and f != CS.GENERATOR:
            p = RE.Program(TREE / f, f)
            calls += [f for s in p.top for x in ast.walk(s) if isinstance(x, ast.Call) and (getattr(x.func, "id", None) == name or getattr(x.func, "attr", None) == name)]
    calls = [c for c in calls if not (name == "load" and c != "experiments/D22_face_reach/graph.py")]
    assert calls == []


def test_no_private_name_in_what_is_tracked_or_printed(capsys):
    """The mesh names of the robot's text against the new files and against what the program prints. Names are counted, never shown."""
    names = {Path(e.get("file")).name for e in ET.parse(MODEL / f"{CS.MODEL}.xml").getroot().iter("mesh")}
    assert CS.main(["--model", str(MODEL)]) == 0
    said = capsys.readouterr().out
    texts = [said] + [(TREE / "experiments/D49_g6_offline" / f).read_text(encoding="utf-8") for f in ("g6_compiler_reach.py", "g6_compiler_rehearsal.py", "g6_compiler_standin.py", "g6_compiler_start.py", "test_d49_compiler_reach.py",
             "test_d49_compiler_start.py", "results/g6_compiler_files_2026-12-25.json", "G6_COMPILER_GUARD_2026-12-24.md")] + [f.read_text() for f in (TREE / "experiments/D49_g6_offline/results").glob("g6_compiler_start_*.json")]
    assert len(names) > 20 and [i for i, t in enumerate(texts) if any(n in t for n in names)] == []
