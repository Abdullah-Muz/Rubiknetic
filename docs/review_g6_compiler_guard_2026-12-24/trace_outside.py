"""Reviewer's own route to the files that the compiler's start needs (2026-12-25; UNSCORED): the real programs are imported once in an ordinary process, with the author's stand-ins for MuJoCo and planner.py, and
Python's own audit events write down every file that is opened and every program that is run. No model, no posture. Prints names of our own files and counts only.   python -B trace_outside.py TREE"""
import json
import sys
from pathlib import Path

TREE = Path(sys.argv[1]).resolve()
D49 = TREE / "experiments/D49_g6_offline"
OPENED, RUN, OTHER = set(), set(), set()


def hook(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        f = str(args[0] if isinstance(args[0], str) else args[0].decode())
        (OPENED if f.startswith(str(TREE)) else OTHER).add(f)
    elif event == "exec" and getattr(args[0], "co_name", "") == "<module>":
        RUN.add(str(args[0].co_filename))
    elif event in ("subprocess.Popen", "os.system", "socket.connect"):
        OTHER.add(f"{event} {str(args[0])[:60]}")


sys.addaudithook(hook)
import importlib.util  # noqa: E402


def standin(name):
    s = importlib.util.spec_from_file_location(name, D49 / "g6_compiler_standin.py")
    m = importlib.util.module_from_spec(s)
    sys.modules[name] = m
    s.loader.exec_module(m)


standin("mujoco"), standin("planner")
for p in ("src", "experiments/D22_face_reach", "experiments/D28_g4_planner", "experiments/D49_g6_offline"):
    sys.path.insert(0, str(TREE / p))
import g6_compile as G  # noqa: E402

at_top = set(sys.modules)
CB = G._cb()
import rubiknetic.cube_solve.facelets  # noqa: E402,F401
import graph as GR  # noqa: E402

sys.modules["compile"]._precheck()
CB.greedy_edges(G.G4_R2["k"], G.G4_R2["exclude_ranks"])
D22 = TREE / "experiments/D22_face_reach/results"
GR.load(D22 / "reach.json"), json.loads((D22 / "graph.json").read_text())
from g6_compiler_start import GENERATOR, LIST, PLANNER  # noqa: E402

d = json.loads(LIST.read_text())
rel = lambda s: {Path(f).relative_to(TREE).as_posix() for f in s if f.startswith(str(TREE))}  # noqa: E731
ran, data = {f for f in rel(RUN) if f.endswith(".py")}, {f for f in rel(OPENED) if not f.endswith((".py", ".pyc"))}
mine = {"experiments/D49_g6_offline/" + n for n in ("g6_compiler_standin.py", "g6_compiler_start.py", "g6_compiler_reach.py", "g6_guard.py")}
print("programs run", len(ran - mine), "| run and not listed:", sorted(ran - mine - set(d["files"])), "| listed programs not run:", sorted(f for f in d["files"] if f.endswith(".py") and f not in ran and f != PLANNER))
print("data opened:", sorted(data - {LIST.relative_to(TREE).as_posix()}), "| not listed:", sorted(data - set(d["files"]) - {LIST.relative_to(TREE).as_posix()}))
lib = {n for n in set(sys.modules) if n.partition(".")[0] in sys.stdlib_module_names and not n.startswith("_")}
print("generator is listed as the stand-in file:", d["files"][GENERATOR][:8], "| other events:", sorted(x for x in OTHER if " " in x and x.split()[0] in ("subprocess.Popen", "os.system", "socket.connect")))
print("files outside the project that are neither code nor compiled:", sorted("/".join(Path(f).parts[-3:]) for f in OTHER if not f.endswith((".py", ".pyc", ".so")) and " " not in f)[:12])
