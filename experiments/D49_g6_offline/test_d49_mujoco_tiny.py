"""The tiny MuJoCo test (g6_mujoco_tiny.py), tried with a stand-in for MuJoCo only: real files, real guard, real second process, every outcome. MuJoCo, planner and compiler are never loaded."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import math  # noqa: E402
import struct  # noqa: E402
import xml.etree.ElementTree as ET  # noqa: E402
from collections import Counter  # noqa: E402

import pytest  # noqa: E402

import g6_compiler_start as CS  # noqa: E402
import g6_guard as G  # noqa: E402
import g6_mujoco_tiny as T  # noqa: E402

BARRIERS = pytest.mark.skipif(bool(G.barriers_missing()), reason="this machine does not give the barriers")
D = json.loads(CS.LIST.read_text(encoding="utf-8"))

# It opens the files with C code, asks clock and gettid while it builds a model, and asks the timer in every collision, as the real one does by its machine code.
FAKE = '''
import ctypes, re, types
import numpy as np
libc = ctypes.CDLL(None)
OPEN, CLOCK, CALL, BUF = libc.open, libc.clock_gettime, libc.syscall, ctypes.create_string_buffer(16)
class Names:
    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        return {"mjGEOM_PLANE": 0, "mjGEOM_CYLINDER": 5, "mjGEOM_BOX": 6, "mjGEOM_MESH": 7}.get(n, 1)
mjtGeom = mjtSensor = mjtObj = mjtDisableBit = Names()
class Thing:
    def __init__(self, **k):
        self.__dict__.update(contype=1, conaffinity=1, pos=[0, 0, 0], quat=[1, 0, 0, 0], type=7, geoms=[]); self.__dict__.update(k)
    def add_geom(self): self.geoms.append(Thing()); return self.geoms[-1]
    def add_body(self, **k): return Thing(**k)
    def add_site(self): return Thing()
    def add_frame(self, **k): return Thing()
    def attach_body(self, b, prefix, suffix): assert prefix == "B_"
class MjSpec:
    def __init__(self): self.compiler, self.worldbody, self.keys, self.things = Thing(usethread=1), Thing(), ["home"], {}
    @staticmethod
    def from_file(path):
        text = open(path).read()
        for f in re.findall(r'file="([^"]+)"', text):
            fd = OPEN((path.rsplit("/", 1)[0] + "/../" + f).encode(), 0)
            assert fd >= 0, "Error opening file " + f
            libc.close(fd)
        return MjSpec()
    def _get(self, n):
        t = self.things.setdefault(n, Thing(name=n)); t.parent = self.things.setdefault("parent", Thing())
        return t
    geom = body = _get
    def delete(self, k): self.keys.remove(k)
    def add_sensor(self): return Thing()
    def add_exclude(self): return Thing()
    def compile(self):
        assert self.compiler.usethread == 0 and self.keys == []
        assert CLOCK(1, BUF) == 0, "clock_gettime(CLOCK_MONOTONIC) failed"
        CALL(186)
        return Model()
class Model:
    nv = nq = 4
    def __init__(self):
        self.opt = Thing(disableflags=0)
        for k in %r + ("geom_contype", "geom_conaffinity", "geom_margin", "geom_gap", "body_mocapid"):
            setattr(self, k, np.array([7, 6, 0, 5]))
    def body(self, n): return Thing(id=1, name=n)
    def geom(self, n): return Thing(id=1, name=str(n))
class MjData:
    def __init__(self, m):
        self.qpos, self.mocap_pos, self.xpos, self.ncon, self.contact = np.zeros(8 if MjData.n else 4), np.zeros((8, 3)), np.zeros((4, 3)), 0, []
        MjData.n += 1
    n = 0
TIMER = [None]
def set_mjcb_time(f): TIMER[0] = f
def mj_kinematics(m, d): d.xpos[1] = d.qpos[:3]
def mj_comPos(m, d): pass
def mj_jacBody(m, d, p, r, b): p[:] = 0.5
def mj_collision(m, d):
    assert TIMER[0] is not None and TIMER[0]() == 0.0
    %s
    d.ncon, d.contact = 1, [Thing(geom1=0, geom2=1, dist=DIST, pos=[0.0, 0.0, 0.0])]
def mj_geomDistance(m, d, a, b, most, between): between[:] = 0.25; return 0.125
DIST = -0.001
'''
KINDS = ("geom_type", "geom_size", "geom_pos", "geom_quat", "geom_rbound", "body_mass", "body_inertia", "body_ipos", "body_iquat", "mesh_vert", "mesh_face", "mesh_normal", "mesh_graph")


def fake(collision: str = "pass", more: str = "") -> dict:
    return {"standin/mujoco/__init__.py": FAKE % (KINDS, collision) + more}


@pytest.fixture
def go(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(CS, "busy", lambda: None)

    def run(**k):
        out = tmp_path / f"r{len(list(tmp_path.iterdir()))}.json"
        code = T.run(out, D, fake(**k))
        kept = out.read_text()
        assert kept in capsys.readouterr().out and str(tmp_path) not in kept and "/tmp/" not in kept
        return code, json.loads(kept)
    return run


# ---- the outcomes --------------------------------------------------------------------------------------------------------------------------------------------------------------------
@BARRIERS
def test_the_same_numbers_outside_and_inside(go):
    code, r = go()
    assert code == 0 == r["exit_code"] and r["result"] == "SAME", r
    assert r["inside"]["differs"] == {} and r["inside"]["same_before_and_after_ready"] is True and r["inside"]["pairs_that_met"] == ["box and mesh"] and set(r["model_sha256"]) == {"tiny/generated/tiny.xml", "tiny/shapes/ell.stl", "tiny/shapes/egg.obj"}
    assert r["inside"]["peak_mb"] < 400 and r["outside"]["seconds"] < 60


@BARRIERS
def test_a_call_that_is_refused_is_named_with_the_stage(go):
    code, r = go(more="_first = [0]\n_kin = mj_kinematics\ndef mj_kinematics(m, d):\n    _first[0] += 1\n    if _first[0] == 3 and libc.access(b'/etc/passwd', 0) != 0:\n        libc.socket(2, 1, 0)\n    _kin(m, d)\n")
    # the third time is the question after "ready"; there "access" itself is already forbidden
    assert code == T.ENDED == 31 and r["result"] == "ENDED" and r["inside"]["kind"] in ("barrier", "refused", "program"), r
    code, r = go(collision="AFTER.append(1)\n    if len(AFTER) == 1 and INSIDE: libc.socket(2, 1, 0)", more="AFTER, INSIDE = [], libc.access(b'/etc/passwd', 0) != 0\n")
    assert code == 31 and r["inside"]["kind"] == "barrier" and "call 41 (socket)" in r["inside"]["text"], r["inside"]
    assert [x[:7] for x in r["inside"]["error_output"]] == ["stage 1", "stage 2"]          # it came as far as the scene, not to "ready"


@BARRIERS
def test_a_program_that_ends_itself_keeps_its_words(go):
    code, r = go(collision="INSIDE and (libc.write(2, b'libc++abi: some words\\n', 22), libc.abort())", more="INSIDE = libc.access(b'/etc/passwd', 0) != 0\n")
    assert code == 31 and "ends itself" in r["inside"]["text"] and r["inside"]["error_output"][-1] == "libc++abi: some words", r["inside"]


@BARRIERS
def test_other_numbers_have_a_code_of_their_own_and_say_where(go):
    code, r = go(more="DIST = -0.001 if libc.access(b'/etc/passwd', 0) == 0 else -0.0010000001\n")
    assert code == T.OTHER == 33 and set(r["inside"]["differs"]) == {"before", "after"} and 0 < r["inside"]["differs"]["after"] < 1e-9 and set(r["answers"]) == {"outside", "inside"}


def test_a_model_that_does_not_work_outside_says_nothing_about_the_guard(go, monkeypatch):
    monkeypatch.setattr(T.GU, "call", lambda *a: pytest.fail("the guard was tried"))
    code, r = go(more="raise ValueError('XML Error: bad model')\n")
    assert code == T.OUTSIDE == 34 and "bad model" in r["outside"]["error_output"][-1] and "inside" not in r


def test_it_refuses_beside_another_simulation_before_and_between(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(CS, "busy", lambda: "another simulation of this project runs (process 1)")
    monkeypatch.setattr(T, "run", lambda *a: pytest.fail("it began"))
    assert T.main(["--run"]) == T.REFUSED == 32 and "another simulation" in capsys.readouterr().out
    monkeypatch.undo()
    monkeypatch.setattr(CS, "busy", lambda: "another simulation of this project runs (process 1)")
    monkeypatch.setattr(T, "outside", lambda *a: ({"loaded": True}, {}))
    monkeypatch.setattr(T.GU, "call", lambda *a: pytest.fail("the guard was tried"))
    assert T.run(tmp_path / "r.json", D, fake()) == 32 and "before the guarded run" in json.loads((tmp_path / "r.json").read_text())["refused"]
    with pytest.raises(FileExistsError):
        T.run(tmp_path / "r.json", D, fake())


def test_without_run_nothing_is_started(monkeypatch, capsys):
    monkeypatch.setattr(T.GU, "call", lambda *a: pytest.fail("started"))
    monkeypatch.setattr(T, "outside", lambda *a: pytest.fail("started"))
    assert T.main([]) == 0 and "nothing was started" in capsys.readouterr().out
    monkeypatch.setitem(T.CS.__dict__, "INSTEAD", T.HERE / "g6_mujoco_tiny.py")       # another file in the place of a listed one
    assert T.main([]) == 32


# ---- the same as the real start, but for the model ---------------------------------------------------------------------------------------------------------------------------------------
def test_guard_packages_settings_and_functions_are_those_of_the_real_start(tmp_path):
    files = T.lay_out(tmp_path, D)
    p = T.program(files, D)
    assert p.disk and p.preload == tuple(D["preload"]) and p.program_path == tuple(D["program_path"]) and [x.rsplit("/", 1)[1] for x in p.packages] == D["packages"]
    assert all(files[n][1] == D["files"][n] for n in T.FILES) and not [n for n in files if CS.NOT_INSIDE.search(n) or "planner" in n or "third_party" in n or n.endswith("compile.py") and "D28" in n]
    text = (T.HERE / "g6_mujoco_tiny_inside.py").read_text(encoding="utf-8")
    assert text.index("I.one_thread()") < text.index("I.no_timer()") < text.index("arm = one_arm()") and "mj_step" not in text and "Renderer" not in text and "_cb(" not in text


# ---- the made-up model --------------------------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("shape", [T.ell, T.egg])
def test_the_meshes_are_closed_and_look_outwards(shape):
    v, f = shape()
    edges = Counter((t[i], t[(i + 1) % 3]) for t in f for i in range(3))
    assert set(edges.values()) == {1} and all((b, a) in edges for a, b in edges)                      # every edge twice, once each way: closed and turned alike
    volume = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in ([v[i] for i in t] for t in f)) / 6
    assert volume > 0 and (shape is not T.ell or math.isclose(volume, 0.0005 * 0.01)) and len(v) >= 12 and len(v) - len(edges) // 2 + len(f) == 2


def test_the_files_are_whole_and_the_text_names_them():
    made = T.made_up_files()
    stl = made["tiny/shapes/ell.stl"]
    assert len(stl) == 84 + 50 * struct.unpack("<I", stl[80:84])[0] and not stl.startswith(b"solid")
    obj = made["tiny/shapes/egg.obj"].decode().splitlines()
    n = Counter(x.split()[0] for x in obj)
    assert n["v"] == 222 and n["vn"] == n["f"] == 440 and max(int(y.split("//")[0]) for x in obj if x[0] == "f" for y in x.split()[1:]) == 222
    root = ET.fromstring(T.XML)
    assert {f"tiny/{m.get('file')}" for m in root.iter("mesh")} | {"tiny/generated/tiny.xml"} == set(made) and sum(map(len, made.values())) < 60_000 and T.made_up_files() == made
    nq = len([j for j in root.find("worldbody").iter("joint")])
    assert nq == 4 == len(root.find("keyframe/key").get("qpos").split())
