"""D47 (DEVELOPMENT, UNSCORED): the G5 tests and scripts leave the test process as they found it. pytest imports all test files first, so an import
that switches MuJoCo off would break every later test that needs it. MuJoCo is never loaded here: a finder refuses it and notes the attempt."""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
D47 = ROOT / "experiments" / "D47_g5_perception"
TESTS = sorted(p.stem for p in (*(ROOT / "tests").glob("test_perception*.py"), *(ROOT / "tests").glob("test_g5*.py")) if p.name != Path(__file__).name)
NEEDS_MUJOCO = ["test_perception_real_pose"]
STEPS = sorted(p for n in ("step17", "step18", "step19", "step20", "step21", "step22", "step23", "step24", "step25") for p in D47.glob(f"{n}_*.py"))
OWN_GUARD = {"step17_estimate", "step18_s1_from_renders", "step23_verdict", "step24_verdict", "step24_render"}               # block it in main() with install_guard(), tested in step 17 and step 20; not step24_render: it draws, so it needs MuJoCo and must not block it
RUNS_ON_IMPORT = {"step19_edge_compare", "step19_parts"}                # plain scripts, never imported

CHILD = """
import importlib, json, os, sys
tried = []
class Refuse:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] == "mujoco":
            tried.append(name)
            raise ModuleNotFoundError("refused", name="mujoco")
sys.meta_path.insert(0, Refuse())
sys.path[:0] = {paths!r}
env, cwd, need = dict(os.environ), os.getcwd(), []
for m in {modules!r}:
    try:
        importlib.import_module(m)
    except ModuleNotFoundError as e:
        if e.name != "mujoco":
            raise
        need.append(m)
    except BaseException as e:
        if type(e).__name__ != "Skipped":
            raise
print(json.dumps(dict(mujoco=str(sys.modules.get("mujoco", "absent")), none=sys.modules.get("mujoco", "absent") is None, need=need, tried=tried,
                      env={{k: v for k, v in os.environ.items() if env.get(k) != v}}, gone=[k for k in env if k not in os.environ], cwd=os.getcwd() == cwd)))
"""


def child(modules, paths):
    r = subprocess.run([sys.executable, "-B", "-c", CHILD.format(modules=modules, paths=[str(p) for p in paths])], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_importing_all_g5_test_modules_leaves_mujoco_available():
    r = child(TESTS, [ROOT / "src", ROOT / "tests"])
    assert r["none"] is False and r["mujoco"] == "absent"                # not switched off, and not loaded
    assert r["need"] == NEEDS_MUJOCO
    assert r["env"] == {} and r["gone"] == [] and r["cwd"]


def test_the_scripts_of_steps_17_to_20_need_no_mujoco():
    """The guarantee without the switch: importing all of them, everything they import included, never asks for MuJoCo."""
    r = child([p.stem for p in STEPS if p.stem not in RUNS_ON_IMPORT], [ROOT / "src", D47])
    assert r["tried"] == [] and r["mujoco"] == "absent" and r["env"] == {} and r["cwd"]


def is_main(n) -> bool:
    return isinstance(n, ast.If) and ast.unparse(n.test) == "__name__ == '__main__'"


def switches_off(n) -> bool:
    return isinstance(n, ast.Assign) and ast.unparse(n) == "sys.modules['mujoco'] = None"


PROGRAMS = [p for p in STEPS if p.stem not in OWN_GUARD
            and (p.stem in RUNS_ON_IMPORT or any(is_main(n) for n in ast.parse(p.read_text(encoding="utf-8")).body))]


@pytest.mark.parametrize("path", PROGRAMS, ids=lambda p: p.stem)
def test_programs_switch_mujoco_off_before_they_import_anything_of_ours(path):
    body = ast.parse(path.read_text(encoding="utf-8")).body
    guard = [n.lineno for n in body if is_main(n) and switches_off(n.body[0])]
    first = [n.lineno for n in body if isinstance(n, (ast.Import, ast.ImportFrom))
             and (n.names[0].name if isinstance(n, ast.Import) else n.module).split(".")[0] not in sys.stdlib_module_names]
    assert len(guard) == 1 and guard[0] < min(first, default=10 ** 9)


def test_nothing_switches_mujoco_off_on_import():
    for p in (*D47.glob("*.py"), *(ROOT / "tests" / f"{t}.py" for t in TESTS)):
        for n in ast.parse(p.read_text(encoding="utf-8")).body:
            if not is_main(n) and not isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                bad = [x for x in ast.walk(n) if isinstance(x, (ast.Assign, ast.Call)) and "sys.modules" in ast.unparse(x) and "mujoco" in ast.unparse(x)]
                assert not bad, f"{p.name}:{n.lineno}"


def test_a_program_really_runs_without_mujoco():
    code = (f"import runpy, sys\nsys.path[:0] = [{str(ROOT / 'src')!r}]\nsys.argv = ['x', 'make', {str(D47 / 'out')!r}, '0']\n"
            f"try: runpy.run_path({str(D47 / 'step20_made_up.py')!r}, run_name='__main__')\nexcept SystemExit as e: print(e)\n"
            "print(sys.modules.get('mujoco', 'absent'))\n")
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd=ROOT)
    assert "never go into the experiment folder" in r.stdout and r.stdout.split()[-1] == "None", r.stdout + r.stderr[-800:]
