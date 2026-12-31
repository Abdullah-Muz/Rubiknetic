"""The compiler's start without MuJoCo and without the planner (UNSCORED; G6_COMPILER_GUARD_2026-12-24.md, section 8). Runs INSIDE the guard, with the real files of the list; ``g6_compiler_start.rehearse`` puts
``g6_compiler_standin.py`` in the place of ``mujoco`` and ``planner.py``.

It goes as far as it can: every program of the list is loaded in the way the real start loads it, by name or by path; the tables and the calibration are read; the robot model and every mesh it names are
opened by C code, as MuJoCo does. **It builds no model and computes no posture:** what the compiler's constructor does after the imports is not tried."""
import ctypes
import importlib.machinery
import json
import re
import sys
from pathlib import Path

LOADED = set()                                         # also those that are never entered among the modules (E4 loads E1 so: the failure of the first try)
_get = importlib.machinery.SourceFileLoader.get_data


def _seen(self, path):
    LOADED.add(str(path))
    return _get(self, path)


importlib.machinery.SourceFileLoader.get_data = _seen
import g6_compile as G  # noqa: E402
import g6_compile_inside as I  # noqa: E402

HOME = "/program/"


def opened(path) -> bool:
    libc = ctypes.CDLL(None)
    fd = libc.open(str(path).encode(), 0)
    if fd >= 0:
        libc.close(fd)
    return fd >= 0


def prepare() -> dict:
    CB = G._cb()                                       # compile_batch.py by path, compile.py by name, and all that hangs on them
    I.one_thread(), I.no_timer()
    import rubiknetic.cube_solve.facelets  # noqa: F401
    import graph  # noqa: F401  (the planner's only own import beside cube_logic; its place is taken here)
    CP = sys.modules["compile"]
    CP._precheck()                                     # wanted at the first carry
    CB.greedy_edges(G.G4_R2["k"], G.G4_R2["exclude_ranks"])                    # coverage table
    tables = [len(json.loads((Path(HOME) / f"experiments/D22_face_reach/results/{n}.json").read_text(encoding="utf-8"))) > 0 for n in ("reach", "graph")]
    LY = CP.LY
    grip, xml = LY.calib(), LY.robot_path()
    text = (Path(HOME) / Path(xml).relative_to(HOME)).read_text(encoding="utf-8")
    folder = Path(xml).parent / re.search(r'meshdir="([^"]+)"', text).group(1)
    meshes = sorted(set(re.findall(r'<mesh[^>]*file="([^"]+)"', text)))
    gone = sum(not opened(f"{folder}/{m}") for m in meshes)                    # counted, not named: a mesh is a private file
    for n, m in list(sys.modules.items()):
        f = str(getattr(m, "__file__", None) or "")
        if f.startswith(HOME):
            LOADED.add(f)
    out = {"loaded": True, "programs": sorted(f[len(HOME):] for f in LOADED if f.startswith(HOME)), "tables": tables, "calibration": bool(grip), "model": opened(xml), "meshes": len(meshes), "meshes_missing": gone}
    return {"loaded": lambda: out}
